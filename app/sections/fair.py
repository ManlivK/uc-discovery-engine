"""How we kept it fair: before/after charts for the three bias corrections. Stored source_meta and opportunities only."""

from __future__ import annotations

import math

import pandas as pd
import plotly.graph_objects as go
from common import st

import ui



def render() -> None:
    st.subheader("Three biases were found and corrected; each number is shown before and after")
    st.markdown(f"Public reviews are not a fair picture of all customers. We found three kinds of {ui.term('bias')} and "
                "corrected for each. The charts show each number before and after.", unsafe_allow_html=True)
    m6 = ui.meta("m6")
    w = m6["weights"]

    # ----------------------------------------------------------------------------- 1. star re-weighting
    st.subheader("1. Angry customers write more reviews")
    pg = {r["group"]: r for r in m6["play_group_bias"]}
    gs = [g for g in ui.GROUP_ORDER if g in pg]
    fig = go.Figure()
    fig.add_bar(y=[ui.group_name(g) for g in gs], x=[pg[g]["raw"] for g in gs], orientation="h", name="As written",
                marker={"color": ui.OKABE["grey"], "pattern": {"shape": "/"}}, text=[ui.pct(pg[g]["raw"]) for g in gs],
                textposition="outside", hovertemplate="%{y}<br>As written: %{x:.1%}<extra></extra>")
    fig.add_bar(y=[ui.group_name(g) for g in gs], x=[pg[g]["reweighted"] for g in gs], orientation="h",
                name="Re-weighted to the real star mix", marker={"color": ui.OKABE["blue"]},
                text=[ui.pct(pg[g]["reweighted"]) for g in gs], textposition="outside",
                hovertemplate="%{y}<br>Re-weighted: %{x:.1%}<extra></extra>")
    fig.update_layout(barmode="group", xaxis={"tickformat": ".0%", "title": "Share of Google Play reviews"},
                      yaxis={"autorange": "reversed"})
    e = pg["experience_failure"]
    ui.style(fig, "Re-weighting shrinks every kind of complaint",
             ui.subtitle(f"Google Play, {ui.num(w['n'])} reviews the AI read; before vs after", None, False), size="S")
    ui.chart(fig, key="fair_stars")
    ui.explain(f"As written, {ui.pct(e['raw'])} of Play reviews describe something going wrong with the service. Once each "
               f"review is weighted so the star mix matches all {w['public_ratings_total'] / 1e6:.1f} million ratings, it's "
               f"{ui.pct(e['reweighted'])}.")

    # ----------------------------------------------------------------------------- 2. our own searches
    st.subheader("2. Our own searches can inflate a topic")
    opp = ui.opportunities()
    q = opp[(opp["n_query_excluded_members"] > 0) & opp["driver_group"].isin(ui.GROUP_ORDER)].copy()
    q["drop"] = q["reach_sqrt_full"] - q["reach_balanced"]
    q = q[q["drop"] > 0.005].sort_values("drop", ascending=False)
    if len(q):
        fig2 = go.Figure()
        fig2.add_bar(y=q["name"], x=q["reach_sqrt_full"], orientation="h", name="Including reviews from our searches",
                     marker={"color": ui.OKABE["grey"], "pattern": {"shape": "/"}}, text=[ui.pct(v, 1) for v in q["reach_sqrt_full"]],
                     textposition="outside", hovertemplate="%{y}<br>Before: %{x:.1%}<extra></extra>")
        fig2.add_bar(y=q["name"], x=q["reach_balanced"], orientation="h", name="Without them (used in the ranking)",
                     marker={"color": ui.OKABE["orange"]}, text=[ui.pct(v, 1) for v in q["reach_balanced"]],
                     textposition="outside", customdata=q["n_query_excluded_members"],
                     hovertemplate="%{y}<br>After: %{x:.1%} (%{customdata} reviews left out)<extra></extra>")
        fig2.update_layout(barmode="group", xaxis={"tickformat": ".0%", "title": "Share of reviews giving a reason"},
                           yaxis={"autorange": "reversed"})
        t = q.iloc[0]
        fig2.update_yaxes(ticktext=[ui.wrap_label(n, 30) for n in q["name"]], tickvals=list(q["name"]))
        ui.style(fig2, "Leaving out search-driven reviews shrinks topics we searched for",
                 ui.subtitle("Themes whose share changed by more than half a point; share of reviews giving a reason",
                             True, False), size="S")
        ui.chart(fig2, key="fair_query")
        ui.explain(f"Some YouTube searches were aimed at specific topics (such as “{t['name'].lower()}”), so the comments "
                   f"they found naturally talk about it. Leaving them out drops its share from {ui.pct(t['reach_sqrt_full'], 1)} to "
                   f"{ui.pct(t['reach_balanced'], 1)}.")

    # ----------------------------------------------------------------------------- 3. fast vs careful model
    st.subheader("3. The fast AI model misses some quiet reasons")
    cal = ui.meta("evidence_log").get("model_calibration", {})
    rates = pd.DataFrame(cal.get("rates", []))
    if len(rates):
        rates = rates[rates["group"] == "ALL"] if "ALL" in set(rates["group"]) else rates
        rates = rates[rates["code"].isin(ui._yaml()[0]["non_repeat_drivers"]) & ((rates["sonnet_k"] + rates["haiku_k"]) >= 5)]
        rates = rates[rates["undercount_factor"].map(lambda v: v is not None and not (isinstance(v, float) and math.isnan(v)))]
        rates = rates.sort_values("undercount_factor", ascending=False).head(10)
        fig3 = go.Figure(go.Bar(
            y=[ui.code_name(c, "non_repeat_drivers") for c in rates["code"]], x=rates["undercount_factor"], orientation="h",
            marker={"color": [ui.OKABE["vermillion"] if v > 1.1 else ui.OKABE["blue"] for v in rates["undercount_factor"]],
                    "pattern": {"shape": ["x" if v > 1.1 else "" for v in rates["undercount_factor"]]}},
            text=[f"×{v:.2f}" for v in rates["undercount_factor"]], textposition="outside",
            customdata=rates[["haiku_k", "sonnet_k", "n"]].values,
            hovertemplate="%{y}<br>Fast model found %{customdata[0]}, careful model %{customdata[1]} "
                          "(out of %{customdata[2]} reviews)<extra></extra>"))
        fig3.add_vline(x=1, line_dash="dash", line_color="#555")
        fig3.update_layout(yaxis={"autorange": "reversed"}, xaxis={"title": "Careful model ÷ fast model (1 = same)",
                           "range": [0, rates["undercount_factor"].max() * 1.15]})
        n_cal = sum(cal.get("sample", {}).values())
        fig3.update_yaxes(ticktext=[ui.wrap_label(ui.code_name(c, "non_repeat_drivers"), 30) for c in rates["code"]],
                          tickvals=[ui.code_name(c, "non_repeat_drivers") for c in rates["code"]])
        ui.style(fig3, "The careful model finds some reasons more often",
                 ui.subtitle(f"Same {n_cal} reviews read by both models; reasons found at least 5 times", None, False),
                 size="M")
        ui.chart(fig3, key="fair_models")
        ui.explain("Bars to the right of the dashed line are reasons the fast model under-counts. We report this "
                   "beside the results rather than changing them, because the check set is small.")

    ui.good_to_know([
        f"Play re-weighting matches the {ui.num(w['public_ratings_total'])} public star ratings and the real number of "
        f"reviews per month. After re-weighting, the {ui.num(w['n'])} reviews carry the information of about "
        f"{w['n_eff']:.0f} (some reviews count up to {w['w_max']:.1f}× and others as little as {w['w_min']:.2f}×).",
        "The App Store doesn't publish its star breakdown, so App Store reviews are shown as written and flagged.",
        "Reddit posts were collected by hand and lean towards people who name the brand.",
        "The fast model labelled most reviews; the careful model re-read a check set of the same reviews. The ratios "
        "are shown as notes and never change the ranking.",
    ])
