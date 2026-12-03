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


def _months(src, n):
    names = []
    for k in range(n):
        y, mo = 2026, 8 - k
        name = f"1100_31004_[{y}.{mo:02d}.05][07.16.16]_monthly_transactions_file.txt"
        _zip(src, name, BANNER + "".join(ROW.replace("2026-07", f"2026-{mo - 1:02d}").format(d=d, a=d) for d in range(1, 6)), (y, mo, 5, 7, 16, 16))
        names.append(name)
    return names


def test_months_are_copied_ahead_but_never_more_than_the_limit(root, monkeypatch):
    import threading
    names = _months(root / "Inputs/Txn Files/1100", 7)
    lock, held, most = threading.Lock(), set(), []
    copy, read = txn_stage.copy_out, txn_stage.loader.read_file

    def copying(cid, source, log=print):
        with lock:
            held.add(source[0])
            most.append(len(held))
        return copy(cid, source, log)

    def reading(raw, *a):
        out = read(raw, *a)
        with lock:
            held.discard(raw.name)
        return out
    monkeypatch.setattr(txn_stage, "copy_out", copying)
    monkeypatch.setattr(txn_stage.loader, "read_file", reading)
    df, rpt = txn_stage.load("1100", 12, ANCHOR, lambda *_: None)
    assert len(df) == 35 and len(rpt.files) == len(names) and not rpt.warnings
    assert rpt.files == sorted(rpt.files), "the months stay in order, however the copies finish"
    assert 1 < max(most) <= txn_stage.READ_AHEAD + 1       # the one being parsed, and those ahead of it
    assert not _files(txn_stage.staged_dir("1100"))


def test_a_month_that_cannot_be_copied_is_named_and_the_rest_are_read(root, monkeypatch):
    names = _months(root / "Inputs/Txn Files/1100", 3)
    copy = txn_stage.copy_out

    def copying(cid, source, log=print):
        if source[0] == names[1]:
            raise OSError("the share dropped")
        return copy(cid, source, log)
    monkeypatch.setattr(txn_stage, "copy_out", copying)
    df, rpt = txn_stage.load("1100", 12, ANCHOR, lambda *_: None)
    assert len(df) == 10 and [w for w in rpt.warnings if names[1] in w and "the share dropped" in w]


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
