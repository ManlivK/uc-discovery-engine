"""UI pass: plain-English names (one source of truth), helpers, and every public page runs without jargon.

The page tests need the local database (data/engine.duckdb) and are skipped without it.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "app"), str(ROOT)]
CB = yaml.safe_load((ROOT / "engine" / "codebook.yaml").read_text(encoding="utf-8"))
MT = yaml.safe_load((ROOT / "engine" / "metric_tree.yaml").read_text(encoding="utf-8"))
PUBLIC_VIEWS = ["overview", "customers", "path", "act", "questions", "ask", "trust"]
SNAKE = re.compile(r"\b[a-z]+_[a-z0-9_]+\b")
JARGON = re.compile(r"\b(?:v3:[A-C]\d{2}|N[1-7]|[Ii]nterview|Haiku|Sonnet|kappa|Jaccard|codebook|LLM|n_eff|label-v\d|driver_group|"
                    r"reach_balanced|item_id)\b")


def test_every_code_has_plain_name_and_description():
    for group in ("non_repeat_drivers", "repeat_drivers", "context_codes"):
        for code, info in CB[group].items():
            assert info.get("display_name") and info.get("plain_description"), f"{group}.{code}"
            assert not SNAKE.search(info["display_name"]), info["display_name"]


def test_every_value_field_group_node_and_theme_has_a_plain_name():
    d = CB["display"]
    for field, values in CB["enums"].items():
        if field in d["values"]:
            assert set(values) <= set(d["values"][field]), field
    for g in ("experience_failure", "fulfilment_failure", "nothing_went_wrong", "price"):
        assert d["driver_groups"][g]["display_name"]
    assert d["driver_groups"]["experience_failure"]["display_name"] == "Something went wrong with the service"
    for n, info in MT["nodes"].items():
        assert info.get("display_name") and info.get("plain_description"), n
    for t, info in d["themes"].items():
        assert re.fullmatch(r"v3:[A-C]\d{2}", t) and info["display_name"], t


def test_display_names_never_reach_the_labelling_prompt():
    from engine.label import _code_block
    block = _code_block(CB["non_repeat_drivers"])
    assert "display_name" not in block and CB["non_repeat_drivers"]["diy"]["display_name"] not in block


def test_name_helpers_and_plainify():
    import ui
    assert ui.code_name("went_to_local_provider") == "Used a local provider instead"
    assert ui.value_name("repeat_signal", "will_not_repeat") == "Won't book again"
    assert ui.value_name("alternatives_mentioned", ["diy", "none"]) == "Did it themselves, None mentioned"
    assert ui.value_name("is_uc_customer_experience", True) == "Yes"
    assert ui.group_name("nothing_went_wrong").startswith("Nothing went wrong")
    out = ui.plainify("Mostly `went_to_local_provider` (v3:A00); Haiku under-counts non-repeat items.")
    assert not SNAKE.search(out) and not JARGON.search(out), out
    html, order = ui.number_citations("A [ab12cd34]. B [ab12cd34, 00ff00ff].")
    assert order == ["ab12cd34", "00ff00ff"] and "<sup>[1]</sup>" in html and "<sup>[1, 2]</sup>" in html
    assert ui.pct(0.0004) == "under 0.1%" and ui.pct(0.0567) == "5.7%" and ui.pct(0.234) == "23%"
    assert ui.small_tag("3 of 4 Reddit posts; 197 of 3,653") ==         "3 of 4 (small sample, not a finding) Reddit posts; 197 of 3,653"


def test_explain_label_is_plain_sentences():
    import ui
    row = {"experience_valence": "negative", "service_category": "plumbing", "repeat_signal": "will_not_repeat",
           "non_repeat_drivers": ["pro_behaviour_or_punctuality"], "repeat_drivers": [],
           "alternatives_mentioned": ["local_vendor"], "is_redo_or_warranty_or_followup": False}
    text = " ".join(ui.explain_label(row))
    assert "bad experience" in text and "late, rude" in text and "local provider" in text
    assert not SNAKE.search(text)


def test_pipeline_is_admin_only_in_navigation():
    src = (ROOT / "app" / "Home.py").read_text(encoding="utf-8")
    assert 'public + (admin if st.session_state["is_admin"] else [])' in src
    assert 'st.query_params.get("admin") == "1"' in src          # sign-in box only with ?admin=1


def test_top_key_ignores_none_values():
    # regression: max(r, key=r.get) crashed on the themes page when a source had no rate (None)
    import ui
    assert ui.top_key({"a": None, "b": 0.2, "c": 0.1}) == "b"
    assert ui.top_key({"a": None, "b": float("nan")}) is None and ui.top_key({}) is None


def test_seven_public_pages_with_short_names():
    src = (ROOT / "app" / "Home.py").read_text(encoding="utf-8")
    titles = re.findall(r'st\.Page\([^)]*?title="([^"]+)"', src)
    public = [t for t in titles if "admin" not in t.lower()]
    assert len(public) == 7 and all(len(t) <= 24 for t in public), public


def test_short_answer_validator_rejects_bad_answers():
    from engine.short_answers import ShortAnswer, make_validator
    check = make_validator("Local vendors 136 of 3,653 (4%); Reddit 8 of 42 (19%); DIY 35%", ["Bhai ac kharab"])
    ok = ShortAnswer(short_answer="Local vendors come up in 4% of reviews. DIY is 35% on one source.",
                     implication="x.", interview_check="y.")
    assert check(ok) is None
    bad_num = ok.model_copy(update={"short_answer": "Local vendors come up in 12% of reviews. That is all."})
    assert "not in the evidence" in check(bad_num)
    small = ok.model_copy(update={"short_answer": "3 of 4 Reddit users agree. That is all."})
    assert check(small) is not None
    most = ok.model_copy(update={"short_answer": "Most reviews mention local vendors, 4%. That is all."})
    assert "most" in check(most)
    tr = ShortAnswer(short_answer=ok.short_answer, implication="x.", interview_check="y.",
                     translations=[{"quote": "invented quote", "english": "x"}])
    assert "copied exactly" in check(tr)


def test_classifier_themes_dedup_cap_and_exclusion():
    from engine.rag import MAX_THEMES, match_themes
    tbc = {"a": [("v3:A00", "Cancel", "primary"), ("v3:A02", "App", "related")],
           "b": [("v3:A02", "App", "primary"), ("v3:A09", "Human", "related"), ("v3:A10", "Scam", "related")]}
    out = match_themes(["a", "b"], tbc)
    assert len(out) <= MAX_THEMES and len({t for t, _, _ in out}) == len(out)
    assert dict((t, k) for t, _, k in out)["v3:A02"] == "primary"         # primary wins over related


@pytest.mark.skipif(not (ROOT / "data" / "engine.duckdb").exists(), reason="needs the local database")
def test_no_known_name_in_any_displayed_text():
    """Privacy: every quote or review text the app can show (labelled items, verified quotes, stored answers) is
    scanned for names known anywhere in the corpus. Includes golden item f566b6e5."""
    import json

    import duckdb

    from engine.pii import compile_name_map, corpus_name_map
    con = duckdb.connect(str(ROOT / "data" / "engine.duckdb"), read_only=True)
    try:
        names = corpus_name_map(json.loads(j) for (j,) in con.execute(
            "SELECT person_names_json FROM items WHERE person_names_json IS NOT NULL").fetchall())
        rx = compile_name_map(names)
        shown = con.execute("""SELECT i.item_id, i.text_clean, l.evidence_quote FROM items i
                               JOIN labels l ON l.item_id = i.item_id AND l.model = i.label_model
                               WHERE i.label_sample IS NOT NULL AND i.source <> 'company_report'""").fetchall()
        hits = [(iid[:8], m.group(0)) for iid, t, q in shown for s in (t, q) if s for m in rx.finditer(s)]
        answers = " ".join(a + q for a, q in con.execute("SELECT answer, quotes_json FROM discovery_answers").fetchall())
        hits += [("answers", m.group(0)) for m in rx.finditer(answers)]
        assert not hits, hits[:10]
        g, names = con.execute("SELECT text_clean, person_names_json FROM items WHERE item_id LIKE 'f566b6e5%'").fetchone()
        for part in {w.lower() for n in json.loads(names) for w in n["name"].split()}:
            assert part not in g.lower()
        # text the app or the Evidence Log shows about the engine itself (corrections, notes, answers)
        other = con.execute("""SELECT string_agg(COALESCE(ai_output, '') || ' ' || COALESCE(human_change, '') || ' ' ||
                                                COALESCE(reason, '') || ' ' || COALESCE(impact, ''), ' ')
                               FROM corrections_log""").fetchone()[0] or ""
        other += " ".join(n for (n,) in con.execute("SELECT note FROM human_labels WHERE note IS NOT NULL").fetchall())
        other += " ".join(" ".join(x or "" for x in r) for r in con.execute(
            "SELECT short_answer, implication, interview_check FROM discovery_short").fetchall())
        log = ROOT / "exports" / "ai_evidence_log.md"
        if log.exists():
            other += log.read_text(encoding="utf-8")
        leaks = [m.group(0) for m in rx.finditer(other)]
        assert not leaks, leaks[:10]
    finally:
        con.close()


@pytest.mark.skipif(not (ROOT / "data" / "engine.duckdb").exists(), reason="needs the local database")
@pytest.mark.parametrize("view", PUBLIC_VIEWS)
def test_public_page_runs_and_has_no_jargon(view):
    from streamlit.testing.v1 import AppTest
    at = AppTest.from_file(str(ROOT / "app" / "views" / f"{view}.py"), default_timeout=180)
    at.run()
    assert not at.exception, [e.value for e in at.exception]
    texts = [m.value for m in at.markdown] + [t.value for t in at.title] + [h.value for h in at.subheader] + \
            [c.value for c in at.caption] + [i.value for i in at.info]
    body = re.sub(r"<[^>]+>", " ", "\n".join(str(t) for t in texts))
    assert not SNAKE.search(body), SNAKE.findall(body)[:10]
    assert not JARGON.search(body), JARGON.findall(body)[:10]


def test_locked_database_shows_a_message_not_a_crash(monkeypatch):
    import duckdb
    from streamlit.testing.v1 import AppTest

    from engine import db

    def locked(*a, **k):
        raise duckdb.IOException("IO Error: Could not set lock on file: being used by another process")

    monkeypatch.setattr(db, "connect", locked)
    at = AppTest.from_file(str(ROOT / "app" / "views" / "overview.py"), default_timeout=120)
    at.run()
    assert not at.exception
    assert any("Data is updating" in i.value for i in at.info)


def test_snapshot_mode_is_read_only_and_uses_its_own_file(monkeypatch):
    import common
    monkeypatch.setenv("APP_SNAPSHOT", "1")
    assert common.snapshot_mode() and not common.can_write()
    assert common.data_path().name == "app_snapshot.duckdb"
    monkeypatch.delenv("APP_SNAPSHOT")
    assert common.can_write() and common.data_path().name != "app_snapshot.duckdb"


def test_snapshot_strips_raw_text_names_and_cache(tmp_path):
    from engine import db
    from engine.snapshot import build
    src = tmp_path / "e.duckdb"
    con = db.connect(src)
    db.init_db(con)
    con.execute("INSERT INTO items (item_id, source, source_type, collected_at, text_raw, text_clean, person_names_json) "
                "VALUES ('a', 'play', 'customer_voice', now(), 'Rahul came', '[PRO_NAME] came', '[{\"name\": \"Rahul\"}]')")
    con.execute("INSERT INTO llm_cache VALUES ('k', 'm', 't', 'p', 'resp', 1, 1, now())")
    con.close()
    res = build(src, tmp_path / "snap.duckdb")
    assert res == {"items": 1, "raw_text_left": 0, "names_left": 0, "llm_cache_rows": 0}
    import duckdb
    s = duckdb.connect(str(tmp_path / "snap.duckdb"), read_only=True)
    assert s.execute("SELECT text_clean FROM items").fetchone()[0] == "[PRO_NAME] came"
    s.close()


@pytest.mark.skipif(not (ROOT / "data" / "engine.duckdb").exists(), reason="needs the local database")
def test_theme_quotes_drop_off_topic_and_generic():
    import ui
    rel = ui.theme_relevance()
    items = ui.item_frame().set_index("item_id")
    kept = rel[(rel["theme_id"] == "v3:C02") & rel["keep"]]["item_id"]
    quotes = " | ".join(items.loc[i, "evidence_quote"] for i in kept)
    assert "not gonna recommend" not in quotes and "only speaks hindi" not in quotes
    assert "refused to clean" in quotes


@pytest.mark.skipif(not (ROOT / "data" / "saved_examples.json").exists(), reason="needs saved examples")
def test_paused_ai_shows_saved_examples():
    from streamlit.testing.v1 import AppTest
    for mode in ("ask", "classify"):
        at = AppTest.from_file(str(ROOT / "app" / "views" / "ask.py"), default_timeout=180)
        at.session_state["ai_paused"] = "cap"
        at.session_state["ask_mode"] = mode
        at.run()
        assert not at.exception
        assert any("Live AI is paused for this demo" in i.value for i in at.info)
        assert sum("Saved example" in m.value for m in at.markdown) == 3


@pytest.mark.skipif(not (ROOT / "data" / "engine.duckdb").exists(), reason="needs the local database")
def test_saved_examples_have_no_known_names_and_use_haiku():
    import json

    import duckdb

    from engine.pii import compile_name_map, corpus_name_map
    d = json.loads((ROOT / "data" / "saved_examples.json").read_text(encoding="utf-8"))
    assert "haiku" in d["model"].lower() and len(d["ask"]) == 3 and len(d["classify"]) == 3
    con = duckdb.connect(str(ROOT / "data" / "engine.duckdb"), read_only=True)
    try:
        rx = compile_name_map(corpus_name_map(json.loads(j) for (j,) in con.execute(
            "SELECT person_names_json FROM items WHERE person_names_json IS NOT NULL").fetchall()))
    finally:
        con.close()
    assert not [m.group(0) for m in rx.finditer(json.dumps(d, ensure_ascii=False))]
