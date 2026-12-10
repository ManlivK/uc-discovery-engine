"""Milestone 3: preprocessing tests (offline; the LLM is faked)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import pandas as pd
import pytest

from engine import db
from engine.collectors.base import CollectResult, Item, save
from engine.config import EnvSettings, load_config
from engine.llm import ProviderResponse
from engine import preprocess as pp

NOW = datetime(2026, 12, 1)
LONG = "The cleaning professional came on time and did a very thorough job in the kitchen today"


@pytest.fixture
def con():
    c = db.connect(":memory:")
    db.init_db(c)
    yield c
    c.close()


@pytest.fixture
def cfg():
    return load_config().model_copy(deep=True)


ENV = EnvSettings(llm_provider="fake", llm_model_fast="test-fast", llm_model_smart="test-smart")


def add(con, cfg, rows: list[tuple]) -> None:
    """rows: (native_id, source, text, short, query_set, days_ago)"""
    items = []
    for nid, source, text, short, qs, days in rows:
        items.append(Item(item_id=f"{source}-{nid}", source=source, source_type="customer_voice", collected_at=NOW,
                          created_at=NOW - timedelta(days=days), text_raw=text, is_short=short,
                          label_eligible=not short, query_set=qs, sample_method="x"))
    save(con, CollectResult(source="test", method="test", items=items), cfg)


class ScriptedProvider:
    """Replies based on a keyword found in the prompt."""
    name = "fake"

    def __init__(self, script: dict[str, dict]) -> None:
        self.script, self.calls = script, 0

    def generate(self, *, model, system, user, max_tokens, temperature):
        self.calls += 1
        for kw, reply in self.script.items():
            if kw in user:
                return ProviderResponse(json.dumps(reply), 120, 40)
        return ProviderResponse(json.dumps(OK), 120, 40)


OK = {"relevant": True, "relevance_reason": "home service", "country_context": "india", "country_evidence": "",
      "speaker": "customer", "person_names": []}


# ---------------------------------------------------------------- deterministic helpers


def test_normalize_collapses_whitespace_and_emoji_runs():
    assert pp.normalize("Great​  service 👍👍👍👍\n\n thanks") == "Great service 👍 thanks"


@pytest.mark.parametrize("text, lang", [
    ("The plumber fixed the leak quickly and charged a fair price", "en"),
    ("Bahut accha service tha, bhai ne time pe kaam kiya", "hinglish"),
    ("सर्विस बहुत अच्छी थी और समय पर आए", "hi"),
    ("சேவை மிகவும் நன்றாக இருந்தது", "ta"),
    ("Service was good लेकिन price ज्यादा था and late", "hinglish"),
    ("", "unknown"),
])
def test_detect_language(text, lang):
    assert pp.detect_language(text) == lang


def test_has_content():
    assert not pp.has_content("[URL] 👍 👍 [HANDLE]")
    assert pp.has_content("AC was not cooling after service")


# ---------------------------------------------------------------- stage 1


def test_stage1_redacts_dedupes_and_is_incremental(con, cfg):
    add(con, cfg, [
        ("a", "play", LONG + " call 9876543210", False, None, 30),
        ("b", "play", LONG + " call 9876543210", False, None, 10),        # exact dup of a (later) -> dropped
        ("c", "youtube", LONG + " call 9876543210!!", False, "brand", 5),  # near/exact after normalisation
        ("d", "play", "Good service", True, None, 3),
        ("e", "play", "Good service", True, None, 2),                      # short: never de-duplicated
        ("f", "youtube", "@someone 👍👍 https://x.y/z", False, "brand", 1),  # no content
    ])
    s = pp.stage1(con, cfg)
    assert s.processed == 6 and s.no_content == 1 and s.exact_dups + s.near_dups == 2
    rows = dict(con.execute("SELECT item_id, drop_reason FROM items").fetchall())
    assert rows["play-a"] is None and rows["play-b"] == "duplicate" and rows["youtube-c"] == "duplicate"
    assert rows["play-d"] is None and rows["play-e"] is None and rows["youtube-f"] == "no_content"
    assert con.execute("SELECT dup_of FROM items WHERE item_id='play-b'").fetchone()[0] == "play-a"
    assert "[PHONE]" in con.execute("SELECT text_clean FROM items WHERE item_id='play-a'").fetchone()[0]
    # second run: nothing pending
    assert pp.stage1(con, cfg).processed == 0
    # new import: only the new rows are processed, and checked against the existing ones
    add(con, cfg, [("g", "reddit", LONG + " call 9876543210", False, "non_brand", 0),
                   ("h", "reddit", "Pest control in Pune was booked through a local vendor and worked well", False, "non_brand", 0)])
    s2 = pp.stage1(con, cfg)
    assert s2.processed == 2
    rows = dict(con.execute("SELECT item_id, drop_reason FROM items").fetchall())
    assert rows["reddit-g"] == "duplicate" and rows["reddit-h"] is None and rows["play-a"] is None


def test_near_duplicate_detected(con, cfg):
    base = ("I booked a deep cleaning for my two bedroom flat and the team of three people spent six hours "
            "cleaning every corner including the balcony, bathrooms and the kitchen chimney, very satisfied")
    add(con, cfg, [("n1", "play", base, False, None, 9),
                   ("n2", "appstore", base.replace("very satisfied", "very satisfied overall"), False, None, 1),  # J=0.955
                   ("n3", "youtube", base.replace("very", "really"), False, "brand", 1)])                       # J=0.849
    s = pp.stage1(con, cfg)
    assert s.near_dups == 1
    assert con.execute("SELECT dup_of FROM items WHERE item_id='appstore-n2'").fetchone()[0] == "play-n1"
    assert con.execute("SELECT drop_reason FROM items WHERE item_id='youtube-n3'").fetchone()[0] is None


# ---------------------------------------------------------------- stage 2


def test_stage2_verdicts_names_speaker_and_incremental(con, cfg):
    add(con, cfg, [
        ("r1", "youtube", "Nice video bro, keep it up, love from everyone watching", False, "brand", 1),
        ("r2", "youtube", "Booked AC service in Dubai Marina through the app, technician was late", False, "brand", 1),
        ("r3", "youtube", "AC service abroad was ok I think, the guy was polite and quick enough", False, "brand", 1),
        ("r4", "play", "Rahul did a great facial, I asked for Rahul again and my sister Priya booked too", False, None, 1),
        ("r5", "youtube", "I work as a partner and the commission is high but customers are kind", False, "brand", 1),
        ("r6", "play", "Refund for my cancelled booking took three weeks and support kept closing tickets", False, None, 1),
    ])
    pp.stage1(con, cfg)
    script = {
        "Nice video": {**OK, "relevant": False, "relevance_reason": "generic praise", "speaker": "other"},
        "Dubai": {**OK, "country_context": "other_country", "country_evidence": "Dubai Marina"},
        "abroad": {**OK, "country_context": "other_country", "country_evidence": "in Singapore"},  # not in text
        "Rahul": {**OK, "person_names": [{"name": "Rahul", "role": "service_professional"},
                                         {"name": "Priya", "role": "customer"}]},
        "partner": {**OK, "speaker": "service_professional"},
    }
    prov = ScriptedProvider(script)
    pool = pp.pending_stage2(con, cfg)
    counts, usage = pp.stage2(con, cfg, pool, provider=prov, env=ENV, workers=2)
    assert counts["processed"] == 6 and counts["irrelevant"] == 1 and counts["non_india"] == 1
    assert counts["other_country_unverified_kept"] == 1 and counts["kept"] == 4
    assert counts["speaker_service_professional"] == 1
    rows = {r[0]: r[1:] for r in con.execute("SELECT item_id, drop_reason, speaker, text_clean FROM items").fetchall()}
    assert rows["youtube-r1"][0] == "irrelevant" and rows["youtube-r2"][0] == "non_india"
    assert rows["youtube-r3"][0] is None                      # unverified evidence -> kept
    assert rows["play-r6"][0] is None                         # refunds / support count as relevant
    assert rows["play-r4"][2].startswith("[PRO_NAME] did a great facial, I asked for [PRO_NAME] again and my sister [NAME]")
    assert usage.llm_calls == 6 and usage.input_tokens == 720
    # incremental: nothing pending now; stage 1 re-run keeps the LLM verdicts and name redaction
    assert pp.pending_stage2(con, cfg).empty
    pp.stage1(con, cfg, reprocess=True)
    assert con.execute("SELECT drop_reason FROM items WHERE item_id='youtube-r1'").fetchone()[0] == "irrelevant"
    assert "[PRO_NAME]" in con.execute("SELECT text_clean FROM items WHERE item_id='play-r4'").fetchone()[0]
    # a new import is the only thing checked next time
    add(con, cfg, [("r7", "reddit", "How do you all find a reliable electrician in Gurgaon these days", False, "non_brand", 0)])
    pp.stage1(con, cfg)
    assert list(pp.pending_stage2(con, cfg)["item_id"]) == ["reddit-r7"]


def test_decide_rules():
    r = pp.RelevanceResult(**{**OK, "country_context": "other_country", "country_evidence": "AED 300"})
    assert pp.decide(r, "paid AED 300 for cleaning", None) == "non_india"
    assert pp.decide(r, "paid 300 for cleaning", None) is None
    assert pp.decide(pp.RelevanceResult(**{**OK, "relevant": False}), "x", None) == "irrelevant"


def test_pilot_sample_strata_and_hinglish(cfg):
    rows = []
    for i in range(300):
        for src, qs in [("play", None), ("appstore", None), ("youtube", "brand"), ("youtube", "non_brand")]:
            rows.append({"item_id": f"{src}{qs}{i}", "source": src, "query_set": qs,
                         "sample_method": "most_helpful" if (src == "appstore" and i % 10 == 0) else "most_recent",
                         "lang_detected": "hinglish" if i % 7 == 0 else "en", "title": None, "text_clean": "t",
                         "created_at": NOW})
    pool = pd.DataFrame(rows)
    pick = pp.pilot_sample(pool, cfg)
    assert len(pick) == 200
    by = pick.apply(pp.stratum, axis=1).value_counts().to_dict()
    assert by == {"play": 70, "appstore": 40, "youtube_brand": 45, "youtube_non_brand": 45}
    assert (pick["lang_detected"] == "hinglish").sum() >= 45
    assert (pick[pick["source"] == "appstore"]["sample_method"] == "most_helpful").sum() >= 10
    assert pp.pilot_sample(pool, cfg)["item_id"].tolist() == pick["item_id"].tolist()  # deterministic


def test_v2_thread_title_recheck_history_and_names_kept(con, cfg):
    from engine.collectors.base import stable_id
    post = Item(item_id=stable_id("reddit", "https://r.test/t"), source="reddit", source_type="customer_voice",
                collected_at=NOW, created_at=NOW, text_raw="Has anyone used Urban Company for bathroom cleaning lately?",
                title="Urban Company bathroom cleaning experiences", is_short=False, label_eligible=True)
    reply = Item(item_id=stable_id("reddit", "https://r.test/t/c"), source="reddit", source_type="customer_voice",
                 collected_at=NOW, created_at=NOW, text_raw="UC is a scam especially in my case, Rahul never came",
                 parent_id=post.item_id, is_short=False, label_eligible=True)
    save(con, CollectResult(source="reddit", method="t", items=[post, reply]), cfg)
    pp.stage1(con, cfg)
    v1 = cfg.model_copy(deep=True)
    v1.preprocess["relevance_prompt_version"] = "relevance-v1"
    prov1 = ScriptedProvider({"scam": {**OK, "relevant": False, "speaker": "other",
                                       "person_names": [{"name": "Rahul", "role": "service_professional"}]}})
    pp.stage2(con, v1, pp.pending_stage2(con, v1), provider=prov1, env=ENV, workers=1)
    assert "[PRO_NAME]" in con.execute("SELECT text_clean FROM items WHERE item_id=?", [reply.item_id]).fetchone()[0]

    v2 = cfg.model_copy(deep=True)
    v2.preprocess["relevance_prompt_version"] = "relevance-v2"
    seen = []

    class Spy(ScriptedProvider):
        def generate(self, **kw):
            seen.append(kw["user"])
            return super().generate(**kw)

    pool = pp.pending_stage2(con, v2, recheck_version="relevance-v1")
    assert set(pool["item_id"]) == {post.item_id, reply.item_id}          # includes the v1-dropped reply
    pp.stage2(con, v2, pool, provider=Spy({"scam": {**OK, "speaker": "customer"}}), env=ENV, workers=1)
    assert any("Thread title (this item is a reply in that thread): Urban Company bathroom" in u for u in seen)
    row = con.execute("SELECT drop_reason, speaker, text_clean, person_names_json FROM items WHERE item_id=?",
                      [reply.item_id]).fetchone()
    assert row[0] is None and row[1] == "customer"
    assert "[PRO_NAME]" in row[2] and "Rahul" in row[3]                  # v1 names survive the v2 re-run
    hist = con.execute("SELECT relevance_version, drop_reason FROM relevance_history WHERE item_id=? ORDER BY 1",
                       [reply.item_id]).fetchall()
    assert hist == [("relevance-v1", "irrelevant"), ("relevance-v2", None)]
    assert pp.pending_stage2(con, v2, recheck_version="relevance-v1").empty


@pytest.mark.parametrize("text, diy_in, speaker_in, diy_out, speaker_out", [
    ("I cleaned the AC filter myself", True, "other", True, "customer"),          # DIY forces customer
    ("We booked toilet cleaning and he came late", True, "other", False, "other"),  # booking clears DIY
    ("The professional came and fixed it", True, "customer", False, "customer"),
    ("UC sent someone new", True, "customer", False, "customer"),
    ("Nice video", False, "other", False, "other"),                               # untouched
])
def test_v4_code_rules(text, diy_in, speaker_in, diy_out, speaker_out):
    r = pp.RelevanceResult(**{**OK, "is_diy": diy_in, "speaker": speaker_in})
    out = pp.apply_code_rules(r, text, "relevance-v4")
    assert (out.is_diy, out.speaker) == (diy_out, speaker_out)
    assert pp.apply_code_rules(r, text, "relevance-v3") == r   # earlier versions are not rewritten
