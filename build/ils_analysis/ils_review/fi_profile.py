"""
The financial institution profile: the analysts' slide 28 ("FI Demographic Information").

Aaron, 2026-12-01: "I believe slide 28 comes from FedFis." It does. The analysts' FinancialInstitution class reads
one row from the analytics warehouse (FED_FIS joined to CLIENT_SETUP) into `fi_data.csv` in their own working folder,
and the deck macro places it. That file never reaches the data pull, and the warehouse is not reachable from here, so
the profile comes from `sql/ils_fi_profile_all_clients.sql`, run by a person for every client at once and saved as
`Inputs/ILS FI Profile/fi_profile <YYYY-MM-DD>.csv`. The newest file wins.

Nothing is typed in: a client with no row, or no file at all, gets no slide, and the reason goes to the Data Notes
page. A blank cell reads "not in the profile". The active DDA count is the warehouse's (status above 2, not deleted)
and is labelled so, because it is no count the extracts can reproduce.
"""
from __future__ import annotations

import csv
import datetime as _dt
import glob
import os
import re

from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches

from . import theme as T                       # first: it puts build/ on sys.path for the modules below

import rpe_env                                                  # noqa: E402
import shapes                                                   # noqa: E402

KIND = "ILS FI profile"
PATTERN = "fi_profile*.csv"
MISSING = "not in the profile"

# The twelve Federal Reserve districts and their seat's state, as the analysts' FinancialInstitution class prints them.
FED_SEAT_STATE = {"boston": "MA", "new york": "NY", "philadelphia": "PA", "cleveland": "OH", "richmond": "VA",
                  "atlanta": "GA", "chicago": "IL", "st. louis": "MO", "saint louis": "MO", "minneapolis": "MN",
                  "kansas city": "MO", "dallas": "TX", "san francisco": "CA"}


def profile_dir(cfg=None):
    d = getattr(cfg, "fi_profile_dir", None)
    if d:
        return str(d)
    return str(rpe_env.input_dir(KIND, create=False))


def _file_date(path):
    m = re.search(r"(\d{4}-\d{2}-\d{2})", os.path.basename(path))
    if m:
        try:
            return _dt.date.fromisoformat(m.group(1))
        except ValueError:
            pass
    return _dt.date.fromtimestamp(os.path.getmtime(path))


def load(client_id, cfg=None):
    """(row dict, file path, as-of date) for the client, or (None, reason, None). The newest `fi_profile*.csv` by the date
    in its name, else its modified time."""
    try:
        folder = profile_dir(cfg)
    except Exception as exc:                                    # noqa: BLE001 - no data root: say so, never stop the build
        return None, f"the FI profile folder could not be resolved ({type(exc).__name__}: {exc})", None
    files = sorted(glob.glob(os.path.join(folder, PATTERN)), key=lambda p: (_file_date(p), os.path.getmtime(p)))
    if not files:
        return None, (f"no fi_profile <date>.csv in {folder}: run sql/ils_fi_profile_all_clients.sql in the analytics "
                      "warehouse and save the result there"), None
    path = files[-1]
    want = str(client_id).strip().lstrip("0")
    try:
        with open(path, encoding="utf-8-sig", newline="") as fh:
            for r in csv.DictReader(fh):
                row = {(k or "").strip().lower(): (v or "").strip() for k, v in r.items()}
                cid = row.get("client_id", "").split(".")[0].lstrip("0")
                if cid and cid == want:
                    return row, path, _file_date(path)
    except (OSError, csv.Error, UnicodeDecodeError) as exc:
        return None, f"{os.path.basename(path)} could not be read ({type(exc).__name__}: {exc})", None
    return None, f"client {client_id} has no row in {os.path.basename(path)}", None


# ─────────────────────────────────────────── formatting
def _num(v):
    try:
        return float(str(v).replace(",", "").replace("$", ""))
    except (TypeError, ValueError):
        return None


def money_short(v):
    """$1.2B / $845M / $96M from a dollar amount; MISSING when blank."""
    n = _num(v)
    if n is None:
        return MISSING
    if n >= 1e9:
        return f"${n / 1e9:.1f}B"
    if n >= 1e6:
        return f"${n / 1e6:,.0f}M"
    return f"${n:,.0f}"


def count(v):
    n = _num(v)
    return f"{n:,.0f}" if n is not None else MISSING


def date_text(v):
    """MM/DD/YYYY from an ISO or US date; the text as given when it is neither; MISSING when blank."""
    s = str(v or "").strip()
    if not s:
        return MISSING
    for fmt in ("%Y-%m-%d", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M:%S.%f", "%m/%d/%Y", "%m/%d/%y"):
        try:
            return _dt.datetime.strptime(s, fmt).strftime("%m/%d/%Y")
        except ValueError:
            continue
    return s


def text(v):
    s = str(v or "").strip()
    return s if s else MISSING


def fed_district(v):
    s = str(v or "").strip()
    if not s:
        return MISSING
    st = FED_SEAT_STATE.get(s.lower())
    name = "St. Louis" if s.lower() in ("st. louis", "saint louis") else s
    return f"{name}, {st}" if st else s


def headquarters(row):
    city, state = text(row.get("hq_city")), str(row.get("hq_state") or "").strip().upper()
    if city == MISSING:
        return MISSING
    return f"{city.title()}, {state}" if state else city.title()


def version(v):
    n = _num(v)
    if n is None:
        return text(v)
    return f"{n:.1f}"


def panels(row, asof):
    """[(heading, [(label, value), ...]), ...]: the three blocks of the analysts' slide, in their order."""
    return [
        ("Financial institution", [("Headquarters", headquarters(row)),
                                   ("Asset size", money_short(row.get("total_assets"))),
                                   ("Branches", count(row.get("branches"))),
                                   ("Active DDA accounts (warehouse)", count(row.get("active_dda_count"))),
                                   ("Primary federal regulator", text(row.get("primary_regulator"))),
                                   ("Federal Reserve district", fed_district(row.get("fed_district")))]),
        ("Core", [("Core provider", text(row.get("core_provider"))),
                  ("Core product", text(row.get("core_product")))]),
        ("ILS contract", [("ILS go-live", date_text(row.get("ils_go_live"))),
                          ("ILS version", version(row.get("ils_version"))),
                          ("Contract start", date_text(row.get("contract_start"))),
                          ("Contract end", date_text(row.get("contract_end"))),
                          ("Data analyzed through", f"{asof:%m/%d/%Y}" if asof else MISSING)])]


# ─────────────────────────────────────────── the slide
LEFT, RIGHT = 0.50, 12.833
BODY_T = 1.70
PITCH = 0.70                                    # one label and value; six of them end above the 6.72in body bottom


def add_fi_profile(dk, cfg, fr, *, section="fi_profile"):
    """The profile slide, or a list with the one reason it was not built (for the Data Notes page)."""
    row, where, as_of = load(cfg.client_id, cfg)
    if row is None:
        return [f"Financial institution profile not built: {where}."]
    name = cfg.client_name or row.get("client_name")
    src = (f"Source: {os.path.basename(where)} (sql/ils_fi_profile_all_clients.sql: the analytics warehouse's FED_FIS and "
           f"CLIENT_SETUP tables, run {as_of:%b} {as_of.day}, {as_of.year}), row for client {cfg.client_id} {name}. Active "
           "DDA accounts is the warehouse's count of accounts with a status code above 2 that are not deleted, not a count "
           "from this review's extracts. Data analyzed through is this review's as-of date.")
    s = dk.content("Financial institution profile", f"{name}: institution, core and ILS contract", section=section, source=src)
    blocks = panels(row, getattr(fr, "asof", None))
    gap = 0.30
    w = (RIGHT - LEFT - 2 * gap) / 3
    for i, (head, items) in enumerate(blocks):
        x = LEFT + i * (w + gap)
        T.band_real(s, x, BODY_T + 0.05, w, head.upper())
        y = BODY_T + 0.58
        card = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(PITCH * len(items) + 0.16))
        card.adjustments[0] = 0.06
        card.fill.solid()
        card.fill.fore_color.rgb = T.BAND
        card.line.fill.background()
        for j, (label, value) in enumerate(items):
            yy = y + 0.10 + j * PITCH
            shapes.textbox(s, x + 0.2, yy, w - 0.4, 0.30, label, 13, T.SUBTLE, False, PP_ALIGN.LEFT, T.BODY, MSO_ANCHOR.TOP)
            missing = value == MISSING
            shapes.textbox(s, x + 0.2, yy + 0.28, w - 0.4, 0.38, value, 14 if missing else 18,
                           T.SUBTLE if missing else T.NAVY, not missing, PP_ALIGN.LEFT, T.HEAD, MSO_ANCHOR.TOP)
    s.notes_slide.notes_text_frame.text = ("Say first: Here is the institution as the warehouse profile has it, so the "
                                           "figures that follow have their context.\n" + s.notes_slide.notes_text_frame.text)
    return s
