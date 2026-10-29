# corpus v6a — the v6 training view (option C): build record, 2026-10-19

Status: IN PROGRESS (WP-A of `doc/v6-gen1-implementation-2026-10-19.md`; branch `v6/wp-a-view`). Each
section is written by the commit that ran its step, with the command, its wall-clock and its peak RSS
from `/usr/bin/time -v`. Logs: `/data/scmd/scratch/v6/view/logs/`. Database: the v6a release
`/data/scmd-bench/releases/v6a-59a84fd0825ec6e1` (scmdb/5, `59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272`).
Specification: `doc/v6-gen1-briefs/M2-view-port.md`.

The pipeline scripts as run are under `doc/v6-view-build-2026-10-19/pipelines/`. Every heavy step runs as
`systemd-run --user --scope -p MemoryMax=40G nice -n 10 ionice -c2 -n7 taskset -c 12-31 env
OMP_NUM_THREADS=4 PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES= /usr/bin/time -v -o <step>.time
~/miniconda3/envs/scmd/bin/python -m scmd.data.view.cli2 …` from the worktree
`/home/maxbrain/LeanDLLM-v6-wp-a-view` (CPUs 0–11 are another build's).

## 0. The token table (`scmd-probe tokens`, v4.34.0)

Not re-run here: the lead session ran it at the v6a pin on 2026-10-07
(`/data/scmd/scratch/lead-scmd/keywords/v6a/tokens.json`; scmd-bench `docs/v5d-probes.md`, "Probe K at
the v6a pin"): Lean `293d5d0c…` (the release's `source.githash`), `import Mathlib` + every
NavierStokes/Euler module + the 42 FLT modules declaring a non-local parser, under `lake env` of
`/data/scmd/lean/library-v4.34.0/v6`; 4 min 44 s, 9.2 GB peak. 1,163 global tokens (v5e's table:
1,138), 4,012 scoped in 257 namespaces. Why the reduced import set leaves the token table complete is
argued in that note (FLT's other syntax declarations are `local`, and no FLT/NS module declares a
parser by hand). Its sha256 is `aef37f052c42a7595aea9ebac66c46378b02cb81237ec86a1a4fbc5b53d02d0e` and
the base card (§3) records it with the githash. One defect of record: the card's `token_table.made_by`
string is `cst2k_release.py`'s hard-coded "import Mathlib, v4.33.1" — wrong for this table (v4.34.0,
the import set above); the sha256 and `lean_githash` beside it are the facts, and the string is to be
read from the table's own file when the base is next regenerated (the `tokenizer_id` folds the card,
so it is not edited under a built view).

## 1. The stand-in view (`config/views/v6a-ml-standin.toml`)

`cli2 build --spec config/views/v6a-ml-standin.toml --database $R --out $W/v6a-ml-standin --every 20000`
(`$W/standin_pipeline.sh`, tree `49d72c0`+): started 12:11:35Z, rc 0 at 15:59:17Z — **3:47:41 wall, peak
RSS 31.06 GB** (the rows pass 12,921 s, the universe 647 s; a 20,000-row smoke beforehand ran 10:41 /
5.8 GB). node1 carried an scmd-export (42 GB RSS, ~10 cores) and an in-loop score beside it, load 50–60.
Output `$W/v6a-ml-standin/`, `view_id 05dfa23fbe5a36f4ae6afd3a802ea5d3d7d91d7ca92b3f3b13cbc826c409dfd2`,
`n_examples 632,799` (print 456,926 / term 175,873), `n_universe 694,558`, identity closed over all 981,826
database rows:

| refusal | rows |
|---|---|
| `filter:private` | 155,341 |
| `filter:family:Theorems` | 29,512 |
| `filter:uncertified` (UNCERTIFIED.jsonl, 20,291 lines) | 14,601 |
| `filter:unjudged` (30 sufficiency targets, all 30 matched a row by name; 13 were already private or uncertified) | 17 |
| `status:not_written` / `status:refused` / `status:elab_failed` | 95,279 / 3,315 / 529 |
| `duplicate` (statement α-digest + encoded proof) | 48,764 |
| `w_over_k_max` / `spelled_outside_reference` / `target_header_unaligned` / `target_term_too_large` | 1,148 / 483 / 36 / 2 |

**Candidates** (database rows the filters pass with text `ok`): 981,826 − 199,471 filtered − 99,123
not-ok = **683,232 WITH `Definitions.**`** (the brief's figure; the review's 683,244 does not exclude the
unjudged rows) and **≈ 665,000 without** (the review's 665,003 − the unjudged in those families).
**Emitted**, by module root: Mathlib 186,271 · P2M 346,969 · Definitions 18,164 · NavierStokes 26,837 ·
Euler 10,976 · Init 23,269 · Std 20,313 — **632,799 with Definitions, 614,635 without**; the yield
632,799 / 683,232 = 0.926 is dominated by the 48,764 α-duplicates (7.1%, P2M's twinned lemmas). The
open `Definitions` decision (review F5) costs 18,164 emitted rows either way and needs no rebuild: the
family list is the spec's `[filters] modules`.

## 2. Splits — the five database-level slices

`cli2 splits --spec … --view $W/v6a-ml-standin --carry-view /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3`
(16 s, 3.4 GB; `splits.json` format `scmd-view-splits/3`, seed 20261019). Every emitted row has a side
in every slice; **held out 4,021, trainable 628,778** (610,614 without Definitions; A1's Mathlib + Init
+ Std 226,829):

| slice | rule | n | of which α-closure | pool |
|---|---|---|---|---|
| `mathlib` | test1000 carried by name + statement | **978** | 3 | 186,271 |
| `p2m` | whole `family_of` groups until ≥ 500 (28,701 groups) | **744** | 167 | 346,969 |
| `ns_euler` | seeded sample of 250 | **253** | 3 | 37,813 |
| `init` | seeded sample of 1,000 | **1,039** | 39 | 23,269 |
| `std` | seeded sample of 1,000 | **1,007** | 7 | 20,313 |

**The carry (review F6):** of test1000's 1,000 names, **975 name present** (25 absent, listed in
`splits.json`), **805 statement identical** (alpha digest equal across v4.33.1 → v4.34.0 / mathlib
`5ed29652`), **170 statement changed**; `decl_uid` matched for 759 (the brief predicted ~775); no name
ambiguous. **The twin rule (review F1):** `cross_split_alpha_twins = 0` and `alpha_dups_within_train =
0` (both re-counted); 219 rows pulled test-side in their own slice by α-closure; **2 classes dropped**
(a `Definitions.**` member, no slice of its own) — both from `p2m`. Epochs at these counts (batch 64):
**9,825 steps/epoch → 77.0 epochs for the 756,900-step trunk, 25.7 at 1×** (9,541 / 79.3 / 26.4 without
Definitions; A1: 3,545 / 213.5 / **71.2 at 1×**, inside r4's 70–82). `tally.py` output:
`$W/logs/tally-standin.json`.

## 3. Term symbols, census, floors, base (cst2k_v6)

- `cli2 term-symbols` → `$W/o1/term_streams.jsonl`: 3:21, 4.3 GB.
- `tools/measure/cst2k_release.py census --db $R --tokens <§0 table> --out /data/scmd/tok/cst2k_v6/census
  --workers 8 --texts --term-streams … --view-splits $W/v6a-ml-standin/splits.json`: **22:42, 13.2 GB**.
  Served texts: proofs 628,778 train / 4,021 held / 213,527 `none` (rows the filters keep out — not in
  the base), renders 1,274,101 train / 4,021 held, term streams 477,720 / 814. Refused before the base:
  proof `local_overflow` 6,293, `noncanonical_local` 3,157, `unresolved_identifier` 3,129; render
  `local_overflow` 5,797, `unresolved_identifier` 720, `literal_unsupported` 566; term `local_overflow`
  394. Lengths in base symbols: render p50/p90/p99 85 / 234 / 953, proof 35 / 337 / 1,629, **term 865 /
  4,334 / 23,100** (max 206,798).
- `floors`: 40 s. `base --word-floor 10 --out scmd/tok/artifacts/cst2k_v6`: 13 s → **3,038 base rows**
  (v5e's: 1,908): label **1,124** (v5e 367), token 889 (816), tactic 284 (255), named_arg 216 (43), local
  129, universe 127, layout 65, notation 49, case 39, …; `tokenizer_id 153bc20f…` (committed as
  `S49(M4)`).

**The fit could not run on the floor-10 base, and the maintainer RULED (2026-10-19, in chat):
option (a), word floor 20.** The pre-registered V rule (`v_rule`: 2,048, or 2,560 if the base exceeds
1,536 rows) has no rung above 2,560, and the floor-10 base had 3,038 rows (`n_merges = −478`;
`scmd.tok.cst.fit` refuses a V that leaves no merges). The floor is the rule's own lever
(`BaseRule.word_floor`, pre-declared at 10), and raising it moves no pre-registered constant. The
floors table (`census/floors.json`; refused texts out of 628,778 train proofs / 1.27 M train renders):

| word floor | base rows | merges at V 2,560 | refused proofs (train) | refused renders (train) |
|---|---|---|---|---|
| 10 (pre-declared) | 3,038 | — (−478) | 5,664 | 9,236 |
| 15 | 2,519 | 41 | 6,976 | 10,285 |
| **20 (ruled)** | **2,257** | **303** | **7,952** | **11,009** |
| 50 | 1,812 | 748 | 11,252 | 12,935 |

The options tabled were (a) raise the floor, (b) a V rung above 2,560 (`v_rule`, `VOCAB_SIZES`,
`V5E_V_TOK`, every v6 tier's V_out and `[S43e]`'s pre-registration), (c) a class-specific floor for
the 1,124 `label` rows (a new rule). Under (a) the floor-20 base refuses 2,288 more train proofs
(0.36%) and 1,773 more train renders (0.14%) than floor 10, and fits 303 merges (v5e fitted 652).
`base --word-floor 20 --out scmd/tok/artifacts/cst2k_v6` re-run by hand at 16:43Z (22 s, 0.8 GB):
**2,257 rows** — label 490 (floor 10: 1,124), token 889, tactic 284, named_arg 141, local 129, universe
98, layout 65, notation 35, option 23, case 21, …; `tokenizer_id 758f125b…` (committed, replacing the
floor-10 artifact `153bc20f…` of `adfd123`). The floor-10 base view started at 16:27:40Z was stopped
at 16:42:42Z (wasted under (a); its log kept as `build-base-floor10-stopped.log`); the census and the
stand-in view are untouched, and the chain resumed at the base view (`chain2.sh`, 16:44Z).

Two measured facts for the record: the 87 of 500 ambient constants no hole or slot of the stand-in
names (recursors and the like) keep idle core rows — `resolve_arm` reports them, nothing breaks; and
the 48,764 `duplicate` refusals (7.1% of candidates) are P2M's twinned solution lemmas, a property of
the corpus.

## 4. The base view, the fit text, the fit, the measure

- **Base view** (`config/views/v6a-ml-cst2k.toml`, cst2k_v6's floor-20 base, `binder_links` on):
  `cli2 build` 16:43:53 → 20:11:21Z, **3:27:27 wall, peak 32.3 GB** (rows 11,857 s, universe 509 s);
  `$W/v6a-ml-cst2k-base`, `view_id 8b3c218b…`, `n_examples 615,158` (print 446,949 / term 168,209),
  `n_universe 653,225`, V 2,257, identity closed. Beyond the stand-in's refusals the base adds the
  tokenizer's: `undeclared_word` 8,604, `local_overflow` 4,310, `noncanonical_local` 2,462,
  `unresolved_identifier` 2,300, `literal_unsupported` 214, `span_misaligned` 14, `unseen_local` 3,
  `gold_unencodable` 273; `duplicate` reads 48,225 (the stand-in: 48,764 — the key is the ENCODED proof,
  so the two stages de-duplicate differently, and **41 base rows had no side in the stand-in's
  assignment**: `splits --reuse --admit-missing-as-train` (b3e32eb) admits such a row train-side after
  the twin check — 41 admitted, 0 twins). Binder links: every proof link mapped (0 unmapped); print
  targets' statement links mapped (0 unmapped); 6,123,025 term-target statement links skipped (a term
  stream has no text). Trainable **611,212** rows.
- **Fit text** (`cli2 fit-text --split mathlib,p2m,ns_euler,init,std --epoch 99 --seed 0`): 20:15 →
  00:08Z, **3:53:12, 4.1 GB RSS, 50.1 GB on disk** — **76,108,490 texts**, all comment-free (611,212
  targets of which 167,412 term, 611,212 proofs, 74,886,066 slot segments of which 24,710,598 term),
  sha256 `a0305738…`; `$W/fit/fit_text.{txt,json}`.
- **Fit** (`scmd.tok.cst.fit --fit-text … --base scmd/tok/artifacts/cst2k_v6`, 303 merges by the V rule):
  00:08:28 → 00:22:40Z, **14:12, peak 24.2 GB** (the HF trainer over the 50 GB text). `V = 2,560`,
  **`tokenizer_id 1fe53b24…`** (base `758f125b…`), 154 templates (by arity 0/1/2/3/4: 149/104/39/9/2);
  `scmd/tok/artifacts/cst2k_v6/{tokenizer,CARD}.json` committed; `Cst2k.load` and `Cst2k.base` of the
  directory re-derive the fitted and the base id, and `repo_cst2k_id("scmd/tok/artifacts/cst2k_v6")`
  gives the fitted id while the default stays v5e's `e0e67e4c…`. term-symbols of the base view: 5:58.
- **Measure** (`cst2k_release.py measure --workers 8`): started 00:28:37Z and was **OOM-killed at the
  40 GB scope cap at 02:15:53Z** (journal: `run-p1529533….scope` oom-kill, 40 G memory peak, 2.5 G
  swap, 1h47m wall / 13h37m CPU), after its last render pass ("renders 129/129") — no output under
  `/data/scmd/tok/cst2k_v6/measure/`. The pipeline's `run` did not stop on the rc (143): the chain read
  "refit pipeline done" and the encode's memory guard started; `run` now stops the chain on any rc ≠ 0
  (`pipelines/`). The measure is QUEUED after the encode pipeline (`after_encode.sh`: 4 workers, a
  48 GB cap); the encode view does not read it — the `[S43e]`-style cst2k rows do.

## 5. The encode view, splits --reuse, cores ambient500, audit / probes / shape

Recorded 2026-10-20 by WP-L from the pipeline's own outputs (`$W/logs/pipeline.log`, `*.time`,
`$W/v6a-ml-cst2k-encode/{manifest,splits,audit,probes}.json`, `$W/logs/shape-encode.json`; `$W =
/data/scmd/scratch/v6/view`). Nothing here is re-measured.

- **Build** (`config/views/v6a-ml-cst2k-encode.toml`, the FITTED cst2k_v6 `1fe53b24…`, `refuse = true`,
  `proof_eos`): 02:16:53 → 20:28:05Z on 2026-10-20, **18:11:11 wall, peak 19.7 GB**, rc 0;
  `$W/v6a-ml-cst2k-encode`, symlinked as `/data/scmd/shards/corpus_v6_ml_view`. **`view_id
  9ba56a785b214a99e39625bfe0c4b2f666e45ddd79271c0584aa8105b397fb89`**, stage `encode`, view code sha
  `422073515e81…` (= b3e32eb's `scmd/data/view`). 981,826 rows read, **556,042 emitted** (print 432,393 /
  term 123,649), accounting identity closed. Refusals: `filter:private` 155,341, `status:not_written`
  95,279, `duplicate` 48,225, **`target_over_lt` 38,489** (term 38,410 / print 79), `filter:family:Theorems`
  29,512, **`proof_over_ly` 20,627** (print 14,477 / term 6,150), `filter:uncertified` 14,601, tokenizer
  (`undeclared_word` 8,604, `local_overflow` 4,310, `noncanonical_local` 2,462, `unresolved_identifier`
  2,300, `literal_unsupported` 214, `span_misaligned` 14, `unseen_local` 3), `status:refused` 3,315,
  `w_over_k_max` 1,148, `status:elab_failed` 529, `spelled_outside_reference` 483, `gold_unencodable` 273,
  `target_header_unaligned` 36, `filter:unjudged` 17, `target_term_too_large` 2. Universe 526,399
  statements (112,712 definitions, 110,145 with equations; 5,836 inductives).
- **Splits** (`cli2 splits --reuse`, 20:28:05 → 20:28:33Z): `splits.json` sha `593fb232…`. Test rows
  **mathlib 964 / p2m 636 / ns_euler 226 / init 1,001 / std 996** (3,823); **train rows 552,219** — the
  count `scmd.train.v5e.identity` re-derives and the v6 configs pin (WP-L, run against the view, not
  assumed); `cross_split_alpha_twins 0`, `alpha_dups_within_train 0`, 31 rows admitted train-side as
  missing from the reference (`--admit-missing-as-train`, 0 twins refused), 2 classes dropped for no
  slice twin. The mathlib carry of [S43f]'s test1000: **975 resolved / 805 statement-identical / 759
  decl_uid-matched**, 170 statements changed, 25 unresolved by name; the encode slice holds 964 = 975 −
  14 the encode view does not ship (12 of them statement-identical) + 3 alpha twins closed in. The
  per-slice population fixture is `tests/fixtures/eval_populations_v6.json` (re-derived on this view by
  WP-L with the per-entry `carry_entries` WP-H's bridge reads — the pipeline's copy predates them).
- **Cores** (`cli2 cores`, 0:08.5, 1.6 GB): `ambient500.json`, 500 constants, **413 in the view's
  constants, 87 unresolved** (recursors and the like; idle core rows, reported by `resolve_arm`);
  committed as `config/views/cores/ambient500.json` (source view_id = this view's).
- **Audit** (20:28:41 → 21:26:08Z, 57:26, 7.3 GB): target identity 1.0 and slot identity 1.0, reference
  violations 0, `cutoff_proof_independent` true, `unk_rows` 0, family shares targets print 0.778 / term
  0.222. **`index_overflow_share_by_H`** (arm `none`, 20,000 sampled loads): H 256 0.768, 384 0.498, 400
  0.462, 512 0.227, **1,024 0.0008** (16 loads); within Lt / Lp: 512 0.087, **1,024 0.0**. Constants per
  example q50/q90/q99/max 384 / 602 / 827 / 1,245.
- **Probes** (21:26:08 → 22:05:22Z, 39:14, 2.5 GB): the five distractor draws' `max_folded` — F 0.6214,
  F+family 0.6235, F+refs 0.6179, H_match 0.6262, U 0.6779 (the combined probe; every single feature ≤ 0.58).
- **Shape** (`shape-encode.json`, 22:06:13Z; 2,048 sampled loads, geometry Lt 1,024 / Ly 512 / Lp 256 /
  H 1,024 / k_max 128): see §6.

## 6. Geometry: measured p99s and the recommendation

Measured in FITTED ids on the encode view (`shape-encode.json`; the stand-in's base-symbol figures in
decision 6 of the implementation record are superseded by these). [m] node1, 2026-10-20.

| stream | n | q50 | q90 | q99 | max | over the pin |
|---|---|---|---|---|---|---|
| target (all) | 556,042 | 65 | 322 | 880 | 1,024 | 0.0 over Lt 1,024 (refused at build: 38,489) |
| target, print | 432,393 | 54 | 119 | 268 | 1,019 | |
| target, term | 123,649 | 274 | 741 | 988 | 1,024 | |
| proof | 556,042 | 24 | 173 | 435 | 511 | 0.0 over Ly 512 (refused at build: 20,627) |
| slot with companions (universe) | 526,399 | 79 | 512 | 1,798 | 49,135 | 0.2099 over Lp 256 |
| slot, own view with handle | 526,399 | 57 | 288 | 1,198 | 36,399 | 0.1114 over Lp 256 |
| assembled slot (ambient500 arm, 2,048 loads) | 131,273 | 57 | 278 | 868 | 41,684 | 0.1104 over Lp 256 (14,486 cut, marked) |

Share of targets over a cap: 256 0.126, 384 0.081, 512 0.053, 768 0.020; proofs: 128 0.143, 192 0.087,
256 0.053, 384 0.019. Slots per example q50/q90/q99 65 / 94 / 128; K buckets over 2,048 loads 16:1 /
32:207 / 64:799 / 128:1,041. Distinct non-core constants per load (ambient500) q50/q90/q99/max 326 /
546 / 758 / 1,177.

**Index pool H.** D1's rule (the smallest power of two ≥ 400 whose overflow is ≤ 0.1% of loads) on the
fitted ids: the audit's 20,000 loads give **0.08% at H = 1,024** (0.0% within Lt / Lp), shape's ambient500
arm 1 of 2,048 (0.049%), `none` 2 of 2,048. **The rule returns 1,024** — R9's 2,048 rested on the
stand-in's base-symbol count (0.34%). **RULING R16 (2026-10-20): every v6 tier back to H = 1,024**
(`V6_INDEX_POOL`, WP-L `f0a5312`): pilot 47,744,513 / micro 7,677,697 / small 407,473 parameters, `<c>`
4,212. The view's spec already recorded 1,024, so no view moves.

**Lt / Ly.** Every emitted row fits by construction (the encode stage refuses over-long rows). What the
pins cost is the refusal count: **59,116 candidates (≈ 9.6% of the 615,158 the base view emitted)** —
38,489 targets over Lt (38,410 of them kernel-term statements — R17 says ≈ 24% of term-form rows; 22.8% of
the base view's 168,209 term rows — mostly FLT statements with no faithful print; 79 prints) and 20,627 proofs over Ly (14,477 print / 6,150 term).
**RULING R17 (2026-10-20): keep Lt 1,024 / Ly 512, disclosed** — the generation excludes long term-form
statements and the longest proofs; the held-out slices are drawn from the same population, so reads stay
consistent. Lp 256 is unchanged: 11% of assembled slots are cut and marked (`premise_cut_marked`), as on v5e.

**What the pins give the training side** (WP-L): 552,219 trainable rows → ceil(552,219 / 64) = 8,629
steps/epoch → the 756,900-step trunk is 88 epochs (`configs/pilot40m-v6.toml`).

**One open item for a GATE launch.** `identity(..., gate=True)` refuses this view today: its code sha
moved since the build (`422073515e81…` built, `97736c4b58b6…` at the integration head), because A6's
`allocate.py`, `decode2`'s DV decoder, `cli2 dv-dump` and a `population_fixture` field were ADDED to
`scmd/data/view/` afterwards — additive, no assembly path touched (`git diff b3e32eb HEAD --
scmd/data/view`). A non-gate run records `view_code_same = false`; a gate run needs a ruling (or a code
sha that admits additive modules) first.

## Resource log

| step | started (UTC) | wall | peak RSS | rc | log |
|---|---|---|---|---|---|
| smoke build, 20,000 rows | 12:01 | 10:41 | 5.8 GB | 0 | `smoke-standin.log` |
| build-standin | 12:11:35 | 3:47:41 | 31.06 GB | 0 | `build-standin.log` |
| splits-standin | 15:59:17 | 0:16 | 3.4 GB | 0 | `splits-standin.log` |
| term-symbols | 15:59:34 | 3:21 | 4.3 GB | 0 | `term-symbols.log` |
| cores-standin (ambient500) / shape-standin / tally-standin | 16:03 | 0:04 / 0:25 / 0:02 | 1.8 / 6.3 GB | 0 | `*-standin.log` |
| census | 16:04:05 | 22:42 | 13.2 GB | 0 | `census.log` |
| floors / base | 16:26:47 | 0:40 / 0:13 | 5.6 / 0.8 GB | 0 | `floors.log`, `base.log` |
| build-base (floor-10 base, STOPPED under the ruling) | 16:27:40 | 0:15 | — | killed | `build-base-floor10-stopped.log` |
| base, floor 20 (by hand) | 16:43 | 0:22 | 0.8 GB | 0 | `base.log` |
| build-base (floor 20) | 16:43:53 | 3:27:27 | 32.3 GB | 0 | `build-base.log` |
| splits-base (`--reuse`) | 20:11:21 | 0:08 | 2.9 GB | 1 (41 rows with no side) | `splits-base-noside.log` |
| splits-base (`--reuse --admit-missing-as-train`) | 20:15:02 | 0:13 | — | 0 | `splits-base.log` |
| fit-text | 20:15:15 | 3:53:12 | 4.1 GB | 0 | `fit-text.log` |
| fit | 00:08:28 (10-20) | 14:12 | 24.2 GB | 0 | `fit.log` |
| term-symbols-base | 00:22:40 | 5:58 | 3.7 GB | 0 | `term-symbols-base.log` |
| measure (8 workers) | 00:28:37 | 1:47:16 | 40 GB (cap) | 143 OOM-killed | `measure-oom-8workers.log` |
| encode memory guard | 02:15:53 | 1:00 (18 → 56 GB available) | — | passed | `pipeline.log` |
| build-encode | 02:16:53 (10-20) | 18:11:11 | 19.7 GB | 0 | `build-encode.log` |
| splits-encode (`--reuse`) | 20:28:05 | 0:28 | — | 0 | `splits-encode.log` |
| cores-encode (ambient500) | 20:28:33 | 0:08 | 1.6 GB | 0 | `cores-encode.log` |
| audit-encode | 20:28:41 | 57:26 | 7.3 GB | 0 | `audit-encode.log` |
| probes-encode | 21:26:08 | 39:14 | 2.5 GB | 0 | `probes-encode.log` |
| shape-encode | 22:05:22 | 0:51 | — | 0 | `shape-encode.json` |
| measure (4 workers, re-run) | 22:07:43 | 4:33:25 | — | 143 (killed; `pipeline.log`) | `measure.log` |
| measure-v2 (4 workers, 32 GB, streaming parent) | 18:19:45 (10-23) | (running at WP-L's record, 10-23 21:07Z) | | | `measure.log` |
