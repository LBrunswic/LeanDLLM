"""The corpus atlas's definitions, each asserted on a case that distinguishes it from the obvious
wrong reading.

Every test here is a claim about a column `tools/measure/corpus_atlas.py` writes over 891,497
declarations, so a silent change of meaning is a silent change to every figure downstream. Three of
them exist because the first draft got them wrong:

  * the binder census counted EVERY bracket group in the telescope, so `[inst : Fact (0 < n)]` read
    as two binders — and instance arguments carrying a parenthesised type are most of mathlib;
  * `is_term_mode` tested the raw value node for a leading `by`, and the records whose extractor
    kept the `:=` separator therefore read as term proofs — 0.4% of the corpus, silently;
  * `charge_counts` counted the automation's charge as the author's, which makes a `simp` proof look
    like it cites forty premises that are not in `BASE`.
"""

from __future__ import annotations

import pytest

from scmd.data import atlas
from scmd.data.atlas import (AUTOMATION_KINDS, COLUMNS, ChargeCounts, PremiseIndexEntry,
                             PremiseStats, TermShape, charge_counts, module_distance,
                             premise_stats, proof_shape, row_for, term_shape, theory_of,
                             topic_of)


# ══ origin ═══════════════════════════════════════════════════════════════════════════════════════

def test_theory_is_the_segment_below_the_library_root():
    """`Mathlib.Analysis.…` is Analysis, not Mathlib — the library root carries no information."""
    assert theory_of("Mathlib.Analysis.Calculus.FDeriv.Add") == "Analysis"
    assert theory_of("P2M.Sol.S_Foo") == "Sol"
    assert topic_of("Mathlib.Analysis.Calculus.FDeriv.Add") == "Analysis.Calculus"


def test_a_single_segment_module_is_its_own_theory():
    """`Mathlib.lean` and one-segment project modules exist; neither may crash a corpus pass."""
    assert theory_of("Mathlib") == "Mathlib"
    assert topic_of("Mathlib") == "Mathlib"
    assert theory_of("") == ""


def test_module_distance_is_zero_only_for_the_same_module():
    assert module_distance("A.B.C", "A.B.C") == 0
    assert module_distance("A.B.C", "A.B.D") == 2          # one segment differs on each side
    assert module_distance("A.B", "A.B.C.D") == 2          # a prefix is not distance 0
    assert module_distance("Mathlib.Order.Basic", "P2M.Sol.X") == 6


# ══ the term shape ═══════════════════════════════════════════════════════════════════════════════

def test_the_binder_census_counts_only_depth_one_groups():
    """`[inst : Fact (0 < n)]` is ONE instance binder, not one instance binder and one explicit.

    The first draft counted every bracket group in the telescope, which inflates the instance-heavy
    statements that are most of mathlib — exactly the population the figure would be quoted for.
    """
    s = term_shape("∀ {n : ℕ} [inst : Fact (0 < n)] (h : 0 < n), True")
    assert (s.n_binder_implicit, s.n_binder_instance, s.n_binder_explicit) == (1, 1, 1)
    assert s.n_binders == 3


def test_an_arrow_telescope_separates_named_binders_from_anonymous_hypotheses():
    """Lean prints `def`s as `(R : Type) → …` and theorems as `∀ …, …`. Both must read the same.

    `n_arrows` counts only the ANONYMOUS components, so `n_hyps` can add it to the explicit binders
    without counting `(R : Type) →` twice.
    """
    s = term_shape("(R : Type u_1) → (M : Type u_2) → [inst : CommSemiring R] → M → R")
    assert s.n_binder_explicit == 2 and s.n_binder_instance == 1
    assert s.n_arrows == 1 and s.n_hyps == 3

    t = term_shape("∀ {n : ℕ} (h : 0 < n), 0 < n → True")
    assert t.n_arrows == 1 and t.n_hyps == 2


def test_sharing_is_zero_without_a_repeated_subterm_and_positive_with_one():
    """The whole point of the column: repeated written structure, counted."""
    plain = term_shape("f (a + b) (c + d)")
    repeat = term_shape("f (a + b) (a + b)")
    assert plain.sharing == pytest.approx(0.0)
    assert repeat.sharing > 0.0
    assert repeat.dag_nodes < repeat.nodes
    assert plain.nodes == repeat.nodes        # same shape; only the identity of subterms differs


def test_sharing_is_defined_as_zero_on_an_empty_type():
    assert term_shape(None).sharing == 0.0
    assert term_shape("").nodes == 0


def test_a_type_past_the_scan_cap_is_flagged_rather_than_dropped():
    """A truncated row still carries numbers — of its prefix — and says so in a column."""
    s = term_shape("(" * 30 + "x" + ")" * 30, cap=16)
    assert s.truncated is True
    assert s.chars == 61                      # `chars` is the TRUE length, not the scanned one


def test_unbalanced_brackets_do_not_raise():
    """`TYPE_SCAN_CAP` produces exactly this input, so tolerating it is a requirement."""
    s = term_shape("Foo (bar (baz")
    assert s.nodes >= 0 and s.depth >= 0


# ══ the proof shape ══════════════════════════════════════════════════════════════════════════════

def test_term_mode_is_the_complement_of_by_even_when_the_separator_is_attached():
    """`:= by simp` is a TACTIC proof. The records whose extractor kept `:=` are a real population."""
    assert proof_shape("by\n  simp").is_term_mode is False
    assert proof_shape(":= by\n  simp").is_term_mode is False
    assert proof_shape(":= Matrix m n A").is_term_mode is True
    assert proof_shape("fun x => x").is_term_mode is True


def test_degenerate_agrees_with_the_builds_own_screen():
    """It calls `scmd.lean.corpus.is_degenerate_proof` rather than reimplementing it, so the atlas
    column and the build's drop counts cannot drift."""
    from scmd.lean.corpus import is_degenerate_proof
    for src in ("by rfl", "by simp", "by\n  decide", "rfl", "by\n  refine foo ?_\n  exact bar"):
        assert proof_shape(src).is_degenerate == is_degenerate_proof(src)


def test_sorry_is_matched_as_a_token_and_not_inside_a_name():
    assert proof_shape("by sorry").has_sorry is True
    assert proof_shape("by exact sorryAx _").has_sorry is False
    assert proof_shape("by exact Nat.sorry_free h").has_sorry is False


def test_the_tactic_census_reads_spans_and_never_reparses_the_text():
    """A proof's family counts come from the extractor's `kind`, which is the parser's answer."""
    spans = [{"kind": "have", "depth": 0}, {"kind": "simp", "depth": 1},
             {"kind": "wibble", "depth": 2}]
    p = proof_shape("by\n  have h := foo\n  · simp", spans)
    assert p.n_tactics == 3 and p.max_depth == 2 and p.n_distinct_kinds == 3
    assert p.family("have") == 1 and p.family("simp") == 1 and p.family("other") == 1


def test_a_proof_with_no_source_is_all_zeros_not_a_crash():
    p = proof_shape(None)
    assert p.chars == 0 and p.n_tactics == 0 and p.family("simp") == 0


# ══ sufficiency ══════════════════════════════════════════════════════════════════════════════════

def _is_premise(name: str) -> bool:
    return name.startswith(("Mathlib.", "P2M."))


def _is_theorem(name: str) -> bool:
    return name.endswith("_thm")


def test_no_spans_means_no_charge_counts_at_all():
    """A term-mode proof has no span record, and inventing a zero there would say `BASE` is
    sufficient for a row nobody looked at."""
    assert charge_counts((), ["Mathlib.a"], is_premise=_is_premise) is None


def test_outside_base_counts_premises_the_proof_charges_and_base_does_not_hold():
    c = charge_counts([{"kind": "exact", "used_constants": ["Mathlib.a_thm", "Mathlib.b_thm",
                                                            "Init.core"]}],
                      ["Mathlib.a_thm", "Mathlib.z_thm"],
                      is_premise=_is_premise, is_theorem=_is_theorem)
    assert c is not None and c.basis == 1
    assert c.n_charged == 3 and c.n_charged_premise == 2      # `Init.core` is ambient
    assert c.n_outside_base == 1                              # `Mathlib.b_thm`
    assert c.n_deps_uncharged == 1                            # `Mathlib.z_thm` was never mentioned
    assert c.n_charged_thm == 2 and c.n_thm_outside_base == 1


def test_an_automation_spans_charge_is_excluded_from_the_manual_rung():
    """`simp` charges its whole default set, and the default set is part of the ambient theory by
    §3's definition. Counting it as a missing premise measures the automation, not the corpus."""
    assert "simp" in AUTOMATION_KINDS and "aesop" in AUTOMATION_KINDS
    spans = [{"kind": "simp", "used_constants": ["Mathlib.lemma_thm"]},
             {"kind": "exact", "used_constants": ["Mathlib.cited_thm"]}]
    c = charge_counts(spans, [], is_premise=_is_premise, is_theorem=_is_theorem)
    assert c.n_thm_outside_base == 2            # both are premises `BASE` does not hold
    assert c.n_thm_outside_base_manual == 1     # only the `exact` one was written by the author


def test_without_a_name_table_nothing_is_a_premise_rather_than_everything():
    """The safe degradation. A missing table must not make every row look sufficient by reading
    every charged constant as already in `BASE`."""
    c = charge_counts([{"kind": "exact", "used_constants": ["Mathlib.a"]}], [],
                      is_premise=lambda _n: False)
    assert c.n_charged == 1 and c.n_charged_premise == 0 and c.n_outside_base == 0


# ══ the premise join ═════════════════════════════════════════════════════════════════════════════

def _index() -> dict[str, PremiseIndexEntry]:
    return {
        "Mathlib.Order.foo": PremiseIndexEntry(library=0, module=0, type_chars=100,
                                               type_atoms=10, is_thm=True),
        "Mathlib.Data.bar": PremiseIndexEntry(library=0, module=1, type_chars=300,
                                              type_atoms=25, is_thm=True),
        "P2M.Sol.baz": PremiseIndexEntry(library=1, module=2, type_chars=50,
                                         type_atoms=5, is_thm=False),
    }


MODULES = ["Mathlib.Order.Basic", "Mathlib.Data.List", "P2M.Sol.X"]


def test_a_cited_name_the_corpus_does_not_declare_is_counted_never_averaged_as_zero():
    """The join's central rule. `Nat.succ_le` is cited constantly and declared in core, so it has no
    statement here; averaging it in as a zero-length premise would halve every mean below."""
    st = premise_stats(["Mathlib.Order.foo", "Init.Nat.succ_le"], index=_index(),
                       modules=MODULES, self_library=0, self_module="Mathlib.Order.Basic")
    assert st.n_indexed == 1 and st.n_unindexed == 1
    assert st.chars_sum == 100 and st.chars_mean == 100.0     # not 50


def test_locality_counters_split_same_module_from_same_theory_from_cross_library():
    st = premise_stats(["Mathlib.Order.foo", "Mathlib.Data.bar", "P2M.Sol.baz"],
                       index=_index(), modules=MODULES, self_library=0,
                       self_module="Mathlib.Order.Basic")
    assert st.n_same_module == 1
    assert st.n_same_theory == 1          # `Mathlib.Data.List` is a different theory
    assert st.n_same_library == 2
    assert st.n_cross_library == 1
    assert st.n_thm == 2
    assert st.chars_max == 300 and st.atoms_max == 25
    assert st.max_distance == module_distance("P2M.Sol.X", "Mathlib.Order.Basic")


def test_an_empty_base_yields_zeroes_and_a_defined_mean():
    st = premise_stats([], index=_index(), modules=MODULES, self_library=0,
                       self_module="Mathlib.Order.Basic")
    assert st.n_indexed == 0 and st.chars_mean == 0.0


# ══ the row ══════════════════════════════════════════════════════════════════════════════════════

def _row(**kw):
    base = dict(decl={"is_thm": True, "keyword": "theorem", "opens": ["Nat"]}, dep=None,
                library_id=0, module_id=0, keyword_id=0, file_ok=True, n_file_problems=0,
                shape=TermShape(), proof=proof_shape("by simp"), prem=None, charged=None)
    base.update(kw)
    decl = base.pop("decl")
    dep = base.pop("dep")
    return row_for(decl, dep, **base)


def test_a_row_has_exactly_as_many_fields_as_columns_declares():
    """The one invariant the driver cannot recover from: a short row shifts every column after it."""
    assert len(_row()) == len(COLUMNS)


def test_a_missing_dep_record_writes_minus_one_and_not_zero():
    """`has_deps_record = 0` with `n_deps = -1`. A declaration with no record is not one with an
    empty `BASE` — that distinction IS GAP-RUNS-009's 13,926-row finding."""
    col = {name: i for i, (name, _) in enumerate(COLUMNS)}
    r = _row(dep=None)
    assert r[col["n_deps"]] == -1 and r[col["has_deps_record"]] == 0
    r2 = _row(dep={"n_deps": 0, "n_ambient": 0})
    assert r2[col["n_deps"]] == 0 and r2[col["has_deps_record"]] == 1


def test_a_row_without_spans_carries_minus_one_across_the_charge_block():
    col = {name: i for i, (name, _) in enumerate(COLUMNS)}
    r = _row(charged=None)
    assert r[col["charge_basis"]] == 0
    for c in ("n_charged", "n_charged_premise", "n_charged_outside_base", "n_deps_uncharged",
              "n_charged_thm", "n_thm_outside_base", "n_thm_outside_base_manual"):
        assert r[col[c]] == -1, c
    r2 = _row(charged=ChargeCounts(basis=1, n_charged=3, n_charged_premise=2, n_outside_base=1,
                                   n_deps_uncharged=0, n_charged_thm=2, n_thm_outside_base=1,
                                   n_thm_outside_base_manual=1))
    assert r2[col["charge_basis"]] == 1 and r2[col["n_charged"]] == 3


def test_the_opens_in_scope_are_carried_per_row():
    """A statement read under eleven opens is not the same statement as one read under none."""
    col = {name: i for i, (name, _) in enumerate(COLUMNS)}
    assert _row()[col["n_opens"]] == 1
    assert _row(decl={"is_thm": True})[col["n_opens"]] == 0


def test_the_premise_block_is_minus_one_when_the_join_did_not_run():
    col = {name: i for i, (name, _) in enumerate(COLUMNS)}
    r = _row(prem=None)
    assert r[col["n_prem_indexed"]] == -1 and r[col["prem_chars_sum"]] == -1
    r2 = _row(prem=PremiseStats(n_indexed=2, chars_sum=400))
    assert r2[col["n_prem_indexed"]] == 2 and r2[col["prem_chars_sum"]] == 400


def test_column_names_are_unique():
    """A duplicated name silently overwrites a column in the `.npz` and the loss is invisible."""
    names = [c for c, _ in COLUMNS]
    assert len(names) == len(set(names))


# ══ v2: origin, role, and the skeleton size ══════════════════════════════════════════════════════


def test_the_subject_of_a_solution_module_is_the_area_and_not_the_theory():
    """The one that matters: `theory_of` buckets ~60% of corpus_v5 under `Sol`."""
    m = "P2M.Sol.S_ModularCurve_exists_pairedCellFamily"
    assert atlas.theory_of(m) == "Sol"
    assert atlas.subject_of(m) == ("ModularCurve", 1)
    assert atlas.subject_of("Theorems.Thm_ModularCurve_foo") == ("ModularCurve", 2)
    assert atlas.subject_of("Definitions.Def_AbstractHeckeOperator_bar") == (
        "AbstractHeckeOperator", 3)
    assert atlas.subject_of("Mathlib.Analysis.Calculus.FDeriv.Add") == ("Analysis", 4)


def test_a_mathlib_subject_equals_its_theory_but_a_definition_subject_does_not():
    """`subject_kind` exists because the values are not commensurable — a `Def_` subject is an
    object's name, a mathlib subject is a namespace."""
    m = "Mathlib.Topology.Basic"
    subj, kind = atlas.subject_of(m)
    assert subj == atlas.theory_of(m) and kind == 4
    subj, kind = atlas.subject_of("Definitions.Def_AbstractHeckeOperator_x")
    assert kind == 3 and subj != atlas.theory_of("Definitions.Def_AbstractHeckeOperator_x")


def test_an_unmatched_module_is_unknown_rather_than_silently_bucketed():
    assert atlas.subject_of("P2M.Util") == ("", 0)
    assert atlas.subject_of("") == ("", 0)


def test_a_solution_and_its_shim_share_a_solution_key():
    stem = "AutomorphicForm_exists_finset_convOp_eq_of_isCuspConstituent"
    assert atlas.solution_key_of(f"P2M.Sol.S_{stem}") == stem
    assert atlas.solution_key_of(f"Theorems.Thm_{stem}") == stem
    assert atlas.solution_key_of("Mathlib.Analysis.Basic") == ""


def test_the_role_rule_reads_the_module_and_the_solution_suffix():
    sol = "P2M.Sol.S_ModularCurve_foo"
    assert atlas.role_of(sol, "P2MW.S_ModularCurve_foo.solution") == 1
    assert atlas.role_of(sol, "P2MW.S_ModularCurve_foo.P2MKcAbc.lemma1") == 2
    assert atlas.role_of("Theorems.Thm_ModularCurve_foo", "X.y") == 3
    assert atlas.role_of("Definitions.Def_Obj_x", "X.y") == 4
    assert atlas.role_of("Mathlib.Order.Basic", "le_refl") == 5
    assert atlas.role_of("P2M.Util", "X.y") == 0


def test_the_role_regex_reads_the_module_not_the_declaration_name():
    """Inside `P2M.Sol.S_X` the declarations are namespaced `P2MW.S_X.…`, so a rule aimed at the
    NAME misses on every row. This pins which string the rule reads."""
    assert atlas.role_of("P2M.Sol.S_A_b", "P2MW.S_A_b.solution") == 1
    # the same name under a module that is not a solution file is a library row
    assert atlas.role_of("Mathlib.Foo", "P2MW.S_A_b.solution") == 5


def test_is_standalone_is_not_the_absence_of_premises():
    """The definition ruled out, pinned as a negative so it cannot drift back.

    A solution with an empty BASE is still a top-level result; a helper citing fifty premises is
    still a helper. Both consumers of an earlier draft recomputed `n_deps == 0` under this name.
    """
    assert atlas.is_standalone_of(1, False) == 1     # solution
    assert atlas.is_standalone_of(2, False) == 0     # local helper
    assert atlas.is_standalone_of(3, False) == 1     # shim
    assert atlas.is_standalone_of(5, False) == 1     # mathlib
    assert atlas.is_standalone_of(1, True) == 0      # private: file-local by Lean's own scoping


def test_the_skeleton_excises_exactly_the_occurrence_spans():
    proof = "by rw [add_zero]; exact add_zero x"
    chars, n, _ = atlas.occurrence_chars(proof, ["add_zero"])
    assert n == 2 and chars == 2 * len("add_zero")
    assert len(proof) - chars == len(proof) - 16


def test_the_skeleton_is_the_whole_proof_when_nothing_is_cited():
    proof = "by simp"
    assert atlas.occurrence_chars(proof, []) == (0, 0, 0)
    assert atlas.occurrence_chars("", ["add_zero"]) == (0, 0, 0)


def test_the_skeleton_never_goes_negative():
    row = atlas.row_for(
        {"module": "Mathlib.X", "full_name": "a", "is_thm": True},
        None, library_id=0, module_id=0, keyword_id=0, file_ok=True,
        shape=atlas.term_shape(None), proof=atlas.proof_shape("by simp"),
        prem=None, charged=None, occ=(10_000, 1, 0))
    assert row[atlas.COLUMN_INDEX["proof_chars_skeleton"]] == 0


def test_an_unmeasurable_occurrence_block_is_minus_one_and_not_zero():
    row = atlas.row_for(
        {"module": "Mathlib.X", "full_name": "a", "is_thm": True},
        None, library_id=0, module_id=0, keyword_id=0, file_ok=True,
        shape=atlas.term_shape(None), proof=atlas.proof_shape("by simp"),
        prem=None, charged=None)
    for c in ("prem_occ_chars", "proof_chars_skeleton", "n_prem_occ_src", "n_prem_occ_non_term"):
        assert row[atlas.COLUMN_INDEX[c]] == -1


def test_the_v2_columns_are_appended_so_no_v1_position_moved():
    """A reader slicing by `COLUMN_INDEX` must keep working across the version bump."""
    v1_tail = "n_thm_outside_base_manual"
    names = [n for n, _ in atlas.COLUMNS]
    assert names.index(v1_tail) == 72
    assert names[73] == "theory"
    assert atlas.ATLAS_VERSION >= 2


def test_the_v3_columns_are_appended_so_no_v2_position_moved():
    """corpus_v5c's four columns (2026-09-25) sit after the v2 tail, and `-1` means unmeasured."""
    names = [n for n, _ in atlas.COLUMNS]
    assert names.index("n_prem_occ_non_term") == len(names) - 5
    assert names[-4:] == ["n_resolved_outside_base", "n_resolved_outside_base_flt",
                          "n_private_cited", "has_patch"]
    assert atlas.ATLAS_VERSION == 3
    kw = dict(library_id=0, module_id=0, keyword_id=0, file_ok=True,
              shape=atlas.term_shape(None), proof=atlas.proof_shape("by simp"),
              prem=None, charged=None)
    decl = {"module": "P2M.Sol.S_X", "full_name": "a", "is_thm": True}
    no_rec = atlas.row_for(decl, None, outside=(3, 2, 1), **kw)
    assert no_rec[-4:] == (-1, -1, -1, 0), "no deps record: unmeasured, never zero"
    rec = atlas.row_for(decl, {"deps": (), "patched": True}, outside=(3, 2, 1), **kw)
    assert rec[-4:] == (3, 2, 1, 1)
    assert atlas.row_for(decl, {"deps": ()}, **kw)[-4:] == (-1, -1, -1, 0)


def test_no_column_is_a_fitted_index():
    """Shipping a complexity index later must be a deliberate act, not a drift."""
    names = {n for n, _ in atlas.COLUMNS}
    assert not any("complexity" in n or "difficulty" in n or "score" in n for n in names)


def test_a_row_still_has_exactly_as_many_fields_as_columns_declares():
    row = atlas.row_for(
        {"module": "P2M.Sol.S_A_b", "full_name": "P2MW.S_A_b.solution", "is_thm": True},
        None, library_id=1, module_id=2, keyword_id=3, file_ok=True,
        shape=atlas.term_shape("∀ x, x = x"), proof=atlas.proof_shape("by rfl"),
        prem=None, charged=None, theory_id=4, topic_id=5, subject_id=6,
        solution_key_id=7, decl_ord=8, stmt_chars=9, occ=(0, 0, 0))
    assert len(row) == len(atlas.COLUMNS)
    assert row[atlas.COLUMN_INDEX["role"]] == 1
    assert row[atlas.COLUMN_INDEX["is_standalone"]] == 1
    assert row[atlas.COLUMN_INDEX["decl_ord"]] == 8
