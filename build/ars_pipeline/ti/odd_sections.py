"""
odd_sections.py — the ODD sections of v5's monthly analysis that the cut carries, as functions of
the shared context (`ti/context.py`).

v5 (`ars/monthly_analysis/metrics.py`) runs every section as `compute(subsets, config, warn)` and
merges the result into `metrics.json`. Each function here makes that same call on the context, so
the build (the chapters' `compute`) and the parity check against v5's `metrics.json` run a section
exactly the same way. Each chapter's pull request adds its sections here and to `PARITY`.
"""


def _deposits(ctx):
    """Make sure v5's deposit inputs are on the config before a section that reads them.

    A build has attached them already (ti/deposits_input.attach). The parity check has not: it
    attaches the rows v5's own run read, from v5's parquet cache, and ONLY when the file that run
    read was the client's own (v5 at a491b5c gave 1776 1100's file; those figures are no reference,
    and the check then runs without deposits and says so)."""
    if ctx.source_dir is None or "_deposit_raw" in ctx.config or ctx.shared.get("dep_tried"):
        return
    ctx.shared["dep_tried"] = True
    import glob
    import json
    import re
    from pathlib import Path
    import pandas as pd
    from ti.core import deposits as D
    run = Path(ctx.source_dir)
    cid = run.name
    manifests = glob.glob(str(run / "*_monthly_analysis.json"))
    src = (json.loads(Path(manifests[0]).read_text(encoding="utf-8")).get("outputs") or {}).get("deposits")         if manifests else None
    if not src:
        return
    own = re.compile(rf"(?<!\d){re.escape(cid)}(?!\d)")
    if not any(own.search(part) for part in Path(src).parts[-2:]):
        ctx.warn(f"parity: v5's run for {cid} read another client's deposits file ({Path(src).name}); "
                 f"its deposit figures are no reference, so this check runs without deposits")
        return
    hits = sorted(glob.glob(str(run.parents[1] / "_cache" / (glob.escape(Path(src).stem) + ".*.parquet"))))
    if not hits:
        ctx.warn(f"parity: no parquet of {Path(src).name} in v5's cache; deposits not attached")
        return
    raw = pd.read_parquet(hits[-1])
    ctx.config = dict(ctx.config, _deposit_raw=raw, _deposit_cadence=D.cadence(raw),
                      _deposit_monthly=D.monthly(raw))


def _section(module):
    import importlib
    m = importlib.import_module(f"ti.monthly_analysis.{module}")
    return lambda ctx: m.compute(ctx.subsets, ctx.config, ctx.warn)


def retention(ctx):
    return _section("retention")(ctx)


def lifecycle(ctx):
    """v5 registers lifecycle_report.compute under the section name "lifecycle"."""
    return _section("lifecycle_report")(ctx)


def attrition(ctx):
    return _section("attrition")(ctx)


def balance(ctx):
    _deposits(ctx)
    return _section("balance")(ctx)


def stressors(ctx):
    """v5's run pops the per-account stressor frame before writing metrics.json; it is kept on
    ctx.shared for the call-ready list, as v5 keeps it for lists/stressors.csv."""
    _deposits(ctx)
    out = _section("stressors")(ctx)
    ctx.shared["stress_frame"] = out.pop("_stress_frame", None)
    return out


def deposit_behaviour(ctx):
    _deposits(ctx)
    return _section("deposit_behaviour")(ctx)


def deposit_daily(ctx):
    """R7's daily deposits and deposit-to-outflow timing (ti/monthly_analysis/deposit_daily.py). No v5
    counterpart, so not in PARITY. The categories are the ones the Transaction Intelligence chapter
    used, which computes first: financial services' row classification (ctx.shared["fin_rows"]) and
    the merchant categories (merchants._categorize on the card rows, with the spec it left)."""
    _deposits(ctx)
    from ti.monthly_analysis import deposit_daily as DD
    txn = ctx.txn
    card = fin = None
    if txn is not None and len(txn):
        from ti import dictionaries
        from ti.transaction_intelligence import merchants as M
        rows = ctx.shared.get("fin_rows")
        if rows is None:
            from ti.transaction_intelligence import financial_services as F
            rows = F.classify_rows(txn, F.load_patterns(dictionaries.folder(), ctx.config))
        fin = rows["category"]
        from ti.compat import code_values                # not astype(str) on a categorical (issue #161)
        is_card = code_values(txn["transaction_type"], lambda v: v.str.upper()).isin(["PIN", "SIG"])
        if is_card.any():
            spec = ctx.shared.get("mch_spec") or M.load_categories(dictionaries.folder())
            card, _method, _cov = M._categorize(txn[is_card], spec, lambda _m: None)
    return DD.compute(ctx.config, ctx.warn, txn=txn, card_category=card, fin_category=fin)


def profile(ctx):
    """v5's profile section; the attrition chapter reads its survival-by-tenure figures."""
    return _section("profile")(ctx)


def ics(ctx):
    """v5's ICS section: the ICS accounts found in the ODD against the rest of the book."""
    return _section("ics")(ctx)


def dctr(ctx):
    """v5's debit take-rate section. Ported for the figures value and leaks read; its own slides
    (v5's debit chapter) are not part of the cut."""
    return _section("dctr")(ctx)


def rege(ctx):
    """v5's Reg E section. Ported for the figures value and leaks read; its own slides (v5's Reg E
    chapter) are not part of the cut."""
    return _section("rege")(ctx)


def interchange_odd(ctx):
    """v5's ODD interchange section (PIN / signature split, priced at ICRate with SigPinPremium).
    Named apart from the transaction file's `interchange` (ti/txn_sections.py). v5 draws no slide
    from it; the value math and the cut's reconciliation read it."""
    return _section("interchange")(ctx)


def value(ctx):
    """v5's value section: what a debit card and a Reg E opt-in are each worth per account a year,
    by tenure, response group and branch, priced at ICRate and NSF_OD_Fee (filled from the workbook
    when the config is blank). Its post-pass `apply_to_leaks` runs with leaks."""
    return _section("value")(ctx)


def mailer(ctx):
    """v5's mailer section: per-offer mailed / responded / rate, reach and depth, the responder
    profile, organic vs program activation, and before / after spend with the net lift."""
    return _section("mailer")(ctx)


def mailer_summary(ctx):
    """v5's mailer summary: one record per completed wave, overall and by challenge tier, with the
    five "Inside the Numbers" stats."""
    return _section("mailer_summary")(ctx)


def mailer_detail(ctx):
    """v5's mailer detail: per-month swipes and spend from 12 months before to 36 after each completed
    wave, by the ODD's own segmentation band and by challenge segment, responders against that
    segment's own non-responders."""
    return _section("mailer_detail")(ctx)


def cohort(ctx):
    """v5's cohort section: every account-wave pair aligned on the mail month, responders against
    mailed non-responders and the never mailed, lift by difference in differences, tier and segment
    economics, the over-the-ask distribution, the counterfactual, and (through `ladder`) first-time
    against repeat response, NU conversion and the penalty box."""
    return _section("cohort")(ctx)


def migration(ctx):
    """v5's swipe-tier migration: each eligible cardholder's tier 12 months ago and now (trailing
    3-month average), up / same / down, the then-to-now matrix, monthly movement, non-users who started
    swiping, and the same by response group."""
    return _section("migration")(ctx)


def leaks(ctx, figures=None):
    """v5's post-passes, in v5's order (metrics.compute after SECTIONS): `leaks.compute` finds the
    segments holding more of the eligible base than of the cards or opt-ins, from the dctr and rege
    figures, then `value.apply_to_leaks` prices them. `figures` is what those sections already
    returned; without it they are computed here."""
    from ti.monthly_analysis import leaks as _leaks, value as _value
    m = dict(figures) if figures is not None else {**dctr(ctx), **rege(ctx), **value(ctx)}
    # the account bases sit in v5's metrics before any section runs: the debit half reads
    # n_eligible from them, and without it leaks skips that half without a word
    m = {**ctx.subsets.sizes(), **m}
    out = _leaks.compute(m, ctx.config, ctx.warn)
    out.update(_value.apply_to_leaks({**m, **out}))
    return out


# name -> (v5 figures file, compute(ctx) -> dict); merged into ti.parity.REGISTRY
PARITY = {
    "dctr": ("metrics.json", dctr),
    "leaks": ("metrics.json", leaks),
    "mailer": ("metrics.json", mailer),
    "mailer_summary": ("metrics.json", mailer_summary),
    "mailer_detail": ("metrics.json", mailer_detail),
    "cohort": ("metrics.json", cohort),
    "migration": ("metrics.json", migration),
    "value": ("metrics.json", value),
    "interchange_odd": ("metrics.json", interchange_odd),
    "rege": ("metrics.json", rege),
    "retention": ("metrics.json", retention),
    "lifecycle": ("metrics.json", lifecycle),
    "attrition": ("metrics.json", attrition),
    "balance": ("metrics.json", balance),
    "stressors": ("metrics.json", stressors),
    "deposit_behaviour": ("metrics.json", deposit_behaviour),
    "profile": ("metrics.json", profile),
    "ics": ("metrics.json", ics),
}
