"""M8's overnight queue — what must be refused at 22:00 rather than discovered at 03:00.

The scheduler is a pure function of `(queue, results, GuardContext)`, which is the whole reason
these tests need no store, no clock, no subprocess and no GPU. Every refusal below is one that
would otherwise cost a night: a horizon that silently is not a horizon, a dependency cycle that
reads as a guard which never cleared, a job that runs twice because the supervisor restarted after
the box rebooted.
"""

from __future__ import annotations

import json
import warnings

import pytest

from scmd.pm.queue import (
    DEFAULT_TIMEOUT_S,
    DURATION_SCHEMA,
    KNOWN_QUEUE_SCHEMAS,
    QUEUE_SCHEMA,
    TIMEOUT_FACTOR,
    QueueDurationWarning,
    Guard,
    GuardContext,
    JobStatus,
    OnFail,
    QueueError,
    append_log,
    next_runnable,
    parse_queue,
    read_log,
    results_from_log,
)

HORIZON = "2026-08-09T10:00:00.000Z"
NOW = 1.7e9


def q(body: str, *, until: str = HORIZON, schema: int = 1) -> str:
    """Schema 1 by default: most tests here are about guards, deps and placement, and a schema-2
    queue would make every one of them restate a duration. The X-043 block below sets schema 2."""
    return f'schema = {schema}\nname = "t"\nuntil = "{until}"\n\n{body}'


def job(jid: str, **kw) -> str:
    extra = "".join(f"{k} = {json.dumps(v)}\n" for k, v in kw.items())
    return f'[[job]]\nid = "{jid}"\ntitle = "{jid}"\nargv = ["/bin/true"]\n{extra}\n'


# ══ what the file must not be allowed to say ═════════════════════════════════════════════════════
def test_a_queue_without_a_horizon_is_refused():
    """The horizon IS the "workload until 10am" contract. A queue without one is a robot with the
    night off and the keys."""
    with pytest.raises(QueueError, match="missing required key 'until'"):
        parse_queue(f'schema = {QUEUE_SCHEMA}\nname = "t"\n' + job("a"))


def test_a_typo_in_a_top_level_key_is_refused_rather_than_ignored():
    """`untl = "..."` with a lenient parser is a queue with no horizon at all, which is exactly the
    failure the horizon exists to prevent — so an unknown key is an error, not a shrug."""
    with pytest.raises(QueueError, match="unknown top-level key"):
        parse_queue(f'schema = {QUEUE_SCHEMA}\nname = "t"\nuntl = "{HORIZON}"\n' + job("a"))


def test_an_unparseable_horizon_is_refused_at_load():
    with pytest.raises(QueueError, match="not a UTC stamp"):
        parse_queue(q(job("a"), until="tomorrow morning"))


def test_a_schema_this_build_does_not_know_is_refused():
    with pytest.raises(QueueError, match="Refusing rather than guessing"):
        parse_queue(f'schema = {QUEUE_SCHEMA + 1}\nname = "t"\nuntil = "{HORIZON}"\n' + job("a"))


def test_argv_must_be_a_list_because_no_shell_is_spawned():
    """A shell string would bring word splitting, globbing and `$(...)` with it. The list is the
    refusal-by-construction that `serve.py` makes for URL-to-path mapping one module along."""
    with pytest.raises(QueueError, match="non-empty list of strings"):
        parse_queue(q('[[job]]\nid = "a"\ntitle = "a"\nargv = "make report"\n'))


def test_duplicate_job_ids_are_refused():
    with pytest.raises(QueueError, match="duplicate job id"):
        parse_queue(q(job("a") + job("a")))


def test_a_dependency_on_a_job_that_does_not_exist_is_refused():
    with pytest.raises(QueueError, match="unknown job"):
        parse_queue(q(job("a", after=["ghost"])))


def test_a_dependency_cycle_is_refused_at_parse():
    """A cycle reports every job `blocked` all night and reads exactly like a guard that never
    cleared. One line of output at 22:00 instead of a morning of archaeology."""
    with pytest.raises(QueueError, match="dependency cycle"):
        parse_queue(q(job("a", after=["b"]) + job("b", after=["a"])))


def test_an_unbounded_timeout_is_refused():
    with pytest.raises(QueueError, match="timeout_s must be > 0"):
        parse_queue(q(job("a", timeout_s=0)))


def test_an_unknown_guard_is_refused_rather_than_never_firing():
    with pytest.raises(QueueError, match="unknown guard"):
        parse_queue(q(job("a", guard="when_i_feel_like_it")))


def test_a_guard_with_the_wrong_arity_is_refused():
    with pytest.raises(QueueError, match="needs an argument"):
        Guard.parse("run_complete")
    with pytest.raises(QueueError, match="takes no argument"):
        Guard.parse("always:something")
    with pytest.raises(QueueError, match="<run_id>:<state>"):
        Guard.parse("run_state:only-a-run-id")


# ══ defaults that encode a decision ══════════════════════════════════════════════════════════════
def test_a_gpu_job_defaults_to_stopping_the_queue_and_a_cpu_job_to_continuing():
    """The asymmetry is the 2026-08-07 `Xid 79`: relaunching onto a card that has fallen off the
    bus produces a second corpse and destroys the evidence of the first. A failed report generator
    has no such property."""
    parsed = parse_queue(q(job("gpu", needs_gpu=True) + job("cpu")))
    assert parsed.job("gpu").on_fail is OnFail.STOP
    assert parsed.job("cpu").on_fail is OnFail.CONTINUE
    assert parsed.job("cpu").timeout_s == DEFAULT_TIMEOUT_S


# ══ the scheduler ════════════════════════════════════════════════════════════════════════════════
def ctx(**kw) -> GuardContext:
    return GuardContext(now=kw.pop("now", NOW), **kw)


def test_jobs_are_offered_in_file_order():
    """The queue is written by a person who put them in the order they meant. A scheduler that
    reorders makes the file unreadable as a plan, which is the file's other job."""
    parsed = parse_queue(q(job("first") + job("second")))
    nxt, _ = next_runnable(parsed, {}, ctx())
    assert nxt.id == "first"


def test_a_job_waits_for_its_dependency_and_says_which_one():
    parsed = parse_queue(q(job("a") + job("b", after=["a"])))
    nxt, decisions = next_runnable(parsed, {"a": JobStatus.RUNNING}, ctx())
    assert nxt is None, "a job already in flight must not be offered a second time"
    by_id = {d.job_id: d for d in decisions}
    assert by_id["a"].status is JobStatus.RUNNING
    assert by_id["b"].status is JobStatus.BLOCKED and "['a']" in by_id["b"].reason


def test_a_guard_argument_containing_colons_survives_parsing():
    """A UTC stamp has three colons and an absolute path may have any number. Splitting the
    argument on `:` refuses a correct queue, which is how this was found."""
    g = Guard.parse("after_utc:2026-08-09T09:00:00.000Z")
    assert g.args == ("2026-08-09T09:00:00.000Z",)
    assert str(g) == "after_utc:2026-08-09T09:00:00.000Z"
    assert Guard.parse("file_exists:/data/scmd/runs/x/ckpt/step_00263800.done").args == (
        "/data/scmd/runs/x/ckpt/step_00263800.done",)
    assert Guard.parse("run_state:s17-pilot40m-ar:complete").args == ("s17-pilot40m-ar", "complete")


def test_a_job_whose_dependency_failed_is_skipped_not_blocked_forever():
    """`blocked` would be re-reported every 60-second poll until the horizon, burying the morning
    report under 720 identical lines. Unreachable is a terminal fact and is stated once."""
    parsed = parse_queue(q(job("a") + job("b", after=["a"])))
    nxt, decisions = next_runnable(parsed, {"a": JobStatus.FAILED}, ctx())
    assert nxt is None
    assert decisions[0].status is JobStatus.SKIPPED
    assert "did not succeed" in decisions[0].reason


def test_the_horizon_stops_new_work_and_says_so():
    parsed = parse_queue(q(job("a")))
    nxt, decisions = next_runnable(parsed, {}, ctx(now=parsed.until_epoch + 1))
    assert nxt is None
    assert decisions[0].status is JobStatus.SKIPPED and "horizon" in decisions[0].reason


def test_a_run_complete_guard_reads_the_job_board_state():
    """The guard layer is where all waiting happens — never inside `GpuLease`, whose non-blocking
    refusal is the property the whole design is protecting."""
    parsed = parse_queue(q(job("eval", guard="run_complete:s17-pilot40m-ar")))
    running = ctx(run_states={"s17-pilot40m-ar": "running"},
                  run_detail={"s17-pilot40m-ar": "(step 164,524/263,800)"})
    nxt, decisions = next_runnable(parsed, {}, running)
    assert nxt is None
    assert "164,524/263,800" in decisions[0].reason, (
        "a blocked job must say WHY in terms a 9am reader can act on")

    done = ctx(run_states={"s17-pilot40m-ar": "complete"})
    nxt, _ = next_runnable(parsed, {}, done)
    assert nxt is not None and nxt.id == "eval"


def test_a_guard_naming_a_run_the_store_has_never_seen_blocks_rather_than_fires():
    parsed = parse_queue(q(job("eval", guard="run_complete:typo-in-the-run-id")))
    nxt, decisions = next_runnable(parsed, {}, ctx(run_states={"real": "complete"}))
    assert nxt is None
    assert "no such run in the store" in decisions[0].reason


def test_an_after_utc_guard_holds_a_job_until_its_hour():
    parsed = parse_queue(q(job("report", guard="after_utc:2026-08-09T09:00:00.000Z")))
    from scmd.train.metrics import utc_epoch

    due = utc_epoch("2026-08-09T09:00:00.000Z")
    assert next_runnable(parsed, {}, ctx(now=due - 60))[0] is None
    assert next_runnable(parsed, {}, ctx(now=due + 1))[0] is not None


def test_a_terminal_job_is_never_offered_again():
    parsed = parse_queue(q(job("a") + job("b")))
    nxt, _ = next_runnable(parsed, {"a": JobStatus.OK}, ctx())
    assert nxt.id == "b"


# ══ the durable record ═══════════════════════════════════════════════════════════════════════════
def test_the_log_replays_into_results_so_a_restart_does_not_rerun_finished_work(tmp_path):
    """node1 rebooted at Q-Code 52 on 2026-08-07 and needed the PSU switch cut. A supervisor that
    re-ran everything on restart would re-launch a GPU job that had already succeeded."""
    log = tmp_path / "queue-log.jsonl"
    append_log(log, {"queue": "t", "job": "a", "status": "running"})
    append_log(log, {"queue": "t", "job": "a", "status": "ok"})
    append_log(log, {"queue": "t", "job": "b", "status": "blocked", "reason": "waiting"})
    results = results_from_log(log, queue_name="t")
    assert results == {"a": JobStatus.OK}, "only terminal statuses are results"


def test_a_half_written_last_line_does_not_destroy_the_night(tmp_path):
    """What `kill -9` mid-fsync leaves. The rest of the night is still evidence."""
    log = tmp_path / "queue-log.jsonl"
    append_log(log, {"queue": "t", "job": "a", "status": "ok"})
    with open(log, "a", encoding="utf-8") as fh:
        fh.write('{"queue": "t", "job": "b", "st')
    assert results_from_log(log, queue_name="t") == {"a": JobStatus.OK}
    assert len(read_log(log)) == 1


def test_a_log_entry_from_another_queue_is_not_replayed_into_this_one(tmp_path):
    log = tmp_path / "queue-log.jsonl"
    append_log(log, {"queue": "last-night", "job": "a", "status": "ok"})
    assert results_from_log(log, queue_name="tonight") == {}


def test_every_log_line_carries_its_own_timestamp(tmp_path):
    log = tmp_path / "queue-log.jsonl"
    append_log(log, {"queue": "t", "job": "a", "status": "ok"})
    assert read_log(log)[0]["at"].endswith("Z")


# ══ round trip ═══════════════════════════════════════════════════════════════════════════════════
def test_a_realistic_queue_parses_and_schedules_in_order():
    # Written as a NEW queue is (schema 2, X-043): every job carries its duration and its source.
    dur = {"expected_minutes_source": "test fixture (no card)"}
    text = q(
        job("wait-ar", guard="run_complete:s17-pilot40m-ar", timeout_s=60,
            expected_minutes=0.5, **dur)
        + job("eval-ar", after=["wait-ar"], needs_gpu=True, timeout_s=7200,
              expected_minutes=60, **dur)
        + job("decide-r4", after=["eval-ar"], expected_minutes=5, **dur),
        schema=DURATION_SCHEMA,
    )
    parsed = parse_queue(text)
    assert parsed.warnings == ()
    assert [j.id for j in parsed.jobs] == ["wait-ar", "eval-ar", "decide-r4"]
    assert parsed.job("eval-ar").needs_gpu and parsed.job("eval-ar").on_fail is OnFail.STOP

    state = ctx(run_states={"s17-pilot40m-ar": "running"})
    assert next_runnable(parsed, {}, state)[0] is None

    done = ctx(run_states={"s17-pilot40m-ar": "complete"})
    assert next_runnable(parsed, {}, done)[0].id == "wait-ar"
    assert next_runnable(parsed, {"wait-ar": JobStatus.OK}, done)[0].id == "eval-ar"
    assert next_runnable(parsed, {"wait-ar": JobStatus.OK, "eval-ar": JobStatus.OK},
                         done)[0].id == "decide-r4"


# ══ the supervisor's one rewrite ═════════════════════════════════════════════════════════════════
def test_a_bare_python_in_argv_becomes_this_interpreter():
    """node1 runs a conda env, and a bare `python` from a detached ssh command or a systemd unit
    resolves through a PATH that is not that env. The failure is silent: `import torch` finds the
    orphaned 3.13 tree, or nothing. Only the bare word is rewritten — an explicit path is honoured.
    """
    import sys

    from scmd.pm.supervisor import resolve_argv

    assert resolve_argv(["python", "-m", "scmd.pm.cli"])[0] == sys.executable
    assert resolve_argv(["python3", "-c", "pass"])[0] == sys.executable
    assert resolve_argv(["/usr/bin/python3", "-c", "pass"])[0] == "/usr/bin/python3"
    assert resolve_argv(["rsync", "-a", "python"]) == ["rsync", "-a", "python"]
    assert resolve_argv([]) == []


# ══ the lease deadlock, and the guard that was missing ══════════════════════════════════════════
# `needs_gpu` is the one field in this schema whose CORRECT value reads like a mistake. It does not
# mean "this job uses the card"; it means "the supervisor must hold the lease FOR it". A trainer
# takes its own lease, so the right answer for a trainer is `false`, and every reviewer wants to
# change it. `049764e` (S32) is one queue file where it was `true` and the arm died in a second.


def _queue_with(argv: list[str], *, needs_gpu: bool) -> str:
    import json
    return (
        'schema = 1\nname = "q"\nuntil = "2030-01-01T00:00:00.000Z"\n\n'
        f'[[job]]\nid = "j"\ntitle = "t"\nargv = {json.dumps(argv)}\n'
        f"needs_gpu = {str(needs_gpu).lower()}\n"
    )


def test_needs_gpu_on_a_trainer_is_refused_because_it_deadlocks_against_its_own_lease():
    """The supervisor takes the lease, the child asks for the same lock, and `GpuLease` REFUSES
    rather than waits — flock is per open-file-description, so the child's own fd loses. Measured
    once already: the arm died in about a second naming the supervisor's `tier=pm-queue` holder."""
    argv = ["python", "-m", "scmd.train.run", "--config", "configs/micro.toml"]
    with pytest.raises(QueueError, match="takes its own GpuLease"):
        parse_queue(_queue_with(argv, needs_gpu=True))


def test_needs_gpu_on_a_sweep_is_refused_too_because_the_deadlock_is_transitive():
    """`tools/sweep.py` never leases anything itself — it spawns `scmd.train.run`, which does. The
    first version of this check only knew about the trainer and would have missed
    `2026-08-08-laptop-night.toml`."""
    argv = ["python", "tools/sweep.py", "--batch", "lr", "--steps", "4000"]
    with pytest.raises(QueueError, match="takes its own GpuLease"):
        parse_queue(_queue_with(argv, needs_gpu=True))


def test_a_trainer_with_needs_gpu_false_is_accepted_because_that_is_the_correct_value():
    """The half that matters: the guard must not push anyone toward the value that deadlocks."""
    argv = ["python", "-m", "scmd.train.run", "--config", "configs/micro.toml"]
    q = parse_queue(_queue_with(argv, needs_gpu=False))
    assert q.jobs[0].needs_gpu is False
    # ... and `on_fail` then defaults to `continue`, which is the documented pairing.
    assert q.jobs[0].on_fail is OnFail.CONTINUE


def test_needs_gpu_is_still_accepted_on_a_job_that_takes_no_lease_of_its_own():
    """`sampler_screen.py` and friends genuinely need the supervisor to hold the lease. The guard
    is about ONE combination, not about the field."""
    argv = ["python", "tools/measure/sampler_screen.py", "--variants", "all"]
    q = parse_queue(_queue_with(argv, needs_gpu=True))
    assert q.jobs[0].needs_gpu is True
    assert q.jobs[0].on_fail is OnFail.STOP


def test_every_committed_queue_file_still_parses():
    """The guard that did not exist. `plan/queue/*.toml` are committed evidence AND executable
    instructions, and nothing checked they could still be read — so a tightened parser could
    silently strand forty of them. Adding the deadlock refusal above turned exactly one red
    (`2026-08-08-laptop-night.toml`, a `tools/sweep.py` job at `needs_gpu = true`), which is the
    latent bug it was written to find; that file is corrected in the same commit."""
    from pathlib import Path

    from scmd.common.paths import repo_root

    files = sorted((repo_root() / "plan" / "queue").glob("*.toml"))
    assert len(files) >= 40, "queue files vanished; this test guards a directory that must grow"
    refused: list[str] = []
    for f in files:
        try:
            # X-043's legacy warning fires on most of these by design; it is asserted in the X-043
            # block, and here it would only bury the one line this test exists to print.
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", QueueDurationWarning)
                parse_queue(f.read_text(encoding="utf-8"), source=str(f))
        except QueueError as exc:  # pragma: no cover - the assertion below is the report
            refused.append(f"{Path(f).name}: {exc}")
    assert not refused, "committed queue files no longer parse:\n  " + "\n  ".join(refused)


# ══ X-043 — a declared duration behind every timeout ═════════════════════════════════════════════
# Three kills from a `timeout_s` derived from a design estimate, not a measured rate: P17 Phase 0k
# (13 of 16 branches written), and [S43f]'s training queues (`d06cf8d`, three kills; the measured
# rate was committed at `4295cef` 47 h before the first). Every session held every term of the
# product and none formed it. The field is the forcing function: the file does not load until
# someone writes the rate down.

SRC = "s43f-none-s1 ms/step p50 721 (ada-24g) x 252,300 steps"


def test_x043_a_timeout_below_twice_the_declared_duration_is_refused_naming_job_numbers_and_rule():
    text = q(job("train", timeout_s=7199, expected_minutes=60, expected_minutes_source=SRC),
             schema=DURATION_SCHEMA)
    with pytest.raises(QueueError) as exc:
        parse_queue(text, source="x.toml")
    msg = str(exc.value)
    assert "'train'" in msg                       # the job
    assert "7199" in msg and "60" in msg          # both numbers
    assert "7200" in msg                          # the floor it missed
    assert "timeout_s >= 2 x expected_minutes" in msg   # the rule
    assert "X-043" in msg


def test_x043_a_timeout_at_or_above_twice_is_accepted():
    for t in (7200, 7201, 86400):
        parsed = parse_queue(q(job("train", timeout_s=t, expected_minutes=60,
                                   expected_minutes_source=SRC), schema=DURATION_SCHEMA))
        j = parsed.job("train")
        assert j.expected_minutes == 60.0
        assert j.expected_minutes_source == SRC
        assert j.timeout_ratio == pytest.approx(t / 3600.0)
        assert parsed.warnings == ()


def test_x043_the_default_timeout_is_checked_too():
    """The 3,600 s default is itself an undeclared estimate: a 45-minute job relying on it has a
    1.33x margin, and that is the same kill. Declared, it is refused; with timeout_s raised, not."""
    with pytest.raises(QueueError, match="below 2 x expected_minutes"):
        parse_queue(q(job("eval", expected_minutes=45, expected_minutes_source=SRC),
                      schema=DURATION_SCHEMA))
    parsed = parse_queue(q(job("eval", expected_minutes=30, expected_minutes_source=SRC),
                           schema=DURATION_SCHEMA))
    assert parsed.job("eval").timeout_s == DEFAULT_TIMEOUT_S


def test_x043_a_declared_duration_without_its_source_is_refused():
    for src in ({}, {"expected_minutes_source": ""}, {"expected_minutes_source": "   "}):
        with pytest.raises(QueueError, match="no expected_minutes_source"):
            parse_queue(q(job("train", timeout_s=86400, expected_minutes=60, **src),
                          schema=DURATION_SCHEMA))
    # ...and in a legacy file too: a duration someone wrote down is checked whatever the version.
    with pytest.raises(QueueError, match="no expected_minutes_source"):
        parse_queue(q(job("train", timeout_s=86400, expected_minutes=60), schema=1))


def test_x043_a_source_without_a_duration_is_refused():
    with pytest.raises(QueueError, match="without expected_minutes"):
        parse_queue(q(job("train", timeout_s=86400, expected_minutes_source=SRC), schema=1))


def test_x043_schema_2_requires_a_declared_duration_on_every_job():
    for kw in ({"timeout_s": 86400}, {}):
        with pytest.raises(QueueError, match="requires expected_minutes") as exc:
            parse_queue(q(job("train", **kw), schema=DURATION_SCHEMA), source="x.toml")
        assert "'train'" in str(exc.value)


def test_x043_a_bad_duration_value_is_refused():
    for bad in (0, -5, "an hour", True):
        with pytest.raises(QueueError, match="expected_minutes must be"):
            parse_queue(q(job("j", timeout_s=86400, expected_minutes=bad,
                              expected_minutes_source=SRC), schema=DURATION_SCHEMA))


def test_x043_a_legacy_timeout_loads_with_a_warning_naming_the_job():
    text = q(job("old-train", timeout_s=21600) + job("old-report"), schema=1)
    with pytest.warns(QueueDurationWarning, match="'old-train'") as rec:
        parsed = parse_queue(text, source="legacy.toml")
    texts = [str(w.message) for w in rec if issubclass(w.category, QueueDurationWarning)]
    # Exactly one: the job on the default timeout loads silently, as it always did.
    assert len(texts) == 1 and "21600" in texts[0] and "legacy schema 1" in texts[0]
    assert parsed.warnings == tuple(texts)
    assert parsed.job("old-train").expected_minutes is None
    assert parsed.job("old-train").timeout_ratio is None


def test_x043_the_schema_bump_is_the_switch_and_both_schemas_load():
    assert QUEUE_SCHEMA == DURATION_SCHEMA == 2
    assert KNOWN_QUEUE_SCHEMAS == (1, 2)
    assert TIMEOUT_FACTOR == 2.0


#: Queue files dated on or after this day must be schema >= DURATION_SCHEMA. Not the commit day:
#: queues dated up to 2026-10-15 were already written, live or placed, on unmerged branches
#: (`exp/tree-train`, `orch/s43h-arm3-placement`) when X-043 landed, and a cutoff that turned them
#: red on merge would punish a file for predating the rule.
NEW_QUEUE_CUTOFF = "2026-10-16"
#: The same reason, one branch further: `v6/gen1` was cut from `orch/tt-2026-10-16`, whose queues
#: dated 2026-10-16/17 were written (feffe96, 5212248, 752154e, 5f02a88) and RAN as schema 1 before
#: X-043's parser reached that line (schema 2 was ported onto gen1 on 2026-10-25). They are records
#: of placed runs, not templates; named here one by one so no new file can hide among them.
ORCH_TT_SCHEMA1_RECORDS = frozenset({
    "2026-10-16-node1-x067-tail-s2-r2.toml", "2026-10-16-node1-x068-tree-ar-s1.toml",
    "2026-10-16-third-gpu0-x075-e3d4-s1.toml", "2026-10-16-third-gpu1-x075-e4d7-s2.toml",
    "2026-10-16-top-gpu0-x075-e3d4-s2.toml", "2026-10-16-top-gpu1-x075-e6d5-s2.toml",
    "2026-10-17-node1-x067-tail-s2-r3.toml", "2026-10-17-top-gpu1-x075-e6d5.toml",
    "2026-10-17-ws4090-x066-tail-s2-r2.toml",
})


def test_x043_every_new_queue_file_declares_durations():
    """The durable half. The parser enforces durations only when a file says schema 2, so nothing
    but this test stops a new queue being written as schema 1 by copying an old one — which is how
    every queue file in this directory has been written."""
    import re
    import tomllib

    from scmd.common.paths import repo_root

    files = sorted((repo_root() / "plan" / "queue").glob("*.toml"))
    stale: list[str] = []
    for f in files:
        m = re.match(r"(\d{4}-\d{2}-\d{2})-", f.name)
        assert m, f"{f.name}: queue files are named YYYY-MM-DD-<host>-<what>.toml"
        if m.group(1) < NEW_QUEUE_CUTOFF or f.name in ORCH_TT_SCHEMA1_RECORDS:
            continue
        schema = int(tomllib.loads(f.read_text(encoding="utf-8")).get("schema", 0))
        if schema < DURATION_SCHEMA:
            stale.append(f"{f.name}: schema {schema}")
    assert not stale, (f"queue files dated >= {NEW_QUEUE_CUTOFF} must be schema "
                       f">= {DURATION_SCHEMA} and declare expected_minutes + "
                       "expected_minutes_source on every job (X-043):\n  " + "\n  ".join(stale))


# ══ placement — which card a queue is FOR ════════════════════════════════════════════════════════
# A card is selected by TWO environment variables and nothing checked either. Queue files are NAMED
# for their card (`2026-08-31-ws5080-gpu1-telebag.toml`) and the launch line is a header comment a
# human retypes. Drop `CUDA_VISIBLE_DEVICES=1` and the whole file runs on card 0, takes card 0's
# lease, and records `ws-rtx5080-gpu1` as its host — succeeding against the wrong silicon while
# every artifact names the right one. GAP-M7-008 makes that more than a labelling error: a contrast
# whose arms were meant to share a card silently did not.


def _placed(host_id: str = "", cvd: str = "") -> str:
    extra = "".join(f'{k} = "{v}"\n' for k, v in
                    (("host_id", host_id), ("cuda_visible_devices", cvd)) if v)
    return (
        'schema = 1\nname = "q"\nuntil = "2030-01-01T00:00:00.000Z"\n' + extra +
        '\n[[job]]\nid = "j"\ntitle = "t"\nargv = ["echo", "hi"]\n'
    )


class _Cfg:
    def __init__(self, name: str) -> None:
        self.name = name


def test_a_queue_may_declare_the_card_it_is_for():
    q = parse_queue(_placed("ws-rtx5080-gpu1", "1"), source="x.toml")
    assert q.host_id == "ws-rtx5080-gpu1"
    assert q.cuda_visible_devices == "1"


def test_a_queue_launched_under_the_wrong_scmd_host_is_refused_before_anything_starts():
    from scmd.pm.supervisor import PlacementError, check_placement

    q = parse_queue(_placed("ws-rtx5080-gpu1", "1"), source="x.toml")
    with pytest.raises(PlacementError, match="resolved SCMD_HOST"):
        check_placement(q, _Cfg("ws-rtx5080-bottom"), {})


def test_the_right_host_with_the_mask_missing_is_still_refused():
    """THE FAILURE THAT WOULD OTHERWISE BE SILENT. `SCMD_HOST` alone picks the right TOML — the
    right lock path, the right dashboard port, the right recorded host — while torch, with no mask,
    numbers the FIRST visible card 0. Everything about the run looks correct except which GPU it
    used, and nothing else in the system can tell."""
    from scmd.pm.supervisor import PlacementError, check_placement

    q = parse_queue(_placed("ws-rtx5080-gpu1", "1"), source="x.toml")
    with pytest.raises(PlacementError, match="cuda_visible_devices"):
        check_placement(q, _Cfg("ws-rtx5080-gpu1"), {})
    with pytest.raises(PlacementError, match="cuda_visible_devices"):
        check_placement(q, _Cfg("ws-rtx5080-gpu1"), {"CUDA_VISIBLE_DEVICES": "0"})


def test_the_correct_placement_is_accepted():
    from scmd.pm.supervisor import check_placement

    q = parse_queue(_placed("ws-rtx5080-gpu1", "1"), source="x.toml")
    check_placement(q, _Cfg("ws-rtx5080-gpu1"), {"CUDA_VISIBLE_DEVICES": "1"})


def test_an_undeclared_queue_is_unchecked_so_the_committed_forty_are_unaffected():
    """Optional on purpose: forty committed queue files predate this field and are the record of
    what was run. A queue that declares neither is checked exactly as much as it was before."""
    from scmd.pm.supervisor import check_placement

    check_placement(parse_queue(_placed()), _Cfg("anything"), {})
    check_placement(parse_queue(_placed()), _Cfg("anything"), {"CUDA_VISIBLE_DEVICES": "7"})


def test_an_empty_mask_declaration_means_unchecked_and_zero_means_zero():
    '''`""` and `"0"` are different: the first is "do not check", the second is "must be exactly 0".
    Conflating them would make `cuda_visible_devices = "0"` — the correct declaration for every
    single-card host — silently unenforced.'''
    from scmd.pm.supervisor import PlacementError, check_placement

    check_placement(parse_queue(_placed("h", "")), _Cfg("h"), {})
    with pytest.raises(PlacementError):
        check_placement(parse_queue(_placed("h", "0")), _Cfg("h"), {})
    check_placement(parse_queue(_placed("h", "0")), _Cfg("h"), {"CUDA_VISIBLE_DEVICES": "0"})
