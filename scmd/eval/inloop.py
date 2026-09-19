"""Held-out loss INSIDE the training loop — the eval branch `Runner.fit` never had.

WHAT WAS WRONG. `eval_metric` has had ZERO rows across every run this project has ever made.
`MetricStore.log_eval` was written, tested, and never called from production code; `Trainer.fit`
and `Runner.fit` are both a bare `while step < target`. So every loss figure in `SCOREBOARD.md`,
in the S16 report and in every published curve is TRAINING loss on a corpus seen ~100 times, and
the question "was the terminal checkpoint past its optimum" has been unanswerable in the only way
that matters: after the fact, once the checkpoints that would answer it have been pruned.

`scmd/eval/heldout.py` and `tools/measure/heldout_loss.py` already compute the right number, and
this module does not reimplement either. It reuses `heldout_design` (so the population is the same
complement of the same three-way train intersection), `Scored`/`aggregate` (so the ratio is the
same estimator), and `design_sha` (so an in-loop point and an offline point are comparable exactly
when they are the same measurement). What it adds is the schedule.

THREE THINGS IT IS BUILT NOT TO DISTURB, because a diagnostic that changes the thing it measures is
worse than no diagnostic.

  1. **PEAK VRAM.** `[S16]`/`[S18]`/`[S29]` pin `peak_vram_gb_max` and a run that exceeded its own
     pin is already a recorded gap (GAP-RUNS-015). So the assembled batches live on the CPU and one
     chunk at a time is moved to the device. The extra VRAM is one eval chunk, which at the default
     `micro_batch` is no larger than a training micro-batch — and the eval runs under `no_grad`, so
     it carries no activation graph at all.

  2. **THE TRAINING SOURCE'S EPOCH.** Assembly needs the dataset at a FIXED epoch, and the loop's
     source moves through epochs as it trains. `set_epoch` is a cheap view swap
     (`self.ds = self.base.epoch(n)`), so the design's epoch is set, the batches are built, and the
     source's own view is put back — rather than constructing a second `ShardSource`, which would
     walk the 675 MB `records.jsonl` again and double the premise universe on a 31 GB box.

  3. **THE RNG.** Every corruption is drawn ONCE at construction and reused at every scoring point.
     That is common random numbers made structural rather than promised: two checkpoints are handed
     the identical tensors, so a difference between them is a difference between models. It also
     means the eval consumes no RNG during training, so `train.resume_bitwise` ([S11]) is untouched
     whether the eval is on or off.

INERT BY DEFAULT. `[eval].enabled` is false in `base.toml` and every config inherits it, so this
lands changing no run's behaviour — the same discipline the compile/flex adoption used when it
landed inert one commit before anything switched it on.
"""

from __future__ import annotations

import contextlib
import time
from collections.abc import Mapping, Sequence
from typing import Any, Final

#: The metric name every in-loop row carries. `EvalKey` puts the split in the name, so the union is
#: `heldout_loss` and the three splits are `heldout_loss/<split>`.
METRIC: Final[str] = "heldout_loss"


from scmd.train.evalspec import EvalSpec  # noqa: E402 - M7 -> M5, the allowed direction


class InLoopEval:
    """The assembled design plus its frozen batches. Built once; scored many times."""

    def __init__(self, *, design: Any, built: Sequence[tuple[Any, Sequence[Any]]],
                 objective: Any, arm: str, device: str, autocast: str,
                 spec: EvalSpec, build_wall_s: float) -> None:
        self.design = design
        self.built = list(built)
        self.objective = objective
        self.arm = arm
        self.device = device
        self.autocast = autocast
        self.spec = spec
        self.build_wall_s = build_wall_s
        self.n_scored = 0

    # ── construction ────────────────────────────────────────────────────────────────────────────
    @classmethod
    def build(cls, *, eval_spec: EvalSpec, run_spec: Any, source: Any, decls: Sequence[str],
              assignment: Mapping[str, Mapping[str, str]], device: str,
              shard: str = "", corpus_id: str = "") -> InLoopEval:
        """Assemble the population, the batches and the corruptions. Restores `source`'s epoch."""
        import torch

        from scmd.eval.heldout import heldout_design
        from scmd.model.objective import ArObjective, MdlmObjective

        arm = str(getattr(run_spec, "arm", "scmd"))
        design = heldout_design(
            decls, assignment, arm=arm, m=eval_spec.draws,
            # EPOCH 0, ALWAYS. The design's epoch selects which distractor draw the held-out rows
            # get, and it must not move while the run trains or the curve prices the corpus's
            # per-epoch reshuffle as if it were the model. Offline passes choose an epoch to match
            # a checkpoint; an in-loop curve needs ONE population for its whole length.
            epoch=0,
            run_seed=int(getattr(run_spec, "seed", 0)),
            limit=eval_spec.limit, limit_seed=eval_spec.limit_seed,
            micro_batch=eval_spec.micro_batch, shard=shard, corpus_id=corpus_id,
        )
        obj = (MdlmObjective(p_tac=float(getattr(run_spec, "p_tac", 0.0)),
                             seed=int(getattr(run_spec, "seed", 0)))
               if arm == "scmd" else ArObjective())

        t0 = time.time()
        # BUILD ON THE CPU. `ShardSource.__call__` moves to `self.device`; pointing it at the CPU
        # for the assembly is what keeps the frozen batches out of VRAM (see the module docstring,
        # point 1). Both attributes are restored in the `finally`, including on an exception —
        # a half-restored training source is a corrupted run, not a failed eval.
        prev_device = getattr(source, "device", device)
        prev_ds = getattr(source, "ds", None)
        built: list[tuple[Any, list[Any]]] = []
        try:
            source.device = "cpu"
            # The held-out view is at the HEADLINE K distribution even when training draws from a
            # restricted `k_choices`, so an arity arm's curve is comparable to its control's.
            getattr(source, "set_heldout_epoch", source.set_epoch)(design.epoch)
            for ch in design.chunks:
                batch = source(list(ch.rows))
                corr: list[Any] = []
                if arm == "scmd":
                    for tval in design.t_grid:
                        tv = torch.full((len(ch.rows),), float(tval))
                        corr.append(obj.draw(batch, t=tv))
                built.append((batch, corr))
        finally:
            source.device = prev_device
            if prev_ds is not None:
                source.ds = prev_ds

        return cls(design=design, built=built, objective=obj, arm=arm, device=device,
                   autocast=str(getattr(run_spec, "autocast", "bf16")), spec=eval_spec,
                   build_wall_s=round(time.time() - t0, 2))

    # ── scoring ─────────────────────────────────────────────────────────────────────────────────
    def score(self, model: Any, *, step: int, ema: Any = None,
              with_per_chunk: bool = False) -> dict[str, Any]:
        """One checkpoint's held-out loss over every population. Leaves `model` as it found it."""
        import torch

        from scmd.common.schemas import SPLITS
        from scmd.eval.heldout import UNION, Scored, aggregate

        sc = Scored(step=int(step))
        sc.ensure(len(self.design.chunks), self.design.m)
        ac_dtype = torch.bfloat16 if self.autocast.lower() == "bf16" else None
        dev_type = self.device.split(":")[0]
        ctx = (torch.autocast(device_type=dev_type, dtype=ac_dtype)
               if ac_dtype is not None and dev_type != "cpu" else contextlib.nullcontext())

        was_training = bool(getattr(model, "training", False))
        t0 = time.time()
        # `ema.average_parameters` is the EMA weights if there is an EMA, else a no-op context —
        # the offline pass scores under EMA and an in-loop point that did not would not be on the
        # same curve.
        ema_ctx = ema.average_parameters(model) if ema is not None else contextlib.nullcontext()
        try:
            model.eval()
            with torch.no_grad(), ema_ctx, ctx:
                for ci, (batch, corr) in enumerate(self.built):
                    dev_batch = self._to_device(batch)
                    if self.arm == "scmd":
                        for j, c in enumerate(corr):
                            lt = self.objective.terms(model, dev_batch,
                                                      corruption=self._to_device(c))
                            sc.add(ci, j, loss_sum=float(lt.loss_sum), denom=float(lt.denom),
                                   n_masked=int(lt.n_masked))
                    else:
                        lt = self.objective.terms(model, dev_batch)
                        sc.add(ci, 0, loss_sum=float(lt.loss_sum), denom=float(lt.denom),
                               n_masked=int(lt.n_masked))
        finally:
            # RESTORE THE MODE UNCONDITIONALLY. A model left in `eval()` keeps training with
            # dropout off, which is a silently different run rather than a failed one.
            if was_training:
                model.train()
        self.n_scored += 1
        out = {
            "step": int(step),
            "wall_s": round(time.time() - t0, 2),
            "design_sha": self.design.design_sha,
            "estimator": self.design.estimator,
            "populations": {(p or "union"): aggregate(sc, self.design, p)
                            for p in (UNION, *SPLITS)},
        }
        if with_per_chunk:
            # THE PER-CHUNK VECTOR, off by default. `rows()` never reads it and the in-loop path
            # never asks for it — one float per chunk is cheap, but a diagnostic that grows the
            # thing it logs is how a store gets a column nobody chose. `xcard_control.py` asks,
            # because the sd of a DIFFERENCE is not recoverable from two marginal aggregates, and
            # that is the whole quantity a cross-card control is trying to bound.
            out["per_chunk"] = {(p or "union"): sc.per_chunk(self.design.chunks_in(p))
                                for p in (UNION, *SPLITS)}
        return out

    def _to_device(self, obj: Any) -> Any:
        """Move a collated batch or a corruption to the device, leaving the CPU copy intact."""
        import torch

        if isinstance(obj, torch.Tensor):
            return obj.to(self.device)
        if isinstance(obj, Mapping):
            return {k: self._to_device(v) for k, v in obj.items()}
        if hasattr(obj, "__dataclass_fields__"):
            from dataclasses import fields, replace

            moved = {f.name: self._to_device(getattr(obj, f.name)) for f in fields(obj)}
            return replace(obj, **moved)
        if isinstance(obj, (list, tuple)):
            return type(obj)(self._to_device(v) for v in obj)
        return obj

    # ── the rows the store gets ─────────────────────────────────────────────────────────────────
    def rows(self, scored: Mapping[str, Any]) -> list[tuple[str, float, int]]:
        """`(eval key name, value, n)` per population — what `MetricStore.log_eval` takes.

        The union first, so a reader scanning the log sees the headline before the breakdown.
        """
        out: list[tuple[str, float, int]] = []
        for pop, agg in scored["populations"].items():
            name = METRIC if pop == "union" else f"{METRIC}/{pop}"
            loss = agg.get("loss")
            if loss is None:
                continue
            out.append((name, float(loss), int(agg.get("n_rows", 0))))
        return out

    def as_dict(self) -> dict[str, Any]:
        return {
            "enabled": True,
            "cadence_steps": self.spec.every_steps,
            "at_step_zero": self.spec.at_step_zero,
            "build_wall_s": self.build_wall_s,
            "n_chunks": len(self.built),
            "batches_on": "cpu",
            "design": self.design.as_dict(),
        }
