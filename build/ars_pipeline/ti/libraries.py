"""
libraries.py — the build reads files with the libraries Sheila ships, or it stops.

A csv is read by pandas, and two versions of pandas do not read one file alike. 1100's November 2026 build on a second
PC kept the NUL characters its ODD holds where blanks belong, and blanked a transaction field that is the same on every
row: every account not mailed was counted as a mailed non-responder, and the deck check passed (2026-12-03). The months
a build saves on a PC carry the same difference into later builds.

`requirements.txt` (released beside the code) is the one list of versions. Import-safe: nothing is read until called.
"""
import importlib.metadata
import sys
from pathlib import Path

READERS = ("pandas", "numpy", "pyarrow")
REQUIREMENTS = Path(__file__).resolve().parents[3] / "requirements.txt"


def pinned(path=None) -> dict:
    """{name: version} of the READERS as requirements.txt pins them; {} where there is no such file."""
    path = Path(path or REQUIREMENTS)
    lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    pairs = (ln.split(";")[0].split("==") for ln in lines if "==" in ln and not ln.lstrip().startswith("#"))
    return {name.strip().lower(): ver.strip() for name, ver in pairs if name.strip().lower() in READERS}


def in_use() -> dict:
    return {name: importlib.metadata.version(name) for name in READERS}


def require(log=print, path=None):
    """Log the versions in use; stop the build, naming each library, when one is not the version released."""
    have, want = in_use(), pinned(path)
    log("libraries: python " + sys.version.split()[0] + ", " + ", ".join(f"{n} {v}" for n, v in have.items()))
    wrong = [n for n in want if have[n] != want[n]]
    if wrong:
        where = {n: Path(importlib.import_module(n).__file__).parent for n in wrong}
        raise SystemExit("This PC's Python has other libraries than the ones Sheila ships, and they read the client's files "
                         "differently: " + "; ".join(f"{n} {have[n]}, not {want[n]} ({where[n]})" for n in wrong))
