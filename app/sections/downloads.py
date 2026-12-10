"""Downloads: the AI Evidence Log (.md + .docx) and data tables without customer text."""

from __future__ import annotations

from common import get_config, query_df, st

import ui
from engine import db  # noqa: E402



def render() -> None:
    cfg = get_config()
    out = cfg.resolve(cfg.paths.exports_dir) / "ai_evidence_log.md"
    n_corr = query_df("SELECT COUNT(*) FROM corrections_log").iloc[0, 0]
    st.subheader("Every number here can be checked in the AI Evidence Log")
    st.markdown("The AI Evidence Log is the detailed write-up of how every number was made: sources and volumes, data "
                "audits, the bias we measured and how we corrected it, how accurate the AI was (with where it failed), "
                f"all {n_corr} corrections a person made, notes on the label definitions and known limits. It's written for analysts, so "
                f"it uses technical terms. {ui.THEME_LINE}.")
    c1, c2 = st.columns(2)
    if out.exists():
        c1.download_button("⬇ AI Evidence Log (Markdown)", out.read_bytes(), file_name=out.name, mime="text/markdown",
                           width="stretch")
    if out.with_suffix(".docx").exists():
        c2.download_button("⬇ AI Evidence Log (Word)", out.with_suffix(".docx").read_bytes(), file_name="ai_evidence_log.docx",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document", width="stretch")
    from common import can_write
    if st.session_state.get("is_admin") and can_write() and st.button("Admin: regenerate the AI Evidence Log"):
        from engine.evidence_log import build, to_docx

        con = db.connect(cfg.duckdb_path)
        try:
            md = build(con)
        finally:
            con.close()
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(md, encoding="utf-8")
        to_docx(md, out.with_suffix(".docx"))
        st.success("Regenerated.")

    st.markdown("**Data tables (no customer text)**")
    st.markdown("Spreadsheet-ready tables for anyone who wants to check the numbers. Column names are technical.")
    for title, name, sql in (
            ("Ranked themes with every score part", "opportunities.csv",
             "SELECT * EXCLUDE (reach_by_source, reach_by_source_full) FROM opportunities"),
            ("Theme numbers by source, service, month and more", "theme_stats.csv", "SELECT * FROM theme_stats")):
        try:
            df = query_df(sql)
        except Exception:  # noqa: BLE001  (table not built yet)
            continue
        st.download_button(f"⬇ {title} ({ui.num(len(df))} rows)", df.to_csv(index=False).encode("utf-8"), file_name=name,
                           mime="text/csv")
