"""A v5e proof stream back to Lean text (design §7): what the gold oracle and a sampler's harness
hand to scmd-bench's kernel-mode `rowcheck`.

Names exist only here, in the Lean text handed to the verifier: no model-facing stream ever holds
one. A proof's NAME SLOTS are its pointers, its core tokens and `⟨self⟩`; the tokenizer says where
they are and writes the text around them (design §3, `decode(ids, filled)`):
- cst2k (`scmd/tok/cst/tokenizer.py`): `tok.name_slots(ids)` gives every name slot in order,
  including the fillers of a fitted template (a merged token whose merge view holds `P`s takes the
  next ids as its names, Q15), and `tok.decode(ids, filled)` writes the text with `filled[k]` at the
  k-th slot;
- the stand-in: one id per symbol, so a name slot is any id outside V or `⟨self⟩`, written through
  its `decode(ids, filled)` with each slot as a `HOLE_ID`.

Each slot's text is its constant's name, written as `scmd.data.view.decode.render_pointer` writes it,
which depends on the text right before it: the last component in FIELD position (after a dot written
right after a term, VIEW-01's rule) or after a dot that follows no term (cst2k writes a LEADING dot as
syntax), and `_root_.` and the full name anywhere else. `⟨self⟩` is the target's last component, which
resolves to the declaration being defined inside its own body. So the text is decoded once with a
sentinel per slot, and each sentinel is then replaced, left to right, by its name written for the text
before it. An index token or `⟨c⟩` in a proof is a contract breach (the model cannot write one), and
raises.

A term-family target needs no text: kernel-mode `rowcheck` injects the STORED kernel type into the
header (`scmd_ty%`, scmd-bench ae1a1b8), so a view's statement is never re-elaborated (§7).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Sequence

from scmd.data.view.decode import render_pointer, token_before_dot, user_parts, display
from scmd.tok.render import DROPPED, PointerError, split_at_eos

#: the stand-in's and cst2k's unassembled hole
HOLE_ID = -1
#: the k-th name slot's placeholder while the text is decoded (Supplementary Private Use Area-A,
#: which no Lean source the database holds uses)
_SENTINEL0 = 0xF0000


def _name(parts, prev: str) -> str:
    """`render_pointer`'s rule, and one more case: cst2k writes a LEADING dot as syntax, so a name
    after a dot that follows no term (`(.mk x)`, `| .inl h`) is the last component too, as the source
    wrote it. A range `..` is followed by a term (VIEW-01's rule)."""
    cls = token_before_dot(prev)[0]
    if cls in ("space", "other"):
        return display(user_parts(parts)[-1:])
    return render_pointer(parts, prev)


#: `Decoded2.id_spans`' entry for an id that writes no text: a dropped `<pad>`/`<mask>`, the `<eos>`
#: and everything after it.
NO_SPAN: tuple[int, int] = (-1, -1)


@dataclass(frozen=True)
class Decoded2:
    text: str
    #: each written name's `(start, end, const_id, how)` in `text`; how: pointer, core or self
    names: tuple[tuple[int, int, int, str], ...]
    #: `decode_proof(offsets=True)` only, else `None` (so every existing result is unchanged): for
    #: EACH position of the `ids` passed in, its `[start, end)` in `text`, or `NO_SPAN`. A name slot's
    #: span is its written name's; a template's is the hull of its own symbols (its fillers inside).
    #: The flat repair driver maps a tactic boundary's character offset to a token index with it
    #: (`token_at_char`).
    id_spans: tuple[tuple[int, int], ...] | None = None


def _sentinel(k: int) -> str:
    return chr(_SENTINEL0 + k)


def bare_resolver(names: Callable[[str], bool], namespaces: Iterable[str]) -> Callable[[str], bool]:
    """Whether a full name `N` written bare resolves to itself in a declaration's scope: no constant
    `ns.N` exists for any namespace `ns` the declaration has active (its enclosing namespaces, the
    prefix of its own name, the namespaces it opens: `scmd.tok.cst.scopes.active_namespaces`), so
    Lean's resolution can only reach the root `N`. `names(s)` says whether a constant is named `s`."""
    nss = tuple(sorted({n for n in namespaces if n}))

    def ok(full: str) -> bool:
        return not any(names(f"{ns}.{full}") for ns in nss)
    return ok


def decode_proof(ids: Sequence[int], *, layout, tok, slot_consts: Sequence[int], core: Sequence[int | None],
                 target: int, name_parts: Callable[[int], tuple],
                 bare: Callable[[str], bool] | None = None, offsets: bool = False) -> Decoded2:
    """`ids`: an assembled proof (or a sampler's), cut at `<eos>` with `<pad>` dropped. `core[j]`
    is core token `V + j`'s constant; `slot_consts[j]` is pointer `V_out + j`'s.

    `bare` (`bare_resolver`): a name `render_pointer` would write `_root_.N` is written `N` when `N`
    resolves to itself in the declaration's scope. `_root_.N` is not a name in every position: in a
    binder pattern (`intro rfl`, `fun ⟨x, rfl⟩`) it is read as a fresh binder, so the gold proof
    `intro rfl` decoded as `intro _root_.rfl` did not elaborate ([S43e] oracle, 2026-10-05).

    `offsets` (default False, which returns exactly what this function always returned): also
    compute `Decoded2.id_spans`, each input position's character range in the final text — the
    sentinel text's per-id ranges (`tok.decode_spans`) shifted past each name written in place of a
    one-character sentinel. The text itself is computed the same way either way."""
    V, v_out = layout.vocab_size, layout.v_out
    self_id = tok.self_id
    cut = split_at_eos([int(v) for v in ids])
    pos = [j for j, x in enumerate(cut) if x not in DROPPED]
    seq = [cut[j] for j in pos]

    def named(x: int) -> tuple[int, str]:
        if x == self_id:
            return int(target), "self"
        if V <= x < v_out:
            c = core[x - V]
            if c is None:
                raise PointerError(f"core token {x} names a constant this view does not have")
            return int(c), "core"
        if v_out <= x < v_out + len(slot_consts):
            return int(slot_consts[x - v_out]), "pointer"
        raise PointerError(f"id {x} in a proof: not a token, core token or pointer to one of "
                           f"{len(slot_consts)} slots (index ids, <c> and holes are read-only)")
    if hasattr(tok, "name_slots"):
        slots = list(tok.name_slots(seq))
        consts = [named(seq[j]) for j in slots]
        dec_ids = seq
    else:
        slots = [j for j, x in enumerate(seq) if x == self_id or not 0 <= x < V]
        consts = [named(seq[j]) for j in slots]
        at_slot = set(slots)
        dec_ids = [HOLE_ID if j in at_slot else x for j, x in enumerate(seq)]
    fills = [_sentinel(k) for k in range(len(slots))]
    sent = tok.decode(dec_ids, fills)
    chunks: list[str] = []
    names: list[tuple[int, int, int, str]] = []
    sent_at: list[int] = []
    at = 0
    for k, (c, how) in enumerate(consts):
        p = sent.index(_sentinel(k), at)
        sent_at.append(p)
        chunks.append(sent[at:p])
        prev = "".join(chunks)
        rep = display(user_parts(name_parts(c))[-1:]) if how == "self" else _name(name_parts(c), prev)
        if bare is not None and rep.startswith("_root_.") and bare(rep[len("_root_."):]):
            rep = rep[len("_root_."):]
        names.append((len(prev), len(prev) + len(rep), c, how))
        chunks.append(rep)
        at = p + 1
    chunks.append(sent[at:])
    text = "".join(chunks)
    if not offsets:
        return Decoded2(text, tuple(names))
    return Decoded2(text, tuple(names), _id_spans(tok, dec_ids, fills, sent, sent_at, names,
                                                  slots, pos, len(ids)))


def _id_spans(tok, dec_ids, fills, sent, sent_at, names, slots, pos, n_ids):
    """`Decoded2.id_spans`: per-id ranges in `sent` (`tok.decode_spans`), moved to the final text.

    Each sentinel is one character of `sent` replaced by a name of `len(rep)`; a position `x` of
    `sent` that is not a sentinel moves by the growth of every sentinel left of it. A name slot's
    own id takes its written name's range outright."""
    import bisect

    if not hasattr(tok, "decode_spans"):
        raise TypeError(f"{type(tok).__name__} has no decode_spans; offsets need it")
    again, spans = tok.decode_spans(dec_ids, fills)
    if again != sent:
        raise AssertionError("decode_spans wrote a different text from decode")
    growth = [0]
    for (s_, e_, _c, _h) in names:
        growth.append(growth[-1] + (e_ - s_) - 1)

    def move(x: int) -> int:
        return x + growth[bisect.bisect_left(sent_at, x)]

    out = [NO_SPAN] * n_ids
    slot_of = {j: k for k, j in enumerate(slots)}
    for j, sp in enumerate(spans):
        if j in slot_of:
            s_, e_ = names[slot_of[j]][:2]
            out[pos[j]] = (s_, e_)
        elif sp is not None:
            a, b = sp
            out[pos[j]] = (move(a), move(b) if b > a else move(a))
    return tuple(out)


def token_at_char(id_spans: Sequence[tuple[int, int]], char: int) -> int:
    """The first position whose text ENDS after `char` — so every earlier position's text lies
    wholly before `char`, and a token straddling `char` (a merged layout + tactic token) is on the
    cut's far side, never kept. A `char` past every written id gives the first position after the
    last written one (where a proof's `<eos>` sits)."""
    last = -1
    for j, (a, b) in enumerate(id_spans):
        if (a, b) == NO_SPAN:
            continue
        if b > char:
            return j
        last = j
    return last + 1
