"""Shared collector machinery: unified item record, stable ids, author hashing, rate limiting,
raw-response cache, idempotent insertion and the collection ledger."""

from __future__ import annotations

import hashlib
import json
import re
import time
import uuid
from collections import defaultdict
from dataclasses import asdict, dataclass, field, fields
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable

import duckdb
import pandas as pd

from engine.config import AppConfig, EnvSettings

BRAND_RE = re.compile(r"\burban\s*company\b|\burban\s*clap\b|\burbanclap\b|\burbancompany\b|\bUC\s+app\b", re.I)


class CollectorError(RuntimeError):
    pass


# ----------------------------------------------------------------------------- record


@dataclass
class Item:
    item_id: str
    source: str
    source_type: str
    collected_at: datetime
    text_raw: str
    created_at: datetime | None = None
    url: str | None = None
    author_hash: str | None = None
    rating: float | None = None
    helpful_count: int | None = None
    app_version: str | None = None
    title: str | None = None
    text_clean: str | None = None       # filled by Milestone 3 (PII redaction)
    language: str | None = None
    parent_id: str | None = None
    period: str = "current"
    query_used: str | None = None
    brand_mentioned: bool | None = None
    city_hint: str | None = None
    site: str | None = None
    query_set: str | None = None
    is_short: bool | None = None
    label_eligible: bool | None = None
    sample_method: str | None = None    # how the item was chosen, e.g. random_within_month, most_recent, most_helpful
    age_band: str | None = None         # 0-12m | 12-24m | 24-36m | 36m+, age at collection (set by save())


ITEM_COLUMNS = [f.name for f in fields(Item)]


# ----------------------------------------------------------------------------- helpers


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def to_naive_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is not None:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


def stable_id(source: str, native_id: str) -> str:
    return hashlib.sha256(f"{source}\x1f{native_id}".encode("utf-8")).hexdigest()[:32]


def author_hash(env: EnvSettings, source: str, author: str | None) -> str | None:
    """Salted hash used only for de-duplication. The raw author string is never stored."""
    if not author:
        return None
    if not env.author_hash_salt:
        raise CollectorError("AUTHOR_HASH_SALT is not set in .env; refusing to collect authored content.")
    return hashlib.sha256(f"{env.author_hash_salt}\x1f{source}\x1f{author}".encode("utf-8")).hexdigest()[:24]


def word_count(text: str | None) -> int:
    return len(text.split()) if text else 0


def is_short(text: str | None, cfg: AppConfig) -> bool:
    return word_count(text) <= int(cfg.preprocess.get("short_review_max_words", 7))


def brand_mentioned(*texts: str | None) -> bool:
    return any(t and BRAND_RE.search(t) for t in texts)


def window_start(cfg: AppConfig, window_key: str, now: datetime | None = None) -> datetime:
    months = int(cfg.time_windows_months[window_key])
    now = now or utcnow()
    return now - timedelta(days=round(months * 30.4375))


def age_band_labels(bands: list[int]) -> list[str]:
    edges = [0, *bands]
    return [f"{a}-{b}m" for a, b in zip(edges, edges[1:])] + [f"{bands[-1]}m+"]


def age_band(created: datetime | None, reference: datetime, bands: list[int]) -> str | None:
    """Age of an item at collection time, bucketed by `bands` (months), e.g. [12, 24, 36]."""
    if created is None:
        return None
    months = (reference - created).days / 30.4375
    labels = age_band_labels(bands)
    for upper, label in zip(bands, labels):
        if months < upper:
            return label
    return labels[-1]


def month_key(dt: datetime) -> str:
    return dt.strftime("%Y-%m")


def deterministic_rank(native_id: str, seed: int) -> str:
    """Pseudo-random but reproducible order: re-runs sample the same reviews."""
    return hashlib.sha256(f"{seed}\x1f{native_id}".encode("utf-8")).hexdigest()


def allocate_even(capacity: dict[str, int], total: int) -> dict[str, int]:
    """Spread `total` across months as evenly as possible, never exceeding a month's capacity
    (water-filling: leftover quota from thin months is redistributed to the others)."""
    alloc = {k: 0 for k in capacity}
    remaining = min(total, sum(capacity.values()))
    open_keys = sorted(k for k, c in capacity.items() if c > 0)
    while remaining > 0 and open_keys:
        share, extra = divmod(remaining, len(open_keys))
        next_open = []
        for i, k in enumerate(open_keys):
            want = share + (1 if i < extra else 0)
            give = min(want, capacity[k] - alloc[k])
            alloc[k] += give
            remaining -= give
            if alloc[k] < capacity[k]:
                next_open.append(k)
        open_keys = next_open
    return alloc


def sample_evenly_by_month(
    records: list[dict], total: int, seed: int, *, date_key: str = "at", id_key: str = "reviewId"
) -> tuple[list[dict], dict[str, dict[str, int]]]:
    """Choose up to `total` records evenly across months, randomly (deterministically) within each month."""
    by_month: dict[str, list[dict]] = defaultdict(list)
    for r in records:
        by_month[month_key(r[date_key])].append(r)
    alloc = allocate_even({m: len(v) for m, v in by_month.items()}, total)
    chosen: list[dict] = []
    per_month: dict[str, dict[str, int]] = {}
    for m in sorted(by_month):
        pool = sorted(by_month[m], key=lambda r: deterministic_rank(str(r[id_key]), seed))
        chosen.extend(pool[: alloc[m]])
        per_month[m] = {"available": len(pool), "sampled": alloc[m]}
    return chosen, per_month


# ----------------------------------------------------------------------------- IO


class RateLimiter:
    def __init__(self, min_interval: float, sleep: Callable[[float], None] = time.sleep) -> None:
        self.min_interval, self._sleep, self._last = min_interval, sleep, 0.0

    def wait(self) -> None:
        delta = time.monotonic() - self._last
        if delta < self.min_interval:
            self._sleep(self.min_interval - delta)
        self._last = time.monotonic()


class RawCache:
    """data/raw/{source}/{YYYY-MM-DD}/{name}.json — reused within the same day so re-runs are free."""

    def __init__(self, root: Path, source: str, day: date | None = None) -> None:
        self.dir = root / source / (day or date.today()).isoformat()

    def path(self, name: str) -> Path:
        safe = re.sub(r"[^A-Za-z0-9_.-]+", "_", name)[:120]
        return self.dir / f"{safe}.json"

    def get(self, name: str) -> Any | None:
        p = self.path(name)
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    def put(self, name: str, data: Any) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        self.path(name).write_text(json.dumps(data, ensure_ascii=False, default=str), encoding="utf-8")


def request_cache_name(prefix: str, params: dict[str, Any]) -> str:
    """Stable cache filename from request params (secrets must be excluded by the caller)."""
    digest = hashlib.sha256(json.dumps(params, sort_keys=True).encode()).hexdigest()[:16]
    return f"{prefix}_{digest}"


# ----------------------------------------------------------------------------- storage + ledger


@dataclass
class CollectResult:
    source: str
    method: str
    window_start: datetime | None = None
    fetched: int = 0
    short_count: int | None = None
    substantive_count: int | None = None
    rejected: int = 0
    items: list[Item] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)
    # filled by save()
    inserted: int = 0
    already_present: int = 0
    run_id: str = field(default_factory=lambda: uuid.uuid4().hex)

    @property
    def historical(self) -> int:
        return sum(1 for i in self.items if i.period == "historical")


def insert_items(con: duckdb.DuckDBPyConnection, items: Iterable[Item]) -> tuple[int, int]:
    """Idempotent insert: existing item_ids are left untouched. Returns (inserted, already_present)."""
    rows = [asdict(i) for i in items]
    if not rows:
        return 0, 0
    new_items_df = pd.DataFrame(rows, columns=ITEM_COLUMNS).drop_duplicates("item_id")  # noqa: F841 (DuckDB scan)
    df = new_items_df
    before = con.execute("SELECT COUNT(*) FROM items").fetchall()[0][0]
    cols = ", ".join(ITEM_COLUMNS)
    con.execute(f"INSERT OR IGNORE INTO items ({cols}) SELECT {cols} FROM new_items_df").fetchall()
    inserted = con.execute("SELECT COUNT(*) FROM items").fetchall()[0][0] - before
    return inserted, len(df) - inserted


def save(con: duckdb.DuckDBPyConnection, result: CollectResult, cfg: AppConfig | None = None) -> CollectResult:
    if cfg is None:
        from engine.config import get_config
        cfg = get_config()
    bands = list(cfg.age_bands_months)
    for i in result.items:
        if i.age_band is None:
            i.age_band = age_band(i.created_at, i.collected_at, bands)
    counts: dict[str, int] = {}
    for i in result.items:
        counts[i.age_band or "unknown"] = counts.get(i.age_band or "unknown", 0) + 1
    result.details.setdefault("age_bands", {k: counts[k] for k in sorted(counts)})
    result.inserted, result.already_present = insert_items(con, result.items)
    dates = [i.created_at for i in result.items if i.created_at]
    con.execute(
        "INSERT INTO collection_log VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        [
            result.run_id, result.source, result.method, utcnow(), result.window_start,
            min(dates) if dates else None, max(dates) if dates else None,
            result.fetched, result.short_count, result.substantive_count, len(result.items),
            result.inserted, result.already_present, result.historical, result.rejected,
            json.dumps(result.details, default=str),
        ],
    )
    return result


def set_source_meta(con: duckdb.DuckDBPyConnection, source: str, key: str, value: Any) -> None:
    con.execute(
        "INSERT OR REPLACE INTO source_meta VALUES (?, ?, ?, ?)",
        [source, key, json.dumps(value, default=str), utcnow()],
    )

