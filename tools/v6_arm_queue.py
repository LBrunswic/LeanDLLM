"""The v6 launch kit: one arm's schema-2 queue on one host, and the pre-flight read-out (WP-P2).

    python tools/v6_arm_queue.py emit --host node1 --checkout /home/maxbrain/LeanDLLM-v6-<sha> \\
        --python /home/maxbrain/miniconda3/envs/scmd-t211/bin/python --until 2026-11-20T00:00:00.000Z \\
        --config configs/pilot40m-v6-none.toml --seed 1 [--run-id x081-a0-s1] \\
        --jobs preflight                                   # pre-flight only: needs no rate
    python tools/v6_arm_queue.py read-preflight /data/scmd/runs/<id>-preflight
    python tools/v6_arm_queue.py emit ... --jobs trunk,branch,trunk-rest \\
        --ms-per-step 1234.5 --ms-per-step-source "<id>-preflight median steps 201-400 [m] node1 (ada-24g)" \\
        --eval-s-per-read 88.5                             # the three flags read-preflight prints

WHY A KIT. R19 (the maintainer, 2026-10-25) moved every v6 read to a WHOLE EPOCH, and the numbers a
launch needs — the trunk's stop at the 1x branch source, the branch's source stem, the 1x and 3x
reads — are `scmd.train.loop.epoch_schedule(n_examples, micro x accum)`'s, which change whenever the
view's row count does (the v6b re-pin moves `data.n_examples`). A hand-written queue restating them
is the [S43f] failure shape: literals that were right for the view they were typed against. Here
every number is derived from the config's RESOLVED `data.n_examples` and `optim.micro_batch x
accum_steps`, in the frozen checkout the jobs run in, at emit time.

THE JOBS, for one arm (`--config`, one) on one host:
  * `preflight` — 400 steps of the arm's own config under `tools/run_until.py`, run id
    `<id>-preflight`, `--set seed=<s>`, plus `eval.every_steps = 300`: the step-0 held-out read the
    trunk makes (kept since 2026-10-28 — the FINDING that it drove both first v6 trunks off the
    compiled cross-attention could not be seen by a pre-flight that switched it off; the read-out now
    fails a run that recorded `dynamo_recompile_limit` or `flex_unfused`), and one post-step
    held-out read inside the 400 steps (V09-04, ruled option A under R22: the
    eval chunk at `[eval].micro_batch = 32` is 4x a training micro-batch and its VRAM is measured
    on the card, here). At step 300 rather than 400 so that later step rows carry the run's
    high-water mark AFTER the read (`Runner._vram_peak_gb` is never reset), and outside nothing the
    read-out medians: `step_ms` is timed inside `run_step`, so the read does not enter it. No
    `--resume`: a relaunched pre-flight refuses its stale index loudly instead of resuming into a
    second process whose VRAM high-water mark starts again from zero. Several `--config` may be
    given for a pre-flight-only queue (the placement queue holds one per admitted tier).
  * `trunk` — `--resume --stop-at-step branch_source`: a fresh launch on the first start (a
    `--resume` with no checkpoint trains from step 0 and rolls the index to 0,
    `Runner.resume_latest`), and the same argv continues a cut trunk bitwise.
  * `branch` — the 1x read: the arm's OWN config `--branch-from <data_root>/runs/<id>/ckpt/
    step_%08d` (`ckpt.stem_for`, never hand-formatted) `--set` `branch_overrides()` (`run.epochs = E1`,
    `optim.schedule_total_steps = E1 spe`) `--stop-at-step read_1x --run-id <id>-cd1x`, after the
    trunk. Same-argv relaunch resumes the branch's own checkpoint (`Runner.branch_from`).
  * `trunk-rest` — the trunk resumed to its end, `--resume --stop-at-step read_3x`, after the
    branch (the 1x read is the primary read, r4). `--stop-at-step` is explicit although V07-02
    makes an uncapped run stop at `schedule_total_steps`: the kit refuses a config whose schedule is
    not R19's, so the two agree by construction and the argv says the step.
`needs_gpu = false` on every job: the trainer takes its own `GpuLease` (`SELF_LEASING_ARGV`).

DURATIONS (X-043, schema 2). A training job's `expected_minutes` is `--ms-per-step` x its steps +
its in-loop reads x `--eval-s-per-read` + a start-up allowance, and the caller must say where the
rate came from (`--ms-per-step-source`: the pre-flight's run id and card); emitting a training job
without them is refused. `timeout_s = --timeout-factor (2.5) x expected`, above X-043's floor of 2
with room for the one-checkpoint-per-epoch saves the per-step rate does not price. A pre-flight's
duration is a DECLARED CEILING, not a measured rate — no v6 step had been timed on a card when this
was written, and the pre-flight is that measurement; its source string says so.

REFUSALS, all before anything is written: a training job without a stated rate; more than one
config with a training job; a checkout that does not exist for a training job (a pre-flight-only
queue may name a placeholder checkout — its configs are then resolved from this tree and the note
says so); a tier the host's `config/hosts/<host>.toml` (in the checkout) does not admit; a config
off R19's schedule for a training job (`run.epochs != E3`, `optim.schedule_total_steps != E3 spe`,
`decay_frac != c1/E1`, `ckpt.every_steps != spe`, not WSD); a branch config `RunSpec` refuses. The
emitted text is parsed by `scmd.pm.queue.parse_queue` before it is written.
"""
from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
import tomllib
from pathlib import Path
from typing import Any, NamedTuple, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

REPO = Path(__file__).resolve().parents[1]

#: The pre-flight: X-074's 400 steps, one in-loop read at step 300, the read-out's window.
PREFLIGHT_STEPS = 400
PREFLIGHT_EVAL_AT = 300
PREFLIGHT_WINDOW = (201, 400)
#: The pre-flight's overrides: one post-step held-out read at 300 (V09-04). The step-0 read every fresh
#: trunk makes is NOT switched off any more (2026-10-28): it was, so no pre-flight could see that the
#: step-0 eval drove both first v6 trunks off the compiled cross-attention (the V6b specialist's
#: FINDING); the pre-flight measures the launch the trunk makes.
PREFLIGHT_SETS = (f"eval.every_steps={PREFLIGHT_EVAL_AT}",)
#: The pre-flight's declared duration. A CEILING, not a rate (see the module docstring).
PREFLIGHT_MINUTES = 60.0
PREFLIGHT_SOURCE = (
    "DESIGN CEILING, not a measured v6 rate: no v6 step has been timed on a card (this job is that "
    "measurement). 400 steps at <= 6 s/step (8x the v5e pilot's 721 ms/step p50, s43f-top100-s2, "
    "node1 ada-24g; 807 on a 5080, s43f-none-s1 ws-rtx5080-top) = 40 min + process start (the "
    "K-bucket pass over the encode view, minutes per WP-L) "
    "+ compile + one in-loop held-out read; a pre-flight that needs longer is itself the finding")
#: Minutes a training process spends before its first step (the K-bucket pass over the view, the
#: in-loop eval's CPU build, compile), added to each training job's declared duration.
STARTUP_MINUTES = 20.0
DEFAULT_TIMEOUT_FACTOR = 2.5
JOB_KINDS = ("preflight", "trunk", "branch", "trunk-rest")
TRAINING = frozenset({"trunk", "branch", "trunk-rest"})


class Arm(NamedTuple):
    config: str            # relative to the checkout, e.g. "configs/pilot40m-v6-none.toml"
    spec: Any              # the resolved RunSpec
    run_id: str
    seed: int


def _refuse(msg: str) -> None:
    raise SystemExit(msg)


def _host(root: Path, host: str) -> dict[str, Any]:
    """The host file the CHECKOUT carries (the trainer the jobs launch reads that one)."""
    p = root / "config" / "hosts" / f"{host}.toml"
    if not p.is_file():
        _refuse(f"no host file {p}: the queue's host_id must be a host the checkout knows")
    raw = tomllib.loads(p.read_text(encoding="utf-8"))
    try:
        return {"name": host, "data_root": Path(str(raw["paths"]["data_root"])).expanduser(),
                "gpu_index": raw.get("gpu", {}).get("index"),
                "tiers_allowed": tuple(raw.get("gpu", {}).get("tiers_allowed", ())), "file": p}
    except KeyError as exc:
        _refuse(f"{p}: no {exc} — the kit needs paths.data_root")
        raise                                   # unreachable; for the type checker


def _schedule(spec: Any) -> Any:
    from scmd.train.loop import epoch_schedule
    return epoch_schedule(spec.n_examples, spec.micro_batch * spec.accum_steps)


def check_r19(spec: Any, s: Any, *, config: str) -> None:
    """A training job's numbers are checkpoint steps only on R19's schedule: refuse any other."""
    have = {"run.epochs": spec.epochs, "optim.schedule_total_steps": spec.schedule_steps,
            "optim.decay_frac": spec.decay_frac, "ckpt.every_steps": spec.ckpt_every_steps,
            "optim.schedule_shape": spec.schedule_shape}
    want = {"run.epochs": s.e3, "optim.schedule_total_steps": s.read_3x,
            "optim.decay_frac": s.decay_frac, "ckpt.every_steps": s.spe, "optim.schedule_shape": "wsd"}
    bad = {k: (have[k], want[k]) for k in want if have[k] != want[k]}
    if bad:
        _refuse(f"{config} is not on R19's schedule (epoch_schedule({s.n_examples}, {s.batch})): "
                + "; ".join(f"{k} = {a!r}, R19 gives {b!r}" for k, (a, b) in sorted(bad.items()))
                + ". The trunk's stop, the branch's source stem and both reads are checkpoint "
                "steps only on that schedule; re-pin the config (WP-P1) before queueing its training")


def _reads(spec: Any, start: int, end: int) -> int:
    """In-loop reads a process running steps (start, end] makes (+ the step-0 read on a fresh run)."""
    ev = spec.eval_spec
    if not ev.enabled:
        return 0
    n = sum(1 for k in range(start + 1, end + 1) if ev.due(k))
    return n + (1 if start == 0 and ev.due(0) else 0)


def _toml_str(s: str) -> str:
    return json.dumps(s, ensure_ascii=False)


def _toml_list(xs: Sequence[str]) -> str:
    return "[" + ", ".join(_toml_str(x) for x in xs) + "]"


def _render(*, name: str, created_at: str, until: str, host: dict[str, Any], note: str,
            jobs: Sequence[dict[str, Any]], cuda: str) -> str:
    if '"""' in note or "\\" in note:
        _refuse("the note may not carry a backslash or a triple quote (it is a TOML multi-line string)")
    out = [f"schema = 2", f"name = {_toml_str(name)}", f"created_at = {_toml_str(created_at)}",
           f"until = {_toml_str(until)}", f"host_id = {_toml_str(host['name'])}"]
    if cuda:
        out.append(f"cuda_visible_devices = {_toml_str(cuda)}")
    out += ["", f'note = """\n{note.strip()}\n"""', ""]
    for j in jobs:
        out += ["[[job]]", f"id = {_toml_str(j['id'])}", f"title = {_toml_str(j['title'])}"]
        if j.get("after"):
            out.append(f"after = {_toml_list(j['after'])}")
        out += ["needs_gpu = false", f"timeout_s = {int(j['timeout_s'])}",
                f"expected_minutes = {j['expected_minutes']!r}",
                f"expected_minutes_source = {_toml_str(j['expected_minutes_source'])}",
                f"on_fail = {_toml_str(j['on_fail'])}", f"cwd = {_toml_str(j['cwd'])}",
                f"argv = {_toml_list(j['argv'])}", ""]
    return "\n".join(out)


def emit(args: argparse.Namespace) -> str:
    from scmd.pm.queue import TIMEOUT_FACTOR, parse_queue
    from scmd.train.metrics import utc_stamp
    from scmd.train.run import RunError, RunSpec

    kinds = [k.strip() for k in args.jobs.split(",") if k.strip()]
    if not kinds or any(k not in JOB_KINDS for k in kinds) or len(set(kinds)) != len(kinds):
        _refuse(f"--jobs {args.jobs!r}: a comma list of distinct {list(JOB_KINDS)}")
    training = [k for k in kinds if k in TRAINING]
    if training and len(args.config) != 1:
        _refuse(f"--jobs {args.jobs}: training jobs are emitted for ONE arm per queue, and "
                f"{len(args.config)} --config were given (a pre-flight-only queue may hold several)")
    if not args.config:
        _refuse("give at least one --config")
    if args.run_id and len(args.config) != 1:
        _refuse("--run-id names ONE arm; with several --config each id is <tier>-s<seed>")
    if training:
        if not args.ms_per_step or args.ms_per_step <= 0:
            _refuse(f"--jobs {args.jobs}: training jobs need --ms-per-step (the pre-flight's median "
                    "ms/step, `read-preflight`), or their timeout_s would be a design estimate (X-043)")
        if not args.ms_per_step_source.strip():
            _refuse("--ms-per-step needs --ms-per-step-source: the run id it was measured on and the "
                    "card class, e.g. '<id>-preflight median steps 201-400 [m] node1 (ada-24g)'")
    if args.timeout_factor < TIMEOUT_FACTOR:
        _refuse(f"--timeout-factor {args.timeout_factor} is below X-043's floor {TIMEOUT_FACTOR}")

    checkout = Path(args.checkout)
    if not checkout.is_absolute():
        _refuse(f"--checkout {checkout}: an absolute path (it is every job's cwd)")
    if checkout.is_dir():
        root, resolved_from = checkout, f"the checkout {checkout}"
    elif training:
        _refuse(f"--checkout {checkout} does not exist: a training queue's numbers must be resolved "
                "from the frozen tree its jobs run in")
        raise AssertionError
    else:
        from scmd.common.ids import git_sha
        root, resolved_from = REPO, f"{REPO} at {git_sha(REPO, short=True)} (the checkout is a PLACEHOLDER)"
    host = _host(root, args.host)
    cuda = args.cuda_visible_devices if args.cuda_visible_devices is not None else (
        "" if host["gpu_index"] is None else str(host["gpu_index"]))

    arms: list[Arm] = []
    for c in args.config:
        rel = Path(c)
        if rel.is_absolute() or rel.parts[:1] != ("configs",):
            _refuse(f"--config {c}: a path relative to the checkout, under configs/")
        spec = RunSpec.load(root / rel, (f"seed={args.seed}",))
        if spec.tier not in host["tiers_allowed"]:
            _refuse(f"{c}: run tier {spec.tier!r} is not in {host['file']} gpu.tiers_allowed — "
                    "`check_host_allows` would refuse the run at launch. Admit it in the placement "
                    "commit first")
        arms.append(Arm(config=str(rel), spec=spec, run_id=args.run_id or f"{spec.tier}-s{args.seed}",
                        seed=args.seed))

    data_root = host["data_root"]
    deadline = args.deadline or args.until
    stop_file = args.stop_file or str(data_root / "pm" / "v6-train.STOP")
    env = [f"{e}" for e in args.env]

    def wrap(job_id: str, inner: list[str]) -> list[str]:
        pre = (["/usr/bin/env", *env] if env else [])
        return [*pre, args.python, "tools/run_until.py", "--deadline", deadline, "--stop-file",
                stop_file, "--rss-log", str(data_root / "pm" / f"{job_id}.rss.json"), "--",
                args.python, "-m", "scmd.train.run", "--config", inner[0], *inner[1:]]

    jobs: list[dict[str, Any]] = []
    lines: list[str] = []
    for arm in arms:
        spec, rid = arm.spec, arm.run_id
        seed_set = ["--set", f"seed={arm.seed}"]
        prev: str | None = None
        if "preflight" in kinds:
            jid = f"{rid}-preflight"
            pre_sets = [x for s_ in PREFLIGHT_SETS for x in ("--set", s_)]
            try:
                RunSpec.load(root / arm.config, (f"seed={arm.seed}", *PREFLIGHT_SETS))
            except RunError as exc:
                _refuse(f"{arm.config}: the pre-flight's overrides are refused: {exc}")
            jobs.append({"id": jid, "title": f"v6 pre-flight: {spec.tier} seed {arm.seed}, "
                                             f"{PREFLIGHT_STEPS} steps + one in-loop read at {PREFLIGHT_EVAL_AT}",
                         "after": [], "timeout_s": math.ceil(args.timeout_factor * PREFLIGHT_MINUTES * 60),
                         "expected_minutes": PREFLIGHT_MINUTES, "expected_minutes_source": PREFLIGHT_SOURCE,
                         "on_fail": "continue", "cwd": str(checkout),
                         "argv": wrap(jid, [arm.config, "--run-id", jid, *seed_set, *pre_sets,
                                            "--stop-at-step", str(PREFLIGHT_STEPS)])})
            prev = jid
            lines.append(f"{jid}: tier {spec.tier}, {PREFLIGHT_STEPS} steps, read-out "
                         f"`python tools/v6_arm_queue.py read-preflight {data_root / 'runs' / jid}`")
        if not training:
            continue
        s = _schedule(spec)
        check_r19(spec, s, config=arm.config)
        try:
            RunSpec.load(root / arm.config, (f"seed={arm.seed}", *s.branch_overrides()))
        except RunError as exc:
            _refuse(f"{arm.config}: its 1x branch ({s.branch_overrides()}) is refused: {exc}")
        if spec.eval_spec.enabled and not args.eval_s_per_read:
            _refuse(f"{arm.config} runs the in-loop eval ({spec.eval_spec.every_steps}-step cadence): "
                    "give --eval-s-per-read (the pre-flight's read wall time, `read-preflight`), or "
                    "the declared duration leaves the reads out")
        ckpt_dir = data_root / "runs" / rid / "ckpt"
        span = {"trunk": (0, s.branch_source), "branch": (s.branch_source, s.read_1x),
                "trunk-rest": (s.branch_source, s.read_3x)}
        branch_spec = RunSpec.load(root / arm.config, (f"seed={arm.seed}", *s.branch_overrides()))
        for kind in ("trunk", "branch", "trunk-rest"):
            if kind not in kinds:
                continue
            a, b = span[kind]
            reads = _reads(branch_spec if kind == "branch" else spec, a, b)
            minutes = round((b - a) * args.ms_per_step / 60_000 + reads * args.eval_s_per_read / 60
                            + STARTUP_MINUTES, 1)
            src = (f"{args.ms_per_step:g} ms/step [{args.ms_per_step_source}] x {b - a:,} steps "
                   f"({a:,} -> {b:,}) + {reads} in-loop reads x {args.eval_s_per_read:g} s + "
                   f"{STARTUP_MINUTES:g} min start-up")
            if kind == "trunk":
                jid, inner = f"{rid}-trunk", [arm.config, "--run-id", rid, *seed_set, "--resume",
                                              "--stop-at-step", str(s.branch_source)]
                title = (f"v6 {spec.tier} seed {arm.seed}: trunk to the 1x branch source, step "
                         f"{s.branch_source:,} (epoch {s.e1 - s.c1} of {s.e3}; resumable)")
            elif kind == "branch":
                stem = s.branch_source_stem(ckpt_dir)
                sets = [x for o in s.branch_overrides() for x in ("--set", o)]
                jid, inner = f"{rid}-cd1x", [arm.config, "--run-id", f"{rid}-cd1x", *seed_set, *sets,
                                             "--branch-from", str(stem), "--stop-at-step", str(s.read_1x)]
                title = (f"v6 {spec.tier} seed {arm.seed}: the 1x read — cooldown branch "
                         f"{s.branch_source:,} -> {s.read_1x:,} (epoch {s.e1}; resumable, same argv)")
            else:
                jid, inner = f"{rid}-trunk-rest", [arm.config, "--run-id", rid, *seed_set, "--resume",
                                                   "--stop-at-step", str(s.read_3x)]
                title = (f"v6 {spec.tier} seed {arm.seed}: the trunk resumed to the 3x read, step "
                         f"{s.read_3x:,} (epoch {s.e3}; resumable)")
            jobs.append({"id": jid, "title": title, "after": [prev] if prev else [],
                         "timeout_s": math.ceil(args.timeout_factor * minutes * 60),
                         "expected_minutes": minutes, "expected_minutes_source": src,
                         "on_fail": "continue", "cwd": str(checkout), "argv": wrap(jid, inner)})
            prev = jid
        lines.append(f"{rid}: epoch_schedule({s.n_examples}, {s.batch}) = spe {s.spe:,}, E1 {s.e1}, "
                     f"E3 {s.e3}, c1 {s.c1}; branch source {s.branch_source:,}, 1x {s.read_1x:,}, "
                     f"3x {s.read_3x:,}, epoch 16 = {s.stop16:,}")

    note = "\n".join([
        args.note.strip() or "v6 generation 1 (S50), emitted by tools/v6_arm_queue.py.",
        "",
        f"Emitted by `tools/v6_arm_queue.py emit` (configs resolved from {resolved_from}); every step "
        "number is scmd.train.loop.epoch_schedule's over the resolved data.n_examples and "
        "micro_batch x accum_steps (R19). Do not hand-edit a number: re-emit.",
        f"cwd = {checkout} for every job" + ("" if checkout.is_dir() else
                                                " — a PLACEHOLDER: before launch, re-emit with "
                                                "--checkout <the frozen detached checkout of the "
                                                "integrated sha> (same command), or replace the path"),
        f"STOP: touch {stop_file}. run_until stops a running job at {deadline} (exit 75): a training "
        "job's same argv continues it (--resume / --branch-from resume their own checkpoint); a "
        "pre-flight has no --resume, so a cut one is re-run only after `tools/rollback_run.py --run "
        "<id> --to-step 0` (its VRAM high-water mark is per process).",
        "needs_gpu = false on every job: the trainer takes its own GpuLease.",
        *lines])
    text = _render(name=args.name, created_at=args.created_at or utc_stamp(), until=args.until,
                   host=host, note=note, jobs=jobs, cuda=cuda)
    parse_queue(text, source=args.out or "<emitted>")
    return text


# ══ the read-out ═════════════════════════════════════════════════════════════════════════════════
def read_preflight(run_dir: str | Path, *, rss_log: str | Path | None = None,
                   window: tuple[int, int] = PREFLIGHT_WINDOW) -> dict[str, Any]:
    """What the orchestrator needs from a pre-flight, in one record: `vram_peak_gb` (the run's
    high-water mark, read after the in-loop read), the median ms/step over `window`, `peak_pss_gb`
    (run_until's log), the in-loop reads, and a verdict.

    THE VERDICT IS NOT THE EXIT CODE. An A0 pre-flight whose eval OOMs exits 0 — R22 stops only a
    heldout-curriculum run on an eval failure, every other arm records `eval_failed` and trains on —
    so the read-out fails a pre-flight that did not reach its last step, made no in-loop read, or
    recorded `eval_failed` / a non-finite step / an exception."""
    from scmd.train.metrics import scan_jsonl

    run_dir = Path(run_dir)
    rec_path = run_dir / "metrics.jsonl"
    if not rec_path.is_file():
        _refuse(f"{rec_path} does not exist: not a run directory (<data_root>/runs/<run_id>)")
    steps: dict[int, dict[str, Any]] = {}
    events: list[tuple[str, dict[str, Any]]] = []
    run: dict[str, Any] = {}

    def on(rec: dict[str, Any]) -> None:
        kind = rec["kind"]
        if kind == "run":
            run.update(rec)
        elif kind == "step":
            steps[int(rec["step"])] = rec
        elif kind == "resume":
            for k in [k for k in steps if k > int(rec["at_step"])]:
                del steps[k]
        elif kind == "event":
            events.append((str(rec.get("event")), dict(rec.get("payload") or {})))

    scan_jsonl(rec_path, on)
    run_id = run_dir.name
    # The run's own [eval] block, from its start event: an arm whose eval is off (A4, the tree arm,
    # whose in-loop eval is refused) makes no read by design and is not failed for it. A run whose
    # start event says nothing is held to the read, as before.
    start = next((p for k, p in events if k == "start"), {})
    eval_on = bool((start.get("eval") or {}).get("enabled", True))
    reads = [{"step": int(p.get("step", -1)), "wall_s": p.get("wall_s")} for k, p in events
             if k == "heldout_eval" and int(p.get("step", 0)) > 0]
    failed = [p for k, p in events if k == "eval_failed"]
    # 2026-10-28: dynamo's silent fallbacks (`scmd.train.compile_watch.EVENTS`) fail a pre-flight too
    bad_events = sorted({k for k, _ in events if k in ("exception", "nonfinite_step", "ptr_guard_refused",
                                                        "dynamo_recompile_limit", "flex_unfused")})
    last = max(steps) if steps else 0
    lo, hi = window
    ms = [float(r["step_ms"]) for k, r in sorted(steps.items()) if lo <= k <= hi and r.get("step_ms") is not None]
    vram = [float(r["vram_peak_gb"]) for r in steps.values() if r.get("vram_peak_gb") is not None]
    first_read = min((r["step"] for r in reads), default=None)
    before = steps.get(first_read, {}).get("vram_peak_gb") if first_read is not None else None
    rss = Path(rss_log) if rss_log else run_dir.parent.parent / "pm" / f"{run_id}.rss.json"
    pss = json.loads(rss.read_text(encoding="utf-8")).get("peak_pss_gb") if rss.is_file() else None
    reasons = []
    if last < hi:
        reasons.append(f"reached step {last}, not {hi} (the pre-flight runs {PREFLIGHT_STEPS})")
    if eval_on and not reads:
        reasons.append("no in-loop held-out read after step 0 (V09-04: the read's VRAM is what the "
                       "pre-flight measures)")
    if failed:
        reasons.append(f"eval_failed at step(s) {[p.get('step') for p in failed]}: "
                       f"{failed[0].get('error', '')[:200]}")
    if bad_events:
        reasons.append(f"run events {bad_events}")
    # 2026-10-28: the CUDA caching allocator's RESERVE (`vram` events, `scmd.train.run.cuda_memory_peaks`) —
    # what a 16 GB card runs out of, above the allocated peak the step rows carry. Report-only.
    vev = [p for k, p in events if k == "vram" and p.get("reserved_peak_gb") is not None]
    reserved = max((float(p["reserved_peak_gb"]) for p in vev), default=None)
    card = max((float(p["card_total_gb"]) for p in vev if p.get("card_total_gb")), default=None)
    med = round(statistics.median(ms), 1) if ms else None
    wall = reads[0]["wall_s"] if reads else None
    out = {
        "run_id": run_id, "host": run.get("host"), "gpu_name": run.get("gpu_name"),
        "tier": run.get("tier"), "config_hash": run.get("config_hash"), "last_step": last,
        "window": [lo, hi], "n_window_steps": len(ms), "median_ms_per_step": med,
        "vram_peak_gb": max(vram) if vram else None, "vram_peak_gb_before_eval": before,
        "vram_reserved_peak_gb": reserved, "card_total_gb": card,
        "vram_reserved_frac": round(reserved / card, 4) if reserved is not None and card else None,
        "eval_enabled": eval_on, "eval_reads": reads, "eval_failed": failed, "peak_pss_gb": pss,
        "rss_log": str(rss),
        "verdict": "fail" if reasons else "ok", "reasons": reasons,
        "emit_flags": (f"--ms-per-step {med} "
                       + (f"--eval-s-per-read {wall} " if eval_on else "")
                       + f"--ms-per-step-source \"{run_id} median steps {lo}-{hi} [m] "
                         f"{run.get('host')} ({run.get('gpu_name')})\"")
        if med is not None and (wall is not None or not eval_on) else None,
    }
    return out


# ══ CLI ══════════════════════════════════════════════════════════════════════════════════════════
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="tools/v6_arm_queue.py", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    em = sub.add_parser("emit", help="write one arm's schema-2 queue (TOML)")
    em.add_argument("--host", required=True, help="the queue's host_id; its config/hosts file in the checkout")
    em.add_argument("--checkout", required=True, help="absolute path of the frozen checkout: every job's cwd")
    em.add_argument("--python", required=True, help="the interpreter, named (no bare `python`)")
    em.add_argument("--config", action="append", default=[], help="configs/<arm>.toml, relative to the checkout")
    em.add_argument("--seed", type=int, required=True)
    em.add_argument("--run-id", default="", help="the arm's run id (default <tier>-s<seed>)")
    em.add_argument("--jobs", default="preflight", help=f"comma list of {list(JOB_KINDS)}")
    em.add_argument("--ms-per-step", type=float, default=0.0)
    em.add_argument("--ms-per-step-source", default="")
    em.add_argument("--eval-s-per-read", type=float, default=0.0)
    em.add_argument("--timeout-factor", type=float, default=DEFAULT_TIMEOUT_FACTOR)
    em.add_argument("--until", required=True, help="the queue horizon (UTC stamp)")
    em.add_argument("--deadline", default="", help="run_until's deadline (default: --until)")
    em.add_argument("--stop-file", default="", help="default <data_root>/pm/v6-train.STOP")
    em.add_argument("--env", action="append", default=[], metavar="KEY=VAL",
                    help="prefix every job with /usr/bin/env KEY=VAL (e.g. PYTORCH_CUDA_ALLOC_CONF)")
    em.add_argument("--cuda-visible-devices", default=None, help="default: the host file's gpu.index")
    em.add_argument("--name", default="", help="queue name (default: the --out file's stem)")
    em.add_argument("--note", default="")
    em.add_argument("--created-at", default="")
    em.add_argument("--out", default="", help="write here (default: stdout)")
    rp = sub.add_parser("read-preflight", help="the pre-flight's numbers, one JSON record")
    rp.add_argument("run_dir")
    rp.add_argument("--rss-log", default="")
    return ap


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    if args.cmd == "read-preflight":
        out = read_preflight(args.run_dir, rss_log=args.rss_log or None)
        print(json.dumps(out, indent=1))
        return 0 if out["verdict"] == "ok" else 1
    if not args.name:
        args.name = Path(args.out).stem if args.out else "v6-arm-queue"
    text = emit(args)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"-> {args.out}", file=sys.stderr)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
