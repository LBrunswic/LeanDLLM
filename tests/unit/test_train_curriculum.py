"""`scmd.train.curriculum` on its own: the table's refusals, the family rule, the pure `phase_of`,
`phase_rows` over a hand-made module list, and the held-out `Trigger` fed synthetic rows.

The metric the trigger reads — `heldout_content_loss/<slice>` — is WP-C's and is produced by nothing
in this tree yet; the trigger consumes it through `observe(step, rows)` and these tests feed the
rows by hand. The stream and runner halves are in `test_train_loop.py` and `test_train_v5e.py`.

`unit` tier: no torch, no `$data_root`.
"""

from __future__ import annotations

import pytest

from scmd.train.curriculum import (
    FAMILIES,
    SLICE_OF_FAMILY,
    CurriculumError,
    CurriculumSpec,
    Trigger,
    module_root_v1,
    phase_of,
    phase_rows,
    phase_rows_sha,
)


def _table(**over) -> dict:
    d = {"enabled": True, "total_steps": 100,
         "phases": [{"name": "a", "add": ["init", "std"]},
                    {"name": "b", "add": ["mathlib"], "start_frac": 0.3},
                    {"name": "c", "add": ["flt", "ns_euler"], "start_frac": 0.7}]}
    d.update(over)
    return d


def _heldout(**over) -> dict:
    d = {"enabled": True, "total_steps": 100, "advance": "heldout", "patience": 2,
         "min_delta": 0.01,
         "phases": [{"name": "a", "add": ["init", "std"]},
                    {"name": "b", "add": ["mathlib"], "floor_frac": 0.2, "cap_frac": 0.5},
                    {"name": "c", "add": ["flt"], "floor_frac": 0.6, "cap_frac": 0.9}]}
    d.update(over)
    return d


# ── the family rule ──────────────────────────────────────────────────────────────────────────────
def test_module_root_v1_files_the_v6a_roots_and_refuses_the_rest():
    want = {"Mathlib": "mathlib", "P2M": "flt", "Definitions": "flt", "Theorems": "flt",
            "NavierStokes": "ns_euler", "NavierStokesLedger": "ns_euler", "Euler": "ns_euler",
            "EulerEquations": "ns_euler", "Init": "init", "Std": "std"}
    for root, fam in want.items():
        assert module_root_v1(root) == fam, root
    for root in ("Lean", "Batteries", "Aesop", "mathlib", "M0", ""):
        assert module_root_v1(root) is None, root
    spec = CurriculumSpec.from_mapping(_table())
    assert spec.family_of_module("Mathlib.Algebra.Group.Basic") == "mathlib"
    assert spec.family_of_module("P2M.Sol.S_FLT") == "flt"
    with pytest.raises(CurriculumError, match="mapped to no family"):
        spec.family_of_module("Batteries.Data.List")
    assert set(SLICE_OF_FAMILY) == set(FAMILIES)


def test_families_extend_the_rule_but_cannot_contradict_it():
    spec = CurriculumSpec.from_mapping(_table(families={"M0": "init", "Batteries": "std"}))
    assert spec.family_of_module("M0") == "init" and spec.family_of_module("Batteries.X") == "std"
    with pytest.raises(CurriculumError, match="contradicts module_root_v1"):
        CurriculumSpec.from_mapping(_table(families={"Mathlib": "flt"}))
    with pytest.raises(CurriculumError, match="not one of"):
        CurriculumSpec.from_mapping(_table(families={"M0": "lean"}))


# ── the table ────────────────────────────────────────────────────────────────────────────────────
def test_an_absent_or_disabled_table_is_the_inert_default():
    assert CurriculumSpec.from_mapping(None) == CurriculumSpec()
    assert not CurriculumSpec.from_mapping({"enabled": False}).enabled
    # Disabled, nothing is checked: a half-written table may sit in a config switched off.
    assert not CurriculumSpec.from_mapping({"enabled": False, "phases": []}).enabled


@pytest.mark.parametrize("over, msg", [
    ({"unknown": 1}, "unknown key"),
    ({"total_steps": 0}, "total_steps must be set"),
    ({"phases": [{"name": "a", "add": ["init"]}]}, "at least two"),
    ({"phases": [{"name": "a", "add": ["init"]}, {"name": "a", "add": ["std"], "start_frac": 0.5}]},
     "declared twice"),
    ({"phases": [{"name": "a", "add": ["init"]}, {"name": "b", "add": ["init"], "start_frac": 0.5}]},
     "already added"),
    ({"phases": [{"name": "a", "add": ["init"]}, {"name": "b", "add": [], "start_frac": 0.5}]},
     "adds no family"),
    ({"phases": [{"name": "a", "add": ["init"]}, {"name": "b", "add": ["lean"], "start_frac": 0.5}]},
     "not in"),
    ({"phases": [{"name": "a", "add": ["init"], "start_frac": 0.1},
                 {"name": "b", "add": ["std"], "start_frac": 0.5}]}, "phases\\[0\\]"),
    ({"phases": [{"name": "a", "add": ["init"]}, {"name": "b", "add": ["std"], "start_frac": 0.5},
                 {"name": "c", "add": ["flt"], "start_frac": 0.5}]}, "not after"),
    ({"phases": [{"name": "a", "add": ["init"]}, {"name": "b", "add": ["std"], "start_frac": 1.0}]},
     "at or past total_steps"),
    ({"phases": [{"name": "a", "add": ["init"]}, {"name": "b", "add": ["std"], "start_frac": 0.5,
                                                   "cap_frac": 0.9}]}, "never reads"),
    ({"phases": [{"name": "a", "add": ["init"]}, {"name": "b", "add": ["std"], "start_frac": 0.5,
                                                   "typo": 1}]}, "unknown key"),
    ({"advance": "epoch"}, "advance"),
    ({"family_rule": "module_root_v2"}, "family_rule"),
])
def test_a_malformed_schedule_table_is_refused(over, msg):
    with pytest.raises(CurriculumError, match=msg):
        CurriculumSpec.from_mapping(_table(**over))


@pytest.mark.parametrize("over, msg", [
    ({"patience": 0}, "patience"),
    ({"min_delta": -1.0}, "min_delta"),
    ({"phases": [{"name": "a", "add": ["init"]},
                 {"name": "b", "add": ["std"], "floor_frac": 0.6, "cap_frac": 0.5}]}, "floor_frac"),
    ({"phases": [{"name": "a", "add": ["init"]},
                 {"name": "b", "add": ["std"], "floor_frac": 0.2, "cap_frac": 0.5},
                 {"name": "c", "add": ["flt"], "floor_frac": 0.1, "cap_frac": 0.9}]},
     "must increase"),
    ({"phases": [{"name": "a", "add": ["init"]},
                 {"name": "b", "add": ["std"], "floor_frac": 0.2, "cap_frac": 0.5},
                 {"name": "c", "add": ["flt"], "floor_frac": 0.3, "cap_frac": 0.4}]}, "not after"),
    ({"phases": [{"name": "a", "add": ["init"]},
                 {"name": "b", "add": ["std"], "floor_frac": 0.2, "cap_frac": 0.5,
                  "start_frac": 0.3}]}, "never reads"),
    ({"phases": [{"name": "a", "add": ["init"]},
                 {"name": "b", "add": ["std"], "floor_frac": 0.2, "cap_frac": 0.5,
                  "watch": "temporal"}]}, "not a v6 slice"),
])
def test_a_malformed_heldout_table_is_refused(over, msg):
    with pytest.raises(CurriculumError, match=msg):
        CurriculumSpec.from_mapping(_heldout(**over))


def test_the_derived_steps_and_the_cumulative_family_sets():
    spec = CurriculumSpec.from_mapping(_table())
    assert spec.schedule_boundaries() == (30, 70)
    assert spec.families_of(0) == {"init", "std"}
    assert spec.families_of(1) == {"init", "std", "mathlib"}
    assert spec.families_of(2) == set(FAMILIES)
    held = CurriculumSpec.from_mapping(_heldout())
    assert held.floor_steps() == (0, 20, 60) and held.cap_steps() == (0, 50, 90)
    # The watched slice is the phase's NEWEST family's, `flt` reading `p2m`; `watch` overrides.
    assert held.metric_key(0) == "heldout_content_loss/std"
    assert held.metric_key(1) == "heldout_content_loss/mathlib"
    assert held.metric_key(2) == "heldout_content_loss/p2m"
    w = CurriculumSpec.from_mapping(_heldout(phases=[
        {"name": "a", "add": ["init", "std"], },
        {"name": "b", "add": ["mathlib"], "floor_frac": 0.2, "cap_frac": 0.5, "watch": "init"}]))
    assert w.metric_key(1) == "heldout_content_loss/init"
    # Rounding is half-up, not banker's: 0.125 x 100 = 12.5 -> 13, whatever `round` would say.
    r = CurriculumSpec.from_mapping(_table(phases=[
        {"name": "a", "add": ["init"]}, {"name": "b", "add": ["std"], "start_frac": 0.125},
        {"name": "c", "add": ["flt"], "start_frac": 0.375}]))
    assert r.schedule_boundaries() == (13, 38)
    assert r.resolved()["phases"][1] == {"name": "b", "add": ["std"], "start_frac": 0.125,
                                         "floor_frac": 0.0, "cap_frac": 0.0, "watch": "",
                                         "start_step": 0, "floor_step": 0, "cap_step": 0}


# ── absolute steps (r4 change #15): A8's caps are steps of the 1x budget under a 3x trunk ─────────
def test_a_phase_boundary_may_be_an_absolute_step_and_the_decks_a8_caps_parse():
    """`floor_step` / `cap_step` (and `start_step` in schedule mode) name an optimizer step of the
    run whatever `total_steps` is: A8's boundaries are r4's 2% / 10% and 20% / 50% of the 1x budget
    under a 3x trunk — on R19's whole-epoch schedule of the view the v6 configs pin (`epoch_schedule`
    over A0's own `data.n_examples`; the literals `configs/pilot40m-v6-curriculum.toml` carries are
    held to the same fractions by `test_train_v6_configs.py`) — and the last cap is at most half the
    1x budget, which is the documented rule: the 1x endpoint spends >= 50% of its budget on the full
    mixture."""
    from pathlib import Path

    from scmd.train.loop import epoch_schedule
    from scmd.train.run import RunSpec

    a0 = RunSpec.load(Path(__file__).resolve().parents[2] / "configs" / "pilot40m-v6.toml", ["seed=1"])
    sch = epoch_schedule(a0.n_examples, a0.micro_batch * a0.accum_steps)
    one_x, trunk = sch.read_1x, sch.read_3x
    assert trunk == 3 * one_x
    f1, c1, f2, c2 = round(0.02 * one_x), round(0.10 * one_x), round(0.20 * one_x), one_x // 2
    spec = CurriculumSpec.from_mapping(_heldout(total_steps=trunk, phases=[
        {"name": "p0", "add": ["init", "std"]},
        {"name": "p1", "add": ["mathlib"], "floor_step": f1, "cap_step": c1},
        {"name": "p2", "add": ["flt", "ns_euler"], "floor_step": f2, "cap_step": c2}]))
    assert spec.total_steps == trunk
    assert spec.floor_steps() == (0, f1, f2) and spec.cap_steps() == (0, c1, c2)
    assert one_x - spec.cap_steps()[-1] >= one_x / 2, "the full mixture holds >= 50% of the 1x budget"
    # the same boundaries as fractions of the TRUNK would be 3x what the deck means
    frac = CurriculumSpec.from_mapping(_heldout(total_steps=trunk, phases=[
        {"name": "p0", "add": ["init", "std"]},
        {"name": "p1", "add": ["mathlib"], "floor_frac": 0.02, "cap_frac": 0.1},
        {"name": "p2", "add": ["flt", "ns_euler"], "floor_frac": 0.2, "cap_frac": 0.5}]))
    assert frac.cap_steps() == (0, round(0.1 * trunk), round(0.5 * trunk)) != spec.cap_steps()
    r = spec.resolved()["phases"][2]
    assert (r["floor_step"], r["cap_step"], r["floor_frac"], r["cap_frac"]) == (f2, c2, 0.0, 0.0)
    # schedule mode takes `start_step` the same way, and the two spellings mix across phases
    sched = CurriculumSpec.from_mapping(_table(total_steps=trunk, phases=[
        {"name": "a", "add": ["init", "std"]},
        {"name": "b", "add": ["mathlib"], "start_step": c1},
        {"name": "c", "add": ["flt", "ns_euler"], "start_frac": 0.5}]))
    assert sched.schedule_boundaries() == (c1, round(0.5 * trunk))
    assert phase_of(c1, sched.schedule_boundaries()) == 0
    assert phase_of(c1 + 1, sched.schedule_boundaries()) == 1


@pytest.mark.parametrize("over, msg", [
    ({"phases": [{"name": "a", "add": ["init"]},
                 {"name": "b", "add": ["std"], "floor_frac": 0.2, "floor_step": 20, "cap_frac": 0.5}]},
     "both floor_frac and floor_step"),
    ({"phases": [{"name": "a", "add": ["init"]},
                 {"name": "b", "add": ["std"], "floor_step": 20, "cap_step": 50, "cap_frac": 0.5}]},
     "both cap_frac and cap_step"),
    ({"phases": [{"name": "a", "add": ["init"]},
                 {"name": "b", "add": ["std"], "floor_step": -1, "cap_step": 50}]}, "non-negative"),
    ({"phases": [{"name": "a", "add": ["init"]},
                 {"name": "b", "add": ["std"], "floor_step": 2.5, "cap_step": 50}]}, "non-negative integer"),
    ({"phases": [{"name": "a", "add": ["init"]},
                 {"name": "b", "add": ["std"], "floor_step": 60, "cap_step": 50}]}, "must lie in"),
    ({"phases": [{"name": "a", "add": ["init"]},
                 {"name": "b", "add": ["std"], "floor_step": 20, "cap_step": 100}]}, "at or past total_steps"),
    ({"phases": [{"name": "a", "add": ["init"]},
                 {"name": "b", "add": ["std"], "floor_step": 20, "cap_step": 50, "start_step": 10}]},
     "never reads"),
    ({"phases": [{"name": "a", "add": ["init"], "cap_step": 10},
                 {"name": "b", "add": ["std"], "floor_step": 20, "cap_step": 50}]}, "phase 0"),
])
def test_a_malformed_absolute_step_phase_is_refused(over, msg):
    with pytest.raises(CurriculumError, match=msg):
        CurriculumSpec.from_mapping(_heldout(**over))


def test_a_schedule_phase_refuses_heldout_step_keys_and_the_fraction_step_mix():
    with pytest.raises(CurriculumError, match="never reads"):
        CurriculumSpec.from_mapping(_table(phases=[
            {"name": "a", "add": ["init"]}, {"name": "b", "add": ["std"], "start_frac": 0.5, "cap_step": 70}]))
    with pytest.raises(CurriculumError, match="both start_frac and start_step"):
        CurriculumSpec.from_mapping(_table(phases=[
            {"name": "a", "add": ["init"]}, {"name": "b", "add": ["std"], "start_frac": 0.5, "start_step": 50}]))


# ── phase_of ─────────────────────────────────────────────────────────────────────────────────────
def test_phase_of_counts_boundaries_strictly_below_the_step():
    """Boundary `b` is the LAST step of its phase; `b + 1` is the first of the next."""
    b = (30, 70)
    assert [phase_of(s, b) for s in (0, 1, 29, 30, 31, 69, 70, 71, 100, 10_000)] == \
        [0, 0, 0, 0, 1, 1, 1, 2, 2, 2]
    assert phase_of(5, ()) == 0


# ── phase_rows ───────────────────────────────────────────────────────────────────────────────────
def test_phase_rows_selects_cumulative_sorted_universe_rows_by_module_family():
    spec = CurriculumSpec.from_mapping(_table(families={"M0": "init", "M1": "mathlib",
                                                        "M2": "flt"}, phases=[
        {"name": "a", "add": ["init"]}, {"name": "b", "add": ["mathlib"], "start_frac": 0.3},
        {"name": "c", "add": ["flt"], "start_frac": 0.7}]))
    modules = ["M0", "M1", "M2"]
    module_of_row = [i % 3 for i in range(12)]
    universe = [11, 7, 0, 3, 4, 8, 10, 1]                  # unsorted, a held-out complement
    rows = phase_rows(spec, modules, module_of_row, universe)
    assert rows == ((0, 3), (0, 1, 3, 4, 7, 10), (0, 1, 3, 4, 7, 8, 10, 11))
    assert phase_rows(spec, modules, module_of_row, None)[0] == (0, 3, 6, 9)
    assert phase_rows_sha(rows) != phase_rows_sha(rows[:2]) and len(phase_rows_sha(rows)) == 64
    # Only universe rows are classified: an unmapped module on a held-out row is not an error.
    assert phase_rows(spec, modules + ["Lean"], module_of_row + [3], universe) == rows
    with pytest.raises(CurriculumError, match="mapped to no family"):
        phase_rows(spec, modules + ["Lean"], module_of_row + [3], universe + [12])
    # Every phase non-empty; every family in the universe added by some phase.
    with pytest.raises(CurriculumError, match="selects 0 universe rows"):
        phase_rows(spec, modules, module_of_row, [1, 2, 4])
    two = CurriculumSpec.from_mapping(_table(families={"M0": "init", "M1": "mathlib",
                                                       "M2": "flt"}, phases=[
        {"name": "a", "add": ["init"]}, {"name": "b", "add": ["mathlib"], "start_frac": 0.5}]))
    with pytest.raises(CurriculumError, match=r"families \['flt'\] that no phase adds"):
        phase_rows(two, modules, module_of_row, universe)


# ── the trigger, on synthetic rows ───────────────────────────────────────────────────────────────
def _feed(t: Trigger, series, key: str, start: int = 1):
    """`series[i]` is the metric at step `start + i`. Returns `[(step, boundary, reason)]`."""
    out = []
    for i, v in enumerate(series):
        adv = t.observe(start + i, {key: v})
        if adv is not None:
            out.append((start + i, adv.boundary, adv.reason))
    return out


def test_the_trigger_fires_after_patience_reads_without_a_min_delta_improvement():
    spec = CurriculumSpec.from_mapping(_heldout())                # floor 20, cap 50, patience 2
    t = Trigger(spec)
    assert t.boundaries() == (50, 90), "undecided: the caps"
    # Reads before the floor are ignored outright (no best is set). From 20: 1.0 (best), 0.995
    # (not by 0.01: stall 1), 0.98 (improves: best, stall 0), 0.979 (stall 1), 0.975 (stall 2 ->
    # fire at step 24).
    series = [0.5] * 19 + [1.0, 0.995, 0.98, 0.979, 0.975]
    assert _feed(t, series, "heldout_content_loss/std") == [(24, 24, "trigger")]
    assert t.boundaries() == (24, 90)
    d = t.as_dict()
    assert d["decided"] == [{"phase": 1, "boundary": 24, "reason": "trigger",
                             "metric": "heldout_content_loss/std", "value": 0.975, "best": 0.98}]
    assert d["best"] is None and d["stall"] == 0, "reset at the phase start"
    # Phase 1 reads `mathlib`, from its floor 60; the std row is now irrelevant.
    assert _feed(t, [1.0] * 40, "heldout_content_loss/std", start=25) == []
    assert t.n_missing == 5, "steps 60..64 carried no mathlib row"
    assert _feed(t, [1.0, 1.0, 1.0], "heldout_content_loss/mathlib", start=65) == [(67, 67, "trigger")]
    assert t.boundaries() == (24, 67)
    assert t.observe(99, {"heldout_content_loss/p2m": 0.1}) is None, "the last phase never advances"


def test_the_cap_forces_a_boundary_and_a_late_observer_records_it_as_forced():
    spec = CurriculumSpec.from_mapping(_heldout())
    t = Trigger(spec)
    # Always improving: never a stall; the cap fires at step 50 (reason "cap").
    improving = [1.0 - 0.02 * i for i in range(50)]
    assert _feed(t, improving, "heldout_content_loss/std") == [(50, 50, "cap")]
    assert t.as_dict()["decided"][0]["reason"] == "cap"
    # A trigger nobody observed until step 95 (the evaluator died at step 1): both phases were
    # entered on their caps by the stream; the catch-up writes them down as "cap".
    late = Trigger(spec)
    assert late.observe(95, {}) is None
    assert [(d["phase"], d["boundary"], d["reason"]) for d in late.as_dict()["decided"]] == \
        [(1, 50, "cap"), (2, 90, "cap")]


def test_the_trigger_round_trips_and_refuses_a_boundary_the_config_has_no_phase_for():
    spec = CurriculumSpec.from_mapping(_heldout())
    t = Trigger(spec)
    _feed(t, [0.5] * 19 + [1.0, 1.0, 1.0], "heldout_content_loss/std")
    assert t.boundaries() == (22, 90)
    t.observe(60, {"heldout_content_loss/mathlib": 0.7})
    assert t.best == 0.7 and t.stall == 0
    back = Trigger.from_dict(spec, t.as_dict())
    assert back.as_dict() == t.as_dict() and back.boundaries() == t.boundaries()
    assert back.best == 0.7
    with pytest.raises(CurriculumError, match="phases 0..2"):
        Trigger.from_dict(spec, {"decided": [{"phase": 3, "boundary": 95}]})
    with pytest.raises(CurriculumError, match="not after"):
        Trigger.from_dict(spec, {"decided": [{"phase": 1, "boundary": 60},
                                             {"phase": 2, "boundary": 55}]})
    with pytest.raises(CurriculumError, match="heldout mode"):
        Trigger(CurriculumSpec.from_mapping(_table()))


# ── ruling R2 (2026-10-20): the union key and a relative min_delta ──────────────────────────────────
def test_watch_union_reads_the_bare_union_row_for_every_advance():
    from scmd.train.curriculum import WATCH_UNION
    spec = CurriculumSpec.from_mapping(_heldout(watch="union"))
    assert spec.watch == WATCH_UNION
    assert [spec.metric_key(p) for p in range(3)] == ["heldout_content_loss"] * 3
    t = Trigger(spec)
    # a slice row is not the union: it is MISSING for this rule, never read in its place
    assert t.observe(20, {"heldout_content_loss/std": 1.0}) is None and t.n_missing == 1
    series = [1.0, 0.995, 0.994]                 # patience 2, min_delta 0.01 absolute
    out = [t.observe(21 + i, {"heldout_content_loss": v}) for i, v in enumerate(series)]
    assert [a.boundary for a in out if a] == [23] and out[-1].metric == "heldout_content_loss"
    # resolved() carries the key only when set, so a pre-R2 table resolves exactly as before
    assert spec.resolved()["watch"] == "union"
    assert "watch" not in CurriculumSpec.from_mapping(_heldout()).resolved()
    assert "delta" not in CurriculumSpec.from_mapping(_heldout()).resolved()


@pytest.mark.parametrize("over, msg", [
    ({"watch": "mathlib"}, "watch"),
    ({"delta": "percent"}, "delta"),
    ({"delta": "relative", "min_delta": 1.0}, "must be < 1"),
    ({"watch": "union", "phases": [{"name": "a", "add": ["init"]},
                                   {"name": "b", "add": ["std"], "floor_frac": 0.2, "cap_frac": 0.5,
                                    "watch": "init"}]}, "one rule decides every advance"),
])
def test_a_malformed_union_or_delta_key_is_refused(over, msg):
    with pytest.raises(CurriculumError, match=msg):
        CurriculumSpec.from_mapping(_heldout(**over))


def test_watch_and_delta_are_heldout_keys():
    for k, v in (("watch", "union"), ("delta", "relative")):
        with pytest.raises(CurriculumError, match="never reads"):
            CurriculumSpec.from_mapping(_table(**{k: v}))


def test_a_relative_min_delta_is_a_fraction_of_the_best_read():
    """`delta = "relative"`: a read improves when `value < best x (1 - min_delta)`; the same 0.01
    absolute would be 1% at loss 1.0 and 0.4% at 2.5. Default `absolute` is the original rule."""
    rel = CurriculumSpec.from_mapping(_heldout(delta="relative", min_delta=0.01))
    ab = CurriculumSpec.from_mapping(_heldout(min_delta=0.01))
    assert rel.improves(2.47, 2.5) and not rel.improves(2.48, 2.5)        # 1.2% / 0.8%
    assert ab.improves(2.48, 2.5) and not ab.improves(2.491, 2.5)         # 0.02 / 0.009 absolute
    assert rel.improves(5.0, None) and ab.improves(5.0, None)
    assert rel.resolved()["delta"] == "relative"


def test_a_heldout_cadence_that_cannot_fire_in_a_phase_window_is_refused():
    """V09-05: `[eval]` off is refused because every boundary would fall on its cap; the same state
    reached through the CADENCE was admitted. A8 (patience 3): the shipped 1,000 loads; A0's 5,000
    leaves phase 1's window (R19's re-derivation on the pinned view: [4,969, 24,846) on v6b, [5,005,
    25,024) on v6a) exactly patience + 1 = 4 reads, and the real `Trigger` fed a flat loss at that
    cadence fires on the 4th (20,000 on v6b, 25,000 on v6a) — the rule the guard counts; 10,000 (2
    reads) and 50,000 (none) are refused at load, as A8's header invites `--set eval.every_steps=…`."""
    from pathlib import Path

    from scmd.train import run as R

    a8 = Path(__file__).resolve().parents[2] / "configs" / "pilot40m-v6-curriculum.toml"
    assert R.RunSpec.load(a8).eval_spec.every_steps == 1000
    cs = R.RunSpec.load(a8, ["eval.every_steps=5000"]).curriculum_spec
    t = Trigger(cs)
    fired = [adv.boundary for k in range(5000, 30000, 5000)
             if (adv := t.observe(k, {cs.metric_key(0): 1.0})) is not None]
    window = [k for k in range(5000, cs.cap_steps()[1], 5000) if k >= cs.floor_steps()[1]]
    assert cs.patience == 3 and len(window) == cs.patience + 1
    assert fired == [window[cs.patience]] and cs.floor_steps()[1] < 10000
    for every, reads in ((10000, 2), (50000, 0)):
        with pytest.raises(R.RunError, match=rf"phases\[1\] .* puts {reads} read\(s\)"):
            R.RunSpec.load(a8, [f"eval.every_steps={every}"])
