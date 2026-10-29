"""The v6 configs (`configs/pilot40m-v6.toml`, `-none`, `micro-v6.toml`): what they carry, the encode
view they are pinned to (the v6b view, design-A held-out — WP-P7, 2026-10-26; v6a's was WP-L's,
2026-10-20), and the WHOLE-EPOCH schedule every v6 read sits on (R19,
2026-10-25: `scmd.train.loop.epoch_schedule` is the rule, the configs carry its output as literals and
these tests hold them to it); placement and its pre-flight queue are held by `test_v6_placement.py`.
Modelled on `test_train_v5e_configs.py`, which is untouched.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from scmd.common.schemas import V6_SLICES
from scmd.train import run as R
from scmd.train.loop import epoch_schedule

CONFIGS = Path(__file__).resolve().parents[2] / "configs"
V6_PILOTS = ("pilot40m-v6", "pilot40m-v6-none", "pilot40m-v6-a1", "pilot40m-v6-curriculum", "pilot40m-v6-a1b")
#: Every v6 TRUNK config: each carries `epoch_schedule(its n_examples, its batch)`'s trunk as literals
#: (`test_every_v6_trunk_carries_the_epoch_schedule_of_its_own_n_examples`). A6's `n_examples` is A0's
#: inherited figure until its view is built (`pilot40m-v6-dv.toml`), so its re-pin turns that test red
#: until its schedule is re-derived too.
V6_TRUNKS = (*V6_PILOTS, "ar40m-v6", "pilot40m-v6-dv")
#: The arms whose trunk is branched for the 1x read: the arm's OWN config with
#: `epoch_schedule(...).branch_overrides()` (R19). EXTEND HERE when an arm's config lands: WP-P2 adds
#: A2 (`pilot40m-v6-contentnorm`); A4 (`pilot40m-v6-tree`, WP-P3) has landed — the tree keys are not
#: schedule keys, so its branch is A0's.
V6_ARMS = ("pilot40m-v6-none", "pilot40m-v6-a1", "pilot40m-v6-a1b", "ar40m-v6", "pilot40m-v6-curriculum",
           "pilot40m-v6-dv", "pilot40m-v6-tree", "pilot40m-v6-mgraph", "pilot40m-v6-mgraph-attend")
V6_CONFIGS = (*V6_PILOTS, "micro-v6")
#: The built v6b encode view (`v6b-ml-cst2k-encode`, 2026-10-26 03:55Z, frozen checkout 769e45c,
#: design-A held-out; `doc/v6b-holdout-2026-10-24.md`): the shard name every v6 config pins, its id,
#: and its TRAINABLE count — 556,042 rows shipped, 26,056 not train-side in every slice (4,098
#: evaluated + 21,958 `held`) — as `scmd.train.v5e.identity` computes it (RUN on node1 2026-10-26: it
#: refuses v6a's 552,219 with "yields 529986 trainable examples"). v6a's view (`corpus_v6_ml_view`,
#: 9ba56a78…, 552,219) trains nothing any more.
SHARD = "corpus_v6b_ml_view"
VIEW_ID = "6e3dd3e541f3c2bdc8c7221096874c79c4787cbd4eee2ea28ab5da9ae62a1812"
#: the release it is built on (v6b, `/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da`; ruling D-B5)
DATABASE_ID = "2a5b22d52b99f0dadc4458cf4f33143cab55ffb7ea58bf360c96de3c8df7003a"
N_TRAIN, N_SHIPPED = 529_986, 556_042
#: WPM-069 (WP-O, `doc/v6b-holdout-2026-10-24.md` §6): the held-out partition by its bytes — the
#: sha256 of that view's `splits.json` (`scmd-view-splits/4`), which `identity` checks at every launch
#: that pins it, gate or not.
SPLITS_SHA = "687e80a6caaa195c364430835e38eec189727034627fd135ed02de28c2f06ed2"
#: The five slices' EVALUATED pool sizes on that view (`split_indices(side="test")` per slice; the
#: database-run figures `doc/v6b-holdout-2026-10-24.md` §10 accepted), re-derived from the view by the
#: host-gated identity test below and equal to the population fixture's `n` per slice.
POOLS = {"mathlib": 961, "p2m": 702, "ns_euler": 267, "init": 1_011, "std": 1_157}
#: R19's schedule on that view at batch 64 (8 x 8): every number below is `epoch_schedule`'s, never a
#: literal (`tests/unit/test_train_epoch_schedule.py` pins the rule's output on the view: 8,282
#: steps/epoch — ceil(529,986 / 64), 529,986 being 8,281 x 64 + 2 — 1x = epoch 30 = 248,460, 3x = epoch
#: 90 = 745,380, cooldown 2 epochs, branch from 231,896, epoch 16 = 132,512).
SCHED = epoch_schedule(N_TRAIN, 64)
TRUNK_STEPS, ONE_X, BRANCH_STEP = SCHED.read_3x, SCHED.read_1x, SCHED.branch_source


def _spec(name: str, **sets: object) -> R.RunSpec:
    return R.RunSpec.load(CONFIGS / f"{name}.toml", [f"{k}={v}" for k, v in sets.items()])


@pytest.mark.parametrize("name", V6_CONFIGS)
def test_every_v6_config_carries_the_v6_data_contract(name):
    spec = _spec(name, seed=1)
    assert spec.tokenizer == "cst2k" and spec.k_bucket and spec.len_bucket
    assert spec.split_names == V6_SLICES and spec.split == ",".join(V6_SLICES)
    assert spec.shard == SHARD and spec.model_tier.endswith("_v6")
    assert spec.init_seed_from_run is True
    assert spec.eos_terminator and spec.pad_weight == 0.1


@pytest.mark.parametrize("name", V6_CONFIGS)
def test_every_v6_config_is_pinned_to_the_encode_view(name):
    """`data.view_id` is the built encode view's, `data.n_examples` its trainable count and
    `data.splits_sha256` its held-out partition's bytes (WPM-069; `doc/v6b-holdout-2026-10-24.md` §6:
    "every v6b config pins it"); a view with another id is refused by `check_view_id` (the pin is a
    check, not a label)."""
    from scmd.train.v5e import V5eError, check_view_id
    spec = _spec(name, seed=1)
    assert (spec.view_id, spec.n_examples, spec.splits_sha256) == (VIEW_ID, N_TRAIN, SPLITS_SHA)
    assert check_view_id(spec.view_id, {"view": {"view_id": VIEW_ID}}, shard=spec.shard) == VIEW_ID
    with pytest.raises(V5eError):
        check_view_id(spec.view_id, {"view": {"view_id": "a" * 64}}, shard=spec.shard)


def test_the_pinned_count_is_what_identity_computes_on_the_view_when_it_exists():
    """The identity check itself, on the real view: `identity` re-derives the trainable count from
    the view's splits and refuses any other `n_examples`; the pinned `splits_sha256` is the live
    `splits.json`'s (a moved one is refused); the view code is the build's (`view_code_same`, so a
    gate launch is not refused for code drift — the v6b FREEZE, `test_view_code_frozen_v6b.py`); and
    the five evaluated pools are `POOLS`. Skipped where the view is not present."""
    from scmd.common.paths import load_host_config
    from scmd.train import v5e as V
    try:
        host = load_host_config()
    except Exception as exc:                               # an unknown host: no view to read
        pytest.skip(f"no host config: {exc}")
    spec = _spec("pilot40m-v6", seed=1)
    if not (Path(host.shard_root) / spec.shard / "manifest.json").is_file():
        pytest.skip(f"{spec.shard} is not built on {host.name}")
    ident = V.identity(host, spec)
    assert (ident["view_id"], ident["n_examples"], ident["shard_n_examples"]) == (VIEW_ID, N_TRAIN, N_SHIPPED)
    assert ident["database_id"] == DATABASE_ID
    assert (ident["splits_sha"], ident["splits_sha_pinned"]) == (SPLITS_SHA, True)
    assert ident["view_code_same"] and ident["view_stage"] == "encode"
    assert V.identity(host, spec, gate=True)["n_examples"] == N_TRAIN, "a gate launch is admitted"
    with pytest.raises(V.V5eError, match=f"yields {N_TRAIN} trainable"):
        V.identity(host, _spec("pilot40m-v6", seed=1, **{"data.n_examples": N_TRAIN + 1}))
    with pytest.raises(V.V5eError, match="the held-out partition moved"):
        V.identity(host, _spec("pilot40m-v6", seed=1, **{"data.splits_sha256": "0" * 64}))
    from scmd.data.splits import split_indices
    from scmd.data.view.shard2 import Shard2
    root = Path(host.shard_root) / spec.shard
    shard = Shard2(root)
    asg = V.load_splits(root)["assignment_by_id"]
    decls = [str(c) for c in shard.const.tolist()]
    assert {sl: len(split_indices(decls, asg, side="test", splits=(sl,))) for sl in V6_SLICES} == POOLS


def test_the_pilot_scores_the_held_out_slices_in_loop_and_keeps_every_checkpoint():
    spec = _spec("pilot40m-v6", seed=1)
    ev = spec.eval_spec
    assert ev.enabled and (ev.every_steps, ev.limit, ev.draws, ev.micro_batch, ev.at_step_zero) == (5000, 1000, 4, 32, True)
    assert ev.stratified, "1,000 rows spread over the slices, not drawn from the union (r4 row 14)"
    # `doc/v6b-holdout-2026-10-24.md` §5: the quotas PINNED, computed once on the built view as
    # `stratified_limits(1000, evaluated pools)` — so a pool that shrinks is refused at design time
    # instead of silently re-spreading the 1,000 rows. The pinned table draws exactly the design the
    # unpinned stratified one would on this view (`heldout_design` takes the same quotas either way).
    from scmd.eval.heldout import stratified_limits
    assert dict(ev.limit_per_split) == stratified_limits(ev.limit, POOLS)
    assert [k for k, _ in ev.limit_per_split] == list(V6_SLICES) and sum(v for _, v in ev.limit_per_split) == ev.limit
    # R19: ONE CHECKPOINT PER EPOCH, every one kept — so both reads, the 1x branch's source and the
    # epoch-16 stop clause are all checkpoint steps (r4's 8,410 put none of them on a whole epoch)
    assert spec.ckpt_keep_all and spec.ckpt_every_steps == SCHED.spe and spec.ckpt_keep_epochs == ()
    for step in (TRUNK_STEPS, ONE_X, BRANCH_STEP, SCHED.stop16):
        assert step % spec.ckpt_interval == 0 and step % spec.steps_per_epoch == 0, step
    assert spec.model_tier == "pilot_v6"


def _batch(spec: R.RunSpec) -> int:
    return spec.micro_batch * spec.accum_steps


@pytest.mark.parametrize("name", V6_TRUNKS)
def test_every_v6_trunk_carries_the_epoch_schedule_of_its_own_n_examples(name):
    """R19 (2026-10-25): the trunk's literals ARE `epoch_schedule(data.n_examples, micro x accum)`'s —
    `run.epochs = e3`, `optim.schedule_total_steps = e3 x spe`, `optim.decay_frac = c1 / e1` (EXACTLY,
    as a float: the branch's decay must round back onto its epoch boundary), `ckpt.every_steps = spe`
    (one checkpoint per epoch, all kept). Derived from the CONFIG's own count, so a re-pin of
    `n_examples` (the v6b view; A6's own view) turns this red until the schedule moves with it."""
    spec = _spec(name, seed=1)
    s = epoch_schedule(spec.n_examples, _batch(spec))
    assert spec.steps_per_epoch == s.spe
    assert (spec.epochs, spec.schedule_total_steps) == (s.e3, s.read_3x)
    assert spec.decay_frac == s.decay_frac, (spec.decay_frac, s.decay_frac)
    assert spec.schedule_shape == "wsd" and spec.total_steps == spec.schedule_steps == s.read_3x
    assert spec.ckpt_every_steps == s.ckpt_every == s.spe and spec.ckpt_keep_all
    sched = spec.train_config(tokens_per_example=1, **_rows_kw(spec)).schedule()
    assert (sched.shape, sched.total_steps, sched.decay_start) == ("wsd", s.read_3x, s.trunk_decay_start)
    assert sched.lr(s.read_3x) == spec.floor_lr


def test_the_v6b_trunk_is_90_epochs_and_its_1x_read_is_epoch_30():
    """The v6b view's numbers, read off the base config (the rule's output pinned on purpose in
    `test_train_epoch_schedule.py`): 3 x 30 = 90 epochs = 745,380 steps, the decay over the last
    3 x 2 = 6 epochs (from 695,688 = 84 x 8,282), the 1x read at epoch 30 = 248,460 steps — 1.52%
    under v5e's 252,300-step budget, the nearest whole epoch to it (252,300 / 8,282 = 30.46). v6a's
    were 87 / 29 epochs at 8,629 steps/epoch, -0.82%."""
    spec = _spec("pilot40m-v6", seed=1)
    assert spec.steps_per_epoch == -(-N_TRAIN // 64) == SCHED.spe
    assert spec.epochs == SCHED.e3 == 3 * SCHED.e1 == 90
    assert SCHED.trunk_decay_start == (SCHED.e3 - 3 * SCHED.c1) * SCHED.spe
    assert abs(ONE_X - 252_300) < SCHED.spe / 2, "1x is the whole epoch nearest v5e's budget"
    assert round(100 * (ONE_X / 252_300 - 1), 2) == -1.52


def test_re_pinning_n_examples_without_re_deriving_epochs_is_refused():
    """A stale `run.epochs` stops the run before the schedule's end: one epoch short of the trunk
    (e3 - 1) stops mid-cooldown, and the r4 placeholder's 73 before the decay starts at all. `RunSpec`
    refuses both, also through the CLI; e3 covers the trunk exactly."""
    pin = {"data.n_examples": N_TRAIN}
    for epochs in (73, SCHED.e3 - 1):
        with pytest.raises(R.RunError, match=rf"schedule_total_steps .{TRUNK_STEPS}. is longer than "
                                             rf"the run .{epochs * SCHED.spe} steps"):
            _spec("pilot40m-v6", seed=1, **pin, **{"run.epochs": epochs})
    assert 73 * SCHED.spe < SCHED.trunk_decay_start < (SCHED.e3 - 1) * SCHED.spe
    assert R.main(["--config", str(CONFIGS / "pilot40m-v6.toml"), "--dry-run", "--set", "seed=1",
                   "--set", f"run.epochs={SCHED.e3 - 1}"]) == 2
    spec = _spec("pilot40m-v6", seed=1, **pin, **{"run.epochs": SCHED.e3})
    assert spec.total_steps == TRUNK_STEPS


def test_a_warmup_not_shorter_than_the_run_is_refused_at_parse_time():
    """`optim.warmup_steps >= total_steps` is refused by `RunSpec`, before any `LrSchedule` exists:
    at the run's length exactly (e3 x spe) and past it. The shipped 2,000 loads."""
    total = SCHED.read_3x
    for warmup in (total, 10_000_000):
        with pytest.raises(R.RunError, match=rf"optim.warmup_steps .{warmup}. is not shorter than the run .{total} steps"):
            _spec("pilot40m-v6", seed=1, **{"optim.warmup_steps": warmup})
    spec = _spec("pilot40m-v6", seed=1)
    assert (spec.warmup_steps, spec.total_steps) == (2_000, total)


def _rows_kw(spec: R.RunSpec) -> dict:
    """The view-derived row records `build_runner` passes `train_config` for A1's family filter and
    A1b's subsample (stand-ins: the branch check compares the two sides, which carry the same)."""
    rec = {"n_rows": 1, "rows_sha": "0" * 64}
    return {"train_rows": rec if spec.train_families else None,
            "subsample_rows": rec if spec.train_subsample else None}


def _branch_sets(spec: R.RunSpec) -> dict:
    """`epoch_schedule(...).branch_overrides()` for this arm's own count, as `_spec` keywords."""
    s = epoch_schedule(spec.n_examples, _batch(spec))
    return dict(o.split("=", 1) for o in s.branch_overrides())


#: The 1x branch is the ARM'S OWN config with `branch_overrides()` (R19: `run.epochs = e1` and
#: `optim.schedule_total_steps = e1 x spe`, both schedule-tail keys `ckpt.BRANCH_ALLOWED` admits). A
#: shared cooldown config (`pilot40m-v6-cd1x.toml`, retired 2026-10-20) changed `run.tier`, which
#: `TrainConfig` carries and `BRANCH_ALLOWED` does not admit — every arm's branch was refused — and it
#: could not carry an arm's own knob (A1's `data.train_families`). The cooldown fraction needs no
#: override: the trunk's `decay_frac = c1 / e1` is the branch's too.
BRANCH_SET = dict(o.split("=", 1) for o in SCHED.branch_overrides())


@pytest.mark.parametrize("arm", V6_ARMS)
def test_every_arms_1x_branch_is_its_own_config_with_the_horizon_moved_and_is_admissible(arm):
    """`--branch-from <trunk>/ckpt/step_%08d(e1 - c1) x spe --stop-at-step e1 x spe --set run.epochs=e1
    --set optim.schedule_total_steps=e1 x spe` on the arm's own config: the resolved diff is those two
    keys, the REAL branch check admits it (`ckpt.require_branchable` on the two `TrainConfig`
    records, then `loop.require_lr_prefix` on their schedules — `Runner.branch_from`'s pair), the LR
    agrees with the trunk's at every step up to the branch step, and the cooldown starts exactly
    there, on a whole epoch, as `cooldown_recipe` would place it."""
    from scmd.train import ckpt as C
    from scmd.train import loop as L
    trunk = _spec(arm, seed=1)
    s = epoch_schedule(trunk.n_examples, _batch(trunk))
    branch = _spec(arm, seed=1, **_branch_sets(trunk))
    a, b = _flat(trunk.resolved), _flat(branch.resolved)
    assert sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)) == ["optim.schedule_total_steps",
                                                                          "run.epochs"]
    assert (branch.epochs, branch.schedule_total_steps, branch.schedule_steps) == (s.e1, s.read_1x, s.read_1x)
    if not trunk.curriculum_spec.enabled:
        assert branch.total_steps == s.read_1x        # under a curriculum the length is [curriculum]'s
    recipe = L.cooldown_recipe(s.branch_source, s.read_1x - s.branch_source)
    assert branch.schedule_total_steps == recipe["schedule_total_steps"]
    assert branch.decay_frac == trunk.decay_frac == s.decay_frac
    assert round(s.read_1x * (1.0 - branch.decay_frac)) == s.branch_source
    t_tc = trunk.train_config(tokens_per_example=100, corpus_id="c", **_rows_kw(trunk)).resolved()
    b_tc = branch.train_config(tokens_per_example=100, corpus_id="c", **_rows_kw(branch)).resolved()
    moved = {ln.strip().split(":")[0] for ln in C.require_branchable(t_tc, b_tc)}
    assert moved <= set(C.BRANCH_ALLOWED) and {"schedule_total_steps", "epochs"} <= moved
    t_s, b_s = L.schedule_from_resolved(t_tc), L.schedule_from_resolved(b_tc)
    L.require_lr_prefix(t_s, b_s, s.branch_source)
    assert b_s.decay_start == s.branch_source and t_s.decay_start == s.trunk_decay_start
    # the branch's source is a kept checkpoint of the trunk, named by the checkpoint stem
    assert s.branch_source % trunk.ckpt_interval == 0 and trunk.ckpt_keep_all
    assert s.branch_source_stem("/r/ckpt") == C.stem_for("/r/ckpt", s.branch_source)


def _ckpt_record(monkeypatch, spec: R.RunSpec, step: int) -> dict:
    """The record `v5e-draw` keeps of a checkpoint (`v5e_cli._checkpoint`, the REAL record logic),
    for a checkpoint at `step` written by a run of `spec`: its `config_resolved` is the run's own
    `TrainConfig.resolved()`, exactly as `scmd.train.loop` writes it; only the weights are stubbed."""
    import argparse
    from types import SimpleNamespace

    from scmd.eval import smoke
    from scmd.eval import v5e_cli as V

    cr = spec.train_config(tokens_per_example=1000, corpus_id="c", **_rows_kw(spec)).resolved()
    meta = SimpleNamespace(config_resolved=cr, step=int(step), ema_decay=0.999, ema_n_updates=int(step),
                           host="node1", git_sha="0" * 40)
    monkeypatch.setattr(smoke, "load_eval_model", lambda *a, **k: (object(), object(), meta))
    return V._checkpoint(None, argparse.Namespace(run="r", step=int(step)), spec, "cpu")[3]


@pytest.mark.parametrize("arm", V6_ARMS)
def test_the_reads_are_the_scorers_whole_epoch_headlines_and_a_mid_trunk_epoch_is_not(monkeypatch, arm):
    """The scorer reads a headline only where `epochs_completed == run_epochs` (the whole-epoch rule,
    `v5e_score.s43f_measurements`; WP-M V12-01). Through the real record logic: the 1x branch's last
    checkpoint reads `epochs_completed == run_epochs == e1`, the trunk's end `== e3`, and the trunk's
    OWN epoch-e1 checkpoint is a whole epoch but NOT a headline (`run_epochs` e3 != e1) — a mid-trunk
    read can never stand in for the cooldown endpoint."""
    trunk = _spec(arm, seed=1)
    s = epoch_schedule(trunk.n_examples, _batch(trunk))
    branch = _spec(arm, seed=1, **_branch_sets(trunk))
    one_x = _ckpt_record(monkeypatch, branch, s.read_1x)
    assert (one_x["epochs_completed"], one_x["run_epochs"], one_x["steps_per_epoch"]) == (s.e1, s.e1, s.spe)
    assert one_x["run_tier"] == trunk.tier, "the branch is the arm's own run, keyed by its own tier"
    end = _ckpt_record(monkeypatch, trunk, s.read_3x)
    assert (end["epochs_completed"], end["run_epochs"]) == (s.e3, s.e3)
    mid = _ckpt_record(monkeypatch, trunk, s.read_1x)
    assert mid["epochs_completed"] == s.e1 and mid["run_epochs"] == s.e3 != s.e1
    # the branch's own first checkpoints (after its source) are whole epochs too, and not headlines
    first = _ckpt_record(monkeypatch, branch, s.branch_source + s.spe)
    assert first["epochs_completed"] == s.e1 - s.c1 + 1 and first["run_epochs"] == s.e1 != first["epochs_completed"]


def test_the_epoch_16_stop_clause_checkpoint_is_a_whole_epoch(monkeypatch):
    """V12-07: the stop clause reads `v5e-ptr` at the epoch-16 checkpoint and `v5e-score` keeps a
    pointer file only where `epochs_completed == 16`. At one checkpoint per epoch the trunk's step
    16 x spe IS a checkpoint, and its record says epoch 16 (r4's 8,410 cadence put none of its 90
    checkpoints on a whole epoch)."""
    spec = _spec("pilot40m-v6-none", seed=1)
    assert SCHED.stop16 == 16 * spec.steps_per_epoch and SCHED.stop16 % spec.ckpt_interval == 0
    rec = _ckpt_record(monkeypatch, spec, SCHED.stop16)
    assert (rec["epochs_completed"], rec["run_epochs"]) == (16, SCHED.e3)
    off = _ckpt_record(monkeypatch, spec, SCHED.stop16 + 1)
    assert off["epochs_completed"] is None


def test_a_branch_that_renames_the_tier_is_refused():
    """The defect the retired shared config had, kept as a guard: a branch is the arm's own run
    record continued, so a moved `run.tier` is not a schedule change and is refused by name."""
    from scmd.train import ckpt as C
    trunk = _spec("pilot40m-v6-none", seed=1)
    other = _spec("pilot40m-v6-none", seed=1, **{**BRANCH_SET, "run.tier": "pilot40m-v6-other"})
    t = trunk.train_config(tokens_per_example=100, corpus_id="c").resolved()
    o = other.train_config(tokens_per_example=100, corpus_id="c").resolved()
    with pytest.raises(C.NotBranchable, match="tier"):
        C.require_branchable(t, o)


def test_a1_is_a0_with_one_knob_the_family_filter_on_the_index_stream():
    """X-080 / WP-G: A1 is A0's view, shard, n_examples, trunk and eval with `data.train_families`
    alone — so the resolved diff reads exactly that key and the run tier, `matched_pair_diff` is {}
    (the knob is the arm's, not a matched field), and the step counts are A0's."""
    a0, a1 = _spec("pilot40m-v6-none", seed=1), _spec("pilot40m-v6-a1", seed=1)
    assert a1.train_families == ("mathlib", "init", "std") and a0.train_families == ()
    assert (a1.shard, a1.view_id, a1.n_examples) == (a0.shard, a0.view_id, a0.n_examples)
    assert a1.shard == SHARD and a1.splits_sha256 == a0.splits_sha256 == SPLITS_SHA
    assert (a1.steps_per_epoch, a1.epochs, a1.total_steps, a1.schedule_steps) == \
        (a0.steps_per_epoch, a0.epochs, a0.total_steps, a0.schedule_steps)
    assert a1.schedule_steps == TRUNK_STEPS
    assert a1.eval_spec == a0.eval_spec and a1.model_tier == a0.model_tier == "pilot_v6"
    x, y = _flat(a0.resolved), _flat(a1.resolved)
    assert sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k)) == ["data.train_families", "run.tier"]
    assert "train_families" not in R.MATCHED_FIELDS and R.matched_pair_diff(a0, a1) == {}
    # the v6b view's A1 count (201,912 trainable rows, A1B_N below) at 64 per step: ~78.75 passes
    # over the A1 rows inside the 1x budget (~236.25 over the 3x trunk), against A0's 30 exactly (R19:
    # the 1x read is a whole epoch of A0's population). v6a's: 217,878 -> 3,405 -> ~73.5 / ~220.5.
    a1_pass = -(-A1B_N // 64)
    assert a1_pass == 3_155 and ONE_X / a1_pass == pytest.approx(78.75, abs=0.005)
    assert TRUNK_STEPS / a1_pass == pytest.approx(236.25, abs=0.005)
    assert ONE_X / a0.steps_per_epoch == SCHED.e1 == 30


def test_a8_is_a0_with_the_curriculum_table_its_tier_and_the_trigger_cadence():
    """X-084 / ruling R2 (2026-10-20): A8 = `pilot40m-v6.toml` + `[curriculum]` (cumulative
    init+std -> +mathlib -> +flt+ns_euler, advance on the UNION `heldout_content_loss` by 0.75% relative
    over 3 reads, floor/cap in absolute steps) + `run.tier` + `eval.every_steps = 1000`, and nothing
    else: the resolved diff against A0 is exactly those keys."""
    from scmd.train.curriculum import WATCH_UNION, Trigger
    a0, a8 = _spec("pilot40m-v6-none", seed=1), _spec("pilot40m-v6-curriculum", seed=1)
    x, y = _flat(a0.resolved), _flat(a8.resolved)
    diff = sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k))
    assert diff == ["curriculum.advance", "curriculum.delta", "curriculum.enabled", "curriculum.family_rule",
                    "curriculum.metric", "curriculum.min_delta", "curriculum.patience", "curriculum.phases",
                    "curriculum.total_steps", "curriculum.watch", "eval.every_steps", "run.tier"]
    assert y["run.tier"] == "pilot40m-v6-curriculum" and (x["eval.every_steps"], y["eval.every_steps"]) == (5000, 1000)
    assert set(R.matched_pair_diff(a0, a8)) == {"curriculum_spec"}
    cs = a8.curriculum_spec
    assert cs.enabled and cs.advance == "heldout" and cs.watch == WATCH_UNION and cs.delta == "relative"
    assert (cs.min_delta, cs.patience, cs.total_steps) == (0.0075, 3, TRUNK_STEPS)
    assert [cs.metric_key(p) for p in range(3)] == ["heldout_content_loss"] * 3, "the union, no slice"
    assert [sorted(cs.families_of(p)) for p in range(3)] == [
        ["init", "std"], ["init", "mathlib", "std"], ["flt", "init", "mathlib", "ns_euler", "std"]]
    assert cs.floor_steps() == (0, *A8_FLOORS) and cs.cap_steps() == (0, *A8_CAPS)
    assert ONE_X - cs.cap_steps()[-1] >= ONE_X / 2, "the full mixture holds >= 50% of the 1x budget"
    assert cs.family_of_module("Definitions.Def_Foo") == "flt", "ruling R3: Definitions is in, with flt"
    assert (a8.total_steps, a8.schedule_steps) == (TRUNK_STEPS, TRUNK_STEPS)
    assert a8.eval_spec == R.RunSpec.load(CONFIGS / "pilot40m-v6.toml", ["seed=1", "eval.every_steps=1000"]).eval_spec
    # the phase-1 window holds 20 reads at 1,000 (4 at A0's 5,000): the earliest trigger is the first
    # read at or past the floor (the phase's best) plus `patience` stalls — step 8,000 on v6b, whose
    # floor 4,969 admits the 5,000 read (9,000 on v6a, whose floor 5,005 did not)
    t = Trigger(cs)
    fired = [t.observe(s, {"heldout_content_loss": 2.0}) for s in range(1000, 26000, 1000)]
    first = -(-A8_FLOORS[0] // 1000) * 1000
    assert [a.boundary for a in fired if a is not None] == [first + cs.patience * 1000] == [8000]
    # relative, not absolute: 0.6% below the best is a stall, 0.8% an improvement, at any loss level
    for level in (2.5, 1.2):
        t = Trigger(cs)
        reads = [level, level * 0.994, level * 0.994 * 0.992, level * 0.994 * 0.992 * 0.995,
                 level * 0.994 * 0.992 * 0.990]
        out = [t.observe(6000 + 1000 * i, {"heldout_content_loss": v}) for i, v in enumerate(reads)]
        assert out == [None] * 5 and (t.stall, t.best) == (0, reads[-1]), level


#: A8's phase boundaries (r4 change #15): the r4 deck's 2% / 10% (phase 1) and 20% / 50% (phase 2) of
#: the 1x budget, re-derived on R19's 1x (e1 x spe) — the nearest step, and the LAST cap floored, so
#: the full mixture holds >= 50% of the budget (r4's documented rule; `scmd.train.curriculum`). On the
#: v6b view 4,969 / 24,846 and 49,692 / 124,230 of 248,460 (v6a's were 5,005 / 25,024 and 50,048 /
#: 125,120 of 250,241; r4's 5,046 / 25,230 and 50,460 / 126,150 of 252,300).
A8_FLOORS = (round(0.02 * ONE_X), round(0.20 * ONE_X))
A8_CAPS = (round(0.10 * ONE_X), ONE_X // 2)


def test_a8s_phase_boundaries_are_r4s_fractions_of_the_epoch_aligned_1x_budget():
    """The config's literals are the fractions above, and A8's shipped cadence (1,000) is admissible
    under V09-05's check (>= patience + 1 reads inside every [floor, cap) window): 20 reads in phase
    1's, 75 in phase 2's."""
    cs = _spec("pilot40m-v6-curriculum", seed=1).curriculum_spec
    assert (cs.floor_steps()[1:], cs.cap_steps()[1:]) == (A8_FLOORS, A8_CAPS)
    assert (A8_FLOORS, A8_CAPS) == ((4_969, 49_692), (24_846, 124_230))
    spec = _spec("pilot40m-v6-curriculum", seed=1)
    reads = [sum(map(spec.eval_spec.due, range(f, c))) for f, c in zip(A8_FLOORS, A8_CAPS)]
    assert reads == [20, 75] and min(reads) >= cs.patience + 1


def test_a8s_1x_branch_anneals_before_the_trunk_but_never_before_its_last_boundary():
    """The arm's own config with the 1x `branch_overrides()` resolves (the curriculum's last cap lies
    inside the branch's schedule) and is branchable (the [curriculum] table is the trunk's,
    total_steps included); a schedule ending before the last cap is refused."""
    _spec("pilot40m-v6-curriculum", seed=1, **BRANCH_SET)
    last = A8_CAPS[-1]
    with pytest.raises(R.RunError, match=f"last boundary, step {last}"):
        _spec("pilot40m-v6-curriculum", seed=1, **{"optim.schedule_total_steps": last - 1})
    with pytest.raises(R.RunError, match="disagree"):
        _spec("pilot40m-v6-curriculum", seed=1, **{"optim.schedule_total_steps": TRUNK_STEPS + 1})


#: A1's kept-row count on the v6b view (`family_rows` over `identity`'s train universe, RUN on node1
#: 2026-10-26, WP-P7; WP-O's dry run measured 201,912 on the same rule). v6a's was 217,878 (WP-L), the
#: stand-in's 226,829.
A1B_N, A1B_SEED = 201_912, 20_261_020


def test_a1b_is_a0_with_one_knob_the_subsample_at_a1s_row_count():
    """X-088 / ruling R12: A1b = `pilot40m-v6.toml` + `data.train_subsample = {n, seed}` + `run.tier`;
    the resolved diff against A0 is exactly those two keys, `matched_pair_diff` is {} (the arm's
    knob), the step counts are A0's, and n is A1's kept-row count on the v6b view (201,912; v6a's
    217,878, the stand-in's 226,829) — checked against the view itself by the next test."""
    a0, a1b = _spec("pilot40m-v6-none", seed=1), _spec("pilot40m-v6-a1b", seed=1)
    assert a1b.train_subsample == (A1B_N, A1B_SEED) and a0.train_subsample == ()
    assert a1b.train_families == () and not a1b.curriculum_spec.enabled
    assert (a1b.shard, a1b.view_id, a1b.n_examples, a1b.eval_spec, a1b.model_tier) == \
        (a0.shard, a0.view_id, a0.n_examples, a0.eval_spec, a0.model_tier)
    assert (a1b.steps_per_epoch, a1b.epochs, a1b.total_steps, a1b.schedule_steps) == \
        (a0.steps_per_epoch, a0.epochs, a0.total_steps, a0.schedule_steps)
    x, y = _flat(a0.resolved), _flat(a1b.resolved)
    assert sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k)) == [
        "data.train_subsample.n", "data.train_subsample.seed", "run.tier"]
    assert y["run.tier"] == "pilot40m-v6-a1b" and R.matched_pair_diff(a0, a1b) == {}
    body = [ln for ln in (CONFIGS / "pilot40m-v6-a1b.toml").read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]
    assert body == ['include = "pilot40m-v6.toml"', "[run]", 'tier = "pilot40m-v6-a1b"', "[data]",
                    f"train_subsample = {{ n = {A1B_N}, seed = {A1B_SEED} }}"]


#: A4 = A0 + tree (R20): the keys `configs/pilot40m-v6-tree.toml` moves, and nothing else. The two
#: flat-objective knobs go back to their defaults (the tree objective reads neither and refuses them
#: set, `RunSpec.check_tree`), and the in-loop eval is off (no tree path; `_build_evaluator` refuses).
A4_TREE_KEYS = ["data.source", "data.tree_sidecar", "eval.enabled", "objective.eos_terminator",
                "objective.pad_weight", "objective.tree_policy", "run.model_tier", "run.tier"]


def test_a4_is_a0_with_the_tree_keys_alone():
    """X-082 / ruling R20 (2026-10-25): A4 includes A0 and moves exactly `A4_TREE_KEYS` — the tree
    tier (`pilot_v6_tree`: `pilot_v6` + the tree decoder, the shown ambient500 core kept), the tree
    source and its sidecar under `data_root`, X-067's frontier policy, A0's two flat-objective knobs
    at their defaults, `[eval]` off — so the view, its count and split, the trunk, the micro-batch and
    the checkpoint policy are A0's. `matched_pair_diff` reads the tree and nothing else."""
    from scmd.model.scmd import TIERS
    a0, a4 = _spec("pilot40m-v6-none", seed=1), _spec("pilot40m-v6-tree", seed=1)
    x, y = _flat(a0.resolved), _flat(a4.resolved)
    assert sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k)) == A4_TREE_KEYS
    assert (y["run.tier"], y["run.model_tier"], y["data.source"]) == ("pilot40m-v6-tree", "pilot_v6_tree", "tree")
    assert y["data.tree_sidecar"] == "scratch/v6/tree/sidecar-v6b" and not y["data.tree_sidecar"].startswith("/")
    assert (a4.tree_policy, a4.eos_terminator, a4.pad_weight) == ("frontier", False, 1.0)
    assert not a4.eval_spec.enabled and a0.eval_spec.enabled
    assert R.matched_pair_diff(a0, a4) == {
        "model_tier": ("pilot_v6", "pilot_v6_tree"), "source": ("shards", "tree"),
        "tree_sidecar": ("", "scratch/v6/tree/sidecar-v6b"), "eos_terminator": (True, False),
        "pad_weight": (0.1, 1.0)}
    assert (a4.view_id, a4.n_examples, a4.split_names, a4.shard) == (a0.view_id, a0.n_examples,
                                                                      a0.split_names, a0.shard)
    assert (a4.steps_per_epoch, a4.epochs, a4.total_steps, a4.schedule_steps) == \
        (a0.steps_per_epoch, a0.epochs, a0.total_steps, a0.schedule_steps)
    m = TIERS[a4.model_tier]
    assert m.tree and m.core_shown and m.n_core == 500 and m.index_pool == 1024
    # the flat values A0 carries are refused on the tree tier, not ignored
    with pytest.raises(R.RunError, match="flat-objective knobs"):
        _spec("pilot40m-v6-tree", seed=1, **{"objective.pad_weight": 0.1})
    body = [ln for ln in (CONFIGS / "pilot40m-v6-tree.toml").read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]
    assert body[0] == 'include = "pilot40m-v6-none.toml"', "A4 is A0 plus the tree"


def test_a1bs_n_is_a1s_family_count_on_the_view_when_the_view_exists():
    """The re-pin guard: n must be A1's kept-row count on the view the config names. Skipped until
    `<shard_root>/<data.shard>/manifest.json` exists; once it does, this goes red until the config's
    n is A1's count there (in the commit that pins the view's id and n_examples)."""
    from scmd.common.paths import load_host_config
    try:
        host = load_host_config()
    except Exception as exc:                               # an unknown host: no view to read
        pytest.skip(f"no host config: {exc}")
    a1, a1b = _spec("pilot40m-v6-a1", seed=1), _spec("pilot40m-v6-a1b", seed=1)
    root = Path(host.shard_root) / a1.shard
    if not (root / "manifest.json").is_file():
        pytest.skip(f"{root} is not built yet")
    from scmd.data.view.shard2 import Shard2
    from scmd.train import v5e as V
    from scmd.train.curriculum import family_rows
    shard = Shard2(root)
    universe, _doc = V.train_universe(root, shard, a1.split_names)
    kept = family_rows(a1.train_families, list(shard.modules), shard.module.tolist(), universe)
    assert a1b.train_subsample[0] == len(kept), (
        f"configs/pilot40m-v6-a1b.toml: n = {a1b.train_subsample[0]} and A1 keeps {len(kept)} rows of "
        f"{root} — re-pin n to A1's count on this view")


def test_the_separate_a1_view_spec_is_kept_and_marked_superseded():
    path = CONFIGS.parent / "config" / "views" / "v6a-ml-cst2k-encode-a1.toml"
    head = path.read_text(encoding="utf-8").splitlines()[0]
    assert head.startswith("# SUPERSEDED 2026-10-20")
    body = [ln for ln in (CONFIGS / "pilot40m-v6-a1.toml").read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]
    assert body == ['include = "pilot40m-v6.toml"', "[run]", 'tier = "pilot40m-v6-a1"', "[data]",
                    'train_families = ["mathlib", "init", "std"]'], "A1 sets the knob and its name, nothing else"


def _flat(d, pre=""):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(_flat(v, f"{pre}{k}."))
        else:
            out[f"{pre}{k}"] = v
    return out


def test_keep_all_prunes_nothing(tmp_path):
    """`[ckpt] keep_all`: `Runner.checkpoint` hands `prune` `keep_last = 0`, which dooms nothing."""
    from types import SimpleNamespace
    from scmd.train import ckpt as C
    seen = {}
    spec = _spec("pilot40m-v6", seed=1)
    runner = R.Runner(spec=spec, host=SimpleNamespace(name="h"), store=SimpleNamespace(run=lambda rid: None),
                      handle=SimpleNamespace(run_id="r", event=lambda *a, **k: None),
                      trainer=SimpleNamespace(step=7, save=lambda d, **kw: tmp_path / "step_00000007"),
                      source=None, paths=R.RunPaths(tmp_path), flops=None, device="cpu")
    real = C.prune
    C.prune = lambda d, **kw: seen.update(kw) or []
    try:
        runner.checkpoint()
    finally:
        C.prune = real
    # WP-F's rule (merged after this test was written): keep-all is DECLARED to `prune`, and `retain = 0`
    # travels with it — an empty window alone would be refused as an accident.
    assert seen["keep_all"] is True and seen["keep_last"] == 0
    d = tmp_path / "ckpt"
    d.mkdir()
    for e in range(1, 6):
        for p in C._paths(C.stem_for(d, e * SCHED.spe)):
            p.write_bytes(b"x")
        C.prune(d, keep_last=0, keep_steps=(), pin_first=0, keep_all=True)
    assert len(C.list_checkpoints(d)) == 5


def test_the_none_arm_differs_from_the_base_in_the_run_tier_alone():
    a = _flat(_spec("pilot40m-v6", seed=1).resolved)
    b = _flat(_spec("pilot40m-v6-none", seed=1).resolved)
    assert sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)) == ["run.tier"]
    assert b["run.tier"] == "pilot40m-v6-none" and b["run.model_tier"] == "pilot_v6"


#: V-C3a (WP-S2, 2026-10-26; X-091): the arm and its graph-blind twin, each A0 with the model tier alone.
MGRAPH = {"pilot40m-v6-mgraph": "pilot_v6_mgraph", "pilot40m-v6-mgraph-attend": "pilot_v6_mgraph_attend"}


@pytest.mark.parametrize("arm", sorted(MGRAPH))
def test_the_v_c3a_arms_are_a0_with_the_model_tier_alone(arm):
    """`include = "pilot40m-v6-none.toml"` plus `run.tier` and `run.model_tier` and nothing else: the
    resolved diff against A0 is the two run keys, `matched_pair_diff` reads the model tier alone, and
    the model tier is A0's with `slot_graph` the one field moved. The twin against the arm differs in
    the same two keys."""
    from dataclasses import fields

    from scmd.model.scmd import TIERS
    a0, arm_spec = _spec("pilot40m-v6-none", seed=1), _spec(arm, seed=1)
    x, y = _flat(a0.resolved), _flat(arm_spec.resolved)
    assert sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k)) == ["run.model_tier", "run.tier"]
    assert (y["run.tier"], y["run.model_tier"]) == (arm, MGRAPH[arm])
    assert R.matched_pair_diff(a0, arm_spec) == {"model_tier": ("pilot_v6", MGRAPH[arm])}
    m, base = TIERS[MGRAPH[arm]], TIERS["pilot_v6"]
    assert [f.name for f in fields(m) if getattr(m, f.name) != getattr(base, f.name)] == ["slot_graph"]
    assert (arm_spec.view_id, arm_spec.n_examples, arm_spec.split_names, arm_spec.eval_spec) == \
        (a0.view_id, a0.n_examples, a0.split_names, a0.eval_spec)
    assert (arm_spec.steps_per_epoch, arm_spec.epochs, arm_spec.total_steps, arm_spec.schedule_steps) == \
        (a0.steps_per_epoch, a0.epochs, a0.total_steps, a0.schedule_steps)
    assert arm_spec.eval_spec.every_steps > 0, "the mgraph probe reads at the eval cadence"
    body = [ln for ln in (CONFIGS / f"{arm}.toml").read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]
    assert body == ['include = "pilot40m-v6-none.toml"', "[run]", f'tier = "{arm}"',
                    f'model_tier = "{MGRAPH[arm]}"']
    twin, arm_ = _spec("pilot40m-v6-mgraph-attend", seed=1), _spec("pilot40m-v6-mgraph", seed=1)
    assert R.matched_pair_diff(arm_, twin) == {"model_tier": ("pilot_v6_mgraph", "pilot_v6_mgraph_attend")}


# `test_no_host_admits_a_v6_pilot_tier_yet` is replaced by the two-sided placement test
# `tests/unit/test_v6_placement.py` (WP-P2, 2026-10-25): a v6 tier a host admits has a pre-flight in
# a committed queue for that host, and vice versa.


def test_the_v6_population_fixture_is_drawn_on_the_pinned_view_and_partition():
    """`tests/fixtures/eval_populations_v6.json` re-derived IN PLACE on the v6b view (WP-P7;
    `doc/v6b-holdout-2026-10-24.md` §4): every slice's population names the view the configs pin, its
    database and its `splits.json` sha, and its `n` is that slice's evaluated pool — so the pinned
    in-loop quotas and the scored populations are one population. The tree rule
    (`scmd.train.tree.population_shas`, R11: the committed fixture DRAWN ON THE RUN'S VIEW) resolves
    it for the pinned view, one names_sha256 per slice; the v6a view has no fixture any more, which is
    refused by name (nothing trains on v6a)."""
    import json
    from types import SimpleNamespace

    from scmd.train import tree as T
    path = CONFIGS.parent / "tests" / "fixtures" / "eval_populations_v6.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    pops = doc["populations"]
    assert set(pops) == set(V6_SLICES) and doc.get("design") == "A" and doc["final"] is False
    for sl, e in pops.items():
        assert (e["view_id"], e["database_id"], e["splits_sha256"], e["view_stage"]) == \
            (VIEW_ID, DATABASE_ID, SPLITS_SHA, "encode"), sl
        assert e["n"] == len(e["names"]) == len(e["const_ids"]) == POOLS[sl], sl
    rel, shas = T.population_shas(SimpleNamespace(manifest={"view": {"view_id": VIEW_ID}}))
    assert rel == "tests/fixtures/eval_populations_v6.json"
    assert shas == {sl: pops[sl]["names_sha256"] for sl in sorted(V6_SLICES)}
    v6a = "9ba56a785b214a99e39625bfe0c4b2f666e45ddd79271c0584aa8105b397fb89"
    with pytest.raises(T.TreeError, match="no committed population fixture was drawn on view 9ba56a785b214a99"):
        T.population_shas(SimpleNamespace(manifest={"view": {"view_id": v6a}}))


def test_the_committed_ambient500_core_list_was_built_on_the_pinned_encode_view():
    """`config/views/cores/ambient500.json` (`cli2 cores --recipe ambient500` on the v6b view, WP-P7
    2026-10-26 — byte-identical to the v6b build's own `cores-v6b/ambient500.json`; WP-A's v6a list,
    committed by WP-L, held the same 500 constants): the arm the v6 tiers name, 500 constants, built
    from the SAME view the configs pin (its train side, on the same database — `resolve_arm` refuses a
    list from another), 413 of them in the view's constants and 87 kept as unused core rows —
    `resolve_arm` reports, never drops, a name the view lacks."""
    import json
    from scmd.data.view.core import Core
    path = CONFIGS.parent / "config" / "views" / "cores" / "ambient500.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert Core.load(path).arm == "ambient500" and len(Core.load(path)) == 500
    spec = _spec("pilot40m-v6", seed=1)
    assert doc["source"]["view_id"] == spec.view_id == VIEW_ID
    assert doc["source"]["database_id"] == DATABASE_ID
    assert doc["source"]["split"] == spec.split and doc["source"]["side"] == "train"
    assert doc["n_train_rows"] == N_TRAIN
    assert (doc["n_in_view_consts"], doc["n_unresolved"], len(doc["unresolved"])) == (413, 87, 87)
