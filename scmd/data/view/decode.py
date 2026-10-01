"""A view's token streams back to Lean text: what a harness writes for a model's output, and what the
`[S43d]` gold oracle elaborates.

A stream is ordinary ids (below `V`) and reference tokens `V + j`, `j` indexing the row's GOLD (BASE
in dep-index order, `scmd.data.shard`). A reference token is written back as Lean text that names its
constant from wherever it stands, chosen from the decoded text before it and nothing else. The
harness sees what the model emitted, never the database span the token came from:
- after `x.`, where an expression ends and a dot follows (`h.symm`, `(f x).map`, `Nat.succ_le.mp`),
  it is the constant's last name component. That is field notation, and the component is the field
  the source wrote. The one exception is a numeric projection: `h.1` is written back `h.left`, which
  is the same projection;
- anywhere else, it is `_root_.` and the full name. `_root_` resolves the name from the root
  namespace, so an `open` or the row's own namespace cannot capture it: inside `namespace
  CategoryTheory`, a bare `Functor.map` means `CategoryTheory.Functor.map`. A private constant of the
  row's module is written by its user name, which `_root_` also resolves (Lean's `resolveExact`).
  A leading dot (`.mk`) is a span that includes its dot, so it gets the full name too.

The text between reference tokens is decoded as ONE codec string with the names in place, as
`scmd.tok.render.render_proof` does. Decoding piecewise would break the layout around every name.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from scmd.tok.codec import CODEC, LayoutCodec
from scmd.tok.render import DROPPED, PointerError, split_at_eos

NameParts = Sequence[tuple[str, object]]

#: Characters an expression can end with, besides an identifier character: a closing bracket, the
#: end of an escaped name (`«x»`) or of an assumption (`‹h›`), and the anonymous function's `·`
#: (`(·.toZero)`).
_CLOSERS = frozenset(")]}⟩»›·")


def display(parts: NameParts) -> str:
    """Lean's `Name.toString`, «» escaping included (the vendored reader's port)."""
    from scmd.data.vendor.scmdb_reader import display_parts
    return display_parts(tuple(parts))


def user_parts(parts: NameParts) -> tuple:
    """A private name as its author wrote it (Lean's `privateToUserName?`); any other name unchanged."""
    from scmd.data.vendor.scmdb_reader import user_parts as up
    return up(tuple(parts))


def is_field_position(prev: str) -> bool:
    """Whether a name written after decoded text `prev` is a field: `prev` ends with a dot right
    after the end of an expression (an identifier character or one of `_CLOSERS`), or with the
    pipeline's field syntax `e |>.f`. A second dot is not one: in `∫ x in 0..π` the name after the
    range token `..` is a term, and written as a field it read `pi`, which Lean resolved to `Set.pi`
    (the compliance subset's `Chebyshev.integral_measureT_eq_integral_cos`). Measured on that
    subset's view: `|>.` is 23 field tokens and `(·.f)` 20, and a rule without them wrote
    `|>._root_.Iff.mpr`."""
    from scmd.data.vendor.scmdb_reader import _idrest
    if len(prev) < 2 or prev[-1] != ".":
        return False
    return _idrest(prev[-2]) or prev[-2] in _CLOSERS or prev.endswith("|>.")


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
