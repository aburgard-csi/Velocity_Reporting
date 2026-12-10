#!/usr/bin/env python3
"""peer_groups.py: which other clients a client is compared with on Live Review's "How you compare" (Aaron, 2026-12-09:
"add a slider on peer slides where you can switch between all clients, Fed region, regulator, and geographic region").

Every group is a subset of the program's peers. The arithmetic for each subset is the one every comparison uses
(`peer_compare.evaluate`, from `peers.peers_screen`). This module only says which group a client is in and where that
came from. NOTHING HERE IS INFERRED:

    region      the client's state in `Client CSM List.csv`, placed in one of the four Census Bureau regions.
    regulator   `primary_regulator` from the FedFis institution profile (`sql/ils_fi_profile_all_clients.sql`, saved
                by a person as `Inputs/ILS FI Profile/fi_profile <date>.csv`, read by the ILS deck's own reader). A
                client with no profile row that the CSM list types as a credit union is NCUA, by definition. A bank
                with no profile row has no regulator on file: it is never matched to an FDIC record by its name.
    fed         `fed_district` from the same profile. A district is never taken from the state, because a state
                can be split between two districts.

A client whose group is not on file is shown that it is not on file. A peer whose group is not on file is not in the
group, and the page says how many of those there were. A peer's group never reaches the page. Only the subset's
values and client numbers do, as on the all-clients strip.

Import-safe. Reads the share only when `profiles` is called.
"""
import csv
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BUILD = os.path.abspath(os.path.join(HERE, os.pardir))
if BUILD not in sys.path:
    sys.path.insert(0, BUILD)

# (key, button label). "all" is the program's whole peer set and is always first.
GROUPS = (("all", "All clients"), ("fed", "Fed district"), ("regulator", "Regulator"), ("region", "Region"))

CENSUS_REGIONS = {
    "Northeast": "CT ME MA NH RI VT NJ NY PA",
    "Midwest": "IL IN MI OH WI IA KS MN MO NE ND SD",
    "South": "DE DC FL GA MD NC SC VA WV AL KY MS TN AR LA OK TX",
    "West": "AZ CO ID MT NV NM UT WY AK CA HI OR WA",
}
REGION_OF = {s: r for r, states in CENSUS_REGIONS.items() for s in states.split()}

SOURCES = ("Region is the state on file in the Client CSM List, in the Census Bureau's four regions. Regulator and Fed "
           "district are the FedFis institution profile's (sql/ils_fi_profile_all_clients.sql), by client number; a "
           "credit union with no profile row is NCUA. Nothing is matched by name and no district is taken from a state. "
           "A client whose group is not on file is not in any group.")


def _cid(v):
    return str(v or "").strip().split(".")[0].lstrip("0")


def _csm_rows():
    """{client id: (state, FI type)} from the Client CSM List, or {} when there is none (an empty data root)."""
    try:
        import rpe_env
        p = rpe_env.csm_list_file()
    except (Exception, SystemExit):                             # noqa: BLE001 - no data root: no groups, never a crash
        return {}
    if p is None or not os.path.isfile(str(p)):
        return {}
    out = {}
    with open(p, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            cid = _cid(r.get("client_id"))
            if cid:
                out[cid] = ((r.get("state") or "").strip().upper(), (r.get("fi_type") or "").strip())
    return out


_CACHE = {}
_CACHE_SECONDS = 600       # one page build reads each client's row once; Sheila's long-lived process still sees a new file


def _profile_loader():
    """The ILS deck's own FedFis profile reader (`ils_review.fi_profile.load`), cached per client for a few minutes, or
    None when it cannot be imported. The reader re-reads the newest file on every call, and a page asks for every peer
    on every program."""
    try:
        from ils_analysis.ils_review import fi_profile
    except Exception:                                           # noqa: BLE001 - the page never stops for the profile
        return None

    def load(cid):
        now = time.time()
        hit = _CACHE.get(cid)
        if hit is None or now - hit[0] > _CACHE_SECONDS:
            hit = (now, fi_profile.load(cid))
            _CACHE[cid] = hit
        return hit[1]
    return load


def _regulator(v):
    s = " ".join(str(v or "").split())
    if not s:
        return None
    u = s.upper()
    if u in ("FRB", "FED", "FEDERAL RESERVE", "FEDERAL RESERVE BOARD", "FEDERAL RESERVE SYSTEM"):
        return "Federal Reserve"
    return u if len(u) <= 5 else s


def _district(v):
    s = " ".join(str(v or "").split())
    if not s:
        return None
    if s.lower() in ("st. louis", "saint louis", "st louis"):
        return "St. Louis"
    return s.title() if s.islower() or s.isupper() else s


def profiles(ids, csm=None, load=None):
    """{client id: {"fed": str|None, "regulator": str|None, "region": str|None}} for `ids`. `csm` and `load` replace the
    two readers (tests)."""
    csm = _csm_rows() if csm is None else csm
    load = _profile_loader() if load is None else load
    out = {}
    for raw in ids:
        cid = _cid(raw)
        state, fi_type = csm.get(cid, ("", ""))
        row = None
        if load is not None and cid:
            try:
                row = load(cid)[0]
            except (Exception, SystemExit):                     # noqa: BLE001 - rpe_env exits on an unset data root: no groups, never a stopped page
                row = None
        reg = _regulator((row or {}).get("primary_regulator"))
        if reg is None and fi_type.lower().startswith("credit union"):
            reg = "NCUA"
        out[cid] = {"fed": _district((row or {}).get("fed_district")), "regulator": reg, "region": REGION_OF.get(state)}
    return out


def phrase(key, value):
    """The words a sentence adds after "N ARS clients"."""
    if key == "fed":
        return f"in the {value} Fed district"
    if key == "regulator":
        return f"regulated by the {value}" if value in ("NCUA", "OCC", "FDIC", "Federal Reserve") else f"with {value} as regulator"
    if key == "region":
        return f"in the {value} (Census region)"
    return ""


def option_label(key, value):
    """The switch's button: the group and, when the client has one, which."""
    base = dict(GROUPS)[key]
    return f"{base}: {value}" if value else base


def not_on_file(key):
    """Said on the page, which the client sees: plain words; the file behind it is named in the Sources drawer."""
    return {"fed": "This client's Fed district is not on file yet, so there is no Fed district comparison.",
            "regulator": "This client's regulator is not on file yet, so there is no regulator comparison.",
            "region": "This client's state is not on file, so there is no region comparison."}[key]
