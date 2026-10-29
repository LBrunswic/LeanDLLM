"""C3, operationally: re-mask exactly the enclosing tactic span and re-denoise. Nothing else moves.

WHAT THE CLAIM IS, AND WHAT THIS FILE HAS TO ESTABLISH
─────────────────────────────────────────────────────
§6: "Sample a candidate, check it with the verifier. On failure, Lean returns an error *position*;
map it to the enclosing tactic span, re-mask exactly that span, and re-denoise conditioned on the
surviving proof and the error message. Iterate up to `r = 4` rounds. This is the same forward
process, not an extra corrector model — Diffusion-Proof needed a separately fine-tuned
dLLM-Corrector-7B for the equivalent capability, and Baldur (`first2023baldur`) likewise needed a
separately fine-tuned repair model. **The claim is the absence of a second model and the locality of
the edit.**"

So the two things this module must make checkable are exactly those two: no second model (there is
one `Scmd` here and no parameters of its own), and locality — `repair_locality_exact = 1.0`, "exactly
the enclosing span re-masked, all else bitwise unchanged". Locality is not a soft property. A repair
that re-denoises the whole proof would still improve pass@1 and would still need no second model,
and it would not be C3.

M3 NEVER LEARNS THAT LEAN EXISTS
────────────────────────────────
`plan/P4-model/objective.md`: "**Must not import M1.** `repair.py` takes an **injected `verify_fn`
callback**. The model never learns that Lean exists." Not even in a type annotation — so `Verdict`
is declared here, over token indices, and the adapter that turns a REPL error `Pos` into a token
index lives on the caller's side of the seam (M7's evaluation harness). The seam is one function:

    verify_fn(proof_ids, example=b) -> Verdict(ok, error_pos, message)

`error_pos` is a TOKEN index into the `Ly` proof block, because that is the only coordinate M3 has.
Characters are M1's, character↔token alignment is M4's, and doing either here would be a second
implementation of something already measured (`tok.span_alignment_frac_s5 = 0.996722`).

`enclosing_span` IS A SECOND IMPLEMENTATION, DELIBERATELY, AND IT AGREES WITH THE FIRST
──────────────────────────────────────────────────────────────────────────────────────
`scmd.lean.tactics.enclosing_span` picks `max(hits, key=(depth, -n_chars))` — the innermost span
containing the position — and its docstring says why: "Lean reports an error at the failing tactic,
and re-masking its enclosing combinator would discard sibling tactics that were fine — a larger edit
than the error justifies, and C3's whole claim is about locality." The rule here is the same with
`n_tokens` for `n_chars`, because the coordinate system is the only difference. It is a second
implementation because the alternative is importing M1, and the two are checked against each other
on the committed span fixtures rather than assumed to agree.

THE DOCUMENTED DEGRADATIONS, WHICH ARE THE INTERESTING PART
───────────────────────────────────────────────────────────
`[S10]`'s criterion asks for repair that "degrades documented-ly on a bogus error position". Three
things can go wrong that are not bugs, and each returns a named reason instead of doing something
plausible:

  * **`no-enclosing-span`** — the error position falls inside no tactic span. Real: Lean can report
    at the declaration header, at a position the alignment marked inexact (S5's residue), or past the
    proof's end. The loop STOPS for that example rather than re-masking the whole proof, because
    "re-mask everything" is the edit C3 claims not to make, and making it on the cases where the
    position is least trustworthy is the worst possible place to make it.
  * **`stalled`** — a round re-masked a span and got the same tokens back, bitwise. That is
    `yu2026revise`'s preservation bias arriving inside the loop, and continuing would burn the
    remaining rounds re-deriving a fixed point. The example stops and the reason is recorded, so a
    flat repair curve at S15 can be attributed rather than merely observed.
  * **`rounds-exhausted`** — the budget ran out. `repair_rounds_max = 4`.

WHAT §6 ASKS FOR AND THIS CANNOT DO
───────────────────────────────────
§6 says the re-denoising is "conditioned on the surviving proof **and the error message**". The
architecture S9 built has no channel for an error message: `Scmd.encode` takes `target` and
`premise`, and `decode` takes the noisy proof. There is nowhere to put it. So this loop conditions
on the surviving proof only, and the divergence is recorded in `reports/gaps/S10.json` rather than
papered over — adding a channel is a §5 amendment and a parameter-count change, which is not a
decision an S10 implementation gets to take on its own.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

import torch
from torch import Tensor

from scmd.common.schemas import MASK_ID
from scmd.model.noise import Span
from scmd.model.sample import ConfidenceSampler, SampleError

#: §6's `r = 4`, pre-registered as `[S10.thresholds].repair_rounds_max`. Not a default anyone should
#: raise casually: `first2023baldur` bounds what repair can do at all, and rounds are full sampler
#: passes.
DEFAULT_ROUNDS: int = 4


class RepairError(ValueError):
    """A repair request that cannot be honoured — mismatched shapes, or a span outside the block."""


@dataclass(frozen=True)
class Verdict:
    """What an injected `verify_fn` returns. The whole Lean-facing surface of M3, and it has no Lean
    in it.

    `error_pos` is a TOKEN index into the `Ly` proof block, or `None` when the verifier failed
    without localising (an axiom violation, a timeout, an admissibility rejection with no position).
    `None` is not an error condition — it is the honest answer for a whole class of real failures,
    and it produces the `no-error-position` stop rather than a guess.
    """

    ok: bool
    error_pos: int | None = None
    message: str = ""


class VerifyFn(Protocol):
    """`verify_fn(proof, example=b) -> Verdict`. Injected; M3 never constructs one.

    `proof` is a 1-D `(Ly,)` tensor of ids over `[0, V+K)`, i.e. with pointer ids still unresolved —
    turning `V + k` back into a premise NAME needs the slot table, which belongs to the caller
    (`render_proof(ids, base_names, …)` already takes the name list as a parameter).
    """

    def __call__(self, proof: Tensor, *, example: int) -> Verdict: ...


# ══ the lookup ═══════════════════════════════════════════════════════════════════════════════════
def enclosing_span(spans: Sequence[Span], pos: int) -> Span | None:
    """The INNERMOST span containing `pos`, or `None`. `scmd.lean.tactics.enclosing_span`'s rule.

    `max(hits, key=(depth, -n_tokens))`: deepest first, and among equal depths the smallest. The
    depth term matters because a combinator (`·`, `<;>`, `first | … | …`) reports a span that
    strictly contains its children's, and re-masking the parent throws away siblings that verified —
    "a larger edit than the error justifies, and C3's whole claim is about locality".
    """
    hits = [s for s in spans if s.contains(pos)]
    if not hits:
        return None
    return max(hits, key=lambda s: (s.depth, -s.n_tokens))


def remask(y: Tensor, span: Span, *, mask_id: int = MASK_ID) -> Tensor:
    """`y` with `[span.start, span.end)` set to `<mask>` and every other position bitwise unchanged.

    Out of place. An in-place write would make "all else bitwise unchanged" untestable — the
    comparison would be against a tensor that had already been modified — and `repair_locality_exact`
    is checked by comparing the two, not by trusting this function.
    """
    if y.dim() != 1:
        raise RepairError(f"remask takes one example's (Ly,) proof, got {tuple(y.shape)}")
    ly = int(y.shape[0])
    if span.start >= ly:
        raise RepairError(f"span [{span.start}, {span.end}) starts past the {ly}-token proof block")
    out = y.clone()
    out[span.start:min(span.end, ly)] = mask_id
    return out


# ══ the loop ═════════════════════════════════════════════════════════════════════════════════════
@dataclass
class RepairRecord:
    """One example's repair history. Everything `[S10]` gates and everything S15 will want.

    `locality_ok` is per ROUND and is `all()`-ed into the gate: a single round that changed a token
    outside its re-masked span makes the example's locality false, whatever the other rounds did.
    """

    example: int
    verified: bool
    rounds: int = 0
    reason: str = ""
    spans: list[tuple[int, int]] = field(default_factory=list)
    locality_ok: list[bool] = field(default_factory=list)
    changed_outside: int = 0
    messages: list[str] = field(default_factory=list)

    @property
    def local(self) -> bool:
        return all(self.locality_ok)


@dataclass
class RepairResult:
    """The batch's outcome, plus the two gated numbers.

    `locality_exact` is a fraction of ROUNDS, not of examples: an example that needed no repair
    contributes no round and must not count as a success, or a batch that verified first time would
    report `repair_locality_exact = 1.0` having re-masked nothing at all.
    """

    y: Tensor
    records: list[RepairRecord]

    @property
    def n_rounds(self) -> int:
        return sum(len(r.locality_ok) for r in self.records)

    @property
    def locality_exact(self) -> float:
        rounds = [ok for r in self.records for ok in r.locality_ok]
        return (sum(rounds) / len(rounds)) if rounds else 1.0

    @property
    def max_rounds(self) -> int:
        return max((r.rounds for r in self.records), default=0)

    @property
    def verified_frac(self) -> float:
        return (sum(r.verified for r in self.records) / len(self.records)) if self.records else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {"locality_exact": self.locality_exact, "max_rounds": self.max_rounds,
                "n_rounds": self.n_rounds, "verified_frac": self.verified_frac,
                "reasons": sorted({r.reason for r in self.records if r.reason})}


class RepairLoop:
    """§6's verifier-guided local repair. One model, one sampler, an injected verifier, four rounds.

    The sampler is injected too, and it is the SAME `ConfidenceSampler` sampling used to produce the
    candidate: "This is the same forward process, not an extra corrector model". A repair-specific
    sampler would be a second inference procedure, which is a weaker version of the thing C3 says it
    does not need.

    Examples are repaired together but tracked separately: one example's `no-enclosing-span` stop
    must not end another's rounds, and a batch-level round counter would make `repair_rounds_max`
    a statement about the batch rather than about a proof.
    """

    def __init__(self, sampler: ConfidenceSampler | None = None, *,
                 rounds: int = DEFAULT_ROUNDS, mask_id: int = MASK_ID) -> None:
        if rounds < 0:
            raise RepairError(f"rounds must be >= 0, got {rounds}")
        self.sampler = sampler or ConfidenceSampler()
        self.rounds = int(rounds)
        self.mask_id = int(mask_id)
        self.last_sampled: Any = None

    def run(self, model: Any, batch: Mapping[str, Any], y: Tensor,
            spans: Sequence[Sequence[Span]], verify_fn: VerifyFn,
            **sample_kwargs: Any) -> RepairResult:
        """Repair `y` in place of nothing: returns a new tensor and never edits the candidate.

        `sample_kwargs` (X-073) pass through to every round's `sampler.sample` call — the
        `generator` a draw shares across its batches, a view decoder's `grammar` — and are empty
        by default, which is the call this loop always made.

        The round structure is verify -> localise -> re-mask -> re-denoise, and the loop exits as
        soon as every example verifies. At most `self.rounds` re-denoisings happen per example, so
        at most `rounds + 1` verifications — the last verify is what turns "the budget ran out" into
        a verdict rather than an assumption.
        """
        if y.dim() != 2:
            raise RepairError(f"y must be (B, Ly), got {tuple(y.shape)}")
        b = int(y.shape[0])
        if len(spans) != b:
            raise RepairError(f"{len(spans)} span lists for {b} examples")
        if bool((y == self.mask_id).any()):
            raise RepairError(
                "the candidate still contains `<mask>`. Repair starts from a COMPLETE proof — a "
                "masked position is an unfinished sample, and re-masking a span of it would mix two "
                "different reverse trajectories into one.")

        cur = y.clone()
        records = [RepairRecord(example=i, verified=False) for i in range(b)]
        active = list(range(b))
        for _ in range(self.rounds + 1):
            still: list[int] = []
            targets: dict[int, Span] = {}
            for i in active:
                v = verify_fn(cur[i], example=i)
                if v.message:
                    records[i].messages.append(v.message)
                if v.ok:
                    records[i].verified = True
                    records[i].reason = records[i].reason or "verified"
                    continue
                if v.error_pos is None:
                    records[i].reason = "no-error-position"
                    continue
                span = enclosing_span(spans[i], int(v.error_pos))
                if span is None:
                    # Documented degradation, not a fallback. Re-masking the whole proof here would
                    # be the non-local edit C3 claims not to make, taken exactly where the error
                    # position is least trustworthy.
                    records[i].reason = "no-enclosing-span"
                    continue
                targets[i] = span
                still.append(i)
            if not still:
                break
            if all(records[i].rounds >= self.rounds for i in still):
                for i in still:
                    records[i].reason = "rounds-exhausted"
                break
            cur, stalled = self._round(model, batch, cur, targets, records, **sample_kwargs)
            active = [i for i in still if i not in stalled]
            if not active:
                break
        for r in records:
            if not r.reason:
                r.reason = "rounds-exhausted"
        return RepairResult(y=cur, records=records)

    def _round(self, model: Any, batch: Mapping[str, Any], cur: Tensor,
               targets: Mapping[int, Span], records: list[RepairRecord],
               **sample_kwargs: Any) -> tuple[Tensor, set[int]]:
        """Re-mask each target's span, re-denoise, and check locality bitwise. Returns the new `y`
        and the set of examples that stalled.

        The whole batch is re-denoised because the sampler is batched, and the examples with no
        target are protected by carry-over: every one of their positions is already resolved, so
        `carry_over_unmask` collapses each onto its observed id and the sampler returns them
        unchanged. That is not an assumption — `locality_ok` compares the untouched examples too,
        which is why a `-inf` bug in carry-over would show up here as a locality failure rather than
        as a silent edit somewhere else in the batch.
        """
        y_masked = cur.clone()
        for i, span in targets.items():
            y_masked[i] = remask(cur[i], span, mask_id=self.mask_id)
        out = self.sampler.sample(model, batch, y_init=y_masked, **sample_kwargs)
        #: the round's `Sampled`, kept so a caller can price the round (`decoded_rows`,
        #: `steps_taken`) against a matched-compute control (`scmd.eval.v5e_repair`).
        self.last_sampled = out
        new = out.y
        stalled: set[int] = set()
        for i in range(int(cur.shape[0])):
            span = targets.get(i)
            changed = new[i] != cur[i]
            if span is None:
                outside = int(changed.sum())
            else:
                keep = torch.ones_like(changed)
                keep[span.start:min(span.end, int(cur.shape[1]))] = False
                outside = int((changed & keep).sum())
                records[i].rounds += 1
                records[i].spans.append((span.start, span.end))
                records[i].locality_ok.append(outside == 0)
                records[i].changed_outside += outside
                if not bool(changed.any()):
                    # The span came back identical: `yu2026revise`'s preservation bias inside the
                    # loop. Continuing would spend the remaining rounds re-deriving a fixed point.
                    records[i].reason = "stalled"
                    stalled.add(i)
            if span is None and outside:
                raise SampleError(
                    f"example {i} was re-denoised without being re-masked and {outside} of its "
                    "positions changed. Carry-over unmasking is supposed to make that impossible "
                    "(`heads.carry_over_unmask`); a resolved position that moves is §6's absorbing "
                    "reverse process not holding, and every locality claim rests on it.")
        return new, stalled


def spans_from_pairs(rows: Sequence[Sequence[tuple[int, int]]]) -> list[list[Span]]:
    """`[[(s, e), …], …] -> [[Span, …], …]`, the adapter a collated batch needs. See
    `scmd.model.objective.batch_spans`, which is the same conversion on the training side."""
    return [[Span(int(a), int(c)) for a, c in row] for row in rows]


__all__ = ["DEFAULT_ROUNDS", "RepairError", "RepairLoop", "RepairRecord", "RepairResult",
           "Verdict", "VerifyFn", "enclosing_span", "remask", "spans_from_pairs"]
