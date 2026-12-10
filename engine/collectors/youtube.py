"""YouTube comments via the official YouTube Data API v3 (search.list + commentThreads.list).

The API key is sent only as a request parameter; it is never written to cache filenames, logs or errors.
Comments are fetched newest-first per video up to a fixed per-video cap (config max_comments_per_video) so no
single video dominates; paging stops at the time window (config youtube, 36 months). Comments on the last page
that are older than the window are kept and tagged period=historical.
Each query carries an explicit query_set (brand | non_brand) from config; non_brand feeds the silent-churn corpus.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable

import duckdb
import requests

from engine.collectors.base import (
    CollectorError, CollectResult, Item, RateLimiter, RawCache, author_hash, brand_mentioned, is_short,
    request_cache_name, save, stable_id, to_naive_utc, utcnow, window_start,
)
from engine.config import AppConfig, EnvSettings

SOURCE = "youtube"
API = "https://www.googleapis.com/youtube/v3/"
QUOTA_COST = {"search": 100, "commentThreads": 1}


class YouTubeAPIError(CollectorError):
    def __init__(self, status: int, reason: str) -> None:
        super().__init__(f"YouTube API error {status}: {reason}")
        self.status, self.reason = status, reason


GetJson = Callable[[str, dict], Any]


def _http_get_json(endpoint: str, params: dict) -> Any:
    r = requests.get(API + endpoint, params=params, timeout=30)
    if r.status_code != 200:
        try:
            reason = r.json()["error"]["errors"][0]["reason"]
        except Exception:
            reason = "unknown"
        raise YouTubeAPIError(r.status_code, reason)  # message deliberately excludes URL (contains key)
    return r.json()


def _is_brand_query(q: str) -> bool:
    return brand_mentioned(q)


def query_specs(sc: dict) -> list[tuple[str, str]]:
    """Config queries as (query, query_set). Plain strings fall back to the brand regex."""
    out = []
    for q in sc.get("queries", []):
        if isinstance(q, dict):
            out.append((q["q"], q.get("query_set") or ("brand" if _is_brand_query(q["q"]) else "non_brand")))
        else:
            out.append((q, "brand" if _is_brand_query(q) else "non_brand"))
    return out


def parse_threads(data: dict) -> list[dict]:
    """Flatten a commentThreads page into top-level comments + included replies."""
    out = []
    for th in data.get("items", []):
        top = th["snippet"]["topLevelComment"]
        s = top["snippet"]
        out.append({
            "id": top["id"], "parent": None, "text": s.get("textOriginal") or s.get("textDisplay") or "",
            "author": (s.get("authorChannelId") or {}).get("value") or s.get("authorDisplayName"),
            "published": s.get("publishedAt"), "likes": s.get("likeCount"),
        })
        for rep in (th.get("replies") or {}).get("comments", []):
            rs = rep["snippet"]
            out.append({
                "id": rep["id"], "parent": top["id"], "text": rs.get("textOriginal") or rs.get("textDisplay") or "",
                "author": (rs.get("authorChannelId") or {}).get("value") or rs.get("authorDisplayName"),
                "published": rs.get("publishedAt"), "likes": rs.get("likeCount"),
            })
    return out


def collect(
    con: duckdb.DuckDBPyConnection, cfg: AppConfig, env: EnvSettings, *, limit: int | None = None,
    get_json: GetJson | None = None, now: datetime | None = None,
) -> CollectResult:
    if not env.youtube_api_key:
        raise CollectorError("YOUTUBE_API_KEY is not set in .env")
    if not env.author_hash_salt:
        raise CollectorError("AUTHOR_HASH_SALT is not set in .env")
    sc = cfg.sources["youtube"]
    get_json = get_json or _http_get_json
    key = env.youtube_api_key
    now = now or utcnow()
    cutoff = window_start(cfg, "youtube", now)
    limit = limit or int(sc.get("limit_comments", 3000))
    limiter = RateLimiter(float(cfg.rate_limits.get("min_seconds_between_requests", 1.0)))
    cache = RawCache(cfg.resolve(cfg.paths.raw_dir), SOURCE)
    quota_used, errors = 0, []

    def call(endpoint: str, params: dict) -> Any:
        nonlocal quota_used
        name = request_cache_name(endpoint, params)  # params exclude the key
        data = cache.get(name)
        if data is None:
            limiter.wait()
            data = get_json(endpoint, {**params, "key": key})
            quota_used += QUOTA_COST.get(endpoint, 1)
            if endpoint == "commentThreads":  # strip author identities before caching
                for th in data.get("items", []):
                    for c in [th["snippet"]["topLevelComment"], *((th.get("replies") or {}).get("comments", []))]:
                        s = c["snippet"]
                        aid = (s.pop("authorChannelId", None) or {}).get("value") or s.get("authorDisplayName")
                        for k in ("authorDisplayName", "authorProfileImageUrl", "authorChannelUrl"):
                            s.pop(k, None)
                        s["authorChannelId"] = {"value": author_hash(env, SOURCE, aid)}
            cache.put(name, data)
        return data

    # 1) find videos
    videos: dict[str, dict] = {}
    specs = query_specs(sc)
    per_query: dict[str, dict] = {q: {"query_set": qs, "videos_new": 0} for q, qs in specs}
    for q, qs in specs:
        try:
            res = call("search", {
                "part": "snippet", "q": q, "type": "video", "regionCode": sc.get("region_code", "IN"),
                "maxResults": int(sc.get("videos_per_query", 10)), "order": "relevance",
            })
        except YouTubeAPIError as e:
            errors.append(f"search '{q}': {e.reason}")
            if e.reason in ("quotaExceeded", "keyInvalid", "forbidden"):
                break
            continue
        for it in res.get("items", []):
            vid = it["id"].get("videoId")
            if vid and vid not in videos:
                sn = it["snippet"]
                videos[vid] = {"title": sn.get("title"), "channel": sn.get("channelTitle"), "query": q, "query_set": qs}
                per_query[q]["videos_new"] += 1

    # 2) comments, newest first, until window / per-video cap / total cap
    per_video_cap = int(sc.get("max_comments_per_video", 60))
    comments: list[dict] = []
    stats = {"videos_found": len(videos), "comments_disabled": 0, "per_video_cap": per_video_cap,
             "older_than_window_kept_historical": 0, "total_limit_hit": False}
    for vid, meta in videos.items():
        if len(comments) >= limit:
            break
        got, token = 0, None
        while got < per_video_cap and len(comments) < limit:
            params = {"part": "snippet,replies", "videoId": vid, "maxResults": 100, "order": "time",
                      "textFormat": "plainText"}
            if token:
                params["pageToken"] = token
            try:
                data = call("commentThreads", params)
            except YouTubeAPIError as e:
                if e.reason == "commentsDisabled":
                    stats["comments_disabled"] += 1
                else:
                    errors.append(f"comments {vid}: {e.reason}")
                break
            page = parse_threads(data)
            older = False
            for c in page:
                created = to_naive_utc(datetime.fromisoformat(c["published"].replace("Z", "+00:00"))) if c.get("published") else None
                if created and created < cutoff:
                    stats["older_than_window_kept_historical"] += 1
                    if c["parent"] is None:
                        older = True  # finish this page, then stop paging this video
                comments.append({**c, "_created": created, "_video": vid, **{f"_{k}": v for k, v in meta.items()}})
                got += 1
                if got >= per_video_cap or len(comments) >= limit:
                    break
            token = data.get("nextPageToken")
            if older or not token:
                break

    stats["total_limit_hit"] = len(comments) >= limit
    collected_at = utcnow()
    items: list[Item] = []
    for c in comments:
        short = is_short(c["text"], cfg)
        items.append(Item(
            item_id=stable_id(SOURCE, c["id"]), source=SOURCE, source_type="customer_voice",
            collected_at=collected_at, created_at=c["_created"], text_raw=c["text"],
            url=f"https://www.youtube.com/watch?v={c['_video']}&lc={c['id']}",
            author_hash=c["author"],  # already replaced by the salted hash inside call()
            helpful_count=c.get("likes"), title=c["_title"], site=c["_channel"],
            parent_id=stable_id(SOURCE, c["parent"]) if c["parent"] else None,
            period="historical" if c["_created"] and c["_created"] < cutoff else "current",
            query_used=c["_query"], query_set=c["_query_set"],
            brand_mentioned=brand_mentioned(c["text"], c["_title"]),
            is_short=short, label_eligible=not short, sample_method="search_relevance_newest_comments",
        ))
    result = CollectResult(
        source=SOURCE, method="YouTube Data API v3 (regionCode=IN)", window_start=cutoff,
        fetched=len(comments), short_count=sum(i.is_short for i in items),
        substantive_count=sum(not i.is_short for i in items), items=items,
        details={**stats, "per_query": per_query, "quota_units_used_this_run": quota_used, "errors": errors[:20]},
    )
    return save(con, result, cfg)
