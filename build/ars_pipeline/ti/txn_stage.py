"""
txn_stage.py — the client's transaction files, where v5's loader can read them.

RPE keeps each monthly transaction file zipped, one per zip, in `Inputs/Txn Files/<id>/` on the
share (a few the share refuses to hold zipped sit there raw; `rpe_env.txn_files` lists both). v5's
loader (`ti/transaction_intelligence/loader.py`) reads plain files from a folder and caches each as
parquet keyed on the file's name, modified time and size.

So each file inside the window is copied out ONCE into a local staging folder, given the zip
entry's own date as its modified time, parsed, and let go: the parquet is kept, with the raw
file's line count in it, and the raw text is not (1100's twelve months are about 7 GB of text).
The share (about 3 MB/s) is read once per new file, and every later build reads the parquet.
Parsed months older than the window, and those an older loader wrote, are removed. The share
copy is never touched.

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


_ZIP_NAMES = {}      # (path, modified, size) -> the names its files are read under, so a zip is opened once


def _read_under(path):
    """The names the build reads this one file on hand under (a zip can hold several), judged as `recognized` does."""
    st = path.stat()
    key = (str(path), st.st_mtime_ns, st.st_size)
    if key in _ZIP_NAMES:
        return _ZIP_NAMES[key]
    names = []

    def judge(name, outer, opener):
        if _is_txn_name(name) and loader.file_date(Path(name)) is not None:
            names.append(name)
            return
        with opener() as fh:
            new, _ = identify(name, outer, fh.read(HEAD_BYTES))
        if new is not None:
            names.append(new)

    if path.suffix.lower() == ".zip":
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                if not info.is_dir():
                    judge(Path(info.filename).name, path.name[:-4], lambda n=info.filename: z.open(n))
    else:
        judge(path.name, path.name, lambda: open(path, "rb"))
    _ZIP_NAMES[key] = names
    return names


def months_on_hand(client_id, months: int, anchor) -> set:
    """The window's data months with a transaction file on hand, as year*12 + month-1, for Sheila's check before a build.

    A file whose own name says what it is and when it was made is counted from the name; only another is opened,
    once, and judged as the build judges it. A file that cannot be opened is not counted: the build names it."""
    import rpe_env
    found = set()
    for p in rpe_env.txn_files(client_id):
        name = p.name[:-4] if p.suffix.lower() == ".zip" else p.name
        if loader.NOT_TXN_RE.search(name):
            continue
        if _is_txn_name(name) and loader.file_date(Path(name)) is not None:
            names = [name]
        else:
            try:
                names = _read_under(p)
            except (OSError, zipfile.BadZipFile, RuntimeError, NotImplementedError):
                continue
        for n in names:
            if in_window(n, months, anchor):
                d = loader.file_date(Path(n))
                found.add(d.year * 12 + d.month - 2)          # the file's month - 1, as the loader reads it
    return found


def one_per_name(sources, parsed):
    """One source per file name: the copy already parsed when one matches it (no copy, no second parse),
    else the newest. A month on hand twice (1798, 2026-10-29: a 12-month zip, the same 12 CSVs unzipped beside
    it, and three older monthly zips) was staged once per copy, each over the last, so every build re-copied it
    from the share and re-parsed it. Returns (chosen, {name: copies})."""
    by_name = {}
    for src in sources:
        by_name.setdefault(src[0], []).append(src)
    chosen, dupes = [], {}
    for name, group in by_name.items():
        if len(group) > 1:
            dupes[name] = len(group)
        same = [g for g in group if loader.cache_path(parsed, name, g[2], g[1]).is_file()]
        chosen.append(same[0] if same else max(group, key=lambda g: g[2]))
    return chosen, dupes


def window_files(client_id, months: int = 12, anchor=None, log=print):
    """The window's transaction files, oldest first, each once: [(name, size, mtime epoch, opener)].

    The cache is kept inside local_cache's size and age limits first (2026-11-03): the client being built is never
    evicted, the clients least recently used go, so the disk does not fill with every client Sheila has ever built."""
    import local_cache
    local_cache.touch(client_id)
    try:
        local_cache.trim_ti_cache(keep=client_id, log=log)
    except OSError as e:                                  # a locked file must not stop a build
        log(f"could not trim the Transaction Intelligence cache: {e}")
    sources, dupes = one_per_name(recognized(client_id, months, anchor, log), parquet_dir(client_id))
    if dupes:
        log(f"{len(dupes)} month(s) are in Inputs/Txn Files/{client_id} more than once "
            f"({sum(dupes.values())} copies); one copy of each is read")
    return sorted(sources, key=lambda s: (loader.file_date(Path(s[0])), s[0]))


def copy_out(client_id, source, log=print) -> Path:
    """The raw file in the staging folder, its modified time the zip entry's own."""
    name, size, stamp, opener = source
    dest = staged_dir(client_id) / name
    if dest.is_file() and dest.stat().st_size == size and int(dest.stat().st_mtime) == int(stamp):
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    with opener() as src, open(part, "wb") as fh:
        shutil.copyfileobj(src, fh, 1 << 20)
    os.utime(part, (stamp, stamp))
    os.replace(part, dest)
    log(f"staged {name} ({size / 1e6:,.0f} MB)")
    return dest


READ_AHEAD = 6            # months copied at once; the share gives several readers more than it gives one


class _Ahead:
    """The months with no parsed copy yet, copied out in the background while the one before is parsed. Never more than
    READ_AHEAD are on their way or waiting, so the raw text of a whole window is never on the disk together."""

    def __init__(self, client_id, sources, log):
        from concurrent.futures import ThreadPoolExecutor
        self.pool = ThreadPoolExecutor(READ_AHEAD)
        self.start = lambda source: self.pool.submit(copy_out, client_id, source, log)
        self.waiting = [s for s in sources if not loader.cache_path(parquet_dir(client_id), s[0], s[2], s[1]).exists()]
        self.coming = {}
        self._more()

    def _more(self):
        while self.waiting and len(self.coming) < READ_AHEAD:
            source = self.waiting.pop(0)
            self.coming[source[0]] = self.start(source)

    def take(self, source):
        """The raw file, waited for; a month that was not on its way (its parsed copy could not be used) is copied now."""
        job = self.coming.pop(source[0], None) or self.start(source)
        self._more()
        return job.result()

    def close(self):
        self.pool.shutdown(wait=True, cancel_futures=True)


def _tidy(client_id, sources):
    """Remove what no later build of this client would read: raw text a parsed copy replaced or that is out of
    the window, and parsed months an older loader wrote or that the window has moved past."""
    names = {s[0] for s in sources}
    parsed = {loader.cache_path(parquet_dir(client_id), n, t, size).name for n, size, t, _ in sources}
    oldest = min(loader.file_date(Path(n)) for n in names)
    for folder, keep in ((staged_dir(client_id), names), (parquet_dir(client_id), parsed)):
        for old in folder.iterdir() if folder.is_dir() else ():
            if not old.is_file() or old.name in keep:
                continue
            made = loader.file_date(Path(old.name.rsplit(".", 4)[0] + ".txt")) if folder == parquet_dir(client_id) else None
            if made and made > oldest and old.name.endswith(f".v{loader.CACHE_VERSION}.parquet"):
                continue                                   # a newer month, parsed for a later cycle
            old.unlink()


def load(client_id, months: int = 12, anchor=None, log=print):
    """(frame, LoadReport) for the client's window: each month from its parsed copy, or read from the share once."""
    rpt, frames = loader.LoadReport(), []
    sources = window_files(client_id, months, anchor, log)
    ahead = _Ahead(client_id, sources, log)
    for source in sources:
        name, size, stamp, _ = source
        cached = loader.cache_path(parquet_dir(client_id), name, stamp, size)
        try:
            frame = loader.read_parsed(cached, name, rpt)
            if frame is None:
                raw = ahead.take(source)
                frame = loader.read_file(raw, parquet_dir(client_id), rpt)
                if cached.exists():                        # a short read is not kept, so its raw file stays
                    raw.unlink()
        except Exception as exc:
            rpt.warnings.append(f"{name}: could not read ({type(exc).__name__}: {exc})")
            continue
        frames.append(frame)
        rpt.files.append(name)
        del frame
    ahead.close()
    if not sources:
        rpt.warnings.append(f"no transaction files found in {staged_dir(client_id)}")
    else:
        _tidy(client_id, sources)                          # never on an empty listing: a share that did not answer
    return loader.finish(frames, rpt)
