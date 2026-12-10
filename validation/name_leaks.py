#!/usr/bin/env python3
"""name_leaks.py — no client name in a file git tracks (Aaron, 2026-12-09).

    python validation/name_leaks.py            # exit 1 on a leak, 0 clean, 2 when the names cannot be read

"make sure client names are only stored in CSM_Reporting, not in github": the repo is public. The
names this checks for are read at RUN time from the share, never from the repo:

  * the roster, `<RPE_DATA_ROOT>/Config/clients.md` (`rpe_env.roster_file()`), every table's Client cell;
  * `<RPE_DATA_ROOT>/Config/Client CSM List.csv`, every column whose header has "name" in it;
  * `<RPE_DATA_ROOT>/Config/client_names.json` (`rpe_env.client_names()`): the CashPlease sheet names, the
    reference clients, `leak_check_aliases` (short forms, {name: id}) and `leak_check_allow` (strings
    that contain a client's name but are not about the client, such as a competitor's name in the
    Transaction Intelligence dictionaries).

What counts as a leak, and why it is not plain substring matching:
  * a DISTINCTIVE name (any word outside GENERIC_WORDS) anywhere, case ignored, on word boundaries;
  * a GENERIC name (one made only of words like First, State, Capital, Bank) as written, case kept;
    in the Transaction Intelligence code and tests (DESCRIPTOR_CODE) only beside its own client id
    ("<id> <name>", "<name> (<id>)", "<id>-2026.09-<name>-..."): there such a name is far more often a
    competitor in a merchant descriptor, and flagging it would bury the real leaks.

Without the share (CI, off VPN) it cannot know the names and says so loudly; qa_all reports it as
SKIPPED, never as clean. CI therefore cannot catch a name a branch adds: run the gate on the VPN.
"""
import csv
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(REPO, "build"))

GENERIC_WORDS = set("""bank banks credit union federal fcu cu savings trust national first community the of and state company co
inc inc. financial na n.a. county valley citizens peoples people home farmers security american united city south north west east
central heritage mutual sb fsb new great river members family commercial choice academy partners employees country classic greater
source share services summit edge point second fort falls exchange green lakes twin eagle springs states copper association northern
america leading alliance premier capital & tn co. bank, association, ssb""".split())
SKIP_SUFFIXES = (".pptx", ".xlsx", ".docx", ".png", ".jpg", ".jpeg", ".gif", ".ttf", ".otf", ".zip", ".pdf", ".ico",
                 ".mcpb", ".woff", ".woff2", ".pyc")
# Data the Transaction Intelligence build matches descriptors against: institution names as
# competitors, never as clients. Checked for id-anchored names only.
INSTITUTION_DATA = ("build/ars_pipeline/ti/dictionaries/",)
# Code and tests that match merchant descriptors, where a generic name ("<word> Bank") is far more often
# a competitor than a client: there a generic name counts only beside its own id. Everywhere else a
# generic name counts as written (case kept), alone or not.
DESCRIPTOR_CODE = ("build/ars_pipeline/ti/", "tests/test_ti_", "build/ils_pipeline/kickoff/_v5/")


def is_generic(name):
    return all(w.lower().strip(",.") in GENERIC_WORDS for w in name.split())


def load_names():
    """({name: id}, [allowed strings]) from the share, or None when it cannot be read."""
    try:
        import rpe_env as R
        roster = R.roster_file()
        names_doc = R.client_names()
        csm_list = R.csm_list_file()
    except BaseException:                       # no data root: SystemExit from rpe_env
        return None
    if not roster.is_file():
        return None
    names = {}
    for m in re.finditer(r"^\|\s*(\d{3,5})\s*\|\s*([^|]+?)\s*\|", roster.read_text(encoding="utf-8"), re.M):
        n = m.group(2).replace("*", "").strip()
        if n and n != "Client" and not re.fullmatch(r"Client \d+", n):
            names.setdefault(n, m.group(1))
    if csm_list is not None and csm_list.is_file():
        with open(csm_list, encoding="utf-8-sig", newline="") as fh:
            for row in csv.DictReader(fh):
                cid = (row.get("client_id") or "").strip()
                for k, v in row.items():
                    if cid and k and "name" in k.lower() and (v or "").strip():
                        names.setdefault(v.strip(), cid)
    for cid, n in (names_doc.get("cashplease_sheet_names") or {}).items():
        names.setdefault(n, cid)
    for n in names_doc.get("reference_clients") or []:
        names.setdefault(n, "")
    for n, cid in (names_doc.get("leak_check_aliases") or {}).items():
        names.setdefault(n, cid)
    names = {n: c for n, c in names.items() if len(n) >= 4}
    return names, list(names_doc.get("leak_check_allow") or [])


def tracked_files(repo=REPO):
    out = subprocess.run(["git", "-C", repo, "ls-files", "-z"], capture_output=True, text=True, encoding="utf-8")
    return [f for f in out.stdout.split("\0") if f and not f.lower().endswith(SKIP_SUFFIXES)]


def find_leaks(names, allow, files, read=None):
    """[(file, line no, name, line text)] for every leak."""
    read = read or (lambda f: open(os.path.join(REPO, f), encoding="utf-8").read())
    distinct = sorted((n for n in names if not is_generic(n)), key=len, reverse=True)
    generic = sorted((n for n in names if is_generic(n) and names[n]), key=len, reverse=True)
    d_rx = re.compile(r"(?<![\w])(" + "|".join(map(re.escape, distinct)) + r")(?![\w])", re.I) if distinct else None
    g_alt = "|".join(map(re.escape, generic))
    g_rx = (re.compile(r"\b(\d{3,5})(?:[ _]*[-–—:]?[ _]*|-\d{4}[.-]\d{2}(?:-[A-Z]{2,5})*-)(" + g_alt + r")(?![\w])"
                       r"|(?<![\w])(" + g_alt + r")\s*[\(\[]?\s*(\d{3,5})\b", re.I) if generic else None)
    alone_rx = re.compile(r"(?<![\w])(" + g_alt + r")(?![\w])") if generic else None
    allow_rx = re.compile("|".join(map(re.escape, allow)), re.I) if allow else None
    lower = {n.lower(): n for n in names}
    out = []
    for f in files:
        try:
            text = read(f)
        except (UnicodeDecodeError, OSError):
            continue
        institution = f.startswith(INSTITUTION_DATA)
        descriptors = institution or f.startswith(DESCRIPTOR_CODE)
        for i, line in enumerate(text.splitlines(), 1):
            scan = allow_rx.sub(" ", line) if allow_rx else line
            if d_rx and not institution:
                for m in d_rx.finditer(scan):
                    out.append((f, i, m.group(1), line.strip()))
            if alone_rx and not descriptors:
                for m in alone_rx.finditer(scan):
                    out.append((f, i, m.group(1), line.strip()))
            if g_rx:
                for m in g_rx.finditer(scan):
                    cid, name = (m.group(1), m.group(2)) if m.group(2) else (m.group(4), m.group(3))
                    if names.get(lower.get(name.lower(), name)) == cid:
                        out.append((f, i, name, line.strip()))
    seen, unique = set(), []
    for leak in out:                            # a generic name beside its id is found by both patterns
        key = (leak[0], leak[1], leak[2].lower())
        if key not in seen:
            seen.add(key)
            unique.append(leak)
    return unique


def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    loaded = load_names()
    if loaded is None:
        print("name leaks: SKIPPED — the roster on the share (<RPE_DATA_ROOT>/Config/clients.md) could not be read; "
              "nothing was checked")
        return 2
    names, allow = loaded
    leaks = find_leaks(names, allow, tracked_files())
    print(f"name leaks: {len(leaks)} client name(s) in tracked files ({len(names)} names checked)")
    for f, i, name, line in leaks[:200]:
        print(f"  {f}:{i}: '{name}' — {line[:120]}")
    return 1 if leaks else 0


if __name__ == "__main__":
    sys.exit(main())
