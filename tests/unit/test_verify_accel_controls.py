"""The two controls a 31x verification accelerator has to pass before any number it produces counts.

WHY AN ACCELERATOR NEEDS CONTROLS AND NOT JUST A BENCHMARK
─────────────────────────────────────────────────────────
`scmd.eval.cli s16-pass1` verified 800 candidates in 1,753 s through a single `SessionCycler` that
recycles roughly every four candidates. `tools/measure/verify_pool.py` does the same 800 in 57 s by
grouping candidates per target — one header environment, then every candidate for that target
against it — across 8 REPL workers. A speedup is easy to produce by accident and easy to produce by
verifying something slightly different, and this project has a name for that failure: `[S15]`'s
gold oracle exists because "an oracle that cannot fail is not evidence, and the cheapest way to
build one is to make the verifier permissive".

So the accelerator is not accepted on its rate. It is accepted on REPRODUCING THE COMMITTED
VERDICTS, candidate for candidate, on the artifact `doc/r4-pilot-comparison.md` is written from.

CONTROL 1 — BIT-FOR-BIT AGAINST THE PATH IT REPLACES. The committed dump carries 800 candidates and
their verdicts from the single-session path. Re-verified through the pool: 86/86 verified, 741/741
admissible, 86/86 correct, zero status disagreements. `verified` is the conjunction R4 is decided
on, and the two component conjuncts are checked separately because a compensating pair of errors is
exactly what a headline-only comparison cannot see.

CONTROL 2 — CROSS-HOST LEAN DETERMINISM, WHICH IS WHAT LICENSES SHARDING AT ALL.
`plan/P8-gate/sampler-screen.md` §8 STOP RULE 2. Sampling must stay on one host — GAP-M7-008
measured the same checkpoint flipping 11 of 200 targets across machines, a GPU effect — but
verification is Lean, and both hosts pin the identical `mathlib_rev` and `repl_commit`. The ambient
battery is the instrument because it contains NO GPU: 15 constant tactics over the 200 pinned
targets, so any difference between hosts is Lean's alone. node1 reproduces the laptop's committed
fixture on all fifteen tactics AND on the timeout count, which is the stricter half — a timeout is
where a wall-clock difference between two machines would surface first if it were going to.
"""

from __future__ import annotations

import json
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
FIX = json.loads(
    (REPO / "tests" / "fixtures" / "verify_accel_controls.json").read_text(encoding="utf-8"))
AMBIENT = json.loads(
    (REPO / "tests" / "fixtures" / "ambient_baseline.json").read_text(encoding="utf-8"))


def test_the_pooled_verifier_reproduces_every_committed_verdict():
    """CONTROL 1. 800 candidates, three fields, zero disagreements — or the speedup is worthless.

    Checked field by field rather than on `verified` alone: `verified = admissible and correct and
    axioms_ok`, so two compensating errors in the conjuncts would leave the headline intact and the
    verifier wrong. That is the shape `correct_but_inadmissible` exists to name elsewhere.
    """
    eq = FIX["pooled_verifier_equivalence"]
    assert eq["n_compared"] == 800
    for field in ("verified", "admissible", "correct"):
        row = eq["agree"][field]
        assert row["disagree"] == 0, f"{field}: {row['disagree']} candidates disagree"
        assert row["old"] == row["new"], f"{field}: {row['old']} old vs {row['new']} new"
    assert eq["status_disagree"] == 0
    # the number `doc/r4-pilot-comparison.md` is written from, reproduced through the new path
    assert eq["agree"]["verified"]["new"] == 86


def test_the_accelerator_is_actually_faster_and_the_claim_is_arithmetic_not_a_slogan():
    """A rate that cannot be re-derived from two wall clocks is a slogan."""
    eq = FIX["pooled_verifier_equivalence"]
    assert eq["speedup"] > 20, f"the speedup collapsed to {eq['speedup']}x"
    rates = FIX["measured_rates"]
    assert rates["single_session_verdicts_per_s"] < 1.0
    assert rates["pooled_verdicts_per_s_node1_8w"] > 10.0
    ratio = rates["pooled_verdicts_per_s_node1_8w"] / rates["single_session_verdicts_per_s"]
    assert abs(ratio - eq["speedup"]) / eq["speedup"] < 0.15, (
        "the per-second rates and the wall-clock speedup disagree by more than 15%")


def test_node1_reproduces_the_laptops_ambient_battery_on_every_tactic():
    """CONTROL 2 / STOP RULE 2. The instrument has no GPU in it, so this is Lean's determinism alone.

    Per tactic, not only on the best-of total: two hosts could reach the same 53 by different routes
    and that would be a worse result than an honest mismatch, because it would look like agreement.
    """
    ch = FIX["cross_host_lean_determinism"]
    node1, laptop = ch["node1"], ch["laptop"]
    assert node1["n_targets"] == laptop["n_targets"] == 200
    assert node1["best_of_battery"] == laptop["best_of_battery"]
    assert set(node1["per_tactic"]) == set(laptop["per_tactic"]), "the batteries differ"
    bad = {t: (laptop["per_tactic"][t], node1["per_tactic"][t])
           for t in laptop["per_tactic"] if laptop["per_tactic"][t] != node1["per_tactic"][t]}
    assert not bad, f"cross-host Lean determinism FAILS on {bad} — STOP RULE 2 fires and no "
    # the stricter half: a wall-clock difference between machines surfaces in timeouts first
    assert node1["n_timeouts"] == laptop["n_timeouts"]


def test_the_control_is_measured_against_the_committed_laptop_fixture_and_not_a_copy():
    """The laptop half must be the fixture the repo already ships, or this proves nothing."""
    ch = FIX["cross_host_lean_determinism"]
    assert ch["laptop_fixture"] == "tests/fixtures/ambient_baseline.json"
    committed = AMBIENT.get("per_tactic") or AMBIENT.get("by_tactic")
    assert ch["laptop"]["per_tactic"] == committed
    assert ch["laptop"]["best_of_battery"] == AMBIENT["best_of_battery"]
    assert "STOP RULE 2" in ch["rule"]


def test_the_worker_count_that_ooms_node1_is_refused_by_the_tool_rather_than_documented():
    """8, never 16. A verification worker retains anonymous environments; a corpus worker does not.

    16 drove a global OOM on 2026-08-03 at `anon-rss 8.3 GB` per worker AND was half the speed —
    15.5-23.7 checks/s against 30.789 at 8. A comment saying so would be a comment; this is a guard.
    """
    src = (REPO / "tools" / "measure" / "verify_pool.py").read_text(encoding="utf-8")
    assert "if workers > 8:" in src, "the >8 refusal is gone from verify_pool.py"
    assert "OOM" in src and "30.789" in src


def test_sharding_is_by_target_because_that_is_what_preserves_the_amortisation():
    """Splitting one target's candidates across hosts makes both hosts elaborate the same header.

    The header is the whole reason the pooled path is 31x, so a shard rule that broke it would keep
    the parallelism and throw away the larger lever — and the run would still look like it worked.
    """
    src = (REPO / "tools" / "measure" / "verify_pool.py").read_text(encoding="utf-8")
    assert "targets[args.shard::args.of]" in src, "sharding no longer selects TARGETS"
    assert "SHARD BY TARGET" in src


def test_both_hosts_agree_on_real_sampled_candidates_and_not_only_on_constant_proofs():
    """The stronger half of STOP RULE 2, and the one that actually licenses sharding.

    The ambient battery is fifteen CONSTANT proofs — well-formed Lean that either closes a goal or
    does not. The candidates a diffusion sampler emits are nothing like that: 53% of them are
    structurally dead, they carry unbalanced delimiters, spliced fragments and identifiers glued
    together. Those are the inputs that would expose a parser or elaborator difference between two
    machines if one existed, and the ambient battery cannot reach them.

    Same sampled ids, both hosts, every field including the status STRING — a verdict that agreed on
    the boolean and disagreed on the reason would mean the two hosts failed the same candidate for
    different reasons, which is a toolchain difference wearing a passing result.
    """
    ch = FIX["cross_host_candidate_agreement"]
    assert ch["n_compared"] >= 64
    assert ch["node1_verified"] == ch["laptop_verified"]
    for field, n in ch["disagree"].items():
        assert n == 0, f"{n} candidates disagree on {field} across hosts — sharding is not licensed"


def test_the_dispatch_is_worth_making_and_the_rates_say_by_how_much():
    """The laptop is 4 workers against node1's 8 and is ~70% of its rate, not ~40%.

    Worth pinning because the split is chosen from these numbers: a shard allocation that assumed
    the laptop was half as fast would leave node1 idle at the end of every pass.
    """
    r = FIX["cross_host_candidate_agreement"]["rates"]
    assert r["laptop_4_workers"] / r["node1_8_workers"] > 0.5
    assert abs(r["combined"] - (r["node1_8_workers"] + r["laptop_4_workers"])) < 0.01
