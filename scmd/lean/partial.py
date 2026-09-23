"""THE DOOM PREDICATE — when a Lean error on a PARTIAL denoising state bounds every completion.

Pre-registered at `tests/fixtures/doom_predicate_prereg.json`, written before this module existed.
Where that file and this one disagree, the fixture is the rule and this is the bug.

WHY ANY OF THIS CAN BE SOUND
────────────────────────────
The reverse process is ABSORBING: `take ⊆ masked`, so a resolved position is never rewritten. The
completion set of a frame is therefore

    C(frame) = { y' : y'[i] = y[i] at every RESOLVED position i }

and "doomed" means `∀ y' ∈ C(frame): ¬verified(y')`. That is not decidable here, so this module
asserts a SUFFICIENT condition and marks every row where it declines to assert anything.

`feedback_valid` IS THE HONEST HALF, AND IT IS WHY THE LABEL IS USABLE
──────────────────────────────────────────────────────────────────────
Under `sorry` substitution an error to the RIGHT of a hole is not evidence of doom, and the reason
is worse than "the goal state changes": in tactic mode a `sorry` CLOSES the current goal, so every
tactic after it runs on the NEXT goal. A sorry-substituted block is not a weakened completion — it
is a structurally different tactic script. Those rows are kept because they are the richest
advisory signal available, and they carry `feedback_valid = False` so no consumer can read them as
claims.

`doomed = False` NEVER MEANS "THIS WILL COMPLETE". A partial state that elaborates cleanly still
has a masked tail that can resolve to anything. There is no sound ALIVE label and this module does
not pretend to one.

THE THREE FAMILIES
──────────────────
  A  elaboration error strictly left of the first hole, in TACTIC mode, with ≥1 hole reported.
     Tactic elaboration is left-to-right, so a tactic before the first hole runs on a goal state
     fixed by the prefix. The "≥1 hole reported" conjunct excludes a parse failure whose reported
     elaboration error is a recovery artifact. TERM mode is excluded on purpose: term elaboration
     is bidirectional, so `f x sorry` can report at `x` because the hole's metavariable left the
     unifier under-determined — an error caused BY the hole and sitting left of it.
  B  parse error strictly left of the first hole. Sound in both modes: the parser is deterministic,
     consumed only the prefix, and never reached the hole, so the substitution cannot be the cause.
  C  the PREFIX is inadmissible. A library name written in a resolved position is written in every
     completion, and `verified = admissible ∧ correct ∧ axioms_ok`. Costs no REPL at all.

"STRICTLY LEFT OF THE FIRST HOLE" MEANS LEFT OF `prefix_end`, NOT OF `first_hole_char`. The
renderer injects a separator space in front of each hole so it does not fuse with its neighbour,
and that character is in no completion. `scmd.tok.render.PartialRender` carries both offsets for
exactly this reason.

WHAT THIS MODULE DOES NOT IMPORT
────────────────────────────────
`scmd.tok`. The predicate reads integers — `prefix_end`, `first_hole_char`, `n_holes_injected` —
and the caller that owns both halves composes them, the same way `scmd.rl.reward` refuses to own a
render. That keeps M1 free of a tokenizer dependency and keeps this testable with no artifact.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Final, Sequence

from scmd.lean.ambient import NameUniverse
from scmd.lean.verify import Target, Verdict, admissibility, verify

#: `doom_reason` values. `none` is not a family — it is the absence of one.
#:
#: `PARSE_BEFORE_HOLE` IS WITHDRAWN (amendment 1) and is kept only so old rows still decode. It is
#: never produced. See `_amendment_1` in `tests/fixtures/doom_predicate_prereg.json`.
PARSE_BEFORE_HOLE: Final[str] = "parse-before-hole"
ELAB_IN_RESOLVED_TACTIC: Final[str] = "elab-in-resolved-tactic"
#: The pre-amendment spelling of the family above. Never produced; retained for old rows.
ELAB_BEFORE_HOLE: Final[str] = "elab-before-hole"
INADMISSIBLE_PREFIX: Final[str] = "inadmissible-prefix"
NO_REASON: Final[str] = "none"

#: `error_kind` values, derived from POSITION AND REPLY SHAPE and never from message prose.
#: Lean's message text changes between toolchains; a prose matcher would silently re-classify every
#: row the next time the pin moves, and nothing would fail.
KIND_PARSE: Final[str] = "parse"
KIND_ELAB: Final[str] = "elab"
KIND_NONE: Final[str] = "none"


@dataclass(frozen=True)
class PartialLabel:
    """What a partial-state check concluded, and how much of it is a claim."""

    #: Asserted only when `feedback_valid`. Never means "will complete" when False.
    doomed: bool
    #: A sound family fired. False marks a row that is informative but claims nothing.
    feedback_valid: bool
    doom_reason: str
    error_kind: str
    #: Proof-relative offset of the first placeable error, or `None`.
    first_error_char: int | None
    #: Holes the renderer injected, against holes the elaborator reported. Fewer reported means
    #: either a parse failure or a term `sorry` the REPL dropped — see `needs_truncation_fallback`.
    n_holes_injected: int
    n_holes_reported: int
    #: Names in the PREFIX that are outside `BASE ∪ ambient`. The evidence behind family C.
    outside_base_prefix: tuple[str, ...] = ()

    @property
    def needs_truncation_fallback(self) -> bool:
        """The elaborator did not reach every hole, so re-render truncated at the first one.

        Not a failure: it is the signal the pre-registration names for routing a frame to the
        cheaper, strictly-sound rendering. The RATE is itself worth reporting.
        """
        return self.n_holes_injected > 0 and self.n_holes_reported < self.n_holes_injected

    def as_dict(self) -> dict[str, Any]:
        return {"doomed": self.doomed, "feedback_valid": self.feedback_valid,
                "doom_reason": self.doom_reason, "error_kind": self.error_kind,
                "first_error_char": self.first_error_char,
                "n_holes_injected": self.n_holes_injected,
                "n_holes_reported": self.n_holes_reported,
                "needs_truncation_fallback": self.needs_truncation_fallback,
                "outside_base_prefix": list(self.outside_base_prefix)}


def enclosing_resolved_tactic(verdict: Verdict, prefix_end: int) -> tuple[int, int] | None:
    """A tactic that CONTAINS the first error and whose own text ends before the first hole.

    THIS REPLACES "the error is left of the hole", WHICH IS UNSOUND AND WAS MEASURED TO BE. Lean
    reports an error at the START of the construct that failed, and that construct can extend into
    or past a hole. The control caught three shapes of it on GOLD proofs, every one of which has a
    verifying completion:

        `by\n  simp [in` + hole      error at 11, hole at 13 — the bracket list closes after
                                     the hole, so the parse failure is the substitution's
        `by\n  obtain rfl` + hole    error at 5 — `obtain`'s pattern continues into the hole
        `by\n  … induction hx using closure` + hole
                                     error at 17 — the `using` clause runs into the hole

    A PREFIX OF A VALID LEAN PROOF IS USUALLY NOT ITSELF A VALID LEAN PROOF, which is the general
    statement of the same fact and the reason the positional rule could never have worked alone.

    What IS sound: if a tactic's whole text is resolved, then (a) its text is identical in every
    completion, and (b) every tactic before it is also resolved, so the goal it runs on is fixed by
    the prefix. An error inside such a tactic is therefore a property of the completion set.

    Nesting is not a problem: the REPL returns containers and children both, and ANY enclosing span
    that is fully resolved is enough — the argument above holds for whichever one it is.
    """
    first = verdict.first_error_char
    if first is None:
        return None
    enclosing = [(lo, hi) for lo, hi in verdict.tactic_char_spans if lo <= first < hi]
    if not enclosing:
        return None
    # EVERY enclosing span must end before the hole, not merely SOME. The REPL reports containers
    # as well as children, and a container can RECOVER from its child's failure: inside
    # `first | rfl | <HOLE>` the `rfl` span ends early and fails, while the `first` span reaches
    # into the hole and may well succeed once it is filled. Taking `any` would call that doom.
    # Requiring all of them is the same argument applied to the outermost tactic whose text is
    # still fully committed.
    if max(hi for _, hi in enclosing) > prefix_end:
        return None
    return max(enclosing, key=lambda s: s[1] - s[0])


def error_kind(verdict: Verdict, n_holes_injected: int) -> str:
    """`parse` / `elab` / `none`, from the reply's SHAPE.

    The discriminator: a parse failure never reaches the holes, so it reports none of them however
    many were injected. An elaboration failure reports them. This is toolchain-stable in a way that
    matching `"unexpected token"` is not.
    """
    if verdict.n_errors == 0:
        return KIND_NONE
    # NOTHING ELABORATED, rather than NO HOLE WAS REPORTED — and the difference was measured.
    # `by rfl <HOLE>` on a goal `rfl` cannot close reports zero holes, because the failing tactic
    # aborts the block before the `sorry` is reached. Reading that as a parse failure threw away
    # the STRONGEST doom evidence there is: a fully-committed tactic that definitively failed.
    # A real parse failure produces no tactic spans AND no holes; either one means Lean got in.
    if not verdict.tactic_char_spans and not verdict.holes:
        return KIND_PARSE
    return KIND_ELAB


def prefix_admissibility(prefix: str, target: Target, base: Sequence[str],
                         universe: NameUniverse) -> tuple[bool, tuple[str, ...]]:
    """Family C. `scmd.lean.verify.admissibility` over the PREFIX rather than the whole render.

    Over the prefix and not the source, and the difference is the soundness. `admissibility` has
    two known leaks — a completion could comment the citation out with a masked `--` or `/-`, or
    turn `foo` into `x.foo` — and BOTH need text to the left of the atom. No hole exists left of
    the prefix by construction, so neither is reachable there.

    Costs no REPL, no worker and no timeout. Run it first: every row it decides is a free sound
    label, and it decides them in microseconds.
    """
    return admissibility(prefix, target, base, universe)


def classify(verdict: Verdict, *, prefix_end: int, n_holes_injected: int, tactic_mode: bool,
             prefix_outside_base: Sequence[str] = ()) -> PartialLabel:
    """The predicate. Pure, and the only place the three families are written down as code.

    `prefix_end` — NOT `first_hole_char` — is the boundary, because the renderer's injected
    separator space sits between them and belongs to no completion.

    `prefix_outside_base` is passed in rather than computed, so that a caller which has already run
    `prefix_admissibility` does not pay for it twice and so that this function stays pure.
    """
    kind = error_kind(verdict, n_holes_injected)
    first = verdict.first_error_char
    enclosing = enclosing_resolved_tactic(verdict, prefix_end)

    reason = NO_REASON
    if prefix_outside_base:
        reason = INADMISSIBLE_PREFIX
    elif enclosing is not None and kind == KIND_ELAB and tactic_mode:
        # No `verdict.holes` conjunct. The pre-registration required one to exclude parse-recovery
        # artifacts, and amendment 1's span requirement already excludes them strictly better — a
        # parse failure produces no spans, so `enclosing is not None` subsumes it. Keeping the
        # conjunct would have refused every frame whose failing tactic ABORTED the block before the
        # hole, which is the clearest doom the instrument can see. Amendment 3.
        reason = ELAB_IN_RESOLVED_TACTIC
    # There is deliberately NO parse branch. Amendment 1 withdrew it: a parse failure produces no
    # tactic spans at all, so nothing about it can be localised to a hole-independent region.

    doomed = reason != NO_REASON
    return PartialLabel(
        doomed=doomed,
        # A claim is made exactly when a family fired. A clean elaboration is NOT an alive label
        # (the tail is still masked), so it is not valid evidence either — see the module docstring.
        feedback_valid=doomed,
        doom_reason=reason,
        error_kind=kind,
        first_error_char=first,
        n_holes_injected=n_holes_injected,
        n_holes_reported=len(verdict.holes),
        outside_base_prefix=tuple(prefix_outside_base),
    )


#: A partial state that needs longer than this is not a useful label, and the tail is expensive.
#:
#: `scmd.lean.repl.DEFAULT_CMD_TIMEOUT_S` is 300. Over the 217,600 committed verdicts the wedge rate
#: is 0.0156%, which at a million checks projects ~156 wedges — 13 hours of worker time at 300 s
#: each, ~18% of the whole budget, for rows that carry no information. 60 s collapses that to ~20
#: minutes. It does NOT substitute for `--worker-rss-gb`: the 40 GB / 45 s runaway at
#: `scmd.lean.pool` is caught by memory, not by time, and a timeout was never able to catch it.
PARTIAL_TIMEOUT_S: Final[int] = 60


def verify_partial(source: str, prefix: str, target: Target, base: Sequence[str], *,
                   session: Any, cache: Any, universe: NameUniverse,
                   prefix_end: int, n_holes_injected: int, tactic_mode: bool,
                   timeout_s: int = PARTIAL_TIMEOUT_S) -> tuple[Verdict, PartialLabel]:
    """One partial frame -> its verdict and its label. The composition, in one place.

    `source` and `prefix` come from `scmd.tok.render.render_partial`; this module does not import
    it, so the caller owns the render (see the module docstring).

    `skip_stage1=True` IS LOAD-BEARING AND IS NOT AN OPTIMISATION. A stage-1 rejection returns
    without touching the REPL, which means no diagnostics, no goal states and no holes — exactly
    the payload this campaign exists to collect. Family C is run here instead, over the PREFIX,
    where it is sound; letting stage 1 reject on the whole rendered source would both lose the Lean
    feedback and read admissibility over text containing our own injected `sorry`.

    `check_axioms=False`: a frame with a hole is never `correct ∧ not n_sorries`, so the axioms
    round trip is unreachable. Stating it costs nothing and stops a later reader wondering.
    """
    ok, outside = prefix_admissibility(prefix, target, base, universe)
    verdict = verify(source, target, base, session=session, cache=cache, universe=universe,
                     timeout_s=timeout_s, skip_stage1=True, check_axioms=False)
    label = classify(verdict, prefix_end=prefix_end, n_holes_injected=n_holes_injected,
                     tactic_mode=tactic_mode, prefix_outside_base=() if ok else outside)
    return verdict, label
