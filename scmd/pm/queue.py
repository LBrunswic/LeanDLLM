"""The overnight work queue: what the box should do between the hand-off and the morning.

WHY THIS EXISTS, AND WHAT IT IS NOT ALLOWED TO BECOME
────────────────────────────────────────────────────
`daemon.GpuLease` says it plainly: *"There is no `blocking=` and no `timeout=` parameter, on
purpose. Every argument for waiting is an argument for a queue, and a queue for a 2.4-day job is a
person, not a flag."* That reasoning is not overturned here and the lease is not touched. The queue
is the person, written down: a maintainer who would otherwise sit up until 23:09Z to start the next
job writes what they would have done, and a supervisor does it at the hour they would have done it.

The distinction that keeps the lease's argument intact: **the waiting happens in the guard layer,
never inside the lease.** A job whose guard is unsatisfied is not holding, not blocking and not
queued on a lock — it is simply not started. When its guard clears, the supervisor attempts a
still-non-blocking `LOCK_EX | LOCK_NB` acquire, and a busy card is still an immediate loud refusal.
Nothing anywhere gains the ability to wait on a flock, which is the property the lease was
defending.

argv, NEVER A SHELL STRING
──────────────────────────
Every job carries `argv` as a list. No shell is spawned, so there is no word splitting, no glob
expansion and no `$(...)`; a job cannot accidentally become a different job because a title
contained a quote. This is the same reasoning `serve.py` gives for having no URL-to-path mapping:
remove the surface rather than sanitise it.

The queue file is written by a human or an agent and read by a supervisor running as the same user,
so it is not a privilege boundary and does not pretend to be one — anyone who can write it already
has a shell. What the argv rule buys is that the *record* of what ran is exact.

FAIL-SAFE, NOT FAIL-QUIET
─────────────────────────
Two bounds, both mandatory in the file:

  * `until` — a wall-clock horizon after which no NEW job starts. This is the "workload until 10am"
    contract made literal. A queue with no horizon is a robot with the night off and the keys.
  * `on_fail` per job — `stop` halts the queue, `continue` moves on. GPU jobs default to `stop`,
    because the failure mode being defended against is the 2026-08-07 `Xid 79`: relaunching onto a
    card that has fallen off the bus produces a second corpse and destroys the evidence of the
    first.

DECLARED DURATION (X-043, schema 2)
───────────────────────────────────
A job declares `expected_minutes` and `expected_minutes_source` (the MEASURED rate it came from —
a run id or metric path — and the card class), and `timeout_s` is refused at load if it is below
`TIMEOUT_FACTOR` (2) x that duration. Required on every job from schema 2; a schema-1 job that sets
`timeout_s` without one loads with a `QueueDurationWarning`. See `_check_duration` for why.

WHAT THE MORNING READS
──────────────────────
`queue-log.jsonl` is append-only and one record per transition, in `metrics.jsonl`'s shape and for
its reason: the log is the durable record and the queue file is only the intent. A job that ran and
failed at 03:00 is in the log whatever anyone later edits the queue to say.
"""

from __future__ import annotations

import json
import os
import tomllib
import warnings
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any, Final

from scmd.train.metrics import utc_epoch, utc_stamp

#: Bumped when a field changes meaning. A supervisor refuses a schema it does not know rather than
#: executing a file whose semantics it is guessing at — `eval.trace` sets the same rule.
#:
#: Schema 2 (X-043, 2026-10-13) changes what `timeout_s` means: under 1 it is a number; under 2
#: it is a number CHECKED against a declared duration (see `DURATION_SCHEMA`). Every other field is
#: unchanged, so a schema-1 file still loads — with a `QueueDurationWarning` per undeclared job.
QUEUE_SCHEMA: Final[int] = 2

#: Every schema this build can read. Schema 1 is kept because the committed `plan/queue/*.toml` are
#: the record of what ran AND some are live on the fleet: a supervisor restarted after a reboot
#: re-parses its file, and a parser that refused it would turn a reboot into a lost run.
KNOWN_QUEUE_SCHEMAS: Final[tuple[int, ...]] = (1, 2)

#: The first schema at which a declared duration is REQUIRED (see `_check_duration`).
DURATION_SCHEMA: Final[int] = 2

#: `timeout_s` must be at least this multiple of the declared duration. Two, because the measured
#: misses were +24% to +78% (v5e post-mortem §6: 694-913 ms/step against a 512 ms/step design
#: figure), and a factor that absorbs the worst observed miss with margin is the cheap side of a
#: kill that costs a dark card for hours.
TIMEOUT_FACTOR: Final[float] = 2.0

#: A job with no explicit timeout. Deliberately finite: the failure this defends against is a REPL
#: or a CUDA call that hangs rather than returns, which otherwise eats the whole night silently.
DEFAULT_TIMEOUT_S: Final[float] = 3_600.0


class JobStatus(StrEnum):
    PENDING = "pending"        # not yet considered
    BLOCKED = "blocked"        # guard unsatisfied, or a dependency has not succeeded
    RUNNING = "running"
    OK = "ok"
    FAILED = "failed"          # non-zero exit
    TIMEOUT = "timeout"
    SKIPPED = "skipped"        # guard can no longer ever be satisfied, or horizon passed
    CANCELLED = "cancelled"    # a `stop` failure upstream ended the queue

    @property
    def is_terminal(self) -> bool:
        return self in (JobStatus.OK, JobStatus.FAILED, JobStatus.TIMEOUT,
                        JobStatus.SKIPPED, JobStatus.CANCELLED)

    @property
    def is_success(self) -> bool:
        return self is JobStatus.OK


class OnFail(StrEnum):
    STOP = "stop"
    CONTINUE = "continue"


class QueueError(ValueError):
    """Always raised, never warned. A queue file that is 90% valid is a night spent doing 90% of
    something nobody chose."""


class QueueDurationWarning(UserWarning):
    """The ONE thing this module warns rather than raises about: a legacy (schema-1) job whose
    `timeout_s` has no declared duration behind it. It is a warning only because refusing it would
    strand the committed record and the live fleet queues; a schema-2 file gets the error."""


# ══ guards ═══════════════════════════════════════════════════════════════════════════════════════
#: A guard is a string because the queue file is read by a human at 22:00 and by an agent at 09:00,
#: and a nested table for `run_complete` would be worse at both. The grammar is closed — an unknown
#: guard is a parse error, not a job that never runs.
GUARD_KINDS: Final[tuple[str, ...]] = ("always", "run_complete", "run_state", "file_exists",
                                       "after_utc")


@dataclass(frozen=True)
class Guard:
    """`always` | `run_complete:<run_id>` | `run_state:<run_id>:<state>` |
    `file_exists:<path>` | `after_utc:<stamp>`."""

    kind: str
    args: tuple[str, ...] = ()

    @classmethod
    def parse(cls, raw: str) -> Guard:
        """`:` is the separator AND it occurs inside every value this grammar carries — a UTC stamp
        has three of them and an absolute path may have any number. So the argument is never split
        on `:`: single-argument guards take the whole remainder, and `run_state` splits ONCE from
        the right, where the state name is (a state never contains a colon; a run id might).

        A naive `rest.split(":")` reads `after_utc:2026-08-09T09:00:00.000Z` as four arguments and
        refuses a correct queue — which is how this was found.
        """
        text = (raw or "always").strip()
        kind, sep, rest = text.partition(":")
        kind, rest = kind.strip(), rest.strip()
        if kind not in GUARD_KINDS:
            raise QueueError(f"unknown guard {kind!r}; known: {list(GUARD_KINDS)}")
        if kind == "always":
            if sep:
                raise QueueError("guard 'always' takes no argument")
            return cls(kind, ())
        if not rest:
            raise QueueError(f"guard {kind!r} needs an argument, e.g. "
                             f"'run_complete:s17-pilot40m-ar'")
        if kind == "run_state":
            run_id, _, state = rest.rpartition(":")
            if not run_id or not state:
                raise QueueError(f"guard 'run_state' takes <run_id>:<state>, got {rest!r}")
            return cls(kind, (run_id, state))
        return cls(kind, (rest,))

    def __str__(self) -> str:
        return self.kind if not self.args else self.kind + ":" + ":".join(self.args)

    def evaluate(self, ctx: GuardContext) -> tuple[bool, str]:
        """`(satisfied, why)`. The `why` is not decoration — it is what the morning report prints
        for a job that never ran, and "guard run_complete:s17-pilot40m-ar (step 164,524/263,800)"
        is a different morning from "blocked"."""
        if self.kind == "always":
            return True, "always"
        if self.kind == "after_utc":
            try:
                due = utc_epoch(self.args[0])
            except (ValueError, KeyError) as exc:
                raise QueueError(f"after_utc: {self.args[0]!r} is not a UTC stamp "
                                 f"(YYYY-MM-DDTHH:MM:SS.mmmZ): {exc}") from exc
            ok = ctx.now >= due
            return ok, f"after_utc {self.args[0]} ({'reached' if ok else 'not yet'})"
        if self.kind == "file_exists":
            ok = Path(self.args[0]).exists()
            return ok, f"file_exists {self.args[0]} ({'present' if ok else 'absent'})"
        state = ctx.run_states.get(self.args[0])
        if state is None:
            return False, f"{self.kind} {self.args[0]}: no such run in the store"
        detail = ctx.run_detail.get(self.args[0], "")
        if self.kind == "run_complete":
            ok = state == "complete"
            return ok, f"run_complete {self.args[0]}: {state}{(' ' + detail) if detail else ''}"
        ok = state == self.args[1]
        return ok, f"run_state {self.args[0]} == {self.args[1]}: {state}"


@dataclass(frozen=True)
class GuardContext:
    """Everything a guard may read. Passed in rather than fetched, so guard evaluation is a pure
    function and the whole scheduler is testable with no store, no clock and no GPU."""

    now: float
    run_states: Mapping[str, str] = field(default_factory=dict)
    run_detail: Mapping[str, str] = field(default_factory=dict)

    @classmethod
    def from_jobs(cls, now: float, views: Sequence[Any]) -> GuardContext:
        """Built from `scmd.pm.jobs.job_views`, which is the only place run liveness is decided."""
        states, detail = {}, {}
        for v in views:
            states[v.run_id] = v.state.value
            if v.target_steps:
                detail[v.run_id] = f"(step {v.step:,}/{v.target_steps:,})"
        return cls(now=now, run_states=states, run_detail=detail)


#: argv fragments naming a program that takes its OWN `GpuLease`. `needs_gpu = true` on one of
#: these is a GUARANTEED deadlock, not a risk: the supervisor acquires the lease for the job, the
#: child then asks for the same lock, and `GpuLease` is a REFUSAL rather than a wait — so the child
#: dies in about a second with the supervisor's own `tier=pm-queue` holder named in its error.
#:
#: THIS HAS HAPPENED. `049764e` (S32, 2026-08-25) is one queue file's `needs_gpu = true` on a
#: `scmd.train.run` job, and the fix was that one word. The semantics are the trap: `needs_gpu`
#: does NOT mean "this job uses the card", it means "THE SUPERVISOR MUST HOLD THE LEASE FOR IT" —
#: so the correct value for a trainer is `false`, which reads like a bug in every review. The
#: field is NOT renamed, because forty committed queue files use it and they are the record of what
#: was run. What changes is that the combination is refused at parse instead of at 03:00.
SELF_LEASING_ARGV: Final[tuple[str, ...]] = ("scmd.train.run", "tools/sweep.py")


# ══ the job ══════════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Job:
    id: str
    title: str
    argv: tuple[str, ...]
    guard: Guard = Guard("always")
    after: tuple[str, ...] = ()
    needs_gpu: bool = False
    timeout_s: float = DEFAULT_TIMEOUT_S
    on_fail: OnFail = OnFail.STOP
    cwd: str = ""
    note: str = ""
    #: X-043. How long the job is EXPECTED to take, in minutes, and where that figure came from.
    #: `None` only on a legacy (schema-1) job; see `_check_duration`.
    expected_minutes: float | None = None
    expected_minutes_source: str = ""

    @property
    def timeout_ratio(self) -> float | None:
        """`timeout_s` over the declared duration — what `check` prints, so the margin is read at
        22:00 and not reconstructed from a kill at 03:00."""
        if not self.expected_minutes:
            return None
        return self.timeout_s / (self.expected_minutes * 60.0)

    @property
    def shell_preview(self) -> str:
        """For humans only — never executed. `argv` is what runs."""
        return " ".join(a if " " not in a else repr(a) for a in self.argv)


@dataclass(frozen=True)
class WorkQueue:
    schema: int
    name: str
    created_at: str
    until: str                     # the horizon; no NEW job starts after it
    jobs: tuple[Job, ...]
    note: str = ""
    source: str = ""
    #: The `SCMD_HOST` this queue is FOR, or "" for any host. Optional so the forty committed
    #: queue files still parse, and checked by `scmd.pm.supervisor` when it is set — see
    #: `_TOP_KEYS` below for why it exists at all.
    host_id: str = ""
    #: The `CUDA_VISIBLE_DEVICES` this queue must be launched with, as a string, or "" for
    #: unchecked. "0" and "" are DIFFERENT: the second means "do not check", the first means
    #: "the mask must be exactly 0".
    cuda_visible_devices: str = ""
    #: `QueueDurationWarning` texts raised while parsing, kept so `check` can print them beside the
    #: job rather than relying on Python's once-per-message warning filter.
    warnings: tuple[str, ...] = ()

    @property
    def until_epoch(self) -> float:
        return utc_epoch(self.until)

    def job(self, job_id: str) -> Job | None:
        return next((j for j in self.jobs if j.id == job_id), None)


_JOB_KEYS: Final[frozenset[str]] = frozenset(
    {"id", "title", "argv", "guard", "after", "needs_gpu", "timeout_s", "on_fail", "cwd", "note",
     "expected_minutes", "expected_minutes_source"})
#: WHY `host_id` AND `cuda_visible_devices` ARE HERE. A card is selected by two environment
#: variables and nothing checked either of them. Queue files are NAMED for their card
#: (`2026-08-31-ws5080-gpu1-telebag.toml`) and the launch line is a comment in the header that a
#: human retypes — so a queue for card 1 launched without `CUDA_VISIBLE_DEVICES=1` runs on card 0,
#: takes card 0's lease, and records `ws-rtx5080-gpu1` as its host. Every artifact then names a
#: card the work did not run on, and GAP-M7-008 means that misattribution is not cosmetic: a
#: contrast whose arms were supposed to share a card silently did not.
#:
#: Seven cards is seven chances to mistype this, and the failure is silent in both directions.
_TOP_KEYS: Final[frozenset[str]] = frozenset(
    {"schema", "name", "created_at", "until", "note", "job", "host_id", "cuda_visible_devices"})


def parse_queue(text: str, *, source: str = "") -> WorkQueue:
    """TOML in, validated `WorkQueue` out. Every refusal here is one the supervisor would otherwise
    discover at 03:00 with nobody awake."""
    try:
        raw = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise QueueError(f"{source or 'queue'}: not valid TOML: {exc}") from exc

    unknown = set(raw) - _TOP_KEYS
    if unknown:
        # An unknown top-level key is almost always a typo'd `until`, and a typo'd horizon is a
        # queue with no horizon at all.
        raise QueueError(f"{source or 'queue'}: unknown top-level key(s) {sorted(unknown)}; "
                         f"known: {sorted(_TOP_KEYS)}")
    for required in ("schema", "name", "until"):
        if required not in raw:
            raise QueueError(f"{source or 'queue'}: missing required key {required!r}")
    schema = int(raw["schema"])
    if schema not in KNOWN_QUEUE_SCHEMAS:
        raise QueueError(f"{source or 'queue'}: schema {schema}, this build knows "
                         f"{list(KNOWN_QUEUE_SCHEMAS)}. "
                         "Refusing rather than guessing what a field means.")
    until = str(raw["until"])
    try:
        utc_epoch(until)
    except (ValueError, KeyError) as exc:
        raise QueueError(f"{source or 'queue'}: `until` = {until!r} is not a UTC stamp "
                         f"(YYYY-MM-DDTHH:MM:SS.mmmZ): {exc}") from exc

    jobs: list[Job] = []
    warned: list[str] = []
    seen: set[str] = set()
    for i, jr in enumerate(raw.get("job", [])):
        where = f"{source or 'queue'}: job[{i}]"
        bad = set(jr) - _JOB_KEYS
        if bad:
            raise QueueError(f"{where}: unknown key(s) {sorted(bad)}; known: {sorted(_JOB_KEYS)}")
        for required in ("id", "title", "argv"):
            if required not in jr:
                raise QueueError(f"{where}: missing required key {required!r}")
        jid = str(jr["id"])
        if jid in seen:
            raise QueueError(f"{where}: duplicate job id {jid!r}; ids are how `after` and the log "
                             "refer to a job, so they must be unique")
        seen.add(jid)
        argv = jr["argv"]
        if not isinstance(argv, list) or not argv or not all(isinstance(a, str) for a in argv):
            raise QueueError(f"{where}: `argv` must be a non-empty list of strings. It is a list "
                             "and not a string because no shell is spawned; see the module "
                             "docstring.")
        needs_gpu = bool(jr.get("needs_gpu", False))
        if needs_gpu:
            joined = " ".join(argv)
            for frag in SELF_LEASING_ARGV:
                if frag in joined:
                    raise QueueError(
                        f"{where}: needs_gpu = true on a job running {frag!r}, which takes its "
                        "own GpuLease. The supervisor would hold the lock the child then asks "
                        "for, and GpuLease refuses rather than waits — so the child dies in about "
                        "a second. Set needs_gpu = false: it means 'the supervisor holds the "
                        "lease FOR this job', not 'this job uses the card'. See 049764e."
                    )
        on_fail = str(jr.get("on_fail", "stop" if needs_gpu else "continue"))
        if on_fail not in (OnFail.STOP.value, OnFail.CONTINUE.value):
            raise QueueError(f"{where}: on_fail must be 'stop' or 'continue', got {on_fail!r}")
        timeout_s = float(jr.get("timeout_s", DEFAULT_TIMEOUT_S))
        if timeout_s <= 0:
            raise QueueError(f"{where}: timeout_s must be > 0; an unbounded job is how a hung REPL "
                             "eats the night")
        expected, expected_src, warning = _check_duration(
            jr, where=f"{where} ({jid!r})", schema=schema, timeout_s=timeout_s)
        if warning:
            warned.append(warning)
            warnings.warn(warning, QueueDurationWarning, stacklevel=2)
        after = tuple(str(a) for a in jr.get("after", []))
        jobs.append(Job(id=jid, title=str(jr["title"]), argv=tuple(str(a) for a in argv),
                        guard=Guard.parse(str(jr.get("guard", "always"))), after=after,
                        needs_gpu=needs_gpu, timeout_s=timeout_s, on_fail=OnFail(on_fail),
                        cwd=str(jr.get("cwd", "")), note=str(jr.get("note", "")),
                        expected_minutes=expected, expected_minutes_source=expected_src))

    ids = {j.id for j in jobs}
    for j in jobs:
        missing = [a for a in j.after if a not in ids]
        if missing:
            raise QueueError(f"{source or 'queue'}: job {j.id!r} depends on unknown job(s) "
                             f"{missing}")
        if j.id in j.after:
            raise QueueError(f"{source or 'queue'}: job {j.id!r} depends on itself")
    _refuse_cycles(jobs)
    return WorkQueue(schema=schema, name=str(raw["name"]),
                     created_at=str(raw.get("created_at", "")), until=until,
                     jobs=tuple(jobs), note=str(raw.get("note", "")), source=source,
                     host_id=str(raw.get("host_id", "")),
                     cuda_visible_devices=str(raw.get("cuda_visible_devices", "")),
                     warnings=tuple(warned))


def _check_duration(jr: Mapping[str, Any], *, where: str, schema: int,
                    timeout_s: float) -> tuple[float | None, str, str]:
    """X-043: a `timeout_s` must be at least `TIMEOUT_FACTOR` x a DECLARED duration, and the
    declaration must say where its rate came from. Returns `(expected_minutes, source, warning)`.

    WHY THIS EXISTS. Three times a queue job was killed by a timeout derived from a design estimate
    rather than a measured rate: P17 Phase 0k (`timeout_s = 21600`, 13 of 16 branches written,
    the truncation falling on the arm the decision rule measured against), and [S43f]'s training
    queues (`d06cf8d`: 512 ms/step from a 5080 x 0.735 factor, against a measured 694-913 committed
    at `4295cef` 47 h before the first kill — three kills). Every session involved held every term
    of the product and none formed it. `timeout_s` was already machine-readable; what was missing
    is a duration to check it AGAINST.

    THE SOURCE IS THE FORCING FUNCTION, NOT THE CHECK. No parser can verify that
    `expected_minutes_source` names a measured rate on the right card class rather than a design
    estimate. What it can do is refuse to load until somebody has written one down — a run id or
    metric path plus the card class, e.g. `"s43f-none-s1 ms/step p50 721 (ada-24g) x 252,300
    steps"`. Writing "design estimate" there is possible, and is then on the record in the file.

    THE RULES.
      * `expected_minutes` (if given) is a positive number; `expected_minutes_source` must be given
        with it and is meaningless without it — both refused, in ANY schema.
      * If declared, `timeout_s` (explicit, or `DEFAULT_TIMEOUT_S` when absent) must be
        >= `TIMEOUT_FACTOR` x expected_minutes x 60 — refused otherwise, in ANY schema: a duration
        someone wrote down is checked whatever the file's version.
      * Schema >= `DURATION_SCHEMA`: EVERY job must declare both. Not only jobs that set
        `timeout_s` — the 3,600 s default is itself an undeclared estimate, and a 45-minute job
        relying on it is the same kill at 2x tighter margin.
      * Schema 1: an undeclared job that sets `timeout_s` loads with a `QueueDurationWarning`
        naming it. An undeclared job on the default timeout loads silently, as it always did.
    """
    has_minutes = "expected_minutes" in jr
    src_raw = jr.get("expected_minutes_source")
    src = str(src_raw).strip() if src_raw is not None else ""
    rule = (f"timeout_s >= {TIMEOUT_FACTOR:g} x expected_minutes x 60, with "
            "expected_minutes_source naming the MEASURED rate (run id or metric path) and its card "
            "class (X-043)")
    if not has_minutes:
        if src_raw is not None:
            raise QueueError(f"{where}: expected_minutes_source given without expected_minutes; "
                             f"the rule is {rule}")
        if schema >= DURATION_SCHEMA:
            raise QueueError(
                f"{where}: schema {schema} requires expected_minutes and "
                f"expected_minutes_source on every job (timeout_s = {timeout_s:g} s has nothing to be checked against); "
                f"the rule is {rule}")
        if "timeout_s" in jr:
            return None, "", (
                f"{where}: timeout_s = {timeout_s:g} s with no declared expected_minutes "
                f"(legacy schema {schema}); the timeout was not checked against a measured rate. "
                f"Schema {DURATION_SCHEMA} requires {rule}")
        return None, "", ""
    raw_minutes = jr["expected_minutes"]
    if isinstance(raw_minutes, bool) or not isinstance(raw_minutes, (int, float)):
        raise QueueError(f"{where}: expected_minutes must be a number, got {raw_minutes!r}")
    minutes = float(raw_minutes)
    if not minutes > 0:
        raise QueueError(f"{where}: expected_minutes must be > 0, got {minutes:g}")
    if not src:
        raise QueueError(
            f"{where}: expected_minutes = {minutes:g} declared with no expected_minutes_source. "
            "A duration with no provenance is the design estimate X-043 exists to stop; "
            f"the rule is {rule}")
    floor_s = TIMEOUT_FACTOR * minutes * 60.0
    if timeout_s < floor_s:
        raise QueueError(
            f"{where}: timeout_s = {timeout_s:g} s is below {TIMEOUT_FACTOR:g} x expected_minutes "
            f"= {TIMEOUT_FACTOR:g} x {minutes:g} min = {floor_s:g} s "
            f"(ratio {timeout_s / (minutes * 60.0):.2f}x; source: {src!r}). "
            f"Raise timeout_s to at least {floor_s:g}; the rule is {rule}")
    return minutes, src, ""


def _refuse_cycles(jobs: Sequence[Job]) -> None:
    """A cycle is a queue that reports every job `blocked` all night and looks like a guard that
    never cleared. Caught at parse, where it is one line of output instead of a morning of
    archaeology."""
    dep = {j.id: set(j.after) for j in jobs}
    resolved: set[str] = set()
    progress = True
    while progress:
        progress = False
        for jid, needs in dep.items():
            if jid not in resolved and needs <= resolved:
                resolved.add(jid)
                progress = True
    stuck = sorted(set(dep) - resolved)
    if stuck:
        raise QueueError(f"dependency cycle among job(s) {stuck}")


def load_queue(path: Path | str) -> WorkQueue:
    p = Path(path)
    return parse_queue(p.read_text(encoding="utf-8"), source=str(p))


# ══ scheduling ═══════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class Decision:
    """Why the scheduler did what it did with one job, at one instant. The morning report prints
    these verbatim for anything that did not run."""

    job_id: str
    status: JobStatus
    reason: str


def next_runnable(queue: WorkQueue, results: Mapping[str, JobStatus],
                  ctx: GuardContext) -> tuple[Job | None, tuple[Decision, ...]]:
    """The whole scheduler: pure, and therefore testable without a subprocess or a clock.

    Returns the first job that may start now, plus a decision for every job that may not. Jobs are
    considered in file order — the queue is written by a person who put them in the order they
    meant, and a scheduler that reorders would make the file unreadable as a plan.
    """
    decisions: list[Decision] = []
    horizon_passed = ctx.now >= queue.until_epoch
    for j in queue.jobs:
        prior = results.get(j.id)
        if prior is not None and prior.is_terminal:
            continue
        if prior is JobStatus.RUNNING:
            # `drain` only ever records terminal statuses, so this is defensive — but a scheduler
            # that re-offers an in-flight job is how one GPU run gets launched twice, and that is
            # not a bug to leave for a caller to avoid.
            decisions.append(Decision(j.id, JobStatus.RUNNING, "already in flight"))
            continue
        # TERMINAL and unsuccessful. Without the terminal test a dependency that is merely running
        # counts as failed, and the whole tail of the queue is skipped while its predecessor is
        # still doing exactly what it was asked to.
        failed_deps = [a for a in j.after
                       if (st := results.get(a)) is not None and st.is_terminal
                       and not st.is_success]
        if failed_deps:
            # An upstream that will never succeed makes this job unreachable. Say so once, as
            # SKIPPED, rather than reporting it `blocked` every poll until the horizon.
            decisions.append(Decision(j.id, JobStatus.SKIPPED,
                                      f"depends on {failed_deps}, which did not succeed"))
            continue
        pending_deps = [a for a in j.after if not results.get(a, JobStatus.PENDING).is_success]
        if pending_deps:
            decisions.append(Decision(j.id, JobStatus.BLOCKED, f"waiting on {pending_deps}"))
            continue
        ok, why = j.guard.evaluate(ctx)
        if not ok:
            decisions.append(Decision(j.id, JobStatus.BLOCKED, why))
            continue
        if horizon_passed:
            # The horizon stops NEW work only. A job already running is never killed by it: the
            # bound exists so the night ends, not so a 6-hour eval dies at minute 359.
            decisions.append(Decision(j.id, JobStatus.SKIPPED,
                                      f"horizon {queue.until} passed before this job could start"))
            continue
        return j, tuple(decisions)
    return None, tuple(decisions)


# ══ the durable record ═══════════════════════════════════════════════════════════════════════════
def append_log(path: Path | str, record: Mapping[str, Any]) -> None:
    """One JSON object per line, flushed and fsync'd. `metrics.jsonl`'s shape and its reason: the
    supervisor may be killed by the same event that killed the job it was watching, and a buffered
    last line is the one record that would have said what happened."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"at": utc_stamp(), **dict(record)}, sort_keys=True, ensure_ascii=False)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(line + "\n")
        fh.flush()
        os.fsync(fh.fileno())


def read_log(path: Path | str) -> tuple[Mapping[str, Any], ...]:
    p = Path(path)
    if not p.exists():
        return ()
    out: list[Mapping[str, Any]] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            # A half-written last line is what a kill -9 mid-fsync leaves. Skip it; the rest of the
            # night is still evidence.
            continue
    return tuple(out)


def results_from_log(path: Path | str, *, queue_name: str = "") -> dict[str, JobStatus]:
    """Replay the log into `{job_id: last terminal status}` so a restarted supervisor does not
    re-run what already succeeded. This is what makes the supervisor safe to restart after the
    machine reboots at 03:00 — which, on this box, is a thing that happens."""
    out: dict[str, JobStatus] = {}
    for rec in read_log(path):
        if queue_name and rec.get("queue") not in ("", None, queue_name):
            continue
        jid, status = rec.get("job"), rec.get("status")
        if not jid or not status:
            continue
        try:
            st = JobStatus(status)
        except ValueError:
            continue
        if st.is_terminal:
            out[str(jid)] = st
    return out


__all__ = [
    "DEFAULT_TIMEOUT_S",
    "DURATION_SCHEMA",
    "KNOWN_QUEUE_SCHEMAS",
    "QUEUE_SCHEMA",
    "TIMEOUT_FACTOR",
    "Decision",
    "Guard",
    "GuardContext",
    "Job",
    "JobStatus",
    "OnFail",
    "QueueDurationWarning",
    "QueueError",
    "WorkQueue",
    "append_log",
    "load_queue",
    "next_runnable",
    "parse_queue",
    "read_log",
    "results_from_log",
]
