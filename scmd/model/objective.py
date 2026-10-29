"""§6's `1/t` masked cross-entropy over `[vocab ; pointer]`, and §9's matched autoregressive arm.

THE TWO ARMS ARE ONE MODEL AND TWO LOSSES
─────────────────────────────────────────
`xue2025anyorder`'s finding is that an AR-vs-MDM comparison is *architecturally confounded* unless
the arms are matched, and `plan/P4-model/caveats.md` §5 reduces the matching to one sentence:
`ScmdConfig.causal` is the only permitted difference. So `ArObjective` does not own a model. It
takes the SAME `Scmd` class, built through `ScmdConfig.matched_ar()`, and it REFUSES a bidirectional
one — as `MdlmObjective` refuses a causal one. Two objectives that silently accept either arm would
let §9 report a comparison in which the diffusion loss had been computed on a causal decoder, which
is a number nobody would question and which means nothing.

    MdlmObjective(model with causal=False)  ->  §6's NELBO
    ArObjective (model with causal=True)    ->  §9's baseline
    assert scmd.n_params() == ar.n_params()      the claim, checkable

WHAT THE `1/t` WEIGHT IS AND HOW IT IS CHECKED
──────────────────────────────────────────────
`scmd.model.noise.Schedule` derives the weight from `alpha` rather than writing `1/t`; this module
consumes it and never re-derives it. The check `[S10]` pre-registers has two halves, and they fail
in different ways:

  * **A hand-written value to 1e-6.** Catches an algebra slip — a `1/(1-t)`, a factor of `Ly`, a
    weight applied per batch instead of per position. Cheap and exact.
  * **The closed-form NELBO within `nelbo_rel_err_max = 0.02` over 1e5 samples.** Catches the thing
    the hand-written value cannot: whether the weight and the MASKING RATE agree. Under a
    context-independent model whose per-position cross-entropy is `c_i`, the estimator's expectation
    is

        E_t E_q [ (1/t) · Σ_{i masked} c_i ]  =  E_t [ (1/t) · t · Σ_i c_i ]  =  Σ_i c_i

    — exactly, for ANY distribution over `t`, because the `t` in the weight cancels the `t` in the
    masking probability. That cancellation is the entire content of MDLM's reduction, and it is the
    one property that breaks if the weight is right and the forward process is not (or the reverse).
    `nelbo_monte_carlo` runs the real `MdlmObjective` through the real `corrupt`, so the check is
    against the shipped code path and not against a re-derivation of it.

The estimator is unbiased but not free: `Var[X | t] = ((1−t)/t) · Σ c_i²`, so with `t ~ U(0.001,
0.999)` the per-sample relative standard deviation is `sqrt(E[1/t] − 1) / sqrt(n)` ≈ `2.43/√n` for
`n` equal-cost positions. 1e5 samples is what puts the 2% bound comfortably out of reach of noise,
and that is why the number is 1e5 rather than a round guess.

THE LOSS IS COMPUTED ON A GATHER, NOT ON A MULTIPLY
───────────────────────────────────────────────────
`[S10]` requires that unmasked logits have *exactly* zero gradient. `(ce * mask).sum()` does not
give that: it gives a gradient of exactly zero too, but only because `0 * x` is `0` — and the
backward pass has still built the full `(B, Ly, V+K)` softmax for positions that contribute nothing,
so a `NaN` at an unmasked position (a `-inf` row, a padded slot) propagates into the sum as `0 *
NaN = NaN`. `layers.masked_mean` carries the same lesson one layer down. So masked positions are
GATHERED first and the cross-entropy is computed on the flat vector, which makes "no gradient
outside the mask" structural and makes the loss's cost proportional to `t` rather than to `Ly`.

WHY A SUM AND A DENOMINATOR RATHER THAN A MEAN
──────────────────────────────────────────────
`LossTerms` mirrors what M5's training loop needs (`scmd.train.loop.MicroLoss`): both halves must be
additive across micro-batches or gradient accumulation is not exact under unequal masked-token
counts, which is `[S11]`'s `do_not_proceed_if`. The type is defined HERE rather than imported from
M5 because the module DAG runs M3 -> M5: `plan/plan.md` has P5 depending on P4, so an import the
other way would invert it. The field names and arity are deliberately identical, so M5's loop
consumes a `LossTerms` unchanged; `test_loss_terms_matches_the_training_loop_contract` is what keeps
the two from drifting.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Final

import torch
import torch.nn.functional as F
from torch import Tensor

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID, PROOF_ID
from scmd.model.heads import output_vocab
from scmd.model.noise import (BLOCK_LEN, BLOCK_UNITS, LINEAR, P_TAC, Corruption, Schedule, Span,
                              block_ar, corrupt)

#: `t` buckets for the per-bucket loss decomposition. Ten, matching `scmd.train.metrics.N_T_BUCKETS`
#: which owns the ten column names — asserted equal by a unit test rather than by an import, because
#: the dependency runs M3 -> M5 and not back. Bucket 0 is `t < 0.1`, where `1/t` weights hardest and
#: where R8's signature (bucket 0 diverging while the aggregate stays flat) would appear.
N_T_BUCKETS: Final[int] = 10


#: P17's per-position weighting knobs. Each default is today's objective, bit for bit.
#:
#:   `inv_t`  §6's `1/t` NELBO weight — the only weight `[S10]` checks.
#:   `flat`   weight 1 at every masked position (`shi2025reweighted`'s "simple" loss).
#:   `cart`   `ye2025dream` §4.2 Eq. 5, CONTEXT-ADAPTIVE: a masked position is weighted by how much
#:            unmasked context sits near it, `½ Σ_i 1[x_t^i unmasked] · Geo(p, |n−i|−1)`. It
#:            re-weights the `<pad>` tail IMPLICITLY, and that is why it is here: at high noise the
#:            tail pads far to the right of the proof have no unmasked neighbour and are
#:            down-weighted exactly where the loss is bloated, while content near the clean
#:            conditioning keeps its weight. At low noise a tail pad surrounded by unmasked pads is
#:            weighted UP — where its cross-entropy is ~0.003 and contributes nothing.
T_WEIGHTS: Final[tuple[str, ...]] = ("inv_t", "flat", "cart")
#: What a class weight does to the denominator. `base` keeps `denom = Σ base_w`, so down-weighting
#: the tail changes the gradient's DIRECTION and not its scale — the pre-clip norm, and therefore
#: whether `clip_norm` fires, stays where the control has it. `weighted` divides by the reweighted
#: sum (the literature's form), which at `pad_weight = 0.1` shrinks the denominator ~5x and would
#: re-enable clipping: a silent learning-rate change wearing a loss-weight's name.
#:
#: `content` (V6 generation 1, the A2 arm; M5 brief §3 variant A) divides by `Σ base_w` over the
#: CONTENT and POINTER positions only: `L = Σ_all cw·(1/t)·CE / Σ_{content+pointer} (1/t)`. The
#: numerator is unchanged from `base` (the tail is still scored, at `pad_weight`; `<eos>` at 1), so
#: the gradient on a content position no longer depends on how much `<pad>` the canvas carried,
#: and the split-batch identity still holds (one denominator per step, additive). `<eos>` IS
#: EXCLUDED FROM THE DENOMINATOR deliberately: an arm with the terminator and one without must
#: share the key, and the terminator is one position per row whose presence would otherwise move
#: the statistic between the two arms by exactly the thing being compared. Two consequences that
#: are measured, not assumed: (i) a micro-batch whose masked positions are ALL tail has `denom = 0`
#: with a finite `loss_sum` and is admitted (`LossTerms.check`, `MicroLoss.check`), backward-ed
#: and added — the step's `Σ denom` is what is divided by; (ii) content is a minority of the base
#: denominator, so the logged loss and the PRE-CLIP GRADIENT NORM grow by `D_base / D_content` and
#: `clip_norm = 1.0` would fire on most steps. That ratio is a property of the CANVAS, which
#: `len_bucket` sizes per micro-batch, so it depends on `micro_batch`: ~5x at the v6 arms' 8 x 8,
#: ~8.8x (content ~11.7%) on the full unbucketed 512 canvas (WP-M V06-02, real encode-view rows on
#: CPU; the "~11-12% / ~7x" this said was the unbucketed figure). `tools/measure/pad_norm_content.py`
#: measures it at the config's own geometry and reports the median
#: `D_base / D_content` and both pre-clip norms on a checkpoint; the deck pre-registers a
#: `clip_norm` rescale from that number, and A2 does not launch before it is measured.
PAD_NORMS: Final[tuple[str, ...]] = ("base", "weighted", "content")
#: Which positions `ArObjective` scores (`objective.ar_scoring`, the AR arm's own knob).
#:   * `all`     — every one of the `Ly` positions at weight 1, the `<pad>` tail included: every AR
#:                 run before 2026-10-13, and the default, bit for bit;
#:   * `natural` — the proof's own positions and the `<eos>` written after it (`with_eos`), and no
#:                 `<pad>`: X-074's objective, RULED by the maintainer 2026-10-13 (option (b) of
#:                 `doc/tree-train/proposal-arch.md` §1). See `ArObjective` for what it costs.
AR_SCORINGS: Final[tuple[str, ...]] = ("all", "natural")

#: Position classes over the decoder canvas. `tail` is every position past the proof's end that is
#: not the `<eos>` terminator; `pointer` is a gold id `>= V` inside the proof.
CLASS_CONTENT: Final[int] = 0
CLASS_POINTER: Final[int] = 1
CLASS_EOS: Final[int] = 2
CLASS_TAIL: Final[int] = 3
CLASS_NAMES: Final[tuple[str, ...]] = ("content", "pointer", "eos", "tail")

#: CART's kernel is truncated where `(1-p)^d` falls below this; the dropped mass is < 1e-6 of a
#: position's weight, far below bf16/fp32 noise in the loss.
_CART_TAIL_EPS: Final[float] = 1e-6


class ObjectiveError(ValueError):
    """A batch or a model that the objective refuses — the wrong arm, or a missing field."""


# ══ the loop's contract ══════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class LossTerms:
    """One micro-batch's contribution: a weighted SUM and its denominator, never a mean.

    `loss_sum` is `Σ_i w_i · ce_i` over this micro-batch's masked positions and is the tensor
    `.backward()` is called on. `denom` is `Σ_i w_i`. Both are additive across micro-batches, which
    is what makes accumulation exact when the micro-batches hold unequal numbers of masked tokens —
    the defect `loss = loss / accum_steps` reproduces and that no assertion inside a training loop
    can see.
    """

    loss_sum: Tensor
    denom: float
    n_masked: int
    bucket_sums: tuple[float, ...] = field(default_factory=lambda: (0.0,) * N_T_BUCKETS)
    bucket_denoms: tuple[float, ...] = field(default_factory=lambda: (0.0,) * N_T_BUCKETS)
    #: R9's two counts over this micro-batch's SCORED positions: how many the model predicts a
    #: pointer at, and how many the gold has one at. COUNTS and not fractions for the same reason
    #: `loss_sum` is a sum — they have to be additive across micro-batches holding unequal numbers
    #: of scored positions, and a mean-of-means over those is not the mean. The denominator is
    #: `n_masked`, which is already carried, so no third field is needed.
    #:
    #: `None` and not `0` as the default. `0` is R9's FIRED reading — "pointer emission collapsed
    #: to ~0" — so an objective that never counted would otherwise report the risk as firing.
    ptr_pred_n: int | None = None
    ptr_gold_n: int | None = None
    #: Examples this micro-batch covered. Not part of M5's `MicroLoss`, and last so the field order
    #: still matches it positionally; the NELBO estimator needs a per-example denominator that the
    #: masked-position count cannot supply.
    n_examples: int = 0

    def check(self) -> None:
        if not isinstance(self.loss_sum, Tensor) or self.loss_sum.dim() != 0:
            raise ObjectiveError(f"loss_sum must be a 0-dim tensor, got "
                                 f"{getattr(self.loss_sum, 'shape', type(self.loss_sum))}")
        if self.denom < 0 or (self.denom == 0 and (
                int(self.n_masked) == 0 or not math.isfinite(float(self.loss_sum.detach())))):
            raise ObjectiveError(
                f"denom must be positive, got {self.denom}. A micro-batch with no masked position "
                "contributes nothing and must not be yielded — dividing by it would put a NaN into "
                "the accumulated gradient. `corrupt` deliberately does NOT force a mask, because "
                "forcing one biases the NELBO estimator; the caller drops the micro-batch instead.")
        # `denom == 0` with masked positions and a finite sum is the TAIL-ONLY micro-batch under
        # `pad_norm = "content"` (`PAD_NORMS`): scored in the numerator, nothing in the
        # denominator. Admitted here and in `scmd.train.loop.MicroLoss.check`; the loop still
        # refuses a STEP whose micro-batches are all of that kind.
        if len(self.bucket_sums) != N_T_BUCKETS or len(self.bucket_denoms) != N_T_BUCKETS:
            raise ObjectiveError(f"bucket vectors must have {N_T_BUCKETS} entries")

    @property
    def mean(self) -> float:
        """The number a loss curve plots. `0.0` on an empty micro-batch rather than a `ZeroDivision`
        — an empty draw is a legitimate event at small `t`, and the NELBO estimator counts it."""
        return float(self.loss_sum.detach()) / self.denom if self.denom > 0 else 0.0


def t_bucket(t: Tensor) -> Tensor:
    """`t ∈ [0, 1)` -> `0..9`. The same partition `scmd.train.metrics` names its columns after."""
    return (t.detach().float() * N_T_BUCKETS).long().clamp_(0, N_T_BUCKETS - 1)


def _terms_from_positions(losses: Tensor, weights: Tensor, t_of_position: Tensor | None,
                          *, n_examples: int,
                          ptr_counts: tuple[int, int] | None = None,
                          denom_weights: Tensor | None = None) -> LossTerms:
    """Assemble `LossTerms` from per-masked-position losses. `losses` is FLAT, never a padded grid.

    Flat because the gather has already happened: a padded grid would need the mask re-derived here,
    and a second derivation of "which positions count" is a second thing that can disagree with the
    first.

    `denom_weights`, when given, is what the denominator sums instead of `weights` — the seam
    `pad_norm = "base"` uses to re-weight the numerator's classes without rescaling the step.
    """
    if losses.dim() != 1 or weights.shape != losses.shape:
        raise ObjectiveError(f"losses {tuple(losses.shape)} and weights {tuple(weights.shape)} must "
                             "both be flat vectors over the masked positions")
    dw = weights if denom_weights is None else denom_weights
    if dw.shape != losses.shape:
        raise ObjectiveError(f"denom_weights {tuple(dw.shape)} must match losses "
                             f"{tuple(losses.shape)}")
    terms = losses * weights
    sums = [0.0] * N_T_BUCKETS
    denoms = [0.0] * N_T_BUCKETS
    if t_of_position is not None and losses.numel():
        idx = t_bucket(t_of_position)
        bs = torch.zeros(N_T_BUCKETS, dtype=torch.float64)
        bd = torch.zeros(N_T_BUCKETS, dtype=torch.float64)
        bs.index_add_(0, idx.cpu(), terms.detach().double().cpu())
        bd.index_add_(0, idx.cpu(), dw.detach().double().cpu())
        sums, denoms = bs.tolist(), bd.tolist()
    return LossTerms(loss_sum=terms.sum(), denom=float(dw.detach().double().sum()),
                     n_masked=int(losses.numel()), bucket_sums=tuple(sums),
                     bucket_denoms=tuple(denoms),
                     ptr_pred_n=None if ptr_counts is None else int(ptr_counts[0]),
                     ptr_gold_n=None if ptr_counts is None else int(ptr_counts[1]),
                     n_examples=n_examples)


# ══ batch plumbing ═══════════════════════════════════════════════════════════════════════════════
#: What `scmd.data.dataset.collate` ships, minus the diagnostics. Named so a missing key fails with
#: the field's role rather than with a `KeyError` a reader has to interpret.
_REQUIRED: Final[tuple[str, ...]] = ("target", "target_mask", "premise", "premise_len",
                                     "premise_mask", "proof")
#: corpus v5e's two per-slot channels (`doc/v5e-model-2026-10-04.md` §7): `slot_handle` `(B, K)`
#: int64, each slot's own handle (−1 for padding), and `premise_role` `(B, K)` int64, each slot's
#: row kind (`ROLE_PAD` for padding). Shipped on capability, like `slot_adj`.
#: `premise_own_len` `(B, K)` int64 is the corpus v5e geometry's third (`ScmdConfig.pool_own`): each
#: slot's own-statement length; shipped only to a `pool_own` model, refused by any other.
V5E_KEYS: Final[tuple[str, ...]] = ("slot_handle", "premise_role", "premise_own_len")


def encode_batch(model: Any, batch: Mapping[str, Any]) -> Any:
    missing = [k for k in _REQUIRED if k not in batch]
    if missing:
        raise ObjectiveError(
            f"batch is missing {missing}. `scmd.data.dataset.collate` produces all of them; the "
            "three masks have no defaults anywhere in M3, which IS GAP-M3-001's fix.")
    # S30: the two capability-keyed channels ride along when the collate shipped them; `.get`
    # rather than a default because `Scmd.encode` itself refuses a channel/model mismatch loudly.
    # corpus v5e: `slot_handle` / `premise_role` are passed only when the batch carries them, so a
    # pre-v5e batch reaches `encode` with exactly the arguments it always did; a v5e model handed
    # such a batch refuses it for want of them (`SetEncoder.forward`).
    v5e = {key: batch[key] for key in V5E_KEYS if key in batch}
    if getattr(getattr(model, "cfg", None), "slot_pack", False) and "proof" in batch:
        # A length-bucketed batch: build the cross-attention BlockMask at its own proof canvas.
        v5e["q_len"] = int(batch["proof"].shape[1])
    return model.encode(batch["target"], batch["premise"], target_mask=batch["target_mask"],
                        premise_len=batch["premise_len"], premise_mask=batch["premise_mask"],
                        slot_adj=batch.get("slot_adj"), slot_sig=batch.get("slot_sig"), **v5e)


def require_arm(model: Any, *, causal: bool, who: str) -> None:
    """Refuse the wrong arm. The check §9's whole comparison rests on, made structural.

    A `MdlmObjective` computed on a causal decoder is a number that looks exactly like a diffusion
    loss and is not one; an `ArObjective` on a bidirectional decoder is a language model that can
    read its own answer. Neither raises, neither diverges, and both would be reported as §9's
    matched pair.
    """
    got = bool(getattr(getattr(model, "cfg", None), "causal", not causal))
    if got is not causal:
        raise ObjectiveError(
            f"{who} needs a model with causal={causal} and got causal={got}. §9's comparison is two "
            "arms differing in EXACTLY one flag (`ScmdConfig.matched_ar()`); computing the other "
            "arm's loss on this one produces a plausible number that means nothing.")


def _gather_masked(logits: Tensor, y0: Tensor, masked: Tensor) -> tuple[Tensor, Tensor]:
    """The one gather: `(scored logits, scored gold)`, flat, in `masked` order.

    The gather is the point (see the module docstring): positions outside `masked` never enter the
    graph, so their logit gradient is exactly zero and a non-finite row among them cannot reach the
    sum. Split out of `_masked_cross_entropy` so R9's pointer counts read the SAME gathered rows the
    loss does — a second gather would be a second definition of "which positions count", which is
    the thing `_terms_from_positions`' own docstring refuses.
    """
    sel = masked.reshape(-1)
    return logits.reshape(-1, logits.shape[-1])[sel], y0.reshape(-1)[sel]


def _ce_from_gathered(flat: Tensor, gold: Tensor) -> Tensor:
    """`float()` on the logits before `cross_entropy` keeps a bf16 run's loss accumulated in fp32,
    which is what every mixed-precision recipe does and what nothing here would otherwise do."""
    if flat.numel() == 0:
        return flat.new_zeros((0,))
    return F.cross_entropy(flat.float(), gold, reduction="none")


def _masked_cross_entropy(logits: Tensor, y0: Tensor, masked: Tensor) -> Tensor:
    """Flat per-position cross-entropy over the masked positions only, in that order."""
    return _ce_from_gathered(*_gather_masked(logits, y0, masked))


def _pointer_counts(flat: Tensor, gold: Tensor, vocab_size: int) -> tuple[int, int]:
    """R9's two counts over already-gathered scored rows: `(predicted pointers, gold pointers)`.

    §5.3's output space is `[vocab ; K pointers]`, so "the model emitted a pointer" is exactly
    `argmax >= vocab_size`. R9's named failures are emission collapsing to ~0 and to ~100%, and the
    band `scmd.report.queries` reads is a factor of five either side of the GOLD rate — which is why
    the gold count is taken here rather than assumed: without it the only available comparison is
    `[S9]`'s init-time band, measured before any training.

    ONE `.tolist()`, not two. Both counts are stacked into a single tensor first, so this costs one
    device sync per micro-batch rather than two — and `_terms_from_positions` already pays one for
    `denom`, so the marginal cost is the argmax itself.

    The argmax runs on `flat` in whatever dtype autocast produced, not on the fp32 copy the loss
    makes. A bf16 tie could fall the other way; R9's band is a factor of five, so it cannot move.
    """
    if flat.numel() == 0:
        return 0, 0
    counts = torch.stack([(flat.argmax(-1) >= vocab_size).sum(),
                          (gold >= vocab_size).sum()]).detach()
    pred_n, gold_n = counts.tolist()
    return int(pred_n), int(gold_n)


# ══ P17: position classes, the `<eos>` terminator, context-adaptive weights ═══════════════════════
def _tail_mask(proof: Tensor, proof_mask: Tensor | None) -> Tensor:
    """Positions past the proof's end. `proof_mask` when the collate shipped it (the real path);
    `proof == PAD_ID` otherwise (synthetic sources, which never write an interior pad)."""
    if proof_mask is None:
        return proof == PAD_ID
    return ~proof_mask.to(device=proof.device, dtype=torch.bool)


def with_eos(proof: Tensor, proof_mask: Tensor, *, eos_id: int = EOS_ID) -> Tensor:
    """`proof` with `<eos>` written at each row's first tail position `L`, where `L < Ly`.

    A row whose proof fills the canvas (`L == Ly`) is unchanged: the canvas end is its end. Pointer
    ids and every position before `L` are untouched, so the transform commutes with the labels.
    Applied in the OBJECTIVE, not in `collate`, so `batch_golden.npz` and every eval tool that reads
    a batch see the corpus exactly as before, and the one function below is the only definition of
    where the terminator goes.
    """
    if proof_mask is None:
        raise ObjectiveError("eos_terminator needs `proof_mask` in the batch — it is what says "
                             "where each proof ends; `scmd.data.dataset.collate` ships it")
    pm = proof_mask.to(device=proof.device, dtype=torch.bool)
    lengths = pm.sum(dim=1)
    ly = int(proof.shape[1])
    rows = torch.nonzero(lengths < ly, as_tuple=True)[0]
    out = proof.clone()
    if rows.numel():
        out[rows, lengths[rows]] = int(eos_id)
    return out


def position_classes(y0: Tensor, proof_mask: Tensor | None, vocab_size: int, *,
                     eos_id: int = EOS_ID) -> Tensor:
    """`(B, Ly)` long: CLASS_CONTENT / CLASS_POINTER / CLASS_EOS / CLASS_TAIL per position.

    `y0` is the TRAINING target (after `with_eos` when the terminator is on). An `<eos>` is only
    recognised past the proof's end, so a corpus that never writes one — every corpus to date —
    has an empty eos class and the tail is exactly `~proof_mask`.
    """
    tail = _tail_mask(y0, proof_mask)
    eos = tail & (y0 == int(eos_id))
    tail = tail & ~eos
    pointer = ~tail & ~eos & (y0 >= int(vocab_size))
    cls = torch.full_like(y0, CLASS_CONTENT, dtype=torch.long)
    cls[pointer] = CLASS_POINTER
    cls[eos] = CLASS_EOS
    cls[tail] = CLASS_TAIL
    return cls


def cart_weights(masked: Tensor, p: float, *, prefix: bool = True) -> Tensor:
    """`(B, Ly)` float32: `ye2025dream` Eq. 5 at every position, `½ Σ_i 1[i unmasked] Geo(p, |n−i|−1)`.

    `Geo(p, k) = p (1−p)^k`. Computed as ONE 1-D convolution of the unmasked indicator with the
    kernel `p (1−p)^{|d|−1}` (`d ≠ 0`), truncated where the kernel falls below `_CART_TAIL_EPS`,
    which is `O(B · Ly · kernel)` and negligible beside the decoder.

    `prefix` counts a virtual CLEAN token at position −1. SCMD's canvas has no clean left context of
    its own — TARGET and BASE reach the decoder only through cross-attention, whereas Dream's prompt
    sits in the sequence — so without it every position is context-free at `t → 1` and CART cannot
    tell the head of the canvas from its tail. With it, position `n` gains `½ p (1−p)^n`: early
    content keeps weight at high noise, and the far `<pad>` tail does not.
    """
    if not 0.0 < p < 1.0:
        raise ObjectiveError(f"cart_p must be in (0, 1), got {p}")
    b, ly = masked.shape
    unmasked = (~masked).to(torch.float32)
    reach = int(math.ceil(math.log(_CART_TAIL_EPS / p) / math.log(1.0 - p))) + 1
    d_max = max(1, min(ly - 1, reach))
    d = torch.arange(-d_max, d_max + 1, device=masked.device, dtype=torch.float32)
    kernel = p * (1.0 - p) ** (d.abs() - 1.0)
    kernel[d_max] = 0.0
    w = 0.5 * F.conv1d(unmasked.unsqueeze(1), kernel.view(1, 1, -1), padding=d_max).squeeze(1)
    if prefix:
        n = torch.arange(ly, device=masked.device, dtype=torch.float32)
        w = w + 0.5 * p * (1.0 - p) ** n
    return w


@dataclass(frozen=True)
class ScoredPositions:
    """Everything `terms` computes before folding, flat over the masked positions in mask order.

    The seam P17's diagnostics and the in-loop class split read, so a class loss or a class
    gradient is taken on the SAME gather, weights and classes the training loss uses — never a
    re-derivation of "which positions count".
    """

    losses: Tensor
    base_weights: Tensor
    classes: Tensor
    t_pos: Tensor
    flat: Tensor
    gold: Tensor
    corruption: Corruption
    enc: Any
    ptr_counts: tuple[int, int]
    n_examples: int


# ══ §6's objective ═══════════════════════════════════════════════════════════════════════════════
class MdlmObjective:
    """§6's `1/t` masked cross-entropy over the augmented `[vocab ; pointer]` output space.

    Stateless apart from its configuration: `__call__(model, batch)` is `scmd.train.loop.LossFn`'s
    signature, so M5's loop injects an instance and never learns what a diffusion time is.

    `generator` is held rather than seeded per call, because the corruption must advance: two
    consecutive steps that drew the same mask would train on half the corpus and report a loss curve
    that falls for the wrong reason. A run reproduces by seeding this generator, which is what
    `seed=` does, and `[S11]`'s bitwise-resume test is what checks the state survives a checkpoint.
    """

    def __init__(self, *, schedule: Schedule = LINEAR, p_tac: float = P_TAC, seed: int = 0,
                 mask_id: int = MASK_ID, ptr_aux_weight: float = 0.0,
                 pad_weight: float = 1.0, pad_norm: str = "base", eos_terminator: bool = False,
                 t_weight: str = "inv_t", cart_p: float = 0.0, cart_prefix: bool = True,
                 eos_id: int = EOS_ID, p_block: float = 0.0, block_len: int = BLOCK_LEN,
                 block_unit: str = "fixed") -> None:
        if not 0.0 <= p_tac <= 1.0:
            raise ObjectiveError(f"p_tac must be in [0, 1], got {p_tac}")
        if ptr_aux_weight < 0.0:
            raise ObjectiveError(f"ptr_aux_weight must be >= 0, got {ptr_aux_weight}")
        if not pad_weight > 0.0:
            raise ObjectiveError(
                f"pad_weight must be > 0, got {pad_weight}. Zero is refused, not merely "
                "discouraged: length is expressed ONLY by the tail, and a model with no pad loss "
                "cannot decide where a proof ends (VSR-DLLM 2605.28456: WER 17.8% at oracle length, "
                "275% when the model chose it).")
        if pad_norm not in PAD_NORMS:
            raise ObjectiveError(f"pad_norm {pad_norm!r} must be one of {PAD_NORMS}")
        if t_weight not in T_WEIGHTS:
            raise ObjectiveError(f"t_weight {t_weight!r} must be one of {T_WEIGHTS}")
        if t_weight == "cart" and not 0.0 < cart_p < 1.0:
            raise ObjectiveError(f"t_weight = 'cart' needs cart_p in (0, 1), got {cart_p}")
        if t_weight != "cart" and cart_p != 0.0:
            raise ObjectiveError(f"cart_p = {cart_p} is set but t_weight = {t_weight!r}; a knob "
                                 "that does nothing is refused rather than ignored")
        if not 0.0 <= p_block <= 1.0:
            raise ObjectiveError(f"p_block must be in [0, 1], got {p_block}")
        if int(block_len) < 1:
            raise ObjectiveError(f"block_len must be >= 1, got {block_len}")
        if block_unit not in BLOCK_UNITS:
            raise ObjectiveError(f"block_unit {block_unit!r} must be one of {BLOCK_UNITS}")
        if p_block == 0.0 and (int(block_len) != BLOCK_LEN or block_unit != "fixed"):
            raise ObjectiveError(f"block_len = {block_len} / block_unit = {block_unit!r} are set but "
                                 "p_block = 0; a knob that does nothing is refused rather than "
                                 "ignored")
        if p_block > 0.0 and t_weight == "cart":
            raise ObjectiveError(
                "p_block > 0 with t_weight = 'cart' is refused: CART weights a masked position by "
                "its unmasked neighbours, and a block row's later blocks are masked by construction "
                "rather than by `t`, so CART would read the block cut as noise and the block-AR "
                "estimator's `n · w(t)` would no longer be the weight it is exact for")
        #: X-071's block-AR masking (`scmd.model.noise.block_ar`). `p_block = 0` — the default and
        #: every config before X-071 — never calls `block_ar`, so nothing is drawn from the
        #: generator and the corruption is the object `corrupt` returns (`test_model_block_ar.py`).
        self.p_block = float(p_block)
        self.block_len = int(block_len)
        self.block_unit = str(block_unit)
        #: P17. Each at its default reproduces today's objective bitwise
        #: (`test_objective_pad_eos.py`); `reweighted` is False exactly then.
        self.pad_weight = float(pad_weight)
        self.pad_norm = str(pad_norm)
        self.eos_terminator = bool(eos_terminator)
        self.t_weight = str(t_weight)
        self.cart_p = float(cart_p)
        self.cart_prefix = bool(cart_prefix)
        self.eos_id = int(eos_id)
        self.schedule = schedule
        self.p_tac = float(p_tac)
        self.mask_id = int(mask_id)
        #: S30's `s30-ptraux` SCREEN PROBE — the proxy task in the loop: a slot-level BCE asking
        #: "is this slot gold", queried by the target summary through the pointer head. 0.0 (the
        #: default and every non-probe config) is EXACTLY the shipped objective. Report-only and
        #: never promotable this campaign ([S30]'s clause): it changes the OBJECTIVE, and an arm
        #: that also changed its representation would be measuring two things under one name.
        self.ptr_aux_weight = float(ptr_aux_weight)
        self.generator = torch.Generator(device="cpu").manual_seed(int(seed))

    # ── the forward process ──────────────────────────────────────────────────────────────────────
    def draw(self, batch: Mapping[str, Any], *, t: Tensor | None = None) -> Corruption:
        """One draw of `q(y_t | y_0)` for this batch. Separated from `terms` so a test — or a
        preservation-bias probe — can hold the corruption fixed while varying the model."""
        y0 = self.target(batch)
        if t is None:
            t = self.schedule.sample_t(int(y0.shape[0]), generator=self.generator,
                                       device=y0.device)
        spans = batch.get("spans") if self.p_tac > 0.0 else None
        if self.p_tac > 0.0 and spans is None:
            raise ObjectiveError(
                f"p_tac = {self.p_tac} but the batch carries no `spans`. §6's tactic granularity "
                "comes from the REPL's syntax tree, not from a regex, and M3 cannot recover it — "
                "the tokeniser-side spans must be collated in. Set p_tac = 0 to train token-wise.")
        tactic_blocks = self.p_block > 0.0 and self.block_unit == "tactic"
        if tactic_blocks and batch.get("spans") is None:
            raise ObjectiveError(
                "block_unit = 'tactic' but the batch carries no `spans`; the block cut reads the "
                "same REPL spans `p_tac` does. Use block_unit = 'fixed' to cut token blocks.")
        # `batch_spans` HERE, not at a call site: the batch carries plain pairs (the collate
        # contract — a frozen dataclass does not survive a DataLoader), and until S25's seam test
        # no batch had ever carried the key, so this line's absence was invisible: the raw pairs
        # went straight to `corrupt`, which wants `Span`s, and the first real spans-bearing batch
        # died on `.start`. The named test said "rebuilt at the objective" and checked the adapter
        # in isolation — the S16 lesson, one module further down than S16 found it.
        c = corrupt(y0, t=t, schedule=self.schedule,
                    spans=batch_spans(spans) if spans is not None else None, p_tac=self.p_tac,
                    generator=self.generator, mask_id=self.mask_id)
        if self.p_block == 0.0:
            return c
        # X-071. After `corrupt`'s draws, so the token rows are corrupted exactly as at p_block = 0.
        return block_ar(c, y0, proof_lengths(batch), p_block=self.p_block,
                        block_len=self.block_len, unit=self.block_unit,
                        spans=batch_spans(batch["spans"]) if tactic_blocks else None,
                        generator=self.generator, mask_id=self.mask_id)

    # ── the loss ─────────────────────────────────────────────────────────────────────────────────
    @property
    def reweighted(self) -> bool:
        """True iff any P17 weighting knob is off its default — the only case `terms` leaves the
        shipped arithmetic."""
        return self.t_weight != "inv_t" or self.pad_weight != 1.0 or self.pad_norm != "base"

    def target(self, batch: Mapping[str, Any]) -> Tensor:
        """The training target: `batch["proof"]`, with `<eos>` written at each proof's end when
        `eos_terminator` is on. The corruption, the gold labels and the classes all read this."""
        y0 = batch["proof"]
        if not self.eos_terminator:
            return y0
        return with_eos(y0, batch.get("proof_mask"), eos_id=self.eos_id)

    def score_positions(self, model: Any, batch: Mapping[str, Any], *,
                        corruption: Corruption | None = None) -> ScoredPositions:
        """The unfolded half of `terms`: per-masked-position losses, base weights and classes."""
        require_arm(model, causal=False, who="MdlmObjective")
        c = self.draw(batch) if corruption is None else corruption
        y0 = self.target(batch)
        enc = encode_batch(model, batch)
        logits = model.decode(enc, c.y_noisy)
        flat, gold = _gather_masked(logits, y0, c.masked)
        losses = _ce_from_gathered(flat, gold)
        ptr = _pointer_counts(flat, gold, output_vocab(model.cfg))
        # `t` is per EXAMPLE and the weight is constant across that example's masked positions, so
        # the broadcast is an expand-and-select rather than a per-position draw. Selecting with the
        # same flat mask keeps the three vectors index-aligned by construction.
        sel = c.masked.reshape(-1)
        t_pos = c.t.to(logits.device).unsqueeze(1).expand_as(c.masked).reshape(-1)[sel]
        if c.row_scale is not None:
            # X-071: a block row's positions carry `n · w(t)` (`noise.block_ar`). Multiplied in
            # float64 before the cast, as the `1/t` weight itself is. `row_scale` is None on every
            # corruption a `p_block = 0` objective makes, so this branch is never entered there.
            scale_pos = c.row_scale.to(device=logits.device, dtype=torch.float64).unsqueeze(1) \
                .expand_as(c.masked).reshape(-1)[sel]
            base = (self.schedule.weight(t_pos) if self.t_weight == "inv_t"
                    else torch.ones_like(scale_pos))
            weights = (base * scale_pos).to(losses.dtype)
        elif self.t_weight == "inv_t":
            weights = self.schedule.weight(t_pos).to(losses.dtype)
        elif self.t_weight == "flat":
            weights = torch.ones_like(losses)
        else:
            weights = cart_weights(c.masked.to(logits.device), self.cart_p,
                                   prefix=self.cart_prefix).reshape(-1)[sel].to(losses.dtype)
        classes = position_classes(y0, batch.get("proof_mask"), output_vocab(model.cfg),
                                   eos_id=self.eos_id).reshape(-1)[sel]
        return ScoredPositions(losses=losses, base_weights=weights, classes=classes, t_pos=t_pos,
                               flat=flat, gold=gold, corruption=c, enc=enc, ptr_counts=ptr,
                               n_examples=int(y0.shape[0]))

    def class_weights(self, classes: Tensor, dtype: torch.dtype) -> Tensor:
        """Per-position multiplier: `pad_weight` on the tail, 1 elsewhere (`<eos>` included)."""
        w = torch.ones(classes.shape, dtype=dtype, device=classes.device)
        if self.pad_weight != 1.0:
            w = torch.where(classes == CLASS_TAIL, torch.full_like(w, self.pad_weight), w)
        return w

    def fold(self, s: ScoredPositions) -> LossTerms:
        """`ScoredPositions -> LossTerms`. At defaults this is exactly the shipped fold."""
        if not self.reweighted:
            return _terms_from_positions(s.losses, s.base_weights, s.t_pos,
                                         ptr_counts=s.ptr_counts, n_examples=s.n_examples)
        cw = self.class_weights(s.classes, s.losses.dtype)
        loss_w = s.base_weights * cw
        if self.pad_norm == "content":
            # The base weight on content and pointer positions, 0 on `<eos>` and the tail — see
            # `PAD_NORMS` for why `<eos>` is out. The numerator is `base`'s.
            keep = (s.classes == CLASS_CONTENT) | (s.classes == CLASS_POINTER)
            denom_w = torch.where(keep, s.base_weights, torch.zeros_like(s.base_weights))
        elif self.pad_norm == "base":
            denom_w = s.base_weights
        else:
            denom_w = loss_w
        return _terms_from_positions(s.losses, loss_w, s.t_pos, ptr_counts=s.ptr_counts,
                                     n_examples=s.n_examples, denom_weights=denom_w)

    def terms(self, model: Any, batch: Mapping[str, Any], *,
              corruption: Corruption | None = None) -> LossTerms:
        """`(model, batch) -> LossTerms`. The corruption is drawn here unless one is supplied."""
        s = self.score_positions(model, batch, corruption=corruption)
        out = self.fold(s)
        if self.ptr_aux_weight > 0.0:
            aux = self._ptr_aux(model, batch, s.enc)
            # Folded as `+ w · aux_mean · denom`, so each micro-batch's ratio reads
            # `main_mean + w · aux_mean`. Across micro-batches with unequal masked counts this is
            # approximate where the main term is exact — acceptable for a REPORT-ONLY probe and
            # stated here rather than discovered; an adopted objective would need the
            # `Accumulator`-exact fold.
            out = replace(out, loss_sum=out.loss_sum + self.ptr_aux_weight * aux * out.denom)
        return out

    def _ptr_aux(self, model: Any, batch: Mapping[str, Any], enc: Any) -> Tensor:
        """Mean BCE over REAL slots: pointer-head score of (target summary, slot) vs is-gold.

        The gold mask is DERIVED FROM THE PROOF LABELS (`V + slot` ids), never from a new collate
        key — the labels the main loss already trains on, aggregated to slot level, so no channel
        the model could read at inference enters the batch.

        ON A TARGET-POINTER SHARD (corpus_v5c) the statement's own slots are visible to the query
        through the target's pointers, so part of "is this slot gold" is answerable from the
        statement. That is BY DESIGN and this loss is kept unchanged: the maintainer ruled the
        target's vocabulary legitimate information (2026-09-26, ruling 3) — at inference the
        statement is given, so a model that reads it is not cheating.
        """
        v = output_vocab(model.cfg)
        proof = batch["proof"]
        slot_mask = enc.slot_mask
        k = int(slot_mask.shape[1])
        is_ptr = (proof >= v) & (proof < v + k)
        gold = torch.zeros_like(slot_mask, dtype=torch.bool)
        b_idx = torch.arange(proof.shape[0], device=proof.device).unsqueeze(1).expand_as(proof)
        gold[b_idx[is_ptr], (proof - v)[is_ptr]] = True
        tmask = batch["target_mask"].unsqueeze(-1).to(enc.mem.dtype)
        lt = int(batch["target"].shape[1])
        tsum = (enc.mem[:, :lt] * tmask).sum(1) / tmask.sum(1).clamp(min=1.0)
        scores = model.ptr.logits(tsum.unsqueeze(1), enc.pooled, slot_mask).squeeze(1)
        real = slot_mask.reshape(-1)
        return F.binary_cross_entropy_with_logits(
            scores.reshape(-1)[real], gold.reshape(-1)[real].to(scores.dtype))

    __call__ = terms


# ══ §9's matched arm ═════════════════════════════════════════════════════════════════════════════
class ArObjective:
    """The autoregressive baseline: next-token cross-entropy on the SAME model with `causal=True`.

    THE SHIFT IS THE ONLY THING THIS CLASS DECIDES, AND IT IS WORTH STATING. Position `i` reads
    `[<proof>, y_0, …, y_{i-1}]` and predicts `y_i`. The start symbol is `<proof>` (`PROOF_ID`)
    rather than a fresh token because §5.3's output space has no room for one — an id outside
    `[0, V+K)` has no embedding, and adding a token would change `V` and therefore the parameter
    count, which is the one quantity §9's comparison is not allowed to move.

    UNDER `scoring = "all"` (the default, and every AR run before 2026-10-13), every one of the
    `Ly` positions is scored, `<eos>` and the `<pad>` tail included, because the diffusion arm
    scores them too (§6: the model learns to place `<eos>`). Scoring the AR arm only up to the
    proof's end would hand it a shorter, easier sequence and make the comparison a comparison of
    two tasks.

    UNDER `scoring = "natural"` THAT ARGUMENT IS SET ASIDE, BY RULING. The maintainer ruled on
    2026-10-13 that X-074 — the matched flat AR arm at v5e geometry — trains NATURAL AR (option (b)
    of `doc/tree-train/proposal-arch.md` §1): the target is `with_eos(proof, proof_mask)`, and the
    scored positions are the proof's own and the `<eos>` written after it, never a `<pad>`. A row
    whose proof fills the canvas has no `<eos>` (the canvas end is its end, as `with_eos` says) and
    scores all `Ly` positions. The loss is a mean per scored token. Natural AR implies the
    terminator, so the diffusion knobs `eos_terminator` / `pad_weight` / `pad_norm` stay refused on
    the AR arm (`RunSpec.check_objective_knobs`) — this class writes the `<eos>` itself.

    WHAT IT COSTS, STATED RATHER THAN ARGUED. The pair departs from the matched-TASK rule above: the
    v5e diffusion control scores `<eos>` at 1 and the tail at `pad_weight = 0.1`, so the two arms'
    scored sets differ by the tail, and their losses are per-token means over different sets — never
    compare them across arms (R9's `ptr_frac_pred` was already read per arm for the same reason).
    What it buys is that under bucketed canvases (`data.len_bucket`) the AR loss no longer depends
    on how long a batch's arbitrary `<pad>` tail happens to be. The comparison the pair is for is
    verified pass@k, which reads only the text up to `<eos>` on both arms. The option rejected as
    the recommendation (a, "mirror") would have kept the scored set identical; it was not chosen.

    No `t`, so the bucket vectors are zero: `loss_by_t` is a diffusion diagnostic, and reporting the
    AR arm's loss in bucket 0 would put a number under a column heading that does not describe it.
    """

    def __init__(self, *, bos_id: int = PROOF_ID, scoring: str = "all",
                 eos_id: int = EOS_ID) -> None:
        if scoring not in AR_SCORINGS:
            raise ObjectiveError(f"ArObjective scoring {scoring!r} must be one of {AR_SCORINGS}")
        self.bos_id = int(bos_id)
        self.scoring = str(scoring)
        self.eos_id = int(eos_id)

    def target(self, batch: Mapping[str, Any]) -> Tensor:
        """The sequence the arm is trained to emit: the proof as shipped under `all`, and the proof
        with its `<eos>` under `natural` — `with_eos`, the one definition of where it goes."""
        y0 = batch["proof"]
        if self.scoring == "all":
            return y0
        if batch.get("proof_mask") is None:
            raise ObjectiveError("ar_scoring = 'natural' needs `proof_mask` in the batch — it is "
                                 "what says where each proof ends; `scmd.data.dataset.collate` "
                                 "ships it")
        return with_eos(y0, batch["proof_mask"], eos_id=self.eos_id)

    def scored(self, batch: Mapping[str, Any]) -> Tensor:
        """`(B, Ly)` bool: the positions the loss reads. All of them under `all`; under `natural`
        the proof's prefix and the `<eos>` position after it, `min(L + 1, Ly)` per row."""
        y0 = batch["proof"]
        if self.scoring == "all":
            return torch.ones_like(y0, dtype=torch.bool)
        pm = batch.get("proof_mask")
        if pm is None:
            raise ObjectiveError("ar_scoring = 'natural' needs `proof_mask` in the batch — it is "
                                 "what says where each proof ends; `scmd.data.dataset.collate` "
                                 "ships it")
        lengths = pm.to(device=y0.device, dtype=torch.bool).sum(dim=1)
        ly = int(y0.shape[1])
        upto = torch.clamp(lengths + 1, max=ly)
        return torch.arange(ly, device=y0.device).unsqueeze(0) < upto.unsqueeze(1)

    def terms(self, model: Any, batch: Mapping[str, Any]) -> LossTerms:
        require_arm(model, causal=True, who="ArObjective")
        if batch["proof"].dim() != 2:
            raise ObjectiveError(f"proof must be (B, Ly), got {tuple(batch['proof'].shape)}")
        if self.scoring == "natural":
            return self._natural_terms(model, batch)
        y0 = batch["proof"]
        bos = torch.full((y0.shape[0], 1), self.bos_id, dtype=y0.dtype, device=y0.device)
        y_in = torch.cat([bos, y0[:, :-1]], dim=1)
        enc = encode_batch(model, batch)
        logits = model.decode(enc, y_in)
        scored = torch.ones_like(y0, dtype=torch.bool)
        flat, gold = _gather_masked(logits, y0, scored)
        losses = _ce_from_gathered(flat, gold)
        # R9 is read on both arms. The AR arm scores EVERY position (the `<pad>` tail included, see
        # the class docstring), so its denominator is `Ly` rather than the masked count — which is
        # why `run.ptr_frac_pred` is compared against each arm's own gold rate and never across arms.
        return _terms_from_positions(losses, torch.ones_like(losses), None,
                                     ptr_counts=_pointer_counts(flat, gold,
                                                                output_vocab(model.cfg)),
                                     n_examples=int(y0.shape[0]))

    def _natural_terms(self, model: Any, batch: Mapping[str, Any]) -> LossTerms:
        """`scoring = "natural"` (X-074, ruled 2026-10-13): the shift is the same — position `i`
        reads `[<proof>, y_0 … y_{i−1}]` of the `<eos>`-carrying target — and only the proof's
        positions and its `<eos>` are gathered. Teacher forcing past the `<eos>` feeds `<pad>`s the
        loss never reads; causality means no scored position can see them."""
        y0 = self.target(batch)
        scored = self.scored(batch)
        bos = torch.full((y0.shape[0], 1), self.bos_id, dtype=y0.dtype, device=y0.device)
        y_in = torch.cat([bos, y0[:, :-1]], dim=1)
        enc = encode_batch(model, batch)
        logits = model.decode(enc, y_in)
        flat, gold = _gather_masked(logits, y0, scored)
        losses = _ce_from_gathered(flat, gold)
        # Denominator = the number of scored tokens, so the loss is a per-token mean over the
        # proof and its terminator. R9's gold rate is read over the same set (no `<pad>` in it),
        # which is a different population from the `all` arm's — another reason it is per arm.
        return _terms_from_positions(losses, torch.ones_like(losses), None,
                                     ptr_counts=_pointer_counts(flat, gold,
                                                                output_vocab(model.cfg)),
                                     n_examples=int(y0.shape[0]))

    __call__ = terms


# ══ the closed-form check ════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class NelboCheck:
    """`[S10]`'s `obj.nelbo_rel_err`, with everything needed to read it.

    `closed_form` is `Σ_i c_i` — the sum of per-position cross-entropies — and it is the exact value
    of `E_t E_q [(1/t) Σ_{masked} c_i]` **only when the model is context-independent**, i.e. when
    `c_i` does not depend on which other positions were masked. That is why the check runs against a
    fixed-logit stub and not against a trained checkpoint: with a real model the expectation has no
    closed form at all, and the identity being checked — that the `1/t` weight cancels the masking
    rate — is a property of the objective, not of the weights.
    """

    estimate: float
    closed_form: float
    rel_err: float
    samples: int
    stderr: float

    def as_dict(self) -> dict[str, float | int]:
        return {"estimate": self.estimate, "closed_form": self.closed_form,
                "rel_err": self.rel_err, "samples": self.samples, "stderr": self.stderr}


def per_position_ce(model: Any, batch: Mapping[str, Any], *,
                    y_noisy: Tensor | None = None) -> Tensor:
    """`(B, Ly)` cross-entropy of the gold token at every position, at a fully-masked input.

    The closed form's `c_i`. Fully masked by default because that is the `t → 1` endpoint, where a
    context-independent stub and a real model happen to agree on what "no context" means; for the
    stub the choice is irrelevant, and stating it explicitly is what keeps the check honest about
    which model class it applies to.
    """
    y0 = batch["proof"]
    y = torch.full_like(y0, MASK_ID) if y_noisy is None else y_noisy
    with torch.no_grad():
        logits = model.decode(encode_batch(model, batch), y)
        return F.cross_entropy(logits.float().reshape(-1, logits.shape[-1]), y0.reshape(-1),
                               reduction="none").reshape(y0.shape)


def nelbo_monte_carlo(objective: MdlmObjective, model: Any, batch: Mapping[str, Any], *,
                      samples: int = 100_000, chunk: int = 1000) -> NelboCheck:
    """Monte-Carlo the `1/t` objective against `Σ_i c_i` over `samples` draws of `(t, mask)`.

    Runs the SHIPPED path — `MdlmObjective.terms`, which calls `noise.corrupt` — so the check covers
    the weight and the forward process together. `batch` is expanded to `chunk` copies of its first
    example, one per draw: the closed form is then a single number, and every draw is an independent
    sample of the same quantity rather than an average over a batch whose examples have different
    `c_i` (which would still be unbiased, and would make the reported `stderr` uninterpretable).

    An all-unmasked draw contributes exactly 0 and IS COUNTED. Skipping it — which a loop guarding
    `denom > 0` naturally does — deletes the low-`t` tail from the estimator and biases it upward,
    and the bias is invisible because the surviving samples all look fine.
    """
    if samples <= 0 or chunk <= 0:
        raise ObjectiveError(f"samples ({samples}) and chunk ({chunk}) must be positive")
    one = {k: (v[:1] if isinstance(v, Tensor) else v) for k, v in batch.items()}
    closed = float(per_position_ce(model, one).sum())
    if closed <= 0.0:
        raise ObjectiveError(
            "the closed form is 0 — every gold token has probability 1 under this model, so the "
            "relative error has no denominator. Use a stub whose logits are not already the answer.")

    total = 0.0
    total_sq = 0.0
    drawn = 0
    with torch.no_grad():
        while drawn < samples:
            n = min(chunk, samples - drawn)
            rep = {k: (v.expand(n, *v.shape[1:]) if isinstance(v, Tensor) and v.shape[0] == 1
                       else v) for k, v in one.items()}
            if "spans" in one:
                rep["spans"] = [one["spans"][0]] * n
            c = objective.draw(rep)
            enc = encode_batch(model, rep)
            logits = model.decode(enc, c.y_noisy)
            ce = F.cross_entropy(logits.float().reshape(-1, logits.shape[-1]),
                                 rep["proof"].reshape(-1), reduction="none").reshape(c.masked.shape)
            w = objective.schedule.weight(c.t).to(ce.device).unsqueeze(1)
            if c.row_scale is not None:
                # X-071: a block row's estimator carries its block count (`noise.block_ar`).
                w = w * c.row_scale.to(device=ce.device, dtype=w.dtype).unsqueeze(1)
            # Per-DRAW totals, not a batch mean: the variance of the estimator is what `stderr`
            # reports, and a mean over the chunk would hide it.
            per_draw = (ce * c.masked.to(ce.dtype) * w).sum(dim=1).double()
            total += float(per_draw.sum())
            total_sq += float((per_draw ** 2).sum())
            drawn += n
    est = total / drawn
    var = max(total_sq / drawn - est * est, 0.0)
    return NelboCheck(estimate=est, closed_form=closed, rel_err=abs(est - closed) / closed,
                      samples=drawn, stderr=(var / drawn) ** 0.5)


def hand_written_weights() -> Mapping[float, float]:
    """`t -> 1/t`, written out by hand for `[S10]`'s 1e-6 comparison.

    Literal decimals rather than `1/t` evaluated in the test, because a test that computes its own
    expectation the same way the code does compares an expression to a rearrangement of itself. The
    endpoints are §6's `t_min` and `t_max`, so a schedule whose support silently changed shows up
    here too.
    """
    return {
        0.001: 1000.0,
        0.01: 100.0,
        0.1: 10.0,
        0.25: 4.0,
        0.5: 2.0,
        0.8: 1.25,
        0.999: 1.001001001001001,
    }


def proof_lengths(batch: Mapping[str, Any]) -> Tensor:
    """`(B,)` long: each row's proof length, before any `<eos>` the objective writes.

    `proof_mask` when the collate shipped it (the real path, a prefix mask); the count of non-pad
    ids otherwise (synthetic sources, which never write an interior pad) — `_tail_mask`'s rule.
    """
    proof = batch["proof"]
    pm = batch.get("proof_mask")
    if pm is None:
        return (proof != PAD_ID).sum(dim=1)
    return pm.to(device=proof.device, dtype=torch.bool).sum(dim=1)


def batch_spans(rows: Sequence[Sequence[tuple[int, int]]]) -> list[list[Span]]:
    """`[[(s, e), …], …] -> [[Span, …], …]`. The one adapter between a collated batch and `noise`.

    Spans travel as plain pairs through a `DataLoader` because a frozen dataclass does not survive
    the default collate, and rebuilding them at the objective is cheaper than teaching the loader
    about M3's types.
    """
    return [[Span(int(a), int(b)) for a, b in row] for row in rows]


# ══ A6 (X-083 phase 2): the dynamic-vocabulary objective ══════════════════════════════════════════
#: The key a DV source puts in a micro-batch EVERY example of which was refused at load (the value is
#: how many): there is nothing to collate, so `DvObjective.terms` returns an EMPTY `LossTerms` (no
#: scored position, `denom` 0), which `Trainer.run_step` adds without a backward (`_empty_micro`)
#: and counts the examples of — the A6 source's refusals are counted, never silently dropped.
DV_EMPTY: Final[str] = "dv_empty"


def dv_position_classes(y0: Tensor, proof_mask: Tensor | None, layout: Any, *,
                        eos_id: int = EOS_ID) -> Tensor:
    """`position_classes` over A6's joint columns: CLASS_POINTER is a POINTER AT A DECLARATION
    (entry, target binder, proof binder — `layout.is_pointer`), never an ALLOCATE column, which is
    CLASS_CONTENT (a declaration is content the proof writes, as a binder's name was); the eos and
    tail classes are `position_classes`'s, by `proof_mask`."""
    tail = _tail_mask(y0, proof_mask)
    eos = tail & (y0 == int(eos_id))
    tail = tail & ~eos
    pointer = ~tail & ~eos & layout.is_pointer(y0)
    cls = torch.full_like(y0, CLASS_CONTENT, dtype=torch.long)
    cls[pointer] = CLASS_POINTER
    cls[eos] = CLASS_EOS
    cls[tail] = CLASS_TAIL
    return cls


class DvObjective:
    """§6's `1/t` masked cross-entropy over A6's joint `[V_out | K | Lt | Ly | 4]` columns
    (`scmd.model.dv.DvLayout`), with R14's coupled draw (`scmd.model.noise.corrupt_coupled`).

    The estimator is `MdlmObjective`'s at its defaults — gather the masked positions, cross-entropy
    against the gold column, weight `schedule.weight(t)`, sum and denominator — and it stays EXACT
    under D6 because R14 couples each proof declaration with its uses at DRAW time: one coin per
    merged unit, so every position's masking marginal is `mask_prob(t)` and the weight that cancels
    it is unchanged (design note §7, Q9 (c); `test_model_dv_noise.py` measures the per-position
    rate).

    TWO P17 KNOBS, AND ONLY TWO (WP-E3): `eos_terminator` and `pad_weight`, because A6 is read
    against A0 and A0 trains with both (`configs/pilot40m-v6.toml`'s `[objective]`). Each is
    `MdlmObjective`'s own rule on the same classes (`with_eos` at each proof's first tail position —
    an `<eos>` is a static column, `< V_out` — and the tail weighted by `pad_weight` in the numerator
    with `pad_norm = "base"`'s denominator). At their defaults the fold is the WP-E2-model one
    exactly. `pad_norm != "base"`, `t_weight`, `p_block` and the pointer auxiliary stay off: each is
    a second decision for A6 and would be its own arm (`scmd.train.run._objective_for` refuses them).

    `ptr_pred_n` / `ptr_gold_n` count POINTERS AT DECLARATIONS (entry, target binder, proof binder
    columns; not allocations) over the scored positions — R9's two counts restated over A6's
    output (the band itself is the gates' to restate).
    """

    def __init__(self, *, schedule: Schedule = LINEAR, p_tac: float = P_TAC, seed: int = 0,
                 mask_id: int = MASK_ID, eos_terminator: bool = False, pad_weight: float = 1.0,
                 eos_id: int = EOS_ID) -> None:
        if not 0.0 <= p_tac <= 1.0:
            raise ObjectiveError(f"p_tac must be in [0, 1], got {p_tac}")
        if not pad_weight > 0.0:
            raise ObjectiveError(f"pad_weight must be > 0, got {pad_weight} (MdlmObjective's rule)")
        self.schedule = schedule
        self.p_tac = float(p_tac)
        self.mask_id = int(mask_id)
        self.eos_terminator = bool(eos_terminator)
        self.pad_weight = float(pad_weight)
        self.eos_id = int(eos_id)
        self.generator = torch.Generator(device="cpu").manual_seed(int(seed))

    def target(self, batch: Mapping[str, Any]) -> Tensor:
        """The training target in joint columns: `batch["proof"]`, with `<eos>` written at each
        proof's end when `eos_terminator` is on (`with_eos`, MdlmObjective's one definition)."""
        y0 = batch["proof"]
        if not self.eos_terminator:
            return y0
        return with_eos(y0, batch.get("proof_mask"), eos_id=self.eos_id)

    def draw(self, batch: Mapping[str, Any], *, t: Tensor | None = None) -> Corruption:
        from scmd.model.noise import corrupt_coupled

        if DV_EMPTY in batch:
            raise ObjectiveError("an A6 micro-batch every example of which was refused at load has "
                                 "nothing to corrupt (the training step skips it, `terms`)")
        y0 = self.target(batch)
        if "couple_of" not in batch:
            raise ObjectiveError("a DV batch carries `couple_of` (R14's declaration of each proof "
                                 "use); without it the draw cannot keep D6 and the 1/t weight both")
        if t is None:
            t = self.schedule.sample_t(int(y0.shape[0]), generator=self.generator,
                                       device=y0.device)
        spans = batch.get("spans") if self.p_tac > 0.0 else None
        if self.p_tac > 0.0 and spans is None:
            raise ObjectiveError(f"p_tac = {self.p_tac} but the batch carries no `spans`")
        return corrupt_coupled(y0, t=t, couple_of=batch["couple_of"], schedule=self.schedule,
                               spans=batch_spans(spans) if spans is not None else None,
                               p_tac=self.p_tac, generator=self.generator, mask_id=self.mask_id)

    def score_positions(self, model: Any, batch: Mapping[str, Any], *,
                        corruption: Corruption | None = None) -> ScoredPositions:
        """The unfolded half of `terms` (`MdlmObjective.score_positions`'s shape, so the in-loop
        eval's class split reads an A6 run as it reads a flat one): per-masked-position losses, the
        `1/t` base weights, `dv_position_classes`, the gathered logits and gold columns."""
        require_arm(model, causal=False, who="DvObjective")
        if not getattr(model.cfg, "dv", False):
            raise ObjectiveError("DvObjective needs a dv=True model")
        c = self.draw(batch) if corruption is None else corruption
        y0 = self.target(batch)
        denc = model.encode_dv(batch)
        logits = model.decode_dv(denc, c.y_noisy)
        layout = model.dv_layout(denc, int(y0.shape[1]))
        flat, gold = _gather_masked(logits, y0, c.masked)
        losses = _ce_from_gathered(flat, gold)
        sel = c.masked.reshape(-1)
        t_pos = c.t.to(logits.device).unsqueeze(1).expand_as(c.masked).reshape(-1)[sel]
        weights = self.schedule.weight(t_pos).to(losses.dtype)
        pred = flat.argmax(-1)
        counts = (int(layout.is_pointer(pred).sum()), int(layout.is_pointer(gold).sum()))
        classes = dv_position_classes(y0, batch.get("proof_mask"), layout,
                                      eos_id=self.eos_id).reshape(-1)[sel]
        return ScoredPositions(losses=losses, base_weights=weights, classes=classes, t_pos=t_pos,
                               flat=flat, gold=gold, corruption=c, enc=denc, ptr_counts=counts,
                               n_examples=int(y0.shape[0]))

    def fold(self, s: ScoredPositions) -> LossTerms:
        """`ScoredPositions -> LossTerms`: the `1/t` fold, with the tail at `pad_weight` in the
        numerator and the base weights in the denominator (`pad_norm = "base"`) when it is set."""
        if self.pad_weight == 1.0:
            return _terms_from_positions(s.losses, s.base_weights, s.t_pos,
                                         ptr_counts=s.ptr_counts, n_examples=s.n_examples)
        cw = torch.where(s.classes == CLASS_TAIL, torch.full_like(s.base_weights, self.pad_weight),
                         torch.ones_like(s.base_weights))
        return _terms_from_positions(s.losses, s.base_weights * cw, s.t_pos,
                                     ptr_counts=s.ptr_counts, n_examples=s.n_examples,
                                     denom_weights=s.base_weights)

    def terms(self, model: Any, batch: Mapping[str, Any], *,
              corruption: Corruption | None = None) -> LossTerms:
        if DV_EMPTY in batch:
            z = torch.zeros(0)
            return _terms_from_positions(z, z, None, ptr_counts=(0, 0), n_examples=0)
        return self.fold(self.score_positions(model, batch, corruption=corruption))

    __call__ = terms


def dv_pointer_accuracy(logits: Tensor, gold: Tensor, layout: Any,
                        positions: Tensor | None = None) -> tuple[int, int]:
    """`(correct, n)` over positions whose gold is a POINTER AT A DECLARATION: the argmax equals it.
    `positions` (bool, `gold`'s shape) restricts the count, e.g. to the masked positions."""
    sel = layout.is_pointer(gold)
    if positions is not None:
        sel = sel & positions
    pred = logits.argmax(-1)
    return int((pred[sel] == gold[sel]).sum()), int(sel.sum())


__all__ = ["AR_SCORINGS", "CLASS_CONTENT", "CLASS_EOS", "CLASS_NAMES", "CLASS_POINTER",
           "CLASS_TAIL", "DV_EMPTY", "N_T_BUCKETS", "PAD_NORMS", "T_WEIGHTS", "ArObjective", "DvObjective",
           "LossTerms", "MdlmObjective", "dv_pointer_accuracy",
           "NelboCheck", "ObjectiveError", "ScoredPositions", "batch_spans", "cart_weights",
           "dv_position_classes", "encode_batch", "hand_written_weights", "nelbo_monte_carlo", "per_position_ce",
           "position_classes", "proof_lengths", "require_arm", "t_bucket", "with_eos"]
