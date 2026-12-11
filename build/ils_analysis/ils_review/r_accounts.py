"""
Account-level figures: the R / Excel pictures on the eligibility, branch, Reg E and debit-decline
slides of the hand-built ILS analysis deck, redrawn in Python from the raw extracts.

Replaced, one function each:
    eligibility_chart    Eligibility Drilldown: accounts by OD status code, user segment, deposit band
    eligibility_tables   the two Excel ranges beside it (status-code table, items-segment table)
    branch_report        the per-branch figures the three below share (the notebook's b1p and TS_b_px frames)
    branch_bubbles       Branch Summary: items per user against eligibility / Reg E opt-in, POS/ATM share against
                         Reg E opt-in (R bubbles)
    branch_tables        the top-ten Excel tables (eligibility, items per user, POS/ATM share)
    branch_opened_regE   accounts opened vs Reg E opt-in rate by branch (R bar + line)
    reg_e_tables         Reg E Drilldown tables (by election, by account-opening year)
    reg_e_flow           the Reg E alluvial (R)
    debit_decline_tables Debit Declines tables (Excel)

Every function returns a `r_common.ChartResult` (numbers + tables for the sidecar); a population the
extract cannot support is skipped with the reason in `skipped`.
"""
from __future__ import annotations

import re
from collections import Counter

import numpy as np
import pandas as pd

from . import r_common as R
from .r_common import ChartResult, compare, money, pct, plt

DEP_BANDS = [("NO DEPS", None, None), ("LESS 1000", 0, 1000), ("1001-2000", 1000, 2000),
             ("2001-5000", 2000, 5000), ("5000+", 5000, None)]
USER_SEGMENTS = (("NON-USER", lambda i: i <= 0), ("USER", lambda i: (i > 0) & (i < 24)),
                 ("HEAVY USER (24+)", lambda i: i >= 24))
ITEM_BANDS = [("NO ITEMS", 0, 0), ("1-6 ITEMS", 1, 6), ("7-12 ITEMS", 7, 12), ("13-24 ITEMS", 13, 24),
              ("25-48 ITEMS", 25, 48), ("49+ ITEMS", 49, None)]


def _num(s):
    return pd.to_numeric(s, errors="coerce")


def _dep_band(v):
    v = _num(v)
    out = pd.Series("NO DEPS", index=v.index, dtype=object)
    out[(v > 0) & (v < 1000)] = "LESS 1000"
    out[(v >= 1000) & (v < 2000)] = "1001-2000"
    out[(v >= 2000) & (v < 5000)] = "2001-5000"
    out[v >= 5000] = "5000+"
    return out


def _code_label(s):
    """The OD status code as a label: numeric codes as whole numbers, text codes (Client 1245's
    "ACTIVE", "CUST OUT", ...) as written, an empty cell as "Blank"."""
    def one(v):
        if pd.isna(v) or not str(v).strip():
            return "Blank"
        n = pd.to_numeric(v, errors="coerce")
        return str(int(n)) if pd.notna(n) else str(v).strip().upper()
    return s.map(one)


def _eligible_codes(p):
    """Codes whose accounts mostly CAN overdraft (Client 1544's blank, client 1245's "ACTIVE"): the drilldown
    draws the codes that take accounts out of the program, so these are left off the chart."""
    can = _yes(p["CanOverdraft"]) if "CanOverdraft" in p.columns else pd.Series(False, index=p.index)
    share = can.groupby(p["code"]).mean()
    return set(share[share >= 0.5].index) | {"Blank"}


def _yes(s):
    return s.astype(str).str.lower().isin(("true", "1", "t", "y", "yes"))


def _population(fr, accttype):
    return fr.active_open(accttype)


# ═════════════════════════════ eligibility drilldown ═══════════════════════
def eligibility_chart(fr, accttype, out_dir, size=(6.4, 4.75)):
    key = f"eligibility_{accttype.lower()}"
    p = _population(fr, accttype)
    if p.empty:
        return R.skipped(key, f"Eligibility drilldown - {accttype}", "no open accounts with a deposit in 365 days")
    p = p.assign(code=_code_label(p["odstatuscode"]), band=_dep_band(p["DepAmt33"]), items=_num(p["items365"]).fillna(0))
    eligible = _eligible_codes(p)
    coded = p[~p["code"].isin(eligible)]
    if coded.empty:
        return R.skipped(key, f"Eligibility drilldown - {accttype}", "no account carries an OD status code that removes it")
    codes = sorted(coded["code"].unique(), key=lambda c: (len(c), c))
    colors = {"NO DEPS": R.STEEL, "LESS 1000": R.ORANGE, "1001-2000": R.TEAL, "2001-5000": R.SLATE, "5000+": R.GOLD}
    fig, axes = plt.subplots(1, 3, figsize=size, sharey=True)
    nums = {}
    for ax, (seg, fn) in zip(axes, USER_SEGMENTS):
        s = coded[fn(coded["items"])]
        bottom = np.zeros(len(codes))
        for b, _, _ in DEP_BANDS:
            vals = np.array([int(((s["code"] == c) & (s["band"] == b)).sum()) for c in codes], dtype=float)
            ax.bar(range(len(codes)), vals, bottom=bottom, color=colors[b], width=0.8, label=b)
            bottom += vals
        nums[seg] = {c: int(v) for c, v in zip(codes, bottom)}
        ax.set_xticks(range(len(codes)))
        # text codes ("CUST OUT", "INELIG PRD") run into each other level; numeric ones stay level
        long_ = any(len(c) > 3 for c in codes)
        ax.set_xticklabels(codes, fontsize=8 if long_ else 9, color=R.TICK,
                           rotation=60 if long_ else 0, ha="right" if long_ else "center")
        ax.set_title(seg, fontsize=10.5, color=R.NAVY, fontweight="bold")
        R.style_axes(ax)
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    axes[0].set_ylabel("Accounts", fontsize=10.5, color=R.TICK)
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=5, frameon=False, fontsize=9.5, labelcolor=R.TICK,
               title="33-day deposits", title_fontsize=9.5)
    long_ = any(len(c) > 3 for c in codes)
    fig.supxlabel("OD status code", fontsize=10, color=R.TICK, y=0.15)
    fig.tight_layout(rect=(0, 0.30 if long_ else 0.17, 1, 1))
    path = R.save(fig, out_dir, key)
    res = ChartResult(key, f"Eligibility drilldown - {accttype}", path,
                      numbers={"accounts_in_population": int(len(p)), "accounts_with_status_code": int(len(coded)),
                               "by_segment_and_code": nums})
    shown = ", ".join(sorted(eligible - {"Blank"})) or "none"
    res.notes.append(f"Accounts with no OD status code, or a code whose accounts can overdraft ({shown}), are not "
                     "drawn; they are in the table.")
    return res


def _cents(v):
    """A median for a money cell, rounded half up at the cent as the analysts' Excel tables show it: a median of two
    amounts can land on an exact half cent (x.665), which binary rounding sends down and Excel sends up."""
    from decimal import ROUND_HALF_UP, Decimal
    if v is None or pd.isna(v):
        return v
    return float(Decimal(repr(round(float(v), 6))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))   # 6 places drop float noise


def _pay_rate(s):
    """Paid items over items presented in 365 days (the notebook's PAY_RAT, PD_365 / items365); n/a with no items."""
    items = float(_num(s["items365"]).fillna(0).sum())
    return pct(float(_num(s["PD_365"]).fillna(0).sum()) / items * 100, 0) if items > 0 else "n/a"


def eligibility_tables(fr, accttype, ref=None):
    """The notebook's 199/200_OD_BETA (by OD status code) and 201/202_HU_BETA (by NSF/OD item segment) on open active
    accounts. As the notebook does (cell 17 fills the extract's numeric columns with 0 before any table), a blank
    DepAmt33 or depAmt365 counts as $0 in the medians: a blank is an account with no deposit in the window."""
    ref = ref or {}
    p = _population(fr, accttype)
    if p.empty:
        return None
    p = p.assign(code=_code_label(p["odstatuscode"]), items=_num(p["items365"]).fillna(0),
                 can=_yes(p["CanOverdraft"]), regE=p["RegEOptinvalue"].astype(str).str.upper().str.strip(),
                 dep33=_num(p["DepAmt33"]).fillna(0),
                 dep365=_num(p["depAmt365"]).fillna(0) if "depAmt365" in p.columns else np.nan)
    heads = ["OD Status Code", "Accounts", "Can Overdraft", "Users", "Reg E Opt In", "Median 33-Day Deposits", "Pay Rate"]
    rows, nums = [], {}
    order = sorted(p["code"].unique(), key=lambda c: (-int((p["code"] == c).sum()), c))
    for c in order:
        s = p[p["code"] == c]
        rows.append([c, f"{len(s):,}", f"{int(s['can'].sum()):,}", f"{int((s['items'] > 0).sum()):,}",
                     f"{int((s['regE'] == 'Y').sum()):,}", money(_cents(s["dep33"].median()), 2), _pay_rate(s)])
        nums[c] = len(s)
    rows.append(["Total", f"{len(p):,}", f"{int(p['can'].sum()):,}", f"{int((p['items'] > 0).sum()):,}",
                 f"{int((p['regE'] == 'Y').sum()):,}", money(_cents(p["dep33"].median()), 2), _pay_rate(p)])
    t1 = {"headers": heads, "rows": rows}
    # 201_HU_BETA: its REGE_OUT is opted in AND cannot overdraft (the hand-built deck heads it "Reg E Opt Out", which it
    # is not), so it is labelled for what it counts.
    heads2 = ["Segment", "Accounts", "% of Accounts", "Can Overdraft", "% Can OD", "Reg E Opt In",
              "Opted In, Cannot Overdraft", "Collected Fees", "% of Fees", "Median 33-Day Deposits",
              "Median 365-Day Deposits", "Pay Rate"]
    rows2 = []
    tot_fees = float(_num(p["CollectedFees365"]).sum()) or 1.0

    def seg_row(name, s):
        fees = float(_num(s["CollectedFees365"]).sum())
        return [name, f"{len(s):,}", pct(len(s) / len(p) * 100), f"{int(s['can'].sum()):,}", pct(s["can"].mean() * 100),
                f"{int((s['regE'] == 'Y').sum()):,}", f"{int(((s['regE'] == 'Y') & ~s['can']).sum()):,}",
                money(fees), pct(fees / tot_fees * 100), money(_cents(s["dep33"].median()), 2),
                money(_cents(pd.Series(s["dep365"]).median()), 2), _pay_rate(s)]
    for name, lo, hi in ITEM_BANDS:
        m = (p["items"] >= lo) & ((p["items"] <= hi) if hi is not None else True)
        if m.any():
            rows2.append(seg_row(name, p[m]))
    total = seg_row("Total", p)
    total[2], total[8] = "100.0%", "100.0%"
    rows2.append(total)
    t2 = {"headers": heads2, "rows": rows2}
    return {"codes": t1, "segments": t2, "population": int(len(p)),
            "eligible_pct": float(p["can"].mean() * 100),
            "parity": [compare(len(p), ref.get(f"eligibility.{accttype}.population"),
                               tol=0.03, measure=f"{accttype} open active accounts")]}


# ═════════════════════════════ branch summary ═════════════════════════════
# The analysis notebook's branch views (cells 44 and 129-144), with its populations:
#   * the bubble charts (122_br_elig, 123_br_rege, 126_br_pos_atm) and accounts opened against Reg E read its b1p
#     frame: every account of the type, of any status, at a branch with BRANCH_MIN_OPEN or more open accounts of the
#     type; eligibility is over open active accounts and Reg E opt-in over all open accounts;
#   * the top-ten tables (106_rank_items, 107_rank_atm, 108_rank_open_active_elig) read its TS_b_px frame: NSF/OD users
#     and items from the notices of the 365 days to the newest notice, any account status, at a branch with
#     BRANCH_MIN_OPEN or more active accounts of the type.
# Every branch code is shown, back-office codes included, as the notebook ranks them.
BRANCH_MIN_OPEN = 100


def _days_open(a, asof):
    """The notebook's DAYSOPEN: the account's own last update minus its open date (the data date where the extract has
    no lastupdate)."""
    last = pd.to_datetime(a["lastupdate"], errors="coerce") if "lastupdate" in a.columns else pd.Series(pd.NaT, index=a.index)
    return (last.fillna(asof) - pd.to_datetime(a["opendate"], errors="coerce")).dt.days


def _notice_window(fr, accttype):
    """ZTrend item rows of the type in the 365 days to the newest notice (the notebook's notice_range_end), or None."""
    zt = fr.zt_type(accttype)
    if zt is None or zt.empty:
        return None, None, None
    end = zt["noticedate"].max()
    lo = end - pd.Timedelta(days=364)
    return zt[(zt["noticedate"] >= lo) & (zt["noticedate"] <= end)], lo, end


def _pos_atm(w):
    """POS plus ATM items on each notice row (0 where the flags are blank); None when the extract has neither flag."""
    cols = [c for c in ("POS", "ATM") if c in w.columns]
    if not cols:
        return None
    return sum(_num(w[c]).fillna(0) for c in cols)


def branch_report(fr, accttype="Personal"):
    """The per-branch figures behind the branch summary slides, or None when there is nothing to show.
    -> {"chart": the b1p-style frame, "ranks": the TS_b_px-style frame (None without ZTrend), "portfolio": the type's
    own averages over every branch, "window": the notice window, "min_open": the smallest charted branch}"""
    a = fr.za[fr.za["accttype"] == accttype]
    a = a[a["branchname"].notna() & (a["branchname"].astype(str).str.strip() != "")]
    if a.empty:
        return None
    is_open = a["acctstatus"].astype(str).str.upper() == "O"
    active = fr.active(a)
    items = _num(a["items365"]).fillna(0)
    regE = a["RegEOptinvalue"].astype(str).str.upper().str.strip()
    can = _yes(a["CanOverdraft"])
    opened = pd.to_datetime(a["opendate"], errors="coerce")
    days_open = _days_open(a, fr.asof)
    w, lo, end = _notice_window(fr, accttype)
    pa_acct = None
    if w is not None and _pos_atm(w) is not None:
        pa_acct = _pos_atm(w).groupby(w["acctid"]).sum()
    f = pd.DataFrame({"name": a["branchname"].astype(str), "open": is_open, "open_active": is_open & active,
                      "open_active_elig": is_open & active & can, "open_Y": is_open & (regE == "Y"),
                      "user": items >= 1, "items": items, "active": active,
                      "pos_atm": a["acctid"].map(pa_acct).fillna(0) if pa_acct is not None else np.nan,
                      "opened365": opened >= fr.asof - pd.Timedelta(days=365),
                      "new90": days_open <= 90, "new90_Y": (days_open <= 90) & (regE == "Y")})
    g = f.groupby("name").sum(numeric_only=True)
    g["eligible"] = g["open_active_elig"] / g["open_active"].where(g["open_active"] > 0)
    g["optin"] = g["open_Y"] / g["open"].where(g["open"] > 0)
    g["items_per_user"] = g["items"] / g["user"].where(g["user"] > 0)
    g["pos_atm_pct"] = g["pos_atm"] / g["items"].where(g["items"] > 0) if pa_acct is not None else np.nan
    g["optin_new90"] = g["new90_Y"] / g["new90"].where(g["new90"] > 0)
    chart = g[g["open"] >= BRANCH_MIN_OPEN].copy()
    tot = f.sum(numeric_only=True)
    portfolio = {"items_per_user": float(tot["items"] / tot["user"]) if tot["user"] else np.nan,
                 "eligible": float(tot["open_active_elig"] / tot["open_active"]) if tot["open_active"] else np.nan,
                 "optin": float(tot["open_Y"] / tot["open"]) if tot["open"] else np.nan,
                 "pos_atm_pct": float(tot["pos_atm"] / tot["items"]) if pa_acct is not None and tot["items"] else np.nan,
                 "user": np.nan}
    ranks = None
    if w is not None:
        nm = w["acctid"].map(fr.za.drop_duplicates("acctid").set_index("acctid")["branchname"]).astype(str)
        wi = w.assign(name=nm, it=_num(w["Items"]).fillna(0) if "Items" in w.columns else 1.0,
                      pa=_pos_atm(w) if pa_acct is not None else np.nan)
        r = wi.groupby("name").agg(users=("acctid", "nunique"), items=("it", "sum"), pa=("pa", "sum"))
        r["items_per_user"] = r["items"] / r["users"].where(r["users"] > 0)
        r["pos_atm_pct"] = r["pa"] / r["items"].where(r["items"] > 0) if pa_acct is not None else np.nan
        r = r.join(g[["active", "eligible"]], how="left")
        ranks = r[r["active"] >= BRANCH_MIN_OPEN].copy()
    return {"chart": chart, "ranks": ranks, "portfolio": portfolio, "window": (lo, end),
            "min_open": int(chart["open"].min()) if len(chart) else None}


BRANCH_VIEWS = {
    # key: (title, x column, x label, y column, y label, size column, size label)
    "branch_eligibility": ("Items per user by eligibility", "items_per_user", "NSF/OD items per user, last 365 days",
                           "eligible", "Open active accounts that can overdraft", "user", "NSF/OD users"),
    "branch_regE": ("Items per user by Reg E opt-in", "items_per_user", "NSF/OD items per user, last 365 days",
                    "optin", "Open accounts opted in to Reg E", "user", "NSF/OD users"),
    "branch_atm": ("POS and ATM share by Reg E opt-in", "pos_atm_pct", "Share of NSF/OD items from POS or ATM, last 365 days",
                   "optin", "Open accounts opted in to Reg E", "items_per_user", "NSF/OD items per user"),
}


def branch_bubbles(fr, accttype, out_dir, size=(6.1, 4.55), rep=None):
    outs = {}
    rep = rep if rep is not None else branch_report(fr, accttype)
    g = rep["chart"] if rep else None
    for key_, (ttl, xc, xl, yc, yl, sc, sl) in BRANCH_VIEWS.items():
        key = f"{key_}_{accttype.lower()}"
        gg = None if g is None else g.dropna(subset=[xc, yc])
        if gg is None or len(gg) < 3:
            why = ("no POS or ATM flags in the ZTrend extract, or no ZTrend extract"
                   if key_ == "branch_atm" and g is not None and g[xc].isna().all()
                   else f"fewer than 3 {accttype.lower()} branches with {BRANCH_MIN_OPEN}+ open accounts")
            outs[key_] = R.skipped(key, ttl, why)
            continue
        fig, ax = R.new_fig(*size)
        scale_x = 100 if xc == "pos_atm_pct" else 1
        x, y = gg[xc].to_numpy(dtype=float) * scale_x, gg[yc].to_numpy(dtype=float) * 100
        sz = gg[sc].to_numpy(dtype=float)
        s = 40 + (sz / max(sz.max(), 1e-9)) * 520
        ax.scatter(x, y, s=s, c=sz, cmap=_ramp(), alpha=0.9, edgecolors="white", linewidths=0.8, zorder=3)
        ax.axvline(rep["portfolio"][xc] * scale_x, color=R.ORANGE, linestyle="--", linewidth=1.4, zorder=2)
        ax.axhline(rep["portfolio"][yc] * 100, color=R.ORANGE, linestyle="--", linewidth=1.4, zorder=2)
        labels = branch_labels(gg.index)
        R.style_axes(ax, grid="both")
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
        if scale_x == 100:
            ax.xaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
        ax.set_xlabel(xl, fontsize=10, color=R.TICK)
        ax.set_ylabel(yl, fontsize=10, color=R.TICK)
        ax.margins(0.1)
        fig.tight_layout()
        place_bubble_labels(fig, ax, x, y, s, [labels[str(nm).strip()] for nm in gg.index])
        path = R.save(fig, out_dir, key)

        def _f(v, k=1):
            return None if pd.isna(v) else float(v) * k
        outs[key_] = ChartResult(key, ttl, path,
                                 numbers={"branches_plotted": int(len(gg)), "min_open_accounts": BRANCH_MIN_OPEN,
                                          "smallest_branch_open_accounts": rep["min_open"], "bubble_size": sl,
                                          "portfolio": {k: _f(v) for k, v in rep["portfolio"].items()},
                                          "by_branch": {n: {"open": int(r.open), "users_any_status": int(r.user),
                                                            "items_per_user": _f(r.items_per_user),
                                                            "eligible_pct": _f(r.eligible, 100), "optin_pct": _f(r.optin, 100),
                                                            "pos_atm_pct": _f(r.pos_atm_pct, 100), "items": int(r["items"])}
                                                        for n, r in gg.iterrows()}})
    return outs


def place_bubble_labels(fig, ax, xs, ys, areas, texts, fontsize=7.5):
    """Label each bubble where the label does not cover another label. Each label tries, in order: above the bubble
    (where every label used to sit), below it, right of it, left of it; it takes the first spot clear of the labels
    already placed, else the spot with the least overlap. Bubbles are labelled largest first, so a crowded cluster
    keeps its big branches' labels above. Client 1587 (2026-12-11): 26 branches, a dense middle, labels on labels.
    Call after tight_layout so the positions are final. -> the Text artists, in the order given."""
    from matplotlib import patheffects
    from matplotlib.transforms import Bbox
    renderer = fig.canvas.get_renderer()
    px = fig.dpi / 72.0
    pts = ax.transData.transform(np.column_stack([xs, ys]))
    bubbles = [Bbox.from_extents(cx - np.sqrt(a) / 2 * px, cy - np.sqrt(a) / 2 * px,
                                 cx + np.sqrt(a) / 2 * px, cy + np.sqrt(a) / 2 * px)
               for (cx, cy), a in zip(pts, areas)]
    halo = [patheffects.withStroke(linewidth=2.2, foreground="white")]

    def _area(a, b):
        return max(0.0, min(a.x1, b.x1) - max(a.x0, b.x0)) * max(0.0, min(a.y1, b.y1) - max(a.y0, b.y0))
    placed, out = [], [None] * len(texts)
    for i in sorted(range(len(texts)), key=lambda k: -float(areas[k])):
        r = float(np.sqrt(areas[i])) / 2                     # bubble radius in points (scatter s is area in pt^2)
        d = r * 0.72 + 2
        spots = [((0, 8), "center", "baseline"), ((0, -(r + 2)), "center", "top"),
                 ((r + 3, 0), "left", "center"), ((-(r + 3), 0), "right", "center"),
                 ((d, d), "left", "bottom"), ((-d, d), "right", "bottom"),
                 ((d, -d), "left", "top"), ((-d, -d), "right", "top")]
        best = None
        for off, ha, va in spots:
            t = ax.annotate(texts[i], (xs[i], ys[i]), off, textcoords="offset points", ha=ha, va=va,
                            fontsize=fontsize, color=R.TICK, zorder=4, path_effects=halo)
            bb = t.get_window_extent(renderer).expanded(1.04, 1.10)
            # Another label is never acceptable to cover; another branch's bubble costs less (the halo keeps
            # the label legible over it). The label's own bubble is not an obstacle.
            hit = ((sum(_area(bb, p) for p in placed) + bb.width * bb.height - _area(bb, ax.bbox)) * 20
                   + sum(_area(bb, b) for j, b in enumerate(bubbles) if j != i))
            if best is None or hit < best[0]:
                if best is not None:
                    best[1].remove()
                best = (hit, t, bb)
            else:
                t.remove()
            if hit == 0:
                break
        placed.append(best[2])
        out[i] = best[1]
    return out


def _ramp():
    from matplotlib.colors import LinearSegmentedColormap
    return LinearSegmentedColormap.from_list("rpe_blue", [R.STEEL_SOFT, R.STEEL, R.NAVY])


def _short(name, n=16):
    s = str(name).strip()
    return s if len(s) <= n else s[:n - 1] + "."


_BRANCH_SEP = re.compile(r"\s+-\s+")
_BRANCH_TAIL = re.compile(r"\s+(BRANCH|BR\.?|OFFICE|OFC\.?)$", re.IGNORECASE)


def branch_labels(names, n=16):
    """Short labels for a set of branch names, keyed by the stripped name. A core that files branches as
    "<BANK NAME> - <BRANCH>" gave every label the same truncated bank prefix (Client 1587, 2026-12-11: every
    bubble read the same cut-off bank name). A leading "<head> - " shared by two or more of the names is dropped, so the
    label is the part that tells branches apart; a name still too long loses a trailing BRANCH / BR / OFFICE
    before it is cut. Names without the shared head (a loan office, a department) keep their own text."""
    names = [str(x).strip() for x in names]
    heads = Counter(_BRANCH_SEP.split(x, 1)[0].strip().upper() for x in names if _BRANCH_SEP.search(x))
    shared = {h for h, c in heads.items() if c >= 2}
    out = {}
    for x in names:
        t = x
        parts = _BRANCH_SEP.split(x, 1)
        if len(parts) == 2 and parts[0].strip().upper() in shared and parts[1].strip():
            t = parts[1].strip()
        if len(t) > n:
            t = _BRANCH_TAIL.sub("", t).strip() or t
        out[x] = _short(t, n)
    return out


def branch_tables(fr, accttype, rep=None):
    """The notebook's three top-ten tables. Without a ZTrend extract the users and items are the accounts' own 365-day
    counts (items365, every status) and the POS / ATM table is left out."""
    rep = rep if rep is not None else branch_report(fr, accttype)
    if rep is None:
        return None
    r, from_notices = rep["ranks"], True
    if r is None:
        from_notices = False
        r = rep["chart"].rename(columns={"user": "users"})
    if len(r) < 3:
        return None
    top_e = r.dropna(subset=["eligible"]).sort_values("eligible", ascending=False).head(10)
    top_i = r.dropna(subset=["items_per_user"]).sort_values("items_per_user", ascending=False).head(10)
    t1 = {"headers": ["Rank", "Branch", "NSF/OD Users", "% Eligible"],
          "rows": [[i, n, f"{int(x.users):,}", pct(x.eligible * 100)] for i, (n, x) in enumerate(top_e.iterrows(), 1)]}
    t2 = {"headers": ["Rank", "Branch", "NSF/OD Users", "Items per User"],
          "rows": [[i, n, f"{int(x.users):,}", f"{x.items_per_user:.1f}"] for i, (n, x) in enumerate(top_i.iterrows(), 1)]}
    t3 = None
    if from_notices and r["pos_atm_pct"].notna().any():
        top_a = r.dropna(subset=["pos_atm_pct"]).sort_values("pos_atm_pct", ascending=False).head(10)
        t3 = {"headers": ["Rank", "Branch", "NSF/OD Items", "% POS / ATM"],
              "rows": [[i, n, f"{int(x['items']):,}", pct(x.pos_atm_pct * 100)] for i, (n, x) in enumerate(top_a.iterrows(), 1)]}
    return {"eligible": t1, "items_per_user": t2, "pos_atm": t3, "branches": int(len(r)), "min_accounts": BRANCH_MIN_OPEN,
            "chart_branches": int(len(rep["chart"])), "from_notices": from_notices,
            "window": rep["window"] if from_notices else None}


def branch_opened_regE(fr, accttype, out_dir, size=(12.1, 4.2), rep=None):
    """Accounts opened in 365 days (any current status) and the Reg E opt-in of accounts open 90 days or less (the
    notebook's REGE_NEW_90: the account's own last update minus its open date), by branch, with the values labelled."""
    key = f"branch_opened_regE_{accttype.lower()}"
    ttl = "Accounts opened and Reg E opt-in by branch"
    rep = rep if rep is not None else branch_report(fr, accttype)
    if rep is None or len(rep["chart"]) < 3:
        return R.skipped(key, ttl, f"fewer than 3 branches with {BRANCH_MIN_OPEN}+ open {accttype.lower()} accounts")
    g = rep["chart"].copy()
    g["rate"] = g["optin_new90"] * 100
    g = g.sort_values(["rate", "opened365"], ascending=[False, False], na_position="last")
    fig, ax = R.new_fig(*size)
    xs = list(range(len(g)))
    bars = ax.bar(xs, g["opened365"], color=R.NAVY, width=0.7, label="Accounts opened, last 365 days (any status)")
    top = float(g["opened365"].max() or 1)
    for b, v in zip(bars, g["opened365"]):           # inside the bar's foot, clear of the opt-in labels above the line
        inside = b.get_height() >= top * 0.12
        ax.text(b.get_x() + b.get_width() / 2, top * 0.02 if inside else b.get_height() + top * 0.015, f"{int(v):,}",
                ha="center", va="bottom", fontsize=9, color="white" if inside else R.NAVY, fontweight="bold")
    ax.set_xticks(xs)
    tick = branch_labels(g.index, 14)
    ax.set_xticklabels([tick[str(n).strip()] for n in g.index], rotation=55, ha="right", fontsize=8, color=R.TICK)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:,.0f}")
    ax.set_ylabel("Accounts opened", fontsize=10, color=R.TICK)
    ax.set_ylim(0, top * 1.18)
    R.style_axes(ax)
    ax2 = ax.twinx()
    ax2.plot(xs, g["rate"], color=R.TEAL, linewidth=2.2, marker="o", markersize=4,
             label="Reg E opt-in, accounts open 90 days or less")
    for i, v in zip(xs, g["rate"]):
        if pd.notna(v):
            ax2.annotate(f"{v:.0f}%", (i, v), (0, 7), textcoords="offset points", ha="center", fontsize=9,
                         color=R.TEAL, fontweight="bold")
    ax2.set_ylim(0, 100)
    ax2.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    ax2.tick_params(axis="y", labelsize=10, colors=R.TICK)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_color(R.MUTED)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, loc="upper center", ncol=2, frameon=False, fontsize=9.5, labelcolor=R.TICK,
              bbox_to_anchor=(0.5, 1.12))
    fig.tight_layout()
    path = R.save(fig, out_dir, key)
    return ChartResult(key, ttl, path,
                       numbers={"branches": int(len(g)), "min_open_accounts": BRANCH_MIN_OPEN,
                                "by_branch": {n: {"opened_365_any_status": int(r.opened365), "open_90_days_or_less": int(r.new90),
                                                  "optin_90_pct": None if pd.isna(r.rate) else float(r.rate)}
                                              for n, r in g.iterrows()}},
                       notes=["Accounts opened counts every account opened in the 365 days to the data date, whatever its status "
                              "now. The opt-in rate is over accounts whose last update is 90 days or less after their open "
                              "date (the analysis notebook's REGE_NEW_90)."])


# ═════════════════════════════ Reg E drilldown ═════════════════════════════
REG_E_ORDER = ("D", "N", "Y")          # the notebook's row order (111_REGE groups by the value, so D, N, Y)


def _year_bins(last_year):
    """The notebook's 112_REG2 year bands (cell 61), run on to the data's own year rather than stopping at 2026."""
    bins = [(None, 1960, "<= 1960"), (1961, 1970, "1961-1970"), (1971, 1980, "1971-1980"), (1981, 1990, "1981-1990"),
            (1991, 2000, "1991-2000"), (2001, 2010, "2001-2010")]
    return bins + [(y, y, str(y)) for y in range(2011, int(last_year) + 1)]


def reg_e_tables(fr, accttype="Personal", ref=None):
    """By election: the notebook's 111_REGE, open active accounts with a Reg E value, rows D, N, Y. By year opened: its
    112_REG2, every account of the type whatever its status (closed and charged-off accounts included)."""
    p = _population(fr, accttype)
    if p.empty:
        return None
    p = p.assign(items=_num(p["items365"]).fillna(0), can=_yes(p["CanOverdraft"]),
                 regE=p["RegEOptinvalue"].fillna("").astype(str).str.upper().str.strip(),
                 fees=_num(p["CollectedFees365"]).fillna(0), lim=_num(p["ODLimit"]))
    p = p[~p["regE"].isin(("", "NAN", "NONE"))]
    vals = [v for v in REG_E_ORDER if (p["regE"] == v).any()] + sorted(set(p["regE"]) - set(REG_E_ORDER))

    def row(label, s):
        users = int((s["items"] > 0).sum())
        hu = s[s["items"] >= 24]
        fees = float(s["fees"].sum())
        return [label, f"{len(s):,}", pct(s["can"].mean() * 100), money(s["lim"].median()), money(fees), f"{users:,}",
                money(fees / users if users else 0, 2), f"{len(hu):,}", money(float(hu["fees"].sum()))]
    rows = [row(v, p[p["regE"] == v]) for v in vals] + [row("Total", p)]
    by_election = {"headers": ["Reg E", "Accounts", "% Can OD", "Median ILS Limit", "Collected Fees (365)", "Users",
                               "Fees / User", "Heavy Users (24+)", "Heavy-User Fees"], "rows": rows}
    allo = fr.za[fr.za["accttype"] == accttype]
    regE_all = allo["RegEOptinvalue"].fillna("").astype(str).str.upper().str.strip()
    yr = pd.to_datetime(allo["opendate"], errors="coerce").dt.year
    yrows = []
    for lo, hi, L in _year_bins(fr.asof.year):
        m = (yr <= hi) & ((yr >= lo) if lo is not None else True)
        if not m.any():
            continue
        y = regE_all[m]
        yrows.append([L, f"{int(m.sum()):,}", f"{int((y == 'Y').sum()):,}", pct((y == "Y").mean() * 100)])
    by_year = {"headers": ["Year Opened", "Accounts", "Reg E = Y", "% Opted In"], "rows": yrows}
    return {"by_election": by_election, "by_year": by_year, "population": int(len(p)),
            "year_population": int(yr.notna().sum()), "year_opted_in": int((regE_all[yr.notna()] == "Y").sum()),
            "year_no_date": int(yr.isna().sum())}


def reg_e_flow(fr, accttype, out_dir, size=(5.6, 3.5)):
    """The notebook's ribbon (cells 11-12): NSF/OD items and debit declines in 365 days by Reg E election, over every
    account of the type whatever its status (it groups by IsPersonal where the extract carries it)."""
    key = f"reg_e_flow_{accttype.lower()}"
    za = fr.za
    if "IsPersonal" in za.columns and accttype in ("Personal", "Business"):
        p = za[_yes(za["IsPersonal"]) == (accttype == "Personal")]
    else:
        p = za[za["accttype"] == accttype]
    if p.empty:
        return R.skipped(key, "Reg E flow", f"no {accttype.lower()} accounts")
    p = p.assign(regE=p["RegEOptinvalue"].fillna("").astype(str).str.upper().str.strip(), items=_num(p["items365"]).fillna(0),
                 dec=_num(p["declines_365"]).fillna(0))
    cols = [v for v in REG_E_ORDER if (p["regE"] == v).any()]
    items = [float(p.loc[p["regE"] == v, "items"].sum()) for v in cols]
    decl = [float(p.loc[p["regE"] == v, "dec"].sum()) for v in cols]
    if sum(items) + sum(decl) == 0:
        return R.skipped(key, "Reg E flow", "no items or declines")
    fig, ax = R.new_fig(*size)
    tot = [a + b for a, b in zip(items, decl)]
    scale = 1.0 / max(tot)
    bw = 0.32

    def band(i, which):            # (y0, y1) of the stratum, items on the bottom, declines above
        base = 0.0 if which == "items" else items[i] * scale
        val = (items[i] if which == "items" else decl[i]) * scale
        return base, base + val
    for which, col in (("items", R.TEAL), ("decl", R.NAVY)):
        for i in range(len(cols) - 1):
            a0, a1 = band(i, which)
            b0, b1 = band(i + 1, which)
            xs = np.linspace(i + bw, i + 1 - bw, 40)
            t = (1 - np.cos((xs - (i + bw)) / (1 - 2 * bw) * np.pi)) / 2
            ax.fill_between(xs, a0 + (b0 - a0) * t, a1 + (b1 - a1) * t, color=col, alpha=0.35, linewidth=0)
        for i in range(len(cols)):
            y0, y1 = band(i, which)
            ax.add_patch(plt.Rectangle((i - bw, y0), 2 * bw, y1 - y0, color=col))
            v = (items if which == "items" else decl)[i]
            if y1 - y0 > 0.07:
                ax.text(i, (y0 + y1) / 2, f"{v / 1000:,.1f}K" if v >= 1000 else f"{v:,.0f}", ha="center", va="center",
                        color="white", fontsize=11, fontweight="bold")
    ax.set_xticks(range(len(cols)))
    ax.set_xticklabels([f"Reg E: {c}" for c in cols], fontsize=10.5, color=R.TICK)
    ax.set_yticks([])
    ax.set_xlim(-0.6, len(cols) - 0.4)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(R.MUTED)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=R.NAVY, label="Debit declines, 365 days"), Patch(color=R.TEAL, label="NSF/OD items, 365 days")],
              loc="upper center", ncol=2, frameon=False, fontsize=9.5, labelcolor=R.TICK, bbox_to_anchor=(0.5, 1.12))
    fig.tight_layout()
    path = R.save(fig, out_dir, key)
    return ChartResult(key, "Items and declines by Reg E election", path,
                       numbers={"elections": cols, "accounts": int(len(p)), "items_365": dict(zip(cols, items)),
                                "declines_365": dict(zip(cols, decl))},
                       notes=[f"Every {accttype.lower()} account in the extract, whatever its status, as the analysis notebook's "
                              "ribbon chart counts them."])


# ═════════════════════════════ debit declines ═════════════════════════════
DECLINE_SEGMENTS = [("1 to 6", 1, 6), ("7 to 12", 7, 12), ("13 to 18", 13, 18), ("19 to 24", 19, 24),
                    ("25 to 30", 25, 30), ("31 to 36", 31, 36), ("37 to 42", 37, 42), ("43 to 48", 43, 48),
                    ("> 48", 49, None)]
SCORE_BANDS = [("Zero Score", None, 0), ("1-100", 1, 100), ("101-250", 101, 250), ("251-500", 251, 500),
               ("501-750", 501, 750), ("751-1000", 751, 1000), ("1001-1250", 1001, 1250),
               ("1251-1500", 1251, 1500), ("1501-1750", 1501, 1750), ("1751-2000", 1751, 2000),
               ("2001-2500", 2001, 2500), ("2501+", 2501, None)]
# The notebook's ILS_STRAT bands (cell 38) for the debit-decline tables (230_Rege_Lim): SCORE_BANDS (read by the
# Scoring Summary's limit profile too) stops at 2501+, while a business matrix runs to 3500 and past it.
DECLINE_LIMIT_BANDS = SCORE_BANDS[:-1] + [("2501-3000", 2501, 3000), ("3001-3500", 3001, 3500), ("3500+", 3501, None)]


def _limit_band(lim, bands):
    """Band labels for ILS limits (right-closed, as pd.cut puts them); a blank limit gets no band."""
    out = pd.Series(np.nan, index=lim.index, dtype=object)
    for name, lo, hi in bands:
        m = (lim <= 0) if lo is None else ((lim > lo - 1) & ((lim <= hi) if hi is not None else True))
        out[m & out.isna() & lim.notna()] = name
    return out


def debit_decline_tables(fr, accttype, ref=None):
    """(segmentation table, limit-band table) for one account type, or None.

    Segmentation (personal only, as the analysts' debit_decline_file.py builds it): accounts that can overdraft, updated
    in the 365 days to the data date, Reg E D or N, with a decline in 365 days, by declines in 365 days. Its averages
    are over the accounts with a 33-day deposit (a blank DepAmt33 / DepCount33 is left out, as that script reads them).
    Limit bands (the notebook's 230_Rege_Lim): open accounts that can overdraft (personal: opted in to Reg E), with a limit
    at or under the matrix maximum, by current ILS limit."""
    za = fr.za[fr.za["accttype"] == accttype]
    if za.empty:
        return None
    za = za.assign(can=_yes(za["CanOverdraft"]), regE=za["RegEOptinvalue"].fillna("").astype(str).str.upper().str.strip(),
                   dec=_num(za["declines_365"]).fillna(0), lim=_num(za["ODLimit"]))
    t1, seg = None, za.iloc[0:0]
    if accttype == "Personal":
        upd = pd.to_datetime(za["lastupdate"], errors="coerce") if "lastupdate" in za.columns else pd.Series(fr.asof, index=za.index)
        recent = upd.between(fr.asof - pd.Timedelta(days=364), fr.asof)
        seg = za[za["can"] & recent & za["regE"].isin(("D", "N")) & (za["dec"] > 0)]

        def srow(name, s):
            return [name, f"{len(s):,}", f"{_num(s['items365']).sum():,.0f}", f"{_num(s['PD_365']).sum():,.0f}",
                    money(_num(s["CollectedFees365"]).sum()), money(_num(s["Refund_Amt_365"]).sum()),
                    f"{_num(s['DepCount33']).mean():.1f}", money(_cents(_num(s["DepAmt33"]).mean()), 2)]
        rows = []
        for name, lo, hi in DECLINE_SEGMENTS:
            s = seg[(seg["dec"] >= lo) & ((seg["dec"] <= hi) if hi is not None else True)]
            if not s.empty:
                rows.append(srow(name, s))
        if rows:
            rows.append(srow("Total", seg))
        t1 = {"headers": ["Annual Decline Segment", "Accounts", "Items Presented (365)", "Paid Items (365)",
                          "Collected Fees (365)", "Refunded Fees (365)", "Avg 33-Day Deposit Count",
                          "Avg 33-Day Deposits"], "rows": rows}
    # Limit bands: declines of the 90 days to the data as-of date counted as distinct amounts per account per day (the
    # notebook's cells 20-21), joined by account id.
    t2, dd_end, stale, cap = None, None, False, None
    if fr.dd is not None and len(fr.dd):
        dd = fr.dd
        lo90 = fr.asof - pd.Timedelta(days=90)
        # An extract that stops before the window (a decline file a year older than the rest of the pull) has no
        # declines to count, and a column of zeros would read as none happening: those cells are n/a.
        dd_end = dd["decline_date"].max()
        stale = bool(pd.isna(dd_end) or dd_end < lo90)
        d = dd[(dd["decline_date"] >= lo90) & dd["acctid"].notna()].assign(amt=lambda x: _num(x["transaction_amount"]))
        c1 = d.groupby(["acctid", "decline_date"]).agg(u=("amt", "nunique"), m=("amt", "median")).reset_index()
        c2 = c1.groupby("acctid").agg(decl90=("u", "sum"), med=("m", "median"))
        cap = (getattr(fr, "max_limit", None) or {}).get(accttype)
        is_open = za["acctstatus"].astype(str).str.upper() == "O"
        m = is_open & za["can"] & za["lim"].notna() & ((za["regE"] == "Y") if accttype == "Personal" else True)
        if cap:
            m &= za["lim"] <= float(cap)
        pop = za[m].join(c2, on="acctid")
        pop = pop.assign(band=_limit_band(pop["lim"], DECLINE_LIMIT_BANDS))
        rows2 = []
        for name, _, _ in DECLINE_LIMIT_BANDS:
            s = pop[pop["band"] == name]
            if s.empty:
                continue
            med = s["med"].median()
            scored = int((_num(s["AvgODLimit"]) >= 1).sum()) if "AvgODLimit" in s.columns else None
            rows2.append([name, f"{len(s):,}", f"{int((_num(s['items365']) >= 1).sum()):,}",
                          "n/a" if scored is None else f"{scored:,}",
                          "n/a" if stale else f"{int(s['decl90'].fillna(0).sum()):,}",
                          money(_cents(med), 2) if pd.notna(med) and not stale else "n/a",
                          f"{_num(s['items365']).sum():,.0f}", money(_cents(_num(s["DepAmt33"]).fillna(0).median()), 2)])
        t2 = {"headers": ["ILS Limit Band", "Accounts",            # the subtitle says who they are
                          "NSF/OD Users", "Scored", "Declines, Last 90 Days", "Median Declined Amount", "NSF/OD Items (365)",
                          "Median 33-Day Deposits"], "rows": rows2}
    return {"segmentation": t1, "score_bands": t2, "population": int(len(seg)), "limit_cap": cap,
            "declines_end": dd_end, "declines_stale": stale}
