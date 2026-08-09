"""The sampler-mitigation screen's pre-registration, made auditable from a clone.

`tests/unit/test_r4_preregistration.py` does this for R4's three `r4_pass1_*` rules and found that
they were pre-registered **by timestamp and not by mechanism** (WR-71). This file is the same
discipline applied one level down, to an ANALYSIS protocol rather than to a threshold — because the
sampler campaign has thirteen variants, nine failure buckets, three definitions of "parse failure"
already in circulation, two arms and two strata, and that is more than enough freedom to manufacture
whichever conclusion is wanted after the fact.

WHAT IS PINNED HERE, and why each is worth a test rather than a paragraph.

**The prose and the data say the same thing.** `plan/P8-gate/sampler-screen.md` is what a human
reads and `tests/fixtures/sampler_screen_prereg.json` is what the campaign's tools read. A protocol
that exists twice can drift, and drift is indistinguishable from a quiet amendment — so every
variant key, every bucket id, the shortlist cap, the two promotion rules' constants and all three
stop rules are checked to occur in the prose. This is `test_reports_gap_prose.py`'s rule (a
paragraph that restates a measurement is checked against the measurement) applied to a plan.

**`config/gates.toml` is not touched.** `[S17]`'s rows are R4's and were declared on 2026-08-05; a
sampler investigation is not entitled to move them, nor to smuggle its own bounds in beside them.
The check is structural rather than a diff: no rule constant of this campaign may appear as a key in
`[S17.thresholds]`.

**The margin is a rule, not a number.** `non_inferiority_margin_value` is `null` and must stay
`null` until the three seed replicates exist. Freezing a margin after seeing the variants is the
move WR-20 refuses; freezing the RULE in advance and measuring the value is `[S8b]`'s `lp_ladder`
shape, which this project has used before and which is why `Lp` went to 80 without a judgement call.

**Every artifact this campaign produces post-dates the declaration.** The check runs over whichever
of the campaign's fixtures exist, so it is vacuous on the declaring commit and grows teeth as the
campaign lands. That is deliberate: a pre-registration whose enforcement arrives with the results is
not a pre-registration, and this is the cheap half of the mechanism WR-71 found missing.
"""

from __future__ import annotations

import json
import tomllib
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
PREREG = json.loads(
    (REPO / "tests" / "fixtures" / "sampler_screen_prereg.json").read_text(encoding="utf-8"))
DOC = (REPO / "plan" / "P8-gate" / "sampler-screen.md").read_text(encoding="utf-8")

#: The fixtures this campaign emits, in funnel order. Each is checked once it exists.
CAMPAIGN_FIXTURES = ("scmd_failure_taxonomy.json", "scmd_sampler_screen.json",
                     "pass1_seed_replication.json", "gold_path_reachability.json",
                     "scmd_sampler_stage2.json")


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def test_the_declaration_names_a_commit_that_exists_and_predates_every_campaign_fixture():
    """The timestamp half — vacuous today, load-bearing the moment a result lands.

    `test_r4_preregistration` could only assert this against a sqlite copy from another host. Here
    the artifacts are in the repo, so the ordering is checkable from a clone with no network and no
    store, which is the property WR-71 found R4's own pre-registration lacked.
    """
    declared = _ts(PREREG["declared_at"])
    assert len(PREREG["declared_git_sha"]) == 40
    for name in CAMPAIGN_FIXTURES:
        path = REPO / "tests" / "fixtures" / name
        if not path.exists():
            continue
        payload = json.loads(path.read_text(encoding="utf-8"))
        stamp = payload.get("measured_at") or payload.get("declared_at")
        assert stamp is not None, (
            f"{name} carries no `measured_at`. Every campaign fixture must date itself, or the "
            "pre-registration cannot be shown to precede it.")
        assert _ts(stamp) > declared, (
            f"{name} is dated {stamp}, at or before the protocol's {PREREG['declared_at']}. "
            "Either the fixture is misdated or the protocol was written after the result.")


def test_the_prose_and_the_data_name_the_same_variants_buckets_and_constants():
    """A protocol that exists twice can drift, and drift reads exactly like a quiet amendment."""
    for key in PREREG["variants"]:
        assert key in DOC, f"variant `{key}` is in the fixture and not in {PREREG['doc']}"
    for bucket in PREREG["buckets"]:
        assert bucket["id"] in DOC, f"bucket {bucket['id']} is in the fixture and not in the doc"
    for family in PREREG["families"]:
        assert f"**{family}**" in DOC, f"family {family} is in the fixture and not in the doc"
    # The constants a later reader would otherwise have to trust prose for.
    assert f"K = {PREREG['stage1_promotion']['shortlist_cap_k']}" in DOC
    assert str(PREREG["stage0_promotion"]["min_scmd_draws"]) in DOC
    assert str(PREREG["stage0_promotion"]["min_scmd_to_ar_ratio"]) in DOC
    for rule in PREREG["stop_rules"]:
        assert f"STOP RULE {rule['id']}" in DOC, f"stop rule {rule['id']} is not in the doc"


def test_every_bucket_a_family_claims_is_a_declared_bucket_and_the_list_is_ordered():
    """The decision list's ORDER is part of the pre-registration.

    Re-ordering mutually exclusive buckets re-allocates mass between them, so a taxonomy whose order
    can move after the counts exist is a taxonomy that can be tuned. The ids are also required to be
    dense from P0 — a gap would mean a bucket was dropped and the renumbering hidden.
    """
    ids = [b["id"] for b in PREREG["buckets"]]
    assert ids == [f"P{i}" for i in range(len(ids))], f"buckets are not dense and ordered: {ids}"
    assert PREREG["buckets_are_ordered_and_mutually_exclusive"] is True
    known = set(ids)
    for name, fam in PREREG["families"].items():
        unknown = set(fam["buckets"]) - known
        assert not unknown, f"family {name} claims undeclared buckets {sorted(unknown)}"


def test_the_anchor_is_ineligible_and_is_the_reason_distinct_frac_is_a_criterion():
    """`top_k = 1` is greedy: perfect on the splice, worthless as a prover.

    It rides in the table on purpose — a screen whose winning criterion can be maximised by a
    degenerate policy needs that policy present and visibly rejected, not absent and implicitly
    assumed away.
    """
    anchor = PREREG["variants"]["B_anchor_topk1"]
    assert anchor["shortlist_eligible"] is False
    assert "distinct_frac" in PREREG["screen_statistics"]
    assert PREREG["stage1_promotion"]["distinct_frac_min_ratio_to_baseline"] > 0.0
    eligible = [k for k, v in PREREG["variants"].items() if v["shortlist_eligible"]]
    assert len(eligible) > PREREG["stage1_promotion"]["shortlist_cap_k"], (
        "the shortlist cap does not bind — every eligible variant would be shortlisted, and a cap "
        "that cannot exclude anything is not a budget statement")


def test_the_non_inferiority_margin_is_a_rule_and_its_value_is_still_unmeasured():
    """WR-20, in the one place this campaign is most tempted to break it.

    The margin is measured from three baseline seed replicates, which do not exist yet. This test
    goes red the day someone types a number in without the replicates — and goes red the OTHER way
    once the replicates land and the value is filled, which forces this assertion to be replaced by
    one that checks the value against the fixture that measured it.
    """
    rule = PREREG["decision_rule"]
    assert rule["non_inferiority_margin_value"] is None, (
        "a margin value has been written into the pre-registration. If the seed replicates now "
        "exist, replace this assertion with one that re-derives M from "
        "tests/fixtures/pass1_seed_replication.json.")
    assert "seed replicate" in rule["non_inferiority_margin_rule"]
    assert not (REPO / "tests" / "fixtures" / "pass1_seed_replication.json").exists(), (
        "the seed replicates exist and M is still null — freeze it, in the commit that carries them")


def test_this_campaign_smuggles_no_bound_into_the_gate_block():
    """`config/gates.toml` gets no diff, checked structurally rather than by a diff.

    A diff-based check passes on any commit that does not touch the file, which is most of them. The
    property worth pinning is stronger: none of this campaign's constants may live in `[S17]`, so a
    later reader cannot mistake a screen threshold for a gate one, and the screen can never acquire
    the authority to move R4.
    """
    gates = tomllib.loads((REPO / "config" / "gates.toml").read_text(encoding="utf-8"))
    s17 = gates["S17"]["thresholds"]
    ours = (set(PREREG["stage0_promotion"]) | set(PREREG["stage1_promotion"])
            | set(PREREG["decision_rule"]))
    collide = ours & set(s17)
    assert not collide, f"the screen's constants {sorted(collide)} also key [S17.thresholds]"
    # The two rows this campaign DISCHARGES rather than adds. They are the gate's, already.
    assert s17["pass1_r10_reachability_report_only"] is True
    assert s17["sampler_pad_commit_both_directions_report_only"] is True


def test_the_things_this_design_cannot_resolve_are_written_down_before_it_runs():
    """A limitation disclosed after a null result reads as an excuse; disclosed before, it is a design.

    Family E is the specific one: a redraw at fixed verified-candidate budget changes pass@1's
    DENOMINATOR, so an E arm's pass@1 is not the same quantity as the baseline's. Pinning that here
    is what stops it becoming a headline later.
    """
    cannot = " ".join(PREREG["cannot_resolve"])
    assert "denominator" in cannot, "family E's denominator problem is not disclosed"
    assert "capability" in cannot
    assert PREREG["gold_path_standing"]["promotion_authority"] == "none"
    assert len(PREREG["gold_path_standing"]["reasons"]) >= 4
    must = " ".join(PREREG["mandatory_disclosures"])
    assert "ambient floor" in must and "arm gap is not closed" in must


def test_the_matched_pair_rule_survives_and_names_its_own_exception():
    """Both arms or neither — and the one family that cannot honour it says so in advance.

    `_quota` is diffusion-only, so a family-C adoption tunes one decoder and not the other. That is
    not disqualifying, but it is only honest if it was named before C could win.
    """
    mp = PREREG["matched_pair"]
    assert "both arms or neither" in mp["rule"]
    assert "tuning asymmetry" in mp["family_c_exception"].lower()
    assert "bitwise identical" in mp["ar_cost_lever"], (
        "the AR cost lever must be a measurement (a bitwise dump comparison), not an argument")
    for key, spec in PREREG["variants"].items():
        assert set(spec["arms"]) <= {"scmd", "ar"}, f"{key} names an unknown arm"


def test_the_coupling_check_is_a_validity_gate_and_has_a_stated_failure_behaviour():
    """The paired test's licence. Without it the geometry does not resolve the predicted effect.

    Writing down what happens when the check FAILS is the point: an unstated failure mode is one
    that gets discovered while looking at a result, which is when it is least likely to be honoured.
    """
    cc = PREREG["coupling_check"]
    assert "bitwise identical" in cc["rule"] and "zero trigger events" in cc["rule"]
    fail = cc["on_failure"].lower()
    assert "not used" in fail and "non-inferiority" in fail
    assert PREREG["decision_rule"]["superiority_requires"]["coupling_check_passed"] is True
