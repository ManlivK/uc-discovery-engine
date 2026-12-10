"""AI accuracy: golden-set agreement, mix-up tables, self-consistency, where the engine failed (stored source_meta m8).

Admin only (after sign-in): blind golden-set labelling (with the Reddit thread title shown). The AI label of a golden item
is never read or shown until the owner has submitted their own label for it.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from common import get_config, st, with_con

import ui
from engine import db  # noqa: E402
from engine.evidence_log import agreement_before_after, failures_df  # noqa: E402
from engine.label import load_codebook  # noqa: E402
from engine.validation import (FIELDS, ai_label, field_options, golden_items, human_label, norm_multi,  # noqa: E402
                               save_human_label, save_note)


def render() -> None:
    m8 = ui.meta("m8")
    ag = m8.get("agreement")
    if not ag or not ag.get("n_items"):
        st.info("The hand-labelled check set isn't finished yet.")
        return
    rows, k_all, n_all = [], 0, 0
    for f, r in ag["fields"].items():
        share = r.get("agreement", r.get("exact_agreement"))
        k = round(share * r["n"])
        k_all, n_all = k_all + k, n_all + r["n"]
        rows.append({"field": f, "name": ui.field_name(f), "share": share, "k": k, "n": r["n"], "multi": r["kind"] == "multi"})
    st.subheader(f"The AI matched a person on {ui.pct(k_all / n_all)} of decisions: strong on the basics, weak on "
                 "listing every reason")
    st.markdown(f"A person labelled a {ui.term('golden set')} of {ag['n_items']} reviews by hand, without seeing the AI's "
                "answers, and we compared 9 decisions per review.", unsafe_allow_html=True)
    ui.tiles([(ui.pct(k_all / n_all), "overall agreement",
               "Same figure as on the Overview; [] and ‘none’ count as the same answer."),
              (f"{k_all} of {n_all}", "field decisions matched", f"{ag['n_items']} reviews × 9 fields."),
              (str(len(ag["disagreements"])), "disagreements", "Every one is listed when you click a bar.")])
    a = pd.DataFrame(rows).sort_values("share")
    fig = go.Figure(go.Bar(
        y=[ui.wrap_label(n, 30) for n in a["name"]], x=a["share"], orientation="h",
        marker={"color": [ui.OKABE["green"] if s >= 0.8 else ui.OKABE["orange"] if s >= 0.6 else ui.OKABE["vermillion"]
                          for s in a["share"]],
                "pattern": {"shape": ["" if s >= 0.8 else "/" if s >= 0.6 else "x" for s in a["share"]]}},
        text=[f"{ui.pct(s)} ({k} of {n})" for s, k, n in zip(a["share"], a["k"], a["n"])], textposition="outside",
        customdata=[[f, ui.field_desc(f), "exact match of the whole list" if m else "same answer"]
                    for f, m in zip(a["field"], a["multi"])],
        hovertemplate="<b>%{y}</b><br>%{customdata[1]}<br>%{x:.0%} %{customdata[2]}<extra></extra>"))
    fig.update_layout(xaxis={"tickformat": ".0%", "range": [0, 1.2], "tickvals": [0, 0.2, 0.4, 0.6, 0.8, 1.0],
                             "title": "Same answer as the person"})
    worst = a.iloc[0]
    ui.style(fig, f"Lists of reasons are the hardest: “{worst['name'].lower()}” matched {worst['k']} of {worst['n']}",
             ui.subtitle(f"{ag['n_items']} reviews labelled by hand; green ≥ 80%, orange 60–79%, red < 60% (also by "
                         "pattern)", None, False))
    ev = ui.chart(fig, key="agree", select=True)
    ui.explain("The AI agrees with the person on simple facts such as the service; it often finds one reason more or "
               "one fewer than the person when listing reasons for not coming back. Click a bar for every disagreement.")
    f_click = ui.clicked(ev)
    dis = pd.DataFrame(ag["disagreements"])
    if f_click and len(dis):
        d = dis[dis["field"] == f_click]
        st.markdown(f"**Where the AI and the person disagreed: {ui.field_name(f_click)} ({len(d)})**")
        for r in d.itertuples():
            with st.container(border=True):
                st.markdown(f"**AI said:** {ui.value_name(f_click, r.ai)} · **Person said:** "
                            f"{ui.value_name(f_click, r.human)}")
                if r.note:
                    st.markdown(f"**Why:** {ui.plainify(r.note)}")
                st.caption(f"{ui.source_name(r.source)} · “{r.text[:240]}…”")

    ba = with_con(agreement_before_after)
    if ba["n_items"]:
        alt = ba["fields"].get("alternatives_mentioned")
        st.caption(f"Scoring fix: an empty answer and ‘none mentioned’ now count as the same answer. That changed only "
                   f"“other options mentioned” ({ui.pct(alt['exact'][0])} → {ui.pct(alt['exact'][1])}) and reduced "
                   f"disagreements from {ba['disagreements'][0]} to {ba['disagreements'][1]}.")

    st.markdown("**Where the mix-ups happen**")
    c1, c2 = st.columns(2)
    for col, f in ((c1, "experience_valence"), (c2, "repeat_signal")):
        conf = ag["fields"][f]["confusion_human_x_ai"]
        vals = sorted({*conf, *{x for row in conf.values() for x in row}})
        z = [[conf.get(h, {}).get(x, 0) for x in vals] for h in vals]
        keep_r = [i for i, row in enumerate(z) if any(row)]
        keep_c = [j for j in range(len(vals)) if any(z[i][j] for i in range(len(vals)))]
        zz = [[z[i][j] for j in keep_c] for i in keep_r]
        xs, ys = [ui.wrap_label(ui.value_name(f, vals[j]), 14) for j in keep_c], [ui.value_name(f, vals[i]) for i in keep_r]
        hm = go.Figure(go.Heatmap(z=zz, x=xs, y=ys, colorscale=[[0, "#ffffff"], [1, ui.ACCENT]], text=zz,
                                  texttemplate="%{text}", textfont={"size": 14}, showscale=False, xgap=2, ygap=2,
                                  hovertemplate="Person: %{y}<br>AI: %{x}<br>%{z} reviews<extra></extra>"))
        hm.update_layout(xaxis={"title": "AI said"}, yaxis={"title": "Person said", "autorange": "reversed"})
        diag = sum(z[i][i] for i in range(len(vals)))
        with col:
            ui.style(hm, f"{ui.field_name(f)}: {diag} of {ag['n_items']} on the diagonal",
                     ui.subtitle("Rows = person, columns = AI; empty rows and columns hidden", None, False), size="S")
            ui.chart(hm, key=f"conf_{f}")
    conf = ag["fields"]["repeat_signal"]["confusion_human_x_ai"]
    off = max(((h, x, n) for h, row in conf.items() for x, n in row.items() if h != x), key=lambda t: t[2], default=None)
    ui.explain("Numbers on the diagonal are agreements; anything off it is a mix-up."
               + (f" The most common: the person read “{ui.value_name('repeat_signal', off[0]).lower()}” where the AI "
                  f"read “{ui.value_name('repeat_signal', off[1]).lower()}” ({off[2]} reviews)." if off else ""))

    cons = m8.get("consistency")
    if cons:
        fs = cons["a_vs_b"]["fields"]
        c = pd.DataFrame([{"name": ui.field_name(f), "stable": r["stable"]} for f, r in fs.items()]).sort_values("stable")
        fig3 = go.Figure(go.Bar(
            y=[ui.wrap_label(n, 30) for n in c["name"]], x=c["stable"], orientation="h",
            marker={"color": [ui.OKABE["green"] if s >= 0.9 else ui.OKABE["orange"] if s >= 0.7 else ui.OKABE["vermillion"]
                              for s in c["stable"]],
                    "pattern": {"shape": ["" if s >= 0.9 else "/" if s >= 0.7 else "x" for s in c["stable"]]}},
            text=[ui.pct(s) for s in c["stable"]], textposition="outside",
            hovertemplate="%{y}: same answer both times for %{x:.0%} of reviews<extra></extra>"))
        fig3.update_layout(xaxis={"tickformat": ".0%", "range": [0, 1.12], "tickvals": [0, 0.2, 0.4, 0.6, 0.8, 1.0],
                                  "title": "Same answer on both runs"})
        w = c.iloc[0]
        ui.style(fig3, f"Run twice, the AI is consistent except on lists of reasons ({ui.pct(w['stable'])})",
                 ui.subtitle(f"{cons['n_items']} reviews, read twice with the examples shuffled; strict list match",
                             None, False))
        ui.chart(fig3, key="consistency")
        ui.explain(f"Single answers are very stable. For “{w['name'].lower()}” the AI gave exactly the same list both "
                   f"times for {ui.pct(w['stable'])} of reviews: it sometimes adds or drops a second reason.")

    st.markdown("**Where the engine failed**")
    fd = with_con(failures_df)
    if len(fd):
        show = pd.DataFrame({
            "Where": fd["where"],
            "What": [ui.field_name(x) if x in ui._yaml()[0]["display"]["fields"] else
                     "Bug fixed" if x.startswith("pipeline_bug") else
                     "AI label corrected" if x.startswith("wrong_label") or x == "ambiguous_entity" else
                     {"privacy": "Privacy fix", "bias": "Bias fix", "hallucination": "AI claim removed"}.get(x, ui.humanise(x))
                     for x in fd["field"]],
            "What went wrong": [ui.dejargon(t) for t in fd["what went wrong"]],
            "Status": [ui.first_sentence(ui.dejargon(t)) for t in fd["status"]]})
        st.table(show.set_index("Where"))
        st.caption(f"{len(fd)} failures, the same list as section 6b of the AI Evidence Log.")
    with st.expander("Good to know"):
        st.markdown("- 20 reviews is a small check set: one review is 5 percentage points.\n"
                    "- The consistency test compared whole lists strictly, so it may slightly understate consistency.\n"
                    "- The accuracy check is reported as a note. It never changes the rankings.")

    from common import can_write
    if st.session_state.get("is_admin") and can_write():
        admin_labelling()


def admin_labelling() -> None:
    from engine.preprocess import thread_titles

    st.divider()
    st.markdown("### Admin: golden set, blind labelling")
    con = db.connect(get_config().duckdb_path)
    try:
        items = golden_items(con)
        if items.empty:
            st.info("No golden set yet. Run `python -m engine.validation --golden-sample` locally.")
            return
        done = {r.item_id: bool(human_label(con, r.item_id)) for r in items.itertuples()}
        st.progress(sum(done.values()) / len(items), text=f"{sum(done.values())} of {len(items)} labelled")
        ids = items["item_id"].tolist()
        idx = st.selectbox("Item", range(len(ids)), format_func=lambda i: f"{i + 1:>2}. "
                           f"{'✓' if done[ids[i]] else '○'} {items.loc[i, 'source']} · {ids[i][:8]}")
        it = items.loc[idx]
        thread = thread_titles(con, [it["item_id"]]).get(it["item_id"])
        if isinstance(it["title"], str) and it["title"]:
            st.markdown(f"**{'Video' if it['source'] == 'youtube' else 'Post'} title:** {it['title']}")
        if thread:
            st.markdown(f"**Thread title (this is a reply in that thread):** {thread}")
        st.caption("Label the comment itself, not the title.")
        opts = field_options(load_codebook())
        st.text_area("Text (PII-redacted)", it["text_clean"], height=200, disabled=True, key=f"txt_{it['item_id']}")
        mine = human_label(con, it["item_id"])
        if not mine:
            with st.form(f"f_{it['item_id']}"):
                vals = {}
                for f, kind in FIELDS:
                    key = f"{f}_{it['item_id']}"
                    if kind == "bool":
                        vals[f] = st.radio(f, [True, False], index=None, horizontal=True, key=key)
                    elif kind == "single":
                        vals[f] = st.selectbox(f, opts[f], index=None, key=key)
                    else:
                        vals[f] = st.multiselect(f + " (leave empty if none)", opts[f], key=key)
                if st.form_submit_button("Submit my label"):
                    missing = [f for f, kind in FIELDS if kind != "multi" and vals[f] is None]
                    if missing:
                        st.error(f"Please fill: {', '.join(missing)}")
                    else:
                        save_human_label(con, it["item_id"], vals)
                        st.rerun()
        else:
            ai = ai_label(con, it["item_id"])
            rows = []
            for f, kind in FIELDS:
                h, a_ = mine[f]["value"], ai.get(f)
                same = norm_multi(h) == norm_multi(a_) if kind == "multi" else h == a_
                rows.append({"field": f, "you": str(h), "AI": str(a_), "match": "✓" if same else "✗"})
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            diffs = [r["field"] for r in rows if r["match"] == "✗"]
            if diffs:
                with st.form(f"n_{it['item_id']}"):
                    notes = {f: st.text_input(f, value=mine[f]["note"] or "", key=f"note_{f}_{it['item_id']}")
                             for f in diffs}
                    if st.form_submit_button("Save notes"):
                        for f, n in notes.items():
                            save_note(con, it["item_id"], f, n)
                        st.success("Notes saved.")
    finally:
        con.close()
