"""
compat.py — run the ported v5 code under the pandas 2 behaviour it was written for.

v5 runs pandas 2.3; this repo runs pandas 3. Two differences change what the ported code computes,
and both are restored here, for the duration of a with-block, never process-wide:

  * Strings. Pandas 3 infers a dedicated string dtype, under which `astype(str)` keeps a missing
    value missing where pandas 2 wrote the text "nan". v5 cleans up "nan" after `astype(str)` in
    many places, so under pandas 3 those rows silently drop out: the parity check caught it on the
    first transaction section (1761's field 9 / field 11 counts came back empty where v5 counted
    9,261,674 blank values). Restored with `future.infer_string = False`.
  * `pd.to_datetime(None)`. Pandas 2 returns None; pandas 3 returns NaT. v5 writes
    `pd.to_datetime(df.get("Date Opened"), errors="coerce")` and then tests `is not None`, so with
    the column absent pandas 3 raised `'NaTType' object has no attribute 'notna'` where v5 skipped
    the cut (retention, 2026-10-23; 24 call sites in v5). Restored by answering None for None.

The cut's entry points (`ti_build.py`, `scripts/ti_parity.py`) run everything inside
`legacy_strings()`, frame loading included, and only `test_ti_*` tests get it (tests/conftest.py).
In a build `ti_build.py` is its own process, so nothing of Aaron's ever runs under it.

`str_values` is `astype(str)` on a categorical column done once per category (issue #161).
"""
import contextlib

import numpy as np
import pandas as pd


def str_values(s: pd.Series, fn=None) -> pd.Series:
    """`s.astype(str)`, then `fn` (a `.str` step such as upper or strip), row for row the same,
    without the full-width copy.

    The loader keeps transaction_type, merchant_key, mcc_code and the other repeated fields as
    categoricals. Under pandas 2 semantics `Categorical.astype(str)` first builds a fixed-width
    numpy string array over EVERY row (4 bytes x the longest value x rows) and only then boxes it:
    1100 Rally's 46,941,130 rows of merchant_key asked for 8.39 GiB at once and the build stopped
    with a MemoryError in financial_services (James Gilmore, 2026-11-13, issue #161). Here the
    categories are cast (and `fn` run) once each, a missing value becoming "nan" exactly as
    astype(str) writes it, and every row points at its category's string.
    """
    if isinstance(s.dtype, pd.CategoricalDtype) and not pd.get_option("future.infer_string"):
        cats = np.asarray(s.cat.categories.astype(str), dtype=object)
        vals = pd.Series(np.append(cats, "nan"), dtype=object)      # code -1 (missing) -> "nan"
        if fn is not None:
            vals = fn(vals)
        vals = np.asarray(vals, dtype=object)
        return pd.Series(vals[s.cat.codes.to_numpy()], index=s.index, name=s.name, dtype=object)
    out = s.astype(str)
    return fn(out) if fn is not None else out


def _sorted_codes(s: pd.Series, codes: np.ndarray):
    """`code_values(s)` without sorting or hashing any text, when the answer is already in `s`: an unordered
    categorical of plain strings, its categories sorted and unique (the loader's `join_codes` makes them so), no row
    missing. The result keeps the categories some row uses, renumbered in the same order. None when `s` is not
    like that, and `code_values` takes its general path."""
    cats = s.cat.categories
    if (s.cat.ordered or cats.dtype != object or not len(codes) or codes.min() < 0
            or not cats.is_unique or not cats.is_monotonic_increasing or cats.inferred_type != "string"):
        return None
    seen = np.bincount(codes, minlength=len(cats)).astype(bool)
    if seen.all():
        return pd.Series(pd.Categorical.from_codes(codes, cats), index=s.index, name=s.name)
    lookup = (np.cumsum(seen) - 1).astype(np.int32)
    return pd.Series(pd.Categorical.from_codes(lookup[codes], cats[seen]), index=s.index, name=s.name)


def codes_in(s: pd.Series, ids) -> np.ndarray:
    """`s.isin(ids).to_numpy()` for a categorical `s`, with one lookup per category instead of one per row."""
    if not isinstance(s.dtype, pd.CategoricalDtype):
        return s.isin(ids).to_numpy()
    hit = np.append(s.cat.categories.isin(ids), False)       # code -1 (missing) reads the last entry
    if pd.isna(pd.Index(ids)).any():
        hit[-1] = True
    return hit[s.cat.codes.to_numpy()]


def n_distinct(s: pd.Series, mask=None) -> int:
    """`s[mask].nunique()` for a categorical `s`: the categories some selected row uses, missing values left out."""
    if not isinstance(s.dtype, pd.CategoricalDtype):
        return int((s if mask is None else s[mask]).nunique())
    codes = s.cat.codes.to_numpy()
    if mask is not None:
        codes = codes[np.asarray(mask, dtype=bool)]
    codes = codes[codes >= 0]
    return int(np.count_nonzero(np.bincount(codes, minlength=len(s.cat.categories)))) if len(codes) else 0


def code_values(s: pd.Series, fn=None) -> pd.Series:
    """The rows `str_values(s, fn)` gives, held as codes: a categorical whose categories are the texts present, in
    text order (so a groupby lists them as text would), a missing value the text "nan".

    isin, ==, nunique and groupby then work on one small integer a row. Pass observed=True to a groupby, and
    take `plain()` of its result before indexing it with account ids."""
    if not isinstance(s.dtype, pd.CategoricalDtype) or pd.get_option("future.infer_string"):
        text = np.array(str_values(s, fn), dtype=object)
        text[pd.isna(text)] = "nan"             # pandas 3 leaves a missing value missing through astype(str)
        codes, uniq = pd.factorize(text)
        uniq = np.asarray(uniq, dtype=object)
    else:
        codes = s.cat.codes.to_numpy()
        fast = _sorted_codes(s, codes) if fn is None else None
        if fast is not None:
            return fast
        uniq = np.append(np.asarray(s.cat.categories.astype(str), dtype=object), "nan")      # code -1 reads the last entry
        if fn is not None:
            uniq = np.asarray(fn(pd.Series(uniq, dtype=object)), dtype=object)
    seen = np.zeros(len(uniq), dtype=bool)
    seen[codes] = True
    texts = pd.Index(np.unique(uniq[seen]) if seen.any() else np.array([], dtype=object), dtype=object)
    lookup = np.full(len(uniq), -1, dtype=np.int32)
    lookup[seen] = texts.get_indexer(uniq[seen])
    return pd.Series(pd.Categorical.from_codes(lookup[codes], texts), index=s.index, name=s.name)


def plain(x):
    """`x` with its categorical index labels (a groupby on codes) as ordinary text."""
    if isinstance(x.index, pd.MultiIndex):
        levels = [np.asarray(x.index.get_level_values(i)) if isinstance(x.index.levels[i], pd.CategoricalIndex)
                  else x.index.get_level_values(i) for i in range(x.index.nlevels)]
        x.index = pd.MultiIndex.from_arrays(levels, names=x.index.names)
    elif isinstance(x.index, pd.CategoricalIndex):
        x.index = pd.Index(np.asarray(x.index), dtype=object, name=x.index.name)
    return x


def distinct(s: pd.Series) -> pd.Index:
    """The distinct values in the order first seen, as ordinary text."""
    return pd.Index(np.asarray(s.unique()), dtype=object)


def counts_of(s: pd.Series) -> pd.Series:
    """`value_counts` of a coded column, its ties in the order text gives them (first seen first)."""
    counts = pd.Series(s.cat.codes.to_numpy()).value_counts()
    counts.index = pd.Index(np.asarray(s.cat.categories, dtype=object)[counts.index.to_numpy()], dtype=object)
    return counts


def months_of(dates: pd.Series) -> pd.Series:
    """`dates.dt.to_period("M")`, read straight off the month the stored value falls in."""
    ordinals = dates.to_numpy().astype("datetime64[M]").astype(np.int64)
    return pd.Series(pd.arrays.PeriodArray(ordinals, dtype=pd.PeriodDtype("M")), index=dates.index, name=dates.name)


def month_starts(dates: pd.Series) -> np.ndarray:
    """The first day of each date's month, for counting months in a group (a missing date is no month)."""
    return dates.to_numpy().astype("datetime64[M]").astype("datetime64[ns]")


@contextlib.contextmanager
def legacy_strings():
    original = pd.to_datetime

    def to_datetime(arg, *args, **kwargs):
        return None if arg is None else original(arg, *args, **kwargs)

    with pd.option_context("future.infer_string", False):
        pd.to_datetime = to_datetime
        try:
            yield
        finally:
            pd.to_datetime = original
