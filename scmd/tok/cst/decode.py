"""Ids to text: templates expanded, their holes filled left to right, names written by the caller
(proposal §5; design §3 `decode(ids, filled)`).

An id stream is read left to right. A token's merge-view string names its base symbols; each `P` in
it takes the NEXT id as its filler (Q15: hole order is left to right, the arity is the template's
number of `P`s). A filler is a local's row (written as its canonical name) or a NAME SLOT: an id
outside V (a pointer, a core token, an index token), the unassembled `HOLE_ID`, or `⟨self⟩`. A name
slot takes the next text of `filled`: the caller knows which constant each slot holds and how to
print it (the view's decoder prints a pointer as its constant's name, VIEW-01). A name slot
outside any template is a name of its own. Spacing is `symbols.render`'s: the one space the lexer
needs between two names is written without a symbol (`implied_space`), every other space is a
symbol, so the text comes back byte for byte.
"""
from __future__ import annotations

from typing import Iterator, Mapping, Sequence

from scmd.tok.cst.encode import HOLE_ID, NAME_CHAR, Alphabet
from scmd.tok.cst.symbols import HOLE, LOCAL, render


class DecodeError(ValueError):
    """The id stream is not one any encoding produces (a template short of fillers, a special in
    the text, a token id out of the table)."""


def ids_to_symbols(ids: Sequence[int], alphabet: Alphabet, token_view: Sequence[str],
                   self_id: int | None, *, special_stop: int | None = None,
                   special_skip: frozenset[int] = frozenset()) -> tuple[list[str], list[int]]:
    """The symbol keys an id stream spells, and the index in `ids` of each name slot (each `P` key
    that a fill will name). `token_view[i]` is id i's merge-view string (`""` for a special)."""
    V = len(token_view)
    keys: list[str] = []
    slots: list[int] = []
    n_special = alphabet.n_special
    i, n = 0, len(ids)

    def take_name(j: int) -> None:
        x = ids[j]
        if 0 <= x < V and x != self_id:
            k = alphabet.keys[x] if x < len(alphabet) else None
            if k is None or k[0] != LOCAL:
                raise DecodeError(f"id {x} at {j} fills a hole but is not a name")
            keys.append(k)
        else:
            keys.append(HOLE)
            slots.append(j)

    while i < n:
        x = ids[i]
        if 0 <= x < n_special:
            if special_stop is not None and x == special_stop:
                break
            if x in special_skip:
                i += 1
                continue
            raise DecodeError(f"special id {x} at {i} inside a text")
        if not (0 <= x < V) or x == self_id:
            take_name(i)
            i += 1
            continue
        if x < len(alphabet) and alphabet.keys[x][0] == LOCAL:
            keys.append(alphabet.keys[x])
            i += 1
            continue
        view = token_view[x]
        i += 1
        for c in view:
            if c == NAME_CHAR:
                if i >= n:
                    raise DecodeError(f"template {x} is short of a filler at the end")
                take_name(i)
                i += 1
            else:
                keys.append(alphabet.key_of_char[c])
    return keys, slots


def decode(ids: Sequence[int], filled: Sequence[str] | Mapping[int, str], alphabet: Alphabet,
           token_view: Sequence[str], self_id: int | None, **kw) -> str:
    """The text of `ids`. `filled` names the name slots: a sequence, in order, or a mapping from a
    slot's position in `ids` to its text."""
    keys, slots = ids_to_symbols(ids, alphabet, token_view, self_id, **kw)
    if isinstance(filled, Mapping):
        try:
            fills = [filled[j] for j in slots]
        except KeyError as e:
            raise DecodeError(f"no fill for the name at position {e.args[0]}") from None
    else:
        fills = list(filled)
        if len(fills) != len(slots):
            raise DecodeError(f"{len(fills)} fills for {len(slots)} name slots")
    return render(keys, fills)


def name_slots(ids: Sequence[int], alphabet: Alphabet, token_view: Sequence[str],
               self_id: int | None) -> Iterator[int]:
    """The position in `ids` of every name slot (what `filled` must name), in order."""
    yield from ids_to_symbols(ids, alphabet, token_view, self_id)[1]


__all__ = ["DecodeError", "decode", "ids_to_symbols", "name_slots", "HOLE_ID"]
