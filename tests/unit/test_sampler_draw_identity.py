"""GAP-RUNS-013 — is draw *d* the same draw in two runs? Measured: mostly not.

WHY THIS IS NOT A DUPLICATE OF THE RESUME PRE-FLIGHT. `tests/fixtures/sampler_screen_resume.json`
established that a run split 4+4 under `--resume` reproduces one fresh 8-draw run row-for-row, and
that is a real guarantee this file does not touch. It held `--variants` fixed at the same two names
on both sides. The p64/p256 pair varies exactly that axis — four variants against two, everything
else pinned — and the candidates stop matching.

WHY `ids_sha` AND NOT THE VERDICT. A verdict comparison cannot tell "the same candidate" from "two
different candidates that both fail", and at these rates most candidates fail. `ids_sha` is the
digest of the token ids the sampler actually produced, so agreement there is agreement about the
draw. The verdict-flag count is reported beside it precisely so the weaker statistic cannot be
mistaken for the stronger one.

WHAT THIS DOES NOT CLAIM. The mechanism. Two explanations fit and one run separates them; the
fixture names it rather than asserting a cause it did not measure.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIX = json.loads(
    (REPO / "tests" / "fixtures" / "sampler_draw_identity.json").read_text(encoding="utf-8"))
RESUME = json.loads(
    (REPO / "tests" / "fixtures" / "sampler_screen_resume.json").read_text(encoding="utf-8"))


def test_the_two_runs_differ_in_exactly_one_pinned_input():
    """A reproducibility claim is only readable if everything else was held."""
    a, b = FIX["scope"]["run_a"], FIX["scope"]["run_b"]
    assert a["variants_passed"] != b["variants_passed"]
    assert set(b["variants_passed"]) < set(a["variants_passed"]), (
        "run B's variants must be a subset of run A's, or the comparison has no common keys")
    both = FIX["scope"]["both"]
    assert both["seed"] == 0 and both["per_draw_seed"] is True
    assert "--variants" in FIX["scope"]["the_one_axis_that_differs"]


def test_the_identical_fraction_is_re_derivable_from_its_own_counts():
    for name, row in FIX["variants"].items():
        assert row["n_identical"] <= row["n_common"], name
        assert abs(row["n_identical"] / row["n_common"] - row["identical_frac"]) < 1e-6, name


def test_the_draws_do_not_reproduce_and_that_is_the_finding():
    """If this ever passes trivially — everything identical — the gap is closed, not confirmed."""
    for name, row in FIX["variants"].items():
        assert row["identical_frac"] < 0.5, (
            f"{name}: {row['identical_frac']} of candidates are bitwise identical across the two "
            "runs. If this rises above a half, re-read GAP-RUNS-013 rather than editing this bound")
    assert FIX["variants"]["baseline"]["n_common"] == 12800
    assert FIX["max_draw"] == 64, "the comparison is over the shorter run's draw range"


def test_the_verdict_comparison_is_labelled_weaker_than_the_candidate_one():
    """Because 933 of 25,600 disagreeing flags understates a 78-88% candidate disagreement."""
    vf = FIX["verdict_flags"]
    assert vf["n_disagree"] < vf["n_common"]
    assert "weaker" in vf["note"]
    assert "ids_sha" in FIX["compared_on"]
    # the weaker statistic must not be the one a reader lands on first
    disagree_frac = vf["n_disagree"] / vf["n_common"]
    worst_candidate_disagree = max(1 - r["identical_frac"] for r in FIX["variants"].values())
    assert disagree_frac < worst_candidate_disagree, (
        "the verdict flags agree far more often than the candidates do, which is exactly why they "
        "cannot stand in for them")


def test_the_within_run_resume_guarantee_is_named_as_surviving():
    """WR-20's shape applied to a defect report: do not let a new finding swallow an old result."""
    assert RESUME["resume_equivalence"]["rows_identical"] is True
    assert "not refuted" in FIX["what_is_not_refuted"].lower() or \
        "does not extend" in FIX["what_is_not_refuted"]
    assert "sampler_screen_resume.json" in FIX["what_is_not_refuted"]


def test_the_mechanism_is_declared_unestablished_and_the_settling_run_is_named():
    assert "NOT ESTABLISHED" in FIX["mechanism"]
    assert "fresh directory" in FIX["mechanism"] or "fresh" in FIX["mechanism"]


def test_this_measurement_keys_no_gate():
    assert "NOT A GATED MEASUREMENT" in FIX["_doc"]
