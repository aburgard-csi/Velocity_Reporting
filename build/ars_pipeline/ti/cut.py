"""
cut.py — what the Transaction Intelligence cut IS: its decks, its lenses, its chapters and its file names.

Decks
    One build makes one Transaction Intelligence deck per lens, and the Attrition & Retention deck
    (RETENTION), which is about the whole book and so has no lens. All are drawn from the one data
    pack. `view(key)` gives a deck's name and the Lens its chapters are drawn with; `chapters_of(key)`
    its chapters. A slide is in one deck only.

Lenses
    One deck per lens, from the same chapter code: every chapter takes the lens and splits
    its figures by the lens's groups. The ARS lens is for every ARS client; the ICS lens
    only for a client on ICS whose ICS accounts can be found in the ODD (the gate lands
    with the lens masks; a lens that cannot be built is stated, never rendered empty).

Chapters
    `CHAPTERS` is the deck order, `ti/chapters/__init__.py`'s ALL, resolved on first use:
    transaction intelligence, competition, attrition, deposits, ICS accounts. `RETENTION_CHAPTERS` is the
    Attrition & Retention deck's order (`ti/chapters/retention_deck.py`). The Attrition chapter computes
    in its place in CHAPTERS and is drawn in that deck, so its `build` is None. A chapter is:
        code     short key, also its agenda row ("TI_TXN")
        title    its divider title and agenda heading
        benefits the divider's orange line, three terms like every other divider
        agenda   the agenda row's detail line
        stats    f(pack, lens) -> up to three (value, label) pairs for the divider
        build    f(ctx) -> the chapter's content slides, in order (see build_ti_gen.Ctx)
        compute  f(context.Ctx) -> the chapter's figures, merged into the pack's "metrics"
                 (keys as v5 writes them; ti_build.py runs it once for both lenses)

File name
    <id>-<yyyy.mm>-TI-<LENS>-<Client> Transaction Intelligence.pptx
    <id>-<yyyy.mm>-TI-ANR-<Client> Attrition & Retention.pptx
    "TI" sits where the program tags sit and is deliberately NOT one of them
    (`promote_month.PROGRAM_TAGS`): `parse_deck_name` returns None for it and
    `program_tags` returns (), so a TI deck can never be read as an ARS deck, supersede
    one, or be archived in its place. tests/test_ti_shell.py pins this.
"""
import re
from collections import namedtuple

Lens = namedtuple("Lens", "key tag label groups")

# `groups` are v5's lens keys (ti/core/account_lenses.py), in display order; their labels
# come from account_lenses.LABELS. An account on both ICS lists is in both ICS channels.
LENSES = {
    "ars": Lens("ars", "ARS", "ARS lens", ("responders", "mailed_nonresp", "not_mailed")),
    "ics": Lens("ics", "ICS", "ICS lens", ("ics", "ics_dm", "ics_ref")),
}

Chapter = namedtuple("Chapter", "code title benefits agenda stats build compute")


CUT_NAME = "Transaction Intelligence"
FILE_TAG = "TI"
RETENTION = "anr"                         # the Attrition & Retention deck's key, beside the lens keys
RETENTION_NAME = "Attrition & Retention"
# what its chapters are drawn with: every account, and the ARS groups where a slide splits by group.
# Not in LENSES: it is a deck, not a third way to read the Transaction Intelligence one.
_BOOK = Lens("ars", "ANR", "all accounts", LENSES["ars"].groups)
View = namedtuple("View", "key name lens chip")


def lens(key):
    """The Lens for 'ars' / 'ics'. Anything else stops the build with a plain sentence."""
    k = str(key or "").strip().lower()
    if k not in LENSES:
        raise SystemExit(f"unknown lens {key!r}: the Transaction Intelligence cut has "
                         f"{', '.join(sorted(LENSES))}")
    return LENSES[k]


def view(key):
    """A deck's name, the Lens it is drawn with and its cover chip, for a lens key or RETENTION."""
    if str(key or "").strip().lower() == RETENTION:
        return View(RETENTION, RETENTION_NAME, _BOOK, RETENTION_NAME)
    ln = lens(key)
    return View(ln.key, CUT_NAME, ln, f"{CUT_NAME} · {ln.label}")


def chapters_of(key):
    """The chapters a deck draws, in order. The Attrition & Retention deck has none when the chapter that
    computes its figures is not in the cut."""
    from ti import cut
    if key == RETENTION:
        from ti.chapters import attrition
        return list(cut.RETENTION_CHAPTERS) if any(ch is attrition.CHAPTER for ch in cut.CHAPTERS) else []
    return [ch for ch in cut.CHAPTERS if ch.build is not None]


def deck_name(client_id, period, client_name, lens_key):
    """The cut's file name. `period` is the data month, yyyy.mm, as on every deck."""
    if not re.fullmatch(r"\d{4}\.\d{2}", str(period)):
        raise ValueError(f"period must be yyyy.mm, got {period!r}")
    client = re.sub(r'[<>:"/\\|?*]', "", str(client_name)).strip()
    v = view(lens_key)
    return f"{client_id}-{period}-{FILE_TAG}-{v.lens.tag}-{client} {v.name}.pptx"


def __getattr__(name):
    """`CHAPTERS`, resolved on first use: the chapter modules (ti/chapters/) import this module for
    `Chapter`, so importing them from here at load time would be circular."""
    if name == "CHAPTERS":
        from ti.chapters import ALL
        return ALL
    if name == "RETENTION_CHAPTERS":
        from ti.chapters.retention_deck import CHAPTERS as retention
        return retention
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
