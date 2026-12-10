"""Ask the reviews: chat over the labelled reviews + try the AI on a review. The only page that calls an LLM, and only
when a visitor clicks. FAST model, 20 actions per session, app-side spend cap (public_mode.max_spend_usd).
Visitor text is never stored."""

from __future__ import annotations

import html
import json
import uuid

from common import get_con, get_config, snapshot_mode, st

import ui
from engine import rag  # noqa: E402
from engine.demo_samples import EXAMPLES, SAMPLES  # noqa: E402
from engine.config import get_env  # noqa: E402
from engine.label import build_system_prompt, load_codebook, load_fewshots  # noqa: E402

ui.page_title('Ask the reviews', 'Answers come only from real, checked quotes.')
ui.caveat_link()
cfg, env = get_config(), get_env()
LIMIT = cfg.public_mode.visitor_llm_calls_per_session
st.session_state.setdefault("sid", uuid.uuid4().hex[:12])
st.session_state.setdefault("llm_actions", 0)

@st.cache_resource(show_spinner="Getting the reviews ready…")
def corpus():
    con = get_con()
    try:
        docs = rag.build_docs(con)
        themes = dict(con.execute("SELECT theme_id, label FROM themes WHERE status = 'accepted'").fetchall())
        cb = load_codebook()
        system = build_system_prompt(cb, load_fewshots(con, cb))
        tbc = rag.theme_by_code(con)
    finally:
        con.close()
    return docs, rag.BM25(docs["search_text"].tolist()), themes, cb, system, tbc



docs, bm, themes, cb, label_system, tbc = corpus()
usage = rag.open_usage_db(cfg)
budget = rag.PublicBudget(usage, cfg.public_mode.max_spend_usd)
left = LIMIT - st.session_state["llm_actions"]
SAVED_PATH = get_config().resolve("data/saved_examples.json")
SAVED = json.loads(SAVED_PATH.read_text(encoding="utf-8")) if SAVED_PATH.exists() else {"ask": [], "classify": []}


def live_ai_status() -> str | None:
    """None if live AI may run; otherwise why it is paused (shown with the saved examples)."""
    if st.session_state.get("ai_paused"):
        return st.session_state["ai_paused"]
    if not (env.anthropic_api_key or env.openai_api_key):
        return "no key"
    model = (env.llm_model_fast or "").lower()
    if snapshot_mode() and "haiku" not in model:
        return "not haiku"                    # the deployed demo only ever uses Haiku
    try:
        budget.check()
    except rag.BudgetCapReached:
        return "cap"
    return None


def is_spend_limit_error(e: Exception) -> bool:
    msg = str(e).lower()
    return any(w in msg for w in ("credit balance", "spend limit", "usage limit", "billing", "quota"))


PAUSED = live_ai_status()
if PAUSED:
    st.info("**Live AI is paused for this demo.** Below are saved example answers, produced earlier by the same "
            "engine, so you can still see how it works.")
else:
    st.markdown(f"Ask a question and the AI answers from {ui.num(len(docs))} real reviews, quoting them. Or paste a "
                f"review and see how the AI reads it. You can do this **{left} more times** in this visit. "
                "Nothing you type is saved.")


def can_call() -> bool:
    if st.session_state["llm_actions"] >= LIMIT:
        st.warning(f"You've used all {LIMIT} tries for this visit. Come back later to continue.")
        return False
    return live_ai_status() is None


def pause_on_error(e: Exception) -> None:
    if is_spend_limit_error(e):
        st.session_state["ai_paused"] = "limit"
        st.rerun()
    st.error(f"Sorry, that didn't work ({type(e).__name__}). Please try again.")


def ask_to_dict(out: dict, question: str) -> dict:
    body, order = ui.number_citations(out["answer"])
    hits = out["hits"].set_index("id8")
    quotes = [{"n": n, "quote": str(hits.loc[x, "evidence_quote"]), "source": hits.loc[x, "row_group"],
               "category": hits.loc[x, "service_category"]} for n, x in enumerate(order, 1) if x in hits.index]
    return {"question": question, "answer": out["answer"], "stripped": len(out["stripped"]), "quotes": quotes,
            "read": len(hits), "cost": out.get("cost")}


def render_answer(a: dict) -> None:
    body, _ = ui.number_citations(ui.plainify(a["answer"]))
    with st.container(border=True):
        st.markdown(body, unsafe_allow_html=True)
    if a.get("stripped"):
        st.caption(f"{a['stripped']} sentence(s) were removed because a quote couldn't be checked.")
    st.markdown(f"#### The reviews behind this answer ({len(a['quotes'])} quoted, {a.get('read', 0)} read)")
    for q in a["quotes"]:
        st.markdown(f"**[{q['n']}]** “{html.escape(q['quote'])}” <span style='color:#666'>· "
                    f"{ui.source_name(q['source'])} · {ui.value_name('service_category', q['category'])}</span>",
                    unsafe_allow_html=True)


def render_classification(c: dict) -> None:
    lab = c["label"]
    feel = {"positive": "happy", "negative": "unhappy", "mixed": "partly happy",
            "neutral": "neutral"}.get(lab["experience_valence"], "not describing a service")
    nr = [ui.code_name(x, "non_repeat_drivers").lower() for x in lab["non_repeat_drivers"]]
    rp = [ui.code_name(x, "repeat_drivers").lower() for x in lab["repeat_drivers"]]
    if nr:
        headline = f"This customer is {feel}, and may not come back because: {'; '.join(nr)}."
    elif rp:
        headline = f"This customer is {feel}, and comes back because: {'; '.join(rp)}."
    else:
        headline = f"This customer is {feel}. The review doesn't give a reason for coming back or not."
    with st.container(border=True):
        st.markdown(f"### {headline}")
        row = {**lab, "alternatives_mentioned": lab.get("alternatives_mentioned", [])}
        for s in ui.explain_label(row):
            st.markdown("- " + s)
        if c["themes"]:
            st.markdown("- **Closest themes (up to 3):** " + "; ".join(
                ui.theme_name(t, lbl) + (" (related)" if kind == "related" else "") for t, lbl, kind in c["themes"]))
        ok = "✓ found word-for-word in the review" if c["quote_verified"] else "⚠ not found word-for-word"
        st.markdown(f"- **Key quote:** “{html.escape(lab['evidence_quote'])}” ({ok})")
    with st.expander("What the AI saw (names and numbers removed)"):
        st.write(c["redacted_text"])


MODES = {"ask": "💬 Ask a question", "classify": "🧪 Try the AI on a review"}
st.session_state.setdefault("ask_mode", "ask")
mode = st.segmented_control("What would you like to do?", list(MODES), format_func=MODES.get, key="ask_mode") or "ask"

if PAUSED:
    examples = SAVED.get(mode, [])
    if not examples:
        st.caption("No saved examples are available.")
    for ex in examples:
        st.markdown(f"**Saved example:** {html.escape(ex.get('question') or ex.get('name', ''))}")
        if mode == "ask":
            render_answer(ex)
        else:
            st.caption("Sample review (written for this demo): " + ex["text"])
            render_classification(ex)
elif mode == "ask":
    st.markdown("**Try one of these:**")
    cols = st.columns(3)
    for i, ex in enumerate(EXAMPLES):
        if cols[i % 3].button(ex, key=f"ex_{i}", width="stretch"):
            st.session_state["ask_q"] = ex
            st.session_state["ask_go"] = True
    q = st.text_input("Or type your own question", key="ask_q",
                      placeholder="e.g. Why do people switch to a local plumber?")
    go_now = st.button("Ask", type="primary", disabled=not q) or st.session_state.pop("ask_go", False)
    if go_now and q and can_call():
        st.session_state["llm_actions"] += 1
        out = None
        with st.spinner("Reading the reviews…"):
            try:
                out = rag.ask(q, docs=docs, bm=bm, cb=cb, themes=themes, usage=usage, cfg=cfg, env=env,
                              budget=budget, session=st.session_state["sid"])
            except rag.BudgetCapReached:
                st.session_state["ai_paused"] = "cap"
                st.rerun()
            except Exception as e:  # noqa: BLE001
                pause_on_error(e)
        if out:
            render_answer(ask_to_dict(out, q))
else:
    st.markdown("**Try a sample review (written for this demo), or paste your own:**")
    cols = st.columns(3)
    for i, (name, text) in enumerate(SAMPLES.items()):
        if cols[i].button(name, key=f"s_{i}", width="stretch"):
            st.session_state["cls_text"] = text
            st.session_state["cls_go"] = True
    txt = st.text_area("Review", key="cls_text", height=130, placeholder="Paste a review or comment here…")
    go_now = st.button("Read this review", type="primary", disabled=not (txt or "").strip()) or \
        st.session_state.pop("cls_go", False)
    if go_now and (txt or "").strip() and can_call():
        st.session_state["llm_actions"] += 1
        out = None
        with st.spinner("Reading…"):
            try:
                out = rag.classify(txt, system=label_system, cb=cb, theme_by_code=tbc, usage=usage, cfg=cfg, env=env,
                                   budget=budget, session=st.session_state["sid"])
            except rag.BudgetCapReached:
                st.session_state["ai_paused"] = "cap"
                st.rerun()
            except Exception as e:  # noqa: BLE001
                pause_on_error(e)
        if out:
            render_classification(out)

ui.good_to_know([
    "Answers come from a fast AI model that only sees the reviews it found for your question. Every "
    "quote is checked word-for-word; sentences whose quote can't be found are removed.",
    "The reviews are mostly complaints (angry customers write more), so answers lean negative.",
    f"Each visit can ask up to {LIMIT} questions, and the whole demo has a fixed AI budget; when it is used up, "
    "saved examples are shown instead.",
])
usage.close()
