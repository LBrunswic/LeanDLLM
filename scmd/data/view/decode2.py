"""A v5e proof stream back to Lean text (design §7): what the gold oracle and a sampler's harness
hand to scmd-bench's kernel-mode `rowcheck`.

Ids below `V` are the tokenizer's (decoded run by run, so a layout or spacing symbol stays exact);
`⟨self⟩` is the target's own name, written as its last component, which resolves to the declaration
being defined inside its own body; a core token and a pointer are their constant's name, written as
`scmd.data.view.decode.render_pointer` writes it: the last component in FIELD position (after a dot
written right after a term, VIEW-01's rule), `_root_.` and the full name anywhere else. An index token
or `⟨c⟩` in a proof is a contract breach (the model cannot write one), and raises.

A term-family target needs no text: kernel-mode `rowcheck` injects the STORED kernel type into the
header (`scmd_ty%`, scmd-bench ae1a1b8), so a view's statement is never re-elaborated (§7).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Sequence

from scmd.data.view.decode import render_pointer, token_before_dot, user_parts, display
from scmd.tok.render import DROPPED, PointerError, split_at_eos


def _name(parts, prev: str) -> str:
    """`render_pointer`'s rule, and one more case: cst2k writes a LEADING dot as syntax, so a name
    after a dot that follows no term (`(.mk x)`, `| .inl h`) is the last component too, as the source
    wrote it. A range `..` is followed by a term (VIEW-01's rule)."""
    cls = token_before_dot(prev)[0]
    if cls in ("space", "other"):
        return display(user_parts(parts)[-1:])
    return render_pointer(parts, prev)


@dataclass(frozen=True)
class Decoded2:
    text: str
    #: each written name's `(start, end, const_id, how)` in `text`; how: pointer, core or self
    names: tuple[tuple[int, int, int, str], ...]


def decode_proof(ids: Sequence[int], *, layout, tok, slot_consts: Sequence[int], core: Sequence[int | None],
                 target: int, name_parts: Callable[[int], tuple]) -> Decoded2:
    V, v_out = layout.vocab_size, layout.v_out
    self_id = tok.self_id
    chunks: list[str] = []
    run: list[int] = []
    names: list[tuple[int, int, int, str]] = []

    def flush():
        if run:
            chunks.append(tok.decode(run))
            run.clear()
    for i in (x for x in split_at_eos([int(v) for v in ids]) if x not in DROPPED):
        if i < V and i != self_id:
            run.append(i)
            continue
        flush()
        prev = "".join(chunks)
        if i == self_id:
            c, how = int(target), "self"
            rep = display(user_parts(name_parts(c))[-1:])
        elif V <= i < v_out:
            c, how = core[i - V], "core"
            if c is None:
                raise PointerError(f"core token {i} names a constant this view does not have")
            rep = _name(name_parts(c), prev)
        elif v_out <= i < v_out + len(slot_consts):
            c, how = int(slot_consts[i - v_out]), "pointer"
            rep = _name(name_parts(c), prev)
        else:
            raise PointerError(f"id {i} in a proof: not a token, core token or pointer to one of "
                               f"{len(slot_consts)} slots (index ids and <c> are read-only)")
        names.append((len(prev), len(prev) + len(rep), int(c), how))
        chunks.append(rep)
    flush()
    return Decoded2("".join(chunks), tuple(names))
