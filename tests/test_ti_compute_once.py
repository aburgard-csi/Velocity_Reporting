"""Work a Transaction Intelligence build does once (2026-12-03): text as codes inside the sections, one answer per
distinct description, and the decks drawn side by side. Each shortcut must give what the long way gave."""
import numpy as np
import pandas as pd
import pytest

import ti_build
from ti.compat import code_values, counts_of, distinct, month_starts, months_of, plain, str_values
from ti.core.deposits import streams
from ti.core.deposits.coded import by_account
from ti.transaction_intelligence import competition_layers as L, financial_services as F
from ti.transaction_intelligence.txn_common import leading

VALUES = ["pin ", "SIG", None, "sig", "PIN ", "ach", None, "SIG"]


@pytest.mark.parametrize("held", ["text", "codes"])
def test_codes_read_row_for_row_as_the_text(held):
    s = pd.Series(VALUES, dtype=object, index=range(10, 18))
    s = s.astype("category") if held == "codes" else s
    up = lambda v: v.str.strip().str.upper()
    got = code_values(s, up)
    assert [v for v in got if v.lower() not in ("nan", "none")] == ["PIN", "SIG", "SIG", "PIN", "ACH", "SIG"]
    assert got.index.equals(s.index) and list(got) == list(str_values(s, up))
    assert list(got.cat.categories) == sorted(set(got)), "in text order, and only the texts present"
    assert list(distinct(got)) == list(pd.unique(str_values(s, up)))
    pd.testing.assert_series_equal(counts_of(got), str_values(s, up).value_counts(), check_names=False)


def test_a_groupby_on_codes_gives_the_table_text_gives():
    df = pd.DataFrame({"a": ["y", "x", "y", "z"], "b": ["2", "1", "1", "2"], "n": [1.5, 2.0, 4.0, 8.0]})
    coded = df.assign(a=code_values(df["a"]), b=code_values(df["b"]))[df["a"] != "z"]
    for by in ("a", ["a", "b"]):
        want = df[df["a"] != "z"].groupby(by)["n"].sum()
        got = plain(coded.groupby(by, observed=True)["n"].sum())
        assert got.index.tolist() == want.index.tolist() and got.tolist() == want.tolist()
    assert not isinstance(plain(coded.groupby("a", observed=True)["n"].sum()).index, pd.CategoricalIndex)


def test_months_are_read_off_the_dates():
    d = pd.Series(pd.to_datetime(["2026-01-31 23:59", "2026-02-01 00:00", "2025-12-31 12:00", "1969-12-31 01:00"]), index=[3, 1, 2, 0])
    pd.testing.assert_series_equal(months_of(d), d.dt.to_period("M"))
    with_gap = pd.Series(pd.to_datetime(["2026-01-31", None, "2026-01-02", "2026-03-09"]))
    assert pd.Series(month_starts(with_gap)).nunique() == 2, "a missing date is no month"


def test_the_usual_day_is_the_mode_and_the_smallest_when_tied():
    rng = np.random.default_rng(7)
    acct = pd.Series(rng.integers(0, 40, 600)).astype(str)
    v = pd.Series(rng.integers(0, 7, 600))
    want = v.groupby(acct).agg(lambda x: x.mode().iloc[0])
    got = streams._usual(v, acct)
    assert got.reindex(want.index).tolist() == want.tolist()


def test_an_answer_kept_for_one_file_is_never_another_s_and_never_shared():
    asked = []

    def count(frame, tolerance=0):
        asked.append(len(frame))
        return pd.DataFrame({"acct": frame["acct"].to_numpy()[:1], "n": [len(frame)]})
    ask = by_account(count)
    a, b = pd.DataFrame({"acct": ["1", "2"]}), pd.DataFrame({"acct": ["3", "4"]})
    first = ask(a)
    first["n"] = 99
    assert ask(a)["n"].tolist() == [2], "a caller that changes its copy changes nobody else's"
    assert len(asked) == 1
    ask(b), ask(a, 5)
    assert len(asked) == 3


def test_only_groups_that_can_rank_are_kept():
    keys = code_values(pd.Series(list("aabbccdde")))
    amounts = pd.Series([500, 500, 1, 1, 300, 300, np.nan, 700, 2])
    assert set(keys[leading(keys, amounts, 2)]) == {"a", "d"}
    assert leading(keys, amounts, 9).all()


def test_the_first_word_test_never_loses_a_match():
    spec = F.load_patterns(ti_build.HERE / "ti" / "dictionaries", {})
    texts = ["ALLY BANK PMT", "PAYPAL *EBAY", "AFFIRM PAY 4", "SHAWS 1598", "", "CAPITAL ONE MOBILE PMT", "NOT ALLY", "ROCKET MORTGAGE LOAN"]
    texts = [F.normalize_core(t) for t in texts + [p for c in spec["categories"].values() for p in c["patterns"][:15]]]
    found = 0
    for name, c in spec["categories"].items():
        rx, first = F._token_regex(c["patterns"]), F._first_words(c["patterns"])
        hits = [n for n in texts if rx.search(n)]
        found += len(hits)
        assert not [n for n in hits if first.isdisjoint(n.split())], name
    assert found > 50


def test_two_institutions_that_tie_are_named_the_same_on_every_run():
    reg = {k: {"name": n, "nearest_mi": 5.0, "in_state": True, "tier": "local"} for k, n in
           (("fdic:9", "Example Bank, Inc."), ("fdic:10", "Example Bank"))}
    m = L.Matcher(reg, {}, {}, [], {"ambiguity_gap_miles": 10})
    one = m._resolve([("reg", "fdic:9"), ("reg", "fdic:10")])
    two = m._resolve([("reg", "fdic:10"), ("reg", "fdic:9")])
    assert one == two == (("reg", "fdic:10"), True)


# ---- missing values in a column that is not coded

@pytest.mark.parametrize("values", [[None, None], ["5411", None, "5411"], ["5411", float("nan")]])
def test_a_missing_value_is_its_own_text_never_another_rows(values):
    """With pandas 3's own strings astype(str) leaves None missing, and code -1 read the last text present (or nothing at
    all). A build runs under legacy_strings, where it does not; a test or a tool may not."""
    with pd.option_context("future.infer_string", True):
        got = list(code_values(pd.Series(values, dtype=object)))
    assert len(got) == len(values)
    for v, g in zip(values, got):
        assert g == "5411" if v == "5411" else g in ("nan", "None")


# ---- the decks, side by side

def _pack(tmp_path, *lenses):
    return {"client_id": "9999", "client_name": "Example CU", "period": "2026.11", "data_month": "2026-10",
            "lenses": {k: {} for k in lenses}, "metrics": {}, "warnings": []}


def _fake_draw(pack, key, out_dir, chapters=None, art="art"):
    if key == pack.get("_fails"):
        raise SystemExit("a chart failed")
    print(f"drawing {key} into {art}")
    pack.setdefault("hidden_declined", {})[key] = [{"title": key}]
    return f"{key}.pptx"


class _Here:
    """ProcessPoolExecutor's shape, run in this process on a copy of the pack, as a spawned one would be."""
    def __init__(self, max_workers=None): pass
    def __enter__(self): return self
    def __exit__(self, *a): return False

    def submit(self, fn, *args):
        import pickle
        out = fn(*pickle.loads(pickle.dumps(args)))
        return type("Job", (), {"result": staticmethod(lambda: out)})


@pytest.fixture
def drawn_here(monkeypatch):
    import concurrent.futures
    monkeypatch.setattr(concurrent.futures, "ProcessPoolExecutor", _Here)
    monkeypatch.setattr(ti_build, "draw_deck", _fake_draw)


def test_each_deck_uses_its_own_chart_folder_and_hands_back_what_it_hid(tmp_path, drawn_here, capsys):
    pack = _pack(tmp_path, "ars", "ics")
    assert ti_build.build_decks(pack, tmp_path) == ["ars.pptx", "ics.pptx", "anr.pptx"]
    assert pack["hidden_declined"] == {k: [{"title": k}] for k in ("ars", "ics", "anr")}
    assert capsys.readouterr().out.split("\n")[:3] == [f"drawing {k} into art/{k}" for k in ("ars", "ics", "anr")]


def test_a_deck_that_cannot_be_drawn_stops_the_build_with_its_reason(tmp_path, drawn_here):
    with pytest.raises(SystemExit, match="the ICS deck was not drawn: SystemExit: a chart failed"):
        ti_build.build_decks(dict(_pack(tmp_path, "ars", "ics"), _fails="ics"), tmp_path)


def test_one_deck_is_drawn_in_this_process(tmp_path, drawn_here, capsys):
    from ti import cut
    assert ti_build.build_decks(_pack(tmp_path, "ars"), tmp_path, cut.chapters_of("ars")) == ["ars.pptx"]
    assert "drawing ars into art\n" in capsys.readouterr().out


def test_the_matched_competitor_rows_are_gone_once_every_reader_has_run(monkeypatch):
    from types import SimpleNamespace
    from ti import chapters_txn as X
    held = {}
    for name in [n for n in X.T.__dict__ if callable(getattr(X.T, n)) and getattr(getattr(X.T, n), "__module__", "") == X.T.__name__]:
        def section(ctx, *_a, _n=name):
            held[_n] = "cl_parts" in ctx.shared
            return {}
        section.__name__ = name
        monkeypatch.setattr(X.T, name, section)
    X.compute_all(SimpleNamespace(txn=object(), shared={"cl_parts": 1, "cl_tools": 2}, config={}, warn=lambda m: pytest.fail(m)))
    assert held["institution_view"] and not held["merchants"] and not held["card_behavior"]


def test_groups_that_are_the_same_rows_share_memory_and_stay_apart():
    from ti.core.periods import Month
    from ti.core.subsets import build_subsets
    df = pd.DataFrame({"Acct Number": ["1", "2", "3"], "Stat Code": ["O", "O", "O"], "Date Closed": [None, None, "2026-01-05"],
                       "Business?": ["No", "No", "No"], "Debit?": ["Yes", "No", "Yes"], "Bal": [1.0, 2.0, 3.0]})
    s = build_subsets(df, {"EligibleStatusCodes": ["O"]}, Month(2026, 10))
    assert list(s.open_accounts["Acct Number"]) == list(s.eligible["Acct Number"]) == list(s.eligible_personal["Acct Number"]) == ["1", "2"]
    assert np.shares_memory(s.open_accounts["Bal"].to_numpy(), s.eligible["Bal"].to_numpy())
    s.eligible["New"] = 1
    assert "New" not in s.open_accounts and "New" not in s.eligible_personal
