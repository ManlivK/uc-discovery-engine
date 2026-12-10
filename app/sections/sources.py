"""Data sources: collection funnel per source (simple counts on the stored items table and collection log)."""

from __future__ import annotations


import pandas as pd
import plotly.graph_objects as go
from common import query_df, st

import ui

STEPS = [
    ("Collected", "TRUE"),
    ("Long enough to explain why (8+ words)", "NOT COALESCE(is_short, FALSE)"),
    ("Not a duplicate", "NOT COALESCE(is_short, FALSE) AND COALESCE(drop_reason, '') NOT IN ('duplicate', 'no_content')"),
    ("About Urban Company or home services", "relevant"),
    ("From India", "relevant AND COALESCE(drop_reason, '') <> 'non_india'"),
    ("Not the video creator's own reply", "relevant AND drop_reason IS NULL"),
    ("Written by a customer", "relevant AND drop_reason IS NULL AND speaker = 'customer'"),
    ("Read in detail by the AI", "relevant AND drop_reason IS NULL AND speaker = 'customer' AND label_sample IS NOT NULL"),
    ("Inside the analysis time window", "relevant AND drop_reason IS NULL AND speaker = 'customer' "
                                        "AND label_sample IS NOT NULL AND period = 'current'"),
]
ORDER = ["play", "appstore", "youtube", "reddit", "trustpilot"]


def render() -> None:
    sel = ", ".join(f"SUM(CASE WHEN {cond} THEN 1 ELSE 0 END) AS s{i}" for i, (_, cond) in enumerate(STEPS))
    df = query_df(f"SELECT source, {sel} FROM items WHERE source <> 'company_report' GROUP BY source")
    df = df.set_index("source").reindex(ORDER).fillna(0).astype(int)
    last = len(STEPS) - 1
    st.subheader(f"{ui.num(df[f's{last}'].sum())} of {ui.num(df['s0'].sum())} collected items reach the analysis")
    st.markdown("**5 review sources** (Google Play, App Store, YouTube split into two kinds of video, Reddit, "
                "Trustpilot) **+ company reports** (context only). Everything is public and from India.")
    play = query_df("SELECT fetched, kept, short_count FROM collection_log WHERE source = 'play' "
                    "ORDER BY run_at DESC LIMIT 1")
    if len(play):
        p = play.iloc[0]
        st.caption(f"Google Play: {ui.num(p['fetched'])} fetched; {ui.num(p['kept'])} kept "
                   f"({ui.num(p['short_count'])} short + {ui.num(p['kept'] - p['short_count'])} sample). The AI read "
                   "2,500 of the detailed sample, spread evenly over the months.")

    f = ui.active_filters()
    chosen = [s if s in ORDER else "youtube" for s in f["sources"]] or ORDER
    chosen = [s for s in ORDER if s in chosen]
    tot = df.loc[chosen].sum()
    fig = go.Figure(go.Funnel(
        y=[ui.wrap_label(s, 30) for s, _ in STEPS], x=[tot[f"s{i}"] for i in range(len(STEPS))],
        texttemplate="%{value:,} (%{percentInitial:.0%})", textfont={"size": 13},
        marker={"color": [ui.OKABE["blue"]] * (len(STEPS) - 2) + [ui.OKABE["green"], ui.OKABE["green"]]},
        hovertemplate="%{y}: %{x:,} (%{percentInitial} of collected)<extra></extra>"))
    label = "all sources" if len(chosen) == len(ORDER) else ", ".join(ui.source_name(s) for s in chosen)
    ui.style(fig, "Most collected items are too short to explain why",
             ui.subtitle(f"Items kept at each step, {label}", None, True), size="M")
    ui.chart(fig, key="src_funnel")
    short = tot["s0"] - tot["s1"]
    ui.explain(f"The biggest drop is short reviews: {ui.num(short)} items are under 8 words (like “good service”). "
               "They still count for the star mix, but are too short to say why someone comes back.")

    st.markdown("**Each source, step by step**")
    t = pd.DataFrame({ui.source_name(s): [int(df.loc[s, f"s{i}"]) for i in range(len(STEPS))] for s in ORDER},
                     index=[s for s, _ in STEPS])
    if st.toggle("Show as a chart (log scale)", key="src_chart"):
        fig2 = go.Figure()
        for i, s in enumerate(ORDER):
            fig2.add_bar(name=ui.source_label(s), y=[ui.wrap_label(n, 30) for n, _ in STEPS][::-1],
                         x=[int(df.loc[s, f"s{j}"]) for j in range(len(STEPS))][::-1], orientation="h",
                         marker_color=list(ui.SOURCE_COLOR.values())[i],
                         marker_pattern_shape=list(ui.SOURCE_PATTERN.values())[i],
                         hovertemplate=f"{ui.source_name(s)}<br>%{{y}}: %{{x:,}}<extra></extra>")
        fig2.update_layout(barmode="group", xaxis={"type": "log", "title": "Items (log scale)"})
        ui.style(fig2, "Google Play gives the most reviews; Reddit and Trustpilot only a few",
                 ui.subtitle("Items kept at each step, per source, log scale", None, False), size="XL")
        ui.chart(fig2, key="src_bars")
    else:
        st.dataframe(t.style.format("{:,}"), width="stretch")
    audit = ui.meta("audit").get("creator_and_promo", {})
    with st.expander("Good to know"):
        lines = ["YouTube comments come from two kinds of search: videos about Urban Company, and general "
                 "home-service or DIY videos that don't mention the brand. They are counted together in this funnel.",
                 "App Store reviews include some picked as ‘most helpful’ by Apple, so they are not a random sample.",
                 "Company reports (investor documents) are context only and are not counted here."]
        if audit:
            promo = audit.get("promotional", {})
            lines.append(f"Creator audit: {ui.num(audit['creator_comments_raw'])} YouTube comments were written by the "
                         f"video's own channel; {audit['creator_in_analysis']} of them had been counted as customer "
                         "reviews and are now excluded.")
            lines.append(f"Promotional comments (links, phone numbers, ‘subscribe’, promo codes and similar): "
                         f"{sum(v['relevant'] for v in promo.values())} among relevant items, "
                         f"{sum(v['in_analysis'] for v in promo.values())} in the analysis "
                         "(counted, not excluded): " + ", ".join(f"{ui.source_name(k)} {v['in_analysis']}"
                                                                  for k, v in promo.items()) + ".")
        st.markdown("\n".join(f"- {x}" for x in lines))
