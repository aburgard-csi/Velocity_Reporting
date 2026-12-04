"""Accounts as numbers in the deposits chapter, and answers asked for once, give what matching account text gave (2026-12-04).

`fn.__wrapped__` is the function as it was, run on the account text itself."""
import numpy as np
import pandas as pd
import pytest

from ti.core.deposits import behaviour as B
from ti.core.deposits import coded as C
from ti.core.deposits import daily as D
from ti.core.deposits import streams as S
from ti import lens, txn_sections
from ti.core.market import institutions
from ti.monthly_analysis import ics
from ti.transaction_intelligence import competition_layers_modules as CLM
from ti.transaction_intelligence import financial_services as FS
from ti.transaction_intelligence import merchants as M

ASOF = pd.Timestamp("2026-10-31")


def _deposits(n_accounts=400, seed=5, dtype=object):
    """Payrolls, transfers and one-offs, the rows in no order, ids whose text order is not their number order."""
    rng = np.random.default_rng(seed)
    rows = []
    for a in rng.choice(100_000, n_accounts, replace=False):
        base, step = rng.uniform(200, 3000), int(rng.choice([7, 14, 15, 30, 41]))
        for d in range(int(rng.integers(0, step)), 360, step):
            rows.append((str(a), d, round(base * rng.normal(1, 0.08), 2)))
        for d in rng.integers(0, 360, rng.integers(0, 12)):
            rows.append((str(a), int(d), round(float(rng.exponential(400)), 2)))
    f = pd.DataFrame(rows, columns=["acct", "day", "dep_amount"]).sample(frac=1, random_state=seed)
    f["date"] = pd.Timestamp("2025-11-01") + pd.to_timedelta(f.pop("day"), unit="D")
    f["dep_count"] = 1
    f["acct"] = f["acct"].astype(dtype)
    return f


CALLS = [(B.cadence, ()), (B.milestones, (ASOF,)), (B.stopped, (ASOF,)), (S.dominant_stream, ()), (S.income_shape, ())]


@pytest.mark.parametrize("dtype", [object, "str"])
@pytest.mark.parametrize("fn,args", CALLS, ids=lambda v: getattr(v, "__name__", ""))
def test_numbers_give_what_the_text_gave(fn, args, dtype):
    f = _deposits(dtype=dtype)
    pd.testing.assert_frame_equal(fn(f, *args), fn.__wrapped__(f, *args), check_exact=True)


@pytest.mark.parametrize("fn,args", CALLS, ids=lambda v: getattr(v, "__name__", ""))
def test_numbers_and_empty_and_blank_accounts_are_left_as_they_are(fn, args):
    f = _deposits(60)
    f["acct"] = f["acct"].astype(np.int64)
    blank = _deposits(60)
    blank.iloc[:5, blank.columns.get_loc("acct")] = None
    for frame in (f, f.iloc[0:0], blank):
        pd.testing.assert_frame_equal(fn(frame, *args), fn.__wrapped__(frame, *args), check_exact=True)


def test_windfalls_and_the_daily_series_match_the_text(monkeypatch):
    f = _deposits()
    usual = f.groupby("acct")["dep_amount"].median().iloc[::3]
    usual = pd.concat([usual, pd.Series([50.0], index=["not in the file"])])
    got = [B.windfalls(f), B.windfalls(f, reference=usual), D.daily(f)]
    for module in (B, D):
        monkeypatch.setattr(module, "coded", lambda frame: (frame, None))
    for a, b in zip(got, [B.windfalls(f), B.windfalls(f, reference=usual), D.daily(f)]):
        pd.testing.assert_frame_equal(a, b, check_exact=True)


def test_an_answer_is_worked_out_once_and_each_caller_gets_its_own():
    asked = []

    @C.by_account
    def count(frame, least=1):
        asked.append(least)
        return frame.groupby("acct").size().rename("n").reset_index()

    f = _deposits(30)
    first = count(f)
    first["n"] = 0
    again = count(f, least=1)                                  # the default written out is the same question
    assert asked == [1] and (again["n"] > 0).all()
    count(f, 2)
    count(_deposits(30, seed=6), 2)                            # another argument, another file
    assert asked == [1, 2, 2]


def test_at_gives_what_loc_gives():
    idx = [7, 3, 11]
    for s in (pd.Series([1.0, np.nan, 3.0], index=idx), pd.Series([True, False, True], index=idx),
              pd.Series(["a", "b", "c"], index=idx), pd.Series([4, 5, 6], index=idx)):
        held = ics._at(s)
        for i in idx:
            assert type(held[i]) is type(s.loc[i]) and (held[i] == s.loc[i] or pd.isna(s.loc[i]))
    days = pd.Series(pd.to_datetime(["2026-01-01", None, "2026-03-01"]), index=idx)
    assert [pd.isna(ics._at(days)[i]) for i in idx] == [False, True, False]


def test_a_second_pass_over_the_largest_client_reuses_the_first():
    assert FS._normalized.cache_info().maxsize >= 2 * 1_450_000     # 1100's distinct texts, and their cores
    for text in ("COINBASE INC", "first light f.c.u.", " VENMO *X "):
        assert FS.normalize_core(text) == FS._normalize(text)


def test_active_accounts_a_month_are_the_distinct_accounts():
    rng = np.random.default_rng(2)
    n = 6_000
    sub = pd.DataFrame({"acct": rng.choice([f"a{i}" for i in range(250)], n), "amt": rng.gamma(2, 30, n).round(2),
                        "date": pd.Timestamp("2026-01-01") + pd.to_timedelta(rng.integers(0, 300, n), unit="D"),
                        "type": rng.choice(["PIN", "SIG"], n), "inst": rng.choice(["X", None], n)})
    sets = {"some": {f"a{i}" for i in range(0, 250, 3)}, "gone": {"nobody"}}
    for r in CLM.trend(sub, sets):
        m = sub[sub["date"].dt.strftime("%Y-%m") == r["month"]]
        m = m if r["group"] == "all" else m[m["acct"].isin(sets[r["group"]])]
        assert r["active"] == m["acct"].nunique() and r["dollars"] == round(float(m["amt"].sum()))


def test_a_merchant_key_is_sorted_into_a_bucket_once_and_other_buckets_keep_their_own():
    card = pd.DataFrame({"merchant_key": ["SHELL OIL", "KROGER", "SHELL OIL", "NAMELESS"]})
    one = {"keyword_buckets": {"Fuel": ["SHELL"], "Grocery": {"words": ["KROGER"]}}}
    two = {"keyword_buckets": {"Sea": ["SHELL"]}}
    for spec, want in ((one, ["Fuel", "Grocery", "Fuel", "Other"]), (two, ["Sea", "Other", "Sea", "Other"])) * 2:
        assert M._categorize(card, spec, lambda _m: None)[0].tolist() == want


def test_the_bank_list_is_read_once(monkeypatch, tmp_path):
    reads = []
    monkeypatch.setattr(institutions, "load_book", lambda cache: reads.append(cache) or object())
    monkeypatch.setattr(txn_sections, "_BOOKS", {})
    assert txn_sections._book(tmp_path) is txn_sections._book(tmp_path) and len(reads) == 1


def test_only_the_clients_own_lists_are_asked_about(monkeypatch, tmp_path):
    for name in ("1766-2026.10-ICS-Direct Mail.xlsx", "1766-2026.11-ICS-Direct Mail.xlsx", "~$1766-2026.12-Direct Mail.xlsx",
                 "1800-2026.12-ICS-Direct Mail.xlsx", "11766-2026.12-Direct Mail.xlsx"):
        (tmp_path / name).write_text("x")
    (tmp_path / "1766-2026.12-Direct Mail.xlsx").mkdir()           # a folder with a list's name is not a list
    asked = []
    is_file = lens.Path.is_file
    monkeypatch.setattr(lens.Path, "is_file", lambda p, **k: asked.append(p.name) or is_file(p, **k))
    assert lens._newest(tmp_path, "1766", r"direct mail.*\.xlsx?$").name == "1766-2026.11-ICS-Direct Mail.xlsx"
    assert len(asked) == 3 and all(n.startswith("1766") for n in asked)
