"""The cross-card control — what it must refuse, and the determinism arm it is read against.

R-4 (a campaign is placed WHOLE onto one card) was `GAP-M7-008` read literally until 2026-09-23,
when the maintainer scoped the gap to one model at one seed and ruled that evaluation may split
across cards. The control now sizes the host term a cross-card delta carries rather than licensing
anything, and these tests are about the ways that measurement could lie: two artifacts that are not
of the same thing, a verdict invented by the tool rather than pre-registered, and an aggregate that
agrees while the per-chunk parts do not.
"""

from __future__ import annotations

import json
import pathlib

import pytest

import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "tools" / "measure"))
from xcard_control import compare  # noqa: E402

FIXTURE = (pathlib.Path(__file__).resolve().parents[1] / "fixtures"
           / "xcard_determinism_node1.json")


def _artifact(*, host: str, design: str = "d0", losses: dict[str, float] | None = None,
              per_chunk: dict[str, list[float]] | None = None) -> dict:
    losses = losses or {"union": 9.3, "file": 9.28}
    return {
        "host": host,
        "checkpoint": {"run": "", "at_step": 0, "trained": False, "ema": False},
        "identity": {"gpu_name": "NVIDIA GeForce RTX 5080", "torch": "2.11.0+cu128"},
        "scored": {
            "design_sha": design,
            "populations": {k: {"loss": v, "n_rows": 512} for k, v in losses.items()},
            "per_chunk": per_chunk or {k: [v] * 4 for k, v in losses.items()},
        },
    }


# ══ the determinism arm, as measured ═════════════════════════════════════════════════════════════
def test_one_card_reproduces_itself_bitwise_across_two_processes():
    """ARM 0, AND WITHOUT IT NOTHING ELSE MEANS ANYTHING. If a card does not reproduce itself, a
    cross-card difference has within-card noise mixed into it and no floor can separate them.
    Measured on node1: identical on every population and all 21 chunks — so within-card noise is
    exactly zero and any cross-card delta is wholly the card's.

    `doc/xhost-control.md` ran the same arm for `logit_error.py` and found two runs differing in
    exactly one scalar (`wall_s`); that result was for a different program, which is why this one
    was taken rather than inherited."""
    d = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert d["same_card"] is True
    for pop, row in d["populations"].items():
        assert row["bitwise_identical"] is True, pop
        assert row["delta"] == 0.0, pop
        assert row["max_abs_chunk_delta"] == 0.0, pop
        assert row["n_chunks_bitwise_identical"] == row["n_chunks"], pop
    assert sum(r["n_chunks"] for r in d["populations"].values()) == 47  # 21 union + 10 + 7 + 9


def test_the_determinism_arm_attests_the_neighbour_it_ran_beside():
    """The GPU KB's finding 23: a benchmark sharing the card reads exactly like a thermal curve.
    A control that did not record the neighbour could attribute one to the silicon. Here a foreign
    process held 5.4 GB during the second scoring and the arithmetic did not move — which is the
    finding that a shared card perturbs timing and not values."""
    d = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert d["a"]["foreign_compute_apps"], "an un-attested draw is un-attested by construction"


# ══ refusals ═════════════════════════════════════════════════════════════════════════════════════
def test_two_artifacts_of_different_designs_are_refused():
    """The failure this prevents is the one that looks most like a result: two numbers that differ
    because they measured different populations, read as a card effect."""
    with pytest.raises(SystemExit, match="different design_sha"):
        compare(_artifact(host="a", design="d0"), _artifact(host="b", design="d1"), floor=None)


def test_two_artifacts_of_different_checkpoints_are_refused():
    a, b = _artifact(host="a"), _artifact(host="b")
    b["checkpoint"] = {**b["checkpoint"], "at_step": 25000}
    with pytest.raises(SystemExit, match="different checkpoints"):
        compare(a, b, floor=None)


def test_no_floor_means_no_verdict():
    """`--floor` is the effect a fanned-out screen must RESOLVE — a property of the campaign, not
    of this measurement. Letting the tool pick one after seeing the numbers is the move WR-20
    refuses, so it declines to have an opinion instead."""
    res = compare(_artifact(host="a"), _artifact(host="b"), floor=None)
    assert res["verdict"].startswith("REPORTED")
    assert "within_floor" not in res["populations"]["union"]


def test_a_delta_inside_the_floor_is_evidence_for_fanout_and_not_the_decision():
    res = compare(_artifact(host="a", losses={"union": 9.3000}),
                  _artifact(host="b", losses={"union": 9.3001}), floor=0.0074)
    assert res["populations"]["union"]["within_floor"] is True
    assert "WITHIN FLOOR" in res["verdict"]
    # The wording matters: the artifact is evidence, the `[fanout] ok` entry is a committed
    # decision that names it. A tool that said "fan-out is allowed" would be writing the gate.
    assert "it is not the entry" in res["verdict"]


def test_a_delta_outside_the_floor_is_a_host_term_to_state_not_a_placement_rule():
    """This said "R-4 stands" until the maintainer's 2026-09-23 decision withdrew R-4: two models
    evaluated on two cards may be compared, so a large host term is disclosed, not enforced."""
    res = compare(_artifact(host="a", losses={"union": 9.30}),
                  _artifact(host="b", losses={"union": 9.35}), floor=0.0074)
    assert res["populations"]["union"]["within_floor"] is False
    assert "EXCEEDS FLOOR" in res["verdict"] and "state this artifact" in res["verdict"]
    assert "R-4" not in res["verdict"]


def test_the_per_chunk_max_catches_an_aggregate_that_agrees_while_its_parts_do_not():
    """THE REASON PER-CHUNK VECTORS ARE CARRIED AT ALL. Two vectors with opposite errors average to
    the same number, so an aggregate can agree exactly while every part of it disagrees — and a
    fanned-out screen rests on the PAIRED per-chunk difference, not on the mean."""
    a = _artifact(host="a", losses={"union": 9.3}, per_chunk={"union": [9.0, 9.6, 9.0, 9.6]})
    b = _artifact(host="b", losses={"union": 9.3}, per_chunk={"union": [9.6, 9.0, 9.6, 9.0]})
    res = compare(a, b, floor=0.0074)
    row = res["populations"]["union"]
    assert row["bitwise_identical"] is True and row["delta"] == 0.0
    assert row["max_abs_chunk_delta"] == pytest.approx(0.6)
    assert row["n_chunks_bitwise_identical"] == 0


def test_the_artifact_says_it_gates_nothing():
    res = compare(_artifact(host="a"), _artifact(host="b"), floor=None)
    assert "satisfy a `required_measurement`" in res["not_a_measurement"]
