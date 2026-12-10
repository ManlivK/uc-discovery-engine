"""Source & volume ledger (Section 12): one row per source, combining stored items with the latest
collection run. Columns for later stages (relevance, non-India drops, labelled) fill in from Milestone 3/4."""

from __future__ import annotations

import json

import duckdb
import pandas as pd

LEDGER_SQL = """
WITH latest AS (
    SELECT * EXCLUDE (rn) FROM (
        SELECT *, ROW_NUMBER() OVER (PARTITION BY source ORDER BY run_at DESC) AS rn FROM collection_log
    ) WHERE rn = 1
),
stored AS (
    SELECT source,
           ANY_VALUE(source_type)                         AS source_type,
           COUNT(*)                                       AS items_stored,
           COUNT(*) FILTER (WHERE is_short)               AS short,
           COUNT(*) FILTER (WHERE label_eligible)         AS label_eligible,
           COUNT(*) FILTER (WHERE period = 'historical')  AS historical,
           CAST(MIN(created_at) AS DATE)                  AS earliest,
           CAST(MAX(created_at) AS DATE)                  AS latest,
           COUNT(*) FILTER (WHERE label_eligible AND pp_version IS NOT NULL
                            AND COALESCE(drop_reason, '') NOT IN ('duplicate', 'no_content')) AS after_dedupe,
           COUNT(*) FILTER (WHERE relevance_version IS NOT NULL)                AS relevance_checked,
           COUNT(*) FILTER (WHERE relevance_version IS NOT NULL AND drop_reason IS NULL) AS after_relevance,
           COUNT(*) FILTER (WHERE drop_reason = 'irrelevant')                   AS dropped_irrelevant,
           COUNT(*) FILTER (WHERE drop_reason = 'non_india')                    AS dropped_non_india,
           COUNT(*) FILTER (WHERE speaker = 'customer')                         AS speaker_customer,
           COUNT(*) FILTER (WHERE speaker = 'service_professional')             AS speaker_pro,
           COUNT(*) FILTER (WHERE speaker = 'uc_official')                      AS speaker_uc_official,
           COUNT(*) FILTER (WHERE speaker = 'other')                            AS speaker_other,
           COUNT(*) FILTER (WHERE is_diy AND drop_reason IS NULL)               AS diy,
           COUNT(*) FILTER (WHERE label_sample IS NOT NULL)                     AS label_sample,
           COUNT(*) FILTER (WHERE label_sample IS NOT NULL AND item_id IN
                            (SELECT l.item_id FROM labels l WHERE l.model = items.label_model)) AS labelled,
           ANY_VALUE(label_model) FILTER (WHERE label_model IS NOT NULL)       AS label_model
    FROM items GROUP BY source
)
SELECT s.source, s.source_type, l.method,
       CAST(l.window_start AS DATE) AS window_start,
       s.earliest, s.latest,
       l.fetched AS fetched_last_run,
       s.items_stored, s.short, s.label_eligible, s.historical,
       s.after_dedupe, s.relevance_checked, s.after_relevance, s.dropped_irrelevant, s.dropped_non_india,
       s.speaker_customer, s.speaker_pro, s.speaker_uc_official, s.speaker_other, s.diy,
       s.label_sample, s.labelled, s.label_model,
       CAST(l.run_at AS TIMESTAMP(0)) AS last_run
FROM stored s LEFT JOIN latest l USING (source)
ORDER BY s.items_stored DESC
"""


def ledger_df(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute(LEDGER_SQL).df()


def dropped_sample(con: duckdb.DuckDBPyConnection, n: int = 50) -> pd.DataFrame:
    """Recent drops with reasons, for auditing. Shows only the redacted text."""
    return con.execute(
        """SELECT source, drop_reason, COALESCE(relevance_reason, '') AS reason, country_evidence,
                  LEFT(text_clean, 240) AS text_clean
           FROM items WHERE drop_reason IS NOT NULL AND label_eligible
           ORDER BY relevance_at DESC NULLS LAST, preprocessed_at DESC LIMIT ?""", [n]
    ).df()


def latest_details(con: duckdb.DuckDBPyConnection, source: str) -> dict:
    row = con.execute(
        "SELECT details_json FROM collection_log WHERE source = ? ORDER BY run_at DESC LIMIT 1", [source]
    ).fetchone()
    return json.loads(row[0]) if row and row[0] else {}


def play_month_table(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    per_month = latest_details(con, "play").get("per_month", {})
    rows = [{"month": m, "substantive_available": v.get("available", 0), "sampled": v.get("sampled", 0),
             "short_kept": v.get("short", 0)} for m, v in sorted(per_month.items())]
    return pd.DataFrame(rows)


def age_band_table(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Items per source x age band (age at collection), with how many are current vs historical."""
    df = con.execute(
        """SELECT source, COALESCE(age_band, 'unknown') AS age_band, COUNT(*) AS items,
                  COUNT(*) FILTER (WHERE label_eligible) AS label_eligible,
                  COUNT(*) FILTER (WHERE period = 'historical') AS historical
           FROM items GROUP BY ALL ORDER BY source, age_band"""
    ).df()
    if df.empty:
        return df
    return df.pivot_table(index="source", columns="age_band", values="items", fill_value=0, aggfunc="sum").reset_index()


def sample_method_table(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    return con.execute(
        """SELECT source, sample_method, COUNT(*) AS items, COUNT(*) FILTER (WHERE label_eligible) AS label_eligible,
                  CAST(MIN(created_at) AS DATE) AS earliest, CAST(MAX(created_at) AS DATE) AS latest
           FROM items GROUP BY ALL ORDER BY source, sample_method"""
    ).df()


def ledger_notes(con: duckdb.DuckDBPyConnection) -> list[tuple[str, str]]:
    """Per-source notes and limitations shown under the ledger (source_meta keys ledger_note / import_notes)."""
    rows = con.execute(
        "SELECT source, value_json FROM source_meta WHERE key IN ('ledger_note', 'import_notes') ORDER BY source, key"
    ).fetchall()
    return [(src, json.loads(v).get("note", "")) for src, v in rows]
