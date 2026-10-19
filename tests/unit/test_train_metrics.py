"""S12's store — the properties that make a 57-hour run's record evidence rather than a chart.

Three of these are `gates.toml` states, and each is asserted on what the store DOES rather than on
what it is called:

  * **the logged grad norm is pre-clip** (`[S12].grad_norm_is_preclip`) — a post-clip norm is capped
    at the threshold by construction, so logging the wrong one does not weaken R8's kill criterion,
    it deletes it;
  * **MFU ≤ 1 at every logged step** (`[S12].mfu_le_one`) — above 1 the FLOP count is wrong;
  * **latest-per-metric under `query_ms_max`**, which is a claim about the table shape (`WITHOUT
    ROWID`, clustered on `(run_id, step)`) and not about the machine, so the row count is a
    parameter here.

The fourth is the `do_not_proceed_if` clause itself — crash-safety under `SIGKILL` — and it is
tested with a real fork and a real kill, because the interesting failure is a torn line, and a
mocked one is a line the test author chose to tear.

The invariant behind most of the rest: **the record is written before the index**. After any crash
the index may lag the record and may never lead it, and `reindex()` closes the gap. Every test that
injects a fault checks that direction, because the reverse — a row in the index that no record
justifies — is indistinguishable from a real measurement.
"""

from __future__ import annotations

import json
import os
import signal
import sqlite3
import subprocess
import sys
import time
from pathlib import Path
from typing import Final

import pytest

from scmd.common.schemas import ABLATIONS, METRIC_SCHEMA, SPLITS, measured
from scmd.train import metrics as M
from scmd.train.metrics import (EvalKey, MetricStore, RunProvenance, StepRow, index_digest,
                                read_jsonl, reindex)

REPO: Final[Path] = Path(__file__).resolve().parent.parent.parent

#: §5.4's pilot-40M step time [m], taken from `schemas.MEASURED` rather than written out, so a
#: re-measurement at P4 moves this test's reference instead of leaving it comparing against a
#: number the whitepaper no longer carries.
PILOT_STEP_MS: Final[float] = measured("model.pilot_step_ms")

#: The laptop-sized population for the query benchmark. `[S12].query_ms_max = 50` is pre-registered
#: against a 3M-row store, measured on node1 in the `gpu24` tier: the test body is a function of the
#: row count and nothing else, so that measurement is `QUERY_ROWS_GATE` added to the parametrisation
#: rather than a second copy of this test.
QUERY_ROWS_CPU: Final[int] = 200_000
QUERY_ROWS_GATE: Final[int] = 3_000_000


# ══ helpers ══════════════════════════════════════════════════════════════════════════════════════
def _prov(run_id: str = "pilot40m-scmd-test", **kw) -> RunProvenance:
    base = {"run_id": run_id, "arm": "scmd", "tier": "pilot40m", "corpus_id": "9831f3a0501bc66a",
            "config_hash": "cfg0", "tokenizer_id": "ms16k", "shard_manifest_sha": "sha0",
            "git_sha": "a" * 40, "git_dirty": False, "host": "hyperlolipop", "clip_norm": 1.0}
    base.update(kw)
    return RunProvenance(**base)


def _row(step: int, **kw) -> StepRow:
    base = {"step": step, "epoch": 0, "wall_s": step * 0.1357, "loss": 1.0,
            "loss_by_t": [1.0] * M.N_T_BUCKETS, "grad_norm_preclip": 0.5, "lr": 3e-4, "mfu": 0.34,
            "tokens": 64 * 5248, "step_ms": PILOT_STEP_MS}
    base.update(kw)
    return StepRow(**base)


@pytest.fixture
def store(tmp_path: Path):
    st = MetricStore(tmp_path / "metrics.sqlite3", runs_root=tmp_path / "runs")
    try:
        yield st
    finally:
        st.close()


@pytest.fixture
def run(store):
    return store.open_run(_prov())


# ══ the record and the index ═════════════════════════════════════════════════════════════════════
def test_the_record_is_written_before_the_index(store, run, monkeypatch):
    """A crash between the two halves must leave the index BEHIND, never ahead.

    A row in the index that no record justifies is indistinguishable from a measured one, and it is
    the failure that makes "SQLite is a rebuildable index" false. The index write is failed
    deliberately here — that is the only way to observe the ordering, since the real window is
    microseconds wide.
    """
    store.log_step("pilot40m-scmd-test", _row(0))

    def boom(*a, **k):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(store, "_apply_step", boom)
    with pytest.raises(sqlite3.OperationalError):
        store.log_step("pilot40m-scmd-test", _row(1))
    monkeypatch.undo()

    recorded = [r for r in read_jsonl(store.record_path("pilot40m-scmd-test")).records
                if r["kind"] == "step"]
    assert [r["step"] for r in recorded] == [0, 1], "the record must already carry the lost step"
    assert store.n_steps("pilot40m-scmd-test") == 1, "the index must be the one that lags"

    store.close()
    reindex(store.db_path, runs_root=store.runs_root)
    rebuilt = MetricStore(store.db_path, runs_root=store.runs_root)
    try:
        assert rebuilt.n_steps("pilot40m-scmd-test") == 2, "reindex closes the gap from the record"
    finally:
        rebuilt.close()


def test_reindex_rebuilds_the_index_from_the_record_alone(tmp_path):
    """Delete the database entirely; the run must come back. That is what makes the single global
    DB survivable — its blast radius is 'rebuild', not 'every run at once'."""
    db = tmp_path / "metrics.sqlite3"
    runs = tmp_path / "runs"
    st = MetricStore(db, runs_root=runs)
    M.synthetic_run(st, n_steps=120, eval_every=40)
    st.declare_comparison("equal_epochs", arm_a="a", arm_b="b", metric="pass@1/file",
                          rule={"mcnemar_p_max": 0.01}, git_sha="b" * 40)
    before = index_digest(db)
    st.close()

    for suffix in ("", "-wal", "-shm"):
        p = db.with_name(db.name + suffix)
        if p.exists():
            p.unlink()
    res = reindex(db, runs_root=runs)
    assert res.runs == 1 and res.steps == 120 and res.comparisons == 1
    assert index_digest(db) == before, "a rebuilt index must be the same index, row for row"


def test_a_resume_replays_as_a_deletion_and_not_as_a_gap(tmp_path):
    """The record keeps the superseded steps; the rebuilt index must still drop them.

    Without the `resume` record in the JSONL, a rebuild would restore rows that the live index had
    correctly deleted — and the resumed run's curve would show both trajectories at once.
    """
    db, runs = tmp_path / "m.sqlite3", tmp_path / "runs"
    st = MetricStore(db, runs_root=runs)
    h = st.open_run(_prov())
    for s in range(40):
        h.log_step(_row(s))
    h.log_eval(EvalKey("pass@1", "file"), 0.1, step=30, n=64, estimator=M.PASSK_ESTIMATOR)
    got = h.resume(20)
    assert (got.steps_deleted, got.evals_deleted) == (19, 1)
    for s in range(21, 30):
        h.log_step(_row(s, loss=0.5))
    live = index_digest(db)
    kept = [r["step"] for r in read_jsonl(st.record_path(h.run_id)).records if r["kind"] == "step"]
    assert len(kept) == 40 + 9, "the JSONL keeps the forensic record of what was rolled back"
    st.close()

    reindex(db, runs_root=runs)
    assert index_digest(db) == live


def test_the_bulk_index_path_writes_nothing_durable_and_says_so(tmp_path):
    """`synthetic_index` is the one thing here that writes only to SQLite — so `reindex` erases it.

    That is the cheapest available demonstration of the module's central claim: if it is not in the
    JSONL it is not in the store, however convincing it looks in a SELECT.
    """
    db, runs = tmp_path / "m.sqlite3", tmp_path / "runs"
    st = MetricStore(db, runs_root=runs)
    M.synthetic_index(st, run_id="bench", n_steps=500)
    assert st.n_steps("bench") == 500
    st.close()

    reindex(db, runs_root=runs)
    st2 = MetricStore(db, runs_root=runs)
    try:
        assert st2.n_steps("bench") == 0
        assert st2.run("bench") is not None, "the run itself WAS recorded; only its rows were not"
    finally:
        st2.close()


def test_a_torn_final_line_is_dropped_and_counted(store, run):
    """Power loss can leave a half-written last line. It is dropped — and the bytes are reported,
    because "the tail was lost" is a fact about the run and not an implementation detail."""
    for s in range(5):
        store.log_step("pilot40m-scmd-test", _row(s))
    p = store.record_path("pilot40m-scmd-test")
    raw = p.read_bytes()
    last = raw.rsplit(b"\n", 2)[-2]
    p.write_bytes(raw[:-25])                      # cut inside the last record

    got = read_jsonl(p)
    assert got.dropped_tail_bytes == len(last) - 24, "the torn bytes are counted, not just noticed"
    assert [r["step"] for r in got.records if r["kind"] == "step"] == [0, 1, 2, 3]


def test_a_hole_in_the_middle_of_the_record_is_refused(store, run):
    """Only the TAIL may be torn. A damaged line anywhere else means steps are missing, and
    continuing past it would produce exactly the artifact this module exists to prevent: a curve
    whose middle silently did not happen."""
    for s in range(4):
        store.log_step("pilot40m-scmd-test", _row(s))
    p = store.record_path("pilot40m-scmd-test")
    lines = p.read_bytes().split(b"\n")
    lines[2] = b'{"kind": "step", "run_id": "pi'      # a half line, mid-file
    p.write_bytes(b"\n".join(lines))
    with pytest.raises(M.CorruptRecord, match="not the torn tail"):
        read_jsonl(p)


def test_the_header_check_reads_one_line_and_not_the_whole_file(store, run):
    """A resumed run appends to a record that can be 100 MB. Checking its schema version by reading
    the whole file — which is what this module did first — turns "append one line" into a full read.

    The proof is behavioural rather than a timing: a file whose SECOND line is damaged still yields
    its header, which is only possible if the header read stopped at the first line.
    """
    store.log_step("pilot40m-scmd-test", _row(0))
    p = store.record_path("pilot40m-scmd-test")
    lines = p.read_bytes().split(b"\n")
    lines[1] = b'{"kind": "step", "run'
    p.write_bytes(b"\n".join(lines))
    assert M.read_header(p)["metric_schema"] == METRIC_SCHEMA
    with pytest.raises(M.CorruptRecord):
        read_jsonl(p)


def test_every_record_is_a_whole_line_terminated_by_a_newline(store, run):
    """The tear detector is 'the file does not end in a newline', so a writer that ever omits one
    would make a complete record indistinguishable from a truncated one."""
    store.log_step("pilot40m-scmd-test", _row(0))
    raw = store.record_path("pilot40m-scmd-test").read_bytes()
    assert raw.endswith(b"\n")
    for line in raw.splitlines():
        json.loads(line)


# ══ the step row ═════════════════════════════════════════════════════════════════════════════════
def test_a_nan_loss_writes_nothing_to_either_backend(store, run):
    """"A NaN loss aborts the step without updating" — the store's half of that is that the step
    leaves no trace at all. A NaN row would be a hole in the record shaped like a measurement."""
    store.log_step("pilot40m-scmd-test", _row(0))
    before = store.record_path("pilot40m-scmd-test").read_bytes()
    with pytest.raises(M.NonFiniteMetric, match="loss"):
        store.log_step("pilot40m-scmd-test", _row(1, loss=float("nan")))
    assert store.record_path("pilot40m-scmd-test").read_bytes() == before
    assert store.n_steps("pilot40m-scmd-test") == 1
    # And the next real step is still step 1: the aborted one consumed no step number.
    store.log_step("pilot40m-scmd-test", _row(1))
    assert store.last_step("pilot40m-scmd-test").step == 1


def test_a_nan_inside_one_t_bucket_is_refused_like_any_other(store, run):
    """The buckets are where R8 is read. A NaN in bucket 0 would render as a gap in the one series
    whose divergence the aggregate loss cannot show."""
    buckets = [1.0] * M.N_T_BUCKETS
    buckets[0] = float("nan")
    with pytest.raises(M.NonFiniteMetric, match=r"loss_by_t\[0\]"):
        store.log_step("pilot40m-scmd-test", _row(0, loss_by_t=buckets))


def test_an_unsampled_t_bucket_is_null_and_never_zero(store, run):
    """With a micro-batch of 16-32 some buckets get no samples, and their mean is undefined.

    Writing 0.0 there would paint a LOW loss into bucket 0 — which is exactly where a diverging
    model is detected, so the fake value points the wrong way. NULL is the only honest answer.
    """
    buckets = [1.0] * M.N_T_BUCKETS
    buckets[0] = None
    store.log_step("pilot40m-scmd-test", _row(0, loss_by_t=buckets))
    row = store._conn.execute("SELECT loss_t0, loss_t1 FROM step_metric").fetchone()
    assert row["loss_t0"] is None and row["loss_t1"] == 1.0
    assert store.last_step("pilot40m-scmd-test").loss_by_t[0] is None


def test_loss_by_t_must_carry_all_ten_buckets(store, run):
    """A short vector would silently write one bucket's loss into another bucket's column."""
    with pytest.raises(M.MetricError, match="buckets"):
        store.log_step("pilot40m-scmd-test", _row(0, loss_by_t=[1.0] * 5))


def test_an_mfu_above_one_is_refused_at_the_step_that_reports_it(store, run, gates):
    """`[S12].mfu_le_one`. MFU > 1 means the hand-written FLOP count is wrong, and catching it at
    step 1 is worth more than catching it in a report three days later."""
    assert gates["S12"]["thresholds"]["mfu_le_one"] is True
    with pytest.raises(M.MfuAboveOne, match="FLOP count"):
        store.log_step("pilot40m-scmd-test", _row(0, mfu=1.0001))
    store.log_step("pilot40m-scmd-test", _row(0, mfu=1.0))       # the boundary is legal
    assert store.n_steps("pilot40m-scmd-test") == 1


def test_mfu_is_the_ratio_the_paper_defines_and_refuses_to_report_above_one(gates):
    """One definition, used by both the loop and the gate. `chowdhery2022palm` §5 defines MFU as
    observed over theoretical-maximum throughput and EXCLUDES rematerialisation — so a loop that
    turns on activation checkpointing and counts the recompute would report a number that is not
    comparable with §2.2's table, PaLM's 46.2%, or its own earlier steps."""
    assert M.mfu(model_flops_per_step=8.05e13, step_s=1.0, peak_flops=1.614e14) == pytest.approx(
        8.05e13 / 1.614e14)
    with pytest.raises(M.MfuAboveOne, match="rematerialisation"):
        M.mfu(model_flops_per_step=2.0e14, step_s=1.0, peak_flops=1.614e14)
    assert gates["S12"]["thresholds"]["mfu_le_one"] is True


def test_a_swapped_clip_pair_is_caught_at_the_first_step_that_clips(store, run):
    """The failure `[S12].grad_norm_is_preclip` exists for, in its most likely form: the two norms
    passed the wrong way round. `postclip == min(preclip, clip)` is violated the moment clipping
    fires, which is long before any audit could accumulate enough steps to notice."""
    store.log_step("pilot40m-scmd-test", _row(0, grad_norm_preclip=4.0, grad_norm_postclip=1.0))
    with pytest.raises(M.ClipInconsistency, match="swapped"):
        store.log_step("pilot40m-scmd-test", _row(1, grad_norm_preclip=1.0, grad_norm_postclip=4.0))


def test_the_step_row_and_the_table_cannot_drift(store):
    """One definition, two consumers. A new metric added to the dataclass without a column would
    otherwise be dropped on the floor for a hundred epochs before anyone read the table."""
    cols = [r[1] for r in store._conn.execute("PRAGMA table_info(step_metric)")]
    assert tuple(cols) == M.STEP_COLUMNS
    with pytest.raises(M.MetricError, match="drifted"):
        M._step_values("r", _row(0, loss_by_t=[1.0] * (M.N_T_BUCKETS + 1)))


def test_the_step_table_is_clustered_on_the_only_access_pattern(store, run):
    """`WITHOUT ROWID` + `PRIMARY KEY (run_id, step)` is what makes `query_ms_max` a property of the
    schema rather than of the machine: the last row of a run is an index seek, at any row count."""
    sql = store._conn.execute(
        "SELECT sql FROM sqlite_master WHERE name='step_metric'").fetchone()[0]
    assert "WITHOUT ROWID" in sql and "PRIMARY KEY (run_id, step)" in sql
    plan = [r["detail"] for r in store._conn.execute(
        "EXPLAIN QUERY PLAN SELECT * FROM step_metric WHERE run_id=? ORDER BY step DESC LIMIT 1",
        ("pilot40m-scmd-test",))]
    assert plan and all("SCAN" not in d for d in plan), plan


def test_the_latest_eval_query_uses_its_covering_index(store, run):
    """The other half of the 50 ms bound. Latest-per-metric over an EAV table is a scan unless the
    index is ordered `(run_id, name, step DESC)` — and a scan of every run's eval rows is what
    grows without limit as runs accumulate."""
    store.log_eval("pilot40m-scmd-test", EvalKey("afp"), 1.5, step=0)
    plan = [r["detail"] for r in store._conn.execute(
        "EXPLAIN QUERY PLAN SELECT run_id, MAX(step) AS step, name, metric, split, ablation, "
        "value, n, estimator, at, extra_json FROM eval_metric WHERE run_id=? GROUP BY name",
        ("pilot40m-scmd-test",))]
    assert plan and all("SCAN" not in d for d in plan), plan
    assert any("eval_latest" in d for d in plan), plan


def test_a_step_may_not_be_logged_twice(store, run):
    """Append-only. Two values on one point of a curve is the shape a silently resumed run takes."""
    store.log_step("pilot40m-scmd-test", _row(7))
    with pytest.raises(M.AppendOnly, match="already logged"):
        store.log_step("pilot40m-scmd-test", _row(7))
    with pytest.raises(M.AppendOnly):
        store.log_step("pilot40m-scmd-test", _row(3))


def test_a_step_row_cannot_be_updated_even_by_raw_sql(store, run):
    """Enforced by the database, not by everyone remembering. An UPDATE has no legitimate caller,
    and an UPDATE is how a metric quietly becomes the value someone wished it had been."""
    store.log_step("pilot40m-scmd-test", _row(0))
    store.log_eval("pilot40m-scmd-test", EvalKey("afp"), 1.2, step=0)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        store._conn.execute("UPDATE step_metric SET loss = 0.0 WHERE step = 0")
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        store._conn.execute("UPDATE eval_metric SET value = 1.0")
    assert store.last_step("pilot40m-scmd-test").loss == 1.0


# ══ the pre-clip audit ═══════════════════════════════════════════════════════════════════════════
def _audit_run(store, name, norms, clip=1.0, postclip=None):
    h = store.open_run(_prov(name, clip_norm=clip))
    for s, g in enumerate(norms):
        h.log_step(_row(s, grad_norm_preclip=g, grad_norm_postclip=postclip))
    return store.grad_norm_is_preclip(name, min_steps=10)


def test_a_genuine_preclip_series_is_recognised(store):
    """It exceeds the threshold sometimes — that is what clipping is FOR — and never lands on it."""
    got = _audit_run(store, "r-pre", [0.4 + 0.31 * i for i in range(40)])
    assert got.verdict == "preclip" and got.ok and got.n_above_clip > 0


def test_a_postclip_series_is_caught_by_the_exact_equality_signature(store):
    """The decisive tell. Two independently computed float64 norms do not collide, so a value that
    lands EXACTLY on the clip threshold repeatedly is the clipped value being logged — and with it
    R8's "sustained high gradient norms" is capped at 1.0 by construction and undetectable."""
    norms = [min(0.4 + 0.31 * i, 1.0) for i in range(40)]
    got = _audit_run(store, "r-post", norms)
    assert got.verdict == "postclip" and not got.ok
    assert got.n_exactly_clip > 0 and "EXACTLY" in got.reason


def test_a_series_that_never_reaches_the_threshold_is_not_called_preclip(store):
    """The subtler half: a post-clip series that never actually clipped looks like a quiet run.
    Both readings are reported rather than assumed, because "clipping never fired" is itself worth
    saying out loud — a clip threshold doing nothing is a hyperparameter nobody is measuring."""
    got = _audit_run(store, "r-quiet", [0.2 + 0.001 * i for i in range(40)])
    assert got.verdict == "postclip" and "never fired" in got.reason


def test_too_few_steps_is_undetermined_and_not_a_pass(store):
    """Warm-up alone can keep a real pre-clip norm under the threshold, so a short run cannot tell
    the two series apart. Answering anyway would be the more dangerous mistake — `undetermined` is
    first-class here for the same reason `inconclusive` is a verdict in the comparison table."""
    h = store.open_run(_prov("r-short"))
    for s in range(5):
        h.log_step(_row(s, grad_norm_preclip=0.3))
    got = store.grad_norm_is_preclip("r-short", min_steps=200)
    assert got.verdict == "undetermined" and not got.ok


def test_the_gate_names_this_instrument_and_it_exists(gates):
    """WR-38: a `do_not_proceed_if` clause naming no live instrument is a wish. This one names
    `grad_norm_is_preclip`, and both the threshold key and the function now exist."""
    assert "grad_norm_is_preclip" in gates["S12"]["do_not_proceed_if"]
    assert gates["S12"]["thresholds"]["grad_norm_is_preclip"] is True
    assert callable(MetricStore.grad_norm_is_preclip)


# ══ eval rows ════════════════════════════════════════════════════════════════════════════════════
def test_an_eval_name_carries_its_split_and_ablation_and_round_trips():
    """`(run_id, step, name)` is the primary key, so the split and the ablation must be IN the name:
    pass@1 on `file` and pass@1 on `novel_premises` are two metrics, not one metric with a tag."""
    for key in (EvalKey("afp"), EvalKey("pass@1", "file"),
                EvalKey("pass@1", "novel_premises", "deps_removed"),
                EvalKey("pass@8", "", "gold_only")):
        assert EvalKey.parse(key.name) == key, key.name
    assert EvalKey("pass@1", "file").name == "pass@1/file"
    assert EvalKey("pass@8", "", "gold_only").name == "pass@8/-/gold_only"


def test_a_v6_slice_is_a_legal_eval_split_in_the_name_and_the_class_rows_round_trip():
    """WP-0 admitted `schemas.V6_SLICES` into `EvalKey`; WP-C writes `heldout_content_loss/<slice>`
    (the v6 curriculum trigger's row) and `heldout_loss/<slice>` through it."""
    from scmd.common.schemas import V6_SLICES

    for s in V6_SLICES:
        for metric in ("heldout_loss", "heldout_content_loss", "heldout_contentonly_loss",
                       "heldout_ptr_top1_t1"):
            k = EvalKey(metric, s)
            assert k.name == f"{metric}/{s}" and EvalKey.parse(k.name) == k
    assert EvalKey.parse("heldout_content_loss").split == ""
    with pytest.raises(M.MetricError, match="split"):
        EvalKey("heldout_content_loss", "ns-euler")


def test_a_split_or_ablation_that_is_not_one_of_the_frozen_ones_is_refused():
    """A typo'd split would render as its own column in §9's scoreboard, which is how a split
    nobody defined acquires a number."""
    with pytest.raises(M.MetricError, match="split"):
        EvalKey("pass@1", "novel_premise")            # missing 's'
    with pytest.raises(M.MetricError, match="ablation"):
        EvalKey("pass@1", "file", "deps-removed")     # hyphen, not underscore
    assert set(SPLITS) and set(ABLATIONS)


def test_the_eval_columns_are_derived_from_the_name_and_cannot_contradict_it(store, run):
    """Both a lookup by name and a group-by on split have to see the same row. Storing the two
    independently is how they come to disagree."""
    store.log_eval("pilot40m-scmd-test", EvalKey("pass@1", "temporal"), 0.3, step=10, n=64,
                   estimator=M.PASSK_ESTIMATOR)
    r = store._conn.execute("SELECT * FROM eval_metric").fetchone()
    assert (r["name"], r["metric"], r["split"], r["ablation"]) == ("pass@1/temporal", "pass@1",
                                                                  "temporal", "")
    with pytest.raises(M.MetricError, match="contradicts its own columns"):
        store._apply_eval({"run_id": "x", "step": 0, "name": "pass@1/file", "metric": "pass@1",
                           "split": "temporal", "ablation": "", "value": 0.1, "n": 64,
                           "estimator": M.PASSK_ESTIMATOR, "at": M.utc_stamp(), "extra": {}})


def test_the_naive_estimator_may_not_enter_a_passk_row(store, run):
    """`[S15].naive_estimator_in_passk_rows = 0`. `scmd.eval.passk` refuses to return a bare float
    for the n=k estimate; this is the layer that stops one being written into a row anyway, because
    a scoreboard cell cannot carry the warning that a docstring can."""
    with pytest.raises(M.MetricError, match="naive"):
        store.log_eval("pilot40m-scmd-test", EvalKey("pass@32", "file"), 0.4, step=10, n=32,
                       estimator=M.NAIVE_ESTIMATOR)
    with pytest.raises(M.MetricError, match="estimator"):
        store.log_eval("pilot40m-scmd-test", EvalKey("pass@32", "file"), 0.4, step=10, n=64)


def test_a_passk_row_without_its_n_is_refused(store, run):
    """§9 labels every scoreboard cell with `n` and the estimator. A pass@32 whose `n` is unknown
    cannot be read at all — the estimator's variance is a function of exactly that number."""
    with pytest.raises(M.MetricError, match="carry the n"):
        store.log_eval("pilot40m-scmd-test", EvalKey("pass@32"), 0.4, step=10,
                       estimator=M.PASSK_ESTIMATOR)


def test_latest_per_metric_returns_the_row_of_the_max_step(store, run):
    """The query leans on SQLite's documented min/max bare-column rule. It is SQLite-specific, so it
    is asserted rather than assumed: a future engine that picked an arbitrary row would report the
    right step beside the wrong value, which is worse than reporting nothing."""
    for step, value in ((0, 0.10), (10, 0.20), (5, 0.15)):
        store.log_eval("pilot40m-scmd-test", EvalKey("pass@1", "file"), value, step=step, n=64,
                       estimator=M.PASSK_ESTIMATOR)
    got = store.latest_evals("pilot40m-scmd-test")["pass@1/file"]
    assert (got.step, got.value) == (10, 0.20)


def test_an_eval_row_may_not_be_written_twice_at_one_step(store, run):
    """"No duplicate `(run_id, step, name)` after resume" — the same rule the step table obeys, and
    the reason `resume()` clears eval rows too: a probe eval re-run after a rollback would collide
    with the value from the trajectory that was discarded."""
    store.log_eval("pilot40m-scmd-test", EvalKey("afp"), 1.2, step=5)
    with pytest.raises(M.AppendOnly, match="already recorded"):
        store.log_eval("pilot40m-scmd-test", EvalKey("afp"), 1.3, step=5)
    store.resume("pilot40m-scmd-test", 4)
    store.log_eval("pilot40m-scmd-test", EvalKey("afp"), 1.3, step=5)   # legal after the rollback


# ══ provenance and the registry ══════════════════════════════════════════════════════════════════
def test_a_run_cannot_log_before_it_is_registered(store):
    """A metric whose provenance is unknown is a number nobody can attribute, and §9's comparison is
    an argument entirely about attribution."""
    with pytest.raises(M.MetricError, match="not registered"):
        store.log_step("ghost", _row(0))


@pytest.mark.parametrize("blank", ["corpus_id", "config_hash", "tokenizer_id",
                                   "shard_manifest_sha", "git_sha", "host"])
def test_incomplete_provenance_is_refused_field_by_field(store, blank):
    """"The AR baseline saw the same data" is checkable only if each identity is recorded when the
    run starts. Any one of them missing breaks the chain, so each one is refused on its own."""
    with pytest.raises(M.ProvenanceIncomplete, match=blank):
        store.open_run(_prov(**{blank: ""}))


def test_a_dirty_tree_is_refused_for_a_gate_run_and_recorded_for_a_scratch_one(store):
    """A gate number produced by uncommitted code is attributable to nothing. A scratch run from a
    dirty tree is normal — it is recorded honestly rather than refused, and the asymmetry is the
    point."""
    with pytest.raises(M.DirtyTreeRefused, match="GATE run"):
        store.open_run(_prov("gate-run", git_dirty=True), gate=True)
    store.open_run(_prov("scratch-run", git_dirty=True))
    assert store.run("scratch-run").git_dirty is True
    assert store.run("scratch-run").is_gate is False


def test_a_gate_run_whose_commit_is_unknown_is_refused(store):
    """`ids.git_sha` returns "unknown" on an unborn HEAD or a tarball. It is a plausible-looking
    string that identifies no commit, which is the failure `git_sha`'s own docstring names."""
    with pytest.raises(M.DirtyTreeRefused, match="unknown"):
        store.open_run(_prov("gate-run", git_sha="unknown"), gate=True)


def test_reopening_a_run_with_a_different_corpus_is_a_hard_error_with_a_diff(store):
    """The store-side twin of S11's config-drift resume check. Resuming into a changed corpus makes
    one loss curve out of two experiments, and nothing downstream can see the seam."""
    store.open_run(_prov())
    store.open_run(_prov())                                    # identical reopen is fine
    with pytest.raises(M.ProvenanceDrift, match="corpus_id"):
        store.open_run(_prov(corpus_id="6776fcb5c8fd4521"))


def test_a_finalized_run_makes_a_stale_running_status_a_real_anomaly(store):
    """`ExecStopPost=finalize` is what buys this: with every clean stop writing a terminal status, a
    run still claiming `running` with a cold heartbeat is unambiguous rather than a maybe."""
    t0 = 1.7e9
    a = store.open_run(_prov("alive"), now=t0)
    b = store.open_run(_prov("dead"), now=t0)
    a.heartbeat(now=t0 + 100)
    b.heartbeat(now=t0)
    stale = store.stale_runs(max_age_s=60, now=t0 + 120)
    assert [r.run_id for r in stale] == ["dead"]
    b.finish("killed", now=t0 + 130)
    assert store.stale_runs(max_age_s=60, now=t0 + 140) == []
    assert store.run("dead").status == "killed"
    assert store.heartbeat_age_s("alive", now=t0 + 130) == pytest.approx(30.0)


def test_a_stopped_run_takes_no_more_steps_but_still_takes_evals(store):
    """Two different facts, so two different rules.

    A step logged after the run stopped belongs to no trajectory — the only honest way back is
    `open_run`, which re-checks the provenance. An EVAL after the run stopped is the normal case:
    S15 and S17 score a finished run's checkpoints, and refusing that would push the pass@k numbers
    out of the store the comparison reads.
    """
    h = store.open_run(_prov("done"))
    h.log_step(_row(0))
    h.finish("finished")
    with pytest.raises(M.MetricError, match="belongs to no trajectory"):
        h.log_step(_row(1))
    h.log_eval(EvalKey("pass@1", "file"), 0.31, step=0, n=64, estimator=M.PASSK_ESTIMATOR)
    assert store.latest_evals("done")["pass@1/file"].value == 0.31
    store.open_run(_prov("done"))                    # a real resume reopens, and then may log
    h.log_step(_row(1))


def test_a_run_that_leaves_its_block_by_exception_is_recorded_as_failed(store):
    """Nothing else will record it: the process is on its way out. A clean exit deliberately does
    NOT finalize — that is the unit's job, and a handle that finalized on scope exit would make a
    killed run and a completed one look the same."""
    with pytest.raises(RuntimeError), store.open_run(_prov("boom")) as h:
        h.log_step(_row(0))
        raise RuntimeError("cuda oom")
    assert store.run("boom").status == "failed"
    kinds = [e["kind"] for e in store.events("boom")]
    assert "exception" in kinds and "failed" in kinds


def test_an_intruder_lands_in_the_runs_own_record(store, run):
    """`flock` cannot stop a lazy GPU consumer, so detection is the achievable goal — and it is only
    worth anything if the observation sits beside the MFU it degraded."""
    store.record_lease("node1:0", run_id="pilot40m-scmd-test", host="node1", pid=42)
    store.record_intruder("pilot40m-scmd-test", pid=99, name="ollama", vram_mb=4096.0)
    ev = store.events("pilot40m-scmd-test", kind="intruder")
    assert len(ev) == 1 and json.loads(ev[0]["payload_json"])["name"] == "ollama"
    assert store.lease("node1:0")["run_id"] == "pilot40m-scmd-test"
    store.release_lease("node1:0")
    assert store.lease("node1:0")["released_at"]


# ══ the pre-registered R4 comparison ═════════════════════════════════════════════════════════════
def test_the_rule_cannot_be_edited_after_it_is_declared(store):
    """A pre-registration that can be rewritten once the curves are visible is not one. Re-declaring
    the identical rule is idempotent, because a restarted supervisor must not have to know whether
    it already ran."""
    rule = {"mcnemar_p_max": 0.01, "pass1_gap_pp_min": 2.0}
    store.declare_comparison("equal_epochs", arm_a="scmd", arm_b="ar", metric="pass@1/file",
                             rule=rule, git_sha="c" * 40)
    store.declare_comparison("equal_epochs", arm_a="scmd", arm_b="ar", metric="pass@1/file",
                             rule=dict(rule), git_sha="c" * 40)
    with pytest.raises(M.PreRegistration, match="different rule"):
        store.declare_comparison("equal_epochs", arm_a="scmd", arm_b="ar", metric="pass@1/file",
                                 rule={"mcnemar_p_max": 0.05}, git_sha="c" * 40)


def test_a_comparison_cannot_be_declared_against_a_run_that_has_already_finished(store):
    """`declared_at` before the runs finish is the whole mechanism. Declaring afterwards is choosing
    the rule that gives the answer you have already seen — the move WR-20 refuses."""
    h = store.open_run(_prov("scmd-arm"), now=1.7e9)
    h.finish("finished", now=1.7e9 + 10)
    with pytest.raises(M.PreRegistration, match="finished"):
        store.declare_comparison("equal_flops", arm_a="scmd-arm", arm_b="ar-arm",
                                 metric="pass@1/file", rule={"x": 1}, git_sha="d" * 40,
                                 now=1.7e9 + 20)


def test_inconclusive_is_a_verdict_and_undecided_is_a_different_fact(store):
    """Collapsing the two would let "we never decided" render as "the evidence did not separate the
    arms" — which is the one reading of a null R4 result that would be actively misleading."""
    row = store.declare_comparison("equal_params", arm_a="scmd", arm_b="ar", metric="pass@1/file",
                                   rule={"mcnemar_p_max": 0.01}, git_sha="e" * 40)
    assert row["verdict"] == "undecided" and row["decided_at"] is None
    with pytest.raises(M.MetricError, match="inconclusive"):
        store.decide_comparison("equal_params", "undecided")
    got = store.decide_comparison("equal_params", "inconclusive",
                                  evidence={"mcnemar_p": 0.07, "gap_pp": 0.9})
    assert got["verdict"] == "inconclusive" and got["decided_at"]
    assert json.loads(got["evidence_json"])["mcnemar_p"] == 0.07


def test_the_verdict_vocabulary_is_closed_in_the_database_too(store):
    """The API is one door. A `CHECK` constraint plus `NOT NULL` closes the other, so `inconclusive`
    cannot be smuggled in as a null by anything holding a connection."""
    store.declare_comparison("c", arm_a="a", arm_b="b", metric="pass@1/file", rule={"x": 1},
                             git_sha="f" * 40)
    with pytest.raises(sqlite3.IntegrityError):
        store._conn.execute("UPDATE comparison SET verdict='maybe' WHERE name='c'")
    with pytest.raises(sqlite3.IntegrityError):
        store._conn.execute("UPDATE comparison SET verdict=NULL WHERE name='c'")
    assert set(M.VERDICTS) == {"undecided", "a_wins", "b_wins", "inconclusive"}


def test_a_verdict_with_no_declaration_is_refused(store):
    """The table exists to make exactly this impossible: a result written down with no rule that
    preceded it."""
    with pytest.raises(M.PreRegistration, match="never declared"):
        store.decide_comparison("nonexistent", "a_wins")


# ══ schema ═══════════════════════════════════════════════════════════════════════════════════════
def test_a_store_from_another_schema_major_is_refused(tmp_path):
    """Readers refuse unknown majors with no best-effort path — the rule `scmd.common.schemas`
    states and the one a half-readable store would defeat quietly."""
    db = tmp_path / "m.sqlite3"
    st = MetricStore(db, runs_root=tmp_path / "runs")
    st._conn.execute("UPDATE meta SET value=? WHERE key='metric_schema'", (METRIC_SCHEMA + 1,))
    st.close()
    with pytest.raises(M.SchemaRefused, match="refuse unknown majors"):
        MetricStore(db, runs_root=tmp_path / "runs")


def test_a_record_file_from_another_schema_major_is_refused(tmp_path):
    """Both halves of the store carry the version, because a rebuild reads the record and not the
    database — a record file at v2 appended to at v1 would be unreadable by both readers."""
    runs = tmp_path / "runs"
    (runs / "r1").mkdir(parents=True)
    (runs / "r1" / "metrics.jsonl").write_text(
        json.dumps({"kind": "header", "metric_schema": METRIC_SCHEMA + 1, "run_id": "r1"}) + "\n",
        encoding="utf-8")
    st = MetricStore(tmp_path / "m.sqlite3", runs_root=runs)
    try:
        with pytest.raises(M.SchemaRefused):
            st.open_run(_prov("r1"))
    finally:
        st.close()
    with pytest.raises(M.SchemaRefused):
        reindex(tmp_path / "m2.sqlite3", runs_root=runs)


def test_a_read_only_handle_cannot_write(tmp_path):
    """P6 opens the store this way: a dashboard that can write can corrupt a run. `mode=ro` plus
    `query_only=1`, and never `immutable=1` — which would freeze the view at open time and render a
    stale run as a healthy one with no error anywhere."""
    db, runs = tmp_path / "m.sqlite3", tmp_path / "runs"
    st = MetricStore(db, runs_root=runs)
    M.synthetic_run(st, n_steps=20, eval_every=0)
    st.close()
    ro = MetricStore(db, runs_root=runs, readonly=True)
    try:
        assert ro.n_steps("smoke-scmd-fixture") == 20
        with pytest.raises(M.ReadOnlyStore):
            ro.open_run(_prov())
        with pytest.raises(sqlite3.OperationalError):
            ro._conn.execute("DELETE FROM step_metric")
    finally:
        ro.close()


def test_the_store_resolves_its_two_paths_from_the_host_config(tmp_path):
    """One source for `$data_root/metrics.sqlite3` and `runs/`. Two callers deriving them
    separately is how a dashboard ends up reading a different database than the trainer writes.

    The config is built here rather than loaded from this host's TOML on purpose: `for_host` CREATES
    the database it points at, and a test that ran against the real `$data_root` would leave a file
    in the corpus tree — which it did, once, before this note existed.
    """
    from scmd.common.paths import GpuConfig, HostConfig, LeanConfig

    cfg = HostConfig(
        name="t", role="dev", source=tmp_path / "t.toml", data_root=tmp_path,
        lean=LeanConfig(enabled=False, toolchain_bin=None, library_root=None, mathlib_root=None,
                        mathlib_rev=None, toolchain=None, repl_dir=None, repl_commit=None),
        gpu=GpuConfig())
    st = MetricStore.for_host(cfg)
    try:
        assert st.db_path == cfg.metrics_db and st.runs_root == cfg.runs_root
        assert st.journal_path.parent == cfg.data_root
    finally:
        st.close()


def test_the_store_imports_without_torch_or_numpy():
    """The dashboard and any forensic session must open a store on a bare interpreter — node1's
    Lean-only entrypoints and P6 both run where at least one heavy package is absent."""
    code = ("import sys, json; import scmd.train.metrics; "
            "print(json.dumps(sorted({m.split('.')[0] for m in sys.modules})))")
    proc = subprocess.run([sys.executable, "-c", code], cwd=str(REPO), capture_output=True,
                          text=True, timeout=120)
    assert proc.returncode == 0, proc.stderr
    mods = set(json.loads(proc.stdout.strip().splitlines()[-1]))
    assert not (mods & {"torch", "numpy", "tokenizers", "transformers"})


def test_the_generators_geometry_follows_lp_rather_than_a_literal():
    """`Lp` moved twice — 32 → 64 at S6, 64 → 80 at S8b — and every literal that did not move with
    it became a superseded figure someone later had to chase. The fixture's token count is
    `Lt + K × Lp`, and its reference step time is `MEASURED`'s, which is itself pending P4."""
    from scmd.common.schemas import K_MAX, LP, LT
    assert M.ENCODER_TOKENS == LT + K_MAX * LP
    assert M.REF_STEP_MS == PILOT_STEP_MS


def test_the_synthetic_generator_is_deterministic_in_its_seed(tmp_path):
    """It is the fixture generator (`metrics_sample.sqlite`, consumed by P6 and P7), so a fixture
    that changed on every regeneration would make `make fixtures-review`'s diff meaningless."""
    def build(where: Path) -> bytes:
        st = MetricStore(where / "m.sqlite3", runs_root=where / "runs")
        try:
            M.synthetic_run(st, n_steps=60, eval_every=20, seed=7)
        finally:
            st.close()
        return (where / "runs" / "smoke-scmd-fixture" / "metrics.jsonl").read_bytes()

    a, b = build(tmp_path / "a"), build(tmp_path / "b")
    header = b"metric_schema"
    assert a.split(b"\n", 1)[1] == b.split(b"\n", 1)[1] and header in a.split(b"\n", 1)[0]


# ══ cpu tier — real processes, real kills, real row counts ═══════════════════════════════════════
_CHILD = """
import sys
from pathlib import Path
sys.path.insert(0, {repo!r})
from scmd.train.metrics import MetricStore, RunProvenance, StepRow, N_T_BUCKETS

root = Path({root!r})
st = MetricStore(root / "metrics.sqlite3", runs_root=root / "runs")
h = st.open_run(RunProvenance(run_id="victim", arm="scmd", tier="pilot40m", corpus_id="c",
                              config_hash="h", tokenizer_id="t", shard_manifest_sha="s",
                              git_sha="a" * 40, git_dirty=False, host="test", clip_norm=1.0))
print("ready", flush=True)
for s in range(2_000_000):
    h.log_step(StepRow(step=s, epoch=0, wall_s=s * 0.1, loss=1.0,
                       loss_by_t=[1.0] * N_T_BUCKETS, grad_norm_preclip=0.5, lr=3e-4, mfu=0.34,
                       tokens=1, step_ms=135.7))
"""


@pytest.mark.cpu_int
@pytest.mark.parametrize("delay_s", [0.15, 0.35])
def test_the_store_survives_a_sigkill_mid_write(tmp_path, delay_s):
    """`[S12]`'s `do_not_proceed_if`, tested with a real kill rather than a simulated tear.

    What must hold afterwards, on BOTH backends: the record parses (at most its last line is torn,
    and that line is dropped and counted); the database opens and passes `integrity_check`; every
    step in the index has a record behind it — the index may lag, never lead; and `reindex` closes
    the gap exactly.

    A single `os.write` per record is what makes the JSONL half true: a buffered writer would hold a
    partial line that the kill discards, and two syscalls per record can be interrupted between
    them. `synchronous=NORMAL` under WAL is what makes the SQLite half true against a *process*
    death — it is power loss that WAL at NORMAL trades away, and power loss is what the record is
    for.
    """
    root = tmp_path
    with subprocess.Popen(
            [sys.executable, "-c", _CHILD.format(repo=str(REPO), root=str(root))],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as child:
        assert child.stdout is not None
        assert child.stdout.readline().strip() == "ready"
        time.sleep(delay_s)
        os.kill(child.pid, signal.SIGKILL)
        assert child.wait(timeout=30) == -signal.SIGKILL

    record = read_jsonl(root / "runs" / "victim" / "metrics.jsonl")
    recorded = [r["step"] for r in record.records if r["kind"] == "step"]
    assert recorded == sorted(recorded), "the record must be intact up to its tail"
    assert len(recorded) > 50, "the kill did not land while the child was writing — no test happened"

    st = MetricStore(root / "metrics.sqlite3", runs_root=root / "runs")
    try:
        assert st._conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        indexed = [r.step for r in st.step_rows("victim")]
        assert set(indexed) <= set(recorded), "the index led the record — the ordering is wrong"
        assert len(recorded) - len(indexed) <= 1, "at most the interrupted write can be missing"
    finally:
        st.close()

    reindex(root / "metrics.sqlite3", runs_root=root / "runs")
    st = MetricStore(root / "metrics.sqlite3", runs_root=root / "runs")
    try:
        assert [r.step for r in st.step_rows("victim")] == recorded
    finally:
        st.close()


@pytest.mark.cpu_int
@pytest.mark.parametrize("n_rows", [QUERY_ROWS_CPU])
def test_latest_per_metric_is_under_the_pre_registered_bound(tmp_path, gates, n_rows):
    """`[S12].query_ms_max` — the dashboard's per-run snapshot on a large store.

    The bound is a property of the schema, not of the host: `step_metric` is `WITHOUT ROWID` and
    clustered on `(run_id, step)`, and `eval_latest` covers the EAV side, so both halves are index
    seeks whose cost does not grow with the table. That is why the row count is a PARAMETER —
    node1's gate figure is this test at `QUERY_ROWS_GATE`, not a second test.
    """
    bound_ms = gates["S12"]["thresholds"]["query_ms_max"]
    st = MetricStore(tmp_path / "m.sqlite3", runs_root=tmp_path / "runs")
    try:
        M.synthetic_index(st, run_id="bench", n_steps=n_rows)
        for i in range(30):
            st.log_eval("bench", EvalKey("pass@1", SPLITS[i % len(SPLITS)]), 0.1 + 0.001 * i,
                        step=i * 100, n=64, estimator=M.PASSK_ESTIMATOR)
        assert st.n_steps("bench") == n_rows
        best = min(_timed(st, "bench") for _ in range(5))
    finally:
        st.close()
    assert best < bound_ms, f"latest() took {best:.2f} ms at {n_rows} rows, bound {bound_ms} ms"


def _timed(st: MetricStore, run_id: str) -> float:
    t0 = time.perf_counter()
    got = st.latest(run_id)
    dt = (time.perf_counter() - t0) * 1000.0
    assert got.step is not None and got.evals
    return dt


@pytest.mark.cpu_int
def test_the_store_write_costs_a_small_fraction_of_a_reference_step(tmp_path, gates):
    """A REGRESSION guard, not the gate figure.

    `[S12].write_overhead_frac_max = 0.005` is measured on node1 in the `gpu24` tier against the
    real step time, because that is where §5.4's 135.7 ms comes from and where the filesystem is the
    one the run uses. What this asserts is that the code path stays cheap by construction — no
    `fsync` per record, no transaction per row — measured against the same reference step so that a
    change which quietly added either would show up here first, on the laptop, in seconds.
    """
    bound = gates["S12"]["thresholds"]["write_overhead_frac_max"]
    st = MetricStore(tmp_path / "m.sqlite3", runs_root=tmp_path / "runs")
    try:
        h = st.open_run(_prov("overhead"))
        for s in range(2000):
            h.log_step(_row(s))
        frac = st.write_overhead_frac(step_ms=PILOT_STEP_MS)
        stats = st.write_stats()
    finally:
        st.close()
    assert stats.n_writes >= 2000
    assert frac < bound, f"store write is {frac:.4%} of a 135.7 ms step, bound {bound:.2%}"
