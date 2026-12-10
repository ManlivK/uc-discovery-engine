"""Milestone 5: inductive themes (spec Section 10a). LOCAL-ONLY pipeline.

Embeddings (sentence-transformers), UMAP, HDBSCAN and BERTopic are imported lazily inside the functions that need
them; they are listed in requirements-pipeline.txt, NOT in the app's requirements. Results are stored in DuckDB
(`themes`, `item_themes`), which is all the deployed app reads.

themes-v1 clustered verified evidence quotes; romanized Hinglish quotes then grouped by LANGUAGE (A00, C02).
themes-v2 (owner decision 2026-12-04) clusters every item on its English labelling RATIONALE (one reason-focused space
for all languages). Verbatim customer quotes are still what the namer sees and what is displayed and cited.

Passes (owner-approved 2026-12-04):
  A  reason-bearing items: any non-repeat code or a non-repeat signal           -> named by Haiku 5.5
  B  items labelled other_emergent (candidate new codes)                         -> named by Sonnet 5.5
  C  items with at least one nothing_went_wrong code (kept apart so Play failure
     items cannot bury them)                                                     -> named by Sonnet 5.5
Naming runs under a $0.50 budget-guard run cap.

CLI:
  python -m engine.themes --run            # embed, cluster, name, store, write exports/themes_review_v1.md
  python -m engine.themes --report         # rewrite the report from stored results
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Literal

import duckdb
import numpy as np
import pandas as pd
from pydantic import BaseModel, Field

from engine.collectors.base import utcnow
from engine.config import AppConfig
from engine.label import DRIVER_GROUPS, Codebook, load_codebook

THEME_VERSION = "themes-v3"      # FROZEN after the v3 run (owner stopping rule 2026-12-04)
THEMES_FROZEN = True               # no further re-clustering: only accept / merge / rename / reject
OVERSIZE_SHARE = 0.25              # a theme larger than this share of its pass is leaf-split once
EMBED_FIELD = "rationale"          # themes-v1 used "evidence_quote"
NAME_PROMPT_VERSION = "theme-name-v1"
EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
SEED = 42
SINGLE_SOURCE_SHARE = 0.80
NAMING_CAP_USD = 0.50
N_REPRESENTATIVE = 12
REPEAT_NEGATIVE_SIGNALS = ("did_not_repeat", "will_not_repeat", "switched_to_alternative", "one_time_need")

PASSES = {
    "A": {"title": "Reasons (failure, fulfilment, price and other non-repeat signals)", "min_cluster_size": 20,
          "min_samples": 5, "tier": "fast"},
    "B": {"title": "other_emergent (candidate new codes)", "min_cluster_size": 6, "min_samples": 3, "tier": "smart"},
    "C": {"title": "nothing_went_wrong", "min_cluster_size": 8, "min_samples": 3, "tier": "smart"},
}


# ----------------------------------------------------------------------------- corpus


def counted_labels(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    df = con.execute(
        """SELECT i.item_id, i.source, i.query_set, i.text_clean, i.label_model, l.evidence_quote, l.quote_status,
                  l.non_repeat_drivers, l.repeat_signal, l.experience_valence, l.rationale
           FROM items i JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
           WHERE i.label_sample IS NOT NULL AND i.drop_reason IS NULL""").df()
    df["nr"] = df["non_repeat_drivers"].map(lambda v: list(v) if v is not None else [])
    return df


def pass_corpus(df: pd.DataFrame, cb: Codebook, pass_id: str, embed_field: str = EMBED_FIELD) -> pd.DataFrame:
    nww = set(cb.driver_groups()["nothing_went_wrong"])
    if pass_id == "A":
        mask = df["nr"].map(bool) | df["repeat_signal"].isin(REPEAT_NEGATIVE_SIGNALS)
    elif pass_id == "B":
        mask = df["nr"].map(lambda v: "other_emergent" in v)
    elif pass_id == "C":
        mask = df["nr"].map(lambda v: bool(set(v) & nww))
    else:
        raise ValueError(pass_id)
    out = df[mask].copy()
    use_quote = (out["quote_status"] == "verified") & out["evidence_quote"].fillna("").str.strip().ne("")
    # display / citation text: always the customer's verbatim words
    out["display_text"] = np.where(use_quote, out["evidence_quote"], out["text_clean"].fillna("").str.slice(0, 400))
    if embed_field == "rationale":
        has = out["rationale"].fillna("").str.strip().ne("")
        out["embedded_text"] = np.where(has, out["rationale"].fillna("").map(strip_boilerplate), out["display_text"])
        out["text_kind"] = np.where(has, "rationale", "quote_fallback")
    else:
        out["embedded_text"] = out["display_text"]
        out["text_kind"] = np.where(use_quote, "evidence_quote", "full_text_fallback")
    return out.reset_index(drop=True)


_BOILER_SUBJECT = re.compile(
    r"\b(?:the|a|this|one|another)\s+(?:self-described\s+)?(?:reviewer|commenter|viewer|poster|author|creator|user|"
    r"customer|person|writer)s?(?:'s)?\s+(?:also\s+|only\s+|clearly\s+)?"
    r"(?:says|said|calls|describes|reports|notes|complains|praises|asks|finds|objects|mentions|suggests|claims|states|"
    r"feels|recommends|warns|explains|wants|tells|thinks|gives|rates|is|was|has|had|seems|appears|expresses|criticises|"
    r"criticizes|questions|alleges|vents|shares)?\b(?:\s+(?:that|to|about))?", re.I)
_BOILER_WORDS = re.compile(r"\b(?:reviewer|reviewers|commenter|commenters|viewer|viewers|poster)(?:'s)?\b", re.I)
_SNAKE = re.compile(r"\b[a-z]+(?:_[a-z]+)+\b")
KEYWORD_STOPWORDS = {"reviewer", "reviewers", "commenter", "commenters", "viewer", "viewers", "poster", "says", "said",
                     "calls", "describes", "reports", "notes", "complains", "praises", "asks", "finds", "objects",
                     "mentions", "suggests", "claims", "states", "otheremergent", "uc", "ucs", "urban", "company",
                     "customer", "customers", "code", "inferred", "implying", "specific", "unspecified"}


def strip_boilerplate(text: str) -> str:
    """Remove the rationale template ('The reviewer says ...') and codebook code names before embedding, so generic
    app complaints are not pulled together by shared wording (themes-v2 catch-all, 2026-12-04)."""
    t = _SNAKE.sub(" ", text or "")
    t = _BOILER_SUBJECT.sub(" ", t)
    t = _BOILER_WORDS.sub(" ", t)
    return re.sub(r"\s+", " ", t).strip(" ,.;:") or (text or "")


# ----------------------------------------------------------------------------- embeddings (local)


def embed(texts: list[str], cache_path: Path, model_name: str = EMBED_MODEL) -> np.ndarray:
    """L2-normalised sentence embeddings, cached on disk by sha256(model|text)."""
    keys = [hashlib.sha256(f"{model_name}\x1f{t}".encode("utf-8")).hexdigest() for t in texts]
    cache: dict[str, np.ndarray] = {}
    if cache_path.exists():
        c = pd.read_parquet(cache_path)
        cache = dict(zip(c["key"], c["vector"].map(np.asarray)))
    missing = [i for i, k in enumerate(keys) if k not in cache]
    if missing:
        from sentence_transformers import SentenceTransformer  # local-only dependency

        model = SentenceTransformer(model_name, device="cpu")
        vecs = model.encode([texts[i] for i in missing], batch_size=64, show_progress_bar=False,
                            normalize_embeddings=True)
        for i, v in zip(missing, vecs):
            cache[keys[i]] = np.asarray(v, dtype=np.float32)
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({"key": list(cache), "vector": [v.tolist() for v in cache.values()]}).to_parquet(cache_path)
    return np.vstack([cache[k] for k in keys])


# ----------------------------------------------------------------------------- clustering (local)


def cluster(docs: list[str], emb: np.ndarray, min_cluster_size: int, min_samples: int, seed: int = SEED,
            selection: str = "eom", split_oversized: bool = True):
    """UMAP -> HDBSCAN -> c-TF-IDF keywords (BERTopic). Any topic larger than OVERSIZE_SHARE of the pass is re-clustered
    once with leaf selection (its leftover points become unclustered). Returns (topics, probs, keywords, params)."""
    from bertopic import BERTopic                      # local-only dependencies
    from hdbscan import HDBSCAN
    from sklearn.feature_extraction.text import CountVectorizer
    from umap import UMAP

    n = len(docs)
    params = {"umap": {"n_neighbors": int(min(15, max(2, n - 1))), "n_components": 5, "min_dist": 0.0,
                       "metric": "cosine", "random_state": seed},
              "hdbscan": {"min_cluster_size": min_cluster_size, "min_samples": min_samples,
                          "metric": "euclidean", "cluster_selection_method": selection},
              "vectorizer": {"stop_words": "english + KEYWORD_STOPWORDS", "ngram_range": [1, 2], "min_df": 2},
              "oversize_share": OVERSIZE_SHARE}
    umap_model = UMAP(**params["umap"], low_memory=True)
    hdb = HDBSCAN(**params["hdbscan"], prediction_data=True)
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

    vec = CountVectorizer(stop_words=sorted(ENGLISH_STOP_WORDS | KEYWORD_STOPWORDS), ngram_range=(1, 2), min_df=2)
    tm = BERTopic(umap_model=umap_model, hdbscan_model=hdb, vectorizer_model=vec, calculate_probabilities=False)
    topics, probs = tm.fit_transform(docs, emb)
    keywords = {t: [w for w, _ in (tm.get_topic(t) or [])][:10] for t in set(topics) if t != -1}
    probs = np.asarray(probs, dtype=float) if probs is not None else np.ones(n)
    topics = np.asarray(topics)
    if split_oversized:
        splits = []
        next_id = (topics.max() + 1) if len(topics) else 0
        for t in sorted(set(topics.tolist()) - {-1}):
            idx = np.where(topics == t)[0]
            if len(idx) > OVERSIZE_SHARE * n and len(idx) > 2 * min_cluster_size:
                try:
                    sub_t, _, sub_kw, _ = cluster([docs[i] for i in idx], emb[idx], min_cluster_size, min_samples,
                                                  seed, selection="leaf", split_oversized=False)
                except ValueError as e:          # e.g. too few documents for the keyword vectoriser
                    splits.append({"topic": int(t), "size": int(len(idx)), "skipped": str(e)[:120]})
                    continue
                if len(set(sub_t.tolist()) - {-1}) < 2:   # leaf found no real split: keep the theme as it is
                    splits.append({"topic": int(t), "size": int(len(idx)), "into": 1, "kept": True})
                    continue
                topics[idx] = -1
                del keywords[t]
                for st in sorted(set(sub_t.tolist()) - {-1}):
                    topics[idx[sub_t == st]] = next_id
                    keywords[next_id] = sub_kw.get(st, [])
                    next_id += 1
                splits.append({"topic": int(t), "size": int(len(idx)), "into": int(len(set(sub_t.tolist()) - {-1})),
                               "left_unclustered": int((sub_t == -1).sum())})
        params["oversize_splits"] = splits
        # renumber 0..k-1 by size so ids stay readable
        sizes = sorted(((int((topics == t).sum()), t) for t in set(topics.tolist()) - {-1}), reverse=True)
        remap = {t: i for i, (_, t) in enumerate(sizes)}
        topics = np.array([remap.get(t, -1) if t != -1 else -1 for t in topics])
        keywords = {remap[t]: kw for t, kw in keywords.items() if t in remap}
    return topics, probs, keywords, params


def representatives(idx: np.ndarray, emb: np.ndarray, sources: list[str], k: int = N_REPRESENTATIVE) -> list[int]:
    """Members closest to the cluster centroid, round-robin across sources so one source cannot fill the list."""
    centroid = emb[idx].mean(axis=0)
    centroid /= np.linalg.norm(centroid) or 1.0
    order = idx[np.argsort(-(emb[idx] @ centroid))]
    by_src: dict[str, list[int]] = {}
    for i in order:
        by_src.setdefault(sources[i], []).append(int(i))
    out: list[int] = []
    while len(out) < min(k, len(order)):
        for s in sorted(by_src, key=lambda s: -len(by_src[s])):
            if by_src[s] and len(out) < k:
                out.append(by_src[s].pop(0))
    return out


# ----------------------------------------------------------------------------- naming (LLM)


class ThemeName(BaseModel):
    label: str = Field(max_length=80)
    description: str = Field(max_length=400)
    closest_codes: list[str] = Field(default_factory=list)
    driver_group: Literal["experience_failure", "fulfilment_failure", "nothing_went_wrong", "price", "other",
                          "out_of_scope", "new"]
    is_new: bool
    suggested_code: str | None = None
    example_refs: list[str] = Field(default_factory=list)   # "Q1".."Q12": 3-5 of the quotes provided


def naming_system(cb: Codebook) -> str:
    def block(codes: dict) -> str:
        return "\n".join(f"- {c} [{v.get('driver_group', '')}]: {v['definition']}" for c, v in codes.items())

    return f"""You name clusters of customer quotes for research on why Urban Company (UC) customers in India do or \
do not book again within 90 days. Quotes may be English, Hindi or Hinglish; [NAME]-style tokens are redacted data.

Reply with ONE JSON object with exactly these keys:
{{"label": "<short theme name, max 8 words>",
 "description": "<2 sentences: what customers say and why it matters for booking again>",
 "closest_codes": ["<0-4 existing codebook codes that this theme overlaps>"],
 "driver_group": "experience_failure"|"fulfilment_failure"|"nothing_went_wrong"|"price"|"other"|"out_of_scope"|"new",
 "is_new": true|false,
 "suggested_code": "<snake_case code name if is_new, else null>",
 "example_refs": ["<3-5 quote references from the list, e.g. Q2>"]}}

Rules:
- Name the shared REASON or situation in the quotes, not the service category, unless the category is the point.
- is_new = true only if no existing code below covers the theme well; then propose suggested_code and use \
driver_group "new" only if none of the five groups fits.
- closest_codes must come from the codebook lists below. example_refs must be references from the provided list \
that best illustrate the theme. Use only what the quotes say.

Non-repeat codes [driver_group]:
{block(cb.non_repeat)}

Repeat codes:
{block(cb.repeat)}

Context codes:
{block(cb.context)}"""


def naming_user(pass_id: str, keywords: list[str], code_mix: dict, source_mix: dict, quotes: list[tuple[str, str, str]]) -> str:
    qs = "\n".join(f"{ref} ({src}): {text}" for ref, src, text in quotes)
    return (f"Pass: {PASSES[pass_id]['title']}\nCluster keywords (c-TF-IDF): {', '.join(keywords)}\n"
            f"Labelled codes among members (count): {json.dumps(code_mix)}\nMembers by source: {json.dumps(source_mix)}\n"
            f"Quotes:\n{qs}")


def make_name_validator(cb: Codebook, refs: set[str]):
    allowed = set(cb.non_repeat) | set(cb.repeat) | set(cb.context)

    def check(r: ThemeName) -> str | None:
        p = []
        bad = [c for c in r.closest_codes if c not in allowed]
        if bad:
            p.append(f"closest_codes not in codebook: {bad}")
        badref = [x for x in r.example_refs if x not in refs]
        if badref:
            p.append(f"example_refs not in the provided list: {badref}")
        if not 3 <= len(set(r.example_refs)) <= 5:
            p.append("example_refs must list 3-5 distinct references")
        if r.is_new and not (r.suggested_code and re.fullmatch(r"[a-z][a-z0-9_]{2,60}", r.suggested_code)):
            p.append("is_new themes need a snake_case suggested_code")
        return "; ".join(p) or None

    return check


# ----------------------------------------------------------------------------- run one pass


def run_pass(con: duckdb.DuckDBPyConnection, cfg: AppConfig, env, cb: Codebook, corpus: pd.DataFrame, pass_id: str,
             emb: np.ndarray, *, provider=None, cluster_fn=cluster) -> dict:
    from engine.llm import LLMClient, LLMError

    spec = PASSES[pass_id]
    docs = corpus["embedded_text"].tolist()
    display = corpus["display_text"].tolist() if "display_text" in corpus else docs
    topics, probs, keywords, params = cluster_fn(docs, emb, spec["min_cluster_size"], spec["min_samples"])
    params["embedded_text"] = EMBED_FIELD
    sources = corpus["source"].tolist()
    model = env.llm_model_fast if spec["tier"] == "fast" else env.llm_model_smart
    system = naming_system(cb)
    cluster_ids = sorted(t for t in set(topics.tolist()) if t != -1)
    jobs = []
    for t in cluster_ids:
        idx = np.where(topics == t)[0]
        reps = representatives(idx, emb, sources)
        quotes = [(f"Q{j + 1}", sources[i], display[i]) for j, i in enumerate(reps)]   # verbatim customer words
        members = corpus.iloc[idx]
        code_mix = dict(Counter(c for v in members["nr"] for c in v).most_common(8))
        source_mix = dict(Counter(members["source"]).most_common())
        jobs.append({"topic": t, "idx": idx, "reps": reps, "quotes": quotes, "code_mix": code_mix,
                     "source_mix": source_mix, "keywords": keywords.get(t, [])})

    def name(job):
        client = LLMClient(con.cursor(), provider=provider, env=env, config=cfg)
        refmap = {q[0]: corpus.iloc[i]["item_id"] for q, i in zip(job["quotes"], job["reps"])}
        try:
            res = client.complete_json(
                schema=ThemeName, system=system,
                user=naming_user(pass_id, job["keywords"], job["code_mix"], job["source_mix"], job["quotes"]),
                task=f"theme_name_{pass_id}", prompt_version=NAME_PROMPT_VERSION, model=model, max_tokens=4000,
                cache_system=True, validate=make_name_validator(cb, set(refmap)))
            return job, res, refmap, client.stats, None
        except LLMError as e:
            return job, None, refmap, client.stats, f"{type(e).__name__}: {str(e)[:200]}"

    results, stats_list = [], []
    with ThreadPoolExecutor(max_workers=4) as ex:
        for job, res, refmap, st, err in ex.map(name, jobs):
            results.append((job, res, refmap, err))
            stats_list.append(st)

    # store (replace this pass's previous version)
    con.execute("DELETE FROM item_themes WHERE pass = ? AND theme_version = ?", [pass_id, THEME_VERSION])
    con.execute("DELETE FROM themes WHERE pass = ? AND theme_version = ?", [pass_id, THEME_VERSION])
    now = utcnow()
    errors = []
    for job, res, refmap, err in results:
        tid = (f"{pass_id}{job['topic']:02d}" if THEME_VERSION == "themes-v1"
               else f"{THEME_VERSION.split('-')[-1]}:{pass_id}{job['topic']:02d}")   # e.g. v2:A00
        n_by_src = dict(Counter(sources[i] for i in job["idx"]))
        n = len(job["idx"])
        dom_src, dom_n = max(n_by_src.items(), key=lambda kv: kv[1])
        nodes = sorted({nd for c in (res.closest_codes if res else []) for nd in cb.code_info(c).get("nodes", [])})
        if err:
            errors.append(f"{tid}: {err}")
        con.execute(
            """INSERT INTO themes (theme_id, label, description, closest_codes, is_new, status, merged_into, metric_nodes,
                   prompt_version, created_at, pass, theme_version, driver_group, keywords, suggested_code, n_items,
                   n_by_source_json, example_item_ids, code_mix_json, dominant_source, dominant_share,
                   single_source_flag, model, params_json, label_original)
               VALUES (?, ?, ?, ?, ?, 'proposed', NULL, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            [tid, res.label if res else f"(unnamed {tid})", res.description if res else err,
             res.closest_codes if res else [], res.is_new if res else None, nodes, NAME_PROMPT_VERSION, now,
             pass_id, THEME_VERSION, res.driver_group if res else None, job["keywords"],
             res.suggested_code if res else None, n, json.dumps(n_by_src),
             [refmap[r] for r in dict.fromkeys(res.example_refs)] if res else [],
             json.dumps(job["code_mix"]), dom_src, dom_n / n, dom_n / n > SINGLE_SOURCE_SHARE, model,
             json.dumps(params), res.label if res else None])
        rows = pd.DataFrame({"item_id": corpus.iloc[job["idx"]]["item_id"].values, "theme_id": tid,
                             "probability": probs[job["idx"]] if probs.ndim == 1 else 1.0, "pass": pass_id,
                             "theme_version": THEME_VERSION,
                             "embedded_text": corpus.iloc[job["idx"]]["text_kind"].values})
        it_df = rows  # noqa: F841 (DuckDB replacement scan)
        con.execute("INSERT OR REPLACE INTO item_themes (item_id, theme_id, probability, pass, theme_version, "
                    "embedded_text) SELECT item_id, theme_id, probability, pass, theme_version, embedded_text "
                    "FROM it_df").fetchall()
    cost = None if any(s.cost_usd is None for s in stats_list) else sum(s.cost_usd for s in stats_list)
    return {"pass": pass_id, "items": len(corpus), "clusters": len(cluster_ids),
            "unclustered": int((topics == -1).sum()), "model": model, "cost_usd": cost, "errors": errors,
            "text_kinds": dict(Counter(corpus["text_kind"])),
            "corpus_by_source": dict(Counter(corpus["source"])),
            "unclustered_by_source": dict(Counter(np.array(sources)[topics == -1].tolist())),
            "llm_calls": sum(s.llm_calls for s in stats_list)}


# ----------------------------------------------------------------------------- review queue


REVIEW_ACTIONS = ("accept", "rename", "merge", "reject")


def review_theme(con: duckdb.DuckDBPyConnection, theme_id: str, action: str, *, new_label: str | None = None,
                 merge_into: str | None = None, note: str = "") -> None:
    """Owner review action; every action is written to corrections_log."""
    from engine.corrections import log_correction

    if action not in REVIEW_ACTIONS:
        raise ValueError(f"action must be one of {REVIEW_ACTIONS}")
    row = con.execute("SELECT label, status FROM themes WHERE theme_id = ?", [theme_id]).fetchone()
    if not row:
        raise ValueError(f"unknown theme {theme_id}")
    label = row[0]
    if action == "rename":
        if not new_label:
            raise ValueError("rename needs new_label")
        con.execute("UPDATE themes SET label = ?, status = 'accepted' WHERE theme_id = ?", [new_label, theme_id])
        change = f"renamed to '{new_label}' (accepted)"
    elif action == "merge":
        if not merge_into or not con.execute("SELECT 1 FROM themes WHERE theme_id = ?", [merge_into]).fetchone():
            raise ValueError("merge needs an existing merge_into theme")
        con.execute("UPDATE themes SET status = 'merged', merged_into = ? WHERE theme_id = ?", [merge_into, theme_id])
        change = f"merged into {merge_into}"
    else:
        con.execute("UPDATE themes SET status = ? WHERE theme_id = ?",
                    ["accepted" if action == "accept" else "rejected", theme_id])
        change = "accepted" if action == "accept" else "rejected"
    log_correction(con, category=f"theme_{action}", target_type="theme", target_id=theme_id,
                   ai_output=f"proposed theme '{label}'", human_change=change, reason=note or "owner theme review",
                   impact="theme status updated")


def set_theme_code(con: duckdb.DuckDBPyConnection, theme_id: str, *, code: str | None, driver_group: str | None,
                   note: str = "") -> None:
    """Owner maps a theme to a codebook code and/or driver group (logged)."""
    from engine.corrections import log_correction

    row = con.execute("SELECT label, driver_group, assigned_code FROM themes WHERE theme_id = ?", [theme_id]).fetchone()
    if not row:
        raise ValueError(f"unknown theme {theme_id}")
    if code is not None:
        cb = load_codebook()
        if code not in cb.non_repeat and code not in cb.context and code not in cb.repeat:
            raise ValueError(f"{code} is not in the codebook")
    con.execute("UPDATE themes SET assigned_code = COALESCE(?, assigned_code), driver_group = COALESCE(?, driver_group) "
                "WHERE theme_id = ?", [code, driver_group, theme_id])
    log_correction(con, category="theme_code", target_type="theme", target_id=theme_id,
                   ai_output=f"theme '{row[0]}' driver_group={row[1]} code={row[2]}",
                   human_change=f"assigned code={code or row[2]} driver_group={driver_group or row[1]}",
                   reason=note or "owner theme review", impact="theme mapped to codebook")


def effective_theme_map(con: duckdb.DuckDBPyConnection, version: str = THEME_VERSION) -> dict[str, str | None]:
    """theme_id -> the theme it counts under (follows merged_into chains); None for rejected themes."""
    rows = con.execute("SELECT theme_id, status, merged_into FROM themes WHERE theme_version = ?", [version]).fetchall()
    info = {t: (s, m) for t, s, m in rows}

    def resolve(t: str, seen: set) -> str | None:
        s, m = info.get(t, ("rejected", None))
        if s == "rejected" or t in seen:
            return None
        if s == "merged" and m:
            return resolve(m, seen | {t})
        return t

    return {t: resolve(t, set()) for t in info}


def effective_item_themes(con: duckdb.DuckDBPyConnection, version: str = THEME_VERSION) -> pd.DataFrame:
    """Item -> effective theme (merges applied, rejected themes dropped)."""
    m = effective_theme_map(con, version)
    df = con.execute("SELECT item_id, theme_id, pass FROM item_themes WHERE theme_version = ?", [version]).df()
    df["effective_theme"] = df["theme_id"].map(m)
    return df.dropna(subset=["effective_theme"]).drop_duplicates(["item_id", "effective_theme"])


# ----------------------------------------------------------------------------- report


def label_sample_sizes(con: duckdb.DuckDBPyConnection) -> dict:
    return dict(con.execute("""SELECT source, COUNT(*) FROM items WHERE label_sample IS NOT NULL
                               AND drop_reason IS NULL GROUP BY 1""").fetchall())


def report(con: duckdb.DuckDBPyConnection, run_info: dict | None = None, version: str = THEME_VERSION) -> str:
    themes = con.execute("SELECT * FROM themes WHERE theme_version = ? ORDER BY pass, n_items DESC",
                         [version]).df()
    samples = label_sample_sizes(con)
    L = [f"# Milestone 5 theme review ({version})\n",
         f"Clustered locally on each item's {'English labelling rationale' if version != 'themes-v1' else 'verified evidence quote'}; "
         "quotes shown are the customers' verbatim, verified words. Counts are labelled items in each "
         "pass; **label sample sizes** per source: " + ", ".join(f"{s} {n:,}" for s, n in sorted(samples.items())) +
         " (Play is a 2,500-item sample of 4,930). ⚠ = one source is more than 80% of a theme's members.\n"]
    if run_info:
        L.append("| pass | items | clusters | unclustered | naming model | LLM calls | cost | text used |")
        L.append("|---|---|---|---|---|---|---|---|")
        for p in run_info.values():
            cost = "unknown" if p["cost_usd"] is None else f"${p['cost_usd']:.4f}"
            L.append(f"| {p['pass']} | {p['items']} {p['corpus_by_source']} | {p['clusters']} | {p['unclustered']} "
                     f"{p['unclustered_by_source']} | {p['model']} | {p['llm_calls']} | {cost} | {p['text_kinds']} |")
        L.append("")
    for pass_id, spec in PASSES.items():
        t = themes[themes["pass"] == pass_id]
        if t.empty:
            continue
        srcs = sorted({s for j in t["n_by_source_json"] for s in json.loads(j)})
        L.append(f"## Pass {pass_id}: {spec['title']}\n")
        L.append("| theme | label | driver group | " + " | ".join(srcs) + " | ALL | new? | suggested code | keywords |")
        L.append("|---|---|---|" + "---|" * len(srcs) + "---|---|---|---|")
        for r in t.itertuples():
            nb = json.loads(r.n_by_source_json)
            flag = " ⚠" if r.single_source_flag else ""
            L.append(f"| {r.theme_id}{flag} | {r.label} | {r.driver_group} | " + " | ".join(str(nb.get(s, 0)) for s in srcs)
                     + f" | {r.n_items} | {'yes' if r.is_new else 'no'} | {r.suggested_code if isinstance(r.suggested_code, str) else ''} | "
                     f"{', '.join(list(r.keywords)[:6])} |")
        L.append("")
        for r in t.itertuples():
            L.append(f"### {r.theme_id} {r.label}{' ⚠ ' + r.dominant_source + f' {r.dominant_share:.0%}' if r.single_source_flag else ''}")
            L.append(f"{r.description}  \nCloses codes: {list(r.closest_codes)} · nodes {list(r.metric_nodes)} · "
                     f"code mix {r.code_mix_json}")
            ids = list(r.example_item_ids)
            if ids:
                qs = con.execute(
                    """SELECT i.item_id, i.source, l.evidence_quote, l.quote_status FROM items i
                       JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
                       WHERE i.item_id IN (SELECT UNNEST(?))""", [ids]).fetchall()
                for iid, src, q, qs_ in qs:
                    L.append(f"- `{iid[:8]}` ({src}, quote {qs_}): \"{q}\"")
            L.append("")
    return "\n".join(L)


HYPOTHESES = {   # interview hypotheses (owner, 2026-12-04) -> codebook evidence
    "H1": ("own local network", {"non_repeat": {"built_own_local_network", "went_to_local_provider",
                                               "has_regular_help_or_own_vendor"}}),
    "H2": ("one category only", {"non_repeat": {"category_narrowing"}}),
    "H3": ("same pro off-app", {"non_repeat": {"contacted_same_pro_directly"}}),
    "H4": ("small jobs", {"non_repeat": {"small_job_below_minimum"}}),
    "H5": ("didn't think of UC / unclear when due", {"non_repeat": {"did_not_think_of_uc_for_next_need",
                                                                   "unclear_when_service_is_due",
                                                                   "no_reminder_or_prompt"}}),
    "H6": ("failed first try in a new category", {"non_repeat": {"failed_cross_category_trial"}}),
    "H7": ("life event", {"context": {"life_event_trigger"}}),
    "H8": ("returners: same pro / many categories", {"repeat": {"trusted_or_same_pro", "one_app_many_categories"},
                                                    "non_repeat": {"wants_same_or_chosen_professional"}}),
}
HYPOTHESIS_MIN_SHARE = 0.15


def hypothesis_map(con: duckdb.DuckDBPyConnection, theme_id: str, closest: list[str]) -> list[tuple[str, float]]:
    """Hypotheses a theme supports: >= 15% of its members carry a hypothesis code, or the namer's closest codes do."""
    rows = con.execute(
        """SELECT l.non_repeat_drivers, l.repeat_drivers, l.context_codes FROM item_themes t
           JOIN items i ON i.item_id = t.item_id
           JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model WHERE t.theme_id = ?""", [theme_id]).fetchall()
    n = len(rows) or 1
    out = []
    for h, (_, spec) in HYPOTHESES.items():
        k = sum(1 for nr, rp, cx in rows if (set(nr or []) & spec.get("non_repeat", set()))
                or (set(rp or []) & spec.get("repeat", set())) or (set(cx or []) & spec.get("context", set())))
        by_name = bool(set(closest) & (spec.get("non_repeat", set()) | spec.get("repeat", set()) | spec.get("context", set())))
        if k / n >= HYPOTHESIS_MIN_SHARE or by_name:
            out.append((h, k / n))
    return out


def final_table(con: duckdb.DuckDBPyConnection, version: str = THEME_VERSION, n_quotes: int = 3) -> str:
    themes = con.execute("SELECT * FROM themes WHERE theme_version = ? ORDER BY pass, n_items DESC", [version]).df()
    samples = label_sample_sizes(con)
    order = ["C", "A", "B"]
    L = [f"# Final theme set ({version}, frozen)\n",
         "Clustered locally on each item's English labelling rationale (boilerplate stripped); quotes are the customers' "
         "verbatim, verified evidence quotes. **Label sample sizes**: " + ", ".join(f"{s} {n:,}" for s, n in sorted(samples.items()))
         + " (Play = 2,500 of 4,930). ⚠ = one source > 80% of members. Hypotheses: " +
         "; ".join(f"{h} {name}" for h, (name, _) in HYPOTHESES.items()) + f" (mapped when >= {HYPOTHESIS_MIN_SHARE:.0%} "
         "of members carry a matching code, or the theme's closest codes include one).\n"]
    for p in order:
        t = themes[themes["pass"] == p]
        if t.empty:
            continue
        srcs = ["play", "appstore", "youtube", "reddit", "trustpilot"]
        L.append(f"## Pass {p}: {PASSES[p]['title']}\n")
        L.append("| theme | label | driver group | " + " | ".join(srcs) + " | ALL | hypotheses | new? |")
        L.append("|---|---|---|" + "---|" * len(srcs) + "---|---|---|")
        details = []
        for r in t.itertuples():
            nb = json.loads(r.n_by_source_json)
            hyp = hypothesis_map(con, r.theme_id, list(r.closest_codes))
            hyp_s = ", ".join(f"{h} ({sh:.0%})" if sh >= HYPOTHESIS_MIN_SHARE else f"{h} (named)" for h, sh in hyp)
            flag = " ⚠" if r.single_source_flag else ""
            L.append(f"| {r.theme_id}{flag} | {r.label} | {r.driver_group} | " + " | ".join(str(nb.get(s, 0)) for s in srcs)
                     + f" | {r.n_items} | {hyp_s} | {'yes: ' + r.suggested_code if r.is_new and isinstance(r.suggested_code, str) else ''} |")
            ids = list(r.example_item_ids)
            q = con.execute("""SELECT i.item_id, i.source, l.evidence_quote FROM items i
                               JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
                               WHERE i.item_id IN (SELECT UNNEST(?)) AND l.quote_status = 'verified'""", [ids]).fetchall()
            if len(q) < n_quotes:   # top up from other verified members
                q += con.execute("""SELECT i.item_id, i.source, l.evidence_quote FROM item_themes t JOIN items i USING (item_id)
                                    JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
                                    WHERE t.theme_id = ? AND l.quote_status = 'verified'
                                      AND i.item_id NOT IN (SELECT UNNEST(?)) ORDER BY t.probability DESC LIMIT ?""",
                                 [r.theme_id, ids, n_quotes - len(q)]).fetchall()
            details.append(f"**{r.theme_id} {r.label}** ({r.driver_group}; codes {list(r.closest_codes)})  \n" + r.description
                           + "\n" + "\n".join(f"- `{iid[:8]}` ({src}): \"{quote}\"" for iid, src, quote in q[:n_quotes]))
        L.append("")
        L.extend(d + "\n" for d in details)
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    from engine import db
    from engine.config import get_config, get_env
    from engine.llm import BudgetGuard, RunLogger

    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--passes", default="A,B,C")
    args = ap.parse_args(argv)
    cfg, env = get_config(), get_env()
    con = db.connect()
    db.init_db(con)
    out = cfg.resolve(cfg.paths.exports_dir) / f"themes_review_{THEME_VERSION}.md"
    try:
        cb = load_codebook()
        info = {}
        if args.run and THEMES_FROZEN and con.execute(
                "SELECT COUNT(*) FROM themes WHERE theme_version = ?", [THEME_VERSION]).fetchone()[0]:
            print(f"REFUSED: {THEME_VERSION} is frozen (owner stopping rule). Only accept/merge/rename/reject.")
            return 1
        if args.run:
            df = counted_labels(con)
            cache = cfg.resolve(cfg.paths.processed_dir) / "embeddings.parquet"
            spent = con.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM runs WHERE stage LIKE 'themes%'").fetchone()[0]
            BudgetGuard.run_limit(max(0.0, NAMING_CAP_USD - spent))   # Milestone 5 naming budget is $0.50 in total
            print(f"naming budget left for this run: ${max(0.0, NAMING_CAP_USD - spent):.3f}")
            for pass_id in args.passes.split(","):
                corpus = pass_corpus(df, cb, pass_id)
                t0 = time.time()
                emb = embed(corpus["embedded_text"].tolist(), cache)
                with RunLogger(con, f"themes_{pass_id}") as run:
                    res = run_pass(con, cfg, env, cb, corpus, pass_id, emb)
                    run.counts = {k: v for k, v in res.items() if k in ("items", "clusters", "unclustered", "llm_calls")}
                    run.client = type("H", (), {"stats": type("S", (), {
                        "llm_calls": res["llm_calls"], "cache_hits": 0, "input_tokens": 0, "output_tokens": 0,
                        "cost_usd": res["cost_usd"], "unpriced_models": set(), "large_prompts": []})()})()
                res["seconds"] = round(time.time() - t0)
                info[pass_id] = res
                print(json.dumps(res, default=str))
            BudgetGuard.run_limit(None)
        if args.run or args.report:
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(report(con, info or None), encoding="utf-8")
            print(f"wrote {out}")
            final = cfg.resolve(cfg.paths.exports_dir) / f"themes_final_{THEME_VERSION}.md"
            final.write_text(final_table(con), encoding="utf-8")
            print(f"wrote {final}")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
