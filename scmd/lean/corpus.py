"""The corpus-wide extraction pass: all 8,169 `Mathlib/**/*.lean` files through the REPL, once.

WHAT THIS PRODUCES AND WHY IT IS A STAGE GATE
─────────────────────────────────────────────
`config/gates.toml` declares four `required_measurements` for S2 — `corpus.theorem_headers_seen`,
`corpus.parsed_blocks_v2`, `corpus.declarations_v2`, `corpus.distinct_names_v2` — and until they exist
the stage is INCOMPLETE no matter how green the unit tests are. They are the corpus-wide counterpart
of whitepaper §3.2's regex-derived table, and §3.2's 182,250 is a **floor the REPL extractor must
beat**, not a target: the inherited regex-plus-bracket-depth scan reached 182,250 of 183,683 headers
(99.2%), and a principled extractor that parses fewer blocks than a regex is a broken extractor.

S3 is gated on this run for a reason that is not bureaucratic. Dependency resolution is built on top
of `Decl.spans[].used_constants` and `Decl.opens`, and an extractor whose corpus-wide behaviour has
never been observed can be wrong in ways 240 green unit tests cannot see — a file family whose decl
dump fails, a keyword the parser reports differently, a name that never joins.

`infotree: "full"` IS REQUIRED, AND MEASURED TO BE
──────────────────────────────────────────────────
`run_file`'s cheaper default, `infotree: "original"`, was measured on node1 against five files
spanning the size distribution: it yields **zero** declarations. It filters out the
`Lean.Parser.Command.declaration` `CommandInfo` roots the extractor navigates from, so the whole
boundary story collapses. `full` costs 8-16x the reply bytes (10.5 MB of JSON for a 55 KB source) and
roughly 2-4x the wall clock, and there is no cheaper mode that works. That closes the "per-file size
ladder" question the S2 plan left open: there is no rung to descend to. What remains is to never
RETAIN a full infotree — each reply is reduced to counts and `Decl` records inside the worker and then
dropped, so peak memory is one file per worker rather than one corpus.

RESUMABILITY IS A PROPERTY OF THE OUTPUT FILE, NOT OF A CHECKPOINT
──────────────────────────────────────────────────────────────────
Each file's record is appended to `records.jsonl` as a single line as soon as it completes. A resumed
run reads the module names already present and skips them. There is no separate progress file to fall
out of sync with the data, and a kill -9 costs at most the in-flight files.

Line order is COMPLETION order, deliberately: `map_ordered` would hold every record in memory to
restore input order, which for 182k declarations with their spans is gigabytes for no gain. The
records are a set keyed by `module`, `summarise()` is order-independent, and every consumer sorts.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from scmd.common import ids
from scmd.common.log import get
from scmd.lean.extract import FileExtract, dump_module_decls, extract_from_reply, module_name_of
from scmd.lean.pool import Job, JobResult, PoolConfig, ReplPool
from scmd.lean.repl import LeanPaths, ReplResult

log = get("scmd.lean.corpus")

#: The corpus is `Mathlib/**/*.lean` and nothing else. Whitepaper Appendix A3 fixes the population:
#: "8,169 files under `library/.lake/packages/mathlib/Mathlib`". The same checkout also carries
#: `MathlibTest/` (382), `Archive/` (84), `Counterexamples/` (29) and `scripts/` — real Lean, but not
#: the population §3.2's counts are about, and including them would silently inflate every figure
#: this run is compared against.
CORPUS_SUBDIR = "Mathlib"

#: The §3.2 BASELINE, reproduced in SHAPE. A `theorem`/`lemma` keyword at the start of a line, after
#: the usual modifiers. Over the same 8,169 files it yields 183,730 against §3.2's published 183,683;
#: the +47 is unattributed, because the original script is not in this repo (`tools/measure/` is
#: empty). What IS established independently is the population: the run's `source_bytes` came to
#: 94,723,694, which is §3.2's published character count exactly.
#:
#: It is carried in every record, and that is the point: the parser's header count and this one are
#: two independent readings of the same file, and their DIFFERENCE is the measurement. The first full
#: corpus pass reported 174,048 parser headers against 183,684 regex headers, and the 9,636-header gap
#: was what exposed `Lean.Parser.Command.in` — spread over 2,855 files at a mean of 3.4 each, it was
#: invisible in every per-file check and obvious the moment the two counts sat side by side.
#:
#: The regex is NOT authoritative, and the final numbers say so in both directions: it matches inside
#: docstrings and commented-out regions (248 such matches, see `strip_lean_comments`), and it MISSES
#: `open X in theorem ...` written on one line. Over the full corpus: raw 183,730, uncommented
#: 183,482, parser 183,524 — the parser above the corrected baseline, below the raw one. A gap in
#: either direction is a question to answer, not a verdict.
HEADER_REGEX = re.compile(
    r"^\s*(?:@\[[^\]]*\]\s*)?"
    r"(?:private\s+|protected\s+|noncomputable\s+|nonrec\s+|scoped\s+|local\s+)*"
    r"(theorem|lemma)\b", re.MULTILINE)


def strip_lean_comments(src: str) -> str:
    """Remove Lean comments, honouring NESTING. Line structure is preserved.

    Lean block comments nest, and that is not a technicality here. `Mathlib/Data/Nat/Squarefree.lean`
    comments out its whole obsolete `norm_num` extension with a `/-` at line 403 closing at line 583,
    and that region contains a `/-! ... -/` section header at line 405. A non-greedy `/-.*?-/` stops at
    the INNER `-/` and leaves 178 lines of commented-out code looking like source — including 8
    `theorem` headers that the regex baseline duly counts and the parser correctly does not.
    Nesting-aware stripping is therefore the difference between "the baseline over-counts, we think"
    and a number.

    Newlines are kept so `^` anchors still see the original line structure. String literals containing
    `/-` would confuse this, which is acceptable for a measurement of comment content and is why it is
    used only to CROSS-CHECK the parser, never to extract anything.
    """
    out: list[str] = []
    i, n, depth = 0, len(src), 0
    while i < n:
        if src.startswith("/-", i):
            depth += 1
            i += 2
            continue
        if depth and src.startswith("-/", i):
            depth -= 1
            i += 2
            continue
        if not depth and src.startswith("--", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if not depth:
            out.append(src[i])
        elif src[i] == "\n":
            out.append("\n")
        i += 1
    return "".join(out)

#: Per-file REPL budget, and it MUST scale with source size. Measured on node1, one uncontended
#: session per file, `infotree: "full"`:
#:
#:      3.4 KB → 2.5 s    15 KB → 3.6 s    37 KB → 7.7 s
#:      7.6 KB → 1.6 s                     74-75 KB → 46 s, 63 s, 108 s
#:
#: The cost is superlinear in source size, so one flat budget is either useless for the tail or
#: absurd for the bulk. A flat 600 s was the first attempt and it cost 16 x 600 s of dead time: the
#: 16 largest modules were scheduled first, ran concurrently on 16 workers, and CPU contention pushed
#: each past a budget that was 6x its uncontended cost. The ladder below is ~8x the measured
#: uncontended time at every size, which leaves room for contention without letting a genuinely hung
#: file hold a worker indefinitely.
DEFAULT_FILE_TIMEOUT_S = 300
DEFAULT_DUMP_TIMEOUT_S = 300
#: Seconds per KB of source, added to the floor above. 75 KB → 300 + 900 = 1200 s, against 108 s
#: measured uncontended.
FILE_TIMEOUT_S_PER_KB = 12.0


def file_timeout_for(source_bytes: int, *, floor_s: int = DEFAULT_FILE_TIMEOUT_S) -> int:
    """The REPL budget for one file. A timeout is a backstop, never a schedule."""
    return int(floor_s + FILE_TIMEOUT_S_PER_KB * source_bytes / 1024)


#: A file at or above this size is HEAVY and is admitted under a separate, much smaller concurrency
#: limit. Measured peak RSS of one repl process elaborating one file (VmHWM, node1):
#:
#:      3.4 KB → 0.70 GB    15 KB → 1.02 GB    74 KB → 2.27 GB
#:      7.6 KB → 0.98 GB    37 KB → 1.13 GB    75 KB → 1.91 GB
#:
#: so the heavy tail costs ~2x a light file in memory and ~15-40x in CPU. Sixteen heavy files in
#: flight measured 71 GB of 94 in use and drove every one of them past its timeout. The gate exists
#: because the two limits are different quantities: the POOL is sized for throughput on the bulk, and
#: the heavy tail needs a cap on how much of that bulk capacity it can occupy at once.
#:
#: 40 KB is above the corpus's p90 (27.9 KB), so this selects 339 of 8,169 files (4.1%) and leaves the
#: other 96% at full pool width. `schedule_files` interleaves them through the bulk, which is what
#: keeps the gate a safety limit rather than the run's bottleneck.
HEAVY_SOURCE_BYTES = 40_000

#: Sessions are NOT warmed with `import Mathlib`: `run_file` elaborates the file's own header, so a
#: pre-imported environment is paid for and then never used.
#:
#: Recycling is by job count because each `run_file` leaves ANOTHER environment behind in the
#: session — memory grows with files served, not with the current file, and that is what took 16
#: workers to 91 GB of 94. Heavy files bypass this entirely: the job closes its session as soon as a
#: heavy file is done, rather than waiting for a count or a threshold.
DEFAULT_RECYCLE_AFTER_FILES = 20


class HeavyGate:
    """Admission control for the heavy tail. A counting semaphore with a size predicate.

    Deliberately NOT a smaller pool. Reducing `n_workers` to what a heavy file can afford would give
    up parallelism on the 97% of files that do not need it; and a second pool would pay a second set
    of REPL processes. The gate leaves one pool at full width and bounds only how many of its workers
    can be inside a heavy elaboration simultaneously.
    """

    def __init__(self, slots: int, heavy_bytes: int = HEAVY_SOURCE_BYTES):
        self.heavy_bytes = heavy_bytes
        self.slots = max(1, slots)
        self._sem = threading.BoundedSemaphore(self.slots)
        self.n_admitted = 0
        self.max_waited_s = 0.0

    def is_heavy(self, source_bytes: int) -> bool:
        return source_bytes >= self.heavy_bytes

    def acquire(self, source_bytes: int) -> bool:
        """Returns True if a slot was taken and must be released."""
        if not self.is_heavy(source_bytes):
            return False
        t0 = time.perf_counter()
        self._sem.acquire()
        waited = time.perf_counter() - t0
        self.n_admitted += 1
        self.max_waited_s = max(self.max_waited_s, waited)
        return True

    def release(self, held: bool) -> None:
        if held:
            self._sem.release()

    def as_dict(self) -> dict[str, Any]:
        return {"heavy_bytes": self.heavy_bytes, "slots": self.slots,
                "n_admitted": self.n_admitted, "max_waited_s": round(self.max_waited_s, 1)}


def heavy_slots_for(workers: int) -> int:
    """How many heavy files may elaborate at once. Half the pool, at least two.

    Bounded by the two measurements that exist. 16 concurrent heavy elaborations reached 71 GB of 94
    and pushed every one of them past its budget, so the cap is real. Half of 16 is 8, which at the
    measured ~2.3 GB peak each is ~18 GB and leaves the light workers room on a 94 GB host.

    Half rather than a third, and the reason is a measurement too: the heavy tail is ~4% of files but
    roughly 30% of total elaboration time (339 files at ~20 s against 7,830 at ~2 s), so a third of the
    pool makes the gate the binding constraint on the whole run rather than a safety limit on its
    worst case.
    """
    return max(2, workers // 2)


def schedule_files(files: Sequence[Path], *, heavy_bytes: int = HEAVY_SOURCE_BYTES) -> list[Path]:
    """Order the work: heavy files INTERLEAVED through the light bulk, largest first within each.

    WHY NOT SIMPLY DESCENDING BY SIZE
    ─────────────────────────────────
    That was the first attempt, on the usual longest-job-first reasoning, and it is wrong as soon as
    there is an admission gate: descending order puts all 339 heavy files at the FRONT, so the gate
    admits 8 and the other 8 workers block on a queue that contains nothing else. Measured on node1:
    57 files in 13 minutes, CPU pressure at zero, and 91 GB of 94 in use — because a blocked worker
    still holds every environment it has already elaborated.

    Interleaving puts one heavy file every ~23 light ones, which is the corpus's own ratio. The gate
    then almost never binds, every worker always has light work available, and the largest files still
    start early enough that none of them is left stranded at the end.

    Deterministic: sorted by (-size, path) within each class and merged by a fixed stride, so two hosts
    schedule identically. Nothing downstream depends on order — `summarise()` keys by module — but a
    reproducible schedule makes a partial run's contents reproducible too.
    """
    sized = [(p.stat().st_size, str(p), p) for p in files]
    heavy = [t[2] for t in sorted((t for t in sized if t[0] >= heavy_bytes),
                                  key=lambda t: (-t[0], t[1]))]
    light = [t[2] for t in sorted((t for t in sized if t[0] < heavy_bytes),
                                  key=lambda t: (-t[0], t[1]))]
    if not heavy:
        return light
    if not light:
        return heavy
    stride = max(1, len(light) // len(heavy))
    out: list[Path] = []
    hi = 0
    for i, p in enumerate(light):
        if hi < len(heavy) and i % stride == 0:
            out.append(heavy[hi])
            hi += 1
        out.append(p)
    out.extend(heavy[hi:])
    return out


# ══ the population ═══════════════════════════════════════════════════════════════════════════════
def corpus_files(mathlib_root: str | Path, *, subdir: str = CORPUS_SUBDIR) -> list[Path]:
    """The corpus, in a deterministic order. Sorted, so two hosts enumerate the same list."""
    root = Path(mathlib_root) / subdir
    if not root.is_dir():
        raise FileNotFoundError(
            f"{root} is not a directory. `mathlib_root` must be the mathlib PACKAGE root (the "
            f"directory containing {subdir}/), not the {subdir}/ subtree itself."
        )
    return sorted(root.rglob("*.lean"))


# ══ one file ═════════════════════════════════════════════════════════════════════════════════════
def file_record(ex: FileExtract, *, source: str, rel_path: str, elapsed_s: float,
                keep_decls: bool = True) -> dict[str, Any]:
    """One JSONL line: the counts S2 measures, plus the declarations S3/S4/S6 consume.

    Spans are stored as OFFSETS, not as text. `TacticSpan.src_slice` and `.tactic_src` together are
    roughly twice the proof source, and every byte of them is recoverable from the file — whose
    sha256 is recorded here, so a consumer that re-slices is provably reading the same bytes. The
    corpus artifact is ~180k proofs; carrying redundant text would triple it for nothing.
    """
    rec: dict[str, Any] = {
        "module": ex.module,
        "file": rel_path,
        "source_bytes": len(source.encode("utf-8")),
        "source_sha256": ids.sha256_str(source),
        "ok": ex.ok,
        "elapsed_s": round(elapsed_s, 3),
        "n_infotree_roots": ex.n_infotree_roots,
        "n_tactics": ex.n_tactics,
        "n_decl_roots": ex.n_decl_roots,
        "n_theorem_headers": ex.n_theorem_headers,
        "n_header_regex": len(HEADER_REGEX.findall(source)),
        "n_header_regex_uncommented": len(HEADER_REGEX.findall(strip_lean_comments(source))),
        "n_unjoined": ex.n_unjoined,
        "n_unjoined_theorem": ex.n_unjoined_theorem,
        "n_unjoined_private": ex.n_unjoined_private,
        "n_example": ex.n_example,
        "n_wrapped_decls": ex.n_wrapped_decls,
        "n_no_declid": ex.n_no_declid,
        "n_unmatched_elaborator": ex.n_unmatched_elaborator,
        "n_elaborator_decls": ex.n_elaborator_decls,
        "keyword_counts": dict(sorted(ex.keyword_counts.items())),
        "span_stats": ex.span_stats.as_dict(),
        "problems": ex.problems[:20],
        "n_decls": len(ex.decls),
        "n_theorems": len(ex.theorems),
        "n_parsed_pairs": len(ex.parsed_pairs),
    }
    if keep_decls:
        rec["decls"] = [_decl_record(d) for d in ex.decls]
    else:
        # Names are the one thing `summarise` cannot recompute from counts, and
        # `corpus.distinct_names_v2` is a required measurement. Keep them even in counts-only mode.
        rec["names"] = [d.full_name for d in ex.decls]
    return rec


def _decl_record(d: Any) -> dict[str, Any]:
    rec = d.to_json()
    rec["spans"] = [{
        "char_start": s.char_start, "char_end": s.char_end,
        "start": list(s.start), "end": list(s.end),
        "depth": s.depth, "kind": s.kind,
        "used_constants": list(s.used_constants),
        "reindented": s.reindented,
    } for s in d.spans]
    return rec


def extract_one(session: Any, path: Path, mathlib_root: Path, *,
                file_timeout_s: int | None = None,
                dump_timeout_s: int = DEFAULT_DUMP_TIMEOUT_S,
                keep_decls: bool = True,
                gate: HeavyGate | None = None) -> tuple[ReplResult, dict[str, Any] | None]:
    """Elaborate one file and reduce its reply to a record. Runs INSIDE a pool worker.

    Returns `(reply, record)`. The reply is handed back so `ReplPool` can classify a timeout or a
    crash as infrastructure rather than as a fact about mathlib; `record` is `None` exactly when
    there is no usable reply, so the caller never has to guess.

    `strict_spans=False` on purpose. `SpanError` is the right response for a *fixture* — encoding a
    misaligned span as an expectation is worse than having no fixture — but here the corpus-wide
    mismatch count is itself the measurement (`span_stats.n_mismatched`, aggregated), and raising
    would replace a number with a missing file.
    """
    t0 = time.perf_counter()
    source = path.read_text(encoding="utf-8")
    module = module_name_of(path, mathlib_root)
    try:
        rel = str(path.resolve().relative_to(Path(mathlib_root).resolve()))
    except ValueError:
        rel = str(path)
    n_bytes = len(source.encode("utf-8"))
    timeout = file_timeout_s if file_timeout_s is not None else file_timeout_for(n_bytes)

    # The heavy gate wraps the elaboration ONLY. The decl dump and the pure extraction that follow
    # cost milliseconds, and holding a slot across them would throttle the tail for no memory saving.
    held = gate.acquire(n_bytes) if gate is not None else False
    try:
        reply = session.run_file(path, all_tactics=True, infotree="full", timeout_s=timeout)
    finally:
        if gate is not None:
            gate.release(held)
    if not reply.ok:
        return reply, None
    if reply.env is None:
        # A file with no commands (mathlib has a couple of import-only roots) elaborates fine and
        # establishes nothing. Not an error, and not a declaration either.
        ex = FileExtract(path=path, module=module)
        ex.problems.append("reply carried no env id; no commands in this file")
        return reply, file_record(ex, source=source, rel_path=rel,
                                  elapsed_s=time.perf_counter() - t0, keep_decls=keep_decls)

    mods, dump_problems = dump_module_decls(session, reply.env, timeout_s=dump_timeout_s)
    ex = extract_from_reply(reply, source, path, module, module_decls=mods, strict_spans=False)
    # PREPENDED, not appended. A failing decl dump makes every root unjoined, so it also generates up
    # to 40 "no elaborator record" lines — and `file_record` keeps only the first 20 problems, which
    # meant the one line explaining the whole file was the one that got truncated away. That is how a
    # module reporting 131 headers and 0 declarations looked like an unexplained mystery for a while.
    ex.problems[:0] = dump_problems
    # mathlib elaborates clean, so an error HERE is ours — a stale olean, a wrong LEAN_PATH — and
    # `ok=False` is what makes it countable instead of merely logged.
    for m in reply.errors[:5]:
        ex.problems.append(f"lean error at {m.get('pos')}: {str(m.get('data'))[:200]}")
    ex.ok = not reply.errors and not dump_problems
    return reply, file_record(ex, source=source, rel_path=rel,
                              elapsed_s=time.perf_counter() - t0, keep_decls=keep_decls)


# ══ the run ══════════════════════════════════════════════════════════════════════════════════════
@dataclass
class RunStats:
    """What the RUN did, as opposed to what the corpus contains (that is `summarise`)."""

    n_requested: int = 0
    n_skipped_resume: int = 0
    n_attempted: int = 0
    n_records: int = 0
    n_failed: int = 0
    failures: list[dict[str, str]] = field(default_factory=list)
    wall_s: float = 0.0
    pool: dict[str, Any] = field(default_factory=dict)
    warmup: dict[str, float] = field(default_factory=dict)
    heavy_gate: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {"n_requested": self.n_requested, "n_skipped_resume": self.n_skipped_resume,
                "n_attempted": self.n_attempted, "n_records": self.n_records,
                "n_failed": self.n_failed, "failures": self.failures[:40],
                "wall_s": round(self.wall_s, 1), "pool": self.pool, "warmup": self.warmup,
                "heavy_gate": self.heavy_gate,
                "files_per_s": round(self.n_records / self.wall_s, 3) if self.wall_s else 0.0}


def modules_already_done(records_path: Path) -> set[str]:
    """Module names already present in `records.jsonl` — the resume set.

    A truncated final line (a kill mid-write) is DROPPED rather than parsed: that module is simply
    re-extracted. Silently accepting a half-written record would put a truncated declaration list
    into a corpus that later stages treat as complete.
    """
    done: set[str] = set()
    if not records_path.is_file():
        return done
    with records_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict) and rec.get("module"):
                done.add(str(rec["module"]))
    return done


class _RecordWriter:
    """Append-only JSONL, one line per file, flushed and fsync-free but line-atomic under a lock.

    A single lock rather than per-shard files: at ~1 kB-1 MB per line and a few files per second, the
    write is nowhere near the bottleneck, and one file is one thing to resume from.
    """

    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._fh = path.open("a", encoding="utf-8")
        self._lock = threading.Lock()
        self.n_written = 0

    def write(self, rec: dict[str, Any]) -> None:
        line = json.dumps(rec, ensure_ascii=False, sort_keys=True)
        with self._lock:
            self._fh.write(line + "\n")
            self._fh.flush()
            self.n_written += 1

    def close(self) -> None:
        try:
            os.fsync(self._fh.fileno())
        except OSError:
            pass
        self._fh.close()


def extract_corpus(paths: LeanPaths, out_dir: str | Path, *,
                   files: Sequence[Path] | None = None,
                   workers: int = 8,
                   limit: int = 0,
                   resume: bool = True,
                   keep_decls: bool = True,
                   heavy_slots: int = 0,
                   heavy_bytes: int = HEAVY_SOURCE_BYTES,
                   recycle_after_files: int = DEFAULT_RECYCLE_AFTER_FILES,
                   pool_factory: Callable[[PoolConfig], Any] | None = None,
                   progress_every: int = 50,
                   on_progress: Callable[[str], None] | None = None) -> RunStats:
    """Run the whole corpus through a `ReplPool`, appending one JSONL record per file.

    `pool_factory` is injected so the ordering, resume and accounting logic can be tested against a
    mock pool in the `unit` tier. Everything that needs real Lean is inside `extract_one`.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    records_path = out / "records.jsonl"
    mathlib_root = Path(paths.mathlib_root) if paths.mathlib_root else Path(".")

    all_files = list(files) if files is not None else corpus_files(mathlib_root)
    stats = RunStats(n_requested=len(all_files))

    done = modules_already_done(records_path) if resume else set()
    todo = [p for p in all_files if module_name_of(p, mathlib_root) not in done]
    stats.n_skipped_resume = len(all_files) - len(todo)
    if limit:
        todo = todo[:limit]
    stats.n_attempted = len(todo)
    if not todo:
        log.info("nothing to do: %d file(s) already recorded", stats.n_skipped_resume)
        return stats

    todo = schedule_files(todo, heavy_bytes=heavy_bytes)

    gate = HeavyGate(heavy_slots or heavy_slots_for(workers), heavy_bytes)
    cfg = PoolConfig(n_workers=workers, warm="none",
                     cmd_timeout_s=file_timeout_for(heavy_bytes),
                     recycle_after_jobs=recycle_after_files,
                     # A session KEEPS every environment it elaborates, so memory grows with files
                     # served, not with the current file. 3 GB of private state is ~3 light files or
                     # one heavy one; recycling is nearly free here because `warm="none"` means a
                     # fresh worker costs a process start rather than an `import Mathlib`.
                     recycle_after_rss_gb=3.0)
    writer = _RecordWriter(records_path)
    emit = on_progress or (lambda msg: log.info("%s", msg))

    def make_job(p: Path) -> Job:
        # The per-job timeout is derived from THIS file's size, not from the pool default: the cost is
        # superlinear in source size and one budget cannot fit both ends of the distribution.
        size = p.stat().st_size
        budget = file_timeout_for(size)
        heavy = gate.is_heavy(size)

        def work(session: Any, timeout_s: int) -> tuple[ReplResult, Any]:
            out = extract_one(session, p, mathlib_root, file_timeout_s=timeout_s,
                              keep_decls=keep_decls, gate=gate)
            if heavy:
                # RETIRE the session after a heavy file. It now holds a 2-3 GB environment it will
                # never use again, and the pool's Pss check only runs when the worker takes its NEXT
                # job — so without this a worker can sit on a heavy environment indefinitely, which is
                # how 16 workers reached 91 GB of 94 with the pool almost entirely blocked.
                #
                # `retire()`, not `close()`: the pool caps FAILURE restarts per worker, and a session
                # freed on purpose must not spend that budget. `close()` here cost 7,674 of 8,100 files
                # in the first full run, all reported as "worker N unavailable".
                session.retire()
            return out
        return Job(key=module_name_of(p, mathlib_root), work=work, timeout_s=budget)

    jobs = [make_job(p) for p in todo]
    n_heavy = sum(1 for p in todo if gate.is_heavy(p.stat().st_size))
    emit(f"{n_heavy}/{len(todo)} file(s) are heavy (>= {heavy_bytes} B); at most {gate.slots} of "
         f"them elaborate at once, out of {workers} workers")
    pool = (pool_factory(cfg) if pool_factory is not None else ReplPool(cfg, paths))
    t0 = time.perf_counter()
    try:
        with pool:
            if hasattr(pool, "warmup"):
                stats.warmup = pool.warmup()
            for res in pool.map(jobs):
                _absorb(res, stats, writer, emit, progress_every, t0, len(jobs))
            stats.pool = pool.stats.as_dict() if hasattr(pool, "stats") else {}
        orphans = pool.orphan_pids() if hasattr(pool, "orphan_pids") else []
        if orphans:
            # A leaked `repl` holds ~1.5 GB of Pss. Reported rather than tolerated: 8,169 files is
            # exactly the scale at which a per-file leak exhausts the host.
            stats.failures.append({"module": "-", "error": f"orphan repl pids after close: {orphans}"})
    finally:
        writer.close()
    stats.wall_s = time.perf_counter() - t0
    stats.n_records = writer.n_written
    stats.heavy_gate = gate.as_dict()
    return stats


def _absorb(res: JobResult, stats: RunStats, writer: _RecordWriter,
            emit: Callable[[str], None], progress_every: int, t0: float, n_jobs: int) -> None:
    if res.ok and isinstance(res.value, dict):
        writer.write(res.value)
    else:
        stats.n_failed += 1
        # `outcome` distinguishes a timeout from a crash from a Lean-level error. That distinction is
        # the whole reason `JobResult` keeps them apart, and a corpus report that says "142 files
        # failed" without saying how is not evidence of anything.
        stats.failures.append({"module": res.key, "outcome": res.outcome.value,
                               "error": (res.error or "no record produced")[:300]})
        emit(f"FAILED {res.key}: {res.outcome.value} — {(res.error or 'no record')[:160]}")
    n = writer.n_written + stats.n_failed
    if progress_every and n % progress_every == 0:
        el = time.perf_counter() - t0
        rate = n / el if el else 0.0
        eta = (n_jobs - n) / rate if rate else 0.0
        emit(f"{n}/{n_jobs} files · {rate:.2f} files/s · {el / 60:.1f} min elapsed · "
             f"ETA {eta / 60:.1f} min · {stats.n_failed} failed")


# ══ the aggregate ════════════════════════════════════════════════════════════════════════════════
@dataclass
class CorpusSummary:
    """The corpus-wide figures. A PURE function of `records.jsonl`, so it is re-derivable.

    Separating this from the run is what makes the measurement auditable: anyone with the records
    file can recompute every number in the S2 report without a Lean toolchain, and
    `tools/scoreboard.py` never has to trust a counter that a 1-hour run incremented.
    """

    n_files: int = 0
    n_files_ok: int = 0
    n_files_with_problems: int = 0
    n_files_dump_failed: int = 0
    source_bytes: int = 0
    theorem_headers_seen: int = 0
    #: the same files read by §3.2's regex baseline. The GAP against the parser count is
    #: the measurement; neither reading is authoritative on its own.
    regex_headers: int = 0
    #: the same baseline with comments removed. The difference between the two is the
    #: baseline's own false-positive rate, measured rather than asserted.
    regex_headers_uncommented: int = 0
    files_parser_below_regex: int = 0
    files_parser_above_regex: int = 0
    parsed_blocks: int = 0
    declarations: int = 0
    theorems_joined: int = 0
    distinct_full_names: int = 0
    distinct_simple_names: int = 0
    duplicate_full_names: int = 0
    n_unjoined: int = 0
    n_unjoined_theorem: int = 0
    n_unjoined_private: int = 0
    n_example: int = 0
    n_wrapped_decls: int = 0
    n_no_declid: int = 0
    n_unmatched_elaborator: int = 0
    n_tactic_spans: int = 0
    n_span_mismatched: int = 0
    n_span_no_oracle: int = 0
    n_span_printer_failed: int = 0
    n_theorems_with_tactic_proof: int = 0
    n_isthm_disagrees: int = 0
    #: `private` declarations recovered by `privateToUserName?`. Valid TARGETs, never
    #: premises: no other module can cite them (§7 must exclude them from `BASE`).
    n_private_decls: int = 0
    keyword_counts: dict[str, int] = field(default_factory=dict)
    span_kinds_top: dict[str, int] = field(default_factory=dict)
    worst_problems: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["headers_parsed_frac"] = (round(self.parsed_blocks / self.theorem_headers_seen, 6)
                                    if self.theorem_headers_seen else 0.0)
        return d


def iter_records(records_path: str | Path) -> Iterator[dict[str, Any]]:
    """Stream `records.jsonl`. Never loads the corpus into memory."""
    p = Path(records_path)
    with p.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                yield json.loads(line)
            except ValueError:
                continue


def summarise(records: str | Path | Iterable[dict[str, Any]]) -> CorpusSummary:
    """Aggregate the records. Deduplicates by module, keeping the LAST record for each.

    Dedup matters and is not defensive coding: a resumed run that was killed between the write and
    the next start can legitimately produce a second record for the same module, and counting a
    module twice would inflate every figure in the S2 report. Last-wins because the later record was
    produced by the later code.
    """
    it = (iter_records(records) if isinstance(records, (str, Path)) else records)
    by_module: dict[str, dict[str, Any]] = {}
    for rec in it:
        mod = str(rec.get("module") or "")
        if mod:
            by_module[mod] = rec

    s = CorpusSummary()
    full_names: dict[str, int] = {}
    simple_names: set[str] = set()
    span_kinds: dict[str, int] = {}
    for mod in sorted(by_module):
        rec = by_module[mod]
        s.n_files += 1
        s.n_files_ok += int(bool(rec.get("ok")))
        problems = rec.get("problems") or []
        s.n_files_with_problems += int(bool(problems))
        if any("decl dump" in str(p) for p in problems):
            s.n_files_dump_failed += 1
        for p in problems:
            if len(s.worst_problems) < 40:
                s.worst_problems.append(f"{mod}: {str(p)[:200]}")
        s.source_bytes += int(rec.get("source_bytes") or 0)
        parser_hdrs = int(rec.get("n_theorem_headers") or 0)
        regex_hdrs = int(rec.get("n_header_regex") or 0)
        s.theorem_headers_seen += parser_hdrs
        s.regex_headers += regex_hdrs
        s.regex_headers_uncommented += int(rec.get("n_header_regex_uncommented") or 0)
        s.files_parser_below_regex += int(parser_hdrs < regex_hdrs)
        s.files_parser_above_regex += int(parser_hdrs > regex_hdrs)
        s.parsed_blocks += int(rec.get("n_parsed_pairs") or 0)
        s.declarations += int(rec.get("n_decls") or 0)
        s.theorems_joined += int(rec.get("n_theorems") or 0)
        s.n_unjoined += int(rec.get("n_unjoined") or 0)
        s.n_unjoined_theorem += int(rec.get("n_unjoined_theorem") or 0)
        s.n_unjoined_private += int(rec.get("n_unjoined_private") or 0)
        s.n_example += int(rec.get("n_example") or 0)
        s.n_wrapped_decls += int(rec.get("n_wrapped_decls") or 0)
        s.n_no_declid += int(rec.get("n_no_declid") or 0)
        s.n_unmatched_elaborator += int(rec.get("n_unmatched_elaborator") or 0)
        for k, v in (rec.get("keyword_counts") or {}).items():
            s.keyword_counts[k] = s.keyword_counts.get(k, 0) + int(v)
        st = rec.get("span_stats") or {}
        s.n_tactic_spans += int(st.get("n_spans") or 0)
        s.n_span_mismatched += int(st.get("n_mismatched") or 0)
        s.n_span_no_oracle += int(st.get("n_no_oracle") or 0)
        s.n_span_printer_failed += int(st.get("n_printer_failed") or 0)
        for k, v in (st.get("kinds") or {}).items():
            span_kinds[k] = span_kinds.get(k, 0) + int(v)
        for d in (rec.get("decls") or []):
            name = str(d.get("full_name") or "")
            if name:
                full_names[name] = full_names.get(name, 0) + 1
                simple_names.add(name.rsplit(".", 1)[-1])
            if d.get("has_tactic_proof") and d.get("keyword") in ("theorem", "lemma"):
                s.n_theorems_with_tactic_proof += 1
            if bool(d.get("is_thm")) != (d.get("keyword") in ("theorem", "lemma")):
                s.n_isthm_disagrees += 1
            s.n_private_decls += int(bool(d.get("is_private")))
        for name in (rec.get("names") or []):
            full_names[str(name)] = full_names.get(str(name), 0) + 1
            simple_names.add(str(name).rsplit(".", 1)[-1])

    s.distinct_full_names = len(full_names)
    s.distinct_simple_names = len(simple_names)
    # A full name declared in two modules is a real anomaly — the premise universe is keyed by full
    # name, so a collision means two different statements answer to one key in BASE.
    s.duplicate_full_names = sum(1 for v in full_names.values() if v > 1)
    s.keyword_counts = dict(sorted(s.keyword_counts.items(), key=lambda kv: (-kv[1], kv[0])))
    s.span_kinds_top = dict(sorted(span_kinds.items(), key=lambda kv: (-kv[1], kv[0]))[:25])
    return s


# ══ the four gate measurements ═══════════════════════════════════════════════════════════════════
def measurements(summary: CorpusSummary, thresholds: dict[str, Any] | None = None,
                 *, source: str = "corpus-wide REPL extraction") -> list[dict[str, Any]]:
    """The `measurements` records `tools/scoreboard.py emit --measurements` consumes.

    The two thresholds are FLOORS from §3.2, and the verdict is computed here rather than eyeballed:
    a REPL extractor that parses fewer blocks than the inherited regex has regressed, whatever else
    improved.
    """
    th = thresholds or {}
    blocks_min = th.get("parsed_blocks_min")
    headers_min = th.get("theorem_headers_min")

    def rec(key: str, measured: Any, target: Any = "—", tol: Any = "—",
            src: str = "", verdict: str | None = None) -> dict[str, Any]:
        out: dict[str, Any] = {"key": key, "measured": measured, "target": target, "tol": tol,
                               "source": src or source}
        if verdict is not None:
            out["verdict"] = verdict
        else:
            out["verdict"] = "pass"
        return out

    def floor(key: str, measured: int, target: Any, src: str) -> dict[str, Any]:
        if target is None:
            return rec(key, measured, src=src)
        return rec(key, measured, target, ">=", src,
                   "pass" if measured >= float(target) else "fail")

    ms = [
        floor("corpus.theorem_headers_seen", summary.theorem_headers_seen, headers_min,
              f"{summary.n_files} files, parser roots with keyword theorem|lemma (pre-join)"),
        rec("corpus.regex_headers_uncommented", summary.regex_headers_uncommented, "—", "reference",
            "the same baseline with Lean's NESTING block comments removed. The gap against the raw "
            f"figure ({summary.regex_headers - summary.regex_headers_uncommented}) is the baseline's "
            "own false-positive rate: docstrings carrying example code, and commented-out regions"),
        rec("corpus.regex_headers_baseline", summary.regex_headers, 183683, "reference",
            "§3.2's own regex, recomputed over the same files — the INDEPENDENT reading whose gap "
            f"against the parser count exposed `... in` wrappers (parser below regex on "
            f"{summary.files_parser_below_regex} file(s), above on "
            f"{summary.files_parser_above_regex})"),
        floor("corpus.parsed_blocks_v2", summary.parsed_blocks, blocks_min,
              "theorem|lemma with BOTH statement and proof recovered — §3.2's floor is the regex "
              "baseline, not a target"),
        rec("corpus.declarations_v2", summary.declarations, 221262, "report-only",
            "all kinds, joined to an elaborator record; §3.2 [m] v1 = 221,262"),
        rec("corpus.distinct_names_v2", summary.distinct_full_names, 186442, "report-only",
            "distinct full names; §3.2 [m] v1 = 186,442 / 165,940 simple "
            f"(v2 simple: {summary.distinct_simple_names})"),
        rec("corpus.files_extracted", summary.n_files, 8169, ">=" if summary.n_files >= 8169 else "—",
            "Mathlib/**/*.lean under the frozen checkout",
            "pass" if summary.n_files >= 8169 else "fail"),
        rec("corpus.span_mismatches", summary.n_span_mismatched, 0, "<=",
            f"leading token vs the REPL's own text, over the "
            f"{summary.n_tactic_spans - summary.n_span_no_oracle} of {summary.n_tactic_spans} spans "
            f"the oracle applies to ({summary.n_span_printer_failed} `<failed to pretty print>`, "
            f"{summary.n_span_no_oracle - summary.n_span_printer_failed} with no leading token on "
            "either side)",
            "pass" if summary.n_span_mismatched == 0 else "fail"),
        rec("corpus.unjoined_theorem_headers", summary.n_unjoined_theorem, "—", "—",
            "theorem|lemma headers the parser saw but the elaborator did not name "
            f"({summary.n_files_dump_failed} file(s) had a failing decl dump)"),
    ]
    return ms
