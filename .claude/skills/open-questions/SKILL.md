---
name: open-questions
description: "Surface what an analysis rests on and what would settle it. Given a doc/ proposal, study, design review, pre-registration draft, plan document, or an analysis from this conversation: list its open questions; its explicit and implicit assumptions, graded by how well they are supported, checking the cheap ones on the spot; the choices the maintainer must make, with what each option costs and loses; and experiments ordered cheapest first, each tied to the items it settles and read by a rule fixed before it runs. Then update the proposal in place, and fold rulings and results back in when they land. Use when asked what an analysis assumes or leaves open, to stress-test or poke holes in a proposal, which experiments would ground or settle it, or to update a proposal after a ruling or a result. Triggers on: 'open questions', 'what does this assume', 'list the assumptions', 'what choices do I have', 'what would settle this', 'ground this proposal', 'stress-test this', 'poke holes', 'update the proposal'."
---

# Open questions — what an analysis rests on, what it leaves to decide, and what would settle it

Given an analysis, produce four lists and one edit:

1. **Assumptions and open questions** — what the conclusions rest on, stated or not, each graded by
   how well it is supported; and what the analysis leaves unanswered.
2. **Choices** — the decisions it needs from the maintainer, including the ones it made silently.
3. **Experiments** — cheapest first, each settling named items above, each with the rule that reads
   its outcome written before it runs.
4. **The updated proposal** — the register written into the analysis, dated corrections where a
   check refuted something, and pointers from load-bearing claims to the rows that doubt them.

And one more that is cheap and easy to skip: **what this pass settled on the spot**, with the
command, so the register holds only what is genuinely open.

The project has done this by hand three times in one week, and it paid each time:
`doc/vocab-2k-conclusions-2026-09-28.md` §8–§10 (tensions, D1–D16, tests cheapest first),
`doc/v5d-nameless-types-2026-09-29.md` §7–§8 (amendments, what remains untested), and
`doc/v5d-tokenizer-proposal-2026-09-29.md` §9 (Q1–Q25, each with *known / default / closes by*,
closers tagged **[R]** ruling, **[M]** measurement, **[T]** training run). That last format is the
model. The skill makes it repeatable, and points it at the class the hand passes did not hunt: the
**implicit** assumption. The costliest ones this project paid for were never written down as
assumptions at all:

- `configs/main150m.toml` said `ms32k`, corpus_v2 was ms16k-encoded, and nothing compared the two:
  a 3.96-day run trained a pointer-blind model (GAP-RUNS-016).
- `--steps` capped the steps run and never reached `LrSchedule`, so the August LR sweeps ranked
  descent at ≥ 99.98% of peak LR (GAP-RUNS-019).
- `[S37]` ranked `beta2 = 0.999` above 0.95 at 8 epochs; at 100 epochs the ranking inverted.
- GAP-M7-008 measured one model at one seed on two cards and was stretched into "one card per
  contrast", until the maintainer withdrew the stretch (`856e3a4`).

Each was one register row away from a one-line check or a named experiment.

## What this skill is not

- **Not `stage-audit`.** That judges built work against the plan and writes `WORK_REVIEW.md`. This
  reads an *argument* and asks what it stands on. A defect in committed work found on the way is
  named and handed over, not filed as a WR finding from here.
- **Not `experiment-spec`.** This *proposes* experiments inside the analysis. Registering one in
  `plan/EXPERIMENTS.md`, writing its pre-registration and building its instrument is
  `experiment-spec`'s job — hand over when asked, with the row's fields as its inputs.
- **Not `experiment-stewart`**, which puts questions about rows already in the register.
- **Not a decider.** A choice ends in a maintainer ruling. Recommend a default and say why; never
  record a default as a ruling.
- **Not evidence.** Nothing here creates an `[m]` figure, moves a `gates.toml` key or satisfies a
  `required_measurement`. A check run during the pass is a reading aid with its command beside it.

## Hard rules

1. **Anchor every row twice** — where the analysis states or leans on the item (`§4.2`, line 312),
   and what supports it (a tagged source with its own anchor), *or the statement that nothing does*.
   The second anchor is the one that finds problems: no support means the verdict is `unexamined`,
   and saying so is the finding. An item the analysis never mentions is marked *raised here*.
2. **Check before you list.** Whatever costs less than asking gets done in the pass: reading a file
   at the cited revision, a grep, re-deriving a `[d]` figure from unrounded inputs, a query against
   an artifact that already exists, `git show <sha>:<path>`. Record it under *Checked in this pass*
   with the exact command you ran — stage-audit's rule, because a command edited after running has
   lost its verification. The bound: no GPU, no REPL pool, no new instrument code, nothing past
   about ten minutes. Anything more is an experiment. A register padded with things a grep would
   settle spends the maintainer's attention on the wrong rows.
3. **Read every measurement for exactly what it measured** — population and `corpus_id`, split,
   tier, horizon, seeds, host, metric — before accepting it as support for a claim about something
   else. The commonest dubious assumption here is a real measurement stretched past its scope.
4. **A rule binds only with a reason that still holds.** For each constraint the analysis obeys
   ("must", "never", "only on node1"), find its mechanism and evidence, or call it a bare
   statement. The maintainer overrides bare statements.
5. **List only what is load-bearing.** A row belongs in the register when a number, a default, a
   recommendation or a decision changes if the item is wrong — and the row says which. Ten
   load-bearing rows beat forty hedges; the maintainer reads the first screen.
6. **Every experiment settles named rows and names the decision its outcome moves**, with the
   reading rule fixed before it runs: which result sends which choice which way, and what makes the
   result unreadable. Choosing the rule after seeing the data is the move WR-20 refuses. An
   experiment whose answer nothing would act on is motion: drop it, or say why it stays.
7. **Price from measured wall-clock, name the card, and state the instrument.** A pilot-40M
   100-epoch run with in-loop eval measured **1.64 days** on node1 (`s37-tuned-pilot`), not the 1.41
   that ms/step predicts. Readiness uses `experiment-spec`'s vocabulary — **ready** / **partial** —
   what is missing / **none** — what must be built — and a readiness claim names the tool.
8. **A choice carries its options and what each loses.** The analysis's default is a proposal, not
   a ruling. A choice the analysis made without saying so is itself a row.
9. **Update without erasing.** Never alter an `[m]` figure; add beside it. Never renumber an ID.
   A correction is dated and says what was wrong and which check showed it. A doubt is marked and
   routed to the register, not written into the prose as a conclusion. If the analysis already has
   a register, extend it in its own format and numbering.
10. **Don't commit, register or launch unless asked, and don't edit what another session or a
    governance rule owns** — a doc uncommitted in another worktree, a pre-registration that has
    governed a run, `config/gates.toml`, anything under `reports/`, `WORK_REVIEW.md`. Write the
    register beside it instead (§0).

## 0 · Resolve the analysis, the host and the tree

```bash
hostname
git status --short -- <doc>; git log -1 --format='%h %cs %s' -- <doc>
PYTHONNOUSERSITE=1 python3 .claude/skills/open-questions/oq.py inventory <doc>
```

- **Host.** Run `hostname`; never infer it. On node1 `$data_root` is present, so a check you
  expected to be impossible will run, and `ssh node1` from node1 fails on publickey.
- **Revision.** Review a committed state and record its sha. If the doc is dirty, or another session
  touched it in the last hour, say so and re-read it immediately before editing (§6).
- **What happened since.** An analysis more than a day or two old has usually been partly answered
  by the time you read it: its arms ran, a rule it obeys was narrowed, a figure it quotes was
  re-measured. Look before listing anything —
  `git log --all --since=<the doc's date> --oneline --grep=<its key terms>`,
  `grep -rn "<the doc's file name>" plan/EXPERIMENTS.md doc/`, and the artifacts it anticipated
  under `$data_root`. An answered question is folded in as a re-entry (§7), not listed as open; a
  rule narrowed since is a *drift* row.
- **Where the register goes.**

  | the analysis is… | the register goes… |
  |---|---|
  | a `doc/` proposal or study in this tree | into it, in place (§6) |
  | a governed artifact, or a doc another session owns | `doc/<topic>-open-questions-<YYYY-MM-DD>.md`, citing the analysis at its sha and naming the amendment it would need |
  | a plan document (`plan/P*/`) | into it, if the maintainer asked; otherwise the sidecar |
  | an analysis in this conversation | into chat; then offer to write the analysis and its register to `doc/` |

- **Read the whole analysis, then its sources table.** `inventory` is the map: sections, counts of
  evidence tags, lines naming an unknown or hedging, rule lines, choice lines, `[x]` design choices,
  figures in paragraphs that carry no tag or citation, the ID families already in use (so yours do
  not collide), register-like sections that already exist, and whether the doc itself is pushed.
  It flags lines and judges none; most flagged lines are fine.

## 1 · Inventory what the analysis claims

Build the claim map before judging anything. For each load-bearing claim — one a conclusion,
default or recommendation leans on — note what kind of support it has, and ask the matching question:

| support | ask |
|---|---|
| `[m]` measured | measured on what: population, split, tier, horizon, seeds, host? Is the artifact still there? |
| `[d]` derived | does it re-derive from its inputs, unrounded? units? |
| `[c]` code fact | true at which revision? The code moves; cite `@sha` |
| `[r]` ruling or article | ruled by whom and when? Does the text conflict with itself or with a later ruling? |
| `[lit]` literature | validated at what scale, objective and data regime? Most of the library is decoder-only AR ≥ 1B on single-pass data; SCMD is 47M–145M masked diffusion at ~100 epochs |
| `[x]` design choice | presented as a finding? Then it is a choice (a D row) |
| none | `unexamined` — unless a cheap check settles it now (rule 2) |

```bash
PYTHONNOUSERSITE=1 python3 .claude/skills/open-questions/oq.py cites <doc> [--only ALIAS ...]
```

`cites` resolves each `ALIAS:line` through the doc's own sources table — at the pinned revision
when the row names one — and each `path:line` at the doc's own last commit (the code it described),
flagging **DRIFT** where the working tree differs now. It prints the cited lines beside the citing
sentence, then each source's durability: pushed, **LOCAL ONLY**, **UNTRACKED**, or on this host's
disk only. **It shows the span; you judge whether the span says what the sentence claims.** A
citation that does not support its sentence is an explicit assumption with the wrong support —
`dubious`, or `refuted` if the span says otherwise. A source resolved by basename says **GUESSED**:
confirm it is the file the document meant before reading anything into it. On a long analysis,
read the citations under the conclusions first; you need not read all 300.

## 2 · Hunt the implicit assumptions

An implicit assumption is what must be true for a conclusion to follow and that the analysis never
states. Walk each conclusion, default and recommendation through these lenses. Every lens has
already cost this project something, which is why it is here.

| lens | ask | what it has cost |
|---|---|---|
| **population** | is the figure measured on the population the conclusion is about — split, `corpus_id`, library mix? | R4's hold-out was the three-way intersection, 12.46%, not the ~5% one split suggests; GraphTokennizer's `novel_premises` fold is 95.18% `file`-train (NT §10, *GT sweep*) |
| **scale** | micro → pilot → main; the laptop → node1 | micro over-promised about 3.5× on the signature channels (`doc/ceiling-review-2026-09.md` §3); FP8 was 2.01× on a GEMM and a 1.72× regression end to end |
| **horizon** | does an 8-epoch answer hold at 100? | `[S37]`'s β₂ ranking inverted at 100 epochs |
| **replication** | one seed, one checkpoint, one card? | GAP-M7-008: one model at one seed, stretched into a fleet rule and withdrawn (`856e3a4`) |
| **proxy** | loss, MRR, length or coverage standing in for verified pass@k? | every signature arm beat its control on pointer MRR and lost on the informative complement (`doc/ceiling-review-2026-09.md` §3.2) |
| **instrument** | does it see the switch? can its failure mode occur inside the test? did a guard skip silently? is a per-step rate of a rare class noise? was the card shared? | `throughput()` never read `[perf]`; `ArSampler`'s temperature guard skipped and drew n greedy copies; `ptr_frac_pred` read 0.51× off one step and 0.774 bucketed |
| **contract** | two artifacts that must agree — config and shard, tokenizer and vocab, fixture and code — and does anything compare them? | GAP-RUNS-016, a 3.96-day run |
| **drift** | is the cited code, rule or figure still what it was? who moved since? | a statement of GAP-M7-008 written on 2026-09-11 predates its narrowing on 2026-09-23 |
| **arithmetic** | re-derive `[d]` from unrounded inputs; units; rounding near a bar | `24.141` called a bound the card cannot reach, against the card's 25.281 GB in the same unit (WR-54); 0.8994 against a 0.90 bar |
| **feasibility** | can the target be met at all? | `k_freq_maxdev`'s closed form showed its bound was never satisfiable |
| **distribution** | a budget or cap sized from a mean? | `Lp` went 32 → 64 → 80: a truncation budget cannot be sized from a mean |
| **identity** | are the keys unique? is the draw stable across code and Python versions? | `decls.txt`'s 9 duplicate names make `{name: index}` wrong; the gold-oracle draw was code-dependent |
| **confound** | two knobs moved, two commits, card × seed? | one knob per arm (`experiment-spec` rule 3); WR-78 |
| **floor** | is the effect read against zero when a baseline exists? | a zero-parameter tactic closes 26.5% of the pilot's held-out targets (GAP-M7-007) |
| **authority** | does the rule agree with itself, with `gates.toml`, with a later ruling? is it a bare statement? | the constitution's "any use" against "the first piece of a dotted atom" (`cst2k` Q2) |
| **durability** | will the evidence exist next week — a local-only commit, an untracked KB, `/tmp`, another worktree? | `cst2k`'s citation checker lived only in `/tmp/v2k/` |
| **absence** | "nobody measured X" read as "X is fine"; "not found" without searching everywhere prose lives? | `stage-audit`'s first substantive error |

These are prompts, not a form to fill. One real assumption from one lens outweighs a row from
every lens. When a lens finds something, the row names the lens in its `kind` cell
(`implicit · horizon`), so the maintainer can see *why* it is doubted.

## 3 · Write the register

Tables, so `oq.py check` can read them; prose details below a table only where a row cannot carry
the nuance (`**A3.** …`). Headers are matched by name, so keep them.

```markdown
## <n>. Open questions, assumptions, choices and experiments

**Reviewed <YYYY-MM-DD> at `<sha>` on <host>** by the open-questions pass. Analysis, not evidence:
nothing below is adopted, registered or measured, except what *Checked in this pass* ran, and every
choice is the maintainer's.

Verdicts: **refuted** — a check shows it false · **dubious** — its support is out of scope,
contradicted or a bare statement · **plausible** — indirect support · **unexamined** — none offered
· **holds** — checked. Settled by: `C<n>` a check below · `D<n>` a ruling · `E<n>` an experiment ·
`accepted — <why>`, a risk carried knowingly.

### <n>.1 Checked in this pass

| id | claim | check | result |
|---|---|---|---|
| C1 | <claim> (§x) | `<the exact command>`, or the derivation | **holds** / **refuted**: <what is true>; corrected in §x |

### <n>.2 Assumptions

| id | assumption | kind | where | support | if false | verdict | settled by |
|---|---|---|---|---|---|---|---|
| A1 | <what must be true> | implicit · horizon | behind §4.2's default | [lit] KB:66 — 1B AR, single pass | <what changes> | dubious | E3 |

### <n>.3 Open questions

| id | question | known | default taken | settled by |
|---|---|---|---|---|
| Q1 | <question> | <what is known, with its source> | <what the analysis assumes meanwhile> | D2, then E4 |

### <n>.4 Choices for the maintainer

| id | choice | options — cost · what is lost | default | evidence | gates |
|---|---|---|---|---|---|
| D1 | <decision> | (a) … — … · (b) … — … | (a), because … | A2, C3 | Q1, E2 |

### <n>.5 Experiments, cheapest first

| id | settles | measures (population · horizon) | decision rule, fixed before it runs | host | instrument | cost |
|---|---|---|---|---|---|---|
| E1 | A1, Q2 | … | if … → D1 (b); if … → A1 refuted; unreadable if … | CPU | **ready** — `tools/measure/…` | ~5 min |
```

- **IDs.** `C`, `A`, `Q`, `D`, `E`, unless `inventory` shows the doc already uses a letter for
  something else — NT's `[A1]`–`[A4]` are amendments, so assumptions there take `AS1…`. A doc with
  its own register keeps its numbering: `cst2k` would continue at Q26. IDs are permanent.
- **Order.** Assumptions: refuted, then dubious, then the rest — within each, by what changes if
  wrong. Choices: by how much they gate. Experiments: see §4.
- **Size.** Aim for what the maintainer can read in ten minutes. `cst2k`'s 25 questions are the
  upper end, and it stayed readable by splitting them into rulings, measurements and training runs.

## 4 · Choose and order the experiments

- **Rulings come first**, because they are free and often unblock a measurement. They are D rows,
  not experiments.
- Then, in cost order: a CPU pass over existing artifacts; a REPL pass; a GPU run. Within a class,
  prefer what settles the most load-bearing rows, or gates a choice that gates others.
- **Search before proposing.** The measurement may exist:
  `grep -rn "<key>" doc/ plan/EXPERIMENTS.md reports/ references/ tests/fixtures/`.
- **Prefer an experiment whose control already exists.** `[S37c]` read an arm on existing 8-epoch
  checkpoints by sampling, instead of spending 1.9 GPU-days (`doc/s37c-ptraux-conversion-2026-09-11.md`).
- **A "does channel X help" question needs a null or placebo arm, and a gold control from step 1**
  (GAP-RUNS-016; `zhang2026graphtokeneval`).
- **Write the horizon and the population in `measures`, and the refusal in the decision rule** —
  what makes the result unreadable, so that an inconclusive outcome is recorded as inconclusive
  rather than read either way.
- **Name dependencies** in the row: "after E2", "needs D1".

## 5 · Check what the pass settled, and what it corrected

Every `C` row whose result is **refuted** is a correction owed in §6, and every assumption it
touches moves to `refuted` with the `C` id in its `settled by` cell. A **holds** needs no
assumption row at all: the claim is now supported, and the `C` row is the record.

## 6 · Update the proposal

1. **Re-read the doc immediately before editing** (`git status`, `git log -1 -- <doc>`). The tree
   moves; another session may have edited it while you worked.
2. **Place the register.** If the doc already has an open-questions or decisions section, extend it
   in its own format, and add the blocks it lacks (assumptions, experiments) beside it in the format
   above. Otherwise add a new section before the sources and appendices, numbered in the doc's
   scheme.
3. **Summary.** Add one short item to the doc's summary: the counts, the choices that gate the most,
   the cheapest experiment that settles the most, and anything refuted.
4. **Pointers.** At each load-bearing claim a row doubts, append `(→ A3)`. Do not reword the claim.
5. **Corrections**, only where a `C` row refuted something: fix the claim, and add a dated note —
   *Corrected 2026-09-29: said X; `<command>` shows Y (C2).* An `[m]` figure is never edited: the
   figure stands as measured, and what is corrected is the claim built on it.
6. **Defaults stay** unless a check refuted their basis. Then mark the default *under review (A3
   refuted)* and add a D row. Doubt alone never changes a recommendation.
7. **Sources.** Add every new source the register cites to the doc's sources table, with its state.
8. **Check the register, and read the diff:**

   ```bash
   PYTHONNOUSERSITE=1 python3 .claude/skills/open-questions/oq.py check <doc> --strict
   git diff --stat -- <doc>
   ```

   Fix every ERROR. A WARN is a judgement call: fix it, or say in the report why it stays.

## 7 · When a ruling or a result lands

The proposal is updated again, and nothing already there is erased.

- **A ruling.** The D row's default cell becomes `**ruled <date>** — (a), <the maintainer's words>`.
  Rows it settles get `**settled <date>** by D2` in their `settled by` cell. The body's default
  becomes the ruling, with a dated note. An experiment that only served the ruling becomes
  `**withdrawn <date>** — D2 ruled`.
- **A result.** The E row gains `**done <date>** → <artifact or commit>`. Rows it settles get
  `**settled <date>** by E3: <one-line reading>`, and an assumption's verdict becomes `holds` or
  `refuted`. Corrections follow §6. **Apply the decision rule as written.** If the result falls in
  the unreadable branch, record it as unreadable. If the rule proves mis-specified, open a new Q or
  D row; do not re-read the result under a rule chosen afterwards (WR-20).
- **New questions** the outcome raises get new IDs. Then re-rank what is left: `check` flags every
  open experiment whose rows are all settled.

## 8 · Report to the maintainer

In chat, lead with at most five things:
- refuted load-bearing claims, and the correction made;
- the choices that gate the most, each with the recommended default;
- the cheapest experiment that settles the most;
- any fragile source that would take evidence with it.

Then give the counts and where the register lives (file, section, line). Do not paste the whole
register into chat. Offer three next steps: rule on the top choices now (`AskUserQuestion`, at most
four, one per D row, the D id as `header`, the recommended option first); hand an experiment to
`experiment-spec`; commit.

## Traps

- **A hedge is not an assumption.** `inventory` flags every *likely*, *should* and *about*; most
  are fine. List only what rule 5 admits.
- **A citation that exists is not a citation that supports.** Read the span. The project once made a
  correct constant look 13 orders of magnitude wrong by trusting a summary of a formula over the PDF,
  and `pdftotext` flattens superscripts, so a formula quoted in a note is not mechanically checked
  (`references/OPEN.md` R-9).
- **HEAD is not the code the doc described.** `cites` reads a path cited without a revision at the doc's
  own commit and prints DRIFT; a drifted citation is a question, not an error.
- **Re-deriving from the doc's rounded inputs compounds the rounding.** Take unrounded inputs from
  the artifact.
- **"Default" is not "decided".** Neither is a recommendation that nobody ruled on.
- **A register is about this analysis's argument**, not a project audit. Leave unrelated defects to
  `stage-audit`, with a one-line pointer.
- **A fired pre-registered rule stays fired.** Propose a new experiment or an amendment; never a
  re-reading.
- **ID collisions.** `inventory` lists the families in use. A register that reuses `A1` in a doc
  whose `[A1]` is an amendment makes every cross-reference ambiguous.

## Wiring

- Skill: `.claude/skills/open-questions/` — `SKILL.md`, and `oq.py` (stdlib only):
  `inventory`, `cites`, `check`.
- Output: the analysis itself, or `doc/<topic>-open-questions-<YYYY-MM-DD>.md`. Never `reports/`:
  that directory holds only generated artifacts, and `tools/scoreboard.py verify` fails on a
  hand-written file there.
- Hands off to `experiment-spec` (register, specify or build an experiment), `experiment-stewart`
  (questions about rows already in `plan/EXPERIMENTS.md`), `stage-audit` (defects in built work),
  and `techreport-sync` (when a correction reaches `doc/techreport/`).
- Commit only if asked, following `.githooks/commit-msg`: subject `S<stage>(<module>): …`;
  trailers `Plan item:`, `Tests:` (quote `oq.py check --strict` and the checks you ran), `Host:`
  (must equal `hostname`) and `Report:` (the doc, which is staged in the same commit).
