"""The checks `doc/corpus-constitution.md`'s Articles are enforced by — one function per Article.

Every function here is PURE: it takes a `RowView` (one corpus row, decoded, plus the records the
build read for it) and a name table, and returns the violations it finds. Nothing opens a shard,
a records file or a REPL; `tools/corpus/compliance_bundle.py` assembles the views and
`tests/compliance/` runs the checks. That split is what lets the checks be unit-tested on hand-built
rows, and it is what makes a negative control cheap: mutate a view, and the check must fire.

WHAT EACH CHECK IS, AND WHAT IT IS NOT
───────────────────────────────────────
`spelled_constants` (Article 1) resolves every identifier the model is SHOWN — the target and the
proof with each pointer replaced by `POINTER_SENTINEL` — in the row's own scope (namespace, `open`s,
module) against the WHOLE environment. A token that names a constant is a violation, whichever
package the constant lives in: under the constitution no constant is ambient (Article 2), so there is
no prefix list to consult and none to get wrong. That is the design change, not a detail: the
v5b defect lived in a prefix list.

The instrument is the project's own lexer and resolver (`scmd.lean.deps`), not the elaborator. Its
known biases, measured 2026-09-25 on corpus_v5b: binders are approximated (`local_binders`
over-collects, which can only UNDER-count violations), and a tactic word that also names a constant
(`symm`, `trans`, `rfl`) is skipped only at a tactic head. Re-resolution reproduced recorded deps
exactly on 90.5% of mathlib declarations. A compliance claim therefore reads "zero violations this
instrument can see" — the kernel-term cross-check (Article 3, scmd-bench-v2) is the stronger one.

`noncanonical_locals` (Article 4) reads the binder names the row shows and requires the canonical
scheme `CANONICAL_LOCAL`.

`ambient_constants` (Article 2) counts the environment's constants a boundary rule would leave
ambient. Under the constitution the answer is 0 by construction; under `premise_prefixes =
("Mathlib.",)` it is every Init/Std/Lean/Batteries constant.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Final, Iterable, Sequence

from scmd.lean.ambient import (AUTOMATION_TACTICS, NON_IDENTIFIER_TOKENS, STRUCTURAL_TACTICS,
                               NameUniverse)
from scmd.lean.deps import Scopes, is_tactic_head, lean_atoms, namespace_of, resolve

#: What a pointer is replaced by when a proof is decoded for checking. Not an identifier to
#: `lean_atoms`, and spaced so it can never fuse with a neighbour into a name.
POINTER_SENTINEL: Final[str] = " ⟪·⟫ "

#: Article 4's scheme: a local is `x` or `h` followed by a subscript index, in order of first binding.
CANONICAL_LOCAL: Final[re.Pattern[str]] = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")

#: Words that are tactics when they head a tactic and ALSO name a constant. At a tactic head they
#: are syntax (Article 2); anywhere else they are the constant, and a violation if spelled.
TACTIC_WORDS: Final[frozenset[str]] = frozenset(STRUCTURAL_TACTICS | AUTOMATION_TACTICS | {
    "symm", "trans", "refl", "exfalso", "congr", "ext", "left", "right", "use", "exists", "lift",
    "push_neg", "contrapose", "nontriviality", "classical", "infer_instance", "module", "peel",
    "absurd", "subsingleton", "zify", "qify", "ring_nf", "linear_combination", "filter_upwards",
    "wlog", "inhabit", "split_ifs", "simp_rw", "erw", "fin_cases", "choose", "grind", "order",
})


#: Binder GROUPS whose names are locals: `(a b : T)`, `{a : T}`, `⦃a : T⦄`, `[inst : C]`, and the
#: term/tactic binders `fun a b =>`, `∀ a b,`, `∃ a,`, `intro a b`, `obtain ⟨a, ha⟩`, `with a ha`,
#: `have ha :`. Deliberately NOT `local_binders`: that scan over-collects on purpose (it serves
#: `verify.py`, where over-collection is the safe direction), and here it would block the class names
#: of anonymous instance binders — `[RingHomClass F R S]` — which is a violation this module must SEE.
_GROUP: Final[re.Pattern[str]] = re.compile(r"[({⦃\[]\s*([^:(){}\[\]⦃⦄⟨⟩,:=]+?)\s*:(?!=)")
_TERM_BINDER: Final[re.Pattern[str]] = re.compile(
    r"(?:\bfun\b|λ|∀|∃!?|\bintro\b|\bintros\b|\brintro\b|\bobtain\b|\brcases\b[^\n]*?\bwith\b|"
    r"\bwith\b|\bhave\b|\bhaveI\b|\blet\b|\bset\b|\bgeneralize\b|\bchoose\b|\bcase\b|\bnext\b)"
    r"([^:=,↦\n]*)")
_NAME: Final[re.Pattern[str]] = re.compile(r"(?<![\w.'])([^\W\d][\w'₀-₉!?]*)(?![\w.])")


def binder_names(*texts: str) -> frozenset[str]:
    """The local names a statement or proof BINDS — undotted identifiers in binder position only."""
    out: set[str] = set()
    for text in texts:
        for seg in _GROUP.findall(text) + _TERM_BINDER.findall(text):
            out.update(m for m in _NAME.findall(seg) if m != "_")
    return frozenset(out) - NON_IDENTIFIER_TOKENS - TACTIC_WORDS


@dataclass(frozen=True)
class RowView:
    """One corpus row as the checks see it. `proof`/`target` are DECODED text, pointers sentineled."""

    row: int
    name: str
    module: str
    source_name: str
    target: str
    proof: str
    n_pointers: int
    opens: tuple[str, ...] = ()
    prefix_source: str = ""
    #: The recorded deps, or None when the build had NO deps record for this declaration.
    deps: tuple[str, ...] | None = None
    #: The boundary digest the row's deps were resolved under; None when the artifact records none.
    deps_boundary_digest: str | None = None


@dataclass
class Spelled:
    """Article 1's finding for one row: constants shown to the model by name.

    `self_name` is the declaration's own name at the head of the target — every current corpus
    renders `<name> <binders> : <type>`, so the statement tells the model which theorem it is. It is
    counted apart because it is a DECLARED name, not a use, but Article 1 governs it all the same.
    """

    proof: list[tuple[str, str]] = field(default_factory=list)    # (token, constant)
    target: list[tuple[str, str]] = field(default_factory=list)
    self_name: bool = False

    @property
    def n(self) -> int:
        return len(self.proof) + len(self.target)


def _scopes(v: RowView) -> Scopes:
    from scmd.lean.deps import parse_opens
    return Scopes(namespace=namespace_of(v.name, v.source_name),
                  opens=tuple(v.opens) + parse_opens(v.prefix_source), module=v.module)


def _spelled_in(text: str, scopes: Scopes, universe: NameUniverse,
                blocked: frozenset[str], ambient: frozenset[str]) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for a in lean_atoms(text):
        tok = a.text
        if tok in NON_IDENTIFIER_TOKENS or tok in blocked or a.dot_on_term:
            continue
        if "." in tok and tok.split(".", 1)[0] in blocked:
            continue                                  # field notation on a local
        if tok in TACTIC_WORDS and is_tactic_head(text, a.char_start, paren_heads=False):
            continue                                  # syntax (Article 2)
        r = resolve(tok, scopes, universe, blocked=blocked)
        if r is not None and r.name not in ambient:
            out.append((tok, r.name))
    return out


def spelled_constants(v: RowView, universe: NameUniverse,
                      ambient: frozenset[str] = frozenset()) -> Spelled:
    """Article 1: every constant the row shows by NAME, in its target and in its proof.

    `ambient` is the corpus's DECLARED ambient constants (Article 2(a)2, amendment row 3): exact
    names the build made vocabulary tokens. Those are not violations; every other constant is.
    """
    blocked = binder_names(v.target, v.proof)
    s = _scopes(v)
    target = v.target
    head = target.lstrip()
    self_name = bool(v.name) and (head == v.name or head.startswith(v.name + " "))
    if self_name:
        target = head[len(v.name):]
    return Spelled(proof=_spelled_in(v.proof, s, universe, blocked, ambient),
                   target=_spelled_in(target, s, universe, blocked, ambient), self_name=self_name)


def noncanonical_locals(v: RowView) -> list[str]:
    """Article 4: binder names the row shows that are not in the canonical scheme."""
    return sorted(n for n in binder_names(v.target, v.proof) if not CANONICAL_LOCAL.match(n))


def missing_deps_record(v: RowView) -> bool:
    """Article 6: the row was emitted although the build had no deps record for it."""
    return v.deps is None


def base_misses(v: RowView, universe: NameUniverse,
                ambient: frozenset[str] = frozenset()) -> list[str]:
    """Article 3 (source half): constants the proof writes that the recorded BASE does not carry.

    Under the constitution BASE must carry every written constant; a spelled constant that IS in
    `deps` is a label-builder miss (Article 1) rather than a BASE miss, so the two are reported
    apart. A row with no record misses everything it writes.
    """
    have = set(v.deps or ())
    return sorted({c for _, c in spelled_constants(v, universe, ambient).proof if c not in have})


def ambient_constants(universe: NameUniverse, premise_prefixes: Iterable[str]) -> int:
    """Article 2: how many public constants a prefix boundary would leave AMBIENT (must be 0)."""
    pre = tuple(premise_prefixes)
    if pre == ("",) or "" in pre:
        return 0
    return sum(1 for m in universe.modules.values() if not m.startswith(pre))


CORE_MODULES: Final[tuple[str, ...]] = ("Init.", "Std.", "Lean.")


def _is_core(universe: NameUniverse, const: str) -> bool:
    m = universe.module_of(const) or universe.private_modules.get(const) or ""
    return m.startswith(CORE_MODULES)


def summarise(views: Sequence[RowView], universe: NameUniverse) -> dict[str, object]:
    """Per-Article counts over a set of rows — the figures a compliance report states."""
    spelled = [spelled_constants(v, universe) for v in views]
    return {
        "rows": len(views),
        "art1_rows_spelling_in_proof": sum(1 for s in spelled if s.proof),
        "art1_rows_spelling_in_target": sum(1 for s in spelled if s.target),
        "art1_rows_target_names_itself": sum(1 for s in spelled if s.self_name),
        # The same proof-side count split by where the constant lives: `library` is what the old
        # prefix rule already called a premise (so a violation under BOTH regimes); `core` is
        # Init/Std/Lean — ambient and free under the old rule, a violation only under Article 2.
        "art1_rows_spelling_library_in_proof": sum(
            1 for s in spelled if any(not _is_core(universe, c) for _, c in s.proof)),
        "art1_rows_spelling_core_in_proof": sum(
            1 for s in spelled if any(_is_core(universe, c) for _, c in s.proof)),
        "art3_rows_base_miss": sum(1 for v in views if base_misses(v, universe)),
        "art4_rows_noncanonical": sum(1 for v in views if noncanonical_locals(v)),
        "art5_rows_without_boundary_digest": sum(1 for v in views
                                                 if v.deps_boundary_digest is None),
        "art6_rows_without_deps_record": sum(1 for v in views if missing_deps_record(v)),
    }
