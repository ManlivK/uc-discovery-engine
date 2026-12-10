"""Apple App Store reviews via Apple's public RSS JSON feed — India ("in") storefront only.

The RSS feed exposes at most 10 pages x 50 reviews and does NOT publish a star histogram; the public
iTunes lookup endpoint gives only the average rating and rating count, which we record as source_meta.

Two sort orders (owner decision 2026-12-02): `mostrecent` (sample_method=most_recent) and `mosthelpful`
(sample_method=most_helpful, NOT a random sample). A review present in both keeps the most_recent tag.
Reviews older than the 12-month window are kept and tagged period=historical.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

import duckdb
import requests

from engine.collectors.base import (
    CollectorError, CollectResult, Item, RateLimiter, RawCache, author_hash, is_short, save,
    set_source_meta, stable_id, to_naive_utc, utcnow, window_start,
)
from engine.config import AppConfig, EnvSettings

SOURCE = "appstore"
RSS_URL = "https://itunes.apple.com/{country}/rss/customerreviews/page={page}/id={app_id}/sortby={sort}/json"
LOOKUP_URL = "https://itunes.apple.com/lookup"
SORT_METHOD = {"mostrecent": "most_recent", "mosthelpful": "most_helpful"}
GetJson = Callable[[str, dict | None], Any]


def _http_get_json(url: str, params: dict | None = None) -> Any:
    r = requests.get(url, params=params, timeout=30, headers={"User-Agent": "uc-discovery-engine/0.1 (research)"})
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return r.json()


def _label(entry: dict, key: str) -> str | None:
    v = entry.get(key)
    return v.get("label") if isinstance(v, dict) else None


def parse_entries(feed_json: Any) -> list[dict]:
    """Extract review entries from one RSS page (handles single-entry dicts and the app-info entry)."""
    if not feed_json:
        return []
    entries = feed_json.get("feed", {}).get("entry", [])
    if isinstance(entries, dict):
        entries = [entries]
    out = []
    for e in entries:
        if "im:rating" not in e:  # first entry on some pages is app metadata, not a review
            continue
        out.append({
            "id": _label(e, "id"),
            "author": (e.get("author", {}).get("name", {}) or {}).get("label"),
            "updated": _label(e, "updated"),
            "rating": _label(e, "im:rating"),
            "version": _label(e, "im:version"),
            "title": _label(e, "title"),
            "content": _label(e, "content"),
            "vote_count": _label(e, "im:voteCount"),
        })
    return out


def collect(
    con: duckdb.DuckDBPyConnection, cfg: AppConfig, env: EnvSettings, *, limit: int | None = None,
    get_json: GetJson | None = None, now: datetime | None = None,
) -> CollectResult:
    sc = cfg.sources["appstore"]
    app_id, country = str(sc.get("app_id") or ""), sc.get("country", "in")
    if not app_id:
        raise CollectorError("sources.appstore.app_id is empty in config.yaml")
    if country != "in":
        raise CollectorError("App Store collection is India-only: sources.appstore.country must be 'in'")
    if not env.author_hash_salt:
        raise CollectorError("AUTHOR_HASH_SALT is not set in .env")
    get_json = get_json or _http_get_json
    now = now or utcnow()
    cutoff = window_start(cfg, "app_reviews", now)
    limit = limit or int(sc.get("limit", 500))
    limiter = RateLimiter(float(cfg.rate_limits.get("min_seconds_between_requests", 1.0)))
    cache = RawCache(cfg.resolve(cfg.paths.raw_dir), SOURCE)

    # Overall rating summary (no histogram is publicly available for iOS)
    lookup = cache.get("lookup")
    if lookup is None:
        limiter.wait()
        res = get_json(LOOKUP_URL, {"id": app_id, "country": country}) or {}
        r0 = (res.get("results") or [{}])[0]
        lookup = {k: r0.get(k) for k in ("averageUserRating", "userRatingCount", "version", "trackName")}
        cache.put("lookup", lookup)
    set_source_meta(con, SOURCE, "rating_summary", {**lookup, "histogram_available": False})

    def fetch_sort(sort: str) -> tuple[list[dict], dict]:
        raw: list[dict] = []
        pages_read, stopped, error = 0, "max_pages", None
        for page in range(1, int(sc.get("max_pages", 10)) + 1):
            name = f"rss_{country}_{sort}_page{page}"
            data = cache.get(name)
            if data is None and sort == "mostrecent":  # cache name used before sort orders were added
                data = cache.get(f"rss_{country}_page{page}")
            if data is None:
                limiter.wait()
                try:
                    data = get_json(RSS_URL.format(country=country, page=page, app_id=app_id, sort=sort), None)
                except Exception as e:  # endpoint not available for this sort order: skip it
                    stopped, error = "error", f"{type(e).__name__}"
                    break
                entries = parse_entries(data)
                for e in entries:  # never cache raw author names
                    e["author_hash"] = author_hash(env, SOURCE, e.pop("author", None))
                if entries:  # an empty page may be a transient feed outage: don't cache it, retry next run
                    cache.put(name, entries)
                data = entries
            pages_read += 1
            if not data:
                stopped = "no_more_pages"
                break
            raw.extend(data)
        return raw, {"pages_read": pages_read, "stopped": stopped, "error": error}

    # fetch each sort order; de-dupe (earlier sort order wins), tag historical, cap per sort order
    seen: set[str] = set()
    kept: list[dict] = []
    per_sort: dict[str, dict] = {}
    for sort in sc.get("sort_orders", ["mostrecent"]):
        method = SORT_METHOD.get(sort, sort)
        raw, info = fetch_sort(sort)
        unique_in_sort, new, dup, dates = set(), [], 0, []
        for e in raw:
            if not e.get("id") or e["id"] in unique_in_sort:
                continue
            unique_in_sort.add(e["id"])
            created = to_naive_utc(datetime.fromisoformat(e["updated"])) if e.get("updated") else None
            if created:
                dates.append(created)
            if e["id"] in seen:
                dup += 1
                continue
            seen.add(e["id"])
            new.append({**e, "_created": created, "_method": method})
        new = new[:limit]
        kept.extend(new)
        per_sort[sort] = {
            **info, "fetched": len(unique_in_sort), "duplicates_of_earlier_sort": dup, "new_items": len(new),
            "date_range": [min(dates).date().isoformat(), max(dates).date().isoformat()] if dates else None,
            "older_than_window": sum(1 for e in new if e["_created"] and e["_created"] < cutoff),
        }

    collected_at = utcnow()
    items = []
    for e in kept:
        short = is_short(e.get("content"), cfg)
        period = "historical" if e["_created"] and e["_created"] < cutoff else "current"
        items.append(Item(
            item_id=stable_id(SOURCE, e["id"]), source=SOURCE, source_type="customer_voice",
            collected_at=collected_at, created_at=e["_created"], text_raw=e.get("content") or "",
            title=e.get("title"), author_hash=e.get("author_hash"),
            rating=float(e["rating"]) if e.get("rating") else None,
            helpful_count=int(e["vote_count"]) if e.get("vote_count") else None,
            app_version=e.get("version"), period=period, brand_mentioned=True, site="app_store_in",
            is_short=short, label_eligible=not short, sample_method=e["_method"],
        ))
    result = CollectResult(
        source=SOURCE, method="Apple public RSS JSON (storefront=in)", window_start=cutoff,
        fetched=len(seen), short_count=sum(i.is_short for i in items),
        substantive_count=sum(not i.is_short for i in items), items=items,
        details={"per_sort_order": per_sort, "rating_summary": lookup, "histogram_available": False},
    )
    return save(con, result, cfg)
