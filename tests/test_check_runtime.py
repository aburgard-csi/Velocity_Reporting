"""The runtime release checks the staged Python against requirements.txt (scripts/check_runtime.py), and requirements.txt
pins xlrd, which the Transaction Intelligence ICS lens needs for a referral .xls (2026-12-09: the .venv had none)."""
import importlib.metadata
import os

import check_runtime as CR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _req(tmp_path, text):
    p = tmp_path / "requirements.txt"
    p.write_text(text, encoding="utf-8")
    return p


def test_xlrd_is_pinned():
    assert "xlrd" in CR.pinned()


def test_a_matching_runtime_has_no_gaps(tmp_path):
    have = importlib.metadata.version("packaging")
    assert CR.gaps(_req(tmp_path, f"# a note\npackaging=={have}\n\n")) == []


def test_a_missing_or_other_version_is_named(tmp_path):
    req = _req(tmp_path, "packaging==0.0.1\nno-such-library-rpe==1.0\n")
    found = CR.gaps(req)
    assert any(g.startswith("packaging:") and "pins 0.0.1" in g for g in found)
    assert any(g.startswith("no-such-library-rpe: not installed") for g in found)
    assert CR.main(["--requirements", str(req)]) == 1


def test_a_marker_for_another_platform_is_not_asked_for(tmp_path):
    req = _req(tmp_path, 'no-such-library-rpe==1.0; sys_platform == "no-such-platform"\n')
    assert CR.pinned(req) == {} and CR.main(["--requirements", str(req)]) == 0


def test_the_runtime_release_checks_the_staged_python_before_it_reaches_the_share():
    src = open(os.path.join(ROOT, "scripts", "release_launcher.ps1"), encoding="utf-8").read()
    check = src.index("check_runtime.py")
    assert src.index("'Lib\\site-packages') /E") < check < src.index("rpe-runtime.part")
