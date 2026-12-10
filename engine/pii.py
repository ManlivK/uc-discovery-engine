"""PII redaction (Section 4 / 7a): deterministic regex pass + role-aware name replacement.

Replacement tokens:
  [EMAIL] [PHONE] [URL] [HANDLE] [ADDRESS] [ORDER_ID] [NAME] [PRO_NAME]

The regex pass runs on every item. Personal names that regex cannot catch (e.g. "Rahul was great") are
returned by the Milestone 3 LLM call with a role, and `redact_names` replaces them: service professionals'
names become [PRO_NAME] (so "same professional" signals survive), everyone else's [NAME].

Deliberately NOT redacted: prices (₹1,499 / Rs 1499), dates, years, ratings, appliance sizes ("1.5 ton"),
toll-free/company numbers (1800...), city and locality names on their own.
"""

from __future__ import annotations

import re
from typing import Iterable

from engine.collectors.base import BRAND_RE

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
URL_RE = re.compile(r"\b(?:https?://|www\.)\S+", re.I)
# Indian mobile numbers: optional +91 / 91 / 0 prefix, 10 digits starting 6-9, common separators
PHONE_RE = re.compile(r"(?<![\d₹.,])(?:\+?91[\s-]?|0)?[6-9]\d{2}[\s-]?\d{3}[\s-]?\d{4}(?![\d.,]*\d)|(?<![\d₹.,])(?:\+?91[\s-]?|0)?[6-9]\d{4}[\s-]\d{5}(?!\d)")
HANDLE_RE = re.compile(r"(?<![\w.@])@[A-Za-z0-9_.\-]{2,}")

_ROLE_WORDS = (r"technician|professional|pro|partner|guy|beautician|cleaner|electrician|plumber|carpenter|worker|"
               r"staff|boy|lady|uncle|bhaiya|bhai|didi|aunty|expert|therapist|painter|agent|executive")
# Role/verb words are case-insensitive, but the name itself must be capitalised (so "called me" is not a name)
_NAME = r"[A-Z][a-zA-Z]+(?:\s[A-Z][a-zA-Z]+)?"
PRO_NAMED_RE = re.compile(
    rf"\b((?i:{_ROLE_WORDS})\s+(?i:named|called|name was|name is|by name|whose name (?:is|was))\s+)({_NAME})"
)
NAME_INTRO_RE = re.compile(rf"\b((?i:my name is|i am called)\s+)({_NAME})")
HONORIFIC_RE = re.compile(rf"\b((?:Mr|Mrs|Ms|Miss|Shri|Smt)\.?\s+)({_NAME})")
_ROLE_NEAR = re.compile(rf"(?i:\b(?:{_ROLE_WORDS})\b)[^.!?]{{0,25}}$")

ORDER_ID_RE = re.compile(
    r"\b((?:order|booking|ticket|request|complaint|reference|ref)\s*(?:id|no\.?|number|#)?\s*(?:is|was)?\s*[:#\-]?\s*)"
    r"((?=[A-Za-z0-9\-]*\d)[A-Za-z0-9][A-Za-z0-9\-]{5,})\b",
    re.I,
)

_CITIES = (r"Bangalore|Bengaluru|Mumbai|Delhi|New Delhi|Pune|Hyderabad|Chennai|Gurgaon|Gurugram|Noida|Kolkata|"
           r"Ahmedabad|Jaipur|Lucknow|Chandigarh|Indore|Thane|Navi Mumbai|Ghaziabad|Faridabad")
ADDRESS_RES = [
    re.compile(r"\b(?:pin\s*code|pincode|pin)\s*[:\-]?\s*[1-9]\d{2}\s?\d{3}\b", re.I),
    re.compile(rf"\b(?:{_CITIES})\s*[,\-]?\s*[1-9]\d{{2}}\s?\d{{3}}\b"),
    re.compile(r"\b(?:flat|house|h\.?\s?no|plot|door\s?no|apt|apartment|villa|tower|wing)\.?\s*(?:no\.?|number|#)?\s*[:\-]?\s*"
               r"[A-Za-z]?-?\d+[A-Za-z]?(?:\s?[/-]\s?\d+[A-Za-z]?)*\b", re.I),
    re.compile(r"\b\d+(?:st|nd|rd|th)\s+(?:cross|main|block|stage|phase|floor)(?:\s+road)?\b", re.I),
    re.compile(r"\b\d{1,4}[A-Za-z]?,?\s+(?:[A-Z][A-Za-z]+\s){1,3}(?:Road|Rd|Street|St|Marg|Nagar|Layout|Colony|Lane|Enclave|Vihar)\b"),
    re.compile(r"\bsector\s*-?\s*\d{1,3}[A-Z]?\b", re.I),
]


def redact_name_patterns(t: str) -> str:
    """Regex name fallback. A name right after a service role word ("technician Mr. X") becomes [PRO_NAME]."""
    t = PRO_NAMED_RE.sub(lambda m: m.group(1) + "[PRO_NAME]", t)
    t = NAME_INTRO_RE.sub(lambda m: m.group(1) + "[NAME]", t)

    def hon(m: re.Match) -> str:
        pro = _ROLE_NEAR.search(t[max(0, m.start() - 30): m.start()])
        return m.group(1) + ("[PRO_NAME]" if pro else "[NAME]")

    return HONORIFIC_RE.sub(hon, t)


def redact_regex(text: str | None, names: bool = True) -> str:
    """Deterministic PII pass. Order matters: emails before handles, URLs before everything else.

    names=False skips the name patterns, for substantive items whose names are first handled role-aware by the
    LLM stage (the regex fallback runs after it)."""
    if not text:
        return text or ""
    t = URL_RE.sub("[URL]", text)
    t = EMAIL_RE.sub("[EMAIL]", t)
    t = HANDLE_RE.sub("[HANDLE]", t)
    t = ORDER_ID_RE.sub(lambda m: m.group(1) + "[ORDER_ID]", t)
    t = PHONE_RE.sub("[PHONE]", t)
    for rx in ADDRESS_RES:
        t = rx.sub("[ADDRESS]", t)
    return redact_name_patterns(t) if names else t


_NOT_NAMES = {"uc", "urban", "company", "google", "apple", "youtube", "india", "sir", "madam", "mam", "maam", "bhai",
              "bhaiya", "didi", "uncle", "aunty", "name", "pro_name"}


# Names that are also everyday English/Hinglish words: matched case-sensitively only (see redact_names).
COMMON_WORD_NAMES = {
    "lucky", "sunny", "happy", "rose", "lily", "joy", "hope", "grace", "faith", "will", "bill", "mark", "max", "ray",
    "jay", "sky", "star", "king", "raja", "rani", "sona", "pooja", "puja", "ram", "dev", "deep", "jeet", "jay",
    "amar", "prem", "pyaar", "pyar", "khushi", "asha", "kiran", "sagar", "suraj", "chand", "moti", "heera", "raj",
    "nik", "sam", "pat", "don", "ben", "dawn", "summer", "honey", "baby", "babu", "munna", "guddu", "pappu", "chotu",
    "bunty", "pinky", "rocky", "golu", "sweety", "angel", "prince", "victor",
    "may", "june", "april", "art", "bob", "rich", "frank", "gene", "long", "young", "white", "black", "green", "brown",
}


def _name_variants(name: str) -> list[str]:
    """The full name plus its capitalised parts (so 'Rahul' alone is caught when the model returned 'Rahul Sharma')."""
    name = name.strip().strip(".,!?\"'")
    if len(name) < 2 or name.lower() in _NOT_NAMES or BRAND_RE.search(name) or "[" in name:
        return []
    out = [name]
    parts = name.split()
    if len(parts) > 1:
        out += [p for p in parts if len(p) >= 3 and p[0].isupper() and p.lower() not in _NOT_NAMES]
    return out


def redact_names(text: str, names: Iterable[tuple[str, str]]) -> str:
    """Replace model-identified names. `names` = (name, role); role 'service_professional' -> [PRO_NAME].

    Matching is whole-word on the form the model returned, plus its capitalised, lower-case and upper-case forms
    (reviews are often typed in lower case: "ramesh sinha" when the model returned "Ramesh", "Sinha"). A name that
    is also a common word ("Lucky", "Sunny", "Pooja" = worship) is only replaced in the form the model returned
    and its capitalised form, so "lucky" or "puja" as ordinary words survive.
    """
    pairs: list[tuple[str, str]] = []
    for name, role in names:
        token = "[PRO_NAME]" if role == "service_professional" else "[NAME]"
        for v in _name_variants(name):
            pairs.append((v, token))
            if v[0].islower():
                pairs.append((v[0].upper() + v[1:], token))
            if v.lower() not in COMMON_WORD_NAMES and not any(p in COMMON_WORD_NAMES for p in v.lower().split()):
                pairs += [(v.lower(), token), (v.upper(), token)]
    for v, token in sorted(set(pairs), key=lambda p: -len(p[0])):  # longest first
        text = re.sub(rf"(?<![\w\[]){re.escape(v)}(?![\w\]])", token, text)
    return text


# ----------------------------------------------------------------------------- corpus-wide name pass
# Words the model once returned as a "name" that are everyday words, places or bare surnames; never matched corpus-wide.
CORPUS_STOP = {"wife", "bell", "push", "kari", "karan", "harsh", "samay", "mistry", "islam", "sony", "shiva", "laxmi",
               "devi", "singh", "kumar", "khan", "yadav", "malik", "sahu", "ghosh", "bhal", "sharma", "gupta", "verma",
               "mishra", "patel", "reddy", "das", "jain", "shah", "ameen", "gopal"}
CORPUS_ROLES = ("service_professional", "customer")   # 'other' = public figures, creators, brands: not corpus-wide


def corpus_name_map(name_lists: Iterable[list[dict]]) -> dict[str, str]:
    """Lower-cased name form -> token, from every item's model-detected names (professional/customer roles only).

    Used to catch the same person's name in items where the model did not list it (and in short reviews, which never
    go to the model): "Great service by zorvan"."""
    out: dict[str, str] = {}
    for names in name_lists:
        for n in names or []:
            if n.get("role") not in CORPUS_ROLES:
                continue
            token = "[PRO_NAME]" if n["role"] == "service_professional" else "[NAME]"
            for v in _name_variants(n["name"]):
                low = v.lower()
                if len(low) >= 4 and low not in COMMON_WORD_NAMES and low not in CORPUS_STOP:
                    out.setdefault(low, token)
    return out


def compile_name_map(name_map: dict[str, str]) -> re.Pattern | None:
    if not name_map:
        return None
    alts = "|".join(re.escape(n) for n in sorted(name_map, key=len, reverse=True))
    return re.compile(rf"(?<![\w\[])({alts})(?![\w\]])", re.I)


def redact_known_names(text: str | None, name_map: dict[str, str], rx: re.Pattern | None = None) -> str | None:
    """Case-insensitive whole-word replacement of corpus-known names (see corpus_name_map)."""
    if not text or not name_map:
        return text
    rx = rx or compile_name_map(name_map)
    return rx.sub(lambda m: name_map[m.group(1).lower()], text)
