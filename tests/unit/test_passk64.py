"""The first pass@k for k>1 this project has ever produced — and what it says about its own screen.

WHY THERE WAS NONE. `PROBE` pins `ks = (1,)` and `cmd_s16_pass1` substitutes it verbatim, so every
committed payload carries `pass_at_1` and nothing else. `FULL` declares `(1, 8, 32)` at `n = 64` and
has no producer, because R4 has never run. The per-target counts were always there; only the
estimator call was missing. `tools/measure/score_passk.py` supplies it.

WHAT THE RUN WAS. 200 pinned targets x 64 draws x 4 sampler variants = 51,200 candidates, every one
verified in its target's true prefix environment. Sampling on node1 alone (GAP-M7-008: the same
checkpoint flips 11 of 200 targets across machines, so a comparison must be same-host); verification
sharded BY TARGET across both hosts, which is licensed by cross-host Lean determinism and by nothing
else — hence the control below.

THE TWO FINDINGS THIS FILE EXISTS TO PIN, both of which cut against what the campaign expected.

1. REMOVING THE SPLICE DOES NOT BUY pass@1. A1 takes `splice_frac` 0.2362 -> 0.0134 and its pass@1 is
   0.10000 against the baseline's 0.10211 — flat, and BELOW baseline at every k>1 it was measured at.
   The campaign was founded on 194 of 800 spliced draws of which 0 succeeded, read as recoverable
   mass. It is not recoverable: repairing the splice converts those draws into other failures rather
   than into proofs. `doc/pass1-audit.md` H2 saw the same thing at 1/800 and this is that result at
   16x the draws, which is why it is pinned rather than re-argued.

2. THE PRE-REGISTERED `distinct_frac` FLOOR DISQUALIFIES THE ONLY VARIANT THAT WORKS. C1 is the best
   arm on the objective at every k (pass@1 0.14125 vs 0.10211; 50 targets ever solved vs 38) and the
   margin GROWS with k. It is also at 0.718x baseline diversity against a floor of 0.90, so the
   protocol shortlists nothing. THAT IS RECORDED, NOT REPAIRED. `[S8b]`'s `lp_ladder` is the house
   precedent: the value of pre-registering a rule is that you take what it gives, and WR-20 refuses
   an analysis definition rewritten after seeing which way it falls. The floor stays 0.90 here and
   any amendment is the maintainer's, made in its own commit, with this file as the evidence.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIX = json.loads((REPO / "tests" / "fixtures" / "scmd_passk64.json").read_text(encoding="utf-8"))
PREREG = json.loads(
    (REPO / "tests" / "fixtures" / "sampler_screen_prereg.json").read_text(encoding="utf-8"))
GATES = (REPO / "config" / "gates.toml").read_text(encoding="utf-8")


def test_the_estimator_refuses_n_le_k_so_every_reported_k_is_strictly_below_the_draw_count():
    """Codex's unbiased form needs n > k. A row at k = n would be the naive form wearing a name."""
    n = FIX["draws"]
    for variant, row in FIX["pass_at_k"].items():
        for k, v in row["pass_at"].items():
            assert int(k) < n, f"{variant}: k={k} is not strictly below n={n}"
            assert v is not None, f"{variant}: k={k} came back null, so the estimator refused it"


def test_pass_at_k_is_monotone_in_k_for_every_variant():
    """A non-monotone pass@k is arithmetically impossible and so is a live check on the join."""
    for variant, row in FIX["pass_at_k"].items():
        ks = sorted(int(k) for k in row["pass_at"])
        vals = [row["pass_at"][str(k)] for k in ks]
        assert vals == sorted(vals), f"{variant}: pass@k decreases with k — {dict(zip(ks, vals))}"
        assert row["pass_at_n_naive"] >= vals[-1]


def test_repairing_the_splice_does_not_raise_pass_at_1():
    """FINDING 1. The campaign's founding hypothesis, measured and not supported.

    Stated as an inequality on the fixture rather than as a sentence in a document, because the
    number that would refute it is exactly the number a later reader would want to check.
    """
    a1, base = FIX["pass_at_k"]["A1_greedy_on_pad_draw"], FIX["pass_at_k"]["baseline"]
    assert FIX["structural"]["A1_greedy_on_pad_draw"]["splice_frac"] < 0.02, (
        "A1 no longer removes the splice, so this test is measuring something else")
    assert FIX["structural"]["baseline"]["splice_frac"] > 0.20
    assert a1["pass_at"]["1"] <= base["pass_at"]["1"] + 0.005, (
        "A1 now beats baseline on pass@1 — the finding has reversed and the docs must follow")
    assert a1["solved"] <= base["solved"]


def test_the_best_variant_on_the_objective_is_the_one_the_screen_disqualified():
    """FINDING 2. Both halves asserted together, because either alone would mislead.

    Recording the tension is the point. A test that asserted only "C1 wins" would read as an
    adoption; one that asserted only "C1 is disqualified" would bury the measurement.
    """
    c1, base = FIX["pass_at_k"]["C1_quota_over_eligible"], FIX["pass_at_k"]["baseline"]
    for k in ("1", "2", "4", "8", "16", "32"):
        assert c1["pass_at"][k] > base["pass_at"][k], f"C1 no longer leads at k={k}"
    assert c1["solved"] > base["solved"]
    # ... and the margin widens rather than collapsing, which is what the diversity floor guarded against
    assert (c1["pass_at"]["32"] - base["pass_at"]["32"]) > (c1["pass_at"]["1"] - base["pass_at"]["1"])
    # ... and yet
    assert FIX["structural"]["C1_quota_over_eligible"]["promotion"]["shortlisted"] is False
    assert FIX["structural"]["C1_quota_over_eligible"]["promotion"]["clears_distinct"] is False


def test_the_floor_was_amended_and_the_original_verdict_survives_the_amendment():
    """This test used to assert the floor was still 0.90, and it fired when the floor moved.

    That was the point of it, so it is RESTATED rather than deleted. What it guards now is the thing
    that actually matters once an amendment is a decision the maintainer has taken: that the
    amendment is legible as one. The original value stays readable, the post-hoc flag is set rather
    than implied, the amendment carries a date, and the floor names a degenerate variant it must
    keep rejecting. A silent edit of `0.9` to `0.7` would pass a test that only read the new number.

    `dead_frac_max_ratio_to_baseline` is asserted UNCHANGED at 0.5 in the same test, because an
    amendment that quietly relaxed the other criterion at the same time is exactly what "the
    amendment frees one variant, not the table" would stop being true of.
    """
    s1 = PREREG["stage1_promotion"]
    assert s1["distinct_frac_min_ratio_original"] == 0.9, "the original floor is no longer readable"
    assert s1["distinct_frac_min_ratio_to_baseline"] == 0.70
    assert s1["distinct_frac_amendment_is_post_hoc"] is True
    assert s1["distinct_frac_amended_at"]
    assert s1["distinct_frac_anchor_must_fail"] == "B_anchor_topk1"
    assert s1["dead_frac_max_ratio_to_baseline"] == 0.5, "the OTHER criterion moved too"
    amd = PREREG["_amendment_2026_08_09_stage1"]
    assert amd["original_verdict_preserved"]["shortlist"] == "EMPTY"
    assert "post-hoc" in amd["when"].lower()
    # exactly one of the three rationale clauses may claim to be the load-bearing one
    load_bearing = [c for c in amd["rationale"] if "DOING THE WORK" in c]
    assert len(load_bearing) == 1, "the amendment must name which clause is post-hoc"


def test_the_amended_floor_promotes_a_family_and_the_shortlist_is_re_derived_not_asserted():
    """The correction to what the amendment does, pinned so it cannot drift back to the wrong claim.

    When the amendment landed, its commit message said it "frees one variant, not the table". It
    frees ALL FOUR of family C, and the pre-registered cap K = 3 then cuts C3b. That matters for two
    reasons: the amendment is more defensible than the original claim (it promotes a coherent family
    on a shared mechanism, not one favoured variant), and it is more demanding (Stage 2 runs the
    shortlist, so C2 and C3a are instructed rather than optional).

    Every number here is recomputed from `scmd_sampler_screen.json` in the same assertion that reads
    it, so the fixture cannot record a shortlist its own measurements do not produce.
    """
    screen = json.loads(
        (REPO / "tests" / "fixtures" / "scmd_sampler_screen.json").read_text(encoding="utf-8"))
    s1, base = PREREG["stage1_promotion"], screen["variants"]["baseline"]
    eligible = {k for k, v in PREREG["variants"].items() if v.get("shortlist_eligible")}
    clear = []
    for name, row in screen["variants"].items():
        if name == "baseline" or name not in eligible:
            continue
        dr = row["dead_frac"] / base["dead_frac"]
        xr = row["distinct_frac"] / base["distinct_frac"]
        if dr <= s1["dead_frac_max_ratio_to_baseline"] and xr >= s1["distinct_frac_min_ratio_to_baseline"]:
            clear.append((dr, -xr, name))
    clear.sort()
    got = [n for _, _, n in clear][:s1["shortlist_cap_k"]]

    rec = PREREG["_amendment_2026_08_09_stage1"]["consequence_re_derived_from_the_committed_screen"]
    assert rec["shortlist"] == got, f"the fixture records {rec['shortlist']}, the screen gives {got}"
    assert len(clear) == rec["n_clearing_both_criteria"] == 4, "it is a family, not a variant"
    assert rec["cut_by_the_cap"] == ["C3b_conf_thresh_90"]
    assert all(n.startswith("C") for n in got), "the amendment promoted something outside family C"
    assert rec["under_the_original_floor"]["n_clearing_both"] == 0


def test_the_degenerate_anchor_is_rejected_by_both_criteria_and_not_only_by_the_floor():
    """The floor's negative control, and it is stronger than the amendment needed it to be.

    `B_anchor_topk1` is greedy decoding wearing a variant name: it scores well on the splice and is
    worthless. It fails `distinct_frac` at 0.143x against the amended 0.70 — a 4.9x margin — AND
    fails `dead_frac` at 0.694x against 0.5. A floor that stopped rejecting it would be a broken
    floor, and `dead_frac` would still catch it, which is why the amendment cannot open that door.
    """
    screen = json.loads(
        (REPO / "tests" / "fixtures" / "scmd_sampler_screen.json").read_text(encoding="utf-8"))
    s1, base = PREREG["stage1_promotion"], screen["variants"]["baseline"]
    a = screen["variants"][s1["distinct_frac_anchor_must_fail"]]
    assert a["distinct_frac"] / base["distinct_frac"] < s1["distinct_frac_min_ratio_to_baseline"]
    assert a["dead_frac"] / base["dead_frac"] > s1["dead_frac_max_ratio_to_baseline"]


def test_the_amendment_did_not_rewrite_the_measurement_it_disagrees_with():
    """The screen's committed rows are the record of what the ORIGINAL rule returned.

    An amendment that also re-emitted the screen under the new floor would leave no artifact saying
    the shortlist was ever empty, and the paragraph claiming it was would be the only evidence.
    """
    screen = json.loads(
        (REPO / "tests" / "fixtures" / "scmd_sampler_screen.json").read_text(encoding="utf-8"))
    c1 = screen["variants"]["C1_quota_over_eligible"]["promotion"]
    assert c1["shortlisted"] is False
    assert c1["clears_distinct"] is False
    assert c1["clears_dead"] is True


def test_no_variant_reaches_the_ambient_floor_on_the_same_targets():
    """GAP-M7-007, disclosed first rather than last. 53/200 from 15 constant tactics, no model.

    The best arm here ever-solves 50 of 200 across SIXTY-FOUR draws. A reader who takes any row above
    as a capability claim has been misled, and this is the assertion that says so.
    """
    floor = FIX["ambient_floor_same_targets"]["battery_best_of"]
    for variant, row in FIX["pass_at_k"].items():
        assert row["solved"] <= floor, (
            f"{variant} ever-solves {row['solved']} of {FIX['n_targets']} against an ambient floor "
            f"of {floor} — that would be a real finding and this test must be rewritten, not deleted")


def test_sharding_verification_across_hosts_is_licensed_by_a_measurement_on_this_run():
    """The control that makes the two-host join admissible, and it is 81x the committed one.

    A partial failure produced it for free: the laptop's A1 job died at 81 of 100 targets, node1
    re-ran the whole shard, and 5,184 real sampled candidates were therefore verified twice on
    different machines. Sampled candidates are the strong test — the committed 64-candidate control
    and the ambient battery are well-formed Lean, while these carry unbalanced delimiters, spliced
    fragments and glued identifiers, which is where a parser difference would surface if there were
    one. Zero disagreements, including on the status STRING.
    """
    ch = FIX["cross_host_candidate_agreement_p64"]
    assert ch["n_compared"] >= 5000
    assert ch["laptop_verified"] == ch["node1_verified"]
    for field, n in ch["disagree"].items():
        assert n == 0, f"{n} of {ch['n_compared']} candidates disagree on {field} across hosts"


def test_the_join_found_no_verdict_conflicts():
    """Duplicates are expected; a DISAGREEMENT between two verdicts for one key is not."""
    assert FIX["verdict_conflicts"] == {}


def test_this_campaign_keys_no_gate():
    """`config/gates.toml` gets no diff across the campaign, and the fixture may not smuggle one.

    Checked on the campaign's own variant names rather than on every key of the fixture: the word
    "baseline" is ordinary gates.toml prose, so including it would make this assert nothing about
    this campaign while looking stricter.
    """
    for variant in FIX["pass_at_k"]:
        if variant == "baseline":
            continue
        assert variant not in GATES, f"{variant} reached config/gates.toml"
    assert "NOT A GATED MEASUREMENT" in FIX["_doc"]
