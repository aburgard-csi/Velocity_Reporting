"""
attrition_behaviors.py — every account's behaviors joined to whether it closed and whether it is fading.

New to RPE (not a v5 port). One table, one row per ODD account (`account_table`), holds every behavior the
build already measures per account and both outcomes; every `anr_*` figure is read from it, so no two of them
can disagree about an account. Nothing is classified again here:

  institution paid      competition_layers.classify_cards (the registry tiers)
  product paid for      financial_services.classify_rows  (the row classification every section shares)
  merchant category     merchants._categorize and its parent categories
  recurring charges     card_behavior._tokens
  deposits              deposits_input's monthly totals, core.facts.deposit_windows
  account facts         core.facts.build_facts
  health                retention.classify_health (the Retention figures' own)

Design. The split is the window end less `SPLIT_MONTHS` months, as in the Competition layers' own attrition
line. Behaviors are read before it, closure after it, so a behavior can never be the closing itself. The
accounts compared are the ones open at the split. Health is read at the window end, on the ODD's last six
months of spend, which do not overlap the behavior months. An association, not a cause.

Rules, each learned on a real book:

  * a rate needs MIN_BASE accounts; a ratio also needs MIN_EVENTS closures (or fading accounts) both with and
    without the behavior. The count is always beside it.
  * transaction behaviors compare card-active accounts with and without the behavior; account and deposit
    behaviors compare across every account.
  * the overdraft limit is read OD_LEAD_MONTHS before the split: it is withdrawn over the last three to four
    months before closing, so read at the split it is partly the closing itself.
  * 'probable direct deposit' is not used: it is measured over the whole file, months after the split included.
  * ARS groups are as of the split, so an account that closed before mailing began is not "not mailed".
  * a closing month BATCH_RATIO times the median month is shown with and without: it can be a clean-up the
    institution ran, not accounts leaving.

Inputs only through the caller (`ti/txn_sections.attrition_behaviors`). No path, client id or name here.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ti.compat import code_values
from . import competition_layers as CL
from .loader import join_codes

MIN_BASE = 50
MIN_EVENTS = 10
OD_LEAD_MONTHS = 3
BATCH_RATIO = 1.75
SPLIT_MONTHS = 6
HEAVY_SHARE = 0.20
SLOWING = 0.80
DISTANCE = [(5, "0-5 mi"), (25, "5-25 mi"), (50, "25-50 mi"), (100, "50-100 mi")]      # as the layers' distance table
NO_BRANCH_NEAR = "no branch near"
RESPONDED, NO_RESPONSE, NOT_MAILED = "Responded", "Mailed, no response", "Not mailed"
COLUMNS = ["family", "behavior", "group", "accounts", "count", "with_pct", "without_pct", "ratio"]


# ------------------------------------------------------------------------------------------ the account table
def accounts(ctx) -> pd.DataFrame:
    """One row per ODD account: facts, groups as of the split, health at the window end, and the two outcomes."""
    from ti.core.facts import build_facts
    from ti.core.odd_transform import TransformConfig, _is_response, month_columns
    from ti.core.periods import columns_for, split_tag
    from ti.core.subsets import has_debit
    from ti.monthly_analysis import rege, retention as R

    frame, config, warn = ctx.frame, ctx.config or {}, ctx.warn
    end = pd.Timestamp(ctx.anchor_ts)
    mid = end - pd.DateOffset(months=SPLIT_MONTHS)
    facts = build_facts(frame, config, ctx.anchor)
    f = facts.frame.copy()
    swipe_cols, swipe_ratio = columns_for(frame.columns, "Swipes"), None
    if len(swipe_cols) >= R.RECENT_MONTHS + R.PRIOR_MONTHS:
        sm = frame[swipe_cols].apply(pd.to_numeric, errors="coerce").fillna(0).values
        recent = pd.Series(sm[:, -R.RECENT_MONTHS:].mean(axis=1), index=frame.index)
        prior = pd.Series(sm[:, -(R.RECENT_MONTHS + R.PRIOR_MONTHS):-R.RECENT_MONTHS].mean(axis=1), index=frame.index)
        swipe_ratio = (recent / prior.where(prior > 0))
    f["carded"] = has_debit(frame)
    f["health"] = R.classify_health(f["spend_recent"].fillna(0), f["spend_prior"].fillna(0), f["months_quiet"],
                                    f["carded"], swipe_ratio)
    f["at_risk"] = R.at_risk_mask(f["health"])

    cfg, upto = TransformConfig(), (mid.year, mid.month)
    mailed, responded = (pd.Series(False, index=frame.index) for _ in range(2))
    resp_by = {(split_tag(c)[0].year, split_tag(c)[0].month): c for c in month_columns(frame, "Resp")}
    waves = []
    for col in month_columns(frame, "Mail"):
        m = split_tag(col)[0]
        if (m.year, m.month) > upto:
            continue
        waves.append(col.split()[0])
        mailed |= frame[col].notna() & (frame[col].astype(str).str.strip() != "")
        answer = resp_by.get((m.year, m.month))
        if answer is not None:
            responded |= _is_response(frame[answer], cfg)
    f["ars_group"] = np.where(responded & mailed, RESPONDED, np.where(mailed, NO_RESPONSE, NOT_MAILED))

    tag = mid.strftime("%b%y")
    if f"{tag} Reg E Code" in frame.columns:
        f["rege_opt_in"] = rege.classify(frame[f"{tag} Reg E Code"], config, lambda _m: None) == rege.OPT_IN
    else:
        warn(f"attrition behaviors: the ODD has no '{tag} Reg E Code' column; the Reg E behavior is not built")
    od_end = (mid - pd.DateOffset(months=OD_LEAD_MONTHS)) + pd.offsets.MonthEnd(0)
    od_tag = od_end.strftime("%b%y")
    if f"{od_tag} OD Limit" in frame.columns:
        f["od_limit"] = pd.to_numeric(frame[f"{od_tag} OD Limit"], errors="coerce").fillna(0) > 0
        f["od_measurable"] = f["opened"] <= od_end
    else:
        warn(f"attrition behaviors: the ODD has no '{od_tag} OD Limit' column; the overdraft-limit behavior is not built")
    f["tenure_years"] = (mid - f["opened"]).dt.days / 365.2425

    closed = f["closed"]
    f["in_cohort"] = (f["opened"] <= mid) & (closed.isna() | (closed >= mid))
    f["closed_after"] = f["in_cohort"] & closed.notna() & (closed >= mid) & (closed <= end + pd.Timedelta(days=31))
    f["open_at_end"] = closed.isna() | (closed > end)
    ics = set()
    if ctx.lenses is not None and "ics" in ctx.lenses.names():
        ics = {str(a) for a in ctx.lenses.ids("ics")}
    f["ics"] = f["account_id"].astype(str).isin(ics)
    f["eligible"] = f.index.isin(ctx.subsets.eligible.index)
    twice = int(f["account_id"].duplicated().sum())
    if twice:
        warn(f"attrition behaviors: {twice:,} ODD rows share an account with another row; the first is kept")
    f = f[~f["account_id"].duplicated()].set_index("account_id", drop=False)
    f.attrs.update(waves=waves, od_month=od_tag, mid=mid, end=end)
    return f


def _held(accounts, index) -> np.ndarray:
    """True for the accounts of `index` that appear in a coded column of rows."""
    at = index.get_indexer(accounts.cat.categories)[np.unique(accounts.cat.codes.to_numpy())]
    out = np.zeros(len(index), dtype=bool)
    out[at[at >= 0]] = True
    return out


def _held_by(accounts, labels, index) -> dict:
    """{label: the accounts of `index` with a row of that label}, read in one pass over the rows."""
    cats = labels.cat.categories
    row, col = index.get_indexer(accounts.cat.categories)[accounts.cat.codes.to_numpy()], labels.cat.codes.to_numpy()
    ok = (row >= 0) & (col >= 0)
    grid = np.zeros((len(index), len(cats)), dtype=bool)
    grid[row[ok], col[ok]] = True
    return {c: grid[:, i] for i, c in enumerate(cats) if grid[:, i].any()}


def _card_behaviors(acc, sub, nearest, mid):
    """Card use and the institutions paid before the split. `sub` is competition_layers.classify_cards' rows."""
    out = pd.DataFrame(index=acc.index)
    s = sub[(sub["date"] < mid).to_numpy()]
    month = s["date"].to_numpy().astype("datetime64[M]").astype("datetime64[ns]")
    out["card_active"] = _held(s["acct"], acc.index)
    g = s.assign(month=month).groupby("acct", observed=True)
    dollars = g["amt"].sum()
    dollars.index = pd.Index(np.asarray(dollars.index), dtype=object)

    def per(x):
        x.index = dollars.index
        return x.reindex(out.index)
    out["card_dollars"] = dollars.reindex(out.index).fillna(0.0)
    out["card_txns_per_month"] = per(g.size() / max(len(np.unique(month)), 1)).fillna(0.0)
    out["card_months_active"] = per(g["month"].nunique()).fillna(0).astype(int)
    pin = s[(s["type"] == "PIN").to_numpy()].groupby("acct", observed=True)["amt"].sum()
    pin.index = pd.Index(np.asarray(pin.index), dtype=object)
    out["pin_share"] = (pin / dollars).reindex(out.index)

    paid = CL._text_columns(s[s["inst"].notna().to_numpy()][["acct", "amt", "inst", "tier"]])
    out["pays_competitor"] = out.index.isin(set(paid["acct"]))
    for tier in CL.TIER_ORDER:
        out[f"tier::{tier}"] = out.index.isin(set(paid.loc[paid["tier"] == tier, "acct"]))
    out["competitors"] = paid.groupby("acct")["inst"].nunique().reindex(out.index).fillna(0).astype(int)
    pair = paid.groupby(["acct", "inst"])["amt"].sum().reset_index()
    share = pair["amt"] / pair["acct"].map(dollars).clip(lower=1.0)
    out["competitor_heavy"] = out.index.isin(set(pair.loc[share >= HEAVY_SHARE, "acct"]))
    miles = pair["inst"].map(nearest).astype(float).groupby(pair["acct"]).min().reindex(out.index)
    band = np.select([(miles <= hi).to_numpy() for hi, _lab in DISTANCE], [lab for _hi, lab in DISTANCE], NO_BRANCH_NEAR)
    out["competitor_distance"] = pd.Series(band, index=out.index, dtype=object).where(out["pays_competitor"])
    return out


def _payment_behaviors(acc, txn, rows, mid, mch_spec):
    """The products paid for on every rail, the merchant categories and the recurring charges before the split."""
    from . import card_behavior as CB, merchants as M
    out = {}
    early = (txn["transaction_date"] < mid).to_numpy()
    held = code_values(txn["primary_account_num"])
    named = early & rows["category"].notna().to_numpy()
    fin, who = rows.loc[named, ["category", "kind"]], held[named]
    out["leakage"] = _held(who[(fin["kind"] == "leakage").to_numpy()], acc.index)
    for kind in sorted(set(fin["kind"].dropna().unique())):
        of_kind = (fin["kind"] == kind).to_numpy()
        for cat, mask in _held_by(who[of_kind], code_values(fin["category"][of_kind]), acc.index).items():
            out[f"fs::{kind}::{cat}"] = mask
    card = early & rows["is_card"].to_numpy()
    cols = [c for c in ("mcc_code", "merchant_key") if c in txn.columns]
    cats, method, coverage = M._categorize(txn.loc[card, cols], mch_spec, lambda _m: None)
    parent = M.parents(mch_spec)
    cats = code_values(cats)
    up = np.array([parent.get(c, c) for c in cats.cat.categories], dtype=object)
    grouped = code_values(pd.Series(pd.Categorical(up)[cats.cat.codes.to_numpy()], index=cats.index))
    for name, mask in _held_by(held[card], grouped, acc.index).items():
        out[f"mch::{name}"] = mask
    recurring = CB._tokens(txn.loc[card, "merchant_name"])["recurring"].to_numpy()
    if recurring.any():
        out["recurring"] = _held(held[card][recurring], acc.index)
    return pd.DataFrame(out, index=acc.index), {"merchant_method": method, "mcc_coverage_pct": coverage}


def _deposit_behaviors(acc, monthly, mid, warn):
    from ti.core.facts import deposit_windows, inflow_ratio
    out, facts = pd.DataFrame(index=acc.index), {}
    if monthly is None or not len(monthly):
        return out, facts
    dates = pd.to_datetime(monthly["date"])
    before = monthly[(dates < mid).to_numpy()]
    key = pd.Index(acc.index.astype(str).str.strip().str.upper())

    def ids(m):
        return set(pd.Series(m["acct"].unique()).astype(str).str.strip().str.upper())
    if len(before):
        out["deposits_before"] = key.isin(ids(before[before["dep_amount"] > 0]))
        recent, prior = deposit_windows(before)
        if recent is not None:
            out["deposit_ratio"] = pd.Series(key.map(inflow_ratio(recent, prior)).to_numpy(), index=out.index)
        else:
            warn(f"attrition behaviors: the deposits file holds {before['date'].nunique()} month(s) before the split; "
                 f"'deposits slowing' needs 6 and is not built")
    facts["in_deposits_file_pct"] = round(float(key[acc["in_cohort"].to_numpy()].isin(ids(monthly)).mean()) * 100, 1)
    facts["deposit_months"] = f"{dates.min():%Y-%m} to {dates.max():%Y-%m}"
    return out, facts


# ------------------------------------------------------------------------------------------ behaviors and groups
def catalog(acc):
    """(family, label, who has it, who it is compared among) for every behavior."""
    card, everyone = acc["card_active"], pd.Series(True, index=acc.index)
    inst, fs, use, mch = "Competitors paid", "Outside financial services", "Card use", "Merchants"
    dep, odd = "Deposits", "Account"
    cat = [(use, "No card activity", ~card, everyone)]
    cat.append((inst, "Pays any bank or credit union", acc["pays_competitor"], card))
    for t in CL.TIER_ORDER:
        if acc[f"tier::{t}"].any():
            cat.append((inst, f"Pays a competitor: {t}", acc[f"tier::{t}"], card))
    cat += [(inst, "Pays 2+ competitors", acc["competitors"] >= 2, card),
            (inst, "A competitor takes 20%+ of card dollars", acc["competitor_heavy"], card)]
    for lab in [lab for _hi, lab in DISTANCE] + [NO_BRANCH_NEAR]:
        cat.append((inst, f"Nearest competitor paid: {lab}", acc["competitor_distance"] == lab, card))
    cat.append((fs, "Pays any outside provider", acc["leakage"], card))
    for col in sorted(c for c in acc.columns if c.startswith("fs::")):
        _p, kind, name = col.split("::")
        cat.append((fs, name if kind == "leakage" else f"{name} ({kind})", acc[col], card))
    tpm = acc["card_txns_per_month"]
    for lo, hi, lab in [(0, 5, "under 5"), (5, 20, "5-20"), (20, 40, "20-40"), (40, 1e9, "40+")]:
        cat.append((use, f"Card transactions a month: {lab}", card & (tpm >= lo) & (tpm < hi), card))
    cat.append((use, "Card used in 3 or fewer months", card & (acc["card_months_active"] <= 3), card))
    cat.append((use, "PIN is 50%+ of card dollars", acc["pin_share"] >= 0.5, card))
    if "recurring" in acc:
        cat.append((use, "Recurring charge on the card", acc["recurring"], card))
    for col in sorted(c for c in acc.columns if c.startswith("mch::")):
        cat.append((mch, f"Spends at: {col[5:]}", acc[col], card))
    if "deposits_before" in acc:
        cat.append((dep, "No deposits", ~acc["deposits_before"], everyone))
    if "deposit_ratio" in acc:
        cat.append((dep, "Deposits slowing (last 3 months under 80% of the prior 3)", acc["deposit_ratio"] < SLOWING, everyone))
    if "rege_opt_in" in acc:
        cat.append((odd, "Reg E opted in", acc["rege_opt_in"], everyone))
    if "od_limit" in acc:
        cat.append((odd, f"Had an overdraft limit {OD_LEAD_MONTHS} months earlier", acc["od_limit"], acc["od_measurable"]))
    t = acc["tenure_years"]
    for lo, hi, lab in [(0, 1, "under 1 year"), (1, 3, "1-3 years"), (3, 10, "3-10 years"), (10, 200, "10+ years")]:
        cat.append((odd, f"Open {lab}", (t >= lo) & (t < hi), everyone))
    return [(f, lab, m.fillna(False).astype(bool).to_numpy(), c.astype(bool).to_numpy()) for f, lab, m, c in cat]


def groups(acc):
    """[(key, label, mask)]: the whole book, personal / business, the ARS groups (personal, as of the split), ICS."""
    p, every = ~acc["is_business"].astype(bool), pd.Series(True, index=acc.index)
    out = [("all", "All accounts", every), ("personal", "Personal", p), ("business", "Business", ~p)]
    if acc.attrs.get("waves"):
        out += [(k, lab, p & (acc["ars_group"] == lab)) for k, lab in
                (("responders", RESPONDED), ("mailed_nonresp", NO_RESPONSE), ("not_mailed", NOT_MAILED))]
    if acc["ics"].any():
        out += [("ics", "ICS", acc["ics"]), ("not_ics", "Not ICS", ~acc["ics"])]
    return [(k, lab, m.to_numpy(dtype=bool)) for k, lab, m in out if m.any()]


def _pct(hits, n):
    return round(100 * hits / n, 2) if n >= MIN_BASE else None


def _counts(cat, grp, outcome, eligible):
    """(with, without, with and the outcome, without and the outcome), each a behaviors x groups array of account
    counts: what a mask per behavior and group counts, as four matrix products. Every entry is a whole count of
    accounts, held exactly (float32 below 2**24 accounts, float64 above)."""
    if not cat or not grp:
        return [np.zeros((len(cat), len(grp)), dtype=np.int64)] * 4
    dt = np.float32 if len(eligible) < 2 ** 24 else np.float64
    has = np.column_stack([h & a for _f, _l, h, a in cat]).astype(dt)
    lacks = np.column_stack([~h & a for _f, _l, h, a in cat]).astype(dt)
    inside = np.column_stack([eligible & m for _k, _l, m in grp]).astype(dt)
    happened = inside * np.asarray(outcome, dtype=bool)[:, None].astype(dt)
    return [np.rint(x.T @ y).astype(np.int64) for x, y in ((has, inside), (lacks, inside), (has, happened), (lacks, happened))]


def compare(cat, grp, outcome, eligible):
    """One row per behavior and group (COLUMNS): accounts with it, how many of them had the outcome, the rate with
    and without it, and the ratio of the two."""
    rows = []
    counts = _counts(cat, grp, outcome, eligible)
    for b, (family, label, has, among) in enumerate(cat):
        for g, (key, _lab, inside) in enumerate(grp):
            n, m, hit, miss = (int(x[b, g]) for x in counts)
            ratio = round((hit / n) / (miss / m), 2) if n >= MIN_BASE and m >= MIN_BASE and min(hit, miss) >= MIN_EVENTS else None
            rows.append([family, label, key, n, hit, _pct(hit, n), _pct(miss, m), ratio])
    return rows


def closures_by_month(acc, mid):
    """(rows, the outlier months): accounts of the cohort closed per month, and who they were."""
    c = acc[acc["closed_after"]]
    per = c["closed"].dt.to_period("M")
    counts = per.value_counts().sort_index()
    full = counts[(counts.index > pd.Period(mid, "M")) & (counts.index <= pd.Period(mid, "M") + SPLIT_MONTHS)]
    median = float(full.median()) if len(full) else 0.0
    rows = []
    for p, n in counts.items():
        of = c[(per == p).to_numpy()]
        rows.append([p.strftime("%Y-%m"), int(n), round(100 * float(of["card_active"].mean()), 1),
                     round(100 * float(of["deposits_before"].mean()), 1) if "deposits_before" in of else None,
                     round(100 * float(of["is_business"].mean()), 1), round(n / median, 2) if median else None])
    return rows, [p for p in full.index if median and full[p] >= BATCH_RATIO * median]


def _group_rows(acc, grp, cohort):
    """Closure and health per group: one row each, every count beside its rate."""
    rows = []
    carded = cohort & (acc["open_at_end"] & acc["carded"]).to_numpy()
    health = acc["health"].to_numpy()
    for key, label, inside in grp:
        base, still = cohort & inside, carded & inside
        n, closed, k = int(base.sum()), int((acc["closed_after"].to_numpy() & base).sum()), int(still.sum())
        fading = int((acc["at_risk"].to_numpy() & still).sum())
        rows.append([key, label, n, closed, _pct(closed, n), k, fading, _pct(fading, k)]
                    + [int((still & (health == h)).sum()) for h in ("Active", "Declining", "Cooling", "Dormant", "Never activated")])
    return rows


def _branch_rows(acc, cohort, names):
    """Per branch: closure, health and competitor payments of the accounts open at the split."""
    code = acc["branch_code"].astype(str).str.replace(r"\.0$", "", regex=True) if "branch_code" in acc else None
    if code is None:
        return []
    label = code.map(lambda c: str((names or {}).get(c) or c))
    rows = []
    for b in sorted(label[cohort].unique()):
        base = cohort & (label == b).to_numpy()
        n = int(base.sum())
        if n < MIN_BASE or b.lower() in ("nan", "none", ""):
            continue
        still = base & (acc["open_at_end"] & acc["carded"]).to_numpy()
        active = base & acc["card_active"].to_numpy()
        rows.append([b, n, int((acc["closed_after"].to_numpy() & base).sum()),
                     _pct(int((acc["closed_after"].to_numpy() & base).sum()), n), int(still.sum()),
                     _pct(int((acc["at_risk"].to_numpy() & still).sum()), int(still.sum())), int(active.sum()),
                     _pct(int((acc["pays_competitor"].to_numpy() & active).sum()), int(active.sum()))])
    return rows


def join_rows(frames) -> pd.DataFrame:
    """Several sets of `classify_cards` rows as one, the coded columns staying codes."""
    if len(frames) == 1:
        return frames[0]
    return pd.DataFrame({c: (join_codes([(f[c].cat.codes.to_numpy(), f[c].cat.categories) for f in frames])
                             if isinstance(frames[0][c].dtype, pd.CategoricalDtype)
                             else np.concatenate([f[c].to_numpy() for f in frames])) for c in frames[0].columns})


def account_table(ctx, acc, rows, sub, nearest, mch_spec):
    """The one table: `accounts`' rows with every behavior joined. Returns (frame, facts about its sources).
    `sub` is every account's `classify_cards` rows, `nearest` {institution: miles}."""
    keep = dict(acc.attrs)
    mid = keep["mid"]
    card = _card_behaviors(acc, sub, nearest, mid)
    pay, how = _payment_behaviors(acc, ctx.txn, rows, mid, mch_spec)
    dep, deposits = _deposit_behaviors(acc, (ctx.config or {}).get("_deposit_monthly"), mid, ctx.warn)
    acc = pd.concat([acc, card, pay, dep], axis=1)
    acc.attrs.update(keep)
    return acc, {**how, **deposits}


def compute(acc, sources, branch_names=None) -> dict:
    """Every `anr_*` figure, from the account table alone."""
    K, mid, end = "anr_", acc.attrs["mid"], acc.attrs["end"]
    cohort = acc["in_cohort"].to_numpy(dtype=bool)
    closed, risk = acc["closed_after"].to_numpy(dtype=bool), acc["at_risk"].to_numpy(dtype=bool)
    open_card = cohort & (acc["open_at_end"] & acc["carded"]).to_numpy()
    active = cohort & acc["card_active"].to_numpy()
    n, gone = int(cohort.sum()), int(closed.sum())
    cat, grp = catalog(acc), groups(acc)
    by_month, batch = closures_by_month(acc, mid)
    out = {
        K + "scope": {"split": f"{mid:%Y-%m-%d}", "end": f"{end:%Y-%m-%d}", "split_months": SPLIT_MONTHS, "min_base": MIN_BASE,
                      "min_events": MIN_EVENTS, "od_month": acc.attrs.get("od_month"), "waves": acc.attrs.get("waves"), **sources},
        K + "cohort": {"accounts": n, "card_active": int(active.sum()), "closed": gone, "closed_pct": _pct(gone, n),
                       "open_with_card": int(open_card.sum()), "at_risk": int((risk & open_card).sum()),
                       "at_risk_pct": _pct(int((risk & open_card).sum()), int(open_card.sum()))},
        K + "groups": _group_rows(acc, grp, cohort),
        K + "groups_columns": ["group", "label", "accounts", "closed", "closed_pct", "open_with_card", "at_risk", "at_risk_pct",
                               "active", "declining", "cooling", "dormant", "never_activated"],
        K + "closure": compare(cat, grp, closed, cohort), K + "closure_columns": COLUMNS,
        K + "fading": compare(cat, grp, risk, open_card), K + "fading_columns": COLUMNS,
        K + "by_month": by_month,
        K + "by_month_columns": ["month", "closed", "card_active_pct", "had_deposits_pct", "business_pct", "times_median"],
        K + "branches": _branch_rows(acc, cohort, branch_names),
        K + "branches_columns": ["branch", "accounts", "closed", "closed_pct", "open_with_card", "at_risk_pct", "card_active",
                                 "pays_competitor_pct"]}
    if batch:
        out_month = closed & acc["closed"].dt.to_period("M").isin(batch).to_numpy()
        rest = cohort & ~out_month
        out[K + "outlier"] = {"months": [p.strftime("%Y-%m") for p in batch], "closed": int(out_month.sum()),
                              "closed_pct_without": _pct(int((closed & rest).sum()), int(rest.sum())), "times": BATCH_RATIO}
        out[K + "closure_without_outlier"] = compare(cat, grp, closed & rest, rest)
        out[K + "closure_without_outlier_columns"] = COLUMNS
    return out


def write_list(acc, folder) -> Path:
    """The account table beside the build's other lists: hashed account, every behavior and both outcomes."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    table = acc[acc["in_cohort"]].drop(columns=[c for c in ("entity_id", "eligible", "in_cohort") if c in acc])
    flags = [c for c in table.columns if table[c].dtype == bool]
    path = folder / "attrition_accounts.csv"
    table.astype({c: "int8" for c in flags}).to_csv(path, index=False)
    return path
