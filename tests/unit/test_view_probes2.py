"""The `[S43e]` tell probes (`scmd.data.view.probes2`): within-example AUCs, folded, per probe and
combined; a probe that separates gold from distractors in either direction is caught."""
from __future__ import annotations

import random

from scmd.data.view.probes2 import measure, within_auc


def test_within_auc_refuses_a_nan_rather_than_looping():
    import pytest
    with pytest.raises(ValueError):
        within_auc([([float("nan")], [1.0])])


def test_within_auc_is_half_for_ties_and_folds_either_direction():
    assert within_auc([([1.0], [1.0])]) == 0.5
    assert within_auc([([2.0, 3.0], [1.0])]) == 1.0
    assert within_auc([([0.0], [1.0, 2.0])]) == 0.0
    assert within_auc([([1.0], []), ([2.0], [1.0])]) == 1.0      # a group lacking a side is skipped


def _rows(shift: float, seed: int = 0, n_ex: int = 400):
    rng = random.Random(seed)
    rows = []
    for e in range(n_ex):
        for j in range(6):
            gold = j < 2
            rows.append({"ex": e, "gold": gold, "bank_regex": float(rng.random() < 0.3),
                         "rest_begins_colon": 0.0, "slot_len": float(rng.randint(20, 40)),
                         "n_reference_tokens": float(rng.randint(4, 10)) - (shift if gold else 0.0),
                         "carries_equations": 0.0, "n_companions": 0.0, "n_shown_relations": 0.0,
                         "family": float(rng.random() < 0.2), "role_id": rng.choice((2, 3, 5))})
    return rows


def test_a_feature_shifted_for_gold_is_found_and_folded_and_none_is_not():
    clean = measure(_rows(0.0))
    assert clean["max_folded"] < 0.56
    told = measure(_rows(3.0, seed=1))
    p = told["probes"]["n_reference_tokens"]
    assert p["auc_within"] < 0.3 and p["folded"] > 0.7            # gold LOWER: folded catches it
    assert told["probes"]["combined"]["folded"] > 0.7
    assert told["max_folded"] >= p["folded"]
