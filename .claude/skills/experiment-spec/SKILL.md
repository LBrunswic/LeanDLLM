---
name: experiment-spec
description: "Turn a discussion into a committed experiment — write the specification, build or plan the code it needs, and register it in plan/EXPERIMENTS.md with an explicit CODE READY / PARTIAL / NONE annotation so nobody schedules an arm whose instrument does not exist. Use when a conversation has produced an experiment worth running and it needs writing down, when asked to spec an experiment, propose or design an arm or a sweep, register something in the backlog, check whether an experiment's code is ready, or plan the implementation an experiment is waiting on. Triggers on: 'spec this experiment', 'write down the experiment', 'add it to the backlog', 'register this in EXPERIMENTS.md', 'is the code ready for this', 'design an arm', 'propose a sweep', 'what would it take to run this', 'plan the implementation', 'turn this into an experiment'."
---

# Experiment spec — from a discussion to a row, an instrument and a plan

Three deliverables, in this order, and the order is the point:

1. **A specification** — the question, the arm, the scoring key, the horizon its answer is valid
   for, and what would make it unreadable. Lives where the experiment's *kind* says it lives (§2).
2. **A backlog row** in `plan/EXPERIMENTS.md`, carrying a **code-readiness annotation** (§4) —
   because the register's failure mode is a row that reads like a plan and has no instrument behind
   it.
3. **An implementation plan, or the code**, when readiness is not READY (§5).

The skill exists because this project has repeatedly held every term of a product and never formed
it. `optim.schedule_total_steps` did not exist, so three LR sweeps ranked a transient and were
retired. The four P17 optimiser arms were built inert in `c379769` and appeared in the register as
the phrase *"the Phase-1 survivors"*, naming none of them. A row that does not say whether its code
exists is a row whose cost nobody can estimate.

## What this skill is not

- **Not `stage-audit`.** That audits built work against the plan and writes `WORK_REVIEW.md`. This
  writes *forward*: a thing to do, not a judgement on a thing done.
- **Not a pre-registration authority.** `config/gates.toml` owns thresholds and
  `tests/fixtures/*_prereg.json` owns campaign rules. This skill may CREATE a pre-registration for a
  new experiment; it may never edit one that has already governed a run. A fired rule stays fired.
- **Not a scheduler.** Placement onto a card is an ops decision. Produce the queue file; do not
  launch it unless asked.
- **Not a results page.** `plan/EXPERIMENTS.md` says so in its own header: it may not state a
  threshold, a stage status, an `[m]` figure or a result. Rows POINT.

## Hard rules

1. **State the horizon the answer is valid for, in the spec, before it runs.** This is the rule
   this project paid the most for. `[S37]`'s screen ranked `beta2 = 0.999` above 0.95 by 0.027 nats
   on three seeds at **21,104 steps = 8 epochs**. Measured on 2026-09-20 at 100 epochs on one paired
   design, the same knob **loses**: 0.264693 / 0.226862 / **0.251848** at epochs 10 / 50 / 100
   against the control's 0.287776 / 0.241488 / **0.234773**. A short-budget ranking did not shrink,
   it **inverted**. So "which knob wins" is never a property of a knob; it is a property of a knob
   at a budget, and a spec that does not name the budget has not asked a question.
2. **Check every quantity a decision rule reads for a PASSING sanity gate.** Live example:
   P17's `wsd_cooldown_beta2` is admitted by `S >= edge` and nothing else, where `S` is a
   preconditioned-curvature ratio — and both Phase-0 sanity gates fail (`tail_mass_in_band` false,
   finite-difference vs autograd 0.166), which amendment 2 says voids every curvature rule. The arm
   is admitted by a quantity the campaign itself voided. `sam` survives the same audit only because
   its trigger is a disjunction whose first limb is curvature-free. **Write triggers as
   disjunctions over independent instruments** when you can, and never key a rule to a single
   instrument that has not passed its own validation.
3. **One knob per arm, and name the overlap.** An arm that moves two things measures neither, and
   the larger effect writes the headline whatever the smaller one did — `configs/pilot40m-tuned.toml`
   declines `ptr_aux` for exactly this reason. When two rows touch the same knob (X-029's WSD at 100
   epochs against X-012's `wsd_cooldown_beta2` at 8), say so in **both** rows, and say that whichever
   runs second is read against the first rather than against `ctl`.
4. **Land code INERT first, and measure that it changed nothing.** The adopted stack landed one
   commit before anything switched it on, and with the flags off the same pass returned **341.906**
   against a pin of **341.916** — which is what made its own figure readable afterwards. `c379769`
   did the same for all four optimiser arms. The inert commit is not caution, it is the control:
   without it, a later measurement cannot separate the knob from the port.
5. **Adding an `_OPTIONAL` key to a config moves THAT config's hash.** Not every config's — the
   original `configs/micro.toml`-only rule in `scmd/train/run.py` has been overtaken, and six
   configs now declare these keys. The rule that still binds: never add a key to a config whose hash
   is pre-registered provenance (`base.toml`, `pilot40m.toml`, `ar40m.toml`, `main150m.toml`,
   `smoke.toml`) — `config_hash` is in `IMMUTABLE_PROVENANCE` (`scmd/train/metrics.py:168`) and in
   `tests/fixtures/r4_prereg.json`, and moving it breaks `--resume` on the finished arms. Declaring
   it in a **new** config is free.
6. **Price the arm from a measured wall-clock, not from ms/step.** `s37-tuned-pilot` ran steps
   5,276 → 263,800 in 38.60 h on node1 with the per-epoch in-loop eval: **1.64 days**, against the
   **1.41** that `115.806 ms × 4 × 263,800` predicts. The eval and the checkpoint cadence are real
   time. And set `timeout_s` from that number — P17 Phase 0k died at `timeout_s = 21600` with 13 of
   16 branches written and the truncation fell entirely on the arm its decision rule reads against
   (X-043).
7. **Never state a result in `plan/EXPERIMENTS.md`.** Point at the artifact, the fixture or the
   command that re-derives it. X-012 names `python tools/p17_rules.py --diag-root
   $data_root/data/grad_diag` rather than quoting the verdicts, and that is the pattern.
8. **Keep the file's own invariants, and check them rather than trusting the edit.**
   `.claude/skills/experiment-spec/backlog.py` is the checker: unique IDs, exactly four columns per
   row, the proposed block equal to the rows whose design cell reads *none yet*, and every row
   carrying a readiness marker. Run it before and after.
9. **Write the caveat before the motivation.** The file's own rule 2, and it is right: the caveat is
   the part that decays first and the part a later reader most needs. A row with a glowing rationale
   and no caveat has not been thought about yet.
10. **A row whose answer nothing could act on is motion, not progress.** Say that in the row instead
    of proposing it. The standing example is an instrument whose output only a refused rebuild could
    consume.

## 1 · Extract the spec from the discussion

A discussion contains more than an experiment. Six fields, and if you cannot fill one from the
conversation, ask rather than invent:

| field | the test it must pass |
|---|---|
| **question** | It has an answer that could come out either way, and both ways are useful. |
| **mechanism** | *Why* you expect the sign you expect — a citation, a measurement, or a code path. No mechanism means a null result teaches nothing. |
| **arm** | Exactly one key moved from a named baseline, with the baseline's `config_hash` verified by re-resolution. |
| **horizon** | Steps or epochs, and the statement that the answer is scoped to it (rule 1). |
| **scoring key** | Primary, and the secondary that must be reported beside it. Loss is not the headline in this project: `doc/ceiling-review-2026-09.md` §3.4 records a loss/MRR gain costing proofs three times over. |
| **what makes it unreadable** | The refusal condition. Not a caveat — a condition under which no comparison is read at all. |

**The comparator is part of the spec.** The cheapest experiment is one whose control already
exists: the four schedule-round arms are `configs/pilot40m-tuned.toml` with one key moved, so their
control is a completed 100-epoch run nobody has to spend again. Look for that before designing a
control arm.

## 2 · Where the specification lives

Pick by kind. Getting this wrong is the most common way a good spec becomes unfindable.

| kind | home | precedent |
|---|---|---|
| a single arm | `configs/<tier>-<arm>.toml`, motivation in the header comment | `configs/pilot40m-sched-wsd.toml` |
| a campaign with decision rules | `tests/fixtures/<name>_prereg.json` + `tests/unit/test_<name>_prereg.py` | `p17_prereg.json`, `kcap_prereg.json`, `arch_ladder_prereg.json` |
| a multi-arm sweep | a `BATCHES` entry in `tools/sweep.py` | `_p17_arms` |
| the reasoning behind a round | `doc/<topic>-<YYYY-MM-DD>.md`, headed *"Analysis, not evidence"* | `doc/lr-review-2026-09-20.md` |
| the thing that runs it | `plan/queue/<date>-<host>-<name>.toml` | `plan/queue/2026-09-20-node1-schedule-round.toml` |

**A config header comment is a real specification here, not a comment.** `configs/pilot40m-tuned.toml`
carries the whole `[S37]` verdict table, why `ptr_aux` was not taken, and the dropout caveat that
later became an arm. Write it as the thing the next reader will find when they wonder why a value is
what it is.

**If the experiment carries a prediction, write it down before it runs.** `configs/pilot40m-ep50.toml`
states its expected landing point and the table it is derived from, so the outcome is a prediction
and not a reading. That is free to do and impossible to do afterwards.

## 3 · Decide readiness honestly

**Readiness is orthogonal to design-existence, and the register conflated the two until this skill
existed.** The proposed block proves it: X-046 (`ema_decay`) and X-047 (`weight_decay`) have no
pre-registration and fully working code — both are first-class `[optim]` schema keys — while X-041,
X-043, X-044 and X-045 have clear designs and no code at all. So ask the two questions separately.

Readiness is about the **instrument**, not the answer:

- **READY** — every knob the arm moves is reachable from a config or `--set`, every quantity the
  scoring key needs has a producer, and a short real run would not fail. Prove the first by
  resolving the config; prove the second by naming the tool.
- **PARTIAL** — the arm trains but something the *reading* needs is missing. Say which. An arm whose
  scoring key has no producer is PARTIAL, not READY, and this is the class the project keeps
  mis-filing: WR-79's six `gate.*` rows were pre-registered with no implementation and the absence
  was held only by prose.
- **NONE** — the knob does not exist, or exists and is unreachable. `betas` and `eps` were literals
  in `scmd/train/loop.py:274-275` and absent from `_SCHEMA`: not merely unswept but **unsweepable**,
  and that state lasted from S9 until 2026-08-09.

**Resolve the config before claiming READY.** One command, and it is the difference between a
checked claim and a hopeful one:

```python
from scmd.common.config import resolve, hash_of
cfg = resolve("configs/<arm>.toml")
print(hash_of(cfg)[:12], cfg["optim"])
```

And for anything touching the learning rate, print the realised schedule from `LrSchedule` rather
than trusting the keys — the WSD arm's *"6.3× less time below 1e-4"* is a re-derived number, not an
asserted one.

## 4 · Register it

Append to the right block of `plan/EXPERIMENTS.md` under the file's own "How to add a row" rules,
with the **readiness marker leading the design column** so the four-column shape survives:

```markdown
| **X-0NN** | <name> | <what it asks · why · caveat> | **CODE READY** · `configs/…` · `plan/queue/…` |
| **X-0NN** | <name> | … | **CODE PARTIAL** — <what is missing> · `tests/fixtures/…` |
| **X-0NN** | <name> | … | **CODE NONE** — <what must be built> · *none yet* — would extend `…` |
```

Rules that the checker enforces:

- The marker is the **first** element of the design column. `*none yet*` stays where it is, so the
  file's proposed-block invariant is untouched.
- **PARTIAL and NONE must name the gap.** A bare `CODE NONE` is the failure this annotation exists
  to prevent.
- IDs are permanent and never reused; take the next free one **in the right block** (campaigns in
  the 0xx/02x ranges, proposed in 04x).
- A superseded row keeps its ID, gains the reason, and moves to **Superseded and withdrawn**, whose
  design cell reads `*superseded by X-0NN*`.

```bash
PYTHONNOUSERSITE=1 python .claude/skills/experiment-spec/backlog.py
```

## 5 · Plan the implementation, when readiness is not READY

The plan is four commits, and the first is the one people skip:

1. **Inert.** The knob exists, defaults to today's behaviour, and a test proves the default is
   *bitwise* identity and **draws nothing from the generator**.
   `tests/unit/test_model_dropout.py` is the template: at `p = 0` the module is bitwise identity, it
   consumes no RNG (so `[S11]`'s bitwise resume holds), and it carries no parameters or buffers (so
   counts, `state_dict` keys and existing checkpoints are unmoved). `tests/unit/test_train_optim_arms.py`
   does the same for the four optimiser arms.
2. **Reachable.** The key is in `_SCHEMA` or `_OPTIONAL` and declared in a config whose hash is not
   pre-registered provenance (rule 5). `apply_overrides` refuses a key the resolved config does not
   already have, so a knob nobody declared cannot be reached by `--set` either.
3. **Readable.** The scoring key has a producer, and it is a *different* pass from the one that
   trains. The strongest thing an instrument can do is agree with a different one; build the second
   pass when a number matters.
4. **Measured inert.** Re-run the pass the arm will be judged by, with the knob off, and show it
   returns the committed figure. Only then is the flip a measurement of the knob.

**Say what the plan costs in the row**, and separate the two kinds of blocked. X-047 is the worked
example: `weight_decay` is fully implemented and a result on it *may not be adoptable* because
`MATCHED_FIELDS` forbids varying it per arm. The measurement and the permission are different
problems, and only one of them is cheap.

## Traps that have already bitten

- **A pre-registered rule can name a real key whose measurement nothing computes.**
  `test_every_stop_condition_names_a_live_instrument` (`tests/unit/test_report_queries.py`) passed
  while `[S17]`'s six `gate.*` rows had no implementation, because the clause named five *threshold*
  keys. Naming is not producing.
- **A synthetic test source can hide an entire module's data contract.** The whole M5 suite was
  green against `int64` the real corpus never produces; it surfaced at step 1 of a 7.6-hour run.
  Where a module has a synthetic and a real source, one test must cross the seam with the real one.
- **A defensive `getattr(obj, "attr", None)` guard that SKIPS is indistinguishable from one that
  succeeded.** It has bitten in at least three modules. Refuse rather than skip.
- **`--steps` caps how many steps RUN and never touched `LrSchedule`.** Every arm of the 2026-08-09
  `lr`/`warmup` batches finished at ≥ 99.98% of peak. If your sweep varies a budget, set
  `optim.schedule_total_steps` per arm; `tools/sweep.py._plan` does it and says why.
- **Run a short REAL run before a long one, and profile before building the fix a gap prescribes.**
  GAP-M5-011 prescribed a prefetcher; profiling found 85% of the cost in one line and a 16.2× fix
  that put the number below that gap's own build-it threshold.
- **A per-step ratio over a rare class is noise.** Read the bucketed series, never one step row.
- **The in-loop eval scores the EMA, not the raw weights** (`run.py:1714` → `inloop.py`'s
  `ema.average_parameters`), and it pins the design epoch to 0 for the whole run. An offline pass
  chooses an epoch to match a checkpoint. Two passes at different design epochs are **different
  datasets**, not different sampling — check `design_sha` before pairing anything.

## Wiring

- Skill lives at `.claude/skills/experiment-spec/` — `SKILL.md`, `backlog.py`.
- `plan/EXPERIMENTS.md` is the register. It arrived in this lineage by cherry-pick from `a0cd871`;
  if a session finds it missing, that is where it is.
- Reasoning documents go in `doc/`, **never** `reports/` — that directory holds only generated
  artifacts and `tools/scoreboard.py verify` fails on a hand-written file there.
- Commit messages follow `.githooks/commit-msg`: subject `S<stage>(<module>): …` and the four
  trailers `Plan item:` / `Tests:` / `Host:` / `Report:`, with `Host:` checked against `hostname`.
- Do not launch. Produce the queue file and hand it over.
