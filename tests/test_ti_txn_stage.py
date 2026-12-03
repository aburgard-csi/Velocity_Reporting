"""Reading the zipped transaction files once (build/ars_pipeline/ti/txn_stage.py).

Only files inside the window are copied out; a second build copies nothing (the share is read
once per file); the copy carries the zip entry's own date, so the parsed copy's key is stable;
the raw text goes once it is parsed; a month that leaves the window leaves the cache; the share
copy is never touched.
"""
import zipfile

import pandas as pd
import pytest

from ti import txn_stage

BANNER = "Monthly Transaction File|1100|2026-08-05\n"
ROW = "2026-07-{d:02d}\tACCT{a}\tSIG\t-12.50\tSTORE {a}\t5411\tM1\tY\t\t\t\t\n"


def _zip(folder, name, body, when=(2026, 8, 5, 7, 16, 16)):
    z = folder / f"{name}.zip"
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr(zipfile.ZipInfo(name, date_time=when), body)
    return z


@pytest.fixture
def root(tmp_path, monkeypatch):
    for d in ("Inputs/Txn Files/1100", "Outputs", "Build Artifacts"):
        (tmp_path / d).mkdir(parents=True)
    monkeypatch.setenv("RPE_DATA_ROOT", str(tmp_path))
    monkeypatch.setenv("TI_CACHE_DIR", str(tmp_path / "cache"))
    return tmp_path


NAME = "1100_31004_[2026.08.05][07.16.16]_monthly_transactions_file.txt"
ANCHOR = pd.Timestamp("2026-07-31")


def _files(folder):
    return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []


def test_only_the_window_is_read_once_and_the_raw_text_is_let_go(root):
    src = root / "Inputs/Txn Files/1100"
    body = BANNER + "".join(ROW.format(d=d, a=d) for d in range(1, 6))
    _zip(src, NAME, body)
    _zip(src, "1100_31004_[2025.01.05][07.16.16]_monthly_transactions_file.txt", body, (2025, 1, 5, 0, 0, 0))
    _zip(src, "1100_ILSDeposits_2026.08.txt", body)
    said = []
    first, rpt = txn_stage.load("1100", 12, ANCHOR, said.append)
    assert len(first) == 5 and rpt.files == [NAME] and (rpt.read, rpt.cached) == (1, 0)
    assert len(said) == 1 and "staged" in said[0]
    assert _files(txn_stage.staged_dir("1100")) == [], "the parsed copy is kept, the raw text is not"
    (parsed,) = _files(txn_stage.parquet_dir("1100"))
    assert str(int(pd.Timestamp("2026-08-05 07:16:16").to_pydatetime().timestamp())) in parsed, "keyed on the entry's date"
    again, rpt = txn_stage.load("1100", 12, ANCHOR, said.append)
    assert len(said) == 1, "a second build reads nothing from the share"
    assert (rpt.read, rpt.cached) == (0, 1) and again.equals(first)
    assert _files(src)[0].endswith(".zip"), "the share copy is untouched"


def test_a_month_that_leaves_the_window_leaves_the_cache_and_a_newer_one_stays(root):
    src = root / "Inputs/Txn Files/1100"
    for month in (6, 7, 8):
        _zip(src, f"1100_[2026.{month:02d}.05]_transactions.txt", BANNER + ROW.format(d=1, a=1), (2026, month, 5, 0, 0, 0))
    held = lambda: [n[6:13] for n in _files(txn_stage.parquet_dir("1100"))]
    txn_stage.load("1100", 2, ANCHOR, lambda _m: None)
    assert held() == ["2026.07", "2026.08"]
    txn_stage.load("1100", 2, pd.Timestamp("2026-06-30"), lambda _m: None)      # last cycle built again
    assert held() == ["2026.06", "2026.07", "2026.08"]
    txn_stage.load("1100", 1, ANCHOR, lambda _m: None)
    assert held() == ["2026.08"]


def test_a_share_that_lists_nothing_does_not_empty_the_cache(root, monkeypatch):
    _zip(root / "Inputs/Txn Files/1100", NAME, BANNER + ROW.format(d=1, a=1))
    txn_stage.load("1100", 12, ANCHOR, lambda _m: None)
    monkeypatch.setattr(txn_stage, "_sources", lambda cid: [])
    frame, rpt = txn_stage.load("1100", 12, ANCHOR, lambda _m: None)
    assert frame.empty and any("no transaction files" in w for w in rpt.warnings)
    assert len(_files(txn_stage.parquet_dir("1100"))) == 1


def test_a_short_read_is_not_kept_and_its_raw_file_stays(root, monkeypatch):
    from ti.transaction_intelligence import loader
    _zip(root / "Inputs/Txn Files/1100", NAME, BANNER + ROW.format(d=1, a=1))
    monkeypatch.setattr(loader, "is_short", lambda *a: True)
    _, rpt = txn_stage.load("1100", 12, ANCHOR, lambda _m: None)
    assert rpt.short == [NAME] and any("READ SHORT" in w for w in rpt.warnings)
    assert _files(txn_stage.parquet_dir("1100")) == [] and _files(txn_stage.staged_dir("1100")) == [NAME]
