"""The fixed-K capacity re-score: its queues are a function of its pre-registration, and nothing else."""
import json
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
PREREG = REPO / "tests/fixtures/kcap_prereg.json"


@pytest.fixture(scope="module")
def prereg():
    return json.loads(PREREG.read_text(encoding="utf-8"))


def test_every_queued_model_names_a_config_that_exists_and_a_known_point(prereg):
    for m in prereg["models"]:
        if not isinstance(m.get("points"), list):
            assert "DEFERRED" in m["status"]
            continue
        assert (REPO / m["config"]).is_file(), m["config"]
        for p in m["points"]:
            assert p in prereg["protocol"]["points"], p


def test_the_reading_rule_fixes_its_bands_points_and_alpha_before_any_draw(prereg):
    rule = prereg["reading_rule"]
    assert "p < 0.05" in rule["effect_within_capacity"] and "fixed_k_8" in rule["effect_within_capacity"]
    assert "gold_only" in rule["effect_within_capacity"] and "Holm" in rule["effect_within_capacity"]
    assert "fixed_k_32" in rule["masked_at_headline"]
    runs = {m["run"] for m in prereg["models"]}
    for pair in rule["pairs"]:
        assert pair["arm"] in runs and pair["control"] in runs


def test_a_corpus_v3_contrast_is_scored_without_the_leaked_names(prereg):
    pair = next(p for p in prereg["reading_rule"]["pairs"] if p["arm"] == "s37-v3-pilot")
    assert pair["population"] == "complement-487"


@pytest.mark.parametrize("suffix", ["kcap", "kcap-verify"])
def test_the_generated_queue_matches_the_prereg_and_one_card(prereg, suffix):
    qf = REPO / f"plan/queue/2026-09-14-node1-{suffix}.toml"
    import importlib.util
    spec = importlib.util.spec_from_file_location("kcap", REPO / "tools/kcap_make_queues.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    q = tomllib.loads(qf.read_text(encoding="utf-8"))
    assert q["host_id"] == "node1" and q["cuda_visible_devices"] == "0"
    draws, verifies = mod.jobs(prereg, "x")
    want = draws if suffix == "kcap" else verifies
    assert [j["id"] for j in q["job"]] == [j["id"] for j in want]
    for j in q["job"]:
        assert "after" not in j
        if suffix == "kcap":
            assert j["needs_gpu"] is True and "--per-draw-seed" in j["argv"]
            assert j["argv"][j["argv"].index("--draws") + 1] == "64"
