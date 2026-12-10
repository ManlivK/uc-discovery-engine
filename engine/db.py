"""DuckDB storage: schema for the unified data model (Section 6) plus engine bookkeeping tables.

CLI:  python -m engine.db init
"""

from __future__ import annotations

import argparse
from pathlib import Path

import duckdb

from engine.config import get_config

SCHEMA: dict[str, str] = {
    "items": """
        CREATE TABLE IF NOT EXISTS items (
            item_id          VARCHAR PRIMARY KEY,      -- stable hash
            source           VARCHAR NOT NULL,          -- play | appstore | reddit | youtube | manual | pdf_report ...
            source_type      VARCHAR NOT NULL CHECK (source_type IN ('customer_voice', 'company_report')),
            url              VARCHAR,
            author_hash      VARCHAR,                   -- salted hash, dedupe only; never displayed
            created_at       TIMESTAMP,
            collected_at     TIMESTAMP NOT NULL,
            rating           DOUBLE,
            helpful_count    INTEGER,
            app_version      VARCHAR,
            title            VARCHAR,
            text_raw         VARCHAR,
            text_clean       VARCHAR,                   -- PII-redacted
            language         VARCHAR,
            parent_id        VARCHAR,
            period           VARCHAR CHECK (period IN ('current', 'historical')),
            query_used       VARCHAR,
            brand_mentioned  BOOLEAN,
            city_hint        VARCHAR,
            site             VARCHAR,                   -- subreddit / website / video channel context
            query_set        VARCHAR,                   -- brand | non_brand (NULL if not query-based)
            is_short         BOOLEAN,                   -- < 8 words: star/valence counts only
            label_eligible   BOOLEAN                    -- goes to LLM labelling (substantive + sampled)
        )""",
    "relevance_history": """
        CREATE TABLE IF NOT EXISTS relevance_history (   -- every relevance verdict, so prompt versions can be compared
            item_id VARCHAR, relevance_version VARCHAR, relevant BOOLEAN, drop_reason VARCHAR, speaker VARCHAR,
            country_context VARCHAR, is_diy BOOLEAN, relevance_reason VARCHAR, model VARCHAR, checked_at TIMESTAMP,
            PRIMARY KEY (item_id, relevance_version)
        )""",
    "company_facts": """
        CREATE TABLE IF NOT EXISTS company_facts (   -- company-reported, never mixed with customer voice
            fact_id VARCHAR PRIMARY KEY, doc_file VARCHAR, page INTEGER, topic VARCHAR, metric VARCHAR,
            value VARCHAR, period VARCHAR, quote VARCHAR, verified BOOLEAN, note VARCHAR,
            source_type VARCHAR DEFAULT 'company_report', extracted_at TIMESTAMP
        )""",
    "labels": """
        CREATE TABLE IF NOT EXISTS labels (            -- one row per item x prompt_version x model (Milestone 4)
            item_id                         VARCHAR NOT NULL,
            prompt_version                  VARCHAR NOT NULL,
            model                           VARCHAR NOT NULL,
            run_tag                         VARCHAR,          -- e.g. review_52, full
            is_uc_customer_experience       BOOLEAN,
            is_about_alternative_provider   BOOLEAN,
            service_category                VARCHAR,
            categories_mentioned            VARCHAR[],
            city                            VARCHAR,
            city_tier                       VARCHAR,
            household_type                  VARCHAR[],
            acquisition_channel             VARCHAR,
            customer_tenure_hint            VARCHAR,
            journey_stage                   VARCHAR[],
            need_mode                       VARCHAR,
            need_recurrence                 VARCHAR,
            need_cadence                    VARCHAR,
            context_codes                   VARCHAR[],
            life_event_type                 VARCHAR,
            experience_valence              VARCHAR,
            repeat_signal                   VARCHAR,          -- after code rules (redo/warranty never counts as repeat)
            repeat_signal_raw               VARCHAR,          -- as returned by the model
            is_redo_or_warranty_or_followup BOOLEAN,
            repeat_drivers                  VARCHAR[],
            non_repeat_drivers              VARCHAR[],
            alternatives_mentioned          VARCHAR[],
            competitor_names                VARCHAR[],
            post_service_expectations       VARCHAR[],
            metric_node                     VARCHAR[],        -- derived from codebook node mapping
            evidence_quote                  VARCHAR,
            quote_status                    VARCHAR,          -- verified | quote_unverified
            quote_score                     DOUBLE,
            confidence                      DOUBLE,
            rationale                       VARCHAR,
            input_tokens                    INTEGER,
            output_tokens                   INTEGER,
            cache_write_tokens              INTEGER,
            cache_read_tokens               INTEGER,
            labelled_at                     TIMESTAMP NOT NULL,
            PRIMARY KEY (item_id, prompt_version, model)
        )""",
    "themes": """
        CREATE TABLE IF NOT EXISTS themes (
            theme_id        VARCHAR PRIMARY KEY,
            label           VARCHAR,
            description     VARCHAR,
            closest_codes   VARCHAR[],
            is_new          BOOLEAN,
            status          VARCHAR,                    -- proposed | accepted | merged | rejected
            merged_into     VARCHAR,
            metric_nodes    VARCHAR[],
            prompt_version  VARCHAR,
            created_at      TIMESTAMP NOT NULL
        )""",
    "item_themes": """
        CREATE TABLE IF NOT EXISTS item_themes (
            item_id      VARCHAR NOT NULL,
            theme_id     VARCHAR NOT NULL,
            probability  DOUBLE,
            PRIMARY KEY (item_id, theme_id)
        )""",
    "golden_set": """
        CREATE TABLE IF NOT EXISTS golden_set (
            item_id   VARCHAR PRIMARY KEY,
            stratum   VARCHAR,
            added_at  TIMESTAMP NOT NULL
        )""",
    "calibration_items": """
        CREATE TABLE IF NOT EXISTS calibration_items (   -- Haiku-vs-Sonnet calibration sample (measurement only)
            item_id VARCHAR PRIMARY KEY, stratum VARCHAR
        )""",
    "hypothesis_evidence": """
        CREATE TABLE IF NOT EXISTS hypothesis_evidence (   -- item-level tags for interview hypotheses H1-H8
            item_id VARCHAR NOT NULL, hypothesis VARCHAR NOT NULL, added_by VARCHAR, note VARCHAR,
            added_at TIMESTAMP NOT NULL, PRIMARY KEY (item_id, hypothesis)
        )""",
    "discovery_answers": """
        CREATE TABLE IF NOT EXISTS discovery_answers (   -- Milestone 7: the 8-question cited report
            question_id VARCHAR PRIMARY KEY, question VARCHAR, answer VARCHAR, confidence VARCHAR,
            confidence_reason VARCHAR, citations_json VARCHAR, quotes_json VARCHAR, stripped_json VARCHAR,
            caveats VARCHAR, evidence_md VARCHAR, model VARCHAR, cost_usd DOUBLE, created_at TIMESTAMP NOT NULL
        )""",
    "discovery_short": """
        CREATE TABLE IF NOT EXISTS discovery_short (     -- UI polish: plain short answers per question (Haiku, cached)
            question_id VARCHAR PRIMARY KEY, short_answer VARCHAR, implication VARCHAR, interview_check VARCHAR,
            translations_json VARCHAR, quote_check_json VARCHAR, base_note VARCHAR, evidence_md VARCHAR,
            n_items INTEGER, model VARCHAR, approved BOOLEAN, created_at TIMESTAMP NOT NULL
        )""",
    "public_usage": """
        CREATE TABLE IF NOT EXISTS public_usage (        -- Milestone 7: visitor LLM spend ledger (no visitor text)
            used_at TIMESTAMP NOT NULL, kind VARCHAR, session VARCHAR, model VARCHAR, cost_usd DOUBLE
        )""",
    "excluded_from_golden": """
        CREATE TABLE IF NOT EXISTS excluded_from_golden (   -- few-shot + review items: never sampled for the golden set
            item_id VARCHAR PRIMARY KEY, reason VARCHAR, added_at TIMESTAMP NOT NULL
        )""",
    "golden_candidates": """
        CREATE TABLE IF NOT EXISTS golden_candidates (   -- items nominated for the Milestone 8 golden set
            item_id VARCHAR PRIMARY KEY, reason VARCHAR, nominated_by VARCHAR, added_at TIMESTAMP NOT NULL
        )""",
    "human_labels": """
        CREATE TABLE IF NOT EXISTS human_labels (
            item_id     VARCHAR NOT NULL,
            field       VARCHAR NOT NULL,
            value_json  VARCHAR,                       -- JSON-encoded label value (scalar or list)
            note        VARCHAR,                       -- "why the AI failed"
            labelled_at TIMESTAMP NOT NULL,
            PRIMARY KEY (item_id, field)
        )""",
    "corrections_log": """
        CREATE TABLE IF NOT EXISTS corrections_log (
            correction_id  VARCHAR PRIMARY KEY,
            created_at     TIMESTAMP NOT NULL,
            category       VARCHAR,                    -- theme_merge | wrong_label | hallucinated_claim | wrong_cluster_name | ...
            target_type    VARCHAR,
            target_id      VARCHAR,
            ai_output      VARCHAR,
            human_change   VARCHAR,
            reason         VARCHAR,
            impact         VARCHAR
        )""",
    "runs": """
        CREATE TABLE IF NOT EXISTS runs (
            run_id         VARCHAR PRIMARY KEY,
            stage          VARCHAR NOT NULL,
            started_at     TIMESTAMP NOT NULL,
            finished_at    TIMESTAMP,
            status         VARCHAR,
            llm_calls      INTEGER DEFAULT 0,
            cache_hits     INTEGER DEFAULT 0,
            input_tokens   BIGINT DEFAULT 0,
            output_tokens  BIGINT DEFAULT 0,
            cost_usd       DOUBLE,                     -- NULL when model prices are not configured
            counts_json    VARCHAR,
            notes          VARCHAR
        )""",
    "collection_log": """
        CREATE TABLE IF NOT EXISTS collection_log (
            run_id            VARCHAR PRIMARY KEY,
            source            VARCHAR NOT NULL,
            method            VARCHAR NOT NULL,
            run_at            TIMESTAMP NOT NULL,
            window_start      TIMESTAMP,
            earliest          TIMESTAMP,              -- actual date range of items kept
            latest            TIMESTAMP,
            fetched           INTEGER,                -- raw records retrieved (after cross-language dedupe)
            short_count       INTEGER,
            substantive_count INTEGER,
            kept              INTEGER,                -- records offered for insertion
            inserted          INTEGER,                -- newly added rows
            already_present   INTEGER,
            historical        INTEGER,                -- kept but outside the current window
            rejected          INTEGER,                -- invalid / out-of-window / skipped rows
            details_json      VARCHAR                 -- per-month sampling, months covered, notes
        )""",
    "source_meta": """
        CREATE TABLE IF NOT EXISTS source_meta (
            source        VARCHAR NOT NULL,
            key           VARCHAR NOT NULL,           -- e.g. star_histogram
            value_json    VARCHAR NOT NULL,
            collected_at  TIMESTAMP NOT NULL,
            PRIMARY KEY (source, key)
        )""",
    "llm_cache": """
        CREATE TABLE IF NOT EXISTS llm_cache (
            cache_key       VARCHAR PRIMARY KEY,       -- sha256(model|task|prompt_version|text)
            model           VARCHAR NOT NULL,
            task            VARCHAR NOT NULL,
            prompt_version  VARCHAR NOT NULL,
            response_text   VARCHAR NOT NULL,
            input_tokens    INTEGER,
            output_tokens   INTEGER,
            created_at      TIMESTAMP NOT NULL
        )""",
}


MIGRATIONS: dict[str, list[tuple[str, str]]] = {
    # Milestone 5 themes (results are read by the deployed app; clustering libraries are local-only)
    "themes": [("pass", "VARCHAR"), ("theme_version", "VARCHAR"), ("driver_group", "VARCHAR"), ("keywords", "VARCHAR[]"),
               ("suggested_code", "VARCHAR"), ("n_items", "INTEGER"), ("n_by_source_json", "VARCHAR"),
               ("example_item_ids", "VARCHAR[]"), ("code_mix_json", "VARCHAR"), ("dominant_source", "VARCHAR"),
               ("dominant_share", "DOUBLE"), ("single_source_flag", "BOOLEAN"), ("model", "VARCHAR"),
               ("params_json", "VARCHAR"), ("label_original", "VARCHAR"), ("assigned_code", "VARCHAR"),
               ("lever_override", "VARCHAR")],   # owner theme-specific customer_side_lever (Milestone 6b)
    "item_themes": [("pass", "VARCHAR"), ("theme_version", "VARCHAR"), ("embedded_text", "VARCHAR")],
    "items": [("site", "VARCHAR"), ("query_set", "VARCHAR"), ("is_short", "BOOLEAN"), ("label_eligible", "BOOLEAN"),
              ("sample_method", "VARCHAR"), ("age_band", "VARCHAR"),
              # Milestone 3 preprocessing (deterministic stage)
              ("lang_detected", "VARCHAR"), ("norm_hash", "VARCHAR"), ("dup_of", "VARCHAR"),
              ("drop_reason", "VARCHAR"), ("pp_version", "VARCHAR"), ("preprocessed_at", "TIMESTAMP"),
              # Milestone 3 preprocessing (LLM stage)
              ("relevant", "BOOLEAN"), ("relevance_reason", "VARCHAR"), ("country_context", "VARCHAR"),
              ("country_evidence", "VARCHAR"), ("speaker", "VARCHAR"), ("person_names_json", "VARCHAR"),
              ("relevance_version", "VARCHAR"), ("relevance_model", "VARCHAR"), ("relevance_at", "TIMESTAMP"),
              ("is_diy", "BOOLEAN"),
              # Milestone 4 labelling sample: which items are labelled, and which model's label is primary
              ("label_sample", "VARCHAR"), ("label_model", "VARCHAR")],
}

# sample_method for rows stored before the column existed (Milestone 2 first run)
SAMPLE_METHOD_BACKFILL = """
UPDATE items SET sample_method = CASE
    WHEN source = 'play' AND is_short THEN 'all_short'
    WHEN source = 'play' THEN 'random_within_month'
    WHEN source = 'appstore' THEN 'most_recent'
    WHEN source = 'youtube' THEN 'search_relevance_newest_comments'
    WHEN source_type = 'company_report' THEN 'all_sections'
    ELSE 'hand_collected' END
WHERE sample_method IS NULL
"""


def age_band_sql(bands: list[int]) -> str:
    """UPDATE that fills items.age_band (age at collection time) where it is missing."""
    edges = [0, *bands]
    whens = " ".join(
        f"WHEN date_diff('day', created_at, collected_at) / 30.4375 < {hi} THEN '{lo}-{hi}m'"
        for lo, hi in zip(edges, edges[1:])
    )
    return (f"UPDATE items SET age_band = CASE {whens} ELSE '{bands[-1]}m+' END "
            "WHERE age_band IS NULL AND created_at IS NOT NULL")


def connect(path: Path | str | None = None, read_only: bool = False) -> duckdb.DuckDBPyConnection:
    db_path = Path(path) if path else get_config().duckdb_path
    if str(db_path) != ":memory:":
        db_path.parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(str(db_path), read_only=read_only)


def init_db(con: duckdb.DuckDBPyConnection) -> list[str]:
    """Create all tables if missing. Idempotent. Returns table names."""
    for ddl in SCHEMA.values():
        con.execute(ddl)
    for table, cols in MIGRATIONS.items():  # columns added after Milestone 1
        for col, typ in cols:
            con.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {col} {typ}")
    # labels was redesigned in Milestone 4 (model in the key, new fields). Recreate it only while it is still empty.
    cols = {r[0] for r in con.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_name = 'labels'").fetchall()}
    if "categories_mentioned" not in cols and con.execute("SELECT COUNT(*) FROM labels").fetchone()[0] == 0:
        con.execute("DROP TABLE labels")
        con.execute(SCHEMA["labels"])
    con.execute(SAMPLE_METHOD_BACKFILL)
    con.execute(age_band_sql(list(get_config().age_bands_months)))
    return list(SCHEMA)


def list_tables(con: duckdb.DuckDBPyConnection) -> list[tuple[str, int]]:
    rows = con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'main' ORDER BY table_name"
    ).fetchall()
    return [(name, con.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]) for (name,) in rows]


def main() -> None:
    parser = argparse.ArgumentParser(description="DuckDB schema management")
    parser.add_argument("command", choices=["init", "tables"])
    args = parser.parse_args()
    con = connect()
    if args.command == "init":
        init_db(con)
        print(f"Initialised {get_config().duckdb_path}")
    for name, n in list_tables(con):
        print(f"  {name:<16} {n:>8} rows")
    con.close()


if __name__ == "__main__":
    main()
