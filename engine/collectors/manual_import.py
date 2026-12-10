"""Manual CSV import for sources that must not be scraped (Reddit, Trustpilot, MouthShut, social, ...).

Template columns (templates/manual_import_template.csv):
  source, subreddit_or_site, url, date, title, text, parent_url, query_used, is_brand_query, rating
Rows whose source is EXAMPLE (template placeholders) are always skipped. Each source gets its own
ledger row. There is no author column, so no usernames are ever stored.
"""

from __future__ import annotations

import csv
import hashlib
import io
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import duckdb

from engine.collectors.base import (
    CollectResult, Item, brand_mentioned, is_short, save, stable_id, utcnow, window_start,
)
from engine.config import AppConfig

COLUMNS = ["source", "subreddit_or_site", "url", "date", "title", "text", "parent_url", "query_used",
           "is_brand_query", "rating"]
REQUIRED = ["source", "date", "text"]


class ManualImportError(ValueError):
    pass


def _parse_date(s: str) -> datetime:
    s = s.strip()
    try:
        return datetime.strptime(s, "%Y-%m-%d")
    except ValueError:
        dt = datetime.fromisoformat(s)  # also accept full ISO timestamps
        return dt.replace(tzinfo=None)


def _parse_yes_no(s: str) -> bool | None:
    v = (s or "").strip().lower()
    if v in ("yes", "y", "true", "1"):
        return True
    if v in ("no", "n", "false", "0"):
        return False
    if v == "":
        return None
    raise ValueError(f"is_brand_query must be yes/no, got '{s}'")


def _native_id(url: str, text: str) -> str:
    return url.strip() if url.strip() else "text:" + hashlib.sha256(text.strip().encode("utf-8")).hexdigest()


def read_rows(csv_text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(csv_text))
    header = [h.strip() for h in (reader.fieldnames or [])]
    missing = [c for c in COLUMNS if c not in header and c != "rating"]  # rating is optional
    if missing:
        raise ManualImportError(f"CSV is missing columns: {missing}. Expected: {COLUMNS}")
    return [{(k or "").strip(): (v or "") for k, v in row.items()} for row in reader]


def import_csv_text(
    con: duckdb.DuckDBPyConnection, cfg: AppConfig, csv_text: str, *, file_label: str = "pasted",
    now: datetime | None = None,
) -> list[CollectResult]:
    mi = cfg.manual_import
    allowed = {s.lower() for s in mi.get("allowed_sources", [])}
    skip_values = {s.lower() for s in mi.get("skip_source_values", ["EXAMPLE"])}
    city_map = {k.lower(): v for k, v in (mi.get("city_subreddits") or {}).items()}
    now = now or utcnow()
    collected_at = utcnow()

    rows = read_rows(csv_text)
    by_source: dict[str, list[Item]] = defaultdict(list)
    rejected: dict[str, list[str]] = defaultdict(list)
    skipped_examples = 0

    for n, row in enumerate(rows, start=2):  # row 1 is the header
        source = row.get("source", "").strip().lower()
        if source in skip_values:
            skipped_examples += 1
            continue
        key = source or "(blank)"
        try:
            for c in REQUIRED:
                if not row.get(c, "").strip():
                    raise ValueError(f"'{c}' is empty")
            if source not in allowed:
                raise ValueError(f"source '{source}' not in manual_import.allowed_sources")
            created = _parse_date(row["date"])
            brand_q = _parse_yes_no(row.get("is_brand_query", ""))
            rating_s = row.get("rating", "").strip()
            rating = float(rating_s) if rating_s else None
            if rating is not None and not 1 <= rating <= 5:
                raise ValueError(f"rating must be 1-5, got {rating_s}")
        except ValueError as e:
            rejected[key].append(f"row {n}: {e}")
            continue

        text, title = row["text"].strip(), row.get("title", "").strip() or None
        site = row.get("subreddit_or_site", "").strip() or None
        mentions = brand_mentioned(title, text)
        query_set = None if brand_q is None else ("brand" if brand_q else "non_brand")
        if source == "reddit":
            is_brand = brand_q if brand_q is not None else mentions
            wkey = "reddit_brand" if is_brand else "reddit_non_brand"
            sub = (site or "").lower().removeprefix("r/").strip("/")
            city = city_map.get(sub)
        else:
            wkey, city = mi.get("window_key", {}).get("default", "complaint_sites"), None
        period = "current" if created >= window_start(cfg, wkey, now) else "historical"
        url, parent_url = row.get("url", "").strip(), row.get("parent_url", "").strip()
        short = is_short(text, cfg)
        by_source[source].append(Item(
            item_id=stable_id(source, _native_id(url, text)), source=source, source_type="customer_voice",
            collected_at=collected_at, created_at=created, text_raw=text, title=title, url=url or None,
            rating=rating, parent_id=stable_id(source, parent_url) if parent_url else None, period=period,
            query_used=row.get("query_used", "").strip() or None, query_set=query_set,
            brand_mentioned=mentions, city_hint=city, site=site, is_short=short, label_eligible=not short,
            sample_method="hand_collected",
        ))

    results = []
    for source in sorted(set(by_source) | set(rejected)):
        items = by_source.get(source, [])
        res = CollectResult(
            source=source, method=f"manual_import ({file_label})", fetched=len(items) + len(rejected.get(source, [])),
            short_count=sum(i.is_short for i in items), substantive_count=sum(not i.is_short for i in items),
            rejected=len(rejected.get(source, [])), items=items,
            details={"rejections": rejected.get(source, [])[:50], "file": file_label},
        )
        if items or res.rejected:
            results.append(save(con, res, cfg) if source != "(blank)" else res)
    if not results:
        results.append(CollectResult(source="manual", method=f"manual_import ({file_label})",
                                     details={"skipped_example_rows": skipped_examples, "note": "no importable rows"}))
    for r in results:
        r.details["skipped_example_rows"] = skipped_examples
    return results


def import_csv_file(con: duckdb.DuckDBPyConnection, cfg: AppConfig, path: Path | str) -> list[CollectResult]:
    p = Path(path)
    return import_csv_text(con, cfg, p.read_text(encoding="utf-8-sig"), file_label=p.name)
