"""`tools/v6_arm_queue.py` — the v6 launch kit (WP-P2, 2026-10-25): one arm's schema-2 queue on one
host, every step number from `scmd.train.loop.epoch_schedule` (R19), and the pre-flight read-out.

The emitted file must load under `scmd.pm.queue` at schema 2 and pass `scmd.pm.supervisor check`;
its stems, `after` chain and step numbers must be `epoch_schedule`'s, re-derived here from the
config's resolved `data.n_examples` and `micro x accum` rather than restated as literals.

The configs are read from a throwaway FROZEN CHECKOUT (the kit resolves them from `--checkout`, the
tree the jobs run in). Its `pilot40m-v6.toml` is put on the R19 schedule by an include layer that
sets exactly the four keys WP-P1 re-pins (`run.epochs`, `optim.schedule_total_steps`,
`optim.decay_frac`, `ckpt.every_steps`) to `epoch_schedule`'s values — a no-op once WP-P1's configs
carry them, and the reason this test does not depend on which lands first.
"""
from __future__ import annotations

import dataclasses
import importlib.util
import json
import shutil
import tomllib
from pathlib import Path

import pytest

from scmd.pm import queue as Q
from scmd.train.loop import epoch_schedule
from scmd.train.run import RunSpec

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / "tools" / "v6_arm_queue.py"
PY = "/home/maxbrain/miniconda3/envs/scmd-t211/bin/python"
V6_TIERS = ["pilot40m-v6-none", "pilot40m-v6-a1", "pilot40m-v6-a1b", "pilot40m-v6-curriculum", "ar40m-v6"]


def _kit():
    spec = importlib.util.spec_from_file_location("_v6_arm_queue", TOOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sched(name: str = "pilot40m-v6-none"):
    s = RunSpec.load(REPO / "configs" / f"{name}.toml", ())
    return epoch_schedule(s.n_examples, s.micro_batch * s.accum_steps)


def _pin_r19(configs: Path, s, *, ckpt_every: int | None = None) -> None:
    """Put the checkout's `pilot40m-v6.toml` on R19's schedule by an include layer (and A8's
    `[curriculum].total_steps` with it, which `check_curriculum` holds to the schedule)."""
    (configs / "pilot40m-v6.toml").rename(configs / "pilot40m-v6-orig.toml")
    (configs / "pilot40m-v6.toml").write_text(
        'include = "pilot40m-v6-orig.toml"\n'
        f"[run]\nepochs = {s.e3}\n"
        f"[optim]\nschedule_total_steps = {s.read_3x}\ndecay_frac = {s.decay_frac!r}\n"
        f"[ckpt]\nevery_steps = {ckpt_every or s.spe}\n", encoding="utf-8")
    (configs / "pilot40m-v6-curriculum.toml").rename(configs / "pilot40m-v6-curriculum-orig.toml")
    (configs / "pilot40m-v6-curriculum.toml").write_text(
        'include = "pilot40m-v6-curriculum-orig.toml"\n'
        f"[curriculum]\ntotal_steps = {s.read_3x}\n", encoding="utf-8")


@pytest.fixture()
def checkout(tmp_path):
    """A frozen checkout's shape: every config (R19-pinned) and a host file admitting the v6 tiers,
    its data_root under tmp."""
    root = tmp_path / "LeanDLLM-frozen"
    (root / "configs").mkdir(parents=True)
    for p in (REPO / "configs").glob("*.toml"):
        shutil.copy(p, root / "configs" / p.name)
    _pin_r19(root / "configs", _sched())
    (root / "config" / "hosts").mkdir(parents=True)
    (root / "config" / "hosts" / "testhost.toml").write_text(
        '[host]\nname = "testhost"\n[paths]\ndata_root = "%s"\n[gpu]\nindex = 0\n'
        "tiers_allowed = %s\n" % (tmp_path / "data", json.dumps(V6_TIERS)), encoding="utf-8")
    return root


def _emit(checkout: Path, *extra: str, configs=("pilot40m-v6-none",), out: Path | None = None) -> Path:
    out = out or checkout.parent / "q.toml"
    argv = ["emit", "--host", "testhost", "--checkout", str(checkout), "--python", PY,
            "--until", "2026-12-01T00:00:00.000Z", "--name", "test-v6", "--seed", "1",
            "--created-at", "2026-10-25T00:00:00.000Z", "--out", str(out)]
    for c in configs:
        argv += ["--config", f"configs/{c}.toml"]
    assert _kit().main([*argv, *extra]) == 0
    return out


def _argv_value(argv, flag):
    return argv[argv.index(flag) + 1]


def _sets(argv):
    return [argv[i + 1] for i, a in enumerate(argv) if a == "--set"]


TRAIN = ("--jobs", "preflight,trunk,branch,trunk-rest", "--ms-per-step", "1500",
         "--ms-per-step-source", "test-preflight median steps 201-400 (testhost, ada-24g)",
         "--eval-s-per-read", "90")


@pytest.mark.parametrize("arm", ["pilot40m-v6-none", "pilot40m-v6-curriculum"])
def test_the_emitted_queue_is_schema_2_passes_check_and_carries_epoch_schedules_numbers(checkout, arm):
    """A0 and A8: preflight -> trunk (to the 1x branch source) -> the 1x branch (`--branch-from`
    the source stem through `ckpt.stem_for`, `branch_overrides()`, to the 1x read) -> the trunk's
    rest (to the 3x read). Every number re-derived from `epoch_schedule` here."""
    from scmd.pm import supervisor
    from scmd.train import ckpt as C

    q_path = _emit(checkout, *TRAIN, configs=(arm,))
    q = Q.load_queue(q_path)
    assert q.schema == 2 and q.host_id == "testhost" and q.cuda_visible_devices == "0" and not q.warnings
    assert supervisor.main(["check", "--queue", str(q_path)]) == 0
    spec = RunSpec.load(checkout / "configs" / f"{arm}.toml", ())
    s = epoch_schedule(spec.n_examples, spec.micro_batch * spec.accum_steps)
    rid = f"{spec.tier}-s1"
    pre, trunk, branch, rest = q.jobs
    assert [j.id for j in q.jobs] == [f"{rid}-preflight", f"{rid}-trunk", f"{rid}-cd1x", f"{rid}-trunk-rest"]
    assert (pre.after, trunk.after, branch.after, rest.after) == ((), (pre.id,), (trunk.id,), (branch.id,))
    for j in q.jobs:
        assert j.cwd == str(checkout) and not j.needs_gpu
        assert j.argv[0] == PY and j.argv[1] == "tools/run_until.py"
        inner = list(j.argv[j.argv.index("--") + 1:])
        assert inner[:3] == [PY, "-m", "scmd.train.run"] and _argv_value(inner, "--config") == f"configs/{arm}.toml"
        assert "seed=1" in _sets(inner)
        assert j.timeout_s >= Q.TIMEOUT_FACTOR * j.expected_minutes * 60
    inner = {j.id: list(j.argv[j.argv.index("--") + 1:]) for j in q.jobs}
    t, b, r = inner[trunk.id], inner[branch.id], inner[rest.id]
    assert _argv_value(t, "--run-id") == rid and "--resume" in t
    assert int(_argv_value(t, "--stop-at-step")) == s.branch_source == (s.e1 - s.c1) * s.spe
    data_root = checkout.parent / "data"
    assert _argv_value(b, "--branch-from") == str(C.stem_for(data_root / "runs" / rid / "ckpt", s.branch_source))
    assert _argv_value(b, "--branch-from") == str(s.branch_source_stem(data_root / "runs" / rid / "ckpt"))
    assert _argv_value(b, "--run-id") == f"{rid}-cd1x" and "--resume" not in b
    assert _sets(b) == ["seed=1", *s.branch_overrides()]
    assert int(_argv_value(b, "--stop-at-step")) == s.read_1x == s.e1 * s.spe
    assert _argv_value(r, "--run-id") == rid and "--resume" in r
    assert int(_argv_value(r, "--stop-at-step")) == s.read_3x == s.e3 * s.spe
    # the branch config the queue launches resolves, and its last checkpoint is a whole epoch at E1
    bspec = RunSpec.load(checkout / "configs" / f"{arm}.toml", _sets(b))
    assert (bspec.epochs, bspec.schedule_steps) == (s.e1, s.read_1x)
    assert s.read_1x % bspec.steps_per_epoch == 0 and s.read_1x // bspec.steps_per_epoch == s.e1


def test_the_preflight_makes_the_trunks_launch_reads_step_0_and_one_post_step(checkout):
    """The pre-flight measures the launch the trunk makes. V09-04: one post-step held-out read inside
    400 steps, early enough that later step rows carry the run's high-water mark after it, and the
    window the read-out medians (201-400) untouched by it (`step_ms` is timed inside `run_step`).
    AND (2026-10-28) the step-0 read every fresh trunk makes: the pre-flights used to switch it off,
    so none could see that it drives a fresh run off the compiled cross-attention (the V6b
    specialist's FINDING) — they read `ok` while both trunks ran 21-38% slower."""
    q = Q.load_queue(_emit(checkout, configs=V6_TIERS))
    assert len(q.jobs) == len(V6_TIERS) and all(j.id.endswith("-preflight") for j in q.jobs)
    kit = _kit()
    for j in q.jobs:
        inner = list(j.argv[j.argv.index("--") + 1:])
        assert int(_argv_value(inner, "--stop-at-step")) == kit.PREFLIGHT_STEPS == 400
        assert "--resume" not in inner and _argv_value(inner, "--run-id").endswith("-preflight")
        spec = RunSpec.load(checkout / _argv_value(inner, "--config"), _sets(inner))
        reads = [s for s in range(0, kit.PREFLIGHT_STEPS + 1) if spec.eval_spec.due(s)]
        assert reads == [0, kit.PREFLIGHT_EVAL_AT] and kit.PREFLIGHT_EVAL_AT < kit.PREFLIGHT_STEPS
        assert "eval.at_step_zero=false" not in _sets(inner)
        assert j.expected_minutes and "DESIGN CEILING" in j.expected_minutes_source
    # the note says what a cut pre-flight needs: it is not resumable, unlike a training job
    assert "a pre-flight has no --resume" in q.note and "rollback_run.py" in q.note


def test_training_jobs_are_refused_without_a_stated_rate(checkout, capsys):
    """`timeout_s` / `expected_minutes` come from a `--ms-per-step` the caller states with its
    source (a pre-flight figure). A pre-flight-only queue needs none."""
    kit = _kit()
    base = ["emit", "--host", "testhost", "--checkout", str(checkout), "--python", PY,
            "--until", "2026-12-01T00:00:00.000Z", "--seed", "1", "--config", "configs/pilot40m-v6-none.toml"]
    with pytest.raises(SystemExit, match="--ms-per-step"):
        kit.main([*base, "--jobs", "trunk"])
    with pytest.raises(SystemExit, match="--ms-per-step-source"):
        kit.main([*base, "--jobs", "trunk", "--ms-per-step", "900"])
    with pytest.raises(SystemExit, match="--eval-s-per-read"):
        kit.main([*base, "--jobs", "trunk", "--ms-per-step", "900", "--ms-per-step-source", "x"])
    with pytest.raises(SystemExit, match="ONE arm"):
        kit.main([*base, "--config", "configs/pilot40m-v6-a1.toml", *TRAIN])


def test_a_config_off_r19s_schedule_is_refused_for_training_jobs(checkout):
    """The trunk's stop, the branch's source stem and the reads are checkpoint steps only on R19's
    schedule (one checkpoint per epoch, the trunk ending at E3 x spe). A config that is not on it is
    refused by name rather than queued to branch from a stem that does not exist — here the r4
    cadence (a checkpoint every 8,410 steps), on which no R19 read is a checkpoint step."""
    s = _sched()
    cfgs = checkout / "configs"
    (cfgs / "pilot40m-v6.toml").unlink()
    (cfgs / "pilot40m-v6-curriculum.toml").unlink()
    (cfgs / "pilot40m-v6-orig.toml").rename(cfgs / "pilot40m-v6.toml")
    (cfgs / "pilot40m-v6-curriculum-orig.toml").rename(cfgs / "pilot40m-v6-curriculum.toml")
    _pin_r19(cfgs, s, ckpt_every=8410)
    with pytest.raises(SystemExit, match=rf"R19.*ckpt.every_steps = 8410, R19 gives {s.spe}"):
        _emit(checkout, *TRAIN)


def test_an_unadmitted_tier_and_a_missing_checkout_are_refused(checkout, tmp_path):
    host = checkout / "config" / "hosts" / "testhost.toml"
    host.write_text(host.read_text(encoding="utf-8").replace('"pilot40m-v6-a1", ', ""), encoding="utf-8")
    with pytest.raises(SystemExit, match="tiers_allowed"):
        _emit(checkout, configs=("pilot40m-v6-a1",))
    kit = _kit()
    with pytest.raises(SystemExit, match="does not exist"):
        kit.main(["emit", "--host", "node1", "--checkout", str(tmp_path / "nowhere"), "--python", PY,
                  "--until", "2026-12-01T00:00:00.000Z", "--seed", "1",
                  "--config", "configs/pilot40m-v6-none.toml", *TRAIN])


# ── the read-out ─────────────────────────────────────────────────────────────────────────────────
def _fake_preflight(root: Path, run_id: str, *, steps: int = 400, eval_at: int | None = 300,
                    failed: bool = False, start_eval: bool | None = None) -> Path:
    """A run dir in the shape `MetricStore` writes (`runs/<id>/metrics.jsonl`) and run_until's
    `pm/<job>.rss.json`: step rows carry the run's high-water mark, which rises at the eval."""
    run_dir = root / "runs" / run_id
    run_dir.mkdir(parents=True)
    recs = [{"kind": "header", "run_id": run_id},
            {"kind": "run", "run_id": run_id, "host": "testhost", "gpu_name": "NVIDIA GeForce RTX 4090",
             "tier": "pilot40m-v6-none", "config_hash": "c" * 16}]
    if start_eval is not None:      # the trainer's start event records the run's [eval] block
        recs.append({"kind": "event", "run_id": run_id, "seq": 0, "event": "start",
                     "payload": {"eval": {"enabled": start_eval}}})
    for i in range(1, steps + 1):
        recs.append({"kind": "step", "run_id": run_id, "step": i, "step_ms": 1000.0 + (i % 7),
                     "vram_peak_gb": 14.0 if (eval_at is None or i <= eval_at) else 19.5})
        if eval_at is not None and i == eval_at:
            ev = ("eval_failed", {"step": i, "error": "OutOfMemoryError: CUDA", "stops_run": False}) if failed \
                else ("heldout_eval", {"step": i, "wall_s": 88.5, "design_sha": "d" * 16})
            recs.append({"kind": "event", "run_id": run_id, "seq": i, "event": ev[0], "payload": ev[1]})
    (run_dir / "metrics.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs), encoding="utf-8")
    (root / "pm").mkdir(exist_ok=True)
    (root / "pm" / f"{run_id}.rss.json").write_text(json.dumps({"peak_pss_gb": 11.25, "peak_rss_gb": 30.1}),
                                                    encoding="utf-8")
    return run_dir


def test_read_preflight_reports_the_three_numbers_and_the_flags_for_the_training_queue(tmp_path, capsys):
    from scmd.train.metrics import StepRow
    assert {"step", "step_ms", "vram_peak_gb"} <= {f.name for f in dataclasses.fields(StepRow)}
    run_dir = _fake_preflight(tmp_path, "pilot40m-v6-none-s1-preflight")
    kit = _kit()
    out = kit.read_preflight(run_dir)
    assert out["verdict"] == "ok", out
    assert out["vram_peak_gb"] == 19.5 and out["vram_peak_gb_before_eval"] == 14.0
    assert out["eval_reads"] == [{"step": 300, "wall_s": 88.5}]
    assert out["median_ms_per_step"] == 1003.0 and out["window"] == [201, 400]
    assert out["peak_pss_gb"] == 11.25 and out["host"] == "testhost"
    assert "--ms-per-step 1003.0" in out["emit_flags"] and "--eval-s-per-read 88.5" in out["emit_flags"]
    assert kit.main(["read-preflight", str(run_dir)]) == 0
    assert json.loads(capsys.readouterr().out)["verdict"] == "ok"


@pytest.mark.parametrize("kw, why", [({"failed": True}, "eval_failed"), ({"eval_at": None}, "no in-loop"),
                                     ({"steps": 250}, "400")])
def test_read_preflight_fails_a_preflight_that_did_not_measure_what_it_is_for(tmp_path, kw, why):
    """A0's eval failure does NOT stop its run (R22 stops only a heldout curriculum), so an OOM in
    the read is a pre-flight that EXITED 0: the read-out is what fails it."""
    run_dir = _fake_preflight(tmp_path, "x-preflight", **kw)
    out = _kit().read_preflight(run_dir)
    assert out["verdict"] == "fail" and any(why in r for r in out["reasons"]), out
    assert _kit().main(["read-preflight", str(run_dir)]) == 1


def test_read_preflight_of_an_arm_whose_eval_is_off_needs_no_read_and_emits_no_read_flag(tmp_path):
    """A4 (pilot40m-v6-tree) runs with `[eval] enabled = false` — a tree arm's in-loop eval is refused
    — so its pre-flight makes no read by design: the read-out takes `eval.enabled` from the run's
    start event, does not fail it for the missing read, and emits the training queue's flags without
    `--eval-s-per-read` (which `emit` requires only of an arm whose eval is on). A run whose start
    event says nothing keeps the old rule (the "no in-loop" case above)."""
    run_dir = _fake_preflight(tmp_path, "pilot40m-v6-tree-s1-preflight", eval_at=None, start_eval=False)
    out = _kit().read_preflight(run_dir)
    assert out["verdict"] == "ok", out
    assert out["eval_enabled"] is False and out["eval_reads"] == []
    assert "--ms-per-step 1003.0" in out["emit_flags"] and "--eval-s-per-read" not in out["emit_flags"]
    on = _fake_preflight(tmp_path / "on", "x-preflight", eval_at=None, start_eval=True)
    assert _kit().read_preflight(on)["verdict"] == "fail"


@pytest.mark.parametrize("kind", ["dynamo_recompile_limit", "flex_unfused"])
def test_read_preflight_fails_a_run_that_fell_off_the_compiled_path(tmp_path, kind):
    """2026-10-28: dynamo's two silent fallbacks are run events now (`scmd.train.compile_watch`), and a
    pre-flight that recorded either is a failed pre-flight whatever its exit code — the trunks the
    FINDING describes would have been refused here, had their pre-flights made the step-0 read."""
    run_dir = _fake_preflight(tmp_path, "x-preflight")
    with (run_dir / "metrics.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"kind": "event", "run_id": "x-preflight", "seq": 999, "event": kind,
                             "payload": {"kind": kind, "step": 1, "function": "f"}}) + "\n")
    out = _kit().read_preflight(run_dir)
    assert out["verdict"] == "fail" and any(kind in r for r in out["reasons"]), out


def test_read_preflight_reports_the_allocators_reserved_peak_and_its_share_of_the_card(tmp_path):
    """The reserve is what a 16 GB card runs out of; the read-out reports its maximum over the run's `vram`
    events and its share of the card (report-only: no threshold is pre-registered for it)."""
    run_dir = _fake_preflight(tmp_path, "x-preflight")
    with (run_dir / "metrics.jsonl").open("a", encoding="utf-8") as fh:
        for st, res in ((0, 12.1), (300, 15.2)):
            fh.write(json.dumps({"kind": "event", "run_id": "x-preflight", "seq": 900 + st, "event": "vram",
                                 "payload": {"allocated_peak_gb": 9.8, "reserved_peak_gb": res,
                                             "card_total_gb": 16.3, "step": st, "at": "heldout_eval"}}) + "\n")
    out = _kit().read_preflight(run_dir)
    assert out["vram_reserved_peak_gb"] == 15.2 and out["card_total_gb"] == 16.3
    assert out["vram_reserved_frac"] == round(15.2 / 16.3, 4) and out["verdict"] == "ok"
    bare = _kit().read_preflight(_fake_preflight(tmp_path / "b", "y-preflight"))
    assert bare["vram_reserved_peak_gb"] is None and bare["vram_reserved_frac"] is None
