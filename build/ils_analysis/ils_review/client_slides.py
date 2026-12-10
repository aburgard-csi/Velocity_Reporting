"""
The "Client Analysis" slides: what the analysis team pastes into each client's deck every cycle from
R, Power BI and Excel, built here from the raw extracts.

NEW in the RPE port. Each `add_*` function builds the slides for one section of `config.SECTIONS`
and returns a list of notes (what was skipped and why) for the Data Notes slide. The figures come from
`r_fees`, `r_accounts` and `r_scoring`; this module only lays them out, on the RPE canvas in REAL
inches (13.333 x 7.5), through `build/shapes.py` and the theme primitives.

Every slide carries its selection on the face and its Source line in the speaker notes. A figure the
extracts cannot support is not drawn: the reason goes in the returned notes, and a labelled
placeholder slide is added only for the peer-fee slides, which belong in the deck whatever the
extract holds.
"""
from __future__ import annotations

import os

import pandas as pd

import shapes
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches

from . import r_accounts as RA
from . import r_common as R
from . import r_fees as RF
from . import r_scoring as RS
from . import scoring_summary as SS
from . import theme as T

BODY_T, BODY_B = 1.70, 6.72
LEFT, RIGHT = 0.50, 12.833
FULL_W = RIGHT - LEFT


def _fn(p):
    return os.path.basename(str(p)) if p else ""


def _src(cfg, fr, *kinds, extra=""):
    """The Source line: the extract file names and their pull stamp, the client, the as-of date."""
    names = {"za": _fn(cfg.zaccounts_path), "zt": _fn(cfg.ztrend_path), "dd": _fn(cfg.declines_path),
             "rf": _fn(cfg.refunds_path), "mx": _fn(cfg.matrix_path), "dbic": _fn(cfg.dbic_path)}
    files = ", ".join(names[k] for k in kinds if names.get(k))
    pull = fr.loaded.file_date.strftime("%Y-%m-%d") if fr.loaded.file_date is not None else "n/a"
    s = (f"{files} (ILS extract pulled {pull}; data as of {str(fr.asof)[:10]}), client "
         f"{cfg.client_id} {cfg.client_name}.")
    return f"Source: {s}{(' ' + extra) if extra else ''}"


def min_row_h(fs):
    """The shortest row a one-line cell at `fs` pt can be drawn at: one line (1.2 x the size) plus shapes.add_table's
    2 pt top and bottom margins. PowerPoint grows a row set any shorter, so the table runs past where it was placed."""
    return (1.2 * fs + 4) / 72


def table_fits(n_rows, max_h, fs=10):
    """True when a table of `n_rows` body rows and a two-line header fits `max_h` inches at `fs` pt."""
    return (n_rows + 1.75) * min_row_h(fs) <= max_h


def table(slide, tbl, L, T0, W, max_h, *, colw=None, highlight_last=False, first_w=None, max_fs=12):
    """A native table from a {"headers", "rows"} dict. Row height and font fit the box (STYLE.md: a dense
    table is the declared exception to the 16 pt floor, 10-12 pt here). Column widths come from the
    measured text (textfit) so no cell wraps and the table cannot grow past the box; header cells may
    wrap onto two lines. -> bottom edge in inches.

    A row is never set shorter than its font needs (`min_row_h`): a table with more rows than `max_h` holds comes
    out taller than `max_h`, and the bottom edge returned is where it really ends (2026-12-09: a 24-row table squeezed
    into 2.45 in was set at 0.1 in a row and grew over the table under it). Check `table_fits` first."""
    from textfit import text_width_in
    data = [tbl["headers"]] + [[str(c) for c in r] for r in tbl["rows"]]
    n, nc = len(data), len(data[0])
    row_h = min(0.42, max_h / (n - 1 + 1.75))
    fs = max_fs if row_h >= 0.34 else (11 if row_h >= 0.25 else 10)

    def need(fs_):
        out = []
        for j in range(nc):
            body = max((text_width_in(data[i][j], fs_, "Carlito", highlight_last and i == n - 1)
                        for i in range(1, n)), default=0.3)
            words = data[0][j].split() or [""]
            head = max(text_width_in(w_, fs_, "Carlito", True) for w_ in words)
            out.append(max(body, head) + 0.22)
        return out
    mins = need(fs)
    while sum(mins) > W and fs > 10:
        fs -= 1
        mins = need(fs)
    if sum(mins) > W:                                  # still too wide: scale and accept
        mins = [m * W / sum(mins) for m in mins]
    extra = (W - sum(mins))
    colw = [m + extra * m / sum(mins) for m in mins]
    row_h = max(row_h, min_row_h(fs))
    wrap_head = any(text_width_in(data[0][j], fs, "Carlito", True) + 0.22 > colw[j] for j in range(nc))
    head_h = row_h * (1.75 if wrap_head else 1.0)
    hi = (n - 1,) if highlight_last else ()
    total = head_h + row_h * (n - 1)
    gf = shapes.add_table(slide, L, T0, W, total, data, colw, highlight=hi, fs=fs)
    tb = gf.table
    tb.rows[0].height = int(head_h * 914400)
    for i in range(1, n):
        tb.rows[i].height = int(row_h * 914400)
    gf.height = int(total * 914400)
    return T0 + total


def _picture(slide, res, L, T0, maxW, maxH):
    return shapes.fit_picture(slide, res.path, L, T0, maxW, maxH)


def _emit(dk, res, cfg, fr, *kinds):
    """Write the figure's sidecar JSON beside its PNG and record it in the deck's figure index."""
    R.write_sidecar(res, dk.chart_dir, source=_src(cfg, fr, *kinds), client_id=cfg.client_id, asof=fr.asof)
    dk.sidecars.append({"key": res.key, "title": res.title, "png": os.path.basename(res.path) if res.path else None,
                        "numbers": R._jsonable(res.numbers), "parity": R._jsonable(res.parity),
                        "notes": res.notes, "skipped": res.skipped or None})



# ═════════════════════════════ about this data (slide 3) ═════════════════════
def _pulled(path):
    """The pull date from the file name's stamp; a file named without one (`Zaccounts.csv`) falls back to its modified
    time, marked as such, since copies keep it. n/a only when neither is readable."""
    from .ils_data import date_from_name
    d = date_from_name(path) if path else None
    if d:
        return f"{d:%b} {d.day}, {d.year}"
    try:
        from datetime import datetime
        m = datetime.fromtimestamp(os.path.getmtime(path))
        return f"{m:%b} {m.day}, {m.year} (file time)"
    except (OSError, TypeError, ValueError):
        return "n/a"


def add_data_pull(dk, cfg, fr, *, section="data_pull"):
    """One slide near the top that says when each extract was pulled and sizes the book, so no other slide repeats the as-of
    date (Aaron, 2026-11-06: "we don't need to repeat the same data on the ILS deck every slide ... add a slide outlining when
    the data was pulled at the top with some key summary metrics")."""
    from textfit import fits_one_line
    loaded = fr.loaded
    asof = f"{fr.asof:%b} {fr.asof.day}, {fr.asof.year}"
    n_all = len(loaded.zaccounts)
    types = [t for t in ("Personal", "Business") if (loaded.zaccounts["accttype"] == t).any()]
    n_open = {t: len(fr.open_accounts(t)) for t in types}
    br = loaded.branches
    # --as-of (1781, 2026-11-17): notices, declines and refunds are cut at the date; account fields and the DBIC are as pulled
    cut = bool(getattr(cfg, "data_as_of", None))
    lead = (f"Notices, declines and refunds are measured to {asof}; account fields and the DBIC are as pulled, shown below."
            if cut else f"Every figure in this review is measured to {asof}; the extracts were pulled as shown below.")
    s = dk.content("About this data", lead,
                   section=section, source=_src(cfg, fr, "za", "zt", "dd", "rf", "mx", "dbic",
                                                extra="Pull dates are the date stamps in the extract file names; record counts are the rows read."))
    tiles = [("Data as of", asof, "notices cut at this date" if cut else "latest account update in the extract"),
             ("Accounts pulled", f"{n_all:,}", "every status, personal and business"),
             ("Open accounts", f"{sum(n_open.values()):,}", "  ·  ".join(f"{t} {n_open[t]:,}" for t in types)),
             ("Branches analysed", f"{len(br.retail) + len(br.digital)}", f"{len(br.retail)} retail, {len(br.digital)} digital ({len(br.back_office)} held out)")]
    gap = 0.20
    tw = (FULL_W - 3 * gap) / 4
    th = 1.62
    for i, (label, value, sub_) in enumerate(tiles):
        x = LEFT + i * (tw + gap)
        y = BODY_T + 0.05
        card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(tw), Inches(th))
        card.fill.solid()
        card.fill.fore_color.rgb = T.BAND
        card.line.fill.background()
        shapes.shadow(card)
        shapes.textbox(s, x + 0.1, y + 0.08, tw - 0.2, 0.34, label, 15, T.NAVY, True, PP_ALIGN.CENTER, T.HEAD, MSO_ANCHOR.TOP)
        fs = next((p for p in (30, 28, 26, 24, 22, 20, 18) if fits_one_line(value, tw - 0.3, p, "Montserrat", True)), 18)
        shapes.textbox(s, x + 0.1, y + 0.46, tw - 0.2, 0.62, value, fs, T.NAVY, True, PP_ALIGN.CENTER, T.HEAD, MSO_ANCHOR.MIDDLE)
        shapes.textbox(s, x + 0.1, y + 1.12, tw - 0.2, 0.42, sub_, 12, T.SUBTLE, False, PP_ALIGN.CENTER, T.BODY, MSO_ANCHOR.TOP)
    top = BODY_T + 0.05 + th + 0.30
    T.band_real(s, LEFT, top, FULL_W, "WHEN EACH EXTRACT WAS PULLED")
    rows = [["Accounts (ZAccounts)", _pulled(cfg.zaccounts_path), f"{n_all:,} accounts", "Balances, limits, fees, eligibility, Reg E, branches"]]
    if loaded.ztrend is not None:
        rows.append(["Notices (ZTrend)", _pulled(cfg.ztrend_path), f"{len(loaded.ztrend):,} notices", "Fees, exception items, scoring, cure and pull-back"])
    if loaded.declines is not None:
        dts = loaded.declines["decline_date"].dropna()
        span = f", {dts.min():%m/%d/%y} to {dts.max():%m/%d/%y}" if len(dts) else ""
        rows.append(["Debit declines", _pulled(cfg.declines_path), f"{len(loaded.declines):,} declines{span}", "Debit declines"])
    if getattr(loaded, "refunds", None) is not None:
        rows.append(["Refunds", _pulled(cfg.refunds_path), f"{len(loaded.refunds):,} refunds", "Collected fees net of refunds"])
    if cfg.matrix_path:
        rows.append(["Matrix validation", _pulled(cfg.matrix_path), "—", "Matrix parameters and overrides"])
    if cfg.dbic_path:
        rows.append(["DBIC", _pulled(cfg.dbic_path), "—", "Program health"])
    # data the extract cannot support is said here, on the slide, not only in the notes
    problems = [p for p in (getattr(fr, "co_problem", None), getattr(fr, "refund_problem", None)) if p]
    room = 0.80 if problems else 0.0
    table(s, {"headers": ["Extract", "Pulled", "Records", "Used for"], "rows": rows}, LEFT, top + 0.5, FULL_W,
          BODY_B - (top + 0.5) - 0.1 - room, first_w=2.9, max_fs=14)
    if problems:
        shapes.textbox(s, LEFT, BODY_B - room + 0.02, 10.3, room, "Data note: " + " ".join(problems), 12, T.ORANGE, True,
                       PP_ALIGN.LEFT, T.BODY, MSO_ANCHOR.TOP)
    say_first(s, "Here is when the data was pulled and how big the book is; every figure after this is measured to the as-of date, so the slides do not repeat it.")
    return s


def _parity_lines(res):
    return [f"{p['measure']}: ours {p['ours']:,.2f} vs deck {p['deck']:,.2f} ({p['status']})"
            for p in res.parity if p.get("deck") is not None]


def _skip(notes, res):
    if res is None:
        return True
    if not res.ok:
        notes.append(f"{res.title}: skipped — {res.skipped}.")
        return True
    return False


def _banner(slide, text):
    T.band_real(slide, LEFT, BODY_T, FULL_W, text)


# ═════════════════════════════ 365-day KPI rollup ═══════════════════════════
def say_first(slide, text):
    """The one sentence the presenter says first: it leads the speaker notes, ahead of the Source line."""
    slide.notes_slide.notes_text_frame.text = f"Say first: {text}\n" + slide.notes_slide.notes_text_frame.text


def _month_year(day):
    """'2024-09-01' -> 'Sep 2024' (a subtitle names months; the exact days are in the notes)."""
    return pd.Timestamp(str(day)).strftime("%b %Y")


def add_note(slide, text):
    """A line for the speaker notes: what a slide used to explain on its face (Aaron, 2026-12-10: remove text where the slide is obvious to a banker)."""
    slide.notes_slide.notes_text_frame.text += "\n" + text


CAPTION_MIN_PT = 11


def caption(slide, text, *, T0=6.42, size=13, L=LEFT, W=10.3):
    """A 'how to read it' under the content, kept clear of the client's logo at the bottom right (10.3 in wide).

    The box holds ONE line (the slide's bottom edge is under it). A caption measured too wide for one line at `size` is
    set smaller, half a point at a time down to CAPTION_MIN_PT, so it never wraps into the footer (2026-12-09: a client
    whose status-code names are long wrapped this caption and failed the gate)."""
    import textfit
    full = "How to read it: " + text
    while size > CAPTION_MIN_PT and not textfit.fits_one_line(full, W, size, T.BODY):
        size -= 0.5
    shapes.textbox(slide, L, T0, W, 0.5, full, size, T.SUBTLE, False, PP_ALIGN.LEFT, T.BODY, MSO_ANCHOR.TOP)


def compact_money(v):
    """'$7,294,040' -> '$7.29M'; '$866,858.22' -> '$867K'; other text unchanged."""
    s = str(v).replace(",", "")
    if not s.startswith("$"):
        return str(v)
    try:
        n = float(s[1:])
    except ValueError:
        return str(v)
    if n >= 1e6:
        return f"${n / 1e6:.2f}M"
    if n >= 1e4:
        return f"${n / 1e3:.0f}K"
    return f"${n:,.0f}"


KPI_TILES = (("Collected fees, 365 days", "Collected Fees", True), ("Charge-offs, 365 days", "Charge-Off Amount", True),
             ("Loss rate", "Loss Rate", False), ("Open accounts", "Open Accts", False),
             ("NSF/OD users", "NSF/OD Users", False), ("Account growth", "Growth Rate", False))


def add_kpi_rollup(dk, cfg, fr, *, section, progress=None):
    """Six headline figures, Personal beside Business. The full 365-day table is an appendix slide."""
    notes = []
    res = RF.kpi_rollup(fr, dk.ref)
    if _skip(notes, res):
        return notes
    _emit(dk, res, cfg, fr, "za")
    tbl = res.tables["kpi"]
    cols = {h: j for j, h in enumerate(tbl["headers"])}
    rows = {r[0]: r for r in tbl["rows"]}
    types = [t for t in ("Personal", "Business") if t in cols]
    s = dk.content("Where the program stands: six figures", f"Personal and business accounts, trailing 365 days to {fr.asof:%B} {fr.asof.day}, {fr.asof.year}.",
                   section=section, source=_src(cfg, fr, "za", extra="Full 365-day table: appendix slide 'Appendix: 365-day KPI detail'."))
    gap = 0.20
    tw = (FULL_W - 2 * gap) / 3
    th = 2.05
    for i, (label, key, money_) in enumerate(KPI_TILES):
        if key not in rows:
            continue
        x = LEFT + (i % 3) * (tw + gap)
        y = BODY_T + 0.05 + (i // 3) * (th + gap)
        card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(tw), Inches(th))
        card.fill.solid()
        card.fill.fore_color.rgb = T.BAND
        card.line.fill.background()
        shapes.shadow(card)
        shapes.textbox(s, x + 0.1, y + 0.10, tw - 0.2, 0.36, label, 15, T.NAVY, True, PP_ALIGN.CENTER, T.HEAD, MSO_ANCHOR.TOP)
        cw = (tw - 0.2) / max(1, len(types))
        vals = [(compact_money(rows[key][cols[t]]) if money_ else rows[key][cols[t]]) for t in types]
        # the largest size at which every value in the tile stays on one line (a $35.43M book wrapped at 30 pt)
        from textfit import fits_one_line
        # measured against the box less its 0.1 in side insets: "$20.74M" passed at the full width and wrapped
        fs = next((p for p in (30, 28, 26, 24, 22, 20) if all(fits_one_line(str(v), cw - 0.25, p, "Montserrat", True) for v in vals)), 20)
        for k, t in enumerate(types):
            v = vals[k]
            shapes.textbox(s, x + 0.1 + k * cw, y + 0.62, cw, 0.80, v, fs, T.NAVY, True, PP_ALIGN.CENTER, T.HEAD, MSO_ANCHOR.MIDDLE)
            shapes.textbox(s, x + 0.1 + k * cw, y + 1.45, cw, 0.30, t, 13, T.SUBTLE, False, PP_ALIGN.CENTER, T.BODY, MSO_ANCHOR.TOP)
    if fr.co_problem:
        caption(s, "each tile shows Personal and Business side by side. Charge-offs and loss rate read n/a: the charge-off "
                   "data in this extract is not usable (see About this data). The full table is in the appendix.", T0=6.40, size=12)
    else:
        add_note(s, "Each tile shows Personal and Business side by side; loss rate is charge-off dollars over collected fees. "
                    "The full table is in the appendix.")
    say_first(s, "These six numbers are the size of the program and what it costs us in charge-offs.")
    dk.defer(lambda: _kpi_detail(dk, cfg, fr, res))
    return notes


def _kpi_detail(dk, cfg, fr, res):
    s = dk.content("Appendix: 365-day KPI detail", f"Business and personal accounts, trailing 365 days to {fr.asof:%B} {fr.asof.day}, {fr.asof.year}.",
                   section="appendix", source=_src(cfg, fr, "za"))
    table(s, res.tables["kpi"], LEFT, BODY_T, 8.0, BODY_B - BODY_T, first_w=3.6)
    T.band_real(s, 8.85, BODY_T, 3.98, "DEFINITIONS")
    T.bullets_real(s, 8.85, BODY_T + 0.5, 3.98, BODY_B - BODY_T - 0.55, [
        "Collected fees, charge-offs and refunds are the 365-day totals carried on each account.",
        "Loss rate is charge-off dollars divided by collected fees; refund % is refund dollars divided by collected fees.",
        "A user is an account with at least one NSF/OD item in 365 days.",
        "Open active accounts are open accounts with more than $50 deposited or an NSF/OD item in the last 365 days.",
    ], size=14)
    say_first(s, "Reference table behind the six headline figures.")
    return [s]


# ═════════════════════════════ fees, repayment ══════════════════════════════
FEE_TABLE_NOTE = ("Biz Days are the dates in the month with notices (notices post on business days only); Fees / Biz Day "
                  "is collected fees over them; Ineligible is the share of notices with no ILS limit; pay rate is paid "
                  "items over items. Figures are rounded half up.")


def add_fee_trends(dk, cfg, fr, *, section, progress=None):
    say = progress or (lambda m: None)
    notes = []
    if not fr.has_trend:
        return ["Fee trending, paid versus returned items and items not repaid were skipped — no ZTrend file."]
    ref = dk.ref
    for t in ("Personal", "Business"):
        say(f"  fee trending — {t}…")
        res = RF.fees_daily(fr, t, dk.chart_dir, size=(6.4, 4.5), ref=ref)
        if _skip(notes, res):
            continue
        _emit(dk, res, cfg, fr, "zt")
        first, last = res.tables["monthly"]["rows"][0][0], res.tables["monthly"]["rows"][-1][0]
        fee_window = (f"Chart: collected fees per notice day, {res.numbers['first_day']} to {res.numbers['last_day']}. "
                      f"Table: {first} to {last}, per business day.")
        s = dk.content(f"Collected fee trending — {t}", f"{t} accounts, collected NSF/OD fees, {_month_year(res.numbers['first_day'])} to "
                       f"{_month_year(res.numbers['last_day'])}.", section=section,
                       source=_src(cfg, fr, "zt", "za", extra="Fees are CollectedFees summed by notice date, one point per "
                                   "date with notices (no zero-filled weekends or holidays). The 30-day line is an "
                                   f"exponentially weighted moving average over those dates (span {RF.EWMA_SPAN}, its first "
                                   f"{RF.EWMA_WARMUP} dates left out as warm-up): the analysis notebook's 01_TS_FEES. The table "
                                   "is the notebook's 198_NEWTS_BETA, the 12 months to the last complete month. " + FEE_TABLE_NOTE))
        add_note(s, fee_window)
        _picture(s, res, LEFT, BODY_T + 0.05, 6.4, 4.5)
        table(s, res.tables["monthly"], 7.05, BODY_T + 0.05, RIGHT - 7.05, BODY_B - BODY_T - 0.15)
        yoy = res.numbers.get("year_on_year")
        if yoy:
            T.bullets_real(s, LEFT, 6.30, 6.4, 0.40, [yoy["phrase"] + " (last complete month)."], size=14, min_size=12)
    res = RF.paid_vs_returned(fr, dk.chart_dir, size=(7.2, 3.1), ref=ref)
    if not _skip(notes, res):
        _emit(dk, res, cfg, fr, "zt")
        st = next(iter(res.numbers.values()))
        m0, m1 = pd.Period(st["first_month"], "M"), pd.Period(st["last_month"], "M")
        s = dk.content("Collected fees — paid vs. returned items",
                       f"Personal and business accounts' NSF/OD items, {m0.start_time:%B %Y} through {m1.start_time:%B %Y} "
                       "(12 complete months).",
                       section=section, source=_src(cfg, fr, "zt", "za", extra="ZTrend item rows by notice date, every "
                                                    "account status (the analysis team's paid_returned_files.py). Paid = PD 1; "
                                                    "returned = PD 0. Purchase power is paid item dollars per fee dollar "
                                                    "collected on paid items. The Total row is the account types summed, its "
                                                    "shares recomputed from the sums. Figures are rounded half up."))
        bottom = table(s, res.tables["summary"], LEFT, BODY_T, FULL_W, 1.55, highlight_last=len(res.tables["summary"]["rows"]) > 2,
                       max_fs=12)
        top = bottom + 0.15
        _picture(s, res, LEFT, top, 7.0, BODY_B - top)
        say_line, reading = RF.paid_vs_returned_words({t: res.numbers[t] for t in ("Personal", "Business") if t in res.numbers})
        T.band_real(s, 8.0, top, 4.83, "WHAT THE DATA SHOWS")
        T.bullets_real(s, 8.0, top + 0.5, 4.83, BODY_B - top - 0.5, [reading], size=14)
        add_note(s, "The first bar splits collected fee dollars between paid and returned items; the second splits item counts.")
        say_first(s, say_line)
    for t in (("Personal", "Business") if getattr(cfg, "include_not_repaid", False) else ()):
        res = RF.not_repaid(fr, t, dk.chart_dir, ref=ref)
        if _skip(notes, res):
            continue
        _emit(dk, res, cfg, fr, "zt", "za")
        w0, w1 = res.numbers["window"]
        s = dk.content(f"Percent of NSF/OD items not repaid — {t}",
                       f"{t} accounts, notices {w0} to {w1}.",
                       section=section, source=_src(cfg, fr, "zt", "za", extra="Chart window ends 60 days before the newest "
                                                    "notice so each notice has had time to resolve; the table is the last 12 "
                                                    "complete months. " + " ".join(res.notes)
                                                    + " " + FEE_TABLE_NOTE))
        _picture(s, res, LEFT, BODY_T + 0.05, 5.9, 4.55)
        table(s, res.tables["monthly"], 6.55, BODY_T + 0.05, 6.28, BODY_B - BODY_T - 0.55)
        if getattr(fr, "co_problem", None):
            T.bullets_real(s, 6.55, BODY_B - 0.42, 6.28, 0.40, [fr.co_slide_line()], size=12, min_size=11)
        if (getattr(fr, "co_flag_share", 0) or 0) > 0.5:
            # the rate is built by the flag: on an extract that flags most accounts charged off, every account with a
            # notice gets one 'fatal' notice, so the figure must not be read out as a not-repaid rate (Aaron, 2026-11-17:
            # "charge-off information is incorrect and we know it")
            say_first(s, "The charge-off flag in this extract is known to be wrong, so these rates are not a real "
                         "not-repaid rate; do not quote them.")
        else:
            say_first(s, f"{RF.pct_hu(res.numbers['rate_pct'])} of {t.lower()} notices in the chart window were not repaid "
                         "(the notebook's fatal-notice rule).")
    return notes


def add_exception_items(dk, cfg, fr, *, section, progress=None):
    notes = []
    if not fr.has_trend:
        return ["Exception items by channel was skipped — no ZTrend file."]
    res_b = RF.exception_treemap(fr, "Business", dk.chart_dir, size=(6.0, 3.55))
    res_p = RF.exception_treemap(fr, "Personal", dk.chart_dir, size=(6.0, 3.55))
    if _skip(notes, res_b) & _skip(notes, res_p):
        return notes
    ok = res_p if res_p.ok else res_b
    win, wtxt = ok.numbers["window"], ok.numbers["window_text"]
    s = dk.content("Trends in exception items", f"Item volume by channel, {wtxt}; tile area is the item count and the "
                   "figure inside is the median item amount.", section=section,
                   source=_src(cfg, fr, "zt", "za", extra=f"ZTrend item rows with notice dates {win[0]} to {win[1]}: the 365 "
                                "days back from the newest notice in ZTrend, both ends included (the analysis notebook's "
                                "treemap, cell 14). A channel's count is the items flagged for it; its median is the "
                                "median Item_Amts of those items. Personal and business by the account's IsPersonal flag. "
                                "The DBIC is not used on this slide."))
    for res, L, label in ((res_b, LEFT, "Business exception item volume by channel"),
                          (res_p, 6.833, "Personal exception item volume by channel")):
        if not res.ok:
            continue
        _emit(dk, res, cfg, fr, "zt")
        shapes.textbox(s, L, BODY_T + 0.02, 6.0, 0.4, label, 16, T.NAVY, True, PP_ALIGN.LEFT, T.BODY, MSO_ANCHOR.TOP)
        _picture(s, res, L, BODY_T + 0.5, 6.0, 3.6)
    add_note(s, f"Median item amounts are from {wtxt}: the 365 days to the newest notice in the extract.")
    return notes


# ═════════════════════════════ eligibility ══════════════════════════════════
OPEN_ACTIVE = "Open active = open with more than $50 deposited or an NSF/OD item in the last 365 days."


def add_eligibility(dk, cfg, fr, *, section, progress=None):
    notes = []
    for t in ("Personal", "Business"):
        res = RA.eligibility_chart(fr, t, dk.chart_dir)
        tabs = RA.eligibility_tables(fr, t, dk.ref)
        if _skip(notes, res) or tabs is None:
            continue
        res.tables.update({"codes": tabs["codes"], "segments": tabs["segments"]})
        res.parity += tabs["parity"]
        _emit(dk, res, cfg, fr, "za")
        codes = tabs["codes"]
        body = [r for r in codes["rows"] if r[0] != "Total"]
        total = next((r for r in codes["rows"] if r[0] == "Total"), None)
        hdr = codes["headers"]
        ci = {h: j for j, h in enumerate(hdr)}

        def n_(v):
            return int(str(v).replace(",", "").replace("$", "") or 0)
        top = body[:6]
        rest = body[6:]
        # name each code from the matrix's OD STATUS CODE MAPPING (Client 1781's codes are single letters: O, N, D);
        # a blank code is "active" only where the mapping says a blank can overdraft
        smap = {str(k).upper(): v for k, v in (getattr(fr, "status_map", None) or {}).items()}

        def label(code):
            if code == "Blank":
                # "active" only where the mapping lists a blank code that can overdraft (Client 1781's lists none)
                return "Blank (active)" if ("" in smap and smap[""][1]) else "No status code"
            d = smap.get(str(code).upper())
            return f"{code} – {d[0]}" if d and d[0] and d[0].upper() != str(code).upper() else str(code)
        rows = [[label(r[0]), r[ci["Accounts"]], r[ci["Can Overdraft"]], r[ci["Users"]], r[ci["Pay Rate"]]] for r in top]
        if rest:
            rows.append([f"All other ({len(rest)} code{'s' if len(rest) > 1 else ''})", f"{sum(n_(r[ci['Accounts']]) for r in rest):,}",
                         f"{sum(n_(r[ci['Can Overdraft']]) for r in rest):,}", f"{sum(n_(r[ci['Users']]) for r in rest):,}", "—"])
        if total:
            rows.append(["Total", total[ci["Accounts"]], total[ci["Can Overdraft"]], total[ci["Users"]], total[ci["Pay Rate"]]])
        users_total = n_(total[ci["Users"]]) if total else 0
        topr = max(body, key=lambda r: n_(r[ci["Users"]])) if body else None
        share = (n_(topr[ci["Users"]]) / users_total * 100) if topr and users_total else None
        which = "a blank status code" if topr and topr[0] == "Blank" else (f"status code {label(topr[0])}" if topr else "")
        title = (f"{share:.0f}% of {t.lower()} NSF/OD users hold accounts with {which}" if share is not None
                 else f"{t} accounts by overdraft status code")
        allo = fr.open_accounts(t)
        all_open = (f"{RA._yes(allo['CanOverdraft']).mean() * 100:.1f}% of all {len(allo):,} open {t.lower()} accounts"
                    if len(allo) and "CanOverdraft" in allo.columns else "the share of all open accounts")
        drawn = set((res.numbers.get("by_segment_and_code") or {}).get("USER", {}))
        # by code only: the table beside it names each code, and a name can be 30 characters ("31 – OPT-OUT OF PMT OF OD")
        off = [("no status code" if r[0] == "Blank" else str(r[0])) for r in body if r[0] not in drawn]
        # the population is stated with its eligibility rate, so this slide and "who is eligible" (all open accounts)
        # cannot be read as one figure two ways
        s = dk.content(title, f"Open active {t.lower()} accounts ({tabs['population']:,}), by overdraft status code; "
                              f"{tabs['eligible_pct']:.1f}% of them can overdraft.",
                       section=section,
                       source=_src(cfg, fr, "za", extra=OPEN_ACTIVE + " Users are accounts with at least one NSF/OD item in 365 "
                                   "days. Pay rate = paid items over items presented in 365 days (PD_365 / items365). "
                                   f"{tabs['eligible_pct']:.1f}% of these open active accounts can overdraft, against {all_open} "
                                   "(a different population: it includes accounts with no recent activity). "
                                   "Every code is listed in 'Appendix: every overdraft status code'."))
        _picture(s, res, LEFT, BODY_T + 0.05, 6.4, 4.5)
        table(s, {"headers": ["Status code", "Accounts", "Can overdraft", "NSF/OD users", "Pay rate"], "rows": rows}, 7.1,
              BODY_T + 0.1, 5.73, BODY_B - BODY_T - 0.5, highlight_last=True, max_fs=14)
        add_note(s, "Bars split each status code by 33-day deposits"
                + (f"; codes that can overdraft ({', '.join(off[:2])}{' and others' if len(off) > 2 else ''}) are in the table only."
                   if off else "; a blank code means the account carries no status code."))
        say_first(s, "Most of our NSF/OD users sit on one status code; this is where the program's users are.")
        dk.defer(lambda t=t, tabs=tabs: _eligibility_detail(dk, cfg, fr, t, tabs, first=(t == "Personal")))
    return notes


def _eligibility_detail(dk, cfg, fr, t, tabs, first=True):
    """One appendix slide per account type: every status code (the notebook's OD_BETA), and the NSF/OD item segments
    (its HU_BETA, every column) below it."""
    sub = f"Open active {t.lower()} accounts ({tabs['population']:,})."
    src = _src(cfg, fr, "za", extra=OPEN_ACTIVE + " A blank 33- or 365-day deposit counts as $0 in the medians, "
               "as the analysis notebook reads it. 'Opted in, cannot overdraft' is the notebook's REGE_OUT, "
               "which the hand-built deck heads 'Reg E Opt Out'.")
    bullets = ["Reg E opt in counts every opted-in account; 'opted in, cannot overdraft' is the part of them with no ILS limit.",
               "A blank deposit counts as $0 in the medians.",
               "Pay rate: paid items over items presented in 365 days."]
    codes, segs = tabs["codes"], tabs["segments"]
    if table_fits(len(codes["rows"]), 2.45):
        s = dk.content(f"Appendix: every overdraft status code and item segment, {t.lower()}", sub, section="appendix",
                       source=src)
        bottom = table(s, codes, LEFT, BODY_T, 7.6, 2.45, highlight_last=True, max_fs=11)
        T.bullets_real(s, 8.35, BODY_T, 4.48, min(2.45, bottom - BODY_T + 0.1), bullets, size=12, min_size=10)
        table(s, segs, LEFT, max(bottom, BODY_T + 2.0) + 0.2, FULL_W, BODY_B - max(bottom, BODY_T + 2.0) - 0.25,
              highlight_last=True, max_fs=11)
        say_first(s, "Reference tables behind the status code and heavy-user slides.")
        return [s]
    # A long code list (Client 1607: 23 personal codes) cannot share a slide with the segments: the codes get their own
    # slide, in two halves side by side when one column is taller than the body, and the segments the next one.
    body_h = BODY_B - BODY_T
    s = dk.content(f"Appendix: every overdraft status code, {t.lower()}", sub, section="appendix", source=src)
    rows = codes["rows"]
    if table_fits(len(rows), body_h):
        table(s, codes, LEFT, BODY_T, FULL_W, body_h, highlight_last=True, max_fs=11)
    else:
        body, total = rows[:-1], rows[-1:]
        half = (len(body) + 1) // 2
        gap = 0.3
        w = (FULL_W - gap) / 2
        table(s, {"headers": codes["headers"], "rows": body[:half]}, LEFT, BODY_T, w, body_h, max_fs=11)
        table(s, {"headers": codes["headers"], "rows": body[half:] + total}, LEFT + w + gap, BODY_T, w, body_h,
              highlight_last=True, max_fs=11)
    say_first(s, "Reference table behind the status code slide: every code, largest first.")
    s2 = dk.content(f"Appendix: every NSF/OD item segment, {t.lower()}", sub, section="appendix", source=src)
    bottom = table(s2, segs, LEFT, BODY_T, FULL_W, 3.2, highlight_last=True, max_fs=11)
    T.bullets_real(s2, LEFT, bottom + 0.3, FULL_W, min(1.4, BODY_B - bottom - 0.35), bullets, size=12, min_size=10)
    say_first(s2, "Reference table behind the heavy-user slide.")
    return [s, s2]


# ═════════════════════════════ branch summary ═══════════════════════════════
def _branch_rep(fr, t):
    """The branch figures, computed once per account type for the branch summary and the POS / ATM slide."""
    cache = fr.__dict__.setdefault("_branch_report", {})
    if t not in cache:
        cache[t] = RA.branch_report(fr, t)
    return cache[t]


def _branch_window(tabs):
    w = tabs.get("window") if tabs else None
    if not w or w[0] is None:
        return "each account's own 365-day counts (no ZTrend extract)"
    return f"notices {w[0]:%Y-%m-%d} to {w[1]:%Y-%m-%d}"


def _branch_source(cfg, fr, tabs, rep):
    return _src(cfg, fr, "za", "zt", extra=(
        f"Charts: every personal account of any status at a branch with {RA.BRANCH_MIN_OPEN}+ open personal accounts "
        f"({tabs['chart_branches']} branches; the smallest has {rep['min_open']:,} open); eligibility = open active accounts "
        "that can overdraft over open active accounts; Reg E opt-in = opted-in open accounts over open accounts; users "
        "and items per user count every status (the analysis notebook's 300_branch_report). Tables: the notebook's top-ten "
        f"ranks, NSF/OD users and items from {_branch_window(tabs)}, any status, at branches with {RA.BRANCH_MIN_OPEN}+ active "
        "accounts. Back-office codes are shown here, as the notebook ranks them. Dashed lines mark the personal averages "
        "over every branch."))


def add_branch_summary(dk, cfg, fr, *, section, progress=None):
    notes = []
    t = "Personal"
    rep = _branch_rep(fr, t)
    outs = RA.branch_bubbles(fr, t, dk.chart_dir, rep=rep)
    tabs = RA.branch_tables(fr, t, rep=rep)
    if tabs is None:
        return [f"Branch summary was skipped — fewer than three branches have {RA.BRANCH_MIN_OPEN}+ open personal accounts."]
    sub = (f"Personal accounts of any status, {tabs['chart_branches']} branches with {RA.BRANCH_MIN_OPEN}+ open accounts; "
           "bubble size is NSF/OD users.")
    pairs = (("branch_eligibility", "Eligibility and items per user", "eligible", "PERCENT ELIGIBLE"),
             ("branch_regE", "Reg E opt-in and items per user", "items_per_user", "ITEMS PER USER"))
    for k, ttl, tk, band in pairs:
        res = outs.get(k)
        if _skip(notes, res):
            continue
        _emit(dk, res, cfg, fr, "za", "zt")
        s = dk.content(f"Branch summary — {ttl}", sub, section=section, source=_branch_source(cfg, fr, tabs, rep))
        _picture(s, res, LEFT, BODY_T + 0.05, 6.5, 4.9)
        T.band_real(s, 7.3, BODY_T + 0.05, 5.53, "TOP 10 BRANCHES: " + band)
        table(s, tabs[tk], 7.3, BODY_T + 0.55, 5.53, BODY_B - BODY_T - 0.6)
    res = RA.branch_opened_regE(fr, t, dk.chart_dir, rep=rep)
    if not _skip(notes, res):
        _emit(dk, res, cfg, fr, "za")
        s = dk.content("Branch summary — accounts opened and Reg E opt-in",
                       f"Personal accounts opened in the 365 days to {fr.asof:%b} {fr.asof.day}, {fr.asof.year}, whatever their "
                       "status now (bars), and Reg E opt-in of accounts open 90 days or less (line).", section=section,
                       source=_src(cfg, fr, "za", extra=" ".join(res.notes) + f" Branches with {RA.BRANCH_MIN_OPEN}+ open "
                                   "personal accounts, sorted by the opt-in rate."))
        _picture(s, res, LEFT, BODY_T + 0.05, FULL_W, 4.9)
    return notes


def add_branch_atm(dk, cfg, fr, *, section, progress=None):
    """The notebook's POS / ATM view (126_br_pos_atm and 107_rank_atm): the share of NSF/OD items that came from POS or
    ATM against Reg E opt-in, by branch, with the top ten."""
    t = "Personal"
    rep = _branch_rep(fr, t)
    tabs = RA.branch_tables(fr, t, rep=rep)
    res = RA.branch_bubbles(fr, t, dk.chart_dir, rep=rep).get("branch_atm") if rep is not None else None
    if tabs is None or res is None:
        return [f"POS / ATM by branch was skipped — fewer than three branches have {RA.BRANCH_MIN_OPEN}+ open personal accounts."]
    notes = []
    if _skip(notes, res) or not tabs.get("pos_atm"):
        return notes or ["POS / ATM by branch was skipped — the ZTrend extract carries no POS or ATM item flags."]
    _emit(dk, res, cfg, fr, "za", "zt")
    top = tabs["pos_atm"]["rows"][0]
    head = f"POS and ATM items are {R.pct(rep['portfolio']['pos_atm_pct'] * 100, 0)} of personal NSF/OD items"
    full = f"{head}; {top[1]} is at {top[3]}"
    # A long branch name ("…; MERIDIAN PLAZA BANKING CENTER is at 91.7%") does not fit one line even at the smallest
    # title size and wrapped into the subtitle (2026-12-10). The top branch is the table's first row, so the title
    # keeps the portfolio figure and the notes name the branch.
    fits = dk.title_fits(full)
    s = dk.content(full if fits else head,
                   f"Personal accounts of any status, {tabs['chart_branches']} branches with {RA.BRANCH_MIN_OPEN}+ open accounts; "
                   "bubble size is NSF/OD items per user.", section=section, source=_branch_source(cfg, fr, tabs, rep))
    _picture(s, res, LEFT, BODY_T + 0.05, 6.5, 4.9)
    T.band_real(s, 7.3, BODY_T + 0.05, 5.53, "TOP 10 BRANCHES: POS / ATM SHARE OF ITEMS")
    table(s, tabs["pos_atm"], 7.3, BODY_T + 0.55, 5.53, BODY_B - BODY_T - 0.6)
    say_first(s, "Where most NSF/OD items come from card swipes, the Reg E opt-in rate decides how many of them can be paid.")
    if not fits:
        add_note(s, f"Highest branch: {top[1]} at {top[3]} (the table's first row; too long a name for the title).")
    return notes


# ═════════════════════════════ Reg E drilldown ══════════════════════════════
def add_reg_e(dk, cfg, fr, *, section, progress=None):
    notes = []
    t = "Personal"
    tabs = RA.reg_e_tables(fr, t)
    if tabs is None:
        return ["Reg E drilldown was skipped — no open accounts."]
    dk.sidecars.append({"key": "reg_e_tables", "title": "Reg E by election and by year opened",
                        "tables": {"by_election": tabs["by_election"], "by_year": tabs["by_year"]}})
    be = tabs["by_election"]
    ci = {h: j for j, h in enumerate(be["headers"])}
    rows = {r[0]: r for r in be["rows"]}

    def n_(v):
        return float(str(v).replace(",", "").replace("$", "").replace("%", "") or 0)
    tot = rows.get("Total")
    yes = rows.get("Y")
    # ── slide 1: opt-in by the year the account opened (every account of the type, any status: the notebook's 112_REG2)
    yrs = tabs["by_year"]["rows"]
    rates = [float(r[3].rstrip("%")) for r in yrs]
    ns = [n_(r[1]) for r in yrs]
    labels = [r[0] for r in yrs]
    if yrs:
        lo_i = min(range(len(rates)), key=lambda i: rates[i])
        hi_i = max(range(len(rates)), key=lambda i: rates[i])
        overall = sum(n_(r[2]) for r in yrs) / max(1.0, sum(ns)) * 100
        fig, ax = R.new_fig(7.8, 4.5)
        cols = [R.NAVY] * len(rates)
        cols[lo_i] = R.ORANGE
        ax.bar(range(len(rates)), rates, color=cols, width=0.66)
        for i, v in enumerate(rates):
            ax.text(i, v + max(rates) * 0.015, f"{v:.0f}%", ha="center", va="bottom", fontsize=9.5, color=R.NAVY, fontweight="bold")
        ax.set_xticks(range(len(rates)))
        ax.set_xticklabels(labels, rotation=60, ha="right", fontsize=9.5, color=R.TICK)
        R.style_axes(ax)
        ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
        ax.set_ylabel("Share opted in to Reg E", fontsize=10.5, color=R.TICK)
        ax.set_ylim(0, max(rates) * 1.18)
        fig.tight_layout()
        png = R.save(fig, dk.chart_dir, "reg_e_by_year_opened")
        nodate = (f" {tabs['year_no_date']:,} account(s) with no usable open date are left out." if tabs["year_no_date"] else "")
        s0 = dk.content(f"Reg E opt-in runs from {rates[lo_i]:.0f}% to {rates[hi_i]:.0f}% by the year the account opened",
                        f"Every {t.lower()} account in the extract ({tabs['year_population']:,}), open or closed, by year opened: "
                        "share with a Reg E opt-in.",
                        section=section, source=_src(cfg, fr, "za", extra="Reg E opt-in = RegEOptinvalue Y. Every account "
                                                     "of the type whatever its status, closed and charged-off included, as the "
                                                     "analysis notebook's 112_REG2 counts them; the election table on the next "
                                                     "slide is open active accounts only." + nodate))
        T.image_real(s0, png, LEFT, BODY_T + 0.05, 7.8, 4.55)
        _tiles_real(s0, [(f"{overall:.0f}%", "Opted in, every account opened"), (f"{rates[hi_i]:.0f}%", f"Highest: {labels[hi_i]}"),
                         (f"{rates[lo_i]:.0f}%", f"Lowest (orange): {labels[lo_i]}")])
        add_note(s0, "Each bar is the share of accounts opened in that year, open or closed now, that opted in to Reg E.")
        say_first(s0, "Reg E opt-in is not the same for every group of accounts; look at which opening years are low.")
        dk.sidecars.append({"key": "reg_e_by_year_opened", "title": "Reg E opt-in by year opened", "png": "reg_e_by_year_opened.png",
                            "numbers": {"years": labels, "opt_in_pct": rates, "accounts": ns,
                                        "population": "every account of the type, any status"}})
    # ── slide 2: the election table (the notebook's 111_REGE, open active accounts, rows D, N, Y) and the ribbon
    if tot and yes:
        share_a = n_(yes[ci["Accounts"]]) / n_(tot[ci["Accounts"]]) * 100
        share_f = n_(yes[ci["Collected Fees (365)"]]) / max(1.0, n_(tot[ci["Collected Fees (365)"]])) * 100
        names = {"Y": "Opted in (Y)", "N": "Opted out (N)", "D": "Default (D)", "Total": "Total"}
        rows2 = []
        for r in be["rows"]:
            fees_share = n_(r[ci["Collected Fees (365)"]]) / max(1.0, n_(tot[ci["Collected Fees (365)"]])) * 100
            rows2.append([names.get(r[0], r[0]), r[ci["Accounts"]], r[ci["% Can OD"]], r[ci["Median ILS Limit"]],
                          r[ci["Collected Fees (365)"]], f"{fees_share:.0f}%", r[ci["Users"]], r[ci["Fees / User"]],
                          r[ci["Heavy Users (24+)"]], r[ci["Heavy-User Fees"]]])
        s = dk.content(f"Opted-in accounts are {share_a:.0f}% of accounts and {share_f:.0f}% of fees",
                       f"Open active {t.lower()} accounts ({tabs['population']:,}) by Reg E election; the flow below counts every "
                       f"{t.lower()} account, any status.",
                       section=section, source=_src(cfg, fr, "za", extra=OPEN_ACTIVE + " Election table: the analysis notebook's "
                                                    "111_REGE; fees are CollectedFees365; users have at least one NSF/OD item in "
                                                    "365 days; heavy users 24 or more. Flow: items365 and declines_365 summed "
                                                    "over every account of the type, any status (the notebook's ribbon chart)."))
        bottom = table(s, {"headers": ["Reg E election", "Accounts", "% Can OD", "Median ILS limit", "Collected fees",
                                       "Share of fees", "Users", "Fees per user", "Heavy users (24+)", "Heavy-user fees"],
                           "rows": rows2}, LEFT, BODY_T + 0.1, FULL_W, 2.35, highlight_last=True, max_fs=14)
        flow = RA.reg_e_flow(fr, t, dk.chart_dir, size=(7.4, 2.55))
        if not _skip(notes, flow):
            _emit(dk, flow, cfg, fr, "za")
            _picture(s, flow, LEFT, bottom + 0.15, 7.4, BODY_B - bottom - 0.2)
            it, dc = flow.numbers["items_365"], flow.numbers["declines_365"]
            bl = [f"Every {t.lower()} account, open or closed ({flow.numbers['accounts']:,}): NSF/OD items and debit declines in "
                  "365 days by election."]
            if "Y" in it and "N" in dc:
                bl.append(f"Opted-in accounts carry {it['Y'] / max(1.0, sum(it.values())) * 100:.0f}% of the items; opted-out "
                          f"accounts carry {dc['N'] / max(1.0, sum(dc.values())) * 100:.0f}% of the declines.")
            T.bullets_real(s, 8.1, bottom + 0.2, 4.73, BODY_B - bottom - 0.25, bl, size=14, min_size=11)
        fpu = {k: n_(rows[k][ci["Fees / User"]]) for k in ("Y", "N", "D") if k in rows}
        others = [k for k in fpu if k != "Y"]
        if others and all(fpu["Y"] > fpu[k] for k in others):
            lead = (f"Accounts that opted in to Reg E bring in {rows['Y'][ci['Fees / User']]} per user, against "
                    + " and ".join(f"{rows[k][ci['Fees / User']]} ({names[k]})" for k in others) + ".")
        else:
            lead = "Fees per user differ by Reg E election; read the table by row."
        say_first(s, lead)
    return notes


def _tiles_real(slide, items, L=8.45, W=4.38, T0=1.80):
    h = 1.12
    for i, (v, lab) in enumerate(items[:3]):
        shapes.tile(slide, L, T0 + i * (h + 0.18), W, h, v, lab, small_label=True)


# ═════════════════════════════ debit declines ═══════════════════════════════
def add_debit_declines(dk, cfg, fr, *, section, progress=None):
    """The notebook's debit-decline slides: the personal segmentation (debit_decline_file.py) and the limit-band tables
    (230_Rege_Lim, personal and business). The analysts build no business segmentation, so neither does this."""
    notes = []
    if fr.dd is None:
        return ["Debit declines were skipped — no DebitDecline file."]
    asof = f"{fr.asof:%b} {fr.asof.day}, {fr.asof.year}"
    for t in ("Personal", "Business"):
        d = RA.debit_decline_tables(fr, t, dk.ref)
        if d is None:
            notes.append(f"Debit declines ({t}): skipped — no {t.lower()} accounts.")
            continue
        seg = d["segmentation"]
        if t == "Personal" and seg is not None and not seg["rows"]:
            notes.append("Debit declines (Personal) segmentation: skipped — no account that can overdraft and has not opted "
                         "in had a decline in 365 days.")
        elif seg is not None:
            who = (f"Personal accounts that can overdraft, updated in the 365 days to {asof}, not opted in to Reg E (D or N), "
                   f"with a debit decline in 365 days ({d['population']:,})")
            s = dk.content("Debit declines — personal accounts not opted in to Reg E",
                           f"Personal accounts not opted in to Reg E with a debit decline in 365 days ({d['population']:,}).",
                           section=section,
                           source=_src(cfg, fr, "za", extra=who + ", any account status: the analysts' debit_decline_file.py. "
                                       "The averages are over the accounts with a 33-day deposit; a blank deposit is left out, "
                                       "as that script reads it."))
            table(s, seg, LEFT, BODY_T + 0.1, FULL_W, 3.9, highlight_last=True, max_fs=12)
            add_note(s, who + ", by declines in 365 days. Each row shows the NSF/OD items and fees these accounts already "
                        "generate; the deposit averages are over the accounts with a deposit in the last 33 days.")
        if d["score_bands"] and d["score_bands"]["rows"]:
            cap = d.get("limit_cap")
            capt = f", with a limit of ${float(cap):,.0f} (the matrix maximum) or less" if cap else ""
            s2 = dk.content(f"Debit declines — {t.lower()} accounts by ILS limit",
                            (f"Open {t.lower()} accounts that can overdraft" + (" and are opted in to Reg E" if t == "Personal" else "")
                             + capt + f", by current ILS limit; declines in the 90 days to {asof}."),
                            section=section,
                            source=_src(cfg, fr, "za", "dd", extra="The analysis notebook's 230_Rege_Lim. Declines: DebitDecline "
                                        "file, the 90 days to the data as-of date, counted as distinct amounts per account per "
                                        "day, joined by account id. Scored = accounts whose average ILS limit is $1 or more. A "
                                        "blank 33-day deposit counts as $0 in the median; an account with no limit is left out."))
            if d.get("declines_stale"):
                end = d["declines_end"]
                when = f"{end:%b} {end.day}, {end.year}" if end is not None and pd.notna(end) else "an unknown date"
                msg = (f"The DebitDecline extract ends {when}, before the 90 days to {asof}, so its declines read n/a here; a "
                       "current decline pull fills them in.")
                table(s2, d["score_bands"], LEFT, BODY_T + 0.1, FULL_W, 4.1, max_fs=12)
                T.bullets_real(s2, LEFT, 5.95, FULL_W, 0.6, [msg], size=14, min_size=12)
                notes.append(f"Debit declines ({t}) by ILS limit: {msg}")
            else:
                table(s2, d["score_bands"], LEFT, BODY_T + 0.1, FULL_W, 4.8, max_fs=12)
    return notes


# ═════════════════════════════ scoring figures ═══════════════════════════════
def add_scoring_figures(dk, cfg, fr, *, section, progress=None):
    """The Scoring Summary slides that are not predictor tables (Personal accounts, as in the deck)."""
    notes = []
    t = "Personal"
    dist = RS.limit_distribution(fr, t, dk.chart_dir)
    heat = RS.odlimit_heatmap(fr, t, dk.chart_dir)
    if not (_skip(notes, dist) & _skip(notes, heat)):
        left = (f"open active {t.lower()} accounts that can overdraft ({dist.numbers['accounts']:,}): current ILS limit by "
                "user segment (left)") if dist.ok else ""
        right = f"open {t.lower()} accounts: median limit by account age and 33-day deposits (right)" if heat.ok else ""
        sub = "; ".join(x for x in (left, right) if x)
        s = dk.content("Scoring summary — limit distribution and heat map", sub[:1].upper() + sub[1:] + ".",
                       section=section, source=_src(cfg, fr, "za"))
        for res, L, w in ((dist, LEFT, 6.1), (heat, 6.85, 5.98)):
            if res.ok:
                _emit(dk, res, cfg, fr, "za")
                _picture(s, res, L, BODY_T + 0.05, w, 4.95)
    ct = RS.notice_crosstab_heatmap(fr, t, dk.chart_dir, cfg=cfg)
    st = RS.strat_table(fr, t)
    if not _skip(notes, ct):
        _emit(dk, ct, cfg, fr, "zt", "za")
        cn = ct.numbers
        sample = (f"a sample of {cn['sample']:,} of the {cn['notices']:,} notices" if cn["sample"] < cn["notices"]
                  else f"all {cn['notices']:,} notices")
        s = dk.content("Scoring summary — notices by matrix position",
                       f"{t} accounts, notices dated {cn['window'][0]} to {cn['window'][1]}, by account age and 33-day "
                       "deposits at the notice.",
                       section=section, source=_src(cfg, fr, "zt", "za", extra=" ".join(ct.notes)))
        _picture(s, ct, LEFT, BODY_T + 0.05, 7.3, 4.95)
        T.band_real(s, 8.1, BODY_T + 0.05, 4.73, "WHAT THE DATA SHOWS")
        T.bullets_real(s, 8.1, BODY_T + 0.55, 4.73, 4.0, [cn["read"]], size=14)
        add_note(s, f"The chart counts {sample}. Each cell counts the " + ("sampled " if cn["sample"] < cn["notices"] else "")
                 + "notices that fired at that account age and 33-day deposit level. Compare with the limit heat map on the "
                 "previous slide, which shows the median limit at each age and deposit level.")
    if st and st["rows"]:
        s = dk.content("Scoring summary — limit band profile",
                       f"Open active {t.lower()} accounts that can overdraft ({st['population']:,}), by current ILS limit.", section=section,
                       source=_src(cfg, fr, "za", "zt", extra="NSF fees = fees on returned items; OD fees = fees on paid items, "
                                   "from ZTrend over 365 days."))
        table(s, {"headers": st["headers"], "rows": st["rows"]}, LEFT, BODY_T + 0.1, FULL_W, 4.6, max_fs=11)
    return notes


# ═════════════════════════════ peer placeholders ═════════════════════════════
def add_peer_data(dk, cfg, fr, *, section, progress=None):
    """Peer NSF / OD fee slides: the data is ILS-wide, not in this client's extracts, so each is a labelled placeholder."""
    for kind, title in (("NSF", "Peer NSF fee data"), ("OD", "Peer OD fee data")):
        SS.placeholder_slide(
            dk, title, f"ILS client median {kind} fee by open, active DDA segment and institution type (bank, credit union).",
            f"{title}: placeholder — peer data not in the client's extracts",
            f"In the hand-built deck this comes from a fee sheet that spans ILS clients, which is not part of {cfg.client_name}'s "
            "ZAccounts, ZTrend, DebitDecline or RefundHistory extracts. Supply the peer fee table and this slide builds from it.",
            section=section, source=f"Source: none yet. Placeholder for the ILS-wide peer fee sheet; client {cfg.client_id} {cfg.client_name}, "
            f"data as of {str(fr.asof)[:10]}.")
    return ["Peer NSF and OD fee slides are placeholders: the ILS-wide peer fee data is not in the client's extracts."]
