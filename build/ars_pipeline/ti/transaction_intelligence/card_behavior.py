# Ported from ARS v5 02-Scripts/ars/transaction_intelligence/card_behavior.py at a491b5c (James Gilmore); logic unchanged.
"""Card behavior: how the card is used -- tickets, intensity, timing,
recurring charges, and the responder-vs-control cut the campaign work
promised (the "campaign TXN tail").

Everything here is the card rail. The type token and the HH:MM timestamp
live inside the raw description (XX1234 PURCHASE-RECUR 08/01 06:51 ...);
each block declines with a warn when its token is absent from the file.

SPEC: SPEC-card_behavior.md. Keys: beh_* (personal base).
"""

from __future__ import annotations

import re

import numpy as np
import pandas as pd

from .financial_services import _pct
from .lens import Lenses
from .txn_common import leading
from ti.compat import code_values, codes_in, months_of, n_distinct, plain

TICKET_BANDS = [(0, 5, "< $5"), (5, 15, "$5-15"), (15, 30, "$15-30"), (30, 60, "$30-60"),
                (60, 120, "$60-120"), (120, 300, "$120-300"), (300, 1e18, "$300+")]
INTENSITY_BANDS = [(0, 1, "< 1"), (1, 5, "1-5"), (5, 10, "5-10"), (10, 20, "10-20"),
                   (20, 40, "20-40"), (40, 1e18, "40+")]
HOUR_BLOCKS = [(0, 6, "0-6"), (6, 9, "6-9"), (9, 12, "9-12"), (12, 15, "12-15"),
               (15, 18, "15-18"), (18, 21, "18-21"), (21, 24, "21-24")]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
TOP_RECURRING = 12
TOP_ROUTED = 12

_TOKEN = re.compile(r"^\s*XX\d{3,6}\s+([A-Z]+(?:-[A-Z]+)?)\s+\d{2}/\d{2}\s+(\d{2}):\d{2}\s", re.I)


def _tokens(names: pd.Series) -> pd.DataFrame:
    """Whether each row's description carries the RECUR token, and the hour in it (NaN when it has none), read once
    per distinct description."""
    coded = code_values(names)
    found = pd.Series(np.asarray(coded.cat.categories, dtype=object), dtype=object).str.extract(_TOKEN)
    token = found[0].astype(str).str.upper()
    at = coded.cat.codes.to_numpy()
    return pd.DataFrame({"recurring": token.str.contains("RECUR", na=False).to_numpy(dtype=bool)[at],
                         "hour": pd.to_numeric(found[1], errors="coerce").to_numpy(dtype=float)[at]}, index=names.index)


def _bands(values: pd.Series, bands) -> list[list]:
    rows = []
    n = len(values)
    for lo, hi, label in bands:
        c = int(((values >= lo) & (values < hi)).sum())
        rows.append([label, c, _pct(c, n)])
    return rows


def compute(df: pd.DataFrame, lenses: Lenses | None, anchor_end: pd.Timestamp, warn,
            account_filter: pd.Index | None = None, key_prefix: str = "beh_",
            base_label: str = "all accounts") -> dict:
    out: dict = {}
    K = key_prefix
    typ = code_values(df["transaction_type"], lambda v: v.str.upper())
    is_card = typ.isin(["PIN", "SIG"]).to_numpy()
    if not is_card.any():
        warn("card_behavior: no card rows (PIN/SIG); section skipped")
        return out
    acct_all = code_values(df["primary_account_num"])
    in_base = acct_all.isin(account_filter).to_numpy() if account_filter is not None \
        else np.ones(len(df), dtype=bool)
    card = df[is_card & in_base]
    if card.empty:
        warn(f"card_behavior: no card rows for {base_label}; section skipped")
        return out
    out[K + "base_label"] = base_label
    amt = card["amount"].abs()
    acct = code_values(card["primary_account_num"])
    month = months_of(card["transaction_date"])
    n_months = max(int(month.nunique()), 1)

    # ---- 1. ticket distribution ------------------------------------------------
    out[K + "ticket_bands"] = _bands(amt, TICKET_BANDS)
    out[K + "ticket_mean"] = round(float(amt.mean()), 2)
    out[K + "ticket_median"] = round(float(amt.median()), 2)

    # ---- 2. intensity: card txns per active account per month -------------------
    per_acct_month = card.groupby([acct, month], observed=True).size()
    per_acct = per_acct_month.groupby(level=0, observed=True).mean()
    out[K + "txns_per_active_acct_mo"] = round(float(per_acct.mean()), 1)
    out[K + "intensity_bands"] = _bands(per_acct, INTENSITY_BANDS)
    ma = acct.groupby(month, observed=True).nunique()
    out[K + "active_accounts_monthly"] = [[str(m), int(v)] for m, v in ma.items()]
    md = amt.groupby(month, observed=True).sum()
    out[K + "card_dollars_monthly"] = [[str(m), round(float(v))]
                                       for m, v in md.items()]

    # ---- 3. when: weekday x hour-block heat -------------------------------------
    tokens = _tokens(df["merchant_name"])
    tok = tokens[is_card & in_base]
    hours = tok["hour"]
    if hours.notna().mean() >= 0.5:
        block = np.full(len(hours), -1)
        for b, (lo, hi, _label) in enumerate(HOUR_BLOCKS):
            block[((hours >= lo) & (hours < hi)).to_numpy()] = b
        known = block >= 0
        cell = card["transaction_date"].dt.dayofweek.to_numpy()[known] * len(HOUR_BLOCKS) + block[known]
        grid = np.bincount(cell, minlength=7 * len(HOUR_BLOCKS)).reshape(7, len(HOUR_BLOCKS)).tolist()
        out[K + "heat_grid"] = grid
        out[K + "heat_rows"] = WEEKDAYS
        out[K + "heat_cols"] = [label for _, _, label in HOUR_BLOCKS]
        flat = [(WEEKDAYS[d], HOUR_BLOCKS[b][2], grid[d][b]) for d in range(7)
                for b in range(len(HOUR_BLOCKS))]
        peak = max(flat, key=lambda r: r[2])
        out[K + "peak"] = [peak[0], peak[1], peak[2]]
    else:
        warn("card_behavior: no parseable HH:MM in descriptions; timing grid skipped")

    # ---- 4. recurring vs one-off -------------------------------------------------
    rec = tok["recurring"]
    if rec.any():
        out[K + "recurring_txn_pct"] = _pct(int(rec.sum()), len(card))
        out[K + "recurring_dollar_pct"] = _pct(float(amt[rec].sum()), float(amt.sum()))
        rec_accts = acct[rec].nunique()
        out[K + "accounts_with_recurring"] = int(rec_accts)
        out[K + "accounts_with_recurring_pct"] = _pct(int(rec_accts), int(acct.nunique()))
        top = pd.DataFrame({"key": code_values(card["merchant_key"])[rec], "amount": amt[rec],
                            "acct": acct[rec]}).groupby("key", observed=True) \
            .agg(accounts=("acct", "nunique"), txns=("amount", "size"), dollars=("amount", "sum")) \
            .sort_index().sort_values("accounts", ascending=False, kind="mergesort")
        out[K + "top_recurring"] = [[str(k), int(r.accounts), int(r.txns), round(float(r.dollars))]
                                    for k, r in top.head(TOP_RECURRING).iterrows()]
    else:
        warn("card_behavior: no RECUR token in descriptions; recurring split skipped")

    # ---- 5. responders vs control (the campaign TXN tail) -------------------------
    if lenses is not None:
        all_card = df[is_card]
        a_amt = all_card["amount"].abs()
        a_acct = code_values(all_card["primary_account_num"])
        a_rec = tokens.loc[is_card, "recurring"]
        by_lens = []
        for ln in lenses.names():
            mask = codes_in(a_acct, lenses.ids(ln))
            n = n_distinct(a_acct, mask)
            if not n:
                continue
            vals = a_amt[mask]
            # all-blank amounts leave nothing to median: report None, and
            # never let numpy warn 'Mean of empty slice' on the all-NaN path
            med = round(float(vals.median()), 2) if vals.notna().any() else None
            by_lens.append([ln, lenses.label(ln), n, med,
                            round(float(mask.sum()) / n / n_months, 1),
                            _pct(int((pd.Series(mask, index=a_rec.index) & a_rec).sum()), int(mask.sum()))])
        out[K + "by_lens"] = by_lens
        out[K + "by_lens_columns"] = ["lens", "label", "card_accounts", "median_ticket",
                                      "txns_per_acct_per_mo", "recurring_txn_pct"]
        by = {r[0]: r for r in by_lens}
        r_, c_ = by.get("responders"), by.get("mailed_nonresp")
        if r_ and c_ and r_[3] is not None and c_[3] is not None:
            out[K + "responder_ticket_gap"] = round(r_[3] - c_[3], 2)
            out[K + "responder_intensity_gap"] = round(r_[4] - c_[4], 1)
    else:
        warn("card_behavior: no lenses; responder-vs-control skipped")

    # ---- 6. routing by merchant (only when both rails exist) ----------------------
    rails = set(typ[is_card & in_base].unique())
    if {"PIN", "SIG"} <= rails:
        t = typ[is_card & in_base]
        rt = pd.DataFrame({"key": code_values(card["merchant_key"]), "pin": (t == "PIN").to_numpy(), "amount": amt})
        rt = rt[leading(rt["key"], rt["amount"], TOP_ROUTED)]
        rows = []
        for k, r in rt.groupby("key", observed=True):
            n = len(r)
            pin = int(r["pin"].sum())
            rows.append([str(k), n, _pct(pin, n), round(float(r["amount"].sum()))])
        rows.sort(key=lambda x: -x[3])
        out[K + "routing_by_merchant"] = rows[:TOP_ROUTED]
        out[K + "routing_columns"] = ["merchant", "txns", "pin_pct", "dollars"]
        out[K + "pin_share_pct"] = _pct(int((t == "PIN").sum()), len(t))
    else:
        warn("card_behavior: single card rail in the file; PIN/SIG-by-merchant skipped")
    return out
