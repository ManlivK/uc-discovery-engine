"""Milestone 5 themes: real clustering on synthetic vectors (no model download), fake LLM for naming."""

from __future__ import annotations

import json
from functools import partial

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("bertopic")   # local-only pipeline dependency

from engine import db  # noqa: E402
from engine import themes as th  # noqa: E402
from engine.config import EnvSettings, load_config  # noqa: E402
from engine.label import load_codebook  # noqa: E402
from engine.llm import ProviderResponse  # noqa: E402

ENV = EnvSettings(llm_provider="fake", llm_model_fast="test-fast", llm_model_smart="test-smart")
WORDS = {0: "neighbour plumber saved number local", 1: "refund chat bot support executive", 2: "diy clean filter myself ac"}


@pytest.fixture
def con():
    c = db.connect(":memory:")
    db.init_db(c)
    yield c
    c.close()


def synthetic(n_per=25, dim=16, seed=0):
    rng = np.random.default_rng(seed)
    centers = np.eye(dim)[:3] * 5
    rows, vecs = [], []
    for g in range(3):
        for k in range(n_per):
            src = "reddit" if (g == 0 and k < 22) else ("play" if k % 2 else "youtube")
            rows.append({"item_id": f"g{g}i{k}", "source": src, "query_set": None,
                         "embedded_text": f"{WORDS[g]} {k} {WORDS[g].split()[k % 3]}", "display_text": f"quote {g} {k}",
                         "text_kind": "evidence_quote", "nr": [["built_own_local_network"], ["support_or_refund_pain"],
                                                               ["diy"]][g]})
            v = centers[g] + rng.normal(0, 0.3, dim)
            vecs.append(v / np.linalg.norm(v))
    return pd.DataFrame(rows), np.vstack(vecs)


NOSPLIT = partial(th.cluster, split_oversized=False)


class Namer:
    name = "fake"

    def __init__(self):
        self.calls = 0

    def generate(self, *, model, system, user, max_tokens, temperature, cache_system=False):
        self.calls += 1
        reply = {"label": "Local network instead of the app", "description": "They call saved local numbers. It "
                 "bypasses UC.", "closest_codes": ["built_own_local_network"], "driver_group": "nothing_went_wrong",
                 "is_new": False, "suggested_code": None, "example_refs": ["Q1", "Q2", "Q3"]}
        return ProviderResponse(json.dumps(reply), 100, 50)


def test_run_pass_clusters_names_and_stores(con):
    cfg = load_config()
    corpus, emb = synthetic()
    namer = Namer()
    res = th.run_pass(con, cfg, ENV, load_codebook(), corpus, "C", emb, provider=namer, cluster_fn=NOSPLIT)
    assert res["clusters"] == 3 and namer.calls == 3
    t = con.execute("SELECT theme_id, n_items, n_by_source_json, single_source_flag, dominant_source, status, "
                    "example_item_ids, driver_group, model FROM themes ORDER BY theme_id").fetchall()
    assert len(t) == 3 and all(r[5] == "proposed" and len(r[6]) == 3 and r[8] == "test-smart" for r in t)
    flagged = [r for r in t if r[3]]
    assert len(flagged) == 1 and flagged[0][4] == "reddit"          # 22/25 = 88% from one source
    n_members = con.execute("SELECT COUNT(*) FROM item_themes WHERE pass = 'C'").fetchone()[0]
    assert n_members == sum(r[1] for r in t) == 75 - res["unclustered"]
    # rerun replaces, never duplicates
    th.run_pass(con, cfg, ENV, load_codebook(), corpus, "C", emb, provider=Namer(), cluster_fn=NOSPLIT)
    assert con.execute("SELECT COUNT(*) FROM themes WHERE pass='C'").fetchone()[0] == 3


def test_name_validator_rejects_unknown_codes_and_refs():
    check = th.make_name_validator(load_codebook(), {"Q1", "Q2", "Q3"})
    ok = th.ThemeName(label="x", description="y", closest_codes=["diy"], driver_group="nothing_went_wrong",
                      is_new=False, example_refs=["Q1", "Q2", "Q3"])
    assert check(ok) is None
    bad = ok.model_copy(update={"closest_codes": ["made_up"], "example_refs": ["Q1", "Q9"], "is_new": True})
    msg = check(bad)
    assert "made_up" in msg and "Q9" in msg and "3-5" in msg and "suggested_code" in msg


def test_review_actions_logged(con):
    cfg = load_config()
    corpus, emb = synthetic()
    th.run_pass(con, cfg, ENV, load_codebook(), corpus, "C", emb, provider=Namer(), cluster_fn=NOSPLIT)
    ids = [r[0] for r in con.execute("SELECT theme_id FROM themes ORDER BY theme_id").fetchall()]
    th.review_theme(con, ids[0], "rename", new_label="Saved local numbers")
    th.review_theme(con, ids[1], "merge", merge_into=ids[0])
    th.review_theme(con, ids[2], "reject", note="noise")
    st = dict(con.execute("SELECT theme_id, status FROM themes").fetchall())
    assert st == {ids[0]: "accepted", ids[1]: "merged", ids[2]: "rejected"}
    assert con.execute("SELECT COUNT(*) FROM corrections_log WHERE category LIKE 'theme_%'").fetchone()[0] == 3
    with pytest.raises(ValueError):
        th.review_theme(con, ids[0], "merge", merge_into="nope")


def test_representatives_spread_sources():
    emb = np.vstack([np.ones(4) / 2] * 10)
    sources = ["play"] * 8 + ["reddit"] * 2
    reps = th.representatives(np.arange(10), emb, sources, k=4)
    assert {sources[i] for i in reps} == {"play", "reddit"}


def test_strip_boilerplate():
    assert th.strip_boilerplate("The reviewer says consumer care gave no support.") == "consumer care gave no support"
    assert "other_emergent" not in th.strip_boilerplate("A vague complaint, coded other_emergent.")
    assert th.strip_boilerplate("") == ""


def test_oversized_theme_is_split_or_kept_safely():
    rng = np.random.default_rng(3)
    dim = 16
    centers = np.eye(dim)[:4] * 5
    sizes = [60, 20, 20, 20]                       # first group is 50% of the pass
    vecs, docs = [], []
    for g, n in enumerate(sizes):
        for k in range(n):
            sub = (k % 2) * 0.6 if g == 0 else 0  # group 0: one blob with a weak internal split
            v = centers[g] + (np.eye(dim)[8] * sub) + rng.normal(0, 0.2, dim)
            vecs.append(v / np.linalg.norm(v))
            docs.append(f"group{g} sub{k % 2} word{k % 5} shared term")
    topics, _, kw, params = th.cluster(docs, np.vstack(vecs), 8, 3)
    splits = params["oversize_splits"]
    assert splits and splits[0]["size"] > 0.25 * len(docs)          # the oversized theme was found and handled
    rec = splits[0]
    assert rec.get("kept") or rec.get("skipped") or rec["into"] >= 2  # split, or safely kept as one theme
    assert set(topics.tolist()) - {-1}                                # never loses all themes


def test_effective_theme_map_and_code_assignment(con):
    cfg = load_config()
    corpus, emb = synthetic()
    th.run_pass(con, cfg, ENV, load_codebook(), corpus, "C", emb, provider=Namer(), cluster_fn=NOSPLIT)
    ids = [r[0] for r in con.execute("SELECT theme_id FROM themes ORDER BY theme_id").fetchall()]
    th.review_theme(con, ids[1], "merge", merge_into=ids[0])
    th.review_theme(con, ids[2], "reject")
    m = th.effective_theme_map(con)
    assert m[ids[0]] == ids[0] and m[ids[1]] == ids[0] and m[ids[2]] is None
    eff = th.effective_item_themes(con)
    assert set(eff["effective_theme"]) == {ids[0]}
    th.set_theme_code(con, ids[0], code="diy", driver_group="nothing_went_wrong")
    assert con.execute("SELECT assigned_code FROM themes WHERE theme_id = ?", [ids[0]]).fetchone()[0] == "diy"
    with pytest.raises(ValueError):
        th.set_theme_code(con, ids[0], code="not_a_code", driver_group=None)
