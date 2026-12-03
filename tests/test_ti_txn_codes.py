"""The transaction file held as codes (ti/transaction_intelligence/loader.py, 2026-12-02).

Accounts and descriptions are categories: every row reads the same as text would, a blank account still
reads as the text "nan" in the analyses, and no section turns the column into text row by row.
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from ti.compat import str_values
from ti.core.deposits import daily
from ti.transaction_intelligence import loader, merchant

TI = Path(__file__).resolve().parents[1] / "build" / "ars_pipeline" / "ti"
ROWS = [("B2", "SIG", "12.50", " SHAWS 1598 BOSTON MA "), ("A1", "PIN", "1,390.83", "PAYPAL *EBAY"),
        ("", "SIG", "$5.00", ""), ("B2", "SIG", "", 'H-E-B 12" PIZZA'), (" A1 ", "ACH", "7", "NA")]


def _read(tmp_path, month=9, rows=ROWS):
    p = tmp_path / f"9999_[2026.{month:02d}.03]_transactions.txt"
    p.write_text("9999|9/3/2026||1|Monthly Transaction File|6.0\n" + "".join(
        f"{month - 1}/{i + 1}/2026\t{a}\t{t}\t{m}\t5411\t{d}\tX\tY\tT\tM{i}\tI\tY\t1\n"
        for i, (a, t, m, d) in enumerate(rows)), encoding="latin-1")
    rpt = loader.LoadReport()
    return loader.read_file(p, tmp_path / "c", rpt), rpt, p


def test_accounts_and_descriptions_are_codes_that_read_as_the_text(tmp_path):
    df, _, _ = _read(tmp_path)
    for col in loader.CODED:
        assert isinstance(df[col].dtype, pd.CategoricalDtype), col
    assert df["primary_account_num"].astype(object).tolist()[:2] == ["B2", "A1"]
    assert df["primary_account_num"].iloc[4] == "A1", "spaces are stripped, and the two spellings are one account"
    assert list(df["primary_account_num"].cat.categories) == ["A1", "B2"], "in the order text sorts"
    assert df["amount"].tolist()[:3] == [12.5, 1390.83, 5.0] and np.isnan(df["amount"].iloc[3])
    assert df["merchant_name"].iloc[0] == "SHAWS 1598 BOSTON MA" and df["merchant_name"].iloc[3] == 'H-E-B 12" PIZZA'


def test_a_blank_account_still_reads_as_nan_text(tmp_path):
    df, _, _ = _read(tmp_path)
    assert df["primary_account_num"].isna().tolist() == [False, False, True, False, False]
    assert str_values(df["primary_account_num"]).tolist() == ["B2", "A1", "nan", "B2", "A1"]


def test_merchant_text_is_the_same_from_codes_as_from_text(tmp_path):
    df, _, _ = _read(tmp_path)
    plain = df["merchant_name"].astype(object)
    for fn in (merchant.merchant_text, merchant.merchant_core, merchant.merchant_key):
        assert fn(df["merchant_name"]).tolist() == fn(plain).tolist()
    assert df["merchant_key"].astype(object).tolist() == merchant.merchant_key(plain).tolist()
    assert df["merchant_key"].iloc[2] == merchant.NO_DESCRIPTION


def test_months_join_into_one_set_of_codes(tmp_path):
    a, _, _ = _read(tmp_path, 8)
    b, _, _ = _read(tmp_path, 9, [("C3", "SIG", "1", "TARGET"), ("A1", "SIG", "2", "SHAWS 1598 BOSTON MA")])
    want = pd.concat([a.astype({c: object for c in loader.CODED}), b.astype({c: object for c in loader.CODED})], ignore_index=True)
    got, rpt = loader.finish([a, b], loader.LoadReport())
    assert rpt.rows == 7 and list(got["primary_account_num"].cat.categories) == ["A1", "B2", "C3"]
    for col in want:
        x, y = want[col], got[col].astype(object) if col in loader.CODED else got[col]
        assert ((x == y) | (x.isna() & y.isna())).all(), col
    assert got.groupby("primary_account_num", observed=True)["amount"].sum().to_dict() == \
        want.groupby("primary_account_num")["amount"].sum().to_dict()


def test_the_raw_line_count_is_kept_and_a_parse_that_fell_short_is_read_again(tmp_path, monkeypatch):
    _, _, p = _read(tmp_path)
    (cached,) = (tmp_path / "c").glob("*.parquet")
    table = pq.read_table(cached)
    assert table.schema.metadata[b"rpe_lines"] == b"6"
    monkeypatch.setattr(loader, "SHORT_READ_FLOOR", 1)
    pq.write_table(table.slice(0, 2), cached)
    rpt = loader.LoadReport()
    assert len(loader.read_file(p, tmp_path / "c", rpt)) == 5 and any("short read" in w for w in rpt.warnings)


def test_a_damaged_parsed_copy_is_read_again_never_dropped(tmp_path):
    _, _, p = _read(tmp_path)
    (cached,) = (tmp_path / "c").glob("*.parquet")
    cached.write_bytes(b"PAR1 cut off")
    rpt = loader.LoadReport()
    assert len(loader.read_file(p, tmp_path / "c", rpt)) == 5 and any("could not be read" in w for w in rpt.warnings)


def test_the_deposit_join_keys_codes_as_it_keyed_text(tmp_path):
    df, _, _ = _read(tmp_path)
    codes, names = daily._keyed(df["primary_account_num"])
    old, was = daily._keyed(df["primary_account_num"].astype(object))
    assert codes.tolist() == old.tolist() and list(names) == list(was)


def test_no_analysis_turns_the_columns_into_text_row_by_row():
    rx = re.compile(r'\["(primary_account_num|merchant_name|merchant_key|mcc_code|transaction_type)"\]\.astype\(str\)')
    assert not [f.name for f in TI.rglob("*.py") if rx.search(f.read_text(encoding="utf-8"))]
