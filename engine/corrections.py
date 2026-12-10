"""corrections_log helper (Section 12): every fix to an AI or pipeline output is recorded for the Evidence Log.

Entries are idempotent: the id is a hash of (category, target_id, reason), so re-running a script that logs the
same correction updates it instead of duplicating it.
"""

from __future__ import annotations

import hashlib

import duckdb

from engine.collectors.base import utcnow


def log_correction(
    con: duckdb.DuckDBPyConnection, *, category: str, target_type: str, target_id: str, ai_output: str,
    human_change: str, reason: str, impact: str,
) -> str:
    cid = hashlib.sha256(f"{category}\x1f{target_id}\x1f{reason}".encode()).hexdigest()[:16]
    con.execute(
        "INSERT OR REPLACE INTO corrections_log VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [cid, utcnow(), category, target_type, target_id, ai_output, human_change, reason, impact],
    )
    return cid
