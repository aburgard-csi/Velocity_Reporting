"""
ILS Scoring Summary — predictor validation slides.

PROVENANCE: the analysis team's `scoring_summary.py`, whose `compute_predictor` was a placeholder
("the computation is supplied separately and pasted in"). It is implemented here, from the
documented definitions where they hold and from the hand-built deck where they do not:

    WHAT EACH SLIDE SHOWS
        A band table:   band | # Notices | Collected Fees | Losses | % Fatal Notices | Loss Rate
        A bubble chart: % fatal notices per band, bubble area = # notices, dashed line at the
                        portfolio average.

    % FATAL NOTICES (the default basis, "notebook", since 2026-11-30; Aaron: "switch it to % Fatal
    Notices"): a charged-off account's ONE notice nearest its last positive date (the R scripts'
    FATAL2, the not-repaid slides' flag), over all notices in the band. Until then this basis
    counted every notice on or after that date (the notebook's CURE flag, Tim Barrett's client 1245
    tables), four to ten times the fatal rate. Fatal notice rates run 2% or less at the highest
    limits and higher at the lower ones. The "deck" and "readme" bases below keep their
    repayment-day default and its "Default Rate" label.

    DEFINITIONS (what this implementation does, and where it departs from the README)
        Notice      One account on one notice date. The ZTrend extract has one row per ITEM, and
                    the deck's "# Notices" counts account-days: Client 1544's window holds 317,064
                    item rows and 216,062 account-days, and the deck's bands sum to 216,034.
        Window      365 days ending 60 days before the data as-of date (Client 1544: 2025-07-12 to
                    2026-07-12 for a 2026-09-10 as-of), so every notice has had time to be repaid.
        Default     A notice whose account next returned to a positive balance MORE THAN
                    `default_days` after the notice. A notice that never returned positive is
                    excluded from the count, not counted as a default.
                    README says 30 days with never-repaid counted as a default. That gives 40% in
                    Client 1544's first Days On Book band; the hand-built deck prints 10.1%. A scan
                    of the threshold against the deck's tables lands on 39-40 days with
                    never-repaid excluded (every Days On Book band within 0.3 points), so 40 is
                    the default here and `default_basis="readme"` restores the README rule.
        Losses      The account's charge-off dollars (`Chargeoff_Amt_365`), counted once, in the
                    band of the account's FIRST defaulting notice in the window.
        Loss Rate   Losses / Collected Fees (as the README says; verified against the deck).
        Default     Defaulted notices / notices in the band.
          Rate

    PARITY (1544, Days On Book, Personal): # Notices and Collected Fees match the deck
    in 11 of 13 bands to the dollar; default rates are within 0.3 points; Losses match to within
    5% in bands 3-5 and are off in the first band (the deck's loss figures come from a charge-off
    table the extract does not carry). Each figure's comparison is written to its sidecar.

The band edges and labels for the six predictors are in `PREDICTORS` as transcribed by the analysis
team, in the notebook's order (Days On Book, 33 Day Deposits, 33 Day Deposit Count, ILS Limit, Days OD,
Windfall Ratio); the deposit-count bands are the notebook's `dept33_cut` (2026-12-01). `DECK_BANDS`
overrides the three whose bands in the hand-built deck differ (Days OD, Windfall Ratio, ILS Limit), and
`predictors(basis)` picks the set. The Windfall Ratio slide is the notebook's "Analysis 2" ratio at each
notice (`notice_windfall`), read from the ZTrend's 33-, 66-, 99- and 124-day deposit totals.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional

import numpy as np
import pandas as pd

from . import theme as T
from .ils_data import count, money, pct

DEFAULT_DAYS_NOTE = "40 days, never-repaid excluded (README: 30 days, never-repaid included)"
FATAL_LABEL = "% Fatal Notices"        # the notebook basis's rate (Aaron, 2026-11-30)
FATAL_RULE = ("% Fatal Notices: a charged-off account's one notice nearest its last positive date (the R scripts' "
              "FATAL2), over all notices; losses = its charge-off amount, once, on that notice")


# ── predictor registry ──────────────────────────────────────────────────────
@dataclass(frozen=True)
class Predictor:
    key: str
    title: str                 # slide title suffix
    xlabel: str                # bubble-chart x-axis caption
    source: str                # where the value comes from
    bands: tuple               # ordered band labels
    edges: Optional[tuple] = None   # numeric upper bounds (inclusive) matching `bands`
    note: str = ""
    losses: bool = True        # the Days OD table carries no Losses / Loss Rate columns
    keep_empty: bool = False   # the chart keeps every band up to the matrix maximum, empty ones too (ILS Limit)


PREDICTORS = (
    Predictor(
        "days_on_book", "Days On Book", "ILS Predictor: Days Open @ Time of OD",
        "zaccounts.opendate vs. ztrend.noticedate",
        ("1-30 Days", "31-180 Days", "181 Days - 1 Yr", "1-2 Yrs", "2-3 Yrs", "3-4 Yrs",
         "4-5 Yrs", "5-6 Yrs", "6-7 Yrs", "7-8 Yrs", "8-9 Yrs", "9-10 Yrs", "10+ Yrs"),
        (30, 180, 365, 730, 1095, 1460, 1825, 2190, 2555, 2920, 3285, 3650, np.inf),
        "Account age in days at the time of each notice.",
    ),
    Predictor(
        "dep33_amt", "33 Day Deposits", "ILS Predictor: 33 Day Deposit Total",
        "ztrend.deptotal33",
        ("<= $100", "$101-$250", "$251-$500", "$501-$750", "$751-$1000", "$1001-$1500",
         "$1501-$2000", "$2001-$3000", "$3001-$4000", "$4001-$5000", "$5001-$6000",
         "$6001-$8000", "$8001-$10000", "$10001-$12000", "$12001-$14000",
         "$14000-$15000", "$15001+"),
        (100, 250, 500, 750, 1000, 1500, 2000, 3000, 4000, 5000, 6000, 8000,
         10000, 12000, 14000, 15000, np.inf),
        "Rolling 33-day deposit total as of each notice.",
    ),
    Predictor(
        "dep33_count", "33 Day Deposit Count", "ILS Predictor: 33 Day Deposit Count",
        "ztrend.depcount33",
        # the analysis notebook's dept33_cut (cell 111): five-deposit steps after 1 deposit, everything past 40 in one band
        ("0", "1", "2-5", "6-10", "11-15", "16-20", "21-25", "26-30", "31-35", "36-40", "41+"),
        (0, 1, 5, 10, 15, 20, 25, 30, 35, 40, np.inf),
        "Number of deposits in the rolling 33-day window at each notice.",
    ),
    # ILS Limit, Days OD, Windfall Ratio: the notebook's order (cell 116) and the hand-built deck's (slides 49-54)
    Predictor(
        "ils_limit", "ILS Limit", "ILS Predictor: ILS Limit @ Time of OD",
        "ztrend.limit (falls back to zaccounts.ODLimit)",
        ("NO SCORE", "1 to 50", "51-100", "101-150", "151-250", "251-350", "351-500",
         "501-750", "751-1000", "1001-1250", "1251-1500", "1500-1750", "1751-2000",
         "2000+"),
        (0, 50, 100, 150, 250, 350, 500, 750, 1000, 1250, 1500, 1750, 2000, np.inf),
        "The ILS-assigned limit in force when the notice fired.",
    ),
    Predictor(
        "days_od", "Days OD", "ILS Predictor: Days Overdrawn",
        "ztrend.noticedate vs. Next_Positive_Date",
        ("0", "1", "2", "3", "4-5", "6-7", "8-10", "11-15", "16-20", "21-30",
         "31-45", "46-60", "60+", "Never repaid"),
        (0, 1, 2, 3, 5, 7, 10, 15, 20, 30, 45, 60, np.inf, None),
        "Days from the notice until the account next returned positive.",
    ),
    Predictor(
        "windfall", "Windfall Ratio", "ILS Predictor: Windfall Ratio",
        "zaccounts.WindfallRatio",
        ("No ratio", "< 0.25", "0.25-0.50", "0.50-0.75", "0.75-1.00", "1.00-1.25",
         "1.25-1.50", "1.50-2.00", "2.00-3.00", "3.00+"),
        (None, 0.25, 0.50, 0.75, 1.00, 1.25, 1.50, 2.00, 3.00, np.inf),
        "Ratio of the largest deposit to typical deposit volume.",
    ),
)

PREDICTORS_BY_KEY = {p.key: p for p in PREDICTORS}

# The three predictors whose bands on the hand-built (Client 1544, Sept. 2026) slides differ from the
# registry above. Days OD there is days since the account last had a positive balance (the deck's
# counts match noticedate - Last_Positive_Date, 157,932 notices, exactly), not days to repayment.
DECK_BANDS = {
    "days_od": dict(
        bands=("<= 0", "<= 1 Day", "2-7 Days", "8-10 Days", "11-15 Days", "16-22 Days", "23-30 Days", "30+ Days"),
        edges=(0, 1, 7, 10, 15, 22, 30, np.inf), losses=False,
        source="ztrend.noticedate minus ztrend.Last_Positive_Date",
        xlabel="ILS Predictor: Days Overdrawn @ Time of OD",
        note="Days since the account last had a positive balance, at each notice."),
    # The notebook's "Analysis 2" windfall (cell 111), at each notice: 33-day deposits over the average of the 66-, 99-
    # and 124-day deposit totals, blanks read as $0. A ratio with no deposit history (0/0, or deposits over a zero
    # average) reads -1 there and falls outside every band, so those notices are not in the table.
    "windfall": dict(
        bands=("0-0.1", "0.1-0.33", "0.33-0.66", "0.66-1.3", "1.3-2.5", "2.5-5", "5+"),
        edges=(0.1, 0.33, 0.66, 1.3, 2.5, 5, np.inf),
        source="ztrend.deptotal33 / ((deptotal66 + deptotal99 + deptotal124) / 3)",
        note="33-day deposits over the average of the 66-, 99- and 124-day deposit totals, at each notice."),
    "ils_limit": dict(
        keep_empty=True,
        bands=("NO SCORE", "1 to 50", "51-100", "101-150", "151-250", "251-350", "351-500", "501-750", "751-1000",
               "1001-1250", "1251-1500", "1500-1750", "1751-2000", "2001-2500", "2501+"),
        edges=(0, 50, 100, 150, 250, 350, 500, 750, 1000, 1250, 1500, 1750, 2000, 2500, np.inf)),
}


# Predictors kept in the registry but not drawn. Windfall Ratio was held out from 2026-11-04 (trends are shown On / Off
# only); since 2026-12-01 it is drawn again as a predictor slide, the hand-built deck's slides 54 and 63 (the notebook's
# "Analysis 2" ratio, not the matrix trend), so nothing is held out.
NOT_IN_DECK = frozenset()


def predictors(basis="deck"):
    """The predictors the deck shows, with the deck's bands (basis 'deck') or the analysis team's registry ('readme')."""
    if basis != "deck":
        return tuple(p for p in PREDICTORS if p.key not in NOT_IN_DECK)
    out = []
    for p in PREDICTORS:
        if p.key in NOT_IN_DECK:
            continue
        o = DECK_BANDS.get(p.key)
        out.append(Predictor(p.key, p.title, o.get("xlabel", p.xlabel), o.get("source", p.source),
                             tuple(o["bands"]), tuple(o["edges"]), o.get("note", p.note),
                             o.get("losses", True), o.get("keep_empty", False)) if o else p)
    return tuple(out)


# ── the result contract ─────────────────────────────────────────────────────
@dataclass
class PredictorResult:
    """What `compute_predictor` returns. All lists are parallel to `bands`; `avg_default_rate` is
    the portfolio-wide rate drawn as the dashed reference line."""
    predictor: Predictor
    bands: list
    notices: list                       # int, # of account-day notices in the band
    collected_fees: list                # float $
    losses: list                        # float $
    default_rate: list                  # float, percent (18.5 means 18.5%)
    loss_rate: list                     # float, percent
    avg_default_rate: Optional[float] = None
    window_label: str = ""
    rate_label: str = "Default Rate"    # "% Fatal Notices" on the notebook basis (the R scripts' FATAL2)
    notes: list = field(default_factory=list)
    # the chart's x axis when it keeps empty bands (Predictor.keep_empty): [(band, notices, rate or None)]; else empty
    axis: list = field(default_factory=list)

    def validate(self):
        n = len(self.bands)
        for name in ("notices", "collected_fees", "losses", "default_rate", "loss_rate"):
            if len(getattr(self, name)) != n:
                raise ValueError(
                    f"PredictorResult.{name} has {len(getattr(self, name))} values "
                    f"but there are {n} bands")
        return self


def _band_values(p, n):
    """The predictor's value per notice (a Series aligned to `n`) and a mask of notices it applies to."""
    if p.key == "days_on_book":
        v = n["age_days"]
        return v, (v >= 1)
    if p.key == "dep33_amt":
        return n["deptotal33"].fillna(0.0), pd.Series(True, index=n.index)
    if p.key == "dep33_count":
        return n["depcount33"].fillna(0.0), pd.Series(True, index=n.index)
    if p.key == "days_od":
        if "Last_Positive" in p.source:
            v = n["days_od"]
            return v, v.notna()
        v = n["days_to_positive"]
        return v, pd.Series(True, index=n.index)
    if p.key == "windfall":
        if "deptotal124" in p.source:
            v = notice_windfall(n)
            return v, v >= 0                            # -1 (no deposit history) falls outside the notebook's bands
        v = n["windfall"]
        return v, v.notna()
    if p.key == "ils_limit":
        v = n["limit"].fillna(0.0)
        return v, pd.Series(True, index=n.index)
    raise KeyError(p.key)


DEP_COLUMNS = ("deptotal33", "deptotal66", "deptotal99", "deptotal124")


def notice_windfall(n):
    """The analysis notebook's windfall ratio per notice (cell 111): DEPT33 / ((DEPT66 + DEPT99 + DEPT124) / 3), each
    blank read as 0, and -1 where the ratio is undefined or infinite (no deposit history)."""
    d = {c: pd.to_numeric(n[c], errors="coerce").fillna(0.0).astype(float) for c in DEP_COLUMNS}
    with np.errstate(divide="ignore", invalid="ignore"):
        v = d["deptotal33"] / ((d["deptotal66"] + d["deptotal99"] + d["deptotal124"]) / 3)
    return v.where(np.isfinite(v), -1.0)


def deposit_history(fr, cfg=None):
    """The four deposit totals per notice (the largest per account and notice date, as the notebook aggregates them),
    indexed by acctid and noticedate, or None when the ZTrend extract does not carry them. Taken from the loaded ZTrend
    when it holds all four; otherwise those columns alone are read from the ZTrend file (the loader reads deptotal33
    and deptotal66 only). Kept on the frame, so the file is read once per build."""
    cached = getattr(fr, "_deposit_history", False)
    if cached is not False:
        return cached
    out = None
    try:
        zt = fr.zt
        d = None
        if zt is not None and all(c in zt.columns for c in DEP_COLUMNS):
            d = zt[["acctid", "noticedate", *DEP_COLUMNS]].copy()
        else:
            path = getattr(cfg, "ztrend_path", None)
            if path and os.path.isfile(str(path)):
                from . import ils_data
                cols = {"acctid": ["acctid"], "noticedate": ["noticedate"], **{c: [c] for c in DEP_COLUMNS}}
                d = ils_data._read_selective(path, cols)
                if all(c in d.columns for c in ("acctid", "noticedate", *DEP_COLUMNS)):
                    d["acctid"] = d["acctid"].astype(str).str.strip()
                    d["noticedate"] = pd.to_datetime(d["noticedate"], errors="coerce")
                else:
                    d = None
        if d is not None:
            for c in DEP_COLUMNS:
                d[c] = pd.to_numeric(d[c], errors="coerce")
            out = d.groupby(["acctid", "noticedate"], sort=False)[list(DEP_COLUMNS)].max()
    except Exception:                                   # a missing or unreadable column must not take the section down
        out = None
    try:
        fr._deposit_history = out
    except AttributeError:
        pass
    return out


def scoring_notices(fr, cfg, accttype):
    """(notices, window start, window end) for one account type: the population every Scoring Summary figure reads,
    the predictor tables and the notices-by-matrix-position heat map alike. On the notebook basis it is the notebook's
    `risk_set` (cells 36 and 111): notices from 425 to 60 days before the newest notice, with a limit, at or under the
    matrix maximum. Otherwise 365 days ending 60 days before the as-of date. None when there is no ZTrend."""
    n = fr.notices
    if n is None:
        return None
    basis = getattr(cfg, "default_basis", "notebook")
    if basis == "notebook" and "nb_default" in n.columns:
        top = n["noticedate"].max()
        lo, hi = top - pd.Timedelta(days=425), top - pd.Timedelta(days=60)
        w = n[(n["accttype"] == accttype) & (n["noticedate"] >= lo) & (n["noticedate"] <= hi) & n["limit"].notna()]
        cap = (getattr(fr, "max_limit", None) or {}).get(accttype)
        if cap:                                         # the notebook's risk_set: LIMIT <= the matrix maximum
            w = w[w["limit"] <= cap]
    else:
        lo, hi = fr.scoring_window()
        w = n[(n["accttype"] == accttype) & (n["noticedate"] >= lo) & (n["noticedate"] <= hi)]
    return w, lo, hi


def _default_flag(w, basis, cfg, fr):
    """Which notices count against the rate: the fatal notice on the notebook basis (the R scripts' FATAL2), else
    repayment more than the basis's days after the notice (never-repaid counted only by the README rule)."""
    if basis == "notebook" and "nb_fatal" in w.columns:
        return w["nb_fatal"].astype(bool)
    if basis == "readme":
        days = getattr(cfg, "default_repayment_days", 30)
        return w["days_to_positive"].isna() | (w["days_to_positive"] > days)
    return w["days_to_positive"] > fr.default_days


def compute_predictor(predictor, fr, cfg, accttype):
    """One predictor's banded table for one account type, or None when the extract cannot support it.
    `fr` is the shared `r_common.Frame` (the loaded extracts plus the notice-level columns)."""
    got = scoring_notices(fr, cfg, accttype)
    if got is None:
        return None
    w, lo, hi = got
    basis = getattr(cfg, "default_basis", "notebook")
    if w.empty:
        return None
    if predictor.key == "windfall" and "deptotal124" in predictor.source:
        hist = deposit_history(fr, cfg)
        if hist is None:
            return None
        w = w.drop(columns=[c for c in DEP_COLUMNS if c in w.columns]).join(hist, on=["acctid", "noticedate"])
    # The dashed line is every notice in the window, as the notebook draws it (one rate over the whole risk set, cell
    # 113), not only the notices this predictor can band: Windfall Ratio leaves out notices with no deposit history,
    # and its line read lower than every other slide's for that reason alone.
    avg_all = float(_default_flag(w, basis, cfg, fr).mean() * 100)
    val, ok = _band_values(predictor, w)
    keep = ok.to_numpy()
    w, val = w[keep], val[keep]
    if w.empty:
        return None
    edges = [e for e in predictor.edges if e is not None]
    labels = [b for b, e in zip(predictor.bands, predictor.edges) if e is not None]
    idx = np.searchsorted(np.array(edges, dtype=float), val.to_numpy(dtype=float), side="left")
    idx = np.clip(idx, 0, len(labels) - 1)
    w = w.assign(band=idx)
    days = None
    fatal = basis == "notebook" and "nb_fatal" in w.columns
    if fatal:
        # % Fatal Notices (Aaron, 2026-11-30: "switch it to % Fatal Notices"): ONE notice per charged-off account, the
        # one nearest its last positive date (the R scripts' FATAL2, the same flag as the not-repaid slides). It used to
        # count every notice on or after that date (nb_default, the notebook's CURE flag), which ran four to ten times
        # the fatal rate in every band: 1174's 2,000+ personal band read 4.98% against 0.44% fatal, where fatal notice
        # rates are expected at 2% or less at the highest limits and higher at the lower ones.
        w["dflt"] = _default_flag(w, basis, cfg, fr)
        loss_by = w.groupby("band")["nb_loss"].sum()      # fatal notices, plus the earliest notice of an account with no last positive date
    else:
        days = getattr(cfg, "default_repayment_days", 30) if basis == "readme" else fr.default_days
        w["dflt"] = _default_flag(w, basis, cfg, fr)
        # losses: charge-off dollars once per account, in the band of its first defaulting notice
        first = w[w["dflt"] & w["co"]].sort_values("noticedate").drop_duplicates("acctid", keep="first")
        loss_by = first.groupby("band")["co_amt"].sum()
    g = w.groupby("band").agg(n=("acctid", "size"), fees=("CollectedFees", "sum"), d=("dflt", "sum"))
    rows = [i for i in range(len(labels)) if i in g.index]
    if not rows:
        return None
    res = PredictorResult(
        predictor=predictor, bands=[labels[i] for i in rows],
        notices=[int(g.loc[i, "n"]) for i in rows], collected_fees=[float(g.loc[i, "fees"]) for i in rows],
        losses=[float(loss_by.get(i, 0.0)) for i in rows],
        default_rate=[float(g.loc[i, "d"] / g.loc[i, "n"] * 100) for i in rows],
        loss_rate=[float(loss_by.get(i, 0.0) / g.loc[i, "fees"] * 100) if g.loc[i, "fees"] else 0.0 for i in rows],
        avg_default_rate=avg_all,
        window_label=f"{str(lo)[:10]} to {str(hi)[:10]}",
        rate_label=FATAL_LABEL if fatal else "Default Rate")
    if predictor.keep_empty:
        # The notebook's bubble chart keeps every band of the cut on its axis, empty ones too (William's ILS Limit chart
        # runs to the band holding the matrix maximum), while its table lists only bands with notices. With a matrix maximum the axis
        # runs to the band holding it; without one, to the last band with notices.
        cap = (getattr(fr, "max_limit", None) or {}).get(accttype) if basis == "notebook" else None
        last = max(rows)
        if cap:
            last = max(last, max(i for i in range(len(labels)) if i == 0 or edges[i - 1] < cap))
        res.axis = [(labels[i], int(g.loc[i, "n"]) if i in g.index else 0,
                     float(g.loc[i, "d"] / g.loc[i, "n"] * 100) if i in g.index else None) for i in range(last + 1)]
    if days is None:
        res.notes.append(f"{predictor.title} ({accttype}): window {res.window_label}; {FATAL_LABEL} = fatal notices over all "
                         "notices in the band, a fatal notice being a charged-off account's one notice nearest its last "
                         "positive date (the R scripts' FATAL2, as on the not-repaid slides); losses = the account's "
                         "charge-off amount, once, on that notice.")
    else:
        res.notes.append(f"{predictor.title} ({accttype}): window {res.window_label}; default = repayment more than "
                         f"{days} days after the notice" + ("" if basis == "readme" else ", never-repaid notices excluded") + ".")
    return res.validate()


# ── slide rendering ─────────────────────────────────────────────────────────
# Real inches (the new slides are drawn on the 13.33 x 7.5 canvas, STYLE.md section 4).
BODY_TOP, BODY_BOTTOM = 1.70, 6.72
CHART_L, CHART_W = 0.50, 6.45
TABLE_L, TABLE_W = 7.15, 5.68


def _placeholder_box(slide, x, y, w, h, caption, detail):
    """A dashed drop zone marking where a figure the extract cannot support belongs."""
    from pptx.enum.dml import MSO_LINE_DASH_STYLE
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Inches
    import shapes
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    box.fill.solid()
    box.fill.fore_color.rgb = T.CARD_BG
    box.line.color.rgb = T.GRAY
    box.line.width = T.Pt(1.25)
    box.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    box.shadow.inherit = False
    shapes.textbox(slide, x + 0.2, y + h / 2 - 0.65, w - 0.4, 0.5, caption, 18, T.NAVY, True,
                   T.PP_ALIGN.CENTER, T.HEAD)
    shapes.textbox(slide, x + 0.4, y + h / 2 - 0.05, w - 0.8, 1.2, detail, 16, T.SUBTLE, False,
                   T.PP_ALIGN.CENTER, T.BODY, T.MSO_ANCHOR.TOP)
    return box


def placeholder_slide(dk, title, subtitle, caption, detail, *, section, source=None):
    """A labelled placeholder slide for a figure whose data is not in the client's extracts."""
    s = dk.content(title, subtitle, section=section, source=source)
    _placeholder_box(s, 0.5, BODY_TOP, 12.33, BODY_BOTTOM - BODY_TOP - 0.1, caption, detail)
    return s


def _render_table(dk, slide, result, losses_withheld=False):
    import shapes
    p = result.predictor
    heads = [""] + ["# Notices", "Collected Fees"] + (["Losses"] if p.losses else []) + \
        [result.rate_label] + (["Loss Rate"] if p.losses else [])
    rows = []
    for i, band in enumerate(result.bands):
        r = [band, count(result.notices[i]), money(result.collected_fees[i])]
        if p.losses:
            r.append("n/a" if losses_withheld else money(result.losses[i]))
        r.append(pct(result.default_rate[i], 2))
        if p.losses:
            r.append("n/a" if losses_withheld else pct(result.loss_rate[i], 2))
        rows.append(r)
    n_rows = len(rows) + 1
    avail = BODY_BOTTOM - BODY_TOP
    # the header wraps onto two lines ("Collected / Fees") in the narrow columns, so it is given 1.75 rows of room:
    # budgeting it as one row let a 17-band table grow past the body into the slide number (1781, 2026-11-17)
    row_h = min(0.32, avail / (n_rows + 0.75))
    fs = 11 if row_h >= 0.27 else 10
    data = [heads] + rows
    colw = [2.0] + [1.3, 1.6] + ([1.5] if p.losses else []) + [1.3] + ([1.2] if p.losses else [])
    gf = shapes.add_table(slide, TABLE_L, BODY_TOP, TABLE_W, row_h * (n_rows + 0.75), data, colw, fs=fs)
    tbl = gf.table
    tbl.rows[0].height = T.Inches(row_h * 1.75)
    for i in range(1, n_rows):
        tbl.rows[i].height = T.Inches(row_h)
    for i in range(1, n_rows):
        c = tbl.cell(i, 0)
        c.fill.solid()
        c.fill.fore_color.rgb = T.BAND
    return tbl


def charged_off_notice_coverage(fr, accttype):
    """{accounts, with_notices, share} for the account type's charged-off accounts: how many have any ZTrend notice.
    None when the extract has no charge-off flag or no notices."""
    try:
        from .ils_data import _truthy
        za = fr.za if hasattr(fr, "za") else fr.loaded.zaccounts
        za = za[za["accttype"].astype(str) == accttype]
        if "Chargeoff_Account" not in za.columns or not fr.has_trend:
            return None
        ids = set(za.loc[_truthy(za["Chargeoff_Account"]), "acctid"].astype(str))
        if not ids:
            return {"accounts": 0, "with_notices": 0, "share": 1.0}
        seen = ids & set(fr.zt["acctid"].astype(str))
        return {"accounts": len(ids), "with_notices": len(seen), "share": len(seen) / len(ids)}
    except Exception:                       # a check never takes the section down
        return None


def add_scoring_section(dk, cfg, loaded, accttype, *, section, divider=False, progress=None, frame=None):
    """Scoring Summary slides for one account type. Returns notes."""
    from . import charts as C
    say = progress or (lambda m: None)
    notes = []
    rendered = 0
    fr = frame
    if fr is None or not fr.has_trend:
        return [f"ILS Scoring Summary ({accttype}) was skipped — no ZTrend file, so notices cannot be banded."]
    bad_co = getattr(fr, "co_problem", None)
    if bad_co:
        # the default rate follows the flag as the notebook's does (shown); the loss dollars are not usable (withheld)
        notes.append(f"ILS Scoring Summary ({accttype}): losses and loss rates withheld. " + bad_co)
    if getattr(cfg, "default_basis", "notebook") == "notebook" and not (getattr(fr, "max_limit", None) or {}).get(accttype):
        # the notebook caps its risk set at the matrix maximum; a matrix whose tiers are not named Personal / Business
        # (or no matrix) leaves the cap off, and that must be visible, not silent
        notes.append(f"ILS Scoring Summary ({accttype}): no matrix maximum limit was found for {accttype} accounts, so notices "
                     "above it could not be left out as the analysis notebook does.")
    basis = getattr(cfg, "default_basis", "notebook")
    cov = charged_off_notice_coverage(fr, accttype) if basis == "notebook" else None
    if cov and cov["accounts"] >= 10 and cov["share"] < 0.25:
        # The notebook rule finds a default only on a charged-off account's own notices. When most charged-off accounts
        # carry no notice history in the extract, every band reads near zero for want of data, not for want of losses;
        # the analysis team's deck showed the same zeros on such a pull, unexplained.
        notes.append(f"ILS Scoring Summary ({accttype}): only {cov['with_notices']:,} of {cov['accounts']:,} charged-off "
                     f"{accttype.lower()} accounts have any notice in the ZTrend extract, so fatal notice and loss rates read near "
                     "zero because the charged-off accounts' notice history is not in the extract; ask for a ZTrend pull "
                     "that keeps closed and charged-off accounts.")
    rule = {"deck": DEFAULT_DAYS_NOTE, "readme": "README rule (30 days, never-repaid counted)",
            "notebook": FATAL_RULE}[basis]
    for p in predictors(getattr(cfg, "predictor_bands", "deck")):
        result = None
        try:
            result = compute_predictor(p, fr, cfg, accttype)
        except Exception as exc:                        # one predictor failing must not kill the run
            notes.append(f"Scoring Summary '{p.title}' ({accttype}) failed to compute: {type(exc).__name__}: {exc}")
        if result is None and p.key == "windfall" and "deptotal124" in p.source and deposit_history(fr, cfg) is None:
            notes.append(f"Scoring Summary '{p.title}' ({accttype}) was skipped: the ZTrend extract does not carry the "
                         "deptotal33, deptotal66, deptotal99 and deptotal124 columns the ratio is calculated from.")
            continue
        if result is None:
            notes.append(f"Scoring Summary '{p.title}' ({accttype}) was skipped: no notices in the window carry a value for it.")
            continue
        say(f"  {accttype}: scoring summary — {p.title}…")
        subtitle = f"{accttype} accounts  ·  {p.note}"
        src = (f"{os.path.basename(str(cfg.ztrend_path))} (notices {result.window_label}) joined to "
               f"{os.path.basename(str(cfg.zaccounts_path))}; {p.source}. {'' if basis == 'notebook' else 'Default: '}{rule}.")
        if bad_co:
            src += " " + bad_co
        cap = (getattr(fr, "max_limit", None) or {}).get(accttype)
        if cap and getattr(cfg, "default_basis", "notebook") == "notebook":
            src += f" Notices with a limit above the matrix maximum (${cap:,.0f}) are left out, as the notebook does."
        if result.axis:
            ax_b = [a for a, _, _ in result.axis]
            ax_n = [n_ for _, n_, _ in result.axis]
            ax_r = [np.nan if r_ is None else r_ for _, _, r_ in result.axis]
            empty = [a for a, n_, _ in result.axis if not n_]
            if empty:
                src += (f" The chart keeps the bands with no notices ({', '.join(empty)}) on its axis, as the analysis "
                        "notebook draws them; the table lists only the bands with notices.")
        else:
            ax_b, ax_n, ax_r = result.bands, result.notices, result.default_rate
        slide = dk.content(f"Scoring Summary: {p.title}", subtitle, section=section, source=src)
        _render_table(dk, slide, result, losses_withheld=bool(bad_co))
        chart_h = BODY_BOTTOM - BODY_TOP - (0.45 if bad_co else 0.0)    # the flag line sits under the chart
        if bad_co:
            import shapes
            shapes.textbox(slide, CHART_L, BODY_BOTTOM - 0.40, CHART_W, 0.38,
                           fr.co_slide_line("fatal notice rates" if basis == "notebook" else "default rates"),
                           12, T.SUBTLE, False, T.PP_ALIGN.LEFT, T.BODY, T.MSO_ANCHOR.TOP)
        png = os.path.join(dk.chart_dir, f"scoring_{p.key}_{accttype.lower()}.png")
        chart_label = result.rate_label if result.rate_label.startswith("%") else f"% {result.rate_label}"
        C.predictor_bubble(ax_b, ax_r, ax_n, png,
                           title=f"{chart_label} by {p.title}  ·  {result.window_label}", xlabel=p.xlabel,
                           ylabel=chart_label, avg_line=result.avg_default_rate, figsize=(CHART_W, chart_h - 0.05))
        T.image_real(slide, png, CHART_L, BODY_TOP, CHART_W, chart_h)
        dk.sidecars.append({"key": f"scoring_{p.key}_{accttype.lower()}",
                            "title": f"Scoring Summary: {p.title} ({accttype})", "png": os.path.basename(png),
                            "numbers": {"window": result.window_label, "bands": result.bands,
                                        "notices": result.notices, "collected_fees": result.collected_fees,
                                        "losses": result.losses, "rate_label": result.rate_label,
                                        "rate_pct": result.default_rate, "loss_rate_pct": result.loss_rate,
                                        "avg_rate_pct": result.avg_default_rate,
                                        "chart_axis": ax_b},
                            "notes": result.notes})
        rendered += 1
    if rendered:
        notes.append(f"Scoring Summary ({accttype}): {rendered} predictor slides. {'' if basis == 'notebook' else 'Default: '}{rule}.")
    return notes
