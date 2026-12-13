"""Milestone 8: golden set (blind owner labels), agreement, self-consistency (spec Section 12).

Golden set: 20 labelled items, never from `excluded_from_golden` (few-shot / review items). Stratified with a fixed
seed: a fixed source mix, >= 5 Hinglish, >= 5 "happy but didn't return", and greedy diversity over service category,
repeat signal and valence. The owner labels 9 fields blind in the Validation page; AI labels (the counted label,
items.label_model) are revealed only after submitting.

CLI:  python -m engine.validation --golden-sample      (creates the 20-item set; refuses to replace a labelled set)
"""

from __future__ import annotations

import argparse
import json
import sys

import duckdb
import pandas as pd

from engine.collectors.base import deterministic_rank, utcnow
from engine.label import load_codebook

GOLDEN_SIZE = 20
GOLDEN_SEED = "42-golden-v1"
SOURCE_QUOTA = {"play": 6, "appstore": 3, "youtube_brand": 3, "youtube_non_brand": 3, "reddit": 3, "trustpilot": 2}
MIN_HINGLISH, MIN_HAPPY = 5, 5
MIN_CHARS, MAX_CHARS = 40, 1200          # long enough to label, short enough to read
OPEN_VALENCE = ("positive", "neutral", "mixed")

# The 9 owner-labelled fields (owner decision 2026-12-04): (field, kind)
FIELDS: list[tuple[str, str]] = [
    ("is_uc_customer_experience", "bool"), ("service_category", "single"), ("experience_valence", "single"),
    ("repeat_signal", "single"), ("is_redo_or_warranty_or_followup", "bool"), ("need_mode", "single"),
    ("non_repeat_drivers", "multi"), ("repeat_drivers", "multi"), ("alternatives_mentioned", "multi"),
]


def field_options(cb=None) -> dict[str, list]:
    """Allowed values per field. Driver codes are the ones the stored labels could use (labels_in_use = label-v1),
    i.e. codebook-v2 additions are left out so the comparison is fair."""
    cb = cb or load_codebook()
    v1 = lambda d: [c for c, v in d.items() if v.get("added_in") != "codebook-v2"]  # noqa: E731
    return {"is_uc_customer_experience": [True, False], "is_redo_or_warranty_or_followup": [True, False],
            "service_category": cb.enums["service_category"], "experience_valence": cb.enums["experience_valence"],
            "repeat_signal": cb.enums["repeat_signal"], "need_mode": cb.enums["need_mode"],
            "non_repeat_drivers": v1(cb.non_repeat), "repeat_drivers": v1(cb.repeat),
            "alternatives_mentioned": cb.enums["alternatives_mentioned"]}


def _row_group(source: str, query_set: str | None) -> str:
    if source == "youtube":
        return "youtube_non_brand" if query_set == "non_brand" else "youtube_brand"
    return source


def golden_pool(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    df = con.execute(
        f"""SELECT i.item_id, i.source, i.query_set, i.lang_detected, length(i.text_clean) AS chars,
                   l.service_category, l.repeat_signal, l.experience_valence, l.non_repeat_drivers
            FROM items i JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
            WHERE i.label_sample IS NOT NULL AND i.drop_reason IS NULL AND i.period = 'current'
              AND i.item_id NOT IN (SELECT item_id FROM excluded_from_golden)
              AND length(i.text_clean) BETWEEN {MIN_CHARS} AND {MAX_CHARS}""").df()
    df["row_group"] = [_row_group(s, q) for s, q in zip(df["source"], df["query_set"])]
    df["hinglish"] = df["lang_detected"] == "hinglish"
    df["happy_no_repeat"] = df["experience_valence"].isin(OPEN_VALENCE) & df["non_repeat_drivers"].map(
        lambda v: v is not None and len(v) > 0)
    df["_rank"] = df["item_id"].map(lambda i: deterministic_rank(i, GOLDEN_SEED))
    return df.sort_values("_rank").reset_index(drop=True)


def select_golden(pool: pd.DataFrame, size: int = GOLDEN_SIZE) -> pd.DataFrame:
    """Greedy, deterministic: Hinglish quota, then happy-but-didn't-return quota, then diversity; source quotas hold."""
    quota = dict(SOURCE_QUOTA)
    chosen: list[int] = []
    seen: dict[str, set] = {"service_category": set(), "repeat_signal": set(), "experience_valence": set()}

    def diversity(r) -> int:
        return sum(r[c] not in seen[c] for c in seen)

    def take(mask: pd.Series, n: int, stratum: str) -> None:
        for _ in range(n):
            cand = pool[mask & ~pool.index.isin(chosen) & pool["row_group"].map(lambda g: quota.get(g, 0) > 0)]
            if cand.empty:
                return
            best = max(cand.index, key=lambda i: (diversity(pool.loc[i]), -i))
            chosen.append(best)
            pool.loc[best, "stratum"] = stratum
            quota[pool.loc[best, "row_group"]] -= 1
            for c in seen:
                seen[c].add(pool.loc[best, c])

    pool["stratum"] = None
    need_h = max(0, MIN_HINGLISH)
    take(pool["hinglish"], need_h, "hinglish")
    have_happy = int(pool.loc[chosen, "happy_no_repeat"].sum()) if chosen else 0
    take(pool["happy_no_repeat"] & ~pool["hinglish"], max(0, MIN_HAPPY - have_happy), "happy_no_repeat")
    take(pd.Series(True, index=pool.index), size - len(chosen), "diversity")
    return pool.loc[chosen]


def create_golden_set(con: duckdb.DuckDBPyConnection, *, force: bool = False) -> pd.DataFrame:
    existing = con.execute("SELECT COUNT(*) FROM golden_set").fetchone()[0]
    labelled = con.execute("SELECT COUNT(DISTINCT item_id) FROM human_labels").fetchone()[0]
    if existing and (labelled or not force):
        raise RuntimeError(f"golden set exists ({existing} items, {labelled} labelled); not replaced")
    sel = select_golden(golden_pool(con))
    bad = con.execute("SELECT item_id FROM excluded_from_golden WHERE item_id IN (SELECT UNNEST(?))",
                      [sel["item_id"].tolist()]).fetchall()
    assert not bad, f"excluded items selected: {bad}"
    con.execute("DELETE FROM golden_set")
    now = utcnow()
    for r in sel.itertuples():
        con.execute("INSERT INTO golden_set VALUES (?, ?, ?)", [r.item_id, r.stratum, now])
    return sel


def golden_items(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Golden items with display context (no AI label columns: the blind view must not see them)."""
    return con.execute(
        """SELECT g.item_id, g.stratum, i.source, i.query_set, i.rating, i.title, i.text_clean, i.lang_detected,
                  i.created_at
           FROM golden_set g JOIN items i USING (item_id) ORDER BY g.added_at, g.item_id""").df()


def ai_label(con: duckdb.DuckDBPyConnection, item_id: str) -> dict:
    cols = ", ".join(f for f, _ in FIELDS)
    row = con.execute(f"""SELECT l.model, {cols} FROM items i JOIN labels l ON l.item_id = i.item_id
                          AND l.model = i.label_model WHERE i.item_id = ?""", [item_id]).fetchone()
    if not row:
        return {}
    out = {"_model": row[0]}
    for (f, kind), v in zip(FIELDS, row[1:]):
        out[f] = sorted(v) if kind == "multi" and v is not None else (v if v is not None else ([] if kind == "multi" else None))
    return out


def human_label(con: duckdb.DuckDBPyConnection, item_id: str) -> dict:
    rows = con.execute("SELECT field, value_json, note FROM human_labels WHERE item_id = ?", [item_id]).fetchall()
    return {f: {"value": json.loads(v), "note": n} for f, v, n in rows}


def save_human_label(con: duckdb.DuckDBPyConnection, item_id: str, values: dict) -> None:
    if not con.execute("SELECT 1 FROM golden_set WHERE item_id = ?", [item_id]).fetchone():
        raise ValueError(f"{item_id} is not in the golden set")
    opts = field_options()
    now = utcnow()
    for f, kind in FIELDS:
        v = values[f]
        if kind == "multi":
            v = sorted(v)
            assert set(v) <= set(opts[f]), (f, v)
        else:
            assert v in opts[f], (f, v)
        con.execute("""INSERT INTO human_labels (item_id, field, value_json, note, labelled_at) VALUES (?, ?, ?, NULL, ?)
                       ON CONFLICT (item_id, field) DO UPDATE SET value_json = excluded.value_json,
                       labelled_at = excluded.labelled_at""", [item_id, f, json.dumps(v), now])


def save_note(con: duckdb.DuckDBPyConnection, item_id: str, field: str, note: str) -> None:
    con.execute("UPDATE human_labels SET note = ? WHERE item_id = ? AND field = ?", [note or None, item_id, field])


# ----------------------------------------------------------------------------- agreement (golden set)


def cohen_kappa(a: list, b: list) -> float | None:
    n = len(a)
    if n == 0:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    labels = set(map(str, a)) | set(map(str, b))
    pe = sum((sum(str(x) == lab for x in a) / n) * (sum(str(y) == lab for y in b) / n) for lab in labels)
    if pe >= 1:
        return 1.0 if po == 1 else 0.0
    return (po - pe) / (1 - pe)


def norm_multi(v) -> list:
    """Multi-select value for comparison: ['none'] and [] mean the same thing ("nothing mentioned"), so 'none' is
    dropped before agreement, Jaccard and precision/recall (scoring artefact, corrections_log 2026-12-09)."""
    return sorted(x for x in (v or []) if x != "none")


def jaccard(a: list, b: list) -> float:
    sa, sb = set(a or []), set(b or [])
    return 1.0 if not sa and not sb else len(sa & sb) / len(sa | sb)


def agreement(con: duckdb.DuckDBPyConnection) -> dict:
    """Owner (truth) vs the counted AI label, per field, over golden items the owner has labelled."""
    items = con.execute("""SELECT g.item_id, i.source, i.label_model, i.text_clean FROM golden_set g
                           JOIN items i USING (item_id)
                           WHERE g.item_id IN (SELECT item_id FROM human_labels)""").fetchall()
    pairs = []
    for iid, src, model, text in items:
        h, a = human_label(con, iid), ai_label(con, iid)
        if len(h) == len(FIELDS) and a:
            pairs.append((iid, src, model, text, h, a))
    fields, disagreements = {}, []
    for f, kind in FIELDS:
        hv = [p[4][f]["value"] for p in pairs]
        av = [p[5].get(f) for p in pairs]
        if kind == "multi":
            hv = [norm_multi(v) for v in hv]
            av = [norm_multi(v) for v in av]
            labels = sorted({x for v in hv + av for x in v})
            per = {}
            for lab in labels:
                tp = sum(lab in h and lab in a for h, a in zip(hv, av))
                fp = sum(lab not in h and lab in a for h, a in zip(hv, av))
                fn = sum(lab in h and lab not in a for h, a in zip(hv, av))
                per[lab] = {"support": tp + fn, "ai_count": tp + fp,
                            "precision": tp / (tp + fp) if tp + fp else None, "recall": tp / (tp + fn) if tp + fn else None}
            fields[f] = {"kind": kind, "n": len(pairs), "exact_agreement": (sum(h == a for h, a in zip(hv, av)) / len(pairs))
                         if pairs else None, "mean_jaccard": (sum(jaccard(h, a) for h, a in zip(hv, av)) / len(pairs))
                         if pairs else None, "per_label": per}
        else:
            conf: dict[str, dict[str, int]] = {}
            for h, a in zip(hv, av):
                conf.setdefault(str(h), {}).setdefault(str(a), 0)
                conf[str(h)][str(a)] += 1
            fields[f] = {"kind": kind, "n": len(pairs), "agreement": (sum(h == a for h, a in zip(hv, av)) / len(pairs))
                         if pairs else None, "kappa": cohen_kappa(hv, av), "confusion_human_x_ai": conf}
        for (iid, src, model, text, h, a), x, y in zip(pairs, hv, av):
            if x != y:
                disagreements.append({"item_id": iid, "source": src, "ai_model": model, "field": f, "human": x,
                                      "ai": y, "note": h[f]["note"], "text": (text or "")[:300]})
    return {"n_items": len(pairs), "by_model": dict(pd.Series([p[2] for p in pairs]).value_counts()) if pairs else {},
            "fields": fields, "disagreements": disagreements}


def agreement_markdown(ag: dict) -> str:
    L = ["## 6. Golden set & agreement\n"]
    if not ag["n_items"]:
        return "\n".join(L + ["_The owner has not labelled the golden set yet._\n"])
    L.append(f"{ag['n_items']} items labelled blind by the owner (truth) vs the counted AI label "
             f"({', '.join(f'{m} {n}' for m, n in ag['by_model'].items())}). With n = {ag['n_items']}, kappa and "
             "per-label figures are indicative only. Golden-set accuracy is reported as a note; it does not enter the "
             "opportunity scores (owner decision).\n")
    L += ["| field | type | agreement | Cohen's κ | mean Jaccard |", "|---|---|---|---|---|"]
    for f, r in ag["fields"].items():
        if r["kind"] == "multi":
            L.append(f"| {f} | multi-label | {r['exact_agreement']:.0%} exact | | {r['mean_jaccard']:.2f} |")
        else:
            k = "" if r["kappa"] is None else f"{r['kappa']:.2f}"
            L.append(f"| {f} | {r['kind']} | {r['agreement']:.0%} | {k} | |")
    rd = ag["fields"].get("is_redo_or_warranty_or_followup")
    if rd and rd.get("kappa") is not None:
        conf = rd.get("confusion_human_x_ai", {})
        h_true = sum(conf.get("True", {}).values())
        a_true = sum(row.get("True", 0) for row in conf.values())
        both = conf.get("True", {}).get("True", 0)
        n = rd["n"]
        p_chance = (h_true / n) * (a_true / n) + (1 - h_true / n) * (1 - a_true / n) if n else 0
        L.append(f"\n**Why the redo/warranty flag has {rd['agreement']:.0%} agreement but κ ≈ 0 (κ = {rd['kappa']:.2f}):** "
                 f"almost no items are redos. The person marked {h_true} of {n} items as a redo, warranty or follow-up "
                 f"visit and the AI marked {a_true}, agreeing on {both}. With a base rate this low, two labellers who "
                 f"both answer 'no' almost every time agree {p_chance:.1%} of the time by chance alone, so the "
                 f"{rd['agreement']:.0%} shows no skill beyond chance. Kappa is unstable at this base rate: one item "
                 "changing its answer can swing it between about 0 and 1. Read this field from the two disagreements "
                 "(section 6c: the definition is too wide), not from κ.")
    for f in ("experience_valence", "repeat_signal"):
        conf = ag["fields"][f]["confusion_human_x_ai"]
        cols = sorted({a for row in conf.values() for a in row})
        L += [f"\n**Confusion matrix: {f}** (rows = owner, columns = AI)\n", "| owner \\ AI | " + " | ".join(cols) + " |",
              "|---|" + "---|" * len(cols)]
        L += [f"| {h} | " + " | ".join(str(row.get(c, 0)) for c in cols) + " |" for h, row in sorted(conf.items())]
    L.append("\n**Per-label precision / recall (non_repeat_drivers; labels with support or AI use):**\n")
    L += ["| code | owner count | AI count | precision | recall |", "|---|---|---|---|---|"]
    for lab, r in sorted(ag["fields"]["non_repeat_drivers"]["per_label"].items(), key=lambda kv: -kv[1]["support"]):
        fmt = lambda v: "-" if v is None else f"{v:.2f}"  # noqa: E731
        L.append(f"| {lab} | {r['support']} | {r['ai_count']} | {fmt(r['precision'])} | {fmt(r['recall'])} |")
    L.append(f"\n**Every disagreement ({len(ag['disagreements'])}):**\n")
    for d in ag["disagreements"]:
        L.append(f"- `{d['item_id'][:8]}` ({d['source']}, {d['ai_model']}) **{d['field']}**: AI `{d['ai']}` vs owner "
                 f"`{d['human']}`. Why the AI failed: {d['note'] or '_no note_'}  \n  > {d['text'][:200]}")
    return "\n".join(L) + "\n"


# ----------------------------------------------------------------------------- self-consistency

CONSISTENCY_QUOTA = {"play": 15, "appstore": 8, "youtube_brand": 8, "youtube_non_brand": 8, "reddit": 6, "trustpilot": 5}
CONSISTENCY_SEED = "42-consistency-v1"
SHUFFLE_SEED = 7
CONSISTENCY_CAP_USD = 0.20


def consistency_sample(con: duckdb.DuckDBPyConnection) -> list[str]:
    df = con.execute("""SELECT i.item_id, i.source, i.query_set FROM items i
                        WHERE i.label_sample IS NOT NULL AND i.drop_reason IS NULL AND i.period = 'current'
                          AND i.item_id NOT IN (SELECT item_id FROM excluded_from_golden)
                          AND i.item_id NOT IN (SELECT item_id FROM golden_set)""").df()
    df["row_group"] = [_row_group(s, q) for s, q in zip(df["source"], df["query_set"])]
    df["_r"] = df["item_id"].map(lambda i: deterministic_rank(i, CONSISTENCY_SEED))
    df = df.sort_values("_r")
    return [i for g, n in CONSISTENCY_QUOTA.items() for i in df[df["row_group"] == g]["item_id"].head(n)]


def compare_runs(a_rows: list[dict], b_rows: list[dict]) -> dict:
    a, b = {r["item_id"]: r for r in a_rows}, {r["item_id"]: r for r in b_rows}
    common = sorted(set(a) & set(b))
    out = {}
    for f, kind in FIELDS:
        same = [(norm_multi(a[i][f]) == norm_multi(b[i][f])) if kind == "multi" else a[i][f] == b[i][f] for i in common]
        out[f] = {"n": len(common), "stable": sum(same) / len(common) if common else None}
        if kind == "multi" and common:
            out[f]["mean_jaccard"] = sum(jaccard(norm_multi(a[i][f]), norm_multi(b[i][f])) for i in common) / len(common)
    allsame = [all(((norm_multi(a[i][f]) == norm_multi(b[i][f])) if k == "multi" else a[i][f] == b[i][f])
                   for f, k in FIELDS) for i in common]
    return {"n": len(common), "fields": out, "all_fields_stable": sum(allsame) / len(common) if common else None}


def run_consistency(con: duckdb.DuckDBPyConnection, cfg, env, provider=None) -> dict:
    from engine.label import fetch_items, label_items

    ids = consistency_sample(con)
    items = fetch_items(con, ids)
    model = env.llm_model_fast
    kw = dict(model=model, provider=provider, env=env, workers=4, use_cache=False, store=False)
    a = label_items(con, cfg, items, run_tag="consistency_a", **kw)
    b = label_items(con, cfg, items.sample(frac=1, random_state=SHUFFLE_SEED), run_tag="consistency_b",
                    fewshot_seed=SHUFFLE_SEED, **kw)
    stored = con.execute(f"""SELECT l.item_id, {", ".join(f for f, _ in FIELDS)} FROM labels l JOIN items i
                             ON i.item_id = l.item_id AND l.model = i.label_model
                             WHERE l.item_id IN (SELECT UNNEST(?)) AND i.label_model = ?""", [ids, model]).df()
    stored_rows = [{k: (list(v) if hasattr(v, "__len__") and not isinstance(v, str) else v) for k, v in r.items()}
                   for r in stored.to_dict("records")]
    return {"model": model, "n_items": len(ids), "seed_note": f"run B: few-shot order shuffled (seed {SHUFFLE_SEED}) "
            "and item order shuffled; both runs uncached, current prompt " + load_codebook().prompt_version,
            "a_vs_b": compare_runs(a.rows, b.rows), "a_vs_stored": compare_runs(a.rows, stored_rows),
            "stored_prompt": load_codebook().labels_version, "cost_usd": (a.cost_usd or 0) + (b.cost_usd or 0),
            "errors": a.errors + b.errors, "_stats": (a, b)}


def consistency_markdown(c: dict | None) -> str:
    L = ["## 7. Self-consistency\n"]
    if not c:
        return "\n".join(L + ["_Not run yet._\n"])
    ab, ast = c["a_vs_b"], c["a_vs_stored"]
    L.append(f"{c['n_items']} items (stratified by source, not golden or few-shot items) labelled twice by {c['model']}: "
             f"{c['seed_note']}. **All 9 fields identical in {ab['all_fields_stable']:.0%} of items.** Stability per "
             f"field below. 'Drift vs stored' compares run A with the stored {c['stored_prompt']} labels made by the "
             f"same model (n={ast['n']}): it mixes prompt-version change with run-to-run variation, so it is shown "
             f"separately. Cost ${c['cost_usd']:.4f}.\n")
    L += ["| field | stable A vs B | drift vs stored |", "|---|---|---|"]
    for f, _ in FIELDS:
        s2 = ast["fields"][f]["stable"]
        j = ab["fields"][f].get("mean_jaccard")
        L.append(f"| {f} | {ab['fields'][f]['stable']:.0%}{'' if j is None else f' (Jaccard {j:.2f})'} | "
                 f"{'-' if s2 is None else f'{s2:.0%}'} |")
    L.append("\nMulti-label fields count as stable only when the whole code set is identical (strict).")
    return "\n".join(L) + "\n"


def main(argv: list[str] | None = None) -> int:
    from engine import db

    ap = argparse.ArgumentParser()
    ap.add_argument("--golden-sample", action="store_true")
    ap.add_argument("--force", action="store_true", help="replace an UNLABELLED golden set")
    ap.add_argument("--consistency", action="store_true", help="self-consistency run (2 x 50 FAST calls)")
    ap.add_argument("--agreement", action="store_true", help="agreement report from the owner's golden labels")
    args = ap.parse_args(argv)
    con = db.connect()
    db.init_db(con)
    try:
        if args.golden_sample:
            sel = create_golden_set(con, force=args.force)
            print(sel[["item_id", "stratum", "row_group", "lang_detected", "service_category", "repeat_signal",
                       "experience_valence", "happy_no_repeat", "chars"]].to_string(index=False))
            print("by source:", sel["row_group"].value_counts().to_dict(), "| hinglish:", int(sel["hinglish"].sum()),
                  "| happy_no_repeat:", int(sel["happy_no_repeat"].sum()))
        if args.consistency:
            from engine.collectors.base import set_source_meta
            from engine.config import get_config, get_env
            from engine.llm import BudgetGuard, RunLogger, UsageStats

            cfg, env = get_config(), get_env()
            BudgetGuard.run_limit(CONSISTENCY_CAP_USD)
            with RunLogger(con, "m8_consistency") as run:
                c = run_consistency(con, cfg, env)
                a, b = c.pop("_stats")
                tot = UsageStats()
                for st in (a, b):
                    tot.llm_calls += st.llm_calls
                    tot.input_tokens += st.input_tokens
                    tot.output_tokens += st.output_tokens
                    tot.cost_usd += st.cost_usd or 0
                run.client = type("H", (), {"stats": tot})()
                run.counts = {"items": c["n_items"], "errors": len(c["errors"])}
            BudgetGuard.run_limit(None)
            set_source_meta(con, "m8", "consistency", c)
            print(consistency_markdown(c))
        if args.agreement:
            from engine.collectors.base import set_source_meta
            ag = agreement(con)
            set_source_meta(con, "m8", "agreement", ag)
            print(agreement_markdown(ag))
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
