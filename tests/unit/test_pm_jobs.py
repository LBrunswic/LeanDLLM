"""M8's job board — the properties that decide whether an ETA is information or decoration.

Every test here is named after a wrong answer that a plausible implementation gives, and four of
them are wrong answers this module actually gave before the live store refuted them:

  * trusting `status` or `finished_at` reports every run in the project as live, forever, because
    no scmd systemd unit exists and `ExecStopPost=finalize` has never run (WR-71);
  * anchoring "now" on the store's newest timestamp — which is right for a committed report and
    catastrophic here — makes a store full of corpses read as fully healthy;
  * calling a gone PID `dead` labels the three S16 smoke runs as crashes when each did exactly what
    `--steps 60280` asked;
  * checking `/proc` for a node1 PID from the laptop calls a live 33-hour run dead.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pytest

from scmd.pm.jobs import (
    ATTENTION_WINDOW_S,
    GONE_AFTER_S,
    STALE_AFTER_S,
    JobState,
    LivenessBasis,
    TargetBasis,
    comparisons,
    connect_readonly,
    fmt_duration,
    job_views,
    leases,
)
from scmd.pm.jobs import store as open_store
from scmd.train.metrics import N_T_BUCKETS, MetricStore, RunProvenance, StepRow, utc_stamp

T0 = 1.7e9          # the instant every run in this file is opened at


def gone_pid() -> int:
    """A PID that is certainly not running.

    Not a large constant: `pid_max` is configurable and a hard-coded 4194304 is a test that passes
    on the author's box. Not `1` either — that is `init`, which is how the first draft of this file
    accidentally asserted that a dead run was stalled. Spawn something trivial, reap it, and check.
    """
    import subprocess
    import sys

    p = subprocess.Popen([sys.executable, "-c", "pass"])
    p.wait()
    if Path(f"/proc/{p.pid}").exists():
        pytest.skip(f"pid {p.pid} was reused between reap and check")
    return p.pid


def prov(run_id: str, **kw: Any) -> RunProvenance:
    base = dict(run_id=run_id, arm="scmd", tier="pilot40m", corpus_id="9831f3a0501bc66a",
                config_hash="cfg0", tokenizer_id="ms16k", shard_manifest_sha="synthetic",
                git_sha="0" * 40, git_dirty=False, host="test", clip_norm=1.0, n_params=47_000_000)
    base.update(kw)
    return RunProvenance(**base)


def step(i: int, *, step_ms: float = 500.0, loss: float = 1.0) -> StepRow:
    return StepRow(step=i, epoch=i // 100, wall_s=0.5 * i, loss=loss,
                   loss_by_t=[loss] * N_T_BUCKETS, grad_norm_preclip=0.5, lr=3e-4, mfu=0.5,
                   tokens=1024, step_ms=step_ms, vram_peak_gb=11.0)


def build(tmp: Path, *, run_id: str = "r0", steps: Iterable[StepRow] = (),
          total_steps: int | None = 1000, heartbeat_at: float | None = None,
          pid: int = 999_999, **provkw: Any) -> Path:
    """A store with one run. `total_steps` goes in through the `start` event, which is where the
    real trainer puts it and therefore where this module must read it from."""
    db, runs = tmp / "m.sqlite3", tmp / "runs"
    st = MetricStore(db, runs_root=runs)
    try:
        st.open_run(prov(run_id, pid=pid, **provkw), now=T0)
        if total_steps is not None:
            st.event(run_id, "start", {"spec": {"total_steps": total_steps}})
        for row in steps:
            st.log_step(run_id, row)
        if heartbeat_at is not None:
            st.heartbeat(run_id, now=heartbeat_at)
    finally:
        st.close()
    return db


def only(db: Path, **kw: Any):
    with open_store(db) as conn:
        views = job_views(conn, **kw)
    assert len(views) == 1
    return views[0]


# ══ the two columns that must never be believed ══════════════════════════════════════════════════
def test_a_completed_run_is_not_reported_live_although_status_says_running(tmp_path):
    """The S17 SCMD arm's exact shape: target reached, `status` still 'running', heartbeat a day
    old because a finished run necessarily stops beating. Any implementation that reads `status`
    says `running`; any that reads only the heartbeat says the project's one successful run died.
    """
    db = build(tmp_path, steps=[step(i) for i in (998, 999, 1000)], total_steps=1000,
               heartbeat_at=T0 + 500)
    with connect_readonly(db) as conn:
        raw = conn.execute("SELECT status, finished_at FROM run").fetchone()
    assert raw["status"] == "running" and raw["finished_at"] is None, (
        "the premise of this test is that the store's own columns are unusable; if the trainer "
        "gained a finalizer, this module should read it as corroboration and this test rewritten")

    v = only(db, now=T0 + 100_000)
    assert v.state is JobState.COMPLETE
    assert v.basis is LivenessBasis.TARGET_REACHED
    assert v.progress == 1.0


def test_the_select_does_not_mention_status_or_finished_at():
    """A structural guard, not a behavioural one. Someone will one day add a column to the board
    and reach for the two that look authoritative; this fails in that commit rather than three
    weeks later when every run silently reads `running` again."""
    from scmd.pm.jobs import RUN_SELECT

    assert "status" not in RUN_SELECT, "job_views must not select `status`"
    assert "finished_at" not in RUN_SELECT, "job_views must not select `finished_at`"


# ══ liveness ═════════════════════════════════════════════════════════════════════════════════════
def test_a_fresh_heartbeat_is_running(tmp_path):
    db = build(tmp_path, steps=[step(1)], heartbeat_at=T0 + 10)
    v = only(db, now=T0 + 10 + STALE_AFTER_S / 2)
    assert v.state is JobState.RUNNING and v.basis is LivenessBasis.HEARTBEAT_FRESH


def test_a_stale_heartbeat_with_a_live_process_is_stalled_not_ended(tmp_path):
    """A hang and an exit are different operations problems: one is `py-spy dump`, the other is
    `relaunch`. The PID is the only evidence that separates them."""
    import os

    db = build(tmp_path, steps=[step(1)], heartbeat_at=T0, pid=os.getpid())
    v = only(db, now=T0 + GONE_AFTER_S * 5, same_host=True, host="test")
    assert v.state is JobState.STALLED
    assert v.basis is LivenessBasis.HEARTBEAT_STALE_PID_ALIVE


def test_a_run_that_stopped_short_is_ended_early_and_never_called_dead(tmp_path):
    """The three S16 smoke runs, exactly: 60,280 steps of a declared 301,400, stale heartbeat, PID
    long gone — and each one stopped because `--steps 60280` said to. The store holds no signal
    that separates that from a crash, so the board must not claim one."""
    db = build(tmp_path, steps=[step(i) for i in (60_279, 60_280)], total_steps=301_400,
               heartbeat_at=T0, pid=gone_pid())
    v = only(db, now=T0 + 3 * 86_400, same_host=True, host="test")
    assert v.state is JobState.ENDED_EARLY
    assert not hasattr(JobState, "DEAD"), (
        "a `dead` state cannot be justified from this store; see JobState's docstring")


def test_a_pid_is_not_checked_when_the_board_is_rendered_off_host(tmp_path):
    """node1's PID 130592 does not exist on the laptop. A board that checked `/proc` anyway would
    report the live AR arm as gone, which is the same class of error as trusting `status` — an
    absence of evidence read as evidence of absence."""
    db = build(tmp_path, steps=[step(1)], heartbeat_at=T0, pid=gone_pid(), host="node1")
    v = only(db, now=T0 + 3 * 86_400, same_host=False)
    assert v.basis is LivenessBasis.HEARTBEAT_STALE, "off-host must not claim PID evidence"
    v_onhost = only(db, now=T0 + 3 * 86_400, same_host=True, host="node1")
    assert v_onhost.basis is LivenessBasis.HEARTBEAT_STALE_PID_GONE


def test_now_is_the_wall_clock_and_not_the_stores_newest_stamp(tmp_path):
    """`StoreView.now()` uses the store's newest timestamp, which is correct for a committed report
    and inverts the answer here: if every run is dead, the newest stamp IS the last corpse's
    heartbeat, age 0, and the board shows a healthy fleet. The trap fires only when everything is
    broken — which is when the board is read."""
    db = build(tmp_path, steps=[step(1)], total_steps=1000, heartbeat_at=T0)
    stale = only(db, now=T0 + 10 * GONE_AFTER_S)
    assert stale.state is JobState.ENDED_EARLY
    fresh = only(db, now=T0)                      # the store's own newest stamp
    assert fresh.state is JobState.RUNNING, (
        "pinning now to the store's newest stamp is what StoreView does; it must not be the "
        "default here")


def test_a_run_with_no_steps_and_no_heartbeat_is_unknown_not_dead(tmp_path):
    db = build(tmp_path, steps=[], heartbeat_at=None)
    v = only(db, now=T0 + 86_400)
    assert v.state is JobState.UNKNOWN and v.basis is LivenessBasis.NO_SIGNAL


# ══ the target ═══════════════════════════════════════════════════════════════════════════════════
def test_the_target_comes_from_the_runs_own_start_event(tmp_path):
    """Not from `configs/*.toml`. A config edited mid-run must not move a running job's finish
    line, and a run launched from another commit still reports against what it was launched with."""
    db = build(tmp_path, steps=[step(1)], total_steps=263_800)
    v = only(db, now=T0 + 10)
    assert v.target_steps == 263_800
    assert v.target_basis is TargetBasis.CONFIG_DECLARED


def test_a_run_with_no_start_event_reports_no_target_rather_than_guessing(tmp_path):
    db = build(tmp_path, steps=[step(1)], total_steps=None, heartbeat_at=T0)
    v = only(db, now=T0 + 10)
    assert v.target_steps is None
    assert v.target_basis is TargetBasis.UNKNOWN
    assert v.progress is None
    assert v.eta.finish_at is None and v.eta.seconds_remaining is None


# ══ the ETA ══════════════════════════════════════════════════════════════════════════════════════
def test_the_eta_is_remaining_steps_times_the_recent_rate(tmp_path):
    db = build(tmp_path, steps=[step(i, step_ms=500.0) for i in range(1, 101)],
               total_steps=1_100, heartbeat_at=T0 + 50)
    v = only(db, now=T0 + 50)
    assert v.eta.steps_remaining == 1_000
    assert v.eta.seconds_remaining == pytest.approx(500.0)      # 1000 x 0.5 s
    assert v.eta.finish_at == utc_stamp(T0 + 50 + 500.0), "heartbeat + remaining, to the ms"


def test_the_recent_rate_wins_over_the_lifetime_rate_and_the_disagreement_is_reported(tmp_path):
    """A resume, a `torch.compile` warm-up or a thermal event changes the rate, and a lifetime mean
    drags the ETA hours out. The window is used — and the ratio is carried beside it, because a
    recent window is also exactly how you fool yourself."""
    slow = [step(i, step_ms=2_000.0) for i in range(1, 3_001)]
    fast = [step(i, step_ms=100.0) for i in range(3_001, 5_001)]
    db = build(tmp_path, steps=slow + fast, total_steps=6_000, heartbeat_at=T0 + 10)
    v = only(db, now=T0 + 10)
    assert v.eta.step_ms == pytest.approx(100.0), "the last 2,000 steps are all fast"
    assert v.eta.lifetime_step_ms == pytest.approx(1_240.0)
    assert v.eta.seconds_remaining == pytest.approx(100.0)      # 1000 x 0.1 s
    assert v.eta.rate_disagreement == pytest.approx(100.0 / 1_240.0)


def test_a_run_that_is_not_advancing_gets_no_finish_date(tmp_path):
    """A countdown to a moment that will never arrive is worse than no countdown. The outstanding
    work is still reported, because that is what a human needs to decide whether to resume."""
    db = build(tmp_path, steps=[step(i) for i in (1, 2)], total_steps=1_000, heartbeat_at=T0)
    v = only(db, now=T0 + 10 * GONE_AFTER_S)
    assert v.state is JobState.ENDED_EARLY
    assert v.eta.finish_at is None and v.eta.seconds_remaining is None
    assert v.eta.steps_remaining == 998


def test_the_eta_is_anchored_on_the_heartbeat_not_on_the_render(tmp_path):
    """Anchoring on wall-clock makes the finish time slide forward every time the page refreshes,
    which reads as a run getting slower. Anchoring on the last heartbeat makes it a fixed claim
    that can be checked against what actually happened."""
    db = build(tmp_path, steps=[step(i, step_ms=1_000.0) for i in range(1, 11)],
               total_steps=110, heartbeat_at=T0 + 10)
    a = only(db, now=T0 + 10)
    b = only(db, now=T0 + 10 + STALE_AFTER_S / 2)      # both still RUNNING; only the render moved
    assert a.state is b.state is JobState.RUNNING
    assert a.eta.finish_at == b.eta.finish_at


# ══ attention ════════════════════════════════════════════════════════════════════════════════════
def test_a_recent_early_stop_needs_attention_and_a_three_day_old_one_does_not(tmp_path):
    """Same state, same evidence, different question. A board that never lets go of Tuesday's
    smoke probe stops being read for tonight's crash."""
    db = build(tmp_path, steps=[step(1)], total_steps=1_000, heartbeat_at=T0)
    recent = only(db, now=T0 + ATTENTION_WINDOW_S / 2)
    old = only(db, now=T0 + 3 * 86_400)
    assert recent.state is old.state is JobState.ENDED_EARLY
    assert recent.needs_attention and not old.needs_attention


# ══ the rest of the store ════════════════════════════════════════════════════════════════════════
def test_comparisons_and_leases_are_surfaced(tmp_path):
    db, runs = tmp_path / "m.sqlite3", tmp_path / "runs"
    st = MetricStore(db, runs_root=runs)
    try:
        st.open_run(prov("a"), now=T0)
        st.open_run(prov("b", arm="ar"), now=T0)
        st.declare_comparison("r4_pass1_file", arm_a="a", arm_b="b", metric="pass@1/file",
                              rule={"test": "mcnemar", "alpha": 0.05}, git_sha="0" * 40)
        st.record_lease("gpu0", run_id="a", host="test", pid=1, note="pilot40m")
    finally:
        st.close()
    with open_store(db) as conn:
        comps, held = comparisons(conn), leases(conn)
    assert [c["name"] for c in comps] == ["r4_pass1_file"]
    assert comps[0]["verdict"] == "undecided", "declared is not decided"
    assert held[0]["gpu_key"] == "gpu0" and held[0]["run_id"] == "a"


def test_a_missing_store_says_the_trainer_has_not_started(tmp_path):
    with pytest.raises(FileNotFoundError, match="no metric store"):
        connect_readonly(tmp_path / "nope.sqlite3")


def test_the_connection_refuses_a_write_at_the_statement_layer(tmp_path):
    """`mode=ro` and `query_only=1` fail differently — one at open, one at statement time — and a
    PM tool holding a writable handle on a store a 33-hour run is appending to is the one bug in
    this package worth being paranoid about."""
    import sqlite3

    db = build(tmp_path, steps=[step(1)])
    with open_store(db) as conn, pytest.raises(sqlite3.OperationalError):
        conn.execute("UPDATE run SET arm='hacked'")


def test_the_context_manager_actually_closes_the_handle(tmp_path):
    """`with sqlite3.connect(...)` commits and does NOT close, which is a leaked descriptor per
    poll in the supervisor's 60-second loop over a twelve-hour night."""
    import sqlite3

    db = build(tmp_path, steps=[step(1)])
    with open_store(db) as conn:
        pass
    with pytest.raises(sqlite3.ProgrammingError):
        conn.execute("SELECT 1")


@pytest.mark.parametrize("seconds,expected", [
    (None, "—"), (45, "45 s"), (600, "10 m"), (46_754, "13.0 h"), (242_000, "2.80 d"),
])
def test_durations_read_at_a_glance(seconds, expected):
    assert fmt_duration(seconds) == expected
