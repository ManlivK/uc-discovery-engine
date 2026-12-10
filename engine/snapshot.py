"""Build the deployed app's own read-only snapshot (data/app_snapshot.duckdb). No LLM calls.

The deployed app runs with APP_SNAPSHOT=1 and only ever opens this file, read-only. The snapshot is a copy of the
engine database with everything the app never shows removed:
- items.text_raw (unredacted original text) and items.person_names_json (detected names) are cleared;
- channel names, titles, URLs, author hashes, the model's relevance notes and company-report text are cleared;
- the LLM response cache (llm_cache) is emptied.

    python -m engine.snapshot            # writes data/app_snapshot.duckdb (engine DB must not be locked)
"""

from __future__ import annotations

import shutil
import sys

import duckdb


def build(src, dst) -> dict:
    dst.parent.mkdir(parents=True, exist_ok=True)
    tmp = dst.with_suffix(".tmp")
    if tmp.exists():
        tmp.unlink()
    shutil.copyfile(src, tmp)
    con = duckdb.connect(str(tmp))
    try:
        con.execute("UPDATE items SET text_raw = NULL, person_names_json = NULL")
        # columns the public app never shows that can carry names: channel names, titles, URLs, author hashes, the
        # model's relevance notes; company-report text (executives and analysts on earnings calls)
        con.execute("""UPDATE items SET site = NULL, url = NULL, author_hash = NULL, title = NULL,
                                        relevance_reason = NULL, country_evidence = NULL""")
        con.execute("UPDATE items SET text_clean = NULL WHERE source = 'company_report'")
        con.execute("DELETE FROM relevance_history")
        con.execute("DELETE FROM llm_cache")
        con.execute("CHECKPOINT")
        out = {"items": con.execute("SELECT COUNT(*) FROM items").fetchone()[0],
               "raw_text_left": con.execute("SELECT COUNT(*) FROM items WHERE text_raw IS NOT NULL").fetchone()[0],
               "names_left": con.execute("SELECT COUNT(*) FROM items WHERE person_names_json IS NOT NULL").fetchone()[0],
               "llm_cache_rows": con.execute("SELECT COUNT(*) FROM llm_cache").fetchone()[0]}
    finally:
        con.close()
    # rewrite into a fresh file so deleted text does not linger in free blocks
    if dst.exists():
        dst.unlink()
    con = duckdb.connect(str(dst))
    try:
        con.execute(f"ATTACH '{tmp.as_posix()}' AS s (READ_ONLY)")
        for (t,) in con.execute("SELECT table_name FROM information_schema.tables WHERE table_catalog = 's'").fetchall():
            con.execute(f'CREATE TABLE "{t}" AS SELECT * FROM s."{t}"')
        con.execute("DETACH s")
    finally:
        con.close()
    tmp.unlink()
    return out


def main() -> int:
    from engine.config import get_config

    cfg = get_config()
    src, dst = cfg.duckdb_path, cfg.resolve(cfg.public_mode.snapshot_db)
    res = build(src, dst)
    print(f"wrote {dst} ({dst.stat().st_size / 1e6:.1f} MB): {res}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
