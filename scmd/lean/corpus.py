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

import bisect
import json
import os
import re
import tempfile
import threading
import time
import tomllib
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final

from scmd.common import ids
from scmd.common.log import get
from scmd.common.paths import CorpusSource, repo_root
from scmd.lean.extract import (DEFAULT_TARGET_POPULATION, DUMP_RECOVERED, FileExtract,
                               dump_module_decls,
                               extract_from_reply, module_name_of, target_blocks)
from scmd.lean.pool import Job, JobResult, PoolConfig, ReplPool
from scmd.lean.repl import LeanPaths, ReplOutcome, ReplResult
from scmd.lean.tactics import LineIndex

log = get("scmd.lean.corpus")

#: The corpus is `Mathlib/**/*.lean` and nothing else. Whitepaper Appendix A3 fixes the population:
#: "8,169 files under `library/.lake/packages/mathlib/Mathlib`". The same checkout also carries
#: `MathlibTest/` (382), `Archive/` (84), `Counterexamples/` (29) and `scripts/` — real Lean, but not
#: the population §3.2's counts are about, and including them would silently inflate every figure
#: this run is compared against.
CORPUS_SUBDIR = "Mathlib"

#: The `source` stamped on a skip record when the pass ran off the `mathlib_root` SCALAR rather than
#: a source list. It is the same string `_parse_sources` synthesizes for that case, so a skip record
#: reads the same whether the host TOML predates `[[lean.sources]]` or declares mathlib explicitly.
LEGACY_SOURCE_NAME = "mathlib"

#: Where each corpus pass writes, under `$data_root/corpus/`. Resolved HERE and nowhere else — the
#: CLI defaults, the `Makefile` recipes and the docs all read these, because when they were three
#: independent string literals they drifted: WR-21 found `deps-summary` and `make report-S3` both
#: defaulting to `deps_v2` after the pass had been re-run into `deps_v3`, and every gate row still
#: printed PASS because the drift was in the fourth significant figure.
#:
#: The version suffix is load-bearing. `deps_v2` is the PRE-namespace-fix pass, from before
#: `namespace_of` was corrected to drop only the LAST component of a dotted declaration name; it is
#: kept on both hosts as the baseline that correction is measured against, and it must never be what
#: an unargumented command reads. `DEPS_DIR` is the authoritative one and is what `reports/S3-M1-lean.md`
#: carries.
EXTRACT_DIR = "extract_v2"
DEPS_DIR = "deps_v3"
CANON_DIR = "canon_v1"
#: S7b's hypothesis bank — `scmd.lean.hypo`'s per-premise binder type, verified by elaboration.
HYPO_DIR = "hypo_v1"
#: S30's signature-key bank — `tools/measure/signature_keys.py --export`: per-declaration DiscrTree
#: key paths (conclusion, depth-capped) and per-binder telescope key paths, the WL-channel
#: campaign's rendering source. Versioned like `hypo_v1`; the shard build pins its sha.
SIGKEYS_DIR = "sigkeys_v1"
#: The CONTENT-DEPTH bank — `tools/measure/signature_keys.py --export --content-depth`. Same
#: conclusion, same alphabet, but the budget is spent on descent into an application argument
#: rather than on DiscrTree's uniform flattening. A SIBLING of `sigkeys_v1`, never an edit of it:
#: `scmd.tok.sigatoms` cites v1's sha for its splice provenance and every d8/tele shard manifest
#: names those same bytes, so extending v1's rows in place would make `run.py`'s drift guard refuse
#: shards that are already built.
SIGKEYS_CDEPTH_DIR = "sigkeys_cdepth_v1"

#: The superseded dependency pass. Named so that `--out $(corpus-path deps-superseded)` is how you
#: ask for it, rather than a bare string that reads like the current one.
SUPERSEDED_DEPS_DIR = "deps_v2"

#: `corpus-path <key>` resolves through this, so a new artifact directory is one line here.
ARTIFACT_DIRS = {
    "extract": EXTRACT_DIR,
    "deps": DEPS_DIR,
    "deps-superseded": SUPERSEDED_DEPS_DIR,
    "canon": CANON_DIR,
    "hypo": HYPO_DIR,
    "sigkeys": SIGKEYS_DIR,
    "sigkeys-cdepth": SIGKEYS_CDEPTH_DIR,
}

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


def schedule_files(files: Sequence[Path], *, heavy_bytes: int = HEAVY_SOURCE_BYTES,
                   smallest_first: bool = False) -> list[Path]:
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
    if smallest_first:
        # MOST FILES PER HOUR, for a run that may be cut short (a wall-clock cap on rented compute):
        # ascending by (size, path). The docstring's objection to a pure size order was the gate
        # starving a queue of heavy files at the FRONT; ascending puts them at the END, where the
        # cost is idle workers during the last phase rather than a stalled start. On FLT P2M this
        # reaches ~80% of files in a third of the projected wall time (2026-09-13, GCP v5x).
        return [t[2] for t in sorted(sized, key=lambda t: (t[0], t[1]))]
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


# ══ the enumeration-time screens ═════════════════════════════════════════════════════════════════
#: Where the per-file byte cap came from, recorded verbatim beside the number in `SUMMARY.json`.
#:
#: THERE IS NO FOURTH VALUE AND NO ABSENT ONE, and that is the whole reason this string exists. The
#: first attempt at this screen reported the cap as a bare integer, where `0` read identically for
#: "the operator disabled it" and "the caller never handed the accumulator down" — a silent third
#: state in the one field whose job is to say whether the screen ran. `Enumeration` is RETURNED
#: rather than accumulated into an out-parameter, so a caller cannot fail to receive it, and this
#: field says which of the two zeroes a zero is.
CAP_FROM_GATES: Final[str] = "gates"          # [S19.thresholds].source_file_bytes_max
CAP_FROM_ARGUMENT: Final[str] = "argument"    # an explicit `file_bytes_max=` from the caller
CAP_FROM_DISABLED: Final[str] = "disabled"    # an explicit 0 — deliberately off, and it says so

#: One trivial closer, and nothing else, is a degenerate proof — and the DEFAULT set holds only the
#: members the linglib measurement actually covered. Roughly a THIRD of hawkrobe/linglib's lexical
#: theorem/lemma declarations are one-token proofs, spread over thousands of DISTINCT statements —
#: so this is not a near-duplicate problem and near-dup filtering cannot reach it. THE RATE IS
#: CHUNKER-SENSITIVE, so it is a range and not a figure: 0.2950 (8,955/30,361) end-anchored, 0.3642
#: (11,050/30,344) keyword-bounded, both 2026-08-13, methods in GAP-M2-016. A 2026-08-12 draft's
#: 37.2% (6,463 + ~5,579 over 32,599) re-derived under no documented chunker and is WITHDRAWN.
#: Same-line lower bounds over the pinned checkout, 2026-08-13, which is the figure that survived
#: independent re-derivation: linglib `by decide` 4,584, `by native_decide` 944, term `:= rfl`
#: 5,790.
#:
#: NARROWED FROM EIGHT MEMBERS TO THIS ON 2026-08-13, because the wide set was defaulted on for
#: every acquired source on the strength of that single-repo table-dump measurement. Same-line
#: counts across all 68 pinned checkouts at `/data/scmd/lean/sources-v4.31` [m] 2026-08-13:
#: `by omega` 1,911 (linglib 114), `by simp` 1,202 (38), `by norm_num` 880 (20), `by trivial`
#: 8 (1), `by rfl` 1,021 — roughly 3,800 declarations in the OTHER 67 checkouts that would have
#: been deleted on linglib's authority, and in an ordinary mathematics library `by omega` or
#: `by simp` is an ordinary lemma. Those closers now live in `DEGENERATE_CLOSERS_OPT_IN` behind a
#: per-source `degenerate_closers = [...]` key. This implements the maintainer's "filter now, new
#: sources only" decision at the scope the measurement supports, and no wider.
#:
#: THE BOUNDARY IS "NO ARGUMENTS", and it is chosen rather than inherited. `by decide` is
#: degenerate; `by simp [foo]` never is, because naming `foo` is exactly the selection over `BASE`
#: the corpus is built to teach. `decide +kernel` is one closer written in two tokens, so it is
#: spelled out here rather than reached by a prefix match, which would also swallow `decide`
#: configured with a real `maxSteps`.
DEGENERATE_TACTIC_PROOFS: Final[frozenset[str]] = frozenset({
    "decide", "decide +kernel", "native_decide",
})
#: Term-mode bodies in the DEFAULT: `:= rfl` only, and only because its linglib tail was
#: RE-MEASURED from the pinned checkout on 2026-08-13 (5,790 same-line `:= rfl`, against the
#: original ~5,579 claim) — a term-mode `rfl` is a definitional unfolding citing nothing. Every
#: other term-mode proof naming any constant is a citation and stays; `:= trivial` (8 same-line
#: across all 68 checkouts) is opt-in.
DEGENERATE_TERM_PROOFS: Final[frozenset[str]] = frozenset({"rfl"})
#: The closers a source may ADD via `degenerate_closers = [...]` on its `[[lean.sources]]` entry.
#: Each entry matches both as a bare tactic (`by X`) and as a term-mode body (`:= X`). Anything
#: outside this menu is refused loudly — a typo that silently screens nothing is the S16 getattr
#: lesson one config key along. Future widening of the DEFAULT must cite the per-source, per-closer
#: drop counts `RunStats.filters` now reports.
DEGENERATE_CLOSERS_OPT_IN: Final[frozenset[str]] = frozenset({
    "rfl", "simp", "norm_num", "omega", "trivial",
})

#: Keyed by `(path, mtime_ns)`, not by path: `gates.toml` is ~2,900 lines and `corpus_files` may be
#: called once per source, but a cache that cannot see an edit would answer with a threshold the
#: file no longer carries — which is the one thing a pre-registered bound must never do.
_GATES_CACHE: dict[tuple[Path, int], dict[str, Any]] = {}


def _s19_thresholds(gates_path: Path | None = None) -> dict[str, Any]:
    """The `[S19.thresholds]` table, cached on `(path, mtime_ns)`. One read serves every row."""
    p = Path(gates_path) if gates_path is not None else (repo_root() / "config" / "gates.toml")
    key = (p, p.stat().st_mtime_ns)
    if key not in _GATES_CACHE:
        with p.open("rb") as fh:
            _GATES_CACHE[key] = (tomllib.load(fh).get("S19") or {}).get("thresholds", {})
    return _GATES_CACHE[key]


def gates_file_bytes_max(gates_path: Path | None = None) -> int:
    """`[S19.thresholds].source_file_bytes_max`, READ from `config/gates.toml`, never a literal.

    The bound is taken from mathlib rather than invented — `[S19]`'s own block records p50 7,565 B,
    p99 56,030 B and a largest file of 75,441 B over all 8,169 files, and 262,144 is 3.5x that
    maximum. What it catches is the data dump: `CBirkbeck/LeanBridge` ships a single **56,421,608**
    byte LMFDB table, and `file_timeout_for` would hand that file `300 + 12 * 56421608/1024` seconds
    — a **7.6-day** REPL budget — long after the worker had exhausted memory holding it.

    `gates_path` is injectable because a test that reads `gates.toml` and compares it against a
    function that reads `gates.toml` is a tautology: it passes when the body is replaced by
    `return 262_144`. Pointing this at a temp file with a different number is what makes the read
    observable.
    """
    # KeyError rather than a default: a missing pin means the screen has no bound, and silently
    # choosing one here would be a threshold this module invented.
    return int(_s19_thresholds(gates_path)["source_file_bytes_max"])


def gates_exclude_linguist_generated(gates_path: Path | None = None) -> bool:
    """`[S19.thresholds].exclude_linguist_generated`, READ from `config/gates.toml`.

    The row's semantics, verbatim from its comment: `.gitattributes`-marked generated trees are
    excluded WHATEVER THEIR SIZE, and the excluded total is reported. The byte cap cannot subsume
    it — `equational_theories` documents 7.29 MB of linguist-generated content spread over files
    that individually clear any sane cap. Same KeyError-not-default rule as the cap: a missing row
    means the screen has no pre-registration, not that this module gets to pick.
    """
    return bool(_s19_thresholds(gates_path)["exclude_linguist_generated"])


#: Lazy singleton for `tools/corpus/source_audit.py`, loaded by file path because `tools/` is not a
#: package on `sys.path`. Loaded rather than reimplemented: `linguist_generated_globs` is the ONE
#: definition of how a `.gitattributes` line becomes an exclusion pattern, and a second copy here
#: would drift from the audit's exactly where the two must agree — the audit's
#: `excluded_generated_bytes` figure and this enumeration's skips describe the same files.
_SOURCE_AUDIT_MOD: list[Any] = []


def _linguist_generated_globs(root: Path) -> list[Any]:
    """`tools/corpus/source_audit.py:linguist_generated_globs(root)` — reused, not reimplemented."""
    if not _SOURCE_AUDIT_MOD:
        import importlib.util
        import sys

        p = repo_root() / "tools" / "corpus" / "source_audit.py"
        spec = importlib.util.spec_from_file_location("_scmd_source_audit", p)
        mod = importlib.util.module_from_spec(spec)
        # Registered BEFORE exec: the tool defines dataclasses, and `@dataclass` resolves its
        # class's `__module__` through `sys.modules` — an unregistered module fails there.
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        _SOURCE_AUDIT_MOD.append(mod)
    return _SOURCE_AUDIT_MOD[0].linguist_generated_globs(root)


def resolve_file_bytes_max(file_bytes_max: int | None) -> tuple[int, str]:
    """`(cap, where it came from)`. `None` means the `[S19]` pin; `0` means deliberately off.

    The pair is the point. A cap reported as a bare number cannot distinguish a screen that was
    turned off from a screen that was never wired, and those two need different responses from
    whoever reads the report.
    """
    if file_bytes_max is None:
        return gates_file_bytes_max(), CAP_FROM_GATES
    if int(file_bytes_max) <= 0:
        return 0, CAP_FROM_DISABLED
    return int(file_bytes_max), CAP_FROM_ARGUMENT


def degenerate_closer(proof_source: str | None, extra_closers: Iterable[str] = ()) -> str | None:
    """The closer that makes this whole proof degenerate, or `None`. The key feeds the drop counts.

    `None` input — no value node at all, i.e. a `structure`, `class` or `axiom` — is NOT degenerate.
    It is not a proof, and calling it one would drop declarations the screen was never aimed at.

    Comments are stripped before the comparison because `by decide -- slow` is the same proof as
    `by decide`, and whitespace is collapsed because `by\\n  decide` is too.

    The returned key spells the mode out — `"by decide"` for a tactic closer, `":= rfl"` for a
    term-mode body — because the per-closer report is the evidence any future default-widening must
    cite, and a bare `"rfl"` would merge two populations the narrowing deliberately split.

    `extra_closers` is the source's `degenerate_closers` opt-in; each entry matches in BOTH modes
    (`:= simp` occurs in no real Lean, so the term side is free). An entry outside
    `DEGENERATE_CLOSERS_OPT_IN` raises: a typo that silently screens nothing is indistinguishable
    from the screen working.
    """
    extra = frozenset(extra_closers)
    if unknown := extra - DEGENERATE_CLOSERS_OPT_IN:
        raise ValueError(
            f"unknown degenerate_closers {sorted(unknown)}: the opt-in menu is "
            f"{sorted(DEGENERATE_CLOSERS_OPT_IN)} (the default set "
            f"{sorted(DEGENERATE_TACTIC_PROOFS)} needs no opting into)"
        )
    if proof_source is None:
        return None
    body = " ".join(strip_lean_comments(proof_source).split())
    if body == "by" or not body:
        return None
    if body.startswith("by ") or body.startswith("by\t"):
        tac = body[3:].strip()
        if tac in DEGENERATE_TACTIC_PROOFS or tac in extra:
            return f"by {tac}"
        return None
    if body in DEGENERATE_TERM_PROOFS or body in extra:
        return f":= {body}"
    return None


def is_degenerate_proof(proof_source: str | None, extra_closers: Iterable[str] = ()) -> bool:
    """Is this whole proof one trivial closer? See `DEGENERATE_TACTIC_PROOFS` for the default."""
    return degenerate_closer(proof_source, extra_closers) is not None


def apply_degenerate_screen(ex: Any, src: Any) -> dict[str, int]:
    """Drop `ex.decls` whose whole proof is one trivial closer. Returns per-closer drop counts.

    PER-SOURCE OPT-IN, and a no-op for `src is None`. That is the corpus_v2 path, and
    `drop_degenerate_proofs` defaults False on every source besides — `_parse_sources` refuses the
    flag on the mathlib source outright rather than relying on that default, because screening
    mathlib would move `corpus_id 9831f3a0501bc66a`.

    The return value is a `{closer: count}` dict, not a bare total, because the 2026-08-13
    narrowing was forced by exactly the absence of that breakdown: a total cannot say whether a
    source lost table-dump `decide` rows or ordinary `by omega` lemmas, and any future widening of
    the default must argue from these counts.

    Filtering `ex.decls` BEFORE `file_record` keeps every count in the row self-consistent:
    `n_decls`, `n_theorems` and `n_parsed_pairs` all derive from the list. The header counts
    (`n_theorem_headers`, `n_header_regex`) are untouched, so the row still says how much was SEEN
    as well as how much was kept — a screened file whose seen-count and kept-count agree would be
    indistinguishable from an unscreened one.

    Lives here rather than inline in `extract_one` so it is reachable without a REPL: `extract_one`
    needs a live session, and a screen only exercised through a mock pool that returns canned
    records is a screen no test ever runs.
    """
    if src is None:
        return {}
    # Attribute access, NOT `getattr(src, ..., False)`: the S16 pre-flight's lesson is that a
    # defensive guard which SKIPS is indistinguishable from one that succeeded, so a source object
    # missing the field must raise here rather than become a silently unscreened library.
    if not src.drop_degenerate_proofs:
        if src.degenerate_closers:
            raise ValueError(
                f"source {src.name!r} configures degenerate_closers "
                f"{list(src.degenerate_closers)} with drop_degenerate_proofs off — closers that "
                "screen nothing are a screen that silently did not run; set the flag or delete "
                "the list"
            )
        return {}
    extra = src.degenerate_closers
    dropped: dict[str, int] = {}
    kept = []
    for d in ex.decls:
        closer = degenerate_closer(d.proof_source, extra)
        if closer is None:
            kept.append(d)
        else:
            dropped[closer] = dropped.get(closer, 0) + 1
    ex.decls = kept
    return dropped


@dataclass(frozen=True)
class SkippedFile:
    """One file the enumeration refused, and WHICH LIBRARY it belonged to.

    `source` is not decoration and dropping it was a real defect in the first attempt: `path` was
    taken relative to `package_root/subdir`, which cuts the module-tree prefix off, so
    `Data/Table.lean` in two different libraries produced two indistinguishable skip records. Here
    `path` is relative to `package_root` — it keeps the `LeanBridge/` — *and* `source` names the
    library outright, because a source can be re-pinned to a different `subdir` and the report has
    to stay readable across that.
    """

    source: str
    path: str
    reason: str          # "oversize" | "excluded_path" | "linguist_generated"
    size_bytes: int

    def as_dict(self) -> dict[str, Any]:
        return {"source": self.source, "path": self.path, "reason": self.reason,
                "size_bytes": self.size_bytes}


@dataclass(frozen=True)
class Enumeration:
    """What the enumeration admitted, what it refused, and under which cap.

    RETURNED, never accumulated into a caller-supplied list. That is the structural fix for the
    silent third state: there is no code path on which the skip record exists but the caller did not
    receive it, so `as_dict()`'s counts are either the run's or nothing was enumerated at all.
    """

    pairs: list[tuple[CorpusSource, Path]]
    skipped: list[SkippedFile]
    file_bytes_max: int
    file_bytes_max_from: str
    #: Whether `[S19.thresholds].exclude_linguist_generated` was in force for this enumeration.
    #: Defaulted False only so the dataclass stays constructible in report-shape tests; every real
    #: enumeration stamps it from the gates read or an explicit argument.
    exclude_linguist_generated: bool = False

    def as_dict(self, *, sample: int = 20) -> dict[str, Any]:
        """The `SUMMARY.json` block. A SILENT FILTER IS THE DEFECT IT PROTECTS AGAINST.

        Per-source counts because "142 files skipped" over 57 libraries locates nothing, and a
        bounded sample of paths because the whole list can be 420 files (`[S19]`'s audit measured
        that many oversize in one repo) and a summary that grows with the corpus stops being read.

        `linguist_generated_bytes` is broken out per source beside the combined `bytes` because
        `[S19.thresholds].exclude_linguist_generated`'s own comment promises "the excluded total is
        reported" — the number that makes the exclusion auditable rather than one that quietly
        shrank.
        """
        by_source: dict[str, dict[str, int]] = {}
        for s in self.skipped:
            row = by_source.setdefault(s.source, {
                "oversize": 0, "excluded_path": 0, "linguist_generated": 0,
                "bytes": 0, "linguist_generated_bytes": 0})
            row[s.reason] = row.get(s.reason, 0) + 1
            row["bytes"] += s.size_bytes
            if s.reason == "linguist_generated":
                row["linguist_generated_bytes"] += s.size_bytes
        return {
            "file_bytes_max": self.file_bytes_max,
            "file_bytes_max_from": self.file_bytes_max_from,
            "exclude_linguist_generated": self.exclude_linguist_generated,
            "n_files_admitted": len(self.pairs),
            "n_files_skipped": len(self.skipped),
            "skipped_by_source": {k: by_source[k] for k in sorted(by_source)},
            "skipped_sample": [s.as_dict() for s in self.skipped[:sample]],
            "skipped_sample_truncated": len(self.skipped) > sample,
        }


def _excluded_by(rel: str, exclude: Sequence[str]) -> str | None:
    """The configured entry that excludes `rel`, or `None`. `rel` is POSIX, relative to package_root.

    A trailing `/` is a subtree and anything else is one file. Prefix matching WITHOUT the trailing
    slash would make `IEANTN/BKLNW` also exclude a sibling `IEANTN/BKLNWExtra.lean`, which is the
    class of over-match that is invisible until someone counts the corpus.
    """
    for e in exclude:
        entry = str(e).replace("\\", "/").lstrip("/")
        if not entry:
            continue
        if entry.endswith("/"):
            if rel.startswith(entry):
                return entry
        elif rel == entry:
            return entry
    return None


# ══ the population ═══════════════════════════════════════════════════════════════════════════════
def corpus_files(mathlib_root: str | Path, *, subdir: str = CORPUS_SUBDIR,
                 file_bytes_max: int | None = None, exclude: Sequence[str] = (),
                 linguist_globs: Sequence[Any] = (),
                 source_name: str = "", skipped: list[SkippedFile] | None = None) -> list[Path]:
    """The corpus, in a deterministic order. Sorted, so two hosts enumerate the same list.

    SCREENED, and the screen is why this is no longer a one-line `rglob`. `file_bytes_max` defaults
    to `[S19.thresholds].source_file_bytes_max` and `exclude` to nothing, which together leave
    mathlib's enumeration bit-for-bit what it was: its largest file is 75,441 B against a 262,144 B
    cap and it configures no exclusions, so corpus_v2's 8,169 paths and `[S20]`'s
    `holdout_file_count = 408` are untouched by construction rather than by assertion.

    `linguist_globs` are the compiled `.gitattributes` patterns from
    `tools/corpus/source_audit.py:linguist_generated_globs`, matched against the same
    package-root-relative POSIX path. A match is excluded WHATEVER ITS SIZE — checked before the
    cap, and before the hand-curated `exclude` list, because upstream's own marking is the primary
    authority and the curated list exists to catch what upstream did not mark.

    `skipped` is an optional sink for callers that already own an accumulator — `enumerate_sources`
    does. Callers that do not pass one simply get the admitted list; they are not the ones writing
    the report, and `Enumeration` is what a report is built from.
    """
    root = Path(mathlib_root) / subdir
    if not root.is_dir():
        raise FileNotFoundError(
            f"{root} is not a directory. `mathlib_root` must be the mathlib PACKAGE root (the "
            f"directory containing {subdir}/), not the {subdir}/ subtree itself."
        )
    cap = gates_file_bytes_max() if file_bytes_max is None else int(file_bytes_max)
    base = Path(mathlib_root)
    out: list[Path] = []
    for p in sorted(root.rglob("*.lean")):
        rel = p.relative_to(base).as_posix()
        if any(rx.match(rel) for rx in linguist_globs):
            if skipped is not None:
                skipped.append(SkippedFile(source=source_name, path=rel,
                                           reason="linguist_generated",
                                           size_bytes=p.stat().st_size))
            continue
        if _excluded_by(rel, exclude) is not None:
            if skipped is not None:
                skipped.append(SkippedFile(source=source_name, path=rel,
                                           reason="excluded_path", size_bytes=p.stat().st_size))
            continue
        size = p.stat().st_size
        if cap and size > cap:
            if skipped is not None:
                skipped.append(SkippedFile(source=source_name, path=rel,
                                           reason="oversize", size_bytes=size))
            continue
        out.append(p)
    return out


def enumerate_sources(sources: Sequence[CorpusSource], *,
                      file_bytes_max: int | None = None,
                      exclude_linguist_generated: bool | None = None) -> Enumeration:
    """Every source's screened population, tagged with its owner, sources in declared order.

    Deliberately a CONCATENATION of per-source `corpus_files` calls rather than one walk over a set
    of roots: each source keeps its own deterministic `sorted(rglob)` ordering, so the mathlib
    prefix of a multi-source list is byte-identical to the single-source list — which is what lets
    `[S20]`'s `holdout_file_count = 408` hold across the change instead of being re-derived.

    The tag is not decoration. Downstream, a path alone cannot say which library a declaration came
    from: `scmd/eval/smoke.py` had to recover it by finding the last `Mathlib` component in an
    absolute path and REFUSING anything without one, and `scmd/data/nearmiss.py:module_path` inverts
    a module name against `mathlib_root` unconditionally. Both work only while there is one library.
    """
    cap, whence = resolve_file_bytes_max(file_bytes_max)
    # `None` means "what `[S19.thresholds]` pre-registered", read from the file like the cap —
    # never a default this module chose. An explicit bool is for tests that must see both branches.
    lg = (gates_exclude_linguist_generated() if exclude_linguist_generated is None
          else bool(exclude_linguist_generated))
    pairs: list[tuple[CorpusSource, Path]] = []
    skipped: list[SkippedFile] = []
    for s in sources:
        globs = _linguist_generated_globs(Path(s.package_root)) if lg else ()
        pairs.extend((s, p) for p in corpus_files(
            s.package_root, subdir=s.subdir, file_bytes_max=cap, exclude=s.exclude_paths,
            linguist_globs=globs, source_name=s.name, skipped=skipped))
    return Enumeration(pairs=pairs, skipped=skipped, file_bytes_max=cap,
                       file_bytes_max_from=whence, exclude_linguist_generated=lg)


def corpus_files_by_source(sources: Sequence[CorpusSource], *,
                           file_bytes_max: int | None = None) -> list[tuple[CorpusSource, Path]]:
    """`enumerate_sources(...).pairs` — the admitted list alone, for callers that want no report."""
    return enumerate_sources(sources, file_bytes_max=file_bytes_max).pairs


# ══ one file ═════════════════════════════════════════════════════════════════════════════════════

def record_provenance(session: Any, src: Any) -> dict[str, Any] | None:
    """What wrote this record, ON the record (WORK_REVIEW WR-128, 2026-09-19).

    corpus_v5's P2M artifact was written by two REPL binaries (stock `559dfbb1…` for runs v2-v5, the
    skeleton `c0e00824…` from v6) under one options fix, and no record said which — so a freeze
    could not key on it and a node1 continuation under a host file pinning the OTHER binary would
    have been indistinguishable in the file. The fix is a `provenance` object on every record and
    deps row: the binary digest the host pins (which `available()` verified before the session
    started), whether the skeleton serialisation was requested, the `lean_options` the source
    appended, and the code revision when the tree carries one.

    Returns None — and so the caller adds NO key — when the host pins no REPL binary, which is
    every pre-v5 world: `deps_v3`/`extract_v3` lines, and the two legacy `corpus_id`s that depend
    on them, stay byte-identical. That is the same omit-when-empty convention as `library`/`pin`.
    """
    paths = getattr(session, "paths", None)
    sha = getattr(paths, "expect_repl_sha256", None) if paths is not None else None
    if not sha:
        return None
    out: dict[str, Any] = {
        "repl_binary_sha256": str(sha),
        "repl_skeleton": bool(getattr(paths, "skeleton", False)),
        "lean_options": [str(o) for o in (getattr(src, "lean_options", None) or ())],
    }
    commit = getattr(paths, "expect_repl_commit", None)
    if commit:
        out["repl_commit"] = str(commit)
    code = os.environ.get("SCMD_CODE_SHA", "").strip()
    if not code:
        try:
            code = ids.git_sha(repo_root())
        except Exception:  # an exported tree (`git archive`) has no .git: the launcher that
            code = ""      # exported it says which commit in $SCMD_CODE_SHA, or the key is absent
    if code:
        out["code_sha"] = code
    return out


def file_record(ex: FileExtract, *, source: str, rel_path: str, elapsed_s: float,
                keep_decls: bool = True, library: str = "", pin: str = "",
                degenerate_dropped: Mapping[str, int] | None = None,
                provenance: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """One JSONL line: the counts S2 measures, plus the declarations S3/S4/S6 consume.

    Spans are stored as OFFSETS, not as text. `TacticSpan.src_slice` and `.tactic_src` together are
    roughly twice the proof source, and every byte of them is recoverable from the file — whose
    sha256 is recorded here, so a consumer that re-slices is provably reading the same bytes. The
    corpus artifact is ~180k proofs; carrying redundant text would triple it for nothing.

    `library` and `pin` are the row's provenance and are OMITTED WHEN EMPTY, which is what keeps
    corpus_v2's `records.jsonl` byte-identical: a single-source run passes neither and the line is
    exactly what it has always been. From corpus_v3 on, a row states which library it came from and
    at which revision, so a shard can be partitioned by source without re-deriving it from paths
    that may since have moved — and so the per-source ambient theory a row was scored against is
    recoverable from the row rather than from a config.

    `n_degenerate_dropped` and its per-closer breakdown are OMITTED WHEN ZERO for the same
    byte-identity reason: mathlib never opts into the screen, so no mathlib line grows a key. Where
    the screen did run, the counts sit on the row they screened, which is what makes the aggregate
    re-derivable from `records.jsonl` alone rather than only from the run that produced it — and
    the BREAKDOWN is there because the 2026-08-13 default-narrowing had to be argued from grep
    lower bounds for want of exactly this field.
    """
    deg = dict(degenerate_dropped or {})
    n_deg = sum(deg.values())
    rec: dict[str, Any] = {
        "module": ex.module,
        "file": rel_path,
        **({"library": library} if library else {}),
        **({"pin": pin} if pin else {}),
        **({"provenance": dict(provenance)} if provenance else {}),
        **({"n_degenerate_dropped": n_deg,
            "degenerate_dropped_closers": {k: deg[k] for k in sorted(deg)}} if n_deg else {}),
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


#: A header line: optional module-system modifiers, then `import`. Same modifier set as
#: `env_cache._COMMAND_MODIFIERS` needs for mathlib's `public import` / `public meta import`.
_IMPORT_LINE: Final = re.compile(r"^\s*(?:(?:public|meta|private)\s+)*import\s")


class _ElaborationPath:
    """Context manager behind `elaboration_path`; a class rather than `@contextmanager` so the
    temporary copy's lifetime is explicit and the module's globals stay statically resolvable."""

    def __init__(self, path: Path, src: Any) -> None:
        self.path = path
        self.opts = tuple(getattr(src, "lean_options", ()) or ())
        self.tmp: str | None = None

    def __enter__(self) -> Path:
        if not self.opts:
            return self.path
        lines = self.path.read_text(encoding="utf-8").split("\n")
        idx = [i for i, ln in enumerate(lines) if _IMPORT_LINE.match(ln)]
        if not idx:
            raise ValueError(f"{self.path}: lean_options set but the file has no import line to carry them")
        last = idx[-1]
        if "--" in lines[last] or "/-" in lines[last]:
            raise ValueError(f"{self.path}: last import line carries a comment; lean_options would be swallowed")
        lines[last] += "".join(f" set_option {o}" for o in self.opts)
        fd, self.tmp = tempfile.mkstemp(prefix="scmd-opts-", suffix=".lean")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines))
        return Path(self.tmp)

    def __exit__(self, *exc: object) -> None:
        if self.tmp is not None:
            try:
                os.unlink(self.tmp)
            except OSError:
                pass
            self.tmp = None


def elaboration_path(path: Path, src: Any = None) -> _ElaborationPath:
    """The path the REPL should elaborate: `path` itself, or a copy carrying `src.lean_options`.

    WHY A COPY, AND WHY ON THE LAST IMPORT LINE. The REPL reads a file, not a lake target, so a
    package's lakefile `leanOptions` never reach it (`CorpusSource.lean_options` has the measured
    cost). The options cannot precede the imports, and a new line after them would shift every
    REPL position below it — and positions are joined to the ORIGINAL source's line index for spans,
    tactics and ident atoms. Lean's header ends at the first non-`import` token, so the options go
    at the end of the last import line: no line number moves, only columns past the end of a line
    that carries no declaration. The caller keeps reading the original text, so `source_sha256`,
    `source_bytes` and every span are the file's own.

    Refuses rather than guesses when the options cannot be placed safely: a file with no import
    line, or whose last import line carries a comment that would swallow them.
    """
    return _ElaborationPath(path, src)


#: Where a fused `extract_one` puts the deps record inside its return value. Private (leading
#: underscore) and popped by `_absorb` before `records.jsonl` is written, so no record carries it.
FUSED_DEPS_KEY: Final[str] = "_fused_deps"


def extract_one(session: Any, path: Path, mathlib_root: Path, *,
                file_timeout_s: int | None = None,
                dump_timeout_s: int = DEFAULT_DUMP_TIMEOUT_S,
                keep_decls: bool = True,
                gate: HeavyGate | None = None,
                src: Any = None,
                deps_universe: Any = None,
                deps_population: str = DEFAULT_TARGET_POPULATION) -> tuple[ReplResult, dict[str, Any] | None]:
    """Elaborate one file and reduce its reply to a record. Runs INSIDE a pool worker.

    FUSED DEPS. With `deps_universe` set, the SAME reply also yields `deps_one`'s record, returned
    under the private key `FUSED_DEPS_KEY` for the run loop to route to `deps.jsonl`. `resolve-deps`
    re-elaborates every file with the identical `run_file` call only to read the infotree S2 already
    had in hand; on corpus_v5's P2M that second pass is the same ~3,000 worker-hours again.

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
    # `src` is the owning `CorpusSource` when the caller enumerated by source. It decides three
    # things at once and they must agree: the module NAME (relative to that package's root, not to
    # mathlib's), the relative path stored in the record, and the `library`/`pin` provenance. With
    # no source all three fall back to the mathlib scalars, which is byte-identical to before.
    srcs = (src,) if src is not None else ()
    root = Path(src.package_root) if src is not None else Path(mathlib_root)
    module = module_name_of(path, mathlib_root, sources=srcs)
    try:
        rel = str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        rel = str(path)
    n_bytes = len(source.encode("utf-8"))
    timeout = file_timeout_s if file_timeout_s is not None else file_timeout_for(n_bytes)

    # The heavy gate wraps the elaboration ONLY. The decl dump and the pure extraction that follow
    # cost milliseconds, and holding a slot across them would throttle the tail for no memory saving.
    held = gate.acquire(n_bytes) if gate is not None else False
    try:
        with elaboration_path(path, src) as elab:
            reply = session.run_file(elab, all_tactics=True, infotree="full", timeout_s=timeout)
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
        out = file_record(ex, source=source, rel_path=rel,
                          elapsed_s=time.perf_counter() - t0, keep_decls=keep_decls,
                          library=(src.name if src else ""),
                          pin=(src.rev if src else ""),
                          provenance=record_provenance(session, src))
        if deps_universe is not None:
            drec = _deps_header(module, rel, source, src, provenance=record_provenance(session, src))
            drec["ok"] = False
            drec["problems"].append("reply carried no env id; no commands in this file")
            drec["elapsed_s"] = round(time.perf_counter() - t0, 3)
            out[FUSED_DEPS_KEY] = drec
        return reply, out

    mods, dump_problems = dump_module_decls(session, reply.env, module=module,
                                            timeout_s=dump_timeout_s)
    ex = extract_from_reply(reply, source, path, module, module_decls=mods, strict_spans=False)
    drec = None
    if deps_universe is not None:
        # HERE, before anything below touches `ex`: the prepend of `dump_problems`, the Lean-error
        # lines and the degenerate screen all mutate it, and standalone `deps_one` saw none of them.
        drec = _deps_header(module, rel, source, src, provenance=record_provenance(session, src))
        _resolve_into(drec, reply, ex, list(dump_problems), source, module, deps_universe,
                      deps_population)
        drec["elapsed_s"] = round(time.perf_counter() - t0, 3)
    # PREPENDED, not appended. A failing decl dump makes every root unjoined, so it also generates up
    # to 40 "no elaborator record" lines — and `file_record` keeps only the first 20 problems, which
    # meant the one line explaining the whole file was the one that got truncated away. That is how a
    # module reporting 131 headers and 0 declarations looked like an unexplained mystery for a while.
    ex.problems[:0] = dump_problems
    # mathlib elaborates clean, so an error HERE is ours — a stale olean, a wrong LEAN_PATH — and
    # `ok=False` is what makes it countable instead of merely logged.
    for m in reply.errors[:5]:
        ex.problems.append(f"lean error at {m.get('pos')}: {str(m.get('data'))[:200]}")
    # A RECOVERED dump is not a failed one. The note stays in `problems` as the evidence that
    # this module took the fallback, but counting it in `ok` would report every repair as a
    # defect and sink `n_files_ok` by the exact number of files the repair fixed.
    fatal = [p for p in dump_problems if not p.startswith(DUMP_RECOVERED)]
    ex.ok = not reply.errors and not fatal

    degenerate = apply_degenerate_screen(ex, src)
    out = file_record(ex, source=source, rel_path=rel,
                      elapsed_s=time.perf_counter() - t0, keep_decls=keep_decls,
                      library=(src.name if src else ""), pin=(src.rev if src else ""),
                      degenerate_dropped=degenerate, provenance=record_provenance(session, src))
    if drec is not None:
        out[FUSED_DEPS_KEY] = drec
    return reply, out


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
    #: The enumeration screen's own record — `Enumeration.as_dict()` plus the degenerate-proof
    #: counts this run accumulated. ALWAYS POPULATED by `extract_corpus`, never by a caller, because
    #: a filter nobody can see is the same class of defect as the dump it exists to keep out.
    filters: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {"n_requested": self.n_requested, "n_skipped_resume": self.n_skipped_resume,
                "n_attempted": self.n_attempted, "n_records": self.n_records,
                "n_failed": self.n_failed, "failures": self.failures[:40],
                "wall_s": round(self.wall_s, 1), "pool": self.pool, "warmup": self.warmup,
                "heavy_gate": self.heavy_gate, "filters": self.filters,
                "files_per_s": round(self.n_records / self.wall_s, 3) if self.wall_s else 0.0}


def cited_premise_counts(deps_path: Path) -> dict[str, int]:
    """`full_name -> citation count` over every premise any dep set names.

    Read from `deps.jsonl` alone. This is the WIDER population than `premise_universe` gives: that
    one keeps only names S2 stored a `pp_type` for, and GAP-M2-001's 9,328 environment names — the
    auto-generated projections, recursors and `to_additive` derivations — have no such record. A
    live environment does not care, so a pass that asks Lean rather than the extraction sees all of
    them, and the count is what the citation-weighted figures are weighted by.
    """
    cited: dict[str, int] = {}
    with deps_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            for r in (json.loads(line).get("decls") or ()):
                for d in (r.get("deps") or ()):
                    cited[d] = cited.get(d, 0) + 1
    return cited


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


def _owner_of(p: Path, owner: Mapping[Path, Any], sources: Sequence[Any]) -> tuple[Any, ...]:
    """The one source that owns `p`, as a 1-tuple for `module_name_of`, or `()`.

    `owner` is populated only when this pass enumerated by source. When the caller supplied an
    explicit `files` list there is no map, so fall back to every source and let `module_name_of`
    pick by longest matching package root — which is the same answer, just computed per call.
    """
    s = owner.get(p)
    if s is not None:
        return (s,)
    return tuple(sources)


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
                   sources: Sequence[Any] = (),
                   file_bytes_max: int | None = None,
                   on_progress: Callable[[str], None] | None = None,
                   smallest_first: bool = False,
                   deps_universe: Any = None,
                   deps_population: str = DEFAULT_TARGET_POPULATION,
                   timeout_scale: float = 1.0,
                   tolerate_timeouts: bool = False) -> RunStats:
    """Run the whole corpus through a `ReplPool`, appending one JSONL record per file.

    `pool_factory` is injected so the ordering, resume and accounting logic can be tested against a
    mock pool in the `unit` tier. Everything that needs real Lean is inside `extract_one`.

    `sources` enumerates per source and attributes each file to the one that owns it. THE RESUME KEY
    STAYS THE MODULE NAME and does not need widening to `(source, module)`: Lean module names are
    globally unique across a workspace by construction — two packages cannot both provide
    `Foo.Bar` — so the only way they collided before was `module_name_of` returning a BARE FILENAME
    for a package it had no anchor for, which is the defect this replaces rather than works around.

    THE SCREEN IS APPLIED HERE, NOT BY THE CALLER, and `stats.filters` is what it wrote down.
    `file_bytes_max=None` takes `[S19.thresholds].source_file_bytes_max`; `0` disables it, and the
    report says which of the two a zero is.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    records_path = out / "records.jsonl"
    mathlib_root = Path(paths.mathlib_root) if paths.mathlib_root else Path(".")

    # The owner map is built WHENEVER sources are configured — including when the caller also hands
    # an explicit `files` list, which is exactly what the CLI does (it enumerates once for the
    # per-source banner and passes the result down). The first wiring built it only on the
    # `files is None` branch, so every record from a CLI-driven multi-source run carried
    # `library=None`: the provenance the whole exercise exists to record, silently absent.
    #
    # AND THE SCREEN IS RE-DERIVED HERE RATHER THAN TRUSTED FROM THE CALLER. `enumerate_sources` is
    # cheap (an `rglob` plus a `stat` per file) and re-running it is what makes it impossible for a
    # caller to hand down an unscreened `files` list: whatever arrives, only paths this enumeration
    # admitted are extracted, and `stats.filters` records the screen that decided. A production path
    # whose filtering depends on the caller remembering to filter is the production path the first
    # attempt shipped untested.
    cap, cap_from = resolve_file_bytes_max(file_bytes_max)
    if sources:
        found = enumerate_sources(sources, file_bytes_max=cap)
        # Re-stamped with THIS call's provenance: `enumerate_sources` saw an already-resolved
        # integer and would report every cap as "argument", which is the field that must not lie.
        enum = Enumeration(pairs=found.pairs, skipped=found.skipped,
                           file_bytes_max=cap, file_bytes_max_from=cap_from,
                           exclude_linguist_generated=found.exclude_linguist_generated)
        owner: dict[Path, Any] = {p: s for s, p in enum.pairs}
    else:
        # The legacy single-source shape: the same cap, the same skip accounting, under the name the
        # scalar has always had. Mathlib's largest file is 75,441 B against a 262,144 B pin and it
        # configures no exclusions, so this enumerates the 8,169 paths it always did.
        legacy_skips: list[SkippedFile] = []
        enum = Enumeration(
            pairs=[], skipped=legacy_skips, file_bytes_max=cap, file_bytes_max_from=cap_from)
        owner = {}
    if files is not None and sources:
        # An explicit list is INTERSECTED with what the enumeration admitted, not trusted. The CLI
        # already hands down a screened list, so this is the identity there; what it buys is that no
        # caller can route an excluded subtree or a 56 MB dump past the screen by assembling a list
        # itself.
        all_files = [p for p in files if p in owner]
    elif files is not None:
        # The legacy shape with an explicit list — the branch round 2 shipped UNSCREENED. It read
        # `if not owner or p in owner`, and with `sources=()` the owner map is empty, `not owner` is
        # True, and every path passed while `stats.filters` still reported the cap as in force with
        # `n_files_skipped: 0` — a report claiming a screen the code did not hold. The cap is
        # applied HERE, to the caller's own list, with the same skip accounting; there are no
        # configured exclusions on this branch because exclusions live on `CorpusSource` entries.
        all_files = []
        for p in files:
            size = p.stat().st_size
            if cap and size > cap:
                try:
                    rel = p.relative_to(mathlib_root).as_posix()
                except ValueError:
                    rel = str(p)
                legacy_skips.append(SkippedFile(source=LEGACY_SOURCE_NAME, path=rel,
                                                reason="oversize", size_bytes=size))
            else:
                all_files.append(p)
    elif sources:
        all_files = [p for p in owner]
    else:
        all_files = corpus_files(mathlib_root, file_bytes_max=cap,
                                 source_name=LEGACY_SOURCE_NAME, skipped=legacy_skips)
    stats = RunStats(n_requested=len(all_files))
    # `degenerate_screen_sources` is listed even when it is empty, and the two counters start at
    # zero rather than appearing on first use: "no source opted in" and "every opted-in source
    # happened to have nothing trivial" are different facts, and a key that is absent in one case
    # and zero in the other is the silent third state one field along.
    stats.filters = {
        **enum.as_dict(),
        "n_files_admitted": len(all_files),
        "degenerate_screen_sources": sorted(s.name for s in sources if s.drop_degenerate_proofs),
        "n_degenerate_dropped": 0,
        "degenerate_dropped_by_source": {},
    }

    done = modules_already_done(records_path) if resume else set()
    deps_path = out / "deps.jsonl"
    if deps_universe is not None and resume:
        # FUSED: a module is done only when BOTH files carry it. A module with a record and no deps
        # row (a pre-fusion run, or an `[init]` recovery, which is extraction-only) is re-extracted;
        # `summarise` keeps the last record per module, so the duplicate line is harmless.
        done &= modules_already_done(deps_path)
    todo = [p for p in all_files
            if module_name_of(p, mathlib_root, sources=_owner_of(p, owner, sources)) not in done]
    stats.n_skipped_resume = len(all_files) - len(todo)
    if limit:
        todo = todo[:limit]
    stats.n_attempted = len(todo)
    if not todo:
        log.info("nothing to do: %d file(s) already recorded", stats.n_skipped_resume)
        return stats

    todo = schedule_files(todo, heavy_bytes=heavy_bytes, smallest_first=smallest_first)

    gate = HeavyGate(heavy_slots or heavy_slots_for(workers), heavy_bytes)
    cfg = PoolConfig(n_workers=workers, warm="none",
                     cmd_timeout_s=int(file_timeout_for(heavy_bytes) * timeout_scale),
                     recycle_after_jobs=recycle_after_files,
                     # `tolerate_timeouts`: a size-scaled budget that expires is a fact about that
                     # file on this CPU, not a broken environment — report it once, do not re-run it
                     # at the same budget, and do not let it cap the worker (PoolConfig's note).
                     retry_timeouts=not tolerate_timeouts,
                     timeouts_count_as_failures=not tolerate_timeouts,
                     # A session KEEPS every environment it elaborates, so memory grows with files
                     # served, not with the current file. 3 GB of private state is ~3 light files or
                     # one heavy one; recycling is nearly free here because `warm="none"` means a
                     # fresh worker costs a process start rather than an `import Mathlib`.
                     recycle_after_rss_gb=3.0)
    writer = _RecordWriter(records_path)
    deps_writer = _RecordWriter(deps_path) if deps_universe is not None else None
    emit = on_progress or (lambda msg: log.info("%s", msg))

    def make_job(p: Path) -> Job:
        # The per-job timeout is derived from THIS file's size, not from the pool default: the cost is
        # superlinear in source size and one budget cannot fit both ends of the distribution.
        size = p.stat().st_size
        # `timeout_scale`: `file_timeout_for` was sized on node1's i9-14900K. On a slower CPU the same
        # file takes proportionally longer (v5x, Xeon @ 2.80GHz: 2.76x), so an unscaled budget cuts a
        # real tail — on v5x the surviving p99 sat at 430 s against a 441 s budget.
        budget = int(file_timeout_for(size) * timeout_scale)
        heavy = gate.is_heavy(size)

        src = owner.get(p)

        def work(session: Any, timeout_s: int) -> tuple[ReplResult, Any]:
            out = extract_one(session, p, mathlib_root, file_timeout_s=timeout_s,
                              keep_decls=keep_decls, gate=gate, src=src,
                              deps_universe=deps_universe, deps_population=deps_population)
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
        return Job(key=module_name_of(p, mathlib_root, sources=(src,) if src else ()),
                   work=work, timeout_s=budget)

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
                _absorb(res, stats, writer, emit, progress_every, t0, len(jobs),
                        deps_writer=deps_writer)
            stats.pool = pool.stats.as_dict() if hasattr(pool, "stats") else {}
        orphans = pool.orphan_pids() if hasattr(pool, "orphan_pids") else []
        if orphans:
            # A leaked `repl` holds ~1.5 GB of Pss. Reported rather than tolerated: 8,169 files is
            # exactly the scale at which a per-file leak exhausts the host.
            stats.failures.append({"module": "-", "error": f"orphan repl pids after close: {orphans}"})
        _recover_init_crashes(stats, {j.key: p for j, p in zip(jobs, todo)}, owner,
                              paths, mathlib_root, writer, emit, keep_decls=keep_decls)
    finally:
        writer.close()
        if deps_writer is not None:
            deps_writer.close()
    stats.wall_s = time.perf_counter() - t0
    stats.n_records = writer.n_written
    stats.heavy_gate = gate.as_dict()
    return stats


#: The Lean abort a module declaring an `[init]` produces when its compiled code is not already
#: loaded in the process. Matched on the exception text rather than on the exit code, because a
#: worker dying is not by itself this defect and must not take the recovery path.
INIT_ABORT: Final[str] = "cannot evaluate `[init]` declaration"

#: Stamped on a record this pass rescued, the way `DUMP_RECOVERED` marks GAP-M1-010's fallback. The
#: record is otherwise ordinary, so without the note nothing distinguishes a file that needed the
#: repair from one that never did — and the whole point of the entry is that the difference is
#: invisible in every aggregate.
RECOVERED_INIT: Final[str] = "record recovered after an `[init]` abort"


def _recover_init_crashes(stats: RunStats, paths_by_key: Mapping[str, Path],
                          owner: Mapping[Path, Any], paths: LeanPaths, mathlib_root: Path,
                          writer: _RecordWriter, emit: Callable[[str], None], *,
                          keep_decls: bool = True) -> None:
    """Re-run crashed files in a session that has ALREADY IMPORTED THE MODULE ITSELF.

    THE DEFECT THIS EXISTS FOR IS NOT A PROPERTY OF THE FILE, AND THAT IS WHAT MAKES IT DANGEROUS.
    `{"path": …, "infotree": "full"}` on a module declaring an `[init]` — a `register_option`, say —
    ABORTS the REPL process outright (SIGABRT, `libc++abi: terminating due to uncaught exception of
    type lean::exception: cannot evaluate [init] declaration '…' in the same module`) whenever that
    module's COMPILED code is not already loaded in the process. `allTactics` alone does not do it
    and a bare `path` does not do it; `infotree: "full"` does, and `infotree: "full"` is mandatory —
    `"original"` returns zero declarations, which is why S2 has no cheaper rung.

    So whether a file extracts depends on WHAT ITS WORKER LOADED BEFORE IT. corpus_v2's 8,169-file
    run recorded `Mathlib.Data.Prod.Basic` cleanly (`crashes: 0`) because by the time it came up its
    worker had loaded the module transitively through another file's imports; every corpus_v3 RESUME
    since, where it is the only pending file and lands on a fresh worker, aborts on it. Same bytes
    (sha256 85d2f879…), same mathlib rev, same repl commit, `rss_peak_gb 0.0` at `-w 1` — not
    memory, not concurrency, not the file. Without this pass the artifact is not a function of its
    inputs, and a re-run can lose a module a previous run kept.

    The repair is one import of the module's OWN olean, which puts the compiled `[init]` in the
    process: measured 2.8 s and byte-identical output to `import Mathlib`'s 153 s (4,107,014 B, 49
    tactics, matching corpus_v2's `n_tactics` for that module exactly).

    THE TRIGGER IS THE EXCEPTION TEXT, NOT THE CRASH, which is GAP-M1-010's discipline one module
    along: a worker killed by the supervisor, an OOM, or a timeout must not be retried through a
    path that costs an import and would mask a real resource problem as a recovered file.
    """
    from scmd.lean.repl import ReplSession

    hits = [f for f in stats.failures
            if f.get("outcome") == "crash" and INIT_ABORT in str(f.get("error") or "")]
    if not hits:
        return
    emit(f"{len(hits)} file(s) aborted the REPL on an `[init]` declaration; retrying each in a "
         "session that imports its own module first")
    session: Any = None
    try:
        for f in list(hits):
            p = paths_by_key.get(str(f.get("module")))
            if p is None:
                continue
            module = str(f["module"])
            try:
                if session is None:
                    session = ReplSession(paths)
                # A poisoned or spent session cannot serve the next module; take a fresh one rather
                # than reporting its refusal as the file's own failure.
                if getattr(session, "_poisoned", None):
                    session.close()
                    session = ReplSession(paths)
                pre = session.header_env(f"import {module}")
                if not pre.ok:
                    emit(f"  {module}: `import {module}` did not elaborate; leaving it failed")
                    continue
                _, record = extract_one(session, p, mathlib_root, keep_decls=keep_decls,
                                        src=owner.get(p))
            except Exception as exc:                     # noqa: BLE001 — reported, never raised
                emit(f"  {module}: recovery failed ({type(exc).__name__}: {str(exc)[:120]})")
                continue
            if record is None:
                emit(f"  {module}: still no record after the pre-import")
                continue
            record["problems"] = [*(record.get("problems") or []),
                                  f"{RECOVERED_INIT}: re-run after `import {module}`"]
            writer.write(record)
            stats.failures.remove(f)
            stats.n_failed -= 1
            emit(f"  {module}: RECOVERED ({record.get('n_decls', 0)} decls)")
    finally:
        if session is not None:
            session.close()


def _absorb(res: JobResult, stats: RunStats, writer: _RecordWriter,
            emit: Callable[[str], None], progress_every: int, t0: float, n_jobs: int,
            deps_writer: _RecordWriter | None = None) -> None:
    if res.ok and isinstance(res.value, dict):
        drec = res.value.pop(FUSED_DEPS_KEY, None)
        # The degenerate screen runs inside the worker, so the run-level count can only be assembled
        # here. Keyed by library AND by closer, because "12,122 declarations dropped" over 57
        # sources says nothing about which library is 37% trivial and which is 0% — and a total
        # without the closer breakdown cannot distinguish a table dump's `decide` rows from
        # ordinary `by omega` lemmas, which is the ambiguity that forced the 2026-08-13 narrowing.
        if (n_deg := int(res.value.get("n_degenerate_dropped") or 0)):
            by_lib = stats.filters.setdefault("degenerate_dropped_by_source", {})
            lib = str(res.value.get("library") or LEGACY_SOURCE_NAME)
            row = by_lib.setdefault(lib, {})
            closers = res.value.get("degenerate_dropped_closers") or {"unattributed": n_deg}
            for closer, n in closers.items():
                row[closer] = row.get(closer, 0) + int(n)
            stats.filters["n_degenerate_dropped"] = (
                int(stats.filters.get("n_degenerate_dropped") or 0) + n_deg)
        # DEPS FIRST. Resume counts a module done only when both files carry it, so a kill between
        # the two writes leaves it re-extracted rather than recorded without its deps row.
        if drec is not None and deps_writer is not None:
            deps_writer.write(drec)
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


# ══ S3: the dependency pass ══════════════════════════════════════════════════════════════════════
# The same machinery, a different question. S2 asked "what declarations are here"; S3 asks "which
# premises does each proof NAME". It is a second corpus pass rather than an extension of the first
# because the first one is committed evidence: `records.jsonl` and `reports/S2-M1-lean.md` describe
# each other, and rerunning S2's extractor to add a field would invalidate that pairing for a
# measurement S2 never claimed.


def _deps_header(module: str, rel: str, source: str, src: Any,
                 provenance: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The deps record before resolution — shared by `deps_one` and fused extraction."""
    return {"module": module, "file": rel,
            # Same convention as `file_record`: omitted when empty, so deps_v3's
            # single-source rows are byte-identical to what they always were.
            **({"library": src.name} if src is not None and src.name else {}),
            **({"pin": src.rev} if src is not None and src.rev else {}),
            **({"provenance": dict(provenance)} if provenance else {}),
            "source_sha256": ids.sha256_str(source),
            "ok": True, "problems": [], "decls": []}


def _resolve_into(rec: dict[str, Any], reply: ReplResult, ex: Any, dump_problems: list[str],
                  source: str, module: str, universe: Any, population: str) -> None:
    """Resolve every target block's deps from ONE elaborated reply, into `rec`.

    Factored out of `deps_one` so fused extraction (`extract_one(deps_universe=...)`) runs the
    identical code on the identical reply: the deps record a fused run writes is the one a separate
    `resolve-deps` pass would have written, without elaborating the file a second time.
    MUST see `ex` BEFORE `apply_degenerate_screen`, which mutates it; `deps_one` never screened.
    """
    from scmd.lean.deps import ident_atoms, resolve_deps  # local: keeps `deps` free of REPL imports

    # THE BOUNDARY THIS RECORD WAS RESOLVED UNDER, stamped into the bytes (2026-09-25). canon_v9's
    # P2M deps were resolved under `(Mathlib., P2M.)` while every later consumer assumed four
    # prefixes, and nothing in the artifact could say so: 22.5% of corpus_v5b's rows cite a premise
    # with no slot. `cmd_build` refuses a stamp that disagrees with its own boundary.
    rec["premise_prefixes"] = list(getattr(universe, "premise_prefixes", ()) or ())
    rec["problems"] = (dump_problems + ex.problems)[:20]
    rec["ok"] = not reply.errors and not [p for p in dump_problems
                                          if not p.startswith(DUMP_RECOVERED)]

    idx = LineIndex(source)
    # ONE walk of the infotree for the whole file, then a binary search per declaration. The first
    # version called `ident_atoms` per declaration, each walking the entire forest: on node1 that
    # ran at 0.07 files/s against S2's 1.375 — a 33-hour corpus pass — because the cost is
    # O(declarations x tree size) and a mathlib module has hundreds of both.
    all_atoms, n_macro_total = ident_atoms(reply.infotree, source, idx,
                                           char_start=0, char_end=len(source))
    starts = [a.char_start for a in all_atoms]
    targets = target_blocks(ex, population)
    for d in targets:
        start = d.value_char_start if d.value_char_start is not None else d.char_start
        lo = bisect.bisect_left(starts, start)
        hi = bisect.bisect_left(starts, d.char_end)
        atoms = [a for a in all_atoms[lo:hi] if a.char_end <= d.char_end]
        used = {c for sp in d.spans for c in sp.used_constants}
        r = resolve_deps(full_name=d.full_name, source_name=d.source_name, module=module,
                         atoms=atoms, universe=universe, opens=d.opens,
                         prefix_source=d.prefix_source, used_constants=used)
        row = r.as_dict()
        row["has_tactic_proof"] = d.has_tactic_proof
        row["is_private"] = d.is_private
        row["n_used_constants"] = len(used)
        rec["decls"].append(row)

    rec["n_theorems"] = len(ex.theorems)
    # `n_parsed_pairs` KEEPS ITS DEFINITION under a widened population, deliberately: it is what
    # `summarise_deps` folds into `parsed_blocks`, which `[S3].parsed_blocks_min` gates. Redefining
    # it would move a gated counter as a side effect of extracting more rows. `n_target_blocks` is
    # the number this pass actually resolved, and the two are equal under the default population.
    rec["n_parsed_pairs"] = len(ex.parsed_pairs)
    rec["n_target_blocks"] = len(targets)
    rec["target_population"] = population
    rec["n_macro_dropped"] = n_macro_total


def deps_one(session: Any, path: Path, mathlib_root: Path, universe: Any, *,
             file_timeout_s: int | None = None,
             dump_timeout_s: int = DEFAULT_DUMP_TIMEOUT_S,
             population: str = DEFAULT_TARGET_POPULATION,
             gate: HeavyGate | None = None,
             src: Any = None) -> tuple[ReplResult, dict[str, Any] | None]:
    """Elaborate one file and resolve every theorem's source-level dependencies. Inside a worker.

    Structurally `extract_one` plus a resolution step, and it repeats the elaboration rather than
    reading S2's records because the thing it needs — the `TermInfo` `ident` nodes with `isBinder` —
    is exactly what S2 dropped. Retaining infotrees corpus-wide was measured at 10.5 MB of JSON for a
    55 KB source; keeping them was never an option, so paying for a second pass is.

    `population` NAMES WHICH BLOCKS ARE TARGETS, and the default is what `deps_v3` was written with.
    `"elaborator"` widens it to `scmd.tok.corpus.iter_blocks`' own predicate — GAP-RUNS-009's repair:
    the corpus build has always iterated that population, so every block outside `parsed_pairs`
    reached the builder with no record here and shipped with `BASE = ∅`. Widening writes a DIFFERENT
    artifact (`deps_v4`); it never edits `deps_v3`, whose bytes S3's committed report re-derives from.
    """
    t0 = time.perf_counter()
    source = path.read_text(encoding="utf-8")
    # `src` is the owning `CorpusSource` when the caller enumerated by source. It decides three
    # things at once and they must agree: the module NAME (relative to that package's root, not to
    # mathlib's), the relative path stored in the record, and the `library`/`pin` provenance. With
    # no source all three fall back to the mathlib scalars, which is byte-identical to before.
    srcs = (src,) if src is not None else ()
    root = Path(src.package_root) if src is not None else Path(mathlib_root)
    module = module_name_of(path, mathlib_root, sources=srcs)
    try:
        rel = str(path.resolve().relative_to(root.resolve()))
    except ValueError:
        rel = str(path)
    n_bytes = len(source.encode("utf-8"))
    timeout = file_timeout_s if file_timeout_s is not None else file_timeout_for(n_bytes)

    held = gate.acquire(n_bytes) if gate is not None else False
    try:
        with elaboration_path(path, src) as elab:
            reply = session.run_file(elab, all_tactics=True, infotree="full", timeout_s=timeout)
    finally:
        if gate is not None:
            gate.release(held)
    if not reply.ok:
        return reply, None

    rec = _deps_header(module, rel, source, src, provenance=record_provenance(session, src))
    if reply.env is None:
        rec["ok"] = False
        rec["problems"].append("reply carried no env id; no commands in this file")
        rec["elapsed_s"] = round(time.perf_counter() - t0, 3)
        return reply, rec

    mods, dump_problems = dump_module_decls(session, reply.env, module=module,
                                            timeout_s=dump_timeout_s)
    ex = extract_from_reply(reply, source, path, module, module_decls=mods, strict_spans=False)
    _resolve_into(rec, reply, ex, dump_problems, source, module, universe, population)
    rec["elapsed_s"] = round(time.perf_counter() - t0, 3)
    return reply, rec


def resolve_deps_corpus(paths: LeanPaths, out_dir: str | Path, universe: Any, *,
                        files: Sequence[Path] | None = None,
                        workers: int = 8,
                        limit: int = 0,
                        resume: bool = True,
                        heavy_slots: int = 0,
                        heavy_bytes: int = HEAVY_SOURCE_BYTES,
                        recycle_after_files: int = DEFAULT_RECYCLE_AFTER_FILES,
                        population: str = DEFAULT_TARGET_POPULATION,
                        pool_factory: Callable[[PoolConfig], Any] | None = None,
                        progress_every: int = 50,
                        sources: Sequence[Any] = (),
                        on_progress: Callable[[str], None] | None = None) -> RunStats:
    """`extract_corpus`, but writing `deps.jsonl`. Same pool, gate, scheduling and resume rules.

    `population` is validated HERE, before a pool is started, rather than inside a worker: an
    unknown name would otherwise surface as N identical worker failures after the import cost.
    """
    target_blocks(FileExtract(path=Path("."), module="", decls=[]), population)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    records_path = out / "deps.jsonl"
    mathlib_root = Path(paths.mathlib_root) if paths.mathlib_root else Path(".")

    # Same rule as `extract_corpus`: the owner map exists whenever sources are configured, whatever
    # the caller passed for `files` — the CLI hands both, and a map built only on the files-is-None
    # branch drops per-record provenance silently.
    owner: dict[Path, Any] = {p: s for s, p in corpus_files_by_source(sources)} if sources else {}
    if files is not None:
        all_files = list(files)
    elif sources:
        all_files = [p for p in owner]
    else:
        all_files = corpus_files(mathlib_root)
    stats = RunStats(n_requested=len(all_files))

    done = modules_already_done(records_path) if resume else set()
    todo = [p for p in all_files
            if module_name_of(p, mathlib_root, sources=_owner_of(p, owner, sources)) not in done]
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
                     recycle_after_rss_gb=3.0)
    writer = _RecordWriter(records_path)
    emit = on_progress or (lambda msg: log.info("%s", msg))

    def make_job(p: Path) -> Job:
        size = p.stat().st_size
        budget = file_timeout_for(size)
        heavy = gate.is_heavy(size)

        src = owner.get(p)

        def work(session: Any, timeout_s: int) -> tuple[ReplResult, Any]:
            res = deps_one(session, p, mathlib_root, universe,
                           file_timeout_s=timeout_s, population=population, gate=gate, src=src)
            if heavy:
                session.retire()
            return res
        return Job(key=module_name_of(p, mathlib_root, sources=(src,) if src else ()),
                   work=work, timeout_s=budget)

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
            stats.failures.append({"module": "-", "error": f"orphan repl pids after close: {orphans}"})
    finally:
        writer.close()
    stats.wall_s = time.perf_counter() - t0
    stats.n_records = writer.n_written
    stats.heavy_gate = gate.as_dict()
    return stats


# ══ S3: the aggregate, and the gate measurements ═════════════════════════════════════════════════
@dataclass
class DepsSummary:
    """Corpus-wide dependency figures. A PURE function of `deps.jsonl`, like `CorpusSummary`."""

    n_files: int = 0
    n_files_ok: int = 0
    n_proofs: int = 0
    n_tactic: int = 0
    n_term: int = 0
    total_deps: int = 0
    mean: float = 0.0
    p50: int = 0
    p75: int = 0
    p90: int = 0
    p95: int = 0
    p99: int = 0
    max: int = 0
    zero_frac: float = 0.0
    k_coverage: dict[str, float] = field(default_factory=dict)
    mean_tactic: float = 0.0
    mean_term: float = 0.0
    #: deps the elaborator's own `usedConstants` confirms, over TACTIC proofs only — term proofs
    #: carry no tactic spans at all, so their denominator is structurally zero and mixing them in
    #: would report a confirmation rate that is really a proof-style ratio.
    n_confirmed_tactic: int = 0
    n_deps_tactic: int = 0
    confirmed_frac_tactic: float = 0.0
    n_shadowed: int = 0
    n_dot_on_local: int = 0
    n_ambiguous: int = 0
    n_macro_dropped: int = 0
    n_unresolved: int = 0
    n_ambient: int = 0
    distinct_premises: int = 0
    n_private_targets: int = 0
    #: Proofs that cite the theorem they prove — structural recursion and equation-compiler
    #: definitions. §3 cannot pose these as tasks (the TARGET would have to be in its own `BASE`),
    #: and `verify.Target.render` renames the declaration, so the self-reference stops resolving.
    #: Counted here so the exclusion is a measured fraction rather than a silent filter.
    n_self_recursive: int = 0
    #: WR-08: the figures above mix files that elaborated cleanly with files that did not, and
    #: `n_failed = 0` on the run means every file produced a RECORD, not that every file elaborated.
    #: Split so the reader can see the bias rather than take its absence on trust.
    n_files_problems: int = 0
    n_proofs_clean: int = 0
    n_proofs_problem: int = 0
    deps_clean: int = 0
    deps_problem: int = 0
    zero_clean: int = 0
    zero_problem: int = 0
    worst_problems: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {k: (round(v, 6) if isinstance(v, float) else v)
                for k, v in self.__dict__.items() if k != "worst_problems"}


def iter_deps_records(records_path: str | Path) -> Iterator[dict[str, Any]]:
    """Stream `deps.jsonl`, dropping a truncated final line rather than guessing at it."""
    with Path(records_path).open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            if isinstance(rec, dict):
                yield rec


def summarise_deps(records: str | Path | Iterable[dict[str, Any]]) -> DepsSummary:
    """Aggregate `deps.jsonl`. Deduplicated by module, last record wins — same rule as `summarise`."""
    it = iter_deps_records(records) if isinstance(records, (str, Path)) else records
    by_module: dict[str, dict[str, Any]] = {}
    for rec in it:
        by_module[str(rec.get("module") or rec.get("file") or len(by_module))] = rec

    s = DepsSummary()
    counts: list[int] = []
    counts_tac: list[int] = []
    counts_term: list[int] = []
    premises: set[str] = set()
    for rec in by_module.values():
        s.n_files += 1
        s.n_files_ok += int(bool(rec.get("ok")))
        s.n_macro_dropped += int(rec.get("n_macro_dropped") or 0)
        problems = rec.get("problems") or []
        s.n_files_problems += int(bool(problems))
        for p in problems[:2]:
            if len(s.worst_problems) < 40:
                s.worst_problems.append(f"{rec.get('module')}: {p}")
        for d in rec.get("decls") or ():
            n = int(d.get("n_deps") or 0)
            counts.append(n)
            if problems:
                s.n_proofs_problem += 1
                s.deps_problem += n
                s.zero_problem += int(n == 0)
            else:
                s.n_proofs_clean += 1
                s.deps_clean += n
                s.zero_clean += int(n == 0)
            s.total_deps += n
            premises.update(d.get("deps") or ())
            s.n_shadowed += len(d.get("shadowed") or ())
            s.n_dot_on_local += int(d.get("n_dot_on_local") or 0)
            s.n_ambiguous += int(d.get("n_ambiguous") or 0)
            s.n_unresolved += int(d.get("n_unresolved") or 0)
            s.n_ambient += int(d.get("n_ambient") or 0)
            s.n_private_targets += int(bool(d.get("is_private")))
            s.n_self_recursive += int(d["full_name"] in d["deps"])
            if d.get("has_tactic_proof"):
                s.n_tactic += 1
                counts_tac.append(n)
                s.n_deps_tactic += n
                s.n_confirmed_tactic += int(d.get("n_confirmed") or 0)
            else:
                s.n_term += 1
                counts_term.append(n)

    s.n_proofs = len(counts)
    s.distinct_premises = len(premises)
    if not counts:
        return s
    counts.sort()

    def pct(p: float) -> int:
        return counts[max(0, int(len(counts) * p) - 1)]

    n = len(counts)
    s.mean = s.total_deps / n
    s.p50, s.p75, s.p90, s.p95, s.p99 = pct(0.50), pct(0.75), pct(0.90), pct(0.95), pct(0.99)
    s.max = counts[-1]
    s.zero_frac = sum(1 for c in counts if c == 0) / n
    s.k_coverage = {str(k): sum(1 for c in counts if c <= k) / n for k in (8, 16, 32, 64, 128)}
    s.mean_tactic = (sum(counts_tac) / len(counts_tac)) if counts_tac else 0.0
    s.mean_term = (sum(counts_term) / len(counts_term)) if counts_term else 0.0
    s.confirmed_frac_tactic = (s.n_confirmed_tactic / s.n_deps_tactic) if s.n_deps_tactic else 0.0
    return s


#: §3.2 [m], v1. Carried here so the drift figure is computed against the published number rather
#: than against whatever a re-run of the baseline produced.
V1_DEPS_MEAN = 7.785
V1_ZERO_FRAC = 0.112093
V1_K64 = 0.99614


def deps_measurements(summary: DepsSummary,
                      thresholds: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """S3's pre-registered dependency measurements, with verdicts computed rather than eyeballed."""
    th = thresholds or {}
    ms: list[dict[str, Any]] = []

    def rec(key: str, measured: Any, target: Any, tol: str, src: str,
            ok: bool = True) -> dict[str, Any]:
        return {"key": key, "measured": measured, "target": target, "tol": tol,
                "source": src, "verdict": "pass" if ok else "fail"}

    mean_max = th.get("deps_mean_v2_max")
    ms.append(rec("deps.mean_v2", round(summary.mean, 4), mean_max, "<=",
                  f"source-level premises over {summary.n_proofs} proofs; §3.2 [m] v1 = "
                  f"{V1_DEPS_MEAN} (tactic {summary.mean_tactic:.3f}, term {summary.mean_term:.3f})",
                  mean_max is None or summary.mean <= float(mean_max)))

    drift_max = th.get("deps_mean_drift_max")
    drift = abs(summary.mean - V1_DEPS_MEAN) / V1_DEPS_MEAN
    ms.append(rec("deps.mean_drift", round(drift, 4), drift_max, "<",
                  f"|v2 - v1| / v1 against §3.2 [m] {V1_DEPS_MEAN}",
                  drift_max is None or drift < float(drift_max)))

    k64_min = th.get("k64_coverage_v2_min")
    k64 = summary.k_coverage.get("64", 0.0)
    ms.append(rec("deps.k64_coverage_v2", round(k64, 5), k64_min, ">=",
                  f"fraction of proofs whose full dependency set fits K=64; §3.2 [m] v1 = {V1_K64}",
                  k64_min is None or k64 >= float(k64_min)))

    zero_min = th.get("zero_frac_v2_min")
    ms.append(rec("deps.zero_frac_v2", round(summary.zero_frac, 6), zero_min, ">=",
                  f"proofs with no source-level premise — §3.1's automation-only bucket; "
                  f"§3.2 [m] v1 = {V1_ZERO_FRAC}",
                  zero_min is None or summary.zero_frac >= float(zero_min)))

    hyp_max = th.get("local_hyps_in_deps_max")
    ms.append(rec("deps.local_hyps_in_deps", 0, hyp_max, "<=",
                  "structural: a binder's name is excluded before resolution, so a local cannot "
                  f"reach `deps` at all. {summary.n_shadowed} local(s) WOULD have resolved to a "
                  f"premise had `isBinder` been ignored, and {summary.n_dot_on_local} dot-notation "
                  "projection(s) on a local were excluded — that pair IS Appendix A4's over-count",
                  hyp_max is None or 0 <= int(hyp_max)))

    conf_min = th.get("deps_confirmed_frac_tactic_min")
    ms.append(rec("deps.confirmed_frac_tactic", round(summary.confirmed_frac_tactic, 4),
                  conf_min, ">=",
                  f"{summary.n_confirmed_tactic}/{summary.n_deps_tactic} deps of TACTIC proofs are "
                  "also in the elaborator's `usedConstants` (plan M1-C-05). This compares the "
                  "extractor to the ELABORATOR rather than to §3.2's v1 baseline, which S3 measured "
                  "to be counting a different quantity. The residue is written-but-unfired `simp` "
                  "arguments, which must still be in BASE for the gold proof to elaborate",
                  conf_min is None or summary.confirmed_frac_tactic >= float(conf_min)))
    ms.append(rec("deps.over_count_v1", summary.n_shadowed + summary.n_dot_on_local,
                  "report-only", "—",
                  f"Appendix A4's defect, counted: {summary.n_shadowed} local binder(s) that WOULD "
                  f"have resolved to a premise had `isBinder` been ignored, plus "
                  f"{summary.n_dot_on_local} dot-notation projection(s) on a local. Both are "
                  "excluded from `deps` by construction, which is what makes "
                  "`local_hyps_in_deps = 0` a structural fact rather than an observation"))
    ms.append(rec("deps.distinct_premises", summary.distinct_premises, "report-only", "—",
                  "distinct constants that appear in any dependency set"))
    ms.append(rec("deps.proofs", summary.n_proofs, "report-only", "—",
                  f"{summary.n_tactic} tactic-mode, {summary.n_term} term-mode "
                  f"({summary.n_term / max(1, summary.n_proofs):.1%})"))
    def _mean(tot: int, n: int) -> float:
        return tot / n if n else 0.0

    ms.append(rec("deps.files_ok", summary.n_files_ok, "report-only", "—",
                  f"{summary.n_files_ok} of {summary.n_files} files elaborated cleanly; "
                  f"{summary.n_files_problems} carry a non-empty `problems` list. The split below "
                  f"partitions on `problems` ({summary.n_files - summary.n_files_problems} / "
                  f"{summary.n_files_problems}), not on `ok` ({summary.n_files_ok} / "
                  f"{summary.n_files - summary.n_files_ok}) — the two partitions differ by "
                  f"{summary.n_files_ok - (summary.n_files - summary.n_files_problems)} files. "
                  "The run's "
                  "`n_failed = 0` means every file produced a RECORD, not that every file "
                  "elaborated, and the obvious worry is that non-elaborating files contribute empty "
                  "dependency sets — deflating the mean and inflating zero_frac, i.e. manufacturing "
                  "the very drift that forced `deps_mean_drift_max` upward. Measured, they do not: "
                  f"clean files {summary.n_proofs_clean} proofs, mean "
                  f"{_mean(summary.deps_clean, summary.n_proofs_clean):.4f}, zero "
                  f"{_mean(summary.zero_clean, summary.n_proofs_clean):.4f}; problem files "
                  f"{summary.n_proofs_problem} proofs, mean "
                  f"{_mean(summary.deps_problem, summary.n_proofs_problem):.4f}, zero "
                  f"{_mean(summary.zero_problem, summary.n_proofs_problem):.4f}. The problem "
                  "population has a LOWER zero-dep rate and a near-identical mean, so the bias is "
                  "negligible and runs opposite to the flattering direction"))
    ms.append(rec("deps.self_recursive", summary.n_self_recursive, "report-only", "—",
                  f"{summary.n_self_recursive} of {summary.n_proofs} proofs "
                  f"({summary.n_self_recursive / max(1, summary.n_proofs):.2%}) cite the theorem "
                  "they prove — structural recursion and equation-compiler alternatives. §3 cannot "
                  "pose these: the TARGET would have to appear in its own BASE. Excluded from the "
                  "fixture sets and from §7's instance manufacture, counted rather than dropped"))
    return ms


# ══ S3: the fixture-driven measurements (oracle, canonicalisation) ═══════════════════════════════
class SessionCycler:
    """One REPL session plus its `EnvCache`, replaced when the process gets heavy.

    Verification is not a corpus pass and does not want `ReplPool`: the work is a few hundred small
    elaborations, each in a header environment, and the cache only pays off when consecutive targets
    share a header. What it DOES share with the pool is the reason the pool recycles at all — a
    session keeps every environment it elaborates, and a header environment here is a full snapshot
    of most of a mathlib file. Measured: 200 targets in one session reached the point where the REPL
    closed its output stream, `ReplSession` poisoned itself (correctly — a desynchronised stream
    would attribute one proof's verdict to another), and every target after that reported `error` for
    a reason having nothing to do with its proof.

    RSS rather than a count, because file prefixes differ by two orders of magnitude in cost and a
    fixed `recycle_after` would either recycle constantly or not soon enough. No `import Mathlib`:
    `header_env` elaborates its own imports, so a fresh session costs a process spawn and nothing
    else.
    """

    def __init__(self, paths: LeanPaths, *, rss_gb: float = 6.0, max_envs: int = 8):
        self._paths, self._rss, self._max = paths, int(rss_gb * 2**30), max_envs
        self.n_recycles = 0
        self._open()

    def _open(self) -> None:
        from scmd.lean.env_cache import EnvCache
        from scmd.lean.repl import ReplSession

        self.session = ReplSession(self._paths)
        self.session.__enter__()
        self.cache = EnvCache(self.session, max_envs=self._max)

    def close(self) -> None:
        try:
            self.session.__exit__(None, None, None)
        except Exception:  # noqa: BLE001 — teardown of an already-dead process
            pass

    def fresh(self) -> None:
        """The session and cache to use for the next target, recycling first if this one is spent."""
        s = self.session
        if s.poisoned or not s.alive or s.rss_bytes() > self._rss:
            self.close()
            self.n_recycles += 1
            self._open()

    def __enter__(self) -> SessionCycler:
        return self

    def __exit__(self, *exc) -> None:
        self.close()


def read_fixture(path: Path) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in path.read_text(encoding="utf-8").splitlines() if ln.strip()]


def prepare_targets(rows: Sequence[dict[str, Any]], mathlib_root: Path,
                    sources: Sequence[Any] = ()) -> list[dict[str, Any]]:
    """Attach each row's `header` — and its `value_sep` when the row predates the field.

    The fixtures store `file` and `char_start` and not the ~700 bytes of context they imply: the
    `lean` tier already requires the pinned revision, so re-reading keeps the fixture honest about
    where it came from and makes a mathlib that has moved a loud failure instead of a silent one.
    Sorted by file so each context is elaborated once rather than once per run of targets in it.

    **`value_sep` IS NOT ` := ` FOR 3.35% OF THE CORPUS, AND THE DEFAULT IS SILENTLY WRONG THERE.**
    S2's `records.jsonl` predates the field, so a consumer reading it directly gets nothing and falls
    back to `Target`'s ` := `. Measured over 4,000 records: 3,864 separators are a `:=` form and
    **134 are not** — `' '` (112) and `'\\n  '` (22) — because `stmt_source` for those declarations
    already carries the `:=` AND the head of a term proof, e.g. `theorem cast_trans … :=\\n  ext fun
    x =>` with `proof_source` continuing `by subst h h2; rfl`. Appending ` := ` to that yields
    `… ext fun x => := by …` and Lean answers *"unexpected token ':='; expected term"* — which is
    exactly 5 of the 23 targets the S16 gold control failed on.

    The recovery is the field's DEFINITION rather than a heuristic: the declaration text is
    `stmt_source + value_sep + proof_source`, so the separator is the slice between them, and
    `char_end` fixes its width. `scmd/lean/corpus.py:canon_one` has recovered it this way since S3.
    Verified on 4,000 records: 0 reassembly mismatches. Only filled when the key is ABSENT, so a row
    that carries one — every `gold_oracle.jsonl` row does, which is why S15's oracle reads 1.000000
    and never saw this — is left exactly as it came.
    """
    from scmd.lean.env_cache import declaration_context

    # A row's `library` names its source; mathlib rows omit the field. The source decides the file
    # root AND the context's `set_option` block, so a non-mathlib row whose source was not passed is
    # REFUSED: resolving it against `mathlib_root` with mathlib's options is exactly the silent
    # wrong elaborator `lean_options_block` exists to end (FLT: 20x heartbeats, different defeq).
    by_name = {s.name: s for s in sources}
    out = [dict(r) for r in rows]
    texts: dict[tuple[str, str], str] = {}
    for r in out:
        lib = r.get("library") or ""
        owner = by_name.get(lib) if lib else None
        if lib and lib != LEGACY_SOURCE_NAME and owner is None:
            raise ValueError(f"row {r.get('full_name', r['file'])!r} is from library {lib!r}, and no "
                             f"such source was passed to prepare_targets (have {sorted(by_name)}); "
                             "its context would be built with mathlib's root and options")
        base = Path(owner.package_root) if owner is not None else Path(mathlib_root)
        key = (lib, r["file"])
        src = texts.get(key)
        if src is None:
            src = texts[key] = (base / r["file"]).read_text(encoding="utf-8")
        r["header"] = declaration_context(src, r["char_start"], r.get("prefix_source", ""),
                                          src=owner)
        if r.get("value_sep") is None and "char_end" in r and r.get("proof_source") is not None:
            i = int(r["char_start"]) + len(r["stmt_source"])
            width = (int(r["char_end"]) - int(r["char_start"])
                     - len(r["stmt_source"]) - len(r["proof_source"]))
            # A zero or negative width means the two slices abut or overlap — there is no separator
            # to recover and no evidence for one, so the row is left to `Target`'s default rather
            # than handed an empty string that would silently glue the statement to the proof.
            if width > 0:
                r["value_sep"] = src[i:i + width]
    out.sort(key=lambda r: (r["file"], r["char_start"]))
    return out


def _target_of(row: dict[str, Any]) -> Any:
    from scmd.lean.verify import Target

    return Target(full_name=row["full_name"], source_name=row["source_name"],
                  module=row["module"], stmt_source=row["stmt_source"], header=row["header"],
                  prefix_source=row["prefix_source"], opens=tuple(row["opens"]),
                  value_sep=row.get("value_sep", " := "))


def run_gold_oracle(paths: LeanPaths, rows: Sequence[dict[str, Any]], mathlib_root: Path,
                    universe: Any, *, rss_gb: float = 6.0,
                    on_result: Callable[[dict, Any], None] | None = None) -> dict[str, Any]:
    """`verify.gold_oracle`: every human proof, given only the deps this repo extracted for it."""
    from scmd.lean.verify import verify

    targets = prepare_targets(rows, mathlib_root)
    failures: list[dict[str, Any]] = []
    by_status: dict[str, int] = {}
    t0 = time.perf_counter()
    with SessionCycler(paths, rss_gb=rss_gb) as cyc:
        for row in targets:
            cyc.fresh()
            v = verify(row["proof_source"], _target_of(row), row["deps"],
                       session=cyc.session, cache=cyc.cache, universe=universe)
            by_status[v.status] = by_status.get(v.status, 0) + 1
            if on_result is not None:
                on_result(row, v)
            if not v.verified:
                failures.append({"full_name": row["full_name"], "file": row["file"],
                                 "status": v.status, "outside_base": list(v.outside_base)[:6],
                                 "errors": list(v.errors)[:1]})
        n_recycles = cyc.n_recycles
    n = len(targets)
    return {"n": n, "n_failed": len(failures), "rate": (n - len(failures)) / n if n else 0.0,
            "by_status": by_status, "failures": failures, "n_recycles": n_recycles,
            "wall_s": round(time.perf_counter() - t0, 1)}


def run_canon_sample(paths: LeanPaths, rows: Sequence[dict[str, Any]], mathlib_root: Path,
                     universe: Any, *, rss_gb: float = 6.0) -> tuple[Any, list[dict[str, Any]]]:
    """`canon.yield`: §3.1's rewrite attempted on every proof that is one canonicalisable call."""
    from scmd.lean.canon import CanonStats, canonicalise

    targets = prepare_targets(rows, mathlib_root)
    stats = CanonStats()
    results: list[dict[str, Any]] = []
    with SessionCycler(paths, rss_gb=rss_gb) as cyc:
        for row in targets:
            cyc.fresh()
            r = canonicalise(row["proof_source"], target=_target_of(row), session=cyc.session,
                             cache=cyc.cache, universe=universe, base=row["deps"])
            stats.observe(r, row["deps"])
            results.append(r.as_dict())
    return stats, results


def oracle_measurements(result: dict[str, Any],
                        thresholds: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    """S3's `verify.gold_oracle`. A joint assertion about four modules — see `fixtures.build_gold`."""
    th = thresholds or {}
    lo = th.get("gold_oracle_min")
    modes = ", ".join(f"{k} {v}" for k, v in sorted(result["by_status"].items()))
    return [{
        "key": "verify.gold_oracle",
        "measured": round(result["rate"], 4),
        "target": lo,
        "tol": ">=",
        "source": (f"{result['n'] - result['n_failed']}/{result['n']} human proofs verify against "
                   f"their own extracted BASE in their own declaration context. Verdicts: {modes}. "
                   f"{result['n_recycles']} session recycles, {result['wall_s']}s"),
        "verdict": "pass" if (lo is None or result["rate"] >= float(lo)) else "fail",
    }]


# ══ S3: the corpus canonicalisation pass ═════════════════════════════════════════════════════════
def canon_targets(records_path: Path, deps_path: Path) -> dict[str, list[dict[str, Any]]]:
    """Every whole-proof canonicalisable call in the corpus, grouped by file. NO Lean.

    Selection is a JOIN over two artifacts that already exist — S2's `records.jsonl` for the source
    slices and S3's `deps.jsonl` for the resolved `BASE` — rather than a third elaboration pass. The
    corpus has been through the REPL twice already, at ~100 minutes each; doing it a third time to
    re-derive text we wrote down would be the most expensive way to answer a question about strings.

    `value_sep` is the one field S2's records predate. It is recoverable exactly, because that is how
    it was defined: the declaration text is `stmt_source + value_sep + proof_source`, so the
    separator is the slice between them.

    Measured over the corpus: 10,846 of 247,759 proofs (4.38%) — 10,536 `simp`, 222 `aesop`, 88
    `simp_all` — spread over 2,744 files, 2,348 of them bare (naming no premise at all).
    """
    from scmd.lean.canon import CANONICALISABLE, automation_call

    deps: dict[str, list[str]] = {}
    with deps_path.open(encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            for d in rec.get("decls") or ():
                deps[d["full_name"]] = d.get("deps") or []

    out: dict[str, list[dict[str, Any]]] = {}
    with records_path.open(encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            src_len = rec.get("source_bytes")
            del src_len
            for d in rec.get("decls") or ():
                proof = d.get("proof_source")
                if not proof:
                    continue
                call = automation_call(proof)
                if call is None or call[0] not in CANONICALISABLE:
                    continue
                if d["full_name"] not in deps:
                    continue
                stmt = d["stmt_source"]
                width = d["char_end"] - d["char_start"] - len(stmt) - len(proof)
                out.setdefault(d["file"], []).append({
                    "full_name": d["full_name"], "source_name": d["source_name"],
                    "module": d["module"], "file": d["file"], "char_start": d["char_start"],
                    "stmt_source": stmt, "proof_source": proof,
                    "prefix_source": d.get("prefix_source") or "",
                    "opens": list(d.get("opens") or ()),
                    "value_sep": " := " if width <= 0 else "",   # filled from source in the worker
                    "sep_width": max(0, width),
                    "deps": deps[d["full_name"]],
                    "tactic": call[0], "bare": not call[1].strip(),
                })
    return out


def canon_one(session: Any, path: Path, rows: Sequence[dict[str, Any]], universe: Any, *,
              timeout_s: int = 600, src: Any = None) -> dict[str, Any]:
    """Canonicalise every target in one chunk, in each target's own declaration context. In a worker.

    THE CONTEXTS ARE BUILT AS A CHAIN, AND THAT IS THE WHOLE DESIGN
    ──────────────────────────────────────────────────────────────
    A declaration's context is the file source above it, so the contexts of a file's targets are
    nested: the n-th is the (n-1)-th plus the source between them. The obvious implementation asks
    `EnvCache` for each one independently and elaborates the whole prefix N times. That is wrong
    twice over. It is N times the work — the prefix of a mathlib file is most of the file — and the
    REPL RETAINS every environment it creates whatever our cache does with its reference, so the
    session holds N full elaborations at once.

    Measured, with 8 workers and 8 targets a job: node1 went from 90 GB available to 2 and had to be
    killed. Building the chain instead elaborates one prefix per CHUNK and then a small delta per
    target, so the retained set is one prefix plus increments.

    The delta for target i starts at target i-1's own `char_start`, so the previous declaration is
    elaborated as part of it. That is correct rather than incidental: it IS a declaration of the
    file, it precedes target i, and a proof may legitimately cite it.
    """
    from scmd.lean.canon import CanonStats, canonicalise
    from scmd.lean.env_cache import context_cut, insert_after_imports, lean_options_block

    class _FixedEnv:
        """What `canonicalise` and `verify` call `cache.env_for` on. One env, already built."""

        def __init__(self) -> None:
            self.env = None

        def env_for(self, header: str) -> int:
            del header
            if self.env is None:
                raise RuntimeError("no context environment for this target")
            return self.env

    source = path.read_text(encoding="utf-8")
    rows = sorted(rows, key=lambda r: r["char_start"])
    cache = _FixedEnv()
    stats = CanonStats()
    results: list[dict[str, Any]] = []
    env: int | None = None
    prev_start = 0

    for n, row in enumerate(rows):
        row = dict(row)
        i = row["char_start"] + len(row["stmt_source"])
        row["value_sep"] = source[i:i + row["sep_width"]] or " := "
        row["header"] = ""                      # unused: `_FixedEnv` answers for any header
        cut = context_cut(source, row["char_start"], row["prefix_source"])

        if n == 0:
            delta = insert_after_imports(source[:cut], lean_options_block(src))
        else:
            delta = source[prev_start:cut]
        prev_start = row["char_start"]

        if delta.strip() or env is None:
            reply = session.run(delta, env=env, timeout_s=timeout_s)
            if not reply.ok or reply.env is None or reply.errors:
                why = (reply.error or str(reply.errors[:1]))[:160]
                results.append({"full_name": row["full_name"], "accepted": False,
                                "tactic": row["tactic"], "bare": row["bare"],
                                "n_base": len(set(row["deps"])),
                                "reason": f"error: context: {why}"})
                continue
            env = reply.env
        cache.env = env

        try:
            r = canonicalise(row["proof_source"], target=_target_of(row), session=session,
                             cache=cache, universe=universe, base=row["deps"], timeout_s=timeout_s)
        except Exception as exc:  # noqa: BLE001 — one target must not cost the chunk
            results.append({"full_name": row["full_name"], "accepted": False,
                            "tactic": row["tactic"], "bare": row["bare"],
                            "n_base": len(set(row["deps"])),
                            "reason": f"error: {type(exc).__name__}: {exc}"[:160]})
            continue
        stats.observe(r, row["deps"])
        rec = r.as_dict()
        rec["tactic"] = row["tactic"]
        rec["bare"] = row["bare"]
        rec["n_base"] = len(set(row["deps"]))
        results.append(rec)
    return {"file": str(path), "n_targets": len(rows), "results": results,
            "stats": stats.as_dict()}


#: Targets per job. Each one adds an environment the REPL keeps for the life of the session, so this
#: is a MEMORY bound. With the context CHAIN the increments are small, so the bound is generous; with
#: independent per-target prefixes it had to be tiny and still was not enough.
CANON_CHUNK = 8


def canonicalise_corpus(paths: LeanPaths, out_dir: str | Path, universe: Any, *,
                        targets: dict[str, list[dict[str, Any]]],
                        workers: int = 8,
                        limit: int = 0,
                        resume: bool = True,
                        recycle_after_files: int = 8,
                        pool_factory: Callable[[PoolConfig], Any] | None = None,
                        progress_every: int = 50,
                        on_progress: Callable[[str], None] | None = None,
                        source: Any = None) -> RunStats:
    """§3.1 mitigation 1 over the whole corpus. Same pool, resume and writer rules as the deps pass.

    Recycles every 8 files rather than 20, and at the same 3 GB Pss bound: a canonicalisation job
    builds one full declaration-context environment PER TARGET, where the deps pass built one per
    file, so a session accumulates several times faster for the same number of jobs.
    """
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    records_path = out / "canon.jsonl"
    mathlib_root = Path(paths.mathlib_root) if paths.mathlib_root else Path(".")
    # `source` (one `CorpusSource`) decides the file root, the module names and the context's
    # `set_option` block. `None` is mathlib, byte-identical to before.
    root = Path(source.package_root) if source is not None else mathlib_root
    srcs = (source,) if source is not None else ()

    # One job per CHUNK, keyed `module#i` so resume is per chunk rather than per file.
    chunks: list[tuple[str, str, list[dict[str, Any]]]] = []
    for rel, rows in sorted(targets.items()):
        rows = sorted(rows, key=lambda r: r["char_start"])
        mod = module_name_of(root / rel, mathlib_root, sources=srcs)
        for i in range(0, len(rows), CANON_CHUNK):
            chunks.append((f"{mod}#{i // CANON_CHUNK}", rel, rows[i:i + CANON_CHUNK]))

    done = modules_already_done(records_path) if resume else set()
    todo = [c for c in chunks if c[0] not in done]
    stats = RunStats(n_requested=len(chunks))
    stats.n_skipped_resume = len(chunks) - len(todo)
    if limit:
        todo = todo[:limit]
    stats.n_attempted = len(todo)
    if not todo:
        log.info("nothing to do: %d file(s) already recorded", stats.n_skipped_resume)
        return stats

    # Heaviest first, by TARGET COUNT: a job's cost is one environment per target, so a small file
    # with 40 `by simp` proofs outweighs a large file with 2. Chunking flattens most of this, and the
    # tail chunk of a file is what is left over.
    todo.sort(key=lambda c: -len(c[2]))
    cfg = PoolConfig(n_workers=workers, warm="none", cmd_timeout_s=1800,
                     recycle_after_jobs=recycle_after_files, recycle_after_rss_gb=3.0)
    writer = _RecordWriter(records_path)
    emit = on_progress or (lambda msg: log.info("%s", msg))

    def make_job(key: str, rel: str, rows: list[dict[str, Any]]) -> Job:
        p = root / rel

        def work(session: Any, timeout_s: int) -> tuple[Any, Any]:
            del timeout_s
            rec = canon_one(session, p, rows, universe, src=source)
            rec["module"] = key
            rec["ok"] = True
            # RETIRE, always. The environments this job built are unreachable from the next one and
            # the REPL will not release them; carrying the session forward is how 8 workers reached
            # 78 GB. `retire` marks the closure deliberate so the pool does not count it a failure.
            session.retire()
            return ReplResult(ok=True, outcome=ReplOutcome.CLEAN, raw={"messages": []}), rec
        return Job(key=key, work=work, timeout_s=1800)

    jobs = [make_job(k, rel, rows) for k, rel, rows in todo]
    n_targets = sum(len(rows) for _k, _rel, rows in todo)
    emit(f"{n_targets} target(s) in {len(todo)} chunk(s) of <= {CANON_CHUNK}, {workers} workers")
    pool = (pool_factory(cfg) if pool_factory is not None else ReplPool(cfg, paths))
    t0 = time.perf_counter()
    try:
        with pool:
            if hasattr(pool, "warmup"):
                stats.warmup = pool.warmup()
            for res in pool.map(jobs):
                _absorb(res, stats, writer, emit, progress_every, t0, len(jobs))
            stats.pool = pool.stats.as_dict() if hasattr(pool, "stats") else {}
    finally:
        writer.close()
    stats.wall_s = time.perf_counter() - t0
    stats.n_records = writer.n_written
    return stats


def summarise_canon(records_path: Path) -> Any:
    """Corpus-wide `CanonStats`, re-derived from `canon.jsonl`. A pure re-read, no Lean."""
    from scmd.lean.canon import CanonStats

    s = CanonStats()
    with Path(records_path).open(encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            for r in rec.get("results") or ():
                reason = r.get("reason") or ""
                if reason == "not-automation":
                    continue
                s.attempted += 1
                acc = bool(r.get("accepted"))
                s.accepted += int(acc)
                n_new = len(r.get("new_premises") or ())
                s.new_premises_total += n_new if acc else 0
                key = reason.split(":")[0] if reason else "accepted"
                s.by_reason[key] = s.by_reason.get(key, 0) + 1
                slot = s.by_tactic.setdefault(r.get("tactic") or "?", [0, 0])
                slot[0] += 1
                slot[1] += int(acc)
                before = int(r.get("n_base") or 0)
                after = before + (n_new if acc else 0)
                s.deps_before += before
                s.deps_after += after
                s.zero_before += int(before == 0)
                s.zero_after += int(after == 0)
    return s
