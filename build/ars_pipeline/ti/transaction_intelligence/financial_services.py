# Ported from ARS v5 02-Scripts/ars/transaction_intelligence/financial_services.py at a491b5c (James Gilmore); logic unchanged.
"""Financial services: money leaving the institution for someone else's
financial products -- and the adjacent flows that are not leakage but
matter (P2P, fintech wallets).

Detection is name-based against 0_Config/financial_services_patterns.json
(the legacy dictionary, ported as data, plus Online Banks / BNPL / P2P /
Fintech) and an optional per-client LocalFinancialServices block. Matching
runs on the cleaned merchant core over the DISTINCT strings, so a 5M-row
file costs a 130k-string match, once.

Kinds:
    leakage    a competitor financial product (auto loan, mortgage, card, ...)
    adjacency  P2P transfers and fintech wallets -- reported separately,
               never added into leakage dollars, never confused with debit
               spend (a PayPal card purchase stays merchant spend; a PayPal
               transfer over ACH is P2P)

Per account, per category: transactions, dollars, first and last date,
recency tier anchored to the data end, wallet share (category $ over the
account's total ACH+check $). Then: by lens, at-risk x leaking, new accounts
already leaking, leakers' balances and tenure from the ODD, provider
concentration, started / stopped, the unmatched review queue, and per-
category action lists written as CSVs (paths in outputs, never in metrics).
"""

from __future__ import annotations

import functools
import json
import re
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

from . import band_lenses
from .lens import Lenses
from .merchant import text_and_core
from ti.compat import code_values, counts_of, distinct, month_starts, months_of, plain

TOP_PROVIDERS = 8
TOP_CATEGORIES_BY_LENS = 8
REVIEW_QUEUE = 25
MIN_MONTHS_FOR_STOPPED = 3
REACHABLE_TIERS = ("active", "cooling")   # last payment within 90 days
MIN_TRANSFER_TXNS_FOR_GAP = 6      # a real transfer habit; conditions the responder gap
BLANK_DESCRIPTION_DECLINE_PCT = 95  # a file this blank names nobody; say so instead of drawing zero


# ---------------------------------------------------------------------------
# dictionary
# ---------------------------------------------------------------------------

def load_patterns(config_dir: Path, client_config: dict | None = None) -> dict:
    spec = json.loads((config_dir / "financial_services_patterns.json").read_text(encoding="utf-8"))
    cats = {name: dict(c) for name, c in spec["categories"].items()}
    local = (client_config or {}).get("LocalFinancialServices") or {}
    for name, pats in local.items():
        entry = cats.setdefault(name, {"kind": "leakage", "addressable": True, "patterns": []})
        entry["patterns"] = sorted(set(entry["patterns"]) | {str(p).upper() for p in pats})
    spec["categories"] = cats
    # The client's own names: internal transfers, never leakage, never queued. Each configured name
    # carries its depository spellings (RPE matching fixes, 2026-11-05): "FirstLight FCU" is also
    # FIRSTLIGHT CU and FIRSTLIGHT FEDERAL CREDIT UNION on a descriptor, the same family the
    # competition side generates for a local competitor.
    configured = [str(n).upper().strip() for n in (client_config or {}).get("SelfNames") or []]
    spec["self_names_configured"] = configured
    self_names = sorted({v for n in configured for v in depository_variants(n)})
    spec["self_names"] = self_names
    if self_names:
        spec["false_positives"] = sorted(set(spec.get("false_positives", [])) | set(self_names))
        spec["review_ignore"] = sorted(set(spec.get("review_ignore", [])) | set(self_names))
    return spec


# Both sides of every match are normalised the same way (#245). ACH and
# bill-pay descriptors abbreviate and glue punctuation to words; the
# dictionary is written out in full. The legacy notebook did this before
# matching and v5 did not carry it across, which is how "PROGRESSIVE
# *INSURANCE" missed a dictionary that holds PROGRESSIVE.
_NA = re.compile(r"\bN\.A\.?(?=\s|$)")
_NON_TOKEN = re.compile(r"[^A-Z0-9 ]+")
_ABBREVIATIONS = [(re.compile(r"\b" + a + r"\b"), b) for a, b in (
    ("FEDERAL CREDIT UNION", "FED CU"), ("CREDIT UNION", "CU"), ("FCU", "FED CU"),
    ("FEDERAL", "FED"), ("FINANCIAL", "FIN"), ("NATIONAL", "NATL"),
    ("BANK", "BK"), ("INSURANCE", "INS"))]
_ABBREVIATED = frozenset(("FEDERAL", "CREDIT", "FCU", "FINANCIAL", "NATIONAL", "BANK", "INSURANCE"))   # each rule's first word
# A token between two pattern words may be a state code or a connector
# ("AAA CA INSURANCE", "BANK OF THE SIERRA"); a real word is another
# business, and an abbreviation the normaliser itself produces (FIN, INS,
# BK, CU ...) is part of a name, never a gap -- "ALLY FIN PAYMENT" is Ally
# Financial, not "ALLY PAYMENT" with a word skipped.
_GAP = r"(?:\s+(?:(?!(?:CU|BK|LN|WD|NA)\b)[A-Z]{2}|OF|THE|AND|DE|LA))?\s+"
UNNAMED_PROVIDER = "(unnamed)"
UNSPECIFIED = "Unspecified"         # a matched pattern in none of its category's subtypes


def normalize_core(s: str) -> str:
    """The description's core in the matching spelling. The same text is asked for again by every pass (financial
    services, competition, the layers), so a plain string's answer is kept; anything else is worked out each time."""
    return _normalized(s) if type(s) is str else _normalize(s)


# Room for every distinct text of the largest client (1100: 1.45 million, then their cores). With room for fewer, a pass
# over all of them in turn pushes out each answer before the next pass asks for it, and nothing is ever reused.
@functools.lru_cache(maxsize=1 << 22)
def _normalized(s: str) -> str:
    n = _normalize(s)
    return s if n == s else n                       # a text already in the matching spelling is held once, not twice


def _normalize(s) -> str:
    s = _NA.sub("NA", str(s).upper().strip())
    words = _NON_TOKEN.sub(" ", s).split()
    s = " ".join(words)
    if _ABBREVIATED.isdisjoint(words):
        return s
    for rx, rep in _ABBREVIATIONS:
        s = rx.sub(rep, s)
    return s


# ---------------------------------------------------------------------------
# depository spellings (moved here from competition so SelfNames can use them)
# ---------------------------------------------------------------------------

_CU_TAILS = ("FEDERAL CREDIT UNION", "CREDIT UNION", "FCU", "CU", "FEDERAL")
_BANK_TAILS = ("BANK & TRUST", "BANK AND TRUST", "BANK & TRUST CO", "BANK, NATIONAL ASSOCIATION",
               "BANK NATIONAL ASSOCIATION", "NATIONAL BANK", "BANK", "BK")
_CU_FORMS = ("{r} CU", "{r} FCU", "{r} CREDIT UNION", "{r} FEDERAL CREDIT UNION", "{r} FEDERAL")
_BANK_FORMS = ("{r} BANK", "{r} BK")
_MIN_STEM = 4
# A root this common names no one institution: "First National Bank" must not become FIRST BANK,
# which every First-anything bank prints (RPE matching fixes, 2026-11-05: 1798's local "First
# National Bank" claimed a FIRST BANK LOAN PMT).
GENERIC_ROOTS = frozenset((
    "FIRST", "CITIZENS", "PEOPLES", "COMMUNITY", "SECURITY", "UNITED", "AMERICAN", "NATIONAL",
    "FARMERS", "MERCHANTS", "HOME", "STATE", "CITY", "COUNTY", "FIDELITY", "CENTRAL", "SOUTHERN",
    "NORTHERN", "WESTERN", "EASTERN", "PIONEER", "HERITAGE", "LIBERTY", "GUARANTY", "FIRST STATE",
    "FIRST NATIONAL", "FIRST FEDERAL", "FIRST COMMUNITY", "FIRST CITIZENS", "CITIZENS STATE",
    "FARMERS STATE", "TEACHERS", "EMPLOYEES", "FEDERAL", "SAVINGS", "TRUST", "VALLEY", "MUTUAL"))


def depository_variants(name: str) -> set[str]:
    """The spellings a card descriptor can carry for one configured name.

    14 of 1776's 24 locals shipped a single spelling, so SCHOOLSFIRST CU,
    FIRST TECH CU, PATELCO FCU and MONTECITO BK matched nothing (#261). The
    root is the name with its depository tail removed; the family is the
    root with every tail an acquirer prints. The bare root is never a
    pattern: "SESLOC" alone is fine, "FIRST" alone claims half the world --
    and a generic root gets no family at all (GENERIC_ROOTS).
    """
    base = " ".join(str(name).upper().replace(".", "").split())
    if base.startswith("THE "):
        base = base[4:]
    out = {base}
    for tails, forms in ((_CU_TAILS, _CU_FORMS), (_BANK_TAILS, _BANK_FORMS)):
        for tail in sorted(tails, key=len, reverse=True):
            if base.endswith(" " + tail):
                root = base[: -len(tail) - 1].strip(" ,")
                if root and root not in GENERIC_ROOTS and (len(root) >= _MIN_STEM or " " in root):
                    out.update(f.format(r=root) for f in forms)
                break
    for spelling in list(out):
        if " AND " in spelling:
            out.add(spelling.replace(" AND ", " & "))
        elif " & " in spelling:
            out.add(spelling.replace(" & ", " AND "))
    return {s for s in out if s}


# ---------------------------------------------------------------------------
# where a match sits in the descriptor (RPE matching fixes, 2026-11-05)
# ---------------------------------------------------------------------------
# The matchers run on the full text, city and state included (#261), so a
# name inside the town matched as an institution: SHELL OIL HUNTINGTON BEACH
# CA was Huntington, SHELL OIL 5744 LIVE OAK FL was Live Oak Bank. And a
# finance name followed by a venue word is the venue: CAPITAL ONE ARENA, US
# BANK STADIUM, PNC PARK, CITI TRENDS.

US_STATES = frozenset((
    "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ "
    "NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC PR").split())
# A two-word town is taken only when its shape says so: SAN JOSE, NEW YORK (a first word that starts
# town names) or HUNTINGTON BEACH, LIVE OAK (a last word that ends them). Anything else keeps its
# second-to-last word, so MARCUS THEATRES MADISON WI keeps THEATRES beside MARCUS.
_CITY_FIRST = frozenset((
    "NEW SAN SANTA LOS LAS EL LA ST SAINT FT FORT PORT MT MOUNT NORTH SOUTH EAST WEST PALM BATON "
    "CEDAR SALT SIOUX GRAND LITTLE LONG CORPUS KANSAS OKLAHOMA CARSON JERSEY COLLEGE BOWLING HOT "
    "BATTLE BOWIE CAPE CORAL DEL DES ELK GREAT GLEN HIGH LAKE MOUNTAIN OCEAN OVERLAND PALO "
    "POMPANO ROUND ROCK SILVER SPRING STONE TWIN WHITE").split())
_CITY_LAST = frozenset((
    "CITY BEACH SPRINGS SPRING FALLS HILLS HEIGHTS VALLEY VILLAGE PARK LAKE LAKES RAPIDS HARBOR "
    "BAY CREEK ISLAND GROVE RIVER JUNCTION POINT RIDGE VISTA BLUFFS ROCK OAK OAKS WORTH ANGELES "
    "FRANCISCO DIEGO JOSE ANTONIO VEGAS YORK ORLEANS LOUIS PAUL CHARLES MESA GARDENS VIEW "
    "WOODS PINES PLAINS FORGE MILLS BEND HAVEN SHORES CANYON").split())


# An acquirer's town field is cut too (HUNTINGTON BE, LIVE OA): two letters or more of a last word.
_CITY_LAST_CUT = frozenset(w[:k] for w in _CITY_LAST for k in range(2, len(w)))


def _state_at(tokens: list[str], keep: frozenset) -> int | None:
    """Index of a trailing state code: "CA", "CA US", or the glued "CAUS" some acquirers print
    (GREENVILLE SCUS, FLOWOOD MSUS). A corporate tail is never a state: UPLIFT DESK CO."""
    if len(tokens) < 2:
        return None
    last = tokens[-1]
    if last == "US" and tokens[-2] in US_STATES and tokens[-2] not in keep:
        return len(tokens) - 2
    if last in US_STATES and last not in keep:
        return len(tokens) - 1
    if len(last) == 4 and last.endswith("US") and last[:2] in US_STATES:
        return len(tokens) - 1
    return None


def city_block(tokens: list[str], keep: frozenset = frozenset()) -> set[int]:
    """Token positions of the trailing "CITY ST" block, conservatively.

    The state must be a real one; the town is the word before it, and the word before that too
    only when the pair is shaped like a town (_CITY_FIRST / _CITY_LAST). A word in `keep` (a
    financial context word, a corporate tail) or a number is never part of a town: in
    PROGRESSIVE INS OH there is no town, and INS stays beside PROGRESSIVE."""
    s = _state_at(tokens, keep)
    if s is None or s < 2:
        return set()
    block = set(range(s, len(tokens)))
    i = s - 1
    if tokens[i] in keep or tokens[i].isdigit():
        return block
    block.add(i)
    j = i - 1
    if j >= 1 and tokens[j] not in keep and not tokens[j].isdigit() \
            and (tokens[j] in _CITY_FIRST or tokens[i] in _CITY_LAST or tokens[i] in _CITY_LAST_CUT):
        block.add(j)
    return block


# Three places a bank's name is printed when the bank was not paid (1100's card file, 2026-12-04). An arena carries one,
# and its till prints it cut to the field: ARMK FROST BANK, CADENCE BANK CE, M&T BANK STADIU. A payment app prints the
# person it paid: CASH APP*CHASE. And a street carries one: 30575 HUNTINGTON RD.
VENUE_OPERATORS = frozenset("ARMK AMK ARAMARK LEVY LEVY2 1LEVY 2LEVY TM TICKETMASTER MLB".split())    # caterers, ticket sellers
_ARENA_WORDS = ("ARENA", "AMPHITHEATER", "AMPHITHEATRE", "BALLPARK", "CENTER", "CENTRE", "COLISEUM", "PAVILION", "STADIUM")
_ARENA_CUT = frozenset(w[:k] for w in _ARENA_WORDS for k in range(4, len(w))) - {"BALL"}
_ARENA_STUB = frozenset(("AR", "CE"))                                # too short to read alone: only straight after BANK
PERSON_APPS = (("CASH", "APP"), ("CASHAPP",), ("VENMO",), ("ZELLE",))
# Words that can stand before the payee's name: how the money moved, never a shop.
MONEY_WORDS = frozenset(("ACH ATM AUTOPAY BILL CHECK CHECKCARD CREDIT DEBIT DBT EFT ONLINE PAYMENT PIN PMT POS PURCHASE PYMT "
                         "RECUR RECURRING SIG TO TRANSFER VISA WD WEB WIRE WITHDRAWAL XFER").split())


def house_number(tokens: list[str]) -> int:
    """Where the street address starts: the first number after the name, else the end of the description. A number
    after words that only say how the money moved is a reference (POS 1234 CHASE), so a name is needed before it."""
    for i in range(1, len(tokens)):
        if tokens[i][0].isdigit() and not all(t in MONEY_WORDS or t[0].isdigit() for t in tokens[:i]):
            return i
    return len(tokens)


def on_its_own_street(tokens: list[str], first: int, end: int) -> bool:
    """The name in the address is the business's own, cut in front: CITIZENS B 1 CITIZENS BANK WAY."""
    number, name = house_number(tokens), " ".join(tokens[first:end])
    return number < first and any(len(said) >= 6 and name.startswith(said)
                                  for said in (" ".join(tokens[k:number]) for k in (0, 1)))


def in_address(tokens: list[str], first: int, end: int) -> bool:
    """Is the name at tokens[first:end] in the street address: after the house number, in a description that ends with
    a state or has a street word beside it? 110 W HUNTINGTON ST, 15607 CHASE HILL BL, 1 FROST BANK CENTER."""
    number = house_number(tokens)
    if number >= first or on_its_own_street(tokens, first, end):
        return False
    beside = tokens[number + 1:first] + tokens[first + 1:first + 4]
    return _state_at(tokens, frozenset()) is not None or any(t in _ADDRESS_WORDS for t in beside)


def at_a_venue(tokens: list[str], first: int, end: int) -> bool:
    """The arena, not the bank on its sign: its caterer or ticket seller opens the description, or an arena word cut
    to the field follows the name."""
    if first and tokens[0] in VENUE_OPERATORS:
        return True
    nxt = tokens[end] if end < len(tokens) else ""
    return nxt in _ARENA_CUT or (nxt in _ARENA_STUB and tokens[end - 1] == "BK" and end + 1 < len(tokens))


def paid_a_person(tokens: list[str], first: int) -> bool:
    """A payment app opens the description, so the words after it are who it paid: CASH APP*CHASE, VENMO *MERRILL."""
    return any(first >= len(app) and tuple(tokens[:len(app)]) == app for app in PERSON_APPS)


def opens_description(before: list[str], more: frozenset = frozenset()) -> bool:
    """Nothing but the way the money moved, or one short processor tag (SST*, CMS-), stands before the name. A number
    after such a word is a reference, as `house_number` reads it (POS 1234 CHASE BANK); a number that opens the
    description is a house number (30575 HUNTINGTON RD), never a reference (2026-12-09)."""
    said = lambda t: t in MONEY_WORDS or t in more
    if before and said(before[0]) and all(said(t) or t[0].isdigit() for t in before):
        return True
    return all(said(t) for t in before) or (len(before) == 1 and len(before[0]) <= 3)


def _token_regex(patterns: list[str]) -> re.Pattern:
    """Whole-token alternation over NORMALISED patterns, one short token
    allowed between pattern words. 'ALLY' must not match 'ALLY LOGISTICS'...
    it will, but the false-positive list catches the known ones; the
    boundary stops 'SOFI' matching 'SOFIA'."""
    normed = sorted({normalize_core(p) for p in patterns if p}, key=len, reverse=True)
    parts = [_GAP.join(re.escape(t) for t in p.split()) for p in normed if p]
    if not parts:
        return re.compile(r"(?!x)x")            # matches nothing
    return re.compile(r"(?<![A-Z0-9])(?:" + "|".join(parts) + r")(?![A-Z0-9])")


def _first_words(patterns) -> frozenset:
    """The word each pattern begins with. A pattern starts on a whole token of the normalised text, so a text
    holding none of these words matches none of the patterns: the test that saves the regexes on most text."""
    return frozenset(n.split()[0] for n in (normalize_core(p) for p in patterns if p) if n)


def _longest_match(s: str, compiled: list):
    """(category, kind, matched text) for the longest match, or None."""
    best = None
    for name, kind, rx in compiled:
        m = rx.search(s)
        if m and (best is None or len(m.group(0)) > len(best[2])):
            best = (name, kind, m.group(0))
    return best


def _context_rule(spec: dict) -> tuple[frozenset, frozenset]:
    block = spec.get("single_token_context") or {}
    return (frozenset(normalize_core(w) for w in (block.get("context") or ())),
            frozenset(normalize_core(w) for w in (block.get("neutral_tails") or ())))


# Street-address words. 1100's acquirer prints the merchant's street address after the name
# (COINBASE 248 3RD ST OAKLAND CAUS); an address says nothing about what the business is.
_ADDRESS_WORDS = frozenset((
    "ST STREET AVE AVENUE RD ROAD DR DRIVE BLVD HWY HIGHWAY STE SUITE WAY LN LANE CIR CIRCLE PL "
    "PLZA PKWY CT N S E W NE NW SE SW PO BOX FLOOR FL FIRST SECOND THIRD FOURTH FIFTH SIXTH "
    "SEVENTH EIGHTH NINTH TENTH").split())


def _is_address(tok: str) -> bool:
    return tok in _ADDRESS_WORDS or any(ch.isdigit() for ch in tok)


def _context_prefixes(context: frozenset) -> frozenset:
    """Every 4+ letter beginning of a 5+ letter context word: FINANCI, PAYM, MORTG, CAPITA."""
    return frozenset(w[:k] for w in context if len(w) > 4 for k in range(4, len(w)))


def _word_set(spec: dict, key: str) -> frozenset:
    return frozenset(normalize_core(w) for w in (spec.get(key) or ()) if w)


def _single_token_is_supported(rest: list[str], context: frozenset, tails: frozenset,
                               needs_context: bool = False,
                               prefixes: frozenset = frozenset()) -> bool:
    """Is a one-word match specific enough to keep, given the other words of the descriptor?

    A lone token names an institution far less reliably than the dictionary
    assumes: MERRILL GARDENS is a senior-living chain, MARCUS THEATRES is a
    cinema, ANTHEM SPORTS BAR is a bar. Seventeen of twenty realistic
    descriptors matched something before this rule existed.

    `rest` is every other word, without the town, the state and bare numbers (store numbers,
    references). Kept when it carries a financial context word, or when nothing but a corporate
    tail is left -- "COINBASE" and "COINBASE INC" are the provider; "KRAKEN BURGERS" is lunch.

    The town used to be removed with merchant.strip_city, which takes the last TWO words before a
    state and so took the business's own second word with it: MARCUS THEATRES MADISON WI came out
    as MARCUS alone and matched (RPE matching fixes, 2026-11-05). city_block takes one word unless
    the pair is shaped like a town.

    `prefixes` are context words cut short by the acquirer's field width: ONEMAIN FINANCI,
    SYNCB PHONE PAYM, TRUIST MORTG, COMENITY CAPITA (1100 and 1075, 2026-11-05).

    A token in the dictionary's needs_context list (a store whose card is a product, KOHLS, MACYS;
    a name that is mostly something else) is never kept alone: KOHLS #0123 SAN JOSE CA is shopping.
    """
    if not context:
        return True
    if any(t in context or t in prefixes for t in rest):
        return True
    if needs_context:
        return bool(rest) and all(t in tails for t in rest)
    return all(t in tails for t in rest)


_STAR_LEAD = re.compile(r"^\s*([A-Z0-9][A-Z0-9.&']*)\s*\*")


def _opened_by(compiled: list) -> dict:
    """first word -> the places in `compiled` (classify_strings' category entries, their first words last) of the
    categories one of whose patterns opens with it. A text is tried only against the categories one of its own words
    can open, in their order: a category none of whose first words is in the text cannot match it, and testing every
    category against every text was most of the pass (TI speedups, 2026-12-09)."""
    at: dict = {}
    for i, entry in enumerate(compiled):
        for word in entry[3]:
            at.setdefault(word, []).append(i)
    return at


def classify_strings(cores: pd.Series, spec: dict) -> pd.DataFrame:
    """Distinct merchant cores -> (category, kind, provider).

    Named categories are consulted first; a category marked ``"fallback"`` in
    the config only when nothing named matched. Within each pass the longest
    matched text still wins, so a more specific named pattern beats a shorter
    one ("AMERICAN EXPRESS BUSINESS LOAN" stays Business Loans).

    The two passes exist because length was standing in for specificity and
    they are not the same thing. "Other Loans (lender unknown)" holds generic
    descriptors -- LOAN PAYMENT (12), LOAN PAYMT (10), LOAN PMT (8) -- every
    one of them longer than AVANT (5), so a single longest-wins pass filed
    named lenders as unknown and then published the generic descriptor as the
    provider. Competition passes no fallback categories, so its results are
    unchanged by construction.

    A false-positive phrase cancels only the match it overlaps (RPE matching fixes, 2026-11-05).
    It used to cancel the whole descriptor, so the AMAZON entry -- there to stop AMAZON STORE CARD
    swallowing every Amazon purchase -- also removed SYNCB/AMAZON, the Synchrony card payment.
    """
    fp = _token_regex(spec.get("false_positives", []))
    inbound = _token_regex(spec.get("inbound_words", []))
    # the client's own names still clear the whole descriptor: FIRSTLIGHT FCU LOAN PMT is the
    # member's own loan, and LOAN PMT beside the name must not survive as an outside lender
    own = _token_regex(spec.get("self_names", []))
    venue = _word_set(spec, "venue_words")
    needs = _word_set(spec.get("single_token_context") or {}, "needs_context")
    processors = _word_set(spec.get("single_token_context") or {}, "processor_tokens")
    strong = _word_set(spec.get("single_token_context") or {}, "strong_tokens")
    pay_prefixes = _word_set(spec.get("single_token_context") or {}, "payment_prefixes")
    named, fallback = [], []
    spelling: dict = {}          # normalised pattern -> how the dictionary spells it
    for name, c in spec["categories"].items():
        if c.get("patterns"):
            entry = (name, c.get("kind", "leakage"), _token_regex(c["patterns"]), _first_words(c["patterns"]))
            (fallback if c.get("fallback") else named).append(entry)
            for p in c["patterns"]:
                # the fullest spelling wins: ALLY FINANCIAL over ALLY FIN
                key, full = normalize_core(p), str(p).upper().strip()
                if len(full) > len(spelling.get(key, "")):
                    spelling[key] = full
    context, tails = _context_rule(spec)
    # Descriptors that name a product but no lender (AUTO LOAN, CARD PAYMENT,
    # LOAN PMT): the category is right, the provider is unknown. Without this
    # they were published as a provider in the who-they-pay tables.
    generic = frozenset(normalize_core(g) for g in spec.get("generic_descriptors") or ())

    keep = context | tails
    ctx_prefixes = _context_prefixes(context)

    def _label(text: str) -> str:
        """The provider as the dictionary spells it, not as the descriptor
        abbreviated it: BANK OF AMERICA, not BK OF AMERICA. A gap token
        inside the match is dropped to find the pattern."""
        if text in spelling:
            return spelling[text]
        toks = text.split()
        for i in range(1, len(toks) - 1):
            cand = " ".join(toks[:i] + toks[i + 1:])
            if cand in spelling:
                return spelling[cand]
        return text

    def _resolve(s: str, compiled: list, tokens: list[str], town: set[int], vetoed: list,
                 lead: str, opened_by: dict):
        """The best match that is specific enough to keep, or None.

        Every occurrence of every category is a candidate, walked longest-first; a rejected one
        does not end the search, since a shorter pattern elsewhere may still hold. A candidate is
        rejected when it overlaps a false-positive phrase, sits in the town, is followed by a
        venue word, or is one word without support (_single_token_is_supported).
        """
        seen = []
        tried = set()
        for word in tokens:
            tried.update(opened_by.get(word, ()))
        for i in sorted(tried):
            name, kind, rx, _first_words = compiled[i]
            for m in rx.finditer(s):
                seen.append((name, kind, m.group(0), m.start(), m.end()))
        for name, kind, text, a, b in sorted(seen, key=lambda c: (-len(c[2]), c[3])):
            if any(a < fb and fa < b for fa, fb in vetoed):
                continue                        # inside AMAZON, not beside it: SYNCB/AMAZON is Synchrony
            first = s.count(" ", 0, a)
            n_tok = text.count(" ") + 1
            idx = range(first, first + n_tok)
            if any(i in town for i in idx):
                continue                        # HUNTINGTON BEACH CA, LIVE OAK FL
            if in_address(tokens, first, first + n_tok) or paid_a_person(tokens, first):
                continue                        # 30575 HUNTINGTON RD, CASH APP*CHASE
            if first and n_tok > 1 and all(len(t) <= 2 and t != "BK" for t in text.split(" ")) and \
                    not opens_description(tokens[:first], context | pay_prefixes):
                continue                        # initials inside other words: HOOK M UP T is not M&T
            # PROVIDER *MERCHANT: the word before the star is the processor that took the payment --
            # AFFIRM *PELOTON, KLARNA*TARGET are buy-now-pay-later payments, as the BNPL tier
            # already counts them (R4), and VENMO *MARINA DIAZ is a Venmo payment to a person. A
            # processor_tokens word opening the descriptor is the same with the star lost:
            # KLARNA TIKTOK SHOP, KLARNA KLARNA. What follows is the merchant it paid, never context
            # and never a venue.
            head = text.split(" ")[0]
            is_processor = first == 0 and n_tok == 1 and (text == lead or text in processors)
            # a payment app opening the descriptor is followed by whoever it paid, never a venue:
            # CASH APP MARINA OAKLAND CA, PAYPAL INST XFER PIZZA HUT
            app_first = first == 0 and (head in processors or head == lead or kind == "adjacency")
            nxt = tokens[first + n_tok] if first + n_tok < len(tokens) else ""
            if nxt in venue and not app_first and not (n_tok == 1 and text in context):
                continue                        # CAPITAL ONE ARENA, US BANK STADIUM, CITI TRENDS
            if at_a_venue(tokens, first, first + n_tok) and not app_first and text not in context:
                continue                        # ARMK FROST BANK, M&T BANK STADIU
            if n_tok == 1 and not is_processor:
                before = tokens[:first]
                # the payee of a bill-pay processor: PNM SANTANDER, OPC*AVANT, CSI SYNCHRONY
                payee = bool(before) and before[-1] in pay_prefixes and \
                    all(t in pay_prefixes or t in context for t in before)
                # a coined brand name opening the descriptor is the institution whatever follows:
                # COINBASE ONE, ROBINHOOD DEBITS, SYNCB/JCPENNEY, CITIBANK, N.A. 701 E 60TH ST
                opens = all(t in context or t in pay_prefixes or (lead and t == lead) for t in before)
                if payee or (text in strong and opens):
                    return name, kind, text
                # rest leaves out the town, the street address, a repeat of the name
                # (SEZZLE INC. SEZZLE*...) and the processor before a star. Once a house number
                # follows the name, the rest is the address: CHIME 77 MAIDEN LN-SIXTH SAN FRANCISCO
                # (1100, $1.8M) -- MAIDEN is a street, not a word beside Chime.
                house = next((i for i in range(first + 1, len(tokens)) if tokens[i].isdigit()),
                             len(tokens))
                rest = [t for i, t in enumerate(tokens)
                        if i not in idx and i not in town and i < house and not _is_address(t)
                        and t != text and not (i == 0 and lead and t == lead)]
                if not _single_token_is_supported(rest, context, tails, text in needs, ctx_prefixes):
                    continue
            return name, kind, text
        return None

    any_first = frozenset().union(*(e[3] for e in named + fallback)) if named or fallback else frozenset()
    named_at, fallback_at = _opened_by(named), _opened_by(fallback)
    rows = []
    for s in cores:
        n = normalize_core(s) if s else ""
        if any_first.isdisjoint(n.split(" ")):              # no pattern can start here: most merchants
            rows.append((s, None, None, None))
            continue
        if not n or inbound.search(n) or own.search(n):
            # money coming back (a refund, a tax refund, a reversal) is not a payment to the
            # provider; the files carry no debit/credit flag, so the wording is all there is
            rows.append((s, None, None, None))
            continue
        tokens = n.split(" ")
        town = city_block(tokens, keep)
        vetoed = [(m.start(), m.end()) for m in fp.finditer(n)]
        star = _STAR_LEAD.match(str(s).upper())
        lead = normalize_core(star.group(1)) if star else ""
        best = _resolve(n, named, tokens, town, vetoed, lead, named_at) or \
            _resolve(n, fallback, tokens, town, vetoed, lead, fallback_at)
        if best:
            # a bare category word ("BROKERAGE") names the category, not a
            # provider -- publishing it as one put "BROKERAGE $633,466" at
            # the top of a who-they-pay table (#245)
            provider = UNNAMED_PROVIDER if best[2] in context or best[2] in generic else _label(best[2])
            rows.append((s, best[0], best[1], provider))
        else:
            rows.append((s, None, None, None))
    return pd.DataFrame(rows, columns=["core", "category", "kind", "provider"]).set_index("core")


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def _pct(n, d) -> float:
    return round(100 * n / d, 1) if d else 0.0


def blank_description_decline(text: pd.Series, in_base: np.ndarray, what: str) -> str | None:
    """The reason to decline, when the file names nobody, else None.

    1038 Sugar River's file (2026-11) carries a blank description, MCC, location and merchant id
    on all 187,902 rows. Every row went unmatched and the chapter published 0% leakage -- a
    finding of no leakage drawn from a file that cannot show any (RPE matching fixes, 2026-11-05).
    """
    n = int(in_base.sum())
    if not n:
        return None
    if isinstance(text.dtype, pd.CategoricalDtype):
        empty = np.append([not str(t).strip() for t in text.cat.categories], True)            # code -1: no text at all
        blank = int((empty[text.cat.codes.to_numpy()] & in_base).sum())
    else:
        blank = int(((text.fillna("").astype(str).str.strip() == "").to_numpy() & in_base).sum())
    share = _pct(blank, n)
    if share < BLANK_DESCRIPTION_DECLINE_PCT:
        return None
    return (f"{share:.0f}% of the transaction rows carry no description, so {what} cannot be "
            f"read from this file; the section is declined rather than shown as zero")


def _recency_tier(days: pd.Series, spec: dict) -> pd.Series:
    r = spec.get("recency_days", {})
    a, c, d = r.get("active", 30), r.get("cooling", 90), r.get("dormant", 365)
    return pd.cut(days, bins=[-1, a, c, d, 10**6],
                  labels=["active", "cooling", "dormant", "lapsed"]).astype(str)


def _category_pairs(leak_acc: pd.DataFrame) -> list:
    """Legacy 13: unordered pairs of leakage categories that share an
    account, counted once per account. rows: [category_a, category_b, n]."""
    names = sorted(leak_acc["category"].unique())
    held = {c: set(g["acct"]) for c, g in leak_acc.groupby("category", observed=True)}
    counts = {(a, b): len(held[a] & held[b]) for a, b in combinations(names, 2) if not held[a].isdisjoint(held[b])}
    return [[a, b, n] for (a, b), n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]


def _reach_by_category(addr_acc: pd.DataFrame) -> list:
    """Legacy 18: per addressable category, the accounts and dollars whose
    relationship is still active or cooling -- the part that can be won
    back with timely outreach. rows: [category, accounts, reachable_accounts,
    reachable_pct, dollars, reachable_dollars], largest reachable $ first."""
    rows = []
    for name, grp in addr_acc.groupby("category", observed=True):
        live = grp[grp["tier"].isin(REACHABLE_TIERS)]
        n_acc, n_live = int(grp["acct"].nunique()), int(live["acct"].nunique())
        rows.append([name, n_acc, n_live, _pct(n_live, n_acc),
                     round(float(grp["dollars"].sum())), round(float(live["dollars"].sum()))])
    rows.sort(key=lambda r: (-r[5], r[0]))
    return rows


LIST_COLUMNS = ["acct", "cif", "category", "kind", "addressable", "tier", "txns", "dollars",
                "first", "last", "months", "wallet_share", "mailable"]
MASTER_COLUMNS = ["acct_id", "cif", "list_type", "kind", "addressable", "tier", "txns", "dollars",
                  "wallet_share", "last", "mailable"]
MAILABLE_UNKNOWN = "unknown"          # the account is not in the ODD, so its flag is not known


def _list_file(name: str) -> str:
    return f"finserv_{re.sub(r'[^A-Za-z0-9]+', '_', name).strip('_').lower()}.csv"


def write_lists(ac: pd.DataFrame, categories: dict, attrs: pd.DataFrame, lists_dir: Path,
                cif_map: pd.Series | None = None) -> dict:
    """The mail lists: one CSV for EVERY category in the dictionary (a category with nobody in
    it gets its header only, so the set of files never depends on the month) and one master,
    ``finserv_master_list.csv``, one row per account per category.

    Rows are the personal-account base of the headline, the same accounts the figures count.
    ``cif`` is blank until a crosswalk (``cif_map``) is supplied; ``mailable`` is the ODD's
    ``Mailable?`` flag, or "unknown" for an account the ODD does not list."""
    lists_dir.mkdir(parents=True, exist_ok=True)
    grp = ac.copy()
    grp["addressable"] = grp["category"].map(lambda c: "yes" if categories.get(c, {}).get("addressable") else "no")
    grp["cif"] = grp["acct"].map(cif_map).fillna("") if cif_map is not None else ""
    mail = attrs["Mailable?"] if "Mailable?" in attrs.columns else pd.Series(dtype=object)
    grp["mailable"] = grp["acct"].map(mail).fillna(MAILABLE_UNKNOWN)
    extra = [c for c in attrs.columns if c not in grp.columns and c != "Mailable?"]
    written = {}
    for name in categories:
        one = grp[grp["category"] == name].sort_values(["tier", "dollars"], ascending=[True, False])
        one = one.join(attrs[extra], on="acct", how="left") if len(one) else one.reindex(columns=LIST_COLUMNS + extra)
        path = lists_dir / _list_file(name)
        one[LIST_COLUMNS + extra].to_csv(path, index=False)
        written[name] = str(path)
    master = grp.rename(columns={"acct": "acct_id", "category": "list_type"})
    master = master.sort_values(["list_type", "tier", "dollars"], ascending=[True, True, False])
    mpath = lists_dir / "finserv_master_list.csv"
    master.reindex(columns=MASTER_COLUMNS).to_csv(mpath, index=False)
    return {"finserv_lists": written, "finserv_master": str(mpath)}


# ---------------------------------------------------------------------------
# compute
# ---------------------------------------------------------------------------

_MARKETPLACE = re.compile(r"^(?:PAYPAL|PP)\s*\*\s*\S")


def marketplace_purchase(text: pd.Series) -> np.ndarray:
    """PAYPAL *MERCHANT is a purchase at that merchant settled through
    PayPal, not money moving into a wallet. The wallet forms -- PAYPAL,
    PAYPAL INST XFER, PAYPAL TRANSFER, VENMO, CASH APP, APPLE CASH -- are
    the ecosystem. On a card feed the two look alike until the star."""
    return text.str.match(_MARKETPLACE).to_numpy()


def classify_rows(df: pd.DataFrame, spec: dict) -> pd.DataFrame:
    """Per-row classification aligned to df.index: text, core, category,
    kind, provider (all held as codes), is_card. Matched on the full description text (the
    institution is found wherever it sits; the city after it does not
    matter), grouped by the core. Adjacency (P2P / fintech) is kept on every
    rail and reported apart from leakage and competitors; only a PayPal
    marketplace purchase is cleared, because that is merchant spend (#261).
    Computed once per run and shared by financial_services and competition."""
    typ = code_values(df["transaction_type"], lambda v: v.str.upper())
    is_card = typ.isin(["PIN", "SIG"]).to_numpy()
    text, core = text_and_core(df["merchant_name"])
    said = text.cat.categories                                   # every distinct text once; the rows hold its place
    table = classify_strings(said, spec)
    inbound_words = spec.get("inbound_words", [])
    inbound_rx, inbound_first = _token_regex(inbound_words), _first_words(inbound_words)

    def coming_back(t: str) -> bool:
        n = normalize_core(t)
        return not inbound_first.isdisjoint(n.split(" ")) and bool(inbound_rx.search(n))
    inbound = np.array([coming_back(t) if t else False for t in said], dtype=bool)
    at = text.cat.codes.to_numpy()
    out = {"text": text, "core": core}
    out.update(_per_row(table, at, df.index, said))
    out.update(is_card=is_card, inbound=inbound[at] if len(inbound) else np.zeros(len(df), dtype=bool))
    return pd.DataFrame(out, index=df.index)


def _per_row(table: pd.DataFrame, at: np.ndarray, index, said) -> dict:
    """category, kind and provider (the columns `table` has) as one code per row, from one answer per distinct
    text; a PayPal marketplace purchase is cleared, because that is merchant spend (#261)."""
    purchase = (table["kind"] == "adjacency").to_numpy() & marketplace_purchase(pd.Series(np.asarray(said), dtype=object))
    out = {}
    for col in ("category", "kind", "provider"):
        values = np.asarray(table[col], dtype=object)
        held = pd.Categorical(np.where(purchase, None, values))
        out[col] = pd.Series(pd.Categorical.from_codes(held.codes[at], held.categories), index=index)
    return out


def compute(df: pd.DataFrame, lenses: Lenses | None, spec: dict, anchor_end: pd.Timestamp,
            lists_dir: Path | None, warn, account_filter: pd.Index | None = None,
            key_prefix: str = "fin_", base_label: str = "all accounts",
            classification: pd.DataFrame | None = None,
            cif_map: pd.Series | None = None,
            mail_months: list[str] | None = None) -> tuple[dict, dict]:
    """Returns (metrics, outputs). outputs holds CSV paths.

    mail_months is the client's mailing calendar as "YYYY-MM" strings (the months an ODD `<tag> Mail`
    column has entries), so the monthly series can mark the months a mailing dropped.

    cif_map is an optional account id -> CIF lookup for the mail lists. No client file carries
    a member key today (ti/core/facts.py), so it is None and the cif column is written blank;
    the day a crosswalk exists it fills with no other change.

    account_filter restricts the base (e.g. personal accounts only); the
    by-lens table is always computed over every lens regardless, so the
    business and personal rows remain comparable. classification is the
    classify_rows() frame; computed here when not supplied.
    """
    out: dict = {}
    outputs: dict = {}
    if df.empty:
        return out, outputs
    out[key_prefix + "base_label"] = base_label

    if classification is None:
        classification = classify_rows(df, spec)
    core, cat, kind, provider = (classification["core"], classification["category"],
                                 classification["kind"], classification["provider"])
    is_card = classification["is_card"].to_numpy()
    is_transfer = ~is_card
    # nan_to_num: a blank amount is $0, never a NaN that poisons the
    # numpy sums (numpy does not skip NaN; round(nan) raises) -- 1585.
    amt = np.nan_to_num(df["amount"].abs().to_numpy())
    acct = code_values(df["primary_account_num"])
    in_base = acct.isin(account_filter).to_numpy() if account_filter is not None \
        else np.ones(len(df), dtype=bool)
    matched = cat.notna().to_numpy()

    declined = blank_description_decline(classification["text"], in_base,
                                         "who the accounts pay")
    if declined:
        out[key_prefix + "declined"] = declined
        out[key_prefix + "accounts_total"] = int(acct[in_base].nunique())
        warn(f"financial services: {declined}")
        return out, outputs

    total_accounts = int(acct[in_base].nunique())
    transfer_dollars = float(amt[is_transfer & in_base].sum())

    # ---- internal transfers (SelfNames): reported, then excluded ----------
    # Whole book, once (on the fin_ pass), so the number is visible instead
    # of the rows silently vanishing into the false-positive list.
    self_names = spec.get("self_names") or []
    if self_names and key_prefix == "fin_":
        srx = _token_regex(self_names)
        hit_cores = pd.Index([c for c in distinct(core) if c and srx.search(normalize_core(c))])
        if len(hit_cores):
            smask = core.isin(hit_cores).to_numpy()
            stab = classify_strings(hit_cores, {"categories": {
                n: {"kind": "self", "patterns": [n]} for n in self_names},
                "false_positives": []})
            # positional throughout: core's index is df's, which need not be 0..n-1 (the
            # old Series(range(n))[mask].groupby(labelled) paired rows by label and misfiled them)
            pos = np.flatnonzero(smask)
            sname = np.full(len(core), None, dtype=object)
            sname[pos] = pd.Series(np.asarray(core[smask]), dtype=object).map(stab["category"]).to_numpy()
            acct_arr = acct.cat.codes.to_numpy()
            rows = []
            for n in pd.unique(sname[pos]):
                if not isinstance(n, str):
                    continue
                idx = pos[sname[pos] == n]
                rows.append([n, int(pd.unique(acct_arr[idx]).size), len(idx),
                             round(float(amt[idx].sum()))])
            rows.sort(key=lambda r: -r[3])
            out[key_prefix + "self"] = {
                "names_configured": spec.get("self_names_configured") or self_names,
                "accounts": int(acct[smask].nunique()),
                "txns": int(smask.sum()),
                "dollars": round(float(amt[smask].sum())),
                "pct_of_transfer_dollars": (
                    _pct(float(amt[smask & is_transfer].sum()),
                         float(amt[is_transfer].sum()))
                    if float(amt[is_transfer].sum()) else None),
                "by_name": rows,
                "note": "internal transfers -- excluded from every leakage, "
                        "competition and review table"}
    if "inbound" in classification:
        inbound = classification["inbound"].to_numpy() & in_base
        out[key_prefix + "inbound_excluded"] = {
            "txns": int(inbound.sum()), "dollars": round(float(amt[inbound].sum())),
            "note": "refunds, tax refunds, rebates and reversals by their wording -- money coming "
                    "back, never a payment to the provider; the files carry no debit/credit flag"}
    out[key_prefix + "categories_n"] = len(spec["categories"])
    out[key_prefix + "patterns_n"] = int(sum(len(c.get("patterns", [])) for c in spec["categories"].values()))
    out[key_prefix + "matched_rows"] = int((matched & in_base).sum())
    out[key_prefix + "matched_rows_pct"] = _pct(int((matched & in_base).sum()), int(in_base.sum()))
    leak = matched & (kind == "leakage").to_numpy()
    adj = matched & (kind == "adjacency").to_numpy()
    out[key_prefix + "leakage_dollars"] = round(float(amt[leak & in_base].sum()))
    # None, not 0.0, when the file carries no transfer rail: a share of a
    # denominator that does not exist is not a finding (#245)
    out[key_prefix + "leakage_pct_of_transfer_dollars"] = (
        _pct(float(amt[leak & is_transfer & in_base].sum()), transfer_dollars)
        if transfer_dollars else None)
    out[key_prefix + "adjacency_dollars"] = round(float(amt[adj & in_base].sum()))
    out[key_prefix + "accounts_total"] = total_accounts
    out[key_prefix + "accounts_total_note"] = (f"{base_label} in the window -- the "
                                               f"denominator of every headline rate "
                                               f"in this section")

    # ---- per account x category ------------------------------------------
    m = pd.DataFrame({
        "acct": np.asarray(acct[matched]), "category": np.asarray(cat[matched]),
        "kind": np.asarray(kind[matched]), "provider": np.asarray(provider[matched]),
        "amount": amt[matched], "date": df["transaction_date"].to_numpy()[matched],
        "card": is_card[matched],
    })
    if m.empty:
        warn("financial services: no transaction matched the dictionary")
        return out, outputs
    per_acct_total = plain(pd.Series(amt[is_transfer]).groupby(acct.array[is_transfer], observed=True).sum())

    m["month"] = month_starts(m["date"])
    g = m.groupby(["acct", "category"], observed=True)
    ac = g.agg(txns=("amount", "size"), dollars=("amount", "sum"),
               first=("date", "min"), last=("date", "max"),
               months=("month", "nunique"),
               card_share=("card", "mean")).reset_index()
    ac["recency_days"] = (anchor_end - ac["last"]).dt.days
    ac["tier"] = _recency_tier(ac["recency_days"], spec)
    new_days = spec.get("new_leakage_days", 90)
    stop_days = spec.get("stopped_after_days", 90)
    ac["is_new"] = (anchor_end - ac["first"]).dt.days <= new_days
    ac["is_stopped"] = (ac["recency_days"] > stop_days) & (ac["months"] >= MIN_MONTHS_FOR_STOPPED)
    ac["wallet_share"] = (ac["dollars"] / ac["acct"].map(per_acct_total)).clip(upper=1.0) * 100
    kinds = {name: c.get("kind", "leakage") for name, c in spec["categories"].items()}
    addressable = {name for name, c in spec["categories"].items() if c.get("addressable")}
    ac["kind"] = ac["category"].map(kinds)

    # Full-book tables feed the by-lens comparison; the base (e.g. personal
    # only) feeds every headline table, profile, P2P block and list.
    ac_all, m_all = ac, m
    if account_filter is not None:
        ac = ac[ac["acct"].isin(account_filter)]
        m = m[m["acct"].isin(account_filter)]

    # ---- 1. by category --------------------------------------------------
    rows = []
    for name, grp in ac.groupby("category", observed=True):
        n_acc = int(grp["acct"].nunique())
        # wallet_share is 0/0 = NaN for zero-dollar accounts (blank source
        # amounts); an all-NaN group must report None, not NaN -- and
        # .median() on all-NaN spams numpy's 'Mean of empty slice' warning
        ws = grp["wallet_share"]
        rows.append([name, n_acc, _pct(n_acc, total_accounts), int(grp["txns"].sum()),
                     round(float(grp["dollars"].sum())),
                     round(float(grp["dollars"].sum()) / n_acc) if n_acc else 0,
                     kinds.get(name, "leakage"), name in addressable,
                     round(float(ws.median()), 1) if ws.notna().any() else None,
                     round(float(grp["card_share"].mean() * 100), 1)])
    rows.sort(key=lambda r: (r[6] != "leakage", -r[4]))
    out[key_prefix + "by_category"] = rows
    out[key_prefix + "by_category_columns"] = ["category", "accounts", "pct_of_accounts", "txns", "dollars",
                                      "dollars_per_acct", "kind", "addressable",
                                      "median_wallet_share_pct", "card_rail_pct"]

    # ---- subtypes: a category split by the line its provider writes (Insurance: auto / home /
    # life / health). From the dictionary's "subtypes"; a pattern in none is "Unspecified".
    subtype_rows = {}
    m_base = m if account_filter is None else m[m["acct"].isin(account_filter)]
    for name, c in spec["categories"].items():
        if not c.get("subtypes"):
            continue
        grp = m_base[m_base["category"] == name]
        if grp.empty:
            continue
        lookup = {}
        for sub, pats in c["subtypes"].items():
            for p in pats:
                lookup[str(p).upper().strip()] = sub
                lookup.setdefault(normalize_core(str(p)), sub)
        prov = grp["provider"].astype(str)
        sub_of = prov.map(lambda v: lookup.get(v.upper().strip(), lookup.get(normalize_core(v), UNSPECIFIED)))
        cat_accts, cat_dollars = grp["acct"].nunique(), float(grp["amount"].sum())
        rows_s = []
        for sub, g in grp.groupby(sub_of.to_numpy(), sort=False):
            top = g.groupby("provider", observed=True)["amount"].sum().sort_values(ascending=False)
            rows_s.append([sub, int(g["acct"].nunique()), _pct(int(g["acct"].nunique()), cat_accts),
                           int(len(g)), round(float(g["amount"].sum())),
                           _pct(float(g["amount"].sum()), cat_dollars),
                           [str(x) for x in top.index[:3]]])
        rows_s.sort(key=lambda r: (r[0] == UNSPECIFIED, -r[4]))
        subtype_rows[name] = rows_s
    if subtype_rows:
        out[key_prefix + "subtypes"] = subtype_rows
        out[key_prefix + "subtypes_columns"] = ["subtype", "accounts", "pct_of_category_accounts", "txns",
                                                "dollars", "pct_of_category_dollars", "top_providers"]
        out[key_prefix + "subtypes_note"] = ("an account can pay more than one line, so subtype accounts can "
                                             "add to more than the category's; dollars add exactly")

    leak_acc = ac[ac["kind"] == "leakage"]
    addr_acc = ac[ac["category"].isin(addressable)]
    leak_ids = pd.Index(leak_acc["acct"].unique())
    addr_ids = pd.Index(addr_acc["acct"].unique())
    out[key_prefix + "leaking_accounts"] = len(leak_ids)
    out[key_prefix + "leaking_pct"] = _pct(len(leak_ids), total_accounts)
    out[key_prefix + "addressable_accounts"] = len(addr_ids)
    out[key_prefix + "addressable_pct"] = _pct(len(addr_ids), total_accounts)
    out[key_prefix + "addressable_dollars"] = round(float(addr_acc["dollars"].sum()))
    active_addr = addr_acc[addr_acc["tier"].isin(["active", "cooling"])]
    out[key_prefix + "addressable_active_accounts"] = int(active_addr["acct"].nunique())

    # ---- one printed definition of "leaking" (fs-03) -----------------------------
    # The headline counts ANY leakage; the by-lens table counts ADDRESSABLE categories only, so the
    # two read as 42% and 18% on 1798. Both, side by side, with the base and the dollars.
    adj_acc = ac[ac["kind"] == "adjacency"]
    out[key_prefix + "definitions"] = {
        "base_label": base_label, "base_accounts": total_accounts,
        "file_accounts": int(acct.nunique()),
        "any": {"accounts": len(leak_ids), "pct": _pct(len(leak_ids), total_accounts),
                "dollars": round(float(leak_acc["dollars"].sum()))},
        "addressable": {"accounts": len(addr_ids), "pct": _pct(len(addr_ids), total_accounts),
                        "dollars": round(float(addr_acc["dollars"].sum()))},
        "adjacency": {"accounts": int(adj_acc["acct"].nunique()),
                      "pct": _pct(int(adj_acc["acct"].nunique()), total_accounts),
                      "dollars": round(float(adj_acc["dollars"].sum()))},
        "note": ("any = every leakage category; addressable = the categories the institution "
                 "offers; adjacency (P2P, fintech wallets) is reported apart and never added"),
    }

    # ---- 2. who they pay: top providers per category, concentration ------
    providers, concentration = {}, []
    for name, grp in m.groupby("category", observed=True):
        pg = grp.groupby("provider", observed=True).agg(accts=("acct", "nunique"), dollars=("amount", "sum"))
        pg = pg.sort_values("dollars", ascending=False)
        providers[name] = [[p, int(r.accts), round(float(r.dollars))] for p, r in pg.head(TOP_PROVIDERS).iterrows()]
        tot = float(pg["dollars"].sum())
        concentration.append([name, int(len(pg)), _pct(float(pg["dollars"].head(3).sum()), tot)])
    out[key_prefix + "top_providers"] = providers
    out[key_prefix + "provider_concentration"] = sorted(concentration, key=lambda r: -r[2])

    # ---- 3. recency; 4. new vs recurring vs stopped -----------------------
    rec, dyn = [], []
    for name, grp in ac.groupby("category", observed=True):
        t = grp["tier"].value_counts()
        rec.append([name] + [int(t.get(k, 0)) for k in ("active", "cooling", "dormant", "lapsed")])
        dyn.append([name, int(grp["is_new"].sum()), int((~grp["is_new"] & ~grp["is_stopped"]).sum()),
                    int(grp["is_stopped"].sum())])
    out[key_prefix + "recency"] = rec
    out[key_prefix + "new_recurring_stopped"] = dyn

    # ---- monthly trend per category (fs-04) -----------------------------------------
    # The window's own months, one row per category: accounts paying and dollars. The trend
    # compares the last three months with the three before, so a seasonal category (insurance
    # renewals, tax) reads as seasonal only once a year is on file (peak_month).
    mm = m.assign(month=months_of(m["date"]))
    # the axis is the file's months, not the matched rows' months: a month with no match reads zero
    months = sorted(months_of(df["transaction_date"][in_base]).dropna().unique())
    out[key_prefix + "months"] = [str(p) for p in months]
    if mail_months:
        window = {str(p) for p in months}
        out[key_prefix + "mail_months"] = sorted({m for m in mail_months if m in window})
    series, trend = {}, []
    for name, grp in mm.groupby("category", observed=True):
        g = grp.groupby("month").agg(accounts=("acct", "nunique"), dollars=("amount", "sum"))
        series[name] = [[str(p), int(g.loc[p, "accounts"]), round(float(g.loc[p, "dollars"]))]
                        if p in g.index else [str(p), 0, 0] for p in months]
        if len(months) >= 6:
            last = float(g["dollars"].reindex(months[-3:]).fillna(0).sum())
            prior = float(g["dollars"].reindex(months[-6:-3]).fillna(0).sum())
            peak = str(g["dollars"].idxmax()) if len(months) >= 12 and len(g) else None
            trend.append([name, round(last), round(prior),
                          round((last - prior) / prior * 100, 1) if prior else None, peak])
    out[key_prefix + "monthly"] = series
    if trend:
        out[key_prefix + "trend"] = sorted(trend, key=lambda r: -r[1])
        out[key_prefix + "trend_columns"] = ["category", "last_3_months", "prior_3_months",
                                             "change_pct", "peak_month"]
        out[key_prefix + "trend_note"] = (f"last three months ({months[-3]} to {months[-1]}) against the "
                                          f"three before; peak_month needs 12 months on file")

    # ---- multi-category ------------------------------------------------------
    per_acct_cats = leak_acc.groupby("acct")["category"].nunique()
    out[key_prefix + "multi_category"] = [[int(k), int(v)] for k, v in per_acct_cats.value_counts().sort_index().items()]
    out[key_prefix + "multi_category_pct"] = _pct(int((per_acct_cats >= 2).sum()), len(leak_ids))

    # ---- which services travel together; what is still within reach ---------
    out[key_prefix + "category_pairs"] = _category_pairs(leak_acc)
    out[key_prefix + "category_pairs_columns"] = ["category_a", "category_b", "accounts"]
    reach = _reach_by_category(addr_acc)
    out[key_prefix + "reach"] = reach
    out[key_prefix + "reach_columns"] = ["category", "accounts", "reachable_accounts",
                                          "reachable_pct", "dollars", "reachable_dollars"]
    out[key_prefix + "reach_dollars"] = int(sum(r[5] for r in reach))

    # ---- 5. by lens ----------------------------------------------------------
    txn_accounts = distinct(acct)
    if lenses is not None:
        by_lens, by_lens_cat = [], []
        top_cats = [r[0] for r in rows if r[6] == "leakage"][:TOP_CATEGORIES_BY_LENS]
        addr_all = ac_all[ac_all["category"].isin(addressable)]
        addr_ids_all = pd.Index(addr_all["acct"].unique())
        adj_ids = pd.Index(ac_all[ac_all["kind"] == "adjacency"]["acct"].unique())
        for ln in lenses.names():
            # Denominator: accounts in the lens that transact in the window,
            # not every account in the ODD (which includes closed ones).
            ids = lenses.ids(ln).intersection(txn_accounts)
            n = len(ids)
            if not n:
                continue
            leakers = addr_ids_all.intersection(ids)
            adj_in = adj_ids.intersection(ids)
            dollars = float(addr_all[addr_all["acct"].isin(leakers)]["dollars"].sum())
            by_lens.append([ln, lenses.label(ln), n, len(leakers), _pct(len(leakers), n),
                            round(dollars / len(leakers)) if len(leakers) else 0,
                            len(adj_in), _pct(len(adj_in), n)])
            for c in top_cats:
                cid = pd.Index(ac_all[ac_all["category"] == c]["acct"].unique()).intersection(ids)
                by_lens_cat.append([ln, c, len(cid), _pct(len(cid), n)])
        out[key_prefix + "by_lens"] = by_lens
        # The by-lens numerator is ADDRESSABLE categories only (the headline
        # leaking_pct counts any leakage) -- the columns say so.
        out[key_prefix + "by_lens_columns"] = ["lens", "label", "accounts", "addressable",
                                      "addressable_pct", "dollars_per_addressable_acct",
                                      "p2p_or_fintech", "p2p_or_fintech_pct"]
        out[key_prefix + "by_lens_note"] = ("addressable categories only; base = accounts "
                                            "in the lens that transacted in the window")
        out[key_prefix + "by_lens_category"] = by_lens_cat
        resp = next((r for r in by_lens if r[0] == "responders"), None)
        ctrl = next((r for r in by_lens if r[0] == "mailed_nonresp"), None)
        if resp and ctrl:
            out[key_prefix + "responder_leak_gap_pp"] = round(resp[4] - ctrl[4], 1)
            # The raw gap is partly an activity artifact: busier accounts hit
            # more counterparties on every rail. The conditioned gap compares
            # only accounts with a real transfer habit, so it is the one to
            # quote as a program contrast.
            xfer_counts = counts_of(acct[is_transfer])
            habitual = pd.Index(xfer_counts[xfer_counts >= MIN_TRANSFER_TXNS_FOR_GAP].index)
            cond = []
            for ln in ("responders", "mailed_nonresp"):
                ids = lenses.ids(ln).intersection(txn_accounts).intersection(habitual)
                if not len(ids):
                    cond = None
                    break
                cond.append(_pct(len(addr_ids_all.intersection(ids)), len(ids)))
            if cond:
                out[key_prefix + "responder_leak_gap_conditioned_pp"] = round(cond[0] - cond[1], 1)
                out[key_prefix + "responder_leak_gap_note"] = (
                    f"raw gap includes an activity artifact; conditioned gap compares "
                    f"accounts with >= {MIN_TRANSFER_TXNS_FOR_GAP} transfer txns in the "
                    f"window (responders {cond[0]}% vs control {cond[1]}%)")
        for special, key in (("recently_inactive", key_prefix + "at_risk_leaking"), ("new_accounts", key_prefix + "new_accounts_leaking")):
            if special in lenses.masks:
                ids = lenses.ids(special).intersection(txn_accounts)
                hit = addr_ids_all.intersection(ids)
                out[key] = {"accounts": len(ids), "leaking": len(hit), "pct": _pct(len(hit), len(ids))}

        # ---- 5b. by member age, account age and branch (R5) -------------------
        # Every leakage category (not only the addressable ones the by-lens
        # table counts): "pays an outside financial product", per band.
        leak_all = ac_all[ac_all["kind"] == "leakage"][["acct", "category", "dollars"]]
        out.update(band_lenses.family_cuts(
            lenses, txn_accounts, leak_all, "category", key_prefix,
            ("age_band", "tenure_band", "branch"), warn,
            "an outside financial product"))

        # Private (popped before metrics.json): whole-book addressable rows
        # for the deposit-flight overlay.
        if key_prefix == "fin_":
            out["_addressable_accounts"] = addr_all[["acct", "category", "dollars"]]                 .values.tolist()

        # ---- leakers' profile from the ODD ------------------------------------
        attrs = lenses.attrs
        prof = []
        for name, grp in addr_acc.groupby("category", observed=True):
            ids = pd.Index(grp["acct"].unique()).intersection(attrs.index)
            if len(ids) < 20:
                continue
            a = attrs.loc[ids]
            bal = pd.to_numeric(a.get("Curr Bal"), errors="coerce") if "Curr Bal" in a.columns else None
            resp_flag = a["Response Grouping"].isin(["SO-SR", "MO-SR", "MR"]) if "Response Grouping" in a.columns else None
            prof.append([name, len(ids),
                         round(float(bal.median())) if bal is not None and bal.notna().any() else None,
                         round(float(bal.sum())) if bal is not None else None,
                         round(float(a["tenure_years"].median()), 1) if "tenure_years" in a.columns else None,
                         _pct(int(resp_flag.sum()), len(ids)) if resp_flag is not None else None])
        out[key_prefix + "leakers_profile"] = prof
        out[key_prefix + "leakers_profile_columns"] = ["category", "accounts", "median_balance",
                                              "total_balance", "median_tenure_yrs", "responder_pct"]
        # what the leakers already hold with us: the product they pay elsewhere for is the one
        # they have not bought here, so the list can say what to offer (fs-04)
        if "Prod Desc" in attrs.columns:
            hold = []
            for name, grp in addr_acc.groupby("category", observed=True):
                ids = pd.Index(grp["acct"].unique()).intersection(attrs.index)
                if len(ids) < 20:
                    continue
                vc = attrs.loc[ids, "Prod Desc"].dropna().astype(str).value_counts().head(3)
                hold.append([name, len(ids), [[k, int(v)] for k, v in vc.items()]])
            out[key_prefix + "leakers_hold"] = hold
            out[key_prefix + "leakers_hold_columns"] = ["category", "accounts", "top_products_held"]

    # ---- P2P and fintech, singled out -------------------------------------------
    for label, key in (("P2P Transfers", key_prefix + "p2p"), ("Fintech / Neobanks", key_prefix + "fintech")):
        grp = ac[ac["category"] == label]
        if len(grp):
            ids = pd.Index(grp["acct"].unique())
            prov = m[m["category"] == label].groupby("provider", observed=True).agg(
                accts=("acct", "nunique"), dollars=("amount", "sum")).sort_values("dollars", ascending=False)
            out[key] = {"accounts": len(ids), "pct_of_accounts": _pct(len(ids), total_accounts),
                        "txns": int(grp["txns"].sum()), "dollars": round(float(grp["dollars"].sum())),
                        "dollars_per_acct": round(float(grp["dollars"].sum()) / len(ids)),
                        "providers": [[p, int(r.accts), round(float(r.dollars))] for p, r in prov.head(8).iterrows()]}
            if lenses is not None:
                out[key]["by_lens"] = [[ln, len(ids.intersection(lenses.ids(ln))),
                                        _pct(len(ids.intersection(lenses.ids(ln))),
                                             len(lenses.ids(ln).intersection(txn_accounts)))]
                                       for ln in lenses.names() if len(lenses.ids(ln).intersection(txn_accounts))]

    # ---- biggest unmatched transfer counterparties, regardless of tokens ------
    # (Capital One and Chase card payments carried no finserv token and were
    # invisible to the review queue on 1615's first run.)
    if "merchant_key" in df.columns:
        um = (~pd.Series(matched, index=df.index)) & pd.Series(is_transfer & in_base, index=df.index)
        keys = code_values(df["merchant_key"])[um]
        top = plain(pd.DataFrame({"k": keys, "amount": amt[um.to_numpy()]}).groupby("k", observed=True).agg(
            txns=("amount", "size"), accts=("amount", "size"), dollars=("amount", "sum")))
        top = top[~top.index.isin(["(no description)", "nan", ""])].sort_values("dollars", ascending=False)
        out[key_prefix + "unmatched_top"] = [[k, int(r.txns), round(float(r.dollars))] for k, r in top.head(20).iterrows()]

    # ---- review queue: finserv-looking strings the dictionary missed ----------
    tokens = spec.get("review_tokens", [])
    if tokens:
        rx = _token_regex(tokens)
        ignore = spec.get("review_ignore") or []
        irx = _token_regex(ignore) if ignore else None
        unmatched = distinct(core[provider.isna()])            # never matched (card-rail adjacency is matched)
        cand = [s for s in unmatched if s and rx.search(normalize_core(s))
                and not (irx and irx.search(normalize_core(s)))]
        if cand:
            mask = core.isin(cand) & ~pd.Series(matched, index=core.index) & pd.Series(in_base, index=core.index)
            q = plain(pd.DataFrame({"core": core[mask], "amount": amt[mask.to_numpy()]}).groupby("core", observed=True).agg(
                txns=("amount", "size"), dollars=("amount", "sum"))).sort_values("dollars", ascending=False)
            out[key_prefix + "review_queue"] = [[s, int(r.txns), round(float(r.dollars))] for s, r in q.head(REVIEW_QUEUE).iterrows()]
            out[key_prefix + "review_queue_dollars"] = round(float(q["dollars"].sum()))
            if lists_dir is not None and key_prefix == "fin_":
                lists_dir.mkdir(parents=True, exist_ok=True)
                rq = lists_dir / "finserv_review_queue.csv"
                q.reset_index().rename(columns={"core": "descriptor"}).to_csv(rq, index=False)
                outputs["finserv_review_queue"] = str(rq)

    # ---- coverage: how much of the file the dictionary can see (fs-03) ---------------
    base_rows = int(in_base.sum())
    base_dollars = float(amt[in_base].sum())
    matched_dollars = float(amt[matched & in_base].sum())
    out[key_prefix + "coverage"] = {
        "rows": base_rows, "matched_rows": int((matched & in_base).sum()),
        "matched_rows_pct": _pct(int((matched & in_base).sum()), base_rows),
        "dollars": round(base_dollars), "matched_dollars": round(matched_dollars),
        "matched_dollars_pct": _pct(matched_dollars, base_dollars),
        "card_rows": int((is_card & in_base).sum()), "transfer_rows": int((is_transfer & in_base).sum()),
        "wallet_share_available": bool(transfer_dollars),
        "review_queue_dollars": out.get(key_prefix + "review_queue_dollars", 0),
        "note": ("matched = leakage or adjacency; most card rows are ordinary merchants, so the "
                 "row rate is low by design; the review queue is the part that matters"),
    }

    # ---- mail lists: one CSV per category (all of them) and one master -----------
    if lists_dir is not None and lenses is not None:
        outputs.update(write_lists(ac, spec["categories"], lenses.attrs, lists_dir, cif_map))
    return out, outputs
