"""The corpus pass, without Lean: scheduling, resume, accounting, aggregation.

WHY A MOCK POOL IS THE RIGHT TEST HERE
──────────────────────────────────────
The corpus run is a one-hour, 8,169-file operation whose interesting failures are all bookkeeping:
a resumed run that re-extracts a module it already has, a module counted twice, a failed file that
disappears instead of being reported, an aggregate that quietly drops a name. None of those need an
elaborator, and testing them against one would make them untestable in practice.

What DOES need Lean is `extract_one`, and `tests/integration/test_int_lean_repl.py` runs the whole
pass — pool, records file, summary — over real modules in the `lean` tier.

The `summarise` tests are the ones that matter most: every figure in the S2 report is its output, and
a report is only as honest as the function that computes it.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from scmd.lean.corpus import (CORPUS_SUBDIR, RECOVERED_INIT, RunStats, corpus_files,
                              extract_corpus, iter_records, measurements, modules_already_done,
                              summarise)
from scmd.lean.extract import module_name_of
from scmd.lean.pool import Job, JobResult, PoolConfig
from scmd.lean.repl import ReplOutcome, ReplResult


# ══ helpers ══════════════════════════════════════════════════════════════════════════════════════
def rec(module: str, **kw) -> dict:
    """A minimal records.jsonl line. Defaults are zeros, so each test states only what it is about."""
    base = {
        "module": module, "file": module.replace(".", "/") + ".lean", "ok": True,
        "source_bytes": 100, "source_sha256": "0" * 64, "elapsed_s": 1.0,
        "n_infotree_roots": 0, "n_tactics": 0, "n_decl_roots": 0, "n_theorem_headers": 0,
        "n_unjoined": 0, "n_unjoined_theorem": 0, "n_no_declid": 0,
        "n_unmatched_elaborator": 0, "n_elaborator_decls": 0,
        "keyword_counts": {}, "span_stats": {}, "problems": [],
        "n_decls": 0, "n_theorems": 0, "n_parsed_pairs": 0, "decls": [],
    }
    base.update(kw)
    return base


def decl(full_name: str, keyword: str = "theorem", **kw) -> dict:
    d = {"full_name": full_name, "source_name": full_name.rsplit(".", 1)[-1],
         "keyword": keyword, "is_thm": keyword in ("theorem", "lemma"),
         "has_tactic_proof": True, "proof_source": "by simp", "spans": []}
    d.update(kw)
    return d


class FakePool:
    """A `ReplPool` shaped mock. Records the jobs it was given, in the order it was given them."""

    def __init__(self, cfg: PoolConfig, handler):
        self.cfg = cfg
        self._handler = handler
        self.seen: list[Job] = []
        self.warmed = 0
        self.stats = _FakeStats()
        self.closed = False

    def warmup(self):
        self.warmed += 1
        return {"workers": float(self.cfg.n_workers), "warmup_wall_s": 0.0,
                "total_pss_gb": 0.0, "pss_per_worker_gb": 0.0}

    def map(self, jobs):
        for j in jobs:
            self.seen.append(j)
            yield self._handler(j)

    def orphan_pids(self):
        return []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True


class _FakeStats:
    def as_dict(self):
        return {"jobs": 0}


def ok_result(job: Job, module: str | None = None, **fields) -> JobResult:
    value = rec(module or job.key, **fields)
    return JobResult(job.key, True, ReplResult(True, outcome=ReplOutcome.CLEAN), "", 0, 1, 0.1,
                     value=value)


@pytest.fixture
def paths(tmp_path):
    """`extract_corpus` reads only `paths.mathlib_root`, and only to derive module names."""
    class P:
        mathlib_root = tmp_path / "mathlib"
    (tmp_path / "mathlib" / CORPUS_SUBDIR).mkdir(parents=True)
    return P()


# ══ the population ═══════════════════════════════════════════════════════════════════════════════
def test_corpus_files_is_mathlib_only_and_sorted(tmp_path):
    """§3.2's 8,169 is `Mathlib/**` — the sibling trees are real Lean but the wrong population.

    Including `MathlibTest/` (382 files), `Archive/` (84) or `Counterexamples/` (29) would inflate
    every count this run is compared against, and the inflation would look like an improvement.
    """
    root = tmp_path / "mathlib"
    for rel in ["Mathlib/B.lean", "Mathlib/A.lean", "Mathlib/Sub/C.lean",
                "MathlibTest/T.lean", "Archive/Imo/Q.lean", "Counterexamples/X.lean",
                "Mathlib/NotLean.txt"]:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("-- x\n", encoding="utf-8")
    got = corpus_files(root)
    assert [p.name for p in got] == ["A.lean", "B.lean", "C.lean"]
    assert got == sorted(got), "enumeration must be deterministic across hosts"


def test_corpus_files_rejects_being_pointed_at_the_subtree(tmp_path):
    """`mathlib_root/Mathlib/Mathlib` does not exist, and silently returning [] would look like 0."""
    (tmp_path / "mathlib" / CORPUS_SUBDIR).mkdir(parents=True)
    with pytest.raises(FileNotFoundError, match="PACKAGE root"):
        corpus_files(tmp_path / "mathlib" / CORPUS_SUBDIR)


# ══ resume ═══════════════════════════════════════════════════════════════════════════════════════
def test_modules_already_done_reads_the_records_file(tmp_path):
    p = tmp_path / "records.jsonl"
    p.write_text("".join(json.dumps(rec(m)) + "\n" for m in ("Mathlib.A", "Mathlib.B")),
                 encoding="utf-8")
    assert modules_already_done(p) == {"Mathlib.A", "Mathlib.B"}


def test_a_truncated_final_line_is_dropped_not_half_parsed(tmp_path):
    """A kill -9 mid-write leaves a partial line. That module must be re-extracted, not believed.

    Accepting a truncated record would put a short declaration list into a corpus that S3 treats as
    complete — the same class of error as a lost job looking like a finished one.
    """
    p = tmp_path / "records.jsonl"
    p.write_text(json.dumps(rec("Mathlib.A")) + "\n" + '{"module": "Mathlib.B", "n_dec',
                 encoding="utf-8")
    assert modules_already_done(p) == {"Mathlib.A"}
    assert [r["module"] for r in iter_records(p)] == ["Mathlib.A"]


def test_missing_records_file_is_an_empty_resume_set(tmp_path):
    assert modules_already_done(tmp_path / "nope.jsonl") == set()


def test_resume_skips_recorded_modules_and_attempts_the_rest(paths, tmp_path):
    root = Path(paths.mathlib_root)
    for name in ("A", "B", "C"):
        (root / CORPUS_SUBDIR / f"{name}.lean").write_text("-- x\n", encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    (out / "records.jsonl").write_text(json.dumps(rec("Mathlib.A")) + "\n", encoding="utf-8")

    pool_holder = {}

    def factory(cfg):
        pool_holder["p"] = FakePool(cfg, ok_result)
        return pool_holder["p"]

    stats = extract_corpus(paths, out, workers=2, pool_factory=factory, progress_every=0)
    assert stats.n_requested == 3
    assert stats.n_skipped_resume == 1
    assert stats.n_attempted == 2
    assert {j.key for j in pool_holder["p"].seen} == {"Mathlib.B", "Mathlib.C"}
    # The pre-existing line survives: resume appends, it never rewrites.
    assert modules_already_done(out / "records.jsonl") == {"Mathlib.A", "Mathlib.B", "Mathlib.C"}


def test_no_resume_reattempts_everything(paths, tmp_path):
    root = Path(paths.mathlib_root)
    (root / CORPUS_SUBDIR / "A.lean").write_text("-- x\n", encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    (out / "records.jsonl").write_text(json.dumps(rec("Mathlib.A")) + "\n", encoding="utf-8")
    seen = {}

    def factory(cfg):
        seen["p"] = FakePool(cfg, ok_result)
        return seen["p"]

    stats = extract_corpus(paths, out, workers=1, resume=False, pool_factory=factory,
                           progress_every=0)
    assert stats.n_attempted == 1
    # Two records for one module now exist, and `summarise` must not count it twice.
    assert summarise(out / "records.jsonl").n_files == 1


def test_an_empty_todo_list_returns_without_starting_a_pool(paths, tmp_path):
    """Re-running a finished corpus must not pay 16 x `import Mathlib` to discover it has nothing."""
    (Path(paths.mathlib_root) / CORPUS_SUBDIR / "A.lean").write_text("-- x\n", encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    (out / "records.jsonl").write_text(json.dumps(rec("Mathlib.A")) + "\n", encoding="utf-8")
    called = []
    stats = extract_corpus(paths, out, workers=4, progress_every=0,
                           pool_factory=lambda cfg: called.append(cfg) or FakePool(cfg, ok_result))
    assert called == []
    assert stats.n_attempted == 0 and stats.n_records == 0


# ══ scheduling ═══════════════════════════════════════════════════════════════════════════════════
def test_files_are_scheduled_largest_first_within_each_class(paths, tmp_path):
    """With no heavy files the order is plain descending: longest job first, the usual reason."""
    root = Path(paths.mathlib_root) / CORPUS_SUBDIR
    (root / "Small.lean").write_text("x" * 10, encoding="utf-8")
    (root / "Huge.lean").write_text("x" * 10_000, encoding="utf-8")
    (root / "Mid.lean").write_text("x" * 1_000, encoding="utf-8")
    holder = {}

    def factory(cfg):
        holder["p"] = FakePool(cfg, ok_result)
        return holder["p"]

    extract_corpus(paths, tmp_path / "out", workers=2, pool_factory=factory, progress_every=0,
                   heavy_bytes=1_000_000)
    assert [j.key for j in holder["p"].seen] == ["Mathlib.Huge", "Mathlib.Mid", "Mathlib.Small"]


def test_the_pool_is_not_warmed_with_import_mathlib(paths, tmp_path):
    """`run_file` elaborates the file's own header, so a pre-imported env is paid for and unused.

    At 16 workers that is 16 x ~2.6 s of pure waste per pool, and it would also double each worker's
    Pss for no benefit.
    """
    (Path(paths.mathlib_root) / CORPUS_SUBDIR / "A.lean").write_text("-- x\n", encoding="utf-8")
    holder = {}

    def factory(cfg):
        holder["cfg"] = cfg
        holder["p"] = FakePool(cfg, ok_result)
        return holder["p"]

    extract_corpus(paths, tmp_path / "out", workers=3, recycle_after_files=7,
                   pool_factory=factory, progress_every=0)
    assert holder["cfg"].warm == "none"
    assert holder["cfg"].n_workers == 3
    assert holder["cfg"].recycle_after_jobs == 7
    assert holder["p"].warmed == 1, "workers must be hot before the clock starts"
    assert holder["p"].closed, "the pool must be closed even on the happy path"


def test_limit_takes_the_first_n_pending_files(paths, tmp_path):
    root = Path(paths.mathlib_root) / CORPUS_SUBDIR
    for i, size in enumerate((30, 20, 10)):
        (root / f"F{i}.lean").write_text("x" * size, encoding="utf-8")
    holder = {}

    def factory(cfg):
        holder["p"] = FakePool(cfg, ok_result)
        return holder["p"]

    stats = extract_corpus(paths, tmp_path / "out", workers=1, limit=2, pool_factory=factory,
                           progress_every=0)
    assert stats.n_attempted == 2
    assert len(holder["p"].seen) == 2


# ══ failure accounting ═══════════════════════════════════════════════════════════════════════════
def test_a_failed_file_is_counted_and_named_with_its_outcome(paths, tmp_path):
    """"142 files failed" without saying HOW is not evidence. A timeout is not a Lean error.

    `JobResult` keeps infrastructure apart from verdicts all the way out; the corpus report has to
    preserve that or the distinction was pointless.
    """
    root = Path(paths.mathlib_root) / CORPUS_SUBDIR
    (root / "Good.lean").write_text("x" * 20, encoding="utf-8")
    (root / "Bad.lean").write_text("x" * 10, encoding="utf-8")

    def handler(job):
        if job.key == "Mathlib.Bad":
            return JobResult(job.key, False, None, "REPL timed out after 600s", 0, 2, 600.0,
                             timed_out=True)
        return ok_result(job, n_theorem_headers=3, n_parsed_pairs=3)

    stats = extract_corpus(paths, tmp_path / "out", workers=2, progress_every=0,
                           pool_factory=lambda cfg: FakePool(cfg, handler))
    assert stats.n_records == 1 and stats.n_failed == 1
    assert stats.failures[0]["module"] == "Mathlib.Bad"
    assert stats.failures[0]["outcome"] == "timeout"
    # And the failed module is NOT in the records, so a re-run retries exactly it.
    assert modules_already_done(tmp_path / "out" / "records.jsonl") == {"Mathlib.Good"}


def test_a_job_that_returns_no_record_is_a_failure_not_an_empty_file(paths, tmp_path):
    """`ok=True` with `value=None` means the reply was unusable. Writing nothing and moving on would
    make an unextracted module indistinguishable from an empty one."""
    (Path(paths.mathlib_root) / CORPUS_SUBDIR / "A.lean").write_text("-- x\n", encoding="utf-8")
    stats = extract_corpus(
        paths, tmp_path / "out", workers=1, progress_every=0,
        pool_factory=lambda cfg: FakePool(cfg, lambda job: JobResult(
            job.key, True, ReplResult(True, outcome=ReplOutcome.CLEAN), "", 0, 1, 0.1, value=None)))
    assert stats.n_records == 0 and stats.n_failed == 1


# ══ the `[init]` abort ═══════════════════════════════════════════════════════════════════════════
class _FakeSession:
    """Records the prelude it was asked to elaborate, so the test can assert WHICH import fired."""

    def __init__(self, paths):
        self.paths = paths
        self.headers: list[str] = []
        self.closed = False
        self._poisoned = None

    def header_env(self, header, **kw):
        self.headers.append(header)
        return ReplResult(True, outcome=ReplOutcome.CLEAN)

    def close(self):
        self.closed = True


def _crash(job: Job, error: str) -> JobResult:
    return JobResult(job.key, False, None, error, 0, 1, 0.1, crashed=True)


def _init_abort_setup(paths, monkeypatch, sessions):
    monkeypatch.setattr("scmd.lean.repl.ReplSession",
                        lambda p, **kw: sessions.append(_FakeSession(p)) or sessions[-1])
    monkeypatch.setattr("scmd.lean.corpus.extract_one",
                        lambda s, p, root, **kw: (ReplResult(True, outcome=ReplOutcome.CLEAN),
                                                  rec(module_name_of(p, Path(paths.mathlib_root)),
                                                      n_decls=60, n_theorem_headers=46)))


def test_a_file_that_aborted_the_repl_on_an_init_declaration_is_retried_after_importing_it(
        paths, tmp_path, monkeypatch):
    """The abort is not a property of the file — it is a property of what the WORKER LOADED FIRST.

    `{"path": …, "infotree": "full"}` on a module declaring an `[init]` aborts the process outright
    unless that module's compiled code is already loaded. corpus_v2 recorded
    `Mathlib.Data.Prod.Basic` cleanly (`crashes: 0`) because its worker had loaded the module
    transitively; every corpus_v3 RESUME, where it is the only pending file on a fresh worker,
    aborts. Without the recovery the artifact is not a function of its inputs.
    """
    (Path(paths.mathlib_root) / CORPUS_SUBDIR / "A.lean").write_text("-- x\n", encoding="utf-8")
    sessions: list[_FakeSession] = []
    _init_abort_setup(paths, monkeypatch, sessions)
    err = ("REPL returned nothing (stream closed): cannot evaluate `[init]` declaration "
           "'Prod.PrettyPrinting.pp.numericProj.prod' in the same module")
    stats = extract_corpus(paths, tmp_path / "out", workers=1, progress_every=0,
                           pool_factory=lambda cfg: FakePool(cfg, lambda j: _crash(j, err)))
    assert stats.n_failed == 0 and stats.n_records == 1, stats.failures
    # The import is the MODULE'S OWN, not `import Mathlib`: 2.8 s against 153 s, same output.
    assert sessions and sessions[0].headers == ["import Mathlib.A"]
    assert sessions[0].closed
    written = [json.loads(x) for x in
               (tmp_path / "out" / "records.jsonl").read_text().splitlines() if x.strip()]
    assert any(RECOVERED_INIT in p for p in written[0]["problems"]), written[0]["problems"]


def test_a_crash_that_is_not_an_init_abort_does_not_take_the_recovery_path(
        paths, tmp_path, monkeypatch):
    """The trigger is the exception TEXT, not the crash — GAP-M1-010's discipline one module along.

    A supervisor's kill, an OOM and a timeout all close the stream too, and paying an import for
    each would mask a real resource problem as a recovered file.
    """
    (Path(paths.mathlib_root) / CORPUS_SUBDIR / "A.lean").write_text("-- x\n", encoding="utf-8")
    sessions: list[_FakeSession] = []
    _init_abort_setup(paths, monkeypatch, sessions)
    stats = extract_corpus(
        paths, tmp_path / "out", workers=1, progress_every=0,
        pool_factory=lambda cfg: FakePool(
            cfg, lambda j: _crash(j, "REPL returned nothing (stream closed)")))
    assert stats.n_failed == 1 and stats.n_records == 0
    assert sessions == [], "a plain crash opened a session it had no business opening"


# ══ the aggregate ════════════════════════════════════════════════════════════════════════════════
def test_summarise_adds_up_the_four_gate_figures(tmp_path):
    p = tmp_path / "records.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in [
        rec("Mathlib.A", n_theorem_headers=10, n_parsed_pairs=9, n_decls=12, n_theorems=10,
            decls=[decl(f"Mathlib.A.t{i}") for i in range(12)]),
        rec("Mathlib.B", n_theorem_headers=5, n_parsed_pairs=5, n_decls=6, n_theorems=5,
            decls=[decl(f"Mathlib.B.t{i}") for i in range(6)]),
    ]), encoding="utf-8")
    s = summarise(p)
    assert (s.n_files, s.theorem_headers_seen, s.parsed_blocks, s.declarations) == (2, 15, 14, 18)
    assert s.distinct_full_names == 18
    assert s.as_dict()["headers_parsed_frac"] == round(14 / 15, 6)


def test_a_module_recorded_twice_is_counted_once(tmp_path):
    """A resumed run killed between the write and the next start legitimately duplicates a module.

    Counting it twice would inflate every figure in the S2 report by exactly the amount of work that
    was interrupted — the most misleading possible direction.
    """
    p = tmp_path / "records.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in [
        rec("Mathlib.A", n_theorem_headers=1, n_parsed_pairs=1, n_decls=1,
            decls=[decl("Mathlib.A.old")]),
        rec("Mathlib.A", n_theorem_headers=2, n_parsed_pairs=2, n_decls=2,
            decls=[decl("Mathlib.A.x"), decl("Mathlib.A.y")]),
    ]), encoding="utf-8")
    s = summarise(p)
    assert s.n_files == 1
    # LAST wins: the later record came from the later code.
    assert (s.theorem_headers_seen, s.parsed_blocks, s.declarations) == (2, 2, 2)
    assert s.distinct_full_names == 2


def test_distinct_names_are_corpus_wide_not_per_file(tmp_path):
    """`corpus.distinct_names_v2` keys the premise universe. Per-file sets would double-count."""
    p = tmp_path / "records.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in [
        rec("Mathlib.A", n_decls=2, decls=[decl("Nat.foo"), decl("Nat.bar")]),
        rec("Mathlib.B", n_decls=2, decls=[decl("Nat.foo"), decl("Int.bar")]),
    ]), encoding="utf-8")
    s = summarise(p)
    assert s.declarations == 4, "the declaration count is of declarations, not of names"
    assert s.distinct_full_names == 3
    assert s.distinct_simple_names == 2, "`bar` twice, `foo` once"
    assert s.duplicate_full_names == 1, "Nat.foo declared in two modules is a real anomaly"


def test_counts_only_records_still_yield_distinct_names(tmp_path):
    """`--counts-only` drops the declarations but not the names: one of the four figures IS names."""
    p = tmp_path / "records.jsonl"
    p.write_text(json.dumps(rec("Mathlib.A", n_decls=2, decls=[],
                                names=["Nat.foo", "Nat.bar"])) + "\n", encoding="utf-8")
    s = summarise(p)
    assert s.distinct_full_names == 2 and s.distinct_simple_names == 2


def test_summarise_separates_dump_failures_from_other_problems(tmp_path):
    """A failed decl dump loses every declaration in the file while the file itself looks fine.

    Measured on node1: a module that does not transitively import Lean fails the `#eval` with
    "Unknown identifier `CoreM`", the join finds nothing, and the file reports zero declarations. It
    has to be countable, or the corpus silently shrinks by whole modules.
    """
    p = tmp_path / "records.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in [
        rec("Mathlib.A", ok=False, problems=["decl dump error: Unknown identifier `CoreM`"],
            n_theorem_headers=4, n_unjoined=4, n_unjoined_theorem=4),
        rec("Mathlib.B", ok=False, problems=["lean error at None: whatever"]),
    ]), encoding="utf-8")
    s = summarise(p)
    assert s.n_files_dump_failed == 1
    assert s.n_files_with_problems == 2
    assert s.n_files_ok == 0
    assert s.n_unjoined_theorem == 4
    assert any("Unknown identifier" in w for w in s.worst_problems)


def test_summarise_accepts_an_iterable_so_it_needs_no_file(tmp_path):
    s = summarise([rec("Mathlib.A", n_parsed_pairs=7)])
    assert s.parsed_blocks == 7


# ══ the gate ═════════════════════════════════════════════════════════════════════════════════════
def test_measurements_fail_below_the_registered_floor(gates):
    """§3.2's 182,250 is a FLOOR the REPL extractor must beat. Below it, the verdict is `fail`.

    The floor is read from `config/gates.toml`, so this test also fails if someone lowers the
    threshold without the commit that says why.
    """
    th = gates["S2"]["thresholds"]
    assert th["parsed_blocks_min"] == 182250
    low = summarise([rec("Mathlib.A", n_theorem_headers=1, n_parsed_pairs=1)])
    by_key = {m["key"]: m for m in measurements(low, th)}
    assert by_key["corpus.parsed_blocks_v2"]["verdict"] == "fail"
    assert by_key["corpus.theorem_headers_seen"]["verdict"] == "fail"
    assert by_key["corpus.files_extracted"]["verdict"] == "fail"


def test_measurements_pass_at_the_floor_exactly(gates):
    """`>=`, not `>`: reproducing the regex baseline exactly is not a regression."""
    th = gates["S2"]["thresholds"]
    s = summarise([rec("Mathlib.A", n_theorem_headers=th["theorem_headers_min"],
                       n_parsed_pairs=th["parsed_blocks_min"])])
    by_key = {m["key"]: m for m in measurements(s, th)}
    assert by_key["corpus.parsed_blocks_v2"]["verdict"] == "pass"
    assert by_key["corpus.theorem_headers_seen"]["verdict"] == "pass"


def test_measurements_cover_every_key_gates_toml_requires(gates):
    """The four `required_measurements` must be produced, or S2 renders INCOMPLETE by construction."""
    required = set(gates["S2"]["required_measurements"])
    produced = {m["key"] for m in measurements(summarise([]), gates["S2"]["thresholds"])}
    assert required <= produced, f"missing: {sorted(required - produced)}"


def test_a_span_mismatch_anywhere_fails_the_gate(gates):
    """S2's `do_not_proceed_if` is explicit: the REPL is its own oracle for span text.

    A single corpus-wide mismatch means our offset arithmetic is wrong somewhere, and the failure
    mode it guards against — byte offsets passing on ASCII and misaligning on `𝕜` — is invisible in
    aggregate unless it is asserted at zero.
    """
    s = summarise([rec("Mathlib.A", span_stats={"n_spans": 100, "n_mismatched": 1})])
    by_key = {m["key"]: m for m in measurements(s, gates["S2"]["thresholds"])}
    assert by_key["corpus.span_mismatches"]["verdict"] == "fail"


def test_run_stats_reports_rate_and_never_divides_by_zero():
    assert RunStats().as_dict()["files_per_s"] == 0.0
    s = RunStats(n_records=100, wall_s=50.0)
    assert s.as_dict()["files_per_s"] == 2.0


# ══ the heavy tail ═══════════════════════════════════════════════════════════════════════════════
# The first 16-worker corpus run on node1 scheduled the 16 largest modules first, ran them
# concurrently, and every single one blew a 600 s budget — 16 x 600 s of dead time before the run
# even reached the bulk. Uncontended, those files measured 46-108 s each. Two things were wrong and
# both are fixed here: one flat timeout for a superlinear cost, and no bound on heavy concurrency.
def test_the_timeout_scales_with_source_size():
    """Measured uncontended: 2.5 s at 3.4 KB, 7.7 s at 37 KB, 108 s at 75 KB.

    A budget that fits the 3 KB case is absurd for the 75 KB case and vice versa. The ladder keeps
    ~8x headroom at both ends, which absorbs contention without letting a hung file hold a worker for
    an hour.
    """
    from scmd.lean.corpus import file_timeout_for

    assert file_timeout_for(3_400) == 300 + int(12.0 * 3400 / 1024)
    small, mid, big = (file_timeout_for(n) for n in (3_400, 37_000, 75_441))
    assert small < mid < big
    # >= 8x the measured uncontended wall clock at each end.
    assert small >= 8 * 2.5 and mid >= 8 * 7.7 and big >= 8 * 108
    assert big <= 3600, "a backstop, not a schedule: one hung file must not hold a worker all day"


def test_heavy_slots_is_a_fraction_of_the_pool_never_zero():
    """Half the pool. Both bounds come from a measurement rather than from taste.

    16 concurrent heavy elaborations reached 71 GB of 94 and blew every budget, so a cap is needed. A
    THIRD of the pool was the next attempt and it made the gate the bottleneck: the heavy tail is ~4%
    of files but ~30% of elaboration time, so 5 of 16 workers is less than the heavy work needs.
    """
    from scmd.lean.corpus import heavy_slots_for

    assert heavy_slots_for(16) == 8
    assert heavy_slots_for(24) == 12
    assert heavy_slots_for(1) == 2, "a one-worker pool must still admit its heavy files"
    assert heavy_slots_for(0) == 2


def test_the_heavy_gate_only_gates_heavy_files():
    from scmd.lean.corpus import HeavyGate

    g = HeavyGate(slots=2, heavy_bytes=1000)
    assert not g.is_heavy(999) and g.is_heavy(1000)
    # A light file takes no slot, so it can never be blocked by the tail.
    assert g.acquire(500) is False
    assert g.n_admitted == 0
    held = g.acquire(2000)
    assert held is True and g.n_admitted == 1
    g.release(held)
    g.release(False)          # releasing a slot never taken must not over-release the semaphore
    assert g.as_dict()["slots"] == 2


def test_the_heavy_gate_blocks_past_its_slot_count():
    """The gate is the whole mechanism, so `slots` must actually bound concurrency."""
    import threading

    from scmd.lean.corpus import HeavyGate

    g = HeavyGate(slots=1, heavy_bytes=10)
    first = g.acquire(100)
    assert first
    blocked = threading.Event()

    def second():
        g.acquire(100)
        blocked.set()

    t = threading.Thread(target=second, daemon=True)
    t.start()
    assert not blocked.wait(timeout=0.2), "a second heavy file entered a one-slot gate"
    g.release(first)
    assert blocked.wait(timeout=5), "releasing the slot must admit the waiter"
    t.join(timeout=5)


def test_each_job_carries_its_own_size_derived_timeout(paths, tmp_path):
    from scmd.lean.corpus import file_timeout_for

    root = Path(paths.mathlib_root) / CORPUS_SUBDIR
    (root / "Big.lean").write_text("x" * 60_000, encoding="utf-8")
    (root / "Small.lean").write_text("x" * 100, encoding="utf-8")
    holder = {}

    def factory(cfg):
        holder["p"] = FakePool(cfg, ok_result)
        return holder["p"]

    extract_corpus(paths, tmp_path / "out", workers=4, pool_factory=factory, progress_every=0)
    by_key = {j.key: j for j in holder["p"].seen}
    assert by_key["Mathlib.Big"].timeout_s == file_timeout_for(60_000)
    assert by_key["Mathlib.Small"].timeout_s == file_timeout_for(100)
    assert by_key["Mathlib.Big"].timeout_s > by_key["Mathlib.Small"].timeout_s


def test_the_run_reports_what_the_gate_did(paths, tmp_path):
    """A silent cap reads as "covered everything". The gate's admissions and waits are reported."""
    root = Path(paths.mathlib_root) / CORPUS_SUBDIR
    (root / "A.lean").write_text("x" * 100, encoding="utf-8")
    stats = extract_corpus(paths, tmp_path / "out", workers=6, heavy_slots=3, heavy_bytes=50,
                           pool_factory=lambda cfg: FakePool(cfg, ok_result), progress_every=0)
    assert stats.as_dict()["heavy_gate"]["slots"] == 3
    assert stats.as_dict()["heavy_gate"]["heavy_bytes"] == 50


def test_heavy_files_are_interleaved_not_clustered_at_the_front(tmp_path):
    """Descending-by-size + an admission gate is a deadlock in slow motion, and it was measured.

    All 339 heavy files came first, the gate admitted its slots, and the remaining workers blocked on a
    queue holding nothing but more heavy files: 57 files in 13 minutes, CPU pressure at zero, 91 GB of
    94 in use because a blocked worker still holds the environments it already elaborated.

    Interleaving at the corpus's own ratio means every worker always has light work available.
    """
    from scmd.lean.corpus import schedule_files

    root = tmp_path
    heavy, light = [], []
    for i in range(4):
        p = root / f"H{i}.lean"
        p.write_text("x" * (50_000 + i), encoding="utf-8")
        heavy.append(p)
    for i in range(20):
        p = root / f"L{i:02d}.lean"
        p.write_text("x" * (100 + i), encoding="utf-8")
        light.append(p)

    order = schedule_files(heavy + light, heavy_bytes=40_000)
    assert len(order) == 24 and set(order) == set(heavy + light)
    positions = [i for i, p in enumerate(order) if p.name.startswith("H")]
    # 20 light / 4 heavy -> one heavy every 5 light, so no two heavy files are adjacent and the last
    # heavy file starts in the first half rather than at position 3.
    assert positions == [0, 6, 12, 18], positions
    assert all(b - a > 1 for a, b in zip(positions, positions[1:]))
    # Largest first WITHIN each class, so the order is still deterministic and reproducible.
    assert [order[i].name for i in positions] == ["H3.lean", "H2.lean", "H1.lean", "H0.lean"]


def test_schedule_handles_all_heavy_and_all_light(tmp_path):
    from scmd.lean.corpus import schedule_files

    only_light = []
    for i in range(3):
        p = tmp_path / f"L{i}.lean"
        p.write_text("x" * (10 + i), encoding="utf-8")
        only_light.append(p)
    assert [p.name for p in schedule_files(only_light, heavy_bytes=1000)] \
        == ["L2.lean", "L1.lean", "L0.lean"]
    assert [p.name for p in schedule_files(only_light, heavy_bytes=1)] \
        == ["L2.lean", "L1.lean", "L0.lean"]
    assert schedule_files([]) == []


def test_a_heavy_file_closes_its_session_and_a_light_one_does_not(paths, tmp_path):
    """A heavy environment is 2-3 GB and the session keeps it forever otherwise.

    `_healthy`'s Pss check only runs when a worker takes its NEXT job, so a worker that finishes a heavy
    file and then blocks holds that environment indefinitely. Closing at the end of the job is what
    bounds the pool's memory to what is actually in flight.
    """
    root = Path(paths.mathlib_root) / CORPUS_SUBDIR
    (root / "Heavy.lean").write_text("x" * 50_000, encoding="utf-8")
    (root / "Light.lean").write_text("x" * 100, encoding="utf-8")
    closed: list[str] = []

    class Sess:
        def __init__(self, name):
            self.name = name
            self.spent = False

        def retire(self):
            self.spent = True
            closed.append(self.name)

    def handler(job):
        # Run the job body the way ReplPool would, on a session that records being closed.
        sess = Sess(job.key)
        job.work(sess, 60)
        return ok_result(job)

    # `extract_one` needs a session that can `run_file`; stub it out via the payload-free path by
    # patching the module function the job body calls.
    import scmd.lean.corpus as C
    real = C.extract_one
    C.extract_one = lambda session, p, root_, **kw: (
        ReplResult(True, outcome=ReplOutcome.CLEAN), rec(C.module_name_of(p, root_)))
    try:
        extract_corpus(paths, tmp_path / "out", workers=2, progress_every=0,
                       pool_factory=lambda cfg: FakePool(cfg, handler))
    finally:
        C.extract_one = real
    assert closed == ["Mathlib.Heavy"], closed


def test_the_pool_recycles_on_accumulated_memory_not_only_on_a_file_count(paths, tmp_path):
    """Each `run_file` leaves another environment behind, so the ceiling has to be on memory."""
    (Path(paths.mathlib_root) / CORPUS_SUBDIR / "A.lean").write_text("x" * 100, encoding="utf-8")
    holder = {}

    def factory(cfg):
        holder["cfg"] = cfg
        return FakePool(cfg, ok_result)

    extract_corpus(paths, tmp_path / "out", workers=4, pool_factory=factory, progress_every=0)
    assert holder["cfg"].recycle_after_rss_gb == 3.0
    assert holder["cfg"].recycle_after_jobs == 20


def test_summarise_counts_private_declarations_separately(tmp_path):
    """1,550 of mathlib's theorem/lemma headers are `private`, and they must be attributable.

    A private theorem is a legitimate TARGET — its proof is real and its own dependencies are in scope
    — but never a premise, because no other module can cite it. §7 needs to be able to exclude them
    from the premise universe, so the flag travels on every declaration record.
    """
    p = tmp_path / "records.jsonl"
    p.write_text(json.dumps(rec(
        "Mathlib.A", n_theorem_headers=2, n_parsed_pairs=2, n_decls=2, n_theorems=2,
        decls=[decl("Mathlib.A.pub"), decl("Mathlib.A.priv", is_private=True)])) + "\n",
        encoding="utf-8")
    s = summarise(p)
    assert s.declarations == 2 and s.parsed_blocks == 2
    assert s.n_private_decls == 1


def test_the_regex_baseline_travels_with_every_record(tmp_path):
    """Two independent readings of the same file, side by side. The GAP is the measurement.

    The first full corpus pass reported 174,048 parser headers against 183,684 regex headers, and that
    9,636-header gap is what exposed `Lean.Parser.Command.in`. Spread over 2,855 files at a mean of
    3.4 each it was invisible in every per-file check, and obvious the instant the two counts were
    printed together — so the comparison belongs in the record rather than in someone's probe script.
    """
    from scmd.lean.corpus import HEADER_REGEX, file_record

    src = ("/-- doc -/\n@[simp] theorem a : True := trivial\n"
           "private lemma b : True := trivial\n"
           "set_option maxHeartbeats 400000 in\ntheorem c : True := trivial\n"
           "def d : Nat := 0\n")
    assert len(HEADER_REGEX.findall(src)) == 3, "the baseline must see all three headers"

    class FakeExtract:
        module, ok, n_infotree_roots, n_tactics = "M", True, 0, 0
        n_decl_roots = n_theorem_headers = 3
        n_unjoined = n_unjoined_theorem = n_unjoined_private = n_example = 0
        n_wrapped_decls = 1
        n_no_declid = n_unmatched_elaborator = n_elaborator_decls = 0
        keyword_counts: dict = {}
        problems: list = []
        decls: list = []
        theorems: list = []
        parsed_pairs: list = []

        class span_stats:
            @staticmethod
            def as_dict():
                return {}

    r = file_record(FakeExtract(), source=src, rel_path="M.lean", elapsed_s=1.0)
    assert r["n_header_regex"] == 3
    s = summarise([r])
    assert s.regex_headers == 3 and s.theorem_headers_seen == 3
    assert s.files_parser_below_regex == 0 and s.files_parser_above_regex == 0
    assert s.n_wrapped_decls == 1


def test_summarise_flags_files_where_the_two_readings_disagree(tmp_path):
    s = summarise([rec("Mathlib.Low", n_theorem_headers=2, n_header_regex=5),
                   rec("Mathlib.High", n_theorem_headers=7, n_header_regex=4),
                   rec("Mathlib.Same", n_theorem_headers=3, n_header_regex=3)])
    assert s.theorem_headers_seen == 12 and s.regex_headers == 12
    assert s.files_parser_below_regex == 1
    assert s.files_parser_above_regex == 1, (
        "the regex matches inside docstrings and example blocks, so it can be HIGH too — a gap in "
        "either direction is a question, not a verdict"
    )


def test_lean_block_comments_nest_and_the_stripper_knows_it():
    """Non-greedy `/-.*?-/` stops at the first inner `-/` and leaves the rest looking like source.

    `Mathlib/Data/Nat/Squarefree.lean` comments out its obsolete `norm_num` extension with a `/-` at
    line 403 closing at 583, and that region contains a `/-! ... -/` section header at 405. A naive
    stripper leaves 178 lines of commented-out code — including 8 `theorem` headers that the baseline
    counts and the parser correctly does not.
    """
    from scmd.lean.corpus import HEADER_REGEX, strip_lean_comments

    src = ("/- disabled\n"
           "/-! ### a section header inside the disabled block -/\n"
           "theorem commented_out : True := trivial\n"
           "-/\n"
           "theorem real : True := trivial\n")
    assert len(HEADER_REGEX.findall(src)) == 2, "the baseline sees the commented-out one"
    stripped = strip_lean_comments(src)
    assert len(HEADER_REGEX.findall(stripped)) == 1
    assert "commented_out" not in stripped and "real" in stripped
    # Line structure survives, so `^` anchors still mean what they meant.
    assert stripped.count("\n") == src.count("\n")


def test_the_stripper_removes_docstrings_and_line_comments_too():
    from scmd.lean.corpus import HEADER_REGEX, strip_lean_comments

    src = ("/-- Example:\n"
           "theorem in_a_docstring : True := trivial\n"
           "-/\n"
           "-- theorem in_a_line_comment : True := trivial\n"
           "theorem real : True := trivial\n")
    # The baseline already misses the LINE comment: `--` is not whitespace, so `^\s*theorem` cannot
    # match after it. Only the docstring body fools it — which is exactly the case that matters,
    # because module docstrings are where mathlib puts example code.
    assert len(HEADER_REGEX.findall(src)) == 2
    assert len(HEADER_REGEX.findall(strip_lean_comments(src))) == 1
    assert "in_a_docstring" not in strip_lean_comments(src)


def test_both_baselines_travel_with_the_record(tmp_path):
    """The raw baseline is §3.2's own figure; the uncommented one is what it should have been.

    Measured over all 8,169 files: raw 183,730, uncommented 183,482, parser 183,524. The baseline
    carries 248 comment false positives, and the parser sits 42 ABOVE the corrected figure — it finds
    `open X in theorem ...` written on one line, which the regex cannot see.
    """
    from scmd.lean.corpus import file_record

    src = ("/- disabled:\ntheorem hidden : True := trivial\n-/\ntheorem real : True := trivial\n")

    class FakeExtract:
        module, ok, n_infotree_roots, n_tactics = "M", True, 0, 0
        n_decl_roots = n_theorem_headers = 1
        n_unjoined = n_unjoined_theorem = n_unjoined_private = n_example = n_wrapped_decls = 0
        n_no_declid = n_unmatched_elaborator = n_elaborator_decls = 0
        keyword_counts: dict = {}
        problems: list = []
        decls: list = []
        theorems: list = []
        parsed_pairs: list = []

        class span_stats:
            @staticmethod
            def as_dict():
                return {}

    r = file_record(FakeExtract(), source=src, rel_path="M.lean", elapsed_s=1.0)
    assert r["n_header_regex"] == 2
    assert r["n_header_regex_uncommented"] == 1
    s = summarise([r])
    assert s.regex_headers == 2 and s.regex_headers_uncommented == 1


# ══ artifact directories: one constant, three readers (WR-21) ════════════════════════════════════
#
# `deps-summary` is the command CLAUDE.md names as S3's toolchain-free re-derivation, and `make
# report-S3` is the recipe behind "reports are generated, never written". Both defaulted to
# `deps_v2` — the pre-namespace-fix pass — after the corpus had been re-run into `deps_v3`. Nothing
# failed: every gate row still printed PASS, because the drift was in the fourth significant figure.
# That is the failure this project's re-derivability discipline exists to prevent, so the defaults
# now resolve through `corpus.ARTIFACT_DIRS` and these tests keep them from splitting apart again.


class _Cfg:
    """The only attribute the path-resolving commands read."""

    def __init__(self, root: Path):
        self.corpus_root = Path(root)


def test_deps_summary_defaults_to_the_authoritative_pass(tmp_path, monkeypatch, capsys):
    """The default is behaviourally pinned, not just spelled correctly in a constant."""
    import argparse

    from scmd.lean import cli
    from scmd.lean.corpus import DEPS_DIR

    monkeypatch.setattr(cli, "load_host_config", lambda *_a, **_k: _Cfg(tmp_path))
    rc = cli.cmd_deps_summary(argparse.Namespace(host="", out="", write=False))

    # No artifact is present, so the command reports the path it looked for — which is the assertion.
    assert rc == 2
    looked_for = capsys.readouterr().err
    assert str(tmp_path / DEPS_DIR / "deps.jsonl") in looked_for
    assert "deps_v2" not in looked_for, "the superseded pre-namespace-fix pass is not the default"


def test_corpus_path_resolves_every_artifact_and_rejects_an_unknown_one(tmp_path, monkeypatch,
                                                                       capsys):
    import argparse

    from scmd.lean import cli
    from scmd.lean.corpus import ARTIFACT_DIRS

    monkeypatch.setattr(cli, "load_host_config", lambda *_a, **_k: _Cfg(tmp_path))
    for key, name in ARTIFACT_DIRS.items():
        rc = cli.cmd_corpus_path(argparse.Namespace(host="", key=key, file="measurements.json"))
        assert rc == 0
        assert capsys.readouterr().out.strip() == str(tmp_path / name / "measurements.json")

    rc = cli.cmd_corpus_path(argparse.Namespace(host="", key="deps_v3", file=""))
    assert rc == 2, "a directory NAME is not a key; the key is what the Makefile may spell"


def test_no_versioned_artifact_dir_is_written_twice_in_the_source():
    """The names live in `corpus.py`. Anywhere else they are a copy waiting to go stale.

    Exact-match on the literal, so the WR-21 post-mortems in the `cli.py` docstrings — which have to
    say `deps_v2` to be about anything — are prose, not a second definition.
    """
    import ast

    from scmd.common.paths import repo_root
    from scmd.lean import corpus as corpus_mod

    # Scoped to the VERSIONED names. `CORPUS_SUBDIR` is excluded deliberately: "Mathlib" is also a
    # module-name anchor (`extract.py`'s package list), so matching it flags prose-equivalent uses
    # that are not copies of this constant at all. The drift hazard is the version suffix.
    names = set(corpus_mod.ARTIFACT_DIRS.values())
    home = Path(corpus_mod.__file__).resolve()
    offenders = []
    for py in sorted((repo_root() / "scmd").rglob("*.py")) + \
            sorted((repo_root() / "tools").rglob("*.py")):
        if py.resolve() == home:
            continue
        for node in ast.walk(ast.parse(py.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and node.value in names:
                offenders.append(f"{py.relative_to(repo_root())}:{node.lineno} {node.value!r}")
    assert offenders == [], "import the constant from scmd.lean.corpus instead:\n" + \
                            "\n".join(offenders)


def test_the_makefile_asks_the_cli_where_the_artifacts_are():
    """`make report-S3` has to regenerate the report that is COMMITTED, or the rule is decorative."""
    from scmd.common.paths import repo_root
    from scmd.lean.corpus import ARTIFACT_DIRS

    # Recipe and variable lines only. A comment naming an artifact is prose explaining where it
    # lives; it is a RECIPE that spells one that goes stale, because only the recipe is executed.
    lines = [ln for ln in (repo_root() / "Makefile").read_text(encoding="utf-8").splitlines()
             if not ln.lstrip().startswith("#")]
    mk = "\n".join(lines)
    for name in ARTIFACT_DIRS.values():
        assert name not in mk, f"Makefile spells {name!r}; use `cli corpus-path` so it cannot drift"
    assert "corpus-path deps --file measurements.json" in mk
    assert "corpus-path extract --file measurements.json" in mk


def test_a_no_op_resume_does_not_overwrite_the_run_that_produced_the_artifact(tmp_path):
    """`make report-S3` runs `make deps` first. That must not cost the provenance."""
    from scmd.lean.cli import _preserve_run_block

    p = tmp_path / "SUMMARY.json"
    real = {"n_attempted": 8169, "n_failed": 0, "wall_s": 4021.7,
            "pool": {"crashes": 2, "timeouts": 1}}
    p.write_text(json.dumps({"run": real, "summary": {}}), encoding="utf-8")

    noop = RunStats(n_requested=8169, n_skipped_resume=8169)
    kept = _preserve_run_block(p, noop)  # SUMMARY.json shape: the run block is nested
    assert kept["wall_s"] == 4021.7 and kept["pool"]["crashes"] == 2
    assert kept["reverified_no_op"]["n_attempted"] == 0, "the no-op is recorded, not silently dropped"

    # A run that actually did work is the authority on itself.
    did_work = RunStats(n_requested=8169, n_attempted=12, n_records=12)
    assert _preserve_run_block(p, did_work) == did_work.as_dict()

    # Nothing to preserve, no crash.
    assert _preserve_run_block(tmp_path / "absent.json", noop) == noop.as_dict()

    # RUN.json shape: the whole document IS the run block. The canonicalisation pass writes that
    # one, and `make report-S3` re-runs it too.
    r = tmp_path / "RUN.json"
    r.write_text(json.dumps({"n_attempted": 3135, "wall_s": 834.2, "pool": {"crashes": 0}}),
                 encoding="utf-8")
    kept = _preserve_run_block(r, RunStats(n_requested=3135, n_skipped_resume=3135), key=None)
    assert kept["wall_s"] == 834.2 and kept["reverified_no_op"]["n_attempted"] == 0


def test_preserved_provenance_travels_with_the_preserved_run(tmp_path):
    """A kept run block and a rewritten host is a record that looks complete and is wrong."""
    from scmd.lean.cli import _preserve_provenance

    p = tmp_path / "SUMMARY.json"
    p.write_text(json.dumps({"run": {"n_attempted": 8169}, "host": "node1",
                             "mathlib_rev": "fabf563a", "repl_commit": "0cc6026",
                             "env_names": "/data/scmd/lean/env_names_v1.tsv"}), encoding="utf-8")
    fresh = {"host": "hyperlolipop", "mathlib_rev": "fabf563a", "repl_commit": "0cc6026",
             "env_names": "/media/DATA/scmd/lean/env_names_v1.tsv"}

    kept = _preserve_provenance(p, {"n_attempted": 8169, "reverified_no_op": {}}, fresh)
    assert kept["host"] == "node1", "the run happened on node1 and the record has to say so"
    assert kept["env_names"].startswith("/data/scmd"), "the run's name table, not this host's"
    assert kept["reverified_on"] == "hyperlolipop", "who re-derived it is real, just not the run"

    # A run that did work owns its own provenance.
    assert _preserve_provenance(p, {"n_attempted": 12}, fresh) == fresh
    assert _preserve_provenance(tmp_path / "gone.json", {"reverified_no_op": {}}, fresh) == fresh


def test_every_corpus_pass_that_writes_a_run_record_preserves_it_on_a_no_op():
    """The hazard is per-PASS, and it was found once per pass. This asserts it for all of them.

    `_preserve_run_block` landed with the deps pass and `_preserve_provenance` a commit later, both
    after the damage was visible on real data. The extraction pass has the identical shape —
    `make report-S2` begins with `make corpus` — and had neither. A structural check costs nothing
    and is the only thing that covers the pass that has not been written yet.
    """
    import ast

    from scmd.common.paths import repo_root

    src = (repo_root() / "scmd" / "lean" / "cli.py").read_text(encoding="utf-8")
    missing = []
    for fn in ast.walk(ast.parse(src)):
        if not isinstance(fn, ast.FunctionDef) or not fn.name.startswith("cmd_"):
            continue
        body = list(ast.walk(fn))
        consts = {n.value for n in body if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        writes = any(isinstance(n, ast.Attribute) and n.attr == "write_text" for n in body)
        if not writes or not consts & {"SUMMARY.json", "RUN.json"}:
            continue
        called = {n.func.id for n in body if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)}
        need = {"_preserve_run_block"}
        if "SUMMARY.json" in consts:  # the only one of the two that carries host/rev/commit
            need.add("_preserve_provenance")
        for want in sorted(need - called):
            missing.append(f"{fn.name} (line {fn.lineno}) never calls {want}")
    assert missing == [], (
        "a resumed no-op would overwrite the record of the run that produced the artifact:\n"
        + "\n".join(missing))


# ══ value_sep recovery ═══════════════════════════════════════════════════════════════════════════
# `stmt_source + value_sep + proof_source` IS the declaration text — that is the field's definition,
# and it makes the separator recoverable from the source rather than a thing to guess. S2's
# `records.jsonl` predates the field, so anything reading it directly falls through to `Target`'s
# ` := ` default, which is wrong for 3.35% of the corpus **[m]** (134 of 4,000: `' '` x112,
# `'\n  '` x22). Those are declarations whose `stmt_source` already carries the `:=` and the head of
# a term proof; appending ` := ` gives `… ext fun x => := by …`, and Lean answers "unexpected token
# ':='; expected term". Five of the 23 targets S16's gold control failed on are exactly this.
_TERM_HEAD = (
    "import Mathlib\n"
    "\n"
    "theorem cast_trans (h : True) :\n"
    "    True :=\n"
    "  id fun _ => trivial\n"
)


def _row(src: str, stmt: str, proof: str, *, name: str = "cast_trans") -> dict:
    start = src.index(stmt)
    return {"full_name": name, "source_name": name, "module": "M", "file": "M.lean",
            "stmt_source": stmt, "proof_source": proof, "char_start": start,
            "char_end": start + len(src[start:].rstrip("\n")), "prefix_source": "", "opens": []}


def test_value_sep_is_recovered_from_the_source_when_the_record_predates_the_field(tmp_path):
    """The separator here is a single SPACE, not ` := ` — the `:=` is already inside `stmt_source`.

    Asserted as the round trip rather than as a literal, because the round trip is the definition
    and a literal would only pin this one example.
    """
    from scmd.lean.corpus import prepare_targets

    (tmp_path / "M.lean").write_text(_TERM_HEAD, encoding="utf-8")
    stmt = "theorem cast_trans (h : True) :\n    True :=\n  id fun _ =>"
    row = _row(_TERM_HEAD, stmt, "trivial")
    out = prepare_targets([row], tmp_path)[0]
    assert out["value_sep"] == " ", f"got {out['value_sep']!r}, not the source's own separator"
    assert out["stmt_source"] + out["value_sep"] + row["proof_source"] == (
        _TERM_HEAD[row["char_start"]:row["char_end"]]), "the recovery must reproduce the source"


def test_an_explicit_value_sep_is_never_overwritten(tmp_path):
    """`gold_oracle.jsonl` carries the field, which is why S15's oracle reads 1.000000 and never met
    this defect. A recovery that overrode a supplied value would put the two paths back in conflict
    and could only be caught by re-running an 18-minute REPL pass."""
    from scmd.lean.corpus import prepare_targets

    (tmp_path / "M.lean").write_text(_TERM_HEAD, encoding="utf-8")
    stmt = "theorem cast_trans (h : True) :\n    True :=\n  id fun _ =>"
    row = {**_row(_TERM_HEAD, stmt, "trivial"), "value_sep": " <| "}
    assert prepare_targets([row], tmp_path)[0]["value_sep"] == " <| "


def test_no_evidence_means_the_default_stands_rather_than_an_empty_separator(tmp_path):
    """A row with no `char_end` (or a width that says the slices abut) supplies no evidence about
    the separator. Writing `""` there would GLUE the statement to the proof — a silent corruption
    strictly worse than the default it replaced — so the key is left absent for `Target` to default.
    """
    from scmd.lean.corpus import prepare_targets

    (tmp_path / "M.lean").write_text(_TERM_HEAD, encoding="utf-8")
    stmt = "theorem cast_trans (h : True) :\n    True :=\n  id fun _ =>"
    no_end = {k: v for k, v in _row(_TERM_HEAD, stmt, "trivial").items() if k != "char_end"}
    assert "value_sep" not in prepare_targets([no_end], tmp_path)[0]
    abutting = {**_row(_TERM_HEAD, stmt, "trivial"), "char_end": len(stmt) + len("trivial")}
    assert "value_sep" not in prepare_targets([abutting], tmp_path)[0]


# ── GAP-M1-005: the `value_sep`/header recovery reads local bytes with no consistency guard ──────
@pytest.mark.xfail(strict=True,
                   reason="GAP-M1-005: `prepare_targets` slices whatever file the local tree "
                          "holds; a record read against a different mathlib fabricates a "
                          "separator and a header silently on the 3.35%")
def test_a_record_whose_stmt_source_does_not_match_the_local_bytes_is_refused(tmp_path):
    """The recovery is exact ONLY against the tree the record was extracted from.

    `prepare_targets` computes `value_sep = src[char_start + len(stmt_source) : …]` and the header
    from the same offsets, with no check that `src` at `char_start` actually BEGINS with
    `stmt_source`. `contexts_for` deliberately re-roots foreign absolute paths (cross-host is the
    normal case), so a records file from node1 read against a drifted local checkout produces a
    plausible-looking garbage separator and header — silently, and only on the rows whose
    `value_sep` predates the field. One line closes it:
    `src[char_start : char_start + len(stmt_source)] == stmt_source`, raise on mismatch. Fixing
    this closes GAP-M1-005 on the S17 ledger in the same commit.
    """
    from scmd.lean.corpus import prepare_targets

    f = tmp_path / "Mathlib" / "Drifted.lean"
    f.parent.mkdir(parents=True)
    # The local tree moved: a different theorem now sits at these offsets.
    f.write_text("theorem somebody_else : True :=\n  trivial\n", encoding="utf-8")
    row = {"full_name": "t", "source_name": "t", "module": "Mathlib.Drifted",
           "file": "Mathlib/Drifted.lean", "char_start": 0, "char_end": 30,
           "stmt_source": "theorem t : 1 = 1", "proof_source": "rfl",
           "prefix_source": "", "opens": [], "value_sep": None}
    with pytest.raises(Exception, match="stmt_source"):
        prepare_targets([row], tmp_path)


def test_resolve_deps_corpus_refuses_an_unknown_population_before_starting_a_pool(tmp_path):
    """GAP-RUNS-009's repair validates the population EARLY, and that placement is the point.

    Validating inside `deps_one` would be correct and useless: the operator learns the name was
    wrong after the pool imports mathlib into N workers, and learns it as N identical worker
    failures rather than as one message. `resolve_deps_corpus` calls `target_blocks` on an empty
    extract before anything else happens, so a typo costs a second.

    The `pool_factory` here fails loudly if it is ever reached, which is what makes this a test of
    ORDERING rather than of the exception type.
    """
    from scmd.lean.corpus import resolve_deps_corpus
    from scmd.lean.repl import LeanPaths

    def never(_cfg):
        raise AssertionError("a pool was started before the population was validated")

    paths = LeanPaths(library=tmp_path, repl_dir=tmp_path, toolchain_bin=tmp_path,
                      mathlib_root=tmp_path, mathlib_rev="")
    with pytest.raises(ValueError, match="unknown target population"):
        resolve_deps_corpus(paths, tmp_path / "out", object(), files=[],
                            population="elaborated", pool_factory=never)


# ══ fused deps ═══════════════════════════════════════════════════════════════════════════════════
def _fused_result(job: Job) -> JobResult:
    from scmd.lean.corpus import FUSED_DEPS_KEY
    value = rec(job.key)
    value[FUSED_DEPS_KEY] = {"module": job.key, "ok": True, "problems": [], "decls": []}
    return JobResult(job.key, True, ReplResult(True, outcome=ReplOutcome.CLEAN), "", 0, 1, 0.1,
                     value=value)


def test_fused_run_routes_the_deps_record_and_never_writes_the_private_key(paths, tmp_path):
    root = Path(paths.mathlib_root)
    for name in ("A", "B"):
        (root / CORPUS_SUBDIR / f"{name}.lean").write_text("-- x\n", encoding="utf-8")
    out = tmp_path / "out"
    extract_corpus(paths, out, workers=1, progress_every=0, deps_universe=object(),
                   pool_factory=lambda cfg: FakePool(cfg, _fused_result))
    assert modules_already_done(out / "deps.jsonl") == {"Mathlib.A", "Mathlib.B"}
    assert "_fused_deps" not in (out / "records.jsonl").read_text(encoding="utf-8")


def test_fused_resume_redoes_a_module_recorded_without_its_deps_row(paths, tmp_path):
    """A pre-fusion record is not done: skipping it would ship a module with no deps row."""
    root = Path(paths.mathlib_root)
    for name in ("A", "B", "C"):
        (root / CORPUS_SUBDIR / f"{name}.lean").write_text("-- x\n", encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    (out / "records.jsonl").write_text(json.dumps(rec("Mathlib.A")) + "\n"
                                       + json.dumps(rec("Mathlib.B")) + "\n", encoding="utf-8")
    (out / "deps.jsonl").write_text(json.dumps({"module": "Mathlib.B"}) + "\n", encoding="utf-8")
    seen = {}

    def factory(cfg):
        seen["p"] = FakePool(cfg, _fused_result)
        return seen["p"]

    stats = extract_corpus(paths, out, workers=1, progress_every=0, deps_universe=object(),
                           pool_factory=factory)
    assert {j.key for j in seen["p"].seen} == {"Mathlib.A", "Mathlib.C"}
    assert stats.n_skipped_resume == 1


def test_an_unfused_run_writes_no_deps_file(paths, tmp_path):
    root = Path(paths.mathlib_root)
    (root / CORPUS_SUBDIR / "A.lean").write_text("-- x\n", encoding="utf-8")
    out = tmp_path / "out"
    extract_corpus(paths, out, workers=1, progress_every=0,
                   pool_factory=lambda cfg: FakePool(cfg, ok_result))
    assert not (out / "deps.jsonl").exists()


def test_timeout_scale_multiplies_every_per_file_budget(paths, tmp_path):
    from scmd.lean.corpus import file_timeout_for
    root = Path(paths.mathlib_root)
    (root / CORPUS_SUBDIR / "A.lean").write_text("-- x\n" * 500, encoding="utf-8")
    seen = {}

    def factory(cfg):
        seen["p"] = FakePool(cfg, ok_result)
        return seen["p"]

    extract_corpus(paths, tmp_path / "out", workers=1, progress_every=0, pool_factory=factory,
                   timeout_scale=2.5)
    size = (root / CORPUS_SUBDIR / "A.lean").stat().st_size
    assert seen["p"].seen[0].timeout_s == int(file_timeout_for(size) * 2.5)


def test_tolerate_timeouts_reaches_the_pool_config(paths, tmp_path):
    root = Path(paths.mathlib_root)
    (root / CORPUS_SUBDIR / "A.lean").write_text("-- x\n", encoding="utf-8")
    seen = {}

    def factory(cfg):
        seen["cfg"] = cfg
        return FakePool(cfg, ok_result)

    extract_corpus(paths, tmp_path / "o1", workers=1, progress_every=0, pool_factory=factory)
    assert seen["cfg"].retry_timeouts and seen["cfg"].timeouts_count_as_failures
    extract_corpus(paths, tmp_path / "o2", workers=1, progress_every=0, pool_factory=factory,
                   tolerate_timeouts=True)
    assert not seen["cfg"].retry_timeouts and not seen["cfg"].timeouts_count_as_failures
