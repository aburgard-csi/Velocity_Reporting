"""Each Transaction Intelligence speed-up gives what the code it replaced gave (2026-12-03).

Every test runs the old way beside the new one on synthetic data, so a later change that makes the shortcut
answer differently fails here, not in a client's figures."""
import numpy as np
import pandas as pd
import pytest

from ti import compat, odd
from ti.core import subsets
from ti.monthly_analysis import stressors
from ti.transaction_intelligence import attrition_behaviors as AB
from ti.transaction_intelligence import financial_services as FS
from ti.transaction_intelligence import lens as L

import ti_build


def _old_code_values(s):
    """code_values as it stood before its shortcut (the general path)."""
    uniq = np.append(np.asarray(s.cat.categories.astype(str), dtype=object), "nan")
    codes = s.cat.codes.to_numpy()
    seen = np.zeros(len(uniq), dtype=bool)
    seen[codes] = True
    texts = pd.Index(np.unique(uniq[seen]), dtype=object)
    lookup = np.full(len(uniq), -1, dtype=np.int32)
    lookup[seen] = texts.get_indexer(uniq[seen])
    return pd.Series(pd.Categorical.from_codes(lookup[codes], texts), index=s.index, name=s.name)


def _sorted_cat(values, unused=()):
    cats = pd.Index(sorted(set(v for v in values if v is not None) | set(unused)), dtype=object)
    return pd.Series(pd.Categorical(values, categories=cats), name="primary_account_num")


@pytest.mark.parametrize("values,unused", [
    (["b", "a", "c", "a"], ()),                     # every category used
    (["b", "a", "b"], ("zz", "aa")),                # categories no row uses
    (["b", None, "a"], ()),                         # a missing row: the general path
])
def test_code_values_shortcut_matches_the_general_path(values, unused):
    s = _sorted_cat(values, unused)
    s.index = pd.RangeIndex(10, 10 + len(s))
    got, want = compat.code_values(s), _old_code_values(s)
    assert list(got.cat.categories) == list(want.cat.categories)
    assert got.cat.codes.tolist() == want.cat.codes.tolist() and got.index.equals(want.index) and got.name == want.name


def test_code_values_shortcut_leaves_unsorted_categories_to_the_general_path():
    s = pd.Series(pd.Categorical(["b", "a"], categories=pd.Index(["b", "a"], dtype=object)))
    got = compat.code_values(s)
    assert list(got.cat.categories) == ["a", "b"] and got.cat.codes.tolist() == [1, 0]


def test_codes_in_and_n_distinct_match_isin_and_nunique():
    rng = np.random.default_rng(1)
    s = _sorted_cat(list(rng.choice(["a", "b", "c", "d", None], 500)), unused=("e",))
    for ids in (["a"], ["b", "e", "x"], [], ["a", np.nan]):
        mask = compat.codes_in(s, ids)
        assert mask.tolist() == s.isin(ids).tolist()
        assert compat.n_distinct(s, mask) == int(s[mask].nunique())
    assert compat.n_distinct(s) == int(s.nunique())


def _old_family_table(df, groups, top=15):
    acct = compat.code_values(df["primary_account_num"])
    amt = df["amount"].abs()
    rows = []
    for value, ids in groups.items():
        mask = acct.isin(ids)
        n = int(acct[mask].nunique())
        if not n:
            continue
        rows.append([value, n, int(mask.sum()), round(float(amt[mask].sum()))])
    rows.sort(key=lambda r: -r[1])
    return rows[:top]


class _Lenses:
    def __init__(self, groups):
        self.groups = groups

    def family(self, _name):
        return self.groups


def test_family_table_one_pass_matches_a_mask_per_value():
    rng = np.random.default_rng(7)
    accts = [f"{i:05d}" for i in range(300)]
    rows = 20_000
    df = pd.DataFrame({"primary_account_num": _sorted_cat(list(rng.choice(accts + [None], rows))),
                       "amount": rng.normal(40, 90, rows).round(2) * 1.37})
    df.loc[rng.choice(rows, 50), "amount"] = np.nan
    groups = {f"B{k}": pd.Index(accts[k::7] + ([f"gone{k}"] if k % 2 else []), dtype=object) for k in range(7)}
    groups["Empty"] = pd.Index(["nobody"], dtype=object)
    assert L.family_table(df, _Lenses(groups), "branch") == _old_family_table(df, groups)
    overlap = dict(groups, Again=groups["B0"][:3])          # an account in two values: the mask-per-value path
    assert L.family_table(df, _Lenses(overlap), "branch") == _old_family_table(df, overlap)


def test_months_present_matches_period_strings():
    dates = pd.Series(pd.to_datetime(["2026-01-31", "2026-03-01", None, "2025-12-15"]))
    assert ti_build._months_present(dates) == set(dates.dt.to_period("M").astype(str)) - {"NaT"}
    assert ti_build._months_present(pd.Series(pd.to_datetime([]))) == set()


def _old_norm(series):
    return series.fillna("").astype(str).str.replace("\x00", "", regex=False).str.strip()


def test_norm_by_value_matches_row_by_row():
    rng = np.random.default_rng(3)
    s = pd.Series(rng.choice([" Y", "N\x00", "y ", None, "", "NU 5+"], 30_000), index=pd.RangeIndex(5, 30_005), name="Mail")
    got = subsets.norm(s)
    assert got.equals(_old_norm(s)) and got.name == "Mail" and got.dtype == object
    mixed = pd.Series(([1, 1.0, True, "1"] * 3000), dtype=object)     # 1, 1.0 and True compare equal: row by row
    assert subsets.norm(mixed).tolist() == _old_norm(mixed).tolist()


def test_stressor_names_match_iterrows():
    flags = pd.DataFrame({"a": [True, False, True], "b": [True, True, False]})
    names = list(flags.columns)
    labels = {"a": "Alpha", "b": "Beta"}
    old = ["; ".join(labels[n] for n in names if row[n]) for _, row in flags.iterrows()]
    new = ["; ".join(lab for lab, hit in zip([labels[n] for n in names], row) if hit)
           for row in flags[names].to_numpy(dtype=object).tolist()]
    assert new == old == ["Alpha; Beta", "Beta", "Alpha"]
    assert "iterrows" not in open(stressors.__file__, encoding="utf-8").read()


def _old_compare(cat, grp, outcome, eligible):
    rows = []
    for family, label, has, among in cat:
        for key, _lab, inside in grp:
            base = eligible & inside & among
            w, wo = base & has, base & ~has
            n, m = int(w.sum()), int(wo.sum())
            hit, miss = int((outcome & w).sum()), int((outcome & wo).sum())
            ratio = (round((hit / n) / (miss / m), 2) if n >= AB.MIN_BASE and m >= AB.MIN_BASE
                     and min(hit, miss) >= AB.MIN_EVENTS else None)
            rows.append([family, label, key, n, hit, AB._pct(hit, n), AB._pct(miss, m), ratio])
    return rows


def test_compare_matrix_counts_match_the_masks():
    rng = np.random.default_rng(11)
    n = 5_000
    cat = [("f", f"b{i}", rng.random(n) < p, rng.random(n) < 0.9) for i, p in enumerate((0.05, 0.3, 0.6, 0.0))]
    grp = [("all", "All", np.ones(n, bool)), ("half", "Half", rng.random(n) < 0.5)]
    outcome, eligible = rng.random(n) < 0.08, rng.random(n) < 0.8
    assert AB.compare(cat, grp, outcome, eligible) == _old_compare(cat, grp, outcome, eligible)
    assert AB.compare([], grp, outcome, eligible) == []


def test_normalize_core_kept_answers_match_and_never_fold_types():
    for s in ("Navy Federal Credit Union", "BANK OF AMERICA N.A.", "progressive *insurance"):
        assert FS.normalize_core(s) == FS._normalize(s)
    assert FS.normalize_core(1) == "1" and FS.normalize_core(True) == "TRUE"      # 1 == True: not one cache entry


def _raw():
    return pd.DataFrame({"Acct Number": ["1", "2", None, "4"], "Branch": [1.0, np.nan, 3.0, 4.0],
                         "Mail": [None, "NU 5+", np.nan, "TH"], "Count": [1, 2, 3, 4]})


def test_odd_copy_reads_back_the_frame_the_csv_gave(tmp_path, monkeypatch):
    monkeypatch.setenv("TI_CACHE_DIR", str(tmp_path / "cache"))
    z = tmp_path / "1234_ODDD.zip"
    z.write_bytes(b"zip")
    raw = odd._restore(_raw())                                 # the csv reader gives NaN, never None
    said = []
    odd._keep_raw("1234", z, raw, "1234-odd.csv", said.append)
    back, member = odd._cached_raw("1234", z)
    assert said == [] and member == "1234-odd.csv" and odd._same_frame(raw, back)
    assert back["Mail"].map(type).tolist() == raw["Mail"].map(type).tolist()      # NaN, not None
    z.write_bytes(b"a newer zip")                              # another size: the old copy is not used
    assert odd._cached_raw("1234", z) == (None, None)


def test_odd_copy_is_not_kept_when_it_would_read_back_differently(tmp_path, monkeypatch):
    monkeypatch.setenv("TI_CACHE_DIR", str(tmp_path / "cache"))
    z = tmp_path / "1234_ODDD.zip"
    z.write_bytes(b"zip")
    mixed = pd.DataFrame({"Code": pd.Series(["1", 1, "x", 2.5], dtype=object)})
    said = []
    odd._keep_raw("1234", z, mixed, "m.csv", said.append)
    assert said and "not kept" in said[0]
    assert odd._cached_raw("1234", z) == (None, None)


def test_same_frame_tells_text_from_numbers():
    a = pd.DataFrame({"x": pd.Series(["1", "2"], dtype=object)})
    b = pd.DataFrame({"x": pd.Series([1, "2"], dtype=object)})
    assert odd._same_frame(a, a.copy()) and not odd._same_frame(a, b)


# ---------------------------------------------------------------------------
# 2026-12-04: the ICS comparison block's lookups, the cohort sums, the kept description cores
# ---------------------------------------------------------------------------

def _ics_odd(n=3000):
    """The harness ODD with ICS stamps, sources and closures, and openings recent enough to measure."""
    import ti_v5_harness as harness
    from ti.core.odd_transform import transform_odd
    rng = np.random.default_rng(11)
    raw = harness.make_odd("Jul26", n=n, seed=5)
    anchor_end = pd.Timestamp(2026, 7, 31)
    raw["Date Opened"] = pd.to_datetime(rng.integers(-560, -5, n), unit="D", origin=anchor_end)
    gone = rng.random(n) < .15
    raw["Date Closed"] = raw["Date Opened"].where(~gone) + pd.to_timedelta(rng.integers(20, 300, n), unit="D")
    raw.loc[~gone, "Date Closed"] = pd.NaT
    raw["ICS Account"] = rng.choice(["Y", "N"], n, p=[.35, .65])
    raw["DM-REF Source"] = np.where(raw["ICS Account"] == "Y", rng.choice(["DM", "REF"], n), "")
    raw["Account Holder Age"] = rng.integers(18, 90, n)
    enriched, _ = transform_odd(raw)
    return enriched, dict(harness.CONFIG, ICSDMCost="40", ICSRefCost="25")


def _json(m):
    import json
    return json.dumps(m, sort_keys=True, default=str)


def test_ics_compare_block_gives_what_series_loc_gave(monkeypatch):
    from ti.monthly_analysis import ics
    import ti_v5_harness as harness
    df, config = _ics_odd()
    new, said = harness.compute(df, config)
    assert not [w for w in said if w.startswith("ics failed")]                  # the harness keeps going past a failure
    assert "ics_cmp_quality" in new and new["ics_cmp_bases"]["ics"] > 100       # the block ran, on real numbers
    monkeypatch.setattr(ics, "_by_label", lambda s: s.loc)
    monkeypatch.setattr(ics, "_by_cell", lambda f: (lambda i, c: f.at[i, c]))
    old, _ = harness.compute(df, config)
    assert _json(new) == _json(old)


def test_by_label_and_by_cell_read_what_loc_and_at_read():
    from ti.monthly_analysis import ics
    s = pd.Series([1.5, np.nan, 3.0], index=[10, 20, 30])
    got = ics._by_label(s)
    for i in s.index:
        a, b = got[i], s.loc[i]
        assert type(a) is type(b) and (a == b or (pd.isna(a) and pd.isna(b)))
    frame = pd.DataFrame({0: [1, 2, 3], 1: [0.5, 1.5, np.nan]}, index=[7, 8, 9])
    cell = ics._by_cell(frame)
    assert all(type(cell(i, c)) is type(frame.at[i, c]) for i in frame.index for c in frame.columns)
    dup = pd.Series([1, 2], index=[5, 5])                                       # a repeated label keeps .loc
    assert ics._by_label(dup) is not None and list(ics._by_label(dup)[5]) == [1, 2]


@pytest.mark.parametrize("dtype", ["float64", "float32", "int64", "int32", "object"])
def test_cohort_column_total_is_series_sum_to_the_bit(dtype):
    from ti.monthly_analysis.cohort import _Column
    rng = np.random.default_rng(4)
    for n in (0, 7, 129, 5000):
        raw = rng.gamma(2, 55.37, n)
        if dtype.startswith("float"):
            raw[rng.random(n) < .1] = np.nan
            s = pd.Series(raw.astype(dtype))
        elif dtype == "object":
            s = pd.Series(raw.round(2), dtype=object)
        else:
            s = pd.Series(raw.astype(np.int64).astype(dtype))
        col = _Column(s)
        for _ in range(5):
            mask = rng.random(n) < .4
            assert col.total(mask) == float(s[mask].sum())


def test_cohort_gives_what_series_selection_gave(monkeypatch):
    from ti.monthly_analysis import cohort
    import ti_v5_harness as harness
    from ti.core.odd_transform import transform_odd
    df, _ = transform_odd(harness.make_odd("Jul26", n=2000, seed=9))
    new, said = harness.compute(df, harness.CONFIG)
    assert not [w for w in said if w.startswith("cohort failed")]
    assert new.get("cohort_seg_detail") and new.get("cohort_spend_by_tier")
    monkeypatch.setattr(cohort._Column, "total", lambda self, mask: float(self.values[mask].sum()))
    old, _ = harness.compute(df, harness.CONFIG)
    assert _json(new) == _json(old)


def test_normalize_core_keeps_its_first_answers(monkeypatch):
    monkeypatch.setattr(FS, "_NORMALIZED", {})
    monkeypatch.setattr(FS, "_NORMALIZED_MAX", 3)
    texts = ["A B", "Chase  Card", "x-y", "QUITE NEW", "z"]
    for _ in range(2):                                  # the second pass finds the first three kept
        assert [FS.normalize_core(t) for t in texts] == [FS._normalize(t) for t in texts]
    assert list(FS._NORMALIZED) == texts[:3]
    assert FS._NORMALIZED["A B"] is texts[0]             # an answer equal to its text is the text itself
