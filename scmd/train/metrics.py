"""S12's metric store: JSONL is the record, SQLite is the index, and the grad norm is PRE-clip.

WHAT THIS FILE IS DEFENDING, IN ONE SENTENCE
────────────────────────────────────────────
A 57-hour run that crashes and resumes must leave behind a record from which the trajectory it
*actually* took can be reconstructed — because §9's whole argument is a comparison between two arms,
and a loss curve describing a trajectory that never happened is indistinguishable from one that did.

TWO BACKENDS, AND ONLY ONE OF THEM IS THE TRUTH
───────────────────────────────────────────────
**JSONL append-only is the durable record. SQLite (WAL) is a rebuildable index.** This is not a
write-contention argument — WAL has none — it is a blast-radius argument: one global database can be
corrupted and lose *every run at once*, while a per-run text file can lose at most its own tail.
`reindex()` rebuilds the index from the records, so the index is a pure function of the record and
nothing but the record.

The rule that makes that true is an ORDERING, and it is obeyed at every write in this file:

    append to the JSONL, THEN write to SQLite.

So after any crash the index may **lag** the record and may never **lead** it, and `reindex()` closes
the gap deterministically. If you find yourself writing something only to SQLite, that thing is not
durable — the one deliberate exception is `synthetic_index`, which says so in its own name and whose
rows `reindex()` erases, which is the cheapest available proof of this paragraph.

WHAT SIGKILL-SAFETY ACTUALLY REQUIRES, AND WHAT IT DOES NOT
───────────────────────────────────────────────────────────
A record is one `os.write()` of one complete line to a fd opened `O_APPEND`. That — not `fsync` — is
what survives `SIGKILL`: the kernel copies the whole buffer into the page cache inside the syscall,
a signal cannot land in the middle of it, and the page cache outlives the process. `fsync` defends
against *power loss*, which is a different threat with a different price: at §5.4's 135.7 ms/step,
`[S12].write_overhead_frac_max = 0.005` leaves 0.68 ms per step for the whole store, and an fsync per
step is a real fraction of that. So `fsync` is a constructor flag, defaulted off, priced here rather
than switched on by reflex — and the reader still has to tolerate a torn final line, because power
loss can write pages out of order.

Hence `read_jsonl`'s asymmetry, which is the whole of "a truncated last JSONL line is detected and
dropped": a torn **tail** is dropped and counted; an unparseable line anywhere **else** raises. The
second half matters more than the first. A hole in the middle means steps are missing from the
record, and silently skipping it would produce exactly the artifact this module exists to prevent.

THE LOGGED GRAD NORM IS PRE-CLIP, AND THE PARAMETER NAME IS NOT THE ENFORCEMENT
──────────────────────────────────────────────────────────────────────────────
R8's detection signal is "sustained high gradient norms well past warm-up". A post-clip norm is
capped at the clip threshold **by construction**, so logging the wrong one does not degrade the
signal — it removes it, and every chart still looks healthy. `[S12].grad_norm_is_preclip = true` is a
kill-criterion enabler, not a logging preference.

Three defences, in ascending order of how hard they are to defeat:

  1. the field is called `grad_norm_preclip`, so a caller passing the clipped value has to write the
     wrong word;
  2. when `grad_norm_postclip` is also supplied, the store checks `postclip == min(preclip, clip)`
     and refuses the row otherwise — which catches the two values swapped at the first step that
     actually clips;
  3. `grad_norm_is_preclip()` audits a finished run's rows: a genuine pre-clip series exceeds the
     clip threshold sometimes, and never lands *exactly* on it, while a post-clip series does the
     reverse. That function is the live instrument `[S12]`'s `do_not_proceed_if` names.

AN EMPTY t-BUCKET IS NULL, NEVER ZERO
─────────────────────────────────────
`loss_by_t` is 10 buckets because a model that is fine at `t ≈ 0.5` and diverging at `t → 0.001`
(where `1/t` weights 1000×) shows a flat aggregate loss and an exploding grad norm — R8's exact
signature, invisible without the breakdown. With a micro-batch of 16–32 some buckets get no samples
in a given step, and their mean is undefined. Writing `0.0` there would paint a *low* loss into
bucket 0, which is precisely where R8 is read, so an unsampled bucket is `None` → SQL `NULL`, and a
`NaN` is refused outright.

WIDE STEP TABLE, NARROW EVAL TABLE, AND WHY `WITHOUT ROWID`
───────────────────────────────────────────────────────────
`step_metric` is wide and `WITHOUT ROWID` with `PRIMARY KEY (run_id, step)`, so the rows are
*clustered* on the only access pattern anyone has: one run, ordered by step. The plan sized this at
~97 MB/run; the shipped 25 columns measure **243.9 B/row fully populated → 69.5 MB** for a
284,800-step run, and 187.5 B/row with the optional columns null → 53.4 MB (laptop, SQLite 3.53,
`synthetic_run` / `synthetic_index` at 50k and 200k rows). The record costs more than the index —
576.2 B/row, 164 MB/run — which is the trade the whole design makes on purpose. `eval_metric` is a
narrow EAV table because §9's diagnostic set is open-ended and a column per diagnostic would mean a
schema bump per idea.

`(run_id, step, name)` is the eval primary key **literally**, which forces the design decision that
`name` is the metric's *full* identity: pass@1 on the file split under the headline ablation is a
different metric from pass@1 on `novel_premises`, not the same metric with a tag. `EvalKey` composes
and parses that name, `split` and `ablation` are stored beside it for the dashboard's group-by, and a
row whose columns contradict its own name is refused rather than stored for someone to notice later.

RESUME DELETES FROM THE INDEX AND NEVER FROM THE RECORD
───────────────────────────────────────────────────────
`resume(run_id, step)` appends a `resume` record and then deletes the index rows above `step`. The
JSONL keeps the superseded rows — that is the forensic half, and it is how "the run diverged after
the crash" stays answerable. The plan names `step_metric`; `eval_metric` follows the same rule here,
because the exit criterion is "no duplicate `(run_id, step, name)` after resume" and a probe eval at
a rolled-back step would collide with its own re-run. That extension is a deviation from the plan
text and is recorded as one rather than assumed.

THE COMPARISON TABLE IS A PRE-REGISTRATION, SO IT IS CHECKED LIKE ONE
────────────────────────────────────────────────────────────────────
`comparison` carries the R4 decision rule with `declared_at`, and **`inconclusive` is a verdict**
(`CHECK (verdict IN (...))`, `NOT NULL DEFAULT 'undecided'`) rather than a null that a reader has to
interpret. Two things make the pre-registration checkable rather than promised: declaring against a
run that has already **finished** is refused, and re-declaring an existing comparison with a
different rule is refused — the rule's sha256 is stored beside it. `gates.toml` is the same device
for thresholds; R4's rule gets its own table because it is the one decision the project turns on.

WHAT THIS MODULE DOES NOT OWN
─────────────────────────────
It records; it does not exclude, schedule or supervise. The GPU `flock` (kernel-released on
`kill -9`), the systemd units, the 60 s intruder poll and the training step itself live in `run.py`
and `daemon.py`. `lease` and `record_intruder` are the *registry* those use, so that a degraded MFU
in the dashboard has an explanation attached to it rather than being a mystery — `ollama` is a lazy
GPU consumer that `flock` cannot stop, and detection is the achievable goal.

Nothing here imports torch, numpy or anything else heavy: P6's dashboard and any forensic session
must be able to open a store on a bare interpreter.
"""

from __future__ import annotations

import calendar
import dataclasses
import json
import math
import os
import sqlite3
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Final, Iterator, Mapping, Sequence

from scmd.common.ids import canonical_json, sha256_str
from scmd.common.paths import HostConfig
from scmd.common.rng import python_random, stream_seed
from scmd.common.schemas import (ABLATIONS, K_MAX, LP, LT, METRIC_SCHEMA, SPLIT_NAMES_ALL, SPLITS,
                                 measured, require_schema)

# ══ frozen shapes ════════════════════════════════════════════════════════════════════════════════
#: §6's `1/t` weighting spans three orders of magnitude over `t ~ U(0.001, 0.999)`, and the whole
#: point of the breakdown is that the extreme bucket moves alone. Ten is the plan's number and it is
#: fixed here rather than passed around, because the table has ten columns and a caller that
#: disagreed would silently write into the wrong ones.
N_T_BUCKETS: Final[int] = 10

#: A run is `running` until something says otherwise, and `ExecStopPost=finalize` is what makes a
#: stale `running` on a dead unit ALWAYS a real anomaly rather than an ambiguous one.
RUN_STATUSES: Final[tuple[str, ...]] = ("running", "finished", "failed", "killed")

#: `inconclusive` is a verdict. `undecided` is the absence of one, which is a different fact — the
#: R4 rule may be declared months before it is applied, and collapsing the two would let "we never
#: decided" render as "the evidence did not separate the arms".
VERDICTS: Final[tuple[str, ...]] = ("undecided", "a_wins", "b_wins", "inconclusive")

#: The estimator every `pass@k` row must carry. `[S15].naive_estimator_in_passk_rows = 0`, and
#: `scmd.eval.passk` enforces the same rule one layer up by returning a `NaiveEstimate` object
#: instead of a float; this is the layer that stops one being written into a row anyway.
PASSK_ESTIMATOR: Final[str] = "chen2021codex"
NAIVE_ESTIMATOR: Final[str] = "naive"

#: Every field that must be present and non-empty before a run may log anything. §9's matched
#: comparison is an argument about identity — "the AR baseline saw the same data" — and it is
#: checkable only if the identity is recorded at the point the run starts, not reconstructed later.
REQUIRED_PROVENANCE: Final[tuple[str, ...]] = (
    "run_id", "arm", "tier", "corpus_id", "config_hash", "tokenizer_id", "shard_manifest_sha",
    "git_sha", "host",
)

#: Reopening a run whose identity moved is a hard error, not a warning: it is the store-side twin of
#: S11's config-drift resume check, and these are the fields whose drift would make the two halves of
#: one loss curve describe two different experiments.
IMMUTABLE_PROVENANCE: Final[tuple[str, ...]] = (
    "arm", "tier", "corpus_id", "config_hash", "tokenizer_id", "shard_manifest_sha", "clip_norm",
)

#: The wide table, in column order. This tuple is the ONE definition: the DDL, the INSERT and the
#: row round-trip are all derived from it, and `_step_values` refuses to build a row whose keys are
#: not exactly these — so a new `StepRow` field without a column (or the reverse) fails loudly at the
#: first write instead of silently dropping a metric for a hundred epochs.
_STEP_COLUMNS: Final[tuple[tuple[str, str], ...]] = (
    ("run_id", "TEXT NOT NULL"),
    ("step", "INTEGER NOT NULL"),
    ("epoch", "INTEGER NOT NULL"),
    ("wall_s", "REAL NOT NULL"),
    ("loss", "REAL NOT NULL"),
    *tuple((f"loss_t{i}", "REAL") for i in range(N_T_BUCKETS)),
    ("grad_norm_preclip", "REAL NOT NULL"),
    ("grad_norm_postclip", "REAL"),
    ("lr", "REAL NOT NULL"),
    ("mfu", "REAL NOT NULL"),
    ("tokens", "INTEGER NOT NULL"),
    ("tok_per_s", "REAL"),
    ("step_ms", "REAL NOT NULL"),
    ("vram_peak_gb", "REAL"),
    ("ptr_frac_pred", "REAL"),
    ("ptr_frac_gold", "REAL"),
)

STEP_COLUMNS: Final[tuple[str, ...]] = tuple(c for c, _ in _STEP_COLUMNS)

#: Record kinds in a run's JSONL. `reindex` dispatches on this and refuses an unknown one, so a
#: future writer cannot add a kind that old readers silently ignore.
RECORD_KINDS: Final[tuple[str, ...]] = (
    "header", "run", "step", "eval", "event", "resume", "status", "heartbeat",
)
#: Record kinds in the global journal — the rows that are not about one run.
JOURNAL_KINDS: Final[tuple[str, ...]] = ("header", "comparison", "decision", "lease")

#: §5.2's encoder length, `Lt + K x Lp`, derived rather than written out so the synthetic fixture
#: follows `Lp` when it moves (32 -> 64 at S6, 64 -> 80 at S8b) instead of quoting a superseded
#: geometry at whoever reads the fixture next.
ENCODER_TOKENS: Final[int] = LT + K_MAX * LP
#: §5.4's pilot-40M step time [m], PENDING re-measurement at P4 — taken from `schemas.MEASURED` so
#: that re-measurement moves this too.
REF_STEP_MS: Final[float] = measured("model.pilot_step_ms")


# ══ errors ═══════════════════════════════════════════════════════════════════════════════════════
class MetricError(ValueError):
    """Base for every refusal in this module. Always raised, never warned."""


class NonFiniteMetric(MetricError):
    """A NaN or infinity was offered for a metric that must be a number.

    The trainer's contract on catching this is "abort the step **without updating**" — the store's
    half is that nothing reaches either backend, so the record contains no trace of a step that did
    not happen.
    """


class MfuAboveOne(MetricError):
    """`MFU > 1` — the FLOP count is wrong, not the hardware miraculous (`[S12].mfu_le_one`)."""


class ClipInconsistency(MetricError):
    """`grad_norm_postclip != min(grad_norm_preclip, clip_norm)` — the two are swapped or one is
    computed at the wrong point in the step."""


class AppendOnly(MetricError):
    """A step or eval row was offered twice. The index is append-only; `resume()` is the only path
    that removes anything, and it removes only what a checkpoint has superseded."""


class ProvenanceIncomplete(MetricError):
    """A run tried to start without the identity §9's comparison rests on."""


class ProvenanceDrift(MetricError):
    """A run was reopened with a different corpus, config or tokenizer than it started with."""


class DirtyTreeRefused(MetricError):
    """A gate run was started from a dirty tree, or from a tree with no nameable commit.

    A number produced by uncommitted code is attributable to nothing, and R4's whole value is
    attributability. This is a refusal rather than a recorded flag *for gate runs only* — a scratch
    run from a dirty tree is normal and is recorded honestly as `git_dirty = 1`.
    """


class PreRegistration(MetricError):
    """A comparison was declared too late, or its rule was edited after declaration."""


class CorruptRecord(MetricError):
    """The durable record has a hole in it — an unparseable line that is not the torn tail."""


class SchemaRefused(MetricError):
    """A store or record file written by a different schema major. There is no best-effort path."""


class ReadOnlyStore(MetricError):
    """A write was attempted through a read-only handle (P6 opens the store this way)."""


# ══ time ═════════════════════════════════════════════════════════════════════════════════════════
def utc_stamp(ts: float | None = None) -> str:
    """UTC, millisecond resolution, lexically sortable.

    Milliseconds rather than seconds because the pre-registration check compares a declaration
    against a run's finish, and two events inside one second are exactly the case where a coarse
    stamp would make "declared before the run finished" unfalsifiable.
    """
    t = time.time() if ts is None else float(ts)
    whole = int(t)
    ms = round((t - whole) * 1000.0)
    if ms == 1000:                                  # rounding carried into the next second
        whole, ms = whole + 1, 0
    return time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(whole)) + f".{ms:03d}Z"


def utc_epoch(stamp: str) -> float:
    """Inverse of `utc_stamp`, for heartbeat ages and the pre-registration ordering check.

    `calendar.timegm` on a `gmtime` tuple, so the pair is the exact inverse of the line above rather
    than a second opinion about what the format means — `time.mktime` would read the same string as
    LOCAL time and put a heartbeat age hours out on any host that is not on UTC.
    """
    head, _, ms = stamp[:-1].partition(".")
    return calendar.timegm(time.strptime(head, "%Y-%m-%dT%H:%M:%S")) + float(ms or 0) / 1000.0


# ══ the durable record ═══════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class JsonlRead:
    """What a record file yielded, including what it could not."""

    path: Path
    records: list[dict[str, Any]]
    #: bytes of a torn final line that were dropped. Non-zero is a normal outcome of a power cut and
    #: an abnormal one of anything else, so it is a COUNT rather than a boolean — the dashboard can
    #: show it and a test can assert it.
    dropped_tail_bytes: int = 0


def scan_jsonl(path: str | Path, on_record: Callable[[dict[str, Any]], None]) -> int:
    """Stream a record file record by record, returning the torn-tail byte count.

    Streaming rather than `read_bytes()`: a 100-epoch run's record is 284,800 step lines, and
    `reindex` must not need the whole file — plus the materialised dicts — resident to replay it.

    The asymmetry is the whole contract (see the module docstring). Iterating a binary file yields
    lines WITH their terminator, so a line that lacks one can only be the last: that is the torn
    tail, and it is dropped and counted. A line that fails to parse anywhere else means the record
    itself is damaged, and continuing past it would quietly produce a run whose middle is missing.
    """
    p = Path(path)
    if not p.exists():
        return 0
    with p.open("rb") as fh:
        for lineno, line in enumerate(fh, start=1):
            if not line.endswith(b"\n"):
                return len(line)                    # only the final line can reach this
            if not line.strip():
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as exc:
                raise CorruptRecord(
                    f"{p}:{lineno}: unparseable record that is not the torn tail ({exc}). The "
                    "JSONL is the durable record; skipping a hole in it would produce a run whose "
                    "middle is silently missing. Recover or truncate the file deliberately."
                ) from exc
            if not isinstance(obj, dict) or "kind" not in obj:
                raise CorruptRecord(f"{p}:{lineno}: record is not an object with a 'kind'")
            on_record(obj)
    return 0


def read_jsonl(path: str | Path) -> JsonlRead:
    """`scan_jsonl` materialised. For tests, forensics and small files — never for a rebuild."""
    out: list[dict[str, Any]] = []
    dropped = scan_jsonl(path, out.append)
    return JsonlRead(path=Path(path), records=out, dropped_tail_bytes=dropped)


def read_header(path: str | Path) -> dict[str, Any] | None:
    """The first record only.

    Its own function because the alternative is what this module got wrong first: checking a record
    file's schema version by reading the whole file, which turns "append one line to a resumed run"
    into a 100 MB read.
    """
    p = Path(path)
    if not p.exists() or p.stat().st_size == 0:
        return None
    with p.open("rb") as fh:
        line = fh.readline()
    if not line.endswith(b"\n"):
        return None                                 # a file that is only a torn line has no header
    try:
        obj = json.loads(line)
    except json.JSONDecodeError as exc:
        raise CorruptRecord(f"{p}:1: the first record does not parse ({exc})") from exc
    return obj if isinstance(obj, dict) else None


class _Appender:
    """One line per record, one `write()` syscall per line, `O_APPEND`.

    The single syscall is the SIGKILL guarantee: Python's buffered writer would hold a partial
    buffer that a kill discards mid-line, and two `write()` calls for one record can be interrupted
    between them. A short write is treated as an error rather than retried — on a regular file it
    means the filesystem is full, and a retry would append the remainder of a line whose first half
    is already a torn tail.
    """

    def __init__(self, path: str | Path, *, fsync: bool = False) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._fd = os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
        self._fsync = fsync
        self.bytes_written = 0
        self.n_records = 0

    @property
    def is_new(self) -> bool:
        return self.path.stat().st_size == 0

    def append(self, obj: Mapping[str, Any]) -> int:
        # `canonical_json` has `allow_nan=False`, so a NaN that slipped past validation raises here
        # rather than being written as the literal `NaN`, which is not JSON and which every strict
        # reader in this repo would then refuse.
        data = (canonical_json(obj) + "\n").encode("utf-8")
        n = os.write(self._fd, data)
        if n != len(data):
            raise CorruptRecord(
                f"{self.path}: short write ({n} of {len(data)} bytes) — the record file now ends in "
                "a torn line. This is a full or failing filesystem, not something to retry.")
        if self._fsync:
            os.fsync(self._fd)
        self.bytes_written += n
        self.n_records += 1
        return n

    def close(self) -> None:
        if self._fd >= 0:
            os.close(self._fd)
            self._fd = -1


# ══ rows ═════════════════════════════════════════════════════════════════════════════════════════
@dataclass(frozen=True)
class RunProvenance:
    """Everything that has to be true of a run before it is allowed to produce a number.

    `clip_norm` is here rather than in the config blob because the pre-clip audit needs a reference
    it can read from the store alone: "did this series ever exceed the threshold, and did it ever
    land exactly on it" is not answerable without knowing the threshold.
    """

    run_id: str
    arm: str                       # 'scmd' | 'ar' — §9's two arms
    tier: str                      # 'pilot40m' | 'main150m' | 'smoke'
    corpus_id: str
    config_hash: str
    tokenizer_id: str
    shard_manifest_sha: str
    git_sha: str
    git_dirty: bool
    host: str
    clip_norm: float = 1.0         # §8.1
    n_params: int = 0
    pid: int = 0
    gpu_name: str = ""
    notes: str = ""

    def check(self) -> None:
        missing = [f for f in REQUIRED_PROVENANCE if not str(getattr(self, f, "")).strip()]
        if missing:
            raise ProvenanceIncomplete(
                f"run {self.run_id or '<unnamed>'}: provenance fields {missing} are empty. §9's "
                "comparison is the claim that both arms saw the same data; it is checkable only if "
                "every identity is recorded when the run starts.")
        if "/" in self.run_id or self.run_id in (".", "..") or self.run_id.startswith("."):
            raise ProvenanceIncomplete(
                f"run_id {self.run_id!r} is not usable as a directory name — the record lives at "
                "runs/<run_id>/metrics.jsonl and a path separator would scatter it.")
        if not math.isfinite(self.clip_norm) or self.clip_norm <= 0:
            raise ProvenanceIncomplete(f"clip_norm must be a positive finite float, got "
                                       f"{self.clip_norm!r}")

    def as_dict(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        d["git_dirty"] = bool(self.git_dirty)
        return d


@dataclass(frozen=True)
class RunRow:
    """The registry row as stored. `is_gate` travels with it, so a reader can tell a gate run from a
    scratch one without consulting anything outside the store."""

    run_id: str
    arm: str
    tier: str
    status: str
    is_gate: bool
    corpus_id: str
    config_hash: str
    tokenizer_id: str
    shard_manifest_sha: str
    git_sha: str
    git_dirty: bool
    host: str
    pid: int
    gpu_name: str
    clip_norm: float
    n_params: int
    created_at: str
    heartbeat_at: str | None = None
    finished_at: str | None = None
    notes: str = ""

    @staticmethod
    def from_sql(r: sqlite3.Row) -> RunRow:
        return RunRow(
            run_id=r["run_id"], arm=r["arm"], tier=r["tier"], status=r["status"],
            is_gate=bool(r["is_gate"]), corpus_id=r["corpus_id"], config_hash=r["config_hash"],
            tokenizer_id=r["tokenizer_id"], shard_manifest_sha=r["shard_manifest_sha"],
            git_sha=r["git_sha"], git_dirty=bool(r["git_dirty"]), host=r["host"], pid=r["pid"],
            gpu_name=r["gpu_name"], clip_norm=r["clip_norm"], n_params=r["n_params"],
            created_at=r["created_at"], heartbeat_at=r["heartbeat_at"],
            finished_at=r["finished_at"], notes=r["notes"])


@dataclass(frozen=True)
class StepRow:
    """One optimizer step. Validated before anything is written, never after.

    `loss_by_t` is exactly `N_T_BUCKETS` long and an unsampled bucket is `None` — see the module
    docstring for why zero is the dangerous answer. `grad_norm_preclip` is the name it is because
    the value it is not would make R8 undetectable.
    """

    step: int
    epoch: int
    wall_s: float
    loss: float
    loss_by_t: Sequence[float | None]
    grad_norm_preclip: float
    lr: float
    mfu: float
    tokens: int
    step_ms: float
    grad_norm_postclip: float | None = None
    tok_per_s: float | None = None
    vram_peak_gb: float | None = None
    ptr_frac_pred: float | None = None
    ptr_frac_gold: float | None = None

    def check(self, *, clip_norm: float | None = None) -> None:
        if self.step < 0 or self.epoch < 0 or self.tokens < 0:
            raise MetricError(f"step {self.step}: step, epoch and tokens are counts, not signed "
                              f"quantities (epoch={self.epoch}, tokens={self.tokens})")
        if len(self.loss_by_t) != N_T_BUCKETS:
            raise MetricError(
                f"step {self.step}: loss_by_t has {len(self.loss_by_t)} buckets, expected "
                f"{N_T_BUCKETS}. The table has ten columns and a shorter vector would write the "
                "wrong bucket's loss into the bucket R8 is read from.")
        for i, v in enumerate(self.loss_by_t):
            if v is None:
                continue                            # unsampled: NULL, and deliberately not 0.0
            _finite(f"loss_by_t[{i}]", v, self.step)
        for name in ("wall_s", "loss", "grad_norm_preclip", "lr", "mfu", "step_ms"):
            _finite(name, getattr(self, name), self.step)
        for name in ("grad_norm_postclip", "tok_per_s", "vram_peak_gb", "ptr_frac_pred",
                     "ptr_frac_gold"):
            v = getattr(self, name)
            if v is not None:
                _finite(name, v, self.step)
        if self.grad_norm_preclip < 0:
            raise MetricError(f"step {self.step}: a norm cannot be negative "
                              f"({self.grad_norm_preclip})")
        if self.mfu > 1.0:
            raise MfuAboveOne(
                f"step {self.step}: mfu = {self.mfu} > 1.0. Model FLOPs Utilisation above 1 means "
                "the hand-written FLOP count is wrong (§2.2 takes the definition from "
                "`chowdhery2022palm`), not that the card exceeded its own peak. "
                "`[S12].mfu_le_one` is asserted at every logged step for exactly this reason.")
        if self.mfu < 0.0:
            raise MetricError(f"step {self.step}: mfu = {self.mfu} < 0")
        if self.grad_norm_postclip is not None and clip_norm is not None:
            want = min(self.grad_norm_preclip, clip_norm)
            if abs(self.grad_norm_postclip - want) > 1e-6 * max(1.0, abs(want)):
                raise ClipInconsistency(
                    f"step {self.step}: grad_norm_postclip = {self.grad_norm_postclip} but "
                    f"min(preclip {self.grad_norm_preclip}, clip {clip_norm}) = {want}. Either the "
                    "two values are swapped — which is the failure that makes R8 undetectable — or "
                    "the norm was measured at the wrong point in the step.")

    def as_record(self) -> dict[str, Any]:
        d = dataclasses.asdict(self)
        d["loss_by_t"] = [None if v is None else float(v) for v in self.loss_by_t]
        return d

    @staticmethod
    def from_record(d: Mapping[str, Any]) -> StepRow:
        known = {f.name for f in dataclasses.fields(StepRow)}
        return StepRow(**{k: v for k, v in d.items() if k in known})

    @staticmethod
    def from_sql(r: sqlite3.Row) -> StepRow:
        return StepRow(
            step=r["step"], epoch=r["epoch"], wall_s=r["wall_s"], loss=r["loss"],
            loss_by_t=tuple(r[f"loss_t{i}"] for i in range(N_T_BUCKETS)),
            grad_norm_preclip=r["grad_norm_preclip"], lr=r["lr"], mfu=r["mfu"],
            tokens=r["tokens"], step_ms=r["step_ms"],
            grad_norm_postclip=r["grad_norm_postclip"], tok_per_s=r["tok_per_s"],
            vram_peak_gb=r["vram_peak_gb"], ptr_frac_pred=r["ptr_frac_pred"],
            ptr_frac_gold=r["ptr_frac_gold"])


def mfu(*, model_flops_per_step: float, step_s: float, peak_flops: float) -> float:
    """§2.2's MFU, computed in ONE place so the store's gate and the loop's number agree.

    `chowdhery2022palm` §5, verbatim from `references/notes/chowdhery2022palm.md`:

        "comparison of system efficiency, called model FLOPs utilization (MFU). This is the ratio of
         the observed [throughput to the theoretical maximum throughput]"

        "compute the forward+backward passes, and not rematerialization. MFU therefore allows fair
         comparisons [across systems]"

    Two consequences worth stating where the formula lives. **The numerator is a hand-written FLOP
    count of the forward+backward passes** — `gates.md` asks for exactly that, because a library's
    estimate is another implementation that can be wrong in the same direction as the one it is
    checking. And **rematerialisation is excluded by definition**: if activation checkpointing is
    ever turned on, the recompute must NOT enter `model_flops_per_step`, or the number stops being
    comparable with §2.2's table and with PaLM's own 46.2%.

    Raises `MfuAboveOne` rather than returning it, on the same reasoning as `StepRow.check`: a ratio
    above 1 is a wrong FLOP count, and a wrong FLOP count discovered in a report three days later is
    a report that has to be withdrawn.
    """
    if step_s <= 0 or peak_flops <= 0:
        raise MetricError(f"step_s and peak_flops must be positive, got {step_s}, {peak_flops}")
    if model_flops_per_step < 0:
        raise MetricError(f"model_flops_per_step must be non-negative, got {model_flops_per_step}")
    got = model_flops_per_step / step_s / peak_flops
    if got > 1.0:
        raise MfuAboveOne(
            f"mfu = {got} > 1.0 from {model_flops_per_step} FLOPs in {step_s} s against a peak of "
            f"{peak_flops}. The FLOP count is wrong — or it is crediting rematerialisation, which "
            "§2.2's definition excludes.")
    return got


def _finite(name: str, value: Any, step: int) -> None:
    v = float(value)
    if not math.isfinite(v):
        raise NonFiniteMetric(
            f"step {step}: {name} = {value!r}. The step must be aborted WITHOUT updating, and "
            "nothing is written to either backend — a NaN row would put a hole in the record that "
            "looks like a measurement.")


@dataclass(frozen=True)
class EvalKey:
    """The full identity of an eval metric, as one name.

    `(run_id, step, name)` is the eval primary key, so the split and the ablation have to be IN the
    name: pass@1 on `file` and pass@1 on `novel_premises` are two metrics, and §9's scoreboard is a
    table over exactly that product. The columns beside the name are derived from it, never supplied
    separately, so they cannot disagree with it.
    """

    metric: str
    split: str = ""
    ablation: str = ""

    def __post_init__(self) -> None:
        if not self.metric or "/" in self.metric:
            raise MetricError(f"metric {self.metric!r} must be non-empty and contain no '/'")
        if self.split and self.split not in SPLIT_NAMES_ALL:
            raise MetricError(
                f"split {self.split!r} is not one of {SPLIT_NAMES_ALL}. §7.3 reports all three and a typo'd "
                "fourth would render as its own column in the scoreboard, which is how a split "
                "nobody defined acquires a number.")
        if self.ablation and self.ablation not in ABLATIONS:
            raise MetricError(f"ablation {self.ablation!r} is not one of {ABLATIONS}")

    @property
    def name(self) -> str:
        if self.ablation:
            return f"{self.metric}/{self.split or '-'}/{self.ablation}"
        if self.split:
            return f"{self.metric}/{self.split}"
        return self.metric

    @staticmethod
    def parse(name: str) -> EvalKey:
        parts = name.split("/")
        if len(parts) == 1:
            return EvalKey(parts[0])
        if len(parts) == 2:
            return EvalKey(parts[0], parts[1])
        if len(parts) == 3:
            return EvalKey(parts[0], "" if parts[1] == "-" else parts[1], parts[2])
        raise MetricError(f"eval name {name!r} has more than three components")

    @property
    def is_passk(self) -> bool:
        return self.metric.startswith("pass@")


@dataclass(frozen=True)
class EvalPoint:
    """One EAV row. `n` and `estimator` travel with the value because §9's scoreboard labels every
    cell with both, and a pass@32 whose `n` is unknown is not quotable."""

    key: EvalKey
    step: int
    value: float
    n: int | None = None
    estimator: str = ""
    at: str = ""
    extra: Mapping[str, Any] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.key.name


@dataclass(frozen=True)
class Latest:
    """The dashboard's per-run snapshot: the last step row and the latest value of every eval."""

    run: RunRow
    step: StepRow | None
    evals: dict[str, EvalPoint]
    heartbeat_age_s: float | None


@dataclass(frozen=True)
class PreclipAudit:
    """`[S12].grad_norm_is_preclip` as a measurement rather than an assurance.

    `verdict` is one of `preclip` / `postclip` / `undetermined`, and the third is first-class for
    the same reason `inconclusive` is: a run of 50 steps cannot distinguish the two series, and
    answering anyway would be the more dangerous mistake.
    """

    run_id: str
    clip_norm: float
    n_steps: int
    n_above_clip: int
    n_exactly_clip: int
    max_preclip: float
    verdict: str
    reason: str

    @property
    def ok(self) -> bool:
        return self.verdict == "preclip"


@dataclass(frozen=True)
class WriteStats:
    """What the store cost the run. `[S12].write_overhead_frac_max = 0.005` of a 135.7 ms step."""

    n_writes: int
    total_s: float
    bytes_written: int

    @property
    def mean_ms(self) -> float:
        return 0.0 if not self.n_writes else 1000.0 * self.total_s / self.n_writes

    def frac_of(self, step_ms: float) -> float:
        """Mean write time as a fraction of one training step. The gate's own quantity."""
        if step_ms <= 0:
            raise MetricError(f"step_ms must be positive, got {step_ms}")
        return self.mean_ms / step_ms


@dataclass(frozen=True)
class ResumeResult:
    steps_deleted: int
    evals_deleted: int


@dataclass(frozen=True)
class ReindexResult:
    """What a rebuild replayed. `dropped_tail_bytes` is summed over every file, so a rebuild says
    how much of the record a crash cost rather than leaving it to be inferred."""

    runs: int
    steps: int
    evals: int
    events: int
    comparisons: int
    files: int
    dropped_tail_bytes: int


# ══ schema ═══════════════════════════════════════════════════════════════════════════════════════
def _step_ddl() -> str:
    cols = ",\n  ".join(f"{c} {t}" for c, t in _STEP_COLUMNS)
    return (
        "CREATE TABLE IF NOT EXISTS step_metric (\n"
        f"  {cols},\n"
        "  PRIMARY KEY (run_id, step)\n"
        # WITHOUT ROWID clusters the rows on (run_id, step), which is the only access pattern the
        # dashboard, the resume path and the gate have: one run, in step order. With a rowid table
        # the same query is an index seek followed by a random main-table read per row.
        ") WITHOUT ROWID"
    )


_DDL: Final[tuple[str, ...]] = (
    "CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID",
    """CREATE TABLE IF NOT EXISTS run (
         run_id TEXT PRIMARY KEY,
         arm TEXT NOT NULL,
         tier TEXT NOT NULL,
         status TEXT NOT NULL CHECK (status IN ('running','finished','failed','killed')),
         is_gate INTEGER NOT NULL CHECK (is_gate IN (0,1)),
         corpus_id TEXT NOT NULL,
         config_hash TEXT NOT NULL,
         tokenizer_id TEXT NOT NULL,
         shard_manifest_sha TEXT NOT NULL,
         git_sha TEXT NOT NULL,
         git_dirty INTEGER NOT NULL CHECK (git_dirty IN (0,1)),
         host TEXT NOT NULL,
         pid INTEGER NOT NULL DEFAULT 0,
         gpu_name TEXT NOT NULL DEFAULT '',
         clip_norm REAL NOT NULL,
         n_params INTEGER NOT NULL DEFAULT 0,
         created_at TEXT NOT NULL,
         heartbeat_at TEXT,
         finished_at TEXT,
         notes TEXT NOT NULL DEFAULT ''
       ) WITHOUT ROWID""",
    _step_ddl(),
    # Append-only, enforced by the database rather than by everyone remembering. DELETE stays legal
    # because `resume()` needs it; UPDATE has no legitimate caller at all, and an UPDATE is how a
    # metric quietly becomes the value someone wished it had been.
    """CREATE TRIGGER IF NOT EXISTS step_metric_is_append_only
       BEFORE UPDATE ON step_metric
       BEGIN SELECT RAISE(ABORT, 'step_metric is append-only; resume() is the only removal path');
       END""",
    """CREATE TABLE IF NOT EXISTS eval_metric (
         run_id TEXT NOT NULL,
         step INTEGER NOT NULL,
         name TEXT NOT NULL,
         metric TEXT NOT NULL,
         split TEXT NOT NULL DEFAULT '',
         ablation TEXT NOT NULL DEFAULT '',
         value REAL NOT NULL,
         n INTEGER,
         estimator TEXT NOT NULL DEFAULT '',
         at TEXT NOT NULL,
         extra_json TEXT NOT NULL DEFAULT '{}',
         PRIMARY KEY (run_id, step, name)
       ) WITHOUT ROWID""",
    # Covering, and ordered so that "the latest value of every metric" is one ordered pass over this
    # run's eval rows instead of a scan of everyone's. `[S12].query_ms_max = 50` on a 3M-row store is
    # a statement about this index and about `step_metric`'s clustering, not about the machine.
    "CREATE INDEX IF NOT EXISTS eval_latest ON eval_metric (run_id, name, step DESC, value)",
    """CREATE TRIGGER IF NOT EXISTS eval_metric_is_append_only
       BEFORE UPDATE ON eval_metric
       BEGIN SELECT RAISE(ABORT, 'eval_metric is append-only; resume() is the only removal path');
       END""",
    """CREATE TABLE IF NOT EXISTS event (
         run_id TEXT NOT NULL,
         seq INTEGER NOT NULL,
         at TEXT NOT NULL,
         kind TEXT NOT NULL,
         payload_json TEXT NOT NULL DEFAULT '{}',
         PRIMARY KEY (run_id, seq)
       ) WITHOUT ROWID""",
    """CREATE TABLE IF NOT EXISTS comparison (
         name TEXT PRIMARY KEY,
         arm_a TEXT NOT NULL,
         arm_b TEXT NOT NULL,
         metric TEXT NOT NULL,
         rule_json TEXT NOT NULL,
         rule_sha TEXT NOT NULL,
         declared_at TEXT NOT NULL,
         declared_git_sha TEXT NOT NULL,
         verdict TEXT NOT NULL DEFAULT 'undecided'
           CHECK (verdict IN ('undecided','a_wins','b_wins','inconclusive')),
         decided_at TEXT,
         evidence_json TEXT NOT NULL DEFAULT '{}'
       ) WITHOUT ROWID""",
    """CREATE TABLE IF NOT EXISTS lease (
         gpu_key TEXT PRIMARY KEY,
         run_id TEXT,
         host TEXT NOT NULL,
         pid INTEGER NOT NULL,
         acquired_at TEXT NOT NULL,
         released_at TEXT,
         note TEXT NOT NULL DEFAULT ''
       ) WITHOUT ROWID""",
)


# ══ the store ════════════════════════════════════════════════════════════════════════════════════
class MetricStore:
    """One global SQLite index over per-run JSONL records.

    Single-writer per process by design: the trainer logs, the dataloader workers do not. The
    connection is not shared across threads, and two *processes* (the SCMD arm and the AR arm) may
    write concurrently because WAL permits it — `busy_timeout` covers the brief writer lock.
    """

    def __init__(self, db_path: str | Path, *, runs_root: str | Path,
                 journal_path: str | Path | None = None, timeout_s: float = 30.0,
                 fsync: bool = False, readonly: bool = False) -> None:
        self.db_path = Path(db_path)
        self.runs_root = Path(runs_root)
        #: The global journal holds the records that are not about one run — comparisons and the GPU
        #: lease. Same format, different scope; a run's own file is `runs/<run_id>/metrics.jsonl`.
        self.journal_path = (Path(journal_path) if journal_path is not None
                             else self.db_path.with_name(self.db_path.stem + ".jsonl"))
        self.readonly = readonly
        self._fsync = fsync
        self._appenders: dict[str, _Appender] = {}
        self._journal: _Appender | None = None
        self._runs: dict[str, RunRow] = {}
        self._last_step: dict[str, int] = {}
        self._seq: dict[str, int] = {}
        self._write_s = 0.0
        self._n_writes = 0
        self._bytes = 0
        self._conn = self._connect(timeout_s)

    @classmethod
    def for_host(cls, cfg: HostConfig, **kw: Any) -> MetricStore:
        """The store at this host's configured locations — `$data_root/metrics.sqlite3`, `runs/`.

        Here rather than in `run.py` and `daemon.py` separately, because two callers deriving the
        same two paths is how a dashboard ends up reading a different database than the one the
        trainer is writing. `scmd.common.paths` is the only source of both.
        """
        return cls(cfg.metrics_db, runs_root=cfg.runs_root, **kw)

    # ── connection ───────────────────────────────────────────────────────────────────────────────
    def _connect(self, timeout_s: float) -> sqlite3.Connection:
        if self.readonly:
            conn = _connect_readonly(self.db_path, timeout_s=timeout_s)
            self._require_db_schema(conn)
            return conn
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(self.db_path), timeout=timeout_s, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        # NORMAL, not FULL: under WAL a commit at NORMAL does not fsync, which is what keeps the
        # per-step index write inside the 0.68 ms budget. What it gives up is the last few commits
        # under POWER LOSS — and those are exactly what `reindex()` replays out of the record.
        conn.execute("PRAGMA synchronous=NORMAL")
        conn.execute(f"PRAGMA busy_timeout={int(timeout_s * 1000)}")
        for stmt in _DDL:
            conn.execute(stmt)
        found = conn.execute("SELECT value FROM meta WHERE key='metric_schema'").fetchone()
        if found is None:
            conn.execute("INSERT INTO meta (key, value) VALUES ('metric_schema', ?)",
                         (str(METRIC_SCHEMA),))
        else:
            self._require_db_schema(conn)
        return conn

    @staticmethod
    def _require_db_schema(conn: sqlite3.Connection) -> None:
        row = conn.execute("SELECT value FROM meta WHERE key='metric_schema'").fetchone()
        found = None if row is None else int(row[0])
        try:
            require_schema("metric", found, where="metrics.sqlite3")
        except Exception as exc:                    # SchemaMismatch, re-raised in this module's tree
            raise SchemaRefused(str(exc)) from exc

    def close(self) -> None:
        for a in self._appenders.values():
            a.close()
        self._appenders.clear()
        if self._journal is not None:
            self._journal.close()
            self._journal = None
        self._conn.close()

    def __enter__(self) -> MetricStore:
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def _writable(self) -> None:
        if self.readonly:
            raise ReadOnlyStore(
                "this store was opened read-only (P6 opens it that way, and a dashboard that can "
                "write can corrupt a run). Open it without readonly=True to log.")

    # ── record files ─────────────────────────────────────────────────────────────────────────────
    def record_path(self, run_id: str) -> Path:
        return self.runs_root / run_id / "metrics.jsonl"

    def _appender_for(self, run_id: str) -> _Appender:
        a = self._appenders.get(run_id)
        if a is None:
            path = self.record_path(run_id)
            existed = path.exists() and path.stat().st_size > 0
            if existed:
                # Refuse a record file from another schema major BEFORE appending to it. Mixing two
                # majors in one file would make the file unreadable by both readers.
                head = read_header(path)
                try:
                    require_schema("metric", (head or {}).get("metric_schema"), where=str(path))
                except Exception as exc:
                    raise SchemaRefused(str(exc)) from exc
            a = _Appender(path, fsync=self._fsync)
            if not existed:
                a.append({"kind": "header", "metric_schema": METRIC_SCHEMA, "run_id": run_id,
                          "created_at": utc_stamp()})
            self._appenders[run_id] = a
        return a

    def _journal_appender(self) -> _Appender:
        if self._journal is None:
            existed = self.journal_path.exists() and self.journal_path.stat().st_size > 0
            if existed:
                head = read_header(self.journal_path)
                try:
                    require_schema("metric", (head or {}).get("metric_schema"),
                                   where=str(self.journal_path))
                except Exception as exc:
                    raise SchemaRefused(str(exc)) from exc
            self._journal = _Appender(self.journal_path, fsync=self._fsync)
            if not existed:
                self._journal.append({"kind": "header", "metric_schema": METRIC_SCHEMA,
                                      "created_at": utc_stamp()})
        return self._journal

    # ── runs ─────────────────────────────────────────────────────────────────────────────────────
    def open_run(self, prov: RunProvenance, *, gate: bool = False,
                 now: float | None = None) -> RunHandle:
        """Register a run (or reopen one) and return the handle everything else is logged through.

        `gate=True` is the R4-grade run: a dirty tree is REFUSED rather than recorded, and so is a
        tree with no nameable commit — `scmd.common.ids.git_sha` returns `"unknown"` on an unborn
        HEAD, and a gate number that names no commit is attributable to nothing.
        """
        self._writable()
        prov.check()
        if gate and prov.git_dirty:
            raise DirtyTreeRefused(
                f"run {prov.run_id} is a GATE run and the tree is dirty. Commit first: every §9 "
                "comparison is an argument about which code produced which number, and a dirty "
                "tree breaks the tie between them. A non-gate run records git_dirty=1 and proceeds.")
        if gate and prov.git_sha == "unknown":
            raise DirtyTreeRefused(
                f"run {prov.run_id} is a GATE run whose git_sha is 'unknown' — there is no commit "
                "to attribute the result to.")

        at = utc_stamp(now)
        existing = self.run(prov.run_id)
        if existing is not None:
            drift = {f: (getattr(existing, f), getattr(prov, f))
                     for f in IMMUTABLE_PROVENANCE
                     if getattr(existing, f) != getattr(prov, f)}
            if drift:
                raise ProvenanceDrift(
                    f"run {prov.run_id} was registered with a different identity; "
                    + "; ".join(f"{k}: stored {a!r} != offered {b!r}" for k, (a, b) in
                                sorted(drift.items()))
                    + ". Resuming into a changed corpus or config makes one loss curve out of two "
                      "experiments.")

        rec = {"kind": "run", "run_id": prov.run_id, "at": at, "is_gate": bool(gate),
               **prov.as_dict()}
        self._append_then_index(prov.run_id, rec, lambda: self._apply_run(rec))
        self._last_step.setdefault(prov.run_id, self._max_step(prov.run_id))
        self._seq.setdefault(prov.run_id, self._max_seq(prov.run_id))
        return RunHandle(self, prov.run_id)

    def _apply_run(self, rec: Mapping[str, Any]) -> None:
        cur = self._conn.execute("SELECT run_id FROM run WHERE run_id = ?", (rec["run_id"],))
        if cur.fetchone() is None:
            self._conn.execute(
                "INSERT INTO run (run_id, arm, tier, status, is_gate, corpus_id, config_hash, "
                "tokenizer_id, shard_manifest_sha, git_sha, git_dirty, host, pid, gpu_name, "
                "clip_norm, n_params, created_at, notes) "
                "VALUES (?,?,?,'running',?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (rec["run_id"], rec["arm"], rec["tier"], int(bool(rec["is_gate"])),
                 rec["corpus_id"], rec["config_hash"], rec["tokenizer_id"],
                 rec["shard_manifest_sha"], rec["git_sha"], int(bool(rec["git_dirty"])),
                 rec["host"], int(rec.get("pid", 0)), rec.get("gpu_name", ""),
                 float(rec["clip_norm"]), int(rec.get("n_params", 0)), rec["at"],
                 rec.get("notes", "")))
        else:
            # A reopen: the run is running again, on whatever pid and host it now has. Identity
            # fields are not touched — `open_run` already refused a drift in them.
            self._conn.execute(
                "UPDATE run SET status='running', finished_at=NULL, pid=?, host=?, gpu_name=? "
                "WHERE run_id=?",
                (int(rec.get("pid", 0)), rec["host"], rec.get("gpu_name", ""), rec["run_id"]))
        self._runs.pop(rec["run_id"], None)

    def run(self, run_id: str) -> RunRow | None:
        r = self._conn.execute("SELECT * FROM run WHERE run_id = ?", (run_id,)).fetchone()
        return None if r is None else RunRow.from_sql(r)

    def runs(self) -> list[RunRow]:
        return [RunRow.from_sql(r) for r in
                self._conn.execute("SELECT * FROM run ORDER BY created_at, run_id")]

    def _run_cached(self, run_id: str) -> RunRow:
        row = self._runs.get(run_id)
        if row is None:
            got = self.run(run_id)
            if got is None:
                raise MetricError(
                    f"run {run_id!r} is not registered. `open_run` first — a metric row whose "
                    "provenance is unknown is a number nobody can attribute.")
            self._runs[run_id] = got
            row = got
        return row

    # ── the write path ───────────────────────────────────────────────────────────────────────────
    def _append_then_index(self, run_id: str | None, rec: Mapping[str, Any],
                           apply: Any) -> None:
        """THE ordering invariant: record first, index second, timed as one write.

        A crash between the two leaves the index one row behind the record, which `reindex()`
        repairs. The reverse order would leave a row in the index that no record justifies, and
        nothing could tell it from a real one.
        """
        t0 = time.perf_counter()
        appender = self._journal_appender() if run_id is None else self._appender_for(run_id)
        n = appender.append(rec)
        apply()
        self._write_s += time.perf_counter() - t0
        self._n_writes += 1
        self._bytes += n

    def log_step(self, run_id: str, row: StepRow) -> None:
        """Record one optimizer step. Validation happens first, so a NaN writes nothing anywhere."""
        self._writable()
        run = self._run_cached(run_id)
        if run.status != "running":
            raise MetricError(
                f"run {run_id} is {run.status!r}; a step logged after the run stopped belongs to no "
                "trajectory. Reopen it with `open_run` — which re-checks the provenance — if this "
                "is a resume. (`log_eval` is deliberately NOT restricted this way: scoring a "
                "finished run's checkpoints is exactly what S15 and S17 do.)")
        row.check(clip_norm=run.clip_norm)
        last = self._last_step.get(run_id, self._max_step(run_id))
        if row.step <= last and last >= 0:
            raise AppendOnly(
                f"run {run_id}: step {row.step} was already logged (last = {last}). Steps are "
                "strictly increasing; a re-logged step is either a duplicate write or a resume "
                "that forgot to call `resume()`, and both would put two values on one point of a "
                "curve. The primary key refuses it a second time, for writers that bypass this.")
        rec = {"kind": "step", "run_id": run_id, **row.as_record()}
        self._append_then_index(run_id, rec, lambda: self._apply_step(run_id, row))
        self._last_step[run_id] = row.step

    def _apply_step(self, run_id: str, row: StepRow) -> None:
        vals = _step_values(run_id, row)
        placeholders = ",".join("?" * len(vals))
        try:
            self._conn.execute(
                f"INSERT INTO step_metric ({','.join(STEP_COLUMNS)}) VALUES ({placeholders})", vals)
        except sqlite3.IntegrityError as exc:
            raise AppendOnly(f"run {run_id}: step {row.step} already in the index ({exc})") from exc

    def log_eval(self, run_id: str, key: EvalKey | str, value: float, *, step: int,
                 n: int | None = None, estimator: str = "", extra: Mapping[str, Any] | None = None,
                 now: float | None = None) -> None:
        """Record one eval/diagnostic value at the step of the checkpoint it scored.

        A `pass@k` row must carry `n` and the Codex estimator. `[S15].naive_estimator_in_passk_rows`
        is 0, `scmd.eval.passk.pass_at_k_naive` returns an object rather than a float so it cannot be
        passed here by accident, and this is the layer that refuses it if it is.
        """
        self._writable()
        self._run_cached(run_id)
        k = EvalKey.parse(key) if isinstance(key, str) else key
        v = float(value)
        if not math.isfinite(v):
            raise NonFiniteMetric(f"eval {k.name} at step {step} is {value!r}")
        if step < 0:
            raise MetricError(f"eval {k.name}: step {step} is negative")
        if k.is_passk:
            if estimator == NAIVE_ESTIMATOR:
                raise MetricError(
                    f"{k.name}: the naive n=k estimate may not be written into a pass@k row "
                    "([S15].naive_estimator_in_passk_rows = 0). It is a different quantity with "
                    "different variance, and a scoreboard cell cannot carry the warning.")
            if estimator != PASSK_ESTIMATOR:
                raise MetricError(
                    f"{k.name}: estimator must be {PASSK_ESTIMATOR!r}, got {estimator!r} — §9's "
                    "scoreboard labels every cell with its estimator and an unlabelled pass@k is "
                    "not quotable.")
            if n is None or n <= 0:
                raise MetricError(f"{k.name}: pass@k rows carry the n they were estimated from")
        if self._eval_exists(run_id, step, k.name):
            raise AppendOnly(
                f"run {run_id}: {k.name} at step {step} is already recorded. Eval rows are "
                "append-only; a re-scored checkpoint after a rollback needs `resume()` first.")
        rec = {"kind": "eval", "run_id": run_id, "at": utc_stamp(now), "step": int(step),
               "name": k.name, "metric": k.metric, "split": k.split, "ablation": k.ablation,
               "value": v, "n": None if n is None else int(n), "estimator": estimator,
               "extra": dict(extra or {})}
        self._append_then_index(run_id, rec, lambda: self._apply_eval(rec))

    def _apply_eval(self, rec: Mapping[str, Any]) -> None:
        key = EvalKey.parse(rec["name"])
        if (key.metric, key.split, key.ablation) != (rec["metric"], rec["split"], rec["ablation"]):
            raise MetricError(
                f"eval row {rec['name']!r} contradicts its own columns "
                f"(metric={rec['metric']!r}, split={rec['split']!r}, ablation={rec['ablation']!r}). "
                "The columns are derived from the name so that a group-by and a lookup cannot "
                "disagree.")
        self._conn.execute(
            "INSERT INTO eval_metric (run_id, step, name, metric, split, ablation, value, n, "
            "estimator, at, extra_json) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (rec["run_id"], int(rec["step"]), rec["name"], rec["metric"], rec["split"],
             rec["ablation"], float(rec["value"]), rec["n"], rec["estimator"], rec["at"],
             canonical_json(rec.get("extra", {}))))

    def _eval_exists(self, run_id: str, step: int, name: str) -> bool:
        return self._conn.execute(
            "SELECT 1 FROM eval_metric WHERE run_id=? AND step=? AND name=?",
            (run_id, int(step), name)).fetchone() is not None

    def event(self, run_id: str, kind: str, payload: Mapping[str, Any] | None = None, *,
              now: float | None = None) -> int:
        """Append a run event — `start`, `intruder`, `note`, anything the supervisor observes."""
        self._writable()
        self._run_cached(run_id)
        seq = self._seq.get(run_id, self._max_seq(run_id)) + 1
        rec = {"kind": "event", "run_id": run_id, "seq": seq, "at": utc_stamp(now),
               "event": kind, "payload": dict(payload or {})}
        self._append_then_index(run_id, rec, lambda: self._apply_event(rec))
        self._seq[run_id] = seq
        return seq

    def _apply_event(self, rec: Mapping[str, Any]) -> None:
        self._conn.execute(
            "INSERT INTO event (run_id, seq, at, kind, payload_json) VALUES (?,?,?,?,?)",
            (rec["run_id"], int(rec["seq"]), rec["at"], rec["event"],
             canonical_json(rec.get("payload", {}))))

    def heartbeat(self, run_id: str, *, now: float | None = None) -> str:
        """Refresh the liveness stamp. Not an event row: at one per 60 s over 57 h it would be
        3,420 rows of noise around the events that mean something."""
        self._writable()
        self._run_cached(run_id)
        at = utc_stamp(now)
        rec = {"kind": "heartbeat", "run_id": run_id, "at": at}
        self._append_then_index(run_id, rec, lambda: self._apply_heartbeat(rec))
        return at

    def _apply_heartbeat(self, rec: Mapping[str, Any]) -> None:
        self._conn.execute("UPDATE run SET heartbeat_at=? WHERE run_id=?",
                           (rec["at"], rec["run_id"]))
        self._runs.pop(rec["run_id"], None)

    def finish_run(self, run_id: str, status: str, *, now: float | None = None) -> None:
        """What `ExecStopPost=finalize` calls. After this, `status='running'` on a dead unit is
        ALWAYS a real anomaly — which is what makes the dashboard's heartbeat panel mean something.
        """
        self._writable()
        if status not in RUN_STATUSES or status == "running":
            raise MetricError(f"status {status!r} must be one of "
                              f"{tuple(s for s in RUN_STATUSES if s != 'running')}")
        self._run_cached(run_id)
        seq = self._seq.get(run_id, self._max_seq(run_id)) + 1
        rec = {"kind": "status", "run_id": run_id, "seq": seq, "at": utc_stamp(now),
               "status": status}
        self._append_then_index(run_id, rec, lambda: self._apply_status(rec))
        self._seq[run_id] = seq

    def _apply_status(self, rec: Mapping[str, Any]) -> None:
        self._conn.execute("UPDATE run SET status=?, finished_at=? WHERE run_id=?",
                           (rec["status"], rec["at"], rec["run_id"]))
        self._conn.execute(
            "INSERT INTO event (run_id, seq, at, kind, payload_json) VALUES (?,?,?,?,?)",
            (rec["run_id"], int(rec["seq"]), rec["at"], rec["status"], "{}"))
        self._runs.pop(rec["run_id"], None)

    def resume(self, run_id: str, step: int, *, now: float | None = None) -> ResumeResult:
        """Roll the INDEX back to a checkpoint. The record keeps everything.

        `DELETE FROM step_metric WHERE step > S` is the plan's clause; `eval_metric` follows it for
        the reason in the module docstring. The `resume` record is what makes the deletion part of
        the replay, so a rebuilt index is the same index and not a fuller one.
        """
        self._writable()
        self._run_cached(run_id)
        seq = self._seq.get(run_id, self._max_seq(run_id)) + 1
        rec = {"kind": "resume", "run_id": run_id, "seq": seq, "at": utc_stamp(now),
               "at_step": int(step)}
        box: dict[str, int] = {}
        self._append_then_index(run_id, rec, lambda: box.update(self._apply_resume(rec)))
        self._seq[run_id] = seq
        self._last_step[run_id] = int(step)
        return ResumeResult(steps_deleted=box.get("steps", 0), evals_deleted=box.get("evals", 0))

    def _apply_resume(self, rec: Mapping[str, Any]) -> dict[str, int]:
        run_id, step = rec["run_id"], int(rec["at_step"])
        cur = self._conn.execute("DELETE FROM step_metric WHERE run_id=? AND step>?",
                                 (run_id, step))
        steps = cur.rowcount
        cur = self._conn.execute("DELETE FROM eval_metric WHERE run_id=? AND step>?",
                                 (run_id, step))
        evals = cur.rowcount
        self._conn.execute(
            "INSERT INTO event (run_id, seq, at, kind, payload_json) VALUES (?,?,?,'resume',?)",
            (run_id, int(rec["seq"]), rec["at"],
             canonical_json({"at_step": step, "steps_deleted": steps, "evals_deleted": evals})))
        return {"steps": steps, "evals": evals}

    # ── the GPU lease registry ───────────────────────────────────────────────────────────────────
    def record_lease(self, gpu_key: str, *, run_id: str | None, host: str, pid: int,
                     note: str = "", now: float | None = None) -> None:
        """Record who holds the GPU. The EXCLUSION is `flock` in `daemon.py`; this is the
        human-readable half, so the dashboard can name the holder and a report can say why an hour
        of throughput looks wrong."""
        self._writable()
        rec = {"kind": "lease", "gpu_key": gpu_key, "run_id": run_id, "host": host,
               "pid": int(pid), "acquired_at": utc_stamp(now), "released_at": None, "note": note}
        self._append_then_index(None, rec, lambda: self._apply_lease(rec))

    def release_lease(self, gpu_key: str, *, now: float | None = None) -> None:
        self._writable()
        rec = {"kind": "lease", "gpu_key": gpu_key, "released_at": utc_stamp(now)}
        self._append_then_index(None, rec, lambda: self._apply_lease(rec))

    def _apply_lease(self, rec: Mapping[str, Any]) -> None:
        if rec.get("acquired_at"):
            self._conn.execute(
                "INSERT INTO lease (gpu_key, run_id, host, pid, acquired_at, released_at, note) "
                "VALUES (?,?,?,?,?,NULL,?) ON CONFLICT(gpu_key) DO UPDATE SET run_id=excluded.run_id"
                ", host=excluded.host, pid=excluded.pid, acquired_at=excluded.acquired_at, "
                "released_at=NULL, note=excluded.note",
                (rec["gpu_key"], rec.get("run_id"), rec["host"], int(rec["pid"]),
                 rec["acquired_at"], rec.get("note", "")))
        else:
            self._conn.execute("UPDATE lease SET released_at=? WHERE gpu_key=?",
                               (rec["released_at"], rec["gpu_key"]))

    def lease(self, gpu_key: str) -> dict[str, Any] | None:
        r = self._conn.execute("SELECT * FROM lease WHERE gpu_key=?", (gpu_key,)).fetchone()
        return None if r is None else dict(r)

    def record_intruder(self, run_id: str, *, pid: int, name: str, vram_mb: float,
                        now: float | None = None) -> int:
        """A process holding VRAM that is not this run. `ollama` listens on 127.0.0.1:11434 and is a
        lazy consumer `flock` cannot stop, so DETECTION is the achievable goal — and it is only
        worth anything if it lands in the run's own record beside the MFU it degraded."""
        return self.event(run_id, "intruder", {"pid": int(pid), "name": name,
                                               "vram_mb": float(vram_mb)}, now=now)

    # ── the pre-registered R4 comparison ─────────────────────────────────────────────────────────
    def declare_comparison(self, name: str, *, arm_a: str, arm_b: str, metric: str,
                           rule: Mapping[str, Any], git_sha: str,
                           now: float | None = None) -> dict[str, Any]:
        """Pre-register one R4 decision rule. Idempotent for an identical rule, refused otherwise.

        Two checks make this a pre-registration rather than a note: a rule may not be declared
        against a run that has already FINISHED, and a declared rule may not be edited. The stored
        `rule_sha` is what the second one turns on.
        """
        self._writable()
        rule_json = canonical_json(dict(rule))
        rule_sha = sha256_str(rule_json)
        at = utc_stamp(now)
        existing = self.comparison(name)
        if existing is not None:
            if existing["rule_sha"] != rule_sha:
                raise PreRegistration(
                    f"comparison {name!r} was declared at {existing['declared_at']} with a "
                    "different rule. A pre-registration that can be edited after the curves are "
                    "visible is not one — declare a new comparison under a new name and let both "
                    "be visible.")
            return existing
        for arm in (arm_a, arm_b):
            row = self.run(arm)
            if row is not None and row.finished_at is not None:
                raise PreRegistration(
                    f"comparison {name!r} names run {arm}, which finished at {row.finished_at}. "
                    "The R4 rule is declared BEFORE the runs finish; declaring it afterwards is "
                    "choosing the rule that gives the answer you have already seen (WR-20).")
        rec = {"kind": "comparison", "name": name, "arm_a": arm_a, "arm_b": arm_b,
               "metric": metric, "rule_json": rule_json, "rule_sha": rule_sha,
               "declared_at": at, "declared_git_sha": git_sha}
        self._append_then_index(None, rec, lambda: self._apply_comparison(rec))
        got = self.comparison(name)
        assert got is not None
        return got

    def _apply_comparison(self, rec: Mapping[str, Any]) -> None:
        self._conn.execute(
            "INSERT INTO comparison (name, arm_a, arm_b, metric, rule_json, rule_sha, declared_at, "
            "declared_git_sha) VALUES (?,?,?,?,?,?,?,?)",
            (rec["name"], rec["arm_a"], rec["arm_b"], rec["metric"], rec["rule_json"],
             rec["rule_sha"], rec["declared_at"], rec["declared_git_sha"]))

    def decide_comparison(self, name: str, verdict: str, *,
                          evidence: Mapping[str, Any] | None = None,
                          now: float | None = None) -> dict[str, Any]:
        """Write the verdict. `inconclusive` is one of the four, and the check is re-run here.

        Re-checking that `declared_at` precedes both runs' `finished_at` at DECISION time is not
        redundant: `declare_comparison` can only see the runs that existed when it ran, and this is
        the moment where a rule written after the fact would be used.
        """
        self._writable()
        if verdict not in VERDICTS or verdict == "undecided":
            raise MetricError(
                f"verdict {verdict!r} must be one of "
                f"{tuple(v for v in VERDICTS if v != 'undecided')} — 'inconclusive' is a verdict "
                "and is not the same fact as 'undecided'.")
        row = self.comparison(name)
        if row is None:
            raise PreRegistration(
                f"comparison {name!r} was never declared. A verdict with no pre-registered rule is "
                "the thing the comparison table exists to make impossible.")
        declared = utc_epoch(row["declared_at"])
        for arm in (row["arm_a"], row["arm_b"]):
            r = self.run(arm)
            if r is not None and r.finished_at is not None and utc_epoch(r.finished_at) < declared:
                raise PreRegistration(
                    f"comparison {name!r} was declared at {row['declared_at']}, after run {arm} "
                    f"finished at {r.finished_at}.")
        rec = {"kind": "decision", "name": name, "verdict": verdict, "decided_at": utc_stamp(now),
               "evidence": dict(evidence or {})}
        self._append_then_index(None, rec, lambda: self._apply_decision(rec))
        got = self.comparison(name)
        assert got is not None
        return got

    def _apply_decision(self, rec: Mapping[str, Any]) -> None:
        cur = self._conn.execute(
            "UPDATE comparison SET verdict=?, decided_at=?, evidence_json=? WHERE name=?",
            (rec["verdict"], rec["decided_at"], canonical_json(rec.get("evidence", {})),
             rec["name"]))
        if cur.rowcount == 0:
            raise PreRegistration(f"comparison {rec['name']!r} is not in the index")

    def comparison(self, name: str) -> dict[str, Any] | None:
        r = self._conn.execute("SELECT * FROM comparison WHERE name=?", (name,)).fetchone()
        return None if r is None else dict(r)

    def comparisons(self) -> list[dict[str, Any]]:
        return [dict(r) for r in
                self._conn.execute("SELECT * FROM comparison ORDER BY declared_at, name")]

    # ── reads ────────────────────────────────────────────────────────────────────────────────────
    def _max_step(self, run_id: str) -> int:
        r = self._conn.execute("SELECT MAX(step) FROM step_metric WHERE run_id=?",
                               (run_id,)).fetchone()
        return -1 if r is None or r[0] is None else int(r[0])

    def _max_seq(self, run_id: str) -> int:
        r = self._conn.execute("SELECT MAX(seq) FROM event WHERE run_id=?", (run_id,)).fetchone()
        return 0 if r is None or r[0] is None else int(r[0])

    def last_step(self, run_id: str) -> StepRow | None:
        """The clustered lookup the whole table shape exists for: one index seek, no scan."""
        r = self._conn.execute(
            "SELECT * FROM step_metric WHERE run_id=? ORDER BY step DESC LIMIT 1",
            (run_id,)).fetchone()
        return None if r is None else StepRow.from_sql(r)

    def step_rows(self, run_id: str, *, start: int = 0,
                  end: int | None = None) -> Iterator[StepRow]:
        sql = "SELECT * FROM step_metric WHERE run_id=? AND step>=?"
        args: list[Any] = [run_id, int(start)]
        if end is not None:
            sql += " AND step<=?"
            args.append(int(end))
        sql += " ORDER BY step"
        for r in self._conn.execute(sql, args):
            yield StepRow.from_sql(r)

    def n_steps(self, run_id: str) -> int:
        return int(self._conn.execute("SELECT COUNT(*) FROM step_metric WHERE run_id=?",
                                      (run_id,)).fetchone()[0])

    def eval_points(self, run_id: str, name: str | None = None) -> list[EvalPoint]:
        sql = "SELECT * FROM eval_metric WHERE run_id=?"
        args: list[Any] = [run_id]
        if name is not None:
            sql += " AND name=?"
            args.append(name)
        sql += " ORDER BY name, step"
        return [_eval_point(r) for r in self._conn.execute(sql, args)]

    def latest_evals(self, run_id: str) -> dict[str, EvalPoint]:
        """The latest value of every eval metric, in one ordered pass over `eval_latest`.

        `MAX(step)` with bare columns is SQLite's documented min/max special case: the other columns
        come from the row that supplied the maximum. It is SQLite-specific, so it is named here and
        asserted in `test_train_metrics.py` rather than assumed to hold forever.
        """
        rows = self._conn.execute(
            "SELECT run_id, MAX(step) AS step, name, metric, split, ablation, value, n, estimator, "
            "at, extra_json FROM eval_metric WHERE run_id=? GROUP BY name", (run_id,))
        return {r["name"]: _eval_point(r) for r in rows}

    def latest(self, run_id: str, *, now: float | None = None) -> Latest:
        """The dashboard's snapshot. `[S12].query_ms_max = 50` is measured against this call."""
        run = self._run_cached(run_id)
        age = None
        if run.heartbeat_at is not None:
            age = (time.time() if now is None else now) - utc_epoch(run.heartbeat_at)
        return Latest(run=run, step=self.last_step(run_id), evals=self.latest_evals(run_id),
                      heartbeat_age_s=age)

    def heartbeat_age_s(self, run_id: str, *, now: float | None = None) -> float | None:
        run = self.run(run_id)
        if run is None or run.heartbeat_at is None:
            return None
        return (time.time() if now is None else now) - utc_epoch(run.heartbeat_at)

    def stale_runs(self, *, max_age_s: float, now: float | None = None) -> list[RunRow]:
        """Runs still claiming to be running whose heartbeat has gone quiet.

        With `ExecStopPost=finalize` in the unit, every clean stop writes a terminal status — so
        anything this returns is a real anomaly rather than an ambiguity, which is the property that
        makes it worth a panel.
        """
        t = time.time() if now is None else now
        out = []
        for r in self.runs():
            if r.status != "running":
                continue
            if r.heartbeat_at is None or t - utc_epoch(r.heartbeat_at) > max_age_s:
                out.append(r)
        return out

    def events(self, run_id: str, kind: str | None = None) -> list[dict[str, Any]]:
        sql = "SELECT * FROM event WHERE run_id=?"
        args: list[Any] = [run_id]
        if kind is not None:
            sql += " AND kind=?"
            args.append(kind)
        sql += " ORDER BY seq"
        return [dict(r) for r in self._conn.execute(sql, args)]

    # ── audits ───────────────────────────────────────────────────────────────────────────────────
    def grad_norm_is_preclip(self, run_id: str, *, min_steps: int = 200) -> PreclipAudit:
        """`[S12]`'s named instrument: does this run's grad-norm series look pre-clip?

        A pre-clip series exceeds the clip threshold sometimes — that is what clipping is FOR — and
        essentially never lands exactly on it, since equality between two independently computed
        float64 values does not happen by chance. A post-clip series is the mirror image: never
        above, and exactly equal on every step that clipped. Neither is a proof, and the return
        value says which of the three answers it is rather than forcing a boolean.
        """
        run = self._run_cached(run_id)
        clip = run.clip_norm
        row = self._conn.execute(
            "SELECT COUNT(*) AS n, "
            "       SUM(CASE WHEN grad_norm_preclip > ? THEN 1 ELSE 0 END) AS above, "
            "       SUM(CASE WHEN grad_norm_preclip = ? THEN 1 ELSE 0 END) AS exact, "
            "       MAX(grad_norm_preclip) AS mx "
            "FROM step_metric WHERE run_id=?", (clip, clip, run_id)).fetchone()
        n = int(row["n"] or 0)
        above = int(row["above"] or 0)
        exact = int(row["exact"] or 0)
        mx = float(row["mx"] or 0.0)
        if n < min_steps:
            verdict, reason = "undetermined", (
                f"{n} steps is below the {min_steps} needed to tell the two series apart; warm-up "
                "alone can keep a pre-clip norm under the threshold")
        elif exact > 0:
            verdict, reason = "postclip", (
                f"{exact} of {n} steps report a norm EXACTLY equal to the clip threshold {clip}. "
                "Two independently computed float64 values do not collide; this is the clipped "
                "value being logged, and R8 is capped at the threshold by construction")
        elif above == 0:
            verdict, reason = "postclip", (
                f"no step in {n} exceeds the clip threshold {clip} (max {mx}). Either clipping "
                "never fired at all — in which case the threshold is doing nothing and should be "
                "said so — or the logged value is the post-clip one")
        else:
            verdict, reason = "preclip", (
                f"{above} of {n} steps exceed the clip threshold {clip} (max {mx}), and none "
                "equals it exactly")
        return PreclipAudit(run_id=run_id, clip_norm=clip, n_steps=n, n_above_clip=above,
                            n_exactly_clip=exact, max_preclip=mx, verdict=verdict, reason=reason)

    def write_stats(self) -> WriteStats:
        return WriteStats(n_writes=self._n_writes, total_s=self._write_s, bytes_written=self._bytes)

    def write_overhead_frac(self, step_ms: float) -> float:
        """`[S12].write_overhead_frac_max` as this process measured it."""
        return self.write_stats().frac_of(step_ms)


@dataclass
class RunHandle:
    """A run's write surface. Everything it does is `store.<method>(run_id, ...)`.

    A context manager, but a deliberately incomplete one: leaving the block cleanly does NOT mark
    the run finished, because the unit's `ExecStopPost=finalize` is what does that, and a handle
    that finalised on scope exit would make a killed run and a completed one look the same. Leaving
    it with an exception DOES record `failed` plus the exception, since nothing else will.
    """

    store: MetricStore
    run_id: str

    def log_step(self, row: StepRow) -> None:
        self.store.log_step(self.run_id, row)

    def log_eval(self, key: EvalKey | str, value: float, **kw: Any) -> None:
        self.store.log_eval(self.run_id, key, value, **kw)

    def event(self, kind: str, payload: Mapping[str, Any] | None = None, **kw: Any) -> int:
        return self.store.event(self.run_id, kind, payload, **kw)

    def heartbeat(self, **kw: Any) -> str:
        return self.store.heartbeat(self.run_id, **kw)

    def resume(self, step: int, **kw: Any) -> ResumeResult:
        return self.store.resume(self.run_id, step, **kw)

    def finish(self, status: str = "finished", **kw: Any) -> None:
        self.store.finish_run(self.run_id, status, **kw)

    def __enter__(self) -> RunHandle:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        if exc_type is not None:
            self.store.event(self.run_id, "exception",
                             {"type": exc_type.__name__, "message": str(exc)[:2000]})
            self.store.finish_run(self.run_id, "failed")


def _step_values(run_id: str, row: StepRow) -> tuple[Any, ...]:
    """Flatten a `StepRow` into the column order, refusing any mismatch in either direction."""
    flat: dict[str, Any] = {"run_id": run_id}
    for f in dataclasses.fields(row):
        if f.name == "loss_by_t":
            for i, v in enumerate(row.loss_by_t):
                flat[f"loss_t{i}"] = None if v is None else float(v)
        else:
            flat[f.name] = getattr(row, f.name)
    if set(flat) != set(STEP_COLUMNS):
        raise MetricError(
            "StepRow and step_metric have drifted: "
            f"fields without a column {sorted(set(flat) - set(STEP_COLUMNS))}, "
            f"columns without a field {sorted(set(STEP_COLUMNS) - set(flat))}. Both halves come "
            "from `_STEP_COLUMNS`; adding a metric means adding it there.")
    return tuple(flat[c] for c in STEP_COLUMNS)


def _eval_point(r: sqlite3.Row | Mapping[str, Any]) -> EvalPoint:
    # `.keys()` is not redundant: `sqlite3.Row` is a SEQUENCE, so `"x" in row` tests the row's
    # VALUES and would answer this question about the wrong thing.
    extra_raw = r["extra_json"] if "extra_json" in r.keys() else "{}"  # noqa: SIM118
    return EvalPoint(key=EvalKey.parse(r["name"]), step=int(r["step"]), value=float(r["value"]),
                     n=None if r["n"] is None else int(r["n"]), estimator=r["estimator"],
                     at=r["at"], extra=json.loads(extra_raw or "{}"))


def _connect_readonly(db_path: str | Path, *, timeout_s: float = 30.0) -> sqlite3.Connection:
    """`mode=ro` plus `PRAGMA query_only=1`. NEVER `immutable=1`.

    `immutable=1` tells SQLite the file cannot change, so it stops checking the WAL — a dashboard
    opened that way against a LIVE database renders whatever the file said at open time and shows a
    stale run as a healthy one, with no error anywhere. That is the failure this function's
    existence prevents someone from rediscovering.
    """
    uri = f"file:{Path(db_path).as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, timeout=timeout_s, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only=1")
    return conn


# ══ rebuild ══════════════════════════════════════════════════════════════════════════════════════
def reindex(db_path: str | Path, *, runs_root: str | Path,
            journal_path: str | Path | None = None) -> ReindexResult:
    """Rebuild the index from the records — the operation that makes SQLite disposable.

    Built into a sibling file and moved into place with `os.replace`, so a rebuild that dies halfway
    leaves the old index rather than a half-built one. The replay order is journal first (comparisons
    and leases refer to runs but do not depend on their rows) then each run's file in sorted order,
    and within a file strictly as written — which is what makes a resume replay to the same deletion
    it originally performed.
    """
    db_path = Path(db_path)
    runs_root = Path(runs_root)
    journal = (Path(journal_path) if journal_path is not None
               else db_path.with_name(db_path.stem + ".jsonl"))
    tmp = db_path.with_name(db_path.name + ".rebuild")
    if tmp.exists():
        tmp.unlink()
    for suffix in ("-wal", "-shm"):
        p = tmp.with_name(tmp.name + suffix)
        if p.exists():
            p.unlink()

    counts = {"runs": 0, "steps": 0, "evals": 0, "events": 0, "comparisons": 0}
    files = 0
    dropped = 0
    store = MetricStore(tmp, runs_root=runs_root, journal_path=journal)
    try:
        conn = store._conn                          # replay writes to the index only, by definition
        if journal.exists():
            files += 1
            dropped += scan_jsonl(journal, lambda rec: _replay_journal(store, rec, counts))
        record_files = sorted(runs_root.glob("*/metrics.jsonl")) if runs_root.exists() else []
        for path in record_files:
            files += 1
            # One transaction per run file: 284,800 autocommitted inserts are 284,800 WAL commits,
            # and a rebuild is the one place where nothing is durable until it finishes anyway.
            conn.execute("BEGIN")
            dropped += scan_jsonl(path, lambda rec: _replay_run(store, rec, counts))
            conn.execute("COMMIT")
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    finally:
        store.close()
    for suffix in ("", "-wal", "-shm"):
        src = tmp.with_name(tmp.name + suffix)
        dst = db_path.with_name(db_path.name + suffix)
        if src.exists():
            os.replace(src, dst)
        elif dst.exists():
            dst.unlink()
    return ReindexResult(runs=counts["runs"], steps=counts["steps"], evals=counts["evals"],
                         events=counts["events"], comparisons=counts["comparisons"], files=files,
                         dropped_tail_bytes=dropped)


def _replay_journal(store: MetricStore, rec: Mapping[str, Any], counts: dict[str, int]) -> None:
    kind = rec["kind"]
    if kind == "header":
        try:
            require_schema("metric", rec.get("metric_schema"), where="journal")
        except Exception as exc:
            raise SchemaRefused(str(exc)) from exc
    elif kind == "comparison":
        store._apply_comparison(rec)
        counts["comparisons"] += 1
    elif kind == "decision":
        store._apply_decision(rec)
    elif kind == "lease":
        store._apply_lease(rec)
    else:
        raise CorruptRecord(f"journal record kind {kind!r} is not one of {JOURNAL_KINDS}")


def _replay_run(store: MetricStore, rec: Mapping[str, Any], counts: dict[str, int]) -> None:
    kind = rec["kind"]
    if kind == "header":
        try:
            require_schema("metric", rec.get("metric_schema"), where=str(rec.get("run_id")))
        except Exception as exc:
            raise SchemaRefused(str(exc)) from exc
    elif kind == "run":
        store._apply_run(rec)
        counts["runs"] += 1
    elif kind == "step":
        store._apply_step(rec["run_id"], StepRow.from_record(rec))
        counts["steps"] += 1
    elif kind == "eval":
        store._apply_eval(rec)
        counts["evals"] += 1
    elif kind == "event":
        store._apply_event(rec)
        counts["events"] += 1
    elif kind == "heartbeat":
        store._apply_heartbeat(rec)
    elif kind == "status":
        store._apply_status(rec)
        counts["events"] += 1
    elif kind == "resume":
        store._apply_resume(rec)
        counts["events"] += 1
    else:
        raise CorruptRecord(f"run record kind {kind!r} is not one of {RECORD_KINDS}")


def index_digest(db_path: str | Path) -> str:
    """A content hash of everything in the index, for "the rebuild equals the original" tests.

    Deliberately not `sha256_file(db)`: two SQLite files with identical logical content differ in
    page layout, free pages and the WAL, so a byte hash would answer a question nobody asked.
    """
    conn = _connect_readonly(db_path)
    try:
        parts: list[str] = []
        for table, order in (("run", "run_id"), ("step_metric", "run_id, step"),
                             ("eval_metric", "run_id, step, name"), ("event", "run_id, seq"),
                             ("comparison", "name"), ("lease", "gpu_key")):
            for row in conn.execute(f"SELECT * FROM {table} ORDER BY {order}"):
                # Again `.keys()` deliberately — iterating a `sqlite3.Row` yields its values.
                parts.append(canonical_json({table: {k: row[k] for k in row.keys()}}))  # noqa: SIM118
        return sha256_str("\n".join(parts))
    finally:
        conn.close()


# ══ synthetic data — for the committed fixture and the query benchmark ═══════════════════════════
def synthetic_run(store: MetricStore, *, run_id: str = "smoke-scmd-fixture", n_steps: int = 2000,
                  seed: int = 0, arm: str = "scmd", tier: str = "pilot40m",
                  eval_every: int = 500, t0: float = 1.7e9) -> RunHandle:
    """Write a plausible run through the REAL write path — record and index, both.

    This is the generator behind `metrics_sample.sqlite` (consumed by P6 and P7) and behind the
    query benchmark, which is why it exists in the module rather than in one test: a fixture, a
    laptop-sized benchmark and node1's 3M-row measurement should be the same rows at three sizes,
    with the row count as an argument rather than three copies of a loop.

    Deterministic in `seed` alone — including the timestamps, which are derived from `t0` rather
    than read from the clock, so two runs of the generator produce byte-identical records.
    """
    rng = python_random(stream_seed(seed, "metrics.synthetic_run"))
    prov = RunProvenance(
        run_id=run_id, arm=arm, tier=tier, corpus_id="9831f3a0501bc66a",
        config_hash=f"cfg{seed:04d}", tokenizer_id="ms16k", shard_manifest_sha="synthetic",
        git_sha="0" * 40, git_dirty=False, host="synthetic", clip_norm=1.0, n_params=46_950_000,
        notes="synthetic — generated by scmd.train.metrics.synthetic_run")
    h = store.open_run(prov, now=t0)
    step_ms = REF_STEP_MS
    for s in range(n_steps):
        # A decaying loss with noise, a grad norm that spikes through warm-up and settles, and
        # bucket 0 both noisier and higher — the shape R8 is read against, so a dashboard built on
        # this fixture is exercised on the signal it exists to show.
        base = 4.0 * math.exp(-s / max(1.0, n_steps / 3.0)) + 0.35
        loss = base + rng.gauss(0.0, 0.02)
        buckets: list[float | None] = []
        for b in range(N_T_BUCKETS):
            if rng.random() < 0.08:
                buckets.append(None)                # unsampled at this step: NULL, never 0.0
            else:
                buckets.append(base * (1.0 + 0.45 * (N_T_BUCKETS - 1 - b) / N_T_BUCKETS)
                               + rng.gauss(0.0, 0.03))
        warm = max(0.0, 1.0 - s / 400.0)
        grad = 0.35 + 2.5 * warm + abs(rng.gauss(0.0, 0.12)) + (2.0 if rng.random() < 0.01 else 0.0)
        row = StepRow(
            step=s, epoch=s // max(1, n_steps // 20), wall_s=s * step_ms / 1000.0, loss=loss,
            loss_by_t=buckets, grad_norm_preclip=grad, grad_norm_postclip=min(grad, 1.0),
            lr=3e-4 * min(1.0, (s + 1) / 200.0), mfu=0.34 + rng.gauss(0.0, 0.005),
            tokens=64 * ENCODER_TOKENS, step_ms=step_ms + rng.gauss(0.0, 2.0),
            tok_per_s=64 * ENCODER_TOKENS / (step_ms / 1000.0), vram_peak_gb=11.7,
            ptr_frac_pred=0.21 + rng.gauss(0.0, 0.01), ptr_frac_gold=0.22)
        store.log_step(run_id, row)
        if eval_every and s and s % eval_every == 0:
            at = t0 + s * step_ms / 1000.0
            for split in SPLITS:
                store.log_eval(run_id, EvalKey("pass@1", split), min(0.42, s / n_steps * 0.4),
                               step=s, n=64, estimator=PASSK_ESTIMATOR, now=at)
            store.log_eval(run_id, EvalKey("afp"), 1.0 + 2.0 * rng.random(), step=s, now=at)
            store.heartbeat(run_id, now=at)
    return h


def synthetic_index(store: MetricStore, *, run_id: str, n_steps: int, seed: int = 0,
                    t0: float = 1.7e9) -> int:
    """INDEX ONLY: bulk rows with no durable record. For benchmarks, and for nothing else.

    `[S12].query_ms_max = 50` is a claim about a 3M-row store, and writing 3M records through the
    real path to measure a SELECT would spend minutes producing 1.2 GB of JSONL that the query never
    reads. So this exists — and it is deliberately named for what makes it illegitimate: the rows it
    writes are not in any record, so `reindex()` erases them. A test asserts exactly that, which is
    also the cheapest demonstration that SQLite here is an index and not a store.
    """
    store._writable()
    rng = python_random(stream_seed(seed, "metrics.synthetic_index"))
    prov = RunProvenance(
        run_id=run_id, arm="scmd", tier="bench", corpus_id="bench", config_hash="bench",
        tokenizer_id="bench", shard_manifest_sha="bench", git_sha="0" * 40, git_dirty=False,
        host="bench", clip_norm=1.0)
    store.open_run(prov, now=t0)
    conn = store._conn
    placeholders = ",".join("?" * len(STEP_COLUMNS))
    sql = f"INSERT INTO step_metric ({','.join(STEP_COLUMNS)}) VALUES ({placeholders})"
    batch: list[tuple[Any, ...]] = []
    conn.execute("BEGIN")
    for s in range(n_steps):
        row = StepRow(step=s, epoch=s // 2848, wall_s=s * 0.1357, loss=1.0 + rng.random(),
                      loss_by_t=[None if (s + b) % 13 == 0 else 1.0 + rng.random()
                                 for b in range(N_T_BUCKETS)],
                      grad_norm_preclip=0.5 + rng.random(), grad_norm_postclip=None, lr=3e-4,
                      mfu=0.34, tokens=64 * ENCODER_TOKENS, step_ms=REF_STEP_MS)
        batch.append(_step_values(run_id, row))
        if len(batch) >= 20_000:
            conn.executemany(sql, batch)
            batch.clear()
    if batch:
        conn.executemany(sql, batch)
    conn.execute("COMMIT")
    store._last_step[run_id] = n_steps - 1
    return n_steps


__all__ = [
    "ENCODER_TOKENS",
    "JOURNAL_KINDS",
    "METRIC_SCHEMA",
    "NAIVE_ESTIMATOR",
    "N_T_BUCKETS",
    "PASSK_ESTIMATOR",
    "RECORD_KINDS",
    "REF_STEP_MS",
    "RUN_STATUSES",
    "STEP_COLUMNS",
    "VERDICTS",
    "AppendOnly",
    "ClipInconsistency",
    "CorruptRecord",
    "DirtyTreeRefused",
    "EvalKey",
    "EvalPoint",
    "JsonlRead",
    "Latest",
    "MetricError",
    "MetricStore",
    "MfuAboveOne",
    "NonFiniteMetric",
    "PreRegistration",
    "PreclipAudit",
    "ProvenanceDrift",
    "ProvenanceIncomplete",
    "ReadOnlyStore",
    "ReindexResult",
    "ResumeResult",
    "RunHandle",
    "RunProvenance",
    "RunRow",
    "SchemaRefused",
    "StepRow",
    "WriteStats",
    "index_digest",
    "mfu",
    "read_header",
    "read_jsonl",
    "reindex",
    "scan_jsonl",
    "synthetic_index",
    "synthetic_run",
    "utc_epoch",
    "utc_stamp",
]
