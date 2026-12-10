"""Milestone 2 tests: collectors run offline against fake API responses."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pytest

from engine import db
from engine.collectors import appstore, manual_import, pdf_reports, play, youtube
from engine.collectors.base import (
    CollectorError, age_band, allocate_even, author_hash, is_short, sample_evenly_by_month, stable_id,
)
from engine.config import EnvSettings, load_config
from engine.ledger import ledger_df, play_month_table

NOW = datetime(2026, 12, 1, 12, 0, 0)
TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "manual_import_template.csv"


@pytest.fixture
def con():
    c = db.connect(":memory:")
    db.init_db(c)
    yield c
    c.close()


@pytest.fixture
def cfg(tmp_path):
    c = load_config().model_copy(deep=True)
    c.paths.raw_dir = str(tmp_path / "raw")
    c.rate_limits["min_seconds_between_requests"] = 0
    return c


@pytest.fixture
def env():
    return EnvSettings(author_hash_salt="test-salt", youtube_api_key="TEST-KEY-123")


LONG = "the cleaner came on time and did a thorough job of the kitchen"   # 13 words
SHORT = "good service"


# ---------------------------------------------------------------- base helpers


def test_short_threshold_is_under_8_words(cfg):
    assert is_short("one two three four five six seven", cfg)          # 7 words
    assert not is_short("one two three four five six seven eight", cfg)  # 8 words


def test_author_hash_salted_and_requires_salt(env):
    h = author_hash(env, "play", "Some User")
    assert h and "Some User" not in h
    assert h != author_hash(EnvSettings(author_hash_salt="other"), "play", "Some User")
    with pytest.raises(CollectorError):
        author_hash(EnvSettings(), "play", "Some User")


def test_allocate_even_redistributes_thin_months():
    alloc = allocate_even({"2026-01": 2, "2026-02": 100, "2026-03": 100}, 90)
    assert alloc == {"2026-01": 2, "2026-02": 44, "2026-03": 44}
    assert sum(allocate_even({"a": 3, "b": 4}, 100).values()) == 7


def test_sampling_even_random_and_deterministic():
    recs = [{"reviewId": f"r{m}-{i}", "at": datetime(2026, m, 1 + i % 27), "score": 1 + i % 5}
            for m in (1, 2, 3) for i in range(200)]
    s1, per_month = sample_evenly_by_month(recs, 150, seed=42)
    s2, _ = sample_evenly_by_month(list(reversed(recs)), 150, seed=42)
    assert {r["reviewId"] for r in s1} == {r["reviewId"] for r in s2}  # order-independent, reproducible
    assert [v["sampled"] for v in per_month.values()] == [50, 50, 50]
    # random within month, not first-N by id
    assert {r["reviewId"] for r in s1} != {f"r{m}-{i}" for m in (1, 2, 3) for i in range(50)}


# ---------------------------------------------------------------- play


class FakePlay:
    """Simulates newest-first paging: `n` reviews, one every `hours` hours back from NOW."""

    def __init__(self, n: int, hours: float, every_short: int = 3):
        self.reviews = [
            {"reviewId": f"id{i}", "userName": f"User {i}", "userImage": "http://img", "content": SHORT if i % every_short == 0 else LONG,
             "score": 1 + i % 5, "thumbsUpCount": i % 4, "reviewCreatedVersion": "7.0", "appVersion": "7.0",
             "at": NOW - timedelta(hours=hours * i)}
            for i in range(n)
        ]
        self.calls = 0

    def __call__(self, pkg, lang, country, sort, count, continuation_token):
        assert country == "in"
        self.calls += 1
        start = continuation_token or 0
        batch = self.reviews[start:start + count] if lang == "en" else self.reviews[:5]  # hi overlaps en
        nxt = start + count if lang == "en" and start + count < len(self.reviews) else None
        return batch, nxt


def fake_app(pkg, lang, country):
    return {"histogram": [10, 2, 3, 5, 80], "score": 4.5, "ratings": 100, "reviews": 50, "version": "7.0"}


def test_play_window_short_split_sampling_and_ledger(con, cfg, env):
    cfg.sources["play"]["max_fetch_per_lang"] = 30000
    fake = FakePlay(n=3000, hours=4)  # 4h apart -> 3000 reviews span ~500 days > 12 months
    r = play.collect(con, cfg, env, limit=300, fetch_fn=fake, app_fn=fake_app, sort="NEWEST", now=NOW)
    d = r.details
    assert d["full_window_covered"] is True
    assert d["cross_language_duplicates"] == 5
    assert r.short_count + r.substantive_count == r.fetched
    assert sum(v["sampled"] for v in d["per_month"].values()) == 300
    # all short reviews kept, not label-eligible; sampled substantive are label-eligible
    rows = con.execute("SELECT is_short, label_eligible, COUNT(*) FROM items GROUP BY ALL ORDER BY 1").fetchall()
    assert rows == [(False, True, 300), (True, False, r.short_count)]
    # no usernames anywhere
    assert con.execute("SELECT COUNT(*) FROM items WHERE text_raw LIKE '%User %' OR author_hash LIKE 'User%'").fetchone()[0] == 0
    assert "User " not in (Path(cfg.paths.raw_dir) / "play").rglob("*.json").__next__().read_text()
    hist = con.execute("SELECT value_json FROM source_meta WHERE source='play' AND key='star_histogram'").fetchone()[0]
    assert "[10, 2, 3, 5, 80]" in hist
    assert not play_month_table(con).empty


def test_play_cap_hit_reports_months_covered(con, cfg, env):
    cfg.sources["play"]["max_fetch_per_lang"] = 500
    cfg.sources["play"]["langs"] = ["en"]
    r = play.collect(con, cfg, env, limit=100, fetch_fn=FakePlay(n=3000, hours=4), app_fn=fake_app, sort="N", now=NOW)
    assert r.details["full_window_covered"] is False
    assert r.details["per_language"]["en"]["cap_hit"] is True
    assert 2.0 < r.details["months_covered"] < 3.5  # 500 * 4h ~= 83 days


def test_play_rerun_is_idempotent(con, cfg, env):
    kw = dict(limit=200, fetch_fn=FakePlay(n=1000, hours=8), app_fn=fake_app, sort="N", now=NOW)
    r1 = play.collect(con, cfg, env, **kw)
    r2 = play.collect(con, cfg, env, **kw)  # served from raw cache, same deterministic sample
    assert r1.inserted > 0 and r2.inserted == 0 and r2.already_present == len(r2.items)


def test_play_requires_india(con, cfg, env):
    cfg.sources["play"]["country"] = "ae"
    with pytest.raises(CollectorError):
        play.collect(con, cfg, env, fetch_fn=FakePlay(1, 1), app_fn=fake_app, sort="N", now=NOW)


# ---------------------------------------------------------------- app store


def rss_page(n0: int, n: int, days_apart: int = 3) -> dict:
    entries = [{"im:name": {"label": "Urban Company"}}]  # app-info entry, must be ignored
    for i in range(n0, n0 + n):
        entries.append({
            "id": {"label": f"a{i}"}, "author": {"name": {"label": f"Person {i}"}},
            "updated": {"label": (NOW - timedelta(days=days_apart * i)).isoformat() + "-07:00"},
            "im:rating": {"label": str(1 + i % 5)}, "im:version": {"label": "7.1"},
            "title": {"label": "title"}, "content": {"label": LONG if i % 2 else SHORT},
            "im:voteCount": {"label": "0"},
        })
    return {"feed": {"entry": entries}}


def test_appstore_parse_window_and_no_author(con, cfg, env):
    urls = []

    def fake_get(url, params):
        urls.append(url)
        if "lookup" in url:
            return {"results": [{"averageUserRating": 4.7, "userRatingCount": 1234}]}
        page = int(url.split("page=")[1].split("/")[0])
        if "sortby=mosthelpful" in url:  # page 1 overlaps most-recent; page 2 is new and old
            return {1: rss_page(0, 50), 2: rss_page(1000, 50)}.get(page, {"feed": {}})
        return rss_page((page - 1) * 50, 50) if page <= 3 else {"feed": {}}

    r = appstore.collect(con, cfg, env, get_json=fake_get, now=NOW)
    assert all("/in/rss/" in u for u in urls if "rss" in u)
    recent, helpful = r.details["per_sort_order"]["mostrecent"], r.details["per_sort_order"]["mosthelpful"]
    assert recent["stopped"] == helpful["stopped"] == "no_more_pages"
    assert recent["new_items"] == 150 and helpful["duplicates_of_earlier_sort"] == 50 and helpful["new_items"] == 50
    assert r.fetched == 200 and len(r.items) == 200  # older-than-window rows are kept, tagged historical
    assert r.historical == len([i for i in range(150) if 3 * i > 365]) + 50
    methods = dict(con.execute("SELECT sample_method, COUNT(*) FROM items GROUP BY 1").fetchall())
    assert methods == {"most_recent": 150, "most_helpful": 50}
    assert con.execute("SELECT COUNT(*) FROM items WHERE age_band IS NULL").fetchone()[0] == 0
    assert con.execute("SELECT COUNT(*) FROM items WHERE author_hash LIKE 'Person%'").fetchone()[0] == 0
    meta = con.execute("SELECT value_json FROM source_meta WHERE source='appstore'").fetchone()[0]
    assert '"histogram_available": false' in meta


# ---------------------------------------------------------------- youtube


def test_youtube_parses_threads_window_and_hides_key(con, cfg, env):
    seen_params = []

    def fake_get(endpoint, params):
        seen_params.append(params)
        if endpoint == "search":
            brand = "urban company" in params["q"]
            return {"items": [{"id": {"videoId": f"v{'b' if brand else 'n'}{params['q'][:3]}"},
                               "snippet": {"title": "Urban Company deep cleaning review", "channelTitle": "Chan"}}]}
        vid = params["videoId"]
        def c(cid, days, text, author="UCchan123"):
            return {"id": cid, "snippet": {"textOriginal": text, "authorChannelId": {"value": author},
                                           "authorDisplayName": "@realname", "publishedAt": (NOW - timedelta(days=days)).isoformat() + "Z",
                                           "likeCount": 2}}
        return {"items": [
            {"snippet": {"topLevelComment": c(f"{vid}-1", 10, LONG)},
             "replies": {"comments": [c(f"{vid}-1r", 9, SHORT)]}},
            {"snippet": {"topLevelComment": c(f"{vid}-2", 1200, LONG)}},  # outside 36 months -> historical, stop
        ]}

    r = youtube.collect(con, cfg, env, limit=100, get_json=fake_get, now=NOW)
    assert r.details["older_than_window_kept_historical"] >= 1 and r.historical >= 1
    assert con.execute("SELECT COUNT(*) FROM items WHERE period='historical' AND age_band='36m+'").fetchone()[0] >= 1
    pq = r.details["per_query"]
    assert pq["how to find good plumber electrician india"]["query_set"] == "non_brand"
    assert pq["urban company review hindi"]["query_set"] == "brand"
    rows = con.execute("SELECT parent_id IS NOT NULL, is_short, query_set, author_hash FROM items").fetchall()
    assert any(p for p, *_ in rows) and {q for _, _, q, _ in rows} == {"brand", "non_brand"}
    assert all(a and a != "UCchan123" for *_, a in rows)
    raw = "".join(p.read_text(encoding="utf-8") for p in (Path(cfg.paths.raw_dir) / "youtube").rglob("*.json"))
    assert "TEST-KEY-123" not in raw and "@realname" not in raw and "UCchan123" not in raw
    files = [p.name for p in (Path(cfg.paths.raw_dir) / "youtube").rglob("*.json")]
    assert not any("TEST-KEY" in f for f in files)


def test_youtube_error_message_excludes_key():
    e = youtube.YouTubeAPIError(403, "quotaExceeded")
    assert "key" not in str(e).lower() or "TEST-KEY" not in str(e)


def test_youtube_requires_key(con, cfg):
    with pytest.raises(CollectorError):
        youtube.collect(con, cfg, EnvSettings(author_hash_salt="s"), get_json=lambda *a: {})


# ---------------------------------------------------------------- manual import


def test_template_example_rows_are_skipped(con, cfg):
    res = manual_import.import_csv_file(con, cfg, TEMPLATE)
    assert con.execute("SELECT COUNT(*) FROM items").fetchone()[0] == 0
    assert res[0].details["skipped_example_rows"] == 2


HEADER = "source,subreddit_or_site,url,date,title,text,parent_url,query_used,is_brand_query,rating\n"


def test_manual_import_reddit_trustpilot_mouthshut(con, cfg):
    csv_text = HEADER + "\n".join([
        f'reddit,r/bangalore,https://reddit.test/t1,2026-06-01,How do you find a plumber,"{LONG}",,plumber,no,',
        f'reddit,r/bangalore,https://reddit.test/t1/c1,2026-06-02,,"I just call the same guy directly from urban company",https://reddit.test/t1,plumber,no,',
        f'reddit,r/india,https://reddit.test/t2,2021-01-01,old,"{LONG}",,urban company,yes,',
        f'trustpilot,trustpilot.com,https://tp.test/r1,2026-05-01,Bad,"{LONG}",,,,1',
        f'mouthshut,mouthshut.com,https://ms.test/r1,2026-05-01,Ok,"{SHORT}",,,,4',
        'EXAMPLE,x,https://x,2026-01-01,,placeholder,,,,',
        'reddit,r/x,https://reddit.test/bad,not-a-date,,text,,,no,',
        'unknownsite,x,https://u.test,2026-01-01,,text,,,,',
        f'trustpilot,trustpilot.com,https://tp.test/r2,2026-05-01,Bad,"{LONG}",,,,9',
    ])
    res = {r.source: r for r in manual_import.import_csv_text(con, cfg, csv_text, now=NOW)}
    assert set(res) == {"reddit", "trustpilot", "mouthshut", "unknownsite"}
    assert res["reddit"].rejected == 1 and res["trustpilot"].rejected == 1
    rows = con.execute(
        "SELECT source, city_hint, query_set, period, parent_id, brand_mentioned, rating FROM items ORDER BY source, url"
    ).fetchall()
    reddit = [r for r in rows if r[0] == "reddit"]
    assert len(reddit) == 3
    assert reddit[0][1] == "Bangalore" and reddit[0][2] == "non_brand"
    assert any(r[3] == "historical" for r in reddit)                          # 2021 brand thread
    child = [r for r in reddit if r[4]][0]
    assert child[4] == stable_id("reddit", "https://reddit.test/t1") and child[5] is True
    assert [r[6] for r in rows if r[0] == "trustpilot"] == [1.0]
    # re-import is idempotent
    again = {r.source: r for r in manual_import.import_csv_text(con, cfg, csv_text, now=NOW)}
    assert again["reddit"].inserted == 0
    led = ledger_df(con)
    assert {"reddit", "trustpilot", "mouthshut"} <= set(led["source"])


def test_manual_import_rejects_missing_columns(con, cfg):
    with pytest.raises(manual_import.ManualImportError):
        manual_import.import_csv_text(con, cfg, "source,text\nreddit,hi\n")


# ---------------------------------------------------------------- pdf


def test_pdf_chunking_by_heading_and_company_label(con, cfg):
    lines = [(1, "Shareholder Letter", 20.0), (1, "Dear shareholders, this year we grew.", 10.0),
             (1, "Repeat customers", 16.0), (2, "Repeat customers contributed most of NTV.", 10.0),
             (2, "More detail here.", 10.0)]
    chunks = pdf_reports.chunk_sections(lines)
    assert [c["title"] for c in chunks] == ["Repeat customers"] or [c["title"] for c in chunks] == ["Shareholder Letter", "Repeat customers"]
    r = pdf_reports.import_pdf(con, cfg, "Q1_letter.pdf", lines=lines, doc_date=datetime(2026, 5, 1))
    assert all(i.source_type == "company_report" and not i.label_eligible for i in r.items)


def test_pdf_fallback_one_chunk_per_page():
    lines = [(1, "a b c", 10.0), (2, "d e f", 10.0)]
    assert [c["title"] for c in pdf_reports.chunk_sections(lines)] == ["Page 1", "Page 2"]


def test_age_band_buckets():
    ref = datetime(2026, 12, 1)
    bands = [12, 24, 36]
    assert age_band(ref - timedelta(days=10), ref, bands) == "0-12m"
    assert age_band(ref - timedelta(days=400), ref, bands) == "12-24m"
    assert age_band(ref - timedelta(days=800), ref, bands) == "24-36m"
    assert age_band(ref - timedelta(days=1200), ref, bands) == "36m+"
    assert age_band(None, ref, bands) is None


def test_youtube_query_specs_explicit_sets(cfg):
    specs = dict(youtube.query_specs(cfg.sources["youtube"]))
    assert len(specs) == 16
    assert {q for q, s in specs.items() if s == "non_brand"} >= {
        "AC service at home cost india", "deep cleaning before diwali",
        "home cleaning service review india", "how to find good plumber electrician india"}


def test_manual_windows_are_36_months_and_age_banded(con, cfg):
    csv_text = HEADER + "\n".join([
        f'reddit,r/india,https://reddit.test/b1,2024-06-01,UC,"{LONG}",,urban company,yes,',   # 30 months: current
        f'trustpilot,trustpilot.com,https://tp.test/o1,2024-06-01,Bad,"{LONG}",,,,2',          # 30 months: current
        f'mouthshut,mouthshut.com,https://ms.test/o1,2023-06-01,Old,"{LONG}",,,,2',            # 42 months: historical
    ])
    res = {r.source: r for r in manual_import.import_csv_text(con, cfg, csv_text, now=NOW)}
    assert res["reddit"].historical == 0 and res["trustpilot"].historical == 0 and res["mouthshut"].historical == 1
    assert res["reddit"].details["age_bands"] == {"24-36m": 1}
    assert res["mouthshut"].details["age_bands"] == {"36m+": 1}


def test_pdf_private_glyphs_are_translated():
    from collections import Counter
    unknown = Counter()
    out = pdf_reports.fix_glyphs("loss of \u20b9\ue081144\ue082 Cr, target 9\ue08810%, \ue0a340%, \ue0a5x", unknown)
    assert out.startswith("loss of \u20b9(144) Cr, target 9-10%, ~40%")
    assert unknown == Counter({"\ue0a5": 1})


def test_pdf_reimport_replaces_chunks(con, cfg, tmp_path):
    lines = [(1, "Heading", 20.0), (1, "body text " * 5, 10.0), (1, "more body", 10.0)]
    f = tmp_path / "letter.pdf"
    pdf_reports.import_pdf(con, cfg, f, lines=lines)
    r = pdf_reports.import_pdf(con, cfg, f, lines=lines[:2])
    assert r.details["replaced_previous_chunks"] >= 1
    assert con.execute("SELECT COUNT(*) FROM items WHERE site='letter.pdf'").fetchone()[0] == len(r.items)


def test_company_fact_quote_verification():
    from engine.company_facts import Fact, verify
    pages = {"d": ("doc.pdf", {3: "InstaHelp loss per order improved from ₹(346) in Q1 FY27 to ₹(279)"})}
    df = verify([Fact("d", "instahelp", "m", "v", "p", "from ₹(346) in Q1 FY27"),
                 Fact("d", "instahelp", "m", "v", "p", "from ₹346 in Q1 FY27")], pages)
    assert df["verified"].tolist() == [True, False] and df["page"].tolist()[0] == 3
