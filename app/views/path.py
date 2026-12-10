"""What drives repeat bookings: the 7-step path (metric tree) with the number of supporting reviews per step.

Stored source_meta m6 'nodes' only. Drawn as a flat path, not a funnel: counts are reviews that mention each step,
not customers dropping out between steps.
"""

from __future__ import annotations

import plotly.graph_objects as go
from common import st

import ui

ui.page_title('Reviews almost never talk about timing', 'Most evidence sits at the first job and the choice of provider.')
ui.caveat_link()
st.markdown("For a customer to come back within 90 days, seven things have to go right. Each bar shows how many "
            "reviews talk about that step. **Click a step** to see the themes and quotes behind it.")

nodes = ui.meta("m6")["nodes"]
CTRL = {"yes": ("Urban Company can act on this", ui.OKABE["blue"], ""),
        "partial": ("Urban Company can partly act on this", ui.OKABE["orange"], "/"),
        "no": ("Mostly outside Urban Company's control", ui.OKABE["grey"], "x")}
total = nodes[0]["ALL"]["n"]
fig = go.Figure()
for ctrl, (label, colr, pat) in CTRL.items():
    ns = [n for n in nodes if n["controllable"] == ctrl]
    if not ns:
        continue
    fig.add_bar(
        y=[ui.node_name(n["node"]) for n in ns], x=[n["ALL"]["k"] for n in ns], orientation="h", name=label,
        marker={"color": colr, "pattern": {"shape": pat}},
        text=[f"{ui.num(n['ALL']['k'])} reviews" for n in ns], textposition="outside",
        customdata=[[n["node"], ui.node_desc(n["node"]), len(n["themes"])] for n in ns],
        hovertemplate="<b>%{y}</b><br>%{customdata[1]}<br>%{x:,} reviews · %{customdata[2]} themes<extra></extra>")
fig.update_layout(yaxis={"categoryorder": "array", "categoryarray": [ui.node_name(n["node"]) for n in nodes][::-1]},
                  height=None,
                  xaxis={"title": "Reviews that talk about this step",
                         "range": [0, max(n["ALL"]["k"] for n in nodes) * 1.22]},
                  legend={"orientation": "h", "y": -0.2, "x": 0, "xanchor": "left", "yanchor": "top"})
big = max(nodes, key=lambda n: n["ALL"]["k"])
low = min(nodes, key=lambda n: n["ALL"]["k"])
ui.style(fig, "Most evidence sits at the first job and the choice of provider",
         ui.subtitle(f"Reviews mentioning each step, out of {ui.num(total)} the AI read (a review can touch several)",
                     False, False))
ev = ui.chart(fig, key="tree", select=True)
ui.explain(f"Most evidence is about “{ui.node_name(big['node'])[3:].lower()}” ({ui.num(big['ALL']['k'])} reviews). "
           f"Only {low['ALL']['k']} reviews talk about “{ui.node_name(low['node'])[3:].lower()}”: people rarely write "
           "about that, so public reviews can't measure this step.")

node = ui.clicked(ev)
if node:
    n = next(x for x in nodes if x["node"] == node)
    st.markdown(f"### {ui.node_name(node)}")
    st.markdown(ui.node_desc(node))
    tids = [t.split(" ", 1)[0] for t in n["themes"]]
    if tids:
        st.markdown("**Themes at this step:** " + "; ".join(ui.theme_name(t) for t in tids))
        rel = ui.theme_relevance()
        rel = rel[rel["theme_id"].isin(tids) & rel["keep"]].sort_values("rel", ascending=False)
        picked = rel.drop_duplicates("item_id").merge(ui.apply_filters(ui.item_frame()), on="item_id")
        ui.show_quotes(picked, ui.node_name(node), key=f"nq_{node}", ordered=True)
    else:
        st.info("No theme sits at this step yet: the reviews that mention it are too few or too varied.")
    rows = {ui.source_name(s): n[s] for s in ui.SOURCE_ORDER if s in n}
    st.caption("By source: " + " · ".join(f"{s} {r['k']} of {ui.num(r['n'])}" for s, r in rows.items()))
else:
    st.caption("Click a step to see what customers say about it.")

ui.good_to_know([
    "This is a path, not a funnel: the numbers count reviews that mention a step, not customers lost between steps.",
    "How much each step matters for coming back is a judgement call (an assumption we can change), not a measurement.",
    "‘Can act on this’ means from the customer's side (app, messages, booking flow), without discounts or changes "
    "to professionals' pay.",
])

cad = ui.meta("m6").get("cadence")
if cad:
    import pandas as pd

    with st.expander("How often is each service needed?"):
        c = pd.DataFrame(cad)
        c = c[~c["suppressed"]]
        t = pd.DataFrame({
            "Service": [ui.value_name("service_category", x) for x in c["category"]],
            "Reviews": c["n"].astype(int),
            "Say the need comes back": (100 * c["recurring_or_seasonal"]).round(0).astype(int).astype(str) + "%",
            "Say it's a one-off": (100 * c["one_off"]).round(0).astype(int).astype(str) + "%",
        })
        st.dataframe(t, hide_index=True, width="stretch")
        st.caption("From what reviewers say about how often they need the service. Few reviews state it, so treat "
                   "these as rough.")
