"""validation/name_leaks.py: no client name in a tracked file (Aaron, 2026-12-09). Synthetic names only."""
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "validation"))
import name_leaks as NL                                          # noqa: E402

NAMES = {"Brightwater Federal Credit Union": "9001", "Brightwater FCU": "9001", "Greater Valley Bank": "9002",
         "Second Exchange Bank": "9003"}


def leaks(files, allow=()):
    return [(f, i, n) for f, i, n, _ in NL.find_leaks(NAMES, list(allow), list(files), read=files.get)]


def test_a_distinctive_name_is_found_in_any_case():
    files = {"a.md": "built for Brightwater FCU\n", "b.py": "x = 'BRIGHTWATER FCU'\n"}
    assert leaks(files) == [("a.md", 1, "Brightwater FCU"), ("b.py", 1, "BRIGHTWATER FCU")]


def test_a_generic_name_counts_as_written_outside_the_descriptor_code():
    files = {"a.md": "the Greater Valley Bank tab\na greater valley bank is a phrase\n"}
    assert [i for _, i, _ in leaks(files)] == [1]


def test_in_the_descriptor_code_a_generic_name_counts_only_beside_its_own_id():
    text = ("the Greater Valley Bank tab\n9002 Greater Valley Bank stopped\nGreater Valley Bank (9002) again\n"
            "9002-2026.09-Greater Valley Bank-DCO.xlsx\n9009 Greater Valley Bank is someone else\n")
    assert [i for _, i, _ in leaks({"tests/test_ti_x.py": text})] == [2, 3, 4]
    assert [i for _, i, _ in leaks({"build/ars_pipeline/ti/x.py": text})] == [2, 3, 4]


def test_ids_and_placeholders_are_clean():
    assert leaks({"a.md": "client 9001 and Client 9003 and 9002\n"}) == []


def test_the_allow_list_clears_a_string_that_is_not_about_the_client():
    files = {"t.py": '"OPC*BRIGHTWATER FCU FINANCE"\n'}
    assert leaks(files, allow=["BRIGHTWATER FCU FINANCE"]) == []


def test_without_the_share_it_skips_and_says_so(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("RPE_ROSTER", str(tmp_path / "absent.md"))
    assert NL.main([]) == 2
    assert "SKIPPED" in capsys.readouterr().out


def test_the_check_is_a_step_of_the_qa_gate():
    src = open(os.path.join(REPO, "validation", "qa_all.py"), encoding="utf-8").read()
    assert "name_leaks.py" in src and "CLIENT-NAME CHECK SKIPPED" in src


@pytest.fixture
def validator(monkeypatch):
    """validate_deck reloaded under a given RPE_CLIENT_NAMES; reloaded again afterwards with the
    suite's own environment, so later tests never see this test's module state."""
    import importlib
    sys.path.insert(0, os.path.join(REPO, "build"))
    import rpe_env
    import validate_deck

    def load(path):
        monkeypatch.setenv("RPE_CLIENT_NAMES", path)
        rpe_env._client_names_cache.clear()
        return importlib.reload(validate_deck)
    yield load
    monkeypatch.undo()
    rpe_env._client_names_cache.clear()
    importlib.reload(validate_deck)


def test_the_validator_fails_when_the_share_is_there_but_the_names_file_is_not(validator, tmp_path):
    V = validator(str(tmp_path / "client_names.json"))
    assert [f[0] for f in V.names_file_findings()] == ["FAIL"]


def test_the_validator_fails_on_a_damaged_names_file(validator, tmp_path):
    bad = tmp_path / "client_names.json"
    bad.write_text("{not json", encoding="utf-8")
    V = validator(str(bad))
    assert [f[0] for f in V.names_file_findings()] == ["FAIL"]


def test_the_validator_reads_the_reference_clients_from_the_names_file(validator):
    V = validator(os.path.join(REPO, "tests", "fixtures", "client_names.json"))
    assert V.names_file_findings() == [] and "Client 1539" in V.REFERENCE_CLIENTS
