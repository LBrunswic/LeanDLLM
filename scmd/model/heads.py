"""§5.3's pointer head, the augmented output space `[vocab ; K pointers]`, and its two hard rules.

WHAT THE OUTPUT SPACE IS, AND WHAT IT IS NOT
─────────────────────────────────────────────
`schemas.PTR_IN_VOCAB is False`, deliberately and asserted at import: there are no `<ptr:i>` tokens
in any tokenizer artifact. The `K` pointer slots exist in the OUTPUT dimension only —
`out_dim(V) = V + K_MAX` — and the softmax is joint over the concatenation. A model choosing a
premise and a model choosing a token are the same decision, taken once, which is what lets §6's `1/t`
masked cross-entropy run unchanged over the augmented space.

The consequence nobody states, and which fix 4 pins: an output id `V + k` has no INPUT
representation. §5.3 never says what the decoder should be fed at a position that has already been
resolved to a pointer, and every obvious answer is wrong in a way that only shows up two stages
later. A per-slot input embedding is a `K`-indexed parameter (fix 5 forbids it, and it silently
breaks padding invariance). Feeding the raw premise text is a different sequence length. Feeding
`<premise>` alone throws away *which* premise, so a repair round cannot see its own choice.

What is used instead, and what `PointerHead.input_embedding` computes:

    x[t] = emb(PREMISE_ID) + ptr_in(pooled[k])

— identity-preserving (the pooled vector is what distinguished the slot in the first place),
permutation-safe (it is a gather, so permuting slots permutes the gathered rows and nothing else),
and `K`-free (one `d x d` matrix regardless of `K`). It costs `+d²` parameters, which is why
`plan/P4-model/objective.md` requires 47.0 / 144.8 M to be **re-measured and re-reported** rather
than carried forward.

THE TWO HARD RULES ON THE LOGITS
────────────────────────────────
1. **`logits[..., MASK_ID] = -inf`, unconditionally** (fix 3). `<mask>` is the forward process's
   absorbing state, never a target. Left finite it is a token the model can emit, and §6's SUBS
   re-verification then has to decide what an emitted `<mask>` means; more practically, a sampler
   that unmasks a position to `<mask>` makes no progress and the round budget drains silently.
2. **`logits[..., V + k] = -inf` for every slot `k` that this example does not have** (fix 2's
   second half). `masked_mean` pools an absent slot to the zero vector, and a bilinear form can
   score a zero vector arbitrarily — `q·W·0 = 0` is a perfectly competitive logit when the real ones
   are near zero at init. At `K = 8`, 56 of 64 slots are absent; without this the model spends its
   pointer mass on them.

CARRY-OVER UNMASKING, HERE RATHER THAN IN THE SAMPLER
──────────────────────────────────────────────────────
§6's carry-over unmasking says an already-unmasked position keeps its token: the reverse process is
absorbing, so a revision would be the model contradicting a decision the trajectory has already
made. `carry_over_unmask` states that as a constraint on the LOGITS — the observed id gets `0`,
everything else `-inf` — so any sampler S10 writes inherits it by construction rather than by
remembering to copy the tensor afterwards. `wang2025remdm`'s remasking sampler and `zhang2026reflective`'s
local edits both deliberately break this rule; they are a different reverse process, and they must
opt out explicitly rather than by omission.

R9 NEEDS TWO KNOBS, AND FINDING THAT OUT COST ONE MEASUREMENT
─────────────────────────────────────────────────────────────
R9 has no precedent (`references/SOLUTIONS.md`, third table: every published copy/pointer mechanism
is autoregressive, one pointer per step). Nothing balances `V` tied-embedding logits against `K`
bilinear ones at init, and `[S9.thresholds]` bands BOTH the pointer mass (`[0.5, 2.0] x K/(V+K)`)
and the pointer argmax rate (`[2e-4, 0.30]`).

The obvious knob — rescale `ptr_q` — does not work, and the reason is worth not rediscovering.
Measured at the pilot tier at init **[m]**:

    vocab logits, within-position std      0.4505
    pointer logits, within-position std    0.0176      (25x smaller)
    pointer logits, per-position MEAN     -0.10 …     (a common offset, sign random per seed)
    cosine(pooled[slot i], pooled[slot j]) 0.981       (why both of the above are true)

Pooled premise vectors are nearly parallel: a masked mean over `Lp` LayerNormed positions is
dominated by the stack's mean direction, so the bilinear form is dominated by ONE rank-1 term
`(ptr_q x̄)·(ptr_k p̄)` shared by every slot. Scaling `ptr_q` scales that shared term too, so the
pointer mass moves *monotonically the wrong way* whenever the term is negative — measured
`3.98e-4 -> 1.68e-4` at `alpha = 10`, against a target of `4.88e-4`. A pure scale cannot reach it.

So the calibration has two knobs and solves TWO targets, one per gated band:

  * **scale** `ptr_q` by `alpha`, which sets how far the best pointer logit at a position rises
    above the rest — this is what the ARGMAX band is about, because an argmax is a max over `K`
    competing with a max over `V`;
  * **offset** by a learnable scalar `PointerHead.balance`, which multiplies the pointer half's
    partition function by `e^c` — this is what the MASS band is about, and it is strictly monotone
    in `c`, so its bracket is guaranteed.

`r9_calibrate` solves them jointly: an outer bisection on `alpha` against the argmax rate, with the
`balance` re-solved for the mass inside every step. Both are evaluated from three per-position
vectors (`logsumexp(v)`, `max(v)`, `max(z)`) precomputed once, so the whole nested solve costs one
forward pass and a few thousand scalar operations.

**Matching the two SPREADS is not enough, and that is the second thing measured here.** Setting the
pointer logits' within-position standard deviation equal to the vocab logits' — the obvious reading
of "make them exchangeable" — leaves the main tier's argmax rate at exactly **0 over 12,288
positions**, against a pre-registered floor of 2e-4. The reason is the same 0.97 cosine: `K = 64`
pointer logits that are nearly a common value plus a small perturbation have a maximum far below
what 64 *independent* draws of that standard deviation would give, while `max` over `V = 32,768`
vocab logits is fully developed. Equal variance is not equal maximum, so the argmax has to be
targeted directly rather than inferred from the variance.

`balance` is one new parameter and it is disclosed as such. It is also the piece with the closest
precedent: `see2017pointergen`'s `p_gen` and `merity2017pointersentinel`'s sentinel are both explicit
vocab-vs-pointer balance terms with their own parameters. It is learnable rather than a constant
because R9 is about the balance the model ENDS at, not only the one it starts at; freezing it would
make the init a permanent decision.

`pointer_mass` and `pointer_argmax_rate` are the diagnostics the calibration solves against, and
they are the same functions `[S9]`'s report rows use.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import torch
from torch import Tensor, nn
from torch.nn import functional as F

from scmd.common.schemas import MASK_ID, PREMISE_ID, PTR_IN_VOCAB

#: Pinned as an assertion, not as a comment. If `<ptr:i>` tokens were ever added to a tokenizer the
#: pointer head would have two disagreeing representations of the same decision, and the failure
#: would appear as a model that occasionally emits a pointer token into the vocab half of the
#: softmax — where nothing decodes it.
assert PTR_IN_VOCAB is False, (
    "scmd.model.heads assumes the K pointer slots live in the OUTPUT space only (§5.3). "
    "PTR_IN_VOCAB is True, so the tokenizer now has pointer tokens and this module is wrong."
)

#: What `-inf` is spelled as. A true `-inf` is correct for a softmax and produces `NaN` under
#: `logsumexp` only if an entire row is `-inf`, which cannot happen here: `MASK_ID` and the absent
#: slots are always a strict subset of `V + K`.
NEG_INF: float = float("-inf")


class PointerHead(nn.Module):
    """§5.3's bilinear pointer, plus the input embedding §5.3 never states (fix 4).

    Three matrices and no bias: a query projection off the decoder's final hidden state, a key
    projection off the pooled premise, and the input projection that turns a RESOLVED pointer back
    into something the decoder can read. None of them has a `K`-sized axis, which is what makes the
    head work unchanged at `K ∈ {8, 16, 32, 64}` and is asserted reflectively rather than reasoned
    about (`Scmd.k_axis_offenders`).

    `key_dim` is the width of the POOLED key and defaults to `d`. `ScmdConfig.dual_key` doubles it:
    the two projections that read `pooled` become `key_dim x d` while `ptr_q` and the bilinear
    contraction stay in `d`, so the `1/sqrt(d)` scaling below still means what R9 calibrated it to
    mean and a dual arm needs no second calibration band.
    """

    def __init__(self, d: int, *, key_dim: int | None = None, gate: bool = False) -> None:
        super().__init__()
        self.d = d
        #: RV-07(c)'s factorised output (`ScmdConfig.ptr_gate`): `g = sigmoid(gate(x))` is the
        #: probability that a position is a pointer at all. `None` is the shipped head, bit for bit.
        self.gate = nn.Linear(d, 1) if gate else None
        #: What `logits` and `input_embedding` expect `pooled`'s last axis to be. `d` unless the
        #: readout is dual, in which case the key is `[text ; signature]`.
        self.key_dim = d if key_dim is None else key_dim
        self.ptr_q = nn.Linear(d, d, bias=False)
        self.ptr_k = nn.Linear(self.key_dim, d, bias=False)
        #: Fix 4. Used only on the INPUT side, so it is untouched by the R9 output calibration —
        #: scaling it would change what a resolved pointer means to the decoder, not how often the
        #: head chooses one.
        self.ptr_in = nn.Linear(self.key_dim, d, bias=False)
        #: R9's balance term: ONE scalar added to every pointer logit. Slot-independent, so it
        #: cannot break permutation invariance, and `K`-free, so it cannot break fix 5. Set at init
        #: by the calibration and trained thereafter — see the module docstring for why a scale
        #: alone provably cannot reach the pre-registered band.
        self.balance = nn.Parameter(torch.zeros(()))

    def logits(self, x: Tensor, pooled: Tensor, slot_mask: Tensor) -> Tensor:
        """`(B, T, d)`, `(B, K, key_dim)`, `(B, K)` -> `(B, T, K)` with absent slots at `-inf`.

        `1/sqrt(d)` scaling for the same reason attention has it: without it the logit variance
        grows with `d` and the two model tiers would need different R9 calibrations to mean the same
        thing.
        """
        ptr = torch.einsum("btd,bkd->btk", self.ptr_q(x), self.ptr_k(pooled))
        ptr = ptr * (self.d ** -0.5) + self.balance
        return ptr.masked_fill(~slot_mask[:, None, :], NEG_INF)

    def input_embedding(self, pooled: Tensor, slot: Tensor) -> Tensor:
        """`(B, K, key_dim)` and `(B, T)` slot indices -> `(B, T, d)`, the `ptr_in(pooled[k])` term.

        A gather, which is what makes it permutation-safe: permute the slots and the same physical
        premise is gathered, at a different index. The caller adds `emb(PREMISE_ID)`.
        """
        idx = slot.unsqueeze(-1).expand(-1, -1, pooled.shape[-1])
        return self.ptr_in(torch.gather(pooled, 1, idx))


def gated_output(vocab_logits: Tensor, ptr_logits: Tensor, gate_logit: Tensor) -> Tensor:
    """RV-07(c): `(B, T, V)`, `(B, T, K)`, `(B, T, 1)` -> `(B, T, V + K)` LOG-PROBABILITIES.

    `log P(token v) = log(1 - g) + log_softmax(vocab)[v]` and
    `log P(slot k) = log g + log_softmax(slots)[k]`, with `g = sigmoid(gate_logit)`. The pointer
    half is normalised among the SLOTS only, so its mass is set by one learned gate per position
    rather than by a scalar `balance` that must out-shout every vocabulary row (RV-08).

    Returned in the joint space the shipped head uses, so nothing downstream changes: a log-prob
    vector is its own `log_softmax`, so the objective's cross-entropy reads `-log P(gold)`, and a
    sampler's softmax, argmax or temperature reads the same distribution. `<mask>` is forbidden
    exactly as in `apply_output_constraints`; an example with no real slot puts all mass on the
    vocabulary (`log(1 - g)` replaced by 0) instead of producing a NaN.
    """
    forbidden = torch.zeros(vocab_logits.shape[-1], dtype=torch.bool, device=vocab_logits.device)
    forbidden[MASK_ID] = True
    log_v = torch.log_softmax(vocab_logits.float().masked_fill(forbidden, NEG_INF), dim=-1)
    absent = torch.isneginf(ptr_logits)
    has = (~absent).any(dim=-1, keepdim=True)
    log_p = torch.log_softmax(ptr_logits.float().masked_fill(~has, 0.0), dim=-1)
    log_p = log_p.masked_fill(absent, NEG_INF)
    g = gate_logit.float()
    log_on = torch.where(has, F.logsigmoid(g), torch.full_like(g, NEG_INF))
    log_off = torch.where(has, F.logsigmoid(-g), torch.zeros_like(g))
    out = torch.cat([log_v + log_off, log_p + log_on], dim=-1)
    return out.to(vocab_logits.dtype)


def output_vocab(cfg: Any) -> int:
    """`V_out`, the first pointer id: the tokenizer's `vocab_size` plus the named core's `n_core`.

    THE POINTER OFFSET HAS ONE DEFINITION. corpus v5e places a D7 arm's core constants as vocabulary
    rows after the tokenizer's, inside the tied table, so `vocab_size` alone is no longer where the
    pointers start once `n_core > 0` — and a consumer that kept reading it would score the first
    `n_core` pointers as core tokens with nothing raised. `ScmdConfig.v_out` is the same number;
    this reads it off any config-shaped object, because the objective and the samplers are also
    driven by duck-typed stand-ins that predate `n_core` and, having no core, default it to 0.
    """
    return int(cfg.vocab_size) + int(getattr(cfg, "n_core", 0))


def split_ptr_in_ids(y: Tensor, vocab_size: int, k_max: int) -> tuple[Tensor, Tensor, Tensor]:
    """`y` over `[0, V+K)` -> `(token_ids, slot_ids, is_pointer)`, all the same shape as `y`.

    `token_ids` replaces every pointer id with `PREMISE_ID` so a single `emb` lookup is valid, and
    `slot_ids` is clamped into range so the gather is valid even at the positions the mask discards.
    Clamping rather than trusting the range matters: an id of `V + 64` at `K_MAX = 64` is an
    off-by-one somewhere upstream, and a raw gather would either read the wrong slot or abort inside
    a CUDA kernel with no line number.
    """
    is_ptr = y >= vocab_size
    slot = (y - vocab_size).clamp_(0, k_max - 1)
    tok = torch.where(is_ptr, torch.full_like(y, PREMISE_ID), y)
    return tok, slot, is_ptr


def apply_output_constraints(vocab_logits: Tensor, ptr_logits: Tensor) -> Tensor:
    """Concatenate to `(B, T, V+K)` and forbid `<mask>` (fix 3). Absent slots are already `-inf`.

    Applied on EVERY forward, training included, and not only at sampling time. A constraint the
    loss does not see is a constraint the model spends capacity learning to satisfy, and §6's
    objective is a plain cross-entropy over this space — so `<mask>` must be impossible in the
    normalisation, not merely absent from the labels.
    """
    joint = torch.cat([vocab_logits, ptr_logits], dim=-1)
    forbidden = torch.zeros(joint.shape[-1], dtype=torch.bool, device=joint.device)
    forbidden[MASK_ID] = True
    # Out-of-place. `joint[..., MASK_ID] = -inf` is an in-place write into the output of `cat`, which
    # autograd tolerates today and which no test would catch the day it stops tolerating it.
    return joint.masked_fill(forbidden, NEG_INF)


def tree_output(vocab_logits: Tensor, ptr_logits: Tensor, cons_logits: Tensor) -> Tensor:
    """The tree canvas's output space: `[vocab V_out | pointers K | constructors n_cons]`.

    `scmd.data.tree.types` fixes the order (`TreeLayout.cons_output(c, k) = V_out + k + c`), so the
    first `V_out + K` columns are EXACTLY the flat head's — `apply_output_constraints` on the same
    two blocks, `<mask>` forbidden (fix 3, a property of every forward) and absent slots `-inf` —
    and the constructor block is appended raw. Nothing here knows the grammar: which of these
    columns a given hole may take is `scmd.data.tree.canvas.legal_mask`'s, applied by the objective
    and the sampler (workload D10), so the model's numbers do not depend on the legality table.
    """
    return torch.cat([apply_output_constraints(vocab_logits, ptr_logits), cons_logits], dim=-1)


def carry_over_unmask(joint: Tensor, y: Tensor, *, mask_id: int = MASK_ID) -> Tensor:
    """§6's carry-over unmasking as a constraint on the logits, not as a copy after the fact.

    At every position where `y` is NOT `<mask>`, the distribution collapses onto the observed id.
    Returns a new tensor; `joint` is not modified, because a sampler that wants both the constrained
    and the unconstrained distribution (to report how often the model would have revised — the
    preservation-bias measurement `yu2026revise` motivates, taken at S10) needs both.

    The absorbing reverse process makes this exact rather than approximate: once a position is
    unmasked the trajectory has committed, and a model that revises it is not sampling from the
    process it was trained on.
    """
    keep = (y != mask_id).unsqueeze(-1)
    idx = y.unsqueeze(-1).clamp(0, joint.shape[-1] - 1)
    # Kept rows become all `-inf` and then get `0` back at the observed id. Rows still holding
    # `<mask>` are untouched, and the scatter writes their own value back so the two branches share
    # one code path instead of an `if` that only one of them ever exercises.
    out = joint.masked_fill(keep, NEG_INF)
    src = torch.where(keep, torch.zeros_like(idx, dtype=joint.dtype), joint.gather(-1, idx))
    return out.scatter(-1, idx, src)


def pointer_mass(joint: Tensor, vocab_size: int) -> Tensor:
    """Total softmax probability on the pointer half, per position. `(B, T, V+K)` -> `(B, T)`.

    R9's headline diagnostic. If the vocab and pointer logits were exchangeable this would be
    `K/(V+K)` — `64/16448 = 0.00389` at the pilot tier — and `[S9.thresholds]` gates the realised
    value into `[0.5, 2.0]` times that.
    """
    return torch.softmax(joint.float(), dim=-1)[..., vocab_size:].sum(-1)


def pointer_argmax_rate(joint: Tensor, vocab_size: int) -> Tensor:
    """Fraction of positions whose argmax is a pointer. `(B, T, V+K)` -> scalar.

    Reported beside `pointer_mass` because it is the *sharp* diagnostic: the mass moves by a factor
    of two over a wide range of pointer-logit scales, while the argmax rate — a maximum over `K`
    against a maximum over `V` — moves by orders. R9's two named failures are "the head never
    competes" (rate ~0) and "the head wins everything" (rate ~1); `[S9.thresholds]` bands it to
    `[2e-4, 0.30]`, and both failures are outside.
    """
    return (joint.argmax(-1) >= vocab_size).to(torch.float64).mean()


def exchangeable_pointer_mass(vocab_size: int, k: int) -> float:
    """`K/(V+K)` — what the mass would be if all `V+K` logits were exchangeable.

    The unit `[S9.thresholds]`'s `r9_init_ptr_mass_lo/hi` are expressed in. Written once, here, so
    the gate check and the calibration target cannot drift apart.
    """
    return k / float(vocab_size + k)


def r9_spread_scale(vocab_logits: Tensor, ptr_logits: Tensor, *, absent_ok: bool = False) -> float:
    """`alpha` making the pointer logits' within-position spread match the vocab logits'.

    WITHIN-position, over the last axis, and not the spread over the whole tensor: a max over `K`
    pointer logits competes with a max over `V` vocab logits at a FIXED proof position, so the
    common per-position offset is irrelevant to the argmax and only the across-slot spread is not.
    Averaging the per-position standard deviations rather than taking one global one is what keeps
    that distinction — the two differ by exactly the rank-1 term the module docstring measures.
    """
    if absent_ok:
        # A6 (`scmd.model.dv.dv_r9_calibrate`): each row's spread over its FINITE logits only — the
        # `-inf` columns are declarations a position cannot point at, and `<mask>`, not values.
        sv, sp = _finite_spread(vocab_logits), _finite_spread(ptr_logits)
    else:
        sv = float(vocab_logits.detach().float().std(dim=-1).mean())
        sp = float(ptr_logits.detach().float().std(dim=-1).mean())
    if not (sp > 0.0) or not (sv > 0.0):
        return 1.0
    return sv / sp


def _finite_spread(x: Tensor) -> float:
    """Mean over rows of the standard deviation of each row's finite entries (`absent_ok`)."""
    x = x.detach().double()
    fin = torch.isfinite(x)
    n = fin.sum(-1).clamp(min=1)
    x0 = torch.where(fin, x, torch.zeros_like(x))
    mean = x0.sum(-1, keepdim=True) / n.unsqueeze(-1)
    var = torch.where(fin, (x0 - mean) ** 2, torch.zeros_like(x)).sum(-1) / (n - 1).clamp(min=1)
    return float(var.sqrt().mean())


@dataclass(frozen=True)
class R9Calibration:
    """What the R9 solve did, in the form the report row needs.

    `bracketed` is the field that matters and the reason this is a dataclass rather than a pair: a
    solve that could not reach its argmax target falls back to spread-matching, which is a DIFFERENT
    init, and "calibrated" and "fell back" must not look the same in committed evidence.
    """

    spread_scale: float
    balance: float
    bracketed: bool
    target_mass: float
    target_argmax: float
    n_positions: int


def _r9_stats(vocab_logits: Tensor, ptr_logits: Tensor, *,
              absent_ok: bool = False) -> tuple[Tensor, Tensor, Tensor, Tensor]:
    """`(z, logsumexp(v), max(v), max(z))` — everything the nested solve reads, flattened over
    positions and in float64. Computed once; the solve never touches the full `(N, V)` tensor again,
    which is what makes a 60x80 nested bisection cost nothing.

    `absent_ok` (A6 only, `scmd.model.dv.dv_r9_calibrate`): a pointer column may be `-inf` — under
    the dynamic vocabulary the set of declarations a position can point at is the EXAMPLE's (its
    entries and statement binders), so the column count varies by example and padding is `-inf` by
    construction. A `-inf` column adds nothing to `logsumexp(alpha·z + c)` at any `alpha > 0`, so the
    solve is unchanged by how many there are; a row with NO finite column, or a NaN / `+inf`, is
    still refused."""
    v = vocab_logits.detach().double().reshape(-1, vocab_logits.shape[-1])
    z = ptr_logits.detach().double().reshape(-1, ptr_logits.shape[-1])
    if absent_ok:
        ok = (torch.isfinite(z) | torch.isneginf(z)).all() and torch.isfinite(z).any(-1).all()
        if not bool(ok):
            raise ValueError("the R9 solve (absent_ok) needs every position to have at least one "
                             "finite pointer logit and none NaN or +inf")
    elif not bool(torch.isfinite(z).all()):
        raise ValueError(
            "the R9 solve needs finite pointer logits, i.e. a calibration batch whose slots are all "
            "real. Absent slots are -inf and would make the solved balance depend on how much "
            "padding the batch happened to carry."
        )
    return z, torch.logsumexp(v, dim=-1), v.max(dim=-1).values, z.max(dim=-1).values


def r9_balance_for_mass(z: Tensor, lse_v: Tensor, target_mass: float, *, alpha: float = 1.0,
                        iters: int = 80, bracket: float = 80.0) -> float:
    """Solve the additive `c` making the mean pointer mass `target_mass` at scale `alpha`.

    The mass at one position is `sigmoid(logsumexp(alpha·z) + c - logsumexp(v))` — the softmax's
    pointer half over its total, written so that neither the `V`-wide tensor nor an exponential ever
    appears. Strictly increasing in `c` with limits 0 and 1, so the bracket cannot fail.
    """
    if not 0.0 < target_mass < 1.0:
        raise ValueError(f"target_mass must be in (0, 1), got {target_mass}")
    lse_z = torch.logsumexp(z * alpha, dim=-1)
    lo, hi = -bracket, bracket
    for _ in range(iters):
        mid = 0.5 * (lo + hi)
        if float(torch.sigmoid(lse_z + mid - lse_v).mean()) < target_mass:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def r9_calibrate(vocab_logits: Tensor, ptr_logits: Tensor, *, target_mass: float,
                 target_argmax: float, iters: int = 60,
                 alpha_lo: float = 1e-3, alpha_hi: float = 1e6,
                 absent_ok: bool = False) -> R9Calibration:
    """Fix 6's solve: `(alpha, balance)` hitting both pre-registered bands at once.

    Outer bisection on `log alpha` against the argmax rate, inner bisection on `balance` against the
    mass. Increasing `alpha` raises `alpha·max(z) - logsumexp(alpha·z)` monotonically (from `-log K`
    at `alpha -> 0` to `0` at `alpha -> inf`), and the mass constraint pins the rest of the
    expression, so the argmax rate is monotone in `alpha` and the outer bisection is well posed.

    The empirical argmax rate is quantised at `1/n_positions`, so a target below that resolves to
    "the first position crosses" — which realises slightly above target and inside a band spanning
    three orders of magnitude. Targeting a rate this code cannot resolve is deliberate: the
    alternative is to inflate the calibration batch until the exchangeable rate is resolvable, which
    is a 30x cost for a number the CLI re-measures at full geometry anyway.

    THE ANSWER IS THE MIDDLE OF A PLATEAU, NOT THE EDGE OF A STEP. The empirical rate is a step
    function of `alpha`, so a plain bisection converges onto a crossing — the `alpha` at which one
    position's gap is *exactly* zero. Re-evaluating that model in float32 then flips that one
    position and the realised rate comes back 0 while the solve reported success. (Observed:
    `argmax_rate 0.00000` against a target of `0.00195` at the main tier, with the solver's own
    float64 check passing.) So the solve brackets TWO consecutive levels and returns
    `sqrt(alpha_1 · alpha_2)`, which is strictly inside the plateau where the rate is constant and no
    position sits on the boundary.

    Falls back to spread-matching (`r9_spread_scale`) with `bracketed = False` when a target sits
    outside `[rate(alpha_lo), rate(alpha_hi)]`, rather than silently returning an endpoint. That
    happens when the rank-1 common term is strongly NEGATIVE: `alpha` scales it too, so a large
    `alpha` drives every pointer logit down instead of spreading the top one up, and the rate is
    pinned at 0 from both ends.
    """
    z, lse_v, m_v, m_z = _r9_stats(vocab_logits, ptr_logits, absent_ok=absent_ok)
    n = int(z.shape[0])

    def rate_at(alpha: float) -> float:
        c = r9_balance_for_mass(z, lse_v, target_mass, alpha=alpha)
        return float((m_z * alpha + c > m_v).double().mean())

    def alpha_for(rate: float) -> float | None:
        """Smallest `alpha` whose empirical argmax rate reaches `rate`, or `None` if unreachable."""
        if not rate_at(alpha_lo) <= rate <= rate_at(alpha_hi):
            return None
        lo, hi = alpha_lo, alpha_hi
        for _ in range(iters):
            mid = math.sqrt(lo * hi)
            if rate_at(mid) < rate:
                lo = mid
            else:
                hi = mid
        return hi

    def solved(alpha: float, bracketed: bool) -> R9Calibration:
        return R9Calibration(alpha, r9_balance_for_mass(z, lse_v, target_mass, alpha=alpha),
                             bracketed, target_mass, target_argmax, n)

    a1 = alpha_for(target_argmax)
    if a1 is None:
        return solved(r9_spread_scale(vocab_logits, ptr_logits, absent_ok=absent_ok), False)
    # The next level the sample can resolve. `rate_at(a1)` rather than `target_argmax`, because a
    # target below `1/n` resolves to the first crossing and the plateau above it starts there.
    a2 = alpha_for(rate_at(a1) + 1.0 / n)
    return solved(math.sqrt(a1 * a2) if a2 is not None and a2 > a1 else a1 * 1.05, True)
