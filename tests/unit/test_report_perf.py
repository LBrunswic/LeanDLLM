"""`[S13].render_ms_3m_rows_max` — the whole dashboard over a 3M-row store, in the `cpu` tier.

WHY THE BOUND IS 5 SECONDS AND NOT "FAST ENOUGH"
───────────────────────────────────────────────
A live page refreshes every 15 s. A render that takes longer than a fraction of that is a dashboard
whose pages overlap, and at 100 epochs × 2,848 steps the main run's own store is 284,800 rows before
anyone else's. Three million is roughly ten such runs, or — as it is built here — ONE run ten times
longer than the plan's, which is the harsher shape: a single run page has to aggregate every row in
one pass, where ten runs of 300k would be ten independent clustered scans.

WHAT THE COST ACTUALLY IS, MEASURED
───────────────────────────────────
One `GROUP BY` over the run's clustered rows with four aggregates per drawn column, plus S12's
pre-clip audit. Single-threaded that is ~4.5 s per 3M rows on this laptop and the gate would be a
coin toss; split across bucket-aligned worker ranges it is 0.87 s at 6 workers and 0.68 s at 12
[m, laptop, idle], because `sqlite3` releases the GIL for the duration of a statement. The split is
exact — disjoint step ranges, aligned to bucket boundaries — so it changes the speed and not the
answer, which `test_report_queries.py` asserts directly.

THE NUMBER IS CONTENTION-SENSITIVE, AND THE TEST SAYS SO
────────────────────────────────────────────────────────
This measures a CPU-bound scan, so a machine running two other pytest suites produces two to five
times the figure. The reading is therefore the MINIMUM of several renders — a scheduler hiccup can
only make a run slower — and the failure message prints the load average, so the next person can
tell a regression from a busy laptop without re-deriving it.

THE FIXTURE IS BUILT ONCE AND KEPT
──────────────────────────────────
Writing 3M rows costs ~25 s idle and much more on a loaded box, which is more than the thing it
measures. It is therefore built into a stable directory keyed by row count and `METRIC_SCHEMA`, and
reused by later sessions after a cheap validation (the run row exists and `MAX(step)` is right). A
benchmark whose fixture costs a minute on every run is a benchmark that gets deleted by whoever next
has to run the suite. `SCMD_S13_BENCH_DIR` moves it if `/tmp` is the wrong filesystem.
"""

from __future__ import annotations

import os
import shutil
import tempfile
import time
from pathlib import Path

import pytest

from scmd.common.schemas import METRIC_SCHEMA
from scmd.report import queries as Q
from scmd.report.queries import StoreView
from scmd.report.render import render
from scmd.train.metrics import MetricStore, synthetic_index

#: The plan's number. Not reduced to make the test comfortable: at a smaller row count the
#: measurement would stop being about the claim `[S13]` makes.
ROWS = 3_000_000
RUN_ID = "bench-render"
REPEATS = 3


def _bench_dir() -> Path:
    base = Path(os.environ.get("SCMD_S13_BENCH_DIR") or tempfile.gettempdir())
    return base / f"scmd-s13-bench-r{ROWS}-schema{METRIC_SCHEMA}"


def _usable(db: Path) -> bool:
    """Is a cached bench store complete? Two instant queries — a `MAX` on the primary key is an
    index seek, so validation costs nothing even at 3M rows."""
    if not db.exists():
        return False
    try:
        with StoreView(db, runs_root=db.parent / "runs") as v:
            rng = v.step_range(RUN_ID)
            return rng is not None and rng == (0, ROWS - 1)
    except Exception:                          # noqa: BLE001 — any damage means "rebuild"
        return False


@pytest.fixture(scope="session")
def bench_store(tmp_path_factory) -> tuple[Path, Path]:
    """3M rows through `synthetic_index` — INDEX ONLY, and the name says why that is legitimate.

    Those rows are in no JSONL record, so `reindex()` would erase them. That is exactly right here:
    the dashboard reads the index and never the record, and writing 3M rows through the durable path
    would spend minutes producing 1.2 GB of JSONL that nothing in this measurement reads.

    Built beside and moved into place, so a session killed halfway leaves no half-built store for
    the next one to trust — and two concurrent sessions cannot corrupt each other's fixture.
    """
    final = _bench_dir()
    if _usable(final / "m.sqlite3"):
        return final / "m.sqlite3", final / "runs"

    staging = Path(tmp_path_factory.mktemp("s13-bench-build"))
    store = MetricStore(staging / "m.sqlite3", runs_root=staging / "runs")
    try:
        synthetic_index(store, run_id=RUN_ID, n_steps=ROWS)
    finally:
        store.close()
    try:
        os.rename(staging, final)
    except OSError:
        # Another session won the race, or `final` is on a different filesystem. Either way the
        # staged copy is complete and usable where it stands.
        if _usable(final / "m.sqlite3"):
            shutil.rmtree(staging, ignore_errors=True)
            return final / "m.sqlite3", final / "runs"
        return staging / "m.sqlite3", staging / "runs"
    return final / "m.sqlite3", final / "runs"


@pytest.mark.cpu_int
def test_three_million_rows_render_inside_the_pre_registered_budget(bench_store):
    db, runs = bench_store
    limit = float(Q.thresholds(Q.load_gates(), "S13")["render_ms_3m_rows_max"])
    times: list[float] = []
    for _ in range(REPEATS):
        with StoreView(db, runs_root=runs) as v:
            t0 = time.perf_counter()
            site = render(v, live=False, generated_at="1970-01-01T00:00:00.000Z")
            times.append((time.perf_counter() - t0) * 1000.0)
        assert len(site.pages) == 4
    best = min(times)
    load = os.getloadavg()
    print(f"\n[S13] render_ms_3m_rows = {best:.0f} ms over {ROWS:,} rows "
          f"({len(Q.SERIES_COLUMNS)} columns), bound {limit:.0f} ms; "
          f"all {[round(t) for t in times]} ms, load {load[0]:.1f}")
    assert best <= limit, (
        f"{best:.0f} ms against the pre-registered {limit:.0f} ms (all repeats "
        f"{[round(t) for t in times]} ms, 1-minute load average {load[0]:.1f} on "
        f"{os.cpu_count()} cores). This is a CPU-bound scan: a load average near or above the core "
        "count means the machine is the finding, not the renderer — re-run on an idle box before "
        "concluding anything. If it is genuinely slower, the knob is the drawn column list "
        "(`queries.SERIES_COLUMNS`) and the worker cap (`queries.MAX_WORKERS`), not the bucket "
        "count, which costs nothing per row.")


@pytest.mark.cpu_int
def test_the_envelope_survives_a_three_million_row_reduction(bench_store):
    """`[S13].downsample_preserves_envelope` at the scale it is claimed for: 3M rows into 600
    buckets is a 5,000× reduction, and the extremes must still be the true ones."""
    db, runs = bench_store
    with StoreView(db, runs_root=runs) as v:
        pack = v.series_pack(RUN_ID)
        for col in ("loss", "grad_norm_preclip", "loss_t0"):
            lo, hi, n = v.column_extremes(RUN_ID, col)
            s = pack[col]
            assert (s.lo, s.hi) == (lo, hi), col
            assert s.n_values == n, col
        assert len(pack["loss"].buckets) <= Q.N_BUCKETS


@pytest.mark.cpu_int
def test_the_parallel_split_is_what_a_single_thread_would_have_produced(bench_store):
    """At the scale where the split actually engages. `test_report_queries.py` proves the same
    property on a small store by forcing the path; this one runs it where it is real, because a
    3M-row store is the only place a bucket-boundary arithmetic error would show up as a wrong
    number rather than as an empty range."""
    db, runs = bench_store
    with StoreView(db, runs_root=runs) as v:
        parallel = v.series_pack(RUN_ID, ("loss", "grad_norm_preclip"))
        rng = v.step_range(RUN_ID)
        assert rng is not None
        lo, hi = rng
        width = max(1, (hi - lo + 1 + v.n_buckets - 1) // v.n_buckets)
        sql_rows = v.conn.execute(
            f"SELECT (step - {lo}) / {width} AS b, MIN(step), MAX(step), COUNT(*), "
            "MIN(loss), MAX(loss), SUM(loss), COUNT(loss), MIN(grad_norm_preclip), "
            "MAX(grad_norm_preclip), SUM(grad_norm_preclip), COUNT(grad_norm_preclip) "
            "FROM step_metric WHERE run_id=? GROUP BY b ORDER BY b", (RUN_ID,)).fetchall()
    assert len(sql_rows) == len(parallel["loss"].buckets)
    for row, b in zip(sql_rows, parallel["loss"].buckets):
        assert (int(row[1]), int(row[2]), int(row[3])) == (b.x_lo, b.x_hi, b.n_rows)
        assert (float(row[4]), float(row[5])) == (b.lo, b.hi)


@pytest.mark.cpu_int
def test_the_registry_page_does_not_scan_the_whole_run_to_show_a_last_value(bench_store):
    """`last_step()` is one clustered seek on a `WITHOUT ROWID` table keyed `(run_id, step)`. If it
    ever became a scan, the 15 s refresh would be spending seconds on a single number."""
    db, runs = bench_store
    with StoreView(db, runs_root=runs) as v:
        t0 = time.perf_counter()
        last = v.store.last_step(RUN_ID)
        dt = (time.perf_counter() - t0) * 1000.0
    assert last is not None and last.step == ROWS - 1
    assert dt < 250.0, f"last_step took {dt:.1f} ms — that is a scan, not a seek"
