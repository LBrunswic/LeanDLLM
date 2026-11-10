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
     chunk at a time is moved to the device, and the eval runs under `no_grad`, so it carries no
     activation graph at all. The extra VRAM is one eval chunk — and on the v6 configs that chunk
     is NOT bounded by a training micro-batch (corrected 2026-10-25, WP-M V09-04, ruled option A
     under R22). `[eval].micro_batch = 32` on every pilot-tier v6 config against
     `optim.micro_batch = 8`, i.e. 4x the rows, and a chunk is a MEMBERSHIP-CLASS chunk
     (`heldout.Chunk`), not K-bucketed, so it is assembled at its rows' largest K: WP-M counted 33
     of the 1,000-row design's 34 chunks at K 128, 4,096 slot sequences per encoder forward against
     1,024 in a training micro-batch. Whether that fits beside the trunk's resident state on the
     25.28 GB card is UNMEASURED until the GPU pre-flight reads it: the v6 pre-flight
     (`tools/v6_arm_queue.py preflight`) places one in-loop read inside its 400 steps, and its
     `--read-preflight` reports the peak. Until then this paragraph's guarantee is "no activation
     graph", not "no larger than training". (The CPU seam cannot speak to VRAM.)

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

#: P17's class split of the same scored positions, logged beside `heldout_loss` — over the union
#: AND, since corpus v6 (WP-C, 2026-10-19), per population as `<metric>/<split>`. The headline
#: metric is ~91% `<pad>` positions and dilutes a content difference ~11.5x
#: (`doc/canvas-ladder-2026-09-10.md`); `heldout_content_loss` (content + pointer positions, the
#: `<eos>` terminator excluded so arms with and without one share the key) is the ranking key P17
#: pre-registered, and `heldout_content_loss/<slice>` is what a v6 `[curriculum]` held-out trigger
#: reads. `heldout_contentonly_loss` is CLASS_CONTENT alone — the statistic the 2026-10-18 training
#: review's `content_loss_per_content_weight` reports, kept beside the ranking key for parity. All
#: are the DEFAULT `1/t` estimator whatever the run trains on.
CLASS_METRICS: Final[tuple[str, ...]] = ("heldout_content_loss", "heldout_tail_loss",
                                         "heldout_ptr_loss", "heldout_eos_loss",
                                         "heldout_contentonly_loss")
#: R9 in the loop: at t = 1 (the canvas fully masked, where sampling starts), is the pointer placed?
#: `top1` is the full-output argmax equal to the gold pointer; `slot_top1` the argmax over pointer
#: logits only; `isgold` whether that slot argmax is ANY gold slot of the example. Per population
#: too, since v6.
PTR_T1_METRICS: Final[tuple[str, ...]] = ("heldout_ptr_top1_t1", "heldout_ptr_slot_top1_t1",
                                          "heldout_ptr_isgold_t1")
#: A6 ONLY (R21, 2026-10-25): `heldout_ptr_top1_t1` split by the `DvLayout` block of each position's
#: gold — `_entry` the ENTRY (content) pointer, `_binder` the statement- and proof-binder pointers.
#: The pooled row hides a stuck entry pointer: on the DV toy both binder pointers reach 1.0 while the
#: entry pointer sat at chance (GAP-M3-006), so the pool read ~0.72 for a model that selected no
#: premise. The two partition the pooled row's positions exactly. REPORT-ONLY (no gate reads them),
#: emitted on a DV design only — a non-DV design's class rows, and its `design_sha` (no metric enters
#: it), are what they were.
DV_PTR_T1_METRICS: Final[tuple[str, ...]] = ("heldout_ptr_top1_t1_entry", "heldout_ptr_top1_t1_binder")
#: The per-population rows `rows()` emits beside each `heldout_loss/<split>`: every class metric
#: and every t = 1 pointer metric, as `<metric>/<split>` (`EvalKey` grammar, the split in the name).
PER_POPULATION_METRICS: Final[tuple[str, ...]] = CLASS_METRICS + PTR_T1_METRICS + DV_PTR_T1_METRICS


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
        #: A6 (WP-E3): chunks refused whole at load; None on every non-DV design
        self.dv_empty_chunks: int | None = None
        #: A6: design rows the producer refused at load, inside a chunk that kept others or in an
        #: empty one (2026-11-10); None on every non-DV design
        self.dv_refused_rows: int | None = None

    # ── construction ────────────────────────────────────────────────────────────────────────────
    @classmethod
    def build(cls, *, eval_spec: EvalSpec, run_spec: Any, source: Any, decls: Sequence[str],
              assignment: Mapping[str, Mapping[str, str]], device: str,
              shard: str = "", corpus_id: str = "",
              splits: Sequence[str] | None = None) -> InLoopEval:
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
            # corpus v5e: the view's own splits (no temporal side); `schemas.SPLITS` otherwise.
            splits=splits,
            # corpus v6: a stratified `limit` (no slice empty) or an explicit per-split quota.
            stratified=eval_spec.stratified,
            limit_per_split=(dict(eval_spec.limit_per_split) if eval_spec.limit_per_split
                             else None),
        )
        # DEFAULT weights always — the held-out estimator must not move with the arm's training
        # weights — but the arm's TARGET: an `<eos>` arm is scored on the sequence it learns, and a
        # natural-AR arm (X-074, `objective.ar_scoring`) on the proof and its `<eos>` it learns.
        obj = (MdlmObjective(p_tac=float(getattr(run_spec, "p_tac", 0.0)),
                             seed=int(getattr(run_spec, "seed", 0)),
                             eos_terminator=bool(getattr(run_spec, "eos_terminator", False)))
               if arm == "scmd"
               else ArObjective(scoring=str(getattr(run_spec, "ar_scoring", "all"))))
        dv = bool(getattr(source, "is_dv", False))
        if dv:
            # A6 (WP-E3): the same estimator over A6's joint columns — `DvObjective` at DEFAULT
            # weights with the arm's target (its `<eos>`), whose `score_positions` / `fold` are
            # `MdlmObjective`'s shape, so the class split and the t = 1 pointer rows read alike
            # (CLASS_POINTER is a pointer at a declaration; an ALLOCATE is content).
            from scmd.model.objective import DvObjective
            obj = DvObjective(p_tac=float(getattr(run_spec, "p_tac", 0.0)),
                              seed=int(getattr(run_spec, "seed", 0)),
                              eos_terminator=bool(getattr(run_spec, "eos_terminator", False)))

        t0 = time.time()
        # BUILD ON THE CPU. `ShardSource.__call__` moves to `self.device`; pointing it at the CPU
        # for the assembly is what keeps the frozen batches out of VRAM (see the module docstring,
        # point 1). Both attributes are restored in the `finally`, including on an exception —
        # a half-restored training source is a corrupted run, not a failed eval.
        prev_device = getattr(source, "device", device)
        prev_ds = getattr(source, "ds", None)
        built: list[tuple[Any, list[Any]]] = []
        n_empty = n_refused = 0
        try:
            source.device = "cpu"
            # The held-out view is at the HEADLINE K distribution even when training draws from a
            # restricted `k_choices`, so an arity arm's curve is comparable to its control's.
            getattr(source, "set_heldout_epoch", source.set_epoch)(design.epoch)
            for ch in design.chunks:
                batch = source(list(ch.rows))
                corr: list[Any] = []
                if dv and _dv_empty(batch):
                    # every row of this (membership-uniform) chunk was refused at load: it scores
                    # nothing — zero in every sum, so each population's ratio is exact over the rows
                    # served — and is counted, never silently dropped
                    n_empty += 1
                    n_refused += len(ch.rows)
                    built.append((batch, corr))
                    continue
                # THE BATCH'S ROWS, NOT THE CHUNK'S. An A6 source serves only the rows the producer
                # did not refuse at load, so a chunk of 32 design rows can collate 31, and every
                # `t` must be sized to what was served (A6's first card pre-flight, 2026-11-10:
                # "t must be (B,) = (31,), got (32,)" while the evaluator was built). A refused row
                # scores nothing, as an all-refused chunk does, and is counted (`dv_refused_rows`).
                # Every other source serves the chunk whole: `len(ch.rows)`, as before.
                n_b = int(batch["target"].shape[0]) if dv else len(ch.rows)
                if dv:
                    n_refused += len(ch.rows) - n_b
                if arm == "scmd":
                    for tval in design.t_grid:
                        tv = torch.full((n_b,), float(tval))
                        corr.append(obj.draw(batch, t=tv))
                    # P17: one fully-masked corruption per chunk for the t = 1 pointer metrics.
                    # Appended LAST and never folded into `heldout_loss`, whose `m` draws are
                    # `corr[:len(design.t_grid)]`.
                    corr.append(obj.draw(batch, t=torch.ones(n_b)))
                built.append((batch, corr))
        finally:
            source.device = prev_device
            if prev_ds is not None:
                source.ds = prev_ds

        ev = cls(design=design, built=built, objective=obj, arm=arm, device=device,
                 autocast=str(getattr(run_spec, "autocast", "bf16")), spec=eval_spec,
                 build_wall_s=round(time.time() - t0, 2))
        if dv:
            ev.dv_empty_chunks = n_empty
            ev.dv_refused_rows = n_refused
        return ev

    # ── scoring ─────────────────────────────────────────────────────────────────────────────────
    def score(self, model: Any, *, step: int, ema: Any = None,
              with_per_chunk: bool = False) -> dict[str, Any]:
        """One checkpoint's held-out loss over every population. Leaves `model` as it found it."""
        import torch

        from scmd.eval.heldout import UNION, Scored, aggregate
        from scmd.model.heads import output_vocab

        sc = Scored(step=int(step))
        sc.ensure(len(self.design.chunks), self.design.m)
        ac_dtype = torch.bfloat16 if self.autocast.lower() == "bf16" else None
        dev_type = self.device.split(":")[0]
        ctx = (torch.autocast(device_type=dev_type, dtype=ac_dtype)
               if ac_dtype is not None and dev_type != "cpu" else contextlib.nullcontext())

        was_training = bool(getattr(model, "training", False))
        # PER CHUNK, never a running union total: a chunk is membership-uniform (`heldout.Chunk`),
        # so a per-population class loss is an EXACT sum over the chunks `design.chunks_in(pop)`
        # names, computed once per chunk and re-aggregated per population below.
        cls_by_chunk: list[dict[str, float]] = [{} for _ in self.built]
        ptr_by_chunk: list[dict[str, float]] = [{} for _ in self.built]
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
                        n_grid = len(self.design.t_grid)
                        for j, c in enumerate(corr[:n_grid]):
                            spos = self.objective.score_positions(model, dev_batch,
                                                                  corruption=self._to_device(c))
                            lt = self.objective.fold(spos)
                            sc.add(ci, j, loss_sum=float(lt.loss_sum), denom=float(lt.denom),
                                   n_masked=int(lt.n_masked))
                            _add_classes(cls_by_chunk[ci], spos)
                        for c in corr[n_grid:]:
                            spos = self.objective.score_positions(model, dev_batch,
                                                                  corruption=self._to_device(c))
                            # `V_out`, the first pointer id: a D7 core arm's core rows are
                            # vocabulary, and `vocab_size` would score them as pointers.
                            _add_ptr_t1(ptr_by_chunk[ci], spos, dev_batch["proof"],
                                        output_vocab(model.cfg))
                            if self.dv_empty_chunks is not None:
                                # A6: the pooled row split by the gold's DV block (R21)
                                _add_dv_ptr_t1(ptr_by_chunk[ci], spos, dev_batch)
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
                            for p in (UNION, *self.design.splits)},
        }
        if self.arm == "scmd":
            by_pop = {(p or "union"): _class_rows(*_sum_over(cls_by_chunk, ptr_by_chunk,
                                                              self.design.chunks_in(p)))
                      for p in (UNION, *self.design.splits)}
            # `classes` stays the UNION's (every reader before v6); `classes_by_population` is the
            # same rows per population, the union included under "union".
            out["classes"] = by_pop["union"]
            out["classes_by_population"] = by_pop
            out["eos_terminator"] = bool(getattr(self.objective, "eos_terminator", False))
        if with_per_chunk:
            # THE PER-CHUNK VECTOR, off by default. `rows()` never reads it and the in-loop path
            # never asks for it — one float per chunk is cheap, but a diagnostic that grows the
            # thing it logs is how a store gets a column nobody chose. `xcard_control.py` asks,
            # because the sd of a DIFFERENCE is not recoverable from two marginal aggregates, and
            # that is the whole quantity a cross-card control is trying to bound.
            out["per_chunk"] = {(p or "union"): sc.per_chunk(self.design.chunks_in(p))
                                for p in (UNION, *self.design.splits)}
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

        ORDER: `heldout_loss` (union) then `heldout_loss/<split>` for each split, so a reader
        scanning the log sees the headline before the breakdown; then the union's class and t = 1
        pointer rows under their bare names (every consumer before v6); then the same rows per
        split as `<metric>/<split>`, each with that population's `n_rows`. A class whose weight is
        zero in a population (no `<eos>` on a corpus without one; no pointer at t = 1 in a slice
        with none) emits NO row rather than a NaN — `EvalKey`'s grammar carries the split, so a
        v6 `[curriculum]` trigger reads `heldout_content_loss/<slice>` directly.
        """
        out: list[tuple[str, float, int]] = []
        pops = scored["populations"]
        for pop, agg in pops.items():
            name = METRIC if pop == "union" else f"{METRIC}/{pop}"
            loss = agg.get("loss")
            if loss is None:
                continue
            out.append((name, float(loss), int(agg.get("n_rows", 0))))
        by_pop = scored.get("classes_by_population") or (
            {"union": scored["classes"]} if scored.get("classes") else {})
        for pop, classes in by_pop.items():
            n = int(pops.get(pop, {}).get("n_rows", 0))
            for name, value in (classes or {}).items():
                if value is not None:
                    out.append((name if pop == "union" else f"{name}/{pop}", float(value), n))
        return out

    def as_dict(self) -> dict[str, Any]:
        out = {
            "enabled": True,
            "cadence_steps": self.spec.every_steps,
            "at_step_zero": self.spec.at_step_zero,
            "build_wall_s": self.build_wall_s,
            "n_chunks": len(self.built),
            "batches_on": "cpu",
            "design": self.design.as_dict(),
        }
        if self.dv_empty_chunks is not None:
            # A6 only: chunks every row of which the producer refused at load (scored as zeros)
            out["dv_empty_chunks"] = int(self.dv_empty_chunks)
        if self.dv_refused_rows is not None:
            # A6 only: design rows refused at load (in empty chunks or beside served rows), each
            # scored as nothing; a population's `n_rows` stays the design's
            out["dv_refused_rows"] = int(self.dv_refused_rows)
        return out


def _dv_empty(batch: Any) -> bool:
    from scmd.model.objective import DV_EMPTY

    return isinstance(batch, Mapping) and DV_EMPTY in batch


# ══ P17: the class split and the t = 1 pointer metrics ═══════════════════════════════════════════
def _add_classes(acc: dict[str, float], spos: Any) -> None:
    """Σ base_w·ce and Σ base_w per class, over the SAME positions `heldout_loss` scores."""
    from scmd.model.objective import CLASS_CONTENT, CLASS_EOS, CLASS_POINTER, CLASS_TAIL

    lw = (spos.losses.detach() * spos.base_weights.detach()).double()
    w = spos.base_weights.detach().double()
    for key, cls in (("content", (CLASS_CONTENT, CLASS_POINTER)), ("tail", (CLASS_TAIL,)),
                     ("ptr", (CLASS_POINTER,)), ("eos", (CLASS_EOS,)),
                     ("contentonly", (CLASS_CONTENT,))):
        sel = sum((spos.classes == c) for c in cls).bool()
        acc[f"{key}_m"] = acc.get(f"{key}_m", 0.0) + float(lw[sel].sum())
        acc[f"{key}_w"] = acc.get(f"{key}_w", 0.0) + float(w[sel].sum())


def _add_ptr_t1(acc: dict[str, float], spos: Any, proof: Any, vocab_size: int) -> None:
    """Pointer placement on a fully-masked canvas. Positions are in row-major mask order, and at
    t = 1 every position is masked, so position `i` belongs to example `i // Ly`."""
    import torch

    from scmd.model.objective import CLASS_POINTER

    ly = int(proof.shape[1])
    if int(spos.gold.numel()) != int(proof.numel()):
        return  # a t = 1 draw that left a position unmasked cannot be indexed this way
    ptr = spos.classes == CLASS_POINTER
    n = int(ptr.sum())
    if n == 0:
        return
    idx = torch.nonzero(ptr, as_tuple=True)[0]
    flat = spos.flat.detach()[idx].float()
    gold = spos.gold[idx]
    top1 = flat.argmax(-1) == gold
    slot = flat[:, vocab_size:].argmax(-1)
    slot_top1 = slot == (gold - vocab_size)
    ex = idx // ly
    y = proof.reshape(-1, ly)
    gold_slots = (y >= vocab_size)
    is_gold = torch.zeros_like(slot_top1)
    for k in range(int(slot.numel())):
        row = y[int(ex[k])]
        is_gold[k] = bool(((row == vocab_size + slot[k]) & gold_slots[int(ex[k])]).any())
    acc["n"] = acc.get("n", 0.0) + n
    acc["top1"] = acc.get("top1", 0.0) + float(top1.sum())
    acc["slot_top1"] = acc.get("slot_top1", 0.0) + float(slot_top1.sum())
    acc["isgold"] = acc.get("isgold", 0.0) + float(is_gold.sum())


def _add_dv_ptr_t1(acc: dict[str, float], spos: Any, batch: Mapping[str, Any]) -> None:
    """A6 (R21): `_add_ptr_t1`'s positions — CLASS_POINTER, a pointer at a declaration — split by the
    `DvLayout` block of the gold column: an ENTRY, or a statement/proof BINDER (`target` | `proof`).
    The hit is `_add_ptr_t1`'s `top1` (full-output argmax == gold), so `entry_top1 + binder_top1 ==
    top1` and `entry_n + binder_n == n` per chunk. The four keys are written even when zero: their
    presence is what marks a DV accumulator (`_class_rows`)."""
    from scmd.model.dv import DvLayout
    from scmd.model.objective import CLASS_POINTER

    if int(spos.gold.numel()) != int(batch["proof"].numel()):
        return  # `_add_ptr_t1`'s guard: a t = 1 draw that left a position unmasked
    lay = DvLayout(*batch["dv_layout"])
    gold = spos.gold
    ptr = spos.classes == CLASS_POINTER
    hit = spos.flat.detach().argmax(-1) == gold
    blk = lay.classes(gold)
    for key, sel in (("entry", ptr & blk["entry"]), ("binder", ptr & (blk["target"] | blk["proof"]))):
        acc[f"{key}_n"] = acc.get(f"{key}_n", 0.0) + float(sel.sum())
        acc[f"{key}_top1"] = acc.get(f"{key}_top1", 0.0) + float((hit & sel).sum())


def _sum_over(cls_by_chunk: Sequence[Mapping[str, float]], ptr_by_chunk: Sequence[Mapping[str, float]],
              chunks: Sequence[int]) -> tuple[dict[str, float], dict[str, float]]:
    """The accumulators of `chunks`, summed key by key — the per-population aggregate is the plain
    sum of per-chunk sums because every chunk is membership-uniform (`heldout.Chunk`)."""
    cls_acc: dict[str, float] = {}
    ptr_acc: dict[str, float] = {}
    for c in chunks:
        for k, v in cls_by_chunk[c].items():
            cls_acc[k] = cls_acc.get(k, 0.0) + float(v)
        for k, v in ptr_by_chunk[c].items():
            ptr_acc[k] = ptr_acc.get(k, 0.0) + float(v)
    return cls_acc, ptr_acc


def _class_rows(cls_acc: Mapping[str, float], ptr_acc: Mapping[str, float]) -> dict[str, Any]:
    def ratio(m: str, w: str) -> float | None:
        return cls_acc[m] / cls_acc[w] if cls_acc.get(w) else None

    n = ptr_acc.get("n", 0.0)
    out = {"heldout_content_loss": ratio("content_m", "content_w"),
           "heldout_tail_loss": ratio("tail_m", "tail_w"),
           "heldout_ptr_loss": ratio("ptr_m", "ptr_w"),
           "heldout_eos_loss": ratio("eos_m", "eos_w"),
           "heldout_contentonly_loss": ratio("contentonly_m", "contentonly_w"),
           "heldout_ptr_top1_t1": ptr_acc["top1"] / n if n else None,
           "heldout_ptr_slot_top1_t1": ptr_acc["slot_top1"] / n if n else None,
           "heldout_ptr_isgold_t1": ptr_acc["isgold"] / n if n else None}
    if "entry_n" in ptr_acc:
        # A6 only (`_add_dv_ptr_t1` wrote the keys): no key at all on a non-DV accumulator
        for key, name in zip(("entry", "binder"), DV_PTR_T1_METRICS):
            m = ptr_acc[f"{key}_n"]
            out[name] = ptr_acc[f"{key}_top1"] / m if m else None
    return out
