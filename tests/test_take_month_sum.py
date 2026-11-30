"""validate_deck.take_month_sum_findings: a branch table's month columns must add to its Cards column.

Austin Bank 1075, 2026.11 (Aaron: "Look at that take rate chart logic, and other similar charts, and make the
necessary corrections"): "Appendix: Take Rate by Branch" split a 12-month cohort into only 11 month columns, so
the Total's months came to 6,383 against 6,755 cards. Every ARS deck in Outputs for 2026.10 and 2026.11 had it.
"""
import os
import sys

from pptx import Presentation
from pptx.util import Inches

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "validation"))
sys.path.insert(0, os.path.join(REPO, "build"))
import validate_deck as V  # noqa: E402


def deck(rows, name="Branch Detail Table"):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[6])
    tb = s.shapes.add_textbox(Inches(0.5), Inches(0.3), Inches(9), Inches(0.8))
    tb.text_frame.text = "Appendix: Take Rate by Branch (1 of 1)"
    gf = s.shapes.add_table(len(rows), len(rows[0]), Inches(0.5), Inches(1.8), Inches(12), Inches(2))
    gf.name = name
    t = gf.table
    for i, r in enumerate(rows):
        for j, v in enumerate(r):
            t.cell(i, j).text = v
    return prs


HDR = ["Branch", "Nov", "Dec", "Jan", "Cards", "Elig", "Take%"]


def test_months_that_add_to_the_cards_pass():
    assert V.take_month_sum_findings(deck([HDR, ["Main", "1", "2", "3", "6", "9", "67%"],
                                           ["Total", "1", "2", "3", "6", "9", "67%"]])) == []


def test_a_month_missing_from_the_window_fails():
    # Austin's Total: the months add to 6,383, the Cards say 6,755
    f = V.take_month_sum_findings(deck([HDR[:1] + HDR[2:], ["Total", "3,000", "3,383", "6,755", "7,859", "86%"]]))
    assert f and f[0][0] == "FAIL" and "6,383" in f[0][2] and "6,755" in f[0][2]


def test_a_table_without_month_columns_is_not_read():
    assert V.take_month_sum_findings(deck([["Branch", "Opted In", "Holders", "Opt-In %"],
                                           ["Main", "4", "10", "40%"]])) == []


def test_a_table_the_builder_did_not_write_is_not_read():
    # the template shells' old "12-Month Take Rate by Branch" slide: dummy figures, dropped by every build
    assert V.take_month_sum_findings(deck([HDR, ["Br 1", "1", "2", "3", "9", "9", "100%"]], name="Table 5")) == []


def test_the_appendix_builder_names_its_tables_as_the_check_reads_them():
    sys.path.insert(0, os.path.join(REPO, "build", "ars_pipeline"))
    import branch_appendix_slides as B
    assert B.BRANCH_DETAIL_TABLE == "Branch Detail Table"


def test_two_year_labels_are_read_too():
    rows = [["Branch", "Oct 25", "Oct 26", "Cards"], ["Main", "2", "3", "6"]]
    assert V.take_month_sum_findings(deck(rows))
