"""Span resolution, pure. The codepoint convention and the antichain.

Two assertions here are the ones that matter. `LineIndex` must count lines exactly as Lean does, and
offsets must be in codepoints — a byte-indexed implementation passes every ASCII case and then
misaligns every span on a line containing `𝕜` or `∀`, which is most of mathlib. And `outermost()` must
produce a genuine antichain, because §6's tactic-granular masking is defined on it and overlapping
masks are not a thing that can be expressed.
"""

from __future__ import annotations

import pytest

from scmd.lean.tactics import (LineIndex, Pos, SpanError, SpanStats, compare_to_repl,
                               enclosing_span, outermost, tactic_kind, tactic_spans, tiles_exactly,
                               verify_against_repl)


def mk(pos, endpos, tactic, used=(), goals=""):
    return {"pos": {"line": pos[0], "column": pos[1]},
            "endPos": {"line": endpos[0], "column": endpos[1]},
            "tactic": tactic, "usedConstants": list(used), "goals": goals}


# ══ LineIndex ════════════════════════════════════════════════════════════════════════════════════
def test_offsets_are_codepoints_not_bytes():
    """THE test. `∀` is 1 codepoint and 3 UTF-8 bytes; `𝕜` is 1 and 4."""
    src = "theorem t (𝕜 : Type) : ∀ x : 𝕜, x = x := by\n  intro x\n  rfl\n"
    idx = LineIndex(src)
    # `by` starts at column 39 in codepoints. In bytes it would be 39 + 3(∀) + 2*3(𝕜 is 4 bytes each,
    # so +3 each) = considerably further along, and the slice would land mid-token.
    col = src.split("\n")[0].index("by")
    assert idx.offset(Pos(1, col)) == src.index("by")
    assert src[idx.offset(Pos(1, col)):idx.offset(Pos(1, col + 2))] == "by"
    assert idx.offset(Pos(2, 2)) == src.index("intro")
    assert len(src.encode("utf-8")) > len(src), "the fixture must actually contain multi-byte chars"


def test_line_splitting_matches_lean_not_splitlines():
    """Lean breaks lines on `\\n` only. `str.splitlines()` also breaks on \\x0b, \\x0c, \\x85, \\u2028
    and more — any of which would shift every subsequent line number by one."""
    src = "a\x0bb\nc\n"
    assert len("a\x0bb\nc\n".splitlines()) == 3          # splitlines sees three
    assert LineIndex(src).n_lines == 3                   # find("\n") sees two + trailing
    idx = LineIndex(src)
    assert idx.offset(Pos(2, 0)) == src.index("c")


def test_offset_and_pos_round_trip():
    src = "one\ntwo\nthree ∀\nfour\n"
    idx = LineIndex(src)
    for line in range(1, idx.n_lines + 1):
        for col in range(0, 4):
            try:
                off = idx.offset(Pos(line, col))
            except SpanError:
                continue
            assert idx.pos(off) == Pos(line, col)
    for off in range(len(src) + 1):
        assert idx.offset(idx.pos(off)) == off


@pytest.mark.parametrize("bad", [Pos(0, 0), Pos(-1, 0), Pos(99, 0)])
def test_out_of_range_positions_raise(bad):
    """Silently clamping would produce a plausible-looking span pointing at the wrong text."""
    with pytest.raises(SpanError):
        LineIndex("a\nb\n").offset(bad)


def test_column_past_end_of_source_raises():
    with pytest.raises(SpanError, match="past the end"):
        LineIndex("ab\n").offset(Pos(2, 5))


# ══ span resolution ══════════════════════════════════════════════════════════════════════════════
def test_spans_resolve_and_carry_the_source_slice():
    src = "by\n  intro h\n  exact h\n"
    spans = tactic_spans([mk((2, 2), (2, 9), "intro h"), mk((3, 2), (3, 9), "exact h")], src)
    assert [s.src_slice for s in spans] == ["intro h", "exact h"]
    assert [s.kind for s in spans] == ["intro", "exact"]
    assert all(src[s.char_start:s.char_end] == s.src_slice for s in spans)


def test_a_wrong_offset_convention_is_caught_by_the_leading_token():
    """The sharp discriminator. A shifted start no longer begins at the tactic the REPL parsed."""
    src = "by\n  intro h\n"
    with pytest.raises(SpanError, match="leading token differs"):
        tactic_spans([mk((2, 4), (2, 9), "intro h")], src)


def test_reversed_span_raises():
    with pytest.raises(SpanError, match="reversed"):
        tactic_spans([mk((2, 9), (2, 2), "x")], "by\n  intro h\n")


def test_spans_are_sorted_container_before_child():
    #  col: 0 1 2...
    #       "  simp <;> omega"  -> simp at 2..6, omega at 11..16
    src = "by\n  simp <;> omega\n"
    spans = tactic_spans([mk((2, 11), (2, 16), "omega"),
                          mk((2, 2), (2, 16), "simp <;> omega")], src, strict=False)
    assert spans[0].char_start <= spans[1].char_start
    assert spans[0].depth == 0 and spans[0].src_slice == "simp <;> omega"
    assert spans[1].depth == 1 and spans[1].src_slice == "omega"


# ══ the REPL-text comparison ═════════════════════════════════════════════════════════════════════
def test_whitespace_only_difference_is_tolerated():
    """Measured: 0/27 multi-line tactics are byte-exact; all differ only by re-indentation."""
    assert compare_to_repl("have h : p := by\n    exact q", "have h : p := by\n  exact q") == ""


def test_trailing_trivia_on_the_repl_side_is_tolerated():
    """Measured on Mathlib/Order/Basic.lean: the REPL attached a `-- comment` the span excludes."""
    assert compare_to_repl("rw [foo]", "rw [foo]\n  -- readability\n  ") == ""


def test_notation_rerendering_is_tolerated_when_the_leading_token_matches():
    """The pretty-printer picks its own form — `=>` where the source wrote `↦`. Raising on this
    stopped the fixture generator, and tolerating it costs nothing because the offset error we care
    about changes the LEADING token, not the notation."""
    assert compare_to_repl("refine f fun i ↦ g i", "refine\n  f fun i => g i") == ""


def test_a_genuinely_different_tactic_is_not_tolerated():
    assert compare_to_repl("simp [h]", "omega") != ""
    assert "leading token differs" in compare_to_repl("simp [h]", "omega")


@pytest.mark.parametrize("src,kind", [
    ("simp only [h]", "simp"), ("exact h.mp x", "exact"), ("rcases h with ⟨a, b⟩", "rcases"),
    ("· exact h", "·"), ("simp <;> omega", "simp"), ("<;> omega", "<;>"),
    ("all_goals simp", "all_goals"), ("calc a = b := h", "calc"), ("exact?", "exact?"),
    ("  \n  intro x", "intro"), ("", ""),
    # `cdotTk := unicode("· ", ". ")` — one token, two spellings, canonicalised to the unicode one.
    (". skip", "·"), (". exact h", "·"), (".\n  simp", "·"), ("  . rfl", "·"),
    # ...and the trailing whitespace is what stops it eating dot-notation on a term.
    (".intro", ".intro"), (".", "."),
])
def test_tactic_kind_extracts_the_leading_token(src, kind):
    """Used to exclude tactic NAMES from dependency extraction — `simp` is ambient theory (§3), never
    a premise, and collecting it would be one more source of the Appendix-A over-count."""
    assert tactic_kind(src) == kind


def test_the_two_spellings_of_the_focusing_dot_are_one_token():
    """`syntax cdotTk := unicode("· ", ". ")` (Init/NotationExtra.lean:320 at the pinned v4.31.0),
    consumed by `syntax (name := cdot) cdotTk tacticSeqIndentGt : tactic` at :322. The
    pretty-printer emits the unicode form whichever the source wrote, so a file written with `.`
    round-trips through the REPL as `·` — and reading those as different leading tokens made
    `compare_to_repl` report an offset error for a span whose offsets were exactly right.

    Measured: it is the whole of `corpus.span_mismatches = 2` over v3d's 1,315,537 checked spans,
    both in `PrimeNumberTheoremAnd/IEANTN/RosserSchoenfeld/RosserSchoenfeldPrime.lean`. Mathlib
    writes `·` throughout, which is why 8,169 files never exercised it.
    """
    assert compare_to_repl(". skip", "· skip") == ""
    assert compare_to_repl("· skip", ". skip") == ""
    # The real pair, verbatim from the extractor's own diagnostic: the printer also re-indents.
    assert compare_to_repl(". tactic =>\n            rw [Measure.restrict_apply]",
                           "·\n  tactic =>\n    rw [Measure.restrict_apply]") == ""
    # And a genuine offset error still fails, so the tolerance is not a hole.
    assert "leading token differs" in compare_to_repl(". skip", "omega")


# ══ the antichain ════════════════════════════════════════════════════════════════════════════════
def _nested():
    src = "by\n  constructor <;> simp\n"
    return src, tactic_spans([
        mk((2, 2), (2, 22), "constructor <;> simp"),   # the combinator
        mk((2, 2), (2, 13), "constructor"),            # child
        mk((2, 18), (2, 22), "simp"),                  # child
    ], src, strict=False)


def test_nesting_produces_depth_and_the_raw_set_does_not_tile():
    """GAP-M1-002: `InfoTree.tactics` returns nested nodes, so "the spans tile the proof" is false of
    the raw set. It holds only of the antichain."""
    _src, spans = _nested()
    assert sorted(s.depth for s in spans) == [0, 1, 1]
    assert not tiles_exactly(spans), "the raw set nests, so it cannot tile"
    assert tiles_exactly(outermost(spans)), "the antichain must tile"


def test_outermost_keeps_only_the_container():
    _src, spans = _nested()
    outer = outermost(spans)
    assert len(outer) == 1 and outer[0].src_slice == "constructor <;> simp"


def test_outermost_deduplicates_identical_ranges():
    """The REPL reports some spans twice (macro expansion). Two reports of one range are ONE span for
    masking, and keeping both made `tiles_exactly` fail on Mathlib/Logic/Lemmas.lean, which is in fact
    perfectly well formed."""
    src = "by\n  tauto\n"
    spans = tactic_spans([mk((2, 2), (2, 7), "tauto"), mk((2, 2), (2, 7), "tauto")], src)
    assert len(spans) == 2
    assert len(outermost(spans)) == 1
    assert tiles_exactly(outermost(spans))


def test_equal_ranges_do_not_contain_each_other():
    """Otherwise a duplicate pair would eliminate BOTH and the antichain would lose the span."""
    src = "by\n  tauto\n"
    a, b = tactic_spans([mk((2, 2), (2, 7), "tauto"), mk((2, 2), (2, 7), "tauto")], src)
    assert not a.contains(b) and not b.contains(a)


# ══ enclosing_span — the repair loop's lookup ════════════════════════════════════════════════════
def test_enclosing_span_returns_the_innermost():
    """Innermost is required by C3's locality claim: re-masking the enclosing combinator would discard
    sibling tactics that were fine, a larger edit than the error justifies."""
    src, spans = _nested()
    idx = LineIndex(src)
    hit = enclosing_span(spans, Pos(2, 19), index=idx)
    assert hit is not None and hit.src_slice == "simp" and hit.depth == 1


def test_enclosing_span_outside_any_tactic_is_none():
    src, spans = _nested()
    assert enclosing_span(spans, LineIndex(src).offset(Pos(1, 0))) is None


def test_enclosing_span_at_the_exact_end_is_exclusive():
    """Half-open intervals, so adjacent spans never both claim a position."""
    src = "by\n  simp\n"
    spans = tactic_spans([mk((2, 2), (2, 6), "simp")], src)
    assert enclosing_span(spans, spans[0].char_start) is spans[0]
    assert enclosing_span(spans, spans[0].char_end) is None


def test_enclosing_span_requires_an_index_for_a_pos():
    src, spans = _nested()
    with pytest.raises(ValueError, match="LineIndex"):
        enclosing_span(spans, Pos(2, 5))


# ══ diagnostics ══════════════════════════════════════════════════════════════════════════════════
def test_verify_against_repl_reports_nothing_for_sound_spans():
    src = "by\n  intro h\n"
    assert verify_against_repl(tactic_spans([mk((2, 2), (2, 9), "intro h")], src), src) == []


def test_span_stats_separate_singleline_exactness_from_rendering_noise():
    """Single-line exactness is the offset oracle; multi-line differences are the printer's choice.
    Collapsing them into one number would hide the signal in the noise."""
    src = "by\n  intro h\n  have p : q := by\n      exact r\n"
    spans = tactic_spans([mk((2, 2), (2, 9), "intro h"),
                          mk((3, 2), (4, 13), "have p : q := by\n  exact r")], src)
    st = SpanStats()
    st.observe(spans, src)
    d = st.as_dict()
    assert d["n_singleline"] == 1 and d["n_singleline_exact"] == 1
    assert d["singleline_exact_frac"] == 1.0
    assert d["n_multiline"] == 1 and d["n_reindented"] == 1
    assert d["n_mismatched"] == 0


# ══ when the REPL cannot be an oracle ════════════════════════════════════════════════════════════
# Found by the corpus pass, not by reasoning: 15 of 3,953 spans in the 80 largest modules reported
# "leading token differs", which is the signature of the byte-offset bug. All 15 were the oracle
# over-firing — 14 because Lean's printer returned `<failed to pretty print>` on `congr($(h).fst)`
# and `simpa ... using!`, and one `calc` step where NEITHER side has a leading token so the verdict
# read "sliced '' vs parsed ''".
def test_a_failed_pretty_print_is_not_an_offset_error():
    from scmd.lean.tactics import PRINTER_FAILED, compare_to_repl, oracle_applies

    src = "simpa [-Units.mul_inv, hu] using congr($(u.mul_inv).fst)"
    assert not oracle_applies(src, PRINTER_FAILED)
    assert compare_to_repl(src, PRINTER_FAILED) == "", (
        "the printer failing says nothing about our offsets, and reporting it as a mismatch is "
        "indistinguishable from the real bug"
    )


def test_two_texts_with_no_leading_token_are_not_compared():
    """`calc` steps start with a term (`∏ x ∈ s, ...`), so `tactic_kind` is empty on both sides.

    "leading token differs: '' vs ''" is self-contradictory, and it fired on a real mathlib calc block
    where the only difference was a paren the printer added.
    """
    from scmd.lean.tactics import compare_to_repl, oracle_applies, tactic_kind

    sliced = "∏ x ∈ s, f x = ∏ x ∈ s with f x ≠ 1, f x := by rw [prod_filter_ne_one]\n    _ = a"
    repl = "\n  ∏ x ∈ s, f x = ∏ x ∈ s with f x ≠ 1, f x := by rw [prod_filter_ne_one]\n  _ = (a"
    assert tactic_kind(sliced) == "" and tactic_kind(repl) == ""
    assert not oracle_applies(sliced, repl)
    assert compare_to_repl(sliced, repl) == ""


def test_the_oracle_still_catches_a_real_offset_shift():
    """The weakening must not cost the oracle its purpose.

    A byte-indexed implementation shifts `char_start` on a line containing a multi-byte codepoint, so
    the slice begins mid-token. That must still fail — otherwise the two exemptions above have removed
    the only check that catches it.
    """
    from scmd.lean.tactics import compare_to_repl, oracle_applies

    shifted = "mpa [foo] using h"          # `simpa`, sliced 3 bytes late
    assert oracle_applies(shifted, "simpa [foo] using h")
    why = compare_to_repl(shifted, "simpa [foo] using h")
    assert "leading token differs" in why


def test_span_stats_reports_the_oracle_denominator():
    """"zero mismatches" means nothing without saying out of how many. Both are counted."""
    from scmd.lean.tactics import PRINTER_FAILED, Pos, SpanStats, TacticSpan

    source = "simp\nsimp [h]"

    def span(src: str, repl: str) -> TacticSpan:
        at = source.index(src)
        return TacticSpan(start=Pos(1, at), end=Pos(1, at + len(src)), char_start=at,
                          char_end=at + len(src), src_slice=src, tactic_src=repl, kind="simp")

    st = SpanStats()
    st.observe([span("simp\n", "simp"), span("simp [h]", PRINTER_FAILED)], source)
    d = st.as_dict()
    assert d["n_spans"] == 2
    assert d["n_printer_failed"] == 1
    assert d["n_no_oracle"] == 1
    assert d["n_oracle_checked"] == 1
    assert d["n_mismatched"] == 0
