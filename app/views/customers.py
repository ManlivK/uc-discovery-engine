"""What customers say: Themes · Four kinds of reason · Come back vs don't · Over time. Stored tables only."""

from __future__ import annotations

import json

import pandas as pd
import plotly.graph_objects as go
from common import query_df, st

import ui

ui.page_title('Cancellations lead, followed by poor service, app problems and price',
              "'Nothing went wrong' reasons are rarely written down.")
ui.caveat_link()

opp_all = ui.opportunities()
opp = opp_all[opp_all["driver_group"].isin(ui.GROUP_ORDER)].copy()
hq = ui.hover_quotes()
f = ui.active_filters()
nr_n = ui.meta("m6")["meta"]["nr_items_by_source"]
items_all = ui.item_frame()
items = ui.apply_filters(items_all)
cb = ui._yaml()[0]
groups = {g: {c for c, v in cb["non_repeat_drivers"].items() if v["driver_group"] == g} for g in ui.GROUP_ORDER}


def theme_quotes(tid: str, key: str) -> None:
    ui.show_theme_quotes(tid, items, key=key)


tab_t, tab_k, tab_c, tab_o = st.tabs(["Themes", "Four kinds of reason", "Come back vs don't", "Over time"])

# ============================================================================= Themes
with tab_t:
    st.markdown(f"Reviews that give a reason for not coming back, grouped into {ui.term('theme', 'themes')}. "
                f"{ui.THEME_LINE}. **Click a bar or cell** to read what customers say.", unsafe_allow_html=True)
    view = st.segmented_control("View", ["All sources together", "By source (table)"], default="All sources together",
                                key="themes_view")
    if view == "All sources together":
        cats = f["categories"]
        if len(cats) == 1:
            cs = query_df("SELECT theme_id, n, rate_raw, suppressed FROM theme_stats WHERE dim = 'category' "
                          "AND dim_value = ?", [cats[0]]).set_index("theme_id")
            opp["value"] = opp["theme_id"].map(cs["rate_raw"])
            opp["small"] = opp["theme_id"].map(cs["suppressed"]).fillna(True) | \
                opp["theme_id"].map(cs["n"]).fillna(0).lt(ui.MIN_N)
            base = (f"{ui.value_name('service_category', cats[0])} reviews giving a reason "
                    f"(n={ui.num(cs['n'].max() if len(cs) else 0)})")
            sub = ui.subtitle(base, False, True)
        else:
            opp["value"] = opp["reach_balanced"]
            opp["small"] = False
            sub = ui.subtitle(f"Share of the {ui.num(sum(nr_n.values()))} reviews that give a reason, all sources",
                              True, False)
        d = opp.sort_values("value", ascending=True)        # one order: by size (title and order agree)
        fig = go.Figure()
        for g in ui.GROUP_ORDER:                          # traces per group only for colour + pattern + legend
            x = d[d["driver_group"] == g]
            if x.empty:
                continue
            fig.add_bar(
                y=[ui.wrap_label(n, 40) for n in x["name"]], x=x["value"].fillna(0), orientation="h",
                name=ui.group_name(g),
                marker={"color": [ui.OKABE["grey"] if s else ui.GROUP_COLOR[g] for s in x["small"]],
                        "pattern": {"shape": ui.GROUP_PATTERN[g]}},
                text=["too few reviews" if s else ui.pct(v) for v, s in zip(x["value"], x["small"])],
                textposition="outside",
                customdata=[[t, ui.theme_desc(t), ui.hover_block(hq.get(t, [])), ui.num(n)]
                            for t, n in zip(x["theme_id"], x["n_members"])],
                hovertemplate="<b>%{y}</b><br>%{customdata[1]}<br>%{x:.1%} · %{customdata[3]} reviews in this theme"
                              "<br><br>%{customdata[2]}<extra></extra>")
        fig.update_layout(yaxis={"categoryorder": "array", "categoryarray": [ui.wrap_label(n, 40) for n in d["name"]]},
                          xaxis={"tickformat": ".0%", "title": "Share of reviews giving a reason",
                                 "range": [0, d["value"].max() * 1.18]})
        top, second = d.iloc[-1], d.iloc[-2]
        ahead = (top["value"] or 0) >= 2 * (second["value"] or 0)
        ui.style(fig, f"“{top['name']}” is the most-mentioned reason" + (", well ahead of the rest" if ahead else ""),
                 sub, height=44 * len(d) + 300)
        ev = ui.chart(fig, key="themes_chart", select=True)
        ui.explain(f"“{top['name']}” is mentioned in {ui.pct(top['value'])} of reviews that give a reason"
                   + (", more than twice" if ahead else ", compared with") + f" the next one "
                   f"(“{second['name'].lower()}”, {ui.pct(second['value'])}). Colour and pattern show the four kinds "
                   "of reason.")
        tid = ui.clicked(ev)
    else:
        srcs = [s for s in ui.SOURCE_ORDER if not f["sources"] or s in f["sources"]]
        d = opp.sort_values("reach_balanced", ascending=False)
        z, txt, cd = [], [], []
        for _, r in d.iterrows():
            rb = json.loads(r["reach_by_source"])
            row, trow, crow = [], [], []
            for s in srcs:
                cell = rb.get(s) or {}
                n, rate = cell.get("n") or 0, cell.get("rate")
                small = n < ui.MIN_N or rate is None
                row.append(None if small else rate)
                trow.append("too few" if small else ui.pct(rate))
                crow.append([r["theme_id"], cell.get("k", 0), n])
            z.append(row)
            txt.append(trow)
            cd.append(crow)
        cols = [ui.source_label(s, nr_n.get(s), wrap=True) for s in srcs]
        hm = go.Figure(go.Heatmap(
            z=z, x=cols, y=[ui.wrap_label(n, 40) for n in d["name"]], text=txt, texttemplate="%{text}",
            textfont={"size": 13}, colorscale=[[0, "#F4F7FB"], [1, ui.ACCENT]], showscale=False, xgap=2, ygap=2,
            customdata=cd, hovertemplate="<b>%{y}</b><br>%{x}<br>%{customdata[1]} of %{customdata[2]} reviews "
                                         "giving a reason<extra></extra>"))
        hm.update_layout(yaxis={"autorange": "reversed"}, xaxis={"side": "top"}, plot_bgcolor="#E0E0E0")
        tops = []
        for s in srcs:
            # only cells that pass the small-sample rule: at least 10 reviews in the cell (and in the column)
            rates = {}
            for _, r in d.iterrows():
                cell = json.loads(r["reach_by_source"]).get(s) or {}
                if (cell.get("n") or 0) >= ui.MIN_N and (cell.get("k") or 0) >= ui.MIN_N:
                    rates[r["name"]] = cell.get("rate")
            best = ui.top_key(rates)
            tops.append(f"{ui.source_name(s)}: “{best}” ({ui.pct(rates[best])})" if best
                        else f"{ui.source_name(s)}: too few reviews to name a top reason")
        st.markdown("**The top complaint by source: app reviews lead with cancellations**")
        st.caption(ui.subtitle("Share of each source's reviews that give a reason (n in each column)", None, True)
                   + "; Play bias-adjusted, others as written")
        ui.style(hm, "", "", height=ui.HEIGHTS["XL"] + 60)
        hm.update_layout(title=None, margin={"t": 90})
        ev = ui.chart(hm, key="themes_heat", select=True)
        ui.explain("The top reason differs by source (only cells with at least 10 reviews are named). "
                   + "; ".join(tops) + ".")
        tid = ui.clicked(ev)
    if tid:
        theme_quotes(tid, f"tq_{tid}")
    else:
        st.caption("Click a bar or cell to read real customer quotes for that theme.")
    with st.expander("Good to know"):
        st.markdown("- The combined number gives each source a say in proportion to the square root of its size, so "
                    "Google Play can't drown out smaller sources.\n- Reviews we found by searching for a theme's own "
                    "topic are left out of that theme's number.\n- One theme, being put off by a viral video, is about "
                    "first bookings rather than coming back, so it isn't shown.")

# ============================================================================= Four kinds
with tab_k:
    view_k = st.segmented_control("Numbers", ["Bias-corrected (Google Play)", "As written"],
                                  default="Bias-corrected (Google Play)", key="why_view") or "Bias-corrected (Google Play)"
    srcs = [s for s in ui.SOURCE_ORDER if s in set(items["row_group"])]
    pg = {r["group"]: r for r in ui.meta("m6")["play_group_bias"]}
    fig = go.Figure()
    for g in ui.GROUP_ORDER:
        ys, texts, ns = [], [], []
        for s in srcs:
            x = items[items["row_group"] == s]
            n = len(x)
            rate = x["non_repeat_drivers"].map(lambda v: bool(set(v) & groups[g])).mean() if n else 0
            if view_k.startswith("Bias") and s == "play":
                rate = pg[g]["reweighted"]
            ys.append(0 if n < ui.MIN_N else rate)
            texts.append("too few" if n < ui.MIN_N else ui.pct(rate))
            ns.append(n)
        fig.add_bar(x=[ui.source_label(s, n, wrap=True) for s, n in zip(srcs, ns)], y=ys, name=ui.group_name(g),
                    text=texts, textposition="outside",
                    marker={"color": ui.GROUP_COLOR[g], "pattern": {"shape": ui.GROUP_PATTERN[g]}},
                    customdata=[[g, n] for n in ns],
                    hovertemplate=f"<b>{ui.group_name(g)}</b><br>%{{x}}: %{{y:.1%}} of %{{customdata[1]:,}} reviews"
                                  "<extra></extra>")
    fig.update_layout(barmode="group", yaxis={"tickformat": ".0%", "title": "Share of reviews"})
    fig.update_xaxes(tickangle=0)
    adj = view_k.startswith("Bias")
    e = pg["experience_failure"]
    ui.style(fig, "After correcting for angry reviewers, Play complaints shrink a lot" if adj else
             "Reviews mostly describe something going wrong with the service",
             ui.subtitle(f"Share of {ui.num(len(items))} reviews the AI read; a review can mention several kinds",
                         adj, not adj) + ("; only Google Play can be corrected" if adj else ""), size="L")
    fig.update_layout(legend={"y": -0.2}, margin={"b": 150})
    ev = ui.chart(fig, key="why_groups", select=True)
    ui.explain(f"On Google Play, {ui.pct(e['raw'])} of detailed reviews describe something going wrong with the "
               f"service. Re-weighted to the real star mix, that is {ui.pct(e['reweighted'])}: most customers are "
               "happy and don't write long reviews.")
    g = ui.clicked(ev)
    if g:
        ui.show_quotes(items[items["non_repeat_drivers"].map(lambda v: bool(set(v) & groups[g]))], ui.group_name(g),
                       key=f"gq_{g}")
    with st.expander("Good to know"):
        st.markdown("- A review can mention more than one kind of reason, so bars don't add up to 100%.\n"
                    "- The bias-corrected Play bars use stored, unfiltered numbers.")

# ============================================================================= Come back vs don't
with tab_c:
    n_all = len(items)

    def top_codes(col: str, k: int = 8) -> list[tuple[str, int]]:
        ex = items.explode(col)[col].dropna()
        ex = ex[ex != "other_emergent"]
        return [(c, int(v)) for c, v in ex.value_counts().head(k).items()]

    rp, nr = top_codes("repeat_drivers"), top_codes("non_repeat_drivers")
    rem_n = int(items["repeat_drivers"].map(lambda v: "reminder_or_habit" in v).sum())
    if "reminder_or_habit" not in [c for c, _ in rp]:
        rp.append(("reminder_or_habit", rem_n))
    xmax = max([v for _, v in rp + nr] + [1]) / max(n_all, 1) * 1.3
    st.markdown(f"Both charts show the **share of all {ui.num(n_all)} reviews the AI read, as written** (not "
                "bias-adjusted), on the same scale. The Themes tab uses a different base (bias-adjusted share of "
                "reviews that give a reason), which is why “the professional was late, rude or didn't show” is "
                "higher here than its theme there.")
    c1, c2 = st.columns(2)
    for col, data, box, colr, title, grp in (
            ("repeat_drivers", rp, c1, ui.OKABE["green"], "Reliable quality brings people back", "repeat_drivers"),
            ("non_repeat_drivers", nr, c2, ui.OKABE["vermillion"], "Late, rude or no-show professionals push them away",
             "non_repeat_drivers")):
        data = sorted(data, key=lambda t: t[1])
        hl = [c == "reminder_or_habit" for c, _ in data]
        f2 = go.Figure(go.Bar(
            y=[ui.wrap_label(ui.code_name(c, grp), 28) for c, _ in data], x=[v / max(n_all, 1) for _, v in data],
            orientation="h",
            marker={"color": [ui.OKABE["orange"] if h else colr for h in hl],
                    "pattern": {"shape": ["x" if h else ("" if col == "repeat_drivers" else "/") for h in hl]}},
            text=[f"{ui.pct(v / max(n_all, 1))} ({ui.num(v)})" + ("  ← gap reviews can't measure" if h else "")
                  for (c, v), h in zip(data, hl)], textposition="outside",
            customdata=[[c, ui.code_desc(c, grp)] for c, _ in data],
            hovertemplate="<b>%{y}</b><br>%{customdata[1]}<br>%{x:.1%} of reviews<extra></extra>"))
        f2.update_layout(xaxis={"tickformat": ".0%", "range": [0, xmax], "title": "Share of all reviews read"})
        ui.style(f2, title, ui.subtitle(f"{ui.num(n_all)} reviews", False, True))
        with box:
            ev2 = ui.chart(f2, key=f"top_{col}", select=True)
            code = ui.clicked(ev2)
            if code:
                ui.show_quotes(items[items[col].map(lambda v, c=code: c in v)], ui.code_name(code, grp),
                               key=f"cq_{code}")
    ui.explain(f"Only {rem_n} reviews say a reminder or a routine brought them back. Public reviews can't show "
               "whether forgetting is a big reason people don't return: they can't measure it.")

# ============================================================================= Over time
with tab_o:
    ranked = opp.sort_values("reach_balanced", ascending=False)
    pick = st.multiselect("Themes", ranked["theme_id"].tolist(), default=ranked["theme_id"].head(3).tolist(),
                          format_func=ui.theme_name, max_selections=5, key="trend_themes")
    if pick:
        ts = query_df("SELECT theme_id, dim, dim_value, n, k, rate_weighted, rate_raw, ci_lo, ci_hi, suppressed "
                      "FROM theme_stats WHERE theme_id IN (SELECT UNNEST(?)) "
                      "AND dim IN ('play_month', 'age_band_youtube_reddit')", [pick])
        pal = [ui.OKABE[c] for c in ("vermillion", "blue", "orange", "green", "purple")]
        rgba = ["rgba(213,94,0,0.15)", "rgba(0,114,178,0.15)", "rgba(230,159,0,0.15)", "rgba(0,158,115,0.15)",
                "rgba(204,121,167,0.15)"]
        dashes = ["solid", "dash", "dot", "dashdot", "longdash"]
        m = ts[ts["dim"] == "play_month"].sort_values("dim_value")
        fig = go.Figure()
        moved = []
        for i, t in enumerate(pick):
            x = m[(m["theme_id"] == t) & ~m["suppressed"] & (m["n"] >= ui.MIN_N)].set_index("dim_value")
            roll = x[["rate_weighted", "ci_lo", "ci_hi"]].rolling(3, min_periods=3).mean().dropna()
            if roll.empty:
                continue
            a0, a1 = roll.iloc[0], roll.iloc[-1]
            if a1["ci_lo"] > a0["ci_hi"] or a1["ci_hi"] < a0["ci_lo"]:
                moved.append((ui.theme_name(t), "rose" if a1["rate_weighted"] > a0["rate_weighted"] else "fell"))
            fig.add_scatter(x=list(roll.index) + list(roll.index[::-1]),
                            y=list(roll["ci_hi"]) + list(roll["ci_lo"][::-1]), fill="toself", fillcolor=rgba[i],
                            line={"width": 0}, hoverinfo="skip", showlegend=False)
            fig.add_scatter(x=roll.index, y=roll["rate_weighted"], mode="lines+markers", name=ui.theme_name(t),
                            line={"color": pal[i], "dash": dashes[i], "width": 3},
                            hovertemplate=f"<b>{ui.theme_name(t)}</b><br>3 months to %{{x}}: %{{y:.1%}}<extra></extra>")
        fig.update_layout(yaxis={"tickformat": ".0%", "title": "Share of Play reviews giving a reason"})
        n_month = int(m.groupby("dim_value")["n"].max().median()) if len(m) else 0
        title = ("No top theme clearly rose or fell over the year" if not moved else
                 "; ".join(f"“{n}” clearly {d_}" for n, d_ in moved) + " over the year")
        ui.style(fig, title,
                 ui.subtitle(f"Google Play, about {n_month} reviews giving a reason per month; 3-month rolling "
                             "average, shaded band = uncertainty", True, False))
        ui.chart(fig, key="trend_lines")
        ui.explain("Single months jump around because each has only about this many reviews; the 3-month average "
                   "and the shaded band show how much of the movement could be noise.")

        a = ts[ts["dim"] == "age_band_youtube_reddit"]
        bands = {"0-12m": "Last 12 months", "12-24m": "1–2 years ago", "24-36m": "2–3 years ago"}
        nb = a.groupby("dim_value")["n"].max().to_dict()
        fig2 = go.Figure()
        for b, pat, colr in zip(bands, ["", "/", "."], [ui.OKABE["blue"], ui.OKABE["sky"], ui.OKABE["orange"]]):
            x = a[a["dim_value"] == b].set_index("theme_id").reindex(pick)
            small = x["suppressed"].fillna(True) | (x["n"].fillna(0) < ui.MIN_N)
            vals = x["rate_raw"].fillna(0)
            fig2.add_bar(y=[ui.wrap_label(ui.theme_name(t), 32) for t in pick],
                         x=[0 if s else v for v, s in zip(vals, small)], orientation="h",
                         name=f"{bands[b]} (n={int(nb.get(b, 0))})",
                         marker={"color": ui.OKABE["grey"] if small.all() else colr, "pattern": {"shape": pat}},
                         text=["too few" if s else ("" if v == 0 else ui.pct(v)) for v, s in zip(vals, small)],
                         textposition="outside", customdata=x[["k", "n"]].fillna(0).values,
                         hovertemplate="%{y}<br>%{x:.1%} (%{customdata[0]:.0f} of %{customdata[1]:.0f})<extra></extra>")
        fig2.update_layout(barmode="group", xaxis={"tickformat": ".0%", "title": "Share of comments giving a reason"},
                           yaxis={"autorange": "reversed"})
        ui.style(fig2, "Older videos and posts have far fewer comments, so their bars are less certain",
                 ui.subtitle("YouTube and Reddit comments giving a reason, by age of the video or post", False, False))
        ui.chart(fig2, key="trend_bands")
        ui.explain("Compare age groups only where each has at least 10 comments; empty bars mean no comment in that "
                   "group mentioned the theme.")
