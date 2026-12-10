"""Budget guard: refuses calls that would push recorded + in-process spend over the limit."""

from __future__ import annotations

from datetime import datetime

import pytest
from pydantic import BaseModel

from engine import db
from engine.config import EnvSettings, ModelPrice, load_config
from engine.llm import BudgetExceededError, BudgetGuard, LLMClient, ProviderResponse


class Out(BaseModel):
    ok: bool


class Fake:
    name = "fake"

    def __init__(self):
        self.calls = 0

    def generate(self, *, model, system, user, max_tokens, temperature, cache_system=False):
        self.calls += 1
        return ProviderResponse('{"ok": true}', input_tokens=1000, output_tokens=1000)


@pytest.fixture
def setup():
    con = db.connect(":memory:")
    db.init_db(con)
    cfg = load_config().model_copy(deep=True)
    cfg.llm.prices_per_million_tokens = {"m": ModelPrice(input=1.0, output=10.0, cache_read=0.1)}
    cfg.budget.count_spend_since = "2026-12-01T00:00:00"
    BudgetGuard.enabled = True
    yield con, cfg
    con.close()


def _client(con, cfg, prov):
    return LLMClient(con, provider=prov, env=EnvSettings(llm_provider="fake", llm_model_fast="m"), config=cfg)


def _record_spend(con, usd, when):
    con.execute("INSERT INTO runs (run_id, stage, started_at, status, cost_usd) VALUES (?, 's', ?, 'ok', ?)",
                [f"r{usd}{when}", when, usd])


def test_guard_counts_only_spend_since_cutoff_and_refuses(setup):
    con, cfg = setup
    _record_spend(con, 100.0, datetime(2026, 11, 1))     # before the cutoff: ignored
    _record_spend(con, 0.995, datetime(2026, 12, 2))     # counted
    cfg.budget.project_limit_usd = 1.0
    prov = Fake()
    c = _client(con, cfg, prov)
    with pytest.raises(BudgetExceededError):               # 0.995 + worst case (~0.0004 + 0.02) > 1.0
        c.complete_json(schema=Out, system="s", user="u", task="t", prompt_version="v", max_tokens=2000)
    assert prov.calls == 0


def test_guard_allows_then_stops_on_process_spend(setup):
    con, cfg = setup
    cfg.budget.project_limit_usd = 0.05
    prov = Fake()
    c = _client(con, cfg, prov)
    n = 0
    with pytest.raises(BudgetExceededError):
        for i in range(100):                               # each call costs 0.011
            c.complete_json(schema=Out, system="s", user=f"u{i}", task="t", prompt_version="v", max_tokens=1000)
            n += 1
    assert 1 <= n <= 4 and BudgetGuard.spent(con, cfg) <= 0.05


def test_run_limit_and_unpriced_model(setup):
    con, cfg = setup
    cfg.budget.project_limit_usd = 100.0
    BudgetGuard.run_limit(0.011)   # first call: worst 0.001 fits; it costs 0.011, so the second cannot fit
    c = _client(con, cfg, Fake())
    c.complete_json(schema=Out, system="s", user="a", task="t", prompt_version="v", max_tokens=100)
    with pytest.raises(BudgetExceededError):
        c.complete_json(schema=Out, system="s", user="b", task="t", prompt_version="v", max_tokens=100)
    BudgetGuard.run_limit(None)
    with pytest.raises(BudgetExceededError):
        c.complete_json(schema=Out, system="s", user="c", task="t", prompt_version="v", model="unpriced-model")


def test_project_config_has_guard():
    cfg = load_config()
    assert cfg.budget.project_limit_usd == 6.50 and cfg.budget.labelling_limit_usd == 3.50
    assert cfg.public_mode.chat_model_tier == "fast"
    assert cfg.llm.prices_per_million_tokens["claude-sonnet-5-5"].cache_read == 0.20
