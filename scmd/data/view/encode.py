"""Text with reference spans to token ids: each span the view points at becomes ONE token.

The technique is `scmd.tok.align`'s (`_emit_labels`): the layout-codec string is cut at each span,
the pieces between are encoded on their own, and the span's token goes in the gap. A span shares no
token with its neighbours by construction, so `simp only [foo]` gives `foo` one token even though BPE
would have merged it with the bracket.

What differs from v5c is where a span comes from. v5c re-matched premise names in the text
(`dep_occurrences`), and a span was wherever a name happened to be spelled. Here a span is a database
reference: an info-tree occurrence or a delaborator tag, mapped into this text by the reader. So the
encoder never decides WHAT is a reference, only how it is written.

Every token carries its codec range (a pointer token owns its span's), which is how a tactic's
character span becomes a token range (`token_spans`), with S25's rule: a boundary inside a token
snaps outward.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from scmd.tok.codec import CODEC, LEAD, LayoutCodec, PosMap


class EncodeError(ValueError):
    pass


@dataclass
class Encoded:
    ids: list[int]
    #: each token's `[start, end)` in `enc`, the codec string (a written span owns its whole range)
    offs: list[tuple[int, int]]
    enc: str
    pm: PosMap
    #: the codec offset `pm` maps text offset 0 to minus `enc`'s start; nonzero for a continuation
    shift: int


def _bisect_right(seq: Sequence[int], x: int) -> int:
    lo, hi = 0, len(seq)
    while lo < hi:
        mid = (lo + hi) // 2
        if seq[mid] > x:
            hi = mid
        else:
            lo = mid + 1
    return lo


def _bisect_left(seq: Sequence[int], x: int) -> int:
    lo, hi = 0, len(seq)
    while lo < hi:
        mid = (lo + hi) // 2
        if seq[mid] < x:
            lo = mid + 1
        else:
            hi = mid
    return lo


def encode(text: str, cuts: Sequence[tuple[int, int, int]], tok: Any, *, continuation: bool = False,
           codec: LayoutCodec = CODEC) -> Encoded:
    """`text` encoded with each `(start, end, token_id)` of `cuts` (text code points, disjoint)
    written as the single `token_id`.

    A FRAGMENT (a statement, a proof) starts with the codec's LEAD space, as every corpus text does.
    A CONTINUATION (a slot's rest, which follows a name) does not: the LEAD is dropped, exactly as
    `scmd.tok.align.encode_continuation` drops it, so `name + rest` tokenises as the whole."""
    enc, pm = codec.encode_with_map(text)
    shift = 0
    if continuation:
        if not enc.startswith(LEAD):
            raise EncodeError(f"codec output does not start with the LEAD space: {enc[:8]!r}")
        enc, shift = enc[len(LEAD):], len(LEAD)
    cc = []
    for s, e, t in sorted(cuts):
        if not 0 <= s < e <= len(text):
            raise EncodeError(f"span [{s}, {e}) outside a text of {len(text)}")
        cc.append((pm.to_codec(s) - shift, pm.to_codec(e) - shift, int(t)))
    for (a, b, _), (c, _d, _) in zip(cc, cc[1:]):
        if b > c:
            raise EncodeError(f"written spans overlap at codec [{a}, {b}) and [{c}, ...)")
    ids: list[int] = []
    offs: list[tuple[int, int]] = []
    pos = 0

    def seg(lo: int, hi: int) -> None:
        if hi <= lo:
            return
        s_ids, s_offs = tok.encode_codec_with_offsets(enc[lo:hi])
        ids.extend(s_ids)
        offs.extend((lo + a, lo + b) for a, b in s_offs)

    for lo, hi, t in cc:
        seg(pos, lo)
        ids.append(t)
        offs.append((lo, hi))
        pos = hi
    seg(pos, len(enc))
    return Encoded(ids, offs, enc, pm, shift)


def token_spans(e: Encoded, spans: Sequence[tuple[int, int]]) -> tuple[list[tuple[int, int]], int]:
    """Each text span `(start, end)` as the token range `[first, last)` covering it, and how many
    did not land exactly on token boundaries (snapped outward, never dropped)."""
    starts = [a for a, _ in e.offs]
    ends = [b for _, b in e.offs]
    out, n_inexact = [], 0
    for s, t in spans:
        lo, hi = e.pm.to_codec(s) - e.shift, e.pm.to_codec(t) - e.shift
        first = _bisect_right(ends, lo)
        last = _bisect_left(starts, hi)
        if last <= first:
            last = min(first + 1, len(e.ids))
        if last <= first:
            raise EncodeError(f"span [{s}, {t}) maps past the sequence end")
        content = starts[first] + 1 if e.enc[starts[first]:starts[first] + 1] == " " else starts[first]
        n_inexact += not (content == lo and ends[last - 1] == hi)
        out.append((first, last))
    return sorted(out), n_inexact


def outermost(spans: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    """The spans no other span contains, deduplicated (`scmd.tok.corpus.antichain`'s rule), in one
    sweep. Sorted by start and then by DEcreasing end, every span that could contain one comes before
    it, so a span is contained exactly when some earlier span reaches its end."""
    out: list[tuple[int, int]] = []
    reach = -1
    for a, b in sorted(set(spans), key=lambda x: (x[0], -x[1])):
        if b <= reach:
            continue
        out.append((a, b))
        reach = b
    return out
