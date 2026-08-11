"""`[S24]`'s delta arithmetic, held to what the row claims.

The delta is the stage's whole deliverable and it has no success bar, so what can be checked is
not "is it big" but "is it the quantity it says it is": paired over the same targets, unbiased at
`k` through S14's estimator, honest about pairing holes, and decomposed over GAP-M7-007's ambient
strata so a gain that lives entirely where a one-word tactic already wins is reported as
floor-seeking rather than as improvement.
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import pytest

from scmd.eval.passk import pass_at_k
from scmd.rl.s24 import delta, load_verdicts, mean_pass_at_k, per_target_counts, s24_measurements

REPO = Path(__file__).resolve().parent.parent.parent


def _thresholds() -> dict:
    with (REPO / "config" / "gates.toml").open("rb") as fh:
        return tomllib.load(fh)["S24"]["thresholds"]


def _verdict_file(tmp_path: Path, name: str, per_target: dict[str, tuple[int, int]]) -> Path:
    p = tmp_path / name
    rows = []
    for decl, (n, c) in per_target.items():
        for d in range(n):
            rows.append({"variant": "rl", "decl": decl, "draw": d, "verified": d < c})
    p.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows), encoding="utf-8")
    return p


# ── reading ──────────────────────────────────────────────────────────────────────────────────────
def test_counts_come_back_per_target_and_duplicates_collapse(tmp_path):
    """A resumed or re-sharded run writes `(variant, decl, draw)` twice; that is expected, not an
    error — `score_passk.py` set the convention and this reads the same files the same way."""
    p = _verdict_file(tmp_path, "v.jsonl", {"A": (40, 3), "B": (40, 0)})
    doubled = tmp_path / "v2.jsonl"
    doubled.write_text(p.read_text(encoding="utf-8") * 2, encoding="utf-8")
    assert per_target_counts(load_verdicts([doubled])) == {"A": (40, 3), "B": (40, 0)}


def test_mean_pass_at_k_is_s14s_estimator_and_not_a_re_derivation():
    counts = {"A": (64, 8), "B": (64, 0), "C": (64, 64)}
    want = (pass_at_k(64, 8, 32) + pass_at_k(64, 0, 32) + pass_at_k(64, 64, 32)) / 3
    assert mean_pass_at_k(counts, 32) == pytest.approx(want)


# ── the delta ────────────────────────────────────────────────────────────────────────────────────
def test_the_delta_is_paired_and_its_ci_brackets_it():
    before = {f"T{i}": (64, 4) for i in range(30)}
    after = {f"T{i}": (64, 8) for i in range(30)}
    d = delta(before, after, k=32, n_boot=500, seed=0)
    assert d["n_targets"] == 30
    assert d["delta_pp"] > 0.0
    assert d["ci95_pp"][0] <= d["delta_pp"] <= d["ci95_pp"][1]
    assert d["draws_before"] == 64 and d["draws_after"] == 64


def test_a_negative_delta_is_reported_as_a_number_and_not_as_a_failure():
    """No success bar, pre-registered: "the naive sampler is not the bottleneck" is a result."""
    before = {f"T{i}": (64, 16) for i in range(20)}
    after = {f"T{i}": (64, 2) for i in range(20)}
    d = delta(before, after, k=32, n_boot=200, seed=0)
    assert d["delta_pp"] < 0.0
    ms = s24_measurements({"host": "node1", "delta": d}, _thresholds())
    row = next(m for m in ms if m["key"] == "rl.policy_pass32_delta_pp")
    assert row["target"] == "—" and "no success bar" in row["tol"]


def test_a_target_only_one_arm_sampled_is_excluded_and_named_rather_than_scored_as_zero():
    before = {"A": (64, 4), "B": (64, 4)}
    after = {"A": (64, 8)}
    d = delta(before, after, k=32, n_boot=100, seed=0)
    assert d["n_targets"] == 1 and d["only_before"] == ["B"] and d["only_after"] == []


def test_an_empty_pairing_is_refused():
    with pytest.raises(ValueError, match="share no target"):
        delta({"A": (64, 1)}, {"B": (64, 1)}, k=32, n_boot=10)


def test_the_estimator_still_refuses_n_equal_to_k_through_this_path():
    """S14's refusal is a variance argument and this module must not launder it."""
    with pytest.raises(Exception):
        delta({"A": (32, 1)}, {"A": (32, 2)}, k=32, n_boot=10)


# ── the strata, and the floor-seeking reading ────────────────────────────────────────────────────
def test_a_gain_confined_to_the_ambient_reachable_stratum_is_reported_as_floor_seeking():
    """GAP-M7-007: a zero-parameter policy closes 53 of these 200 targets. A reward that pays for
    reaching that floor teaches the policy to steer toward it (P12 caveat 3), and a headline that
    did not say so would be that failure wearing a positive number."""
    reach = [f"R{i}" for i in range(10)]
    hard = [f"H{i}" for i in range(10)]
    before = {**{d: (64, 4) for d in reach}, **{d: (64, 4) for d in hard}}
    after = {**{d: (64, 16) for d in reach}, **{d: (64, 3) for d in hard}}
    d = delta(before, after, k=32, n_boot=100, seed=0,
              strata={"ambient_reachable": reach, "ambient_hard": hard})
    assert d["strata"]["ambient_reachable"]["delta_pp"] > 0.0
    assert d["strata"]["ambient_hard"]["delta_pp"] < 0.0
    row = next(m for m in s24_measurements({"host": "node1", "delta": d}, _thresholds())
               if m["key"] == "rl.policy_pass32_delta_pp")
    assert "FLOOR-SEEKING" in row["source"]


def test_a_gain_in_the_hard_stratum_is_not_called_floor_seeking():
    reach = [f"R{i}" for i in range(10)]
    hard = [f"H{i}" for i in range(10)]
    before = {**{d: (64, 4) for d in reach + hard}}
    after = {**{d: (64, 4) for d in reach}, **{d: (64, 12) for d in hard}}
    d = delta(before, after, k=32, n_boot=100, seed=0,
              strata={"ambient_reachable": reach, "ambient_hard": hard})
    row = next(m for m in s24_measurements({"host": "node1", "delta": d}, _thresholds())
               if m["key"] == "rl.policy_pass32_delta_pp")
    assert "FLOOR-SEEKING" not in row["source"]


# ── the rows ─────────────────────────────────────────────────────────────────────────────────────
def test_the_row_fails_when_the_pairing_is_not_the_pre_registered_target_count():
    """`smoke_targets = 200` is pinned; a run that scored 30 targets must not read as a pass."""
    d = delta({f"T{i}": (64, 4) for i in range(30)}, {f"T{i}": (64, 8) for i in range(30)},
              k=32, n_boot=100, seed=0)
    row = next(m for m in s24_measurements({"host": "node1", "delta": d}, _thresholds())
               if m["key"] == "rl.policy_pass32_delta_pp")
    assert row["verdict"] == "fail"


def test_the_wall_clock_row_appears_only_when_the_finetune_summary_is_given():
    d = delta({f"T{i}": (64, 4) for i in range(2)}, {f"T{i}": (64, 5) for i in range(2)},
              k=32, n_boot=50, seed=0)
    keys = {m["key"] for m in s24_measurements({"host": "node1", "delta": d}, _thresholds())}
    assert keys == {"rl.policy_pass32_delta_pp"}
    keys = {m["key"] for m in s24_measurements(
        {"host": "node1", "delta": d, "wall_hours": 1.25, "rounds": 24, "targets_per_round": 32,
         "group": 8, "verify_workers": 8}, _thresholds())}
    assert "run.rl_wall_hours" in keys


def test_every_required_measurement_of_s24_can_be_emitted():
    """WR-79's shape: a declared row with no producer. Both of `[S24]`'s now have one."""
    with (REPO / "config" / "gates.toml").open("rb") as fh:
        required = set(tomllib.load(fh)["S24"]["required_measurements"])
    d = delta({f"T{i}": (64, 4) for i in range(2)}, {f"T{i}": (64, 5) for i in range(2)},
              k=32, n_boot=50, seed=0)
    got = {m["key"] for m in s24_measurements(
        {"host": "node1", "delta": d, "wall_hours": 1.0}, _thresholds())}
    assert required <= got, f"no producer for {sorted(required - got)}"
