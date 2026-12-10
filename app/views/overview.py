"""Overview: executive summary, shared caveats, KPIs, the key bias chart and how the engine works. Stored tables only."""

from __future__ import annotations

import html

import plotly.graph_objects as go
from common import query_df, st

import ui

items = ui.item_frame()
bias = ui.meta("evidence_log").get("play_negativity_bias", {})
opp = ui.opportunities()
ag = ui.meta("m8").get("agreement")
cost = query_df("SELECT COUNT(*) AS runs, SUM(cost_usd) AS usd FROM runs").iloc[0]
collected = query_df("SELECT COUNT(*) AS n FROM items WHERE source <> 'company_report'").iloc[0, 0]
read_by_ai = query_df("""SELECT COUNT(*) FROM items WHERE source <> 'company_report' AND relevant
                         AND drop_reason IS NULL AND speaker = 'customer' AND label_sample IS NOT NULL""").iloc[0, 0]
cb = ui._yaml()[0]
nww_codes = {c for c, v in cb["non_repeat_drivers"].items() if v["driver_group"] == "nothing_went_wrong"}

top = opp[(opp["ranking"] == "fulfilment_failure") & (opp["rank"] == 1)].iloc[0]
pg = {r["group"]: r for r in ui.meta("m6")["play_group_bias"]}
pse_reminder = int(query_df("""SELECT COUNT(*) FROM items i JOIN labels l ON l.item_id = i.item_id AND
                                   l.model = i.label_model WHERE i.label_sample IS NOT NULL AND i.drop_reason IS NULL
                                   AND i.period = 'current' AND list_contains(l.post_service_expectations,
                                   'reminder_for_next_service')""").iloc[0, 0])
src_rates = {s: v.get("rate") for s, v in __import__("json").loads(top["reach_by_source"]).items()
             if (v.get("n") or 0) >= 10 and v.get("rate") is not None}
strong = {s: r for s, r in src_rates.items() if r >= 0.10 and s not in ui.SMALL_SOURCES}
non = items[items["repeat_signal"].isin(["did_not_repeat", "will_not_repeat", "switched_to_alternative"])]
nr_counts = non["non_repeat_drivers"].explode().dropna().value_counts()
nr_counts = nr_counts[nr_counts.index != "other_emergent"]
c1_code, c2_code = nr_counts.index[0], nr_counts.index[1]
happy_app = items[items["source"].isin(["play", "appstore"]) & (items["rating"] >= 4)]
happy_k = int(happy_app["non_repeat_drivers"].map(lambda v: bool(set(v) & nww_codes)).sum())
reminder_k = int(items["repeat_drivers"].map(lambda v: "reminder_or_habit" in v).sum())


def agreement_total(a: dict) -> tuple[int, int]:
    n = k = 0
    for r in a["fields"].values():
        share = r.get("agreement", r.get("exact_agreement"))
        n += r["n"]
        k += round(share * r["n"])
    return k, n


st.title("Repeat bookings are lost in two ways")
# Subheading: phrases use the chart colours (darker shade of 'something went wrong' vermillion for 5.2:1 contrast on
# white; 'nothing went wrong' blue is 5.2:1) and are bold, so meaning never rests on colour alone.
st.markdown(
    "<p style='font-size:1.4rem;line-height:1.4;font-weight:500;margin:-0.6rem 0 0.8rem'>Cancellations and service "
    "failures <b style='color:#B34E00'>push some customers away</b>, while happy customers are "
    "<b style='color:#0072B2'>rarely given a reason to come back</b>.</p>", unsafe_allow_html=True)
st.markdown("An independent analysis of public reviews and comments from India, read with the help of AI, on why "
            "Urban Company customers do or don't book again within 90 days.")

# ----------------------------------------------------------------------------- executive summary
st.subheader("Executive summary")
findings = [
    (f"Most customers are happy: after bias correction only {ui.pct(pg['experience_failure']['reweighted'])} of "
     "Google Play reviews describe something going wrong with the service as a reason.",
     "Bad experiences can't be the main reason people don't return."),
    (f"Quiet drop-off is rarely written down: only {happy_k} of {ui.num(len(happy_app))} happy (4–5★) app reviews "
     f"({ui.pct(happy_k / len(happy_app))}) say why they didn't come back when nothing went wrong. {pse_reminder} "
     f"reviews ask for a reminder; only {reminder_k} say a reminder brought them back.",
     "The biggest group may be happy customers who simply don't think of Urban Company when the next need comes up."),
    (f"Last-minute cancellations and no-shows are the most common reason given ({ui.pct(top['reach_balanced'])} of "
     "reviews that give a reason), and the only theme mentioned by at least 1 in 10 reason-giving reviews in more "
     "than one source (" + ", ".join(f"{ui.source_name(s)} {ui.pct(r)}" for s, r in strong.items()) + ").",
     "A returning customer is lost if the next booking falls through, so this is the main risk to any "
     "repeat-booking idea."),
]
for i, (f_, m) in enumerate(findings, 1):
    st.markdown(f"**{i}. {f_}**  \n<span style='color:#444'>What it means for repeat bookings: {m}</span>",
                unsafe_allow_html=True)
st.markdown(
    "**What public reviews can't show:** whether happy customers simply forget (only "
    f"{reminder_k} reviews credit a reminder or routine for bringing them back), how people notice a service is due, "
    "and whether a local provider or their maid replaces Urban Company after a good first job. Happy customers rarely "
    "write about any of this.")

ui.read_this_first(expanded=False)

# ----------------------------------------------------------------------------- KPI tiles
st.subheader("At a glance")
agree = ("pending", "AI agrees with a person", "The hand-labelled check isn't finished yet.")
if ag and ag.get("n_items"):
    k, n = agreement_total(ag)
    agree = (ui.pct(k / n), "AI agrees with a person",
             f"{k} of {n} field decisions on {ag['n_items']} hand-labelled reviews ([] and ‘none’ count as the same).")
ui.tiles([
    (ui.num(collected), "reviews and comments collected", "Public, India only."),
    ("5", "sources, plus company reports",
     "Google Play, App Store, YouTube (two kinds of video), Reddit, Trustpilot; company reports as context only."),
    (ui.num(len(items)), f"in the analysis, of {ui.num(read_by_ai)} read by the AI",
     "Reviews the AI read in detail that fall inside each source's analysis time window."),
    (f"${cost['usd']:.2f}", "total AI cost", f"Exact sum of all {int(cost['runs'])} recorded AI runs (${cost['usd']:.4f})."),
    agree,
])
st.caption(ui.THEME_LINE + ".")
st.markdown("**What's in this engine**")
e1, e2, e3, e4 = st.columns(4)
if e1.button("📋 The 8 questions, answered", width="stretch"):
    st.switch_page("views/questions.py")
if e2.button("🎯 Opportunities, ranked", width="stretch"):
    st.switch_page("views/act.py")
if e3.button("⚖️ Bias fixes and AI accuracy", width="stretch"):
    st.switch_page("views/trust.py")
if e4.button("📄 AI Evidence Log", width="stretch"):
    st.session_state["trust_tab"] = "Downloads"
    st.switch_page("views/trust.py")
b1, b2, b3 = st.columns(3)
if b1.button("💬 Ask the reviews a question", width="stretch"):
    st.session_state["ask_mode"] = "ask"
    st.switch_page("views/ask.py")
if b2.button("🧪 Try the AI on your own review", width="stretch"):
    st.session_state["ask_mode"] = "classify"
    st.switch_page("views/ask.py")
if b3.button("🗣️ See what customers say", width="stretch"):
    st.switch_page("views/customers.py")

# ----------------------------------------------------------------------------- the key bias chart
stars = ["1", "2", "3", "4", "5"]
fig = go.Figure()
fig.add_bar(name=f"All Play ratings ({bias['public_ratings_total'] / 1e6:.1f} million)",
            x=[f"{s}★" for s in stars], y=[bias["public_histogram_pct"][s] / 100 for s in stars],
            marker_color=ui.OKABE["blue"], text=[ui.pct(bias["public_histogram_pct"][s] / 100) for s in stars],
            textposition="outside", hovertemplate="%{x}: %{y:.1%} of all ratings<extra></extra>")
fig.add_bar(name=f"Detailed reviews we read ({ui.num(bias['substantive_sample_n'])})",
            x=[f"{s}★" for s in stars], y=[bias["substantive_sample_pct"][s] / 100 for s in stars],
            marker_color=ui.OKABE["vermillion"], marker_pattern_shape="/",
            text=[ui.pct(bias["substantive_sample_pct"][s] / 100) for s in stars], textposition="outside",
            hovertemplate="%{x}: %{y:.1%} of detailed reviews<extra></extra>")
fig.update_layout(barmode="group", yaxis={"title": "Share of ratings", "range": [0, 1], "tickformat": ".0%"})
ui.style(fig, "Happy customers rate; unhappy customers write",
         ui.subtitle(f"Google Play, India: {bias['public_ratings_total'] / 1e6:.1f} million ratings vs "
                     f"{ui.num(bias['substantive_sample_n'])} reviews of 8+ words", False, False), size="S")
ui.chart(fig, key="ov_stars")
five_all, one_star = bias["public_histogram_pct"]["5"], bias["substantive_sample_pct"]["1"]
ui.explain(f"{ui.pct(five_all / 100)} of people who rate the app give 5★, but {ui.pct(one_star / 100)} of people who "
           "write a detailed review give 1★. That is why Play numbers are re-weighted to the real star mix.")

# ----------------------------------------------------------------------------- how it works
st.subheader("How the engine works")
steps = [
    ("Collect", f"{ui.num(collected)} public reviews and comments from India"),
    ("Clean", "Remove duplicates, off-topic posts, creators' own replies and personal details"),
    ("Label", f"AI reads {ui.num(read_by_ai)} detailed reviews ({ui.num(len(items))} in the analysis): service, "
              "feeling, will they return, why"),
    ("Group into themes", "Similar reasons grouped into themes a person checked (25 shown)"),
    ("Check for bias", "Re-weight angry reviews, remove topics our own searches over-collected"),
    ("Rank opportunities", "What affects many customers and Urban Company can act on"),
    ("Validate with a human", "A person labels 20 reviews blind to measure the AI's accuracy"),
]
boxes = "".join(
    f"<div style='flex:1;min-width:0;background:#{'e8f1fa' if i % 2 == 0 else 'f3f3f3'};border-radius:10px;"
    f"padding:10px 12px'><div style='font-weight:700;color:{ui.ACCENT}'>{i + 1}. {html.escape(t)}</div>"
    f"<div style='font-size:0.9rem;color:#333;margin-top:4px'>{html.escape(d)}</div></div>"
    + ("<div style='align-self:center;font-size:1.4rem;color:#999'>→</div>" if i < len(steps) - 1 else "")
    for i, (t, d) in enumerate(steps))
st.html(f"<div style='display:flex;gap:4px;flex-wrap:nowrap;overflow-x:auto'>{boxes}</div>")

st.subheader("See one review the way the AI does")
ui.random_review("start_rr")

with st.expander("Good to know"):
    st.markdown(
        "- **What counts as coming back:** a customer's first completed booking in a month starts a 90-day clock. "
        "They count as coming back if they complete any later booking, in any service, within 90 days. Redos, "
        "warranty visits and refunded bookings don't count. InstaHelp can't start the clock but does count as a return.\n"
        "- **What Urban Company could change:** only things customers see and do. Ideas that need discounts, "
        "coupons, memberships, price changes, or changes to how professionals are paid or managed are flagged and "
        "not ranked.\n- **Data:** public sources only (no private Urban Company data), India only.")
