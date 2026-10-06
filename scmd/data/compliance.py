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

AMENDMENT ROW 7 — the corpus is a database, a training set is a view. `Ref` is a reference span of
stored text, of a kind (`DENOTING_KINDS` / `NON_DENOTING_KINDS`). `reference_violations` checks a
text's spans (NC-12), and `unreferenced_constants` (NC-11) is Article 1 at the DATABASE level: every
span becomes the sentinel, then `spelled_constants` reads what the text still spells. It is the same
lower bound as Article 1's. `database_views` and `database_name_universe` read a database bundle
(`tools/corpus/compliance_bundle.py --database`), and `view_token_violations` is Article 1 at the
VIEW level (one denoting span, one token).

`comment_spans` (Article 13) is Lean's own comment grammar, not a regex. It follows the pinned
lexer (`Lean/Parser/Basic.lean:537-585` at v4.31.0): `--` runs to the end of the line, `/- … -/`
NESTS, and `/--` and `/-!` open a doc comment and a module doc. String, raw-string, character and
`«name»` literals are skipped, so a `"--"` in a proof is not a comment. A shard can therefore be
certified comment-free by this function alone, with no Lean and no infotree.
"""
from __future__ import annotations

import bisect
import re
from dataclasses import dataclass, field
from typing import Any, Final, Iterable, Mapping, Sequence

from scmd.lean.ambient import (AUTOMATION_TACTICS, NON_IDENTIFIER_TOKENS, STRUCTURAL_TACTICS,
                               NameUniverse)
from scmd.lean.deps import Scopes, is_id_rest, is_tactic_head, lean_atoms, namespace_of, resolve

#: What a pointer is replaced by when a proof is decoded for checking. Not an identifier to
#: `lean_atoms`, and spaced so it can never fuse with a neighbour into a name.
POINTER_SENTINEL: Final[str] = " ⟪·⟫ "

#: Article 4's scheme: a local is `x` or `h` followed by a subscript index, in order of first binding.
CANONICAL_LOCAL: Final[re.Pattern[str]] = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")

#: Words that are tactics when they head a tactic and ALSO name a constant. At a tactic head they
#: are syntax (Article 2); anywhere else they are the constant, and a violation if spelled.
#: `iterate` (`Nat.iterate`) and `next` (`List.next`) were NC-11 false positives at a tactic head in
#: v5d-mathlibonly (`iterate 4 exact h₀`, `next x₁ h₀ =>`: 9 hits, A-14 of the 2026-10-03 review).
TACTIC_WORDS: Final[frozenset[str]] = frozenset(STRUCTURAL_TACTICS | AUTOMATION_TACTICS | {
    "symm", "trans", "refl", "exfalso", "congr", "ext", "left", "right", "use", "exists", "lift",
    "push_neg", "contrapose", "nontriviality", "classical", "infer_instance", "module", "peel",
    "absurd", "subsingleton", "zify", "qify", "ring_nf", "linear_combination", "filter_upwards",
    "wlog", "inhabit", "split_ifs", "simp_rw", "erw", "fin_cases", "choose", "grind", "order",
    "iterate", "next",
})


#: Binder GROUPS whose names are locals: `(a b : T)`, `{a : T}`, `⦃a : T⦄`, `[inst : C]`, and the
#: term/tactic binders `fun a b =>`, `∀ a b,`, `∃ a,`, `intro a b`, `obtain ⟨a, ha⟩`, `with a ha`,
#: `have ha :`. Deliberately NOT `local_binders`: that scan over-collects on purpose (it serves
#: `verify.py`, where over-collection is the safe direction), and here it would block the class names
#: of anonymous instance binders — `[RingHomClass F R S]` — which is a violation this module must SEE.
_GROUP: Final[re.Pattern[str]] = re.compile(r"[({⦃\[]\s*([^:(){}\[\]⦃⦄⟨⟩,:=]+?)\s*:(?!=)")
_TERM_BINDER: Final[re.Pattern[str]] = re.compile(
    r"(?:\bfun\b|λ|∀[ᶠᵐ]?|∃[!ᶠᵐ]?|\bintro\b|\bintros\b|\brintro\b|\bobtain\b|\brcases\b[^\n]*?\bwith\b|"
    r"\bwith\b|\bhave\b|\bhaveI\b|\blet\b|\bset\b|\bgeneralize\b|\bchoose\b|\bcase\b|\bnext\b)"
    r"([^:=,↦\n]*)")
_NAME: Final[re.Pattern[str]] = re.compile(r"(?<![\w.'])([^\W\d][\w'₀-₉!?]*)(?![\w.])")
#: An alternative's tag: the word right after a `|` (`@` allowed), when a `=>` closes it on its line.
_ALT_TAG: Final[re.Pattern[str]] = re.compile(r"\|\s*@?([^\W\d][\w'₀-₉!?]*)(?=[^|\n]*=>)")
#: A `case`'s first tag: the first word of its segment.
_FIRST_WORD: Final[re.Pattern[str]] = re.compile(r"^\s*([^\W\d][\w'₀-₉!?]*)")


def binder_names(*texts: str) -> frozenset[str]:
    """The local names a statement or proof BINDS — undotted identifiers in binder position only."""
    out: set[str] = set()
    for text in texts:
        for seg in _GROUP.findall(text):
            out.update(m for m in _NAME.findall(seg) if m != "_")
        for m in _TERM_BINDER.finditer(text):
            seg = m.group(1)
            # a GOAL TAG is no local: the word after `case` (`case neg h₀ =>`), and the word after a
            # `|` that opens an ALTERNATIVE, which a `=>` closes on its line (`with | nil => …`,
            # `| cons x₀ h₀ =>`); the names after a tag are the locals it binds. A `|` with no `=>`
            # (`rcases h with h₀ | h₁`) separates patterns, whose words ARE locals.
            eol = text.find("\n", m.start(1))
            line = text[m.start(1):eol if eol >= 0 else len(text)]
            tags = set(_ALT_TAG.findall(line))
            if m.group(0).startswith("case"):
                first = _FIRST_WORD.match(seg)
                if first:
                    tags.add(first.group(1))
            out.update(n for n in _NAME.findall(seg) if n != "_" and n not in tags)
    return frozenset(out) - NON_IDENTIFIER_TOKENS - TACTIC_WORDS


#: Amendment row 7's reference-span kinds. A DENOTING span names a constant, so a view writes it as
#: exactly one reference token; a non-denoting span is syntax and stays text. `option` (`set_option`
#: names) and `auxlocal` (a `where`/`let rec` helper the proof itself defines) were added when the row
#: was adopted, after the implementation met them.
DENOTING_KINDS: Final[frozenset[str]] = frozenset({"term", "field_notation", "leading_dot", "alias"})
NON_DENOTING_KINDS: Final[frozenset[str]] = frozenset({"label", "pattern", "named_arg", "notation",
                                                       "tactic_arg", "option", "auxlocal"})


@dataclass(frozen=True)
class Ref:
    """A reference span `[start, end)` of stored text, in code points, mapped to one declaration id."""

    start: int
    end: int
    const_id: int
    kind: str
    flags: tuple[str, ...] = ()

    @property
    def denotes(self) -> bool:
        return self.kind in DENOTING_KINDS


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
    #: The row's BASE slots as the model reads them, decoded. None when the bundle recorded none —
    #: every bundle built before amendment row 5 — which Article 13 refuses rather than reads as
    #: "no slots" (Article 6).
    slots: tuple[str, ...] | None = None
    #: Amendment row 7: a DATABASE row's reference spans over `target` and `proof` (and each slot's
    #: text), as `Ref`s. None means unread, never "no references": a check that needs them refuses.
    target_refs: tuple[Ref, ...] | None = None
    proof_refs: tuple[Ref, ...] | None = None
    slot_refs: tuple[tuple[Ref, ...], ...] | None = None
    #: The database a row was read from (row 7(iv)); None for a shard bundle's row.
    database_id: str | None = None
    #: A VIEW row (corpus v5e): `(target spans, proof spans)`, each `(start, end)` a symbol the view's
    #: own tokenizer (cst2k) read as SYNTAX that may hold identifier characters: a token of Lean's
    #: table (`[X]` in `R[X]`, `⟦X⟧`, `log⁺`), a tactic name at a tactic head, or one of D6's declared
    #: words (a label, a named argument, a case tag, an option). The tokenizer lexed the text with
    #: Lean's token table, which `lean_atoms` does not have, so a name read inside such a span is
    #: syntax, not a constant (cst2k's own spelled-constant certification, the same classes). None
    #: (every shard and database row) changes nothing.
    syntax_spans: tuple[tuple[tuple[int, int], ...], tuple[tuple[int, int], ...]] | None = None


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


# ══ syntax a lexer reads as a name ═══════════════════════════════════════════════════════════════
#
# `lean_atoms` has no token table and no grammar, so it cannot tell an identifier from a keyword, a
# label or the front of a notation token. Each predicate below is one shape in which Lean's grammar
# says the atom is NOT a reference to a constant, so the scan must not resolve it. Each was a false
# positive of NC-11 on the compliance subset's database (cdba51ab, all 8,355 rows, 2026-10-01: 224
# hits, 198 of them these seven shapes), and each is pinned by a unit test with a twin that still
# fires.
# The second set came from v5d-mathlibonly, all 254,013 rows (the review of 2026-10-03, REFS-06 and
# A-14): 703 of NC-11's 1,164 unrecorded hits were these shapes, and the view refused 129 `ok` rows
# whose only hits they were (100 of them universe names only). They are: a universe level (`Type u`,
# `c.{w}`, `Sort (max 1 u)`, 662 hits), a sort keyword (`Type` read as `PSet.Type`), a case tag
# (`case cons.left =>`) and an alternative behind `@` or after a continued `induction … with`, the
# tactics `next` and `iterate` (`TACTIC_WORDS`), an `open … in` namespace, a `where` helper's
# definition, an aesop rule set (`rule_sets := [Sym2]`) and a `Name` literal (`` `CommSemiring ``).
# A predicate reads the text as WRITTEN, before its reference spans were replaced: a span can cover
# the bracket a shape needs (`{ val := …`, whose `{` a structure-instance notation span covers).

def _before(text: str, i: int) -> int:
    """The index of the last non-whitespace character before `i`, or -1."""
    i -= 1
    while i >= 0 and text[i] in " \t\n":
        i -= 1
    return i


def _is_hole_name(text: str, start: int) -> bool:
    """`?x` names a metavariable (`syntheticHole`), as in `refine foo _ ?id`."""
    return start > 0 and text[start - 1] == "?"


def _is_token_prefix(text: str, end: int) -> bool:
    """An identifier directly followed by `(` is the front of a notation TOKEN, such as `C(` in
    `C(X, Y)` (`ContinuousMap X Y`). Lean's application needs whitespace before an argument, so
    `f(x)` never parses as `f` applied: `#check Nat.succ(1)` stops at the `(` (v4.33.1). `ident[` is
    deliberately NOT such a rule, because `xs[i]` is index notation and is written without a space."""
    return end < len(text) and text[end] == "("


def _is_after_by(text: str, start: int) -> bool:
    """The first token after `by` begins a tactic, and a tactic begins with its keyword: an
    identifier there is that keyword (`:= by cat_disch` in an auto-parameter), whatever constant
    shares its name. Only this position: a later line of a `by` block may continue a term."""
    i = _before(text, start)
    return (i >= 1 and text[i - 1:i + 1] == "by"
            and (i < 2 or not (is_id_rest(text[i - 2]) or text[i - 2] == ".")))


def _is_assign_label(text: str, start: int, end: int) -> bool:
    """`(x := e)` names a parameter, `{ x := e, y := e }` a structure field and `(disch := t)` a
    tactic option: between `(`, `{` or `,` and `:=`, an identifier is always such a label. A `calc`
    step's right-hand side (`_ = c := by …`) is not this shape, because an operator precedes it."""
    i = _before(text, start)
    if i < 0 or text[i] not in "({,":
        return False
    j = end
    while j < len(text) and text[j] in " \t":
        j += 1
    return text.startswith(":=", j)


#: The tactics whose `with | name … =>` alternatives NAME the eliminator's cases. Lean records a
#: reference for the name only when `<eliminator>.<name>` is a constant (`ElimInfo.declName?`), so
#: `| cons _ _ ih` under `induction s using Multiset.induction` has none. A `match` alternative is a
#: PATTERN, whose constructor Lean does record, so it stays checked.
_CASE_TACTICS: Final[frozenset[str]] = frozenset({"induction", "cases", "fun_induction", "fun_cases"})
_CASE_OPENERS: Final[frozenset[str]] = _CASE_TACTICS | {"match"}

#: What may stand between an alternative's name and its `=>`: binders, `_`, `@`, anonymous
#: constructors, ascriptions. Anything else ends the scan (`{x | x < 5}`, `first | simp | rfl`).
_PATTERN_CHARS: Final[frozenset[str]] = frozenset(" \t\n()⟨⟩,:@_.«»")
_PATTERN_SCAN_MAX: Final[int] = 160


def _rfind_word(text: str, word: str, before: int) -> int:
    """The start of the last whole-word `word` beginning before `before`, or -1. A dotted occurrence
    (`Multiset.induction`) is part of a name, not the word."""
    j = text.rfind(word, 0, before)
    while j >= 0:
        e = j + len(word)
        if ((j == 0 or not (is_id_rest(text[j - 1]) or text[j - 1] == "."))
                and (e >= len(text) or not is_id_rest(text[e]))):
            return j
        j = text.rfind(word, 0, j)
    return -1


def _indent(text: str, i: int) -> int:
    """The indentation of the line holding `text[i]`."""
    ls = text.rfind("\n", 0, i) + 1
    return len(text[ls:i]) - len(text[ls:i].lstrip(" "))


def _is_case_label(text: str, start: int, end: int) -> bool:
    """`| name x y =>` in an `induction`/`cases` alternative list: `name` names a case. So does
    `| @name x y =>`, which makes the case's implicit arguments explicit (`| @cons x₁ x₂ h₀ =>`)."""
    bar = _before(text, start)
    if bar >= 0 and text[bar] == "@":
        bar = _before(text, bar)
    if bar < 0 or text[bar] != "|" or (bar > 0 and text[bar - 1] in "|<"):
        return False
    j, limit = end, min(len(text), end + _PATTERN_SCAN_MAX)
    while j < limit and not text.startswith("=>", j):
        if not (text[j] in _PATTERN_CHARS or is_id_rest(text[j])):
            return False
        j += 1
    if j >= limit:
        return False
    # The `with` the alternative belongs to: the nearest one on the bar's own line, or else on a
    # line indented no deeper than the bar, or else one whose tactic begins on such a line (a long
    # `induction x using r` that continues, deeper, onto the line of its `with`). A deeper one opens
    # a list nested in an earlier case.
    line0 = text.rfind("\n", 0, bar) + 1
    col = bar - line0
    k = bar
    while True:
        k = _rfind_word(text, "with", k)
        if k < 0:
            return False
        at, opener = max((_rfind_word(text, w, k), w) for w in _CASE_OPENERS)
        if (text.rfind("\n", 0, k) + 1 == line0 or _indent(text, k) <= col
                or (at >= 0 and _indent(text, at) <= col)):
            break
    return at >= 0 and opener in _CASE_TACTICS


#: The words of an `aesop` clause, `aesop (add safe apply foo) (erase bar)`. They are syntax; the
#: clause's other identifiers name rules, and Lean records no reference for those (GAP-M2-036).
_AESOP_WORDS: Final[frozenset[str]] = frozenset({
    "add", "erase", "rule_sets", "config", "simp_config", "safe", "unsafe", "norm", "simp", "unfold",
    "destruct", "constructors", "cases", "cases_or", "forward", "apply", "tactic"})


def _openers(text: str, start: int) -> Iterable[int]:
    """The index of each bracket left open before `start`, innermost first."""
    depth = 0
    for i in range(start - 1, -1, -1):
        if text[i] in ")]}⟩›⦄":
            depth += 1
        elif text[i] in "([{⟨‹⦃":
            if depth == 0:
                yield i
            else:
                depth -= 1


def _aesop_clause_at(text: str, i: int) -> bool:
    """Does the `(` at `i` open a clause of an `aesop`-family tactic (`aesop (add …) (erase …)`)?"""
    i = _before(text, i)
    while i >= 0 and text[i] == ")":                 # back over the clauses before this one
        depth, i = 1, i - 1
        while i >= 0 and depth:
            depth += {")": 1, "(": -1}.get(text[i], 0)
            i -= 1
        i = _before(text, i + 1)
    j = i
    while j >= 0 and is_id_rest(text[j]):
        j -= 1
    return text[j + 1:i + 1].startswith("aesop")


def _in_aesop_clause(text: str, start: int) -> bool:
    """Is `start` directly inside a parenthesised clause of an `aesop`-family tactic?"""
    i = next(iter(_openers(text, start)), -1)
    return i >= 0 and text[i] == "(" and _aesop_clause_at(text, i)


def _is_aesop_rule_set(text: str, start: int) -> bool:
    """`aesop (rule_sets := [Sym2, -Foo])`: a rule set is declared by `declare_aesop_rule_sets`, and
    its name is no constant even when one shares it (`Sym2`, 3 rows of v5d-mathlibonly)."""
    ops = []
    for i in _openers(text, start):
        ops.append(i)
        if len(ops) == 2:
            break
    if len(ops) < 2 or text[ops[0]] != "[" or text[ops[1]] != "(":
        return False
    return (re.fullmatch(r"\s*rule_sets\s*:=\s*", text[ops[1] + 1:ops[0]]) is not None
            and _aesop_clause_at(text, ops[1]))


#: Builtin term keywords spelled like identifiers. `inferInstanceAs` is term SYNTAX at every pin this
#: project uses (`Lean/Parser/Term.lean:848` at v4.33.1; also v4.31.0 and v4.34.0), and its own
#: elaborator handles it; the constant is `«inferInstanceAs»`, which can only be written escaped.
#: The sorts `Type`, `Sort` and `Prop` are keyword tokens, so a bare one is never an identifier,
#: though a namespace may declare one (`PSet.Type`, which NC-11 read in `(x₀ : Type u_1)`).
_KEYWORDS: Final[frozenset[str]] = frozenset({"inferInstanceAs", "Type", "Sort", "Prop"})

#: The sorts whose argument is a universe LEVEL (`Type u`, `Sort (max 1 u)`).
_SORTS: Final[frozenset[str]] = frozenset({"Type", "Sort"})


def _word_before(text: str, i: int) -> str:
    """The name, dotted as `lean_atoms` reads one, that ends at the last non-whitespace character
    before `i`; "" when that character ends no name."""
    j = _before(text, i)
    k = j
    while k >= 0 and (is_id_rest(text[k]) or text[k] == "."):
        k -= 1
    return text[k + 1:j + 1]


def _is_universe_level(text: str, start: int) -> bool:
    """A universe level's name, or the level operators `max`/`imax`: in an explicit universe
    instantiation `c.{u, max v w}`, or in a sort's level, `Type u`, `Sort (max 1 u)`,
    `Type (u + 1)`. Lean parses a LEVEL there, never a term, so nothing in it names a constant. Read
    as a term, a universe variable resolves to whatever constant of the row's namespace shares its
    name: `{x₀ : Type u}` read as `WeierstrassCurve.VariableChange.u`, `isSheaf_iff.{w}` as
    `CategoryTheory.Presheaf.w` (662 hits in v5d-mathlibonly)."""
    if _word_before(text, start) in _SORTS:
        return True
    for i in _openers(text, start):
        if text[i] == "{":
            return i > 0 and text[i - 1] == "."
        if text[i] != "(":
            return False
        if _word_before(text, i) in _SORTS:          # `Type (max u v)`, through nested parentheses
            return True
    return False


def _is_case_tag(text: str, start: int, end: int) -> bool:
    """`case tag x y =>`, `case' tag =>`, `case t₁ | t₂.u x =>`: a tag names a GOAL and the names
    after it bind locals, so nothing between `case` and its `=>` names a constant. A dotted tag
    (`cons.left`, `nil.nil`, `ofNat.negSucc.negSucc`) is one atom, which the resolver read through
    its head (`List.cons`)."""
    ls = text.rfind("\n", 0, start) + 1
    k = max(_rfind_word(text, "case", start), _rfind_word(text, "case'", start))
    if k < ls or not is_tactic_head(text, k, paren_heads=False):
        return False
    rest = k + (5 if text.startswith("case'", k) else 4)
    if any(not (is_id_rest(c) or c in " \t.|@_«»") for c in text[rest:start]):
        return False
    j = end
    while j < len(text) and (is_id_rest(text[j]) or text[j] in " \t.|@_«»"):
        j += 1
    return text.startswith("=>", j)


def _is_open_namespace(text: str, start: int) -> bool:
    """`open Foo Bar in`, `open scoped Fin.CommRing in`: an `open` names NAMESPACES, and a namespace
    is no constant (`Fin.CommRing`, read through its prefix as `Fin`, in 4 rows of v5d-mathlibonly).
    Only the names between `open` and the atom, on its line; an explicit `open Foo (bar)` list is not
    this shape."""
    ls = text.rfind("\n", 0, start) + 1
    for w in reversed(text[ls:start].split()):
        if w == "open":
            return True
        if w == "in" or not all(is_id_rest(c) or c in ".«»" for c in w):
            return False
    return False


def _is_name_literal(text: str, start: int) -> bool:
    """`` `CommSemiring `` is a `Name` literal, data and no reference (`Lean.Expr.const `CommSemiring
    …` in a statement). A double-quoted ``` ``CommSemiring ``` is resolved by the elaborator, so it
    refers, and is not this shape."""
    return start > 0 and text[start - 1] == "`" and not (start > 1 and text[start - 2] == "`")


def _is_where_helper(text: str, start: int) -> bool:
    """`… where aux x : T := …`: the name right after `where` DEFINES a helper of the proof (an
    `auxlocal`, whose every use has a span of its own) and refers to nothing; read as a reference,
    `aux` resolved to another module's helper of that name."""
    return _word_before(text, start) == "where"


def _is_syntax_name(text: str, start: int, end: int) -> bool:
    """Is the atom `text[start:end]` one of the shapes above, which name no constant?"""
    return (text[start:end] in _KEYWORDS
            or _is_hole_name(text, start) or _is_token_prefix(text, end) or _is_after_by(text, start)
            or _is_assign_label(text, start, end) or _is_case_label(text, start, end)
            or (text[start:end] in _AESOP_WORDS and _in_aesop_clause(text, start))
            or _is_aesop_rule_set(text, start) or _is_universe_level(text, start)
            or _is_case_tag(text, start, end) or _is_open_namespace(text, start)
            or _is_where_helper(text, start) or _is_name_literal(text, start))


@dataclass(frozen=True)
class _Written:
    """The text a sentinel-replaced text was made from: the original, and where each copied piece
    starts in both, as `(replaced, original)`. A sentinel is never inside an atom, so every atom of
    the replaced text lies in one copied piece."""

    text: str
    pieces: tuple[tuple[int, int], ...]

    def at(self, i: int) -> int:
        s, o = self.pieces[bisect.bisect_right(self.pieces, (i, len(self.text) + 1)) - 1]
        return o + (i - s)


def _in_spans(spans: Sequence[tuple[int, int]], s: int) -> bool:
    i = bisect.bisect_right(spans, (s, 1 << 62)) - 1
    return i >= 0 and spans[i][0] <= s < spans[i][1]


def _spelled_at(text: str, scopes: Scopes, universe: NameUniverse,
                blocked: frozenset[str], ambient: frozenset[str],
                written: _Written | None = None, offset: int = 0,
                syntax: Sequence[tuple[int, int]] = ()) -> list[tuple[str, str, int]]:
    """The constants `text` spells, as `(token, constant, start)`. `written` is the text before its
    spans were replaced, which the syntax shapes read and `start` indexes; `offset` is where `text`
    starts in the replaced text (after a stripped self-name). Without `written`, `start` indexes
    `text` itself."""
    src = text if written is None else written.text
    out: list[tuple[str, str, int]] = []
    for a in lean_atoms(text):
        tok = a.text
        if tok in NON_IDENTIFIER_TOKENS or tok in blocked or a.dot_on_term:
            continue
        if "." in tok and tok.split(".", 1)[0] in blocked:
            continue                                  # field notation on a local
        if tok in TACTIC_WORDS and is_tactic_head(text, a.char_start, paren_heads=False):
            continue                                  # syntax (Article 2)
        r = resolve(tok, scopes, universe, blocked=blocked)
        if r is None or r.name in ambient:
            continue
        s = a.char_start if written is None else written.at(a.char_start + offset)
        if _is_syntax_name(src, s, s + len(tok)):
            continue                                  # syntax a lexer reads as a name
        if syntax and _in_spans(syntax, a.char_start + offset if written is None else s):
            continue                                  # syntax the view's tokenizer read (RowView.syntax_spans)
        out.append((tok, r.name, s))
    return out


def _spelled(v: RowView, universe: NameUniverse, ambient: frozenset[str],
             written: tuple[_Written | None, _Written | None]
             ) -> tuple[list[tuple[str, str, int]], list[tuple[str, str, int]], bool]:
    blocked = binder_names(v.target, v.proof)
    s = _scopes(v)
    target = v.target
    head = target.lstrip()
    self_name = bool(v.name) and (head == v.name or head.startswith(v.name + " "))
    cut = 0
    if self_name:
        cut = len(target) - len(head) + len(v.name)
        target = target[cut:]
    ts, ps = v.syntax_spans or ((), ())
    return (_spelled_at(target, s, universe, blocked, ambient, written[0], cut, syntax=tuple(sorted(ts))),
            _spelled_at(v.proof, s, universe, blocked, ambient, written[1], syntax=tuple(sorted(ps))),
            self_name)


def spelled_constants(v: RowView, universe: NameUniverse, ambient: frozenset[str] = frozenset(),
                      *, written: tuple[_Written | None, _Written | None] = (None, None)) -> Spelled:
    """Article 1: every constant the row shows by NAME, in its target and in its proof.

    `ambient` is the corpus's DECLARED ambient constants (Article 2(a)2, amendment row 3): exact
    names the build made vocabulary tokens. Those are not violations; every other constant is.
    `written` is `(target, proof)` as written, when the row's texts are span-replaced copies.
    """
    t, p, self_name = _spelled(v, universe, ambient, written)
    return Spelled(proof=[(a, c) for a, c, _ in p], target=[(a, c) for a, c, _ in t],
                   self_name=self_name)


def reference_violations(text: str, refs: Sequence[Any], known_ids: Iterable[int] | None = None
                         ) -> list[str]:
    """Row 7(i), negative control NC-12: a reference span outside its text, empty, of an unknown kind,
    naming an unknown declaration id, or overlapping another DENOTING span. A notation span may
    contain denoting ones (`∑ i, f i` around `f`), so only denoting pairs are compared. Any object
    with `start`/`end`/`const_id`/`kind` is a span here: the view layer's `Ref` and this module's."""
    bad = []
    ids = None if known_ids is None else set(known_ids)
    for r in refs:
        if not 0 <= r.start < r.end <= len(text):
            bad.append(f"span [{r.start}, {r.end}) outside a text of {len(text)}")
        if r.kind not in DENOTING_KINDS | NON_DENOTING_KINDS:
            bad.append(f"unknown kind {r.kind!r}")
        if ids is not None and r.const_id not in ids:
            bad.append(f"unknown constant {r.const_id}")
    den = sorted((r for r in refs if r.kind in DENOTING_KINDS), key=lambda r: (r.start, r.end))
    for a, b in zip(den, den[1:]):
        if b.start < a.end:
            bad.append(f"denoting spans overlap: [{a.start}, {a.end}) and [{b.start}, {b.end})")
    return bad


def _sentinel(text: str, refs: Sequence[Any]) -> tuple[str, _Written]:
    out, at, n, pieces = [], 0, 0, []
    for r in sorted(refs, key=lambda r: (r.start, -r.end)):
        if r.start < at:
            continue
        pieces.append((n, at))
        out.append(text[at:r.start])
        out.append(POINTER_SENTINEL)
        n += r.start - at + len(POINTER_SENTINEL)
        at = r.end
    pieces.append((n, at))
    out.append(text[at:])
    return "".join(out), _Written(text, tuple(pieces))


def sentinel_spans(text: str, refs: Sequence[Any]) -> str:
    """`text` with every reference span (outermost first, nested ones inside it) replaced by
    `POINTER_SENTINEL`: what remains is what the text SPELLS outside its references."""
    return _sentinel(text, refs)[0]


def unreferenced_constants(v: RowView, universe: NameUniverse,
                           ambient: frozenset[str] = frozenset()) -> Spelled:
    """Row 7(i), negative control NC-11: a constant SPELLED in a database row's statement or proof
    outside every reference span. Every span is replaced by the sentinel, then Article 1's resolver
    reads what is left (`spelled_constants`). It is the same lower bound as Article 1's: no
    elaborator, the row's own scope. A row whose spans were never read is refused, not passed."""
    if v.target_refs is None or v.proof_refs is None:
        raise ValueError(f"{v.name}: the row carries no reference spans (a database bundle must)")
    from dataclasses import replace
    (t, tw), (p, pw) = _sentinel(v.target, v.target_refs), _sentinel(v.proof, v.proof_refs)
    return spelled_constants(replace(v, target=t, proof=p), universe, ambient, written=(tw, pw))


#: The shapes in which a constant can be spelled outside every reference span of a database, each a
#: RECORDED gap. They classify NC-11's hits and never excuse one: a hit in no shape is a defect nobody
#: has recorded, and the database suite fails on it.
UNRECORDED_SHAPES: Final[Mapping[str, str]] = {
    # Lean's info trees, and so `.ilean`, record no reference at these (probed at v4.33.1)
    "aesop_rule": "GAP-M2-036",          # `aesop (add simp foo)`: aesop resolves the rule name itself
    "discharger_arg": "GAP-M2-036",      # `simp (disch := grind [foo])`: elaborated inside simp
    "by_ascription": "GAP-M2-036",       # the type `T` of `(by tac : T)`
    "assumption_type": "GAP-M2-036",     # `‹T›`, which is `(by assumption : T)`
    "pattern_ascription": "GAP-M2-036",  # `have ⟨x, (_ : T)⟩ := …`
    "unrun_alternative": "GAP-M2-036",   # `first | rfl | (simp [foo])`: never elaborated once `rfl` works
    # scmd-bench's render pass
    "notation_front": "GAP-M2-037",      # `HasMFDerivAt[s] …`, `mfderiv% f`: the notation has no span
    "autoparam_tactic": "GAP-M2-038",    # `(h : P := by apply foo)`: tactic syntax inside a type
}


def _in_later_first_alternative(text: str, start: int) -> bool:
    """Is `start` inside the second or a later alternative of the nearest `first | a | b`? Lean runs
    the alternatives in order and stops at the first that succeeds, so a later one may never be
    elaborated. Lexical: two alternative bars at the `first`'s own bracket depth lie between it and
    `start`, and every line between them is indented deeper than the `first`'s."""
    k = _rfind_word(text, "first", start)
    if k < 0:
        return False
    ls = text.rfind("\n", 0, k) + 1
    indent = len(text[ls:k]) - len(text[ls:k].lstrip(" "))
    for line in text[k:start].split("\n")[1:]:
        if line.strip() and len(line) - len(line.lstrip(" ")) <= indent:
            return False
    depth, bars = 0, 0
    for i in range(k + len("first"), start):
        c = text[i]
        if c in "([{⟨":
            depth += 1
        elif c in ")]}⟩":
            depth -= 1
        elif (c == "|" and depth == 0 and text[i - 1] not in "|<"
              and text[i + 1:i + 2] not in ("|", ">")):
            bars += 1
    return bars >= 2


def unrecorded_shape(text: str, start: int, end: int) -> str | None:
    """The recorded gap shape (`UNRECORDED_SHAPES`) of the constant spelled at `text[start:end]`, or
    None. Lexical, and read on the text as stored.

    A `notation_front` is a name glued to the rest of a notation token: `mfderiv[s]`, or one of the
    `%` forms, `mfderiv% f`, `HasMFDerivAt% f x f'`, `TangentSpace% x`, `tangentMap% f` (Mathlib's
    `Geometry/Manifold/Notation.lean`; 196 hits in v5d-mathlibonly, which this function used to file
    as unrecorded). A `%` followed by anything but whitespace is the modulo operator, not this shape.
    The token names the notation; the constant it elaborates to can differ (`mfderiv[s]` is
    `mfderivWithin`)."""
    if end < len(text) and (text[end] == "[" or (
            text[end] == "%" and (end + 1 == len(text) or text[end + 1].isspace()))):
        return "notation_front"
    if _in_later_first_alternative(text, start):
        return "unrun_alternative"
    opened = list(_openers(text, start))
    for k, i in enumerate(opened):
        if text[i] == "‹":
            return "assumption_type"
        if text[i] != "(":
            continue
        inner = text[i + 1:start].lstrip()
        if _aesop_clause_at(text, i):
            return "aesop_rule"
        if re.match(r"disch(?:arger)?\s*:=", inner):
            return "discharger_arg"
        if re.match(r"by\b", inner) and " : " in inner:
            return "by_ascription"
        if re.search(r":=\s*by\b", inner):
            return "autoparam_tactic"
        if (re.match(r"[\w']+\s*:(?!=)", inner) and k + 1 < len(opened)
                and text[opened[k + 1]] == "⟨"):
            return "pattern_ascription"
    return None


@dataclass(frozen=True)
class Unreferenced:
    """One NC-11 hit: a constant a database row spells outside every reference span, where it is in
    the stored text, and the recorded gap shape it has (None: a defect nobody has recorded)."""

    part: str
    token: str
    constant: str
    start: int
    shape: str | None

    @property
    def gap(self) -> str | None:
        return None if self.shape is None else UNRECORDED_SHAPES[self.shape]


def unreferenced_occurrences(v: RowView, universe: NameUniverse,
                             ambient: frozenset[str] = frozenset()) -> list[Unreferenced]:
    """`unreferenced_constants`'s hits, each placed and classified (`unrecorded_shape`)."""
    if v.target_refs is None or v.proof_refs is None:
        raise ValueError(f"{v.name}: the row carries no reference spans (a database bundle must)")
    from dataclasses import replace
    (t, tw), (p, pw) = _sentinel(v.target, v.target_refs), _sentinel(v.proof, v.proof_refs)
    th, ph, _ = _spelled(replace(v, target=t, proof=p), universe, ambient, (tw, pw))
    return [Unreferenced(part, tok, c, s, unrecorded_shape(w.text, s, s + len(tok)))
            for part, hits, w in (("target", th, tw), ("proof", ph, pw)) for tok, c, s in hits]


def database_views(bundle: Mapping[str, Any]) -> list[RowView]:
    """A database bundle's rows (row 7, `tools/corpus/compliance_bundle.py --database`) as `RowView`s
    carrying their reference spans. A row with no proof text (refused, `not_written`) has proof ""
    and proof_refs ()."""
    out = []
    for r in bundle["rows"]:
        if r.get("target") is None:
            continue
        refs = lambda xs: None if xs is None else tuple(Ref(int(a), int(b), int(c), str(k)) for a, b, c, k in xs)
        out.append(RowView(row=int(r["row"]), name=r["name"], module=r["module"],
                           source_name=r["name"].rpartition(".")[2], target=r["target"],
                           proof=r.get("proof") or "", n_pointers=0,
                           target_refs=refs(r.get("target_refs")),
                           proof_refs=refs(r.get("proof_refs")) if r.get("proof") is not None else (),
                           database_id=bundle.get("database_id")))
    return out


def database_name_universe(bundle: Mapping[str, Any]) -> NameUniverse:
    """The slice of the database's name table a database bundle carries, as Article 1's resolver reads it."""
    return NameUniverse(modules=dict(bundle["name_table"]), protected=frozenset(), private_modules={})


def view_token_violations(span_token_counts: Iterable[int]) -> int:
    """Row 7(iii): in a view, one denoting reference span is exactly one reference token. The number
    of spans written as any other number of tokens."""
    return sum(1 for n in span_token_counts if n != 1)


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


#: Article 13's four comment kinds, named as Lean's lexer tells them apart. `line` (`--`) and
#: `block` (`/- … -/`) are whitespace to the parser; `doc` (`/-- … -/`) and `moddoc`
#: (`/-! … -/`) are tokens, the reason `whitespace` stops at them (`Basic.lean:584`).
COMMENT_KINDS: Final[tuple[str, ...]] = ("line", "block", "doc", "moddoc")

#: The next position the comment scan must look at: a comment opener or a literal that can hide
#: one. A `'` is a character literal only at a token start; after an identifier character it is a
#: prime (`h'`), so `_skip_literal` looks behind before treating it as a literal.
_INTERESTING: Final[re.Pattern[str]] = re.compile(r"--|/-|\"|«|'|(?<![\w'!?])r#*\"")
_CHAR_LIT: Final[re.Pattern[str]] = re.compile(
    r"'(?:\\(?:[\\'\"ntr0]|x[0-9a-fA-F]{2}|u\{[0-9a-fA-F]+\})|[^\\'\n])'")


@dataclass(frozen=True)
class CommentSpan:
    """One comment: `text[start:end]`, of one of `COMMENT_KINDS`."""

    start: int
    end: int
    kind: str


def _skip_literal(text: str, i: int) -> int:
    """If a string, raw-string, character or `«name»` literal starts at `i`, where it ends; else `i`.

    An unterminated literal runs to the end of the text, as Lean's lexer would reject it there.
    """
    n = len(text)
    c = text[i]
    if c == '"':
        j = i + 1
        while j < n and text[j] != '"':
            j += 2 if text[j] == "\\" else 1
        return min(j + 1, n)
    if c == "«":
        j = text.find("»", i + 1)
        return n if j < 0 else j + 1
    if c == "'":
        if i and (text[i - 1].isalnum() or text[i - 1] in "_'!?"):
            return i                                  # a prime on an identifier
        m = _CHAR_LIT.match(text, i)
        return m.end() if m else i
    if c == "r":                                      # r"…" / r#"…"#: no escapes inside
        hashes = 0
        while text.startswith("#", i + 1 + hashes):
            hashes += 1
        close = '"' + "#" * hashes
        j = text.find(close, i + 2 + hashes)
        return n if j < 0 else j + len(close)
    return i


def comment_spans(text: str) -> list[CommentSpan]:
    """Every comment in `text`, delimited as Lean's lexer delimits it (Article 13).

    Block, doc and module-doc comments nest (`finishCommentBlock`, `Basic.lean:537`); an
    unterminated one runs to the end of the text, where Lean would raise "unterminated comment" —
    still comment text for this Article's purpose. A text with neither `--` nor `/-` has no comment,
    and returns before any scanning, which is what makes a whole-shard audit cheap.
    """
    if "--" not in text and "/-" not in text:
        return []
    out: list[CommentSpan] = []
    n, i = len(text), 0
    while True:
        m = _INTERESTING.search(text, i)
        if m is None:
            return out
        i = m.start()
        tok = m.group(0)
        if tok == "--":
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(CommentSpan(i, j, "line"))
            i = j
        elif tok == "/-":
            nxt = text[i + 2:i + 3]
            kind = "doc" if nxt == "-" else "moddoc" if nxt == "!" else "block"
            depth, j = 1, i + 2
            while j < n and depth:
                if text.startswith("/-", j):
                    depth += 1
                    j += 2
                elif text.startswith("-/", j):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            out.append(CommentSpan(i, j, kind))
            i = j
        else:
            j = _skip_literal(text, i)
            i = j if j > i else i + 1


def strip_comments(text: str) -> str:
    """`text` with every `comment_spans` span removed — the stripper Article 13(a) names.

    BLANKED, NOT CUT. Every comment character except a newline becomes a space. Then a line the
    comments touched is dropped if it is now blank, and trimmed on the right if it is not. So every
    remaining token keeps its COLUMN, and two tokens on different lines stay on different lines.
    Those are the two facts Lean's layout-sensitive parsers read (`checkColGe`, `withPosition`).

    Cutting a comment out would shift the column of what follows it. `  /- c -/ simp` would move
    `simp` left of its tactic block, and the proof would stop parsing. An untouched blank line is the
    source's own layout and is left alone.

    Grammatical soundness is not elaboration. Removing a doc comment is sound where the grammar
    makes it optional: `declModifiers`, a constructor, `#adaptation_note`. Whether a stripped gold
    still elaborates is a separate question, which the planned re-elaboration test answers.
    """
    spans = comment_spans(text)
    if not spans:
        return text
    chars = list(text)
    newlines = [k for k, c in enumerate(text) if c == "\n"]
    touched: set[int] = set()
    for s in spans:
        for k in range(s.start, s.end):
            if chars[k] != "\n":
                chars[k] = " "
        first = bisect.bisect_left(newlines, s.start)
        last = bisect.bisect_left(newlines, s.end)
        touched.update(range(first, last + 1))
    lines = "".join(chars).split("\n")
    return "\n".join(ln.rstrip() if k in touched else ln for k, ln in enumerate(lines)
                     if not (k in touched and not ln.strip()))


#: A comment body with fewer word characters than this is not judged by `shown_source_comments`:
#: `-- 1` or `-- ok` could occur in the shown text by coincidence, so matching it would count noise.
MIN_JUDGED_WORD_CHARS: Final[int] = 4
#: How much of a body must occur in the shown text. A prefix, not the whole body, so a comment the
#: slot budget cut part-way through is still found; 40 characters of prose do not coincide with code.
SHOWN_PROBE_CHARS: Final[int] = 40
_WORD: Final[re.Pattern[str]] = re.compile(r"\w")


def comment_body(text: str, span: CommentSpan) -> str:
    """The prose of one comment of `text`: its markers removed, its whitespace collapsed to spaces."""
    s = text[span.start:span.end]
    if span.kind == "line":
        s = s[2:]
    else:
        s = s[3:] if span.kind in ("doc", "moddoc") else s[2:]
        if s.endswith("-/"):
            s = s[:-2]
    return " ".join(s.split())


def judged(body: str) -> bool:
    """Whether a comment body is long enough for `shown_source_comments` to judge (see the bound)."""
    return len(_WORD.findall(body)) >= MIN_JUDGED_WORD_CHARS


def shown_source_comments(source: str, shown: str) -> list[CommentSpan]:
    """Comments of `source` whose prose reaches `shown`, found from the SOURCE side (Article 13).

    WHY `comment_spans(shown)` IS NOT ENOUGH. It reads the text the model is shown, and it finds a
    comment by its MARKER. The SOURCE renderer can lose the marker and keep the prose:
    `strip_attributes` (`scmd/lean/verify.py:101`) removes a leading doc comment and `@[…]` blocks
    and stops at anything else, including a `--`. `_from_source` (`scmd/data/premise.py:138`) then
    drops the first whitespace token as "the written name" (:152), and in
    `@[simp high] -- note⏎lemma …` that token is the `--`. The prose ships with no marker, so the
    lexer returns `[]` on it. On corpus_v5c this hid 13,624 slot occurrences and 139 targets from
    amendment row 5's audit (constitution amendment row 6).

    THE RULE, AND WHY IT DOES NOT TRUST THE RENDERER. This function does not re-run or re-derive the
    renderer: re-deriving it would share any mistake it made. It lexes the SOURCE with Lean's own
    grammar (`comment_spans`) and asks of each comment one question about the OUTPUT: does the start
    of its prose occur in the text the model is shown? Whitespace is collapsed on both sides, because
    the renderer flattens it. What must match is the prose's first `SHOWN_PROBE_CHARS` characters, or
    all of it if shorter. A prefix still finds a comment that the slot budget truncated part-way.
    - One mechanism gets a second probe: a body beginning `@[` (the source `--@[simps]`) is also
      matched without its `@`. `_from_source`'s name drop stops at `[`, so the slot begins `[simps]`.
    - A body under `MIN_JUDGED_WORD_CHARS` word characters is never matched. `judged` names them,
      so a caller can count them rather than lose them.

    What it cannot see:
    - a comment cut within its first `SHOWN_PROBE_CHARS` characters whose marker was also eaten;
    - a comment whose prose names a constant the stream shows as a pointer. Pointers never reach a
      slot, so only a target can lose a comment this way.
    Both make it an undercount. An overcount would need a comment's opening prose to recur verbatim
    in the code shown. `tools/corpus/comment_audit.py` measures that rate. It counts every leading
    doc comment (which the renderer always strips) that matches while nothing else explains the
    match (`unexplained_leading_doc`). It was 0 on corpus_v5c: all 337 leading-doc matches there
    were classes whose field docstring repeats the class's prose, and was itself shown.
    """
    spans = comment_spans(source)
    if not spans:
        return []
    flat = " ".join(shown.split())
    out = []
    for s in spans:
        body = comment_body(source, s)
        if not judged(body):
            continue
        probe = body[:SHOWN_PROBE_CHARS]
        if probe in flat or (probe.startswith("@[") and probe[1:] in flat):
            out.append(s)
    return out


@dataclass
class Commented:
    """Article 13's finding for one row: `(kind, first 60 characters)` per comment, per stream."""

    target: list[tuple[str, str]] = field(default_factory=list)
    proof: list[tuple[str, str]] = field(default_factory=list)
    slots: list[tuple[str, str]] = field(default_factory=list)

    @property
    def n(self) -> int:
        return len(self.target) + len(self.proof) + len(self.slots)


def _found(text: str) -> list[tuple[str, str]]:
    return [(s.kind, text[s.start:s.end][:60]) for s in comment_spans(text)]


def comment_text(v: RowView) -> Commented:
    """Article 13: comment text in any stream the row shows — target, proof, and every slot.

    A view with `slots=None` has its slots unread. The TEST refuses such a bundle; this function
    reports what it can see, and `Commented.slots` stays empty.
    """
    return Commented(target=_found(v.target), proof=_found(v.proof),
                     slots=[f for s in (v.slots or ()) for f in _found(s)])


#: The `CARD.json` field Article 13(a)2 requires of a tokenizer: the comment policy of the text it
#: was fit to, the function that stripped it, and the sha256 of the stripped text.
FIT_TEXT_POLICY: Final[str] = "stripped"
_SHA256: Final[re.Pattern[str]] = re.compile(r"[0-9a-f]{64}")


def tokenizer_fit_violation(card: Mapping[str, Any]) -> str | None:
    """Article 13(a)2: why a tokenizer's card does not certify a comment-free fit text, or None.

    A card that records no `fit_text` is a violation, not an unknown. Every artifact trained before
    amendment row 5 read whole source files through `scmd.tok.train_bpe`, so absence has one reading.
    """
    fit = card.get("fit_text")
    if not isinstance(fit, Mapping):
        return "the card records no fit_text (the tokenizer was fit to whole source files)"
    if fit.get("comments") != FIT_TEXT_POLICY:
        return f"fit_text.comments is {fit.get('comments')!r}, not {FIT_TEXT_POLICY!r}"
    if not fit.get("stripper"):
        return "fit_text names no stripper"
    if not (isinstance(fit.get("sha256"), str) and _SHA256.fullmatch(fit["sha256"])):
        return "fit_text records no sha256 of the stripped text"
    return None


CORE_MODULES: Final[tuple[str, ...]] = ("Init.", "Std.", "Lean.")


def _is_core(universe: NameUniverse, const: str) -> bool:
    m = universe.module_of(const) or universe.private_modules.get(const) or ""
    return m.startswith(CORE_MODULES)


def summarise(views: Sequence[RowView], universe: NameUniverse) -> dict[str, object]:
    """Per-Article counts over a set of rows — the figures a compliance report states."""
    spelled = [spelled_constants(v, universe) for v in views]
    commented = [comment_text(v) for v in views]
    slotted = [c for v, c in zip(views, commented) if v.slots is not None]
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
        "art13_rows_comment_in_target": sum(1 for c in commented if c.target),
        "art13_rows_comment_in_proof": sum(1 for c in commented if c.proof),
        # None, not 0, when no view carries its slots: an unread stream is not a clean one.
        "art13_rows_comment_in_slot": (sum(1 for c in slotted if c.slots)
                                       if slotted else None),
    }
