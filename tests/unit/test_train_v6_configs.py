"""The v6 configs (`configs/pilot40m-v6.toml`, `-none`, `micro-v6.toml`): what they carry, the encode
view they are pinned to (WP-L, 2026-10-20), and that NO host admits a v6 pilot tier yet (placement is
the orchestrator's). Modelled on `test_train_v5e_configs.py`, which is untouched.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from scmd.common.schemas import V6_SLICES
from scmd.train import run as R

CONFIGS = Path(__file__).resolve().parents[2] / "configs"
V6_PILOTS = ("pilot40m-v6", "pilot40m-v6-none", "pilot40m-v6-a1", "pilot40m-v6-curriculum", "pilot40m-v6-a1b")
#: The arms whose trunk is branched for the 1x read: the arm's OWN config with the horizon overridden.
#: A4 (`pilot40m-v6-tree`, X-082 / R20) branches the same way; the tree keys are not schedule keys.
V6_ARMS = ("pilot40m-v6-none", "pilot40m-v6-a1", "ar40m-v6", "pilot40m-v6-curriculum", "pilot40m-v6-a1b",
           "pilot40m-v6-tree")
V6_CONFIGS = (*V6_PILOTS, "micro-v6")
TRUNK_STEPS, ONE_X, COOLDOWN_3X, BRANCH_STEP = 756_900, 252_300, 50_460, 235_480
#: The built encode view (`v6a-ml-cst2k-encode`, 2026-10-20): its id and its TRAINABLE count — 556,042
#: rows shipped, 3,823 held out by the five slices — as `scmd.train.v5e.identity` computes it.
VIEW_ID = "9ba56a785b214a99e39625bfe0c4b2f666e45ddd79271c0584aa8105b397fb89"
N_TRAIN, N_SHIPPED = 552_219, 556_042


def _spec(name: str, **sets: object) -> R.RunSpec:
    return R.RunSpec.load(CONFIGS / f"{name}.toml", [f"{k}={v}" for k, v in sets.items()])


@pytest.mark.parametrize("name", V6_CONFIGS)
def test_every_v6_config_carries_the_v6_data_contract(name):
    spec = _spec(name, seed=1)
    assert spec.tokenizer == "cst2k" and spec.k_bucket and spec.len_bucket
    assert spec.split_names == V6_SLICES and spec.split == ",".join(V6_SLICES)
    assert spec.shard == "corpus_v6_ml_view" and spec.model_tier.endswith("_v6")
    assert spec.init_seed_from_run is True
    assert spec.eos_terminator and spec.pad_weight == 0.1


@pytest.mark.parametrize("name", V6_CONFIGS)
def test_every_v6_config_is_pinned_to_the_encode_view(name):
    """`data.view_id` is the built encode view's and `data.n_examples` its trainable count; a view
    with another id is refused by `check_view_id` (the pin is a check, not a label)."""
    from scmd.train.v5e import V5eError, check_view_id
    spec = _spec(name, seed=1)
    assert (spec.view_id, spec.n_examples) == (VIEW_ID, N_TRAIN)
    assert check_view_id(spec.view_id, {"view": {"view_id": VIEW_ID}}, shard=spec.shard) == VIEW_ID
    with pytest.raises(V5eError):
        check_view_id(spec.view_id, {"view": {"view_id": "a" * 64}}, shard=spec.shard)


def test_the_pinned_count_is_what_identity_computes_on_the_view_when_it_exists():
    """The identity check itself, on the real view: `identity` re-derives the trainable count from
    the view's splits and refuses any other `n_examples`. Skipped where the view is not present."""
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
    with pytest.raises(V.V5eError, match=f"yields {N_TRAIN} trainable"):
        V.identity(host, _spec("pilot40m-v6", seed=1, **{"data.n_examples": N_TRAIN + 1}))


def test_the_pilot_scores_the_held_out_slices_in_loop_and_keeps_every_checkpoint():
    spec = _spec("pilot40m-v6", seed=1)
    ev = spec.eval_spec
    assert ev.enabled and (ev.every_steps, ev.limit, ev.draws, ev.micro_batch, ev.at_step_zero) == (5000, 1000, 4, 32, True)
    assert ev.stratified, "1,000 rows spread over the slices, not drawn from the union (r4 row 14)"
    assert spec.ckpt_keep_all and spec.ckpt_every_steps == 8410 and spec.ckpt_keep_epochs == ()
    assert TRUNK_STEPS % 8410 == 0 and ONE_X % 8410 == 0 and BRANCH_STEP % 8410 == 0
    assert spec.model_tier == "pilot_v6"


def test_the_trunk_is_a_wsd_schedule_of_756900_steps_with_a_50k_cooldown_at_3x():
    """r4 row 1 (ruling D9): 3 x 252,300 steps, `decay_frac = 50,460 / 756,900`, and `epochs` covers
    the trunk at the encode view's steps/epoch (552,219 rows -> 8,629 -> 88 epochs; the stand-in's
    tally gave 73); the schedule is pinned by `schedule_total_steps`, so `epochs` only has to reach it."""
    spec = _spec("pilot40m-v6", seed=1)
    assert spec.schedule_shape == "wsd" and spec.schedule_total_steps == TRUNK_STEPS
    assert spec.decay_frac == pytest.approx(COOLDOWN_3X / TRUNK_STEPS, abs=1e-6)
    assert round(TRUNK_STEPS * (1.0 - spec.decay_frac)) == TRUNK_STEPS - COOLDOWN_3X == 706_440
    assert spec.steps_per_epoch == -(-N_TRAIN // 64) == 8_629 and spec.epochs == 88
    assert spec.total_steps >= TRUNK_STEPS > (spec.epochs - 1) * spec.steps_per_epoch
    # The loop's own schedule, built from the spec's TrainConfig (a RunSpec carries no `LrSchedule`):
    # it anneals over the trunk, not over `total_steps`, and reaches the floor at the trunk's end.
    sched = spec.train_config(tokens_per_example=1).schedule()
    assert (sched.shape, sched.total_steps, sched.decay_start) == ("wsd", TRUNK_STEPS, 706_440)
    assert sched.lr(TRUNK_STEPS) == spec.floor_lr


def test_re_pinning_n_examples_without_re_deriving_epochs_is_refused():
    """The encode view's 552,219 train-side rows give 8,629 steps/epoch, so the placeholder's 73 epochs
    stop at 629,917 — before the WSD decay starts at 706,440. `RunSpec` refuses it; 88 covers it.

    The config already carries the re-pinned count (WP-L), so the stale input is the EPOCHS, set
    explicitly at that count; 87 (750,723 steps) is the one-short boundary, refused through the CLI too."""
    pin = {"data.n_examples": N_TRAIN}
    with pytest.raises(R.RunError, match=r"schedule_total_steps .756900. is longer than the run .629917 steps"):
        _spec("pilot40m-v6", seed=1, **pin, **{"run.epochs": 73})
    with pytest.raises(R.RunError, match=r"schedule_total_steps .756900. is longer than the run .750723 steps"):
        _spec("pilot40m-v6", seed=1, **pin, **{"run.epochs": 87})
    assert R.main(["--config", str(CONFIGS / "pilot40m-v6.toml"), "--dry-run", "--set", "seed=1",
                   "--set", "run.epochs=87"]) == 2
    spec = _spec("pilot40m-v6", seed=1, **pin, **{"run.epochs": 88})
    assert spec.total_steps >= TRUNK_STEPS > (spec.epochs - 1) * spec.steps_per_epoch


def test_a_warmup_not_shorter_than_the_run_is_refused_at_parse_time():
    """`optim.warmup_steps >= total_steps` is refused by `RunSpec`, before any `LrSchedule` exists:
    at the run's length exactly (759,352 = 88 x 8,629) and past it. The shipped 2,000 loads."""
    total = 88 * 8_629
    for warmup in (total, 10_000_000):
        with pytest.raises(R.RunError, match=rf"optim.warmup_steps .{warmup}. is not shorter than the run .{total} steps"):
            _spec("pilot40m-v6", seed=1, **{"optim.warmup_steps": warmup})
    spec = _spec("pilot40m-v6", seed=1)
    assert (spec.warmup_steps, spec.total_steps) == (2_000, total)


def _cooldown_recipe(step: int, decay_steps: int) -> dict:
    """`scmd.train.loop.cooldown_recipe` (WP-B2, commit 8853597 on v6/gen1) when this lineage carries
    it, else the same arithmetic in place: T' = s + D, f = D / T', round(T' (1 - f)) must be s."""
    from scmd.train import loop as L
    if hasattr(L, "cooldown_recipe"):
        return L.cooldown_recipe(step, decay_steps)
    total = step + decay_steps
    frac = decay_steps / total
    assert round(total * (1.0 - frac)) == step
    return {"schedule_shape": "wsd", "decay_frac": frac, "schedule_total_steps": total}


#: The 1x branch is the ARM'S OWN config with this one override. A shared cooldown config
#: (`pilot40m-v6-cd1x.toml`, retired 2026-10-20) changed `run.tier`, which `TrainConfig` carries and
#: `ckpt.BRANCH_ALLOWED` does not admit — every arm's branch was refused — and it could not carry an
#: arm's own knob (A1's `data.train_families`). The cooldown fraction needs no override: 16,820 /
#: 252,300 = 50,460 / 756,900 = 0.0666667, so the trunk's `decay_frac` is the branch's too.
BRANCH_SET = {"optim.schedule_total_steps": ONE_X}


@pytest.mark.parametrize("arm", V6_ARMS)
def test_every_arms_1x_branch_is_its_own_config_with_the_horizon_moved_and_is_admissible(arm):
    """`--branch-from <trunk>/ckpt/step_000235480 --stop-at-step 252300 --set
    optim.schedule_total_steps=252300` on the arm's own config: the resolved diff is that one key,
    `require_branchable` admits it, the LR agrees with the trunk's at every step up to the branch
    step, and the cooldown starts exactly there."""
    from scmd.train import ckpt as C
    from scmd.train import loop as L
    recipe = _cooldown_recipe(BRANCH_STEP, ONE_X - BRANCH_STEP)
    trunk, branch = _spec(arm, seed=1), _spec(arm, seed=1, **BRANCH_SET)
    a, b = _flat(trunk.resolved), _flat(branch.resolved)
    assert sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)) == ["optim.schedule_total_steps"]
    assert branch.schedule_total_steps == recipe["schedule_total_steps"] == ONE_X
    assert branch.decay_frac == pytest.approx(recipe["decay_frac"], abs=5e-6)
    assert round(ONE_X * (1.0 - branch.decay_frac)) == BRANCH_STEP
    # the four-digit fraction the deck wrote lands one step early: the recipe's assertion is the control
    assert round(ONE_X * (1.0 - 0.06667)) == BRANCH_STEP - 1
    rows = {"n_rows": 1, "rows_sha": "0" * 64} if trunk.train_families else None
    sub = {"n_rows": 1, "rows_sha": "0" * 64} if trunk.train_subsample else None
    t_tc = trunk.train_config(tokens_per_example=100, corpus_id="c", train_rows=rows, subsample_rows=sub).resolved()
    b_tc = branch.train_config(tokens_per_example=100, corpus_id="c", train_rows=rows, subsample_rows=sub).resolved()
    moved = {ln.strip().split(":")[0] for ln in C.require_branchable(t_tc, b_tc)}
    assert moved <= set(C.BRANCH_ALLOWED) and "schedule_total_steps" in moved
    t_s, b_s = L.schedule_from_resolved(t_tc), L.schedule_from_resolved(b_tc)
    L.require_lr_prefix(t_s, b_s, BRANCH_STEP)
    assert b_s.decay_start == BRANCH_STEP and t_s.decay_start == TRUNK_STEPS - COOLDOWN_3X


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
    assert a1.shard == "corpus_v6_ml_view"
    assert (a1.steps_per_epoch, a1.epochs, a1.total_steps, a1.schedule_steps) == \
        (a0.steps_per_epoch, a0.epochs, a0.total_steps, a0.schedule_steps)
    assert a1.schedule_steps == TRUNK_STEPS
    assert a1.eval_spec == a0.eval_spec and a1.model_tier == a0.model_tier == "pilot_v6"
    x, y = _flat(a0.resolved), _flat(a1.resolved)
    assert sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k)) == ["data.train_families", "run.tier"]
    assert "train_families" not in R.MATCHED_FIELDS and R.matched_pair_diff(a0, a1) == {}
    # the encode view's A1 count (217,878 trainable rows, A1B_N below) at 64 per step: ~74 passes over
    # the A1 rows inside the 1x budget, against A0's ~29
    assert -(-A1B_N // 64) == 3_405 and ONE_X / 3_405 == pytest.approx(74.1, abs=0.1)
    assert ONE_X / a0.steps_per_epoch == pytest.approx(29.2, abs=0.1)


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
    assert cs.floor_steps() == (0, 5_046, 50_460) and cs.cap_steps() == (0, 25_230, 126_150)
    assert cs.cap_steps()[-1] == ONE_X // 2, "the full mixture holds >= 50% of the 1x budget"
    assert cs.family_of_module("Definitions.Def_Foo") == "flt", "ruling R3: Definitions is in, with flt"
    assert (a8.total_steps, a8.schedule_steps) == (TRUNK_STEPS, TRUNK_STEPS)
    assert a8.eval_spec == R.RunSpec.load(CONFIGS / "pilot40m-v6.toml", ["seed=1", "eval.every_steps=1000"]).eval_spec
    # the phase-1 window holds 20 reads at 1,000 (4 at A0's 5,000): the earliest trigger is step 9,000
    t = Trigger(cs)
    fired = [t.observe(s, {"heldout_content_loss": 2.0}) for s in range(1000, 26000, 1000)]
    assert [a.boundary for a in fired if a is not None] == [9000]
    # relative, not absolute: 0.6% below the best is a stall, 0.8% an improvement, at any loss level
    for level in (2.5, 1.2):
        t = Trigger(cs)
        reads = [level, level * 0.994, level * 0.994 * 0.992, level * 0.994 * 0.992 * 0.995,
                 level * 0.994 * 0.992 * 0.990]
        out = [t.observe(6000 + 1000 * i, {"heldout_content_loss": v}) for i, v in enumerate(reads)]
        assert out == [None] * 5 and (t.stall, t.best) == (0, reads[-1]), level


def test_a8s_1x_branch_anneals_before_the_trunk_but_never_before_its_last_boundary():
    """The arm's own config with `optim.schedule_total_steps = 252,300` resolves (the curriculum's
    last cap, 126,150, lies inside the branch's schedule) and is branchable (the [curriculum] table is
    the trunk's, total_steps included); a schedule ending before the last cap is refused."""
    _spec("pilot40m-v6-curriculum", seed=1, **BRANCH_SET)
    with pytest.raises(R.RunError, match="last boundary, step 126150"):
        _spec("pilot40m-v6-curriculum", seed=1, **{"optim.schedule_total_steps": 126_149})
    with pytest.raises(R.RunError, match="disagree"):
        _spec("pilot40m-v6-curriculum", seed=1, **{"optim.schedule_total_steps": TRUNK_STEPS + 1})


#: A1's kept-row count on the ENCODE view (re-pinned 2026-10-20, WP-L; the stand-in's was 226,829)
A1B_N, A1B_SEED = 217_878, 20_261_020


def test_a1b_is_a0_with_one_knob_the_subsample_at_a1s_row_count():
    """X-088 / ruling R12: A1b = `pilot40m-v6.toml` + `data.train_subsample = {n, seed}` + `run.tier`;
    the resolved diff against A0 is exactly those two keys, `matched_pair_diff` is {} (the arm's
    knob), the step counts are A0's, and n is A1's kept-row count on the ENCODE view (217,878; the
    stand-in's 226,829 until 2026-10-20) — checked against the view itself by the next test."""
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
                    "train_subsample = { n = 217878, seed = 20261020 }"]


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
    `<shard_root>/corpus_v6_ml_view/manifest.json` exists; once it does, this goes red until the
    config's n is A1's count there (in the commit that pins the view's id and n_examples)."""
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
        for p in C._paths(C.stem_for(d, e * 8410)):
            p.write_bytes(b"x")
        C.prune(d, keep_last=0, keep_steps=(), pin_first=0, keep_all=True)
    assert len(C.list_checkpoints(d)) == 5


def test_the_none_arm_differs_from_the_base_in_the_run_tier_alone():
    a = _flat(_spec("pilot40m-v6", seed=1).resolved)
    b = _flat(_spec("pilot40m-v6-none", seed=1).resolved)
    assert sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k)) == ["run.tier"]
    assert b["run.tier"] == "pilot40m-v6-none" and b["run.model_tier"] == "pilot_v6"


def test_no_host_admits_a_v6_pilot_tier_yet():
    """Placement is the orchestrator's: the tier strings enter the host files with it."""
    import tomllib
    tiers = {_spec(n, seed=1).tier for n in (*V6_PILOTS, "ar40m-v6")}
    assert "ar40m-v6" in tiers, "X-085's AR twin is a run tier no host admits either"
    for host in (CONFIGS.parent / "config" / "hosts").glob("*.toml"):
        allowed = tomllib.loads(host.read_text(encoding="utf-8")).get("gpu", {}).get("tiers_allowed", [])
        assert not (set(allowed) & tiers), f"{host.name} admits {sorted(set(allowed) & tiers)}"


def test_the_committed_ambient500_core_list_was_built_on_the_pinned_encode_view():
    """`config/views/cores/ambient500.json` (WP-A's, from the encode view's `cli2 cores`; committed
    2026-10-20 by WP-L): the arm the v6 tiers name, 500 constants, built from the SAME view the configs
    pin (its train side), 413 of them in the view's constants and 87 kept as unused core rows —
    `resolve_arm` reports, never drops, a name the view lacks."""
    import json
    from scmd.data.view.core import Core
    path = CONFIGS.parent / "config" / "views" / "cores" / "ambient500.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert Core.load(path).arm == "ambient500" and len(Core.load(path)) == 500
    spec = _spec("pilot40m-v6", seed=1)
    assert doc["source"]["view_id"] == spec.view_id == VIEW_ID
    assert doc["source"]["split"] == spec.split and doc["source"]["side"] == "train"
    assert doc["n_train_rows"] == N_TRAIN
    assert (doc["n_in_view_consts"], doc["n_unresolved"], len(doc["unresolved"])) == (413, 87, 87)
