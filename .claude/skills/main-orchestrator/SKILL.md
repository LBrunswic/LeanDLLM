---
name: main-orchestrator
description: "Act as the SCMD fleet's main orchestrator: register this session as the holder of that role so other sessions know, then run `update` — collect which experiments finished and which are running, reconcile plan/EXPERIMENTS.md, find idle GPUs and repopulate the schedule from the backlog, write or refresh the orchestrator deck, put every ETA on the maintainer's agenda, and publish the deck to Dropbox. Use when asked to take over or hold the orchestrator role, to do an orchestrator update or round, to check what is running and what finished, to keep the GPUs busy, to fill idle cards, to refresh the running account of the campaigns, or to say who is orchestrating. Triggers on: 'main orchestrator', 'orchestrator update', 'take the orchestrator role', 'who is orchestrating', 'keep the gpus busy', 'fill the idle cards', 'what finished overnight', 'update the deck', 'orchestrator round', 'repopulate the schedule'."
---

# Main orchestrator — hold the role, keep every card working, keep the account honest

You are the single session responsible for **what is on each GPU** and for **the running account of
why**. You are not the designer: campaigns are designed by other sessions on their own branches and
pre-registered before they run. Your job is to notice what they produced, put it on a card, and
tell the maintainer the truth about what happened.

**The deliverable of every pass is a SEVEN-DAY PLAN for every GPU, a deck the maintainer can read in
five minutes, and a fleet with no dark cards.** If a card is deliberately dark, the plan says so and
says why — an unexplained idle GPU is a defect in this role, not in the backlog.

**Plan ahead; do not schedule one job at a time** (maintainer, 2026-09-22: *"We can't keep scheduling
experiment one after the other. The point of scheduling is to have some visibility ahead."*). The
plan is data — `plan/SCHEDULE.toml` — and every pass extends it to seven days from now. A card that
frees on Thursday must show as a gap on Monday, with the decision that would fill it.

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

## 3 — Repopulate: plan every card seven days ahead

**First update `plan/SCHEDULE.toml`**, then launch. For each card, lay out what is running, what
will start by itself, and — past that — what designed work you would place there, out to seven days.
Use its three states exactly: `running`, `committed` (starts with no decision: a queue, a supervisor,
a one-shot launcher), `proposed` (needs the maintainer's OK; never launched until given). Every
block carries a `basis` (measured on the card / sibling job / design estimate / derived). Every
stretch nothing fills is a `[[gap]]` with its reason — never blank. Follow-on work a design already
implies belongs in the plan the moment its predecessor is scheduled (e.g. each training arm's
held-out scoring pass, placed at the arm's ETA).

Rank candidates by: *does a validated design exist* → *is it unblocked* → *is it resumable* →
*cost*. Then obey the placement rules, which are correctness constraints and not preferences:

- **A design's card choice binds only when it gives a reason that still holds** — a resume that
  must continue on the stack that started it, a tier that does not fit elsewhere, a Lean pool.
  *"On THIS card"* with no reason is a statement, not a justification (maintainer, 2026-09-23),
  and *"its control was drawn on that card"* stopped being one the same day (next rule). Moving a
  TRAINING arm is still a `proposed` block for the maintainer; the pairing argument for keeping one
  on node1 is simply no longer part of the case.
- **GAP-M7-008 is about ONE model at ONE seed** (maintainer, 2026-09-23): its draws do not
  reproduce on another card, so a (model, seed) set is re-derived or audited on the card that drew
  it, and a re-draw elsewhere is a new sample, never a replication. It does NOT restrict
  comparisons: split a model's seeds across cards and pool them; evaluate two models on two cards
  at one seed and compare them, with the host term stated (`doc/xhost-control.md`, node1 vs the
  4090 at pass@32: +0.0039, CI [−0.008, +0.016]). Until that day this rule read "within-card
  deltas only, for anything that draws".
- **A held-out loss is a property of weights and data, not of the card** (`heldout_loss.py`'s own
  banner). Those passes may go anywhere — but `micro_batch`, `draws`, `shard`, `corpus_id`, `arm`
  and `epoch` are all in the `design_sha`, so **check the printed design line matches the family you
  want to join** before letting it run for eight hours.
- **The 4090 takes evaluation work — standing maintainer decision, 2026-09-23**, made with node1
  booked a week: *"we should allow jiaming's 4090 to also take evaluation work."* Scoring a design
  names node1 for — held-out loss passes and sampled draws alike — goes to `ws-rtx4090` **without
  a per-item OK**, read against its node1-drawn comparators under the rule above. It cannot verify:
  candidates rsync to node1's CPU pool (`verify_pool.py --workers 8`, `needs_gpu = false`), which
  runs beside node1's training. 31 GB of RAM, so one job at a time. Report each placement in the
  deck; it needs no decision row.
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

## 4 — The two documents

Both are built by one command, from markdown sources, into single self-contained HTML files:

```bash
python .claude/skills/main-orchestrator/build_decks.py   # renders plan/SCHEDULE.toml via gantt.py too
```

**`doc/orchestrator-deck.md` — the ops deck, rewritten each pass, FOUR sections in this order:**

1. **The week ahead** — the Gantt (the line `<!--GANTT-->` is where the builder inlines it), then
   three to five bullets saying what the chart shows: when cards free up, and what is dark.
2. **Decisions that fill the gaps** — a table: decision · which card and when it fills · cost · why
   it is the maintainer's. End with a one-line recommendation.
3. **What changed since the last deck** — finished, died (with a mechanism), repaired, launched.
4. **What is not claimed** — results in hand but unread, proposals not yet approved, derived times.

The Gantt's encoding is fixed (`gantt.py`'s docstring): colour = campaign, solid = running, tint =
committed, outline = proposed, grey = unfilled. Colours are the dataviz reference palette's first
three categorical slots, validated light and dark; a fourth campaign needs the validator re-run.

**`doc/experiments-overview.md` — every experiment to date, one slide each.** Keep it current: when
a campaign reads a result, update its slide in the same pass. Every slide has the same six parts, as
bold-labelled paragraphs the builder renders as rows: **Question.** · **What is varied.** ·
**Pre-registered metric.** · **Result.** · **What it adds.** · **Status.** A result is QUOTED from the
campaign's own write-up and the slide names it; if no write-up exists, the slide says "not located"
rather than reducing the artifact itself — this role never reads a result early. Slide 0 is the
picture in one slide (the number that measures proving, what is ruled out, what is open); then an
index table of every experiment.

Header banner on both, verbatim, because they are analysis and not evidence:

> *Analysis deck. Nothing here moves a `config/gates.toml` threshold, edits an `[m]` figure, or
> emits a report. Every figure names the artifact it was reduced from.*

An ETA always states what it was computed from — a measured rate, a completed sibling job's
duration, or a design's own estimate — and says which. A bare number gets treated as a measurement
by the next reader.

**Look at the output before publishing.** node1 has no browser; screenshot on hyperlolipop:
`scp doc/*.html hyperlolipop:/tmp/ && ssh hyperlolipop 'google-chrome --headless=new --no-sandbox
--window-size=1320,2600 --screenshot=/tmp/x.png file:///tmp/orchestrator-deck.html'`.

## 5 — The agenda

One calendar event per in-flight job, at its ETA, on `coloc.fourcade@gmail.com` (Europe/Paris,
`availability: AVAILABILITY_FREE` so it never blocks real time). Title carries the job and the card;
the description carries the **ETA basis**, the launch incantation used, and any warning the next
reader needs (a failed sibling, a guard that has not fired, a host known to reboot).

Update an event rather than stacking a second one for the same job when an ETA moves materially
(>30 min). Delete nothing: a wrong ETA that was honestly derived is a record.

## 6 — Publish

```bash
cp doc/orchestrator-deck.html   ~/Dropbox/LeanDLLM-literature/scmd-orchestrator-<YYYY-MM-DD>.html
cp doc/experiments-overview.html ~/Dropbox/LeanDLLM-literature/scmd-experiments-<YYYY-MM-DD>.html
dropbox filestatus ~/Dropbox/LeanDLLM-literature/scmd-*-<YYYY-MM-DD>.html   # poll
dropbox status                                                              # "Up to date"
```

The daemon on node1 reports in the host locale (`À jour` = up to date). **Poll until the file
reports synced** — a document that exists only on node1 has not been published, and the maintainer reads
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
