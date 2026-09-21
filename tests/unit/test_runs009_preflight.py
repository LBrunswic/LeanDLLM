"""GAP-RUNS-009's Phase 1 pre-flight, run as option (d) — and the third mechanism it found.

The rule pre-registered in `reports/gaps/S17.json` says: draw a seeded 200-target gold-oracle
fixture over the elaborator population, on node1, score it against `[S3].gold_oracle_min = 1.0`, and
below 1.000 the pass is refused and the choice returns to the maintainer. What fired on 2026-08-07
was a 67-target LAPTOP probe deliberately stratified ~50/50 on the risk class against its natural
27.24%. This is the pre-registered measurement, taken for the first time.

NOTHING HERE IS A GATE. `[S3].gold_oracle_min` is a real threshold and this pass scores against it,
but the producer of `[S3]`'s gated row is `s3-measure` over `tests/fixtures/gold_oracle.jsonl` — a
different draw, untouched by any of this. These tests pin an ANALYSIS so that its numbers survive the
scratchpad; the rule's verdict is the maintainer's and no ledger entry moves here.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIX = REPO / "tests" / "fixtures"
DOC = json.loads((FIX / "runs009_preflight.json").read_text(encoding="utf-8"))
A, B = DOC["path_a_replication"], DOC["path_b_preregistered"]


def test_the_draw_is_an_input_and_not_a_by_product():
    """The S15 lesson, applied. A moving draw voids every test keyed to declaration names.

    Regenerating the gold fixture after an atom-rule repair once produced 200 declarations sharing
    ZERO rows with the committed set, and the repair was invisible because the fixture moved with the
    code it was regressing. So both draws are committed name lists consumed through
    `gold-fixtures --names-from`, and `tools/corpus/runs009_draw.py --verify` re-derives Path B's.
    """
    names = FIX / "runs009_preflight200_names.jsonl"
    rows = [json.loads(l) for l in names.read_text(encoding="utf-8").splitlines() if l]
    assert len(rows) == 200, "the pre-registered draw is 200 names"
    assert all(set(r) == {"file", "full_name"} for r in rows), "same two keys as the 67-name draw"
    assert len({r["full_name"] for r in rows}) == 200, "no duplicated declaration"
    # RELATIVE paths, matching the 67-name fixture. `records.jsonl` carries absolute ones and
    # `build_gold_named` does `Path(root) / rel`, which accepts an absolute `rel` silently — so an
    # absolute path works on this host and pins the fixture to this host's filesystem.
    assert all(r["file"].startswith("Mathlib/") for r in rows), "portable, not host-absolute"
    sibling = [json.loads(l) for l
               in (FIX / "runs009_preflight_names.jsonl").read_text().splitlines() if l]
    assert all(r["file"].startswith("Mathlib/") for r in sibling), "same convention as the 67"
    assert DOC["path_b_population"] == 14_025, (
        "the join-miss population must match GAP-RUNS-009's own figure; a different number means "
        "the enumeration predicate drifted from the one the gap measured")


def test_the_regime_is_mathlib_only_and_was_checked_before_scoring():
    """The comparability control, and it is the one that would silently void the whole run.

    `config/hosts/node1-v3.toml` retired at `1113108`, so `cfg.lean.premise_prefixes` is now the
    union over 79 sources. Had the gold-oracle path read it, this measurement would score against a
    79-prefix ambient while the 2026-08-07 probe scored against mathlib-only, and the two would not
    be comparable. It does not: only `cmd_resolve_deps` passes the config boundary.
    """
    assert DOC["_regime"]["premise_prefixes"] == ["Mathlib."]
    assert DOC["_regime"]["ambient_digest"] == "0d7206a64be4000c"
    assert DOC["host"] == "node1"


def test_path_a_reproduces_the_2026_08_07_refusal_exactly():
    """The control that kills the harness-drift hypothesis.

    Same draw, same rule, nine-plus resolver commits later and on a different host. If this had
    moved, the refusal would have been an artifact of the code or the laptop rather than a fact about
    the corpus, and option (d) would have been the whole answer.
    """
    assert A["n_scored"] == 67 and A["n_failed"] == 2
    assert round(A["rate"], 4) == 0.9701
    assert round(A["deps"]["mean"], 3) == 1.716 and A["deps"]["zero"] == 14
    assert A["deps"]["over_k_max_64"] == 0
    decls = {f["decl"] for f in A["failures"]}
    assert decls == {
        "CompletelyPositiveMap.instCompletelyPositiveMapClass",
        "CategoryTheory.Functor.IsCoverDense.full_sheafPushforwardContinuous",
    }, "the same two failures the ledger names"


def test_path_b_refuses_at_the_natural_rate():
    """The pre-registered measurement, taken for the first time. It refuses."""
    assert B["n_scored"] == 193 and B["n_failed"] == 7
    assert DOC["path_b_requested"] == 200 and DOC["path_b_extracted"] == 193
    assert round(B["rate"], 4) == 0.9637
    assert B["rate"] < 1.0, "below `[S3].gold_oracle_min`; the pre-registered rule refuses"
    assert set(B["by_status"]) == {"ok", "inadmissible"}, (
        "every failure is an ADMISSIBILITY verdict, not an elaboration error — the gold proof is "
        "correct and the harness rejects it against its own BASE")


def test_flipping_field_head_rule_would_not_reach_one_and_that_is_the_finding():
    """Option (c) is insufficient alone, and `doc/deps-v4-escalation.md` §9 predicted otherwise.

    The 2026-08-07 probe's two failures were BOTH the `where`-field-head shape, so GAP-M1-006 looked
    like the entire shortfall. At the natural rate over a larger draw it is a minority: 4 of 7. The
    arithmetic below is what makes the escalation's recommendation wrong on its own terms.
    """
    fh = [f for f in B["failures"] if f["field_head_shape"]]
    assert len(fh) == 4, "GAP-M1-006's shape accounts for 4 of the 7"
    would_be = (B["n_scored"] - B["n_failed"] + len(fh)) / B["n_scored"]
    assert round(would_be, 4) == 0.9845
    assert would_be < 1.0, (
        "flipping FIELD_HEAD_RULE clears the field-head failures and still does not reach the bar")


def test_a_third_mechanism_exists_and_no_gap_entry_names_it():
    """Leading-dot proofs: `.of_le ENat.LEInfty.out` resolving to `ContDiff.of_le`.

    Dot notation resolves against the EXPECTED TYPE, so the written atom is `.of_le` and the constant
    the verifier charges is `ContDiff.of_le` — which is not in `BASE` and is not a field label, so
    neither GAP-M1-006's repair nor its wide form touches it. It is S3's "a dotted declaration NAME
    opens its own namespace" lesson one level along, and it is owed its own gap id rather than being
    folded into GAP-M1-006.
    """
    dots = [f for f in B["failures"] if f["leading_dot"]]
    assert len(dots) == 2
    assert all(f["proof_head"].lstrip().startswith(".") for f in dots)
    assert all(not f["field_head_shape"] for f in dots), "distinct from the field-head shape"
    other = [f for f in B["failures"] if not f["field_head_shape"] and not f["leading_dot"]]
    assert len(other) == 1, "and one genuine outside-BASE citation"
    assert len(dots) + len(other) + 4 == B["n_failed"], "the three mechanisms partition the seven"


def test_the_k_max_exposure_of_the_repair_is_measured_at_zero():
    """Refutes an upper bound this project's own escalation carried.

    `doc/deps-v4-escalation.md` §6 estimated 7.2% of the repaired rows would exceed `K_MAX = 64`,
    from `usedConstants` — a set far larger than the source-level deps the resolver emits. Measured
    on both draws: none. So the repair does not touch the geometry, and one of the reasons to prefer
    dropping the rows instead is gone.
    """
    for run in (A, B):
        assert run["deps"]["over_k_max_64"] == 0
        assert run["deps"]["max"] < 64
    assert B["deps"]["mean"] < 3.0
