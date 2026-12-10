"""watch_sources — the daily "what landed on the CSI shares" check.

The rules pinned here are the ones that decide whether the report is trusted:

  * The first run is a baseline, not sixty pieces of news.
  * Off VPN the shares are unknown, not empty: the saved inventory is left
    alone, or the next check would call every file on the share "new".
  * A file is classified by the naming the builders already rely on, and an
    unrecognised name is still reported (as `other`), never dropped.
  * Only the scanned periods are diffed. An older period's entries are carried
    forward, not reported as "gone" because nobody looked at that folder.
"""
import datetime as dt
import json
import os
import time

import pytest

import watch_sources as W


@pytest.fixture(autouse=True)
def isolate_run_record(tmp_path, monkeypatch):
    """Seal every test off from this machine's own run record (2026-09-23).

    The record moved to %LOCALAPPDATA% so that a run which finds the VPN down can still
    record that it ran. That also means an un-isolated test would read the DEVELOPER's real
    record — and pass or fail depending on whether the morning task had run today, which is
    the least reproducible thing in this repo.
    """
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "localappdata"))
    monkeypatch.setattr(W, "shared_runs_path", lambda: str(tmp_path / "shared" / W.RUNS_NAME))


# ------------------------------------------------------------------ periods
@pytest.mark.parametrize("today,expect", [
    (dt.date(2026, 9, 8), ["2026.09", "2026.08"]),
    (dt.date(2026, 1, 5), ["2026.01", "2025.12"]),
    (dt.date(2026, 3, 31), ["2026.03", "2026.02"]),
])
def test_periods_are_this_month_and_last(today, expect):
    assert W.periods_to_watch(today) == expect


# ------------------------------------------------------------------ classify
@pytest.mark.parametrize("name,share,kind,client", [
    ("1038-2026.09-Client 1038-DCO v2_2.xlsx", "reports", W.DCO, "1038"),
    ("1038-2026.09-Client 1038-Workbook_v2_1_0.xlsx", "reports", W.WORKBOOK, "1038"),
    ("1075-2026.09-MRPC-Client 1075-MRPCPM_Analysis_v10.xlsx", "reports", W.MRPCPM, "1075"),
    ("1509-2026.09-Client 1509-Invitation Checking Workbook.xlsx", "reports", W.ICS_WB, "1509"),
    ("1521 Client 1521 VEL ILS Cloud Amendment Mar 2025.pdf", "reports", W.OTHER, None),
    ("1539_ODDD.zip", "oddd", W.ODDD, "1539"),
    ("notes.txt", "oddd", W.OTHER, None),
])
def test_classify_by_filename(tmp_path, name, share, kind, client):
    folder = tmp_path / ("2026.09 Sep" if share == "oddd" else "2026.09")
    folder.mkdir()
    rec = W.classify(str(folder / name), share)
    assert rec["kind"] == kind
    assert rec["client"] == client
    assert rec["period"] == "2026.09"


def test_ics_workbook_is_not_an_ars_workbook(tmp_path):
    # "Invitation Checking ... Workbook" contains "workbook"; the ICS test must win.
    rec = W.classify(str(tmp_path / "1509-2026.09-X-Invitation Checking Workbook.xlsx"), "reports")
    assert rec["kind"] == W.ICS_WB


def test_office_lock_files_are_ignored(tmp_path):
    assert W.classify(str(tmp_path / "~$1075-2026.09-MRPC-Client 1075-MRPCPM_Analysis_v10.xlsx"),
                      "reports") is None


def test_odd_period_comes_from_the_month_folder(tmp_path):
    rec = W.classify(str(tmp_path / "2026.08 Aug" / "1075_ODDD.zip"), "oddd")
    assert rec["period"] == "2026.08"


# ------------------------------------------------------------------ shares
@pytest.fixture
def shares(tmp_path, monkeypatch):
    """Two fake share roots with one period populated, plus a fake local Inputs/."""
    oddd = tmp_path / "oddd"; reports = tmp_path / "reports"; held = tmp_path / "local"
    (oddd / "2026.09 Sep").mkdir(parents=True)
    (reports / "2026.09" / "Aaron Burgard").mkdir(parents=True)
    (held / "ODDD").mkdir(parents=True)
    (held / "ARS & MRPC Reports").mkdir(parents=True)
    monkeypatch.setattr(W, "SRC_ODDD", str(oddd))
    monkeypatch.setattr(W, "SRC_REPORTS", str(reports))
    monkeypatch.setattr(W, "_inputs_dir", lambda: str(held))
    return oddd, reports, held


def _land(root, *parts, size=10):
    p = root.joinpath(*parts)
    p.write_bytes(b"x" * size)
    return p


def test_first_run_is_a_baseline(shares):
    oddd, reports, _ = shares
    _land(oddd, "2026.09 Sep", "1038_ODDD.zip")
    _land(reports, "2026.09", "Aaron Burgard", "1038-2026.09-Client 1038-DCO v2_2.xlsx")
    r = W.check(["2026.09"], previous=None)
    assert r["reachable"] and r["baseline"]
    assert r["new"] == [] and r["changed"] == [] and r["gone"] == []
    assert len(r["inventory"]) == 2
    assert len(r["next_state"]["files"]) == 2


def test_second_run_reports_only_what_changed(shares):
    oddd, reports, _ = shares
    _land(oddd, "2026.09 Sep", "1038_ODDD.zip")
    dco = _land(reports, "2026.09", "Aaron Burgard", "1038-2026.09-Client 1038-DCO v2_2.xlsx")
    first = W.check(["2026.09"], previous=None)["next_state"]

    _land(reports, "2026.09", "Aaron Burgard", "1038-2026.09-Client 1038-Workbook_v2_1_0.xlsx")
    dco.write_bytes(b"y" * 20)                         # re-landed: same name, new bytes
    r = W.check(["2026.09"], previous=first)
    assert not r["baseline"]
    assert [x["kind"] for x in r["new"]] == [W.WORKBOOK]
    assert [x["kind"] for x in r["changed"]] == [W.DCO]
    assert r["changed"][0]["old_size"] == 10 and r["changed"][0]["size"] == 20
    assert r["gone"] == []


def test_a_removed_file_is_reported_gone(shares):
    oddd, _, _ = shares
    z = _land(oddd, "2026.09 Sep", "1038_ODDD.zip")
    first = W.check(["2026.09"], previous=None)["next_state"]
    z.unlink()
    r = W.check(["2026.09"], previous=first)
    assert [x["name"] for x in r["gone"]] == ["1038_ODDD.zip"]
    assert r["next_state"]["files"] == {}


def test_unscanned_periods_are_carried_forward_not_gone(shares):
    oddd, _, _ = shares
    (oddd / "2026.08 Aug").mkdir()
    _land(oddd, "2026.08 Aug", "1075_ODDD.zip")
    _land(oddd, "2026.09 Sep", "1038_ODDD.zip")
    first = W.check(["2026.09", "2026.08"], previous=None)["next_state"]
    assert len(first["files"]) == 2

    r = W.check(["2026.09"], previous=first)       # August not looked at this time
    assert r["gone"] == [] and r["new"] == []
    kept = {v["name"] for v in r["next_state"]["files"].values()}
    assert kept == {"1075_ODDD.zip", "1038_ODDD.zip"}


def test_same_landing_within_mtime_tolerance_is_not_a_change(shares):
    oddd, _, _ = shares
    z = _land(oddd, "2026.09 Sep", "1038_ODDD.zip")
    first = W.check(["2026.09"], previous=None)["next_state"]
    st = z.stat()
    os.utime(str(z), (st.st_atime, st.st_mtime + 0.9))     # sub-second wobble
    r = W.check(["2026.09"], previous=first)
    assert r["changed"] == []


# ------------------------------------------------------------------ held
def test_drive_copy_state(shares):
    oddd, reports, held = shares
    _land(oddd, "2026.09 Sep", "1038_ODDD.zip", size=10)
    _land(held, "ODDD", "1038_ODDD.zip", size=10)                 # same bytes -> copied
    _land(oddd, "2026.09 Sep", "1075_ODDD.zip", size=30)
    _land(held, "ODDD", "1075_ODDD.zip", size=25)                 # last month's -> differs
    _land(reports, "2026.09", "Aaron Burgard", "1038-2026.09-Client 1038-DCO v2_2.xlsx")
    r = W.check(["2026.09"], previous=None)
    by = {v["name"]: v["local"] for v in r["inventory"].values()}
    assert by["1038_ODDD.zip"] == "copied"
    assert by["1075_ODDD.zip"] == "differs"
    assert by["1038-2026.09-Client 1038-DCO v2_2.xlsx"] == "not copied"


# ------------------------------------------------------------------ off VPN
def test_unreachable_share_leaves_the_inventory_alone(tmp_path, monkeypatch):
    monkeypatch.setattr(W, "SRC_ODDD", str(tmp_path / "nope"))
    monkeypatch.setattr(W, "SRC_REPORTS", str(tmp_path / "nope2"))
    previous = {"version": 1, "checked": "2026-09-07 08:00",
                "files": {"k": {"name": "1038_ODDD.zip", "period": "2026.09",
                                "size": 1, "mtime": 1.0, "kind": W.ODDD, "client": "1038"}}}
    r = W.check(["2026.09"], previous=previous)
    assert r["reachable"] is False
    assert r["next_state"] is previous
    assert r["new"] == [] and r["gone"] == []
    assert "not reachable" in W.render(r, {})
    assert W.summary_line(r, {}).startswith("Shares not reachable")


def test_main_exits_2_off_vpn_and_saves_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(W, "SRC_ODDD", str(tmp_path / "nope"))
    monkeypatch.setattr(W, "SRC_REPORTS", str(tmp_path / "nope2"))
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path)
    assert W.main(["--period", "2026.09"]) == 2
    assert not (tmp_path / W.STATE_NAME).exists()
    assert (tmp_path / W.LOG_NAME).exists()        # the failure is still logged


# ------------------------------------------------------------------ state
def test_damaged_inventory_is_refused_not_emptied(tmp_path):
    p = tmp_path / "source_watch.json"
    p.write_text("{not json", encoding="utf-8")
    with pytest.raises(SystemExit):
        W.read_state(str(p))
    p.write_text(json.dumps({"version": 1}), encoding="utf-8")
    with pytest.raises(SystemExit):
        W.read_state(str(p))


def test_state_round_trips(tmp_path, shares):
    oddd, _, _ = shares
    _land(oddd, "2026.09 Sep", "1038_ODDD.zip")
    doc = W.check(["2026.09"], previous=None)["next_state"]
    p = W.write_state(doc, str(tmp_path / "s.json"))
    assert W.read_state(p)["files"] == doc["files"]


# ------------------------------------------------------------------ report
def test_report_puts_roster_clients_first_and_names_the_copy_list(shares):
    oddd, reports, _ = shares
    first = W.check(["2026.09"], previous=None)["next_state"]
    _land(oddd, "2026.09 Sep", "9999_ODDD.zip")                     # not on the roster
    _land(reports, "2026.09", "Aaron Burgard", "1038-2026.09-Client 1038-DCO v2_2.xlsx")
    r = W.check(["2026.09"], previous=first)
    text = W.render(r, {"1038": "Client 1038"})
    assert text.index("Roster clients (1)") < text.index("Other account managers' clients (1)")
    assert "1 of these are for roster clients and not yet in Inputs" in text
    assert "Client 1038" in text
    line = W.summary_line(r, {"1038": "Client 1038"})
    assert line.startswith("2 new") and "roster: 1 DCO" in line


def test_quiet_day_says_so(shares):
    oddd, _, _ = shares
    _land(oddd, "2026.09 Sep", "1038_ODDD.zip")
    first = W.check(["2026.09"], previous=None)["next_state"]
    r = W.check(["2026.09"], previous=first)
    assert "Nothing new" in W.render(r, {})
    assert W.summary_line(r, {}) == "Nothing new on the CSI shares."


# ------------------------------------------------------------------ copy step
def _inv(*recs):
    return {r["name"] + r.get("period", ""): r for r in recs}


def _rec(kind, client, period, held, name=None, path=None, size=10):
    return {"kind": kind, "client": client, "period": period, "local": held,
            "name": name or ("%s_ODDD.zip" % client if kind == W.ODDD
                             else "%s-%s-X-%s.xlsx" % (client, period, kind)),
            "path": path or "src", "size": size}


def test_copy_plan_is_roster_only_and_skips_what_drive_already_has(tmp_path):
    inv = _inv(
        _rec(W.DCO, "1038", "2026.09", "not copied"),
        _rec(W.WORKBOOK, "1038", "2026.09", "copied"),           # already there
        _rec(W.MRPCPM, "1075", "2026.09", "differs"),             # re-landed
        _rec(W.DCO, "9999", "2026.09", "not copied"),             # not on the roster
        _rec(W.OTHER, "1038", "2026.09", "not copied", name="notes.pdf"),
    )
    plan = W.copy_plan(inv, {"1038", "1075"}, str(tmp_path))
    names = sorted(r["name"] for r, _ in plan)
    assert names == ["1038-2026.09-X-DCO.xlsx", "1075-2026.09-X-MRPCPM.xlsx"]
    dests = {r["name"]: d for r, d in plan}
    assert dests["1038-2026.09-X-DCO.xlsx"] == str(tmp_path / "DCOs" / "1038-2026.09-X-DCO.xlsx")
    assert dests["1075-2026.09-X-MRPCPM.xlsx"] == str(
        tmp_path / "MRPC Analyses" / "1075-2026.09-X-MRPCPM.xlsx")


def test_copy_plan_never_copies_an_older_odd_over_a_newer_one(tmp_path):
    # Inputs/ holds this month's extract; last month's at source now "differs".
    inv = _inv(
        _rec(W.ODDD, "1075", "2026.08", "differs"),
        _rec(W.ODDD, "1075", "2026.09", "copied"),
    )
    assert W.copy_plan(inv, {"1075"}, str(tmp_path)) == []
    # Inputs/ holds last month's: this month's is the one and only candidate.
    inv = _inv(
        _rec(W.ODDD, "1075", "2026.08", "copied"),
        _rec(W.ODDD, "1075", "2026.09", "differs"),
    )
    plan = W.copy_plan(inv, {"1075"}, str(tmp_path))
    assert [(r["period"], d) for r, d in plan] == [
        ("2026.09", str(tmp_path / "ODDD" / "1075_ODDD.zip"))]


def test_copy_plan_without_drive_is_empty():
    assert W.copy_plan(_inv(_rec(W.DCO, "1038", "2026.09", "not copied")), {"1038"}, None) == []


def test_apply_copies_writes_verifies_and_overwrites(tmp_path):
    src = tmp_path / "src.xlsx"; src.write_bytes(b"new" * 5)
    dest = tmp_path / "local" / "DCOs" / "1038-2026.09-X-DCO.xlsx"
    dest.parent.mkdir(parents=True); dest.write_bytes(b"old")
    rec = _rec(W.DCO, "1038", "2026.09", "differs", path=str(src), size=15)
    out = W.apply_copies([(rec, str(dest))])
    assert out[0][2] == "copied" and rec["local"] == "copied"
    assert dest.read_bytes() == b"new" * 5
    assert not (tmp_path / "local" / "ARS & MRPC Reports" / "1038-2026.09-X-DCO.xlsx.part").exists()


def test_apply_copies_reports_a_failure_instead_of_raising(tmp_path):
    rec = _rec(W.DCO, "1038", "2026.09", "not copied", path=str(tmp_path / "missing.xlsx"))
    out = W.apply_copies([(rec, str(tmp_path / "d" / "x.xlsx"))])
    assert out[0][2].startswith("FAILED")
    assert rec["local"] == "not copied"


# 1815, 2026-10-13: the share's security agent deletes a zip that carries the data
# team's monthly transaction file the moment it is written, under any name, while it holds
# the raw CSVs and a zip of the ODD member alone. The full copy "succeeded" without an error,
# the .part was gone, and three mornings logged "size mismatch after copy" while Inputs kept
# September's extract. Every deck reads only the ODD member.
ODD_NAME = "1815-2026-10-Client 1815-ODD  (Oct23 forward) (100726_084802)_V2_1_1.csv"
TXN_NAME = "1815_32485_[2026.10.07][08.21.28]_monthlytrans.csv"


def _extract_zip(path, members):
    import zipfile
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, body in members:
            z.writestr(name, body)
    return os.path.getsize(path)


def _agent_that_deletes_full_zips(monkeypatch):
    """shutil.copy2 as the share behaves: a written zip holding a non-ODD member vanishes."""
    import shutil, zipfile
    real = shutil.copy2

    def copy2(src, dst, *a, **k):
        real(src, dst, *a, **k)
        try:
            with zipfile.ZipFile(dst) as z:
                names = z.namelist()
        except zipfile.BadZipFile:
            return
        if set(names) - set(W._odd_members(names)):
            os.remove(dst)
    monkeypatch.setattr(shutil, "copy2", copy2)


def test_an_extract_the_share_refuses_is_landed_as_its_odd_member_alone(tmp_path, monkeypatch):
    import zipfile
    src = tmp_path / "share" / "1815_ODDD.zip"; src.parent.mkdir()
    size = _extract_zip(src, [(ODD_NAME, b"odd rows\n" * 200), (TXN_NAME, b"txn rows\n" * 300)])
    dest = tmp_path / "Inputs" / "ODDD" / "1815_ODDD.zip"; dest.parent.mkdir(parents=True)
    _extract_zip(dest, [(ODD_NAME.replace("-10-", "-09-").replace("100726", "090326"), b"old\n" * 50)])
    _agent_that_deletes_full_zips(monkeypatch)
    rec = _rec(W.ODDD, "1815", "2026.10", "differs", path=str(src), size=size)
    out = W.apply_copies([(rec, str(dest))])
    assert out[0][2] == "copied" and rec["local"] == "copied"
    with zipfile.ZipFile(dest) as z:
        assert z.namelist() == [ODD_NAME] and z.read(ODD_NAME) == b"odd rows\n" * 200
    assert rec["reduced"]["left_out"] == [TXN_NAME] and rec["reduced"]["kept"] == [ODD_NAME]
    assert rec["reduced"]["size"] == os.path.getsize(dest) != size
    assert not (tmp_path / "Inputs" / "ODDD" / "1815_ODDD.zip.part").exists()
    line = [l for l in W._copies_section({"copies": out}) if "1815" in l][0]
    assert "ODD member only" in line and TXN_NAME in line and "refused the full zip" in line


def test_an_extract_with_only_an_odd_member_still_fails_on_a_mismatch(tmp_path, monkeypatch):
    """Nothing to leave out: the original failure is reported, never a silent partial copy."""
    src = tmp_path / "share" / "1549_ODDD.zip"; src.parent.mkdir()
    size = _extract_zip(src, [(ODD_NAME.replace("1815", "1549"), b"odd\n" * 100)])
    dest = tmp_path / "Inputs" / "ODDD" / "1549_ODDD.zip"; dest.parent.mkdir(parents=True)
    rec = _rec(W.ODDD, "1549", "2026.10", "not copied", path=str(src), size=size + 1)
    out = W.apply_copies([(rec, str(dest))])
    assert out[0][2].startswith("FAILED: size mismatch") and "ODD member alone" in out[0][2]
    assert "reduced" not in rec


def test_a_workbook_mismatch_is_never_reduced(tmp_path):
    src = tmp_path / "src.xlsx"; src.write_bytes(b"x" * 9)
    rec = _rec(W.DCO, "1038", "2026.09", "not copied", path=str(src), size=10)
    out = W.apply_copies([(rec, str(tmp_path / "d" / "x.xlsx"))])
    assert out[0][2] == "FAILED: size mismatch after copy (9 vs 10)"


def test_copy_flag_copies_only_when_not_dry_run(shares, tmp_path, monkeypatch, capsys):
    oddd, reports, held = shares
    _land(reports, "2026.09", "Aaron Burgard", "1038-2026.09-Client 1038-DCO v2_2.xlsx")
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path / "ba")
    (tmp_path / "ba").mkdir()
    monkeypatch.setattr(W, "_roster", lambda: {"1038": "Client 1038"})
    dest = held / "DCOs" / "1038-2026.09-Client 1038-DCO v2_2.xlsx"

    assert W.main(["--period", "2026.09", "--copy", "--dry-run"]) == 0
    assert "Would copy into Inputs (1)" in capsys.readouterr().out
    assert not dest.exists()

    assert W.main(["--period", "2026.09", "--copy"]) == 0
    out = capsys.readouterr().out
    assert dest.exists() and "Copied into Inputs (1)" in out and "Copied 1 into Inputs." in out


# ------------------------------------------------------------------ prune step
def test_prune_keeps_the_newest_period_per_client_and_kind():
    names = [
        "1038-2026.07-Client 1038-DCO v2_2.xlsx",
        "1038-2026.08-Client 1038-DCO v2_2.xlsx",
        "1038-2026.09-Client 1038-DCO v2_2.xlsx",
        "1038-2026.08-Client 1038-Workbook_v2_1_0.xlsx",          # only workbook: kept
        "1537-2026.08-Client 1537-Workbook_v2_1_0.xlsx",
        "1537-2026.09-Client 1537-Workbook_v2_1_0.xlsx",          # renamed client, same id+kind
        "1537-2026.06-Client 1537-Invitation Checking Workbook v1.7.1-DM.xlsx",  # only ICS wb
        "1075-2026.08-MRPC-Client 1075-MRPCPM_Analysis_v10.xlsx",
        "1075-2026.09-MRPC-Client 1075-MRPCPM_Analysis_v10.xlsx",
        "~$1075-2026.09-MRPC-Client 1075-MRPCPM_Analysis_v10.xlsx",   # lock file
        "Client 1075 ICS Charts 2026.xlsx",                             # unpatterned: never
        "1121_temp_ODD_completion_260904_164836.xlsx",             # 'other': never
    ]
    plan = W.prune_plan(names)
    assert plan == [
        ("1038-2026.07-Client 1038-DCO v2_2.xlsx", "1038-2026.09-Client 1038-DCO v2_2.xlsx"),
        ("1038-2026.08-Client 1038-DCO v2_2.xlsx", "1038-2026.09-Client 1038-DCO v2_2.xlsx"),
        ("1075-2026.08-MRPC-Client 1075-MRPCPM_Analysis_v10.xlsx", "1075-2026.09-MRPC-Client 1075-MRPCPM_Analysis_v10.xlsx"),
        ("1537-2026.08-Client 1537-Workbook_v2_1_0.xlsx", "1537-2026.09-Client 1537-Workbook_v2_1_0.xlsx"),
    ]


def test_prune_keeps_the_newest_weekly_by_stamp():
    names = ["260830_072636-MRPCEnrollmentSummary_v3_13.xlsx",
             "260906_044753-MRPCEnrollmentSummary_v3_13.xlsx",
             "CashPleaseSummaryV1_260830_072636.xlsx",
             "CashPleaseSummaryV1_260906_063545.xlsx",
             "CashPleaseSummaryV1_260906_063545 - Copy.xlsx"]
    plan = W.prune_plan(names)
    # Same stamp twice (a file and its "- Copy") is ambiguous: neither is pruned.
    assert [o for o, _ in plan] == ["260830_072636-MRPCEnrollmentSummary_v3_13.xlsx",
                                    "CashPleaseSummaryV1_260830_072636.xlsx"]


def test_prune_keeps_the_newest_cashplease_marketing_month_per_client():
    """One per client per month, named `MM.YYYY` (Aaron, 2026-09-21). The undated
    per-client workbook has no newer version and is never pruned."""
    names = ["1539_Client 1539 FCU_07.2026_Loan_Marketing_Emails.csv",
             "1539_Client 1539 FCU_08.2026_Loan_Marketing_Emails.csv",
             "1539_Client 1539 FCU_09.2026_Loan_Marketing_Emails.csv",
             "1539_Client 1539 FCU_Loan_Marketing_Emails.xlsx",
             "1806_SOCU_09.2026_Loan_Marketing_Emails.csv"]           # only month: kept
    assert W.prune_plan(names) == [
        ("1539_Client 1539 FCU_07.2026_Loan_Marketing_Emails.csv",
         "1539_Client 1539 FCU_09.2026_Loan_Marketing_Emails.csv"),
        ("1539_Client 1539 FCU_08.2026_Loan_Marketing_Emails.csv",
         "1539_Client 1539 FCU_09.2026_Loan_Marketing_Emails.csv"),
    ]


def test_the_marketing_folder_is_pruned_though_no_reader_globs_it(tmp_path):
    """It is not a workbook-ish folder, so `_report_dirs` leaves it out; prune still has
    to see it or a superseded month would sit there for good."""
    import rpe_env as R
    d = tmp_path / R.INPUT_KIND_DIRS["CP marketing"]
    d.mkdir(parents=True)
    assert str(d) not in W._report_dirs(str(tmp_path))
    assert W._prune_also_dirs(str(tmp_path)) == [str(d)]


def test_prune_never_plans_against_an_only_file():
    assert W.prune_plan(["1174-2026.07-Client 1174-DCO v2_2.xlsx",
                         "1632-2026.07-Client 1632-Invitation Checking Workbook v1.7.1.xlsx"]) == []


def test_apply_prune_removes_only_when_the_newer_file_is_real(tmp_path):
    (tmp_path / "old.xlsx").write_bytes(b"o"); (tmp_path / "new.xlsx").write_bytes(b"n")
    (tmp_path / "old2.xlsx").write_bytes(b"o"); (tmp_path / "empty.xlsx").write_bytes(b"")
    (tmp_path / "old3.xlsx").write_bytes(b"o")
    out = W.apply_prune(str(tmp_path), [("old.xlsx", "new.xlsx"), ("old2.xlsx", "empty.xlsx"),
                                        ("old3.xlsx", "gone.xlsx")])
    assert [o[2] for o in out][0] == "removed"
    assert out[1][2].startswith("FAILED") and out[2][2].startswith("FAILED")
    assert not (tmp_path / "old.xlsx").exists()
    assert (tmp_path / "old2.xlsx").exists() and (tmp_path / "old3.xlsx").exists()


def test_prune_flag_reports_and_deletes(shares, tmp_path, monkeypatch, capsys):
    oddd, reports, held = shares
    rep = held / "ARS & MRPC Reports"
    _land(rep, "1038-2026.08-Client 1038-DCO v2_2.xlsx")
    _land(rep, "1038-2026.09-Client 1038-DCO v2_2.xlsx")
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path / "ba"); (tmp_path / "ba").mkdir()
    monkeypatch.setattr(W, "_roster", lambda: {"1038": "Client 1038"})

    assert W.main(["--period", "2026.09", "--prune", "--dry-run"]) == 0
    assert "Would remove superseded inputs (1)" in capsys.readouterr().out
    assert (rep / "1038-2026.08-Client 1038-DCO v2_2.xlsx").exists()

    assert W.main(["--period", "2026.09", "--prune"]) == 0
    out = capsys.readouterr().out
    assert "Removed superseded inputs (1)" in out and "Removed 1 superseded." in out
    assert not (rep / "1038-2026.08-Client 1038-DCO v2_2.xlsx").exists()
    assert (rep / "1038-2026.09-Client 1038-DCO v2_2.xlsx").exists()


def test_a_drive_copy_changed_after_landing_is_not_overwritten(tmp_path):
    # Same name, different bytes, Inputs/ written AFTER the source landed: that is a
    # deliberate change (a workbook recalculated in Excel), not a re-landing.
    src = tmp_path / "src.xlsx"; src.write_bytes(b"raw" * 4)
    dest = tmp_path / "local" / "ARS & MRPC Reports" / "1539-2026.08-Client 1539-Workbook_v2_1_0.xlsx"
    dest.parent.mkdir(parents=True); dest.write_bytes(b"recalculated")
    st = src.stat(); os.utime(str(src), (st.st_atime, st.st_mtime - 3600))    # landed an hour before
    rec = _rec(W.WORKBOOK, "1539", "2026.08", "differs", name=dest.name, path=str(src), size=12)
    rec["mtime"] = os.path.getmtime(str(src))
    assert W.copy_plan(_inv(rec), {"1539"}, str(tmp_path / "local")) == []
    # ...but a genuine re-landing (source newer) is copied.
    os.utime(str(src), (st.st_atime, os.path.getmtime(str(dest)) + 3600))
    rec["mtime"] = os.path.getmtime(str(src))
    assert len(W.copy_plan(_inv(rec), {"1539"}, str(tmp_path / "local"))) == 1


def test_copy_plan_takes_only_the_newest_period_per_client_and_kind(tmp_path):
    # Last month's DCO is still on the share; this month's supersedes it. Copying
    # the old one would have --prune delete it again the same run, daily.
    inv = _inv(
        _rec(W.DCO, "1539", "2026.08", "not copied"),
        _rec(W.DCO, "1539", "2026.09", "not copied"),
        _rec(W.WORKBOOK, "1539", "2026.08", "not copied"),        # no September workbook: still newest
    )
    plan = W.copy_plan(inv, {"1539"}, str(tmp_path))
    assert sorted((r["kind"], r["period"]) for r, _ in plan) == [(W.DCO, "2026.09"), (W.WORKBOOK, "2026.08")]


def test_copy_plan_skips_when_drive_already_holds_a_newer_period(tmp_path):
    rep = tmp_path / "ARS & MRPC Reports"; rep.mkdir()
    _land(rep, "1539-2026.09-Client 1539-DCO v2_2.xlsx")
    inv = _inv(_rec(W.DCO, "1539", "2026.08", "not copied"))     # the share's newest is older
    assert W.copy_plan(inv, {"1539"}, str(tmp_path)) == []


# ------------------------------------------------------------------ mail step
# The mail child is stood in for by _FakeChild: it writes the stubbed output to the FILE it
# is handed, as the real child would, and its wait() returns the exit code or times out.
class _FakeChild:
    script = (0, "", "", False)        # rc, stdout, stderr, hang
    calls = []

    def __init__(self, cmd, stdout=None, stderr=None, **k):
        self.pid = 4242
        rc, out, err, self._hang = _FakeChild.script
        self._rc = rc
        _FakeChild.calls.append({"cmd": cmd, "stdout": stdout, "stderr": stderr})
        if stdout is not None:
            stdout.write(out.encode("utf-8"))
        if stderr is not None:
            stderr.write(err.encode("utf-8"))

    def wait(self, timeout=None):
        import subprocess
        _FakeChild.calls[-1]["timeout"] = timeout
        if self._hang:
            raise subprocess.TimeoutExpired(cmd="x", timeout=timeout)
        return self._rc

    def kill(self):
        _FakeChild.calls[-1]["killed"] = True


def _arm(monkeypatch, rc, out="", err="", hang=False):
    """-> the recorded Popen calls; `trees` collects every _kill_tree(proc)."""
    _FakeChild.script, _FakeChild.calls = (rc, out, err, hang), []
    monkeypatch.setattr(W.subprocess, "Popen", _FakeChild)
    trees = []
    monkeypatch.setattr(W, "_kill_tree", lambda proc: trees.append(proc.pid))
    return _FakeChild.calls, trees


def test_mail_step_times_out_instead_of_hanging(monkeypatch):
    calls, trees = _arm(monkeypatch, 0, "## From email (17 to take, 3 skipped)", hang=True)
    text, saved = W.mail_step(None, dry_run=False, timeout=7)
    assert text.startswith("## From email — TIMED OUT after 7 s") and saved == []
    assert calls[-1]["timeout"] == 7


def test_a_timed_out_mail_step_kills_the_whole_tree(monkeypatch):
    """2026-10-05 and -06: the endpoint agent's relaunch of the mail child inherited its
    output pipe and was left suspended; subprocess.run killed only the child, then read the
    pipe to an end that never came, and the run hung until killed by hand - so the next
    08:00 fire was dropped (MultipleInstances IgnoreNew). The whole tree goes."""
    calls, trees = _arm(monkeypatch, 0, hang=True)
    W.mail_step(None, dry_run=False, timeout=7)
    assert trees == [4242]


def test_the_tree_kill_takes_the_grandchildren_too(monkeypatch):
    """taskkill /T is what reaches a relaunch under the child; proc.kill() alone did not."""
    import sys
    seen = []
    monkeypatch.setattr(W.subprocess, "run", lambda cmd, **k: seen.append(cmd))
    _FakeChild.script, _FakeChild.calls = (0, "", "", False), []
    W._kill_tree(_FakeChild(["x"]))                 # the real _kill_tree: nothing stubs it here
    if sys.platform == "win32":
        assert seen == [["taskkill", "/T", "/F", "/PID", "4242"]]
    assert _FakeChild.calls[-1].get("killed") is True


def test_the_mail_child_writes_to_files_not_pipes(monkeypatch):
    """A pipe is held open by every process that inherits it; a file is read after the wait
    whatever is still running. The child must never be handed subprocess.PIPE."""
    import subprocess
    calls, _ = _arm(monkeypatch, 0, "## From email (0 to take, 0 skipped)")
    W.mail_step(None, dry_run=True)
    for stream in ("stdout", "stderr"):
        fh = calls[-1][stream]
        assert fh is not None and fh is not subprocess.PIPE and callable(getattr(fh, "fileno", None))


def test_mail_step_reports_skip_and_failure(monkeypatch):
    _arm(monkeypatch, 2, "mail step skipped: Outlook is not running (x)")
    text, _ = W.mail_step(None, dry_run=True)
    assert text == "## From email — skipped: Outlook is not running (x)"
    _arm(monkeypatch, 1, "", "Traceback ... boom")
    text, _ = W.mail_step(None, dry_run=True)
    assert text.startswith("## From email — FAILED (exit 1)") and "boom" in text


def test_mail_step_passes_flags_and_reads_outcomes(monkeypatch):
    # mail_sources.main prints "  %-9s %s" % (outcome before the colon, name)
    calls, _ = _arm(monkeypatch, 0,
                    "## From email (2 to take, 0 skipped)\n\n  saved     a.xlsx\n  FAILED    b.xlsx\n")
    text, saved = W.mail_step(14, dry_run=False)
    assert calls[-1]["cmd"][-3:] == ["--days", "14", "--save"] and calls[-1]["timeout"] == W.MAIL_TIMEOUT
    assert saved == [("a.xlsx", "saved"), ("b.xlsx", "FAILED")]
    text, _ = W.mail_step(None, dry_run=True)
    assert "--save" not in calls[-1]["cmd"] and "--days" not in calls[-1]["cmd"]


def test_share_results_are_saved_before_the_mail_step(shares, tmp_path, monkeypatch):
    """A hung mailbox must not lose the share check: the log, report and
    inventory are written first, then the mail block is appended."""
    oddd, _, _ = shares
    _land(oddd, "2026.09 Sep", "1038_ODDD.zip")
    ba = tmp_path / "ba"; ba.mkdir()
    monkeypatch.setattr(W.R, "build_artifacts", lambda: ba)
    monkeypatch.setattr(W, "_roster", lambda: {"1038": "Client 1038"})
    order = []

    def fake_mail(days, dry_run, timeout=None):
        order.append(("mail", (ba / W.STATE_NAME).exists(), (ba / W.REPORT_NAME).exists()))
        return "## From email — TIMED OUT after 1 s.", []
    monkeypatch.setattr(W, "mail_step", fake_mail)
    assert W.main(["--period", "2026.09", "--mail"]) == 0
    assert order == [("mail", True, True)]
    report = (ba / W.REPORT_NAME).read_text(encoding="utf-8")
    assert report.index("# Source check") < report.index("TIMED OUT")


# ------------------------------------------------------------------ every CSM's ODD folder
# ODD extracts land in each CSM's own folder, and each CSM names the month folder
# differently (Aaron, 2026-09-14). The copy pulls from all five.
@pytest.mark.parametrize("folder,period", [
    ("2026.09 Sep", "2026.09"),          # Aaron
    ("2026.09", "2026.09"),              # James
    ("September, 2026", "2026.09"),      # Jordan, Gregg
    ("090126", "2026.09"),               # Dan: the first of the month, MMDDYY
    ("Archive", None), ("2025", None), ("i hate arizona", None), ("131326", None),
])
def test_every_csms_month_folder_naming_is_read(folder, period):
    assert W.DS.odd_folder_period(folder) == period


def test_odd_roots_parse_named_and_bare_entries(tmp_path):
    spec = "Aaron Burgard=%s;Dan Wood=%s" % (tmp_path / "a", tmp_path / "d")
    assert W.DS.odd_roots(spec) == [("Aaron Burgard", str(tmp_path / "a")),
                                    ("Dan Wood", str(tmp_path / "d"))]
    assert W.DS.odd_roots(str(tmp_path / "ODDD")) == [("ODDD", str(tmp_path / "ODDD"))]


@pytest.fixture
def csm_shares(tmp_path, monkeypatch):
    roots = {"Aaron Burgard": tmp_path / "aaron", "Dan Wood": tmp_path / "dan",
             "Jordan Berkowitz": tmp_path / "jordan"}
    (roots["Aaron Burgard"] / "2026.09 Sep").mkdir(parents=True)
    (roots["Dan Wood"] / "090126").mkdir(parents=True)
    (roots["Dan Wood"] / "2025").mkdir(parents=True)
    (roots["Jordan Berkowitz"] / "September, 2026").mkdir(parents=True)
    reports = tmp_path / "reports"
    (reports / "2026.09").mkdir(parents=True)
    held = tmp_path / "local"
    (held / "ODDD").mkdir(parents=True)
    monkeypatch.setattr(W, "SRC_ODDD", ";".join("%s=%s" % (c, p) for c, p in roots.items()))
    monkeypatch.setattr(W, "SRC_REPORTS", str(reports))
    monkeypatch.setattr(W, "_inputs_dir", lambda: str(held))
    return roots, held


def test_scan_reads_every_csm_folder_and_tags_it(csm_shares):
    roots, _ = csm_shares
    _land(roots["Aaron Burgard"], "2026.09 Sep", "1038_ODDD.zip")
    _land(roots["Dan Wood"], "090126", "1100_ODDD.zip")
    _land(roots["Dan Wood"], "2025", "1100_ODDD.zip")                  # a year folder, not a month
    _land(roots["Jordan Berkowitz"], "September, 2026", "1121_ODDD.zip")
    r = W.check(["2026.09"], previous=None)
    got = sorted((rec["client"], rec["csm"], rec["period"]) for rec in r["inventory"].values())
    assert got == [("1038", "Aaron Burgard", "2026.09"), ("1100", "Dan Wood", "2026.09"),
                   ("1121", "Jordan Berkowitz", "2026.09")]


def test_one_unreachable_csm_folder_counts_as_off_vpn(csm_shares, monkeypatch, tmp_path):
    """Otherwise every extract in that CSM's folder would be reported as gone."""
    monkeypatch.setattr(W, "SRC_ODDD", W.SRC_ODDD + ";Gregg Miller=%s" % (tmp_path / "missing"))
    assert W.reachable() is False
    assert "Gregg Miller's ODD folder" in W.render(W.check(["2026.09"], previous=None), {})


def test_copy_plan_takes_every_clients_files_except_stopped_ones(tmp_path):
    """All five CSMs' books (Aaron, 2026-09-14): extracts, DCOs and workbooks alike."""
    inv = _inv(
        _rec(W.ODDD, "1100", "2026.09", "not copied"),      # another CSM's client
        _rec(W.DCO, "1100", "2026.09", "not copied"),       # ...and that client's DCO
        _rec(W.WORKBOOK, "1156", "2026.09", "not copied"),  # another CSM's workbook
        _rec(W.ODDD, "1437", "2026.09", "not copied"),      # landed, but clients.md says ended
        _rec(W.DCO, "1437", "2026.09", "not copied"),
        _rec(W.ODDD, "1038", "2026.09", "not copied"),
    )
    plan = W.copy_plan(inv, {"1038"}, str(tmp_path), stopped={"1437"})
    assert sorted((r["client"], r["kind"]) for r, _ in plan) == [
        ("1038", W.ODDD), ("1100", W.DCO), ("1100", W.ODDD), ("1156", W.WORKBOOK)]
    # Without the stopped set (clients.md unreadable) only the roster is copied.
    assert [r["client"] for r, _ in W.copy_plan(inv, {"1038"}, str(tmp_path))] == ["1038"]


def test_same_month_in_two_csm_folders_takes_the_newer_write(tmp_path):
    older = dict(_rec(W.ODDD, "1808", "2026.09", "not copied", path="james"), mtime=100.0)
    newer = dict(_rec(W.ODDD, "1808", "2026.09", "not copied", path="jordan"), mtime=200.0)
    plan = W.copy_plan({"james": older, "jordan": newer}, set(), str(tmp_path), stopped=set())
    assert [r["path"] for r, _ in plan] == ["jordan"]


def test_the_status_check_finds_an_extract_in_any_csm_folder(csm_shares):
    roots, _ = csm_shares
    _land(roots["Dan Wood"], "090126", "1100_ODDD.zip")
    path, csm = W.DS.find_source_odd("1100", "2026.09", W.SRC_ODDD)
    assert csm == "Dan Wood" and path.endswith("1100_ODDD.zip")
    assert W.DS.find_source_odd("9999", "2026.09", W.SRC_ODDD) == (None, None)


# ------------------------------------------------------------------ the scan survives a kill
def test_the_scan_is_saved_before_the_copy(tmp_path, monkeypatch, shares):
    """A run killed during the copy still leaves its report (Aaron, 2026-09-21).

    The 08:00 runs of 2026-09-18 through 2026-09-20 were killed part way on a slow share and
    wrote NOTHING, which the watchdog cannot tell from a run that never executed.
    """
    oddd, reports, _ = shares
    _land(oddd, "2026.09 Sep", "1038_ODDD.zip")
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path)

    def killed(_plan):
        raise KeyboardInterrupt("scheduler killed the run mid-copy")

    monkeypatch.setattr(W, "apply_copies", killed)
    with pytest.raises(KeyboardInterrupt):
        W.main(["--period", "2026.09", "--copy"])
    report = (tmp_path / W.REPORT_NAME).read_text(encoding="utf-8")
    assert "Source check" in report
    assert (tmp_path / W.LOG_NAME).exists()
    assert json.loads((tmp_path / "source_watch.json").read_text(encoding="utf-8"))["files"]


def test_the_report_is_rewritten_whole_when_the_steps_finish(tmp_path, monkeypatch, shares):
    oddd, _, _ = shares
    _land(oddd, "2026.09 Sep", "1038_ODDD.zip")
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path)
    monkeypatch.setattr(W, "apply_copies", lambda plan: [])
    assert W.main(["--period", "2026.09", "--copy"]) == 0
    report = (tmp_path / W.REPORT_NAME).read_text(encoding="utf-8")
    assert report.count("# Source check") == 1
# ------------------------------------------------------------------ run record
# The check that would have caught 2026-09-09..11, when the 08:00 scheduled task
# was created and left suspended three mornings running: the interpreter never
# initialized, so no log line, no report and no toast were written, and nothing
# in the pipeline knew the watch had stopped. A heartbeat inside the run cannot
# catch a run that never starts. Age measured from the last FINISH can.
def _runs(tmp_path):
    return str(tmp_path / W.RUNS_NAME)


def test_run_health_never_when_nothing_recorded(tmp_path):
    state, detail = W.run_health(path=_runs(tmp_path))
    assert state == "never"
    assert "no run has ever been recorded" in detail


def test_run_health_ok_after_a_finished_run(tmp_path):
    p = _runs(tmp_path)
    now = dt.datetime(2026, 9, 11, 8, 2)
    W.record_start(["--copy"], path=p, now=now)
    W.record_finish("reachable", path=p, now=now)
    state, detail = W.run_health(now=now + dt.timedelta(hours=2), path=p)
    assert state == "ok"
    assert "2026-09-11 08:02" in detail


def test_run_health_goes_stale_after_a_missed_day(tmp_path):
    p = _runs(tmp_path)
    fin = dt.datetime(2026, 9, 8, 8, 2)
    W.record_start(["--copy"], path=p, now=fin)
    W.record_finish("reachable", path=p, now=fin)
    # The next morning's fire is due; 26 h is the line.
    assert W.run_health(now=fin + dt.timedelta(hours=25), path=p)[0] == "ok"
    state, detail = W.run_health(now=fin + dt.timedelta(hours=27), path=p)
    assert state == "stale"
    assert "27.0 h ago" in detail


def test_a_started_run_that_never_finished_is_not_healthy(tmp_path):
    """The 2026-09-09 shape exactly: a start on the record, no finish after it."""
    p = _runs(tmp_path)
    W.record_start(["--copy"], path=p, now=dt.datetime(2026, 9, 9, 8, 0))
    state, detail = W.run_health(now=dt.datetime(2026, 9, 9, 9, 0), path=p)
    assert state == "never"
    assert "started 2026-09-09 08:00 and never finished" in detail


def test_a_later_unfinished_run_is_named_even_when_an_older_one_finished(tmp_path):
    p = _runs(tmp_path)
    W.record_start(["--copy"], path=p, now=dt.datetime(2026, 9, 8, 8, 0))
    W.record_finish("reachable", path=p, now=dt.datetime(2026, 9, 8, 8, 3))
    W.record_start(["--copy"], path=p, now=dt.datetime(2026, 9, 9, 8, 0))
    state, detail = W.run_health(now=dt.datetime(2026, 9, 9, 9, 0), path=p)
    assert state == "ok"                       # 25 h is still inside the window
    assert "a later run started 2026-09-09 08:00 and did not finish" in detail


def test_damaged_run_record_reads_as_unknown_never_as_healthy(tmp_path):
    """The opposite trade to the inventory: bookkeeping about runs must not stop
    a run, but it must never be mistaken for a clean bill of health."""
    p = _runs(tmp_path)
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("{not json")
    assert W.read_runs(p) == {"damaged": True}
    assert W.run_health(path=p)[0] == "never"
    # ...and the next run overwrites it rather than dying on it.
    assert W.record_start(["--copy"], path=p) is not None
    assert "damaged" not in W.read_runs(p)


def test_record_start_never_raises_when_it_cannot_write(tmp_path):
    bad = str(tmp_path / "no-such-dir" / W.RUNS_NAME)
    assert W.record_start(["--copy"], path=bad) is None
    assert W.record_finish("reachable", path=bad) is None


# ------------------------------------------------- the retry guard (--once-daily)
def test_completed_today_is_false_until_a_run_reaches_the_shares(tmp_path):
    p = _runs(tmp_path)
    now = dt.datetime(2026, 9, 11, 9, 0)
    assert W.completed_today(now=now, path=p) is False
    W.record_finish("reachable", path=p, now=now.replace(hour=8))
    assert W.completed_today(now=now, path=p) is True


def test_an_off_vpn_run_does_not_stop_the_later_fires_going_to_look(tmp_path):
    """A run that found the shares down did its job and reported honestly, but it
    copied nothing. The 09:00 fire must still go, or a VPN that connects at 08:15
    costs the whole day."""
    p = _runs(tmp_path)
    now = dt.datetime(2026, 9, 11, 9, 0)
    W.record_finish("unreachable", path=p, now=now.replace(hour=8))
    assert W.completed_today(now=now, path=p) is False
    # ...and it is still a run that RAN, so health is fine: that is the VPN's news.
    assert W.run_health(now=now, path=p)[0] == "ok"


def test_yesterdays_success_does_not_satisfy_today(tmp_path):
    p = _runs(tmp_path)
    W.record_finish("reachable", path=p, now=dt.datetime(2026, 9, 10, 8, 2))
    assert W.completed_today(now=dt.datetime(2026, 9, 11, 8, 0), path=p) is False


def test_check_stale_exits_non_zero_and_touches_no_share(tmp_path, monkeypatch, capsys):
    """It has to answer on a machine that is off the VPN, so it must not scan."""
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path)
    monkeypatch.setattr(W, "scan", lambda periods: pytest.fail("--check-stale scanned"))
    assert W.main(["--check-stale"]) == 1
    assert "source watch: never" in capsys.readouterr().out
    W.record_finish("reachable")
    assert W.main(["--check-stale"]) == 0


def test_once_daily_skips_after_a_successful_run(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path)
    monkeypatch.setattr(W, "scan", lambda periods: pytest.fail("--once-daily scanned"))
    W.record_finish("reachable")
    assert W.main(["--once-daily", "--period", "2026.09"]) == 0
    assert "already reached the shares today" in capsys.readouterr().out


def test_a_real_run_records_start_and_finish(tmp_path, monkeypatch, shares):
    oddd, _reports, _ = shares
    _land(oddd, "2026.09 Sep", "1038_ODDD.zip")
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path)
    assert W.main(["--period", "2026.09", "--no-inputs"]) == 0
    doc = W.read_runs()
    assert doc["last_outcome"] == "reachable"
    assert W._parse_stamp(doc["last_finished"]) >= W._parse_stamp(doc["last_started"])
    assert W.run_health()[0] == "ok"


def test_a_dry_run_is_not_a_daily_run(tmp_path, monkeypatch, shares):
    """It stamps neither end, or a --dry-run would leave a start with no finish
    and make a healthy watch look killed."""
    oddd, _reports, _ = shares
    _land(oddd, "2026.09 Sep", "1038_ODDD.zip")
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path)
    W.main(["--period", "2026.09", "--no-inputs", "--dry-run"])
    assert W.read_runs() == {}


def test_an_off_vpn_run_still_counts_as_a_run(tmp_path, monkeypatch):
    monkeypatch.setattr(W, "SRC_ODDD", str(tmp_path / "nope"))
    monkeypatch.setattr(W, "SRC_REPORTS", str(tmp_path / "nope2"))
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path)
    assert W.main(["--period", "2026.09"]) == 2
    assert W.read_runs()["last_outcome"] == "unreachable"
    assert W.run_health()[0] == "ok"


def test_check_today_reads_the_run_record(tmp_path, monkeypatch, capsys):
    """The watchdog asks this, not the report's age (Aaron, 2026-09-21): on 2026-09-21 the
    08:00 run's report was 52 minutes old — perfectly fresh — while the 09:01 fire sat
    suspended and that morning's copy was never going to happen."""
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path)
    assert W.main(["--check-today"]) == 1
    assert "reached the shares today: no" in capsys.readouterr().out
    W.record_finish("reachable")
    assert W.main(["--check-today"]) == 0
    W.record_finish("unreachable")
    assert W.main(["--check-today"]) == 1      # off VPN: the later fires must still go and look


def test_the_watchdog_asks_the_run_record():
    import os
    repo = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    dog = open(os.path.join(repo, "scripts", "watch_task_watchdog.ps1"), encoding="utf-8").read()
    reg = open(os.path.join(repo, "scripts", "register_watchdog_task.ps1"), encoding="utf-8").read()
    assert "--check-today" in dog and "Watch-RanToday" in dog
    assert "Report-IsFresh" in dog                 # still the fallback for an older checkout
    assert "RepetitionInterval" in reg             # -RepeatHours 4 can still restore the morning window
    # One fire a day by default (Aaron, 2026-10-15: "I want this running only at 8am or manually").
    assert '[string]$Time = "08:10"' in reg and "[int]$RepeatHours = 0" in reg


# ---------------------------------------------- the run record lives off the share, 2026-09-23
def test_the_record_is_written_locally_not_on_the_share(tmp_path, monkeypatch):
    """Aaron, 2026-09-23: fix the run record flaw. On 09-22 and 09-23 the 08:00 runs found
    the VPN down, could not write a byte, and left no trace that they had run — so the
    watchdog hunted for a suspended process that did not exist and logged "needs a human
    look" twice, when the answer was "off VPN, nothing to do"."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setattr(W, "shared_runs_path", lambda: str(tmp_path / "gone" / W.RUNS_NAME))
    now = dt.datetime(2026, 9, 23, 8, 0)
    assert W.record_start(["--copy"], now=now) == W.local_runs_path()
    W.record_finish("unreachable", now=now)
    assert os.path.exists(W.local_runs_path())
    assert W.run_health(now=now + dt.timedelta(hours=1))[0] == "ok"


def test_an_unreachable_share_does_not_stop_the_record(tmp_path, monkeypatch):
    """The mirror is best effort. A share that raises on every write must not take the
    local record down with it."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))

    def explode():
        raise OSError("the network path was not found")

    monkeypatch.setattr(W, "shared_runs_path", explode)
    now = dt.datetime(2026, 9, 23, 8, 0)
    assert W.record_start(["--copy"], now=now) is not None
    assert W.record_finish("unreachable", now=now) is not None
    assert W.run_health(now=now)[0] == "ok"


def test_the_share_copy_is_still_written_when_the_share_answers(tmp_path, monkeypatch):
    """Other machines and the dashboard read the shared copy, so it is kept in step."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    shared = tmp_path / "share" / W.RUNS_NAME
    shared.parent.mkdir(parents=True)
    monkeypatch.setattr(W, "shared_runs_path", lambda: str(shared))
    W.record_start(["--copy"], now=dt.datetime(2026, 9, 23, 8, 0))
    W.record_finish("reachable", now=dt.datetime(2026, 9, 23, 8, 2))
    assert json.loads(shared.read_text(encoding="utf-8"))["last_outcome"] == "reachable"


def test_the_newer_of_the_two_copies_wins(tmp_path, monkeypatch):
    """A machine off the VPN for a day holds the newer local record; a fresh checkout has
    only the shared one. Neither is authoritative by itself."""
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    shared = tmp_path / "share" / W.RUNS_NAME
    shared.parent.mkdir(parents=True)
    monkeypatch.setattr(W, "shared_runs_path", lambda: str(shared))

    W._write_one({"last_finished": "2026-09-20 08:02", "last_outcome": "reachable"}, str(shared))
    W._write_one({"last_finished": "2026-09-23 08:02", "last_outcome": "unreachable"},
                 W.local_runs_path())
    assert W.read_runs()["last_outcome"] == "unreachable"

    W._write_one({"last_finished": "2026-09-24 08:02", "last_outcome": "reachable"}, str(shared))
    assert W.read_runs()["last_outcome"] == "reachable"


def test_only_the_shared_copy_still_answers_on_a_fresh_machine(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "empty"))
    shared = tmp_path / "share" / W.RUNS_NAME
    shared.parent.mkdir(parents=True)
    monkeypatch.setattr(W, "shared_runs_path", lambda: str(shared))
    W._write_one({"last_finished": "2026-09-24 08:02", "last_outcome": "reachable"}, str(shared))
    assert W.read_runs()["last_finished"] == "2026-09-24 08:02"


def test_a_report_the_share_refuses_does_not_kill_the_run(tmp_path, monkeypatch, capsys):
    """The other half of the same flaw: save_report wrote to the share unguarded, so an
    off-VPN run died there — one line BEFORE the stamp that would have recorded it."""
    def explode():
        raise OSError("the network path was not found")

    monkeypatch.setattr(W.R, "build_artifacts", explode)
    W.save_report("the scan", {"reachable": False}, log_text="the scan")
    assert "could not write the report to the share" in capsys.readouterr().err

def test_copy_plan_copies_small_files_first_and_odd_extracts_last(tmp_path):
    """Aaron, 2026-10-05: the 08:00 run copied by kind, so ~2 GB of October ODD extracts
    stood between the start of the copy and the seven 1 MB workbooks the CSMs were
    waiting on, and the task's 50-minute limit fell mid-extract — same list, same order,
    the next morning. Workbooks, DCOs and analyses go first; extracts last, smallest first."""
    inv = _inv(
        _rec(W.ODDD, "1100", "2026.10", "not copied", size=349_000_000),
        _rec(W.WORKBOOK, "1075", "2026.10", "not copied", size=1_000_000),
        _rec(W.ODDD, "1038", "2026.10", "not copied", size=6_000_000),
        _rec(W.DCO, "1835", "2026.10", "not copied", size=26_000),
        _rec(W.MRPCPM, "1529", "2026.10", "not copied", size=400_000),
    )
    plan = W.copy_plan(inv, set(), str(tmp_path), stopped=set())
    assert [(r["kind"], r["client"]) for r, _ in plan] == [
        (W.DCO, "1835"), (W.MRPCPM, "1529"), (W.WORKBOOK, "1075"),
        (W.ODDD, "1038"), (W.ODDD, "1100")]


# ------------------------------------------------------------------ the Drop Folder sweep
# Aaron, 2026-11-16: "Drop folder during a file get". A person drops input files in
# `<root>/Drop Folder`; `--copy` files each one into Inputs/ by the same naming the share copy
# and the mail step use, takes it out of the folder, and leaves anything it cannot place.
@pytest.mark.parametrize("name,kind,client", [
    ("1038_ODDD.zip", "ODDD", "1038"),
    ("1038-2026.09-Client 1038-DCO v2_2.xlsx", "DCO", "1038"),
    ("1038-2026.09-Client 1038-Workbook_v2_1_0.xlsx", "Workbook", "1038"),
    ("1075-2026.09-MRPC-Client 1075-MRPCPM_Analysis_v10.xlsx", "MRPCPM", "1075"),
    ("1705-2026.09-Client 1705-Invitation Checking Workbook.xlsx", "ICS workbook", "1705"),
    ("261115_064902-MRPCEnrollmentSummary_v3_13.xlsx", "weekly", None),
    ("CashPleaseSummaryV1_261115_064539.xlsx", "CP weekly", None),
    ("1781_Client 1781 FCU_10.2026_Loan_Marketing_Emails.csv", "CP marketing", "1781"),
    ("ILS-DDA-Count-2026-11-16.txt", "CP weekly", None),
    ("notes from the call.docx", None, None),
    ("1038-2026.09-Client 1038-DCO v2_2.pdf", None, None),
    ("CashPleaseSummaryV1_261115_064539.csv", None, None),
])
def test_a_dropped_file_is_read_by_the_same_naming_as_the_share_and_the_mailbox(name, kind, client):
    assert W.classify_drop(name) == (kind, client)


def test_every_drop_kind_has_an_inputs_folder():
    for name in ("1038_ODDD.zip", "261115_064902-MRPCEnrollmentSummary_v3_13.xlsx",
                 "CashPleaseSummaryV1_261115_064539.xlsx",
                 "1781_Client 1781 FCU_10.2026_Loan_Marketing_Emails.csv"):
        assert W.classify_drop(name)[0] in W.R.INPUT_KIND_DIRS


@pytest.fixture
def drop(tmp_path):
    d = tmp_path / "Drop Folder"; inp = tmp_path / "Inputs"
    d.mkdir(); inp.mkdir()
    return d, inp


def _actions(plan):
    return {it["name"]: it["action"] for it in plan}


def test_the_sweep_files_new_inputs_and_takes_them_out_of_the_folder(drop):
    d, inp = drop
    _land(d, "CashPleaseSummaryV1_261115_064539.xlsx", size=40)
    _land(d, "261115_064902-MRPCEnrollmentSummary_v3_13.xlsx", size=30)
    _land(d, "1038-2026.09-Client 1038-DCO v2_2.xlsx", size=20)
    plan = W.drop_plan(str(d), str(inp))
    assert set(_actions(plan).values()) == {W.DROP_FILE}
    done = W.apply_drop(plan)
    assert [o for _, o in done] == ["filed"] * 3
    assert (inp / "CashPlease" / "CashPleaseSummaryV1_261115_064539.xlsx").stat().st_size == 40
    assert (inp / "MRPC Analyses" / "261115_064902-MRPCEnrollmentSummary_v3_13.xlsx").exists()
    assert (inp / "DCOs" / "1038-2026.09-Client 1038-DCO v2_2.xlsx").exists()
    assert list(d.iterdir()) == []
    assert not list(inp.rglob("*.part"))


def test_a_byte_identical_copy_already_filed_is_removed_from_the_folder(drop):
    d, inp = drop
    name = "CashPleaseSummaryV1_261108_075029.xlsx"
    (inp / "CashPlease").mkdir()
    (inp / "CashPlease" / name).write_bytes(b"same bytes")
    (d / name).write_bytes(b"same bytes")
    plan = W.drop_plan(str(d), str(inp))
    assert _actions(plan) == {name: W.DROP_DUPLICATE}
    assert [o for _, o in W.apply_drop(plan)] == ["removed"]
    assert not (d / name).exists() and (inp / "CashPlease" / name).read_bytes() == b"same bytes"


def test_a_copy_in_the_legacy_flat_folder_counts_as_filed(drop):
    d, inp = drop
    name = "1038-2026.09-Client 1038-DCO v2_2.xlsx"
    (inp / "ARS & MRPC Reports").mkdir()
    (inp / "ARS & MRPC Reports" / name).write_bytes(b"dco")
    (d / name).write_bytes(b"dco")
    assert _actions(W.drop_plan(str(d), str(inp))) == {name: W.DROP_DUPLICATE}


def test_a_different_file_of_the_same_name_is_never_overwritten(drop):
    d, inp = drop
    name = "1038-2026.09-Client 1038-Workbook_v2_1_0.xlsx"
    (inp / "ARS Workbooks").mkdir()
    (inp / "ARS Workbooks" / name).write_bytes(b"opened and saved in Excel")
    (d / name).write_bytes(b"as the data team sent it")
    plan = W.drop_plan(str(d), str(inp))
    assert _actions(plan) == {name: W.DROP_DIFFERS}
    assert [o for _, o in W.apply_drop(plan)] == ["left"]
    assert (inp / "ARS Workbooks" / name).read_bytes() == b"opened and saved in Excel"
    assert (d / name).read_bytes() == b"as the data team sent it"


def _odd(folder, stamp, body="a,b\n1,2\n"):
    import zipfile
    folder.mkdir(exist_ok=True)
    with zipfile.ZipFile(folder / "1509_ODDD.zip", "w") as z:
        z.writestr("1509_ODDD (%s).csv" % stamp if stamp else "1509_ODDD.csv", body)
    return folder / "1509_ODDD.zip"


def test_a_dropped_odd_extract_with_a_newer_pull_replaces_the_held_one(drop):
    """Aaron, 2026-11-22: "yes, newer stamp should replace it automatically": an emailed
    October extract against September's in Inputs). The held one is archived, never deleted."""
    import os
    import time
    d, inp = drop
    held = _odd(inp / "ODDD", "091526_101010", "september\n")
    old = time.time() - 30 * 86400
    os.utime(held, (old, old))
    dropped = _odd(d, "101326_090000", "october rows\n")
    new_bytes = dropped.read_bytes()
    plan = W.drop_plan(str(d), str(inp))
    assert _actions(plan) == {"1509_ODDD.zip": W.DROP_REPLACE}
    done = W.apply_drop(plan)
    assert [o for _, o in done] == ["filed"]
    assert held.read_bytes() == new_bytes
    archived = list((inp / "ODDD" / W.R.ARCHIVE_DIRNAME).iterdir())
    assert [p.name for p in archived] == ["1509_ODDD pulled 2026-09-15 101010.zip"]
    assert W.odd_pull_stamp(archived[0]).month == 9
    assert not dropped.exists() and not list(inp.rglob("*.part"))
    # Today's write time: the share's older extract (an older write) must not overwrite it tomorrow.
    assert held.stat().st_mtime > time.time() - 3600
    lines = "\n".join(W._drop_section({"drop": done}))
    assert "replaced" in lines and "2026-10-13 09:00" in lines and "2026-09-15 10:10" in lines
    assert "replacing an older ODD extract" in W._drop_tail({"drop": done})


def test_a_replaced_extract_never_overwrites_an_earlier_archive(drop):
    d, inp = drop
    _odd(inp / "ODDD", "091526_101010", "september\n")
    arch = inp / "ODDD" / W.R.ARCHIVE_DIRNAME
    arch.mkdir()
    (arch / "1509_ODDD pulled 2026-09-15 101010.zip").write_bytes(b"kept from before")
    _odd(d, "101326_090000", "october\n")
    assert [o for _, o in W.apply_drop(W.drop_plan(str(d), str(inp)))] == ["filed"]
    assert (arch / "1509_ODDD pulled 2026-09-15 101010.zip").read_bytes() == b"kept from before"
    assert (arch / "1509_ODDD pulled 2026-09-15 101010 (2).zip").exists()


@pytest.mark.parametrize("held_stamp, dropped_stamp, why", [
    ("101326_090000", "091526_101010", "not newer"),       # an older pull
    ("101326_090000", "101326_090000", "not newer"),       # the same pull, other bytes
    ("091526_101010", None, "could not be read"),          # the dropped one carries no stamp
])
def test_a_dropped_odd_extract_that_is_not_newer_is_left_and_its_pull_stamps_are_named(drop, held_stamp,
                                                                                     dropped_stamp, why):
    d, inp = drop
    held = _odd(inp / "ODDD", held_stamp, "held\n")
    before = held.read_bytes()
    _odd(d, dropped_stamp, "dropped\n")
    plan = W.drop_plan(str(d), str(inp))
    assert _actions(plan) == {"1509_ODDD.zip": W.DROP_DIFFERS}
    lines = "\n".join(W._drop_section({"drop": W.apply_drop(plan)}))
    assert "Pull stamps: dropped" in lines and why in lines
    assert held.read_bytes() == before and (d / "1509_ODDD.zip").exists()
    assert not (inp / "ODDD" / W.R.ARCHIVE_DIRNAME).exists()


def test_a_replacement_that_fails_leaves_the_held_extract_where_it_was(drop, monkeypatch):
    d, inp = drop
    held = _odd(inp / "ODDD", "091526_101010", "september\n")
    before = held.read_bytes()
    _odd(d, "101326_090000", "october\n")
    plan = W.drop_plan(str(d), str(inp))
    real = W.os.replace

    def refuse_new(src, dst):
        if str(src).endswith(".part"):
            raise OSError("synthetic: the share refused the write")
        return real(src, dst)
    monkeypatch.setattr(W.os, "replace", refuse_new)
    done = W.apply_drop(plan)
    assert done[0][1].startswith("FAILED")
    assert held.read_bytes() == before                           # put back from the archive
    assert not list((inp / "ODDD" / W.R.ARCHIVE_DIRNAME).iterdir())
    assert (d / "1509_ODDD.zip").exists() and not list(inp.rglob("*.part"))
    assert "Drop Folder needs a look" in W._drop_tail({"drop": done})


def test_what_the_sweep_cannot_place_is_left_and_reported(drop):
    d, inp = drop
    _land(d, "notes from the call.docx")
    (d / "sorted by hand").mkdir()
    _land(d, "~$open workbook.xlsx")
    _land(d, "half copied.xlsx.part")
    plan = W.drop_plan(str(d), str(inp))
    assert _actions(plan) == {"notes from the call.docx": W.DROP_UNKNOWN,
                              "sorted by hand": W.DROP_FOLDER}
    lines = "\n".join(W._drop_section({"drop": W.apply_drop(plan)}))
    assert "no input reader knows this name" in lines and "`sorted by hand/`" in lines
    assert (d / "notes from the call.docx").exists() and (d / "sorted by hand").is_dir()
    assert "Drop Folder needs a look (2)." in W._drop_tail({"drop": W.apply_drop(plan)})


def test_a_refused_delete_is_reported_not_raised(drop, monkeypatch):
    d, inp = drop
    _land(d, "CashPleaseSummaryV1_261115_064539.xlsx")
    real = os.remove
    monkeypatch.setattr(W.os, "remove", lambda p: (_ for _ in ()).throw(PermissionError("Operation not permitted"))
                        if str(p).startswith(str(d)) else real(p))
    done = W.apply_drop(W.drop_plan(str(d), str(inp)))
    assert done[0][1].startswith("filed; NOT removed from the Drop Folder")
    assert (inp / "CashPlease" / "CashPleaseSummaryV1_261115_064539.xlsx").exists()
    assert "needs a look (1)" in W._drop_tail({"drop": done})


def test_a_file_still_arriving_is_not_filed_or_removed(drop, monkeypatch):
    import shutil
    d, inp = drop
    src = _land(d, "CashPleaseSummaryV1_261115_064539.xlsx", size=10)
    real = shutil.copy2

    def copy_then_grow(a, b):
        real(a, b)
        with open(src, "ab") as fh:
            fh.write(b"more")
    monkeypatch.setattr(shutil, "copy2", copy_then_grow)
    done = W.apply_drop(W.drop_plan(str(d), str(inp)))
    assert done[0][1].startswith("FAILED: the dropped file changed")
    assert src.exists() and not (inp / "CashPlease" / src.name).exists()
    assert not list(inp.rglob("*.part"))


def test_copy_flag_sweeps_the_drop_folder_and_dry_run_touches_nothing(shares, tmp_path, monkeypatch, capsys):
    oddd, reports, held = shares
    d = tmp_path / "Drop Folder"; d.mkdir()
    _land(d, "CashPleaseSummaryV1_261115_064539.xlsx")
    monkeypatch.setattr(W, "_drop_dir", lambda: str(d))
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path / "ba"); (tmp_path / "ba").mkdir()
    monkeypatch.setattr(W, "_roster", lambda: {})
    dest = held / "CashPlease" / "CashPleaseSummaryV1_261115_064539.xlsx"

    assert W.main(["--period", "2026.09", "--copy", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "## Drop Folder (1) — dry run" in out and "would file" in out
    assert (d / dest.name).exists() and not dest.exists()

    assert W.main(["--period", "2026.09", "--copy"]) == 0
    out = capsys.readouterr().out
    assert dest.exists() and not (d / dest.name).exists()
    assert "Filed 1 from the Drop Folder." in out
    assert "## Drop Folder (1)" in (tmp_path / "ba" / W.REPORT_NAME).read_text(encoding="utf-8")


def test_without_copy_the_drop_folder_is_not_touched(shares, tmp_path, monkeypatch, capsys):
    oddd, reports, held = shares
    d = tmp_path / "Drop Folder"; d.mkdir()
    _land(d, "CashPleaseSummaryV1_261115_064539.xlsx")
    monkeypatch.setattr(W, "_drop_dir", lambda: str(d))
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path / "ba"); (tmp_path / "ba").mkdir()
    monkeypatch.setattr(W, "_roster", lambda: {})
    assert W.main(["--period", "2026.09"]) == 0
    assert (d / "CashPleaseSummaryV1_261115_064539.xlsx").exists()
    assert "Drop Folder" not in capsys.readouterr().out


def test_a_missing_drop_folder_is_one_line_not_a_failure(shares, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(W, "_drop_dir", lambda: None)
    monkeypatch.setattr(W.R, "build_artifacts", lambda: tmp_path / "ba"); (tmp_path / "ba").mkdir()
    monkeypatch.setattr(W, "_roster", lambda: {})
    assert W.main(["--period", "2026.09", "--copy"]) == 0
    assert "Not swept: Drop Folder is not reachable." in capsys.readouterr().out


def test_an_empty_drop_folder_adds_nothing_to_the_report(drop):
    d, inp = drop
    assert W._drop_section({"drop": W.apply_drop(W.drop_plan(str(d), str(inp)))}) == []


def test_the_drop_folder_is_resolved_under_the_data_root(tmp_path, monkeypatch):
    monkeypatch.setenv("RPE_DATA_ROOT", str(tmp_path))
    assert W.R.drop_folder() is None                    # never created
    (tmp_path / W.R.DROP_FOLDER_DIRNAME).mkdir()
    assert W.R.drop_folder() == tmp_path / "Drop Folder"


def test_the_old_dashed_drop_folder_is_read_until_it_is_renamed(tmp_path, monkeypatch):
    monkeypatch.setenv("RPE_DATA_ROOT", str(tmp_path))
    (tmp_path / "-Drop Folder").mkdir()
    assert W.R.drop_folder() == tmp_path / "-Drop Folder"
    (tmp_path / "Drop Folder").mkdir()
    assert W.R.drop_folder() == tmp_path / "Drop Folder"
