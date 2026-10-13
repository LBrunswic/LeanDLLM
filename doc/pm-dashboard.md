# The management view — jobs, horizon, and the daily cadence

**Slices 1–2, 2026-08-08.** What exists today is the job board with real ETAs, the overnight
queue and its supervisor, the management registers, and the hourly snapshot that gives slice 3
something to be a history *of*. The evolution view, the report generator and the rendered pages
are slices 3–5, sketched at the end.

This document is **prose**, and `plan/plan.md`'s authority table binds it: it may not state a
threshold (that is `config/gates.toml`), a stage status (`reports/SCOREBOARD.md`), or an `[m]`
figure of its own (`reports/*.json`). Every number below is quoted from one of those, from the
metric store, or is marked as a projection.

---

## Why this exists

The maintainer's job on this project is ideation, high-level direction, strategic choice and deep
technical judgement. None of those is served by reading a metric store. What they need is: **what
is running and when does it end, what changed since yesterday, what decision is owed, and what
should I read to stay ahead of the technical choices.**

The project already produces almost all of the underlying facts — nineteen stage reports, a
computed scoreboard, a pre-registered gate file, thirteen gap ledgers, seventy-eight audit
findings, a 3M-row metric store. What it has never had is a **management view over them**, a
**schedule**, or a **cadence**. Those three are what this adds. It restates nothing: every panel
reads an existing authority.

---

## The three surfaces, from one generator

| surface | what it is for | authority |
|---|---|---|
| **In the repo**, `doc/pm/<date>-daily.html` | the record. `git diff` between two mornings *is* the project's evolution history, for free | source of truth |
| **HTML on node1** (`ssh -L`) | the live view during a run, 15-second refresh, same renderer | derived |
| **Published page** | one stable URL to open at 09:00, from anywhere | derived |

The daily report is written into the repo **first** and published from a copy. That ordering was
learned the same day it was designed: the first edition was authored in a scratch directory, which
was cleaned mid-session, and only the published copy survived. A report that exists solely as a
deployed page has no history and cannot be diffed against yesterday's — which is the whole reason
the repo is the source of truth here.

A dashboard whose only artifact is a running process has no history at all — which is the failure
`reports/` was built to avoid one module along.

---

## The cadence

| when | who | what |
|---|---|---|
| **hourly** | node1 cron | mechanical snapshot: run progress, ETA, gate state, git head. Always runs, agent or no agent |
| **22:00** | agent session | write tomorrow's queue, `check` it, hand off. The horizon is written into the file |
| **overnight** | node1 supervisor | drains the queue, one job at a time, honouring the GPU lease |
| **09:00** | agent session | the daily report: what happened, what it means, what decision is owed, what to read |

The split is deliberate. **Mechanical reliability where it matters, judgement where it matters.**
If no agent runs, the hourly snapshot still accumulates and the morning report is late rather than
absent. If node1 is down, the report says so instead of being empty.

---

## PRINCE2, mapped onto what already exists

The project is already PRINCE2-shaped; it was simply never described that way. Nothing below is a
new artifact — every row names a file that exists today.

| PRINCE2 | in this project | authority |
|---|---|---|
| Business case (continued justification) | C1/C2/C3 and the **R4 kill gate** | `whitepaper.md`, `CLAUDE.md` |
| Management stages | the eleven phases **P0…P10** | `plan/plan.md` |
| Stage plans | each phase's `objective.md` | `plan/P*/objective.md` |
| Product descriptions | the module contracts (owns / must not own) | `plan/P*/objective.md` |
| Quality register + tolerances | pre-registered thresholds and their bands | `config/gates.toml` |
| Quality results | one JSON + rendered MD per stage | `reports/<stage>-*.json` |
| Highlight report | **the 09:00 daily report** | new — slice 4 |
| Checkpoint report | the run heartbeat and the job board | `scmd.pm.cli jobs` |
| Exception report | a fired `do_not_proceed_if` clause | `config/gates.toml`, `WORK_REVIEW.md` |
| Risk register | §10's **R1–R15**, with computed states | `queries.py:risk_rows` |
| Issue register | the gap ledgers + the audit findings | `reports/gaps/*.json`, `WORK_REVIEW.md` |
| Stage boundary / end-stage assessment | `SCOREBOARD.md` going green, plus a `stage-audit` pass | `reports/SCOREBOARD.md` |
| Project board / executive | the maintainer | — |
| Project manager / team manager | the agent | — |

**Two PRINCE2 concepts the project does *not* have, and both are real gaps.** There is no
**tolerance on time or cost** anywhere — thresholds are all quality thresholds, and nothing says
what schedule slip or GPU-day spend triggers an exception. And there is no **lessons log** distinct
from `CLAUDE.md`, which currently carries lessons, state, and orientation in one 100 KB file.

---

## What is built

```
scmd/pm/jobs.py         liveness + ETA over the metric store, read-only
scmd/pm/queue.py        the overnight queue: schema, guards, pure scheduler, append-only log
scmd/pm/supervisor.py   drains a queue on the host that owns the card
scmd/pm/registers.py    the management registers over reports/, the gap ledgers and WORK_REVIEW
scmd/pm/snapshot.py     one JSONL line an hour — the series slice 3 reads
scmd/pm/cli.py          `jobs` and `status`, as text or Markdown
```

```bash
python -m scmd.pm.cli jobs                                # what is running, and when it ends
python -m scmd.pm.cli status                              # red stages, live issues, work ahead
python -m scmd.pm.supervisor check --queue <f> --live     # would tonight's plan actually run?
python -m scmd.pm.supervisor run --queue <f>              # drain it, honouring the GPU lease
python -m scmd.pm.snapshot                                # append this hour's record
```

77 unit tests. Every one is named after a wrong answer a plausible implementation gives.

**Queue schema 2 — a declared duration behind every timeout (X-043, 2026-10-13).** A schema-2 queue
file declares, on EVERY job, `expected_minutes` and `expected_minutes_source` — the measured rate the
duration came from (a run id or metric path) and the card class — and `parse_queue` refuses the file
at load if any job's `timeout_s` (or the 3,600 s default) is below **2 × expected_minutes × 60**. A
schema-1 file still loads, so the committed record and the live fleet queues are untouched; each
schema-1 job that sets `timeout_s` without a duration raises a `QueueDurationWarning` naming it, and
`supervisor check` prints every job's timeout/expected ratio. A duration declared in a schema-1 file
is checked too. `tests/unit/test_pm_queue.py` refuses any `plan/queue/` file dated on or after
2026-10-16 that is not schema 2. **Write new queues as schema 2**; a host whose checkout predates
this change refuses a schema-2 file loudly ("this build knows [1]"), so pull before launching. Why:
v5e post-mortem §6 defect #3 — the third kill from a timeout set from a design estimate.

**The hourly cron is installed on node1** (minute 7, so it does not pile up on the hour):

```
7 * * * * cd $HOME/LeanDLLM && PYTHONNOUSERSITE=1 $HOME/miniconda3/envs/scmd/bin/python \
          -m scmd.pm.snapshot >> /data/scmd/pm/cron.log 2>&1
```

It appends ~1 KB an hour to `$data_root/pm/history.jsonl` and is read-only over the metric store.
Remove it with `crontab -e`.

### The registers, and the one thing they have to get right

A stage's report and its gap ledger are committed together and never edited — that is what makes
them evidence. The consequence is that **a gap which moves after a stage ships exists in two
ledgers with two different states, and ten of them do today.** `GAP-RUNS-004` reads
`open-blocks-S17` in `S16.json` and `fix-landed-at-S17` in `S17.json`; `GAP-F2-001` reads
`open-not-yet-under-test` in `S4.json` and `closed-at-S6` in `S6.json`.

A naive union double-counts every one and prints the superseded state beside the live one — which
is how a first pass reported 34 open issues when the resolved count is 56 issues, 32 live. The
later stage wins, ordered by the stage the *state string* names rather than by the ledger that
recorded it, and the earlier rows are kept as `history` so "open at S16, landed at S17" stays
sayable.

State strings are **not** collapsed to a boolean. Seven lifecycles are in use and they mean
different things: `GAP-M4-001` is `fix-implemented` and its own prose says *"Open, not closed"*;
`GAP-M1-006` is `fix-written-inert` because the repair exists and is switched OFF so both R4 arms
are scored under one verifier. Both count as live work. An unrecognised state becomes
`UNCLASSIFIED` and is surfaced, never guessed into the nearest bucket.

---

## What building it found

Three things, none of which was visible in any existing view.

### 1. `status` and `finished_at` are unusable, and it is an operations problem, not just an audit one

`WORK_REVIEW` **WR-71** records that no scmd systemd unit exists on node1, so `ExecStopPost=finalize`
has never run. The consequence in the store today: **all eight runs read `status = 'running'` and
`finished_at = NULL`** — including the SCMD arm that completed on 2026-08-07 and two probes that
died on 2026-08-04. Any job board that trusts either column reports the whole fleet as live,
forever. `scmd.pm.jobs` refuses both structurally and derives liveness from heartbeat age plus, on
the owning host only, a PID check.

### 2. There is no `dead` state, because the store cannot support one

The first draft had one. The live store refuted it immediately: the three S16 smoke runs stopped at
60,280 steps of a declared 301,400, and every test for "dead" — stale heartbeat, gone PID, short of
target — is true of all three, each of which did exactly what `--steps 60280` asked. A gone process
is equally consistent with a clean exit and with `Xid 79`, and with no finalizer there is no third
signal. The board reports `ended_early` and names the ambiguity.

### 3. R4's verdict cannot be computed by any code in the repo

This is the one that changes the plan. `[S17]` requires six measurements —
`gate.deps_removed_ratio`, `gate.mcnemar_p`, `gate.pass1_gap_pp`, `gate.novel_premises_gap_pp`,
`gate.shuffle_identical_frac`, `gate.opaque_rel_drop`. **None of them has an implementation.**
`mcnemar` occurs once in the whole of `scmd/`, at `scmd/train/cli.py:597`, where `r4-declare`
writes the *rule* into the comparison table; nothing computes the statistic. There is no `s17-*`
make target, and `MetricStore.decide_comparison` has no CLI caller at all.

The machinery it would be built from does exist — `scmd/eval/ablations.py` has `run_ablations` and
`deps_removed_floor`, `scmd/eval/passk.py` has the estimator, and `scmd/eval/gate.py` is the
worked precedent for S15. **This is a day of building, not a night of running**, and it is now the
critical path rather than the AR arm.

---

## Horizon

Dates are projections `[p]` unless marked. Nothing here is a commitment or a threshold.

| when | what | state |
|---|---|---|
| 2026-08-08 ~23:11Z | AR arm reaches 263,800 steps | `[p]` from 470.9 ms/step, recomputed every board read |
| tonight | both arms' pass@1 on the same 200 pinned targets, same host | queued, `plan/queue/2026-08-08-overnight.toml` |
| next | **build the S17 gate driver** — the six required measurements + a decide path | not started; the real blocker |
| then | R4 verdict against the pre-registered rules | three rows `undecided` in the store since 2026-08-05 |
| then | P9 main-150M, if R4 passes | `plan/plan.md` P9 |

Two open questions the horizon is exposed to, both already on the record: the **hardware**
(2026-08-07 `Xid 79`, the reboot failing at Q-Code 52, non-ECC memory — `references/gpu/OPEN.md`
G-11), and the **ambient floor** (GAP-M7-007: a zero-parameter policy closes 26.5% of the same
held-out targets, so a 2 pp margin is read against that floor, not against zero).

---

## The remaining slices

| slice | what | state |
|---|---|---|
| **1** | job board, ETA, overnight queue + supervisor | **built** 2026-08-08 |
| **2** | the registers — quality rows with tolerances, issues, findings, stop clauses, work ahead | **built** 2026-08-08 |
| **3** | evolution: "what changed this week" as a query over the snapshot series and git | the series starts accumulating now; a week of it is worth more than a day of code |
| **4** | the 09:00 report generator, and the reading queue (`references/` is 256 entries and nothing tracks what has been read) | needs 3 to have something to diff |
| **5** | the rendered board and the proof-generation viewer as dashboard routes | `scmd/report/denoise.py` already renders trajectories; this is wiring, not building |

**Risks are the one register not yet parsed.** `queries.py:risk_rows` already computes R1–R15 with
a live reading wherever an instrument exists — and it needs a `StoreView` and a run id, so it
belongs with slice 5's rendered board rather than with the file-only registers. It is not
reimplemented here; when the board lands it calls that function.

---

## Rules this package holds itself to

* **It writes nothing any gate reads.** No output here can satisfy a `required_measurement`, and
  nothing in `scmd/pm/` is imported by `scmd/report/`, `scmd/train/` or `scmd/eval/`.
* **The store is opened `mode=ro` + `query_only=1`.** A PM tool holding a writable handle on a
  store a multi-day run is appending to is the one bug in this package worth being paranoid about.
* **The page never acts.** `serve.py`'s refusal stands: control lives in the queue file, which is a
  diffable record reviewed before the night, not a button.
* **The queue waits in the guard layer, never on a lock.** `GpuLease` says *"every argument for
  waiting is an argument for a queue, and a queue for a 2.4-day job is a person, not a flag."* The
  queue is that person, written down; the lease keeps its non-blocking refusal untouched.
