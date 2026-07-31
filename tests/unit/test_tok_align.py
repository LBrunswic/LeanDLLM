"""Span and premise alignment: where masking and pointer labels meet the tokenisation.

Two properties, and they fail differently. A misaligned tactic span makes §6 mask the wrong tokens,
which shows up as a model that never learns tactic granularity. A misplaced premise occurrence makes
the gold label say "pointer" where the proof says text, which shows up as a model trained to emit a
premise it was never shown. Neither is visible in a loss curve.
"""

from __future__ import annotations

import json

import pytest

from scmd.tok.align import (AlignError, align_spans, canonical_text, dep_occurrences, gold_labels)
from scmd.tok.codec import CODEC, METASPACE
from scmd.tok.hf import LeanTokenizer
from scmd.tok.pure import PureTokenizer
from scmd.tok.render import render_proof

pytestmark = pytest.mark.cpu_int

V = 32768


@pytest.fixture(scope="module")
def tok():
    return LeanTokenizer.from_artifact("ms32k")


def _span(text, needle, kind=""):
    at = text.index(needle)
    return {"char_start": at, "char_end": at + len(needle), "kind": kind}


# ── span alignment ───────────────────────────────────────────────────────────────────────────────

def test_a_span_on_word_boundaries_is_exact_and_slices_back_to_itself(tok):
    text = "by\n  constructor\n  · exact trivial"
    al = align_spans(text, [_span(text, "constructor"), _span(text, "exact trivial")], tok)
    assert [s.exact for s in al.spans] == [True, True]
    ids = tok.encode(text)
    for s in al.spans:
        assert tok.decode_codec(ids[s.tok_start:s.tok_end]).strip() == s.text


def test_a_leading_metaspace_counts_as_the_boundary_it_is(tok):
    """`▁rw` starts one character before `rw`. Calling that a miss would report ~every span wrong."""
    text = "by\n  rw [h]"
    al = align_spans(text, [_span(text, "rw [h]")], tok)
    assert al.spans[0].exact
    first = tok.encode(text)[al.spans[0].tok_start]
    assert tok.id_to_token(first).startswith(METASPACE)


def test_the_trailing_delimiter_split_is_what_makes_a_combinator_span_exact(tok):
    """The whole reason S5 changed the pre-tokenizer.

    `ext; simp` used to tokenise as `▁ext;` + `▁simp`, so the span `ext` ended one character inside
    its last token — 3.9% of the corpus's spans, and all of them this shape. With `;` isolated the
    boundary is real. Asserted on the tokenizer rather than on the frontier table, so a retrain
    that dropped the Split would fail here rather than three stages later.
    """
    text = "by\n  ext; simp"
    al = align_spans(text, [_span(text, "ext"), _span(text, "simp")], tok)
    assert [s.exact for s in al.spans] == [True, True]
    assert [tok.id_to_token(i) for i in tok.encode(text)][-3:] == \
        [f"{METASPACE}ext", ";", f"{METASPACE}simp"]


@pytest.mark.parametrize("text,needle", [
    ("by\n  refine ⟨_, by simp⟩", "simp"),
    ("by\n  exact (by simp)", "simp"),
    ("by\n  ext; simp", "ext"),
])
def test_a_tactic_ending_at_a_closing_delimiter_is_exact(tok, text, needle):
    al = align_spans(text, [_span(text, needle)], tok)
    assert al.spans[0].exact, f"{needle!r} in {text!r}"


def test_siblings_never_share_a_token(tok):
    """`span_separable_frac`. The property §6's 'masked in full or kept intact' actually needs."""
    text = "by\n  ext; simp [foo]\n  · exact h\n  · rfl"
    al = align_spans(text, [_span(text, "ext"), _span(text, "simp [foo]"),
                            _span(text, "exact h"), _span(text, "rfl")], tok)
    assert al.n_separable == al.n == 4
    assert al.frac == 1.0


def test_a_span_placed_by_the_wrong_offset_raises_instead_of_landing_somewhere(tok):
    """A base_offset error would place every span consistently wrong and report none of them."""
    text = "by rfl"
    with pytest.raises(AlignError, match="outside"):
        align_spans(text, [{"char_start": 100, "char_end": 104}], tok)
    with pytest.raises(AlignError):
        align_spans(text, [_span(text, "rfl")], tok, base_offset=50)


def test_a_span_record_and_a_tactic_span_object_align_identically(tok, repo):
    """M1 hands out dataclasses and `records.jsonl` hands out dicts. Same answer, or the corpus
    figure describes a different computation than the tests do."""
    from scmd.lean.tactics import Pos, TacticSpan

    with (repo / "tests" / "fixtures" / "corpus_mini" / "decls.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            if not (d.get("proof_source") and d.get("spans")):
                continue
            base = d["char_end"] - len(d["proof_source"])
            objs = [TacticSpan(start=Pos(*s["start"]), end=Pos(*s["end"]),
                               char_start=s["char_start"], char_end=s["char_end"],
                               src_slice=s["src_slice"], tactic_src=s.get("tactic_src", ""),
                               depth=s.get("depth", 0), kind=s.get("kind", ""))
                    for s in d["spans"]]
            a = align_spans(d["proof_source"], objs, tok, base_offset=base)
            b = align_spans(d["proof_source"], d["spans"], tok, base_offset=base)
            assert [(s.tok_start, s.tok_end, s.exact) for s in a.spans] == \
                   [(s.tok_start, s.tok_end, s.exact) for s in b.spans]
            return
    pytest.fail("no fixture declaration carried spans")


def test_the_dict_antichain_agrees_with_m1s_outermost(repo):
    """`corpus.antichain` is `outermost()` on dicts, for 1.8M spans it would rather not rehydrate."""
    from scmd.lean.tactics import Pos, TacticSpan, outermost
    from scmd.tok.corpus import antichain

    n = 0
    with (repo / "tests" / "fixtures" / "corpus_mini" / "decls.jsonl").open(encoding="utf-8") as fh:
        for line in fh:
            d = json.loads(line)
            if not d.get("spans"):
                continue
            n += 1
            objs = [TacticSpan(start=Pos(*s["start"]), end=Pos(*s["end"]),
                               char_start=s["char_start"], char_end=s["char_end"],
                               src_slice=s["src_slice"], tactic_src=s.get("tactic_src", ""),
                               depth=s.get("depth", 0), kind=s.get("kind", ""))
                    for s in d["spans"]]
            want = sorted((s.char_start, s.char_end) for s in outermost(objs))
            got = sorted((s["char_start"], s["char_end"]) for s in antichain(list(d["spans"])))
            assert got == want, d["full_name"]
    assert n >= 20


# ── premise occurrences ──────────────────────────────────────────────────────────────────────────

def test_a_premise_is_found_by_its_full_name_and_by_a_namespace_abbreviation():
    text = "by\n  simp only [Set.mem_setOf, mem_union]\n  exact Nat.le_refl n"
    da = dep_occurrences(text, ["Set.mem_setOf", "Set.mem_union", "Nat.le_refl"])
    assert [(o.dep, o.written) for o in da.occurrences] == [
        ("Set.mem_setOf", "Set.mem_setOf"),
        ("Set.mem_union", "mem_union"),
        ("Nat.le_refl", "Nat.le_refl"),
    ]
    assert [o.is_full_name for o in da.occurrences] == [True, False, True]
    assert da.unwritten == [] and da.ambiguous == []


def test_an_atom_matching_two_premises_is_counted_and_never_guessed():
    """Which atom named which premise is M1's judgement. A second resolver could disagree."""
    da = dep_occurrences("by exact foo", ["A.foo", "B.foo"])
    assert da.occurrences == [] and da.ambiguous == ["foo"]
    assert sorted(da.unwritten) == ["A.foo", "B.foo"]


def test_a_premise_the_proof_never_names_is_reported_not_dropped():
    """Expected non-zero: canonicalisation adds premises a `simp only [...]` never spelled."""
    da = dep_occurrences("by rfl", ["Nat.add_comm"])
    assert da.unwritten == ["Nat.add_comm"] and da.occurrences == []


def test_dot_notation_on_a_term_is_not_an_occurrence():
    """`(h x).symm` reaches `Eq.symm` through a type, not by naming it — §3.1(a) excludes it."""
    da = dep_occurrences("by exact (h x).symm", ["Eq.symm"])
    assert da.occurrences == []


def test_a_name_inside_a_comment_is_not_an_occurrence():
    """M1's lexer handles this, which is why this module borrows it rather than writing a regex."""
    da = dep_occurrences("by\n  -- uses Nat.add_comm\n  rfl", ["Nat.add_comm"])
    assert da.occurrences == []


# ── gold labels ──────────────────────────────────────────────────────────────────────────────────

def test_the_canonical_text_expands_every_abbreviated_occurrence():
    text = "by simp only [mem_union, Set.mem_setOf]"
    deps = ["Set.mem_union", "Set.mem_setOf"]
    slots = {d: i for i, d in enumerate(deps)}
    occ = dep_occurrences(text, deps).occurrences
    assert canonical_text(text, occ, deps, slots) == \
        "by simp only [Set.mem_union, Set.mem_setOf]"


def test_gold_labels_render_back_to_the_canonical_text(tok):
    text = "by\n  simp only [mem_union]\n  exact Nat.le_refl n"
    deps = ["Set.mem_union", "Nat.le_refl"]
    slots = {d: i for i, d in enumerate(deps)}
    occ = dep_occurrences(text, deps).occurrences
    ids = gold_labels(text, occ, slots, tok, V, base_names=deps)
    assert sum(1 for i in ids if i >= V) == 2, "one pointer per occurrence"
    assert render_proof(ids, deps, V, tokenizer=tok) == canonical_text(text, occ, deps, slots)


def test_a_premise_glued_to_a_bracket_still_becomes_its_own_pointer(tok):
    """The reason labels are built by SEGMENTS. `▁[Set.mem` + `_setOf]` has no token to replace."""
    text = "by simp only [Set.mem_setOf]"
    pieces = [tok.id_to_token(i) for i in tok.encode(text)]
    assert not any(p.strip(METASPACE) == "Set.mem_setOf" for p in pieces), \
        "if this ever becomes one token the test has stopped testing what it means to"
    deps = ["Set.mem_setOf"]
    occ = dep_occurrences(text, deps).occurrences
    ids = gold_labels(text, occ, {deps[0]: 0}, tok, V, base_names=deps)
    assert ids.count(V) == 1
    assert render_proof(ids, deps, V, tokenizer=tok) == text


def test_the_same_premise_written_two_ways_canonicalises_rather_than_conflicting(tok):
    """mathlib does this, and §5.3 gives a slot ONE string. It is a rewrite, not an error."""
    text = "by\n  refine Set.ext ?_\n  exact ext h"
    deps = ["Set.ext"]
    slots = {"Set.ext": 0}
    occ = dep_occurrences(text, deps).occurrences
    assert len(occ) == 2 and {o.written for o in occ} == {"Set.ext", "ext"}
    canon = canonical_text(text, occ, deps, slots)
    assert canon == "by\n  refine Set.ext ?_\n  exact Set.ext h"
    ids = gold_labels(text, occ, slots, tok, V, base_names=deps)
    assert render_proof(ids, deps, V, tokenizer=tok) == canon


def test_the_pure_path_produces_the_same_labels(tok):
    pure = PureTokenizer.from_artifact("ms32k")
    text = "by\n  simp only [mem_union, Nat.le_refl]\n  rfl"
    deps = ["Set.mem_union", "Nat.le_refl"]
    slots = {d: i for i, d in enumerate(deps)}
    occ = dep_occurrences(text, deps).occurrences
    assert gold_labels(text, occ, slots, tok, V, base_names=deps) == \
        gold_labels(text, occ, slots, pure, V, base_names=deps)


def test_labels_for_a_proof_with_no_premises_are_just_the_proof(tok):
    text = "by\n  rfl"
    ids = gold_labels(text, [], {}, tok, V, base_names=[])
    assert ids == tok.encode(text)
    assert render_proof(ids, [], V, tokenizer=tok) == text
