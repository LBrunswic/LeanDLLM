"""Per-row quality flags — the vector this project derived for a year and never stored.

Every criterion the maintainer's v4 design rests on is a per-example property that existed only as a
corpus-wide scalar: GAP-RUNS-006's zero-gold split is two integers, GAP-M2-016's template detection
is per SOURCE, GAP-M4-002's unpointed slots are one fraction. `tools/measure/example_quality.py`
writes the row vector so a later stage can stratify and CAP rather than delete — which is what
GAP-RUNS-006's own fix clause demands ("a prover must learn that some goals need no premise").

The pass is worth more than its own findings because of what it AGREES with. It reaches the corpus
through the shard's ragged offset arrays plus `deps.jsonl`; `premise_frequency.py` reaches it
through `deps.jsonl` joined against `decls.txt`; `corpus_shape.py` through the offsets alone; and
`missing_gold.py` through the label builder. Seven corpus_v2 figures are common to at least two of
them and every one agrees to the digit. Where a figure already exists in a gap ledger or a
neighbouring fixture, the tests below assert BOTH — a disagreement is the drift no other test sees.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
FIX = REPO / "tests" / "fixtures"
DOC = json.loads((FIX / "example_quality.json").read_text(encoding="utf-8"))
SHAPE = json.loads((FIX / "corpus_shape.json").read_text(encoding="utf-8"))
FREQ = json.loads((FIX / "premise_frequency.json").read_text(encoding="utf-8"))
GOLD = json.loads((FIX / "missing_gold.json").read_text(encoding="utf-8"))

V2 = DOC["corpora"]["corpus_v2"]
V3 = DOC["corpora"]["corpus_v3"]


def test_the_gold_slot_count_agrees_with_two_other_instruments():
    """The cross-check that licenses this fixture, and it is a THREE-way agreement.

    `example_quality` sums `premise_len`'s per-row lengths; `corpus_shape` counts entries in the same
    array by a different route; `premise_frequency` never touches the shard's arrays at all and joins
    `deps.jsonl` against `decls.txt`. Same 429,538. A disagreement would mean the shard's labels and
    the dependency extraction had drifted, which is the defect GAP-M1-004 exists to prevent.
    """
    assert V2["flags"]["gold_slots"] == 429_538
    assert SHAPE["strata"]["total_gold_slots"] == V2["flags"]["gold_slots"]
    assert FREQ["population"]["total_citations"] == V2["flags"]["gold_slots"]
    assert V2["corpus_id"] == SHAPE["corpus_id"][:16] == FREQ["corpus_id"][:16]


def test_the_zero_gold_stratum_decomposes_exactly_as_the_ledger_says():
    """GAP-RUNS-006's two causes, recomputed from a different direction.

    `premise_frequency` established 46,820 genuine + 13,926 extraction artefacts. This pass reaches
    the second number by asking whether each emitted declaration has a `deps.jsonl` record at all —
    no shared intermediate with that instrument's population block — and lands on the same split.
    """
    f = V2["flags"]
    assert f["zero_gold"] == 60_746
    assert f["no_deps_record"] == 13_926
    assert f["zero_gold_genuine"] == 46_820
    assert f["zero_gold_genuine"] + f["no_deps_record"] == f["zero_gold"]
    assert FREQ["population"]["zero_dep_rows"] == f["zero_gold_genuine"]
    assert FREQ["population"]["rows_with_no_deps_record"] == f["no_deps_record"]
    assert SHAPE["strata"]["zero_gold_rows"] == f["zero_gold"]


def test_the_pointer_supervision_figures_reproduce_gap_m4_002():
    """GAP-M4-002's committed triple, from the shard's own arrays.

    `missing_gold.py` builds labels to get these; this pass decodes proof ids `>= vocab_size` as dep
    indices (`labels = "dep_indexed_v1"`, enforced at `scmd/data/shard.py:229`). Different code,
    same three numbers — which is what makes the corpus_v3 regression below a measurement rather
    than an artefact of one instrument.
    """
    f = V2["flags"]
    s = GOLD["shard_labels"]
    assert f["rows_with_slots_but_no_pointer"] == s["rows_with_slots_but_no_pointer"] == 4_620
    assert f["unpointed_gold_slots"] == s["unpointed_slots"] == 19_748
    assert f["gold_slots"] == s["gold_slots"]
    assert abs(f["unpointed_gold_frac"] - 0.045975) < 1e-6


def test_the_at_cap_slot_count_matches_the_bound_missing_gold_already_pinned():
    """`slots_at_cap` is an UPPER bound on truncation and the two fixtures must agree on it.

    `test_missing_gold.py:186` asserts `builder_n_premise_truncated <= slots_at_lp_cap` with the
    docstring "exactly-full types land here too". This pass computes the at-cap side independently;
    if it drifted from 13,801 the inequality could hold while describing a different population.
    """
    assert V2["flags"]["slots_at_cap"] == GOLD["shard_labels"]["slots_at_lp_cap"] == 13_801
    assert GOLD["shard_labels"]["builder_n_premise_truncated"] <= V2["flags"]["slots_at_cap"]


def test_the_row_level_truncation_count_is_the_one_reduceat_gets_wrong():
    """11,308 rows, and the number is a trap detector.

    `corpus_shape.py`'s docstring records its first draft reporting **13,717** rows with a truncated
    slot against the true **11,308**, because `np.add.reduceat` mishandles empty groups and 31.5% of
    this corpus is empty in `premise_len`. This pass differences a cumulative sum at the offsets
    instead. Landing on 11,308 is therefore evidence that the grouping is right, not merely that the
    total is — the two instruments agree on the SLOT count either way, and only the ROW count
    separates a correct grouping from `reduceat`'s.
    """
    assert V2["flags"]["rows_with_a_capped_slot"] == 11_308
    assert V2["flags"]["rows_with_a_capped_slot"] < V2["flags"]["slots_at_cap"]
    assert V3["flags"]["rows_with_a_capped_slot"] == 18_493


def test_corpus_v3_regressed_on_pointer_supervision_and_this_fixture_can_see_it():
    """The defect `test_missing_gold.py` structurally cannot detect.

    That test asserts corpus_v2 literals from a committed dictionary and never opens a shard, so it
    was green through the entire 3.1x regression `doc/corpus-review-2026-08-19.md` section 5
    measured. This fixture carries BOTH corpora, so the comparison is a test rather than an audit.
    """
    assert V3["flags"]["unpointed_gold_frac"] > 0.14
    assert V2["flags"]["unpointed_gold_frac"] < 0.05
    ratio = V3["flags"]["unpointed_gold_frac"] / V2["flags"]["unpointed_gold_frac"]
    assert 3.0 < ratio < 3.2, f"expected the measured 3.1x regression, got {ratio:.2f}x"
    assert V3["flags"]["rows_with_slots_but_no_pointer"] == 13_757


def test_corpus_v2_ships_no_unk_and_corpus_v3_ships_6376():
    """The alphabet defect, as a per-corpus row rather than a paragraph.

    Same tokenizer artifact (`ms16k`, vocab 16,384) for both, so this is a property of the CORPUS.
    `[S4].unk_rate_max = 0.0` exists and is scoped to a mathlib population by
    `scmd/tok/cli.py:172-173`, so no gate reads it for corpus_v3.
    """
    assert V2["flags"]["unk_rows"] == 0
    assert V2["flags"]["unk_in_proof"] == V2["flags"]["unk_in_target"] == 0
    assert V3["flags"]["unk_in_proof"] == 818
    assert V3["flags"]["unk_in_proof"] + V3["flags"]["unk_in_target"] \
        + V3["flags"]["unk_in_premise"] == 6_376
    assert V2["geometry"]["vocab_size"] == V3["geometry"]["vocab_size"] == 16_384


def test_the_ambient_proxy_is_scored_against_all_200_targets_not_only_the_53_reachable():
    """The bug this test exists to prevent, because the pass shipped with it for one run.

    If the calibration universe is the 53 reachable names, every proxy positive inside it is a true
    positive, precision is 1.0 BY CONSTRUCTION, and the number is worthless. The universe must be the
    200 scored targets so that false positives are expressible. `ambient_baseline.json`'s own
    `names_from` points at a path that exists only on the laptop, which is why the universe comes
    from the arm-comparison fixture instead.
    """
    c = V2["proxy_calibration"]
    assert c["universe"] == 200, "the universe must be the scored targets, not the positives"
    assert c["reachable"] == 53
    assert c["false_positive"] > 0, "no false positives means the universe is degenerate"
    assert c["precision"] < 1.0
    assert 0.5 < c["recall"] < 0.9


def test_the_proxy_is_reported_with_its_error_and_never_presented_as_the_criterion():
    """Ambient reachability is the largest-effect criterion and the one that cannot be applied.

    15 tactics x 257,349 rows at ~6.7 s/target is ~480 CPU-days of REPL, so the corpus-scale
    criterion is a PROXY. A proxy whose error is not reported is a criterion pretending to be a
    measurement, which is the shape `[S21]`'s own gate text refuses elsewhere.
    """
    c = V2["proxy_calibration"]
    assert "note" in c and "480 CPU-days" in c["note"]
    assert c["true_positive"] + c["false_negative"] == c["reachable"]
    assert c["true_positive"] + c["false_positive"] == c["proxy_positive_in_universe"]


def test_inputs_are_recorded_with_the_sha_that_selected_them():
    """FR-4: seven shipped instruments resolve their inputs by a module constant and can read the
    wrong corpus with exit 0. This pass selects by content and says so in its own output, so a
    reader can tell which extraction a figure came from without trusting the filename.
    """
    assert "sha-matched d3cacad4e51ada7f" in V3["inputs"]["records_provenance"]
    assert "sha-matched aaf410267bbc4359" in V3["inputs"]["deps_provenance"]
    # corpus_v2 predates the manifest field; its provenance must SAY so rather than imply a check
    assert V2["inputs"]["records_provenance"].startswith("UNVERIFIED")


def test_the_resolver_refuses_a_mismatch_rather_than_reading_the_wrong_corpus(tmp_path):
    """The refusal is the whole point of the instrument, so it is tested rather than described.

    Synthetic files rather than `$data_root`, deliberately: a test that skips when the corpus is
    absent is a test that cannot fail on the laptop, and this guard has to hold on both hosts. The
    property under test is the resolver's arithmetic, which needs no corpus.
    """
    import hashlib

    # MOVED AT A1, and this test moved with it rather than being deleted. The resolver was written
    # here and is now `scmd.data.inputs.resolve_by_sha`, because the TRAINING path and four other
    # instruments needed the same one and a sixth copy of `V3_SWEEP_DIR` is what WR-21 is about.
    # The property is unchanged, which is the point of re-pointing the import instead of rewriting
    # the assertions: `example_quality`'s output is byte-identical across the move.
    from scmd.data.inputs import resolve_by_sha as _resolve_by_sha

    a = tmp_path / "a.jsonl"
    a.write_bytes(b'{"decls": []}\n')
    b = tmp_path / "b.jsonl"
    b.write_bytes(b'{"decls": [1]}\n')
    sha_a = hashlib.sha256(a.read_bytes()).hexdigest()

    # 1. the happy path selects BY CONTENT, not by position: `a` is second in the list
    got, prov = _resolve_by_sha(sha_a, [b, a], "records.jsonl")
    assert got == a and prov.startswith("sha-matched")

    # 2. a sha that matches nothing refuses, and names what it hashed
    with pytest.raises(SystemExit) as e:
        _resolve_by_sha("0" * 64, [a, b], "records.jsonl")
    assert "REFUSED" in str(e.value) and "Candidates hashed" in str(e.value)

    # 3. no sha AND several candidates refuses to guess — the corpus_v1/v2 case, and the one where
    #    picking `present[0]` would silently read corpus_v3's extraction on this host
    with pytest.raises(SystemExit) as e2:
        _resolve_by_sha(None, [a, b], "records.jsonl")
    assert "REFUSED" in str(e2.value)

    # 4. no sha and exactly one candidate is allowed, but must announce that nothing was verified
    only, prov1 = _resolve_by_sha(None, [a], "records.jsonl")
    assert only == a and prov1.startswith("UNVERIFIED")


def test_template_families_collapse_digits_and_primes():
    """GAP-M2-016's `table_N_rowN_kN_margin` shape, as a per-row family size."""
    import sys

    sys.path.insert(0, str(REPO))
    from tools.measure.example_quality import _norm_family

    assert _norm_family("A.table_5_row3_k2_margin") == _norm_family("B.table_91_row7_k11_margin")
    assert _norm_family("Foo.bar'") == _norm_family("Foo.bar")
    assert _norm_family("Foo.bar") != _norm_family("Foo.baz")


def test_is_instance_and_no_deps_record_are_the_same_population():
    """Three findings collapse into one, and this is the arithmetic that does it.

    GAP-RUNS-009 counts rows with no `deps.jsonl` record; `doc/gold-control-ceiling.md` counts rows
    whose gold proof cites constants absent from `BASE`; and both concentrate in `instance`
    declarations. They are not three overlapping classes — on corpus_v2 EVERY instance row lacks a
    deps record and exactly one no-record row is not an instance. The consequence for a v4 design is
    that "exclude instance TARGETs" and "repair GAP-RUNS-009" are the SAME action, not two options
    on a fork.
    """
    v2, v3 = V2["flags"], V3["flags"]
    assert v2["is_instance"] == 13_925 and v2["no_deps_record"] == 13_926
    assert v2["instance_with_a_deps_record"] == 0, "every corpus_v2 instance lacks a deps record"
    assert v2["no_deps_record_not_instance"] == 1
    assert v3["is_instance"] == 16_838 and v3["no_deps_record"] == 16_842
    assert v3["instance_with_a_deps_record"] == 1
    assert v3["no_deps_record_not_instance"] == 5
    # the identity, stated as a bound rather than as equality so it survives a rebuild
    for c in (v2, v3):
        symmetric_difference = c["instance_with_a_deps_record"] + c["no_deps_record_not_instance"]
        assert symmetric_difference <= 10, (
            "is_instance and no_deps_record have drifted apart; the v4 fork's collapse depended on "
            f"them being one population and the symmetric difference is now {symmetric_difference}")


def test_the_gold_control_ceiling_decomposes_into_that_population_plus_a_named_residue():
    """C2′ is 75% GAP-RUNS-009 seen through the verifier, and the residue is three named rows.

    `doc/gold-control-ceiling.md` measured 12 of 200 pinned targets BASE-incomplete. 9 of the 12 have
    no deps record and 9 are `instance`; the same 9. So the finding is mostly a second view of a
    class this corpus already flags, and the genuinely new part is 3 targets = 1.5% of the pinned
    set. Recorded because "6% of corpus_v2 is broken" and "1.5% of corpus_v2 is broken in a way
    nothing else sees" are very different inputs to a v4 decision.
    """
    g = DOC["c2prime_ground_truth"]
    assert g["universe"] == 200 and g["base_incomplete"] == 12
    assert g["base_incomplete_no_deps_record"] == 9 == g["base_incomplete_instance"]
    assert g["base_incomplete_residue"] == 3
    assert len(g["residue_decls"]) == g["base_incomplete_residue"]
    assert g["base_incomplete_no_deps_record"] + g["base_incomplete_residue"] == g["base_incomplete"]

    # Itemised, not asserted. An exploration of this claim could not verify it because neither
    # doc/corpus-quality-criteria.md nor doc/gold-control-ceiling.md listed WHICH 9 — so the two
    # lists are in the fixture and the partition is checked here.
    nine, three = g["no_deps_record_decls"], g["residue_decls"]
    assert len(nine) == 9 and len(three) == 3
    assert not set(nine) & set(three), "the two halves must be disjoint"
    assert len(set(nine) | set(three)) == 12, "and together they must be the 12"

    # The partition is not merely arithmetic: it is a KEYWORD partition, which is what makes the
    # deps_v4 population widening the repair for one half and not the other.
    kw = g["keyword_of_the_12"]
    assert {kw[n] for n in nine} == {"instance"}, "all 9 repairable rows are instance declarations"
    assert {kw[n] for n in three} == {"lemma", "theorem"}, "and no residue row is"


def test_the_used_constants_proxy_for_c2prime_does_not_work():
    """A refuted instrument, pinned so it is not rebuilt.

    The obvious static approximation of C2′ is `usedConstants − ambient − BASE > 0`. It fails, and
    the reason is in `scmd/lean/verify.py:527-552`: the verifier resolves atoms **written in the
    proof** (`ident_atoms` over the proof's char range) and uses `usedConstants` only to
    disambiguate them. So `usedConstants` is a far larger set — a `simp` proof charges constants
    whose names never appear in the text — and the flag fires on half the corpus. Measured on the
    190 scoreable pinned targets: precision **0.031**, best **0.040** at threshold >= 10, against a
    recall that only ever covers 3 of the 12 because the other 9 have no spans or no deps record.

    The honest conclusion is that C2′ needs Lean and cannot be had statically. Pinned as a negative
    result so the next session does not spend the afternoon rediscovering it.
    """
    assert DOC["c2prime_ground_truth"]["static_proxy_verdict"].startswith("REFUTED")


def test_both_corpora_carry_every_flag_the_v4_criteria_name():
    """The criteria document is only executable if the flags it names exist for both corpora."""
    needed = {"zero_gold", "no_deps_record", "zero_gold_genuine", "single_atom_proof",
              "rows_with_slots_but_no_pointer", "gold_slots", "unpointed_gold_slots",
              "slots_at_cap", "unk_rows", "template_family_ge_min",
              "is_instance", "instance_with_a_deps_record", "no_deps_record_not_instance"}
    for name, c in DOC["corpora"].items():
        assert needed <= set(c["flags"]), f"{name} is missing {needed - set(c['flags'])}"
        assert set(c["gold_len_quintile"]) == {"1", "2", "3", "4", "5"}
        assert sum(c["gold_len_quintile"].values()) == c["n_examples"]
