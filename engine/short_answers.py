"""Plain-English "short answers" for the 8 discovery questions (UI polish, owner-approved; Haiku, cap $0.25, cached).

Haiku sees ONLY numbers already computed by code (synthesis.question_evidence on the current data, i.e. after the
creator-reply exclusion), the computed caveats, and quotes that were verified word-for-word earlier. Checks before
anything is stored:
- every number in the short answer must appear in the evidence given (no invented numbers);
- no finding on fewer than 10 reviews ("3 of 4" is rejected);
- no internal code names (snake_case);
- each translated quote must be one of the given quotes, character for character, and is re-verified against the
  review text.

    python -m engine.short_answers [--only Q1,Q3]
"""

from __future__ import annotations

import argparse
import json
import re
import sys

import duckdb
from pydantic import BaseModel

from engine.synthesis import NON_REPEAT_SIDE, QUESTIONS, REPEAT_SIDE, caveats, corpus, question_evidence

PROMPT_VERSION = "short-answer-v3"
CAP_USD = 0.25
NUM_RX = re.compile(r"(?<![\w.])(\d[\d,]*(?:\.\d+)?)(%?)")
SMALL_RX = re.compile(r"\b(\d[\d,]*)\s+(?:of|out of)\s+(\d[\d,]*)\b")
SNAKE_RX = re.compile(r"\b[a-z]+_[a-z0-9_]+\b")


class Translation(BaseModel):
    quote: str
    english: str


class ShortAnswer(BaseModel):
    short_answer: str
    implication: str
    interview_check: str
    translations: list[Translation] = []


SYSTEM = """You turn evidence about Urban Company (an Indian home-services app) into plain English for non-technical \
readers. You receive one research question, evidence tables computed by code from public reviews (counts with sample \
sizes), bias caveats, and verified customer quotes.

Write JSON only:
{"short_answer": "...", "implication": "...", "interview_check": "...", "translations": [{"quote": "...", "english": "..."}]}

- short_answer: 2 or 3 plain sentences that directly answer the question. Use at most 3 numbers, copied exactly from \
the tables (e.g. "21%" or "770 of 3,653 reviews"). Never state a finding based on fewer than 10 reviews. No jargon, \
no code names with underscores, no quotation marks, no item IDs.
  Describe each percentage with exactly the base its table uses (for example "7% of all 3,653 reviews", or "35% of non-brand YouTube comments"); never re-base a number. Say "most" only for a share above 50%. If you use a Reddit or Trustpilot figure, say "(small sample)" right after it.
- implication: ONE sentence: what this means for getting customers to book again within 90 days.
- interview_check: ONE sentence: what customer interviews still need to check, because public reviews can't show it.
- translations: for every quote that is in Hindi or Hinglish (not plain English), give the quote copied EXACTLY and a \
natural English translation. Leave out English quotes."""


def side_counts(df) -> dict:
    s = df["repeat_signal"]
    return {"n": len(df), "repeat": int(s.isin(REPEAT_SIDE).sum()), "non_repeat": int(s.isin(NON_REPEAT_SIDE).sum()),
            "will_not": int((s == "will_not_repeat").sum()), "did_not": int((s == "did_not_repeat").sum()),
            "switched": int((s == "switched_to_alternative").sum())}


def base_note(qid: str, sc: dict) -> str:
    """Why bases differ between questions (computed, not written by the model)."""
    n = f"{sc['n']:,}"
    if qid == "Q3":
        return (f"Base: all {n} reviews the AI read. ‘Won't book again’ ({sc['will_not']:,}) is one answer to “will "
                f"they come back?”; questions 4 and 6 instead use everyone on the not-coming-back side "
                f"({sc['non_repeat']:,} = didn't book again {sc['did_not']:,} + won't {sc['will_not']:,} + switched "
                f"{sc['switched']:,}).")
    if qid in ("Q4", "Q6"):
        return (f"Base: the {sc['non_repeat']:,} reviews on the not-coming-back side (didn't book again "
                f"{sc['did_not']:,}, won't {sc['will_not']:,}, switched {sc['switched']:,}) and the {sc['repeat']:,} on "
                f"the coming-back side, out of {n} reviews the AI read. Question 3 counts only ‘won't book again’.")
    return f"Base: the {n} reviews the AI read (current period), unless a table says otherwise."


def _numbers(text: str) -> set[str]:
    return {m.group(1).replace(",", "") + m.group(2) for m in NUM_RX.finditer(text)}


def make_validator(evidence: str, quotes: list[str]):
    allowed = _numbers(evidence) | {n.rstrip("%") for n in _numbers(evidence)}

    def check(a: ShortAnswer) -> str | None:
        sents = [s for s in re.split(r"(?<=[.!?])\s+", a.short_answer.strip()) if s]
        if not 2 <= len(sents) <= 3:
            return f"short_answer must be 2 or 3 sentences (got {len(sents)})"
        for num in _numbers(a.short_answer):
            if num not in allowed and num.rstrip("%") not in allowed and num not in {"90", "2", "3", "1"}:
                return f"number {num} is not in the evidence tables; use only numbers from the tables"
        majority = re.compile(r"\bmost (?:reviews|customers|people|bookings|comments|users)\b", re.I)
        for sent in sents:
            if majority.search(sent):
                pcts = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)%", sent)]
                if pcts and max(pcts) <= 50:
                    return "say 'most' only for a share above 50%"
            if re.search(r"\b(?:Reddit|Trustpilot)\b", sent) and "%" in sent and "small sample" not in sent:
                return "add '(small sample)' after any Reddit or Trustpilot figure"
        for f in (a.implication, a.interview_check):
            if majority.search(f):
                return "implication and interview_check must not claim what 'most' people do"
        for k, n in SMALL_RX.findall(a.short_answer):
            if int(n.replace(",", "")) < 10:
                return f"'{k} of {n}' is based on fewer than 10 reviews; do not state it"
        for f in (a.short_answer, a.implication, a.interview_check):
            if SNAKE_RX.search(f) or '"' in f or "“" in f:
                return "no code names with underscores and no quotation marks"
        for t in a.translations:
            if t.quote not in quotes:
                return f"translation quote must be copied exactly from the list: {t.quote[:60]}"
        return None
    return check


def generate(con: duckdb.DuckDBPyConnection, cfg, env, qids: list[str], provider=None) -> list[dict]:
    from engine.llm import LLMClient
    from engine.preprocess import evidence_verified

    df = corpus(con)
    sc = side_counts(df)
    client = LLMClient(con, provider=provider, env=env, config=cfg)
    out = []
    for qid in qids:
        md, _ = question_evidence(con, df, qid)
        cav = caveats(con, df, qid)
        stored = con.execute("SELECT quotes_json, citations_json FROM discovery_answers WHERE question_id = ?",
                             [qid]).fetchone()
        quotes = [q["quote"] for q in json.loads(stored[0])] if stored else []
        cites = json.loads(stored[1]) if stored else {}
        user = (f"Question: {QUESTIONS[qid]}\n\nEvidence tables (computed by code; {base_note(qid, sc)}):\n{md}\n\n"
                "Caveats:\n" + "\n".join(f"- {c}" for c in cav) + "\n\nVerified quotes:\n"
                + "\n".join(f"- {q}" for q in quotes))
        res = client.complete_json(schema=ShortAnswer, system=SYSTEM, user=user, task=f"short_answer_{qid}",
                                   prompt_version=PROMPT_VERSION, tier="fast", max_tokens=3000,
                                   validate=make_validator(md + " " + " ".join(cav) + " " + base_note(qid, sc), quotes))
        # re-run the word-for-word check of every quote against the (re-redacted) review text
        texts = dict(con.execute("SELECT item_id, text_clean FROM items WHERE item_id IN (SELECT UNNEST(?))",
                                 [list(cites.values())]).fetchall())
        qcheck = {q: any(evidence_verified(q, t) for t in texts.values()) for q in quotes}
        out.append({"question_id": qid, "short_answer": res.short_answer, "implication": res.implication,
                    "interview_check": res.interview_check,
                    "translations_json": json.dumps({t.quote: t.english for t in res.translations}, ensure_ascii=False),
                    "quote_check_json": json.dumps(qcheck, ensure_ascii=False), "base_note": base_note(qid, sc),
                    "evidence_md": md, "n_items": sc["n"], "model": client.model_for("fast"), "approved": False})
    return out, client.stats


def supplementary(con: duckdb.DuckDBPyConnection, df) -> str:
    """Extra figures computed by code that owner-written answers may cite (bases the tables don't show)."""
    side = df["repeat_signal"]
    non = df[side.isin(NON_REPEAT_SIDE)]
    pse = df["pse"].map(lambda v: [x for x in (v or []) if x != "none"])
    stated = df["need_mode"].isin(["reactive_breakdown", "planned_or_recurring", "deferred_or_avoided"])
    reactive = int((df["need_mode"] == "reactive_breakdown").sum())
    pg = {r["group"]: r for r in json.loads(con.execute(
        "SELECT value_json FROM source_meta WHERE source = 'm6' AND key = 'play_group_bias'").fetchone()[0])}
    a00 = con.execute("SELECT reach_balanced FROM opportunities WHERE theme_id = 'v3:A00'").fetchone()[0]
    no_alt = non["alts"].map(lambda v: not [x for x in (v or []) if x != "none"])
    rem_ask = int(df["pse"].map(lambda v: "reminder_for_next_service" in (v or [])).sum())
    rem_back = int(df["rp"].map(lambda v: "reminder_or_habit" in (v or [])).sum())
    alts_any = df["alts"].map(lambda v: bool([x for x in (v or []) if x != "none"]))
    return (f"Reviews with any post-service expectation: {int(pse.map(bool).sum())} of {len(df):,} "
            f"({pse.map(bool).mean():.0%}). Reviews stating how the need arose: {int(stated.sum())}; reactive "
            f"{reactive} = {reactive / stated.sum():.0%} of those. Not-coming-back side: {len(non)}; naming no "
            f"alternative: {int(no_alt.sum())} ({no_alt.mean():.0%}). Play 'something went wrong with the service' "
            f"after bias correction: {pg['experience_failure']['reweighted']:.0%} "
            f"({pg['experience_failure']['reweighted']:.1%}). Last-minute cancellations: "
            f"{a00:.0%} of reviews that give a reason (bias-adjusted). Reminder for next service asked: {rem_ask}; "
            f"reminder brought them back: {rem_back}. "
            f"Reviews that say how the need arose: {stated.mean():.0%} of all. Reviews naming any alternative: "
            f"{int(alts_any.sum())} ({alts_any.mean():.0%}). Known city size: {int((df['city_tier'] != 'unknown').sum())}; "
            f"known household type: {int(df['household_type'].map(lambda v: not set(v or []) <= {'unknown'}).sum())}; "
            f"known way of finding Urban Company: {int((df['acquisition_channel'] != 'unknown').sum())}.")


def owner_answers(con: duckdb.DuckDBPyConnection, path) -> list[dict]:
    """Check owner-written short answers (numbers in evidence, no n < 10 finding, 'most' rule, quotes re-verified)."""
    import yaml

    from engine.preprocess import evidence_verified

    data = yaml.safe_load(open(path, encoding="utf-8"))["answers"]
    df = corpus(con)
    sc = side_counts(df)
    sup = supplementary(con, df)
    out = []
    for qid, a in data.items():
        md, _ = question_evidence(con, df, qid)
        cav = caveats(con, df, qid)
        stored = con.execute("SELECT quotes_json, citations_json, implication, interview_check FROM discovery_short "
                             "JOIN discovery_answers USING (question_id) WHERE question_id = ?", [qid]).fetchone()
        quotes = [q["quote"] for q in json.loads(stored[0])]
        cites = json.loads(stored[1])
        sa = ShortAnswer(short_answer=a["short_answer"], implication=a.get("implication", stored[2]),
                         interview_check=a.get("cant_show", stored[3]))
        conf = a.get("confidence_reason")
        problems = []
        evidence = md + " " + " ".join(cav) + " " + base_note(qid, sc) + " " + sup
        allowed = _numbers(evidence) | {n.rstrip("%") for n in _numbers(evidence)}
        every = " ".join([sa.short_answer, sa.implication, sa.interview_check, conf or ""])
        for num in _numbers(every):
            if num not in allowed and num.rstrip("%") not in allowed and num not in {"90"}:
                problems.append(f"number {num} not in the evidence")
        if re.search(r"\binterview", every, re.I):
            problems.append("mentions interviews")
        for k, n in SMALL_RX.findall(sa.short_answer):
            if int(n.replace(",", "")) < 10:
                problems.append(f"'{k} of {n}' is on fewer than 10 reviews")
        majority = re.compile(r"\bmost (?:reviews|customers|people|bookings|comments|users)\b", re.I)
        for sent in re.split(r"(?<=[.!?])\s+", sa.short_answer):
            pcts = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)%", sent)]
            if majority.search(sent) and pcts and max(pcts) <= 50:
                problems.append(f"'most' with a share of 50% or less: {sent[:60]}")
        texts = dict(con.execute("SELECT item_id, text_clean FROM items WHERE item_id IN (SELECT UNNEST(?))",
                                 [list(cites.values())]).fetchall())
        qcheck = {q: any(evidence_verified(q, t) for t in texts.values()) for q in quotes}
        out.append({"question_id": qid, "short_answer": sa.short_answer, "implication": sa.implication,
                    "interview_check": sa.interview_check, "confidence_reason": conf, "problems": problems,
                    "quote_check": qcheck})
    return out


def store_owner(con: duckdb.DuckDBPyConnection, rows: list[dict]) -> None:
    con.execute("ALTER TABLE discovery_short ADD COLUMN IF NOT EXISTS confidence_reason VARCHAR")
    for r in rows:
        con.execute("""UPDATE discovery_short SET short_answer = ?, implication = ?, interview_check = ?,
                              confidence_reason = ?, quote_check_json = ?, model = 'owner-written', approved = FALSE
                       WHERE question_id = ?""",
                    [r["short_answer"], r["implication"], r["interview_check"], r["confidence_reason"],
                     json.dumps(r["quote_check"], ensure_ascii=False), r["question_id"]])


def store(con: duckdb.DuckDBPyConnection, rows: list[dict]) -> None:
    from engine.collectors.base import utcnow
    for r in rows:
        r = {**r, "created_at": utcnow()}
        con.execute(f"INSERT OR REPLACE INTO discovery_short ({', '.join(r)}) VALUES ({', '.join('?' * len(r))})",
                    list(r.values()))


def main(argv: list[str] | None = None) -> int:
    from engine import db
    from engine.config import get_config, get_env
    from engine.llm import BudgetGuard, RunLogger

    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=",".join(QUESTIONS))
    ap.add_argument("--approve", action="store_true", help="mark the stored short answers as approved by the owner")
    ap.add_argument("--owner", action="store_true", help="load and check engine/owner_short_answers.yaml (no LLM)")
    args = ap.parse_args(argv)
    cfg, env = get_config(), get_env()
    con = db.connect()
    db.init_db(con)
    try:
        if args.approve:
            con.execute("UPDATE discovery_short SET approved = TRUE")
            print("approved")
            return 0
        if args.owner:
            from pathlib import Path
            rows = owner_answers(con, Path(__file__).with_name("owner_short_answers.yaml"))
            bad = [(r["question_id"], p) for r in rows for p in r["problems"]]
            bad += [(r["question_id"], f"quote not found word-for-word: {q[:50]}") for r in rows
                    for q, ok in r["quote_check"].items() if not ok]
            for r in rows:
                print(f"\n{r['question_id']}: {r['short_answer']}\n  → {r['implication']}\n  ? {r['interview_check']}"
                      f"\n  checks: {'OK' if not r['problems'] else r['problems']}; quotes re-checked "
                      f"{sum(r['quote_check'].values())}/{len(r['quote_check'])}")
            if bad:
                print("\nNOT stored; fix these first:", bad)
                return 1
            store_owner(con, rows)
            print("\nstored as drafts (not approved); no AI calls")
            return 0
        spent = con.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM runs WHERE stage = 'short_answers'").fetchone()[0]
        BudgetGuard.run_limit(max(0.0, CAP_USD - spent))
        with RunLogger(con, "short_answers") as run:
            rows, stats = generate(con, cfg, env, [q.strip() for q in args.only.split(",")])
            run.client = type("H", (), {"stats": stats})()
            run.counts = {"questions": len(rows)}
        BudgetGuard.run_limit(None)
        store(con, rows)
        for r in rows:
            bad = [q for q, ok in json.loads(r["quote_check_json"]).items() if not ok]
            print(f"\n{r['question_id']}: {r['short_answer']}\n  → {r['implication']}\n  ? {r['interview_check']}"
                  f"\n  translations {len(json.loads(r['translations_json']))}, quotes failing re-check {len(bad)}")
        print(f"\ncost ${stats.cost_usd:.4f} (cap ${CAP_USD})")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
