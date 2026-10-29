# A v5e pilot with an enhanced ambient theory — the `foundation` arm (X-062)

> *Analysis, not evidence. A design for a run that has not happened. Nothing here moves a
> `config/gates.toml` threshold, edits an `[m]` figure, or emits a report. Every figure names the
> artifact or script it was reduced from.* Written 2026-10-10 by the orchestrator session, after
> the maintainer asked for "a new corpus v5e pilot training with an enhanced ambiant theory".
> **Designed before [S43f]'s D7 is read** (its `score-headline/` is due Sun 2026-10-11), so nothing
> below is a reaction to that result.

## 0 · Caveats first

1. **The list is not this document's.** The maintainer gave the selection of the foundation list
   (≤ ~500 constants) and the hand study on whether foundation tokens show a statement to the v5e
   program session (V5f, `bridge-1173ca`) on 2026-10-10. This design consumes that list as an
   **input frozen by sha before launch**. §6 records the orchestrator's candidate tiers only as
   material for V5f, not as a choice.
2. **A core token shows no statement.** On v5e, a core constant is a bare embedding row
   (`scmd/data/view/core.py:108`). It is removed from gold, distractors and context
   (`scmd/data/view/assemble2.py:154, 247-270`). So this arm tests **fixed identity without
   meaning**: the model can name `Eq`, but is never shown what `Eq` is except through the rows
   that use it. The statement-showing variant is arm B (§7) and waits for the hand study.
3. **"Ambient" here means the v5e mechanism, not v6a's.** The maintainer's ruling puts the
   foundation "as static tokens in the AMBIENT", which is v6a's Article 2 declared list. On v5e the
   only static-token mechanism is the D7 core (`n_core` vocabulary rows, writable anywhere, never a
   slot). It is the same effect for the model, but a different code path. A v5e result transfers
   to v6a as evidence about static foundation tokens, not as a measurement of v6a's ambient.
4. **One knob, and it is not tiny.** The arm moves the core list from empty to N ≤ 500. That also
   moves `V_out` (2,560 → 2,560 + N) and so the pointer share of the output. `[S43f]`'s three arms
   accept the same coupling (`scmd/model/scmd.py:687-691`), and R9's band is each arm's own figure.
5. **The answer is scoped** to pilot-40M, 100 epochs, view `545a1e67…`, cst2k, and this objective
   (§3). It says nothing about main-150M, a v6a corpus, or a shorter budget. `[S37]`'s inversion
   between 8 and 100 epochs is why the horizon is part of the question.

## 1 · Question

**Does a static foundation core, chosen for identifiability rather than frequency, raise verified
pass@32 on the ambient floor's complement over `none` at the same seed, at 100 epochs?** Both
answers are useful:
- **Yes:** v6a's ambient foundation has pilot-scale support, and the hand study (arm B) is worth
  running.
- **No:** handle-only relational identity already carries what a fixed name would add at this
  scale, and the foundation should be justified on other grounds (Init targets, v6a's
  constitution) or reconsidered.

## 2 · Mechanism (why the expected sign is positive)

Measured on the train split of view `545a1e67…` (169,408 rows); the scripts are in
`/data/scmd/scratch/v5e/init-feas/orch-scripts/`:
- **No constant has a fixed identity under `none`.** Every constant is a per-load handle, so
  "grounded" (named, or reaching a named constant) is **0%** of hole uses (`grounding.py`).
- **The foundation is what proofs take apart without naming.** 44.4% of rows use a constructor,
  recursor or `casesOn` in their elaborated term, and only 5.9% show all of them as holes. The
  types destructured invisibly are `Eq` (49,534 uses), `Exists` (27,972), `And` (20,758), `Iff`,
  `Or`, `Prod`, `HEq`, `Subtype`, `Bool`, `List`, `Nat` … (`construction_visibility.py`). These
  constants can never be presented through dependencies, so only a static identity reaches them.
- **Frequency cores ground less than a foundation core would.** `top100` grounds 22.3% and
  `lean_core` 44.3% of hole uses through types. A ≤500 list built from the kernel layer, the core
  logic types and type-roots reaches ~0.99 (`grounding.py`: 778 roots → 0.997; the top 300 roots
  alone → 0.985).
- **Counter-evidence to weigh.** `none` already reaches pass@128 0.135–0.141 on the complement with
  zero anchors (`score-arm/none.seed{1,2}.epoch100.json`). And "grounded" is necessary, not
  sufficient, for identifiability.

**Prediction, written before the run:** a positive paired gain at pass@32 on both seeds, larger
than `top100`'s. The size is not predicted: no prior measurement prices identity against pass@k.
If D7 picks `none` on Sunday, this prediction is not withdrawn; the foundation arm differs from both
frequency cores in what it anchors.

## 3 · The arm, the comparator, the horizon

| field | value |
|---|---|
| **arm** | `foundation`: `configs/pilot40m-v5e-foundation.toml` = `include = "pilot40m-v5e.toml"` + `model_tier = "pilot_v5e_foundation"`, whose `ScmdConfig` differs from `PILOT_V5E` in `n_core = N` alone (N = length of the frozen list, ≤ 500) |
| **core list** | `config/views/cores/foundation.json`, format `scmd-view-core/1`, `arm = "foundation"`, `source.database_id = 0b031c70…` (the view's; `resolve_arm` refuses another, `scmd/train/v5e.py:264`), names + `decl_uid`, recipe written in |
| **comparator** | **[S43f]'s `none` runs, reused**: `s43f-none-s1` / `s43f-none-s2`, config hashes **`9b093f6cf1e2369f…` / `2a5adb6e35b32cb1…`**, re-derived by `RunSpec.load("configs/pilot40m-v5e-none.toml", ["seed=N"]).config_hash()` at `4e68c2c` on 2026-10-10. No new control run is spent. |
| **seeds** | 1 and 2, the same seeds as the comparator |
| **horizon** | 100 epochs × 2,523 steps = 252,300 steps, checkpoints at epochs 16 / 50 / 100, the full cosine, as `[S43f]` |
| **code** | Training code identical to the comparator's: `scmd/` and `configs/` unchanged except the arm registration (§5). Any other diff voids the reuse (§4). |

## 4 · Scoring key, and what makes it unreadable

**Primary:** `[S43f]`'s decision rule applied verbatim with `arms = ["none", "foundation"]`. That
is the paired pass@32 gain on the floor's complement (the 881 targets the 15-tactic battery misses,
`floor/floor.json`), per seed and as a two-seed mean with the bootstrap interval `[S43f]` pins. It
is read from a new stanza `[S43g]` that copies `[S43f]`'s decision keys by reference.
**Reported beside it:** pass@128 and pass@1 on the complement and on all 1,000 targets; the
epoch-16 pointer-emission stop clause; held-out loss by `v5e_heldout_loss.py` under design
`fd0008d6b81ea963` (the same 33 epochs as the six `[S43f]` curves); and, for context only, the
`lean_core`/`top100` gains from `[S43f]`.

**The comparison is NOT read at all if:**
1. **Code drift.** The foundation runs' code differs from the comparator's in anything beyond the
   arm registration. Check: `git diff 85c2523..<launch> -- scmd/ configs/` lists only the four §5
   files. Otherwise a fresh `none` pair must be trained.
2. **Draws on a different card, batch or environment than `none`'s group.** GAP-M7-008 keeps every
   pairing card-internal, and `none`'s epoch-100 groups were drawn at batch 32 in `scmd-t211`:
   seed 1 on **node1**, seed 2 on **ws-rtx4090**. The foundation arm's epoch-100 draws must use the
   same cards, batch and env, and `v5e-score`'s `eval.s43f_draw_host` check must pass across both
   campaigns.
3. **An unfrozen list.** The core list's sha is not in `[S43g]` before the first training step.
4. **An unreadable control.** Any `[S43f]` validity row fails for `none` (unverified fraction,
   verdict conflicts, draws_min). The control is then unusable as well.
5. **Stop clause.** The epoch-16 pointer-emission ratio falls below `[S43f]`'s bound for the new
   arm. This is reported, and is not read as a pass.

## 5 · Readiness — CODE PARTIAL, and the plan

**What exists (verified 2026-10-10):**
- The assembly substitutes core tokens for any listed constant (`assemble2.py:333`).
- `resolve_arm` checks the list against `n_core` and `database_id` (`v5e.py:238-268`).
- The draw, verify, floor and score pipeline exists and is generic over arms (`v5e_score.py:166`).
- `v5e_heldout_loss.py` scores the held-out loss.
- The comparator's runs, draws and verdicts exist, and its config hash re-derives.

**What is missing (four small commits, in order):**
1. **Inert.** Add `"foundation"` to `ARMS` (`core.py:26`), `"pilot_v5e_foundation": "foundation"`
   to `ARM_OF_TIER` (`v5e.py:66`), and `PILOT_V5E_FOUNDATION = replace(PILOT_V5E, n_core=N)` to
   the tier table (`scmd.py:747`). Tests: the three existing tiers' configs and hashes are
   byte-identical before and after, and `none`'s two run hashes still re-derive to the values in §3.
   No run.
2. **Reachable.** `configs/pilot40m-v5e-foundation.toml` plus the frozen
   `config/views/cores/foundation.json` from V5f. `resolve_arm` resolves every name and `decl_uid`
   against the view with zero misses, a 2-step `--steps` smoke trains, and R9 at construction is
   recorded for the new tier.
3. **Readable.** `v5e_cli._gate()` takes a stage id (today it hard-codes `"S43f"`, `v5e_cli.py:49`),
   and `[S43g]` lands in `config/gates.toml` with `arms = ["none", "foundation"]`, `seeds = [1, 2]`,
   the list sha, and the `[S43f]` decision keys by reference. The scoring campaign
   `data/s43g_v1/` holds the foundation arm's draws and verdicts, plus **links** to `none`'s
   epoch-100 draws, verdicts and floor in `data/s43f_v1/` (write-once, never copied over).
4. **Measured inert.** Re-run `v5e-score` on `[S43f]`'s campaign through the generalised `_gate()`
   and show `score-headline/` is byte-identical. Only then is a `[S43g]` score a measurement of
   the arm.

## 6 · Cost, placement, schedule

- **Training:** 2 runs. Price from measured wall-clock, not ms/step: `[S43f]`'s runs took
  **2.30–2.82 days** each, including resumes (`doc/s43f-report-2026-10-10.md` §1.1). The core rows
  add +256,000 parameters at N = 500 (0.54%), and the step time should be unchanged at that size.
  `timeout_s` = 4 days (345,600 s), plus the `-r3`-style resume guard. The 46.8 h limits of
  `[S43f]`'s queues were the failure to avoid (X-043).
- **Placement:**
  - Train on **ws-rtx5080-third** GPU0 and GPU1. Both are idle now, and training may go anywhere,
    because a loss is not card-bound.
  - The epoch-100 draws go to **node1** (seed 1) and **ws-rtx4090** (seed 2). Rule 2 of §4 forces
    this; both cards are free after [S43f]'s draws (Sun ~11:30Z / ~20:30Z).
  - Interim epoch-16/50 draws may go to the top 5080s at batch 16, matching `[S43f]`'s interim
    groups.
- **Draws and verification:** 160,000 candidates per seed at 0.17–0.19 s ≈ 8 h on a 4090, plus
  ~40 min of verification each (measured on `none` s2: 29.9 min for 72,597 distinct candidates at
  4 workers).
- **Earliest result:** list frozen + 4 commits (~1 day) + training (~2.5 days) + draws and
  verification (~9 h), so about 4 days after V5f delivers the list.

## 7 · Arm B, the statement-showing foundation (not designed here)

The hand study decides whether a foundation token should carry a statement. For an inductive
type, the study must choose between its type (for a class, an uninformative `Type u → Type u`) and
its constructor fields, which is where the meaning lives. A foundation token that shows its fields
needs new assembly code: today a core constant has no slot and no rendering. Arm B is the
`foundation` list with that presentation, paired against arm A, so the second comparison isolates
"meaning shown" from "identity fixed". Design it once the hand study lands.

## 8 · Decisions that are the maintainer's

1. **N, and the list:** V5f's selection under the ≤ ~500 cap. This design takes whatever list is
   frozen.
2. **Who implements §5:** V5f, as owner of the v5e program and the list, or the orchestrator.
3. **Order against [S43f]:** launch before or after D7 is read on Sunday. Before is cleaner, since
   nothing reacts to the result. After lets a D7 = `lean_core` or `top100` outcome change the
   question (e.g. foundation ∪ the winner).
4. **Interim draws:** whether the epoch-16/50 groups are drawn at all. They are report-only, and
   they cost the top 5080s about 10 h per group.

## 9 · Handoff to the main orchestrator (2026-10-11)

This session's only remaining concern is this design. It is handed off whole; the orchestrator owns
placement and launch, and V5f owns the list. What exists:

| artifact | state |
|---|---|
| this spec | committed on `orch/v5e-foundation-pilot` (from `corpus/v5e` `4e68c2c`) |
| register row | **X-062**, `plan/EXPERIMENTS.md` "Other campaigns", **CODE PARTIAL**; `backlog.py` invariants hold |
| training queues | `plan/queue/2026-10-11-third-gpu{0,1}-s43g-foundation-seed{1,2}.toml`, **HELD by guard** `file_exists:/home/jiaming/scmd/pm/s43g-foundation.signed`; `scmd.pm.supervisor check` reports `BLOCK … (absent)` and "nothing would start right now" (verified 2026-10-11) |

**A trap found while writing them:** `scmd.pm.supervisor check` does **not** refuse a queue whose
`--config` file is missing. It reported "first to start" for a config that does not exist, so a
config-less queue would launch and fail at run time. HELD therefore lives in the guard, not in the
check.

**The order of operations for whoever picks this up:**
1. V5f freezes `config/views/cores/foundation.json` (≤ ~500, `source.database_id = 0b031c70…`).
2. Commits 1–4 of §5 land (inert → reachable → readable → measured inert), and `[S43g]` carries the
   list sha.
3. Push that code to `ws-rtx5080-third`'s `~/LeanDLLM-v5e` (`tools/v5e_fleet_sync.sh push`), only
   while no run trains from that checkout.
4. Create the sign-off marker on the box. The queues start, at 4 days `timeout_s` each, with a
   resume guard beside them.
5. At each run's end, draw the epoch-100 group on **node1** (seed 1) or **ws-rtx4090** (seed 2) at
   batch 32 in `scmd-t211`, then verify and score `[S43g]` against `none`'s reused groups (§4).

**Open decisions (§8):** the list (V5f), who implements §5, launch before or after `[S43f]`'s D7,
and whether to draw the interim groups.

## 10 · Implementation status (2026-10-11) and the draft `[S43g]`

Branch `orch/v5e-foundation-pilot`. Each commit ran the full `unit` tier green:

| commit | what | `unit` |
|---|---|---|
| `64094b4` | **1 inert**: `PILOT_V5E_FOUNDATION` (differs from `PILOT_V5E` in `n_core` alone), `ARM_OF_TIER["pilot_v5e_foundation"] = "foundation"`, its throughput pin. `n_core = 500` is a **placeholder** that `resolve_arm` refuses for any other list length (the `lean_core` precedent). `core.ARMS` is untouched, because it is the set of lists *built* from the train split. The test pins **all six `[S43f]` run hashes** to their recorded values. | 4,911 passed |
| `0b548e5` | **2 reachable**: `configs/pilot40m-v5e-foundation.toml`. Its resolved config equals `none`'s except `run.tier` and `run.model_tier`. It pins view `545a1e67…` (161,461 rows) and is admitted by **no host**, because placement is the orchestrator's. | 4,914 passed |
| `89a3d66` | **3 readable**: `v5e-draw`/`v5e-ptr`/`v5e-score` take `--stage` (default `S43f`). An absent stanza is **refused**, where it would otherwise fall back to node1 alone and score against no rule. Under a non-default stage the scorer's `eval.s43f_*`/`train.s43f_*` keys are renamed to that stage's. | 4,918 passed |
| (this commit) | **4 measured inert**: see below | — |

**Measured inert (2026-10-11).** `v5e-score` ran on the live `[S43f]` campaign
(`/data/scmd/data/s43f_v1`, 2 of 6 epoch-100 arms verified at the time) with the **old** code
(`4e68c2c`, `~/LeanDLLM-v5e-train`) and the **new** code (commit 3, default stage). The outputs are
**byte-identical**: `measurements.json` (9,290 bytes, sha256 `0c4ed3b57aecaafe…`), `per_target.jsonl`
(368,248 bytes) and `SUMMARY.json`. Both exited 1 for the same reason: the campaign is incomplete,
so its validity rows fail by design. Artifacts are in `/data/scmd/scratch/v5e/x062-inert/{old,new}/`.

**Owed at the list freeze, not before** (each needs the frozen list, which the placeholder refuses
by design):
1. Set `V5E_FOUNDATION_N_CORE` to the list's length.
2. `resolve_arm` against the real view with zero misses.
3. A 2-step training smoke on third.
4. R9 at construction for the new tier.
5. Admit `pilot40m-v5e-foundation` in third's host files. This is placement, so it's the
   orchestrator's act.

### The draft `[S43g]`, for the maintainer's signature (NOT in `config/gates.toml`)

`[S43f]` was signed by the maintainer, so `[S43g]` is drafted here and lands only when signed, with
the list sha filled in. It copies `[S43f]`'s keys **except where copying would break the pairing**:

```toml
[S43g]
title = "X-062: the v5e foundation arm — a static core chosen for identifiability, paired against [S43f]'s reused none runs"
required_tiers = ["unit", "cpu", "lean", "measure"]
required_measurements = [ "<[S43f]'s list, renamed eval.s43g_* / train.s43g_*, arms none+foundation>" ]

[S43g.thresholds]
arms = ["none", "foundation"]          # none is [S43f]'s runs, REUSED (hashes pinned by test)
seeds = [1, 2]
epochs = 100                           # FIXED: no fallback (see the note below)
checkpoint_epochs = [16, 50, 100]
foundation_list = "config/views/cores/foundation.json"
foundation_list_sha256 = "75d181d1be4346c486b5eb73a1282f2d10d16fbc0ede9b6618c39d0de2f1d1fc"  # 5410604
foundation_n_core = 401                # the list's length = V5E_FOUNDATION_N_CORE (c3b4fe8)
comparator_runs = ["s43f-none-s1", "s43f-none-s2"]
comparator_config_hashes = ["9b093f6cf1e2369f…", "2a5adb6e35b32cb1…"]
# copied from [S43f] unchanged:
population_fixture = "tests/fixtures/eval_populations_v5e.json"
test1000_population_sha = "6d09b412fe4ad3ac2a2317cc31de2eb6dc1abf0f33c8d30e84d4c7b10b5c4fc5"
population_seed = 20261004
draws_per_target = 160
draws_per_target_interim = 64
draws_min = 33
draws_min_pass128 = 129
sampler = "ConfidenceSampler"
sampler_steps = 32
sampler_temperature = 0.7
draw_batch = 32                        # NEW: the batch [S43f]'s none groups were drawn at (ruled 2026-10-10)
draw_hosts = ["node1", "jiaming-US-Desktop-Infinite-RS"]   # NARROWED: none's epoch-100 groups' cards
unverified_frac_max = 0.01
verdict_conflicts_max = 0
pointer_emission_ratio_epoch16_min = 0.5
decision_resamples = 10000
decision_ci = 0.95
decision_seed = 20261004
deps_removed_ratio_report_only = true
nelbo_report_only = true
```

**Three deliberate departures from `[S43f]`:**
1. **No `fallback_if_days_per_run_gt` / `epochs_fallback`.** `[S43f]`'s rule (more than 2.4 days on
   a 5080 → 60 epochs) would fire on third, whose `[S43f]` runs measured 2.37–2.82 days. The
   foundation arm would then train 60 epochs against a 100-epoch comparator, and the pairing would
   be void. Epochs are fixed at 100.
2. **`draw_batch = 32` is pinned, and `draw_hosts` narrows to the two 4090s that drew `none`'s
   epoch-100 groups.** Both keep the comparison card-internal (GAP-M7-008).
3. **`arms` has two entries.** `lean_core`/`top100` are read from `[S43f]` for context only, never
   re-scored here.


## 11 · The freeze (2026-10-11)

**The list.** V5f froze `config/views/cores/foundation.json` at `5410604`
(sha256 `75d181d1be4346c486b5eb73a1282f2d10d16fbc0ede9b6618c39d0de2f1d1fc`). It is v6a's ambient list
`ambient-v3-lean4`: 500 lean4 constants, no theorems, no `Lean.*` meta, constructors and recursors
included, closed under type references. It is restricted to the **401** this view knows. The 99
dropped constants occur in no row and are listed in
`/data/scmd/scratch/v5e/init-feas/ambient/foundation.dropped.txt`. 71 of the 401 occur only on the
test or context side, never as a train hole: their rows are carried and never trained on.

**The freeze commit `c3b4fe8`:** `V5E_FOUNDATION_N_CORE` 500 → 401; the full `unit` tier passed
(4,918).

**Measured after the freeze:**

| check | result |
|---|---|
| `resolve_arm` against view `545a1e67…` (eval/train source path, node1) | **0 unresolved** of 401, `n_core` 401, `V_out` 2,961, `core_sha256` = the frozen file's, `view_code_same` True |
| 2-step training smoke (ws-rtx5080-third GPU1, scratch clone `~/scmd/scratch/x062-smoke` at `c3b4fe8`, host file admitting the tier **in the clone only**) | rc 0, 2 steps logged, 300 s wall (compile included). The start event records `arm = foundation` and the frozen sha. `ptr_frac_gold` 0.030 → 0.040 from step 1, so the pointer labels are read |
| R9 at construction (seed 1, the tier's own calibration) | pointer mass **0.04146** vs exchangeable **0.04144** (1.000×), band [0.02072, 0.08287]: **in band**. `none` at the same seed: 0.04765 vs 0.04762 (1.001×) |

**What this list can test, measured.** It is a **Lean 4 foundation** (kernel, core logic, Init
types), as the maintainer ruled ("the ambient must contain Core"). Against the train holes it:
- names **10.1%** of uses directly;
- grounds **46.3%** through a constant's own type (50.0% via the whole type cone);
- grounds **96.6%** once definitions and constructor fields are followed.

A v5e slot shows types only, and a core token shows nothing, so at training time this arm anchors
roughly the Lean 4 half of what the model handles. Mathlib's class forest (`Set`, `CommRing`,
`TopologicalSpace`…) stays anonymous handles. So:
- **a gain** reads as "fixed identity for the Lean 4 foundation helps";
- **a null** does not refute anchoring in general, only this anchor set under type-only
  presentation.

The ~99% types-only list in §2 included Mathlib's roots, and is a different arm.

**What remains:** the maintainer's signature on `[S43g]` (now carrying the sha and `n_core`), the
orchestrator's host admission and push to third (it waits for this commit), and the sign-off marker.
