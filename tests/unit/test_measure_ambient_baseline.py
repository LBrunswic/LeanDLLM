"""The ambient floor: what a ZERO-PARAMETER policy scores on the targets R4 is decided over.

`tools/measure/ambient_baseline.py` tries 15 constant proofs on each of the S17 pilot's 200
`file`-split held-out targets, each SEPARATELY, through the same `scmd.lean.verify.verify` and the
same `BASE` the arms are scored by. The fixture beside this file is its summary, and this file
asserts the claims read off it.

WHY IT IS EVIDENCE RATHER THAN AN OBSERVATION. Every one-word tactic is a single atom at a tactic
head; `verify.py`'s `_challengeable` defers such atoms and `usedConstants` is never charged to
`outside_base`. So "emit one tactic word" is ADMISSIBLE BY CONSTRUCTION on every target and reaches
the 97,393-lemma default simp set without occupying a `BASE` slot. That is R3 and R7 as a code path,
and this is the first time in the project either has a population number attached — the existing
`references/lean/notes/ambient-reach.md` rests on two single-goal probes.

THE CONTROL IS THE ANCHOR. Three of the fifteen (`rfl`, `by simp`, `by aesop`) were measured first,
during the pass@1 audit, and returned 25 / 14 / 45. The widened pass had to reproduce those exactly
or the tool would be measuring something other than what the audit measured. It did.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent.parent
FIXTURE = REPO / "tests" / "fixtures" / "ambient_baseline.json"
DOC = json.loads(FIXTURE.read_text(encoding="utf-8"))

#: The pass@1 the SCMD pilot arm returned over the SAME 200 targets, and the targets it ever solved.
#: From `$data_root/data/s17_v1/stageA-candidates.jsonl`, 800 candidates at n = 4, T = 0.7, seeded.
PILOT_PASS1 = 0.10375
PILOT_TARGETS_SOLVED = 27
#: The candidate dump, under `data_root` (`config/hosts/<hostname>.toml`). The two tests reading it
#: are `measure` tier (WP-M X2-12): they had a laptop path written in and skipped on every other
#: host, node1 included, where the dump is.
DUMP_SUBDIR = Path("data") / "s17_v1" / "stageA-candidates.jsonl"


def _dump_rows(host_cfg) -> list[dict]:
    dump = Path(host_cfg.data_root) / DUMP_SUBDIR
    assert dump.is_file(), (f"{dump} is missing: the S17 stage-A candidate dump (the figures are "
                            "pinned in doc/pass1-audit.md)")
    return [json.loads(ln) for ln in dump.read_text(encoding="utf-8").splitlines() if ln.strip()]


def test_the_instrument_reproduced_the_three_tactic_anchor_it_had_to_reproduce():
    """The control, and it is asserted BEFORE any finding is read off the fixture.

    A widened battery that returns different numbers for the three tactics already measured is not
    a wider measurement of the same thing — it is a different instrument, and every comparison
    below would be between two populations rather than one. `anchor_reproduced` is the tool's own
    verdict on this and it is recomputed here from the per-tactic rows so the flag cannot lie.
    """
    assert DOC["anchor_reproduced"] is True
    assert DOC["per_tactic"]["rfl"] == 25
    assert DOC["per_tactic"]["by simp"] == 14
    assert DOC["per_tactic"]["by aesop"] == 45
    assert DOC["n_targets"] == 200


def test_a_zero_parameter_policy_outscores_the_47m_parameter_checkpoint():
    """The finding. `by aesop` alone closes 45 of 200; the model ever-solves 27.

    This is not a statement that the model learned nothing — see the decomposition below, where it
    reaches five targets the whole battery does not. It is a statement about the METRIC: pass@1 as
    defined sits on top of a floor nobody had measured, and a 2 pp gate margin read against a
    26.5 pp floor means something different from the same margin read against zero.
    """
    assert DOC["per_tactic"]["by aesop"] == 45 > PILOT_TARGETS_SOLVED
    assert DOC["best_of_battery"] == 53
    assert abs(DOC["best_of_battery_frac"] - 0.265) < 1e-9
    # The floor is a LOWER bound twice over: 7 calls hit the 30 s timeout, and the battery is 15
    # tactics rather than every tactic mathlib has.
    assert DOC["n_timeouts"] == 7
    assert DOC["timeouts"] == {"by aesop": 4, "by tauto": 3}


@pytest.mark.measure
def test_the_ambient_reachable_and_ambient_complement_populations_differ_by_20x(host_cfg):
    """The decomposition that says what the model actually contributes, and it cuts both ways.

    On the 53 targets some constant tactic closes, the arm scores 0.34434. On the 147 it does not,
    the arm scores 0.01701 — a 20.2x ratio, and only 5 of those 147 are ever solved at all. So most
    of the headline lives where automation already wins; and the 5 are real proofs no ambient tactic
    reaches, which is the honest measure of what a 47M model adds on this probe.

    Both figures are recomputed here from the candidate dump rather than transcribed, so this test
    fails if the dump moves — which is the point, since the dump is under `$data_root` and cannot be
    committed.
    """
    rows = _dump_rows(host_cfg)
    reach = set(DOC["reachable_decls"])
    inside = [r for r in rows if r["decl"] in reach]
    outside = [r for r in rows if r["decl"] not in reach]
    assert len(inside) == 212 and len(outside) == 588
    assert sum(r["verified"] for r in inside) == 73
    assert sum(r["verified"] for r in outside) == 10
    solved_outside = {r["decl"] for r in outside if r["verified"]}
    assert len(solved_outside) == 5, sorted(solved_outside)


def test_the_structural_tactics_on_open_md_l1s_wrong_side_reach_more_than_automation_does():
    """`references/lean/OPEN.md` L-1, answered — and the answer is that the split is backwards.

    `ambient.py` declares `AUTOMATION_TACTICS` as the ones that "discharge goals from global state
    rather than from `BASE`" and `STRUCTURAL_TACTICS` as the ones that "shape a proof but never name
    a library fact". L-1 records that at least eleven members of the second set do the first thing.
    Measured: the declared AUTOMATION set closes 31 of 200 between all seven of its members; the six
    STRUCTURAL members L-1 names close 51 — **1.65x more reach from the set that is not supposed to
    have any**, with `by aesop` alone beating the entire AUTOMATION set.

    Nothing consumes the distinction today (`deps.py:629` drops the union), so this is not a live
    defect — it is the measurement that would have to precede making the split mean anything.
    """
    per = DOC["per_tactic"]
    automation = {"rfl", "by omega", "by ring", "by norm_num", "by positivity", "by decide",
                  "by linarith"}
    structural_l1 = {"by simp", "by simp_all", "by simpa", "by aesop", "by tauto", "by field_simp"}
    assert automation | structural_l1 | {"by trivial", "by assumption"} == set(DOC["battery"])
    assert sum(per[t] for t in automation) == 35        # with overlap; the union is what matters
    assert per["by aesop"] == 45 > sum(per[t] for t in automation)
    # Four members close nothing at all on this population, which is what makes a 15-tactic battery
    # cheaper than it looks: the reach is concentrated in three tactics.
    assert {t for t in DOC["battery"] if per[t] == 0} == {
        "by decide", "by field_simp", "by linarith", "by positivity"}


@pytest.mark.measure
def test_the_battery_is_not_something_the_corpus_ever_asked_the_model_to_learn(host_cfg):
    """Why the model did not find the policy, and why that is a fact about the metric not the model.

    Over the same 200 targets the gold proof is `by aesop` **zero** times and `rfl` 24 times. A
    model trained on this corpus has no reason to emit the tactic that scores best under this
    metric, and it did not: `by aesop` appears in 0 of the 800 drawn candidates. The ambient floor
    is a scoring-rule artifact the training distribution never rewards.
    """
    rows = _dump_rows(host_cfg)
    gold = {r["decl"]: (r.get("gold_proof") or "").strip() for r in rows}
    assert sum(1 for g in gold.values() if g == "by aesop") == 0
    assert sum(1 for g in gold.values() if g == "rfl") == 24
    assert sum(1 for r in rows if r["source"].strip() == "by aesop") == 0


def test_the_fixture_records_where_it_came_from():
    """Provenance, so a figure quoted from this fixture can be attributed to a host and a mathlib."""
    assert DOC["host"] == "hyperlolipop"
    assert DOC["mathlib_rev"] == "fabf563a7c95a166b8d7b6efca11c8b4dc9d911f"
    assert DOC["timeout_s"] == 30
    assert "verify" in DOC["rule"] and "SEPARATELY" in DOC["rule"]
    assert DOC["names_from"].endswith("stageA-names.jsonl")
