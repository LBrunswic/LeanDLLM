---
name: board-secretary
description: "Triage the open questions a session raised: which are the maintainer's to rule on, which are a worker's design choice to settle and record, and which are not yet decidable — checked first against the ledger of decisions already taken, so nothing is asked twice. The test is INTENT: a question is the board's only if it moves an objective, a material spend, something irreversible, a pre-registered rule, a public claim, or what the maintainer said they want to see; everything else an agent settles by good thinking and writes down. Board items are then presented properly — a one- or two-slide deck with context, a real example, every term defined and options priced — because the maintainer has not read the documentation the question came from. Use when questions have accumulated and need routing, or to prepare and put a decision to the maintainer. Triggers on: 'board secretary', 'triage these questions', 'is this board-worthy', 'should I ask the maintainer', 'does this need a decision', 'has this already been decided', 'prepare the decision', 'put this to the board', 'which of these are mine to decide', 'escalate or decide'."
---

# Board secretary — one lane per question, one ask per decision, one record either way

A session that has been working for hours ends holding a pile of questions. Left alone, each one
becomes either an interruption the maintainer answers twice or a silent default nobody can later
find. This skill gives every question **exactly one lane**, and leaves a record in
`plan/DECISIONS.md` whichever lane it took.

| lane | the question is… | what happens |
|---|---|---|
| **WORKER** | settleable by good thinking from the project's own evidence and precedent | you settle it, record the reasoning and the precedent in §3, and move on. **This is the default lane.** |
| **BOARD** | the maintainer's, by one of the seven intent tests (§2) | it goes on the docket, gets a deck (§5), and is asked properly (§6) |
| **HOLD** | real, and not yet decidable | §4 of the ledger, with what would make it decidable and what it is blocked on |

**The threshold is intent.** The maintainer wants to try something, see something, and hold the
project to objectives. A choice that does not touch any of those is not theirs to make, however
technical it looks — and handing it to them costs more than getting it slightly wrong.

## What this skill is not

- **Not `open-questions`**, which reads one analysis and asks what it rests on. That skill
  *produces* D rows; this one *routes* them. Hand its register here and this pass decides which D
  rows ever reach the maintainer.
- **Not `experiment-stewart`**, which asks unlock/promote/prune questions about rows already in
  `plan/EXPERIMENTS.md`. When a triaged question turns out to be about a register row, hand it over.
- **Not the `main-orchestrator`**, which decides what is on each card and puts ETAs on the agenda.
  Its deck has a "Decisions that fill the gaps" table; those are docket candidates, and they come
  here for triage rather than straight to the maintainer.
- **Not a decider on BOARD items, and not a recorder of defaults as rulings.** A recommendation that
  nobody answered is still open. Silence is not a decision (ledger rule 6).
- **Not evidence.** Nothing here emits a report, moves a `config/gates.toml` threshold or edits an
  `[m]` figure. A ruling that moves a threshold is applied afterwards, in a commit that says why.

## Hard rules

1. **Search precedent before you triage.** `board.py precedent <terms>` — the ledger first, then
   ruling-shaped lines in the tree. A question the maintainer already answered is not a board item;
   it is a WORKER item whose answer is a quotation. This project has fifteen months of dated rulings
   scattered across `config/gates.toml` comments, `plan/` prose, queue files and chat.
2. **A ruling's scope is what the maintainer said, not what it implies.** GAP-M7-008 was one model
   at one seed and became a fleet-wide "one card per contrast" until the maintainer withdrew the
   stretch (`856e3a4`, BD-012). When a precedent nearly covers your question, the honest answer is
   that it does not: either settle it as a worker under the precedent's *reasoning*, saying so, or
   ask — never widen the ruling silently.
3. **Settle, don't survey.** If a cheap check would answer it — a grep, a file read, re-deriving a
   `[d]` figure, a query against an artifact that exists — run the check and settle it. The bound is
   roughly ten minutes, no GPU, no REPL pool. A docket padded with things a grep settles spends the
   maintainer's attention on the wrong rows.
4. **Record the WORKER lane as carefully as the BOARD lane.** §3 of the ledger is what stops the
   next session re-asking, and it is only worth anything if it carries *how* it was settled and
   *which* principle or precedent was used. "I decided X" is not a record.
5. **Never widen a rule from a position of having seen the data.** If a question exists because a
   guard fired against a result you wanted, the WORKER answer is the one that keeps the rule, and
   the board item — if any — is a *prospective amendment*, filed as such (WR-20).
6. **A board item is presented, not mentioned.** The maintainer has not read the thousands of lines
   of documentation the question grew out of. §5's standard is mandatory, and `board.py deck`
   enforces the parts and warns on every undefined term.
7. **Two slides, four questions, one pass.** `AskUserQuestion` takes at most four; a deck takes at
   most two slides. Rank by what they unblock, ask that batch, and say what is queued behind it
   without asking it.
8. **Check the ledger before and after**: `board.py check --strict`.

## The pass

```bash
hostname                                     # never infer it; node1 and the laptop differ
PYTHONNOUSERSITE=1 python3 .claude/skills/board-secretary/board.py check
PYTHONNOUSERSITE=1 python3 .claude/skills/board-secretary/board.py harvest   # --all, --json
```

`harvest` prints two lists: decision-shaped open lines in `doc/`, `plan/`, `config/` and `reports/`,
and ruling-shaped lines with no ledger row sharing their vocabulary. Both are text matches —
**most are history**, or a sentence *about* a decision rather than one owed. Read each in place.
The second list is the ledger's own backlog: a ruling that is in the tree and not in §1 is one the
next session will re-ask.

Then, per question — the session's own, plus whatever `harvest` surfaced that is genuinely open:

## 1 · Resolve it against the ledger

```bash
PYTHONNOUSERSITE=1 python3 .claude/skills/board-secretary/board.py precedent <term> [<term> …]
```

Four outcomes, and three of them end the question:

- **Already ruled, and the ruling covers it** → WORKER. Record it in §3 with the `BD-0NN` id as the
  precedent, quote the ruling, act. Tell the session's requester which row answered it.
- **Already ruled, and the ruling's *scope* excludes it** (rule 2) → carry on to §2, and name the
  near-precedent in the row: the maintainer will want to know their earlier answer was read.
- **Ruled, and the ruling's mechanism no longer holds** — the measurement it rested on was
  re-measured, the hardware it described was repaired, the artifact it governed was withdrawn →
  BOARD, intent test `precedent-conflict`. This is the one case where re-asking is the service.
- **Never ruled** → §2.

## 2 · The intent test

A question is **BOARD** if at least one of these is true. If none is, it is **WORKER** — say which
test you checked it against, in one clause, and settle it.

| test | the question is the maintainer's because it… | this project's instance |
|---|---|---|
| `objective` | changes what counts as success, or the ranking key | pass@1 → verified pass@32+ (BD-001) |
| `spend` | commits or cancels material resource — roughly a card-day of new work, money, or the maintainer's own time | the ~46.5 h verdict campaign cancelled mid-flight (BD-002) |
| `foreclosure` | throws something away, or is expensive to undo: a freeze, a withdrawal, a deletion, a retirement | corpus_v4 dropped (BD-017); `ws-rtx5080-bottom` retired (BD-010) |
| `scope` | changes whether the maintainer gets to see the thing they said they wanted to see | "SCMD quality is the target and the AR comparison is deferred" (BD-007) |
| `rule-change` | moves a pre-registered threshold, amends a rule that has governed a run, or edits a governance file | every row of `gates.toml`'s pre-registration table |
| `claim` | changes what the project claims publicly, or sits in a class the maintainer has reserved — architecture proposals, naming, representation | "names are NOT provided" (BD-016); the techreport's framing rule |
| `precedent-conflict` | two standing rulings disagree, or a ruling's basis no longer holds | §1's narrowed rows |

**Everything else is a design choice**, and the list is long: which host a non-comparative pass runs
on, a micro-batch the VRAM allows, the name of an internal artifact, a refactor, an added guard or
test, a default inside a band the project already declared, log verbosity, which of two equivalent
implementations, the order of independent work.

**Four that look minor and are not**, because each changes what a result can be compared with — the
thing the maintainer is actually buying: a **tokenizer or vocabulary** change; a **seed or
replication** policy; a **sampler default**, when the sampler is what is being measured; and
**switching off a control** (a gold control, a null arm, a placebo). Treat these as `objective`.

## 3 · The two hard cases

### 3.1 A gate failed · a threshold was missed

**A failed threshold is a question about the threshold before it is a question for the board.** Ask
these four, in order, and most such questions never reach the maintainer:

1. **What is the comparator?** Against what is this figure good or bad — an earlier arm, a matched
   control, a published number, a zero-parameter floor? **A figure with no point of comparison does
   not stop a full-scale experiment.** It can be reported, it can be caveated, it cannot halt. (A
   26.5% ambient floor nobody had measured is what a 10.375% pass@1 should have been read against —
   GAP-M7-007; the ratio, not the number, was the finding.)
2. **Was the threshold measured, or predicted?** A bound guessed before anything was measured — and
   this project writes those deliberately, as pre-registration — carries information about whether
   the *prediction* was right, not about whether the *work* is bad. `Lp` 64 missed a 0.90 bar by
   0.0006; `k_freq_maxdev`'s closed form showed its bound was never satisfiable at all.
3. **Is the horizon meaningful?** A ranking at 8 epochs inverted at 100 (`[S37]`'s β₂). A gate read
   at a step count nobody validated measures the step count. Same for seeds (one is not a
   replication), for the split (is it the population the claim is about?), and for the proxy (loss
   or MRR standing in for verified pass@k).
4. **Is it a `do_not_proceed_if`, or a report-only row?** This decides the lane:
   - a **stop clause that fired is a decision the maintainer already took**, in advance, on purpose.
     Honour it. It is not a new board item, and the fired rule stays fired. The board item, if
     anyone would act on it, is prospective — *"amend this clause for future runs?"* — never *"may I
     read it differently now?"* (rule 5);
   - a **report-only row is not a stop at all.** Escalating one into a halt is the costliest version
     of this mistake: it buys nothing and stops work on a figure that was never load-bearing.

So the WORKER answer to "the gate failed" is usually all four of: keep the fired rule fired; record
the figure and, explicitly, that it has no comparator; continue everything the rule does not govern;
and file the rule's weakness as a prospective amendment if it will matter again. Escalate only when
*continuing itself* costs material spend and the sole argument for continuing is that the threshold
looks meaningless — then it is `spend` + `rule-change`, and the deck says exactly that, with the cost.

### 3.2 A hyperparameter · a small code change

Measure it against intent with three probes:

- **Does the maintainer still see what they wanted to see?** If the answer to their question survives
  the change unchanged, it is a design choice.
- **Does it change what a result is comparable with?** A second moving knob, a changed vocabulary, a
  different seed policy, a changed evaluation path — all break comparability, which is `objective`.
- **Does it change the cost materially?** Under a card-day, in the WORKER lane.

If all three say no, settle it, record one line in §3 — *the choice, the reason, the probe that
cleared it* — and do not mention it in chat beyond a clause. A hyperparameter inside a declared band
is the clearest case there is.

## 4 · Settle the WORKER lane

Add a §3 row: the question, **how** it was settled (the check you ran, the precedent you applied,
the reasoning), **which** principle or `BD-0NN` precedent carried it, and **where** the decision is
recorded in the work itself (the config line, the doc section, the commit). Then do the thing.

If the settling turned out to rest on something a cheap check could refute, run the check first
(rule 3) and record the command. An unchecked assumption recorded as a settled decision is worse
than an open question.

## 5 · Prepare the BOARD item — the deck

```bash
PYTHONNOUSERSITE=1 python3 .claude/skills/board-secretary/board.py deck --scaffold BD-0NN
#   fill doc/decks/board-<date>/deck.md, then:
PYTHONNOUSERSITE=1 python3 .claude/skills/board-secretary/board.py deck doc/decks/board-<date>/deck.md
```

One question per slide, **two slides maximum**, and every slide carries all seven parts —
`board.py deck` fails without them:

| part | what it must contain |
|---|---|
| **The ask** | one sentence, decision-shaped: *"Do we (a) … or (b) …?"* |
| **Where this came from** | three to five lines for someone who has read nothing since a named date: which campaign, what changed, why the question appears now |
| **Terminology** | every project term on the slide, one line each, in words someone outside this project would use. The checker warns on each term used and not defined |
| **Example** | a real one — an actual row, proof, or figure, with the artifact named. Not a schematic. This is the part that makes a vague question answerable |
| **Options** | a table: what it does · cost · what it buys · what it loses · reversible? |
| **Recommendation** | your pick, one sentence of why, **and the one finding that would change it** |
| **Not claimed** | what the slide does not establish; which figures are derived rather than measured; what nobody has measured |

`.claude/skills/board-secretary/example-deck.md` is a filled example at the standard (its question is
invented — the header says so). Send the HTML as the artifact; it is self-contained. **Look at it
before sending it**: node1 has no browser, so screenshot on hyperlolipop the way the orchestrator
does, or read the HTML.

Two things the deck must not do: quote a figure without naming the artifact it was reduced from, and
present a recommendation as a conclusion. The banner `board.py` writes says both.

## 6 · Ask

Send the deck, then ask through `AskUserQuestion` — at most four questions, one per `BD-0NN`, the id
as the `header`, the recommended option first and marked `(Recommended)` only where the evidence in
hand supports it. The question text stands on its own: someone answering on a phone without the deck
open should still know what they are choosing between.

Set `asked on` in the docket row the moment you ask, with the deck path. An item asked without a
deck is a `check` error.

## 7 · Record the ruling, then propagate it

The maintainer's answer is recorded **verbatim**, dated, in the ledger — and in exactly one place,
which is why §1 exists. Then it moves outward:

1. §1 gains a standing row: the decision, its scope, **what it does not settle** (rule 2; write this
   even when the maintainer did not say it — write what their words do *not* cover), the authority
   anchor, state `standing`. The docket row moves out of §2.
2. The question's own home is updated in its own voice: the `D` row in a `doc/` register becomes
   `**ruled <date>** — (a), <the maintainer's words>`; an `EXPERIMENTS.md` row gains
   `**Unlocked <date> — option (b)**: …`; a plan document's open fork is closed with a dated note.
3. A ruling that moves a threshold or amends a fired rule is applied **in a commit that says why**,
   with the pre-registration table row — it is never applied by editing `gates.toml` quietly, and an
   amendment to a rule that has governed a run is a new numbered amendment, not an edit.
4. If the ruling was given in chat or in a Claude doc and nowhere else, the ledger row's authority is
   `off-repo: <where>` **plus the quote**. That is the common case and the reason §1 exists: BD-015
   and BD-016 live nowhere in this repository.
5. An answer that rules more broadly than you asked is recorded at the width the maintainer gave it,
   and the extra width is said out loud in your report — not quietly inherited by neighbouring rows.

Then report: what was settled in the WORKER lane (counts, not a list), what was ruled, what each
ruling now binds, what you did not ask and why, and the next batch.

## Traps

- **Asking twice is the failure mode this skill exists to prevent.** Precedent search first, every
  time. Fifteen months of rulings are in `gates.toml` comments and queue-file prose.
- **A deferral is a decision with a date, not a standing veto** (`experiment-stewart`'s rule). It is
  re-askable; treat it as precedent for *then*, not as a refusal forever.
- **"The maintainer's decision" in a document is often a *statement that one is owed*, not a record
  that one was taken.** `harvest` cannot tell these apart; you must read the passage.
- **A question with no action behind it is not a question.** If no option changes what anyone would
  do next, drop it and say so.
- **Batching is not bundling.** Four questions in one ask is fine; four questions welded into one
  compound question is unanswerable.
- **A lane is not permanent.** A WORKER choice that later turns out to have moved an objective
  becomes a board item with its history attached — the §3 row is the evidence, which is why it is
  written down.
- **Don't let the ledger become an authority.** It records *who decided what, when*. Thresholds stay
  in `config/gates.toml`, status in `reports/SCOREBOARD.md`, `[m]` figures in `reports/*.json`.

## Wiring

- Skill: `.claude/skills/board-secretary/` — `SKILL.md`, `board.py` (stdlib only; `check`,
  `precedent`, `harvest`, `deck`), `example-deck.md`.
- Ledger: `plan/DECISIONS.md` — §1 standing decisions · §2 the docket · §3 settled by the worker ·
  §4 on hold · §5 withdrawn. Append-only; ids never reused.
- Decks: `doc/decks/board-<YYYY-MM-DD>/deck.{md,html}`, beside the project's other decks. Publish to
  Dropbox the way `main-orchestrator` does when the maintainer reads from there.
- Hands off to `open-questions` (a whole analysis needs its register), `experiment-stewart` (the
  question is about an `EXPERIMENTS.md` row), `experiment-spec` (the ruling requires a new
  experiment), `main-orchestrator` (the ruling frees or books a card).
- Commit only if asked, following `.githooks/commit-msg`: subject `S<stage>(<module>): …`, trailers
  `Plan item:`, `Tests:` (quote `board.py check --strict`), `Host:` (equal to `hostname`) and
  `Report:`. Note the stale-`hooksPath` trap: use
  `git -c core.hooksPath=<this tree>/.githooks` from a worktree.
