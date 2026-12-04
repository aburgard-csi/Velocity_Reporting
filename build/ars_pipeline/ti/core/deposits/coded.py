"""The deposits file with each account as a number, and answers kept while the same file is asked about again.

A large client's file is millions of rows (1100: 8 million), and every sort, group and join in this package matched its
account ids as text. Here each id is its place in the ids' own sort order, so a sort or a group gives the same order,
the same rows together and the same figures, and only the few accounts in an answer are ever spelled out again.
"""
from __future__ import annotations

import functools
import inspect

import pandas as pd

_last: list = []          # [the frame, its length, the same frame with numbers, the ids in order]


def coded(frame: pd.DataFrame):
    """(the frame with `acct` as numbers, the ids they stand for); (the frame, None) when it holds numbers already."""
    acct = frame["acct"]
    if not len(frame) or pd.api.types.is_numeric_dtype(acct) or acct.isna().any():
        return frame, None
    if not (_last and _last[0] is frame and _last[1] == len(frame)):
        codes, ids = pd.factorize(acct, sort=True)
        _last[:] = [frame, len(frame), frame.assign(acct=codes), ids]
    return _last[2], _last[3]


def spelled(out: pd.DataFrame, ids) -> pd.DataFrame:
    """An answer's `acct` as the ids the file holds."""
    if ids is not None and len(out):
        out["acct"] = ids.take(out["acct"].to_numpy())
    return out


def by_account(fn):
    """`fn(frame, *args)` -> a frame with one row per `acct`, worked out on the numbers. The last answer is kept while the
    same file and arguments are asked about again (the deposits chapter asks for the milestones five times, the streams
    five and the income shape three); every caller gets its own copy."""
    last: list = []                                            # [the frame with numbers, the arguments, the answer]
    asks = inspect.signature(fn)

    @functools.wraps(fn)
    def ask(frame, *args, **kwargs):
        numbers, ids = coded(frame)
        given = asks.bind(frame, *args, **kwargs)
        given.apply_defaults()                                 # a default left out or written out is the same question
        key = (len(numbers), *list(given.arguments.values())[1:])
        if not (last and last[0] is numbers and last[1] == key):
            last[:] = [numbers, key, fn(numbers, *key[1:])]
        return spelled(last[2].copy(), ids)
    return ask
