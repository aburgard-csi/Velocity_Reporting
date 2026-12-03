"""Every behavior joined per account to closing and to fading (ti/transaction_intelligence/attrition_behaviors.py)."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ti.txn_sections as T  # noqa: E402
from ti.context import Ctx  # noqa: E402
from ti.core.periods import Month  # noqa: E402
from ti.transaction_intelligence import attrition_behaviors as AB, financial_services as F, merchants as M  # noqa: E402
from test_ti_competition_layers import RECORD, make_book  # noqa: E402

END, MID = pd.Timestamp("2026-10-31"), pd.Timestamp("2026-04-30")
#        account  type   date          amount   description                  what it is there for
ROWS = [("P1", "SIG", "2026-03-05", -100.0, "OBP* MAPLE LEAF FCU"),        # pays a local credit union before the split
        ("P1", "SIG", "2026-03-06", -100.0, "CORNER GROCER"),
        ("P2", "SIG", "2026-03-07", -300.0, "CORNER GROCER"),              # pays the bank only AFTER the split
        ("P2", "SIG", "2026-06-10", -900.0, "RIVERBEND BANK #12"),
        ("P3", "ACH", "2026-03-08", -250.0, "ROCKET MORTGAGE LOAN"),       # no card, pays a lender by ACH
        ("B1", "PIN", "2026-02-10", -400.0, "MAPLE LEAF FCU"),             # a business account: the layers leave it out
        ("P5", "SIG", "2026-03-09", -75.0, "CORNER GROCER")]               # closed before the split
TAGS = [m.strftime("%b%y") for m in pd.date_range("2025-11-01", periods=12, freq="MS")]


def _frame():
    f = pd.DataFrame({"Acct Number": ["P1", "P2", "P3", "P4", "P5", "P6", "B1"],
                      "Date Opened": ["2010-01-01", "2024-06-01", "2015-01-01", "2026-03-15", "2012-01-01", "2026-06-01", "2018-01-01"],
                      "Date Closed": [None, "2026-07-10", None, None, "2026-04-10", None, "2026-08-02"],
                      "Branch": [3, 3, 4, 4, 3, 3, 4], "Business?": ["No"] * 6 + ["Yes"], "Debit?": ["Yes"] * 7})
    for t in TAGS:
        f[f"{t} Spend"], f[f"{t} Swipes"] = 100.0, 5
    f.loc[f["Acct Number"] == "P3", [f"{t} Spend" for t in TAGS[-3:]]] = 0.0        # spend stops in the last three months
    f["Dec25 Mail"] = ["NU", "NU", None, None, None, None, None]
    f["Dec25 Resp"] = ["NU 5+", None, None, None, None, None, None]
    f["Jun26 Mail"] = [None, None, "NU", None, None, None, None]                    # mailed after the split
    f["Apr26 Reg E Code"] = "Y"
    f["Jan26 OD Limit"], f["Apr26 OD Limit"] = [500, 500, 0, 0, 0, 0, 0], 0         # withdrawn before closing
    return f


class _Lenses:
    key_column = "Acct Number"
    groups = {"responders": ["P1"], "mailed_nonresp": ["P2"], "not_mailed": ["P3"], "personal": ["P1", "P2", "P3"], "business": ["B1"], "ics": ["P2"]}
    masks = groups

    def names(self):
        return list(self.groups)

    def ids(self, name):
        return pd.Index(self.groups[name])


@pytest.fixture
def ctx(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "reference_dir", lambda: tmp_path)
    monkeypatch.setattr(T, "market_dir", lambda: tmp_path)
    monkeypatch.setattr(T, "_BOOKS", {})
    import ti.core.filed.join as J
    import ti.core.market.institutions as I
    monkeypatch.setattr(J, "require_cache", lambda cache: None)
    monkeypatch.setattr(I, "load_book", lambda cache: make_book())
    (tmp_path / "9999.json").write_text(json.dumps(RECORD), encoding="utf-8")
    df = pd.DataFrame(ROWS, columns=["primary_account_num", "transaction_type", "transaction_date", "amount", "merchant_name"])
    df["transaction_date"] = pd.to_datetime(df["transaction_date"])
    df["amount"], df["mcc_code"], df["merchant_key"] = df["amount"].abs(), "5411", df["merchant_name"]
    frame = _frame()
    c = Ctx(frame, {"FedDistrict": "11", "BranchMapping": {"3": "Riverside", "4": "Oak Park"}}, None, None, client_id="9999")
    c.txn, c.anchor_ts, c.anchor, c.lenses = df, END, Month(2026, 10), _Lenses()
    c.subsets = SimpleNamespace(eligible=frame)
    months = pd.date_range("2025-11-01", periods=6, freq="MS")
    c.config["_deposit_monthly"] = pd.DataFrame([{"acct": a, "date": m, "dep_amount": v} for a, early, late in
                                                 (("P1", 1000.0, 1000.0), ("P2", 1000.0, 200.0)) for i, m in enumerate(months)
                                                 for v in [early if i < 3 else late]])
    spec = F.load_patterns(T.dictionaries.folder(), {})
    c.shared["fin_rows"] = F.classify_rows(df, spec)
    monkeypatch.setattr("ti.odd_sections._deposits", lambda _c: None)
    return c


@pytest.fixture
def table(ctx):
    T.competition_layers(ctx)
    out = T.attrition_behaviors(ctx)
    return ctx.shared["account_table"], out


def test_the_cohort_is_the_accounts_open_at_the_split(table):
    acc, out = table
    assert set(acc.index[acc["in_cohort"]]) == {"P1", "P2", "P3", "P4", "B1"}, "not one closed before it or opened after it"
    assert set(acc.index[acc["closed_after"]]) == {"P2", "B1"}
    assert out["anr_cohort"]["accounts"] == 5 and out["anr_cohort"]["closed"] == 2
    assert out["anr_scope"]["split"] == "2026-04-30"


def test_behaviors_are_read_before_the_split_only(table):
    acc, _ = table
    assert acc["pays_competitor"].to_dict() == {"P1": True, "P2": False, "P3": False, "P4": False, "P5": False, "P6": False, "B1": True}
    assert acc.at["P2", "card_dollars"] == 300.0 and acc.at["P1", "card_dollars"] == 200.0


def test_business_accounts_are_matched_the_same_way(table):
    acc, _ = table
    assert acc.at["B1", "pays_competitor"] and acc.at["B1", "competitor_heavy"] and acc.at["B1", "pin_share"] == 1.0
    assert acc.at["B1", "competitor_distance"] == acc.at["P1", "competitor_distance"] == "0-5 mi"


def test_products_count_on_every_rail_and_card_use_only_on_the_card(table):
    acc, _ = table
    assert acc.at["P3", "leakage"] and not acc.at["P3", "card_active"]
    assert acc.filter(like="fs::").loc["P3"].any() and not acc.filter(like="fs::").loc["P4"].any()


def test_the_groups_are_as_of_the_split(table):
    acc, _ = table
    assert acc["ars_group"].to_dict() == {"P1": AB.RESPONDED, "P2": AB.NO_RESPONSE, "P3": AB.NOT_MAILED, "P4": AB.NOT_MAILED,
                                          "P5": AB.NOT_MAILED, "P6": AB.NOT_MAILED, "B1": AB.NOT_MAILED}
    assert acc["ics"].sum() == 1 and [k for k, _l, _m in AB.groups(acc)] == [
        "all", "personal", "business", "responders", "mailed_nonresp", "not_mailed", "ics", "not_ics"]


def test_the_overdraft_limit_is_read_three_months_early(table):
    acc, _ = table
    assert acc["od_limit"].sum() == 2 and acc.attrs["od_month"] == "Jan26"
    assert not acc.at["P4", "od_measurable"], "opened after that month: it could not have had one"


def test_deposits_before_the_split(table):
    acc, out = table
    assert acc["deposits_before"].sum() == 2 and acc.at["P2", "deposit_ratio"] == pytest.approx(0.2)
    has = {lab: m for _f, lab, m, _c in AB.catalog(acc)}
    assert list(acc.index[has["Deposits slowing (last 3 months under 80% of the prior 3)"]]) == ["P2"]
    assert not any("direct deposit" in lab.lower() or "signal" in lab.lower() for lab in has)


def test_health_is_read_at_the_end_and_ties_to_the_retention_figures(table):
    acc, _ = table
    assert acc.at["P1", "health"] == "Active" and acc.at["P3", "at_risk"] and not acc.at["P1", "at_risk"]


def test_every_table_names_its_columns(table):
    _, out = table
    for k, rows in out.items():
        if isinstance(rows, list) and not k.endswith("_columns"):
            assert all(len(r) == len(out[k + "_columns"]) for r in rows), k
    json.dumps(out)


def test_without_the_layers_it_says_so(ctx):
    assert T.attrition_behaviors(ctx) == {} and "Competition layers did not run" in ctx.warnings[-1]


def test_without_card_rows_before_the_split_it_says_so(ctx):
    ctx.txn["transaction_date"] = pd.Timestamp("2026-08-01")
    T.competition_layers(ctx)
    assert T.attrition_behaviors(ctx) == {} and "no card rows before 2026-04-30" in ctx.warnings[-1]


# ---- the rates

def _row(n_with, hit_with, n_without, hit_without):
    has = np.r_[np.ones(n_with, bool), np.zeros(n_without, bool)]
    outcome = np.r_[np.arange(n_with) < hit_with, np.arange(n_without) < hit_without]
    every = np.ones(len(has), bool)
    return AB.compare([("f", "b", has, every)], [("all", "All accounts", every)], outcome, every)[0]


def test_a_ratio_needs_ten_closures_on_both_sides_and_a_rate_fifty_accounts():
    assert _row(200, 20, 1000, 50) == ["f", "b", "all", 200, 20, 10.0, 5.0, 2.0]
    assert _row(200, 9, 1000, 50)[5:] == [4.5, 5.0, None]
    assert _row(200, 20, 1000, 9)[7] is None
    assert _row(49, 20, 1000, 50)[5:] == [None, 5.0, None]


def test_a_month_far_above_the_median_is_shown_with_and_without():
    per_month = {5: 20, 6: 60, 7: 20, 8: 20, 9: 20, 10: 20}
    closed = [pd.Timestamp(2026, m, 15) for m, n in per_month.items() for _ in range(n)] + [pd.NaT] * 1840
    acc = pd.DataFrame({"closed": pd.to_datetime(pd.Series(closed))})
    acc["closed_after"], acc["card_active"], acc["is_business"] = acc["closed"].notna(), True, False
    rows, batch = AB.closures_by_month(acc, MID)
    assert [str(p) for p in batch] == ["2026-06"] and rows[1][:2] == ["2026-06", 60] and rows[1][-1] == 3.0


def test_the_list_holds_the_cohort_and_both_outcomes(table, tmp_path):
    acc, _ = table
    got = pd.read_csv(AB.write_list(acc, tmp_path / "lists"))
    assert len(got) == 5 and {"closed_after", "at_risk", "pays_competitor", "ars_group"} <= set(got)
