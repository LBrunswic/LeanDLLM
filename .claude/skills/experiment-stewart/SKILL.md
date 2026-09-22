---
name: experiment-stewart
description: "Steward the experiment register — review plan/EXPERIMENTS.md row by row and put QUESTIONS to the maintainer that unlock it: the missing detail or decision a stalled row is waiting on, the row whose instrument exists and could be promoted, and the costly row that may no longer be worth its GPU-days and could be withdrawn. Asks, records each answer dated in the row, and routes anything needing a spec to experiment-spec. Use when asked to review, groom, prune, triage or steward the backlog, to find which experiments are blocked or on what, which could be promoted or scheduled next, which are too expensive or no longer relevant, or to walk the maintainer through open experiment decisions. Triggers on: 'review EXPERIMENTS.md', 'groom the backlog', 'prune the experiments', 'what is blocked', 'what can we promote', 'which experiments should we drop', 'is X-0NN still worth running', 'walk me through the open decisions', 'experiment stewart'."
---

# Experiment stewart — questions that move the register

`plan/EXPERIMENTS.md` accumulates rows faster than decisions. A row stalls for one of three reasons,
and each wants a different question put to the maintainer:

| lane | the row is stuck because… | the question that moves it |
|---|---|---|
| **UNLOCK** | a detail or a decision is missing — a `CODE PARTIAL`/`NONE` gap, a `*none yet*` design, an "(a) or (b)" left open, a "deferred, re-confirm", a pointer to a file this tree does not have | *"Which of these, and what value?"* |
| **PROMOTE** | nothing is missing any more — the instrument exists, the blocker was superseded, the entry condition fired — and the row still sits in a lower block | *"Design / queue / run it now?"* |
| **PRUNE** | it is expensive, and its question may be answered elsewhere, dominated by a cheaper row, or no longer asked by the project | *"Still worth N GPU-days, or withdraw?"* |

The steward **asks and records**. It does not decide, it does not spec (that is `experiment-spec`),
and it does not launch.

## What this skill is not

- **Not `experiment-spec`.** That writes a NEW row, its specification and its code. When a stewarding
  answer is "yes, promote X-046 to designed", the design itself is `experiment-spec`'s job — hand it
  over with the answers collected here as its inputs.
- **Not `stage-audit`.** That judges built work. This moves unbuilt work.
- **Not a decider.** Every lane ends in a maintainer answer. The project's decisions are recorded as
  the maintainer's with a date ("Deferred by the maintainer 2026-09-19") and the steward keeps that
  shape. Recommend — never pre-empt.
- **Not a results page.** The register's own header forbids thresholds, stage statuses, `[m]`
  figures and results in a row. A recorded answer is a *decision*, not a result, and it POINTS.

## Hard rules

1. **"Remove" means WITHDRAW, and a withdrawn row is kept.** The register's rule 4: *"kept, never
   deleted"*, and IDs are never reused. A pruned row moves to **Superseded and withdrawn** with the
   date, the reason in the maintainer's terms, and — if another row now carries its question —
   `*superseded by X-0NN*` as its design cell. Its queue file, if any, is not deleted either; say in
   the row that it must not be drained. If the maintainer asks for physical deletion, quote rule 4
   and ask them to confirm they want the register's rule changed — that is a change to the file's
   own constitution, not a row edit.
2. **Read live state before asking about a row.** The register is not a status board. Before asking
   "withdraw X-029?", check whether it is on a card now:
   `PYTHONNOUSERSITE=1 python -m scmd.pm.supervisor check --queue <file> --live`, the queue log
   `$data_root/pm/queue-log.jsonl` and the logs under
   `$data_root/pm/`. Asking to withdraw a running arm without saying it is running is a trap question.
   Resolve `$data_root` through `scmd.common.paths.load_host_config`, and **check `hostname`** — the
   answer differs between node1 and the laptop.
3. **A pre-registration that has governed a run is not edited by an answer.** If an unlock answer
   changes a rule (X-048's option (b)), the answer is *"file an amendment"*, recorded as such; the
   amendment itself goes in the fixture as a new numbered amendment, and a fired rule stays fired.
   `gates.toml` thresholds move only in a commit that says why.
4. **Every question carries its price and its evidence.** A prune question without a cost is a vibe.
   Price from a **measured wall-clock**, never from ms/step: a pilot-40M 100-epoch run with in-loop
   eval measured **1.64 days** on node1 (`s37-tuned-pilot`), not the 1.41 the step time predicts.
   Multiply by arms × seeds, and name the card it would occupy. Quote the row's own caveat that makes
   it questionable, with its `file:line`.
5. **Name what is lost by withdrawing.** For every prune candidate, state which question goes
   unanswered and whether another row still asks it. Two rows that overlap (the register marks them
   "Overlaps X-0NN … whichever runs second is read against the first") are the cheapest withdrawals
   — but only when one *dominates*; if each scopes a different horizon or base, say so and do not
   offer "withdraw" as the recommended option.
6. **Never recommend loosening a rule from a position of having seen the data.** If an unlock or
   promote candidate exists because a guard fired against a favourable arm, the recommended option is
   the one that keeps the rule — this is the WR-20 move, and X-045 exists because of it.
7. **Batch, prioritise, stop.** `AskUserQuestion` takes at most 4 questions. Ask the highest-value
   batch first, apply it, then offer the next. Never pile twenty questions on the maintainer; a
   session that settles four decisions has done its job.
8. **Check the file's invariants before and after**:
   `PYTHONNOUSERSITE=1 python .claude/skills/experiment-spec/backlog.py --strict`. Moving a row
   between blocks is exactly how the "Proposed block == `*none yet*` rows" invariant breaks.

## 1 · Triage — candidates, not questions

```bash
hostname
PYTHONNOUSERSITE=1 python .claude/skills/experiment-spec/backlog.py
PYTHONNOUSERSITE=1 python .claude/skills/experiment-stewart/triage.py        # or --json, --id X-0NN …
```

`triage.py` reads the register and the tree and prints, per row, the text signals for each lane:
readiness gaps, `*none yet*`, design pointers absent from this tree, `blocked on X-0NN` (and whether
the blocker is superseded), passages naming a maintainer decision, cost figures (epochs, seeds,
days), relevance words (DEAD, deferred, does-not-transfer) and `Overlaps` edges. **These are text
matches.** A missing path may live on another branch or under `$data_root`; a "deferred" may be
history. Every candidate is read in full — the row, then the design it points at — before it becomes
a question.

Then, for each surviving candidate, establish the three facts a question needs:

- **Live state** (rule 2): queued? running? done with an unread artifact? A "done, never scored" row
  (X-021's terminal draws existed before anyone scored them) is a PROMOTE candidate the text alone
  does not show.
- **Cost** (rule 4): arms × seeds × measured days, and the card.
- **Dependents**: which rows name this one (`NAMED BY`; `named_by` in `--json`). Withdrawing X-033 silently kills
  X-034; unlocking X-048 is the last thing between X-012's third arm and a card.

## 2 · Choose the batch

Rank candidates by *GPU-days unlocked or saved per question*, then by how long the row has waited.
Rough order that has held in this register:

1. A **decision that blocks a card** (an admitted arm waiting on an amendment; a campaign whose
   control is launchable and deliberately held).
2. A **prune of a multi-day row** whose question another row now answers, or whose own caveat says
   its answer cannot transfer.
3. A **promotion of a READY instrument** with no design (the Proposed-block `CODE READY` rows).
4. Missing **details** on cheap harness rows (X-041…X-045 style) — batch these, one question each,
   often "do it / leave proposed / withdraw".

## 3 · Ask

One question per row, through `AskUserQuestion`, with the row id in the `header` (`X-048`). Each
question states, in its text: what the row asks, **why it is stuck**, the cost, and what is lost by
each option. Options are concrete actions on the register, recommended option first and marked
`(Recommended)` only when the evidence in hand supports it:

| lane | typical options |
|---|---|
| UNLOCK | the named alternatives from the row itself — "(a) repair the instrument", "(b) re-declare the trigger by amendment" — plus "keep blocked, revisit after X-0NN" |
| PROMOTE | "design it now (hand to experiment-spec)", "queue it on <card>", "leave where it is" |
| PRUNE | "withdraw — superseded by X-0NN", "withdraw — no longer asked", "keep, but lower the cost (fewer seeds/epochs)", "keep as is" |

Use `multiSelect` only for a genuinely non-exclusive choice (e.g. which of four harness rows to
build). The maintainer's free-text "Other" answer is often the real one — record it verbatim.

## 4 · Apply the answers

For each answered row, edit `plan/EXPERIMENTS.md` under the file's own rules:

- **Record the decision in the row, dated and attributed**, in the register's existing voice:
  `**Withdrawn by the maintainer 2026-09-22**: <reason>.` / `**Unlocked 2026-09-22 — option (b)**:
  <what that means>; the amendment is owed in <fixture>.` Keep the caveats; prepend, don't rewrite.
- **Withdraw** → move the row to **Superseded and withdrawn**; design cell `*superseded by X-0NN*` if
  another row carries the question, else the decision sentence with no readiness marker. Update every
  row that named it ("Overlaps X-0NN", "blocked on X-0NN") in the same edit.
- **Promote to designed** → do *not* write the design here. Invoke `experiment-spec` with the
  answers as its spec inputs; the row leaves the Proposed block only when its design cell names a
  committed file (the register's rule 3).
- **Promote to queued** → produce or point at the queue file, set `timeout_s` from measured
  wall-clock, and **do not launch** unless asked.
- **Unlock by amendment** → the row records the decision and names the fixture that now owes an
  amendment; write the amendment only if the maintainer asked for it in this session.
- **Unanswered / "revisit"** → leave the row untouched. Silence is not a decision.

Then:

```bash
PYTHONNOUSERSITE=1 python .claude/skills/experiment-spec/backlog.py --strict
PYTHONNOUSERSITE=1 python .claude/skills/experiment-stewart/triage.py
```

and report to the maintainer: decisions recorded (by row), rows handed to `experiment-spec`, GPU-days
withdrawn or unlocked, and the next batch of questions you would ask — without asking them.

## 5 · Commit, only if asked

Follow `.githooks/commit-msg`: subject `S<stage>(runs): …`, trailers `Plan item:` / `Tests:` /
`Host:` / `Report:`, with `Host:` equal to `hostname`. `Tests:` cites the `backlog.py --strict`
result. The body lists each decision as *row — answer — date*, because the commit is the only place
the batch is recorded as one act.

## Traps

- **A row's text can lag its own campaign.** X-012 said "Phase-1 survivors" for weeks while the
  four arms were built inert in `c379769`. Read the design file and `git log -S` for the row's key
  before asking a question the code has already answered.
- **"Deferred by the maintainer" is a decision with a date, not a standing veto.** Ask whether it
  still holds; do not treat it as a prune.
- **A PARTIAL whose missing piece is on another branch** (X-022's `tools/offshelf/`) is an unlock
  question about *merging*, not about building.
- **Overlap is not duplication.** X-029 (WSD, 100 epochs) and X-034 (WSD inside NEG-1, 200 epochs)
  overlap and neither dominates. Withdrawal is offered only when one row's answer implies the other's.
- **Cheap rows are not free.** A harness row (X-043) costs no GPU and still costs a session; ask
  "build now / leave proposed / withdraw", not just "build?".

## Wiring

- Skill: `.claude/skills/experiment-stewart/` — `SKILL.md`, `triage.py` (reuses
  `experiment-spec/backlog.py`'s row parser, so the two can never disagree about what a row is).
- Register: `plan/EXPERIMENTS.md`. Live state: `$data_root/pm/`, `scmd.pm.supervisor check`.
- Hands off to: `experiment-spec` (design, code, queue file).
