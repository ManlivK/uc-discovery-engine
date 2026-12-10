"""Milestone 4: deductive labelling with the editable codebook (engine/codebook.yaml).

One LLM call per item -> JSON validated by Pydantic + codebook values -> evidence-quote verification (fuzzy >= 0.9
against text_clean; one re-ask, then `quote_unverified`) -> code rules (redo/warranty/follow-up never counts as a
repeat) -> metric nodes derived from the codebook mapping -> `labels` (one row per item x prompt_version x model).

CLI:
  python -m engine.label --review --models fast,smart     # 52-item stratified review on both model tiers
  python -m engine.label --summary --model <name>         # per-source + ALL code frequencies
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import duckdb
import pandas as pd
import yaml
from pydantic import BaseModel, Field

from engine.collectors.base import deterministic_rank, utcnow
from engine.config import AppConfig
from engine.preprocess import SOURCE_DESC, normalize, stratum, thread_titles
from engine.pii import redact_regex

HERE = Path(__file__).resolve().parent
CODEBOOK_PATH = HERE / "codebook.yaml"
FEWSHOT_PATH = HERE / "label_fewshots.yaml"
DRIVER_GROUPS = ("experience_failure", "fulfilment_failure", "nothing_went_wrong", "price", "other", "out_of_scope")
QUOTE_MIN_SCORE = 90.0
QUOTE_MAX_WORDS = 25
LABEL_MAX_TOKENS = 8000  # adaptive thinking shares the output budget

ENUM_FIELDS = ["service_category", "city_tier", "acquisition_channel", "customer_tenure_hint", "need_mode",
               "need_recurrence", "experience_valence", "repeat_signal"]
ENUM_LIST_FIELDS = {"categories_mentioned": "service_category", "household_type": "household_type",
                    "journey_stage": "journey_stage", "alternatives_mentioned": "alternatives_mentioned"}
LIST_FIELDS = list(ENUM_LIST_FIELDS) + ["context_codes", "repeat_drivers", "non_repeat_drivers", "competitor_names",
                                        "post_service_expectations"]


# ----------------------------------------------------------------------------- codebook


@dataclass
class Codebook:
    raw: dict

    @property
    def version(self) -> str:
        return self.raw["version"]

    @property
    def prompt_version(self) -> str:
        return self.raw["prompt_version"]

    @property
    def labels_version(self) -> str:
        """prompt_version of the STORED labels used by analysis (may lag prompt_version until re-labelling)."""
        return self.raw.get("labels_in_use", self.prompt_version)

    def opportunity_codes(self) -> set[str]:
        """Non-repeat codes that may be ranked as opportunities (out_of_scope codes never are)."""
        return {c for c, v in self.non_repeat.items() if v.get("rank_as_opportunity", True)}

    @property
    def enums(self) -> dict[str, list[str]]:
        return self.raw["enums"]

    @property
    def non_repeat(self) -> dict[str, dict]:
        return self.raw["non_repeat_drivers"]

    @property
    def repeat(self) -> dict[str, dict]:
        return self.raw["repeat_drivers"]

    @property
    def context(self) -> dict[str, dict]:
        return self.raw["context_codes"]

    def code_info(self, code: str) -> dict:
        return self.non_repeat.get(code) or self.repeat.get(code) or self.context.get(code) or {}

    def not_experience_codes(self) -> set[str]:
        return {c for c, v in self.non_repeat.items() if v.get("group") == "not_experience"}

    def driver_groups(self) -> dict[str, list[str]]:
        """driver_group -> non-repeat codes (experience_failure, fulfilment_failure, nothing_went_wrong, price, other)."""
        out: dict[str, list[str]] = {}
        for code, info in self.non_repeat.items():
            out.setdefault(info["driver_group"], []).append(code)
        return out


def load_codebook(path: Path = CODEBOOK_PATH) -> Codebook:
    cb = Codebook(yaml.safe_load(path.read_text(encoding="utf-8")))
    for group in ("non_repeat_drivers", "repeat_drivers", "context_codes"):
        for code, info in cb.raw[group].items():
            for key in ("definition", "nodes", "customer_side_controllable", "customer_side_lever"):
                assert key in info, f"codebook: {group}.{code} lacks {key}"
            if group == "non_repeat_drivers":
                assert "constraint_flag" in info, f"codebook: {code} lacks constraint_flag"
                assert info.get("driver_group") in DRIVER_GROUPS, f"codebook: {code} has no valid driver_group"
                if info["constraint_flag"]:
                    assert info["customer_side_lever"].startswith(("none", "partial only")), \
                        f"codebook: {code} is constraint-flagged, so its lever must start with 'none' or 'partial only'"
    return cb


# ----------------------------------------------------------------------------- schema


class LabelResult(BaseModel):
    is_uc_customer_experience: bool
    is_about_alternative_provider: bool
    service_category: str
    categories_mentioned: list[str] = Field(default_factory=list)
    city: str = "unknown"
    city_tier: str = "unknown"
    household_type: list[str] = Field(default_factory=list)
    acquisition_channel: str = "unknown"
    customer_tenure_hint: str = "unknown"
    journey_stage: list[str] = Field(default_factory=list)
    need_mode: str = "unknown"
    need_recurrence: str = "unknown"
    need_cadence: str | None = None
    context_codes: list[str] = Field(default_factory=list)
    life_event_type: str | None = None
    experience_valence: str
    repeat_signal: str
    is_redo_or_warranty_or_followup: bool = False
    repeat_drivers: list[str] = Field(default_factory=list)
    non_repeat_drivers: list[str] = Field(default_factory=list)
    alternatives_mentioned: list[str] = Field(default_factory=list)
    competitor_names: list[str] = Field(default_factory=list)
    post_service_expectations: list[str] = Field(default_factory=list)
    evidence_quote: str
    confidence: float = Field(ge=0, le=1)
    rationale: str


def make_validator(cb: Codebook):
    """Codebook-value check run inside complete_json (an invalid value triggers a corrective retry)."""

    def check(res: LabelResult) -> str | None:
        problems = []
        for f in ENUM_FIELDS:
            v = getattr(res, f)
            if v not in cb.enums[f]:
                problems.append(f"{f}={v!r} not in {cb.enums[f]}")
        for f, enum in ENUM_LIST_FIELDS.items():
            bad = [v for v in getattr(res, f) if v not in cb.enums[enum]]
            if bad:
                problems.append(f"{f} has invalid values {bad}")
        for f, allowed in (("non_repeat_drivers", cb.non_repeat), ("repeat_drivers", cb.repeat),
                           ("context_codes", cb.context)):
            bad = [v for v in getattr(res, f) if v not in allowed]
            if bad:
                problems.append(f"{f} has unknown codes {bad}")
        if res.life_event_type is not None and res.life_event_type not in cb.enums["life_event_type"]:
            problems.append(f"life_event_type={res.life_event_type!r} invalid")
        if "life_event_trigger" in res.context_codes and not res.life_event_type:
            problems.append("life_event_trigger needs life_event_type")
        return "; ".join(problems) or None

    return check


# ----------------------------------------------------------------------------- quotes, rules, nodes

_WS = re.compile(r"\s+")


def _norm_q(s: str) -> str:
    return _WS.sub(" ", (s or "").replace("’", "'").replace("‘", "'")).strip().lower()


def verify_quote(quote: str, text: str) -> tuple[bool, float]:
    """Verbatim (fuzzy >= 0.9) span of the item text, at most 25 words."""
    from rapidfuzz import fuzz

    q, t = _norm_q(quote), _norm_q(text)
    if not q or len(q.split()) > QUOTE_MAX_WORDS:
        return False, 0.0
    if q in t:
        return True, 100.0
    score = fuzz.partial_ratio(q, t)
    return score >= QUOTE_MIN_SCORE, float(score)


def apply_rules(res: LabelResult) -> tuple[LabelResult, str]:
    """Redo / warranty / follow-up visits never count as a repeat. Returns (result, raw repeat_signal)."""
    raw = res.repeat_signal
    if res.is_redo_or_warranty_or_followup and res.repeat_signal in ("repeated", "will_repeat"):
        res = res.model_copy(update={"repeat_signal": "unknown"})
    return res, raw


def derive_nodes(cb: Codebook, res: LabelResult) -> list[str]:
    nodes: set[str] = set()
    for code in res.non_repeat_drivers + res.repeat_drivers + res.context_codes:
        nodes.update(cb.code_info(code).get("nodes", []))
    if res.is_redo_or_warranty_or_followup:
        nodes.add("N2")
    if res.need_recurrence in ("one_off", "seasonal", "recurring") or res.need_cadence:
        nodes.add("N3")
    return sorted(nodes)


# ----------------------------------------------------------------------------- prompt


def _code_block(codes: dict[str, dict]) -> str:
    out = []
    for code, info in codes.items():
        line = f"- {code}: {info['definition']}"
        if info.get("boundary"):
            line += f" ({info['boundary']})"
        out.append(line)
    return "\n".join(out)


def item_context(source: str, title: str | None, thread_title: str | None, rating: float | None) -> str:
    desc = SOURCE_DESC.get(source, f"{source} post")
    ctx = f"Source: {desc}\n"
    if rating is not None and source in ("play", "appstore", "trustpilot", "mouthshut"):
        ctx += f"Star rating: {int(rating)}/5\n"
    if title:
        ctx += f"{'Video title' if source == 'youtube' else 'Title'}: {redact_regex(normalize(title))}\n"
    if thread_title:
        ctx += f"Thread title (this item is a reply in that thread): {redact_regex(normalize(thread_title))}\n"
    return ctx


def build_user(source: str, title: str | None, thread_title: str | None, rating: float | None, text: str) -> str:
    return f"{item_context(source, title, thread_title, rating)}Item text:\n<<<\n{text}\n>>>"


def load_fewshots(con: duckdb.DuckDBPyConnection, cb: Codebook, path: Path = FEWSHOT_PATH) -> list[dict]:
    """Few-shot items with their current redacted text. Gold labels are validated against the codebook and their
    quotes must be verbatim in the item text (fails loudly otherwise)."""
    data = yaml.safe_load(path.read_text(encoding="utf-8"))["examples"]
    check = make_validator(cb)
    ids = [e["item_id"] for e in data]
    rows = {r[0]: r[1:] for r in con.execute(
        "SELECT item_id, source, title, rating, text_clean FROM items WHERE item_id IN (SELECT UNNEST(?))", [ids]
    ).fetchall()}
    threads = thread_titles(con, ids)
    out = []
    for e in data:
        assert e["item_id"] in rows, f"few-shot item {e['item_id']} not in items"
        source, title, rating, text = rows[e["item_id"]]
        gold = LabelResult(**e["label"])
        problem = check(gold)
        assert problem is None, f"few-shot {e['item_id']}: {problem}"
        ok, _ = verify_quote(gold.evidence_quote, text)
        assert ok, f"few-shot {e['item_id']}: gold quote not verbatim in text_clean"
        out.append({"item_id": e["item_id"], "why": e.get("why", ""), "gold": gold,
                    "user": build_user(source, title, threads.get(e["item_id"]), rating, text),
                    "source": source, "text": text})
    return out


def build_system_prompt(cb: Codebook, fewshots: list[dict]) -> str:
    e = cb.enums
    notes = cb.raw.get("field_notes", {})
    keys = list(LabelResult.model_fields)
    examples = "\n\n".join(
        f"Example {i}:\n{fs['user']}\nOutput:\n{json.dumps(fs['gold'].model_dump(), ensure_ascii=False)}"
        for i, fs in enumerate(fewshots, 1)
    )
    return f"""You label public customer conversations for research on why Urban Company (UC) customers in India do or \
do not book again within 90 days, including when nothing went wrong. Items may be in English, Hindi or Hinglish. \
Square-bracket tokens such as [NAME], [PRO_NAME], [PHONE] are already-redacted data.

Reply with ONE JSON object with exactly these keys and nothing else:
{json.dumps(keys)}

Allowed values:
- service_category (the main category) and categories_mentioned (every category discussed): {e['service_category']}
  "instahelp" is UC's quick-service housekeeping (InstaHelp); "regular_cleaning" is other routine cleaning.
- city: a city name if stated, else "unknown". city_tier: {e['city_tier']}
- household_type (list, explicit cues only): {e['household_type']}
- acquisition_channel: {e['acquisition_channel']}
- customer_tenure_hint: {e['customer_tenure_hint']}. {notes.get('customer_tenure_hint', '')}
- journey_stage (list): {e['journey_stage']}
- need_mode: {e['need_mode']}
- need_recurrence: {e['need_recurrence']}; need_cadence: {notes.get('need_cadence', '')}
- context_codes (list) and life_event_type ({e['life_event_type']}, or null):
{_code_block(cb.context)}
- experience_valence: {e['experience_valence']}
- repeat_signal: {e['repeat_signal']}
  repeated = has booked more than once (past); will_repeat = says they will book again; did_not_repeat = used once and \
did not return; will_not_repeat = says they will not book again; switched_to_alternative = moved to another provider/\
method; one_time_need = the need itself was one-off.
- is_redo_or_warranty_or_followup (bool): {notes.get('is_redo_or_warranty_or_followup', '')}
- alternatives_mentioned (list): {e['alternatives_mentioned']}; competitor_names: brand or app names, as written.
- post_service_expectations (list, short snake_case phrases), e.g. follow_up_call, warranty_clarity, care_tips, \
reminder_for_next_service, same_pro_next_time, invoice_or_record.

non_repeat_drivers (list): reasons that block or prevented booking again. They can apply even when the experience was \
positive ("happy but didn't return") and to non-UC items (how households get services done instead of using UC).
{_code_block(cb.non_repeat)}

repeat_drivers (list): reasons they came back or will come back.
{_code_block(cb.repeat)}

Rules:
1. Use only what the item (and its title/thread context) says. When a field is not stated, use "unknown", null or [].
2. Use other_emergent only for a real reason not covered by a code, and describe that reason in the rationale.
3. A redo, warranty/complaint revisit, refund dispute or scheduled follow-up session of the same job is NOT a repeat: \
set is_redo_or_warranty_or_followup = true and do not set repeat_signal to repeated/will_repeat because of it.
4. evidence_quote: copy an EXACT contiguous span from the Item text (not the title), at most {QUOTE_MAX_WORDS} words, \
that best supports the most important label (a driver code when there is one). Do not translate, paraphrase or join \
separate spans.
5. confidence: 0 to 1 for the label as a whole. rationale: one sentence.

{examples}"""


# ----------------------------------------------------------------------------- run


@dataclass
class LabelStats:
    items: int = 0
    llm_calls: int = 0
    cache_hits: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0
    cost_usd: float | None = 0.0
    requotes: int = 0
    quote_unverified: int = 0
    errors: list[str] = field(default_factory=list)
    unpriced_models: set = field(default_factory=set)
    large_prompts: list = field(default_factory=list)
    rows: list = field(default_factory=list)

    def merge(self, s) -> None:
        for k in ("llm_calls", "cache_hits", "input_tokens", "output_tokens", "cache_write_tokens",
                  "cache_read_tokens"):
            setattr(self, k, getattr(self, k) + getattr(s, k))
        self.unpriced_models |= s.unpriced_models
        self.large_prompts += s.large_prompts
        self.cost_usd = None if (self.cost_usd is None or s.cost_usd is None) else self.cost_usd + s.cost_usd


def fetch_items(con: duckdb.DuckDBPyConnection, item_ids: list[str]) -> pd.DataFrame:
    df = con.execute(
        """SELECT item_id, source, query_set, title, rating, text_clean, lang_detected, is_diy
           FROM items WHERE item_id IN (SELECT UNNEST(?))""", [item_ids]
    ).df()
    return df.astype(object).where(df.notna(), None)


def label_items(
    con: duckdb.DuckDBPyConnection, cfg: AppConfig, items: pd.DataFrame, *, model: str, run_tag: str,
    cb: Codebook | None = None, provider=None, env=None, workers: int = 4, cache_system: bool = True,
    fewshot_path: Path = FEWSHOT_PATH, use_cache: bool = True, store: bool = True, fewshot_seed: int | None = None,
) -> LabelStats:
    """Label items. Self-consistency runs (Milestone 8) use use_cache=False, store=False (rows returned in
    stats.rows; stored labels untouched) and fewshot_seed to shuffle the few-shot order."""
    from engine.llm import LLMClient, LLMError

    cb = cb or load_codebook()
    fewshots = load_fewshots(con, cb, fewshot_path)
    if fewshot_seed is not None:
        import random
        random.Random(fewshot_seed).shuffle(fewshots)
    system = build_system_prompt(cb, fewshots)
    check = make_validator(cb)
    records = items.to_dict("records")
    threads = thread_titles(con, [r["item_id"] for r in records])
    stats = LabelStats(items=len(records))
    chunks = [records[i::workers] for i in range(max(1, min(workers, len(records))))]

    def work(chunk: list[dict]):
        cur = con.cursor()
        client = LLMClient(cur, provider=provider, env=env, config=cfg)
        out, requotes, errors = [], 0, []
        for r in chunk:
            user = build_user(r["source"], r["title"], threads.get(r["item_id"]), r["rating"], r["text_clean"])
            calls = {"model": model, "task": "label", "prompt_version": cb.prompt_version, "max_tokens": LABEL_MAX_TOKENS,
                     "cache_system": cache_system, "validate": check, "schema": LabelResult, "system": system,
                     "use_cache": use_cache}
            try:
                before = (client.stats.input_tokens, client.stats.output_tokens, client.stats.cache_write_tokens,
                          client.stats.cache_read_tokens)
                res = client.complete_json(user=user, cache_text=user, **calls)
                ok, score = verify_quote(res.evidence_quote, r["text_clean"])
                if not ok:  # re-ask once with the failure explained
                    requotes += 1
                    retry_user = (f"{user}\n\nYour previous evidence_quote was not found verbatim in the Item text: "
                                  f"{res.evidence_quote!r}. Return the full JSON again with an evidence_quote copied "
                                  f"exactly from the Item text (max {QUOTE_MAX_WORDS} words).")
                    res2 = client.complete_json(user=retry_user, cache_text=user + "\x1frequote", **calls)
                    ok2, score2 = verify_quote(res2.evidence_quote, r["text_clean"])
                    if ok2:
                        res, ok, score = res2, ok2, score2
                after = (client.stats.input_tokens, client.stats.output_tokens, client.stats.cache_write_tokens,
                         client.stats.cache_read_tokens)
                usage = [a - b for a, b in zip(after, before)]
                out.append((r, res, ok, score, usage))
            except LLMError as e:
                errors.append(f"{r['item_id']}: {type(e).__name__}: {str(e)[:200]}")
        cur.close()
        return out, client.stats, requotes, errors

    results = []
    with ThreadPoolExecutor(max_workers=len(chunks)) as ex:
        for out, s, rq, errs in ex.map(work, chunks):
            results += out
            stats.merge(s)
            stats.requotes += rq
            stats.errors += errs
    now = utcnow()
    rows = []
    for r, res, ok, score, usage in results:
        res, raw_repeat = apply_rules(res)
        stats.quote_unverified += int(not ok)
        d = res.model_dump()
        rows.append({
            "item_id": r["item_id"], "prompt_version": cb.prompt_version, "model": model, "run_tag": run_tag,
            **{k: d[k] for k in d if k not in ("evidence_quote", "confidence", "rationale")},
            "repeat_signal_raw": raw_repeat, "metric_node": derive_nodes(cb, res),
            "evidence_quote": res.evidence_quote, "quote_status": "verified" if ok else "quote_unverified",
            "quote_score": score, "confidence": res.confidence, "rationale": res.rationale,
            "input_tokens": usage[0], "output_tokens": usage[1], "cache_write_tokens": usage[2],
            "cache_read_tokens": usage[3], "labelled_at": now,
        })
    stats.rows = rows
    if rows and store:
        label_df = pd.DataFrame(rows)  # noqa: F841 (DuckDB replacement scan)
        cols = ", ".join(rows[0].keys())
        con.execute(f"INSERT OR REPLACE INTO labels ({cols}) SELECT {cols} FROM label_df").fetchall()
    return stats


# ----------------------------------------------------------------------------- review sample

REVIEW_QUOTAS = {"play": 12, "reddit": 12, "youtube_non_brand": 7, "appstore": 7, "youtube_brand": 6, "trustpilot": 6}
REVIEW_MINIMUMS = [("hinglish_or_hindi", 8), ("positive_no_repeat_proxy", 6), ("non_brand", 10), ("diy", 5),
                   ("native_product", 2)]
REVIEW_MUST_INCLUDE = {"d60c95e81e334fe82fc6aeece69f48e4": "r/hyderabad 'Urban pest control' (possibly a different company)"}
POS_NO_REPEAT_RX = (r"(?i)\b(?:once|one time|ek baar|only for|directly|local (?:guy|plumber|electrician|vendor|maid|technician)|"
                    r"neighbou?r|now i (?:call|use)|stopped using|switched|used to|whatsapp|society|watchman|guard|myself|own maid)\b")
NATIVE_RX = r"(?i)(?:native|purifier|smart lock|\bRO\b)"


def review_pool(con: duckdb.DuckDBPyConnection, exclude: set[str]) -> pd.DataFrame:
    df = con.execute(
        f"""SELECT item_id, source, query_set, lang_detected, rating, is_diy, text_clean, sample_method
            FROM items WHERE drop_reason IS NULL AND relevance_version IS NOT NULL AND speaker = 'customer'
              AND (period = 'current' OR item_id IN (SELECT UNNEST(?)))""", [list(REVIEW_MUST_INCLUDE)]
    ).df()
    df = df[~df["item_id"].isin(exclude)].copy()
    df["stratum"] = df.apply(stratum, axis=1)
    df["hinglish_or_hindi"] = df["lang_detected"].isin(["hinglish", "hi", "mixed"])
    df["non_brand"] = df["query_set"] == "non_brand"
    df["diy"] = df["is_diy"].fillna(False).astype(bool)
    df["native_product"] = df["text_clean"].str.contains(NATIVE_RX, regex=True)
    df["positive_no_repeat_proxy"] = (df["rating"].fillna(5) >= 4) & df["text_clean"].str.contains(POS_NO_REPEAT_RX, regex=True)
    return df


def select_review_sample(con: duckdb.DuckDBPyConnection, cfg: AppConfig, exclude: set[str]) -> pd.DataFrame:
    """Stratified by source (fixed quotas, not proportional) with minimum counts for the special slices.
    Deterministic (seeded rank)."""
    seed = int(cfg.sampling.get("seed", 42))
    pool = review_pool(con, exclude)
    pool["_rank"] = pool["item_id"].map(lambda i: deterministic_rank(i, seed))
    pool = pool.sort_values("_rank")
    chosen: dict[str, str] = {}
    room = dict(REVIEW_QUOTAS)

    def take(row, reason):
        chosen[row.item_id] = reason
        room[row.stratum] -= 1

    for iid, reason in REVIEW_MUST_INCLUDE.items():
        row = pool[pool["item_id"] == iid]
        assert not row.empty, f"must-include item {iid} not in the pool"
        take(row.iloc[0], f"must include: {reason}")
    for flag, minimum in REVIEW_MINIMUMS:
        have = sum(bool(pool.loc[pool.item_id == i, flag].iloc[0]) for i in chosen)
        for row in pool[pool[flag] & ~pool.item_id.isin(chosen)].itertuples():
            if have >= minimum:
                break
            if room[row.stratum] > 0:
                take(row, f"minimum: {flag}")
                have += 1
    for row in pool[~pool.item_id.isin(chosen)].itertuples():
        if room.get(row.stratum, 0) > 0:
            take(row, "stratum fill")
    out = pool[pool.item_id.isin(chosen)].copy()
    out["reason"] = out["item_id"].map(chosen)
    return out.drop(columns=["_rank"])


def record_excluded(con: duckdb.DuckDBPyConnection, ids: dict[str, str]) -> None:
    now = utcnow()
    for iid, reason in ids.items():
        con.execute("INSERT OR REPLACE INTO excluded_from_golden VALUES (?, ?, ?)", [iid, reason, now])


# ----------------------------------------------------------------------------- per-source summaries


def code_frequency(con: duckdb.DuckDBPyConnection, *, model: str, prompt_version: str, field_name: str,
                   item_ids: list[str] | None = None) -> pd.DataFrame:
    """Per-source + ALL frequency of each value of a list or scalar label field (share of labelled items)."""
    is_list = field_name in LIST_FIELDS or field_name == "metric_node"
    val = f"UNNEST(l.{field_name})" if is_list else f"l.{field_name}"
    flt, params = ("AND l.item_id IN (SELECT UNNEST(?))", [item_ids]) if item_ids is not None else ("", [])
    base = f"""FROM labels l JOIN items i USING (item_id)
               WHERE l.model = ? AND l.prompt_version = ? {flt}"""
    counts = con.execute(f"SELECT source, value, COUNT(*) AS n FROM (SELECT i.source, {val} AS value {base}) "
                         "GROUP BY ALL", [model, prompt_version, *params]).df()
    totals = con.execute(f"SELECT i.source, COUNT(*) AS n {base} GROUP BY 1", [model, prompt_version, *params]).df()
    if counts.empty:
        return counts
    tot = dict(zip(totals["source"], totals["n"]))
    tot["ALL"] = int(totals["n"].sum())
    all_rows = counts.groupby("value", as_index=False)["n"].sum().assign(source="ALL")
    counts = pd.concat([counts, all_rows], ignore_index=True)
    counts["share"] = counts.apply(lambda r: r["n"] / tot[r["source"]], axis=1)
    piv = counts.pivot_table(index="value", columns="source", values="n", fill_value=0, aggfunc="sum")
    cols = [c for c in piv.columns if c != "ALL"] + ["ALL"]
    piv = piv[cols].sort_values("ALL", ascending=False)
    piv.columns = [f"{c} (n={tot[c]})" for c in cols]
    return piv.reset_index()


# ----------------------------------------------------------------------------- full labelling plan (owner budget)

FULL_SAMPLE = "m4_v1"
PLAY_SAMPLE_SIZE = 2500
SONNET_SOURCES = ("reddit", "trustpilot")
READMITTED = {"be08650516686cbf8af260d61685c8b5": "M3 spot-check #3 re-admitted by owner (UC deep-cleaning account)"}


def labelling_pool(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    df = con.execute(
        """SELECT item_id, source, created_at FROM items
           WHERE drop_reason IS NULL AND relevance_version IS NOT NULL AND speaker = 'customer'""").df()
    return df


def plan_full_labelling(con: duckdb.DuckDBPyConnection, cfg: AppConfig, env) -> pd.DataFrame:
    """Owner strategy (2026-12-04, budget-limited):
    Sonnet: all Reddit + Trustpilot kept customer items + re-admitted #3.
    Haiku : a Play sample of 2,500 (evenly by month, random within month, fixed seed), all App Store, all YouTube.
    Returns item_id, source, tier, model."""
    from engine.collectors.base import sample_evenly_by_month

    pool = labelling_pool(con)
    seed = int(cfg.sampling.get("seed", 42))
    play = pool[pool["source"] == "play"]
    recs = [{"at": r.created_at.to_pydatetime() if hasattr(r.created_at, "to_pydatetime") else r.created_at,
             "reviewId": r.item_id} for r in play.itertuples()]
    chosen, _ = sample_evenly_by_month(recs, PLAY_SAMPLE_SIZE, seed)
    play_ids = {c["reviewId"] for c in chosen}
    rows = []
    for r in pool.itertuples():
        if r.source in SONNET_SOURCES or r.item_id in READMITTED:
            rows.append((r.item_id, r.source, "smart"))
        elif r.source == "play":
            if r.item_id in play_ids:
                rows.append((r.item_id, r.source, "fast"))
        elif r.source in ("appstore", "youtube"):
            rows.append((r.item_id, r.source, "fast"))
    plan = pd.DataFrame(rows, columns=["item_id", "source", "tier"])
    plan["model"] = plan["tier"].map({"fast": env.llm_model_fast, "smart": env.llm_model_smart})
    return plan


def measured_cost_per_item(con: duckdb.DuckDBPyConnection, cfg: AppConfig, model: str,
                           run_tag: str = "review_52") -> float:
    """Average cost per item measured on the review run (includes retries, re-quotes and cache writes), repriced with
    the current config prices."""
    r = con.execute("""SELECT COUNT(*), SUM(input_tokens), SUM(output_tokens), SUM(cache_write_tokens),
                             SUM(cache_read_tokens) FROM labels WHERE model = ? AND run_tag = ?""",
                    [model, run_tag]).fetchone()
    n, inp, out, cw, cr = r
    p = cfg.llm.prices_per_million_tokens[model]
    return (inp * p.input + out * p.output + cw * p.input * p.cache_write_multiplier + cr * (p.cache_read or 0)) / 1e6 / n


def estimate_plan(con: duckdb.DuckDBPyConnection, cfg: AppConfig, plan: pd.DataFrame, prompt_version: str) -> pd.DataFrame:
    done = set(map(tuple, con.execute("SELECT item_id, model FROM labels WHERE prompt_version = ?",
                                      [prompt_version]).fetchall()))
    plan = plan.assign(already_labelled=[(i, m) in done for i, m in zip(plan["item_id"], plan["model"])])
    out = []
    for (source, model), g in plan.groupby(["source", "model"]):
        per = measured_cost_per_item(con, cfg, model)
        new = int((~g["already_labelled"]).sum())
        out.append({"source": source, "model": model, "items": len(g), "already_labelled": len(g) - new,
                    "to_label": new, "per_item_usd": per, "est_cost_usd": new * per})
    return pd.DataFrame(out)


def mark_sample(con: duckdb.DuckDBPyConnection, plan: pd.DataFrame) -> None:
    con.execute("UPDATE items SET label_sample = NULL, label_model = NULL WHERE label_sample = ?", [FULL_SAMPLE])
    plan_df = plan[["item_id", "model"]]  # noqa: F841 (DuckDB replacement scan)
    con.execute("""UPDATE items SET label_sample = ?, label_model = plan_df.model FROM plan_df
                   WHERE items.item_id = plan_df.item_id""", [FULL_SAMPLE]).fetchall()


# ----------------------------------------------------------------------------- CLI


def main(argv: list[str] | None = None) -> int:
    from engine import db
    from engine.config import get_config, get_env
    from engine.llm import RunLogger

    ap = argparse.ArgumentParser(description="Milestone 4 labelling")
    ap.add_argument("--review", action="store_true", help="label the 52-item review sample")
    ap.add_argument("--models", default="fast,smart", help="comma-separated tiers (fast,smart) or model names")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--no-cache-system", action="store_true")
    ap.add_argument("--plan", action="store_true", help="show the full labelling plan and cost estimate (no LLM calls)")
    ap.add_argument("--full", action="store_true", help="run the full labelling plan (refuses if over budget)")
    args = ap.parse_args(argv)
    cfg, env = get_config(), get_env()
    con = db.connect()
    db.init_db(con)
    try:
        cb = load_codebook()
        fewshots = load_fewshots(con, cb)
        if args.plan or args.full:
            from engine.llm import BudgetGuard

            plan = plan_full_labelling(con, cfg, env)
            est = estimate_plan(con, cfg, plan, cb.prompt_version)
            pd.set_option("display.width", 200)
            print(est.to_string(index=False))
            total = float(est["est_cost_usd"].sum())
            limit = cfg.budget.labelling_limit_usd
            print(f"estimated cost ${total:.2f} (limit ${limit:.2f}); items {len(plan)}; "
                  f"spend since guard cutoff ${BudgetGuard.spent(con, cfg):.4f}")
            if args.full:
                if limit is not None and total > limit:
                    print("REFUSED: estimate exceeds the labelling limit")
                    return 1
                mark_sample(con, plan)
                BudgetGuard.run_limit(limit)
                for model, g in plan.groupby("model"):
                    done = {i for (i,) in con.execute(
                        "SELECT item_id FROM labels WHERE prompt_version = ? AND model = ?",
                        [cb.prompt_version, model]).fetchall()}
                    todo = [i for i in g["item_id"] if i not in done]
                    t0 = time.time()
                    with RunLogger(con, f"label_full_{model}") as run:
                        st = label_items(con, cfg, fetch_items(con, todo), model=model, run_tag="full_v1", cb=cb,
                                         env=env, workers=args.workers, cache_system=not args.no_cache_system)
                        run.client = type("H", (), {"stats": st})()
                        run.counts = {"items": st.items, "requotes": st.requotes,
                                      "quote_unverified": st.quote_unverified, "errors": len(st.errors),
                                      "cache_write_tokens": st.cache_write_tokens,
                                      "cache_read_tokens": st.cache_read_tokens}
                    cost = "unknown" if st.cost_usd is None else f"${st.cost_usd:.4f}"
                    print(f"[{model}] {len(todo)} items in {time.time() - t0:.0f}s cost={cost} "
                          f"cache_write={st.cache_write_tokens} cache_read={st.cache_read_tokens} "
                          f"requotes={st.requotes} unverified={st.quote_unverified} errors={len(st.errors)} "
                          f"{st.errors[:3]}")
                BudgetGuard.run_limit(None)
            return 0
        if args.review:
            fs_ids = {f["item_id"] for f in fewshots}
            sample = select_review_sample(con, cfg, exclude=fs_ids)
            readmit = {"be08650516686cbf8af260d61685c8b5": "re-admitted for review: M3 spot-check #3",
                       "bf2322d520c0bdd2eb250aa63c26ad29": "re-admitted for review: M3 spot-check #15"}
            ids = list(sample["item_id"]) + list(readmit)
            record_excluded(con, {**{i: "few-shot example (label prompt)" for i in fs_ids},
                                  **{i: "Milestone 4 review sample" for i in ids}})
            items = fetch_items(con, ids)
            print(f"review sample: {len(ids)} items | strata {dict(Counter(sample['stratum']))} + readmitted 2")
            for spec in args.models.split(","):
                spec = spec.strip()
                model = env.llm_model_fast if spec == "fast" else env.llm_model_smart if spec == "smart" else spec
                t0 = time.time()
                with RunLogger(con, f"label_review_{model}") as run:
                    st = label_items(con, cfg, items, model=model, run_tag="review_52", cb=cb, env=env,
                                     workers=args.workers, cache_system=not args.no_cache_system)
                    run.client = type("H", (), {"stats": st})()
                    run.counts = {"items": st.items, "requotes": st.requotes, "quote_unverified": st.quote_unverified,
                                  "cache_write_tokens": st.cache_write_tokens, "cache_read_tokens": st.cache_read_tokens,
                                  "errors": len(st.errors)}
                cost = "unknown" if st.cost_usd is None else f"${st.cost_usd:.4f}"
                print(f"[{model}] {time.time() - t0:.0f}s calls={st.llm_calls} in={st.input_tokens} "
                      f"cache_write={st.cache_write_tokens} cache_read={st.cache_read_tokens} out={st.output_tokens} "
                      f"cost={cost} requotes={st.requotes} unverified={st.quote_unverified} errors={st.errors[:3]}")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
