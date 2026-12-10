"""
retention_slides.py — the Attrition & Retention deck's own slides, drawn from the `anr_*` figures alone
(`ti/transaction_intelligence/attrition_behaviors.py`). New to RPE; not a v5 port. The deck's other slides are the cut's
existing ones, moved (`ti/chapters/retention_deck.py`).

House signature: `builder(h, t)` returns None when it drew, or the reason it did not. Nothing is recomputed here. A rate
always has its count beside it, and the wording is association: an account with a behavior closed more often, not because
of it.
"""
from __future__ import annotations

import datetime as dt
import re

from periods import axis_months

from . import charts_retention as CR
from .charts import GOLD, GREEN, GREY, NAVY, ORANGE, STEEL
from .txn_common import RAIL_EDGE

NOTE_PT, NOTE_Y = 10.5, 6.44
TOP_N = 10
RAISED, LOWERED = 1.15, 0.87             # a ratio nearer 1 than these is no finding
FADE_RAISED = 1.10                       # fading is common, so its ratios run nearer 1 than closing's do
MIN_ROWS = 3
HEALTH = [("Active", NAVY), ("Declining", GOLD), ("Cooling", ORANGE), ("Dormant", STEEL), ("Never activated", GREY)]
# Behaviors that describe our own matching, not an account: in the pack and the list, never on a slide.
INTERNAL = ("Pays a competitor: Card-issuing banks (review)", "Pays a competitor: Unresolved (ambiguous)", "Spends at: Unmapped")
NAMES = {"Spends at: Risk signals": "Spends at: Risk-related merchants",
         "Deposits slowing (last 3 months under 80% of the prior 3)": "Deposits slowing",
         "Had an overdraft limit 3 months earlier": "Had an overdraft limit"}

TITLES = {
    "closures_by_month": "Closures by month",
    "before_closing": "What comes before closing",
    "who_stays": "What the accounts that stay have in common",
    "before_closing_by_type": "Before closing, by account type",
    "before_closing_by_ars": "Before closing, by ARS group",
    "health_by_group": "Account health by group",
    "before_fading": "What comes before fading",
    "branches_closing_and_fading": "Branches: closing against fading",
}
MISSING = "the transaction files and ODD do not give behaviors before closing for this client"


# One group's accounts, as the subject of a sentence.
GROUP_WORDS = {"responders": "responders", "mailed_nonresp": "mailed accounts that did not respond", "not_mailed": "accounts never mailed",
               "ics": "ICS accounts", "not_ics": "accounts outside ICS", "personal": "personal accounts", "business": "business accounts"}


def _cap(text):
    return text[:1].upper() + text[1:]


def _day(iso):
    d = dt.date.fromisoformat(iso)
    return f"{d:%B} {d.day}, {d.year}"


def name(label):
    return NAMES.get(label) or re.sub(r" \((adjacency|internal|ecosystem)\)$", "", label)


def who(label):
    """The accounts with a behavior, as words that follow "Accounts"."""
    n = name(label)
    fixed = {"No card activity": "with no card activity", "No deposits": "with no deposits", "Deposits slowing": "with slowing deposits",
             "Card used in 3 or fewer months": "that used the card in 3 or fewer months",
             "Pays any bank or credit union": "paying another bank or credit union", "Pays 2+ competitors": "paying 2+ competitors",
             "A competitor takes 20%+ of card dollars": "sending a competitor 20%+ of card dollars",
             "Pays any outside provider": "paying an outside financial provider", "Reg E opted in": "opted in to Reg E",
             "Had an overdraft limit": "with an overdraft limit", "PIN is 50%+ of card dollars": "putting 50%+ of card dollars on PIN",
             "Recurring charge on the card": "with a recurring charge on the card"}
    if n in fixed:
        return fixed[n]
    for start, say in (("Card transactions a month: ", "making {} card transactions a month"), ("Open ", "open {}"),
                       ("Pays a competitor: ", "paying a competitor ({})"), ("Spends at: ", "spending on {}"),
                       ("Nearest competitor paid: ", "paying a competitor ({} away)")):
        if n.startswith(start):
            rest = n[len(start):]
            if rest == "no branch near":
                return "paying a competitor with no branch near"
            return say.format(rest if start in ("Card transactions a month: ", "Open ", "Nearest competitor paid: ") else rest.lower())
    return f"paying for {n}"


SHORT = {"that used the card in 3 or fewer months": "card used 3 months or fewer", "sending a competitor 20%+ of card dollars": "20%+ of card $ to competitors",
         "putting 50%+ of card dollars on PIN": "50%+ of card dollars on PIN", "with a recurring charge on the card": "with a recurring charge"}


def brief(label):
    """`who`, short enough for a tile's note."""
    w = who(label)
    if w.startswith("making ") and w.endswith(" card transactions a month"):
        return w[len("making "):-len(" card transactions a month")] + " card uses a month"
    return SHORT.get(w, w)


def ranked(rows, group="all", low=None, high=None):
    """The behaviors with a ratio, for one group: highest first, or lowest first when `low` is given."""
    keep = [r for r in rows or [] if r[2] == group and r[7] is not None and r[1] not in INTERNAL
            and (high is None or r[7] >= high) and (low is None or r[7] <= low)]
    return sorted(keep, key=lambda r: (r[7] if low is not None else -r[7], -r[4], r[1]))


def material(rows):
    """The behavior that accounts for the most closings above what the other accounts' rate would give."""
    return max(rows, key=lambda r: r[4] - r[3] * r[6] / 100)


def headline_row(t, rows):
    """The behavior the slide leads with: `material`, among those that still go with closing once an unusual month is left
    out, where there is one. A finding that a single month makes is in the chart, never the headline."""
    if t.get("anr_outlier"):
        without = {r[1]: r[7] for r in t.get("anr_closure_without_outlier") or [] if r[2] == "all"}
        rows = [r for r in rows if (without.get(r[1]) or 0) >= RAISED] or rows
    return material(rows)


def _note(h, s, text, width=RAIL_EDGE):
    """The footnote, kept left of the tiles (four tiles reach down to it); a slide without tiles passes its own width."""
    h["text"](s, h["MARGIN_L"] + 0.02, NOTE_Y, width - h["MARGIN_L"], 0.3, text, size=NOTE_PT, color=h["GREY"])


def _gate(t):
    return None if t.get("anr_cohort") and t.get("anr_closure") else MISSING


def _span(t):
    sc = t["anr_scope"]
    return _day(sc["split"]), _day(sc["end"])


def _months(tags):
    return ", ".join(axis_months(tags))


# ------------------------------------------------------------------------------------------ what we are losing
def closures_by_month(h, t):
    if _gate(t):
        return _gate(t)
    c, split, end = t["anr_cohort"], t["anr_scope"]["split"][:7], t["anr_scope"]["end"][:7]
    full = [r for r in t.get("anr_by_month") or [] if split < r[0] <= end]
    if len(full) < MIN_ROWS:
        return "fewer than three months hold closures"
    first, last = _span(t)
    out = t.get("anr_outlier")
    typical = sorted(r[1] for r in full)[len(full) // 2]
    if out:
        head = f"{_months(out['months'])} closed {out['closed']:,} accounts, far above a usual month of about {typical:,}"
        sub = (f"{c['closed_pct']:.1f}% of the book closed; {out['closed_pct_without']:.1f}% without "
               f"{_months(out['months'])}. A month like that can be a clean-up rather than accounts leaving: worth confirming")
    else:
        head = f"{c['closed']:,} of {c['accounts']:,} accounts closed in the last {t['anr_scope']['split_months']} months, {c['closed_pct']:.1f}% of the book"
        sub = f"Accounts not yet closed on {first} that closed by {last}, by the month they closed"
    s, top = h["slide"]((head, sub), TITLES["closures_by_month"])
    labels = axis_months([r[0] for r in full])
    rows = [[lab, round(r[1] * r[2] / 100), r[1] - round(r[1] * r[2] / 100)] for lab, r in zip(labels, full)]
    # "open" read as the status Open (Daniel Wood on 1100, 2026.11: "closer to ~150k"): the count is every
    # account with no close date by then, Inactive, Dormant and $0 accounts included, and says so.
    items = [("Accounts compared", f"{c['accounts']:,}", f"not closed on {first}"), ("Closed since", f"{c['closed']:,}", f"{c['closed_pct']:.1f}% of them")]
    if out:
        items.append((f"Without {_months(out['months'])}", f"{out['closed_pct_without']:.1f}%", f"{c['closed'] - out['closed']:,} closed"))
    quiet = sum(r[2] for r in rows)
    items.append(("Already quiet", f"{100 * quiet / max(sum(r[1] + r[2] for r in rows), 1):.0f}%", "closed with no card use before"))
    right = h["rail"](s, items, top=top)
    path = h["chart"]("anr_months", CR.month_stack, rows, "Used the card before", "No card use before",
                      mark=tuple(_months([m]) for m in (out or {}).get("months", ())))
    if path:
        h["chart_left"](s, path, top, right, max_h=NOTE_Y - 0.08 - top)
    edge = c["closed"] - sum(r[1] for r in full)
    from ti import book
    rule = book.rule_words(t.get("book"))
    counted = (f"Open accounts counted: {rule}; closed ones on product." if rule
               else "Every account not closed counts, whatever its status or balance.")
    _note(h, s, f"{counted} Card use is read in the {t['anr_scope']['split_months']} months before {first}."
                + (f" {edge:,} more closed on the first day or just after {last}; they are in the total, not the chart." if edge else ""))
    return None


# ------------------------------------------------------------------------------------------ what comes before closing
def _bars(h, s, top, right, chart, rows, color, note=None):
    data = [[f"{name(r[1])}  ({r[4]:,} of {r[3]:,})", r[7], note(r) if note else f"{r[7]:.1f}x"] for r in rows]
    path = h["chart"](chart, CR.ratio_bars, data, color=color)
    if path:
        h["chart_left"](s, path, top, right, max_h=NOTE_Y - 0.08 - top)


def before_closing(h, t):
    if _gate(t):
        return _gate(t)
    rows = ranked(t["anr_closure"], high=RAISED)
    if len(rows) < MIN_ROWS:
        return "fewer than three behaviors have enough closures to rank"
    c, out = t["anr_cohort"], t.get("anr_outlier")
    first, _last = _span(t)
    big, top_row = headline_row(t, rows), max(rows, key=lambda r: r[5])
    s, top = h["slide"]((f"Accounts {who(big[1])} closed at {big[5]:.1f}%, against {big[6]:.1f}% for the rest",
                         f"How many times more often accounts with each behavior closed. Behaviors are read before {first} and closings after it; "
                         f"in brackets, the accounts with it that closed"), TITLES["before_closing"])
    items = [("Closed", f"{c['closed']:,}", f"of {c['accounts']:,} accounts"),
             (f"Closed: {brief(big[1])}", f"{big[4]:,}", f"of {big[3]:,} accounts"), ("Highest rate", f"{top_row[5]:.1f}%", brief(top_row[1]))]
    right = h["rail"](s, items, top=top)
    without = {r[1]: r[7] for r in t.get("anr_closure_without_outlier") or [] if r[2] == "all"}
    note = None
    if out:
        note = lambda r: f"{r[7]:.1f}x" + (f" ({without[r[1]]:.1f}x)" if without.get(r[1]) is not None else "")
    _bars(h, s, top, right, "anr_before", rows[:TOP_N], ORANGE, note)
    _note(h, s, "An association, not a cause. One account can have several. The dashed line is no difference."
                + (f" In brackets after the bar: without {_months(out['months'])}." if out else ""))
    return None


def who_stays(h, t):
    if _gate(t):
        return _gate(t)
    rows = ranked(t["anr_closure"], low=LOWERED)
    if len(rows) < MIN_ROWS:
        return "fewer than three behaviors go with closing less often"
    common = [r for r in rows if r[3] >= 0.1 * t["anr_cohort"]["accounts"]]       # a tenth of the book, not a handful that happened to stay
    best = (common or rows)[0]
    first, _last = _span(t)
    s, top = h["slide"]((f"Accounts {who(best[1])} closed at {best[5]:.1f}%, against {best[6]:.1f}% for the rest",
                         f"The behaviors that go with staying: the rate at which accounts with each closed after {first}, over the rate without it"),
                        TITLES["who_stays"])
    use = next((r for r in rows if r[0] == "Card use"), None)
    low = min(rows, key=lambda r: r[5])
    items = [("Lowest rate", f"{low[5]:.1f}%", brief(low[1]))]
    if use is not None and use is not low:
        items.append(("Regular card use", f"{use[5]:.1f}%", brief(use[1])))
    items.append(("The whole book", f"{t['anr_cohort']['closed_pct']:.1f}%", "closed"))
    right = h["rail"](s, items, top=top)
    _bars(h, s, top, right, "anr_stays", rows[:TOP_N], GREEN)
    _note(h, s, "Lower is better: 0.5x is half as often. In brackets, the accounts with it that closed. An association, not a cause.")
    return None


def _by_group(h, t, keys, topic, words, apart):
    """`apart` are the sets of groups that do not overlap: the headline compares two groups of one set, the widest apart."""
    if _gate(t):
        return _gate(t)
    have = {r[0]: r for r in t.get("anr_groups") or []}
    keys = [k for k in keys if k in have and have[k][3] >= MIN_ROWS]
    every = have.get("all")
    if every:
        keys = [k for k in keys if have[k][2] != every[2]]      # a group that is the whole book repeats "All accounts"
    if not every or len(keys) < 2:
        return f"the client's files give no {words} to compare"
    cells = {(r[1], r[2]): r for r in t["anr_closure"]}
    rows = [r for r in ranked(t["anr_closure"], high=RAISED) if sum(cells[(r[1], k)][7] is not None for k in keys) >= 1][:TOP_N]
    if len(rows) < MIN_ROWS:
        return "fewer than three behaviors have enough closures to compare"
    pairs = [(a, b) for group in apart for a in group for b in group
             if a in keys and b in keys and None not in (have[a][4], have[b][4]) and have[a][4] >= have[b][4] and a != b]
    if not pairs:
        return f"the client's files give no {words} to compare"
    worst, best = max(pairs, key=lambda p: have[p[0]][4] - have[p[1]][4])
    first, _last = _span(t)
    s, top = h["slide"]((f"{_cap(GROUP_WORDS[worst])} closed at {have[worst][4]:.1f}%, {GROUP_WORDS[best]} at {have[best][4]:.1f}%",
                         f"Share of accounts with each behavior that closed after {first}, and how many times the rate without it"), topic)

    def cell(r):
        if r is None or r[5] is None:
            return "under 50"
        return f"{r[5]:.1f}%" + (f"  ({r[7]:.1f}x)" if r[7] is not None else "")
    table = [["Behavior before closing", "All accounts"] + [have[k][1] for k in keys],
             ["Every account in the group", f"{every[4]:.1f}%"] + [f"{have[k][4]:.1f}%" if have[k][4] is not None else "under 50" for k in keys]]
    table += [[name(r[1]), cell(r)] + [cell(cells.get((r[1], k))) for k in keys] for r in rows]
    hot = {(i + 2, j + 1) for i, r in enumerate(rows) for j, k in enumerate(["all"] + keys)
           if cells.get((r[1], k)) is not None and (cells[(r[1], k)][7] or 0) >= 2}
    from pptx.dml.color import RGBColor
    tint = RGBColor(0xFD, 0xE3, 0xCF)
    w0 = 4.1
    rest = (h["CONTENT_W"] - w0) / (len(keys) + 1)
    h["table"](s, table, h["MARGIN_L"], top, h["CONTENT_W"], col_widths=[w0] + [rest] * (len(keys) + 1), size=13,
               cell_fill=lambda r, c: tint if (r, c) in hot else None)
    _note(h, s, "Shaded: at least twice as often. No ratio where fewer than 10 accounts closed on either side; \"under 50\" = too few accounts for a rate.",
          h["RIGHT_EDGE"])
    return None


def before_closing_by_type(h, t):
    return _by_group(h, t, ["personal", "business", "ics", "not_ics"], TITLES["before_closing_by_type"], "account types",
                     (("personal", "business"), ("ics", "not_ics")))


def before_closing_by_ars(h, t):
    return _by_group(h, t, ["responders", "mailed_nonresp", "not_mailed"], TITLES["before_closing_by_ars"], "ARS groups",
                     (("responders", "mailed_nonresp", "not_mailed"),))


# ------------------------------------------------------------------------------------------ who is fading
def health_by_group(h, t):
    if _gate(t):
        return _gate(t)
    rows = [r for r in t.get("anr_groups") or [] if r[5] >= 50]
    if not rows:
        return "no open account has a card"
    every = rows[0]
    if every[2] and len(rows) > 1 and rows[1][0] == "personal" and rows[1][2] == every[2]:
        rows = [every] + rows[2:]                        # a book with no business accounts: personal is the whole book
    named = [r for r in rows if r[0] != "all"]
    high = max(named, key=lambda r: r[7]) if named else every
    s, top = h["slide"]((f"{every[7]:.0f}% of open accounts with a card are fading" +
                         (f", {high[7]:.0f}% of {GROUP_WORDS.get(high[0], high[1])}" if high is not every else ""),
                         f"Card spend in the last three months against the three before, on {_day(t['anr_scope']['end'])}. Fading: declining, cooling, dormant or never activated"),
                        TITLES["health_by_group"])
    right = h["rail"](s, [("Open with a card", f"{every[5]:,}", "accounts"), ("Fading", f"{every[6]:,}", f"{every[7]:.0f}% of them"),
                          ("Never activated", f"{every[12]:,}", "had a card, never used it")], top=top)
    path = h["chart"]("anr_health", CR.share_stack, [[f"{r[1]} ({r[5]:,})", [100 * r[8 + i] / r[5] for i in range(len(HEALTH))]] for r in rows], HEALTH)
    if path:
        h["chart_left"](s, path, top, right, max_h=NOTE_Y - 0.08 - top)
    _note(h, s, "Groups overlap: an account can be a responder and an ICS account. ARS groups are personal accounts as of "
                f"{_span(t)[0]}; in brackets, open accounts with a card.")
    return None


def before_fading(h, t):
    if _gate(t):
        return _gate(t)
    # an account with no card activity is already faded by the health rule, so it is no finding here
    rows = [r for r in ranked(t.get("anr_fading"), high=FADE_RAISED) if r[1] != "No card activity"]
    if len(rows) < MIN_ROWS:
        return "fewer than three behaviors go with fading more often"
    big = material(rows)
    first, last = _span(t)
    s, top = h["slide"]((f"{big[5]:.0f}% of accounts {who(big[1])} are fading; {big[6]:.0f}% of the rest",
                         f"How many times more often open accounts with each behavior are fading on {last}. Behaviors are read before {first}; in brackets, the accounts with it that are fading"),
                        TITLES["before_fading"])
    c = t["anr_cohort"]
    right = h["rail"](s, [("Open with a card", f"{c['open_with_card']:,}", "accounts"), ("Fading", f"{c['at_risk']:,}", f"{c['at_risk_pct']:.0f}% of them"),
                          (f"Fading: {brief(big[1])}", f"{big[4]:,}", f"of {big[3]:,} accounts")], top=top)
    _bars(h, s, top, right, "anr_fading", rows[:TOP_N], GOLD, lambda r: f"{r[7]:.2f}x")
    _note(h, s, "An association, not a cause. Accounts with no card use at all are left out: the health rule already counts them as fading.")
    return None


def branches_closing_and_fading(h, t):
    if _gate(t):
        return _gate(t)
    rows = [r for r in t.get("anr_branches") or [] if r[1] >= 150 and r[3] is not None and r[5] is not None]
    if len(rows) < MIN_ROWS:
        return "fewer than three branches have 150 accounts"
    shown = sorted(rows, key=lambda r: -r[1])[:12]
    label = lambda b: f"Branch {b}" if str(b).isdigit() else str(b)
    worst = max(shown, key=lambda r: r[3])
    fade = max(shown, key=lambda r: r[5])
    same = worst[0] == fade[0]
    s, top = h["slide"]((f"{label(worst[0])} closes the most, {worst[3]:.1f}%" + (f", and fades the most, {fade[5]:.0f}%" if same else f"; {label(fade[0])} is fading the most, {fade[5]:.0f}%"),
                         "Across: share of open accounts with a card that are fading. Up: share of accounts that closed in six months. Dashed lines are the middle branch"),
                        TITLES["branches_closing_and_fading"])
    path = h["chart"]("anr_branches", h["charts"].branch_quadrant, [[label(r[0]), r[1], r[5], r[3]] for r in shown],
                      quads=("closing", "closing and fading", "steady", "fading next"), bubble_label="bubble = accounts",
                      xlabel="% fading", ylabel="% closed")
    if path:
        h["picture"](s, path, top=top, max_h=(NOTE_Y - 0.08 - top) if len(rows) > len(shown) else 4.75)
    if len(rows) > len(shown):
        _note(h, s, f"The {len(shown)} largest of {len(rows)} branches with 150 or more accounts.", h["RIGHT_EDGE"])
    return None
