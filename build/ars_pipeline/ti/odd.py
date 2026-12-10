"""
odd.py — the Transaction Intelligence cut's ODD frame.

The client's ODD extract, read with its header row DETECTED and transformed exactly as the
ARS v5 engine does (`ti/core/odd_transform.py`), so every ported analysis sees the frame it
was written against and its figures can be checked against v5's.

The extract is the one every ARS build reads: `Inputs/ODDD/<id>_ODDD.zip`, its ODD member
chosen and extracted once per process by `rpe_env.extract_odd_csv` (a transaction member
beside it is never read as the ODD). The preamble above the header is not a fixed length,
so the header is the first of the first 25 lines carrying at least three of the anchor
columns, as in v5.

Import-safe: nothing here reads the share until a function is called.
"""
import csv
import io
from pathlib import Path

import pandas as pd

from ti.core.odd_transform import transform_odd
from ti.core.periods import data_month

ANCHORS = ("Acct ID", "Acct Number", "Prod Code", "Stat Code", "Branch")
HEADER_SCAN = 25


def odd_zip(client_id) -> Path:
    """`Inputs/ODDD/<id>_ODDD.zip`. Raises with a plain sentence when it is not there."""
    import rpe_env
    p = rpe_env.input_dir("ODDD", create=False) / f"{client_id}_ODDD.zip"
    if not p.is_file():
        raise SystemExit(f"client {client_id}: no ODD extract at {p}")
    return p


def header_row(path) -> int:
    """Index of the header line: the first of the first 25 carrying 3+ anchor columns."""
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        for i, row in enumerate(csv.reader(fh)):
            if i >= HEADER_SCAN:
                break
            if sum(a in {str(v).strip() for v in row} for a in ANCHORS) >= 3:
                return i
    raise ValueError(f"no header row in the first {HEADER_SCAN} lines of {Path(path).name}")


class _NoNul(io.RawIOBase):
    """A file without its NUL characters. Some extracts hold one where a blank belongs (77.5 million in 1100's, November
    2026). Whether the csv reader takes a lone NUL as blank depends on its version, and one that does not makes every
    account look mailed, so the reader is never shown one."""

    def __init__(self, path):
        super().__init__()
        self._fh = open(path, "rb")

    def readable(self):
        return True

    def readinto(self, into):
        while True:
            block = self._fh.read(len(into))
            kept = block.replace(b"\0", b"")
            if kept or not block:                 # an empty answer means the end of the file, so not for a block of NULs
                into[:len(kept)] = kept
                return len(kept)

    def close(self):
        self._fh.close()
        super().close()


def read_raw(path) -> pd.DataFrame:
    """The ODD csv as read by v5: header detected, a leading unnamed column dropped. A NUL character is a blank."""
    with io.BufferedReader(_NoNul(path), 1 << 20) as fh:
        df = pd.read_csv(fh, skiprows=header_row(path), low_memory=False,
                         encoding="utf-8-sig", encoding_errors="replace")
    first = str(df.columns[0])
    if first.startswith("Unnamed") or not first.strip():
        df = df.drop(columns=df.columns[0])
    return df


def load(path, end_month=None):
    """(frame, report) for an ODD csv path: read, then v5's transform. `report.errors`
    non-empty means the frame must not be used; `report.warnings` are stated, not hidden.
    `end_month`: the window's last completed month (ti/window.py); later months are left out."""
    return transform_odd(read_raw(path), end_month=end_month)


def load_client(client_id, end_month=None, log=print):
    """(frame, report, source) for a client's current ODD extract.

    The extract as read is kept on this PC (`odd_parquet/<id>/` in the TI cache) while the zip on the share is
    unchanged, so a rebuild neither copies the zip again nor parses its csv: about 700 s of one build was the zip
    read from a slow share. A copy is kept only when reading it back gives the very frame the csv gave."""
    import rpe_env
    z = odd_zip(client_id)
    raw, member = _cached_raw(client_id, z)
    if raw is None:
        csv_path = rpe_env.extract_odd_csv(z)       # the ARS build's own cache and scratch prefix
        raw, member = read_raw(csv_path), Path(csv_path).name
        _keep_raw(client_id, z, raw, member, log)
    else:
        log(f"client {client_id}: ODD extract {z.name} read from this PC's copy (the zip is unchanged)")
    frame, report = transform_odd(raw, end_month=end_month)
    return frame, report, f"{z.name} / {member}"


def _odd_cache(client_id, z: Path):
    """(the folder, the stem) a copy of this zip's extract is kept under: the stem names the zip's size and time, how the
    csv was read (r2: without its NUL characters) and the pandas that read it, so a copy read another way is not used."""
    import local_cache
    st = z.stat()
    return local_cache.ti_cache_root() / "odd_parquet" / str(client_id), f"{z.stem}-{st.st_size}-{st.st_mtime_ns}-r2-pandas{pd.__version__}"


def _cached_raw(client_id, z: Path):
    """(the extract as read, its csv's name) from this PC's copy, or (None, None)."""
    import json
    try:
        folder, stem = _odd_cache(client_id, z)
        meta = json.loads((folder / f"{stem}.json").read_text(encoding="utf-8"))
        raw = _restore(pd.read_parquet(folder / f"{stem}.parquet"))
    except MemoryError:
        # The PC is short of memory, not the copy wrong: parsing the csv instead needs several times as much, and
        # failed as "Error tokenizing data. C error: out of memory", which reads as a bad file (1100, 2026-12-10).
        raise
    except Exception:                      # no copy, or one that cannot be read: read the zip
        return None, None
    import local_cache
    local_cache.touch(client_id)
    return raw, meta["member"]


def _restore(df: pd.DataFrame) -> pd.DataFrame:
    """A missing text value comes back from parquet as None; the csv reader gives NaN, which the ported code reads."""
    for col in df.columns[df.dtypes == object]:
        s = df[col]
        none = s.isna().to_numpy()
        if none.any():
            df[col] = s.where(~none, float("nan"))
    return df


def _same_frame(a: pd.DataFrame, b: pd.DataFrame) -> bool:
    """Column for column: the same names, dtypes, missing cells, values and, for text columns, the same Python type
    in every cell (1 and "1" must not pass as one)."""
    if list(a.columns) != list(b.columns) or not a.index.equals(b.index) or not a.dtypes.equals(b.dtypes):
        return False
    for col in a.columns:
        x, y = a[col], b[col]
        if not (x.isna().to_numpy() == y.isna().to_numpy()).all() or not x.equals(y):
            return False
        if x.dtype == object:
            have = x.notna().to_numpy()
            if list(map(type, x.to_numpy()[have])) != list(map(type, y.to_numpy()[have])):
                return False
    return True


def _keep_raw(client_id, z: Path, raw: pd.DataFrame, member: str, log):
    """Keep a copy of the extract as read, replacing an older zip's copy; nothing kept unless it reads back the same."""
    import json
    import local_cache
    try:
        folder, stem = _odd_cache(client_id, z)
        folder.mkdir(parents=True, exist_ok=True)
        part = folder / f"{stem}.parquet.part"
        raw.to_parquet(part, index=False)
        if not _same_frame(raw, _restore(pd.read_parquet(part))):
            part.unlink(missing_ok=True)
            log(f"client {client_id}: ODD extract not kept on this PC (it does not read back the same)")
            return
        for old in folder.iterdir():
            if old.name != part.name:
                old.unlink(missing_ok=True)
        part.replace(folder / f"{stem}.parquet")
        (folder / f"{stem}.json").write_text(json.dumps({"member": member}), encoding="utf-8")
        local_cache.touch(client_id)
    except Exception as exc:               # a copy is a saving, never a reason to stop the build
        log(f"client {client_id}: ODD extract not kept on this PC ({type(exc).__name__}: {exc})")
        try:
            (folder / f"{stem}.parquet.part").unlink(missing_ok=True)
        except (OSError, NameError):
            pass


def frame_data_month(frame):
    """The newest month carried by the frame's transaction columns (v5's data month)."""
    return data_month(frame.columns)
