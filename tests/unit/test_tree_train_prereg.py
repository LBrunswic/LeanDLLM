"""The code-tree campaign's pre-registration (DRAFT, unsigned), checked against the code it governs.

`tests/fixtures/tree_train_prereg.json` fixes X-067-vs-X-066's decision rule (K7) and the K8
tree-AR control before any of the three arms trains. A pre-registration naming a config, tier,
seed or policy the code does not run is not a pre-registration, so every such field is compared
against the resolved config here. The decision rule itself is prose plus the [S43f] constants it
reuses; those constants are compared against `config/gates.toml`'s `[S43f.thresholds]`.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from scmd.train.run import RunSpec

REPO = Path(__file__).resolve().parents[2]
PREREG = json.loads((REPO / "tests/fixtures/tree_train_prereg.json").read_text(encoding="utf-8"))


def test_it_is_a_draft_until_signed():
    assert PREREG["status"] in ("draft", "signed")
    assert (PREREG["signed_by"] is None) == (PREREG["status"] == "draft")


@pytest.mark.parametrize("arm", PREREG["arms"], ids=lambda a: a["id"])
def test_every_arm_is_the_config_it_names(arm):
    spec = RunSpec.load(REPO / arm["config"])
    assert spec.tier == arm["run_tier"]
    assert spec.model_tier == arm["model_tier"]
    assert spec.init_seed_from_run is arm["init_seed_from_run"] is True
    assert spec.epochs == PREREG["horizon"]["epochs"]
    if "tree_policy" in arm:
        assert spec.resolved["objective"]["tree_policy"] == arm["tree_policy"]
    if arm.get("causal"):
        assert spec.arm == "ar"


def test_the_seeds_are_distinct_and_two():
    for arm in PREREG["arms"]:
        assert arm["seeds"] == [1, 2]


def test_the_population_and_decision_constants_are_s43f_s():
    gates = tomllib.loads((REPO / "config/gates.toml").read_text(encoding="utf-8"))
    t = gates["S43f"]["thresholds"]
    assert PREREG["population"]["sha"] == t["test1000_population_sha"]
    assert PREREG["population"]["seed"] == t["population_seed"]
    s = PREREG["samplers"]
    assert (s["draws_per_target"], s["draws_min"], s["draws_min_pass128"]) == (
        t["draws_per_target"], t["draws_min"], t["draws_min_pass128"])
    rule = PREREG["decision_rules"]["K7_tree_vs_flat"]
    assert str(t["decision_resamples"]) in rule.replace(",", "")
    assert str(t["decision_seed"]) in rule


def test_the_tree_sampler_policy_is_one_the_sampler_has():
    from scmd.model.tree_sample import POLICIES
    assert PREREG["samplers"]["tree"]["policy"] in POLICIES
