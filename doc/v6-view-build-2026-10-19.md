# corpus v6a — the v6 training view (option C): build record, 2026-10-19

Status: IN PROGRESS (WP-A of `doc/v6-gen1-implementation-2026-10-19.md`; branch `v6/wp-a-view`). Each
section is written by the commit that ran its step, with the command, its wall-clock and its peak RSS
from `/usr/bin/time -v`. Logs: `/data/scmd/scratch/v6/view/logs/`. Database: the v6a release
`/data/scmd-bench/releases/v6a-59a84fd0825ec6e1` (scmdb/5, `59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272`).
Specification: `doc/v6-gen1-briefs/M2-view-port.md`.

Every heavy step runs as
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

(to be filled)

## 5. The encode view, splits --reuse, cores ambient500, audit / probes / shape

(to be filled)

## 6. Geometry: measured p99s and the recommendation

(to be filled; the pins are NOT moved by this record — see the implementation record's decisions)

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
| build-base (floor 20) | 16:44 | (running) | | | `build-base.log` |
