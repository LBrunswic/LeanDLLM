"""The layout codec — how indentation survives a whitespace-splitting tokenizer. GAP-TOK-001.

WHAT WENT WRONG, AND WHY A DECODER ALONE DOES NOT FIX IT
────────────────────────────────────────────────────────
§4 chose `pre_tokenizers.WhitespaceSplit()` because letting BPE merge `Nat.succ_le_iff` whole is
worth +68% compression over cl100k. It is: that finding stands. But `WhitespaceSplit` is a
*destructive* pre-tokenizer — it throws the separators away and keeps only the words — and the
shipped `lean_ws32k.json` has `decoder: null`, so `decode()` returns the words joined by single
spaces. Every newline and every indent is gone. Lean 4 is indentation-sensitive, so that artifact
cannot emit a compilable multi-line proof at all, and verified pass@k is unmeasurable on it.

Bolting a decoder onto the same artifact does not help, because the information is destroyed at
*encode* time and no decoder can invent it back. The layout has to become part of the token stream.

THE CODEC
─────────
Two moves, and between them they are exactly invertible:

  * **A newline and the indent that follows it become one pre-token**, `↵<n>` — the marker character
    followed by the indent width in decimal. Written as its own whitespace-delimited word, so BPE
    sees it as a unit and learns `↵2` and `↵4` as single tokens rather than spelling out spaces.
  * **Metaspace (`▁`) carries the remaining single spaces.** It is the invertible replacement
    SentencePiece uses: every space becomes `▁`, and `decoders.Metaspace` puts it back. Runs of
    spaces survive as runs of `▁`, so internal alignment inside a line is preserved too.

Both marker characters are chosen to be **impossible in the input, not merely unlikely**: `↵`
(U+21B5) and `▁` (U+2581) each occur **0 times** in all 8,169 mathlib files [m], and `encode`
raises rather than proceeding if either appears. An ambiguous codec would corrupt one proof in a
corpus and be invisible until a verifier rejected it for no stated reason.

WHAT `encode` REFUSES, AND WHY THAT IS THE POINT
────────────────────────────────────────────────
`Metaspace` replaces **any** whitespace with its marker — tabs and carriage returns included — and
its decoder puts back a *space*. So a tab in the input would round-trip to a space with nothing
raised anywhere: GAP-TOK-001's exact failure mode, one layer down. `encode` therefore rejects every
whitespace character other than `' '` and `'\\n'`. Measured over the corpus: mathlib contains no tab,
no carriage return and no line with trailing whitespace, so the restriction costs nothing here and
turns a silent corruption into a loud one everywhere else.

The result is a byte-exact round-trip over the entire corpus rather than a normalised one: 8,169 of
8,169 files, and every statement and proof, decode to the bytes they were encoded from [m]. Nothing
is normalised away, so no downstream stage has to know what the codec smoothed over.

COST
────
One extra token per line, near enough — measured on the 408-file holdout, chars/token falls from the
legacy 4.809 to **4.233** at 32k and **3.937** at 16k [m], −12.0%. That is the price of decodability
and it is not optional: a model that cannot emit compilable Lean cannot be evaluated at all.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Final, Iterator

#: U+21B5 DOWNWARDS ARROW WITH CORNER LEFTWARDS. Opens a newline-plus-indent pre-token.
NEWLINE_MARK: Final[str] = "↵"
#: U+2581 LOWER ONE EIGHTH BLOCK. SentencePiece's space replacement; `pre_tokenizers.Metaspace`.
METASPACE: Final[str] = "▁"

#: The only whitespace the codec accepts. Everything else is rejected rather than silently mangled
#: by Metaspace — see the module docstring.
ALLOWED_WHITESPACE: Final[frozenset[str]] = frozenset(" \n")

# A marker, plus the separator space that follows it when the line has content. The negative
# lookahead is what makes an EMPTY line unambiguous: a blank line emits ` ↵0` with no trailing
# separator, so the space that follows belongs to the NEXT marker and must not be eaten here.
_MARKER_RE: Final[re.Pattern[str]] = re.compile(
    r" " + NEWLINE_MARK + r"([0-9]+)(?: (?=[^" + NEWLINE_MARK + r"]|$))?")

_FORBIDDEN_WS: Final[re.Pattern[str]] = re.compile(r"[^\S \n]")

#: One space, always, in front of the codec string — and exactly one stripped back off on decode.
#:
#: MEASURED. Metaspace makes a word-initial `theorem` a different symbol from `▁theorem`, and every
#: statement and proof is a FRAGMENT starting at position 0 — so without this each one pays the
#: unmerged bare form of its first word. On the pre-lead artifact, over all 393,857 corpus texts:
#: 13,021,961 tokens against 12,271,027 for the same texts with a space in front, **+5.767%** at 32k
#: and +5.695% at 16k [m]. Retraining with the lead realises **2.74%** of that (12,664,856 at 32k,
#: 13,722,115 at 16k) — less than the counterfactual, because that measurement priced the leading
#: form against a merge table trained without one. Whole-FILE compression is unchanged at 4.2326,
#: which is why the holdout figure never saw this: one file is one fragment.
#:
#: It also buys an exactness the counterfactual does not: `encode(t)` and `encode(" " + t)` now cost
#: identically, gated at `tok.lead_invariance_pct_* == 0`. A premise rendered mid-line and the same
#: premise rendered after a space are the same token sequence, so §5.3's slot is position-free.
#:
#: `pre_tokenizers.Metaspace(prepend_scheme="always")` is the off-the-shelf version of this and it
#: is NOT exact: it adds the space only when the text does not already start with whitespace, and
#: its decoder strips one unconditionally — so an indented fragment loses a space and nothing is
#: raised. Doing it here instead makes it unconditional in both directions, which is the whole
#: property this module exists to provide.
LEAD: Final[str] = " "

#: The largest indent `decode` will materialise. **This is an ALLOCATION BOUND, not a format rule.**
#:
#: `decode` is documented to be total on garbage — at sampling time the model emits sequences that
#: need not be well-formed, and `render_proof` must produce *something* the verifier rejects with a
#: real Lean error rather than a Python traceback. The implementation honoured the "does not raise"
#: half and not the "produces something" half: `" " * int(parts[i])` on a marker whose digits the
#: model invented tries to allocate that many bytes. Measured 2026-08-09: it killed the S17 pass@1
#: probe on node1 with a `MemoryError` — on a 94 GB machine — after the SCMD arm emitted one.
#:
#: 4096 is chosen to be unreachable by real Lean and far below anything that can hurt: the deepest
#: leading indent over 400 sampled mathlib files is **51 spaces**, and a proof is at most `Ly = 384`
#: tokens, so no decode of genuine corpus text can come near it. Clamping therefore cannot change
#: any round-trip this project measures — it only turns an unbounded allocation into the garbage
#: string the docstring already promises.
MAX_INDENT: Final[int] = 4096


class CodecError(ValueError):
    """The input cannot be encoded exactly — a marker character, or unsupported whitespace."""


class PosMap:
    """Maps source offsets to codec offsets and back, so a tactic span survives tokenisation.

    The codec is a sequence of runs that are copied character-for-character (a line's content) and
    runs that are rewritten (a newline plus its indent becomes ` ↵n `). Inside a copied run the map
    is an offset shift; the rewritten runs are where the two texts have no common alignment, and an
    offset landing in one maps to the start of the content that follows it.

    That convention is chosen for the caller S5 actually has: `align_spans` needs the token holding
    a tactic's first character, and a tactic never starts inside its own indentation.
    """

    __slots__ = ("_codec", "_codec_len", "_len", "_src", "_src_len")

    def __init__(self, src_starts: list[int], codec_starts: list[int], lengths: list[int],
                 src_len: int, codec_len: int):
        self._src = src_starts
        self._codec = codec_starts
        self._len = lengths
        self._src_len = src_len
        self._codec_len = codec_len

    @property
    def segments(self) -> Iterator[tuple[int, int, int]]:
        """`(src_start, codec_start, length)` per copied run, in order."""
        return zip(self._src, self._codec, self._len)

    def _seek(self, starts: list[int], offset: int, limit: int) -> int:
        if not 0 <= offset <= limit:
            raise CodecError(f"offset {offset} outside [0, {limit}]")
        lo, hi = 0, len(starts) - 1
        best = 0
        while lo <= hi:
            mid = (lo + hi) // 2
            if starts[mid] <= offset:
                best, lo = mid, mid + 1
            else:
                hi = mid - 1
        return best

    def to_codec(self, src_offset: int) -> int:
        """Source offset -> codec offset.

        `delta == length` is deliberately NOT treated as "already in the next run": a span's
        exclusive end offset usually lands on the newline that terminates its last line, and it has
        to map to the position just past that line's content rather than forward to the next line's
        first character. Only an offset strictly inside a newline-plus-indent run has no counterpart
        at all, and that one maps to the content that follows it.
        """
        i = self._seek(self._src, src_offset, self._src_len)
        delta = src_offset - self._src[i]
        if delta > self._len[i]:
            return self._codec[i + 1] if i + 1 < len(self._codec) else self._codec_len
        return self._codec[i] + delta

    def to_source(self, codec_offset: int) -> int:
        """Codec offset -> source offset. The same convention, inverted."""
        i = self._seek(self._codec, codec_offset, self._codec_len)
        delta = codec_offset - self._codec[i]
        if delta > self._len[i]:
            return self._src[i + 1] if i + 1 < len(self._src) else self._src_len
        return self._src[i] + delta


@dataclass(frozen=True)
class LayoutCodec:
    """Source text <-> a whitespace-delimited codec string, byte-exactly.

    Stateless and stdlib-only by design: `PureTokenizer` runs on node1's torch interpreter, which
    has no `tokenizers` package, and the codec is half of what it needs.
    """

    newline_mark: str = NEWLINE_MARK
    metaspace: str = METASPACE

    def __post_init__(self) -> None:
        if len(self.newline_mark) != 1 or len(self.metaspace) != 1:
            raise CodecError("both markers must be exactly one character")
        if self.newline_mark == self.metaspace:
            raise CodecError("the two markers must differ")

    # ── guards ───────────────────────────────────────────────────────────────────────────────────
    def check(self, text: str) -> None:
        """Raise unless `text` can round-trip exactly. Called by `encode`; public for corpus scans."""
        for mark, name in ((self.newline_mark, "newline"), (self.metaspace, "metaspace")):
            at = text.find(mark)
            if at != -1:
                raise CodecError(
                    f"input contains the {name} marker {mark!r} at offset {at}; the codec would be "
                    "ambiguous. It occurs 0 times in mathlib — this text is not mathlib source.")
        bad = _FORBIDDEN_WS.search(text)
        if bad is not None:
            raise CodecError(
                f"unsupported whitespace {bad.group()!r} at offset {bad.start()}. Metaspace maps "
                "every whitespace character to a space on decode, so a tab would round-trip to a "
                "space with nothing raised. Only ' ' and '\\n' are exact.")

    # ── encode ───────────────────────────────────────────────────────────────────────────────────
    def marker(self, indent: int) -> str:
        return f"{self.newline_mark}{indent}"

    def encode(self, text: str) -> str:
        self.check(text)
        lines = text.split("\n")
        out = [LEAD, lines[0]]
        for line in lines[1:]:
            content = line.lstrip(" ")
            out.append(f" {self.marker(len(line) - len(content))}")
            if content:
                out.append(" " + content)
        return "".join(out)

    def encode_with_map(self, text: str) -> tuple[str, PosMap]:
        """`encode`, plus the offset map S5's span alignment needs."""
        self.check(text)
        lines = text.split("\n")
        src_starts: list[int] = []
        codec_starts: list[int] = []
        lengths: list[int] = []
        out: list[str] = [LEAD]
        codec_at = len(LEAD)
        src_at = 0

        def emit_content(content: str, src_off: int) -> None:
            nonlocal codec_at
            src_starts.append(src_off)
            codec_starts.append(codec_at)
            lengths.append(len(content))
            out.append(content)
            codec_at += len(content)

        emit_content(lines[0], 0)
        src_at = len(lines[0])
        for line in lines[1:]:
            content = line.lstrip(" ")
            indent = len(line) - len(content)
            mark = f" {self.marker(indent)}"
            out.append(mark)
            codec_at += len(mark)
            src_at += 1 + indent  # the '\n' and the indent it carries
            if content:
                out.append(" ")
                codec_at += 1
                emit_content(content, src_at)
            else:
                # An empty line still needs an anchor, or `to_codec` at its offset would jump to the
                # next line's content and a span ending on a blank line would be mis-placed.
                src_starts.append(src_at)
                codec_starts.append(codec_at)
                lengths.append(0)
            src_at += len(content)
        return "".join(out), PosMap(src_starts, codec_starts, lengths, len(text), codec_at)

    # ── decode ───────────────────────────────────────────────────────────────────────────────────
    def decode(self, codec: str) -> str:
        """Inverse of `encode`. Total on well-formed codec strings; garbage in yields garbage out.

        It does NOT raise on a malformed marker, deliberately: at sampling time the model emits
        token sequences that need not be well-formed, and `render_proof` must produce *something*
        for the verifier to reject with a real Lean error rather than a Python traceback.
        """
        if codec.startswith(LEAD):
            codec = codec[len(LEAD):]
        parts = self._marker_re().split(codec)
        out = [parts[0]]
        for i in range(1, len(parts), 2):
            # `min` rather than a raise: see MAX_INDENT. A sampled marker can carry arbitrarily many
            # digits, so the cast is bounded too — a 10,000-digit integer is not worth building to
            # then clamp it.
            digits = parts[i]
            n = MAX_INDENT if len(digits) > 6 else min(int(digits), MAX_INDENT)
            out.append("\n" + " " * n + parts[i + 1])
        return "".join(out)

    def _marker_re(self) -> re.Pattern[str]:
        """The one pattern `decode` splits on. Shared with `decode_with_map` so the two cannot
        disagree about where a marker starts — `test_decode_with_map_agrees_with_decode` pins it."""
        if self.newline_mark == NEWLINE_MARK:
            return _MARKER_RE
        nl = re.escape(self.newline_mark)
        return re.compile(r" " + nl + r"([0-9]+)(?: (?=[^" + nl + r"]|$))?")

    def _split_custom(self, codec: str) -> list[str]:
        return self._marker_re().split(codec)

    def decode_with_map(self, codec: str) -> tuple[str, PosMap]:
        """`decode`, plus the offset map a partial render needs to place its holes.

        The mirror of `encode_with_map`, and it exists for the same reason: `render_partial` knows
        where a hole sits in the CODEC string, and the doom predicate compares Lean's error position
        against the hole's position in the DECODED source. Deriving one from the other by re-running
        the split at the call site would be a second copy of `decode`'s rule, and the two would drift
        the first time a marker's shape changed.

        Copied runs map character-for-character; a ` ↵n ` run is rewritten and has no counterpart, so
        `PosMap`'s convention applies unchanged — an offset inside one maps to the content after it.
        """
        lead = len(LEAD) if codec.startswith(LEAD) else 0
        body = codec[lead:]
        src_starts: list[int] = []
        codec_starts: list[int] = []
        lengths: list[int] = []
        out: list[str] = []
        src_at = 0
        prev = 0

        def emit_copied(seg: str, codec_off: int) -> None:
            nonlocal src_at
            src_starts.append(src_at)
            codec_starts.append(codec_off)
            lengths.append(len(seg))
            out.append(seg)
            src_at += len(seg)

        for m in self._marker_re().finditer(body):
            emit_copied(body[prev:m.start()], lead + prev)
            digits = m.group(1)
            n = MAX_INDENT if len(digits) > 6 else min(int(digits), MAX_INDENT)
            out.append("\n" + " " * n)
            src_at += 1 + n
            prev = m.end()
        emit_copied(body[prev:], lead + prev)

        text = "".join(out)
        return text, PosMap(src_starts, codec_starts, lengths, len(text), len(codec))


#: The configuration every artifact is trained under. One instance, so no caller can pick markers.
CODEC: Final[LayoutCodec] = LayoutCodec()
