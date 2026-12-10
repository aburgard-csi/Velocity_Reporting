"""Live Review's surfaces. Light by default in the CSI web style (Aaron, 2026-12-10: "the live review site is too dark. Let's
lighten the mood. Use the standard CSI style guide."); the dark theme, chosen with D, keeps the liquid glass of 2026-11-04.
Both themes define every surface token, the page works with no blur and with less transparency asked for, nothing reaches the
network, and text stays legible on every layer.

Reads only the bundled stylesheet; nothing here touches the share.
"""
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(REPO, "scripts"), os.path.join(REPO, "build"), os.path.join(REPO, "build", "ars_pipeline")]

from review_page.page import render_page                       # noqa: E402

CSS_PATH = os.path.join(REPO, "build", "review_page", "static", "live.css")
JS_PATH = os.path.join(REPO, "build", "review_page", "static", "live.js")
SURFACE_TOKENS = ["--page", "--stage", "--stage-line", "--stage-shadow", "--card-a", "--card-b", "--rim", "--rim-low",
                  "--glass-shadow", "--sheen", "--pill", "--pill-ink", "--tbl", "--gl", "--drawer", "--bar-a", "--bar-b",
                  "--bar-solid", "--ch-ink", "--ch-text2", "--ch-fill", "--ch-surface", "--ch-line", "--ch-axis", "--ch-accent",
                  "--ch-border", "--ch-top", "--ch-hover", "--ch-ok", "--ch-shadow", "--ch-scroll",
                  "--sel", "--sel-ink", "--sel-shadow", "--sel-n", "--sel-n-ink"]
DARK = ':root[data-theme="dark"]{'


def _css():
    return open(CSS_PATH, encoding="utf-8").read()


def _block(css, opener):
    """The body of the first rule that starts with `opener`, braces balanced."""
    i = css.index(opener) + len(opener)
    depth, j = 1, i
    while depth:
        depth += {"{": 1, "}": -1}.get(css[j], 0)
        j += 1
    return css[i:j - 1]


def _tokens(body):
    return {k: v.strip() for k, v in re.findall(r"(--[a-z0-9-]+):([^;}]+)", body)}


def _themes():
    css = _css()
    return _tokens(_block(css, ":root{")), _tokens(_block(css, DARK))


def test_every_surface_token_is_defined_for_light_and_for_dark():
    light, dark = _themes()
    for tok in SURFACE_TOKENS:
        assert tok in light, "%s is not defined in :root" % tok
        assert tok in dark, "%s is not redefined for [data-theme=dark]" % tok


def test_light_is_the_default_whatever_the_os_setting():
    """Aaron, 2026-12-10: a PC set to dark turned the page dark. Dark is now only what D (or ?theme=dark) picks."""
    assert "prefers-color-scheme" not in _css()
    assert "prefers-color-scheme" not in open(JS_PATH, encoding="utf-8").read()


def test_the_light_theme_is_the_csi_web_page():
    """The values of .claude/skills/velocity-artifact-design/assets/velocity-page.css: a flat #F5F7FA ground, white cards,
    a translucent white bar with navy ink, navy for the selected item. No gradient backdrop, no dark bar."""
    light, _ = _themes()
    assert light["--ground"].upper() == "#F5F7FA" and light["--page"].upper() == "#F5F7FA"
    assert "gradient" not in light["--page"] and light["--stage"] == "transparent"
    assert light["--card-a"].upper() == light["--card-b"].upper() == "#FFFFFF"
    assert light["--ch-ink"].upper() == "#00274C" and light["--sel"].upper() == "#00274C" and light["--sel-ink"].upper() == "#FFFFFF"
    assert light["--bar-a"].startswith("rgba(255,255,255,") and light["--bar-b"].startswith("rgba(255,255,255,")
    for hard in ("#4DB2EE", "#04202F", "#BFE6FB"):        # the dark theme's selected state, only in its own block now
        assert hard not in _css().replace(_block(_css(), DARK), "")


def test_the_palette_is_the_finance_dashboards_blue_and_the_surfaces_leave_it_alone():
    """Aaron, 2026-11-06: "i don't like the orange highlight. use the color scheme from my financial dashboard."
    The highlight token keeps its old name (--orange) but is the dashboard's accent; the second chart series is its amber."""
    light, dark = _themes()
    assert light["--orange"].upper() == "#0E6FB0" and light["--navy"].upper() == "#00274C"
    assert dark["--orange"].upper() == "#58B6EC"
    assert light["--c-orange"].upper() == "#D08A1A" and dark["--c-orange"].upper() == "#E5B15B"
    assert "#F15D22" not in _css().upper().replace("#F15D22;border", "")   # no orange highlight left, but for the title card's deck wedge


def test_blur_has_a_fallback_and_less_transparency_is_honoured():
    css = _css()
    assert css.count("backdrop-filter") == css.count("-webkit-backdrop-filter") * 2   # every blur carries its prefixed twin
    assert "@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px)))" in css
    assert "prefers-reduced-transparency:reduce" in css and "prefers-contrast:more" in css
    assert "prefers-reduced-motion:reduce" in css
    fb = _block(css, "@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){")
    for opener in (":root{", DARK):
        toks = _tokens(_block(fb, opener))
        for tok in ("--stage", "--card-a", "--card-b", "--bar-a", "--bar-b"):
            assert toks[tok].startswith("#"), "%s %s must be a solid color without blur" % (opener, tok)


def test_the_page_is_inline_and_reaches_nowhere():
    css = _css()
    for ref in re.findall(r"url\(([^)]*)\)", css):
        ref = ref.strip("'\" ")
        assert ref.startswith(("/fonts/", "data:")), "stylesheet loads %r" % ref
    html = render_page({"client": {"id": "9999", "name": "Test Bank"}, "programs": [], "month": "October 2026"}, "tok")
    assert "html::before" in html and "--stage" in html
    assert "http://" not in html.replace("http://www.w3.org", "") and "https://" not in html


# ---- legibility: every layer composited over the page's darkest and brightest points
def _rgba(v):
    v = v.strip()
    if v == "transparent":
        return (0, 0, 0), 0.0
    if v.startswith("#"):
        h = v[1:]
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)), 1.0
    m = re.match(r"rgba?\(([^)]*)\)", v)
    p = [x.strip() for x in m.group(1).split(",")]
    return tuple(float(x) for x in p[:3]), float(p[3]) if len(p) > 3 else 1.0


def _over(top, bottom):
    (c, a), b = top, bottom
    return tuple(a * x + (1 - a) * y for x, y in zip(c, b))


def _lum(c):
    def f(v):
        v /= 255
        return v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4
    return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2])


def _ratio(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + .05) / (lb + .05)


# what sits behind everything. Light: the flat ground, and a navy chart or tile the bar can scroll over.
# Dark: the gradient's darkest corner, its brightest glow and its blue lobe.
BACKDROPS = {"light": [(245, 247, 250), (255, 255, 255)], "dark": [(3, 10, 20), (51, 52, 68), (12, 49, 90)]}


def test_text_keeps_aa_contrast_on_the_stage_and_on_cards_in_both_themes():
    for name, toks in zip(("light", "dark"), _themes()):
        for back in BACKDROPS[name]:
            stage = _over(_rgba(toks["--stage"]), back)
            cards = [_over(_rgba(toks["--card-a"]), stage), _over(_rgba(toks["--card-b"]), stage)]
            for surface, label in [(stage, "stage")] + [(c, "card") for c in cards]:
                for role in ("--ink", "--text2", "--navy"):
                    r = _ratio(_rgba(toks[role])[0], surface)
                    assert r >= 4.5, "%s: %s on the %s over %s is %.2f:1" % (name, role, label, back, r)


def _all_blocks(css, opener):
    out, i = [], css.find(opener)
    while i >= 0:
        out.append(_block(css[i:], opener))
        i = css.find(opener, i + len(opener))
    return out


def _product_inks():
    """--p-<product> as the eyebrow uses it: the :root values for light, the dark override for dark."""
    css = _css()
    light = next(b for b in _all_blocks(css, ":root{") if "--pf-rems" in b)
    dark = next(b for b in _all_blocks(css, DARK) if "--p-rems" in b)
    return {"light": _tokens(light), "dark": _tokens(dark)}


def test_the_product_eyebrows_the_orange_ink_and_the_notes_keep_aa_contrast():
    inks = _product_inks()
    keys = {k for k in inks["light"] if k.startswith("--p-")}
    assert keys and keys == {k for k in inks["dark"] if k.startswith("--p-")}
    for name, toks in zip(("light", "dark"), _themes()):
        for back in BACKDROPS[name]:
            stage = _over(_rgba(toks["--stage"]), back)
            cards = [_over(_rgba(toks["--card-a"]), stage), _over(_rgba(toks["--card-b"]), stage)]
            for key in sorted(keys) + ["--orange-ink"]:
                val = inks[name][key] if key in inks[name] else toks[key]
                for surface in [stage] + cards:
                    r = _ratio(_rgba(val)[0], surface)
                    assert r >= 4.5, "%s: %s over %s is %.2f:1" % (name, key, back, r)
        assert _ratio(_rgba(toks["--warn"])[0], _rgba(toks["--fill"])[0]) >= 4.5, name + ": --warn on --fill"


def test_the_bar_rail_and_selected_item_keep_aa_contrast_in_both_themes():
    """The bar, rail and footer take --ch-ink / --ch-text2 over --bar-a / --bar-b (and --bar-solid on a phone); the selected
    item is --sel-ink on --sel."""
    for name, toks in zip(("light", "dark"), _themes()):
        behind = BACKDROPS[name] + [_over(_rgba(toks["--stage"]), BACKDROPS[name][-1])]
        if name == "light":
            behind.append((0, 39, 76))                               # the bar over a navy tile as the page scrolls
        for back in behind:
            for key in ("--bar-a", "--bar-b", "--bar-solid"):
                bar = _over(_rgba(toks[key]), back)
                for role in ("--ch-ink", "--ch-text2"):
                    r = _ratio(_rgba(toks[role])[0], bar)
                    assert r >= 4.5, "%s: %s on %s over %s is %.2f:1" % (name, role, key, back, r)
        sel = toks["--sel"]
        stops = re.findall(r"#[0-9A-Fa-f]{6}", sel)
        for stop in stops:
            assert _ratio(_rgba(toks["--sel-ink"])[0], _rgba(stop)[0]) >= 4.5, "%s: --sel-ink on %s" % (name, stop)
        assert _ratio(_rgba(toks["--sel-n-ink"])[0], _rgba(toks["--sel-n"])[0]) >= 4.5, name + ": the selected item's number"


def test_the_rail_scrolls_under_its_border_not_over_it():
    """Aaron, 2026-11-06: "the item labels should slide under the side bar border, not over it". The rail scrolls its own list. Its
    lit top edge was an inset box-shadow (painted beneath the content) and 18px of padding above the first item was part of the
    scrolling area, so a scrolled label crossed the lit edge. The edge is the border now (content is clipped inside a border), there
    is no padding to scroll into, and the old padding is two spacers that scroll away with the list. The phone's bottom bar has none."""
    css = _css()
    rail = re.search(r"\.rail\{top:90px;[^}]*\}", css).group(0)
    assert "padding:0 10px" in rail
    after = css[css.index(rail):]
    assert ".rail{box-shadow:var(--ch-shadow);border-top-color:var(--ch-top)}" in after
    assert '.rail::before,.rail::after{content:"";display:block;height:18px}' in after
    narrow = after[after.index("@media (max-width:860px)"):]
    assert ".rail::before,.rail::after{display:none}" in narrow
