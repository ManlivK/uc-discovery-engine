"""AI Evidence Log export (Section 12): exports/ai_evidence_log.md.

Sections: sources & volume, measured bias, labelling model comparison, model calibration, driver groups,
bias handling, corrections log, golden set & agreement, self-consistency, known limitations. Also written as .docx. Everything is generated from the database (no hand-typed numbers).

CLI:  python -m engine.evidence_log
"""

from __future__ import annotations

import json
import sys

import duckdb
import pandas as pd

from engine.bias_notes import evidence_notes, play_negativity_bias
from engine.ledger import ledger_df, ledger_notes


def build(con: duckdb.DuckDBPyConnection) -> str:
    L = ["# AI Evidence Log: UC Repeat-Booking Discovery Engine\n",
         "_Generated from the engine database. Customer text appears only in redacted form._\n"]
    L.append(brief_markdown(con))
    L.append(key_figures_markdown(con))
    L.append(actions_markdown(con))

    L.append("## 1. Sources & volume\n")
    led = ledger_df(con)
    cols = [c for c in ["source", "method", "earliest", "latest", "items_stored", "label_eligible", "after_dedupe",
                        "after_relevance", "dropped_irrelevant", "dropped_non_india", "speaker_customer",
                        "label_sample", "labelled", "label_model"] if c in led.columns]
    led = led.copy()
    for c in ("earliest", "latest"):
        if c in led.columns:
            led[c] = led[c].astype(str).str[:10]
    led = led[cols].fillna("").rename(columns=lambda c: c.replace("_", " "))
    L.append(led.to_markdown(index=False))
    for src, note in ledger_notes(con):
        L.append(f"\n- **{src}**: {note}")
    L.append("")
    L.append(audit_markdown(con))

    notes = evidence_notes(con)
    play_negativity_bias(con) if "play_negativity_bias" not in notes else None
    L.append("## 2. Measured bias\n")
    if "play_negativity_bias" in notes:
        L.append(notes["play_negativity_bias"]["summary"] + "\n")

    L.append("## 3. Labelling model comparison (Milestone 4 review)\n")
    if "label_model_comparison" in notes:
        L.append(notes["label_model_comparison"]["summary"] + "\n")

    if "model_calibration" in notes:
        L.append(notes["model_calibration"]["markdown"].replace("## Model calibration", "## 4. Model calibration") + "\n")

    if "driver_groups" in notes:
        L.append(notes["driver_groups"]["markdown"].replace("## Non-repeat driver groups", "## 4b. Non-repeat driver groups") + "\n")

    if "bias_handling" in notes:
        L.append(notes["bias_handling"]["markdown"] + "\n")

    L.append("## 5. Corrections log\n")
    corr = con.execute("""SELECT CAST(created_at AS DATE) AS date, category, target_id, ai_output, human_change, impact
                          FROM corrections_log ORDER BY created_at""").df()
    L.append(f"{len(corr)} corrections in total (the app's ‘How we know it's right’ page shows the same count).\n")
    for r in corr.itertuples():
        L.append(f"- **{str(r.date)[:10]} · {r.category}** (`{r.target_id}`)  \n  AI/pipeline output: {r.ai_output}  \n"
                 f"  Change: {r.human_change}  \n  Impact: {r.impact}")
    from engine.validation import agreement, agreement_markdown, consistency_markdown

    L.append("")
    L.append(agreement_markdown(agreement(con)))
    L.append(agreement_before_after_markdown(con))
    L.append(failures_markdown(con))
    L.append(codebook_notes_markdown())
    L.append(consistency_markdown(notes_m8(con).get("consistency")))
    L.append(limitations_markdown(con))
    return export_clean("\n".join(L))


# Export-time wording fixes. Stored data is untouched; these change only how the log reads.
# privacy: no real first names in the log, not even ones quoted as examples (patterns avoid spelling them out)
EXPORT_REPLACEMENTS = [
    (r"\(except names that are everyday words, e\.g\. [^)]*\)", "(except names that are everyday words, e.g. [names])"),
    (r"\(stoplist, e\.g\. common words like '[^']*' that the model mis-tagged as names, and bare surnames;",
     "(stoplist: everyday words the model mistook for names (e.g. family words, common first names used as words), "
     "and bare surnames;"),
]


def export_clean(md: str) -> str:
    import re

    for pat, new in EXPORT_REPLACEMENTS:
        md = re.sub(pat, lambda _m, n=new: n, md)
    md = re.sub(r"\binterviews needed\b", "primary research needed", md, flags=re.I)
    md = re.sub(r"\b(\d{4}-\d{2}-\d{2})[ T]\d{2}:\d{2}:\d{2}(\.\d+)?\b", r"\1", md)   # dates only
    return md


def notes_m8(con: duckdb.DuckDBPyConnection) -> dict:
    return {k: json.loads(v) for k, v in con.execute(
        "SELECT key, value_json FROM source_meta WHERE source = 'm8'").fetchall()}


def limitations_markdown(con: duckdb.DuckDBPyConnection) -> str:
    """Known limitations, each computed from stored facts (no hand-typed numbers)."""
    def meta(src, key):
        r = con.execute("SELECT value_json FROM source_meta WHERE source = ? AND key = ?", [src, key]).fetchone()
        return json.loads(r[0]) if r else {}

    w = meta("m6", "weights")
    n_lab = con.execute("""SELECT source, COUNT(*) FROM items WHERE label_sample IS NOT NULL AND drop_reason IS NULL
                           AND period = 'current' GROUP BY 1""").fetchall()
    n_lab = dict(n_lab)
    cad = meta("m6", "cadence")
    cad_n = sum(r.get("cadence_phrases", 0) for r in cad) if isinstance(cad, list) else None
    nodes = {r["node"]: r for r in meta("m6", "nodes")} if meta("m6", "nodes") else {}
    golden = con.execute("SELECT COUNT(DISTINCT item_id) FROM human_labels").fetchone()[0]
    qd = con.execute("SELECT COUNT(*) FROM opportunities WHERE query_driven").fetchone()[0] if con.execute(
        "SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'opportunities'").fetchone()[0] else 0
    L = ["## 8. Known limitations\n"]
    if w:
        L.append(f"- **Complaint-heavy Play sample:** the {w['n']:,} labelled Play reviews have an effective n of "
                 f"{w['n_eff']:.0f} after reweighting to the public star histogram (weights {w['w_min']:.2f}-{w['w_max']:.2f}).")
    L.append("- **App Store** has no public star histogram, so it stays raw (not reweighted).")
    L.append(f"- **Search-query design:** YouTube and Reddit items partly come from our own topic-targeted queries; "
             f"{qd} theme(s) are flagged query-driven, and their scored reach excludes those items.")
    L.append(f"- **Small hand-picked sources:** Reddit {n_lab.get('reddit', 0)} items (hand-picked, brand-heavy), "
             f"Trustpilot {n_lab.get('trustpilot', 0)} items.")
    fast = con.execute("""SELECT AVG(CASE WHEN label_model ILIKE '%haiku%' THEN 1.0 ELSE 0 END) FROM items
                          WHERE label_sample IS NOT NULL AND drop_reason IS NULL AND period = 'current'""").fetchone()[0]
    L.append(f"- **Model under-count:** Haiku labels {fast:.0%} of items and under-counts 'nothing went wrong' reasons "
             "versus Sonnet (calibration, section 4); raw numbers are reported, calibrated estimates are notes only.")
    L.append("- **Label versions:** stored labels use the label-v1 prompt; codebook-v2 codes exist only through "
             "owner-reviewed themes until items are re-labelled.")
    if cad_n is not None:
        L.append(f"- **Cadence evidence is sparse:** {cad_n} stated cadence phrases across all categories; verdicts "
                 "are indicative.")
    if "N4" in nodes:
        L.append(f"- **N4 (recognising the need and its timing)** has the highest leverage weight but only "
                 f"{nodes['N4']['ALL']['k']} supporting items: public text barely shows it (primary research needed).")
    L.append("- **Segments:** city tier, household type and acquisition channel are unknown for most items.")
    L.append(f"- **Golden set:** {golden} of 20 items owner-labelled; agreement statistics on n <= 20 are indicative.")
    L.append("- **Weights are assumptions:** metric leverage and score weights are owner-approved starting points "
             "(editable), not measurements.")
    return "\n".join(L) + "\n"


def to_docx(md: str, path) -> None:
    """Minimal markdown -> .docx: headings, bullets, tables, paragraphs (bold/code markers removed)."""
    import re

    from docx import Document

    def plain(t: str) -> str:
        # strip bold/italic/code markers only; underscores inside words (items_stored, repeat_signal) are kept
        t = re.sub(r"\*\*|`", "", t)
        t = re.sub(r"(?<![\w*])\*(?=\S)|(?<=\S)\*(?![\w*])", "", t)
        t = re.sub(r"(?<!\w)_(?=\S)|(?<=\S)_(?!\w)", "", t)
        return t.replace("  \n", " ")

    from docx.enum.text import WD_BREAK

    from docx.shared import Inches, Pt

    doc = Document()
    for s in doc.sections:
        s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(0.75)
    normal = doc.styles["Normal"]
    normal.font.size = Pt(10)
    normal.paragraph_format.space_after = Pt(3)
    for name, size in (("Heading 1", 16), ("Heading 2", 13), ("Heading 3", 11), ("Heading 4", 10)):
        st = doc.styles[name]
        st.font.size = Pt(size)
        st.paragraph_format.space_before = Pt(8)
        st.paragraph_format.space_after = Pt(3)
    doc.styles["List Bullet"].paragraph_format.space_after = Pt(1)
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        ln = lines[i]
        if ln.strip() == "<!-- pagebreak -->":
            doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)
            i += 1
            continue
        if ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[-| :]+\|$", lines[i + 1].strip()):
            body = []
            for x in lines[i + 2:]:                 # only this table's own consecutive rows
                if not x.startswith("|"):
                    break
                body.append(x)
            rows = [ln] + body
            i += 2 + len(body)
            cells = [[plain(c.strip()) for c in r.strip().strip("|").split("|")] for r in rows]
            t = doc.add_table(rows=len(cells), cols=len(cells[0]))
            t.style = "Table Grid"
            for r, row in enumerate(cells):
                for c, val in enumerate(row[:len(cells[0])]):
                    cell = t.cell(r, c)
                    cell.text = val
                    for para in cell.paragraphs:
                        para.paragraph_format.space_after = Pt(0)
                        for run in para.runs:
                            run.font.size = Pt(8.5)
                            run.bold = r == 0 or row[0] == "Total" or None
            continue
        m = re.match(r"^(#{1,4}) (.*)", ln)
        if m:
            doc.add_heading(plain(m.group(2)), level=len(m.group(1)))
        elif re.match(r"^\s*[-*] ", ln):
            doc.add_paragraph(plain(re.sub(r"^\s*[-*] ", "", ln)), style="List Bullet")
        elif ln.strip().startswith(">"):
            doc.add_paragraph(plain(ln.strip().lstrip("> ")), style="Quote")
        elif ln.strip():
            doc.add_paragraph(plain(ln))
        i += 1
    doc.save(str(path))


def main() -> int:
    from engine import db
    from engine.config import get_config

    cfg = get_config()
    con = db.connect()
    db.init_db(con)
    try:
        md = build(con)
    finally:
        con.close()
    out = cfg.resolve(cfg.paths.exports_dir) / "ai_evidence_log.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md, encoding="utf-8")
    to_docx(md, out.with_suffix(".docx"))
    print(f"wrote {out} ({len(md):,} chars) and {out.with_suffix('.docx').name}")
    return 0




# ----------------------------------------------------------------------------- UI-polish additions (shared with the app)

AI_FAILED = ("AI wrong", "AI over-tagged", "AI misfit", "AI inconsistent", "AI double-coded", "AI guessed",
             "upstream error", "Context gap")
FAILED_CATEGORIES = ("hallucination", "privacy", "bias", "wrong_label", "pipeline_bug", "ambiguous_entity")

CODEBOOK_NOTES = [
    ("Redo flag definition is too wide",
     "The definition of is_redo_or_warranty_or_followup includes ‘refund disputes’, so the AI flagged a genuine 2026 "
     "repeat booking (with an old 2023 cancellation fee on the bill) as a redo (golden item 7d5d312c). The flag should "
     "mean only a redo, warranty or follow-up visit."),
    ("Missing code: requested_service_not_offered",
     "A happy customer asked for a service Urban Company doesn't offer (men's eyebrows, golden item 3e39691b). No code "
     "fits, so it fell into other_emergent. A ‘requested service not offered’ code would capture this unmet need."),
    ("pro_behaviour_or_punctuality is over-tagged",
     "The AI used it for cancellations where no professional behaved badly (UC cancelled because no maids were "
     "available; golden items 77fc5e7f, 3e329089). Those belong to slot/peak unavailability or last-minute cancellation."),
    ("‘Highly recommended’ is handled inconsistently",
     "Golden item 3 (2aca374d, ‘highly recommended’) got repeat signal ‘unknown’ from the AI, while golden item 19 "
     "(e1a1828f, a similar happy recommendation) got ‘will repeat’. A recommendation is not a stated rebooking; the rule "
     "should be written into the codebook so both are ‘unknown’ unless rebooking is stated."),
    ("The title can mislead the human labeller",
     "In a3c61f53 the owner labelled from the video title (the creator crying), not the comment; in 704ef1d7 the owner "
     "never saw the Reddit thread title the AI saw. The labelling page now shows the thread title, and labellers are "
     "reminded to label the comment, not the title."),
]


def failures_df(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """'Where the engine failed': owner-confirmed AI errors from the golden set + pipeline/AI corrections."""
    rows = []
    notes = con.execute("""SELECT item_id, field, note FROM human_labels
                           WHERE note IS NOT NULL AND note <> '' ORDER BY item_id, field""").fetchall()
    for iid, field, note in notes:
        if any(note.startswith(p) or p in note[:40] for p in AI_FAILED):
            rows.append({"where": "Golden set (AI label)", "item_or_target": iid[:8], "field": field,
                         "what went wrong": note, "status": "Logged; added to the notes in the AI Evidence Log where relevant"})
    corr = con.execute("""SELECT category, target_id, ai_output, human_change FROM corrections_log
                          ORDER BY created_at""").fetchall()
    for cat, tid, ai_out, change in corr:
        if cat.startswith(FAILED_CATEGORIES):
            rows.append({"where": "Pipeline / AI output", "item_or_target": tid, "field": cat,
                         "what went wrong": ai_out, "status": "Fixed: " + change})
    return pd.DataFrame(rows, columns=["where", "item_or_target", "field", "what went wrong", "status"])


def failures_markdown(con: duckdb.DuckDBPyConnection) -> str:
    df = failures_df(con)
    L = ["## 6b. Where the engine failed\n",
         f"{len(df)} recorded failures: owner-confirmed AI label errors from the golden set, and pipeline or AI-output "
         "problems from the corrections log.\n"]
    for r in df.itertuples():
        L.append(f"- **{r.where} · {r.field}** (`{r.item_or_target}`): {r._4}  \n  Status: {r.status}")
    return "\n".join(L) + "\n"


def codebook_notes_markdown() -> str:
    return "## 6c. Codebook notes from the golden-set review\n\n" + "\n".join(
        f"- **{t}.** {d}" for t, d in CODEBOOK_NOTES) + "\n"


def agreement_before_after(con: duckdb.DuckDBPyConnection) -> dict:
    from engine import validation as va
    new = va.agreement(con)
    orig = va.norm_multi
    va.norm_multi = lambda v: sorted(v or [])
    try:
        old = va.agreement(con)
    finally:
        va.norm_multi = orig
    out = {"n_items": new["n_items"], "disagreements": [len(old["disagreements"]), len(new["disagreements"])],
           "fields": {}}
    for f, r in new["fields"].items():
        if r["kind"] == "multi":
            o = old["fields"][f]
            out["fields"][f] = {"exact": [o["exact_agreement"], r["exact_agreement"]],
                                "jaccard": [o["mean_jaccard"], r["mean_jaccard"]]}
    return out


def agreement_before_after_markdown(con: duckdb.DuckDBPyConnection) -> str:
    ba = agreement_before_after(con)
    if not ba["n_items"]:
        return ""
    L = ["### Agreement before / after treating [] and ['none'] as the same answer\n",
         "| field | exact before | exact after | mean Jaccard before | mean Jaccard after |", "|---|---|---|---|---|"]
    for f, r in ba["fields"].items():
        L.append(f"| {f} | {r['exact'][0]:.0%} | {r['exact'][1]:.0%} | {r['jaccard'][0]:.2f} | {r['jaccard'][1]:.2f} |")
    L.append(f"\nDisagreements: {ba['disagreements'][0]} before, {ba['disagreements'][1]} after.\n")
    return "\n".join(L) + "\n"


def audit_markdown(con: duckdb.DuckDBPyConnection) -> str:
    row = con.execute("SELECT value_json FROM source_meta WHERE source = 'audit' AND key = 'creator_and_promo'").fetchone()
    if not row:
        return ""
    a = json.loads(row[0])
    promo = a.get("promotional", {})
    return ("## 1b. Data audits (no LLM)\n\n"
            f"- **Creator replies:** {a['creator_comments_raw']:,} YouTube comments were written by the channel that owns "
            f"the video (author hash = hash of the video's channel ID). {a['creator_in_items']} were stored as items, "
            f"{a['creator_as_customer']} had been classified as customer voice and {a['creator_in_analysis']} were in "
            "the analysis. All are now excluded (drop_reason = 'creator_reply'); statistics and rankings were re-run.\n"
            f"- **Promotional comments** (rule: {a['promotional_rule']}): "
            f"{sum(v['relevant'] for v in promo.values())} among relevant items, "
            f"{sum(v['in_analysis'] for v in promo.values())} in the analysis ("
            + ", ".join(f"{k} {v['in_analysis']}" for k, v in promo.items()) + "). Counted, not excluded.\n")


# ----------------------------------------------------------------------------- figures shown in the app


def key_figures_markdown(con: duckdb.DuckDBPyConnection) -> str:
    """The headline figures exactly as the app shows them (computed from the database, no LLM)."""
    from engine.validation import agreement

    base = con.execute("""SELECT COUNT(*) FROM items WHERE label_sample IS NOT NULL AND drop_reason IS NULL
                          AND period = 'current' AND source <> 'company_report'""").fetchone()[0]
    read = con.execute("""SELECT COUNT(*) FROM items WHERE source <> 'company_report' AND relevant
                          AND drop_reason IS NULL AND speaker = 'customer' AND label_sample IS NOT NULL""").fetchone()[0]
    ag = agreement(con)
    k = n = 0
    for r in ag["fields"].values():
        share = r.get("agreement", r.get("exact_agreement"))
        n += r["n"]
        k += round(share * r["n"])
    corr = con.execute("SELECT COUNT(*) FROM corrections_log").fetchone()[0]
    runs, usd = con.execute("SELECT COUNT(*), COALESCE(SUM(cost_usd), 0) FROM runs").fetchone()
    L = ["## Key figures (as shown in the app)\n",
         f"- **Reviews in the analysis:** {base:,} (of {read:,} read in detail by the AI; the rest fall outside each "
         "source's analysis time window).",
         f"- **AI agrees with a person:** {k / n:.0%} ({k} of {n} field decisions on {ag['n_items']} hand-labelled "
         "reviews; an empty answer and 'none' count as the same).",
         f"- **Corrections logged:** {corr} (every one is listed in section 5).",
         f"- **Total AI cost:** ${usd:.2f} (${usd:.4f} exactly, across {runs} recorded AI runs).\n"]
    return "\n".join(L) + "\n"


def actions_markdown(con: duckdb.DuckDBPyConnection) -> str:
    """Ranked opportunities with their customer-side actions, worded as on the app's 'Where to act' page."""
    import yaml

    from engine.label import CODEBOOK_PATH

    names = yaml.safe_load(CODEBOOK_PATH.read_text(encoding="utf-8"))["display"]["themes"]
    rows = con.execute("""SELECT ranking, rank, theme_id, label, reach_balanced, lever, constraint_flag
                          FROM opportunities WHERE ranking <> 'not_ranked'
                          ORDER BY CASE ranking WHEN 'nothing_went_wrong' THEN 0 WHEN 'fulfilment_failure' THEN 1
                                   WHEN 'experience_failure' THEN 2 ELSE 3 END, constraint_flag, rank""").fetchall()
    groups = {"nothing_went_wrong": "Nothing went wrong, they just didn't come back",
              "fulfilment_failure": "Booking or delivery fell through",
              "experience_failure": "Something went wrong with the service", "price": "Price"}

    def action(lever: str | None) -> str:
        t = (lever or "").strip()
        for pre, rep in (("partial only:", "Partly: "), ("none:", "Not from the customer side: ")):
            if t.lower().startswith(pre):
                t = rep + t[len(pre):].strip()
        return t[:1].upper() + t[1:] if t else "No customer-side action"

    L = ["## Ranked opportunities and customer-side actions\n",
         "Share = share of reviews giving a reason (bias-adjusted). Themes whose real fix needs price, discounts or "
         "changes to how professionals are paid or managed are listed as not ranked.\n"]
    current = None
    for rk, rank, tid, label, reach, lever, flagged in rows:
        if rk != current:
            current = rk
            L.append(f"\n**{groups.get(rk, rk)}**\n")
        name = names.get(tid, {}).get("display_name", label)
        tag = "not ranked (needs price or pay changes)" if flagged else f"rank {rank}"
        share = "under 0.1%" if 0 < reach < 0.0005 else (f"{reach:.1%}" if reach < 0.1 else f"{reach:.0%}")
        L.append(f"- {name} ({share}; {tag}): {action(lever)}")
    return "\n".join(L) + "\n"



# ----------------------------------------------------------------------------- one-page answer to the brief


def brief_markdown(con: duckdb.DuckDBPyConnection) -> str:
    """'How this log answers the brief' (one page): volumes, golden set, three corrections, totals (no LLM)."""
    import yaml

    from engine.label import CODEBOOK_PATH
    from engine.validation import agreement

    ok = "relevant AND drop_reason IS NULL AND speaker = 'customer' AND label_sample IS NOT NULL"
    vol = con.execute(f"""SELECT source, COUNT(*),
                            SUM(CASE WHEN {ok} THEN 1 ELSE 0 END),
                            SUM(CASE WHEN {ok} AND period = 'current' THEN 1 ELSE 0 END),
                            MIN(CASE WHEN {ok} AND period = 'current' THEN created_at END),
                            MAX(CASE WHEN {ok} AND period = 'current' THEN created_at END)
                          FROM items WHERE source <> 'company_report' GROUP BY 1 ORDER BY 2 DESC""").fetchall()
    names = {"play": "Google Play", "appstore": "App Store", "youtube": "YouTube", "reddit": "Reddit",
             "trustpilot": "Trustpilot"}
    method = {"play": "Play scraper, India store", "appstore": "Apple RSS feed, India store",
              "youtube": "YouTube API, region India", "reddit": "hand-picked, manual import",
              "trustpilot": "manual import"}
    labeller = dict(con.execute("""SELECT source, STRING_AGG(DISTINCT regexp_extract(label_model, '(haiku|sonnet)', 1), ' + ')
                                   FROM items WHERE label_sample IS NOT NULL AND label_model IS NOT NULL
                                   GROUP BY 1""").fetchall())
    tc, tr, ta = (sum(v[i] for v in vol) for i in (1, 2, 3))
    fields = yaml.safe_load(CODEBOOK_PATH.read_text(encoding="utf-8"))["display"]["fields"]
    ag = agreement(con)
    shares = {f: r.get("agreement", r.get("exact_agreement")) for f, r in ag["fields"].items()}
    k = n = 0
    for r in ag["fields"].values():
        n += r["n"]
        k += round(r.get("agreement", r.get("exact_agreement")) * r["n"])
    best = sorted(shares, key=shares.get, reverse=True)[:2]
    worst = min(shares, key=shares.get)
    short = {"is_redo_or_warranty_or_followup": "redo/warranty flag", "service_category": "service category"}
    plain = lambda f: short.get(f) or fields.get(f, {}).get("display_name", f).rstrip("?").lower()  # noqa: E731
    q = dict((t, (full, bal)) for t, full, bal in con.execute(
        "SELECT theme_id, reach_sqrt_full, reach_balanced FROM opportunities WHERE theme_id IN ('v3:A01', 'v3:C00')"
    ).fetchall())
    audit = con.execute("SELECT value_json FROM source_meta WHERE source = 'audit' AND key = 'creator_and_promo'").fetchone()
    creators = json.loads(audit[0])["creator_in_analysis"] if audit else 0
    n_corr = con.execute("SELECT COUNT(*) FROM corrections_log").fetchone()[0]
    runs, usd = con.execute("SELECT COUNT(*), COALESCE(SUM(cost_usd), 0) FROM runs").fetchone()
    d = lambda x: str(x)[:10] if x else "-"  # noqa: E731

    L = ["## How this log answers the brief\n",
         "### a) Sources and volume\n",
         "| Source | Method | AI labeller | Dates analysed | Collected | Read by AI | Analysed |",
         "|---|---|---|---|---|---|---|"]
    L += [f"| {names.get(s, s)} | {method.get(s, s)} | {labeller.get(s, '-').title()} | {d(lo)} to {d(hi)} | "
          f"{c:,} | {r:,} | {a:,} |" for s, c, r, a, lo, hi in vol]
    L += [f"| **Total** | | | | **{tc:,}** | **{tr:,}** | **{ta:,}** |", "",
          "Method: collect (India only) → remove duplicates → AI keeps relevant customer text → AI labels it against "
          "a fixed codebook (read by AI) → items inside each source's time window are analysed. Most of the drop is "
          "short reviews (under 8 words), used only for the star mix.\n",
          "### b) Golden set\n",
          f"{ag['n_items']} items labelled blind by me. **Overall agreement {k / n:.0%} ({k} of {n} decisions).** "
          f"Best: {plain(best[0])} {shares[best[0]]:.0%}, {plain(best[1])} {shares[best[1]]:.0%} (κ ≈ 0: almost no "
          f"items are redos, see section 6). Worst: {plain(worst)} {shares[worst]:.0%} (whole list had to match). "
          "Main failure types:\n",
          "- **Over-tagging:** 'pro behaviour' tagged when the company cancelled for lack of maids.",
          "- **Too-wide definition read literally:** a billing dispute flagged as a redo visit.",
          "- **Inconsistent:** two similar happy one-off jobs got different 'reasons to book again'.",
          "- **No code fits:** a request for a service not offered fell into 'other'.",
          "- In several disagreements the AI was right and I had over-inferred (a recommendation read as a rebooking).\n",
          "### c) Three AI outputs I rejected or corrected\n"]
    a01, c00 = q.get("v3:A01", (0, 0)), q.get("v3:C00", (0, 0))
    L += [
        "**1. Hinglish themes grouped by language, not meaning**",
        "- *AI did:* clustered Hinglish reviews together whatever their reason (one 'cancellations' theme was mostly "
        "unrelated Hinglish complaints).",
        "- *I changed:* re-clustered on each review's English labelling explanation.",
        "- *Why:* themes must group reasons, not languages.\n",
        "**2. Our own YouTube search queries inflated topics**",
        "- *AI did:* counted comments found by our topic searches towards that topic.",
        "- *I changed:* excluded them from that theme's reach: DIY AC cleaning "
        f"{c00[0]:.1%} → {c00[1]:.1%}, water purifier {a01[0]:.1%} → {a01[1]:.1%}.",
        "- *Why:* we chose the search terms, so they don't show how common a reason is.\n",
        f"**3. {creators} creator replies counted as customers**",
        "- *AI did:* classified replies written by the video's own channel as customer voice.",
        "- *I changed:* matched hashed authors to each video's channel, excluded them, re-ran all statistics.",
        "- *Why:* a creator replying on their own video is not a customer.\n",
        "### d) Totals\n",
        f"**{n_corr} corrections logged** (all in section 5). **Total AI cost ${usd:.2f}** ({runs} recorded AI runs).\n",
        "<!-- pagebreak -->\n"]
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    sys.exit(main())
