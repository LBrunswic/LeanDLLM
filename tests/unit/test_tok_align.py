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
from scmd.lean.deps import local_binders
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


# ── position-aware filtering (GAP-M4-001) ────────────────────────────────────────────────────────

def test_a_case_alternative_label_is_not_an_occurrence_and_is_counted():
    """THE failing shape: `| one =>` rewritten to `| Submonoid.one =>` is `Invalid alternative
    name`. The label goes to `non_term`; the term-position `using` reference is still rewritten."""
    text = ("by\n  induction hx using closure_induction with\n"
            "  | one => use 0; simp\n"
            "  | mul x y hx hy => exact mul_mem hx hy")
    deps = ["Submonoid.closure_induction", "Submonoid.one", "Submonoid.mul", "Submonoid.mul_mem"]
    da = dep_occurrences(text, deps)
    assert [(o.dep, o.written) for o in da.occurrences] == [
        ("Submonoid.closure_induction", "closure_induction"),
        ("Submonoid.mul_mem", "mul_mem"),
    ]
    assert {o.written for o in da.non_term} == {"one", "mul"}
    canon = canonical_text(text, da.occurrences, deps, {d: i for i, d in enumerate(deps)})
    assert "using Submonoid.closure_induction with" in canon
    assert "| one =>" in canon and "Submonoid.one" not in canon
    assert "| mul x y" in canon and "| Submonoid.mul " not in canon


def test_a_tactic_keyword_at_a_tactic_head_never_matches_a_dep_suffix():
    """`[S15]` failure 1 of 3: the dep `Finset.induction` is suffix-matched by the bare word
    `induction` heading its tactic. Rewritten, `induction s using Finset.induction with`
    becomes `Finset.induction s using ...` — an unknown tactic, which is a PARSE error no `first`
    combinator can catch (S7). `NON_IDENTIFIER_TOKENS` is the set `resolve_deps` already skips;
    this asserts `dep_occurrences` now asks it too, AT THE HEAD ONLY. The `using`-position full
    name is still a term and is still rewritten (to itself)."""
    text = "by\n  induction s using Finset.induction with\n  | empty => simp"
    deps = ["Finset.induction"]
    da = dep_occurrences(text, deps)
    assert [(o.dep, o.written) for o in da.occurrences] == [
        ("Finset.induction", "Finset.induction")]
    assert [o.written for o in da.non_term] == ["induction"]
    canon = canonical_text(text, da.occurrences, deps, {d: i for i, d in enumerate(deps)})
    assert canon == text, "the tactic head must not be prefixed"
    # `usedConstants` legitimately CONTAINS Finset.induction — the proof really uses it — and the
    # keyword guard must still win: membership in the constant set says nothing about whether THIS
    # written atom is a term.
    da2 = dep_occurrences(text, deps, used_constants={"Finset.induction"})
    assert [o.written for o in da2.non_term] == ["induction"]
    assert len(da2.occurrences) == 1


def test_an_atom_naming_a_statement_binder_is_never_rewritten():
    """`[S15]`'s re-run measured this shape: `theorem ext' (h : f.f = g.f) : f = g := Hom.ext h`
    cites its own hypothesis, the dep `...Hom.h` suffix-matches the bare `h`, and the rewrite
    hands Lean the structure PROJECTION where the proof meant the binder (`Application type
    mismatch`). With the statement text supplied, `local_binders` sees the binder and the
    occurrence is demoted — unrewritten (elaboration-safe) and counted."""
    stmt = "theorem ext' (h : f.f = g.f) : f = g"
    proof = "Hom.ext h"
    deps = ["CategoryTheory.Monad.Algebra.Hom.ext", "CategoryTheory.Monad.Algebra.Hom.h"]
    da = dep_occurrences(proof, deps, stmt_source=stmt)
    assert [(o.dep, o.written) for o in da.occurrences] == [
        ("CategoryTheory.Monad.Algebra.Hom.ext", "Hom.ext")]
    assert [o.written for o in da.non_term] == ["h"]
    canon = canonical_text(proof, da.occurrences, deps, {d: i for i, d in enumerate(deps)})
    assert canon == "CategoryTheory.Monad.Algebra.Hom.ext h"
    # Without the statement, the proof text alone cannot reveal the binder — the old behaviour
    # stands, which is why every call site now passes `stmt_source`.
    da2 = dep_occurrences(proof, deps)
    assert {o.written for o in da2.occurrences} == {"Hom.ext", "h"}


def test_a_dotted_occurrence_is_not_a_local_binder_and_keeps_its_pointer():
    """GAP-M4-002's largest single cause, and the argument is a proof rather than a rate.

    A Lean local binder is ONE identifier; it can never be a dotted path. So when a dotted name
    ends up in the locally-bound set — which happens only because `local_binders` deliberately
    OVER-collects — demoting its occurrence provably costs a pointer label and protects against
    nothing. `doc/corpus-review-2026-08-19.md` §5 measured 1,221 such slots on corpus_v3 and called
    them provably wrong; `BINDER_RULE = "dotted"` is the rule that stops making them.

    THE TWO REPAIRS OVERLAP AND THIS PINS THE DIFFERENCE, which is why the rule is exercised here
    with the colon fix OFF. `stop_at_colon` stops the dotted name reaching `binders` at all; the
    `"dotted"` rule catches it if it gets there by some other route. Priced separately over the
    real corpora by `tools/measure/binder_rule_price.py` — corpus_v3 unpointed gold citations
    87,991 live, 79,605 under `"dotted"` alone, 69,284 under the colon fix alone, 65,000 under
    both, so they are NOT additive and both are worth having."""
    stmt = "theorem t (n : Nat) : 0 < Nat.succ n"
    proof = "by have key : Nat.succ_pos n := Nat.succ_pos n; exact key"
    # The over-scan puts a DOTTED name in the binder set. That is the defect both repairs address.
    assert "Nat.succ_pos" in local_binders(stmt, proof)
    shipped = dep_occurrences(proof, ["Nat.succ_pos"], stmt_source=stmt,
                              binder_rule="all", binder_stop_at_colon=False)
    assert shipped.occurrences == []
    assert [o.written for o in shipped.non_term] == ["Nat.succ_pos", "Nat.succ_pos"]
    # The rule alone recovers it, with the mis-scan still in place.
    dotted = dep_occurrences(proof, ["Nat.succ_pos"], stmt_source=stmt,
                             binder_rule="dotted", binder_stop_at_colon=False)
    assert [o.written for o in dotted.occurrences] == ["Nat.succ_pos", "Nat.succ_pos"]
    assert dotted.non_term == []


def test_the_binder_scan_stops_at_a_bare_colon_so_a_have_type_is_not_collected():
    """`local_binders`' step-2 scan broke on `=>`, `↦`, `:=`, `;` and `\n` but NOT on `:`, so
    `have key : Nat.succ_pos n := Nat.succ_pos n` swallowed the TYPE and collected `Nat.succ_pos`
    as a binder — demoting the genuine term reference on the right of `:=`.

    `_BINDER_STOP` at `scmd/lean/deps.py` already contained `:` and had exactly one occurrence in
    the tree, its own definition: this is the rule that constant described and nothing read.

    It is opt-in rather than a global fix, and THAT is the load-bearing part —
    `scmd/lean/verify.py`'s stage 1 may *fail to reject, never wrongly reject*, and narrowing the
    binder set moves in the forbidden direction there. `verify.py` keeps the wide scan."""
    stmt = "theorem t (n : Nat) : 0 < Nat.succ n"
    proof = "by have key : Nat.succ_pos n := Nat.succ_pos n; exact key"
    assert sorted(local_binders(stmt, proof)) == ["Nat.succ_pos", "key", "n"]
    assert sorted(local_binders(stmt, proof, stop_at_colon=True)) == ["key", "n"]
    da = dep_occurrences(proof, ["Nat.succ_pos"], stmt_source=stmt)
    assert len(da.occurrences) == 2 and da.non_term == []


def test_verify_still_gets_the_wide_binder_scan_because_its_asymmetry_needs_it():
    """The one-line reason the colon fix is a keyword and not a repair to `local_binders` itself.

    `verify.py`'s module docstring: *"stage 1 may fail to reject, never wrongly reject"*, and
    over-collection is one of the three things that buy it that. A narrowed set turns a local it no
    longer recognises into a challenged atom, i.e. a wrong rejection stage 2 never revisits. So the
    default must stay wide, and this asserts the default rather than trusting the comment."""
    import inspect

    from scmd.lean import verify as V
    assert inspect.signature(local_binders).parameters["stop_at_colon"].default is False
    src = inspect.getsource(V)
    assert "stop_at_colon" not in src, "verify.py must not opt into the narrow scan"


def test_an_ambiguous_unconfirmed_resolution_is_left_as_written():
    """[S15]'s last failure. Under `open ENNReal` both `ENNReal.sub_right_inj` and root
    `sub_right_inj` exist; SCMD's scope ranking picked the opened one, and rewriting the written
    short form to it stopped the gold proof elaborating. Lean does not rank — it elaborates the
    alternatives and keeps what typechecks — and no heuristic separates this from
    `Finset.lcm_dvd_iff` two rows away, where the same ranking is RIGHT. So an occurrence whose
    dep M1 flagged ambiguous-and-unconfirmed is left as written: elaboration-safe by construction,
    and counted."""
    text = "by simpa only [heqa, sub_right_inj] using h"
    deps = ["ENNReal.sub_right_inj"]
    da = dep_occurrences(text, deps, uncertain=["ENNReal.sub_right_inj"])
    assert da.occurrences == []
    assert [o.written for o in da.non_term] == ["sub_right_inj"]
    canon = canonical_text(text, da.occurrences, deps, {d: i for i, d in enumerate(deps)})
    assert canon == text
    # Without the flag the rewrite happens — the rule is driven by M1's judgement, not guessed here.
    assert [o.written for o in dep_occurrences(text, deps).occurrences] == ["sub_right_inj"]
    # A FULLY-WRITTEN occurrence is untouched: it is what it says, so rewriting it is the identity
    # and cannot change the proof's meaning.
    full = "by simpa only [ENNReal.sub_right_inj] using h"
    da2 = dep_occurrences(full, deps, uncertain=["ENNReal.sub_right_inj"])
    assert [o.written for o in da2.occurrences] == ["ENNReal.sub_right_inj"]


def test_the_keyword_guard_is_positional_not_membership():
    """`ext` and `congr` are tactic keywords AND the written form of real premises. In term
    position they keep their pointers — demoting on membership alone would break §5.3's
    canonicalisation on this module's own documented-common shape (`Set.ext` beside bare `ext`).
    At a head — line start, `;`, `<;>`, `·`, `=>`, a combinator word — they are the tactic."""
    # Term positions: after `exact`, inside a simp list, after `<|`.
    da = dep_occurrences("exact ext h", ["Set.ext"])
    assert [o.written for o in da.occurrences] == ["ext"] and da.non_term == []
    da = dep_occurrences("simp [ext, foo]", ["Set.ext"])
    assert [o.written for o in da.occurrences] == ["ext"] and da.non_term == []
    da = dep_occurrences("exact comp <| congr x", ["Function.congr"])
    assert [o.written for o in da.occurrences] == ["congr"] and da.non_term == []
    # Head positions: `;`, `<;>`, `·`, same-line `by`, `try`.
    for text in ("simp; ext\n", "cases h <;> ext", "· ext\n· rfl", "by ext x", "try ext"):
        da = dep_occurrences(text, ["Set.ext"])
        assert da.occurrences == [] and [o.written for o in da.non_term] == ["ext"], text


def test_a_keyword_shaped_atom_does_not_pollute_the_ambiguity_count():
    """Two deps sharing the `.induction` suffix would previously have made the bare keyword an
    `ambiguous` atom — a count that means "M1 must decide", which is wrong twice over for a token
    that is not a term reference at all."""
    text = "by\n  induction s using Finset.induction with\n  | empty => simp"
    deps = ["Finset.induction", "Multiset.induction"]
    da = dep_occurrences(text, deps)
    assert da.ambiguous == []
    assert [o.written for o in da.non_term] == ["induction"]
    assert [(o.dep, o.written) for o in da.occurrences] == [
        ("Finset.induction", "Finset.induction")]


def test_the_used_constants_signal_keeps_a_constructor_pattern_and_drops_a_label():
    """A constructor written in a match pattern IS in `usedConstants` and expands legally; a case
    label never is. The same shape, told apart by the elaborator's own weak signal."""
    text = "match n with\n| succ k => k\n| zero => 0"
    deps = ["Nat.succ", "Nat.zero"]
    da = dep_occurrences(text, deps, used_constants={"Nat.succ", "Nat.rec"})
    assert [(o.dep, o.written) for o in da.occurrences] == [("Nat.succ", "succ")]
    assert [o.written for o in da.non_term] == ["zero"]
    # Without the signal, both are skipped — the conservative direction: an unrewritten
    # occurrence is always elaboration-safe.
    da2 = dep_occurrences(text, deps)
    assert da2.occurrences == [] and {o.written for o in da2.non_term} == {"succ", "zero"}


def test_a_named_argument_and_a_structure_field_are_not_occurrences():
    text = "by\n  exact mk (h := hyp) { toFun := f, inv := g }"
    deps = ["Foo.h", "Bar.toFun", "Baz.inv"]
    da = dep_occurrences(text, deps)
    assert da.occurrences == []
    assert [o.written for o in da.non_term] == ["h", "toFun", "inv"]


def test_tactic_alternatives_and_pipe_operators_are_not_case_patterns():
    """`first | tac | tac` has a bar and no `=>`; `<|`, `<|>` and `||` are operators. None of them
    may cost a real occurrence its pointer."""
    da = dep_occurrences("first\n| exact Nat.add_comm a b\n| simp [Nat.add_comm]",
                         ["Nat.add_comm"])
    assert len(da.occurrences) == 2 and da.non_term == []
    da = dep_occurrences("exact comp <| congr x", ["Function.congr"])
    assert [o.written for o in da.occurrences] == ["congr"] and da.non_term == []
    da = dep_occurrences("exact ha || hb", ["Foo.hb"])
    assert [o.written for o in da.occurrences] == ["hb"] and da.non_term == []


def test_a_set_builder_body_directly_after_the_bar_is_still_a_term():
    """`{n | Nat.Prime n}` puts a real reference right after a `|`; the pattern scan stops at `}`
    without meeting `=>`, so the occurrence is kept."""
    da = dep_occurrences("exact mem {n | Nat.Prime n} h", ["Nat.Prime"])
    assert [o.written for o in da.occurrences] == ["Nat.Prime"] and da.non_term == []


def test_term_spans_are_authoritative_when_a_pass_supplies_them():
    """The slot the future infotree pass plugs into: `ident_atoms` selects `TermInfo` nodes, and a
    case label produces none. Given offsets, they decide alone — the lexical filter is bypassed."""
    text = "by\n  cases h with\n  | inl hx => exact Or.inl hx\n  | inr hy => exact Or.inr hy"
    deps = ["Or.inl", "Or.inr"]
    spans = [(text.index("Or.inl"), text.index("Or.inl") + 6),
             (text.index("Or.inr"), text.index("Or.inr") + 6)]
    da = dep_occurrences(text, deps, term_spans=spans)
    assert [o.written for o in da.occurrences] == ["Or.inl", "Or.inr"]
    assert {o.written for o in da.non_term} == {"inl", "inr"}
    # And an empty (but supplied) span set means the elaborator saw NO term identifiers.
    da2 = dep_occurrences(text, deps, term_spans=[])
    assert da2.occurrences == [] and len(da2.non_term) == 4


def test_the_gold_shape_that_failed_at_s5_is_left_unrewritten(repo, fixture_sha):
    """The measured defect (tok.repl_clean_canonical_frac 196/200), pinned on the committed gold
    row that produced `Invalid alternative name` — the canonical text now keeps its labels.

    The row lives in `oracle_regressions.jsonl`, not the main draw: the gold-oracle DRAW is
    code-dependent and this declaration fell out of it when the fixture was regenerated at the
    S15 close. The defect exemplars are pinned in their own fixture precisely so a draw shift
    cannot silently retire them (GAP-TOK-001's pattern)."""
    fx = repo / "tests" / "fixtures" / "oracle_regressions.jsonl"
    fixture_sha(fx)
    row = next(json.loads(ln) for ln in fx.open(encoding="utf-8")
               if '"Submonoid.exists_finsupp_of_mem_closure_range"' in ln)
    deps = list(row["deps"])
    da = dep_occurrences(row["proof_source"], deps)
    assert {o.written for o in da.non_term} == {"one", "mul"}
    canon = canonical_text(row["proof_source"], da.occurrences, deps,
                           {d: i for i, d in enumerate(deps)})
    assert "using Submonoid.closure_induction with" in canon
    assert "| one =>" in canon and "| Submonoid.one" not in canon
    assert "| mul x y" in canon and "| Submonoid.mul " not in canon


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


# ══ pointer_rules = "v2" (corpus_v5c, 2026-09-25) ════════════════════════════════════════════════
# Each recovery gets one firing case and one quiet case, and v1 must be byte-identical to before.

SHIM = "by p2m_exact_reverting @_root_.P2MW.S_X.solution"
SHIM_DEP = ["P2MW.S_X.solution"]


def test_v2_points_the_name_after_root_and_leaves_root_as_text(tok):
    al = dep_occurrences(SHIM, SHIM_DEP, pointer_rules="v2")
    assert [(o.dep, o.written) for o in al.occurrences] == [("P2MW.S_X.solution", "P2MW.S_X.solution")]
    o = al.occurrences[0]
    assert SHIM[o.char_start - len("_root_."):o.char_start] == "_root_."
    assert al.n_root_prefix == 1
    # the canonical text still says `_root_.` — the proof means what it meant
    assert canonical_text(SHIM, al.occurrences, SHIM_DEP, {"P2MW.S_X.solution": 0}) == SHIM
    ids = gold_labels(SHIM, al.occurrences, {SHIM_DEP[0]: 0}, tok, V, base_names=SHIM_DEP)
    assert any(i >= V for i in ids)
    assert render_proof(ids, SHIM_DEP, V, tokenizer=tok) == SHIM


def test_v1_leaves_the_root_prefixed_premise_spelled_as_before():
    al = dep_occurrences(SHIM, SHIM_DEP)
    assert al.occurrences == [] and al.n_root_prefix == 0


def test_root_matching_nothing_stays_quiet():
    assert dep_occurrences("by exact @_root_.Other.thing", SHIM_DEP, pointer_rules="v2").occurrences == []


PROJ = "by\n  exact (Subgroup.mem_comap.mp hab)"
PROJ_DEP = ["Subgroup.mem_comap"]


def test_v2_points_the_constant_under_field_notation_when_the_elaborator_charged_it(tok):
    al = dep_occurrences(PROJ, PROJ_DEP, used_constants={"Subgroup.mem_comap", "Iff.mp"},
                         pointer_rules="v2")
    assert [(o.dep, o.written) for o in al.occurrences] == [("Subgroup.mem_comap",
                                                             "Subgroup.mem_comap")]
    o = al.occurrences[0]
    assert PROJ[o.char_end:o.char_end + 3] == ".mp"
    assert al.n_projection_prefix == 1
    ids = gold_labels(PROJ, al.occurrences, {PROJ_DEP[0]: 0}, tok, V, base_names=PROJ_DEP)
    assert any(i >= V for i in ids)
    assert render_proof(ids, PROJ_DEP, V, tokenizer=tok) == PROJ


def test_an_abbreviated_constant_under_field_notation_canonicalises_to_the_full_name():
    proof = "by\n  exact (mul_eq_zero.mp h).resolve_right hy"
    al = dep_occurrences(proof, ["mul_eq_zero"], used_constants={"mul_eq_zero", "Iff.mp"},
                         pointer_rules="v2")
    assert [o.written for o in al.occurrences] == ["mul_eq_zero"]


def test_a_local_with_the_same_dotted_shape_stays_local():
    # `h` is a binder; `h.symm` is field notation on the LOCAL, whatever deps end in `.h`
    stmt = "theorem t (h : a = b) : b = a"
    al = dep_occurrences("by exact h.symm", ["Foo.h"], used_constants={"Foo.h", "Eq.symm"},
                         stmt_source=stmt, pointer_rules="v2")
    assert al.occurrences == [] and al.n_projection_prefix == 0


def test_a_constant_in_a_namespace_is_not_a_projection_of_the_namespace():
    # `Finset.card_le_card` is a constant in namespace `Finset`; the dep `Finset` (a def) must not
    # take its pointer — the elaborator charged the whole name, which is what tells them apart
    al = dep_occurrences("by exact Finset.card_le_card h", ["Finset"],
                         used_constants={"Finset", "Finset.card_le_card"}, pointer_rules="v2")
    assert al.occurrences == []


def test_without_spans_field_notation_is_left_as_v1_leaves_it():
    al = dep_occurrences(PROJ, PROJ_DEP, used_constants=None, pointer_rules="v2")
    assert al.occurrences == []


def test_an_unknown_rule_set_is_refused():
    with pytest.raises(ValueError, match="pointer_rules"):
        dep_occurrences(PROJ, PROJ_DEP, pointer_rules="v3")


# ══ pointer_rules = "v3": the elaborator's references decide ════════════════════════════════════


def _refs(text, *pairs):
    """`(written, const)` pairs -> `{(start, end): const}` at each written form's first match."""
    out = {}
    for w, c in pairs:
        i = text.index(w)
        out[(i, i + len(w))] = c
    return out


def test_v3_points_an_ambiguous_unconfirmed_name_the_uncertainty_rule_leaves_written(tok):
    proof = "by\n  rw [sub_right_inj]"
    deps = ["ENNReal.sub_right_inj", "sub_right_inj"]
    # v1: the suffix matches two deps -> no pointer, counted ambiguous
    assert dep_occurrences(proof, deps).occurrences == []
    # v3: Lean resolved it to the ROOT constant, and that decides
    al = dep_occurrences(proof, deps, pointer_rules="v3",
                         resolved_refs=_refs(proof, ("sub_right_inj", "sub_right_inj")))
    assert [(o.dep, o.written) for o in al.occurrences] == [("sub_right_inj", "sub_right_inj")]
    assert al.n_resolved_pointed == 1


def test_v3_points_the_first_piece_of_a_dotted_atom_and_never_a_later_one(tok):
    proof = "by\n  exact Subtype.coe_inj.symm"
    i = proof.index("Subtype.coe_inj")
    refs = {(i, i + 15): "Subtype.coe_inj", (i + 16, i + 20): "Iff.symm"}
    assert proof[i + 16:i + 20] == "symm"
    al = dep_occurrences(proof, ["Subtype.coe_inj", "Iff.symm"], pointer_rules="v3",
                         resolved_refs=refs)
    assert [(o.dep, o.char_start, o.char_end) for o in al.occurrences] == [
        ("Subtype.coe_inj", i, i + 15)]
    ids = gold_labels(proof, al.occurrences, {"Subtype.coe_inj": 0, "Iff.symm": 1}, tok, V,
                      base_names=["Subtype.coe_inj", "Iff.symm"])
    assert render_proof(ids, ["Subtype.coe_inj", "Iff.symm"], V, tokenizer=tok) == proof


def test_v3_gives_no_pointer_where_lean_resolved_a_non_dep(tok):
    # the text suffix-matches the dep `Foo.bar`, but Lean resolved `bar` to `Other.bar`
    proof = "by exact bar"
    al = dep_occurrences(proof, ["Foo.bar"], pointer_rules="v3",
                         resolved_refs=_refs(proof, ("bar", "Other.bar")))
    assert al.occurrences == [] and al.n_resolved_not_in_deps == 1


def test_v3_falls_back_to_the_text_rules_where_lean_recorded_nothing(tok):
    proof = "by exact mul_comm"
    al = dep_occurrences(proof, ["mul_comm"], pointer_rules="v3", resolved_refs={})
    assert [o.dep for o in al.occurrences] == ["mul_comm"] and al.n_resolved_pointed == 0


def test_v3_keeps_the_position_guard_on_a_case_label(tok):
    proof = "by\n  induction n with\n  | zero => rfl\n  | succ n ih => exact ih"
    al = dep_occurrences(proof, ["Nat.zero"], pointer_rules="v3",
                         resolved_refs=_refs(proof, ("zero", "Nat.zero")))
    assert al.occurrences == [] and [o.dep for o in al.non_term] == ["Nat.zero"]


def test_v3_without_references_is_refused():
    with pytest.raises(ValueError, match="resolved_refs"):
        dep_occurrences("by rfl", [], pointer_rules="v3")
