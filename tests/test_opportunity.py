"""Milestone 6: bias handling and opportunity scoring (pure code, synthetic data)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from engine import opportunity as op

PARAMS = {"exp": {"reach": 1.0, "leverage": 1.0, "controllability": 1.0, "confidence": 1.0},
          "node": {"N1": 0.0, "N2": 0.6, "N3": 0.4, "N4": 1.0, "N5": 1.0, "N6": 0.9, "N7": 0.8},
          "ctrl": {"yes": 1.0, "partial": 0.5, "no": 0.0},
          "conf": {"breadth": 0.4, "neutral_share": 0.3, "quote_verified": 0.3}}


def opp_row(tid, ranking, reach, nodes, ctrl="yes", constraint=False, pooled=None, **kw):
    return {"theme_id": tid, "label": tid, "ranking": ranking, "driver_group": ranking, "reach_balanced": reach,
            "reach_pooled": reach if pooled is None else pooled, "nodes": nodes, "controllable": ctrl,
            "constraint_flag": constraint, "breadth": 1.0, "neutral_share": 0.5, "verified_share": 1.0, **kw}


@pytest.fixture
def opp():
    return pd.DataFrame([
        opp_row("n1", "nothing_went_wrong", 0.20, ["N6"], "partial"),
        opp_row("n2", "nothing_went_wrong", 0.10, ["N4"], "yes", pooled=0.01),
        opp_row("f1", "fulfilment_failure", 0.30, ["N7"]),
        opp_row("e1", "experience_failure", 0.50, ["N2"], "partial", constraint=True),
        opp_row("e2", "experience_failure", 0.05, ["N5"]),
        opp_row("p1", "price", 0.40, ["N6"], "partial", constraint=True),
        opp_row("x1", "not_ranked", 0.90, ["N5"]),
    ])


def test_rake_matches_both_margins():
    rng = np.random.default_rng(0)
    df = pd.DataFrame({"rating": rng.choice([1.0, 5.0], 400, p=[0.7, 0.3]), "month": rng.choice(["a", "b"], 400)})
    w = op.rake(df, {"rating": {1.0: 0.1, 5.0: 0.9}, "month": {"a": 0.25, "b": 0.75}})
    assert w[df["rating"] == 5.0].sum() / w.sum() == pytest.approx(0.9, abs=1e-6)
    assert w[df["month"] == "b"].sum() / w.sum() == pytest.approx(0.75, abs=1e-6)
    assert w.mean() == pytest.approx(1.0)


def test_cell_suppression_and_wilson():
    sub = pd.DataFrame({"item_id": [f"i{k}" for k in range(9)], "w": 1.0})
    c = op.cell(sub, {"i0", "i1"}, min_n=10)
    assert c["suppressed"] and c["k"] == 2 and c["rate_raw"] == pytest.approx(2 / 9)
    sub = pd.DataFrame({"item_id": [f"i{k}" for k in range(100)], "w": [3.0] * 50 + [1.0] * 50})
    c = op.cell(sub, {f"i{k}" for k in range(50)}, min_n=10)
    assert not c["suppressed"] and c["rate_raw"] == 0.5 and c["rate_weighted"] == pytest.approx(0.75)
    assert c["n_eff"] < 100 and c["ci_lo"] < 0.75 < c["ci_hi"]


def test_score_formula_constraint_and_separate_rankings(opp):
    o = op.score_frame(opp, PARAMS).set_index("theme_id")
    conf = (0.4 * 1 + 0.3 * 0.5 + 0.3 * 1) / 1.0
    assert o.loc["n1", "score"] == pytest.approx(0.20 * 0.9 * 0.5 * conf)
    assert o.loc["e1", "score"] == 0 and o.loc["e1", "score_unconstrained"] > o.loc["e2", "score_unconstrained"]
    assert o.loc["e2", "rank"] == 1 and o.loc["e1", "rank"] == 2          # constraint-flagged ranks below
    assert o.loc["f1", "rank"] == 1 and o.loc["n2", "rank"] == 1 and o.loc["n1", "rank"] == 2   # per group
    assert o.loc["x1", "rank"] is None                                      # out of scope never ranked
    assert op.top_list(o.reset_index(), "experience_failure") == ["e2"]


def test_leverage_is_max_node_weight():
    assert op.leverage_of(["N2", "N5"], PARAMS["node"]) == 1.0
    assert op.leverage_of([], PARAMS["node"]) == 0.0


def test_balanced_vs_pooled_flags_order_change(opp):
    o = op.score_frame(opp, PARAMS)
    o["rank_pooled"] = op.score_frame(opp, PARAMS, reach_col="reach_pooled")["rank"]
    checks = {c["ranking"]: c for c in op.balanced_vs_pooled(o)}
    assert not checks["fulfilment_failure"]["flag"]
    nww = checks["nothing_went_wrong"]
    assert nww["balanced_top"] == ["n2", "n1"] and nww["pooled_top"] == ["n1", "n2"]
    assert nww["flag"] and nww["same_set"] and not nww["same_order"]


def test_sensitivity_structure(opp):
    o = op.score_frame(opp, PARAMS)
    s = op.sensitivity(o, PARAMS, pct=0.2, n_joint=20)
    assert set(s) == set(op.RANKINGS + ["price"])
    oat = s["fulfilment_failure"]["one_at_a_time"]
    assert oat["runs"] == 2 * (4 + 6 + 3) + 2 and oat["top5_set_unchanged"] == 1.0


def test_theme_stats_rows_per_source_and_all():
    df = pd.DataFrame({"item_id": [f"i{k}" for k in range(40)], "row_group": ["play"] * 20 + ["reddit"] * 20,
                       "nr_signal": True, "w": 1.0, "stance": "neutral", "valence": "negative",
                       "service_category": "plumbing", "city_tier": "unknown", "acquisition_channel": "unknown",
                       "household_type": [["unknown"]] * 40, "month": "2026-01", "age_band": "0-12m"})
    themes = pd.DataFrame([{"theme_id": "t", "driver_group": "fulfilment_failure"}])
    mem = pd.DataFrame({"item_id": ["i0", "i1", "i20"], "theme_id": "t"})
    st = op.theme_stats(df, themes, mem, pd.DataFrame(columns=["row_group", "subset", "group", "factor", "cal_n"])
                        .set_index(["row_group", "subset", "group"]), min_n=10)
    src = st[st["dim"] == "source"].set_index("dim_value")
    assert {"play", "reddit", "ALL_pooled"} <= set(src.index)
    assert src.loc["play", "k"] == 2 and src.loc["reddit", "k"] == 1 and src.loc["ALL_pooled", "k"] == 3
    assert src.loc["ALL_pooled", "n"] == 40 and bool(src.loc["trustpilot", "suppressed"])


@pytest.mark.parametrize("phrase, days", [("every 6 months", 180), ("Har 15 din", 15), ("90 din mein ek bar", 90),
                                          ("2 saal me 1 baar", 730), ("monthly", 30), ("daily", 1),
                                          ("for 30days", None), ("15-20 din pehle", None), ("5 days", None),
                                          ("3 visit monthly pack", None)])
def test_parse_cadence(phrase, days):
    assert op.parse_cadence_days(phrase) == days


def test_metric_tree_weights_are_owner_assumptions():
    tree = op.load_tree()
    assert {n: v["leverage"] for n, v in tree["nodes"].items()} == PARAMS["node"]
    assert op.default_params(tree)["ctrl"] == PARAMS["ctrl"]


def test_sqrt_weighted_reach_and_simple_average():
    rates = {"play": {"n": 100, "rate": 0.10}, "reddit": {"n": 25, "rate": 0.50}, "appstore": {"n": 0, "rate": None}}
    assert op.sqrt_avg(rates, ["play", "reddit", "appstore"]) == pytest.approx((10 * 0.10 + 5 * 0.50) / 15)
    assert op.simple_avg(rates, ["play", "reddit", "appstore"]) == pytest.approx(0.30)


def test_breadth_label_counts_items_not_percent():
    r = {g: {"n": 100, "k": 0, "rate": 0.0} for g in op.REACH_SOURCES}
    r["play"].update(n=1800, k=40, rate=0.022)
    r["reddit"].update(n=31, k=1, rate=0.032)          # 1 Reddit item is 3.2% but not "present"
    r["appstore"].update(k=3, rate=0.03)
    assert op.breadth_label(r) == ("source_specific", "appstore", 2)   # highest reach where present
    r["youtube_brand"].update(k=3, rate=0.04)
    assert op.breadth_label(r) == ("cross_source", "youtube_brand", 3)


def test_statistical_tie_within_five_percent():
    o = pd.DataFrame({"theme_id": ["a", "b", "c"], "ranking": "experience_failure", "constraint_flag": False,
                      "score": [0.00915, 0.00908, 0.0069]})
    assert op.ties(o) == ["b", "a", None]


def test_query_topics_target_theme_topic_only():
    assert op.text_topics("AC service at home cost india") == {"ac_appliance_repair"}
    assert op.text_topics("urban company review") == set()                      # generic brand query targets nothing
    assert op.text_topics("urban company water purifier native review") == {"water_purifier"}
    cats = pd.Series(["water_purifier"] * 8 + ["plumbing"] * 1 + ["unknown"] * 5)
    assert op.theme_topics("Native product dissatisfaction", cats) == {"water_purifier"}
    assert op.theme_topics("DIY AC cleaning instead of booking", pd.Series([], dtype=str)) == {"ac_appliance_repair", "cleaning"}


def test_source_rates_drop_excluded_items_from_both_sides():
    nr = pd.DataFrame({"item_id": [f"i{k}" for k in range(10)], "row_group": "youtube_non_brand", "w": 1.0})
    full = op.source_rates(nr, {"i0", "i1", "i2"}, set(), ["youtube_non_brand"])["youtube_non_brand"]
    excl = op.source_rates(nr, {"i0", "i1", "i2"}, {"i0", "i1", "i5"}, ["youtube_non_brand"])["youtube_non_brand"]
    assert (full["k"], full["n"]) == (3, 10) and (excl["k"], excl["n"]) == (1, 7)
