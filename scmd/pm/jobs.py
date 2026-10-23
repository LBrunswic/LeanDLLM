"""What is running on this box, how far along is it, and when will it end.

M6 already renders the metric store, and this is deliberately not that. `scmd.report` answers
*"what is this run doing"* — loss curves, MFU, the risk panel — for a reader who already knows the
run is alive. This module answers the two operations questions that have no home anywhere in the
repo: **is it still alive**, and **when does it finish**. Neither is a training metric, and neither
can be read off the store's own columns without getting it wrong.

`status` AND `finished_at` ARE NOT EVIDENCE, AND THE STORE SAYS SO IN THE WRONG DIRECTION
──────────────────────────────────────────────────────────────────────────────────────────
`metrics.py` sets `status = 'running'` when a run starts and comments that `ExecStopPost=finalize`
is what makes a stale `running` on a dead unit "ALWAYS a real anomaly rather than an ambiguous
one". That reasoning is sound and its premise is false: **there is no scmd systemd unit on node1**
(`WORK_REVIEW` WR-71), so `finalize` has never run, `finished_at` is NULL for every run ever
recorded, and `status` reads `'running'` for all eight — including the S17 SCMD arm that completed
on 2026-08-07 and two probes that died on 2026-08-04.

So a job board that trusts either column reports 100% of runs as live, forever. Both are refused
here structurally: `job_views` never selects them, and `LivenessBasis` records which evidence
actually decided each verdict. When a supervisor unit exists and backfills `finished_at`, this
module should gain it as *corroboration* — never as the primary, because a run killed by `Xid 79`
will never write one.

WALL CLOCK, NOT THE STORE'S OWN NEWEST STAMP
────────────────────────────────────────────
`StoreView.now()` defaults to the newest timestamp the store contains, which is exactly right for a
committed report: it makes "heartbeat 30 s before the last thing that happened" a fact about the
run rather than about the render. It is exactly wrong here. Liveness is measured against the
*present*, and if every run is dead then the newest stamp in the store IS the last dead run's
heartbeat — age 0, and the board shows a corpse as healthy. The trap only fires when everything is
broken, which is when the board is read. `now` is the wall clock, and a caller may pin it for tests.

THE TARGET IS THE RUN'S OWN DECLARATION, NOT TODAY'S CONFIG
───────────────────────────────────────────────────────────
`total_steps` is not a column. It is `spec.total_steps` inside the one `start` event each run
writes, which is the run's own resolved `RunSpec` — so a config edited mid-run cannot retroactively
move a running job's finish line, and a run from a different commit still reports against what it
was actually launched with.

One thing that source cannot see: `scmd.train.run --steps N` overrides the target at launch and is
not recorded. The S16 smoke runs are the live example — each declares 301,400 and stopped at 60,280
having done exactly what was asked. A run short of target with a stale heartbeat is therefore
`ENDED_SHORT`, never `DEAD`: the board reports the ambiguity instead of guessing, and
`TargetBasis.CONFIG_DECLARED` is on every row so the number is never mistaken for a measurement.

RATE: RECENT, WITH THE LIFETIME RATE BESIDE IT
──────────────────────────────────────────────
The ETA uses the mean `step_ms` of the last `RATE_WINDOW_STEPS` steps, because a resume, a
`torch.compile` warm-up or a thermal event changes the rate and the lifetime mean would drag an ETA
hours off. But a recent window is also how you fool yourself, so `lifetime_step_ms` is carried on
every row and `rate_disagreement` states the ratio: the two agreeing is the evidence that the
window is representative, and the GPU KB's finding 23 is the standing reminder that a rate measured
while something else shares the card is not this run's rate.
"""

from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Mapping
from contextlib import closing
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path
from typing import Any, Final

from scmd.train.metrics import utc_epoch, utc_stamp

#: How many trailing steps the ETA's rate is averaged over. ~16 min of pilot-40M wall clock at
#: 460 ms/step: long enough that checkpoint stalls average out, short enough that a rate change
#: from a resume is visible within one board refresh rather than one epoch.
RATE_WINDOW_STEPS: Final[int] = 2_000

#: A heartbeat rides on a completed optimizer step (`metrics.py`: that is what makes it mean "the
#: loop completed a step"), and `[supervise].heartbeat_s` is 60 in every shipped config
#: (`configs/base.toml`), so this is three intervals. It was sized as six intervals of a 30 s beat,
#: so that a checkpoint write, a slow epoch boundary and one missed beat do not between them
#: declare a healthy run dead; at 60 s that margin is halved, and whether to restore it (360 s) is
#: the maintainer's value choice (WP-M X4-07), not this comment's. Raise it, never lower it: a false DEAD on a live 33-hour run is the
#: expensive direction, since the operator's response to DEAD is to relaunch onto a held card.
STALE_AFTER_S: Final[float] = 180.0

#: Beyond this a stale run is not "between beats" under any story, so the board stops hedging and
#: says the run is over. Twenty minutes covers the longest legitimate gap observed — a checkpoint
#: write plus an eval pass — with an order of margin.
GONE_AFTER_S: Final[float] = 1_200.0

#: How recently a run must have stopped for `ENDED_EARLY` to be an operations question rather than
#: history. Six hours: long enough to cover a night's sleep minus the morning read, short enough
#: that three-day-old smoke probes do not sit at the top of the board forever.
ATTENTION_WINDOW_S: Final[float] = 21_600.0


class JobState(StrEnum):
    """What the board says about a run.

    THERE IS NO `dead`, AND ITS ABSENCE IS THE POINT. An earlier draft of this file had one, and
    the live store refuted it in one run: the three S16 smoke runs stopped at 60,280 steps of a
    declared 301,400 having done exactly what `--steps 60280` asked, and every test for "dead" —
    stale heartbeat, PID gone, short of target — is true of all three. A gone PID is equally
    consistent with a clean exit and with `Xid 79`, because the process is absent either way, and
    with no finalizer writing `finished_at` (WR-71) the store holds no third signal to separate
    them. `ENDED_EARLY` is therefore what the evidence supports, and the board says which of the
    two it cannot rule out rather than picking the dramatic one.
    """

    RUNNING = "running"            # heartbeat inside STALE_AFTER_S
    COMPLETE = "complete"          # reached its declared target; nothing owed
    STALLED = "stalled"            # heartbeat stale, process still present — a hang, recoverable
    ENDED_EARLY = "ended_early"    # stopped short of target: a crash OR a `--steps` cap, undecidable
    UNKNOWN = "unknown"            # no heartbeat and no steps: the run row exists and nothing else


class LivenessBasis(StrEnum):
    """Which evidence decided the state. On the row so a verdict is never mistaken for a reading of
    `status`, and so a board rendered off-host discloses that it could not check the PID."""

    TARGET_REACHED = "target-reached"        # last step >= declared target
    HEARTBEAT_FRESH = "heartbeat-fresh"
    HEARTBEAT_STALE = "heartbeat-stale"      # no PID evidence available (off-host render)
    HEARTBEAT_STALE_PID_ALIVE = "heartbeat-stale-pid-alive"
    HEARTBEAT_STALE_PID_GONE = "heartbeat-stale-pid-gone"
    NO_SIGNAL = "no-signal"


#: The board's read of the `run` table, as a module constant so a test can assert on the SQL rather
#: than on the prose around it. `status` and `finished_at` are absent by construction — see the
#: module docstring — and `test_pm_jobs.py` fails the commit that adds either.
RUN_SELECT: Final[str] = (
    "SELECT run_id, arm, tier, is_gate, host, pid, git_sha, git_dirty, created_at, heartbeat_at "
    "FROM run ORDER BY created_at DESC, run_id DESC")


class TargetBasis(StrEnum):
    """Where `total_steps` came from. `CONFIG_DECLARED` is not a promise the run will reach it —
    see the module docstring on `--steps`."""

    CONFIG_DECLARED = "start-event spec.total_steps"
    UNKNOWN = "no start event"


@dataclass(frozen=True)
class Eta:
    """A projection, with the two things that make it readable: what rate it used, and whether the
    recent and lifetime rates agree."""

    steps_remaining: int
    step_ms: float | None                 # the rate actually used (recent window)
    lifetime_step_ms: float | None
    seconds_remaining: float | None
    finish_at: str | None                 # UTC stamp, anchored on the last heartbeat
    basis: str

    @property
    def rate_disagreement(self) -> float | None:
        """recent / lifetime. 1.0 is agreement; far from 1.0 means the window is not the run."""
        if not self.step_ms or not self.lifetime_step_ms:
            return None
        return self.step_ms / self.lifetime_step_ms

    @property
    def hours_remaining(self) -> float | None:
        return None if self.seconds_remaining is None else self.seconds_remaining / 3600.0


@dataclass(frozen=True)
class JobView:
    """One run, as an operations question rather than a training one."""

    run_id: str
    arm: str
    tier: str
    host: str
    is_gate: bool
    pid: int
    git_sha: str
    git_dirty: bool
    created_at: str
    heartbeat_at: str | None
    heartbeat_age_s: float | None
    step: int
    epoch: int | None
    target_steps: int | None
    target_basis: TargetBasis
    state: JobState
    basis: LivenessBasis
    eta: Eta
    elapsed_s: float | None               # the run's own `wall_s`, not now - created_at
    last_loss: float | None
    vram_peak_gb: float | None

    @property
    def progress(self) -> float | None:
        if not self.target_steps:
            return None
        return min(1.0, self.step / self.target_steps)

    @property
    def is_live(self) -> bool:
        return self.state in (JobState.RUNNING, JobState.STALLED)

    @property
    def needs_attention(self) -> bool:
        """What a 9am reader must not scroll past.

        A hang always counts. A run that stopped short counts only if it stopped RECENTLY: the same
        evidence means "decide what to do about this" at 03:00 and "this is history" three days
        later, and a board that never lets go of the second stops being read for the first.
        """
        if self.state is JobState.STALLED:
            return True
        return (self.state is JobState.ENDED_EARLY
                and self.heartbeat_age_s is not None
                and self.heartbeat_age_s <= ATTENTION_WINDOW_S)


# ══ reading the store ════════════════════════════════════════════════════════════════════════════
def connect_readonly(db_path: Path | str) -> sqlite3.Connection:
    """`mode=ro` plus `query_only=1`, the same double refusal `scmd.report.queries` uses.

    Two locks rather than one because they fail differently: `mode=ro` refuses at open and would be
    bypassed by any caller that built its own URI, while `query_only` refuses at statement time and
    covers the connection however it was obtained. A PM tool holding a writable handle on a store
    that a 33-hour run is appending to is the one bug in this file worth being paranoid about.
    """
    p = Path(db_path)
    if not p.exists():
        raise FileNotFoundError(
            f"no metric store at {p}. It is created by the first run that logs a step "
            "(`scmd.train`); this module never creates one.")
    conn = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = 1")
    return conn


def store(db_path: Path | str) -> closing[sqlite3.Connection]:
    """`connect_readonly` that actually closes. Every caller in this package uses this.

    `with sqlite3.connect(...)` commits or rolls back and does NOT close the handle — harmless
    once, and a leaked file descriptor per poll in the supervisor's 60-second loop over a
    twelve-hour night.

    `closing` rather than `@contextmanager`: the decorator returns a wrapper whose code object
    loads `_GeneratorContextManager` from contextlib's globals, which `test_cli_names_resolve.py`
    reads as an unresolvable global in THIS module. The plain function has no such shadow.
    """
    return closing(connect_readonly(db_path))


def _pid_alive(pid: int) -> bool | None:
    """`None` means "cannot tell from here" — which is the answer whenever the board is rendered on
    a host other than the one that owns the PID, and must not be collapsed into False. A laptop
    render calling a live node1 run DEAD because /proc/130592 is absent locally would be the same
    class of error as trusting `status`.
    """
    if pid <= 0:
        return None
    return Path(f"/proc/{pid}").exists()


def _declared_target(conn: sqlite3.Connection, run_id: str) -> tuple[int | None, TargetBasis]:
    row = conn.execute(
        "SELECT payload_json FROM event WHERE run_id=? AND kind='start' ORDER BY seq LIMIT 1",
        (run_id,)).fetchone()
    if row is None:
        return None, TargetBasis.UNKNOWN
    try:
        spec = json.loads(row["payload_json"]).get("spec", {})
        total = int(spec["total_steps"])
    except (ValueError, KeyError, TypeError):
        return None, TargetBasis.UNKNOWN
    return (total if total > 0 else None), TargetBasis.CONFIG_DECLARED


def _rates(conn: sqlite3.Connection, run_id: str,
           window: int) -> tuple[float | None, float | None]:
    """(recent mean step_ms, lifetime mean step_ms). Two statements, because SQLite's min/max/one-
    aggregate path is not what is being used here and the subquery keeps the window to an index
    range on the clustered (run_id, step) key rather than a scan."""
    recent = conn.execute(
        "SELECT AVG(step_ms) v FROM (SELECT step_ms FROM step_metric WHERE run_id=? "
        "ORDER BY step DESC LIMIT ?)", (run_id, int(window))).fetchone()["v"]
    lifetime = conn.execute(
        "SELECT AVG(step_ms) v FROM step_metric WHERE run_id=?", (run_id,)).fetchone()["v"]
    return (float(recent) if recent else None), (float(lifetime) if lifetime else None)


def _last_step_row(conn: sqlite3.Connection, run_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT step, epoch, wall_s, loss, vram_peak_gb FROM step_metric WHERE run_id=? "
        "ORDER BY step DESC LIMIT 1", (run_id,)).fetchone()


def _classify(*, step: int, target: int | None, age_s: float | None,
              pid_alive: bool | None) -> tuple[JobState, LivenessBasis]:
    """The whole liveness decision, in one place and with no reference to `status`.

    Target first: a run that reached its declared finish is COMPLETE whatever its heartbeat says,
    because the heartbeat of a finished run necessarily goes stale and every other branch would
    then call the project's one successful 33-hour run dead.
    """
    if target is not None and step >= target:
        return JobState.COMPLETE, LivenessBasis.TARGET_REACHED
    if age_s is None:
        return JobState.UNKNOWN, LivenessBasis.NO_SIGNAL
    if age_s <= STALE_AFTER_S:
        return JobState.RUNNING, LivenessBasis.HEARTBEAT_FRESH
    if pid_alive is True:
        # The process exists and is not beating. That is a hang, a paused container, or a very long
        # eval — recoverable, and the operator's action differs from every other branch, which is
        # the only reason this state is worth distinguishing at all.
        return JobState.STALLED, LivenessBasis.HEARTBEAT_STALE_PID_ALIVE
    if age_s <= GONE_AFTER_S:
        # Inside the grace window with no process: still call it STALLED, because a run that exits
        # and is relaunched within twenty minutes should not flap the board.
        return JobState.STALLED, (LivenessBasis.HEARTBEAT_STALE_PID_GONE if pid_alive is False
                                  else LivenessBasis.HEARTBEAT_STALE)
    return JobState.ENDED_EARLY, (LivenessBasis.HEARTBEAT_STALE_PID_GONE if pid_alive is False
                                  else LivenessBasis.HEARTBEAT_STALE)


def _eta(*, step: int, target: int | None, recent_ms: float | None, lifetime_ms: float | None,
         anchor: str | None, state: JobState) -> Eta:
    remaining = max(0, (target - step)) if target is not None else 0
    if state is JobState.COMPLETE:
        return Eta(0, recent_ms, lifetime_ms, 0.0, anchor, "complete")
    if target is None:
        return Eta(0, recent_ms, lifetime_ms, None, None, "no declared target")
    if not recent_ms:
        return Eta(remaining, recent_ms, lifetime_ms, None, None, "no step_ms rows")
    if state in (JobState.ENDED_EARLY, JobState.UNKNOWN):
        # A projection for a run that is not advancing is a countdown to a moment that will never
        # arrive. Say the work outstanding and refuse the date. STALLED keeps its ETA: it is
        # anchored on the last heartbeat, so it reads as a lower bound on a run that may resume,
        # which is the correct thing to tell someone deciding whether to wait.
        return Eta(remaining, recent_ms, lifetime_ms, None, None, f"not advancing ({state.value})")
    seconds = remaining * recent_ms / 1000.0
    finish = None
    if anchor:
        try:
            finish = utc_stamp(utc_epoch(anchor) + seconds)
        except (ValueError, KeyError):
            finish = None
    return Eta(remaining, recent_ms, lifetime_ms, seconds, finish,
               f"{remaining:,} steps x {recent_ms:.1f} ms (last {RATE_WINDOW_STEPS:,})")


def job_views(conn: sqlite3.Connection, *, now: float | None = None,
              same_host: bool = False, host: str = "",
              window: int = RATE_WINDOW_STEPS) -> tuple[JobView, ...]:
    """Every run in the store as a JobView, newest first.

    `same_host` gates the PID check rather than the caller doing it: a board rendered from the
    laptop must report `HEARTBEAT_STALE` (evidence unavailable) and not `PID_GONE` (evidence
    obtained), and making that a parameter of the read is what stops the distinction being lost at
    a call site later.
    """
    t_now = time.time() if now is None else float(now)
    out: list[JobView] = []
    for r in conn.execute(RUN_SELECT):
        run_id = r["run_id"]
        age = None
        if r["heartbeat_at"]:
            try:
                age = t_now - utc_epoch(r["heartbeat_at"])
            except (ValueError, KeyError):
                age = None
        last = _last_step_row(conn, run_id)
        step = int(last["step"]) if last else 0
        target, tbasis = _declared_target(conn, run_id)
        pid = int(r["pid"] or 0)
        on_host = same_host and (not host or host == r["host"])
        alive = _pid_alive(pid) if on_host else None
        state, basis = _classify(step=step, target=target, age_s=age, pid_alive=alive)
        recent_ms, life_ms = _rates(conn, run_id, window)
        out.append(JobView(
            run_id=run_id, arm=r["arm"], tier=r["tier"], host=r["host"],
            is_gate=bool(r["is_gate"]), pid=pid, git_sha=r["git_sha"],
            git_dirty=bool(r["git_dirty"]), created_at=r["created_at"],
            heartbeat_at=r["heartbeat_at"], heartbeat_age_s=age,
            step=step, epoch=(int(last["epoch"]) if last and last["epoch"] is not None else None),
            target_steps=target, target_basis=tbasis, state=state, basis=basis,
            eta=_eta(step=step, target=target, recent_ms=recent_ms, lifetime_ms=life_ms,
                     anchor=r["heartbeat_at"], state=state),
            elapsed_s=(float(last["wall_s"]) if last and last["wall_s"] is not None else None),
            last_loss=(float(last["loss"]) if last and last["loss"] is not None else None),
            vram_peak_gb=(float(last["vram_peak_gb"])
                          if last and last["vram_peak_gb"] is not None else None),
        ))
    return tuple(out)


def comparisons(conn: sqlite3.Connection) -> tuple[Mapping[str, Any], ...]:
    """R4's pre-registered rules and their verdicts — the one store table that is about the GATE
    rather than about a run, and therefore the row a management view exists to surface."""
    return tuple(dict(r) for r in conn.execute(
        "SELECT name, arm_a, arm_b, metric, verdict, declared_at, declared_git_sha, decided_at "
        "FROM comparison ORDER BY name"))


def leases(conn: sqlite3.Connection) -> tuple[Mapping[str, Any], ...]:
    """Who holds the card. `released_at IS NULL` with a dead PID is a stale lease, which blocks the
    next run and is invisible in every other view."""
    return tuple(dict(r) for r in conn.execute("SELECT * FROM lease ORDER BY gpu_key"))


def fmt_duration(seconds: float | None) -> str:
    """`13.0 h`, `2.8 d`, `47 m`. A board is read at a glance and 46,754 s is not a glance."""
    if seconds is None:
        return "—"
    s = float(seconds)
    if s < 90:
        return f"{s:.0f} s"
    if s < 5_400:
        return f"{s / 60:.0f} m"
    if s < 172_800:
        return f"{s / 3600:.1f} h"
    return f"{s / 86_400:.2f} d"


__all__ = [
    "ATTENTION_WINDOW_S",
    "GONE_AFTER_S",
    "RATE_WINDOW_STEPS",
    "STALE_AFTER_S",
    "Eta",
    "JobState",
    "JobView",
    "LivenessBasis",
    "TargetBasis",
    "comparisons",
    "connect_readonly",
    "fmt_duration",
    "job_views",
    "leases",
    "store",
]
