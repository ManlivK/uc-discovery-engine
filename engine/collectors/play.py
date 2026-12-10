"""Google Play reviews (public) via google-play-scraper — India storefront only.

Rules (owner-approved, Milestone 2):
  * page newest-first per language until the review date passes the 12-month window OR the per-language
    fetch cap (30,000), whichever comes first; report the date range / months actually covered
  * split into short (< 8 words) and substantive; keep ALL short reviews (star/valence counts only, no LLM)
  * sample up to `limit` substantive reviews evenly by month, randomly (deterministic seed) within month
  * capture the app's public star histogram for Milestone 6 reweighting
"""

from __future__ import annotations

import time
from datetime import datetime
from typing import Any, Callable

import duckdb

from engine.collectors.base import (
    CollectorError, CollectResult, Item, RateLimiter, RawCache, author_hash, is_short, month_key,
    sample_evenly_by_month, save, set_source_meta, stable_id, utcnow, window_start,
)
from engine.config import AppConfig, EnvSettings

SOURCE = "play"
FetchFn = Callable[..., tuple[list[dict], Any]]


def _scraper() -> tuple[FetchFn, Callable[..., dict], Any]:
    import google_play_scraper as gps

    return gps.reviews, gps.app, gps.Sort.NEWEST


def _strip_pii(r: dict, env: EnvSettings) -> dict:
    """Raw cache never holds user names / avatars: replace with the salted hash."""
    out = {k: v for k, v in r.items() if k not in ("userName", "userImage")}
    out["author_hash"] = author_hash(env, SOURCE, r.get("userName"))
    return out


def fetch_language(
    *, package: str, lang: str, country: str, cutoff: datetime, cap: int, page_size: int,
    limiter: RateLimiter, fetch_fn: FetchFn, sort: Any, env: EnvSettings, max_retries: int = 3,
) -> dict:
    out: list[dict] = []
    token, reached_cutoff, exhausted, error = None, False, False, None
    while len(out) < cap:
        for attempt in range(max_retries):
            try:
                limiter.wait()
                batch, token = fetch_fn(
                    package, lang=lang, country=country, sort=sort,
                    count=min(page_size, cap - len(out)), continuation_token=token,
                )
                break
            except Exception as e:  # network hiccup: back off and retry
                error = f"{type(e).__name__}: {e}"
                time.sleep(2 ** attempt)
        else:
            break  # retries exhausted; keep partial result, reported in details
        if not batch:
            exhausted = True
            break
        for r in batch:
            if r["at"] < cutoff:
                reached_cutoff = True
                break
            out.append(_strip_pii(r, env))
            if len(out) >= cap:
                break
        if reached_cutoff:
            break
        if token is None or getattr(token, "token", "x") is None:
            exhausted = True  # no older reviews exist: the whole window is covered
            break
    return {
        "lang": lang, "reviews": out, "reached_window": reached_cutoff, "exhausted": exhausted,
        "cap_hit": len(out) >= cap and not reached_cutoff,
        "last_error": error,
    }


def collect(
    con: duckdb.DuckDBPyConnection, cfg: AppConfig, env: EnvSettings, *, limit: int | None = None,
    fetch_fn: FetchFn | None = None, app_fn: Callable[..., dict] | None = None, sort: Any = None,
    now: datetime | None = None,
) -> CollectResult:
    sc = cfg.sources["play"]
    package, country = sc.get("package_id"), sc.get("country", "in")
    if not package:
        raise CollectorError("sources.play.package_id is empty in config.yaml")
    if country != "in":
        raise CollectorError("Play collection is India-only: sources.play.country must be 'in'")
    if not env.author_hash_salt:
        raise CollectorError("AUTHOR_HASH_SALT is not set in .env")
    if fetch_fn is None or app_fn is None:
        f, a, s = _scraper()
        fetch_fn, app_fn, sort = fetch_fn or f, app_fn or a, sort or s

    now = now or utcnow()
    cutoff = window_start(cfg, "app_reviews", now)
    limit = limit or int(sc.get("limit", 5000))
    cap = int(sc.get("max_fetch_per_lang", 30000))
    limiter = RateLimiter(float(cfg.rate_limits.get("min_seconds_between_requests", 1.0)))
    cache = RawCache(cfg.resolve(cfg.paths.raw_dir), SOURCE)

    # --- app-level metadata incl. public star histogram (needed for M6 reweighting)
    meta = cache.get("app_details")
    if meta is None:
        limiter.wait()
        d = app_fn(package, lang="en", country=country)
        meta = {k: d.get(k) for k in ("histogram", "score", "ratings", "reviews", "version", "updated")}
        cache.put("app_details", meta)
    set_source_meta(con, SOURCE, "star_histogram", {"histogram_1_to_5": meta.get("histogram"), **meta})

    # --- page each language
    per_lang: list[dict] = []
    for lang in sc.get("langs", ["en"]):
        name = f"reviews_{lang}_newest_cap{cap}"
        cached = cache.get(name)
        if cached is None:
            res = fetch_language(
                package=package, lang=lang, country=country, cutoff=cutoff, cap=cap,
                page_size=int(sc.get("page_size", 200)), limiter=limiter, fetch_fn=fetch_fn, sort=sort, env=env,
            )
            cache.put(name, res)
        else:
            res = cached
            for r in res["reviews"]:
                r["at"] = datetime.fromisoformat(r["at"]) if isinstance(r["at"], str) else r["at"]
        per_lang.append(res)

    # --- cross-language de-duplication by reviewId
    seen: dict[str, dict] = {}
    for res in per_lang:
        for r in res["reviews"]:
            if r["reviewId"] not in seen:
                seen[r["reviewId"]] = {**r, "_lang": res["lang"]}
    reviews = list(seen.values())
    fetched_total = sum(len(r["reviews"]) for r in per_lang)

    short = [r for r in reviews if is_short(r.get("content"), cfg)]
    substantive = [r for r in reviews if not is_short(r.get("content"), cfg)]
    sampled, per_month = sample_evenly_by_month(substantive, limit, int(cfg.sampling.get("seed", 42)))
    for m in per_month:
        per_month[m]["short"] = 0
    for r in short:
        per_month.setdefault(month_key(r["at"]), {"available": 0, "sampled": 0, "short": 0})["short"] += 1

    collected_at = utcnow()

    def to_item(r: dict, short_flag: bool) -> Item:
        return Item(
            item_id=stable_id(SOURCE, r["reviewId"]), source=SOURCE, source_type="customer_voice",
            collected_at=collected_at, created_at=r["at"], text_raw=r.get("content") or "",
            author_hash=r.get("author_hash"), rating=float(r["score"]) if r.get("score") is not None else None,
            helpful_count=r.get("thumbsUpCount"), app_version=r.get("reviewCreatedVersion") or r.get("appVersion"),
            language=r["_lang"], period="current", brand_mentioned=True, site="google_play_in",
            is_short=short_flag, label_eligible=not short_flag,
            sample_method="all_short" if short_flag else "random_within_month",
        )

    items = [to_item(r, True) for r in short] + [to_item(r, False) for r in sampled]

    dates = [r["at"] for r in reviews]
    oldest, newest = (min(dates), max(dates)) if dates else (None, None)
    months_covered = round((newest - oldest).days / 30.4375, 1) if dates else 0.0
    details = {
        "window_months": cfg.time_windows_months["app_reviews"],
        "window_start": cutoff.date().isoformat(),
        "date_range_reached": [oldest.date().isoformat() if oldest else None, newest.date().isoformat() if newest else None],
        "months_covered": months_covered,
        "full_window_covered": all(res["reached_window"] or res.get("exhausted") for res in per_lang),
        "per_language": {
            res["lang"]: {"fetched": len(res["reviews"]), "reached_window": res["reached_window"],
                          "exhausted": res.get("exhausted"), "cap_hit": res["cap_hit"], "last_error": res["last_error"]}
            for res in per_lang
        },
        "cross_language_duplicates": fetched_total - len(reviews),
        "substantive_not_sampled": len(substantive) - len(sampled),
        "per_month": per_month,
        "star_histogram_1_to_5": meta.get("histogram"),
    }
    result = CollectResult(
        source=SOURCE, method="google-play-scraper (country=in)", window_start=cutoff,
        fetched=len(reviews), short_count=len(short), substantive_count=len(substantive),
        items=items, details=details,
    )
    return save(con, result, cfg)
