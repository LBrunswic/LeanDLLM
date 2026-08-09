"""R4's first internally-matched pass@1, and what the headline gap decomposes into.

Both S17 pilot arms, the same 200 pinned `file`-split targets, the same host (node1), the same
seed 0 and `n = 4`, the same Lean (`repl_rev 0cc6026`). The fixture stores COUNTS and per-target
outcomes; every statistic below is recomputed here, so a stored number cannot drift from its cells.

WHAT THIS IS NOT. It is not R4. R4's protocol is `n = 64` over 1,000 theorems with all five
ablations; this is 200 targets at `n = 4`, which `[S16]`'s `pass1 > 0` row already calls a plumbing
check. Nothing in this file evaluates a gate or moves a threshold.

WHAT IT IS. The AR arm scores higher, by 7.375 pp, and the reason is not that it proves more
mathematics: the SCMD arm fails to PARSE on 56.5% of its draws against the AR arm's 16.9%, and
24.25% of its draws are destroyed outright by GAP-M3-005 — content left alive after the first
`<pad>`, which `render_proof` then deletes, splicing two fragments into text Lean cannot read. Zero
of those 194 draws succeed. The AR arm has none of them, structurally.

THE CONDITIONAL ANALYSES ARE DESCRIPTIVE, NOT CAUSAL, AND THIS FILE SAYS SO IN ITS ASSERTIONS.
"Conditional on parsing" and "restricted to targets where both arms parsed" both condition on a
POST-TREATMENT outcome, and the two conditioned populations are not the same targets. They show
where the gap lives; they do not establish that repairing the sampler would reverse it.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIXTURE = REPO / "tests" / "fixtures" / "r4_pilot_arm_comparison.json"
DOC = json.loads(FIXTURE.read_text(encoding="utf-8"))
SCMD, AR = DOC["arms"]["scmd"], DOC["arms"]["ar"]
PT = DOC["per_target"]

#: `[S17]` condition 2: paired McNemar p < 0.01 AND gap >= 2.0 pp, in SCMD's favour.
GATE_P, GATE_GAP_PP = 0.01, 2.0


def mcnemar_exact(b: int, c: int) -> float:
    n, k = b + c, min(b, c)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def discordant(pred_s, pred_a, targets=None) -> tuple[int, int]:
    ts = targets if targets is not None else PT
    b = sum(1 for t in ts if pred_s(PT[t]) and not pred_a(PT[t]))
    c = sum(1 for t in ts if pred_a(PT[t]) and not pred_s(PT[t]))
    return b, c


SOLVED_S = lambda v: v["scmd_ok"] > 0        # noqa: E731
SOLVED_A = lambda v: v["ar_ok"] > 0          # noqa: E731


# ══ the comparison is matched ════════════════════════════════════════════════════════════════════
def test_everything_the_project_controls_is_held_fixed_between_the_arms():
    """Without this the gap below is a comparison of two setups, not two models. Host is the one
    that matters most, because GAP-M7-008 measured 11 discordant targets from host alone."""
    for k in ("n_targets", "n_draws", "n_candidates", "seed", "split", "repl_rev", "draw_device"):
        assert SCMD[k] == AR[k], k
    assert DOC["host"] == "node1"
    assert DOC["n_common_targets"] == 200
    assert len(PT) == 200


# ══ the headline, and it is against SCMD ═════════════════════════════════════════════════════════
def test_the_ar_arm_scores_higher_by_seven_point_four_points():
    assert SCMD["pass_at_1"] == 86 / 800
    assert AR["pass_at_1"] == 145 / 800
    gap_pp = 100 * (AR["pass_at_1"] - SCMD["pass_at_1"])
    assert abs(gap_pp - 7.375) < 1e-9
    assert gap_pp > GATE_GAP_PP        # larger than the gate's bar — in the wrong direction


def test_the_paired_test_does_not_reach_the_gates_bar_in_either_direction():
    """b = 6, c = 17, exact p = 0.0347. Significant at 0.05, not at the 0.01 `[S17]` asks for. The
    point estimate favours AR; the evidence does not meet the standard the gate pre-registered."""
    b, c = discordant(SOLVED_S, SOLVED_A)
    assert (b, c) == (6, 17)
    p = mcnemar_exact(b, c)
    assert abs(p - 0.034690) < 1e-5
    assert p > GATE_P
    assert c > b                       # the asymmetry is real and it is AR's


def test_the_discordance_is_only_twice_the_measured_host_noise_floor():
    """GAP-M7-008 moved 11 targets with the SAME model on two hosts. Here b + c = 23. So half of
    this discordance is the size of pure nondeterminism, which is why 200x4 is a probe."""
    b, c = discordant(SOLVED_S, SOLVED_A)
    assert b + c == 23
    assert (b + c) < 3 * DOC["host_noise_floor"]["b_plus_c"]


# ══ where the gap actually lives ═════════════════════════════════════════════════════════════════
def test_the_scmd_arm_fails_to_parse_three_times_as_often():
    assert SCMD["syntax_failures"] == 452
    assert AR["syntax_failures"] == 135
    s_rate = SCMD["syntax_failures"] / SCMD["n_candidates"]
    a_rate = AR["syntax_failures"] / AR["n_candidates"]
    assert abs(s_rate - 0.5650) < 1e-4
    assert abs(a_rate - 0.16875) < 1e-4
    assert s_rate / a_rate > 3.0


def test_every_single_spliced_draw_fails_and_the_ar_arm_has_none():
    """GAP-M3-005 as an arm asymmetry. 194 of 800 SCMD draws leave content alive after the first
    `<pad>`; `render_proof` deletes the pad and splices the fragments. NONE of the 194 succeeds —
    a hard zero, not a reduced rate. The AR arm cannot produce the shape at all."""
    assert SCMD["spliced_draws"] == 194
    assert SCMD["spliced_ok"] == 0
    assert AR["spliced_draws"] == 0
    assert SCMD["spliced_draws"] / SCMD["n_candidates"] > 0.24
    # and the arm's successes all come from the unspliced remainder
    assert SCMD["unspliced_ok"] == SCMD["status_counts"]["ok"] == 86


def test_the_splice_does_not_explain_most_of_the_parse_failures():
    """68% of the SCMD arm's parse failures have no splice at all, so GAP-M3-005 is a real
    contributor and not the whole story. Asserted because the tempting reading — 'fix the sampler
    and the syntax problem goes away' — is not what the counts say."""
    unspliced_syntax = SCMD["unspliced_syntax_failures"]
    assert unspliced_syntax == 308
    assert unspliced_syntax / SCMD["syntax_failures"] > 0.65


def test_the_parse_failure_ratio_is_robust_to_how_a_parse_failure_is_defined():
    """The load-bearing claim, and it survives all three readings of the error list: ~3x, on
    definitions that put the SCMD arm's rate anywhere from 32% to 57%."""
    sens = DOC["parse_failure_sensitivity"]
    for k in ("broad_any", "strict_any", "strict_first"):
        v = sens[k]
        ratio = v["scmd_parse_failures"] / v["ar_parse_failures"]
        assert 3.0 < ratio < 4.0, (k, ratio)
        assert v["scmd_parse_failures"] / 800 > 0.30, k


def test_the_conditional_reversal_is_NOT_robust_and_the_document_must_not_lean_on_it():
    """DISCLOSED, NOT PICKED. Conditioning on parsing reverses the direction under two of the three
    definitions and NOT under the strictest one (SCMD 0.1590 against AR 0.2028). Choosing the
    definition that supports the reading is the move WR-20 refuses, applied to an analysis choice
    rather than a threshold — so the fixture carries all three and this test pins the disagreement.

    What survives is the weaker, robust statement: conditional on parsing the two arms are CLOSE,
    where unconditionally they are 1.7x apart.
    """
    sens = DOC["parse_failure_sensitivity"]
    conds = {}
    for k in ("broad_any", "strict_any", "strict_first"):
        v = sens[k]
        conds[k] = (SCMD["status_counts"]["ok"] / v["scmd_reached"],
                    AR["status_counts"]["ok"] / v["ar_reached"])
    assert conds["broad_any"][0] > conds["broad_any"][1]        # reverses
    assert conds["strict_any"][0] > conds["strict_any"][1]      # reverses
    assert conds["strict_first"][0] < conds["strict_first"][1]  # does NOT reverse
    # the robust statement: every definition brings the arms far closer than they are unconditionally
    uncond = AR["pass_at_1"] / SCMD["pass_at_1"]
    assert uncond > 1.68
    for k, (s, a) in conds.items():
        assert max(s, a) / min(s, a) < 1.30, k


def test_restricting_to_targets_where_both_arms_parsed_removes_the_significance():
    """Same caveat: post-treatment conditioning. On the 140 targets where each arm emitted at least
    one parseable candidate, b = 6 / c = 11 and p = 0.3323 — the 0.0347 does not survive."""
    both = [t for t, v in PT.items() if v["scmd_parseable"] > 0 and v["ar_parseable"] > 0]
    assert len(both) == 140
    b, c = discordant(SOLVED_S, SOLVED_A, both)
    assert (b, c) == (6, 11)
    p = mcnemar_exact(b, c)
    assert abs(p - 0.332306) < 1e-5
    assert p > 0.05


# ══ the best-epoch obligation, discharged ════════════════════════════════════════════════════════
def test_the_ar_arms_two_checkpoints_disagree_about_which_is_better():
    """Coverage and consistency move in OPPOSITE directions across the same arm's checkpoints.

    Held-out loss prefers epoch 8 by 2.08x. Target coverage agrees (47 vs 41). The headline RATE
    disagrees (0.15375 vs 0.18125), because the overfit checkpoint converts what it can solve into
    more of its four draws. So pass@1 at n = 4 is a blend of two things that are not moving
    together, and this test pins the blend rather than either component.
    """
    e8 = DOC["ar_best_epoch"]
    assert e8["at_step"] == 21104 and e8["epoch"] == 8
    assert e8["heldout_loss"] < e8["epoch100_heldout_loss"] / 2       # 2.08x better on held-out
    assert e8["targets_ever_solved"] == 47 > AR["targets_ever_solved"] == 41   # coverage agrees
    assert e8["pass_at_1"] < AR["pass_at_1"]                          # headline rate disagrees
    per_solved_8 = e8["n_verified"] / e8["targets_ever_solved"]
    per_solved_100 = AR["n_verified"] / AR["targets_ever_solved"]
    assert per_solved_8 < per_solved_100                              # 2.62 vs 3.54: consistency
    assert abs(per_solved_8 - 2.617) < 0.01 and abs(per_solved_100 - 3.537) < 0.01


def test_the_two_ar_checkpoints_are_not_distinguishable_paired():
    """b = 16 / c = 10, p = 0.3269. Whatever the headline rates say, this data cannot tell the two
    checkpoints apart at target level — which is why neither is described as 'the better one'."""
    e8 = DOC["ar_best_epoch"]["per_target_ar_e8"]
    b = sum(1 for t, v in e8.items() if v > 0 and PT[t]["ar_ok"] == 0)
    c = sum(1 for t, v in e8.items() if v == 0 and PT[t]["ar_ok"] > 0)
    assert (b, c) == (16, 10)
    assert mcnemar_exact(b, c) > 0.30


def test_the_best_epoch_reading_is_worse_for_scmd_not_better():
    """The obligation was raised on the worry that epoch 100 handicapped the AR arm. Measured, the
    opposite: against AR's epoch-8 checkpoint the candidate gap NARROWS (4.625 pp vs 7.375) while
    the paired test becomes two orders of magnitude more decisive, because only TWO targets are
    SCMD-only."""
    e8 = DOC["ar_best_epoch"]
    gap_pp = 100 * (e8["pass_at_1"] - SCMD["pass_at_1"])
    assert abs(gap_pp - 4.625) < 1e-9
    assert gap_pp < 100 * (AR["pass_at_1"] - SCMD["pass_at_1"])       # narrower on candidates
    per = e8["per_target_ar_e8"]
    b = sum(1 for t in PT if PT[t]["scmd_ok"] > 0 and per[t] == 0)
    c = sum(1 for t in PT if per[t] > 0 and PT[t]["scmd_ok"] == 0)
    assert (b, c) == (2, 19)
    p = mcnemar_exact(b, c)
    assert p < 0.001                                                  # 0.0002 — far more decisive
    assert p < mcnemar_exact(6, 17) / 100


# ══ context that must travel with the headline ═══════════════════════════════════════════════════
def test_both_arms_score_below_the_zero_parameter_ambient_floor():
    """GAP-M7-007, the same 200 targets: `by aesop` alone closes 45 of them = 0.2250. Neither
    trained arm reaches that. A comparison between two models both below a constant policy is
    still a valid comparison — and it is not a capability claim."""
    aesop = DOC["ambient_floor"]["by_aesop_targets"] / DOC["ambient_floor"]["n_targets"]
    assert abs(aesop - 0.2250) < 1e-9
    assert SCMD["pass_at_1"] < aesop
    assert AR["pass_at_1"] < aesop


def test_the_gap_is_wider_on_the_stratum_c1_is_a_claim_about():
    """`has_gold` is the stratum where premises are presented and selection is the task — C1's own
    regime. `zero_gold` presents nothing to select from. UNCONDITIONALLY the AR arm's advantage is
    LARGER on `has_gold` (2.20x) than on `zero_gold` (1.41x), which is the opposite of what an
    'ambient reach favours AR' story predicts. The next two tests are what that survives."""
    s_has = SCMD["strata"]["has_gold"]["pass_at_1"]
    a_has = AR["strata"]["has_gold"]["pass_at_1"]
    s_zero = SCMD["strata"]["zero_gold"]["pass_at_1"]
    a_zero = AR["strata"]["zero_gold"]["pass_at_1"]
    assert a_has / s_has > a_zero / s_zero
    assert abs(a_has / s_has - 2.2) < 0.05
    assert abs(a_zero / s_zero - 1.41) < 0.02


def test_the_splice_rate_tracks_proof_length_which_is_r8_as_a_measurement():
    """The stratum with 12x longer gold proofs has exactly 2x the splice rate. This uses
    `live_after_first_pad`, a structural field, so it does not depend on the error classifier at
    all — which is what makes it the firmest thing in the stratified analysis."""
    st = DOC["stratified"]
    hs, zs = st["has_gold"]["scmd"], st["zero_gold"]["scmd"]
    assert hs["median_gold_proof_chars"] == 84
    assert zs["median_gold_proof_chars"] == 7
    assert hs["median_gold_proof_chars"] / zs["median_gold_proof_chars"] > 10
    r_has = hs["spliced"] / hs["n_candidates"]
    r_zero = zs["spliced"] / zs["n_candidates"]
    assert abs(r_has / r_zero - 2.0) < 0.05
    # and the AR arm has none in either stratum, so this is one-sided at every length
    assert st["has_gold"]["ar"]["spliced"] == 0
    assert st["zero_gold"]["ar"]["spliced"] == 0


def test_conditioning_shrinks_the_stratum_asymmetry_without_settling_who_leads():
    """The `has_gold` alarm is WEAKENED, not removed, and the direction is not determined.

    Robust in all three definitions: the parse-failure ratio is large in BOTH strata, and the
    conditional `has_gold` gap is far below the 2.20x unconditional one. Not robust: who leads.
    Asserted as a disagreement so that neither strong reading can be quoted from this fixture.
    """
    st = DOC["stratified"]
    leads = {}
    for d in ("broad_any", "strict_any", "strict_first"):
        for stratum in ("has_gold", "zero_gold"):
            e = st[stratum]
            cond = {}
            for arm in ("scmd", "ar"):
                v = e[arm]
                reach = v["n_candidates"] - v["parse_failures"][d] - v["repl_errors"]
                cond[arm] = v["ok"] / reach
            ratio = v_ratio = max(cond.values()) / min(cond.values())
            leads[(d, stratum)] = ("ar" if cond["ar"] > cond["scmd"] else "scmd", v_ratio)
            assert ratio < 1.70, (d, stratum, ratio)      # always far below 2.20x
            pf_ratio = (e["scmd"]["parse_failures"][d] / e["scmd"]["n_candidates"]) / \
                       (e["ar"]["parse_failures"][d] / e["ar"]["n_candidates"])
            assert 2.9 < pf_ratio < 4.6, (d, stratum, pf_ratio)
    # `has_gold` leans AR in every definition; `zero_gold` genuinely flips — so no single reading
    assert {leads[(d, "has_gold")][0] for d in ("broad_any", "strict_any", "strict_first")} == {"ar"}
    assert len({leads[(d, "zero_gold")][0]
                for d in ("broad_any", "strict_any", "strict_first")}) == 2
