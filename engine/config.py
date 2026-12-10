"""Configuration loading: non-secret settings from config.yaml, secrets from environment (.env)."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = REPO_ROOT / "config.yaml"


class _Section(BaseModel):
    model_config = ConfigDict(extra="allow")


class Paths(_Section):
    duckdb: str = "data/engine.duckdb"
    raw_dir: str = "data/raw"
    processed_dir: str = "data/processed"
    exports_dir: str = "exports"


class ModelPrice(BaseModel):
    input: float | None = None
    output: float | None = None
    cache_read: float | None = None          # USD per 1M cache-read tokens
    cache_write_multiplier: float = 1.25     # x input price, 5-minute TTL


class LLMSettings(_Section):
    classification_temperature: float | None = None
    max_retries_invalid_json: int = 2
    max_output_tokens: int = 2048
    prices_per_million_tokens: dict[str, ModelPrice] = Field(default_factory=dict)
    warn_prompt_tokens: int = 50000  # log a warning for any single prompt above this


class PublicMode(_Section):
    visitor_llm_calls_per_session: int = 20
    chat_model_tier: str = "fast"
    max_spend_usd: float = 0.50          # app-side cap on visitor LLM spend (owner decision 2026-12-10)
    usage_db: str = "data/public_usage.duckdb"   # writable ledger + cache for visitor calls (no visitor text stored)
    snapshot_db: str = "data/app_snapshot.duckdb"  # the deployed app's own read-only copy (APP_SNAPSHOT=1)


class Budget(_Section):
    project_limit_usd: float | None = None
    count_spend_since: str | None = None      # ISO timestamp (UTC); spend before it is not counted
    labelling_limit_usd: float | None = None


class AppConfig(_Section):
    paths: Paths = Field(default_factory=Paths)
    metric: dict[str, Any] = Field(default_factory=dict)
    time_windows_months: dict[str, int] = Field(default_factory=dict)
    age_bands_months: list[int] = Field(default_factory=lambda: [12, 24, 36])
    historical: dict[str, Any] = Field(default_factory=dict)
    sources: dict[str, dict[str, Any]] = Field(default_factory=dict)
    rate_limits: dict[str, Any] = Field(default_factory=dict)
    manual_import: dict[str, Any] = Field(default_factory=dict)
    bias: dict[str, Any] = Field(default_factory=dict)
    preprocess: dict[str, Any] = Field(default_factory=dict)
    sampling: dict[str, Any] = Field(default_factory=dict)
    geography: dict[str, Any] = Field(default_factory=dict)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    public_mode: PublicMode = Field(default_factory=PublicMode)
    budget: Budget = Field(default_factory=Budget)

    def resolve(self, relative: str) -> Path:
        """Resolve a repo-relative path to an absolute path."""
        p = Path(relative)
        return p if p.is_absolute() else REPO_ROOT / p

    @property
    def duckdb_path(self) -> Path:
        return self.resolve(os.getenv("DUCKDB_PATH") or self.paths.duckdb)


class EnvSettings(BaseModel):
    """Secrets and model selection, read from environment only. Never logged."""

    llm_provider: str | None = None
    llm_model_fast: str | None = None
    llm_model_smart: str | None = None
    anthropic_api_key: str | None = Field(default=None, repr=False)
    openai_api_key: str | None = Field(default=None, repr=False)
    youtube_api_key: str | None = Field(default=None, repr=False)
    author_hash_salt: str | None = Field(default=None, repr=False)
    admin_password: str | None = Field(default=None, repr=False)

    def configured(self) -> dict[str, bool]:
        """Which settings are present — safe to display (no values)."""
        return {name: bool(getattr(self, name)) for name in type(self).model_fields}


def load_config(path: Path | str | None = None) -> AppConfig:
    cfg_path = Path(path) if path else DEFAULT_CONFIG_PATH
    data = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    return AppConfig.model_validate(data)


def load_env(dotenv_path: Path | str | None = None) -> EnvSettings:
    load_dotenv(dotenv_path or REPO_ROOT / ".env", override=False)
    values = {name: (os.getenv(name.upper()) or None) for name in EnvSettings.model_fields}
    return EnvSettings(**values)


@lru_cache(maxsize=1)
def get_config() -> AppConfig:
    return load_config()


@lru_cache(maxsize=1)
def get_env() -> EnvSettings:
    return load_env()
