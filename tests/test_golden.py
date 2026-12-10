"""Golden-set hygiene: excluded items (few-shot / review) can never become golden candidates."""

from __future__ import annotations

from datetime import datetime

import pytest

from engine import db
from engine.golden import GoldenSetError, nominate_candidate, purge_excluded_candidates


@pytest.fixture
def con():
    c = db.connect(":memory:")
    db.init_db(c)
    yield c
    c.close()


def test_nominate_refuses_excluded_and_purge_removes_them(con):
    now = datetime(2026, 12, 4)
    con.execute("INSERT INTO excluded_from_golden VALUES ('rev1', 'Milestone 4 review sample', ?)", [now])
    con.execute("INSERT INTO excluded_from_golden VALUES ('fs1', 'few-shot example (label prompt)', ?)", [now])
    with pytest.raises(GoldenSetError):
        nominate_candidate(con, "rev1", "looks interesting")
    nominate_candidate(con, "ok1", "fine")
    # rows that slipped in before the rule existed are purged
    con.execute("INSERT INTO golden_candidates VALUES ('fs1', 'legacy', 'owner', ?)", [now])
    removed = purge_excluded_candidates(con)
    assert removed == [("fs1", "few-shot example (label prompt)")]
    assert [r[0] for r in con.execute("SELECT item_id FROM golden_candidates").fetchall()] == ["ok1"]
