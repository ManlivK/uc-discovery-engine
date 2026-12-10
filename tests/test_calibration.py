"""Calibration maths: under-count factors, agreement and adjusted estimates."""

import pandas as pd

from engine.calibration import code_rates, wilson


def test_code_rates_factor_and_any():
    pairs = pd.DataFrame([
        {"source": "play", "query_set": None, "h_nr": ["diy"], "s_nr": ["diy", "went_to_local_provider"]},
        {"source": "play", "query_set": None, "h_nr": [], "s_nr": ["went_to_local_provider"]},
        {"source": "play", "query_set": None, "h_nr": ["quality_issue"], "s_nr": []},
        {"source": "play", "query_set": None, "h_nr": ["went_to_local_provider"], "s_nr": ["went_to_local_provider"]},
    ])
    r = code_rates(pairs, ["diy", "went_to_local_provider"]).set_index(["group", "code"])
    assert r.loc[("play", "went_to_local_provider"), "undercount_factor"] == 3.0
    assert r.loc[("play", "ANY_not_experience"), "haiku_k"] == 2 and r.loc[("play", "ANY_not_experience"), "sonnet_k"] == 3
    assert ("play", "quality_issue") not in r.index        # experience codes are not part of the calibration


def test_wilson_bounds():
    lo, hi = wilson(5, 100)
    assert 0.02 < lo < 0.05 < hi < 0.12
