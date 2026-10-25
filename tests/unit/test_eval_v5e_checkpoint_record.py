"""`v5e_cli._checkpoint`: the record a draw job keeps of WHICH RUN it loaded, read off the checkpoint.

A checkpoint's `config_resolved` is `TrainConfig.resolved()` (`scmd.train.loop`), which carries
`tier` and `seed` at top level and NO `run` table — the shape `RunSpec.resolved` has and every
earlier test fed `init_seed_of`. So these tests build the checkpoint's config the way the loop
writes it, from a real v6 config, and stub only the weights (`load_eval_model`): the seam is the
dict, and the dict is the real one (WP-M V10-01 / V12-04 / X3-02).
"""
from __future__ import annotations

import argparse
from pathlib import Path
from types import SimpleNamespace

import pytest

REPO = Path(__file__).resolve().parents[2]


def _resolved(config: str, seed: int) -> dict:
    """`config_resolved` as `scmd.train.loop` writes it into a checkpoint's meta."""
    from scmd.train.run import RunSpec

    spec = RunSpec.load(REPO / config, [f"seed={seed}"])
    return spec.train_config(tokens_per_example=1000).resolved()


def _record(monkeypatch, config_resolved: dict, spec) -> dict:
    """`_checkpoint` on a stubbed checkpoint whose meta carries `config_resolved`."""
    from scmd.eval import smoke
    from scmd.eval import v5e_cli as C

    meta = SimpleNamespace(config_resolved=config_resolved, step=20, ema_decay=0.999,
                           ema_n_updates=20, host="h", git_sha="0" * 40)
    monkeypatch.setattr(smoke, "load_eval_model", lambda *a, **k: (object(), object(), meta))
    args = argparse.Namespace(run="r", step=0)
    _m, _e, _meta, rec = C._checkpoint(None, args, spec, "cpu")
    return rec


def test_the_checkpoint_record_reads_the_tier_and_never_invents_init_seed_0(monkeypatch):
    """The run tier is the checkpoint's own `tier`, and its init seed — which the checkpoint does
    not record (`run.init_seed_from_run` is not a `TrainConfig` field) — is UNKNOWN (None), so
    `v5e-draw` keeps the --config's value with `init_seed_source = "config"`. It used to read
    `config_resolved["run"]`, which no checkpoint has: run_tier None and init_seed 0 for every
    real checkpoint, overwriting the config's correct 2 (seed 2, `init_seed_from_run = true`)."""
    from scmd.eval.v5e_cli import init_seed_of
    from scmd.train.run import RunSpec

    cr = _resolved("configs/pilot40m-v6.toml", 2)
    assert "run" not in cr and cr["tier"] == "pilot40m-v6" and cr["seed"] == 2
    spec = RunSpec.load(REPO / "configs/pilot40m-v6.toml", ["seed=2"])
    rec = _record(monkeypatch, cr, spec)
    assert rec["run_tier"] == "pilot40m-v6", rec
    assert rec["run_seed"] == 2
    assert rec["init_seed"] is None, (
        f"the checkpoint records no init_seed_from_run, so its init seed is unknown; got "
        f"{rec['init_seed']!r}, which v5e-draw would write over the config's "
        f"{init_seed_of(spec.resolved)!r}")
    assert init_seed_of(spec.resolved) == 2             # what the draw then keeps


def test_a_draw_with_another_tiers_config_is_refused(monkeypatch):
    """`v5e-draw`/`v5e-ptr` label the job with the --config's tier and seed (the scorer assigns
    arms by them, `label_jobs`), so a --config that names another run than the checkpoint is
    REFUSED: the curriculum arm's checkpoint drawn under `pilot40m-v6-none.toml` (same view, same
    model tier, so nothing else objects) would otherwise be scored as the control."""
    from scmd.train.run import RunSpec

    cr = _resolved("configs/pilot40m-v6-curriculum.toml", 1)
    other = RunSpec.load(REPO / "configs/pilot40m-v6-none.toml", ["seed=1"])
    assert other.model_tier == RunSpec.load(REPO / "configs/pilot40m-v6-curriculum.toml").model_tier
    with pytest.raises(SystemExit, match="pilot40m-v6-curriculum.*pilot40m-v6-none|"
                                         "pilot40m-v6-none.*pilot40m-v6-curriculum"):
        _record(monkeypatch, cr, other)
    # the seed is the run's identity too: seed 2's checkpoint under a seed-1 --config
    same_tier = RunSpec.load(REPO / "configs/pilot40m-v6-curriculum.toml", ["seed=2"])
    with pytest.raises(SystemExit, match="seed"):
        _record(monkeypatch, cr, same_tier)
    # the matching --config is accepted
    ok = RunSpec.load(REPO / "configs/pilot40m-v6-curriculum.toml", ["seed=1"])
    assert _record(monkeypatch, cr, ok)["run_tier"] == "pilot40m-v6-curriculum"
