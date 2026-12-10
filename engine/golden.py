"""Golden-set hygiene (Milestone 8 prep).

Items shown to a model as few-shot examples or labelled in the Milestone 4 review are recorded in
`excluded_from_golden`. They can never be golden-set candidates or golden-set items, because they would inflate the
measured agreement. Labeller failures found on them are documented in `corrections_log` instead.
"""

from __future__ import annotations

import duckdb

from engine.collectors.base import utcnow


class GoldenSetError(ValueError):
    pass


def is_excluded(con: duckdb.DuckDBPyConnection, item_id: str) -> str | None:
    row = con.execute("SELECT reason FROM excluded_from_golden WHERE item_id = ?", [item_id]).fetchone()
    return row[0] if row else None


def nominate_candidate(con: duckdb.DuckDBPyConnection, item_id: str, reason: str, nominated_by: str = "owner") -> None:
    """Add a golden-set candidate; refuses items that are excluded (few-shot or review items)."""
    why = is_excluded(con, item_id)
    if why:
        raise GoldenSetError(f"{item_id} is excluded from the golden set ({why}); document it in corrections_log instead")
    con.execute("INSERT OR REPLACE INTO golden_candidates VALUES (?, ?, ?, ?)", [item_id, reason, nominated_by, utcnow()])


def purge_excluded_candidates(con: duckdb.DuckDBPyConnection) -> list[tuple[str, str]]:
    """Remove candidates that are in excluded_from_golden. Returns (item_id, exclusion reason) for each removed row."""
    rows = con.execute(
        """SELECT g.item_id, e.reason FROM golden_candidates g JOIN excluded_from_golden e USING (item_id)"""
    ).fetchall()
    if rows:
        con.execute("DELETE FROM golden_candidates WHERE item_id IN (SELECT item_id FROM excluded_from_golden)")
    return rows


def eligible_for_golden(con: duckdb.DuckDBPyConnection) -> str:
    """SQL predicate fragment for the Milestone 8 sampler (items table alias `items`)."""
    return "items.item_id NOT IN (SELECT item_id FROM excluded_from_golden)"
