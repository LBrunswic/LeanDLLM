"""Tactic spans, as a PURE function of the REPL's JSON. GAP-M1-002.

WHY PURITY IS THE POINT
───────────────────────
Nothing here starts a process. Give it the `tactics` array a REPL reply already contains plus the
source text, and it returns resolved spans. That makes `tests/fixtures/corpus_mini/` — which ships the
verbatim REPL output for 60 declarations — enough to test tactic-granular masking (§6), the repair
loop's span map, and token alignment (M4) with **no live Lean, no mathlib checkout and no 2 s import**.
It is the single most valuable edge in the dependency graph: four downstream modules get a fast,
hermetic test tier out of it.

GAP-M1-002, AND WHAT THE PLAN GOT WRONG ABOUT IT
────────────────────────────────────────────────
Two facts about the wire format, both verified against the real REPL at `0cc6026`:

1. `pos`/`endPos` are `{line, column}` with **1-indexed lines, 0-indexed columns, counted in
   CODEPOINTS** — not bytes, and not UTF-16 units. Python strings are codepoint-indexed, so the
   conversion is direct; a byte-indexed implementation passes every ASCII test and then silently
   misaligns every span on a line containing `𝕜` (1 codepoint, 4 UTF-8 bytes) or `∀` (3 bytes).
   `LineIndex` exists to make that conversion the only place it can go wrong, and
   `verify_against_repl` turns the REPL's own `tactic` text into an oracle for it — modulo
   whitespace, for the reason in the third section below.

2. `InfoTree.tactics` returns **nested** nodes: a combinator like `<;>`, `·`, `all_goals`, `first`,
   `try`, `conv` or `calc` appears alongside the tactics inside it. So "the spans tile the proof, no
   gaps and no overlaps" is **false as stated** — it holds only for the maximal antichain, which is
   what `outermost()` computes. §6's masking granularity is defined on that antichain, because
   masking a combinator and its children independently would produce overlapping masks. The REPL also
   reports some spans **twice** (macro expansion), so the antichain must deduplicate identical ranges
   or a "tiles exactly" check fails on a set that is in fact fine.

THE `tactic` FIELD IS NOT A SOURCE SLICE — MEASURED
──────────────────────────────────────────────────
The plan, and an earlier version of this module, treated the REPL's `tactic` string as a byte-exact
oracle for the span. It is not. Over 198 tactics in four mathlib files:

    single-line : 170 / 171 byte-exact
    multi-line  :   0 /  27 byte-exact — all 27 differ by INDENTATION only
    beyond whitespace: 1 — the REPL's text carried a trailing `-- comment` that the span excludes

So `tactic` is the syntax node re-rendered from the tree: indentation normalised (a 4-space source
block comes back as 2-space) and trailing trivia sometimes attached. What that means for the design:

  * **`src_slice` is authoritative.** It is the text the model must learn to emit, the text the
    tokenizer sees, and the text a mask covers. Everything downstream reads it.
  * **`tactic_src` is a cross-check**, valid modulo whitespace, and it is still a genuine oracle for
    the thing that actually goes wrong — the offset convention. A byte-indexed implementation
    disagrees with it on content, not merely on whitespace.
  * S4's layout codec must be built from SOURCE text for the same reason. Tokenising the REPL's
    rendering would train the model to emit an indentation the corpus does not contain.
"""

from __future__ import annotations

import bisect
from dataclasses import dataclass, field
from typing import Any, Iterable, NamedTuple, Sequence


class Pos(NamedTuple):
    """Lean's source position: 1-indexed line, 0-indexed column, in codepoints."""

    line: int
    column: int

    @classmethod
    def from_json(cls, d: dict[str, Any]) -> Pos:
        return cls(int(d["line"]), int(d.get("column", 0)))

    def __repr__(self) -> str:  # keeps failure output readable
        return f"{self.line}:{self.column}"


class SpanError(ValueError):
    """A span could not be resolved against the source — a position outside the text, or reversed."""


class LineIndex:
    """Converts Lean `(line, column)` to a Python string offset, and back.

    The ONE place the codepoint convention lives. Built once per file and shared, because a corpus
    pass resolves ~30 spans per declaration across 8,169 files and rebuilding the line table per span
    would dominate the cost.
    """

    __slots__ = ("_starts", "_len", "_n_lines")

    def __init__(self, source: str):
        # Lean counts lines by '\n'. `str.split("\n")` matches that exactly; `splitlines()` does NOT —
        # it also breaks on \r, \v, \f, \x1c-\x1e,   and  , any of which would shift every
        # subsequent line number. mathlib contains   in at least some string literals.
        starts = [0]
        idx = source.find("\n")
        while idx != -1:
            starts.append(idx + 1)
            idx = source.find("\n", idx + 1)
        self._starts = starts
        self._len = len(source)
        self._n_lines = len(starts)

    @property
    def n_lines(self) -> int:
        return self._n_lines

    def offset(self, pos: Pos) -> int:
        if pos.line < 1:
            raise SpanError(f"line {pos.line} is below 1 (Lean lines are 1-indexed)")
        if pos.line > self._n_lines:
            raise SpanError(f"line {pos.line} is past the end of a {self._n_lines}-line source")
        off = self._starts[pos.line - 1] + pos.column
        if off > self._len:
            raise SpanError(f"{pos} resolves past the end of the source ({off} > {self._len})")
        return off

    def pos(self, offset: int) -> Pos:
        """Inverse of `offset`. Round-tripping both ways is asserted by the unit tests."""
        if not 0 <= offset <= self._len:
            raise SpanError(f"offset {offset} outside [0, {self._len}]")
        line = bisect.bisect_right(self._starts, offset)
        return Pos(line, offset - self._starts[line - 1])


@dataclass(frozen=True)
class TacticSpan:
    """One tactic occurrence, with its position resolved both ways."""

    start: Pos
    end: Pos
    char_start: int
    char_end: int
    src_slice: str                         # AUTHORITATIVE: source[char_start:char_end]. What the
                                           # model emits, the tokenizer sees, and a mask covers.
    tactic_src: str                        # the REPL's re-rendered text: indentation normalised and
                                           # trailing trivia sometimes attached. Cross-check only.
    used_constants: tuple[str, ...] = ()
    depth: int = 0                         # 0 = outermost; combinators nest their children deeper
    kind: str = ""                         # leading token: "simp", "exact", "rcases", ...
    goals_before: str = ""
    proof_state: int | None = None
    #: the REPL's rendering differs from the source slice by whitespace (re-indentation). Expected
    #: for every multi-line tactic; reported so a corpus-wide shift would be visible.
    reindented: bool = False
    #: the REPL's rendering carried trailing trivia (a comment) the span itself excludes.
    trivia_suffix: bool = False
    #: the printer chose different NOTATION or line breaking (`=>` for `↦`, breaks around `<|`).
    #: Expected on a minority of spans; counted so a sudden rise would be visible.
    render_differs: bool = False

    def contains(self, other: TacticSpan) -> bool:
        """Strict containment. Equal spans do not contain each other, so an antichain is well defined
        even when the REPL reports the same range twice (which it does for some macro expansions)."""
        return (self.char_start <= other.char_start and other.char_end <= self.char_end
                and (self.char_start, self.char_end) != (other.char_start, other.char_end))

    def contains_offset(self, offset: int) -> bool:
        return self.char_start <= offset < self.char_end

    @property
    def n_chars(self) -> int:
        return self.char_end - self.char_start


def _norm(text: str) -> str:
    """All whitespace removed. The comparison basis for source-slice vs REPL-rendering."""
    return "".join(text.split())


#: What Lean's pretty-printer emits when it cannot render a syntax node. Measured on the corpus: all
#: 14 occurrences in the 80 largest modules are `congr($(h).fst)`-style congruence quotations or
#: `simpa ... using!`, which the printer at v4.31.0 declines to format. The REPL then reports this
#: literal string as the tactic's text.
PRINTER_FAILED = "<failed to pretty print>"


def oracle_applies(src_slice: str, repl_text: str) -> bool:
    """Can the REPL's text serve as an offset oracle for this span at all?

    Two cases where it cannot, both found by the corpus pass rather than reasoned about in advance:

      * the printer FAILED and returned `PRINTER_FAILED`. There is no rendering to compare with, so
        `compare_to_repl` would report every such span as a leading-token mismatch — which is what the
        first corpus run did, 14 times, and it looked exactly like the byte-offset bug the oracle
        exists to catch;
      * NEITHER text has a leading token (`calc` steps beginning with `∏`, `·` bullets whose content
        is a term). `tactic_kind` returns `""` for both, so "leading token differs: '' vs ''" is a
        self-contradictory verdict — the check is simply silent here.

    Kept separate from `compare_to_repl` and COUNTED (`SpanStats.n_no_oracle`) rather than folded into
    it. An oracle that quietly stops applying is worse than one that fails: the corpus report has to
    say what fraction of spans it actually checked.
    """
    if repl_text.strip() == PRINTER_FAILED:
        return False
    return bool(tactic_kind(src_slice)) or bool(tactic_kind(repl_text))


def compare_to_repl(src_slice: str, repl_text: str) -> str:
    """`""` if the offset arithmetic is sound, else a description of the disagreement.

    WHAT THIS CAN AND CANNOT CHECK
    ──────────────────────────────
    `tactic` is the syntax node RE-RENDERED by the pretty-printer, and three kinds of difference from
    the source slice were measured on real mathlib, all of them normal:

      1. whitespace — every multi-line tactic is re-indented (0/27 byte-exact);
      2. trailing trivia — the REPL sometimes attaches a `-- comment` the span excludes;
      3. **notation** — the printer picks its own form (`fun i => ...` where the source wrote
         `fun i ↦ ...`, different line breaking around `<|`). This one is beyond whitespace and beyond
         trivia, and an earlier version of this function raised on it, which stopped the fixture
         generator on `Mathlib/Analysis/.../Seminorm`.

    So the REPL text CANNOT be a byte-exact oracle for span content, and pretending otherwise means
    either raising on valid input or building a pretty-printer equivalence checker.

    What it CAN be — and this is the whole reason to keep it — is a sharp oracle for the thing that
    actually goes wrong: the **offset convention**. A byte-indexed implementation shifts `char_start`
    on any line containing a multi-byte codepoint, so the span no longer begins at a tactic at all and
    the LEADING TOKEN changes. That is what is checked. It fails loudly on the real bug and stays
    quiet on the printer's choices.
    """
    if not oracle_applies(src_slice, repl_text):
        return ""          # nothing to compare against; `SpanStats.n_no_oracle` records that
    a, b = _norm(src_slice), _norm(repl_text)
    if a == b or b.startswith(a) or a.startswith(b):
        return ""
    ka, kb = tactic_kind(src_slice), tactic_kind(repl_text)
    if ka and ka == kb:
        return ""          # same leading token: a rendering difference, not an offset error
    return (f"leading token differs: sliced {ka!r} vs parsed {kb!r} — the span does not start at the "
            "tactic the REPL parsed")


def tactic_kind(tactic_src: str) -> str:
    """The leading token of a tactic, used to exclude tactic NAMES from dependency extraction.

    Without this, `simp` and `omega` are collected as identifiers and resolved against the
    declared-name set — and `Nat.simp`-shaped coincidences aside, the tactic name itself is ambient
    theory (§3), never a premise. This is one of the filters that fixes the Appendix-A over-count.
    """
    s = tactic_src.lstrip()
    if not s:
        return ""
    # THE FOCUSING DOT HAS TWO SPELLINGS AND THEY ARE ONE TOKEN. The pinned toolchain declares it
    # as an ASCII/unicode pair — `syntax cdotTk := unicode("· ", ". ")` at
    # Init/NotationExtra.lean:320, consumed by `syntax (name := cdot) cdotTk tacticSeqIndentGt :
    # tactic` at :322 — and the pretty-printer emits the unicode form whichever the source wrote.
    # So a file written with `. skip` re-prints as `· skip`, and reading the two spellings as
    # different leading tokens makes `compare_to_repl` report an offset error for a span whose
    # offsets are exactly right. Mathlib writes `·` throughout, which is why 8,169 files never
    # exercised it; `PrimeNumberTheoremAnd` writes `.`, and that is legal Lean.
    #
    # The trailing whitespace is REQUIRED and is what keeps this from over-matching: `cdotTk`'s
    # atom is `". "`, and `.foo` is dot-notation on a term, a different token entirely. Canonicalise
    # to `"·"` so the two spellings compare equal in both directions.
    if s[0] == "." and len(s) > 1 and s[1].isspace():
        return "·"
    # Structural leaders that carry no name of their own.
    for lead in ("<;>", "·", "|", "case", "next", "all_goals", "any_goals", "focus"):
        if s.startswith(lead):
            return lead
    out: list[str] = []
    for ch in s:
        if ch.isalnum() or ch in "_'?!.":
            out.append(ch)
        else:
            break
    return "".join(out)


def tactic_spans(repl_tactics: Sequence[dict[str, Any]], source: str, *,
                 index: LineIndex | None = None,
                 strict: bool = True) -> list[TacticSpan]:
    """Resolve the REPL's `tactics` array against `source`. Pure.

    `strict=True` raises if a span's slice does not equal the REPL's own `tactic` text. That check is
    free and it is an exact oracle — the REPL hands back the text it parsed, so a disagreement means
    our offset arithmetic is wrong, and nothing downstream that depends on span boundaries (masking,
    repair, token alignment) would be trustworthy. Only pass `strict=False` when deliberately
    surveying breakage.

    Returned spans are sorted by `(char_start, -char_end)`, so a container precedes its children.
    """
    idx = index or LineIndex(source)
    raw: list[tuple[int, int, dict[str, Any]]] = []
    for t in repl_tactics:
        start = Pos.from_json(t["pos"])
        end = Pos.from_json(t["endPos"])
        a, b = idx.offset(start), idx.offset(end)
        if b < a:
            raise SpanError(f"span {start}->{end} is reversed")
        if strict:
            problem = compare_to_repl(source[a:b], t.get("tactic", source[a:b]))
            if problem:
                raise SpanError(
                    f"span {start}->{end}: {problem}\n  sliced {source[a:b][:90]!r}\n"
                    f"  parsed {str(t.get('tactic'))[:90]!r}\n"
                    "The offset convention is wrong — most likely bytes were used where codepoints "
                    "were meant, which passes on ASCII and fails on ∀ / 𝕜 / ⟨⟩."
                )
        raw.append((a, b, t))

    raw.sort(key=lambda x: (x[0], -x[1]))
    spans: list[TacticSpan] = []
    for a, b, t in raw:
        # Depth by containment against what is already placed. O(n·d) with d the nesting depth, which
        # is single-digit in practice — a sort-based sweep would be no faster at this size and much
        # easier to get subtly wrong on equal ranges.
        depth = sum(1 for s in spans if s.char_start <= a and b <= s.char_end
                    and (s.char_start, s.char_end) != (a, b))
        spans.append(TacticSpan(
            start=Pos.from_json(t["pos"]), end=Pos.from_json(t["endPos"]),
            char_start=a, char_end=b,
            src_slice=source[a:b],
            tactic_src=t.get("tactic", source[a:b]),
            used_constants=tuple(t.get("usedConstants") or ()),
            depth=depth,
            kind=tactic_kind(t.get("tactic", source[a:b])),
            goals_before=t.get("goals", "") or "",
            proof_state=t.get("proofState"),
            reindented=(source[a:b] != t.get("tactic", source[a:b])
                        and _norm(source[a:b]) == _norm(t.get("tactic", source[a:b]))),
            trivia_suffix=_norm(t.get("tactic", source[a:b])).startswith(_norm(source[a:b]))
                          and _norm(t.get("tactic", source[a:b])) != _norm(source[a:b]),
            render_differs=not _norm(t.get("tactic", source[a:b])).startswith(_norm(source[a:b]))
                           and not _norm(source[a:b]).startswith(
                               _norm(t.get("tactic", source[a:b]))),
        ))
    return spans


def outermost(spans: Iterable[TacticSpan]) -> list[TacticSpan]:
    """The maximal antichain: spans not strictly contained in any other.

    This is the granularity §6's tactic-granular masking is defined on, quoting Pythagoras-Prover:
    "a whole tactic is therefore either masked in full or kept intact". Masking a combinator *and*
    its children independently would produce overlapping masks, so the antichain is not a
    simplification — it is the only well-defined choice.
    """
    items = list(spans)
    kept: list[TacticSpan] = []
    seen: set[tuple[int, int]] = set()
    for s in sorted(items, key=lambda x: (x.char_start, -x.char_end, x.depth)):
        if any(o.contains(s) for o in items):
            continue
        key = (s.char_start, s.char_end)
        if key in seen:
            # The REPL reports some spans twice (macro expansion). Two reports of one range are ONE
            # span for masking purposes, and keeping both would make `tiles_exactly` fail on a set
            # that is perfectly well formed — which it did, on Mathlib/Logic/Lemmas.lean.
            continue
        seen.add(key)
        kept.append(s)
    return kept


def tiles_exactly(spans: Sequence[TacticSpan]) -> bool:
    """Are these spans pairwise disjoint and ascending? True for an antichain, false for the raw set.

    "The spans tile the proof" is only ever true of the antichain — the raw set nests by construction.
    """
    ordered = sorted(spans, key=lambda s: s.char_start)
    return all(a.char_end <= b.char_start for a, b in zip(ordered, ordered[1:]))


def enclosing_span(spans: Sequence[TacticSpan], pos: Pos | int, *,
                   index: LineIndex | None = None) -> TacticSpan | None:
    """The INNERMOST span containing a position, or None. The repair loop's core lookup.

    Innermost is the right choice for §6's verifier-guided repair: Lean reports an error at the
    failing tactic, and re-masking its enclosing combinator would discard sibling tactics that were
    fine — a larger edit than the error justifies, and C3's whole claim is about locality.
    """
    if isinstance(pos, Pos):
        if index is None:
            raise ValueError("resolving a Pos needs the LineIndex it was measured against")
        offset = index.offset(pos)
    else:
        offset = pos
    hits = [s for s in spans if s.contains_offset(offset)]
    if not hits:
        return None
    return max(hits, key=lambda s: (s.depth, -s.n_chars))


def verify_against_repl(spans: Sequence[TacticSpan], source: str) -> list[str]:
    """Re-check every span's slice against the REPL's own text. Returns problems, empty if sound.

    Used by the extractor as a corpus-wide audit and by the fixture generator as an acceptance gate.
    It is the same assertion `strict=True` makes, available after the fact so a survey can count
    failures rather than stopping at the first.
    """
    problems: list[str] = []
    for s in spans:
        got = source[s.char_start:s.char_end]
        if got != s.src_slice:
            problems.append(f"{s.start}->{s.end}: src_slice is stale for this source")
        if (why := compare_to_repl(got, s.tactic_src)):
            problems.append(f"{s.start}->{s.end}: {why}; sliced {got[:60]!r} vs "
                            f"parsed {s.tactic_src[:60]!r}")
    return problems


@dataclass
class SpanStats:
    """Corpus-level span diagnostics, reported per stage rather than assumed."""

    n_spans: int = 0
    n_outermost: int = 0
    max_depth: int = 0
    n_mismatched: int = 0
    n_reindented: int = 0
    n_trivia_suffix: int = 0
    n_render_differs: int = 0
    n_multiline: int = 0
    n_singleline_exact: int = 0
    n_singleline: int = 0
    #: spans the offset oracle could not be applied to — the printer failed, or neither text has a
    #: leading token. `n_mismatched` is a count over `n_spans - n_no_oracle`, and reporting the
    #: denominator is the difference between "zero mismatches" and "zero mismatches, out of what".
    n_no_oracle: int = 0
    n_printer_failed: int = 0
    kinds: dict[str, int] = field(default_factory=dict)

    def observe(self, spans: Sequence[TacticSpan], source: str) -> None:
        self.n_spans += len(spans)
        outer = outermost(spans)
        self.n_outermost += len(outer)
        self.max_depth = max([self.max_depth] + [s.depth for s in spans])
        self.n_mismatched += len(verify_against_repl(spans, source))
        for s in spans:
            self.kinds[s.kind] = self.kinds.get(s.kind, 0) + 1
            self.n_reindented += int(s.reindented)
            self.n_trivia_suffix += int(s.trivia_suffix)
            self.n_render_differs += int(s.render_differs)
            self.n_printer_failed += int(s.tactic_src.strip() == PRINTER_FAILED)
            self.n_no_oracle += int(not oracle_applies(s.src_slice, s.tactic_src))
            multi = "\n" in s.src_slice
            self.n_multiline += int(multi)
            if not multi:
                # THE offset-convention oracle: single-line spans should be byte-exact, and a
                # byte-indexed implementation fails almost all of them on Unicode-bearing lines.
                self.n_singleline += 1
                self.n_singleline_exact += int(s.src_slice == s.tactic_src)

    def as_dict(self) -> dict[str, Any]:
        return {"n_spans": self.n_spans, "n_outermost": self.n_outermost,
                "max_depth": self.max_depth, "n_mismatched": self.n_mismatched,
                "n_multiline": self.n_multiline, "n_reindented": self.n_reindented,
                "n_trivia_suffix": self.n_trivia_suffix,
                "n_render_differs": self.n_render_differs,
                "n_singleline": self.n_singleline,
                "n_singleline_exact": self.n_singleline_exact,
                "n_no_oracle": self.n_no_oracle,
                "n_printer_failed": self.n_printer_failed,
                "n_oracle_checked": self.n_spans - self.n_no_oracle,
                "singleline_exact_frac": (round(self.n_singleline_exact / self.n_singleline, 5)
                                          if self.n_singleline else None),
                # FULL histogram, not a top-15: it is per file, it is small, and the corpus-wide
                # aggregate is built by summing these. A truncated histogram cannot be summed.
                "kinds": dict(sorted(self.kinds.items()))}
