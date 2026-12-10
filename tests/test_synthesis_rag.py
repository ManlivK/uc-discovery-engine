"""Milestone 7: report checks, retrieval, public spend cap and live classifier (offline; LLM faked)."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from engine import rag
from engine import synthesis as sy
from engine.config import EnvSettings, load_config
from engine.llm import ProviderResponse

ENV = EnvSettings(llm_provider="fake", llm_model_fast="test-fast", llm_model_smart="test-smart")
TEXTS = {"aaaaaaaa": "The pro was great but next time I will just call my local guy for small jobs",
         "bbbbbbbb": "UC cancelled twice at the last minute so I stopped using the app"}


def test_verify_answer_keeps_verified_and_strips_invented_quotes():
    ans = ('Some switch to local providers: "next time I will just call my local guy" [aaaaaaaa]. '
           'Others say "UC is the best company ever" [bbbbbbbb]. Cancellations matter [bbbbbbbb].')
    clean, quotes, stripped = sy.verify_answer(ans, TEXTS)
    assert "local guy" in clean and "best company ever" not in clean and "Cancellations matter" in clean
    assert quotes == [{"item": "aaaaaaaa", "quote": "next time I will just call my local guy"}]
    assert len(stripped) == 1 and "not found verbatim" in stripped[0]["problem"]


def test_verify_answer_strips_unknown_citations():
    clean, _, stripped = sy.verify_answer("A claim [cccccccc]. Another [aaaaaaaa].", TEXTS)
    assert clean == "Another [aaaaaaaa]." and "unknown citation" in stripped[0]["problem"]


def test_report_validator_rules():
    check = sy.make_validator(set(TEXTS) | {"dddddddd"})
    ok = sy.Answer(answer="x [aaaaaaaa] y [bbbbbbbb] z [dddddddd]", confidence="low", confidence_reason="r")
    assert check(ok) is None
    assert "at least 3" in check(sy.Answer(answer="x [aaaaaaaa]", confidence="low", confidence_reason="r"))
    assert "not in the quote list" in check(sy.Answer(answer="[eeeeeeee] [aaaaaaaa] [bbbbbbbb]", confidence="low",
                                                     confidence_reason="r"))
    long = " ".join(["word"] * 230) + " [aaaaaaaa] [bbbbbbbb] [dddddddd]"
    assert "words" in check(sy.Answer(answer=long, confidence="low", confidence_reason="r"))


def test_sample_quotes_round_robin_and_verified_only():
    rows = [{"item_id": f"{g[:2]}{k:030d}", "row_group": g, "quote_status": "verified" if k % 4 else "quote_unverified"}
            for g in sy.ROW_GROUPS for k in range(12)]
    q = sy.sample_quotes(pd.DataFrame(rows), "Q1", n=12)
    assert len(q) == 12 and (q["quote_status"] == "verified").all()
    assert q["row_group"].value_counts().max() == 2


def docs_frame():
    return pd.DataFrame({
        "item_id": ["a" * 32, "b" * 32, "c" * 32], "id8": ["aaaaaaaa", "bbbbbbbb", "cccccccc"],
        "row_group": ["play", "reddit", "play"], "service_category": ["plumbing", "plumbing", "salon_women"],
        "codes": [["went_to_local_provider"], ["last_minute_cancel_or_reschedule_without_notice"], []],
        "themes": [["v3:C03"], [], []], "text_clean": list(TEXTS.values()) + ["Salon visit was lovely"],
        "evidence_quote": ["call my local guy", "cancelled twice", "lovely"],
        "search_text": ["local guy plumber went_to_local_provider", "cancelled last minute app", "salon lovely"]})


def test_bm25_retrieve_boosts_codes_and_filters():
    d = docs_frame()
    bm = rag.BM25(d["search_text"].tolist())
    hits = rag.retrieve(d, bm, rag.QueryPlan(keywords=["local", "plumber"], codes=["went_to_local_provider"]), "q")
    assert hits.iloc[0]["id8"] == "aaaaaaaa"
    hits = rag.retrieve(d, bm, rag.QueryPlan(keywords=["cancelled"], sources=["reddit"]), "q")
    assert hits["id8"].tolist() == ["bbbbbbbb"]
    hits = rag.retrieve(d, bm, rag.QueryPlan(keywords=["cancelled"], sources=["trustpilot"]), "q")  # too narrow
    assert "bbbbbbbb" in hits["id8"].tolist()


class Fake:
    name = "fake"

    def __init__(self, replies):
        self.replies, self.calls = list(replies), 0

    def generate(self, *, model, system, user, max_tokens, temperature, cache_system=False):
        self.calls += 1
        return ProviderResponse(json.dumps(self.replies.pop(0)), 100, 50)


@pytest.fixture
def usage():
    from engine import db
    c = db.connect(":memory:")
    db.init_db(c)
    yield c
    c.close()


def test_ask_cites_retrieved_items_records_cost_and_respects_cap(usage):
    from engine.label import load_codebook
    cfg = load_config().model_copy(deep=True)
    d = docs_frame()
    bm = rag.BM25(d["search_text"].tolist())
    budget = rag.PublicBudget(usage, cap_usd=1.0)
    prov = Fake([{"keywords": ["local"], "codes": ["went_to_local_provider"], "themes": [], "sources": [],
                  "categories": []},
                 {"answer": 'They call a local guy: "call my local guy" [aaaaaaaa]. Made up "never said this" [aaaaaaaa].'}])
    out = rag.ask("why local?", docs=d, bm=bm, cb=load_codebook(), themes={"v3:C03": "Off-app"}, usage=usage, cfg=cfg,
                  env=ENV, budget=budget, provider=prov)
    assert "call my local guy" in out["answer"] and "never said" not in out["answer"]
    assert out["cited"] == ["aaaaaaaa"] and len(out["stripped"]) == 1
    assert usage.execute("SELECT COUNT(*), MIN(kind) FROM public_usage").fetchone() == (1, "chat")
    assert usage.execute("SELECT COUNT(*) FROM llm_cache").fetchone()[0] == 0     # visitor text never cached
    usage.execute("INSERT INTO public_usage VALUES (now(), 'chat', 's', 'm', 5.0)")
    with pytest.raises(rag.BudgetCapReached):
        rag.ask("again", docs=d, bm=bm, cb=load_codebook(), themes={}, usage=usage, cfg=cfg, env=ENV, budget=budget,
                provider=Fake([]))


def test_classify_redacts_and_maps_themes_through_codes(usage):
    from engine.label import load_codebook
    from tests.test_label import GOOD
    cfg = load_config().model_copy(deep=True)
    seen = {}

    class Spy(Fake):
        def generate(self, **kw):
            seen["user"] = kw["user"]
            return super().generate(**kw)

    reply = {**GOOD, "evidence_quote": "next time I will just call my local guy"}
    out = rag.classify("Call me on 9876543210. Very good AC service but next time I will just call my local guy, he is "
                       "cheaper for small jobs", system="sys", cb=load_codebook(),
                       theme_by_code={"went_to_local_provider": [("v3:C03", "Off-app", "primary")]}, usage=usage, cfg=cfg,
                       env=ENV, provider=Spy([reply]))
    assert "9876543210" not in seen["user"]
    assert out["themes"] == [("v3:C03", "Off-app", "primary")] and out["quote_verified"]
    assert out["driver_groups"]["went_to_local_provider"] == "nothing_went_wrong"


def test_verify_answer_allows_label_terms_and_keeps_formatting():
    ans = ('- **Reachability.** The "can\'t reach a human" theme is large.\n'
           '- **Local guy.** "next time I will just call my local guy" [aaaaaaaa]. Next point [bbbbbbbb].\n'
           '- **Invented.** "the founders are crooks" [aaaaaaaa].')
    clean, quotes, stripped = sy.verify_answer(ans, TEXTS, terms="Can't reach a human: bot loops, no helpline")
    assert "can't reach a human" in clean and "founders" not in clean
    assert clean.splitlines()[0].startswith("- **Reachability.**") and len(clean.splitlines()) == 2
    assert len(stripped) == 1 and len(quotes) == 1
