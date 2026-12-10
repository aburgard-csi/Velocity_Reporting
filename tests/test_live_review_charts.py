"""Live Review's added chart types: donut, waterfall and quadrant scatter (Aaron, 2026-11-03: "I'd like to see more chart types in LR too").

The renderers live in the browser (static/live.js); these tests pin the blocks the programs hand it, where each type is used, and that
the page knows how to draw them.
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(REPO, "scripts"), os.path.join(REPO, "build"), os.path.join(REPO, "build", "ars_pipeline"), os.path.join(REPO, "tests")]

from review_page import blocks as B   # noqa: E402
from test_live_review import build, pack_root, CID   # noqa: E402,F401


def js():
    return open(os.path.join(REPO, "build", "review_page", "static", "live.js"), encoding="utf-8").read()


def walk(bs):
    for b in bs:
        if b["t"] == "variants":
            for o in b["options"]:
                yield from walk(o["blocks"])
        elif b["t"] == "drill":
            yield b["chart"]
            yield b["table"]
        else:
            yield b


def test_the_block_constructors_carry_what_the_page_draws():
    d = B.donut("d", "Loans by status", ["Funded", "Paid Off"], [3, 7], "int", center="Loans")
    assert d["t"] == "donut" and d["cats"] == ["Funded", "Paid Off"] and d["values"] == [3, 7] and d["center"] == "Loans"
    w = B.waterfall("w", "From revenue to profit", [{"key": "c0", "label": "Sep 2026", "steps": [{"label": "Revenue", "value": 10, "kind": "total"}]}], "usdk")
    assert w["t"] == "waterfall" and w["metrics"][0]["steps"][0]["kind"] == "total"
    s = B.scatter("s", "Take against Reg E", [{"name": "A", "x": 1, "y": 2, "size": 3}], "Take", "Reg E", "pct1", "pct1")
    assert s["t"] == "scatter" and s["quad"] is True and s["points"][0]["size"] == 3


def test_the_page_draws_each_new_type_and_keeps_its_axes_inside_the_data():
    src = js()
    for fn in ("function donutSVG", "function waterfallSVG", "function scatterSVG", "function niceTicks"):
        assert fn in src
    assert "{line: lineSVG, donut: donutSVG, waterfall: waterfallSVG, scatter: scatterSVG}" in src      # the dispatch
    assert 'b.t === "donut" || b.t === "waterfall" || b.t === "scatter"' in src                           # a card for each
    assert "if (v >= hi - step * 0.001) break" in src                                                     # ticks reach the last point
    assert "lo >= 0 ? Math.max(0, lo - d)" in src and "Math.min(100, hi + d)" in src                      # no negative axis, no percentage past 100


def test_the_ars_profit_bridge_is_a_waterfall_beside_the_monthly_chart(pack_root):
    model, _t, problems = build(pack_root)
    assert problems == []                                                                                 # every step traces to the P&L
    fin = next(s for s in model["programs"][0]["screens"] if s["id"] == "financial")
    view = next(b for b in fin["blocks"] if b["t"] == "variants")
    assert [o["key"] for o in view["options"]] == ["month", "bridge"]                                     # it still starts on the monthly chart
    wf = next(b for o in view["options"] for b in o["blocks"] if b["t"] == "waterfall")
    for m in wf["metrics"]:
        kinds = [s["kind"] for s in m["steps"]]
        assert kinds[0] == "total" and kinds[-1] == "total" and set(kinds[1:-1]) == {"delta"}
        assert abs(m["steps"][0]["value"] + sum(s["value"] for s in m["steps"][1:-1]) - m["steps"][-1]["value"]) < 0.51     # revenue less costs is the profit


def _cp_pack(tmp_path, status):
    packs = tmp_path / "cashplease" / "packs"
    packs.mkdir(parents=True)
    months = [{"period_month": f"2026-{m:02d}", "loans": 100, "principal": 40000.0, "interest": 1000.0,
               "funded": 90, "paid_off": 10, "overdue": 0, "charged_off": 0} for m in range(1, 10)]
    pack = {"client_id": CID, "client_name": "Test Bank", "source_file": "w.xlsx", "dda_sent": None, "report_generated": "10/12/2026 8:57:13 AM",
            "charge_off_pct": 0.04, "total": {"principal": 10.0, "interest": 3.0, "loans": 550}, "monthly": months,
            "status": status,
            "metrics": {"total_loans": 550, "total_principal": 10.0, "active_loans": 50, "active_principal": 1.0, "avg_loan_size": 40.0,
                        "loans_per_1k_dda": None, "dda_missing_reason": "no DDA count"}}
    (packs / f"{CID}_cashplease.json").write_text(json.dumps(pack), encoding="utf-8")


def test_cashplease_loans_by_status_is_a_donut(tmp_path):
    _cp_pack(tmp_path, {"Funded": {"principal": 1.0, "interest": 1.0, "loans": 50}, "Paid Off": {"principal": 9.0, "interest": 2.0, "loans": 500}})
    model, _t, problems = build(tmp_path, ("cashplease",))
    assert problems == []
    summary = model["programs"][0]["screens"][0]
    donut = next(b for b in walk(summary["blocks"]) if b["t"] == "donut")
    assert donut["cats"] == ["Funded", "Paid Off"] and donut["values"] == [50, 500]
    assert [b["t"] for b in summary["blocks"]][:2] == ["kpis", "donut"]                                   # tiles, then the chart, then the table


def test_branch_screens_offer_take_against_the_other_measure():
    import inspect
    from review_page.programs import companion, ti
    assert "B.scatter(" in inspect.getsource(companion._scorecard) and "B.scatter(" in inspect.getsource(ti._branch_gap)
    assert "len(rows) >= 4" in inspect.getsource(companion._scorecard)                                     # four branches or more: fewer make no quadrant


# ---- the chart-style refinements (docs/LIVE-REVIEW-CHART-STYLES.md section 7, items 2, 3, 4, 6 and 8) ----

def test_a_donut_carries_five_parts_at_most():
    assert B.DONUT_MAX_PARTS == 5
    assert B.donut_fits([3, 7]) and B.donut_fits([1, 2, 3, 4, 5])
    assert not B.donut_fits([1, 2, 3, 4, 5, 6])                      # six parts: ranked bars
    assert not B.donut_fits([9]) and not B.donut_fits([9, 0, None])  # one part is not a split
    assert B.donut_fits([1, 2, 0, 0, 0, 0, 3])                       # only the parts drawn (positive) count
    src = js()
    assert "DONUT_MAX = 5" in src and "items.length > DONUT_MAX" in src          # the page falls back too, for any caller that skips the check


def test_cashplease_with_more_statuses_than_a_ring_shows_ranked_bars(tmp_path):
    names = ["Funded", "Paid Off", "Overdue", "Charged Off", "Bankruptcy", "Settled"]
    loans = [50, 500, 20, 10, 3, 7]
    _cp_pack(tmp_path, {n: {"principal": 1.0, "interest": 1.0, "loans": v} for n, v in zip(names, loans)})
    model, _t, problems = build(tmp_path, ("cashplease",))
    assert problems == []
    blocks = list(walk(model["programs"][0]["screens"][0]["blocks"]))
    assert not any(b["t"] == "donut" for b in blocks)
    ch = next(b for b in blocks if b.get("id") == "cp-status-donut")
    assert ch["t"] == "bars" and ch["horizontal"] is True
    assert ch["cats"] == ["Paid Off", "Funded", "Overdue", "Charged Off", "Settled", "Bankruptcy"]   # largest first
    assert ch["series"][0]["values"] == [500, 50, 20, 10, 7, 3]                                     # the pack's own counts, nothing summed


def test_the_categorical_palette_has_no_gold_and_steel_clears_three_to_one():
    src = js()
    assert 'var PAL = ["navy", "orange", "steel", "teal", "tick"]' in src
    css = open(os.path.join(REPO, "build", "review_page", "static", "live.css"), encoding="utf-8").read()
    light = css.split("--c-steel:")[1][:7]
    assert light == "#7595B3"

    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    assert (1.05) / (lum(light) + 0.05) >= 3.0                                                  # against the white chart surface
    assert ".chart .slice{stroke:var(--surface);stroke-width:1.5}" in css                       # slices part on a surface-coloured border


def test_presenting_draws_chart_text_at_15px_and_measures_it_there():
    css = open(os.path.join(REPO, "build", "review_page", "static", "live.css"), encoding="utf-8").read()
    assert "html.present .chart text{font-size:15px}" in css and "html.present .legend{font-size:15px}" in css
    src = js()
    assert "function tk() { return S.present ? 15 : 12; }" in src
    assert "textW(c, 12)" not in src and "textW(x.s.label, 12)" not in src and "textW(p.name, 12)" not in src   # never measured smaller than drawn
    assert "font-size:11.5px" not in src and "font-size:11px" not in src                                     # no inline size under the floor


def test_the_peer_strip_axis_is_round_and_never_below_zero():
    src = js()
    body = src.split("function stripSVG")[1].split("function emptyBox")[0]
    assert "var st = niceTicks(lo, hi, 4)" in body
    assert "lo >= 0 ? Math.max(0, lo - span * 0.06)" in body
    assert "lo + (hi - lo) * k / 4" not in body                                                  # the old evenly split, unrounded ticks


def test_the_quadrant_names_only_the_points_low_on_both():
    body = js().split("function scatterSVG")[1].split("function drawCharts")[0]
    assert "var named = b.quad ? order.filter(function (p) { return p.x < mx && p.y < my; }) : order.slice(0, 16);" in body
    assert '"var(--c-tick)"' in body and " rest" in body                                         # the rest grey, no name
