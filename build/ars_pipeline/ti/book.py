"""
book.py — which ODD accounts a client's Transaction Intelligence decks count, when the client's config says.

New to RPE (not a v5 port). Some extracts carry rows that are not accounts the institution counts as
open: client 1100's (2026.11) holds 335,048 rows against a core master file of about 153,000, after a
core conversion left legacy records in its ARS database. Counted as "open" they made the Attrition &
Retention deck's 186,639 accounts against the client's own ~145,000 (Daniel Wood, 2026-12-10).

The rule is OPT-IN, read from the client's entry in `ti_clients_config.json`; a client without these
keys gets its frame back untouched, so no other client's figures move:

  BookProductCodes   product codes the book counts (1100: CK01-CK04). Applies to every row, closed or
                     not: a legacy product's closed rows are not closings of the book.
  BookStatusCodes    status codes that count an account with no close date as open (1100: ACT).
  BookActiveMonths   an account with no close date counts only with a balance (current or average) or
                     card use (Swipes or Spend) in the last N months of the ODD (1100: 12).

The status and activity tests apply only to accounts with no close date. A closed account's status is
Closed and its balance $0 whatever it was while open, so testing it would remove every closure; a closed
row is kept on its product alone. What was left out is counted and stated (`summary`), never silent.

Neither key reuses EligibleStatusCodes / EligibleProductCodes: those drive the ARS eligibility funnel,
which is a different question (who can be mailed) from which accounts are open.
"""
from __future__ import annotations

import pandas as pd

from ti.core.periods import columns_for, split_tag

KEYS = ("BookProductCodes", "BookStatusCodes", "BookActiveMonths")


def configured(cfg) -> bool:
    return any((cfg or {}).get(k) for k in KEYS)


def _codes(values) -> set:
    return {str(v).strip().upper() for v in (values or [])}


def _text(frame, col):
    if col not in frame.columns:
        return None
    return frame[col].astype("string").str.strip().str.upper()


def _num(frame, col):
    if col not in frame.columns:
        return pd.Series(0.0, index=frame.index)
    s = frame[col]
    if not pd.api.types.is_numeric_dtype(s):
        s = pd.to_numeric(s.astype("string").str.replace(r"[$,\s]", "", regex=True), errors="coerce")
    return s.fillna(0)


def _recent(frame, suffix, months, anchor_month):
    """The `suffix` columns of the `months` calendar months ending at `anchor_month` (by the month in the
    name, never by position: an extract can skip a month). Without an anchor, the newest month on file."""
    cols = columns_for(frame.columns, suffix)
    if not cols or not months:
        return []
    def ym(c):
        m = split_tag(c)[0]
        return m.year * 12 + m.month - 1
    end = (anchor_month[0] * 12 + anchor_month[1] - 1) if anchor_month else max(ym(c) for c in cols)
    return [c for c in cols if end - months < ym(c) <= end]


def apply(frame: pd.DataFrame, cfg: dict, anchor_month=None, warn=print):
    """(frame, summary): the rows the book counts, and what was left out. `anchor_month` is (year, month),
    the ODD's data month; card use is read over the `BookActiveMonths` months ending there."""
    cfg = cfg or {}
    if not configured(cfg):
        return frame, None
    n = len(frame)
    keep = pd.Series(True, index=frame.index)
    closed = (pd.to_datetime(frame["Date Closed"], errors="coerce").notna() if "Date Closed" in frame.columns
              else pd.Series(False, index=frame.index))
    out = {"rows": n, "rule": {k: cfg.get(k) for k in KEYS if cfg.get(k)}}

    products = _codes(cfg.get("BookProductCodes"))
    if products:
        prod = _text(frame, "Prod Code")
        if prod is None:
            warn("account book: the ODD has no Prod Code column; BookProductCodes not applied")
        else:
            other = ~prod.isin(products).fillna(False).astype(bool)
            out["other_product"] = int((keep & other).sum())
            keep &= ~other

    statuses = _codes(cfg.get("BookStatusCodes"))
    if statuses:
        stat = _text(frame, "Stat Code")
        if stat is None:
            warn("account book: the ODD has no Stat Code column; BookStatusCodes not applied")
        else:
            other = ~closed & ~stat.isin(statuses).fillna(False).astype(bool)
            out["other_status"] = int((keep & other).sum())
            keep &= ~other

    months = int(cfg.get("BookActiveMonths") or 0)
    if months:
        balance = (_num(frame, "Curr Bal") != 0) | (_num(frame, "Avg Bal") != 0)
        used = pd.Series(False, index=frame.index)
        cols = _recent(frame, "Swipes", months, anchor_month) + _recent(frame, "Spend", months, anchor_month)
        if cols:
            used = frame[cols].apply(pd.to_numeric, errors="coerce").fillna(0).ne(0).any(axis=1)
        else:
            warn("account book: the ODD has no Swipes or Spend columns; activity is read on balances alone")
        idle = ~closed & ~balance & ~used
        out["idle"] = int((keep & idle).sum())
        out["active_months"] = months
        keep &= ~idle

    out["kept"] = int(keep.sum())
    out["left_out"] = n - out["kept"]
    out["open_kept"] = int((keep & ~closed).sum())
    warn(f"account book: {out['kept']:,} of {n:,} ODD rows counted ({out['open_kept']:,} with no close date); "
         f"left out: {out.get('other_product', 0):,} other products, {out.get('other_status', 0):,} open under "
         f"another status, {out.get('idle', 0):,} open with no balance or card use in {months or '-'} months")
    return frame[keep.to_numpy()].copy(), out


def rule_words(summary) -> str | None:
    """The rule as a phrase for a footnote ("status ACT, products CK01, CK02, a balance or card use in 12
    months"), None when no rule is set."""
    if not summary:
        return None
    rule = summary.get("rule") or {}
    parts = []
    if rule.get("BookStatusCodes"):
        parts.append("status " + "/".join(str(s) for s in rule["BookStatusCodes"]))
    if rule.get("BookProductCodes"):
        codes = [str(p) for p in rule["BookProductCodes"]]
        parts.append("products " + ", ".join(codes))
    if rule.get("BookActiveMonths"):
        parts.append(f"a balance or card use in {rule['BookActiveMonths']} months")
    return ", ".join(parts)


def note(summary) -> str | None:
    """One sentence for a slide's notes: which accounts are counted. None when no rule is set."""
    words = rule_words(summary)
    if not words:
        return None
    return (f"Open accounts counted: {words}; closed accounts on product alone. "
            f"{summary['left_out']:,} of {summary['rows']:,} ODD rows left out.")
