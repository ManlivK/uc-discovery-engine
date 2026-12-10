"""Shared UI layer: plain-English names, colours, filters, quotes, glossary and chart helpers.

Every visitor-facing name comes from the `display` blocks and per-code `display_name` / `plain_description` fields in
engine/codebook.yaml and engine/metric_tree.yaml (one source of truth). Charts read stored tables only; the helpers here
never recompute scores. Customer text shown anywhere is `items.text_clean` (PII-redacted) or a verified label quote.
"""

from __future__ import annotations

import html
import json
import re
import textwrap
from functools import lru_cache

import pandas as pd
import plotly.graph_objects as go
import yaml
from common import ROOT, query_df, st

# ----------------------------------------------------------------------------- names (one source of truth)


@lru_cache(maxsize=1)
def _yaml() -> tuple[dict, dict]:
    cb = yaml.safe_load((ROOT / "engine" / "codebook.yaml").read_text(encoding="utf-8"))
    mt = yaml.safe_load((ROOT / "engine" / "metric_tree.yaml").read_text(encoding="utf-8"))
    return cb, mt


def _codes() -> dict[str, dict]:
    cb, _ = _yaml()
    out = {}
    for g in ("context_codes", "repeat_drivers", "non_repeat_drivers"):   # non-repeat last: wins for other_emergent
        out.update(cb[g])
    return out


def code_name(code: str, group: str | None = None) -> str:
    cb, _ = _yaml()
    info = cb.get(group, {}).get(code) if group else _codes().get(code)
    return (info or {}).get("display_name") or humanise(code)


def code_desc(code: str, group: str | None = None) -> str:
    cb, _ = _yaml()
    info = cb.get(group, {}).get(code) if group else _codes().get(code)
    return (info or {}).get("plain_description", "")


def field_name(field: str) -> str:
    return _yaml()[0]["display"]["fields"].get(field, {}).get("display_name") or humanise(field)


def field_desc(field: str) -> str:
    return _yaml()[0]["display"]["fields"].get(field, {}).get("plain_description", "")


def value_name(field: str, value) -> str:
    """Plain name of a stored field value; lists are joined; booleans become Yes/No."""
    vals = _yaml()[0]["display"]["values"]
    if value is None or (isinstance(value, float) and value != value):
        return "Not stated"
    if isinstance(value, (list, tuple)):
        if not value:
            return "None"
        code_fields = ("non_repeat_drivers", "repeat_drivers", "context_codes")
        return ", ".join(code_name(v, field if field in code_fields else None) if field in code_fields
                         else value_name(field, v) for v in value)
    if isinstance(value, bool):
        return vals["bool"]["true" if value else "false"]
    if field in ("non_repeat_drivers", "repeat_drivers", "context_codes"):
        return code_name(str(value), field)
    return vals.get(field, {}).get(str(value)) or humanise(str(value))


def group_name(g: str) -> str:
    return _yaml()[0]["display"]["driver_groups"].get(g, {}).get("display_name") or humanise(g)


def group_desc(g: str) -> str:
    return _yaml()[0]["display"]["driver_groups"].get(g, {}).get("plain_description", "")


def source_name(s: str) -> str:
    return _yaml()[0]["display"]["sources"].get(s, {}).get("display_name") or humanise(s)


def theme_name(tid: str, fallback: str | None = None) -> str:
    t = _yaml()[0]["display"]["themes"].get(tid)
    return t["display_name"] if t else (fallback or "Other theme")


def theme_desc(tid: str) -> str:
    return _yaml()[0]["display"]["themes"].get(tid, {}).get("plain_description", "")


def node_name(n: str) -> str:
    return _yaml()[1]["nodes"].get(n, {}).get("display_name") or n


def node_desc(n: str) -> str:
    return _yaml()[1]["nodes"].get(n, {}).get("plain_description", "")


def humanise(s: str) -> str:
    """Last-resort fallback: 'went_to_local_provider' -> 'Went to local provider'."""
    s = str(s).replace("_", " ").strip()
    return s[:1].upper() + s[1:]


_TOKEN_RX = None


def plainify(text: str | None) -> str:
    """Replace any internal code / value / theme ID that appears in model-written text with its plain name."""
    global _TOKEN_RX
    if not text:
        return text or ""
    cb, _ = _yaml()
    table: dict[str, str] = {c: code_name(c) for c in _codes()}
    for f, vals in cb["display"]["values"].items():
        if f != "bool":
            table.update({k: v for k, v in vals.items() if "_" in k})
    for f in cb["display"]["fields"]:
        table[f] = field_name(f)
    for g in cb["display"]["driver_groups"]:
        table[g] = group_name(g)
    for s in cb["display"]["sources"]:
        if "_" in s:
            table[s] = source_name(s)
    if _TOKEN_RX is None:
        _TOKEN_RX = re.compile(r"`?\b(" + "|".join(re.escape(k) for k in sorted(table, key=len, reverse=True))
                               + r")\b`?")
    text = _TOKEN_RX.sub(lambda m: table[m.group(1)].lower() if m.start() > 0 else table[m.group(1)], text)
    text = re.sub(r"\bv3:([A-C]\d{2})\b", lambda m: "“" + theme_name("v3:" + m.group(1)) + "”", text)
    for rx, rep in _PHRASES:
        text = rx.sub(rep, text)
    return text


# Internal words that model-written or computed caveats use, and what a visitor should read instead.
_PHRASES = [(re.compile(p, re.I), r) for p, r in (
    (r"\bSonnet/Haiku x", "the careful-vs-fast AI ratio is x"),
    (r"\bHaiku\b", "the fast AI model"), (r"\bSonnet\b", "the careful AI model"),
    (r"\(?reweighted effective n (\d+)\)?", r"(after re-weighting, worth about \1 reviews)"),
    (r"\beffective n\b", "effective sample size"), (r"\bquery-design bias\b", "bias from our own search terms"),
    (r"\btopic-targeted search queries\b", "searches aimed at specific topics"),
    (r"\bpublic histogram\b", "public star ratings"),
    (r"\bnon-repeat reasons\b", "reasons for not coming back"), (r"\bnon-repeat\b", "not coming back"), (r"\bn ?= ?(\d)", r"\1"),
    (r"\bitems\b", "reviews"), (r"\bitem\b", "review"),
)]


_BARE_THEME = re.compile(r"\b([A-C]\d{2})\b")
_SNAKE = re.compile(r"\b[a-z]+(?:_[a-z0-9]+)+\b")


def dejargon(text: str | None) -> str:
    """plainify, then bare theme IDs (A00) -> theme names, and any remaining internal_word -> 'internal word'."""
    t = plainify(text or "")
    t = _BARE_THEME.sub(lambda m: "“" + theme_name("v3:" + m.group(1), m.group(1)) + "”"
                        if _yaml()[0]["display"]["themes"].get("v3:" + m.group(1)) else "a theme", t)
    for rx, rep in ((r"\bLLMs?\b", "AI model"), (r"\brationales?\b", "AI explanation"), (r"\bRunLogger\b", "the run log")):
        t = re.sub(rx, rep, t)
    return _SNAKE.sub(lambda m: m.group(0).replace("_", " "), t)


def first_sentence(text: str, limit: int = 220) -> str:
    t = re.split(r"(?<=\.)\s", text.strip(), maxsplit=1)[0].rstrip(";, ")
    return t if len(t) <= limit else t[:limit].rsplit(" ", 1)[0] + "…"


def number_citations(text: str) -> tuple[str, list[str]]:
    """Turn [id8] / [id8, id8] citations into numbered superscripts; returns (html, ids in first-seen order)."""
    order: list[str] = []

    def rep(m: re.Match) -> str:
        nums = []
        for x in (s.strip() for s in m.group(1).split(",")):
            if x not in order:
                order.append(x)
            nums.append(str(order.index(x) + 1))
        return "<sup>[" + ", ".join(nums) + "]</sup>"

    return re.sub(r"\[([0-9a-f]{8}(?:\s*,\s*[0-9a-f]{8})*)\]", rep, text), order


# ----------------------------------------------------------------------------- colours (Okabe-Ito)

OKABE = {"orange": "#E69F00", "sky": "#56B4E9", "green": "#009E73", "yellow": "#F0E442", "blue": "#0072B2",
         "vermillion": "#D55E00", "purple": "#CC79A7", "black": "#000000", "grey": "#9E9E9E"}
GROUP_ORDER = ["experience_failure", "fulfilment_failure", "nothing_went_wrong", "price"]
GROUP_COLOR = {"experience_failure": OKABE["vermillion"], "fulfilment_failure": OKABE["orange"],
               "nothing_went_wrong": OKABE["blue"], "price": OKABE["purple"], "out_of_scope": OKABE["grey"],
               "other": OKABE["grey"]}
GROUP_PATTERN = {"experience_failure": "", "fulfilment_failure": "/", "nothing_went_wrong": ".", "price": "x",
                 "out_of_scope": "-", "other": "-"}
GROUP_SYMBOL = {"experience_failure": "circle", "fulfilment_failure": "diamond", "nothing_went_wrong": "square",
                "price": "triangle-up", "out_of_scope": "x", "other": "x"}
SOURCE_ORDER = ["play", "appstore", "youtube_brand", "youtube_non_brand", "reddit", "trustpilot"]
SOURCE_COLOR = {"play": OKABE["green"], "appstore": OKABE["sky"], "youtube_brand": OKABE["vermillion"],
                "youtube_non_brand": OKABE["orange"], "reddit": OKABE["purple"], "trustpilot": OKABE["blue"]}
SOURCE_PATTERN = {"play": "", "appstore": "/", "youtube_brand": ".", "youtube_non_brand": "x", "reddit": "-",
                  "trustpilot": "+"}
MIN_N = 10


HEIGHTS = {"S": 420, "M": 520, "L": 760, "XL": 900}


def style(fig: go.Figure, title: str, subtitle: str = "", height: int | None = None, size: str = "M") -> go.Figure:
    """Key-message title, one-line subtitle (base, adjusted or as written, filters), 13px+ text, same margins."""
    t = f"<b>{html.escape(title)}</b>"
    if subtitle:
        t += f"<br><span style='font-size:13px;color:#555'>{html.escape(subtitle)}</span>"
    h = height or HEIGHTS[size]
    fig.update_layout(title={"text": t, "x": 0, "xanchor": "left", "font": {"size": 18}},
                      height=h,
                      font={"size": 14, "family": "Source Sans Pro, Arial, sans-serif"},
                      margin={"l": 10, "r": 30, "t": 84, "b": 130}, plot_bgcolor="white",
                      hoverlabel={"bgcolor": "white", "font_size": 13, "align": "left"},
                      legend={"orientation": "h", "yanchor": "top", "y": -min(0.26, 110 / max(h - 214, 1)), "xanchor": "left", "x": 0,
                              "title": None, "font": {"size": 13}})
    fig.update_xaxes(showgrid=True, gridcolor="#eee", zeroline=False, tickfont={"size": 13},
                     title_font={"size": 13}, automargin=True)
    fig.update_yaxes(showgrid=False, zeroline=False, tickfont={"size": 13}, title_font={"size": 13}, automargin=True)
    fig.update_traces(cliponaxis=False, textfont={"size": 13}, selector={"type": "bar"})
    return fig


def chart(fig: go.Figure, key: str | None = None, select: bool = False):
    """Plotly chart with the toolbar hidden; select=True makes points clickable (returns the selection event)."""
    kw = {"on_select": "rerun", "selection_mode": "points"} if select else {}
    return st.plotly_chart(fig, width="stretch", key=key, config={"displayModeBar": False}, **kw)


def subtitle(base: str, adjusted: bool | None, filters: bool) -> str:
    """'Base: …  ·  bias-adjusted / as written  ·  sidebar filters apply / don't apply'."""
    parts = [base]
    if adjusted is not None:
        parts.append("bias-adjusted" if adjusted else "as written (not bias-adjusted)")
    parts.append("sidebar filters apply" if filters else "sidebar filters don't apply")
    return " · ".join(parts)


def wrap_label(text: str, width: int = 34) -> str:
    """Wrap long axis labels onto several lines (never cut off)."""
    return "<br>".join(textwrap.wrap(str(text), width)) or str(text)


SMALL_SOURCES = {"reddit", "trustpilot"}


def source_label(s: str, n: int | None = None, wrap: bool = False) -> str:
    """Source name with its n and a 'small sample' tag for Reddit and Trustpilot."""
    lab = source_name(s)
    if n is not None:
        lab += f" (n={int(n):,})"
    if s in SMALL_SOURCES or (n is not None and n < 50):
        lab += " · small sample"
    return wrap_label(lab, 22) if wrap else lab


def top_key(d: dict):
    """Key with the largest value, ignoring None/NaN values (None if nothing is left)."""
    clean = {k: v for k, v in d.items() if v is not None and v == v}
    return max(clean, key=clean.get) if clean else None


_SMALL_RX = re.compile(r"\b(\d[\d,]*) (of|out of) (\d[\d,]*)\b")


def small_tag(text: str) -> str:
    """Tag any 'k of n' with n < 10 as a small sample (findings on n < 10 are never stated without the tag)."""
    def tag(m: re.Match) -> str:
        n = int(m.group(3).replace(",", ""))
        return m.group(0) + (" (small sample, not a finding)" if n < MIN_N else "")
    return _SMALL_RX.sub(tag, text or "")


def pct(x: float | None, digits: int | None = None) -> str:
    """One number format everywhere: 1 decimal below 10%, whole numbers from 10% up (digits is ignored)."""
    if x is None or x != x:
        return "–"
    if 0 < x < 0.0005:
        return "under 0.1%"
    return f"{100 * x:.1f}%" if x < 0.1 else f"{100 * x:.0f}%"


def num(n) -> str:
    return f"{int(n):,}"


def wrap_quote(q: str, width: int = 60, max_chars: int = 160) -> str:
    q = q.strip()
    if len(q) > max_chars:
        q = q[:max_chars].rsplit(" ", 1)[0] + "…"
    return "<br>".join(textwrap.wrap(html.escape(f"“{q}”"), width))


def page_title(headline: str, subheading: str) -> None:
    """One-line headline + smaller subheading (same sizes as the Overview), plain dark text."""
    st.title(headline)
    st.markdown(f"<p style='font-size:1.4rem;line-height:1.4;font-weight:500;margin:-0.6rem 0 0.8rem'>"
                f"{html.escape(subheading)}</p>", unsafe_allow_html=True)


def explain(sentence: str) -> None:
    """The one-sentence takeaway under a chart, in a clean callout box."""
    st.markdown(f"<div style='border-left:4px solid {ACCENT};background:#F4F7FB;padding:10px 14px;margin:-6px 0 14px;"
                f"border-radius:4px;font-size:1.02rem'><b style='color:{ACCENT}'>Takeaway</b> &nbsp;{sentence}</div>",
                unsafe_allow_html=True)


takeaway = explain
ACCENT = "#0072B2"


def good_to_know(lines: list[str]) -> None:
    with st.expander("Good to know"):
        st.markdown("\n".join(f"- {x}" for x in lines if x))


def tiles(items: list[tuple[str, str, str]]) -> None:
    """Row of KPI tiles: (value, label, hover help)."""
    cells = "".join(
        f"<div title=\"{html.escape(h)}\" style='flex:1;min-width:140px;border-left:4px solid #0072B2;padding:6px 12px'>"
        f"<div style='font-size:1.9rem;font-weight:700;line-height:1.1'>{html.escape(v)}</div>"
        f"<div style='font-size:0.95rem;color:#444'>{html.escape(lbl)}</div></div>" for v, lbl, h in items)
    st.html(f"<div style='display:flex;gap:14px;flex-wrap:wrap;margin:4px 0 10px'>{cells}</div>")


def card(number: str, headline: str, detail: str = "") -> None:
    st.markdown(
        f"""<div style="border:1px solid #ddd;border-radius:12px;padding:16px 18px;height:100%;background:#fafafa">
        <div style="font-size:2.2rem;font-weight:700;color:#0072B2;line-height:1.1">{html.escape(number)}</div>
        <div style="font-size:1.08rem;font-weight:600;margin:6px 0 4px">{html.escape(headline)}</div>
        <div style="font-size:0.95rem;color:#444">{html.escape(detail)}</div></div>""", unsafe_allow_html=True)


# ----------------------------------------------------------------------------- glossary

GLOSSARY = {
    "theme": "A group of reviews that describe the same problem or reason, found by the AI and checked by a person.",
    "reach": "The share of reviews that give a reason for not coming back and mention this theme.",
    "bias": "When the reviews we can see don't match all customers. Angry people write more reviews, for example.",
    "bias-corrected": "Numbers re-weighted so Play reviews match the real mix of star ratings and months.",
    "golden set": "20 reviews a person labelled by hand, without seeing the AI's answer, to check the AI.",
    "driver group": "One of four kinds of reason: something went wrong, the booking fell through, nothing went "
                    "wrong, or price.",
    "verified quote": "A short quote the AI picked that we checked word-for-word against the original review.",
    "label": "The AI's structured reading of a review: service, how the customer felt, will they come back, and why.",
}


def term(word: str, shown: str | None = None) -> str:
    """Inline glossary word with a hover tooltip (use in st.markdown(..., unsafe_allow_html=True))."""
    tip = GLOSSARY.get(word.lower(), "")
    return (f"<abbr title=\"{html.escape(tip)}\" style=\"text-decoration:underline dotted;cursor:help\">"
            f"{html.escape(shown or word)}</abbr>")


def glossary_sidebar() -> None:
    with st.sidebar.expander("📖 Glossary"):
        for w, d in GLOSSARY.items():
            st.markdown(f"**{w.capitalize()}**: {d}")


# ----------------------------------------------------------------------------- filters (shared across pages)

PERIODS = {"all": "All time (last 3 years)", "0-12m": "Last 12 months", "12-24m": "1–2 years ago",
           "24-36m": "2–3 years ago"}
SENTIMENTS = ["positive", "mixed", "neutral", "negative"]
FILTER_KEYS = ("f_sources", "f_categories", "f_sentiments", "f_period")


def filters_sidebar() -> None:
    """Rendered by the router on every page, so the choices carry across pages."""
    sb = st.sidebar
    sb.markdown("### Filter the reviews")
    for k, v in (("f_sources", []), ("f_categories", []), ("f_sentiments", []), ("f_period", "all")):
        st.session_state.setdefault(k, v)
    sb.pills("Where from", [s for s in SOURCE_ORDER], selection_mode="multi", key="f_sources",
             format_func=source_name, help="Leave empty for all sources.")
    cats = [c for c in _yaml()[0]["display"]["values"]["service_category"] if c not in ("unknown",)]
    sb.multiselect("Service", cats, key="f_categories", format_func=lambda c: value_name("service_category", c),
                   placeholder="All services")
    sb.pills("How they felt", SENTIMENTS, selection_mode="multi", key="f_sentiments",
             format_func=lambda v: value_name("experience_valence", v))
    sb.selectbox("When", list(PERIODS), key="f_period", format_func=PERIODS.get)
    if any(st.session_state[k] for k in FILTER_KEYS[:3]) or st.session_state["f_period"] != "all":
        sb.button("Clear filters", on_click=_clear_filters)


def _clear_filters() -> None:
    for k in FILTER_KEYS[:3]:
        st.session_state[k] = []
    st.session_state["f_period"] = "all"


def active_filters() -> dict:
    return {"sources": st.session_state.get("f_sources") or [], "categories": st.session_state.get("f_categories") or [],
            "sentiments": st.session_state.get("f_sentiments") or [], "period": st.session_state.get("f_period", "all")}


def filters_text(applies: tuple[str, ...] = ("sources", "categories", "sentiments", "period")) -> str:
    f = active_filters()
    parts, ignored = [], []
    names = {"sources": "source", "categories": "service", "sentiments": "feeling", "period": "time"}
    for k in ("sources", "categories", "sentiments", "period"):
        on = f[k] != "all" if k == "period" else bool(f[k])
        if on:
            (parts if k in applies else ignored).append(names[k])
    out = ""
    if parts:
        out += "Filtered by " + ", ".join(parts) + ". "
    if ignored:
        out += "This view can't be split by " + " or ".join(ignored) + ", so that filter is ignored here."
    return out


def filter_note(applies: tuple[str, ...] = ("sources", "categories", "sentiments", "period")) -> None:
    t = filters_text(applies)
    if t:
        st.caption("🔎 " + t)


@st.cache_data(show_spinner=False)
def item_frame() -> pd.DataFrame:
    """Labelled items (the counted label, current period) with redacted text and the fields the pages use."""
    df = query_df("""
        SELECT i.item_id, i.source, i.query_set, i.age_band, CAST(i.created_at AS DATE) AS created, i.rating,
               i.text_clean, l.service_category, l.experience_valence, l.repeat_signal, l.non_repeat_drivers,
               l.repeat_drivers, l.alternatives_mentioned, l.need_mode, l.is_uc_customer_experience,
               l.is_redo_or_warranty_or_followup, l.evidence_quote, l.quote_status, l.rationale
        FROM items i JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
        WHERE i.label_sample IS NOT NULL AND i.drop_reason IS NULL AND i.period = 'current'
          AND i.source <> 'company_report'""")
    df["row_group"] = [("youtube_non_brand" if q == "non_brand" else "youtube_brand") if s == "youtube" else s
                       for s, q in zip(df["source"], df["query_set"])]
    for c in ("non_repeat_drivers", "repeat_drivers", "alternatives_mentioned"):
        df[c] = df[c].map(lambda v: list(v) if v is not None else [])
    return df


def apply_filters(df: pd.DataFrame, applies: tuple[str, ...] = ("sources", "categories", "sentiments", "period"),
                  source_col: str = "row_group") -> pd.DataFrame:
    f = active_filters()
    if "sources" in applies and f["sources"]:
        df = df[df[source_col].isin(f["sources"])]
    if "categories" in applies and f["categories"]:
        df = df[df["service_category"].isin(f["categories"])]
    if "sentiments" in applies and f["sentiments"]:
        df = df[df["experience_valence"].isin(f["sentiments"])]
    if "period" in applies and f["period"] != "all":
        df = df[df["age_band"] == f["period"]]
    return df


# ----------------------------------------------------------------------------- quotes

@st.cache_data(show_spinner=False)
def theme_members() -> pd.DataFrame:
    """Effective theme membership, exactly as the opportunity scoring uses it (merged themes folded in)."""
    from common import with_con

    from engine.themes import THEME_VERSION, effective_item_themes

    mem = with_con(lambda con: effective_item_themes(con, THEME_VERSION))
    return mem[["item_id", "effective_theme"]].rename(columns={"effective_theme": "theme_id"}).drop_duplicates()


@st.cache_data(show_spinner=False)
def hover_quotes() -> dict[str, list[str]]:
    """theme_id -> the 2 most central verified quotes of the theme (for chart hovers)."""
    items = item_frame()[["item_id", "evidence_quote"]]
    rel = theme_relevance()
    m = rel[rel["keep"]].sort_values("rel", ascending=False).merge(items, on="item_id")
    return {t: g["evidence_quote"].head(2).tolist() for t, g in m.groupby("theme_id", sort=False)}


GENERIC_QUOTE = re.compile(r"^(?:not gonna|never|worst|bad|very bad|useless|pathetic|don'?t|do not|waste)\b.{0,45}$",
                           re.I)


@st.cache_data(show_spinner=False)
def theme_relevance() -> pd.DataFrame:
    """(item_id, theme_id, rel, keep): how central each member review's verified quote is to its theme.

    rel = 2 × the review carries the theme's scoring code + 1 × it carries one of the theme's closest codes
          + 1 × its quote contains a theme keyword (cluster keywords + words of the theme's name) + membership probability.
    keep = (theme code, or closest code + keyword, or 2+ words of the theme's name) and ≥ 4 words, and not a
           generic one-liner without a keyword."""
    from common import query_df as q

    from engine.themes import THEME_VERSION

    mem = theme_members()
    prob = q("SELECT item_id, theme_id AS orig, probability FROM item_themes WHERE theme_version = ?", [THEME_VERSION])
    eff = with_con_effective()
    mem = eff.merge(prob, on=["item_id", "orig"], how="left")
    codes = dict(q("SELECT theme_id, code FROM opportunities").itertuples(index=False))
    th = {t: (list(c) if c is not None else [], list(k) if k is not None else [], lbl)
          for t, c, k, lbl in q("SELECT theme_id, closest_codes, keywords, label FROM themes WHERE theme_version = ?",
                                [THEME_VERSION]).itertuples(index=False)}
    items = item_frame()[["item_id", "non_repeat_drivers", "evidence_quote", "quote_status"]]
    m = mem.merge(items, on="item_id")
    m = m[(m["quote_status"] == "verified") & m["evidence_quote"].notna()]
    rows = []
    for r in m.itertuples():
        tid = r.theme_id
        closest, kws, lbl = th.get(tid, ([], [], ""))
        name_words = [w[:5] for w in re.findall(r"[a-z]{5,}", f"{lbl} {theme_name(tid)}".lower())]
        words = {k.lower() for k in kws} | set(name_words)
        quote = r.evidence_quote.lower()
        nr = set(r.non_repeat_drivers)
        has_code, has_close = codes.get(tid) in nr, bool(nr & set(closest))
        kw = any(re.search(rf"\b{re.escape(w)}", quote) for w in words)
        name_hits = sum(1 for w in set(name_words) if re.search(rf"\b{re.escape(w)}", quote))
        generic = bool(GENERIC_QUOTE.match(quote.strip())) and not kw
        keep = ((has_code or (has_close and kw) or name_hits >= 2) and len(quote.split()) >= 4 and not generic)
        prob_ = r.probability if r.probability == r.probability else 0.5
        rows.append({"item_id": r.item_id, "theme_id": tid, "rel": 2 * has_code + has_close + kw + prob_, "keep": keep})
    return pd.DataFrame(rows, columns=["item_id", "theme_id", "rel", "keep"])


def with_con_effective() -> pd.DataFrame:
    from common import with_con

    from engine.themes import THEME_VERSION, effective_item_themes

    df = with_con(lambda con: effective_item_themes(con, THEME_VERSION))
    return df.rename(columns={"theme_id": "orig", "effective_theme": "theme_id"})[["item_id", "orig", "theme_id"]]


def show_theme_quotes(tid: str, items: pd.DataFrame, title: str | None = None, key: str = "tq", n: int = 6) -> None:
    """Quotes for a theme, most central first; off-topic and generic quotes are left out."""
    rel = theme_relevance()
    rel = rel[(rel["theme_id"] == tid) & rel["keep"]].sort_values("rel", ascending=False).drop_duplicates("item_id")
    picked = rel.merge(items, on="item_id")
    show_quotes(picked, title or theme_name(tid), n=n, key=key, ordered=True)


def hover_block(quotes: list[str]) -> str:
    return "<br><br>".join(wrap_quote(q) for q in quotes[:2]) if quotes else "(no verified quote)"


def show_quotes(items: pd.DataFrame, title: str, n: int = 6, key: str = "q", ordered: bool = False) -> None:
    """Verified, PII-redacted quotes for a set of labelled items (already filtered by the caller).
    ordered=True keeps the caller's order (most relevant first) and pages through it."""
    v = items[(items["quote_status"] == "verified") & items["evidence_quote"].notna()]
    st.markdown(f"#### What customers say: {title}")
    if v.empty:
        st.info("No quote is clearly about this theme under the current filters." if ordered
                else "No verified quotes match the current filters.")
        return
    note = " Most relevant first; off-topic and generic quotes are left out." if ordered else ""
    st.caption(f"{min(n, len(v))} of {num(len(v))} verified quotes.{note} Names, phone numbers and addresses are "
               "removed.")
    page = st.session_state.get(f"{key}_seed", 0)
    if ordered:
        start = (page * n) % max(len(v), 1)
        sample = pd.concat([v.iloc[start:start + n], v.iloc[:max(0, start + n - len(v))]]).head(n)
    else:
        sample = v.sample(min(n, len(v)), random_state=page)
    for r in sample.itertuples():
        st.markdown(f"> “{html.escape(r.evidence_quote)}”  \n"
                    f"<span style='color:#666;font-size:0.9rem'>{source_name(r.row_group)} · "
                    f"{value_name('service_category', r.service_category)} · "
                    f"{value_name('experience_valence', r.experience_valence)}</span>", unsafe_allow_html=True)
    if len(v) > n and st.button("Show other quotes", key=f"{key}_more"):
        st.session_state[f"{key}_seed"] = st.session_state.get(f"{key}_seed", 0) + 1
        st.rerun()


def clicked(event, field: str = "customdata", idx: int = 0):
    """First clicked point's customdata[idx] from st.plotly_chart(on_select='rerun'), or None."""
    try:
        pts = event.selection.points
    except AttributeError:
        return None
    if not pts:
        return None
    cd = pts[0].get(field)
    return cd[idx] if isinstance(cd, (list, tuple)) else cd


# ----------------------------------------------------------------------------- random review

def explain_label(r) -> list[str]:
    """A review's AI label as plain sentences."""
    out = []
    feel = {"positive": "had a good experience", "negative": "had a bad experience",
            "mixed": "had a mixed experience", "neutral": "is neutral about it",
            "not_applicable": "isn't describing a service they used"}.get(r["experience_valence"], "doesn't say how it went")
    svc = value_name("service_category", r["service_category"])
    out.append(f"**Service:** {svc}. **Feeling:** the writer {feel}.")
    out.append(f"**Will they come back?** {value_name('repeat_signal', r['repeat_signal'])}.")
    nr = [code_name(c, "non_repeat_drivers") for c in r["non_repeat_drivers"]]
    rp = [code_name(c, "repeat_drivers") for c in r["repeat_drivers"]]
    if nr:
        out.append("**Why they might not come back:** " + "; ".join(x.lower() for x in nr) + ".")
    if rp:
        out.append("**What brings them back:** " + "; ".join(x.lower() for x in rp) + ".")
    alts = [a for a in r["alternatives_mentioned"] if a != "none"]
    if alts:
        out.append("**Other options they mention:** " + value_name("alternatives_mentioned", alts).lower() + ".")
    if r["is_redo_or_warranty_or_followup"]:
        out.append("This was a redo or warranty visit, so it would **not** count as coming back.")
    return out


def random_review(key: str = "rr") -> None:
    df = apply_filters(item_frame())
    if st.button("🎲 Show me a random review", key=key):
        st.session_state[key + "_id"] = df.sample(1)["item_id"].iloc[0] if len(df) else None
    iid = st.session_state.get(key + "_id")
    if not iid:
        return
    row = item_frame().set_index("item_id").loc[iid]
    stars = f" · {'★' * int(row['rating'])}" if row["rating"] == row["rating"] and row["rating"] else ""
    with st.container(border=True):
        st.caption(f"{source_name(row['row_group'])}{stars} · {str(row['created'])[:10]}")
        st.markdown(f"> {html.escape(row['text_clean'][:900])}{'…' if len(row['text_clean']) > 900 else ''}")
        st.markdown("**What the AI read in it:**")
        for s in explain_label(row):
            st.markdown("- " + s)
        if row["quote_status"] == "verified" and row["evidence_quote"]:
            st.markdown(f"**Key quote (checked word-for-word):** “{html.escape(row['evidence_quote'])}”")


# ----------------------------------------------------------------------------- stored metadata

@st.cache_data(show_spinner=False)
def meta(source: str) -> dict:
    return {k: json.loads(v) for k, v in
            query_df("SELECT key, value_json FROM source_meta WHERE source = ?", [source]).itertuples(index=False)}


@st.cache_data(show_spinner=False)
def opportunities() -> pd.DataFrame:
    o = query_df("SELECT * FROM opportunities")
    o["name"] = [theme_name(t, lbl) for t, lbl in zip(o["theme_id"], o["label"])]
    return o


def lever_plain(lever: str | None) -> str:
    if not lever:
        return "No customer-side action found"
    s = str(lever).strip()
    for pre, rep in (("partial only:", "Partly: "), ("none:", "Not from the customer side: "),
                     ("none", "Not from the customer side")):
        if s.lower().startswith(pre):
            s = rep + s[len(pre):].strip()
            break
    return plainify(s[:1].upper() + s[1:])


# ----------------------------------------------------------------------------- shared caveats, filter bar, footer

THEME_LINE = "26 themes found; 25 shown (one is about first bookings, not coming back)"
TRUST_PAGE = "views/trust.py"


def caveats_list() -> list[str]:
    """The shared caveats, computed from stored metadata (shown once, in 'Read this first')."""
    bias = meta("evidence_log").get("play_negativity_bias", {})
    dg = meta("evidence_log").get("driver_groups", {}) or {}
    fac = {(r["source"], r["group"]): r.get("factor") for r in dg.get("rows", [])}
    audit = meta("audit").get("creator_and_promo", {})
    items = item_frame()
    n_reddit = int((items["row_group"] == "reddit").sum())
    n_tp = int((items["row_group"] == "trustpilot").sum())
    out = []
    if bias:
        out.append(f"**Google Play reviews are complaint-heavy.** {bias['substantive_sample_pct']['1']:.0f}% of detailed "
                   f"Play reviews are 1★, against {bias['public_histogram_pct']['1']:.0f}% of all "
                   f"{bias['public_ratings_total'] / 1e6:.1f} million public ratings. Play numbers marked "
                   "‘bias-adjusted’ are re-weighted to the real star mix; ‘as written’ numbers are not.")
    fp, fy = fac.get(("play", "nothing_went_wrong")), fac.get(("youtube_non_brand", "nothing_went_wrong"))
    if fp and fy:
        out.append(f"**The fast AI model under-counts quiet reasons.** On the same reviews, the careful model found "
                   f"‘nothing went wrong’ reasons {fp:.2f}× as often on Play and {fy:.2f}× on home-service YouTube "
                   "videos, so those reasons are probably under-stated.")
    out.append(f"**Reddit ({n_reddit} reviews) was collected by hand** and leans towards posts that name the brand; "
               f"**Trustpilot has only {n_tp}.** Both are marked ‘small sample’ wherever they appear.")
    out.append("**Our YouTube searches add bias.** Some searches targeted topics (such as AC cleaning at home), so the "
               "comments they found talk about those topics more. Those comments are left out of that topic's numbers.")
    if audit:
        out.append(f"**Video creators' own replies are excluded** ({audit.get('creator_in_analysis', 0)} had been "
                   "counted as customers). Promotional comments were counted but kept "
                   f"({sum(v['in_analysis'] for v in audit.get('promotional', {}).values())} in the analysis).")
    out.append("**Findings on fewer than 10 reviews are never stated**; such numbers carry a ‘small sample’ tag.")
    return out


def read_this_first(expanded: bool = True) -> None:
    with st.expander("⚠ Read this first: what these reviews can and can't tell us", expanded=expanded):
        st.markdown("\n".join(f"- {c}" for c in caveats_list()))


def caveat_link() -> None:
    label = "These numbers come with shared caveats: read them in ‘How we know it's right’ →"
    try:
        st.page_link(TRUST_PAGE, label=label)
    except Exception:  # noqa: BLE001  (page run on its own, outside the router: tests)
        st.caption(label)


def filter_bar() -> None:
    f = active_filters()
    parts = []
    if f["sources"]:
        parts.append("Source: " + ", ".join(source_name(s) for s in f["sources"]))
    if f["categories"]:
        parts.append("Service: " + ", ".join(value_name("service_category", c) for c in f["categories"]))
    if f["sentiments"]:
        parts.append("Feeling: " + ", ".join(value_name("experience_valence", v) for v in f["sentiments"]))
    if f["period"] != "all":
        parts.append("When: " + PERIODS[f["period"]])
    if parts:
        c1, c2 = st.columns([6, 1])
        c1.markdown(f"<div style='background:#FFF6E0;border:1px solid #E69F00;border-radius:6px;padding:8px 12px'>"
                    f"<b>Filters on:</b> {html.escape(' · '.join(parts))}</div>", unsafe_allow_html=True)
        c2.button("Reset", on_click=_clear_filters, key="filterbar_reset", width="stretch")


def footer() -> None:
    from common import query_df

    span = query_df("""SELECT MIN(CAST(created_at AS DATE)) AS lo, MAX(CAST(created_at AS DATE)) AS hi FROM items
                       WHERE label_sample IS NOT NULL AND drop_reason IS NULL AND period = 'current'""").iloc[0]
    last = query_df("SELECT MAX(finished_at) FROM runs").iloc[0, 0]
    st.divider()
    st.markdown(
        f"<div style='font-size:0.85rem;color:#555;line-height:1.6'>Data window: {span['lo']:%b %Y} – {span['hi']:%b %Y}"
        f" (app reviews 12 months; YouTube, Reddit and Trustpilot 36 months) · Last updated: "
        f"{str(last)[:10]} · Versions: label-v1, themes-v3 · Full method: the AI Evidence Log under "
        "‘How we know it's right’ → Downloads.<br><b>Independent analysis of public reviews. Not affiliated with "
        "Urban Company.</b></div>", unsafe_allow_html=True)
