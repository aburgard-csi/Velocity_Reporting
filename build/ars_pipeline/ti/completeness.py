"""
completeness.py: what a Transaction Intelligence build is missing, in one list.

Input:  the window (ti/window.py), the ODD's data month, the months with transaction rows, the deposits file.
Output: plain sentences, one per gap, in the pack as `input_gaps` and in the build log as `INPUT GAP`.
Done when: an empty list means every month of the window has transaction rows, the ODD ends with the window,
and the deposits file covers the window's last month.

Each gap used to be one warning among hundreds. `ti_build.py --require-complete` stops on any of them, after the
files are read and before a figure is computed. It is off by default: of the 81 clients with transaction files on
hand, 3 had all 12 months of the Nov 2025 to Oct 2026 window (2026-12-02).
"""
import pandas as pd

from ti import window


def gaps(period, months, anchor, txn_window, txn, deposits) -> list:
    """`anchor`: the ODD's data month (year, month). `txn_window`: ctx.txn_window, None with no files on hand.
    `txn`: the transaction rows or None. `deposits`: the rows attached as `_deposit_raw`, or None."""
    out = []
    end = window.end_month(period)
    if (anchor.year, anchor.month) != (end.year, end.month):
        out.append(f"the ODD extract runs to {pd.Timestamp(anchor.year, anchor.month, 1):%b %Y}; the window ends {end:%b %Y}")
    if txn is None:
        out.append(f"no transaction rows for any of the {months} month(s) through {end:%b %Y}")
    else:
        missing = (txn_window or {}).get("txn_window_missing") or []
        if missing:
            out.append(f"no transaction rows for {len(missing)} of {months} month(s): {', '.join(missing)}")
    if deposits is None or not len(deposits):
        out.append("no deposits file that could be read")
    elif deposits["date"].max() < end:
        out.append(f"the deposits file runs only to {deposits['date'].max():%b %Y}; the window ends {end:%b %Y}")
    return out
