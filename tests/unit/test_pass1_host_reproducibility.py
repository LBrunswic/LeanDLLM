"""The pass@1 draw is not reproducible across hosts, and this is how much it moves.

The SAME checkpoint (`step_00263800.pt`, sha256 identical on both machines), the SAME 200 pinned
targets, the SAME seed 0, the SAME `n = 4`, the SAME REPL rev `0cc6026` — scored once on
hyperlolipop (torch 2.13.0+cu130, RTX 4090 Laptop) and once on node1 (torch 2.10.0+cu128, RTX 4090).
Everything the project controls is held fixed; the GPU and the torch build are not.

WHY THIS MATTERS RATHER THAN BEING A CURIOSITY. `[S17]` condition 2 is a PAIRED McNemar test, and a
McNemar statistic is computed entirely from the discordant cells. If host nondeterminism alone
produces 11 discordant targets out of 200, then discordance is not a scarce quantity and a
discordant count has to be read against that floor.

AND THE SAME COMPARISON IS AN ACCIDENTAL NULL CONTROL FOR THE MACHINERY. The two "arms" here are the
same model, so the correct answer is "no difference" — and McNemar returns p = 0.5488 despite the 11
discordant targets. That is the paired design working: it is not fooled by symmetric noise. The
finding is about how to READ a discordant count, not about the test being wrong.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIXTURE = REPO / "tests" / "fixtures" / "pass1_host_reproducibility.json"
DOC = json.loads(FIXTURE.read_text(encoding="utf-8"))
D = DOC["discordance"]

#: `[S17]` condition 2, from `plan/P8-gate/objective.md`: paired McNemar p < 0.01 AND gap >= 2.0 pp.
GATE_GAP_PP = 2.0
GATE_P = 0.01


def test_the_control_holds_the_checkpoint_bytes_fixed():
    """Without this the whole comparison is between two checkpoints, not two hosts. The sha256 is
    recorded rather than recomputed because the file is at `$data_root` and this is a unit test."""
    assert DOC["checkpoint_identical_on_both_hosts"] is True
    assert len(DOC["checkpoint_sha256"]) == 64
    s = DOC["shared"]
    assert s["seed"] == 0
    assert s["n_targets"] == 200
    assert s["n_draws"] == 4
    assert s["n_candidates"] == 800
    assert s["draw_device"] == "cuda"
    assert s["repl_rev"] == "0cc6026"          # the same Lean, so a flip is not a verifier change


def test_the_two_hosts_disagree_on_eleven_of_two_hundred_targets():
    """5.5% of targets flip binary solved status. The headline pass@1 moves by only 0.375 pp
    because the flips very nearly cancel — which is exactly why the headline hides this."""
    assert D["b_laptop_only"] == 4
    assert D["c_node1_only"] == 7
    assert D["b_plus_c"] == 11
    assert abs(D["binary_flip_frac"] - 0.055) < 1e-9
    assert abs(D["pass_at_1_delta_pp"] - 0.375) < 1e-6


def test_the_headline_is_far_more_stable_than_the_targets_under_it():
    """23 individual candidates flip (2.88% of 800) and 19 targets change their success COUNT
    (9.5%), while the aggregate moves 0.375 pp. Reading stability off the aggregate would have
    reported this draw as reproducible."""
    assert D["total_candidate_flips"] == 23
    assert abs(D["candidate_flip_frac"] - 23 / 800) < 1e-6
    assert len(D["targets_with_different_count"]) == 19
    assert D["pass_at_1_delta_pp"] < 0.5           # aggregate: small
    assert D["candidate_flip_frac"] > 5 * (D["pass_at_1_delta_pp"] / 100)   # per-item: not


def test_mcnemar_correctly_finds_no_difference_between_a_model_and_itself():
    """The null control. Recomputed here from b and c rather than read off the fixture, so the
    stored p cannot drift away from the cells it came from."""
    b, c = D["b_laptop_only"], D["c_node1_only"]
    n, k = b + c, min(b, c)
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)
    assert abs(p - D["mcnemar_exact_p"]) < 1e-6
    assert p > GATE_P * 10                      # nowhere near the gate's bar, correctly


def test_the_noise_floor_is_larger_than_the_gap_the_gate_asks_for():
    """`[S17]` wants >= 2.0 pp on the same theorems. On 200 targets that is 4 targets net. Host
    nondeterminism alone moved 11 targets and 7 of them one way — so on THIS probe's geometry
    (200 targets, n = 4) a 2 pp gap and the noise are the same size.

    This does NOT say R4 is unmeasurable. R4's own protocol is n = 64 over 1,000 theorems, which is
    5x the targets and 16x the draws; per-target success is estimated far more precisely there. It
    says the PILOT probe cannot carry a 2 pp verdict, and that anything read off a 200x4 draw needs
    this floor quoted beside it.
    """
    targets = DOC["shared"]["n_targets"]
    gap_in_targets = GATE_GAP_PP / 100 * targets
    assert gap_in_targets == 4.0
    assert D["b_plus_c"] > gap_in_targets
    assert max(D["b_laptop_only"], D["c_node1_only"]) >= gap_in_targets


def test_neither_host_is_systematically_better_and_the_flips_go_both_ways():
    """A one-directional difference would be a bug (a broken kernel, a different tokenizer). Flips
    in both directions with a non-significant McNemar is the signature of nondeterminism."""
    assert D["b_laptop_only"] > 0 and D["c_node1_only"] > 0
    assert set(D["laptop_only"]).isdisjoint(D["node1_only"])
    for t in D["laptop_only"] + D["node1_only"]:
        assert t in DOC["per_target"], t
    for t, (lap, n1) in DOC["per_target"].items():
        assert lap != n1, t
        assert 0 <= lap <= 4 and 0 <= n1 <= 4, t
