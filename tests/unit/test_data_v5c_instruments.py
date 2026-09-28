"""Two instrument defects the corpus_v5c mini gate found (2026-09-27). Neither changes a shard byte.

1. `shard.unpointed_gold_frac` counted proof pointers only. It read 0.4375 on a target-pointer shard,
   where depth 1 includes constants only the statement names and their slots are pointed in the TARGET.
2. `premise_audit.literal_outside_base` flagged the declaration's OWN name. That was 995 of 997
   sampled target audits, so the audit reported the instrument rather than the corpus.
"""
from __future__ import annotations

from scmd.data.build import pointed_slots
from scmd.data.premise_audit import literal_outside_base
from scmd.lean.ambient import NameUniverse

V = 16384


def test_a_slot_pointed_only_in_the_target_counts_as_pointed():
    proof = [5, V + 0, 7]
    target = [9, V + 1, V + 0]
    both, by_proof = pointed_slots(proof, target, V)
    assert both == {0, 1} and by_proof == {0}


def test_an_older_shard_reads_the_same_as_before():
    """The quiet twin: a target with no pointer leaves the union equal to the proof's own set."""
    both, by_proof = pointed_slots([V + 2, 3], [1, 2, 3], V)
    assert both == by_proof == {2}


def _universe(tmp_path) -> NameUniverse:
    t = tmp_path / "names.tsv"
    t.write_text("Foo.bar\tMathlib.Foo\t\nFoo.baz\tMathlib.Foo\t\n", encoding="utf-8")
    return NameUniverse.load(t, premise_prefixes=("Mathlib.",))


def test_the_declarations_own_name_is_not_a_finding(tmp_path):
    u = _universe(tmp_path)
    got = literal_outside_base("theorem bar : True := Foo.bar", "", "Foo.bar", u)
    assert got == []


def test_another_premise_is_still_a_finding(tmp_path):
    """The firing twin: exempting the own name must not exempt a real premise."""
    u = _universe(tmp_path)
    got = literal_outside_base("exact Foo.baz", "", "Foo.bar", u)
    assert [f.name for f in got] == ["Foo.baz"]


# ── C7: `n_resolved_not_in_deps` split by why, so its pre-registered zero is `other` alone ──────
from scmd.tok.align import dep_occurrences  # noqa: E402


def _refs(src: str, pairs: list[tuple[str, str]]) -> dict[tuple[int, int], str]:
    out, at = {}, 0
    for written, const in pairs:
        i = src.index(written, at)
        out[(i, i + len(written))] = const
        at = i + len(written)
    return out


def test_every_reference_outside_deps_gets_its_class():
    src = "exact Foo.foo inferInstance Foo.bar Foo.baz"
    refs = _refs(src, [("Foo.foo", "Foo.foo"), ("inferInstance", "inferInstance"),
                       ("Foo.bar", "Foo.bar"), ("Foo.baz", "Foo.baz")])
    al = dep_occurrences(src, ["Foo.foo"], pointer_rules="v3", resolved_refs=refs,
                         ambient=frozenset({"inferInstance"}), own="Foo.bar")
    assert al.n_resolved_not_in_deps == 3
    assert al.resolved_not_in_deps_by_class == {"ambient": 1, "self": 1, "other": 1}


def test_a_case_label_is_its_own_class():
    src = "match n with\n  | zero => rfl"
    refs = _refs(src, [("zero", "Nat.zero")])
    al = dep_occurrences(src, [], pointer_rules="v3", resolved_refs=refs, own="Foo.bar")
    assert al.resolved_not_in_deps_by_class == {"label": 1}


def test_without_the_new_arguments_nothing_is_exempt():
    """The quiet twin: callers that pass no ambient list and no own name see every miss as `other`."""
    src = "exact inferInstance"
    refs = _refs(src, [("inferInstance", "inferInstance")])
    al = dep_occurrences(src, [], pointer_rules="v3", resolved_refs=refs)
    assert al.resolved_not_in_deps_by_class == {"other": 1}


def test_a_continuation_piece_the_lexer_mistakes_for_an_atom_is_classed_cont():
    """`A⁻¹.transpose_transpose`: the lexer starts a new atom after the postfix `⁻¹`, where `.ilean`
    records the second piece of a dotted access (`proof_cont`). The deps rule excludes it by design,
    so it must land in `cont`, not in the zero-bounded `other` (mini_E: 6 of 6 `other` were this)."""
    src = "rw [← A⁻¹.transpose_transpose]"
    i = src.index("transpose_transpose")
    refs = {(i, i + len("transpose_transpose")): "Matrix.transpose_transpose"}
    flags = {(i, i + len("transpose_transpose")): "cont"}
    al = dep_occurrences(src, [], pointer_rules="v3", resolved_refs=refs, own="Foo.bar",
                         ref_flags=flags)
    assert al.resolved_not_in_deps_by_class == {"cont": 1}
    # the quiet twin: without the flag, the same reference is the unexplained `other`
    al2 = dep_occurrences(src, [], pointer_rules="v3", resolved_refs=refs, own="Foo.bar")
    assert al2.resolved_not_in_deps_by_class == {"other": 1}


# ── the ruling of 2026-09-28: a constant named only inside an aesop/grind argument is refused ──
from scmd.data.ilean_deps import tactic_arg_spans, unrecorded_tactic_args  # noqa: E402


def test_the_aesop_rule_clauses_are_found_and_config_clauses_are_not():
    p = "by\n  aesop (add simp [disjoint_left, insert_subset_iff]) (rule_sets := [Foo])"
    assert [t for *_, t in tactic_arg_spans(p)] == ["aesop"]
    assert unrecorded_tactic_args(p, []) == ["disjoint_left", "insert_subset_iff"]


def test_grind_lists_are_found_in_every_position_and_a_bare_grind_has_none():
    q = "by simp (disch := grind [Finset.mem_antidiagonal, ← foo]); grind only [bar]; grind"
    assert [t for *_, t in tactic_arg_spans(q)] == ["grind", "grind"]
    bar = q.index("bar")
    assert unrecorded_tactic_args(q, [(bar, bar + 3)]) == ["Finset.mem_antidiagonal", "foo"]


def test_a_recorded_name_a_local_and_a_clause_word_are_not_misses():
    p = "by aesop (add safe apply h) (add norm simp Foo.bar)"
    fb = p.index("Foo.bar")
    assert unrecorded_tactic_args(p, [(fb, fb + 7)], frozenset({"h"})) == []


def test_the_build_refuses_the_row_only_under_the_flag():
    from scmd.data.build import BuildStats, build_config_of, build_examples
    from scmd.data.shard import ShardGeometry

    class Tok:
        vocab_size = 16384

        def encode(self, t):
            return [ord(c) % 512 for c in t]

        def encode_codec(self, t):
            return [ord(c) % 512 for c in t]

        def encode_codec_with_offsets(self, t):
            return self.encode_codec(t), [(i, i + 1) for i in range(len(t))]

    block = {"full_name": "Foo.bar", "module": "M", "proof_source": "by aesop (add simp baz)",
             "pp_type": "True", "stmt_source": "theorem bar : True"}
    kw = dict(deps_by_name={"Foo.bar": []}, types={}, tokenizer=Tok(),
              geom=ShardGeometry(vocab_size=16384), resolved_refs={("M", "Foo.bar"): {}},
              referenced_constants=frozenset({"Foo.baz"}))
    st = BuildStats()
    assert len(list(build_examples(iter([dict(block)]), stats=st, **kw))) == 1
    st2 = BuildStats()
    assert list(build_examples(iter([dict(block)]), stats=st2, refuse_unrecorded_tactic_args=True,
                               **kw)) == []
    assert st2.n_unrecorded_tactic_arg == 1 and st2.n_dropped == 1
    assert build_config_of(ShardGeometry(vocab_size=16384),
                           refuse_unrecorded_tactic_args=True)["refuse_unrecorded_tactic_args"]


def test_a_word_that_denotes_no_constant_is_not_a_miss():
    """`grind [show a = b by ring]` passes a TERM; its words are syntax and locals, not rule names.
    Only an identifier whose scope candidates meet a referenced constant counts."""
    from scmd.data.ilean_deps import scope_candidates

    q = "by grind [show a = b by ring, mem_colon]"
    known = {"Submodule.mem_colon"}
    miss = unrecorded_tactic_args(q, [], frozenset({"a", "b"}),
                                  is_constant=lambda w: any(c in known for c in scope_candidates(
                                      w, "Submodule.iInf_colon", ())))
    assert miss == ["mem_colon"]
