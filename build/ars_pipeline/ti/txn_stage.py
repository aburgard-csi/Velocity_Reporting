"""
txn_stage.py — the client's transaction files, where v5's loader can read them.

RPE keeps each monthly transaction file zipped, one per zip, in `Inputs/Txn Files/<id>/` on the
share (a few the share refuses to hold zipped sit there raw; `rpe_env.txn_files` lists both). v5's
loader (`ti/transaction_intelligence/loader.py`, unchanged) reads plain files from a folder and
caches each as parquet keyed on the file's name, modified time and size.

So the files inside the window are copied out ONCE into a local staging folder, each given the
zip entry's own date as its modified time. The cache keys are then the same on every build: the
share (about 3 MB/s) is read once per new file, and every later build reads the local parquet.
Files that fall out of the window are removed from staging; the share copy is never touched.

A file whose name does not say what it is (`<id>_velmtf.txt`, `<id>_combined - 0126.csv`, a zip member with
no extension) is judged by its contents: the export's own banner line names the file type and the day it
was made, as `scripts/land_txn_files.py` reads it. It is staged under its name plus what the loader's rules
look for, so the loader finds it as any other. 80 of the 591 files on hand were left out before (2026-12-02).

The staging and cache root is `TI_CACHE_DIR`, else `%LOCALAPPDATA%/RPE/ti_cache` (the folder
the launcher already unpacks into), else `~/.rpe/ti_cache`. It is a CACHE kept between builds,
not build scratch, so it is never in the temp folder (tests/test_temp_cleanup.py).
"""
import hashlib
import os
import re
import shutil
import time
import zipfile
from pathlib import Path

import pandas as pd

from ti.transaction_intelligence import loader


def cache_root() -> Path:
    import local_cache
    return local_cache.ti_cache_root()


def staged_dir(client_id) -> Path:
    return cache_root() / "txn_raw" / str(client_id)


def parquet_dir(client_id) -> Path:
    return cache_root() / "txn_parquet" / str(client_id)


def _is_txn_name(name: str) -> bool:
    """v5's own file rule (loader.discover): a .txt / .csv named like a transaction file."""
    p = Path(name)
    return (p.suffix.lower() in (".txt", ".csv") and bool(loader.TXN_NAME_RE.search(p.name))
            and not loader.NOT_TXN_RE.search(p.name) and not p.name.startswith("~$"))


HEAD_BYTES = 65_536
# 1156|11/4/2026 10:51:29 AM|October 2026|3548|Monthly Transaction File|6.0.8.0
BANNER_RX = re.compile(r"^(\d{3,5})\|\s*([^|]*)\|[^|]*\|[^|]*\|([^|]+)\|")
NOT_TEXT = (".xlsx", ".xls", ".zip", ".pdf", ".docx")


def _banner(head: bytes):
    """(the day the export was made or None, the file type it names) from its first line, or None."""
    m = BANNER_RX.match(head.decode("utf-8-sig", "replace").split("\n", 1)[0])
    if not m:
        return None
    made = pd.to_datetime(m.group(2).strip(), errors="coerce")
    return (None if pd.isna(made) else made.normalize()), m.group(3).strip()


def _row_month(head: bytes):
    """The month of the first rows that read as card transactions (a date, an account, a rail, an amount), or None."""
    lines = head.decode("latin-1").split("\n")[:-1]
    found = []
    for ln in lines[:500]:
        cells = [c.strip() for c in ln.split(max("\t|,", key=ln.count))]
        if len(cells) < 6 or cells[2].upper() not in ("PIN", "SIG", "ACH", "CHK"):
            continue
        day = pd.to_datetime(cells[0], errors="coerce")
        if pd.notna(day) and loader.to_amount(pd.Series([cells[3]])).notna().all():
            found.append(day.to_period("M"))
    return max(set(found), key=found.count) if len(found) >= 5 else None


def identify(name: str, outer: str, head: bytes):
    """(the name to stage the file under, None), or (None, why it is not read).

    For a file the loader's name rule does not take. `outer` is the zip's own name, which can carry the date
    the member inside lost."""
    p = Path(name)
    if loader.NOT_TXN_RE.search(p.name):
        return None, "a deposits extract"
    if p.suffix.lower() in NOT_TEXT or head[:2] == b"PK":
        return None, f"a {p.suffix.lower() or 'zip'} file, not text"
    banner = _banner(head)
    month = None
    if banner:
        low = banner[1].lower()
        if "tran" not in low or "master" in low or "account data" in low:
            return None, f"its first line says it is a {banner[1]}"
    else:
        month = _row_month(head)
        if month is None:
            return None, "no transaction rows at the top of the file"
    made = loader.file_date(p) or loader.file_date(Path(outer)) or (banner and banner[0])
    if not made and month is not None:
        made = (month + 1).to_timestamp()
    if not made:
        return None, "no date in its name or its first line"
    stem = p.name[:-len(p.suffix)] if p.suffix.lower() in (".txt", ".csv") else p.name
    if not loader.TXN_NAME_RE.search(stem):
        stem += "_transactions"
    if loader.file_date(Path(stem + ".txt")) != made:
        stem += f"_[{made:%Y.%m.%d}]"
    return stem + (p.suffix.lower() if p.suffix.lower() in (".txt", ".csv") else ".txt"), None


def in_window(name: str, months: int, anchor) -> bool:
    """v5's window (loader.discover): a file dated in month M carries month M-1's data."""
    d = loader.file_date(Path(name))
    if d is None:
        return False
    if anchor is None:
        return True
    hi = anchor.year * 12 + anchor.month
    return hi - (months - 1) <= d.year * 12 + d.month - 1 <= hi


def _sources(client_id):
    """[(original file name, size, mtime epoch, opener, the name it is kept under)] for the client's files on hand."""
    import rpe_env
    out = []
    for p in rpe_env.txn_files(client_id):
        if p.suffix.lower() == ".zip":
            with zipfile.ZipFile(p) as z:
                for info in z.infolist():
                    if info.is_dir():
                        continue
                    stamp = time.mktime(info.date_time + (0, 0, -1))
                    out.append((Path(info.filename).name, info.file_size, stamp,
                                lambda p=p, n=info.filename: zipfile.ZipFile(p).open(n), p.name[:-4]))
        else:
            st = p.stat()
            out.append((p.name, st.st_size, st.st_mtime, lambda p=p: open(p, "rb"), p.name))
    return out


def recognized(client_id, months: int, anchor, log=print):
    """The window's transaction files, [(name to stage under, size, mtime epoch, opener)], each read once.

    A file the loader's name rule takes is passed as it is, without being opened. Any other whose name does not
    date it outside the window is judged by its first lines. A month sent again under another name (the same
    size and the same first rows) is left out."""
    out, heads, skipped = [], {}, []
    rest = []
    for src in _sources(client_id):
        if _is_txn_name(src[0]) and loader.file_date(Path(src[0])) is not None:
            if in_window(src[0], months, anchor):
                out.append(src[:4])
        else:
            rest.append(src)
    for name, size, stamp, opener, outer in rest:
        dated = next((n for n in (name, outer) if loader.file_date(Path(n)) is not None), None)
        if dated and not in_window(dated, months, anchor):
            continue
        with opener() as fh:
            head = fh.read(HEAD_BYTES)
        new, why = identify(name, outer, head)
        if new is None:
            if not loader.NOT_TXN_RE.search(name):          # a deposits extract is expected here, as before
                skipped.append(f"{name} ({why})")
            continue
        if not in_window(new, months, anchor):
            continue
        key = (size, hashlib.md5(head).hexdigest())
        if key in heads:
            log(f"{name} is the same file as {heads[key]}; one copy is read")
            continue
        heads[key] = name
        out.append((new, size, stamp, opener))
    if skipped:
        log(f"{len(skipped)} file(s) in Inputs/Txn Files/{client_id} are not transaction files and are not read: "
            + "; ".join(skipped[:5]))
    return out


def one_per_name(sources, staged):
    """One source per file name: the copy already staged when one matches it (no copy, and the parquet
    cache keeps its key), else the newest. A month on hand twice (1798, 2026-10-29: a 12-month zip, the
    same 12 CSVs unzipped beside it, and three older monthly zips) was staged once per copy, each over the
    last, so every build re-copied it from the share and re-parsed it. Returns (chosen, {name: copies})."""
    by_name = {}
    for src in sources:
        by_name.setdefault(src[0], []).append(src)
    chosen, dupes = [], {}
    for name, group in by_name.items():
        if len(group) > 1:
            dupes[name] = len(group)
        d = Path(staged) / name
        st = d.stat() if d.is_file() else None
        same = [g for g in group if st and st.st_size == g[1] and int(st.st_mtime) == int(g[2])]
        chosen.append(same[0] if same else max(group, key=lambda g: g[2]))
    return chosen, dupes


def stage(client_id, months: int = 12, anchor=None, log=print) -> Path:
    """The staging folder for the client, holding exactly the window's transaction files.

    The cache is kept inside local_cache's size and age limits first (2026-11-03): the client being built is never
    evicted, the clients least recently used go, so the disk does not fill with every client Sheila has ever built."""
    import local_cache
    local_cache.touch(client_id)
    try:
        local_cache.trim_ti_cache(keep=client_id, log=log)
    except OSError as e:                                  # a locked file must not stop a build
        log(f"could not trim the Transaction Intelligence cache: {e}")
    target = staged_dir(client_id)
    target.mkdir(parents=True, exist_ok=True)
    keep = set()
    sources = recognized(client_id, months, anchor, log)
    sources, dupes = one_per_name(sources, target)
    if dupes:
        log(f"{len(dupes)} month(s) are in Inputs/Txn Files/{client_id} more than once "
            f"({sum(dupes.values())} copies); one copy of each is read")
    for name, size, stamp, opener in sources:
        keep.add(name)
        dest = target / name
        if dest.is_file() and dest.stat().st_size == size and int(dest.stat().st_mtime) == int(stamp):
            continue
        part = dest.with_name(dest.name + ".part")
        with opener() as src, open(part, "wb") as fh:
            shutil.copyfileobj(src, fh, 1 << 20)
        os.utime(part, (stamp, stamp))
        os.replace(part, dest)
        log(f"staged {name} ({size / 1e6:,.0f} MB)")
    for old in target.iterdir():
        if old.is_file() and old.name not in keep:
            old.unlink()
    return target


def load(client_id, months: int = 12, anchor=None, log=print):
    """(frame, LoadReport) for the client's window, through v5's loader and its parquet cache."""
    folder = stage(client_id, months, anchor, log)
    return loader.load(folder, parquet_dir(client_id), months=months, anchor=anchor)
