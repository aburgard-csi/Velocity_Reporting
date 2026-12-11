"""CashPlease Charge-Offs by Month Made (Aaron, 2026-12-11).

The rate is charged off over COMPLETED loans (paid off or charged off), by the month the loans were made, and a month is
shown only once it is settled: every loan made in it completed, or the month at least 12 months old with no more than 2%
of its loans (or one loan in a month of ten or more) still open. A loan is charged off months after it is made, so a month with loans still open
reads low: client 1750's April 2026 read 0.6% at 86% completed against about 7% for its settled months. One stray open
loan in an old month used to end the series there: client 1131's chart stopped in 2018 and client 1632 had no slide.
Synthetic data only.
"""
import sys
from pathlib import Path

import openpyxl
import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "build"))
sys.path.insert(0, str(REPO / "build" / "cashplease_pipeline"))

import build_cp_gen as G
import cp_extract


def _m(period, paid, co, funded=0, overdue=0, pending=0, processing=0):
    n = paid + co + funded + overdue + pending + processing
    return {"period": period, "period_month": period[:7], "loans": n, "principal": 100.0 * n, "interest": 0.0,
            "pending": pending, "processing": processing, "funded": funded, "paid_off": paid,
            "overdue": overdue, "closed": 0, "charged_off": co}


def _months(n_settled, open_tail=()):
    """`n_settled` fully completed months from 2024-01 (9 paid + 1 charged off each), then the `open_tail` rows; newest
    first, as the extract hands them over."""
    rows = []
    for i in range(n_settled):
        y, mo = 2024 + i // 12, i % 12 + 1
        rows.append(_m(f"{y}-{mo:02d}-28", 9, 1))
    rows += list(open_tail)
    return list(reversed(rows))


def test_a_month_with_open_loans_is_left_out_and_the_series_stops_there():
    tail = [_m("2026-01-28", 90, 0, overdue=10),      # open: reads 0.0% on its completed loans, so not shown
            _m("2026-02-28", 5, 0)]                   # fully paid early, but after an open month: not shown either
    shown, left = G.charge_off_months(_months(24, tail))
    assert [r["period"] for r in shown][-1] == "2025-12-28"
    assert all(r["rate"] == pytest.approx(0.1) for r in shown)
    assert [(r["period"], r["why"]) for r in left] == [("2026-01-28", "maturing"), ("2026-02-28", "maturing")]
    assert left[0]["open"] == 10 and left[0]["completed"] == 90


def _with(rows, period, **kw):
    """`rows` (newest first) with the month `period` replaced by a 100-loan month built from `kw`."""
    return [_m(r["period"], **kw) if r["period"] == period else r for r in rows]


def test_a_stray_open_loan_in_an_old_month_does_not_end_the_series():
    """Client 1131: one overdue loan from 2018 ended the chart there. Client 1632: one open loan in its first month
    left the slide out. The month is shown, and its open loan is carried on the row to be stated."""
    rows = _with(_months(30), "2024-01-28", paid=89, co=10, overdue=1)        # 1 of 100 open, 29 months back
    shown, left = G.charge_off_months(rows)
    assert left == []
    assert [r["period"] for r in shown][-1] == "2026-06-28" and len(shown) == 24
    all_shown, _ = G.charge_off_months(rows[6:])                              # 24 months, so the first one is charted
    assert all_shown[0]["period"] == "2024-01-28" and all_shown[0]["open"] == 1
    assert all_shown[0]["rate"] == pytest.approx(10 / 99)                     # the open loan is not in the rate


def test_two_percent_of_an_old_months_loans_may_be_open_and_no_more():
    ok, _ = G.charge_off_months(_with(_months(30), "2025-01-28", paid=88, co=10, overdue=2))
    assert "2025-01-28" in [r["period"] for r in ok]
    shown, left = G.charge_off_months(_with(_months(30), "2025-01-28", paid=87, co=10, overdue=3))
    assert "2025-01-28" not in [r["period"] for r in shown]
    assert [(r["period"], r["why"], r["open"]) for r in left] == [("2025-01-28", "open", 3)]
    assert shown[-1]["period"] == "2026-06-28"                                # skipped, and the series carries on


def test_one_open_loan_is_not_a_stray_in_a_month_of_fewer_than_ten_loans():
    small = [_m(r["period"], 8, 1, overdue=1) if r["period"] == "2025-01-28" else r for r in _months(30)]   # 1 of 10
    assert "2025-01-28" in [r["period"] for r in G.charge_off_months(small)[0]]
    tiny = [_m(r["period"], 1, 0, overdue=1) if r["period"] == "2025-01-28" else r for r in _months(30)]    # 1 of 2
    shown, left = G.charge_off_months(tiny)
    assert "2025-01-28" not in [r["period"] for r in shown] and left[0]["why"] == "open"


def test_the_allowance_does_not_apply_to_a_month_under_twelve_months_old():
    rows = _with(_months(30), "2025-07-28", paid=89, co=10, overdue=1)        # 11 months before the latest month
    shown, left = G.charge_off_months(rows)
    assert shown[-1]["period"] == "2025-06-28"
    assert left[0]["period"] == "2025-07-28" and {r["why"] for r in left} == {"maturing"} and len(left) == 12
    older = _with(_months(30), "2025-06-28", paid=89, co=10, overdue=1)       # 12 months before: shown
    assert G.charge_off_months(older)[0][-1]["period"] == "2026-06-28"


def test_the_12_month_average_is_not_drawn_across_a_skipped_month():
    shown, _ = G.charge_off_months(_with(_months(30), "2025-01-28", paid=80, co=10, overdue=10))
    by = {r["period"]: r["rolling"] for r in shown}
    assert by["2024-12-28"] is not None                                       # twelve consecutive months before the gap
    assert by["2025-02-28"] is None and by["2025-12-28"] is None              # the twelve span the skipped month
    assert by["2026-01-28"] is not None                                       # February 2025 to January 2026: whole again


def test_the_rate_is_on_completed_loans_only():
    shown, _ = G.charge_off_months([_m("2025-05-31", 47, 3)])
    assert shown[0]["rate"] == pytest.approx(3 / 50)


def test_the_12_month_average_needs_twelve_shown_months():
    shown, _ = G.charge_off_months(_months(13))
    assert [r["rolling"] is None for r in shown] == [True] * 11 + [False] * 2
    assert shown[-1]["rolling"] == pytest.approx(12 / 120)


def test_at_most_24_months_are_charted():
    shown, _ = G.charge_off_months(_months(30))
    assert len(shown) == G.CHARGE_OFF_MONTHS_SHOWN == 24


def _deck_pack(monthly, generated=None):
    """A pack whose report is generated the month after its newest roll-up, unless `generated` says otherwise."""
    if generated is None:
        y, mo = (int(x) for x in max(r["period"] for r in monthly)[:7].split("-"))
        generated = f"{mo % 12 + 1}/6/{y + mo // 12} 7:01:36 AM"
    return {"client_id": "7001", "client_name": "Union Financial", "source_file": "CashPleaseSummaryV1_test.xlsx",
            "sheet_name": "7001-Union Financial", "report_generated": generated, "monthly": monthly}


def test_no_completed_month_leaves_the_slide_out_and_says_so(tmp_path, capsys):
    from pptx import Presentation
    prs = Presentation(str(REPO / "templates" / "cashplease_template.pptx"))
    n = len(prs.slides)
    d = _deck_pack(_months(0, [_m("2026-10-31", 3, 0, funded=40)]))
    assert G.slide_charge_offs(prs, d, "PTD · test", str(tmp_path)) is None
    assert len(prs.slides) == n
    assert "slide left out (no data): CashPlease Charge-Offs by Month Made" in capsys.readouterr().out


def test_the_slide_states_its_figures_and_names_the_months_left_out(tmp_path):
    from pptx import Presentation
    prs = Presentation(str(REPO / "templates" / "cashplease_template.pptx"))
    d = _deck_pack(_months(14, [_m("2025-03-31", 80, 1, overdue=19)]))
    s = G.slide_charge_offs(prs, d, "PTD · test", str(tmp_path))
    face = [sh.text_frame.text for sh in s.shapes if sh.has_text_frame]
    assert "CashPlease Charge-Offs by Month Made" in face
    assert "10.0%" in face                                                    # the latest completed month
    assert "Charged off, loans made in February 2025" in face
    assert "12-month average, March 2024 to February 2025" in face
    assert "Loans still open, made March 2025 to March 2025" in face and "19" in face
    notes = s.notes_slide.notes_text_frame.text
    assert "CashPleaseSummaryV1_test.xlsx" in notes
    assert "Left out, still maturing: March 2025: 1 charged off of 81 completed, 19 still open." in notes


def test_the_extract_keeps_every_status_column_of_a_month(tmp_path):
    """The completed-month test needs Pending, Processing and Closed (columns C, D, H), which the extract did not keep."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws["B6"] = "Report Generated: 12/6/2026 7:01:36 AM"
    ws.cell(22, 2, "2026-10-31*")
    for col, v in zip(range(3, 13), (1, 2, 30, 40, 5, 6, 7, 9000.0, 700.0, 91)):
        ws.cell(22, col, v)
    row = cp_extract.read_sheet(ws)["monthly"][0]
    assert (row["pending"], row["processing"], row["funded"], row["paid_off"], row["overdue"], row["closed"],
            row["charged_off"], row["loans"]) == (1, 2, 30, 40, 5, 6, 7, 91)


def test_a_series_that_ends_long_ago_leaves_the_slide_out_and_says_so(tmp_path, capsys):
    """A client whose loans stay overdue (no charge-off flag) has no settled month for years: the slide used to chart
    the one old month that was. More than 18 months behind the latest complete month, it is left out."""
    from pptx import Presentation
    prs = Presentation(str(REPO / "templates" / "cashplease_template.pptx"))
    n = len(prs.slides)
    rows = [_m(r["period"], 80, 0, overdue=20) if r["period"] > "2024-06-28" else r for r in _months(30)]
    assert G.charge_off_months(rows)[0][-1]["period"] == "2024-06-28"
    assert G.slide_charge_offs(prs, _deck_pack(rows), "PTD · test", str(tmp_path)) is None
    assert len(prs.slides) == n
    out = capsys.readouterr().out
    assert "slide left out (no data): CashPlease Charge-Offs by Month Made" in out
    assert "June 2024, 24 months before the latest complete month" in out


def test_the_slide_states_open_loans_in_shown_months_and_months_skipped(tmp_path):
    from pptx import Presentation
    prs = Presentation(str(REPO / "templates" / "cashplease_template.pptx"))
    rows = _with(_with(_months(30), "2025-01-28", paid=89, co=10, overdue=1), "2025-03-28", paid=80, co=10, overdue=10)
    s = G.slide_charge_offs(prs, _deck_pack(rows), "PTD · test", str(tmp_path))
    face = " | ".join(sh.text_frame.text for sh in s.shapes if sh.has_text_frame)
    assert "The months shown carry 1 open loan, not in the rate; 1 month left out." in face
    sub = next(sh.text_frame.text for sh in s.shapes if sh.has_text_frame and "settled months only" in sh.text_frame.text)
    assert len(sub) <= 175            # two lines of the subheading; a third collides with the chart (client 1771)
    assert "Loans still open, made" not in face                               # nothing is still maturing here
    notes = s.notes_slide.notes_text_frame.text
    assert "Shown with loans still open: January 2025: 10 charged off of 99 completed, 1 still open." in notes
    assert ("Left out from June 2024 on, more loans open than the allowance: March 2025: 10 charged off of 90 "
            "completed, 10 still open.") in notes


def test_a_month_with_loans_open_and_none_completed_is_left_out_not_dropped():
    """Clients 1770 and 1671: a month whose few loans are all still open has no rate. It was skipped unseen, so the
    series ran on past it and the month appeared nowhere on the slide or in the notes."""
    young = [_m(r["period"], 0, 0, funded=4) if r["period"] == "2026-03-28" else r for r in _months(30)]
    shown, left = G.charge_off_months(young)
    assert shown[-1]["period"] == "2026-02-28"                                # the series ends at the unsettled month
    assert (left[0]["period"], left[0]["why"], left[0]["open"], left[0]["completed"]) == ("2026-03-28", "maturing", 4, 0)
    old = [_m(r["period"], 0, 0, overdue=1) if r["period"] == "2025-01-28" else r for r in _months(30)]
    shown, left = G.charge_off_months(old)
    assert "2025-01-28" not in [r["period"] for r in shown] and shown[-1]["period"] == "2026-06-28"
    assert [(r["period"], r["why"]) for r in left] == [("2025-01-28", "open")]


def test_a_client_that_stopped_lending_is_aged_from_the_report_not_its_last_loan_month(tmp_path, capsys):
    """Client 1728: three months of loans ending February 2025, in a December 2026 report. Aged from its own newest
    row, the chart read as current."""
    from pptx import Presentation
    rows = _months(14)                                                        # January 2024 to February 2025
    latest = G.latest_complete_month(_deck_pack(rows, "12/6/2026 7:01:36 AM"))
    assert latest == 2026 * 12 + 11
    prs = Presentation(str(REPO / "templates" / "cashplease_template.pptx"))
    assert G.slide_charge_offs(prs, _deck_pack(rows, "12/6/2026 7:01:36 AM"), "PTD · test", str(tmp_path)) is None
    assert "February 2025, 21 months before the latest complete month" in capsys.readouterr().out
    one_open = [_m(r["period"], 89, 10, overdue=1) if r["period"] == "2025-02-28" else r for r in rows]
    assert G.charge_off_months(one_open)[0][-1]["period"] == "2025-01-28"     # aged from its own newest row: unsettled
    assert G.charge_off_months(one_open, latest)[0][-1]["period"] == "2025-02-28"
