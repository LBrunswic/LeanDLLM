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

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Final

import torch
import torch.nn.functional as F
from torch import Tensor

from scmd.common.schemas import MASK_ID, PROOF_ID
from scmd.model.noise import LINEAR, P_TAC, Corruption, Schedule, Span, corrupt

#: `t` buckets for the per-bucket loss decomposition. Ten, matching `scmd.train.metrics.N_T_BUCKETS`
#: which owns the ten column names — asserted equal by a unit test rather than by an import, because
#: the dependency runs M3 -> M5 and not back. Bucket 0 is `t < 0.1`, where `1/t` weights hardest and
#: where R8's signature (bucket 0 diverging while the aggregate stays flat) would appear.
N_T_BUCKETS: Final[int] = 10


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
        if self.denom <= 0:
            raise ObjectiveError(
                f"denom must be positive, got {self.denom}. A micro-batch with no masked position "
                "contributes nothing and must not be yielded — dividing by it would put a NaN into "
                "the accumulated gradient. `corrupt` deliberately does NOT force a mask, because "
                "forcing one biases the NELBO estimator; the caller drops the micro-batch instead.")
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
                          ptr_counts: tuple[int, int] | None = None) -> LossTerms:
    """Assemble `LossTerms` from per-masked-position losses. `losses` is FLAT, never a padded grid.

    Flat because the gather has already happened: a padded grid would need the mask re-derived here,
    and a second derivation of "which positions count" is a second thing that can disagree with the
    first.
    """
    if losses.dim() != 1 or weights.shape != losses.shape:
        raise ObjectiveError(f"losses {tuple(losses.shape)} and weights {tuple(weights.shape)} must "
                             "both be flat vectors over the masked positions")
    terms = losses * weights
    sums = [0.0] * N_T_BUCKETS
    denoms = [0.0] * N_T_BUCKETS
    if t_of_position is not None and losses.numel():
        idx = t_bucket(t_of_position)
        bs = torch.zeros(N_T_BUCKETS, dtype=torch.float64)
        bd = torch.zeros(N_T_BUCKETS, dtype=torch.float64)
        bs.index_add_(0, idx.cpu(), terms.detach().double().cpu())
        bd.index_add_(0, idx.cpu(), weights.detach().double().cpu())
        sums, denoms = bs.tolist(), bd.tolist()
    return LossTerms(loss_sum=terms.sum(), denom=float(weights.detach().double().sum()),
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


def encode_batch(model: Any, batch: Mapping[str, Any]) -> Any:
    missing = [k for k in _REQUIRED if k not in batch]
    if missing:
        raise ObjectiveError(
            f"batch is missing {missing}. `scmd.data.dataset.collate` produces all of them; the "
            "three masks have no defaults anywhere in M3, which IS GAP-M3-001's fix.")
    # S30: the two capability-keyed channels ride along when the collate shipped them; `.get`
    # rather than a default because `Scmd.encode` itself refuses a channel/model mismatch loudly.
    return model.encode(batch["target"], batch["premise"], target_mask=batch["target_mask"],
                        premise_len=batch["premise_len"], premise_mask=batch["premise_mask"],
                        slot_adj=batch.get("slot_adj"), slot_sig=batch.get("slot_sig"))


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
                 mask_id: int = MASK_ID, ptr_aux_weight: float = 0.0) -> None:
        if not 0.0 <= p_tac <= 1.0:
            raise ObjectiveError(f"p_tac must be in [0, 1], got {p_tac}")
        if ptr_aux_weight < 0.0:
            raise ObjectiveError(f"ptr_aux_weight must be >= 0, got {ptr_aux_weight}")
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
        y0 = batch["proof"]
        if t is None:
            t = self.schedule.sample_t(int(y0.shape[0]), generator=self.generator,
                                       device=y0.device)
        spans = batch.get("spans") if self.p_tac > 0.0 else None
        if self.p_tac > 0.0 and spans is None:
            raise ObjectiveError(
                f"p_tac = {self.p_tac} but the batch carries no `spans`. §6's tactic granularity "
                "comes from the REPL's syntax tree, not from a regex, and M3 cannot recover it — "
                "the tokeniser-side spans must be collated in. Set p_tac = 0 to train token-wise.")
        # `batch_spans` HERE, not at a call site: the batch carries plain pairs (the collate
        # contract — a frozen dataclass does not survive a DataLoader), and until S25's seam test
        # no batch had ever carried the key, so this line's absence was invisible: the raw pairs
        # went straight to `corrupt`, which wants `Span`s, and the first real spans-bearing batch
        # died on `.start`. The named test said "rebuilt at the objective" and checked the adapter
        # in isolation — the S16 lesson, one module further down than S16 found it.
        return corrupt(y0, t=t, schedule=self.schedule,
                       spans=batch_spans(spans) if spans is not None else None, p_tac=self.p_tac,
                       generator=self.generator, mask_id=self.mask_id)

    # ── the loss ─────────────────────────────────────────────────────────────────────────────────
    def terms(self, model: Any, batch: Mapping[str, Any], *,
              corruption: Corruption | None = None) -> LossTerms:
        """`(model, batch) -> LossTerms`. The corruption is drawn here unless one is supplied."""
        require_arm(model, causal=False, who="MdlmObjective")
        c = self.draw(batch) if corruption is None else corruption
        enc = encode_batch(model, batch)
        logits = model.decode(enc, c.y_noisy)
        flat, gold = _gather_masked(logits, batch["proof"], c.masked)
        losses = _ce_from_gathered(flat, gold)
        ptr = _pointer_counts(flat, gold, int(model.cfg.vocab_size))
        # `t` is per EXAMPLE and the weight is constant across that example's masked positions, so
        # the broadcast is an expand-and-select rather than a per-position draw. Selecting with the
        # same flat mask keeps the three vectors index-aligned by construction.
        t_pos = c.t.to(logits.device).unsqueeze(1).expand_as(c.masked).reshape(-1)[
            c.masked.reshape(-1)]
        weights = self.schedule.weight(t_pos).to(losses.dtype)
        out = _terms_from_positions(losses, weights, t_pos, ptr_counts=ptr,
                                    n_examples=int(batch["proof"].shape[0]))
        if self.ptr_aux_weight > 0.0:
            aux = self._ptr_aux(model, batch, enc)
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
        """
        v = int(model.cfg.vocab_size)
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

    Every one of the `Ly` positions is scored, `<eos>` and the `<pad>` tail included, because the
    diffusion arm scores them too (§6: the model learns to place `<eos>`). Scoring the AR arm only up
    to the proof's end would hand it a shorter, easier sequence and make the comparison a comparison
    of two tasks.

    No `t`, so the bucket vectors are zero: `loss_by_t` is a diffusion diagnostic, and reporting the
    AR arm's loss in bucket 0 would put a number under a column heading that does not describe it.
    """

    def __init__(self, *, bos_id: int = PROOF_ID) -> None:
        self.bos_id = int(bos_id)

    def terms(self, model: Any, batch: Mapping[str, Any]) -> LossTerms:
        require_arm(model, causal=True, who="ArObjective")
        y0 = batch["proof"]
        if y0.dim() != 2:
            raise ObjectiveError(f"proof must be (B, Ly), got {tuple(y0.shape)}")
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
                                                                int(model.cfg.vocab_size)),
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


def batch_spans(rows: Sequence[Sequence[tuple[int, int]]]) -> list[list[Span]]:
    """`[[(s, e), …], …] -> [[Span, …], …]`. The one adapter between a collated batch and `noise`.

    Spans travel as plain pairs through a `DataLoader` because a frozen dataclass does not survive
    the default collate, and rebuilding them at the objective is cheaper than teaching the loader
    about M3's types.
    """
    return [[Span(int(a), int(b)) for a, b in row] for row in rows]


__all__ = ["N_T_BUCKETS", "ArObjective", "LossTerms", "MdlmObjective", "NelboCheck",
           "ObjectiveError", "batch_spans", "encode_batch", "hand_written_weights",
           "nelbo_monte_carlo", "per_position_ce", "require_arm", "t_bucket"]
