# Ported from ARS v5 02-Scripts/ars/transaction_intelligence/loader.py at a491b5c (James Gilmore); logic unchanged.
"""Transaction-file loader.

What the files look like (1615, issue #5):

    line 1   pipe-delimited banner:  1615|4/5/2026 7:16:16 AM||31004|Monthly Transaction File|6.0.6.0
    lines 2+ tab-delimited, headerless, positional columns

Positional column order is the legacy contract (txn_setup/04). A file may
carry 12 or 13 of them; names are assigned by position and the count is
reported, never assumed.

Files accumulate per client under 01-Data/Txn Files/{client}/ with the file
date in the name: 1615_31004_[2026.04.05][07.16.16]_monthly_transactions_file_(debit).txt
A file dated the 5th of a month carries the prior month's transactions.

Design rules, learned from where v4 fell over:
  - never hold a raw file in memory as text; pandas reads it in chunks
  - each raw file is cached once as parquet, LOCALLY under 03-Output/_cache,
    keyed by name + mtime + size; a re-delivered file misses and re-reads
  - only the columns the analysis needs are kept; every text column is read as codes (a category), the
    account and the description included: one client 1100 month is 104 MB held that way and 1,069 MB as text
  - the raw file's line count is kept beside the rows, so a parsed month is checked without the raw file
  - nothing here touches a network drive; the files are wherever 01-Data is
"""

from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from .merchant import merchant_key

CACHE_VERSION = 9  # v9: accounts and descriptions as codes, the raw line count beside the rows (RPE, 2026-12-02); v8: unmapped headers by position, amounts with thousands commas, the merchant's own column (RPE, 2026-12-02); v7: merchant_key drops a doubled prefix (RPE, 2026-10-26); v6: QUOTE_NONE -- every v5 cache was parsed with quoting on
                   # bump when the cached frame's columns OR the parse change

COLUMNS = ["transaction_date", "primary_account_num", "transaction_type", "amount",
           "mcc_code", "merchant_name", "terminal_location_1", "terminal_location_2",
           "terminal_id", "merchant_id", "institution", "card_present",
           "transaction_code"]
KEEP = ["transaction_date", "primary_account_num", "transaction_type", "amount",
        "mcc_code", "merchant_name", "merchant_id", "card_present"]

CODED = ["transaction_type", "mcc_code", "merchant_id", "card_present", "source_file", "merchant_key",
         "primary_account_num", "merchant_name"]
UNSORTED = {"merchant_name"}        # never grouped on as it stands, and near one value a row for some clients

CHUNK_ROWS = 250_000
FILE_DATE_RE = re.compile(r"\[(\d{4})\.(\d{2})\.(\d{2})\]")
# The unbracketed M-D-YY a client may use: ..._9-8-25.txt, ..._10-7-25.txt.
# Anchored to a separator and the extension so it cannot swallow part of an
# account number or a client id.
LOOSE_DATE_RE = re.compile(r"[_ -](\d{1,2})-(\d{1,2})-(\d{2})(?=\D*$)")
# "tran" covers transaction(s), monthlytran, trandata, debit_card_trans etc.
TXN_NAME_RE = re.compile(r"tran", re.I)
# ...but a deposits extract is NOT a transaction file, however it is named.
# The rolling-365 deposits file lands in the same folder often enough that it
# is worth excluding by name: it is millions of rows of a different shape, and
# parsing it positionally produces garbage rather than an error.
NOT_TXN_RE = re.compile(r"depos", re.I)
TXN_DIRS = ("Txn Files", "TXN Files", "txn", "TXN")


@dataclass
class LoadReport:
    files: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)
    cached: int = 0
    read: int = 0
    rows: int = 0
    columns_found: int | None = None
    banner_lines: int = 0
    warnings: list[str] = field(default_factory=list)
    short: list[str] = field(default_factory=list)   # files that parsed short


# ---------------------------------------------------------------------------
# discovery
# ---------------------------------------------------------------------------

def file_date(path: Path) -> pd.Timestamp | None:
    """The delivery date in the file's name, in either shape we have seen.

    The bracketed [YYYY.MM.DD] form is the core's own. Client 1100 sends
    `1100_507_combined transaction_9-8-25.txt` instead -- M-D-YY, no brackets
    -- and twelve of those were skipped as undated, which left the whole
    transaction chapter empty.

    M-D-YY is read as US month-first. That is an assumption, but a checked
    one: the same client's deposits extract is named 8-1-25to7-31-26, a range
    that only parses as 1 Aug 2025 to 31 Jul 2026.
    """
    m = FILE_DATE_RE.search(path.name)
    if m:
        return pd.Timestamp(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = LOOSE_DATE_RE.search(path.name)
    if m:
        month, day, year = (int(g) for g in m.groups())
        if 1 <= month <= 12 and 1 <= day <= 31:
            return pd.Timestamp(2000 + year, month, day)
    return None


def find_txn_dirs(data_root: Path, client_id: str) -> list[Path]:
    """RPE: the client's files are staged from Inputs/Txn Files by ti/txn_stage.py, which is
    where every caller here should go. This returns that staging folder (data_root unused)."""
    from ti.txn_stage import staged_dir
    d = staged_dir(client_id)
    return [d] if d.is_dir() else []


def find_txn_dir(data_root: Path, client_id: str) -> Path | None:
    """Back-compat single-dir lookup (first hit)."""
    dirs = find_txn_dirs(data_root, client_id)
    return dirs[0] if dirs else None


def discover(txn_dir: Path | list[Path], months: int, anchor: pd.Timestamp | None, rpt: LoadReport) -> list[Path]:
    """Transaction files, newest `months` by file date, oldest first.

    Accepts one folder or several (canonical layout = one folder per month)."""
    dirs = txn_dir if isinstance(txn_dir, (list, tuple)) else [txn_dir]
    files = []
    seen_names: set[str] = set()
    dup_names: list[str] = []
    # dirs arrive canonical-layout first (TXN/{month}/), legacy last -- during
    # the migration window the SAME file can sit in both places; load it once,
    # preferring the canonical copy.
    for d in dirs:
        for p in sorted(d.iterdir()):
            if not (p.is_file() and p.suffix.lower() in (".txt", ".csv")
                    and TXN_NAME_RE.search(p.name) and not p.name.startswith("~$")):
                continue
            if NOT_TXN_RE.search(p.name):
                rpt.skipped.append(f"{p.name} (deposits extract, not transactions)")
                continue
            if p.name in seen_names:
                dup_names.append(p.name)
                continue
            seen_names.add(p.name)
            files.append(p)
    if dup_names:
        rpt.warnings.append(
            f"{len(dup_names)} file(s) present in both the new TXN layout and "
            f"the legacy folder -- loaded ONCE (canonical copy wins): {dup_names[:3]}")
    dated = [(file_date(p), p) for p in files]
    undated = [p.name for d, p in dated if d is None]
    if undated:
        rpt.warnings.append(f"{len(undated)} transaction file(s) without a "
                            f"[YYYY.MM.DD] date in the name, skipped: {undated[:3]}")
    dated = sorted((d, p) for d, p in dated if d is not None)
    if anchor is not None:
        # A file dated in month M carries month M-1. Keep the files whose
        # DATA month falls in [anchor - (months-1), anchor]; anything newer
        # than the anchor is left out too -- the window ends where the ODD does.
        anchor_idx = anchor.year * 12 + anchor.month
        lo, hi = anchor_idx - (months - 1), anchor_idx
        kept, skipped = [], []
        for d, p in dated:
            data_idx = d.year * 12 + d.month - 1
            (kept if lo <= data_idx <= hi else skipped).append((d, p))
        rpt.skipped.extend(p.name for _, p in skipped)
        newer = [p.name for d, p in skipped if d.year * 12 + d.month - 1 > hi]
        if newer:
            rpt.warnings.append(f"{len(newer)} transaction file(s) newer than the ODD "
                                f"data month left out of the window: {newer[:2]}")
    else:
        kept = dated[-months:]
        rpt.skipped.extend(p.name for d, p in dated[:-months])
    return [p for _, p in kept]


# ---------------------------------------------------------------------------
# reading
# ---------------------------------------------------------------------------

MAX_PREAMBLE = 5
MIN_TABLE_DELIMS = 5

# Named-header layouts (1585, issue #16) map columns by header text, not
# position. The account column's header cell is a raw hash in that export,
# caught by _HASH_HEADER_RE below.
HEADER_MAP = {
    "DDA POSTING DATE": "transaction_date", "POSTING DATE": "transaction_date",
    "TRANSACTION DATE": "transaction_date", "DATE": "transaction_date",
    "PRIMARY ACCOUNT NUMBER": "primary_account_num",
    "ACCOUNT NUMBER": "primary_account_num",
    "TRANSACTION TYPE": "transaction_type",
    "TRANSACTION AMOUNT": "amount", "AMOUNT": "amount",
    "MCC CODE": "mcc_code", "MCC": "mcc_code",
    "MERCHANT NAME": "merchant_name",
    "TERMINAL LOCATION 1": "terminal_location_1",
    "TERMINAL LOCATION 2": "terminal_location_2",
    "TERMINAL ID NUMBER": "terminal_id",
    "MERCHANT ID NUMBER": "merchant_id",
    "INSTITUTION": "institution",
    "CARD PRESENT TRANSACTION": "card_present",
    "DDA TRAN CODE": "transaction_code", "TRAN CODE": "transaction_code",
    # The 6.0.11.0 export (a bank whose files carry card, ACH and check rows): the account column is
    # headed "DDA Account", the description "Description1", and the rail ("PIN", "ACH", "CHK") is the
    # FIRST "External Transaction Code"; the numeric code is the second, which _names_from_header
    # reads as the transaction code.
    "DDA ACCOUNT": "primary_account_num",
    "DESCRIPTION1": "merchant_name",
    "EXTERNAL TRANSACTION CODE": "transaction_type",
}
# Header cells whose presence marks a line as a NAMED header row (a data
# cell can never equal one of these).
_HEADER_MARKERS = {"TRANSACTION TYPE", "TRANSACTION AMOUNT",
                   "DDA POSTING DATE", "MCC CODE", "MERCHANT NAME"}
_HASH_HEADER_RE = re.compile(r"^[0-9A-F]{20,}$")


def _names_from_header(cells: list[str]) -> list[str]:
    names = []
    seen = {}
    for i, cell in enumerate(cells):
        u = str(cell).strip().upper()
        seen[u] = seen.get(u, 0) + 1
        if u == "EXTERNAL TRANSACTION CODE" and seen[u] > 1:
            # the second one is the numeric code beside the rail, never a second type column
            names.append("transaction_code" if "transaction_code" not in names else f"extra_{i}")
        elif u in HEADER_MAP and HEADER_MAP[u] not in names:
            names.append(HEADER_MAP[u])
        elif _HASH_HEADER_RE.fullmatch(u):
            names.append("primary_account_num")
        else:
            names.append(f"extra_{i}")
    # The contract's first six columns come in one order in every named layout seen; only their wording differs
    # ("Date of Transaction", "Primary Account #", "ACCT NBR", "Transaction Amount (DDHI)", "STMT MSG"). One that
    # matched no known header is taken by its position, never over one that did. Before, such a file's dates
    # or accounts were all blank and every row was dropped (2026-12-02).
    for i, target in enumerate(COLUMNS[:6]):
        if target == "merchant_name" and "terminal_location_1" in names:
            continue
        if i < len(names) and names[i] == f"extra_{i}" and target not in names:
            names[i] = target
    if "merchant_name" not in names and "terminal_location_1" in names:
        # 1585 carries no Merchant Name column; the description lives in
        # Terminal Location 1 (city / phone in Terminal Location 2)
        names[names.index("terminal_location_1")] = "merchant_name"
    return names


def _sniff(path: Path) -> tuple[int, str, list[str] | None]:
    """(lines to skip, delimiter, header names or None).

    Layouts seen: 1615 = one pipe banner then headerless positional tab
    rows; 1585 (issue #16) = pipe banner + 'Report 1' + a NAMED tab header
    row. The delimiter comes from the LAST sampled line (a data row in
    every layout seen) because the pipe banner itself has 5 pipes.
    Preamble = leading lines without a table's worth of delimiters."""
    with open(path, "r", encoding="latin-1", errors="replace") as fh:
        lines = [fh.readline() for _ in range(MAX_PREAMBLE + 1)]
    lines = [ln for ln in lines if ln]
    probe = lines[-1] if lines else ""
    delim = "\t" if probe.count("\t") >= MIN_TABLE_DELIMS else \
        ("|" if probe.count("|") >= MIN_TABLE_DELIMS else ",")
    skip = 0
    for ln in lines[:MAX_PREAMBLE]:
        if ln.count(delim) >= MIN_TABLE_DELIMS:
            break
        skip += 1
    first_table = lines[skip] if skip < len(lines) else ""
    cells = [c.strip() for c in first_table.rstrip("\n").split(delim)]
    if _HEADER_MARKERS & {c.upper() for c in cells}:
        return skip + 1, delim, _names_from_header(cells)
    return skip, delim, None



CARD_RAILS = {"PIN", "SIG"}
MERCHANT_SAMPLE = 3_000_000       # bytes of the file read to find the merchant's column
MERCHANT_MIN_ROWS = 20


def merchant_position(path: Path, skip: int, delim: str, names: list[str] | None) -> int | None:
    """The column the merchant is really in, when it is not where the layout says; None to keep the layout.

    Some cores put a reference number, or only the city, where the contract puts the merchant, and the merchant
    one column on (Terminal Location 2) or in Merchant ID. Judged on the file's own card rows: the other column
    reads as words on nine rows in ten, and the contract's own does not (2026-12-02)."""
    layout = names or COLUMNS
    if "merchant_name" not in layout or "transaction_type" not in layout:
        return None
    here, rail = layout.index("merchant_name"), layout.index("transaction_type")
    with open(path, "rb") as fh:
        lines = fh.read(MERCHANT_SAMPLE).decode("latin-1").split("\n")[skip:-1]
    rows = [r for r in (ln.split(delim) for ln in lines)
            if len(r) > max(here, rail) and r[rail].strip().upper() in CARD_RAILS]
    if len(rows) < MERCHANT_MIN_ROWS:
        return None

    if here != 5:                  # a layout that names its merchant elsewhere says where it is
        return None

    def words(i):
        return sum(1 for r in rows if i < len(r) and sum(ch.isalpha() for ch in r[i]) >= 3) / len(rows)

    def more_names(i):             # a network code ("NETC" on every row) is words too, and is one value
        return (len({r[i].strip() for r in rows if i < len(r)}) > len({r[here].strip() for r in rows}))
    if words(8) >= 0.9 and more_names(8):            # Merchant ID holds names, not numbers
        return 8
    if words(6) >= 0.9 and words(here) < 0.75 and more_names(6):
        return 6
    return None


def to_amount(col: pd.Series) -> pd.Series:
    """Numbers, with "1,390.83" and "$5.00" read as what they are: they were blank, and counted as $0."""
    out = pd.to_numeric(col, errors="coerce")
    odd = out.isna() & col.notna()
    if odd.any():
        out[odd] = pd.to_numeric(col[odd].str.replace(r"[$,\s]", "", regex=True), errors="coerce")
    return out


def source_lines(path: Path) -> int:
    """Lines in the raw file, counted in blocks so a 5m-row file costs a
    second rather than a gigabyte."""
    n = 0
    try:
        with path.open("rb") as fh:
            while True:
                block = fh.read(8 * 1024 * 1024)
                if not block:
                    break
                n += block.count(b"\n")
    except OSError:
        return -1
    return n


# A parse that loses more than this share of the file's DATA lines is not a
# parse with some bad rows in it, it is a parse that stopped. Both tests have
# to pass: a share AND an absolute floor, because on a five-line fixture one
# skipped row is 20% and means nothing, while on client 1100 the shortfall was 3.3
# to 4.0 million rows a file.
SHORT_READ_TOLERANCE = 0.02
SHORT_READ_FLOOR = CHUNK_ROWS


def field_widths(path: Path, delim: str, skip: int = 0) -> tuple[int, int, int]:
    """(fields on the first data line, widest line, lines wider than the first).

    The C parser sets the expected width from the first row and treats every
    WIDER line as a bad line, which on_bad_lines="skip" then drops. A file
    stitched from two extracts, the second with an extra column or a trailing
    tab, therefore parses to exactly the first extract and stops, silently
    (#256: nine of 1100's files, all at 1,500,004 rows). Knowing the
    widest line lets the read declare that width, so nothing is a bad line.
    """
    sep = delim.encode("latin-1")
    first = widest = wider = 0
    try:
        with path.open("rb") as fh:
            for i, line in enumerate(fh):
                if i < skip:
                    continue
                n = line.count(sep) + 1
                if not first:
                    first = n
                if n > widest:
                    widest = n
                if n > first:
                    wider += 1
    except OSError:
        return 0, 0, 0
    return first, widest, wider


def is_short(rows: int, lines: int, skip: int = 0) -> bool:
    """Did the parse account for the file. `lines` is raw, `skip` the preamble."""
    data = max(lines - skip, 0)
    if data <= 0:
        return False
    return (rows < data * (1 - SHORT_READ_TOLERANCE)
            and data - rows > SHORT_READ_FLOOR)


def cache_path(cache_dir: Path, name: str, mtime: float, size: int) -> Path:
    return Path(cache_dir) / f"{Path(name).stem}.{int(mtime)}.{size}.v{CACHE_VERSION}.parquet"


def _cache_path(cache_dir: Path, path: Path) -> Path:
    st = path.stat()
    return cache_path(cache_dir, path.name, st.st_mtime, st.st_size)


def join_codes(parts, ordered: bool = True) -> pd.Categorical:
    """One categorical from `parts`, [(codes, values)] with -1 for a missing value, rows in the order given.

    What `pd.concat(...).astype("category")` gives, without a string per row: equal values share a code and,
    when `ordered`, the codes run in the values' own sort order, so a groupby lists them as text would."""
    values = [np.asarray(v, dtype=object) for _, v in parts]
    joined, uniq = pd.factorize(np.concatenate(values) if values else np.array([], dtype=object))
    if ordered and len(uniq):
        order = np.argsort(uniq, kind="stable")
        rank = np.empty(len(uniq), dtype=joined.dtype)
        rank[order] = np.arange(len(uniq))
        joined, uniq = rank[joined], uniq[order]
    out, at = [], 0
    for (codes, _), v in zip(parts, values):
        lookup = np.append(joined[at:at + len(v)], -1).astype(np.int32)      # code -1 reads the last entry
        out.append(lookup[np.asarray(codes)])
        at += len(v)
    codes = np.concatenate(out) if out else np.array([], dtype=np.int32)
    return pd.Categorical.from_codes(codes, categories=pd.Index(uniq, dtype=object))


def _take(codes, values, missing):
    """`values` at `codes`, `missing` where the code is -1."""
    return np.append(np.asarray(values), np.asarray([missing], dtype=np.asarray(values).dtype))[codes]


def read_parsed(cached: Path, name: str, rpt: LoadReport) -> pd.DataFrame | None:
    """A month's parsed copy, or None when there is none to trust (the file is then read again)."""
    if not cached.exists():
        return None
    why = None
    try:
        held = pq.ParquetFile(cached)
        try:
            meta = held.schema_arrow.metadata or {}
            lines, skip = int(meta.get(b"rpe_lines", -1)), int(meta.get(b"rpe_skip", 0))
            made_by = (held.schema_arrow.pandas_metadata or {}).get("pandas_version")
            frame = held.read().to_pandas()
        finally:
            held.close()
    except (OSError, ValueError, pa.ArrowException) as exc:
        why = f"cached parquet could not be read ({type(exc).__name__}) -- cache discarded, raw file re-read"
    else:
        if len(frame) and (frame["transaction_date"].isna().all()
                           or frame["primary_account_num"].isna().all()):
            # a stale/poisoned cache (e.g. parsed by an older loader) must
            # never mask a readable raw file -- discard and re-read. A frame with no account on
            # any row is the same case: it is what a layout the loader did not yet know parsed to
            why = "cached parquet had no parseable dates or no accounts -- cache discarded, raw file re-read"
        elif made_by != pd.__version__:
            # Another pandas may have read the raw file another way (1100 on a second PC, 2026-12-03).
            why = f"cached parquet was made with pandas {made_by}, not {pd.__version__} -- cache discarded, raw file re-read"
        elif uncoded := [c for c in CODED if not isinstance(frame[c].dtype, pd.CategoricalDtype) and frame[c].notna().any()]:
            # Held as something other than text: blanking it, as an empty column is below, would lose it unsaid.
            why = f"cached parquet does not hold {', '.join(uncoded)} as text -- cache discarded, raw file re-read"
        elif lines < 0 or is_short(len(frame), lines, skip):
            # Does the cache actually account for the file it claims to be?
            # The key is name + mtime + size, which says the FILE has not
            # changed -- it says nothing about whether the parse that built
            # the parquet finished. On client 1100 nine files of 4-5m lines each sat
            # in cache at exactly 1,500,000 rows and were served that way on
            # every subsequent run, reported only as "12 cached, 0 read".
            why = (f"cached parquet holds {len(frame):,} rows but the source file had {lines:,} lines. "
                   f"The cache was written from a short read -- discarded and re-reading.")
    if why:
        rpt.warnings.append(f"{name}: {why}")
        cached.unlink()
        return None
    for col in CODED:
        if not isinstance(frame[col].dtype, pd.CategoricalDtype):        # a column empty all month has no codes to keep
            frame[col] = join_codes([(np.full(len(frame), -1, dtype=np.int8), [])])
    rpt.cached += 1
    return frame


def _write_parsed(frame: pd.DataFrame, cached: Path, lines: int, skip: int) -> None:
    table = pa.Table.from_pandas(frame, preserve_index=False)
    table = table.replace_schema_metadata({**(table.schema.metadata or {}),
                                           b"rpe_lines": str(lines).encode(), b"rpe_skip": str(skip).encode()})
    tmp = cached.with_suffix(".tmp.parquet")
    pq.write_table(table, tmp, compression="zstd")
    tmp.replace(cached)


def read_file(path: Path, cache_dir: Path, rpt: LoadReport) -> pd.DataFrame:
    """One raw file -> trimmed frame, via the local parquet cache."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    cached = _cache_path(cache_dir, path)
    frame = read_parsed(cached, path.name, rpt)
    if frame is not None:
        return frame

    skip, delim, header_names = _sniff(path)
    rpt.banner_lines += skip
    # Declare the WIDEST line's field count up front. Without it the parser
    # takes the first row's width as law and drops every wider line as bad;
    # a file whose rows widen partway then parses to exactly the rows before
    # that point and stops, with nothing to say so (#256).
    first_width, widest, wider = field_widths(path, delim, skip)
    if wider:
        rpt.warnings.append(
            f"{path.name}: {wider:,} line(s) are wider than the first row "
            f"({first_width} fields at the top, up to {widest} later). Read "
            f"with the wider frame; the extra fields are ignored. A file "
            f"stitched from two extracts looks like this.")
    width = max(widest, 1)
    merchant_at = merchant_position(path, skip, delim, header_names)
    if merchant_at is not None:
        rpt.warnings.append(f"{path.name}: the merchant is in column {merchant_at + 1}, not 6; read from there")
    layout = list(header_names or COLUMNS)[:width]
    at = {col: layout.index(col) for col in KEEP if col in layout}
    if merchant_at is not None and merchant_at < width:
        at["merchant_name"] = merchant_at
    # QUOTE_NONE is not a preference, it is the fix for issue #179. These
    # extracts do not quote fields; the `"` that appear are inches and stray
    # punctuation inside merchant names (`H-E-B 12" PIZZA`). Under the default
    # QUOTE_MINIMAL a `"` at the START of a field opens a quoted field, and
    # every line up to the next `"` in the file is swallowed into it as one
    # value. On 1100 that turned 5,533,493 lines into 1,500,004 rows
    # -- silently, because a swallow is not a bad line and on_bad_lines never
    # sees it. An unbalanced quote at EOF raises instead; a balanced pair
    # loses everything between them and says nothing.
    #
    # Read as codes: each chunk holds every distinct text once, and a date, an amount, a strip or a merchant
    # key is worked out per distinct text and looked up for the rows. Only the columns kept are read at all.
    rows, parts, dates, amounts = 0, {c: [] for c in KEEP}, [], []
    for chunk in pd.read_csv(path, sep=delim, header=None, skiprows=skip,
                             names=list(range(width)), usecols=sorted(set(at.values())) or [0],
                             dtype="category", encoding="latin-1",
                             on_bad_lines="skip", quoting=csv.QUOTE_NONE,
                             chunksize=CHUNK_ROWS, engine="c"):
        rows += len(chunk)
        for col in KEEP:
            if col in at:
                held = chunk[at[col]].cat
                codes, text = held.codes.to_numpy(), pd.Series(np.asarray(held.categories, dtype=object), dtype=object)
            else:
                codes, text = np.full(len(chunk), -1, dtype=np.int8), pd.Series([], dtype=object)
            if col == "amount":
                amounts.append(_take(codes, to_amount(text).to_numpy(dtype=float), np.nan))
            elif col == "transaction_date":
                when = pd.to_datetime(text, errors="coerce", format="mixed")
                dates.append(pd.Series(_take(codes, when.to_numpy(), np.datetime64("NaT"))))
            else:
                parts[col].append((codes, text.str.strip() if col in ("merchant_name", "primary_account_num") and len(text)
                                   else text))
    frame = pd.DataFrame(index=pd.RangeIndex(rows))
    for col in KEEP:
        if col == "amount":
            frame[col] = np.concatenate(amounts) if amounts else np.array([], dtype=float)
        elif col == "transaction_date":
            frame[col] = pd.concat(dates, ignore_index=True) if dates else pd.Series([], dtype="datetime64[ns]")
        else:
            frame[col] = join_codes(parts.pop(col), ordered=col not in UNSORTED)
    # The raw field is a description; the key is the grouping label.
    name = frame["merchant_name"].cat
    label = merchant_key(pd.Series(np.append(np.asarray(name.categories, dtype=object), ""), dtype=object))
    codes = name.codes.to_numpy()
    frame["merchant_key"] = join_codes([(np.where(codes < 0, len(label) - 1, codes), label)])
    frame["merchant_key"] = frame["merchant_key"].cat.remove_unused_categories()
    frame["source_file"] = pd.Categorical.from_codes(np.zeros(rows, dtype=np.int8), pd.Index([path.name], dtype=object))
    ncols = first_width or width
    if rpt.columns_found is None:
        rpt.columns_found = ncols
    elif ncols != rpt.columns_found:
        rpt.warnings.append(f"{path.name}: {ncols} columns, earlier files had "
                            f"{rpt.columns_found}")
    # A parse that lands on an EXACT multiple of the chunk size did not end
    # where the data ended -- it ended where a chunk boundary was. Real files
    # do not have row counts divisible by 250,000. Kept as a cheap backstop,
    # but note it never fired on the incident below: the real counts were
    # 1,500,004, four rows past six chunks, which is why the guard that
    # matters is the source-line comparison underneath it.
    #
    # On client 1100 nine of twelve monthly files came back at ~1,500,004 rows from
    # 4.8-5.5m lines and were cached that way. Every later run read the cache,
    # reported "12 cached, 0 read", and nothing said the parse had stopped
    # short. Cause, found by probe_txn_file.py: a quoted-field swallow, fixed
    # by QUOTE_NONE above. The only visible symptom had been a reconciliation
    # warning on the three months that were fine.
    lines = source_lines(path)
    short = lines > 0 and is_short(len(frame), lines, skip)
    if short:
        rpt.short.append(path.name)
        rpt.warnings.append(
            f"{path.name}: READ SHORT -- {len(frame):,} rows parsed from a "
            f"file of {lines:,} lines ({100 * len(frame) / max(lines - skip, 1):.1f}% "
            f"of the data rows). Every figure from this file is understated. "
            f"Not a small month: the parser stopped.")
    elif len(frame) and len(frame) % CHUNK_ROWS == 0:
        rpt.warnings.append(
            f"{path.name}: parsed to exactly {len(frame):,} rows, "
            f"{len(frame) // CHUNK_ROWS} x the {CHUNK_ROWS:,}-row chunk size. "
            f"A real file does not end on a chunk boundary.")

    rpt.read += 1
    if not short:
        # A short frame is never the file. Caching it would serve the short
        # read on every later run as "cached", which is how nine files sat
        # at 1,500,004 rows for weeks.
        _write_parsed(frame, cached, lines, skip)
    return frame


def load(txn_dir: Path, cache_dir: Path, months: int = 12,
         anchor: pd.Timestamp | None = None) -> tuple[pd.DataFrame, LoadReport]:
    rpt = LoadReport()
    paths = discover(txn_dir, months, anchor, rpt)
    if not paths:
        rpt.warnings.append(f"no transaction files found in {txn_dir}")
        return pd.DataFrame(columns=KEEP), rpt
    frames = []
    for p in paths:
        try:
            frames.append(read_file(p, cache_dir, rpt))
            rpt.files.append(p.name)
        except Exception as exc:
            rpt.warnings.append(f"{p.name}: could not read ({type(exc).__name__}: {exc})")
    return finish(frames, rpt)


def finish(frames: list[pd.DataFrame], rpt: LoadReport) -> tuple[pd.DataFrame, LoadReport]:
    """The months as one frame, oldest first. `frames` is emptied as it goes: a month's column is let go as
    soon as it is joined, so two copies of the whole window are never held."""
    if not frames:
        return pd.DataFrame(columns=KEEP), rpt
    columns = {}
    for col in list(frames[0].columns):
        held = [f.pop(col) for f in frames]
        if col in CODED:
            columns[col] = join_codes([(h.cat.codes.to_numpy(), h.cat.categories) for h in held],
                                      ordered=col not in UNSORTED)
        else:
            columns[col] = pd.concat(held, ignore_index=True)
        del held
    frames.clear()
    df = pd.DataFrame(columns, copy=False)
    rpt.rows = len(df)
    bad_dates = int(df["transaction_date"].isna().sum())
    if bad_dates:
        rpt.warnings.append(f"{bad_dates:,} rows with an unparseable date, dropped")
        df = df[df["transaction_date"].notna()]
    blank_amounts = int(df["amount"].isna().sum())
    if blank_amounts:
        rpt.warnings.append(f"{blank_amounts:,} rows with a blank/unparseable "
                            f"amount, kept as $0 (they still count as "
                            f"transactions)")
    return df, rpt
