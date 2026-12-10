"""Milestone 4 review report: two-model comparison on the review sample.

python -m engine.label_review --run-tag review_52 --models claude-haiku-5-5,claude-sonnet-5-5
Writes exports/label_review_<tag>.md (redacted text only) and prints the summary.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import duckdb
import pandas as pd

from engine.label import LIST_FIELDS, code_frequency, load_codebook, load_fewshots

SCALARS = ["is_uc_customer_experience", "is_about_alternative_provider", "service_category", "city", "city_tier",
           "acquisition_channel", "customer_tenure_hint", "need_mode", "need_recurrence", "need_cadence",
           "life_event_type", "experience_valence", "repeat_signal", "is_redo_or_warranty_or_followup"]
LISTS = ["categories_mentioned", "household_type", "journey_stage", "context_codes", "repeat_drivers",
         "non_repeat_drivers", "alternatives_mentioned", "competitor_names", "metric_node"]


def _lst(v) -> list:
    """DuckDB list columns arrive as numpy arrays (or None)."""
    return [] if v is None else list(v)


def _norm_list(v) -> frozenset:
    return frozenset(x for x in _lst(v) if x not in ("unknown", "none"))


def model_costs(con, cfg, model: str, run_tag: str) -> dict:
    r = con.execute("""SELECT COUNT(*), SUM(input_tokens), SUM(output_tokens), SUM(cache_write_tokens),
                              SUM(cache_read_tokens), COUNT(*) FILTER (WHERE quote_status <> 'verified'),
                              AVG(confidence)
                       FROM labels WHERE model = ? AND run_tag = ?""", [model, run_tag]).fetchone()
    n, inp, out, cw, cr, unver, conf = r
    p = cfg.llm.prices_per_million_tokens.get(model)
    cost = (inp * p.input + out * p.output + cw * p.input * p.cache_write_multiplier + cr * (p.cache_read or 0)) / 1e6
    no_cache = ((inp + cw + cr) * p.input + out * p.output) / 1e6
    return {"items": n, "input": inp, "output": out, "cache_write": cw, "cache_read": cr, "cost": cost,
            "cost_without_caching": no_cache, "per_item": cost / n if n else 0, "quote_unverified": unver,
            "avg_confidence": conf}


def agreement(a: pd.DataFrame, b: pd.DataFrame) -> pd.DataFrame:
    m = a.merge(b, on="item_id", suffixes=("_a", "_b"))
    rows = []
    def _s(v) -> str:  # None / NaN / "" all mean "not stated"
        return "" if v is None or (isinstance(v, float) and pd.isna(v)) else str(v).strip().lower()

    for f in SCALARS:
        eq = m[f + "_a"].map(_s) == m[f + "_b"].map(_s)
        rows.append({"field": f, "type": "scalar", "exact_agreement": eq.mean(), "mean_jaccard": None,
                     "disagreements": int((~eq).sum())})
    for f in LISTS:
        sa, sb = m[f + "_a"].map(_norm_list), m[f + "_b"].map(_norm_list)
        eq = [x == y for x, y in zip(sa, sb)]
        jac = [1.0 if not (x | y) else len(x & y) / len(x | y) for x, y in zip(sa, sb)]
        rows.append({"field": f, "type": "list", "exact_agreement": sum(eq) / len(eq), "mean_jaccard": sum(jac) / len(jac),
                     "disagreements": len(eq) - sum(eq)})
    return pd.DataFrame(rows).sort_values("exact_agreement")


def code_disagreements(a: pd.DataFrame, b: pd.DataFrame, field: str) -> Counter:
    m = a.merge(b, on="item_id", suffixes=("_a", "_b"))
    c: Counter = Counter()
    for x, y in zip(m[field + "_a"].map(_norm_list), m[field + "_b"].map(_norm_list)):
        for code in x - y:
            c[(code, "A only")] += 1
        for code in y - x:
            c[(code, "B only")] += 1
    return c


def hybrid_estimate(cb, a: pd.DataFrame, cost_a: dict, cost_b: dict, pool_size: int, threshold: float = 0.7) -> dict:
    ne = cb.not_experience_codes()
    flag = a.apply(lambda r: (r["confidence"] < threshold) or bool(set(_lst(r["non_repeat_drivers"])) & ne), axis=1)
    share = float(flag.mean())
    return {"share_relabelled": share, "n_relabelled_est": round(share * pool_size),
            "haiku_only": cost_a["per_item"] * pool_size, "sonnet_only": cost_b["per_item"] * pool_size,
            "hybrid": cost_a["per_item"] * pool_size + share * cost_b["per_item"] * pool_size}


def build_report(con: duckdb.DuckDBPyConnection, cfg, models: list[str], run_tag: str) -> str:
    cb = load_codebook()
    pv = cb.labels_version
    labels = {m: con.execute("SELECT * FROM labels WHERE model = ? AND run_tag = ? ORDER BY item_id", [m, run_tag]).df()
              for m in models}
    ids = list(labels[models[0]]["item_id"])
    items = con.execute("""SELECT item_id, source, query_set, lang_detected, rating, title, text_clean
                           FROM items WHERE item_id IN (SELECT UNNEST(?))""", [ids]).df().set_index("item_id")
    reasons = dict(con.execute("SELECT item_id, reason FROM excluded_from_golden").fetchall())
    pool = con.execute("""SELECT COUNT(*) FROM items WHERE drop_reason IS NULL AND relevance_version IS NOT NULL
                          AND speaker = 'customer'""").fetchone()[0]
    costs = {m: model_costs(con, cfg, m, run_tag) for m in models}
    L = [f"# Milestone 4 label review ({run_tag}), prompt {pv}, codebook {cb.version}\n",
         "Text shown is the redacted `text_clean`. A = " + models[0] + (", B = " + models[1] if len(models) > 1 else "") + "\n"]

    L.append("## 1. Runs, cost and caching\n")
    L.append("| model | items | uncached in | cache write | cache read | out | cost | cost w/o caching | per item | quote unverified | avg conf |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for m, c in costs.items():
        L.append(f"| {m} | {c['items']} | {c['input']:,} | {c['cache_write']:,} | {c['cache_read']:,} | {c['output']:,} | "
                 f"${c['cost']:.4f} | ${c['cost_without_caching']:.4f} | ${c['per_item']:.5f} | {c['quote_unverified']} | "
                 f"{c['avg_confidence']:.2f} |")
    if len(models) == 2:
        h = hybrid_estimate(cb, labels[models[0]], costs[models[0]], costs[models[1]], pool)
        L.append(f"\nFull pool = {pool:,} kept customer items. Estimated full-run cost: A only ${h['haiku_only']:.2f}; "
                 f"B only ${h['sonnet_only']:.2f}; hybrid (A for all, B re-labels items with A confidence < 0.7 or any "
                 f"not-experience non-repeat code: {h['share_relabelled']:.0%} = ~{h['n_relabelled_est']:,} items) "
                 f"${h['hybrid']:.2f}.\n")

    if len(models) == 2:
        a, b = labels[models[0]], labels[models[1]]
        L.append("## 2. Agreement A vs B by field (lowest first)\n")
        ag = agreement(a, b)
        L.append("| field | exact agreement | mean Jaccard (lists) | items disagreeing |")
        L.append("|---|---|---|---|")
        for r in ag.itertuples():
            jac = "" if r.mean_jaccard is None or pd.isna(r.mean_jaccard) else f"{r.mean_jaccard:.2f}"
            L.append(f"| {r.field} | {r.exact_agreement:.0%} | {jac} | {r.disagreements} |")
        for f in ("non_repeat_drivers", "repeat_drivers", "context_codes"):
            dis = code_disagreements(a, b, f)
            if dis:
                L.append(f"\n**{f}** codes used by only one model: " +
                         ", ".join(f"{code} ({side}) x{n}" for (code, side), n in dis.most_common(20)))
        L.append("")

    L.append("## 3. Code frequencies, per source + ALL\n")
    for m in models:
        for f in ("non_repeat_drivers", "repeat_drivers", "repeat_signal", "customer_tenure_hint"):
            df = code_frequency(con, model=m, prompt_version=pv, field_name=f, item_ids=ids)
            if df.empty:
                continue
            L.append(f"**{m}: {f}**\n")
            L.append(df.to_markdown(index=False))
            L.append("")

    L.append("## 4. other_emergent\n")
    for m in models:
        oe = labels[m][labels[m]["non_repeat_drivers"].map(lambda v: "other_emergent" in _lst(v))
                       | labels[m]["repeat_drivers"].map(lambda v: "other_emergent" in _lst(v))]
        for r in oe.itertuples():
            L.append(f"- [{m}] `{r.item_id[:8]}`: {r.rationale}")
    L.append("")

    L.append("## 5. Few-shot examples (gold labels, in the prompt; excluded from the golden set)\n")
    for fs in load_fewshots(con, cb):
        g = fs["gold"]
        L.append(f"- `{fs['item_id'][:8]}` ({fs['source']}; {fs['why']}): \"{fs['text'][:220]}\"  \n"
                 f"  → category {g.service_category}; valence {g.experience_valence}; repeat_signal {g.repeat_signal}; "
                 f"redo {g.is_redo_or_warranty_or_followup}; tenure {g.customer_tenure_hint}; "
                 f"non_repeat {g.non_repeat_drivers}; repeat {g.repeat_drivers}; context {g.context_codes}; "
                 f"alternatives {g.alternatives_mentioned}; quote \"{g.evidence_quote}\"")
    L.append("")

    L.append("## 6. All review items, side by side\n")
    keyf = ["service_category", "experience_valence", "repeat_signal", "is_redo_or_warranty_or_followup",
            "customer_tenure_hint", "need_recurrence", "need_cadence", "non_repeat_drivers", "repeat_drivers",
            "context_codes", "alternatives_mentioned", "quote_status", "confidence"]
    by = {m: labels[m].set_index("item_id") for m in models}
    for n, iid in enumerate(ids, 1):
        it = items.loc[iid]
        rating = "" if pd.isna(it["rating"]) else f", {int(it['rating'])}★"
        L.append(f"### {n}. `{iid[:8]}` {it['source']}{'/' + it['query_set'] if isinstance(it['query_set'], str) else ''}"
                 f"{rating}, {it['lang_detected']} | {reasons.get(iid, '')}")
        L.append(f"> {str(it['text_clean'])[:600]}\n")
        L.append("| field | " + " | ".join(models) + " |")
        L.append("|---|" + "---|" * len(models))
        for f in keyf:
            vals = []
            for m in models:
                v = by[m].loc[iid, f] if iid in by[m].index else None
                if f in LISTS or f in ("non_repeat_drivers", "repeat_drivers", "context_codes", "alternatives_mentioned"):
                    v = _lst(v)
                vals.append(str(v))
            mark = " ⚠" if len(set(vals)) > 1 else ""
            L.append(f"| {f}{mark} | " + " | ".join(vals) + " |")
        for m in models:
            if iid in by[m].index:
                L.append(f"\n*{m}* quote: \"{by[m].loc[iid, 'evidence_quote']}\"; rationale: {by[m].loc[iid, 'rationale']}")
        L.append("")
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    from engine import db
    from engine.config import get_config

    ap = argparse.ArgumentParser()
    ap.add_argument("--run-tag", default="review_52")
    ap.add_argument("--models", required=True)
    args = ap.parse_args(argv)
    cfg = get_config()
    con = db.connect(read_only=True)
    try:
        report = build_report(con, cfg, [m.strip() for m in args.models.split(",")], args.run_tag)
    finally:
        con.close()
    out = cfg.resolve(cfg.paths.exports_dir) / f"label_review_{args.run_tag}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(report, encoding="utf-8")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
