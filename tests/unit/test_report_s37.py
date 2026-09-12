"""`[S37]`'s emitter on a synthetic screen — the four things a real one already got wrong once.

Each test here corresponds to a mechanism that has produced, or would have produced, a wrong number
in this project: an arm compared across a `design_sha` boundary, a seed prefix making every arm look
like a one-seed result, a `sets` key present on two seeds and absent on the third leaving no control
resolvable anywhere, and an arm that did not finish its cosine being ranked as if it had.
"""
from __future__ import annotations

import pytest

from scmd.report.s37 import (INVARIANT_SETS, ScreenError, arm_key, control_for, load_seed,
                             paired_delta, s37_measurements)

GATE = {"screen_arms": 3, "screen_seeds_min": 2}
D_MAIN, D_SPAN = "aaaa", "bbbb"


def _arm(name, sets, chunks, mrr=0.2, design=D_MAIN, rc=0):
    return {"arm": name, "sets": sets, "mrr": mrr, "design_sha": design, "train_rc": rc,
            "per_chunk": {"union": list(chunks)}}


def _seed(label, *, steps=100, drift=0.0, extra_sets=None, arms=None):
    e = dict(extra_sets or {})
    base = {"optim.schedule_total_steps": str(steps), **e}
    return {"host": f"card-{label}", "steps": steps, "arms": {a["arm"]: a for a in (arms or [
        _arm(f"{label}-ctl", dict(base), [1.0, 1.1, 1.2]),
        _arm(f"{label}-good", {**base, "optim.beta2": "0.999"},
             [0.9 + drift, 1.0 + drift, 1.1 + drift], mrr=0.25),
        _arm(f"{label}-bad", {**base, "optim.peak_lr": "1e-3"}, [1.2, 1.3, 1.4], mrr=0.15),
    ])}}


def _keyed(rows):
    return {r["key"]: r for r in rows}


def test_the_arm_key_is_the_treatment_and_not_the_batch_prefix():
    """`tools/sweep.py` prefixes the batch id so run ids are unique across seeds. Grouping by the
    raw name makes every arm a one-seed result and the sign-agreement rule can never fire."""
    assert arm_key("s37s4-ptraux") == "ptraux"
    assert arm_key("s37-ctl") == "ctl"
    assert arm_key("ctl") == "ctl"


def test_the_control_is_the_arm_whose_sets_are_all_invariant():
    arms = _seed("a")["arms"]
    assert control_for("a-good", arms) == "a-ctl"
    assert control_for("a-ctl", arms) == "a-ctl"


def test_seed_is_invariant_because_it_is_what_the_rule_varies():
    """Seeds 3 and 4 carry `seed` in `sets` and seed 0 does not. Were it treated as an
    intervention, every arm of the two borrowed-card seeds would look like a treatment, no control
    would resolve, and a twelve-arm screen would read as twelve unpaired numbers."""
    assert "seed" in INVARIANT_SETS
    arms = _seed("b", extra_sets={"seed": "3"})["arms"]
    assert control_for("b-good", arms) == "b-ctl"


def test_a_group_with_no_control_REFUSES_rather_than_picking_one():
    arms = _seed("c")["arms"]
    arms["c-ctl"]["sets"]["optim.peak_lr"] = "3e-4"   # the control becomes an intervention
    with pytest.raises(ScreenError, match="0 controls"):
        control_for("c-good", arms)


def test_a_delta_never_crosses_a_design_boundary():
    """`design_sha` includes the shard, so the `corpus_v2s` p_tac arms are incomparable to the
    rest. A cross-group delta reads plausible and means nothing."""
    def with_ptac(label):
        s = _seed(label)
        s["arms"].update({a["arm"]: a for a in [
            _arm(f"{label}-ptac0",
                 {"optim.schedule_total_steps": "100", "data.shard": "corpus_v2s"},
                 [2.0, 2.1, 2.2], design=D_SPAN),
            _arm(f"{label}-ptac50",
                 {"optim.schedule_total_steps": "100", "data.shard": "corpus_v2s",
                  "objective.p_tac": "0.5"}, [2.3, 2.4, 2.5], design=D_SPAN),
        ]})
        return s

    s = with_ptac("d")
    assert control_for("d-ptac50", s["arms"]) == "d-ptac0"   # NOT d-ctl
    rows = _keyed(s37_measurements({"s1": s, "s2": with_ptac("e")}, {**GATE, "screen_arms": 5}))
    assert rows["screen.design_partitions_respected"]["measured"] is True
    # scored against ptac0 (2.4 - 2.1 = +0.3), never against ctl (2.4 - 1.1 = +1.3)
    assert rows["eval.heldout_nelbo_delta_ptac50"]["measured"] == pytest.approx(0.3, abs=1e-9)


def test_the_paired_delta_uses_common_random_numbers_not_the_unpaired_difference():
    a = {"per_chunk": {"union": [1.0, 2.0, 3.0]}}
    c = {"per_chunk": {"union": [1.1, 2.1, 3.1]}}
    d = paired_delta(a, c)
    assert d["delta"] == pytest.approx(-0.1)
    assert d["n_chunks"] == 3
    assert d["se_paired"] == pytest.approx(0.0, abs=1e-12)   # a constant shift has zero variance


def test_series_of_different_lengths_REFUSE_rather_than_truncating():
    with pytest.raises(ScreenError, match="differ in length"):
        paired_delta({"per_chunk": {"union": [1.0, 2.0]}}, {"per_chunk": {"union": [1.0]}})


def test_an_arm_whose_cosine_did_not_finish_FAILS_the_schedule_row():
    """The defect this whole screen exists to correct: `--steps` capped the run and not the
    cosine, so every arm of every previous sweep finished at >=99.98% of peak LR."""
    s = _seed("f")
    s["arms"]["f-good"]["sets"]["optim.schedule_total_steps"] = "263800"
    rows = _keyed(s37_measurements({"s1": s, "s2": _seed("g")}, GATE))
    assert rows["screen.schedule_completed"]["verdict"] == "fail"
    assert "f-good" in rows["screen.schedule_completed"]["source"]


def test_sign_agreement_is_required_and_a_flipped_seed_is_not_promoted():
    rows = _keyed(s37_measurements({"s1": _seed("h", drift=0.0),        # good is -0.1
                                    "s2": _seed("i", drift=0.3)}, GATE))  # good is +0.2
    r = rows["eval.heldout_nelbo_delta_good"]
    assert "Sign agreement across all seeds: NO" in r["source"]
    assert rows["screen.promoted_arms"]["measured"] == 0
    # and the agreeing-and-negative case does promote
    ok = _keyed(s37_measurements({"s1": _seed("j"), "s2": _seed("k")}, GATE))
    assert ok["screen.promoted_arms"]["measured"] == 1
    assert "PROMOTED" in ok["eval.heldout_nelbo_delta_good"]["source"]


def test_an_arm_present_on_one_seed_only_gets_NO_ROW_rather_than_a_one_seed_verdict():
    s = _seed("l")
    del s["arms"]["l-bad"]
    rows = _keyed(s37_measurements({"s1": s, "s2": _seed("m")}, GATE))
    assert "eval.heldout_nelbo_delta_bad" not in rows
    assert rows["screen.arms_complete"]["measured"] == 2     # the WORST seed, not the mean
    assert rows["screen.arms_complete"]["verdict"] == "fail"


def test_an_arm_that_did_not_finish_is_dropped_at_load_rather_than_averaged_in(tmp_path):
    import json
    f = tmp_path / "s.json"
    f.write_text(json.dumps({"host": "x", "steps": 100, "arms": [
        _arm("x-ctl", {"optim.schedule_total_steps": "100"}, [1.0]),
        _arm("x-dead", {"optim.schedule_total_steps": "100"}, [9.9], rc=2),
    ]}), encoding="utf-8")
    assert sorted(load_seed(f)["arms"]) == ["x-ctl"]


def test_an_empty_screen_refuses_rather_than_passing_by_vacuity():
    with pytest.raises(ScreenError, match="vacuity"):
        s37_measurements({}, GATE)
