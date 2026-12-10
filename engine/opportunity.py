"""Milestone 6: bias handling, metric-tree evidence and opportunity scoring (spec Sections 8-10). Code only.

Unit of analysis: the owner-reviewed effective themes of themes-v3 (merges applied, rejected dropped). Each theme maps
to one codebook code (owner-assigned code, else its closest code in the theme's driver group), which supplies the
customer_side_lever, controllability, constraint_flag, metric nodes and rank_as_opportunity.

Bias handling
  * Play (Haiku, 2,500 sample) is raked to two margins: the public 1-5 star histogram AND the real monthly volume of
    the Play labelling pool (the sample was taken evenly by month). Raw and reweighted rates are both kept.
  * App Store has no public histogram: raw only, flagged (owner decision 2026-12-04).
  * Haiku under-count: calibration factors (Sonnet/Haiku, Milestone 4) are shown beside raw rates, never applied to
    the score.
  * Stance: neutral sources (non-brand YouTube, Reddit, 4-5 star reviews) vs complaint-driven (Trustpilot, 1-2 star).
  * 95% Wilson intervals (weighted rates use Kish effective n); cells with n < min_n are suppressed.

Reach = share of a source's items WITH a non-repeat signal (any non-repeat code) that belong to the theme.
  reach_balanced = mean of per-source reach over sources with >= balanced_min_n non-repeat items (ranking basis)
  reach_pooled   = all non-repeat items pooled, unweighted (shown beside; ~2/3 Play)

Score = reach^a x leverage^b x controllability^c x evidence_confidence^d x (0 if constraint_flag else 1); weights in
engine/metric_tree.yaml (editable assumptions). Rankings are computed separately for nothing_went_wrong,
fulfilment_failure and experience_failure; price and constraint-flagged themes are listed separately (score 0);
out_of_scope / context themes are counted but never ranked.

Outputs: tables theme_stats, opportunities (read by the app); source_meta(source='m6', ...) for the rest;
exports/opportunities_m6.md.

CLI:  python -m engine.opportunity            (compute + report)
      python -m engine.opportunity --questions (also generate evidence-gap interview questions: one Sonnet call)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import median

import duckdb
import numpy as np
import pandas as pd
import yaml

from engine.calibration import wilson
from engine.collectors.base import set_source_meta
from engine.label import load_codebook

TREE_PATH = Path(__file__).with_name("metric_tree.yaml")
ROW_GROUPS = ["play", "appstore", "youtube_brand", "youtube_non_brand", "reddit", "trustpilot"]
RANKINGS = ["nothing_went_wrong", "fulfilment_failure", "experience_failure"]
OPEN_VALENCE = ("positive", "neutral", "mixed")
HAIKU_GROUPS = ("play", "appstore", "youtube_brand", "youtube_non_brand")
META = "m6"
TOP = 5


# ----------------------------------------------------------------------------- inputs


def load_tree(path: Path = TREE_PATH) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def ctrl_str(v) -> str:
    """YAML 1.1 reads bare yes/no as booleans."""
    if v is True:
        return "yes"
    if v is False:
        return "no"
    return str(v)


def _lst(v) -> list:
    if v is None:
        return []
    if isinstance(v, float) and np.isnan(v):
        return []
    return list(v)


def row_group(source: str, query_set: str | None) -> str:
    if source == "youtube":
        return "youtube_non_brand" if query_set == "non_brand" else "youtube_brand"
    return source


def stance(rg: str, rating) -> str:
    if rg in ("youtube_non_brand", "reddit"):
        return "neutral"
    if rg == "trustpilot":
        return "complaint"
    if rg in ("play", "appstore") and rating is not None and not pd.isna(rating):
        return "neutral" if rating >= 4 else "complaint" if rating <= 2 else "other"
    return "other"


def item_frame(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Counted labels for current-period labelled items, one row per item."""
    df = con.execute(
        """SELECT i.item_id, i.source, i.query_set, i.rating, i.created_at, i.age_band, l.model,
                  l.experience_valence AS valence, l.non_repeat_drivers AS nr, l.repeat_drivers AS rp,
                  l.repeat_signal, l.service_category, l.categories_mentioned, l.city_tier, l.household_type,
                  l.acquisition_channel, l.quote_status, l.metric_node, l.need_recurrence, l.need_mode, l.need_cadence,
                  l.context_codes, i.query_used
           FROM items i JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
           WHERE i.label_sample IS NOT NULL AND i.drop_reason IS NULL AND i.period = 'current'""").df()
    for c in ("nr", "rp", "categories_mentioned", "household_type", "metric_node", "context_codes"):
        df[c] = df[c].map(_lst)
    df["row_group"] = [row_group(s, q) for s, q in zip(df["source"], df["query_set"])]
    df["stance"] = [stance(g, r) for g, r in zip(df["row_group"], df["rating"])]
    df["nr_signal"] = df["nr"].map(bool)
    df["month"] = pd.to_datetime(df["created_at"]).dt.strftime("%Y-%m")
    df["w"] = 1.0
    df["query_topics"] = df["query_used"].map(text_topics)
    return df


# ----------------------------------------------------------------------------- Play reweighting


def rake(df: pd.DataFrame, margins: dict[str, dict], iters: int = 100) -> np.ndarray:
    """Iterative proportional fitting: weights (mean 1) whose weighted shares match every target margin."""
    w = np.ones(len(df))
    for _ in range(iters):
        for col, target in margins.items():
            vals = df[col].to_numpy()
            tot = w.sum()
            for v, share in target.items():
                m = vals == v
                cur = w[m].sum() / tot
                if cur > 0:
                    w[m] *= share / cur
    return w * len(w) / w.sum()


def play_targets(con: duckdb.DuckDBPyConnection, df: pd.DataFrame) -> tuple[dict, dict, dict]:
    hist = json.loads(con.execute("SELECT value_json FROM source_meta WHERE source='play' AND key='star_histogram'")
                      .fetchone()[0])["histogram_1_to_5"]
    star = {float(i + 1): h / sum(hist) for i, h in enumerate(hist)}
    pool = con.execute(
        """SELECT strftime(created_at, '%Y-%m') AS month, COUNT(*) AS n FROM items
           WHERE source = 'play' AND drop_reason IS NULL AND relevance_version IS NOT NULL AND speaker = 'customer'
             AND period = 'current' AND label_eligible GROUP BY 1""").df()
    play = df[df["row_group"] == "play"]
    pool = pool[pool["month"].isin(set(play["month"]))]
    month = {m: n / pool["n"].sum() for m, n in zip(pool["month"], pool["n"])}
    info = {"public_ratings_total": int(sum(hist)), "pool_by_month": dict(zip(pool["month"], pool["n"].astype(int)))}
    return star, month, info


def apply_play_weights(con: duckdb.DuckDBPyConnection, df: pd.DataFrame) -> dict:
    """Sets df.w for Play rows (raking to stars x month). Returns the weights summary for the bias report."""
    star, month, info = play_targets(con, df)
    m = (df["row_group"] == "play").to_numpy()
    play = df[m].copy()
    play = play[play["rating"].isin(list(star))]
    w = rake(play, {"rating": star, "month": month})
    df.loc[play.index, "w"] = w
    play["w"] = w
    by_star = []
    for s in sorted(star):
        g = play[play["rating"] == s]
        by_star.append({"stars": int(s), "sample_n": len(g), "sample_share": len(g) / len(play),
                        "target_share": star[s], "weighted_share": g["w"].sum() / play["w"].sum(),
                        "mean_weight": float(g["w"].mean()) if len(g) else None})
    by_month = []
    for mo in sorted(month):
        g = play[play["month"] == mo]
        by_month.append({"month": mo, "sample_n": len(g), "pool_n": info["pool_by_month"].get(mo, 0),
                         "target_share": month[mo], "weighted_share": g["w"].sum() / play["w"].sum()})
    n_eff = play["w"].sum() ** 2 / (play["w"] ** 2).sum()
    return {"n": len(play), "n_eff": float(n_eff), "w_min": float(w.min()), "w_max": float(w.max()),
            "by_star": by_star, "by_month": by_month, "public_ratings_total": info["public_ratings_total"]}


# ----------------------------------------------------------------------------- themes


def theme_frame(con: duckdb.DuckDBPyConnection, cb, version: str | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(themes, membership) for effective (accepted) themes, with the code-derived fields."""
    from engine.themes import THEME_VERSION, effective_item_themes

    version = version or THEME_VERSION
    th = con.execute("""SELECT theme_id, label, pass AS pass_id, driver_group, assigned_code, closest_codes, single_source_flag,
                               dominant_source, dominant_share, lever_override
                        FROM themes WHERE theme_version = ? AND status = 'accepted'""", [version]).df()
    mem = effective_item_themes(con, version)[["item_id", "effective_theme"]].rename(columns={"effective_theme": "theme_id"})
    mem = mem[mem["theme_id"].isin(set(th["theme_id"]))].drop_duplicates()
    rows = []
    for r in th.itertuples():
        closest = _lst(r.closest_codes)
        code = r.assigned_code if isinstance(r.assigned_code, str) else None
        code_source = "owner-assigned" if code else None
        if not code:
            code = next((c for c in closest if cb.non_repeat.get(c, {}).get("driver_group") == r.driver_group), None)
            code_source = "closest code in theme's driver group" if code else None
        if not code and closest:
            code, code_source = closest[0], "closest code"
        info = cb.code_info(code) if code else {}
        is_context = code in cb.context
        rank_ok = bool(info.get("rank_as_opportunity", True)) and r.driver_group != "out_of_scope" and not is_context
        rows.append({"theme_id": r.theme_id, "label": r.label, "pass": r.pass_id,
                     "driver_group": r.driver_group, "code": code, "code_source": code_source,
                     "lever": r.lever_override if isinstance(r.lever_override, str) and r.lever_override else
                     info.get("customer_side_lever", ""), "lever_source": "theme override" if
                     isinstance(r.lever_override, str) and r.lever_override else "codebook", "controllable": ctrl_str(info.get("customer_side_controllable", "no")),
                     "constraint_flag": bool(info.get("constraint_flag", False)), "nodes": list(info.get("nodes", [])),
                     "rank_as_opportunity": rank_ok, "single_source_flag": bool(r.single_source_flag),
                     "dominant_source": r.dominant_source, "dominant_share": r.dominant_share})
    return pd.DataFrame(rows), mem


def ranking_of(t: pd.Series) -> str:
    if not t["rank_as_opportunity"]:
        return "not_ranked"
    if t["driver_group"] == "price":
        return "price"
    return t["driver_group"] if t["driver_group"] in RANKINGS else "other"


# ----------------------------------------------------------------------------- rates


def cell(sub: pd.DataFrame, members: set[str], min_n: int) -> dict:
    """Theme share in a denominator frame: raw and weighted, Wilson CI on the weighted rate (Kish effective n)."""
    n = len(sub)
    if n == 0:
        return {"n": 0, "k": 0, "rate_raw": None, "rate_weighted": None, "ci_lo": None, "ci_hi": None,
                "n_eff": 0.0, "suppressed": True}
    inn = sub["item_id"].isin(members).to_numpy()
    w = sub["w"].to_numpy()
    k = int(inn.sum())
    rw = float(w[inn].sum() / w.sum())
    n_eff = float(w.sum() ** 2 / (w ** 2).sum())
    lo, hi = wilson(rw * n_eff, n_eff)
    return {"n": n, "k": k, "rate_raw": k / n, "rate_weighted": rw, "ci_lo": lo, "ci_hi": hi, "n_eff": n_eff,
            "suppressed": n < min_n}


def dimension_frames(df: pd.DataFrame) -> list[tuple[str, str, pd.DataFrame]]:
    """(dim, value, denominator frame) for every breakdown; denominators are items with a non-repeat signal."""
    nr = df[df["nr_signal"]]
    out = [("source", g, nr[nr["row_group"] == g]) for g in ROW_GROUPS]
    out.append(("source", "ALL_pooled", nr.assign(w=1.0)))
    out += [("stance", s, nr[nr["stance"] == s].assign(w=1.0)) for s in ("neutral", "complaint")]
    happy = nr[nr["valence"].isin(OPEN_VALENCE)]
    out += [("happy_no_repeat", g, happy[happy["row_group"] == g]) for g in ROW_GROUPS]
    out.append(("happy_no_repeat", "ALL_pooled", happy.assign(w=1.0)))
    for dim, col in (("category", "service_category"), ("city_tier", "city_tier"),
                     ("acquisition_channel", "acquisition_channel")):
        out += [(dim, v, g.assign(w=1.0)) for v, g in nr.groupby(col)]
    ex = nr.explode("household_type")
    out += [("household_type", v, g.drop_duplicates("item_id").assign(w=1.0)) for v, g in ex.groupby("household_type")]
    play = nr[nr["row_group"] == "play"]
    out += [("play_month", m, g) for m, g in play.groupby("month")]
    nb = nr[nr["row_group"].isin(["youtube_brand", "youtube_non_brand", "reddit"])]
    out += [("age_band_youtube_reddit", a, g.assign(w=1.0)) for a, g in nb.groupby("age_band")]
    return out


def theme_stats(df: pd.DataFrame, themes: pd.DataFrame, mem: pd.DataFrame, factors: pd.DataFrame,
                min_n: int) -> pd.DataFrame:
    frames = dimension_frames(df)
    rows = []
    for t in themes.itertuples():
        members = set(mem.loc[mem["theme_id"] == t.theme_id, "item_id"])
        for dim, val, sub in frames:
            c = cell(sub, members, min_n)
            f = cal_n = None
            if dim == "source" and val in HAIKU_GROUPS:
                key = (val, "all", t.driver_group)
                if key in factors.index:
                    fr = factors.loc[key]
                    f = None if pd.isna(fr["factor"]) else float(fr["factor"])
                    cal_n = int(fr["cal_n"])
            rows.append({"theme_id": t.theme_id, "dim": dim, "dim_value": str(val), **c,
                         "calibration_factor": f, "calibration_n": cal_n})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- scoring


def leverage_of(nodes: list[str], weights: dict[str, float]) -> float:
    vals = [weights.get(n, 0.0) for n in nodes]
    return max(vals) if vals else 0.0


def default_params(tree: dict) -> dict:
    sc = tree["scoring"]
    return {"exp": dict(sc["exponents"]),
            "node": {n: float(v["leverage"] or 0) for n, v in tree["nodes"].items()},
            "ctrl": {ctrl_str(k) if not isinstance(k, str) else k: float(v) for k, v in sc["controllability"].items()},
            "conf": dict(sc["evidence_confidence"])}


def score_frame(opp: pd.DataFrame, params: dict, reach_col: str = "reach_balanced") -> pd.DataFrame:
    """Pure function of the stored score parts: used by the CLI, the sensitivity runs and the app sliders."""
    o = opp.copy()
    e, cw = params["exp"], params["conf"]
    o["leverage"] = [leverage_of(list(n), params["node"]) for n in o["nodes"]]
    o["controllability"] = o["controllable"].map(lambda c: params["ctrl"].get(c, 0.0))
    tot = sum(cw.values()) or 1.0
    o["evidence_confidence"] = (cw["breadth"] * o["breadth"] + cw["neutral_share"] * o["neutral_share"]
                                + cw["quote_verified"] * o["verified_share"]) / tot
    reach = o[reach_col].fillna(0.0).clip(lower=0)
    o["score_unconstrained"] = (reach ** e["reach"] * o["leverage"] ** e["leverage"]
                                * o["controllability"] ** e["controllability"]
                                * o["evidence_confidence"] ** e["confidence"])
    o["score"] = np.where(o["constraint_flag"], 0.0, o["score_unconstrained"])
    o["rank"] = None
    for rk, g in o.groupby("ranking"):
        if rk == "not_ranked":
            continue
        order = g.sort_values(["score", "score_unconstrained"], ascending=False).index
        o.loc[order, "rank"] = range(1, len(order) + 1)
    return o


def top_list(o: pd.DataFrame, ranking: str, n: int = TOP) -> list[str]:
    g = o[(o["ranking"] == ranking) & ~o["constraint_flag"]].sort_values("rank")
    return g["theme_id"].head(n).tolist()


REACH_SOURCES = ["play", "appstore", "youtube_brand", "youtube_non_brand", "reddit"]   # breadth + leave-one-out
OPTIONAL_REACH_SOURCES = {"trustpilot": 10}   # joins the reach average only with >= this many reason items
BREADTH_MIN_ITEMS = 3                         # "present" in a source = >= 3 member items there (owner, M6c: counts,
BREADTH_MIN_SOURCES = 3                       # not %, which favoured small sources); cross_source = present in >= 3 of 5
TIE_REL_GAP = 0.05                            # adjacent unconstrained themes within 5% of score = statistical tie
BREADTH_VALUE = {"cross_source": 1.0, "source_specific": 0.5}
ROBUST_TOP, ROBUST_MIN_RUNS = 3, 4            # robust = top 3 in >= 4 of the 5 leave-one-source-out runs
# A query "directly targets" a theme when the query and the theme share a topic. Topics come from keywords in the
# query text (generic brand queries such as "urban company review" target nothing) and, for a theme, from the same
# keywords in its label plus every service category holding >= TOPIC_MIN_SHARE of its members.
QUERY_TOPICS = [
    (r"\bac\b", "ac_appliance_repair"), (r"clean", "cleaning"), (r"salon", "salon"), (r"painting", "painting"),
    (r"water purifier|\bnative\b", "water_purifier"), (r"insta ?help", "instahelp"), (r"plumber|plumbing", "plumbing"),
    (r"electrician|electrical", "electrical"),
]
CATEGORY_TOPIC = {"deep_cleaning": "cleaning", "regular_cleaning": "cleaning", "salon_women": "salon",
                  "salon_spa_men": "salon"}
TOPIC_MIN_SHARE = 0.2


def text_topics(text) -> set[str]:
    if not isinstance(text, str):
        return set()
    t = text.lower()
    return {topic for pat, topic in QUERY_TOPICS if re.search(pat, t)}


def theme_topics(label: str, member_categories: pd.Series) -> set[str]:
    cats = member_categories[~member_categories.isin(["unknown", "other"])]
    share = cats.value_counts(normalize=True) if len(cats) else pd.Series(dtype=float)
    from_cats = {CATEGORY_TOPIC.get(c, c) for c, v in share.items() if v >= TOPIC_MIN_SHARE}
    return text_topics(label) | from_cats


def source_rates(nr: pd.DataFrame, ids: set[str], excluded: set[str], sources: list[str]) -> dict[str, dict]:
    """Per-source reach (Play weighted) after dropping `excluded` items from numerator and denominator."""
    out = {}
    for g in sources:
        sub = nr[(nr["row_group"] == g) & ~nr["item_id"].isin(excluded)]
        if sub.empty:
            out[g] = {"n": 0, "k": 0, "rate": None, "rate_raw": None}
            continue
        inn = sub["item_id"].isin(ids).to_numpy()
        w = sub["w"].to_numpy()
        out[g] = {"n": len(sub), "k": int(inn.sum()), "rate": float(w[inn].sum() / w.sum()), "rate_raw": float(inn.mean())}
    return out


def sqrt_avg(rates: dict[str, dict], sources: list[str], key: str = "rate") -> float | None:
    """Source-size-weighted average of per-source rates, weights sqrt(n reason items)."""
    pairs = [(np.sqrt(rates[g]["n"]), rates[g][key]) for g in sources if g in rates and rates[g]["n"]]
    tot = sum(w for w, _ in pairs)
    return float(sum(w * r for w, r in pairs) / tot) if tot else None


def simple_avg(rates: dict[str, dict], sources: list[str]) -> float | None:
    vals = [rates[g]["rate"] for g in sources if g in rates and rates[g]["n"]]
    return float(np.mean(vals)) if vals else None


def breadth_label(rates: dict[str, dict]) -> tuple[str, str | None, int]:
    present = [g for g in REACH_SOURCES if rates.get(g, {}).get("k", 0) >= BREADTH_MIN_ITEMS]
    # dominant = highest reach among sources where the theme is present (>= 3 items); else the source with most items
    best = (max(present, key=lambda g: rates[g]["rate"]) if present else
            max((g for g in REACH_SOURCES if rates.get(g, {}).get("k")), key=lambda g: rates[g]["k"], default=None))
    label = "cross_source" if len(present) >= BREADTH_MIN_SOURCES else "source_specific"
    return label, best, len(present)


def _unconstrained_ranks(o: pd.DataFrame) -> dict[str, int]:
    out = {}
    for rk, g in o[~o["constraint_flag"] & (o["ranking"] != "not_ranked")].groupby("ranking"):
        for i, tid in enumerate(g.sort_values(["score", "score_unconstrained"], ascending=False)["theme_id"]):
            out[tid] = i + 1
    return out


def ties(o: pd.DataFrame, rel_gap: float = TIE_REL_GAP) -> list[str | None]:
    """Adjacent unconstrained themes (same ranking) whose scores differ by < rel_gap of the higher: a statistical tie."""
    out = {t: [] for t in o["theme_id"]}
    for rk, g in o[~o["constraint_flag"] & (o["ranking"] != "not_ranked")].groupby("ranking"):
        g = g.sort_values("score", ascending=False)
        ids, sc = g["theme_id"].tolist(), g["score"].tolist()
        for i in range(len(ids) - 1):
            if sc[i] > 0 and (sc[i] - sc[i + 1]) / sc[i] < rel_gap:
                out[ids[i]].append(ids[i + 1])
                out[ids[i + 1]].append(ids[i])
    return [",".join(out[t]) or None for t in o["theme_id"]]


def build_opportunities(df: pd.DataFrame, themes: pd.DataFrame, mem: pd.DataFrame, stats: pd.DataFrame,
                        tree: dict) -> tuple[pd.DataFrame, dict]:
    nr = df[df["nr_signal"]]
    n_by_group = nr.groupby("row_group").size().to_dict()
    reach_sources = REACH_SOURCES + [g for g, mn in OPTIONAL_REACH_SOURCES.items() if n_by_group.get(g, 0) >= mn]
    src = stats[stats["dim"] == "source"].set_index(["theme_id", "dim_value"])
    cats = df.set_index("item_id")["service_category"]
    rows = []
    for t in themes.itertuples():
        ids = set(mem.loc[mem["theme_id"] == t.theme_id, "item_id"])
        topics = theme_topics(t.label, cats.reindex(list(ids)).dropna())
        excluded = set(df.loc[df["query_topics"].map(lambda q: bool(q & topics)), "item_id"])
        full = source_rates(nr, ids, set(), reach_sources)
        excl = source_rates(nr, ids, excluded, reach_sources)
        m = nr[nr["item_id"].isin(ids) & ~nr["item_id"].isin(excluded)]
        n_m = len(m)
        b_label, dominant, n_present = breadth_label(excl)
        pooled = nr[~nr["item_id"].isin(excluded)]
        cal = {}
        for g in reach_sources:
            f = src.loc[(t.theme_id, g)]["calibration_factor"] if (t.theme_id, g) in src.index else None
            cn = src.loc[(t.theme_id, g)]["calibration_n"] if (t.theme_id, g) in src.index else None
            ok = f is not None and not pd.isna(f) and cn is not None and not pd.isna(cn) and cn >= 30
            cal[g] = {**excl[g], "rate": (excl[g]["rate"] or 0) * (f if ok else 1.0)}
        row = {**{k: v for k, v in t._asdict().items() if k != "Index"}, "n_members": n_m,
               "n_members_all": int(nr["item_id"].isin(ids).sum()),
               "n_query_excluded_members": int(nr["item_id"].isin(ids & excluded).sum()),
               "theme_topics": ",".join(sorted(topics)),
               "n_members_by_source": json.dumps({g: int((m["row_group"] == g).sum()) for g in ROW_GROUPS}),
               "reach_by_source": json.dumps(excl), "reach_by_source_full": json.dumps(full),
               "reach_balanced": sqrt_avg(excl, reach_sources),           # ranking basis: sqrt-n, query-excluded
               "reach_balanced_raw": sqrt_avg(excl, reach_sources, "rate_raw"),
               "reach_sqrt_full": sqrt_avg(full, reach_sources),
               "reach_simple": simple_avg(excl, reach_sources),
               "reach_pooled": float(pooled["item_id"].isin(ids).mean()) if len(pooled) else None,
               "reach_calibrated_note": sqrt_avg(cal, reach_sources),
               "reach_play_raw": src.loc[(t.theme_id, "play")]["rate_raw"] if (t.theme_id, "play") in src.index else None,
               "reach_play_weighted": src.loc[(t.theme_id, "play")]["rate_weighted"] if (t.theme_id, "play") in src.index else None,
               "balanced_sources": ",".join(reach_sources),
               "breadth_label": b_label, "breadth_sources": n_present, "dominant_source_reach": dominant,
               "breadth": BREADTH_VALUE[b_label],
               "neutral_share": float((m["stance"] == "neutral").mean()) if n_m else 0.0,
               "complaint_share": float((m["stance"] == "complaint").mean()) if n_m else 0.0,
               "verified_share": float((m["quote_status"] == "verified").mean()) if n_m else 0.0}
        row["ranking"] = ranking_of(pd.Series(row))
        row["evidence_strength"] = ("high" if n_m >= 30 and b_label == "cross_source" and row["neutral_share"] >= 0.2 else
                                    "medium" if n_m >= 15 and n_present >= 2 else "low")
        ds = t.dominant_share if t.dominant_share is not None and not pd.isna(t.dominant_share) else 0
        row["bias_risk"] = ("high" if ds > 0.8 or row["complaint_share"] > 0.7 else
                            "medium" if ds > 0.6 or row["complaint_share"] > 0.4 else "low")
        rows.append(row)
    opp = pd.DataFrame(rows)
    params = default_params(tree)
    opp = score_frame(opp, params)
    for col, basis in (("pooled", "reach_pooled"), ("full", "reach_sqrt_full"), ("simple", "reach_simple")):
        alt = score_frame(opp, params, reach_col=basis)
        opp[f"rank_{col}"] = alt["rank"]
        opp[f"score_{col}"] = alt["score"]

    # query-driven (per theme, isolated): put back ONLY this theme's query-targeted items (others stay excluded);
    # flag if its rank among unconstrained themes changes, or if the exclusion removes >= half of its reach.
    r_ex = _unconstrained_ranks(opp)
    opp["rank_excl_u"] = opp["theme_id"].map(r_ex)
    rank_full, flags = [], []
    for i, t in opp.iterrows():
        if not t["n_query_excluded_members"]:
            rank_full.append(r_ex.get(t["theme_id"]))
            flags.append(False)
            continue
        alt = opp.copy()
        alt.loc[i, "reach_balanced"] = t["reach_sqrt_full"]
        rf = _unconstrained_ranks(score_frame(alt, params)).get(t["theme_id"])
        rank_full.append(rf)
        drop = (t["reach_sqrt_full"] or 0) > 0 and (t["reach_balanced"] or 0) < 0.5 * t["reach_sqrt_full"]
        flags.append(bool(drop or (rf is not None and rf != r_ex.get(t["theme_id"]))))
    opp["rank_full_u"] = rank_full
    opp["query_driven"] = flags

    # leave-one-source-out
    loso = {}
    for g in REACH_SOURCES:
        keep = [x for x in reach_sources if x != g]
        r = opp.assign(reach_loso=[sqrt_avg(json.loads(j), keep) for j in opp["reach_by_source"]])
        loso[g] = _unconstrained_ranks(score_frame(r, params, reach_col="reach_loso"))
    opp["loso_ranks"] = [json.dumps({g: loso[g].get(t) for g in REACH_SOURCES}) for t in opp["theme_id"]]
    opp["loso_top3_runs"] = [sum(1 for g in REACH_SOURCES if (loso[g].get(t) or 99) <= ROBUST_TOP) for t in opp["theme_id"]]
    opp["robust"] = opp["loso_top3_runs"] >= ROBUST_MIN_RUNS
    opp["tied_with"] = ties(opp)
    meta = {"balanced_sources": reach_sources, "reach_rule": "sqrt(n reason items)-weighted mean of per-source reach, "
            "query-targeted items excluded",
            "nr_items_by_source": {g: int(n_by_group.get(g, 0)) for g in ROW_GROUPS},
            "nr_items_all": int(len(nr)), "params": params}
    return opp, meta


def balanced_vs_pooled(opp: pd.DataFrame) -> list[dict]:
    pooled = opp.assign(rank=opp["rank_pooled"])
    out = []
    for rk in RANKINGS + ["price"]:
        a, b = top_list(opp, rk), top_list(pooled, rk)
        out.append({"ranking": rk, "balanced_top": a, "pooled_top": b, "same_set": set(a) == set(b),
                    "same_order": a == b, "flag": a != b})
    return out


# ----------------------------------------------------------------------------- sensitivity


def _perturbations(params: dict, pct: float) -> list[tuple[str, dict]]:
    import copy
    runs = []
    for block in ("exp", "node", "conf"):
        for key, v in params[block].items():
            if block == "node" and not v:
                continue
            for f in (1 - pct, 1 + pct):
                p = copy.deepcopy(params)
                p[block][key] = v * f
                runs.append((f"{block}.{key} x{f:.1f}", p))
    p_lo, p_hi = copy.deepcopy(params), copy.deepcopy(params)
    p_lo["ctrl"]["partial"] *= 1 - pct
    p_hi["ctrl"]["partial"] *= 1 + pct
    runs += [("ctrl.partial x0.8", p_lo), ("ctrl.partial x1.2", p_hi)]
    return runs


def sensitivity(opp: pd.DataFrame, params: dict, pct: float = 0.2, n_joint: int = 500, seed: int = 42) -> dict:
    import copy
    base = {rk: top_list(opp, rk) for rk in RANKINGS + ["price"]}
    oat = _perturbations(params, pct)
    rng = np.random.default_rng(seed)
    joint = []
    for _ in range(n_joint):
        p = copy.deepcopy(params)
        for block in ("exp", "node", "conf"):
            for k in p[block]:
                p[block][k] *= rng.uniform(1 - pct, 1 + pct)
        p["ctrl"]["partial"] *= rng.uniform(1 - pct, 1 + pct)
        joint.append(("joint", p))
    res = {}
    for rk in RANKINGS + ["price"]:
        b = base[rk]
        stats = {}
        for name, runs in (("one_at_a_time", oat), ("joint_random", joint)):
            same_set = same_order = same_top1 = 0
            ranks: dict[str, list[int]] = {}
            changed = []
            for label, p in runs:
                top = top_list(score_frame(opp, p), rk)
                same_set += set(top) == set(b)
                same_order += top == b
                same_top1 += bool(top) and bool(b) and top[0] == b[0]
                if top != b and name == "one_at_a_time":
                    changed.append(label)
                for i, tid in enumerate(top):
                    ranks.setdefault(tid, []).append(i + 1)
            n = len(runs)
            stats[name] = {"runs": n, "top5_set_unchanged": same_set / n, "top5_order_unchanged": same_order / n,
                           "top1_unchanged": same_top1 / n,
                           "in_top5_share": {t: len(v) / n for t, v in ranks.items()},
                           "rank_range": {t: [min(v), max(v)] for t, v in ranks.items()},
                           "order_changed_by": changed[:12]}
        res[rk] = {"base_top": b, "n_candidates": int(((opp["ranking"] == rk) & ~opp["constraint_flag"]).sum()), **stats}
    return res


# ----------------------------------------------------------------------------- metric tree + cadence


def node_evidence(df: pd.DataFrame, themes: pd.DataFrame, tree: dict) -> list[dict]:
    out = []
    for node, spec in tree["nodes"].items():
        row = {"node": node, "name": spec["name"], "leverage": spec["leverage"],
               "controllable": ctrl_str(spec["customer_side_controllable"]),
               "themes": [f"{t.theme_id} {t.label}" for t in themes.itertuples() if node in t.nodes]}
        for g in ROW_GROUPS + ["ALL"]:
            sub = df if g == "ALL" else df[df["row_group"] == g]
            k = int(sub["metric_node"].map(lambda v: node in v).sum())
            row[g] = {"n": len(sub), "k": k, "rate": k / len(sub) if len(sub) else None}
        out.append(row)
    return out


MIN_PARSED_CADENCE = 5   # a cadence verdict needs at least this many parsed phrases


def parse_cadence_days(phrase: str) -> float | None:
    """Interval in days from a stated cadence (English + common Hindi romanisations); None if not a cadence."""
    p = phrase.lower().strip()
    if re.search(r"\bfor\s+\d+|\bfor (two|three|a few)\b|pack\b|expiry|\bfor\s+the\b", p):
        return None   # a duration or a package, not a repeat cadence
    m = re.search(r"(\d+)\s*(?:[-/]\s*\d+|\s+\d+)?\s*(days?|din|weeks?|months?|mahine|महीने|years?|saal)", p)
    unit_days = {"day": 1, "din": 1, "week": 7, "month": 30, "mahine": 30, "महीने": 30, "year": 365, "saal": 365}
    if m and re.search(r"\b(?:every|har|me|mein|in|once|baad|ma|per)\b|ek ba+r|1 ba+r|में", p):
        unit = next(v for k, v in unit_days.items() if m.group(2).startswith(k))
        return float(m.group(1)) * unit
    for pat, days in ((r"twice a month|two times a month", 15), (r"four times a year", 91), (r"twice a year", 182),
                      (r"daily|every ?day|roju|roz\b|each day|per day", 1), (r"weekly|every week|every (mon|tues|wednes|thurs|fri|satur|sun)day", 7),
                      (r"monthly|per month|every month|har mahine|a month", 30), (r"quarterly", 91),
                      (r"yearly|every year|per year|once a year|year me 1|saal me 1|annual", 365), (r"each season|seasonal", 91)):
        if re.search(pat, p):
            return float(days)
    return None


def cadence_table(df: pd.DataFrame, min_n: int) -> list[dict]:
    rows = []
    for cat, g in df.groupby("service_category"):
        if cat in ("unknown", "other"):
            continue
        n = len(g)
        rec = g["need_recurrence"].value_counts(normalize=True)
        mode = g["need_mode"].value_counts(normalize=True)
        phrases = [c for c in g["need_cadence"].dropna() if str(c).strip().lower() not in ("", "unknown", "null")]
        days = [d for d in (parse_cadence_days(c) for c in phrases) if d is not None]
        med = median(days) if days else None
        recurring = float(rec.get("recurring", 0) + rec.get("seasonal", 0))
        q1, q3 = (float(np.percentile(days, 25)), float(np.percentile(days, 75))) if days else (None, None)
        if med is not None and len(days) >= MIN_PARSED_CADENCE and q1 <= 90 < q3:
            verdict = f"mixed cadence evidence (IQR {q1:.0f}-{q3:.0f} days; phrases may describe usage, not service need)"
        elif med is not None and len(days) >= MIN_PARSED_CADENCE:
            verdict = "same-category repeat plausible within 90 days" if med <= 90 else "needs a different category within 90 days"
        elif recurring >= 0.5 and n >= min_n:
            verdict = "recurring need (cadence not stated): same-category repeat possible"
        elif n >= min_n and float(rec.get("one_off", 0)) >= 0.5:
            verdict = "mostly one-off: a 90-day repeat needs a different category"
        else:
            verdict = "not enough evidence"
        multi = float(g["categories_mentioned"].map(lambda v: len(set(v) - {"unknown"}) > 1).mean())
        rows.append({"category": cat, "n": n, "suppressed": n < min_n,
                     "recurring_or_seasonal": recurring, "one_off": float(rec.get("one_off", 0)),
                     "recurrence_unknown": float(rec.get("unknown", 0)),
                     "planned": float(mode.get("planned_or_recurring", 0)), "reactive": float(mode.get("reactive_breakdown", 0)),
                     "cadence_phrases": len(phrases), "parsed": len(days), "median_interval_days": med, "iqr_days": [q1, q3],
                     "example_phrases": sorted(set(phrases), key=len)[:4], "multi_category_share": multi, "verdict": verdict})
    return sorted(rows, key=lambda r: -r["n"])


# ----------------------------------------------------------------------------- supporting evidence


def hypothesis_counts(con: duckdb.DuckDBPyConnection, df: pd.DataFrame) -> list[dict]:
    from engine.themes import HYPOTHESES

    tags = dict(con.execute("SELECT hypothesis, COUNT(*) FROM hypothesis_evidence GROUP BY 1").fetchall())
    out = []
    for h, (name, spec) in HYPOTHESES.items():
        def hit(r) -> bool:
            return bool(set(r.nr) & spec.get("non_repeat", set()) or set(r.rp) & spec.get("repeat", set())
                        or set(r.context_codes) & spec.get("context", set()))
        flags = pd.Series([hit(r) for r in df.itertuples()], index=df.index)
        row = {"hypothesis": h, "name": name, "codes": sorted(set().union(*spec.values())),
               "owner_tagged": int(tags.get(h, 0))}
        for g in ROW_GROUPS:
            row[g] = int(flags[df["row_group"] == g].sum())
        row["ALL"] = int(flags.sum())
        out.append(row)
    return out


def codes_without_theme(df: pd.DataFrame, themes: pd.DataFrame, cb) -> list[dict]:
    covered = set(themes["code"].dropna())
    out = []
    for grp in ("nothing_went_wrong", "fulfilment_failure"):
        for code in cb.driver_groups().get(grp, []):
            if code in covered:
                continue
            flags = df["nr"].map(lambda v: code in v)
            k = int(flags.sum())
            if k:
                out.append({"group": grp, "code": code, "ALL": k,
                            **{g: int(flags[df["row_group"] == g].sum()) for g in ROW_GROUPS},
                            "lever": cb.non_repeat[code].get("customer_side_lever", "")})
    return sorted(out, key=lambda r: -r["ALL"])


def play_group_bias(df: pd.DataFrame, cb) -> list[dict]:
    play = df[df["row_group"] == "play"]
    out = []
    for grp, codes in cb.driver_groups().items():
        cs = set(codes)
        f = play["nr"].map(lambda v: bool(set(v) & cs)).to_numpy()
        w = play["w"].to_numpy()
        out.append({"group": grp, "n": len(play), "k": int(f.sum()), "raw": f.mean(),
                    "reweighted": float(w[f].sum() / w.sum())})
    return out


# ----------------------------------------------------------------------------- run


def compute(con: duckdb.DuckDBPyConnection, haiku: str, sonnet: str) -> dict:
    from engine.driver_groups import calibration_factors

    cb = load_codebook()
    tree = load_tree()
    min_n = tree["scoring"]["min_n"]
    df = item_frame(con)
    weights = apply_play_weights(con, df)
    themes, mem = theme_frame(con, cb)
    factors = calibration_factors(con, cb.driver_groups(), haiku, sonnet, cb.labels_version).set_index(
        ["row_group", "subset", "group"])
    stats = theme_stats(df, themes, mem, factors, min_n)
    opp, meta = build_opportunities(df, themes, mem, stats, tree)
    happy = df[df["valence"].isin(OPEN_VALENCE)]
    happy_rows = []
    for g in ROW_GROUPS + ["ALL"]:
        sub = df if g == "ALL" else df[df["row_group"] == g]
        h = happy if g == "ALL" else happy[happy["row_group"] == g]
        happy_rows.append({"source": g, "labelled": len(sub), "open_valence": len(h),
                           "open_valence_with_non_repeat": int(h["nr_signal"].sum())})
    return {
        "df": df, "themes": themes, "stats": stats, "opp": opp, "meta": meta, "weights": weights,
        "balanced_vs_pooled": balanced_vs_pooled(opp),
        "sensitivity": sensitivity(opp, meta["params"], tree["scoring"]["sensitivity_pct"]),
        "nodes": node_evidence(df, themes, tree), "cadence": cadence_table(df, min_n),
        "hypotheses": hypothesis_counts(con, df), "uncovered": codes_without_theme(df, themes, cb),
        "play_group_bias": play_group_bias(df, cb), "happy": happy_rows,
        "company_lens": con.execute("""SELECT topic, metric, value, period, doc_file, page FROM company_facts
                                       WHERE topic IN ('cohort', 'repeat_retention') ORDER BY topic, metric""").df()
                           .to_dict("records"),
    }


def store(con: duckdb.DuckDBPyConnection, res: dict) -> None:
    stats = res["stats"]
    opp = res["opp"].copy()
    opp["nodes"] = opp["nodes"].map(list)
    opp["rank"] = pd.to_numeric(opp["rank"]).astype("Int64")
    opp["rank_pooled"] = pd.to_numeric(opp["rank_pooled"]).astype("Int64")
    con.register("_stats", stats)
    con.execute("CREATE OR REPLACE TABLE theme_stats AS SELECT * FROM _stats")
    con.unregister("_stats")
    con.register("_opp", opp)
    con.execute("CREATE OR REPLACE TABLE opportunities AS SELECT * FROM _opp")
    con.unregister("_opp")
    for key in ("meta", "weights", "balanced_vs_pooled", "sensitivity", "nodes", "cadence", "hypotheses", "uncovered",
                "play_group_bias", "happy", "company_lens"):
        set_source_meta(con, META, key, json.loads(json.dumps(res[key], default=str)))


# ----------------------------------------------------------------------------- report


def _p(v, d=1) -> str:
    return "-" if v is None or (isinstance(v, float) and np.isnan(v)) else f"{100 * v:.{d}f}%"


def _src_cells(stats: pd.DataFrame, tid: str) -> str:
    s = stats[(stats["theme_id"] == tid) & (stats["dim"] == "source")].set_index("dim_value")
    parts = []
    for g in ROW_GROUPS + ["ALL_pooled"]:
        if g not in s.index:
            continue
        r = s.loc[g]
        if r["n"] == 0:
            continue
        val = "suppressed" if r["suppressed"] else f"{r['k']}/{r['n']}"
        if not r["suppressed"] and g == "play":
            val += f" raw {_p(r['rate_raw'])}, rw {_p(r['rate_weighted'])}"
        elif not r["suppressed"]:
            val += f" {_p(r['rate_raw'])}"
        if r["calibration_factor"] is not None and not pd.isna(r["calibration_factor"]):
            cn = int(r["calibration_n"])
            val += f" (cal x{r['calibration_factor']:.2f}, n={cn}{' ⚠' if cn < 30 else ''})"
        parts.append(f"{g}: {val}")
    return "; ".join(parts)


def report(res: dict) -> str:
    opp, stats, meta, w = res["opp"], res["stats"], res["meta"], res["weights"]
    L = ["# Milestone 6: bias handling, metric tree, opportunity scoring\n",
         f"_Unit: owner-reviewed themes-v3 (26 accepted). Denominator for reach: labelled items with a non-repeat "
         f"signal (ALL n={meta['nr_items_all']:,}; " + ", ".join(f"{g} {n}" for g, n in meta["nr_items_by_source"].items())
         + f"). Source-balanced ALL averages: {', '.join(meta['balanced_sources'])} (sources with n ≥ 30). "
         "Play rates are reweighted (stars x month); App Store raw only (no public histogram). Weights in "
         "engine/metric_tree.yaml are editable assumptions._\n"]

    L.append("## 1. Rankings (top 5 each)\n")
    L.append("Score = reach × leverage × controllability × evidence confidence × (0 if constraint). **Reach** = "
             "sqrt(n)-weighted mean of per-source reach with query-targeted items excluded; pooled and simple average "
             "beside it, and 'full' = sqrt-weighted reach including query-targeted items. Breadth: cross_source = ≥ 3 "
             "member items in each of ≥ 3 of 5 sources (else source_specific, half weight in confidence). ≈ = statistical "
             "tie (scores within 5%; order not meaningful). Robust = top 3 in ≥ 4 of 5 "
             "leave-one-source-out runs. Query-driven = the theme's own query-targeted items change its rank or carry "
             "≥ half its reach. Per-source cells: members/reason items, reach (query-excluded; Play reweighted).\n")
    for rk in RANKINGS + ["price"]:
        g = opp[(opp["ranking"] == rk)].sort_values("rank")
        top = g[~g["constraint_flag"]].head(TOP)
        con_ = g[g["constraint_flag"]]
        title = {"price": "Price (listed separately; constraint-flagged themes score 0)"}.get(rk, rk)
        L.append(f"### {title}\n")
        L.append(f"{len(g)} themes in this group; {len(g) - len(con_)} unconstrained.\n")
        L.append("| # | theme | reach sqrt (full) | pooled | simple | breadth | robust | query-driven | score | n | lever |")
        L.append("|---|---|---|---|---|---|---|---|---|---|---|")
        for r in top.itertuples():
            br = r.breadth_label + ("" if r.breadth_label == "cross_source" else f" ({r.dominant_source_reach})")
            qd = (f"⚠ yes ({r.n_query_excluded_members} excl.; rank with them {int(r.rank_full_u)} → without {int(r.rank_excl_u)})"
                  if r.query_driven else ("no" if not r.n_query_excluded_members else f"no ({r.n_query_excluded_members} excl.)"))
            tie = f" ≈ tie with {r.tied_with}" if isinstance(r.tied_with, str) else ""
            L.append(f"| {r.rank}{'≈' if tie else ''} | {r.theme_id} {r.label}{tie} | {_p(r.reach_balanced)} ({_p(r.reach_sqrt_full)}) | "
                     f"{_p(r.reach_pooled)} | {_p(r.reach_simple)} | {br} | {'yes' if r.robust else 'no'} "
                     f"({r.loso_top3_runs}/5) | {qd} | {r.score:.4f} | {r.n_members} | {r.lever} |")
        for r in top.itertuples():
            rs = json.loads(r.reach_by_source)
            L.append(f"- **{r.theme_id}** `{r.code}`: " + "; ".join(
                f"{g_}: {v['k']}/{v['n']} {_p(v['rate'])}" for g_, v in rs.items() if v["n"])
                + f" · leverage {r.leverage:.2f} ({'/'.join(r.nodes)}), {r.controllable}, confidence "
                  f"{r.evidence_confidence:.2f} · LOSO ranks {r.loso_ranks}")
        if len(con_):
            L.append("\nConstraint-flagged (score 0; unconstrained score shown):\n")
            for r in con_.sort_values("score_unconstrained", ascending=False).itertuples():
                L.append(f"- {r.theme_id} {r.label}: `{r.code}`, n={r.n_members}, reach {_p(r.reach_balanced)}, "
                         f"{r.breadth_label}, unconstrained {r.score_unconstrained:.4f}. Lever: {r.lever}")
        L.append("")
    nr_ = opp[opp["ranking"] == "not_ranked"]
    if len(nr_):
        L.append("Not ranked (out of scope / acquisition context): " + "; ".join(
            f"{r.theme_id} {r.label} (n={r.n_members})" for r in nr_.itertuples()) + "\n")

    L.append("## 2. Raw vs reweighted (Play), top themes\n")
    L.append(f"Play raking: n={w['n']:,}, effective n={w['n_eff']:.0f}, weights {w['w_min']:.2f}–{w['w_max']:.2f}.\n")
    L.append("| stars | sample n | sample share | public share | mean weight |")
    L.append("|---|---|---|---|---|")
    for r in w["by_star"]:
        L.append(f"| {r['stars']}★ | {r['sample_n']} | {_p(r['sample_share'])} | {_p(r['target_share'])} | {r['mean_weight']:.2f} |")
    L.append("\n| theme | Play raw | Play reweighted | Δ (pts) | balanced raw | balanced reweighted |")
    L.append("|---|---|---|---|---|---|")
    tops = [t for rk in RANKINGS for t in top_list(opp, rk)]
    for tid in tops:
        r = opp[opp["theme_id"] == tid].iloc[0]
        d = (r["reach_play_weighted"] - r["reach_play_raw"]) * 100 if r["reach_play_raw"] is not None else None
        L.append(f"| {tid} {r['label']} | {_p(r['reach_play_raw'])} | {_p(r['reach_play_weighted'])} | "
                 f"{d:+.1f} | {_p(r['reach_balanced_raw'])} | {_p(r['reach_balanced'])} |")
    L.append("\nPlay driver groups (all labelled Play items): " + "; ".join(
        f"{r['group']} raw {_p(r['raw'])} → reweighted {_p(r['reweighted'])}" for r in res["play_group_bias"]) + "\n")

    L.append("## 3. Balanced (sqrt-n) vs pooled, and leave-one-source-out\n")
    for c in res["balanced_vs_pooled"]:
        L.append(f"- **{c['ranking']}**: balanced {c['balanced_top']} | pooled {c['pooled_top']} → "
                 + ("same order" if c["same_order"] else "⚠ FLAG: " + ("same set, order differs" if c["same_set"] else "top-5 set differs")))
    L.append("\nRanks with each source left out (unconstrained themes):\n")
    for rk in RANKINGS:
        g = opp[(opp["ranking"] == rk) & ~opp["constraint_flag"]].sort_values("rank")
        L.append(f"- **{rk}**: " + "; ".join(f"{r.theme_id} {r.loso_ranks} → {'robust' if r.robust else 'not robust'}"
                                            for r in g.itertuples()))
    L.append("\nReddit is hand-picked and brand-heavy (owner note); it " +
             ("is" if "reddit" in meta["balanced_sources"] else "is NOT") + " in the balanced average.\n")

    L.append("## 4. Sensitivity (±20%)\n")
    for rk, s in res["sensitivity"].items():
        o, j = s["one_at_a_time"], s["joint_random"]
        L.append(f"- **{rk}** ({s['n_candidates']} unconstrained candidates): one-at-a-time {o['runs']} runs: top-5 set "
                 f"unchanged {_p(o['top5_set_unchanged'], 0)}, order unchanged {_p(o['top5_order_unchanged'], 0)}, top-1 "
                 f"unchanged {_p(o['top1_unchanged'], 0)}. Joint random {j['runs']} runs: set {_p(j['top5_set_unchanged'], 0)}, "
                 f"order {_p(j['top5_order_unchanged'], 0)}, top-1 {_p(j['top1_unchanged'], 0)}. Rank ranges: "
                 + ", ".join(f"{t} {a}-{b}" for t, (a, b) in j["rank_range"].items())
                 + (f". Order changed by: {', '.join(o['order_changed_by'])}" if o["order_changed_by"] else ""))
    L.append("")

    L.append("## 5. Category cadence\n")
    L.append("From each labelled item's need_recurrence / need_mode and any verbatim cadence phrase (parsed to days by "
             "rule). Verdict: median parsed interval ≤ 90 days (≥ 5 parsed phrases, IQR not spanning 90) → same-category "
             "repeat plausible; otherwise from recurrence shares (≥ 50%). n < 10 suppressed. Cadence phrases are few "
             "(71 of 3,749 items) and some describe usage ('daily' AC use), so verdicts are indicative only.\n")
    L.append("| category | n | recurring/seasonal | one-off | planned | reactive | cadence phrases (parsed) | median days | multi-category | verdict | examples |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in res["cadence"]:
        if r["suppressed"]:
            L.append(f"| {r['category']} | {r['n']} | suppressed (n<10) |||||||||")
            continue
        md = "-" if r["median_interval_days"] is None else (f"{r['median_interval_days']:.0f} "
                                                          f"(IQR {r['iqr_days'][0]:.0f}-{r['iqr_days'][1]:.0f})")
        L.append(f"| {r['category']} | {r['n']} | {_p(r['recurring_or_seasonal'], 0)} | {_p(r['one_off'], 0)} | "
                 f"{_p(r['planned'], 0)} | {_p(r['reactive'], 0)} | {r['cadence_phrases']} ({r['parsed']}) | {md} | "
                 f"{_p(r['multi_category_share'], 0)} | {r['verdict']} | {'; '.join(r['example_phrases'])} |")
    L.append("")

    L.append("## 6. Metric tree evidence (items whose label touches the node)\n")
    L.append("| node | leverage | " + " | ".join(ROW_GROUPS) + " | ALL | themes |")
    L.append("|---|---|" + "---|" * len(ROW_GROUPS) + "---|---|")
    for r in res["nodes"]:
        L.append(f"| {r['node']} {r['name']} | {r['leverage']} | " + " | ".join(
            f"{r[g]['k']}/{r[g]['n']}" for g in ROW_GROUPS) + f" | {r['ALL']['k']}/{r['ALL']['n']} ({_p(r['ALL']['rate'])}) | "
            f"{len(r['themes'])} |")
    L.append("")

    L.append("## 7. Happy but didn't return\n")
    L.append("| source | labelled | positive/neutral/mixed | …with a non-repeat code |")
    L.append("|---|---|---|---|")
    for r in res["happy"]:
        L.append(f"| {r['source']} | {r['labelled']} | {r['open_valence']} | {r['open_valence_with_non_repeat']} |")
    L.append("")

    L.append("## 8. Evidence gaps (hypotheses H1-H8, items carrying a matching code)\n")
    L.append("| H | name | " + " | ".join(ROW_GROUPS) + " | ALL | owner-tagged |")
    L.append("|---|---|" + "---|" * len(ROW_GROUPS) + "---|---|")
    for r in res["hypotheses"]:
        L.append(f"| {r['hypothesis']} | {r['name']} | " + " | ".join(str(r[g]) for g in ROW_GROUPS)
                 + f" | {r['ALL']} | {r['owner_tagged']} |")
    L.append("\nNothing-went-wrong / fulfilment codes with label evidence but no theme of their own: " + "; ".join(
        f"`{r['code']}` {r['ALL']}" for r in res["uncovered"]) + "\n")
    return "\n".join(L)


def bias_markdown(res: dict) -> str:
    w, meta = res["weights"], res["meta"]
    L = ["## 4c. Bias handling (Milestone 6)\n",
         f"- **Play reweighting**: the labelled Play sample (n={w['n']:,}) is raked to the public star histogram "
         f"({w['public_ratings_total']:,} ratings, all-time) and to the monthly volume of the Play labelling pool. "
         f"Effective n {w['n_eff']:.0f}; weights {w['w_min']:.2f}–{w['w_max']:.2f}. Raw and reweighted rates are both reported.",
         "- **App Store**: no public histogram (only the average); raw only, flagged (owner decision).",
         "- **Haiku calibration**: factors (Sonnet/Haiku) shown beside raw rates as notes; never applied to scores.",
         f"- **Source balance** (owner rule, M6b): reach = sqrt(n reason items)-weighted mean of per-source rates over "
         f"{', '.join(meta['balanced_sources'])}; pooled and simple average shown beside it. Breadth label "
         "cross_source (≥ 3 member items in each of ≥ 3 of 5 sources; owner rule M6c) or source_specific (half weight "
         "in evidence confidence). Scores within 5% are reported as statistical ties. "
         "Leave-one-source-out: robust = top 3 in ≥ 4 of 5 runs.",
         "- **Query-design bias**: items collected by a search query that targets a theme's own topic are excluded "
         "from that theme's scored reach (reported with and without; themes whose rank depends on them are flagged).",
         "- **Stance**: neutral = non-brand YouTube, Reddit, 4-5★; complaint = Trustpilot, 1-2★.",
         "- **Small cells**: n < 10 suppressed; 95% Wilson intervals (Kish effective n for weighted rates).\n",
         "| stars | sample n | sample share | public share | mean weight |", "|---|---|---|---|---|"]
    for r in w["by_star"]:
        L.append(f"| {r['stars']}★ | {r['sample_n']} | {_p(r['sample_share'])} | {_p(r['target_share'])} | {r['mean_weight']:.2f} |")
    L.append("\n| month | sample n | pool n | target share | weighted share |")
    L.append("|---|---|---|---|---|")
    for r in w["by_month"]:
        L.append(f"| {r['month']} | {r['sample_n']} | {r['pool_n']} | {_p(r['target_share'])} | {_p(r['weighted_share'])} |")
    L.append("\nPlay driver groups, raw → reweighted: " + "; ".join(
        f"{r['group']} {_p(r['raw'])} → {_p(r['reweighted'])} (n={r['n']})" for r in res["play_group_bias"]))
    L.append("\nBalanced vs pooled top-5: " + "; ".join(
        f"{c['ranking']} {'same' if c['same_order'] else ('⚠ order differs' if c['same_set'] else '⚠ set differs')}"
        for c in res["balanced_vs_pooled"]))
    return "\n".join(L)


# ----------------------------------------------------------------------------- interview questions (one LLM call)

QUESTIONS_PROMPT_VERSION = "interview-q-v1"
GAP_HYPOTHESES = ("H2", "H3", "H5", "H6", "H7")


def generate_questions(con: duckdb.DuckDBPyConnection, cfg, env, hyps: list[dict], provider=None) -> dict:
    from pydantic import BaseModel

    from engine.llm import LLMClient

    class HypQ(BaseModel):
        hypothesis: str
        questions: list[str]

    class Out(BaseModel):
        items: list[HypQ]

    want = [h for h in hyps if h["hypothesis"] in GAP_HYPOTHESES]
    system = ("You write customer-interview questions for a product discovery study about why Indian customers of a "
              "home-services app (Urban Company) do or do not book again within 90 days. Rules: questions are "
              "open-ended, non-leading and about past behaviour (\"Tell me about the last time...\"); never suggest "
              "the answer, never name the hypothesis, never ask about future intent or price willingness; plain "
              "English a customer understands; one question per string, each ending with '?'. Return JSON only: "
              '{"items": [{"hypothesis": "H2", "questions": ["...", "...", "..."]}, ...]} with exactly 3 questions '
              "for each hypothesis given.")
    user = "Hypotheses with thin evidence in public reviews (counts = items carrying a matching code):\n" + "\n".join(
        f"- {h['hypothesis']}: {h['name']} (codes {', '.join(h['codes'])}; evidence {h['ALL']} items)" for h in want)

    def validate(o: Out) -> str | None:
        got = {i.hypothesis: i.questions for i in o.items}
        miss = [h["hypothesis"] for h in want if len(got.get(h["hypothesis"], [])) != 3]
        bad = [q for qs in got.values() for q in qs if not q.strip().endswith("?")]
        return (f"need exactly 3 questions for {miss}" if miss else None) or (f"not questions: {bad[:2]}" if bad else None)

    client = LLMClient(con, provider=provider, env=env, config=cfg)
    res = client.complete_json(schema=Out, system=system, user=user, task="interview_questions",
                               prompt_version=QUESTIONS_PROMPT_VERSION, tier="smart", max_tokens=2000, validate=validate)
    return {"items": {i.hypothesis: i.questions for i in res.items}, "stats": client.stats}


def questions_markdown(hyps: list[dict], qs: dict[str, list[str]], model: str) -> str:
    L = ["# Interview questions: evidence gaps (H2, H3, H5, H6, H7)\n",
         f"_Generated by {model} (prompt {QUESTIONS_PROMPT_VERSION}) from the hypothesis names and evidence counts only "
         "(no customer text was sent). Review before use: open-ended, past-behaviour, non-leading._\n"]
    for h in hyps:
        if h["hypothesis"] not in GAP_HYPOTHESES:
            continue
        counts = ", ".join(f"{g} {h[g]}" for g in ROW_GROUPS if h[g])
        L.append(f"## {h['hypothesis']}: {h['name']}\n")
        L.append(f"Evidence in public data: {h['ALL']} items ({counts or 'none'}); owner-tagged {h['owner_tagged']}.\n")
        L += [f"{i}. {q}" for i, q in enumerate(qs.get(h["hypothesis"], []), 1)]
        L.append("")
    return "\n".join(L)


def main(argv: list[str] | None = None) -> int:
    from engine import db
    from engine.config import get_config, get_env
    from engine.llm import BudgetGuard, RunLogger

    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", action="store_true", help="also generate interview questions (one Sonnet call)")
    args = ap.parse_args(argv)
    cfg, env = get_config(), get_env()
    con = db.connect()
    db.init_db(con)
    out_dir = cfg.resolve(cfg.paths.exports_dir)
    try:
        res = compute(con, env.llm_model_fast, env.llm_model_smart)
        store(con, res)
        set_source_meta(con, "evidence_log", "bias_handling", {"title": "Bias handling", "markdown": bias_markdown(res)})
        (out_dir / "opportunities_m6.md").write_text(report(res), encoding="utf-8")
        print(f"wrote {out_dir / 'opportunities_m6.md'}")
        if args.questions:
            BudgetGuard.run_limit(0.30)
            with RunLogger(con, "m6_interview_questions") as run:
                from engine.llm import LLMClient  # noqa: F401
                q = generate_questions(con, cfg, env, res["hypotheses"])
                run.client = type("H", (), {"stats": q["stats"]})()
                run.counts = {"hypotheses": len(q["items"])}
            BudgetGuard.run_limit(None)
            set_source_meta(con, META, "interview_questions", q["items"])
            p = out_dir / "interview_questions_evidence_gaps.md"
            p.write_text(questions_markdown(res["hypotheses"], q["items"], env.llm_model_smart), encoding="utf-8")
            print(f"wrote {p} (cost ${q['stats'].cost_usd:.4f})")
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
