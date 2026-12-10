"""The Attrition & Retention deck (ti/chapters/retention_deck.py, ti/deck/retention_slides.py): its name, its chapters, that no
slide is in two decks, what each new slide says and when it declines, and that only this deck can be skipped."""
import os
import re

import pytest
from pptx import Presentation

import ars_launcher
import build_ti_gen as G
import promote_month as PM
import ti_build
from ti import chapters_txn as X
from ti import cut
from ti.chapters import attrition, retention_deck as RD
from ti.deck import charts_retention as CR
from ti.deck import retention_slides as R
from ti.deck.helpers import Deck

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "..", "templates", "ars_template.pptx")

BEHAVIORS = [("Deposits", "No deposits", 2000, 200, 10.0, 2.5, 4.0),
             ("Card use", "Card used in 3 or fewer months", 1500, 90, 6.0, 3.0, 2.0),
             ("Card use", "Card transactions a month: under 5", 3000, 150, 5.0, 2.9, 1.72),
             ("Competitor", "Pays a competitor: Digital", 100, 15, 15.0, 3.5, 4.29),
             ("Competitor", "Pays a competitor: Card-issuing banks (review)", 100, 30, 30.0, 3.5, 8.57),
             ("Merchants", "Spends at: Risk signals", 400, 20, 5.0, 3.4, 1.47),
             ("Card use", "Card transactions a month: 40+", 3000, 45, 1.5, 4.1, 0.37),
             ("Account", "Had an overdraft limit 3 months earlier", 5000, 100, 2.0, 5.2, 0.38),
             ("Account", "Open 10+ years", 4000, 80, 2.0, 4.5, 0.44)]
GROUPS = [["all", "All accounts", 10000, 360, 3.6, 8000, 3600, 45.0, 4400, 1600, 800, 300, 900],
          ["personal", "Personal", 9000, 300, 3.33, 7300, 3200, 43.8, 4100, 1400, 700, 250, 850],
          ["business", "Business", 1000, 60, 6.0, 700, 400, 57.1, 300, 200, 100, 50, 50],
          ["responders", "Responded", 2000, 50, 2.5, 1900, 800, 42.1, 1100, 400, 250, 100, 50],
          ["mailed_nonresp", "Mailed, no response", 3000, 130, 4.3, 2500, 1500, 60.0, 1000, 500, 300, 200, 500]]


def _cells(groups):
    return [[fam, lab, g, *rest] for fam, lab, *rest in BEHAVIORS for g in groups]


def _m(**kw):
    m = {"anr_scope": {"split": "2026-04-30", "end": "2026-10-31", "split_months": 6},
         "anr_cohort": {"accounts": 10000, "card_active": 7000, "closed": 360, "closed_pct": 3.6, "open_with_card": 8000,
                        "at_risk": 3600, "at_risk_pct": 45.0},
         "anr_groups": GROUPS, "anr_closure": _cells([g[0] for g in GROUPS]), "anr_fading": _cells(["all"]),
         "anr_by_month": [["2026-04", 2, 50.0, 50.0, 0.0, 0.0]] + [[f"2026-{mo:02d}", n, 50.0, 60.0, 5.0, 1.0]
                                                                  for mo, n in zip(range(5, 11), (60, 58, 61, 59, 60, 60))],
         "anr_branches": [["Main", 4000, 120, 3.0, 3000, 40.0, 2500, 9.0], ["North", 3000, 150, 5.0, 2400, 50.0, 2000, 9.0],
                          ["12", 2000, 60, 3.0, 1500, 45.0, 1200, 9.0], ["Tiny", 20, 5, 25.0, 10, 90.0, 5, 9.0]]}
    m.update(kw)
    return m


OUTLIER = dict(anr_by_month=[[f"2026-{mo:02d}", n, 50.0, 60.0, 5.0, 1.0] for mo, n in zip(range(5, 11), (40, 160, 40, 40, 40, 40))],
               anr_outlier={"months": ["2026-06"], "closed": 160, "closed_pct_without": 2.0, "times": 1.75},
               anr_closure_without_outlier=[[f, lab, "all", a, b, c, d, 1.1] for f, lab, a, b, c, d, _r in BEHAVIORS])


class _Ctx:
    def __init__(self, tmp_path, metrics):
        self.prs = Presentation(TEMPLATE)
        self.pack = {"client_id": "9999", "client_name": "Test Credit Union", "sources": {"odd": "x"}, "metrics": metrics}
        self.lens = cut.view(cut.RETENTION).lens
        self.pill, self.art_dir = "October 2026 Data", str(tmp_path)


def _draw(tmp_path, metrics, builders=None):
    deck = Deck(_Ctx(tmp_path, metrics), "the ODD extract", tmp_path / "charts")
    slides = deck.run(builders or [getattr(R, n) for n in R.TITLES], RD.TITLES, metrics)
    assert not deck.chart_failures, deck.chart_failures
    return deck, {deck.topics[id(s)]: "\n".join([sh.text_frame.text for sh in s.shapes if sh.has_text_frame]
                                               + [c.text for sh in s.shapes if sh.has_table for r in sh.table.rows for c in r.cells])
                  for s in slides}


# ---- what the deck is

def test_its_file_name_is_a_ti_deck_and_never_a_program_deck():
    name = cut.deck_name("9999", "2026.11", "Test Bank", cut.RETENTION)
    assert name == "9999-2026.11-TI-ANR-Test Bank Attrition & Retention.pptx"
    assert PM.parse_deck_name(name) is None and ars_launcher.is_ti_deck(name)


def test_it_has_four_chapters_and_the_ti_decks_have_no_attrition_chapter():
    assert [ch.title for ch in cut.chapters_of(cut.RETENTION)] == ["What We Are Losing", "What Comes Before Closing", "Who Is Fading",
                                                                   "How Much Warning We Get"]
    assert "Attrition" not in [ch.title for ch in cut.chapters_of("ars")]
    assert any(ch is attrition.CHAPTER for ch in cut.CHAPTERS) and attrition.CHAPTER.compute, "its figures are still computed in the cut"
    assert all(ch.compute is None for ch in cut.RETENTION_CHAPTERS)


def test_no_slide_is_in_two_decks():
    here = [b.__name__ for ch in RD.CHAPTERS for b in RD.SLIDES[ch.code](None)]
    assert len(set(here)) == len(here)
    there = {b.__name__ for b in list(X.TI_DRAWN) + list(X.COMP_DRAWN)}
    assert not there & set(here) and set(X.MOVED_TO_RETENTION) <= set(here)
    assert set(here) <= set(RD.TITLES)


# ---- what its slides say

def test_every_new_slide_draws_with_its_real_charts(tmp_path):
    deck, said = _draw(tmp_path, _m())
    assert not deck.declines, deck.declines
    assert list(said) == list(R.TITLES.values())
    words = "\n".join(said.values())
    assert not re.search(r"\bsignals?\b", words, re.I), "behaviors, never signals"
    assert "(review)" not in words and "Unmapped" not in words, "our own matching is not a finding"
    assert "360 of 10,000 accounts closed" in said["Closures by month"]
    assert "Accounts with no deposits closed at 10.0%, against 2.5% for the rest" in said["What comes before closing"]
    assert "Business accounts closed at 6.0%, personal accounts at 3.3%" in said["Before closing, by account type"]
    assert "Mailed accounts that did not respond closed at 4.3%, responders at 2.5%" in said["Before closing, by ARS group"]
    assert "60% of mailed accounts that did not respond" in said["Account health by group"]
    assert "North closes the most, 5.0%, and fades the most, 50%" in said["Branches: closing against fading"], "a branch under 150 is not ranked"


def test_an_unusual_month_is_named_and_shown_with_and_without(tmp_path):
    _deck, said = _draw(tmp_path, _m(**OUTLIER))
    month = said["Closures by month"]
    assert "Jun'26 closed 160 accounts, far above a usual month of about 40" in month
    assert "2.0% without Jun'26" in month and "worth confirming" in month, "the reason is not known, so none is given"
    assert "without Jun'26" in said["What comes before closing"]


def test_a_client_without_the_joined_figures_gets_a_reason_and_no_slide(tmp_path):
    deck, said = _draw(tmp_path, {})
    assert len(deck.declines) == len(R.TITLES) and all("Not shown for this client" in t for t in said.values())
    for n in R.TITLES:
        assert getattr(R, n)({}, {}) == R.MISSING


def test_a_comparison_with_one_side_is_declined():
    book = [GROUPS[0], ["personal", "Personal"] + GROUPS[0][2:]]
    assert "account types" in R.before_closing_by_type({}, _m(anr_groups=book))
    assert "ARS groups" in R.before_closing_by_ars({}, _m(anr_groups=book))


def test_too_few_behaviors_are_not_a_ranking():
    few = _cells(["all"])[:2]
    assert "fewer than three" in R.before_closing({}, _m(anr_closure=few))
    assert "fewer than three" in R.who_stays({}, _m(anr_closure=few))
    assert "fewer than three" in R.before_fading({}, _m(anr_fading=few))


def test_the_headline_behavior_is_the_one_behind_the_most_closings_not_the_highest_ratio():
    rows = R.ranked(_m()["anr_closure"], high=R.RAISED)
    assert rows[0][1] == "Pays a competitor: Digital" and R.material(rows)[1] == "No deposits"


def test_a_finding_that_one_month_makes_is_not_the_headline(tmp_path):
    flips = [[*r[:7], 2.0 if r[1] != "No deposits" else 0.6] for r in OUTLIER["anr_closure_without_outlier"]]
    t = _m(**dict(OUTLIER, anr_closure_without_outlier=flips))
    rows = R.ranked(t["anr_closure"], high=R.RAISED)
    assert R.headline_row(t, rows)[1] != "No deposits" and R.headline_row(_m(), rows)[1] == "No deposits"


def test_the_tiles_say_what_they_show(tmp_path):
    """"Highest rate" is the highest rate, which is not always the highest ratio."""
    cells = _cells([g[0] for g in GROUPS]) + [["Account", "Open under 1 year", "all", 1000, 180, 18.0, 9.0, 2.0]]
    _deck, said = _draw(tmp_path, _m(anr_closure=cells), [R.before_closing])
    words = said["What comes before closing"]
    assert "Highest rate\n18.0%\nopen under 1 year" in words.replace("\x0b", "\n")
    assert "Closed: with no deposits" in words and "200\nof 2,000 accounts" in words


@pytest.mark.parametrize("vals", [(5.6, 2.0, 1.2), (0.3, 0.5, 0.8)])
def test_the_ratio_bars_draw_above_and_below_one(tmp_path, vals):
    out = CR.ratio_bars([[f"b{v}", v, f"{v}x"] for v in vals], tmp_path / "a.png")
    assert os.path.getsize(out) > 0


# ---- building it

def _pack(*lenses):
    return {"client_id": "9999", "client_name": "Example CU", "period": "2026.11", "data_month": "2026-10",
            "lenses": {k: {} for k in lenses}, "metrics": {}, "warnings": []}


def test_only_this_deck_can_be_skipped_and_the_log_says_so(tmp_path, monkeypatch):
    def nothing(pack, key, out_dir, chapters=None, art="art"):
        raise G.NothingToDraw("every slide was declined")
    monkeypatch.setattr(ti_build, "draw_deck", nothing)
    out, _hidden, said, failed = ti_build._draw_apart(_pack("ars"), cut.RETENTION, tmp_path)
    assert out is None and failed is None and "Attrition & Retention deck not built: every slide was declined" in said
    out, _hidden, said, failed = ti_build._draw_apart(_pack("ars"), "ars", tmp_path)
    assert failed and "NothingToDraw" in failed[0]


def test_a_failed_chart_in_it_still_stops_the_build(tmp_path, monkeypatch):
    def broken(pack, key, out_dir, chapters=None, art="art"):
        raise SystemExit("a chart failed")
    monkeypatch.setattr(ti_build, "draw_deck", broken)
    _out, _hidden, _said, failed = ti_build._draw_apart(_pack("ars"), cut.RETENTION, tmp_path)
    assert failed and "a chart failed" in failed[0]


# ---- the moved slides

def test_groups_the_outcome_defines_are_not_compared():
    from ti.deck import attrition_inline as I
    row = lambda k, lab, rate: [k, lab, 100, 5, 5.0, 100.0, rate]
    al = [row("all", "All accounts", 7.0), row("closed", "Closed accounts", 208.6), row("still_open", "Still open", 0.0),
          row("recently_inactive", "Recently inactive", 34.0), row("declining", "Declining, still spending", 1.6),
          row("ics", "ICS accounts", 13.2), row("ics_dm", "ICS direct mail", 13.2), row("personal", "Personal", 6.9)]
    assert [r[0] for r in I._named_groups(al)] == ["ics", "personal"]


def test_a_first_year_band_gets_no_warning_tile():
    from ti.deck import attrition_slides as A
    tiles = []
    h = {"slide": lambda *_a: (None, 1.8), "table": lambda *_a, **_k: None, "text": lambda *_a, **_k: None,
         "rail": lambda _s, items, **_k: tiles.extend(items)}
    row = [[0, 100, 10.0, 1000, 50.0]]
    A.months_of_warning(h, {"life_decline": row, "life_control": row, "life_divergence_month": 12,
                            "life_divergence_by_tenure": [["month 7", 51, 1], ["1-3 yr", 2045, 12], ["3-5 yr", 1961, 11]]})
    assert [t[0] for t in tiles] == ["Card spend", "1-3 yr", "3-5 yr"]


def test_a_group_that_is_the_whole_book_is_not_a_column(tmp_path):
    """A credit union with no business accounts: "Personal" would repeat "All accounts" figure for figure."""
    book = [["all", "All accounts", 10000, 360, 3.6, 8000, 3600, 45.0, 4400, 1600, 800, 300, 900],
            ["personal", "Personal", 10000, 360, 3.6, 8000, 3600, 45.0, 4400, 1600, 800, 300, 900],
            ["ics", "ICS", 2000, 110, 5.5, 1900, 800, 42.1, 1100, 400, 250, 100, 50],
            ["not_ics", "Not ICS", 8000, 250, 3.1, 6100, 2800, 45.9, 3300, 1200, 550, 200, 850]]
    _deck, said = _draw(tmp_path, _m(anr_groups=book, anr_closure=_cells([g[0] for g in book])), [R.before_closing_by_type])
    text = "\n".join(said.values())
    assert "All accounts" in text and "ICS" in text and "Personal" not in text


def test_the_branch_headline_names_branches_and_no_branch_at_zero_is_the_benchmark():
    from ti.deck import headlines
    m = {"attrition_rate": 5.3, "attrition_branch_worst": ["180", 8.6, 1763], "attrition_branch_best": ["170", 0.0, 747]}
    assert headlines.attrition_branch(m)[0] == "Branch 180 runs 8.6% attrition; the book runs 5.3%"
    assert headlines.attrition_branch(m)[1].startswith("3.3 points above the book")
    m["attrition_branch_best"] = ["Main Street", 2.1, 747]
    assert headlines.attrition_branch(m)[0] == "Main Street keeps attrition to 2.1%; Branch 180 runs 8.6%"


@pytest.mark.parametrize("tier, head", [
    ((190, 6.65, 2.28), "6.7% of accounts paying digital competitors closed, 2.9% of the rest"),
    ((90, 3.1, 1.05), "Paying a competitor made no difference: 3.0% closed, 3.0% of the rest"),
    ((7, 6.65, 2.28), "Paying a competitor made no difference: 3.0% closed, 3.0% of the rest")])      # under 10 closures
def test_no_difference_is_not_told_as_a_finding(tmp_path, tier, head):
    from ti.deck import txn_layers as L
    row = lambda to, n, closed, pct, rest, rr: {"exposed_to": to, "exposed": n, "closed": closed, "closure_pct": pct, "unexposed": 100000,  # noqa: E731
                                                "unexposed_closure_pct": rest, "relative_risk": rr}
    closed, pct, rr = tier
    at = [row("ANY depository competitor", 19000, 576, 2.98, 3.0, 0.99), row("Digital", 2857, closed, pct, 2.91, rr)]
    _deck, said = _draw(tmp_path, {"cl_attrition": at, "cl_base": {"accounts": 120000}}, [lambda h, t: L.layers_attrition(h, t, 120000)])
    assert head in "\n".join(said.values())


def test_the_accounts_compared_say_not_closed_not_open(tmp_path):
    """1100 (2026.11): a reader took "open on April 30" for the status Open and expected about 150k, not
    186,639. The count is every account with no close date by then, whatever its status or balance."""
    _deck, said = _draw(tmp_path, _m(), [R.closures_by_month])
    words = said["Closures by month"].replace("\x0b", "\n")
    assert "Accounts compared\n10,000\nnot closed on" in words and "open on" not in words
    assert "whatever its status or balance" in words


def test_with_a_book_rule_the_footnote_names_it(tmp_path):
    """When the client's config sets which accounts count (ti/book.py), slide 4 says so instead of "whatever
    its status or balance"."""
    rule = {"rule": {"BookStatusCodes": ["ACT"], "BookProductCodes": ["CK01"], "BookActiveMonths": 12},
            "rows": 20, "kept": 12, "left_out": 8, "open_kept": 10}
    _deck, said = _draw(tmp_path, _m(book=rule), [R.closures_by_month])
    words = said["Closures by month"]
    assert "Open accounts counted: status ACT, products CK01, a balance or card use in 12 months" in words
    assert "whatever its status or balance" not in words
