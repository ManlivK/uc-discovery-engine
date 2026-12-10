"""Shared helpers for Streamlit pages."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import duckdb  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from engine import db  # noqa: E402
from engine.config import get_config  # noqa: E402


def snapshot_mode() -> bool:
    """Deployed app (APP_SNAPSHOT=1): only ever open its own read-only snapshot; no write features."""
    import os
    return os.getenv("APP_SNAPSHOT", "").strip() in ("1", "true", "yes")


def data_path() -> Path:
    cfg = get_config()
    return cfg.resolve(cfg.public_mode.snapshot_db) if snapshot_mode() else cfg.duckdb_path


def can_write() -> bool:
    return not snapshot_mode()


def get_con() -> duckdb.DuckDBPyConnection:
    """Read-only connection for browsing. Locally an empty schema is created on first run; in snapshot mode the
    snapshot must exist. If another process holds the database lock, visitors get a short message, not a crash."""
    path = data_path()
    try:
        if not path.exists():
            if snapshot_mode():
                st.error("The data snapshot is missing.")
                st.stop()
            con = db.connect(path)
            db.init_db(con)
            con.close()
        return db.connect(path, read_only=True)
    except duckdb.Error as e:  # noqa: PERF203
        if is_lock_error(e):
            st.info("Data is updating, refresh in a moment.")
            st.stop()
        raise


def is_lock_error(e: Exception) -> bool:
    msg = str(e).lower()
    return any(w in msg for w in ("lock", "being used by another process", "cannot open file", "conflicting"))


def query_df(sql: str, params: list | None = None) -> pd.DataFrame:
    con = get_con()
    try:
        return con.execute(sql, params or []).df()
    finally:
        con.close()


def with_con(fn):
    """Run fn(read-only connection) and close the connection."""
    con = get_con()
    try:
        return fn(con)
    finally:
        con.close()


def admin_gate() -> bool:
    """True if the visitor entered ADMIN_PASSWORD (from .env locally or platform secrets when deployed)."""
    import hmac

    from engine.config import get_env

    expected = get_env().admin_password
    if not expected:
        st.warning("Admin features are disabled: ADMIN_PASSWORD is not set.")
        return False
    if st.session_state.get("is_admin"):
        return True
    pw = st.text_input("Admin password", type="password")
    if pw and hmac.compare_digest(pw, expected):
        st.session_state["is_admin"] = True
        st.rerun()
    elif pw:
        st.error("Wrong password.")
    return False


def stub_page(title: str, milestone: int, summary: str) -> None:
    st.set_page_config(page_title=f"{title} · UC Discovery Engine", layout="wide")
    st.title(title)
    st.info(f"Coming in Milestone {milestone}.")
    st.markdown(summary)
