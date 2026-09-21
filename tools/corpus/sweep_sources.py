#!/usr/bin/env python3
"""Run the per-source corpus pipeline over every configured Lean source, one workspace at a time.

WHY THIS EXISTS
───────────────
`17ccdaf` taught `env-names`, `extract-corpus` and `resolve-deps` to take `--source X`, and that is
where the multi-library work stopped: nothing anywhere loops over `cfg.lean.sources`. Once the
acquired workspaces are declared, three commands each is ~180 invocations that would otherwise be
typed by hand, overnight, into a systemd unit that has to survive being killed — and each mistyped
one is either an hour of REPL time or a corrupted gated artifact. This is that loop, with the five
things a hand-typed loop gets wrong made structurally impossible.

**THE PLAN IS AS LONG AS `[[lean.sources]]`, AND TODAY THAT IS ONE ROW. Read a short plan as "the
config has not caught up yet", never as "the sweep skipped the other sources".**
`config/hosts/node1.toml` declares **no** `[[lean.sources]]` block, so `LeanConfig.sources`
SYNTHESIZES the one-source mathlib case from the `mathlib_root`/`toolchain` scalars (that fallback is
`[S20]`'s inert-landing property) and `--phase all` plans **three** steps. That is expected and is
being fixed separately: `3e29ae3` ran the acquisition and `config/sources/v4.31-acquired.json` is its
record — **78 admitted · 2 already in the frozen workspace · 8 deferred on toolchain · 68 attempted**,
of which **57 built** and 11 came back `toolchain_mismatch`. So the plan this driver will eventually
walk is 3 × (57 + 2) = **177**, not the 204 an earlier draft of this docstring multiplied out of the
68 it confused with the admitted count. Take the figure from the record, not from here: the counts
move as sources are declared, and `--dry-run` prints the source count it actually planned from.
`main` refuses outright on an empty list rather than reporting a clean sweep of nothing.

It is a sibling of `acquire.py`: same append-only JSON record flushed after every step, same
resume-by-status, same `--only/--skip/--limit/--dry-run` selection, same "every failure is a recorded
status, never a traceback". `acquire.py` turns the admitted list into workspaces on disk; this turns
workspaces on disk into `records.jsonl` and `deps.jsonl`. Neither is a gate — `[S21]`'s rows come out
of the shard build downstream.

THE THREE PHASES, AND WHY THE ORDER IS NOT A PREFERENCE
───────────────────────────────────────────────────────
  1. **`env-names`** — one `import Mathlib` and one `#eval` per source, ~7 s and 536,783 rows for
     mathlib. **That ~7 s is the `#eval`, not the step** — `cmd_env_names` starts its timer after
     the import returns, and the import is the whole cost: measured over this driver's own 79
     steps, median **208.5 s**, max **744.9 s**, mathlib **630.5 s**, 298.2 minutes for the fleet
     [m] node1 2026-08-14/16. It is the cheapest of the three phases by a wide margin and it is not
     free. The name table is PER SOURCE and cannot be merged (`[S21]`'s stop clause: at a
     different toolchain `A` is a different set, with names moving between `Init.*` and `Mathlib.*`,
     so a row scored against a foreign `A` can be unprovable from its own `BASE` while
     `sufficiency_frac` still reads 1.0). Cheap, and everything downstream reads it.
  2. **`extract-corpus`** — every `.lean` file of that source through the REPL once, appending to a
     SHARED `records.jsonl` keyed by module. Sources have disjoint module namespaces by lake
     construction, so one artifact holds them all and resume is per module.
  3. **`resolve-deps`** — the same files again, resolving each proof's source-level dependencies
     against the name table from phase 1 and the premise boundary from the config.

**Deps runs LAST FOR ALL SOURCES, and this is the expensive fact of the whole phase.**
`cmd_resolve_deps` reads `cfg.lean.premise_prefixes`, which is a **union** over every configured
source (`LeanConfig.premise_prefixes`) — deliberately, because a Carleson theorem cites mathlib
lemmas and those must be premises for it. `--source` narrows which FILES are resolved, never the
BOUNDARY. The consequence: admitting one more library makes every mathlib theorem that cites it gain
dependencies, so mathlib's dep set is a function of the FINAL source list and not of mathlib. Resolve
mathlib's deps before the list is final and you resolve them again afterwards, and
`deps_v3/SUMMARY.json` prices that at `wall_s = 5954.7` for 8,169 files at 16 workers — ~99 minutes,
which is a measurement and not an estimate (P10 caveat 11). Pay it once.

So this driver is **phase-major, never source-major**: every source through phase 1, then every
source through phase 2, then every source through phase 3. `plan_steps` builds the plan in that order
and there is no flag that reorders it. In practice the phases are scheduled as separate invocations
anyway — `--phase env-names extract` tonight, `--phase deps` once the source list is frozen — which
is why `--phase` is required rather than defaulted to "all": choosing to run deps is a decision about
whether the boundary is final, and a default would take it silently.

The record therefore carries the BOUNDARY each step ran under, and a `deps` step recorded under a
different one is **not** treated as resumable: it is re-run, loudly. A `deps.jsonl` whose first half
was resolved against `("Mathlib.",)` and whose second half was resolved against
`("Mathlib.", "Batteries.")` is internally inconsistent in a way no aggregate ever shows — half its
rows are missing premises that the other half charges to a slot.

THE FIVE REFUSALS
─────────────────
  * **`--out` IS MANDATORY AND MAY NOT BE A GATED ARTIFACT.** Without an explicit `--out`,
    `extract-corpus` appends to `$data_root/corpus/extract_v2` and `resolve-deps` to
    `$data_root/corpus/deps_v3` — S2's and S3's committed artifacts, whose sha256 feeds `corpus_id`
    and from whose bytes `tools/scoreboard.py verify` re-derives both stage reports. Appending
    corpus_v3 rows into them would void two stage reports silently, and the resume logic would then
    skip every already-done module and leave a half-widened artifact behind. `--out` has no default,
    and `refuse_gated_out_dirs` refuses an `--out` that is the corpus root itself, either committed
    artifact dir, or anything that would put a written dir inside (or around) one — compared over
    RESOLVED paths of the dirs the sweep would actually write, so a `..`-spelled variant is caught
    too. The name table is protected by a DIFFERENT mechanism and it is worth naming correctly:
    `$data_root/lean/env_names_v1.tsv` is the table corpus_v2's `deps_v3` was resolved against, and
    `_env_names_path` hands `--source mathlib` back exactly that filename **when no `--names` is
    given**. So the guard is that `phase_argv` ALWAYS writes an explicit `--names` under `--out` —
    not a path comparison, which cannot fire here because `names_for` can only emit
    `env_names_v1.<source>.tsv` under `<out>/names`.
  * **THE CHILD IS SPAWNED AT THE REPO ROOT, WITH THE REPO ROOT ON `PYTHONPATH`.** `python -m
    scmd.lean.cli` is unimportable from any other working directory — `cd / && python -m
    scmd.lean.cli --help` answers `ModuleNotFoundError: No module named 'scmd'` — and this process
    surviving proves nothing about its children, because the `sys.path.insert` below reaches only
    THIS interpreter. A systemd unit has whatever `WorkingDirectory=` it was given (`/` by default),
    so a driver that inherited its cwd would fail EVERY step identically, in the first second, and
    record a run of rc=1 rows whose tail says the module does not exist. `run_argv` therefore defaults
    `cwd` to `REPO_ROOT` and routes every environment through `child_env`, so there is no path
    through this module that spawns a child which cannot import `scmd`.
  * **ONE WORKSPACE AT A TIME, ACROSS SOURCES.** `[S21].do_not_proceed_if` refuses extraction
    concurrent across pins: two mathlib revisions are ~5.8 GB of oleans EACH and do not share a page
    (P10 caveat 7, the S15 OOM one module along). The loop is a plain serial `for`, one child process
    at a time, waited on before the next is spawned — and a `flock(LOCK_EX | LOCK_NB)` on
    `<out>/sweep.lock` refuses a SECOND sweep immediately rather than queueing, because a supervisor
    that starts two of these is exactly how the clause gets violated by accident. The pool's own
    `-w` workers inside one source are untouched: that is one workspace, one olean set.
  * **THE OK COUNT COMES FROM THE RECORDS, NEVER FROM `SUMMARY.json`.** P10 caveat 15, and it has a
    scar behind it: `DumpModuleDecls.lean` projected `ci.isThm`, a MATHLIB helper reachable from
    every mathlib file and from no batteries file, so **all 175 batteries files failed their decl
    dump at once** while the run's aggregate rows all read PASS — 8,344 files extracted, headers
    above bar, spans 0. One source contributing zero usable blocks, inside a green summary. A
    source-shaped hole hides inside corpus-shaped totals, so after every extract and every deps step
    this driver re-reads the shared JSONL and counts THAT SOURCE's rows. A step whose records are all
    `ok` but which yielded zero declarations is recorded `zero_yield` and is NOT terminal.
  * **Every failure is a status, never an exception.** The supervisor runs this under systemd and
    kills it at `until`; the record is rewritten atomically after every step, so a kill loses at most
    the step in flight — which resumes from `records.jsonl` anyway, because that file IS the
    checkpoint.

    python tools/corpus/sweep_sources.py --out /data/scmd/corpus/v3 --phase all --dry-run
    python tools/corpus/sweep_sources.py --out /data/scmd/corpus/v3 --phase env-names extract
    python tools/corpus/sweep_sources.py --out /data/scmd/corpus/v3 --phase deps   # boundary final
"""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import subprocess
import sys
import time
from collections import deque
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Iterator, Sequence

#: The repository root. Reaches THIS interpreter through the `sys.path.insert` below and every CHILD
#: through `child_env`/`run_argv` — two different mechanisms, and conflating them is the bug fixed
#: here: `python -m scmd.lean.cli` is unimportable from any cwd but this one.
REPO_ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0, str(REPO_ROOT))

#: Canonical order. `plan_steps` walks this list, so deps is last for every source by construction
#: and there is no flag that reorders it — see the module docstring on the union boundary.
PHASES = ("env-names", "extract", "deps")

#: The `scmd.lean.cli` subcommand each phase drives.
PHASE_COMMAND = {"env-names": "env-names", "extract": "extract-corpus", "deps": "resolve-deps"}

#: Imported from M1 rather than restated, so "which population is the default" has one definition.
#: `--population` is compared against it to decide whether a pass is a WIDENING and therefore owes a
#: fresh `--out`; a second literal here is the WR-21 shape.
from scmd.lean.extract import DEFAULT_TARGET_POPULATION, TARGET_POPULATIONS  # noqa: E402

#: Per-phase wall-clock ceilings. `env-names` is one import and one `#eval` (6.7 s measured for
#: mathlib's 536,783 rows — the `#eval` alone; the STEP measured median 208.5 s and max 744.9 s over
#: this driver's 79 steps, so the 1,800 s ceiling below has ~2.4x headroom over the worst observed
#: rather than the ~270x the 6.7 s reading suggests); the two corpus passes are hours —
#: `deps_v3/SUMMARY.json` records
#: `wall_s = 5954.7` for 8,169 files at 16 workers, and a slower source under fewer workers is the
#: case this has to leave room for. Generous rather than tight: a timeout here kills a pass whose
#: partial work is kept, but it also means the sweep gives up on a source that was merely slow.
PHASE_TIMEOUT_S = {"env-names": 1_800, "extract": 43_200, "deps": 43_200}

#: SETTLED FOR THE EXIT CODE. A step in one of these is not counted against the sweep: `main`'s
#: exit code is 1 whenever any row is outside this set, and every such row is printed by name. That
#: is the whole of what membership means, and it is a SEPARATE axis from whether a step is
#: re-attempted — see `UNFINISHED_STATUSES`, and note the two members differ on that other axis:
#: `done` never re-runs (short of a deps boundary widening), while `skipped` is re-planned by the
#: first invocation whose `--skip` no longer names the source, because `--skip` records THIS
#: invocation's intent and is not a verdict about the source (`rerun_reason` case 0). Keeping
#: `zero_yield` and `no_records` out of here is what makes a caveat-15 hole survive every
#: subsequent run as a non-zero exit and a named row.
TERMINAL_STATUSES = frozenset({"done", "skipped"})

#: NOT A VERDICT. A step that never started (`pending`, or an absent status) or that the supervisor
#: killed mid-flight (`running`) — the child never ran to completion, so there is nothing to respect.
#: These re-run automatically. EVERYTHING ELSE OUTSIDE `TERMINAL_STATUSES` IS A VERDICT — `failed`,
#: `zero_yield`, `no_records` — and needs `--retry-failed`, for `acquire.py`'s reason: a sweep that
#: silently retried every verdict would spend the night re-running the same broken source instead of
#: reaching the ones that work. This constant exists because the two axes were conflated: the comment
#: here used to read "everything else … is retried" while `plan_steps` guarded on `status not in
#: ('pending','running')`, so all three verdicts were held and the documentation said the opposite.
UNFINISHED_STATUSES = frozenset({"", "pending", "running"})

#: How much of a failed child's output the record keeps. `lake`/REPL failures print megabytes and
#: the tail is where the error is; the full stream already went to stdout, i.e. to the journal.
TAIL_LINES = 40


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


@dataclass(frozen=True)
class SweepPaths:
    """Where this driver's artifacts live. All three are UNDER `--out` and none has a default.

    `extract_dir` and `deps_dir` are SHARED across sources on purpose: module namespaces are disjoint
    by lake construction, both passes resume per module, and the cross-source merge downstream wants
    one artifact rather than a directory per library. `names_dir` is per source because `A` is per
    source and cannot be merged.
    """

    extract_dir: Path
    deps_dir: Path
    names_dir: Path

    @classmethod
    def under(cls, out: Path) -> SweepPaths:
        return cls(extract_dir=out / "extract", deps_dir=out / "deps", names_dir=out / "names")

    def names_for(self, source: str) -> Path:
        # NOT `env_names_v1.tsv` for mathlib. `_env_names_path` maps `--source mathlib` back to the
        # historic filename so corpus_v2's table never re-dumps, which is right for the CLI and wrong
        # for a sweep: this driver would overwrite the table `deps_v3` was resolved against. Every
        # table it writes is named after its source and lives under `--out`.
        return self.names_dir / f"env_names_v1.{source}.tsv"

    def out_dir_for(self, phase: str) -> Path:
        return {"extract": self.extract_dir, "deps": self.deps_dir}.get(phase, self.names_dir)


def refuse_gated_out_dirs(out: Path, paths: SweepPaths, corpus_root: Path,
                          record: Path | None = None) -> list[str]:
    """The reasons this `--out` may not be used. Empty means it may. WHAT IS REFUSED, EXACTLY:

      1. `--out` equal to `<corpus_root>` itself — the directory that HOLDS S2's `extract_v2` and
         S3's `deps_v3`. The sweep would drop `extract/`, `deps/`, `names/`, `sweep.json` and
         `sweep.lock` beside two committed artifacts; the operator almost certainly meant a
         subdirectory (`<corpus_root>/v3` is fine and is the docstring's own example).
      2. Any directory the sweep would actually write — `<out>/extract`, `<out>/deps`,
         `<out>/names` — whose RESOLVED path is equal to, inside, or an ancestor of
         `<corpus_root>/extract_v2` or `<corpus_root>/deps_v3`. This is what catches `--out`
         pointed AT either artifact dir (every written dir then lands inside it), `--out` anywhere
         under one, and `..`-obfuscated spellings, because the comparison is over `resolve()`d
         paths of the dirs that would be written, not over strings.
      3. The RECORD path (`--record`, default `<out>/sweep.json`) resolving into either artifact
         dir. `flush()` writes it via tmp + `os.replace`, so
         `--record <corpus_root>/extract_v2/records.jsonl` would CLOBBER S2's committed records
         with sweep JSON — the same corruption class as (2), through the one path the dir checks
         cannot see.

    S2's `extract_v2` and S3's `deps_v3` are committed evidence: their bytes are what
    `tools/scoreboard.py verify` re-derives both stage reports from, and `deps_sha` folds into
    `corpus_id`. Writing corpus_v3's rows or the sweep's own files into either would void both
    reports, and would do it silently — the passes are append-only and their resume would then skip
    every already-done module. `cmd_resolve_deps` already refuses this for `--population`; the
    refusal is restated here because a driver that writes the flag for you is the one place the
    operator cannot see it.

    A PREVIOUS VERSION OF THIS FUNCTION COULD NEVER FIRE FROM `main`, and this rewrite is the
    correction. It compared `<out>/extract` against `<corpus_root>/extract_v2` by equality — two
    paths whose final components differ by construction, so every `--out` the CLI accepts (including
    `--out <corpus_root>/extract_v2` itself) returned []. A refusal that cannot fire reads exactly
    like one that passed — the `EvalHarness._draw` lesson from the S16 pre-flight — which is also
    why the name table is not guarded here: what keeps `--source mathlib` off the historic
    `$data_root/lean/env_names_v1.tsv` is that `phase_argv` always writes an explicit `--names`
    (`_env_names_path`'s first line honours it), and
    `test_the_explicit_names_flag_is_what_keeps_mathlib_off_the_historic_table` pins that instead.
    """
    problems: list[str] = []
    from scmd.lean.corpus import DEPS_DIR, EXTRACT_DIR

    if out.resolve() == corpus_root.resolve():
        problems.append(
            f"--out is {out}, the corpus root that HOLDS S2's {EXTRACT_DIR} and S3's {DEPS_DIR}. "
            "The sweep would write extract/, deps/, names/, sweep.json and sweep.lock beside two "
            "committed artifacts whose bytes `scoreboard.py verify` re-derives stage reports from. "
            "Point --out at a subdirectory instead (e.g. <corpus_root>/v3).")
    gated = (
        (corpus_root / EXTRACT_DIR, "S2"),
        (corpus_root / DEPS_DIR, "S3"),
    )
    written = (("extract", paths.extract_dir), ("deps", paths.deps_dir), ("names", paths.names_dir))
    for wlabel, wdir in written:
        w = wdir.resolve()
        for gdir, stage in gated:
            g = gdir.resolve()
            if w.is_relative_to(g) or g.is_relative_to(w):
                problems.append(
                    f"the sweep's {wlabel} dir {wdir} resolves onto {gdir} (equal to it, inside "
                    f"it, or containing it), which is {stage}'s COMMITTED artifact. Its sha256 "
                    "feeds corpus_id and its bytes are what `scoreboard.py verify` re-derives the "
                    "stage report from. Choose another --out.")
                break  # one collision per written dir is enough to refuse
    if record is not None:
        r = record.resolve()
        for gdir, stage in gated:
            g = gdir.resolve()
            if r == g or r.is_relative_to(g):
                problems.append(
                    f"the sweep record {record} resolves into {gdir}, {stage}'s COMMITTED "
                    "artifact — flush() would os.replace() a committed file with sweep JSON. "
                    "Choose another --record (or omit it; the default is <out>/sweep.json).")
                break
    return problems


# ══ the record ═══════════════════════════════════════════════════════════════════════════════════
@dataclass
class Step:
    """One (phase, source) pair. Append-only; `status` is what resume reads."""

    phase: str
    source: str
    status: str = "pending"
    error: str = ""
    #: The exact child command. Recorded so the operator can re-run one step by copy-paste, and so a
    #: test can assert that every extract/deps invocation carries an explicit `--out`.
    argv: list[str] = field(default_factory=list)
    rc: int | None = None
    started_at: str = ""
    finished_at: str = ""
    wall_s: float = 0.0
    #: The premise/ambient boundary — `LeanConfig.premise_prefixes`, the UNION over configured
    #: sources — this step ran under. A `deps` row recorded under a different one is not resumable;
    #: see `rerun_reason` case 1.
    boundary: list[str] = field(default_factory=list)
    #: Read from the shared JSONL after the step, per source. NEVER from SUMMARY.json — P10 caveat 15.
    records: int = 0
    ok: int = 0
    failed: int = 0
    decls: int = 0
    theorem_headers: int = 0
    counted_from: str = ""

    @property
    def key(self) -> str:
        return f"{self.phase}:{self.source}"


@dataclass(frozen=True)
class SourceYield:
    """What one source actually contributed to a shared records file."""

    records: int = 0
    ok: int = 0
    failed: int = 0
    decls: int = 0
    theorem_headers: int = 0

    @property
    def is_hole(self) -> bool:
        """Every file `ok` and not one declaration — the shape caveat 15 names.

        All 175 batteries files failed their decl dump at once while every aggregate row read PASS.
        A source that produced records and no declarations is a hole whatever the summary says, and
        `ok == 0` is a different (louder) failure that the status already carries.
        """
        return self.ok > 0 and self.decls == 0 and self.theorem_headers == 0


def count_own_names(path: Path, prefixes: Sequence[str]) -> SourceYield:
    """How many rows of a written name table come from the source's OWN module tree.

    `records` is every row, `decls` the rows whose MODULE is under one of this source's premise
    prefixes — the same `str.startswith` test `NameUniverse.is_premise` applies to the same column,
    so "own" means here exactly what it means to resolution. A table with `records > 0` and
    `decls == 0` is `is_hole` by the definition caveat 15 gave the extract phase, so the existing
    status branch names it without a new rule.

    WHY THE SWEEP RE-DERIVES WHAT `env-names` ALREADY REFUSES. The CLI check (`own_modules_in_table`,
    `scmd/lean/cli.py`) exits non-zero, which this driver already records as `failed` — but only for
    a step it RUNS. On resume, a table written before that check existed is read by nothing and its
    step keeps whatever status it was given: v3d's `leanbridge` and `flttest` are recorded `done`,
    with `rc 0`, against tables containing zero rows of their own source. Reading the artifact is
    what makes the record self-checking rather than a memory of one run's exit codes.

    Two columns, streamed — the tables run to ~550 MB and are never loaded whole.
    """
    if not path.is_file() or not prefixes:
        return SourceYield()
    pfx = tuple(prefixes)
    total = own = 0
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            total += 1
            parts = line.split("\t")
            if len(parts) > 1 and parts[1].startswith(pfx):
                own += 1
    return SourceYield(records=total, ok=total, decls=own, theorem_headers=own)


def _iter_jsonl(path: Path) -> Iterator[dict[str, Any]]:
    """Stream a JSONL file, dropping a truncated final line rather than guessing at it.

    Same rule as `scmd.lean.corpus._iter_records`: these files are written append-only by a pass that
    can be killed, so the last line is routinely half a record and that is not corruption.
    """
    if not path.is_file():
        return
    with path.open("r", encoding="utf-8") as fh:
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


def count_source_records(path: Path, source_name: str, prefixes: Sequence[str]) -> SourceYield:
    """One source's rows in a SHARED `records.jsonl` / `deps.jsonl`.

    THIS IS P10 CAVEAT 15's RULE, AND THE RULE HAS A SCAR BEHIND IT. `DumpModuleDecls.lean` projected
    `ci.isThm` — a mathlib helper (`Mathlib/Lean/Expr/Basic.lean`) reachable from every mathlib file
    and from no batteries file — so all 175 batteries files failed their decl dump at once while the
    run's aggregate measurement rows all read PASS: 8,344 files extracted, headers above bar, spans
    0. One source silently contributing zero usable blocks inside a green summary. **After extracting
    a source, read that source's `ok` count from the records, never the aggregate summary.**

    Attribution is by the `library` field where the writer emitted one, and by module prefix where it
    did not: `file_record` OMITS `library` when empty, which is exactly what keeps corpus_v2's
    `records.jsonl` byte-identical, so a single-source run has no such field to match on.

    Deduplicated by module, last record wins — `summarise`'s rule, and it matters here because resume
    appends: a module re-extracted after a kill has two lines and is one file.
    """
    pre = tuple(prefixes)
    bare = tuple(p.rstrip(".") for p in pre)
    # Only the three small numbers per module, not the record: `deps.jsonl` carries every resolved
    # dependency of every proof and holding 8,344 of those to dedupe by module is gigabytes.
    by_module: dict[str, tuple[bool, int, int]] = {}
    for rec in _iter_jsonl(path):
        module = str(rec.get("module") or rec.get("file") or "")
        if not module:
            continue
        lib = rec.get("library")
        if lib is not None:
            if str(lib) != source_name:
                continue
        elif not (module.startswith(pre) or module in bare):
            continue
        decls = rec.get("n_decls")
        if decls is None:
            decls = len(rec.get("decls") or ())
        by_module[module] = (bool(rec.get("ok")), int(decls),
                             int(rec.get("n_theorem_headers") or 0))

    rows = list(by_module.values())
    return SourceYield(records=len(rows), ok=sum(1 for ok, _, _ in rows if ok),
                       failed=sum(1 for ok, _, _ in rows if not ok),
                       decls=sum(d for _, d, _ in rows),
                       theorem_headers=sum(h for _, _, h in rows))


def load_previous(path: Path) -> dict[str, Step]:
    """The record as `{key: Step}`. A record this driver cannot parse is treated as absent.

    Deliberately forgiving in exactly one direction: an unreadable record means every step re-runs,
    and both corpus passes resume from their own JSONL, so the cost is a re-scan and never a
    duplicate extraction. The opposite default — trusting a half-written record — would skip work.
    """
    if not path.exists():
        return {}
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    out: dict[str, Step] = {}
    for row in doc.get("steps", ()):
        row = dict(row)
        row.pop("key", None)
        try:
            step = Step(**row)
        except TypeError:
            continue
        out[step.key] = step
    return out


def rerun_reason(prev: Step, boundary: Sequence[str], *, retry_failed: bool = False) -> str:
    """Why `prev` must run again, or `""` if it need not. THE WHOLE RESUME RULE, IN ONE PLACE.

    It is one function because it used to be three — `is_terminal` plus two branches of `plan_steps`
    — and they did not agree with each other or with the comment above `TERMINAL_STATUSES`, which
    claimed `zero_yield` and `no_records` were retried when the guard held them. A rule spread over
    three sites is a rule nobody can read off the code, which is how the documented semantics and the
    implemented ones diverged silently. The four cases, in the order they are decided:

    0. **A `skipped` row re-runs the moment an invocation stops skipping the source.** `--skip` is
       PER-INVOCATION INTENT, never a standing verdict: `plan_steps` consults this function only for
       sources the CURRENT invocation does not skip (a currently-skipped source takes the `--skip`
       branch first and is re-recorded `skipped` afresh), so a `skipped` status reaching here means
       the operator has stopped asking for the exclusion — and holding it would make one night's
       `--skip` a one-way door that leaves a library permanently absent from the corpus behind a
       green sweep, which is the exact shape refusal 4 exists to prevent. `--retry-failed` is not
       the key to this door and never was: it is about verdicts, and an exclusion is not a verdict.
    1. **A widened boundary re-runs a completed `deps` step.** `cmd_resolve_deps` resolves against
       `cfg.lean.premise_prefixes`, the UNION over configured sources, so a dep set is a function of
       the whole source list and not of the source being resolved: admitting one more library makes
       every mathlib theorem citing it gain dependencies. A `deps.jsonl` whose first half was
       resolved against `("Mathlib.",)` and whose second half against `("Mathlib.", "Batteries.")` is
       internally inconsistent, and no aggregate figure shows it — half its rows are missing premises
       the other half charges to a `BASE` slot. That is the real reason deps is scheduled last and
       paid for once (~99 min for mathlib alone, `deps_v3/SUMMARY.json` `wall_s = 5954.7`).
       `env-names` and `extract` are boundary-INDEPENDENT: the name table records every constant with
       its defining module and `NameUniverse.load` applies the premise/ambient split at read time,
       and extraction never consults the boundary at all.
    2. **A settled step at the right boundary does not re-run.** `done`, and only `done`: `skipped`
       shares `TERMINAL_STATUSES` with it on the exit-code axis (an excluded source must not fail
       the sweep) but is case 0's business on this one.
    3. **A step that never finished re-runs; a verdict does not, without `--retry-failed`.**
       `pending`/`running` are kills, and a kill is not a verdict. `failed`, `zero_yield` and
       `no_records` are verdicts: the child ran to completion and this driver read its output. They
       are held for `acquire.py`'s reason (a night spent re-running one broken source is a night not
       spent on the 67 that work) and they still fail the sweep every time, because they are outside
       `TERMINAL_STATUSES` — visibility and re-attempt are different axes, and only the first is what
       "`zero_yield` is NOT terminal" ever bought.

    An unknown status — a row written by a future version of this driver — falls to case 3's verdict
    branch and is held. That is the conservative direction: the alternative re-runs hours of REPL
    work on the strength of a string this code does not understand.
    """
    if prev.status == "skipped":
        return ("re-running: recorded 'skipped' by an earlier invocation's --skip, and this "
                "invocation does not skip it. --skip is per-invocation intent, not a standing "
                "verdict — a currently-skipped source never reaches this function, so being here "
                "means the operator stopped asking for the exclusion.")
    settled = prev.status in TERMINAL_STATUSES
    if settled and prev.phase == "deps" and list(prev.boundary) != list(boundary):
        return (f"re-running: recorded under boundary {list(prev.boundary)}, the configured union is "
                f"now {list(boundary)}. A deps.jsonl resolved half against each is internally "
                "inconsistent and no aggregate shows it.")
    if settled:
        return ""
    if prev.status in UNFINISHED_STATUSES:
        return (f"re-running: last status {prev.status or 'absent'!r} — the step never ran to "
                "completion, and a supervisor's kill is not a verdict. Both corpus passes resume "
                "from their own JSONL, so this costs the files that were in flight.")
    if retry_failed:
        return f"re-running: last status {prev.status!r}, re-attempted because --retry-failed is set."
    return ""


# ══ the plan ═════════════════════════════════════════════════════════════════════════════════════
def _rank(step: Step) -> tuple[int, str]:
    """Sort key: phase order first, then source. A record written by a future version of this
    driver may name a phase this one does not know, and sorting must not raise over it."""
    try:
        return (PHASES.index(step.phase), step.source)
    except ValueError:
        return (len(PHASES), f"{step.phase}:{step.source}")


def phase_argv(phase: str, source: str, paths: SweepPaths, *, host: str = "",
               workers: int = 16, python: str = sys.executable,
               population: str = "") -> list[str]:
    """The child command for one step. Every corpus pass gets an EXPLICIT `--out` and `--names`.

    Not a convenience: an `extract-corpus` with no `--out` appends into `$data_root/corpus/extract_v2`
    and a `resolve-deps` with no `--out` into `deps_v3`, which are S2's and S3's committed artifacts.
    The flags are constructed here, in one place, so there is no path through this driver that omits
    them — and they are recorded on the step so the operator can re-run one by copy-paste.

    `population` REACHES `resolve-deps` AND NOTHING ELSE. `--population elaborator` is
    GAP-RUNS-009's repair — it widens TARGETs from the source-keyword screen to the population the
    corpus build already iterates, so the 14,025 blocks that reached the builder with no deps record
    and shipped as `BASE = ∅` get one. Until S32 this driver had no such flag, so the pass could not
    be driven at all and `doc/deps-v4-escalation.md` §8 recorded it as hand-invoked.

    THE FRESH-`--out` REFUSAL IS RESTATED HERE RATHER THAN INHERITED, and that is the point of
    putting it in this function. `cmd_resolve_deps` already refuses a widened pass into an existing
    artifact; but these passes are APPEND-ONLY and their resume skips every already-done module, so
    a driver that writes the flag on the operator's behalf is the one place the operator cannot see
    it. `plan_steps`' caller checks the destination before any child runs.
    """
    if phase not in PHASE_COMMAND:
        raise ValueError(f"unknown phase {phase!r}; expected one of {list(PHASES)}")
    argv = [python, "-m", "scmd.lean.cli"]
    if host:
        argv += ["--host", host]
    argv += [PHASE_COMMAND[phase], "--source", source]
    names = str(paths.names_for(source))
    if phase == "env-names":
        argv += ["--names", names]
    elif phase == "extract":
        argv += ["--out", str(paths.extract_dir), "-w", str(workers)]
    else:
        argv += ["--out", str(paths.deps_dir), "--names", names, "-w", str(workers)]
        if population:
            argv += ["--population", population]
    return argv


def plan_steps(sources: Sequence[Any], phases: Sequence[str], paths: SweepPaths, *,
               boundary: Sequence[str], previous: dict[str, Step] | None = None,
               only: Sequence[str] = (), skip: Sequence[str] = (), limit: int = 0,
               retry_failed: bool = False, host: str = "", workers: int = 16,
               python: str = sys.executable, population: str = "") -> tuple[list[Step], list[Step]]:
    """`(to_run, already_done)`, PHASE-MAJOR: every source through phase 1, then phase 2, then 3.

    The ordering is the whole point and there is no flag that reverses it. Source-major would resolve
    the first source's deps under a boundary that is final only if no later source is ever admitted,
    and would then have to re-resolve mathlib — the 99 minutes P10 caveat 11 prices from
    `deps_v3/SUMMARY.json` rather than from fear. Within a phase, sources keep their configured order
    (mathlib first), so a window that closes early closes holding mathlib.

    `--limit` slices the flattened plan AFTER ordering, so `--limit 1 --phase all` is mathlib's
    env-names dump and not mathlib's whole pipeline. That is the conservative reading: a limit is a
    time box, and the cheapest thing that can be done next is what a time box should buy.
    """
    previous = previous or {}
    ordered = [p for p in PHASES if p in set(phases)]
    to_run: list[Step] = []
    done: list[Step] = []
    for phase in ordered:
        for src in sources:
            name = src.name
            if only and name not in only:
                continue
            step = Step(phase=phase, source=name, boundary=list(boundary))
            step.argv = phase_argv(phase, name, paths, host=host, workers=workers,
                                   python=python, population=population)
            if name in skip:
                # Recorded, not omitted: a source the operator excluded must be visible in the
                # artifact, or "68 sources, 66 rows" is a question nobody can answer later.
                step.status = "skipped"
                step.error = "excluded by --skip"
                done.append(step)
                continue
            prev = previous.get(step.key)
            if prev is not None:
                # ONE call, because the rule lives in one function now. The reason string is carried
                # onto the fresh step so `--dry-run` says why a step that reads `done` — or `failed`
                # under `--retry-failed` — is in the plan again.
                why = rerun_reason(prev, boundary, retry_failed=retry_failed)
                if not why:
                    done.append(prev)
                    continue
                step.error = why
            to_run.append(step)
    if limit:
        to_run = to_run[:limit]
    return to_run, done


# ══ execution: one child at a time, output teed, tail kept ═══════════════════════════════════════
Runner = Callable[[list[str], int], tuple[int, str]]


def child_env(base: dict[str, str] | None = None, *, toolchain_bin: Path | None = None,
              repo_root: Path = REPO_ROOT) -> dict[str, str]:
    """The environment every child gets. Three variables, each for a failure someone has already had.

    **`PYTHONPATH`** — `python -m scmd.lean.cli` is unimportable from any cwd but the repo root
    (`cd / && python -m scmd.lean.cli --help` → `ModuleNotFoundError: No module named 'scmd'`), and
    this module's own `sys.path.insert` reaches THIS interpreter only. `run_argv` also sets `cwd`,
    which is sufficient on its own today because `-m` puts the cwd on `sys.path`; `PYTHONPATH` is
    here because that is the belt, not the braces — a caller who passes its own `cwd` (a test does)
    must not thereby produce a child that cannot import the package it was told to run.

    **`PYTHONNOUSERSITE`** — a conda interpreter puts the user site AHEAD of its own site-packages
    and node1 still has the orphaned python3.13 tree the 2026-07-30 venv migration left there. Same
    line, same reason, as `scmd/pm/supervisor.py:114` and the `Makefile`.

    **`PATH`** — node1's non-interactive PATH has no `~/.elan/bin`, so `lake` resolves to nothing
    under systemd; the failure reads as a missing toolchain rather than as a missing PATH. Same line
    as `acquire.py:446`.

    Idempotent on `PYTHONPATH`, so passing an already-prepared environment back through does not
    stack duplicate entries — `run_argv` normalises whatever it is handed rather than trusting it.
    """
    env = dict(os.environ if base is None else base)
    root = str(repo_root)
    existing = [p for p in env.get("PYTHONPATH", "").split(os.pathsep) if p]
    if not existing or existing[0] != root:
        env["PYTHONPATH"] = os.pathsep.join([root, *(p for p in existing if p != root)])
    env["PYTHONNOUSERSITE"] = "1"
    if toolchain_bin is not None:
        env["PATH"] = f"{toolchain_bin}{os.pathsep}{env.get('PATH', '')}"
    return env


def run_argv(argv: list[str], timeout_s: int, *, cwd: Path = REPO_ROOT,
             env: dict[str, str] | None = None, echo: bool = True) -> tuple[int, str]:
    """Run one child to completion, returning `(rc, tail)`. Strictly one at a time.

    THE CWD DEFAULTS TO THE REPO ROOT AND THE ENVIRONMENT IS NORMALISED THROUGH `child_env`, so
    there is no path through this module that spawns a child unable to import `scmd`. `cwd=None`
    (inherit) is deliberately not expressible: under systemd the inherited cwd is whatever
    `WorkingDirectory=` says, `/` by default, and every step would fail identically in the first
    second with a `ModuleNotFoundError` in its tail.

    Output is TEED rather than captured: these run for hours under systemd and the operator's only
    window into a stuck extraction is the journal, so the child's stdout is echoed as it arrives
    while a ring buffer keeps the last `TAIL_LINES` for the record. Capturing instead would hold the
    whole stream in memory and show nothing until the end; discarding instead would leave a failed
    step with no evidence in the artifact.

    THE PIPE IS POLLED RATHER THAN ITERATED, and that is the difference between a timeout that works
    and one that reads as if it does. `for line in proc.stdout` only reaches a deadline check when a
    line arrives, so the exact failure a timeout exists for — a REPL wedged with no output, which is
    what a hung `import Mathlib` looks like — would wait forever while the code appeared to guard
    against it. `select` with a one-second tick checks the clock whether or not the child speaks.

    `terminate` reaches this child, not the REPL workers it spawned; those are reaped by `ReplPool`
    at the next start, which is also why a `SIGKILL` to the sweep is survivable — both passes resume
    from their own JSONL.
    """
    import selectors

    tail: deque[str] = deque(maxlen=TAIL_LINES)
    deadline = time.monotonic() + timeout_s if timeout_s else None
    proc = subprocess.Popen(argv, cwd=str(cwd), env=child_env(env),
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    assert proc.stdout is not None
    timed_out = False
    pending = ""

    def take(text: str, *, last: bool = False) -> None:
        nonlocal pending
        pending += text
        lines = pending.split("\n")
        pending = "" if last else lines.pop()
        for ln in lines:
            tail.append(ln)
        if echo and lines:
            print("\n".join(lines), flush=True)

    sel = selectors.DefaultSelector()
    sel.register(proc.stdout, selectors.EVENT_READ)
    try:
        while True:
            if deadline is not None and time.monotonic() > deadline:
                timed_out = True
                break
            if not sel.select(timeout=1.0):
                if proc.poll() is not None:
                    break
                continue
            chunk = os.read(proc.stdout.fileno(), 65_536)
            if not chunk:
                break
            take(chunk.decode("utf-8", errors="replace"))
    finally:
        sel.close()
        if timed_out:
            proc.terminate()
            try:
                proc.wait(timeout=60)
            except subprocess.TimeoutExpired:
                proc.kill()
        take("", last=True)
        proc.stdout.close()
        rc = proc.wait()
    if timed_out:
        return 124, f"timeout after {timeout_s}s: {' '.join(argv)}\n" + "\n".join(tail)
    return rc, "\n".join(tail)


class SweepLock:
    """`flock(LOCK_EX | LOCK_NB)` on `<out>/sweep.lock` — the across-sources exclusion.

    `[S21].do_not_proceed_if` refuses extraction concurrent across pins: two mathlib revisions are
    ~5.8 GB of oleans EACH and do not share a page, and 16 verification workers already killed node1
    once at `anon-rss 8.3 GB` (the S15 lesson, one module along). The serial loop below guarantees
    this WITHIN one sweep; nothing but a lock guarantees it between two, and a supervisor starting a
    follow-on queue before the first drains is precisely how that happens.

    Non-blocking on purpose, the same choice `GpuLease` makes: the loser REFUSES immediately with a
    message naming the holder rather than waiting, because a sweep that queues silently behind
    another one looks identical to a sweep that is running.
    """

    def __init__(self, path: Path) -> None:
        self.path = path
        self._fd: int | None = None

    def __enter__(self) -> SweepLock:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(str(self.path), os.O_RDWR | os.O_CREAT, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            held = ""
            try:
                held = self.path.read_text(encoding="utf-8").strip()
            except OSError:
                pass
            raise SystemExit(
                f"REFUSED: another sweep holds {self.path}" + (f" ({held})" if held else "") +
                ". [S21] forbids extraction concurrent across pins — two mathlib revisions are "
                "~5.8 GB of oleans each and do not share a page. Wait for it, or point --out "
                "somewhere else and understand that the card and the RAM are still shared.")
        os.ftruncate(fd, 0)
        os.write(fd, f"pid {os.getpid()} since {_now()}\n".encode())
        self._fd = fd
        return self

    def __exit__(self, *exc: object) -> None:
        if self._fd is not None:
            fcntl.flock(self._fd, fcntl.LOCK_UN)
            os.close(self._fd)
            self._fd = None


def execute(to_run: list[Step], records: dict[str, Step], paths: SweepPaths,
            source_prefixes: dict[str, tuple[str, ...]], *, flush: Callable[[], None],
            runner: Runner = run_argv, timeouts: dict[str, int] | None = None,
            echo: bool = True) -> list[Step]:
    """The loop. ONE child at a time, `flush()` after every step, never a raise.

    Serial is not an implementation detail here: `[S21]`'s stop clause forbids extraction concurrent
    across pins, so there is no worker pool, no `ThreadPoolExecutor` and no second `Popen` — the next
    child is spawned only after `runner` has returned for the previous one. The pool's own `-w`
    workers inside a single child are a different thing entirely: one workspace, one olean set.

    `flush()` is called before AND after each step, so a kill mid-extraction leaves a `running` row
    naming what was in flight rather than a record that ends at the last success.
    """
    timeouts = timeouts or PHASE_TIMEOUT_S
    for i, step in enumerate(to_run, 1):
        step.status = "running"
        step.started_at = _now()
        records[step.key] = step
        flush()
        if echo:
            print(f"\n[{i}/{len(to_run)}] {step.phase} · {step.source}\n"
                  f"      {' '.join(step.argv)}", flush=True)
        t0 = time.perf_counter()
        try:
            rc, tail = runner(step.argv, timeouts.get(step.phase, 3_600))
        except Exception as exc:                            # noqa: BLE001 — status, not a raise
            rc, tail = -1, f"{type(exc).__name__}: {exc}"
        step.wall_s = round(time.perf_counter() - t0, 2)
        step.finished_at = _now()
        step.rc = rc

        if step.phase in ("extract", "deps"):
            # P10 caveat 15: the per-source ok count comes from the RECORDS, never from SUMMARY.json.
            name = "records.jsonl" if step.phase == "extract" else "deps.jsonl"
            src_file = paths.out_dir_for(step.phase) / name
            y = count_source_records(src_file, step.source,
                                     source_prefixes.get(step.source, ()))
            step.records, step.ok, step.failed = y.records, y.ok, y.failed
            step.decls, step.theorem_headers = y.decls, y.theorem_headers
            step.counted_from = str(src_file)
        else:
            # AN env-names STEP IS COUNTED FROM ITS TABLE, for the same reason caveat 15 gave for
            # counting extract from the records: the pass's exit code is a memory of one run, and
            # the artifact is the thing the next phase actually reads. Before this, every
            # `env-names` step with `rc == 0` fell through to `done` with all five counters zero,
            # which is how v3d recorded `leanbridge` and `flttest` as successes against tables
            # holding not one row of their own source.
            src_file = paths.names_for(step.source)
            y = count_own_names(src_file, source_prefixes.get(step.source, ()))
            step.records, step.ok = y.records, y.ok
            step.decls, step.theorem_headers = y.decls, y.theorem_headers
            step.counted_from = str(src_file)

        if rc != 0:
            step.status = "failed"
            step.error = tail[-2000:]
        elif step.phase != "env-names" and y.records == 0:
            step.status = "no_records"
            step.error = (f"rc=0 and {step.counted_from} holds no row for {step.source!r}. A pass "
                          "that enumerated zero files exits 0 — check the source's module_root.")
        elif y.is_hole:
            # THE CAVEAT-15 SHAPE, and it exits non-zero rather than warning. All 175 batteries files
            # failed their decl dump at once while every aggregate row read PASS; a source that
            # produced records and not one declaration is a hole whatever the summary says.
            step.status = "zero_yield"
            step.error = (
                (f"the name table at {step.counted_from} has {y.records} rows and ZERO from this "
                 "source's own modules. The import reported success against an environment that "
                 "does not contain the source — `import Lean` resolves, so the `#check Nat` probe "
                 "passes whatever happened to the source's own modules. Every citation this source "
                 "makes would resolve to nothing, and `sufficiency_frac` would still read 1.0."
                 ) if step.phase == "env-names" else
                (f"{y.ok} of {y.records} rows ok and ZERO declarations. P10 caveat 15: a dump "
                 "snippet that assumes anything beyond core Lean fails for a whole source at once, "
                 "inside a green aggregate."))
        else:
            step.status = "done"
            step.error = ""
        records[step.key] = step
        flush()
        if echo:
            extra = (f"  rows {step.records}  own-module {step.decls}"
                     if step.phase == "env-names" else
                     f"  records {step.records} (ok {step.ok}, failed {step.failed})  "
                     f"decls {step.decls}")
            print(f"      {step.status.upper()} in {step.wall_s:.1f}s{extra}", flush=True)
    return to_run


# ══ the driver ═══════════════════════════════════════════════════════════════════════════════════
def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    # REQUIRED, no default. See `refuse_gated_out_dirs`: the CLI's own defaults are S2's and S3's
    # committed artifacts, so a driver with a default --out is a driver that can corrupt them.
    ap.add_argument("--out", type=Path, required=True,
                    help="artifact root. Writes <out>/{extract,deps,names}/ and <out>/sweep.json. "
                         "MANDATORY: without an explicit --out the CLI appends into "
                         "$data_root/corpus/{extract_v2,deps_v3}, which are S2's and S3's committed "
                         "gated artifacts")
    ap.add_argument("--population", default="", choices=("", *sorted(TARGET_POPULATIONS)),
                    help="TARGET population for the `deps` phase; passed to `resolve-deps` and "
                         "ignored by the other two. `elaborator` is GAP-RUNS-009's repair — it "
                         "widens from the source-keyword screen to the population the corpus build "
                         "already iterates, so blocks that reached the builder with no deps record "
                         "and shipped as `BASE = the empty set` get one. A WIDENED PASS MUST WRITE "
                         "A FRESH --out and this driver refuses otherwise, before any child runs")
    ap.add_argument("--phase", nargs="+", required=True, choices=(*PHASES, "all"),
                    help="which passes to run. Runs PHASE-MAJOR whatever the order given: every "
                         "source through env-names, then extract, then deps. Required rather than "
                         "defaulted because running deps is a decision that the source list is "
                         "FINAL — the boundary is a union, so a later source re-resolves mathlib")
    ap.add_argument("--record", type=Path, default=None,
                    help="append-only sweep record (default <out>/sweep.json)")
    ap.add_argument("--host", default="", help="host config to resolve sources and data_root through")
    ap.add_argument("-w", "--workers", type=int, default=16,
                    help="pool size handed to each corpus pass. 16 is the CORPUS pool figure "
                         "(15.09x at 24, ~0.74 GB marginal Pss each); the 8-worker rule from S15 is "
                         "about VERIFICATION workers, which retain every header env they elaborate")
    ap.add_argument("--only", nargs="*", default=[], help="run only these source names")
    ap.add_argument("--skip", nargs="*", default=[],
                    help="skip these source names FOR THIS INVOCATION, recorded as 'skipped'. Not a "
                         "standing verdict: a later invocation that stops naming a source re-plans "
                         "it automatically, with no --retry-failed needed")
    ap.add_argument("--limit", type=int, default=0,
                    help="run only the first N steps of the ordered plan (0 = all)")
    ap.add_argument("--retry-failed", action="store_true",
                    help="re-attempt steps whose last status was a VERDICT — failed, zero_yield or "
                         "no_records. Steps that never finished (pending, running) always re-run, "
                         "and a step recorded 'skipped' re-runs as soon as an invocation stops "
                         "naming it in --skip (an exclusion is per-invocation intent, not a verdict "
                         "this flag has to reopen); this flag is only about the ones where the "
                         "child did run to completion")
    ap.add_argument("--timeout-s", type=int, default=0,
                    help="override the per-phase wall-clock ceiling for every step")
    ap.add_argument("--dry-run", action="store_true", help="print the ordered plan and stop")
    args = ap.parse_args(argv)

    phases = list(PHASES) if "all" in args.phase else [p for p in PHASES if p in set(args.phase)]

    from scmd.common.paths import load_host_config

    cfg = load_host_config(args.host or None)
    # `LeanConfig.sources` SYNTHESIZES the one-source mathlib case from the scalars when a host TOML
    # declares no `[[lean.sources]]`, so this is empty only on a host with no Lean at all. A short
    # plan is therefore "the admitted list has not reached the config yet", not "sources were
    # skipped" — see the module docstring. Refused rather than reported as a clean sweep of nothing.
    sources = list(cfg.lean.sources)
    if not sources:
        print(f"host {cfg.name!r} configures no [[lean.sources]] and synthesizes none (no Lean "
              "scalars either). Nothing to sweep.", file=sys.stderr)
        return 2

    paths = SweepPaths.under(args.out)
    record_path = args.record or (args.out / "sweep.json")
    problems = refuse_gated_out_dirs(args.out, paths, cfg.corpus_root, record=record_path)
    if problems:
        for p in problems:
            print(f"REFUSED: {p}", file=sys.stderr)
        return 2

    # The UNION over configured sources, which is what `cmd_resolve_deps` resolves against. Recorded
    # on every step so a deps row taken under a narrower boundary is re-run rather than resumed.
    boundary = list(cfg.lean.premise_prefixes)
    previous = load_previous(record_path)
    # A WIDENED POPULATION MUST WRITE A FRESH ARTIFACT, AND THE DRIVER CHECKS IT BEFORE ANY CHILD
    # RUNS. `cmd_resolve_deps` refuses this too, but per-child and after the first one has already
    # appended: these passes are append-only and their resume skips every already-done module, so a
    # widened pass into a populated `deps/` would silently produce a HALF-widened artifact whose
    # `deps.jsonl` nobody could interpret. The one place the operator cannot see the flag is the
    # driver that writes it for them, which is why the refusal is restated rather than inherited.
    if args.population and args.population != DEFAULT_TARGET_POPULATION:
        existing = paths.deps_dir / "deps.jsonl"
        if existing.exists() and existing.stat().st_size:
            print(f"REFUSED: --population {args.population} widens the TARGET population, and "
                  f"{existing} already holds {existing.stat().st_size:,} bytes resolved under a "
                  f"different one.\n  These passes append and their resume skips done modules, so "
                  f"this would produce a half-widened artifact. Point --out at a fresh directory "
                  f"(deps_v4), which is also what keeps deps_v3/v3d re-derivable as committed "
                  f"evidence.", file=sys.stderr)
            return 2

    to_run, done = plan_steps(sources, phases, paths, boundary=boundary, previous=previous,
                              only=args.only, skip=args.skip, limit=args.limit,
                              retry_failed=args.retry_failed, host=args.host,
                              workers=args.workers, population=args.population)

    print(f"host {cfg.name}  ·  sources {len(sources)}  ·  phases {phases}\n"
          f"boundary (union, {len(boundary)} prefixes): {boundary}\n"
          f"out {args.out}  ·  record {record_path}\n"
          f"already recorded {len(previous)}  ·  to run now {len(to_run)}")
    for i, s in enumerate(to_run, 1):
        print(f"  {i:>3}. {s.phase:<9} {s.source}" + (f"   [{s.error}]" if s.error else ""))
    if args.dry_run:
        for s in to_run:
            print(f"\n# {s.phase} · {s.source}\n{' '.join(s.argv)}")
        return 0

    records: dict[str, Step] = dict(previous)
    for s in done:
        records.setdefault(s.key, s)

    def flush() -> None:
        rows = sorted(records.values(), key=_rank)
        payload = {
            "schema": 1,
            "host": cfg.name,
            "phases": phases,
            "boundary": boundary,
            "out": str(args.out),
            "workers": args.workers,
            "counts": {st: sum(1 for r in rows if r.status == st)
                       for st in sorted({r.status for r in rows})},
            "steps": [asdict(r) for r in rows],
        }
        record_path.parent.mkdir(parents=True, exist_ok=True)
        # tmp + replace, because the supervisor kills this at `until` and a record truncated
        # mid-write is a record `load_previous` throws away — i.e. a whole night re-planned.
        tmp = record_path.with_suffix(record_path.suffix + ".tmp")
        tmp.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        os.replace(tmp, record_path)

    env = child_env(toolchain_bin=cfg.lean.toolchain_bin)
    prefixes = {s.name: tuple(s.prefixes) for s in sources}
    timeouts = ({p: args.timeout_s for p in PHASES} if args.timeout_s else dict(PHASE_TIMEOUT_S))

    # THE LOCK IS TAKEN BEFORE ANYTHING IS WRITTEN, and the ordering is the fix rather than the
    # style. `flush()` used to run first, so a second sweep aimed at the same `--out` rewrote
    # `<out>/sweep.json` from ITS OWN plan — a snapshot in which every step the running sweep had
    # already completed reads `pending` — and only then hit the lock and refused. The loser therefore
    # destroyed the winner's checkpoint on its way out, and the winner writes the file again only at
    # its next step boundary, so a kill in that window loses the whole record. Nothing under `--out`
    # is created or touched until this process owns the lock.
    with SweepLock(args.out / "sweep.lock"):
        for d in (paths.extract_dir, paths.deps_dir, paths.names_dir):
            d.mkdir(parents=True, exist_ok=True)
        flush()
        # `cwd` is passed explicitly even though `run_argv` defaults to it: this is the call that
        # runs every child under systemd, and the one place a reader looks to check they can import
        # `scmd` at all.
        execute(to_run, records, paths, prefixes, flush=flush,
                runner=lambda a, t: run_argv(a, t, cwd=REPO_ROOT, env=env), timeouts=timeouts)

    rows = sorted(records.values(), key=_rank)
    bad = [r for r in rows if r.status not in TERMINAL_STATUSES]
    print(f"\ndone {sum(1 for r in rows if r.status == 'done')}  ·  "
          f"skipped {sum(1 for r in rows if r.status == 'skipped')}  ·  not done {len(bad)}")
    for r in bad:
        print(f"  {r.status.upper():<10} {r.phase:<9} {r.source}: "
              f"{(r.error.splitlines() or [''])[-1][:150]}")
    print(f"record: {record_path}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
