# LeanDLLM — SCMD

**New to this project? Read `HANDOFF.md` first.** This file is the briefing and it is ~100 KB: it is
organised by what each stage paid for, which is what you grep when a stage surprises you, not what
you read to find out which machine to sit at. `HANDOFF.md` is the first hour — read order, the two
hosts, clone and environment setup (executed, not written from memory), the six rules that reject a
commit, and where the data is. **`doc/node1-hardware-ops.md` is the companion for anyone with ssh to
node1** — a BIOS reset there silently detaches `/data` and blocks the NVIDIA module, and that file
carries the rescue.

## What this project is

**Current state — 2026-10-29. Start with `README.md` (orientation, repo map, rules) and `RESULTS.md`
(what has been measured, with sources).** The paragraphs below are kept in the order they were
written and are history from the first `Current state` onward. In one breath: R4 was retired on
2026-08-11 and verified pass@32 is the standard; the corpus is now a certified database built by
scmd-bench and trained through a view (v5e, then v6a/v6b); the v6 generation-1 arms A0/A1 train
since 2026-10-28; and `main` integrates `v6/gen1` since 2026-10-29. Live placement is in
`doc/orchestrator-deck.md`; the experiment register is `plan/EXPERIMENTS.md`.

**SCMD** (Set-Conditioned Masked Diffusion) is a proposed from-scratch, Lean-in/Lean-out masked
diffusion prover. Input: a `TARGET` Lean statement plus `BASE`, a list of premise statements carrying a
**sufficiency guarantee** (a proof of `TARGET` exists using only `BASE` + a frozen ambient theory `A`).
Output: Lean proof source. Training instances are manufactured from mathlib4 by taking a theorem, its
source-level dependencies as `BASE`, and padding with distractors.

Current state (2026-08-03): **Track A's BUILD IS COMPLETE — P0…P6 all have every stage on the
board, nineteen reports, `reports/SCOREBOARD.md` authoritative and read first.** Three stages are
RED and each is RED on purpose, with its red rows named and routed: S7 (a gate measuring a
withdrawn construction), S8b (two rows whose rules `[S8b]` §1b pre-registered) and S9 (one
`xfail(strict)` row, GAP-M3-003, whose pilot tier — the arm R4 gates on — is 1.000000).
**That sentence's successor: both R4 arms RAN (2026-08-07/08) and R4 itself was RETIRED AS
MIS-SPECIFIED by executive decision on 2026-08-11** — the maintainer's reading is that a
single-success pass@1 headline mismeasures a diversity method (SCMD's pass@k saturates more
slowly than the matched AR arm's; `doc/pass256-audit.md` is the POC), verified **pass@32+** is
the evaluation standard, and the priorities are now **(1) the corpus_v3 pilot, (2) the RL/GFN
denoising-policy module, (3) main-150M on corpus_v2**. The verdict campaign was cancelled
mid-flight; the retirement block above `[S17]` in `config/gates.toml` (pre-registration row 16)
is the authority and records equally what is NOT claimed — R4 did not pass, and the only paired
evidence (AR 0.18125 vs SCMD 0.10750 at 200×4, p = 0.0347) reads against SCMD on the gate's own
metric. Read it and `plan/plan.md`'s 2026-08-11 decision section before touching anything
R4-adjacent. (Kept history: R4 needed ~4.8 days of continuous uptime on node1, and the
2026-08-03 crash was the maintainer's own tinkering, not an unexplained fault — stated
2026-08-03.) **2026-08-16: main-150M (priority 3) RAN — 2026-08-12 17:00 → 2026-08-16 12:59:47 UTC,
100 epochs, `s18-main150m` — AND IT IS POINTER-BLIND (GAP-RUNS-016, `reports/gaps/S18.json`).**
`configs/main150m.toml` says `tokenizer = "ms32k"` (§8.1's pairing; the MAIN tier's model is vocab
32,768) but corpus_v2, the only shard it could read, is ms16k-encoded (`geometry.vocab_size 16384`) and
its pointer labels are `16384 + slot`; nothing compared the two, so the run read every pointer label as
an ordinary token for 263,800 steps — the store said `ptr_frac_gold = 0.0` from step 1 and nothing
read it. Found by the pre-registered evaluation campaign's own gold-control (0.30 through the eval
path under `main150m.toml`; ~0.91, the harness's known S16 ceiling, once decoded under the shard's
convention — `configs/main150m-eval-shardvocab.toml`, `tokenizer` the only changed field, ms32k ⊃
ms16k id-for-id). The slot order is reshuffled every epoch, so a vocabulary row for "slot k" is
unlearnable: the 3.96-day spend trained a model that cannot select premises, and its held-out NELBO
is WORSE than the pilot's (0.2572 vs 0.2251 at the terminal checkpoint). **The guard now exists**
(`check_shard_vocab_contract`, before the lease; `main150m.toml` as shipped is refused against
corpus_v2), the S18 emitter exists (`make s18-measure` / `report-S18`; the VRAM row ships RED by
GAP-RUNS-015 and the ptr rows say 0.0), and the reduced, corrected evaluation is queue B
(`plan/queue/2026-08-16-node1-main150m-eval-b.toml`, pre-registered and amended in
`tests/fixtures/main150m_eval_prereg.json`). **The retrain decision is the maintainer's**: MAIN tier at
the shard's vocab (16,384) or an ms32k re-encoding of corpus_v2 — either is another ~4 days on the
card. Do not quote any main-150M pass@k as a scale result. **Two operational facts from the S15 close that cost real time and must not be rediscovered.**
**(1) A verification REPL worker is not a corpus REPL worker, and 16 of them OOM node1.**
`recommend_workers` measures the CORPUS pool at 13.98 GB total for 16, because mathlib's ~5.8 GB of
oleans are mmapped and SHARED (marginal Pss 0.87 GB). A verification worker instead RETAINS every
header environment it elaborates — anonymous memory, shared with nothing — and 16 of them killed a
worker at `anon-rss 8.3 GB` plus user `systemd` units. **8 workers is the figure, and it is also
2x FASTER**: 30.789 checks/s at peak 10 GB against 15.5-23.7/s at peak ~80 GB. Past the memory
cliff, more workers is slower, and the throughput row is what says so.
**(2) The gold-oracle DRAW was code-dependent.** Regenerating `gold_oracle.jsonl` after an
extractor change produced 200 declarations sharing ZERO rows with the committed set — and a control
build at the change's parent reproduced the NEW draw, so the drift was latent, not caused by it. A
moving draw silently voids every test keyed to declaration NAMES (`test_v2_containment_in_v1`
paired nothing). The draw is now an INPUT: `gold-fixtures --names-from <committed fixture>`
re-extracts exactly the committed set. Use it for any future regeneration.

**Six things S16's pre-flight found in one afternoon, each of which would otherwise have been paid
for in GPU-days.** The pattern behind all of them: **run a short REAL run before a long one, and
profile before building the fix a gap prescribes.**

- **A synthetic test source can hide an entire module's data contract.** Every test in
  `test_train_run.py` uses `SyntheticSource`, which builds torch tensors directly and hands the loop
  `int64`. `scmd.data.dataset.collate` stores ids as `int32` — the right size for a 192,836 × 64 × 80
  array — and `F.cross_entropy` has no integer kernel below 64 bits. Embedding lookups accept
  `int32`, so the **forward pass runs and only the loss dies**. The whole M5 suite was green against
  a dtype the real corpus never produces, and it surfaced at step 1 of a 7.6-hour run. `torch_collate`
  now promotes; the rule is that where a module has a synthetic and a real source, one test must
  cross the seam with the real one.
- **`distractors._take` walked the whole 100,853-name premise universe per example** to remove a
  mean of 3.6 banned names — its own docstring said so. 42.68 ms per 16-example micro-batch against
  a 16.87 ms budget, projecting `epochs_per_day` 45.2 against a floor of 54.0: the smoke would have
  landed RED after 22.8 h. GAP-M5-011 prescribed a prefetcher; **profiling instead showed 85% of the
  cost in one line**, and `_EligibleView` (an O(|banned|) sequence `random.sample` consumes
  identically) took it to 2.63 ms — 16.2×, and now *below* that gap's own "is a prefetcher worth
  building" line, so its rule fires the other way.
- **`decls.txt` has 9 duplicate declaration names** over corpus_v2's 192,836 rows, and
  `write_splits` partitions `set(decls)` — so name → row is one-to-many and **`{name: index}` is
  always wrong here**. Each split's `n_train` in `splits.json` is exactly 9 below its row count,
  which is the mechanism confirming itself. `scmd.data.splits.split_indices` scans positionally.
- **R4's hold-out is the THREE-WAY INTERSECTION — 168,807 rows, 12.46%, not the ~5% one split
  suggests.** `[S17]` scores one checkpoint on `file`, `temporal` and `novel_premises`, so a row is
  trainable only if it is train-side in all three. And the corpus shrinking **raises**
  `epochs_per_day` ~14%: 63.57 re-derives to **72.62 against a band ceiling of 73.11**, so the pin
  must move in the same commit as the split or the row goes RED for the corpus getting smaller.
- **A per-step ratio of a rare class is noise.** `ptr_frac_gold` is ~0.6%, so one step carries ~6
  gold pointer tokens among ~38,000 scored positions. Reading `ptr_frac_pred` off a single step row
  gave 0.51× and looked like R9 drifting toward its 0.2 floor; the bucketed series the gate actually
  reads (~82 steps) says **0.774, rising monotonically from 0.596 and plateauing**. Read
  `series_pack`, never a step row, for any rate over a rare class.
- **A defensive `getattr(obj, "attr", None)` guard that SKIPS is indistinguishable from one that
  succeeded.** `EvalHarness._draw` set the protocol's temperature only on a sampler with a `.cfg`;
  `ArSampler` keeps `self.temperature`, default 0.0, so §9's matched AR arm drew *n* identical greedy
  proofs and reported them as *n* samples — the exact failure `EvalProtocol.__post_init__` refuses at
  configuration, through the one door that check does not cover. A sampler the protocol cannot reach
  is now REFUSED rather than drawn from.

**S15 is GREEN and `[S15]`'s fired `do_not_proceed_if` is
RESOLVED (2026-08-03)**: SIX mechanisms are repaired, the gold oracle reads 1.000000
over the regenerated fixture beside `tok.repl_clean_canonical_frac`, `eval.verify_per_s` is
measured against a real 16-worker pool, and WR-58 is CLOSED (standing 59 · 54 closed · 5
open). **P8 may start** — read `plan/P8-gate/`'s four documents first.

**How a corpus is built is settled by `doc/corpus-constitution.md` (version 1, 2026-09-25)** — read it before touching any builder, resolver or shard. Its rule in one line: **every constant a statement or proof uses is a reference (a BASE slot or a local index), never a spelled name; the ambient theory `A` is tactic syntax only, so no constant — not mathlib, not `Init` — is ambient.** It exists because corpus_v5b shipped 22.5% of rows whose gold proof names a constant with no slot (corpus_v2: 3.2%), and it records, per Article, the incident, the compliance test and the refusal reason. **No existing corpus is compliant**; its table says by how much.

**The staged plan lives at `plan/plan.md`** — eleven phases (P0…P9 build, **P10 tunes**), each with
an objective, its order, its dependencies, and four support documents (`objective.md`,
`caveats.md`, `gates.md`, `grounding.md`) so that whoever executes a stage does not rediscover what
an earlier one paid for. **If you are executing a stage, read `plan/plan.md`'s row for your phase,
that phase's four documents, and `SCOREBOARD.md` — then start.** `plan/plan.md` also carries the
authority table: which file wins when a document and a measurement disagree (short version:
`gates.toml` for thresholds, `SCOREBOARD.md` for status, `reports/*.json` for `[m]` figures,
`reports/gaps/*.json` for gap state — never the prose).

The single-document predecessor is kept unmodified at
`~/.claude/plans/read-the-whitepaper-design-warm-micali.md` (19 stages, S0…S18). It is what the
first six editions of `WORK_REVIEW.md` audited against, so rewriting it would invalidate those
findings; where the two disagree, **`plan/` is current** and the divergence is recorded rather than
silently resolved.

**`WORK_REVIEW.md` audits the built work against that plan.** **Eighteenth edition, 2026-09-19 23:20
UTC**, at `e05f9b7` on `corpus/v5-build` — **scoped to P16 / corpus_v5 (S40–S42)** and re-running
none of the seventeenth edition's findings. Standing **133 findings · 88 closed · 45 open** (WR-126/127/129/130 closed 2026-09-20; **WR-131**
MAJOR filed from the first full corpus_v5 build — 328 frozen eval names trainable, 215 absent — with
its repair `build --hold-out-names` unapplied; WR-132 MINOR, near_dup 0.238 with no freeze rule), nothing
BLOCKER. Four new: **WR-126** (S40 measured green on 2026-09-11, never emitted), **WR-127** (the P16
plan cell still says no gate block exists), **WR-128** (MAJOR — `records.jsonl` is an append log with
8,095 superseded lines, two REPL binaries and no provenance marker; `node1-v5.toml` pins the stock
binary while v6 ran the skeleton; the 13 record-only modules are the 217–261 KB flagships including
`S_FLT_fermatLastTheorem`), **WR-129** (MAJOR — four eval entry points pass no `sources`, so no FLT
gold control can run). Everything the S42 commit counts re-derives to the unit from the artifact,
the skeleton equivalence re-tallies 39/2/0, spans reproduce the original sources 4,979/4,979, and
the `.ilean` census is exact. **The seventeenth edition's paragraph follows.** **Seventeenth edition, 2026-08-22 11:05
UTC**, at `3ac2bd3` — the 45 commits since the sixteenth edition's audit point: the **corpus_v3
FREEZE** (257,349 examples at ×1.3345, all 13 required rows pass), the S27/S29/S18 emission batch,
the S26 signature instruments, the **WL-channel campaign** pre-registered as `[S30]`/`[S31]`, and the
merge that reunited the laptop's S9b/S17/G.7 lineage with node1's. Standing: **125 findings · 83
closed · 42 open · 0 in flight**, and **nothing is filed BLOCKER**. **Four close** — WR-86
(`references/train/` arrived with the merge), WR-91 (`s18-gate --stage S22` binds `[S22]`'s four
keys), WR-98 (`v2_array_identity` now has 10 commits and a committed emitter) and **WR-115** (S27 is
a committed green row, emitted BEFORE the S29 report). **Five are new, and two are older findings'
own predictions coming true.** **WR-121** (MAJOR): `[S31]`, pre-registered to authorise three
100-epoch arms, declares 30 `required_measurements` of which **six have no producer** — and the six
are exactly the families its own clause calls THE decision rule (`eval.pointer_mrr_delta_*`) and THE
adoption headline (`eval.pass32_ambient_complement_*`); both strings occur **0 times under `scmd/`**,
and the generic guard WR-79's *Close by* asked for exists **by name**
(`test_every_gate_with_required_measurements_is_satisfiable`) while asserting only that keys contain
a dot. **WR-122** (MAJOR): corpus_v3's `shard.n_examples` says *"Dropped 21489"* and itemises
**19,452**; the missing **2,037** is exactly `n_sorry_bearing` 597 + `n_unbuilt_module` 1,351 +
`n_cross_source_loser` 89, and **597 `sorry`-bearing blocks were screened out of the frozen corpus
with the number appearing 0 times in the committed report** beside a zero-tolerance
`emitted_sorry_count = 0` the screen is what satisfies — WR-48 recurring, and the guard written *for*
WR-48 passes because it hand-writes `n_dropped` in a synthetic fixture. **WR-123** (MAJOR): a
committed run-stage report records **nothing** about whether the RUN it scores came from a clean
tree; `[S27]` — green, and the entry ticket four stanzas cite — scores two runs that both read
`git_dirty = 1`, and `git_diff_sha` has zero callers. **WR-125** (MAJOR, found by the freshness
pass): `[S30].do_not_proceed_if` said the `[S28]` launch *"DOES NOT START until the HANDOFF.md
hardware prescription … is on record"*; `s28-pilot40m-repro` started **10:29:05Z** from `43a53b2`
under that clause with no Memtest86+ pass, and the *"or its DATED WAIVER"* limb plus the emitter
branch that makes a waiver pass were committed at **10:32:43Z** — 3m38s later. The maintainer's
decision is quoted, dated and priced (pre-registration row 30); what moved after the fact is the
rule, and row 30's *"waiver predates the S28 launch"* is true only of the `$data_root` record file.
**WR-124** (MINOR, closed in the same edition) repaired the review itself: 7 of 42 open findings'
`Verify` blocks were wrapped in `ssh node1`, which fails **from** node1. **What came through clean is
the larger part**: **zero threshold VALUE moved in 45 commits** and the one *removal* —
`cross_library_dup_count_max`, the first this project has deleted — carries 40 lines of disclosure,
moved before any corpus_v3 count existed, and replaces an unsatisfiable bound with `near_dup_frac`'s
0.005 taken rather than fitted; **the corpus grew where it was supposed to** (mathlib 192,853 against
corpus_v2's 192,836, so all 64,496 of the growth is the 66 new libraries, and GAP-M2-018's
two-source regression is repaired rather than diluted); `n_examples` **re-derives from the artifact's
bytes**; and the merge's integrity claims all verify, with `MIN_KEYS`/`NO_PDF` **recomputed** from the
merged tree rather than taken from either side. **The sixteenth edition's paragraph follows, kept
because its reasoning still reads.** **Sixteenth edition, 2026-08-18 10:48
UTC**, at `bf555dd` — the 43 commits since the fifteenth edition's audit point (the reconciliation
merge, S21's corpus_v3 repairs, S18's pointer-blind finding, the S27 rung, S28's deferral, S29's live
main run) plus the uncommitted tree. Standing: **117 findings · 78 closed · 39 open · 0 in flight**
as reconciled at `973d93c` on 2026-08-19 (the edition as authored at `bf555dd` read 74 · 42 · 1), and
**nothing is filed BLOCKER**. **WR-102 CLOSES** by `27e5efb` — three days *before* it was
published, on a lineage the fifteenth edition's checkout did not carry. **Four new findings, and two
bind on the live spend.** **WR-114 is CLOSED within four hours** (`79b356d` + `e4c8b90`) and is recorded because
its mechanism recurs: `ae8a29c` had written the bold span *"[S27] EMITTED GREEN"*
into `plan/plan.md`, turning `test_plan_tree.py::test_no_phase_keyed_row_calls_a_stage_done_that_the_scoreboard_does_not_carry`
— committed one commit earlier — RED, because `SCOREBOARD.md` has no S27 row; its `Tests:` trailer
cites a real 97-passed session that ran **70 seconds before the span existed**, `bf555dd` shipped on
top undisclosed, HEAD was red on three guards (the other two are `test_gap_ledgers`) for that whole
window, and **`s29-main150m` — still running — records that HEAD with `git_dirty = 0`**. The durable half is
unaddressed: nothing checks that a `Tests:` trailer's cited session postdates the diff it ships. **WR-115** (MAJOR):
`[S29].do_not_proceed_if` — the stanza authorising the ~3.9-day spend after DEFERRING its
reproduction control — rests on *"[S27] emitted GREEN on all 26 rows"*, and that green exists in no
committed report and no `SCOREBOARD.md` row, so `tools/scoreboard.py`'s own INCOMPLETE refusal never
ran against it; the 26 rows do all read `pass` in `$data_root`, so the number is right and only the
word is unearned. **WR-116** (MINOR): every library count `CLAUDE.md` states is stale (260/254,
`43 of 45` since `737ce03`, 256, "six in 248") against 340/329/11 — while every count a *test* reads
was updated correctly by the same pass, which makes the missing guard the defect. **WR-117** (MINOR): `source_accounting` was committed while
`config/sources/v3-exclusions.json`, which sets its strictness, was not — **CLOSED** by `cdca732`, which
committed all 12 entries; the only existing v3 shard is the two-source pre-freeze pilot, which the
identity cannot judge. **What came through clean is the larger part**: **zero numeric threshold moved in 43 commits**
(established by parsing the TOML at both ends — 97 keys added, 0 removed, 2 changed and both
additive, the one stop-clause edit a *new refusal*); the WR-79/WR-91/WR-98 "declared row with no
producer" shape **does not reproduce** on `[S27]`/`[S28]`/`[S29]` (the keys are f-string families, and
a literal grep is wrong about all of them); and **the GAP-RUNS-016 correction works** — `s29-main150m`
reads `ptr_frac_gold` mean **0.005481** over 62,215 steps against s18's **0.0 over all 263,800**, with
all three live gated rows inside bands pre-registered before the run began and both derived pins
re-deriving exactly. **The fifteenth edition's paragraph follows, kept because its reasoning still
reads.** **Fifteenth edition, 2026-08-14 08:20
UTC**, at `bc1f02a` — a trust pass over the fourteenth edition plus the first audit of `9bcd8b6`,
which landed three minutes before that edition and outside its range. Standing: **107 findings · 71
closed · 36 open · 0 in flight** as authored — **113 · 71 · 42 after the 2026-08-16 reconciliation** merged
the laptop's independent 2026-08-11 audit as edition 13b (WR-108…WR-113, all open; see below) — and
**nothing is filed BLOCKER**. **WR-100 CLOSES on both limbs** —
`bc1f02a` corrected GAP-M2-016's 3,551 to **3,511** in place with the correction disclosed in the
entry, and restated all four surviving `37.2%` loci against the measured 0.295–0.364 range (the
derived *"20,477 of 32,599"* removed rather than reworded). All thirty open findings re-verified; 29
reproduce. **Seven new, and five come from two records this project had never audited — the corpus_v3
sweep's `sweep.json` and node1's systemd journal.** Three bind on the priority-1 corpus: **WR-101**
(`9bcd8b6`'s *"cohort 14 of 79, filesystem-verifiable without Lean"* is a snapshot of mutable
filesystem state — 10 at 08:07, **8** at 08:20 — and the class it names is **27 of 75** swept sources,
of which the filesystem half sees 10; the `lake build` its error prescribes was tried on 7 and left
**5** roots still missing), **WR-102** (for **11** of the 17 empty-environment sources the workspace
has **no mathlib at all**, so what failed to resolve is `Mathlib`, refuting `scmd/lean/cli.py:652`'s
*"every acquired source builds against mathlib at our pin"*), **WR-103** (the 79-source freeze was
verified by `Path(module_root).is_dir()`, and `[S21]` pins no relation between that 79 and
`shard.source_count`, so a v3 corpus built from the 48 sources that currently work goes green). And
**WR-105**: the two `gpu24` commands WR-64/WR-65 call *"one command from discharged"* **were run on
2026-08-12 06:08/06:10 UTC and both failed**, on `~/miniconda/bin/python`, whose torch resolves from
the orphaned `~/.local/lib/python3.13` user-site tree this file warns about — recorded nowhere in the
repo. `scoreboard.py verify` EXIT=0, warnings unchanged; `gates.toml` diff empty over the commit.
**The fourteenth edition's paragraph follows, kept because its reasoning still reads.** **Fourteenth
edition, 2026-08-14**, at
`9bcd8b6` — the first to audit the S18 launch, the S24 gate campaign, the 2026-08-13 Track B
closures and the five S21e round-3 integrations. Standing: **100 findings · 70 closed · 30 open ·
0 in flight**, and **NOTHING IS FILED BLOCKER**: WR-79 is re-scoped **BLOCKER → MAJOR**, because the
six `gate.*` rows now have producers (`scmd/eval/verdict.py:52-54` plus the `s17-*`/`r4-decide` CLI)
and the obligation to measure them is void under the 2026-08-11 retirement, whose own block says
nothing is owed. Three of the six findings the session assessed closeable did close (WR-83 on the
maintainer's recorded risk-acceptance, WR-84, WR-70); WR-85 narrowed, WR-86 and WR-87 reproduce
verbatim. **Thirteen new findings, most of them against the week this file describes** — read
`WORK_REVIEW.md` for all of them, but four bind on work in flight: **WR-88** (corpus_v2 does not
rebuild to 192,836 — the control at the span refactor's *parent* already emits 192,846, which
refutes GAP-M2-015's attribution by the row it cites), **WR-91** (`[S22]`, priority 1, declares
`eval.pass1_file`/`eval.pass32_file` with **zero** producers — WR-79's durable half, recurred),
**WR-92** (corpus_v3's content screens were fitted over the 57 acquired checkouts, delete rows from
a gated count, and appear 0 times in `gates.toml` — filed three commits after the same round refused
a gate row on WR-20 grounds), and **WR-98** (`git log --all -S'v2_array_identity'` returns exactly
one commit, the ledger's: no committed code emits the ten S25 rows, including the failing one that
buys the `measure` tier its green). One figure did not re-derive: GAP-M2-016's 3,551 reads **3,511**
under two independent lexers, while its `table_N_rowN_kN_margin = 1,425` is exact and
lexer-invariant. `scoreboard.py verify` EXIT=0; zero numeric thresholds moved in 630 lines of
`gates.toml` diff. **Edition 13b's paragraph follows — the laptop's independent 2026-08-11 audit of the same range,
which this edition did not see; its six findings are additive and now numbered WR-108…WR-113.** **Edition 13b — the 2026-08-11 12:30 UTC audit, published as "fourteenth" at `df22847` from the
laptop and RENUMBERED 13b at the 2026-08-16 reconciliation**, because node1's lineage — which had not
fetched it — published its own fourteenth edition on 2026-08-14 and that lineage's WR numbering is
canonical (its six findings, filed as WR-88…WR-93, are now **WR-108…WR-113**; the three gap ids it
names were renumbered the same way). At `3616c91` — the 34 commits since the thirteenth edition: the six `gate.*` producers,
**R4's retirement**, P10's S19/S20/S21c, the P11/P12 blocks, and **S23 green**. Standing:
**93 findings · 70 closed · 23 open · 0 in flight**, and **THE BLOCKER IS CLOSED** — WR-79 is
discharged on both halves (producers at `de5ec9e`/`068f46b`, each of the six keys now 5–9 hits under
`scmd/` where there were 0; and `916399a` retires the gate, so nothing is owed). **WR-83 closes**
against the dated skip-decision beside `[S18.thresholds]` — risk accepted, the diagnosis still
unrun and the hardware risk unchanged — and **WR-84 closes** on both halves; **WR-85 narrows** to
`doc/heldout-curves.md:44` alone. **Pass 5 is clean to a degree worth stating: `git diff
ff4008b..HEAD -- config/gates.toml` removes or changes ZERO threshold lines in 34 commits** — the
diff is purely additive, and the retirement is recorded to the file's own standard (what is NOT
claimed, plus the falsifiability answer, in pre-registration row 16). **Six new findings, five of
them one shape: a decision that moved the project and did not move the documents that carry it.**
**WR-108** (filed as WR-88) (MAJOR): the retirement did not reach `doc/techreport/` — the LaTeX and the shipped
2026-08-10 PDF (Dropbox copy included) still present R4 as the live kill gate, and **F-20, the
report's own rank-1 recommendation, still says the six `gate.*` rows are computed nowhere, against
a paragraph eleven lines earlier in the same document** that says they gained a producer; nothing
records the report as owed. **WR-109** (filed as WR-89) (MAJOR): `plan/P9-main/`'s objective, caveats and gates still
gate the 3.96-day main run on the REPLACED "P8 passed — no exceptions" limb while `plan/plan.md`'s
P9 row was updated in the same commit — and `gates.md`'s "verbatim" quote was already stale by one
re-pin (6.2-day vs a committed 4.52-day). **WR-110** (filed as WR-90) (MINOR): `plan/P12-rl/objective.md` reads
"State: not started" against a green S23 and WR-77's guard is blind to it, because the stage id and
`**State:**` fall on different lines after a wrap. **WR-111** (filed as WR-91) (MINOR): `[S21]`'s whole yield rule —
`yield_ladder`, `yield_refuse_below`, `shard.yield_vs_v2` and pre-registration row 17 (row 22 once
committed — node1's lineage took 17–19) — is in **no commit on any branch**, so a rule described as
pre-registered is anchored to an mtime; narrowed three ways, and the row is unusually candid about
its own evidence. **WR-112** (filed as WR-92) (MINOR): M9's contract
says "nothing imports M9" and M7 imports it at two sites, one of which produces S23's own gated row.
**WR-113** (filed as WR-93) (MINOR): `6a19946`'s trailer claims "unit green through this branch's commits" against two
live `test_gap_ledgers` failures; the six commits after it each disclosed the red and it did not.
**What came through clean**: S23's session record matches its trailer to the digit (in the second
checkout `~/LeanDLLM-s23`), M9 never imports `scmd.lean` under an AST check that reads function
bodies, the DDPD fixed-planner quote reproduces from the archived PDF, and the working thread filed
**three gap entries against itself** — GAP-M1-011, GAP-M2-018 and **GAP-M2-019, the corpus not being
reproducible across Python versions** (filed as GAP-M1-008/M2-015/M2-016 in the laptop's uncommitted `S21.json` and renumbered at the reconciliation, node1's lineage having taken those ids), the most consequential thing in these 34 commits and found by
the project rather than by the audit. **The thirteenth edition's paragraph follows, kept because its reasoning still
reads.** **Thirteenth edition, 2026-08-09
21:45 UTC**, at `ff4008b` — a trust pass over the twelfth edition (found complete but **unpublished**
in the working tree and committed byte-identical at `0daa5c9` before anything else) plus the five
commits after its audit point. Standing: **87 findings · 67 closed · 20 open · 0 in flight**, and
**the BLOCKER stands**: WR-79 reproduces with live corroboration — node1's three `r4_pass1_*`
comparison rows still read `verdict='undecided'` a full day after both arms' terminal checkpoints,
and none of the five commits implements any `gate.*` row (`aa8c0b1`'s queue feeds
`pass1_r10_reachability_report_only`, not the six). All fifteen open findings re-verified; every one
reproduces; WR-48 narrowed to the node1 record refresh alone. **Five new findings.** **WR-83**
(MAJOR): `CLAUDE.md`'s own **DIAGNOSE FIRST** list (Memtest86+, DRAM to 5200/4800, PSU check) was
executed **nowhere** and no decision to skip it is recorded — no reboot since 2026-08-07 10:49 UTC,
DRAM still at 5600 MT/s, no check record — while the AR arm's 34.6 h and two further days of GPU
campaigns ran on the undiagnosed box, and the 3.96-day main run is next. **WR-84** (MINOR):
`2249df9` corrected "three" stale AR-arm claims and there were five — `00-roadmap.tex:81` and
`08-gaps.tex:55` still say it is running, in the shipped PDF — and the held-out-best p = 0.0002,
the statistic most decisive against SCMD, appears nowhere in the LaTeX. **WR-85** (MINOR): one
`\meas{}` figure fails re-derivation (AR held-out epoch 1, 0.321241 vs the fixture's 0.321236013,
inherited from `doc/heldout-curves.md:44` since `836b1f0`) — the sole mismatch among every figure
the audit recomputed. **WR-86** (MINOR): committed `HANDOFF.md` lists `references/train/` in its
four-KB table — a directory that exists only on the unmerged `kb/training-review` branch. **WR-87**
(MINOR): this file's own Known-gaps section contradicts the ledgers on three ids (GAP-M4-001
`closed-at-S15`, GAP-M3-001 `closed-at-S9`, GAP-F2-001 `closed-at-S6` — the ledger wins). **What
came through clean**: all five commit trailers match `reports/_raw/` sessions, every McNemar,
strata, held-out and wall-clock figure in the techreport correction re-derives from fixture and
store, the two-commit stamp design is sound, and zero thresholds moved. **The twelfth edition's
paragraph follows, kept because its reasoning still reads.** **Twelfth edition, 2026-08-09 21:10
UTC** (a local-time stamp — see `0daa5c9`), at `b38bf58` — the first to audit the S17 campaign: the
matched-AR arm, the pass@1 audit, the
held-out curves and the sampler screen. Standing: **82 findings · 67 closed · 15 open · 0 in
flight**, and **one is filed BLOCKER, the first since WR-03**. **WR-79**: `[S17]`'s six
`required_measurements` — `gate.deps_removed_ratio`, `gate.mcnemar_p`, `gate.pass1_gap_pp`,
`gate.novel_premises_gap_pp`, `gate.shuffle_identical_frac`, `gate.opaque_rel_drop` — have **no
implementation**, and the absence is held only by prose (`plan/TO-PLAN.md` §7, `plan/plan.md`'s P8
cell, `doc/review-2026-08-08.md` §0). It is in no `reports/gaps/*.json` entry, under no
`xfail(strict)`, and behind no S17 analogue of `test_every_required_measurement_key_can_be_emitted` —
while `test_every_stop_condition_names_a_live_instrument` **passes**, because `[S17]`'s clause names
five real threshold keys whose measurements nothing computes. That is WR-38 displaced one layer, not
closed. **WR-80** (MAJOR): `CLAUDE.md`, `HANDOFF.md` and `plan/plan.md`'s P8 cell record the SCMD
arm's 0.10375 and the ambient floor and **none of them records that the AR arm finished and won** —
0.18125 against 0.10750, +7.375 pp, McNemar p = 0.0347, widening to **p = 0.0002** at AR's held-out
best; the cell still says the AR arm "is running". **WR-81** (MINOR): `eval_metric` still has 0 rows
and the in-loop half is tracked nowhere though its blocker is gone. **WR-82** (MINOR): GAP-RUNS-011's
headline rests on a minimum GAP-RUNS-012 says the data does not support. **What came through clean is
most of it**: zero thresholds moved in 71 commits, every McNemar and stratification statistic
re-derives exactly, the sampler campaign's "no `gates.toml` diff" constraint holds mechanically, no
`[m]` figure in `whitepaper.md` was edited, and the post-hoc floor amendment is disclosed to a
standard this audit could not improve on. **The eleventh edition's paragraph follows, kept because
its reasoning still reads.** **Eleventh edition, 2026-08-07 12:55
UTC**, at `790e2fa` — the first to audit S16's emission and the S17 incident. Standing:
**78 findings · 67 closed · 11 open · 0 in flight.** Nothing is filed BLOCKER. **Five closed on the
night of 2026-08-07** (`71c33a2`, `0284606`) — WR-72, WR-73, WR-74, WR-77, WR-78 — plus WR-70's
ledger half and WR-71's own stated cheap alternative. The paragraph below is the edition as
published; read the table in `WORK_REVIEW.md` for what has moved since. **Two open findings are
about R4's own machinery and both are live right now**, because the SCMD pilot arm finished its 100th
epoch at 12:16Z on 2026-08-07 and the matched-AR arm started at 12:37Z. **WR-71**: the guard that
makes R4's comparison a pre-registration cannot fire — `declare_comparison`/`decide_comparison` both
condition on `run.finished_at is not None`, only `ExecStopPost=finalize` writes it, **no scmd systemd
unit exists on node1**, so every run reads `finished_at = NULL`; the three `r4_pass1_*` rules are
genuinely pre-registered (10 s before the run row existed) but by timestamp, not by mechanism, and the
gate arm ran `is_gate = 0` so `--gate`'s three refusals never applied. **WR-70**: the two decisions
`plan/P8-gate/objective.md` keys to S16 — the BM25 `k1`/`b` re-decision against verified pass@1 and
`qu2021rocketqa`'s per-`k1` false-negative sampling — did not land, and the escape clause written for
exactly that case (*"the decision escalates to S17's full campaign — and the report says so"*) is
unexercised; `bm25`, `k1`, `retrieval` and `rocketqa` occur **zero** times in the committed S16
report. Six records lag their own work: **WR-72** (the fourth `epochs_per_day` re-pin left every
calendar at 1.57 days/arm and 3.15 days/pair, `[S16].do_not_proceed_if` included — the completed arm
measures **33.76 h = 1.41 days**, pair **2.81 days**), **WR-73** (no row 14 in the PRE-REGISTRATION
CHANGES table, one day after WR-68 added rows 11–13), **WR-74** (`reports/gaps/S17.json` is read by
no test), **WR-75** (the report boilerplate's unconditional dirty-tree claim, against an AR arm
recorded `git_dirty = 1`), **WR-76** (the stop clause's loss limb has no measurement row), **WR-77**
(both P8 documents read "not started"). **WR-78** is filed only because the control is missing: R4's
arms ran from different commits and nothing compares code — verified harmless here,
`git diff --name-only f7f6a87..5bf9b72` touches no file under `scmd/`, `configs/` or `config/`.
**What came through clean** is most of the work: S16 landed RED on one row and **kept the gated row's
definition, bound and verdict** rather than redefining a gate it had watched fail, adding a
report-only companion for the clause's own quantity; GAP-RUNS-004 was `xfail(strict)` so closing it
turned the suite red and forced the split; and the S17 incident record's `[m]` figures reproduce from
node1's store to the digit. **The tenth edition's paragraph follows, kept because its reasoning still
reads.** **Tenth edition, 2026-08-04 15:30
UTC**, at `631452d` — the first to audit the adopted stack, **acted on the same day**. Standing then:
**69 findings · 62 closed · 7 open · 0 in flight.** `[S15]`'s clause is resolved. The adopted
stack's arithmetic all re-derives and the two-commit discipline held; what the edition found is that
**three of the six `impl_*` rows `786dba1` pre-registered are read by nothing and two of them were
never measured** — `impl_must_pass_s9_invariance` (WR-64: the committed invariance rows are
byte-identical to the pre-flip report, on a row whose 4.93e-7 headroom is smaller than the measured
1.276e-6 flex-vs-dense difference) and `impl_must_pass_s11_resume` (WR-65: `resume_bitwise`'s loop
script calls `build(tier)` on the CPU and `s11-gate` has no perf flag). WR-63 is the same shape a
third time: `make s9-measure` passes neither flag, so the documented re-derivation of the four
re-pinned rows returns 341.9 ms against a committed 226.1, and their `[m]` source strings never name
the configuration. WR-66: `[S16]`'s *"the commit that runs them is the commit that tightens this
row"* fired — micro-16 measured 10.485 GB — and the row, the ledger state and two plan documents did
not move. WR-67 (the re-pin reached `gates.toml` and this file and stopped) and WR-68 are **CLOSED** by the
propagation pass of 2026-08-04: §5.4 gains a third table, eight plan documents follow, both
`do_not_proceed_if` strings and `[S17]`'s seed-pair cost are re-priced, and the PRE-REGISTRATION
CHANGES table gains rows 11–13. WR-69 opened as the durable half — nothing checks plan prose against
`gates.toml` thresholds. WR-55 closed; WR-51 narrowed. **The ninth edition's paragraph follows, kept because its reasoning
still reads.** **Ninth edition, 2026-08-03 07:20
UTC** — the first to audit the S9/S11/S12/S15 emissions, at `d273b3d`. Standing:
**59 findings · 49 closed · 10 open · 0 in flight.** Nothing is filed BLOCKER, but **`[S15]`'s
`do_not_proceed_if` has fired** and P8 is stopped on it. All seventeen committed reports re-derive
(`EXIT=0`, one expected warning — the S7b stale gate), and **no threshold moved at all** in the 11
commits since the eighth edition, under a fired stop clause: `git diff eee5a03..HEAD --
config/gates.toml` is empty.

**WR-58 is CLOSED (2026-08-03) — the three mechanisms are repaired, both rows re-measured together at 1.000000, and the identity is enforced in `scoreboard.py verify`. The paragraph below is its history, kept because the mechanism story still teaches — and it was never a criticism of S15.** S15
measured its own stop clause honestly and stopped. What no document connects is that its three
failing targets are **GAP-M4-001's three named residuals, one for one** — `IsNonarchimedean.apply_sum_le`
(the tactic keyword `induction` suffix-matching the dep `Finset.induction`),
`CategoryTheory.PreGaloisCategory.exists_lift_of_mono` (`CategoryTheory.Sigma.desc`, a resolved full
name that will not parse back inside its own namespace) and
`Profinite.NobelingProof.GoodProducts.linearIndependentAux` (stage-1 conservatism citing
`Profinite.NobelingProof.e`). They are rows of the **same 200-target fixture** S3's oracle scores
1.000 on, and `eval.gold_oracle_pass1 = 0.985` is the identical 197/200 that S7b measured as
`tok.repl_clean_canonical_frac` and the S5 report committed as a **report-only `pass`**. So P8 is
blocked on an M4/M1 pass whose fix `references/SOLUTIONS.md` already surveyed — the offsets-emitting
pass behind `term_spans`; `ident_atoms` is at `scmd/lean/deps.py:581` — **not on an unknown and not
on the corpus**. Two claims in GAP-M7-001's prose are refuted by files already in the repo: the
populations are identical, and failure 3 is the harness artifact GAP-M4-001 diagnosed rather than a
corpus defect.

**Unblocking pass, 2026-08-03 — read this before the ninth edition's list below.** WR-53, WR-54 and
WR-59 are **CLOSED** and standing is **59 findings · 52 closed · 7 open**. `[S16]` and `[S18]` are
re-pinned against P4 in `[S9]`'s DEVIATION shape (**42.0 ± 15% / 24.141**, **16.2 ± 10% / 14.863**),
with six `_p4` companion rows in `schemas.py` so no `[m]` figure moved. **The collision to
internalise: "2.39 days / 41.9 epochs/day" was main-150M's at `Lp = 32` and is pilot-40M's at 80** —
main is **6.19 days / 16.2**, measured at micro-batch **8** because 16 OOMs, so
`configs/main150m.toml` needs 8 × 8. **WR-58 is narrowed and its own mechanism reading is corrected
on two of three**: S15's three failing gold proofs are three *different* mechanisms in two modules —
a tactic keyword M4 already has the token set for (1 of 602 occurrences), a **misresolution** caused
by resolving against an `import Mathlib` dump while verifying in the file's closure, and a `TermInfo`
range covering one character *inside* an identifier (**not** stage-1 conservatism). The
offsets-emitting pass closes only the first, so `references/SOLUTIONS.md`'s row is corrected. Two new
KB notes — `syntax-and-parsing` and `library-structure`, both previously listed as named gaps — and
two new probes, 49 green live. S8b's two REDs now carry pre-registered rules (`[S8b]` §1b: the
`k_freq` closed form, and `sibling_scope_ladder`) plus a §7.1 amendment naming the tier's two
incompatible definitions. **Nothing was widened and no `[m]` was altered; the two gap ledgers are
untouched because their reports are coupled to them by test and re-emitting needs a REPL host.**

**Six more stand from the ninth edition.** **WR-53** was the one to move before S16 —
`[S16].epochs_per_day = 111.8 ± 15%` gating the 20-epoch smoke run against P4's measured **41.9**;
it is now closed. Its context, kept because the reasoning still reads:
`plan/P8-gate/{gates,objective,caveats}.md` ordered that re-pin three times before P4 ran; §5.4's
stale *main* row reads "2.39 days / 41.9 epochs/day", which are now the **pilot's** numbers. Then:
S10 and S13 still have no `SCOREBOARD.md` row (**WR-57**); the `dev` column counts DEVIATION *lines*
so `[S9]` reads 2 for one block (**WR-59**); `pilot_peak_vram_gb_max = 24.141` is called "a bound
the card cannot reach" when node1's card is 25.281 GB under the row's own unit (**WR-54**); a P4
entry criterion in two plan documents was never executed (**WR-55** — the audit ran the half that
could bite: `corpus_v2` has **0 `<unk>` in 21,240,825 tokens**); WR-46's guard reads one measurement
artifact (**WR-56**); and WR-48, WR-50, WR-51 are unchanged.

**What came through clean.** S9's structural claim is intact with four orders of margin
(`perm_rel_err_fp64` 2.48e-14 against 1e-12), `k_axis_params = 0`, `ar_arm_params_match = True`, and
its one RED row is `xfail(strict=True)` with its gap id. S11 and S12 are green from node1 with
`gpu24` executed — bitwise resume across a process, MFU 0.366032 from a real step. And the bar was
not moved when moving it would have unblocked the project.

**One warning aimed at P4 was checked first and does not land.** The Tier G note says the encoder
*"must not be built as a 5,248-token sequence with a boolean mask … check this before model size if
the re-pinned ms/step comes back large"*, and it did come back large. But `scmd/model/encoder.py`
is already the `(B·K, Lp)` reshape the note recommends, and the mask that remains is a broadcast
key-padding mask, not the itemized document mask `dong2024flexattention`'s 5.49–8.00× is scoped to.
Measured at SCMD's real cross-attention shape: **1.42× on the operator in bf16, 1.00× on peak
memory**. The 341.9 ms and 21.95 GB are properties of the geometry.

**The audit's own contribution is the section "Two reds, one decision surface", and P4's entry
should read it before choosing.** `k_freq_maxdev` has a **closed form** — `E[maxdev] =
P(|gold| > 8)/4` — which predicts corpus_v2's measured 0.012705 to within 0.000092 and its 3,006
raises to 0.7%; the current 0.0041 would need `P(|gold|>8) < 0.0164` against a measured 0.050452, so
it was never satisfiable and S8's pass was the pre-join tail, not the gate working. And the sibling
shortfall is **coupled to S7c**: `sibling` has near-gold slot resolvability (0.9974 witness / 0.9778
type, because a same-file premise is in the target's import closure by construction), so
redistributing its shortfall to `retrieval_hard` costs another **6.39×** in per-example usability —
which makes widening `sibling` to the *import neighbourhood* the one repair that helps both tracks.
`references/notes/karpukhin2020dpr.md` maps the tier to DPR's *gold-of-other-queries*, which is
unbounded in K; `whitepaper.md:810` defines it as *same file / same namespace*, which is O(1) in K.
**A mixture specified as a fraction of K is only satisfiable by pools that scale with K** — that is
GAP-M2-012's root, and it is a §7.1 specification question, not a fact about mathlib.

**S14's headline re-derived independently in that audit** (638 triples, 0 mismatches; all six
decoding orders exact including τ-b).
The fifth edition shipped in `737ce03` still marking WR-27/28 `IN FLIGHT` after its own parent had
closed them, which is why a re-audit precedes any stage claim.

**WR-37 is CLOSED in full, and the window it held open was used rather than lost.** `[S7b]` and
`[S7b.thresholds]` landed in `13fc7ce`, before `hypo-bank` reported anything on node1 —
`hyp_standalone_frac_min`/`hyp_joint_frac_min` at 0.99, `hyp_unparseable_max = 0`, two report-only
keys, and a `do_not_proceed_if` gating the DEFEQ failure a parse-only check cannot see. All five
then PASSED at `8890d99`, and the block's own comment has been corrected in the direction WR-37
pointed: 0.99 was committed at `4d3c289` and `scmd/lean/hypo.py` first appears at `ff65c29` —
**the bar predates the instrument**, and the probe corroborated a committed number rather than
motivating it. **The paraphrase half is pre-registered too** (`wr/gates-reconciliation`, merged
2026-08-01): `paraphrase_equiv_proved_frac = 1.0`, `paraphrase_planted_negative_rejected`,
per-operator yield and per-example report-only, `mixture_endpoint = [0.10, 0.25, 0.65]`,
`name_collision_max = 0` — then extended the same day with the design review's clauses
(`paraphrase_label_valid_frac = 1.0` gated over emitted examples; pre-repair rate,
citation-weighted certificate coverage bounding `p`, closing-tactic split and emitted operator
mix report-only; the 2,253-certified / 5,814-candidate supply basis and the randomiser's
unit-test legality rules in the comments) — all committed while `paraphrase.py` still does not
exist, which is pre-registration in the full sense WR-11 established. **WR-38 is CLOSED** by the cheaper honest
option — `test_every_stop_condition_names_a_live_instrument`, so a `do_not_proceed_if` clause
naming no live instrument is now a red test; full clause evaluation remains the stronger future
option. **WR-44 is CLOSED**: `nearmiss_refuted_frac_report_only` is removed as row 10 of
`gates.toml`'s pre-registration table, and `[S7]`'s four-sided clause is restated against the
tiers that exist — the S7 stale-gate warning above is that removal waiting for node1's re-emit.

**WR-40 and WR-35 are closed (2026-08-01).** The S7 report no longer contradicts itself on BM25:
GAP-M2-002's ledger summary is re-derived from the shipped grid and propagated into the committed
report, and the BM25 paragraph below carries the committed figures with their parameterisation.
The durable half is `tests/unit/test_reports_gap_prose.py` — gap prose that restates a `k1` series
or a recall claim is checked against the measurement rows it sits beside, so the next half-updated
series is a red test rather than a paragraph a later reader must be warned about. The rest were
record-level and are closed — WR-22, WR-24…WR-26, WR-29…WR-32, WR-36, WR-42, WR-43 — including
**WR-31, closed 2026-08-02** (`bde7564`/`e0988db`): its ledger half landed as committed evidence
once `bbfd88f` marked inherited pre-contract runs historical and `539a3a3` fixed the emit
ordering. Read WORK_REVIEW before claiming a
stage, close findings in the commit that carries the evidence, and re-audit with the
**`stage-audit`** skill (`.claude/skills/stage-audit/`), which re-runs every `Verify` command and
checks each `Close by` clause was really satisfied rather than merely claimed.

**S7 is committed RED (`3698361`) and S8 committed green (`eb55806`). Both are done; the tier S7
built has since been WITHDRAWN by design.** S7 is red on one gate — `nearmiss.per_example` 1.776
against a pre-registered 3.0 — and that gate measures a construction the project no longer builds.

**Next action (reorganised 2026-08-02, `plan/plan.md`): pretraining first, on two tracks.** S7c
measured the slot-scope question GAP-M2-008's sample could not ask (it carried no distractor
slots): a distractor premise is usually not nameable in the target's **header env**, where the
bank renders in root `import Mathlib` scope — per-example usability of an unfiltered K=64 draw is
**2.4e-13** minted / **7.9e-10** hypothesis, and the in-closure filtered draw fails the
pre-registered 0.99 bar on **BOTH** substrates (minted_full 0.947006, hypothesis_full 0.952118,
`[m]` node1, `tests/fixtures/slot_closure.json`). Every decision that keeps failing gates
*verification*, not *pretraining* — so the plan is re-cut. **Track A** (Lean-free critical path):
**S8b — the pretraining corpus freeze — is BUILT** (3-tier schema major bump, randomised slot
names, the position-impossible dep filter, which drops **1,095** blocks over the corpus_v2 build's
own 196,929 parsed — 958 self-citing + **137** citing an own-module premise declared at or below the
target (S7c measured the second at **135** over its 134,184 eligible targets; two populations, and
only this line ever paired S7c's name with the corpus's number — WR-48), the
GAP-M2-001 bank join decided by its `under_lp` gate; slot text stays SOURCE, draws stay
unfiltered). `corpus_v2` is **192,836 examples** at `Lp = 80`, `corpus_id 9831f3a0501bc66a`.
**P4, P5 and P6 are now DONE (2026-08-03)** — S9 `5e8ff0e1f2342d8b`, S10 `76cc4ac9e416d7a0`,
S11 `21ed65b768263c8a`, S12 `252767dd994af569`, S13 `9344630aac701f19`; WR-57 closed with all
nineteen stages on the board. **Next on Track A is the multi-day pilot-40M + matched-AR pair
itself.** Its hardware blocker was **withdrawn**: the 2026-08-03 death was the maintainer's own
tinkering, not an unexplained fault, so no memtest gate stands (stated 2026-08-03; this paragraph
contradicted the one above it until 2026-08-04). **A SECOND death on 2026-08-07 is NOT of that kind
and the withdrawal above does not cover it.** The SCMD pilot arm ran 32.58 h, reached epoch 96 of
100, and took `Xid 79, GPU has fallen off the bus` followed by `Xid 154 … recovery action changed to
0x2 (OS Reboot)` — a kernel-level fingerprint, not a story about what someone was doing at the time.
**Three things to internalise before planning around it.** (1) **No throughput series is a health
signal**: `step_ms` mean 458.68 with no trend, VRAM flat at 10.843 to three decimals, 77 °C, MFU
0.569, right up to the last step. (2) **The fault is probably NOT the GPU.** The card measures
undamaged — 159.5 TFLOPS on a 63 s bf16 GEMM after the reboot, and the run resumed at MFU 0.5697
against a pre-fault 0.5694 — but **the reboot itself then FAILED at Q-Code 52** (AMI: *"Memory
initialization error"*) and cleared only after cutting the PSU switch, which a warm reboot's rails
cannot explain. That is the **second memory-detection failure in five days**, on a box with nothing
to blame: BIOS 2107, microcode 0x133, RAPL at Intel's 253/253/380 W defaults, DRAM at its **JEDEC**
5600 MT/s @ 1.1 V, not XMP. Ranked causes: **PSU** (one story covers all three symptoms), then
**i9-14900K Vmin-shift degradation** (the exact affected part; POST memory-training failure is a
documented late symptom, and the CPU hosts the PEG root port the 4090 hangs off), then DIMM contact.
Memory is **non-ECC**, so a marginal period corrupts *silently*. (3) **The checkpoint cadence is
what bounded the loss** to 11.4 minutes out of 32.58 h, while nothing bounded the 3 h 48 m of dead
wall time, because `Xid 154` means the driver itself declares in-process recovery impossible.
n = 1 — this is an existence proof, not a failure rate. **CONSEQUENCE FOR R4: resuming the SCMD arm's
remaining 1.4 h is one risk and committing the matched-AR arm's 1.5 days is another. The pair needs
75.6 h from a machine that failed at 33 and cannot detect a memory error, so DIAGNOSE FIRST** —
overnight Memtest86+, then DRAM down a notch to 5200/4800, then the 12VHPWR/PSU cabling and the PSU.
Record: `references/gpu/notes/sustained.md` §5 / finding 24, open questions at
`references/gpu/OPEN.md` G-11, post-it at `plan/TO-PLAN.md` §5.
**ANSWERED 2026-08-24 AND THE CARD IS BACK — the DIAGNOSE-FIRST list above is NARROWED, not
retired (2026-09-06).** The cause was the **12VHPWR connector**: physical inspection found four
burnt male pins with melted plastic on **both** halves of the joint, which explains every GPU
episode (a browning-out card emits truncated TLPs and stops returning credits — the `MalfTLP`+
`RxOF` pair) and explains the escalation from 16 days to under 3 hours arithmetically (four
compromised pins put ~18 A through two rated ~9.2 A, and contact resistance runs away). The card
was repaired, returned with a **higher-quality connector**, and now reads **160.7 TFLOPS** warm on
a 48.6 s bf16 8192³ GEMM against node1's pinned 161, 449.27 W of 450, 73 °C, with **zero AER and
zero `Xid` since the 2026-09-05 boot** and `make doctor` clean. **node1 is a full training host
again.** Two limbs survive and must not be closed by association: the **Q-Code 52 POST
memory-init failures** and the **AC-cut requirement** are NOT explained by the connector, so
Memtest86+ and the DRAM notch are still owed — but they were never GPU hypotheses and are not a
reason to withhold GPU work. And the reasoning error is worth keeping: **a resistive joint fails
on current slew, not mean watts**, so an episode at an idle→load transition is the signature and
not an alibi for the power path. Full record: `sustained.md` §7 / **finding 25**,
`doc/node1-hardware-ops.md` §3a. (Separately, benign: the link negotiates Gen4 **x8** of a max x16
because the PEG is bifurcated x8/x8 by a Crucial T710 NVMe on `00:01.1` — checked, because x8
after a reinstall is the classic partial-seat symptom, and it is not that.) **All computation runs on node1** — the laptop
reboots thermally under a sustained suite and loses the run silently. **Track B**, concurrent
with the GPU runs (CPU/REPL — S12's core split was designed for the coexistence): the maintainer's
**scope** decision, then the substrate fork, then `paraphrase.py`/the finetuning corpus and P7's
substrate layer — **S14 is already green** and needed none of it. **R4 does not wait on the fork**:
the kill-gate comparison verifies emitted proofs in each target's true prefix environment via S3's
verifier (gold oracle 1.000), pointers decoded to real names. The fork gates the finetuning corpus
and the deployment-realism arm (R12/R15), not the project.

**Track B's first item is still the maintainer's substrate decision — now scope-first, and no
longer blocking pretraining. GAP-M2-008 is MEASURED (2026-08-02) and its pre-registered fork
clause FIRED.** Gold proofs re-elaborated hypothesis-style in the S3-oracle
scope (where the same proofs score 1.000): **0.0721** on a 1,500-target stratified sample
(107/1,485; fixture shakeout 0.0496) against `hyp_gold_elab_frac_min = 0.95`, with the gated
substrate class alone — universe rigidity — at **0.6633** against 0.01, both committed at
`b9cdea8` before the harness existed. The rigidity is total for instantiation, not a two-universe
corner: a slot universe is a rigid parameter distinct from every target universe and every
concrete level, and the shared-universes diagnostic (printed names kept) recovers **nothing** —
107/1,485 identical, zero verdict flips — so no naming assembly helps. Two more mechanisms
measured: a DEF premise bound as a hypothesis is an opaque variable, not the def (112/1,378
failures); and the bank's root-scope rendering guarantee does not transfer to the header env
(out-of-closure notation fails to parse). The control arm (real names, proof unmodified, 215
targets) fails the same way at 85% universe-class, exonerating the harness (its own class:
0.0155). The full 134k pass was deliberately not run — the protocol conditions it on a clean
sample. `paraphrase.py` stays unwritten until the substrate is re-decided; substitute-back does
not face the rigidity (a global constant instantiates freshly per use) but forfeits `paraphrase`
(R12) — a fork, not a fix. Ledger: `reports/gaps/S7b.json` (GAP-M2-008, `open-measured-at-S7b`);
artifacts: `$data_root/data/goldhyp_v1/` on node1.

**Every `BASE` slot must carry a TRUE statement, and slot names are randomised (decided
2026-08-01).** The `near-miss` tier — mutating a real premise into a **false** one — was built,
measured (128,911 verified mutants over 45,300 premises, 69.7 REPL-hours, 0 chunks failed) and
withdrawn. Three reasons, ascending: the deployment distribution has no false premises, so a false
distractor trains the shortcut "reject the one that looks wrong" that deployment never offers; a
false statement has no slot semantics, because the non-theorems in real Lean practice (`by_contra`,
`suffices`, a `sorry`-backed conjecture) always arrive in a *structural role*; and under a
hypothesis-style substrate a false premise lets a model derive `False`, close any goal, and score on
verified pass@1 without selecting anything — which corrupts **R4 itself**. `wu2025alchemy` was the
warning read backwards: it runs the same mutation and keeps the ones that **remain provable**.

`paraphrase` replaces it — the gold premise restated in a provably-equivalent form and presented
*instead of* it. Not a distractor: one slot, one right answer, deliberately, because pretraining
assumes a unique preferred solution and accept-either belongs to a later Lean-reward finetuning
step. The check is S7's side 3 **inverted**, and S7 already measured the supply: 2,253 pairs proved
equivalent outright plus 5,814 that survived only because `arg_swap` exchanged the operands of a
*symmetric* relation and `a = b ↔ b = a` needs `eq_comm`, not a default simp lemma.

Names become randomised Lean-conventional ones: statement names must not be memorisable, only
*tactic* names are. This **turns §9's `opaque_names` ablation into the default** and inverts the
informative arm to *real* names — R1 stops being a risk to measure and becomes one the data cannot
express. `render_proof(ids, base_names, …)` already takes the name list as a parameter.

**The substrate is HYPOTHESIS-STYLE** (`theorem τ (p₁ : β₁) … : … := π`), decided 2026-08-01 on
the principle *"I favor sound solutions"*: it is the only substrate under which `paraphrase` is
sound, because the premise the verifier sees IS the one the model was shown. Substitute-back was
rejected — minimal and M1-preserving, but the slot text and the substituted lemma differ
syntactically and `rw` cares about form. It is C1 stated literally.

**Two of the three properties it was chosen for do not survive contact with Lean, and both are now
probed** (`references/lean/notes/hypothesis-style.md`). **It does NOT make admissibility
structural** — the earlier claim that it retires most of `verify.py` stage 1 is withdrawn. A
hypothesis-style proof can ignore every slot and cite the global constant, and the only complaint is
an unused-variable warning: the slot's type has to be *elaborated*, which needs `import Mathlib`,
which is the same scope that makes every mathlib lemma reachable by name. And **a hypothesis cannot
be universe-polymorphic**: a universe parameter is rigid inside its own declaration, so the same
premise used at two universes in one term is clean as a global constant and a type mismatch as a
binder. A target whose gold proof needs that cannot be written in hypothesis style at all. **The
rate is MEASURED (2026-08-02) and the fork clause FIRED** — see the Next-action block above:
gold re-elaboration 0.0721 on the stratified sample, universe class 0.6633 against the 0.01
bound, harness exonerated at 0.0155. The check has answered; the substrate decision is the
maintainer's.

**S7b's rendering sub-step is DONE and GAP-M2-006 is CLOSED** (`reports/S7b-M2-dataset.md`,
evidence `8f10a22088a17d8a`, green on all four tiers). `scmd/lean/hypo.py` renders every cited
premise as a binder type and proves it did, by elaborating `noncomputable example : β := @name` —
a **defeq** check, not a parse check, so a rendering that parses and means something else fails.
Over all 110,181 cited premises on node1: **0.992639** standalone, 0 chunks failed, 49.4 min at 20
workers. K premises from K different files in one scope: **50/50 at K=64**.

**The fix was not `pp.fullNames`, and that is the thing to remember.** Lean's pretty-printer
shortens names *against the open scope*, so a type re-printed in the **root scope** after
`import Mathlib` carries names that resolve in the root scope — the same scope that parses it back.
That alone moved standalone elaboration 0.450 → **0.807** at 70.4 tokens against 60.6, where
`pp.fullNames` on top of it changed the rate to 0.783, i.e. by nothing; the 106.4-token figure the
gap originally quoted was `pp.fullNames` **plus** `pp.universes`. The remaining ~19% is a five-rung
**ladder** — root; coercions and field notation written out; `pp.analyze`; `+ checkInstances`;
`pp.explicit` — every rung verified before acceptance. Realised mix: root **0.860**, fix 0.041,
analyze 0.051, analyzeI 0.024, explicit 0.024. Full detail in
`references/lean/notes/pretty-printing.md`: `ppExpr` prints for a reader, not for a parser.

**`Lp` is measured and the decision it forces is NOT taken.** Over all 109,370 renderings at ms16k:
mean **77.878** tokens, p90 114, and `premise_under_lp_frac_min = 0.90` is cleared first at
**Lp = 128** (0.9184 of the cited universe renderable *and* within `Lp`; 0.9600 citation-weighted).
The slot's **type alone** clears at **Lp = 112** — slot names are randomised, so charging `Lp` for
`CategoryTheory.Limits.FormalCoproduct.isLimitPullbackCone` measures a string the model never sees,
and the mathlib name costs 7.193 tokens mean. Against SOURCE over the same 100,107 names: 34.483 vs
78.499, so the substrate costs **2.28× per slot**, and the encoder is **128 + 64 × 128 = 8,320**
tokens/example against §5.4's 2,176. **Accept it, cut `K_MAX`, or move the coverage gate — that is a
§5.2 decision and this stage deliberately does not take it.** §5.4's throughput figures stay PENDING.

**GAP-M2-001 has its fix, and the join is now implemented (`27d5534`).** The pass its ledger asked
for — "one `import Mathlib` REPL pass for those 9,328 types" — rendered **9,263 of 9,328 = 0.9930**
with a type Lean confirmed rather than merely printed, and `scmd/data/build.py` now consults the
bank when a dependency has no `pp_type` in S2's records — routed through `render_premise(style=HYP)`,
**never** `_from_source`, which deletes a leading token and would mangle a rendered type. Streamed
against the real bank (no Lean): **34,836 of the 34,978 dropped blocks (0.99594) recover; 142
remain** — an upper bound, since the authoritative figure is the rebuild's `shard.n_examples`, and
the rebuild stays deliberately behind the `Lp`/§5.2 decision. The bank's sha256 folds into
`corpus_id` only when a bank is joined, so the committed `corpus_id 6776fcb5c8fd4521` still
re-derives bank-less.

**Three defects the gates caught that review did not**, each worth not rediscovering: a regex cannot
match balanced parens, so `Type (max (max u_2 u_3) u_1)` left three universes undeclared; `Sort`
matches inside `pqr.SortedLE` unless the sort former is required to be a whole identifier;
and `#check` puts universe levels **on the head** (`Cardinal.{u_1} : …`, no `@`), which made 47
ordinary constants look absent from the environment. The third is why `n_no_check` is **15**, not 49
— and 15 of 110,181 is `references/lean/OPEN.md`'s **L-2** answered: the environment does contain them.

**GAP-M2-008 is measured and is now the fork** (`open-measured-at-S7b`, still blocking S7b): the
substrate question it settles is above, in the Next-action block. The subsidiary questions it was
also carrying are answered along the way — `rw` does fire through a binder when universes permit
(the rw/motive class is 0.152, form-sensitivity rather than absence), instance resolution through
binders is a non-problem at these K (16/1,378), and the occurrence filter held (harness class
0.0155, none of it substitution into term positions). Ledger: `reports/gaps/S7b.json`.

**GAP-M2-004** (per_example 1.776), **GAP-M2-005** (realised mixture off by 0.2618) and
**GAP-M2-003** (mutant names 82.9% suffixed) are
`superseded-at-S7b` — not closed (nothing was repaired) and not dropped (they are the evidence the
redesign rests on). GAP-M2-003 is moot twice over — the tier is withdrawn AND every slot name is
randomised — but its surviving constraint is recorded in its supersession prose: the
randomised-name generator's suffix distribution must match the cited-premise population (7.35%
suffixed), or the suffix becomes the tell with the opposite sign. The 109 MB bank is kept for the
same reason, and its equivalent pairs are the
paraphrase tier's raw material. S8's label builder's inherited **GAP-M4-001** now has its filter
implemented (`03442e7`, below) — 197/200 re-measured on node1, open on three characterised
residuals rather than closed.

**What the 2026-08-01 literature pass left, after the redesign.** `xin2024deepseekprover`'s
*hypothesis rejection* (`… : False` from the slot's own binders) is **retained and pre-registered**:
no operator now weakens a binder, but a paraphrase with an inconsistent binder set is still a
degenerate fact in a slot, and it is the one guard that would catch a future operator reintroducing
the failure. `refuted_frac` is **withdrawn with the tier it served** — it turned "the battery did
not close it" into a certificate for a statement asserted to be FALSE, and no slot is now false.
The bank ran three-sided; the fourth side was pre-registered before any code for it existed and has
not been measured. The BM25 half is
already measured and therefore only ever a corroboration: MePo (`meng2009relevance`) scores `m/n`
and has no `k1` at all, which is both halves of GAP-M2-002 arriving from a 2009 ITP filter.
`qu2021rocketqa` adds the one thing neither measured — a top-scoring non-dependency is not a
non-premise, and the head of the ranking is where usable-but-uncited siblings concentrate, so the
false-negative rate wants sampling **per `k1`** before S16 re-decides the sweep against pass@1.

Four things S7 learned that later stages must not rediscover:

- **A mathlib source signature is not self-contained, and a near-miss bank cannot use
  `import Mathlib`.** Measured over 300 premises drawn uniformly and 300 by citation count, the
  UNMUTATED signature elaborates standalone **7.7% / 22.3%** of the time — `variable {α : Type*}
  [Monoid α]`, `open` and local notation live in the file above it. Against a bare import the accept
  rate was 6.8% and 120 of 133 rejections were `ill-formed` for reasons that had nothing to do with
  the mutation. In the premise's own `declaration_context` (S3's chain, cut at `char_end` so the
  premise is in scope for its own mutants) it is **52%**.
- **The tactic battery is bounded by the FILE's import closure, and an unknown tactic is a PARSE
  error `first` cannot catch.** `norm_num`, `tauto`, `aesop`, `positivity`, `linarith` and `ring`
  are unavailable in a small-closure file; `rfl assumption trivial omega decide simp simp_all
  exact?` are not. One absent member poisoned the whole battery for that file — 54 of 158 mutants
  came back `repl-error` at "line 7, column 8: unknown tactic", which is `norm_num`'s line.
- **`first | simp | exact?` never reaches `exact?`.** `first` commits to the first alternative that
  succeeds AS A TACTIC, and `simp` succeeds whenever it makes progress. Every alternative is
  `(tac; done)` and the block ends `| sorry`, which also turns "unproved" and "did not elaborate"
  into a count (errors, sorries) instead of a match on Lean's message text.
- **The mutant's NAME is a lever, and every naming rule closes a leak — but not the last one.**
  Renaming by the conclusion's relation gives a `weaken_hypothesis` mutant `le` in its name and `<`
  in its type, a mismatch present in no real mathlib lemma and so a free classifier for "this slot
  is the fake one"; an unbounded prime loop produces `Set.union_subset''''''''`. The rename is per
  operator and the fallback walks `DISAMBIGUATORS` (`'`, `''`, `₂`, `_aux`, `_left`, `_right`).
  **It ended 82.9% suffixed against mathlib's own 7.44% over the same 110,181 cited premises —
  GAP-M2-003, superseded at S7b: the tier is withdrawn and slot names are randomised, so the
  'variant of X' tell is unexpressible.** An 11× gap on one trailing character is a name classifier
  that reaches most of the tier without reading a type, and sampling could never fix a bank that is
  83% suffixed. What survives the redesign is the constraint, not the defect: the randomised-name
  generator's suffix distribution must match the cited-premise population (7.35% suffixed), or the
  suffix is the tell with the opposite sign.

**BM25's `k1`/`b` sweep has no interior optimum (GAP-M2-002).** Over the 100,853-premise universe
mean-rank-of-true-deps improves monotonically as term-frequency saturation is removed — 9,397 at
`k1=2`, 8,901 at 6, 8,783 at 10, **8,698 at 20** with `b=1` (`bm25.grid`, the committed re-measured
series) — because Lean has no stopwords, no
synonyms and no rhetorical repetition, so a repeated symbol is a repeated occurrence of the same
object and saturating it is wrong. Two things to carry forward: the head and the tail **disagree**
(recall@10 peaks at `k1=3.0` at 0.2609 and falls to 0.2356 at the selected `k1=20`, while mean rank
keeps improving), and the **gold↔hard gap is NEGATIVE** (gold 32.6674 against 54.4892 for the
top-16 hard negatives at the selected `k1=20, b=1`, over 1,920 targets — gap −21.8217). A negative
gap is the good direction for R2: the hard negatives are lexically closer to
the target than the gold premises are, so the tier is not filterable by lexical score. `k1`/`b`
should be re-decided at S16 against verified pass@1, which is the objective mean rank is a proxy for.

**`Lp` went 32 → 64 at S6 and 64 → 80 at S8b, and it is the most expensive correction in the
project.** A truncation budget cannot be sized from a mean. S6's curve, over the 100,853 distinct
premises any dep set cites, rendered as mathlib's own signature at ms16k **[m]**:

| `Lp` | 24 | **32** | 40 | 48 | 56 | **64** | 80 |
|---|---|---|---|---|---|---|---|
| distinct premises fitting | 0.400 | **0.611** | 0.755 | 0.844 | 0.896 | **0.928** | 0.962 |
| weighted by citation | 0.592 | 0.772 | 0.869 | 0.921 | 0.949 | 0.965 | 0.981 |

GAP-F2-001 estimated 0.668; it is 0.611, and the fallback `gates.toml` named (`Lp→40`) reaches
0.755. **S8b then re-measured on the MIXED population the corpus actually ships** — S2's SOURCE
records plus S7b's verified bank where S2 has none (GAP-M2-001's join), with the randomised slot
name charged at `NAME_LP = 8` rather than the mathlib name's 7.193-token mean. 110,116 of the
110,181 cited premises, ms16k **[m]**:

| `Lp` | 32 | 40 | 48 | 56 | **64** | **80** | 96 | 112 | 128 |
|---|---|---|---|---|---|---|---|---|---|
| distinct premises fitting | .512 | .687 | .794 | .858 | **.899** | **.944** | .964 | .976 | .983 |
| weighted by citation | .652 | .798 | .872 | .913 | .941 | .967 | .981 | .987 | .992 |

**64 gives 0.8994 against the 0.90 bar — a miss by 0.0006**, which is exactly the shape that invites
rounding. `[S8b]` pre-registered the *rule* (the smallest rung of `lp_ladder` clearing 0.90) before
the measurement, so the next rung is simply taken: **`Lp = 80`**. Nothing there was a judgement
call, which is the whole value of pre-registering a rule rather than a value. **Encoder length went
2,176 → 4,224 → 5,248 tokens/example**, so §5.4's ms/step, epochs/day, peak VRAM and the 2.39-day /
21.5-hour headlines were superseded and **were re-measured at P4** on node1 against `corpus_v2`
(2026-08-03): pilot 341.593 ms / 21.946 GB / 42.0 epochs/day at micro-32, main 221.848 ms /
13.512 GB / 16.2 at micro-**8**. §5.4 carries the new table beside the `Lp = 32` one, and `[S16]`
and `[S18]` were re-pinned with it (WR-53).

The pretraining corpus is at `$data_root/shards/corpus_v2` — **192,836 examples** (corpus_v1's
160,654 plus the bank join's recovery, less the position filter's 1,095), sufficiency 1.0, zero
leakage on all three splits, near-dup 0.002648, `novel_premises` 0.049998, `corpus_id
9831f3a0501bc66a`. Re-derivable with `make shards` (node1); **corpus_v1 is kept**, because S6's and
S8's committed reports were measured against it and `verify` re-derives them from the bytes on
disk.

**S14 is green (`1942c8a`) — the first P7 stage, and the only one whose figures are
host-independent.** `pass_at_k` is Codex's estimator transcribed from Figure 3, agreeing with
exhaustive enumeration at **1.0 over all 638 `(n,c,k)` with n ≤ 12** — the enumeration shares no
algebra with either implementation, which is what makes 1.0 evidence rather than one expression
compared to a rearrangement of itself. AFP and Kendall's τ come from `zhong2026parallelism`
**§5.1 Eq. (6)/(7)** and are exact on six hand-derived decoding orders. Two corrections landed
with it and are worth not re-making: **Codex says `n ≥ k`, not `n > k`**, and calls the `n = k`
value *unbiased* — SCMD refuses it on a **variance** argument of its own; and **AFP is Average
Finalization *Parallelism***, defined in §5.1, not the "average forward progress" of §3 that four
repo documents named (the phrase occurs 0 times in the paper). Eq. (7) is τ-a with **no tie
handling stated**, and parallel finalization guarantees ties, so τ-a deflates whenever AFP > 1;
τ-b is reported beside it and the choice is recorded rather than defaulted.

S4 and S5 are done and **GAP-TOK-001 is closed**. `scmd/tok/artifacts/{ms32k,ms16k}/tokenizer.json`
are committed beside a `CARD.json` recording the split, alphabet and holdout figures; `legacy/` is
the read-only exhibit. Every figure **[m]**, re-derivable with `make tok-holdout` (no Lean
toolchain), `make tok-roundtrip` and `make tok-align` (node1 — they read S2's `records.jsonl`), and
`make tok-repl` (a live REPL):

| | legacy | ms32k | ms16k |
|---|---|---|---|
| chars/token, 408-file holdout | **4.8094** | **4.0888** | **3.8206** |
| holdout files recovered | **0 / 408** | 408 / 408 | 408 / 408 |
| corpus texts recovered | — | **393,857 / 393,857** | **393,857 / 393,857** |
| `<unk>` | — | 0 | 0 |
| proofs above `Ly`=384 | — | 0.58% | 0.69% |

S5: span↔token alignment **0.9967**, separability **1.000000**, gold-label render **1.0** over
the 135,672 blocks that carry a premise, of 196,929 parsed, and 200/200 gold proofs still verify
after `decode(encode(p))`.

Six things S4/S5 learned that later stages must not rediscover:

- **A destructive pre-tokenizer cannot be fixed by adding a decoder.** `WhitespaceSplit` throws the
  separators away at ENCODE time. The layout has to become tokens: `↵<n>` for a newline plus its
  indent, Metaspace for the rest. Both markers occur 0 times in mathlib, and `LayoutCodec.check`
  raises rather than producing an ambiguous string.
- **Metaspace maps *any* whitespace to a space on decode** — a tab would round-trip to a space with
  nothing raised, GAP-TOK-001 one layer down. The codec accepts `' '` and `'\n'` only.
- **A leading space in the codec is worth 2.74% of the corpus's tokens.** Every statement and proof
  is a FRAGMENT starting at position 0, so without it each one pays the unmerged bare form of its
  first word. The 408-file holdout cannot see this — one file is one fragment — and HF's
  `prepend_scheme="always"` is not a fix: it adds conditionally and strips unconditionally.
- **`sorted(glob.glob(...))` is not `sorted(Path.rglob(...))`.** `'.'` sorts before `'/'` as a
  character and after it as a boundary, so the two orders differ from index 12 of mathlib. Same
  8,169 files, same 7,761/408 sizes, and **34 of 408 holdout files different** once the seed-0
  shuffle turns order into membership. `scmd.tok.split` is the one definition.
- **Masking granularity cost 3.40% of the token budget, deliberately.** A tactic ends immediately
  before `;`, `)` or `⟩` often enough that BPE merged the two and alignment was 0.9609. Nothing
  reaches the pre-registered 0.995 without isolating `)`; isolating it *everywhere* costs 5.00% and
  a pre-token-*final* one costs 3.40%. The whole ten-point frontier is in `[S4.thresholds]`. Note
  `span_separable_frac` was **1.000000 before and after** — no tactic ever shared a token with
  another tactic, so §6's masking was never at risk; the 3.40% buys boundary exactness, not
  correctness.
- **A pointer label cannot be made by substituting into a tokenisation.** `simp only [Set.mem_setOf]`
  tokenises as `▁[Set.mem` + `_setOf]`: the premise shares tokens with both brackets. Labels are
  built by cutting the codec string at the occurrence and encoding the pieces, which is also what
  makes the render exact by construction.

S3 is done. Its artifact is `$data_root/corpus/deps_v3/deps.jsonl` (one JSON line per module, every
theorem's resolved `deps`), re-derivable with `python -m scmd.lean.cli deps-summary` and no Lean
toolchain. Headline figures, all **[m]**: mean `|deps|` **2.5955** against §3.2's v1 7.785, K=64
coverage **0.99985**, zero-dependency **25.8%**, elaborator-confirmed **84.4%**, local hypotheses in
`deps` **0**, gold-proof oracle **1.000** over 200 targets. The corpus canonicalisation pass is at
`$data_root/corpus/canon_v1/canon.jsonl` — 10,846 attempts, yield **0.8649**, **23,663 premises made
explicit**, zero-dep 0.2918 → 0.0480 on that bucket, 13.9 min at 16 workers.

Four things S3 learned that later stages must not rediscover:

- **A dotted declaration NAME opens its own namespace.** `theorem Foo.b : True := a` resolves `a` to
  `Foo.a`; `theorem b2` does not. 16.2% of mathlib declarations write part of the namespace into the
  name, and reading the namespace as `full_name` minus `source_name` silently mis-resolves all of
  them. `namespace_of` is `full_name` minus its LAST component.
- **`Target.render` must preserve that prefix and the value separator.** Renaming to a bare
  `scmd_target` moves the proof out of its namespace; and the separator is not always `:=` — it is
  `=>` for equation-compiler alternatives and structure fields, `<|` for a piped value. `value_sep`
  carries it verbatim.
- **The cheap verifier stage may only reject what it can justify.** It has no `usedConstants`, so it
  must defer on an ambiguous name; and its lexer must skip comments and dot-notation on a term, or it
  rejects correct proofs for premises that exist only in prose.
- **`verified` is three conjuncts.** `closed ∧ admissible ∧ axioms_ok`. `native_decide` is clean,
  error-free and `sorry`-free, and only `#print axioms` sees it.
- **A declaration's context must be built as a CHAIN, never per target.** The contexts of one file's
  targets are nested, and the REPL retains every environment it creates whatever a cache does with
  its reference. Elaborating the full prefix per target took node1 from 90 GB available to 2 and had
  to be killed; elaborating one prefix per chunk and a small delta per target ran the same work in
  13.9 min with memory flat at 87 GB.

Four things S2 learned, kept because they still bind:

- **`infotree: "full"` is mandatory.** The cheaper `"original"` returns *zero* declarations: it filters
  out the `CommandInfo` declaration roots. There is no cheaper rung, so the "size ladder" question is
  closed. What works instead: never RETAIN a full infotree, a heavy-file admission gate
  (`HeavyGate`, 8 of 16 workers), size-scaled timeouts, and interleaved scheduling. Sixteen concurrent
  heavy files reached 71 GB of 94 and blew every budget; the shipped configuration holds ~36 GB.
- **`set_option … in` / `open … in` / `variable … in` NEST the declaration.** Reading only infotree
  roots lost 9,636 theorem headers — 5.2% — spread over 2,855 files so thinly that no per-file check
  saw it. `wrapped_decl` unwraps a level at a time, and the wrapper text is kept as `prefix_source`
  because a proof that only elaborates under `set_option maxHeartbeats 400000 in` will not verify
  without it. **S3's verifier must re-emit the prefix.**
- **`private` declarations are in the corpus** (2,736 of them), recovered via `privateToUserName?`.
  They are legitimate TARGETs and never premises — no other module can cite them — so §7's premise
  universe must filter on `is_private`.
- **177 files do not elaborate cleanly under the REPL** and 40 more have failing decl dumps. NOT
  heartbeat exhaustion — the lakefile sets no heartbeat option, and a 14-file sample contains zero.
  It sets `pp.unicode.fun`, `autoImplicit false` and `maxSynthPendingDepth 3`, and re-applying those
  fixes 6 of the 7 sampled files that had a real elaboration error; the other 7 of 14 fail only the
  decl dump. `env_cache.declaration_context` re-applies all three, so S3's verifier is unaffected.
  Instrumented 2026-08-01 (`tools/measure/nonelab_audit.py`, fixture
  `tests/fixtures/nonelab_audit.json`): the artifact partitions the population as 177 TOTAL (137
  elab-error, 39 dump-only, 1 neither), and a seed-0 re-draw measures 7 of 11 real errors cleared,
  2 of 14 dump-only, and 1 of 14 a bare-run heartbeat that itself clears under the options — the
  mechanism holds, the published fractions were draw-dependent. The 8.6% dot-on-local sibling in
  `verify.py` is superseded corpus-wide by `tools/measure/dot_on_local_rate.py`: **0.49%**.

§3.2's v1 corpus figures are a regex over source lines, not a count of declarations; §3.2 now carries
v2 tables beside them for both the corpus counts and `|deps|`, and `gates.toml` records every gate
that has moved, removals included. Measured pool throughput
on node1: 15.09× at 24 workers, ~0.74 GB marginal Pss per worker — CPU-bound, not RAM-bound.
`whitepaper.md` is v1.1 and is being amended to v1.2 as each stage measures a correction (v1.1 will
be preserved at `references/whitepaper.v1.1.orig.md`, as v1.0 already is). No `[m]` figure is ever
altered — new measurements are added as new rows with their own provenance.

Target hardware is `node1` (i9-14900K / 94 GB / 1× RTX 4090, nominally 24 GB and **25.281 GB as the
card reports it** in the decimal unit every VRAM row is measured in, 161 TFLOPS BF16 measured).
Two tiers, **re-measured at P4 on 2026-08-03 at `Lp = 80`** — the `Lp = 32` figures in parentheses
are what the plan was written against: **pilot-40M** (47.0M pinned / 47.216M measured, **2.38 days**
for 100 epochs at **42.0 epochs/day**, peak **21.946 GB** at micro-batch 32 — was 21.5 h at 111.8)
and **main-150M** (144.8M / 145.353M, **6.19 days** at **16.2 epochs/day**, 13.512 GB at micro-batch
**8** — was 2.39 days at 41.9). **Read the tier on any quoted headline: "2.39 days / 41.9
epochs/day" was main's at `Lp = 32` and is the pilot's at 80**, and main-150M no longer fits at
micro-batch 16 at all, so `configs/main150m.toml` **moved to 8 × 8** (WR-61, 2026-08-04 — it had
shipped 16 × 4, which OOMs, while three other documents said 8). §2.3's "VRAM — not binding" is
refuted at this geometry, and the two R4 arms cannot co-reside on one card.

**SUPERSEDED AGAIN ON 2026-08-04, and this is the row to quote now.** The adopted stack
(`torch.compile` + a cross-attention `BlockMask`, both ON in the two run configs) re-pins all four
throughput/VRAM rows a second time — **pilot 225.533 ms · 20.289 GB · 63.57 epochs/day · 1.57 days
for 100 epochs**, **main 161.995 ms · 12.609 GB · 22.13 epochs/day · 4.52 days**, each measured at
its own micro-batch. **R4's sequential pilot pair is 3.15 days, not 4.77.** The `Lp = 32` and
unoptimised-`Lp = 80` figures above are kept because they are the provenance of §5.4's and P4's
published tables and no `[m]` figure is ever edited — `schemas.MEASURED` now carries all three sets
(`*_adopted`, `*_p4`, original). Three stages disclose two DEVIATION blocks each, which is why
`SCOREBOARD.md`'s `dev` column reads 7 rather than 4.

### Where you are, and where node1 is

**CHECK `hostname`. DO NOT ASSUME.** As of **2026-08-15 this reversed**: sessions now run **mostly
ON node1**, because the workload is continuous and a session that owns the run should sit beside it.
The laptop `hyperlolipop` (RTX 4090 *Laptop*, 16 GB VRAM, 45 GB RAM, no `/data`) is now the **remote
and local-testing** host, not the development default. The paragraph this replaces said *"you are
almost certainly NOT on node1"*, which was true when it was written and is now the wrong prior.

Two consequences of getting it backwards, both of which have cost time: **`ssh node1` from node1
fails on publickey and reads exactly like a network fault**, and `$data_root` (`/data/scmd`) is
*present* rather than absent — so a pass you expected to refuse for want of artifacts will instead
run. Resolve the host, never guess it:

```bash
hostname
PYTHONNOUSERSITE=1 python -c "from scmd.common.paths import load_host_config as l; c=l(); print(c.name, c.data_root)"
```

The rest of this section is unchanged and still binds — which host may carry which claim is a
property of the tier, not of where you happen to be sitting:

- The laptop **can** run the Lean tier — the pinned REPL is built at `0cc6026` and mathlib v4.31.0
  has all 8,176 oleans. It **cannot** carry a throughput, MFU or peak-VRAM claim: different GPU
  part, different power cap, torch 2.13.0+cu130 against node1's measured 2.10.0+cu128. Those live
  in the `gpu24` tier, which is node1-only — the stage gate refuses an attestation from a card
  under 23 GB. The `measure` tier is corpus-scale rather than GPU-bound and has run green on both
  hosts; since WR-30 closed (2026-08-01) a `measure` run attests host + sha256 of every
  `$data_root` artifact it read, so *where a figure came from* is checkable, not host-refused.
- `origin` is a **bare repo on node1** at `/data/git/LeanDLLM.git`. Both hosts commit. From node1
  that path is local, so a multi-day run records its own results with no network.
- Both hosts run **conda** environments, and node1's is `~/miniconda3/envs/scmd` (python 3.13.14,
  torch 2.10.0+cu128). It replaced a `--system-site-packages` venv on 2026-07-30, after a workstation
  update moved the system python 3.13 → 3.14 and removed 3.13: the venv's interpreter resolved to
  3.14, its `lib/python3.13` tree became unreachable, and the torch it had inherited from
  `~/.local/lib/python3.13` was left serving no interpreter at all. **A venv does not own its python;
  a conda env does**, and §2.2/§5.4's throughput figures are only comparable while the interpreter and
  the torch build stay pinned by the project rather than by apt. `PYTHONNOUSERSITE=1` is mandatory —
  a conda interpreter puts the user site *ahead* of its own site-packages, and the orphaned 3.13 tree
  is still there — so the `Makefile` exports it and `conda activate scmd` sets it.
- All generated data lives at `$data_root` (`/data/scmd` on node1), **outside the repo tree** — not
  a `.gitignore` entry but a path that cannot be committed at all.
- Nothing is hardcoded and nothing environmental comes from `__file__`: paths resolve through
  `config/hosts/<hostname>.toml`. An unknown host is a hard error, deliberately, because a fallback
  would silently point at the wrong mathlib. Run `make doctor` first when anything looks wrong.

### Rented compute — GCP

**`doc/gcloud-ops.md` is the companion; read "The GPU blocker" before planning anything GPU-shaped.**
Set up 2026-09-12 on a ~300-unit research credit (project `scmd-leandllm-2609`, billed in **GBP**).
`make cloud-doctor` is the first command; `python -m scmd.cloud.cli` is the whole surface.

**There is no GPU on that account and no code change produces one.** `GPUS_ALL_REGIONS = 0` and
`PREEMPTIBLE_CPUS = 0` — the free-trial posture — so no GPU attaches in any region and Spot is
unavailable. The per-region `NVIDIA_L4_GPUS = 1` reads like "you have one L4" and is **not** the
binding limit; debugging a GPU creation failure against that number will not find the cause. Two
increase requests are pending, and the unblock is a **billing-account upgrade**, which is a human
action in the Console. The `l4`/`a100` profiles are committed with `usable_now = false`.

**What is usable is the right half anyway.** Lean/REPL work is CPU-bound and is exactly what
competes with a GPU run for node1, so `lean8` (~0.54/h, ~550 h of credit) buys node1's card back at
**no comparability cost** — a REPL result is a fact about Lean and mathlib, not about the machine.
Validated: `selfcheck --with-lean` is **15/15 green** on a cloud VM, REPL at the pinned `0cc6026`.
Cold boot to READY is 82 s (`cpu8`) / 2 min 9 s (`lean8`, including the 8 GB frozen mathlib).

**A cloud host may not carry an `[m]` figure, MFU, ms/step, peak-VRAM row or a committed stage
report.** All three cloud host configs declare `role = "dev"`, the `Host:` trailer cannot read
`node1` from a GCE box, and the L4 is refused by `conftest.py`'s 23.5 GB floor at 23.0 GB. **The
`a100` profile is NOT protected** — 42.9 GB clears that floor — and that is recorded as the live
hazard rather than fixed.

Two traps that cost real time: **`push-repo` ships `git ls-files`**, so an un-added file is absent
on the VM while present in every local test (it warns by name now); and **editing `startup.sh` does
not change a running instance**, because the script is copied into instance metadata at creation.

### Repo map

| path | what |
|---|---|
| `scmd/common/` | paths, config, **frozen schemas**, rng, ids, logging. No heavy imports — `import scmd` must work on a bare interpreter. |
| `scmd/lean/` | **M1** — the only module that talks to Lean. Nothing else may spawn `lake`/`lean`/`repl`. |
| `scmd/tok/` | **M4** — artifacts, layout codec, encode/decode, pointer rendering, alignment. `pure.py` is a second implementation of encode/decode for node1 (no `tokenizers` there) and is parity-tested id-for-id against the HF path on every committed fixture. |
| `scmd/data/` | **M2** — shard schema, splits, distractors, per-epoch assembly, ablations. `splits.file` CALLS `scmd.tok.split.seed0_split` rather than reimplementing it, so "byte-identical" is true by construction. `ablate.DepsRemoved` requires `acknowledged=True`. `nearmiss.py` is the one M2 module that talks to Lean — it asks `scmd.lean.pool` for sessions and `scmd.lean.env_cache` for the context cut, but never spawns anything; the driver lives here rather than in `scmd/lean/corpus.py` because M1 importing M2 would be a cycle. |
| `scmd/model/` | **M3** — architecture, objectives, samplers, repair. Never imports `scmd.lean`. |
| `scmd/train/` | **M5** — loop, EMA, checkpoints, metric store, supervisor. |
| `scmd/eval/` | **M7** — pass@k, the five §9 ablations, the R4 gate. |
| `scmd/report/` | **M6** — dashboard; the same `render()` produces the live page and the committed report. |
| `scmd/pm/` | **M8** — project management: the job board (liveness + ETA), the overnight work queue and its supervisor. Reads M5's store, M6's manifest, `gates.toml`, `reports/gaps/` and `plan/`; **writes nothing any gate reads** and is imported by no other module. `doc/pm-dashboard.md` is the design and the PRINCE2 mapping. |
| `config/gates.toml` | **pre-registered** required tiers and thresholds per stage. Moving one needs a commit that says why. |
| `reports/` | committed evidence: one `<stage>.json` + rendered `.md` per stage, plus `SCOREBOARD.md`. |

### Working rules that are enforced, not suggested

- **Tiers, not skips.** `SCMD_TIERS` selects; an unselected tier is *deselected at collection*, and
  a **selected** tier whose dependency is missing is a **session error**. A skipped Lean test is
  exactly the evidence a commit claims to carry, so it must never pass silently.
- **`status` is computed.** `green` needs every tier `gates.toml` declares to have executed, zero
  failures, zero XPASS, and every capability attestation to validate. `INCOMPLETE` is not a milder
  green. `tools/scoreboard.py verify` re-derives each report and runs in `pre-commit`.
- **Reports are generated, never written.** `make report STAGE=S1 MODULE=M1` runs the suite itself.
- **The `Host:` trailer is checked against `hostname`.** You cannot commit `Host: node1` from the
  laptop. Commit from the host that ran the tests.
- **`xfail(strict=True)` with a GAP id is the only way to record a known gap** — fixing it turns the
  suite red, which forces the report update.

### Known gaps

**No blocking gap is open.** GAP-TOK-001 — the shipped `lean_ws32k.json` had `decoder: null` and a
`WhitespaceSplit` pre-tokenizer, so `decode()` destroyed all whitespace, newlines and indentation —
**closed at S4**, evidence in `reports/S4-M4-tokenizer.md` and the ledger at `reports/gaps/S4.json`.
The legacy artifact stays vendored read-only and is pinned by a NEGATIVE test in both directions:
4.8094 chars/token and **0 of 408** holdout files recovered, so the defect stays measurable instead
of becoming a paragraph.

**GAP-M2-001 — the join LANDED at S8b (`fix-landed-at-S8b`).** 34,978 of 196,929 parsed blocks
(17.8%) were dropped because at least one resolved dependency had no declaration record in S2's
extraction — 9,328 of the 110,181 cited premises are environment names (auto-generated projections,
recursors, `to_additive` derivations) that a SOURCE extraction never produced a record for. S7b's
rendering pass produced 9,263 of those as defeq-verified binder types, and `build.py` now consults
the bank through `premise_rest(style=HYP)` — **never** `_from_source`, which deletes a leading token
and would mangle a rendered type. **corpus_v2 is 192,836 examples against corpus_v1's 160,654.**

**The join was decided by a rule, not by preference, and the rule cost 24% of the encoder.** The
mixed SOURCE/pp_type surface is longer, so `[S8b]` pre-registered `lp_ladder` and the arbiter
`premise_under_lp_frac_min = 0.90` on the mixed population *before* measuring: 0.8994 at `Lp = 64`,
0.9439 at 80. A miss by 0.0006 takes the next rung. The clause's other branch — refuse the join and
ship SOURCE-only at 64 — is reached only if NO rung clears, and choosing it after seeing that it
would keep the cheaper geometry is the move WR-20 refuses. **65 cited premises still have no usable
rendering in either source**, and the blocks citing them are still dropped, for exactly the reason
S6 dropped them.

**GAP-M2-002, opened at S7, report-only.** The BM25 `k1`/`b` sweep has no interior optimum: `b` is
capped at 1 by definition and the argmin sits there, and `k1` improves monotonically to the
no-saturation limit at every grid width tried. The shipped `k1=20` is the flattest point of a
plateau. Not a defect in the ranking — the shape is a fact about the corpus — but the head and the
tail of that ranking disagree, and `retrieval-hard` draws from the head. It stays report-only
because mean-rank-of-true-deps is what the plan pre-registered and is the only objective available
before a model exists; picking `recall@10` after seeing it disagree is the move WR-20 refuses.
Re-decide at S16 against verified pass@1. Ledger: `reports/gaps/S7.json`.

Five gaps remain, none blocking. **GAP-M4-001** is the one S8 must act on: `dep_occurrences` matches
a premise by TEXT, so it also matches an identifier that is not a term reference, and expanding a
case-alternative label to its full name breaks the proof — `| one =>` becomes `| Submonoid.one =>`
and Lean answers `Invalid alternative name`. Measured: `tok.repl_clean_canonical_frac` 196/200. The
string property is unaffected (`render_exact_frac` 1.0 over the 135,672 blocks that carry a
premise, of 196,929 parsed); the fix is a position-aware occurrence filter, which belongs to S6
because S6 builds the labels.
**Surveyed 2026-08-01: the filter already exists** (`references/SOLUTIONS.md` #2). `ident_atoms`
(`scmd/lean/deps.py`) selects on `kind == "TermInfo"` — a case-alternative label produces no
`TermInfo` node — while `dep_occurrences` (`scmd/tok/align.py`) calls the pure lexer `lean_atoms`
instead. It is a call-site change, not a search. The one real decision: `ident_atoms` needs an
infotree, and `DepResolution.as_dict()` emits no offsets, so either S3's pass re-runs emitting
per-atom rows or a new pass does. `used_constants` in `records.jsonl` is a usable weak signal
meanwhile — a case label is never in it.
**Implemented 2026-08-01 (`03442e7`, node1):** `dep_occurrences` now classifies each matched atom —
lexical case-alternative-label and `name :=` binding detection → `non_term`, counted, never
rewritten; `used_constants` wired where labels are built; `term_spans` left as the slot for the
future infotree-offsets pass. Re-measured live: `tok.repl_clean_canonical_frac` **197/200**, from
196/200 — the recovered failure is exactly the gap's named defect. Open, not closed
(`fix-implemented-at-S7b`): three residuals, each characterised in the ledger — a tactic-keyword
suffix match in `using`-position (same class, `term_spans` subsumes it), a resolved full name the
declaration's scope won't parse back, and a cheap-verifier stage-1 artifact. The committed S5
report deliberately keeps its pre-fix 196/200 until a host runs all four S5 tiers green.

The rest: **GAP-M1-002** and **GAP-M3-001** (both in `reports/S0-M0-harness.md`; M1-002's ledger
entry still reads `open` although `scmd/lean/tactics.py` implements the fix — the record was never
updated at S2, and the next audit should settle it), and **GAP-F2-001**, whose 66.8%-fit figure S4
invalidated by retraining the artifact it was measured on. S6 re-measures it.

### The three claims the project rests on

- **C1** — with `BASE` given and sufficient, proving becomes *selection and arrangement over a finite
  presented set*, the regime where discrete diffusion beats autoregression.
- **C2** — masked diffusion tolerates ~100 epochs of repeated data (R_D\* ≈ 513) where AR saturates far
  sooner, so the same 31.6M-token corpus supports a much larger diffusion model.
- **C3** — masked diffusion makes *localised*, verifier-guided proof repair native rather than bolted on.

### The gate

**RETIRED AS MIS-SPECIFIED — EXECUTIVE DECISION 2026-08-11.** The rule this section carried from
S0 ("R4 kills the project. Do not start the 3.96-day main run until pilot-40M beats a matched
autoregressive baseline on verified pass@1") no longer binds: the maintainer retired the gate on
the reading that single-success pass@1 mismeasures a diversity method, with verified pass@32+ the
ranking key (executive decision 2026-08-09) and the pass@256 saturation POC as the evidence in
hand. The authority record — including what is NOT claimed (R4 did not pass; the pre-registered
protocol never ran; the 200×4 paired comparison reads AGAINST SCMD, AR 0.18125 vs 0.10750,
p = 0.0347; and the falsifiability answer) — is the retirement block above `[S17]` in
`config/gates.toml`, pre-registration table row 16. `[S18]` main-150M is authorised by the
decision as **priority 3**, after the corpus_v3 pilot. Everything below this line is the gate's
history, kept unedited because its measurements still bind. **The pilot pair
is 2.81 days and that is now a MEASUREMENT** — the SCMD arm cost **33.67 h = 1.403 days** [m] node1
2026-08-07, 263,800 steps at a mean 459.5 ms, against 1.377 days [d] predicted from
`epochs_per_day = 72.62`. Sequential: the two arms cannot co-reside on the card. (The chain, kept
rather than edited: 21.5 h at `Lp = 32` → 2.38 days unoptimised at 80 → 1.57 adopted stack → 1.377
[d] on GAP-RUNS-004's hold-out → **1.403 [m]**; main 6.19 → 4.52 → 3.96.)

**AND THE HEADLINE THE GATE READS SITS ON AN AMBIENT FLOOR NOBODY HAD MEASURED — GAP-M7-007,
2026-08-07.** A ZERO-PARAMETER policy — emit one tactic word — closes **53 of the pilot's own 200
`file`-split held-out targets (0.2650)**, `by aesop` alone **45 (0.2250)**, against the 47.2M
checkpoint's pass@1 **0.10375** and its 27 targets ever solved. The mechanism is a code path, not an
accident: a one-word tactic is a single atom at a tactic head, `verify.py:536`'s `_challengeable`
defers such atoms and `usedConstants` is never charged to `outside_base`, so it is ADMISSIBLE BY
CONSTRUCTION and reaches the 97,393-lemma default simp set without occupying a `BASE` slot. That is
R3 and R7 arriving together as a measurement. **The decomposition is what to quote, and it cuts both
ways**: on the 53 reachable targets the arm scores **0.34434**, on the other 147 **0.01701** — a
20.2× ratio — and it ever-solves **5 of those 147**, which are real proofs no constant tactic
reaches. It does NOT invalidate the gate (a floor common to both arms cancels in a discordant-cell
test) and it is NOT the model failing to learn a better policy (gold is `by aesop` on 0 of 200 and
the arm emitted it 0 times in 800). What it changes is that a 2 pp margin read against a 26.5 pp
floor means something different from the same margin read against zero — which compounds
`[S17.thresholds]`'s own MDE disclosure. Three report-only rows are pre-registered for it, before
either arm's paired number exists; `doc/pass1-audit.md` is the reading and
`tests/fixtures/ambient_baseline.json` the evidence.

**And there is no validation loss anywhere in this project** — `eval_metric` has 0 rows across all 8
runs and `Runner.fit` has no eval branch, so every loss figure is training loss on 168,807 examples
seen 100 times. `MetricStore.log_eval` exists and is tested and has never been called.

---

## GPU knowledge base

**`references/gpu/` is the place to look before spending a day making the run faster.** Twelve
notes, **25 findings**, three archived primary sources, all measured on node1's card and pinned to
it (AD102 · cc 8.9 · driver 610.43.02 · torch 2.10.0+cu128). Read `references/gpu/INDEX.md` first,
and `notes/optimizations.md` — **the register** — before touching any of it: every proposed speedup
is scored there on four axes, of which *three are not speed* (does it change the computed values,
does it break P5's bitwise resume, can it be applied to only one arm of R4).

Its failure mode is **transfer**, not staleness: a figure taken on the laptop's RTX 4090 *Laptop* is
a different part and is wrong here in a way that reads as right. Claims are pinned the same way the
Lean KB pins them — structural facts from `torch.cuda`, behavioural ones by a probe in
`tools/measure/gpu_probes.py` recorded in `tests/fixtures/gpu_probes/replies.json`, SCMD's own step
by `tools/measure/arch_bench.py`. **Neither tool is a gate**: `scmd/model/cli.py throughput` remains
the only pass that can satisfy a `required_measurement`.

Six things it found that must not be rediscovered:

- **ADOPTED 2026-08-04 and ON in `configs/{pilot40m,main150m}.toml`** (which `ar40m.toml` inherits;
  both keys are in `MATCHED_FIELDS`): `torch.compile` (default mode) **+** a FlexAttention
  `BlockMask` on the DECODER CROSS-ATTENTION. Measured as shipped through `scmd.model.cli
  throughput`, each tier at its own micro-batch **[m]**: pilot **341.906 → 225.533 ms** (1.516×,
  21.946 → 20.289 GB), main **221.956 → 161.995 ms** (1.370×, 13.512 → 12.609 GB). **R4's pilot pair
  4.77 → 3.15 days; main-150M 6.19 → 4.52.** They are OFF in `base.toml` on purpose — `smoke.toml`
  inherits it and is `device = "cpu"`, and flex refuses a non-CUDA device.
  Adopt the two **together** — flex is reached through Inductor and was never measured without
  compile. Not `max-autotune`: it buys 1.02× and picks kernels by compile-time benchmarking, a
  bitwise-resume hazard, and `COMPILE_MODES` excludes it in code.
  **Two of the adoption rule's six conditions are pre-registered and NOT YET TAKEN, and
  `[S9.thresholds]` says so rather than reading as satisfied** (WORK_REVIEW WR-63/64/65): the
  invariance suite and `train.resume_bitwise` have never been measured with the flags on, because
  `invariance_over_seeds` and `s11-gate`'s loop script both called `build(tier)` and carried no perf
  flag — the same gap that made `throughput()` unable to see `[perf]`, one and two modules along.
  **The instruments were built 2026-08-04**: both passes now take `--compile-model` /
  `--flex-cross-attention`, `make s9-measure` defaults to `PERF ?= --compile-model
  --flex-cross-attention` (WR-63, closed), and every throughput and resume row names the program it
  measured. **The measurements are still owed and are one `gpu24` command each.** Two things
  building them showed: the invariance figure **is not invariant to the switches** (6.668e-07 bare
  vs 4.584e-07 compiled at the `perm` tier — which is why byte-identical rows across the flip meant
  the suite ran on the old path), and **bitwise resume holds under `torch.compile`** (0 of 287
  tensors, CPU; the flex half needs CUDA). Run `make s9-measure` and `make s11-measure
  --compile-model --flex-cross-attention` on node1 before quoting those rows as discharged.
- **`[S16].peak_vram_gb_max` is 11.533, not 22.318 (2026-08-04).** GAP-M5-006's two `gpu24` tests ran
  and passed, micro-16 measured **10.485 GB / 115.806 ms**, and the tightening discharges an
  instruction `[S16]`'s block had carried in writing since before the number existed. The projection
  it replaces (12.595) was 1.20× high. `epochs_per_day` stays at 63.57 (micro-32) with the shipped
  micro-16 rate of 61.90 disclosed beside it — nothing pre-registered moving that one.
  `reports/gaps/S12.json` still reads `open-not-yet-under-test` and moves when S12 is re-emitted.
- **Two lessons from landing it, both now rules in `[S9.thresholds]`.** It landed **inert** one
  commit first, and that is what made its own figure readable: with the flags off the same pass
  returned 341.906 against a pin of 341.916, so the port provably changed nothing before anything
  turned it on. And **a measurement pass that cannot see a switch can never pin it** — `throughput()`
  takes a *model* and never read `[perf]`, so `make s9-measure` timed the unoptimised path whatever
  the config said; then, once compile freed 1.66 GB, its free micro-batch ladder reached 16 at the
  main tier where the config ships 8. Both are explicit now (`--compile-model`,
  `--flex-cross-attention`, `--batches`, per-tier defaults).
- **The expensive mask is the cross-attention one, and this KB said the opposite first.** Removing
  the *encoder* self-attention mask is worth **nothing** (0.964×) — the `(B·K, Lp)` reshape already
  deleted it — while removing the *cross-attention* mask is worth 1.294×, of which flex recovers
  1.252×. The old block-alignment arithmetic (`Lp = 80` does not divide 128) was about the mask that
  is not the expensive one.
- **FP8 is a 1.72× REGRESSION end-to-end** despite being a real 2.01× on a GEMM, and its
  characteristic divergence appears after ~200B tokens against SCMD's 108.6 B — so `[S16]`'s smoke
  run **cannot** clear it and a pass there is a null result. Check that a change's failure mode is
  reachable inside the test before trusting the test.
- **A training step does not thermally decay** (drift 0.9948 over 30 min), so R4's calendar needs no
  sustained haircut — this *reverses* the 4.9% the GEMM probe implied.
- **The largest unclaimed win is packing, at 1.866×**, because ~35% of every training FLOP is spent
  on `<pad>` (mean premise 34.483 tokens in an 80-token slot). Its one risk is unmeasured: `compile`
  is contributing 1.19× *because* every shape is static, and real `cu_seqlens` packing is not.
- **A benchmark sharing the card reads exactly like a thermal curve, and the power column is the
  tell** — more watts for less of your work means the watts are someone else's. This has now bitten
  twice: once on the thermal probe, and once on the whole A–D probe group, whose committed fixture
  was ~2.2× slow until the owed second draw caught it (finding 23). **Every ratio survived both
  times**, which is why the KB argues from ratios. `test_gpu_kb.py` now makes the idle attestation a
  checked property: a draw with no `foreign_compute_apps` key is un-attested by construction.

`references/gpu/OPEN.md` carries what it could not settle. `doc/gpu-efficiency-bench.md` is the
unrun two-stage kernel program (Stage A adopts function-preserving work under an fp32 1e-5
equivalence check; Stage B **prices** geometry and chooses nothing), and `doc/techreport/` is the
30-page design review whose §7–§8 hold 16 ranked proposals — **all of them the maintainer's, by
their own framing rule.**

## Lean knowledge base

**`references/lean/` is the place to look before rediscovering a Lean fact.** Every stage so far
learned Lean the hard way — S2's `infotree` flag, S3's dotted-namespace rule, S7's parse-time
`unknown tactic` — and all of it was one REPL command away. Read `references/lean/INDEX.md` first.

A claim there is pinned, not asserted: behavioural claims are **probes** (`scmd/lean/probes.py`,
52 of them) whose replies are recorded in `tests/fixtures/lean_probes/replies.json` and re-run live
in the `lean` tier, one test per claim; structural claims quote the pinned toolchain source at
`file:line`; anything measurable over mathlib gets a script under `tools/measure/`. Re-derive with
`make lean-probes` (~8 s, one session). **A failing probe is a fact about Lean having changed, not a
stale fixture** — read the diff, fix the note, then `make lean-probes-force`.

Five things it found that nothing in the repo recorded, each with its probe:

- **The default simp set is 97,393 lemmas** — 27% of the 358,640-name premise universe, reachable by
  one admissible token without occupying a `BASE` slot. `simp` is in `STRUCTURAL_TACTICS`.
- **A `simp` proof whose source names zero premises consumes 16 constants**, one of them an ordinary
  mathlib lemma (`add_zero`); the same theorem proved explicitly consumes 2. That is **R7**'s gap,
  measured — and the mechanism behind §3.1's 25.8% zero-dependency proofs.
- **Equation lemmas do not exist until something asks**, and asking *mutates the environment*. A
  whole-environment dump cannot see them, so GAP-M2-001's fourth-TSV-column fix inherits the problem
  with a smaller number and the same shape.
- **Generated declarations DO carry source positions**, pointing at the parent command — so
  GAP-M2-001 is "ask for a type", not "recover a lost position".
- **Cited names differ systematically from declared names** (7.35% suffixed vs 5.50%, 1.888
  underscores vs 1.378). **GAP-M2-003's target population is *cited*** — 7.35%, not 5.50% (the gap
  is superseded at S7b; the figure now binds the randomised-name generator instead).

`references/lean/OPEN.md` carries what it could not settle, including two that could change a
shipped behaviour: whether the `AUTOMATION`/`STRUCTURAL` split is consumed anywhere the
classification matters (eleven tactics are on the wrong side of `ambient.py`'s own stated
criterion), and whether the 9,328 typeless premises are even present in a fresh environment.

## Reference library

`references/` is the archived evidence for every external claim in the whitepaper — **419 entries, 407
archived PDFs**. Read `references/INDEX.md` first — it has the full table, a coverage-by-claim
matrix, and provenance.

| what | where |
|---|---|
| Full index + coverage matrix | `references/INDEX.md` |
| Per-paper notes (verbatim quotes, caveats) | `references/notes/<key>.md` |
| Archived PDFs | `references/pdf/<arxiv-id>.pdf` — 407 of 419 |
| BibTeX | `references/scmd.bib` |
| **Citation audit** | `references/DISCREPANCIES.md` |
| **Open problems → does anything solve them?** | `references/SOLUTIONS.md` |
| Pinned reference implementations (**not** dependencies) | `references/INDEX.md` — Tier D |
| Pre-correction whitepaper | `references/whitepaper.v1.0.orig.md` |

**Before searching for a library, read `references/SOLUTIONS.md`.** Four of the project's open
problems have no external solution because the work is already in-repo, and each row names the
`file:line` that does it. Consistency across `INDEX.md`, `scmd.bib`, the index below and the
whitepaper's Appendix B is asserted by `tests/unit/test_refs_library.py`, not by hand.

**The 2026-08-01 second pass changed two S7 answers, and neither is a library.** §7.1's *"the
`near-miss` tier has no precedent"* is true of the retrieval literature and false of the
theorem-proving one — `wu2025alchemy` mutates mathlib statements exactly as `nearmiss.py` does and
keeps the ones that stay **provable**, 110k→6M, which makes it the best evidence that side 3 is
load-bearing rather than defensive. `xin2024deepseekprover` supplies two checks worth adding:
`… : False` from the mutant's own binders (a dropped hypothesis can leave an inconsistent set that
is vacuously true and passes every existing side), and proving `¬M` to replace a battery timeout
with a certificate. And `qu2021rocketqa` names a failure of `retrieval-hard` the whitepaper did not
track: a top-scoring non-dependency is not a non-premise, which is harmless for sufficiency and
lands squarely on §9's premise precision and on how R2 is read.

### Index

Keyed as in `scmd.bib`. "Substantiates" points at the whitepaper section that needs it.

| key | paper | substantiates | local |
|---|---|---|---|
| `prabhudesai2025diffusion` | Diffusion Beats AR in Data-Constrained Settings (NeurIPS 2025) | **C2**, §2.3, §7.2 | [notes](references/notes/prabhudesai2025diffusion.md) · [pdf](references/pdf/2507.15857.pdf) |
| `ye2025beyond` | Beyond Autoregression / MGDM (ICLR 2025) | **C1** | [notes](references/notes/ye2025beyond.md) · [pdf](references/pdf/2410.14157.pdf) |
| `muennighoff2023scaling` | Scaling Data-Constrained LMs (NeurIPS 2023) | **C2** — origin of R_D\* | [notes](references/notes/muennighoff2023scaling.md) · [pdf](references/pdf/2305.16264.pdf) |
| `zhu2025premise` | Premise Selection for a Lean Hammer | §1.1, §9 — the 43.0% bar | [notes](references/notes/zhu2025premise.md) · [pdf](references/pdf/2506.07477.pdf) |
| `wang2026diffusionproof` | Diffusion-Proof | §1.1, **C3** | [notes](references/notes/wang2026diffusionproof.md) · [pdf](references/pdf/2606.19315.pdf) |
| `leang2026pythagoras` | Pythagoras-Prover | §6 tactic masking, §2.2, **R8** | [notes](references/notes/leang2026pythagoras.md) · [pdf](references/pdf/2606.12594.pdf) |
| `sahoo2024mdlm` | MDLM (NeurIPS 2024) | §6 forward process, `1/t` NELBO | [notes](references/notes/sahoo2024mdlm.md) · [pdf](references/pdf/2406.07524.pdf) |
| `first2023baldur` | Baldur (ESEC/FSE 2023) | §6 repair — **bounds C3** | [notes](references/notes/first2023baldur.md) · [pdf](references/pdf/2303.04910.pdf) |
| `du2026a3` | A3: AR Models Rival Diffusion at ANY-ORDER Generation | **challenges C1/C2 and R4** | [notes](references/notes/du2026a3.md) · [pdf](references/pdf/2601.13228.pdf) |
| `vinyals2015pointer` | Pointer Networks (NeurIPS 2015) | §5.3 pointer head | [notes](references/notes/vinyals2015pointer.md) · [pdf](references/pdf/1506.03134.pdf) |
| `zaheer2017deepsets` | Deep Sets (NeurIPS 2017) | §5.1 invariance | [notes](references/notes/zaheer2017deepsets.md) · [pdf](references/pdf/1703.06114.pdf) |
| `lee2019settransformer` | Set Transformer (ICML 2019) | §5.1 mechanism + cost | [notes](references/notes/lee2019settransformer.md) · [pdf](references/pdf/1810.00825.pdf) |
| `karpukhin2020dpr` | Dense Passage Retrieval (EMNLP 2020) | §7.1 distractor tiers | [notes](references/notes/karpukhin2020dpr.md) · [pdf](references/pdf/2004.04906.pdf) |
| `robertson2009bm25` | BM25 and Beyond (FnTIR 2009) | §7.1 `retrieval-hard` | [notes](references/notes/robertson2009bm25.md) · *no pdf* |
| `yang2023leandojo` | LeanDojo / ReProver (NeurIPS 2023) | §1.1, §7.3 `novel_premises` | [notes](references/notes/yang2023leandojo.md) · [pdf](references/pdf/2306.15626.pdf) |
| `xin2025realprover` | REAL-Prover | §1.1 premise-conditioned AR | [notes](references/notes/xin2025realprover.md) · [pdf](references/pdf/2505.20613.pdf) |
| `ren2025deepseekproverv2` | DeepSeek-Prover-V2 | §9 scale context | [notes](references/notes/ren2025deepseekproverv2.md) · [pdf](references/pdf/2504.21801.pdf) |
| `hoffmann2022chinchilla` | Chinchilla (NeurIPS 2022) | §2.3 every optimal N | [notes](references/notes/hoffmann2022chinchilla.md) · [pdf](references/pdf/2203.15556.pdf) |
| `chowdhery2022palm` | PaLM (JMLR 2023) | §2.2 MFU definition | [notes](references/notes/chowdhery2022palm.md) · [pdf](references/pdf/2204.02311.pdf) |
| `chen2021codex` | Codex | §9 pass@k estimator | [notes](references/notes/chen2021codex.md) · [pdf](references/pdf/2107.03374.pdf) |
| `zhong2026parallelism` | Parallelism & Generation Order in MDLMs | §9 AFP/τ, **R5** | [notes](references/notes/zhong2026parallelism.md) · [pdf](references/pdf/2601.15593.pdf) |
| `arriola2025blockdiffusion` | Block Diffusion / BD3-LM (ICLR 2025) | §6 length, **R6/R8** | [notes](references/notes/arriola2025blockdiffusion.md) · [pdf](references/pdf/2503.09573.pdf) |
| `nie2025llada` | LLaDA | §6 sampling, **R10** | [notes](references/notes/nie2025llada.md) · [pdf](references/pdf/2502.09992.pdf) |
| `wu2025fastdllm` | Fast-dLLM | §6 parallel decoding | [notes](references/notes/wu2025fastdllm.md) · [pdf](references/pdf/2505.22618.pdf) |
| `wu2025fastdllmv2` | Fast-dLLM v2 | §1.1, **R11** | [notes](references/notes/wu2025fastdllmv2.md) · [pdf](references/pdf/2509.26328.pdf) |
| `sun2023difusco` | DIFUSCO (NeurIPS 2023) | §5.3 subset-selection precedent | [notes](references/notes/sun2023difusco.md) · [pdf](references/pdf/2302.08224.pdf) |
| `kapur2024syntaxtrees` | Diffusion On Syntax Trees | scale-up: typed denoising | [notes](references/notes/kapur2024syntaxtrees.md) · [pdf](references/pdf/2405.20519.pdf) |
| `shao2026constrained` | Constrained Code Generation with Discrete Diffusion | scale-up: constraints in the loop | [notes](references/notes/shao2026constrained.md) · [pdf](references/pdf/2605.16829.pdf) |
| `wu2021int` | INT (ICLR 2021) | §11 P5 saturation generator | [notes](references/notes/wu2021int.md) · [pdf](references/pdf/2007.02924.pdf) |


**Everything below Tier B is a POINTER, not a table.** `references/INDEX.md` is the complete index —
all 353 keys with their tiers, the coverage-by-claim matrix and provenance — and it is one read away.
The tables used to be duplicated here so a bib key could be resolved without opening a file; that
convenience cost ~17k tokens of every session's context, which is a bad trade against a grep. What
stays here is the spine above (the entries that substantiate C1/C2/C3 and the §9 machinery) and the
PROSE findings, which are the part a later stage would otherwise re-derive.

| tier | n | added | what it covers |
|---|---|---|---|
| **C** | 10 | 2026-08-01 | §10's uncited risk surface — R1–R4, R6, R7, R9 carried no citation at all |
| **E** | 6 | 2026-08-01 | the modules S7/S8 were writing; two of these changed what S7 had to measure |
| **F** | 5 | 2026-08-02 | the S7b substrate fork — universe rigidity, and the minted-globals precedent trail |
| **G.1** | 47 | 2026-08-03 | architecture: depth vs width, norm placement, the pointer head, cross-attention |
| **G.2** | 47 | 2026-08-03 | context length: positional schemes, packing, the `K`-slot encoder, attention sinks |
| **G.3** | 43 | 2026-08-03 | diffusion-LM hyperparameters: the `1/t` weight, masking granularity, samplers |
| **G.4** | 45 | 2026-08-03 | pretraining design: LR schedule, EMA, weight decay, optimiser, seeds |
| **G.5** | 16 | 2026-08-03 | scaling and the matched AR-vs-diffusion comparison — R4's methodology |
| **G.6** | 8 | 2026-08-07 | **architecture evolution — the macro-design axis**: residual-stream topology (HC → mHC → shipped at 32T tokens) and the small-model recipe two years on |
| **H** | 4 | 2026-08-11 | **the P12 RL/GFN sampler-policy surface** — the maintainer's four citations from the executive decision: the MDP/GRPO unmasking-policy precedent, the NP-hardness + attention-rule control arm, sampler-aware training at 7B, and a cs.CV CNN-probe mechanism precedent |
| **I** | 46 | 2026-08-17 | **graph tokenization and lossy graph embedding — the depth-`k` signature surface.** Five lanes: I.1 ATP/ITP term features and term indexing (10), I.2 neural formula-graph representations in ITP (9), I.3 graph tokenization for language models (10), I.4 lossy graph embedding and what depth-`k` cannot see (10), I.5 structure into a transformer and α-equivalence (7). Read `doc/signature-tokenization-literature.md`, not this row. **Nothing is adopted** and no number from it appears in `whitepaper.md` or `config/gates.toml` |

| **J** | 34 | 2026-08-17 | **the solution hunt — what could be BUILT, where Tier I asked what the literature IS.** Three lanes: J.1 Lean interaction and verification throughput (7) — Pantograph, proof-state snapshotting, miniCTX/NTP-TOOLKIT, LeanExplore, lean-smt, DSLean; J.2 constrained decoding for **masked diffusion** (11) — the 2025–26 CFG/automaton line plus its two adversarial entries; J.3 representation and the combinatorics (16) — structure-not-nominal dependent types, mathlib as a graph, e-graphs with binders, grammar-as-action-space, type-directed synthesis. Read `doc/integration-candidates.md`, not this row. **Nothing adopted**; ranked on technical merit, integration facts recorded but non-vetoing |
| **G.7** | 13 | 2026-08-09 | **hyperparameter search METHODOLOGY** — how to spend a fixed budget deciding among arms. The library had **zero** notes on random/Bayesian/multi-fidelity search, Hyperband/ASHA, PBT or budget allocation; this is what `plan/P14-tuning/` is grounded in |
| **K** | 19 | 2026-09-16 | **P17: `<pad>` overweight, measured learning rate, optimiser choice.** Four lanes — pad/eos in diffusion LMs, schedules under repetition, measurement instruments (noise scale, GSNR, edge-of-stability, SLQ), and optimisers (Muon, SAM). Read `doc/p16-literature.md`. **Nothing adopted** |
| **L** | 7 | 2026-09-17 | **the stochastic-to-classical LR phase transition** — Langevin/SDE models of SGD, edge-of-stability in the mini-batch setting, the noisy quadratic model. Read `doc/p17-langevin-eos-literature.md`. **Nothing adopted** |
| **M** | 3 | 2026-09-18 | **the catapult / large-LR phase surface** — added to test whether Phase 0c's collapse breakdown at `10 < m* <= 30` is `lewkowycz2020catapult`'s catapult phase or something new. Read `doc/p17-catapult.md`. **Nothing adopted** |
| **N** | 16 | 2026-09-18 | **the P17 round-2 review** — five lanes Tiers K/L/M left open: catapults from a MID-TRAINING checkpoint (all of Tier M is at initialisation), flatness-versus-generalisation (the catapult's advertised payoff), LR schedule laws, critical batch size and η/B, and anomalous diffusion (where `kunin2023limitingdynamics` measures SCMD's own `gammaD`, the same way, at 1.075–1.616). Plus two closures for sources `doc/p16-literature.md` was resting on without a bib key. Read `doc/p17-literature-round2.md`. **Nothing adopted** |

Tiers are provenance-of-addition, not citation status: a Tier B entry the whitepaper later cites
stays where it is.

**Tier I's four findings that bind on work already in the tree** — the full reading is
`doc/signature-tokenization-literature.md`, and these are the ones that change what a later session
should do rather than merely what it should cite.

- **The depth-k encoding SCMD ships is not the one the literature means.** `signature_keys.py`
  linearises Lean's `DiscrTree` conclusion key path and truncates it at depth *k*. The ATP line's
  depth-k object is a **multiset of length-3 term walks** (`jakubuv2017enigma`), the graph-learning
  line's is a **height-k subtree pattern per node** (`shervashidze2011wl`) — and
  `narayanan2017graph2vec` is explicit that a *d*-hop neighbourhood is not a *d*-prefix of a
  linearisation. A path prefix follows one branch; the others are a fan-out. Everything measured so
  far is about the prefix.
- **`star` is 65.305% of the key path and it is a *choice*, not a necessity.** Lean collapses every
  variable and ignored subterm to one symbol; `kaliszyk2012flyspeck` ran the four-arm experiment over
  a typed library and states what the coarsest arm loses — "the information that the variables in a
  particular subterm were (not) equal". `ivanov2018anonymouswalk` shows the cheap repair: record the
  *pattern of first occurrences* instead of deleting identity, and a bounded-radius subgraph is
  reconstructible exactly. Renumbering stars by first occurrence is a rendering change.
- **Anonymisation has a measured price and it is not small, but SCMD has already paid it.**
  `paliwal2019graphrepr` is the tier's one controlled ablation: variable blinding costs **12.6
  points** of proofs closed (49.95% → 37.36% at 12 hops), and it concludes human-chosen names should
  not be discarded. Four other entries recommend name-invariance. They are not in conflict — see
  `references/DISCREPANCIES.md` **I-1** — and the consequence for SCMD is that, slot names being
  randomised since 2026-08-01, *anything* recovering name-like signal is worth more here than in a
  named setting. The telescope is the untapped source: `signature_keys.json` counts 766,826 binders
  (263,696 of them `instImplicit`) and encodes none of them.
- **A channel the model routes around is a channel that costs tokens and buys nothing.**
  `zhang2026graphtokeneval` measures six graph-token LLMs whose graph tokens are present, attended
  to across layers, and *not used*. That is GAP-RUNS-016 in a different literature — 263,800 steps
  with `ptr_frac_gold = 0.0` in the store and nobody reading it. Any signature channel needs its own
  gold-control from step 1, pre-registered before the spend.

**Four of Tier I's candidates now have a MEASURED number, from outside this repo — read
`doc/graph-tokenizer-wl.md`, not this paragraph.** The `GraphTokennizer` spin-off
(`node1:/data/git/GraphTokennizer.git`, cloned at `~/GraphTokennizer`; its own 36-page report is
`doc/techreport/build/gtok-techreport.pdf` in that tree) ran the controlled ablation this tier could
not afford: 17 tokenizations of mathlib statements at the corpus_v2 pin, on **premise pointing at
K=16 with names stripped** — SCMD's pointer head in miniature — at 1.39M parameters, V=4096 rows for
every arm, equal steps, 3 seeds, paired evaluation on frozen slates, everything pre-registered
before the runs. **Nothing is adopted, no gate moves, and no number below is an `[m]` for SCMD**: the
task, the objective, the scale and the metric are all different from this project's. What it decides
is which candidate deserves GPU-days here.
- **C4, the telescope, is the largest positive effect measured** (+0.0414 MRR against conclusion-only
  keys on the in-distribution fold, z = +13.8, same sign 3/3; +0.0454 out of distribution). The
  tier's own reading — *"the cheapest unexploited signal SCMD has measured"* — is confirmed, and
  `signature_match.py`'s probe understated it.
- **C0 is a CHANNEL, not a representation.** Text plus the depth-8 key prefix beats text alone
  (+0.0105, z = +3.7, Holm-significant over three pre-registered contrasts); the keys *instead of*
  the text lose −0.0413. Keep the signature beside the slot, never in place of it.
- **C1, arity anonymisation, is refuted at that scale and should not be built here**: −0.0374
  in-distribution and −0.1093 on unseen premises (z = −31). This is `DISCREPANCIES.md` **I-1**
  resolved in `paliwal2019graphrepr`'s favour — with I-1's own distinction intact, since the arm
  abstracts CONSTANTS, not the randomised binder names S7b ships.
- **Every structural factor is a null at that scale** — token order, variable discipline (nominal vs
  de Bruijn vs first-occurrence), subterm sharing — while the NAME SCHEME is worth ≈+0.02 MRR on
  unseen premises across four independent structure-matched pairs. The signal is which constants a
  statement is about, not how the term is arranged.
- **The 1-WL question this file lists as nobody's published result is answered**: 1-WL colour
  multisets separate 99.10% of mathlib statements at height 0 — a bag of labels with no structure at
  all — rising only to 99.84% by height 3. The blind spots are cyclic and term DAGs are not. The
  same pass measures the pretty-printer as **non-injective**: 147 rendered strings carry more than
  one α-class (329 statements), all coercion cases.
 **Read `references/INDEX.md` before searching for a paper, and
`references/SOLUTIONS.md` before searching for a library** — four of this project's open problems
have no external solution because the work is already in-repo, and that file names the `file:line`.

**The Tier G prose below stays because it is what P4/P5 would otherwise re-derive.** The tables it
refers to now live in `INDEX.md`.

**Tier G — the P4/P5 build surface, added 2026-08-03 in three passes.** **198 entries** on
architecture, context length, diffusion-LM hyperparameters, pretraining design and the matched
AR-vs-diffusion comparison — the four surfaces P4/P5 must decide and the library had almost nothing
on. The first pass was 81 entries (822 fragments, 0 unreproducible after seven withdrawals,
`DISCREPANCIES.md`); the second added **64** against the questions the first left open, with **0
withdrawals**; the third added **54** (16 architecture, 13 context, 13 diffusion, 12 pretraining;
583 fragments, 0 unreproducible, 0 withdrawals) against the questions the second left numbered.
Per lane the tier is now G.1 47, G.2 47, G.3 43, G.4 45, G.5 16, **G.6 8**, **G.7 13**, and the
library is **269**.
**Every note records the scale a recipe was validated at**; most of this literature is decoder-only
AR at ≥1B on single-pass data, and SCMD is none of those.

**Two of the third pass's entries are `NO_PDF`** — `huang2020tfixup` (PMLR only) and
`wang2021posbert` (ICLR 2021; every OpenReview endpoint now answers HTTP 403, and the note carries
the Wayback Machine command that recovers the PDF). A `NO_PDF` entry is outside
`test_refs_quotes.py`'s reach, so its quotes are checked once by hand and never again — the standing
cost of the row, and the reason there are only twelve in 353.

**Four things the second pass settled that P4 must not re-derive.** (1) **SCMD is too shallow, and
it is not a decoder-only artifact** — `raffel2020t5` Table 2 is +1.93 GLUE for depth at equal
parameters *under a denoising objective*, `tay2022scale`'s encoder-only-scaled `Small 32EL` (143M)
beats the 1.6× larger 223M `Base` downstream (AVG 79.81 vs 79.16) **on the worse pre-training loss
of the two** (Ppl(C4) −1.897 vs −1.752), and `turc2019wellread` reproduces it in bidirectional
masked LMs at pilot size. That perplexity inversion is independent corroboration of R4: selecting
SCMD's architecture on validation NELBO picks the wrong model. **The second pass wrote "the worst
pre-training perplexity in the table" and that is false** — Table 4's `Ppl (C4)` column is a log
likelihood, and `Small` (−2.021) and `Mini-8L` (−2.056) are both below 32EL. The inversion is
real; the superlative was not. Corrected 2026-08-03 by the third pass's review.

**And the depth claim has two dissents, not one.** Cramming's is explicable by its wall-clock cap.
`narang2021modifications`'s is not, and it is the closest setting in the lane — a 223M
encoder-decoder under span-corruption denoising, iso-parameter, **five seeds** — where depth 6→24L
spans **0.026 nats, non-monotone**, against 0.049 nats from a single activation change. Treat it as
the null hypothesis for any depth change, not as a footnote to (1). (2) **The encoder must not be built as a 5,248-token sequence with a boolean
mask** — live score density is 1.547%, the mask is 27.5 MB/example re-read every layer, and
`dong2024flexattention` measures 5.49–8.00× for a `BlockMask` over itemized-mask SDPA. Use a
`(B·K, Lp)` reshape; check this *before* model size if the re-pinned ms/step comes back large.
**The third pass corrected this to "reshape", not "reshape *or* `flex_attention`"** — and the
correction is arithmetic, re-derived 2026-08-03. `Lp = 80` does not divide FlexAttention's default
`BLOCK_SIZE = 128`, so no block aligns to a slot: a `BlockMask` computes 105 of 1,681 blocks and
recovers **16.01× of the 64.65× ideal, with 75.2% of the scores it does compute dead.** Dropping to
`BLOCK_SIZE = 32` recovers 48.03×, still short. The reshape gets the full 64.65× because the slot
boundary becomes a batch boundary. The 5.49–8.00× figure is also measured on alibi/sliding-window/
prefix-LM rather than a document mask, so it was never the right number for this shape. (3) **LayerNorm vs RMSNorm is settled** — five independent nulls, ModernBERT
choosing LayerNorm for kernel availability. (4) **`warmup = 2,000` and `β2 = 0.95` are internally
inconsistent by 50×**: `ma2021warmup`'s `2/(1−β2)` returns 40 at 0.95 and 2,000 at 0.999, so the two
values come from different recipes. Decide which, at P4, in the commit that re-pins
`[S9.thresholds]`.

**Tier G.6 — the macro-design axis, added 2026-08-07, because the 198 entries above vary what
happens INSIDE a block and nothing varied the topology between blocks.** That is where architecture
practice moved between 2024 and 2026, and the lane is one lineage: DenseFormer (2024) → HC (ICLR
2025) → MUDDFormer (ICML 2025) → mHC (DeepSeek, Dec 2025) → shipped in DeepSeek-V4 at >32T tokens.
**Five things to internalise before anyone prices this for SCMD.**

- **`n = 1` is WORSE than a plain residual connection** — `zhu2025hyperconnections` Table 1, 2.822
  against 2.811 V2 loss at OLMo-1B/500B tokens. The mechanism is the **width** of the residual
  stream, not the learnability of its coefficients, so there is no cheap version that keeps one
  stream and learns its weights. `n = 4` is the optimum and `n = 8` buys 0.002 nats, so the axis
  saturates early — which is the measured answer to `dandachi2026gomhc`'s "a new scaling dimension".
- **"Overhead is negligible" is a FLOP claim and the axis that binds is MEMORY TRAFFIC.**
  `DISCREPANCIES.md` **G-11**: HC's own §4 says negligible; `xie2025mhc` §3.2, running the same
  mechanism at 27B, measures I/O ~`n×` per residual layer, retained activations "often necessitating
  gradient checkpointing", and **6.7% wall-clock at `n = 4` — after** TileLang fused kernels,
  selective recomputation and DualPipe overlap. Read 6.7% as a floor, not a quote. This is the GPU
  KB's own finding-23 confusion arriving from the literature: price memory separately from FLOPs.
- **This is the "MoE-like" axis, and the framing is `xie2025mhc` §2's**: MoE is sparse capacity on
  the *micro* axis (inside the block, FFN → experts); residual-stream widening is capacity on the
  *macro* axis (between blocks). They are **orthogonal** — every mHC arm is an MoE model with mHC on
  top, and HC's headline is an OLMoE arm. It matters here because SCMD **cannot** spend the MoE
  trick (routing at 47M buys nothing one card can use, and `[S17]`'s matched-pair rule would have to
  match a router across both arms) while the macro axis is open to it.
- **Every refereed empirical arm in the lane is 405M–27B, single-pass, decoder-only, AR.** SCMD is
  47M/145M, ~100 epochs over 21.2M tokens, encoder-decoder, masked-diffusion, pointer head. The one
  claim made about the **data-constrained** regime is `pagliardini2024denseformer`'s (better
  performance at the same data and similar parameters), and it is also the cheapest member — DWA
  re-reads activations backprop already retains, so **no new activation memory**, against HC's
  fourfold stream. The one reaching lowest is `xiao2025muddformer` (405M on 7B tokens, **0.23%
  parameters and 0.4% computation** for 1.8×–2.4× compute-equivalence).
- **MobileLLM did not reverse itself on depth, and this is the trap in reading its successor.**
  `zhao2026mobilellmr1` ships **15 layers at 140M** where `liu2024mobilellm` ships 30 and calls ~30
  optimal. The cause is the tokenizer: the LLaMA-3.2 **128k** vocabulary against 32k puts **52.6% of
  the model in the tied embedding [d]**, halving the body left to be deep with at a comparable
  budget per layer. **SCMD's ms16k puts 17.8% (pilot) / 8.7% (main) there [d]**, so the 2024 depth
  evidence applies to SCMD *more* than to the successor model, not less — and `tao2024scalingvocab`
  already says the data-constrained vocabulary optimum moves *down*, 16K → 10K.

**Nothing in G.6 is adopted and the tier proposes nothing** — per `doc/techreport/`'s framing rule,
architecture proposals are the maintainer's, and no number from this tier appears in
`whitepaper.md` or `config/gates.toml`. Two of its eight entries are unrefereed preprints held only
for a parameterisation cost menu, flagged in their own notes and in G-11.


## Citation hygiene

**All post-cutoff arXiv IDs in this project are real and verified — do not re-litigate them.**
`2606.19315`, `2606.12594`, `2605.16829`, `2601.15593`, `2601.13228` were each fetched and confirmed on
2026-07-29; `2606.01026`, `2606.16700` and `2509.01025` on **2026-08-01**, each with its PDF title page
checked against the expected title. **Tier D repos are pinned by commit and are not dependencies** —
read them at the stage `INDEX.md` names; never import or vendor them.
Nothing in the whitepaper's bibliography is fabricated, and every load-bearing number
(43.0%, R_D\* 513/32, 6M/303M/13B, `C_crit ≈ 192·U^2.174`) was checked against the archived PDF **by
a human reading it**. **"Confirmed verbatim" was too strong and is corrected here (2026-08-09):** of
those four, only **43.0%** sits inside a fragment `test_refs_quotes.py` mechanically checks. `2.174`
and `1.956` are in the note and in no checked fragment, and `R_D* 513` is a *derivation*
(`prabhudesai2025diffusion.md:14` shows the arithmetic). The cause is structural and is not a
defect: `NON_PROSE` splits a quote on `^ × · − ∝`, and `MIN_FRAGMENT = 24` drops the pieces, so **a
formula is never checked** — 0 of 2,191 checked fragments carry superscript structure. That means no
false verifications, which is the property that matters; it also means the guarantee covers prose,
not maths. `references/OPEN.md` **R-9**.

**Prefer `references/pdf/` over re-searching — but `pdftotext` cannot read the maths, and 44 of the
250 archived PDFs prove it.** The audit found that a web-retrieved summary misreported
`prabhudesai2025diffusion`'s critical-compute fit as `2.12×10^15 · U^2.174` (actual:
`2.12×10^1.956 · U^2.174`), which made a correct constant look 13 orders of magnitude wrong. **The
same ambiguity is in our own text layer**: `pdftotext` renders that line `2.12 × 101.956 · U 2.174`,
superscript flattened and digits concatenated. Measured 2026-08-09, **44 of 250 PDFs recover ZERO
Greek characters** despite 23k–191k characters of text (54 more recover under ten); `pdffonts` shows
the affected files embed a maths font with a **Builtin** encoding. Quotes in `notes/` are reproducible
with `pdftotext -q references/pdf/<id>.pdf - | grep -n '<phrase>'` **for prose**; for a formula, use
the pixel path in `references/SOLUTIONS.md` — `~/LeanAI/math-landscape/pdf_latex.py`, whose own
measurement is 12/12 formulas against `pdftotext`'s 1/12, and note that **`marker` without
`--force_ocr` reproduces the damage verbatim** because it too trusts the text layer.

**When editing `whitepaper.md`:**
- Never alter a figure marked **[m]** — those are this repo's own measurements of mathlib/`node1` and
  are not externally verifiable. **[d]** marks derived quantities; show the derivation.
- Cite by bib key inline (e.g. `` `sahoo2024mdlm` ``) and add a row to Appendix B.
- New external claims need a note file in `references/notes/` with a verbatim quote, not a paraphrase.

**Open items from the audit** (`references/DISCREPANCIES.md`, "Unsourced risks"): ten design risks
surfaced from the sources. Four were added to §10 as **R8–R11** (length-driven diffusion instability,
pointer/vocab logit competition, `<pad>` early termination, cheap AR→diffusion adaptation). The
remaining six are logged but not applied — notably that `C_crit` is a validation-loss crossover while
R4's gate is pass@1, and that C2's repetition tolerance was fitted on natural language rather than
Lean.
