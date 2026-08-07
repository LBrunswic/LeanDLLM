"""MISSING GOLD — gold proofs whose own `BASE` does not contain a premise they cite.

`[S16]`'s gold control fed the GOLD PROOF through the pass@1 probe, whose only correct answer is
1.0, and read 366/400. Thirteen of the seventeen failures were `admissible = False`, three of them
with Lean HAPPY. That was recorded as prose and a count, which cannot distinguish a property of the
CORPUS from an artifact of one 200-target draw — and the difference decides whether §3's sufficiency
guarantee holds, which is what C1 rests on.

`tools/measure/missing_gold.py --all` answered it, and this file pins the answer so a later
paragraph cannot drift from it (the rule WR-40 established: prose that restates a measurement is
checked against the measurement).

THE FIGURES ARE A LOWER BOUND, NOT AN ESTIMATE. The pass calls `verify.admissibility` — stage 1,
"allowed to be wrong only by being too permissive" — so a row it reports is one the shipped verifier
would actually refuse, and rows it defers may still be missing gold. Stage 1 finds 9 of the eval
draw's 200 where the full two-stage control found 13, which is the inequality holding.
"""

from __future__ import annotations

import json
from pathlib import Path

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "missing_gold.json"
DOC = json.loads(FIXTURE.read_text(encoding="utf-8"))


def test_missing_gold_is_a_property_of_the_corpus_not_of_the_eval_draw():
    """The question the 200-target control could not answer, and the reason the corpus was scanned.

    6.60% of `corpus_v2`'s parsed blocks cite a premise their own gold dep set does not contain. The
    eval draw's 4.5% is a sample of that, not a coincidence of one seed: at p = 0.066 over n = 200
    the expected count is 13.0 with sd 3.5, and 9 is 1.1 sd low. So `[S16]`'s gold-control ceiling
    is the corpus showing through the probe, and `[S17]`'s campaign inherits it.
    """
    c, d = DOC["corpus"], DOC["eval_draw"]
    assert c["n_scanned"] == 196_929 and c["n_missing_gold"] == 12_997
    assert c["frac_missing_gold"] == 0.06599840551670907
    assert d["n_scanned"] == 200 and d["n_missing_gold"] == 9

    # The draw is consistent with the corpus rate — asserted as the arithmetic, not by eye.
    p, n = c["frac_missing_gold"], d["n_scanned"]
    sd = (n * p * (1 - p)) ** 0.5
    assert abs(d["n_missing_gold"] - n * p) < 2 * sd, (
        f"the eval draw's {d['n_missing_gold']} is more than 2 sd from the corpus rate's "
        f"{n * p:.1f} +/- {sd:.1f} — the draw would then be its own defect, not a sample")


def test_the_defect_is_concentrated_in_the_rows_that_have_no_gold_to_select():
    """GAP-RUNS-006's two strata, and the reason they are not one number.

    A zero-gold row is 9.4x more likely to cite a premise `BASE` lacks — 17.18% against 1.83%. Both
    facts are about the same corpus and they say opposite things about C1: on rows that DO present
    their premises the extraction is 98.2% sufficient, and on the third that present none it is not
    a selection task at all.
    """
    z, h = DOC["corpus"]["zero_gold"], DOC["corpus"]["has_gold"]
    assert z["n"] == 61_230 and z["n_missing"] == 10_518
    assert h["n"] == 135_699 and h["n_missing"] == 2_479
    assert z["frac"] / h["frac"] > 9.0, "the strata differ by an order of magnitude, not a little"
    assert z["n_missing"] / DOC["corpus"]["n_missing_gold"] > 0.80, (
        "four fifths of the defect lives in the zero-gold stratum, which is what makes it a "
        "question about §3's dep extraction rather than about the K slots")


def test_the_missing_names_are_structural_and_two_mechanisms_are_separable():
    """13,855 distinct names but a very short head — CORRECTED 2026-08-07.

    AN EARLIER EDITION OF THIS DOCSTRING SAID the 27.6% non-theorem share was "S3's dep extraction
    applies that filter, and stage-1 admissibility does NOT" — a rule mismatch between extractor
    and verifier. That is REFUTED: `resolve_deps` splits premise-vs-ambient on
    `universe.is_premise` alone (a module-prefix test; `NameUniverse.theorems` is consulted
    nowhere on the extraction path), the committed `deps_v3` carries `Set` as a dep 1,028 times,
    and the non-theorem share is FLAT across strata (26.9% / 30.5% / 29.8% — see
    `join_miss.non_theorem_frac_by_stratum`), which is the signature of a property with no causal
    role. What generates most of the gap is the INSTANCE JOIN-MISS pinned by
    `test_the_join_miss_is_the_instance_population_not_r7` below (GAP-RUNS-009).

    What stands: the CATEGORY AXIOMS head the real-fact tail (`Category.assoc` 310, `comp_id`
    224, `id_comp` 162 — R7, a `simp` proof naming zero premises consumes 16 constants), and
    `symm` (71) / `trans` (50) are the known tactic-head deferral leak.

    PROVENANCE CAVEAT: this block's figures were computed over per-row `missing` lists truncated
    at 16 by `missing_gold.py`; the untruncated totals are in `join_miss.untruncated_names`
    (28,367 / 13,986 / 7,789) and the shares agree to 0.2pp.
    """
    n = DOC["names"]
    assert n["distinct"] == 13_855 and n["citations"] == 28_002
    assert n["non_theorem_citations"] == 7_742
    frac = n["non_theorem_citations"] / n["citations"]
    assert 0.27 < frac < 0.28, f"non-theorem share moved to {frac:.3f}; re-read the decomposition"
    u = DOC["join_miss"]["untruncated_names"]
    assert abs(u["non_theorem_citations"] / u["citations"] - frac) < 0.002, (
        "the [:16] truncation materially moved the non-theorem share; the committed block can no "
        "longer stand in for the untruncated computation")

    top = {r["name"]: r for r in n["top50"]}
    for axiom in ("CategoryTheory.Category.assoc", "CategoryTheory.Category.comp_id",
                  "CategoryTheory.Category.id_comp"):
        assert top[axiom]["is_theorem"] is True, f"{axiom} is a fact, not type vocabulary"
    for vocab in ("Set", "CategoryTheory.IsIso", "CategoryTheory.asIso"):
        assert top[vocab]["is_theorem"] is False, (
            f"{vocab} is not a theorem — but the extractor does not filter on that (Set is a dep "
            "1,028 times in deps_v3), so this flag names the citation's KIND, not a mechanism")

    # More than half the affected rows are missing exactly ONE name, which is what says the defect
    # is a thin systematic edge rather than whole dep sets going astray.
    assert n["rows_missing_exactly_one"] / DOC["corpus"]["n_missing_gold"] > 0.5


def test_the_join_miss_is_the_instance_population_not_r7():
    """GAP-RUNS-009: the dominant mechanism is a population predicate mismatch, not `simp`.

    `iter_blocks` selects on the ELABORATOR's `is_thm` — true for an `instance` of a Prop-valued
    class — while `deps_v3` was written over source-keyword `parsed_pairs`. So 14,025 blocks
    (14,024 `instance` + 1) reach the corpus build with no deps record, `build.py` emits them
    with BASE = ∅, and their gold proofs still cite real premises. `extract.py`'s `is_theorem`
    docstring documents this exact trap and `isThm_disagrees` exists to make it auditable; the
    audit is this test.
    """
    j = DOC["join_miss"]
    assert j["no_deps_record"] == 14_025
    assert j["keyword_histogram"]["instance"] == 14_024
    assert j["n_blocks"] == DOC["corpus"]["n_scanned"] == 196_929

    # The waterfall that reconciles S3's 25.8% zero-dependency with the shard's 31.50% zero-gold:
    # joined-empty + no-record = parsed-block zero-gold; minus the build's drops = shard zero-slot.
    assert j["joined_empty_deps"] + j["no_deps_record"] == j["zero_gold_parsed_blocks"] == 61_230
    assert j["zero_gold_parsed_blocks"] == DOC["corpus"]["zero_gold"]["n"]
    assert j["shard_zero_slot_no_record"] + j["shard_zero_slot_joined_empty"] \
        == j["shard_zero_slot_rows"] == j["builder_n_no_deps_in_shard_summary"] == 60_746

    # The join-miss carries the gap: 76.5% of missing-gold rows, and 7 of the 9 recorded
    # eval-draw findings, are rows the extractor was never asked about.
    assert j["missing_gold_rows_no_record"] == 9_946
    assert j["missing_gold_rows_no_record"] / DOC["corpus"]["n_missing_gold"] > 0.75
    assert j["eval_draw_findings_no_record"] == 7

    # Over the population S3 actually extracted, missing gold is 1.67% — the honest denominator.
    assert j["has_record_rows"] == 182_904
    assert 0.016 < j["has_record_missing_rate"] < 0.018

    # The three strata recombine into the committed totals exactly.
    assert (j["missing_gold_rows_no_record"] + j["missing_gold_rows_joined_zero"]
            == DOC["corpus"]["zero_gold"]["n_missing"])
    assert j["missing_gold_rows_has_gold"] == DOC["corpus"]["has_gold"]["n_missing"]


def test_the_eval_draws_own_missing_gold_is_recorded_by_name():
    """The defect ITSELF on the record — which targets, and which premises they were denied.

    A count says a class exists; only the names let a later reader check a proposed fix against the
    rows it claims to repair. These nine are `[S16]`'s pass@1 probe draw, so they are exactly the
    targets whose gold-control failures produced the 0.915 ceiling.
    """
    rows = DOC["eval_draw_findings"]
    assert len(rows) == DOC["eval_draw"]["n_missing_gold"] == 9
    assert all(r["missing"] and r["n_missing"] >= 1 for r in rows)
    assert len({r["decl"] for r in rows}) == 9, "one row per target"
    by_decl = {r["decl"]: r for r in rows}
    # The two mechanisms, both present in the draw and distinguishable by `n_gold`.
    assert by_decl["CategoryTheory.InjectiveResolution.isoRightDerivedObj_inv_naturality"][
        "missing"] == ["CategoryTheory.Category.assoc", "CategoryTheory.Category.comp_id"], \
        "a HAS-gold row denied the category axioms — R7, the simp set the source never names"
    assert by_decl["AlgebraicGeometry.PresheafedSpace.instHasColimitsOfShape"]["n_gold"] == 0, \
        "a ZERO-gold row: no dep record at all, so BASE is empty and every cited name is missing"


def test_unpointed_gold_slots_are_a_measured_population_not_a_footnote():
    """GAP-M4-002: 4,620 rows carry gold slots and ZERO pointer labels, and nothing counted them.

    `dep_occurrences` demotes case-labels and `name :=` bindings, drops `ambiguous` atoms, and
    `gold_labels` skips overlapping occurrences — each safe alone, and their union leaves 4.60% of
    gold slots (19,748 of 429,538) pointed at by nothing, over rows `_strata` still calls
    `has_gold`. The pointer head has no signal on those slots, which sits directly under
    `ptr_frac_gold ≈ 0.6%` and under `[S17]`'s stratified read. Separately: 13,801 slots sit AT
    the Lp truncation cap (an upper bound on truncation — exactly-full types land here too;
    the builder's own `n_premise_truncated` reads 13,481). Pinned so the numbers survive the
    scratchpad; the repair (per-cause counters in the builder, and the `term_spans` pass that
    subsumes the demotions) rides GAP-M4-001's lane.
    """
    s = DOC["shard_labels"]
    assert s["gold_slots"] == 429_538
    assert s["unpointed_slots"] == 19_748 and s["rows_with_slots_but_no_pointer"] == 4_620
    assert abs(s["unpointed_slots"] / s["gold_slots"] - s["unpointed_frac"]) < 1e-6
    assert s["builder_n_premise_truncated"] <= s["slots_at_lp_cap"], (
        "the at-cap count is the UPPER bound; the builder's truncation counter cannot exceed it")
