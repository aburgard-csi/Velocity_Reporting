"""
competition_layers.py — which banks and credit unions members and customers pay, by layer and by group.

New to RPE (not a v5 port): the layers section of the Competition chapter. It adds `cl_*` figures and
changes no existing `comp_*` figure; both stay in the pack and the overlap is a row in
docs/migration/DUPLICATES.md.

Scope. Depository institutions only: banks and credit unions. Lenders, auto captives, brokerages, payment
apps and buy-now-pay-later stay in the financial-services figures and are never counted here. Card rail
only (PIN and signature rows), so every dollar and account figure is a floor.

How an institution is found. Every FDIC bank and NCUA credit union is in a registry (`ti.core.market`),
each with its branches. A card description is matched to one of them on whole tokens, in the form
`financial_services.normalize_core` writes (FCU -> FED CU, BANK -> BK), after

  * the processor tag in front of it is dropped (`CU#`, `OBP*`, `SVL*`, `ACI*`, `PNM*`, `APF*`),
  * a card description cut near 22 characters is repaired (`CREDIT UNIO`, `FEDERAL CREDIT`),
  * a merchant that is not an institution is refused (`SQ *` and the other marketplace tags, a person paid
    through an app, a venue such as an arena or a stadium named after a bank);
  * a name in the town or the street address is refused, and so is one with another business's name in front of
    it (`Matcher._is_payee`). A one-word name (CHASE, ALLY) also needs a financial word beside it, or the words
    after it to be one of that bank's own branches (CHASE SHARYLAND), as `financial_services` asks of it.

A credit union is matched as its stem plus CU or FED CU, never as a bare stem; a bank needs two words
or the BK suffix. A name that fits several institutions is placed with the nearest one only when that
one is clearly nearer (more than 25 miles), else it is left "Unresolved (ambiguous)", never guessed.

Layers (a tier is assigned once per institution, most specific first):

  National            the universal list (competitors.json, National Bank tier), or branches in
                      `national_states` or more states
  Digital             the universal list's digital banks (no branches)
  Local               a branch within `local_miles` of any client branch
  Local (25-50 mi)    a branch within `market_miles`
  Regional (district) headquartered in the client's Fed district
  State               in the client's state
  Other               everywhere else
  Card-issuing banks  FDIC banks whose payments are card payments, shown apart for review

The thresholds are `DEFAULTS`, overridden per client by `CompetitionLayers` in the client config.
Groups come from the account lenses: responders / mailed non-response / no mail, with the near-responders
(NU 1-4 on a mailer's Resp column, below the response threshold) split out of the mailed non-response;
and, for an ICS client, ICS account / direct mail / referral / not ICS.

Inputs only through the callers (`ti/txn_sections.py`): the card rows and their classification, the
account lenses, the ODD frame, the client config and market record, and the registry book. No path, client
id or client name is written here.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict

import numpy as np
import pandas as pd

from ti.compat import code_values, distinct
from .financial_services import (_context_prefixes, _context_rule, _is_address, _single_token_is_supported, _state_at,
                                 _token_regex, _word_set, at_a_venue, city_block, house_number, in_address, normalize_core,
                                 on_its_own_street, opens_description, US_STATES)

NATIONAL, DIGITAL = "National", "Digital"
LOCAL, LOCAL_MARKET = "Local", "Local (25-50 mi)"
REGIONAL, STATE, OTHER = "Regional (district)", "State", "Other (outside district)"
CARD_ISSUER, UNRESOLVED = "Card-issuing banks (review)", "Unresolved (ambiguous)"
TIER_ORDER = [NATIONAL, DIGITAL, LOCAL, LOCAL_MARKET, REGIONAL, STATE, OTHER, CARD_ISSUER, UNRESOLVED]

DEFAULTS = {"local_miles": 25.0, "market_miles": 50.0, "scan_miles": 100.0, "national_states": 10,
            "ambiguity_gap_miles": 25.0, "review_rows": 60, "top_descriptors": 3,
            # month-over-month triggers (competition_layers_compare.py)
            "trigger_new_accounts": 50, "trigger_share_points": 0.3, "coverage_floor": 95.0}

# Fed district by state: each state takes its primary district, as a split state does in v5's competitor
# book; the Dallas district is Texas, Louisiana and New Mexico. The client's own district comes from its
# config (`FedDistrict`) when it has one.
FED_PRIMARY = {
    "CT": 1, "ME": 1, "MA": 1, "NH": 1, "RI": 1, "VT": 1, "NY": 2, "NJ": 2, "PA": 3, "DE": 3, "OH": 4, "KY": 4,
    "VA": 5, "MD": 5, "DC": 5, "NC": 5, "SC": 5, "GA": 6, "FL": 6, "AL": 6, "TN": 6, "MS": 6,
    "IL": 7, "IN": 7, "IA": 7, "MI": 7, "WI": 7, "AR": 8, "MO": 8, "MN": 9, "MT": 9, "ND": 9, "SD": 9,
    "KS": 10, "NE": 10, "OK": 10, "CO": 10, "WY": 10, "TX": 11, "LA": 11, "NM": 11,
    "CA": 12, "OR": 12, "WA": 12, "ID": 12, "UT": 12, "NV": 12, "AZ": 12, "AK": 12, "HI": 12}

DIGITAL_DEPOSITORY = {"Ally", "SoFi", "Chime", "Varo", "Current", "Dave", "Axos"}
CARD_ISSUING = re.compile(r"\b(CREDIT ONE|COMENITY|MERRICK|MEDALLION|CROSS RIVER|CRESCENT BK|HAPPEN|WFF NATL|"
                          r"SYNCHRONY|GOLDMAN|FIRST PREMIER|CELTIC|TOTAL CARD|MISSION LANE|BREAD)\b")
BANKISH = re.compile(r"\b(BANK|BK|BANCORP|BANKING|SAVINGS|FSB|CREDIT UNION|CREDIT UNIO|FCU|FEDERAL CU|FED CU|CU)\b")

_TAG = re.compile(r"^(?:CU#|OBP\*|SVL\*|ACI\*|PNM\*|APF\*|[A-Z]{2,4}#)\s*")
_NOT_INSTITUTION = re.compile(r"^(?:SQ\s*\*|TST\*|SP\s|PAYPAL\s*\*|PP\*|GOOGLE\s*\*|AMZN|AMAZON|DD\s*\*|PY\s*\*|IN\s*\*|STRIPE\s*\*|"
                              r"(?:CASH ?APP|VENMO|ZELLE|AFFIRM|KLARNA|AFTERPAY|SEZZLE)\b)")
_TRUNC = [(re.compile(r"\bFEDERAL CREDIT UNI?O?$"), "FEDERAL CREDIT UNION"),
          (re.compile(r"\bFEDERAL CREDIT$"), "FEDERAL CREDIT UNION"),
          (re.compile(r"\bFED CREDIT UNI?O?$"), "FEDERAL CREDIT UNION"),
          (re.compile(r"\bCREDIT UNI?O?$"), "CREDIT UNION"), (re.compile(r"\bCREDIT U$"), "CREDIT UNION")]
VENUE = {"ARENA", "CENTER", "CENTRE", "STADIUM", "CONC", "CONCESSIONS", "COLISEUM", "AMPHITHEATER", "PAVILION",
         "THEATER", "THEATRE", "BALLPARK", "MASH"}
_MARK = re.compile(r"[/*-]")                # a mark before a name sets it apart from the business in front of it
_NAME_WORDS = frozenset(("BK", "CU", "FED", "NATL", "FIN", "SAVINGS", "TRUST", "FSB", "NA"))       # never a town's
_SUFFIX_DROP = (" NATL ASSOCIATION", " N A", " NA", " SSB", " FSB", " INC")


def norm(text) -> str:
    """A card description or an institution name in the one form both sides are compared in."""
    s = _TAG.sub("", str(text).upper().strip())
    if "CREDIT" in s:                                     # every repair is of a cut CREDIT UNION
        for rx, rep in _TRUNC:
            s = rx.sub(rep, s)
    return normalize_core(s)


def _is_venue_text(toks) -> bool:
    """A venue word in the business's name. One in the street address says nothing: 100 CITY CENTER is a bank's door."""
    return not VENUE.isdisjoint(toks[:house_number(toks)]) and {"PMT", "PAYMENT", "LOAN"}.isdisjoint(toks)


def settings(config) -> dict:
    out = dict(DEFAULTS)
    out.update((config or {}).get("CompetitionLayers") or {})
    return out


def district_of(config, state) -> str:
    """The client's Fed district: its config's, else its state's primary district, else ''."""
    d = str((config or {}).get("FedDistrict") or "").strip()
    if d:
        return d
    return str(FED_PRIMARY.get(str(state or "").upper(), ""))


def district_states(district) -> set:
    return {s for s, d in FED_PRIMARY.items() if str(d) == str(district)}


def name_variants(name, fi_type, credit_union="Credit Union") -> set:
    """The spellings of an institution a card description can carry, in `norm` form."""
    n = norm(name)
    base = {n}
    for sfx in _SUFFIX_DROP:
        if n.endswith(sfx):
            base.add(n[: -len(sfx)].strip())
    base = {v for v in base if v}
    if fi_type == credit_union:
        res = set()
        for v in base:
            stem = re.sub(r"\b(FED CU|CU)$", "", v).strip()
            if not stem:
                continue
            res |= {f"{stem} CU", f"{stem} FED CU"}
            if len(stem.split()) == 1 and stem.endswith("CU") and len(stem) >= 4:
                res.add(stem)                       # a name that is already an acronym ending in CU stands alone
        return res
    return {v for v in base if len(v.split()) >= 2 or v.endswith(" BK")}      # no bare one-word bank stems


# ------------------------------------------------------------------------------------------ registry
def build_registry(book, points, state, dist_states, cfg) -> dict:
    """{institution key: record} with each institution's footprint, distance from the client and tier."""
    near = book.index.nearest_by_key(points, cfg["scan_miles"], key=lambda b: b.inst_key) if points else {}
    local = defaultdict(set)
    for lat, lon in points:
        for b in book.index.near(lat, lon, cfg["local_miles"]):
            local[b.inst_key].add((round(b.lat, 5), round(b.lon, 5)))
    reg = {}
    for key, inst in book.institutions.items():
        states = {b.state for b in inst.branches}
        d = near.get(key, (None, None))[0]
        rec = {"key": key, "name": inst.name, "type": inst.fi_type, "hq_state": inst.state, "states": len(states),
               "in_state": bool(state) and (state in states or inst.state == state), "nearest_mi": d,
               "branches_local": len(local.get(key, ())), "configured": False}
        rec["tier"] = _tier(rec, dist_states, cfg)
        reg[key] = rec
    return reg


def _tier(rec, dist_states, cfg) -> str:
    if CARD_ISSUING.search(norm(rec["name"])):
        return CARD_ISSUER
    if rec["states"] >= cfg["national_states"]:
        return NATIONAL
    d = rec["nearest_mi"]
    if d is not None and d <= cfg["local_miles"]:
        return LOCAL
    if d is not None and d <= cfg["market_miles"]:
        return LOCAL_MARKET
    if rec["hq_state"] in dist_states:
        return REGIONAL
    if rec["in_state"]:
        return STATE
    return OTHER


def load_dictionary(folder) -> dict:
    """competitors.json, with the words financial services reads a one-word name by, so both matchers ask the same of it."""
    spec, fin = (json.loads((folder / f).read_text(encoding="utf-8")) for f in ("competitors.json", "financial_services_patterns.json"))
    return {**spec, **{k: fin[k] for k in ("single_token_context", "venue_words") if k in fin and k not in spec}}


def dictionary_names(spec) -> tuple[dict, dict]:
    """({pattern in norm form: (name, tier)}, {name: tier or reason it is out of scope})."""
    pats, out_of_scope = {}, {}
    for name, item in (spec.get("institutions") or {}).items():
        tier = item.get("tier")
        if tier == "National Bank":
            t = NATIONAL
        elif name in DIGITAL_DEPOSITORY:
            t = DIGITAL
        else:
            out_of_scope[name] = tier
            continue
        for p in item.get("patterns") or []:
            pats[norm(p)] = (name, t)
    return pats, out_of_scope


def dictionary_footprint(reg, dict_pats) -> dict:
    """The nearest client-branch distance and the widest footprint of each dictionary name, read from the
    registry institutions whose own name contains one of its patterns (Chase -> the registry's Chase bank)."""
    toks = {k: norm(r["name"]).split() for k, r in reg.items()}
    out = {}
    for p, (name, _t) in dict_pats.items():
        pt = tuple(p.split())
        n = len(pt)
        for k, tk in toks.items():
            if any(tuple(tk[i:i + n]) == pt for i in range(len(tk) - n + 1)):
                r = reg[k]
                cur = out.setdefault(name, {"nearest_mi": None, "states": 0})
                if r["nearest_mi"] is not None and (cur["nearest_mi"] is None or r["nearest_mi"] < cur["nearest_mi"]):
                    cur["nearest_mi"] = r["nearest_mi"]
                cur["states"] = max(cur["states"], r["states"])
    return out


def branch_names(book, dict_pats) -> dict:
    """{one-word dictionary name's pattern: {state: [the words of each of that bank's branches and its town]}}."""
    single = {p for p in dict_pats if " " not in p}
    out = {}
    for inst in book.institutions.values():
        for p in single.intersection(norm(inst.name).split()):
            by = out.setdefault(p, defaultdict(list))
            for b in inst.branches:
                by[b.state].append(frozenset(f"{normalize_core(b.name)} {normalize_core(b.city)}".split()))
    return out


def attach_configured(reg, patterns, names, tier, cfg) -> int:
    """The names the CSM typed into the client config (LocalCompetitors, RegionalCompetitors), a list or
    {name: [aliases]}: each is matched to a registry institution whose name contains it, and given its
    aliases; a name the registry does not know becomes an institution of its own in that tier."""
    if isinstance(names, list):
        names = {str(n): [str(n)] for n in names}
    added = 0
    by_norm = {norm(r["name"]): k for k, r in reg.items()}
    for name, aliases in (names or {}).items():
        spellings = {norm(a) for a in ([name] + list(aliases or [])) if a}
        key = by_norm.get(norm(name))
        if key is None:
            key = next((k for nm, k in by_norm.items() if norm(name) and norm(name) in nm), None)
        if key is None:
            key = f"cfg:{name}"
            reg[key] = {"key": key, "name": str(name), "type": "Bank", "hq_state": "", "states": 1, "in_state": True,
                        "nearest_mi": None, "branches_local": 0, "tier": tier, "configured": True}
            added += 1
        for s in spellings:
            if len(s.split()) >= 2 or s.endswith(" BK") or s.endswith("CU"):
                patterns[s].add(key)
    return added


def _short_for(said, word) -> bool:
    """Is `said` the word, the start of it, or its letters with some left out (BRDWY for BROADWAY)?"""
    if word.startswith(said):
        return True
    if len(said) < 4 or said[0] != word[0]:
        return False
    rest = iter(word)
    return all(ch in rest for ch in said)


class Matcher:
    """Card description -> (institution, tier, ambiguous) or None, on whole tokens, nearest-wins, never guessed."""

    def __init__(self, reg, patterns, dict_pats, false_positives, cfg, aliases=None, words=None, branches=None):
        self.reg, self.cfg = reg, cfg
        self._context, self._tails = _context_rule(words or {})
        rule = (words or {}).get("single_token_context") or {}
        self._prefixes, self._branches = _context_prefixes(self._context), branches or {}
        self._needs, self._strong, self._pay = (_word_set(rule, k) for k in ("needs_context", "strong_tokens", "payment_prefixes"))
        self._venue = _word_set(words or {}, "venue_words") | VENUE
        self._exact, self._prefix = {}, defaultdict(list)
        for p, keys in patterns.items():
            for k in keys:
                self._add(p, ("reg", k))
        for p, (name, tier) in dict_pats.items():
            self._add(p, ("dict", name, tier))
        for alias, target in (aliases or {}).items():
            for k, r in reg.items():
                if r["name"] == target:
                    self._add(norm(alias), ("reg", k))
        self._maxn = max((len(t) for t in self._exact), default=1)
        self._first = frozenset(t[0] for t in self._exact)         # a match starts on one of these words
        self._fp = _token_regex(false_positives) if false_positives else None

    def _add(self, pattern, target):
        t = tuple(pattern.split())
        if not t:
            return
        self._exact.setdefault(t, []).append(target)
        if len(t) >= 2 and len(t[-1]) >= 3:
            self._prefix[t[:-1]].append((t[-1], target))

    def _resolve(self, targets):
        d = [t for t in targets if t[0] == "dict"]
        if d:
            return d[0], False
        gap = self.cfg["ambiguity_gap_miles"]
        keys = sorted({t[1] for t in targets}, key=lambda k: (self.reg[k]["nearest_mi"] is None,
                                                              self.reg[k]["nearest_mi"] or 1e9,
                                                              not self.reg[k]["in_state"], str(k)))   # ties: the same one every run
        if len(keys) == 1:
            return ("reg", keys[0]), False
        a, b = self.reg[keys[0]], self.reg[keys[1]]
        clear = a["nearest_mi"] is not None and (b["nearest_mi"] is None or a["nearest_mi"] + gap < b["nearest_mi"])
        return ("reg", keys[0]), not clear

    def _is_payee(self, toks, i, j, town, marked) -> bool:
        """Is the name at toks[i:j] who was paid, not a place, a person or another business that carries the name?"""
        if not town.isdisjoint(range(i, j)) or in_address(toks, i, j) or at_a_venue(toks, i, j) or \
                not (opens_description(toks[:i], self._context | self._pay) or on_its_own_street(toks, i, j) or
                     (j - i > 1 and i in marked)):
            return False
        word = toks[i]
        if j - i > 1 or word.endswith("CU"):                     # two words, or a credit union's own initials (EECU)
            return True
        if j < len(toks) and toks[j] in self._venue:
            return False
        if word in self._strong:
            return True
        after = [t for k, t in enumerate(toks[j:house_number(toks)], j) if k not in town and not _is_address(t) and t != word]
        if _single_token_is_supported(after, self._context, self._tails, word in self._needs, self._prefixes):
            return True
        return self._is_branch(word, toks, j)

    def _is_branch(self, word, toks, j) -> bool:
        """CHASE SHARYLAND, CHASE BOCA CHIC, CHASE S BRDWY: the words after the name are all words of one of its branches
        and the town that branch is in, or of the street it is on (CHASE WESLEY 5906 WESLEY). In the state the
        description ends with, or any when it has none. Not for a name that is mostly a town's (HUNTINGTON)."""
        s, number = _state_at(toks, frozenset()), house_number(toks)
        said = [t for t in toks[j:min(number, len(toks) if s is None else s)]
                if t not in self._tails and t not in ("AND", "BR", "BRANCH") and not t[0].isdigit()]
        if word in self._needs or not any(len(t) >= 3 for t in said):
            return False
        if s is not None and all(any(_short_for(t, w) for w in toks[number:s]) for t in said):
            return True
        by = self._branches.get(word, {})
        return any(all(any(_short_for(t, w) for w in branch) for t in said)
                   for state in (by if s is None else (toks[s][:2],)) for branch in by.get(state, ()))

    def match(self, core):
        """(name, tier, key or None, ambiguous) or None."""
        raw = str(core).upper().strip()
        s = norm(core)
        if not s or _NOT_INSTITUTION.match(raw):
            return None
        toks = s.split()
        if self._first.isdisjoint(toks):
            return None
        if _is_venue_text(toks):
            return None
        if self._fp is not None and self._fp.search(s):
            return None
        best, town = None, city_block(toks, _NAME_WORDS)
        marked = {len(norm(raw[:m.start()]).split()) for m in _MARK.finditer(raw)}       # OPENSKY - CAPITAL BANK
        for i in range(len(toks)):
            if toks[i] not in self._first:
                continue
            for j in range(min(len(toks), i + self._maxn), i, -1):
                seg = tuple(toks[i:j])
                cand = self._exact.get(seg)
                if cand is None and j == len(toks) and len(seg) >= 2:          # a cut last token ("FEDERAL CREDIT UN")
                    last = seg[-1]
                    cand = [t for lt, t in self._prefix.get(seg[:-1], ()) if lt.startswith(last) and len(last) >= 4] or None
                if cand and (best is None or j - i > best[0]) and self._is_payee(toks, i, j, town, marked):
                    best = (j - i, cand)
            if best and best[0] >= 2:
                break
        if not best:
            return None
        target, ambiguous = self._resolve(best[1])
        if target[0] == "dict":
            return target[1], target[2], None, False
        r = self.reg[target[1]]
        return r["name"], (UNRESOLVED if ambiguous else r["tier"]), target[1], ambiguous


def build_matcher(book, record, config, dict_spec, cfg):
    """(registry, matcher, dictionary footprint, out-of-scope dictionary names, how many configured names had to be added)."""
    points = [(b["lat"], b["lon"]) for b in (record or {}).get("branches") or [] if b.get("lat") is not None]
    state = ((record or {}).get("profile") or {}).get("state") or ""
    district = district_of(config, state)
    reg = build_registry(book, points, state, district_states(district), cfg)
    patterns = defaultdict(set)
    for key, rec in reg.items():
        inst = book.institutions[key]
        for v in name_variants(inst.name, inst.fi_type):
            patterns[v].add(key)
    added = attach_configured(reg, patterns, (config or {}).get("LocalCompetitors"), LOCAL, cfg)
    added += attach_configured(reg, patterns, (config or {}).get("RegionalCompetitors"), REGIONAL, cfg)
    dict_pats, out_of_scope = dictionary_names(dict_spec)
    foot = dictionary_footprint(reg, dict_pats)
    own = {norm(n) for n in (config or {}).get("SelfNames") or []} | {norm(n) for n in (record or {}).get("self_names") or []}
    fps = sorted(set(dict_spec.get("false_positives") or []) | own)
    matcher = Matcher(reg, patterns, dict_pats, fps, cfg, words=dict_spec, branches=branch_names(book, dict_pats))
    return reg, matcher, foot, out_of_scope, added, points, district


# ------------------------------------------------------------------------------------------ figures
def _group_sets(lenses, frame, base_ids) -> tuple[dict, dict]:
    """{group key: set of account ids in the base}, {group key: label}. ARS groups, the near-responder
    split of the mailed non-response, and the ICS groups, each only when the lens has accounts."""
    labels = {"responders": "Responders", "mailed_nonresp": "Mailed, non-response",
              "mailed_nonresp_nu1_4": "Mailed, NU 1-4", "mailed_nonresp_none": "Mailed, no response",
              "not_mailed": "No mail", "ics": "ICS account", "ics_dm": "ICS direct mail",
              "ics_ref": "ICS referral", "not_ics": "Not ICS"}
    sets = {}
    names = set(lenses.names()) if lenses is not None else set()
    for g in ("responders", "mailed_nonresp", "not_mailed", "ics", "ics_dm", "ics_ref"):
        if g in names:
            ids = {str(a) for a in lenses.ids(g)} & base_ids
            if ids:
                sets[g] = ids
    if "mailed_nonresp" in sets and frame is not None and getattr(lenses, "key_column", None) in getattr(frame, "columns", []):
        rc = [c for c in frame.columns if str(c).endswith(" Resp")]
        if rc:
            near = set(frame.loc[frame[rc].astype(str).eq("NU 1-4").any(axis=1), lenses.key_column].astype(str))
            a, b = sets["mailed_nonresp"] & near, sets["mailed_nonresp"] - near
            if a:
                sets["mailed_nonresp_nu1_4"] = a
            if b:
                sets["mailed_nonresp_none"] = b
    if "ics" in sets:
        sets["not_ics"] = base_ids - sets["ics"]
    return sets, {k: labels[k] for k in sets}


def classify_cards(rows, df, base_ids, matcher):
    """The matched card rows of the base, one row per transaction: account, dollars, date, description,
    institution, tier, ambiguous; and the base's card rows, for the unmatched bank-like text. The text columns
    are codes, so the frame costs a few bytes a row; each distinct description is matched once."""
    acct = code_values(df["primary_account_num"])
    mask = rows["is_card"].to_numpy() & acct.isin(base_ids).to_numpy()
    sub = pd.DataFrame({"acct": acct.array[mask], "amt": df["amount"].abs().fillna(0.0).to_numpy()[mask],
                        "date": pd.to_datetime(df["transaction_date"][mask]).to_numpy(),
                        "core": code_values(rows["core"][mask]).array,
                        "type": code_values(df["transaction_type"], lambda v: v.str.upper()).array[mask]})
    at = sub["core"].cat.codes.to_numpy()
    hits = [matcher.match(c) for c in sub["core"].cat.categories]
    for i, col in enumerate(("inst", "tier", "key")):
        held = pd.Categorical(np.array([h[i] if h else None for h in hits], dtype=object))
        sub[col] = pd.Categorical.from_codes(held.codes[at], held.categories)
    sub["ambig"] = np.array([bool(h[3]) if h else False for h in hits], dtype=bool)[at]
    return sub


def _text_columns(frame_):
    """The frame with its coded columns as ordinary text: for the few matched rows, not the whole card file."""
    return frame_.assign(**{c: np.asarray(frame_[c], dtype=object) for c in frame_.columns
                            if isinstance(frame_[c].dtype, pd.CategoricalDtype)})


def _group_rows(frame_, key, sets):
    """Accounts and dollars per value of `key`, in all and for each account set: the set each row is in is looked
    up once, and the rows are put in order of `key` once, not once per value."""
    codes, names = pd.factorize(frame_[key], sort=True)
    order = np.argsort(codes, kind="stable")
    order = order[codes[order] >= 0]
    ends = np.searchsorted(codes[order], np.arange(len(names) + 1))
    acct = pd.factorize(frame_["acct"])[0][order]
    amt = frame_["amt"].to_numpy()[order]
    member = {gk: frame_["acct"].isin(ids).to_numpy()[order] for gk, ids in sets.items()}

    def line(a, d):
        return {"accounts": int(len(np.unique(a))), "dollars": round(float(pd.Series(d).sum()))}
    rows = []
    for i, k in enumerate(names):
        part = slice(ends[i], ends[i + 1])
        a, d = acct[part], amt[part]
        by = {gk: line(a[m[part]], d[m[part]]) for gk, m in member.items()}
        rows.append({"key": k, **line(a, d), "by_group": by})
    return sorted(rows, key=lambda r: -r["dollars"])


def _is_review_text(core) -> bool:
    """Bank-looking text nothing matched, worth a name in the review queue: not a marketplace tag and not a
    venue the matcher refused on purpose."""
    s = norm(core)
    if not BANKISH.search(s) or _NOT_INSTITUTION.match(str(core).upper().strip()):
        return False
    return not _is_venue_text(s.split())


def nearest_miles(name, key, reg, foot):
    """How far the institution's nearest branch is from a client branch: its registry record's, else the
    footprint of a name the universal list carries; None when it has none near."""
    rec = reg.get(key) if isinstance(key, str) else None
    near = rec if rec and rec["nearest_mi"] is not None else foot.get(name)
    return round(near["nearest_mi"], 1) if near and near["nearest_mi"] is not None else None


def compute(df, rows, lenses, frame, config, anchor_ts, record, book, dict_spec, warn, base_ids,
            key_prefix="cl_") -> dict:
    """The layered competition figures for one client: tiers, groups, institutions, coverage, universe."""
    K = key_prefix
    cfg = settings(config)
    out: dict = {}
    if df is None or not len(df):
        return out
    if book is None:
        warn("competition layers: no FDIC/NCUA reference store; the layers are not computed")
        return out
    base_ids = {str(a) for a in base_ids} if base_ids is not None else set(distinct(code_values(df["primary_account_num"])))
    reg, matcher, foot, out_of_scope, added, points, district = build_matcher(book, record, config, dict_spec, cfg)
    if not points:
        warn("competition layers: no market record with branch coordinates for this client; the Local "
             "and Local (25-50 mi) tiers cannot be placed, and distances are not computed")
    if not district:
        warn("competition layers: no Fed district (no FedDistrict in the config and no state in the market record); "
             "the Regional tier is not placed")
    types = {str(t).upper() for t in distinct(code_values(df["transaction_type"]))} - {"NAN", "NONE", ""}   # a blank type is not a rail
    if types - {"PIN", "SIG"}:
        warn("competition layers: the file also carries " + ", ".join(sorted(types - {"PIN", "SIG"})) +
             " rows; the layers read the card rail (PIN, SIG) only, so transfers to institutions are not in them")
    sub = classify_cards(rows, df, base_ids, matcher)
    if not len(sub):
        warn("competition layers: no card rows in the base")
        return out
    sets, labels = _group_sets(lenses, frame, base_ids)
    active = set(distinct(sub["acct"]))
    base_n, total = len(active), float(sub["amt"].sum())
    matched = _text_columns(sub[sub["inst"].notna()])
    unnamed = sub[sub["inst"].isna()]
    cores = unnamed["core"].cat.remove_unused_categories()
    review_text = np.array([_is_review_text(c) for c in cores.cat.categories], dtype=bool)
    bank_like = _text_columns(unnamed[review_text[cores.cat.codes.to_numpy()]])
    placed, review = float(matched["amt"].sum()), float(bank_like["amt"].sum())
    denom = {k: len(ids & active) for k, ids in sets.items()}
    out[K + "scope"] = {"depository_only": True, "rail": "card (PIN, SIG)", "window_end": str(pd.Timestamp(anchor_ts).date()) if anchor_ts is not None else None,
                       "district": district, "points": len(points), "thresholds": cfg, "out_of_scope_names": len(out_of_scope),
                       "client_type": ((record or {}).get("profile") or {}).get("fi_type")}
    out[K + "base"] = {"accounts": base_n, "dollars": round(total), "groups": denom, "group_labels": labels}
    by = {}
    for gk, ids in sets.items():
        m = matched[matched["acct"].isin(ids)]
        by[gk] = {"accounts": int(m["acct"].nunique()), "pct": round(m["acct"].nunique() / max(denom[gk], 1) * 100, 1),
                  "dollars": round(float(m["amt"].sum()))}
    out[K + "any"] = {"accounts": int(matched["acct"].nunique()), "pct": round(matched["acct"].nunique() / max(base_n, 1) * 100, 1),
                      "dollars": round(placed), "by_group": by}
    seen = matched.groupby("tier")["inst"].nunique()
    tiers_out = []
    for r in _group_rows(matched, "tier", sets):
        tiers_out.append({"tier": r["key"], "accounts": r["accounts"], "pct": round(r["accounts"] / max(base_n, 1) * 100, 1),
                          "dollars": r["dollars"], "institutions": int(seen.get(r["key"], 0)),
                          "by_group": {gk: dict(v, pct=round(v["accounts"] / max(denom[gk], 1) * 100, 1))
                                       for gk, v in r["by_group"].items()}})
    out[K + "tiers"] = tiers_out
    inst_rows = _group_rows(matched, "inst", sets)
    meta = matched.groupby("inst").agg(tier=("tier", "first"), ambiguous=("ambig", "max"), key=("key", "first"))
    top = (matched.groupby(["inst", "core"])["amt"].sum().reset_index().sort_values("amt", ascending=False)
           .groupby("inst").head(cfg["top_descriptors"]).groupby("inst")["core"].apply(list))
    for r in inst_rows:
        name = r.pop("key")
        m = meta.loc[name]
        rec = reg.get(m["key"]) if isinstance(m["key"], str) else None
        r.update({"inst": name, "tier": m["tier"], "ambiguous": bool(m["ambiguous"]),
                  "type": (rec["type"] if rec else "Bank"),
                  "nearest_mi": nearest_miles(name, m["key"], reg, foot),
                  "pct": round(r["accounts"] / max(base_n, 1) * 100, 2), "descriptors": top.get(name, [])})
    out[K + "institutions"] = inst_rows
    rq = bank_like.groupby("core").agg(accounts=("acct", "nunique"), txns=("amt", "size"), dollars=("amt", "sum")).sort_values("dollars", ascending=False)
    out[K + "review_queue"] = [[str(c), int(r.accounts), int(r.txns), round(float(r.dollars))] for c, r in rq.head(cfg["review_rows"]).iterrows()]
    out[K + "coverage"] = {"placed_dollars": round(placed), "review_dollars": round(review),
                           "pct": round(placed / (placed + review) * 100, 1) if (placed + review) else None,
                           "ambiguous_dollars": round(float(matched.loc[matched["ambig"], "amt"].sum())),
                           "review_names": int(len(rq))}
    uni = defaultdict(lambda: {"registry": 0, "within_local": 0, "seen": 0})
    for r in reg.values():
        uni[r["tier"]]["registry"] += 1
        uni[r["tier"]]["within_local"] += 1 if r["branches_local"] else 0
    for t, n in seen.items():
        if t in uni:
            uni[t]["seen"] = int(n)
    out[K + "universe"] = [dict(tier=t, **uni[t]) for t in TIER_ORDER if t in uni]
    out["_cl_matched"] = matched                 # hand-off to the analysis modules (popped before the pack is written)
    out["_cl_active"] = active
    out["_cl_sets"] = sets
    out["_cl_sub"] = sub
    out["_cl_tools"] = (reg, matcher, foot)      # so a later section matches other accounts' rows the same way
    return out
