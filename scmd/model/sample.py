"""§6's reverse process: confidence-ordered unmasking with R10's `<pad>` rule, and the AR arm's.

WHAT R10 IS, AND WHY A NATURAL CHECKPOINT CANNOT TEST IT
───────────────────────────────────────────────────────
§6 samples by finalising the top-k most-confident masked positions per step — LLaDA's
low-confidence remasking (`nie2025llada`) stated from the other end. §6 then names the failure:
"**Watch for `<pad>`-driven early termination:** LLaDA reports that confidence-based schedules
truncate when the model is over-confident on padding, and a fixed `Ly` with a learned `<eos>` and
`<pad>` tail is exactly that configuration."

The mechanism is a CASCADE, not a single bad token. A `<pad>` finalised at position `i` becomes part
of the context; the model then predicts `<pad>` at `i−1` with even more confidence; that wins the
next ranking slot, and the proof is eaten from the right. Nothing in the trajectory looks wrong — at
every step the sampler finalised its most confident position, exactly as specified.

`plan/P4-model/caveats.md` §4 is explicit that the test must use "a **deliberate stub** that is
over-confident on `<pad>` — do not weaken it to a natural checkpoint, because a natural checkpoint
may simply not exhibit the failure". So the rule here is structural rather than empirical: a masked
position whose argmax is `<pad>` **does not compete in the ranking**. It is still resolved — it has
to be, or the loop never terminates — but only once nothing else is left, which is exactly the order
that makes the cascade impossible. Exclusion from RANKING, not from RESOLUTION; the distinction is
the whole fix and `SamplerConfig.exclude_pad_from_ranking` exists so that turning it off reproduces
the failure in a test rather than in a run.

CARRY-OVER IS TAKEN FROM THE LOGITS, NOT APPLIED TO THE TENSOR AFTERWARDS
────────────────────────────────────────────────────────────────────────
§6's absorbing reverse process says a resolved position keeps its token. `heads.carry_over_unmask`
states that as a constraint on the distribution — the observed id gets `0`, everything else `-inf` —
so a sampler inherits it by construction instead of by remembering to copy the tensor back. This
sampler uses it, and it also records what it COST: `would_revise` counts the positions where the
UNCONSTRAINED argmax disagrees with an already-resolved token. That number is a preservation-bias
measurement taken for free during sampling, and it is the reason `carry_over_unmask` returns a new
tensor rather than modifying its input.

WHY THE OVERFIT PROBE LIVES HERE AND NOT IN `objective.py`
──────────────────────────────────────────────────────────
`[S10]`'s gate is `sample.overfit_loss` and its criterion is JOINT: "overfit 8 examples to loss <
0.05 in < 400 CPU steps, **with exact reconstruction**". A loss that falls without the sampler
reproducing the proofs is a loss that fell on a different problem — a model that has memorised the
marginal token distribution scores well under a masked objective and decodes nothing. So the probe
runs the objective AND the sampler and reports both halves, which is why it is on this side of the
seam.

PRESERVATION BIAS (`yu2026revise`), MEASURED IN ONE FORWARD PASS
────────────────────────────────────────────────────────────────
`plan/P4-model/objective.md` requires it here rather than inferred at S15 from a flat repair curve.
The paper's finding: an MDM hands back its own incorrect tokens unless post-trained to revise. Two
settings are reported separately because they bear on different halves of **C3**:

  * `visible_frac` — the paper's own setting. The wrong tokens are VISIBLE (unmasked) and the model
    is asked what it would put there. High means the model will not revise what it can see.
  * `remasked_frac` — SCMD's actual repair setting. The verifier named the position, the enclosing
    span was re-masked, and the model is re-predicting into a hole. `yu2026revise`'s own caveat
    section calls this "a strictly stronger signal than anything measured here — the error position
    is ground truth, not model confidence", and whether that is enough is open.

C3 has two readings and they do not survive together: *"no second **model**"* survives either way
(the sampler is parameter-free, and so is this measurement). *"no second **training stage**"* is what
a high `remasked_frac` costs — `yu2026revise`'s remedy is SCOPE, a post-training procedure, and
§11's plan has no budget line for one. A single number that does not say which reading it bears on
is not usable at S15, so `PreservationBias.as_dict` names both.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Final

import torch
from torch import Tensor

from scmd.common.schemas import MASK_ID, PAD_ID, PROOF_ID
from scmd.model.heads import carry_over_unmask
from scmd.model.noise import Span
from scmd.model.objective import LossTerms, MdlmObjective, encode_batch, require_arm

#: §6: "32–64 denoising steps with confidence-ordered unmasking". The low end is the default because
#: every step is a full decoder pass and the repair loop runs up to four of these per candidate.
DEFAULT_STEPS: Final[int] = 32


class SampleError(ValueError):
    """A sampling request that cannot be honoured — the wrong arm, or a shape that does not fit."""


@dataclass(frozen=True)
class SamplerConfig:
    """Everything that makes one reverse trajectory different from another.

    `exclude_pad_from_ranking` is R10 and defaults to `True`. It is a FLAG rather than a hard-coded
    rule for one reason: `plan/P4-model/caveats.md` §4 requires the failure to be demonstrated, and
    a failure that cannot be turned back on cannot be demonstrated. It must never be `False` in a
    run, which is why `[S10]`'s test asserts the default rather than passing it explicitly.
    """

    steps: int = DEFAULT_STEPS
    #: R10. `False` reproduces LLaDA's reported truncation and exists for that test only.
    exclude_pad_from_ranking: bool = True
    #: 0.0 is greedy. Anything above samples from the constrained distribution, which is what §9's
    #: pass@k needs — `n = 64` identical greedy samples would make pass@64 equal pass@1.
    temperature: float = 0.0
    pad_id: int = PAD_ID
    mask_id: int = MASK_ID

    def __post_init__(self) -> None:
        if self.steps < 1:
            raise SampleError(f"steps must be >= 1, got {self.steps}")
        if self.temperature < 0.0:
            raise SampleError(f"temperature must be >= 0, got {self.temperature}")


@dataclass(frozen=True)
class StepRecord:
    """One denoising step, per example. Emitted only under `trace=True` — see `Sampled.trace`.

    Every field is per-example rather than summed, because the interesting failures are per-example:
    one target's tail collapsing to `<pad>` while the rest of the batch is still ordering is exactly
    what R10 describes, and a batch sum averages it away.
    """

    step: int
    #: positions finalised at this step.
    taken: tuple[int, ...]
    #: masked positions whose prediction was `<pad>`. Under `exclude_pad_from_ranking` these are the
    #: positions held OUT of the ranking — R10's mechanism, counted where it acts.
    pad_blocked: tuple[int, ...]
    #: positions still masked AFTER this step.
    remaining: tuple[int, ...]
    #: mean confidence of the positions taken, `0.0` where none were.
    mean_conf: tuple[float, ...]
    #: examples with nothing rankable left, whose tail was finalised on plain confidence instead.
    unrankable: tuple[bool, ...]
    #: already-resolved positions whose UNCONSTRAINED argmax disagreed with the observed token, at
    #: this step. `Sampled.would_revise` is the same quantity summed over the batch AND the
    #: trajectory; a per-example view needs this column, and attributing the batch sum to one
    #: example is how a page reports 13,612 disagreements for a 384-token proof.
    revise: tuple[int, ...] = ()
    #: positions finalised at this step only because nothing was rankable (R10's fallback).
    forced: tuple[int, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {"step": self.step, "taken": list(self.taken),
                "pad_blocked": list(self.pad_blocked), "remaining": list(self.remaining),
                "mean_conf": [round(c, 6) for c in self.mean_conf],
                "unrankable": list(self.unrankable), "revise": list(self.revise),
                "forced": list(self.forced)}


@dataclass(frozen=True)
class Sampled:
    """One reverse trajectory's result, plus the two diagnostics the trajectory can supply.

    `resolved_at` is the step index each position was finalised at, `0` for positions that arrived
    already resolved (a repair round's surviving proof) and `-1` never — the sampler does not return
    until every position holds a token.

    THE TRAJECTORY IS RECONSTRUCTIBLE FROM `y` AND `resolved_at` ALONE, and that is a property of
    §6's reverse process rather than a convenience. The process is ABSORBING: `take` is a subset of
    `masked`, so a resolved position is never written again, and `carry_over_unmask` states the same
    constraint on the distribution. Therefore the state at step `s` is exactly

        y[i] if 0 < resolved_at[i] <= s else <mask>

    and a visualisation of the denoising path needs no per-step tensor dump. `confidence_at` and
    `trace` add what that identity cannot recover — WHY a position won its slot when it did — and
    they are opt-in for that reason, not because the frames are.
    """

    #: `(B, Ly)` — the decoded proof over `[0, V+K)`. Pointer ids are `V + slot`.
    y: Tensor
    #: `(B, Ly)` int — the step each position was finalised at.
    resolved_at: Tensor
    steps_taken: int
    #: positions where the UNCONSTRAINED argmax disagreed with an already-resolved token, summed
    #: over the whole trajectory. Carry-over's cost, and a preservation-bias signal for free.
    would_revise: int = 0
    #: positions finalised only because nothing else remained to rank (R10's fallback). Non-zero is
    #: normal — the `<pad>` tail is resolved this way by design — and it says how much of the block
    #: the confidence ordering never actually ordered.
    forced: int = 0
    #: `(B, Ly)` float — the confidence each position carried when it was finalised. `None` unless
    #: `trace=True`, because it costs a `torch.where` per step on the R4 gate's own path.
    confidence_at: Tensor | None = None
    #: per-step records, `()` unless `trace=True`.
    trace: tuple[StepRecord, ...] = ()

    @property
    def batch(self) -> int:
        return int(self.y.shape[0])


class ConfidenceSampler:
    """§6's reverse process: finalise the most confident masked positions, `<pad>` excluded (R10).

    `sample(model, batch)` starts from an all-`<mask>` proof block; `y_init` starts from a partially
    resolved one, which is what `scmd.model.repair` passes after re-masking a span. The encoder runs
    ONCE per call — `BASE` is 5,120 of the 5,248 memory positions at the shipped geometry, and
    re-encoding it per denoising step is the single most expensive mistake available here.
    """

    def __init__(self, cfg: SamplerConfig | None = None) -> None:
        self.cfg = cfg or SamplerConfig()

    # ── the schedule ─────────────────────────────────────────────────────────────────────────────
    def _quota(self, remaining: Tensor, n0: Tensor, step: int) -> Tensor:
        """How many positions each example finalises at `step` (1-indexed). Linear in the step.

        `target = n0 · (1 − step/steps)` rounded, so the last step's target is 0 and the loop
        terminates in `steps` steps whatever the confidences do. At least one per step while
        anything remains, because a quota that rounds to zero makes the schedule silently longer
        than `steps` and the sampler's cost stops being a function of its configuration.
        """
        frac = 1.0 - step / self.cfg.steps
        target = torch.clamp((n0.double() * frac).round().long(), min=0)
        q = torch.clamp(remaining - target, min=0)
        return torch.where(remaining > 0, q.clamp(min=1), q)

    # ── the trajectory ───────────────────────────────────────────────────────────────────────────
    def sample(self, model: Any, batch: Mapping[str, Any], *, y_init: Tensor | None = None,
               generator: torch.Generator | None = None, trace: bool = False) -> Sampled:
        """One reverse trajectory. `trace=True` additionally records WHY each position won its slot.

        The trace is opt-in and adds one `torch.where` and a handful of `.sum(dim=1)` per step, all
        on `(B, Ly)`. That is negligible against a decoder pass — but this is the R4 gate's own code
        path, and a diagnostic that is always on is a diagnostic that eventually has to be explained
        in a throughput row. Nothing the trace records feeds back into the sampling decision, so a
        traced trajectory and an untraced one from the same seed are the same trajectory.
        """
        require_arm(model, causal=False, who="ConfidenceSampler")
        cfg = self.cfg
        if y_init is None:
            ly = int(batch["proof"].shape[1]) if "proof" in batch else int(model.cfg.ly)
            b = int(batch["target"].shape[0])
            y = torch.full((b, ly), cfg.mask_id, dtype=torch.long, device=batch["target"].device)
        else:
            y = y_init.clone().long()
        enc = encode_batch(model, batch)

        masked = y == cfg.mask_id
        n0 = masked.sum(dim=1)
        resolved_at = torch.zeros_like(y)
        conf_at = torch.zeros(y.shape, dtype=torch.float32, device=y.device) if trace else None
        records: list[StepRecord] = []
        would_revise = 0
        forced = 0
        step = 0
        with torch.no_grad():
            while bool(masked.any()) and step < cfg.steps:
                step += 1
                joint = model.decode(enc, y)
                # The unconstrained view first: `would_revise` is measured against it, and once
                # carry-over has collapsed the resolved rows onto their observed id the question
                # "would the model have changed this?" can no longer be asked.
                raw_pred = joint.argmax(dim=-1)
                disagree = (raw_pred != y) & ~masked
                would_revise += int(disagree.sum())
                constrained = carry_over_unmask(joint, y, mask_id=cfg.mask_id)
                probs = torch.softmax(constrained.float(), dim=-1)
                conf, pred = probs.max(dim=-1)
                #: The ARGMAX, kept whatever the temperature does to `pred`. R10 is a statement
                #: about what the MODEL believes, and above `temperature = 0` the draw is not that.
                #: GAP-M3-004.
                greedy = pred
                if cfg.temperature > 0.0:
                    pred = _categorical(constrained.float() / cfg.temperature, generator=generator)
                    conf = probs.gather(-1, pred.unsqueeze(-1)).squeeze(-1)

                rank = conf.masked_fill(~masked, float("-inf"))
                # KEYED ON THE ARGMAX, WHICH IS WHAT THE RULE ABOVE SAYS — and did not, until
                # 2026-08-05. `pred` is the DRAW above `temperature = 0`, and the two tensors are
                # identical only at 0, which is the one regime the suite exercised. Measured on the
                # pilot checkpoint: the argmax is `<pad>` at 1.0000 of masked tail positions with
                # p50 P(pad) 0.9994, so at T = 0.7 a tail position becomes rankable exactly on the
                # ~1.5e-3 of draws that leak — and since every NON-leaking tail position is held at
                # `-inf`, those leaks are the only rankable positions left and win the slots. Over
                # ~12,000 draws that is 18.2 expected leaks, each permanent (the process is
                # absorbing) and each dragging ~15 further tokens the model then genuinely wants
                # given the corrupted context: 326 predicted tokens against a gold 10.6, 31x over.
                # `kim2025rainbowpadding` predicted exactly this in writing on 2026-08-03.
                pad_pred = masked & (greedy == cfg.pad_id)
                if cfg.exclude_pad_from_ranking:
                    # R10. A masked position whose prediction is `<pad>` never wins a slot, so it
                    # cannot enter the context and start the cascade. It is still resolved below,
                    # once nothing else is rankable — exclusion is from the ORDER, not from the run.
                    rank = rank.masked_fill(pad_pred, float("-inf"))
                rankable = torch.isfinite(rank).any(dim=1)
                # The fallback: an example whose every remaining position predicts `<pad>` has
                # nothing left to order, so its tail is finalised on plain confidence. That is
                # correct — those positions ARE the tail — and it is counted, because how much of
                # the block was never ordered is a fact about the trajectory.
                rank = torch.where(rankable.unsqueeze(1), rank,
                                   conf.masked_fill(~masked, float("-inf")))

                remaining = masked.sum(dim=1)
                quota = self._quota(remaining, n0, step)
                if step == cfg.steps:
                    quota = remaining                   # the budget is spent; nothing may be left
                take = _topk_mask(rank, quota)
                forced_now = take & ~rankable.unsqueeze(1)
                forced += int(forced_now.sum())
                # The fallback commits the ARGMAX, not the draw. When an example has nothing
                # rankable left, every remaining position is one the model wants `<pad>` at; taking
                # the tempered draw there would re-introduce the same leak at the one moment the
                # ranking has stopped protecting against it. With this, `against_argmax` — tokens
                # committed at a position whose own argmax is `<pad>` — is exactly 0.
                commit = torch.where(rankable.unsqueeze(1), pred, greedy)
                y = torch.where(take, commit, y)
                resolved_at = torch.where(take, torch.full_like(resolved_at, step), resolved_at)
                masked = masked & ~take
                if conf_at is not None:
                    conf_at = torch.where(take, conf.float(), conf_at)
                    n_take = take.sum(dim=1)
                    tot = (conf.float() * take).sum(dim=1)
                    records.append(StepRecord(
                        step=step,
                        taken=tuple(n_take.tolist()),
                        pad_blocked=tuple(pad_pred.sum(dim=1).tolist()),
                        remaining=tuple(masked.sum(dim=1).tolist()),
                        mean_conf=tuple((tot / n_take.clamp(min=1)).tolist()),
                        unrankable=tuple((~rankable).tolist()),
                        revise=tuple(disagree.sum(dim=1).tolist()),
                        forced=tuple(forced_now.sum(dim=1).tolist())))

            if bool(masked.any()):
                # Reachable ROUTINELY, not only via tie-starved quotas (as an earlier edition of
                # this comment said): at `step == cfg.steps` the quota is `remaining`, but
                # `_topk_mask`'s `& isfinite` still refuses every `pad_pred` position of a
                # rankable row — so any row reaching the final step with both content-argmax and
                # pad-argmax positions masked falls through to here. Resolve the remainder rather
                # than returning a proof with `<mask>` in it, which nothing downstream can verify
                # or render.
                joint = model.decode(enc, y)
                constrained = carry_over_unmask(joint, y, mask_id=cfg.mask_id)
                pred = constrained.argmax(dim=-1)
                forced += int(masked.sum())
                y = torch.where(masked, pred, y)
                resolved_at = torch.where(masked, torch.full_like(resolved_at, step), resolved_at)
                if conf_at is not None:
                    tail = torch.softmax(constrained.float(), dim=-1).gather(
                        -1, pred.unsqueeze(-1)).squeeze(-1)
                    conf_at = torch.where(masked, tail, conf_at)
                    records.append(StepRecord(
                        step=step, taken=tuple(masked.sum(dim=1).tolist()),
                        pad_blocked=tuple((masked & (pred == cfg.pad_id)).sum(dim=1).tolist()),
                        remaining=tuple(torch.zeros_like(n0).tolist()),
                        mean_conf=tuple(((tail * masked).sum(dim=1)
                                         / masked.sum(dim=1).clamp(min=1)).tolist()),
                        unrankable=tuple((masked.sum(dim=1) > 0).tolist()),
                        revise=tuple(torch.zeros_like(n0).tolist()),
                        forced=tuple(masked.sum(dim=1).tolist())))
        return Sampled(y=y, resolved_at=resolved_at, steps_taken=step,
                       would_revise=would_revise, forced=forced,
                       confidence_at=conf_at, trace=tuple(records))


class ArSampler:
    """§9's baseline sampler: greedy left-to-right decoding on the `causal=True` arm.

    The shift matches `ArObjective` exactly — position `i` reads `[<proof>, y_0 … y_{i−1}]` — because
    a sampler that decoded under a different alignment than the loss trained under would produce a
    baseline that is bad for a reason having nothing to do with autoregression.

    `Ly` decoder passes rather than one, and no KV cache: `wu2025fastdllm` is the reference for
    making the diffusion side cheap and the same trick applies here, but a cache is an optimisation
    whose bug is a *wrong* baseline, and §9's comparison cannot afford one. Cost is a P8 problem.
    """

    def __init__(self, *, bos_id: int = PROOF_ID, eos_id: int | None = None,
                 temperature: float = 0.0, pad_id: int = PAD_ID,
                 honour_pad_argmax: bool = True) -> None:
        self.bos_id = int(bos_id)
        self.eos_id = eos_id
        self.temperature = float(temperature)
        self.pad_id = int(pad_id)
        #: R10 ON THIS ARM. `ConfidenceSampler`'s `exclude_pad_from_ranking` gives the diffusion arm
        #: one invariant — `against_argmax == 0`, no token is ever committed at a position whose own
        #: argmax is `<pad>` — and until 2026-08-05 this arm had no counterpart, so the two arms of
        #: R4 ran under different termination rules in the metric the gate is decided on. Same name
        #: for the flag would be a lie (there is no ranking here); same invariant is the point.
        self.honour_pad_argmax = bool(honour_pad_argmax)

    def sample(self, model: Any, batch: Mapping[str, Any], *, ly: int | None = None,
               generator: torch.Generator | None = None) -> Sampled:
        require_arm(model, causal=True, who="ArSampler")
        b = int(batch["target"].shape[0])
        device = batch["target"].device
        n = int(ly if ly is not None else (batch["proof"].shape[1] if "proof" in batch
                                           else model.cfg.ly))
        enc = encode_batch(model, batch)
        y = torch.full((b, n), self.pad_id, dtype=torch.long, device=device)
        done = torch.zeros(b, dtype=torch.bool, device=device)
        with torch.no_grad():
            for i in range(n):
                bos = torch.full((b, 1), self.bos_id, dtype=torch.long, device=device)
                y_in = torch.cat([bos, y[:, :-1]], dim=1)
                logits = model.decode(enc, y_in)[:, i, :]
                greedy = logits.argmax(dim=-1)
                nxt = (greedy if self.temperature <= 0.0
                       else _categorical((logits / self.temperature).unsqueeze(1),
                                         generator=generator).squeeze(1))
                # THE COUNTERPART OF GAP-M3-004, AND IT IS ABOUT R4'S HEADLINE. This corpus carries
                # NO end-of-sequence token — `EOS_ID` occurs 0 times in corpus_v2 and `eos_id` is
                # `None` at every call site — so `done` never fires and the block's boundary is
                # `<pad>` and nothing else. Above `temperature = 0` the draw is not the argmax, so
                # each position leaks a non-`<pad>` token on the ~1.5e-3 of draws where the tail
                # distribution's mass escapes, and every leaked token drags the context after it.
                # The diffusion arm was measured at 31x over gold length from exactly this and now
                # holds `against_argmax == 0`; this arm was 32x LESS exposed only because a
                # left-to-right pass gives each position ONE draw where 32 denoising steps give it
                # 32. Less exposed is not symmetric. Both arms now commit `<pad>` wherever the model
                # itself wants `<pad>`, and at `temperature = 0` this is bitwise a no-op.
                if self.honour_pad_argmax:
                    nxt = torch.where(greedy == self.pad_id, greedy, nxt)
                # Past `<eos>` the AR arm emits `<pad>`, so the two arms' outputs are the same shape
                # and §9's verified-pass@1 compares like with like. Dead while `eos_id is None`,
                # kept because a future corpus with a real terminator needs it and because it is
                # NOT what the rule above does: this absorbs, that one decides per position.
                y[:, i] = torch.where(done, torch.full_like(nxt, self.pad_id), nxt)
                if self.eos_id is not None:
                    done = done | (y[:, i] == self.eos_id)
        return Sampled(y=y, resolved_at=torch.arange(n, device=device).expand(b, n).contiguous(),
                       steps_taken=n)


# ══ the gated probe ══════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class OverfitResult:
    """`[S10]`'s `sample.overfit_loss`, and the reconstruction half of the same criterion."""

    #: the `window`-step running mean at the END of the budget. This is `sample.overfit_loss`.
    final_loss: float
    best_loss: float
    #: the first step whose running mean fell below `target`, or `steps + 1` if it never did. The
    #: "in < 400 CPU steps" half, and the number that says how much margin the run had.
    steps_to_target: int
    steps: int
    #: `final_loss < target` — the `overfit_loss_max = 0.05` half.
    converged: bool
    #: every example decoded back bitwise — the "with exact reconstruction" half.
    exact: bool
    n_exact: int
    n_examples: int
    losses: tuple[float, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {"final_loss": self.final_loss, "best_loss": self.best_loss,
                "steps_to_target": self.steps_to_target, "steps": self.steps,
                "converged": self.converged, "exact": self.exact, "n_exact": self.n_exact,
                "n_examples": self.n_examples}


def overfit_batch(model: Any, batch: Mapping[str, Any], objective: MdlmObjective, *,
                  steps: int = 400, lr: float = 3e-3, target: float = 0.05,
                  window: int = 8, sampler: ConfidenceSampler | None = None) -> OverfitResult:
    """Train one batch to memorisation, then decode it back. `[S10]`'s `do_not_proceed_if`.

    "If one batch does not overfit, the loss is not wired up and **every later number is noise**"
    (`plan/P4-model/gates.md`). It is the cheapest possible end-to-end check that the gather, the
    weights, the augmented output space and the pointer labels all line up: a loss that cannot reach
    zero on eight fixed examples is a loss with a gradient that does not reach some parameter.

    THE FULL BUDGET IS ALWAYS SPENT, and that is a deliberate choice against the obvious one.
    Stopping the moment the running mean crosses `target` makes the reported loss *always* land just
    under the bar — 0.0470, 0.0480, 0.0491 over three seeds **[m]** — which is a measurement of the
    stopping rule rather than of the model, and it leaves the reconstruction check at exactly the
    weakest point of the run (one seed came back 7 of 8 exact at that moment). Running the whole
    budget makes `final_loss` a real number and `steps_to_target` the one that carries "in < 400
    steps".

    The reported loss is a `window`-step running mean, not the last step's. Each step draws a fresh
    `t` and a fresh mask, so a single step's loss varies by more than the threshold it is compared
    against — a run could cross 0.05 on a lucky high-`t` draw while the mean sat above it.

    Adam with no weight decay and no schedule, deliberately: §8.1's optimiser spec is P5's to
    implement, and a probe that shared it would fail for reasons belonging to another stage.
    """
    if steps < 1:
        raise SampleError(f"steps must be >= 1, got {steps}")
    opt = torch.optim.Adam(model.parameters(), lr=lr)
    losses: list[float] = []
    best = float("inf")
    run = float("inf")
    hit = steps + 1
    model.train()
    for step in range(1, steps + 1):
        terms: LossTerms = objective(model, batch)
        if terms.denom <= 0:                      # an all-unmasked draw: legitimate, contributes 0
            continue
        loss = terms.loss_sum / terms.denom
        opt.zero_grad(set_to_none=True)
        loss.backward()
        opt.step()
        losses.append(terms.mean)
        best = min(best, terms.mean)
        if len(losses) >= window:
            run = sum(losses[-window:]) / window
            if run < target and hit > steps:
                hit = step
    model.eval()

    out = (sampler or ConfidenceSampler()).sample(model, batch)
    gold = batch["proof"]
    row_exact = (out.y == gold).all(dim=1)
    return OverfitResult(final_loss=run if run < float("inf") else (losses[-1] if losses else 0.0),
                         best_loss=best, steps_to_target=hit, steps=steps,
                         converged=bool(run < target),
                         exact=bool(row_exact.all()), n_exact=int(row_exact.sum()),
                         n_examples=int(gold.shape[0]), losses=tuple(losses))


# ══ preservation bias ════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class PreservationBias:
    """`yu2026revise`'s measurement, in the two settings that bear on C3's two readings.

    `visible_frac` is the paper's: incorrect tokens left VISIBLE, and the fraction the model
    re-emits. `remasked_frac` is SCMD's: the enclosing span re-masked first, so the model is
    predicting into a hole with the verifier's position as ground truth. `gold_frac` is the
    complement that matters operationally — how often the re-prediction is actually *right*, which
    is what a repair round needs and which "did not reproduce the error" does not imply.
    """

    visible_frac: float
    remasked_frac: float
    gold_frac: float
    n_wrong: int
    n_remasked_positions: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "preservation_bias_visible": self.visible_frac,
            "preservation_bias_remasked": self.remasked_frac,
            "repair_gold_recovery": self.gold_frac,
            "n_wrong": self.n_wrong,
            "n_remasked_positions": self.n_remasked_positions,
            # Stated in the record rather than only in a report paragraph, because
            # `plan/P4-model/gates.md` requires the number to say which claim it bears on: "A single
            # number that does not say which claim it bears on is not usable at S15."
            "c3_no_second_model": "survives — the probe and the sampler are parameter-free",
            "c3_no_second_training_stage": "at stake — this is what `yu2026revise`'s SCOPE buys",
        }


def preservation_bias(model: Any, batch: Mapping[str, Any], y_wrong: Tensor, wrong: Tensor, *,
                      spans: Sequence[Sequence[Span]] | None = None,
                      mask_id: int = MASK_ID) -> PreservationBias:
    """Hand the model back its own incorrect output and count what it reproduces.

    `y_wrong` is a candidate proof and `wrong` marks the positions that are incorrect (in a test:
    positions deliberately corrupted; in an eval: positions where the candidate differs from a gold
    proof). `spans` are the tactic spans in token coordinates; where they are given the re-masked
    setting masks the ENCLOSING SPAN of each wrong position rather than the position alone, which is
    what §6's repair loop actually does. Without them it masks the positions themselves, which is
    the weaker probe and is reported as such by `n_remasked_positions`.

    One forward pass each, no gradient, no training. `plan/P4-model/objective.md`: "At S15 this shows
    only as a flat repair curve across four rounds — a diagnosis available after a full run. Here it
    is **one forward pass**."
    """
    if y_wrong.shape != wrong.shape:
        raise SampleError(f"y_wrong {tuple(y_wrong.shape)} and wrong {tuple(wrong.shape)} disagree")
    n_wrong = int(wrong.sum())
    if n_wrong == 0:
        raise SampleError("no incorrect positions to measure; preservation bias over an empty set "
                          "would report 0.0 and read as 'the model revises everything'")
    gold = batch["proof"]
    enc = encode_batch(model, batch)
    with torch.no_grad():
        # VISIBLE: the unconstrained distribution. `carry_over_unmask` would collapse every visible
        # position onto its observed id and report a preservation bias of exactly 1.0 — which is
        # true of the SAMPLER and says nothing about the MODEL, and is the reason `carry_over_unmask`
        # returns a new tensor instead of editing one.
        visible_pred = model.decode(enc, y_wrong).argmax(dim=-1)
        y_hole = _mask_enclosing(y_wrong, wrong, spans, mask_id=mask_id)
        n_hole = int((y_hole == mask_id).sum())
        hole_pred = model.decode(enc, y_hole).argmax(dim=-1)
    reproduced_visible = int(((visible_pred == y_wrong) & wrong).sum())
    reproduced_hole = int(((hole_pred == y_wrong) & wrong).sum())
    recovered = int(((hole_pred == gold) & wrong).sum())
    return PreservationBias(visible_frac=reproduced_visible / n_wrong,
                            remasked_frac=reproduced_hole / n_wrong,
                            gold_frac=recovered / n_wrong,
                            n_wrong=n_wrong, n_remasked_positions=n_hole)


def _mask_enclosing(y: Tensor, wrong: Tensor, spans: Sequence[Sequence[Span]] | None, *,
                    mask_id: int) -> Tensor:
    """`y` with each wrong position's enclosing span re-masked (or the position, if no spans)."""
    out = y.clone()
    if spans is None:
        return out.masked_fill(wrong, mask_id)
    if len(spans) != int(y.shape[0]):
        raise SampleError(f"{len(spans)} span lists for {int(y.shape[0])} examples")
    ly = int(y.shape[1])
    for b, row in enumerate(spans):
        hit = torch.nonzero(wrong[b], as_tuple=False).flatten().tolist()
        for pos in hit:
            covering = [s for s in row if s.contains(pos)]
            if not covering:
                out[b, pos] = mask_id
                continue
            s = max(covering, key=lambda s: (s.depth, -s.n_tokens))
            out[b, s.start:min(s.end, ly)] = mask_id
    return out


# ══ helpers ══════════════════════════════════════════════════════════════════════════════════════
def _topk_mask(scores: Tensor, quota: Tensor) -> Tensor:
    """`(B, T)` scores and a per-row `k` -> a bool mask selecting each row's top `k` finite scores.

    A per-row `k` is why this is a sort and a threshold rather than `torch.topk`: `topk` takes one
    `k` for the whole tensor, and looping per row would put a Python loop inside the denoising step.
    Rows whose `k` exceeds their finite count select only the finite ones — `-inf` never wins.
    """
    b, t = scores.shape
    order = scores.argsort(dim=1, descending=True)
    rank = torch.arange(t, device=scores.device).expand(b, t)
    chosen = rank < quota.clamp(min=0, max=t).unsqueeze(1)
    out = torch.zeros_like(scores, dtype=torch.bool)
    out.scatter_(1, order, chosen)
    return out & torch.isfinite(scores)


def _categorical(logits: Tensor, *, generator: torch.Generator | None) -> Tensor:
    """Sample an id per position from `(B, T, C)` logits. Draws on the generator's device."""
    b, t, c = logits.shape
    probs = torch.softmax(logits, dim=-1).reshape(-1, c)
    gdev = torch.device("cpu") if generator is None else generator.device
    idx = torch.multinomial(probs.to(gdev), num_samples=1, generator=generator)
    return idx.reshape(b, t).to(logits.device)


def masked_logits(model: Any, batch: Mapping[str, Any], y: Tensor) -> Tensor:
    """One decode over an already-encoded batch. Exposed because every diagnostic in this module and
    in `repair.py` needs exactly this and nothing else, and re-deriving it invites a second
    `_encode` per call — `BASE` is 5,120 of the 5,248 memory positions."""
    with torch.no_grad():
        return model.decode(encode_batch(model, batch), y)


__all__ = ["DEFAULT_STEPS", "ArSampler", "ConfidenceSampler", "OverfitResult", "PreservationBias",
           "SampleError", "SamplerConfig", "Sampled", "StepRecord", "masked_logits",
           "overfit_batch", "preservation_bias"]
