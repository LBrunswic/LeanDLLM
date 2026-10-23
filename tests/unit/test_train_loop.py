"""S11's loop — the four orderings, the accumulation rule, and a resume that crosses a real process.

WHAT IS BEING DEFENDED, AND WHY EACH TEST IS SHAPED THE WAY IT IS
────────────────────────────────────────────────────────────────
`[S11]`'s `do_not_proceed_if` names two failures, and both are failures that PASS the obvious test:

  * **`loss / accum_steps`** matches a single batch exactly when the micro-batches carry equal
    masked-token counts. So the accumulation tests here use 10 against 90, and one of them
    (`test_the_broken_implementation_passes_at_equal_counts`) runs the broken version at both counts
    to show the gate is measuring something the equal-count test cannot see. That test is the
    justification for the threshold, kept beside it.
  * **an in-process resume** re-instantiates objects inside an interpreter that still holds the RNG
    the first half advanced, so it agrees with the uninterrupted run for reasons that have nothing
    to do with the checkpoint. The bitwise test therefore runs three real subprocesses — 40 steps,
    against 20 + checkpoint + a NEW INTERPRETER + 20 — and the objective it trains under draws its
    masks from the global torch RNG on purpose, so an unrestored stream shows up as divergence
    rather than as a field nobody compared.

The comparison surface is the checkpoint itself: both runs finish by writing one, and the test
compares every tensor with `torch.equal`, plus `step`, the EMA shadow, the RNG hex, the dataloader
cursor and the LR out of the meta. That is `[S11]`'s exit criterion transcribed, and it has the
useful property that anything the checkpoint fails to carry cannot silently pass.

THE STEP COUNTS ARE CHECKED AGAINST THE CORPUS THAT SHIPS, NOT THE ONE §8.1 ASSUMED
──────────────────────────────────────────────────────────────────────────────────
`[S11.thresholds]` pre-registers 2,848 / 284,800 from **182,250** examples — §3.2's v1 source-regex
parse count. `corpus_v2` ships **192,836**. Both pairs are asserted below, the shipped figure is read
out of `reports/S8b-M2-dataset.json` rather than trusted to a constant, and the supersession is
disclosed rather than resolved by quietly using whichever number passes.
"""

from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path
from typing import Final

import pytest

torch = pytest.importorskip("torch")

import torch.nn.functional as F  # noqa: E402
from torch import nn  # noqa: E402

from scmd.model.scmd import build  # noqa: E402
from scmd.train import ckpt as C  # noqa: E402
from scmd.train import loop as L  # noqa: E402
from scmd.train.ema import Ema  # noqa: E402
from scmd.train.loop import (  # noqa: E402
    Accumulator,
    DataPositionDrift,
    EpochNotSet,
    IndexStream,
    LrSchedule,
    MicroLoss,
    TrainConfig,
    Trainer,
    TrainingDiverged,
    build_optimizer,
    clip_grads_,
    grad_global_norm,
    index_digest,
    param_groups,
    steps_per_epoch,
    t_bucket,
    total_steps,
)

REPO: Final[Path] = Path(__file__).resolve().parent.parent.parent
S8B_REPORT: Final[Path] = REPO / "reports" / "S8b-M2-dataset.json"


# ══ helpers ══════════════════════════════════════════════════════════════════════════════════════
def _tiny_cfg(**kw) -> TrainConfig:
    base = {"n_examples": 32, "micro_batch": 2, "accum_steps": 2, "epochs": 4, "seed": 3,
            "warmup_steps": 4, "peak_lr": 1e-3, "floor_lr": 1e-4, "ema_decay": 0.9}
    base.update(kw)
    return TrainConfig(**base)


def _linear() -> nn.Module:
    torch.manual_seed(0)
    return nn.Linear(6, 5, bias=False)


def _linear_loss(model: nn.Module, batch) -> MicroLoss:
    """Sum of squared outputs over `batch.n_masked` rows — a loss with a hand-checkable gradient."""
    x, n_masked = batch
    per_row = model(x).pow(2).sum(-1)[:n_masked]
    return MicroLoss.from_positions(per_row)


def test_a_step_reports_no_pointer_rate_rather_than_a_zero_one_when_nothing_counted_it():
    """`None`, not `0.0`, and the difference is R9's whole reading.

    `LossFn` is duck-typed — `_linear_loss` here supplies no pointer counts at all, which is a real
    case and not a hypothetical. `0.0` is R9's FIRED state ("pointer emission collapsed to ~0"), so
    defaulting to it would paint a firing risk row onto every step of a run that never measured the
    quantity. `loss_by_t` makes the same choice for the same reason and says so at `Accumulator`.
    """
    from scmd.train.loop import Accumulator

    acc = Accumulator()
    acc.add(MicroLoss.from_positions(torch.ones(5)), n_examples=5)
    assert acc.n_masked == 5, "the loss half was accumulated; only the pointer half was absent"
    assert acc.ptr_fracs() == (None, None)

    # And an objective that DID count, and counted none, reads 0.0 — the firing state, reported.
    counted = Accumulator()
    counted.add(MicroLoss(loss_sum=torch.zeros(()), denom=5.0, n_masked=5,
                          ptr_pred_n=0, ptr_gold_n=2), n_examples=5)
    assert counted.ptr_fracs() == (0.0, 0.4)

    # A mixed step divides by what it measured, not by the whole step: 1/5, never 1/10.
    mixed = Accumulator()
    mixed.add(MicroLoss(loss_sum=torch.zeros(()), denom=5.0, n_masked=5,
                        ptr_pred_n=1, ptr_gold_n=1), n_examples=5)
    mixed.add(MicroLoss.from_positions(torch.ones(5)), n_examples=5)
    assert mixed.n_masked == 10
    assert mixed.ptr_fracs() == (0.2, 0.2)


def test_a_tail_only_micro_batch_is_backwarded_and_added_but_an_all_tail_step_is_skipped():
    """`pad_norm = "content"` seen from the loop: a micro-batch with scored positions and a ZERO
    denominator passes `MicroLoss.check`, is not `_empty_micro`, contributes its gradient and adds
    0 to `Σ denom`; a step made only of them has no `1 / Σ denom` and is an `empty_step`."""
    from scmd.train.loop import _empty_micro

    tail_only = MicroLoss(loss_sum=torch.tensor(2.5), denom=0.0, n_masked=3)
    tail_only.check()
    assert not _empty_micro(tail_only)
    assert math.isnan(tail_only.mean)
    with pytest.raises(ValueError, match="denom must be positive"):
        MicroLoss(loss_sum=torch.zeros(()), denom=0.0, n_masked=0).check()
    with pytest.raises(ValueError, match="denom must be positive"):
        MicroLoss(loss_sum=torch.tensor(float("inf")), denom=0.0, n_masked=3).check()

    class _Loss:
        """Micro-batch 1 of each step is tail-only (denom 0, a real gradient); micro-batch 2 is
        ordinary. The step's gradient must be (g1 + g2) / denom2, not (g1 + g2) / (denom2 / 2)
        and not g2 / denom2."""

        def __init__(self, all_tail: bool) -> None:
            self.all_tail = all_tail
            self.calls = 0

        def __call__(self, model, batch):
            x, n = batch
            self.calls += 1
            per = model(x).pow(2).sum(-1)
            if self.all_tail or self.calls % 2 == 1:
                return MicroLoss(loss_sum=per.sum(), denom=0.0, n_masked=int(n))
            return MicroLoss.from_positions(per)

    cfg = _tiny_cfg(accum_steps=2, clip_norm=1e9)
    model = _linear()
    tr = Trainer(model=model, cfg=cfg, loss_fn=_Loss(all_tail=False), make_batch=_make_batch)
    before = [p.clone() for p in model.parameters()]
    out = tr.run_step()
    assert not out.skipped and out.micro_batches == 2
    assert out.n_masked == 4 and out.denom == 2.0, "only the ordinary micro-batch's Σw counts"
    assert all(not torch.equal(a, b) for a, b in zip(before, model.parameters()))
    # Hand-derived: both sums are backward-ed, so the step gradient is (∇S1 + ∇S2) / 2 where a
    # plain step over the same two micro-batches (same model init, same stream) is
    # (∇S1 + ∇S2) / 4 — the pre-clip norm must be EXACTLY twice the plain step's.
    plain = _trainer(cfg)
    ref = plain.run_step()
    assert ref.denom == 4.0
    assert out.grad_norm_preclip == pytest.approx(2.0 * ref.grad_norm_preclip, rel=1e-6)

    skipped = Trainer(model=_linear(), cfg=cfg, loss_fn=_Loss(all_tail=True), make_batch=_make_batch)
    params0 = [p.clone() for p in skipped.model.parameters()]
    out = skipped.run_step()
    assert out.skipped and out.reason == "no scored position in any micro-batch"
    assert skipped.step == 0 and skipped.ema.n_updates == 0
    assert all(torch.equal(a, b) for a, b in zip(params0, skipped.model.parameters()))


def _rows(n: int, *, seed: int = 0) -> torch.Tensor:
    return torch.randn(n, 6, generator=torch.Generator().manual_seed(seed))


def _flat_grad(model: nn.Module) -> torch.Tensor:
    return torch.cat([p.grad.reshape(-1) for p in model.parameters() if p.grad is not None])


def _rel_l2(got: torch.Tensor, want: torch.Tensor) -> float:
    return float(torch.linalg.vector_norm(got - want) / torch.linalg.vector_norm(want))


# ══ the LR closed form ═══════════════════════════════════════════════════════════════════════════
def _main_schedule(gates) -> LrSchedule:
    """§8.1's schedule at the PRE-REGISTERED horizon, so the gate's two values are what is asserted."""
    th = gates["S11"]["thresholds"]
    return LrSchedule(peak=th["lr_at_warmup_end"], floor=th["lr_floor"], warmup_steps=2000,
                      total_steps=th["total_steps"])


def test_lr_at_the_end_of_warmup_is_the_pre_registered_peak(gates):
    """`[S11].lr_at_warmup_end = 3e-4` at step 2,000 — §8.1's `warmup = 2,000 optimizer steps`."""
    sched = _main_schedule(gates)
    peak = gates["S11"]["thresholds"]["lr_at_warmup_end"]
    assert sched.lr(2000) == pytest.approx(peak, rel=1e-12)
    assert sched.lr(1999) == pytest.approx(peak, rel=1e-12), (
        "the last warm-up step and the first cosine step must agree, or the schedule has a "
        "discontinuity at exactly the point every run passes through")


def test_the_floor_is_reached_exactly_and_never_left(gates):
    """`[S11].lr_floor = 3e-5`. Past the end it STAYS there: an unclamped cosine turns back up, and
    a run that over-shoots its own `total_steps` would then start warming again."""
    th = gates["S11"]["thresholds"]
    sched = _main_schedule(gates)
    assert sched.lr(th["total_steps"]) == pytest.approx(th["lr_floor"], rel=1e-12)
    assert sched.lr(th["total_steps"] + 50_000) == pytest.approx(th["lr_floor"], rel=1e-12)


def test_the_warm_up_never_starts_at_zero(gates):
    """`step / warmup` gives `lr(0) = 0`: a no-op first step that still advances Adam's counter, so
    the bias correction spends the run correcting for a step that did nothing."""
    sched = _main_schedule(gates)
    assert sched.lr(0) > 0
    assert sched.lr(0) == pytest.approx(sched.peak / 2000, rel=1e-12)


def test_the_schedule_rises_then_falls_monotonically(gates):
    sched = _main_schedule(gates)
    warm = [sched.lr(s) for s in range(0, 2000, 97)]
    assert warm == sorted(warm)
    tail = [sched.lr(s) for s in range(2000, sched.total_steps, 4001)]
    assert tail == sorted(tail, reverse=True)


def test_a_warmup_longer_than_the_run_is_refused():
    with pytest.raises(ValueError, match="shorter than the run"):
        LrSchedule(peak=3e-4, floor=3e-5, warmup_steps=2000, total_steps=1000)


def test_the_lr_is_a_function_of_the_step_and_needs_no_state(tmp_path):
    """Ordering rule 4. There is no scheduler in the checkpoint because there is no scheduler."""
    cfg = _tiny_cfg()
    tr = _trainer(cfg)
    tr.fit(3)
    stem = tr.save(tmp_path)
    meta = json.loads(stem.with_suffix(".meta.json").read_text(encoding="utf-8"))
    assert "scheduler" not in json.dumps(meta).lower(), (
        "a scheduler in the checkpoint is a scheduler that can be restored wrong; the LR is `lr(step)`")
    assert meta["lr"] == pytest.approx(cfg.schedule().lr(3))


# ══ the step counts, and the supersession ════════════════════════════════════════════════════════
def test_the_pre_registered_step_counts_re_derive_from_182250(gates):
    """The RULE is what was pre-registered: `ceil(examples / 64)`, 100 epochs. Check it reproduces
    both published values before using it on a different corpus."""
    th = gates["S11"]["thresholds"]
    assert L.SPEC_EXAMPLES == 182_250
    assert steps_per_epoch(L.SPEC_EXAMPLES, L.EFFECTIVE_BATCH) == th["steps_per_epoch"] == 2848
    assert total_steps(L.SPEC_EXAMPLES) == th["total_steps"] == 284_800


def test_the_shipped_corpus_supersedes_both_keys(gates):
    """The DISCLOSED supersession: `corpus_v2` is 192,836, so 2,848 -> 3,014 and 284,800 -> 301,400.

    The shipped count is read out of the committed S8b report rather than trusted to the constant in
    `loop.py`, so the disclosure cannot rot into a comment that used to be true. `gates.toml` is
    deliberately NOT edited — the pre-registered pair stays as the record of what was predicted, and
    this test is the record of what it became.
    """
    report = json.loads(S8B_REPORT.read_text(encoding="utf-8"))
    figures = {m["key"]: m["measured"] for m in report["measurements"]}
    assert L.CORPUS_V2_EXAMPLES == figures["shard.n_examples"] == 192_836
    assert L.CORPUS_V2_ID == figures["shard.corpus_id"] == "9831f3a0501bc66a"

    assert L.STEPS_PER_EPOCH_V2 == steps_per_epoch(192_836, 64) == 3014
    assert L.TOTAL_STEPS_V2 == 301_400
    th = gates["S11"]["thresholds"]
    assert th["steps_per_epoch"] != L.STEPS_PER_EPOCH_V2, "the supersession must be real, not equal"
    assert th["total_steps"] != L.TOTAL_STEPS_V2


def test_steps_per_epoch_rounds_up_because_a_short_last_step_is_still_a_step():
    """`n // batch` would drop up to 63 examples an epoch, 6,300 over the run, chosen by nothing."""
    assert steps_per_epoch(64, 64) == 1
    assert steps_per_epoch(65, 64) == 2
    assert steps_per_epoch(127, 64) == 2
    with pytest.raises(ValueError):
        steps_per_epoch(0, 64)


def test_the_step_counts_depend_only_on_the_effective_batch():
    """P4 re-measures the micro-batch at the 5,248-token geometry; §8.1's 16x4 and §8.2's 32x2 are
    the same run, and the derivation has to say so."""
    assert _tiny_cfg(micro_batch=16, accum_steps=4).effective_batch == 64
    a = TrainConfig(n_examples=192_836, micro_batch=16, accum_steps=4)
    b = TrainConfig(n_examples=192_836, micro_batch=32, accum_steps=2)
    assert a.steps_per_epoch == b.steps_per_epoch == 3014
    assert a.total_steps == b.total_steps == 301_400


# ══ the epoch stream ═════════════════════════════════════════════════════════════════════════════
def test_indices_before_set_epoch_are_refused():
    """Ordering rule 1. The classic sampler bug is not a wrong order — it is the SAME order every
    epoch, which looks like a healthy run with a suspiciously good training loss."""
    stream = IndexStream(10)
    with pytest.raises(EpochNotSet):
        stream.take(4)
    with pytest.raises(EpochNotSet):
        _ = stream.epoch


def test_epoch_37_built_alone_equals_epoch_37_built_after_the_others():
    """§7.2's data-ceiling argument needs an epoch reproducible from its NUMBER, not from a replay."""
    alone = IndexStream(64, run_seed=5, epoch=37)
    walked = IndexStream(64, run_seed=5, epoch=0)
    for _ in range(37):
        walked.next_epoch()
    assert walked.epoch == 37
    assert walked.index_sha256 == alone.index_sha256


def test_consecutive_epochs_are_different_permutations():
    a = IndexStream(64, run_seed=5, epoch=0)
    b = IndexStream(64, run_seed=5, epoch=1)
    assert a.index_sha256 != b.index_sha256
    assert sorted(a.take(64)) == sorted(b.take(64)) == list(range(64))


def test_the_index_digest_hashes_order_and_not_only_membership():
    assert index_digest([0, 1, 2]) != index_digest([2, 1, 0])
    assert index_digest([0, 1, 2]) == index_digest([0, 1, 2])


def test_a_resume_whose_epoch_composition_moved_is_refused():
    """Without this check a resume restarts at example 41,000 of a DIFFERENTLY ORDERED epoch — which
    is worse than restarting the epoch, because it is undetectable."""
    pos = IndexStream(100, run_seed=1, epoch=2).position()
    with pytest.raises(DataPositionDrift, match="re-derives"):
        IndexStream(101, run_seed=1).load_position(pos)        # the corpus was rebuilt
    with pytest.raises(DataPositionDrift, match="re-derives"):
        IndexStream(100, run_seed=2).load_position(pos)        # the seed was edited


def test_the_cursor_survives_a_position_round_trip():
    a = IndexStream(64, run_seed=1, epoch=3)
    a.take(20)
    b = IndexStream(64, run_seed=1)
    b.load_position(a.position())
    assert b.cursor == 20 and b.epoch == 3
    assert b.take(10) == a.take(10)


def test_the_realised_step_count_per_epoch_equals_the_closed_form():
    """An optimizer step never straddles two epochs, so the loop's behaviour and `ceil(n/batch)` are
    the same number — including the short last step, which carries fewer micro-batches."""
    cfg = _tiny_cfg(n_examples=10, micro_batch=2, accum_steps=3, epochs=2, warmup_steps=1)
    assert cfg.steps_per_epoch == 2                             # ceil(10 / 6)
    tr = _trainer(cfg)
    outs = tr.fit(4)
    assert [o.epoch for o in outs] == [0, 0, 1, 1]
    assert [o.n_examples for o in outs] == [6, 4, 6, 4]
    assert [o.micro_batches for o in outs] == [3, 2, 3, 2]


# ══ the objective's contract ═════════════════════════════════════════════════════════════════════
def test_a_micro_batch_with_no_masked_position_is_refused():
    """Dividing by a zero denominator puts a NaN in the accumulated gradient; such a micro-batch
    must not be yielded at all."""
    with pytest.raises(ValueError, match="denom must be positive"):
        MicroLoss(loss_sum=torch.tensor(0.0), denom=0.0, n_masked=0).check()


def _empty_on(calls: set[int]):
    """A `make_batch` that scores NO position on the given call numbers (0-based) — the all-unmasked
    micro-batch X-071's block-AR rows produce at a 2-row micro-batch — and is `_make_batch` otherwise."""
    seen = [0]

    def make(indices):
        x, n = _make_batch(indices)
        k = seen[0]
        seen[0] += 1
        return x, (0 if k in calls else n)
    return make


def test_an_empty_micro_batch_is_dropped_from_the_backward_and_the_step_is_exact():
    """`Σ loss_sum / Σ denom` with a (0, 0) term is the same number without it, so the step's
    gradient is the non-empty micro-batches' alone; the empty one's examples still count. Before
    this, `ml.check()` raised mid-step (configs/micro-v5e-blockar.toml, tools/smoke/tree_micro.py)."""
    cfg = _tiny_cfg(accum_steps=3)
    tr = Trainer(model=_linear(), cfg=cfg, loss_fn=_linear_loss, make_batch=_empty_on({1}))
    out = tr.run_step()
    assert not out.skipped and out.micro_batches == 3 and out.n_examples == 6
    model2 = _linear()
    stream = IndexStream(cfg.n_examples, run_seed=cfg.seed, epoch=0)
    denom = 0.0
    for k in range(3):
        idx = stream.take(cfg.micro_batch)
        if k == 1:
            continue
        ml = _linear_loss(model2, _make_batch(idx))
        ml.loss_sum.backward()
        denom += ml.denom
    assert out.denom == denom and out.n_masked == 4
    with torch.no_grad():
        for p in model2.parameters():
            p.grad.mul_(1.0 / denom)
    assert out.grad_norm_preclip == pytest.approx(grad_global_norm(model2.parameters()), rel=1e-6)


def test_a_step_whose_micro_batches_are_all_empty_is_skipped_not_divided_by_zero():
    tr = Trainer(model=_linear(), cfg=_tiny_cfg(), loss_fn=_linear_loss, make_batch=_empty_on({0, 1}))
    before = [p.detach().clone() for p in tr.model.parameters()]
    out = tr.run_step()
    assert out.skipped and out.reason == "no scored position in any micro-batch"
    assert tr.step == 0 and tr.n_skipped == 1
    assert all(torch.equal(a, b) for a, b in zip(before, tr.model.parameters()))
    assert not tr.run_step().skipped                     # the next step trains


def test_a_non_scalar_loss_is_refused():
    with pytest.raises(ValueError, match="0-dim"):
        MicroLoss(loss_sum=torch.zeros(3), denom=1.0, n_masked=3).check()


@pytest.mark.parametrize("t,want", [(0.0, 0), (0.0999, 0), (0.1, 1), (0.55, 5), (0.999, 9),
                                    (1.0, 9)])
def test_t_bucket_edges(t, want):
    """Bucket 0 is `t < 0.1`, where `1/t` weights hardest and R8 is read."""
    assert t_bucket(t) == want


def test_an_unsampled_t_bucket_is_none_and_never_zero():
    """A `0.0` there paints a LOW loss into the bucket R8 is read from. `metrics.StepRow` stores it
    as SQL NULL for the same reason."""
    losses = torch.tensor([1.0, 2.0])
    ml = MicroLoss.from_positions(losses, t=torch.tensor([0.05, 0.05]))
    acc = Accumulator()
    acc.add(ml, n_examples=2)
    by_t = acc.loss_by_t()
    assert by_t[0] == pytest.approx(1.5)
    assert all(v is None for v in by_t[1:])


# ══ the accumulation rule — the gate ═════════════════════════════════════════════════════════════
def _accumulate(model: nn.Module, splits: list[int], *, broken: bool) -> torch.Tensor:
    """Gradient of the whole batch, accumulated over micro-batches with the given masked counts.

    `broken` is `loss / accum_steps` — the mean-of-means implementation the gate exists to exclude.
    """
    model.zero_grad(set_to_none=True)
    denom = 0.0
    for i, n_masked in enumerate(splits):
        ml = _linear_loss(model, (_rows(n_masked, seed=i), n_masked))
        (ml.loss_sum / (ml.denom * len(splits)) if broken else ml.loss_sum).backward()
        denom += ml.denom
    grad = _flat_grad(model)
    return grad if broken else grad / denom


def _one_batch(model: nn.Module, splits: list[int]) -> torch.Tensor:
    """The same examples in ONE batch — the reference the accumulation must reproduce."""
    model.zero_grad(set_to_none=True)
    rows = torch.cat([_rows(n, seed=i) for i, n in enumerate(splits)])
    ml = _linear_loss(model, (rows, rows.shape[0]))
    (ml.loss_sum / ml.denom).backward()
    return _flat_grad(model)


def test_accumulation_with_unequal_masked_counts_matches_one_batch(gates):
    """`[S11].accum_rel_l2_max_fp32` at the counts the gate names: 10 against 90."""
    tol = gates["S11"]["thresholds"]["accum_rel_l2_max_fp32"]
    model = _linear()
    got = _rel_l2(_accumulate(model, [10, 90], broken=False), _one_batch(model, [10, 90]))
    assert got <= tol, f"accumulated gradient differs by {got:.3e} > {tol}"


def test_the_broken_implementation_passes_at_equal_counts_and_fails_at_10_vs_90(gates):
    """The justification for the threshold, kept beside it.

    `loss / accum_steps` is a MEAN OF MEANS: exact when the micro-batches carry equal denominators
    and off by O(1) when they do not. An equal-count test is therefore worse than no test — it is
    green. Under §6's `1/t` weighting the same defect silently reweights the corpus toward whichever
    micro-batches drew large `t`.
    """
    tol = gates["S11"]["thresholds"]["accum_rel_l2_max_fp32"]
    model = _linear()
    equal = _rel_l2(_accumulate(model, [50, 50], broken=True), _one_batch(model, [50, 50]))
    unequal = _rel_l2(_accumulate(model, [10, 90], broken=True), _one_batch(model, [10, 90]))
    assert equal <= tol, "the broken version is expected to be exact at equal counts"
    assert unequal > 100 * tol, (
        f"the broken version measured {unequal:.3e} at 10 vs 90; if this is now small, the gate has "
        "stopped discriminating and needs re-deriving rather than the assertion relaxing")


@pytest.mark.cpu_int
def test_accumulation_at_the_gate_with_the_real_model(gates):
    """The same gate against `scmd.model.Scmd` and a `1/t`-weighted masked cross-entropy.

    One batch of 64 examples, 100 masked positions, split 10 / 90 across two micro-batches of 32 —
    `[S11]`'s wording, at the architecture it will run on. The tiny-linear version above isolates
    the arithmetic; this one says the arithmetic survives contact with a model whose gradient flows
    through an encoder, a pointer head and a tied output projection.
    """
    tol = gates["S11"]["thresholds"]["accum_rel_l2_max_fp32"]
    torch.manual_seed(0)
    model = build("perm")
    batch = _model_batch(model, tuple(range(64)))
    mask = torch.zeros(64, model.cfg.ly, dtype=torch.bool)
    mask[:32].reshape(-1)[:10] = True                            # 10 masked in the first half
    mask[32:].reshape(-1)[:90] = True                            # 90 in the second
    assert int(mask[:32].sum()) == 10 and int(mask[32:].sum()) == 90

    def grads(slices: list[slice]) -> torch.Tensor:
        model.zero_grad(set_to_none=True)
        denom = 0.0
        for sl in slices:
            ml = _model_loss(model, {k: v[sl] for k, v in batch.items()}, mask[sl])
            ml.loss_sum.backward()
            denom += ml.denom
        return _flat_grad(model) / denom

    accumulated = grads([slice(0, 32), slice(32, 64)])
    one_batch = grads([slice(0, 64)])
    got = _rel_l2(accumulated, one_batch)
    assert got <= tol, f"accumulated gradient differs by {got:.3e} > {tol}"


# ══ clipping ═════════════════════════════════════════════════════════════════════════════════════
def _with_grads(scale: float) -> nn.Module:
    model = _linear()
    model.weight.grad = torch.full_like(model.weight, scale)
    return model


def test_clip_is_exact_above_the_threshold():
    """The scale is `max_norm / preclip` with no epsilon, so the resulting norm IS `max_norm` —
    which is also what `metrics.StepRow`'s `postclip == min(preclip, clip)` check needs."""
    model = _with_grads(1.0)
    before = grad_global_norm(model.parameters())
    res = clip_grads_(model.parameters(), 1.0)
    assert res.clipped and res.preclip == pytest.approx(before)
    assert res.postclip == 1.0
    assert grad_global_norm(model.parameters()) == pytest.approx(1.0, rel=1e-6)
    assert res.postclip == pytest.approx(min(res.preclip, 1.0))


def test_clip_below_the_threshold_is_a_bitwise_no_op():
    """SKIPPED, not multiplied by 1.0: `torch.equal` then holds by construction rather than by an
    appeal to a floating-point identity, and 145M parameters are not walked at the ~99% of steps
    that do not clip."""
    model = _with_grads(1e-3)
    before = model.weight.grad.clone()
    res = clip_grads_(model.parameters(), 1.0)
    assert not res.clipped
    assert res.preclip == res.postclip
    assert torch.equal(model.weight.grad, before)


def test_a_non_finite_gradient_norm_does_not_clip():
    model = _with_grads(1.0)
    model.weight.grad[0, 0] = float("inf")
    res = clip_grads_(model.parameters(), 1.0)
    assert not res.clipped and math.isinf(res.preclip)


def test_the_clip_sees_the_accumulated_gradient_not_a_micro_batch(monkeypatch):
    """Ordering rule 2. Clipping a micro-batch clips a quantity that is not the update."""
    cfg = _tiny_cfg(micro_batch=2, accum_steps=4, clip_norm=1e9)
    tr = _trainer(cfg)
    out = tr.run_step()
    assert out.micro_batches == 4

    # The same four micro-batches accumulated by hand, normalised once, and measured.
    model2 = _linear()
    model2.load_state_dict(_linear().state_dict())
    stream = IndexStream(cfg.n_examples, run_seed=cfg.seed, epoch=0)
    denom = 0.0
    for _ in range(4):
        idx = stream.take(cfg.micro_batch)
        ml = _linear_loss(model2, _make_batch(idx))
        ml.loss_sum.backward()
        denom += ml.denom
    with torch.no_grad():
        for p in model2.parameters():
            p.grad.mul_(1.0 / denom)
    assert out.grad_norm_preclip == pytest.approx(grad_global_norm(model2.parameters()), rel=1e-6)


# ══ the loop's orderings ═════════════════════════════════════════════════════════════════════════
def _make_batch(indices):
    """A batch that is a pure function of the indices, so a wrong cursor is a wrong loss."""
    n = len(indices)
    g = torch.Generator().manual_seed(1000 + sum(i * i for i in indices))
    return torch.randn(n, 6, generator=g), n


def _trainer(cfg: TrainConfig, **kw) -> Trainer:
    return Trainer(model=_linear(), cfg=cfg, loss_fn=_linear_loss, make_batch=_make_batch, **kw)


def test_the_ema_advances_once_per_optimizer_step_not_per_micro_batch():
    """Ordering rule 3. At `accum = 4` a per-micro-batch EMA runs 4x fast, shortening its horizon
    from 1,000 steps to 250 with nothing anywhere looking wrong."""
    tr = _trainer(_tiny_cfg(accum_steps=4))
    tr.fit(3)
    assert tr.step == 3
    assert tr.ema.n_updates == 3


def test_a_restored_ema_counter_would_trip_the_loops_own_step_invariant():
    """The guard above has a second edge, and a measurement pass walked straight into it.

    `Trainer.resume` restores the EMA shadow and `self.step` TOGETHER, which is what keeps
    `n_updates == step` true across a real resume. Anything that calls `ckpt.restore` directly —
    `tools/measure/lr_branches.py` branches from a frozen checkpoint and builds a fresh `Trainer`
    per replica — gets the shadow's 131,900 updates against a trainer at step 0, and the assertion
    fires on the FIRST optimizer step. Tested here rather than in the tool because the failure is
    a property of this loop, and because the tool's own tests are deliberately torch-free.

    The fix is to reset the counter and keep the tensors: `n_updates` is a consistency check, not
    a term in the average — `Ema.update` reads only `decay` — so the restored history is intact."""
    model = _linear()
    cfg = _tiny_cfg(accum_steps=1)
    ema = Ema(model, decay=cfg.ema_decay)
    ema.n_updates = 131900                      # exactly what `ckpt.restore` sets from the meta
    tr = Trainer(model=model, cfg=cfg, loss_fn=_linear_loss, make_batch=_make_batch, ema=ema)
    assert tr.step == 0
    with pytest.raises(RuntimeError, match="EMA has 131901 updates at step 1"):
        tr.run_step()

    model2 = _linear()
    ema2 = Ema(model2, decay=cfg.ema_decay)
    ema2.n_updates = 0                          # the shadow is whatever was loaded; the count is not
    tr2 = Trainer(model=model2, cfg=cfg, loss_fn=_linear_loss, make_batch=_make_batch, ema=ema2)
    tr2.run_step()
    assert (tr2.step, ema2.n_updates) == (1, 1)


def test_a_non_finite_loss_aborts_the_step_without_updating():
    """`[S12]`'s criterion, implemented here: no parameters, no moments, no EMA, no step counter.

    A NaN that reaches `opt.step()` propagates into Adam's second moment and poisons every
    subsequent step, so the run would not recover even once the offending batch was past.
    """
    cfg = _tiny_cfg()
    tr = _trainer(cfg)
    tr.fit(1)
    before = [p.detach().clone() for p in tr.model.parameters()]
    ema_before = {k: v.clone() for k, v in tr.ema.shadow.items()}

    def poisoned(model, batch):
        ml = _linear_loss(model, batch)
        return MicroLoss(loss_sum=ml.loss_sum * float("nan"), denom=ml.denom,
                         n_masked=ml.n_masked)

    tr.loss_fn = poisoned
    out = tr.run_step()
    assert out.skipped and "non-finite" in out.reason
    assert tr.step == 1 and tr.ema.n_updates == 1 and tr.n_skipped == 1
    for p, was in zip(tr.model.parameters(), before):
        assert torch.equal(p.detach(), was)
        assert p.grad is None, "the poisoned gradients must be dropped, not carried into the next step"
    for k, v in tr.ema.shadow.items():
        assert torch.equal(v, ema_before[k])


def test_a_run_of_non_finite_steps_raises_rather_than_spinning():
    tr = _trainer(_tiny_cfg(max_nonfinite_streak=3))
    tr.loss_fn = lambda model, batch: MicroLoss(loss_sum=torch.tensor(float("nan")), denom=1.0,
                                                n_masked=1)
    with pytest.raises(TrainingDiverged, match="consecutive non-finite"):
        tr.fit(10)


def test_the_cursor_is_not_rewound_by_a_skipped_step():
    """Re-feeding the batch that just produced a NaN produces the same NaN forever."""
    tr = _trainer(_tiny_cfg())
    tr.loss_fn = lambda model, batch: MicroLoss(loss_sum=torch.tensor(float("inf")), denom=1.0,
                                                n_masked=1)
    tr.run_step()
    assert tr.stream.cursor == tr.cfg.micro_batch


# ══ §8.1's optimizer, and its recorded deviation ═════════════════════════════════════════════════
def test_weight_decay_excludes_norms_biases_and_embeddings():
    """§8.1 says `wd = 0.1` and says nothing about WHICH parameters — the omission the plan pins.

    Membership is decided by module type and tensor rank, never by name: a substring list would miss
    `pos_dec.weight` (an embedding whose name says neither `norm` nor `bias`) and catch a weight
    matrix whose name happens to contain one.
    """
    model = build("perm")
    groups = {g["scmd_group"]: {id(p) for p in g["params"]}
              for g in param_groups(model, weight_decay=0.1)}
    named = dict(model.named_parameters())

    for name, p in named.items():
        if p.dim() < 2:
            assert id(p) in groups["no_decay"], f"{name} is rank {p.dim()} and must not be decayed"
    for mod_name, mod in model.named_modules():
        if isinstance(mod, (nn.Embedding, nn.LayerNorm)):
            for p in mod.parameters(recurse=False):
                assert id(p) in groups["no_decay"], f"{mod_name} is a {type(mod).__name__}"

    # The consequence worth stating: the vocab head is TIED to the token embedding, so excluding
    # embeddings leaves the output projection undecayed too. That is a choice, not an oversight.
    assert id(named["encoder.emb.weight"]) in groups["no_decay"]
    assert groups["decay"], "the decay group must not be empty — every matrix would be exempt"


def test_the_optimizer_is_adamw_with_8_1s_betas_and_eps():
    cfg = _tiny_cfg()
    opt = build_optimizer(_linear(), cfg, fused=False)
    assert isinstance(opt, torch.optim.AdamW)
    assert opt.param_groups[0]["betas"] == (0.9, 0.95)
    assert opt.param_groups[0]["eps"] == 1e-8


# ══ resume ═══════════════════════════════════════════════════════════════════════════════════════
def test_a_config_drift_resume_is_a_hard_error_with_a_diff(tmp_path):
    """`[S11]`'s last exit criterion. A warning in a log nobody reads is how one loss curve comes to
    describe two experiments."""
    cfg = _tiny_cfg(micro_batch=2)
    tr = _trainer(cfg)
    tr.fit(2)
    stem = tr.save(tmp_path)

    drifted = _trainer(_tiny_cfg(micro_batch=4))
    with pytest.raises(C.ConfigDrift) as exc:
        drifted.resume(stem)
    assert "micro_batch: 2 -> 4" in str(exc.value)
    assert "derived.effective_batch: 4 -> 8" in str(exc.value), (
        "the derived counts are in the config on purpose: a change to the derivation must show as "
        "drift too")
    assert drifted.step == 0, "a refused resume must leave the trainer untouched, not half-loaded"


def test_an_in_process_resume_restores_step_cursor_ema_and_lr(tmp_path):
    """The cheap half of the resume criterion. The expensive half — a real process boundary — is
    `test_resume_is_bitwise_across_a_new_process`, and it exists because THIS test passes even when
    the RNG is not restored at all."""
    cfg = _tiny_cfg()
    tr = _trainer(cfg)
    tr.fit(5)
    stem = tr.save(tmp_path)
    want = tr.state_summary()

    fresh = _trainer(cfg)
    meta = fresh.resume(stem)
    assert meta.step == 5
    assert fresh.state_summary() == want
    assert fresh.lr == pytest.approx(cfg.schedule().lr(5))


# ══ branching (V6 generation 1, `--branch-from`) ═════════════════════════════════════════════════
#: `_tiny_cfg` is 32 examples / effective batch 4 / 4 epochs = 32 steps. The trunk holds its peak
#: until step 24 (`decay_frac = 0.25`); the branch leaves it at S = 16 and cools over D = 8.
_BRANCH_S, _BRANCH_D = 16, 8


def _trunk_cfg(**kw) -> TrainConfig:
    return _tiny_cfg(schedule_shape="wsd", decay_frac=0.25, **kw)


def _branch_cfg(**kw) -> TrainConfig:
    return _tiny_cfg(cooldown_beta2=0.99, **L.cooldown_recipe(_BRANCH_S, _BRANCH_D), **kw)


def _same_state(a: Trainer, b: Trainer) -> None:
    """`torch.equal` over parameters, EMA shadow and optimizer moments; `==` over the scalars."""
    for x, y in zip(a.model.parameters(), b.model.parameters(), strict=True):
        assert torch.equal(x, y)
    for (ka, x), (kb, y) in zip(sorted(a.ema.tensors().items()), sorted(b.ema.tensors().items()),
                                strict=True):
        assert ka == kb and torch.equal(x, y)
    sa, sb = a.opt.state_dict()["state"], b.opt.state_dict()["state"]
    assert sa.keys() == sb.keys()
    for i in sa:
        for key in sa[i]:
            x, y = sa[i][key], sb[i][key]
            assert torch.equal(x, y) if isinstance(x, torch.Tensor) else x == y, (i, key)
    assert [g["betas"] for g in a.opt.param_groups] == [g["betas"] for g in b.opt.param_groups]
    assert a.state_summary() == b.state_summary()


def test_a_branch_at_s_from_a_wsd_trunk_equals_a_straight_run_of_the_branch_config(tmp_path):
    """The property that makes one trunk serve many cooldowns: trunk 0→S, then the branch config
    S→S+D from the trunk's checkpoint, is BITWISE the branch config run 0→S+D in one process. The
    branch's decay (and its `cooldown_beta2` switch) starts exactly at S, so up to S the two
    configs are the same schedule, and `require_lr_prefix` is what says so before anything loads."""
    trunk = _trainer(_trunk_cfg())
    trunk.fit(_BRANCH_S)
    assert trunk.schedule.decay_start == 24 > _BRANCH_S
    stem = trunk.save(tmp_path / "trunk", run_id="trunk")
    assert C.read_meta(stem).lineage is None

    branch = _trainer(_branch_cfg())
    assert branch.schedule.decay_start == _BRANCH_S
    meta = branch.branch(stem)
    assert meta.step == _BRANCH_S and branch.step == _BRANCH_S
    assert branch.lineage["parent_run_id"] == "trunk"
    assert branch.lineage["parent_step"] == _BRANCH_S
    assert branch.lineage["parent_pt_sha256"] == meta.pt_sha256
    assert branch.lineage["parent_config_hash"] == meta.config_hash == trunk.cfg.config_hash()
    assert branch.lineage["parent_lineage"] is None
    moved = {ln.strip().split(":")[0] for ln in branch.lineage["diff"]}
    assert moved == {"decay_frac", "schedule_total_steps", "derived.schedule_steps",
                     "cooldown_beta2"}, "both are WSD, so the shape itself did not move"
    branch.fit(_BRANCH_D)
    assert branch.step == _BRANCH_S + _BRANCH_D
    assert branch.opt.param_groups[0]["betas"][1] == 0.99, "the cooldown beta2 switched at S"

    straight = _trainer(_branch_cfg())
    straight.fit(_BRANCH_S + _BRANCH_D)
    assert straight.lineage is None
    _same_state(straight, branch)

    # The branch's own checkpoint carries the lineage; a resume of it keeps carrying it, and a
    # branch OF the branch chains it rather than overwriting it.
    stem2 = branch.save(tmp_path / "branch", run_id="trunk-cd16")
    assert C.read_meta(stem2).lineage == branch.lineage
    again = _trainer(_branch_cfg())
    again.resume(stem2)
    assert again.lineage == branch.lineage
    chained = _trainer(_tiny_cfg(cooldown_beta2=0.99,
                                 **L.cooldown_recipe(_BRANCH_S + _BRANCH_D, 4)))
    with pytest.raises(C.NotBranchable, match="before the branch point|lr\\("):
        chained.branch(stem2)   # the branch's schedule decays from 16; a chain at 24 cannot hold peak


def test_a_branch_that_moves_anything_but_the_schedule_tail_is_refused_untouched(tmp_path):
    trunk = _trainer(_trunk_cfg())
    trunk.fit(_BRANCH_S)
    stem = trunk.save(tmp_path / "trunk", run_id="trunk")
    for bad in (_branch_cfg(peak_lr=2e-3), _branch_cfg(seed=4), _branch_cfg(micro_batch=4)):
        tr = _trainer(bad)
        before = [p.clone() for p in tr.model.parameters()]
        with pytest.raises(C.NotBranchable, match="may not move"):
            tr.branch(stem)
        assert tr.step == 0 and tr.lineage is None
        assert all(torch.equal(a, b) for a, b in zip(before, tr.model.parameters()))
    # A cosine trunk: branchable in nothing but its warmup, and the refusal says why.
    cosine = _trainer(_tiny_cfg())
    cosine.fit(_BRANCH_S)
    cstem = cosine.save(tmp_path / "cosine", run_id="cosine")
    tr = _trainer(_branch_cfg())
    with pytest.raises(C.NotBranchable, match="cosine trunk cannot be branched"):
        tr.branch(cstem)
    assert tr.step == 0


def test_a_branch_is_bitwise_across_a_new_process(tmp_path):
    """The same identity with a real process boundary — the half an in-process test cannot see
    (the objective in `_BRANCH_SCRIPT` draws its masks from the GLOBAL torch RNG on purpose).
    Trunk 0→16 in one interpreter; branch 16→24 from that checkpoint in a second; the branch
    config 0→24 straight in a third. Compared on the checkpoints, field by field."""
    script = tmp_path / "run_branch.py"
    script.write_text(_BRANCH_SCRIPT, encoding="utf-8")
    trunk, branch, straight = tmp_path / "trunk", tmp_path / "branch", tmp_path / "straight"
    env = {**os.environ, "PYTHONPATH": str(REPO), "CUBLAS_WORKSPACE_CONFIG": ":4096:8"}

    def run(out: Path, steps: int, *extra: str) -> None:
        argv = [sys.executable, str(script), "--out", str(out), "--steps", str(steps), *extra]
        proc = subprocess.run(argv, cwd=str(REPO), env=env, capture_output=True, text=True,
                              timeout=1800)
        assert proc.returncode == 0, f"{argv}\n{proc.stdout[-3000:]}\n{proc.stderr[-3000:]}"

    run(trunk, _BRANCH_S, "--shape", "wsd", "--decay-frac", "0.25")
    recipe = L.cooldown_recipe(_BRANCH_S, _BRANCH_D)
    branch_args = ("--shape", "wsd", "--decay-frac", repr(recipe["decay_frac"]),
                   "--schedule-total-steps", str(recipe["schedule_total_steps"]),
                   "--cooldown-beta2", "0.99")
    run(branch, _BRANCH_D, *branch_args, "--branch-from", str(C.stem_for(trunk, _BRANCH_S)))
    run(straight, _BRANCH_S + _BRANCH_D, *branch_args)

    _assert_bitwise(C.stem_for(straight, _BRANCH_S + _BRANCH_D),
                    C.stem_for(branch, _BRANCH_S + _BRANCH_D))
    lineage = C.read_meta(C.stem_for(branch, _BRANCH_S + _BRANCH_D)).lineage
    assert lineage["parent_run_id"] == "s11-resume-probe" and lineage["parent_step"] == _BRANCH_S
    assert C.read_meta(C.stem_for(straight, _BRANCH_S + _BRANCH_D)).lineage is None


# ══ the real thing: a new interpreter ════════════════════════════════════════════════════════════
def _run(script: Path, out: Path, steps: int, *, device: str = "cpu", resume: str = "",
         tier: str = "perm", phased: str = "") -> None:
    env = {**os.environ, "PYTHONPATH": str(REPO), "CUBLAS_WORKSPACE_CONFIG": ":4096:8"}
    argv = [sys.executable, str(script), "--out", str(out), "--steps", str(steps),
            "--device", device, "--tier", tier]
    if resume:
        argv += ["--resume", resume]
    if phased:
        argv += ["--phased", phased]
    proc = subprocess.run(argv, cwd=str(REPO), env=env, capture_output=True, text=True, timeout=1800)
    assert proc.returncode == 0, f"{argv}\n{proc.stdout[-3000:]}\n{proc.stderr[-3000:]}"


def test_family_filtered_resume_is_bitwise_across_a_new_process(tmp_path):
    """V6 `data.train_families` (X-080): the stream iterates 43 of the config's 64 rows — one pass
    is 11 steps, so the step-20 resume lands inside the second pass — and 40 straight steps equal
    20 + checkpoint + A NEW INTERPRETER + 20, the filter recorded in the checkpoint's config."""
    script = tmp_path / "run_loop.py"
    script.write_text(_LOOP_SCRIPT, encoding="utf-8")
    straight, split = tmp_path / "straight", tmp_path / "split"

    _run(script, straight, 40, phased="filtered")
    _run(script, split, 20, phased="filtered")
    _run(script, split, 20, phased="filtered", resume=str(C.stem_for(split, 20)))

    _assert_bitwise(C.stem_for(straight, 40), C.stem_for(split, 40))
    meta = C.load(C.stem_for(split, 20)).meta
    assert meta.data_position.epoch == 1 and 0 < meta.data_position.cursor < 43
    assert meta.config_resolved["train_families"] == {"families": ["init"], "n_rows": 43}
    assert meta.config_resolved["n_examples"] == 64, "n_examples stays the full count"


def _assert_bitwise(a: Path, b: Path) -> None:
    """`[S11]`'s exit criterion, field by field. `torch.equal`, never `allclose`.

    The checkpoint is the comparison surface because anything it fails to carry cannot silently pass
    here — a resume that dropped the EMA or the cursor would show up as a missing key, not as an
    agreement.
    """
    left, right = C.load(a), C.load(b)
    assert set(left.tensors) == set(right.tensors)
    differing = [k for k, v in left.tensors.items() if not torch.equal(v, right.tensors[k])]
    assert not differing, (
        f"{len(differing)} of {len(left.tensors)} tensors differ, first {differing[:6]}. A resumed "
        "run that is CLOSE is a run that will diverge over the remaining 300,000 steps.")

    lm, rm = left.meta, right.meta
    assert (lm.step, rm.step) == (40, 40) or lm.step == rm.step
    assert lm.lr == rm.lr, "the LR is a closed form of the step; a difference means the step moved"
    assert lm.ema_n_updates == rm.ema_n_updates
    assert lm.data_position.as_dict() == rm.data_position.as_dict(), "dataloader cursor / epoch index"
    assert lm.rng.torch_cpu == rm.rng.torch_cpu, (
        "the torch RNG stream diverged: the resumed run drew different masks, which is exactly the "
        "failure an in-process resume cannot see")
    assert lm.rng.python == rm.rng.python
    assert lm.rng.torch_cuda == rm.rng.torch_cuda
    assert lm.opt_scalars == rm.opt_scalars


@pytest.mark.cpu_int
class _PrivateGenLoss:
    """`_linear_loss` with per-row weights drawn from a PRIVATE generator — `MdlmObjective`'s shape
    (`self.generator`), which no global RNG snapshot can see (CF-18)."""

    def __init__(self, seed: int = 7) -> None:
        self.generator = torch.Generator().manual_seed(seed)

    def __call__(self, model, batch):
        x, n = batch
        w = torch.rand(n, generator=self.generator) + 0.1
        return MicroLoss.from_positions(model(x).pow(2).sum(-1), weights=w)


def test_the_objective_s_private_generator_survives_a_checkpoint(tmp_path):
    """CF-18, measured by the Step 6 smoke on `configs/micro-v5e-blockar.toml`: the flat objective
    draws its masks from `MdlmObjective.generator`, which `RngSnapshot.capture` cannot see, so a
    resume re-drew the masks from the seed. `Trainer.save` now stores it and `resume` restores it:
    3 + checkpoint + a FRESH objective + 3 equals 6 uninterrupted, bitwise. The negative control is a
    checkpoint without the field (every pre-fix checkpoint): it loads, says so, and diverges."""
    import dataclasses

    from scmd.model.objective import MdlmObjective

    assert isinstance(MdlmObjective(seed=0).generator, torch.Generator)   # the shape this relies on
    cfg = _tiny_cfg()
    straight = Trainer(model=_linear(), cfg=cfg, loss_fn=_PrivateGenLoss(), make_batch=_make_batch)
    straight.fit(3)
    stem = straight.save(tmp_path / "ck")
    assert C.load(stem).meta.rng.objective is not None
    straight.fit(3)

    resumed = Trainer(model=_linear(), cfg=cfg, loss_fn=_PrivateGenLoss(), make_batch=_make_batch)
    resumed.resume(stem)
    assert resumed.objective_rng_restored is True
    resumed.fit(3)
    assert all(torch.equal(a, b) for a, b in zip(straight.model.parameters(), resumed.model.parameters()))

    old = C.load(stem)                                  # a pre-fix checkpoint has no `objective`
    meta = json.loads(C._paths(stem)[1].read_text())
    meta["rng"].pop("objective")
    assert C.CheckpointMeta.from_dict(meta).rng.objective is None
    stale = Trainer(model=_linear(), cfg=cfg, loss_fn=_PrivateGenLoss(), make_batch=_make_batch)
    stale.resume(stem)
    assert stale._objective_generator() is not None
    assert old.meta.rng.restore_objective(None) is None
    assert dataclasses.replace(old.meta.rng, objective=None).restore_objective(
        stale.loss_fn.generator) is False
    stale.loss_fn.generator.manual_seed(7)               # what a pre-fix resume did: the seed
    stale.fit(3)
    assert not all(torch.equal(a, b) for a, b in zip(straight.model.parameters(),
                                                      stale.model.parameters()))


def test_resume_is_bitwise_across_a_new_process(tmp_path):
    """40 steps, against 20 + checkpoint + A NEW INTERPRETER + 20. `[S11].resume_bitwise`.

    Three subprocesses, not three objects: half the state that breaks a resume lives in
    interpreter-global RNG, and an object re-instantiated in the same process inherits it. The
    objective the script trains under draws its masks from the global torch stream on purpose, so an
    unrestored RNG diverges the loss instead of hiding in a field nobody compared.
    """
    script = tmp_path / "run_loop.py"
    script.write_text(_LOOP_SCRIPT, encoding="utf-8")
    straight, split = tmp_path / "straight", tmp_path / "split"

    _run(script, straight, 40)
    _run(script, split, 20)
    _run(script, split, 20, resume=str(C.stem_for(split, 20)))

    _assert_bitwise(C.stem_for(straight, 40), C.stem_for(split, 40))


# ══ V6 [curriculum]: the phased stream ═══════════════════════════════════════════════════════════
def _phases3() -> list[list[int]]:
    """Three nested universes over `_tiny_cfg`'s 32 rows — the cumulative family sets of a
    three-phase curriculum, in miniature."""
    return [list(range(8)), list(range(20)), list(range(32))]


def _phased_cfg(**kw) -> TrainConfig:
    """`_tiny_cfg` with the curriculum keys on, so `resolved()` names the plan — what makes a
    resume under a different plan a `ConfigDrift` in the real runner."""
    cur = (("advance", "schedule"), ("phases", [["a", ["init"]], ["b", ["std"]], ["c", ["mathlib"]]]),
           ("phase_rows", [8, 20, 32]))
    return _tiny_cfg(curriculum=cur, total_steps_override=12, **kw)


def _phased_trainer(cfg: TrainConfig, *, boundaries=None, trigger=None) -> Trainer:
    stream = L.PhasedIndexStream(_phases3(), boundaries=boundaries, trigger=trigger,
                                 run_seed=cfg.seed, epoch=0)
    return _trainer(cfg, stream=stream)


def _heldout_spec(total_steps: int = 12, *, patience: int = 2):
    from scmd.train.curriculum import CurriculumSpec

    return CurriculumSpec.from_mapping({
        "enabled": True, "total_steps": total_steps, "advance": "heldout", "patience": patience,
        "min_delta": 0.05,
        "phases": [{"name": "a", "add": ["init"]},
                   {"name": "b", "add": ["std"], "floor_frac": 0.25, "cap_frac": 0.5},
                   {"name": "c", "add": ["mathlib"], "floor_frac": 0.6, "cap_frac": 0.9}]})


def test_a_phased_stream_switches_at_the_step_after_the_boundary_and_bumps_one_epoch():
    """THE CONVENTION, as a test: boundary `b` is the LAST step of the old phase. Step `b + 1`
    draws from the new phase's rows at epoch `g + 1`, cursor 0, and the rest of the old
    phase-epoch is dropped — never replayed, never completed."""
    s = L.PhasedIndexStream(_phases3(), boundaries=(3, 7), run_seed=5, epoch=0)
    seen: list[tuple[int, int, int]] = []                  # (step, phase, epoch) per step
    for step in range(10):
        s.at_step(step)
        if s.exhausted:
            s.next_epoch()
        idx = s.take(4)
        seen.append((step + 1, s.phase, s.epoch))
        assert set(idx) <= set(_phases3()[s.phase]), "a step read a row outside its phase"
    phases = [p for _s, p, _e in seen]
    assert phases == [0, 0, 0, 1, 1, 1, 1, 2, 2, 2]
    epochs = [e for _s, _p, e in seen]
    # phase 0 (8 rows, 4 per step): epochs 0, 0, 1; the switch at step 4 bumps to 2; phase 1
    # (20 rows): 2 for steps 4..7 (16 rows) and the switch at step 8 bumps to 3 without the last
    # 4 rows of epoch 2 ever being read.
    assert epochs == [0, 0, 1, 2, 2, 2, 2, 3, 3, 3]
    assert epochs == sorted(epochs), "the epoch counter is monotone across phases"
    assert s.position().phase == 2


def test_a_single_phase_stream_is_the_plain_stream_digest_for_digest():
    """Absent `[curriculum]`, `build_runner` builds `IndexStream`; this is the structural half —
    one phase and no boundary IS the plain stream, so nothing about a phased run's first phase
    is a different permutation from what the same seed always produced."""
    for epoch in (0, 1, 37):
        a = L.PhasedIndexStream([list(range(64))], boundaries=(), run_seed=5, epoch=epoch)
        b = IndexStream(64, run_seed=5, epoch=epoch, universe=list(range(64)))
        assert a.index_sha256 == b.index_sha256
        assert a.take(64) == b.take(64)
    # And `at_step` on the plain stream is a no-op, which is what `Trainer.run_step` relies on.
    c = IndexStream(8, run_seed=1, epoch=0)
    c.at_step(100)
    assert c.epoch == 0 and c.cursor == 0


def test_a_phased_in_process_resume_across_a_boundary_is_bitwise(tmp_path):
    """Straight 10 steps against 5 + checkpoint + 5, with the boundary at step 7 — INSIDE the
    resumed half, so the switch is re-derived from the restored position, not replayed."""
    cfg = _phased_cfg()
    straight = _phased_trainer(cfg, boundaries=(3, 7))
    straight.fit(10)

    split = _phased_trainer(cfg, boundaries=(3, 7))
    split.fit(5)
    stem = split.save(tmp_path)
    fresh = _phased_trainer(cfg, boundaries=(3, 7))
    meta = fresh.resume(stem)
    assert meta.data_position.phase == 1 and meta.curriculum["phase"] == 1
    assert meta.curriculum["boundaries"] == [3, 7] and meta.curriculum["mode"] == "schedule"
    fresh.fit(5)

    assert fresh.state_summary() == straight.state_summary()
    assert fresh.stream.phase == straight.stream.phase == 2
    for a, b in zip(fresh.model.parameters(), straight.model.parameters()):
        assert torch.equal(a, b)


def test_a_heldout_decision_is_carried_by_the_checkpoint_and_never_redecided(tmp_path):
    """Heldout mode: a boundary the trigger decided at the checkpoint step is in that checkpoint,
    a fresh trigger resumes WITH it, and the continuation is bitwise — including a second
    decision made after the resume by both halves from the same rows."""
    from scmd.train.curriculum import Trigger

    cfg = _phased_cfg()
    # Phase p's advance reads the slice of ITS newest family: `init` out of phase 0, `std` out
    # of phase 1. (Rows without `init` would leave the trigger counting missing reads and the
    # boundary would fall on its cap — the fallback, measured in the test after this one.)
    rows = {"heldout_content_loss/init": 1.0, "heldout_content_loss/std": 1.0}
    spec = _heldout_spec()                       # floors 3 / 7, caps 6 / 11, patience 2

    def drive(tr: Trainer, trig: Trigger, n: int) -> list[int]:
        fired = []
        for _ in range(n):
            tr.run_step()
            if trig.observe(tr.step, rows) is not None:
                fired.append(tr.step)
        return fired

    t_straight = Trigger(spec)
    straight = _phased_trainer(cfg, trigger=t_straight)
    # A read that sets the best does not count as a stall, so a constant metric fires at
    # floor + patience: floor 3 -> reads 3 (best), 4, 5 -> fire at 5; floor 7 -> 7, 8, 9 -> 9.
    assert drive(straight, t_straight, 10) == [5, 9]

    t_split = Trigger(spec)
    split = _phased_trainer(cfg, trigger=t_split)
    assert drive(split, t_split, 5) == [5]       # the decision IS the checkpoint step
    stem = split.save(tmp_path)
    meta = C.load(stem).meta
    assert meta.curriculum["mode"] == "heldout"
    assert meta.curriculum["boundaries"] == [5, 11], "decided 5; phase 2 still at its cap"
    assert meta.curriculum["trigger"]["decided"][0]["boundary"] == 5
    assert meta.data_position.phase == 0, "step 5 is still phase 0; phase 1 starts at step 6"

    t_fresh = Trigger(spec)
    fresh = _phased_trainer(cfg, trigger=t_fresh)
    fresh.resume(stem)
    assert t_fresh.boundaries() == (5, 11), "restored, not re-decided"
    assert drive(fresh, t_fresh, 5) == [9]
    assert fresh.state_summary() == straight.state_summary()
    assert t_fresh.as_dict() == t_straight.as_dict()


def test_a_heldout_curriculum_branch_continues_the_trunks_decisions(tmp_path):
    """V08-01 / X3-01: `Trainer.branch` restored tensors, RNG and the data position but not the
    curriculum plan, so a heldout branch started from an EMPTY trigger. Branched inside a phase the
    trunk entered early it raised `CurriculumDrift` on its first step; inside a window it re-decided
    the boundary from a fresh stall counter (other rows than the straight run); past every cap it
    trained the same rows and recorded the caps, reason "cap", for the trunk's decisions. Each branch
    now carries the trunk's trigger and is bitwise the straight run of the branch config."""
    from scmd.train.curriculum import Trigger

    rows = {"heldout_content_loss/init": 1.0, "heldout_content_loss/std": 1.0}
    spec = _heldout_spec(40)                     # floors 10 / 24, caps 20 / 36, patience 2
    cur = _phased_cfg().curriculum

    def cfg(**kw) -> TrainConfig:
        return _tiny_cfg(curriculum=cur, total_steps_override=40, **kw)

    def drive(tr: Trainer, trig: Trigger, n: int) -> list[int]:
        fired = []
        for _ in range(n):
            tr.run_step()
            if trig.observe(tr.step, rows) is not None:
                fired.append(tr.step)
        return fired

    t_trunk = Trigger(spec)
    trunk = _phased_trainer(cfg(schedule_shape="wsd", decay_frac=0.05), trigger=t_trunk)
    assert trunk.schedule.decay_start == 38
    stems, plans, fired = {}, {}, []
    for s in (14, 25, 37):                       # phase 1 entered early; phase 2's window; past both caps
        fired += drive(trunk, t_trunk, s - trunk.step)
        stems[s], plans[s] = trunk.save(tmp_path / "trunk", run_id="trunk"), t_trunk.as_dict()
    assert fired == [12, 26], "a flat metric fires at floor + patience"
    for s in (14, 25, 37):
        bcfg = cfg(cooldown_beta2=0.99, **L.cooldown_recipe(s, 3))
        t_branch = Trigger(spec)
        branch = _phased_trainer(bcfg, trigger=t_branch)
        branch.branch(stems[s])
        assert t_branch.as_dict() == plans[s], f"the branch at {s} carries the trunk's trigger"
        drive(branch, t_branch, 3)
        t_straight = Trigger(spec)
        straight = _phased_trainer(bcfg, trigger=t_straight)
        assert drive(straight, t_straight, s + 3) == [b for b in (12, 26) if b <= s + 3]
        _same_state(straight, branch)
        assert t_branch.as_dict() == t_straight.as_dict()
        meta = C.read_meta(branch.save(tmp_path / f"branch{s}", run_id=f"trunk-cd{s}"))
        assert meta.curriculum["boundaries"] == list(t_straight.boundaries())
    # A stream without phases refuses the curriculum trunk's checkpoint, as `resume` does.
    with pytest.raises(L.CurriculumDrift, match="has no phases"):
        _trainer(cfg(cooldown_beta2=0.99, **L.cooldown_recipe(14, 3))).branch(stems[14])


def test_a_phase_entered_on_its_cap_with_no_eval_is_still_entered(tmp_path):
    """The HAZARD the brief names: `Runner._maybe_eval` drops a failing evaluator for the rest of
    the run, so a trigger that could only fire through it would never fire again. The cap is
    applied from the step alone."""
    from scmd.train.curriculum import Trigger

    spec = _heldout_spec()
    tr = _phased_trainer(_phased_cfg(), trigger=Trigger(spec))
    phases = []
    for _ in range(12):
        tr.run_step()                                # nobody calls observe
        phases.append(tr.stream.phase)
    assert phases == [0] * 6 + [1] * 5 + [2], "caps at 6 and 11: phase 1 from step 7, 2 from 12"
    # And a late observe records what happened as forced, so the meta is explicit about it.
    adv = tr.stream.trigger.observe(12, {})
    assert adv is None
    assert [d["reason"] for d in tr.stream.trigger.as_dict()["decided"]] == ["cap", "cap"]


def test_a_position_from_the_wrong_phase_is_refused():
    """A wrong phase is a different universe and a different digest: the parent's own check
    refuses it. A position with NO phase is a plain stream's and is refused by name."""
    import dataclasses

    s = L.PhasedIndexStream(_phases3(), boundaries=(3, 7), run_seed=5, epoch=0)
    for step in range(5):
        s.at_step(step)
        s.take(4)
    pos = s.position()
    assert pos.phase == 1
    fresh = L.PhasedIndexStream(_phases3(), boundaries=(3, 7), run_seed=5)
    with pytest.raises(DataPositionDrift, match="re-derives"):
        fresh.load_position(dataclasses.replace(pos, phase=0))
    with pytest.raises(L.CurriculumDrift, match="no phase"):
        fresh.load_position(dataclasses.replace(pos, phase=None))
    with pytest.raises(L.CurriculumDrift, match="phases 0..2"):
        fresh.load_position(dataclasses.replace(pos, phase=3))
    fresh.load_position(pos)                        # the honest one
    assert fresh.phase == 1 and fresh.take(4) == s.take(4)


def test_schedule_mode_refuses_a_checkpoint_whose_boundaries_moved(tmp_path):
    """The plan is re-derived from the config on every resume; a meta that disagrees is the
    `DataPositionDrift` failure one level up, and is refused before anything is seeked."""
    cfg = _phased_cfg()
    tr = _phased_trainer(cfg, boundaries=(3, 7))
    tr.fit(5)
    stem = tr.save(tmp_path)
    moved = _phased_trainer(cfg, boundaries=(4, 7))
    with pytest.raises(L.CurriculumDrift, match=r"recorded boundaries \[3, 7\]"):
        moved.resume(stem)
    # A plain stream cannot continue a phased checkpoint (the config check fires first)...
    with pytest.raises(C.ConfigDrift, match="curriculum"):
        _trainer(_tiny_cfg()).resume(stem)
    # ...and a phased stream cannot continue a plain one.
    plain = _trainer(_tiny_cfg())
    plain.fit(2)
    plain_stem = plain.save(tmp_path / "plain")
    with pytest.raises((C.ConfigDrift, L.CurriculumDrift)):
        _phased_trainer(_phased_cfg(), boundaries=(3, 7)).resume(plain_stem)


def test_the_curriculum_keys_are_absent_from_resolved_at_their_defaults():
    """The `schedule_total_steps` rule, for the two new fields: every checkpoint written before
    they existed must still resume, so at their defaults they are not in `resolved()` at all."""
    from scmd.train.ckpt import config_diff

    r = _tiny_cfg().resolved()
    assert "curriculum" not in r and "total_steps_override" not in r
    assert config_diff({k: v for k, v in r.items()}, r) == []
    on = _phased_cfg().resolved()
    assert on["curriculum"]["advance"] == "schedule" and on["total_steps_override"] == 12
    assert on["derived"]["total_steps"] == 12, "the declared length, not epochs x steps_per_epoch"
    with pytest.raises(ValueError, match="set together"):
        _tiny_cfg(total_steps_override=12)


@pytest.mark.parametrize("mode", ["schedule", "heldout"])
def test_phased_resume_is_bitwise_across_a_new_process(tmp_path, mode):
    """`test_resume_is_bitwise_across_a_new_process`, over a phased stream: 40 steps against
    20 + checkpoint + A NEW INTERPRETER + 20, the second boundary (28, or the trigger's 26)
    inside the resumed half and the first (12 / 10) carried by the checkpoint."""
    script = tmp_path / "run_loop.py"
    script.write_text(_LOOP_SCRIPT, encoding="utf-8")
    straight, split = tmp_path / "straight", tmp_path / "split"

    _run(script, straight, 40, phased=mode)
    _run(script, split, 20, phased=mode)
    _run(script, split, 20, phased=mode, resume=str(C.stem_for(split, 20)))

    _assert_bitwise(C.stem_for(straight, 40), C.stem_for(split, 40))
    meta = C.load(C.stem_for(split, 40)).meta
    want = [12, 28] if mode == "schedule" else [10, 26]
    assert meta.curriculum["boundaries"] == want and meta.data_position.phase == 2
    assert C.load(C.stem_for(split, 20)).meta.curriculum["boundaries"][0] == want[0]


@pytest.mark.gpu
def test_accumulation_in_bf16_on_the_card(gates):
    """`[S11].accum_rel_l2_max_bf16` — the same gate at the dtype §8.1 actually trains in.

    bf16 has 8 mantissa bits, so exactness is not on offer and the bound is 2e-2 rather than 1e-5.
    That makes the relative L2 alone a weak statement, which is why `gates.md` asks for the COSINE
    beside it: a gradient that is 1% shorter and one that is 1% rotated are different failures, and
    only the second changes what the optimizer does. Both are asserted.
    """
    th = gates["S11"]["thresholds"]
    torch.manual_seed(0)
    model = build("perm").cuda()
    batch = _model_batch(model, tuple(range(64)), device="cuda")
    mask = torch.zeros(64, model.cfg.ly, dtype=torch.bool, device="cuda")
    mask[:32].reshape(-1)[:10] = True
    mask[32:].reshape(-1)[:90] = True

    def grads(slices):
        model.zero_grad(set_to_none=True)
        denom = 0.0
        for sl in slices:
            with torch.autocast("cuda", dtype=torch.bfloat16):
                ml = _model_loss(model, {k: v[sl] for k, v in batch.items()}, mask[sl])
            ml.loss_sum.backward()
            denom += ml.denom
        return _flat_grad(model) / denom

    accumulated, one_batch = grads([slice(0, 32), slice(32, 64)]), grads([slice(0, 64)])
    rel = _rel_l2(accumulated, one_batch)
    cos = float(F.cosine_similarity(accumulated[None], one_batch[None]))
    assert rel <= th["accum_rel_l2_max_bf16"], f"bf16 accumulation differs by {rel:.3e}"
    assert cos > 0.9999, f"the accumulated gradient is rotated: cosine {cos:.6f}"


@pytest.mark.gpu
def test_resume_is_bitwise_across_a_new_process_on_the_card(tmp_path):
    """The same claim with the CUDA RNG in play — the stream an unrestored `torch.cuda` state moves.

    Fewer steps than the CPU arm: the property is about what crosses the boundary, and it either
    crosses at step 10 or it does not cross at all.
    """
    script = tmp_path / "run_loop.py"
    script.write_text(_LOOP_SCRIPT, encoding="utf-8")
    straight, split = tmp_path / "straight", tmp_path / "split"

    _run(script, straight, 10, device="cuda")
    _run(script, split, 5, device="cuda")
    _run(script, split, 5, device="cuda", resume=str(C.stem_for(split, 5)))

    _assert_bitwise(C.stem_for(straight, 10), C.stem_for(split, 10))


@pytest.mark.gpu24
def test_resume_is_bitwise_at_the_pilot_tier(tmp_path):
    """The gate card's arm: the same property at the 47.0M-parameter model that will run for 21.5 h.

    `gpu24` because the pilot tier's activations do not fit the laptop's 16 GB part, and because a
    resume claim made at `perm` scale is a claim about the loop rather than about the run.
    """
    script = tmp_path / "run_loop.py"
    script.write_text(_LOOP_SCRIPT, encoding="utf-8")
    straight, split = tmp_path / "straight", tmp_path / "split"

    _run(script, straight, 6, device="cuda", tier="pilot")
    _run(script, split, 3, device="cuda", tier="pilot")
    _run(script, split, 3, device="cuda", tier="pilot", resume=str(C.stem_for(split, 3)))

    _assert_bitwise(C.stem_for(straight, 6), C.stem_for(split, 6))


#: A whole run of the loop in a fresh interpreter. Kept here rather than in `scmd/` because it is a
#: TEST HARNESS: `run.py` is S12's, owns the DataLoader, the GPU lease and the supervisor, and this
#: script must stay small enough to read in one screen while being a real use of the public API.
_LOOP_SCRIPT: Final[str] = '''
"""One run of `scmd.train.loop`, so that `resume` can be tested across a process boundary."""
import argparse
import random

import numpy as np
import torch
import torch.nn.functional as F

from scmd.common.schemas import MASK_ID, N_SPECIAL
from scmd.model.scmd import build
from scmd.train.loop import MicroLoss, TrainConfig, Trainer

ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--steps", type=int, required=True)
ap.add_argument("--device", default="cpu")
ap.add_argument("--tier", default="perm")
ap.add_argument("--resume", default="")
# V6 [curriculum]: "" (today's stream), "schedule" or "heldout" — a PhasedIndexStream over three
# nested row sets with boundaries at 12 and 28 (schedule) or decided by a stubbed trigger at 10
# and 26 (heldout, a constant metric: floors 8 / 24 + patience 2). V6 `data.train_families`:
# "filtered" — a plain IndexStream over 43 of the 64 rows (11 steps per pass), n_examples still 64.
ap.add_argument("--phased", default="")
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


stream, trigger = None, None
if args.phased == "filtered":
    import dataclasses
    from scmd.train.loop import IndexStream
    kept = [i for i in range(64) if i % 3 != 2]
    stream = IndexStream(len(kept), run_seed=7, epoch=0, universe=kept)
    cfg = dataclasses.replace(cfg, train_families=(("families", ["init"]), ("n_rows", len(kept))))
elif args.phased:
    import dataclasses
    from scmd.train.curriculum import CurriculumSpec, Trigger
    from scmd.train.loop import PhasedIndexStream
    phases = [list(range(24)), list(range(48)), list(range(64))]
    if args.phased == "schedule":
        spec = CurriculumSpec.from_mapping({
            "enabled": True, "total_steps": 40, "advance": "schedule",
            "phases": [{"name": "a", "add": ["init"]},
                       {"name": "b", "add": ["mathlib"], "start_frac": 0.3},
                       {"name": "c", "add": ["flt"], "start_frac": 0.7}]})
        stream = PhasedIndexStream(phases, boundaries=spec.schedule_boundaries(), run_seed=7,
                                   epoch=0)
    else:
        spec = CurriculumSpec.from_mapping({
            "enabled": True, "total_steps": 40, "advance": "heldout", "patience": 2,
            "min_delta": 0.05,
            "phases": [{"name": "a", "add": ["init"]},
                       {"name": "b", "add": ["mathlib"], "floor_frac": 0.2, "cap_frac": 0.5},
                       {"name": "c", "add": ["flt"], "floor_frac": 0.6, "cap_frac": 0.9}]})
        trigger = Trigger(spec)
        stream = PhasedIndexStream(phases, trigger=trigger, run_seed=7, epoch=0)
    cfg = dataclasses.replace(cfg, curriculum=tuple(sorted(spec.resolved().items())),
                              total_steps_override=40)

trainer = Trainer(model=model, cfg=cfg, loss_fn=loss_fn, make_batch=make_batch,
                  device=args.device, stream=stream)
if args.resume:
    trainer.resume(args.resume)
for _ in range(args.steps):
    trainer.run_step()
    if trigger is not None:
        # The stand-in for `Runner._maybe_eval`: WP-C's row, at every step, never improving.
        trigger.observe(trainer.step, {"heldout_content_loss/init": 1.0,
                                       "heldout_content_loss/mathlib": 1.0})
trainer.save(args.out, run_id="s11-resume-probe", host="test")
print(trainer.state_summary())
'''


#: `_LOOP_SCRIPT` with the schedule's tail on the command line and `--branch-from`, so the branch
#: identity can be tested across a process boundary. Same model, data and (global-RNG) objective.
_BRANCH_SCRIPT: Final[str] = _LOOP_SCRIPT.replace(
    'ap.add_argument("--resume", default="")',
    'ap.add_argument("--resume", default="")\n'
    'ap.add_argument("--branch-from", default="")\n'
    'ap.add_argument("--shape", default="cosine")\n'
    'ap.add_argument("--decay-frac", type=float, default=0.0)\n'
    'ap.add_argument("--schedule-total-steps", type=int, default=0)\n'
    'ap.add_argument("--cooldown-beta2", type=float, default=0.0)',
).replace(
    "peak_lr=1e-3, floor_lr=1e-4, ema_decay=0.9, tier=args.tier)",
    "peak_lr=1e-3, floor_lr=1e-4, ema_decay=0.9, tier=args.tier,\n"
    "                  schedule_shape=args.shape, decay_frac=args.decay_frac,\n"
    "                  schedule_total_steps=args.schedule_total_steps,\n"
    "                  cooldown_beta2=args.cooldown_beta2)",
).replace(
    "if args.resume:\n    trainer.resume(args.resume)",
    "if args.resume:\n    trainer.resume(args.resume)\nif args.branch_from:\n"
    "    trainer.branch(args.branch_from)",
)
assert _BRANCH_SCRIPT != _LOOP_SCRIPT and "trainer.branch(" in _BRANCH_SCRIPT
assert _BRANCH_SCRIPT.count("schedule_shape=args.shape") == 1


# ── the real model, for the cpu-tier accumulation gate ───────────────────────────────────────────
def _model_batch(model, indices, *, device: str = "cpu"):
    g = torch.Generator().manual_seed(1000 + sum(i * i for i in indices))
    from scmd.common.schemas import N_SPECIAL
    b, c = len(indices), model.cfg
    def ids(*s):
        return torch.randint(N_SPECIAL, c.vocab_size, s, generator=g)
    out = {"target": ids(b, c.lt), "target_mask": torch.ones(b, c.lt, dtype=torch.bool),
           "premise": ids(b, c.k_max, c.lp),
           "premise_len": torch.full((b, c.k_max), c.lp, dtype=torch.long),
           "premise_mask": torch.ones(b, c.k_max, dtype=torch.bool), "proof": ids(b, c.ly)}
    return {k: v.to(device) for k, v in out.items()}


def _model_loss(model, batch, mask) -> MicroLoss:
    from scmd.common.schemas import MASK_ID
    c = model.cfg
    y = batch["proof"]
    y_noisy = torch.where(mask, torch.full_like(y, MASK_ID), y)
    logits = model(batch["target"], batch["premise"], y_noisy, target_mask=batch["target_mask"],
                   premise_len=batch["premise_len"], premise_mask=batch["premise_mask"])
    flat = mask.reshape(-1)
    ce = F.cross_entropy(logits.reshape(-1, c.out_dim)[flat].float(), y.reshape(-1)[flat],
                         reduction="none")
    return MicroLoss.from_positions(ce)
