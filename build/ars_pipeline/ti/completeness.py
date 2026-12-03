"""
completeness.py: what a Transaction Intelligence build is missing, in one list.

Input:  the window (ti/window.py), the ODD's data month, the months with transaction rows, the deposits file.
Output: plain sentences, one per gap, in the pack as `input_gaps` and in the build log as `INPUT GAP`; and one line for
the deck's agenda slide, `input_gaps_note`.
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


def _spans(labels, starts) -> str:
    """['Nov 2025', 'Dec 2025', 'Apr 2026'] as 'Nov 2025 to Dec 2025, Apr 2026'. `starts`: every month of the window."""
    order = [f"{s:%b %Y}" for s in starts]
    runs = []
    for i in sorted(order.index(x) for x in labels):
        if runs and i == runs[-1][1] + 1:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    return ", ".join(order[a] if a == b else f"{order[a]} to {order[b]}" for a, b in runs)


def deck_note(period, months, anchor, txn_window, txn, deposits) -> str:
    """The same gaps as one line for the deck's agenda slide, in the client's words; '' with nothing missing."""
    starts = window.month_starts(period, months)
    end = starts[-1]
    span = f"{starts[0]:%b %Y} to {end:%b %Y}" if months > 1 else f"{end:%b %Y}"
    out = []
    missing = (txn_window or {}).get("txn_window_missing") or []
    if txn is None:
        out.append(f"No card transactions were available for {span}.")
    elif missing:
        out.append(f"Card transactions cover {months - len(missing)} of the {months} months from {span}; "
                   f"not available: {_spans(missing, starts)}.")
    if (anchor.year, anchor.month) != (end.year, end.month):
        out.append(f"Account data runs through {pd.Timestamp(anchor.year, anchor.month, 1):%b %Y}.")
    if deposits is None or not len(deposits):
        out.append("The deposits file was not available.")
    elif deposits["date"].max() < end:
        out.append(f"Deposits run through {deposits['date'].max():%b %Y}.")
    return " ".join(out)
