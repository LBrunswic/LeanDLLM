"""`tools/v6_draw_queue.py` (MC-13, WP-P5): one v6 arm endpoint's draw -> verify -> score queues.

What is asserted without a GPU, a checkpoint or Lean: the two emitted files load under queue schema 2
and pass `scmd.pm.supervisor check`; the headline sampler flags equal the S50 draft's pins and an l1seq
job's `--steps` is the model's `Ly`; a tree arm is drawn `sequential` outside `draws/` and printed into
it; the per-arm samplers (AR, DV); the R19 whole-epoch steps; the per-(view, slice) controls and the
per-population floor emitted once; X-087 on the control arm only; the epoch-16 `v5e-ptr`; verify
guarded on each draw's manifest; the named refusals (R19 schedule, host RAM, GAP-M7-008's one card,
an unbuilt view, an unknown stage).
"""
from __future__ import annotations

import json
import re
import sys
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scmd.model.scmd import TIERS  # noqa: E402
from scmd.pm.queue import TIMEOUT_FACTOR, load_queue  # noqa: E402
from scmd.report.queries import load_gates, thresholds  # noqa: E402
from scmd.train.loop import epoch_schedule  # noqa: E402
from tools import v6_draw_queue as DQ  # noqa: E402

DRAFT = REPO / "doc/v6-gates-draft-2026-10-19.toml"
SLICES = ("mathlib", "p2m", "ns_euler", "init", "std")

def _a0_schedule():
    """R19's schedule of A0's base config: `epoch_schedule` over its OWN `data.n_examples` at its micro
    x accum (`tools/v6_draw_queue.py` derives it the same way), so a re-pin of the view moves it."""
    from scmd.train.run import RunSpec
    a0 = RunSpec.load(REPO / "configs" / "pilot40m-v6.toml", ["seed=1"])
    return epoch_schedule(a0.n_examples, a0.micro_batch * a0.accum_steps)


S = _a0_schedule()
#: R19's trunk literals (WP-P1 writes them into every v6 config), stated again on top of the committed
#: arm config: an identity there, and the one place a test config could drift from them
R19 = f"""
[run]
epochs = {S.e3}
[optim]
schedule_total_steps = {S.read_3x}
decay_frac = {S.decay_frac!r}
[ckpt]
every_steps = {S.spe}
"""


def _r19_of(include: str) -> str:
    """R19's schedule overlay for the INCLUDED config's own `data.n_examples` (A6 trains on its own view since
    its 2026-11-08 pin, 534,139 rows; every other arm is A0's count, so this is `R19` for them)."""
    from scmd.train.loop import epoch_schedule
    from scmd.train.run import RunSpec

    spec = RunSpec.load(REPO / "configs" / include, ["seed=1"])
    e = epoch_schedule(spec.n_examples, spec.micro_batch * spec.accum_steps)
    return (f"\n[run]\nepochs = {e.e3}\n[optim]\nschedule_total_steps = {e.read_3x}\n"
            f"decay_frac = {e.decay_frac!r}\n[ckpt]\nevery_steps = {e.spe}\n")


def _cfg(tmp_path: Path, name: str, include: str, extra: str = "") -> Path:
    """The committed arm config + R19's schedule, and `extra` on top of that (a third file, so a table
    `extra` names is never declared twice in one TOML file)."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    r19 = tmp_path / f"{name}-r19.toml"
    r19.write_text(f'include = "{REPO / "configs" / include}"\n{_r19_of(include)}', "utf-8")
    if not extra:
        return r19
    p = tmp_path / f"{name}.toml"
    p.write_text(f'include = "{r19}"\n{extra}', "utf-8")
    return p


def _gates_s50_only(tmp_path: Path) -> Path:
    """The draft's [S50] alone, so a 3x read with no `--stage` meets an absent [S50b]."""
    p = tmp_path / "gates.toml"
    p.write_text('schema_version = 1\n[S50]\nmodule = "runs"\n[S50.thresholds]\ndraws_per_target = 160\n',
                 "utf-8")
    return p


def _run(tmp_path: Path, *extra: str, config: Path | None = None, endpoint: str = "3x",
         run: str = "v6-a0-s1", out: Path | None = None) -> tuple[dict, dict, Path]:
    out = out or tmp_path / "queues"
    camp = tmp_path / "camp"
    cfg = config or _cfg(tmp_path, "a0", "pilot40m-v6-none.toml")
    argv = ["--config", str(cfg), "--run", run, "--endpoint", endpoint, "--host", "node1",
            "--release", "/rel/v6a", "--scmd-bench", "/bench", "--spec", "/bench/corpora/v6a.toml",
            "--campaign", str(camp), "--gates", str(DRAFT), "--stage", "S50", "--draw-stage", "S43f",
            "--cwd", str(REPO),
            "--out-dir", str(out), "--created-at", "2026-10-25T12:00:00.000Z",
            "--until", "2026-11-20T00:00:00.000Z", "--no-bridge", *extra]
    paths = DQ.main(argv)
    assert len(paths) == 2, paths
    gpu, cpu = (tomllib.loads(Path(p).read_text("utf-8")) for p in paths)
    return gpu, cpu, out


def _flag(argv: list[str], name: str) -> str | None:
    return argv[argv.index(name) + 1] if name in argv else None


def _jobs(q: dict, prefix: str) -> list[dict]:
    return [j for j in q["job"] if j["id"].startswith(prefix)]


# ══ the queues load and pass the supervisor's check ══════════════════════════════════════════════
def test_both_queues_load_under_schema_2_and_pass_the_supervisor_check(tmp_path):
    gpu, cpu, out = _run(tmp_path)
    files = sorted(out.glob("*.toml"))
    assert len(files) == 2
    from scmd.pm import supervisor
    for f in files:
        q = load_queue(f)
        assert q.schema == 2 and q.host_id == "node1" and not q.warnings
        for j in q.jobs:
            assert j.expected_minutes and j.timeout_s >= TIMEOUT_FACTOR * j.expected_minutes * 60
            assert j.expected_minutes_source and ("node1" in j.expected_minutes_source
                                                  or "ada-24g" in j.expected_minutes_source)
            assert j.argv[0] == "/usr/bin/env" and "PYTHONNOUSERSITE=1" in j.argv
        assert supervisor.main(["check", "--queue", str(f)]) == 0
    assert all(j["needs_gpu"] for j in gpu["job"]) and not any(j["needs_gpu"] for j in cpu["job"])
    # GAP-M7-008: the card is named in the GPU queue and its note
    assert gpu["cuda_visible_devices"] == "" and "node1|cuda|NVIDIA GeForce RTX 4090" in gpu["note"]


# ══ the headline sampler is the draft's ══════════════════════════════════════════════════════════
@pytest.mark.parametrize("endpoint", ["1x", "3x"])
def test_the_headline_draw_flags_equal_the_draft_pins_and_l1seq_steps_is_the_model_s_ly(tmp_path, endpoint):
    th = thresholds(load_gates(DRAFT), "S50")
    gpu, _cpu, _ = _run(tmp_path, endpoint=endpoint)
    head = next(j for j in gpu["job"] if j["id"] == f"draw-a0-s1-{endpoint}-mathlib")
    a = head["argv"]
    assert _flag(a, "--sampler") == "confidence" and th["sampler"] == "ConfidenceSampler"
    assert _flag(a, "--syntax") == th["sampler_syntax"] == "l1"
    assert int(_flag(a, "--max-take-per-step")) == th["sampler_max_take_per_step"] == 1
    assert float(_flag(a, "--temperature")) == th["sampler_temperature"]
    assert ("--early-exit" in a) is bool(th["sampler_early_exit"])
    assert int(_flag(a, "--batch")) == th["draw_batch"] and int(_flag(a, "--n")) == th["draws_per_target"]
    ly = TIERS["pilot_v6"].ly
    assert int(_flag(a, "--steps")) == ly == 512 == th.get("sampler_steps", ly)
    assert _flag(a, "--population-key") == th["primary_slice"] and _flag(a, "--device") == "cuda"
    assert _flag(a, "--stage") == "S43f"                            # the draw-stage (config/gates.toml)


def test_the_r19_endpoints_read_whole_epochs(tmp_path):
    gpu1, _c, _ = _run(tmp_path / "one", endpoint="1x")
    gpu3, _c, _ = _run(tmp_path / "three", endpoint="3x")
    one = next(j for j in gpu1["job"] if j["id"] == "draw-a0-s1-1x-mathlib")["argv"]
    three = next(j for j in gpu3["job"] if j["id"] == "draw-a0-s1-3x-mathlib")["argv"]
    # 1x: the `<id>-cd1x` branch's last checkpoint, under the branch's own overrides; 3x: the trunk's
    assert _flag(one, "--run") == "v6-a0-s1-cd1x" and int(_flag(one, "--step")) == S.read_1x
    assert all(s in one for s in S.branch_overrides())
    assert _flag(three, "--run") == "v6-a0-s1" and int(_flag(three, "--step")) == S.read_3x
    assert not any(s in three for s in S.branch_overrides())
    g1 = next(j for j in gpu1["job"] if j["id"] == "draw-a0-s1-1x-mathlib")["guard"]
    assert g1.endswith(f"/runs/v6-a0-s1-cd1x/ckpt/step_{S.read_1x:08d}.done")
    assert f"/epoch{S.e1}/" in _flag(one, "--out") and f"/epoch{S.e3}/" in _flag(three, "--out")


def test_slices_and_counts_follow_the_stanza(tmp_path):
    th = thresholds(load_gates(DRAFT), "S50")
    gpu1, _c, _ = _run(tmp_path / "one", endpoint="1x")
    gpu3, _c, _ = _run(tmp_path / "three", endpoint="3x")
    key = lambda q: {_flag(j["argv"], "--population-key"): int(_flag(j["argv"], "--n"))
                     for j in q["job"] if j["id"].startswith("draw-a0-s1-") and j["id"].count("-") == 4}
    assert key(gpu1) == {"mathlib": th["draws_per_target"]}            # the other slices read at 3x
    assert key(gpu3) == {s: (th["draws_per_target"] if s == "mathlib" else
                             th["draws_per_target_other_slices"]) for s in SLICES}


def test_the_parallel_companion_is_the_s43f_sampler_outside_the_scored_draws(tmp_path):
    # WP-S1: the parallel companion is drawn only when M2's companion asks for it (default c1)
    gpu, cpu, _ = _run(tmp_path, "--m2-companion", "parallel")
    par = next(j for j in gpu["job"] if j["id"] == "draw-a0-s1-3x-mathlib-parallel")["argv"]
    assert _flag(par, "--sampler") == "confidence" and int(_flag(par, "--steps")) == 32
    assert "--syntax" not in par and "--max-take-per-step" not in par
    assert "/aux/parallel/draws/" in _flag(par, "--out")      # never a second headline job in draws/
    v = next(j for j in cpu["job"] if j["id"] == "verify-a0-s1-3x-mathlib-parallel")
    assert "/aux/parallel/verdicts/" in _flag(v["argv"], "--out")


# ══ per-arm samplers ═════════════════════════════════════════════════════════════════════════════
#: a v6 tree arm as WP-P3's config will spell it (the tree keys of `configs/pilot40m-tree.toml`)
TREE = ('[run]\ntier = "pilot40m-v6-tree"\nmodel_tier = "pilot_tree"\n[data]\nsource = "tree"\n'
        'tree_sidecar = "/sc/v6tree"\n[objective]\ntree_policy = "frontier"\neos_terminator = false\n'
        'pad_weight = 1.0\n')


def test_a4_is_drawn_tree_sequential_outside_draws_and_printed_into_draws(tmp_path):
    cfg = _cfg(tmp_path, "a4", "pilot40m-v6.toml", TREE)
    gpu, cpu, _ = _run(tmp_path, "--label", "a4", config=cfg)
    d = next(j for j in gpu["job"] if j["id"] == "draw-a4-s1-3x-mathlib")
    a = d["argv"]
    assert _flag(a, "--sampler") == "tree" and _flag(a, "--tree-policy") == "sequential"
    assert _flag(a, "--tree-sidecar") == "/sc/v6tree" and "--syntax" not in a and "--steps" not in a
    raw = _flag(a, "--out")
    assert "/trees/a4/seed1/" in raw
    pr = next(j for j in cpu["job"] if j["id"] == "print-a4-s1-3x-mathlib")
    assert pr["guard"] == f"file_exists:{raw}/manifest.json"
    assert pr["argv"][pr["argv"].index("v5e-print-trees") - 2:][:3] == ["-m", "scmd.eval.cli", "v5e-print-trees"]
    printed = _flag(pr["argv"], "--out")
    assert "/draws/a4/seed1/" in printed and _flag(pr["argv"], "--draws") == raw
    v = next(j for j in cpu["job"] if j["id"] == "verify-a4-s1-3x-mathlib")
    assert v["after"] == ["print-a4-s1-3x-mathlib"] and _flag(v["argv"], "--draws") == printed
    # no flat text controls, no parallel companion on the tree view (R11: its controls are its own)
    assert not _jobs(cpu, "ctl-") and not any(j["id"].endswith("-parallel") for j in gpu["job"])
    assert "tree_gold" in gpu["note"]


def _tree_control_args(argv: list[str]):
    """`argv` (a tree control job's, after its env prefix) parsed by `tools/measure/tree_gold_control.py`'s
    OWN `main` up to its first Lean contact (`bind_oracles`, stubbed to stop there): the flags parse
    and the tool's early refusals (--corrupt on raw, --citations, --jobs) pass."""
    import importlib
    gc = importlib.import_module("tools.measure.tree_gold_control")
    i = argv.index("tools/measure/tree_gold_control.py")

    class Stop(Exception):
        pass
    seen = {}

    def bind(a):
        seen["a"] = a
        if not 1 <= int(a.jobs) <= gc.MAX_JOBS:
            raise SystemExit("jobs")
        raise Stop
    real = gc.bind_oracles
    gc.bind_oracles = bind
    try:
        with pytest.raises(Stop):
            gc.main(argv[i + 1:])
    finally:
        gc.bind_oracles = real
    return seen["a"]


def test_a4s_tree_controls_are_wp_p3s_tool_per_slice_once_and_the_score_waits_for_them(tmp_path):
    """R11 for the tree view (WP-P3 wired the hook): per drawn slice, the tree GOLD control and the tree
    CORRUPT control (`--corrupt CORRUPT_K`, the flat control's K) — `tools/measure/tree_gold_control.py
    --source sidecar` on the run's own sidecar and config, at the slice's family caps (P2M 24/64/64),
    writing `controls/<slice>/tree_{gold,corrupt}/` where v5e-score reads them — each parsing under the
    tool's own CLI; the slice's score runs after both; and a re-emission with the jobs already queued
    emits none (once per view, as the text controls)."""
    cfg = _cfg(tmp_path, "a4", "pilot40m-v6.toml", TREE)
    gpu, cpu, out = _run(tmp_path, "--label", "a4", config=cfg)
    camp = tmp_path / "camp"
    for sl in SLICES:
        for kind in ("gold", "corrupt"):
            j = next(x for x in cpu["job"] if x["id"] == f"tree-ctl-{kind}-{sl}")
            a = j["argv"]
            assert "tools/measure/tree_gold_control.py" in a and not j["needs_gpu"]
            assert _flag(a, "--source") == "sidecar" and _flag(a, "--sidecar") == "/sc/v6tree"
            assert _flag(a, "--population-key") == sl and _flag(a, "--out") == str(camp / "controls" / sl / f"tree_{kind}")
            assert _flag(a, "--corrupt") == (str(DQ.CORRUPT_K) if kind == "corrupt" else None)
            from scmd.lean.v5e_verify import FAMILY_CAPS
            assert (_flag(a, "--cap-gb"), _flag(a, "--heavy-cap-gb"), _flag(a, "--slice-cap-gb")) == \
                tuple(str(x) for x in FAMILY_CAPS[sl])
            ns = _tree_control_args(a)
            assert (ns.source, ns.population_key, ns.corrupt) == ("sidecar", sl, DQ.CORRUPT_K if kind == "corrupt" else 0)
            sc = next(x for x in cpu["job"] if x["id"] == f"score-S50-{sl}")
            assert f"tree-ctl-{kind}-{sl}" in sc["after"]
    assert "tree_gold" in gpu["note"] and "tree_corrupt" in gpu["note"]
    # queued already (this --out-dir): a second endpoint's queue emits no second set
    gpu2, cpu2, _ = _run(tmp_path, "--label", "a4", config=cfg, endpoint="1x", run="v6-a4-s1", out=out)
    assert not _jobs(cpu2, "tree-ctl-")


def test_a4_with_another_sidecar_or_another_policy_is_refused(tmp_path):
    cfg = _cfg(tmp_path, "a4", "pilot40m-v6.toml", TREE)
    with pytest.raises(SystemExit, match="not the sidecar the run trained with"):
        _run(tmp_path, "--label", "a4", "--tree-sidecar", "/sc/other", config=cfg)
    gates = tmp_path / "gates-frontier.toml"
    text = DRAFT.read_text("utf-8")
    assert 'tree_sampler_policy = "sequential"' in text
    gates.write_text(text.replace('tree_sampler_policy = "sequential"', 'tree_sampler_policy = "frontier-random"'),
                     "utf-8")
    with pytest.raises(SystemExit, match="V13-02"):
        _run(tmp_path, "--label", "a4", "--gates", str(gates), config=cfg)


def test_a5_is_drawn_ar_with_no_confidence_knob_on_all_five_slices_at_160(tmp_path):
    th = thresholds(load_gates(DRAFT), "S50")
    cfg = _cfg(tmp_path, "a5", "ar40m-v6.toml")
    gpu, _cpu, _ = _run(tmp_path, "--label", "a5", config=cfg, run="v6-a5-s1")
    heads = [j for j in gpu["job"] if j["id"].startswith("draw-a5-s1-3x-") and j["id"].count("-") == 4]
    assert sorted(_flag(j["argv"], "--population-key") for j in heads) == sorted(SLICES)
    for j in heads:
        a = j["argv"]
        assert _flag(a, "--sampler") == "ar" and int(_flag(a, "--n")) == th["draws_per_target"]
        assert float(_flag(a, "--temperature")) == th["sampler_temperature"]       # `ar_arms`' one pin
        for k in ("--syntax", "--max-take-per-step", "--early-exit", "--steps", "--compact", "--shared-memory"):
            assert k not in a, k


def test_a6_is_drawn_dv_sequentially_and_an_unbuilt_dv_view_is_refused(tmp_path):
    bad = _cfg(tmp_path, "a6bad", "pilot40m-v6-dv.toml", '[data]\nview_id = "placeholder:x"\n')
    with pytest.raises(SystemExit, match="placeholder"):
        _run(tmp_path, "--label", "a6", config=bad, run="v6-a6-s1")
    cfg = _cfg(tmp_path, "a6", "pilot40m-v6-dv.toml", '[data]\nview_id = "' + "d" * 64 + '"\n')
    gpu, _cpu, _ = _run(tmp_path, "--label", "a6", config=cfg, run="v6-a6-s1")
    a = next(j for j in gpu["job"] if j["id"] == "draw-a6-s1-3x-mathlib")["argv"]
    th = thresholds(load_gates(DRAFT), "S50")
    assert _flag(a, "--sampler") == "dv" and _flag(a, "--syntax") == th["sampler_syntax"] == "l1"
    # the scorer holds a `dv_arms` job to sampler_steps / sampler_temperature / sampler_syntax (WP-P1)
    assert int(_flag(a, "--steps")) == TIERS["pilot_v6_dv"].ly == th["sampler_steps"]
    assert float(_flag(a, "--temperature")) == th["sampler_temperature"]
    # WP-P6: DvSampler's exact early exit (exact at steps >= Ly, which the stanza pins)
    assert "--early-exit" in a
    for k in ("--max-take-per-step", "--compact", "--shared-memory"):
        assert k not in a, k
    # --oom-halve as every other arm (the DV path halves since 2026-11-14, `draw_target_dv`)
    assert "--oom-halve" in a
    # its rate is the old no-early-exit measurement, labelled as the upper bound it now is
    d = next(j for j in gpu["job"] if j["id"] == "draw-a6-s1-3x-mathlib")
    assert "UPPER BOUND" in d["expected_minutes_source"] and "no early exit" in d["expected_minutes_source"]


# ══ controls, floors, the stop clause, X-087 ════════════════════════════════════════════════════
def test_controls_and_floors_are_emitted_once_per_slice_and_not_again_by_a_second_arm(tmp_path):
    _gpu, cpu, out = _run(tmp_path)
    for s in SLICES:
        g = next(j for j in cpu["job"] if j["id"] == f"ctl-gold-{s}")["argv"]
        c = next(j for j in cpu["job"] if j["id"] == f"ctl-corrupt-{s}")["argv"]
        assert "--gold" in g and _flag(c, "--gold-corrupt") == "4" and _flag(g, "--device") == "cpu"
        assert _flag(g, "--out").endswith(f"/controls/{s}/gold")
        vg = next(j for j in cpu["job"] if j["id"] == f"verify-ctl-gold-{s}")
        assert _flag(vg["argv"], "--out").endswith(f"/controls/{s}/gold.verdicts.jsonl")
        f = next(j for j in cpu["job"] if j["id"] == f"floor-{s}")["argv"]
        assert _flag(f, "--population-key") == s and _flag(f, "--out").endswith(f"/floor/{s}")
    # a second arm's queue into the same out-dir: the controls and floors are already queued
    cfg = _cfg(tmp_path, "a1", "pilot40m-v6-a1.toml")
    _g2, cpu2, _ = _run(tmp_path, config=cfg, run="v6-a1-s1", out=out)
    assert not _jobs(cpu2, "ctl-") and not _jobs(cpu2, "floor-") and _jobs(cpu2, "verify-a1-")


def test_p2m_is_verified_at_its_64_gb_family_caps_and_the_others_at_the_s43f_ones(tmp_path):
    from scmd.lean import v5e_verify as VV
    _gpu, cpu, _ = _run(tmp_path)
    for s in SLICES:
        a = next(j for j in cpu["job"] if j["id"] == f"verify-a0-s1-3x-{s}")["argv"]
        caps = tuple(int(_flag(a, k)) for k in ("--cap-gb", "--heavy-cap-gb", "--slice-cap-gb"))
        assert caps == VV.FAMILY_CAPS[s], (s, caps)
        assert _flag(a, "--citations") == "on" and "--dense-names" not in a     # the release decides (R1)
    assert VV.FAMILY_CAPS["p2m"] == (24, 64, 64)


def test_verify_is_guarded_on_each_draw_s_manifest_and_score_waits_for_its_slice(tmp_path):
    gpu, cpu, _ = _run(tmp_path)
    outs = {j["id"]: _flag(j["argv"], "--out") for j in gpu["job"] if j["id"].startswith("draw-")}
    for j in cpu["job"]:
        if j["id"].startswith("verify-a0-"):
            src = j["id"].replace("verify-", "draw-", 1)
            assert j["guard"] == f"file_exists:{outs[src]}/manifest.json"
            assert _flag(j["argv"], "--draws") == outs[src]
    sc = next(j for j in cpu["job"] if j["id"] == "score-S50-mathlib")
    a = sc["argv"]
    assert _flag(a, "--stage") == "S50" and _flag(a, "--gates") == "doc/v6-gates-draft-2026-10-19.toml"
    assert _flag(a, "--population-key") == "mathlib" and _flag(a, "--out").endswith("/score-s50/mathlib")
    assert {"verify-a0-s1-3x-mathlib", "verify-a0-s1-3x-mathlib-deps_removed", "floor-mathlib",
            "verify-ctl-gold-mathlib", "verify-ctl-corrupt-mathlib"} <= set(sc["after"])
    assert not any("parallel" in x or "ptr_" in x for x in sc["after"])    # aux reads are not scored here


def test_the_epoch16_ptr_job_reads_the_trunk_s_stop16_checkpoint(tmp_path):
    gpu, _cpu, _ = _run(tmp_path)
    p = next(j for j in gpu["job"] if j["id"] == "ptr16-a0-s1")
    a = p["argv"]
    assert _flag(a, "--run") == "v6-a0-s1" and int(_flag(a, "--step")) == S.stop16 == 16 * S.spe
    assert _flag(a, "--out").endswith("/ptr/a0.seed1.json") and _flag(a, "--population-key") == "mathlib"
    assert p["guard"].endswith(f"/runs/v6-a0-s1/ckpt/step_{S.stop16:08d}.done")
    assert gpu["job"][0]["id"] == "ptr16-a0-s1"


def test_x087_runs_on_the_control_arm_only(tmp_path):
    gpu, _cpu, _ = _run(tmp_path)
    ids = {j["id"]: j["argv"] for j in gpu["job"]}
    dr = ids["draw-a0-s1-3x-mathlib-deps_removed"]
    assert _flag(dr, "--ablation") == "deps_removed" and "/draws/a0+deps_removed/" in _flag(dr, "--out")
    assert "--ptr-first" in ids["draw-a0-s1-3x-mathlib-ptr_first"]
    assert _flag(ids["draw-a0-s1-3x-mathlib-ptr_temperature"], "--ptr-temperature") == "1.5"
    assert _flag(ids["draw-a0-s1-3x-mathlib-ptr_slots_min"], "--ptr-slots-min") == "1"
    for k in ("ptr_first", "ptr_temperature", "ptr_slots_min"):
        assert "/aux/" in _flag(ids[f"draw-a0-s1-3x-mathlib-{k}"], "--out")
        assert _flag(ids[f"draw-a0-s1-3x-mathlib-{k}"], "--syntax") == "l1"     # headline sampler + one knob
    cfg = _cfg(tmp_path, "a8", "pilot40m-v6-curriculum.toml")
    g8, _c, _ = _run(tmp_path / "a8", config=cfg, run="v6-a8-s1")
    assert not any("deps_removed" in j["id"] or "ptr_" in j["id"] for j in g8["job"])
    with pytest.raises(SystemExit, match="X-087"):
        _run(tmp_path / "a8b", "--x087", "yes", config=cfg, run="v6-a8-s1")


# ══ refusals ═════════════════════════════════════════════════════════════════════════════════════
def test_a_config_off_r19_s_whole_epoch_schedule_is_refused(tmp_path):
    cfg = _cfg(tmp_path, "r4", "pilot40m-v6-none.toml", "[ckpt]\nevery_steps = 8410\n")
    with pytest.raises(SystemExit, match="R19.*every_steps 8410"):
        _run(tmp_path, config=cfg)


def test_a_host_with_16_gb_or_less_is_refused(tmp_path, monkeypatch):
    real = DQ.load_host_config

    def small(name=None):
        from dataclasses import replace
        return replace(real(name), ram_gb=16.0)
    monkeypatch.setattr(DQ, "load_host_config", small)
    with pytest.raises(SystemExit, match="V10-g01"):
        _run(tmp_path)


def _draft_with_unit(tmp_path: Path, unit: str) -> Path:
    """The draft with its `draw_card_unit` set to `unit` ("group": the pre-2026-10-31 rule; "arm": the
    2026-10-31 one; the committed draft says "job", the 2026-11-01 ruling)."""
    text = DRAFT.read_text("utf-8")
    text, n = re.subn(r'(?m)^draw_card_unit = "[a-z]+"', f'draw_card_unit = "{unit}"', text)
    assert n == 2
    tmp_path.mkdir(parents=True, exist_ok=True)
    p = tmp_path / f"draft-{unit}.toml"
    p.write_text(text, "utf-8")
    return p


def _drawn_elsewhere(tmp_path: Path, arm: str, endpoint_epoch: int | None = None) -> Path:
    d = tmp_path / "camp" / "draws" / arm / "seed1" / f"epoch{endpoint_epoch or S.e3}" / "mathlib"
    d.mkdir(parents=True)
    (d / "manifest.json").write_text(json.dumps(
        {"draw_identity": "jiaming-US-Desktop-Infinite-RS|cuda|NVIDIA GeForce RTX 4090"}), "utf-8")
    return d


def test_the_committed_draft_s_unit_is_one_card_per_job():
    """The maintainer, 2026-11-01: gen-1 draws on rented RTX 4090s, one card per draw job."""
    for stage in ("S50", "S50b"):
        t = tomllib.loads(DRAFT.read_text("utf-8"))[stage]["thresholds"]
        assert t["draw_card_unit"] == "job" and "role:rented-gpu" in t["draw_hosts"]
        assert t["draw_admission_tflops_min"] == 120.0


def test_under_the_job_unit_other_jobs_of_the_same_arm_may_sit_on_other_cards(tmp_path):
    """a0's 3x mathlib headline drawn on ws-rtx4090 does not hold a0's OTHER jobs to that card; the
    already-drawn job itself is refused (written once: a re-draw elsewhere is a new sample)."""
    _drawn_elsewhere(tmp_path, "a1")
    gpu, _cpu, _out = _run(tmp_path / "x")                       # another arm elsewhere: fine
    assert "ONE JOB per card" in gpu["note"]
    _drawn_elsewhere(tmp_path / "y", "a0")
    with pytest.raises(SystemExit, match="already drawn"):
        _run(tmp_path / "y")


def test_under_the_arm_unit_another_arm_on_another_card_is_allowed(tmp_path):
    """2026-10-31 (under the 2026-09-23 ruling): one card per (arm, checkpoint, seed)."""
    _drawn_elsewhere(tmp_path, "a1")
    gpu, _cpu, _out = _run(tmp_path, "--gates", str(_draft_with_unit(tmp_path, "arm")))
    assert "other arms may be drawn on other cards" in gpu["note"]


def test_under_the_arm_unit_the_same_arm_on_another_card_is_refused(tmp_path):
    _drawn_elsewhere(tmp_path, "a0")
    with pytest.raises(SystemExit, match="GAP-M7-008.*of one arm"):
        _run(tmp_path, "--gates", str(_draft_with_unit(tmp_path, "arm")))


def test_under_the_group_unit_another_arm_on_another_card_is_refused(tmp_path):
    """`draw_card_unit = "group"` (absent: every stanza before 2026-10-31) keeps the old rule."""
    _drawn_elsewhere(tmp_path, "a1")
    with pytest.raises(SystemExit, match="GAP-M7-008"):
        _run(tmp_path, "--gates", str(_draft_with_unit(tmp_path, "group")))


def test_a_group_already_queued_for_another_card_is_refused_by_unit(tmp_path):
    for unit, refused in (("job", False), ("arm", False), ("group", True)):
        t = tmp_path / unit
        gates = str(_draft_with_unit(t, unit))
        _g, _c, out = _run(t, "--gates", gates)
        for f in out.glob("*.toml"):
            f.write_text(f.read_text("utf-8").replace('host_id = "node1"', 'host_id = "ws-rtx5080-top"'), "utf-8")
        cfg = _cfg(t, "a1", "pilot40m-v6-a1.toml")
        if refused:
            with pytest.raises(SystemExit, match="GAP-M7-008"):
                _run(t, "--gates", gates, config=cfg, run="v6-a1-s1", out=out)
        else:
            _run(t, "--gates", gates, config=cfg, run="v6-a1-s1", out=out)


def test_split_jobs_writes_one_draws_file_per_gpu_job_only_under_the_job_unit(tmp_path):
    paths = DQ.main(["--config", str(_cfg(tmp_path, "a0", "pilot40m-v6-none.toml")), "--run", "v6-a0-s1",
                     "--endpoint", "1x", "--host", "node1", "--release", "/rel/v6a", "--scmd-bench", "/bench",
                     "--spec", "/bench/corpora/v6a.toml", "--campaign", str(tmp_path / "camp"), "--gates",
                     str(DRAFT), "--stage", "S50", "--draw-stage", "S43f", "--cwd", str(REPO), "--out-dir",
                     str(tmp_path / "q"), "--created-at", "2026-11-01T12:00:00.000Z", "--until",
                     "2026-11-20T00:00:00.000Z", "--no-bridge", "--split-jobs", "--draws-only"])
    qs = [tomllib.loads(Path(p).read_text("utf-8")) for p in paths]
    assert len(qs) >= 2 and all(len(q["job"]) == 1 and q["job"][0]["needs_gpu"] for q in qs)
    assert all(Path(p).name.endswith(f"-draws-{q['job'][0]['id']}.toml") for p, q in zip(paths, qs))
    with pytest.raises(SystemExit, match="only draw_card_unit = 'job'"):
        _run(tmp_path / "arm", "--split-jobs", "--gates", str(_draft_with_unit(tmp_path / "arm", "arm")))


def test_a_rented_card_is_emitted_by_role_with_its_host_config_named_in_every_job(tmp_path):
    """`vast-4090` is an ephemeral host config (role rented-gpu), not a fleet card: admitted because
    both the draft and the signed [S43f] name `role:rented-gpu`. Its jobs carry SCMD_HOST, and it
    needs its checkout and interpreter named (no fleet entry knows them)."""
    base = ["--config", str(_cfg(tmp_path, "a0", "pilot40m-v6-none.toml")), "--run", "v6-a0-s1", "--endpoint",
            "1x", "--host", "vast-4090", "--release", "/data/scmd-bench/releases-v6b/x", "--scmd-bench", "/b",
            "--spec", "/b/s.toml", "--campaign", str(tmp_path / "camp"), "--gates", str(DRAFT), "--stage",
            "S50", "--draw-stage", "S43f", "--out-dir", str(tmp_path / "q"), "--created-at",
            "2026-11-01T12:00:00.000Z", "--until", "2026-11-20T00:00:00.000Z", "--no-bridge", "--draws-only"]
    with pytest.raises(SystemExit, match="rented card"):
        DQ.main(base)
    paths = DQ.main(base + ["--cwd", "/workspace/draw", "--python", "/usr/bin/python"])
    q = tomllib.loads(Path(paths[0]).read_text("utf-8"))
    assert q["host_id"] == "vast-4090"
    for j in q["job"]:
        assert "SCMD_HOST=vast-4090" in j["argv"] and j["cwd"] == "/workspace/draw"
        assert j["argv"][j["argv"].index("SCMD_HOST=vast-4090") + 1] == "/usr/bin/python"
    assert "role:rented-gpu|cuda|NVIDIA GeForce RTX 4090" in q["note"]
    # without the role in the scored stanza the scorer would leave it UNREAD: refused at emission
    no_role = [str(_no_role_draft(tmp_path)) if x == str(DRAFT) else x for x in base]
    with pytest.raises(SystemExit, match="draw_hosts"):
        DQ.main(no_role + ["--cwd", "/workspace/draw", "--python", "/usr/bin/python", "--out-dir",
                           str(tmp_path / "q3")])


def _no_role_draft(tmp_path: Path) -> Path:
    text = DRAFT.read_text("utf-8").replace(', "role:rented-gpu"]', "]")
    p = tmp_path / "draft-norole.toml"
    p.write_text(text, "utf-8")
    return p


def test_batch_overrides_every_draw_job_and_is_recorded_as_a_performance_knob(tmp_path):
    """The maintainer, 2026-11-01: a bigger draw batch is fine. `batch` is in the scorer's
    SAMPLER_PERF_KNOBS, so arms may differ in it; the note says the draws (not their distribution) move."""
    from scmd.eval.v5e_score import SAMPLER_PERF_KNOBS

    assert "batch" in SAMPLER_PERF_KNOBS
    gpu, _cpu, _out = _run(tmp_path, "--batch", "160", endpoint="1x")
    draws = [j for j in gpu["job"] if "v5e-draw" in j["argv"]]
    assert draws and all(_flag(j["argv"], "--batch") == "160" for j in draws)
    assert "BATCH 160" in gpu["note"] and "performance knob" in gpu["note"]
    gpu32, _c, _o = _run(tmp_path / "default", endpoint="1x")
    assert all(_flag(j["argv"], "--batch") == "32" for j in gpu32["job"] if "v5e-draw" in j["argv"])
    assert "BATCH" not in gpu32["note"]


def test_a_remote_checkout_gets_paths_relative_to_it_never_this_machine_s(tmp_path):
    """--cwd naming another machine's frozen checkout (absent here): the config, population and
    gates come from THIS checkout for validation, and the argv names them relative to the job's cwd."""
    remote = "/nonexistent/remote/LeanDLLM-frozen"
    gpu, _cpu, _out = _run(tmp_path, "--cwd", remote,
                           config=REPO / "configs" / "pilot40m-v6-none.toml", endpoint="1x", run="v6-a0-s1")
    argvs = [a for j in gpu["job"] for a in j["argv"]]
    assert all(j["cwd"] == remote for j in gpu["job"])
    assert not [a for a in argvs if a.startswith(str(REPO))], "a local path leaked into a remote job"
    assert "configs/pilot40m-v6-none.toml" in argvs and "tests/fixtures/eval_populations_v6.json" in argvs


def test_the_3x_default_stage_is_s50b_and_an_absent_stanza_is_refused(tmp_path):
    with pytest.raises(SystemExit, match=r"\[S50b\.thresholds\]"):
        DQ.main(["--config", str(_cfg(tmp_path, "a0", "pilot40m-v6-none.toml")), "--run", "r",
                 "--endpoint", "3x", "--host", "node1", "--release", "/r", "--scmd-bench", "/b",
                 "--spec", "/b/s.toml", "--gates", str(_gates_s50_only(tmp_path)),
                 "--out-dir", str(tmp_path / "q"), "--no-bridge"])


def test_a_draw_stage_the_signed_gates_file_does_not_carry_is_refused(tmp_path):
    cwd = tmp_path / "tree"
    (cwd / "config").mkdir(parents=True)
    (cwd / "config" / "gates.toml").write_text('schema_version = 1\n[S43f]\nmodule = "runs"\n'
                                               '[S43f.thresholds]\ndraw_hosts = ["node1"]\n', "utf-8")
    with pytest.raises(SystemExit, match=r"\[S50\.thresholds\].*config/gates.toml"):
        DQ.main(["--config", str(_cfg(tmp_path, "a0", "pilot40m-v6-none.toml")), "--run", "r",
                 "--endpoint", "1x", "--host", "node1", "--release", "/r", "--scmd-bench", "/b",
                 "--spec", "/b/s.toml", "--gates", str(DRAFT), "--stage", "S50", "--cwd", str(cwd),
                 "--out-dir", str(tmp_path / "q"), "--no-bridge"])


def test_queue_files_are_write_once(tmp_path):
    _g, _c, out = _run(tmp_path)
    with pytest.raises(SystemExit, match="exists"):
        _run(tmp_path, out=out)


@pytest.mark.parametrize("arm", ["a0", "a4", "a5", "a6"])
def test_every_emitted_command_parses_under_the_real_cli_and_its_sampler_knobs_construct(tmp_path, arm):
    """No job may die on its own flags at 03:00: each argv after `scmd.eval.cli` parses under
    `scmd.eval.cli.build_parser()`, every v5e-draw passes `check_sampler_args`, and a confidence
    job's knobs (the X-087 pointer knobs beside l1seq's perf flags included) build a `SamplerConfig`."""
    from scmd.eval import v5e_cli as V
    from scmd.eval.cli import build_parser
    from scmd.model.sample import SamplerConfig
    cfgs = {"a0": ("pilot40m-v6-none.toml", ""), "a4": ("pilot40m-v6.toml", TREE),
            "a5": ("ar40m-v6.toml", ""), "a6": ("pilot40m-v6-dv.toml", '[data]\nview_id = "' + "d" * 64 + '"\n')}
    inc, extra = cfgs[arm]
    gpu, cpu, _ = _run(tmp_path, "--label", arm, config=_cfg(tmp_path, arm, inc, extra), run=f"v6-{arm}-s1")
    ap = build_parser()
    seen = set()
    for j in gpu["job"] + cpu["job"]:
        a = j["argv"]
        if "tools/measure/tree_gold_control.py" in a:
            _tree_control_args(a)                   # WP-P3's tree controls parse under their own tool
            seen.add("tree_gold_control")
            continue
        args = ap.parse_args(a[a.index("scmd.eval.cli") + 1:])
        seen.add(a[a.index("scmd.eval.cli") + 1])
        if a[a.index("scmd.eval.cli") + 1] == "v5e-draw":
            V.check_sampler_args(args)
            if args.sampler == "dv" and not (args.gold or args.gold_corrupt):
                assert V.check_dv_early_exit(args) == TIERS["pilot_v6_dv"].ly    # WP-P6: --early-exit at steps Ly
            if args.sampler == "confidence" and not (args.gold or args.gold_corrupt):
                SamplerConfig(steps=int(args.steps), temperature=float(args.temperature), **V.confidence_knobs(args))
    assert {"v5e-draw", "v5e-verify", "v5e-score", "v5e-ptr"} <= seen
    assert ("v5e-print-trees" in seen) is (arm == "a4")
    assert ("tree_gold_control" in seen) is (arm == "a4")


def test_a6_defaults_to_the_main_campaign_beside_a0(tmp_path, monkeypatch):
    """WP-P6: the scorer pairs arms inside ONE campaign, so A6 — a member of the S50 Holm family —
    draws into `s50_v1` beside A0 (WP-P5 had put it in `s50_v1-dv`, where nothing could pair it); its
    view's controls live beside the text view's, in `controls/<slice>/dv_{gold,corrupt}/` (R11).
    The default campaign is `<data_root>/data/s50_v1`, so data_root is a tmp dir here: the LIVE campaign
    holds real 1x jobs (A0's landed 2026-11-03) that the emitter rightly refuses to draw beside."""
    real = DQ.load_host_config

    def tmp_root(name=None):
        from dataclasses import replace
        return replace(real(name), data_root=tmp_path / "data_root")
    monkeypatch.setattr(DQ, "load_host_config", tmp_root)
    def camp(cfg, label):
        argv = ["--config", str(cfg), "--run", f"v6-{label}-s1", "--endpoint", "1x", "--host", "node1",
                "--release", "/r", "--scmd-bench", "/b", "--spec", "/b/s.toml", "--gates", str(DRAFT),
                "--stage", "S50", "--draw-stage", "S43f", "--cwd", str(REPO), "--label", label,
                "--out-dir", str(tmp_path / label), "--no-bridge", "--controls", "no", "--floor", "no",
                "--ptr16", "no", "--created-at", "2026-10-25T12:00:00.000Z"]
        q = tomllib.loads(DQ.main(argv)[0].read_text("utf-8"))
        return _flag(next(j for j in q["job"] if j["id"].startswith("draw-"))["argv"], "--out")
    a6 = camp(_cfg(tmp_path, "a6", "pilot40m-v6-dv.toml", '[data]\nview_id = "' + "d" * 64 + '"\n'), "a6")
    a0 = camp(_cfg(tmp_path, "a0", "pilot40m-v6-none.toml"), "a0")
    assert "/data/s50_v1/draws/a6/" in a6 and "/data/s50_v1/draws/a0/" in a0


#: A6's config with a BUILT view (the committed one is a placeholder until A6's view exists)
DV6 = '[data]\nview_id = "' + "d" * 64 + '"\n'


def test_a6s_controls_are_its_views_per_slice_once_and_never_the_text_views(tmp_path):
    """R11 for A6 (WP-P6): per drawn slice, A6's GOLD and CORRUPT controls — `v5e-draw --sampler dv
    --gold` / `--gold-corrupt CORRUPT_K` on A6's own config (its view decodes A6's gold), CPU — into
    `controls/<slice>/dv_{gold,corrupt}/`, each verified under the stanza's accept rule into
    `dv_{kind}.verdicts.jsonl`, where v5e-score reads them; the slice's score waits for them; no TEXT
    control is emitted for A6 (those are the text view's), a second endpoint's queue emits no second
    set, and the text arms in the same campaign still emit their own."""
    cfg = _cfg(tmp_path, "a6", "pilot40m-v6-dv.toml", DV6)
    gpu, cpu, out = _run(tmp_path, "--label", "a6", config=cfg, run="v6-a6-s1")
    camp = tmp_path / "camp"
    assert _flag(next(j for j in gpu["job"] if j["id"] == "draw-a6-s1-3x-mathlib")["argv"], "--out") == \
        str(camp / "draws" / "a6" / "seed1" / f"epoch{S.e3}" / "mathlib")
    assert not _jobs(cpu, "ctl-") and not _jobs(cpu, "verify-ctl-")
    for sl in SLICES:
        sc = next(x for x in cpu["job"] if x["id"] == f"score-S50-{sl}")
        for kind, flag in (("gold", "--gold"), ("corrupt", "--gold-corrupt")):
            j = next(x for x in cpu["job"] if x["id"] == f"dv-ctl-{kind}-{sl}")
            a = j["argv"]
            assert not j["needs_gpu"] and _flag(a, "--device") == "cpu" and _flag(a, "--sampler") == "dv"
            assert flag in a and (_flag(a, "--gold-corrupt") == str(DQ.CORRUPT_K) if kind == "corrupt" else True)
            assert _flag(a, "--config") == str(cfg) and _flag(a, "--population-key") == sl
            assert _flag(a, "--out") == str(camp / "controls" / sl / f"dv_{kind}")
            v = next(x for x in cpu["job"] if x["id"] == f"verify-dv-ctl-{kind}-{sl}")
            assert v["after"] == [f"dv-ctl-{kind}-{sl}"] and _flag(v["argv"], "--citations") == "on"
            assert _flag(v["argv"], "--draws") == str(camp / "controls" / sl / f"dv_{kind}")
            assert _flag(v["argv"], "--out") == str(camp / "controls" / sl / f"dv_{kind}.verdicts.jsonl")
            assert f"verify-dv-ctl-{kind}-{sl}" in sc["after"]
    assert "dv_gold" in gpu["note"] and "dv_corrupt" in gpu["note"]
    _g2, cpu2, _ = _run(tmp_path, "--label", "a6", config=cfg, endpoint="1x", run="v6-a6-s1", out=out)
    assert not _jobs(cpu2, "dv-ctl-") and not _jobs(cpu2, "ctl-")
    # the text arm, same campaign, same out-dir: its own view's controls are not A6's, so they are emitted
    _g3, cpu3, _ = _run(tmp_path, out=out)
    assert _jobs(cpu3, "ctl-gold-") and not _jobs(cpu3, "dv-ctl-")


@pytest.mark.parametrize("arm,where", [("a0", "gold/manifest.json"), ("a0", "corrupt/manifest.json"),
                                       ("a6", "dv_gold/manifest.json"), ("a6", "dv_corrupt/manifest.json"),
                                       ("a4", "tree_gold/control.json"), ("a4", "tree_corrupt/control.json")])
def test_an_existing_control_of_another_view_is_refused_by_name_never_skipped(tmp_path, arm, where):
    """A control on disk is skipped (once per (view, slice)) only when it IS this arm's view's: one
    recorded on another view is refused by name, for the text controls (as before, now both kinds),
    A6's (WP-P6) and the tree view's (WP-P3's note: the launcher skipped a foreign tree control.json and
    left the refusal to the scorer). The same control on the arm's own view is skipped, not refused."""
    cfgs = {"a0": (_cfg(tmp_path, "a0", "pilot40m-v6-none.toml"), "v6-a0-s1"),
            "a6": (_cfg(tmp_path, "a6", "pilot40m-v6-dv.toml", DV6), "v6-a6-s1"),
            "a4": (_cfg(tmp_path, "a4", "pilot40m-v6.toml", TREE), "v6-a0-s1")}
    cfg, run = cfgs[arm]
    from scmd.train.run import RunSpec
    own = str(RunSpec.load(cfg, ["seed=1"]).resolved["data"]["view_id"])
    f = tmp_path / "camp" / "controls" / "mathlib" / where
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({"view_id": "e" * 64}), "utf-8")
    with pytest.raises(SystemExit, match=r"R11: .*" + where.split("/")[0] + r".*eeeeeeeeeeee"):
        _run(tmp_path, "--label", arm, config=cfg, run=run)
    f.write_text(json.dumps({"view_id": own}), "utf-8")
    _g, cpu, _ = _run(tmp_path, "--label", arm, config=cfg, run=run, out=tmp_path / "q2")
    prefix = {"a0": "ctl-", "a6": "dv-ctl-", "a4": "tree-ctl-"}[arm]
    kind = "gold" if "gold" in where else "corrupt"
    assert not any(j["id"] == f"{prefix}{kind}-mathlib" for j in cpu["job"])     # there already: skipped


def test_the_trunk_s_epoch_29_is_never_drawn_beside_the_1x_branch_s(tmp_path):
    """WP-P1 (2026-10-25): the scorer's per-target column is `<label>.seed<s>.e<epoch>`, and the trunk's
    own epoch-E1 checkpoint and the 1x branch's are both `e29` — a collision it refuses. A campaign that
    already holds (or a queue that already draws) arm a0's e29 from another run is refused."""
    camp = tmp_path / "camp"
    d = camp / "draws" / "a0" / "seed1" / f"epoch{S.e1}" / "mathlib"
    d.mkdir(parents=True)
    (d / "manifest.json").write_text(json.dumps(
        {"draw_identity": "node1|cuda|NVIDIA GeForce RTX 4090",
         "checkpoint": {"run": "v6-a0-s1", "step": S.e1 * S.spe, "epochs_completed": S.e1}}), "utf-8")
    with pytest.raises(SystemExit, match=f"a0.seed1.e{S.e1}"):
        _run(tmp_path, endpoint="1x")                       # reads v6-a0-s1-cd1x at e29
    # another arm's e29 in the same group is the group, not a collision
    other = tmp_path / "b"
    d2 = other / "camp" / "draws" / "a1" / "seed1" / f"epoch{S.e1}" / "mathlib"
    d2.mkdir(parents=True)
    (d2 / "manifest.json").write_text(json.dumps(
        {"draw_identity": "node1|cuda|NVIDIA GeForce RTX 4090", "checkpoint": {"run": "v6-a1-s1-cd1x"}}), "utf-8")
    _run(other, endpoint="1x")
    # the queued form: a hand-edited queue drawing the trunk into a0's e29 directory
    q = tmp_path / "q2"
    _g, _c, out = _run(tmp_path / "c", endpoint="1x", out=q)
    for f in out.glob("*-draws.toml"):
        f.write_text(f.read_text("utf-8").replace('"--run", "v6-a0-s1-cd1x"', '"--run", "v6-a0-s1"'), "utf-8")
    cfg = _cfg(tmp_path / "c", "a0b", "pilot40m-v6-none.toml")
    with pytest.raises(SystemExit, match="never drawn beside the 1x branch"):
        _run(tmp_path / "c", "--date", "2026-10-26", config=cfg, endpoint="1x", out=out)


def test_the_default_stages_are_the_draft_s_s50_and_s50b(tmp_path):
    """R19 / WP-P1: [S50] is the 1x read (epochs E1) and [S50b] the 3x read (epochs E3); with no
    `--stage` each endpoint is scored against its own."""
    th1, th3 = (thresholds(load_gates(DRAFT), st) for st in ("S50", "S50b"))
    assert (th1["epochs"], th3["epochs"]) == (S.e1, S.e3)
    for ep, stage in (("1x", "S50"), ("3x", "S50b")):
        argv = ["--config", str(_cfg(tmp_path / ep, "a0", "pilot40m-v6-none.toml")), "--run", "v6-a0-s1",
                "--endpoint", ep, "--host", "node1", "--release", "/r", "--scmd-bench", "/b",
                "--spec", "/b/s.toml", "--gates", str(DRAFT), "--draw-stage", "S43f", "--cwd", str(REPO),
                "--out-dir", str(tmp_path / ep / "q"), "--campaign", str(tmp_path / ep / "camp"),
                "--no-bridge", "--created-at", "2026-10-25T12:00:00.000Z"]
        cpu = tomllib.loads(DQ.main(argv)[1].read_text("utf-8"))
        sc = next(j for j in cpu["job"] if j["id"] == f"score-{stage}-mathlib")["argv"]
        assert _flag(sc, "--stage") == stage


def test_the_committed_v6_configs_are_accepted_as_they_ship(tmp_path):
    """After WP-P1 the arm configs carry R19's schedule themselves: the launcher takes them unmodified,
    and every arm the stanza labels is drawn under its own label."""
    th = thresholds(load_gates(DRAFT), "S50")
    for cfg, label in (("pilot40m-v6-none.toml", "a0"), ("pilot40m-v6-a1.toml", "a1"),
                       ("pilot40m-v6-a1b.toml", "a1b"), ("pilot40m-v6-curriculum.toml", "a8"),
                       ("ar40m-v6.toml", "a5")):
        tier = tomllib.loads((REPO / "configs" / cfg).read_text("utf-8"))["run"]["tier"]
        assert th["arms_by_tier"][tier] == label
        gpu, _cpu, _ = _run(tmp_path / label, config=REPO / "configs" / cfg, run=f"v6-{label}-s1")
        assert any(j["id"] == f"draw-{label}-s1-3x-mathlib" for j in gpu["job"])


# ══ WP-S1: the measurement contract is turned on ═════════════════════════════════════════════════
def _view_root() -> Path:
    from scmd.common.paths import load_host_config
    return Path(load_host_config("node1").shard_root)


def test_the_contract_is_on_record_ids_strata_refreshed_floors_and_the_c1_companion(tmp_path):
    """WP-S1: every model draw records its ids (M4); one v5e-strata job for the arm's view writes every
    slice's strata; one refreshed floor per drawn slice (M6) beside the default floor; M2's companion
    is C1 (eligible, steps 32) into aux/c1/ by default; every score waits on all of them."""
    gpu, cpu, out = _run(tmp_path)
    for j in gpu["job"]:
        if "v5e-draw" in j["argv"]:
            assert "--record-ids" in j["argv"], j["id"]
    st = [j for j in cpu["job"] if "v5e-strata" in j["argv"]]
    assert len(st) == 1 and st[0]["id"] == "strata-text_view"
    a = st[0]["argv"]
    assert _flag(a, "--view") == str(_view_root() / "corpus_v6b_ml_view") and "--prefix" not in a
    assert _flag(a, "--campaign") == str(tmp_path / "camp") and _flag(a, "--population")
    for s in SLICES:
        f = next(j for j in cpu["job"] if j["id"] == f"floor-refresh-{s}")["argv"]
        assert _flag(f, "--battery") == "refresh" and _flag(f, "--out").endswith(f"/floor/{s}/refresh")
        sc = next(j for j in cpu["job"] if j["id"] == f"score-S50-{s}")
        assert {"strata-text_view", f"floor-refresh-{s}", f"floor-{s}"} <= set(sc["after"]), sc["after"]
    c1 = next(j for j in gpu["job"] if j["id"] == "draw-a0-s1-3x-mathlib-c1")["argv"]
    assert _flag(c1, "--sampler") == "confidence" and int(_flag(c1, "--steps")) == 32
    assert _flag(c1, "--schedule-domain") == "eligible" and "--syntax" not in c1 and "--record-ids" in c1
    assert "/aux/c1/draws/a0/seed1/" in _flag(c1, "--out")
    v = next(j for j in cpu["job"] if j["id"] == "verify-a0-s1-3x-mathlib-c1")
    assert "/aux/c1/verdicts/" in _flag(v["argv"], "--out")
    assert "verify-a0-s1-3x-mathlib-c1" in next(j for j in cpu["job"] if j["id"] == "score-S50-mathlib")["after"]
    assert not any(j["id"].endswith("-parallel") for j in gpu["job"])
    assert "MEASUREMENT CONTRACT (WP-S1)" in gpu["note"]
    # a second arm on the same view: its strata and refreshed floors are already queued
    _g2, cpu2, _ = _run(tmp_path, config=_cfg(tmp_path, "a1", "pilot40m-v6-a1.toml"), run="v6-a1-s1", out=out)
    assert not [j for j in cpu2["job"] if "v5e-strata" in j["argv"] or j["id"].startswith("floor-refresh-")]


@pytest.mark.parametrize("m2,want", [("both", {"-c1", "-parallel"}), ("parallel", {"-parallel"}),
                                     ("c1", {"-c1"})])
def test_the_m2_companion_choice(tmp_path, m2, want):
    gpu, _cpu, _ = _run(tmp_path, "--m2-companion", m2)
    got = {suf for suf in ("-c1", "-parallel") if any(j["id"].endswith(suf) for j in gpu["job"])}
    assert got == want


def test_the_tree_and_dv_views_get_their_own_strata_and_a_tree_draw_records_no_ids(tmp_path):
    cfg = _cfg(tmp_path, "a4", "pilot40m-v6.toml", TREE)
    gpu, cpu, out = _run(tmp_path, "--label", "a4", config=cfg)
    d = next(j for j in gpu["job"] if j["id"] == "draw-a4-s1-3x-mathlib")["argv"]
    assert "--record-ids" not in d                       # a tree draw records its tree
    assert not any(j["id"].endswith("-c1") for j in gpu["job"])    # no ConfidenceSampler companion
    st = [j for j in cpu["job"] if "v5e-strata" in j["argv"]]
    assert len(st) == 1 and "--prefix" not in st[0]["argv"]          # the tree arm reads A0's view
    dv = _cfg(tmp_path, "a6", "pilot40m-v6-dv.toml", '[data]\nview_id = "' + "d" * 64 + '"\n')
    g6, c6, _ = _run(tmp_path, "--label", "a6", config=dv, run="v6-a6-s1", out=out)
    assert "--record-ids" in next(j for j in g6["job"] if j["id"] == "draw-a6-s1-3x-mathlib")["argv"]
    s6 = [j for j in c6["job"] if "v5e-strata" in j["argv"]]
    assert len(s6) == 1 and s6[0]["id"] == "strata-dv_view" and _flag(s6[0]["argv"], "--prefix") == "dv_"
    assert _flag(s6[0]["argv"], "--view") == str(_view_root() / "corpus_v6_ml_view_dv")


def test_every_contract_command_parses_and_record_ids_is_admitted_where_it_is_drawn(tmp_path):
    from scmd.eval import v5e_cli as V
    from scmd.eval.cli import build_parser
    gpu, cpu, _ = _run(tmp_path, "--m2-companion", "both")
    ap = build_parser()
    for j in gpu["job"] + cpu["job"]:
        a = j["argv"]
        if "scmd.eval.cli" not in a:
            continue
        args = ap.parse_args(a[a.index("scmd.eval.cli") + 1:])
        if a[a.index("scmd.eval.cli") + 1] == "v5e-draw":
            V.check_stageb_args(args)
    assert any("v5e-strata" in j["argv"] for j in cpu["job"])


# ══ WP-S3: the verify jobs' packing ══════════════════════════════════════════════════════════════
def test_module_packing_carries_no_packing_flag(tmp_path):
    """`--verify-packing module` adds nothing: every job is what it was before WP-S3 (the header
    records the tool's own argv, so jobs are compared, not bytes)."""
    gpu, cpu, _out = _run(tmp_path, "--verify-packing", "module")
    assert not any("--packing" in j["argv"] for q in (gpu, cpu) for j in q["job"])


def test_the_default_is_heavy_packing_since_e2(tmp_path):
    """The default became `heavy` on 2026-10-27 under the integrator's rule: E1 (the whole [S43f] lean_core
    s1 e100 job) and E2 (ten modules of K7 tree/seed1, 5,150 distinct, bisects included) gave 0 verdict and
    0 reason mismatches against the campaigns' verifications in both modes, byte-identical files, and no
    rise in timeout / unverified / module_failed / bisect counts. A default queue's verify jobs carry
    `--packing heavy` and are otherwise the explicit-heavy queue's."""
    gpu, cpu, _out = _run(tmp_path)
    g2, c2, _out2 = _run(tmp_path, "--verify-packing", "heavy", out=tmp_path / "queues2")
    assert gpu["job"] == g2["job"] and cpu["job"] == c2["job"]
    assert all(_flag(j["argv"], "--packing") == "heavy" for j in cpu["job"] if "v5e-verify" in j["argv"])


def test_heavy_packing_reaches_every_verify_job_and_nothing_else(tmp_path):
    _gpu, cpu, _ = _run(tmp_path, "--verify-packing", "heavy")
    verifies = [j for j in cpu["job"] if "v5e-verify" in j["argv"]]
    assert verifies
    assert all(_flag(j["argv"], "--packing") == "heavy" for j in verifies)
    assert not any("--packing" in j["argv"] for j in cpu["job"] if "v5e-verify" not in j["argv"])


# ══ WP-S4: the verify jobs' bisect ═══════════════════════════════════════════════════════════════
def test_sequential_bisect_carries_no_bisect_flag(tmp_path):
    gpu, cpu, _ = _run(tmp_path, "--verify-bisect", "sequential", "--verify-bisect-arity", "2")
    assert not any(f in j["argv"] for f in ("--bisect", "--bisect-arity") for q in (gpu, cpu) for j in q["job"])


def test_the_default_is_shared_bisect_at_arity_16_since_e3(tmp_path):
    """The default became shared / arity 16 on 2026-10-27 under the integrator's rule: E3 (the three
    modules K7 had to narrow — a deterministic hang, a cumulative timeout, a signal-9 kill — 328 distinct,
    at K7's pins) gave 0 verdict and 0 reason mismatches against the campaign in every mode, byte-identical
    files and the campaign's unverified / timeout counts, at 1.83x for shared x16 (shared x2 was 0.93x,
    so arity 2 is never the shared default). A default queue's verify jobs are the explicit ones."""
    gpu, cpu, _ = _run(tmp_path)
    g2, c2, _ = _run(tmp_path, "--verify-bisect", "shared", "--verify-bisect-arity", "16",
                     out=tmp_path / "queues2")
    assert gpu["job"] == g2["job"] and cpu["job"] == c2["job"]
    verifies = [j for j in cpu["job"] if "v5e-verify" in j["argv"]]
    assert verifies and all(_flag(j["argv"], "--bisect") == "shared" and _flag(j["argv"], "--bisect-arity") == "16"
                            for j in verifies)


def test_shared_bisect_reaches_every_verify_job_and_nothing_else(tmp_path):
    _gpu, cpu, _ = _run(tmp_path, "--verify-bisect", "shared", "--verify-packing", "heavy",
                        "--verify-bisect-arity", "16")
    verifies = [j for j in cpu["job"] if "v5e-verify" in j["argv"]]
    assert verifies
    assert all(_flag(j["argv"], "--bisect") == "shared" and _flag(j["argv"], "--packing") == "heavy"
               and _flag(j["argv"], "--bisect-arity") == "16" for j in verifies)
    assert not any("--bisect" in j["argv"] for j in cpu["job"] if "v5e-verify" not in j["argv"])
