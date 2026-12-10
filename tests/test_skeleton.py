"""Milestone 1 tests: config, schema, LLM adapter (fake provider — no network, no keys)."""

from __future__ import annotations

import pytest
from pydantic import BaseModel

from engine import db
from engine.config import EnvSettings, ModelPrice, load_config
from engine.llm import (
    LLMClient,
    LargePromptWarning,
    LLMConfigError,
    LLMValidationError,
    ProviderResponse,
    RunLogger,
    cache_key,
    extract_json,
)


class Sentiment(BaseModel):
    valence: str
    confidence: float


class FakeProvider:
    name = "fake"

    def __init__(self, replies: list[str]) -> None:
        self.replies = list(replies)
        self.calls = 0
        self.last_temperature: float | None = "unset"  # type: ignore[assignment]

    def generate(self, *, model, system, user, max_tokens, temperature):
        self.calls += 1
        self.last_temperature = temperature
        return ProviderResponse(self.replies.pop(0), input_tokens=100, output_tokens=20)


@pytest.fixture
def con():
    c = db.connect(":memory:")
    db.init_db(c)
    yield c
    c.close()


@pytest.fixture
def env():
    return EnvSettings(llm_provider="fake", llm_model_fast="test-fast", llm_model_smart="test-smart")


@pytest.fixture
def cfg():
    return load_config()


GOOD = '{"valence": "positive", "confidence": 0.9}'


# ---------------------------------------------------------------- config


def test_config_loads_with_placeholders(cfg):
    assert cfg.metric["repeat_window_days"] == 90
    assert cfg.time_windows_months["reddit_non_brand"] == 36
    assert cfg.sources["play"]["package_id"] == "com.urbanclap.urbanclap"  # owner-confirmed
    assert str(cfg.sources["appstore"]["app_id"]) == "1032480595"
    assert cfg.sources["play"]["country"] == cfg.sources["appstore"]["country"] == "in"  # India only
    prices = cfg.llm.prices_per_million_tokens  # owner-supplied 2026-12-02
    assert prices["claude-haiku-5-5"].input == 0.10 and prices["claude-haiku-5-5"].output == 0.50
    assert prices["claude-sonnet-5-5"].input == 2.00 and prices["claude-sonnet-5-5"].output == 10.00
    assert cfg.llm.warn_prompt_tokens == 50000
    for k in ("reddit_brand", "reddit_non_brand", "youtube", "complaint_sites"):
        assert cfg.time_windows_months[k] == 36
    assert cfg.time_windows_months["app_reviews"] == 12
    assert cfg.public_mode.visitor_llm_calls_per_session == 20


def test_env_settings_repr_hides_secrets():
    e = EnvSettings(anthropic_api_key="sk-secret-value", llm_provider="anthropic")
    assert "sk-secret-value" not in repr(e)
    assert e.configured()["anthropic_api_key"] is True
    assert e.configured()["openai_api_key"] is False


# ---------------------------------------------------------------- schema


def test_schema_creates_all_tables_idempotently(con):
    db.init_db(con)  # second call must not fail
    names = {n for n, _ in db.list_tables(con)}
    assert {"items", "labels", "themes", "item_themes", "golden_set", "human_labels",
            "corrections_log", "runs", "llm_cache"} <= names


def test_items_source_type_constraint(con):
    with pytest.raises(Exception):
        con.execute(
            "INSERT INTO items (item_id, source, source_type, collected_at) VALUES ('x', 'play', 'bogus', now())"
        )


# ---------------------------------------------------------------- llm adapter


def test_cache_key_is_deterministic_and_sensitive():
    k = cache_key("m", "label", "v1", "text")
    assert k == cache_key("m", "label", "v1", "text")
    assert k != cache_key("m2", "label", "v1", "text")
    assert k != cache_key("m", "label", "v2", "text")
    assert k != cache_key("m", "label", "v1", "text!")
    assert k != cache_key("m", "relevance", "v1", "text")


def test_extract_json_strips_fences():
    assert extract_json('```json\n{"a": 1}\n```') == '{"a": 1}'
    assert extract_json('Sure! {"a": 1} hope that helps') == '{"a": 1}'
    with pytest.raises(ValueError):
        extract_json("no json here")


def test_complete_json_caches_second_call(con, env, cfg):
    fake = FakeProvider([GOOD])
    client = LLMClient(con, provider=fake, env=env, config=cfg)
    kw = dict(schema=Sentiment, system="s", user="u", task="t", prompt_version="v1", cache_text="item text")
    r1 = client.complete_json(**kw)
    r2 = client.complete_json(**kw)
    assert r1 == r2 == Sentiment(valence="positive", confidence=0.9)
    assert fake.calls == 1
    assert client.stats.cache_hits == 1
    assert client.stats.llm_calls == 1


def test_cache_is_persisted_across_clients(con, env, cfg):
    kw = dict(schema=Sentiment, system="s", user="u", task="t", prompt_version="v1")
    LLMClient(con, provider=FakeProvider([GOOD]), env=env, config=cfg).complete_json(**kw)
    fake2 = FakeProvider([])
    LLMClient(con, provider=fake2, env=env, config=cfg).complete_json(**kw)
    assert fake2.calls == 0


def test_prompt_version_bump_invalidates_cache(con, env, cfg):
    fake = FakeProvider([GOOD, GOOD])
    client = LLMClient(con, provider=fake, env=env, config=cfg)
    base = dict(schema=Sentiment, system="s", user="u", task="t")
    client.complete_json(**base, prompt_version="v1")
    client.complete_json(**base, prompt_version="v2")
    assert fake.calls == 2


def test_retry_on_invalid_json_then_succeed(con, env, cfg):
    fake = FakeProvider(["not json", '{"valence": "x"}', GOOD])  # bad, schema-invalid, good
    client = LLMClient(con, provider=fake, env=env, config=cfg)
    r = client.complete_json(schema=Sentiment, system="s", user="u", task="t", prompt_version="v1")
    assert r.valence == "positive"
    assert fake.calls == 3


def test_retry_exhausted_raises_and_does_not_cache(con, env, cfg):
    fake = FakeProvider(["bad"] * 3)
    client = LLMClient(con, provider=fake, env=env, config=cfg)
    with pytest.raises(LLMValidationError):
        client.complete_json(schema=Sentiment, system="s", user="u", task="t", prompt_version="v1")
    assert con.execute("SELECT COUNT(*) FROM llm_cache").fetchone()[0] == 0


def test_temperature_not_sent_by_default(con, env, cfg):
    fake = FakeProvider([GOOD])
    LLMClient(con, provider=fake, env=env, config=cfg).complete_json(
        schema=Sentiment, system="s", user="u", task="t", prompt_version="v1"
    )
    assert fake.last_temperature is None


def test_missing_model_env_raises(con, cfg):
    client = LLMClient(con, provider=FakeProvider([GOOD]), env=EnvSettings(), config=cfg)
    with pytest.raises(LLMConfigError):
        client.complete_json(schema=Sentiment, system="s", user="u", task="t", prompt_version="v1")


def test_cost_unknown_without_prices_and_computed_with_prices(con, env, cfg):
    c1 = LLMClient(con, provider=FakeProvider([GOOD]), env=env, config=cfg)
    c1.complete_json(schema=Sentiment, system="s", user="a", task="t", prompt_version="v1")
    assert c1.stats.cost_usd is None and "test-fast" in c1.stats.unpriced_models

    priced = cfg.model_copy(deep=True)
    priced.llm.prices_per_million_tokens = {"test-fast": ModelPrice(input=1.0, output=10.0)}
    c2 = LLMClient(con, provider=FakeProvider([GOOD]), env=env, config=priced)
    c2.complete_json(schema=Sentiment, system="s", user="b", task="t", prompt_version="v1")
    assert c2.stats.cost_usd == pytest.approx((100 * 1.0 + 20 * 10.0) / 1_000_000)


def test_run_logger_records_usage(con, env, cfg):
    client = LLMClient(con, provider=FakeProvider([GOOD]), env=env, config=cfg)
    with RunLogger(con, "demo", client) as run:
        client.complete_json(schema=Sentiment, system="s", user="u", task="t", prompt_version="v1")
        run.counts["items"] = 1
    row = con.execute("SELECT stage, status, llm_calls, input_tokens, cost_usd, counts_json FROM runs").fetchone()
    assert row[:4] == ("demo", "ok", 1, 100)
    assert row[4] is None  # unpriced
    assert '"items": 1' in row[5]


def test_large_prompt_warning_logged(con, env, cfg):
    small = cfg.model_copy(deep=True)
    small.llm.warn_prompt_tokens = 50  # FakeProvider reports 100 input tokens
    client = LLMClient(con, provider=FakeProvider([GOOD]), env=env, config=small)
    with RunLogger(con, "big", client):
        with pytest.warns(LargePromptWarning):
            client.complete_json(schema=Sentiment, system="s", user="u", task="t", prompt_version="v1")
    notes = con.execute("SELECT notes FROM runs WHERE stage = 'big'").fetchone()[0]
    assert "WARNING large prompts" in notes
