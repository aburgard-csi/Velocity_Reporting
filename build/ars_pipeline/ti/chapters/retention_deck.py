"""
The Attrition & Retention deck's four chapters (James Gilmore, 2026-12-02: "this should be a cohesive deck").

It is drawn from the same data pack as the Transaction Intelligence decks, in the same build. The cut's Attrition slides
and the Competition layers' closing slide MOVED here, so no slide is in two decks; the new slides
(`ti/deck/retention_slides.py`) read the joined account figures (`anr_*`). Everything is about the whole book, so there is
one deck, not one per lens. Its figures are computed in the cut's own chapters (`attrition.CHAPTER`, `chapters_txn`), so a
chapter here has no `compute`.
"""
from pathlib import Path

from ti import chapters_txn, cut
from ti.chapters import attrition
from ti.deck import attrition_inline as I
from ti.deck import attrition_slides as A
from ti.deck import combine
from ti.deck import retention_slides as R
from ti.deck import txn_layers as L

SOURCE = "the ODD extract, the monthly debit-card transaction files and the deposits file, joined per account"


def _layers(h, m):
    return L.layers_attrition(h, m, m.get("fin_base_label") or "accounts")


_layers.__name__ = "layers_attrition"
TITLES = {**attrition.TITLES, **R.TITLES, "layers_attrition": L.TITLES["layers_attrition"]}


def _losing(_m):
    return [R.closures_by_month, I.attrition_branch_and_group, A.cohort_survival, I.survival_by_tenure, A.product_and_hazard]


def _before(_m):
    return [R.before_closing, R.who_stays, R.before_closing_by_type, R.before_closing_by_ars, _layers] + attrition.txn_builders()


def _fading(_m):
    return [R.health_by_group, R.before_fading, A.where_the_risk_sits, R.branches_closing_and_fading]


def _warning(_m):
    return [A.months_of_warning, A.concurrent_stressors]


def builders_of(chapter_code):
    """A chapter's builders in order, its pairs drawn as one (attrition.COMBINED), and the titles they decline under."""
    return combine.apply(SLIDES[chapter_code](None), TITLES, attrition.COMBINED)


def _build(code):
    def build(ctx):
        from ti.deck.helpers import Deck
        deck = Deck(ctx, SOURCE, Path(ctx.art_dir or ".") / "charts" / code.lower())
        builders, titles = builders_of(code)
        return deck.run(builders, titles, ctx.pack.get("metrics") or {})
    return build


def _cohort(pack):
    return (pack.get("metrics") or {}).get("anr_cohort") or {}


def _stats_losing(pack, _lens):
    c = _cohort(pack)
    return [(f"{c['closed']:,}", "accounts closed in six months"), (f"{c['closed_pct']:.1f}%", "of the accounts open before")] if c.get("closed_pct") is not None else []


def _stats_before(pack, _lens):
    m = pack.get("metrics") or {}
    rows = R.ranked(m.get("anr_closure"), high=R.RAISED)
    if not rows:
        return []
    top = R.headline_row(m, rows)
    return [(f"{top[7]:.1f}x", f"as likely to close: {R.name(top[1])[:1].lower() + R.name(top[1])[1:]}")]


def _stats_fading(pack, _lens):
    c = _cohort(pack)
    return [(f"{c['at_risk']:,}", "open accounts are fading"), (f"{c['at_risk_pct']:.0f}%", "of open accounts with a card")] if c.get("at_risk_pct") is not None else []


def _stats_warning(pack, _lens):
    m, out = pack.get("metrics") or {}, []
    if m.get("life_divergence_month") is not None:
        n = m["life_divergence_month"]
        out.append((f"{n} month{'' if n == 1 else 's'}", "of fading card spend before a closing"))
    return out + [s for s in attrition.stats(pack, _lens) if "stresses" in s[1]]


SLIDES = {"ANR_LOSS": _losing, "ANR_BEFORE": _before, "ANR_FADE": _fading, "ANR_WARN": _warning}
CHAPTERS = tuple(cut.Chapter(code, title, benefits, agenda, stats, _build(code), None) for code, title, benefits, agenda, stats in (
    ("ANR_LOSS", "What We Are Losing", "Closures · Branches · Tenure", "How many accounts close, where, and how long they stay", _stats_losing),
    ("ANR_BEFORE", "What Comes Before Closing", "Behaviors · Groups · Competitors", "What accounts did in the months before they closed", _stats_before),
    ("ANR_FADE", "Who Is Fading", "Health · Behaviors · Branches", "The accounts still open that are using us less", _stats_fading),
    ("ANR_WARN", "How Much Warning We Get", "Months · Stresses · Reach", "How early a closing shows, and who to reach first", _stats_warning)))
