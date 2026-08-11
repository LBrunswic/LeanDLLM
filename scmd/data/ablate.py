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

from dataclasses import dataclass, replace
from typing import Any, Final, Sequence

from scmd.common.rng import derive
from scmd.data.shard import Example

#: §9's four, in the order the report tables them.
ABLATIONS: Final[tuple[str, ...]] = ("deps_removed", "base_shuffled", "opaque_names", "gold_only")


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

    def __post_init__(self) -> None:
        if not self.acknowledged:
            raise AblationError(
                "DepsRemoved(acknowledged=True) is required. This is the R1 control and a training "
                "run that enables it by accident learns to ignore the encoder — `gates.toml`'s S6 "
                "`do_not_proceed_if` names it. Ask for it in words.")

    def apply(self, ex: Example, *, tokenizer: Any, vocab_size: int) -> Example:
        if not ex.deps:
            return ex
        out: list[int] = []
        run: list[int] = []
        for i in ex.proof:
            if i < vocab_size:
                run.append(i)
                continue
            if run:
                out.extend(run)
                run = []
            out.extend(tokenizer.encode_codec(ex.deps[i - vocab_size]))
        out.extend(run)
        return replace(ex, proof=out, premises=[], deps=[], spans=())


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
        return replace(ex, deps=[ex.deps[i] for i in perm],
                       premises=[ex.premises[i] for i in perm], proof=proof)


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

    At S6 this is what the builder already emits — distractors arrive at S8 — so it is the identity
    here and it exists anyway, because S15 runs the five arms through one code path and an arm that
    is "just don't do the other thing" is an arm nobody can point at in a manifest.
    """

    def apply(self, ex: Example, **_: Any) -> Example:
        return ex


def make(name: str, *, seed: int = 0, acknowledged: bool = False) -> Any:
    """Build an ablation by name. `deps_removed` still needs the acknowledgement."""
    if name not in ABLATIONS:
        raise AblationError(f"unknown ablation {name!r}; known: {ABLATIONS}")
    if name == "deps_removed":
        return DepsRemoved(acknowledged=acknowledged)
    return {"base_shuffled": BaseShuffled(seed=seed), "opaque_names": OpaqueNames(seed=seed),
            "gold_only": GoldOnly()}[name]
