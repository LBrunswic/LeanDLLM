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


def sentinel_spans(text: str, refs: Sequence[Any]) -> str:
    """`text` with every reference span (outermost first, nested ones inside it) replaced by
    `POINTER_SENTINEL`: what remains is what the text SPELLS outside its references."""
    out, at = [], 0
    for r in sorted(refs, key=lambda r: (r.start, -r.end)):
        if r.start < at:
            continue
        out.append(text[at:r.start])
        out.append(POINTER_SENTINEL)
        at = r.end
    out.append(text[at:])
    return "".join(out)


def unreferenced_constants(v: RowView, universe: NameUniverse,
                           ambient: frozenset[str] = frozenset()) -> Spelled:
    """Row 7(i), negative control NC-11: a constant SPELLED in a database row's statement or proof
    outside every reference span. Every span is replaced by the sentinel, then Article 1's resolver
    reads what is left (`spelled_constants`). It is the same lower bound as Article 1's: no
    elaborator, the row's own scope. A row whose spans were never read is refused, not passed."""
    if v.target_refs is None or v.proof_refs is None:
        raise ValueError(f"{v.name}: the row carries no reference spans (a database bundle must)")
    from dataclasses import replace
    return spelled_constants(replace(v, target=sentinel_spans(v.target, v.target_refs),
                                     proof=sentinel_spans(v.proof, v.proof_refs)), universe, ambient)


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
