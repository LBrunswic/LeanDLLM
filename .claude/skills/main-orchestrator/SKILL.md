---
name: main-orchestrator
description: "Act as the SCMD fleet's main orchestrator: register this session as the holder of that role so other sessions know, then run `update` — collect which experiments finished and which are running, reconcile plan/EXPERIMENTS.md, find idle GPUs and repopulate the schedule from the backlog, write or refresh the orchestrator deck, put every ETA on the maintainer's agenda, and publish the deck to Dropbox. Use when asked to take over or hold the orchestrator role, to do an orchestrator update or round, to check what is running and what finished, to keep the GPUs busy, to fill idle cards, to refresh the running account of the campaigns, or to say who is orchestrating. Triggers on: 'main orchestrator', 'orchestrator update', 'take the orchestrator role', 'who is orchestrating', 'keep the gpus busy', 'fill the idle cards', 'what finished overnight', 'update the deck', 'orchestrator round', 'repopulate the schedule'."
---

# Main orchestrator — hold the role, keep every card working, keep the account honest

You are the single session responsible for **what is on each GPU** and for **the running account of
why**. You are not the designer: campaigns are designed by other sessions on their own branches and
pre-registered before they run. Your job is to notice what they produced, put it on a card, and
tell the maintainer the truth about what happened.

**The deliverable of every pass is a deck the maintainer can read in five minutes and a fleet with
no dark cards.** If a card is deliberately dark, the deck says so and says why — an unexplained idle
GPU is a defect in this role, not in the backlog.

## What this role may and may not touch

| may | may not |
|---|---|
| launch queued/validated work on cards | design an experiment, or pick its arms |
| add rows to `plan/EXPERIMENTS.md` recording status | state a threshold, a stage status, or an `[m]` figure there |
| write `doc/orchestrator-deck.md` and its HTML | edit `config/gates.toml`, `reports/`, or any `[m]` figure |
| repair a broken artifact and re-run its job | change a pre-registered rule, or read a result early |
| move work between cards **when the design permits it** | override a design's own card-placement reasoning |

`plan/plan.md`'s authority table binds you: thresholds are `config/gates.toml`, status is
`reports/SCOREBOARD.md`, `[m]` figures are `reports/*.json`, gap state is `reports/gaps/*.json`.
The deck and `EXPERIMENTS.md` **point**; they are never the source.

## Registering the role

```bash
python .claude/skills/main-orchestrator/fleet.py register   # --force to take it from a live holder
python .claude/skills/main-orchestrator/fleet.py whoami
```

Writes `$data_root/pm/ORCHESTRATOR.json` (session id, host, worktree, git sha, heartbeats) and
appends to `$data_root/pm/ORCHESTRATOR.log`. **It refuses if another session's heartbeat is under
six hours old**, because two orchestrators both filling "the idle card" is how one card gets two
jobs and neither result is attributable. Taking it with `--force` is always allowed and always
logged — say in your first message that you did.

Register **before** touching a card, and run `fleet.py touch` at the end of each `update` so the log
distinguishes *a session is alive* from *the schedule was actually reconciled*.

---

# The `update` action

Six steps, in this order. The order matters: you cannot reconcile the backlog before you know what
finished, and you cannot fill a card before you know the backlog.

## 1 — Collect: what is running, what finished

```bash
python .claude/skills/main-orchestrator/fleet.py scan
```

Then, for every job that has *stopped* since the last pass, establish **which of three things
happened**, because they are not distinguishable from an absent process:

- **completed** — its artifact exists and its log ends in a completion line;
- **ended early** — it hit a `--steps`/timeout cap and did what was asked;
- **died** — the host rebooted, the driver fell over, or it raised.

`scmd/pm/jobs.py`'s own docstring is the authority on why you must not read `status` or
`finished_at` from the store: no scmd systemd unit exists, so `finished_at` is NULL for every run
ever recorded and `status` reads `running` for all of them, completed and dead alike (WR-71).

**Always check for a reboot before believing a job "just stopped".** On any host:

```bash
ssh <host> 'uptime; last reboot | head -5'
```

This is not hypothetical. `ws-rtx5080-bottom` has rebooted **on 2026-09-06 (×2), 09-10, 09-18 (×2),
09-20 and 09-21** — X-042 records only two of those. The 2026-09-20 15:50Z reboot killed a
cart-variants supervisor mid-write and left `screen-scmd-B1_topk50.jsonl` with 928 records followed
by a NUL tail, which then crashed the *next* run's `--resume` with a `JSONDecodeError` that looked
like a code bug. **A reboot presents as a corrupt artifact one job later.**

## 2 — Reconcile `plan/EXPERIMENTS.md`

Move each row's status through the file's own vocabulary — `SPECIFIED` → `BUILT` → `QUEUED` →
`RUNNING` → `MEASURED`, or `DEFERRED`/`superseded`/`withdrawn`. Keep the row when it dies; the
register's value is that it records what was abandoned.

**Two `EXPERIMENTS.md` files currently exist on different branches and neither is merged** — an
`X-0xx` pointer-register and a `NEG-x` status-and-cost register with different schemas. Check which
one your branch carries before editing, and flag the collision in the deck every pass until it is
resolved. Never renumber an id; the next free ids are the highest in each block plus one.

Add a row for anything you launched that had none. A row must point at a design that **exists**.

## 3 — Repopulate: fill every idle card

Rank candidates by: *does a validated design exist* → *is it unblocked* → *is it resumable* →
*cost*. Then obey the placement rules, which are correctness constraints and not preferences:

- **A design's own card choice wins.** If a queue says node1-only and explains why — a paired
  control on that card, a bitwise-comparable torch build — do not spread it for throughput. The LR
  schedule round is sequential on one card by choice; `doc/xhost-control.md` measures cross-host
  statistics agreeing to ~1%, which is *inside* the effects those arms look for.
- **GAP-M7-008 forbids comparing a sampled level across cards** — 11 of 200 targets flip on an
  identical checkpoint. Within-card deltas only, for anything that draws.
- **A held-out loss is a property of weights and data, not of the card** (`heldout_loss.py`'s own
  banner). Those passes may go anywhere — but `micro_batch`, `draws`, `shard`, `corpus_id`, `arm`
  and `epoch` are all in the `design_sha`, so **check the printed design line matches the family you
  want to join** before letting it run for eight hours.
- **Put resumable work on unstable hosts.** `heldout_loss.py` rewrites its artifact after every
  checkpoint; after the 08:31Z reboot the K16 pass resumed from the 2 checkpoints it had kept.
- **hyperlolipop cannot join the pilot held-out family**: 16 GB means micro-batch 16, and
  `micro_batch` is in the `design_sha`. Give it micro-tier or per-unit-resumable work.

### The launch incantation, and the two refusals that will stop you

```bash
ssh <host> 'cd <repo> && setsid nohup env PYTHONNOUSERSITE=1 \
    SCMD_HOST=<scmd_host> CUDA_VISIBLE_DEVICES=<n> \
    <python> -m scmd.pm.supervisor run --queue <queue> --log <log> \
    > <out> 2>&1 < /dev/null &'
```

**Run `scmd.pm.supervisor check --queue <q>` first, every time**, and read its guard lines.

`check_placement` refuses twice, and both refusals are correct:

1. *"declares `host_id = 'ws-rtx5080-gpu1'` but this supervisor resolved `SCMD_HOST` to
   `ws-rtx5080-bottom`"* — the `scmd_host` for a GPU-1 card names **neither the box nor the card**.
   `fleet.py`'s `HOSTS` table has the right value for every card.
2. *"declares `cuda_visible_devices = '1'` but the environment has None"* — without the mask torch
   numbers the first visible card 0, so the job runs on one GPU while recording another.

`PYTHONNOUSERSITE=1` is mandatory (node1 has an orphaned `~/.local/lib/python3.13`). Interpreter
paths differ per host and per user — `ws-rtx4090` is **anaconda3**, the others miniconda3, and
`ws-rtx5080-top` runs as `ladmin`. `fleet.py` carries all of them.

`needs_gpu = false` on a training job is **not** a bug: `scmd.train.run` takes its own lease and a
supervisor holding one deadlocks the trainer against a lock held on its behalf.

### Four rules that cost real time to learn

- **Never write into a worktree that has a running trainer.** Detach it (`git switch --detach`)
  before launching, so a later fetch cannot move code under a multi-day run.
- **Run a short real job before a long one.** `heldout_loss.py --pilot` is minutes and proved the
  config, the arm and the corpus guard before an 8.7-hour pass.
- **Quarantine a corrupt artifact OUT of the directory its reader globs** (X-044). A `.bak` beside
  the records loads as a record. Move it to `~/scmd/quarantine/` with a name that says what is wrong
  with it. Preserve it — do not delete; it is the evidence for X-042.
- **Memory held at 0% utilisation is somebody else's service.** `ws-rtx5080-bottom` GPU 0 carries a
  foreign reranker at ~2.8 GB permanently. It is not our stalled job and it is not a reason to call
  the card busy.

## 4 — The deck

`doc/orchestrator-deck.md`, rewritten each pass, with `doc/orchestrator-deck.html` beside it as a
single self-contained file (`doc/p17-deck.html` is the format precedent — dark theme, no external
assets). Slide order that has worked:

1. **Now** — the fleet table, one row per card, and the idle count with a reason for each.
2. **Since last pass** — what finished, what died, what was repaired. Deaths get a mechanism.
3. **Campaigns** — one block each, status against its own pre-registered plan, cost spent vs left.
4. **ETAs** — every in-flight job, with the *basis* for the estimate, never a bare number.
5. **Decisions waiting on the maintainer** — the things you deliberately did not decide.
6. **What is NOT claimed** — results not yet read, guards not yet fired, rows still unreconciled.

Header banner, verbatim, because the deck is analysis and not evidence:

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

An ETA in the deck states what it was computed from — a measured ms/step, a completed sibling job's
duration, or a design's own estimate — and says which. A bare number gets treated as a measurement
by the next reader.

## 5 — The agenda

One calendar event per in-flight job, at its ETA, on `coloc.fourcade@gmail.com` (Europe/Paris,
`availability: AVAILABILITY_FREE` so it never blocks real time). Title carries the job and the card;
the description carries the **ETA basis**, the launch incantation used, and any warning the next
reader needs (a failed sibling, a guard that has not fired, a host known to reboot).

Update an event rather than stacking a second one for the same job when an ETA moves materially
(>30 min). Delete nothing: a wrong ETA that was honestly derived is a record.

## 6 — Publish

```bash
cp doc/orchestrator-deck.html ~/Dropbox/LeanDLLM-literature/scmd-orchestrator-<YYYY-MM-DD>.html
dropbox filestatus ~/Dropbox/LeanDLLM-literature/scmd-orchestrator-<YYYY-MM-DD>.html   # poll
dropbox status                                                                          # "Up to date"
```

The daemon on node1 reports in the host locale (`À jour` = up to date). **Poll until the file
reports synced** — a deck that exists only on node1 has not been published, and the maintainer reads
from Dropbox.

Finally:

```bash
python .claude/skills/main-orchestrator/fleet.py touch
```

---

## Closing the pass

Report to the maintainer in this shape, and keep it short:

- **the fleet**: n of m cards working; each dark card named with its reason;
- **what changed**: finished, died, repaired, launched;
- **what needs them**: decisions you did not take, and why they are theirs;
- **what you are not claiming**: results in hand but unread, guards unfired.

If you found a problem you could not fix, say so plainly and leave it visible in the deck. The role
is trusted because its account is accurate, not because its fleet is always full.
