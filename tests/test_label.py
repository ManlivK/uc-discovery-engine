"""Milestone 4: labelling tests (offline; the LLM is faked)."""

from __future__ import annotations

import json
from datetime import datetime

import pytest
import yaml

from engine import db
from engine import label as lb
from engine.collectors.base import CollectResult, Item, save
from engine.config import EnvSettings, load_config
from engine.llm import ProviderResponse

NOW = datetime(2026, 12, 1)
ENV = EnvSettings(llm_provider="fake", llm_model_fast="test-fast", llm_model_smart="test-smart")
TEXT_A = "Very good AC service but next time I will just call my local guy, he is cheaper for small jobs"
TEXT_B = "Second visit of the pest control was never scheduled, the warranty visit is not a repeat booking at all"


@pytest.fixture
def con():
    c = db.connect(":memory:")
    db.init_db(c)
    yield c
    c.close()


@pytest.fixture
def cfg():
    return load_config().model_copy(deep=True)


GOOD = dict(
    is_uc_customer_experience=True, is_about_alternative_provider=False, service_category="ac_appliance_repair",
    categories_mentioned=["ac_appliance_repair"], city="unknown", city_tier="unknown", household_type=["unknown"],
    acquisition_channel="unknown", customer_tenure_hint="unknown", journey_stage=["next_need"], need_mode="unknown",
    need_recurrence="unknown", need_cadence=None, context_codes=[], life_event_type=None, experience_valence="positive",
    repeat_signal="will_not_repeat", is_redo_or_warranty_or_followup=False, repeat_drivers=[],
    non_repeat_drivers=["went_to_local_provider", "small_job_below_minimum"], alternatives_mentioned=["local_vendor"],
    competitor_names=[], post_service_expectations=[], evidence_quote="next time I will just call my local guy",
    confidence=0.8, rationale="Happy but will use a local provider for small jobs.",
)


def add(con, cfg, rows):
    items = [Item(item_id=i, source=s, source_type="customer_voice", collected_at=NOW, created_at=NOW, text_raw=t,
                  text_clean=t, is_short=False, label_eligible=True, rating=r) for i, s, t, r in rows]
    save(con, CollectResult(source="t", method="t", items=items), cfg)


@pytest.fixture
def fewshot_file(tmp_path, con, cfg):
    add(con, cfg, [("fs1", "play", TEXT_A, 4.0)])
    p = tmp_path / "fs.yaml"
    p.write_text(yaml.safe_dump({"examples": [{"item_id": "fs1", "why": "t", "label": GOOD}]}), encoding="utf-8")
    return p


class Fake:
    """Replies by content: the first key found in the user prompt picks the reply (default: GOOD)."""
    name = "fake"

    def __init__(self, by_keyword=None):
        self.by_keyword, self.calls, self.cache_flags = by_keyword or {}, 0, []

    def generate(self, *, model, system, user, max_tokens, temperature, cache_system=False):
        self.calls += 1
        self.cache_flags.append(cache_system)
        first = self.calls == 1
        reply = next((v for k, v in self.by_keyword.items() if k in user), GOOD)
        return ProviderResponse(json.dumps(reply), 50, 300,
                                cache_write_tokens=4000 if first else 0, cache_read_tokens=0 if first else 4000)


def test_codebook_complete_and_constraint_rule():
    cb = lb.load_codebook()
    for code in ("built_own_local_network", "contacted_same_pro_directly", "wants_same_or_chosen_professional",
                 "category_narrowing", "failed_cross_category_trial", "small_job_below_minimum",
                 "rigid_scope_vs_flexible_local", "language_or_communication_mismatch", "festive_or_peak_unavailability",
                 "service_not_available_in_city", "post_service_failure_or_after_sales",
                 "support_unreachable_or_chat_loop"):
        assert code in cb.non_repeat, code
    assert set(cb.context) == {"life_event_trigger", "booking_for_someone_else",
                               "deterred_by_public_video_or_reputation"}   # v2: acquisition context, never ranked
    assert cb.context["deterred_by_public_video_or_reputation"]["rank_as_opportunity"] is False
    assert "instahelp" in cb.enums["service_category"] and "regular_cleaning" in cb.enums["service_category"]
    flagged = {c for c, v in cb.non_repeat.items() if v["constraint_flag"]}
    assert flagged == {"price_perceived_high", "quality_issue", "pro_behaviour_or_punctuality", "damage_or_safety",
                       "slot_or_availability_issue", "festive_or_peak_unavailability",
                       "unfair_payment_or_cancellation_terms"}   # v2: fee terms are pricing (owner confirmed)
    assert not cb.non_repeat["uc_seen_as_premium_or_special_occasion_only"]["constraint_flag"]
    assert cb.non_repeat["contacted_same_pro_directly"]["customer_side_lever"] == "rebook favourite professional in-app"


def test_validator_rejects_unknown_codes_and_values():
    check = lb.make_validator(lb.load_codebook())
    assert check(lb.LabelResult(**GOOD)) is None
    bad = lb.LabelResult(**{**GOOD, "non_repeat_drivers": ["made_up_code"], "service_category": "car_wash"})
    msg = check(bad)
    assert "made_up_code" in msg and "car_wash" in msg
    assert "life_event_type" in check(lb.LabelResult(**{**GOOD, "context_codes": ["life_event_trigger"]}))


@pytest.mark.parametrize("quote, ok", [
    ("next time I will just call my local guy", True),
    ("Next time  I will just call my local guy,", True),       # whitespace / case / punctuation tolerant
    ("next time I will just call my locl guy", True),           # small typo: fuzzy >= 0.9
    ("next time I will call my local guy", False),              # a dropped word scores ~85: not verbatim enough
    ("I will never book again", False),
    (" ".join(["word"] * 26), False),                           # > 25 words
])
def test_verify_quote(quote, ok):
    assert lb.verify_quote(quote, TEXT_A)[0] is ok


def test_redo_never_counts_as_repeat_and_nodes_derived():
    cb = lb.load_codebook()
    r = lb.LabelResult(**{**GOOD, "is_redo_or_warranty_or_followup": True, "repeat_signal": "repeated",
                          "non_repeat_drivers": ["app_or_booking_friction"]})
    out, raw = lb.apply_rules(r)
    assert out.repeat_signal == "unknown" and raw == "repeated"
    assert lb.derive_nodes(cb, out) == ["N2", "N7"]
    assert lb.derive_nodes(cb, lb.LabelResult(**GOOD)) == ["N6", "N7"]


def test_label_items_requote_flags_and_cache(con, cfg, fewshot_file):
    add(con, cfg, [("a", "play", TEXT_A, 5.0), ("b", "play", TEXT_B, 1.0)])
    bad_quote = {**GOOD, "evidence_quote": "this text is not there at all"}
    prov = Fake({"Second visit": bad_quote})  # item b: wrong quote, re-ask, still wrong -> quote_unverified
    items = lb.fetch_items(con, ["a", "b"])
    st = lb.label_items(con, cfg, items, model="test-fast", run_tag="t", provider=prov, env=ENV, workers=1,
                        fewshot_path=fewshot_file)
    assert st.items == 2 and st.requotes == 1 and st.quote_unverified == 1 and prov.calls == 3
    assert all(prov.cache_flags)
    assert st.cache_write_tokens == 4000 and st.cache_read_tokens == 8000
    rows = dict(con.execute("SELECT item_id, quote_status FROM labels").fetchall())
    assert rows == {"a": "verified", "b": "quote_unverified"}
    nodes = con.execute("SELECT metric_node FROM labels WHERE item_id='a'").fetchone()[0]
    assert nodes == ["N6", "N7"]


def test_code_frequency_per_source_and_all(con, cfg, fewshot_file):
    add(con, cfg, [("a", "play", TEXT_A, 5.0), ("c", "reddit", TEXT_A + " again", None)])
    prov = Fake({"again": {**GOOD, "non_repeat_drivers": ["built_own_local_network"]}})
    lb.label_items(con, cfg, lb.fetch_items(con, ["a", "c"]), model="m", run_tag="t", provider=prov, env=ENV,
                   workers=1, fewshot_path=fewshot_file)
    df = lb.code_frequency(con, model="m", prompt_version=lb.load_codebook().prompt_version,
                           field_name="non_repeat_drivers")
    assert "ALL (n=2)" in df.columns and "play (n=1)" in df.columns and "reddit (n=1)" in df.columns
    row = df[df["value"] == "went_to_local_provider"].iloc[0]
    assert row["ALL (n=2)"] == 1 and row["play (n=1)"] == 1


def test_cost_includes_cache_tokens(cfg):
    from engine.llm import UsageStats
    s = UsageStats()
    s.add_cost(cfg, "claude-sonnet-5-5", 100, 200, cache_write=1000, cache_read=4000)
    expected = (100 * 2.0 + 200 * 10.0 + 1000 * 2.0 * 1.25 + 4000 * 0.20) / 1_000_000   # Sonnet read $0.20/MTok
    assert s.cost_usd == pytest.approx(expected)


def test_driver_groups_match_owner_mapping():
    cb = lb.load_codebook()
    g = cb.driver_groups()
    assert sorted(g["fulfilment_failure"]) == sorted(["app_or_booking_friction", "slot_or_availability_issue",
                                                       "festive_or_peak_unavailability", "service_not_available_in_city",
                                                       "last_minute_cancel_or_reschedule_without_notice",
                                                       "paid_but_not_delivered", "instahelp_promise_unmet",
                                                       "service_scope_misrepresented"])  # v2
    assert sorted(g["price"]) == sorted(["price_perceived_high", "unfair_payment_or_cancellation_terms",
                                         "opaque_terms_or_charges"]) and g["other"] == ["other_emergent"]
    assert "language_or_communication_mismatch" in g["nothing_went_wrong"] and len(g["nothing_went_wrong"]) == 16
    assert "failed_cross_category_trial" in g["experience_failure"]
    assert {"distrust_or_scam_perception", "product_purchase_dissatisfaction"} <= set(g["experience_failure"])  # v2
    assert g["out_of_scope"] == ["partner_welfare_concern"]
    assert "partner_welfare_concern" not in cb.opportunity_codes()


def test_codebook_v2_versions():
    cb = lb.load_codebook()
    assert cb.version == "codebook-v2" and cb.prompt_version == "label-v2" and cb.labels_version == "label-v1"
    for code in ("distrust_or_scam_perception", "paid_but_not_delivered",
                 "last_minute_cancel_or_reschedule_without_notice", "partner_welfare_concern"):
        assert cb.non_repeat[code]["added_in"] == "codebook-v2" and cb.non_repeat[code]["aliases"]
