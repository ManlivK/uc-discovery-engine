"""Milestone 8: golden-set sampler and blind labelling (synthetic data)."""

from __future__ import annotations

import pandas as pd
import pytest

from engine import validation as va


def fake_pool(n=300):
    srcs = list(va.SOURCE_QUOTA)
    rows = []
    for k in range(n):
        rows.append({"item_id": f"i{k:03d}", "row_group": srcs[k % len(srcs)], "hinglish": k % 7 == 0,
                     "happy_no_repeat": k % 5 == 0, "service_category": ["plumbing", "salon_women", "painting"][k % 3],
                     "repeat_signal": ["unknown", "will_not_repeat"][k % 2],
                     "experience_valence": ["negative", "positive", "mixed"][k % 3]})
    return pd.DataFrame(rows)


def test_select_golden_meets_quotas():
    sel = va.select_golden(fake_pool())
    assert len(sel) == 20 and sel["item_id"].is_unique
    assert sel["row_group"].value_counts().to_dict() == va.SOURCE_QUOTA
    assert sel["hinglish"].sum() >= 5 and sel["happy_no_repeat"].sum() >= 5
    assert set(sel["stratum"]) <= {"hinglish", "happy_no_repeat", "diversity"}


def test_select_golden_is_deterministic():
    assert va.select_golden(fake_pool())["item_id"].tolist() == va.select_golden(fake_pool())["item_id"].tolist()


def test_field_options_use_codes_the_stored_labels_could_use():
    opts = va.field_options()
    assert len(va.FIELDS) == 9
    assert "went_to_local_provider" in opts["non_repeat_drivers"]
    assert "distrust_or_scam_perception" not in opts["non_repeat_drivers"]   # codebook-v2 code: not in label-v1


def test_golden_items_view_is_blind():
    import inspect
    src = inspect.getsource(va.golden_items)
    assert "labels" not in src.split('"""', 2)[2]          # the blind view never joins the labels table


def test_save_human_label_validates(tmp_path):
    from engine import db
    con = db.connect(":memory:")
    db.init_db(con)
    con.execute("INSERT INTO golden_set VALUES ('g1', 'diversity', now())")
    good = {"is_uc_customer_experience": True, "service_category": "plumbing", "experience_valence": "positive",
            "repeat_signal": "unknown", "is_redo_or_warranty_or_followup": False, "need_mode": "unknown",
            "non_repeat_drivers": ["went_to_local_provider"], "repeat_drivers": [], "alternatives_mentioned": ["none"]}
    va.save_human_label(con, "g1", good)
    assert va.human_label(con, "g1")["non_repeat_drivers"]["value"] == ["went_to_local_provider"]
    with pytest.raises(AssertionError):
        va.save_human_label(con, "g1", {**good, "service_category": "car_wash"})
    with pytest.raises(ValueError):
        va.save_human_label(con, "not_golden", good)
    va.save_note(con, "g1", "service_category", "AI missed the plumber")
    assert va.human_label(con, "g1")["service_category"]["note"] == "AI missed the plumber"


def test_cohen_kappa_and_jaccard():
    assert va.cohen_kappa(["a", "b", "a", "b"], ["a", "b", "a", "b"]) == pytest.approx(1.0)
    assert va.cohen_kappa(["a", "a", "b", "b"], ["a", "b", "a", "b"]) == pytest.approx(0.0)
    assert va.cohen_kappa([], []) is None
    assert va.jaccard([], []) == 1.0 and va.jaccard(["x", "y"], ["y", "z"]) == pytest.approx(1 / 3)


def test_agreement_report_on_synthetic_golden_set():
    import json as _json

    from engine import db
    con = db.connect(":memory:")
    db.init_db(con)
    base = {"is_uc_customer_experience": True, "service_category": "plumbing", "experience_valence": "positive",
            "repeat_signal": "unknown", "is_redo_or_warranty_or_followup": False, "need_mode": "unknown",
            "non_repeat_drivers": ["went_to_local_provider"], "repeat_drivers": [], "alternatives_mentioned": ["none"]}
    for k in range(4):
        iid = f"g{k}"
        con.execute("INSERT INTO items (item_id, source, source_type, collected_at, text_clean, label_model) "
                    "VALUES (?, 'play', 'customer_voice', now(), 'some text', 'm')", [iid])
        ai = {**base, "experience_valence": "negative" if k == 0 else "positive",
              "non_repeat_drivers": [] if k == 1 else ["went_to_local_provider"]}
        cols = ", ".join(ai)
        con.execute(f"INSERT INTO labels (item_id, prompt_version, model, labelled_at, {cols}) VALUES (?, 'p', 'm', now(), "
                    + ", ".join("?" * len(ai)) + ")", [iid, *ai.values()])
        con.execute("INSERT INTO golden_set VALUES (?, 'diversity', now())", [iid])
        va.save_human_label(con, iid, base)
    ag = va.agreement(con)
    assert ag["n_items"] == 4
    assert ag["fields"]["experience_valence"]["agreement"] == pytest.approx(0.75)
    assert ag["fields"]["non_repeat_drivers"]["exact_agreement"] == pytest.approx(0.75)
    assert ag["fields"]["non_repeat_drivers"]["per_label"]["went_to_local_provider"]["recall"] == pytest.approx(0.75)
    assert {d["field"] for d in ag["disagreements"]} == {"experience_valence", "non_repeat_drivers"}
    md = va.agreement_markdown(ag)
    assert "Confusion matrix: experience_valence" in md and "Every disagreement (2)" in md
    _json.dumps(ag, default=str)


def test_compare_runs_strict_sets_and_jaccard():
    a = [{"item_id": "x", **{f: ([] if k == "multi" else None) for f, k in va.FIELDS}}]
    b = [{**a[0], "non_repeat_drivers": ["diy"]}]
    r = va.compare_runs(a, b)
    assert r["fields"]["non_repeat_drivers"]["stable"] == 0 and r["fields"]["service_category"]["stable"] == 1
    assert r["fields"]["non_repeat_drivers"]["mean_jaccard"] == 0 and r["all_fields_stable"] == 0


def test_evidence_log_docx(tmp_path):
    from engine.evidence_log import to_docx
    md = "# Title\n\nSome **bold** text.\n\n- a bullet\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n> a quote\n"
    p = tmp_path / "x.docx"
    to_docx(md, p)
    from docx import Document
    d = Document(str(p))
    assert d.tables[0].cell(1, 1).text == "2" and any("bold" in para.text for para in d.paragraphs)


def test_none_and_empty_are_the_same_in_multi_fields():
    assert va.norm_multi(["none"]) == [] and va.norm_multi(None) == [] and va.norm_multi(["diy", "none"]) == ["diy"]
    a = [{"item_id": "x", **{f: ([] if k == "multi" else None) for f, k in va.FIELDS}}]
    b = [{**a[0], "alternatives_mentioned": ["none"]}]
    r = va.compare_runs(a, b)
    assert r["fields"]["alternatives_mentioned"]["stable"] == 1 and r["fields"]["alternatives_mentioned"]["mean_jaccard"] == 1


def test_evidence_log_docx_keeps_text_between_tables(tmp_path):
    from engine.evidence_log import to_docx
    md = "\n".join(["| a | b |", "|---|---|", "| 1 | 2 |", "", "Line after table one.", "",
                     "| c | d |", "|---|---|", "| 3 | 4 |", "| 5 | 6 |", "", "Line after table two.", ""])
    p = tmp_path / "y.docx"
    to_docx(md, p)
    from docx import Document
    d = Document(str(p))
    texts = [para.text for para in d.paragraphs]
    assert "Line after table one." in texts and "Line after table two." in texts
    assert len(d.tables) == 2 and len(d.tables[0].rows) == 2 and len(d.tables[1].rows) == 3
