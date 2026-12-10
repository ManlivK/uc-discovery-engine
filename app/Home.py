"""Entry point: streamlit run app/Home.py

Router for the 7 pages (st.navigation). Shared sidebar filters and glossary, the "Filters on" bar and the footer live
here so they appear on every page. Admin sign-in is shown only with ?admin=1 in the URL; admin-only pages are listed
only after sign-in.
"""

from __future__ import annotations

from common import admin_gate, st  # common also puts the repo root on sys.path

import ui

st.set_page_config(page_title="Why customers come back · Independent review analysis", page_icon="🔁", layout="wide")
st.html("<style>[data-testid='stMarkdownContainer'] p, [data-testid='stMarkdownContainer'] li {font-size:1.02rem}"
        "</style>")
st.session_state.setdefault("is_admin", False)

V = "views/"
public = [
    st.Page(V + "overview.py", title="Overview", icon=":material/home:", default=True),
    st.Page(V + "customers.py", title="What customers say", icon=":material/forum:", url_path="customers"),
    st.Page(V + "path.py", title="Repeat-booking path", icon=":material/route:", url_path="path"),
    st.Page(V + "act.py", title="Where to act", icon=":material/target:", url_path="act"),
    st.Page(V + "questions.py", title="Key questions", icon=":material/quiz:", url_path="questions"),
    st.Page(V + "ask.py", title="Ask the reviews", icon=":material/chat:", url_path="ask"),
    st.Page(V + "trust.py", title="How we know it's right", icon=":material/verified:", url_path="trust"),
]
from common import can_write  # noqa: E402

admin = [st.Page(V + "pipeline.py", title="Pipeline (admin)", icon=":material/settings:", url_path="pipeline")]
admin = admin if can_write() else []                    # the deployed snapshot has no write features

pg = st.navigation(public + (admin if st.session_state["is_admin"] else []))

ui.filters_sidebar()
ui.glossary_sidebar()
if can_write() and (st.session_state["is_admin"] or st.query_params.get("admin") == "1"):   # none in the snapshot
    with st.sidebar.expander("🔓 Signed in as admin" if st.session_state["is_admin"] else "🔒 Admin sign-in"):
        if st.session_state["is_admin"]:
            if st.button("Sign out"):
                st.session_state["is_admin"] = False
                st.rerun()
        else:
            admin_gate()

ui.filter_bar()
pg.run()
ui.footer()
