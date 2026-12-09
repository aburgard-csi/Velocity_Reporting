"""The ILS Program Analysis fee slides (build/ils_analysis, r_fees and their client_slides layout) against the analysis
team's notebook rules: business days, the EWMA over notice days, the paid-vs-returned table and its spoken line, half-up
rounding, and the exception-item window. Synthetic data only; nothing here reads a share."""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO / "build"), str(REPO / "build" / "ils_analysis")]

from ils_review import r_common as R          # noqa: E402
from ils_review import r_fees as F            # noqa: E402
from ils_review.ils_data import Loaded        # noqa: E402
from ils_review.template import Shell        # noqa: E402

ASOF = pd.Timestamp("2026-09-10")


def _za(n=4):
    ids = [str(i) for i in range(1, n + 1)]
    return pd.DataFrame({
        "acctid": ids, "accttype": ["Personal"] * (n - 1) + ["Business"], "IsPersonal": [True] * (n - 1) + [False],
        "acctstatus": ["O"] * n, "opendate": pd.to_datetime(["2020-01-01"] * n),
        "lastdepdate": pd.to_datetime(["2026-09-01"] * n), "lastupdate": [ASOF] * n,
        "Chargeoff_Account": [False] * n, "Chargeoff_Amt_365": [0.0] * n, "CollectedFees365": [100.0] * n,
        "items365": [5.0] * n, "depAmt365": [1000.0] * n, "branchname": ["Main"] * n,
    })


def _weekday_frame(fee=100.0, spike=None, paid_split=None):
    """Account 1 (Personal) has one notice every weekday from 2026-03-02 to 2026-08-31, `fee` each: no notice on a
    weekend, so a calendar-day average reads low and a notice-day average reads `fee`."""
    days = pd.bdate_range("2026-03-02", "2026-08-31")
    fees = [fee] * len(days)
    if spike is not None:
        fees[len(days) // 2] = spike
    zt = pd.DataFrame({"acctid": "1", "noticedate": days, "Items": 1, "PD": 1, "Item_Amts": 40.0,
                       "PossibleFees": fees, "CollectedFees": fees, "limit": 500.0,
                       "Last_Positive_Date": days - pd.Timedelta(days=1)})
    return Loaded(zaccounts=_za(), ztrend=zt, snapshot=ASOF.to_pydatetime(), branches=None,
                  file_date=pd.Timestamp("2026-09-11").to_pydatetime())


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


# ── rounding ────────────────────────────────────────────────────────────────────────────────────────────────────────
def test_halves_round_up_as_the_analysts_output_shows_them():
    """An exact half went to the even digit (0.125% -> 0.12%, $10.50 -> $10); the notebook's Excel output rounds
    every half up. Binary noise (1.005 is stored as 1.00499999...) does not decide the half."""
    assert F.pct_hu(1 / 800 * 100) == "0.13%"                 # 0.125%, from counts
    assert F.pct_hu(3 / 800 * 100) == "0.38%"
    assert F.pct_hu(1.005) == "1.01%"
    assert F.money_hu(10.5) == "$11" and F.money_hu(1234.005, 2) == "$1,234.01"
    assert F.money_hu(4321.5, 2) == "$4,321.50"
    assert F.pct_hu(float("nan")) == "n/a" and F.money_hu(None) == "—"


# ── collected fee trending ──────────────────────────────────────────────────────────────────────────────────────────
def test_fee_table_is_per_business_day_with_the_notebooks_columns(tmp_path):
    fr = R.Frame(_weekday_frame(fee=100.0))
    t = F.monthly_fee_table(fr, "Personal")
    assert t["headers"] == ["Month", "OD Accts", "Collected Fees", "Biz Days", "Fees / Biz Day", "Pay Rate", "Ineligible"]
    aug = [r for r in t["numbers"] if r["month"] == "2026-08"][0]
    assert aug["business_days"] == 21 and aug["fees_per_business_day"] == pytest.approx(100.0)   # not 2,100 / 31
    row = [r for r in t["rows"] if r[0] == "Aug'26"][0]
    assert row[3] == "21" and row[4] == "$100.00" and row[6] == "0.00%"


def test_fee_trending_and_not_repaid_share_one_monthly_basis(tmp_path):
    fr = R.Frame(_weekday_frame(fee=100.0))
    fee = F.monthly_fee_table(fr, "Personal")
    nr = F.not_repaid(fr, "Personal", str(tmp_path))
    assert [r[:7] for r in nr.tables["monthly"]["rows"]] == fee["rows"]


def test_the_thirty_day_line_is_an_ewma_over_notice_days_and_no_day_is_clipped(tmp_path):
    """The notebook's 01_TS_FEES: one point per notice date, ewm(span=30, adjust=False), first 38 points left out. A
    constant $100 a weekday reads $100, not the ~$71 a calendar-day average gives with the weekends filled with zero."""
    res = F.fees_daily(R.Frame(_weekday_frame(fee=100.0, spike=900.0)), "Personal", str(tmp_path))
    assert res.ok
    n = res.numbers
    assert n["day_basis"] == "notice days" and n["notice_days"] == len(pd.bdate_range("2026-03-02", "2026-08-31"))
    assert n["latest_30d_avg"] == pytest.approx(100.0, abs=1.0)
    assert n["max_day_fees"] == 900.0


def test_too_few_notice_days_for_the_warm_up_is_skipped_with_the_reason(tmp_path):
    ld = _weekday_frame()
    ld.ztrend = ld.ztrend[ld.ztrend["noticedate"] >= "2026-07-20"].reset_index(drop=True)
    res = F.fees_daily(R.Frame(ld), "Personal", str(tmp_path))
    assert res.ok is False and "too few for the 30-day average" in res.skipped


# ── paid vs returned ────────────────────────────────────────────────────────────────────────────────────────────────
def _pvr_frame(personal_returned, business_returned):
    """Personal: 100 items at $30, `personal_returned` of them returned at $10. Business: 50 items at $30,
    `business_returned` returned at $10. All in July 2026."""
    rows = []
    for acct, n, ret in (("1", 100, personal_returned), ("4", 50, business_returned)):
        for i in range(n):
            r = i < ret
            rows.append({"acctid": acct, "noticedate": pd.Timestamp("2026-07-01") + pd.Timedelta(days=i % 28),
                         "Items": 1, "PD": 0 if r else 1, "Item_Amts": 50.0 if r else 20.0,
                         "PossibleFees": 30.0, "CollectedFees": 10.0 if r else 30.0, "limit": 500.0})
    return Loaded(zaccounts=_za(), ztrend=pd.DataFrame(rows), snapshot=ASOF.to_pydatetime(), branches=None,
                  file_date=pd.Timestamp("2026-09-11").to_pydatetime())


def test_paid_vs_returned_carries_every_column_and_a_total_row(tmp_path):
    res = F.paid_vs_returned(R.Frame(_pvr_frame(10, 5)), str(tmp_path))
    t = res.tables["summary"]
    assert len(t["headers"]) == 14 and [r[0] for r in t["rows"]] == ["Personal", "Business", "Total"]
    tot = dict(zip(t["headers"], t["rows"][-1]))
    assert tot["Total Items"] == "150" and tot["Paid Items"] == "135" and tot["Returned Items"] == "15"
    assert tot["Collected Fees"] == "$4,200"                        # 135 x $30 + 15 x $10
    assert tot["% Returned Items"] == "10.00%"
    assert tot["% Returned Fees"] == f"{150 / 4200 * 100:.2f}%"     # recomputed from the sums, not averaged
    assert tot["Purchase Power x"] == "0.7"                         # $2,700 of paid items over $4,050 of paid fees


def _pct_figures(text):
    return [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)%", text)]


@pytest.mark.parametrize("p_ret,b_ret", [(10, 5), (40, 2)])
def test_the_spoken_line_states_the_slides_own_returned_shares(tmp_path, p_ret, b_ret):
    """The O17 note once said 'about a quarter of the fee dollars come from returned items' over a slide that showed
    about 5%. The line is now worded from the figures: every share it states is a cell of the slide's table, on two
    different books."""
    from ils_review import client_slides as CS
    sh, dk = _deck(tmp_path)
    cfg = _cfg(tmp_path)
    cfg.include_not_repaid = False
    CS.add_fee_trends(dk, cfg, R.Frame(_pvr_frame(p_ret, b_ret)), section="fees")
    slide = [s for s in sh.prs.slides
             if any(shp.has_text_frame and "paid vs. returned" in shp.text_frame.text for shp in s.shapes)][0]
    note = slide.notes_slide.notes_text_frame.text.split("\n")[0]
    assert note.startswith("Say first:") and "quarter" not in note
    tbl = [shp.table for shp in slide.shapes if shp.has_table][0]
    head = [c.text_frame.text for c in tbl.rows[0].cells]
    cells = {tbl.rows[i].cells[0].text_frame.text: dict(zip(head, [c.text_frame.text for c in tbl.rows[i].cells]))
             for i in range(1, len(tbl.rows))}
    stated = _pct_figures(note)
    want = [float(cells[t]["% Returned Fees"].rstrip("%")) for t in ("Personal", "Business")]
    assert stated == want
    # and the reading note beside the bars: each type's returned share of items and of fee dollars, as in the table
    body = " ".join(shp.text_frame.text for shp in slide.shapes if shp.has_text_frame)
    for t in ("Personal", "Business"):
        for col in ("% Returned Items", "% Returned Fees"):
            assert cells[t][col] in body


# ── percent not repaid ──────────────────────────────────────────────────────────────────────────────────────────────
def test_not_repaid_shows_fees_per_business_day_in_cents(tmp_path):
    res = F.not_repaid(R.Frame(_weekday_frame(fee=100.25)), "Personal", str(tmp_path))
    aug = [r for r in res.tables["monthly"]["rows"] if r[0] == "Aug'26"][0]
    assert aug[4] == "$100.25"


# ── exception items ─────────────────────────────────────────────────────────────────────────────────────────────────
def test_exception_window_is_365_days_back_from_the_newest_notice_both_ends_included(tmp_path):
    """The notebook's treemap (cell 14): zt noticedate >= newest - 365 days and <= newest. Not the data as-of date,
    and the first day counts."""
    nd = pd.to_datetime(["2025-07-31", "2025-08-01", "2026-07-15", "2026-08-01"])
    zt = pd.DataFrame({"acctid": ["1", "1", "2", "4"], "noticedate": nd, "Items": 1, "PD": 1,
                       "Item_Amts": [999.0, 10.0, 30.0, 70.0], "PossibleFees": 30.0, "CollectedFees": 30.0,
                       "limit": 500.0, "POS": [1, 1, 1, 1], "OTH": [0, 0, 0, 0]})
    fr = R.Frame(Loaded(zaccounts=_za(), ztrend=zt, snapshot=ASOF.to_pydatetime(), branches=None,
                        file_date=pd.Timestamp("2026-09-11").to_pydatetime()))
    lo, hi = F.exception_window(fr)
    assert (str(lo)[:10], str(hi)[:10]) == ("2025-08-01", "2026-08-01")
    res = F.exception_treemap(fr, "Personal", str(tmp_path))
    assert res.numbers["channels"] == [{"channel": "POS", "items": 2, "median_amount": 20.0}]   # 10 and 30; 999 is out
    assert F.exception_treemap(fr, "Business", str(tmp_path)).numbers["channels"][0]["median_amount"] == 70.0
    assert F._k(12500) == "12K" and F._k(13500) == "14K" and F._k(1499) == "1K" and F._k(999) == "999"


def test_a_third_account_type_keeps_its_own_items_on_the_dbic_medians():
    """The DBIC channel table can name a third type (Client 1245's "Private Banking"); channel_medians is asked for it by
    name and must not hand it the business accounts' items. Personal and Business still split by IsPersonal."""
    za = _za()
    za.loc[za["acctid"] == "3", "accttype"] = "Private Banking"          # IsPersonal True: counts with Personal
    nd = pd.to_datetime(["2026-07-01", "2026-07-02", "2026-07-03", "2026-07-06"])
    zt = pd.DataFrame({"acctid": ["1", "2", "3", "4"], "noticedate": nd, "Items": 1, "PD": 1,
                       "Item_Amts": [10.0, 20.0, 60.0, 90.0], "PossibleFees": 30.0, "CollectedFees": 30.0,
                       "limit": 500.0, "POS": 1})
    fr = R.Frame(Loaded(zaccounts=za, ztrend=zt, snapshot=ASOF.to_pydatetime(), branches=None,
                        file_date=pd.Timestamp("2026-09-11").to_pydatetime()))
    assert F.channel_medians(fr, "Private Banking")["medians"]["POS"] == 60.0
    assert F.channel_medians(fr, "Business")["medians"]["POS"] == 90.0
    assert F.channel_medians(fr, "Personal")["medians"]["POS"] == 20.0      # 10, 20 and the Private Banking 60
