"""M6's read side — the properties that decide whether the dashboard is evidence or decoration.

Each test is named after the failure it excludes, and four of them are `[S13]` states asserted on
what the code DOES rather than on what it is called:

  * the store is opened read-only, and a write is refused **at both layers** — the typed one and
    the database itself. A convention that nobody writes through is not a read-only store;
  * the connection is NOT `immutable=1`, which is tested the only way it can be: by writing through
    a second handle and requiring the view to see it. Under `immutable=1` this test fails and
    nothing else in the suite would;
  * downsampling preserves the min/max envelope EXACTLY, because a mean-downsampled grad-norm chart
    erases R8's precursor;
  * a naive `n = k` pass@k is detected even when the row's own estimator label says otherwise.

The store refuses an `estimator="naive"` row at write time (`[S15].naive_estimator_in_passk_rows`),
so the cell that has to be caught here is the one that LOOKS legitimate: the Codex estimator, a
recorded `n`, and `n = k`. That is the row a scoreboard would otherwise print as an unbiased
pass@32.
"""

from __future__ import annotations

import json
import math
import sqlite3
import sys
from pathlib import Path
from typing import Any, Iterable

import pytest

from scmd.common.schemas import ABLATIONS
from scmd.report import queries as Q
from scmd.report.queries import GREEN, INCOMPLETE, RED, StoreView, worst_status
from scmd.train.metrics import (N_T_BUCKETS, EvalKey, MetricStore, ReadOnlyStore, RunProvenance,
                                StepRow, synthetic_run)

REPO = Path(__file__).resolve().parents[2]


# ══ builders ═════════════════════════════════════════════════════════════════════════════════════
def prov(run_id: str, **kw: Any) -> RunProvenance:
    base = dict(run_id=run_id, arm="scmd", tier="smoke", corpus_id="9831f3a0501bc66a",
                config_hash="cfg0", tokenizer_id="ms16k", shard_manifest_sha="synthetic",
                git_sha="0" * 40, git_dirty=False, host="test", clip_norm=1.0, n_params=47_000_000)
    base.update(kw)
    return RunProvenance(**base)


def step(i: int, *, loss: float = 1.0, grad: float = 0.5,
         buckets: Iterable[float | None] | None = None, **kw: Any) -> StepRow:
    b = list(buckets) if buckets is not None else [loss] * N_T_BUCKETS
    return StepRow(step=i, epoch=i // 100, wall_s=0.1 * i, loss=loss, loss_by_t=b,
                   grad_norm_preclip=grad, lr=3e-4, mfu=0.34, tokens=1024, step_ms=135.7, **kw)


def build(tmp: Path, *, steps: Iterable[StepRow] = (), run_id: str = "r0",
          **provkw: Any) -> tuple[Path, Path]:
    db, runs = tmp / "m.sqlite3", tmp / "runs"
    store = MetricStore(db, runs_root=runs)
    try:
        store.open_run(prov(run_id, **provkw), now=1.7e9)
        for row in steps:
            store.log_step(run_id, row)
    finally:
        store.close()
    return db, runs


def view(tmp: Path, **kw: Any) -> StoreView:
    return StoreView(tmp / "m.sqlite3", runs_root=tmp / "runs", **kw)


def _insert_raw_step(db: Path, *, step_no: int, **values: float) -> None:
    """A step row written straight into the file, bypassing `StepRow.check`.

    This is the only way to produce the rows two tests below need, and the reason is itself worth
    recording: S12 refuses a non-finite metric at the API, and its `step_metric_is_append_only`
    trigger refuses an UPDATE even from a raw connection — so the only shape a hostile value can
    arrive in is a row some OTHER writer inserted. That is exactly the case M6 has to survive: the
    dashboard reads files it did not write.
    """
    cols = {"run_id": "r0", "step": step_no, "epoch": 0, "wall_s": 0.0, "loss": 1.0,
            "grad_norm_preclip": 0.5, "lr": 3e-4, "mfu": 0.34, "tokens": 1024, "step_ms": 1.0}
    cols.update(values)
    con = sqlite3.connect(db)
    try:
        names = ",".join(cols)
        con.execute(f"INSERT INTO step_metric ({names}) VALUES ({','.join('?' * len(cols))})",
                    tuple(cols.values()))
        con.commit()
    finally:
        con.close()


# ══ read-only ════════════════════════════════════════════════════════════════════════════════════
def test_a_write_through_the_dashboards_handle_is_refused_at_both_layers(tmp_path):
    """A dashboard that can write can corrupt a run, so the refusal must be the database's.

    Two layers, because either alone is defeatable: `MetricStore.readonly` refuses the typed API,
    and `mode=ro` refuses raw SQL. A module that only had the first would be one `store._conn`
    away from a write.
    """
    build(tmp_path, steps=[step(0)])
    with view(tmp_path) as v:
        with pytest.raises(ReadOnlyStore):
            v.store.log_step("r0", step(1))
        with pytest.raises(sqlite3.OperationalError) as exc:
            v.conn.execute("INSERT INTO event (run_id, seq, at, kind) VALUES ('r0',9,'x','y')")
        assert "readonly" in str(exc.value).lower() or "query_only" in str(exc.value).lower()


def test_the_view_is_not_immutable_so_a_live_writers_rows_appear(tmp_path):
    """`immutable=1` would freeze the view at open time and show a dead run as a healthy one.

    This is the only test in the suite that fails under `immutable=1`, and it fails for the right
    reason: the row is committed by another handle while the view is open, and the view must see it
    on the next query. Everything else about a frozen view looks exactly like a run that stopped.
    """
    db, runs = build(tmp_path, steps=[step(0)])
    with view(tmp_path) as v:
        assert v.step_range("r0") == (0, 0)
        writer = MetricStore(db, runs_root=runs)
        try:
            writer.log_step("r0", step(1))
        finally:
            writer.close()
        assert v.step_range("r0") == (0, 1), (
            "the view did not see a row committed after it opened — the handle is behaving like "
            "`immutable=1`, which is exactly the failure `_connect_readonly` exists to prevent")


def test_a_missing_store_says_the_trainer_has_not_started(tmp_path):
    with pytest.raises(FileNotFoundError, match="no metric store"):
        StoreView(tmp_path / "nope.sqlite3", runs_root=tmp_path / "runs")


# ══ downsampling ═════════════════════════════════════════════════════════════════════════════════
def test_downsampling_preserves_the_min_max_envelope_exactly(tmp_path):
    """The single spike must survive the reduction. R8's precursor IS the spike.

    2,000 steps into 7 buckets is a 285× reduction, and the one step that matters is in the middle
    of a bucket where a mean would bury it. `[S13].downsample_preserves_envelope` is asserted as an
    equality rather than a tolerance because both sides are the same SQL aggregate.
    """
    rows = [step(i, grad=0.5) for i in range(2000)]
    rows[997] = step(997, grad=97.5)
    build(tmp_path, steps=rows)
    with view(tmp_path, n_buckets=7) as v:
        s = v.series_pack("r0")["grad_norm_preclip"]
        lo, hi, n = v.column_extremes("r0", "grad_norm_preclip")
        assert (s.lo, s.hi) == (lo, hi) == (0.5, 97.5)
        assert s.n_values == n == 2000
        assert len(s.buckets) <= 7
        # and the mean alone would have hidden it: no bucket MEAN comes anywhere near the spike
        assert max(b.mean for b in s.buckets if b.mean is not None) < 5.0


def test_the_series_mean_is_row_weighted_and_not_a_mean_of_bucket_means(tmp_path):
    """The last bucket of a run holds fewer rows than the others, so the unweighted average of
    bucket means silently over-weights the newest steps — the ones a live dashboard is watched for.
    """
    rows = [step(i, loss=float(i)) for i in range(101)]        # 101 rows into 10 buckets
    build(tmp_path, steps=rows)
    with view(tmp_path, n_buckets=10) as v:
        s = v.series_pack("r0")["loss"]
        want = v.conn.execute("SELECT AVG(loss) FROM step_metric WHERE run_id='r0'").fetchone()[0]
        assert s.mean == pytest.approx(want, abs=1e-12)
        naive = sum(b.mean for b in s.buckets) / len(s.buckets)
        assert naive != pytest.approx(want, abs=1e-9), (
            "this fixture was chosen so the two differ; if they agree the test has stopped "
            "discriminating between the weighted and the unweighted mean")


def test_an_unsampled_t_bucket_stays_null_and_is_not_counted_as_a_zero(tmp_path):
    """S12 writes `None` for a t-bucket that got no samples, and 0.0 there would paint a LOW loss
    into bucket 0 — which is precisely where R8 is read."""
    rows = []
    for i in range(50):
        b: list[float | None] = [2.0] * N_T_BUCKETS
        if i % 2 == 0:
            b[0] = None
        rows.append(step(i, buckets=b))
    build(tmp_path, steps=rows)
    with view(tmp_path, n_buckets=5) as v:
        pack = v.series_pack("r0")
        assert pack["loss_t0"].n_values == 25
        assert pack["loss_t1"].n_values == 50
        assert pack["loss_t0"].mean == pytest.approx(2.0)      # not dragged down toward 1.0


def test_a_step_gap_leaves_a_hole_rather_than_an_interpolated_bucket(tmp_path):
    """A crash and a resume leave two islands of steps. Bucketing on the STEP value (not on the row
    index) is what keeps the empty span empty, so the chart can draw a break instead of inventing a
    trajectory across it."""
    rows = [step(i) for i in range(100)] + [step(i) for i in range(5000, 5100)]
    build(tmp_path, steps=rows)
    with view(tmp_path, n_buckets=50) as v:
        s = v.series_pack("r0")["loss"]
        assert s.n_rows == 200
        assert len(s.buckets) < 50, "empty buckets must be absent, not zero-filled"
        gaps = [(a.x_hi, b.x_lo) for a, b in zip(s.buckets, s.buckets[1:])
                if b.x_lo - a.x_hi > 200]
        assert gaps, "the 4,900-step hole did not survive into the bucket layout"


def test_an_infinity_is_dropped_from_the_band_and_counted(tmp_path):
    """SQLite refuses to store a NaN (it writes NULL) but stores `inf` happily, and a file written
    by anything other than `log_step` can carry one. An infinite bound would scale the axis to
    infinity and collapse every real point onto one line — a chart that is blank for a reason the
    reader cannot see."""
    db, _runs = build(tmp_path, steps=[step(i) for i in range(20)])
    _insert_raw_step(db, step_no=7000, loss=float("inf"))
    with view(tmp_path, n_buckets=4) as v:
        s = v.series_pack("r0")["loss"]
        assert s.n_nonfinite > 0
        assert s.hi is not None and math.isfinite(s.hi)
        assert all(b.hi is None or math.isfinite(b.hi) for b in s.buckets)


def test_a_nan_cannot_reach_a_not_null_column_and_becomes_null_in_a_nullable_one(tmp_path):
    """The NaN case, pinned so nobody goes looking for NaN handling that cannot be reached.

    SQLite has no NaN: it stores one as NULL. Two consequences, and the suite should own both
    rather than leaving the next reader to discover them from a crash. In a `NOT NULL` column —
    `loss`, `grad_norm_preclip`, every column R8 and the loss curve are read from — the write is
    REFUSED by the database, so a NaN cannot be in the file at all. In a nullable one (`loss_t*`,
    `ptr_frac_pred`) it lands as NULL and is indistinguishable from an unsampled bucket, which is
    why this module counts non-null values per column rather than rows per bucket.
    """
    db, _runs = build(tmp_path, steps=[step(i) for i in range(10)])
    with pytest.raises(sqlite3.IntegrityError, match="NOT NULL"):
        _insert_raw_step(db, step_no=98, loss=float("nan"))
    _insert_raw_step(db, step_no=99, loss_t0=float("nan"))
    con = sqlite3.connect(db)
    assert con.execute("SELECT loss_t0 FROM step_metric WHERE step=99").fetchone()[0] is None
    con.close()
    with view(tmp_path, n_buckets=2) as v:
        pack = v.series_pack("r0")
        assert pack["loss"].n_values == pack["loss"].n_rows == 11
        assert pack["loss_t0"].n_values == 10 and pack["loss_t0"].n_rows == 11


def test_the_parallel_reduction_returns_exactly_what_one_thread_returns(tmp_path, monkeypatch):
    """A worker count that changed the output would make `[S13].byte_stable` unsatisfiable.

    The split is by BUCKET INDEX, so the ranges are disjoint and bucket-aligned and the concatenated
    result is the single-threaded result. This test forces the parallel path on a small store
    instead of building the 400,000 rows that would trigger it naturally, because the property is
    about the split arithmetic and not about the row count.
    """
    rows = [step(i, loss=float(i % 17), grad=float(i % 5)) for i in range(1000)]
    rows[333] = step(333, loss=99.0, grad=42.0)
    build(tmp_path, steps=rows)
    with view(tmp_path, n_buckets=23) as v:
        monkeypatch.setattr(Q, "PARALLEL_MIN_ROWS", 10**9)
        single = v.series_pack("r0")
        monkeypatch.setattr(Q, "PARALLEL_MIN_ROWS", 1)
        monkeypatch.setattr(Q, "MAX_WORKERS", 4)
        parallel = v.series_pack("r0")
    assert single.keys() == parallel.keys()
    for key in single:
        assert single[key] == parallel[key], key
    assert parallel["grad_norm_preclip"].hi == 42.0


def test_a_store_with_no_rows_yields_empty_series_rather_than_raising(tmp_path):
    build(tmp_path, steps=[])
    with view(tmp_path) as v:
        pack = v.series_pack("r0")
        assert set(pack) == set(Q.SERIES_COLUMNS)
        assert all(s.is_empty and s.n_rows == 0 for s in pack.values())
        assert v.run_view("r0").n_steps == 0


def test_a_single_row_run_has_one_bucket_and_no_division_by_zero(tmp_path):
    build(tmp_path, steps=[step(0, loss=2.5)])
    with view(tmp_path) as v:
        s = v.series_pack("r0")["loss"]
        assert len(s.buckets) == 1
        assert (s.lo, s.hi, s.mean) == (2.5, 2.5, 2.5)


# ══ the scoreboard's one rule ════════════════════════════════════════════════════════════════════
def test_a_naive_n_equals_k_cell_is_detected_although_its_label_says_codex(tmp_path):
    """The dangerous cell is the one that looks right: the Codex estimator, an `n`, and `n = k`.

    `[S15]` blocks a row whose estimator SAYS `naive`, so that spelling cannot reach a store through
    the API at all. What can is a pass@32 estimated from 32 samples, which returns 0 or 1 per problem
    and carries no information about the sampling distribution. It is detected here on the numbers.
    """
    db, runs = build(tmp_path, steps=[step(0)])
    store = MetricStore(db, runs_root=runs)
    try:
        store.log_eval("r0", EvalKey("pass@32", "file"), 0.5, step=0, n=32,
                       estimator="chen2021codex", now=1.7e9)
        store.log_eval("r0", EvalKey("pass@1", "file"), 0.2, step=0, n=64,
                       estimator="chen2021codex", now=1.7e9)
    finally:
        store.close()
    with view(tmp_path) as v:
        cells = {c.metric: c for c in v.passk_cells("r0")}
        assert cells["pass@32"].is_naive and "unbiased" not in cells["pass@32"].estimator_label
        assert not cells["pass@1"].is_naive and "unbiased" in cells["pass@1"].estimator_label


def test_an_estimator_labelled_naive_is_caught_even_arriving_by_raw_sql(tmp_path):
    """The other spelling, which only a non-`MetricStore` writer can produce. Both are caught,
    because the dashboard is the second place the rule must hold and the first place a number gets
    quoted from."""
    db, _runs = build(tmp_path, steps=[step(0)])
    con = sqlite3.connect(db)
    con.execute("INSERT INTO eval_metric (run_id, step, name, metric, split, ablation, value, n, "
                "estimator, at) VALUES ('r0',0,'pass@8/file','pass@8','file','',0.3,64,'naive','x')")
    con.commit()
    con.close()
    with view(tmp_path) as v:
        cell = next(c for c in v.passk_cells("r0") if c.metric == "pass@8")
        assert cell.is_naive and "NOT an estimator" in cell.estimator_label


def test_the_five_ablations_are_a_fixed_table_with_deps_removed_first(tmp_path):
    """A missing ablation must render as a missing ROW. "We did not run it" and "it is fine" are the
    two readings of a blank line, and only one of them is compatible with R1 being the gate's first
    condition."""
    build(tmp_path, steps=[step(0)])
    with view(tmp_path) as v:
        rows = v.ablation_rows("r0")
        assert [r.ablation for r in rows][0] == "deps_removed"
        assert {r.ablation for r in rows} == set(ABLATIONS)
        assert all(r.verdict == "not measured" for r in rows)


def test_deps_removed_fails_when_withholding_the_dependencies_does_not_collapse(tmp_path):
    """R1, `[S17]` condition 1. A model that keeps scoring without its dependencies is reciting
    mathlib, and every other number on the page is then about recall rather than about proving."""
    db, runs = build(tmp_path, steps=[step(0)])
    store = MetricStore(db, runs_root=runs)
    try:
        for ab, val in (("headline", 0.40), ("deps_removed", 0.36)):
            store.log_eval("r0", EvalKey("pass@1", "file", ab), val, step=0, n=64,
                           estimator="chen2021codex", now=1.7e9)
    finally:
        store.close()
    with view(tmp_path) as v:
        row = v.ablation_rows("r0")[0]
        assert row.ablation == "deps_removed" and row.verdict == "fail"
        assert row.ratio == pytest.approx(0.9)
        r1 = next(r for r in v.run_view("r0").risks if r.rid == "R1")
        assert r1.state == "fires"


# ══ risks ════════════════════════════════════════════════════════════════════════════════════════
def test_r8_fires_on_a_spike_train_and_not_on_a_noisy_baseline(tmp_path):
    """The ratio is the worst bucket MAXIMUM over the median bucket mean. Computed from means on
    both sides it would divide one smoothed series by another and report ~1.0 straight through the
    instability."""
    calm = [step(i, grad=1.0 + (i % 3) * 0.01) for i in range(400)]
    build(tmp_path, steps=calm)
    with view(tmp_path, n_buckets=20) as v:
        assert next(r for r in v.run_view("r0").risks if r.rid == "R8").state == "clear"

    spiky = calm + [step(400 + i, grad=40.0 if i % 7 == 0 else 1.0) for i in range(200)]
    other = tmp_path / "spiky"
    other.mkdir()
    build(other, steps=spiky)
    with view(other, n_buckets=20) as v:
        r8 = next(r for r in v.run_view("r0").risks if r.rid == "R8")
        assert r8.state == "fires" and r8.value is not None and r8.value > 5.0


def test_every_risk_row_names_an_instrument_or_says_it_has_none(tmp_path):
    """`[S7b]`'s `test_every_stop_condition_names_a_live_instrument`, moved to the surface people
    read: an empty panel and a quiet risk look identical, and only one of them is good news."""
    build(tmp_path, steps=[step(i) for i in range(5)])
    with view(tmp_path) as v:
        rows = v.run_view("r0").risks
        assert [r.rid for r in rows] == [f"R{i}" for i in range(1, 16)]
        assert all(r.instrument.strip() for r in rows)
        assert all(r.state in ("fires", "clear", "no data", "no live instrument") for r in rows)
        assert all(r.detail.strip() for r in rows)


def test_the_r10_panel_names_the_metric_it_is_waiting_for(tmp_path):
    """"R8 / R9 / R10 panels populated" cannot mean "R10 is blank until P7 lands". The panel exists
    now, says which eval row would fill it, and fills when one appears."""
    db, runs = build(tmp_path, steps=[step(0)])
    with view(tmp_path) as v:
        r10 = next(r for r in v.run_view("r0").risks if r.rid == "R10")
        assert r10.state == "no data" and "proof_len_mean" in r10.detail
    store = MetricStore(db, runs_root=runs)
    try:
        store.log_eval("r0", "proof_len_mean", 3.0, step=0, now=1.7e9)
    finally:
        store.close()
    with view(tmp_path) as v:
        r10 = next(r for r in v.run_view("r0").risks if r.rid == "R10")
        assert r10.state == "fires" and r10.value == 3.0


# ══ time ═════════════════════════════════════════════════════════════════════════════════════════
def test_now_defaults_to_the_stores_own_latest_instant_rather_than_the_wall_clock(tmp_path):
    """Every age on a frozen page is measured against this. Reading the clock here is what would
    make a committed report churn on every re-render — and would make "heartbeat 42 s ago" a fact
    about the render rather than about the run."""
    db, runs = build(tmp_path, steps=[step(0)])
    store = MetricStore(db, runs_root=runs)
    try:
        store.heartbeat("r0", now=1.7e9 + 120)
    finally:
        store.close()
    with view(tmp_path) as v:
        assert v.now() == pytest.approx(1.7e9 + 120, abs=0.01)
        assert v.heartbeat_age_s("r0") == pytest.approx(0.0, abs=0.01)
    with view(tmp_path, now=1.7e9 + 300) as v:
        assert v.heartbeat_age_s("r0") == pytest.approx(180.0, abs=0.01)


# ══ the evidence manifest ════════════════════════════════════════════════════════════════════════
def test_worst_status_treats_an_unknown_string_as_red():
    assert worst_status(GREEN, INCOMPLETE) == INCOMPLETE
    assert worst_status(GREEN, RED, INCOMPLETE) == RED
    assert worst_status("mostly fine") == RED


def test_the_derived_status_never_flatters_the_committed_one():
    """The re-derivation is a SUBSET of `tools/scoreboard.py`'s rule — it cannot see the raw session
    log, so it cannot re-check attestations. A subset that can only move a badge downwards is safe;
    one that could move it upwards would be a second authority, and the dashboard would become the
    place where a stage quietly turns green."""
    m = Q.load_manifest()
    assert m.stages, "no committed reports found — this test needs reports/*.json"
    for st in m.stages:
        assert st.status == worst_status(st.status_committed, st.status_derived)
        if st.status_committed != GREEN:
            assert st.status != GREEN, f"{st.stage} would render green from a non-green report"


def test_the_derived_status_agrees_with_the_scoreboard_authority():
    """Over every committed report, against `tools/scoreboard.py:compute_status` itself.

    Imported HERE and not in `queries.py`: M6 reading a script out of `tools/` at import time would
    make the dashboard fail to import because of an unrelated edit to the scoreboard's argument
    parser. The agreement is a test, so it is checked without being depended on.
    """
    sys.path.insert(0, str(REPO / "tools"))
    try:
        import scoreboard                                     # type: ignore[import-not-found]
    finally:
        sys.path.pop(0)
    gates = Q.load_gates()
    for st in Q.load_manifest().stages:
        report = json.loads((REPO / "reports" / st.path).read_text(encoding="utf-8"))
        authority, _reasons = scoreboard.compute_status(report, gates.get(st.stage, {}))
        assert st.status == authority, (
            f"{st.stage}: the dashboard would render {st.status} where the scoreboard computes "
            f"{authority}")


def test_a_manifest_with_one_incomplete_stage_cannot_be_green():
    """`[S13].do_not_proceed_if`, at the level of the data structure: `Manifest.status` is the WORST
    stage status, so a single INCOMPLETE report decides the whole page."""
    m = Q.load_manifest()
    stages = list(m.stages)
    assert stages
    hurt = Q.Manifest(stages=tuple(stages), reports_dir=m.reports_dir)
    assert hurt.status == worst_status(*(s.status for s in stages))
    if any(s.status != GREEN for s in stages):
        assert hurt.status != GREEN


def test_an_unreadable_report_is_skipped_rather_than_taking_the_dashboard_down(tmp_path):
    (tmp_path / "S99-M9-broken.json").write_text("{not json", encoding="utf-8")
    (tmp_path / "S98-M9-ok.json").write_text(json.dumps(
        {"stage": "S98", "module": "M9", "status": "green", "tests": {"totals": {"passed": 1}}}),
        encoding="utf-8")
    m = Q.load_manifest(tmp_path)
    assert [s.stage for s in m.stages] == ["S98"]


def test_stages_sort_numerically_with_their_letter_suffix_after_the_number():
    got = sorted(["S10", "S2", "S8b", "S8", "S0b", "S0"], key=Q.stage_sort_key)
    assert got == ["S0", "S0b", "S2", "S8", "S8b", "S10"]


# ══ gates ════════════════════════════════════════════════════════════════════════════════════════
def test_the_reference_values_are_read_from_gates_toml_and_not_transcribed():
    """`[S9]`'s four throughput pins have now moved TWICE — 2026-08-03 when `Lp` went 32 → 80, and
    2026-08-04 when the adopted stack (`torch.compile` + a cross-attention `BlockMask`) was defaulted
    on. A transcribed 135.7 ms would still be drawn beside a 225.5 ms run, which is a chart that lies
    quietly, and a transcribed 341.9 would now lie the other way. Two moves in two days is the
    argument: this value has to be READ."""
    s9 = Q.thresholds(Q.load_gates(), "S9")
    assert s9["pilot_step_ms"] == pytest.approx(225.533)
    s13 = Q.thresholds(Q.load_gates(), "S13")
    assert s13["render_ms_3m_rows_max"] == 5000.0
    assert s13["external_urls_max"] == 0
    assert s13["byte_stable"] is True and s13["downsample_preserves_envelope"] is True


def test_the_synthetic_fixture_run_populates_every_drawn_column(tmp_path):
    """The committed fixture generator is S12's, and the dashboard must be exercised on the shape it
    produces — a decaying loss, a warm-up spike train, NULL t-buckets and a pointer fraction."""
    db, runs = tmp_path / "m.sqlite3", tmp_path / "runs"
    store = MetricStore(db, runs_root=runs)
    try:
        synthetic_run(store, run_id="smoke", n_steps=300, eval_every=100)
    finally:
        store.close()
    with view(tmp_path) as v:
        pack = v.series_pack("smoke")
        for col in Q.SERIES_COLUMNS:
            assert not pack[col].is_empty, f"{col} is empty in the synthetic fixture"
        assert any(pack[c].n_values < pack[c].n_rows for c in Q.T_COLUMNS), (
            "no t-bucket is ever unsampled in this fixture, so the NULL path is untested")
