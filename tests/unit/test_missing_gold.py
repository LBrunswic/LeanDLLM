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
    """13,855 distinct names but a very short head, and the head names its own causes.

    **27.6% of the missing citations are not THEOREMS at all** — `Set`, `CategoryTheory.IsIso`,
    `asIso`, `inv`, `forget₂`. `NameUniverse.theorems` exists precisely to separate type vocabulary
    from facts ("§7 decides at S6 whether they consume a premise slot"), S3's dep extraction applies
    that filter, and stage-1 admissibility does NOT. That part is a rule mismatch between the
    extractor and the verifier — a harness defect with a cheap fix, and it must not be reported as
    corpus insufficiency.

    The remaining 72.4% are real facts, headed by the CATEGORY AXIOMS: `Category.assoc` 310,
    `comp_id` 224, `id_comp` 162. Those fire through `simp` in almost every category-theory proof,
    which is R7 measured end to end — `references/lean/` records that a `simp` proof naming zero
    premises consumes 16 constants.

    `symm` (71) and `trans` (50) are a third, smaller mechanism and a KNOWN one: `admissibility`'s
    own docstring records the tactic-head atom leak and its `is_tactic_head` deferral, so these are
    that fix not reaching every position.
    """
    n = DOC["names"]
    assert n["distinct"] == 13_855 and n["citations"] == 28_002
    assert n["non_theorem_citations"] == 7_742
    frac = n["non_theorem_citations"] / n["citations"]
    assert 0.27 < frac < 0.28, f"non-theorem share moved to {frac:.3f}; re-read the decomposition"

    top = {r["name"]: r for r in n["top50"]}
    for axiom in ("CategoryTheory.Category.assoc", "CategoryTheory.Category.comp_id",
                  "CategoryTheory.Category.id_comp"):
        assert top[axiom]["is_theorem"] is True, f"{axiom} is a fact, not type vocabulary"
    for vocab in ("Set", "CategoryTheory.IsIso", "CategoryTheory.asIso"):
        assert top[vocab]["is_theorem"] is False, (
            f"{vocab} is type vocabulary; counting it as missing gold is the extractor and the "
            "verifier disagreeing, not the corpus being insufficient")

    # More than half the affected rows are missing exactly ONE name, which is what says the defect
    # is a thin systematic edge rather than whole dep sets going astray.
    assert n["rows_missing_exactly_one"] / DOC["corpus"]["n_missing_gold"] > 0.5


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
