"""The four §9 ablations, as dataset wrappers. No model code is ever ablation-aware.

That is the whole design: §9's arms differ in the DATA they see and in nothing else, so a wrapper
around an example is the only place an ablation exists. If a model had a `deps_removed` flag, the
two arms would differ in the model as well and the comparison would measure both changes at once.

`DepsRemoved` DEFAULTS OFF AND IS REACHABLE ONLY BY EXPLICIT ARGUMENT
────────────────────────────────────────────────────────────────────
It is the R1 control: strip BASE entirely, and if pass@1 barely moves, the model is reciting
mathlib and the headline number means nothing. S17 evaluates it BEFORE the comparison for exactly
that reason. It is also the one ablation that silently destroys a training run if it is on by
accident — a model trained with no premises learns to ignore the encoder — so `gates.toml`'s S6
`do_not_proceed_if` includes "the deps-removed builder is reachable by default", and
`test_deps_removed_is_not_reachable_without_asking` is what enforces it.
"""

from __future__ import annotations

from collections import Counter

from dataclasses import dataclass, field, replace
from typing import Any, Final, Sequence

from scmd.common.rng import derive
from scmd.data.shard import Example

#: §9's four, in the order the report tables them.
ABLATIONS: Final[tuple[str, ...]] = ("deps_removed", "base_shuffled", "opaque_names", "gold_only")

#: AN ABLATION MAY ALSO NEED AN ARITY, AND `apply` CANNOT EXPRESS ONE. `apply` rewrites an example;
#: the number of BASE slots is decided later, by `assemble`'s `K ~ U{8,16,32,64}` draw. An arm whose
#: definition is "no distractors" is therefore not expressible as a wrapper at all — which is how
#: `gold_only` shipped as an identity and stayed one. An ablation that needs a fixed arity defines
#: `k_override(ex) -> int | None`; `ScmdDataset.__getitem__` passes the result through to
#: `assemble(k=...)`, and `None` means "draw as usual", which is what the other three want.


class AblationError(ValueError):
    """An ablation was asked for in a way that would produce a misleading example."""


@dataclass(frozen=True)
class DepsRemoved:
    """R1: BASE emptied. Every pointer label becomes unusable, so the proof must be re-labelled.

    A pointer id `V + j` with no slot `j` is not a harder example — it is an example whose label
    alphabet does not exist, and `render_proof` raises on it (S4). So the premise's TEXT goes back
    into the proof: the model is asked to emit the name it can no longer point at. That keeps the
    two arms comparable — same target, same proof — with the only difference being whether BASE
    carries the premises.

    AND THE REWRITE COSTS THE SPANS (S25): expanding a pointer into premise-text tokens shifts
    every later position, so the shard's tactic spans no longer index this proof and are dropped
    (`spans=()`), never remapped — an R1 arm trains token-wise whatever `p_tac` says. A §9
    comparability fact the maintainer ratifies at the S25 report, recorded here because the
    docstring is where the arm's definition lives.
    """

    #: Not a default. Constructing this type is the explicit act `gates.toml` requires.
    acknowledged: bool = False
    #: The TARGET budget. A target-pointer shard (corpus_v5c) expands each target pointer back into
    #: its name's tokens, which can take a target past `Lt` — and `collate` truncates a row to the
    #: budget WITHOUT a word (`scmd.data.dataset.collate`). So an over-budget target is COUNTED here
    #: (`truncations["target_over_lt"]`), never passed on in silence. 0 = unchecked (no budget given).
    lt: int = 0
    truncations: Counter = field(default_factory=Counter, compare=False)

    def __post_init__(self) -> None:
        if not self.acknowledged:
            raise AblationError(
                "DepsRemoved(acknowledged=True) is required. This is the R1 control and a training "
                "run that enables it by accident learns to ignore the encoder — `gates.toml`'s S6 "
                "`do_not_proceed_if` names it. Ask for it in words.")

    def apply(self, ex: Example, *, tokenizer: Any, vocab_size: int) -> Example:
        if not ex.deps:
            return ex

        def expand(ids: Any) -> list[int]:
            out: list[int] = []
            for i in ids:
                if i < vocab_size:
                    out.append(i)
                else:
                    out.extend(tokenizer.encode_codec(ex.deps[i - vocab_size]))
            return out

        # The target is expanded too: with BASE emptied, a target pointer would point into nothing.
        target = expand(ex.target)
        if self.lt and len(target) > self.lt:
            self.truncations["target_over_lt"] += 1
        return replace(ex, proof=expand(ex.proof), target=target, premises=[], deps=[], spans=())


@dataclass(frozen=True)
class BaseShuffled:
    """R4(4): the slot order permuted. A correct model's output is byte-identical.

    §5.1's permutation invariance is a claim about the ARCHITECTURE, and this is the data-side test
    of it: same premises, different order, and the rendered proof must not change. Labels are
    dep-indexed (`scmd.data.shard`), so a permutation is a relabelling of `deps` and the proof array
    is rewritten to match — which is precisely why dep-indexed labels were chosen.
    """

    seed: int = 0

    def apply(self, ex: Example, *, vocab_size: int, **_: Any) -> Example:
        import numpy as np
        if len(ex.deps) < 2:
            return ex
        rng = np.random.default_rng(derive(self.seed, "base_shuffled", ex.decl))
        perm = list(rng.permutation(len(ex.deps)))
        where = {int(old): new for new, old in enumerate(perm)}
        proof = [(vocab_size + where[i - vocab_size]) if i >= vocab_size else i for i in ex.proof]
        # A target-pointer shard's target is relabelled by the SAME permutation (corpus_v5c):
        # otherwise the statement and BASE would disagree and "byte-identical output" would be a
        # test of nothing. Inert on a target with no id >= V.
        target = [(vocab_size + where[i - vocab_size]) if i >= vocab_size else i
                  for i in ex.target]
        return replace(ex, deps=[ex.deps[i] for i in perm],
                       premises=[ex.premises[i] for i in perm], proof=proof, target=target)


@dataclass(frozen=True)
class OpaqueNames:
    """R4(4): premise names replaced by opaque ids, types kept.

    §9 predicts a drop of at most 25%: if the model is reading TYPES it should mostly survive, and
    if it is pattern-matching on `add_comm` it should collapse. Applied to the rendered premise
    tokens, so it needs the tokenizer — and to the proof only through the pointers, which is free
    because a pointer names nothing.
    """

    seed: int = 0

    def apply(self, ex: Example, *, tokenizer: Any, vocab_size: int) -> Example:
        if not ex.deps:
            return ex
        prem = []
        for j, (dep, toks) in enumerate(zip(ex.deps, ex.premises)):
            body = tokenizer.decode_codec(list(toks))
            cut = body.find(" : ")
            tail = body[cut:] if cut >= 0 else body
            prem.append(tokenizer.encode_codec(f"P{j}{tail}"))
        return replace(ex, premises=prem, deps=[f"P{j}" for j in range(len(ex.deps))])


@dataclass(frozen=True)
class GoldOnly:
    """The ceiling: BASE is exactly the gold dependency set, no distractors.

    ITS `apply` IS THE IDENTITY AND THAT IS CORRECT; IT IS NOT THE WHOLE ARM. An ablation is a
    wrapper around an EXAMPLE, and at that layer this arm really is "change nothing" — the shard
    example already carries exactly the gold premises. Distractors arrive later, at ASSEMBLY, where
    `assemble` draws `K ~ U{8,16,32,64}` and fills `K - |deps|` slots from the pools. So the wrapper
    alone leaves the arm indistinguishable from the control, and `scmd/eval/gate.py` says so in
    prose: "`gold_only` is the identity at this layer by construction … four is the expected count
    and five would mean something else moved."

    WHAT WAS MISSING IS `k`, AND WITHOUT IT §9's CEILING ARM HAS NEVER BEEN DRAWN. `assemble`
    already takes one — "`k` overrides the draw, for the ablations that hold arity fixed" — and
    `ScmdDataset.__getitem__` did not pass it, so every `gold_only` run this project has made drew
    the same distractor slate as its control and measured nothing. `k_override` is how an ablation
    asks for the arity it needs, and `k = |deps|` is what makes BASE exactly the gold set.

    A ZERO-GOLD ROW WOULD ASK FOR `k = 0`, which `assemble` cannot build — there is no such thing as
    a BASE with no slots, and 31.50% of corpus_v2's rows have no gold deps at all. Those rows return
    `None`, i.e. "draw as usual": a row with nothing to select among is not a selection ceiling, and
    silently giving it an empty BASE would make this arm a `deps_removed` arm on a third of the
    corpus. The count is reported by the caller rather than hidden here.
    """

    def apply(self, ex: Example, **_: Any) -> Example:
        return ex

    def k_override(self, ex: Example) -> int | None:
        """`|deps|`, or `None` for a row with no gold — see the class docstring."""
        n = len(ex.deps)
        return n or None


@dataclass(frozen=True)
class FixedK:
    """BASE pinned to exactly `k` slots. NOT A §9 ARM, and deliberately outside `ABLATIONS`.

    §9 has five arms and `scmd.common.schemas.ABLATIONS` is what `metrics.EvalKey` validates
    against, so a sixth name here would be a sixth scoreboard column. This is a DIAGNOSTIC: it
    exists to turn `gold_only` from a single point into a dose-response curve.

    WHY THAT CURVE IS THE NEXT QUESTION. [S38] measured `gold_only` at nearly double the headline
    arm's proving rate on the held-out complement (0.139515 against 0.070459 on the paired 446,
    McNemar p = 2.1e-07) — so removing distractors helps, a lot. But the WL-channel campaign
    measured the opposite sign for a different selection intervention: arms with up to +83.6%
    held-out pointer MRR proved FEWER theorems, `cdepth-dual` at 0.017006 against the control's
    0.054000. Both are "selection" and they disagree.

    The reconciliation this class tests is that they are not the same intervention. `gold_only`
    DELETES the distractors; a better-ranking channel leaves them in the slate and asks the model to
    rank them. If proving degrades with the NUMBER of distractors rather than with the difficulty of
    ranking them, better ranking cannot reach the bottleneck and the marker arm is answered before
    it is built. Sweeping `k` over `K_CHOICES` is what distinguishes the two, and it costs sampling
    rather than training.

    `k` IS A FLOOR AND NOT A CEILING, because `assemble` refuses to truncate a gold set: a target
    with more gold premises than `k` allows has `k` raised to the smallest `K_CHOICES` member that
    fits, since §3's sufficiency guarantee is the one promise the task makes. So the realised arity
    is `max(k, smallest choice >= |deps|)` and the campaign reports it rather than assuming `k`.
    """

    k: int

    def __post_init__(self) -> None:
        if self.k < 1:
            raise AblationError(f"FixedK(k={self.k}): k must be >= 1; an empty BASE is "
                                "`deps_removed`, which is a §9 arm and needs its acknowledgement.")

    def apply(self, ex: Example, **_: Any) -> Example:
        return ex

    def k_override(self, ex: Example) -> int | None:
        return int(self.k)


def make(name: str, *, seed: int = 0, acknowledged: bool = False) -> Any:
    """Build an ablation by name. `deps_removed` still needs the acknowledgement."""
    if name not in ABLATIONS:
        raise AblationError(f"unknown ablation {name!r}; known: {ABLATIONS}")
    if name == "deps_removed":
        return DepsRemoved(acknowledged=acknowledged)
    return {"base_shuffled": BaseShuffled(seed=seed), "opaque_names": OpaqueNames(seed=seed),
            "gold_only": GoldOnly()}[name]
