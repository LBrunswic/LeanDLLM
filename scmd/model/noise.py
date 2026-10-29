"""§6's forward process: the linear schedule, the `1/t` weight, and tactic-granular masking.

WHY THE SCHEDULE IS A CLASS AND NOT THE LITERAL `1.0 / t`
────────────────────────────────────────────────────────
§6 does not assert the `1/t` weight, it *derives* it. MDLM's continuous-time NELBO
(`sahoo2024mdlm` §3.4, eq. 10) is

    L∞ = ∫₀¹ (α′_t / (1 − α_t)) · E_q log⟨x_θ(z_t, t), x⟩ dt

and §8.1's schedule is `α_t = 1 − t`, so `α′_t = −1`, `1 − α_t = t`, and the integrand's weight is
`1/t`. Written as the literal `1.0 / t` the derivation is a comment; written as
`-alpha_prime(t) / (1 - alpha(t))` it is code, and `test_alpha_prime_is_the_derivative_of_alpha`
checks `alpha_prime` against autograd rather than against the algebra it came from. The failure this
prevents is a later cosine or log-linear schedule being introduced by changing `alpha` alone and
leaving a `1/t` that no longer weights anything the model is trained under — which does not raise,
does not diverge, and simply optimises a different objective than the one the report names.

`t ~ U(0.001, 0.999)` is §6's, and the endpoints are not decoration. `t → 0` is where `1/t` reaches
1000 and where R8's gradient variance lives; `t → 1` is where every position is masked and the model
has only TARGET and `BASE` to go on. Both ends are in the training distribution deliberately, and
`t_min` is the one number that bounds the objective's variance — see `Schedule.weight_max`.

THE WHOLE `Ly` BLOCK IS CORRUPTED, `<pad>` TAIL INCLUDED
───────────────────────────────────────────────────────
§6: "Fixed `Ly = 384` with a learned `<eos>` and `<pad>` tail; the model learns to place `<eos>`."
So a position past the proof's end is a position the model must produce `<pad>` at, not a position
to be hidden — which is also what `layers.DecoderLayer` says at its self-attention call site, where
`key_padding_mask=None` is passed explicitly for this reason. `corrupt` therefore takes no validity
mask, and the consequence is stated rather than discovered: at the shipped geometry the tail is most
of the block, so most of the loss is `<pad>` prediction. That is the objective §6 specifies. R10 is
what happens when a model gets *too good* at it, and it is `scmd.model.sample`'s problem.

TACTIC GRANULARITY, AND THE THREE THINGS IT HAS TO GET RIGHT
────────────────────────────────────────────────────────────
§6 quotes `leang2026pythagoras`: "a whole tactic is therefore either masked in full or kept intact;
partial masking inside a tactic does not occur". `[S10.thresholds]` gates that at
`tactic_atomic_frac = 1.0` and `[S10]`'s `do_not_proceed_if` names it, so it is not a best effort.

1. **Spans arrive in TOKEN coordinates, and they are data.** M1 resolves tactic spans against the
   REPL's syntax tree in CHARACTER coordinates and M4's `align_spans` places them on tokens; neither
   is importable here (M3 must not import M1, and M4 would drag the tokenizer into the training
   step). So a `Span` is a plain `(start, end)` pair the caller supplies, and this module never asks
   where it came from.

2. **Spans can OVERLAP on tokens even when they are disjoint on characters**, and that is not an
   edge case — it is BPE. `scmd.tok.align.SpanAlignment.n_separable` exists precisely because a
   tactic can share its last token with the following `;`, and S5 bought `span_separable_frac = 1.0`
   at a measured 3.40% of the token budget to make the *sibling* case impossible. A span set that
   still overlaps cannot be masked all-or-nothing span by span: two draws would disagree on the
   shared token. `atomic_units` merges overlapping spans into one unit, which is the only resolution
   that preserves atomicity, and it RETURNS the merge count so a corpus whose spans stopped being
   separable shows up as a number instead of as a silently coarser mask.

3. **The residue is masked per token and is not pretended away.** Positions inside no span — the
   `by`, the whitespace the codec turned into `↵<n>`, the `<eos>` and the `<pad>` tail — get an
   independent Bernoulli(`t`) draw. `align.py`'s docstring already states this ("the residue has to
   fall back to plain token masking and be *counted*"), and `Corruption.span_covered_frac` counts it.

WHY THE COIN IS DRAWN PER EXAMPLE AND ALL THREE STREAMS ARE ALWAYS DRAWN
───────────────────────────────────────────────────────────────────────
`p_tac = 0.5` (§6) mixes the two granularities *across examples*, not within one: half the batch is
masked by tactic and half by token, so the model sees both regimes at every `t`. Mixing within an
example would make "either masked in full or kept intact" false by construction for the tokens the
coin landed the other way on.

All three draws — the coin, the per-token uniforms, the per-unit uniforms — happen on every call
whatever `p_tac` is, so the generator's stream advances by a fixed amount per call. Drawing the unit
uniforms only when the coin says so would make the corruption of example 5 depend on the coin of
example 4, and a batch reordering would then change the noise. That is the same purity property
`scmd.common.rng` buys for the distractor draw, one layer down.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from typing import Final

import torch
from torch import Tensor

from scmd.common.schemas import MASK_ID

#: §6's `t ~ U(0.001, 0.999)`. Named rather than inlined because `t_min` is what bounds `1/t`, and a
#: reader checking R8's variance argument needs to find the number in one place.
T_MIN: Final[float] = 0.001
T_MAX: Final[float] = 0.999
#: §6's mixing rate between tactic-granular and token-granular masking.
P_TAC: Final[float] = 0.5
#: X-071's block-AR masking (see `block_ar`). `block_len` is the fixed block's length in TOKENS;
#: 32 is the workload's proposal (`doc/tree-train/workload-2026-10-12.md` §5 row 6), not a
#: measured optimum — at the v5e view's proof lengths (p50 14 / p90 80 / p99 353 tokens,
#: `scmd/model/scmd.py` PILOT_V5E's comment) it gives a median proof one block and a p99 proof 12.
BLOCK_LEN: Final[int] = 32
#: How a row is cut into blocks: `fixed` token blocks of `block_len`, or `tactic` — a block boundary
#: at each outermost tactic span's start, falling back to `fixed` for a row with no span.
BLOCK_UNITS: Final[tuple[str, ...]] = ("fixed", "tactic")


class NoiseError(ValueError):
    """A span set or a `t` that cannot be corrupted as specified."""


# ══ the schedule ═════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Schedule:
    """§8.1's linear absorbing schedule, stated as `alpha` and differentiated for the weight.

    `alpha(t)` is the probability a position survives uncorrupted at time `t`, so the masking
    probability is `1 - alpha(t)` and — under the linear schedule and only under it — that is `t`
    itself. `mask_prob` is therefore NOT an alias for `t`: it is `1 - alpha(t)`, and it is what
    `corrupt` uses, so a schedule change moves the masking rate and the loss weight together.

    EVERYTHING HERE IS float64, AND THE REASON IS `1 − (1 − t)`. Writing the schedule honestly means
    round-tripping `t` through `alpha`, and that round trip is catastrophic cancellation at the small
    `t` where `1/t` matters most. Measured in float32 at `t = t_min`: `alpha` is 0.99900001287460327,
    `1 − alpha` is 0.00099998712539673, and the weight comes back **1000.0129** against a true
    1000.0 — a relative error of 1.3e-5, which is thirteen times the 1e-6 `[S10]`'s hand-written
    check demands. The check would then fail for a reason having nothing to do with the algebra it
    exists to check. `t` is one scalar per example and the weight is one multiply per masked
    position, so double precision here costs nothing measurable and the caller casts back.
    """

    t_min: float = T_MIN
    t_max: float = T_MAX

    def __post_init__(self) -> None:
        if not 0.0 < self.t_min < self.t_max < 1.0:
            raise NoiseError(
                f"need 0 < t_min < t_max < 1, got ({self.t_min}, {self.t_max}). `t = 0` is a "
                "weight of infinity and `t = 1` is a position with no information to condition on; "
                "§6 excludes both by sampling U(0.001, 0.999)."
            )

    # ── the schedule itself ──────────────────────────────────────────────────────────────────────
    @staticmethod
    def _t64(t: Tensor | float) -> Tensor:
        """`t` as a float64 tensor, keeping the autograd graph if it had one."""
        return t.to(torch.float64) if isinstance(t, Tensor) else torch.tensor(float(t),
                                                                              dtype=torch.float64)

    @classmethod
    def alpha(cls, t: Tensor | float) -> Tensor:
        """`α_t = 1 − t` (§8.1). The survival probability, not the masking probability."""
        return 1.0 - cls._t64(t)

    @classmethod
    def alpha_prime(cls, t: Tensor | float) -> Tensor:
        """`α′_t = −1`. Checked against autograd rather than asserted, because the whole point of
        writing the weight as a derivative is that the two cannot drift apart."""
        return torch.full_like(cls._t64(t).detach(), -1.0)

    def mask_prob(self, t: Tensor | float) -> Tensor:
        """`1 − α_t`, the probability a position is `<mask>` at time `t`.

        Equal to `t` under the linear schedule. Kept as its own call so that `corrupt` masks at the
        rate the *schedule* implies: a future schedule that changed `alpha` and left `corrupt`
        masking at `t` would train the model on a forward process the NELBO does not describe, and
        nothing would raise.
        """
        return 1.0 - self.alpha(t)

    def weight(self, t: Tensor | float) -> Tensor:
        """`−α′_t / (1 − α_t)` — the NELBO integrand's weight. `1/t` under the linear schedule.

        `sahoo2024mdlm` eq. (10) with the sign taken so the returned weight is POSITIVE and
        multiplies a positive cross-entropy: the paper's integrand carries `log⟨x_θ, x⟩` (a negative
        log-likelihood's negation), and SCMD's loss is stated in §6 as `(1/t) · Σ −log p`.
        """
        return -self.alpha_prime(t) / self.mask_prob(t)

    @property
    def weight_max(self) -> float:
        """The largest `1/t` the training distribution can produce — 1000.0 at `t_min = 0.001`.

        R8's exact signature is bucket 0 (`t < 0.1`) diverging while the aggregate stays flat, and
        this is the number that says how far a single example can dominate a batch: one position at
        `t = 0.001` carries the weight of a thousand at `t = 1`.
        """
        return float(self.weight(self.t_min))

    # ── sampling ─────────────────────────────────────────────────────────────────────────────────
    def sample_t(self, n: int, *, generator: torch.Generator | None = None,
                 device: torch.device | str = "cpu") -> Tensor:
        """`(n,)` draws from `U(t_min, t_max)`, one per EXAMPLE.

        Per example, not per position: `t` is the diffusion time of a whole sequence, and drawing it
        per position would make the corruption a mixture over times that no `1/t` can reweight back
        into the NELBO.

        Drawn on the GENERATOR's device and moved, so a CPU generator gives bitwise identical `t` on
        CPU and on CUDA. That is what makes a GPU run's noise reproducible from a laptop.

        Returned in float64 for the reason the class docstring gives: `t` and its weight have to
        agree to better than the 1e-6 `[S10]` checks, and `1 − (1 − t)` in float32 does not.
        """
        u = _rand((n,), generator=generator, device=device).double()
        return self.t_min + (self.t_max - self.t_min) * u


#: The one schedule the project trains under. A second one would need `[S10]`'s NELBO check re-run
#: against its own closed form, which is why there is no registry here.
LINEAR: Final[Schedule] = Schedule()


def _rand(shape: tuple[int, ...], *, generator: torch.Generator | None,
          device: torch.device | str) -> Tensor:
    """Uniforms drawn on the generator's device, then moved to `device`.

    `torch.rand(..., generator=g, device=cuda)` requires `g` to be a CUDA generator, and a CUDA
    generator's stream is not the CPU one's — so seeding a run identically on the two hosts would
    still give different noise. Drawing on the generator's own device and moving keeps the sequence
    a function of the seed alone.
    """
    gdev = torch.device("cpu") if generator is None else generator.device
    out = torch.rand(shape, generator=generator, device=gdev)
    return out.to(device)


# ══ tactic spans ═════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True, order=True)
class Span:
    """A half-open token range `[start, end)` inside the `Ly` proof block.

    TOKEN coordinates, not characters. M1's `TacticSpan` is the character-coordinate original and
    M4's `align_spans` is what places it on tokens; this is the shape M3 consumes, and it carries no
    text, no `used_constants` and no `Pos` — everything M3 could only misuse.

    `depth` mirrors `scmd.lean.tactics.TacticSpan.depth` (0 = outermost, combinators nest their
    children deeper) and is used only by `enclosing_span` in `scmd.model.repair`, where "innermost"
    has to be decided the same way M1 decides it. It is optional because the masking path never
    needs it: `atomic_units` merges by overlap, and a nested child overlaps its parent.
    """

    start: int
    end: int
    depth: int = 0

    def __post_init__(self) -> None:
        if self.start < 0 or self.end <= self.start:
            raise NoiseError(f"span [{self.start}, {self.end}) is empty or negative; a tactic that "
                             "covers no token cannot be masked all-or-nothing")

    @property
    def n_tokens(self) -> int:
        return self.end - self.start

    def contains(self, pos: int) -> bool:
        return self.start <= pos < self.end

    def overlaps(self, other: Span) -> bool:
        """Shares at least one token. Adjacency is NOT overlap: `[0,3)` and `[3,6)` are two
        tactics that can be masked independently, and merging them would coarsen the mask for no
        reason."""
        return self.start < other.end and other.start < self.end


def atomic_units(spans: Iterable[Span]) -> tuple[list[Span], int]:
    """Merge token-overlapping spans into disjoint atomic units. Returns `(units, n_merged)`.

    THE MERGE IS THE ONLY RESOLUTION THAT PRESERVES ATOMICITY. If two spans share a token and are
    drawn independently, the shared token takes one draw and contradicts the other — so one of the
    two spans is partially masked, and `tactic_atomic_frac` is below 1.0 by construction rather than
    by accident. Masking the union instead keeps every original span all-or-nothing, at the cost of
    sometimes masking two tactics together.

    `n_merged` is `len(spans) - len(units)` and is reported, never hidden. S5 bought
    `span_separable_frac = 1.0` on the corpus at a measured 3.40% of the token budget, so on
    `corpus_v2` this should be 0 — and if a future tokenizer change makes it non-zero, the mask
    gets coarser and this is the number that says so.
    """
    ordered = sorted(spans, key=lambda s: (s.start, s.end))
    units: list[Span] = []
    for s in ordered:
        if units and units[-1].overlaps(s):
            prev = units[-1]
            units[-1] = Span(prev.start, max(prev.end, s.end), min(prev.depth, s.depth))
        else:
            units.append(s)
    return units, len(ordered) - len(units)


def unit_index(units: Sequence[Span], ly: int, *,
               device: torch.device | str = "cpu") -> Tensor:
    """`(ly,)` int64: for each position, the index of the unit covering it, or `-1`.

    Built once per example and cacheable — a proof's spans do not change between epochs, only its
    noise does. Kept public so a dataset can precompute it rather than rebuilding it every step.
    """
    idx = torch.full((ly,), -1, dtype=torch.long, device=device)
    for i, u in enumerate(units):
        if u.start >= ly:
            continue
        idx[u.start:min(u.end, ly)] = i
    return idx


# ══ the forward process ══════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Corruption:
    """One draw of `q(y_t | y_0)`, with everything the loss and the diagnostics need.

    `masked` rather than `y_noisy == MASK_ID`: a proof that legitimately contained `<mask>` would
    make the two disagree, and while no `corpus_v2` proof does, the loss must not be defined by a
    token comparison that a data change could silently redefine.
    """

    #: `(B, Ly)` — `y_0` with the masked positions replaced by `<mask>`.
    y_noisy: Tensor
    #: `(B, Ly)` bool — `True` where the loss is computed. The ONLY definition of "masked".
    masked: Tensor
    #: `(B,)` — the diffusion time per example. `weight = 1/t`, one value per example.
    t: Tensor
    #: `(B,)` bool — which examples were masked tactic-granularly (the `p_tac` coin).
    tactic: Tensor
    #: how many spans `atomic_units` had to merge, summed over the batch. 0 on a separable corpus.
    n_merged: int = 0
    #: fraction of positions covered by some span. The residue is masked per token (§6's fallback).
    span_covered_frac: float = 0.0
    #: X-071, `block_ar`. `None` on every corruption `corrupt` alone makes, so a `p_block = 0`
    #: objective carries exactly the object it always did. `block[b]` says row `b` was cut into
    #: blocks; `row_scale[b]` (float64) is the factor its scored positions' weight is multiplied by —
    #: the row's block count for a block row, 1 otherwise; `block_lo`/`block_hi` the scored block.
    block: Tensor | None = None
    row_scale: Tensor | None = None
    block_lo: Tensor | None = None
    block_hi: Tensor | None = None
    #: block rows whose `tactic` cut fell back to `fixed` for want of a span. Counted, never hidden:
    #: 45.5% of the v5e view's rows carry no span (`doc/tree-train/proposal-view.md` §1.6).
    n_block_fallback: int = 0

    @property
    def n_masked(self) -> int:
        return int(self.masked.sum())

    @property
    def masked_frac(self) -> float:
        return float(self.masked.double().mean()) if self.masked.numel() else 0.0


def corrupt(y0: Tensor, *, t: Tensor, schedule: Schedule | None = None,
            spans: Sequence[Sequence[Span]] | None = None,
            p_tac: float = 0.0, generator: torch.Generator | None = None,
            mask_id: int = MASK_ID) -> Corruption:
    """`q(y_t | y_0)`: mask each position with probability `mask_prob(t)`, tactics as units.

    `schedule` is threaded rather than taken from the module-level `LINEAR`, and the reason is the
    NELBO check: the estimator's whole content is that the masking rate and the loss weight cancel,
    and a `corrupt` that always masked at `LINEAR`'s rate would make that identity hold no matter
    what weight the objective applied. `test_a_wrong_weight_is_caught_by_the_closed_form` runs a
    schedule with the right rate and a wrong weight, and it can only fail if the two come from the
    same object.

    `y0` is `(B, Ly)` and `t` is `(B,)`. `spans[b]` is example `b`'s tactic spans in token
    coordinates; it may be empty, and it is REQUIRED as soon as `p_tac > 0` — a `p_tac` with no
    spans would silently degrade to token masking and report a `tactic_atomic_frac` of 1.0 over
    zero spans, which is the shape of a gate passing because it measured nothing.

    Three draws, always, in a fixed order (coin, tokens, units), so the stream advances by the same
    amount whatever the coin says and a batch reordering cannot change any example's noise.
    """
    if y0.dim() != 2:
        raise NoiseError(f"y0 must be (B, Ly), got {tuple(y0.shape)}")
    b, ly = y0.shape
    if t.shape != (b,):
        raise NoiseError(f"t must be (B,) = ({b},) — one diffusion time per EXAMPLE, not per "
                         f"position — got {tuple(t.shape)}")
    if not 0.0 <= p_tac <= 1.0:
        raise NoiseError(f"p_tac must be in [0, 1], got {p_tac}")
    if p_tac > 0.0 and spans is None:
        raise NoiseError(
            "p_tac > 0 with no spans. Falling back to token masking here would report "
            "tactic_atomic_frac = 1.0 over an empty span set — a gate passing because it measured "
            "nothing. Pass `spans=[[] for _ in batch]` if the batch genuinely has none.")
    if spans is not None and len(spans) != b:
        raise NoiseError(f"{len(spans)} span lists for {b} examples")

    device = y0.device
    p = (schedule or LINEAR).mask_prob(t).to(device).unsqueeze(1)          # (B, 1)

    coin = _rand((b,), generator=generator, device=device)
    tactic = coin < p_tac
    token_u = _rand((b, ly), generator=generator, device=device)
    token_mask = token_u < p

    n_merged = 0
    covered = 0
    if spans is None:
        unit_u = _rand((b, 1), generator=generator, device=device)   # drawn and discarded, so the
        del unit_u                                                   # stream length is p_tac-free
        masked = token_mask
    else:
        per_example: list[list[Span]] = []
        for row in spans:
            units, merged = atomic_units(row)
            n_merged += merged
            covered += sum(min(u.end, ly) - u.start for u in units if u.start < ly)
            per_example.append(units)
        u_max = max((len(u) for u in per_example), default=0)
        unit_u = _rand((b, max(u_max, 1)), generator=generator, device=device)
        unit_mask = unit_u < p                                       # (B, U) all-or-nothing per unit
        idx = torch.stack([unit_index(u, ly, device=device) for u in per_example])   # (B, Ly)
        in_span = idx >= 0
        # `clamp(min=0)` keeps the gather legal at the `-1` positions; `torch.where` then discards
        # what it read there. Gathering with `-1` would wrap to the last unit and mask the residue
        # in lockstep with it — a coupling no test on the spans themselves would see.
        gathered = torch.gather(unit_mask, 1, idx.clamp(min=0))
        tactic_mask = torch.where(in_span, gathered, token_mask)
        masked = torch.where(tactic.unsqueeze(1), tactic_mask, token_mask)

    y_noisy = torch.where(masked, torch.full_like(y0, mask_id), y0)
    return Corruption(y_noisy=y_noisy, masked=masked, t=t, tactic=tactic, n_merged=n_merged,
                      span_covered_frac=(covered / (b * ly)) if b * ly else 0.0)


# ══ A6 (X-083): R14's coupled units — a declaration and its uses under ONE coin ══════════════════
def coupled_unit_index(ly: int, couple_of: Sequence[int], *, units: Sequence[Span] | None = None
                       ) -> list[int]:
    """`(ly,)` list: each position's merged-unit REPRESENTATIVE (the unit's smallest position).

    The base units are the tactic `units` (each `[start, end)`, already `atomic_units`-disjoint) and
    a singleton for every position no unit covers (the token-granular draw passes `units=None`, so
    every position starts alone). Then R14 (the maintainer, 2026-10-20, Q9 option (c)): for every
    proof use `p` of a PROOF declaration, `couple_of[p]` is the declaration's position, and the unit
    holding the declaration and the unit holding the use become ONE unit (union-find). Statement
    binders and entry heads are never noised, so they couple nothing (`couple_of` is −1 there).
    `scmd.data.view.dv_example.coupled_units` is the data side's reference merge; the test checks the
    two agree."""
    rep = list(range(ly))
    if units is not None:
        for u in units:
            lo, hi = int(u.start), min(int(u.end), ly)
            for p in range(lo, hi):
                rep[p] = lo
    parent = list(range(ly))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for p in range(ly):
        a = find(rep[p])
        if a != p and parent[p] == p:
            parent[p] = a
    for p, dp in enumerate(couple_of[:ly]):
        dp = int(dp)
        if dp < 0:
            continue
        if not 0 <= dp < ly:
            raise NoiseError(f"couple_of[{p}] = {dp} is outside the Ly = {ly} proof block")
        a, b = find(p), find(dp)
        if a != b:
            parent[max(a, b)] = min(a, b)
    return [find(p) for p in range(ly)]


def corrupt_coupled(y0: Tensor, *, t: Tensor, couple_of: Tensor, schedule: Schedule | None = None,
                    spans: Sequence[Sequence[Span]] | None = None, p_tac: float = 0.0,
                    generator: torch.Generator | None = None, mask_id: int = MASK_ID) -> Corruption:
    """A6's `q(y_t | y_0)`: `corrupt`'s two granularities with R14's coupling, ONE coin per merged
    unit — so every position is masked with probability exactly `mask_prob(t)` and the `1/t` weight
    is the exact NELBO weight, unchanged (a merged unit is one larger dimension whose tokens the
    model predicts factorised, the estimator `[S10]`'s tactic units already rely on).

    D6 then holds BY CONSTRUCTION: a use and its declaration share a coin, so no draw leaves a use
    visible with its declaration masked (`lc`'s DV5).

    Draws, always and in this order: the coin `(B,)`, the token-unit uniforms `(B, Ly)`, the
    tactic-unit uniforms `(B, Ly)` — a fixed amount per call, whatever the coin says (the purity rule
    of `corrupt`). Each merged unit reads the uniform at its representative position. `p_tac > 0`
    needs `spans` (the same refusal as `corrupt`). `corrupt` itself is untouched: this is a second
    function, called only by `scmd.model.objective.DvObjective`."""
    if y0.dim() != 2:
        raise NoiseError(f"y0 must be (B, Ly), got {tuple(y0.shape)}")
    b, ly = y0.shape
    if t.shape != (b,):
        raise NoiseError(f"t must be (B,) = ({b},), got {tuple(t.shape)}")
    if couple_of.shape != (b, ly):
        raise NoiseError(f"couple_of must be (B, Ly) = ({b}, {ly}), got {tuple(couple_of.shape)}")
    if not 0.0 <= p_tac <= 1.0:
        raise NoiseError(f"p_tac must be in [0, 1], got {p_tac}")
    if p_tac > 0.0 and spans is None:
        raise NoiseError("p_tac > 0 with no spans (the `corrupt` refusal): pass `[[] …]` for none")
    if spans is not None and len(spans) != b:
        raise NoiseError(f"{len(spans)} span lists for {b} examples")
    device = y0.device
    p = (schedule or LINEAR).mask_prob(t).to(device).unsqueeze(1)
    coin = _rand((b,), generator=generator, device=device)
    tactic = coin < p_tac
    u_tok = _rand((b, ly), generator=generator, device=device)
    u_tac = _rand((b, ly), generator=generator, device=device)
    cpl = couple_of.detach().cpu().tolist()
    tok_rep, tac_rep = [], []
    n_merged = covered = 0
    for r in range(b):
        tok_rep.append(coupled_unit_index(ly, cpl[r]))
        if spans is not None:
            units, merged = atomic_units(spans[r])
            n_merged += merged
            covered += sum(min(u.end, ly) - u.start for u in units if u.start < ly)
            tac_rep.append(coupled_unit_index(ly, cpl[r], units=[u for u in units if u.start < ly]))
        else:
            tac_rep.append(tok_rep[-1])
    i_tok = torch.tensor(tok_rep, dtype=torch.long, device=device)
    i_tac = torch.tensor(tac_rep, dtype=torch.long, device=device)
    m_tok = torch.gather(u_tok, 1, i_tok) < p
    m_tac = torch.gather(u_tac, 1, i_tac) < p
    masked = torch.where(tactic.unsqueeze(1), m_tac, m_tok)
    y_noisy = torch.where(masked, torch.full_like(y0, mask_id), y0)
    return Corruption(y_noisy=y_noisy, masked=masked, t=t, tactic=tactic, n_merged=n_merged,
                      span_covered_frac=(covered / (b * ly)) if b * ly else 0.0)


# ══ X-071: block-autoregressive masking ══════════════════════════════════════════════════════════
def block_bounds(length: int, ly: int, block_len: int = BLOCK_LEN, *,
                 units: Sequence[Span] | None = None) -> tuple[list[int], bool]:
    """One row's block boundaries `[0 = e_0 < e_1 < … < e_n = E]` and whether `tactic` fell back.

    `E = min(ly, length + 1)`: the proof's `length` positions plus ONE — the position the proof
    ends at, which holds `<eos>` under `eos_terminator` and the first `<pad>` otherwise. That is
    the last position a sampler reads (`eos_mode = "cut"` and every decoder cut at the first `<eos>`
    / treat the rest as tail), so the blocks cover exactly the positions whose value a draw keeps,
    and the end marker is always inside one of them: a block-AR row still teaches where to stop.

    `units` given (the `tactic` cut): a boundary at each unit's start strictly inside `(0, E)`. A
    row with no unit starting inside its extent has no tactic structure to cut at and takes the
    `fixed` cut, and the second return value says so.
    """
    if block_len < 1:
        raise NoiseError(f"block_len must be >= 1, got {block_len}")
    if ly < 1 or length < 0:
        raise NoiseError(f"need ly >= 1 and length >= 0, got ly={ly}, length={length}")
    e = min(int(ly), int(length) + 1)
    if units is not None:
        starts = sorted({int(u.start) for u in units if 0 < int(u.start) < e})
        if starts or any(int(u.start) == 0 for u in units):
            return [0, *starts, e], False
    return [*range(0, e, int(block_len)), e], units is not None


def block_ar(c: Corruption, y0: Tensor, lengths: Tensor, *, p_block: float,
             block_len: int = BLOCK_LEN, unit: str = "fixed",
             spans: Sequence[Sequence[Span]] | None = None,
             generator: torch.Generator | None = None, mask_id: int = MASK_ID,
             draws: tuple[Tensor, Tensor] | None = None) -> Corruption:
    """X-071: with probability `p_block` per row, turn `c` into a BLOCK-AUTOREGRESSIVE corruption.

    A block row is cut into blocks (`block_bounds`), one block `b` is drawn uniformly, and

        positions before block b    clean (y0)            — the block-AR conditioning prefix
        block b                     `c`'s own mask at t   — scored
        positions after block b     all `<mask>`          — NOT scored

    and the row's weight is multiplied by its block count `n` (`row_scale`). That is the whole
    estimator, and it is exact for the block factorisation `log p(y) = Σ_b log p(y_b | y_<b)`
    (`arriola2025blockdiffusion`'s BD3-LM, whose per-block term is MDLM's NELBO): with `b` uniform,

        E_b E_t E_q [ n · w(t) · Σ_{i∈b, masked} ℓ_i ]  =  Σ_b E_t E_q [ w(t) · Σ_{i∈b, masked} ℓ_i ]

    — the sum over blocks of each block's own NELBO. Under a context-independent stub every `ℓ_i`
    is a constant `c_i` and the right side is `Σ_{i<E} c_i` exactly
    (`tests/unit/test_model_block_ar.py`); dropping the `n` gives `Σ c_i / n` and is the negative
    control. The later blocks are masked rather than cut away because SCMD's decoder is
    bidirectional: a `<mask>` carries no content, so `p(y_b | y_<b, <mask>…)` is a conditional on
    the prefix alone, which is what the sequential sampler presents at inference.

    THE MASK INSIDE BLOCK b IS `c`'s, NOT A FRESH DRAW. Every position's masking marginal is then
    `mask_prob(t)` exactly as for a token row (and as for a `p_tac` row: a tactic unit inside the
    block stays all-or-nothing), so the weight's cancellation is unchanged and nothing new is
    drawn per position. What IS drawn — a row coin and a block uniform, `(B,)` each — is drawn on
    every call whatever the coins say, after `corrupt`'s own draws, so the stream advances by a
    fixed amount and the token rows of a `p_block > 0` batch are corrupted exactly as they would
    be at `p_block = 0` with the same generator state. At `p_block = 0` this function is not called
    at all (`MdlmObjective.draw`): nothing is drawn and `c` is returned by the caller untouched.

    `draws = (coin, pick)`, two `(B,)` uniforms, replaces the generator — the seam the exact
    enumeration in `test_model_block_ar.py` uses to visit every block. Training never passes it.
    """
    if not 0.0 <= p_block <= 1.0:
        raise NoiseError(f"p_block must be in [0, 1], got {p_block}")
    if unit not in BLOCK_UNITS:
        raise NoiseError(f"block unit {unit!r} must be one of {BLOCK_UNITS}")
    if unit == "tactic" and spans is None:
        raise NoiseError("block unit 'tactic' needs the batch's spans; pass `[[] …]` for none")
    b, ly = y0.shape
    if lengths.shape != (b,):
        raise NoiseError(f"lengths must be (B,) = ({b},), got {tuple(lengths.shape)}")
    if spans is not None and len(spans) != b:
        raise NoiseError(f"{len(spans)} span lists for {b} examples")
    device = y0.device
    if draws is None:
        coin = _rand((b,), generator=generator, device=device)
        pick = _rand((b,), generator=generator, device=device).double()
    else:
        coin, pick = (d.to(device) for d in draws)
        if coin.shape != (b,) or pick.shape != (b,):
            raise NoiseError(f"draws must be two (B,) = ({b},) tensors")
        pick = pick.double()
    is_block = coin < p_block
    lo = torch.zeros(b, dtype=torch.long)
    hi = torch.full((b,), ly, dtype=torch.long)
    scale = torch.ones(b, dtype=torch.float64)
    fallback = 0
    for r in torch.nonzero(is_block.cpu(), as_tuple=True)[0].tolist():
        units = atomic_units(spans[r])[0] if unit == "tactic" else None
        bounds, fell = block_bounds(int(lengths[r]), ly, block_len, units=units)
        fallback += int(fell)
        n = len(bounds) - 1
        k = min(int(float(pick[r]) * n), n - 1)
        lo[r], hi[r], scale[r] = bounds[k], bounds[k + 1], float(n)
    pos = torch.arange(ly, device=device).unsqueeze(0)
    lo_d, hi_d = lo.to(device).unsqueeze(1), hi.to(device).unsqueeze(1)
    rows = is_block.unsqueeze(1)
    before = rows & (pos < lo_d)
    after = rows & (pos >= hi_d)
    scored = c.masked & ~before & ~after
    y_noisy = torch.where(before, y0, c.y_noisy)
    y_noisy = torch.where(after, torch.full_like(y0, mask_id), y_noisy)
    return Corruption(y_noisy=y_noisy, masked=scored, t=c.t, tactic=c.tactic, n_merged=c.n_merged,
                      span_covered_frac=c.span_covered_frac, block=is_block,
                      row_scale=scale.to(device), block_lo=lo.to(device), block_hi=hi.to(device),
                      n_block_fallback=fallback)


# ══ the gated diagnostic ═════════════════════════════════════════════════════════════════════════
def tactic_atomic_frac(masked: Tensor, spans: Sequence[Sequence[Span]]) -> float:
    """`[S10.thresholds]`'s `tactic_atomic_frac`: fraction of spans masked in full or kept intact.

    Measured over the ORIGINAL spans, never over `atomic_units`' merged ones. Measuring the units
    would make the number 1.0 by construction — the merge exists to guarantee it — and the gate
    would then be a test of the merge rather than of the masking. The property §6 actually claims is
    about the tactics the REPL reported, so those are what is counted.

    A span with no position inside `Ly` (a proof truncated at the budget) is skipped rather than
    counted as atomic: it was never at risk, and counting it would let truncation inflate the rate.
    """
    total = 0
    atomic = 0
    ly = int(masked.shape[1])
    for b, row in enumerate(spans):
        for s in row:
            lo, hi = s.start, min(s.end, ly)
            if lo >= hi:
                continue
            total += 1
            window = masked[b, lo:hi]
            if bool(window.all()) or not bool(window.any()):
                atomic += 1
    return atomic / total if total else 1.0


__all__ = ["BLOCK_LEN", "BLOCK_UNITS", "LINEAR", "P_TAC", "T_MAX", "T_MIN", "Corruption",
           "NoiseError", "Schedule", "Span", "atomic_units", "block_ar", "block_bounds", "corrupt",
           "corrupt_coupled", "coupled_unit_index", "tactic_atomic_frac", "unit_index"]
