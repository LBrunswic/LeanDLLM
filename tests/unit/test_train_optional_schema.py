"""`_OPTIONAL`: reach a knob a search tier needs without moving a hash a finished run depends on.

Four keys — `beta1`, `beta2`, `eps`, `schedule_total_steps` — are declared in `configs/micro.toml`
and in no other config. The mechanism, and the reason this module exists:

  * `config_hash` is `sha256_obj` of the RESOLVED config, so a key ABSENT from a config leaves that
    config's hash bit-identical. `pilot40m`/`ar40m` are the finished R4 arms' provenance, recorded in
    `tests/fixtures/r4_prereg.json` and covered by `IMMUTABLE_PROVENANCE`; if either hash moved,
    those runs could not `--resume` and the pre-registration would no longer describe them.
  * `TrainConfig.resolved()` is a SECOND hash, compared by `ckpt.require_same_config` on resume — and
    `ckpt.config_diff` UNIONS the two key sets, so a field merely *added* to `TrainConfig` reads
    `<absent> -> 0` against every checkpoint written before it existed and raises `ConfigDrift`.
    That is why `schedule_total_steps` is omitted from `resolved()` at its default. Getting this
    wrong would have bricked resume on both R4 arms while every config hash still looked fine.

The loosening is one-directional: an unknown key is still refused. Only a MISSING optional key is
tolerated, and every default is the literal the code already carried.

GAP-RUNS-019 is what `schedule_total_steps` repairs — see `doc/training-retrospective.md` section 5.

`unit` tier: no torch, no GPU, no `$data_root`.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from scmd.train.loop import TrainConfig
from scmd.train.run import _OPTIONAL, _OPTIONAL_DEFAULTS, RunError, RunSpec, matched_pair_diff

REPO = Path(__file__).resolve().parent.parent.parent
PREREG = REPO / "tests" / "fixtures" / "r4_prereg.json"

#: The configs whose hash is somebody's provenance. None of them may declare an optional key.
FROZEN = ("configs/pilot40m.toml", "configs/ar40m.toml", "configs/main150m.toml",
          "configs/base.toml", "configs/smoke.toml", "configs/tiny.toml")


def _spec(rel: str) -> RunSpec:
    return RunSpec.load(REPO / rel)


# ── the hashes that may not move ─────────────────────────────────────────────────────────────────

def test_the_finished_arms_hash_exactly_as_their_pre_registration_records():
    """THE ONE THIS MODULE EXISTS FOR. If it fails, `--resume` on a 33-hour run is gone."""
    want = {r["run_id"]: r["config_hash"] for r in json.loads(PREREG.read_text())["run"]}
    for rel, run_id in (("configs/pilot40m.toml", "s17-pilot40m-scmd"),
                        ("configs/ar40m.toml", "s17-pilot40m-ar")):
        got = _spec(rel).config_hash()
        assert got == want[run_id], (
            f"{rel}'s config_hash moved: {got} against the pre-registered {want[run_id]}. "
            f"An optional key declared in a frozen config, or a default that changed."
        )


def test_the_two_arms_are_still_matched():
    assert matched_pair_diff(_spec("configs/pilot40m.toml"), _spec("configs/ar40m.toml")) == {}


@pytest.mark.parametrize("rel", FROZEN)
def test_no_frozen_config_declares_an_optional_key(rel):
    """Declaring one here would move that config's hash — the whole point of `_OPTIONAL` is that
    only the search tier pays for reaching these axes."""
    raw = (REPO / rel).read_text(encoding="utf-8")
    for table, keys in _OPTIONAL.items():
        for key in keys:
            assert f"\n{key} " not in raw and f"\n{key}=" not in raw, \
                f"{rel} declares the optional key {table}.{key}; that moves its config_hash"


def test_the_search_tier_declares_them_all():
    """The mirror: an optional key nothing declares is a knob nothing can turn."""
    raw = (REPO / "configs/micro.toml").read_text(encoding="utf-8")
    for keys in _OPTIONAL.values():
        for key in keys:
            assert f"\n{key} = " in raw, f"configs/micro.toml does not declare {key}"


# ── the loosening is one-directional ─────────────────────────────────────────────────────────────

def test_a_config_omitting_every_optional_key_takes_the_shipped_defaults():
    spec = _spec("configs/pilot40m.toml")
    assert (spec.beta1, spec.beta2) == (_OPTIONAL_DEFAULTS["beta1"], _OPTIONAL_DEFAULTS["beta2"])
    assert spec.eps == _OPTIONAL_DEFAULTS["eps"]
    assert spec.schedule_total_steps == 0


def test_an_unknown_key_is_still_refused():
    """`_require_exact` was written strict on purpose; only *missing optional* became tolerated."""
    cfg = dict(_spec("configs/micro.toml").resolved)
    cfg["optim"] = {**cfg["optim"], "beta3": 0.5}
    with pytest.raises(RunError, match="beta3"):
        RunSpec.from_resolved(cfg)


def test_a_missing_required_key_is_still_refused():
    cfg = dict(_spec("configs/micro.toml").resolved)
    cfg["optim"] = {k: v for k, v in cfg["optim"].items() if k != "peak_lr"}
    with pytest.raises(RunError, match="peak_lr"):
        RunSpec.from_resolved(cfg)


# ── the resume hazard `TrainConfig` carries ──────────────────────────────────────────────────────

def test_resolved_omits_the_schedule_key_at_its_default():
    """`ckpt.config_diff` unions key sets, so an unconditionally-added field reads
    `<absent> -> 0` against every pre-existing checkpoint and blocks resume."""
    tc = _spec("configs/pilot40m.toml").train_config(tokens_per_example=5632, corpus_id="c")
    r = tc.resolved()
    assert "schedule_total_steps" not in r
    assert set(r["derived"]) == {"effective_batch", "steps_per_epoch", "total_steps"}


def test_resolved_records_the_schedule_key_when_a_sweep_sets_it():
    """The other half: a sweep arm resumed under a DIFFERENT schedule must still be caught."""
    tc = TrainConfig(n_examples=168_807, schedule_total_steps=4_000)
    r = tc.resolved()
    assert r["schedule_total_steps"] == 4_000
    assert r["derived"]["schedule_steps"] == 4_000


def test_a_pre_existing_checkpoints_config_still_resumes():
    """Simulated directly: diff a config resolved by today's code against the same config with the
    new key stripped, which is what a checkpoint written before this commit holds."""
    from scmd.train.ckpt import config_diff

    tc = _spec("configs/pilot40m.toml").train_config(tokens_per_example=5632, corpus_id="c")
    new = tc.resolved()
    old = {k: v for k, v in new.items() if k != "schedule_total_steps"}
    assert config_diff(old, new) == [], \
        "a checkpoint written before `schedule_total_steps` existed no longer resumes"


# ── GAP-RUNS-019, repaired ───────────────────────────────────────────────────────────────────────

def test_a_capped_arm_now_anneals_over_its_own_budget():
    """The repair, stated as the property the sweeps lacked: at the last step the LR is at the
    FLOOR, not at 99.98% of the peak."""
    spec = dataclasses.replace(_spec("configs/micro.toml"), schedule_total_steps=4_000)
    assert spec.schedule_steps == 4_000
    sched = spec.train_config(tokens_per_example=5632).schedule()
    assert sched.lr(4_000) == pytest.approx(spec.floor_lr)
    assert sched.lr(4_000) / spec.peak_lr < 0.11, "still ending near peak — the repair is not wired"


def test_the_default_path_is_bitwise_what_it_always_was():
    """Inert by construction: with the key at 0 the cosine is the 263,800-step one, so every
    committed figure and every resumable run is untouched."""
    spec = _spec("configs/pilot40m.toml")
    assert spec.schedule_steps == spec.total_steps == 263_800
    sched = spec.train_config(tokens_per_example=5632).schedule()
    assert sched.lr(4_000) / spec.peak_lr > 0.9998


def test_the_sweep_driver_sets_the_schedule_for_every_arm():
    """Without this the driver reproduces the exact defect GAP-RUNS-019 records."""
    import sys
    sys.path.insert(0, str(REPO))
    from tools.sweep import BATCHES, _plan

    for batch in BATCHES:
        for job in _plan(batch, 4_000, "configs/micro.toml", tag="2"):
            assert job["sets"].get("optim.schedule_total_steps") == "4000", \
                f"{batch}/{job['arm']} would anneal over the full 100-epoch cosine"
            assert job["run_id"].startswith("sweep2-"), "--tag does not reach the run id"
