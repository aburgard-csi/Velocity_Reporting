"""validation/name_leaks.py: no client name in a tracked file (Aaron, 2026-12-09). Synthetic names only."""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "validation"))
import name_leaks as NL                                          # noqa: E402

NAMES = {"Brightwater Federal Credit Union": "9001", "Brightwater FCU": "9001", "Capital Bank": "9002",
         "First State Bank": "9003"}


def leaks(files, allow=()):
    return [(f, i, n) for f, i, n, _ in NL.find_leaks(NAMES, list(allow), list(files), read=files.get)]


def test_a_distinctive_name_is_found_in_any_case():
    files = {"a.md": "built for Brightwater FCU\n", "b.py": "x = 'BRIGHTWATER FCU'\n"}
    assert leaks(files) == [("a.md", 1, "Brightwater FCU"), ("b.py", 1, "BRIGHTWATER FCU")]


def test_a_generic_name_counts_only_beside_its_own_id():
    files = {"a.md": "the Capital Bank tab\n9002 Capital Bank stopped\nCapital Bank (9002) again\n"
                     "9002-2026.09-Capital Bank-DCO.xlsx\n9009 Capital Bank is someone else\n"}
    assert [i for _, i, _ in leaks(files)] == [2, 3, 4]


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
