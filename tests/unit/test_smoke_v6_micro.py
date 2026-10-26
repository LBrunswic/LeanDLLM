"""`tools/smoke/v6_micro.py` — the real-view CPU micro smoke, committed (WP-P2, 2026-10-25).

The harness drives `scmd.train.run` subprocesses on the real v6 view, which no unit test does. What
these hold is everything it DECIDES before a process starts and everything it READS after: the
micro schedule is `epoch_schedule`'s on the micro scale (so the branch lands on a whole epoch), each
derived arm is micro-a0 plus EXACTLY its pilot arm's one knob (read from the pilot arm's own config,
scaled where a row count or a step count must be), the branch config the harness launches resolves,
the verdicts read records in the shape `MetricStore` writes, and the A4/A6 hooks refuse by name.
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

from scmd.train.loop import epoch_schedule
from scmd.train.run import RunSpec

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / "tools" / "smoke" / "v6_micro.py"


def _h():
    key = "_smoke_v6_micro"
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, TOOL)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


def _flat(d, pre=""):
    out = {}
    for k, v in d.items():
        out.update(_flat(v, f"{pre}{k}.") if isinstance(v, dict) else {f"{pre}{k}": v})
    return out


def _diff(a: RunSpec, b: RunSpec) -> list[str]:
    x, y = _flat(a.resolved), _flat(b.resolved)
    return sorted(k for k in set(x) | set(y) if x.get(k) != y.get(k))


def test_the_micro_schedule_is_epoch_schedule_on_the_micro_scale():
    """160 subset rows at micro 4 x accum 2 (8 per step): 20 steps/epoch; a 80-step micro budget
    puts the 1x read at epoch 4, its cooldown at one epoch, the branch source at 60, the 3x read at
    240 — every read a whole-epoch checkpoint, as on the pilot."""
    h = _h()
    s = h.micro_schedule(h.DEFAULTS["subset"], h.DEFAULTS["base_steps"])
    assert s == epoch_schedule(160, 8, base_steps=80)
    assert (s.spe, s.e1, s.c1, s.e3, s.branch_source, s.read_1x, s.read_3x) == (20, 4, 1, 12, 60, 80, 240)


@pytest.fixture()
def configs(tmp_path):
    h = _h()
    s = h.micro_schedule(h.DEFAULTS["subset"], h.DEFAULTS["base_steps"])
    return h, s, {arm: h.write_arm_config(tmp_path, arm, s, subset=h.DEFAULTS["subset"])
                  for arm in h.RUNNABLE}


def test_micro_a0_is_micro_v6_on_the_cpu_at_the_micro_schedule(configs):
    h, s, cfgs = configs
    a0 = RunSpec.load(cfgs["a0"], ())
    base = RunSpec.load(REPO / "configs" / "micro-v6.toml", ())
    assert (a0.model_tier, a0.shard, a0.view_id, a0.split) == (base.model_tier, base.shard, base.view_id, base.split)
    assert a0.device == "cpu" and not a0.compile_model and a0.autocast == "fp32"
    assert (a0.n_examples, a0.micro_batch, a0.accum_steps) == (160, 4, 2)
    assert (a0.steps_per_epoch, a0.epochs, a0.schedule_steps) == (s.spe, s.e3, s.read_3x)
    assert (a0.schedule_shape, a0.decay_frac, a0.ckpt_every_steps, a0.ckpt_keep_all) == ("wsd", s.decay_frac, s.spe, True)
    assert a0.eval_spec.enabled and a0.eval_spec.due(s.spe) and a0.eval_spec.due(0)


#: what each derived micro arm adds to micro-a0, by resolved key — its pilot arm's knob (+ its tier)
KNOBS = {"a1": ["data.train_families"],
         "a1b": ["data.train_subsample.n", "data.train_subsample.seed"],
         "a5": ["objective.ar_scoring", "objective.eos_terminator", "objective.pad_weight", "run.arm"],
         "a8": ["curriculum.advance", "curriculum.delta", "curriculum.enabled", "curriculum.family_rule",
                "curriculum.metric", "curriculum.min_delta", "curriculum.patience", "curriculum.phases",
                "curriculum.total_steps", "curriculum.watch", "eval.every_steps", "eval.limit"],
         # WP-P3: A4's tree keys, its pilot model tier swapped for the micro rung's (`micro_v6_tree`)
         "a4": ["data.source", "data.tree_sidecar", "eval.enabled", "objective.eos_terminator",
                "objective.pad_weight", "objective.tree_policy", "run.model_tier"],
         # WP-S2: V-C3a and its twin, the pilot model tier swapped for the micro rung's
         "mgraph": ["run.model_tier"], "mgraph-attend": ["run.model_tier"]}
PILOT = {"a1": ("pilot40m-v6", "pilot40m-v6-a1"), "a1b": ("pilot40m-v6", "pilot40m-v6-a1b"),
         "a5": ("pilot40m-v6-none", "ar40m-v6"), "a8": ("pilot40m-v6", "pilot40m-v6-curriculum"),
         "a4": ("pilot40m-v6-none", "pilot40m-v6-tree"),
         "mgraph": ("pilot40m-v6-none", "pilot40m-v6-mgraph"),
         "mgraph-attend": ("pilot40m-v6-none", "pilot40m-v6-mgraph-attend")}


@pytest.mark.parametrize("arm", sorted(KNOBS))
def test_each_derived_micro_arm_is_micro_a0_plus_its_pilot_arms_one_knob(configs, arm):
    """The knob is READ from the pilot arm's own config (its raw table minus `include` and the tier),
    so a micro arm cannot drift from its pilot: the micro diff equals the pilot diff key for key
    (a8's [eval] keys aside: the scaled cadence and limit the micro trigger needs)."""
    h, s, cfgs = configs
    a0, m = RunSpec.load(cfgs["a0"], ()), RunSpec.load(cfgs[arm], ())
    assert _diff(a0, m) == sorted([*KNOBS[arm], "run.tier"]) and m.tier == f"micro-v6-{arm}"
    base, pilot = (RunSpec.load(REPO / "configs" / f"{n}.toml", ()) for n in PILOT[arm])
    pilot_knob = [k for k in _diff(base, pilot) if k != "run.tier"]
    assert [k for k in KNOBS[arm] if not k.startswith("eval.")] == [k for k in pilot_knob if not k.startswith("eval.")]
    if arm == "a1":
        assert m.train_families == pilot.train_families
    if arm == "a1b":
        n, seed = pilot.train_subsample
        assert m.train_subsample == (round(n * 160 / pilot.n_examples), seed)
    if arm == "a5":
        assert (m.arm, m.ar_scoring, m.eos_terminator, m.pad_weight) == \
            (pilot.arm, pilot.ar_scoring, pilot.eos_terminator, pilot.pad_weight)
    if arm == "a4":
        assert (m.model_tier, pilot.model_tier) == ("micro_v6_tree", "pilot_v6_tree")
        assert (m.source, m.tree_sidecar, m.tree_policy, m.eos_terminator, m.pad_weight) == \
            (pilot.source, pilot.tree_sidecar, pilot.tree_policy, pilot.eos_terminator, pilot.pad_weight)
        assert not m.eval_spec.enabled and h.ARMS["a4"].heldout is False
    if arm in ("mgraph", "mgraph-attend"):
        want = {"mgraph": ("micro_v6_mgraph", "pilot_v6_mgraph"),
                "mgraph-attend": ("micro_v6_mgraph_attend", "pilot_v6_mgraph_attend")}[arm]
        assert (m.model_tier, pilot.model_tier) == want
        assert h.ARMS[arm].mgraph and h.ARMS[arm].heldout and m.eval_spec.every_steps == s.spe
    if arm == "a8":
        cs, pc = m.curriculum_spec, pilot.curriculum_spec
        assert (cs.advance, cs.watch, cs.delta, cs.min_delta, cs.patience) == \
            (pc.advance, pc.watch, pc.delta, pc.min_delta, pc.patience)
        assert [p.name for p in cs.phases] == [p.name for p in pc.phases]
        assert [sorted(cs.families_of(i)) for i in range(3)] == [sorted(pc.families_of(i)) for i in range(3)]
        assert cs.total_steps == s.read_3x and max(cs.cap_steps()) <= s.read_1x


@pytest.mark.parametrize("arm", ["a0", "a1", "a1b", "a5", "a8", "a4", "mgraph", "mgraph-attend"])
def test_the_branch_the_harness_launches_resolves_on_a_whole_epoch(configs, arm):
    """`branch_overrides()` on the arm's own micro config: its run ends at E1 x spe, a whole epoch,
    and the scorer's record rule (`epochs_completed = step // spe` when it divides) reads E1 there."""
    h, s, cfgs = configs
    b = RunSpec.load(cfgs[arm], s.branch_overrides())
    assert (b.epochs, b.schedule_steps, b.steps_per_epoch) == (s.e1, s.read_1x, s.spe)
    assert s.read_1x % b.steps_per_epoch == 0 and s.read_1x // b.steps_per_epoch == b.epochs


def test_the_a6_hook_refuses_by_name_and_a4_is_registered(tmp_path):
    h = _h()
    s = h.micro_schedule(160, 80)
    for arm, who in (("a6", "WP-P4"),):
        assert arm in h.HOOKS and arm not in h.RUNNABLE
        with pytest.raises(SystemExit, match=who):
            h.write_arm_config(tmp_path, arm, s, subset=160)
    # WP-P3 (2026-10-25): A4 is runnable — the tree tier's micro rung, no held-out rows read
    assert "a4" in h.RUNNABLE and "a4" not in h.HOOKS and h.ARMS["a4"].heldout is False


def test_the_smoke_box_links_a4s_sidecar_where_its_config_reads_it(tmp_path, monkeypatch):
    """The throwaway host's `data_root` is `<out>/box`, so A4's `data.tree_sidecar` (relative to
    data_root, `configs/pilot40m-v6-tree.toml`'s) must be linked there to the real one — the v6 sidecar
    the integrator builds, not tree_micro's v5e one. Before it exists the link dangles and the run's
    `TreeSource` refuses by name ("no scmd-tree/1 sidecar at …")."""
    import os
    h = _h()
    import tree_micro as T
    for k in ("SCMD_CONFIG_DIR", "SCMD_HOST", "PYTHONNOUSERSITE", "CUDA_VISIBLE_DEVICES"):
        monkeypatch.setenv(k, os.environ.get(k, ""))           # make_box writes os.environ; restored
    monkeypatch.setattr(T, "DATA", tmp_path / "data")
    rel = RunSpec.load(REPO / "configs" / "pilot40m-v6-tree.toml", ()).tree_sidecar
    assert h.a4_sidecar_rel() == Path(rel) and not Path(rel).is_absolute()
    monkeypatch.setattr(T, "SIDECAR_REL", T.SIDECAR_REL)       # restored after make_box rebinds it
    monkeypatch.setattr(T, "VIEW", T.VIEW)
    h.make_box(tmp_path / "out")
    link = tmp_path / "out" / "box" / rel
    assert link.is_symlink() and Path(os.readlink(link)) == (tmp_path / "data" / rel).resolve()
    assert (tmp_path / "out" / "box" / "shards" / h.VIEW).is_symlink()


def test_the_smoke_box_links_the_view_the_micro_config_pins():
    """The box's shard link is `configs/micro-v6.toml`'s `data.shard` (every micro arm config
    inherits it), read from the config — so the v6b re-pin moves the smoke onto the view it pins
    (WP-P7), where a restated name would have kept smoking the old view."""
    h = _h()
    assert h.VIEW == RunSpec.load(REPO / "configs" / "micro-v6.toml", ()).shard
    assert h.VIEW == RunSpec.load(REPO / "configs" / "pilot40m-v6.toml", ()).shard


# ── the verdicts, on records in the shape MetricStore writes ──────────────────────────────────────
def _steps(n, *, loss0=3.0, lr=3e-4, start=1):
    return {i: {"kind": "step", "step": i, "loss": loss0 - 0.01 * i, "grad_norm_preclip": 1.0 + i,
                "lr": lr, "step_ms": 900.0, "epoch": 0} for i in range(start, n + 1)}


def _evals(steps_at, slices=("mathlib", "p2m", "ns_euler", "init", "std"), key="heldout_content_loss"):
    out = []
    for st in steps_at:
        out.append({"kind": "eval", "step": st, "name": key, "value": 7.0})
        out += [{"kind": "eval", "step": st, "name": f"{key}/{sl}", "value": 7.0} for sl in slices]
    return out


def test_the_ar_arm_s_fit_reads_its_own_estimators_five_slice_rows():
    """A5 (the AR twin) scores held-out rows with the AR estimator (`ar_nll_allpos_v1`), which writes
    `heldout_loss/<slice>` and no class split — the class rows (`heldout_content_loss/...`) are the
    diffusion estimator's. The v6b smoke matrix (2026-10-26) failed a5's fit for the missing content
    rows while its eval wrote all five `heldout_loss/<slice>` rows: the harness, not the arm."""
    h = _h()
    assert h.ARMS["a5"].heldout_key == "heldout_loss" and h.ARMS["a0"].heldout_key == "heldout_content_loss"
    ar = _evals([0, 20], key="heldout_loss")
    assert h.fit_verdict(_steps(20), ar, n=20, heldout=True, heldout_key="heldout_loss")["ok"]
    assert not h.fit_verdict(_steps(20), ar, n=20, heldout=True)["ok"], "a diffusion arm needs the content rows"
    assert not h.fit_verdict(_steps(20), _evals([0, 20], key="heldout_loss", slices=("mathlib",)), n=20,
                             heldout=True, heldout_key="heldout_loss")["ok"]


def test_the_fit_verdict_needs_falling_finite_loss_and_the_five_slice_rows():
    h = _h()
    ok = h.fit_verdict(_steps(20), _evals([0, 20]), n=20, heldout=True)
    assert ok["ok"] and ok["loss"]["falls"] and ok["heldout_slices"] == sorted(h.V6_SLICES)
    assert not h.fit_verdict(_steps(20), _evals([0, 20], slices=("mathlib",)), n=20, heldout=True)["ok"]
    flat = {i: {**r, "loss": 3.0} for i, r in _steps(20).items()}
    assert not h.fit_verdict(flat, _evals([20]), n=20, heldout=True)["ok"]
    assert not h.fit_verdict(_steps(19), _evals([20]), n=20, heldout=True)["ok"]
    assert h.fit_verdict(_steps(20), [], n=20, heldout=False)["ok"], "a tree arm reads no held-out rows"


def _mgraph_evals(steps, out=lambda st: 0.0 if st == 0 else 0.01 * st):
    names = ("mgraph_out_ratio", "mgraph_bias_ratio", "mgraph_edge_lift", "mgraph_edge_density",
             "mgraph_ex_with_edge")
    return [{"kind": "eval", "step": st, "name": n, "value": out(st) if n == "mgraph_out_ratio" else 0.5}
            for st in steps for n in names]


def test_the_fit_verdict_of_a_v_c3a_arm_needs_the_mgraph_rows_and_the_block_moving():
    """V-C3a (WP-S2): the five `mgraph_*` rows at step 0 and at least one later read, the out ratio
    exactly 0 at step 0 (the block's `out` is zero) and off 0 once training has moved it."""
    h = _h()
    ok = h.fit_verdict(_steps(20), _evals([0, 20]) + _mgraph_evals([0, 20]), n=20, heldout=True, mgraph=True)
    assert ok["ok"] and ok["mgraph"]["out_ratio"] == {0: 0.0, 20: 0.2}
    assert not h.fit_verdict(_steps(20), _evals([0, 20]), n=20, heldout=True, mgraph=True)["ok"]
    stuck = _mgraph_evals([0, 20], out=lambda st: 0.0)
    assert not h.fit_verdict(_steps(20), _evals([0, 20]) + stuck, n=20, heldout=True, mgraph=True)["ok"]
    late = _mgraph_evals([20])
    assert not h.fit_verdict(_steps(20), _evals([0, 20]) + late, n=20, heldout=True, mgraph=True)["ok"]
    assert h.fit_verdict(_steps(20), _evals([0, 20]), n=20, heldout=True)["ok"], "a0 reads no mgraph rows"


def test_the_branch_verdict_reads_the_equal_prefix_and_the_whole_epoch_record():
    h = _h()
    trunk = _steps(80)
    branch = {i: dict(r) for i, r in _steps(80).items() if i > 60}
    for i in range(63, 81):
        branch[i]["loss"] += 0.5                     # the cooldown has moved the weights by then
    rec = {"step": 80, "steps_per_epoch": 20, "epochs_completed": 4, "run_epochs": 4}
    v = h.branch_verdict(trunk, branch, source=60, end=80, record=rec)
    assert v["ok"] and v["equal_prefix"] == 2 and v["first_step"] == 61 and v["last_step"] == 80
    assert not h.branch_verdict(trunk, branch, source=60, end=80, record={**rec, "run_epochs": 12})["ok"]
    branch[61]["loss"] += 1.0
    assert not h.branch_verdict(trunk, branch, source=60, end=80, record=rec)["ok"]


def test_the_branch_record_is_the_scorers_own(monkeypatch):
    """`checkpoint_record` is `v5e_cli._checkpoint` itself — the record the scorer selects a headline
    by — run on the branch's last checkpoint (here a stubbed loader's meta): `epochs_completed` is
    `step // derived.steps_per_epoch` when it divides, `run_epochs` the config's `epochs`."""
    from types import SimpleNamespace

    from scmd.eval import smoke

    h = _h()
    cr = {"derived": {"steps_per_epoch": 20}, "epochs": 4, "tier": "micro-v6", "seed": 1}
    spec = SimpleNamespace(model_tier="micro_v6", tier="micro-v6", seed=1)
    for step, done in ((80, 4), (70, None)):
        meta = SimpleNamespace(step=step, config_resolved=cr, ema_decay=0.999)
        monkeypatch.setattr(smoke, "load_eval_model", lambda *a, _m=meta, **k: (None, None, _m))
        rec = h.checkpoint_record(None, "r-cd1x", step, spec)
        assert (rec["step"], rec["steps_per_epoch"], rec["epochs_completed"], rec["run_epochs"]) == (step, 20, done, 4)


def test_the_tool_s_mgraph_rows_are_the_probe_s():
    from scmd.train.slot_graph_probe import ROW_NAMES
    assert _h().MGRAPH_ROWS == ROW_NAMES
