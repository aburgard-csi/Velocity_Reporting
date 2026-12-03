# Ported from ARS v5 02-Scripts/ars/transaction_intelligence/merchant_profiles.py at a491b5c (James Gilmore); logic unchanged.
"""Merchant profiles: who spends on the card, and how that is shifting.

merchants.py says where card spend goes. This module says which merchants
are rising or falling between two trailing windows, which MCC codes sit
behind the category roll-up, how many categories an account shops across,
and how card use differs by member age and account tenure (with how fast
a new account reaches its first swipe).

Legacy toolkit collapsed here (#258, group 3): merchant 06-09, 11, 13;
mcc_code 01-09, 13-14; general 11, 13-15, 21, 23-28 and the personal /
business mirrors. Same personal card base as merchants.py; the keys
continue the mch_* namespace.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# AGE_BANDS / TENURE_BANDS: one definition, shared with the age_band and
# tenure_band lens families the leakage and competition cuts use.
from ..core.account_lenses import AGE_BANDS, TENURE_BANDS
from .financial_services import _pct
from .lens import Lenses
from .merchants import MASKED_TOKEN, OTHER, _categorize, group_ranges, mcc_numbers
from .txn_common import ranked
from ti.compat import code_values, months_of, plain

GROWTH_WINDOW_MONTHS = 3
GROWTH_MOVERS = 5                    # biggest risers and biggest fallers shown
GROWTH_MIN_DOLLARS = 1_000           # legacy merchant/07: $1k in a window to be ranked
MOVE_PCT = 10.0                      # +/- 10% between windows counts as a move
TOP_MCC = 12
TOP_MCC_WAYS = 10                    # top codes kept under each of the three rankings
MCC_STANDOUT_TOP = 3                 # top 3 on one measure ...
MCC_STANDOUT_OUTSIDE = TOP_MCC_WAYS  # ... and outside the top 10 on another is a standout
MCC_MEASURES = [("dollars", "card dollars"), ("txns", "transactions"),
                ("accounts", "members")]
MCC_WAYS_COLUMNS = ["mcc", "group", "accounts", "txns", "dollars", "avg_ticket",
                    "pct_of_card_accounts", "rank_dollars", "rank_txns", "rank_accounts"]
MIN_BAND_ACCOUNTS = 20
FIRST_SWIPE_GRACE_DAYS = 30          # days on file before "no swipe yet" means anything
BREADTH_BANDS = [(0, 1, "none named"), (1, 2, "1"), (2, 4, "2-3"), (4, 6, "4-5"),
                 (6, 999, "6+")]
BREADTH_DEEP = 4
FIRST_SWIPE_BANDS = [(0, 8, "within 7 days"), (8, 31, "8-30 days"),
                     (31, 91, "31-90 days"), (91, 1e9, "90+ days")]
BAND_COLUMNS = ["band", "accounts", "spend_per_acct", "txns_per_acct_mo",
                "avg_ticket", "top_category"]


def _rows_frame(card: pd.DataFrame, spec: dict) -> pd.DataFrame:
    cats, _method, _cov = _categorize(card, spec, lambda _m: None)
    return pd.DataFrame({
        "acct": code_values(card["primary_account_num"]).array,
        "key": code_values(card["merchant_key"]).array,
        "amount": card["amount"].abs().to_numpy(),
        "cat": cats.array,
        "m": months_of(card["transaction_date"]).array,
        "date": card["transaction_date"].to_numpy()})


def _growth(rows: pd.DataFrame, months: list, K: str, warn) -> dict:
    w = GROWTH_WINDOW_MONTHS
    if len(months) < 2 * w:
        warn(f"merchant_profiles: {len(months)} months on file; rising and "
             f"falling needs {2 * w}")
        return {}
    recent, prior = months[-w:], months[-2 * w:-w]
    rec = rows[rows["m"].isin(recent)]
    r_d = plain(rec.groupby("key", observed=True)["amount"].sum())
    r_n = plain(rec.groupby("key", observed=True)["acct"].nunique())
    p_d = plain(rows[rows["m"].isin(prior)].groupby("key", observed=True)["amount"].sum())
    both = pd.DataFrame({"prior": p_d, "recent": r_d}).fillna(0.0)
    both = both[~both.index.str.match(MASKED_TOKEN)]
    lived = both[(both["prior"] > 0) & (both["recent"] > 0)
                 & ((both["prior"] >= GROWTH_MIN_DOLLARS)
                    | (both["recent"] >= GROWTH_MIN_DOLLARS))].copy()
    lived["change"] = lived["recent"] - lived["prior"]
    lived["pct"] = 100 * lived["change"] / lived["prior"]
    order = ranked(lived["change"])
    risers = [k for k in order.index[:GROWTH_MOVERS] if lived.loc[k, "change"] > 0]
    fallers = [k for k in order.index[::-1][:GROWTH_MOVERS] if lived.loc[k, "change"] < 0]
    table = [[str(k), int(r_n.get(k, 0)), round(float(lived.loc[k, "prior"])),
              round(float(lived.loc[k, "recent"])), round(float(lived.loc[k, "change"])),
              round(float(lived.loc[k, "pct"]), 1)]
             for k in risers + fallers[::-1]]
    book_p, book_r = float(both["prior"].sum()), float(both["recent"].sum())
    return {K + "growth": table,
            K + "growth_columns": ["merchant", "accounts_recent", "prior_dollars",
                                   "recent_dollars", "change_dollars", "change_pct"],
            K + "growth_window": (f"{recent[0].strftime('%b%y')}-{recent[-1].strftime('%b%y')} "
                                  f"against {prior[0].strftime('%b%y')}-{prior[-1].strftime('%b%y')}"),
            K + "growth_ranked_n": int(len(lived)),
            K + "growth_rising_n": int((lived["pct"] >= MOVE_PCT).sum()),
            K + "growth_falling_n": int((lived["pct"] <= -MOVE_PCT).sum()),
            K + "growth_book_pct": _pct(book_r - book_p, book_p)}


def _group_of(spec: dict):
    groups = [(name, group_ranges(entry))
              for name, entry in (spec.get("mcc_groups") or {}).items()]

    def lookup(code: int) -> str:
        return next((name for name, rng in groups
                     if any(lo <= code <= hi for lo, hi in rng)), OTHER)
    return lookup


def _mcc_three_ways(per: pd.DataFrame, card: pd.DataFrame, name, K: str) -> dict:
    """The codes ranked three ways: by card dollars, by transactions and by distinct accounts
    (members). R6 (2026-11-05): ranked by dollars alone, a code with many members and small
    tickets (fast food, transit) never showed. Every row carries all three measures and its
    rank on each, so a code can be read across the three lists; ties break on the lower code."""
    card_accounts = int(code_values(card["primary_account_num"]).nunique())
    ranks = {}
    for measure, _label in MCC_MEASURES:
        order = per.sort_index().sort_values(measure, ascending=False, kind="mergesort").index
        ranks[measure] = pd.Series(np.arange(1, len(order) + 1), index=order)

    def row(code) -> list:
        r = per.loc[code]
        return [int(code), name(int(code)), int(r.accounts), int(r.txns),
                round(float(r.dollars)), round(float(r.dollars / r.txns), 2),
                _pct(int(r.accounts), card_accounts),
                int(ranks["dollars"][code]), int(ranks["txns"][code]),
                int(ranks["accounts"][code])]

    out = {}
    for measure, _label in MCC_MEASURES:
        top = ranks[measure].sort_values().index[:TOP_MCC_WAYS]
        out[K + "mcc_by_" + measure] = [row(c) for c in top]
        out[K + "mcc_by_" + measure + "_columns"] = MCC_WAYS_COLUMNS
    standouts = []
    for strong, _s in MCC_MEASURES:
        for code in ranks[strong].sort_values().index[:MCC_STANDOUT_TOP]:
            for weak, _w in MCC_MEASURES:
                if weak != strong and int(ranks[weak][code]) > MCC_STANDOUT_OUTSIDE:
                    standouts.append([int(code), name(int(code)), strong,
                                      int(ranks[strong][code]), weak, int(ranks[weak][code])])
    # the codes the dollar ranking hides lead: top on members, then on transactions, then dollars
    first = {"accounts": 0, "txns": 1, "dollars": 2}
    standouts.sort(key=lambda s: (s[3], first[s[2]], -s[5], s[0]))
    dates = card["transaction_date"]
    window = f"{dates.min().strftime('%b%y')}-{dates.max().strftime('%b%y')}"
    out.update({
        K + "mcc_standouts": standouts,
        K + "mcc_standouts_columns": ["mcc", "group", "top_on", "rank_top_on",
                                      "outside_on", "rank_outside_on"],
        K + "mcc_card_accounts": card_accounts,
        K + "mcc_ways_window": window,
        K + "mcc_ways_note": (
            f"card transactions (PIN and signature) {window} that carry an MCC; "
            f"accounts = distinct accounts with a card transaction in that MCC; "
            f"pct_of_card_accounts is of the {card_accounts:,} accounts with any card "
            f"transaction in the window; top {TOP_MCC_WAYS} by each measure; a standout is "
            f"top {MCC_STANDOUT_TOP} on one measure and outside the top "
            f"{MCC_STANDOUT_OUTSIDE} on another")})
    return out


def _mcc_codes(card: pd.DataFrame, spec: dict, K: str, warn) -> dict:
    if "mcc_code" not in card.columns:
        warn("merchant_profiles: no mcc_code column; the MCC table is skipped")
        return {}
    codes, at = mcc_numbers(card)
    mcc = pd.Series(codes.to_numpy()[at], index=card.index)
    coverage = _pct(int(mcc.notna().sum()), len(card))
    floor = spec.get("mcc_min_coverage_pct", 50)
    if coverage < floor:
        warn(f"merchant_profiles: MCC on {coverage}% of card rows; the MCC "
             f"table needs {floor}%; skipped")
        return {}
    ok = mcc.notna()
    per = pd.DataFrame({"code": mcc[ok].astype(int),
                        "amount": card["amount"].abs()[ok],
                        "acct": code_values(card["primary_account_num"])[ok]}) \
        .groupby("code").agg(accounts=("acct", "nunique"), txns=("amount", "size"),
                             dollars=("amount", "sum"))
    per = per.sort_index().sort_values("dollars", ascending=False, kind="mergesort")
    total = float(per["dollars"].sum())
    name = _group_of(spec)
    rows = [[int(code), name(int(code)), int(r.accounts), int(r.txns),
             round(float(r.dollars)), round(float(r.dollars / r.txns), 2),
             _pct(float(r.dollars), total)]
            for code, r in per.head(TOP_MCC).iterrows()]
    return {K + "mcc_top": rows,
            K + "mcc_top_columns": ["mcc", "group", "accounts", "txns", "dollars",
                                    "avg_ticket", "pct_of_mcc_dollars"],
            K + "mcc_distinct": int(len(per)),
            K + "mcc_top5_share_pct": _pct(float(per["dollars"].head(5).sum()), total),
            **_mcc_three_ways(per, card, name, K)}


def _breadth(per: pd.DataFrame, K: str) -> dict:
    n = len(per)
    bands = []
    for lo, hi, label in BREADTH_BANDS:
        sel = (per["named"] >= lo) & (per["named"] < hi)
        c = int(sel.sum())
        bands.append([label, c, _pct(c, n),
                      round(float(per.loc[sel, "spend"].mean())) if c else 0])
    return {K + "breadth_bands": bands,
            K + "breadth_bands_columns": ["categories", "accounts", "pct", "spend_per_acct"],
            K + "breadth_mean": round(float(per["named"].mean()), 1),
            K + "breadth_deep_pct": _pct(int((per["named"] >= BREADTH_DEEP).sum()), n)}


def _band_table(per: pd.DataFrame, values: pd.Series, bands, cat_dollars: pd.Series,
                n_months: int) -> list | None:
    v = pd.to_numeric(values.reindex(per.index), errors="coerce")
    if int(v.notna().sum()) < MIN_BAND_ACCOUNTS:
        return None
    table = []
    for lo, hi, label in bands:
        ids = v.index[(v >= lo) & (v < hi)]
        n = len(ids)
        if not n:
            continue
        p = per.loc[ids]
        spend, txns = float(p["spend"].sum()), int(p["txns"].sum())
        top = cat_dollars[cat_dollars.index.get_level_values(0).isin(ids)] \
            .groupby(level=1).sum()
        table.append([label, n, round(spend / n), round(txns / n / n_months, 1),
                      round(spend / txns, 2) if txns else 0.0,
                      str(ranked(top).index[0]) if len(top) else OTHER])
    return table


def _first_swipe(per: pd.DataFrame, attrs: pd.DataFrame, account_filter,
                 first_date, last_date, K: str, warn) -> dict:
    if "Date Opened" not in attrs.columns:
        return {}
    ids = attrs.index if account_filter is None \
        else attrs.index.intersection(pd.Index(account_filter).astype(str))
    opened = pd.to_datetime(attrs["Date Opened"], errors="coerce").reindex(ids)
    first_date, last_date = pd.Timestamp(first_date), pd.Timestamp(last_date)
    cutoff = last_date - pd.Timedelta(FIRST_SWIPE_GRACE_DAYS, "D")
    elig = opened[(opened >= first_date) & (opened <= cutoff)]
    n = len(elig)
    if n < MIN_BAND_ACCOUNTS:
        warn(f"merchant_profiles: {n} accounts opened inside the file's window; "
             f"time to first swipe needs {MIN_BAND_ACCOUNTS}")
        return {}
    first = pd.to_datetime(per["first"]).reindex(elig.index)
    days = (first - elig).dt.days.clip(lower=0)
    swiped = days.dropna()
    bands = [[label, int(((swiped >= lo) & (swiped < hi)).sum()),
              _pct(int(((swiped >= lo) & (swiped < hi)).sum()), n)]
             for lo, hi, label in FIRST_SWIPE_BANDS]
    never = n - len(swiped)
    bands.append(["no swipe yet", never, _pct(never, n)])
    return {K + "first_swipe_bands": bands,
            K + "first_swipe_bands_columns": ["band", "accounts", "pct"],
            K + "first_swipe_new_accounts": n,
            K + "first_swipe_median_days": int(swiped.median()) if len(swiped) else None,
            K + "first_swipe_within_30_pct": _pct(int((swiped <= 30).sum()), n),
            K + "first_swipe_window": (f"opened {first_date.strftime('%b%y')} - "
                                       f"{cutoff.strftime('%b%y')}, "
                                       f"{FIRST_SWIPE_GRACE_DAYS} days' grace")}


def compute(df: pd.DataFrame, lenses: Lenses | None, spec: dict, anchor_end: pd.Timestamp,
            warn, account_filter: pd.Index | None = None, key_prefix: str = "mch_",
            base_label: str = "all accounts") -> dict:
    out: dict = {}
    K = key_prefix
    typ = code_values(df["transaction_type"], lambda v: v.str.upper())
    is_card = typ.isin(["PIN", "SIG"]).to_numpy()
    acct_all = code_values(df["primary_account_num"])
    in_base = acct_all.isin(account_filter).to_numpy() if account_filter is not None \
        else np.ones(len(df), dtype=bool)
    card = df[is_card & in_base]
    if card.empty:
        warn(f"merchant_profiles: no card rows for {base_label}; section skipped")
        return out
    rows = _rows_frame(card, spec)
    months = sorted(rows["m"].unique())
    n_months = max(len(months), 1)

    out.update(_growth(rows, months, K, warn))
    out.update(_mcc_codes(card, spec, K, warn))

    per = plain(rows.groupby("acct", observed=True).agg(spend=("amount", "sum"), txns=("amount", "size"),
                                                        first=("date", "min")))
    in_group = rows[(rows["cat"] != OTHER).to_numpy()]
    named = plain(in_group.groupby("acct", observed=True)["cat"].nunique())
    per["named"] = named.reindex(per.index).fillna(0).astype(int)
    out.update(_breadth(per, K))

    if lenses is None:
        warn("merchant_profiles: no lenses; age, tenure and first-swipe cuts skipped")
        return out
    attrs = lenses.attrs
    cat_dollars = plain(in_group.groupby(["acct", "cat"], observed=True)["amount"].sum())
    for key, column, bands in (("by_age", "Account Holder Age", AGE_BANDS),
                               ("by_tenure", "tenure_years", TENURE_BANDS)):
        if column not in attrs.columns:
            warn(f"merchant_profiles: ODD has no {column}; {key} skipped")
            continue
        table = _band_table(per, attrs[column], bands, cat_dollars, n_months)
        if table is None:
            warn(f"merchant_profiles: fewer than {MIN_BAND_ACCOUNTS} card accounts "
                 f"carry {column}; {key} skipped")
            continue
        out[K + key] = table
        out[K + key + "_columns"] = BAND_COLUMNS
    out.update(_first_swipe(per, attrs, account_filter,
                            card["transaction_date"].min(), card["transaction_date"].max(),
                            K, warn))
    return out
