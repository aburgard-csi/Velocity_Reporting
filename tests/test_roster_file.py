"""The client roster is <RPE_DATA_ROOT>/Config/clients.md and never a repo file (Aaron, 2026-12-09).

"make sure client names are only stored in CSM_Reporting, not in github": the repo is public,
so the roster moved to the share and `rpe_env.roster_file()` is its one resolver.
"""
import os
from pathlib import Path

import pytest

import rpe_env as R
import build_month as BM

REPO = Path(__file__).resolve().parent.parent


def test_rpe_roster_replaces_the_path(monkeypatch, tmp_path):
    f = tmp_path / "roster.md"
    monkeypatch.setenv("RPE_ROSTER", str(f))
    assert R.roster_file() == f


def test_the_default_is_clients_md_in_config(monkeypatch, tmp_path):
    monkeypatch.delenv("RPE_ROSTER", raising=False)
    monkeypatch.setenv("RPE_DATA_ROOT", str(tmp_path))
    assert R.roster_file() == tmp_path / "Config" / "clients.md"


@pytest.mark.parametrize("env, fn, name", [
    ("RPE_ROSTER", "roster_file", "clients.md"),
    ("RPE_CLIENT_NAMES", "client_names_file", "client_names.json"),
    ("RPE_CSM_LIST", "csm_list_file", "Client CSM List.csv"),
    ("RPE_CSM_CONTACTS", "csm_contacts_file", "CSM Contacts.csv"),
])
def test_config_files_are_read_from_config_and_from_the_root_until_moved(monkeypatch, tmp_path, env, fn, name):
    """Aaron, 2026-12-10: the root keeps only CSM Sheila App.bat and the user guide. Until a file is moved
    into Config/, its root copy is read; once it is in Config/, Config/ wins. One copy either way."""
    monkeypatch.delenv(env, raising=False)
    monkeypatch.setenv("RPE_DATA_ROOT", str(tmp_path))
    resolve = getattr(R, fn)
    assert resolve() == tmp_path / "Config" / name
    (tmp_path / name).write_text("x", encoding="utf-8")
    assert resolve() == tmp_path / name
    (tmp_path / "Config").mkdir()
    (tmp_path / "Config" / name).write_text("x", encoding="utf-8")
    assert resolve() == tmp_path / "Config" / name


def test_a_missing_roster_raises_rather_than_reading_as_nothing_to_build(monkeypatch, tmp_path):
    monkeypatch.setenv("RPE_ROSTER", str(tmp_path / "absent.md"))
    for read in (BM.read_roster, BM.read_cashplease_roster, BM.read_ils_roster):
        with pytest.raises(FileNotFoundError, match="CSM_Reporting"):
            read()


def test_the_parsers_follow_rpe_roster_set_after_import(monkeypatch, tmp_path):
    f = tmp_path / "clients.md"
    f.write_text("## Active clients\n\n| ID | Client | Path | ARS | ICS | MRPC | Deck |\n| --- | --- | --- | --- | --- | --- | --- |\n"
                 "| 9001 | Client 9001 | MM | yes | — | — | ARS |\n", encoding="utf-8")
    monkeypatch.setenv("RPE_ROSTER", str(f))
    active, _skipped = BM.read_roster()
    assert [row[0] for row in active] == ["9001"]


def test_the_suite_reads_the_synthetic_roster():
    assert Path(os.environ["RPE_ROSTER"]).name == "clients_roster.md"
    assert BM.read_roster()[0], "the synthetic roster parses to an empty build list"


def test_the_roster_is_not_in_the_repo_and_is_not_shipped():
    assert not (REPO / "clients.md").exists() or "/clients.md" in (REPO / ".gitignore").read_text(encoding="utf-8")
    assert "/clients.md" in (REPO / ".gitignore").read_text(encoding="utf-8")
    assert "'clients.md'" not in (REPO / "scripts" / "release_launcher.ps1").read_text(encoding="utf-8")
