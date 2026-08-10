"""What the pass@256 proofs are made of — every stated figure recomputed from the stored counts.

THE ONE NUMBER THIS FILE EXISTS TO PROTECT is the ambient cross-tab. `doc/pass256-audit.md` §3 says
the arm solves targets no constant tactic reaches, and that is the only claim in the audit that
could be read as a capability result. It rests on a set difference against GAP-M7-007's
`reachable_decls`, and a set difference is exactly the kind of arithmetic that is right until
someone edits one side of it.

WHY THE SCREEN'S OWN BUCKETS ARE ALSO PINNED. The screen wrote its buckets with `errors: []` because
it is Lean-free, so P4 and P6 could not fire there and P7 could not either. Re-classifying with the
verdicts joined back on moves ~4,400 candidates out of P8 on each arm. Both columns are committed so
the correction is visible rather than silent, and the tests below check that the re-classification
only ever moves mass INTO named buckets — a rebucketing that moved mass into P8 would mean the join
lost information rather than adding it.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIX = json.loads(
    (REPO / "tests" / "fixtures" / "scmd_proof_anatomy.json").read_text(encoding="utf-8"))
P256 = json.loads(
    (REPO / "tests" / "fixtures" / "scmd_passk256.json").read_text(encoding="utf-8"))
P64 = json.loads((REPO / "tests" / "fixtures" / "scmd_passk64.json").read_text(encoding="utf-8"))
GATES = (REPO / "config" / "gates.toml").read_text(encoding="utf-8")

VARIANTS = ("baseline", "C1_quota_over_eligible")


def test_the_anatomy_and_the_passk_result_describe_the_same_run():
    """Two fixtures over the same shards. If `solved` disagrees, one of them is about something else."""
    for v in VARIANTS:
        r = FIX["variants"][v]
        assert r["n_candidates"] == P256["pass_at_k"][v]["n_candidates"]
        assert r["n_solved"] == P256["pass_at_k"][v]["solved"]
        assert r["n_targets"] == P256["n_targets"] == 200
        assert r["n_missing_verdict"] == 0, (
            f"{v}: {r['n_missing_verdict']} candidates had no verdict; every rate below would be "
            "computed over a population the verifier never saw")


def test_the_ambient_crosstab_partitions_the_solved_targets():
    """reachable + hard must be exactly the solved set, or the set difference lost or gained rows."""
    for v in VARIANTS:
        a = FIX["variants"][v]["ambient_crosstab"]
        assert a["solved_reachable"] + a["solved_hard"] == FIX["variants"][v]["n_solved"]
        assert len(a["hard_targets"]) == a["solved_hard"]
        assert len(a["hard_examples"]) == a["solved_hard"]
        assert a["solved_reachable"] <= a["n_reachable_targets"]
    assert FIX["variants"]["baseline"]["ambient_crosstab"]["n_reachable_targets"] == \
        FIX["variants"]["C1_quota_over_eligible"]["ambient_crosstab"]["n_reachable_targets"], \
        "one floor, one definition — both arms are scored against the same reachable set"


def test_the_floor_the_crosstab_uses_is_the_committed_one():
    """GAP-M7-007's 53 and 45, not a number recomputed here."""
    assert FIX["ambient"]["best_of_battery"] == P64["ambient_floor_same_targets"]["battery_best_of"]
    assert FIX["ambient"]["by_aesop"] == P64["ambient_floor_same_targets"]["by_aesop"]
    assert FIX["ambient"]["n_reachable"] == FIX["ambient"]["best_of_battery"]


def test_the_hard_targets_of_the_weaker_arm_are_a_subset_of_the_stronger():
    """Not required by anything — but if it ever breaks, the two arms solve disjoint hard problems,
    which is a much more interesting result than the audit currently claims and must not pass
    unnoticed."""
    base = set(FIX["variants"]["baseline"]["ambient_crosstab"]["hard_targets"])
    c1 = set(FIX["variants"]["C1_quota_over_eligible"]["ambient_crosstab"]["hard_targets"])
    assert base <= c1, f"baseline solves hard targets C1 does not: {sorted(base - c1)}"


def test_every_hard_example_carries_the_evidence_for_its_own_claim():
    """A hard target is the audit's capability claim. Each one ships its proof and its gold."""
    for v in VARIANTS:
        for e in FIX["variants"][v]["ambient_crosstab"]["hard_examples"]:
            assert e["n_success"] >= 1
            assert e["n_success"] <= e["n_draws"]
            assert e["modal_n"] <= e["n_success"]
            assert e["modal_proof"].strip(), f"{v}/{e['decl']}: an empty accepted proof"
            assert e["gold_proof"].strip()
            assert 1 <= e["distinct_accepted"] <= e["n_success"]


def test_re_classification_only_moves_mass_out_of_the_residual():
    """P8 means 'no mechanism named'. Joining Lean's errors on may only ever name more of them."""
    for v in VARIANTS:
        b = FIX["variants"][v]["buckets"]
        before, after = b["as_the_screen_published"], b["rebucketed_with_lean_errors"]
        assert sum(before.values()) == sum(after.values()) == FIX["variants"][v]["n_candidates"]
        assert after["P8"] < before["P8"], f"{v}: re-classification did not name anything new"
        for lean_only in ("P4", "P6", "P7"):
            assert before.get(lean_only, 0) == 0, (
                f"{v}: the Lean-free screen reported {lean_only}, which it cannot compute")
            assert after.get(lean_only, 0) > 0, (
                f"{v}: {lean_only} is still empty after the join — the errors did not arrive")


def test_the_three_parse_definitions_are_ordered_as_their_strictness_requires():
    """broad ⊇ strict-any ⊇ strict-first, by construction. A violation means one is miscomputed."""
    for v in VARIANTS:
        d = FIX["variants"][v]["errors"]["parse_failure_definitions"]
        assert d["broad_any"] >= d["strict_any"] >= d["strict_first"] > 0
        assert d["broad_any"] <= FIX["variants"][v]["errors"]["n_with_errors"]


def test_the_confidence_schedule_moves_failures_from_syntax_to_mathematics():
    """§3's headline. C1 must cut parse failures and must NOT cut the total — it redistributes."""
    b = FIX["variants"]["baseline"]["errors"]
    c = FIX["variants"]["C1_quota_over_eligible"]["errors"]
    assert c["parse_failure_definitions"]["strict_any"] < \
        b["parse_failure_definitions"]["strict_any"] / 2, \
        "C1 is claimed to more than halve Lean parse errors"
    # the total failure count is near-identical; what changes is its composition
    assert abs(c["n_with_errors"] - b["n_with_errors"]) / b["n_with_errors"] < 0.01
    assert c["families"].get("type-mismatch", 0) > b["families"].get("type-mismatch", 0)


def test_the_pointer_and_the_cited_base_name_are_the_same_event_on_verified_proofs():
    """Reported by `structural_row` as different quantities. On this data the 2x2 is diagonal, and
    that is a finding — every BASE name in an accepted proof was put there by a pointer."""
    for v in VARIANTS:
        x = FIX["variants"][v]["sophistication"]["pointer"]["n_ptr_by_cites_base_2x2"]
        assert x["n_ptr=True_cites=False"] == 0
        assert x["n_ptr=False_cites=True"] == 0
        assert x["n_ptr=True_cites=True"] > 0


def test_the_sophistication_split_is_the_one_the_audit_quotes():
    """Trivial on the reachable targets, not trivial on the hard ones. Both directions asserted."""
    for v in VARIANTS:
        a = FIX["variants"][v]["ambient_crosstab"]
        assert a["one_tactic_frac_on_reachable"] > a["one_tactic_frac_on_hard"], (
            f"{v}: accepted proofs on hard targets are not less trivial than on reachable ones")
        assert a["cites_base_frac_on_hard"] > a["cites_base_frac_on_reachable"], (
            f"{v}: hard targets do not cite BASE more — C1's regime is not being exercised there")
        assert a["median_len_on_hard"] > a["median_len_on_reachable"]


def test_the_draw_index_shows_no_drift_so_pass_at_k_may_assume_exchangeability():
    """pass@k's estimator treats draws as iid given the target. A trend would break it."""
    for v in VARIANTS:
        rate = FIX["variants"][v]["patterns"]["draw_bins_of_32"]["rate"]
        vals = [rate[k] for k in sorted(rate, key=int)]
        assert len(vals) == 8
        spread = (max(vals) - min(vals)) / statistics_mean(vals)
        assert spread < 0.10, (
            f"{v}: pass@1 varies {spread:.1%} across draw bins {vals}; the iid assumption behind "
            "pass@k is reading a trend")


def statistics_mean(xs: list[float]) -> float:
    return sum(xs) / len(xs)


def test_the_splice_rate_rises_with_gold_length_on_both_arms():
    """R8, length-driven diffusion instability, at 256x the n = 4 sample it was first seen in."""
    for v in VARIANTS:
        q = FIX["variants"][v]["patterns"]["splice_by_gold_length_quintile"]
        fr = [q[k]["splice_frac"] for k in sorted(q, key=int)]
        assert len(fr) == 5
        assert fr == sorted(fr), f"{v}: splice rate is not monotone in gold length: {fr}"
        assert fr[-1] > 3 * fr[0], f"{v}: the top quintile is not materially worse: {fr}"
    # and the schedule change reduces it at every quintile without removing the shape
    qb = FIX["variants"]["baseline"]["patterns"]["splice_by_gold_length_quintile"]
    qc = FIX["variants"]["C1_quota_over_eligible"]["patterns"]["splice_by_gold_length_quintile"]
    for k in qb:
        assert qc[k]["splice_frac"] < qb[k]["splice_frac"]


def test_this_analysis_keys_no_gate():
    assert "NOT A GATED MEASUREMENT" in FIX["_doc"]
    for v in VARIANTS:
        if v != "baseline":
            assert v not in GATES
