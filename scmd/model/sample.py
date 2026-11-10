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
from typing import Any, Final, Protocol, runtime_checkable

import torch
from torch import Tensor

from scmd.common.schemas import EOS_ID, MASK_ID, PAD_ID, PROOF_ID
from scmd.model.heads import carry_over_unmask
from scmd.model.noise import Span
from scmd.model.objective import LossTerms, MdlmObjective, encode_batch, require_arm

#: §6: "32–64 denoising steps with confidence-ordered unmasking". The low end is the default because
#: every step is a full decoder pass and the repair loop runs up to four of these per candidate.
DEFAULT_STEPS: Final[int] = 32

#: What to do when the tempered DRAW returns `<pad>` at a position whose own argmax is content —
#: GAP-M3-005's decision surface, enumerated so a typo is a refusal rather than a silent baseline.
PAD_DRAW_POLICIES: Final[frozenset[str]] = frozenset({"commit", "greedy", "remask"})

#: What `_quota`'s linear schedule is linear IN. See `SamplerConfig.schedule_domain`.
SCHEDULE_DOMAINS: Final[frozenset[str]] = frozenset({"block", "eligible"})

#: WP-J: `ptr_slots_min`'s "top candidates" — a position is a forced-pointer candidate when one of
#: its this-many most probable ids is a NEW pointer id. A constant rather than a knob: the draw CLI
#: records it beside `ptr_slots_min` in the manifest's sampler block, so a change here is a
#: different sampler signature rather than a silent one.
PTR_SLOTS_TOPK: Final[int] = 4


class SampleError(ValueError):
    """A sampling request that cannot be honoured — the wrong arm, or a shape that does not fit."""


@dataclass(frozen=True)
class PolicyObs:
    """What a denoising policy may read at one step — P12's observable, materialised.

    The 2026-08-11 decision's environment spec, verbatim: *observable = logits/probabilities;
    action = token to demask/remask*. This is that observable, taken at the exact point in the loop
    where the shipped sampler is about to rank — every tensor is the loop's own, not a copy of the
    trajectory, so a policy reads precisely what the confidence ordering reads plus the full
    constrained logits. Frozen, and every field documents which loop variable it is.
    """

    #: 1-indexed step and the schedule's budget.
    step: int
    steps: int
    #: `(B, Ly)` — the current block; `mask_id` where undecided.
    y: Tensor
    #: `(B, Ly)` bool — positions still masked at this step.
    masked: Tensor
    #: `(B, Ly)` bool — the loop's `eligible`: what `_topk_mask` may pick from, R10 applied.
    eligible: Tensor
    #: `(B, Ly)` float — the SHIPPED ranking (confidence with R10 exclusion and the unrankable
    #: fallback already applied). `-inf` outside its support. A policy that returns this tensor
    #: unchanged IS the shipped sampler — the DDPD fixed-planner identity `[S23]` gates on.
    rank: Tensor
    #: `(B, Ly)` float — untempered probability of the token about to be committed.
    conf: Tensor
    #: `(B, Ly)` long — the argmax ids (R10 is a statement about these).
    greedy: Tensor
    #: `(B, Ly, V+K)` float — the carry-over-constrained logits, post `pad_logit_bias`.
    logits: Tensor
    #: `(B,)` long — how many positions `_quota` grants this step (final-step override applied).
    quota: Tensor
    #: `(B,)` long — masked positions left, per example.
    remaining: Tensor


@runtime_checkable
class DenoisePolicy(Protocol):
    """A trainable ordering over the demask action — the M9 seam, typed where it plugs in.

    `rank(obs)` returns `(B, Ly)` float scores. The sampler keeps every invariant itself: scores
    apply only where the shipped ranking is finite (its own support), so R10's exclusion, the
    unrankable fallback, the absorbing property and the quota/termination arithmetic hold whatever
    the policy returns. The Protocol lives here (M3) because the sampler must be able to TYPE the
    seam without importing `scmd.rl` — M9 imports M3, never the reverse.
    """

    def rank(self, obs: PolicyObs) -> Tensor: ...


#: P17's terminator modes; see `SamplerConfig.eos_mode`.
EOS_MODES: Final[tuple[str, ...]] = ("off", "cut", "void")


def _first_index(mask: Tensor) -> Tensor:
    """Per row, the index of the first True, or `Ly` where there is none."""
    ly = mask.shape[1]
    pos = torch.arange(ly, device=mask.device).expand_as(mask)
    return torch.where(mask, pos, torch.full_like(pos, ly)).min(dim=1).values


def _eos_ban_pad(logits: Tensor, y: Tensor, masked: Tensor, cfg: SamplerConfig) -> Tensor:
    """`<pad>` -> `-inf` at masked positions left of the terminator (see `SamplerConfig.eos_mode`)."""
    committed = (~masked) & (y == cfg.eos_id)
    if cfg.eos_mode == "cut":
        committed = committed | (masked & (logits.argmax(dim=-1) == cfg.eos_id))
    first = _first_index(committed)
    left = torch.arange(y.shape[1], device=y.device).unsqueeze(0) < first.unsqueeze(1)
    ban = masked & left
    if not bool(ban.any()):
        return logits
    out = logits.clone()
    out[..., cfg.pad_id] = out[..., cfg.pad_id].masked_fill(ban, float("-inf"))
    return out


@dataclass(frozen=True)
class SamplerConfig:
    """Everything that makes one reverse trajectory different from another.

    `exclude_pad_from_ranking` is R10 and defaults to `True`. It is a FLAG rather than a hard-coded
    rule for one reason: `plan/P4-model/caveats.md` §4 requires the failure to be demonstrated, and
    a failure that cannot be turned back on cannot be demonstrated. It must never be `False` in a
    run, which is why `[S10]`'s test asserts the default rather than passing it explicitly.

    EVERYTHING BELOW `mask_id` IS A MITIGATION KNOB AND EVERY ONE OF THEM DEFAULTS TO TODAY'S
    BEHAVIOUR, BITWISE. That is the property the whole campaign rests on: `[S10]`'s overfit fixture,
    `[S11]`'s bitwise resume and every committed temperature row must be unable to move when this
    block grows. Two of the defaults are inert for a stronger reason than "the branch is skipped" —
    at `temperature == 0` the draw IS the argmax, so `pad_draw_policy` cannot distinguish its three
    values and `top_p`/`top_k` have nothing to truncate. `plan/P8-gate/sampler-screen.md` is the
    protocol these serve; `scmd.eval.variants` is the table of named combinations, and it lives
    there rather than here because this module is R4's critical path and an experiment table is not.
    """

    steps: int = DEFAULT_STEPS
    #: R10. `False` reproduces LLaDA's reported truncation and exists for that test only.
    exclude_pad_from_ranking: bool = True
    #: 0.0 is greedy. Anything above samples from the constrained distribution, which is what §9's
    #: pass@k needs — `n = 64` identical greedy samples would make pass@64 equal pass@1.
    temperature: float = 0.0
    pad_id: int = PAD_ID
    mask_id: int = MASK_ID

    # ── F1: what happens when the DRAW is `<pad>` at a position whose own argmax is content ───────
    #: `"commit"` is today and is GAP-M3-005: the drawn `<pad>` is committed, is absorbing, and is
    #: then deleted by `render_proof`, splicing two fragments. `"greedy"` commits the argmax there
    #: instead; `"remask"` withdraws the position from `take` and lets a later step decide it.
    pad_draw_policy: str = "commit"

    # ── F1 by construction, and the cheapest guidance available ──────────────────────────────────
    #: Nucleus / top-k over the TEMPERED draw distribution. `None`/`0` disable. These remove the
    #: low-probability tail the whole leak class lives in, rather than repairing its consequences.
    top_p: float | None = None
    top_k: int = 0

    # ── F3: the reachability lever ───────────────────────────────────────────────────────────────
    #: Added to the `<pad>` logit at MASKED positions only, before any softmax — so it moves `greedy`
    #: and therefore R10 itself. Negative makes `<pad>` lose argmaxes it holds today. It is the only
    #: knob that can touch a target `gold_path` reports as unreachable at every temperature.
    pad_logit_bias: float = 0.0

    # ── F2: whether the confidence ordering ever binds ────────────────────────────────────────────
    #: `"block"` is today's `_quota` — linear in `n0` over the whole `Ly` block. `"eligible"` spreads
    #: the ELIGIBLE count over the REMAINING steps, so the ordering decides which of them goes first
    #: instead of taking all of them at once.
    schedule_domain: str = "block"
    #: Hard cap on positions finalised per example per step. 0 disables.
    max_take_per_step: int = 0
    #: `wu2025fastdllm`'s rule: finalise only positions whose confidence clears this, but never fewer
    #: than the row's best one, and never at `step == steps` where the budget is spent. `None`
    #: disables.
    conf_threshold: float | None = None
    #: F2b — the maintainer's 2026-08-22 proposal, from the ceiling review: under the shipped
    #: schedule a short proof is finalised in effectively one step (the quota never binds) and the
    #: rest of the canvas is pad, so proof VARIATIONS are mangled at birth. This knob makes the
    #: opening of the proof sequential: while an example's committed CONTENT count is below
    #: `ceil(frac · (content_done + eligible_now))` — i.e. while the first ~frac of the proof's
    #: estimated extent is being written — its quota is 1, one token per step in confidence order.
    #: After the prefix the schedule reverts to the configured domain. Applies to RANKABLE rows
    #: only (an all-pad tail gains nothing from being serialized), and the `step == steps`
    #: take-everything override still terminates the loop, so a proof longer than the step budget
    #: degrades to a parallel final commit rather than an infinite loop. 0.0 is off, bitwise.
    seq_prefix_frac: float = 0.0
    #: WHICH single token the prefix commits each step. `"confidence"` follows the shipped ranking.
    #: `"position"` commits the LEFTMOST eligible position — the maintainer's superposition model
    #: (2026-08-22) is the reason this exists: at a mode-mixture position the marginal is FLAT, so
    #: confidence order commits the tokens the modes AGREE on first and defers the mode-DECIDING
    #: tokens past the prefix; a Lean proof diverges at its head (`simp` vs `rw` vs `exact`), so
    #: positional order spends the sequential budget exactly where the mode is chosen. Inert unless
    #: `seq_prefix_frac > 0`.
    seq_prefix_order: str = "confidence"

    # ── classifier-free-style guidance ───────────────────────────────────────────────────────────
    #: 1.0 is off, and off means the second encode and the second decode do not happen — not
    #: `u + 1.0 * (c - u)`, which is arithmetically equal and not bitwise equal. The UNCONDITIONAL
    #: batch is the caller's (`scmd.data.ablate` through `scmd.eval.ablations`), never built here:
    #: `harness.py` states that rule one layer up and it applies one layer down.
    guidance_scale: float = 1.0

    # ── G: the `<eos>` terminator (P17) ──────────────────────────────────────────────────────────
    #: For a checkpoint trained with `objective.eos_terminator`, where `<eos>` marks the proof's end
    #: and `<pad>` is filler only. `"off"` is today. `"cut"`: at masked positions LEFT of the
    #: leftmost committed-or-predicted `<eos>` the `<pad>` logit is `-inf` (no interior pad, so no
    #: splice), and once an `<eos>` is committed every masked position right of it is forced to
    #: `<pad>`. `"void"` (VoidPadding 2606.17999's reading): `<pad>` is banned left of the leftmost
    #: COMMITTED `<eos>` only, so before any `<eos>` exists the whole canvas is rankable content.
    #: `render_proof` already cuts at the first `<eos>`.
    eos_mode: str = "off"
    eos_id: int = EOS_ID

    # ── X-064: early exit, an EXACT shortcut (a cost knob, never a behaviour knob) ───────────────
    #: End the reverse loop once EVERY row of the batch has (a) a committed `<eos>` and (b) every
    #: position left of its first committed `<eos>` committed. WHY NOTHING DECODED CAN CHANGE:
    #:   1. The process is absorbing: `take ⊆ masked`, `settle` rewrites only takes, and the
    #:      `eos_mode` fill writes only masked positions — a committed position is never written
    #:      again. So the prefix `[0, f)` and the `<eos>` at `f` are final at the moment of exit.
    #:   2. No later commit can put an `<eos>` LEFT of `f`: every position there is committed.
    #:      So `f` stays the row's first `<eos>` in the final canvas.
    #:   3. Every consumer cuts at the first `<eos>` (`split_at_eos`; `decode2.decode_proof` cuts
    #:      before it parses), so positions right of `f` — the only ones later steps could write —
    #:      are discarded. Under `grammar` they are not even constrained (`ViewGrammar.scan`'s
    #:      `live` is False right of the first committed `<eos>`), so `settle` never re-draws there.
    #:   4. Rows of one batch never read each other (one `decode` per row), so stopping the batch
    #:      changes no row's computation before the exit.
    #: Hence the decoded text (and `n_real`/`n_ptr`/`n_core`, which also read the cut stream) is
    #: identical to the full loop's. What DOES differ: `y` right of `f` (filled with `<pad>`
    #: without a model call instead of being sampled), `resolved_at` there, `steps_taken`, the
    #: counters and the trace — none of which a draw records.
    #:
    #: THE GENERATOR IS LEFT EXACTLY WHERE THE FULL LOOP WOULD LEAVE IT, so a target's LATER
    #: batches (which share the generator in `v5e_draw.draw_target`) are also identical. That is
    #: computable, and therefore done, only when each remaining step's RNG use is known without the
    #: model: at `temperature > 0` with `max_take_per_step == 1` (and no `"remask"`, which can
    #: withdraw a take) every step < `steps` takes exactly one position per row with anything
    #: masked, so the full loop would run `min(max_row_masked, steps - step)` more steps, each one
    #: `_categorical` draw (one `exponential_`) over the same `(B·Ly, C)` shape and no `settle`
    #: re-draw (point 3); the post-loop fill is an argmax. `_burn_draws` replays those draws'
    #: consumption — a Philox offset jump on CUDA, measured per card; the same `exponential_` calls
    #: on CPU — since it is a function of the shape alone. At `temperature == 0` there is
    #: no RNG and any schedule is allowed. Any other combination is REFUSED rather than allowed to
    #: drift the generator silently.
    early_exit: bool = False
    #: X-064: COMPACTION, the per-row half of `early_exit`. A row that is DONE in `early_exit`'s
    #: sense (an `<eos>` committed, everything left of it committed) stays done — the process is
    #: absorbing — and nothing later steps write in it is ever decoded. With `compact`, the decoder
    #: runs on the not-yet-done rows only; a done row's logits are a constant stand-in (`<mask>`
    #: excluded), and EVERYTHING ELSE in the step still runs over the full batch: the categorical
    #: draw is over the same `(B·Ly, C)` shape (so the generator is consumed exactly as without it,
    #: and each live row draws the same random numbers), `settle` sees the full batch and can never
    #: re-draw in a done row (its positions are right of the row's first committed `<eos>`, where
    #: the grammar is not live), and the loop's length is unchanged. What decides whether a live row's
    #: trajectory is BITWISE the uncompacted one is therefore one property of the model: that
    #: `decode(enc[rows], y[rows]) == decode(enc, y)[rows]` — row independence holds mathematically
    #: and is a fact about the kernels for the bits. It is measured on the real checkpoint before
    #: use (`doc/seq-early-exit.md`); the draws are samples of the same per-row process either way.
    #: Refused with guidance (a second decoder this does not slice) and with a flex `BlockMask`; at
    #: `temperature > 0` it needs `early_exit`'s regime (`max_take_per_step == 1`, no `"remask"`),
    #: where a row's per-step take count — and so the loop's length — does not read its logits.
    compact: bool = False
    #: X-064: decode through `scmd.model.shared_mem.SharedMemDecoder` — every row of the batch
    #: shares one encoding (the draw's replicated example), so each decoder layer's cross-attention
    #: K/V is projected ONCE and the batch is folded into the query axis. The same function, not
    #: the same kernel launch: NOT promised bitwise, measured before use. Refused with guidance.
    shared_memory: bool = False

    # ── WP-J (X-087 (iv)): the pointer controls ───────────────────────────────────────────────────
    #: The v5e training review (2026-10-18): the pointer policy exists under teacher forcing and
    #: vanishes at sampling (sampled pointer share 0.014-0.036 against gold 0.12-0.15). These three
    #: are the r4 deck's sampler-side controls. A POINTER id is any output id `>= V_out`
    #: (`heads.output_vocab(model.cfg)`: the tokenizer's vocabulary plus the named core — the id
    #: layout `assemble2.IdLayout` and `v5e_draw`'s `n_ptr` count use); core ids are NOT pointers.
    #: Each is INERT AT ITS DEFAULT, bitwise: no branch below is entered, no extra RNG is drawn
    #: (`tests/unit/test_model_sample_ptr_knobs.py` pins a golden recorded before they existed).
    #:
    #: `ptr_first` — within each step's take budget, positions whose CHOICE (the id about to be
    #: committed: the draw on a rankable row, the argmax on the unrankable fallback) is a pointer
    #: are taken before content positions; each class keeps the active ranking's order (confidence,
    #: the positional prefix key, or a policy's). Only the ORDER moves: the support (R10's exclusion,
    #: the fallback), the per-row take COUNT and the step count are untouched. Under
    #: `max_take_per_step = 1` (l1seq) it reads: if any eligible position's choice is a pointer,
    #: the highest-ranked such position is committed, else the highest-ranked content position. At
    #: the final step everything left is taken anyway, so it orders nothing there. Under the l1
    #: grammar the step's takes are settled pointers first too (a conflict re-draws the later one).
    ptr_first: bool = False
    #: A separate temperature for the pointer block. The draw distribution is
    #: `q(x) ∝ p(x)^(1/T_x)` with `p` the step's normalised distribution over the ids the draw is
    #: restricted to (carry-over, pad bias, `eos_mode`, grammar applied) and `T_x = ptr_temperature`
    #: for a pointer id, `temperature` otherwise — so it moves both the shape WITHIN the pointer
    #: block and the pointer block's share against content (`T_ptr > T` raises the share where
    #: `p(pointer) < 1`). Defined on log-probabilities rather than raw logits because two different
    #: temperatures on two blocks are not invariant to the logits' arbitrary offset. `None` is the
    #: shipped path (`logits / temperature`, untouched); a value equal to `temperature` is the same
    #: distribution, not the same bits. Refused at `temperature == 0` (there is no draw to temper).
    #: Truncation (`top_k`/`top_p`) applies to the block-tempered tensor, and an l1 re-draw uses
    #: the same tempering. Ranking keeps the UNTEMPERED probability of the drawn token, as always.
    ptr_temperature: float | None = None
    #: A forced minimum of DISTINCT pointer ids per proof. The rule, at every step but the final one,
    #: per row: let `need = min(ptr_slots_min, reachable) - distinct`, where `distinct` counts the
    #: distinct pointer ids committed in the row so far and `reachable` the distinct pointer ids the
    #: row can ever commit (committed, or finite at a masked position on the first step — a row with
    #: fewer real slots than the minimum is CAPPED at its slot count and counted in
    #: `Sampled.ptr_slots_capped`, never refused, because a 0-slot target is ordinary). While
    #: `need > 0`, a masked position that is eligible (R10: its argmax is not `<pad>`) and whose
    #: `PTR_SLOTS_TOPK` most probable ids include a NEW pointer id (finite, not yet committed in the
    #: row) is a CANDIDATE. If the row has a candidate, its draw at every candidate is restricted to
    #: new pointer ids (the same single categorical call over the same shape, so the generator is
    #: consumed exactly as without the knob; at `temperature == 0` the most probable new pointer),
    #: and its take this step is restricted to candidates, at most `min(quota, need)` of them in the
    #: active ranking's order (the key being the untempered probability of the drawn pointer). A row
    #: without a candidate steps as usual. The minimum is therefore enforced whenever the model
    #: offers a new pointer in its top candidates, and not otherwise — it is not a guarantee, and
    #: `Sampled.ptr_forced` counts the forced commits. An l1 re-draw (a take made illegal by an
    #: earlier take of the same step) is unrestricted: legality wins. Refused: negative, or larger
    #: than the canvas or the model's pointer axis (a minimum no row could meet).
    ptr_slots_min: int = 0

    # ── the step cap (perf/draw-speed; Leo's ruling 2026-11-02: P = 256, the default for new reads) ─
    #: A row NOT DONE in `early_exit`'s sense (an `<eos>` committed, everything left of it committed)
    #: by step `abort_after_step` is ABORTED, and the batch ends there through `early_exit`'s own
    #: exit: the `if exited:` block replays the full loop's remaining draws on the generator and
    #: pads what is still masked. 0 is off, bitwise.
    #:
    #: WHY IT IS EXACT CENSORING, NOT A DIFFERENT SAMPLER. In `early_exit`'s regime (T > 0 needs one
    #: take per row per step, no `"remask"`, and here `eos_mode == "off"`) every row with anything
    #: masked commits exactly one position per step, `settle` never re-draws (its one take was drawn
    #: from logits masked against this very canvas), and every step's draw has the full `(B·Ly, C)`
    #: shape whatever the rows hold. So up to step P the trajectory IS the uncapped one; a row done
    #: by P is final (the process is absorbing, `early_exit`'s points 1-4); and the full loop would
    #: have made exactly `min(max_row_masked, steps - P)` more draws — the burn. A capped job's kept
    #: rows and its generator are therefore bitwise the uncapped job's, and its aborted rows are the
    #: uncapped job's rows whose done step exceeds P, turned into counted failures
    #: (`v5e_draw.draw_target`). `Sampled.aborted` names them; `Sampled.done_step` is each row's.
    #:
    #: Measured motivation (A1's [S50] 1x read, node1): rows past 256 steps were 25.5% of the
    #: candidates and 88% of the decoder's row-steps, and solved 0 of the 319 solved targets.
    abort_after_step: int = 0

    def __post_init__(self) -> None:
        if self.steps < 1:
            raise SampleError(f"steps must be >= 1, got {self.steps}")
        if self.temperature < 0.0:
            raise SampleError(f"temperature must be >= 0, got {self.temperature}")
        if self.pad_draw_policy not in PAD_DRAW_POLICIES:
            raise SampleError(f"pad_draw_policy must be one of {sorted(PAD_DRAW_POLICIES)}, "
                              f"got {self.pad_draw_policy!r}")
        if self.schedule_domain not in SCHEDULE_DOMAINS:
            raise SampleError(f"schedule_domain must be one of {sorted(SCHEDULE_DOMAINS)}, "
                              f"got {self.schedule_domain!r}")
        if self.top_p is not None and not 0.0 < self.top_p <= 1.0:
            raise SampleError(f"top_p must be in (0, 1], got {self.top_p}")
        if self.top_k < 0:
            raise SampleError(f"top_k must be >= 0, got {self.top_k}")
        if self.max_take_per_step < 0:
            raise SampleError(f"max_take_per_step must be >= 0, got {self.max_take_per_step}")
        if self.conf_threshold is not None and not 0.0 <= self.conf_threshold <= 1.0:
            raise SampleError(f"conf_threshold must be in [0, 1], got {self.conf_threshold}")
        if not 0.0 <= self.seq_prefix_frac < 1.0:
            raise SampleError(f"seq_prefix_frac must be in [0, 1), got {self.seq_prefix_frac}")
        if self.seq_prefix_order not in ("confidence", "position"):
            raise SampleError(f"seq_prefix_order must be 'confidence' or 'position', "
                              f"got {self.seq_prefix_order!r}")
        if self.guidance_scale <= 0.0:
            raise SampleError(f"guidance_scale must be > 0, got {self.guidance_scale}")
        if self.eos_mode not in EOS_MODES:
            raise SampleError(f"eos_mode must be one of {EOS_MODES}, got {self.eos_mode!r}")
        if self.shared_memory and self.guidance_scale != 1.0:
            raise SampleError("shared_memory decodes the conditional encoding only; refused with guidance")
        if self.compact and self.guidance_scale != 1.0:
            raise SampleError("compact does not slice the unconditional decoder; refused with guidance")
        if (self.early_exit or self.compact) and self.temperature > 0.0 and (
                self.max_take_per_step != 1 or self.pad_draw_policy == "remask"):
            raise SampleError(
                "early_exit/compact at temperature > 0 need max_take_per_step == 1 and a pad_draw_policy "
                "other than 'remask': only then is the generator's remaining consumption known "
                "without the model, and without it a target's later batches would silently differ")
        if self.ptr_temperature is not None:
            if not self.ptr_temperature > 0.0:
                raise SampleError(f"ptr_temperature must be > 0, got {self.ptr_temperature}")
            if self.temperature == 0.0:
                raise SampleError("ptr_temperature needs temperature > 0: at temperature 0 the commit "
                                  "is the argmax and there is no draw to temper")
        if self.ptr_slots_min < 0:
            raise SampleError(f"ptr_slots_min must be >= 0, got {self.ptr_slots_min}")
        if self.abort_after_step < 0:
            raise SampleError(f"abort_after_step must be >= 0, got {self.abort_after_step}")
        if self.abort_after_step:
            if not self.early_exit:
                raise SampleError("abort_after_step ends the batch through early_exit's exit (its "
                                  "generator replay is what keeps the cap exact); set early_exit")
            if self.abort_after_step >= self.steps:
                raise SampleError(f"abort_after_step = {self.abort_after_step} is not below steps = "
                                  f"{self.steps}: the cap would never fire")
            if self.temperature > 0.0 and self.eos_mode != "off":
                raise SampleError(
                    "abort_after_step at temperature > 0 needs eos_mode = 'off': an <eos> fill ends a "
                    "row's takes early, so the full loop's remaining draws past the cap are not "
                    "known without the model and the cap would not be exact censoring")

    @property
    def pointer_knobs_on(self) -> bool:
        """True iff any WP-J pointer knob is away from its default (`ptr_first`, `ptr_temperature`,
        `ptr_slots_min`) — the one test `sample()` uses to decide whether to read `V_out` at all."""
        return self.ptr_first or self.ptr_temperature is not None or self.ptr_slots_min > 0

    @property
    def is_shipped_default(self) -> bool:
        """True iff every mitigation knob is at the value the campaign started from.

        `scmd.eval.variants` and the screen driver both need to say "this run used the shipped
        sampler" in an artifact, and comparing eight fields at three call sites is how one of them
        eventually gets forgotten.
        """
        return (self.pad_draw_policy == "commit" and self.top_p is None and self.top_k == 0
                and self.pad_logit_bias == 0.0 and self.schedule_domain == "block"
                and self.max_take_per_step == 0 and self.conf_threshold is None
                and self.seq_prefix_frac == 0.0 and self.guidance_scale == 1.0
                and self.eos_mode == "off" and not self.pointer_knobs_on
                and self.abort_after_step == 0)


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
    #: positions `_topk_mask` was ALLOWED to pick from — `masked & isfinite(rank)`. The denominator
    #: of everything below, and the quantity `gold_path.py` calls the eligible set.
    eligible: tuple[int, ...] = ()
    #: what `_quota` returned, before the final step's `quota = remaining` override.
    quota: tuple[int, ...] = ()
    #: `quota < eligible` — DID the confidence ordering have to choose? A trajectory whose every
    #: step reads `False` here took its whole eligible set every time, which means the ordering
    #: ordered nothing and `steps` bought nothing. That is F2, per example and per step.
    quota_bound: tuple[bool, ...] = ()
    #: content committed at a position whose own argmax was `<pad>`. GAP-M3-004's invariant, which
    #: is 0 by construction since 2026-08-05 — kept because every new policy must RE-prove it.
    against_argmax: tuple[int, ...] = ()
    #: `<pad>` committed at a position whose own argmax was content. GAP-M3-005's own counter, and
    #: the column whose absence is why the 194 spliced draws are a union of two mechanisms.
    pad_against_argmax: tuple[int, ...] = ()
    #: of `taken`, how many were content and how many `<pad>`.
    content_taken: tuple[int, ...] = ()
    pad_taken: tuple[int, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {"step": self.step, "taken": list(self.taken),
                "pad_blocked": list(self.pad_blocked), "remaining": list(self.remaining),
                "mean_conf": [round(c, 6) for c in self.mean_conf],
                "unrankable": list(self.unrankable), "revise": list(self.revise),
                "forced": list(self.forced), "eligible": list(self.eligible),
                "quota": list(self.quota), "quota_bound": list(self.quota_bound),
                "against_argmax": list(self.against_argmax),
                "pad_against_argmax": list(self.pad_against_argmax),
                "content_taken": list(self.content_taken), "pad_taken": list(self.pad_taken)}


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
    # ── the sampler's own defect counters. Scalars, ALWAYS ON — they are one `&` and one `.sum()`
    # ── per step on `(B, Ly)`, which is nothing against a decoder pass, and their absence is the
    # ── reason `tools/measure/demask_fix_probe.py` had to `object.__setattr__` a column onto a
    # ── frozen dataclass to say anything about the defect it was built to measure.
    #: content committed where the position's own argmax was `<pad>` (GAP-M3-004; 0 by construction).
    against_argmax: int = 0
    #: `<pad>` committed where the position's own argmax was content (GAP-M3-005). Together these
    #: two discharge `[S17.thresholds].sampler_pad_commit_both_directions_report_only`, pre-registered
    #: on 2026-08-07 and never once emitted.
    pad_against_argmax: int = 0
    #: Σ over steps of the eligible-set size, and the count of (example, step) pairs where the quota
    #: was strictly smaller than it. `quota_bound_steps == 0` says the confidence ordering never
    #: ordered anything — the whole eligible set was taken every step and `steps` bought nothing.
    n_eligible: int = 0
    quota_bound_steps: int = 0
    #: how the block was spent: content positions against `<pad>` positions.
    content_takes: int = 0
    pad_takes: int = 0
    #: positions withdrawn from `take` by `pad_draw_policy="remask"`; 0 under every other policy.
    remasked: int = 0
    #: `(B, Ly)` bool — was THIS position's own argmax `<pad>` at the step it was committed?
    #:
    #: THE COLUMN GAP-M3-005's LEDGER SAYS THE CANDIDATE DUMP LACKS, in its own words: the dump
    #: "carries `first_pad` and `live_after_first_pad` but no per-position argmax, so the 194 is the
    #: union of both". The two mechanisms that produce an interior `<pad>` are (a) a DRAWN pad where
    #: the argmax was content — temperature-only, repaired by `pad_draw_policy` — and (b) the
    #: unrankable fallback or the post-loop fill padding a position before content committed
    #: earlier, which is temperature-FREE and no policy touches. Without this tensor they are one
    #: number; with it they are two, and only one of them is worth building a repair for.
    #:
    #: Always on: it is one `torch.where` on `(B, Ly)` per step against a full decoder pass, and the
    #: whole campaign exists because this was not recorded the first time.
    argmax_was_pad: Tensor | None = None
    #: X-063: takes RE-DRAWN by `ViewGrammar.settle` because an earlier commit of the same step
    #: made them illegal. 0 whenever `sample(grammar=None)`, which is the default.
    grammar_redrawn: int = 0
    #: X-064: `early_exit` ended the loop at `steps_taken`; `burned_steps` is how many steps' draws
    #: were replayed on the generator to leave it where the full loop would.
    early_exited: bool = False
    burned_steps: int = 0
    #: Σ over steps of the rows the decoder actually ran on (`compact` lowers it; the cost measure).
    decoded_rows: int = 0
    #: WP-J: takes committed under `ptr_slots_min`'s restriction (a forced pointer each, before any
    #: l1 re-draw), and rows whose minimum was capped at their reachable slot count. 0 at defaults.
    ptr_forced: int = 0
    ptr_slots_capped: int = 0
    #: `SamplerConfig.abort_after_step`: `(B,)` bool, the rows not done by the cap (counted failures
    #: in a draw). `None` when the cap is off.
    aborted: Tensor | None = None
    #: `(B,)` long, the step each row first became DONE in `early_exit`'s sense, -1 if it never did
    #: (an aborted row, or a canvas that filled without an `<eos>`). `None` unless `early_exit`. With
    #: it a capped read is re-derivable at any cap P' <= P, and an uncapped one at any P' at all.
    done_step: Tensor | None = None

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

    def __init__(self, cfg: SamplerConfig | None = None, *,
                 policy: DenoisePolicy | None = None) -> None:
        self.cfg = cfg or SamplerConfig()
        #: P12's seam. `None` — the default, and the only value any gate-adjacent caller passes —
        #: is BITWISE today's sampler: the hook is one `if` that never fires. A policy re-orders
        #: the take WITHIN the shipped ranking's support (see `DenoisePolicy`); it is refused
        #: beside `conf_threshold`, whose `[0, 1]` bar is a statement about probabilities and
        #: would silently mean nothing against arbitrary scores.
        self.policy = policy
        if policy is not None and self.cfg.conf_threshold is not None:
            raise SampleError(
                "a DenoisePolicy and conf_threshold cannot be combined: the threshold compares "
                "the ranking key against a probability bar, and a policy's scores are not "
                "probabilities — the combination is either a silent no-op or a silent take-all, "
                "depending only on the policy's output scale.")

    # ── the schedule ─────────────────────────────────────────────────────────────────────────────
    def _quota(self, remaining: Tensor, n0: Tensor, step: int, *,
               eligible: Tensor | None = None) -> Tensor:
        """How many positions each example finalises at `step` (1-indexed). Linear in the step.

        `target = n0 · (1 − step/steps)` rounded, so the last step's target is 0 and the loop
        terminates in `steps` steps whatever the confidences do. At least one per step while
        anything remains, because a quota that rounds to zero makes the schedule silently longer
        than `steps` and the sampler's cost stops being a function of its configuration.

        `eligible` IS KEYWORD-ONLY AND DEFAULTS TO `None` BECAUSE THIS METHOD HAS THREE EXTERNAL
        CALLERS that pass three positional arguments — `tools/measure/gold_path.py`, which replays
        this kernel to compute an exact `P(gold | T)`, and two tests in
        `test_model_sample_selection.py`. A positional fourth parameter would break all of them
        silently in the one direction nobody checks: quietly, with a plausible number.

        UNDER `schedule_domain = "eligible"` the schedule is linear in what can actually be TAKEN
        rather than in the whole `Ly` block, and that is F2's repair. Today `n0` is the block —
        ~384 at the shipped geometry, of which the model wants `<pad>` at all but a couple of dozen
        — so `_quota` opens at `n0/steps` = 12 while the eligible set is often smaller than that,
        and `take` is then the eligible set entire: the ordering orders nothing and 32 steps buy
        what 2 would. Spreading `eligible` over the REMAINING steps makes the quota bind by
        construction, and it still terminates: the eligible count falls by at least
        `ceil(e / left)` each step, so it is exhausted by `steps`, and the `<pad>` tail is resolved
        by the unrankable fallback and the post-loop fill exactly as before.
        """
        if self.cfg.schedule_domain == "block" or eligible is None:
            frac = 1.0 - step / self.cfg.steps
            target = torch.clamp((n0.double() * frac).round().long(), min=0)
            q = torch.clamp(remaining - target, min=0)
            return torch.where(remaining > 0, q.clamp(min=1), q)
        left = max(self.cfg.steps - step + 1, 1)
        q = torch.ceil(eligible.double() / left).long()
        return torch.where(remaining > 0, q.clamp(min=1), torch.zeros_like(q))

    # ── the trajectory ───────────────────────────────────────────────────────────────────────────
    def sample(self, model: Any, batch: Mapping[str, Any], *, y_init: Tensor | None = None,
               batch_uncond: Mapping[str, Any] | None = None,
               generator: torch.Generator | None = None, trace: bool = False,
               grammar: Any = None) -> Sampled:
        """One reverse trajectory. `trace=True` additionally records WHY each position won its slot.

        The trace is opt-in and adds one `torch.where` and a handful of `.sum(dim=1)` per step, all
        on `(B, Ly)`. That is negligible against a decoder pass — but this is the R4 gate's own code
        path, and a diagnostic that is always on is a diagnostic that eventually has to be explained
        in a throughput row. Nothing the trace records feeds back into the sampling decision, so a
        traced trajectory and an untraced one from the same seed are the same trajectory.

        `batch_uncond` is required by, and only by, `guidance_scale != 1.0`. It is the CALLER's to
        build — `scmd.data.ablate` through `scmd.eval.ablations` — because a sampler that knew how
        to drop `BASE` would be M3 deciding an M2 question, and `EvalHarness`'s own docstring makes
        exactly that argument one layer up.

        `grammar` (X-063, `scmd.model.syntax.ViewGrammar`) makes the view decoder's hole grammar a
        constraint of the draw: illegal ids are `-inf` at masked positions before anything reads
        the logits, and each step's takes are committed one at a time (`ViewGrammar.settle`), so
        no completed proof can fail the decoder's hole checks. `None` — the default — never enters
        either branch, so every existing draw is bitwise what it was.
        """
        require_arm(model, causal=False, who="ConfidenceSampler")
        cfg = self.cfg
        if cfg.guidance_scale != 1.0 and batch_uncond is None:
            raise SampleError(
                f"guidance_scale = {cfg.guidance_scale} needs `batch_uncond`, and defaulting it to "
                "the conditional batch would compute `u + w*(c-u)` with `c == u` — guidance that "
                "silently does nothing. Build it with `scmd.data.ablate` and pass it.")
        if y_init is None:
            ly = int(batch["proof"].shape[1]) if "proof" in batch else int(model.cfg.ly)
            b = int(batch["target"].shape[0])
            y = torch.full((b, ly), cfg.mask_id, dtype=torch.long, device=batch["target"].device)
        else:
            y = y_init.clone().long()
        enc = encode_batch(model, batch)
        #: `1.0` skips the second encode ENTIRELY rather than computing `u + 1.0*(c-u)`, which is
        #: arithmetically the identity and not bitwise it. Inertness has to be exact or the whole
        #: campaign's null-variant control is measuring floating-point instead of the sampler.
        #: The flag is the SCALE, never `enc_u is not None`: an encoder is allowed to return `None`
        #: (every stub in the suite does, and a cached encoder legitimately could), and keying the
        #: branch off the value would then disable guidance silently — which is exactly how
        #: `test_guidance_at_scale_one_performs_no_second_pass_at_all` found this line.
        guided = cfg.guidance_scale != 1.0
        enc_u = encode_batch(model, batch_uncond) if guided else None

        masked = y == cfg.mask_id
        n0 = masked.sum(dim=1)
        resolved_at = torch.zeros_like(y)
        argmax_pad = torch.zeros_like(y, dtype=torch.bool)
        conf_at = torch.zeros(y.shape, dtype=torch.float32, device=y.device) if trace else None
        records: list[StepRecord] = []
        # The counters `Sampled` returns, accumulated ON THE DEVICE and read once at the end: an
        # `int(t.sum())` per counter per step was a host sync each — nine a step on the l1seq draw,
        # every one a stall between the decoder's kernels. The values are exact integer sums either
        # way; `_ints` turns them back into the Python ints `Sampled` has always carried.
        _z = torch.zeros((), dtype=torch.long, device=y.device)
        would_revise = _z.clone()
        forced = _z.clone()
        against_argmax = _z.clone()
        pad_against_argmax = _z.clone()
        n_eligible = _z.clone()
        quota_bound_steps = _z.clone()
        content_takes = _z.clone()
        pad_takes = _z.clone()
        remasked_total = _z.clone()
        grammar_redrawn = 0
        # `_categorical`'s validity check, deferred the same way (raised before `return`).
        bad_probs = torch.zeros((), dtype=torch.bool,
                                device=y.device if generator is None else generator.device)
        exited = False
        burned = 0
        n_cls = 0
        step = 0
        if cfg.shared_memory:
            from scmd.model.shared_mem import SharedMemDecoder

            _smd = SharedMemDecoder(model, enc)
            _decode = _smd.decode
        else:
            _decode = model.decode
        done_rows = torch.zeros(y.shape[0], dtype=torch.bool, device=y.device)
        # Each row's done step (`Sampled.done_step`), tracked wherever `done` is computed.
        done_at = torch.full((y.shape[0],), -1, dtype=torch.long, device=y.device)
        aborted: Tensor | None = None
        decoded_rows = 0
        # WP-J. `V_out` is read only when a pointer knob is on, so a default sampler never touches
        # `model.cfg` here (stubs without a `vocab_size` keep working, bitwise).
        ptr_base = 0
        ptr_forced = _z.clone()
        ptr_capped = 0
        slots_target: Tensor | None = None
        if cfg.pointer_knobs_on:
            from scmd.model.heads import output_vocab

            ptr_base = int(output_vocab(model.cfg))
            if cfg.ptr_slots_min > y.shape[1]:
                raise SampleError(f"ptr_slots_min = {cfg.ptr_slots_min} exceeds the canvas "
                                  f"({y.shape[1]} positions): no row could meet it")
        if cfg.compact and getattr(enc, "mem_block_mask", None) is not None:
            raise SampleError("compact cannot slice a flex BlockMask; run without flex cross-attention")
        # The loop's control flow reads the device three ways — anything still masked, every row
        # done, any row done — and under early_exit/compact all three are read in ONE transfer at
        # the end of each step (`_step_flags`), not one sync each at three different places.
        any_masked = bool(masked.any())
        any_done = False
        with torch.no_grad():
            while any_masked and step < cfg.steps:
                step += 1
                if cfg.compact and any_done:
                    live = (~done_rows).nonzero().squeeze(1)
                    if live.numel():
                        part = _decode(_rows_of(enc, live, y.shape[0]), y.index_select(0, live))
                        shape, dt = tuple(part.shape[1:]), part.dtype
                    else:
                        part, shape, dt = None, n_shape, n_dtype
                    joint = torch.zeros((y.shape[0],) + shape, dtype=dt, device=y.device)
                    joint[..., cfg.mask_id] = float("-inf")
                    if part is not None:
                        joint[live] = part
                    decoded_rows += int(live.numel())
                else:
                    joint = _decode(enc, y)
                    decoded_rows += int(y.shape[0])
                n_shape, n_dtype = tuple(joint.shape[1:]), joint.dtype
                if guided:
                    # BEFORE `carry_over_unmask`, or a resolved position computes `-inf - (-inf)`
                    # and the whole row goes NaN. The constraint is applied to the guided logits,
                    # which is also the only order under which carry-over still means what §6 says.
                    uncond = model.decode(enc_u, y)
                    joint = uncond + cfg.guidance_scale * (joint - uncond)
                # The unconstrained view first: `would_revise` is measured against it, and once
                # carry-over has collapsed the resolved rows onto their observed id the question
                # "would the model have changed this?" can no longer be asked.
                raw_pred = joint.argmax(dim=-1)
                disagree = (raw_pred != y) & ~masked
                would_revise += disagree.sum()
                constrained = carry_over_unmask(joint, y, mask_id=cfg.mask_id)
                logits = constrained.float()
                if cfg.pad_logit_bias != 0.0:
                    # F3's lever, and it acts BEFORE any softmax on purpose: it has to move `greedy`,
                    # because R10 keys on `greedy` and a bias that only moved the draw would leave
                    # every unreachable position exactly as unreachable as it was.
                    logits = _bias_pad(logits, masked, cfg.pad_logit_bias, pad_id=cfg.pad_id)
                if cfg.eos_mode != "off":
                    logits = _eos_ban_pad(logits, y, masked, cfg)
                if grammar is not None:
                    # X-063: out of place (`logits` may alias `constrained`, see `_bias_pad`).
                    logits = logits.masked_fill(~grammar.allowed(y, masked, logits.shape[-1]),
                                                float("-inf"))
                probs = torch.softmax(logits, dim=-1)
                conf, pred = probs.max(dim=-1)
                #: The ARGMAX, kept whatever the temperature does to `pred`. R10 is a statement
                #: about what the MODEL believes, and above `temperature = 0` the draw is not that.
                #: GAP-M3-004.
                greedy = pred
                # WP-J `ptr_slots_min`: this step's forced-pointer candidates (None when off, or at
                # the final step, where everything left is taken anyway).
                cand: Tensor | None = None
                restrict: Tensor | None = None
                need: Tensor | None = None
                if cfg.ptr_slots_min > 0 and step < cfg.steps:
                    if slots_target is None:
                        slots_target, ptr_capped = _ptr_slots_target(
                            logits, y, masked, ptr_base, cfg.ptr_slots_min)
                    cand, restrict, need = _ptr_candidates(
                        logits, y, masked, greedy, ptr_base, slots_target, cfg)
                if cfg.temperature > 0.0:
                    # Truncation applies to the TEMPERED tensor, after the division and before the
                    # multinomial, so the nucleus is computed on the distribution actually drawn
                    # from. Doing it before tempering would make the effective `p` a function of
                    # `T`, which is a different knob wearing this one's name.
                    draw = (logits / cfg.temperature if cfg.ptr_temperature is None
                            else _temper(logits, cfg.temperature, cfg.ptr_temperature, ptr_base))
                    if restrict is not None:
                        # before truncation, so the nucleus is over the new pointers it draws from
                        draw = draw.masked_fill(restrict, float("-inf"))
                    if cfg.top_k or cfg.top_p is not None:
                        draw = _truncate(draw, top_k=cfg.top_k, top_p=cfg.top_p)
                    pred = _categorical(draw, generator=generator, bad=bad_probs)
                    # `conf` stays the UNTEMPERED, UNRENORMALISED probability of the token about to
                    # be committed. Renormalising over the nucleus would make the ranking key mean
                    # "confidence relative to a support set that depends on `p` and `T`", so two
                    # `top_p` settings would order positions differently for a reason that is not
                    # about the model — and it would floor the key at `1/|nucleus|`, promoting
                    # confidently-wrong low-entropy positions over genuinely confident ones.
                    conf = probs.gather(-1, pred.unsqueeze(-1)).squeeze(-1)
                elif restrict is not None:
                    # greedy draw: the most probable NEW pointer at a candidate, ranked by its own
                    # (untempered, unrestricted) probability as every draw is
                    best_new = logits.masked_fill(restrict, float("-inf")).argmax(dim=-1)
                    pred = torch.where(cand, best_new, pred)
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
                #: The take DOMAIN, named once and then used three times. This IS the set
                #: `_topk_mask` can pick from — it ends `& isfinite(scores)`, so a `-inf` position
                #: never wins however large the quota grows — and it is what F2 is a statement
                #: about.
                eligible = torch.isfinite(rank) & masked
                n_elig = eligible.sum(dim=1)
                quota = self._quota(remaining, n0, step, eligible=n_elig)
                if cfg.seq_prefix_frac > 0.0:
                    # F2b. `content_done` counts every committed non-pad token (the canvas starts
                    # all-mask, so an unmasked position is a commit of this trajectory);
                    # `content_done + n_elig` is the current estimate of the proof's content
                    # extent — under R10's exclusion the eligible set is exactly the positions the
                    # model currently wants content at. Rankable rows only: an unrankable row's
                    # remainder IS the pad tail.
                    content_done = ((y != cfg.mask_id) & (y != cfg.pad_id)).sum(dim=1)
                    prefix_target = torch.ceil(
                        cfg.seq_prefix_frac * (content_done + n_elig).double()).long()
                    in_prefix = (content_done < prefix_target) & rankable
                    quota = torch.where(in_prefix, torch.ones_like(quota), quota)
                    if cfg.seq_prefix_order == "position":
                        # Leftmost eligible first, on in-prefix rows only. Support is UNCHANGED —
                        # the positional key is `-index` on the same eligible set, `-inf` off it —
                        # so R10's exclusion, the unrankable fallback and `_topk_mask`'s isfinite
                        # guard bind exactly as they do for the confidence key (the same argument
                        # the policy seam makes above).
                        pos_key = -torch.arange(y.shape[1], device=y.device,
                                                dtype=torch.float32).expand_as(rank)
                        pos_key = pos_key.masked_fill(~eligible, float("-inf"))
                        rank = torch.where(in_prefix.unsqueeze(1), pos_key, rank)
                if cfg.max_take_per_step:
                    quota = quota.clamp(max=cfg.max_take_per_step)
                bound = quota < n_elig          # did the ordering have to choose? F2, per row.
                if step == cfg.steps:
                    quota = remaining                   # the budget is spent; nothing may be left
                if self.policy is not None:
                    # P12's seam. The policy re-orders WITHIN the shipped ranking's support:
                    # `-inf` stays `-inf`, so R10's exclusion, the unrankable fallback and
                    # `_topk_mask`'s own `& isfinite` guard bind the policy exactly as they bind
                    # the confidence key. `torch.where` rather than handing the policy the take:
                    # a policy that could widen the support would be a policy that can re-open
                    # GAP-M3-004 from outside this file.
                    scores = self.policy.rank(PolicyObs(
                        step=step, steps=cfg.steps, y=y, masked=masked, eligible=eligible,
                        rank=rank, conf=conf, greedy=greedy, logits=logits,
                        quota=quota, remaining=remaining))
                    rank = torch.where(torch.isfinite(rank), scores.float(), rank)
                if cand is not None:
                    # WP-J `ptr_slots_min`: a row with a candidate takes candidates only, at most
                    # `min(quota, need)` of them, in the active ranking's order.
                    # Unguarded: on a row without a candidate both `torch.where`s return their
                    # third argument, so a `bool(has.any())` here bought one host sync and no bits.
                    has = cand.any(dim=1)
                    rank = torch.where(has.unsqueeze(1), rank.masked_fill(~cand, float("-inf")),
                                       rank)
                    quota = torch.where(has, torch.minimum(quota, need), quota)
                settle_rank = rank
                if cfg.ptr_first:
                    # WP-J: pointer choices first, then content, each in the active ranking's
                    # order. Two exact top-k passes rather than one shifted key, so neither class's
                    # internal order (or `_topk_mask`'s tie-break) can be disturbed by rounding;
                    # the take COUNT is `min(quota, finite)` exactly as in the one-pass call.
                    first = masked & (torch.where(rankable.unsqueeze(1), pred, greedy) >= ptr_base)
                    take_p = _topk_mask(rank.masked_fill(~first, float("-inf")), quota)
                    take = take_p | _topk_mask(rank.masked_fill(first, float("-inf")),
                                               quota - take_p.sum(dim=1))
                    settle_rank = _class_first(rank, first)
                else:
                    take = _topk_mask(rank, quota)
                if cfg.conf_threshold is not None and step < cfg.steps:
                    take = _threshold_take(take, rank, cfg.conf_threshold)
                if cand is not None:
                    ptr_forced += (take & cand).sum()
                # F1. `pad_drawn` is empty on an unrankable row by construction: there every masked
                # position is `pad_pred`, and `take ⊆ masked`, so `~pad_pred & take` is empty. No
                # guard is needed and adding one would suggest the branch could fire.
                pad_drawn = take & (pred == cfg.pad_id) & ~pad_pred
                if cfg.pad_draw_policy == "remask":
                    # Withdraw BEFORE `forced_now`, or a position that was never committed is
                    # counted as having been forced.
                    remasked_now = pad_drawn
                    take = take & ~pad_drawn
                    remasked_total += remasked_now.sum()
                forced_now = take & ~rankable.unsqueeze(1)
                forced += forced_now.sum()
                # The fallback commits the ARGMAX, not the draw. When an example has nothing
                # rankable left, every remaining position is one the model wants `<pad>` at; taking
                # the tempered draw there would re-introduce the same leak at the one moment the
                # ranking has stopped protecting against it. With this, `against_argmax` — tokens
                # committed at a position whose own argmax is `<pad>` — is exactly 0.
                commit = torch.where(rankable.unsqueeze(1), pred, greedy)
                if cfg.pad_draw_policy == "greedy":
                    commit = torch.where(pad_drawn, greedy, commit)
                if grammar is not None and not (cfg.max_take_per_step == 1 and step < cfg.steps):
                    # SKIPPED WHEN EVERY ROW TAKES AT MOST ONE POSITION (l1seq before its final
                    # step), because `settle` then provably changes nothing and draws nothing. A
                    # row's one take is either a NAME (committed as is) or is checked by `legal_at`
                    # against THIS step's canvas — the very canvas `grammar.allowed` masked the
                    # logits against, by the same rule (`ViewGrammar._ok`) — and `pred`, `greedy`
                    # and the WP-J restrictions all come from those masked logits, so the take is
                    # legal, `bad` is never set and the generator is never touched. Skipping it
                    # removes the step's ~6 host syncs and two `(B, Ly)` scans; the l1seq goldens
                    # (`test_model_sample_ptr_knobs`, `test_stageb_inert`) pin that nothing moved.
                    greedy_at = ~rankable.unsqueeze(1).expand_as(take)
                    if cfg.pad_draw_policy == "greedy":
                        greedy_at = greedy_at | pad_drawn
                    if cfg.temperature == 0.0:
                        greedy_at = torch.ones_like(take)
                    commit, rd = grammar.settle(
                        y, masked, take, commit, settle_rank, logits=logits,
                        temperature=cfg.temperature, greedy_at=greedy_at, top_k=cfg.top_k,
                        top_p=cfg.top_p, generator=generator,
                        ptr_temperature=cfg.ptr_temperature, ptr_base=ptr_base)
                    grammar_redrawn += rd
                # Both directions of `[S17.thresholds].sampler_pad_commit_both_directions_report_only`,
                # counted where they happen rather than reconstructed from a dump afterwards. The
                # second is what tells the 194 spliced draws apart from the fallback's own interior
                # pads, which is the separation GAP-M3-005's entry says the dump cannot make.
                is_pad = commit == cfg.pad_id
                against_argmax += (take & ~is_pad & (greedy == cfg.pad_id)).sum()
                pad_against_argmax += (take & is_pad & (greedy != cfg.pad_id)).sum()
                n_eligible += n_elig.sum()
                quota_bound_steps += bound.sum()
                content_takes += (take & ~is_pad).sum()
                pad_takes += (take & is_pad).sum()
                y = torch.where(take, commit, y)
                resolved_at = torch.where(take, torch.full_like(resolved_at, step), resolved_at)
                argmax_pad = torch.where(take, greedy == cfg.pad_id, argmax_pad)
                masked = masked & ~take
                if cfg.eos_mode != "off":
                    # Everything masked right of the leftmost COMMITTED `<eos>` is filler: forced
                    # to `<pad>` now, counted as forced, never ranked.
                    first = _first_index((~masked) & (y == cfg.eos_id))
                    right = (torch.arange(y.shape[1], device=y.device).unsqueeze(0)
                             > first.unsqueeze(1))
                    fill = masked & right
                    # Unguarded for the same reason as `has` above: an empty `fill` is the identity.
                    y = torch.where(fill, torch.full_like(y, cfg.pad_id), y)
                    resolved_at = torch.where(fill, torch.full_like(resolved_at, step),
                                              resolved_at)
                    n_fill_now = fill.sum()
                    forced += n_fill_now
                    pad_takes += n_fill_now
                    masked = masked & ~fill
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
                        forced=tuple(forced_now.sum(dim=1).tolist()),
                        eligible=tuple(n_elig.tolist()),
                        quota=tuple(quota.tolist()),
                        quota_bound=tuple(bound.tolist()),
                        against_argmax=tuple(
                            (take & ~is_pad & (greedy == cfg.pad_id)).sum(dim=1).tolist()),
                        pad_against_argmax=tuple(
                            (take & is_pad & (greedy != cfg.pad_id)).sum(dim=1).tolist()),
                        content_taken=tuple((take & ~is_pad).sum(dim=1).tolist()),
                        pad_taken=tuple((take & is_pad).sum(dim=1).tolist())))
                if cfg.early_exit or cfg.compact:
                    # X-064 (see `SamplerConfig.early_exit` for why this is exact). `done` is
                    # computed unconditionally and read only when something is still masked, which
                    # is when the old `bool(masked.any())` guard computed it; the three host reads
                    # are one `.tolist()`.
                    first = _first_index((~masked) & (y == cfg.eos_id))
                    left = (torch.arange(y.shape[1], device=y.device).unsqueeze(0)
                            < first.unsqueeze(1))
                    done = (first < y.shape[1]) & ~(masked & left).any(dim=1)
                    done_at = torch.where(done & (done_at < 0), step, done_at)
                    any_masked, all_done, any_now = _step_flags(masked, done)
                    if any_masked:
                        done_rows, any_done = done, any_now
                        if cfg.early_exit and all_done:
                            exited = True
                            n_cls = int(logits.shape[-1])
                            break
                        if cfg.abort_after_step and step >= cfg.abort_after_step:
                            # The cap (`SamplerConfig.abort_after_step`): checked AFTER the
                            # all-done exit, so a batch done by P is bitwise early_exit's batch.
                            aborted = ~done
                            exited = True
                            n_cls = int(logits.shape[-1])
                            break
                else:
                    any_masked = bool(masked.any())

            if exited:
                if cfg.temperature > 0.0:
                    burned = min(int(masked.sum(dim=1).max()), cfg.steps - step)
                    _burn_draws(generator, (y.shape[0] * y.shape[1], n_cls), torch.float32, burned)
                # Everything still masked is right of the row's first committed `<eos>`: discarded
                # by every decoder, so `<pad>` without a model call. Counted as forced pad.
                n_fill = masked.sum()
                forced += n_fill
                pad_takes += n_fill
                y = torch.where(masked, torch.full_like(y, cfg.pad_id), y)
                resolved_at = torch.where(masked, torch.full_like(resolved_at, step), resolved_at)
                argmax_pad = torch.where(masked, torch.ones_like(argmax_pad), argmax_pad)
                masked = torch.zeros_like(masked)

            if bool(masked.any()):
                # Reachable ROUTINELY, not only via tie-starved quotas (as an earlier edition of
                # this comment said): at `step == cfg.steps` the quota is `remaining`, but
                # `_topk_mask`'s `& isfinite` still refuses every `pad_pred` position of a
                # rankable row — so any row reaching the final step with both content-argmax and
                # pad-argmax positions masked falls through to here. Resolve the remainder rather
                # than returning a proof with `<mask>` in it, which nothing downstream can verify
                # or render.
                joint = _decode(enc, y)
                if guided:
                    uncond = model.decode(enc_u, y)
                    joint = uncond + cfg.guidance_scale * (joint - uncond)
                constrained = carry_over_unmask(joint, y, mask_id=cfg.mask_id)
                logits = constrained.float()
                if cfg.pad_logit_bias != 0.0:
                    logits = _bias_pad(logits, masked, cfg.pad_logit_bias, pad_id=cfg.pad_id)
                if cfg.eos_mode != "off":
                    logits = _eos_ban_pad(logits, y, masked, cfg)
                if grammar is not None:
                    logits = logits.masked_fill(~grammar.allowed(y, masked, logits.shape[-1]),
                                                float("-inf"))
                pred = logits.argmax(dim=-1)
                if grammar is not None:
                    tail_conf = torch.softmax(logits, dim=-1).gather(-1, pred.unsqueeze(-1))[..., 0]
                    pred, rd = grammar.settle(
                        y, masked, masked, pred, tail_conf, logits=logits, temperature=0.0,
                        greedy_at=torch.ones_like(masked), generator=generator)
                    grammar_redrawn += rd
                forced += masked.sum()
                # This branch commits the argmax by construction, so BOTH `*_argmax` counters take
                # zero from it — recorded here rather than left implicit, because "the counter did
                # not move" and "nothing incremented the counter" are the same number and not the
                # same fact. `pad_takes`/`content_takes` do move: this is where the tail is spent.
                tail_is_pad = masked & (pred == cfg.pad_id)
                pad_takes += tail_is_pad.sum()
                content_takes += (masked & ~tail_is_pad).sum()
                y = torch.where(masked, pred, y)
                resolved_at = torch.where(masked, torch.full_like(resolved_at, step), resolved_at)
                # The fill commits the argmax, so this branch is the DEFINITION of producer (b):
                # every position it pads is one whose own argmax was `<pad>`, and none of them is
                # repairable by a `pad_draw_policy`.
                argmax_pad = torch.where(masked, pred == cfg.pad_id, argmax_pad)
                if conf_at is not None:
                    tail = torch.softmax(logits, dim=-1).gather(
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
                        forced=tuple(masked.sum(dim=1).tolist()),
                        # The fill orders nothing, so `eligible` is 0 and `quota_bound` is False
                        # for every row: this step is the trajectory's admission that the schedule
                        # ran out, and reporting it as an ordered step would hide exactly that.
                        eligible=tuple(torch.zeros_like(n0).tolist()),
                        quota=tuple(masked.sum(dim=1).tolist()),
                        quota_bound=tuple((torch.zeros_like(n0) > 0).tolist()),
                        against_argmax=tuple(torch.zeros_like(n0).tolist()),
                        pad_against_argmax=tuple(torch.zeros_like(n0).tolist()),
                        content_taken=tuple((masked & ~tail_is_pad).sum(dim=1).tolist()),
                        pad_taken=tuple(tail_is_pad.sum(dim=1).tolist())))
        # The trajectory's one read of its counters (and of the deferred validity flag).
        (would_revise, forced, against_argmax, pad_against_argmax, n_eligible, quota_bound_steps,
         content_takes, pad_takes, remasked_total, ptr_forced, bad) = torch.stack([
             would_revise, forced, against_argmax, pad_against_argmax, n_eligible,
             quota_bound_steps, content_takes, pad_takes, remasked_total, ptr_forced,
             bad_probs.to(y.device).long()]).tolist()
        if bad:
            raise RuntimeError(_BAD_PROBS)
        return Sampled(y=y, resolved_at=resolved_at, steps_taken=step,
                       would_revise=would_revise, forced=forced,
                       confidence_at=conf_at, trace=tuple(records),
                       against_argmax=against_argmax, pad_against_argmax=pad_against_argmax,
                       n_eligible=n_eligible, quota_bound_steps=quota_bound_steps,
                       content_takes=content_takes, pad_takes=pad_takes,
                       remasked=remasked_total, argmax_was_pad=argmax_pad,
                       grammar_redrawn=grammar_redrawn, early_exited=exited,
                       burned_steps=burned, decoded_rows=decoded_rows,
                       ptr_forced=ptr_forced, ptr_slots_capped=ptr_capped,
                       aborted=(aborted if aborted is not None or not cfg.abort_after_step
                                else torch.zeros_like(done_at, dtype=torch.bool)),
                       done_step=done_at if cfg.early_exit else None)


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
                 honour_pad_argmax: bool = True, pad_draw_policy: str = "commit",
                 top_p: float | None = None, top_k: int = 0,
                 pad_logit_bias: float = 0.0, early_exit: bool = False,
                 compact: bool = False) -> None:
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
        #: THE OTHER DIRECTION, AND IT IS NOT COVERED BY THE FLAG ABOVE — which is why two committed
        #: documents are wrong about this arm. `honour_pad_argmax` forces `<pad>` where the model
        #: WANTS `<pad>`; it leaves the DRAW untouched where the argmax is content, so a drawn
        #: `<pad>` at a content-argmax position is committed here exactly as on the diffusion arm.
        #: Nothing absorbs afterwards either: `done` is fed only by `eos_id`, which is `None` at
        #: every call site because the corpus writes no `<eos>`. The AR arm's 0 splices in 800 pilot
        #: draws is an EMPIRICAL count at one draw per position, not a mechanism —
        #: `test_no_drawn_pad_is_committed_where_the_ar_models_own_argmax_is_content` is
        #: `xfail(strict)` and has said so all along. This knob is the matched-pair counterpart of
        #: `SamplerConfig.pad_draw_policy`; `"remask"` has no meaning in a left-to-right pass (there
        #: is no later step to defer to) and is refused rather than silently treated as `"greedy"`.
        if pad_draw_policy not in {"commit", "greedy"}:
            raise SampleError(
                f"ArSampler.pad_draw_policy must be 'commit' or 'greedy', got {pad_draw_policy!r}. "
                "'remask' is a diffusion-only policy: this arm has no later step to defer to.")
        self.pad_draw_policy = pad_draw_policy
        self.top_p = top_p
        self.top_k = int(top_k)
        #: F3's lever, present on BOTH arms so family D has a matched-pair story. There is no
        #: `masked` here — every position of a left-to-right pass is being decided when it is
        #: decided — so the bias applies to the whole row, which is the same rule the diffusion arm
        #: applies to the only positions that are live for it.
        self.pad_logit_bias = float(pad_logit_bias)
        #: X-074's instrument: EXACT EARLY EXIT, the AR counterpart of `SamplerConfig.early_exit`
        #: (`doc/seq-early-exit.md` proved that one for the sequential diffusion sampler). Off by
        #: default, and off is the loop above bit for bit (`test_model_sample_ar_early_exit.py`).
        #:
        #: WHY IT IS EXACT. Once a row commits `eos_id`, `done` absorbs: every later position of that
        #: row is written `<pad>` whatever the model or the draw says (`y[:, i] = where(done, pad,
        #: nxt)`), and `y` starts as all `<pad>`. So when EVERY row is done after position `i`,
        #: positions `i+1 …` are `<pad>` in the full loop and are already `<pad>` here: `y` is
        #: bitwise the full loop's. The generator is left where the full loop leaves it: at
        #: `temperature > 0` each remaining position would make one `_categorical` draw over a
        #: `(B, C)` tensor, and its consumption is a function of that shape and dtype alone, so
        #: `_burn_draws` replays the remaining draws' consumption — the replay `ConfidenceSampler`
        #: uses, and the reason a target's LATER batches (one shared
        #: generator, `v5e_draw.draw_target`) are identical too. At `temperature == 0` no RNG is used.
        #: What DIFFERS is what no draw records: `steps_taken`, and the per-position counters at the
        #: skipped positions (`pad_takes` counts them as `<pad>`, as the full loop would;
        #: `argmax_was_pad` reads True there and `pad_against_argmax` adds nothing, where the full
        #: loop would have asked the model).
        #:
        #: `compact` is the per-row half: the decoder runs on the rows not yet done, and a done row's
        #: logits are a constant stand-in whose argmax is `<pad>`. The draw is still over the full
        #: `(B, C)` shape, so every live row draws the same random numbers; whether a live row's
        #: logits are BITWISE the uncompacted ones is the kernel property `decode(enc[rows],
        #: y[rows]) == decode(enc, y)[rows]` — exact on the stub, measured on a real checkpoint
        #: before use, as for `SamplerConfig.compact`.
        #:
        #: Both need `eos_id`: without a terminator `done` never fires, which is every corpus before
        #: v5e's `eos_terminator`. The AR arm learns one under the maintainer's 2026-10-13 ruling —
        #: (b) NATURAL AR of `doc/tree-train/proposal-arch.md` §1, chosen over (a) mirror and (c)
        #: status quo: `ArObjective(scoring="natural")` (`objective.ar_scoring`) trains on
        #: `with_eos(proof)` and scores the proof and its `<eos>`, no `<pad>`, departing from the
        #: matched-task rule by ruling. `RunSpec.check_objective_knobs` still refuses the diffusion
        #: knobs `eos_terminator`/`pad_weight` on `arm = "ar"`; natural AR implies the terminator.
        #: An AR arm under `ar_scoring = "all"` (every AR run before X-074) learns no `<eos>`, so
        #: this early exit never fires on it. `v5e-draw --sampler ar` builds this sampler with
        #: `early_exit = True` and `compact = False` (`scmd.eval.v5e_cli.ar_sampler`).
        if (early_exit or compact) and eos_id is None:
            raise SampleError("ArSampler early_exit/compact need eos_id: without a terminator `done` "
                              "never fires and there is nothing to exit on")
        self.early_exit = bool(early_exit)
        self.compact = bool(compact)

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
        against_argmax = pad_against_argmax = content_takes = pad_takes = 0
        argmax_pad = torch.zeros((b, n), dtype=torch.bool, device=device)
        decoded_rows = 0
        steps = n
        exited = False
        burned = 0
        n_cls, draw_dtype = 0, torch.float32
        with torch.no_grad():
            for i in range(n):
                bos = torch.full((b, 1), self.bos_id, dtype=torch.long, device=device)
                y_in = torch.cat([bos, y[:, :-1]], dim=1)
                if self.compact and bool(done.any()):
                    # X-074 (see `__init__`): decode the live rows only; a done row's logits are a
                    # stand-in whose argmax is `<pad>`, and its committed id is `<pad>` regardless.
                    live = (~done).nonzero().squeeze(1)
                    part = model.decode(_rows_of(enc, live, b), y_in.index_select(0, live))[:, i, :]
                    logits = torch.zeros((b, part.shape[-1]), dtype=part.dtype, device=part.device)
                    logits[:, self.pad_id] = 1.0
                    logits[live] = part
                    decoded_rows += int(live.numel())
                else:
                    logits = model.decode(enc, y_in)[:, i, :]
                    # Counted only when a knob is on, so the default `Sampled` is the one this
                    # sampler always returned (`decoded_rows = 0`); off, it is `B · Ly` by definition.
                    decoded_rows += b if (self.early_exit or self.compact) else 0
                if self.pad_logit_bias != 0.0:
                    bias = torch.zeros_like(logits)
                    bias[:, self.pad_id] = self.pad_logit_bias
                    logits = logits + bias
                greedy = logits.argmax(dim=-1)
                if self.temperature <= 0.0:
                    nxt = greedy
                else:
                    draw = logits / self.temperature
                    if self.top_k or self.top_p is not None:
                        draw = _truncate(draw, top_k=self.top_k, top_p=self.top_p)
                    nxt = _categorical(draw.unsqueeze(1), generator=generator).squeeze(1)
                    # `_categorical`'s softmax keeps the dtype, so this is the dtype it draws over.
                    n_cls, draw_dtype = int(draw.shape[-1]), draw.dtype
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
                if self.pad_draw_policy == "greedy":
                    # The other direction, and it is a real change on this arm rather than the no-op
                    # the pilot's 0/800 made it look like. See `__init__`.
                    nxt = torch.where((nxt == self.pad_id) & (greedy != self.pad_id), greedy, nxt)
                # Past `<eos>` the AR arm emits `<pad>`, so the two arms' outputs are the same shape
                # and §9's verified-pass@1 compares like with like. Dead while `eos_id is None`,
                # kept because a future corpus with a real terminator needs it and because it is
                # NOT what the rule above does: this absorbs, that one decides per position.
                y[:, i] = torch.where(done, torch.full_like(nxt, self.pad_id), nxt)
                committed = y[:, i]
                is_pad = committed == self.pad_id
                argmax_pad[:, i] = greedy == self.pad_id
                against_argmax += int((~is_pad & (greedy == self.pad_id)).sum())
                pad_against_argmax += int((is_pad & (greedy != self.pad_id)).sum())
                pad_takes += int(is_pad.sum())
                content_takes += int((~is_pad).sum())
                if self.eos_id is not None:
                    done = done | (y[:, i] == self.eos_id)
                if self.early_exit and i + 1 < n and bool(done.all()):
                    # X-074: every later position is `<pad>` in the full loop and already `<pad>`
                    # here. Replay the generator's remaining consumption, then stop.
                    exited, steps = True, i + 1
                    if self.temperature > 0.0:
                        burned = n - steps
                        _burn_draws(generator, (b, n_cls), draw_dtype, burned)
                    pad_takes += b * (n - steps)
                    argmax_pad[:, steps:] = True
                    break
        return Sampled(y=y, resolved_at=torch.arange(n, device=device).expand(b, n).contiguous(),
                       steps_taken=steps, against_argmax=against_argmax,
                       pad_against_argmax=pad_against_argmax,
                       content_takes=content_takes, pad_takes=pad_takes,
                       argmax_was_pad=argmax_pad, early_exited=exited, burned_steps=burned,
                       decoded_rows=decoded_rows)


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


def _bias_pad(logits: Tensor, masked: Tensor, bias: float, *, pad_id: int) -> Tensor:
    """Add `bias` to the `<pad>` logit at masked positions only. OUT OF PLACE, deliberately.

    `Tensor.float()` on an fp32 tensor returns SELF, so `constrained.float()` is frequently the same
    object as `constrained` — and `sample()` reuses `constrained` after the softmax. An in-place
    write here would corrupt a tensor two branches away, which is the kind of defect that shows up
    as a wrong number rather than as an exception.

    Masked only, because an already-resolved position's distribution is `carry_over_unmask`'s
    one-hot: biasing it would either do nothing (the observed id is not `<pad>`) or fight a
    constraint §6 states as part of the reverse process.
    """
    delta = torch.zeros_like(logits)
    delta[..., pad_id] = bias
    return logits + delta * masked.unsqueeze(-1)


def _truncate(logits: Tensor, *, top_k: int, top_p: float | None) -> Tensor:
    """Nucleus / top-k truncation, as `-inf` on the excluded ids. RANK 0 IS ALWAYS KEPT.

    That guarantee is what makes two claims true at once. `top_k = 1` is exactly greedy, so the
    knob's own degenerate setting is a check on it. And a position whose argmax is content can no
    longer draw `<pad>` once `<pad>` falls outside the nucleus — GAP-M3-005 prevented rather than
    repaired, at any seed, which is a stronger statement than any policy in `PAD_DRAW_POLICIES`
    makes.

    `cumsum < p` rather than `<= p` on the shifted cumulative mass is what keeps rank 0: the mass
    BEFORE the first element is 0, and 0 < p for every legal `top_p`.
    """
    out = logits
    if top_k:
        k = min(int(top_k), out.shape[-1])
        kth = out.topk(k, dim=-1).values[..., -1:]
        out = out.masked_fill(out < kth, float("-inf"))
    if top_p is not None:
        order = out.argsort(dim=-1, descending=True)
        probs = torch.softmax(out.gather(-1, order), dim=-1)
        before = probs.cumsum(dim=-1) - probs                  # mass strictly before each element
        drop = torch.zeros_like(out, dtype=torch.bool).scatter_(-1, order, before >= top_p)
        out = out.masked_fill(drop, float("-inf"))
    return out


def _threshold_take(take: Tensor, rank: Tensor, threshold: float) -> Tensor:
    """`wu2025fastdllm`'s parallel-decoding rule: keep only takes clearing `threshold`.

    A FLOOR ON TOP OF THE QUOTA'S CAP, never instead of it — and never below one per row, because a
    row that takes nothing makes the loop longer than `steps` and the sampler's cost stops being a
    function of its configuration, which is the same argument `_quota` already makes at its `min=1`.
    """
    keep = take & (rank >= threshold)
    empty = take.any(dim=1) & ~keep.any(dim=1)
    if bool(empty.any()):
        best = rank.masked_fill(~take, float("-inf")).argmax(dim=1, keepdim=True)
        keep = keep | (empty.unsqueeze(1)
                       & torch.zeros_like(keep).scatter_(1, best, True))
    return keep


def _temper(logits: Tensor, temperature: float, ptr_temperature: float | None,
            ptr_base: int) -> Tensor:
    """The draw tensor. `ptr_temperature is None` is the shipped `logits / temperature`, the same
    expression and so the same bits. Otherwise WP-J's block tempering of the normalised
    log-probabilities: `log p / T` on `[0, ptr_base)`, `log p / ptr_temperature` on the pointer
    block, i.e. `q(x) ∝ p(x)^(1/T_x)` (see `SamplerConfig.ptr_temperature`)."""
    if ptr_temperature is None:
        return logits / temperature
    lp = torch.log_softmax(logits, dim=-1)
    return torch.cat([lp[..., :ptr_base] / temperature, lp[..., ptr_base:] / ptr_temperature], dim=-1)


def _committed_ptrs(y: Tensor, masked: Tensor, ptr_base: int, kp: int) -> Tensor:
    """`(B, kp)` bool: pointer id `ptr_base + j` is committed somewhere in the row. `scatter_add_`
    on counts, not a bool `scatter_`, whose winner among duplicate indices is unspecified."""
    is_p = (~masked) & (y >= ptr_base) & (y < ptr_base + kp)
    idx = (y - ptr_base).clamp(0, max(kp - 1, 0))
    cnt = torch.zeros((y.shape[0], kp), dtype=torch.long, device=y.device)
    return cnt.scatter_add_(1, idx, is_p.long()) > 0


def _ptr_slots_target(logits: Tensor, y: Tensor, masked: Tensor, ptr_base: int,
                      minimum: int) -> tuple[Tensor, int]:
    """`ptr_slots_min`'s per-row target, fixed at the first step: `min(minimum, reachable)` with
    `reachable` the distinct pointer ids committed or finite at a masked position. Refuses a
    pointer axis narrower than `minimum` (no row of this model could meet it); returns the target
    and the number of rows capped below `minimum`."""
    kp = int(logits.shape[-1]) - ptr_base
    if kp < minimum:
        raise SampleError(f"ptr_slots_min = {minimum} exceeds the model's pointer axis ({max(kp, 0)} "
                          f"ids from V_out = {ptr_base}): no row could meet it")
    fin = (torch.isfinite(logits[..., ptr_base:]) & masked.unsqueeze(-1)).any(dim=1)
    reach = (fin | _committed_ptrs(y, masked, ptr_base, kp)).sum(dim=1)
    target = reach.clamp(max=minimum)
    return target, int((target < minimum).sum())


def _ptr_candidates(logits: Tensor, y: Tensor, masked: Tensor, greedy: Tensor, ptr_base: int,
                    target: Tensor, cfg: SamplerConfig) -> tuple[Tensor, Tensor, Tensor]:
    """WP-J `ptr_slots_min`, one step: `(cand, restrict, need)`. `cand` `(B, Ly)` — eligible masked
    positions of a row still short of its target whose `PTR_SLOTS_TOPK` most probable ids include a
    finite NEW pointer id; `restrict` `(B, Ly, C)` — True on every id a candidate may NOT draw (all
    but the new pointers); `need` `(B,)` — the row's remaining distinct-pointer deficit."""
    b, ly, n_ids = logits.shape
    kp = n_ids - ptr_base
    new = ~_committed_ptrs(y, masked, ptr_base, kp)                       # (B, kp)
    need = (target - (~new).sum(dim=1)).clamp(min=0)
    elig = masked & (greedy != cfg.pad_id) if cfg.exclude_pad_from_ranking else masked
    k = min(PTR_SLOTS_TOPK, n_ids)
    top = logits.topk(k, dim=-1).indices                                   # (B, Ly, k)
    fin = torch.isfinite(logits.gather(-1, top))
    is_new = new.gather(1, (top - ptr_base).clamp(0, kp - 1).reshape(b, -1)).reshape(b, ly, k)
    cand = (need > 0).unsqueeze(1) & elig & ((top >= ptr_base) & fin & is_new).any(dim=-1)
    allowed = torch.zeros((b, n_ids), dtype=torch.bool, device=logits.device)
    allowed[:, ptr_base:] = new
    restrict = cand.unsqueeze(-1) & ~allowed.unsqueeze(1)
    return cand, restrict, need


def _class_first(rank: Tensor, first: Tensor) -> Tensor:
    """A float64 key that puts every finite `first` position above every other finite one, each
    class in `rank`'s order — `ptr_first`'s commit order for `ViewGrammar.settle`, which takes one
    key. The take itself is computed exactly (two `_topk_mask` passes); this only orders a step's
    commits for the grammar's one-at-a-time legality check."""
    r = rank.double()
    fin = torch.isfinite(r)
    hi = torch.where(fin, r, torch.full_like(r, float("-inf"))).max(dim=1).values
    lo = torch.where(fin, r, torch.full_like(r, float("inf"))).min(dim=1).values
    span = hi - lo + 1.0
    span = torch.where(torch.isfinite(span), span, torch.ones_like(span))
    return torch.where(first & fin, r + span.unsqueeze(1), r)


def _step_flags(masked: Tensor, done: Tensor) -> tuple[bool, bool, bool]:
    """`(anything still masked, every row done, any row done)` in ONE device-to-host read — the
    three questions the early-exit/compact loop asks of the device after each step."""
    a, b, c = torch.stack([masked.any(), done.all(), done.any()]).tolist()
    return bool(a), bool(b), bool(c)


def _rows_of(enc: Any, rows: Tensor, b: int) -> Any:
    """`enc` restricted to batch rows `rows`: every tensor field whose leading dim is the batch."""
    import dataclasses

    if enc is None:
        return None
    if not dataclasses.is_dataclass(enc):
        raise SampleError(f"compact needs a dataclass encoding, got {type(enc).__name__}")
    upd = {}
    for f in dataclasses.fields(enc):
        v = getattr(enc, f.name)
        if isinstance(v, torch.Tensor) and v.dim() > 0 and v.shape[0] == b:
            upd[f.name] = v.index_select(0, rows)
    return dataclasses.replace(enc, **upd)


#: `torch.multinomial`'s two refusals, word for word, so a caller that matched on them still does.
_BAD_PROBS: Final[str] = "probability tensor contains either `inf`, `nan` or element < 0"
_ZERO_PROBS: Final[str] = "invalid multinomial distribution (sum of probabilities <= 0)"


def _invalid_probs(p: Tensor) -> tuple[Tensor, Tensor]:
    """0-d bool tensors `(bad_values, zero_row)` for `(N, C)` probabilities that came out of a
    softmax: no host sync. A softmax output is in `[0, 1]` or NaN, and sums to ~1 unless NaN, so a
    row's sum is non-finite exactly when `multinomial`'s `max < inf & min >= 0` check would fail on
    it; the zero-sum check is kept for the same refusal text, not because a softmax can reach it."""
    s = p.sum(dim=-1)
    return ~torch.isfinite(s).all(), (s == 0).any()


def _categorical(logits: Tensor, *, generator: torch.Generator | None,
                 bad: Tensor | None = None) -> Tensor:
    """Sample an id per position from `(B, T, C)` logits. Draws on the generator's device.

    THE EXPONENTIAL RACE, WHICH IS WHAT `torch.multinomial(p, 1)` RUNS. ATen's `num_samples == 1`
    path (Distributions.cpp, "Fast-path for no replacement or if only one sample is drawn") is
    `q = empty_like(p).exponential_(1, gen); div_out(q, p, q); argmax(q, -1)` after two `.item()`
    validity checks. Spelled out here it is the same kernels on the same shape, so the ids AND the
    generator state are bitwise multinomial's — `test_model_sample_race.py` pins it on CPU and
    `test_model_sample_cuda_rng.py` on CUDA — minus the two host syncs, which on the l1seq draw were
    two of the step's ~20.

    `bad=None` refuses an invalid row NOW, before any RNG is consumed (one sync, as before, with
    `multinomial`'s own messages). A 0-d bool `bad` defers the check instead: the flag is OR-ed in
    on the device and the caller raises once, at the end of its trajectory (`ConfidenceSampler`)."""
    b, t, c = logits.shape
    probs = torch.softmax(logits, dim=-1).reshape(-1, c)
    gdev = torch.device("cpu") if generator is None else generator.device
    p = probs.to(gdev)
    vals, zero = _invalid_probs(p)
    if bad is None:
        v, z = torch.stack([vals, zero]).tolist()
        if v:
            raise RuntimeError(_BAD_PROBS)
        if z:
            raise RuntimeError(_ZERO_PROBS)
    else:
        bad |= (vals | zero).to(bad.device)
    q = torch.empty_like(p).exponential_(1, generator=generator)
    idx = torch.div(p, q, out=q).argmax(dim=-1)
    return idx.reshape(b, t).to(logits.device)


#: `_burn_draws`' measured Philox offset step per (device, current device, shape, dtype): it is a
#: function of the element count, the dtype class and the CARD's SM count (the launch grid), never of
#: the seed or the values — 448 for a 16,384 x 3,188 fp32 draw on a 76-SM RTX 4090 Laptop, a
#: different number on a 128-SM desktop 4090. Measured, never assumed.
_OFFSET_STEP: dict[tuple, int] = {}


def _burn_draws(generator: torch.Generator | None, shape: tuple[int, ...], dtype: torch.dtype,
                n: int) -> None:
    """Advance `generator` exactly as `n` `_categorical` draws over a `shape` tensor of `dtype` would.

    The early exits (`SamplerConfig.early_exit`, `ArSampler`, `DvSampler`) leave a target's shared
    generator where the full loop would, so its LATER batches are bitwise the full loop's. A draw's
    only RNG use is ONE `exponential_` over the probabilities' shape (`_categorical`), so:
      * CUDA: the Philox offset moves by a fixed step per call. It is measured once on a CLONE of
        the generator (one `exponential_` of that shape) and the real generator jumps `n` steps —
        `test_model_sample_cuda_rng.py` checks the jump against `n` real `multinomial` calls;
      * CPU (and `generator=None`, the default CPU generator): `n` `exponential_` calls on one
        buffer — the consumption `multinomial` had, without its reductions and syncs.
    """
    if n <= 0:
        return
    gdev = torch.device("cpu") if generator is None else generator.device
    if gdev.type == "cuda" and generator is not None:
        key = (gdev.index, torch.cuda.current_device(), tuple(int(s) for s in shape), dtype)
        step = _OFFSET_STEP.get(key)
        if step is None:
            probe = torch.Generator(device=gdev)
            probe.set_state(generator.get_state())
            before = probe.get_offset()
            torch.empty(shape, dtype=dtype, device=gdev).exponential_(1, generator=probe)
            step = int(probe.get_offset() - before)
            _OFFSET_STEP[key] = step
        generator.set_offset(generator.get_offset() + n * step)
        return
    buf = torch.empty(shape, dtype=dtype, device=gdev)
    for _ in range(n):
        buf.exponential_(1, generator=generator)


def masked_logits(model: Any, batch: Mapping[str, Any], y: Tensor) -> Tensor:
    """One decode over an already-encoded batch. Exposed because every diagnostic in this module and
    in `repair.py` needs exactly this and nothing else, and re-deriving it invites a second
    `_encode` per call — `BASE` is 5,120 of the 5,248 memory positions."""
    with torch.no_grad():
        return model.decode(encode_batch(model, batch), y)


__all__ = ["DEFAULT_STEPS", "PTR_SLOTS_TOPK", "ArSampler", "ConfidenceSampler", "OverfitResult",
           "PreservationBias",
           "SampleError", "SamplerConfig", "Sampled", "StepRecord", "masked_logits",
           "overfit_batch", "preservation_bias"]
