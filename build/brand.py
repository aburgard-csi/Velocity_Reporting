#!/usr/bin/env python3
"""
brand.py — the Velocity deck palette and type roles, defined once.

Before this module the palette was re-declared in SEVEN files under FOUR naming
conventions for the same hex:

    chart_lib.py:9            NAVY / ORANGE / TICK
    ticket_chart.py:8         NAVY / ORANGE / STEEL / TICK
    render_lift.py:8          NAVY / GREY / TICK
    product_mix_slide.py:74   _NAVY_HX / _ORANGE_HX / _GREY_HX / _TICK_HX
    product_mix_slide.py:67   NAVY / ORANGE / ... again, as RGBColor
    build_ars_onepager.py:46  NAVY_HEX / ORANGE_HEX / TICK_HEX / GRID_HEX
    mrpc_charts_gen.py:30     NAVY / STEEL / ORANGE / LIGHT / TICK / GREY

Navy and orange happened to agree everywhere. The GREYS had already drifted —
#CFDBE8, #EEF2F7, #B8C0CA, #E4EAF1 and #C9D6E3 were all in service as "the light
grey", and STEEL meant #7B9BB8 in ARS but #9DB8CC in MRPC.

This module is a CONSOLIDATION, NOT A RESTYLE. Every value below is one that was
already in use, kept under a name that says what it is for. Two colors that
collided under one name (STEEL) are kept as two distinct entries so no rendered
chart changes. Anything that should actually be recolored is a separate,
deliberate change against STYLE.md — not a side effect of this move.

Two representations of each color:
  * bare name  -> "#RRGGBB" string, for matplotlib
  * _RGB suffix -> pptx RGBColor, for shape fills and run colors

Import under whatever local name a module already uses so call sites don't churn:

    from brand import NAVY, ORANGE, TICK                 # chart renderer
    from brand import NAVY_RGB as NAVY, HEAD, BODY       # pptx builder
"""
from pptx.dml.color import RGBColor

# ----------------------------------------------------------------- core palette
NAVY   = "#00274C"   # primary — titles, tiles, bars, table headers
ORANGE = "#F15D22"   # accent — the current period, the highlighted row, pills (CSI Orange, PMS 179; was #F47A29 until the Sept. 2026 brand template)
WHITE  = "#FFFFFF"

# The rest of the CSI palette from "Updated Brand Presentation Sept. 2026" (slide 18). Defined so a builder can
# reach for them by name; no builder uses them yet. NAVY and ORANGE above are the same two colours.
CSI_LIGHT_BLUE = "#035B95"   # PMS 6126C
CSI_GOLD       = "#F8971D"   # PMS 144
CSI_RED        = "#EB2A2E"   # PMS 185

# ----------------------------------------------------------------- greys, by ROLE
# FIVE greys, one per job (Aaron, 2026-11-02: "align the grays across the deck so we don't have
# a bunch of different grays out there"). There were eight, three of them within a few points of
# another doing the same job; those three are now aliases of the grey they duplicated, so an old
# import keeps working and cannot drift away again. A new grey needs a new JOB, not a new hex.
TICK   = "#5A6670"   # text grey: axis ticks, selection subtitles, body grey
LABEL  = "#CFDBE8"   # light on navy: labels, neutral bars, tertiary series
ROWALT = "#EEF2F7"   # pale fill: alternating table rows, light cards and panels
GRID   = "#E4EAF1"   # lines: chart gridlines and the lightest axis spine
MUTED  = "#B8C0CA"   # axis spine grey
PEACH  = "#F6B284"   # section-bar topic text            (one-pager) — a tint of the accent, not a grey

# Retired names, kept so an import keeps working. Each IS the grey above it (2026-11-02).
TILE     = ROWALT    # was #ECF0F4 (one-pager card, ICS panel)
HAIRLINE = GRID      # was #D9DEE5 (ARS + MRPC left spine)
LIGHT    = LABEL     # was #C9D6E3 (ICS + MRPC tertiary series)

# ----------------------------------------------------------------- secondary series
# STEEL meant two different colors in two places: ARS drew #7B9BB8, while ICS and
# MRPC both drew #9DB8CC. Both are kept — collapsing them would silently restyle
# either the ARS ticket chart or the ICS/MRPC tier charts. Which one wins is a
# STYLE.md decision, not a refactor decision.
STEEL      = "#7B9BB8"   # ARS secondary series (ticket_chart)
STEEL_SOFT = "#9DB8CC"   # ICS + MRPC secondary (MRPC Platinum tier)
GOLD       = "#E7A93B"   # ARS Gold tier series (charts_gen)
SLATE      = "#5A7590"   # MRPC 4th categorical series
# A series line drawn OVER navy bars. Navy-on-navy is invisible, and the fix is
# the LINE'S COLOUR, not a white stroke under it (Aaron, 2026-09-01 — casing was
# tried and rejected). Teal clears WCAG's 3:1 non-text contrast against BOTH
# backgrounds the line crosses: 4.02:1 on #00274C and 3.74:1 on white. That is
# near the best any flat colour can manage against those two extremes (3.88:1),
# which is why the earlier attempts reached for a stroke instead.
TEAL       = "#0D9488"   # series line over navy bars (MRPC Enrollments, Still Active)

# ----------------------------------------------------------------- ramps
# Cold ramp for donut slices that are NOT program-eligible (product_mix_slide).
COLD_RAMP = ["#00274C", "#12406E", "#245C8C", "#3D74A0", "#6E93B4", "#9DB4C8",
             "#C0D0DD", "#DDE6ED", "#EAF0F4", "#F2F5F8"]
# Warm ramp for eligible slices — orange at three tints.
WARM_RAMP = ["#F15D22", "#F47D4E", "#F79E7A"]   # ORANGE, then 20% and 40% of the way to white
# MRPC cancellation-reason categories.
CANCEL_RAMP = ["#00274C", "#B9C7D6", "#5A7590", "#CFDBE8", "#F15D22",
               "#D9B44A", "#C98B8B"]


def _rgb(hx):
    return RGBColor(int(hx[1:3], 16), int(hx[3:5], 16), int(hx[5:7], 16))


NAVY_RGB   = _rgb(NAVY)
ORANGE_RGB = _rgb(ORANGE)
WHITE_RGB  = _rgb(WHITE)
TICK_RGB   = _rgb(TICK)
LABEL_RGB  = _rgb(LABEL)
ROWALT_RGB = _rgb(ROWALT)
GRID_RGB   = _rgb(GRID)
PEACH_RGB  = _rgb(PEACH)
TILE_RGB   = _rgb(TILE)
STEEL_SOFT_RGB = _rgb(STEEL_SOFT)

# ----------------------------------------------------------------- type roles
# Mirrors restyle_fonts.py, which enforces these on the finished deck:
#   headings, callouts, KPI tiles, pills, chips, badges -> HEAD
#   body copy, captions, table cells, source lines      -> BODY
# Calibri is named rather than Carlito because PowerPoint resolves Calibri on
# both machines; Carlito is the metric-compatible face matplotlib draws with.
HEAD = "Montserrat"
BODY = "Calibri"
CHART_FONT = "Carlito"


# ---------------------------------------------------------------- money
def usd_compact(v, decimals=2, k_decimals=0):
    """A dollar figure at deck scale: `$1.24M` at a million and up, `$830K` below.

    ONE definition, because there were four and they disagreed (Aaron, 2026-09-11).
    `build_ics_gen`'s Present Value callout divided by a million unconditionally and
    printed **$0.83M** for $830K; `ics_charts_gen` fell back to a full `$830,000`;
    `build_ars_gen` had both an unconditional `m2()` and a correct `_fmtk` two
    hundred lines apart. A reader should not have to learn which slide they are on
    to read a number.

    Below $1,000 the figure is written in full: "$0K" says nothing, and a rounded
    "$1K" for $950 is worse than the four characters it saves.
    """
    a = abs(v)
    sign = "−" if v < 0 else ""          # true minus, not a hyphen, and OUTSIDE the $
    # Rounding decides the unit, not the raw value: $999,999 is "$1,000K" if you
    # pick the unit first, which is a unit nobody writes.
    if a < 1e6 and round(a / 1000) >= 1000:
        a = 1e6
    if a >= 1e6:
        return f"{sign}${a/1e6:,.{decimals}f}M"
    if a >= 1000:
        return f"{sign}${a/1000:,.{k_decimals}f}K"
    return f"{sign}${a:,.0f}"


def bar_labels(values, slot_in, pt=16, bold=True, cents=False, family=CHART_FONT):
    """Value labels for a row of bars `slot_in` inches apart: the full figure ("$12,260") when
    every label fits its own slot, else the compact one ("$12.3K", "$1.2M") for ALL of them.

    Measured with the chart face, never guessed: Client 1195's 2026.10 revenue composition chart
    carried twelve cohorts of five-digit totals on an 11.5-inch figure, and "$12,260 $12,118
    $12,558" ran together (Cindy's review; Aaron, 2026-10-26: "If labels are going to overlap
    we can summarize $17,200 as $17.2k, or M for millions"). The gate cannot see text inside a
    chart image, so the renderer has to prove the fit itself. One form per chart: a reader
    should not meet "$12,260" beside "$12.3K". `cents` labels are per-account figures
    ("$0.52"), which are short and keep their cents when they fit.
    """
    import textfit
    full = [f"${v:,.2f}" if cents else f"${v:,.0f}" for v in values]
    room = slot_in * 0.92                    # a sliver of air between neighbours
    if all(textfit.text_width_in(t, pt, family, bold) <= room for t in full):
        return full
    return [usd_compact(v, decimals=1, k_decimals=1) for v in values]
