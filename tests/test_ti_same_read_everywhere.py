"""A client's files are read the same on every PC: NUL characters are blanks, a copy another pandas made is not used, and
a build with other libraries than the released ones stops (1100 on a second PC, 2026-12-03)."""
import json

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

import build_month as BM
from ti import libraries, odd
from ti.transaction_intelligence import loader

HEAD = "Acct Number,Prod Code,Stat Code,Branch,Oct26 Mail,Oct26 PIN $\n"


def _csv(tmp_path, name, blank):
    p = tmp_path / name
    p.write_bytes(("made by,x\n\n" + HEAD + f"1,A,O,Main,{blank},{blank}\n2,A,O,Main,NU 5+,4.5\n3,A,C,{blank},{blank},0\n")
                  .encode("utf-8-sig"))
    return p


def test_a_nul_in_the_odd_is_a_blank(tmp_path):
    with_nul, without = (odd.read_raw(_csv(tmp_path, n, b)) for n, b in (("nul.csv", "\0"), ("blank.csv", "")))
    pd.testing.assert_frame_equal(with_nul, without)
    assert with_nul["Oct26 Mail"].isna().tolist() == [True, False, True]
    assert with_nul["Oct26 PIN $"].dtype == float


def test_the_csv_reader_is_never_shown_a_nul(tmp_path, monkeypatch):
    """A pandas that keeps a NUL cannot be installed beside the released one, so what it would be handed is checked."""
    seen = []
    monkeypatch.setattr(odd.pd, "read_csv", lambda fh, **k: seen.append(fh.read()) or pd.DataFrame({"a": [1]}))
    odd.read_raw(_csv(tmp_path, "nul.csv", "\0"))
    assert seen[0] and b"\0" not in seen[0]


def test_a_block_of_only_nuls_does_not_end_the_file(tmp_path):
    p = tmp_path / "x.csv"
    p.write_bytes(b"a" + b"\0" * 5000 + b"b")
    raw, into = odd._NoNul(p), bytearray(1000)
    got = b""
    while n := raw.readinto(into):
        got += bytes(into[:n])
    raw.close()
    assert got == b"ab"


def test_an_odd_copy_made_by_another_pandas_is_not_used(tmp_path, monkeypatch):
    monkeypatch.setenv("TI_CACHE_DIR", str(tmp_path / "cache"))
    z = tmp_path / "1234_ODDD.zip"
    z.write_bytes(b"zip")
    raw = odd.read_raw(_csv(tmp_path, "nul.csv", "\0"))
    odd._keep_raw("1234", z, raw, "m.csv", print)
    assert odd._cached_raw("1234", z)[1] == "m.csv"
    monkeypatch.setattr(odd.pd, "__version__", "9.9.9")
    assert odd._cached_raw("1234", z) == (None, None)


def _month(tmp_path):
    raw = tmp_path / "1234_monthly_transactions_[2026.11.01].txt"
    raw.write_text("".join(f"10/0{d}/2026\tacct{d}\tSIG\t5.00\t\tSHOP {d}\t\tt\tt\t0429\tN\tPWTH\n" for d in range(1, 8)))
    loader.read_file(raw, tmp_path / "c", loader.LoadReport())
    return raw, next((tmp_path / "c").glob("*.parquet"))


def test_a_field_that_is_the_same_on_every_row_survives_the_saved_month(tmp_path):
    raw, cached = _month(tmp_path)
    rpt = loader.LoadReport()
    assert set(loader.read_parsed(cached, raw.name, rpt)["merchant_id"]) == {"0429"} and rpt.cached == 1


def test_a_saved_month_made_by_another_pandas_is_read_again(tmp_path):
    raw, cached = _month(tmp_path)
    table = pq.read_table(cached)
    meta = dict(table.schema.metadata)
    meta[b"pandas"] = json.dumps({**json.loads(meta[b"pandas"]), "pandas_version": "9.9.9"}).encode()
    pq.write_table(table.replace_schema_metadata(meta), cached)
    rpt = loader.LoadReport()
    assert loader.read_parsed(cached, raw.name, rpt) is None and not cached.exists()
    assert "9.9.9" in rpt.warnings[0]


def test_a_saved_field_that_is_not_text_is_read_again_not_blanked(tmp_path):
    raw, cached = _month(tmp_path)
    table = pq.read_table(cached)
    at = table.schema.get_field_index("merchant_id")
    number = table.set_column(at, "merchant_id", pa.array([429] * len(table)))
    pq.write_table(number.replace_schema_metadata(table.schema.metadata), cached)
    rpt = loader.LoadReport()
    frame = loader.read_file(raw, cached.parent, rpt)
    assert set(frame["merchant_id"]) == {"0429"}
    assert any("merchant_id" in w for w in rpt.warnings)


def test_the_build_stops_on_other_libraries(tmp_path):
    said = []
    libraries.require(said.append)                                  # the suite runs on the released versions
    assert "pandas " + pd.__version__ in said[0]
    other = tmp_path / "requirements.txt"
    other.write_text("# pandas==0.0.1\npandas==1.2.3\nnumpy==" + libraries.in_use()["numpy"] + "\n")
    with pytest.raises(SystemExit, match="pandas .*not 1.2.3"):
        libraries.require(said.append, other)


def test_every_reader_is_pinned():
    assert set(libraries.pinned()) == set(libraries.READERS)


def test_a_build_step_does_not_use_a_persons_own_libraries():
    assert BM._CHILD_ENV["PYTHONNOUSERSITE"] == "1"
