"""Milestone 7: "Ask the corpus" (RAG chat) and the live classifier (spec Section 11). FAST model only.

Retrieval (owner decision 2026-12-04, option a; no embedding runtime in the app):
  1. Haiku rewrites the question into English keywords + codebook codes + theme / source / category filters.
  2. BM25 keyword search over each item's text, English labelling rationale, evidence quote, codes and theme labels
     (the English rationale makes Hinglish / Hindi items findable), boosted by matching codes and themes, filtered.
  3. Haiku answers from the retrieved items with [id8] citations; quotes and citations are checked in code and
     failing sentences are removed.
Live classifier: the Milestone 4 labelling prompt on pasted text (regex PII redaction first), the same quote check,
redo rule and node mapping; themes are assigned THROUGH CODES (a theme whose code the text receives).

Public mode: callers pass a `usage` connection (config public_mode.usage_db). Visitor text is never stored
(use_cache=False); only cost rows go to `public_usage`, which enforces public_mode.max_spend_usd.
"""

from __future__ import annotations

import math
import re
from collections import Counter

import duckdb
import pandas as pd
from pydantic import BaseModel, Field

from engine.collectors.base import utcnow

REWRITE_VERSION = "rag-rewrite-v1"
ANSWER_VERSION = "rag-answer-v1"
TOP_K = 12
PER_SOURCE_CAP = 5
ROW_GROUPS = ["play", "appstore", "youtube_brand", "youtube_non_brand", "reddit", "trustpilot"]
STOP = set("a an the and or of to in on for is are was were be been i my me we our you your it its this that with "
           "at by from as not no do does did have has had they them their what why how when who which".split())
TOKEN_RX = re.compile(r"[a-z0-9]+")


class BudgetCapReached(RuntimeError):
    pass


# ----------------------------------------------------------------------------- corpus + BM25


def tokens(text: str) -> list[str]:
    return [t for t in TOKEN_RX.findall((text or "").lower().replace("_", " ")) if t not in STOP and len(t) > 1]


def build_docs(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    df = con.execute(
        """SELECT i.item_id, i.source, i.query_set, i.text_clean, l.rationale, l.evidence_quote, l.quote_status,
                  l.service_category, l.non_repeat_drivers AS nr, l.repeat_drivers AS rp, l.context_codes AS cx,
                  l.experience_valence AS valence, l.repeat_signal
           FROM items i JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
           WHERE i.label_sample IS NOT NULL AND i.drop_reason IS NULL AND i.period = 'current'""").df()
    for c in ("nr", "rp", "cx"):
        df[c] = df[c].map(lambda v: [] if v is None else list(v))
    df["codes"] = df["nr"] + df["rp"] + df["cx"]
    df["row_group"] = [("youtube_non_brand" if q == "non_brand" else "youtube_brand") if s == "youtube" else s
                       for s, q in zip(df["source"], df["query_set"])]
    df["id8"] = df["item_id"].str[:8]
    try:
        from engine.themes import effective_item_themes
        th = dict(con.execute("SELECT theme_id, label FROM themes WHERE status = 'accepted'").fetchall())
        mem = effective_item_themes(con)
        by_item = mem.groupby("item_id")["effective_theme"].apply(lambda s: [t for t in s if t in th]).to_dict()
    except Exception:  # noqa: BLE001  (no themes yet)
        th, by_item = {}, {}
    df["themes"] = df["item_id"].map(lambda i: by_item.get(i, []))
    df["search_text"] = [" ".join([t or "", r or "", q or "", " ".join(c), " ".join(th.get(x, "") for x in tl)])
                         for t, r, q, c, tl in zip(df["text_clean"], df["rationale"], df["evidence_quote"], df["codes"],
                                                   df["themes"])]
    return df


class BM25:
    def __init__(self, docs: list[str], k1: float = 1.4, b: float = 0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(tokens(d)) for d in docs]
        self.len = [sum(c.values()) for c in self.tf]
        self.avg = (sum(self.len) / len(self.len)) if self.len else 1.0
        df = Counter(t for c in self.tf for t in c)
        n = len(docs)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def scores(self, query: list[str]) -> list[float]:
        q = [t for t in query if t in self.idf]
        out = []
        for tf, ln in zip(self.tf, self.len):
            s = 0.0
            for t in q:
                f = tf.get(t, 0)
                if f:
                    s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * ln / self.avg))
            out.append(s)
        return out


# ----------------------------------------------------------------------------- query rewrite


class QueryPlan(BaseModel):
    keywords: list[str] = Field(default_factory=list)
    codes: list[str] = Field(default_factory=list)
    themes: list[str] = Field(default_factory=list)
    sources: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)


def rewrite_system(cb, themes: dict[str, str]) -> str:
    codes = sorted(set(cb.non_repeat) | set(cb.repeat) | set(cb.context))
    return ("You turn a question about Urban Company customers' reviews into a search plan. Return JSON only: "
            '{"keywords": [...], "codes": [...], "themes": [...], "sources": [...], "categories": [...]}.\n'
            "- keywords: 3-10 English search words or short phrases (add common Hinglish words if useful).\n"
            "- codes: codebook codes that match the question (from this list only): " + ", ".join(codes) + "\n"
            "- themes: theme IDs that match (from this list only): "
            + "; ".join(f"{t}: {lab}" for t, lab in themes.items()) + "\n"
            "- sources: only if the question names one: " + ", ".join(ROW_GROUPS) + "\n"
            "- categories: only if the question names a service: " + ", ".join(cb.enums["service_category"]) + "\n"
            "Leave a list empty when nothing applies.")


def plan_validator(cb, themes: dict[str, str]):
    codes = set(cb.non_repeat) | set(cb.repeat) | set(cb.context)

    def check(p: QueryPlan) -> str | None:
        bad = ([c for c in p.codes if c not in codes] + [t for t in p.themes if t not in themes]
               + [s for s in p.sources if s not in ROW_GROUPS]
               + [c for c in p.categories if c not in cb.enums["service_category"]])
        return f"unknown values: {bad}" if bad else None
    return check


def retrieve(docs: pd.DataFrame, bm: BM25, plan: QueryPlan, question: str, k: int = TOP_K) -> pd.DataFrame:
    q = tokens(" ".join(plan.keywords) + " " + question + " " + " ".join(plan.codes))
    s = pd.Series(bm.scores(q), index=docs.index)
    codes, themes = set(plan.codes), set(plan.themes)
    s += docs["codes"].map(lambda c: 2.0 * len(codes & set(c)))
    s += docs["themes"].map(lambda t: 2.0 * len(themes & set(t)))
    mask = pd.Series(True, index=docs.index)
    if plan.sources:
        mask &= docs["row_group"].isin(plan.sources)
    if plan.categories:
        mask &= docs["service_category"].isin(plan.categories)
    if not (mask & (s > 0)).any():          # filters too narrow: fall back to unfiltered
        mask = pd.Series(True, index=docs.index)
    ranked = docs[mask & (s > 0)].assign(score=s[mask & (s > 0)]).sort_values("score", ascending=False)
    out = ranked.groupby("row_group", group_keys=False).head(PER_SOURCE_CAP).sort_values("score", ascending=False)
    return out.head(k)


# ----------------------------------------------------------------------------- answer

class ChatAnswer(BaseModel):
    answer: str


ANSWER_SYSTEM = """You answer a question about Urban Company (Indian home services) customers using ONLY the \
retrieved public reviews/comments given. At most 150 words. Cite item IDs in square brackets after each claim, e.g. \
[1a2b3c4d], only IDs from the list. Quote customers only by copying exact words from an item's quote or text inside \
double quotes. If the items do not answer the question, say so plainly. Note that these are a sample of public \
reviews (complaint-heavy), not all customers. Return JSON only: {"answer": "..."}"""


def answer_user(question: str, hits: pd.DataFrame) -> str:
    items = "\n".join(
        f"[{r.id8}] ({r.row_group}; {r.service_category}; codes: {', '.join(r.codes[:4]) or '-'}) quote: "
        f"\"{r.evidence_quote or ''}\" | text: {(r.text_clean or '')[:400]}" for r in hits.itertuples())
    return f"Question: {question}\n\nRetrieved items ({len(hits)}):\n{items}"


def answer_validator(ids: set[str]):
    from engine.synthesis import CITE_RX

    def check(a: ChatAnswer) -> str | None:
        bad = set(CITE_RX.findall(a.answer)) - ids
        return f"citations not in the list: {sorted(bad)}" if bad else None
    return check


# ----------------------------------------------------------------------------- public spend ledger


class PublicBudget:
    def __init__(self, usage: duckdb.DuckDBPyConnection, cap_usd: float):
        self.con, self.cap = usage, cap_usd

    def spent(self) -> float:
        return float(self.con.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM public_usage").fetchone()[0])

    def check(self) -> None:
        if self.spent() >= self.cap:
            raise BudgetCapReached(f"the demo's LLM budget (${self.cap:.2f}) is used up")

    def record(self, kind: str, session: str, model: str, cost: float) -> None:
        self.con.execute("INSERT INTO public_usage VALUES (?, ?, ?, ?, ?)", [utcnow(), kind, session, model, cost])


def open_usage_db(cfg) -> duckdb.DuckDBPyConnection:
    from engine import db

    path = cfg.resolve(cfg.public_mode.usage_db)
    path.parent.mkdir(parents=True, exist_ok=True)
    con = db.connect(path)
    db.init_db(con)
    return con


# ----------------------------------------------------------------------------- entry points


def ask(question: str, *, docs: pd.DataFrame, bm: BM25, cb, themes: dict[str, str], usage, cfg, env,
        budget: PublicBudget | None = None, session: str = "local", provider=None) -> dict:
    """One chat turn: 2 FAST calls (rewrite + answer). Returns answer, hits, plan, stripped sentences, cost."""
    from engine.llm import LLMClient
    from engine.synthesis import CITE_RX, verify_answer

    if budget:
        budget.check()
    client = LLMClient(usage, provider=provider, env=env, config=cfg)
    model = client.model_for(cfg.public_mode.chat_model_tier)
    plan = client.complete_json(schema=QueryPlan, system=rewrite_system(cb, themes), user=question[:1000],
                                task="rag_rewrite", prompt_version=REWRITE_VERSION, model=model, max_tokens=1500,
                                use_cache=False, cache_system=True, validate=plan_validator(cb, themes))
    hits = retrieve(docs, bm, plan, question)
    if hits.empty:
        ans, stripped = "No items in the corpus match this question.", []
    else:
        res = client.complete_json(schema=ChatAnswer, system=ANSWER_SYSTEM, user=answer_user(question[:1000], hits),
                                   task="rag_answer", prompt_version=ANSWER_VERSION, model=model, max_tokens=3000,
                                   use_cache=False, validate=answer_validator(set(hits["id8"])))
        texts = {r.id8: f"{r.text_clean or ''} {r.evidence_quote or ''}" for r in hits.itertuples()}
        ans, _, stripped = verify_answer(res.answer, texts, terms=' '.join(themes.values()))
        ans = ans or "The model's answer did not pass the quote/citation check, so it is not shown."
    if budget:
        budget.record("chat", session, model, client.stats.cost_usd)
    return {"answer": ans, "hits": hits, "plan": plan, "stripped": stripped, "cost": client.stats.cost_usd,
            "cited": sorted(set(CITE_RX.findall(ans)))}


def classify(text: str, *, system: str, cb, theme_by_code: dict[str, list[tuple[str, str]]], usage, cfg, env,
             budget: PublicBudget | None = None, session: str = "local", provider=None) -> dict:
    """Live classifier: full codebook extraction for pasted text (PII-redacted first), FAST model."""
    from engine.label import LabelResult, apply_rules, build_user, derive_nodes, make_validator, verify_quote
    from engine.llm import LLMClient
    from engine.pii import redact_regex

    if budget:
        budget.check()
    clean = redact_regex(text[:4000])
    client = LLMClient(usage, provider=provider, env=env, config=cfg)
    model = client.model_for(cfg.public_mode.chat_model_tier)
    res = client.complete_json(schema=LabelResult, system=system, user=build_user("pasted", None, None, None, clean),
                               task="live_classify", prompt_version=cb.prompt_version, model=model, max_tokens=8000,
                               use_cache=False, cache_system=True, validate=make_validator(cb))
    ok, _ = verify_quote(res.evidence_quote, clean)
    res, raw = apply_rules(res)
    themes = match_themes(res.non_repeat_drivers, theme_by_code)
    if budget:
        budget.record("classify", session, model, client.stats.cost_usd)
    groups = {c: cb.non_repeat[c]["driver_group"] for c in res.non_repeat_drivers if c in cb.non_repeat}
    return {"redacted_text": clean, "label": res.model_dump(), "repeat_signal_raw": raw, "quote_verified": ok,
            "metric_nodes": derive_nodes(cb, res), "driver_groups": groups, "themes": themes,
            "cost": client.stats.cost_usd, "model": model}


def theme_by_code(con: duckdb.DuckDBPyConnection) -> dict[str, list[tuple[str, str, str]]]:
    """code -> [(theme_id, label, kind)]: kind 'primary' = the theme's scored code, 'related' = one of its closest
    codes. Themes that are never ranked (e.g. the viral-video theme, about first bookings) are left out."""
    out: dict[str, list[tuple[str, str, str]]] = {}
    try:
        prim = con.execute("SELECT code, theme_id, label FROM opportunities WHERE code IS NOT NULL "
                           "AND ranking <> 'not_ranked' ORDER BY reach_balanced DESC").fetchall()
        ranked = {t for _, t, _ in prim}
        rel = con.execute("SELECT theme_id, label, closest_codes FROM themes WHERE status = 'accepted'").fetchall()
    except duckdb.Error:
        return out
    for code, tid, label in prim:
        out.setdefault(code, []).append((tid, label, "primary"))
    order = {t: i for i, (_, t, _) in enumerate(prim)}          # most-mentioned themes first
    THEME_ORDER.clear()
    THEME_ORDER.update(order)
    rel = sorted(rel, key=lambda r: order.get(r[0], 999))
    for tid, label, closest in rel:
        if tid not in ranked:
            continue
        for code in closest or []:
            if tid not in {t for t, _, _ in out.get(code, [])}:
                out.setdefault(code, []).append((tid, label, "related"))
    return out


MAX_THEMES = 3
THEME_ORDER: dict[str, int] = {}     # theme_id -> position by reach (filled by theme_by_code)


def match_themes(codes: list[str], theme_by_code: dict) -> list[tuple[str, str, str]]:
    """Themes for a label's codes: each theme once, direct ('primary') matches first, at most MAX_THEMES.
    Themes are matched through codes, not by text similarity, so there is no similarity score to threshold."""
    best: dict[str, tuple[str, str, str]] = {}
    for c in codes:
        for tid, label, kind in theme_by_code.get(c, []):
            if tid not in best or (kind == "primary" and best[tid][2] != "primary"):
                best[tid] = (tid, label, kind)
    return sorted(best.values(), key=lambda t: (t[2] != "primary", THEME_ORDER.get(t[0], 999)))[:MAX_THEMES]
