"""The ILS Program Analysis Scoring Summary against the analysis team's notebook (2026-12-01): the Windfall Ratio
predictor, the 33-day deposit-count bands, the ILS Limit chart's empty bands, the notices-by-matrix-position window,
sample and age bands, the limit histogram's population, and the speaker notes that must agree with their figures.
Synthetic data only; nothing here reads a share."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO / "build"), str(REPO / "build" / "ils_analysis")]

from ils_review import r_common as R              # noqa: E402
from ils_review import r_scoring as RS            # noqa: E402
from ils_review import scoring_summary as SS      # noqa: E402
from ils_review.ils_data import Loaded            # noqa: E402
from ils_review.template import Shell             # noqa: E402

ASOF = pd.Timestamp("2026-09-10")
IN_WINDOW = pd.Timestamp("2026-03-01")        # inside 425 to 60 days before the newest notice (2026-09-01)


class Cfg:
    default_basis = "notebook"
    ztrend_path = None


def _za(n, **cols):
    base = {
        "acctid": [f"{i + 1}" for i in range(n)], "accttype": ["Personal"] * n, "acctstatus": ["O"] * n,
        "opendate": [pd.Timestamp("2020-01-01")] * n, "lastdepdate": [pd.Timestamp("2026-09-01")] * n,
        "lastupdate": [ASOF] * n, "CanOverdraft": [True] * n, "RegEOptinvalue": ["Y"] * n,
        "items365": [3.0] * n, "PD_365": [2.0] * n, "CollectedFees365": [100.0] * n,
        "Chargeoff_Account": [False] * n, "Chargeoff_Amt_365": [0.0] * n, "Chargeoff_Date": [pd.NaT] * n,
        "closeddate": [pd.NaT] * n, "Refund_Amt_365": [0.0] * n, "WindfallRatio": [1.0] * n, "ODLimit": [500] * n,
        "DepAmt33": [1000.0] * n, "DepCount33": [3.0] * n, "depAmt365": [9000.0] * n, "declines_365": [0.0] * n,
        "branchname": ["Main"] * n, "odstatuscode": [None] * n, "UniqueODLimit": [1] * n,
    }
    base.update(cols)
    return pd.DataFrame(base)


def _zt(rows):
    """rows: dicts with acctid and noticedate and any ZTrend column to override."""
    out = []
    for r in rows:
        d = {"Items": 1, "PD": 1, "Item_Amts": 40.0, "PossibleFees": 30.0, "CollectedFees": 30.0,
             "Next_Positive_Date": pd.NaT, "Last_Positive_Date": pd.Timestamp("2026-02-27"),
             "deptotal33": 1000.0, "depcount33": 3, "deptotal66": 1000.0, "deptotal99": 1000.0, "deptotal124": 1000.0,
             "limit": 500}
        d.update(r)
        out.append(d)
    return pd.DataFrame(out)


def _frame(za, zt):
    return R.Frame(Loaded(zaccounts=za, ztrend=zt, snapshot=ASOF.to_pydatetime(), branches=None,
                          file_date=pd.Timestamp("2026-09-11").to_pydatetime()))


def _windfall_frame():
    """Seven notices in the window (account 1 charged off: one fatal notice) and an anchor notice that sets the window."""
    dep = [(0, 300, 300, 300), (30, 300, 300, 300), (31, 300, 300, 300), (1500, 300, 300, 300),
           (1800, 300, 300, 300), (0, 0, 0, 0), (500, np.nan, np.nan, np.nan)]
    rows = [{"acctid": f"{i + 1}", "noticedate": IN_WINDOW, "deptotal33": a, "deptotal66": b, "deptotal99": c,
             "deptotal124": d} for i, (a, b, c, d) in enumerate(dep)]
    rows.append({"acctid": "8", "noticedate": pd.Timestamp("2026-09-01")})
    za = _za(8, Chargeoff_Account=[True] + [False] * 7, Chargeoff_Amt_365=[50.0] + [0.0] * 7,
             Chargeoff_Date=[pd.Timestamp("2026-04-01")] + [pd.NaT] * 7)
    return _frame(za, _zt(rows))


def _pred(key):
    return [p for p in SS.predictors("deck") if p.key == key][0]


# ── Windfall Ratio ────────────────────────────────────────────────────────────
def test_windfall_is_the_notebooks_ratio_and_no_history_falls_outside_the_bands():
    n = pd.DataFrame({"deptotal33": [0, 30, 100, 0, 500, np.nan],
                      "deptotal66": [300, 300, 100, 0, 0, 300], "deptotal99": [300, 300, 100, 0, np.nan, 300],
                      "deptotal124": [300, 300, 100, 0, 0, 300]})
    v = SS.notice_windfall(n).tolist()
    assert v[:3] == [0.0, 0.1, 1.0]                    # 33-day deposits over the average of the three longer totals
    assert v[3] == -1.0 and v[4] == -1.0                # 0/0 and deposits over a zero average: no ratio
    assert v[5] == 0.0                                  # a blank 33-day total is $0, as the notebook fills it


def test_windfall_bands_include_the_lower_edge_and_leave_out_no_history():
    res = SS.compute_predictor(_pred("windfall"), _windfall_frame(), Cfg, "Personal")
    assert res.bands == ["0-0.1", "0.1-0.33", "2.5-5", "5+"]
    assert res.notices == [2, 1, 1, 1]                 # 0 and 0.1 in the first band; 0.103 in the second; 5 and 6
    assert sum(res.notices) == 5                       # the two notices with no deposit history are not in the table
    assert res.losses[0] == 50.0                       # the charge-off on account 1's fatal notice
    assert res.rate_label == SS.FATAL_LABEL            # the rate basis is not changed by this predictor


def test_the_dashed_line_is_every_notice_in_the_window_on_every_predictor():
    fr = _windfall_frame()
    wf = SS.compute_predictor(_pred("windfall"), fr, Cfg, "Personal")
    dob = SS.compute_predictor(_pred("days_on_book"), fr, Cfg, "Personal")
    assert wf.avg_default_rate == pytest.approx(100 / 7)       # one fatal notice of the seven in the window
    assert dob.avg_default_rate == pytest.approx(wf.avg_default_rate)


def test_windfall_reads_the_four_deposit_columns_from_the_ztrend_file_when_the_loader_has_not(tmp_path):
    fr = _windfall_frame()
    full = fr.zt.copy()
    fr.zt.drop(columns=["deptotal99", "deptotal124"], inplace=True)
    path = tmp_path / "zt.csv"
    full[["acctid", "noticedate", *SS.DEP_COLUMNS]].to_csv(path, index=False)

    class C(Cfg):
        ztrend_path = str(path)
    assert SS.compute_predictor(_pred("windfall"), fr, C, "Personal").notices == [2, 1, 1, 1]


def test_windfall_without_its_columns_is_skipped_not_guessed():
    fr = _windfall_frame()
    fr.zt.drop(columns=["deptotal99", "deptotal124"], inplace=True)
    assert SS.compute_predictor(_pred("windfall"), fr, Cfg, "Personal") is None


# ── bands and order ──────────────────────────────────────────────────────────
def test_predictors_run_in_the_notebooks_order():
    assert [p.key for p in SS.predictors("deck")] == ["days_on_book", "dep33_amt", "dep33_count", "ils_limit", "days_od",
                                                      "windfall"]


def test_deposit_count_bands_are_the_notebooks():
    p = _pred("dep33_count")
    assert p.bands == ("0", "1", "2-5", "6-10", "11-15", "16-20", "21-25", "26-30", "31-35", "36-40", "41+")
    counts = [np.nan, 0, 1, 2, 5, 6, 40, 41]
    rows = [{"acctid": f"{i + 1}", "noticedate": IN_WINDOW, "depcount33": c} for i, c in enumerate(counts)]
    rows.append({"acctid": f"{len(counts) + 1}", "noticedate": pd.Timestamp("2026-09-01")})    # sets the window
    res = SS.compute_predictor(p, _frame(_za(len(counts) + 1), _zt(rows)), Cfg, "Personal")
    assert dict(zip(res.bands, res.notices)) == {"0": 2, "1": 1, "2-5": 2, "6-10": 1, "36-40": 1, "41+": 1}


def test_the_ils_limit_chart_keeps_empty_bands_up_to_the_matrix_maximum():
    rows = [{"acctid": "1", "noticedate": IN_WINDOW, "limit": 0}, {"acctid": "2", "noticedate": IN_WINDOW, "limit": 600},
            {"acctid": "3", "noticedate": pd.Timestamp("2026-09-01")}]
    fr = _frame(_za(3), _zt(rows))
    fr.max_limit = {"Personal": 1000}
    res = SS.compute_predictor(_pred("ils_limit"), fr, Cfg, "Personal")
    assert res.bands == ["NO SCORE", "501-750"]                       # the table lists only bands with notices
    axis = [b for b, _, _ in res.axis]
    assert axis[0] == "NO SCORE" and axis[-1] == "751-1000" and len(axis) == 9   # the chart runs to the band holding $1,000
    assert [n for _, n, _ in res.axis].count(0) == 7 and res.axis[2][2] is None


def test_the_bubble_chart_draws_an_empty_band_as_a_tick(tmp_path):
    from ils_review import charts as C
    C.predictor_bubble(["a", "b", "c"], [1.0, np.nan, 2.0], [10, 0, 5], str(tmp_path / "b.png"), title="t", xlabel="x")
    assert (tmp_path / "b.png").exists()


# ── notices by matrix position, limit distribution, limit band profile ──────
def test_the_matrix_position_heat_map_uses_the_predictor_window(tmp_path):
    fr = _windfall_frame()
    ct = RS.notice_crosstab_heatmap(fr, "Personal", str(tmp_path), cfg=Cfg)
    dob = SS.compute_predictor(_pred("days_on_book"), fr, Cfg, "Personal")
    assert " to ".join(ct.numbers["window"]) == dob.window_label
    assert ct.numbers["notices"] == sum(dob.notices) == 7 and ct.numbers["sample"] == 7
    assert "Every one of the 7 notices" in " ".join(ct.notes)          # under 10,000 the notebook samples none


@pytest.mark.parametrize("pop,size", [(500, 500), (9_999, 9_999), (10_000, 10_000), (19_999, 10_000), (20_000, 20_000),
                                      (49_999, 20_000), (50_000, 50_000), (100_000, 100_000), (250_000, 100_000)])
def test_the_sample_size_follows_the_population(pop, size):
    assert RS.sample_size(pop) == size


def test_the_sample_is_drawn_the_same_way_every_time():
    w = pd.DataFrame({"acctid": [str(i % 37) for i in range(300)],
                      "noticedate": pd.date_range("2026-01-01", periods=300, freq="D")})
    a, b = RS.sample_notices(w, 100), RS.sample_notices(w.sample(frac=1, random_state=1), 100)
    assert len(a) == 100 and sorted(map(tuple, a.values.tolist())) == sorted(map(tuple, b.values.tolist()))


def test_the_age_rows_cut_at_ten_years_and_say_so():
    idx = RS._cut([1095, 1096, 3285, 3650, 3651], RS.X_AGE)
    assert [RS.X_AGE_LABELS[i] for i in idx] == ["2-3 Yrs", "3-10 Yrs", "3-10 Yrs", "3-10 Yrs", "10+ Yrs"]


def test_the_busiest_cell_sentence_names_the_cell_the_grid_says():
    g = pd.DataFrame(np.zeros((len(RS.X_AGE_LABELS), len(RS.X_DEP_LABELS)), dtype=int))
    g.iat[1, 0], g.iat[6, 3] = 40, 25
    txt = RS.busiest_cell_text(g)
    assert txt.startswith(f"The most notices sit at {RS.X_AGE_LABELS[1]} with 33-day deposits of {RS.X_DEP_LABELS[0]}: 40 of 65")


def test_the_limit_histogram_counts_the_table_population(tmp_path):
    za = _za(6, CanOverdraft=[True, True, True, False, False, True], ODLimit=[0, 500, 1000, 500, 0, 2000])
    fr = _frame(za, _zt([{"acctid": "1", "noticedate": IN_WINDOW}]))
    dist = RS.limit_distribution(fr, "Personal", str(tmp_path))
    st = RS.strat_table(fr, "Personal")
    assert dist.numbers["accounts"] == st["population"] == 4


def test_the_limit_band_profile_reads_a_blank_deposit_as_none():
    za = _za(3, DepAmt33=[np.nan, np.nan, 900.0], DepCount33=[np.nan, np.nan, 2.0], depAmt365=[np.nan, np.nan, 4000.0],
             items365=[1.0, 1.0, 1.0])
    st = RS.strat_table(_frame(za, _zt([{"acctid": "1", "noticedate": IN_WINDOW}])), "Personal")
    row = st["rows"][0]
    assert row[4] == "0" and row[5] == "$0" and row[10] == "$0"       # medians of 0, 0, x: the blanks count as none


# ── speaker notes and titles that must agree with their figures ─────────────
def _deck(tmp_path):
    from ils_review import theme as T
    sh = Shell()
    dk = T.Deck(sh, "Demo CU", "September 10, 2026", client_id="9999")
    dk.chart_dir = str(tmp_path)
    return sh, dk


def _cfg(tmp_path):
    from ils_review.config import BuildConfig
    za = tmp_path / "za.csv"
    za.write_text("acctid\n1\n")
    return BuildConfig(client_name="Demo CU", client_id="9999", zaccounts_path=str(za))


def _say(slide):
    return [l for l in slide.notes_slide.notes_text_frame.text.splitlines() if l.startswith("Say first:")][0]


def _title(slide):
    return [sh.text_frame.text for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()][0]


def _monthly_zt(fees_prior, fees_recent, nsf_last=None):
    """One notice a month, Sep 2024 to Aug 2026 (the 12 complete months to a Sep 10 as-of, and the 12 before)."""
    rows = []
    for m in pd.period_range("2024-09", "2026-08", freq="M"):
        fee = fees_recent if m >= pd.Period("2025-09", "M") else fees_prior
        rows.append({"acctid": "1", "noticedate": m.start_time + pd.Timedelta(days=1), "CollectedFees": fee, "PD": 1})
        nsf = nsf_last if (nsf_last is not None and m == pd.Period("2026-08", "M")) else 10.0
        rows.append({"acctid": "2", "noticedate": m.start_time + pd.Timedelta(days=2), "CollectedFees": nsf, "PD": 0})
    return _zt(rows)


@pytest.mark.parametrize("prior,recent,must,must_not", [
    (100.0, 90.0, "did not increase", ("higher", " up ", "almost flat")),
    (100.0, 110.0, "up ", ("higher than a year ago", "did not increase", "almost flat")),
    (100.0, 101.0, "almost flat", ("higher", "did not increase", " up ")),
])
def test_the_year_over_year_note_follows_the_fees(tmp_path, prior, recent, must, must_not):
    from ils_review import analysis_slides as AN
    sh, dk = _deck(tmp_path)
    AN.add_yoy(dk, _cfg(tmp_path), _frame(_za(2), _monthly_zt(prior, recent)), None, section="perf")
    say = _say(sh.prs.slides[0])
    assert must in say and not any(x in say for x in must_not), say


def test_the_nsf_share_title_is_the_twelve_month_share_not_the_last_month(tmp_path):
    from ils_review import story_slides as SSL
    sh, dk = _deck(tmp_path)
    # NSF 10 of 100 every month (with the OD fees of 90 below) except the last, 90 of 180: 12 months = 180 of 1,280
    zt = _monthly_zt(90.0, 90.0, nsf_last=90.0)
    SSL.add_nsf_share(dk, _cfg(tmp_path), _frame(_za(2), zt), None, section="perf")
    s = sh.prs.slides[0]
    share12 = (11 * 10 + 90) / (11 * 100 + 180) * 100
    assert f"{share12:.1f}%" in _title(s) and f"{share12:.1f}%" in _say(s)
    assert "50%" not in _title(s) and "Most fee revenue" not in _say(s)


def test_the_charge_off_note_states_the_ratio_it_sits_over(tmp_path):
    from ils_review import story_slides as SSL
    sh, dk = _deck(tmp_path)
    opened = [pd.Timestamp("2026-02-01")] * 10
    co = [pd.Timestamp("2026-06-01")] * 4 + [pd.NaT] * 6
    za = _za(10, opendate=opened, Chargeoff_Date=co, Chargeoff_Account=[True] * 4 + [False] * 6,
             Chargeoff_Amt_365=[1.0] * 4 + [0.0] * 6)
    fr = _frame(za, _zt([{"acctid": "1", "noticedate": IN_WINDOW}]))
    assert fr.co_problem is None
    SSL.add_chargeoffs(dk, _cfg(tmp_path), fr, None, section="perf")
    say = _say(sh.prs.slides[0])
    assert "40 personal accounts were charged off for every 100" in say and "small" not in say


def test_the_limit_changes_note_states_the_share_under_its_title(tmp_path):
    from ils_review import story_slides as SSL
    S = {"OD STATUS CODE MAPPING": {"columns": ["STATUS_CODE", "DESCRIPTION", "CAN_OVERDRAFT"],
                                    "rows": [{"STATUS_CODE": "NULL", "DESCRIPTION": "Active", "CAN_OVERDRAFT": "1"}]}}
    sh, dk = _deck(tmp_path)
    za = _za(100, UniqueODLimit=[2] + [1] * 99)
    SSL.add_calculating(dk, _cfg(tmp_path), _frame(za, _zt([{"acctid": "1", "noticedate": IN_WINDOW}])), S, section="calc")
    s = [x for x in sh.prs.slides if "more than one limit" in _title(x)][0]
    assert _title(s).startswith("1% ")
    say = _say(s)
    assert "1 of 100 eligible accounts (1%)" in say and "many" not in say
