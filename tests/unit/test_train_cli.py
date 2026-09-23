"""M5's measurement command, and the two things that make it evidence rather than a transcript.

`[S11]` declares three `required_measurements` and `tools/scoreboard.py` refuses `green` when one is
absent, so S11 was suite-green and un-emittable until `scmd/train/cli.py` existed (GAP-M5-003). The
gap that asked for the file called the work "transcription", and the risk in that word is the whole
subject of this suite: a command that PRINTS numbers a test once computed makes the committed report
a record of a past run, not a statement about the code. Every figure is therefore recomputed from
`scmd.train.{loop,ema}` at call time, and the tests below pin the two properties that follow.

The expensive third measurement — `resume_bitwise`, which spawns three interpreters — is exercised by
`tests/unit/test_train_loop.py` and by the command itself. Duplicating it here would put minutes into
the `unit` tier's 90-second budget to re-check a subprocess harness that already has a test.
"""

from __future__ import annotations

import pytest

torch = pytest.importorskip("torch")

from scmd.train.cli import (  # noqa: E402
    ACCUM_SPLIT,
    EMA_STEPS,
    _resume_perf,
    accum_rel_l2,
    build_parser,
    ema_rel_err,
    resume_bitwise,
    s11_measurements,
)

GATE = {"accum_rel_l2_max_fp32": 1e-5, "ema_rel_err_max": 1e-6, "resume_bitwise": True}


def test_the_accumulation_figure_is_computed_and_not_a_stored_constant():
    """Two calls at different seeds must differ, and both must clear the bound.

    A transcribed constant passes every assertion about its value and none about its provenance.
    Changing the seed is the cheapest input the figure must actually respond to.
    """
    a, b = accum_rel_l2(seed=0), accum_rel_l2(seed=1)
    assert a["rel_l2"] != b["rel_l2"], "the figure does not depend on its input — it is a constant"
    assert max(a["rel_l2"], b["rel_l2"]) <= GATE["accum_rel_l2_max_fp32"]
    assert a["split"] == list(ACCUM_SPLIT) == [10, 90], "the gate names these counts by number"


def test_the_accumulation_split_is_unequal_because_equal_counts_certify_the_bug():
    """`[S11]`'s `do_not_proceed_if` names 10 vs 90, and the reason is that `loss / accum_steps` is
    a mean of means: exact when the denominators match, off by O(1) when they do not. A 50/50
    default here would make the command green against a broken accumulator."""
    assert ACCUM_SPLIT[0] != ACCUM_SPLIT[1]


def test_the_ema_figure_reports_both_regimes():
    """One `n` would hide which regime was measured. An fp32 shadow's error GROWS with `n` — it
    decays only by `d` and plateaus near `eps/(1-d)` — so a small-`n` figure alone would have made
    fp32 look adequate, which is exactly the reading `ema.SHADOW_DTYPE = float64` exists to refuse."""
    out = ema_rel_err()
    assert sorted(int(k) for k in out["by_n"]) == sorted(EMA_STEPS)
    assert len(EMA_STEPS) >= 2 and max(EMA_STEPS) >= 20 * min(EMA_STEPS)
    assert out["worst"] == max(out["by_n"].values())
    assert out["worst"] <= GATE["ema_rel_err_max"]


def test_a_missing_measurement_produces_no_row_rather_than_a_passing_one():
    """`--skip-resume` must yield an INCOMPLETE report, never a green one.

    `scoreboard.py` computes `green` from the declared measurements being PRESENT, so a row emitted
    with a default value would turn a stage that measured nothing into a stage that passed. The
    command drops the row instead, and this is what keeps that true.
    """
    rows = s11_measurements({"host": "h", "accum": accum_rel_l2(), "ema": ema_rel_err()}, GATE)
    keys = {r["key"] for r in rows}
    assert "train.resume_bitwise" not in keys
    assert keys == {"train.accum_rel_l2", "train.ema_rel_err"}


def test_a_failing_row_is_reported_as_failing():
    """The rows carry a verdict computed against the gate, so a tightened bound turns them red —
    the command must not be able to report a pass it did not earn."""
    strict = {**GATE, "accum_rel_l2_max_fp32": 1e-30, "ema_rel_err_max": 1e-30}
    rows = s11_measurements({"host": "h", "accum": accum_rel_l2(), "ema": ema_rel_err()}, strict)
    assert all(r["verdict"] == "fail" for r in rows), [r["verdict"] for r in rows]


def test_every_row_names_the_gate_key_it_is_judged_against():
    """A row whose prose does not say what it is compared to is a number a later reader has to
    re-derive. Both rows quote their own bound's reasoning, and the resume row names its mechanism."""
    rows = s11_measurements({"host": "node1", "accum": accum_rel_l2(), "ema": ema_rel_err()}, GATE)
    by_key = {r["key"]: r for r in rows}
    assert "10 against 90" in by_key["train.accum_rel_l2"]["source"]
    assert "float64" in by_key["train.ema_rel_err"]["source"]
    assert all("[node1]" in r["source"] for r in rows), "the host must travel with the figure"


# ── the adopted stack reaches the resume probe (WORK_REVIEW WR-65) ────────────────────────────────
@pytest.mark.needs_accelerator
def test_the_resume_probe_can_be_taken_under_the_adopted_stack():
    """`[S9.thresholds].impl_must_pass_s11_resume`, which names its own reason: *"fusion changes
    reduction order, so bitwise resume is not implied by equivalence and must be re-demonstrated."*

    Until 2026-08-04 there was nothing to re-demonstrate it WITH. `_LOOP_SCRIPT` built the model
    with `build(args.tier)` and neither `compile` nor `flex` occurred anywhere in this module, so
    the condition could not be satisfied by any invocation — while both switches were ON in
    `configs/{pilot40m,main150m}.toml`, i.e. in every run the guarantee exists for.

    Compile only, and on the CPU: `flex_attention` refuses a non-CUDA device by design, so the flex
    half of the pair is a node1 measurement. This asserts the wiring and the property it carries —
    **bitwise resume holds under `torch.compile`**, 0 of 287 tensors differing [m].
    """
    r = resume_bitwise(total=8, device="cpu", tier="perm", compile_model=True)
    assert r["compile_model"] is True and r["flex_cross_attention"] is False
    assert r["bitwise"] is True, r
    assert r["n_differing"] == 0, r["first_differing"]


def test_the_resume_row_says_which_program_it_measured():
    """A resume measured on the bare model reads identically to one measured under `torch.compile`,
    and only the second is the guarantee P5 committed to now that both switches ship on. Silence is
    never the ambiguous case: all three states are named."""
    say = lambda **kw: _resume_perf({"compile_model": False, "flex_cross_attention": False, **kw})
    assert "ADOPTED STACK" in say(compile_model=True, flex_cross_attention=True)
    assert "UNOPTIMISED" in say()
    assert "PARTIAL" in say(compile_model=True)


def test_s11_gate_exposes_both_switches_and_defaults_them_off():
    """Off by default so an invocation that passes nothing reproduces the committed
    `train.resume_bitwise` row, which was taken on the bare path and stays valid about it."""
    ap = build_parser()
    ns = ap.parse_args(["s11-gate"])
    assert ns.compile_model is False and ns.flex_cross_attention is False
    ns = ap.parse_args(["s11-gate", "--compile-model", "--flex-cross-attention"])
    assert ns.compile_model is True and ns.flex_cross_attention is True


# ══ [S16]'s pre-registration of R4 ═══════════════════════════════════════════════════════════════
def _store(tmp_path):
    from scmd.train.metrics import MetricStore

    return MetricStore(tmp_path / "m.sqlite3", runs_root=tmp_path / "runs")


def test_r4_is_declared_as_three_comparisons_one_per_split(tmp_path, gates):
    """FOUR R4 conditions, THREE comparison rows, and the arithmetic is not the reason.

    A `comparison` is an arm-vs-arm decision. Condition 1 (deps-removed) is a ratio within ONE arm,
    and condition 4 (shuffle invariance) is a per-arm validity reading — and `queries._r4_state`
    fires R4 on any `b_wins`, so filing condition 4 here would let an AR arm that happened to be
    more shuffle-stable read as "R4 fires", which `[S17]`'s clause never says.
    """
    from scmd.common.schemas import SPLITS
    from scmd.train.cli import declare_r4

    store = _store(tmp_path)
    try:
        rows = declare_r4(store, arm_a="a", arm_b="b", git_sha="deadbeef")
    finally:
        store.close()
    assert [r["name"] for r in rows] == [f"r4_pass1_{s}" for s in SPLITS]
    assert [r["metric"] for r in rows] == [f"pass@1/{s}" for s in SPLITS]
    assert all(r["arm_a"] == "a" and r["arm_b"] == "b" for r in rows)
    assert all(r["verdict"] == "undecided" for r in rows), \
        "`undecided` is the absence of a verdict; `inconclusive` is one, and neither is set here"


def test_the_declared_rule_is_read_from_gates_toml_and_never_typed_here(tmp_path, gates):
    """A pre-registration whose numbers are a second copy of the gate file can drift from it, and
    then neither is the rule. Condition 3's floor rides on `novel_premises` and nowhere else."""
    import json

    from scmd.train.cli import declare_r4

    t = gates["S17"]["thresholds"]
    store = _store(tmp_path)
    try:
        rows = {r["name"]: json.loads(r["rule_json"]) for r in
                declare_r4(store, arm_a="a", arm_b="b", git_sha="x")}
    finally:
        store.close()
    for rule in rows.values():
        assert rule["mcnemar_p_max"] == t["mcnemar_p_max"]
        assert rule["pass1_gap_pp_min"] == t["pass1_gap_pp_min"]
        assert rule["n_samples"] == t["n_samples"] and rule["n_theorems_min"] == t["n_theorems_min"]
        assert rule["repair_rounds_headline"] == t["repair_rounds_headline"]
    assert rows["r4_pass1_novel_premises"]["novel_premises_gap_pp_min"] == \
        t["novel_premises_gap_pp_min"]
    assert "novel_premises_gap_pp_min" not in rows["r4_pass1_file"], \
        "§7.3's floor is about that split; attaching it to `file` would gate the wrong thing"


def test_the_rule_may_be_declared_against_runs_that_do_not_exist_yet(tmp_path):
    """This is the whole mechanism. `run_id` is minted `<tier>-<arm>-<stamp>-<git8>-<cfg8>`, so
    S17's ids are unpredictable at S16 — and a rule declared after its runs finish is "choosing the
    rule that gives the answer you have already seen". `declare_comparison` refuses only a FINISHED
    run, so naming ids that do not exist is exactly how the rule gets to precede the runs."""
    from scmd.train.cli import R4_ARM_A, R4_ARM_B, declare_r4

    store = _store(tmp_path)
    try:
        assert store.run(R4_ARM_A) is None, "the fixture must not already contain the S17 runs"
        rows = declare_r4(store, arm_a=R4_ARM_A, arm_b=R4_ARM_B, git_sha="x")
        assert len(rows) == 3
    finally:
        store.close()


def test_redeclaring_the_same_rule_is_idempotent_and_a_changed_one_is_refused(tmp_path):
    """`rule_sha` is what makes this a pre-registration rather than a note."""
    from scmd.train.metrics import PreRegistration
    from scmd.train.cli import declare_r4

    store = _store(tmp_path)
    try:
        first = declare_r4(store, arm_a="a", arm_b="b", git_sha="x")
        again = declare_r4(store, arm_a="a", arm_b="b", git_sha="y")
        assert [r["declared_at"] for r in first] == [r["declared_at"] for r in again]
        assert [r["rule_sha"] for r in first] == [r["rule_sha"] for r in again]

        with pytest.raises(PreRegistration, match="different rule"):
            store.declare_comparison("r4_pass1_file", arm_a="a", arm_b="b", metric="pass@1/file",
                                     rule={"mcnemar_p_max": 0.99}, git_sha="x")
    finally:
        store.close()


def test_declaring_against_a_finished_run_is_refused(tmp_path):
    """The failure the table exists to make impossible, exercised rather than asserted about."""
    from scmd.train.metrics import PreRegistration
    from scmd.train.cli import declare_r4

    from scmd.train.metrics import RunProvenance

    store = _store(tmp_path)
    try:
        store.open_run(RunProvenance(
            run_id="a", arm="scmd", tier="pilot40m", corpus_id="9831f3a0501bc66a",
            config_hash="cfg0", tokenizer_id="ms16k", shard_manifest_sha="sha0",
            git_sha="a" * 40, git_dirty=False, host="hyperlolipop", clip_norm=1.0))
        store.finish_run("a", status="finished")
        with pytest.raises(PreRegistration, match="finished"):
            declare_r4(store, arm_a="a", arm_b="b", git_sha="x")
    finally:
        store.close()
