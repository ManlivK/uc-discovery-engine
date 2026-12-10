"""Milestone 7: the 8-question discovery report (spec Sections 2 and 11).

For each question, CODE retrieves the evidence (per-source + ALL counts with sample sizes, and ~36 verified customer
quotes spread across sources) and writes the bias caveats; the SMART model writes a grounded answer (<= 200 words)
citing item IDs. After the call, CODE checks every quoted snippet against the cited items' text (fuzzy >= 90,
<= 25 words) and every citation against the evidence set; sentences that fail are stripped and logged in
corrections_log (category 'hallucination').

CLI:  python -m engine.synthesis --plan                (evidence sizes + cost estimate, no calls)
      python -m engine.synthesis --report [--only Q1,Q2]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from typing import Literal

import duckdb
import pandas as pd
from pydantic import BaseModel

from engine.collectors.base import deterministic_rank, utcnow
from engine.label import QUOTE_MAX_WORDS, load_codebook, verify_quote

PROMPT_VERSION = "discovery-v1"
REPORT_CAP_USD = 0.40            # part of the owner's $0.80 M7+M8 cap
MAX_WORDS = 200
N_QUOTES = 36
ROW_GROUPS = ["play", "appstore", "youtube_brand", "youtube_non_brand", "reddit", "trustpilot"]
REPEAT_SIDE = ("repeated", "will_repeat")
NON_REPEAT_SIDE = ("did_not_repeat", "will_not_repeat", "switched_to_alternative")
OFF_APP = {"local_vendor", "same_pro_direct", "neighbour_or_society_group", "family_or_friend", "maid_or_driver",
           "building_maintenance", "justdial_or_listing", "diy"}
CITE_RX = re.compile(r"\[([0-9a-f]{8})\]")
QUOTE_RX = re.compile(r"[\"“]([^\"”]{6,}?)[\"”]")

QUESTIONS = {
    "Q1": "What do customers expect once a booking is complete?",
    "Q2": "How do they decide that a home service is needed, and when (planned / reactive / avoided)?",
    "Q3": "Who or what do they turn to when they need the same kind of service again, or a different one?",
    "Q4": "How do customers describe, in their own words, why they did or did not book again?",
    "Q5": "What do they do outside the app (local providers, neighbours, family, society/WhatsApp groups, the same "
          "professional contacted directly, their maid/driver, building maintenance, Justdial, etc.)?",
    "Q6": "What separates customers who return from those who do not, in their own accounts?",
    "Q7": "How do these patterns differ by service category, city, household type, and how the customer first found "
          "UC (acquisition channel)?",
    "Q8": "What unmet needs emerge consistently across conversations?",
}


class Answer(BaseModel):
    answer: str
    confidence: Literal["high", "medium", "low"]
    confidence_reason: str


# ----------------------------------------------------------------------------- evidence (code)


def _lst(v) -> list:
    return [] if v is None or (isinstance(v, float) and pd.isna(v)) else list(v)


def corpus(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    df = con.execute(
        """SELECT i.item_id, i.source, i.query_set, i.text_clean, l.experience_valence AS valence, l.repeat_signal,
                  l.need_mode, l.need_recurrence, l.alternatives_mentioned AS alts, l.post_service_expectations AS pse,
                  l.repeat_drivers AS rp, l.non_repeat_drivers AS nr, l.service_category, l.city_tier,
                  l.household_type, l.acquisition_channel, l.evidence_quote, l.quote_status
           FROM items i JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
           WHERE i.label_sample IS NOT NULL AND i.drop_reason IS NULL AND i.period = 'current'""").df()
    for c in ("alts", "pse", "rp", "nr", "household_type"):
        df[c] = df[c].map(_lst)
    df["row_group"] = [("youtube_non_brand" if q == "non_brand" else "youtube_brand") if s == "youtube" else s
                       for s, q in zip(df["source"], df["query_set"])]
    df["id8"] = df["item_id"].str[:8]
    return df


def count_table(df: pd.DataFrame, col: str, *, multi: bool = False, top: int = 8, exclude=("unknown", "none"),
                title: str | None = None) -> str:
    """Rows = values, columns = sources + ALL, cells = k (% of the source's items); header carries n."""
    groups = [g for g in ROW_GROUPS if (df["row_group"] == g).any()]
    vals = (df[col].explode() if multi else df[col]).dropna()
    vals = vals[~vals.isin(exclude)]
    order = vals.value_counts().head(top).index.tolist()
    head = "| " + (title or col) + " | " + " | ".join(f"{g} (n={int((df['row_group'] == g).sum())})" for g in groups) \
        + f" | ALL (n={len(df)}) |"
    L = [head, "|---|" + "---|" * (len(groups) + 1)]
    for v in order:
        cells = []
        for g in groups + ["ALL"]:
            sub = df if g == "ALL" else df[df["row_group"] == g]
            k = int(sub[col].map(lambda x: v in x).sum()) if multi else int((sub[col] == v).sum())
            cells.append(f"{k} ({100 * k / len(sub):.0f}%)" if len(sub) else "-")
        L.append(f"| {v} | " + " | ".join(cells) + " |")
    return "\n".join(L)


def _meta(con, source: str, key: str):
    row = con.execute("SELECT value_json FROM source_meta WHERE source = ? AND key = ?", [source, key]).fetchone()
    return json.loads(row[0]) if row else None


def caveats(con: duckdb.DuckDBPyConnection, df: pd.DataFrame, qid: str) -> list[str]:
    w = _meta(con, "m6", "weights") or {}
    c = []
    play = df[df["row_group"] == "play"]
    one_star = next((r["sample_share"] for r in w.get("by_star", []) if r["stars"] == 1), None)
    pub_one = next((r["target_share"] for r in w.get("by_star", []) if r["stars"] == 1), None)
    if one_star is not None:
        c.append(f"Play counts are raw from a {len(play):,}-review sample that is {one_star:.0%} 1-star vs {pub_one:.0%} "
                 f"in the public histogram (reweighted effective n {w['n_eff']:.0f}); complaint-heavy.")
    dg = _meta(con, "evidence_log", "driver_groups") or {}
    facs = {(r["source"], r["group"]): r for r in dg.get("rows", []) if r.get("factor") not in (None,)}
    f_play = facs.get(("play", "nothing_went_wrong"), {}).get("factor")
    f_ynb = facs.get(("youtube_non_brand", "nothing_went_wrong"), {}).get("factor")
    if f_play and f_ynb:
        c.append(f"Haiku labels under-count 'nothing went wrong' reasons (Sonnet/Haiku x{f_play:.2f} on Play, "
                 f"x{f_ynb:.2f} on non-brand YouTube), so those reasons are likely under-stated.")
    c.append(f"Reddit ({int((df['row_group'] == 'reddit').sum())} items) was hand-picked and is brand-heavy; YouTube "
             "comments partly come from topic-targeted search queries (query-design bias).")
    if qid == "Q7":
        unk = {col: float((df[col] == "unknown").mean()) for col in ("city_tier", "acquisition_channel")}
        unk["household_type"] = float(df["household_type"].map(lambda v: set(v) <= {"unknown"}).mean())
        c.append("Segment fields are mostly unknown (" + ", ".join(f"{k} {v:.0%}" for k, v in unk.items())
                 + "); segment differences rest on small n.")
    return c


def question_evidence(con: duckdb.DuckDBPyConnection, df: pd.DataFrame, qid: str) -> tuple[str, pd.DataFrame]:
    """(evidence markdown, candidate items) for one question. Candidates are then sampled into quotes."""
    side = df["repeat_signal"].map(lambda s: "repeat" if s in REPEAT_SIDE else "non_repeat" if s in NON_REPEAT_SIDE else None)
    if qid == "Q1":
        md = count_table(df, "pse", multi=True, top=10, title="post-service expectation")
        cand = df[df["pse"].map(bool)]
    elif qid == "Q2":
        md = count_table(df, "need_mode", title="need mode") + "\n\n" + count_table(df, "need_recurrence",
                                                                                   title="need recurrence")
        cad = _meta(con, "m6", "cadence") or []
        md += "\n\nCategory cadence (from stated cadence phrases; indicative):\n" + "\n".join(
            f"- {r['category']} (n={r['n']}): {r['verdict']}" for r in cad if not r["suppressed"])
        cand = df[df["need_mode"].isin(["planned_or_recurring", "reactive_breakdown", "deferred_or_avoided"])]
    elif qid == "Q3":
        md = count_table(df, "alts", multi=True, top=10, title="alternative mentioned") + "\n\n" + count_table(
            df, "repeat_signal", title="repeat signal")
        cand = df[df["alts"].map(lambda v: bool(set(v) - {"none"}))]
    elif qid == "Q4":
        md = (count_table(df[side == "non_repeat"], "nr", multi=True, top=10, title="non-repeat reason (non-repeaters)")
              + "\n\n" + count_table(df[side == "repeat"], "rp", multi=True, top=8, title="repeat reason (repeaters)"))
        cand = df[side.notna() & (df["nr"].map(bool) | df["rp"].map(bool))]
    elif qid == "Q5":
        md = count_table(df, "alts", multi=True, top=10, exclude=("none", "competitor_app"), title="off-app alternative")
        opp = con.execute("""SELECT theme_id, label, n_members, breadth_label FROM opportunities
                             WHERE ranking = 'nothing_went_wrong' ORDER BY rank""").fetchall()
        md += "\n\nReviewed 'nothing went wrong' themes (query-targeted items excluded): " + "; ".join(
            f"{t} {lab} (n={n}, {b})" for t, lab, n, b in opp)
        cand = df[df["alts"].map(lambda v: bool(set(v) & OFF_APP))]
    elif qid == "Q6":
        md = (f"Repeat side n={int((side == 'repeat').sum())}; non-repeat side n={int((side == 'non_repeat').sum())}.\n\n"
              + count_table(df[side == "repeat"], "rp", multi=True, top=8, title="repeaters: reasons to return")
              + "\n\n" + count_table(df[side == "non_repeat"], "nr", multi=True, top=8, title="non-repeaters: reasons")
              + "\n\n" + count_table(df[side.notna()].assign(side=side[side.notna()]), "side", title="side"))
        cand = df[side.notna() & (df["nr"].map(bool) | df["rp"].map(bool))].assign(side=side)
    elif qid == "Q7":
        groups = load_codebook().driver_groups()
        lines = []
        for col in ("service_category", "city_tier", "acquisition_channel"):
            for v, g in df.groupby(col):
                if v == "unknown" or len(g) < 10:
                    continue
                shares = {grp: g["nr"].map(lambda x: bool(set(x) & set(codes))).mean()
                          for grp, codes in groups.items() if grp in ("experience_failure", "fulfilment_failure",
                                                                      "nothing_went_wrong", "price")}
                lines.append(f"| {col}={v} | {len(g)} | " + " | ".join(f"{100 * s:.0f}%" for s in shares.values()) + " |")
        md = ("Driver-group share of items, by segment (segments with n >= 10; unknown excluded):\n\n"
              "| segment | n | experience_failure | fulfilment_failure | nothing_went_wrong | price |\n|---|---|---|---|---|---|\n"
              + "\n".join(lines))
        cand = df[(df["service_category"] != "unknown") & ((df["city_tier"] != "unknown")
                                                           | (df["acquisition_channel"] != "unknown"))]
    elif qid == "Q8":
        md = count_table(df, "pse", multi=True, top=10, title="post-service expectation")
        unc = _meta(con, "m6", "uncovered") or []
        opp = con.execute("""SELECT ranking, theme_id, label, n_members, breadth_label, lever FROM opportunities
                             WHERE ranking IN ('nothing_went_wrong', 'fulfilment_failure', 'experience_failure')
                               AND NOT constraint_flag AND rank <= 3 ORDER BY ranking, rank""").fetchall()
        md += "\n\nTop reviewed opportunities (M6, query-targeted items excluded):\n" + "\n".join(
            f"- {rk}: {t} {lab} (n={n}, {b})" for rk, t, lab, n, b, _ in opp)
        md += "\n\nCodes with evidence but no theme: " + "; ".join(f"{r['code']} ({r['ALL']})" for r in unc[:8])
        nww = set(load_codebook().driver_groups().get("nothing_went_wrong", []))   # read once, not per row
        cand = df[df["pse"].map(bool) | df["nr"].map(lambda v: bool(set(v) & nww))]
    else:
        raise KeyError(qid)
    return md, cand


def sample_quotes(cand: pd.DataFrame, qid: str, n: int = N_QUOTES) -> pd.DataFrame:
    """Verified quotes, deterministic, round-robin across sources (Q6: half repeaters, half non-repeaters)."""
    c = cand[cand["quote_status"] == "verified"].copy()
    c["_r"] = c["item_id"].map(lambda i: deterministic_rank(i, f"42-{qid}"))
    c = c.sort_values("_r")

    def rr(frame: pd.DataFrame, k: int) -> list[int]:
        buckets = {g: list(frame[frame["row_group"] == g].index) for g in ROW_GROUPS}
        out = []
        while len(out) < k and any(buckets.values()):
            for g in ROW_GROUPS:
                if buckets[g] and len(out) < k:
                    out.append(buckets[g].pop(0))
        return out

    if qid == "Q6" and "side" in c:
        idx = rr(c[c["side"] == "repeat"], n // 2) + rr(c[c["side"] == "non_repeat"], n - n // 2)
    else:
        idx = rr(c, n)
    return c.loc[idx]


# ----------------------------------------------------------------------------- prompt + checks

SYSTEM = f"""You write one section of a discovery research report about why Indian customers of Urban Company (UC), a \
home-services app, do or do not book again within 90 days. You receive a question, evidence tables computed from \
labelled public reviews and comments (counts per source and ALL, with sample sizes), bias caveats, and numbered \
customer quotes with item IDs.

Rules:
- Answer in at most {MAX_WORDS} words of plain English markdown (short paragraphs or bullets).
- Ground every claim in the evidence given. Cite item IDs in square brackets right after the claim, e.g. [1a2b3c4d]. \
Use only IDs from the quote list. Cite at least 3 items.
- When you quote a customer, copy the quote text EXACTLY from the list (or a shorter exact part of it) inside double \
quotes, followed by its ID. Never paraphrase inside quotation marks; never invent quotes.
- Report numbers only from the tables, with their sample size (e.g. "197 of 3,749 items"); say which source a pattern \
comes from and where sources disagree.
- Mention differences by segment where the evidence shows them, and state the most important bias caveat.
- confidence: high / medium / low, with a one-sentence reason (breadth of sources, sample size, bias).
Return JSON only: {{"answer": "...", "confidence": "high|medium|low", "confidence_reason": "..."}}"""


def build_user(qid: str, evidence_md: str, cav: list[str], quotes: pd.DataFrame) -> str:
    q = "\n".join(f"[{r.id8}] ({r.row_group}; codes: {', '.join((r.nr or [])[:3] + (r.rp or [])[:2]) or '-'}) "
                  f"\"{r.evidence_quote}\"" for r in quotes.itertuples())
    return (f"Question {qid}: {QUESTIONS[qid]}\n\nEvidence tables:\n{evidence_md}\n\nBias caveats:\n"
            + "\n".join(f"- {c}" for c in cav) + f"\n\nCustomer quotes ({len(quotes)}):\n{q}")


def word_count(text: str) -> int:
    return len(CITE_RX.sub("", text).split())


def make_validator(valid_ids: set[str]):
    def check(a: Answer) -> str | None:
        cites = set(CITE_RX.findall(a.answer))
        bad = cites - valid_ids
        if bad:
            return f"citations not in the quote list: {sorted(bad)}"
        if len(cites) < 3:
            return "cite at least 3 item IDs from the quote list"
        if word_count(a.answer) > MAX_WORDS + 20:
            return f"answer has {word_count(a.answer)} words; the limit is {MAX_WORDS}"
        return None
    return check


def _sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\-*\"“])|\n+", text) if s.strip()]


def _is_term(q: str, terms: str) -> bool:
    """A quoted phrase with no citation may be a label / theme / code name taken from the evidence given."""
    n = re.sub(r"[^a-z0-9 ]+", " ", q.lower()).split()
    t = " " + " ".join(re.sub(r"[^a-z0-9 ]+", " ", terms.lower().replace("_", " ")).split()) + " "
    return bool(n) and len(n) <= 8 and f" {' '.join(n)} " in t


def verify_answer(answer: str, texts: dict[str, str], terms: str = "") -> tuple[str, list[dict], list[dict]]:
    """Check every quoted snippet and citation. In a sentence that cites items, each quote must be verbatim (fuzzy
    >= 90, <= 25 words) in a cited item; in a sentence without citations, a quote must be verbatim in some evidence
    item or be a label/term from the evidence given (`terms`). Failing sentences are cut from the ORIGINAL text, so
    the answer's formatting is kept. Returns (cleaned answer, verified customer quotes, stripped sentences)."""
    quotes, stripped, out = [], [], answer
    for sent in _sentences(answer):
        cites = [c for c in CITE_RX.findall(sent) if c in texts]
        unknown = [c for c in CITE_RX.findall(sent) if c not in texts]
        problem = f"unknown citation(s) {unknown}" if unknown else None
        found = []
        for q in ([] if problem else QUOTE_RX.findall(sent)):
            if len(q.split()) > QUOTE_MAX_WORDS:
                problem = f"quote over {QUOTE_MAX_WORDS} words"
                break
            hit = next((c for c in (cites or list(texts)) if verify_quote(q, texts[c])[0]), None)
            if hit:
                found.append({"item": hit, "quote": q})
            elif not cites and terms and _is_term(q, terms):
                continue
            else:
                problem = f"quote not found verbatim: {q[:80]!r}"
                break
        if problem:
            stripped.append({"sentence": sent, "problem": problem})
            out = out.replace(sent, "", 1)
        else:
            quotes += found
    out = re.sub(r"(?m)^[ \t]*[-*][ \t]*$\n?", "", out)          # bullets left empty
    out = re.sub(r"[ \t]{2,}", " ", out)
    out = re.sub(r"\n{3,}", "\n\n", out).strip()
    return out, quotes, stripped


# ----------------------------------------------------------------------------- run


def answer_question(con: duckdb.DuckDBPyConnection, cfg, env, df: pd.DataFrame, qid: str, provider=None) -> dict:
    from engine.corrections import log_correction
    from engine.llm import LLMClient

    md, cand = question_evidence(con, df, qid)
    quotes = sample_quotes(cand, qid)
    cav = caveats(con, df, qid)
    user = build_user(qid, md, cav, quotes)
    full_ids = dict(zip(quotes["id8"], quotes["item_id"]))
    texts = {r.id8: r.text_clean for r in quotes.itertuples()}
    client = LLMClient(con, provider=provider, env=env, config=cfg)
    res = client.complete_json(schema=Answer, system=SYSTEM, user=user, task=f"discovery_{qid}",
                               prompt_version=PROMPT_VERSION, tier="smart", max_tokens=6000,
                               validate=make_validator(set(full_ids)))
    themes = " ".join(r[0] for r in con.execute("SELECT label FROM themes WHERE status = 'accepted'").fetchall())
    clean, vquotes, stripped = verify_answer(res.answer, texts, terms=f"{md} {themes} {' '.join(cav)}")
    for s in stripped:
        log_correction(con, category="hallucination", target_type="discovery_answer", target_id=qid,
                       ai_output=s["sentence"][:500], human_change="Sentence removed from the published answer.",
                       reason=f"automatic quote/citation check: {s['problem']}",
                       impact="Claim not shown; answer keeps only verified quotes.")
    cites = sorted(set(CITE_RX.findall(clean)))
    row = {"question_id": qid, "question": QUESTIONS[qid], "answer": clean, "confidence": res.confidence,
           "confidence_reason": res.confidence_reason,
           "citations_json": json.dumps({c: full_ids[c] for c in cites if c in full_ids}),
           "quotes_json": json.dumps(vquotes), "stripped_json": json.dumps(stripped),
           "caveats": "\n".join(cav), "evidence_md": md, "model": client.model_for("smart"),
           "cost_usd": client.stats.cost_usd, "created_at": utcnow()}
    con.execute("INSERT OR REPLACE INTO discovery_answers VALUES (" + ", ".join("?" * len(row)) + ")", list(row.values()))
    return {**row, "stats": client.stats}


def report_markdown(con: duckdb.DuckDBPyConnection) -> str:
    rows = con.execute("SELECT * FROM discovery_answers ORDER BY question_id").df()
    L = ["# Discovery report: why customers do or don't book again\n",
         "_Each answer was written by the SMART model from code-retrieved evidence; every quote was checked against "
         "the corpus and unverifiable sentences were removed (logged in the corrections log). Citations are item IDs._\n"]
    for r in rows.itertuples():
        cites = json.loads(r.citations_json)
        L += [f"## {r.question_id}. {r.question}\n", r.answer + "\n",
              f"**Confidence:** {r.confidence}: {r.confidence_reason}\n",
              "**Bias caveats (computed):**\n" + "\n".join(f"- {c}" for c in r.caveats.split("\n")) + "\n",
              f"_Citations: {', '.join(cites)} · stripped sentences: {len(json.loads(r.stripped_json))}_\n"]
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    from engine import db
    from engine.config import get_config, get_env
    from engine.llm import BudgetGuard, RunLogger

    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--only", default=",".join(QUESTIONS))
    args = ap.parse_args(argv)
    cfg, env = get_config(), get_env()
    con = db.connect()
    db.init_db(con)
    try:
        df = corpus(con)
        qids = [q.strip() for q in args.only.split(",")]
        if args.plan:
            sys_t = len(SYSTEM) // 4
            for q in qids:
                md, cand = question_evidence(con, df, q)
                quotes = sample_quotes(cand, q)
                u = build_user(q, md, caveats(con, df, q), quotes)
                print(f"{q}: candidates {len(cand)}, quotes {len(quotes)} "
                      f"({quotes['row_group'].value_counts().to_dict()}), ~{sys_t + len(u) // 4} input tokens")
            return 0
        if args.report:
            spent = con.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM runs WHERE stage = 'discovery_report'").fetchone()[0]
            BudgetGuard.run_limit(max(0.0, REPORT_CAP_USD - spent))
            for q in qids:
                with RunLogger(con, "discovery_report") as run:
                    r = answer_question(con, cfg, env, df, q)
                    run.client = type("H", (), {"stats": r["stats"]})()
                    run.counts = {"question": int(q[1:]), "citations": len(json.loads(r["citations_json"])),
                                  "stripped": len(json.loads(r["stripped_json"]))}
                print(f"{q}: {r['confidence']}, {len(json.loads(r['citations_json']))} citations, "
                      f"{len(json.loads(r['stripped_json']))} stripped, ${r['stats'].cost_usd:.4f}")
            BudgetGuard.run_limit(None)
            out = cfg.resolve(cfg.paths.exports_dir) / "discovery_report.md"
            out.write_text(report_markdown(con), encoding="utf-8")
            print(f"wrote {out}")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
