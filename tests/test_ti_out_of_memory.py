"""Running out of memory is said as that, never as a bad file (client 1100, 2026-12-10).

The ODD is read from this PC's saved copy. When that read ran out of memory, the reader took it for a copy it could
not use and parsed the csv instead, which needs several times the memory; that failed too, as the pandas csv
reader's "Error tokenizing data. C error: out of memory", and Sheila showed it as the reason the build stopped.
"""
import os
import sys

import pandas as pd
import pyarrow as pa
import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in ("build", os.path.join("build", "ars_pipeline")):
    if os.path.join(REPO, p) not in sys.path:
        sys.path.insert(0, os.path.join(REPO, p))

from ti import odd  # noqa: E402
import ti_build  # noqa: E402


def _kept(tmp_path, monkeypatch):
    monkeypatch.setenv("TI_CACHE_DIR", str(tmp_path / "cache"))
    z = tmp_path / "1234_ODDD.zip"
    z.write_bytes(b"zip")
    odd._keep_raw("1234", z, pd.DataFrame({"Acct Number": ["1", "2"], "Count": [1, 2]}), "m.csv", print)
    assert odd._cached_raw("1234", z)[1] == "m.csv"
    return z


@pytest.mark.parametrize("error", [MemoryError("no room"), pa.ArrowMemoryError("no room")])
def test_running_out_of_memory_on_the_saved_copy_is_not_taken_for_no_copy(tmp_path, monkeypatch, error):
    z = _kept(tmp_path, monkeypatch)

    def short(*a, **k):
        raise error
    monkeypatch.setattr(odd.pd, "read_parquet", short)
    with pytest.raises(MemoryError):
        odd._cached_raw("1234", z)


def test_a_saved_copy_that_cannot_be_read_still_means_reading_the_zip(tmp_path, monkeypatch):
    z = _kept(tmp_path, monkeypatch)

    def broken(*a, **k):
        raise OSError("not a parquet file")
    monkeypatch.setattr(odd.pd, "read_parquet", broken)
    assert odd._cached_raw("1234", z) == (None, None)


def test_the_out_of_memory_errors_are_told_from_the_rest():
    assert ti_build.out_of_memory(MemoryError())
    assert ti_build.out_of_memory(pa.ArrowMemoryError("x"))
    assert ti_build.out_of_memory(pd.errors.ParserError("Error tokenizing data. C error: out of memory"))
    assert not ti_build.out_of_memory(pd.errors.ParserError("Error tokenizing data. C error: Expected 3 fields"))
    assert not ti_build.out_of_memory(ValueError("out of memory"))


def test_the_build_ends_on_a_plain_line_when_the_pc_runs_out_of_memory(monkeypatch, capsys):
    def short(argv=None):
        raise pd.errors.ParserError("Error tokenizing data. C error: out of memory")
    monkeypatch.setattr(ti_build, "main", short)
    assert ti_build.run([]) == 1
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert last.startswith("OUT OF MEMORY: this PC ran out of memory") and "files are not at fault" in last


def test_any_other_error_still_stops_the_build_as_before(monkeypatch):
    def bad(argv=None):
        raise ValueError("a real defect")
    monkeypatch.setattr(ti_build, "main", bad)
    with pytest.raises(ValueError, match="a real defect"):
        ti_build.run([])
