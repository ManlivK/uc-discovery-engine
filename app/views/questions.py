"""Key questions: short answer → what it means → evidence and quotes → what public reviews can't show.

Short answers come from discovery_short (Haiku, from computed numbers and verified quotes only); the detailed evidence
is the stored discovery_answers text. No LLM call here.
"""

from __future__ import annotations

import html
import json
import re

from common import query_df, st

import ui

ui.page_title('Eight questions, answered from the reviews', "And what the reviews can't show.")
ui.caveat_link()

ans = query_df("SELECT * FROM discovery_answers ORDER BY question_id")
short = query_df("SELECT * FROM discovery_short").set_index("question_id") if len(
    query_df("SELECT * FROM information_schema.tables WHERE table_name = 'discovery_short'")) else None
if ans.empty:
    st.info("The answers haven't been generated yet.")
    st.stop()
excluded = set(query_df("SELECT item_id FROM items WHERE drop_reason = 'creator_reply'")["item_id"])
n_creator = ui.meta("audit").get("creator_and_promo", {}).get("creator_in_analysis", 0)

BADGE = {"high": ("High confidence", "#009E73", "●●●"), "medium": ("Medium confidence", "#E69F00", "●●○"),
         "low": ("Low confidence", "#D55E00", "●○○")}


def box(label: str, text: str, colour: str) -> None:
    st.markdown(f"<div style='border-left:4px solid {colour};background:#F7F9FB;padding:10px 14px;margin:6px 0;"
                f"border-radius:4px'><b style='color:{colour}'>{label}</b><br>{text}</div>", unsafe_allow_html=True)


def translate(text: str, tr: dict[str, str]) -> str:
    for q, en in tr.items():
        text = re.sub(re.escape(q) + r'(["”])', lambda m, q=q, en=en: f"{q}{m.group(1)} (in English: {en})", text)
    return text


for i, r in enumerate(ans.itertuples(), 1):
    s = short.loc[r.question_id] if short is not None and r.question_id in short.index else None
    tr = json.loads(s["translations_json"]) if s is not None else {}
    cites = json.loads(r.citations_json)
    quotes = {q["item"]: q["quote"] for q in json.loads(r.quotes_json)}
    body, order = ui.number_citations(ui.small_tag(ui.plainify(translate(r.answer, tr))))
    label, colr, dots = BADGE.get(str(r.confidence).lower(), ("Confidence not stated", "#999", "○○○"))
    conf_reason = r.confidence_reason
    if s is not None and "confidence_reason" in s.index and isinstance(s["confidence_reason"], str):
        conf_reason = s["confidence_reason"]
    with st.container(border=True):
        st.markdown(f"### {i}. {html.escape(r.question)}")
        st.markdown(f"<span style='color:{colr};font-weight:600'>{dots} {label}</span> · "
                    f"<span style='color:#555'>{html.escape(ui.small_tag(ui.plainify(conf_reason)))}</span>",
                    unsafe_allow_html=True)
        if s is not None:
            draft = "" if s["approved"] else " <span style='color:#999;font-weight:400'>(draft, awaiting owner approval)</span>"
            box("Short answer" + draft, html.escape(ui.small_tag(ui.plainify(s["short_answer"]))), ui.ACCENT)
            box("What this means for repeat bookings", html.escape(ui.plainify(s["implication"])), "#009E73")
        with st.expander("The evidence in detail, with quotes", expanded=s is None):
            st.markdown(body, unsafe_allow_html=True)
            if order:
                st.markdown("**The reviews behind this answer**")
                q = query_df("""SELECT i.item_id, i.source, i.query_set, l.evidence_quote, l.quote_status
                                FROM items i JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
                                WHERE i.item_id IN (SELECT UNNEST(?))""", [[cites.get(x, x) for x in order]])
                q = q.set_index("item_id")
                for n, x in enumerate(order, 1):
                    iid = cites.get(x)
                    quote = quotes.get(x)
                    src = ""
                    if iid in q.index:
                        row = q.loc[iid]
                        src = ui.source_name(("youtube_non_brand" if row["query_set"] == "non_brand" else "youtube_brand")
                                             if row["source"] == "youtube" else row["source"])
                        if not quote and row["quote_status"] == "verified":
                            quote = row["evidence_quote"]
                    en = f" <span style='color:#555'>(in English: {html.escape(tr[quote])})</span>" if quote in tr else ""
                    flag = " · <i>video creator's own reply, now excluded</i>" if iid in excluded else ""
                    st.markdown(f"**[{n}]** “{html.escape(quote or '(no short quote)')}”{en} "
                                f"<span style='color:#666'>· {src}{flag}</span>", unsafe_allow_html=True)
        if s is not None:
            box("What public reviews can't show", html.escape(ui.plainify(s["interview_check"])), "#E69F00")
        with st.expander("Good to know"):
            notes = []
            if s is not None:
                notes.append(s["base_note"])
                notes.append(f"The short answer uses the current numbers ({ui.num(s['n_items'])} reviews). The detailed "
                             f"evidence was written before {n_creator} video creators' own replies were excluded, so "
                             "its counts can be slightly higher.")
            stripped = json.loads(r.stripped_json)
            if stripped:
                notes.append(f"{len(stripped)} sentence(s) were removed because a quote couldn't be checked.")
            notes.append("Any count on fewer than 10 reviews is tagged ‘small sample’ and is not a finding.")
            st.markdown("\n".join(f"- {html.escape(n)}" for n in notes))
