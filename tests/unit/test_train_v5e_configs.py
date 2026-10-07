"""The v5e configs at launch: what they carry, what still refuses, and `[S43f]`'s checkpoint policy.

`[S43f]` reads each arm at epochs 16, 50 and 100. The configs kept the first sixteen (`pin_first`)
and the last sixteen (`retain`), so epoch 50 was kept by nothing: `ckpt.keep_epochs` names it.
Every value still unknown before the final Phase B view — the shard, its `view_id`, the trainable
count, the hosts' allow-lists and the Lean core's length — refuses a launch.

`unit` tier: no `$data_root`; the model registry is imported, not built.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scmd.train import run as R

CONFIGS = Path(__file__).resolve().parents[2] / "configs"
PILOT_ARMS = ("pilot40m-v5e", "pilot40m-v5e-none", "pilot40m-v5e-leancore", "pilot40m-v5e-top100")
V5E_CONFIGS = (*PILOT_ARMS, "micro-v5e", "tiny-v5e")


def _spec(name: str, **sets: object) -> R.RunSpec:
    over = [f"{k}={v}" for k, v in sets.items()]
    return R.RunSpec.load(CONFIGS / f"{name}.toml", over)


@pytest.mark.parametrize("name", V5E_CONFIGS)
def test_every_v5e_config_carries_the_v5e_data_contract(name):
    spec = _spec(name)
    assert spec.tokenizer == "cst2k" and spec.k_bucket is True
    assert spec.split in ("file,novel_premises", ""), "the v5e split has no temporal side"
    assert "temporal" not in spec.split_names


#: The FINAL training view (after the [S43e] rulings, view branch a45193d), pinned in the pilot
#: and micro configs; any other view refuses them. tiny-v5e keeps its compliance-subset placeholder.
TRAINING_VIEW_ID = "545a1e673ea1b6fbf3cba6a522b9341627db8cf2fd2f6f44d4f4c518377b38b3"


@pytest.mark.parametrize("name", V5E_CONFIGS)
def test_every_v5e_config_pins_the_training_view_or_a_placeholder_that_refuses(name):
    from scmd.train.v5e import V5eError, check_view_id

    spec = _spec(name)
    if name == "tiny-v5e":
        with pytest.raises(V5eError, match="is not a view_id"):
            check_view_id(spec.view_id, {"view": {"view_id": "a" * 64}}, shard=spec.shard)
        return
    assert spec.view_id == TRAINING_VIEW_ID
    check_view_id(spec.view_id, {"view": {"view_id": TRAINING_VIEW_ID}}, shard=spec.shard)
    with pytest.raises(V5eError):
        check_view_id(spec.view_id, {"view": {"view_id": "a" * 64}}, shard=spec.shard)
    assert spec.n_examples == 161_461, "the view's rows train-side in both splits"


#: [S43f]'s placement as re-signed 2026-10-07 (BD-033; `plan/queue/2026-10-07-*-s43f-*.toml`): each
#: card's host file admits exactly the arm placed on it, so a supervisor on the wrong card refuses.
PLACEMENT = {"ws-rtx5080-top": "pilot40m-v5e-none", "ws-rtx5080-top-gpu1": "pilot40m-v5e-leancore",
             "ws-rtx5080-third": "pilot40m-v5e-top100", "ws-rtx5080-third-gpu1": "pilot40m-v5e-none",
             "jiaming-US-Desktop-Infinite-RS": "pilot40m-v5e-leancore", "node1": "pilot40m-v5e-top100"}


def test_each_host_admits_exactly_its_placed_pilot_arm_and_the_queues_agree():
    """The launch commit: the tier strings enter the host files with the placement, and nothing else."""
    import tomllib

    tiers = {_spec(n).tier for n in PILOT_ARMS}
    for host in (CONFIGS.parent / "config" / "hosts").glob("*.toml"):
        allowed = tomllib.loads(host.read_text(encoding="utf-8")).get("gpu", {}).get(
            "tiers_allowed", [])
        got = sorted(t for t in allowed if t in tiers)
        want = [PLACEMENT[host.stem]] if host.stem in PLACEMENT else []
        assert got == want, f"{host.name} admits {got}, placement says {want}"
    queues = sorted((CONFIGS.parent / "plan" / "queue").glob("2026-10-07-*-s43f-*.toml"))
    assert len(queues) == 6
    for q in queues:
        doc = tomllib.loads(q.read_text(encoding="utf-8"))
        text = q.read_text(encoding="utf-8")
        cfg = next(a for a in text.split('"') if a.startswith("configs/pilot40m-v5e-"))
        assert _spec(Path(cfg).stem).tier == PLACEMENT[doc["host_id"]], q.name


# ── the checkpoint policy ────────────────────────────────────────────────────────────────────────

def test_the_pilot_names_epochs_16_and_50_and_resolves_them_to_epoch_end_steps():
    spec = _spec("pilot40m-v5e-none")
    assert spec.ckpt_keep_epochs == (16, 50)
    assert spec.ckpt_every_steps == 0 and spec.ckpt_interval == spec.steps_per_epoch
    assert spec.ckpt_keep_steps == (16 * spec.steps_per_epoch, 50 * spec.steps_per_epoch)
    assert spec.as_dict()["ckpt_keep_steps"] == list(spec.ckpt_keep_steps)


def _simulate(tmp_path: Path, spec: R.RunSpec, *, keep_steps) -> set[int]:
    """Write a checkpoint at every epoch end, pruning after each as `Runner.checkpoint` does;
    return the epochs still on disk."""
    from scmd.train import ckpt as C

    d = tmp_path / "ckpt"
    d.mkdir()
    spe = spec.steps_per_epoch
    for e in range(1, spec.epochs + 1):
        stem = C.stem_for(d, e * spe)
        for p in C._paths(stem):
            p.write_bytes(b"x")
        C.prune(d, keep_last=spec.ckpt_retain, keep_steps=keep_steps, pin_first=spec.ckpt_pin_first)
    return {int(s.name.split("_")[1]) // spe for s in C.list_checkpoints(d)}


def test_epochs_16_50_and_100_survive_a_100_epoch_run(tmp_path):
    spec = _spec("pilot40m-v5e-top100")
    kept = _simulate(tmp_path, spec, keep_steps=spec.ckpt_keep_steps)
    assert {16, 50, 100} <= kept
    assert kept == set(range(1, 17)) | {50} | set(range(85, 101))


def test_without_the_policy_epoch_50_is_pruned(tmp_path):
    """The control: `retain` and `pin_first` alone keep 1-16 and 85-100, so 50 is lost."""
    spec = _spec("pilot40m-v5e-top100")
    kept = _simulate(tmp_path, spec, keep_steps=())
    assert 50 not in kept and {16, 100} <= kept


def test_a_kept_epoch_that_is_no_checkpoint_step_is_refused():
    with pytest.raises(R.RunError, match="not a checkpoint step"):
        _spec("pilot40m-v5e-none", **{"ckpt.every_steps": 1000})


def test_a_kept_epoch_past_the_run_is_refused():
    with pytest.raises(R.RunError, match="keep_epochs names epoch 50"):
        _spec("pilot40m-v5e-none", **{"run.epochs": 40, "optim.warmup_steps": 100})


def test_the_runner_hands_the_kept_steps_to_prune(monkeypatch, tmp_path):
    """`Runner.checkpoint` is where the policy acts: it passes `keep_steps` to `ckpt.prune`."""
    from types import SimpleNamespace

    from scmd.train import ckpt as C

    seen = {}
    monkeypatch.setattr(C, "prune", lambda d, **kw: seen.update(kw) or [])
    spec = _spec("pilot40m-v5e-none")
    trainer = SimpleNamespace(step=7, save=lambda d, **kw: tmp_path / "step_00000007")
    store = SimpleNamespace(run=lambda rid: None)
    handle = SimpleNamespace(run_id="r", event=lambda *a, **k: None)
    runner = R.Runner(spec=spec, host=SimpleNamespace(name="h"), store=store, handle=handle,
                      trainer=trainer, source=None, paths=R.RunPaths(tmp_path), flops=None,
                      device="cpu")
    runner.checkpoint()
    assert seen["keep_steps"] == spec.ckpt_keep_steps and seen["pin_first"] == 16
