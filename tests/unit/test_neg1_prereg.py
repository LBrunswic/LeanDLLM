"""X-034 (NEG-1): the pre-registration is a function of the config and the code, and nothing else.

Every number `tests/fixtures/neg1_prereg.json` pins was VALIDATED against the repo on 2026-09-21
rather than chosen. These tests re-derive each one from the real config and the real schedule, so
a later edit to the config, the base it includes or `LrSchedule` turns this red instead of leaving
a pre-registration that describes a run nobody will launch.
"""
import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
PREREG = REPO / "tests/fixtures/neg1_prereg.json"


@pytest.fixture(scope="module")
def prereg():
    return json.loads(PREREG.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def spec(prereg):
    from scmd.common.config import resolve
    from scmd.train.run import RunSpec
    return RunSpec.from_resolved(resolve(str(REPO / prereg["protocol"]["control_config"])))


@pytest.fixture(scope="module")
def schedule(spec):
    return spec.train_config(tokens_per_example=1).schedule()


def test_the_control_and_its_base_resolve_to_the_pinned_hashes(prereg, spec):
    """X-033 must land `[perturb]` omitted at its default; this is what checks that it did."""
    from scmd.common.config import hash_of, resolve
    p = prereg["protocol"]
    assert spec.config_hash()[:16] == p["control_config_hash"]
    assert hash_of(resolve(str(REPO / p["base_config"])))[:16] == p["base_config_hash"]
    text = (REPO / p["control_config"]).read_text(encoding="utf-8")
    assert f'include = "{Path(p["base_config"]).name}"' in text


def test_the_run_geometry_is_the_one_the_fire_steps_were_computed_from(prereg, spec):
    p = prereg["protocol"]
    assert spec.steps_per_epoch == p["steps_per_epoch"]
    assert spec.epochs == p["epochs"] and spec.total_steps == p["total_steps"]
    assert spec.beta2 == 0.999, "the base was chosen BECAUSE it overfits; beta2 0.95 does not"


def test_every_fire_sits_at_peak_lr_and_recovers_at_peak_before_the_cooldown(prereg, spec, schedule):
    """The reason for WSD and for seven fires rather than nine, re-derived rather than trusted."""
    p = prereg["protocol"]
    cooldown = next(t for t in range(p["total_steps"] // 2, p["total_steps"])
                    if schedule.lr(t) < spec.peak_lr * (1 - 1e-9))
    assert cooldown == p["schedule"]["cooldown_start_step"]
    pert = p["perturb"]
    recover = pert["min_peak_epochs_after_each_fire"] * spec.steps_per_epoch
    for s in pert["fire_steps"]:
        assert schedule.lr(s) == pytest.approx(spec.peak_lr, rel=1e-12), s
        assert s + recover < cooldown, f"fire at {s} cannot recover at peak before the cooldown"


def test_the_fire_steps_follow_from_the_cadence_and_land_on_checkpoints_and_evals(prereg, spec):
    pert, p = prereg["protocol"]["perturb"], prereg["protocol"]
    derived = list(range(pert["start_step"], pert["stop_step"] + 1, pert["every_steps"]))
    assert derived == pert["fire_steps"] and len(derived) == pert["n_fires"]
    for s in derived:
        assert s % spec.ckpt_interval == 0, "a fire step must have its own checkpoint"
        assert s % p["inloop_eval"]["every_steps"] == 0, "and its own pre-fire in-loop point"
    assert pert["at_step_zero"] is False and pert["reset_optimizer"] is False
    assert pert["ema"] == "flip" and pert["on_error"] == "refuse"


def test_the_ema_turns_over_many_times_between_fires(prereg, spec):
    horizon = 1.0 / (1.0 - spec.ema_decay)
    assert prereg["protocol"]["perturb"]["every_steps"] > 10 * horizon


def test_no_checkpoint_the_reading_needs_can_be_retired(prereg, spec):
    ck = prereg["protocol"]["ckpt"]
    n_ckpt = spec.total_steps // spec.ckpt_interval
    assert spec.ckpt_interval == ck["every_steps"]
    assert ck["retain"] >= n_ckpt and ck["pin_first"] >= n_ckpt
    steps = prereg["protocol"]["offline_scoring"]["steps"]
    for s in steps["recovered_pre_fire"] + steps["post_fire"] + steps["final"]:
        assert s % spec.ckpt_interval == 0 and 0 < s <= spec.total_steps
    assert steps["final"] == [spec.total_steps]
    cooldown = prereg["protocol"]["schedule"]["cooldown_start_step"]
    assert all(s < cooldown for s in steps["recovered_pre_fire"])


def test_the_offline_scorer_never_receives_the_training_seed(prereg):
    off = prereg["protocol"]["offline_scoring"]
    assert off["forward_seed"] is False and "seed" not in off["command"]
    assert f'--config {prereg["protocol"]["control_config"]}' in off["command"]
    for flag, value in (("--draws", "8"), ("--micro-batch", "32"), ("--epoch", "99"), ("--limit", "0")):
        assert re.search(rf"{flag} {value}\b", off["command"]), flag


def test_the_site_is_a_real_non_identity_arm_that_theorem_3_covers(prereg):
    from scmd.model import negate as N
    site = prereg["protocol"]["perturb"]["spec"]
    verdict = N.algebra(N.CATALOGUE[site])
    assert not verdict.exact_identity and verdict.thm3_applicable


def test_two_seeds_each_carry_exactly_one_control_and_one_arm(prereg):
    runs = prereg["runs"]
    assert sorted({r["seed"] for r in runs}) == prereg["protocol"]["seeds"] == [0, 1]
    for seed in prereg["protocol"]["seeds"]:
        assert sorted(r["role"] for r in runs if r["seed"] == seed) == ["arm", "control"]
    assert len({r["run"] for r in runs}) == 4


def test_the_reading_rule_is_s30s_sign_rule_at_the_final_step_with_its_refusals(prereg):
    rule = prereg["reading_rule"]
    assert "BOTH seeds" in rule["promotion"] and "[S30]" in rule["promotion"]
    assert str(prereg["protocol"]["total_steps"]) in rule["decision_key"]
    joined = " ".join(rule["unreadable_if"])
    assert "NO TURN IN THE CONTROL" in joined and "MISSING OR EXTRA FIRE" in joined
    assert "unresolved at this budget" in rule["noise_floor"]


def test_the_register_row_points_at_this_pre_registration(prereg):
    row = next(line for line in (REPO / "plan/EXPERIMENTS.md").read_text(encoding="utf-8").splitlines()
               if line.startswith(f'| **{prereg["register_id"]}** |'))
    assert "tests/fixtures/neg1_prereg.json" in row
    assert "configs/pilot40m-neg1-ctl.toml" in row
