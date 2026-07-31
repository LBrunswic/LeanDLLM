"""Token↔character alignment: tactic spans for masking, premise occurrences for pointers.

TWO ALIGNMENTS, AND THEY ARE NOT THE SAME PROBLEM
─────────────────────────────────────────────────
**Tactic spans** (§6's masking granularity) start at a word boundary essentially always — a tactic
begins a line or follows `<;>`, `·`, `;`. So they mostly land on token boundaries already, and
`align_spans` measures how often "mostly" is, because the residue has to fall back to plain token
masking and be *counted* rather than silently masked wrong.

**Premise occurrences** (§5.3's pointers) do not. `simp only [Set.mem_setOf]` tokenises as
`▁[Set.mem` + `_setOf]` — the name shares its first token with the bracket and its last with the
closing one. There is no token subsequence that is the premise. So a pointer label cannot be made
by *substituting* into a tokenisation; the proof has to be tokenised in SEGMENTS around the
occurrences, which is what `gold_labels` does. Measured on the corpus, that is the common case and
not an edge one, so a design that assumed substitution would have failed on most proofs.

WHAT `base_names[k]` HOLDS, AND WHY IT IS THE WRITTEN TOKEN
───────────────────────────────────────────────────────────
`render_proof` splices `base_names[k]` verbatim, so for the render to reproduce the source it must
be the text that was *written*: `mem_setOf` where the source wrote `mem_setOf` under an `open Set`,
not the resolved `Set.mem_setOf`. The two differ often enough to matter and the rate is reported
(`tok.dep_written_full_frac`), because §5.3 presents BASE slots by full name and S6 has to decide
whether the model emits the written form or the resolved one. S5 measures the size of that choice;
it does not make it.

WHAT THIS MODULE REFUSES TO DECIDE
──────────────────────────────────
Which atom resolved to which premise is M1's judgement, made against the real environment. Redoing
it here from a name table would be a second resolver that can disagree with the first. So
`dep_occurrences` does the only thing a text module honestly can — it matches a written atom to a
dep when the dep IS that atom or ends with `.` + that atom — and it reports every atom that matches
two or more deps as ambiguous rather than picking one. On the corpus that residue is small and it
is a count, not a silence.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Iterable, Protocol, Sequence

from scmd.tok.codec import CODEC, LayoutCodec


class AlignError(ValueError):
    """A span or occurrence cannot be placed — offsets outside the text, or overlapping."""


class _Encoder(Protocol):
    def encode_codec(self, codec_text: str) -> list[int]: ...
    def encode_codec_with_offsets(
            self, codec_text: str) -> tuple[list[int], list[tuple[int, int]]]: ...


@dataclass(frozen=True)
class TokenSpan:
    """A character range and the tokens covering it."""

    char_start: int
    char_end: int
    tok_start: int          # inclusive
    tok_end: int            # exclusive
    #: both ends land on token boundaries, so the span can be masked exactly (§6). A leading space
    #: absorbed into the first token still counts: `▁rw` starting one character early is the
    #: boundary, not a miss.
    exact: bool
    kind: str = ""
    text: str = ""

    @property
    def n_tokens(self) -> int:
        return self.tok_end - self.tok_start


@dataclass
class SpanAlignment:
    """The per-declaration result plus the counts the S5 gate reads."""

    spans: list[TokenSpan]
    n_tokens: int

    @property
    def n(self) -> int:
        return len(self.spans)

    @property
    def n_exact(self) -> int:
        return sum(1 for s in self.spans if s.exact)

    @property
    def frac(self) -> float:
        return self.n_exact / self.n if self.n else 1.0

    @property
    def inexact(self) -> list[TokenSpan]:
        """The residue. §6 masks these by token rather than by span, and S5 counts them."""
        return [s for s in self.spans if not s.exact]

    @property
    def n_separable(self) -> int:
        """Spans whose covering token range touches no other span's.

        The weaker property, and the one §6's granularity actually rests on. A tactic that shares
        its last token with a following `;` can still be masked in full — the `;` goes with it and
        no other tactic is disturbed. A tactic that shares a token with its SIBLING cannot: masking
        one would partially mask the other, and "either masked in full or kept intact" fails.

        Reported beside `frac` rather than instead of it, because `frac` is what `gates.toml`
        pre-registered and a measurement does not get to choose its own definition after the fact.
        """
        ordered = sorted(self.spans, key=lambda s: (s.tok_start, s.tok_end))
        bad: set[int] = set()
        for i in range(len(ordered) - 1):
            if ordered[i].tok_end > ordered[i + 1].tok_start:
                bad.add(i)
                bad.add(i + 1)
        return len(ordered) - len(bad)


def _field(span: Any, key: str, default: Any) -> Any:
    """Read one field off a `TacticSpan` or off a raw `records.jsonl` dict.

    Both shapes reach here: the corpus pass streams dicts and would otherwise construct 1.8M
    dataclasses to read two integers each, and the tests use M1's own objects so that what the
    measurement computes and what the suite computes are the same function. The test asserting the
    two agree is `test_a_span_record_and_a_tactic_span_object_align_identically`.
    """
    if isinstance(span, dict):
        return span.get(key, default)
    return getattr(span, key, default)


def _content_start(codec: str, at: int) -> int:
    """A token beginning with the Metaspace space starts its CONTENT one character later.

    `▁rw` occupies `[14, 17)` of ` rw`, and the tactic starts at 15. Treating that as a miss would
    report almost every span as unaligned, since almost every pre-token carries the space before it.
    """
    return at + 1 if codec[at:at + 1] == " " else at


def align_spans(text: str, spans: Sequence[Any], tokenizer: _Encoder, *,
                base_offset: int = 0, codec: LayoutCodec = CODEC) -> SpanAlignment:
    """Place `spans` (M1 `TacticSpan`s, or anything with `char_start`/`char_end`) on token indices.

    `base_offset` is where `text` starts in the file the spans were resolved against — for a proof
    that is `decl.char_end - len(proof_source)`, which `test_the_proof_is_located_by_its_own_length`
    pins against the corpus.
    """
    enc, pm = codec.encode_with_map(text)
    ids, offs = tokenizer.encode_codec_with_offsets(enc)
    starts = [a for a, _ in offs]
    ends = [b for _, b in offs]
    out: list[TokenSpan] = []
    for s in spans:
        cs = int(_field(s, "char_start", 0)) - base_offset
        ce = int(_field(s, "char_end", 0)) - base_offset
        if not (0 <= cs <= ce <= len(text)):
            raise AlignError(f"span [{cs}, {ce}) outside a {len(text)}-character text; a wrong "
                             "base_offset places every span and reports none of them wrong")
        lo, hi = pm.to_codec(cs), pm.to_codec(ce)
        first = _bisect_right(ends, lo)          # first token whose end is > lo
        last = _bisect_left(starts, hi)          # one past the last token whose start is < hi
        if last <= first:                        # a zero-width span, or one inside a single token
            last = min(first + 1, len(ids))
        exact = (first < len(offs)
                 and _content_start(enc, starts[first]) == lo
                 and ends[last - 1] == hi)
        out.append(TokenSpan(char_start=cs, char_end=ce, tok_start=first, tok_end=last,
                             exact=exact, kind=str(_field(s, "kind", "") or ""), text=text[cs:ce]))
    return SpanAlignment(spans=out, n_tokens=len(ids))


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


# ══ premise occurrences ══════════════════════════════════════════════════════════════════════════

@dataclass(frozen=True)
class DepOccurrence:
    """One place a premise is named in the proof text."""

    dep: str                # the resolved full name — the BASE slot's identity
    written: str            # the token as the source spells it; what `render_proof` must emit
    char_start: int
    char_end: int

    @property
    def is_full_name(self) -> bool:
        return self.written == self.dep


@dataclass
class DepAlignment:
    occurrences: list[DepOccurrence]
    #: atoms matching two or more deps. Not resolved here — see the module docstring.
    ambiguous: list[str]
    #: deps named by no atom at all. Expected and non-zero: canonicalisation adds premises to a
    #: `simp only [...]` list, and `usedConstants` can confirm a dep whose token the lexer skipped.
    unwritten: list[str]

    @property
    def n_full(self) -> int:
        return sum(1 for o in self.occurrences if o.is_full_name)


def dep_occurrences(proof_source: str, deps: Iterable[str]) -> DepAlignment:
    """Where each dep is written. Textual, deliberately — see the module docstring.

    Uses M1's `lean_atoms`, so comments, string literals and dot-notation on a term are handled by
    the same lexer that produced the deps in the first place rather than by a second regex here.
    """
    from scmd.lean.deps import lean_atoms

    by_suffix: dict[str, list[str]] = {}
    for d in deps:
        by_suffix.setdefault(d, []).append(d)
        parts = d.split(".")
        for i in range(1, len(parts)):
            by_suffix.setdefault(".".join(parts[i:]), []).append(d)

    occ: list[DepOccurrence] = []
    ambiguous: list[str] = []
    seen: set[str] = set()
    for a in lean_atoms(proof_source):
        if a.dot_on_term:
            continue
        hits = by_suffix.get(a.text)
        if not hits:
            continue
        if len(set(hits)) > 1:
            ambiguous.append(a.text)
            continue
        occ.append(DepOccurrence(dep=hits[0], written=a.text,
                                 char_start=a.char_start, char_end=a.char_end))
        seen.add(hits[0])
    return DepAlignment(occurrences=occ, ambiguous=ambiguous,
                        unwritten=[d for d in deps if d not in seen])


# ══ gold labels ══════════════════════════════════════════════════════════════════════════════════

def canonical_text(text: str, occurrences: Sequence[DepOccurrence], base_names: Sequence[str],
                   slots: dict[str, int]) -> str:
    """The proof with every premise occurrence written as its slot's name. The model's target.

    §5.3 gives a premise ONE slot serving every occurrence, so a pointer renders one string — and
    mathlib writes the same premise two ways in the same proof often enough that this is not a
    corner: `Set.ext` beside a bare `ext`, `IsPreconnected.subset_closure` beside `subset_closure`.
    A label sequence therefore cannot reproduce the raw source, and it does not have to: the plan's
    criterion is that it reproduces the CANONICALISED source, which is this.

    Measured over the corpus, this rewrites the 50.7% of premise occurrences that are written in
    abbreviated form (`tok.dep_written_full_frac`). Fully-qualified names always resolve in Lean, so
    the canonical text elaborates wherever the original did — which S5's `lean` tier checks rather
    than assumes.
    """
    out: list[str] = []
    at = 0
    for o in sorted(occurrences, key=lambda x: x.char_start):
        slot = slots.get(o.dep)
        if slot is None or o.char_start < at:
            continue
        out.append(text[at:o.char_start])
        out.append(base_names[slot])
        at = o.char_end
    out.append(text[at:])
    return "".join(out)


def gold_labels(text: str, occurrences: Sequence[DepOccurrence], slots: dict[str, int],
                tokenizer: _Encoder, vocab_size: int, *, base_names: Sequence[str],
                codec: LayoutCodec = CODEC) -> list[int]:
    """The label sequence a model is trained to emit, over the CANONICAL text.

    Built by SEGMENTS, not by substitution: the canonical string is cut at each occurrence, the
    pieces between are encoded independently, and `vocab_size + slot` goes in the gap. That is
    forced by the tokenisation — a premise inside `simp only [...]` shares its first token with the
    bracket and its last with the closing one, so there is no token subsequence to replace — and it
    is also what makes the render exact by construction: every piece is a codec substring that
    `decode_codec` returns verbatim.
    """
    canon = canonical_text(text, occurrences, base_names, slots)
    enc, pm = codec.encode_with_map(canon)

    # Re-locate the occurrences in the canonical text: replacing one shifts every later offset.
    cuts: list[tuple[int, int, int]] = []
    shift = 0
    at = 0
    for o in sorted(occurrences, key=lambda x: x.char_start):
        slot = slots.get(o.dep)
        if slot is None or o.char_start < at:
            continue
        start = o.char_start + shift
        end = start + len(base_names[slot])
        cuts.append((pm.to_codec(start), pm.to_codec(end), slot))
        shift += len(base_names[slot]) - (o.char_end - o.char_start)
        at = o.char_end
    for (a, b, _), (c, _d, _) in zip(cuts, cuts[1:]):
        if b > c:
            raise AlignError(f"overlapping premise occurrences at codec [{a}, {b}) and [{c}, ...)")

    ids: list[int] = []
    pos = 0
    for lo, hi, slot in cuts:
        if lo > pos:
            ids.extend(tokenizer.encode_codec(enc[pos:lo]))
        if enc[lo:hi] != base_names[slot]:
            raise AlignError(f"slot {slot} maps to codec {enc[lo:hi]!r}, expected "
                             f"{base_names[slot]!r} — the offset shift is wrong")
        ids.append(vocab_size + slot)
        pos = hi
    if pos < len(enc):
        ids.extend(tokenizer.encode_codec(enc[pos:]))
    return ids
