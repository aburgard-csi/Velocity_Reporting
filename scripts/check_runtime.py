"""
check_runtime.py -- does a Python carry every library requirements.txt pins, at the pinned version?

`release_launcher.ps1 -Runtime` zips this machine's Python plus the repo .venv's libraries and ships them to every PC. A
library the .venv lacks is then missing everywhere: on 2026-12-09 the .venv had no xlrd, which the shipped runtime of
2026-09-15 did, and a Transaction Intelligence build that reads an ICS referral .xls stopped on it. The release runs
this against the staged runtime before anything reaches the share.

    python scripts/check_runtime.py [--requirements requirements.txt]      # exit 1, naming each library, on a gap

Only reads. A line's environment marker (`; sys_platform == "win32"`) is honoured, so pywin32 is asked for on Windows only.
"""
import argparse
import importlib.metadata
import sys
from pathlib import Path

REQUIREMENTS = Path(__file__).resolve().parents[1] / "requirements.txt"


def pinned(path=REQUIREMENTS) -> dict:
    """{name: version} of every `name==version` line that applies on this machine."""
    from packaging.requirements import Requirement
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        req = Requirement(line)
        if req.marker is not None and not req.marker.evaluate():
            continue
        exact = [s.version for s in req.specifier if s.operator == "=="]
        if exact:
            out[req.name.lower()] = exact[0]
    return out


def gaps(path=REQUIREMENTS) -> list[str]:
    """One line per library that is missing or at another version; [] when the runtime matches."""
    out = []
    for name, want in pinned(path).items():
        try:
            have = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            out.append(f"{name}: not installed, requirements.txt pins {want}")
            continue
        if have != want:
            out.append(f"{name}: {have}, requirements.txt pins {want}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--requirements", default=str(REQUIREMENTS))
    a = ap.parse_args(argv)
    found = gaps(a.requirements)
    for g in found:
        print(g)
    print(f"{sys.executable}: " + (f"{len(found)} library gap(s)" if found else "every pinned library at its version"))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
