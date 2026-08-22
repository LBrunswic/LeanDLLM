"""M5's measurement command: the three figures `[S11]` declares, re-run rather than transcribed.

WHY THIS FILE EXISTS AT ALL
───────────────────────────
`tools/scoreboard.py` refuses `green` when a stage's `required_measurements` are absent from the
JSON handed to `make report`, and the `Makefile`'s own comment says where those come from: "produced
by a MEASUREMENT command, not by the test suite: they take minutes to hours and write outside the
repo". `scmd.lean.cli`, `scmd.tok.cli`, `scmd.data.cli` and `scmd.model.cli` each carry one; M5 had
none, so S11 could be suite-green and still not emittable as a stage. That was GAP-M5-003.

RE-RUN, NOT TRANSCRIBED, AND THE DIFFERENCE IS THE POINT
────────────────────────────────────────────────────────
The three figures already exist in `tests/unit/test_train_loop.py` and `test_train_ema.py`, and the
gap that asked for this file called the work "transcription". Copying the numbers across would have
made the report a record of what a test once printed. Every function below computes its figure from
`scmd.train.{loop,ema,ckpt}` at call time, so a regression in the shipped code moves the report even
when nobody re-runs pytest — which is the only arrangement under which the committed number is
evidence about the code rather than about a past run.

The one thing that is duplicated deliberately is the resume script. `resume_bitwise` is only
meaningful across a process boundary — half the state that breaks a resume lives in interpreter
-global RNG, and an object re-instantiated in the same process inherits it — so the measurement has
to spawn interpreters, and the thing they run has to be a file. It is generated here rather than
imported from the test module: `scmd/` importing `tests/` would invert the dependency, and a
measurement command that only works when the test suite is installed is not a measurement command.

Usage:
    python -m scmd.train.cli s11-gate                 # all three, writes measurements.json
    python -m scmd.train.cli s11-gate --skip-resume   # the two cheap ones, for a smoke run
    python -m scmd.train.cli data-path --file measurements.json
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Final

from scmd.common.paths import load_host_config, repo_root

#: Under `$data_root/data/`. One definition, resolved through `data-path` — the WR-21 lesson.
S11_DIR = "s11_v1"
#: S12's three rows write here — its own directory, so a report merging the two M5 passes cannot
#: depend on which ran last.
S12_DIR = "s12_v1"

#: The unequal split `[S11]`'s `do_not_proceed_if` names by number. Equal counts hide the defect
#: entirely: `loss / accum_steps` is a mean of means, exact when the denominators match and off by
#: O(1) when they do not, so a 50/50 fixture certifies a broken implementation.
ACCUM_SPLIT = (10, 90)

#: EMA update counts. The small one is where an fp32 shadow still looks fine; the large one is where
#: it does not — its rounding decays only by `d` and plateaus near `eps/(1-d)`, so the error GROWS
#: with n. Reporting one figure would have hidden which of the two regimes was measured.
EMA_STEPS = (50, 2000)


def _rel_l2(got: Any, want: Any) -> float:
    import torch

    return float(torch.linalg.vector_norm(got - want) / torch.linalg.vector_norm(want))


# ══ train.accum_rel_l2 ═══════════════════════════════════════════════════════════════════════════
def accum_rel_l2(split: tuple[int, int] = ACCUM_SPLIT, *, seed: int = 0) -> dict[str, Any]:
    """Accumulated gradient against the same batch taken whole, at UNEQUAL masked counts.

    A linear model and a sum-of-squares loss, because the gradient is then hand-checkable and the
    figure isolates the accumulator's arithmetic from anything the architecture does. The real-model
    version lives in the `cpu_int` tier; this is the one the gate reads, and the two agree to within
    a factor of ~2 (1.05e-07 against 2.23e-07).
    """
    import torch
    from torch import nn

    from scmd.train.loop import Accumulator, MicroLoss

    torch.manual_seed(seed)
    model = nn.Linear(6, 5, bias=False)
    rows = torch.randn(sum(split), 6, generator=torch.Generator().manual_seed(seed))

    def flat_grad() -> Any:
        return torch.cat([p.grad.reshape(-1) for p in model.parameters() if p.grad is not None])

    def loss_for(x: Any, n_masked: int) -> MicroLoss:
        return MicroLoss.from_positions(model(x).pow(2).sum(-1)[:n_masked])

    # accumulated: two micro-batches, each contributing its own masked-token count to one denominator
    model.zero_grad(set_to_none=True)
    acc = Accumulator()
    lo = 0
    for n_masked in split:
        ml = loss_for(rows[lo:lo + n_masked], n_masked)
        ml.loss_sum.backward()
        acc.add(ml, n_examples=n_masked)
        lo += n_masked
    accumulated = flat_grad() / acc.denom

    model.zero_grad(set_to_none=True)
    whole = loss_for(rows, sum(split))
    whole.loss_sum.backward()
    one_batch = flat_grad() / whole.denom

    return {"rel_l2": _rel_l2(accumulated, one_batch), "split": list(split), "seed": seed,
            "n_params": int(sum(p.numel() for p in model.parameters()))}


# ══ train.ema_rel_err ════════════════════════════════════════════════════════════════════════════
def ema_rel_err(steps: tuple[int, ...] = EMA_STEPS, *, decay: float = 0.9999,
                seed: int = 0) -> dict[str, Any]:
    """The shadow against `d^n · t0 + (1 - d^n) · t`, computed in float64.

    A constant target, so the closed form is exact and any deviation is the recursion's own
    accumulated rounding rather than a modelling choice. `[S11]`'s 1e-6 is unreachable in fp32 —
    the error plateaus near `eps/(1-d)` and grows with `n` — which is why `ema.SHADOW_DTYPE` is
    float64 and why both `n` are reported.
    """
    import torch
    from torch import nn

    from scmd.train.ema import Ema

    out: dict[str, float] = {}
    for n in steps:
        torch.manual_seed(seed)
        model = nn.Linear(8, 8, bias=False)
        t0 = model.weight.detach().clone().to(torch.float64)
        ema = Ema(model, decay=decay)
        with torch.no_grad():
            model.weight.fill_(1.0)
        target = model.weight.detach().clone().to(torch.float64)
        for _ in range(n):
            ema.update(model)
        want = decay ** n * t0 + (1.0 - decay ** n) * target
        got = ema.shadow["weight"].to(torch.float64)
        out[str(n)] = _rel_l2(got, want)
    return {"by_n": out, "worst": max(out.values()), "decay": decay, "seed": seed}


# ══ train.resume_bitwise ═════════════════════════════════════════════════════════════════════════
#: One run of the loop, as a standalone script. Generated rather than imported: `scmd/` must not
#: import `tests/`, and a measurement command that needs the test suite installed is not one.
_LOOP_SCRIPT = '''
"""One run of `scmd.train.loop`, so that `resume` can be tested across a process boundary."""
import argparse
import random

import numpy as np
import torch
import torch.nn.functional as F

from scmd.common.schemas import MASK_ID, N_SPECIAL
from scmd.model.scmd import build, compile_model
from scmd.train.loop import MicroLoss, TrainConfig, Trainer

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--steps", type=int, required=True)
ap.add_argument("--device", default="cpu")
ap.add_argument("--tier", default="perm")
ap.add_argument("--resume", default="")
ap.add_argument("--compile-model", action="store_true")
ap.add_argument("--flex-cross-attention", action="store_true")
args = ap.parse_args()

# One thread, so a CPU reduction order cannot differ between the two runs; and every global stream
# seeded explicitly, because numpy's legacy RandomState seeds itself from OS entropy on first use
# and would otherwise differ between processes for reasons that have nothing to do with resume.
torch.set_num_threads(1)
random.seed(0)
np.random.seed(0)
torch.manual_seed(0)
if args.device == "cuda":
    torch.cuda.manual_seed_all(0)
    torch.use_deterministic_algorithms(True)

model = build(args.tier).to(args.device)
# `[S9.thresholds].impl_must_pass_s11_resume`: "fusion changes reduction order, so bitwise resume is
# not implied by equivalence and must be re-demonstrated". Until 2026-08-04 this script had no way
# to build the adopted path, so the condition could not be satisfied by any invocation while both
# switches were ON in `configs/{pilot40m,main150m}.toml` — the runs the guarantee exists for.
# WORK_REVIEW WR-65. Off by default, so an invocation that passes nothing reproduces the committed
# `train.resume_bitwise` row exactly.
if args.flex_cross_attention:
    if not args.compile_model:
        raise SystemExit("--flex-cross-attention requires --compile-model")
    model = model.use_flex_cross_attention(True)
if args.compile_model:
    model = compile_model(model, mode="default")
cfg = TrainConfig(n_examples=64, micro_batch=2, accum_steps=2, epochs=4, seed=7, warmup_steps=5,
                  peak_lr=1e-3, floor_lr=1e-4, ema_decay=0.9, tier=args.tier)


def make_batch(indices):
    """Pure function of the indices: a wrong dataloader cursor is then a wrong loss, not a shrug."""
    g = torch.Generator().manual_seed(1000 + sum(i * i for i in indices))
    b, c = len(indices), model.cfg
    lens = torch.randint(max(1, c.lp // 2), c.lp + 1, (b, c.k_max), generator=g)
    ids = lambda *s: torch.randint(N_SPECIAL, c.vocab_size, s, generator=g)
    out = {"target": ids(b, c.lt), "target_mask": torch.ones(b, c.lt, dtype=torch.bool),
           "premise": ids(b, c.k_max, c.lp), "premise_len": lens,
           "premise_mask": torch.ones(b, c.k_max, dtype=torch.bool), "proof": ids(b, c.ly)}
    return {k: v.to(args.device) for k, v in out.items()}


def loss_fn(model, batch):
    """§6's masked cross-entropy with `1/t` weighting. The mask is drawn from the GLOBAL torch RNG
    on purpose: that is the stream a resume has to restore, and the one an in-process test keeps by
    accident."""
    c = model.cfg
    y = batch["proof"]
    b = y.shape[0]
    t = torch.rand(b, 1, device=y.device) * 0.998 + 0.001
    masked = torch.rand(b, c.ly, device=y.device) < t
    masked[:, 0] = True                                    # every example contributes at least one
    y_noisy = torch.where(masked, torch.full_like(y, MASK_ID), y)
    logits = model(batch["target"], batch["premise"], y_noisy, target_mask=batch["target_mask"],
                   premise_len=batch["premise_len"], premise_mask=batch["premise_mask"])
    flat = masked.reshape(-1)
    ce = F.cross_entropy(logits.reshape(-1, c.out_dim)[flat].float(), y.reshape(-1)[flat],
                         reduction="none")
    tt = t.expand(b, c.ly).reshape(-1)[flat]
    return MicroLoss.from_positions(ce, weights=1.0 / tt, t=tt)


trainer = Trainer(model=model, cfg=cfg, loss_fn=loss_fn, make_batch=make_batch,
                  device=args.device)
if args.resume:
    trainer.resume(args.resume)
trainer.fit(args.steps)
trainer.save(args.out, run_id="s11-resume-probe", host="test")
print(trainer.state_summary())
'''


def resume_bitwise(*, total: int = 40, device: str = "cpu", tier: str = "perm",
                   compile_model: bool = False,
                   flex_cross_attention: bool = False) -> dict[str, Any]:
    """`total` steps straight, against `total/2` + checkpoint + A NEW INTERPRETER + `total/2`.

    Three subprocesses rather than three objects. `torch.equal`, never `allclose`: a resumed run
    that is merely CLOSE is a run that diverges over the remaining 300,000 steps, and the whole
    point of the criterion is that it cannot be satisfied approximately.

    The two `[perf]` switches reach the child processes as of 2026-08-04 (WR-65). They are what
    `configs/{pilot40m,main150m}.toml` run, and `[S9.thresholds].impl_must_pass_s11_resume`
    pre-registered this exact re-demonstration *because* fusion changes reduction order — a
    guarantee measured on a path the runs do not take is not the guarantee P5 committed to. Both
    default False, so the committed row is unaffected until something asks.
    """
    import torch

    from scmd.train import ckpt as C

    half = total // 2
    env = {**os.environ, "PYTHONPATH": str(repo_root()), "PYTHONHASHSEED": "0"}
    with tempfile.TemporaryDirectory(prefix="scmd-s11-") as td:
        tmp = Path(td)
        script = tmp / "run_loop.py"
        script.write_text(_LOOP_SCRIPT, encoding="utf-8")
        straight, split = tmp / "straight", tmp / "split"

        def run(out: Path, steps: int, resume: str = "") -> None:
            argv = [sys.executable, str(script), "--out", str(out), "--steps", str(steps),
                    "--device", device, "--tier", tier]
            if compile_model:
                argv.append("--compile-model")
            if flex_cross_attention:
                argv.append("--flex-cross-attention")
            if resume:
                argv += ["--resume", resume]
            proc = subprocess.run(argv, cwd=str(repo_root()), env=env, capture_output=True,
                                  text=True, timeout=1800)
            if proc.returncode != 0:
                raise RuntimeError(f"{argv}\n{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}")

        run(straight, total)
        run(split, half)
        run(split, half, resume=str(C.stem_for(split, half)))

        left = C.load(C.stem_for(straight, total))
        right = C.load(C.stem_for(split, total))
        keys = sorted(set(left.tensors) | set(right.tensors))
        differing = [k for k in keys
                     if k not in left.tensors or k not in right.tensors
                     or not torch.equal(left.tensors[k], right.tensors[k])]
        lm, rm = left.meta, right.meta
        fields = {
            "step": lm.step == rm.step,
            "lr": lm.lr == rm.lr,
            "ema_n_updates": lm.ema_n_updates == rm.ema_n_updates,
            "data_position": lm.data_position.as_dict() == rm.data_position.as_dict(),
            "rng_torch_cpu": lm.rng.torch_cpu == rm.rng.torch_cpu,
            "rng_python": lm.rng.python == rm.rng.python,
            "rng_torch_cuda": lm.rng.torch_cuda == rm.rng.torch_cuda,
            "opt_scalars": lm.opt_scalars == rm.opt_scalars,
        }
        return {"bitwise": not differing and all(fields.values()),
                "n_tensors": len(keys), "n_differing": len(differing),
                "first_differing": differing[:6], "fields": fields,
                "steps": total, "device": device,
                "compile_model": bool(compile_model),
                "flex_cross_attention": bool(flex_cross_attention)}


# ══ the rows ═════════════════════════════════════════════════════════════════════════════════════
def _resume_perf(r: dict[str, Any]) -> str:
    """Which `[perf]` switches the resumed run was built with — in the row (WORK_REVIEW WR-65).

    `train.resume_bitwise` is a guarantee about a specific program, and until 2026-08-04 the row
    could not say which one. A resume measured on the bare model reads identically to a resume
    measured under `torch.compile`, and only the second is the guarantee P5 committed to now that
    both switches are ON in the two run configs. Stated for both settings, so silence is never the
    ambiguous case.
    """
    c, f = bool(r.get("compile_model")), bool(r.get("flex_cross_attention"))
    if c and f:
        return ("under the ADOPTED STACK (`[perf].compile_model` + `[perf].flex_cross_attention`, "
                "the pair the run configs ship)")
    if c or f:
        return (f"under a PARTIAL perf configuration (compile_model={c}, "
                f"flex_cross_attention={f}) that no run config ships")
    return ("on the UNOPTIMISED path (both `[perf]` switches off), which is NOT what "
            "`configs/{pilot40m,main150m}.toml` run")


def s11_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    on = f" [{detail['host']}]" if detail.get("host") else ""

    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    rows: list[dict[str, Any]] = []

    a = detail.get("accum")
    if a is not None:
        want = float(gate["accum_rel_l2_max_fp32"])
        rows.append(row(
            "train.accum_rel_l2", a["rel_l2"], want, "<=",
            f"relative L2 between the accumulated gradient and the same batch taken whole, at "
            f"masked counts {a['split'][0]} against {a['split'][1]}{on}, fp32, over "
            f"{a['n_params']} parameters. UNEQUAL by design and named that way in `[S11]`'s "
            "`do_not_proceed_if`: `loss / accum_steps` is a mean of means, exact when the "
            "denominators match and off by O(1) when they do not, so an equal-count fixture is "
            "worse than no fixture — it is green. The broken implementation measures 2.59e-01 here "
            "and 1.13e-08 at 50/50",
            a["rel_l2"] <= want))

    e = detail.get("ema")
    if e is not None:
        want = float(gate["ema_rel_err_max"])
        rows.append(row(
            "train.ema_rel_err", e["worst"], want, "<=",
            f"worst relative error of the EMA shadow against `d^n·t0 + (1-d^n)·t` in float64, at "
            f"n in {sorted(int(k) for k in e['by_n'])} with decay {e['decay']}{on}: "
            f"{ {k: f'{v:.3e}' for k, v in e['by_n'].items()} }. Both n are reported because the "
            "regimes differ: an fp32 shadow's rounding decays only by `d` and plateaus near "
            "eps/(1-d), so its error GROWS with n — 3.1e-06 at 50 and 6.5e-05 at 20,000, crossing "
            "this bar around step 30 of a 284,800-step run. `ema.SHADOW_DTYPE` is float64 for that "
            "reason, at 16 -> 20 B/param on every checkpoint",
            e["worst"] <= want))

    r = detail.get("resume")
    if r is not None:
        want = bool(gate["resume_bitwise"])
        rows.append(row(
            "train.resume_bitwise", r["bitwise"], want, "==",
            f"{r['steps']} steps straight against {r['steps'] // 2} + checkpoint + A NEW "
            f"INTERPRETER + {r['steps'] // 2}, on {r['device']}{on}, "
            f"{_resume_perf(r)}: {r['n_differing']} of "
            f"{r['n_tensors']} tensors differ under `torch.equal`, and every meta field agrees "
            f"({', '.join(k for k, v in r['fields'].items() if v)}). Three subprocesses rather than "
            "three objects, because half the state that breaks a resume lives in interpreter-global "
            "RNG and an object re-instantiated in the same process inherits it. `torch.equal` and "
            "never `allclose`: a resume that is merely CLOSE diverges over the remaining 300,000 "
            f"steps. First differing, if any: {r['first_differing']}",
            bool(r["bitwise"]) == want))
    return rows


def _gate_thresholds(stage: str = "S11") -> dict[str, Any]:
    import tomllib

    with (repo_root() / "config" / "gates.toml").open("rb") as fh:
        return (tomllib.load(fh).get(stage) or {}).get("thresholds", {})


def cmd_s11_gate(args: argparse.Namespace) -> int:
    cfg = load_host_config(args.host or None)
    t0 = time.time()
    detail: dict[str, Any] = {"host": cfg.name}

    detail["accum"] = accum_rel_l2(seed=args.seed)
    detail["ema"] = ema_rel_err(seed=args.seed)
    if args.skip_resume:
        print("NOT measuring `train.resume_bitwise` (--skip-resume): the report will render "
              "INCOMPLETE, which is the designed behaviour rather than a stage that renders green "
              "while saying nothing about its own exit criterion.", file=sys.stderr)
    else:
        detail["resume"] = resume_bitwise(
            total=args.steps, device=args.device, tier=args.tier,
            compile_model=bool(getattr(args, "compile_model", False)),
            flex_cross_attention=bool(getattr(args, "flex_cross_attention", False)))

    detail["wall_s"] = round(time.time() - t0, 1)
    rows = s11_measurements(detail, _gate_thresholds("S11"))
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:26s} {shown[:28]:>28s} "
              f"{m['tol']} {m['target']}")

    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S11_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": detail}, indent=2, sort_keys=True, default=str)
        + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def measured_mfu(*, steps: int = 12, tier: str = "pilot40m",
                 n_examples: int = 1024) -> dict[str, Any]:
    """`train.mfu_reported` from a REAL optimizer step on the real card.

    §2.2 takes the definition from `chowdhery2022palm` and excludes rematerialisation, and the
    numerator is a HAND-WRITTEN FLOP count — six named terms in `run.flops_per_example`, checked
    against an independent recount in `test_train_run.py`. So a value above 1.0 means the count is
    wrong, not that the card beat its own peak, and `metrics.mfu` raises rather than returning it.

    The warmup is scaled to the probe. `pilot40m.toml` warms up over 2,000 steps against 301,400,
    and 1,024 synthetic examples at an effective batch of 64 is 16 steps/epoch — so the shipped
    warmup is longer than this run and `RunSpec` refuses it, correctly. Scaled rather than disabled:
    an MFU measured inside a zero-LR warmup is a real step doing no useful arithmetic.

    The first two rows are dropped. They carry CUDA context creation and the first allocator growth,
    which belong to starting a process rather than to a step, and including them understates the
    figure by more than the band is wide.
    """
    import tempfile as _tf

    from scmd.common.paths import load_host_config as _load
    from scmd.train import metrics as M
    from scmd.train import run as R

    cfg = _load(None)
    spec = R.RunSpec.load(repo_root() / "configs" / f"{tier}.toml")
    spec = R.RunSpec.from_resolved({
        **spec.resolved,
        "data": {**spec.resolved["data"], "source": "synthetic", "n_examples": n_examples},
        "optim": {**spec.resolved["optim"], "warmup_steps": max(2, steps // 3)},
    })
    with _tf.TemporaryDirectory(prefix="scmd-mfu-") as td:
        store = M.MetricStore(Path(td) / "m.sqlite3", runs_root=Path(td) / "runs")
        runner = R.build_runner(spec, cfg, store=store, take_lease=True, supervise=False)
        try:
            runner.fit(steps)
            rows = list(store.step_rows(runner.run_id))[2:]
        finally:
            runner.close()
    # `flops_per_example` takes a `ScmdConfig`, not the resolved dict: the six terms are properties
    # of the ARCHITECTURE, and reading them off the run config would let a mistyped tier name
    # silently produce a plausible denominator for a different model.
    from scmd.model.scmd import TIERS

    fl = R.flops_per_example(TIERS[spec.model_tier])
    return {"max": max(r.mfu for r in rows), "n_steps": len(rows),
            "flops": float(fl.total),
            "step_ms": float(sum(r.step_ms for r in rows) / len(rows)),
            "peak_tflops": float(spec.resolved["hardware"]["peak_tflops"]), "tier": tier}


def _latest_ms(store: Any, run_id: str) -> float:
    """One `latest()` call, in milliseconds. Best-of-5 is what the gate reads — the metric is a
    schema property, and a single sample measures whatever else the box was doing."""
    t = time.perf_counter()
    store.latest(run_id)
    return (time.perf_counter() - t) * 1000.0


def cmd_s12_gate(args: argparse.Namespace) -> int:
    """`[S12]`'s three rows. GAP-M5-008's wiring: the arithmetic lives in `run.s12_measurements`.

    `train.mfu_reported` needs a real optimizer step on a real card, so it is emitted only when one
    ran. On a host without CUDA the row is DROPPED rather than defaulted — `scoreboard.py` computes
    `green` from the declared measurements being present, so a default would turn a stage that
    measured nothing into a stage that passed.
    """
    from scmd.train import metrics as M
    from scmd.train.metrics import MetricStore
    from scmd.train.run import s12_measurements

    cfg = load_host_config(args.host or None)
    t0 = time.time()
    detail: dict[str, Any] = {"host": cfg.name}

    with tempfile.TemporaryDirectory(prefix="scmd-s12-") as td:
        tmp = Path(td)
        # WRITE OVERHEAD comes from a REAL run of the store — `synthetic_run` exercises the JSONL
        # append and the SQLite insert on the path the trainer uses. QUERY LATENCY comes from
        # `synthetic_index`, which writes the index only: the bound is a property of the SCHEMA
        # (`WITHOUT ROWID`, clustered on `(run_id, step)`), so what it needs is rows, not history.
        writes = MetricStore(tmp / "w.sqlite3", runs_root=tmp / "runs-w")
        M.synthetic_run(writes, run_id="s12-write", n_steps=args.write_steps, seed=0)
        st = writes.write_stats()

        reads = MetricStore(tmp / "r.sqlite3", runs_root=tmp / "runs-r")
        M.synthetic_index(reads, run_id="bench", n_steps=args.rows)
        best_ms = min(_latest_ms(reads, "bench") for _ in range(5))

        detail["store"] = {
            "write_overhead_frac": writes.write_overhead_frac(args.step_ms),
            "query_ms": round(best_ms, 4),
            "n_rows": args.rows, "n_writes": int(st.n_writes), "step_ms": args.step_ms,
        }

    if args.run_mfu:
        detail["mfu"] = measured_mfu(steps=args.mfu_steps)
    elif args.mfu_from:
        detail["mfu"] = json.loads(Path(args.mfu_from).read_text(encoding="utf-8"))
    else:
        print("NOT measuring `train.mfu_reported`: it needs a real optimizer step on a real card. "
              "The report will render INCOMPLETE, which is the designed behaviour rather than a "
              "stage that renders green while silent about its own throughput.", file=sys.stderr)

    detail["wall_s"] = round(time.time() - t0, 1)
    rows = s12_measurements(detail, _gate_thresholds("S12"))
    for m in rows:
        val = m["measured"]
        shown = f"{val:.6g}" if isinstance(val, float) else str(val)
        print(f"  {m['verdict'].upper():4s} {m['key']:30s} {shown[:28]:>28s} "
              f"{m['tol']} {m['target']}")

    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / "data" / S12_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(rows, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": rows, "detail": detail}, indent=2, sort_keys=True, default=str)
        + "\n", encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'}", file=sys.stderr)
    return 1 if any(m["verdict"] == "fail" for m in rows) else 0


def cmd_data_path(args: argparse.Namespace) -> int:
    """Where the pass writes. The `Makefile` asks this instead of spelling a directory (WR-21)."""
    cfg = load_host_config(args.host or None)
    out = Path(cfg.data_root) / "data" / (S12_DIR if getattr(args, "stage", "S11") == "S12"
                                          else S11_DIR)
    print(out / args.file if args.file else out)
    return 0


class PreflightError(RuntimeError):
    """A stage's corpus precondition is not met. Raised rather than printed so the Makefile target
    and the test see the same failure."""


def check_ambient_version(cfg: Any, shard: str, *, stage: str) -> dict[str, Any]:
    """`[<stage>.thresholds].ambient_version_required` against the shard on disk. GAP-RUNS-018.

    THE ROW EXISTED AND NOTHING READ IT. `[S22]` has pre-registered `ambient_version_required = 2`
    since the freeze was planned and `grep` found zero readers across `scmd/`, `tools/` and
    `tests/` -- WR-103's shape one stage later, on the one row whose whole job is to stop a
    multi-day GPU run from training on the wrong corpus. `[S22].do_not_proceed_if` states the
    consequence directly: a corpus_v2 run here "would silently duplicate the S17 arm instead of
    measuring the corpus".

    READ, NEVER TYPED. The number comes from `config/gates.toml` through `_gate_thresholds`, the
    same route `[S17]`'s rule takes ("The rule is READ from `[S17.thresholds]` and never typed
    here"), so a stage that moves its requirement does not need this function edited.

    THE ANSWER COMES FROM THE REGISTRY, NOT THE MANIFEST, and `ambient_version_of_corpus`'s
    docstring says why: `ambient_version` cannot be added to a shard manifest without moving every
    published id. An UNREGISTERED id is refused here rather than defaulted -- a scratch shard is
    exactly what must not carry a gated stage, and the id is what a reader would check the claim
    against later.

    NOT wired into `shard_identity`. That runs for every run including S29's live main-150M resume,
    it has no notion of which stage it serves, and giving it one means a key in `_SCHEMA`, which
    `_require_exact` would then demand of `configs/base.toml` -- moving `config_hash` for every
    config that includes it and refusing an in-flight resume. A stage precondition belongs in the
    stage's preflight, which is where `s11-gate` and `s12-gate` already put theirs.
    """
    from scmd.data.build import ambient_version_of_corpus

    want = _gate_thresholds(stage).get("ambient_version_required")
    if want is None:
        raise PreflightError(
            f"[{stage}.thresholds] declares no `ambient_version_required`, so there is nothing to "
            f"check. Naming a stage that does not pin one is a typo, not a pass.")

    manifest = Path(cfg.shard_root) / shard / "manifest.json"
    if not manifest.is_file():
        raise PreflightError(f"no shard manifest at {manifest}. `{stage}` cannot start against a "
                             f"shard that does not exist.")
    cid = str(json.loads(manifest.read_text(encoding="utf-8"))["corpus_id"])[:16]
    got = ambient_version_of_corpus(cid)

    if got is None:
        raise PreflightError(
            f"{manifest} carries corpus_id {cid}, which is not in `scmd.data.build.LEGACY_CORPORA`. "
            f"[{stage}] requires ambient version {want} and an unregistered shard cannot show what "
            f"ambient theory it was built against -- the version is an input to `corpus_id` and is "
            f"recorded nowhere else. Add the frozen input vector to `LEGACY_CORPORA` (which makes "
            f"the id re-derivable by test), or run this stage against a published corpus.")
    if int(got) != int(want):
        raise PreflightError(
            f"{manifest} carries corpus_id {cid}, built at ambient version {got}, and [{stage}] "
            f"requires {want}. A row scored against an ambient theory that is not its own is the "
            f"one [S21] calls uncatchable later: a lemma that was ambient becomes a required "
            f"premise, so `sufficiency_frac` can read 1.0 for a corpus whose BASE sets no longer "
            f"mean what the gate assumed.")

    return {"stage": stage, "shard": shard, "corpus_id": cid, "ambient_version": int(got),
            "ambient_version_required": int(want)}


def cmd_corpus_preflight(args: argparse.Namespace) -> int:
    """Refuse a stage whose corpus is not the one it pre-registered. The Makefile runs this before
    the training command, so the refusal costs a second rather than a day.

    TWO CHECKS, AND THE SECOND IS ACTION A2. `ambient_version` says the shard is the right TASK;
    it says nothing about whether the artifacts this host holds are the ones the shard was built
    from. Those are read live at every epoch (`premise_universe`, `load_deps`), so a mismatch
    changes the slots and gold sets while `corpus_id`, `shard_manifest_sha` and `config_hash` all
    describe the corpus the shard was built from. `_corpus_input_check` refuses at run start; the
    point of doing it here is that the preflight then checks the refusal that will actually fire,
    rather than a different one — `doc/corpus-review-2026-08-19.md`'s A2.
    """
    from scmd.data.inputs import InputResolutionError, check_shard_inputs

    cfg = load_host_config(args.host or None)
    try:
        row = check_ambient_version(cfg, args.shard, stage=args.stage)
    except PreflightError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 1
    try:
        got = check_shard_inputs(cfg.corpus_root, cfg.shard_root / args.shard)
    except InputResolutionError as exc:
        print(f"REFUSED: {args.stage} preflight cannot resolve {args.shard}'s corpus inputs on "
              f"this host.\n{exc}", file=sys.stderr)
        return 1
    print(f"{row['stage']} preflight PASS: shard {row['shard']} corpus_id {row['corpus_id']} "
          f"ambient version {row['ambient_version']} == required {row['ambient_version_required']}")
    for kind, why in sorted(got["provenance"].items()):
        print(f"  {kind:<9} {why}")
    if not got["verified"]:
        # NOT a refusal. corpus_v1/v2 predate the manifest fields and train fine; saying so is what
        # keeps "this shard cannot state its inputs" distinguishable from "it stated them and they
        # match", which is the distinction the run's own `corpus_inputs` row reports.
        print("  NOTE: at least one input was taken by versioned default because this shard "
              "records no sha for it. Pre-contract shards (corpus_v1, corpus_v2) read this way.")
    return 0


#: The S17 run ids the R4 rule is declared against. FIXED, and that is the point: `run_id` is minted
#: as `<tier>-<arm>-<stamp>-<git8>-<cfg8>`, so S17's ids cannot be predicted at S16 — and
#: `declare_comparison` refuses a rule declared against a run that has already FINISHED. Naming them
#: here and having S17 adopt them with `--run-id` is what lets the rule precede the runs rather than
#: chase them. `MetricStore.declare_comparison` accepts an id that does not exist yet; only a
#: FINISHED one is refused.
R4_ARM_A: Final[str] = "s17-pilot40m-scmd"
R4_ARM_B: Final[str] = "s17-pilot40m-ar"


def declare_r4(store: Any, *, arm_a: str, arm_b: str, git_sha: str) -> list[dict[str, Any]]:
    """`[S17]`'s decision rule, written down before its runs exist. Three rows, and WHICH three.

    R4 has FOUR conditions and this table holds THREE, because a `comparison` row is an arm-vs-arm
    decision and only three of the four are one:

      * **(1) deps-removed** is `<= 0.20 x headline` — a ratio WITHIN one arm. It is R1, and its
        action is "stop; fix splits; re-run" rather than "the other arm won". `queries._ablation_state`
        already reads it off a single run and never consults `comparisons()`.
      * **(4) BASE-shuffled invariance** is a per-arm validity reading reported as a pair. Putting it
        here would be actively wrong: `queries._r4_state` fires R4 on ANY `b_wins`, so an AR arm that
        happened to be more shuffle-stable than SCMD would read as "R4 fires" — which `[S17]`'s own
        clause never says. It is reported beside the comparison, not as one.

    So the three are the three SPLITS of the one comparison the gate turns on: pass@1, SCMD against
    matched AR, paired on the same theorems. `b_wins` on any of them is genuinely R4 failing, which
    is what makes the dashboard's reading correct rather than merely populated.

    The rule is READ from `[S17.thresholds]` and never typed here. A pre-registration whose numbers
    are a second copy of the gate file can drift from it, and then neither is the rule.
    """
    from scmd.common.schemas import SPLITS

    gate = _gate_thresholds("S17")
    base = {"mcnemar_p_max": float(gate["mcnemar_p_max"]),
            "pass1_gap_pp_min": float(gate["pass1_gap_pp_min"]),
            "n_theorems_min": int(gate["n_theorems_min"]),
            "n_samples": int(gate["n_samples"]),
            "denoise_steps": int(gate["denoise_steps"]),
            "repair_rounds_headline": int(gate["repair_rounds_headline"])}
    out = []
    for split in SPLITS:
        rule = dict(base)
        if split == "novel_premises":
            # Condition 3 rides on this split and nowhere else: winning `file` while losing here is
            # winning by memorisation (§7.3).
            rule["novel_premises_gap_pp_min"] = float(gate["novel_premises_gap_pp_min"])
        out.append(store.declare_comparison(
            f"r4_pass1_{split}", arm_a=arm_a, arm_b=arm_b,
            metric=f"pass@1/{split}", rule=rule, git_sha=git_sha))
    return out


def cmd_r4_declare(args: argparse.Namespace) -> int:
    """Pre-register R4 at S16, which is the only time it can be done.

    Idempotent for an identical rule and refused for a changed one — `declare_comparison` stores the
    rule's sha256 beside it. So re-running this is safe and EDITING it is not, which is the property
    WR-11 established and the one thing that cannot be repaired after the fact.
    """
    from scmd.common import ids
    from scmd.common.paths import repo_root
    from scmd.train.metrics import MetricStore

    cfg = load_host_config(args.host or None)
    store = MetricStore.for_host(cfg)
    try:
        rows = declare_r4(store, arm_a=args.arm_a, arm_b=args.arm_b,
                          git_sha=ids.git_sha(repo_root()))
    finally:
        store.close()
    for r in rows:
        print(f"  {r['name']:28s} {r['metric']:26s} declared_at {r['declared_at']} "
              f"rule_sha {r['rule_sha'][:12]} verdict {r['verdict']}")
    print(f"declared {len(rows)} comparisons: {args.arm_a} vs {args.arm_b}", file=sys.stderr)
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="python -m scmd.train.cli", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("s11-gate", help="[S11]: the three declared measurements, re-run")
    g.add_argument("--seed", type=int, default=0)
    g.add_argument("--steps", type=int, default=40, help="resume: straight run length")
    g.add_argument("--device", default="cpu")
    g.add_argument("--tier", default="perm", help="the resume probe's model tier")
    g.add_argument("--skip-resume", action="store_true")
    # `[S9.thresholds].impl_must_pass_s11_resume` — the adopted stack, which is what
    # `configs/{pilot40m,main150m}.toml` run. Off by default so the committed row is reproduced by
    # an invocation that passes nothing; on, this is the re-demonstration the rule asks for (WR-65).
    g.add_argument("--compile-model", action="store_true",
                   help="[perf].compile_model in the resume probe's child processes")
    g.add_argument("--flex-cross-attention", action="store_true",
                   help="[perf].flex_cross_attention; requires --compile-model")
    g.add_argument("--out", default="")
    g.set_defaults(func=cmd_s11_gate)

    r4 = sub.add_parser("r4-declare",
                        help="[S16]: pre-register R4's decision rule, before S17's runs exist")
    r4.add_argument("--arm-a", default=R4_ARM_A)
    r4.add_argument("--arm-b", default=R4_ARM_B)
    r4.set_defaults(func=cmd_r4_declare)

    g12 = sub.add_parser("s12-gate", help="[S12]: store overhead, query latency, reported MFU")
    g12.add_argument("--rows", type=int, default=200_000, help="query-benchmark rows")
    g12.add_argument("--write-steps", type=int, default=2000, help="write-overhead steps")
    g12.add_argument("--step-ms", type=float, default=135.7, help="the step the overhead is against")
    g12.add_argument("--mfu-from", default="", help="JSON with a real run's mfu detail")
    g12.add_argument("--run-mfu", action="store_true",
                     help="take train.mfu_reported from a real short run. node1 only")
    g12.add_argument("--mfu-steps", type=int, default=12)
    g12.add_argument("--out", default="")
    g12.set_defaults(func=cmd_s12_gate)

    pf = sub.add_parser("corpus-preflight",
                        help="refuse a stage whose shard is not at its pre-registered ambient "
                             "version (GAP-RUNS-018)")
    pf.add_argument("--stage", default="S22")
    pf.add_argument("--shard", default="corpus_v3")
    pf.set_defaults(func=cmd_corpus_preflight)

    dp = sub.add_parser("data-path", help="resolve the pass directory (the Makefile uses this)")
    dp.add_argument("--file", default="")
    dp.add_argument("--stage", default="S11", choices=("S11", "S12"))
    dp.set_defaults(func=cmd_data_path)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
