"""Where Urban Company could act: bubble chart + ranked list from the stored `opportunities` table.

The advanced weight sliders re-run engine.opportunity.score_frame (the same pure function that produced the stored
scores) on the stored score parts; with default weights the result equals the stored ranking.
"""

from __future__ import annotations

import plotly.graph_objects as go
from common import st

import ui
from engine.opportunity import TOP, default_params, load_tree, score_frame  # noqa: E402

ui.page_title("Where Urban Company could act from the customer's side",
              "Cancellations affect the most reviews; app problems, reaching a human and unclear scope are "
              "also within reach.")
ui.caveat_link()
st.markdown("Each bubble is a reason customers don't come back. **Further right** = affects more customers. "
            "**Higher** = Urban Company can do more about it from the customer's side (app, messages, booking). "
            "**Bigger** = stronger evidence. **Click a bubble** for quotes.")
show_flagged = st.toggle("Also show reasons whose fix needs price or pay changes (not ranked)", value=False)

opp = ui.opportunities()
opp = opp[opp["ranking"] != "not_ranked"].copy()
tree = load_tree()
p = default_params(tree)

with st.expander("Advanced: change the weights (these are judgement calls, not measurements)"):
    st.caption("Moving a slider re-ranks the list below. The defaults are the ones used everywhere else. Step 1 "
               "(a first booking that counts) defaults to 0: it decides which bookings start the 90-day clock, which "
               "Urban Company can't change from the customer's side.")
    c1, c2 = st.columns(2)
    names = {"reach": "How many it affects", "leverage": "How much it matters for coming back",
             "controllability": "How much Urban Company controls it", "confidence": "Strength of evidence"}
    for k in p["exp"]:
        p["exp"][k] = c1.slider(f"Importance: {names[k]}", 0.0, 2.0, float(p["exp"][k]), 0.1, key=f"exp_{k}")
    for k in p["node"]:
        p["node"][k] = c2.slider(f"Weight of step {ui.node_name(k)}", 0.0, 1.0, float(p["node"][k]), 0.05,
                                 key=f"node_{k}")
    p["ctrl"]["partial"] = c1.slider("Credit for ‘partly controllable’", 0.0, 1.0, float(p["ctrl"]["partial"]), 0.05)

o = score_frame(opp, p, reach_col="reach_balanced")

BAND = {"yes": 2, "partial": 1, "no": 0}
o["band"] = o["controllable"].map(BAND).fillna(0).astype(float)
o = o.sort_values("reach_balanced").reset_index(drop=True)
o["y"] = o["band"]
for b in BAND.values():                       # spread bubbles inside a band so they don't overlap
    idx = o.index[o["band"] == b]
    for j, i in enumerate(idx):
        o.loc[i, "y"] = b + ((j % 7) - 3) * 0.14
hq = ui.hover_quotes()
fig = go.Figure()
top8_ids = o[~o["constraint_flag"]].sort_values("score", ascending=False).head(8)["theme_id"].tolist()
top8 = {t: i + 1 for i, t in enumerate(top8_ids)}
LABEL_POS = {7: "bottom left", 8: "top left", 4: "bottom right"}   # neighbours in the crowded 'Partly' band
for g in ui.GROUP_ORDER + (["flagged"] if show_flagged else []):
    x = o[o["constraint_flag"]] if g == "flagged" else o[(o["driver_group"] == g) & ~o["constraint_flag"]]
    if x.empty:
        continue
    fig.add_scatter(
        x=x["reach_balanced"], y=x["y"], mode="markers+text",
        text=[f"<b>{top8[t]}</b>" if t in top8 else "" for t in x["theme_id"]],
        textposition=[LABEL_POS.get(top8.get(t), "top right") for t in x["theme_id"]], textfont={"size": 14},
        name="Needs price or pay changes (not ranked)" if g == "flagged" else ui.group_name(g),
        marker={"size": 10 + 28 * x["evidence_confidence"].fillna(0), "sizemode": "diameter",
                "color": ui.OKABE["grey"] if g == "flagged" else ui.GROUP_COLOR[g],
                "symbol": "x" if g == "flagged" else ui.GROUP_SYMBOL[g], "opacity": 0.75,
                "line": {"width": 1, "color": "#333"}},
        customdata=[[t, ui.lever_plain(lv), ui.hover_block(hq.get(t, [])), ui.num(n)]
                    for t, lv, n in zip(x["theme_id"], x["lever"], x["n_members"])],
        hovertext=x["name"],
        hovertemplate="<b>%{hovertext}</b><br>Affects %{x:.1%} of reviews giving a reason (%{customdata[3]} reviews)"
                      "<br>What Urban Company could do: %{customdata[1]}<br><br>%{customdata[2]}<extra></extra>")
fig.update_layout(yaxis={"tickvals": [0, 1, 2], "range": [-0.6, 2.6],
                         "ticktext": ["Not from the<br>customer side", "Partly", "Yes"],
                         "title": "Can Urban Company act on it?"},
                  xaxis={"tickformat": ".0%", "title": "How many customers it affects (share of reviews giving a reason)",
                         "range": [-0.005, o["reach_balanced"].max() * 1.15]})
lead = o[~o["constraint_flag"]].sort_values("score", ascending=False).iloc[0]
n_shown = int((~o["constraint_flag"]).sum()) + (int(o["constraint_flag"].sum()) if show_flagged else 0)
ui.style(fig, f"“{lead['name']}” affects the most reviews giving a reason",
         ui.subtitle(f"{n_shown} themes; share of reviews giving a reason; bubble size = strength of evidence; "
                     "the top 8 are numbered (key below)", True, False), size="L")
ev = ui.chart(fig, key="act_bubbles", select=True)
names_by_id = dict(zip(o["theme_id"], o["name"]))
key_items = list(top8.items())
k1, k2 = st.columns(2)
for col, part in ((k1, key_items[:4]), (k2, key_items[4:])):
    col.markdown("\n".join(f"{i}. {names_by_id[t]}" for t, i in part))
lead_a00 = o[o["theme_id"] == "v3:A00"]
lead_share = ui.pct(lead_a00["reach_balanced"].iloc[0]) if len(lead_a00) else ui.pct(lead["reach_balanced"])
ui.explain(f"‘Last-minute cancellations and no-shows’ affects {lead_share} of reviews giving a reason. Urban Company "
           "can act on it partly from the customer's side (confirm or offer alternatives before any change; never "
           "reschedule without consent); the full fix sits with supply and professional management, outside this "
           "analysis's scope.")
tid = ui.clicked(ev)
if tid:
    ui.show_theme_quotes(tid, ui.apply_filters(ui.item_frame()), key=f"aq_{tid}")

# ----------------------------------------------------------------------------- ranked lists
st.subheader("The ranked list")
LISTS = [("nothing_went_wrong", "Nothing went wrong, they just didn't come back (the core problem in the brief)"),
         ("fulfilment_failure", "Booking or delivery fell through"),
         ("experience_failure", "Something went wrong with the service"), ("price", "Price")]
cols = st.columns(2)
for i, (rk, title) in enumerate(LISTS):
    g = o[(o["ranking"] == rk) & ~o["constraint_flag"] & (o["score"] > 0)].sort_values("score", ascending=False).head(TOP)
    with cols[i % 2].container(border=True):
        st.markdown(f"**{title}**")
        if g.empty:
            st.caption("Nothing rankable here: every fix needs price or pay changes.")
        for j, r in enumerate(g.itertuples(), 1):
            badges = []
            if r.robust:
                badges.append("✅ stays in the top 3 when any one source is removed")
            if isinstance(r.tied_with, str) and r.tied_with:
                badges.append("≈ tied with " + " and ".join(f"“{ui.theme_name(t.strip())}”"
                                                         for t in r.tied_with.split(",")))
            if r.query_driven:
                badges.append("⚠ partly driven by our own searches")
            st.markdown(f"{j}. **{r.name}** · affects {ui.pct(r.reach_balanced)}  \n"
                        f"&nbsp;&nbsp;&nbsp;➜ {ui.lever_plain(r.lever)}"
                        + (f"  \n&nbsp;&nbsp;&nbsp;<span style='color:#555;font-size:0.9rem'>{' · '.join(badges)}</span>"
                           if badges else ""), unsafe_allow_html=True)
        flagged = o[(o["ranking"] == rk) & o["constraint_flag"]]
        if len(flagged):
            st.caption("Not ranked (needs price or pay changes): " + "; ".join(flagged["name"]))

def sens_text() -> str:
    sens = ui.meta("m6").get("sensitivity", {})
    parts = [f"{dict(LISTS).get(rk, rk).split(' (')[0]}: the top 5 stayed the same in "
             f"{ui.pct(s['joint_random']['top5_set_unchanged'])} of {s['joint_random']['runs']} runs"
             for rk, s in sens.items() if rk in dict(LISTS)]
    return ("Stress test: we moved every weight up or down by as much as 20% at random. " + "; ".join(parts) + "."
            if parts else "")


ties = o[o["tied_with"].notna() & (o["tied_with"] != "")]
if len(ties):
    t = ties.iloc[0]
    others = " and ".join(f"“{ui.theme_name(x.strip())}”" for x in t["tied_with"].split(","))
    st.info(f"≈ “{t['name']}” scores within 5% of {others}. Treat them as equal: small changes to the weights swap "
            "their order.")

ui.good_to_know([
    "How the order is decided: how many customers it affects × how much it matters for coming back × how much "
    "Urban Company controls it × strength of evidence. Ideas that need discounts, price changes or changes to "
    "professionals' pay score zero.",
    "Strength of evidence is higher when several sources agree, when happy or neutral reviewers mention it too, and "
    "when the AI's quotes were checked word-for-word.",
    "Inside each band the bubbles are spread out so they don't overlap; height within a band means nothing.",
    sens_text(),
])
