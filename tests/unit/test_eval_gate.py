"""`[S15]`'s measurement pass: the rows it takes, and — more importantly — the ones it refuses to.

The load-bearing test in this file is `test_a_pass_without_lean_omits_the_two_required_rows`.
`[S15]`'s `do_not_proceed_if` is the gold-proof oracle being below 1.000, and the cheapest way to
neutralise it is to emit the key with a placeholder so `scoreboard.py`'s required-measurement check
is satisfied. That would render the stage green with the clause never evaluated. A missing key is
the honest state and `INCOMPLETE` is its name.
"""

from __future__ import annotations

import json

import pytest

from scmd.eval import gate as G

pytestmark = pytest.mark.cpu_int


@pytest.fixture(scope="module")
def gold_rows(repo):
    path = repo / "tests" / "fixtures" / "gold_oracle.jsonl"
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


@pytest.fixture(scope="module")
def tok16k():
    from scmd.tok.hf import LeanTokenizer

    return LeanTokenizer.from_artifact("ms16k")


@pytest.fixture(scope="module")
def thresholds(gates):
    return gates["S15"]["thresholds"]


@pytest.fixture(scope="module")
def cpu_detail(gold_rows, tok16k):
    """Every row this host can take, computed ONCE. The arm probe trains nothing but does build a
    tiny `Scmd` and round-trip a checkpoint, so it is not free."""
    return {"host": "test",
            "render": G.render_roundtrip(gold_rows, tokenizer=tok16k, vocab_size=G.TOKENIZER_V),
            "floor": G.stage1_floor(gold_rows),
            "naive": G.naive_estimator(),
            "arms": G.ablation_arms(n=2)}


# ══ what the pass refuses to invent ══════════════════════════════════════════════════════════════
def test_a_pass_without_lean_omits_the_two_required_rows(cpu_detail, thresholds):
    """`gates.toml` declares `eval.gold_oracle_pass1` and `eval.verify_per_s` as
    `required_measurements`, and `scoreboard.py` turns an absent one into INCOMPLETE.

    A placeholder row — even one verdicted `fail` or labelled `not-measured` — would satisfy the
    required-measurement check and let the stage be emitted with its `do_not_proceed_if` never
    evaluated. That clause is what says whether every pass@k number afterwards measures the model.
    """
    keys = {m["key"] for m in G.s15_measurements(cpu_detail, thresholds)}
    assert "eval.gold_oracle_pass1" not in keys
    assert "eval.verify_per_s" not in keys
    assert "eval.corrupted_gold_pass1" not in keys


def test_the_lean_rows_appear_exactly_when_their_detail_does(thresholds):
    """The other half: a present detail key must produce its row, or a REPL pass that ran would
    report nothing and the stage would be INCOMPLETE for a reason nobody could see."""
    detail = {"oracle": {"rate": 1.0, "n": 200, "n_verified": 200, "by_status": {"ok": 200},
                         "wall_s": 300.0, "n_recycles": 3},
              "corrupted": {"rate": 0.0, "n": 200, "n_verified": 0, "by_status": {"incorrect": 200},
                            "wall_s": 280.0},
              "throughput": {"per_s": 9.1, "n": 200, "wall_s": 22.0, "workers": 16}}
    rows = {m["key"]: m for m in G.s15_measurements(detail, thresholds)}
    assert set(rows) == {"eval.gold_oracle_pass1", "eval.corrupted_gold_pass1",
                         "eval.verify_per_s",
                         # pre-registered by [S15.thresholds] oracle_fail_by_mechanism_report_only:
                         # the emission prints the decomposition, one row per mechanism plus
                         # `other` so no failure hides in an unnamed bucket
                         "eval.oracle_fail_keyword_head", "eval.oracle_fail_misresolution",
                         "eval.oracle_fail_misranged_ident", "eval.oracle_fail_other"}
    assert all(r["verdict"] == "pass" for r in rows.values())
    assert all(rows[k]["measured"] == 0 for k in rows if k.startswith("eval.oracle_fail_"))


def test_an_oracle_below_one_fails_the_row_with_no_tolerance(thresholds):
    """`gold_oracle_pass1 = 1.0` and `plan/P7-eval/objective.md` says why it is a `do_not_proceed_if`
    and not a threshold with a tolerance: 199 of 200 is a harness measurement, not a good score."""
    detail = {"oracle": {"rate": 0.995, "n": 200, "n_verified": 199,
                         "by_status": {"ok": 199, "inadmissible": 1}, "wall_s": 300.0}}
    row = G.s15_measurements(detail, thresholds)[0]
    assert row["verdict"] == "fail"


def test_a_corrupted_proof_that_verifies_fails_the_negative_row(thresholds):
    """An oracle that cannot say no is not evidence. `corrupted_gold_pass1 = 0.0`."""
    detail = {"corrupted": {"rate": 0.01, "n": 200, "n_verified": 2, "by_status": {"ok": 2},
                            "wall_s": 1.0}}
    assert G.s15_measurements(detail, thresholds)[0]["verdict"] == "fail"


def test_verify_throughput_groups_by_consecutive_header_and_preserves_order(gold_rows):
    """GAP-M7-002's implementation contract, at the piece a REPL-free host can hold.

    One pool job per CONSECUTIVE same-header run in `prepare_targets` order, with a dict keyed by
    header refused: it would coalesce distinct files sharing a header string and destroy the order
    the cache depends on.

    The headers here are FABRICATED, and the note that costs nothing to write and something to
    rediscover: on real data every group is one target, because a header is the file cut AT the
    declaration, so two targets in one file never share one (measured at [S15]: 200 targets, 200
    groups). The amortisation the 8.0/s budget rests on is therefore the one inside a job — one
    environment, `candidates_per_target` checks — which is the campaign's own shape.
    """
    rows = G._oracle_rows([{**r, "header": f"import H{i // 3}"}
                           for i, r in enumerate(gold_rows[:12])])
    groups = G._header_groups(rows)
    assert [len(g) for g in groups] == [3, 3, 3, 3]
    flat = [r.spec.decl for g in groups for r in g]
    assert flat == [r.spec.decl for r in rows], "grouping must not reorder targets"
    # Two files with the SAME header string stay two jobs — adjacency, not identity, is the key.
    rows2 = G._oracle_rows([{**gold_rows[0], "header": "import A"},
                            {**gold_rows[1], "header": "import B"},
                            {**gold_rows[2], "header": "import A"}])
    assert [len(g) for g in G._header_groups(rows2)] == [1, 1, 1]


def test_the_oracle_rows_carry_the_fixtures_used_constants_or_none(gold_rows):
    """[S15]'s configuration-difference clause: the oracle must run `dep_occurrences` with the
    SAME inputs `scmd.data.build` passes. A row without the key stays `None` — never an empty set,
    which would claim elaborator knowledge nobody has (build.py's own convention)."""
    with_u = dict(gold_rows[0], used_constants=["Nat.succ"], header="h")
    without = {k: v for k, v in dict(gold_rows[1], header="h").items()
               if k != "used_constants"}
    rows = G._oracle_rows([with_u, without])
    assert rows[0].used_constants == ("Nat.succ",)
    assert rows[1].used_constants is None
    assert G._used_of(with_u) == ("Nat.succ",) and G._used_of(without) is None


# ══ the rows this host CAN take ══════════════════════════════════════════════════════════════════
def test_the_render_half_of_the_oracle_is_exact_on_every_committed_gold_proof(cpu_detail):
    """A joint assertion about `dep_occurrences`, `gold_labels`, `render_proof` and the codec. Below
    1.0 the oracle would fail for a reason having nothing to do with Lean."""
    r = cpu_detail["render"]
    assert r["n"] == 200 and r["n_exact"] == 200 and r["frac"] == 1.0, r["failures"]


def test_the_naive_estimator_is_refused_at_all_three_enforcement_points(cpu_detail, thresholds):
    """`plan/P7-eval/caveats.md` §2 asks for three, and the third — the store — is the one a
    campaign actually writes through, so it is measured against a real store rather than read off
    the source."""
    nv = cpu_detail["naive"]
    assert nv["call_site_raises"] and nv["naive_returns_object"] and nv["store_refuses"]
    assert not nv["store_accepted_a_naive_row"]
    row = next(m for m in G.s15_measurements(cpu_detail, thresholds)
               if m["key"] == "eval.naive_estimator_in_passk_rows")
    assert row["verdict"] == "pass" and row["measured"] == 0


def test_a_store_that_accepted_a_naive_row_would_fail_the_row(cpu_detail, thresholds):
    """THE ANTI-VACUITY CHECK. The row is worth nothing if it passes whatever the store does."""
    broken = dict(cpu_detail, naive=dict(cpu_detail["naive"], store_refuses=False,
                                         store_accepted_a_naive_row=True))
    row = next(m for m in G.s15_measurements(broken, thresholds)
               if m["key"] == "eval.naive_estimator_in_passk_rows")
    assert row["verdict"] == "fail"


def test_the_five_arms_run_end_to_end_from_a_minted_checkpoint(cpu_detail):
    """`plan/P7-eval/objective.md`'s exit criterion. `ckpt_tiny` does not exist yet, so the pass
    mints one and round-trips it through `scmd.train.ckpt` rather than blocking on S12."""
    a = cpu_detail["arms"]
    assert a["complete"] and a["n_arms"] == 5
    assert a["ckpt_step"] == 0
    assert a["n_rows"] == a["rows_with_protocol"] > 0
    assert a["passk_rows"] == a["passk_rows_with_estimator"] == 5


def test_the_arms_produce_four_distinct_data_conditions_not_five_and_not_one(cpu_detail):
    """`gold_only` is the identity before assembly, so four is the expected count. One would mean
    the wrappers did nothing; five would mean something moved that should not have."""
    a = cpu_detail["arms"]
    assert a["n_distinct_conditions"] == 4, a["signature_of"]
    assert a["signature_of"]["gold_only"] == a["signature_of"]["headline"]


def test_r1s_floor_is_checked_on_the_wiring_and_not_on_a_random_init_model(cpu_detail):
    """A random-init model's candidates name no premise, so its own admissibility-rejection rate is
    0.0 and would read as the floor failing. The gold proof rendered through the pointer path names
    its premises by their REAL names, which is what makes an emptied BASE inadmissible."""
    fw = cpu_detail["arms"]["floor_wiring"]
    assert fw["n_eligible"] == fw["n_inadmissible"] > 0 and fw["frac"] == 1.0


# ══ stage 1's floor over the real fixtures ═══════════════════════════════════════════════════════
def test_the_stage1_floor_is_reported_with_its_residue_named(cpu_detail, thresholds):
    """0.9504 of the eligible gold proofs, and the seven that survive stage 1 are NAMED on the row.

    Report-only, and the reason is the finding: stage 1 rejects only on names that resolved
    unambiguously — it may fail to reject, never wrongly reject — so the gated form of "admissible =
    False on EVERY candidate" is a stage-2 claim. A row that averaged the residue away would read
    as R1's floor being 93.6% true.
    """
    f = cpu_detail["floor"]
    assert f["n"] == 200 and f["n_eligible"] == 141 and f["n_no_deps"] == 59
    assert f["n_inadmissible"] == 134 and round(f["frac"], 4) == 0.9504
    row = next(m for m in G.s15_measurements(cpu_detail, thresholds)
               if m["key"] == "eval.deps_removed_stage1_frac")
    assert row["tol"] == "report-only"
    assert f["offenders"][0] in row["source"]
    assert "stage 1" in row["source"].lower() or "STAGE 1" in row["source"]


def test_the_stage1_floor_is_the_same_against_a_synthetic_universe(gold_rows):
    """What makes the figure a property of stage 1 rather than of the name table it was measured
    with. The real 488,820-name table gives the identical rate AND the identical nine names, which
    is why the default may build a universe from the fixtures' own dependency sets."""
    from scmd.lean.ambient import NameUniverse

    names = {n for r in gold_rows for n in list(r["deps"]) + [r["full_name"]]}
    tiny = NameUniverse.from_rows(sorted((n, "Mathlib.Other", "theorem") for n in names))
    a = G.stage1_floor(gold_rows)
    b = G.stage1_floor(gold_rows, universe=tiny)
    assert a["frac"] == b["frac"] and a["offenders"] == b["offenders"]


# ══ the pass's own shape ═════════════════════════════════════════════════════════════════════════
def test_every_row_carries_a_key_a_target_a_tolerance_and_a_source(cpu_detail, thresholds):
    """`scoreboard.py` renders these into the report's table verbatim; a row missing one of them is
    a table cell that reads `—` and an audit that cannot proceed."""
    for m in G.s15_measurements(cpu_detail, thresholds):
        assert m["key"].startswith("eval.")
        assert m["tol"] and m["source"] and len(m["source"]) > 80
        assert m["verdict"] in ("pass", "fail")


def test_the_pass_directory_is_resolved_through_data_path_for_both_stages():
    """WR-21: a path written twice is a path that can differ, and the way it differs is a report
    emitted with no measurements that renders INCOMPLETE for a reason nobody can see."""
    from scmd.eval.cli import _STAGE_DIR, build_parser

    assert _STAGE_DIR["S15"] == G.S15_DIR
    args = build_parser().parse_args(["data-path", "--stage", "S15", "--file", "measurements.json"])
    assert args.stage == "S15" and args.file == "measurements.json"
    # The S14 recipe in the Makefile passes no --stage; it must keep meaning S14.
    assert build_parser().parse_args(["data-path", "--file", "x"]).stage == "S14"


def test_the_gate_command_does_not_spawn_a_repl_unless_asked():
    """A pass that spawned a REPL by default could not be run on a laptop while node1 is busy, and
    `--with-lean` in the shell history is the record of what produced the number."""
    from scmd.eval.cli import build_parser

    args = build_parser().parse_args(["s15-gate"])
    assert args.with_lean is False and args.n == 200
    assert build_parser().parse_args(["s15-gate", "--with-lean"]).with_lean is True


def test_the_oracle_command_exists_with_the_shape_the_plan_writes():
    """`plan/P7-eval/gates.md` spells it `python -m scmd.eval.cli oracle --n 200` in the pre-GPU
    chain. A command the plan names and the CLI does not have is a chain nobody can run."""
    from scmd.eval.cli import build_parser

    args = build_parser().parse_args(["oracle", "--n", "200"])
    assert args.cmd == "oracle" and args.n == 200 and args.corrupt is False
