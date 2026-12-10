"""Milestone 3: PII redaction unit tests (things that must be redacted, and things that must NOT be)."""

from __future__ import annotations

import pytest

from engine.pii import redact_names, redact_regex


@pytest.mark.parametrize("text, token", [
    ("call me on 9876543210 please", "[PHONE]"),
    ("my number +91 98765 43210", "[PHONE]"),
    ("whatsapp 91-9876543210", "[PHONE]"),
    ("ph 098765-43210", "[PHONE]"),
    ("ph 987-654-3210 anytime", "[PHONE]"),
    ("mail me at priya.s@example.com", "[EMAIL]"),
    ("see https://instagram.com/someone_123 for pics", "[URL]"),
    ("@rahul_k123 thanks bro", "[HANDLE]"),
    ("my order id is UC12345678 still pending", "[ORDER_ID]"),
    ("booking #AB-99812 cancelled", "[ORDER_ID]"),
    ("ticket number 2024110345 not resolved", "[ORDER_ID]"),
    ("flat no 304 in our society", "[ADDRESS]"),
    ("house no. 12/B near the park", "[ADDRESS]"),
    ("we live on 5th cross, near temple", "[ADDRESS]"),
    ("address 12 MG Road please", "[ADDRESS]"),
    ("pincode 560034 not serviceable", "[ADDRESS]"),
    ("Bengaluru 560102 area", "[ADDRESS]"),
    ("we are in Sector 62 Noida", "[ADDRESS]"),
    ("the technician named Rahul was late", "[PRO_NAME]"),
    ("my name is Anjali Mehta and I booked", "[NAME]"),
    ("Mr. Sharma came on time", "[NAME]"),
    ("the technician Mr. Shravan fixed it", "[PRO_NAME]"),
    ("partner Mr Angad was very nice", "[PRO_NAME]"),
])
def test_redacts(text, token):
    out = redact_regex(text)
    assert token in out, out


@pytest.mark.parametrize("text", [
    "AC service cost ₹1,499 which is too much",
    "paid Rs 1499 for deep cleaning",
    "paid Rs. 15000 for painting",
    "booked on 2026-05-01 and again 12/06/2026",
    "since 2024 I use it",
    "1.5 ton AC gas refill",
    "5 star service, 10/10",
    "I booked 3 times this year",
    "ordered 2 services, booking was easy",
    "call 1800 123 4567 support line",  # toll-free company number, not personal
    "the 5th time I used it",
    "main issue was delay",
    "deep cleaning in Bangalore was good",
    "the technician called me two hours before",
    "professional called and cancelled",
    "this is Bangalore Central location",
    "Dr Fixit waterproofing was used",
])
def test_does_not_redact(text):
    assert redact_regex(text) == text


def test_handles_do_not_eat_emails():
    out = redact_regex("write to a.b@example.com or @someone")
    assert out == "write to [EMAIL] or [HANDLE]"


def test_role_aware_name_redaction():
    text = "Rahul did the AC service, I asked for Rahul again. My wife Priya booked it."
    out = redact_names(text, [("Rahul", "service_professional"), ("Priya", "customer")])
    assert out == "[PRO_NAME] did the AC service, I asked for [PRO_NAME] again. My wife [NAME] booked it."


def test_name_redaction_full_and_parts_and_safety():
    text = "Sunita Devi was great. Sunita came again. Urban Company app. Lucky me, lucky day"
    out = redact_names(text, [("Sunita Devi", "service_professional"), ("Urban Company", "other"),
                              ("Lucky", "customer")])
    assert out.startswith("[PRO_NAME] was great. [PRO_NAME] came again. Urban Company app.")
    assert "lucky day" in out  # lowercase common word untouched


def test_name_redaction_does_not_touch_tokens():
    assert redact_names("[NAME] and [PRO_NAME]", [("NAME", "customer"), ("PRO_NAME", "other")]) == "[NAME] and [PRO_NAME]"


def test_names_false_skips_name_patterns():
    assert redact_regex("Mr. Sharma came, call 9876543210", names=False) == "Mr. Sharma came, call [PHONE]"


def test_lowercase_names_are_redacted():
    # golden item f566b6e5: the model returned capitalised names, the comment was typed in lower case
    text = "mein usko repeat kiya ramesh sinha kavita joshi usko brainwashed karke"
    out = redact_names(text, [("Ramesh", "service_professional"), ("Sinha", "service_professional"),
                              ("Kavita Joshi", "service_professional")])
    assert "ramesh" not in out and "sinha" not in out and "kavita" not in out and "joshi" not in out
    assert out.count("[PRO_NAME]") == 3
    assert redact_names("RAMESH came", [("Ramesh", "customer")]) == "[NAME] came"
    assert redact_names("lucky day", [("Lucky", "customer")]) == "lucky day"   # common word: case-sensitive only


def test_corpus_name_map_catches_names_in_other_items():
    from engine.pii import corpus_name_map, redact_known_names
    nmap = corpus_name_map([[{"name": "Zorvan Pell", "role": "service_professional"}],
                            [{"name": "Wife", "role": "customer"}, {"name": "Quillon Marsh", "role": "other"}]])
    assert redact_known_names("zorvan good service", nmap) == "[PRO_NAME] good service"
    assert "wife" not in nmap and "kumar" not in nmap and "quillon" not in nmap   # stop words, surnames, 'other' role


def test_rescan_names_updates_text_and_quotes():
    import json

    from engine import db
    from engine.preprocess import rescan_names
    con = db.connect(":memory:")
    db.init_db(con)
    rows = [("a", "youtube", "repeat kiya ramesh sinha", [{"name": "Ramesh Sinha", "role": "service_professional"}]),
            ("b", "play", "Great service by ramesh", []),
            ("c", "company_report", "Thank you, Ramesh.", [])]
    for iid, src, t, names in rows:
        con.execute("INSERT INTO items (item_id, source, source_type, collected_at, text_clean, person_names_json) "
                    "VALUES (?, ?, 'customer_voice', now(), ?, ?)", [iid, src, t, json.dumps(names)])
    con.execute("INSERT INTO labels (item_id, prompt_version, model, labelled_at, evidence_quote) "
                "VALUES ('a', 'p', 'm', now(), 'repeat kiya ramesh sinha')")
    res = rescan_names(con)
    assert res["items_changed"] == 2 and res["derived_rows_changed"]["labels"] == 1
    got = dict(con.execute("SELECT item_id, text_clean FROM items").fetchall())
    assert got == {"a": "repeat kiya [PRO_NAME]", "b": "Great service by [PRO_NAME]", "c": "Thank you, Ramesh."}
    assert rescan_names(con)["items_changed"] == 0          # idempotent


def test_app_never_reads_raw_text():
    from pathlib import Path
    for p in Path(__file__).resolve().parent.parent.joinpath("app").rglob("*.py"):
        assert "text_raw" not in p.read_text(encoding="utf-8"), p
