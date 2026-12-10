"""Company-reported facts (retention, repeat, cohorts, users, category mix, InstaHelp) from UC investor PDFs.

Kept separate from customer voice: stored in their own table `company_facts`, always labelled company-reported.
Each fact is a verbatim quote; `verify()` checks the quote against the PDF text (after the glyph fixes in
pdf_reports) and records the page. A fact whose quote is not found is stored with verified = false and must not be
cited. `value` restates only what the quote says; derived numbers are marked "computed".

CLI:  python -m engine.company_facts            # verify + store + print
"""

from __future__ import annotations

import glob
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

from engine.collectors.base import utcnow
from engine.collectors.pdf_reports import extract_lines

DOCS = {  # key -> filename pattern in data/reports (owner-supplied, Q2 FY27, published 2026-10-16)
    "letter_q2fy27": "*Shareholders_Letter_Q2_FY27*.pdf",
    "transcript_q2fy27": "*Transcript_16102026*.pdf",
}


@dataclass
class Fact:
    doc: str
    topic: str       # repeat_retention | cohort | users | category_mix | instahelp | tier2_instant
    metric: str
    value: str
    period: str
    quote: str
    note: str = ""


L, T = "letter_q2fy27", "transcript_q2fy27"
FACTS: list[Fact] = [
    # --- repeat / retention
    Fact(L, "repeat_retention", "Growth drivers", "new-user acquisition + compounding repeat behaviour + densification",
         "Q2 FY27", "compounding repeat behaviour, and densification"),
    Fact(L, "repeat_retention", "NTV retention, TTM cohorts", "improving (direction only, no number)", "Q2 FY27",
         "the improvement in NTV retention for trailing twelve month cohorts indicates that the growth is structural"),
    Fact(T, "repeat_retention", "Repeat base", "cohorts and repeat base compounding (qualitative)", "Q2 FY27",
         "both new user acquisition as well as our cohorts and repeat base compounding well"),
    Fact(T, "repeat_retention", "Retention", "improving (qualitative)", "Q2 FY27",
         "new user acquisition is growing, retention is improving"),
    Fact(L, "repeat_retention", "Tier 2 next lever", "repeat behaviour via assortment beyond base SKUs", "Q2 FY27",
         "The next lever is repeat behaviour: expanding assortment beyond base service SKUs in these cities"),
    Fact(L, "repeat_retention", "Instant (30-60 min) effect on repeat", "too early to quantify", "Q2 FY27",
         "Consumer habits such as booking frequency and time to return evolve gradually."),
    Fact(T, "repeat_retention", "Instant effect (management view)", "better repeat, higher frequency, lower churn (qualitative)",
         "Q2 FY27", "the instant proposition has really helped — probably to get better repeat, higher frequency and lower churn"),
    Fact(L, "repeat_retention", "International: 12-month NTV per retained user", "6-10x India Consumer Services",
         "Q2 FY27", "12-month NTV per retained user is 6-10x that of India"),
    # --- cohort table (consolidated services ex KSA and Native; annual NTV as % of acquisition-year NTV)
    Fact(L, "cohort", "Cohort definition", "Y0 = TTM period of acquisition = 100%; cells = annual NTV as % of Y0",
         "TTM cohorts", "Each cell shows the cohort's annual NTV in that year as a % of its Y0 NTV"),
    Fact(L, "cohort", "Sep'25 cohort", "Y1 88.7%", "Oct 2025-Sep 2026", "100.0% 88.7%",
         "highest Y1 since the Sep'18 cohort (102.9%)"),
    Fact(L, "cohort", "Sep'24 cohort", "Y1 78.3%, Y2 79.9%", "to Sep 2026", "100.0% 78.3% 79.9%"),
    Fact(L, "cohort", "Sep'23 cohort", "Y1 75.2%, Y2 71.6%, Y3 80.0%", "to Sep 2026", "100.0% 75.2% 71.6% 80.0%"),
    Fact(L, "cohort", "Sep'22 cohort", "Y1 72.8%, Y2 69.7%, Y3 71.2%, Y4 82.1%", "to Sep 2026",
         "100.0% 72.8% 69.7% 71.2% 82.1%"),
    Fact(L, "cohort", "Sep'21 cohort", "Y1 80.7% ... Y5 91.4%", "to Sep 2026", "100.0% 80.7% 72.1% 74.7% 78.4% 91.4%"),
    Fact(L, "cohort", "Sep'18 cohort", "Y1 102.9% ... Y8 175.7%", "to Sep 2026",
         "100.0% 102.9% 77.7% 95.3% 122.3% 133.0% 143.7% 150.3% 175.7%"),
    # --- users
    Fact(L, "users", "Annual transacting users, India Consumer Services ex InstaHelp", "~8.6 million, +22.4% YoY", "Q2 FY27 (TTM)",
         "Annual transacting users grew 22.4% YoY to ~8.6 million"),
    Fact(L, "users", "First-time users, India Consumer Services ex InstaHelp", "~0.76 million in the quarter, ~+28% YoY", "Q2 FY27",
         "first-time users grew ~28% YoY to ~0.76 million"),
    Fact(L, "users", "NTV per annual transacting user", "+3.2% YoY", "Q2 FY27", "NTV per annual transacting user up 3.2% YoY"),
    Fact(L, "users", "Annual transacting users, consolidated", "nearly 10 million, ~35% YoY", "Q2 FY27 (TTM)",
         "Our annual transacting users reached nearly 10 million"),
    Fact(L, "users", "New user acquisition, consolidated", "3.1 million over last three quarters, +46% YoY", "Q4 FY26-Q2 FY27",
         "3.1 million over the last three quarters, up 46% YoY"),
    # --- category / segment mix
    Fact(L, "category_mix", "NTV Q2 FY27, India Consumer Services ex InstaHelp", "₹963 Cr (67% of ₹1,432 Cr consolidated ex KSA; computed)",
         "Q2 FY27", "NTV grew 26.3% YoY to ₹963 Cr."),
    Fact(L, "category_mix", "NTV Q2 FY27, International ex KSA", "₹267 Cr (19%; computed)", "Q2 FY27", "NTV grew 66% YoY to ₹267 Cr."),
    Fact(L, "category_mix", "NTV Q2 FY27, Native", "₹132 Cr (9%; computed)", "Q2 FY27", "Native NTV grew 35% YoY to ₹132 Cr."),
    Fact(L, "category_mix", "NTV Q2 FY27, InstaHelp", "₹71 Cr (5%; computed)", "Q2 FY27", "NTV up 34% QoQ to ₹71 Cr."),
    Fact(L, "category_mix", "NTV Q2 FY27, consolidated", "₹1,432 Cr, +39% YoY", "Q2 FY27", "NTV grew 39% YoY to ₹1,432 Cr."),
    Fact(L, "category_mix", "Penetration of largest categories, top 8 cities", "below 10% (TTM)", "Q2 FY27",
         "TTM penetration in our largest categories in top 8 cities remains below 10%"),
    Fact(T, "category_mix", "AC vs water purifier service orders", "almost 10x more AC servicing/repair/installation orders",
         "Q2 FY27", "We do almost 10 times more air conditioner servicing, repair and installation orders compared to water purifiers"),
    Fact(L, "category_mix", "Top 8 vs Tier 2", "Top 8 cities still the majority of NTV", "Q2 FY27",
         "While the Top 8 cities still contribute the majority of NTV"),
    Fact(L, "tier2_instant", "Tier 2 NTV growth", "~+37% YoY", "Q2 FY27", "grew ~37% YoY in Q2 FY27"),
    Fact(L, "tier2_instant", "Instant preference", "clearest in handyman and appliance repair; lower cancellations", "Q2 FY27",
         "most visibly in handyman and appliance repair services"),
    # --- InstaHelp
    Fact(L, "instahelp", "Positioning", "highest-frequency, most habit-forming offering", "Q2 FY27",
         "InstaHelp, our highest-frequency and most habit-forming offering, grew orders 63% QoQ to 6.2 million"),
    Fact(L, "instahelp", "Share of new platform users via InstaHelp (co-located micro-markets)", "~45%", "Q2 FY27",
         "45% of new users to the platform now come through it"),
    Fact(L, "instahelp", "Cross-over to core services", "a growing number go on to use core services (no number)", "Q2 FY27",
         "a growing number go on to use core services"),
    Fact(L, "instahelp", "Net Order Value", "₹138 -> ₹114 (competition + introductory pricing)", "Q1 -> Q2 FY27",
         "declined from ₹138 to ₹114 on competitive intensity and introductory pricing for new users"),
    Fact(L, "instahelp", "Adjusted EBITDA loss per order", "₹(346) -> ₹(279)", "Q1 -> Q2 FY27",
         "Adjusted EBITDA loss per order improved from ₹(346) in Q1 FY27 to ₹(279)"),
    Fact(L, "instahelp", "Adjusted EBITDA (loss)", "₹(174) Cr", "Q2 FY27", "Adjusted EBITDA loss for the quarter was ₹(174) Cr."),
    Fact(L, "instahelp", "Addressable market (top 15 cities)", "₹7,000–12,000 Cr", "estimate", "₹7,000–12,000 Cr. across the top 15"),
    Fact(T, "instahelp", "Main use case", "replacement when the house help is unavailable; also additional help", "Q2 FY27",
         "replacement — when your house help is not available"),
    Fact(T, "instahelp", "Strategic role", "the platform's frequency layer", "Q2 FY27", "that frequency layer is InstaHelp"),
    Fact(T, "instahelp", "InstaHelp break-even target", "as far out as FY31", "target",
         "our break-even target for InstaHelp is as far out as FY31"),
]

# Secondary / third-party figures supplied by the owner (2026-12-03). NOT quoted from UC's own documents and not
# verifiable against data/reports: stored with source_type = third_party_secondary and verified = NULL.
SECONDARY_SOURCE = "Owner-supplied: assignment brief; third-party reports citing UC's IPO prospectus"
SECONDARY_FACTS: list[dict] = [
    {"topic": "repeat_retention", "metric": "NTV from repeat users", "value": "~84%", "period": "not stated",
     "quote": "~84% of NTV from repeat users", "note": "assignment brief"},
    {"topic": "repeat_retention", "metric": "NTV from retained customers (ex-Native)", "value": "~76.4%", "period": "FY23",
     "quote": "~76.4% FY23", "note": "third-party reports citing UC's IPO prospectus"},
    {"topic": "repeat_retention", "metric": "NTV from retained customers (ex-Native)", "value": "~82%", "period": "FY25",
     "quote": "~82% FY25", "note": "third-party reports citing UC's IPO prospectus"},
    {"topic": "repeat_retention", "metric": "NTV from retained customers (ex-Native)", "value": "~86%", "period": "Q1 FY26",
     "quote": "~86% Q1 FY26", "note": "third-party reports citing UC's IPO prospectus"},
]
OVERVIEW_REPEAT_LABEL = (
    "~84% of NTV from repeat users (assignment brief; consistent with third-party reports citing UC's IPO "
    "prospectus: ~76.4% FY23 → ~82% FY25 → ~86% Q1 FY26, NTV from retained customers, ex-Native)"
)


def secondary_df() -> pd.DataFrame:
    now = utcnow()
    return pd.DataFrame([{
        "fact_id": f"secondary-{i:03d}", "doc_file": SECONDARY_SOURCE, "page": None, "topic": f["topic"],
        "metric": f["metric"], "value": f["value"], "period": f["period"], "quote": f["quote"], "verified": None,
        "note": f["note"], "source_type": "third_party_secondary", "extracted_at": now,
    } for i, f in enumerate(SECONDARY_FACTS, 1)])


_WS = re.compile(r"\s+")


def _norm(s: str) -> str:
    return _WS.sub(" ", s.replace("ʼ", "'").replace("’", "'")).strip()


def load_pages(reports_dir: Path) -> dict[str, tuple[str, dict[int, str]]]:
    out = {}
    for key, pat in DOCS.items():
        files = sorted(glob.glob(str(reports_dir / pat)))
        if not files:
            continue
        pages: dict[int, list[str]] = {}
        for pno, text, _ in extract_lines(Path(files[0])):
            pages.setdefault(pno, []).append(text)
        out[key] = (Path(files[0]).name, {p: _norm(" ".join(v)) for p, v in pages.items()})
    return out


def verify(facts: list[Fact], pages_by_doc: dict) -> pd.DataFrame:
    rows, now = [], utcnow()
    for i, f in enumerate(facts, 1):
        fname, pages = pages_by_doc.get(f.doc, (None, {}))
        q = _norm(f.quote)
        page = next((p for p, t in sorted(pages.items()) if q in t), None)
        rows.append({
            "fact_id": f"{f.doc}-{i:03d}", "doc_file": fname, "page": page, "topic": f.topic, "metric": f.metric,
            "value": f.value, "period": f.period, "quote": f.quote, "verified": page is not None,
            "note": f.note, "source_type": "company_report", "extracted_at": now,
        })
    return pd.DataFrame(rows)


def store(con: duckdb.DuckDBPyConnection, df: pd.DataFrame) -> None:
    con.execute("DELETE FROM company_facts")
    facts_df = df  # noqa: F841 (DuckDB replacement scan)
    con.execute(f"INSERT INTO company_facts ({', '.join(df.columns)}) SELECT * FROM facts_df").fetchall()


def main() -> int:
    from engine import db
    from engine.config import get_config

    cfg = get_config()
    con = db.connect()
    db.init_db(con)
    try:
        df = verify(FACTS, load_pages(cfg.resolve("data/reports")))
        store(con, pd.concat([df, secondary_df()], ignore_index=True))
        pd.set_option("display.width", 250)
        pd.set_option("display.max_colwidth", 70)
        print(df[["fact_id", "page", "topic", "metric", "value", "verified"]].to_string(index=False))
        bad = df[~df["verified"]]
        print(f"\nverified {int(df['verified'].sum())}/{len(df)}")
        for _, r in bad.iterrows():
            print("NOT FOUND:", r["fact_id"], r["quote"])
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
