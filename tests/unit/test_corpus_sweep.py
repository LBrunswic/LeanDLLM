"""`tools/corpus/sweep_sources.py` — the per-source pipeline driver, exercised with a fake runner.

WHY A FAKE RUNNER RATHER THAN A FAKE CLI
────────────────────────────────────────
Three of this driver's four refusals are about things it must NOT do — never append to a gated
artifact, never spawn two workspaces at once, never call a source done on an aggregate — and a
negative is only testable if the thing it forbids is observable. So `execute` takes its child-process
runner as a parameter and every test here injects one that records what it was asked to run and in
what order. The S16 pre-flight paid for the other version of this lesson once already
(`EvalHarness._draw`'s `getattr(obj, "attr", None)` guard SKIPPED and read exactly like a success):
a control that cannot fire is indistinguishable from one that passed.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest

from scmd.common.paths import CorpusSource

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "corpus"))
import sweep_sources as sw  # noqa: E402


def _src(name: str, subdir: str, root: Path = Path("/w")) -> CorpusSource:
    return CorpusSource(name=name, library_root=root, package_root=root / name, subdir=subdir,
                        rev="0" * 40, toolchain="leanprover/lean4:v4.31.0")


MATHLIB = _src("mathlib", "Mathlib")
BATTERIES = _src("batteries", "Batteries")
BOUNDARY = ["Mathlib.", "Batteries."]


@dataclass(frozen=True)
class _FakeLean:
    """Enough of `LeanConfig` for `main`: the source list, the union boundary and the elan path.

    A stand-in rather than a real host TOML because the two properties under test — where the child
    is spawned and when the lock is taken — are host-independent, and loading `node1.toml` off this
    machine would refuse for a reason that has nothing to do with either.
    """

    toolchain_bin: Path
    sources: tuple[CorpusSource, ...] = (MATHLIB, BATTERIES)

    @property
    def premise_prefixes(self) -> tuple[str, ...]:
        return tuple(BOUNDARY)


@dataclass(frozen=True)
class _FakeCfg:
    root: Path
    name: str = "testhost"

    @property
    def data_root(self) -> Path:
        return self.root / "data"

    @property
    def corpus_root(self) -> Path:
        return self.data_root / "corpus"

    @property
    def lean(self) -> _FakeLean:
        return _FakeLean(toolchain_bin=self.root / "elan")


class FakeRunner:
    """A child-process stand-in that records overlap, order and the exact argv.

    `enter`/`exit` are appended around every call, so a driver that ever spawned two children would
    produce a non-nested event sequence — which is the only direct evidence that
    `[S21].do_not_proceed_if`'s across-pins clause is obeyed by construction rather than by comment.
    """

    def __init__(self, rc: int = 0, on_call=None) -> None:
        self.events: list[tuple[str, str]] = []
        self.calls: list[list[str]] = []
        self.rc = rc
        self.on_call = on_call
        self.live = 0
        self.max_live = 0

    def __call__(self, argv: list[str], timeout_s: int) -> tuple[int, str]:
        key = f"{argv[argv.index('--source') + 1]}/{argv[3]}"
        self.live += 1
        self.max_live = max(self.max_live, self.live)
        self.events.append(("enter", key))
        self.calls.append(list(argv))
        rc = self.rc
        if self.on_call is not None:
            rc = self.on_call(argv)
        self.events.append(("exit", key))
        self.live -= 1
        return rc, "fake output"


def _run(to_run, paths, *, prefixes=None, runner=None, records=None):
    records = records if records is not None else {}
    runner = runner or FakeRunner()
    sw.execute(to_run, records, paths,
               prefixes if prefixes is not None else {"mathlib": ("Mathlib.",),
                                                      "batteries": ("Batteries.",)},
               flush=lambda: None, runner=runner, echo=False)
    return records, runner


# ══ --out is mandatory, and may not be a gated artifact ══════════════════════════════════════════
def test_the_driver_cannot_be_invoked_without_an_out_dir(capsys):
    """Requirement 1 at the argparse layer: there is no default, so there is no silent path.

    An `extract-corpus` with no `--out` appends into `$data_root/corpus/extract_v2` and a
    `resolve-deps` with no `--out` into `deps_v3` — S2's and S3's committed artifacts, whose sha256
    feeds `corpus_id` and from whose bytes `scoreboard.py verify` re-derives both stage reports.
    """
    with pytest.raises(SystemExit) as e:
        sw.main(["--phase", "extract"])
    assert e.value.code == 2
    assert "--out" in capsys.readouterr().err


def test_an_out_dir_that_resolves_onto_the_committed_extract_or_deps_artifact_is_refused(tmp_path):
    """The second half of requirement 1: the flag exists, so it can be pointed at the wrong place.

    Refusing by identity rather than trusting the operator, because the failure is SILENT — both
    passes are append-only and their resume would then skip every already-done module, leaving a
    half-widened artifact behind two green stage reports.
    """
    from scmd.lean.corpus import DEPS_DIR, EXTRACT_DIR

    corpus_root = tmp_path / "corpus"
    ok = sw.SweepPaths.under(tmp_path / "v3")
    assert sw.refuse_gated_out_dirs(tmp_path / "v3", ok, corpus_root) == []

    bad = sw.SweepPaths(extract_dir=corpus_root / EXTRACT_DIR, deps_dir=corpus_root / DEPS_DIR,
                        names_dir=tmp_path / "names")
    problems = sw.refuse_gated_out_dirs(tmp_path / "elsewhere", bad, corpus_root)
    assert len(problems) == 2
    assert any(EXTRACT_DIR in p for p in problems) and any(DEPS_DIR in p for p in problems)


def test_the_explicit_names_flag_is_what_keeps_mathlib_off_the_historic_table(tmp_path):
    """THE REFUSAL THAT WAS REMOVED, REPLACED BY THE MECHANISM THAT ACTUALLY HOLDS.

    `refuse_gated_out_dirs` used to compare `<out>/names/env_names_v1.tsv` against the historic
    `$data_root/lean/env_names_v1.tsv` and refuse on equality. That limb was unreachable in both
    factors — `names_for` can only emit `env_names_v1.<source>.tsv`, and `SweepPaths.under` can only
    place it under `<out>/names` — so it read as a guard while guarding nothing, the
    `EvalHarness._draw` shape from the S16 pre-flight.

    What holds is `_env_names_path`'s FIRST line: an explicit `--names` wins, and without one
    `--source mathlib` is handed the historic filename back. So the property is asserted against the
    CLI's own function rather than against another expression of this driver's — the answer the child
    would compute if `phase_argv` omitted the flag is exactly what must not be written to.
    """
    from argparse import Namespace

    from scmd.lean import cli

    class _Cfg:
        data_root = tmp_path / "data"

    historic = cli._env_names_path(Namespace(names=""), _Cfg(), "mathlib")
    assert historic.name == "env_names_v1.tsv", "the CLI default for mathlib is the historic table"

    paths = sw.SweepPaths.under(tmp_path / "v3")
    for phase in ("env-names", "deps"):
        argv = sw.phase_argv(phase, "mathlib", paths)
        assert "--names" in argv, f"{phase} must not let the CLI choose the name table"
        chosen = Path(argv[argv.index("--names") + 1])
        assert chosen != historic
        assert chosen == paths.names_for("mathlib")
        # And the flag is honoured by the function the child will call, so this is end to end.
        assert cli._env_names_path(Namespace(names=str(chosen)), _Cfg(), "mathlib") == chosen


def test_every_extract_and_deps_invocation_carries_an_explicit_out(tmp_path):
    """Constructed in one place so no path through the driver can omit it — including `--names`,
    which is what keeps `resolve-deps` off the historic mathlib table."""
    paths = sw.SweepPaths.under(tmp_path)
    to_run, _ = sw.plan_steps([MATHLIB, BATTERIES], sw.PHASES, paths, boundary=BOUNDARY)

    assert len(to_run) == 6
    for step in to_run:
        assert "--source" in step.argv and step.source in step.argv
        if step.phase in ("extract", "deps"):
            out = step.argv[step.argv.index("--out") + 1]
            assert out == str(paths.out_dir_for(step.phase))
        if step.phase in ("env-names", "deps"):
            names = step.argv[step.argv.index("--names") + 1]
            assert names == str(paths.names_for(step.source))
            assert Path(names).name != "env_names_v1.tsv", "mathlib must not reclaim the historic path"


# ══ one workspace at a time ══════════════════════════════════════════════════════════════════════
def test_sources_are_processed_strictly_serially_and_never_two_at_once(tmp_path):
    """`[S21].do_not_proceed_if`: two mathlib revisions are ~5.8 GB of oleans EACH and share no page.

    The evidence is the event sequence — every `enter` is immediately followed by its own `exit`, so
    no second child was ever spawned while one was live. A pool, a thread or a bare `Popen` that
    forgot to wait would all break this and nothing else in the suite would notice.
    """
    paths = sw.SweepPaths.under(tmp_path)
    to_run, _ = sw.plan_steps([MATHLIB, BATTERIES], ["extract"], paths, boundary=BOUNDARY)
    _, runner = _run(to_run, paths)

    assert runner.max_live == 1
    kinds = [k for k, _ in runner.events]
    assert kinds == ["enter", "exit"] * len(to_run), runner.events
    assert [k for _, k in runner.events[::2]] == ["mathlib/extract-corpus", "batteries/extract-corpus"]


def test_the_plan_is_phase_major_so_deps_runs_last_for_every_source(tmp_path):
    """Deps is a function of the FINAL source list, not of the source being resolved.

    `cmd_resolve_deps` resolves against `cfg.lean.premise_prefixes`, the UNION over configured
    sources, so admitting one more library makes every mathlib theorem citing it gain dependencies.
    Source-major would resolve mathlib's deps before the list was final and pay the ~99 minutes
    `deps_v3/SUMMARY.json` prices (`wall_s = 5954.7`, 8,169 files, 16 workers) a second time.
    """
    paths = sw.SweepPaths.under(tmp_path)
    to_run, _ = sw.plan_steps([MATHLIB, BATTERIES], ["deps", "extract", "env-names"], paths,
                              boundary=BOUNDARY)

    assert [(s.phase, s.source) for s in to_run] == [
        ("env-names", "mathlib"), ("env-names", "batteries"),
        ("extract", "mathlib"), ("extract", "batteries"),
        ("deps", "mathlib"), ("deps", "batteries"),
    ], "the argument order must not reorder the phases"


# ══ resume ═══════════════════════════════════════════════════════════════════════════════════════
def test_resume_skips_a_source_whose_step_is_already_terminal(tmp_path):
    """Requirement 3. The record is the checkpoint, and it is keyed by (phase, source)."""
    paths = sw.SweepPaths.under(tmp_path)
    previous = {"extract:mathlib": sw.Step(phase="extract", source="mathlib", status="done",
                                           boundary=list(BOUNDARY))}
    to_run, done = sw.plan_steps([MATHLIB, BATTERIES], ["extract"], paths, boundary=BOUNDARY,
                                 previous=previous)

    assert [s.source for s in to_run] == ["batteries"]
    assert [s.source for s in done] == ["mathlib"]


def test_a_step_killed_mid_flight_is_recorded_running_and_is_retried(tmp_path):
    """The supervisor kills this at `until`, so `running` must not read as a verdict.

    Safe to retry because both corpus passes resume from their own JSONL — `records.jsonl` IS the
    checkpoint — so a re-run costs the files that were in flight and nothing else.
    """
    paths = sw.SweepPaths.under(tmp_path)
    previous = {"extract:mathlib": sw.Step(phase="extract", source="mathlib", status="running",
                                           boundary=list(BOUNDARY))}
    to_run, _ = sw.plan_steps([MATHLIB], ["extract"], paths, boundary=BOUNDARY, previous=previous)
    assert [s.source for s in to_run] == ["mathlib"]

    # And the row is written BEFORE the child starts, so a kill leaves the in-flight step named.
    seen: list[str] = []
    records: dict[str, sw.Step] = {}
    to_run, _ = sw.plan_steps([MATHLIB], ["extract"], paths, boundary=BOUNDARY)
    sw.execute(to_run, records, paths, {"mathlib": ("Mathlib.",)},
               flush=lambda: seen.append(records["extract:mathlib"].status),
               runner=FakeRunner(), echo=False)
    assert seen[0] == "running", "a flush before the child means a kill records what was in flight"


@pytest.mark.parametrize("status", ["failed", "zero_yield", "no_records"])
def test_every_recorded_verdict_is_held_until_retry_failed_not_only_the_failed_one(tmp_path, status):
    """THE DOCUMENTED SEMANTICS AND THE IMPLEMENTED ONES DISAGREED, AND THIS IS THE SEAM.

    `TERMINAL_STATUSES`' comment read "everything else — including `zero_yield` and `running` — is
    retried", while `plan_steps` guarded on `prev.status not in ('pending','running')`: so
    `zero_yield`, `no_records` AND `failed` were all held, and only `failed` was ever tested. The
    code was right and the comment was wrong — `acquire.py`'s rule is that a night spent re-running
    one broken source is a night not spent on the 67 that work, and `--retry-failed` is the door.
    This parametrisation is the fix for the weaker predecessor, which asserted the rule for `failed`
    alone under a name that claimed the rule.

    Being HELD is not being accepted: the second half asserts the row still fails the sweep, which
    is the property `zero_yield`'s absence from `TERMINAL_STATUSES` actually buys.
    """
    paths = sw.SweepPaths.under(tmp_path)
    previous = {"extract:mathlib": sw.Step(phase="extract", source="mathlib", status=status,
                                           boundary=list(BOUNDARY))}
    to_run, done = sw.plan_steps([MATHLIB], ["extract"], paths, boundary=BOUNDARY, previous=previous)
    assert to_run == [] and [s.status for s in done] == [status]

    to_run, _ = sw.plan_steps([MATHLIB], ["extract"], paths, boundary=BOUNDARY, previous=previous,
                              retry_failed=True)
    assert [s.source for s in to_run] == ["mathlib"]
    assert "--retry-failed" in to_run[0].error, "the plan listing must say why it is back"

    assert status not in sw.TERMINAL_STATUSES, (
        "held is not settled: a verdict outside TERMINAL_STATUSES keeps main's exit code non-zero "
        "and keeps the row printed by name on every subsequent run")


def test_an_unknown_status_from_a_future_driver_is_held_rather_than_re_run(tmp_path):
    """The conservative direction, and it has to be chosen rather than fallen into.

    A record written by a later version of this driver can name a status this one does not know.
    Re-running it would spend hours of REPL time on the strength of a string this code cannot read;
    holding it costs a `--retry-failed`. `rerun_reason`'s last branch is what decides this, so it is
    asserted directly as well as through the plan.
    """
    paths = sw.SweepPaths.under(tmp_path)
    prev = sw.Step(phase="extract", source="mathlib", status="quarantined", boundary=list(BOUNDARY))
    assert sw.rerun_reason(prev, BOUNDARY) == ""
    assert sw.rerun_reason(prev, BOUNDARY, retry_failed=True) != ""
    to_run, done = sw.plan_steps([MATHLIB], ["extract"], paths, boundary=BOUNDARY,
                                 previous={"extract:mathlib": prev})
    assert to_run == [] and [s.status for s in done] == ["quarantined"]


def test_a_step_with_no_recorded_status_at_all_re_runs(tmp_path):
    """`UNFINISHED_STATUSES` carries `""` deliberately: a row whose `status` key was lost, or written
    empty, never ran to completion and must not be mistaken for a verdict this driver should respect.
    """
    prev = sw.Step(phase="extract", source="mathlib", status="", boundary=list(BOUNDARY))
    assert "never ran to completion" in sw.rerun_reason(prev, BOUNDARY)


def test_a_deps_step_recorded_under_a_narrower_boundary_is_re_run_not_resumed(tmp_path):
    """THE ONE THAT CANNOT BE CAUGHT LATER, one layer down from `[S21]`'s stop clause.

    A `deps.jsonl` whose first half was resolved against `("Mathlib.",)` and whose second half
    against `("Mathlib.", "Batteries.")` is internally inconsistent: half its rows are missing
    premises the other half charges to a `BASE` slot, and no aggregate figure shows it. `extract` and
    `env-names` are boundary-independent — the name table records every constant with its module and
    the premise/ambient split is applied by `NameUniverse.load` at read time — so only deps re-runs.
    """
    paths = sw.SweepPaths.under(tmp_path)
    previous = {
        "extract:mathlib": sw.Step(phase="extract", source="mathlib", status="done",
                                   boundary=["Mathlib."]),
        "deps:mathlib": sw.Step(phase="deps", source="mathlib", status="done",
                                boundary=["Mathlib."]),
    }
    to_run, done = sw.plan_steps([MATHLIB], ["extract", "deps"], paths, boundary=BOUNDARY,
                                 previous=previous)

    assert [(s.phase, s.source) for s in to_run] == [("deps", "mathlib")]
    assert [(s.phase, s.source) for s in done] == [("extract", "mathlib")]
    assert "boundary" in to_run[0].error and "Batteries." in to_run[0].error

    # Unchanged boundary: nothing re-runs. Asserted so the rule cannot degenerate into "always".
    unchanged = {k: sw.Step(**{**vars(v), "boundary": list(BOUNDARY)}) for k, v in previous.items()}
    assert sw.plan_steps([MATHLIB], ["extract", "deps"], paths, boundary=BOUNDARY,
                         previous=unchanged)[0] == []


def test_an_unreadable_record_replans_everything_rather_than_skipping_work(tmp_path):
    """Forgiving in exactly one direction. Both passes resume from their own JSONL, so the cost of
    distrusting a half-written record is a re-scan; the cost of trusting one is skipped work."""
    p = tmp_path / "sweep.json"
    p.write_text('{"steps": [{"phase": "extract"', encoding="utf-8")
    assert sw.load_previous(p) == {}
    assert sw.load_previous(tmp_path / "absent.json") == {}


def test_the_record_round_trips_through_the_dataclass(tmp_path):
    """Resume reads what the driver wrote, so the two shapes have to be the same one."""
    from dataclasses import asdict

    step = sw.Step(phase="deps", source="batteries", status="done", boundary=list(BOUNDARY),
                   records=175, ok=175, decls=1_933)
    p = tmp_path / "sweep.json"
    p.write_text(json.dumps({"steps": [asdict(step)]}), encoding="utf-8")
    got = sw.load_previous(p)
    assert list(got) == ["deps:batteries"]
    assert got["deps:batteries"] == step


# ══ the ok count comes from the records, never from SUMMARY.json ═════════════════════════════════
def _records(path: Path, rows: list[dict]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


def test_the_ok_count_is_read_per_source_from_the_records_and_not_from_the_summary(tmp_path):
    """P10 CAVEAT 15, AND THIS IS THE SCAR. `DumpModuleDecls.lean` projected `ci.isThm`, a mathlib
    helper reachable from every mathlib file and from no batteries file, so all 175 batteries files
    failed their decl dump at once while every aggregate row read PASS — 8,344 files extracted,
    headers above bar, spans 0. A source-shaped hole hides inside corpus-shaped totals.

    The fixture reproduces that shape: a green `SUMMARY.json` beside records in which one source's
    rows carry no declarations at all. The count must come from the records.
    """
    out = tmp_path / "extract"
    _records(out / "records.jsonl", [
        {"module": "Mathlib.A", "library": "mathlib", "ok": True, "n_decls": 12,
         "n_theorem_headers": 9},
        {"module": "Mathlib.B", "library": "mathlib", "ok": True, "n_decls": 7,
         "n_theorem_headers": 5},
        {"module": "Batteries.A", "library": "batteries", "ok": True, "n_decls": 0,
         "n_theorem_headers": 0},
    ])
    (out / "SUMMARY.json").write_text(json.dumps(
        {"summary": {"n_files": 3, "n_ok": 3}, "measurements": [{"verdict": "pass"}]}), "utf-8")

    m = sw.count_source_records(out / "records.jsonl", "mathlib", ("Mathlib.",))
    b = sw.count_source_records(out / "records.jsonl", "batteries", ("Batteries.",))
    assert (m.records, m.ok, m.decls) == (2, 2, 19) and not m.is_hole
    assert (b.records, b.ok, b.decls) == (1, 1, 0)
    assert b.is_hole, "every row ok and not one declaration is the caveat-15 shape"


def test_a_source_that_extracts_cleanly_but_yields_no_declarations_is_not_recorded_done(tmp_path):
    """The status the caveat-15 shape earns, and it is not `done`. It also exits the sweep non-zero.

    `zero_yield` is deliberately NOT in `TERMINAL_STATUSES`, and what that buys is VISIBILITY, not a
    re-attempt: every subsequent run keeps printing the row by name and keeps `main` returning 1, so
    the only way out is a human reading the record. This docstring used to claim the re-attempt half
    as well — "a re-run re-invokes the pass … and reports the hole again" — and that was never true
    of the code, which holds every verdict until `--retry-failed`. See
    `test_every_recorded_verdict_is_held_until_retry_failed_not_only_the_failed_one`. A warning
    instead of a status would have been swallowed by the same green summary that hid the original.
    """
    paths = sw.SweepPaths.under(tmp_path)
    _records(paths.extract_dir / "records.jsonl", [
        {"module": "Batteries.A", "library": "batteries", "ok": True, "n_decls": 0,
         "n_theorem_headers": 0},
    ])
    to_run, _ = sw.plan_steps([BATTERIES], ["extract"], paths, boundary=BOUNDARY)
    records, _ = _run(to_run, paths, prefixes={"batteries": ("Batteries.",)})

    step = records["extract:batteries"]
    assert step.rc == 0, "the child succeeded — that is the whole point of the caveat"
    assert step.status == "zero_yield" and step.status not in sw.TERMINAL_STATUSES
    assert "caveat 15" in step.error and step.counted_from.endswith("records.jsonl")


def test_a_pass_that_enumerated_no_files_at_all_is_recorded_rather_than_called_done(tmp_path):
    """A source whose `module_root` is wrong enumerates zero files and the pass exits 0. That reads
    as "this library contributed nothing" instead of as a broken path — the corpus_v3 hazard's
    shape, and `selfcheck` already checks the same property one layer up."""
    paths = sw.SweepPaths.under(tmp_path)
    paths.extract_dir.mkdir(parents=True)
    to_run, _ = sw.plan_steps([BATTERIES], ["extract"], paths, boundary=BOUNDARY)
    records, _ = _run(to_run, paths, prefixes={"batteries": ("Batteries.",)})

    assert records["extract:batteries"].status == "no_records"


def test_a_module_recorded_twice_is_counted_once_because_resume_appends(tmp_path):
    """Both passes are append-only and resume by module, so a module re-extracted after a kill has
    two lines and is one file. Last record wins — `summarise`'s rule, restated here rather than
    inherited, because a per-source count that double-counted would hide a hole by inflating it."""
    p = _records(tmp_path / "records.jsonl", [
        {"module": "Mathlib.A", "library": "mathlib", "ok": False, "n_decls": 0},
        {"module": "Mathlib.A", "library": "mathlib", "ok": True, "n_decls": 4},
    ])
    y = sw.count_source_records(p, "mathlib", ("Mathlib.",))
    assert (y.records, y.ok, y.failed, y.decls) == (1, 1, 0, 4)


def test_a_single_source_record_with_no_library_field_is_attributed_by_module_prefix(tmp_path):
    """`file_record` OMITS `library` when empty, which is exactly what keeps corpus_v2's
    `records.jsonl` byte-identical — so a single-source run has no field to match on and attribution
    has to fall back to the module prefix the source declares."""
    p = _records(tmp_path / "records.jsonl", [
        {"module": "Mathlib.A", "ok": True, "n_decls": 3},
        {"module": "Mathlib", "ok": True, "n_decls": 1},          # the library's root module
        {"module": "Batteries.A", "ok": True, "n_decls": 9},
    ])
    y = sw.count_source_records(p, "mathlib", ("Mathlib.",))
    assert (y.records, y.decls) == (2, 4), "the bare root module belongs to its own library"
    assert sw.count_source_records(p, "batteries", ("Batteries.",)).decls == 9


def test_the_deps_records_declaration_list_is_counted_the_same_way(tmp_path):
    """`deps.jsonl` carries `decls` as a LIST where `records.jsonl` carries `n_decls` as an int. One
    counter serves both, so a deps-side hole is caught by the same rule as an extract-side one."""
    p = _records(tmp_path / "deps.jsonl", [
        {"module": "Batteries.A", "library": "batteries", "ok": True, "decls": [{"n": 1}]},
        {"module": "Batteries.B", "library": "batteries", "ok": True, "decls": []},
    ])
    y = sw.count_source_records(p, "batteries", ("Batteries.",))
    assert (y.records, y.ok, y.decls) == (2, 2, 1)


def test_a_truncated_final_line_is_dropped_rather_than_guessed_at(tmp_path):
    """These files are written append-only by a pass that can be killed, so the last line is
    routinely half a record. Same rule as `scmd.lean.corpus._iter_records`."""
    p = tmp_path / "records.jsonl"
    p.write_text('{"module": "Mathlib.A", "ok": true, "n_decls": 2}\n{"module": "Mathlib.B", "ok"',
                 encoding="utf-8")
    y = sw.count_source_records(p, "mathlib", ("Mathlib.",))
    assert (y.records, y.decls) == (1, 2)


# ══ selection, in acquire.py's spirit ════════════════════════════════════════════════════════════
def test_only_selects_and_skip_is_recorded_rather_than_omitted(tmp_path):
    """A source the operator excluded must be VISIBLE in the artifact, or "68 sources, 66 rows" is a
    question nobody can answer later. `--only` narrows the plan; `--skip` records a decision."""
    paths = sw.SweepPaths.under(tmp_path)
    to_run, done = sw.plan_steps([MATHLIB, BATTERIES], ["extract"], paths, boundary=BOUNDARY,
                                 only=["batteries"])
    assert [s.source for s in to_run] == ["batteries"] and done == []

    to_run, done = sw.plan_steps([MATHLIB, BATTERIES], ["extract"], paths, boundary=BOUNDARY,
                                 skip=["mathlib"])
    assert [s.source for s in to_run] == ["batteries"]
    assert [(s.source, s.status) for s in done] == [("mathlib", "skipped")]
    assert done[0].status in sw.TERMINAL_STATUSES


def test_limit_slices_the_ordered_plan_so_a_time_box_buys_the_cheapest_step_first(tmp_path):
    """The plan is ordered before it is cut, so `--limit 1 --phase all` is mathlib's env-names dump
    (~7 s) and not mathlib's whole pipeline. A limit is a time box; the ordering is the decision."""
    paths = sw.SweepPaths.under(tmp_path)
    to_run, _ = sw.plan_steps([MATHLIB, BATTERIES], sw.PHASES, paths, boundary=BOUNDARY, limit=3)
    assert [(s.phase, s.source) for s in to_run] == [
        ("env-names", "mathlib"), ("env-names", "batteries"), ("extract", "mathlib")]


def test_a_failing_child_is_a_recorded_status_and_never_an_exception(tmp_path):
    """This runs unattended under systemd. A traceback out of step 3 loses every step after it."""
    paths = sw.SweepPaths.under(tmp_path)
    to_run, _ = sw.plan_steps([MATHLIB, BATTERIES], ["env-names"], paths, boundary=BOUNDARY)

    def boom(argv: list[str]) -> int:
        if "mathlib" in argv:
            raise RuntimeError("the REPL died")
        return 0

    records, runner = _run(to_run, paths, runner=FakeRunner(on_call=boom))
    assert records["env-names:mathlib"].status == "failed"
    assert "RuntimeError" in records["env-names:mathlib"].error
    assert records["env-names:batteries"].status == "done", "one bad source must not end the sweep"
    assert len(runner.calls) == 2


# ══ the two paths the fake runner cannot reach ═══════════════════════════════════════════════════
def test_the_child_output_is_teed_and_the_tail_is_kept_for_the_record(capfd):
    """These run for hours under systemd, so the journal has to see the stream as it arrives while
    the record keeps the last lines. Both halves, because capturing instead of teeing shows nothing
    until the end and teeing without a ring buffer leaves a failed step with no evidence."""
    argv = [sys.executable, "-c",
            "import sys\n[print('line %d' % i) for i in range(3)]\nsys.exit(7)"]
    rc, tail = sw.run_argv(argv, 60)
    assert rc == 7
    assert tail.splitlines() == ["line 0", "line 1", "line 2"]
    assert "line 2" in capfd.readouterr().out, "the child's output must reach the journal live"


def test_a_child_that_never_writes_a_line_still_hits_its_timeout():
    """THE DEFECT THE POLLED READ REPLACES, pinned as a positive control.

    `for line in proc.stdout` only reaches a deadline check when a line arrives, so a REPL wedged
    with no output — which is what a hung `import Mathlib` looks like, and the exact case a timeout
    exists for — would wait forever behind code that appeared to guard against it.
    """
    rc, tail = sw.run_argv([sys.executable, "-c", "import time; time.sleep(30)"], 2)
    assert rc == 124 and "timeout after 2s" in tail


def test_a_second_sweep_over_the_same_out_dir_is_refused_rather_than_queued(tmp_path):
    """`[S21].do_not_proceed_if` again, between processes rather than within one.

    Non-blocking on purpose, the same choice `GpuLease` makes: a sweep that queued silently behind
    another one looks identical to a sweep that is running, and the supervisor starting a follow-on
    queue before the first drains is precisely how two olean sets end up resident at once.
    """
    lock = tmp_path / "sweep.lock"
    with sw.SweepLock(lock):
        with pytest.raises(SystemExit, match="another sweep holds"):
            with sw.SweepLock(lock):
                pass
    # Released on exit, so a re-run after a clean finish is not blocked by its own predecessor.
    with sw.SweepLock(lock):
        pass


# ══ the child must be able to import the package it was told to run ══════════════════════════════
def test_a_child_spawned_from_a_foreign_cwd_can_still_import_scmd(tmp_path):
    """THE DEFECT, PINNED AGAINST A LIVE INTERPRETER AND ITS OWN CONTROL.

    `python -m scmd.lean.cli` is unimportable from any cwd but the repo root — the arm below proves
    it rather than asserting it — and the parent surviving proves nothing, because this module's
    `sys.path.insert` reaches only this interpreter. Under systemd the child's cwd is whatever
    `WorkingDirectory=` says, `/` by default, so every step would have failed identically in the
    first second with a `ModuleNotFoundError` in the tail.

    `cwd` is passed explicitly here, AGAINST the repo-root default, so it is `PYTHONPATH` alone that
    is under test: the default would otherwise mask a broken environment.
    """
    probe = [sys.executable, "-c", "import scmd.lean.cli; print('IMPORTED')"]

    control = subprocess.run(probe, cwd=tmp_path, capture_output=True, text=True,
                             env={k: v for k, v in os.environ.items() if k != "PYTHONPATH"})
    assert control.returncode != 0, "the control must fail, or this test cannot fail either"
    assert "No module named 'scmd'" in control.stderr

    rc, tail = sw.run_argv(probe, 60, cwd=tmp_path, echo=False)
    assert rc == 0, tail
    assert "IMPORTED" in tail


def test_run_argv_defaults_the_child_to_the_repo_root_rather_than_inheriting_this_ones_cwd(
        tmp_path, monkeypatch):
    """The braces to the previous test's belt, and it needs `chdir` to be able to fail at all.

    `cwd=None` (inherit) is what the driver shipped with. A test run from the repo root cannot tell
    that apart from `cwd=REPO_ROOT` — which is exactly how the defect survived review — so this moves
    the PARENT somewhere else first and asks the child where it landed. Under systemd the parent's
    cwd is `WorkingDirectory=`, `/` by default, and `tmp_path` stands in for it.
    """
    monkeypatch.chdir(tmp_path)
    rc, tail = sw.run_argv([sys.executable, "-c", "import os; print(os.getcwd())"], 60, echo=False)
    assert rc == 0
    assert Path(tail.strip()).resolve() == sw.REPO_ROOT.resolve(), (
        "the child inherited the parent's cwd; under systemd that is / and scmd is unimportable")


def test_the_child_environment_carries_the_repo_root_the_user_site_guard_and_the_toolchain(tmp_path):
    """Three variables, each for a failure someone has already had, and the composition is what a
    hand-written `dict(os.environ)` kept getting wrong.

    Idempotence is asserted because `run_argv` normalises whatever it is handed rather than trusting
    it: `main` builds the environment once and `run_argv` passes it through `child_env` again, so a
    non-idempotent prepend would grow the variable by one repo root per step.
    """
    env = sw.child_env({"PATH": "/usr/bin", "PYTHONPATH": "/somewhere/else"},
                       toolchain_bin=Path("/home/x/.elan/bin"))
    assert env["PYTHONPATH"].split(os.pathsep)[0] == str(sw.REPO_ROOT)
    assert "/somewhere/else" in env["PYTHONPATH"], "an operator's PYTHONPATH is prepended to, not lost"
    assert env["PYTHONNOUSERSITE"] == "1", "node1's orphaned python3.13 user site sorts first without it"
    assert env["PATH"].startswith("/home/x/.elan/bin"), "systemd's PATH has no ~/.elan/bin"

    assert sw.child_env(env, toolchain_bin=None)["PYTHONPATH"] == env["PYTHONPATH"]


def test_main_spawns_its_children_at_the_repo_root_with_the_repo_root_on_pythonpath(tmp_path,
                                                                                    monkeypatch):
    """The wiring, not the helper: `main` is where the children are actually spawned, so the
    seam between `child_env`/`REPO_ROOT` and `subprocess` is asserted at that call site.

    A `--limit 1 --phase env-names` sweep against a stub `run_argv`, so nothing Lean-shaped runs.
    """
    seen: list[dict] = []

    def stub(argv, timeout_s, *, cwd=None, env=None, echo=True):
        seen.append({"argv": argv, "cwd": cwd, "env": env})
        return 0, ""

    monkeypatch.setattr(sw, "run_argv", stub)
    monkeypatch.setattr("scmd.common.paths.load_host_config", lambda *_a, **_k: _FakeCfg(tmp_path))

    assert sw.main(["--out", str(tmp_path / "v3"), "--phase", "env-names", "--limit", "1"]) == 0
    assert len(seen) == 1
    assert seen[0]["cwd"] == sw.REPO_ROOT, "a systemd unit's cwd is / and scmd is not importable there"
    assert seen[0]["env"]["PYTHONPATH"].split(os.pathsep)[0] == str(sw.REPO_ROOT)
    assert seen[0]["env"]["PATH"].startswith(str(tmp_path / "elan"))


# ══ the lock is taken before anything is written ═════════════════════════════════════════════════
def test_a_refused_second_sweep_does_not_overwrite_the_running_sweeps_record(tmp_path, monkeypatch):
    """THE ORDERING DEFECT: the loser used to destroy the winner's checkpoint on its way out.

    `flush()` ran before `SweepLock`, so a second sweep aimed at the same `--out` rewrote
    `<out>/sweep.json` from its own plan — in which every step the running sweep had already
    completed reads `pending` — and only then refused. The winner rewrites the file at its next step
    boundary, so a kill inside that window loses the record, and `load_previous` on a truncated or
    stale record re-plans the night.

    The byte comparison is the assertion: refusing is not enough if the refusal is late.
    """
    monkeypatch.setattr("scmd.common.paths.load_host_config", lambda *_a, **_k: _FakeCfg(tmp_path))
    out = tmp_path / "v3"
    out.mkdir(parents=True)
    record = out / "sweep.json"
    winner = json.dumps({"schema": 1, "steps": [
        {"phase": "extract", "source": "mathlib", "status": "done"}]}, indent=1) + "\n"
    record.write_text(winner, encoding="utf-8")

    with sw.SweepLock(out / "sweep.lock"):                     # the sweep already running
        with pytest.raises(SystemExit, match="another sweep holds"):
            sw.main(["--out", str(out), "--phase", "extract"])
        assert record.read_text(encoding="utf-8") == winner, (
            "the refused sweep wrote the record before taking the lock")


def test_an_unknown_phase_is_refused_at_argv_construction(tmp_path):
    """The phase name keys the subcommand, the out-dir and the timeout, so a typo that fell through
    would build a command for the wrong pass."""
    with pytest.raises(ValueError, match="unknown phase"):
        sw.phase_argv("extract-deps", "mathlib", sw.SweepPaths.under(tmp_path))


# ══ the refusal is REACHABLE from main, and main's exit code is the visibility ═══════════════════
def _fake_host(tmp_path, monkeypatch) -> _FakeCfg:
    monkeypatch.setattr("scmd.common.paths.load_host_config", lambda *_a, **_k: _FakeCfg(tmp_path))
    return _FakeCfg(tmp_path)


def _stub_runner(monkeypatch, calls: list[list[str]]) -> None:
    def stub(argv, timeout_s, *, cwd=None, env=None, echo=True):
        calls.append(list(argv))
        return 0, ""

    monkeypatch.setattr(sw, "run_argv", stub)


@pytest.mark.parametrize("rel", [
    "",                                # --out <corpus_root> itself
    "extract_v2",                      # --out AT S2's committed artifact
    "deps_v3",                         # --out AT S3's committed artifact
    "extract_v2/../extract_v2",        # a ..-spelled variant of the same place
    "deps_v3/nested",                  # --out INSIDE a committed artifact
])
def test_main_refuses_an_out_that_is_or_enters_a_gated_artifact(tmp_path, monkeypatch, capsys, rel):
    """M1, THROUGH MAIN: argv in, exit code and stderr out. The previous refusal was UNREACHABLE
    from `main` for every `--out` the CLI accepts — it compared `<out>/extract` against
    `<corpus_root>/extract_v2` by equality, two paths whose final components differ by construction,
    so even `--out <corpus_root>/extract_v2` returned []. The rewritten refusal compares the
    RESOLVED paths of the dirs the sweep would actually write, so deleting the
    `refuse_gated_out_dirs` call from `main` turns THIS test red (mutation-proved).
    """
    cfg = _fake_host(tmp_path, monkeypatch)
    out = cfg.corpus_root / rel if rel else cfg.corpus_root
    rc = sw.main(["--out", str(out), "--phase", "extract", "--dry-run"])
    err = capsys.readouterr().err
    assert rc == 2
    assert "REFUSED" in err
    assert "extract_v2" in err or "deps_v3" in err or "corpus root" in err


@pytest.mark.parametrize("rel", [
    "extract_v2/records.jsonl",        # --record CLOBBERING S2's committed records
    "deps_v3/deps.jsonl",              # --record clobbering S3's
    "extract_v2/../extract_v2/x.json", # a ..-spelled variant
])
def test_main_refuses_a_record_that_resolves_into_a_gated_artifact(tmp_path, monkeypatch, capsys,
                                                                   rel):
    """The record path is the one write the dir checks cannot see: `flush()` goes through tmp +
    `os.replace`, so `--record <corpus_root>/extract_v2/records.jsonl` would replace S2's committed
    records with sweep JSON — the exact corruption class `refuse_gated_out_dirs` exists for,
    through its blind spot (found by the round-3 verifier). Deleting the `record=` argument from
    `main`'s refusal call turns this red while every other refusal test stays green."""
    cfg = _fake_host(tmp_path, monkeypatch)
    rc = sw.main(["--out", str(tmp_path / "v3"), "--record", str(cfg.corpus_root / rel),
                  "--phase", "extract", "--dry-run"])
    err = capsys.readouterr().err
    assert rc == 2
    assert "REFUSED" in err and "record" in err


def test_main_accepts_a_clean_record_beside_a_clean_out(tmp_path, monkeypatch, capsys):
    """The accepting side of the record refusal, so it cannot creep: an explicit --record anywhere
    outside the two artifacts — including elsewhere under the corpus root — stays accepted."""
    cfg = _fake_host(tmp_path, monkeypatch)
    rc = sw.main(["--out", str(tmp_path / "v3"), "--record", str(cfg.corpus_root / "v3-sweep.json"),
                  "--phase", "extract", "--dry-run"])
    captured = capsys.readouterr()
    assert rc == 0, captured.err
    assert "REFUSED" not in captured.err


def test_main_accepts_a_clean_out_including_a_subdirectory_of_the_corpus_root(tmp_path, monkeypatch,
                                                                              capsys):
    """The refusal's boundary, pinned from the accepting side so it cannot creep: the module
    docstring's own example is `--out /data/scmd/corpus/v3`, a SIBLING of the gated artifacts under
    the same corpus root, and that must stay accepted."""
    cfg = _fake_host(tmp_path, monkeypatch)
    for out in (tmp_path / "v3", cfg.corpus_root / "v3"):
        rc = sw.main(["--out", str(out), "--phase", "extract", "--dry-run"])
        captured = capsys.readouterr()
        assert rc == 0, captured.err
        assert "REFUSED" not in captured.err


@pytest.mark.parametrize("status", ["failed", "zero_yield", "no_records"])
def test_main_exits_nonzero_and_prints_any_non_terminal_row_by_name(tmp_path, monkeypatch, capsys,
                                                                    status):
    """M2, THROUGH MAIN: the claim that a verdict's absence from `TERMINAL_STATUSES` buys
    VISIBILITY — non-zero exit plus the row printed by name — was pinned by nothing but a frozenset
    literal compared to itself, and replacing `bad = [...]` with `bad = []` in `main` left the whole
    suite green. This is the pin: a record holding a verdict row makes `main` return 1 AND print the
    row's status, phase and source, so that mutation now turns two assertions red (mutation-proved).
    """
    from dataclasses import asdict

    _fake_host(tmp_path, monkeypatch)
    out = tmp_path / "v3"
    out.mkdir(parents=True)
    step = sw.Step(phase="extract", source="mathlib", status=status, boundary=list(BOUNDARY),
                   error="boom")
    (out / "sweep.json").write_text(json.dumps({"steps": [asdict(step)]}), encoding="utf-8")

    rc = sw.main(["--out", str(out), "--phase", "extract", "--only", "mathlib"])
    printed = capsys.readouterr().out
    assert rc == 1, "a held verdict is not a clean sweep"
    assert f"{status.upper():<10} {'extract':<9} mathlib" in printed, (
        "the row must be printed by name — visibility is the whole of what non-terminal buys")


def test_main_exits_zero_when_every_row_is_terminal(tmp_path, monkeypatch):
    """M2's control arm: the non-zero exit must be ABOUT the verdict rows, not unconditional."""
    from dataclasses import asdict

    _fake_host(tmp_path, monkeypatch)
    out = tmp_path / "v3"
    out.mkdir(parents=True)
    step = sw.Step(phase="extract", source="mathlib", status="done", boundary=list(BOUNDARY))
    (out / "sweep.json").write_text(json.dumps({"steps": [asdict(step)]}), encoding="utf-8")

    assert sw.main(["--out", str(out), "--phase", "extract", "--only", "mathlib"]) == 0


# ══ --skip is per-invocation intent, not a one-way door ══════════════════════════════════════════
def test_a_skipped_step_is_replanned_once_the_invocation_stops_skipping_it(tmp_path):
    """M3 at the plan layer. The one-way door: `rerun_reason` used to answer `""` for `skipped` at
    the settled branch, BEFORE the `retry_failed` check, so night 1's `--skip carleson` left the
    record at `skipped` forever — night 2 with no `--skip` AND `--retry-failed` planned nothing and
    exited 0, a library permanently absent from the corpus behind a green sweep (the shape refusal 4
    exists to prevent). The semantics now: `--skip` is per-invocation intent, so a `skipped` row is
    re-planned by the first invocation that does not skip the source, while `done` stays settled.
    """
    paths = sw.SweepPaths.under(tmp_path)

    # Night 1: --skip batteries records the exclusion (visible, not omitted).
    _, done = sw.plan_steps([MATHLIB, BATTERIES], ["extract"], paths, boundary=BOUNDARY,
                            skip=["batteries"])
    previous = {s.key: s for s in done}
    previous["extract:mathlib"] = sw.Step(phase="extract", source="mathlib", status="done",
                                          boundary=list(BOUNDARY))
    assert previous["extract:batteries"].status == "skipped"

    # Night 2, no --skip: batteries is BACK IN THE PLAN, and mathlib's done is untouched.
    to_run, done = sw.plan_steps([MATHLIB, BATTERIES], ["extract"], paths, boundary=BOUNDARY,
                                 previous=previous)
    assert [(s.phase, s.source) for s in to_run] == [("extract", "batteries")]
    assert "per-invocation" in to_run[0].error, "the plan listing must say why it is back"
    assert [(s.source, s.status) for s in done] == [("mathlib", "done")]

    # Night 2 with --skip batteries still: stays skipped, and nothing runs.
    to_run, done = sw.plan_steps([MATHLIB, BATTERIES], ["extract"], paths, boundary=BOUNDARY,
                                 previous=previous, skip=["batteries"])
    assert to_run == []
    assert ("batteries", "skipped") in [(s.source, s.status) for s in done]

    # And --retry-failed is not what reopens the door — the current skip list is.
    reason = sw.rerun_reason(previous["extract:batteries"], BOUNDARY, retry_failed=False)
    assert "per-invocation" in reason, "no flag needed: absence from --skip is the operator's intent"


def test_the_skip_door_reopens_through_main_on_the_next_night_without_the_flag(tmp_path,
                                                                               monkeypatch, capsys):
    """M3 END TO END, the live reproduction inverted: night 1 `--phase env-names --skip batteries`,
    night 2 with the flag still (stays skipped, runs nothing), night 3 without it (runs exactly the
    once-skipped source, leaves the settled `done` untouched, exits 0 with the record showing both
    done). Removing `rerun_reason`'s `skipped` branch turns night 3 red (mutation-proved).
    """
    calls: list[list[str]] = []
    _fake_host(tmp_path, monkeypatch)
    _stub_runner(monkeypatch, calls)
    out = tmp_path / "v3"

    def statuses() -> dict[str, str]:
        doc = json.loads((out / "sweep.json").read_text(encoding="utf-8"))
        return {f"{s['phase']}:{s['source']}": s["status"] for s in doc["steps"]}

    # Night 1: mathlib runs, batteries is recorded skipped.
    assert sw.main(["--out", str(out), "--phase", "env-names", "--skip", "batteries"]) == 0
    assert [a[a.index("--source") + 1] for a in calls] == ["mathlib"]
    assert statuses() == {"env-names:mathlib": "done", "env-names:batteries": "skipped"}

    # Night 2, --skip still given: nothing runs, the record keeps the exclusion, exit stays 0.
    calls.clear()
    assert sw.main(["--out", str(out), "--phase", "env-names", "--skip", "batteries"]) == 0
    assert calls == []
    assert statuses() == {"env-names:mathlib": "done", "env-names:batteries": "skipped"}

    # Night 3, no --skip (and no --retry-failed): the once-skipped source runs, done stays done.
    calls.clear()
    assert sw.main(["--out", str(out), "--phase", "env-names"]) == 0
    assert [a[a.index("--source") + 1] for a in calls] == ["batteries"], (
        "a skipped source must re-plan when the skip is withdrawn, and a done one must not re-run")
    assert statuses() == {"env-names:mathlib": "done", "env-names:batteries": "done"}


# ══ an env-names step is judged by its table, not by its exit code ═══════════════════════════════
def _write_table(paths: sw.SweepPaths, source: str, rows: list[tuple[str, str, str]]) -> Path:
    paths.names_dir.mkdir(parents=True, exist_ok=True)
    p = paths.names_for(source)
    p.write_text("".join(f"{n}\t{m}\t{f}\n" for n, m, f in rows), encoding="utf-8")
    return p


def test_count_own_names_separates_a_sources_own_rows_from_everything_it_imported(tmp_path):
    """`decls` is the rows under the source's premise prefixes — the same `startswith` on the same
    column that `NameUniverse.is_premise` applies, so "own" means what it means to resolution."""
    paths = sw.SweepPaths.under(tmp_path)
    _write_table(paths, "pfr", [("Nat.succ", "Init.Prelude", "."),
                                ("Foo.bar", "Mathlib.Algebra.Group", "t"),
                                ("Baz.qux", "PFR.RhoFunctional", "t")])
    y = sw.count_own_names(paths.names_for("pfr"), ("PFR.",))
    assert (y.records, y.decls) == (3, 1)
    assert not y.is_hole


def test_a_name_table_holding_none_of_its_own_source_is_a_hole_and_not_a_success(tmp_path):
    """THE DEFECT THIS EXISTS FOR, measured on node1 2026-08-15: `leanbridge`'s env-names step
    returned rc 0 in 18.49 s and its table was exactly `import Lean`'s closure — 153,759 rows of
    `Lean`/`Init`/`Std`, ZERO `LeanBridge.*`, ZERO `Mathlib.*` — against 2,205 `.lean` files in its
    tree. `flttest` returned 539,943 rows with `Mathlib` and `FLT` and ZERO `FLTTest.*`. Both were
    recorded `done`, because before this an env-names step with `rc == 0` fell through with all
    five counters zero and `is_hole` needs `ok > 0`.

    Nothing downstream can see it: `resolve()` answers None off-table, `build.py` emits the row with
    `deps = ()`, and `sufficiency_violations` compares the shard against that same truncated
    `deps.jsonl` — so `sufficiency_frac` reads 1.0 over rows whose gold premises have no slot.

    Mutated `execute`'s new branch back to `y = SourceYield()`: this test goes red on the status and
    `test_a_partial_build_still_passes...` goes red on the counters — two of the three, because both
    read what the branch computes. The `count_own_names` unit test above stays green, which is the
    useful part of the result: it pins the counter and says nothing about the driver wiring it in.
    """
    paths = sw.SweepPaths.under(tmp_path)
    _write_table(paths, "leanbridge", [("Nat.succ", "Init.Prelude", "."),
                                       ("Lean.Expr.app", "Lean.Expr", ".")])
    to_run, _ = sw.plan_steps([_src("leanbridge", "LeanBridge")], ["env-names"], paths,
                              boundary=["LeanBridge."])
    records, _ = _run(to_run, paths, prefixes={"leanbridge": ("LeanBridge.",)})

    step = records["env-names:leanbridge"]
    assert step.rc == 0, "the child succeeded — that is exactly the failure mode"
    assert step.status == "zero_yield"
    assert step.records == 2 and step.decls == 0
    assert step.counted_from == str(paths.names_for("leanbridge"))
    assert "does not contain the source" in step.error
    assert step.status not in sw.TERMINAL_STATUSES, "it must re-run rather than resume as settled"


def test_a_partial_build_still_passes_because_its_table_is_correct_about_what_was_built(tmp_path):
    """The bar is ZERO own rows, not a coverage fraction, and this is the case that decides it.
    Measured over v3d's 77 tables: five sources are barely BUILT (`leanmlir` 0.16 of its `.lean`
    tree, `interop` 0.22, `bet` 0.25, `game` 0.46, `tomathlib` 0.57) while their tables cover every
    module that HAS an olean. Those tables are correct tables of partial libraries and a fraction
    bar would fail them; the two that fire are the ones whose environment never held the source.
    Gating a fraction would also be WR-20's move, since the distribution is already measured."""
    paths = sw.SweepPaths.under(tmp_path)
    _write_table(paths, "game", [("Nat.succ", "Init.Prelude", ".")] * 9
                 + [("Level.intro", "Game.Levels.Tutorial", "t")])
    to_run, _ = sw.plan_steps([_src("game", "Game")], ["env-names"], paths, boundary=["Game."])
    records, _ = _run(to_run, paths, prefixes={"game": ("Game.",)})

    step = records["env-names:game"]
    assert step.status == "done"
    assert (step.records, step.decls) == (10, 1), "one own row out of ten is a build gap, not a hole"
