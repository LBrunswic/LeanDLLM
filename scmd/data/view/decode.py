"""A view's token streams back to Lean text: what a harness writes for a model's output, and what the
`[S43d]` gold oracle elaborates.

A stream is ordinary ids (below `V`) and reference tokens `V + j`, `j` indexing the row's GOLD (BASE
in dep-index order, `scmd.data.shard`). A reference token is written back as Lean text that names its
constant from wherever it stands, chosen from the decoded text before it and nothing else. The
harness sees what the model emitted, never the database span the token came from:
- in FIELD POSITION, a `.` written directly after the end of a term (`h.symm`, `(f x).map`,
  `Nat.succ_le.mp`, `x⁻¹.val`, `⌊x⌋.natAbs`), it is the constant's last name component. That is
  field notation, and the component is the field the source wrote. The one exception is a numeric
  projection: `h.1` is written back `h.left`, which is the same projection;
- anywhere else, it is `_root_.` and the full name. `_root_` resolves the name from the root
  namespace, so an `open` or the row's own namespace cannot capture it: inside `namespace
  CategoryTheory`, a bare `Functor.map` means `CategoryTheory.Functor.map`. A private constant of the
  row's module is written by its user name, which `_root_` also resolves (Lean's `resolveExact`).
  A leading dot (`.mk`) is a span that includes its dot, so it gets the full name too.

WHAT FIELD POSITION IS. Lean's field notation is the trailing parser `proj`: `checkNoWsBefore "."`,
then the field, a dot written with no space after ANY complete term. So what decides is not the
character before the dot but the TOKEN that character ends, and whether that token can end a term:
`token_before_dot` reads it back and names its class, and `FIELD_CLASSES` are the classes that end a
term. The rule used to be a character test (an identifier character, or one of `)]}⟩»›·`), and it
missed every postfix notation: `x₁⁻¹.val` decoded as `x₁⁻¹._root_.Units.val`, which Lean rejects
("Invalid field `_root_`"). That was 127 pointers in 102 rows of the v5d-mathlibonly dev view, after
`⁻¹ ᶜ ⟯ ᵀ ᗮ ✶ ⦌ ⌋ ⁆ † ⁿ ∞ ‖ ⁰ ₊`, and the gold oracle rejected all 102 rows in Lean (VIEW-01, the
2026-10-03 review).

The text between reference tokens is decoded as ONE codec string with the names in place, as
`scmd.tok.render.render_proof` does. Decoding piecewise would break the layout around every name.
"""
from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Callable, Sequence

from scmd.tok.codec import CODEC, LayoutCodec
from scmd.tok.render import DROPPED, PointerError, split_at_eos

NameParts = Sequence[tuple[str, object]]

#: The classes of the token before a dot after which a name is a FIELD (`token_before_dot`). Each is
#: a token that can end a term, so Lean's `proj` reads the dot written right after it:
#: - `identifier`: a name (`h.symm`, `Nat.succ_le.mp`, `«x».f`). It also covers what ends with an
#:   identifier character without being a name: a character literal's closing `'` (`'a'.toNat`) and
#:   the factorial `n !`;
#: - `numeral`: a numeric projection or literal (`h.1.le`);
#: - `closer`: a closing bracket of any kind, which Unicode files as close punctuation (`) ] } ⟩ ⟧ ⦄
#:   ⌋ ⌉ ⁆ ⦌ ⟯`) or as a final quote (the `›` of `‹h›`); and the two it files as other punctuation,
#:   the norm's `‖` (`‖x‖.f`) and a string literal's `"`;
#: - `postfix`: a postfix or nullary notation (`x⁻¹.val`, `sᶜ.Finite`, `Aᵀ.f`, `R⁰.f`, `𝓕₊.f`,
#:   `↑ⁿ.symm`, `Kᗮ.f`, `M✶.E`, `f†.f`, `∞.toReal`): a run of `_is_postfix_glyph` characters;
#: - `placeholder`: the anonymous function's `·` (`(·.toZero)`);
#: - `pipeline`: `e |>.f`, which is field syntax by itself.
#: The classes that are not: `space` (the dot follows whitespace or begins the text: a tactic bullet,
#: or a leading dot, whose span includes its dot), `range` (`..`: in `∫ x in 0..π` the name after it
#: is a term, and written as a field it read `pi`, which Lean resolved to `Set.pi`), and `other` (an
#: opening bracket, an operator, a separator: no term ends there).
FIELD_CLASSES: frozenset[str] = frozenset({"identifier", "numeral", "closer", "postfix", "placeholder",
                                           "pipeline"})

#: The closers Unicode files as neither close punctuation (`Pe`) nor a final quote (`Pf`).
_OTHER_CLOSERS = frozenset('‖"')

#: The glyphs that end a postfix or nullary notation and are no superscript, subscript or modifier
#: letter (`_is_postfix_glyph`), each one met in Mathlib: the orthogonal complement `Kᗮ` (a Canadian
#: syllabic), the matroid dual `M✶`, the adjoint `f†`, and `∞`, a whole term by itself.
_POSTFIX_SYMBOLS = frozenset("ᗮ✶†∞")


def _idrest(c: str) -> bool:
    from scmd.data.vendor.scmdb_reader import _idrest as idrest
    return idrest(c)


def _is_postfix_glyph(c: str) -> bool:
    """A character a postfix or nullary notation token is written with: a superscript (`⁻¹`, `⁰`,
    `ⁿ`), a subscript (`₊`), a modifier letter (`ᶜ`, `ᵀ`, `ᴴ`, `ˣ`, `ᵒᵖ`), or one of
    `_POSTFIX_SYMBOLS`, but never an identifier character: `₀`…`₉` and `ₐ`… are part of a name."""
    if _idrest(c):
        return False
    return c in _POSTFIX_SYMBOLS or unicodedata.name(c, "").startswith(
        ("SUPERSCRIPT", "SUBSCRIPT", "MODIFIER LETTER"))


def token_before_dot(prev: str) -> tuple[str, str]:
    """`(class, token)` of the token decoded text `prev` ends with, before its final `.`; the class
    is one of `FIELD_CLASSES`, `space`, `range` or `other`, and `("none", "")` means `prev` does not
    end with a dot.

    One token is read backwards from the dot: a run of identifier characters (`numeral` when it is
    ASCII digits only) or an escaped name `«…»`; one closing character; a run of postfix glyphs; the
    `·`; `|>`; a second dot; whitespace. The token is returned for the record; its class decides."""
    end = len(prev) - 1
    if end < 0 or prev[end] != ".":
        return "none", ""
    if end == 0 or prev[end - 1].isspace():
        return "space", ""
    c = prev[end - 1]
    if c == ".":
        return "range", ".."
    if prev.endswith("|>", 0, end):
        return "pipeline", "|>"
    if c == "»":
        a = prev.rfind("«", 0, end - 1)
        return "identifier", prev[a:end] if a >= 0 else c
    if _idrest(c):
        a = end - 1
        while a > 0 and _idrest(prev[a - 1]):
            a -= 1
        tok = prev[a:end]
        return ("numeral" if tok.isascii() and tok.isdigit() else "identifier"), tok
    if c in _OTHER_CLOSERS or unicodedata.category(c) in ("Pe", "Pf"):
        return "closer", c
    if c == "·":
        return "placeholder", c
    if _is_postfix_glyph(c):
        a = end - 1
        while a > 0 and _is_postfix_glyph(prev[a - 1]):
            a -= 1
        return "postfix", prev[a:end]
    return "other", c


def display(parts: NameParts) -> str:
    """Lean's `Name.toString`, «» escaping included (the vendored reader's port)."""
    from scmd.data.vendor.scmdb_reader import display_parts
    return display_parts(tuple(parts))


def user_parts(parts: NameParts) -> tuple:
    """A private name as its author wrote it (Lean's `privateToUserName?`); any other name unchanged."""
    from scmd.data.vendor.scmdb_reader import user_parts as up
    return up(tuple(parts))


def is_field_position(prev: str) -> bool:
    """Whether a name written after decoded text `prev` is a field: `prev` ends with a dot written
    right after a token that ends a term, or with the pipeline's `|>.` (`token_before_dot`'s class
    is in `FIELD_CLASSES`). A second dot is not one: in `∫ x in 0..π` the name after the range token
    `..` is a term (the compliance subset's `Chebyshev.integral_measureT_eq_integral_cos`). Measured
    on that subset's view: `|>.` is 23 field tokens and `(·.f)` 20, and a rule without them wrote
    `|>._root_.Iff.mpr`."""
    return token_before_dot(prev)[0] in FIELD_CLASSES


def render_pointer(parts: NameParts, prev: str) -> str:
    """The Lean text for a reference token to the constant named `parts`, after decoded text `prev`."""
    p = user_parts(parts)
    if is_field_position(prev):
        return display(p[-1:])
    return "_root_." + display(p)


@dataclass(frozen=True)
class Decoded:
    text: str
    #: each reference token's `(start, end, const_id)` in `text`, in order
    pointers: tuple[tuple[int, int, int], ...]


def decode_stream(ids: Sequence[int], gold: Sequence[int], vocab_size: int, tok,
                  name_parts: Callable[[int], NameParts], *, codec: LayoutCodec = CODEC) -> Decoded:
    """One stream of a view row (its target or its proof) as Lean text, with where each reference
    token was written. `gold[j]` is the const_id of reference token `V + j`."""
    chunks: list[str] = []
    run: list[int] = []
    ptrs: list[tuple[int, int, int]] = []
    for i in (x for x in split_at_eos([int(v) for v in ids]) if x not in DROPPED):
        if i < vocab_size:
            run.append(i)
            continue
        j = i - vocab_size
        if j >= len(gold):
            raise PointerError(f"reference token {i} names gold index {j}; the row has {len(gold)}")
        if run:
            chunks.append(tok.decode_codec(run))
            run = []
        prev = codec.decode("".join(chunks))
        rep = render_pointer(name_parts(gold[j]), prev)
        ptrs.append((len(prev), len(prev) + len(rep), int(gold[j])))
        chunks.append(rep)
    if run:
        chunks.append(tok.decode_codec(run))
    text = codec.decode("".join(chunks))
    for a, b, c in ptrs:
        if text[a:b] != render_pointer(name_parts(c), text[:a]):
            raise ValueError(f"a reference token's text moved when the stream was decoded whole, at {a}")
    return Decoded(text, tuple(ptrs))
