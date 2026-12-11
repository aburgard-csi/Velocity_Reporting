"""CashPlease Charge-Offs by Month Made (Aaron, 2026-12-11).

The rate is charged off over COMPLETED loans (paid off or charged off), by the month the loans were made, and a month is
shown only once every loan made in it is completed. A loan is charged off months after it is made, so a month with loans
still open reads low: All In's April 2026 read 0.6% at 86% completed against about 7% for its settled months. Synthetic
data only.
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
    assert [r["period"] for r in left] == ["2026-01-28", "2026-02-28"]
    assert left[0]["open"] == 10 and left[0]["completed"] == 90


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


def _deck_pack(monthly):
    return {"client_id": "7001", "client_name": "Union Financial", "source_file": "CashPleaseSummaryV1_test.xlsx",
            "sheet_name": "7001-Union Financial", "report_generated": "12/6/2026 7:01:36 AM", "monthly": monthly}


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
    assert "March 2025: 1 charged off of 81 completed, 19 still open" in notes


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
