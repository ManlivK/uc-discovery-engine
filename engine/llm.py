"""Provider-agnostic LLM adapter (Anthropic / OpenAI) with response caching, Pydantic validation,
invalid-JSON retry, and token/cost accounting.

Model names come ONLY from env vars LLM_MODEL_FAST / LLM_MODEL_SMART.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
import uuid
import warnings
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable, Literal, Protocol, TypeVar

import duckdb
from pydantic import BaseModel, ValidationError

from engine.config import AppConfig, EnvSettings, get_config, get_env

Tier = Literal["fast", "smart"]
T = TypeVar("T", bound=BaseModel)


def _utc_naive() -> datetime:
    """Naive UTC: DuckDB would otherwise convert tz-aware values to the session time zone (IST on this machine)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class LLMError(RuntimeError):
    pass


class LLMConfigError(LLMError):
    pass


class BudgetExceededError(LLMError):
    """The budget guard refused a call (spend limit would be exceeded, or the model has no configured price)."""


class LargePromptWarning(UserWarning):
    """A single prompt exceeded llm.warn_prompt_tokens (Haiku 5.5 bills 5x above 100K)."""


class LLMValidationError(LLMError):
    """Model output failed JSON/schema validation after all retries."""


# ----------------------------------------------------------------------------- providers


@dataclass
class ProviderResponse:
    text: str
    input_tokens: int = 0          # uncached input only (Anthropic: total prompt = input + cache_write + cache_read)
    output_tokens: int = 0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0
    stop_reason: str | None = None


class Provider(Protocol):
    name: str

    def generate(
        self, *, model: str, system: str, user: str, max_tokens: int, temperature: float | None,
        cache_system: bool = False,
    ) -> ProviderResponse: ...


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, api_key: str | None) -> None:
        import anthropic

        # With api_key=None the SDK resolves credentials from the environment itself.
        self._client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()

    def generate(
        self, *, model: str, system: str, user: str, max_tokens: int, temperature: float | None,
        cache_system: bool = False,
    ) -> ProviderResponse:
        kwargs: dict = {}
        if temperature is not None:  # current Claude models reject sampling params; only send if configured
            kwargs["temperature"] = temperature
        # Prompt caching: one explicit breakpoint at the end of the static system prompt (shared prefix, varying
        # user suffix). Prefixes below the model's minimum silently don't cache; usage fields are the ground truth.
        system_param = ([{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}]
                        if cache_system else system)
        resp = self._client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=system_param,
            messages=[{"role": "user", "content": user}],
            **kwargs,
        )
        if resp.stop_reason == "refusal":
            raise LLMError(f"Model refused the request (category={getattr(resp.stop_details, 'category', None)})")
        text = "".join(b.text for b in resp.content if b.type == "text")
        u = resp.usage
        return ProviderResponse(
            text, u.input_tokens, u.output_tokens,
            cache_write_tokens=getattr(u, "cache_creation_input_tokens", 0) or 0,
            cache_read_tokens=getattr(u, "cache_read_input_tokens", 0) or 0,
            stop_reason=resp.stop_reason,
        )


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: str | None) -> None:
        import openai

        self._client = openai.OpenAI(api_key=api_key) if api_key else openai.OpenAI()

    def generate(
        self, *, model: str, system: str, user: str, max_tokens: int, temperature: float | None,
        cache_system: bool = False,  # OpenAI caches long prefixes automatically; nothing to send
    ) -> ProviderResponse:
        kwargs: dict = {}
        if temperature is not None:
            kwargs["temperature"] = temperature
        resp = self._client.chat.completions.create(
            model=model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format={"type": "json_object"},
            max_completion_tokens=max_tokens,
            **kwargs,
        )
        text = resp.choices[0].message.content or ""
        usage = resp.usage
        return ProviderResponse(text, getattr(usage, "prompt_tokens", 0), getattr(usage, "completion_tokens", 0))


def make_provider(env: EnvSettings) -> Provider:
    provider = (env.llm_provider or "").strip().lower()
    if provider == "anthropic":
        return AnthropicProvider(env.anthropic_api_key)
    if provider == "openai":
        return OpenAIProvider(env.openai_api_key)
    raise LLMConfigError("LLM_PROVIDER must be set to 'anthropic' or 'openai' in .env")


# ----------------------------------------------------------------------------- helpers


def cache_key(model: str, task: str, prompt_version: str, text: str) -> str:
    """hash(model + prompt_version + item_text); `task` added so different prompts never collide."""
    payload = "\x1f".join([model, task, prompt_version, text])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE)


def extract_json(text: str) -> str:
    """Strip code fences / prose around the outermost JSON object."""
    s = _FENCE_RE.sub("", text.strip())
    start, end = s.find("{"), s.rfind("}")
    if start == -1 or end == -1 or end < start:
        raise ValueError("no JSON object found in model output")
    return s[start : end + 1]


def parse_model_output(text: str, schema: type[T]) -> T:
    return schema.model_validate(json.loads(extract_json(text)))


@dataclass
class UsageStats:
    llm_calls: int = 0
    cache_hits: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float | None = 0.0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0
    unpriced_models: set[str] = field(default_factory=set)
    large_prompts: list[str] = field(default_factory=list)  # "task: N tokens" for prompts over the warn threshold

    def add_cost(self, cfg: AppConfig, model: str, in_tok: int, out_tok: int,
                 cache_write: int = 0, cache_read: int = 0) -> None:
        price = cfg.llm.prices_per_million_tokens.get(model)
        if (price is None or price.input is None or price.output is None
                or (cache_read and price.cache_read is None)):
            self.unpriced_models.add(model)
            self.cost_usd = None  # unknown once any call is unpriced
            return
        if self.cost_usd is not None:
            self.cost_usd += (in_tok * price.input + out_tok * price.output
                              + cache_write * price.input * price.cache_write_multiplier
                              + cache_read * (price.cache_read or 0)) / 1_000_000


# ----------------------------------------------------------------------------- budget guard


class BudgetGuard:
    """Process-wide spend guard shared by every LLMClient (thread-safe).

    spend = SUM(runs.cost_usd since budget.count_spend_since), read once per process
          + cost of every call made by this process (added after each call)
    A call is refused when spend + a worst-case estimate of the call would exceed the limit. An extra, lower limit can
    be set for one run (e.g. Milestone 4 labelling) with `run_limit()`.
    """

    _lock = __import__("threading").Lock()
    enabled: bool = True          # tests switch this off for fake providers (tests/conftest.py)
    _base: float | None = None
    _process_spend: float = 0.0
    _run_limit: float | None = None
    _run_spend: float = 0.0

    @classmethod
    def reset(cls) -> None:
        with cls._lock:
            cls._base, cls._process_spend, cls._run_limit, cls._run_spend = None, 0.0, None, 0.0

    @classmethod
    def run_limit(cls, limit: float | None) -> None:
        with cls._lock:
            cls._run_limit, cls._run_spend = limit, 0.0

    @classmethod
    def _base_spend(cls, con: duckdb.DuckDBPyConnection, cfg: AppConfig) -> float:
        if cls._base is None:
            since = cfg.budget.count_spend_since
            q = "SELECT COALESCE(SUM(cost_usd), 0) FROM runs" + (" WHERE started_at >= CAST(? AS TIMESTAMP)" if since else "")
            cls._base = float(con.execute(q, [since] if since else []).fetchone()[0])
        return cls._base

    @classmethod
    def spent(cls, con: duckdb.DuckDBPyConnection, cfg: AppConfig) -> float:
        with cls._lock:
            return cls._base_spend(con, cfg) + cls._process_spend

    @classmethod
    def check(cls, con, cfg: AppConfig, model: str, est_input_tokens: int, max_tokens: int) -> None:
        limit = cfg.budget.project_limit_usd
        if not cls.enabled or (limit is None and cls._run_limit is None):
            return
        price = cfg.llm.prices_per_million_tokens.get(model)
        if price is None or price.input is None or price.output is None:
            raise BudgetExceededError(f"budget guard: no price configured for {model}; refusing the call")
        worst = (est_input_tokens * price.input * price.cache_write_multiplier + max_tokens * price.output) / 1e6
        with cls._lock:
            total = cls._base_spend(con, cfg) + cls._process_spend
            if limit is not None and total + worst > limit:
                raise BudgetExceededError(
                    f"budget guard: spend ${total:.4f} + this call (up to ${worst:.4f}) would exceed the project "
                    f"limit ${limit:.2f}")
            if cls._run_limit is not None and cls._run_spend + worst > cls._run_limit:
                raise BudgetExceededError(
                    f"budget guard: run spend ${cls._run_spend:.4f} + this call (up to ${worst:.4f}) would exceed "
                    f"the run limit ${cls._run_limit:.2f}")

    @classmethod
    def add(cls, cost: float | None) -> None:
        if cost:
            with cls._lock:
                cls._process_spend += cost
                cls._run_spend += cost


def call_cost(cfg: AppConfig, model: str, resp: "ProviderResponse") -> float | None:
    price = cfg.llm.prices_per_million_tokens.get(model)
    if price is None or price.input is None or price.output is None:
        return None
    return (resp.input_tokens * price.input + resp.output_tokens * price.output
            + resp.cache_write_tokens * price.input * price.cache_write_multiplier
            + resp.cache_read_tokens * (price.cache_read or 0)) / 1_000_000


# ----------------------------------------------------------------------------- client


class LLMClient:
    """complete_json(): cached, validated, retried structured call."""

    def __init__(
        self,
        con: duckdb.DuckDBPyConnection,
        provider: Provider | None = None,
        env: EnvSettings | None = None,
        config: AppConfig | None = None,
    ) -> None:
        self.con = con
        self.env = env or get_env()
        self.cfg = config or get_config()
        self._provider = provider
        self.stats = UsageStats()

    @property
    def provider(self) -> Provider:
        if self._provider is None:
            self._provider = make_provider(self.env)
        return self._provider

    def model_for(self, tier: Tier) -> str:
        model = self.env.llm_model_fast if tier == "fast" else self.env.llm_model_smart
        if not model:
            raise LLMConfigError(f"LLM_MODEL_{tier.upper()} is not set in .env")
        return model

    # -- cache
    def _cache_get(self, key: str) -> str | None:
        row = self.con.execute("SELECT response_text FROM llm_cache WHERE cache_key = ?", [key]).fetchone()
        return row[0] if row else None

    def _cache_put(self, key: str, model: str, task: str, pv: str, resp: ProviderResponse) -> None:
        self.con.execute(
            "INSERT OR REPLACE INTO llm_cache VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [key, model, task, pv, resp.text, resp.input_tokens, resp.output_tokens, _utc_naive()],
        )

    # -- main entry point
    def complete_json(
        self,
        *,
        schema: type[T],
        system: str,
        user: str,
        task: str,
        prompt_version: str,
        cache_text: str | None = None,
        tier: Tier = "fast",
        temperature: float | None = None,
        use_cache: bool = True,
        model: str | None = None,
        max_tokens: int | None = None,
        cache_system: bool = False,
        validate: Callable[[T], str | None] | None = None,
    ) -> T:
        """Call the model, validate the JSON against `schema`, retry on invalid output.

        cache_text: the item text used for the cache key (defaults to the full user prompt).
        temperature: None uses config `llm.classification_temperature` (which may itself be None = don't send).
        """
        model = model or self.model_for(tier)
        key = cache_key(model, task, prompt_version, cache_text if cache_text is not None else user)
        if use_cache and (cached := self._cache_get(key)) is not None:
            try:
                result = parse_model_output(cached, schema)
                self.stats.cache_hits += 1
                return result
            except (ValueError, ValidationError):
                pass  # stale/invalid cache entry (e.g. schema changed) -> recompute

        temp = temperature if temperature is not None else self.cfg.llm.classification_temperature
        retries = self.cfg.llm.max_retries_invalid_json
        prompt, last_err = user, ""
        for attempt in range(retries + 1):
            gen_kwargs = {"cache_system": True} if cache_system else {}
            BudgetGuard.check(self.con, self.cfg, model, (len(system) + len(prompt)) // 3,
                              max_tokens or self.cfg.llm.max_output_tokens)
            resp = self.provider.generate(
                model=model, system=system, user=prompt,
                max_tokens=max_tokens or self.cfg.llm.max_output_tokens, temperature=temp, **gen_kwargs,
            )
            self.stats.llm_calls += 1
            self.stats.input_tokens += resp.input_tokens
            self.stats.output_tokens += resp.output_tokens
            self.stats.cache_write_tokens += resp.cache_write_tokens
            self.stats.cache_read_tokens += resp.cache_read_tokens
            self.stats.add_cost(self.cfg, model, resp.input_tokens, resp.output_tokens,
                                resp.cache_write_tokens, resp.cache_read_tokens)
            BudgetGuard.add(call_cost(self.cfg, model, resp))
            if resp.input_tokens > self.cfg.llm.warn_prompt_tokens:
                msg = f"{task}: prompt of {resp.input_tokens} input tokens exceeds {self.cfg.llm.warn_prompt_tokens}"
                self.stats.large_prompts.append(msg)
                warnings.warn(msg, LargePromptWarning, stacklevel=2)
            try:
                result = parse_model_output(resp.text, schema)
                problem = validate(result) if validate else None
                if problem:
                    raise ValueError(problem)
            except (ValueError, ValidationError) as e:
                last_err = str(e)[:1000]
                prompt = (
                    f"{user}\n\nYour previous reply was not valid JSON for the required schema.\n"
                    f"Error: {last_err}\nReturn ONLY a corrected JSON object."
                )
                continue
            if use_cache:   # use_cache=False neither reads nor writes the cache (visitor text is never stored)
                self._cache_put(key, model, task, prompt_version, resp)
            return result
        raise LLMValidationError(f"{task}: invalid output after {retries + 1} attempts: {last_err}")


# ----------------------------------------------------------------------------- run logging


class RunLogger:
    """Context manager that records a pipeline stage in the `runs` table, including LLM usage."""

    def __init__(self, con: duckdb.DuckDBPyConnection, stage: str, client: LLMClient | None = None) -> None:
        self.con, self.stage, self.client = con, stage, client
        self.run_id = uuid.uuid4().hex
        self.counts: dict[str, int] = {}
        self.notes: str | None = None
        self._t0 = 0.0

    def __enter__(self) -> "RunLogger":
        self._t0 = time.time()
        self.con.execute(
            "INSERT INTO runs (run_id, stage, started_at, status) VALUES (?, ?, ?, 'running')",
            [self.run_id, self.stage, _utc_naive()],
        )
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        s = self.client.stats if self.client else UsageStats()
        notes = self.notes
        if s.unpriced_models:
            notes = ((notes + "; ") if notes else "") + f"no price configured for: {sorted(s.unpriced_models)}"
        if s.large_prompts:
            notes = ((notes + "; ") if notes else "") + f"WARNING large prompts ({len(s.large_prompts)}): {s.large_prompts[:5]}"
        self.con.execute(
            """UPDATE runs SET finished_at = ?, status = ?, llm_calls = ?, cache_hits = ?,
                   input_tokens = ?, output_tokens = ?, cost_usd = ?, counts_json = ?, notes = ?
               WHERE run_id = ?""",
            [
                _utc_naive(), "failed" if exc_type else "ok", s.llm_calls, s.cache_hits,
                s.input_tokens, s.output_tokens, s.cost_usd, json.dumps(self.counts), notes, self.run_id,
            ],
        )
