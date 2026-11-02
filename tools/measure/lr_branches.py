"""P17 Phase 0b · B — discretisation noise against learning rate, by replica branching.

    python tools/measure/lr_branches.py --run s37-v2-control --config configs/pilot40m-round.toml \
        --step 26380 --lr-mults 0.1,0.3,1,3 --replicas 4 --at 100,300,1000

NOT A GATED MEASUREMENT, and NOT a throughput, MFU or VRAM measurement — which is why it may run on a
host (`hyperlolipop`) whose `tiers_allowed` would refuse a training RUN of this tier: nothing here
opens a run record, writes a checkpoint, or reports a step time as a property of the model.

THE QUESTION (the maintainer's framing, 2026-09-16). With learning rate η and a preconditioned
curvature λ along a direction, SGD/Adam is ODE-like where ηλ is small (the direction relaxes: a
replica's deviation saturates at ∝ η) and random-walk-like where it is not (the deviation keeps
growing, ∝ η² n). Which regime the descent is in decides whether lowering η buys classical behaviour
or only slows the walk. The training-loss curve cannot tell (its per-step noise is ~25% CV and
identical across a 30x LR range: it is Monte-Carlo estimator noise); this does.

THE DESIGN. From one checkpoint θ₀ (raw weights + its Adam moments), for each LR multiplier m and
replica r: train n steps at CONSTANT lr = m · η(θ₀), no EMA, the replica's own data order and mask
seed (replica r uses the SAME data at every m, so the m-contrast is paired). At each n in `--at`:
  * held-out loss on ONE fixed design (common random numbers — the MC term is absent), union and
    the P17 class split (content / tail / pointer, t=1 pointer top-1);
  * ‖θ − θ₀‖² per parameter group, exactly;
  * a count-sketch of Δθ = θ − θ₀ (2^20 buckets, fixed hash), so ‖θ_r − θ_r'‖² between replicas
    is estimated afterwards without storing 47M-float snapshots.
One JSON (+ one sketch .pt) per (m, r), SKIPPED IF PRESENT: a thermal reboot costs one branch.

DIVERGENCE IS A RESULT (added 2026-09-17 with the Phase-0c revision). Phase 0b's grid found that m
and n act only through SDE-time `t = m·n`, so the design was extended UPWARD in m — where the
continuous description must eventually fail — rather than downward. A branch at a high multiplier
is expected to blow up; `TrainingDiverged` is caught per (m, r), the partial record is written with
a `diverged` block naming where it died, and the remaining branches still run. Absence of the
`diverged` key marks a pre-revision record.
"""
from __future__ import annotations

import argparse
import copy
import dataclasses
import json
import os
import sys
import time
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

SKETCH_BUCKETS = 1 << 20


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    """Write through a temp file and `os.replace`, so the record is never half-there.

    Skip-if-present keys on the file existing. A write interrupted by a reboot or a preempted card
    used to leave a truncated record that every later run would treat as a finished branch."""
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=1), encoding="utf-8")
    os.replace(tmp, path)


def branch_state(out_dir: Path, m: float, r: int) -> str:
    """`absent` / `complete` / `diverged` for one (m, r) — an unparseable file counts absent.

    Module level so it is testable: this decides whether a measurement is re-run or trusted, and
    both wrong answers are silent. A truncated record used to be indistinguishable from a finished
    branch because the check was `is_file()`; records are now written through `_write_json` and
    read back here, so half a record is re-run rather than believed."""
    f = out_dir / f"m{m:g}_r{r}.json"
    if not f.is_file():
        return "absent"
    try:
        return "diverged" if json.loads(f.read_text(encoding="utf-8")).get("diverged") else "complete"
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        return "absent"


def step_update_norm(named: Sequence[tuple[str, Any]], prev: Sequence[Any]) -> float:
    """‖θ_t − θ_{t−1}‖ for ONE optimizer step, refreshing `prev` in place.

    Module level so it is testable without a GPU: the risky parts are dtype handling and the
    in-place refresh, and both are checkable on two-element tensors.

    WHY THIS EXISTS. It decides whether AdamW can reach a divergent phase at all. Every `ηmax` in
    the catapult literature is derived for plain GD, where the update is unbounded in the gradient;
    AdamW divides by √v̂ per coordinate, so the step should stay ~η√d however large the gradient
    gets. Phase 0e saw the pre-clip gradient norm reach 216 while the loss recovered and nothing
    ever diverged across 45 records up to 360x the checkpoint's own η. If this norm is FLAT across
    that excursion, that bound is the mechanism; if it tracks the gradient, it is not.
    """
    import torch
    tot = 0.0
    with torch.no_grad():
        for (_, p), q in zip(named, prev, strict=True):
            cur = p.detach().float()
            # `sum(dtype=float64)` NOT `.double().pow(2).sum()`: both accumulate in fp64, which is
            # what matters over 8.4M terms (fp32 accumulation costs 2.9e-8 relative here), but the
            # `.double()` form first MATERIALISES an fp64 copy of the largest parameter — the tied
            # embedding at 16,384 x 512 is ~67 MB transient. Fusing the cast into the reduction
            # drops that. The two differ by 3.5e-11 relative, i.e. fp64 rounding order, against a
            # measurement whose own scatter is percent-level.
            tot += float((cur - q).pow(2).sum(dtype=torch.float64))
            q.copy_(cur)
    return tot ** 0.5


def branch_eval_spec(spec: Any, *, limit: int, draws: int) -> Any:
    """The design a branch scores on: the RUN'S OWN `eval_spec`, with only `limit`/`draws`
    pilot-adjusted and `enabled` forced true. Module level and NOT built inline in `main()` so it
    is testable without a GPU: this exact spot used to build `EvalSpec(enabled=True, every_steps=1,
    limit=.., draws=.., micro_batch=args.micro_batch)` FRESH, feeding `args.micro_batch` — a flag
    that means "the TRAINING micro-batch, accumulation absorbs the split" — into the field that
    also drives the held-out design's CHUNKING. A 16-micro-batch training config (`pilot40m-tuned`)
    scored against a design built with `micro_batch=16` instead of the run's own `[eval].micro_batch`
    (32, the `EvalSpec` default), so `design_sha` never matched the run's in-loop curve
    (0b40dca2… vs 1db264d1… at limit=2048/draws=2/epoch=0/run_seed=0 — everything else was already
    right; confirmed by recomputing `heldout_design()` at both `micro_batch` values). `dataclasses`
    `.replace` keeps every OTHER field of `spec.eval_spec` (`micro_batch`, `limit_seed`,
    `at_step_zero`) and overrides only what a branch pass is actually meant to control."""
    return dataclasses.replace(spec.eval_spec, enabled=True, every_steps=1, limit=limit, draws=draws)


class ConstantLr:
    """The one schedule a branch uses: `lr(step)` is constant. `shape`/`decay_start` exist because
    `Trainer.run_step` reads them (only when a cooldown beta2 is configured, never here)."""

    shape = "cosine"
    decay_start = 0

    def __init__(self, lr: float) -> None:
        self.value = float(lr)

    def lr(self, step: int) -> float:
        return self.value


def main() -> int:
    import torch

    from scmd.common.paths import load_host_config
    from scmd.eval.graddiag import group_of
    from scmd.model.objective import MdlmObjective
    from scmd.model.scmd import build as build_model
    from scmd.model.scmd import compile_model as compile_model_fn
    from scmd.train import ckpt as ckpt_mod
    from scmd.train.ema import Ema
    from scmd.train.loop import IndexStream, Trainer, TrainingDiverged, build_optimizer
    from scmd.train.run import RunPaths, RunSpec, ShardSource, _build_evaluator

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", required=True)
    ap.add_argument("--config", required=True)
    ap.add_argument("--step", type=int, required=True)
    ap.add_argument("--lr-mults", default="0.1,0.3,1,3")
    ap.add_argument("--replicas", type=int, default=4)
    ap.add_argument("--at", default="100,300,1000")
    ap.add_argument("--micro-batch", type=int, default=16,
                    help="effective batch stays the config's; accumulation absorbs the split")
    ap.add_argument("--eval-limit", type=int, default=1024)
    ap.add_argument("--eval-draws", type=int, default=2)
    ap.add_argument("--no-compile", action="store_true")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--seed", type=int, default=20260916)
    ap.add_argument("--out-dir", default="")
    ap.add_argument("--redo-diverged", action="store_true",
                    help="re-run branches whose record says they diverged. Off by default: "
                         "divergence is deterministic in the seed, so a re-run reproduces it. "
                         "Use only when the divergence was external (a preempted card, a bad node)")
    ap.add_argument("--trace", action="store_true",
                    help="record the PER-STEP loss and pre-clip gradient norm, not just their mean "
                         "over each interval. A catapult is a transient — the loss climbs for tens "
                         "of steps and falls back — and `train_loss_mean_since_last` averages "
                         "exactly that away, so a branch could catapult and leave no trace in the "
                         "record. Costs one float pair per step")
    ap.add_argument("--score-ema", action="store_true",
                    help="restore the checkpoint's EMA state, keep updating it through the branch, "
                         "and SCORE THE EMA rather than the raw weights. Off by default because "
                         "every record before Phase 0k was raw-scored and must stay reproducible. "
                         "A real run's deployable artifact is the EMA, and `heldout_loss.py` scores "
                         "it, so raw-scored branch numbers are NOT comparable to checkpoint numbers "
                         "-- the gap is 0.0163 nats at @131900. With this flag a branch is a "
                         "faithful continuation of the run and the two become comparable.")
    ap.add_argument("--set", dest="sets", action="append", default=[], metavar="KEY=VALUE")
    args = ap.parse_args()

    cfg = load_host_config()
    spec = RunSpec.load(Path(args.config), tuple(args.sets))
    mults = [float(x) for x in args.lr_mults.split(",") if x.strip()]
    at = sorted(int(x) for x in args.at.split(",") if x.strip())
    out_dir = Path(args.out_dir) if args.out_dir else (
        Path(cfg.data_root) / "data" / "lr_branches" / f"{args.run}@{args.step}")
    out_dir.mkdir(parents=True, exist_ok=True)

    state = {(m, r): branch_state(out_dir, m, r) for m in mults for r in range(args.replicas)}
    skip = {"complete"} if args.redo_diverged else {"complete", "diverged"}
    todo = [k for k, v in state.items() if v not in skip]
    n_div = sum(v == "diverged" for v in state.values())
    if n_div:
        print(f"{n_div} present branch(es) diverged; "
              f"{'re-running them (--redo-diverged)' if args.redo_diverged else 'skipping them'}",
              file=sys.stderr)
    if not todo:
        print(f"all {len(mults) * args.replicas} branches present in {out_dir}", file=sys.stderr)
        return 0
    dev = torch.device(args.device)
    t0 = time.time()

    stem = ckpt_mod.stem_for(RunPaths(cfg.run_dir(args.run)).ckpt, args.step)
    loaded = ckpt_mod.load(stem, map_location="cpu")
    epoch = int(loaded.meta.epoch)
    eta0 = float(loaded.meta.lr)

    src = ShardSource.from_host(cfg, spec, device=args.device, k_choices=spec.train_k_choices)
    universe = getattr(src, "universe", None)
    eval_spec = branch_eval_spec(spec, limit=args.eval_limit, draws=args.eval_draws)
    evaluator = _build_evaluator(dataclasses.replace(spec, eval_spec=eval_spec), cfg, src,
                                 args.device)

    model = build_model(spec.model_tier).to(dev)
    tc = spec.train_config(tokens_per_example=1, corpus_id="")
    accum = max(1, spec.effective_batch // args.micro_batch)
    tc = dataclasses.replace(tc, micro_batch=args.micro_batch, accum_steps=accum)
    opt = build_optimizer(model, tc)
    from scmd.train.ema import Ema as _Ema
    ema0 = _Ema(model, decay=tc.ema_decay) if args.score_ema else None
    ckpt_mod.restore(loaded, model=model, optimizer=opt, ema=ema0, rng=False)
    theta0 = {k: v.detach().clone() for k, v in model.state_dict().items()}
    opt0 = copy.deepcopy(opt.state_dict())
    #: every replica must start from the SAME EMA state, exactly as it starts from the same theta0
    #: and opt0 — otherwise replica r inherits replica r-1's averaging and the branches are not
    #: independent draws from the checkpoint.
    ema_tensors0 = ({k: v.detach().clone() for k, v in ema0.tensors().items()}
                    if ema0 is not None else None)
    #: the checkpoint's own update count, kept for the setup line only — see the reset below for
    #: why it is NOT what a branch's EMA is restarted at.
    ema_n0 = int(ema0.n_updates) if ema0 is not None else 0
    del loaded
    if spec.flex_cross_attention and not args.no_compile and dev.type == "cuda":
        model.use_flex_cross_attention(True)
    if spec.compile_model and not args.no_compile:
        model = compile_model_fn(model, mode="default")
    ac = torch.bfloat16 if spec.autocast == "bf16" and dev.type == "cuda" else None

    named = [(n, p) for n, p in model.named_parameters() if p.requires_grad]
    groups = [group_of(n, p) for n, p in named]
    gen = torch.Generator(device="cpu").manual_seed(args.seed)
    buckets = [torch.randint(0, SKETCH_BUCKETS, (p.numel(),), generator=gen).to(dev)
               for _, p in named]
    signs = [(torch.randint(0, 2, (p.numel(),), generator=gen, dtype=torch.int8) * 2 - 1)
             .to(dev) for _, p in named]
    p0 = [theta0[n].to(dev) if n in theta0 else p.detach().clone() for n, p in named]

    def snapshot() -> tuple[dict[str, float], Any]:
        sq: dict[str, float] = {}
        sk = torch.zeros(SKETCH_BUCKETS, dtype=torch.float32, device=dev)
        with torch.no_grad():
            for (_, p), a, grp, b, s in zip(named, p0, groups, buckets, signs, strict=True):
                d = (p.detach().float() - a.float()).reshape(-1)
                sq[grp] = sq.get(grp, 0.0) + float(d.double().pow(2).sum())
                sk.index_add_(0, b, d * s.float())
        # float32, NOT half: a bucket holds a signed sum of ~45 coordinates of Δθ, so its
        # magnitude grows with ‖Δθ‖. fp16 saturates at 65504 and writes `inf` silently, which
        # turns S into inf/nan at exactly the high multipliers the breakdown is being read at.
        # 4 MB per point against a 24 GB card is not a trade worth making.
        return sq, sk.cpu()

    print(f"setup {time.time() - t0:.0f}s · eta(θ0) {eta0:.3e} · epoch {epoch} · "
          f"{len(todo)} branches to run"
          + (f" · scoring the EMA (shadow restored at {ema_n0} updates)" if ema0 is not None
             else " · scoring RAW weights"), file=sys.stderr)
    for m, r in todo:
        tb = time.time()
        with torch.no_grad():
            model.load_state_dict(theta0)
        opt.load_state_dict(copy.deepcopy(opt0))
        obj = MdlmObjective(p_tac=spec.p_tac, seed=args.seed + 1000 * (r + 1))
        stream = IndexStream(src.n_examples, run_seed=f"lrbranch-{args.seed}-{r}", epoch=epoch,
                             universe=universe)
        stream.on_epoch_start.append(src.set_epoch)
        src.set_epoch(epoch)
        if ema0 is not None:                      # same start for every replica, as theta0/opt0 are
            ema0.load_tensors(ema_tensors0)
            #: ZERO, and not the checkpoint's `ema_n0`. `loop.py` asserts `ema.n_updates ==
            #: trainer.step` after EVERY optimizer step — the guard that catches an EMA advanced
            #: once per micro-batch — and a branch builds a FRESH `Trainer`, whose `step` starts at
            #: 0. The real run keeps that invariant because `Trainer.resume` restores the shadow
            #: and `self.step` together; this pass calls `ckpt.restore` directly and never sets
            #: `step`, so a shadow restored at 131,900 makes the assertion fire on the first step
            #: of the first branch and takes the whole job down. The counter is a consistency
            #: check, not a term in the average: `Ema.update` reads only `decay`, so the shadow's
            #: 131,900 steps of history live in `ema_tensors0` and are untouched by this.
            ema0.n_updates = 0
        trainer = Trainer(model=model, cfg=tc, loss_fn=obj, make_batch=src, optimizer=opt,
                          ema=ema0 if ema0 is not None else Ema(model, decay=tc.ema_decay),
                          stream=stream,
                          schedule=ConstantLr(m * eta0), autocast_dtype=ac, device=dev)
        rec: dict[str, Any] = {"run": args.run, "step": args.step, "epoch": epoch, "eta0": eta0,
                               "mult": m, "lr": m * eta0, "replica": r, "micro_batch":
                               args.micro_batch, "accum_steps": accum,
                               "host": __import__("socket").gethostname(), "points": {}}
        sketches: dict[int, Any] = {}
        losses: list[float] = []
        trace: list[list[float]] = []   # [step, loss, grad_norm_preclip, clipped, update_norm]
        prev_p = [p.detach().float().clone() for _, p in named] if args.trace else None
        done = 0
        scored: Any = None          # a divergence before the first point must still write a record
        diverged: dict[str, Any] | None = None
        try:
            for n in at:
                while done < n:
                    out = trainer.run_step()
                    if not out.skipped:
                        losses.append(float(out.loss))
                    if args.trace:
                        # every step, skipped ones included: a skipped step is where a catapult
                        # that went too far shows up, and dropping it would hide the transition
                        trace.append([done + 1, float(out.loss),
                                      float(out.grad_norm_preclip), float(bool(out.clipped)),
                                      step_update_norm(named, prev_p)])
                    done += 1
                scored = evaluator.score(model, step=n, ema=ema0)
                sq, sk = snapshot()
                sketches[n] = sk
                rec["points"][str(n)] = {
                    #: WHICH WEIGHTS this loss is a property of. Raw and EMA differ by 0.0163 nats
                    #: at @131900, so a record without this field cannot be compared to a checkpoint.
                    "scored": "ema" if ema0 is not None else "raw",
                    "heldout_loss": scored["populations"]["union"].get("loss"),
                    "classes": scored.get("classes"),
                    "dtheta_sq_by_group": sq, "dtheta_sq": sum(sq.values()),
                    "train_loss_mean_since_last": (sum(losses) / len(losses)) if losses else None,
                    # `done` counts ATTEMPTS: `done += 1` above runs whether or not the step was
                    # skipped for a non-finite loss or gradient. So n is attempts and n_eff is
                    # optimizer steps, and the two part company exactly at the high multipliers
                    # this design was extended to reach. SDE-time is m * n_eff, never m * n.
                    "n_skipped": trainer.n_skipped, "n_eff": n - trainer.n_skipped}
                losses = []
                print(f"  m {m:g} r {r} n {n} heldout {rec['points'][str(n)]['heldout_loss']:.5f} "
                      f"|Δθ|² {rec['points'][str(n)]['dtheta_sq']:.4e} · {time.time() - tb:.0f}s",
                      file=sys.stderr)
        except TrainingDiverged as exc:
            # A RESULT, not a failure: past some multiplier the discretisation stops tracking any
            # continuous process, and where that happens is the quantity these arms exist to find.
            # Only TrainingDiverged is caught — an OOM or a CUDA fault is a tooling problem and
            # must still take the job down loudly.
            diverged = {"at_attempt": done, "at_opt_step": int(trainer.step), "n_target": n,
                        "n_reached": sorted(int(k) for k in rec["points"]),
                        "n_skipped": trainer.n_skipped, "reason": str(exc)}
            print(f"  m {m:g} r {r} DIVERGED at attempt {done} (opt step {trainer.step}, "
                  f"{trainer.n_skipped} skipped): {exc}", file=sys.stderr)
        rec["diverged"] = diverged
        rec["trace_cols"] = (["step", "loss", "grad_norm_preclip", "clipped", "update_norm"]
                             if args.trace else None)
        rec["trace"] = trace if args.trace else None
        rec["design_sha"] = scored["design_sha"] if scored is not None else None
        rec["wall_s"] = round(time.time() - tb, 1)
        torch.save(sketches, out_dir / f"m{m:g}_r{r}.sketch.pt")
        _write_json(out_dir / f"m{m:g}_r{r}.json", rec)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
