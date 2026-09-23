"""`render_proof` — sampled ids to Lean source, pointers resolved. §5.3's output space, inverted.

THE OUTPUT SPACE
────────────────
The model's softmax is over `[vocab ; K pointer slots]`, dimension `V + K_MAX` (§5.3). An id below
`V` is an ordinary token. An id at `V + k` is a *pointer* to BASE slot `k`, and it renders as the
premise NAME occupying that slot. There is no `<ptr:k>` token in any vocabulary — that is asserted
in `scmd.tok.artifacts.check_vocab_layout` — because two routes to the same premise would let the
vocabulary head and the pointer head split probability mass over one answer.

WHAT THIS REFUSES, AND WHY REFUSING IS THE SAFE DIRECTION
─────────────────────────────────────────────────────────
A pointer to a slot BASE does not have is a bug in the sampler, in the pad-mask, or in the slot
shuffle — never a proof. §5.3's pad slots are `-inf` in the pointer logits precisely so this cannot
happen, so if it happens the invariant has already broken. Rendering it as an empty string would
produce `exact ` — syntactically broken Lean, which the verifier rejects with a parse error, and
the pass@k number would then quietly carry a masked infrastructure failure as a wrong proof.

So out-of-range pointers RAISE. Everything a model can legitimately do wrong — an unknown token, a
malformed layout marker, an unterminated line — renders as text and is judged by Lean.

`<eos>` cuts. `<pad>` is dropped wherever it appears rather than only at the tail: §6's confidence
sampler can finalise a `<pad>` mid-sequence (R10), and a `<pad>` rendered as its literal spelling
would be a parse error attributed to the model rather than to the sampler.

THE CONVENTION S6's LABEL BUILDER MUST HONOUR
─────────────────────────────────────────────
`base_names[k]` is the **bare** premise name, inserted verbatim, and it carries no leading space.
It has to be position-independent, because one slot serves every occurrence of that premise in the
proof and the occurrences do not agree on their left context: `exact Nat.add_comm` has a space
before the name, `simp only [Nat.add_comm, h]` has `[`, and under Metaspace the second is not even
a pre-token boundary.

So the space, where there is one, belongs to the token stream and not to the pointer: a word-initial
premise is labelled as the two ids `[▁, V+k]`. `▁` is a token — it is in the initial alphabet — so
this costs one id per word-initial premise occurrence and buys a `base_names` that means the same
thing everywhere. `test_a_word_initial_pointer_keeps_its_space` pins it here so S6 inherits a
decision rather than making a second one.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, Iterable, Protocol, Sequence

from scmd.common.schemas import EOS_ID, K_MAX, MASK_ID, PAD_ID, SPECIAL_TOKENS
from scmd.tok.codec import CODEC, LayoutCodec


class PointerError(ValueError):
    """A pointer id names a BASE slot that does not exist. Never a model error — an invariant one."""


class MaskMismatch(ValueError):
    """`mask_at` and the ids disagree about which positions are holes — an invariant error."""


class EmptyFrame(ValueError):
    """A frame with no resolved content in its live region. Refused — see `render_partial`."""


class _Decoder(Protocol):
    def decode_codec(self, ids: Sequence[int]) -> str: ...


#: Ids that never render as text. `<mask>` is here because a sampler that finalises without
#: resolving every mask has failed, and a literal `<mask>` in the source would be a parse error
#: charged to the model.
DROPPED: frozenset[int] = frozenset({PAD_ID, MASK_ID})


def split_at_eos(ids: Sequence[int]) -> list[int]:
    """Everything before the first `<eos>`. No `<eos>` means the whole sequence — length ran out."""
    out = list(ids)
    if EOS_ID in out:
        out = out[:out.index(EOS_ID)]
    return out


def render_proof(ids: Sequence[int], base_names: Sequence[str], vocab_size: int, *,
                 tokenizer: _Decoder, codec: LayoutCodec = CODEC, k_max: int = K_MAX) -> str:
    """Ids -> Lean source. `base_names[k]` is the premise in BASE slot `k`.

    Pointer ids are resolved to names FIRST, then the whole thing is decoded as one codec string —
    not decoded piecewise and concatenated. Piecewise decoding would put a space either side of
    every pointer and destroy indentation around it, which is the same class of mistake as
    GAP-TOK-001 and would show up only as proofs that fail to compile.
    """
    kept = [i for i in split_at_eos(ids) if i not in DROPPED]
    chunks: list[str] = []
    run: list[int] = []
    for i in kept:
        if i < vocab_size:
            run.append(i)
            continue
        k = i - vocab_size
        if k >= k_max or k >= len(base_names):
            raise PointerError(
                f"id {i} points at BASE slot {k}, but this example has {len(base_names)} premise(s) "
                f"and K_MAX is {k_max}. §5.3 sets pad-slot pointer logits to -inf, so a pointer "
                "here means the mask or the slot shuffle is wrong — not that the proof is.")
        if run:
            chunks.append(tokenizer.decode_codec(run))
            run = []
        chunks.append(base_names[k])
    if run:
        chunks.append(tokenizer.decode_codec(run))
    return codec.decode("".join(chunks))


#: The only hole text this module emits. A second one is an ablation, not a call-site choice: two
#: campaigns that spelled their holes differently produce labels nobody can pool.
#:
#: `sorry` and not `?_`, and the reason is the SUBSTRATE rather than taste. The pinned REPL keys its
#: hole reporting on the literal syntax nodes `Tactic.tacticSorry` and `Term.sorry`
#: (`REPL/Lean/InfoTree.lean:28-34`), so a `?_` yields no `sorries` entry, no goal and no
#: `proofState` — and the goal state at each hole is the whole point of rendering a partial state at
#: all. `?_` is also term syntax with no bare tactic form, which is where the holes actually are.
#:
#: It is admissibility-neutral, which was checked rather than assumed: `sorry` occurs 0 times as a
#: declared name in `env_names_v1.tsv`, and the four constants ending `.sorry` live in `Lean.*` /
#: `Mathlib.Tactic.*`, which `NameUniverse.is_premise` classes ambient. An injected hole therefore
#: cannot manufacture an `outside_base` that the model did not write.
HOLE_TEXT: Final[str] = "sorry"


@dataclass(frozen=True)
class PartialRender:
    """A partial denoising state, rendered so Lean can elaborate around its holes.

    `holes` and `first_hole_char` are offsets into `source` — the DECODED Lean text — because the
    only consumer is a comparison against a Lean error position, and Lean reports positions in the
    text it was given.
    """

    #: Lean source, each contiguous masked run replaced by one `HOLE_TEXT`.
    source: str
    #: `(char_start, char_end)` of each hole in `source`, in order.
    holes: tuple[tuple[int, int], ...]
    #: `(tok_start, tok_end)` of each masked run in the live region of `ids`, in order.
    hole_tokens: tuple[tuple[int, int], ...]
    #: `None` iff the frame has no hole at all — i.e. it is already a finalised proof.
    first_hole_char: int | None
    #: End of the completion-invariant prefix in `source`. `len(source)` when there is no hole.
    #:
    #: TWO things back it off from `first_hole_char`, and both were measured rather than foreseen:
    #: the injected separator space (below), and a trailing identifier FRAGMENT
    #: (`completion_safe_end`).
    #:
    #: NOT the same as `first_hole_char`, and the difference is load-bearing. A hole has to be its
    #: own whitespace-delimited word, so this function INJECTS a separator space in front of it —
    #: and that space is this renderer's, present in no completion. A masked run that swallowed a
    #: `↵n` layout token makes the gap visible: the frame renders `by sorry` where every completion
    #: reads `by\n  constructor`, so `source[:first_hole_char]` is `"by "` and is a prefix of
    #: nothing. `prefix_end` stops before the injected character, which is the only offset the
    #: soundness argument can use.
    prefix_end: int
    #: The last hole ends at the live region's last position. Measured at 93.4% of real frames, so
    #: it is the common case and not an edge one.
    trailing_hole: bool
    #: Resolved, non-`<pad>` positions inside the live region. The refusal below reads this.
    n_resolved_live: int

    @property
    def prefix(self) -> str:
        """The COMPLETION-INVARIANT substring: everything strictly left of the first hole.

        This is the object the doom predicate is sound on. The reverse process is absorbing — a
        resolved position is never rewritten (`scmd.model.sample`, `take ⊆ masked`) — so every
        completion of this frame renders to a string beginning with exactly these characters.
        Evidence about `prefix` is therefore evidence about every completion; evidence about
        anything at or right of the first hole is not.
        """
        return self.source[:self.prefix_end]


def completion_safe_end(source: str, at: int) -> int:
    """Back `at` off to a boundary no completion can move. MEASURED TO BE NECESSARY.

    A hole begins exactly where the model's committed text stops, and THAT IS NOT A TOKEN
    BOUNDARY. The masked run can continue the identifier the prefix ends in, so the prefix's final
    non-whitespace run is a FRAGMENT of a name rather than a name:

        `by\n  rw [Finsupp`            completes to `Finsupp.single …`
        `by\n  simp [mulᵣ, Matrix.trans`  completes to `Matrix.transpose …`
        `…  exact eq`                  completes to `eq_of_… `

    A fragment is a different identifier from the name it is a prefix of, and it can resolve to a
    premise outside `BASE` while the complete name is inside it. Measured over 160 gold frames,
    that alone produced a **2.5% false-positive rate** on the one family that needs no Lean at all
    — each of the four being a truncated name.

    So the rule: if `source[:at]` does not end in whitespace, drop its final non-whitespace run.
    Conservative on purpose. It can only shorten the prefix, and a shorter prefix is still a prefix,
    so nothing that was sound becomes unsound. Trailing whitespace means the last atom is already
    closed by a separator the model committed, and nothing is dropped.
    """
    head = source[:at]
    if not head or head[-1].isspace():
        return at
    i = len(head)
    while i > 0 and not head[i - 1].isspace():
        i -= 1
    return i


def _live_end(ids: Sequence[int], mask_at: Sequence[bool]) -> int:
    """End of the region a completion could still write in. Cut at a RESOLVED `<eos>`, else past the
    last position that is masked or resolved-non-`<pad>`.

    The `<eos>` cut is on the FRAME, not on the final `y`: at step `s` the terminator may not be
    resolved yet, so the cut point moves along the trajectory. Where an `<eos>` IS resolved at `p`,
    everything from `p` on is dead rather than holed — no completion can revise a committed token,
    so a mask past it can never reach the source.

    A trailing masked run is kept, unlike in `scmd.eval.trace._live_len`, which reads a FINALISED
    sequence where a mask means the sampler failed. Here a masked tail is a genuine hole: it may
    resolve to content or to `<pad>`, i.e. to nothing, and that ambiguity is real.
    """
    for i, t in enumerate(ids):
        if t == EOS_ID and not mask_at[i]:
            return i
    for i in range(len(ids) - 1, -1, -1):
        if mask_at[i] or ids[i] != PAD_ID:
            return i + 1
    return 0


def render_partial(ids: Sequence[int], base_names: Sequence[str], vocab_size: int, *,
                   mask_at: Sequence[bool], tokenizer: _Decoder, codec: LayoutCodec = CODEC,
                   k_max: int = K_MAX, hole_text: str = HOLE_TEXT) -> PartialRender:
    """A partial frame -> Lean source with `sorry` at every hole, plus where the holes landed.

    `render_proof` DELETES masked positions through `DROPPED`, and that stays correct for what it
    renders: a finalised sequence carrying a mask is a sampler failure, and emitting the literal
    spelling would charge the model a parse error it did not earn. This is the one function licensed
    to read a mask as a HOLE, and it is separate rather than a flag so that no call site can reach
    the hole behaviour by accident.

    `mask_at` is passed explicitly instead of being recovered as `ids[i] == MASK_ID`, because the
    caller derives the frame from `resolved_at` and that is the authority on which positions are
    resolved. Disagreement between the two is an invariant break, not a rendering question, so it
    raises `MaskMismatch` rather than resolving silently in either direction.

    CONTIGUOUS MASKED RUNS COLLAPSE TO ONE HOLE. A run is one unknown span of text, not one unknown
    token per position — and the collapse is also what makes the verifier's `(decl, source)` memo
    bite, since distinct renders per frame fall from 0.861 to 0.640 with it [m].
    """
    if len(mask_at) != len(ids):
        raise MaskMismatch(f"mask_at has {len(mask_at)} entries for {len(ids)} ids")
    if hole_text != HOLE_TEXT:
        raise ValueError(
            f"hole_text {hole_text!r} is not {HOLE_TEXT!r}. One hole convention per project: labels "
            "rendered with different hole text are not poolable, so a second one is an ablation to "
            "pre-register, not a keyword to pass here.")
    for i, (t, m) in enumerate(zip(ids, mask_at)):
        if (t == MASK_ID) != bool(m):
            raise MaskMismatch(
                f"position {i}: ids says {'mask' if t == MASK_ID else 'resolved'} and mask_at says "
                f"{'mask' if m else 'resolved'}. The frame and its mask must come from the same "
                "`resolved_at`.")

    end = _live_end(ids, mask_at)
    live, live_mask = list(ids[:end]), [bool(m) for m in mask_at[:end]]
    n_resolved_live = sum(1 for t, m in zip(live, live_mask) if not m and t != PAD_ID)
    if n_resolved_live == 0:
        raise EmptyFrame(
            "the live region carries no resolved content, so this frame renders to the same "
            "`sorry` for every target and measures nothing. Refused rather than checked: sending it "
            "is the failure where the pipeline looks busy and the labels are constant.")

    chunks: list[str] = []
    run: list[int] = []
    hole_codec: list[tuple[int, int]] = []
    hole_tokens: list[tuple[int, int]] = []
    at = 0  # codec offset of the end of `chunks` joined so far
    prefix_end_codec: int | None = None  # codec offset before the FIRST injected separator

    def flush() -> None:
        nonlocal at
        if run:
            s = tokenizer.decode_codec(run)
            chunks.append(s)
            at += len(s)
            run.clear()

    i = 0
    while i < len(live):
        if live_mask[i]:
            j = i
            while j < len(live) and live_mask[j]:
                j += 1
            flush()
            # A hole must be its own whitespace-delimited word or it fuses with its neighbours —
            # `exactsorry` is one identifier, and `↵4sorry` hides the marker's separator. One space
            # on each side unless the adjacent character already is one; the right-hand space is
            # dropped at the very end of the string, where it would only add trailing whitespace.
            joined = "".join(chunks)
            piece = hole_text if joined.endswith(" ") else " " + hole_text
            if prefix_end_codec is None:
                prefix_end_codec = at
            start = at + len(piece) - len(hole_text)
            chunks.append(piece)
            at += len(piece)
            hole_codec.append((start, at))
            hole_tokens.append((i, j))
            if j < len(live):
                chunks.append(" ")
                at += 1
            i = j
            continue
        t = live[i]
        if t == PAD_ID:
            i += 1
            continue
        if t < vocab_size:
            run.append(t)
            i += 1
            continue
        k = t - vocab_size
        if k >= k_max or k >= len(base_names):
            raise PointerError(
                f"id {t} points at BASE slot {k}, but this example has {len(base_names)} premise(s) "
                f"and K_MAX is {k_max}. §5.3 sets pad-slot pointer logits to -inf, so a pointer "
                "here means the mask or the slot shuffle is wrong — not that the proof is.")
        flush()
        chunks.append(base_names[k])
        at += len(base_names[k])
        i += 1
    flush()

    source, pos = codec.decode_with_map("".join(chunks))
    holes = tuple((pos.to_source(a), pos.to_source(b)) for a, b in hole_codec)
    return PartialRender(
        source=source,
        holes=holes,
        hole_tokens=tuple(hole_tokens),
        first_hole_char=holes[0][0] if holes else None,
        # `max(0, …)`: a hole at position 0 puts `prefix_end_codec` inside `LayoutCodec.LEAD`, which
        # has no counterpart in the decoded text and maps to -1. There is simply nothing before that
        # hole, so the prefix is empty.
        #
        # `completion_safe_end` then backs off any trailing identifier FRAGMENT — see its docstring;
        # it is applied here rather than at each consumer so that every reader of `prefix` inherits
        # the guarantee the name promises.
        prefix_end=(len(source) if prefix_end_codec is None
                    else completion_safe_end(source, max(0, pos.to_source(prefix_end_codec)))),
        trailing_hole=bool(hole_tokens) and hole_tokens[-1][1] == len(live),
        n_resolved_live=n_resolved_live,
    )


def pointer_id(slot: int, vocab_size: int, *, k_max: int = K_MAX) -> int:
    """`V + k`. One function, so no call site writes the offset by hand."""
    if not 0 <= slot < k_max:
        raise PointerError(f"BASE slot {slot} outside [0, {k_max})")
    return vocab_size + slot


def is_pointer(token_id: int, vocab_size: int) -> bool:
    return token_id >= vocab_size


def unresolved_specials(ids: Iterable[int]) -> list[str]:
    """The specials a finalised sequence still carries — a diagnostic for R10, not a gate."""
    seen = [i for i in ids if 0 <= i < len(SPECIAL_TOKENS)]
    return [SPECIAL_TOKENS[i] for i in seen]
