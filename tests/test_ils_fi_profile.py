"""The financial institution profile (the analysts' slide 28) read from the FedFis profile export, synthetic data only."""
import datetime as dt
import os
import sys
import types

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "build"), os.path.join(ROOT, "build", "ils_analysis")):
    if p not in sys.path:
        sys.path.insert(0, p)

from ils_review import fi_profile as FP  # noqa: E402

HEADER = ("client_id,client_name,hq_city,hq_state,total_assets,branches,primary_regulator,fed_district,core_provider,"
          "core_product,institution_type,ils_go_live,contract_start,contract_end,ils_version,active_dda_count,"
          "personal_open_active_dda_count\n")
ROW = "7001,Harbor FCU,HARBOR CITY,tx,1234567000,12,NCUA,Dallas,Core Co,Core One,CU,2015-03-05,2014-09-26,2029-12-31,18.1,20500,15000\n"


def _cfg(folder):
    return types.SimpleNamespace(fi_profile_dir=str(folder), client_id="7001", client_name="Harbor FCU")


def test_the_newest_file_by_its_date_wins_and_the_clients_row_is_read(tmp_path):
    (tmp_path / "fi_profile 2026-06-01.csv").write_text(HEADER + ROW.replace("12,NCUA", "9,NCUA"), encoding="utf-8")
    (tmp_path / "fi_profile 2026-11-30.csv").write_text(HEADER + ROW, encoding="utf-8")
    row, path, as_of = FP.load("7001", _cfg(tmp_path))
    assert os.path.basename(path) == "fi_profile 2026-11-30.csv" and as_of == dt.date(2026, 11, 30)
    assert row["branches"] == "12"


def test_no_file_or_no_row_is_a_stated_reason_never_a_guess(tmp_path):
    row, why, _ = FP.load("7001", _cfg(tmp_path))
    assert row is None and "sql/ils_fi_profile_all_clients.sql" in why
    (tmp_path / "fi_profile 2026-11-30.csv").write_text(HEADER + ROW, encoding="utf-8")
    row, why, _ = FP.load("7002", _cfg(tmp_path))
    assert row is None and "no row" in why


def test_the_panels_read_as_the_analysts_slide_and_blanks_say_so():
    row = {k: v for k, v in zip(HEADER.strip().split(","), ROW.strip().split(","))}
    row["core_product"] = ""
    blocks = dict(FP.panels(row, dt.date(2026, 11, 23)))
    fi, core, ils = dict(blocks["Financial institution"]), dict(blocks["Core"]), dict(blocks["ILS contract"])
    assert fi["Headquarters"] == "Harbor City, TX" and fi["Asset size"] == "$1.2B" and fi["Branches"] == "12"
    assert fi["Active DDA accounts (warehouse)"] == "20,500" and fi["Federal Reserve district"] == "Dallas, TX"
    assert core["Core product"] == FP.MISSING
    assert ils["ILS go-live"] == "03/05/2015" and ils["ILS version"] == "18.1" and ils["Data analyzed through"] == "11/23/2026"


@pytest.mark.parametrize("v,out", [("1234567000", "$1.2B"), ("845000000", "$845M"), ("", FP.MISSING)])
def test_asset_size_is_short(v, out):
    assert FP.money_short(v) == out


def test_the_query_is_a_select_with_no_credentials():
    sql = open(os.path.join(ROOT, "sql", "ils_fi_profile_all_clients.sql"), encoding="utf-8").read().lower()
    assert "fed_fis" in sql and "client_setup" in sql and "where ff.client_id" not in sql
    for word in ("password", "pwd=", "private_key", "insert ", "update ", "delete "):
        assert word not in sql
