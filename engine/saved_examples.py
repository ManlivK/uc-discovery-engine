"""Saved example answers for "Ask the reviews", shown when live AI is paused (spend cap reached).

Runs the same code paths as the live app (rag.ask / rag.classify) with the FAST model (Haiku) on 3 example questions
and 3 demo-written sample reviews, and writes data/saved_examples.json (committed; no visitor text). Records the cost
of every call so the per-question cost can be reported. Cap: $0.05.

    python -m engine.saved_examples
"""

from __future__ import annotations

import json
import sys

QUESTIONS = [
    "Why do happy customers not book again?",
    "What do people use instead of Urban Company?",
    "What do customers say about last-minute cancellations?",
]
CAP_USD = 0.05


def main() -> int:
    import duckdb

    from engine import db, rag
    from engine.config import get_config, get_env
    from engine.label import build_system_prompt, load_codebook, load_fewshots
    from engine.llm import BudgetGuard, RunLogger, UsageStats
    from engine.synthesis import CITE_RX

    from engine.demo_samples import SAMPLES

    cfg, env = get_config(), get_env()
    assert "haiku" in (env.llm_model_fast or "").lower(), "the public demo only uses Haiku"
    con = db.connect(cfg.duckdb_path, read_only=True)
    try:
        docs = rag.build_docs(con)
        themes = dict(con.execute("SELECT theme_id, label FROM themes WHERE status = 'accepted'").fetchall())
        cb = load_codebook()
        system = build_system_prompt(cb, load_fewshots(con, cb))
        tbc = rag.theme_by_code(con)
    finally:
        con.close()
    bm = rag.BM25(docs["search_text"].tolist())
    usage = duckdb.connect(":memory:")
    db.init_db(usage)
    out = {"model": env.llm_model_fast, "ask": [], "classify": []}
    BudgetGuard.run_limit(CAP_USD)
    log = db.connect(cfg.duckdb_path)
    try:
        with RunLogger(log, "saved_examples") as run:
            total = 0.0
            for q in QUESTIONS:
                a = rag.ask(q, docs=docs, bm=bm, cb=cb, themes=themes, usage=usage, cfg=cfg, env=env, session="saved")
                hits = a["hits"].set_index("id8")
                order = list(dict.fromkeys(CITE_RX.findall(a["answer"])))
                quotes = [{"n": n, "quote": str(hits.loc[x, "evidence_quote"]), "source": hits.loc[x, "row_group"],
                           "category": hits.loc[x, "service_category"]}
                          for n, x in enumerate(order, 1) if x in hits.index]
                out["ask"].append({"question": q, "answer": a["answer"], "stripped": len(a["stripped"]),
                                   "quotes": quotes, "read": len(hits), "cost": a["cost"]})
                total += a["cost"] or 0
                print(f"ask  ${a['cost']:.4f}  {q}")
            for name, text in list(SAMPLES.items())[:3]:
                c = rag.classify(text, system=system, cb=cb, theme_by_code=tbc, usage=usage, cfg=cfg, env=env,
                                 session="saved")
                out["classify"].append({"name": name, "text": text, "label": c["label"], "themes": c["themes"],
                                        "quote_verified": c["quote_verified"], "redacted_text": c["redacted_text"],
                                        "cost": c["cost"]})
                total += c["cost"] or 0
                print(f"cls  ${c['cost']:.4f}  {name}")
            run.counts = {"examples": 6}
            stats = UsageStats()
            stats.cost_usd, stats.llm_calls = total, 9
            run.client = type("H", (), {"stats": stats})()
    finally:
        BudgetGuard.run_limit(None)
        log.close()
    path = cfg.resolve("data/saved_examples.json")
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print(f"wrote {path}; total ${total:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
