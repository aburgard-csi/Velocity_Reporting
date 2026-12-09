"""Live Review's "Compare with" switch on the peer strips: all clients, Fed district, regulator, region (Aaron, 2026-12-09).

Synthetic clients only: 9999 is the client and 7001-7012 are invented peers. The groups come from stand-in readers: no
share is read here.
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(REPO, "scripts"), os.path.join(REPO, "build"), os.path.join(REPO, "build", "ars_pipeline")]

from review_page import peer_groups as PG, peers, registry        # noqa: E402
from review_page.trace import Tracer, audit                       # noqa: E402

ME = "9999"
IDS = [str(7000 + i) for i in range(1, 13)]
SPEC = {"key": "m", "label": "Reg E opt-in", "fmt": "pct1", "higher": True}


def _pool():
    rows = [{"id": cid, "point": {"m": 20.0 + 3 * i}, "series": {}} for i, cid in enumerate(IDS)]
    return {"n_pool": len(rows), "me": {"point": {"m": 40.0}, "series": {}}, "peers": rows, "pull": "2026-12-01"}


# 9999: Kansas City, NCUA, Midwest. Seven peers share the region, six the regulator, three the district; one has nothing on file.
PROFILES = {ME: {"fed": "Kansas City", "regulator": "NCUA", "region": "Midwest"}}
for i, cid in enumerate(IDS):
    PROFILES[cid] = {"fed": "Kansas City" if i < 3 else "Dallas", "regulator": "NCUA" if i < 6 else "OCC",
                     "region": "Midwest" if i < 7 else "South"}
PROFILES[IDS[-1]] = {"fed": None, "regulator": None, "region": None}


def _screen(monkeypatch, profiles=PROFILES, client_id=ME):
    monkeypatch.setattr(PG, "profiles", lambda ids: {PG._cid(k): profiles.get(PG._cid(k), {}) for k in ids})
    t = Tracer()
    return peers.peers_screen(t, "ARS", "ARS", _pool(), [dict(SPEC)], client_id=client_id), t


def _strip(scr):
    return next(b for b in scr["blocks"] if b["t"] == "peerstrip")


def test_each_group_is_compared_on_its_own_peers_and_every_figure_traces(monkeypatch):
    scr, t = _screen(monkeypatch)
    assert audit({"screens": [scr]}, t) == []                                  # no group figure without a source
    g = {x["key"]: x for x in _strip(scr)["groups"]}
    assert list(g) == ["all", "fed", "regulator", "region"]
    assert g["all"]["n"] == 12 and g["all"]["label"] == "All clients"
    assert g["region"]["n"] == 7 and g["region"]["label"] == "Region: Midwest"
    assert sorted(g["region"]["dot_ids"]) == sorted(IDS[:7])                     # exactly the peers in the client's region
    assert g["regulator"]["n"] == 6 and sorted(g["regulator"]["dot_ids"]) == sorted(IDS[:6])
    assert "ARS clients in the Midwest" in g["region"]["sentence"]               # the sentence names the group it ranks within
    assert "ARS clients regulated by the NCUA" in g["regulator"]["sentence"]
    assert "1 other ARS client with no region on file is in no group." == g["region"]["note"]


def test_a_group_under_five_peers_is_stated_not_shown(monkeypatch):
    scr, _t = _screen(monkeypatch)
    fed = next(x for x in _strip(scr)["groups"] if x["key"] == "fed")
    assert "dots" not in fed and "median" not in fed
    assert fed["unavailable"].startswith("3 other ARS clients in the Kansas City Fed district; a comparison needs at least 5")


def test_a_group_not_on_file_for_the_client_says_so_and_is_never_guessed(monkeypatch):
    prof = dict(PROFILES, **{ME: {"fed": None, "regulator": None, "region": "Midwest"}})
    scr, t = _screen(monkeypatch, prof)
    g = {x["key"]: x for x in _strip(scr)["groups"]}
    assert g["fed"]["unavailable"] == PG.not_on_file("fed") and g["fed"]["label"] == "Fed district"
    assert g["regulator"]["unavailable"] == PG.not_on_file("regulator")
    assert g["region"]["n"] == 7
    assert audit({"screens": [scr]}, t) == []


def test_without_a_client_id_the_strip_is_all_clients_only(monkeypatch):
    scr, _t = _screen(monkeypatch, client_id=None)
    assert "groups" not in _strip(scr)


def test_no_peer_group_or_place_reaches_the_model(monkeypatch):
    scr, _t = _screen(monkeypatch)
    text = json.dumps(scr)
    for word in ("Dallas", "OCC", "South"):                                      # only the CLIENT's own groups are named
        assert word not in text
    for g in _strip(scr)["groups"]:
        assert set(g) <= {"key", "label", "unavailable", "note", "sentence", "month", "client", "median", "q1", "q3", "min",
                          "max", "dots", "dot_ids", "n"}


def test_the_combined_view_takes_each_strip_once_with_its_groups(monkeypatch):
    scr, _t = _screen(monkeypatch)
    ready = [{"key": "ars", "label": "ARS", "screens": [scr]}]
    ov = registry._compare_overview(ready)
    assert len(ov["blocks"]) == 1 and [g["key"] for g in ov["blocks"][0]["groups"]] == ["all", "fed", "regulator", "region"]


def test_profiles_read_region_from_state_and_never_match_a_bank_by_name():
    csm = {"9999": ("KS", "Credit Union"), "7001": ("TX", "Bank"), "7002": ("ZZ", "Bank")}
    rows = {"7001": {"primary_regulator": "OCC", "fed_district": "dallas"}}
    got = PG.profiles(["9999", "7001", "7002"], csm=csm, load=lambda cid: (rows.get(cid), None, None))
    assert got["9999"] == {"fed": None, "regulator": "NCUA", "region": "Midwest"}       # a credit union is NCUA; no district guessed
    assert got["7001"] == {"fed": "Dallas", "regulator": "OCC", "region": "South"}
    assert got["7002"] == {"fed": None, "regulator": None, "region": None}              # a bank with no profile row has no regulator


def test_an_unset_data_root_means_no_groups_never_a_stopped_page():
    def exits(cid):
        raise SystemExit("RPE_DATA_ROOT is not set.")                                  # what rpe_env does with no .env (CI)
    got = PG.profiles(["9999"], csm={"9999": ("KS", "Bank")}, load=exits)
    assert got["9999"] == {"fed": None, "regulator": None, "region": "Midwest"}


def test_the_real_fedfis_reader_supplies_regulator_and_district(monkeypatch, tmp_path):
    """Through `ils_review.fi_profile.load` itself, from a synthetic fi_profile CSV under a temporary data root."""
    folder = tmp_path / "Inputs" / "ILS FI Profile"
    folder.mkdir(parents=True)
    for d in ("Outputs", "Build Artifacts"):
        (tmp_path / d).mkdir()
    (folder / "fi_profile 2026-12-01.csv").write_text(
        "client_id,client_name,hq_city,hq_state,total_assets,branches,primary_regulator,fed_district\n"
        "9999,Test Bank,Topeka,KS,1,1,OCC,Kansas City\n7001,Peer A,Dallas,TX,1,1,FDIC,Dallas\n", encoding="utf-8")
    monkeypatch.setenv("RPE_DATA_ROOT", str(tmp_path))
    monkeypatch.setattr(PG, "_CACHE", {})
    got = PG.profiles(["9999", "7001", "7002"], csm={"9999": ("KS", "Bank"), "7001": ("TX", "Bank"), "7002": ("TX", "Credit Union")})
    assert got["9999"] == {"fed": "Kansas City", "regulator": "OCC", "region": "Midwest"}
    assert got["7001"] == {"fed": "Dallas", "regulator": "FDIC", "region": "South"}
    assert got["7002"] == {"fed": None, "regulator": "NCUA", "region": "South"}          # no row: a credit union is still NCUA


def test_regions_cover_every_state_once():
    states = [s for v in PG.CENSUS_REGIONS.values() for s in v.split()]
    assert len(states) == len(set(states)) == 51                                       # fifty states and DC


def test_the_page_switches_every_strip_with_one_choice():
    src = open(os.path.join(REPO, "build", "review_page", "static", "live.js"), encoding="utf-8").read()
    assert 'pg: "all"' in src and "function stripView(b)" in src
    assert 'S.pg = el.getAttribute("data-pgroup")' in src
    assert "stripSVG(stripView(b)" in src                                              # the chart draws the chosen group
    assert '$$(".pgroups").forEach(function (el, i) { if (i) el.style.display = "none"; });' in src   # one switch a screen
