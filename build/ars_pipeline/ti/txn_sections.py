"""
txn_sections.py — v5's transaction run (`ars/transaction_intelligence/run.py`), one section at a time.

Each function takes the shared context (`ti/context.py`) and returns the figures v5's run merged
into `txn_metrics.json` for that section, in v5's order and with v5's arguments. What a later
section reads from an earlier one (the row classification, the personal and business accounts,
the competitor rows) is left on `ctx.shared`, as v5's run passes it along in local variables.

The same functions drive a real build (the chapters' `compute`) and the parity check against v5,
so a section is checked exactly as it runs. Each chapter's pull request adds its sections here.

Lists v5 writes beside its outputs (`lists/*.csv`) go to `ctx.shared["lists_dir"]` when the build
sets one, and nowhere when it does not (the parity check).
"""
from ti import dictionaries
from ti.compat import code_values


def base_accounts(ctx):
    """The personal / business account ids and the headline base label (v5 run.py)."""
    if "personal" not in ctx.shared:
        personal = business = None
        if ctx.lenses is not None and "personal" in ctx.lenses.masks:
            personal, business = ctx.lenses.ids("personal"), ctx.lenses.ids("business")
        ctx.shared.update(personal=personal, business=business,
                          base_label=("transacting personal accounts" if personal is not None
                                      else "transacting accounts"))
    return ctx.shared["personal"], ctx.shared["business"], ctx.shared["base_label"]


def portfolio(ctx):
    from ti.transaction_intelligence import portfolio as P
    return P.compute(ctx.txn, ctx.frame, ctx.warn)


FINB_KEYS = ("finb_base_label", "finb_accounts_total", "finb_leaking_accounts",
             "finb_leaking_pct", "finb_leakage_dollars", "finb_addressable_dollars",
             "finb_by_category", "finb_top_providers", "finb_provider_concentration", "finb_p2p")


def mail_months(frame):
    """The client's mailing calendar as "YYYY-MM" strings: a month is a mail month when its ODD
    `<tag> Mail` column has any entry. The mailer analysis reads the same columns (monthly_analysis/mailer.py),
    so the calendar follows the data rather than a list someone typed. [] when the ODD has none."""
    from ti.core.periods import Month, columns_for
    out = []
    for col in columns_for(getattr(frame, "columns", []), "Mail"):
        m = Month.from_tag(col.split()[0])
        if m is None:
            continue
        v = frame[col]
        if bool((v.notna() & (v.astype(str).str.strip() != "")).any()):
            out.append(f"{m.year}-{m.month:02d}")
    return sorted(set(out))


def financial_services(ctx):
    """fin_* on personal accounts, finb_* (v5's subset of keys) on business accounts."""
    from ti.transaction_intelligence import financial_services as F
    personal, business, base_label = base_accounts(ctx)
    spec = F.load_patterns(dictionaries.folder(), ctx.config)
    rows = F.classify_rows(ctx.txn, spec)
    ctx.shared.update(fin_spec=spec, fin_rows=rows)
    out, _files = F.compute(ctx.txn, ctx.lenses, spec, ctx.anchor_ts, ctx.shared.get("lists_dir"),
                            ctx.warn, account_filter=personal, key_prefix="fin_",
                            base_label=base_label, classification=rows,
                            cif_map=ctx.shared.get("cif_crosswalk"),
                            mail_months=mail_months(ctx.frame))
    if business is not None and len(business):
        finb, _ = F.compute(ctx.txn, None, spec, ctx.anchor_ts, None, lambda _m: None,
                            account_filter=business, key_prefix="finb_",
                            base_label="transacting business accounts", classification=rows)
        out.update({k: v for k, v in finb.items() if k in FINB_KEYS})
    # v5's run pops this hand-off before writing and gives it to the overlay section
    ctx.shared["addressable_accounts"] = out.pop("_addressable_accounts", None)
    return out


MCHB_KEYS = ("mchb_base_label", "mchb_card_accounts", "mchb_card_spend", "mchb_top", "mchb_by_category")


def merchants(ctx):
    """mch_* on personal card spend, mchb_* (v5's subset) on business; the category spec is
    handed on to the profiles and the mapping audit."""
    from ti.transaction_intelligence import merchants as M
    personal, business, base_label = base_accounts(ctx)
    spec = M.load_categories(dictionaries.folder())
    ctx.shared["mch_spec"] = spec
    out = M.compute(ctx.txn, ctx.lenses, spec, ctx.anchor_ts, ctx.warn,
                    account_filter=personal, key_prefix="mch_", base_label=base_label)
    if business is not None and len(business):
        mb = M.compute(ctx.txn, None, spec, ctx.anchor_ts, lambda _m: None,
                       account_filter=business, key_prefix="mchb_",
                       base_label="transacting business accounts")
        out.update({k: v for k, v in mb.items() if k in MCHB_KEYS})
    return out


def merchant_profiles(ctx):
    """Who spends on the card and how that is shifting: same personal base and category spec."""
    from ti.transaction_intelligence import merchant_profiles as MP
    from ti.transaction_intelligence import merchants as M
    personal, _business, base_label = base_accounts(ctx)
    spec = ctx.shared.get("mch_spec") or M.load_categories(dictionaries.folder())
    return MP.compute(ctx.txn, ctx.lenses, spec, ctx.anchor_ts, ctx.warn, account_filter=personal,
                      key_prefix="mch_", base_label=base_label)


def card_behavior(ctx):
    """Tickets, intensity, recurring payments and when the card is used, on personal accounts."""
    from ti.transaction_intelligence import card_behavior as CB
    personal, _business, base_label = base_accounts(ctx)
    return CB.compute(ctx.txn, ctx.lenses, ctx.anchor_ts, ctx.warn, account_filter=personal,
                      key_prefix="beh_", base_label=base_label)


def interchange(ctx):
    """The PIN / signature mix as the rows record it, unpriced (v5: the ARS value section prices it)."""
    from ti.transaction_intelligence import interchange as IC
    personal, _business, base_label = base_accounts(ctx)
    return IC.compute(ctx.txn, ctx.lenses, ctx.anchor_ts, ctx.warn, account_filter=personal,
                      key_prefix="ic_", base_label=base_label)


def relationship(ctx):
    """Engagement breadth, channels used together, billers and primacy, on personal accounts."""
    from ti.transaction_intelligence import relationship as R
    personal, _business, base_label = base_accounts(ctx)
    return R.compute(ctx.txn, ctx.lenses, ctx.shared.get("fin_rows"), ctx.anchor_ts, ctx.warn,
                     account_filter=personal, key_prefix="rel_", base_label=base_label)


def family_tables(ctx):
    """Transactions by branch, product and swipe tier (v5 run.py's closing block)."""
    from ti.transaction_intelligence import lens as L
    out = {}
    if ctx.lenses is None:
        return out
    for fam in ("branch", "product", "swipe_tier"):
        rows = L.family_table(ctx.txn, ctx.lenses, fam)
        if rows:
            out[f"txn_by_{fam}"] = rows
            out[f"txn_by_{fam}_columns"] = ["value", "accounts", "txns", "dollars"]
        else:
            ctx.warn(f"txn family lens {fam}: ODD column absent; table skipped")
    return out


COMPB_KEYS = ("compb_base_label", "compb_accounts_total", "compb_with_competitor",
              "compb_with_competitor_pct", "compb_competitor_dollars", "compb_institutions",
              "compb_by_tier", "compb_local")


def competition(ctx):
    """comp_* on personal accounts, compb_* (v5's subset) on business. Reads financial services'
    classification; hands on the competition config and the competitor rows later sections read."""
    from ti.transaction_intelligence import competition as C
    personal, business, base_label = base_accounts(ctx)
    spec = C.load_config(dictionaries.folder(), ctx.config)
    ctx.shared["comp_spec"] = spec
    named = C.name_rows(ctx.txn, spec, ctx.shared.get("fin_rows")) if not ctx.txn.empty else None
    out, _files = C.compute(ctx.txn, ctx.lenses, spec, ctx.shared.get("fin_rows"), ctx.anchor_ts,
                            ctx.shared.get("lists_dir"), ctx.warn, account_filter=personal,
                            key_prefix="comp_", base_label=base_label, named=named)
    if business is not None and len(business):
        compb, _ = C.compute(ctx.txn, None, spec, ctx.shared.get("fin_rows"), ctx.anchor_ts, None,
                             lambda _m: None, account_filter=business, key_prefix="compb_",
                             base_label="transacting business accounts", named=named)
        out.update({k: v for k, v in compb.items() if k in COMPB_KEYS})
    # v5's run pops these hand-offs before writing; overlay, leakage, stressors read them
    ctx.shared["competitor_accounts"] = out.pop("_competitor_accounts", None)
    ctx.shared["competitor_monthly"] = out.pop("_competitor_monthly", None)
    return out


_BOOKS: dict = {}


def _book(cache):
    """Every bank and credit union with its branches, read once: the layers and the filed figures both ask for it."""
    from ti.core.market import institutions as I
    if str(cache) not in _BOOKS:
        _BOOKS[str(cache)] = I.load_book(cache)
    return _BOOKS[str(cache)]


def competition_layers(ctx):
    """cl_*: banks and credit unions by layer and by group (ti/transaction_intelligence/competition_layers.py).
    New to RPE, not a v5 port; it adds figures and changes no comp_* figure. Reads financial services'
    row classification, the public FDIC / NCUA reference store and the client's market record; with no
    reference store it says so and adds nothing, as `filed` does."""
    import json
    from ti.transaction_intelligence import competition_layers as CL
    rows = ctx.shared.get("fin_rows")
    if rows is None or ctx.txn is None:
        return {}
    personal, _business, _label = base_accounts(ctx)
    cache = reference_dir()
    try:
        from ti.core.filed.join import require_cache
        require_cache(cache)
        book = _book(cache)
    except Exception as exc:
        ctx.warn(f"competition layers: the FDIC / NCUA reference store is not available "
                 f"({type(exc).__name__}: {str(exc).splitlines()[0] if str(exc) else ''}); the layers are not computed")
        return {}
    rec = market_dir() / f"{ctx.client_id}.json"
    record = json.loads(rec.read_text(encoding="utf-8")) if rec.exists() else None
    spec = json.loads((dictionaries.folder() / "competitors.json").read_text(encoding="utf-8"))
    out = CL.compute(ctx.txn, rows, ctx.lenses, ctx.frame, ctx.config, ctx.anchor_ts, record, book, spec,
                     ctx.warn, base_ids=personal)
    # hand-offs to the analysis modules, never written to the pack
    parts = tuple(out.pop(k, None) for k in ("_cl_sub", "_cl_matched", "_cl_active", "_cl_sets"))
    ctx.shared["cl_parts"] = parts
    ctx.shared["cl_tools"] = out.pop("_cl_tools", None)
    if out and parts[1] is not None:
        from ti.transaction_intelligence import competition_layers_modules as CLM
        points = [(b["lat"], b["lon"]) for b in (record or {}).get("branches") or [] if b.get("lat") is not None]
        figs, warns = CLM.compute(parts, ctx.frame, ctx.lenses, ctx.anchor_ts, book, points,
                                  CL.settings(ctx.config)["local_miles"], out["cl_institutions"])
        for w in warns:
            ctx.warn(w)
        out.update(figs)
        mv = {r["inst"]: r for r in figs.get("cl_movement", [])}
        dp = {r["inst"]: r for r in figs.get("cl_depth_institutions", [])}
        for r in out["cl_institutions"]:               # each institution's movement and depth beside its reach
            m, d = mv.get(r["inst"]), dp.get(r["inst"])
            if m:
                r.update(new_90=m["new_90"], stopped_90=m["stopped_90"], live_30=m["live_30"])
            if d:
                r.update(heavy=d["heavy"], mid=d["mid"], median_share_pct=d["median_share_pct"])
        from ti.transaction_intelligence import competition_layers_compare as CLC
        out["cl_portfolio_row"] = CLC.portfolio_row(out)       # the row a month adds to a portfolio benchmark
    return out


def institution_view(ctx):
    """fininst_*: each financial-services category against the named bank or credit union that holds
    it (fs-05, fs-09). Reads financial services' classification, and the Competition layers' registry
    matches when they ran (`cl_parts`; this section runs after them), else the competition
    configuration. Both views count the same payment and are never added (see
    transaction_intelligence/institution_view)."""
    from ti.transaction_intelligence import institution_view as IV
    personal, _business, _label = base_accounts(ctx)
    parts = ctx.shared.get("cl_parts")
    if parts and parts[0] is not None:
        out = IV.compute_from_layers(ctx.txn, ctx.shared.get("fin_rows"), parts[0], account_filter=personal)
        if out:
            return out
    return IV.compute(ctx.txn, ctx.shared.get("fin_rows"), ctx.shared.get("comp_spec"),
                      account_filter=personal)


def attrition_behaviors(ctx):
    """anr_*: every behavior joined per account to whether it closed and whether it is fading
    (transaction_intelligence/attrition_behaviors.py). Reads the row classification and the Competition
    layers' matched rows; only the accounts the layers leave out (business) are matched here."""
    import pandas as pd
    from ti import odd_sections
    from ti.transaction_intelligence import attrition_behaviors as AB, competition_layers as CL, merchants as M
    rows, parts, tools = ctx.shared.get("fin_rows"), ctx.shared.get("cl_parts"), ctx.shared.get("cl_tools")
    if ctx.frame is None or rows is None or not parts or parts[0] is None or not tools:
        ctx.warn("attrition behaviors: the Competition layers did not run; the joined attrition figures are not computed")
        return {}
    split = pd.Timestamp(ctx.anchor_ts) - pd.DateOffset(months=AB.SPLIT_MONTHS)
    if not (parts[0]["date"] < split).any():
        ctx.warn(f"attrition behaviors: no card rows before {split:%Y-%m-%d}; behaviors before closure cannot be read")
        return {}
    odd_sections._deposits(ctx)
    personal, _business, _label = base_accounts(ctx)
    reg, matcher, foot = tools
    acc = AB.accounts(ctx)
    frames = [parts[0]]
    rest = acc.index.difference(pd.Index(personal)) if personal is not None else acc.index[:0]
    if len(rest):                                          # the accounts the layers leave out, matched the same way
        frames.append(CL.classify_cards(rows, ctx.txn, set(rest), matcher))
    sub = AB.join_rows([f for f in frames if len(f)])
    named = sub[sub["inst"].notna()].drop_duplicates("inst")
    miles = {n: CL.nearest_miles(n, k, reg, foot) for n, k in zip(named["inst"].astype(object), named["key"].astype(object))}
    spec = ctx.shared.get("mch_spec") or M.load_categories(dictionaries.folder())
    acc, sources = AB.account_table(ctx, acc, rows, sub, miles, spec)
    ctx.shared["account_table"] = acc
    if ctx.shared.get("lists_dir"):
        AB.write_list(acc, ctx.shared["lists_dir"])
    return AB.compute(acc, sources, (ctx.config or {}).get("BranchMapping"))


def mapping_audit(ctx):
    """What the dictionaries do not know yet, on the personal card rows (reports only: no figure
    elsewhere moves). Reads the three specs and financial services' providers, as v5's run does."""
    from ti.transaction_intelligence import mapping_audit as MA
    from ti.transaction_intelligence import merchants as M
    personal, _business, _label = base_accounts(ctx)
    df = ctx.txn
    is_card = code_values(df["transaction_type"], lambda v: v.str.upper()).isin(["PIN", "SIG"])
    if personal is not None:
        is_card &= code_values(df["primary_account_num"]).isin(personal)
    card = df[is_card]
    if not len(card):
        return {}
    mspec = ctx.shared.get("mch_spec") or M.load_categories(dictionaries.folder())
    cats, _method, _cov = M._categorize(card, mspec, lambda _m: None)
    rows = ctx.shared.get("fin_rows")
    return MA.compute(card, cats, card["amount"].abs(), ctx.shared.get("fin_spec"),
                      ctx.shared.get("comp_spec"), mspec,
                      rows["provider"] if rows is not None else None, ctx.warn)


def reference_dir():
    """The public FDIC / NCUA reference store the filed figures read (v5: 01-Data/reference).
    `TI_REFERENCE_DIR`, else `Inputs/Market Reference`. Holds no client data."""
    import os
    from pathlib import Path
    if os.environ.get("TI_REFERENCE_DIR"):
        return Path(os.environ["TI_REFERENCE_DIR"])
    import rpe_env
    return rpe_env.inputs() / "Market Reference"


def market_dir():
    """Per-client market records (v5: 0_Config/market/<id>.json). `TI_MARKET_DIR`, else
    `Inputs/ARS Settings/market`."""
    import os
    from pathlib import Path
    if os.environ.get("TI_MARKET_DIR"):
        return Path(os.environ["TI_MARKET_DIR"])
    import rpe_env
    return rpe_env.input_dir("ARS codes", create=False) / "market"


def filed(ctx, metrics):
    """What each named competitor reports to its regulator, added to the competition figures in
    `metrics` (v5 run.py's closing block). Returns only the keys it adds or changes; with no
    reference store it says so and adds nothing, as in v5."""
    import json
    try:
        from ti.core.filed.join import attach_filed, require_cache, split_unresolved
        from ti.core.filed.store import FiledStore
        cache = reference_dir()
        require_cache(cache)
        rec = market_dir() / f"{ctx.client_id}.json"
        record = json.loads(rec.read_text(encoding="utf-8")) if rec.exists() else None
        import copy
        out = copy.deepcopy(metrics)        # attach_filed edits in place; the caller's dict is left alone
        attach_filed(out, FiledStore(cache), _book(cache), record)
        no_record, short = split_unresolved(out.get("comp_filed_unresolved") or [])
        if no_record:
            ctx.warn("filed: no regulator record for " + ", ".join(no_record[:8]))
        if short:
            ctx.warn("filed: under a year of filings for " + ", ".join(short[:8]))
        same = lambda a, b: json.dumps(a, sort_keys=True, default=str) == json.dumps(b, sort_keys=True, default=str)
        return {k: v for k, v in out.items() if k not in metrics or not same(v, metrics[k])}
    except Exception as exc:
        ctx.warn(f"filed: skipped ({type(exc).__name__}: {exc})")
        return {}


def ensure_competition(ctx):
    """Financial services then competition, once per context: the sections below read what they
    hand on (the competitor rows and monthly series, the addressable accounts, comp_by_branch).
    The build already ran them; the parity check calls this so each check runs the chain once."""
    if "comp_out" not in ctx.shared:
        fin = financial_services(ctx)
        ctx.shared["comp_out"] = {**fin, **competition(ctx)}
    return ctx.shared["comp_out"]


def leakage(ctx):
    """Does competitor spend climb before an account closes? v5's event-time curve on the one series
    only the transaction file can see (the competitor monthly rows competition hands on)."""
    from ti.transaction_intelligence import leakage as LK
    return LK.compute(ctx.frame, ctx.shared.get("competitor_monthly"), ctx.anchor, ctx.warn)


def stressors_txn(ctx):
    """The stressor count across both sources: the ODD's conditions plus "banking elsewhere", which
    only the transaction file can see (v5 run.py). Lists go to ctx.shared["lists_dir"] when set."""
    from ti.transaction_intelligence import stressors_txn as SX
    out, _files = SX.compute(ctx.frame, ctx.shared.get("competitor_accounts"), ctx.anchor, ctx.config,
                             ctx.shared.get("lists_dir"), ctx.warn)
    return out


def hotspots(ctx, metrics):
    """Attrition x competition, per branch: joins the two chapters' own figures and recomputes
    neither (v5 run.py). Reads comp_by_branch from the competition figures in `metrics`."""
    from ti.transaction_intelligence import hotspots as H
    return H.compute(ctx.frame, metrics.get("comp_by_branch"), ctx.anchor,
                     ctx.config.get("BranchMapping"), ctx.warn)


def overlay(ctx):
    """Deposit flight x competitor: the accounts whose balance is in flight, joined to where their
    money already goes (v5 run.py, after relationship). Reads the competitor rows and the
    addressable accounts the earlier sections hand on."""
    from ti.transaction_intelligence import overlay as O
    out, _files = O.compute(ctx.lenses, ctx.shared.get("competitor_accounts"),
                            ctx.shared.get("addressable_accounts"), ctx.shared.get("lists_dir"), ctx.warn)
    return out
