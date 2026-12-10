"""Data audits without LLM calls (golden-set review carry-over).

1. Creator replies: YouTube comments whose author is the video's own channel. Raw files store the commenter's channel ID
   only as a salted hash (author_hash), so the video's channel ID is hashed the same way and compared. Matching items get
   drop_reason = 'creator_reply' and leave every customer count (owner decision 2026-12-09).
2. Promotional comments: counted by rule (links, phone numbers, "subscribe", "contact us", promo codes ...). Reported
   only; nothing is excluded.

    python -m engine.audit            # report
    python -m engine.audit --apply    # also mark creator replies (then re-run python -m engine.opportunity)
"""

from __future__ import annotations

import argparse
import glob
import json
import re
import sys

import duckdb

from engine.collectors.base import author_hash, stable_id

CREATOR_DROP = "creator_reply"
PROMO_RE = re.compile(
    r"\[(?:URL|PHONE|HANDLE)\]|\bsubscribe\b|\bmy channel\b|\bcheck out (?:my|our)\b|\bwhats ?app (?:me|us|on|at)\b|"
    r"\b(?:call|contact|dm|message) (?:me|us)\b|\b(?:promo|coupon|referral|discount) code\b|\buse code\b|"
    r"\blink in (?:bio|description)\b|\bvisit (?:our|my) (?:website|page|shop)\b|\bfollow (?:me|us)\b|\bbook now\b",
    re.I)


def is_promotional(text: str | None) -> bool:
    return bool(text and PROMO_RE.search(text))


def creator_comment_ids(raw_dir: str, env) -> set[str]:
    """item_ids of YouTube comments written by the channel that owns the video."""
    out: set[str] = set()
    for f in glob.glob(f"{raw_dir}/youtube/*/commentThreads_*.json"):
        with open(f, encoding="utf-8") as fh:
            data = json.load(fh)
        for th in data.get("items", []):
            for c in [th["snippet"]["topLevelComment"], *((th.get("replies") or {}).get("comments", []))]:
                s = c["snippet"]
                if (s.get("authorChannelId") or {}).get("value") == author_hash(env, "youtube", s.get("channelId")):
                    out.add(stable_id("youtube", c["id"]))
    return out


def audit(con: duckdb.DuckDBPyConnection, creator_ids: set[str]) -> dict:
    ids = list(creator_ids)
    cr = con.execute("""SELECT COUNT(*) AS in_items,
                               COUNT(*) FILTER (WHERE speaker = 'customer') AS as_customer,
                               COUNT(*) FILTER (WHERE label_sample IS NOT NULL AND period = 'current'
                                                AND (drop_reason IS NULL OR drop_reason = ?)) AS in_analysis
                        FROM items WHERE source = 'youtube' AND item_id IN (SELECT UNNEST(?))""",
                     [CREATOR_DROP, ids]).fetchone()
    rows = con.execute("""SELECT i.item_id, i.source, i.query_set, i.text_clean,
                                 (i.label_sample IS NOT NULL AND i.period = 'current' AND i.drop_reason IS NULL) AS lab
                          FROM items i WHERE i.source IN ('youtube', 'reddit', 'play', 'appstore', 'trustpilot')
                            AND i.relevant AND i.text_clean IS NOT NULL""").fetchall()
    promo: dict[str, dict[str, int]] = {}
    for _, src, qs, text, lab in rows:
        if is_promotional(text):
            g = ("youtube_non_brand" if qs == "non_brand" else "youtube_brand") if src == "youtube" else src
            d = promo.setdefault(g, {"relevant": 0, "in_analysis": 0})
            d["relevant"] += 1
            d["in_analysis"] += int(bool(lab))
    return {"creator_comments_raw": len(creator_ids), "creator_in_items": cr[0], "creator_as_customer": cr[1],
            "creator_in_analysis": cr[2], "promotional": promo,
            "promotional_rule": "links, phone numbers or handles (already redacted), subscribe/my channel, contact/call/"
                                "DM us, promo/coupon/referral code, link in bio, follow me, book now"}


def apply_creator_exclusion(con: duckdb.DuckDBPyConnection, creator_ids: set[str]) -> int:
    n = con.execute("""SELECT COUNT(*) FROM items WHERE item_id IN (SELECT UNNEST(?)) AND drop_reason IS NULL""",
                    [list(creator_ids)]).fetchone()[0]
    con.execute("UPDATE items SET drop_reason = ? WHERE item_id IN (SELECT UNNEST(?)) AND drop_reason IS NULL",
                [CREATOR_DROP, list(creator_ids)])
    return n


def main(argv: list[str] | None = None) -> int:
    from engine import db
    from engine.config import get_config, get_env
    from engine.collectors.base import set_source_meta

    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="mark creator replies as drop_reason='creator_reply'")
    args = ap.parse_args(argv)
    cfg, env = get_config(), get_env()
    con = db.connect()
    try:
        ids = creator_comment_ids(str(cfg.resolve(cfg.paths.raw_dir)), env)
        res = audit(con, ids)
        if args.apply:
            res["creator_marked_now"] = apply_creator_exclusion(con, ids)
        res["creator_marked_total"] = con.execute("SELECT COUNT(*) FROM items WHERE drop_reason = ?",
                                                  [CREATOR_DROP]).fetchone()[0]
        set_source_meta(con, "audit", "creator_and_promo", res)
        print(json.dumps(res, indent=1))
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
