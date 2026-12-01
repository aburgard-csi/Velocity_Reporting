"""The ILS analysis deck's account slides (eligibility, branches, Reg E, debit declines) against the analysis team's
notebook definitions ('ILS Analysis - Python Script.ipynb' and debit_decline_file.py). Synthetic data only."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(REPO / "build"), str(REPO / "build" / "ils_analysis")]

from ils_review import r_accounts as A        # noqa: E402
from ils_review import r_common as R          # noqa: E402
from ils_review.ils_data import Loaded, classify_branches  # noqa: E402

ASOF = pd.Timestamp("2026-09-10")


def _za(rows):
    """A ZAccounts frame from short row dicts; every column the account slides read has a default."""
    base = {"accttype": "Personal", "acctstatus": "O", "branch": 1, "branchname": "Alpha", "opendate": "2020-01-01",
            "lastupdate": ASOF, "lastdepdate": ASOF, "CanOverdraft": True, "RegEOptinvalue": "N", "odstatuscode": 0,
            "items365": 0.0, "PD_365": 0.0, "CollectedFees365": 0.0, "Refund_Amt_365": 0.0, "DepAmt33": 500.0,
            "DepCount33": 2.0, "depAmt365": 6000.0, "declines_365": 0.0, "ODLimit": 500.0, "AvgODLimit": 500.0,
            "Chargeoff_Account": False, "Chargeoff_Amt_365": 0.0, "IsPersonal": True}
    out = []
    for i, r in enumerate(rows):
        d = dict(base, acctid=str(i + 1))
        d.update(r)
        out.append(d)
    za = pd.DataFrame(out)
    for c in ("opendate", "lastupdate", "lastdepdate"):
        za[c] = pd.to_datetime(za[c])
    return za


def _frame(za, zt=None, dd=None):
    ld = Loaded(zaccounts=za, ztrend=zt, snapshot=ASOF.to_pydatetime(), branches=None,
                file_date=pd.Timestamp("2026-09-11").to_pydatetime(), declines=dd)
    return R.Frame(ld)


# ── eligibility (the notebook's 199_OD_BETA and 201_HU_BETA) ─────────────────────────────────────────────────────
def test_a_blank_33_day_deposit_counts_as_zero_in_the_median():
    """The notebook fills the extract's numeric columns with 0 (cell 17) before its status-code table: a blank DepAmt33
    is an account with no deposit, so three blanks and two deposits have a median of $0, not $300."""
    fr = _frame(_za([{"DepAmt33": np.nan}] * 3 + [{"DepAmt33": 200.0}, {"DepAmt33": 400.0}]))
    t = A.eligibility_tables(fr, "Personal")
    total = t["codes"]["rows"][-1]
    assert total[0] == "Total" and total[t["codes"]["headers"].index("Median 33-Day Deposits")] == "$0.00"


def test_the_status_code_table_carries_the_pay_rate():
    fr = _frame(_za([{"items365": 10.0, "PD_365": 9.0}, {"items365": 10.0, "PD_365": 7.0, "odstatuscode": 1}]))
    t = A.eligibility_tables(fr, "Personal")["codes"]
    rate = {r[0]: r[t["headers"].index("Pay Rate")] for r in t["rows"]}
    assert rate == {"0": "90%", "1": "70%", "Total": "80%"}


def test_reg_e_in_the_segment_table_counts_every_opted_in_account():
    """REGEY counts every opted-in account; REGE_OUT (which the hand-built deck heads "Reg E Opt Out") is opted in AND
    cannot overdraft, and is labelled for what it is."""
    fr = _frame(_za([{"RegEOptinvalue": "Y"}, {"RegEOptinvalue": "Y", "CanOverdraft": False},
                     {"RegEOptinvalue": "N", "CanOverdraft": False}, {"RegEOptinvalue": "N"}]))
    t = A.eligibility_tables(fr, "Personal")["segments"]
    h = t["headers"]
    assert "Reg E Opt Out" not in h and "Opted In, Cannot Overdraft" in h
    total = t["rows"][-1]
    assert total[h.index("Reg E Opt In")] == "2" and total[h.index("Opted In, Cannot Overdraft")] == "1"
    assert {"Median 33-Day Deposits", "Median 365-Day Deposits", "Pay Rate"} <= set(h)


def test_a_median_on_a_half_cent_rounds_up_as_the_analysts_tables_do():
    assert A._cents(1000.665) == 1000.67 and A._cents((1000.66 + 1000.67) / 2) == 1000.67 and A._cents(2.004) == 2.0
    assert pd.isna(A._cents(np.nan))


# ── branch classification ─────────────────────────────────────────────────────────────────────────────────────────
def test_a_large_branch_is_never_set_aside_for_its_size():
    """A branch holding most of the open accounts is a branch; the old 20% rule set the largest real branch aside on
    one bank's review while the branch rankings kept it."""
    rows = [{"branch": 1, "branchname": "Main Street", "opendate": "2026-05-01"}] * 60
    for b in range(2, 8):
        rows += [{"branch": b, "branchname": f"Town {b}", "opendate": "2026-04-01"}] * 30
    c = classify_branches(_za(rows))
    assert 1 in c.retail and not c.back_office


def test_a_code_with_accounts_but_no_openings_is_a_holding_code():
    rows = ([{"branch": 1, "branchname": "Main Street", "opendate": "2026-05-01"}] * 40
            + [{"branch": 2, "branchname": "Town Two", "opendate": "2010-01-01"}] * 40)
    c = classify_branches(_za(rows))
    assert c.retail == {1} and c.back_office == {2} and "none opened" in c.reasons[2]


def test_no_open_dates_never_sets_every_branch_aside():
    rows = [{"branch": b, "branchname": f"Town {b}", "opendate": pd.NaT} for b in (1, 2) for _ in range(30)]
    c = classify_branches(_za(rows))
    assert c.retail == {1, 2}


# ── branch summary (the notebook's TS_b_px ranks and 300_branch_report charts) ───────────────────────────────────────
def _branch_data():
    rows = []
    for b, name in ((1, "Alpha"), (2, "Bravo"), (3, "Charlie")):
        rows += [{"branch": b, "branchname": name, "RegEOptinvalue": "Y" if i < 30 else "N",
                  "items365": 4.0 if i < 10 else 0.0} for i in range(120)]
    # closed accounts with items count as users and items wherever the notebook counts every status
    rows += [{"branch": 1, "branchname": "Alpha", "acctstatus": "C", "items365": 6.0, "opendate": "2026-03-01",
              "lastupdate": "2026-04-15", "RegEOptinvalue": "Y"}] * 5
    rows += [{"branch": 4, "branchname": "Delta", "items365": 3.0}] * 20          # under 100 open accounts: not drawn
    za = _za(rows)
    ids = za.loc[za["items365"] > 0, "acctid"].tolist()
    zt = pd.DataFrame({"acctid": ids * 2, "noticedate": [pd.Timestamp("2026-08-01")] * len(ids) + [pd.Timestamp("2026-09-01")] * len(ids),
                       "Items": 1, "POS": [1] * len(ids) + [0] * len(ids), "ATM": 0})
    zt = pd.concat([zt, pd.DataFrame({"acctid": [ids[0]], "noticedate": [pd.Timestamp("2025-06-01")], "Items": 9,
                                      "POS": 9, "ATM": 0})], ignore_index=True)       # outside the 365 days: left out
    return za, zt


def test_branch_ranks_count_users_of_every_status_from_the_notices():
    za, zt = _branch_data()
    rep = A.branch_report(_frame(za, zt), "Personal")
    assert sorted(rep["chart"].index) == ["Alpha", "Bravo", "Charlie"]
    r = rep["ranks"]
    assert r.loc["Alpha", "users"] == 15 and r.loc["Bravo", "users"] == 10          # 10 open + 5 closed users at Alpha
    assert r.loc["Alpha", "items"] == 30 and r.loc["Alpha", "pos_atm_pct"] == pytest.approx(0.5)
    assert "Delta" not in r.index                                                   # under 100 active accounts
    t = A.branch_tables(_frame(za, zt), "Personal")
    assert t["items_per_user"]["headers"][2] == "NSF/OD Users" and t["pos_atm"]["headers"][-1] == "% POS / ATM"
    assert rep["chart"].loc["Alpha", "optin"] == pytest.approx(30 / 120)            # Reg E over open accounts only


def test_accounts_opened_count_every_status_and_the_new_account_rate_uses_days_open():
    za, zt = _branch_data()
    rep = A.branch_report(_frame(za, zt), "Personal")
    alpha = rep["chart"].loc["Alpha"]
    assert alpha["opened365"] == 5                     # the closed accounts opened this year still count
    assert alpha["new90"] == 5 and alpha["optin_new90"] == 1.0   # last update 45 days after opening: open 90 days or less


# ── Reg E (111_REGE, 112_REG2) ───────────────────────────────────────────────────────────────────────────────────
def test_reg_e_by_year_counts_every_status_and_the_election_rows_run_d_n_y():
    za = _za([{"RegEOptinvalue": "Y", "opendate": "2015-02-01"}, {"RegEOptinvalue": "Y", "opendate": "2015-06-01",
                                                                   "acctstatus": "C"},
              {"RegEOptinvalue": "N", "opendate": "1958-03-01"}, {"RegEOptinvalue": "D", "opendate": "2015-01-01"}])
    t = A.reg_e_tables(_frame(za), "Personal")
    yr = {r[0]: r for r in t["by_year"]["rows"]}
    assert yr["2015"][1:3] == ["3", "2"] and "<= 1960" in yr
    assert [r[0] for r in t["by_election"]["rows"]] == ["D", "N", "Y", "Total"]
    assert t["by_election"]["rows"][-1][1] == "3"      # the election table stays on open accounts


# ── debit declines (debit_decline_file.py, 230_Rege_Lim) ──────────────────────────────────────────────────────────
def test_the_decline_segmentation_follows_the_analysts_script():
    """Can overdraft, updated in 365 days, Reg E D or N, any status; the deposit averages skip a blank, as the script
    (which reads the raw file) does."""
    za = _za([{"declines_365": 3.0, "DepCount33": 4.0}, {"declines_365": 2.0, "DepCount33": np.nan, "DepAmt33": np.nan},
              {"declines_365": 8.0, "acctstatus": "C", "DepCount33": 2.0, "RegEOptinvalue": "D"},
              {"declines_365": 5.0, "RegEOptinvalue": "Y"}, {"declines_365": 5.0, "CanOverdraft": False},
              {"declines_365": 5.0, "lastupdate": "2025-01-01"}])
    d = A.debit_decline_tables(_frame(za), "Personal")
    total = d["segmentation"]["rows"][-1]
    assert d["population"] == 3 and total[1] == "3" and total[6] == "3.0"
    assert A.debit_decline_tables(_frame(za.assign(accttype="Business")), "Business")["segmentation"] is None


def test_limit_bands_run_past_2500_and_stop_at_the_matrix_maximum():
    lims = [0, 2600, 3200, 4000, 9000, np.nan]
    za = _za([{"accttype": "Business", "ODLimit": v, "AvgODLimit": 0 if v == 0 else v, "items365": 1.0} for v in lims])
    dd = pd.DataFrame({"acctid": ["2", "2", "2"], "decline_date": [ASOF - pd.Timedelta(days=3)] * 3,
                       "transaction_amount": [10.0, 10.0, 25.0]})
    fr = _frame(za, dd=dd)
    fr.max_limit = {"Business": 5000}
    t = A.debit_decline_tables(fr, "Business")["score_bands"]
    bands = {r[0]: r for r in t["rows"]}
    assert list(bands) == ["Zero Score", "2501-3000", "3001-3500", "3500+"]          # 9,000 over the cap; blank limit out
    h = t["headers"]
    assert bands["Zero Score"][h.index("Scored")] == "0" and bands["2501-3000"][h.index("Declines, Last 90 Days")] == "2"
