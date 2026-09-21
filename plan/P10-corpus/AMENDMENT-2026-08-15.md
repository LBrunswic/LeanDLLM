# P10 amendment — S21e's freeze needs a bar it does not have

**Status: every item is settled. Items 1b, 1c, 2, 3, 4 and 6 are EXECUTED; items 1 and 5 were the
maintainer's and both were decided on 2026-08-15.**
Item 1 was **APPROVED and LANDED on 2026-08-15** as `[S21.thresholds].source_accounting = true`
(`config/gates.toml`, commit `ee6226d`) — before any v3 shard existed, which is the only window in
which it is a pre-registration rather than a fit. Item 5 was decided the same day and is recorded
here rather than posed.

> **This header read "the only thing still awaiting approval" until 2026-08-18, three days after the
> rule landed.** `plan/plan.md` and `plan/P10-corpus/gates.md` were corrected on 2026-08-15 and this
> file was not, so a reader following the phase's own documents was told the v3 build was blocked on
> a maintainer decision that had already been taken. Corrected here rather than silently, because
> the stale claim is the same species of defect as WR-103 itself — a record that does not track what
> the code does. `WORK_REVIEW.md`'s WR-103 row is corrected in the same pass.

**Drafted 2026-08-15 at `b6626e8`; rewritten the same day after a verification pass over its own
grounding.** That pass confirmed the core claim, refuted three supporting claims, and — decisively —
found that **the rule the first draft proposed does not catch the failure it was aimed at**. Two
candidate formulations died under stress-testing before either reached `gates.toml`. What changed is
recorded in *What the first draft got wrong* below rather than silently corrected, because the draft
was circulated.

**Against**: `WORK_REVIEW.md`'s fifteenth edition (WR-101, WR-102, WR-103, WR-105),
`reports/gaps/S21.json`, `config/gates.toml` `[S21]`, `config/hosts/node1-v3.toml`, and the live
sweep at `$data_root/corpus/v3d/sweep.json`.

---

## Why now

`[S21]`'s freeze is the last point at which a bar can be added **before** the measurement it governs
exists. After the v3 shard is built, adding one is the move WR-20 refuses and `[S8b]` refused by name
when `k_freq_maxdev` failed.

The audit's own words for the hazard (`WORK_REVIEW.md` WR-103, verbatim):

> a corpus_v3 built from the 48 sources that currently work would go green with nothing red.

That is not hypothetical. **`$data_root/corpus/v3d/sweep.json`, read 2026-08-15 13:08Z (the record's
own mtime is 01:19Z):**

| phase | done | not done |
|---|---|---|
| `env-names` | 77 / 79 | 2 failed (`linglib`, `utils`) |
| `extract` | 34 | 2 failed (`mathlib`, `curve25519dalek`), 1 `zero_yield` (`flttest`), 1 `running` |
| `deps` | 0 | — |

**The sweep is not running.** No `sweep_sources` process exists, `latticecryptotest` is recorded
`running`, and `/data/scmd/corpus/v3d/sweep.lock` still names pid 2218687 from 00:41:36Z. That is a
stale lock in front of a dead run, and the next invocation is refused until it is cleared.

> **CORRECTION 2026-08-17 — the last clause is FALSE, and it cost a reader a step that does not
> exist.** `SweepLock` (`tools/corpus/sweep_sources.py:732-776`) acquires `fcntl.flock(LOCK_EX |
> LOCK_NB)`, and an `flock` is held by the open file description: **the kernel releases it when the
> holder dies.** The `pid … since …` line the lock file carries is advisory text written after the
> lock is taken (`:767-768`), and nothing anywhere compares it to a live process. Verified against
> the live file: `/data/scmd/corpus/v3d/sweep.lock` names pid 1134491, that pid does not exist, and
> a `LOCK_EX | LOCK_NB` probe on that exact path succeeds. So no invocation was ever refused,
> deleting the file is harmless and unnecessary, and there is no `--force` or `--clear-lock` flag
> because none is needed. The same wrong claim is in `plan/plan.md`'s P10 cell and in this
> document's own "what this does not do" list below; both are corrected in the same commit. The
> `running` row is a separate and real thing, and it is handled: `rerun_reason` case 3 (`:523-526`)
> re-runs `pending`/`running` unconditionally, because a supervisor kill is not a verdict.

**Every figure in that table is mutable state, and quoting it is exactly the defect WR-101 filed**
against `9bcd8b6`'s commit message. It is quoted with its read timestamp for that reason, and no
gate anywhere reads it.

77 of 79 is a good number. **It is also exactly the shape of the risk**: a corpus built from 77
sources reports `shard.source_count = 77`, and nothing in `[S21]` compares that to the 79 the
committed `[[lean.sources]]` array froze.

---

## What the first draft got wrong

| the draft said | measured |
|---|---|
| Item 2: the comment is wrong "in code I committed at `27e5efb` and left wrong at `b6626e8`" | **`27e5efb` DELETED it.** `git log --all -S'stays the base in every workspace' -- scmd/lean/cli.py` returns `17ccdaf` (added 2026-08-11) and `27e5efb` (removed 2026-08-14). Its replacement already states WR-102's refutation as a measurement. WR-102's quote was accurate at its audit point `bc1f02a`, which precedes the fix. Only the probe-message half survives. |
| "three code fixes inside an 11-hour run" | Unre-derivable, and the structure is wrong too. v3c spans **8.89 h**, v3d **16.30 h**; first fix → third fix is **24.27 h** of commit time, across **two runs** — `9bcd8b6` landed 1.3 h *into* v3c, `27e5efb` one minute *before* v3d began. |
| Item 5: "~3,900 lexical declarations" | **3,915 theorem+lemma**; **8,606 declarations** counting `def`/`instance`/`structure`. And the 11 sources are only **8 distinct checkouts**: `coinductive`/`heaplang`/`itree` share `ISTA-PLV__Coinductive`, `manual`/`tutorial` share `leanprover__verso-manual`. |
| Item 4's caveat 3 is new ground | It is a **recurrence** of `caveats.md` caveat 15, whose rule already says an injected snippet must elaborate against core alone. Recurrence is a stronger argument for recording it, not a weaker one — but it must be written as one. |
| the sweep table | omitted the steps in `running`. |

The draft also never answered `scmd/data/cli.py:2016-2018`, which argues the **opposite** of item 1 —
that a target count "would be the move `[S8b]` refused — choosing the corpus to fit the number."
Item 1 now answers it directly.

---

## What the pass found that the draft did not know

**N1 — the `#check Nat` probe added by `9bcd8b6` is defeated by `b6626e8`'s own fix.** `extra` now
always begins `import Lean` — the dump snippet's own `CoreM` dependency — and the sentinel `Nat` is
in `import Lean`'s closure. So the probe answers *"core is here"* for an environment in which none
of the source resolved. Measured on node1 2026-08-15, both steps re-run **after** `b6626e8`:

- **`leanbridge`** — `status: done`, `rc 0`, **18.49 s**, table of exactly **153,759** rows:
  `Lean` 67,188 + `Init` 47,433 + `Std` 39,138, which is `import Lean`'s closure and nothing else.
  **Zero** `LeanBridge.*` rows, **zero** `Mathlib.*` rows, against 2,205 `.lean` files and 2 oleans.
- **`flttest`** — 539,943 rows including `Mathlib` and `FLT`, **zero** `FLTTest.*`.

So the rule the draft's caveat 2 proposed — *"an environment is probed, not trusted"* — was **not
satisfied by the implementation**. The probe tests the snippet's dependency, not the source's.

**N2 — two defects were conflated, and separating them is what makes a rule writable.** Comparing
`tbl/built` (did `env-names` load the source) against `built/.lean` (did `lake build` finish):

| class | sources |
|---|---|
| **A — never loaded** (`tbl/built ≈ 0`) | `leanbridge` 0/2, `flttest` 0/3, plus `linglib`/`utils` with no table at all |
| **B — barely built** (`built/.lean` low, `tbl/built = 1.00`) | `leanmlir` 0.16, `interop` 0.22, `bet` 0.25, `game` 0.46, `tomathlib` 0.57 |

Class B tables are **correct tables of partial libraries**. Median own-module coverage over the 77
written tables is **0.972**.

**N3 — `flttest` has zero declarations by construction.** Two files, 8 lines total:
`FLTTest/FLTTest.lean` is `import FLTTest.MathlibCompatibility`, and that file is a comment
(*"Check that no FLT declarations conflict with Mathlib"*) plus `import Mathlib` and `import FLT`.
A CI compatibility target. Not a defect to repair — a source that should never have been admitted.

**N4 — admission is per-repo; sources are per-lib.** `config/sources/v4.31-acquired.json` holds
**78 repo** records, each with one `audited_usable` declaration count; the 79 `[[lean.sources]]` are
their **libs** expanded. **14 repos contribute more than one lib**, and every lib inherits its
repo's count — `ImperialCollegeLondon/FLT` reads `audited_usable: 1052` for both `FLT` **and**
`FLTTest`. The freeze dropped 5 "rootless test-tree libs" on an explicitly **structural** criterion
(*"algoleantests stays, it has a module root and so does not meet the rootless criterion"*).
**A structural criterion cannot see emptiness**, which is precisely how a zero-declaration lib
survived into the frozen array.

**N5 — an exclusion list already existed, in prose.** `config/hosts/node1-v3.toml`'s
`Disposals applied (maintainer decisions, 2026-08-12/13)` block. Item 1c formalises it.

**N6 — that block misnames one of its three screened sources.** It cites *"lean4-mlir minus the
certificate tree via its screens entry"*; `generated-subtrees.json`'s `screens` keys are
`CBirkbeck/LeanBridge`, `AlexKontorovich/PrimeNumberTheoremAnd` and **`b-mehta/PrimeCert`**. There is
no lean4-mlir entry — so `leanmlir`'s 0.16 build ratio is explained by **no screen at all**.

**N7 — the frozen 79 was loaded by no test.** `tests/unit/test_common_paths.py` parametrized only
`node1` and `hyperlolipop`, and no test anywhere referenced `node1-v3` or `v4.31-acquired.json`.

**N8 — `GAP-M1-009` was referenced and did not exist** (`reports/gaps/S21.json`, inside
GAP-M1-008's summary: *"which GAP-M1-009's probe reports rather than swallowing"*).

---

## Stress tests

The two that killed a formulation are the reason this document was rewritten rather than patched.

**ST-1 — "the table must cover every BUILT module." REFUTED.** A declaration-free module (an
`import`-only re-export) produces no rows, so only **8 of 77** sources satisfy it. It would have
been a bar no healthy source could meet, and it was one measurement away from `gates.toml`.

**ST-2 — the first draft's own rule, "≥1 emitted example or on the exclusion list." UNSAFE.**
`leanbridge` satisfies it, and the consequence is worse than a miscount. `resolve()` answers `None`
for an off-table token (`scmd/lean/deps.py:753`), so the dependency becomes `unresolved` rather than
an error; `scmd/data/build.py:334` emits the row anyway with `deps = ()`; and
`sufficiency_violations` compares the shard against that **same already-truncated** `deps.jsonl`, so
**`shard.sufficiency_frac` reads 1.0** over rows whose gold premises have no slot. A source emitting
degraded rows is worse than one excluded on the record, and the shard gate is a lagging indicator
that cannot tell it from "every block over `K_MAX`".

**ST-3 — can the refusal be built without a REPL change? YES, and cheaply.** At the end of
`cmd_env_names` the `NameUniverse` is already loaded and the module list is still in scope, so the
predicate is one set intersection over a dict already in memory. That is item 1b.

**ST-4 — does the accounting identity mis-fire on a legitimate zero?** A source emptied by
`drop_degenerate_proofs` must be listed with that reason. Correct behaviour: the identity requires
the zero to be *stated*, not forbidden.

**ST-5 — WR-20: is a bar being fitted to data already seen?** Limb A is **binary** and derived from
the mechanism; limb B is an **identity**. The coverage distribution *was* inspected — which is
exactly why coverage is **reported and gated nowhere**, and why the distribution is printed above
instead of a rung being chosen near it. Item 5's exclusion of `manual`/`tutorial` is a
**content-type** decision, recorded with its date and grounds, independent of any count.

**ST-6 — can the exclusion list become a dumping ground?** Each entry names a reason from a fixed
five-term vocabulary, `|exclusions|` is itself a reported measurement, and a test refuses an entry
naming no configured source.

---

## Item 1 — pre-register the source-accounting rule *(APPROVED and LANDED 2026-08-15, `ee6226d`)*

**Outcome.** Approved by the maintainer on 2026-08-15 and landed the same day as
`[S21.thresholds].source_accounting = true`, before any v3 shard existed. The grounding below is
the case as it was put; it is left as written rather than rewritten in the past tense, because the
argument is what was approved. The identity it installs is live today: `shard.source_count + 12
== 79`, i.e. **67 sources must each emit at least one example**, with the producer at
`scmd/data/cli.py` naming any UNACCOUNTED source in the row's own `source` string.

**Grounding.** `[S21].required_measurements` names `shard.source_count` and
`shard.examples_per_source`; `[S21.thresholds]` bounds **neither** — `source_count` occurs exactly
once in all of `gates.toml`, in that list. `tools/scoreboard.py:178-179` checks *key presence*, and
both status computers RED only on `verdict == "fail"` (`scoreboard.py:169`,
`scmd/report/queries.py:486`). The producer at `scmd/data/cli.py:2012-2018` passes no `ok`, so it
emits `verdict: "pass"` for any integer. **An emitted count of 48 is as green as 79.**

The block's *"what is NOT pinned here, deliberately"* paragraph justifies leaving `shard.n_examples`
**and `epochs_per_day`** free, and does **not** mention `source_count` — so the omission is unargued
*in the pre-registration file*. It is argued in `scmd/data/cli.py:2016-2018`, and item 1 must answer
that rather than ignore it.

The freeze commit `7ee30de` offered `selfcheck` as its evidence: 79/79 module roots pass. That check
is one `Path(s.module_root).is_dir()` (`scmd/lean/cli.py:80-83`), and it is the only per-source
check `selfcheck` makes. Every source that later failed to produce a usable name table passes it,
because its directory exists.

**Proposed row**, pre-registering the *rule* rather than a value — the `lp_ladder` shape:

> Every source in the committed `[[lean.sources]]` array either contributes **≥ 1 emitted example**
> or appears in the **committed exclusion list with a reason**, and
> `shard.source_count + |exclusions|` must equal the configured count.

**Answering `cli.py:2016-2018` directly: this is not a target count.** It bounds no size and cannot
be met by choosing which sources to keep — both branches are green, and a corpus may legitimately
shrink. What it forbids is a source **vanishing silently**. That is the distinction the current gate
cannot make, and it is WR-103's own suggested close.

**The in-phase precedent is `[S19.thresholds].audited_ge_admitted`** — a relational gate between two
counts of one population, with its own `do_not_proceed_if` limb (*"Or the audit admits a repo it did
not measure"*) and a producer that computes the comparison explicitly. Item 1 is the same species one
stage later, not a new gate shape. The auditability half follows `[S19]`'s
`sources.excluded_generated_bytes` doctrine: `|exclusions|` is emitted **report-only** with target
`"—"` and listed in `required_measurements`, so *"the exclusion is auditable rather than a number
that quietly shrank."*

**Cost if rejected:** the freeze ships with the count unbounded and WR-103 stays open into P11.

---

## Item 1b — the loaded-source refusal *(EXECUTED)*

**This is the item that actually catches the defect, and the first draft had no equivalent.** Item 1
acts on the shard, which ST-2 shows is too late and too coarse. The refusal belongs at `env-names`,
where the cause is unambiguous.

`env-names` now refuses a source whose name table carries **zero rows from its own module tree**:

- `own_modules_in_table` (`scmd/lean/cli.py`) reads the loaded `NameUniverse`, public **and**
  private rows — a source whose own rows are all private still *loaded*, and the question is whether
  the environment contained the source at all.
- The refused table is **moved aside** to `<name>.tsv.rejected` rather than deleted or left in
  place. `cmd_resolve_deps` loads the table by path and cannot know it was refused; leaving it is
  GAP-M1-008's *"v3c tables are DISCARDED rather than reused"* one phase earlier. Kept, because it
  is the evidence for the refusal.
- Own-module coverage is **printed and gated nowhere** (ST-5).
- `tools/corpus/sweep_sources.py` now counts an `env-names` step from its **table** instead of
  recording five zeros, so `is_hole` — caveat 15's own definition — fires on it. This catches the
  **resume** case the CLI check cannot: a table written before the check existed keeps whatever
  status it was given, which is how v3d records `leanbridge` and `flttest` as `done`.

**Verified over all 79 configured sources, 2026-08-15:** the predicate fires on exactly
`flttest` and `leanbridge`; the other 75 written tables pass, `linglib` and `utils` having none.
The five class-B partial builds pass, which is the intended behaviour and the reason the bar is zero
rather than a fraction.

---

## Item 1c — the source ledger and the frozen-list guard *(EXECUTED)*

`config/sources/v3-exclusions.json`, shaped like `generated-subtrees.json` (per-entry `_why` carrying
measured figures), in two sections:

- **`disposals`** — pre-freeze, reproducing the header prose so it can be *checked*: the 8 rc2
  repos, the 5 rootless test-tree libs, the 3 subtree screens.
- **`exclusions`** — post-freeze, counted by item 1's identity: `manual`, `tutorial` (item 5),
  `flttest` (N3).

Tests (`tests/unit/test_corpus_screens.py`, `tests/unit/test_common_paths.py`):

- `emitted libs − disposals == configured − {Mathlib, Batteries}`, with the 82 and the 79 asserted.
  Deleting one `[[lean.sources]]` block turns it red naming the lib.
- every deferred repo really carries `status: deferred_toolchain` and an empty `libs`.
- every exclusion names a configured source and a reason from the vocabulary.
- **`leanbridge`, `linglib` and `utils` are asserted ABSENT from the exclusions** — the test that
  goes red if a future session turns a red sweep green by editing config.
- `node1-v3` joins the parametrized host-config test (N7).

---

## Item 2 — WR-102's comment half is discharged *(EXECUTED: recorded, not edited)*

The comment WR-102 refutes no longer exists; `27e5efb` deleted it and its replacement states the
refutation as a measurement. Nothing to correct.

**The probe-message half survives and is real**: the message dumps the whole `extra` list and
prescribes `lake build <Lib>`, presuming the failure was the source's own module. `#check Nat` is a
pass/fail oracle carrying no identity, so naming the culprit needs a per-import bisect or the
recovered header diagnostic — not a wording change. Recorded in GAP-M1-009 rather than patched
around, because N1 shows the probe has a larger problem than its wording.

---

## Item 3 — the ledger *(EXECUTED)*

- **GAP-M1-008 extended** with the 27-of-75 class as *measured* rather than snapshotted, the
  `lake build` 5-of-7 `ROOT STILL MISSING` result, and **N2**'s class A / class B split.
- **GAP-M1-009 filed**, resolving N8's dangling reference: the empty-environment fallback probe
  **and N1**, its measured insufficiency.

**Note against my own work:** `9bcd8b6`'s message states *"14 of 79, filesystem-verifiable without
Lean"* as though it were a property of the cohort. It was a property of the filesystem at one minute
of one morning — 10 at 08:07Z, 8 at 08:20Z. The commit is not rewritten; the ledger is where the
correction belongs, and this document quotes the sweep with a read timestamp for the same reason.

---

## Item 4 — the stale plan row and the missing caveats *(EXECUTED)*

`plan/plan.md`'s P10 cell still opened `**in flight** (2026-08-10)` with S21c as its last milestone,
four days stale, and ended *"**S21d next** … then S21e"* with S21d done and S21e mid-re-run.
`caveats.md` carried nothing about the defects the sweep paid for. Five caveats added (18–22), the
snippet one **written as a recurrence of caveat 15** rather than as new ground.

**Process caveat, and it is the honest one:** this phase needed three code fixes across two sweep
runs — 8.89 h for v3c and 16.30 h for v3d — because `env-names` was never smoke-tested on a single
*non-mathlib* source first. *Rule: run one source of each class end to end before committing the
fleet.*

---

## Item 5 — mathlib-free admissibility *(DECIDED 2026-08-15)*

**Grounding.** WR-102's close-by asks for *"a decision, recorded where `[S21]` can see it, on whether
a mathlib-free library is admissible to corpus_v3 and against which `A` its rows would be scored."*

**The population.** 11 configured sources have no mathlib in their workspace. Re-derived by testing
`<package_root>/.lake/packages/mathlib/.lake/build/lib/lean/Mathlib.olean` over the 79: it is absent
for **13**, of which `mathlib` and `batteries` are the workspace sources whose mathlib *is* the
frozen library — 13 − 2 = **11**, matching WR-102's independently-derived count name for name. They
do now produce name tables (the `import Lean` fix reached them), but their ambient `A` contains no
mathlib, so their rows are scored against a different ambient from every other source's. That is
self-consistent — a source cannot cite what it does not import — and is *not* the failure `[S21]`'s
clause names, which is a row scored against *another source's* `A`.

**DECISION: admit the 9 proof sources, exclude the 2 documentation ones.**

- **Admitted** — `coinductive`, `existentialrules`, `foam`, `heaplang`, `itree`, `lean4lean`,
  `lentil`, `possiblyinfinitetrees`, `regex`: **3,682 theorem/lemma** over **7 distinct checkouts**.
  Program verification, logic and language work that mathlib does not cover. `[S21]` gains one
  sentence recording that a **mathlib-free ambient `A` is intended**, so a later reader finds a
  decision rather than an anomaly.
- **Excluded** — `manual`, `tutorial`: the Verso reference manual and its tutorial, one checkout,
  **233 theorem/lemma in 2,048 declarations**. The ground is **content-type, not count**: a reference
  manual is documentation that happens to be written in Lean, and corpus_v3's targets are proofs.

**Recorded explicitly, because it cuts across this decision:** `flttest` and `leanbridge` **have**
mathlib and still produce nothing. They are excluded (`flttest`) or refused (`leanbridge`) on their
own facts, whichever way this question had gone.

---

## Item 6 — the misnamed screen *(EXECUTED)*

`config/hosts/node1-v3.toml`'s disposal block names lean4-mlir as the third subtree-screened source;
it is `b-mehta/PrimeCert` (N6). Prose corrected there and in the new ledger. **This re-opens
`leanmlir`**: 34 of its 213 `.lean` modules carry an olean, and no screen explains it.

---

## Sequence

| # | item | owner | state |
|---|---|---|---|
| 5 | mathlib-free admissibility | maintainer | **DECIDED 2026-08-15** |
| 1b | the loaded-source refusal | me | **EXECUTED** |
| 1c | source ledger + frozen-list guard | me | **EXECUTED** |
| 2, 3, 4, 6 | records, ledger, caveats, prose | me | **EXECUTED** |
| 1 | `[S21]` source-accounting rule | maintainer approves, I write | **APPROVED + LANDED 2026-08-15** (`ee6226d`, `source_accounting = true`) — before the v3 build, as required |

---

## What this amendment does *not* do

- It does not move a threshold. Every existing `[S21]` bound stands, and `git diff config/gates.toml`
  is empty over the commits carrying this work.
- It does not touch any committed stage report, `SCOREBOARD.md`, or any `[m]` figure. It **does**
  touch `reports/gaps/S21.json` — that is item 3, and the gap ledger is the one place a measured
  defect is supposed to land.
- It does not build corpus_v3 or restart the sweep. *(It also lists "clear the stale sweep lock",
  which is not work anyone owes — see the 2026-08-17 correction above: `flock` self-releases on
  process death and no invocation was ever refused.)*
- It does not decide what happens to `leanbridge`, `linglib` or `utils`. Item 1b makes each a named
  failure; repairing or excluding them is a decision to take on the record.
- It does not resolve **WR-105** (the two `gpu24` measurements that failed on the orphaned user-site
  torch). That is P4/P5's. It is worth noting that the same trap was hit while executing this
  amendment — `~/miniconda/bin/python` has no `pytest`; the project env is `~/miniconda3/envs/scmd`.
- It does not address **WR-88** (corpus_v2 not rebuilding to 192,836) or **WR-98** (no producer for
  the S25 rows). Both are open, both are real, and both belong to another phase's ledger.
