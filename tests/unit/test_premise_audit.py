"""`scmd.data.premise_audit` — premises a gold proof cites that BASE does not carry.

The universe below reproduces, in six rows, each mechanism the 2026-09-25 v5b measurement found:
a `Theorems.*` constant (classified AMBIENT under the boundary canon_v9 was resolved with), a
`Definitions.*` constant, a same-module private helper, a mathlib lemma, the tactic word `symm`
that also names a root constant, and a core name that is ambient under every boundary.
"""
from __future__ import annotations

import pytest

from scmd.data import premise_audit as pa
from scmd.lean.ambient import NameUniverse

ROWS = [
    ("mul_comm", "Mathlib.Algebra.Group.Defs", "t"),
    ("ModularCurve.relfinrank_modularFunctionField", "Theorems.Thm_ModularCurve_relfinrank", "t"),
    ("CartierDual.ext", "Definitions.Def_HopfAlgebra_CartierDual", "t"),
    ("P2MW.S_X.ModularCurve.W1.Gen", "P2M.Sol.S_X", "p"),
    ("P2MW.S_Other.Helper", "P2M.Sol.S_Other", "p"),
    ("symm", "Mathlib.Order.Defs.Unbundled", "t"),
    ("Nat.succ", "Init.Prelude", "."),
]
UNION = ("Mathlib.", "P2M.", "Definitions.", "Theorems.")
CANON_V9 = ("Mathlib.", "P2M.")


@pytest.fixture
def u4() -> NameUniverse:
    return NameUniverse.from_rows(ROWS, premise_prefixes=UNION)


@pytest.fixture
def u2() -> NameUniverse:
    return NameUniverse.from_rows(ROWS, premise_prefixes=CANON_V9)


def _decl(proof: str, *, stmt: str = "theorem relfinrank_full_of (N : ℕ) (hg : Gen N) : a = b",
          module: str = "P2M.Sol.S_X", spans=None) -> dict:
    return {"full_name": "P2MW.S_X.ModularCurve.W1.relfinrank_full_of",
            "source_name": "relfinrank_full_of", "module": module, "stmt_source": stmt,
            "proof_source": proof, "spans": spans or []}


PROOF = ("by\n  unfold Gen at hg\n  symm\n"
         "  rw [← hg, ModularCurve.relfinrank_modularFunctionField N, mul_comm]\n"
         "  exact CartierDual.ext")


# ══ classes ══════════════════════════════════════════════════════════════════════════════════════


def test_premise_class_follows_the_boundary(u2, u4):
    name = "ModularCurve.relfinrank_modularFunctionField"
    assert pa.premise_class(name, u4) == "Theorems"
    assert pa.premise_class(name, u2) is None          # the canon_v9 defect, in one line
    assert pa.premise_class("Nat.succ", u4) is None     # core stays ambient under every boundary
    assert pa.premise_class("P2MW.S_X.ModularCurve.W1.Gen", u4) == pa.PRIVATE


# ══ record level ═════════════════════════════════════════════════════════════════════════════════


def test_a_theorems_citation_is_ambient_under_the_canon_v9_boundary_and_a_dep_under_the_union(u2, u4):
    old = pa.reresolve_decl(_decl(PROOF), u2)
    new = pa.reresolve_decl(_decl(PROOF), u4)
    assert "ModularCurve.relfinrank_modularFunctionField" not in old.deps
    assert "CartierDual.ext" not in old.deps
    assert {"ModularCurve.relfinrank_modularFunctionField", "CartierDual.ext"} <= set(new.deps)
    d = pa.delta(old.deps, new)
    assert d.added == {"Theorems": ("ModularCurve.relfinrank_modularFunctionField",),
                       "Definitions": ("CartierDual.ext",),
                       pa.PRIVATE: ("P2MW.S_X.ModularCurve.W1.Gen",)}
    assert d.lost == ()


def test_a_same_module_private_helper_is_separated_from_ambient(u4):
    rr = pa.reresolve_decl(_decl(PROOF), u4)
    assert rr.private == ("P2MW.S_X.ModularCurve.W1.Gen",)
    assert rr.cats["P2MW.S_X.ModularCurve.W1.Gen"] == pa.PRIVATE
    assert "P2MW.S_X.ModularCurve.W1.Gen" not in rr.deps


def test_a_private_helper_from_another_module_is_not_reachable(u4):
    rr = pa.reresolve_decl(_decl("by exact P2MW.S_Other.Helper"), u4)
    assert rr.private == () and rr.deps == ()


def test_a_tactic_word_at_a_tactic_head_is_not_a_citation_but_in_term_position_it_is(u4):
    assert "symm" not in pa.reresolve_decl(_decl("by\n  symm\n  rfl"), u4).deps
    assert "symm" in pa.reresolve_decl(_decl("by\n  exact symm h"), u4).deps


def test_a_local_shadowing_a_constant_is_not_a_citation(u4):
    stmt = "theorem t (mul_comm : a = b) : b = a"
    assert "mul_comm" not in pa.reresolve_decl(_decl("by exact mul_comm.symm", stmt=stmt), u4).deps


def test_confirmed_is_the_elaborators_charge(u4):
    spans = [{"used_constants": ["CartierDual.ext"]}]
    rr = pa.reresolve_decl(_decl(PROOF, spans=spans), u4)
    assert rr.confirmed == frozenset({"CartierDual.ext"})


def test_boundary_agreement_names_the_boundary_a_file_was_resolved_under(u2, u4):
    d = _decl(PROOF)
    recorded = pa.reresolve_decl(d, u2).deps      # a file written under the canon_v9 boundary
    got = pa.boundary_agreement([(d, recorded)], {"canon_v9": u2, "union": u4})
    assert got == {"n": 1, "agreement": {"canon_v9": 1.0, "union": 0.0}}


# ══ shard level ══════════════════════════════════════════════════════════════════════════════════


class _Tok:
    """A stand-in tokenizer: ids index a word list, decoded runs join with nothing."""

    def __init__(self, words):
        self.words = words

    def decode(self, ids):
        return "".join(self.words[i] for i in ids)


def test_decode_with_sentinel_replaces_every_pointer_and_decodes_runs_whole():
    tok = _Tok(["by", " rw", " [", "a", "b", "]"])
    text, n = pa.decode_with_sentinel([0, 1, 2, 3, 4, 100, 5], tok, vocab_size=10)
    assert n == 1
    assert text == "by rw [ab" + pa.SENTINEL + "]"


def test_literal_outside_base_counts_only_uncopyable_premise_names(u4):
    proof = ("by\n  rw [" + pa.SENTINEL + ", ModularCurve.relfinrank_modularFunctionField N, "
             "mul_comm]\n  symm\n  exact h.symm")
    got = pa.literal_outside_base(proof, "theorem t (h : a = b) : b = a",
                                  "P2MW.S_X.ModularCurve.W1.t", u4, module="P2M.Sol.S_X",
                                  deps=["mul_comm"])
    assert [(f.name, f.cls, f.in_base) for f in got] == [
        ("ModularCurve.relfinrank_modularFunctionField", "Theorems", False),
        ("mul_comm", "Mathlib", True),
    ]
    assert pa.summarise_findings(got) == {"Theorems": 1, "in_base_unpointed": 1}


def test_a_name_written_in_the_target_is_copyable_and_not_counted(u4):
    got = pa.literal_outside_base("by exact CartierDual.ext", "theorem t : CartierDual.ext = x",
                                  "t", u4)
    assert got == []


def test_a_private_helper_is_visible_only_with_its_module(u4):
    decl = "P2MW.S_X.ModularCurve.W1.t"
    assert pa.literal_outside_base("by unfold Gen", "theorem t : x", decl, u4) == []
    got = pa.literal_outside_base("by exact Gen", "theorem t : x", decl, u4, module="P2M.Sol.S_X")
    assert [(f.name, f.cls) for f in got] == [("P2MW.S_X.ModularCurve.W1.Gen", pa.PRIVATE)]


# ══ a whole shard, through the real tokenizer ════════════════════════════════════════════════════


def _tiny_shard(tmp_path):
    from scmd.common.schemas import SHARD_SCHEMA
    from scmd.data.shard import Example, Manifest, ShardGeometry, ShardReader, write_shard
    from scmd.tok.pure import PureTokenizer

    tok = PureTokenizer.from_artifact("ms16k")
    V = 16384
    geom = ShardGeometry(vocab_size=V)

    def ex(decl, pieces, target="theorem t : x = y"):
        ids = []
        for p in pieces:
            ids += [V + p] if isinstance(p, int) else tok.encode(p)
        return Example(decl=decl, target=tok.encode(target), proof=ids, premises=[[7]],
                       deps=["mul_comm"])

    rows = [
        # a pointer where `mul_comm` was, and a Theorems constant still written out
        ex("P2MW.S_X.ModularCurve.W1.a",
           ["by\n  rw [", 0, ", ModularCurve.relfinrank_modularFunctionField N]"]),
        # clean: everything cited is a pointer
        ex("P2MW.S_X.ModularCurve.W1.b", ["by\n  exact ", 0]),
        # the same Theorems constant, but written in the target: copyable, not counted
        ex("P2MW.S_X.ModularCurve.W1.c", ["by exact ModularCurve.relfinrank_modularFunctionField"],
           target="theorem c : ModularCurve.relfinrank_modularFunctionField = x"),
    ]
    write_shard(tmp_path, iter(rows), geom=geom, manifest=Manifest(
        schema=SHARD_SCHEMA, corpus_id="cid", tokenizer_id="tok", geometry=geom, n_examples=0,
        split="all", seed=0))
    return ShardReader(tmp_path, check_geometry=False), tok


def test_a_shard_audit_counts_the_written_name_and_never_a_pointer(tmp_path, u4):
    reader, tok = _tiny_shard(tmp_path)
    audit = pa.ShardAudit()
    for i in range(len(reader)):
        ctx = pa.RowContext(group="flt_p2m/2", split_file=i % 2)
        n_ptr, f = pa.audit_row(reader, i, tok, u4, ctx)
        audit.add(ctx, n_ptr, f)
    s = audit.summary()
    g = s["groups"]["flt_p2m/2"]
    assert (g["rows"], g["rows_outside"], g["rows:Theorems"], g["pointers"]) == (3, 1, 1, 2)
    assert s["groups"]["ALL"]["rows"] == 3                  # a group is never double-counted
    assert s["distinct_names"] == {"Theorems": 1}


def test_a_mangled_private_constant_is_demangled_and_counted_as_a_premise(u4):
    assert pa.demangle_private("_private.0.P2MW.S_X.ModularCurve.W1.Gen") == \
        "P2MW.S_X.ModularCurve.W1.Gen"
    assert pa.demangle_private("_private.P2M.Sol.S_X.0.P2MW.S_X.ModularCurve.W1.Gen") == \
        "P2MW.S_X.ModularCurve.W1.Gen"
    assert pa.demangle_private("mul_comm") == "mul_comm"
    pred = pa.premise_predicate(u4)
    assert pred("_private.0.P2MW.S_X.ModularCurve.W1.Gen")
    assert pred("mul_comm") and not pred("Nat.succ") and not pred("_private.0.Nope")


def test_outside_counts_are_the_atlas_v3_columns(u2, u4):
    recorded = pa.reresolve_decl(_decl(PROOF), u2).deps          # canon_v9-shaped record
    assert pa.outside_counts(_decl(PROOF), recorded, u4) == (2, 2, 1)


def test_a_private_helper_is_confirmed_by_its_mangled_charge(u4):
    spans = [{"used_constants": ["_private.0.P2MW.S_X.ModularCurve.W1.Gen"]}]
    rr = pa.reresolve_decl(_decl(PROOF, spans=spans), u4)
    assert "P2MW.S_X.ModularCurve.W1.Gen" in rr.confirmed


def test_the_type_of_a_have_is_not_collected_as_a_binder(u4):
    rr = pa.reresolve_decl(_decl("by\n  have key : mul_comm = mul_comm := rfl\n  exact key"), u4)
    assert "mul_comm" in rr.deps


# ══ fix C: syntax that resolves to a constant is not a citation ══════════════════════════════════

ROWS_C = ROWS + [("Matrix.zero", "Mathlib.Data.Matrix.Basic", "t"),
                 ("Stream'.WSeq.cons", "Mathlib.Data.WSeq", "."),
                 ("CategoryTheory.cat_disch", "Mathlib.CategoryTheory.Tactic", "."),
                 ("lift_lt_aleph_natCast", "Mathlib.SetTheory.Aleph", "t")]


@pytest.fixture
def uc() -> NameUniverse:
    return NameUniverse.from_rows(ROWS_C, premise_prefixes=UNION)


def test_alternative_labels_case_tags_and_tactic_macros_are_not_citations(uc):
    proof = ("by\n  induction k with\n  | zero =>\n    simp\n  | succ k ih => exact ih\n"
             "  case h2.cons => cat_disch")
    assert pa.literal_outside_base(proof, "theorem t : x", "Matrix.t", uc) == []
    assert pa.literal_outside_base("by cat_disch", "theorem t : x", "CategoryTheory.t", uc) == []


def test_the_same_names_in_term_position_are_still_citations(uc):
    got = pa.literal_outside_base("by\n  exact (Matrix.zero ▸ h)", "theorem t : x", "Matrix.t", uc)
    assert [f.name for f in got] == ["Matrix.zero"]
    # a TERM-mode proof whose first token is the constant it applies: position 0, not a tactic head
    got = pa.literal_outside_base("lift_lt_aleph_natCast", "theorem t : x", "Cardinal.t", uc)
    assert [f.name for f in got] == ["lift_lt_aleph_natCast"]



def test_the_target_audit_decodes_pointers_and_counts_names_left_written(tmp_path, u4):
    """corpus_v5c: a target pointer is a sentinel to the audit (never `<unk>`), and a premise name
    still spelled in the target is a finding."""
    from scmd.common.schemas import SHARD_SCHEMA
    from scmd.data.shard import Example, Manifest, ShardGeometry, ShardReader, write_shard
    from scmd.tok.pure import PureTokenizer

    tok = PureTokenizer.from_artifact("ms16k")
    V = 16384
    geom = ShardGeometry(vocab_size=V)
    tgt = tok.encode("x = ") + [V + 0] + tok.encode(" ∧ ModularCurve.relfinrank_modularFunctionField")
    rows = [Example(decl="P2MW.S_X.ModularCurve.W1.a", target=tgt, proof=tok.encode("by rfl"),
                    premises=[[7]], deps=["mul_comm"])]
    write_shard(tmp_path, iter(rows), geom=geom, manifest=Manifest(
        schema=SHARD_SCHEMA, corpus_id="cid", tokenizer_id="tok", geometry=geom, n_examples=0,
        split="all", seed=0))
    r = ShardReader(tmp_path, check_geometry=False)
    n_ptr, f = pa.audit_target(r, 0, tok, u4, pa.RowContext(deps=("mul_comm",)))
    assert n_ptr == 1
    assert [(x.name, x.in_base) for x in f] == [
        ("ModularCurve.relfinrank_modularFunctionField", False)]
    audit = pa.ShardAudit()
    audit.add_target(pa.RowContext(group="g"), n_ptr, f)
    g = audit.summary()["groups"]["g"]
    assert g["rows_target_outside"] == 1 and g["target_pointers"] == 1
