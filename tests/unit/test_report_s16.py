"""`[S16]`'s rows: the arithmetic that turns a smoke run's store into pre-registered verdicts.

The rows are built from a SYNTHETIC `detail` dict rather than from a real run, for the reason
`test_model_cli.py` gives: the property under test is "does this measured value satisfy this
pre-registered threshold", and feeding it a real measurement would make the outcome depend on the
host — and on a 7.6-hour run that does not exist yet.

`test_report_s16_store.py` is the other half, against a store built in-process.
"""

from __future__ import annotations

import pytest

from scmd.report.queries import R9_REL_HI, R9_REL_LO
from scmd.report.s16 import epoch_rate, s16_measurements

STEPS = 3014


def _epochs(n: int = 21, *, secs: float = 1360.0, short_last: bool = True):
    """`GROUP BY epoch` output for an `n`-epoch run: epoch 0..n-1, the last one short."""
    rows = []
    for e in range(n):
        last = short_last and e == n - 1
        rows.append({"epoch": e, "n_steps": 1 if last else STEPS,
                     "wall_s": (e + 1) * secs, "last_step": (e + 1) * STEPS})
    return rows


def _detail(**over):
    d = {
        "host": "node1",
        "scmd": {
            "run_id": "s16-scmd-lr3e4",
            "n_steps": 20 * STEPS,
            "n_epochs_seen": 21,
            "rate": epoch_rate(_epochs()),
            "peak_vram_gb": 10.9,
            "r8": {"baseline": 0.41, "worst": 1.2, "ratio_max": 5.0, "ratio": 1.2 / 0.41,
                   "window": "past step 5000"},
            "r8_sustained": {"baseline": 0.41, "peak": 1.2, "sustained": 0.55, "ratio": 0.55 / 0.41,
                             "ratio_max": 5.0, "window": "past step 5000", "n_buckets": 547,
                             "n_sustained": 0},
            "r9": {"pred": 0.0011, "gold": 0.0012, "pred_mean": 0.001, "n_rows": 60280},
        },
        "pass1": {"pass_at_1": 0.004, "n_verified": 3, "n_candidates": 800, "n_targets": 200,
                  "split": "file", "n_draws": 4, "repl_rev": "0cc6026abcdef"},
    }
    d.update(over)
    return d


def _gate(gates):
    return gates["S16"]["thresholds"]


def _keys(rows):
    return {r["key"] for r in rows}


def _by(rows, key):
    return next(r for r in rows if r["key"] == key)


# ── the contract with tools/scoreboard.py ────────────────────────────────────────────────────────
def test_every_required_measurement_key_can_be_emitted(gates):
    """The check `test_every_gate_with_required_measurements_is_satisfiable` promises and does not
    do. `[S16]` declared these five keys long before anything could produce one, and
    `tools/scoreboard.py` refuses `green` for each that is absent."""
    required = set(gates["S16"]["required_measurements"])
    rows = s16_measurements(_detail(), _gate(gates))
    assert required <= _keys(rows), sorted(required - _keys(rows))


def test_a_missing_measurement_produces_no_row_rather_than_a_passing_one(gates):
    """A run that measured nothing must render INCOMPLETE, never green.

    Every one of the five is dropped rather than defaulted, and the dropping is per-quantity: a
    smoke that ran but whose pass@1 was not taken reports four rows and is INCOMPLETE on one.
    """
    rows = s16_measurements(_detail(pass1=None), _gate(gates))
    assert "run.pass1_nonzero" not in _keys(rows)
    assert "run.epochs_per_day" in _keys(rows), "the other four must still be reported"

    bare = s16_measurements({"host": "h", "scmd": {"run_id": "r"}}, _gate(gates))
    assert not (_keys(bare) & set(gates["S16"]["required_measurements"]))
    assert all(r["verdict"] != "fail" for r in bare), \
        "an absent measurement is INCOMPLETE (a missing key), never a FAILED row"


# ── epochs_per_day: what it is measured over ─────────────────────────────────────────────────────
def test_the_rate_drops_the_warmup_epoch_and_the_short_final_one(gates):
    """`torch.compile` pays its warm-up in epoch 0 and the last epoch is 44 examples of 64.

    Folding either into the throughput figure would report a number about something other than the
    run's steady-state rate — and `[perf].compile_model` is ON in both shipped run configs, so the
    warm-up is not hypothetical.
    """
    rate = epoch_rate(_epochs(n=21, secs=1360.0))
    assert rate["first_epoch"] == 1 and rate["last_epoch"] == 19
    assert rate["n_epochs"] == 19
    assert rate["dropped_short"] == [20]
    assert rate["epochs_per_day"] == pytest.approx(86_400.0 / 1360.0)

    # A warm-up epoch that took twice as long must not drag the rate down. `wall_s` is the time at
    # each epoch's END, so "epoch 0 cost an extra 1360 s" shifts EVERY end — including its own.
    # Shifting only epochs 1.. would model a slow epoch 1 instead, which is a different claim.
    slow = _epochs(n=21, secs=1360.0)
    for e in slow:
        e["wall_s"] += 1360.0
    assert epoch_rate(slow)["epochs_per_day"] == pytest.approx(86_400.0 / 1360.0)


def test_a_run_too_short_to_have_a_steady_state_reports_no_rate_at_all(gates):
    """Two complete epochs after the drops, or the row is absent. Reporting a rate measured over
    one epoch that includes compile warm-up would be a number about the warm-up."""
    assert epoch_rate(_epochs(n=2)) is None
    assert epoch_rate([]) is None
    rows = s16_measurements(_detail(scmd={**_detail()["scmd"], "rate": None}), _gate(gates))
    assert "run.epochs_per_day" not in _keys(rows)


def test_the_epochs_per_day_band_is_two_sided_so_a_faster_run_also_fires(gates):
    """A run that comes back much FASTER has had something change the pin does not describe.

    This is not hypothetical: when the adopted stack landed, this row would have read 63.57 against
    a band built for 42.0 — +51.4%, four times the tolerance, in the 'good' direction. `[S9]`'s
    `impl_default_off_until_measured` exists because of it.
    """
    g = _gate(gates)
    pin, tol = float(g["epochs_per_day"]), float(g["epochs_per_day_tol_frac"])
    for factor, want in ((1.0, "pass"), (1 + tol / 2, "pass"), (1 + tol * 2, "fail"),
                         (1 - tol * 2, "fail")):
        d = _detail()
        d["scmd"]["rate"] = {**d["scmd"]["rate"], "epochs_per_day": pin * factor}
        assert _by(s16_measurements(d, g), "run.epochs_per_day")["verdict"] == want, factor


# ── R8 and R9 ────────────────────────────────────────────────────────────────────────────────────
def test_a_short_run_renames_the_r8_row_rather_than_reporting_it_as_the_gate(gates):
    """`r8_baseline` falls back to the back half when a run is shorter than
    `grad_norm_settled_by_step`. That number is not `[S16]`'s criterion, so it must not arrive under
    `[S16]`'s key — the `dash.render_ms_SMOKE_not_the_gate` precedent."""
    d = _detail()
    d["scmd"]["r8"] = {**d["scmd"]["r8"], "ratio": 99.0,
                       "window": "back half of a run shorter than `grad_norm_settled_by_step` 5000"}
    rows = s16_measurements(d, _gate(gates))
    assert "run.grad_norm_settled" not in _keys(rows)
    row = _by(rows, "run.grad_norm_settled_SHORT_RUN_not_the_gate")
    assert row["verdict"] == "pass", "a renamed row is report-only; it cannot fail the stage"


def test_r8_fires_when_the_spike_train_exceeds_the_pre_registered_ratio(gates):
    d = _detail()
    d["scmd"]["r8"] = {**d["scmd"]["r8"], "ratio": 5.5}
    assert _by(s16_measurements(d, _gate(gates)), "run.grad_norm_settled")["verdict"] == "fail"


def test_the_sustained_row_is_a_different_quantity_and_cannot_become_the_gate(gates):
    """`[S16]`'s clause says *"SUSTAINED grad norm > 5x the post-warm-up baseline"* and the gated
    row is a PEAK ratio — worst bucket MAXIMUM over median bucket MEAN, which one clipped step sets.
    They have disagreed since before any run existed.

    The mismatch is surfaced, not resolved: the gated row keeps its definition, its bound and its
    verdict, and the sustained figure rides beside it bounding nothing. Asserted as the DANGEROUS
    direction — a sustained figure far under the bar must never rescue a failing gated row, because
    that is precisely the edit that would turn a red stage green after seeing which way it fell.
    """
    d = _detail()
    d["scmd"]["r8"] = {**d["scmd"]["r8"], "ratio": 189.5}          # S16's real arm-1 peak ratio
    d["scmd"]["r8_sustained"] = {**d["scmd"]["r8_sustained"], "sustained": 0.8509,
                                 "ratio": 3.55, "n_sustained": 0}  # and its real sustained ratio
    rows = s16_measurements(d, _gate(gates))
    assert _by(rows, "run.grad_norm_settled")["verdict"] == "fail", (
        "the gated row must still fail — the companion is evidence, not an override")
    comp = _by(rows, "run.grad_norm_sustained_report_only")
    assert comp["verdict"] == "pass" and comp["target"] is None, "report-only bounds nothing"
    assert comp["measured"] == 3.55 != _by(rows, "run.grad_norm_settled")["measured"]
    assert "0 of 547" in comp["source"], "the bucket count is what a spike cannot produce"
    assert "gated row" in comp["source"], "the row must say which of the two the stage is read from"

    # And it discriminates: the 6e-4 arm sustains above the bar in 19 buckets, so the companion is
    # not merely "the smaller number" — an arm that is genuinely unstable reads differently.
    d2 = _detail()
    d2["scmd"]["r8_sustained"] = {**d2["scmd"]["r8_sustained"], "ratio": 429.31, "n_sustained": 19}
    assert "19 of 547" in _by(s16_measurements(d2, _gate(gates)),
                              "run.grad_norm_sustained_report_only")["source"]


@pytest.mark.parametrize("rel,want", [(1.0, "pass"), (R9_REL_LO * 1.1, "pass"),
                                      (R9_REL_LO / 2, "fail"), (R9_REL_HI * 2, "fail")])
def test_r9_is_read_against_the_arms_own_gold_rate(gates, rel, want):
    """R9's named failures are collapse to ~0 and to ~100%, so the band is relative to gold.

    The band constants come from `queries.R9_REL_LO/HI`, the same pair the dashboard's risk box
    reads — a green stage row beside a firing risk box is the disagreement M6 is arranged to avoid.
    """
    d = _detail()
    gold = d["scmd"]["r9"]["gold"]
    d["scmd"]["r9"] = {**d["scmd"]["r9"], "pred": gold * rel}
    assert _by(s16_measurements(d, _gate(gates)), "run.ptr_frac_pred")["verdict"] == want


def test_without_a_gold_rate_the_row_says_it_fell_back_to_the_init_band(gates):
    """`[S9]`'s band was measured before any training, so a row compared against it is a much weaker
    claim and has to say so rather than look like the same check."""
    d = _detail()
    d["scmd"]["r9"] = {**d["scmd"]["r9"], "gold": None}
    row = _by(s16_measurements(d, _gate(gates)), "run.ptr_frac_pred")
    assert "INIT-time band" in row["source"]
    assert "not the arm's own gold rate" in row["source"]


# ── the arms are reported as pairs ───────────────────────────────────────────────────────────────
def test_the_other_arms_are_reported_and_never_gated(gates):
    """`plan/P8-gate/caveats.md` §3: run every ablation on both arms and report them as pairs — and
    `[S16.thresholds]` pre-registers no bound for the AR arm, so inventing one after the runs exist
    is the move WR-20 refuses."""
    ar = {"run_id": "s16-ar-lr3e4", "rate": epoch_rate(_epochs()), "peak_vram_gb": 23.9,
          "r8": {"baseline": 0.4, "worst": 900.0, "ratio_max": 5.0, "ratio": 2250.0,
                 "window": "past step 5000"},
          "r9": {"pred": 0.9, "gold": 0.001}}
    rows = s16_measurements(_detail(ar=ar), _gate(gates))
    companions = [r for r in rows if r["key"].startswith("run.ar_")]
    assert len(companions) == 4, sorted(r["key"] for r in companions)
    assert all(r["tol"] == "report-only" for r in companions)
    # Wildly out-of-band AR values must not fail the stage: nothing pre-registered a bound on them.
    assert all(r["verdict"] == "pass" for r in companions)
    assert all(r["key"] not in gates["S16"]["required_measurements"] for r in companions)


def test_the_matched_pair_is_rechecked_against_the_runs_that_happened(gates):
    """`scmd/train/run.py`'s `matched_pair_diff` carries the instruction "S16 should call it again",
    and until this row nothing did. Comparing the two CONFIG FILES proves the files match; comparing
    the two RUNS proves the comparison §9 defends as matched actually was."""
    clean = {"diff": {}, "unchecked": [], "checked": ["seed", "peak_lr"]}
    assert _by(s16_measurements(_detail(matched=clean), _gate(gates)),
               "run.arms_matched_fields_differ")["verdict"] == "pass"
    dirty = {"diff": {"peak_lr": [3e-4, 6e-4]}, "unchecked": [], "checked": ["peak_lr"]}
    row = _by(s16_measurements(_detail(matched=dirty), _gate(gates)),
              "run.arms_matched_fields_differ")
    assert row["verdict"] == "fail" and "peak_lr" in row["source"]


def test_the_matched_row_names_the_fields_it_could_not_check(gates):
    """A clean diff over a SUBSET reads exactly like a clean diff over all of it.

    `matched_pair_diff` takes two `RunSpec`s and neither run has one — `RunRow` stores a
    `config_hash` and not the config, and the checkpoint's `config_resolved` is `TrainConfig`'s,
    which is missing seven of the eighteen `MATCHED_FIELDS`. So the row reports its own coverage;
    without that, "0 fields differ" would be a claim about a comparison nobody made.
    """
    m = {"diff": {}, "unchecked": ["compile_model", "flex_cross_attention", "shard"],
         "checked": ["seed", "peak_lr", "epochs"]}
    row = _by(s16_measurements(_detail(matched=m), _gate(gates)),
              "run.arms_matched_fields_differ")
    assert row["verdict"] == "pass"
    assert "Checked 3 of 6" in row["source"]
    for f in m["unchecked"]:
        assert f in row["source"], f


def test_matched_from_runs_diffs_the_recorded_config_and_reports_its_coverage():
    """The real function, against the shape a checkpoint and a registry row actually carry."""
    from scmd.report.s16 import matched_from_runs
    from scmd.train.run import MATCHED_FIELDS

    base = {"seed": 0, "peak_lr": 3e-4, "epochs": 100, "micro_batch": 16, "accum_steps": 4,
            "warmup_steps": 2000, "clip_norm": 1.0, "weight_decay": 0.1, "ema_decay": 0.999,
            "floor_lr": 3e-5, "n_examples": 192836}
    row = {"corpus_id": "c0", "tokenizer_id": "ms16k", "shard_manifest_sha": "s0"}

    same = matched_from_runs({"config_resolved": base, "row": row},
                             {"config_resolved": dict(base), "row": dict(row)})
    assert same["diff"] == {}
    assert set(same["checked"]) == set(base) & set(MATCHED_FIELDS)
    assert set(same["unchecked"]) == set(MATCHED_FIELDS) - set(base)
    assert same["unchecked"], "TrainConfig cannot see every matched field; saying so is the point"

    moved = matched_from_runs({"config_resolved": base, "row": row},
                              {"config_resolved": {**base, "peak_lr": 6e-4}, "row": dict(row)})
    assert moved["diff"] == {"peak_lr": [3e-4, 6e-4]}

    # A store-level identity difference is caught too — three matched fields are only visible there.
    corpus = matched_from_runs({"config_resolved": base, "row": row},
                               {"config_resolved": dict(base), "row": {**row, "corpus_id": "c1"}})
    assert corpus["diff"] == {"corpus_id": ["c0", "c1"]}

    # A run with no readable checkpoint contributes nothing rather than a spurious clean diff.
    absent = matched_from_runs({"config_resolved": {}, "row": row},
                               {"config_resolved": dict(base), "row": dict(row)})
    assert absent["checked"] == [] and len(absent["unchecked"]) == len(MATCHED_FIELDS)


def test_every_row_is_json_serialisable_and_no_key_repeats(gates):
    import json

    rows = s16_measurements(_detail(ar={"run_id": "a", "rate": epoch_rate(_epochs()),
                                        "peak_vram_gb": 1.0, "r8": {}, "r9": {}}),
                            _gate(gates))
    json.dumps(rows)
    keys = [r["key"] for r in rows]
    assert len(keys) == len(set(keys)), sorted(k for k in keys if keys.count(k) > 1)
    assert all(str(r["source"]).strip() for r in rows), "a row with no provenance is not evidence"


def test_a_plumbing_run_cannot_become_the_gated_pass1_row(gates):
    """`s16-pass1 --plumbing N` proves the wiring on a handful of targets without spending the REPL
    budget or occupying the card — and a card shared with the probe would inflate the very epochs
    `run.epochs_per_day` is measured over.

    Its output must never satisfy `[S16]`'s required measurement. The stage stays INCOMPLETE, which
    is the honest state, rather than green on a four-target answer to a two-hundred-target question.
    """
    d = _detail()
    d["pass1"] = {**d["pass1"], "plumbing_check": True, "n_targets": 4}
    rows = s16_measurements(d, _gate(gates))
    assert "run.pass1_nonzero" not in _keys(rows)
    row = _by(rows, "run.pass1_nonzero_PLUMBING_not_the_gate")
    assert row["tol"] == "report-only"
    assert "200-target probe" in row["source"]


def test_the_train_control_is_reported_beside_the_gated_row_and_never_gated(gates):
    """`[S16].pass1_train_control_report_only`, and it is what makes a zero actionable.

    `pass1_min` cannot distinguish "the pipeline is broken" from "a 20-epoch model cannot prove
    anything yet" — the S16 smoke returned 0/800 with ZERO render errors, so the second reading is
    the live one, and the control is how that is shown rather than argued. Non-zero on train beside
    zero on test is a generalisation reading; zero on both is a capability reading.

    It must never be gated: nothing pre-registered a bound on it, and a control that can fail the
    stage stops being a control.
    """
    d = _detail()
    d["pass1_train_control"] = {"pass_at_1": 0.015, "n_verified": 12, "n_candidates": 800,
                                "n_targets": 200, "split": "file",
                                "breakdown": {"status": {"incorrect": 700, "verified": 12}}}
    rows = s16_measurements(d, _gate(gates))
    row = _by(rows, "run.pass1_nonzero_train_control")
    assert row["tol"] == "report-only" and row["verdict"] == "pass"
    assert "TRAIN-side" in row["source"] and "never instead of it" in row["source"]
    # The gated row is untouched by the control's presence.
    assert _by(rows, "run.pass1_nonzero")["verdict"] == "pass"
    assert "run.pass1_nonzero_train_control" not in gates["S16"]["required_measurements"]

    # A control that is zero too must still be reported — that IS the capability reading.
    d["pass1_train_control"] = {**d["pass1_train_control"], "pass_at_1": 0.0, "n_verified": 0}
    assert _by(s16_measurements(d, _gate(gates)),
               "run.pass1_nonzero_train_control")["measured"] == 0.0
