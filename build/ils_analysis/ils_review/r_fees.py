"""
Fee, repayment and exception-item figures: the R / Excel / Power BI pictures on the "Client
Analysis" slides of the hand-built ILS analysis deck, redrawn in Python from the raw extracts.

Replaced, one function each:
    kpi_rollup           365-Day KPI Rollup (an Excel range pasted in)             -> table
    fees_daily           Collected Fee Trending, Personal / Business (R line plot)  -> chart
    monthly_fee_table    the Excel range beside it (accounts, fees, fees per day, pay rate) -> table
    paid_vs_returned     Collected Fees - Paid vs. Returned Items (R stacked bars + Excel table)
    not_repaid           Percent of NSF/OD Items Not Repaid (R line plot with a smoother)
    exception_treemap    Trends in Exception Items (the notebook's treemap, cell 14)

Every function returns a `r_common.ChartResult` whose `numbers` and `tables` are written beside the
PNG as a sidecar, and records in `parity` how each figure compares with the hand-built deck when a
reference figure is supplied (`ref`). Nothing is invented: a measure the extract cannot support is
left out and the reason is in `notes`.
"""
from __future__ import annotations

import math
from decimal import ROUND_HALF_UP, Decimal

import numpy as np
import pandas as pd

from . import r_common as R
from .r_common import ChartResult, compare, plt

CHANNELS = ("ACH", "ATM", "CHK", "INT", "CSR", "BPY", "OTH", "POS")


def _month_range(fr, n=12):
    """The last n COMPLETE calendar months before the as-of date (month_complete: a month still
    running on the data's as-of date is partial and is left out)."""
    asof = fr.asof
    last_full = (asof.replace(day=1) - pd.Timedelta(days=1)) if asof.day != asof.days_in_month else asof
    end = last_full.to_period("M")
    return [end - i for i in range(n - 1, -1, -1)]


def _fmt_asof(ts):
    return f"{ts.month}/{ts.day}/{ts.year}"


def _half_up(v, d):
    """v rounded to d places with halves going up, as the analysis team's Excel output shows them (0.125% -> 0.13%,
    $10.005 -> $10.01). Python's own formatting sends an exact half to the even digit (0.12%). The value is first
    cut to 9 places so binary noise (0.12499999999999999) does not decide the half."""
    return Decimal(repr(round(float(v), 9))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)


def money_hu(v, d=0):
    """Money, rounded half up (see _half_up)."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "—"
    return f"${_half_up(v, d):,.{d}f}"


def pct_hu(v, d=2):
    """A percentage figure (already x100), rounded half up (see _half_up)."""
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "n/a"
    return f"{_half_up(v, d):,.{d}f}%"


def _cents(x):
    """A ZTrend money or count column back in float64 at the cent: the loader keeps these columns as float32, which
    stores $2,000.51 as 2000.510009765625, and a year of such values summed drifts by a dollar or more."""
    return x.astype("float64").round(2)


def _sum(x):
    return float(_cents(x).sum())


def _mon(m):
    return R.periods.mon_yy(f"{m.year}-{m.month:02d}")


def _month_name(m):
    return f"{m.start_time:%B %Y}"


# ═════════════════════════════ 365-day KPI rollup ═══════════════════════════
def kpi_rollup(fr, ref=None):
    ref = ref or {}
    za, asof = fr.za, fr.asof
    lo = asof - pd.Timedelta(days=365)
    cols = {}
    for t in ("Business", "Personal"):
        d = fr.segment(t)                  # a third type counts here by IsPersonal (Client 1245's Private Banking)
        if d.empty:
            continue
        o = d[d["acctstatus"].astype(str).str.upper() == "O"]
        fees = float(d["CollectedFees365"].sum())
        co = float(d["Chargeoff_Amt_365"].sum())
        refund = float(d["Refund_Amt_365"].sum())
        opened = int((pd.to_datetime(d["opendate"], errors="coerce") >= lo).sum())
        closed = int((pd.to_datetime(d["closeddate"], errors="coerce") >= lo).sum())
        codt = pd.to_datetime(d["Chargeoff_Date"], errors="coerce")
        co_n = int((codt >= lo).sum())
        is_user = pd.to_numeric(d["items365"], errors="coerce").fillna(0) >= 1
        users = int(is_user.sum())
        # The notebook's p1 (cell 97): a charged-off user is a user on a charged-off account whose charge-off date
        # falls in the 365 days; % closed accounts charged off is that count over accounts closed in the 365 days
        # (its numerator counts users, as the notebook's does); % active users is users over active accounts.
        co_flag = R._yes(d["Chargeoff_Account"]) if "Chargeoff_Account" in d.columns else pd.Series(True, index=d.index)
        co_users = int((co_flag & (codt >= lo) & is_user).sum())
        active_all = int(fr.active(d).sum())
        act = fr.active_open(t)
        act_users = int((pd.to_numeric(act["items365"], errors="coerce").fillna(0) >= 1).sum())
        bad_co, bad_rf = fr.co_problem is not None, fr.refund_problem is not None
        cols[t] = {
            "Data as of": _fmt_asof(asof),
            "Collected Fees": money_hu(fees), "Charge-Off Amount": "n/a" if bad_co else money_hu(co, 2),
            "Loss Rate": "n/a" if bad_co else (pct_hu(co / fees * 100, 1) if fees else "n/a"),
            "Refund Amt": "n/a" if bad_rf else money_hu(refund, 2),
            "Refund %": "n/a" if bad_rf else (pct_hu(refund / fees * 100, 1) if fees else "n/a"),
            "Active Checking Accts": f"{active_all:,}",
            "Open Accts": f"{len(o):,}", "Accts Opened (365 days)": f"{opened:,}",
            "Accts Closed (365 days)": f"{closed:,}",
            "Accounts Charged Off (365 days)": "n/a" if bad_co else f"{co_n:,}",
            "% Closed Accts Charged Off": "n/a" if bad_co else (pct_hu(co_users / closed * 100, 1) if closed else "n/a"),
            "Growth Rate": pct_hu((opened - closed) / len(o) * 100, 1) if len(o) else "n/a",
            "NSF/OD Users": f"{users:,}",
            "% Active Users": pct_hu(users / active_all * 100, 1) if active_all else "n/a",
            "Users Charged Off (365 days)": "n/a" if bad_co else f"{co_users:,}",
            "User Charge-Off Rate": "n/a" if bad_co else (pct_hu(co_users / users * 100, 1) if users else "n/a"),
            "Open Active Accts": f"{len(act):,}",
            "Open Active NSF/OD Users": f"{act_users:,}",
            "% Open Active Users": pct_hu(act_users / len(act) * 100, 1) if len(act) else "n/a",
        }
        raw = {"fees": fees, "charge_off": None if bad_co else co, "refund": None if bad_rf else refund,
               "open": len(o), "opened": opened,
               "closed": closed, "users": users}
        cols[t]["_raw"] = raw
    if not cols:
        return R.skipped("kpi_rollup", "365-day KPI rollup", "no Business or Personal accounts in the extract")
    types = list(cols)
    labels = [k for k in next(iter(cols.values())) if k != "_raw"]
    rows = [[lab] + [cols[t][lab] for t in types] for lab in labels]
    res = ChartResult("kpi_rollup", "365-day KPI rollup",
                      tables={"kpi": {"headers": ["Measure"] + types, "rows": rows}},
                      numbers={t: cols[t]["_raw"] for t in types})
    for t in types:
        for name, key in (("Collected Fees", "fees"), ("Charge-Off Amount", "charge_off"),
                          ("Refund Amt", "refund"), ("Open Accts", "open"), ("Accts Opened", "opened"),
                          ("Accts Closed", "closed"), ("NSF/OD Users", "users")):
            res.parity.append(compare(cols[t]["_raw"][key], ref.get(f"kpi.{t}.{key}"), measure=f"{t} {name}"))
    for p in (fr.co_problem, fr.refund_problem):
        if p:
            res.notes.append(p)
    res.notes.append("Active = more than $50 deposited or at least one NSF/OD item in the last 365 days (the analysis "
                     "notebook's definition). Open Active Accts are the open accounts among them; % Active Users is "
                     "NSF/OD users over active accounts; % Closed Accts Charged Off is users charged off in the 365 days "
                     "over accounts closed in the 365 days.")
    return res


# ═════════════════════════════ monthly fee table ═══════════════════════════
# The analysis notebook's 198_NEWTS_BETA (cells 86-87), one row per calendar month over the 12 to the last complete
# month, counted on NOTICES (one account on one notice date): OD accounts, collected fees, business days (the distinct
# notice dates in the month, since notices post on business days only), fees per business day, pay rate (paid items over
# items), ineligible (the share of notices with no ILS limit), and % fatal and the loss rate for the not-repaid slides.
# The fee-trending and not-repaid slides both read these rows, so their shared columns cannot disagree.
EWMA_SPAN = 30
EWMA_WARMUP = int(EWMA_SPAN * 1.25) + 1    # the notebook blanks rows 0..37 of its EWMA (cell 69: daily.loc[:37])


def monthly_rows(fr, accttype, n=12):
    """The 198_NEWTS_BETA months for one account type: a list of dicts, oldest first (months with no notice left out)."""
    nt = fr.notices
    if nt is None or nt.empty:
        return []
    s_all = nt[nt["accttype"] == accttype]
    if s_all.empty:
        return []
    ym = s_all["noticedate"].dt.to_period("M")
    bad_co = getattr(fr, "co_problem", None) is not None
    out = []
    for m in _month_range(fr, n):
        s = s_all[ym == m]
        if s.empty:
            continue
        fees = _sum(s["CollectedFees"])
        days = int(s["noticedate"].nunique())
        items = _sum(s["Items"]) if "Items" in s else float("nan")
        paid = _sum(s["PD"]) if "PD" in s else float("nan")
        inelig = float(s["limit"].isna().sum()) / len(s) * 100 if "limit" in s else float("nan")
        row = {"month": str(m), "accounts": int(s["acctid"].nunique()), "fees": fees, "business_days": days,
               "fees_per_business_day": fees / days if days else 0.0,
               "pay_rate_pct": paid / items * 100 if items else float("nan"), "ineligible_pct": inelig,
               "notices": int(len(s))}
        if "nb_fatal" in s:
            row["fatal_pct"] = float(s["nb_fatal"].astype(bool).sum()) / len(s) * 100
            row["loss_rate_pct"] = None if bad_co else (_sum(s["nb_loss"]) / fees * 100 if fees else 0.0)
        out.append(row)
    return out


FEE_HEADERS = ["Month", "OD Accts", "Collected Fees", "Biz Days", "Fees / Biz Day", "Pay Rate", "Ineligible"]


def _fee_cells(r):
    return [_mon(pd.Period(r["month"], "M")), f"{r['accounts']:,}", money_hu(r["fees"]), f"{r['business_days']}",
            money_hu(r["fees_per_business_day"], 2), pct_hu(r["pay_rate_pct"]), pct_hu(r["ineligible_pct"])]


def monthly_fee_table(fr, accttype, n=12, ref=None):
    """The fee-trending table: the notebook's 198_NEWTS_BETA columns that describe fees (William's Collected Fee
    Trending slide). None with no notices for the account type."""
    if fr.zt_type(accttype) is None:
        return None
    rows = monthly_rows(fr, accttype, n)
    return {"headers": list(FEE_HEADERS), "rows": [_fee_cells(r) for r in rows], "numbers": rows}


def movement_phrase(cur, prev, fmt):
    """The +/-2% band (CLAUDE.md): within 2% 'almost flat'; up states the figures and the %; down gives the two
    figures and the % with no verb of movement."""
    if not prev:
        return None
    ch = (cur - prev) / prev * 100
    if abs(ch) <= 2:
        return f"almost flat: {fmt(cur)} against {fmt(prev)}"
    if ch > 0:
        return f"up {ch:.0f}%: {fmt(cur)} against {fmt(prev)}"
    return f"{fmt(cur)} against {fmt(prev)} ({ch:.0f}%)"


def _month_vs_year_ago(daily, fr):
    """Fees per business day in the last COMPLETE month against the same month a year earlier (complete months only).
    `daily` holds one row per notice date, so a month's business days are its rows: the table's basis."""
    m = _month_range(fr, 1)[0]
    prev = m - 12
    ym = daily.index.to_period("M")
    if not ((ym == m).any() and (ym == prev).any()) or daily.index.min() > prev.start_time:
        return None
    cur = float(daily[ym == m].sum()) / int((ym == m).sum())
    old = float(daily[ym == prev].sum()) / int((ym == prev).sum())
    return {"month": str(m), "per_business_day": cur, "year_earlier_month": str(prev),
            "year_earlier_per_business_day": old,
            "phrase": f"{_mon(m)} against {_mon(prev)}, collected fees per business day "
                      f"{movement_phrase(cur, old, money_hu)}"}


# ═════════════════════════════ daily collected fees ════════════════════════
def fees_daily(fr, accttype, out_dir, size=(6.5, 4.5), ref=None):
    """The notebook's 01_TS_FEES (cell 69): collected fees summed by notice date, one point per date that has notices
    (no zero-filled weekends or holidays), with an exponentially weighted moving average over those dates (span 30,
    adjust=False) whose first 38 values are left out as warm-up. Every day is drawn at full height."""
    key = f"fees_daily_{accttype.lower()}"
    z = fr.zt_type(accttype)
    if z is None or z.empty:
        return R.skipped(key, f"Collected fees - {accttype}", "no ZTrend notices for this account type")
    ref = ref or {}
    daily = _cents(z["CollectedFees"]).groupby(z["noticedate"]).sum().sort_index()
    # The slide's table is the last 12 complete months. An account type whose notices all fall before them (a small
    # business book with no recent notices) has no table, and the slide
    # would claim a window it does not have, so it is skipped and says why.
    tbl = monthly_fee_table(fr, accttype, ref=ref)
    if not tbl or not tbl.get("rows"):
        return R.skipped(key, f"Collected fees - {accttype}",
                         f"no notices in the last 12 complete months (its notices run "
                         f"{daily.index.min():%Y-%m-%d} to {daily.index.max():%Y-%m-%d})")
    if len(daily) <= EWMA_WARMUP:
        return R.skipped(key, f"Collected fees - {accttype}",
                         f"{len(daily)} notice days, too few for the 30-day average (its first {EWMA_WARMUP} days are warm-up)")
    ewma = daily.ewm(span=EWMA_SPAN, adjust=False).mean()
    ewma.iloc[:EWMA_WARMUP] = np.nan
    last_day = daily.index.max()
    fig, ax = R.new_fig(*size)
    # the average is the mark; each notice day is drawn behind it at full height (no day is cut off by the axis)
    ax.plot(daily.index, daily.values, color=R.STEEL_SOFT, linewidth=0.6, alpha=0.65, label="Each notice day")
    ax.plot(ewma.index, ewma.values, color=R.NAVY, linewidth=2.8, label="30-day average (EWMA over notice days)")
    ax.scatter([last_day], [ewma.values[-1]], color=R.ORANGE, s=38, zorder=5)
    ax.annotate(f"30-day average to {last_day:%b} {last_day.day}, {last_day.year}:\n{money_hu(ewma.values[-1])} per notice day",
                (last_day, ewma.values[-1]), (-10, 40), textcoords="offset points", ha="right", fontsize=10,
                color=R.NAVY, fontweight="bold", bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=R.ORANGE, lw=1),
                arrowprops=dict(arrowstyle="-", color=R.ORANGE, lw=1))
    R.style_axes(ax)
    R.month_ticks(ax, daily.index.min(), daily.index.max(), every=3)
    ax.yaxis.set_major_formatter(lambda v, _: f"${v:,.0f}")
    ax.set_ylim(0, max(float(daily.max()) * 1.06, 1.0))
    ax.set_ylabel("Collected fees per notice day", fontsize=10.5, color=R.TICK)
    ax.legend(loc="upper left", frameon=False, fontsize=10, labelcolor=R.TICK, ncol=2)
    fig.tight_layout()
    path = R.save(fig, out_dir, key)
    valid = ewma.dropna()
    res = ChartResult(key, f"Collected fees - {accttype}", path,
                      numbers={"first_day": str(daily.index.min())[:10], "last_day": str(daily.index.max())[:10],
                               "notice_days": int(len(daily)), "total_fees": float(daily.sum()),
                               "max_day_fees": float(daily.max()), "max_day": str(daily.idxmax())[:10],
                               "latest_30d_avg": float(valid.values[-1]), "latest_30d_avg_date": str(last_day)[:10],
                               "first_30d_avg": float(valid.values[0]), "ewma_span": EWMA_SPAN,
                               "ewma_warmup_days": EWMA_WARMUP, "day_basis": "notice days"})
    res.numbers["year_on_year"] = _month_vs_year_ago(daily, fr)
    res.notes.append("The line is the 30-day average of daily collected fees: an exponentially weighted moving average "
                     f"(span {EWMA_SPAN}) over the dates that have notices, its first {EWMA_WARMUP} days left out as "
                     "warm-up, as the analysis notebook draws it. Each notice day is drawn behind it at full height.")
    res.tables["monthly"] = {"headers": tbl["headers"], "rows": tbl["rows"]}
    res.numbers["monthly"] = tbl["numbers"]
    for r in tbl["numbers"][:1] + tbl["numbers"][-1:]:
        for fld, nm in (("accounts", "OD accounts"), ("fees", "collected fees"), ("pay_rate_pct", "pay rate %"),
                        ("fees_per_business_day", "fees per business day")):
            res.parity.append(compare(r[fld], ref.get(f"fees.{accttype}.{r['month']}.{fld}"),
                                      measure=f"{accttype} {r['month']} {nm}"))
    return res


# ═════════════════════════════ paid vs returned ═════════════════════════════
# The analysis team's paid_returned_files.py (collected_fees_paid_vs_returned): ZTrend item rows over the 12 calendar
# months to the last complete month, Personal and Business, with a Total row computed from the summed figures.
def _pvr_from_sums(tot_items, tot_fees, paid_items, paid_fees, paid_amt, tot_amt):
    ret_items, ret_fees, ret_amt = tot_items - paid_items, tot_fees - paid_fees, tot_amt - paid_amt
    return {"total_items": tot_items, "collected_fees": tot_fees, "paid_items": paid_items,
            "pct_paid_items": paid_items / tot_items * 100 if tot_items else 0.0,
            "paid_fees": paid_fees, "pct_fees_paid": paid_fees / tot_fees * 100 if tot_fees else 0.0,
            "paid_item_amount": paid_amt, "purchase_power": paid_amt / paid_fees if paid_fees else 0.0,
            "returned_items": ret_items, "pct_returned_items": ret_items / tot_items * 100 if tot_items else 0.0,
            "returned_fees": ret_fees, "pct_returned_fees": ret_fees / tot_fees * 100 if tot_fees else 0.0,
            "returned_item_amount": ret_amt}


def _pvr_sums(s):
    paid = s[s["PD"] == 1]
    return (_sum(s["Items"]), _sum(s["CollectedFees"]), _sum(paid["Items"]), _sum(paid["CollectedFees"]),
            _sum(paid["Item_Amts"]), _sum(s["Item_Amts"]))


def paid_vs_returned_stats(fr, accttype, n=12):
    z = fr.zt_type(accttype)
    if z is None or z.empty:
        return None
    mons = _month_range(fr, n)
    s = z[z["noticedate"].dt.to_period("M").isin(mons)]
    if s.empty or not float(s["Items"].sum()):
        return None          # notices, but none in the window: no shares to show
    out = _pvr_from_sums(*_pvr_sums(s))
    out.update({"first_month": str(mons[0]), "last_month": str(mons[-1]), "_sums": _pvr_sums(s)})
    return out


def paid_vs_returned_total(stats):
    """The Total row: every account type's figures summed, its shares and purchase power recomputed from the sums (the
    analysis team's table does the same; an average of the two rows' percentages would be wrong)."""
    sums = [sum(v) for v in zip(*(s["_sums"] for s in stats.values()))]
    out = _pvr_from_sums(*sums)
    first = next(iter(stats.values()))
    out.update({"first_month": first["first_month"], "last_month": first["last_month"]})
    return out


PVR_HEADERS = ["Account Type", "Total Items", "Collected Fees", "Paid Items", "% Paid Items", "Paid Fees",
               "% Total Fees Paid", "Paid Item Amount", "Purchase Power x", "Returned Items", "% Returned Items",
               "Returned Fees", "% Returned Fees", "Returned Item Amount"]


def _pvr_cells(label, s):
    return [label, f"{s['total_items']:,.0f}", money_hu(s["collected_fees"]), f"{s['paid_items']:,.0f}",
            pct_hu(s["pct_paid_items"]), money_hu(s["paid_fees"]), pct_hu(s["pct_fees_paid"]),
            money_hu(s["paid_item_amount"]), f"{_half_up(s['purchase_power'], 1)}", f"{s['returned_items']:,.0f}",
            pct_hu(s["pct_returned_items"]), money_hu(s["returned_fees"]), pct_hu(s["pct_returned_fees"]),
            money_hu(s["returned_item_amount"])]


def paid_vs_returned_words(stats):
    """The slide's spoken line and its second reading note, worded from the figures (the line used to be a constant,
    "about a quarter of the fee dollars", over a slide that showed about 5%). -> (say_first, reading_note)."""
    types = [t for t in ("Personal", "Business") if t in stats] or list(stats)
    fees = [f"{pct_hu(stats[t]['pct_returned_fees'])} of {t.lower()} fee dollars" for t in types]
    say = (f"Returned items bring in {' and '.join(fees)}; the rest comes from items the program paid. "
           "Every column is in the table above the bars.")
    parts = []
    for t in types:
        s = stats[t]
        ri, rf = float(_half_up(s["pct_returned_items"], 2)), float(_half_up(s["pct_returned_fees"], 2))
        rel = "above" if ri > rf else ("below" if ri < rf else "equal to")
        parts.append(f"{t}: returned items are {pct_hu(ri)} of items, {rel} their {pct_hu(rf)} share of fee dollars.")
    return say, " ".join(parts)


def paid_vs_returned(fr, out_dir, size=(7.2, 3.3), ref=None):
    key = "paid_vs_returned"
    stats = {t: paid_vs_returned_stats(fr, t) for t in ("Personal", "Business")}
    stats = {t: s for t, s in stats.items() if s}
    if not stats:
        return R.skipped(key, "Collected fees - paid vs. returned items", "no ZTrend notices")
    ref = ref or {}
    fig, axes = plt.subplots(1, len(stats), figsize=size, sharey=True)
    axes = np.atleast_1d(axes)
    for ax, (t, s) in zip(axes, stats.items()):
        xs = ["Collected fees", "Items"]
        paid = [s["pct_fees_paid"], s["pct_paid_items"]]
        ret = [100 - p for p in paid]
        ax.bar(xs, paid, color=R.NAVY, width=0.62, label="Paid")
        ax.bar(xs, ret, bottom=paid, color=R.ORANGE, width=0.62, label="Returned")
        for i, (p, r_) in enumerate(zip(paid, ret)):
            ax.text(i, p / 2, f"{_half_up(p, 1)}%", ha="center", va="center", color="white", fontsize=12, fontweight="bold")
            ax.text(i, p + r_ / 2, f"{_half_up(r_, 1)}%", ha="center", va="center", color="white", fontsize=11,
                    fontweight="bold")
        ax.set_title(f"{t} accounts", fontsize=12, color=R.NAVY, loc="left", fontweight="bold")
        R.style_axes(ax, grid="y")
        ax.set_ylim(0, 100)
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    axes[0].set_ylabel("Share of total", fontsize=10.5, color=R.TICK)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=2, frameon=False, fontsize=10.5, labelcolor=R.TICK)
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    path = R.save(fig, out_dir, key)
    total = paid_vs_returned_total(stats) if len(stats) > 1 else None
    nums = {t: {k: v for k, v in s.items() if k != "_sums"} for t, s in stats.items()}
    if total:
        nums["Total"] = total
    res = ChartResult(key, "Collected fees - paid vs. returned items", path, numbers=nums)
    rows = [_pvr_cells(t, s) for t, s in stats.items()]
    if total:
        rows.append(_pvr_cells("Total", total))
    for t, s in stats.items():
        for fld, nm in (("total_items", "total items"), ("collected_fees", "collected fees"),
                        ("paid_items", "paid items"), ("returned_fees", "returned fees")):
            res.parity.append(compare(s[fld], ref.get(f"paid_vs_returned.{t}.{fld}"), measure=f"{t} {nm}"))
    res.tables["summary"] = {"headers": list(PVR_HEADERS), "rows": rows}
    return res


# ═════════════════════════════ percent of items not repaid ══════════════════
# The analysis notebook's rule ('ILS Analysis - Python Script.ipynb' cells 30-34, 70, 86-87; William's client 1781
# FCU review, 2026-10): a charged-off account's 'fatal' notice is its notice nearest the account's last positive
# date (the largest Last_Positive_Date over its notices; the earliest notice on a tie). The chart is the daily
# share of notices that are fatal over the scoring window (425 to 60 days before the newest notice) with a lowess
# trend; the table is the notebook's 198_NEWTS_BETA, the 12 calendar months to the last complete month.
# Reproduced exactly on 1781 (all twelve monthly % Fatal Notices equal William's slide 35 on a pull cut at his
# 10/25 data date). Losses are the account's Chargeoff_Amt_365, once, on its fatal notice.

def _lowess(x, y, frac=0.4, iters=2):
    """Local linear regression with tricube weights and two robustness passes (Cleveland's lowess, as
    statsmodels' lowess(frac=0.4) the notebook draws); numpy only."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    n = len(x)
    if n < 4:
        return y.copy()
    r = max(2, int(math.ceil(frac * n)))
    fit, rob = np.zeros(n), np.ones(n)
    for _ in range(iters + 1):
        for i in range(n):
            d = np.abs(x - x[i])
            h = np.partition(d, r - 1)[r - 1] or 1.0
            w = np.clip(1 - (d / h) ** 3, 0, None) ** 3 * rob
            sw = w.sum()
            if sw <= 0:
                fit[i] = y[i]
                continue
            xm, ym = (w * x).sum() / sw, (w * y).sum() / sw
            b = (w * (x - xm) ** 2).sum()
            slope = (w * (x - xm) * (y - ym)).sum() / b if b > 0 else 0.0
            fit[i] = ym + slope * (x[i] - xm)
        res = y - fit
        s = np.median(np.abs(res)) or 1e-12
        rob = np.clip(1 - (res / (6 * s)) ** 2, 0, None) ** 2
    return fit


def _fatal_frame(fr, accttype):
    """One account type's notices with the notebook's 'fatal' flag (r_common's nb_fatal) and its loss."""
    n = fr.notices
    if n is None or "nb_fatal" not in n.columns:
        return None
    s = n[n["accttype"] == accttype].copy()
    s["fatal"] = s["nb_fatal"].astype(bool)
    s["loss"] = s["nb_loss"]
    return s


def not_repaid(fr, accttype, out_dir, size=(6.2, 4.6), ref=None):
    key = f"not_repaid_{accttype.lower()}"
    s = _fatal_frame(fr, accttype)
    if s is None or s.empty:
        return R.skipped(key, f"Percent of NSF/OD items not repaid - {accttype}", "no ZTrend notices with a last positive date")
    top = fr.notices["noticedate"].max()
    lo, hi = top - pd.Timedelta(days=425), top - pd.Timedelta(days=60)
    w = s[(s["noticedate"] >= lo) & (s["noticedate"] <= hi)]
    daily = w.groupby("noticedate").agg(n=("acctid", "size"), f=("fatal", "sum"))
    if daily.empty:
        return R.skipped(key, f"Percent of NSF/OD items not repaid - {accttype}", "no notices in the window")
    rate = daily["f"] / daily["n"] * 100
    x = np.array([d.toordinal() for d in daily.index], float)
    # On a sparse series (most days with no fatal notice: 1781's business accounts) the robustness passes treat every
    # non-zero day as an outlier and pull the trend flat to zero, which read "-0.0%" beside a 6% series; such a series
    # takes the plain local fit.
    sparse = float((rate == 0).mean()) > 0.5
    trend = np.clip(_lowess(x, rate.to_numpy(), iters=0 if sparse else 2), 0, None)
    fig, ax = R.new_fig(*size)
    ax.plot(daily.index, rate.values, color=R.STEEL_SOFT, linewidth=0.8, alpha=0.75, label="Each notice day")
    ax.plot(daily.index, trend, color=R.NAVY, linewidth=2.8, label="Trend (lowess)")
    ax.scatter([daily.index[-1]], [trend[-1]], color=R.ORANGE, s=38, zorder=5)
    ax.annotate(f"Trend at {daily.index[-1]:%b} {daily.index[-1].day}, {daily.index[-1].year}: {trend[-1]:.1f}%",
                (daily.index[-1], trend[-1]), (-10, 34), textcoords="offset points", ha="right", fontsize=10,
                color=R.NAVY, fontweight="bold", bbox=dict(boxstyle="round,pad=0.3", fc="white", ec=R.ORANGE, lw=1),
                arrowprops=dict(arrowstyle="-", color=R.ORANGE, lw=1))
    R.style_axes(ax)
    R.month_ticks(ax, lo, hi, every=2)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.1f}%")
    # the axis reaches the highest day, so a spike is drawn whole, not cut off at the 99th percentile
    ax.set_ylim(0, max(float(np.nanmax(rate.values)) * 1.08, float(np.nanmax(trend)) * 1.6, 0.5))
    ax.set_ylabel("Share of notices not repaid", fontsize=10.5, color=R.TICK)
    ax.legend(loc="upper left", frameon=False, fontsize=10, labelcolor=R.TICK)
    fig.tight_layout()
    path = R.save(fig, out_dir, key)
    res = ChartResult(key, f"Percent of NSF/OD items not repaid - {accttype}", path,
                      numbers={"window": [str(lo)[:10], str(hi)[:10]], "notices": int(daily["n"].sum()),
                               "not_repaid_notices": int(daily["f"].sum()),
                               "rate_pct": float(daily["f"].sum() / max(1, daily["n"].sum()) * 100),
                               "trend_end_pct": float(trend[-1])})
    # the notebook's 198_NEWTS_BETA rows, shared with the fee-trending table (monthly_rows); figures rounded half up
    nums = monthly_rows(fr, accttype, 12)
    rows = [_fee_cells(r) + [pct_hu(r["fatal_pct"]), "n/a" if r["loss_rate_pct"] is None else pct_hu(r["loss_rate_pct"])]
            for r in nums]
    res.tables["monthly"] = {"headers": FEE_HEADERS + ["% Fatal", "Loss Rate"], "rows": rows}
    res.numbers["monthly"] = nums
    first = nums[0] if nums else None
    if first:
        res.parity.append(compare(first["fatal_pct"], (ref or {}).get(f"not_repaid.{accttype}.{first['month']}.fatal_pct"),
                                  tol=0.005, measure=f"{accttype} {first['month']} % fatal notices"))
    res.notes.append("A notice is not repaid ('fatal') when its account was charged off and it is the account's notice nearest "
                     "its last positive date: the analysis notebook's rule, counted once per charged-off account. % Fatal is "
                     "fatal notices over all notices in the month; Ineligible is the share of notices with no ILS limit; pay "
                     "rate is paid items over items. A recent month's rate keeps moving as later data lands, because an "
                     "account's last positive date can still move: the table runs to the last complete month, as the "
                     "notebook's does, but the chart stops 60 days before the newest notice.")
    if nums and nums[-1]["fatal_pct"] > 2 * max(1e-9, float(np.median([m["fatal_pct"] for m in nums[:-1]] or [0]))):
        res.notes.append(f"{nums[-1]['month']} reads {nums[-1]['fatal_pct']:.2f}% fatal against a median of "
                         f"{np.median([m['fatal_pct'] for m in nums[:-1]]):.2f}% for the eleven months before: it has had the "
                         "least time to settle and should be read with that in mind.")
    if getattr(fr, "co_problem", None) is not None:
        res.notes.append(fr.co_problem)
    return res


# ═════════════════════════════ exception items treemap ══════════════════════
def _squarify(values, x, y, w, h):
    """Squarified treemap (Bruls, Huizing, van Wijk): rectangles for `values` (descending) in the box."""
    rects = []
    vals = list(values)
    total = float(sum(vals)) or 1.0
    area = [v / total * w * h for v in vals]

    def worst(row, side):
        s = sum(row)
        return max(max(side * side * r / (s * s), s * s / (side * side * r)) for r in row if r > 0)

    i = 0
    while i < len(area):
        side = min(w, h)
        row = [area[i]]
        j = i + 1
        while j < len(area) and worst(row + [area[j]], side) <= worst(row, side):
            row.append(area[j])
            j += 1
        s = sum(row)
        if w >= h:                       # lay the row as a column on the left
            cw = s / h
            yy = y
            for a in row:
                rects.append((x, yy, cw, a / cw))
                yy += a / cw
            x, w = x + cw, w - cw
        else:                            # lay the row along the top
            rh = s / w
            xx = x
            for a in row:
                rects.append((xx, y, a / rh, rh))
                xx += a / rh
            y, h = y + rh, h - rh
        i = j
    return rects


def exception_window(fr):
    """The analysis notebook's treemap window (cell 14, generate_two_images_from_dfs): the 365 days back from the NEWEST
    notice date in ZTrend, both ends included. Not the data as-of date: notices stop a few days before it. -> (lo, hi)
    or None with no notices."""
    z = fr.zt
    if z is None or z.empty:
        return None
    hi = pd.Timestamp(z["noticedate"].max()).normalize()
    return hi - pd.Timedelta(days=365), hi


def _exception_items(fr, accttype):
    """ZTrend item rows of one account type in the exception window. The notebook splits the treemap into Personal and
    Business by the account's IsPersonal flag (a third account type goes where its flag puts it); without the flag, or
    for a third type asked for by name (the DBIC channel table's "Private Banking"), by account type."""
    win = exception_window(fr)
    if win is None:
        return None, None
    z = fr.zt
    lo, hi = win
    s = z[(z["noticedate"] >= lo) & (z["noticedate"] <= hi)]
    if accttype in ("Personal", "Business") and "IsPersonal" in fr.za.columns:
        ip = R._yes(fr.za.drop_duplicates("acctid").set_index("acctid")["IsPersonal"])
        personal = s["acctid"].map(ip)
        s = s[personal.notna() & (personal.astype(bool) == (accttype == "Personal"))]
    else:
        s = s[s["accttype"] == accttype]
    return s, win


def _flag(s, c):
    return pd.to_numeric(s[c], errors="coerce").fillna(0)


def _k(n):
    """The notebook's count label (format_k): thousands rounded to a whole K."""
    return f"{int(round(n / 1000))}K" if n >= 1000 else str(n)


def _window_text(win):
    lo, hi = win
    return f"{lo:%b} {lo.day}, {lo.year} to {hi:%b} {hi.day}, {hi.year}"


def channel_medians(fr, accttype, channels=None):
    """Median item amount (ZTrend Item_Amts) per presentment channel over the exception window (exception_window), plus
    "Total" over every item in those channels. Folded into the DBIC "Exception items by channel" slide (Aaron,
    2026-11-17: it and the treemap slide carried the same items, so they are one slide). None with no notices."""
    z = fr.zt_type(accttype)
    if z is None or z.empty or "Item_Amts" not in z.columns:
        return None
    s, win = _exception_items(fr, accttype)
    if s is None:
        return None
    want = None if channels is None else {str(c).upper() for c in channels}
    out, anyf = {}, pd.Series(False, index=s.index)
    for c in CHANNELS:
        if c not in s.columns or (want is not None and c not in want):
            continue
        flag = _flag(s, c) == 1
        if flag.any():
            out[c] = float(s.loc[flag, "Item_Amts"].pipe(_cents).median())
            anyf |= flag
    if not out:
        return None
    out["Total"] = float(s.loc[anyf, "Item_Amts"].pipe(_cents).median())
    return {"window": [str(win[0])[:10], str(win[1])[:10]], "medians": out}


def exception_treemap(fr, accttype, out_dir, size=(5.9, 3.3), ref=None):
    """The notebook's personal_treemap / business_treemap (cell 14): per channel, the items flagged for it (the flag
    summed) and their median item amount (rows flagged 1), over exception_window."""
    key = f"exception_items_{accttype.lower()}"
    z = fr.zt_type(accttype)
    if z is None or z.empty:
        return R.skipped(key, f"Exception items by channel - {accttype}", "no ZTrend notices")
    s, win = _exception_items(fr, accttype)
    have = [c for c in CHANNELS if c in s.columns]
    if not have:
        return R.skipped(key, f"Exception items by channel - {accttype}", "ZTrend carries no channel columns")
    stats = []
    for c in have:
        f = _flag(s, c)
        n = int(f.sum())
        if n:
            stats.append({"channel": c, "items": n, "median_amount": float(s.loc[f == 1, "Item_Amts"].pipe(_cents).median())})
    if not stats:
        return R.skipped(key, f"Exception items by channel - {accttype}", "no channel-coded items in the window")
    stats.sort(key=lambda r: -r["items"])
    palette = [R.NAVY, R.STEEL, R.TEAL, R.SLATE, R.GOLD, R.ORANGE, R.STEEL_SOFT, R.LABEL]
    fig, ax = R.new_fig(*size)
    ax.set_xlim(0, 1)
    ax.set_ylim(1, 0)
    ax.axis("off")
    rects = _squarify([r["items"] for r in stats], 0, 0, 1, 1)
    tiny = []
    for k, (r_, (x, y, w, h)) in enumerate(zip(stats, rects)):
        col = palette[k % len(palette)]
        ax.add_patch(plt.Rectangle((x, y), w, h, facecolor=col, edgecolor="white", linewidth=2))
        dark = col in (R.NAVY, R.TEAL, R.SLATE, R.ORANGE, R.STEEL)
        ink = "white" if dark else R.NAVY
        big = w * h > 0.05
        cnt = f"{_k(r_['items'])} items"
        if w < 0.12 or h < 0.16:
            # Client 1781: CHK and ATM labels ran over each other in slivers; a sliver is named below the chart
            tiny.append(f"{r_['channel']} {cnt}")
            continue
        ax.text(x + 0.012, y + 0.02, r_["channel"], ha="left", va="top", color=ink, fontsize=15 if big else 9.5,
                fontweight="bold")
        if big:
            ax.text(x + w / 2, y + h / 2, f"Median\n{money_hu(r_['median_amount'], 2)}", ha="center", va="center",
                    color=ink, fontsize=12)
        ax.text(x + 0.012, y + h - 0.02, cnt, ha="left", va="bottom", color=ink, fontsize=11 if big else 8.5)
    if tiny:
        fig.text(0.005, 0.0, "Smallest tiles: " + "; ".join(tiny), ha="left", va="bottom", fontsize=9, color=R.TICK)
        fig.subplots_adjust(0.005, 0.07, 0.995, 0.995)
    else:
        fig.subplots_adjust(0.005, 0.005, 0.995, 0.995)
    path = R.save(fig, out_dir, key)
    res = ChartResult(key, f"Exception items by channel - {accttype}", path,
                      numbers={"window": [str(win[0])[:10], str(win[1])[:10]], "window_text": _window_text(win),
                               "channels": stats, "total_items": int(sum(r["items"] for r in stats))})
    res.tables["channels"] = {"headers": ["Channel", "Items", "Median item amount"],
                              "rows": [[r["channel"], f"{r['items']:,}", money_hu(r["median_amount"], 2)] for r in stats]}
    res.notes.append("Tile area is the item count; the figure inside is the median item amount for that channel.")
    return res
