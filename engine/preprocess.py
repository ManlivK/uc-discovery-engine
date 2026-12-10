"""Milestone 3 preprocessing: clean, language, PII redaction, dedupe, relevance / India / speaker filter.

Two stages, both INCREMENTAL (only rows whose stored version differs from the current one are processed, so a
later manual import touches only the new rows):

  Stage 1 (deterministic, all items, no LLM)        version = config preprocess.version
    normalise text -> regex PII redaction -> text_clean; language; content pre-filter;
    exact + MinHash near-duplicate removal (substantive items only; short reviews are never de-duplicated)

  Stage 2 (LLM fast tier, substantive survivors)    version = config preprocess.relevance_prompt_version
    relevant? country_context (+ verbatim evidence)? speaker? person names with role -> role-aware redaction

drop_reason values: duplicate | no_content | irrelevant | non_india   (NULL = kept)

CLI:
  python -m engine.preprocess --pilot 200      # stage 1 for all pending + stage 2 on a stratified pilot
  python -m engine.preprocess                  # stage 1 + stage 2 for everything pending
  python -m engine.preprocess --no-llm         # stage 1 only
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Literal

import duckdb
import pandas as pd
from pydantic import BaseModel, Field

from engine.collectors.base import deterministic_rank, utcnow
from engine.config import AppConfig
from engine.pii import (compile_name_map, corpus_name_map, redact_known_names, redact_name_patterns, redact_names,
                        redact_regex)

# ----------------------------------------------------------------------------- normalisation + language

_ZERO_WIDTH = re.compile(r"[​‌‍⁠﻿]")
_EMOJI = r"[\U0001F000-\U0001FAFF☀-➿⬀-⯿]"
_EMOJI_RUN = re.compile(rf"({_EMOJI})(?:[️\U0001F3FB-\U0001F3FF]?\1)+")
_EMOJI_ANY = re.compile(rf"{_EMOJI}[️\U0001F3FB-\U0001F3FF]?")
_WS = re.compile(r"\s+")


def normalize(text: str | None) -> str:
    """NFC, strip zero-width chars, collapse runs of the same emoji to one, collapse whitespace. Emoji are kept."""
    if not text:
        return ""
    t = unicodedata.normalize("NFC", text)
    t = _ZERO_WIDTH.sub("", t)
    t = _EMOJI_RUN.sub(r"\1", t)
    return _WS.sub(" ", t).strip()


SCRIPTS = {
    "hi": (0x0900, 0x097F), "bn": (0x0980, 0x09FF), "pa": (0x0A00, 0x0A7F), "gu": (0x0A80, 0x0AFF),
    "ta": (0x0B80, 0x0BFF), "te": (0x0C00, 0x0C7F), "kn": (0x0C80, 0x0CFF), "ml": (0x0D00, 0x0D7F),
}
# Romanised Hindi function/content words that are NOT common English words
HINGLISH_WORDS = {
    "hai", "hain", "nahi", "nahin", "nhi", "bahut", "bohot", "bahot", "accha", "acha", "achha", "achcha", "kya", "kyu",
    "kyun", "mein", "mai", "maine", "hum", "humne", "aap", "aapka", "aapki", "tha", "thi", "the_", "raha", "rahi", "rahe",
    "karo", "kiya", "kiye", "diya", "diye", "bhi", "wala", "wale", "wali", "yaar", "paisa", "paise", "ekdum", "bilkul",
    "sab", "kuch", "jaldi", "lekin", "aur", "toh", "hota", "hoti", "kaam", "ghar", "sahi", "bekar", "bakwas", "mat",
    "kaise", "kab", "kitna", "kitne", "unka", "uska", "mera", "meri", "mere", "humara", "hamara", "liye", "gaya",
    "gayi", "gaye", "dono", "abhi", "phir", "fir", "waise", "jab", "tab", "agar", "koi", "kisi", "ko", "ki", "ka", "ke",
    "se", "pe", "par", "ye", "yeh", "woh", "vo", "wo", "hua", "hui", "hue", "karna", "karne", "karte", "karta", "milta",
    "mila", "mili", "chahiye", "matlab", "sirf", "zyada", "jyada", "kam", "bhai", "bhaiya", "didi", "ji",
}
_WORD = re.compile(r"[A-Za-z]+")


def detect_language(text: str | None) -> str:
    """en | hinglish | hi | ta | te | bn | kn | ml | gu | pa | mixed | other | unknown (script + word-list heuristic)."""
    if not text:
        return "unknown"
    counts: Counter = Counter()
    latin = 0
    for ch in text:
        o = ord(ch)
        if ch.isascii() and ch.isalpha():
            latin += 1
            continue
        for code, (lo, hi) in SCRIPTS.items():
            if lo <= o <= hi:
                counts[code] += 1
                break
    indic = sum(counts.values())
    if indic == 0 and latin == 0:
        return "unknown"
    if indic:
        top = counts.most_common(1)[0][0]
        if latin == 0 or indic / (indic + latin) >= 0.6:
            return top
        return "mixed" if top != "hi" else "hinglish"
    words = [w.lower() for w in _WORD.findall(text)]
    hits = sum(1 for w in words if w in HINGLISH_WORDS)
    distinct = len({w for w in words if w in HINGLISH_WORDS})
    if words and distinct >= 2 and hits / len(words) >= 0.12:
        return "hinglish"
    return "en"


def norm_hash(text: str) -> str:
    key = re.sub(r"[\W_]+", "", text.lower())
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:24]


_TOKEN = re.compile(r"\[(?:EMAIL|PHONE|URL|HANDLE|ADDRESS|ORDER_ID|NAME|PRO_NAME)\]")


def has_content(text_clean: str) -> bool:
    """Content pre-filter: at least 3 real words once URLs, placeholders and emoji are removed."""
    t = _EMOJI_ANY.sub(" ", _TOKEN.sub(" ", text_clean))
    words = [w for w in re.findall(r"\w+", t) if not w.isdigit()]
    return len(words) >= 3


# ----------------------------------------------------------------------------- stage 1


@dataclass
class Stage1Stats:
    processed: int = 0
    by_source: Counter = field(default_factory=Counter)
    languages: Counter = field(default_factory=Counter)
    redaction_tokens: Counter = field(default_factory=Counter)
    no_content: int = 0
    exact_dups: int = 0
    near_dups: int = 0


def _write_back(con: duckdb.DuckDBPyConnection, df: pd.DataFrame, cols: list[str]) -> None:
    if df.empty:
        return
    upd_df = df[["item_id", *cols]]  # noqa: F841 (DuckDB replacement scan)
    sets = ", ".join(f"{c} = upd_df.{c}" for c in cols)
    con.execute(f"UPDATE items SET {sets} FROM upd_df WHERE items.item_id = upd_df.item_id").fetchall()


def stage1(con: duckdb.DuckDBPyConnection, cfg: AppConfig, *, reprocess: bool = False) -> Stage1Stats:
    pv = cfg.preprocess.get("version", "pp-v1")
    where = "TRUE" if reprocess else "pp_version IS DISTINCT FROM ?"
    rows = con.execute(
        f"""SELECT item_id, source, text_raw, label_eligible, person_names_json, drop_reason
            FROM items WHERE {where}""", [] if reprocess else [pv]
    ).fetchall()
    st = Stage1Stats(processed=len(rows))
    if not rows:
        return st
    now = utcnow()
    out = []
    for item_id, source, text_raw, eligible, names_json, prev_drop in rows:
        # Substantive items: names are redacted role-aware after the LLM stage (regex fallback runs then too)
        clean = redact_regex(normalize(text_raw), names=not eligible)
        if names_json:  # LLM stage already ran: re-apply its role-aware name redaction, then the fallback
            clean = finalize_names(clean, json.loads(names_json))
        lang = detect_language(text_raw)
        st.by_source[source] += 1
        st.languages[lang] += 1
        st.redaction_tokens.update(_TOKEN.findall(clean))
        drop = None
        if eligible and not has_content(clean):
            drop, st.no_content = "no_content", st.no_content + 1
        elif prev_drop in ("irrelevant", "non_india", "creator_reply"):
            drop = prev_drop  # LLM verdict stays unless the relevance stage is re-run
        out.append({"item_id": item_id, "text_clean": clean, "lang_detected": lang, "norm_hash": norm_hash(clean),
                    "dup_of": None, "drop_reason": drop, "pp_version": pv, "preprocessed_at": now})
    df = pd.DataFrame(out)
    _write_back(con, df, ["text_clean", "lang_detected", "norm_hash", "dup_of", "drop_reason", "pp_version", "preprocessed_at"])
    exact, near = dedupe(con, cfg, set(df["item_id"]))
    st.exact_dups, st.near_dups = exact, near
    # substantive items that will never reach the LLM stage still need the regex name fallback
    left = con.execute(
        """SELECT item_id, text_clean FROM items WHERE item_id IN (SELECT UNNEST(?))
           AND label_eligible AND drop_reason IN ('duplicate', 'no_content')""", [list(df["item_id"])]
    ).fetchall()
    _write_back(con, pd.DataFrame([{"item_id": i, "text_clean": redact_name_patterns(t)} for i, t in left],
                                  columns=["item_id", "text_clean"]), ["text_clean"])
    return st


def finalize_names(text_clean: str, names: list[dict]) -> str:
    """LLM-identified names (role-aware) first, then the regex name fallback for anything missed."""
    return redact_name_patterns(redact_names(text_clean, [(n["name"], n["role"]) for n in names]))


def _shingles(text: str, k: int = 5) -> list[bytes]:
    t = re.sub(r"\s+", " ", _TOKEN.sub(" ", text.lower())).strip()
    if len(t) <= k:
        return [t.encode("utf-8")]
    return list({t[i:i + k].encode("utf-8") for i in range(len(t) - k + 1)})


def dedupe(con: duckdb.DuckDBPyConnection, cfg: AppConfig, new_ids: set[str]) -> tuple[int, int]:
    """Exact (normalised-text hash) + MinHash near-duplicates among substantive items.

    Items already processed are the reference set; new items are checked in date order against the reference
    and against each other, so the earliest copy is kept. Short reviews are never de-duplicated."""
    from datasketch import MinHash, MinHashLSH

    rows = con.execute(
        """SELECT item_id, text_clean, norm_hash, created_at FROM items
           WHERE label_eligible AND COALESCE(drop_reason, '') NOT IN ('duplicate', 'no_content')
           ORDER BY created_at NULLS LAST, item_id"""
    ).fetchall()
    perm = int(cfg.preprocess.get("minhash_num_perm", 128))
    threshold = float(cfg.preprocess.get("near_dup_jaccard", 0.9))
    lsh = MinHashLSH(threshold=threshold, num_perm=perm)
    sig_of: dict[str, object] = {}
    by_hash: dict[str, str] = {}
    existing = [r for r in rows if r[0] not in new_ids]
    fresh = [r for r in rows if r[0] in new_ids]
    sigs = MinHash.bulk([_shingles(r[1] or "") for r in existing + fresh], num_perm=perm)
    for (item_id, _t, h, _c), m in zip(existing, sigs[: len(existing)]):
        by_hash.setdefault(h, item_id)
        lsh.insert(item_id, m)
        sig_of[item_id] = m
    dups: list[dict] = []
    exact = near = 0
    for (item_id, _t, h, _c), m in zip(fresh, sigs[len(existing):]):
        if h in by_hash:
            dups.append({"item_id": item_id, "dup_of": by_hash[h], "drop_reason": "duplicate"})
            exact += 1
            continue
        hit = [c for c in lsh.query(m) if m.jaccard(sig_of[c]) >= threshold]  # confirm LSH candidates
        if hit:
            dups.append({"item_id": item_id, "dup_of": sorted(hit)[0], "drop_reason": "duplicate"})
            near += 1
            continue
        by_hash[h] = item_id
        lsh.insert(item_id, m)
        sig_of[item_id] = m
    _write_back(con, pd.DataFrame(dups, columns=["item_id", "dup_of", "drop_reason"]), ["dup_of", "drop_reason"])
    return exact, near


# ----------------------------------------------------------------------------- stage 2 (LLM)


class PersonName(BaseModel):
    name: str
    role: Literal["service_professional", "customer", "other"]


class RelevanceResult(BaseModel):
    relevant: bool
    relevance_reason: str = Field(max_length=300)
    country_context: Literal["india", "other_country", "unclear"]
    country_evidence: str = ""
    speaker: Literal["customer", "service_professional", "uc_official", "other"]  # uc_official: relevance-v3+
    person_names: list[PersonName] = Field(default_factory=list)
    is_diy: bool = False  # relevance-v2+: doing / asking how to do the home-service task oneself (-> `diy` alternative)


RELEVANCE_SYSTEM_V1 = """You screen public online conversations for a research project on home services in India \
(Urban Company and its alternatives). For ONE item, reply with a single JSON object and nothing else:
{"relevant": true|false,
 "relevance_reason": "<15 words or fewer>",
 "country_context": "india"|"other_country"|"unclear",
 "country_evidence": "<exact words copied from the item that place it outside India, else empty string>",
 "speaker": "customer"|"service_professional"|"other",
 "person_names": [{"name": "<as written>", "role": "service_professional"|"customer"|"other"}]}

relevant = true when the item says anything about:
- getting home services done (cleaning, AC/appliance repair, plumbing, electrical, carpentry, salon/spa/massage at \
home, pest control, painting, water purifier, domestic help, etc.) by Urban Company OR any other provider \
(local vendors, maids, other apps, building staff, DIY); or
- using a home-services app or platform: the app itself, booking, slots, rescheduling, cancellation, payment, \
pricing, refunds, warranty/redo, customer support.
Any perspective counts (customer, professional, observer).
relevant = false for: generic reactions with no service content ("nice video", "thanks", "first comment"), comments \
about the video/creator only, jokes, unrelated topics, spam or promotion, and bare job requests with no service content.

country_context: "other_country" ONLY when the item clearly places the experience outside India (a non-Indian city \
or country, or a foreign currency) and you copy those exact words into country_evidence. "india" when there are \
Indian cues or the item comes from an Indian app storefront with no contrary cue. Otherwise "unclear". Never guess.

speaker: "customer" = someone who used, booked or considered home services (including household members). \
"service_professional" = someone who does the work or works for a provider (partners, technicians, beauticians). \
"other" = job seekers, video creators, founders/employees, competitors, investors, general commenters.

person_names: every personal name of a real individual (first names, full names, nicknames). Exclude brand, company \
and app names, and placeholders in square brackets. role = "service_professional" if that person did or does the \
service work, "customer" if a customer or household member, otherwise "other".

The text may be English, Hindi or Hinglish. Square-bracket tokens like [PHONE] are already-redacted data."""

# relevance-v2 (owner-approved 2026-12-03): UC's own products relevant; DIY relevant and flagged; pure product
# shopping not relevant; non-brand comments relevant only when about getting a home service done; anyone speaking
# from their own experience of getting home services done = customer; Reddit comments get the thread title.
RELEVANCE_SYSTEM_V2 = """You screen public online conversations for a research project on home services in India \
(Urban Company and its alternatives). For ONE item, reply with a single JSON object and nothing else:
{"relevant": true|false,
 "relevance_reason": "<15 words or fewer>",
 "is_diy": true|false,
 "country_context": "india"|"other_country"|"unclear",
 "country_evidence": "<exact words copied from the item that place it outside India, else empty string>",
 "speaker": "customer"|"service_professional"|"other",
 "person_names": [{"name": "<as written>", "role": "service_professional"|"customer"|"other"}]}

relevant = true when the item says anything about:
- getting a home service done (cleaning, AC/appliance repair or servicing, plumbing, electrical, carpentry, \
salon/spa/massage at home, pest control, painting, water purifier, domestic help, etc.) by Urban Company OR any \
other provider (local vendors, maids or house help, other apps, building or society staff);
- finding, choosing, comparing, pricing or paying for a home service or provider, or the experience of one;
- doing the task oneself instead of hiring someone (DIY), e.g. cleaning one's own AC filter or fixing a tap. \
These are relevant and is_diy = true;
- using a home-services app or platform: the app itself, booking, slots, rescheduling, cancellation, payment, \
pricing, refunds, warranty/redo, customer support;
- Urban Company's own products (Native water purifiers/RO, Native smart locks, filters and refresh kits) and their \
installation, servicing, quality or warranty.
Any perspective counts (customer, professional, observer).
relevant = false for: generic reactions with no service content ("nice video", "thanks", "first comment"), comments \
about the video or creator only, jokes, unrelated topics, spam or promotion, bare job requests with no service \
content, and pure product-shopping questions not about any service (e.g. which AC brand or model to buy), EXCEPT \
Urban Company Native products, which are relevant.
is_diy = true only when the person does, or asks how to do, the home-service task themselves.

If a thread title is given, read the item as a reply within that thread: a short comment can be relevant because of \
the thread it answers.

country_context: "other_country" ONLY when the item clearly places the experience outside India (a non-Indian city \
or country, or a foreign currency) and you copy those exact words into country_evidence. "india" when there are \
Indian cues or the item comes from an Indian app storefront with no contrary cue. Otherwise "unclear". Never guess.

speaker:
- "customer" = anyone who has used, booked, considered or arranged home services for their own home (including \
household members), anyone describing or advising from their own experience of getting home services done (e.g. \
"I just call a local plumber", "find tradespeople through the hardware store"), and anyone doing the task themselves.
- "service_professional" = someone who does the work or works for a provider (partners, technicians, beauticians).
- "other" = job seekers, video creators, founders/employees, investors, competitors' staff, and commenters who show \
no experience of their own with getting home services done.

person_names: every personal name of a real individual (first names, full names, nicknames). Exclude brand, company \
and app names, and placeholders in square brackets. role = "service_professional" if that person did or does the \
service work, "customer" if a customer or household member, otherwise "other".

The text may be English, Hindi or Hinglish. Square-bracket tokens like [PHONE] are already-redacted data."""

# relevance-v3 (owner-approved 2026-12-03): v2 over-corrected speaker (prospective users, app reviewers and product
# owners became "other"). v3 = v2 relevance rules + explicit speaker rules + uc_official + stricter is_diy.
RELEVANCE_SYSTEM_V3 = """You screen public online conversations for a research project on home services in India \
(Urban Company and its alternatives). For ONE item, reply with a single JSON object and nothing else:
{"relevant": true|false,
 "relevance_reason": "<15 words or fewer>",
 "is_diy": true|false,
 "country_context": "india"|"other_country"|"unclear",
 "country_evidence": "<exact words copied from the item that place it outside India, else empty string>",
 "speaker": "customer"|"service_professional"|"uc_official"|"other",
 "person_names": [{"name": "<as written>", "role": "service_professional"|"customer"|"other"}]}

relevant = true when the item says anything about:
- getting a home service done (cleaning, AC/appliance repair or servicing, plumbing, electrical, carpentry, \
salon/spa/massage at home, pest control, painting, water purifier, domestic help, etc.) by Urban Company OR any \
other provider (local vendors, maids or house help, other apps, building or society staff);
- finding, choosing, comparing, pricing or paying for a home service or provider, or the experience of one;
- doing the task oneself instead of hiring someone (DIY), e.g. cleaning one's own AC filter or fixing a tap;
- using a home-services app or platform: the app itself, booking, slots, rescheduling, cancellation, payment, \
pricing, refunds, warranty/redo, customer support;
- Urban Company's own products (Native water purifiers/RO, Native smart locks, filters and refresh kits) and their \
installation, servicing, quality or warranty.
Any perspective counts (customer, professional, observer).
relevant = false for: generic reactions with no service content ("nice video", "thanks", "first comment"), comments \
about the video or creator only, jokes, unrelated topics, spam or promotion, bare job requests with no service \
content, and pure product-shopping questions not about any service (e.g. which AC brand or model to buy), EXCEPT \
Urban Company Native products, which are relevant.

is_diy = true only when the person does, or wants to do, the job themselves INSTEAD OF HIRING ANYONE. Booking or \
using a service (from Urban Company or anyone else) is never DIY.

If a thread title is given, read the item as a reply within that thread: a short comment can be relevant because of \
the thread it answers.

country_context: "other_country" ONLY when the item clearly places the experience outside India (a non-Indian city \
or country, or a foreign currency) and you copy those exact words into country_evidence. "india" when there are \
Indian cues or the item comes from an Indian app storefront with no contrary cue. Otherwise "unclear". Never guess.

speaker (apply in this order):
1. "uc_official" = Urban Company's own replies or support messages (e.g. "Hi [NAME], thank you for reaching out to \
us", "please share your booking ID").
2. "service_professional" = someone who does the work or works for a provider (partners, technicians, beauticians), \
or who says they want to join as one (job seekers).
3. "customer" =
   - anyone asking about, reviewing or comparing a home service or an Urban Company product as a current OR \
prospective user (e.g. "is it safe?", "do they clean the outdoor unit?", "which is better, X or Y?");
   - every Google Play or App Store reviewer, unless they say they are a professional, partner or job seeker;
   - anyone describing or advising from their own experience of getting home services done (e.g. "I just call a \
local plumber", "ask your neighbours for their handyman's number");
   - anyone doing the job themselves (DIY), and household members.
4. "other" = video creators, founders/employees speaking about the business, investors, competitors' staff, and \
commenters with no apparent own interest in getting home services done.

person_names: every personal name of a real individual (first names, full names, nicknames). Exclude brand, company \
and app names, and placeholders in square brackets. role = "service_professional" if that person did or does the \
service work, "customer" if a customer or household member, otherwise "other".

The text may be English, Hindi or Hinglish. Square-bracket tokens like [PHONE] are already-redacted data."""
assert "uc_official" in RELEVANCE_SYSTEM_V3 and "INSTEAD OF HIRING ANYONE" in RELEVANCE_SYSTEM_V3

# relevance-v4 (owner-approved 2026-12-03, final prompt version): v3 + DIY how-to comments, first-person service
# accounts, and app reviewers who clearly write as workers. Code rules in apply_code_rules() back it up.
def _v4_prompt() -> str:
    edits = [
        ("is never DIY.",
         "is never DIY. A comment on a how-to video that asks how to do a step, or describes the commenter's own "
         "attempt, is DIY and relevant (is_diy = true), even if it also criticises the video."),
        ("or who says they want to join as one (job seekers).",
         "or who says they want to join as one (job seekers). A Google Play or App Store reviewer who clearly writes "
         "as a worker (their own pay, insurance, bonus, partner ID, or company rules for partners) is "
         "service_professional even without saying \"I am a partner\"."),
        ("unless they say they are a professional, partner or job seeker;",
         "unless they say they are, or clearly write as, a professional, partner or job seeker;"),
        ("   - anyone doing the job themselves (DIY), and household members.",
         "   - anyone doing the job themselves (DIY), and household members;\n"
         "   - anyone giving a first-person account of using a service (\"I booked\", \"it cost me\"), even if they "
         "may also be the video's creator."),
    ]
    text = RELEVANCE_SYSTEM_V3
    for old, new in edits:
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    return text


RELEVANCE_SYSTEM_V4 = _v4_prompt()

RELEVANCE_PROMPTS = {"relevance-v1": RELEVANCE_SYSTEM_V1, "relevance-v2": RELEVANCE_SYSTEM_V2,
                     "relevance-v3": RELEVANCE_SYSTEM_V3, "relevance-v4": RELEVANCE_SYSTEM_V4}
RELEVANCE_SYSTEM = RELEVANCE_SYSTEM_V4  # latest (frozen after the v4 pilot check)

# Code rules applied after the model (owner-approved with v4; applied for relevance-v4 and later)
BOOKING_RE = re.compile(r"\b(?:booked|booking|bookings|UC sent|professional came)\b", re.I)


def apply_code_rules(res: "RelevanceResult", text: str, version: str) -> "RelevanceResult":
    """1) is_diy is cleared when the text mentions a booking; 2) is_diy = true forces speaker = customer."""
    if version in ("relevance-v1", "relevance-v2", "relevance-v3"):
        return res
    if res.is_diy and BOOKING_RE.search(text or ""):
        res = res.model_copy(update={"is_diy": False})
    if res.is_diy and res.speaker != "customer":
        res = res.model_copy(update={"speaker": "customer"})
    return res

SOURCE_DESC = {
    "play": "Google Play review of the Urban Company app (India storefront)",
    "appstore": "Apple App Store review of the Urban Company app (India storefront)",
    "youtube": "YouTube comment",
    "reddit": "Reddit post or comment",
    "trustpilot": "Trustpilot review",
    "mouthshut": "MouthShut review",
}


def build_prompt(source: str, title: str | None, text_clean: str, thread_title: str | None = None) -> str:
    desc = SOURCE_DESC.get(source, f"{source} post")
    ctx = ""
    if title:
        label = "Video title" if source == "youtube" else "Title"
        ctx = f"{label}: {redact_regex(normalize(title))}\n"
    if thread_title:
        ctx += f"Thread title (this item is a reply in that thread): {redact_regex(normalize(thread_title))}\n"
    return f"Source: {desc}\n{ctx}Item:\n<<<\n{text_clean}\n>>>"


def thread_titles(con: duckdb.DuckDBPyConnection, item_ids: list[str]) -> dict[str, str]:
    """Root-post title for each comment (walks parent_id up to the thread's opening post)."""
    rows = con.execute(
        "SELECT item_id, parent_id, title FROM items WHERE source NOT IN ('youtube', 'play', 'appstore', 'company_report')"
    ).fetchall()
    parent = {i: p for i, p, _ in rows}
    title = {i: t for i, _, t in rows}
    out = {}
    for i in item_ids:
        cur, seen = parent.get(i), set()
        while cur and cur in parent and parent[cur] and cur not in seen:
            seen.add(cur)
            cur = parent[cur]
        if cur and title.get(cur):
            out[i] = title[cur]
    return out


def evidence_verified(evidence: str, *texts: str | None) -> bool:
    ev = _WS.sub(" ", (evidence or "")).strip().lower()
    return bool(ev) and any(ev in _WS.sub(" ", t or "").lower() for t in texts)


def decide(res: RelevanceResult, text_clean: str, title: str | None) -> str | None:
    """drop_reason from the LLM verdict. Irrelevant first; non-India only with verbatim evidence."""
    if not res.relevant:
        return "irrelevant"
    if res.country_context == "other_country" and evidence_verified(res.country_evidence, text_clean, title):
        return "non_india"
    return None


def pending_stage2(
    con: duckdb.DuckDBPyConnection, cfg: AppConfig, reprocess: bool = False, recheck_version: str | None = None,
) -> pd.DataFrame:
    """Items the relevance stage should process.

    default: substantive survivors never checked with the current prompt version
    recheck_version: only items whose stored verdict came from that version (incl. ones it dropped), e.g. to
                     re-run the pilot on a new prompt version without touching anything else
    """
    pv = cfg.preprocess.get("relevance_prompt_version", "relevance-v1")
    cols = "item_id, source, title, text_clean, lang_detected, query_set, sample_method, created_at, person_names_json"
    if recheck_version:
        return con.execute(
            f"""SELECT {cols} FROM items WHERE label_eligible AND relevance_version = ?
                  AND COALESCE(drop_reason, '') NOT IN ('duplicate', 'no_content') ORDER BY item_id""",
            [recheck_version],
        ).df()
    cond = "" if reprocess else "AND relevance_version IS DISTINCT FROM ?"
    return con.execute(
        f"""SELECT {cols}
            FROM items WHERE label_eligible AND pp_version IS NOT NULL
              AND (drop_reason IS NULL OR (drop_reason IN ('irrelevant', 'non_india') AND ?))
              {cond}
            ORDER BY item_id""", [reprocess] + ([] if reprocess else [pv])
    ).df()


def stratum(row) -> str:
    if row["source"] == "youtube":
        return f"youtube_{row['query_set'] or 'brand'}"
    return row["source"]


def pilot_sample(pool: pd.DataFrame, cfg: AppConfig) -> pd.DataFrame:
    """Stratified pilot: fixed quota per stratum; inside each, ~hinglish_share Hindi/Hinglish first, the rest
    round-robin across sample methods (so App Store gets most_recent AND most_helpful). Deterministic."""
    pc = cfg.preprocess.get("pilot", {})
    quotas: dict[str, int] = dict(pc.get("strata", {}))
    share = float(pc.get("hinglish_share", 0.25))
    seed = int(cfg.sampling.get("seed", 42))
    if pool.empty:
        return pool
    pool = pool.assign(_stratum=pool.apply(stratum, axis=1),
                       _rank=pool["item_id"].map(lambda i: deterministic_rank(i, seed)))
    chosen: list[str] = []
    for s, n in quotas.items():
        grp = pool[pool["_stratum"] == s].sort_values("_rank")
        indic = grp[grp["lang_detected"].isin(["hinglish", "hi", "mixed"])]
        take = list(indic["item_id"][: round(n * share)])
        rest = grp[~grp["item_id"].isin(take)]
        queues = [list(g["item_id"]) for _, g in rest.groupby("sample_method", dropna=False)]
        while len(take) < n and any(queues):
            for q in queues:
                if q and len(take) < n:
                    take.append(q.pop(0))
        chosen += take
    return pool[pool["item_id"].isin(chosen)].drop(columns=["_stratum", "_rank"])


@dataclass
class _AggStats:
    """Usage merged across worker clients, in the shape RunLogger expects."""
    llm_calls: int = 0
    cache_hits: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float | None = 0.0
    unpriced_models: set = field(default_factory=set)
    large_prompts: list = field(default_factory=list)

    def merge(self, s) -> None:
        self.llm_calls += s.llm_calls
        self.cache_hits += s.cache_hits
        self.input_tokens += s.input_tokens
        self.output_tokens += s.output_tokens
        self.unpriced_models |= s.unpriced_models
        self.large_prompts += s.large_prompts
        self.cost_usd = None if (self.cost_usd is None or s.cost_usd is None) else self.cost_usd + s.cost_usd


@dataclass
class _StatsHolder:
    stats: _AggStats


def stage2(
    con: duckdb.DuckDBPyConnection, cfg: AppConfig, items: pd.DataFrame, *, provider=None, env=None,
    workers: int = 8,
) -> tuple[dict, _AggStats]:
    """Run the relevance call on `items`; write verdicts back. Returns (counts, usage)."""
    from engine.llm import LLMClient, LLMError

    pv = cfg.preprocess.get("relevance_prompt_version", "relevance-v1")
    agg = _AggStats()
    if items.empty:
        return {"processed": 0}, agg
    system = RELEVANCE_PROMPTS.get(pv)
    if system is None:
        raise ValueError(f"no relevance prompt defined for version {pv!r}")
    records = items.astype(object).where(items.notna(), None).to_dict("records")  # NaN -> None
    threads = thread_titles(con, [r["item_id"] for r in records]) if pv != "relevance-v1" else {}
    for r in records:
        r["thread_title"] = threads.get(r["item_id"])
    chunks = [records[i::workers] for i in range(max(1, min(workers, len(records))))]

    def work(chunk: list[dict]):
        cur = con.cursor()
        client = LLMClient(cur, provider=provider, env=env, config=cfg)
        out = []
        for r in chunk:
            try:
                res = client.complete_json(
                    schema=RelevanceResult, system=system,
                    user=build_prompt(r["source"], r["title"], r["text_clean"], r["thread_title"]),
                    task="relevance", prompt_version=pv, tier="fast",
                )
                out.append((r, res, None))
            except LLMError as e:
                out.append((r, None, f"{type(e).__name__}: {str(e)[:200]}"))
        model = client.model_for("fast")
        cur.close()
        return out, client.stats, model

    results, model = [], None
    with ThreadPoolExecutor(max_workers=len(chunks)) as ex:
        for out, stats, m in ex.map(work, chunks):
            results += out
            agg.merge(stats)
            model = m
    now = utcnow()
    rows, counts = [], Counter()
    for r, res, err in results:
        if err:
            counts["llm_error"] += 1
            continue
        # keep names found by earlier prompt versions too: text sent now is already redacted, so a re-run sees fewer
        res = apply_code_rules(res, r["text_clean"], pv)
        prior = json.loads(r["person_names_json"]) if r.get("person_names_json") else []
        names = prior + [n.model_dump() for n in res.person_names if n.model_dump() not in prior]
        clean = finalize_names(r["text_clean"], names)
        drop = decide(res, r["text_clean"], r["title"])
        counts[drop or "kept"] += 1
        counts[f"speaker_{res.speaker}"] += 1
        counts["is_diy"] += int(res.is_diy)
        if res.country_context == "other_country" and drop != "non_india" and res.relevant:
            counts["other_country_unverified_kept"] += 1
        rows.append({
            "item_id": r["item_id"], "text_clean": clean, "relevant": res.relevant,
            "relevance_reason": res.relevance_reason, "country_context": res.country_context,
            "country_evidence": res.country_evidence or None, "speaker": res.speaker,
            "person_names_json": json.dumps(names, ensure_ascii=False), "drop_reason": drop,
            "relevance_version": pv, "relevance_model": model, "relevance_at": now, "is_diy": res.is_diy,
        })
    df = pd.DataFrame(rows)
    _write_back(con, df, ["text_clean", "relevant", "relevance_reason", "country_context",
                          "country_evidence", "speaker", "person_names_json", "drop_reason",
                          "relevance_version", "relevance_model", "relevance_at", "is_diy"])
    if not df.empty:
        hist_df = df[["item_id", "relevance_version", "relevant", "drop_reason", "speaker", "country_context",  # noqa: F841
                      "is_diy", "relevance_reason", "relevance_model", "relevance_at"]]
        con.execute("INSERT OR REPLACE INTO relevance_history SELECT * FROM hist_df").fetchall()
    counts["processed"] = len(results)
    return dict(counts), agg


# ----------------------------------------------------------------------------- name re-scan (no LLM)
NOT_CUSTOMER_TEXT = ("company_report",)   # public earnings calls / filings: executives and analysts, not customers


def rescan_names(con: duckdb.DuckDBPyConnection, *, dry_run: bool = False) -> dict:
    """Re-apply name redaction to all stored customer text, without any LLM call:
    1. each item's own model-detected names, now case-insensitive (redact_names);
    2. every professional/customer name detected anywhere in the corpus (corpus_name_map), case-insensitive.
    Propagates the same replacements into stored derivatives that show customer text: labels.evidence_quote and
    rationale, item_themes.embedded_text, discovery_answers (answer, quotes, evidence). Returns change counts."""
    rows = con.execute(
        "SELECT item_id, source, text_clean, person_names_json FROM items WHERE text_clean IS NOT NULL "
        "AND source NOT IN (SELECT UNNEST(?))", [list(NOT_CUSTOMER_TEXT)]).fetchall()
    own = {r[0]: json.loads(r[3]) if r[3] else [] for r in rows}
    nmap = corpus_name_map(own.values())
    rx = compile_name_map(nmap)

    def fix(text, names):
        if not text:
            return text
        if names:
            text = finalize_names(text, names)
        return redact_known_names(text, nmap, rx)

    changed = []
    by_source: Counter = Counter()
    for iid, src, t, _ in rows:
        new = fix(t, own[iid])
        if new != t:
            changed.append({"item_id": iid, "text_clean": new, "norm_hash": norm_hash(new)})
            by_source[src] += 1
    out = {"items_scanned": len(rows), "names_in_corpus_map": len(nmap), "items_changed": len(changed),
           "items_changed_by_source": dict(by_source)}
    derived = {}
    for table, key, cols in (("labels", "item_id", ["evidence_quote", "rationale"]),
                             ("item_themes", "item_id", ["embedded_text"])):
        recs = con.execute(f"SELECT rowid, {key}, {', '.join(cols)} FROM {table}").fetchall()
        upd = []
        for rec in recs:
            vals = [fix(v, own.get(rec[1], [])) if rec[1] in own else v for v in rec[2:]]
            if vals != list(rec[2:]):
                upd.append((rec[0], vals))
        derived[table] = len(upd)
        if not dry_run:
            for rid, vals in upd:
                con.execute(f"UPDATE {table} SET {', '.join(c + ' = ?' for c in cols)} WHERE rowid = ?", [*vals, rid])
    recs = con.execute("SELECT question_id, answer, quotes_json, evidence_md FROM discovery_answers").fetchall()
    n_ans = 0
    for qid, *vals in recs:
        new = [redact_known_names(v, nmap, rx) for v in vals]
        if new != vals:
            n_ans += 1
            if not dry_run:
                con.execute("UPDATE discovery_answers SET answer = ?, quotes_json = ?, evidence_md = ? "
                            "WHERE question_id = ?", [*new, qid])
    derived["discovery_answers"] = n_ans
    out["derived_rows_changed"] = derived
    if not dry_run:
        _write_back(con, pd.DataFrame(changed, columns=["item_id", "text_clean", "norm_hash"]),
                    ["text_clean", "norm_hash"])
    out["changed_ids"] = [c["item_id"] for c in changed]
    return out


# ----------------------------------------------------------------------------- reporting


def summary_table(con: duckdb.DuckDBPyConnection, item_ids: list[str] | None = None) -> pd.DataFrame:
    flt, params = ("AND item_id IN (SELECT UNNEST(?))", [item_ids]) if item_ids is not None else ("", [])
    return con.execute(
        f"""SELECT source, COUNT(*) AS checked,
                   COUNT(*) FILTER (WHERE drop_reason IS NULL) AS kept,
                   COUNT(*) FILTER (WHERE drop_reason = 'irrelevant') AS dropped_irrelevant,
                   COUNT(*) FILTER (WHERE drop_reason = 'non_india') AS dropped_non_india,
                   COUNT(*) FILTER (WHERE speaker = 'customer') AS speaker_customer,
                   COUNT(*) FILTER (WHERE speaker = 'service_professional') AS speaker_pro,
                   COUNT(*) FILTER (WHERE speaker = 'uc_official') AS speaker_uc_official,
                   COUNT(*) FILTER (WHERE speaker = 'other') AS speaker_other,
                   COUNT(*) FILTER (WHERE lang_detected IN ('hinglish', 'hi', 'mixed')) AS hindi_or_hinglish
            FROM items WHERE relevance_version IS NOT NULL {flt} GROUP BY source ORDER BY source""", params
    ).df()


def main(argv: list[str] | None = None) -> int:
    from engine import db
    from engine.config import get_config, get_env
    from engine.llm import RunLogger

    ap = argparse.ArgumentParser(description="Milestone 3 preprocessing")
    ap.add_argument("--pilot", type=int, nargs="?", const=-1, help="run the LLM stage on a stratified pilot only")
    ap.add_argument("--no-llm", action="store_true", help="deterministic stage only")
    ap.add_argument("--reprocess", action="store_true", help="ignore stored versions and redo everything")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--source", help="comma-separated sources to limit the LLM stage to, e.g. reddit,trustpilot")
    ap.add_argument("--recheck", metavar="VERSION", help="re-run only items last checked with VERSION (e.g. relevance-v1)")
    ap.add_argument("--rescan-names", action="store_true", help="re-apply name redaction to stored text (no LLM)")
    ap.add_argument("--dry-run", action="store_true", help="with --rescan-names: report only")
    args = ap.parse_args(argv)

    cfg, env = get_config(), get_env()
    if args.rescan_names:
        con = db.connect()
        try:
            res = rescan_names(con, dry_run=args.dry_run)
        finally:
            con.close()
        print(json.dumps({k: v for k, v in res.items() if k != "changed_ids"}, indent=1))
        return 0
    con = db.connect()
    db.init_db(con)
    try:
        t0 = time.time()
        with RunLogger(con, "preprocess_stage1") as run:
            s1 = stage1(con, cfg, reprocess=args.reprocess)
            run.counts = {"processed": s1.processed, "no_content": s1.no_content,
                          "exact_dups": s1.exact_dups, "near_dups": s1.near_dups}
        print(f"[stage 1] processed={s1.processed} in {time.time() - t0:.0f}s | by source {dict(s1.by_source)}")
        print(f"   languages {dict(s1.languages.most_common())}")
        print(f"   no_content={s1.no_content} exact_dups={s1.exact_dups} near_dups={s1.near_dups}")
        print(f"   redaction tokens {dict(s1.redaction_tokens.most_common())}")
        if args.no_llm:
            return 0

        pool = pending_stage2(con, cfg, reprocess=args.reprocess, recheck_version=args.recheck)
        if args.source:
            pool = pool[pool["source"].isin([s.strip() for s in args.source.split(",")])]
        if args.pilot is not None:
            pool = pilot_sample(pool, cfg)
            if args.pilot > 0:
                pool = pool.head(args.pilot)
        print(f"[stage 2] items to check: {len(pool)} "
              f"(strata: {dict(Counter(pool.apply(stratum, axis=1))) if len(pool) else {}})")
        t0 = time.time()
        with RunLogger(con, "preprocess_relevance" + ("_pilot" if args.pilot is not None else "")) as run:
            counts, usage = stage2(con, cfg, pool, env=env, workers=args.workers)
            run.client = _StatsHolder(usage)
            run.counts = counts
        cost = "unknown" if usage.cost_usd is None else f"${usage.cost_usd:.4f}"
        print(f"   done in {time.time() - t0:.0f}s | {counts}")
        print(f"   LLM calls={usage.llm_calls} cache_hits={usage.cache_hits} in_tokens={usage.input_tokens} "
              f"out_tokens={usage.output_tokens} cost={cost}")
        if usage.large_prompts:
            print("   WARNING large prompts:", usage.large_prompts[:5])
        if args.pilot is not None:
            pd.set_option("display.width", 250)
            print(summary_table(con, list(pool["item_id"])).to_string(index=False))
    finally:
        con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
