"""From text to cst2k's base symbols: Lean's lexemes, each classified by what Lean says it is
(tokenizer proposal §4.5, under the v5e rulings of 2026-10-03/04).

WHAT A TEXT BECOMES
───────────────────
A text is a sequence of SYMBOLS. Each is a string key; its first character is its class:

| key           | class            | what |
|---------------|------------------|------|
| `P`           | hole             | a constant: a DENOTING reference span (field-notation suffix pieces included, Q2). Not a row: assembly fills it with a pointer, a core token, an index token or `⟨self⟩` (design §4) |
| `x` + name    | local            | a canonical local `x₀…x₆₃`, `h₀…h₆₃` (Article 4), by the binder table |
| `s` + text    | syntax           | a token of the table, an identifier-shaped syntax word (a tactic name, a universe name, a label, a named argument, an option: D6's declared vocabulary), or one character no token starts |
| `n` + char    | numeral char     | one character of a numeral or a field index, spelled one per symbol (§3.2) |
| `l` + width   | layout           | a line break plus the next line's indentation (`↵n`) |
| `_`           | space            | one within-line space that the next rule does not imply |
| `g`           | glue             | NO space where the next rule would imply one (an escaped name followed by a name) |

Names never reach a symbol (ruling Q2, 2026-10-03): a constant leaves this module as a hole that
carries its constant id; only syntax is spelled.

WHITESPACE IS BYTE-EXACT, AND ONE SPACE IS FREE
───────────────────────────────────────────────
The plan keeps within-line spaces byte for byte (the proposal had dropped them, §4.6). Most of
them cost nothing here: between two lexemes that would fuse without it (two names, a keyword and a
name, a name and a numeral: `f x`, `fun x₀`, `at h₀`, `x ^ 2`), Lean's lexer NEEDS one space, so
one space there carries no information and is implied (`implied_space`). The test is on symbol
classes alone, so a decoder applies it without the names: the left symbol is a whole identifier-
shaped lexeme (a hole, a local, or a syntax symbol made only of identifier characters), and the right
one starts like an identifier (or is a numeral's first digit). Lean then reads the pair as ONE
identifier unless something separates them, so a text always has at least one space there; every
further space is a `_`, and a zero-space pair (possible only after an escaped `«name»`) is a `g`.
Every other space is a `_`, and BPE merges it with its neighbours (`␣:=␣`).

Line breaks are layout symbols `l<n>`, the S4 codec's `↵n` (§4.6), in every stream. Spaces at a
line's end (a blanked comment leaves them) are `_`s before the break; a blank line is a break of
its own. A width above `MAX_LAYOUT` is written as the widest break plus `_`s, so no row is refused
for it and the symbol set stays closed.

CLASSIFYING AN IDENTIFIER, IN PRIORITY ORDER (§4.5)
──────────────────────────────────────────────────
1. A denoting reference span covering the piece is a HOLE. A span is trimmed to the identifier
   pieces inside it (a render's head span carries `.{u}` universes, a proof's an `@`), and must
   cover whole pieces of one identifier, else the row is refused (`span_misaligned`).
2. A local of the binder table (a span the caller marks, or a name the text binds) is its index
   row; a non-canonical one refuses (`noncanonical_local`) unless it is a machine name the render
   pass made (`x_scmdb0`, `inst_scmdb0`: binders the delaborator names inside an inferred type),
   which keep a row of their own (`local_machine`).
3. Otherwise it is SYNTAX, and only at a position Lean's grammar reads as syntax, which `WORD_CLASSES`
   names: a universe level, a named argument's or a field's label, an option, a notation the table
   does not hold, a tactic's head word, a case alternative or tag, an rcases pattern word. The
   position comes from the database's own records where it has them (tactic spans, label spans),
   and from the lexemes around it where it does not (`(x :=`, `Type u`, `.{u}`).
4. Anything else refuses the row, `unresolved_identifier` (CONST:272-274). No unresolved identifier
   is ever taken for a local or for syntax.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Final, Iterable, Sequence

from scmd.tok.cst.lex import (CHAR, FIELD_IDX, ID_BEGIN_ESCAPE, IDENT, NUM, TOKEN,
                              Lexeme, LexRefusal, Matcher, gaps, is_id_first, is_id_rest,
                              is_identifier_shaped, lex)

# ══ symbol keys ═══════════════════════════════════════════════════════════════════════════════════

HOLE: Final[str] = "P"
SPACE: Final[str] = "_"
GLUE: Final[str] = "g"
SYNTAX: Final[str] = "s"
LOCAL: Final[str] = "x"
NUMERAL: Final[str] = "n"
LAYOUT: Final[str] = "l"

#: The widest line break with a row of its own (§3.1: "n ≤ 64"); a wider one is that break plus
#: spaces, which keeps every row representable.
MAX_LAYOUT: Final[int] = 64

#: Article 4's canonical local, and the universe-parameter rows the proposal reserved (`u₀…u₇`).
CANONICAL_LOCAL: Final[re.Pattern[str]] = re.compile(r"[xh][₀₁₂₃₄₅₆₇₈₉]+")
#: The binders the render pass names in printed syntax (scmd-bench FORMAT.md, "Renders": a local
#: that is "neither canonical nor a machine `_scmdb` name" is refused by the database itself).
MACHINE_LOCAL: Final[re.Pattern[str]] = re.compile(r"[A-Za-z']+_scmdb[0-9]+")

#: Locals Lean binds under a fixed name the source never writes at the binder: an anonymous `have`,
#: `suffices` or `show … from` binds `this`. The canonical rename does not touch it (it renames
#: WRITTEN binder names), so it keeps a row of its own.
SPECIAL_LOCALS: Final[frozenset[str]] = frozenset({"this"})

_SUB = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")


def local_index(name: str) -> int:
    """`x₁₂` -> 12."""
    return int(name[1:].translate(_SUB))


# word classes: the positions at which an identifier-shaped lexeme is syntax (rule 3)
UNIVERSE: Final[str] = "universe"        # `Type u`, `Sort (max u v)`, `c.{u, v}`
NAMED_ARG: Final[str] = "named_arg"      # `(α := x₀)`: a callee's binder name (D6)
LABEL: Final[str] = "label"              # a field or alternative label the database tags (D6)
OPTION: Final[str] = "option"            # a tactic configuration option (`simp +contextual`)
NOTATION: Final[str] = "notation"        # a notation word the token table does not hold here
AUXLOCAL: Final[str] = "auxlocal"        # a `where`/`let rec` helper the proof defines
TACTIC: Final[str] = "tactic"            # a tactic's head word, at a tactic record's start
CASE: Final[str] = "case"                # `| zero =>`, `case inl =>`, `next =>`: a goal's tag
PATTERN: Final[str] = "pattern"          # an rcases pattern word (`rfl`)
KEYWORD: Final[str] = "keyword"          # a non-reserved keyword of a tactic (`only`, `says`)
SIMPSET: Final[str] = "simpset"          # a simp set or simproc named in a simp list (`simp [field]`)
NAMESPACE: Final[str] = "namespace"      # `open Classical in`: an `open` names namespaces, no constant
WORD_CLASSES: Final[tuple[str, ...]] = (UNIVERSE, NAMED_ARG, LABEL, OPTION, NOTATION, AUXLOCAL,
                                        TACTIC, CASE, PATTERN, KEYWORD, SIMPSET, NAMESPACE)

#: Modifiers of a `grind` lemma list (`grind [cases List, ← foo, intro Bar]`): syntax there.
GRIND_WORDS: Final[frozenset[str]] = frozenset({
    "cases", "intro", "ext", "inj", "usr", "gen", "eager", "funCC", "norm", "unfold", "simp",
    "symm", "elim"})

#: Tactics whose `[…]` list may name a simp set or a simproc, which is an attribute and no constant:
#: a name there that no reference explains is that (`simp [parity_simps]`, `simp [field]`).
SIMP_FAMILY: Final[tuple[str, ...]] = ("simp", "dsimp", "simpa", "simp_all", "simp_rw", "field_simp",
                                       "norm_num", "push_cast", "simp?", "simp_all?", "simpa?",
                                       "dsimp?", "norm_cast", "ring_nf", "zify", "qify", "push_neg",
                                       "rify", "lift_lets", "simp_intro", "aesop", "grind",
                                       "fun_prop", "positivity", "bound", "measurability",
                                       "continuity", "fin_cases", "decide", "omega", "linarith",
                                       "nlinarith", "polyrith", "gcongr")

#: Non-reserved keywords: atoms tactic syntax writes `&"word"`, which the token table never holds.
#: Each is syntax only inside a tactic record (a proof), never in a term.
NONRESERVED: Final[frozenset[str]] = frozenset({"only", "says"})

#: rcases pattern words (Mathlib `rcasesPat`): `rfl` substitutes, it names no constant there.
PATTERN_WORDS: Final[frozenset[str]] = frozenset({"rfl"})

#: Tactic records whose start is not a tactic's head word: wrappers, sequences, rule elements,
#: and the tokens Lean records as their own nodes.
_NOT_A_HEAD: Final[frozenset[str]] = frozenset({
    "null", "by", "Lean.Parser.Term.byTactic", "Lean.Parser.Term.byTactic'",
    "Lean.Parser.Tactic.tacticSeq", "Lean.Parser.Tactic.tacticSeq1Indented",
    "Lean.Parser.Tactic.tacticSeqBracketed", "Lean.cdot", "Lean.cdotTk"})

#: Refusal reasons this module adds to `lex.REFUSALS`.
UNRESOLVED: Final[str] = "unresolved_identifier"
MISALIGNED: Final[str] = "span_misaligned"
NONCANONICAL: Final[str] = "noncanonical_local"
LOCAL_OVERFLOW: Final[str] = "local_overflow"
SYMBOL_REFUSALS: Final[tuple[str, ...]] = (UNRESOLVED, MISALIGNED, NONCANONICAL, LOCAL_OVERFLOW)

#: Local index caps (proposal §3.1, Q11): 64 data and 64 proof locals per text.
LOCAL_CAP: Final[int] = 64

#: A6's dynamic locals (X-083 phase 2, the handoff's step 3; `cst2k_v6dv`): no local is a row of its
#: own. Each local occurrence keeps its NAME in the symbol stream (so the view can resolve its binder
#: while it builds, and write the link), and is ENCODED as one of three placeholder rows by kind (D1:
#: the kind is the entity's attribute; the identity travels in the view's links, never in the id):
#: a term local, a hypothesis (`h…`, `this`), or a `where`/`let rec` helper the proof defines
#: (`auxlocal`, V-4, kind constant). The keys cannot collide with a real local's: a canonical name
#: carries an index, a machine name `_scmdb`, and `this` is spelled out.
DYN_TERM: Final[str] = "x"
DYN_HYP: Final[str] = "h"
DYN_AUX: Final[str] = "a"
DYN_LOCAL_KEYS: Final[tuple[str, ...]] = ("x" + DYN_TERM, "x" + DYN_HYP, "x" + DYN_AUX)


def dyn_local_key(name: str) -> str:
    """The placeholder row a local named `name` encodes as under dynamic locals."""
    if name == DYN_AUX:
        return "x" + DYN_AUX
    if name[:1] == "h" or name == "this":
        return "x" + DYN_HYP
    return "x" + DYN_TERM


class SymbolRefusal(ValueError):
    """The text cannot be written in cst2k's symbols without spelling or guessing. `reason` is one of
    `lex.REFUSALS` or `SYMBOL_REFUSALS`."""

    def __init__(self, reason: str, pos: int, detail: str = ""):
        super().__init__(f"{reason} at {pos}" + (f": {detail}" if detail else ""))
        self.reason = reason
        self.pos = pos
        self.detail = detail


@dataclass(frozen=True, slots=True)
class Ref:
    """A reference span `[start, end)` in code points naming `const_id` as `kind` (the view's `Ref`
    has the same four fields and is accepted as is)."""

    start: int
    end: int
    const_id: int
    kind: str


#: The denoting reference kinds (amendment row 7; `scmd.data.view.source.DENOTING`). A render's
#: `head`/`head_abbrev` spans are accepted under their raw names too.
DENOTING: Final[frozenset[str]] = frozenset({"term", "field_notation", "leading_dot", "alias",
                                             "head", "head_abbrev"})
#: Non-denoting kinds whose identifier text is syntax of the matching word class.
_SPAN_WORD: Final[dict[str, str]] = {"label": LABEL, "option": OPTION, "notation": NOTATION,
                                     "auxlocal": AUXLOCAL}


@dataclass
class Symbols:
    """One text in symbols. `holes[i] = (index into keys, const_id)`, in order; `hole_text[i]` is
    the hole's written text (a decoder of real output prints names instead). `word_class` maps the
    index of each syntax word (an identifier-shaped lexeme the table does not hold as a token) to its
    class."""

    keys: list[str]
    holes: list[tuple[int, int]] = field(default_factory=list)
    hole_text: list[str] = field(default_factory=list)
    word_class: dict[int, str] = field(default_factory=dict)
    #: per symbol, its `[start, end)` in the text (spaces and breaks included): span alignment reads it
    offs: list[tuple[int, int]] = field(default_factory=list)


def _norm_refs(refs: Iterable[Any]) -> list[Ref]:
    out = []
    for r in refs:
        if isinstance(r, Ref):
            out.append(r)
        elif hasattr(r, "start"):
            out.append(Ref(int(r.start), int(r.end), int(r.const_id), str(r.kind)))
        else:
            s, e, c, k = r
            out.append(Ref(int(s), int(e), int(c), str(k)))
    return out


# ══ the forced space ══════════════════════════════════════════════════════════════════════════════


def _syntax_left(text: str) -> bool:
    return is_identifier_shaped(text) or (
        bool(text) and is_id_first(text[0]) and "." in text
        and all(is_id_rest(c) or c == "." for c in text) and not text.endswith("."))


def ends_like_identifier(key: str) -> bool:
    """The left half of `implied_space`: a whole lexeme Lean's identifier scan reads to its end."""
    c = key[0]
    if c == HOLE or c == LOCAL:
        return True
    if c == SYNTAX:
        return _syntax_left(key[1:])
    return False


def starts_like_identifier(key: str, prev: str | None = None) -> bool:
    """The right half: a lexeme an identifier scan would run into (a numeral's first digit too)."""
    c = key[0]
    if c == HOLE or c == LOCAL:
        return True
    if c == SYNTAX:
        t = key[1:]
        return bool(t) and (is_id_first(t[0]) or t[0] == ID_BEGIN_ESCAPE)
    if c == NUMERAL:
        return key[1:].isdigit() and not (prev is not None and prev[0] == NUMERAL)
    return False


def implied_space(left: str, right: str) -> bool:
    """One space between `left` and `right` that the decoder writes without a symbol."""
    return ends_like_identifier(left) and starts_like_identifier(right, left)


# ══ classification ════════════════════════════════════════════════════════════════════════════════


def _universe_positions(text: str, lexemes: Sequence[Lexeme]) -> set[int]:
    """Indices of IDENT lexemes that are universe LEVELS: after `Type`/`Sort` (a level name, or a
    parenthesised level), and anywhere inside `.{ … }` (an explicit universe instantiation)."""
    out: set[int] = set()
    i, n = 0, len(lexemes)
    while i < n:
        lx = lexemes[i]
        t = text[lx.start:lx.end]
        if lx.kind == TOKEN and t == ".{":
            depth, j = 1, i + 1
            while j < n and depth:
                tj = text[lexemes[j].start:lexemes[j].end]
                if lexemes[j].kind == TOKEN:
                    if tj in ("{", ".{", "(", "["):
                        depth += 1
                    elif tj in ("}", ")", "]"):
                        depth -= 1
                elif lexemes[j].kind == IDENT:
                    out.add(j)
                j += 1
            i += 1
            continue
        if lx.kind == TOKEN and t in ("Type", "Sort") and i + 1 < n:
            nx = lexemes[i + 1]
            tn = text[nx.start:nx.end]
            if nx.kind == IDENT:
                out.add(i + 1)
            elif nx.kind == TOKEN and tn == "(":
                depth, j = 1, i + 2
                while j < n and depth:
                    tj = text[lexemes[j].start:lexemes[j].end]
                    if lexemes[j].kind == TOKEN:
                        if tj == "(":
                            depth += 1
                        elif tj == ")":
                            depth -= 1
                    elif lexemes[j].kind == IDENT:
                        out.add(j)
                    j += 1
        i += 1
    return out


def _named_arg_positions(text: str, lexemes: Sequence[Lexeme]) -> set[int]:
    """`(name := e)`: the label of a named argument (or of a tactic's configuration item)."""
    out = set()
    for i in range(1, len(lexemes) - 1):
        a, b, c = lexemes[i - 1], lexemes[i], lexemes[i + 1]
        if (b.kind == IDENT and len(b.pieces) == 1 and a.kind == TOKEN and text[a.start:a.end] == "("
                and c.kind == TOKEN and text[c.start:c.end] == ":="):
            out.add(i)
    return out


#: What may precede a structure-instance field's label: `{ f := …`, `, g := …`, `{ s with f := …`,
#: `where f := …`, or a line break inside a multi-line instance.
_FIELD_BEFORE: Final[frozenset[str]] = frozenset({"{", ",", "with", "where"})


def _field_label_positions(text: str, lexemes: Sequence[Lexeme]) -> set[int]:
    """`{ toFun := f, map_one' := h }` and `where toFun := …`: a field's label, which names the
    structure's field and no constant the text uses (D6). The database tags some of them (`label`
    spans); a print of a structure instance leaves the rest untagged."""
    out = set()
    for i in range(len(lexemes) - 1):
        b, c = lexemes[i], lexemes[i + 1]
        if not (b.kind == IDENT and len(b.pieces) == 1 and c.kind == TOKEN
                and text[c.start:c.end] == ":="):
            continue
        if i == 0:
            continue
        a = lexemes[i - 1]
        ta = text[a.start:a.end]
        if ta in _FIELD_BEFORE or "\n" in text[a.end:b.start]:
            out.add(i)
    return out


#: The words of an `aesop` clause, `aesop (add safe apply foo) (erase bar)`; the rule names in it are
#: references (scmd-bench resolves them, GAP-M2-036), the words are syntax.
AESOP_WORDS: Final[frozenset[str]] = frozenset({
    "add", "erase", "rule_sets", "config", "simp_config", "safe", "unsafe", "norm", "simp", "unfold",
    "destruct", "constructors", "cases", "cases_or", "forward", "apply", "tactic", "terminal",
    "dsimp"})


def _after_by(text: str, lexemes: Sequence[Lexeme]) -> set[int]:
    """The identifier right after `by`, `;` or `<;>`: a tactic's first word. A render has no tactic
    records, and an auto-parameter's tactic (`(h : P := by intros; rfl)`) is printed in it."""
    return {i for i in range(1, len(lexemes)) if lexemes[i].kind == IDENT
            and lexemes[i - 1].kind == TOKEN
            and text[lexemes[i - 1].start:lexemes[i - 1].end] in ("by", ";", "<;>")}


def _open_namespaces(text: str, lexemes: Sequence[Lexeme]) -> set[int]:
    """`open Foo Bar in …`, `open scoped Classical in …`: the namespaces an `open` names, up to its
    `in` (NC-11's `open … in` shape)."""
    out = set()
    for i, lx in enumerate(lexemes):
        if lx.kind == TOKEN and text[lx.start:lx.end] == "open":
            j = i + 1
            while j < len(lexemes):
                lj = lexemes[j]
                tj = text[lj.start:lj.end]
                if lj.kind == IDENT:
                    out.add(j)
                elif not (lj.kind == TOKEN and tj == "scoped"):
                    break
                j += 1
    return out


def _glued_options(text: str, lexemes: Sequence[Lexeme]) -> set[int]:
    """`let +nondep x := …`, `simp +contextual`, `decide -kernel`: a configuration item written
    `+opt`/`-opt` right after a keyword or a tactic word (the identifier glued to its sign)."""
    out = set()
    for i in range(2, len(lexemes)):
        sgn, b = lexemes[i - 1], lexemes[i]
        if not (b.kind == IDENT and len(b.pieces) == 1 and sgn.kind == TOKEN
                and text[sgn.start:sgn.end] in ("+", "-") and sgn.end == b.start):
            continue
        a = lexemes[i - 2]
        if a.end < sgn.start and is_identifier_shaped(text[a.start:a.end]):
            out.add(i)
    return out


def _discharger_values(text: str, lexemes: Sequence[Lexeme]) -> set[int]:
    """`(disch := positivity)`, `(discharger := norm_num)`: the value is a tactic."""
    out = set()
    for i in range(3, len(lexemes)):
        if (lexemes[i].kind == IDENT and text[lexemes[i - 1].start:lexemes[i - 1].end] == ":="
                and text[lexemes[i - 2].start:lexemes[i - 2].end] in ("disch", "discharger")
                and text[lexemes[i - 3].start:lexemes[i - 3].end] == "("):
            out.add(i)
    return out


def _with_bar(text: str, lexemes: Sequence[Lexeme]) -> set[int]:
    """`induction x using r with | mk x₁`: an alternative's name right after `with |` (an
    alternative may omit its `=> tac`, so no `| … =>` record wraps it)."""
    return {i for i in range(2, len(lexemes)) if lexemes[i].kind == IDENT
            and text[lexemes[i - 1].start:lexemes[i - 1].end] == "|"
            and text[lexemes[i - 2].start:lexemes[i - 2].end] == "with"}


def _mvar_names(text: str, lexemes: Sequence[Lexeme]) -> set[int]:
    """`?h`: a named metavariable, a goal's tag (`case h =>` selects it), no constant."""
    return {i for i in range(1, len(lexemes)) if lexemes[i].kind == IDENT
            and lexemes[i - 1].kind == TOKEN and text[lexemes[i - 1].start:lexemes[i - 1].end] == "?"
            and lexemes[i - 1].end == lexemes[i].start}


def _listed(text: str, lexemes: Sequence[Lexeme]) -> set[int]:
    """An identifier that is an element of a `[…]` list (`[a, b]`, `[← a]`, `[↓a]`, `[-a]`)."""
    out = set()
    for i in range(1, len(lexemes) - 1):
        if lexemes[i].kind != IDENT:
            continue
        j = i - 1
        while j >= 0 and lexemes[j].kind == TOKEN and text[lexemes[j].start:lexemes[j].end] in ("←", "↓", "-", "<-"):
            j -= 1
        if j < 0 or lexemes[j].kind != TOKEN or text[lexemes[j].start:lexemes[j].end] not in ("[", ","):
            continue
        nx = lexemes[i + 1]
        if nx.kind == TOKEN and text[nx.start:nx.end] in (",", "]"):
            out.add(i)
    return out


def _case_tag_positions(text: str, lexemes: Sequence[Lexeme]) -> set[int]:
    """`case tag x y =>`, `case' tag =>`, `case t₁ | t₂ =>`: the tags, before any binder of theirs is a
    local (`case`'s binders are renamed, so a canonical name there is a local and is classified as
    one before this is asked)."""
    out = set()
    n = len(lexemes)
    for i, lx in enumerate(lexemes):
        if lx.kind in (TOKEN, IDENT) and text[lx.start:lx.end] in ("case", "case'", "next"):
            j = i + 1
            while j < n:
                lj = lexemes[j]
                tj = text[lj.start:lj.end]
                if lj.kind == IDENT:
                    out.add(j)
                elif not (lj.kind == TOKEN and tj in ("|", "_", "@")):
                    break
                j += 1
    return out


@dataclass
class Context:
    """What a text's classification may read besides the text: the caller's facts (§3's `locals`,
    and for a proof its tactic records)."""

    #: local occurrences the binder table places, `(start, end)`
    local_spans: frozenset[tuple[int, int]] = frozenset()
    #: names the text's binder table binds (canonical, or a render's machine names)
    bound: frozenset[str] = frozenset()
    #: a proof's tactic records `(start, end, syntax kind)`
    tactics: Sequence[tuple[int, int, str]] = ()


def _context(locals_: Iterable[Any] | None, tactics: Sequence[tuple[int, int, str]] | None) -> Context:
    spans, names = set(), set()
    for x in locals_ or ():
        if isinstance(x, str):
            names.add(x)
        else:
            s, e, *rest = x
            spans.add((int(s), int(e)))
            if rest and isinstance(rest[0], str):
                names.add(rest[0])
    return Context(frozenset(spans), frozenset(names), tuple(tactics or ()))


def _tactic_heads(tactics: Sequence[tuple[int, int, str]]) -> tuple[set[int], list[tuple[int, int]]]:
    heads, spans = set(), []
    for s, e, k in tactics:
        if k in _NOT_A_HEAD or k.startswith("«"):
            continue
        heads.add(s)
        spans.append((s, e))
    return heads, spans


def _case_alternatives(text: str, tactics: Sequence[tuple[int, int, str]]) -> list[tuple[int, int]]:
    """An `induction`/`cases` alternative's `| … =>` (Lean's `evalAlt` wraps each in a `null` record);
    the same rule as `scmd.data.view.source.case_label_spans`."""
    out = []
    for s, e, k in tactics:
        if k == "null":
            t = text[s:e].strip()
            if t.startswith("|") and t.endswith("=>"):
                out.append((s, e))
    return out


def _within(spans: Sequence[tuple[int, int]], s: int, e: int) -> bool:
    return any(a <= s and e <= b for a, b in spans)


#: Tokens a denoting span may carry in front of its name, which stay syntax: an explicit `@`, a
#: leading dot (`.mk`, the `dotIdent` span covers its dot).
_SPAN_PREFIX: Final[frozenset[str]] = frozenset({"@", "."})


def _holes(text: str, lexemes: Sequence[Lexeme],
           den: Sequence[tuple[int, int, int]]) -> dict[int, tuple[int, int]]:
    """Each denoting span `(start, end, const)` trimmed to the name it denotes: `{piece start:
    (name end, const)}`. A span may carry, besides its name, a prefix token (`_SPAN_PREFIX`) and a
    universe instantiation `.{…}` after it (a render's head span does); both stay syntax. The name is
    whole pieces of ONE identifier (or one identifier-shaped token, which a scope the caller opened
    too wide lexed as a keyword). Anything else is `span_misaligned`."""
    import bisect
    lstarts = [lx.start for lx in lexemes]
    out: dict[int, tuple[int, int]] = {}
    for s, e, c in den:
        i = bisect.bisect_right(lstarts, s) - 1
        if i < 0 or lexemes[i].end <= s:
            i += 1
        # skip prefix tokens inside the span
        while (i < len(lexemes) and lexemes[i].kind == TOKEN and lexemes[i].start >= s
               and lexemes[i].end <= e and text[lexemes[i].start:lexemes[i].end] in _SPAN_PREFIX
               and not is_identifier_shaped(text[lexemes[i].start:lexemes[i].end])):
            i += 1
        if i >= len(lexemes) or lexemes[i].start >= e:
            continue                                   # nothing nameable inside: syntax only
        lx = lexemes[i]
        if lx.kind == IDENT:
            inside = [(ps, pe) for ps, pe in lx.pieces if s <= ps and pe <= e]
            if not inside or any(ps < s < pe or ps < e < pe for ps, pe in lx.pieces):
                raise SymbolRefusal(MISALIGNED, s, f"span [{s}, {e}) cuts a name")
            a, b = inside[0][0], inside[-1][1]
        elif lx.kind == TOKEN and s <= lx.start and lx.end <= e and is_identifier_shaped(
                text[lx.start:lx.end]):
            a, b = lx.start, lx.end
        elif lx.kind == FIELD_IDX and s == lx.start and lx.end == e:
            a, b = lx.start, lx.end                    # `h.2`: a numeric projection denotes too
        else:
            raise SymbolRefusal(MISALIGNED, s, f"span [{s}, {e}) starts on no name")
        # what follows the name inside the span may only be a universe instantiation
        j = i + 1
        if b < e and j < len(lexemes) and lexemes[j].start < e:
            if not (lexemes[j].kind == TOKEN and text[lexemes[j].start:lexemes[j].end] == ".{"
                    and lexemes[j].start == b):
                raise SymbolRefusal(MISALIGNED, s, f"span [{s}, {e}) covers more than a name")
            depth, j = 1, j + 1
            while j < len(lexemes) and depth:
                t = text[lexemes[j].start:lexemes[j].end]
                if lexemes[j].kind == TOKEN and t in ("{", ".{"):
                    depth += 1
                elif lexemes[j].kind == TOKEN and t == "}":
                    depth -= 1
                j += 1
            if lexemes[j - 1].end != e:
                raise SymbolRefusal(MISALIGNED, s, f"span [{s}, {e}) ends inside its universes")
        if a in out and out[a] != (b, c):
            raise SymbolRefusal(MISALIGNED, s, "two denoting spans on one name")
        out[a] = (b, c)
    return out


def symbolise(text: str, refs: Iterable[Any] = (), locals_: Iterable[Any] | None = None, *,
              matcher: Matcher, tactics: Sequence[tuple[int, int, str]] | None = None,
              notation_words: frozenset[str] = frozenset(), local_cap: int | None = LOCAL_CAP,
              aux_as_local: bool = False, inserts: Sequence[tuple[int, str]] = ()) -> Symbols:
    """`text` as cst2k symbols (module docstring). `refs` are its reference spans (denoting and not),
    `locals_` its binder table's view (`(start, end, name)` occurrences and/or bound names), `matcher`
    the token table its scope opens, `tactics` a proof's tactic records. Raises `SymbolRefusal`.

    A6's dynamic locals (`cst2k_v6dv`) pass `local_cap=None` (D7: one capacity, the view's |D|; no
    per-text cap), `aux_as_local=True` (a `where`/`let rec` helper's name, `auxlocal`, becomes the local
    `DYN_AUX` instead of a refused word: V-4), and `inserts`: `(offset, key)` symbols of width 0 placed at
    `offset` (after the whitespace there, before the lexeme), in the order given at one offset: V-3's
    declaration token for an anonymous binder (`this`, key `xthis`) at its anchor, the `:`/`:=` or the
    first binder, followed by a `s:` for a colon-less `suffices P by …` (its anchor is the type)."""
    pend = sorted(((int(o), j, str(k)) for j, (o, k) in enumerate(inserts)))
    if pend and (pend[0][0] < 0 or pend[-1][0] > len(text)):
        raise ValueError(f"an insertion outside the text: {pend}")
    if any(k[:1] not in (LOCAL, SYNTAX) for _o, _j, k in pend):
        raise ValueError(f"an insertion is a local or a syntax symbol: {pend}")
    try:
        lexemes = lex(text, matcher)
    except LexRefusal as e:
        raise SymbolRefusal(e.reason, e.pos, str(e)) from None
    ctx = _context(locals_, tactics)
    rs = _norm_refs(refs)
    den = sorted({(r.start, r.end, r.const_id) for r in rs if r.kind in DENOTING})
    other = [(r.start, r.end, _SPAN_WORD[r.kind]) for r in rs if r.kind in _SPAN_WORD]
    univ = _universe_positions(text, lexemes)
    named = _named_arg_positions(text, lexemes)
    fields = _field_label_positions(text, lexemes)
    tags = _case_tag_positions(text, lexemes)
    heads, tactic_spans = _tactic_heads(ctx.tactics)
    alts = _case_alternatives(text, ctx.tactics)

    starts = _holes(text, lexemes, den)

    keys: list[str] = []
    offs: list[tuple[int, int]] = []
    #: per symbol: None, ("hole", const_id, written text) or ("word", class)
    meta: list[tuple | None] = []

    def push(k: str, a: int, b: int, m: tuple | None = None) -> None:
        keys.append(k)
        offs.append((a, b))
        meta.append(m)

    def word(t: str, a: int, b: int, cls: str) -> None:
        push(SYNTAX + t, a, b, ("word", cls))

    def hole(c: int, a: int, b: int) -> None:
        push(HOLE, a, b, ("hole", c, text[a:b]))

    def local(name: str, a: int, b: int) -> None:
        if CANONICAL_LOCAL.fullmatch(name):
            if local_cap is not None and local_index(name) >= local_cap:
                raise SymbolRefusal(LOCAL_OVERFLOW, a, name)
            push(LOCAL + name, a, b)
        elif MACHINE_LOCAL.fullmatch(name) or name in SPECIAL_LOCALS:
            push(LOCAL + name, a, b)
        else:
            raise SymbolRefusal(NONCANONICAL, a, name)

    aesop = [(hs, he) for hs, he in tactic_spans if text.startswith("aesop", hs)]
    simps = [(hs, he) for hs, he in tactic_spans
             if any(text.startswith(w, hs) and not is_id_rest(text[hs + len(w):hs + len(w) + 1] or " ")
                    for w in SIMP_FAMILY)]
    after_by, mvar, listed = _after_by(text, lexemes), _mvar_names(text, lexemes), _listed(text, lexemes)
    opened, glued = _open_namespaces(text, lexemes), _glued_options(text, lexemes)
    disch, with_bar = _discharger_values(text, lexemes), _with_bar(text, lexemes)
    grinds = [(hs, he) for hs, he in tactic_spans
              if text.startswith("grind", hs) and not is_id_rest(text[hs + 5:hs + 6] or " ")]

    def _in_aesop(a: int) -> bool:
        return any(hs <= a < he for hs, he in aesop)

    def _in_simp(a: int) -> bool:
        return any(hs <= a < he for hs, he in simps)

    def classify_word(li: int, t: str, a: int, b: int) -> str | None:
        """The word class of an identifier-shaped lexeme no reference or local explains, or None.
        Most specific first: the database's own label/option/helper spans, then the grammar's
        positions, and last a notation span (a macro's synthetic occurrence spans everything it
        expanded, so it is the least specific evidence)."""
        for s, e, cls in other:
            if cls != NOTATION and s <= a and b <= e:
                return cls
        if li in univ:
            return UNIVERSE
        if li in named:
            return NAMED_ARG
        if li in fields:
            return LABEL
        if li in tags:
            return CASE
        if a in heads or li in after_by or li in disch:
            return TACTIC
        if li in mvar or li in with_bar:
            return CASE
        if li in opened:
            return NAMESPACE
        if li in glued:
            return OPTION
        if alts and _within(alts, a, b):
            return CASE
        if tactic_spans and _within(tactic_spans, a, b):
            if t in NONRESERVED:
                return KEYWORD
            if t in AESOP_WORDS and _in_aesop(a):
                return KEYWORD
            if t in PATTERN_WORDS:
                return PATTERN
            if li in listed and _in_simp(a):
                return SIMPSET
            if t in GRIND_WORDS and any(hs <= a < he for hs, he in grinds):
                return KEYWORD
        for s, e, cls in other:
            if cls == NOTATION and s <= a and b <= e:
                return cls
        if t in notation_words:
            return NOTATION                   # a scoped notation token its scope left unopened
        return None

    gs = gaps(text, lexemes)

    def inserted(upto: int) -> None:
        while pend and pend[0][0] <= upto:
            o, _j, k = pend.pop(0)
            push(k, o, o)
    for li, lx in enumerate(lexemes):
        _whitespace(gs[li], keys, offs, lx.start, push)
        inserted(lx.start)
        t = text[lx.start:lx.end]
        if lx.kind == TOKEN:
            hit = starts.get(lx.start)
            if hit is not None and hit[0] == lx.end:
                hole(hit[1], lx.start, lx.end)
            elif aux_as_local and t in SPECIAL_LOCALS and (lx.start, lx.end) in ctx.local_spans:
                # A6 (dynamic locals): `this` lexes as Lean's keyword token in some positions
                # (`simp_rw [this]`); a span the caller marks as a local occurrence (V-3's sidecar) is
                # the hypothesis, never syntax. Static locals keep the token as it always was.
                local(t, lx.start, lx.end)
            else:
                push(SYNTAX + t, lx.start, lx.end)
        elif lx.kind in (NUM, FIELD_IDX):
            hit = starts.get(lx.start)
            if hit is not None and hit[0] == lx.end:
                hole(hit[1], lx.start, lx.end)
            else:
                for k in range(lx.start, lx.end):
                    push(NUMERAL + text[k], k, k + 1)
        elif lx.kind == CHAR:
            push(SYNTAX + t, lx.start, lx.end)
        else:                                               # IDENT: piece by piece
            pcs = lx.pieces
            k = 0
            while k < len(pcs):
                ps, pe = pcs[k]
                if k:
                    push(SYNTAX + ".", pcs[k - 1][1], ps)      # the dot between two pieces
                hit = starts.get(ps)
                if hit is not None:
                    end, c = hit
                    j = k
                    while pcs[j][1] < end:
                        j += 1
                    hole(c, ps, end)
                    k = j + 1
                    continue
                pt = text[ps:pe]
                if k == 0 and ((ps, pe) in ctx.local_spans or pt in ctx.bound) and (not (
                        len(pcs) == 1 and ps in heads and not CANONICAL_LOCAL.fullmatch(pt))
                        or (aux_as_local and pt in SPECIAL_LOCALS and (ps, pe) in ctx.local_spans)):
                    # (A6: a `this` the caller marks as a local occurrence (V-3) is the hypothesis even
                    # where a tactic record starts on it, e.g. a `simp_rw [this]` rule)
                    local(pt, ps, pe)
                    k += 1
                    continue
                # the rest of the identifier up to the next hole is one syntax word, if it is one
                j = k
                while j + 1 < len(pcs) and pcs[j + 1][0] not in starts:
                    j += 1
                wa, wb = ps, pcs[j][1]
                wt = text[wa:wb]
                cls = classify_word(li, wt, wa, wb) if k == 0 else None
                if cls is None:
                    raise SymbolRefusal(UNRESOLVED, wa, wt)
                if cls == AUXLOCAL and aux_as_local:
                    push(LOCAL + DYN_AUX, wa, wb)
                else:
                    word(wt, wa, wb, cls)
                k = j + 1
    _whitespace(gs[-1], keys, offs, len(text), push)
    inserted(len(text))
    _elide(keys, offs, meta)
    holes = [(i, m[1]) for i, m in enumerate(meta) if m is not None and m[0] == "hole"]
    hole_text = [m[2] for m in meta if m is not None and m[0] == "hole"]
    word_class = {i: m[1] for i, m in enumerate(meta) if m is not None and m[0] == "word"}
    return Symbols(keys, holes, hole_text, word_class, offs)


def _whitespace(gap: str, keys: list[str], offs: list[tuple[int, int]], end: int, push) -> None:
    """The symbols for one whitespace run ending at `end`, before any elision: `_` per space,
    `l<n>` per line break (n = the spaces after it), wider than `MAX_LAYOUT` completed with `_`."""
    if not gap:
        return
    pos = end - len(gap)
    lines = gap.split("\n")
    for _ in range(len(lines[0])):
        push(SPACE, pos, pos + 1)
        pos += 1
    for ln in lines[1:]:
        w = len(ln)
        lw = min(w, MAX_LAYOUT)
        push(LAYOUT + str(lw), pos, pos + 1 + lw)
        pos += 1 + lw
        for _ in range(w - lw):
            push(SPACE, pos, pos + 1)
            pos += 1


def _elide(keys: list[str], offs: list[tuple[int, int]], meta: list) -> None:
    """Drop the one space `implied_space` implies between two content symbols, or insert a glue
    where none was written. In place, keeping `offs` and `meta` in step; the dropped space's
    character belongs to no symbol, so every content symbol's range is its text's exactly."""
    out_k: list[str] = []
    out_o: list[tuple[int, int]] = []
    out_m: list = []
    last_content: str | None = None
    run_start = 0                                # index in out_k where the current whitespace run began
    run_has_break = False
    for k, o, m in zip(keys, offs, meta):
        c = k[0]
        if c == SPACE or c == LAYOUT:
            if c == LAYOUT:
                run_has_break = True
            out_k.append(k)
            out_o.append(o)
            out_m.append(m)
            continue
        if last_content is not None and not run_has_break and implied_space(last_content, k):
            n_sp = len(out_k) - run_start
            if n_sp == 0:
                out_k.append(GLUE)
                out_o.append((o[0], o[0]))
                out_m.append(None)
            else:
                del out_k[run_start]
                del out_o[run_start]
                del out_m[run_start]
        out_k.append(k)
        out_o.append(o)
        out_m.append(m)
        last_content = k
        run_start = len(out_k)
        run_has_break = False
    keys[:] = out_k
    offs[:] = out_o
    meta[:] = out_m


# ══ symbols to text ═══════════════════════════════════════════════════════════════════════════════


def symbol_text(key: str) -> str:
    """A non-hole symbol's text, without the space `implied_space` may put before it."""
    c = key[0]
    if c == SPACE:
        return " "
    if c == GLUE:
        return ""
    if c == LAYOUT:
        return "\n" + " " * int(key[1:])
    return key[1:]


def render(keys: Sequence[str], fills: Sequence[str]) -> str:
    """The text of a symbol sequence, each hole written as the next of `fills` (a name)."""
    return render_spans(keys, fills)[0]


def render_spans(keys: Sequence[str], fills: Sequence[str]) -> tuple[str, list[tuple[int, int]]]:
    """`render`, and each symbol's `[start, end)` in the text it renders (an implied space belongs to
    no symbol)."""
    spans: list[tuple[int, int]] = []
    pos = 0
    out: list[str] = []
    fi = 0
    last_content: str | None = None
    glued = broke = False
    for k in keys:
        c = k[0]
        if c == SPACE:
            t = " "
        elif c == LAYOUT:
            t = symbol_text(k)
            broke = True
        elif c == GLUE:
            t = ""
            glued = True
        else:
            if last_content is not None and not broke and not glued and implied_space(last_content, k):
                out.append(" ")
                pos += 1
            if c == HOLE:
                t = fills[fi]
                fi += 1
            else:
                t = k[1:]
            last_content = k
            glued = broke = False
        out.append(t)
        spans.append((pos, pos + len(t)))
        pos += len(t)
    if fi != len(fills):
        raise ValueError(f"{len(fills)} fills for {fi} holes")
    return "".join(out), spans
