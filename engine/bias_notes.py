"""Measured bias notes for the AI Evidence Log (Section 12).

Each note is computed from stored data (never typed in by hand) and saved in `source_meta` under
source='evidence_log', so the Milestone 8 evidence-log export can include it verbatim.
"""

from __future__ import annotations

import json

import duckdb

from engine.collectors.base import set_source_meta

EVIDENCE_SOURCE = "evidence_log"


def play_negativity_bias(con: duckdb.DuckDBPyConnection) -> dict | None:
    """Compare the public Play star histogram with the star mix of the substantive sample and the short reviews."""
    row = con.execute(
        "SELECT value_json FROM source_meta WHERE source = 'play' AND key = 'star_histogram'"
    ).fetchone()
    if not row:
        return None
    hist = json.loads(row[0]).get("histogram_1_to_5")
    if not hist or not sum(hist):
        return None
    public = {str(i + 1): round(100 * n / sum(hist), 1) for i, n in enumerate(hist)}

    def mix(where: str) -> tuple[dict, int]:
        rows = con.execute(
            f"SELECT CAST(rating AS INT), COUNT(*) FROM items WHERE source = 'play' AND {where} GROUP BY 1"
        ).fetchall()
        total = sum(n for _, n in rows)
        return ({str(s): round(100 * n / total, 1) for s, n in sorted(rows)} if total else {}), total

    sample, n_sample = mix("label_eligible")
    short, n_short = mix("is_short")
    note = {
        "title": "Measured negativity bias: Google Play (India)",
        "public_histogram_pct": public,
        "public_ratings_total": sum(hist),
        "substantive_sample_pct": sample,
        "substantive_sample_n": n_sample,
        "short_reviews_pct": short,
        "short_reviews_n": n_short,
        "summary": (
            f"Public Play histogram is {public.get('5', 0)}% 5-star and {public.get('1', 0)}% 1-star "
            f"({sum(hist):,} ratings), but the substantive (8+ word) review sample is {sample.get('1', 0)}% 1-star "
            f"and {sample.get('5', 0)}% 5-star (n={n_sample:,}). Written reviews over-represent unhappy customers; "
            "Milestone 6 reweights results to the public histogram."
        ),
    }
    set_source_meta(con, EVIDENCE_SOURCE, "play_negativity_bias", note)
    return note


def evidence_notes(con: duckdb.DuckDBPyConnection) -> dict[str, dict]:
    rows = con.execute(
        "SELECT key, value_json FROM source_meta WHERE source = ? ORDER BY key", [EVIDENCE_SOURCE]
    ).fetchall()
    return {k: json.loads(v) for k, v in rows}
