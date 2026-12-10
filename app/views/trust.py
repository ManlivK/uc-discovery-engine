"""How we know it's right: shared caveats + tabs for data sources, bias fixes, AI accuracy, corrections, downloads."""

from __future__ import annotations

import plotly.graph_objects as go
from common import get_config, query_df, st

import ui
from sections import accuracy, downloads, fair, sources

ui.page_title("How we know it's right", 'Sources, bias fixes, AI accuracy and every correction.')
ui.read_this_first(expanded=True)

TABS = ["Data sources", "Bias fixes", "AI accuracy", "Corrections log", "Downloads"]
t_src, t_bias, t_acc, t_corr, t_dl = st.tabs(TABS, default=st.session_state.pop("trust_tab", None))
with t_src:
    sources.render()
with t_bias:
    fair.render()
with t_acc:
    accuracy.render()

with t_corr:
    log = query_df("SELECT category, COUNT(*) AS n FROM corrections_log GROUP BY 1")

    def bucket(cat: str) -> str:
        if cat.startswith(("theme", "cluster")) or cat == "clustering_error":
            return "Themes checked, merged, renamed or rejected"
        if cat.startswith("wrong_label") or cat == "ambiguous_entity":
            return "AI labels corrected"
        if cat.startswith("pipeline_bug"):
            return "Bugs fixed"
        if cat == "hallucination":
            return "AI claims removed"
        if cat == "privacy":
            return "Privacy fixes"
        if cat == "bias":
            return "Bias fixes"
        return "Changes to the method"

    log["bucket"] = log["category"].map(bucket)
    b = log.groupby("bucket")["n"].sum().sort_values()
    total = int(b.sum())
    top_b = b.index[-1]
    st.subheader(f"A person corrected the AI or the pipeline {total} times"
                 + (f"; most were {top_b.lower()}" if b.iloc[-1] > total / 2 else ""))
    fig = go.Figure(go.Bar(y=[ui.wrap_label(x, 30) for x in b.index], x=b.values, orientation="h",
                           marker={"color": ui.ACCENT}, text=[str(v) for v in b.values], textposition="outside",
                           hovertemplate="%{y}: %{x}<extra></extra>"))
    fig.update_layout(xaxis={"title": "Corrections", "range": [0, b.max() * 1.2]})
    ui.style(fig, f"{total} logged corrections, by type",
             ui.subtitle("Every place a person rejected or corrected AI or pipeline output", None, False), size="S")
    ui.chart(fig, key="corr_types")
    ui.explain(f"The AI Evidence Log lists all {total} corrections with what the AI said, what was changed and why "
               "(section 5); the same count appears here.")
    from common import can_write
    if st.session_state.get("is_admin") and can_write():
        st.markdown("**Admin: full log**")
        full = query_df("""SELECT CAST(created_at AS DATE) AS date, category, target_type, target_id, ai_output,
                                  human_change, reason, impact FROM corrections_log ORDER BY created_at DESC""")
        st.dataframe(full, hide_index=True, width="stretch")
        from engine import db
        from engine.corrections import log_correction

        with st.form("corr"):
            cat = st.selectbox("Category", ["wrong_label", "theme_merge", "hallucination", "bias", "method",
                                            "privacy", "other"])
            tt = st.text_input("Target type (item / theme / answer / method)")
            tid = st.text_input("Target ID")
            ai_out = st.text_area("What the AI said")
            change = st.text_area("What I changed")
            why = st.text_input("Why")
            impact = st.text_input("Impact on conclusions")
            if st.form_submit_button("Log it") and all([tt, tid, ai_out, change, why]):
                con = db.connect(get_config().duckdb_path)
                try:
                    log_correction(con, category=cat, target_type=tt, target_id=tid, ai_output=ai_out,
                                   human_change=change, reason=why, impact=impact or "")
                finally:
                    con.close()
                st.success("Logged.")

with t_dl:
    downloads.render()
