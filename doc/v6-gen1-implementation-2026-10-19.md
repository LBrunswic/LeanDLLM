# V6 generation 1 — implementation record · 2026-10-19

> *Engineering record for the code the deck `doc/v6beta-arms-2026-10-19.md` (r3) requires, under the
> maintainer's rulings of 2026-10-19 (view = option C; stubs skipped; order A0 → A4 → A6 → A8 → A1, A7,
> A5, A2; Init/Std held-out slices carry pass@k; one seed per arm; `[curriculum]` and `--branch-from`
> authorised; "implement required code"). Branch `v6/gen1` at `~/LeanDLLM-v6`, cut from
> `orch/tt-2026-10-16` 752154e with `v5e/s43h-arm3` merged (665ebd7). Stage and experiment ids are the
> orchestrator's (ruling (3)); commits here use the next free stage ids provisionally and say so.*

## Briefs (read-only surveys this work builds on)

- `doc/v6-gen1-briefs/M2-view-port.md` — the v6a view: pipeline, pins, filters, slices, ambient core,
  optional fields, tokenizer and geometry.
- `doc/v6-gen1-briefs/M5-training-loop.md` — `[curriculum]`, `--branch-from`, `pad_norm = "content"`,
  five-slice in-loop eval.
- `doc/v6-gen1-briefs/M7-eval-tree-dv.md` — evaluation on v6a (three verifier blockers), the single-run
  rule, the X-074 fixes, the tree dump for A4, the dynamic vocabulary for A6.

## Work packages

| WP | scope | branch | gates | status |
|---|---|---|---|---|
| WP-0 | shared whitelist: `schemas.V6_SLICES`, admitted by `RunSpec.check`, `split_indices`, `EvalKey` | `v6/gen1` | everything below | this commit |
| WP-A | the v6a view (option C): `[filters]` (family, private, skip list, unjudged), database-level five-slice splits (`assign_slices`), `cst2k_v6` artifact dir + `repo_cst2k_id` by artifact, `ambient500` core recipe + `PILOT_V6` tiers (`n_core 500`, `core_shown`), optional `binder_links` fields, v6 spec, population fixture by name, `-v6` configs/tests | `v6/wp-a-view` | A1 then A0 (r4: A1 launches first) | in progress 2026-10-19: 6 commits; stand-in view built (12:11→15:59Z); cst2k_v6 base built; base view, fit, encode running unattended |
| WP-B1 | `[curriculum]` table, `PhasedIndexStream`, checkpoint phase/trigger state, held-out-triggered advance | `v6/wp-b1-curriculum` | A8 | DONE 2026-10-19, merged (4 commits; phased stream, trigger, checkpoint state) |
| WP-B2 | `--branch-from` + `require_branchable` + LR-prefix check + `--stop-at-step`; `pad_norm = "content"` + graddiag scheme | `v6/wp-b2-branch-padnorm` | every arm's 1× cooldown (r4), A2 | DONE 2026-10-19, merged (8853597, 896bd8f); the clip-rescale measurement on a GPU host is still owed before A2 |
| WP-C | in-loop eval five slices (per-slice class losses, stratified limit, `design_sha` v2); single-run rule + gate keys; X-074 fixes; per-slice populations/floors/`--population-key`; v6 gate-block scaffold | `v6/wp-c-eval` | every read | DONE 2026-10-19 (three commits; §WP-C below) |
| WP-D | verifier on v6a: v4.34.0 oracle checkout + bench spec, dense-name rows (DECISION), Init/Std axiom audit (gold control), P2M memory caps; tree dump smoke (50 P2M modules) | `v6/wp-d-verify` | scoring; A4 | DONE 2026-10-19, merged (a61f9b3…5f18259; scmd-bench v6/wp-d ac702ba); measurements in `doc/v6-verifier-2026-10-19.md`; exp/tree-print port BLOCKED (resolved by WP-I 2026-10-20) |
| WP-E | dynamic vocabulary D1–D8 | `v6/wp-e-dv` | A6 | PHASE 1 DONE 2026-10-20 (data side + \|D\|, R5–R7): `scmd/data/view/allocate.py` (inert), `cli2 dv-dump` (lc: DV1/DV2/DV3/SegOrder/shape pass, DV5/DV6 missing), `config/views/dv_capacity.json` (provisional \|D\|); **Q5 blocks A6** (D3 as stated refuses 99.997% of loads) — proposals for Q5/Q6/Q9 and the phase-2 list in `doc/v6-dv-design-2026-10-20.md` · **PHASE 2 DATA HALF DONE 2026-10-20** (`v6/wp-e2-data`, §WP-E2-data below): the A6 example contract `scmd/data/view/dv_example.py`, R13 stubs placed in D8 order with their mentions, V-1/V-2 built, V-3/V-4's sidecar read, the dynamic-locals tokenizer code; `cst2k_v6dv` fit and A6's view build wait on node1's gate (`pipelines/dv_pipeline.sh`) |
| WP-G | A1 as ONE knob on A0's view (`data.train_families`, X-080); A5's AR twin (`configs/ar40m-v6.toml`, X-085) | `v6/wp-g-a1` | A1, A5 | DONE 2026-10-20 (§WP-G below) |
| WP-H | the eval pieces the arms' reads lacked: A1 bridge check as scorer rows (X-080), per-slice gold/corrupt controls as scorer rows, X-087 (ii)/(iii) post-hoc strata tool, X-087 (i) `deps_removed` draw source | `v6/wp-h-eval` | A1's read (and so every arm's), every slice's validity, X-087 | DONE 2026-10-20 (§WP-H below) |
| WP-I | tree-print port to v4.34.0 (scmd-bench `v6/wp-d`, without `exp/proof-syntax-mut`) + gold measurement on the 50-module smoke; `v5e-print-trees` (the print step in the scorer path, out of `tools/smoke/tree_micro.py`); `tree_gold_control.py` on `--scmd-bench/--spec` | `v6/wp-i-tree` | A4 (X-082) scoring | DONE 2026-10-20 (§WP-I below; scmd-bench 855a617 + 1282ce6) |
| WP-J | X-087 (iv)'s sampler controls: `SamplerConfig.ptr_first` / `ptr_temperature` / `ptr_slots_min` (bitwise inert at defaults), `v5e-draw --ptr-first/--ptr-temperature/--ptr-slots-min` in the manifest's sampler block (so in `sampler_signature`); `gold_path.py` decisions for the five knobs it had not decided | `v6/wp-j-sampler` | X-087 (iv) | DONE 2026-10-20 (§WP-J below) |
| WP-K | the maintainer's rulings of 2026-10-20 in code: R9 H = 2,048 + the contract's `index_pool` relaxation; R1 `--dense-names` default by release + the tree sidecar's original→dense leaf rename; R2 A8's config (`watch = "union"`, `delta = "relative"`); R12 `data.train_subsample` + A1b's config; R8/R10/R11 in the draft block | `v6/wp-k-rulings` | A8, A1b, A4's sidecar, A2's launch | DONE 2026-10-20 (§WP-K below) |
| WP-F | r4 follow-ups: `ckpt.keep_all`, decision floor 0.02 + Holm, `[curriculum]` caps in steps, `[eval].draws = 4` guard, content-key loss-threshold measurement | `v6/wp-f-r4` | every arm (r4 schedule), A8, A2 | four commits merged 2026-10-19 (5cace09, 99977ff, 64001bd, 3489dfb); the threshold measurement in progress |
| WP-M | verify every gen-1 component by execution at BASE (gen1 + WP-L re-pin + cleanup), then fix test-first what the maintainer approved at the checkpoint; no value, view code or identity moves | `v6/wp-m-harden` (13 batch branches `v6/wp-m-b01…b14`) | every arm (provenance, run length, branch, K pass) and the scored reads | DONE 2026-10-23 (§WP-M below; ledger `doc/v6-gen1-hardening-2026-10-23.md`) |

Merge order into `v6/gen1`: WP-0 → WP-A → WP-C → WP-B2 → WP-B1 → WP-D. Each WP commits with the
repo's trailers and runs `SCMD_TIERS=unit,cpu` on the files it touches plus the suites named in its brief;
the integrator runs the full unit+cpu suite before each merge.

## RULINGS — the maintainer, 2026-10-20 (in chat, three rounds; these settle the decisions below)

| # | decision | ruling | consequence |
|---|---|---|---|
| R1 | renamed rows: verifier policy (decision 1) and tree-dump text (decision 2), one mechanism | **original text + compaction-map inversion** | `v5e-verify --dense-names derive` becomes the v6 default (reject stays the v5e default); trees are dumped on original text and their ident leaves renamed through the unit's dense map when the sidecar is built |
| R2 | A8 curriculum advance threshold (decision 7) | **0.75% on the UNION `heldout_content_loss`**, 3 consecutive reads | 7.3 sd above the measured per-read noise (sd 0.103%); the per-slice trigger is not used |
| R3 | `Definitions` (18,241 usable rows) | **in, train-only** | no rebuild; the encode view already contains it; population ≈ 632.8k (stand-in) |
| R4 | the P2M half of the tree dump | **light modules (≤ 12 GB) after the non-P2M dump, then the 36 heavy modules one at a time at a 64 GB cap when node1 is otherwise quiet** | A4 trains on the full population |
| R5 | A6 dynamic vocabulary, Q1 (core constants) | **dynamic ids for the core too** (against the recommendation) | A6 differs from A0 in how ordinary entities AND the 500 core constants are represented; its result reads as the dynamic-vocabulary package as a whole, not one mechanism |
| R6 | A6, Q2 (embedding and scoring) | **(b) anchor only, pointer output over declarations** | keeps [S9]'s exact permutation invariance (Q4), leaks no count (Q10), numbering derived after decoding (Q8) |
| R7 | A6, Q7 (capacity \|D\|) | **the handoff's rule**: smallest power of two with `dynamic_capacity` refusals ≤ 0.1%, measured on the rebuilt view before any model work | pre-registered now; the number is the measurement's |
| R8 | A2 clipping (decision 4) | **measure, then rescale**: A2's `clip_norm` = 1.0 × the median D_base/D_content measured on an A0 trunk checkpoint with `tools/measure/pad_norm_content.py`; A2 launches only after that number is recorded | clipping plays the same role in A2 as in A0 |
| R9 | index pool H for every v6 tier | **H = 2,048 now** | the view never uses H (the assembler takes it from the model tier at load); the contract admits a tier pool ≥ the view's audited H; the encode view is not rebuilt |
| R10 | A1's bridge check | **as built**: \|paired mean pass@32 difference\| ≤ 0.02 on the statement-identical carried rows minus floor-solved targets; the interval reported only | — |
| R11 | gold/corrupt controls | **per view and slice** | A4's tree view gets its own set |
| R12 | X-088, the A1b control | **build the instrument; run only on a card that would otherwise idle** | never ahead of a priority arm |
| R13 | A6, Q5 (named-but-unshown constants; WP-E phase 1 measured ~165 per load and a 99.997% refusal under D3 as stated) | **stub entries**: a head-only one-token declaration per unshown constant | 159–225 ids per load; rule's \|D\| = 2,048 (provisional, `config/views/dv_capacity.json`; re-measure on the encode view) |
| R14 | A6, Q9 (1/t under D6's mask closure) | **(c) couple each proof declaration with its uses at draw time** | 1/t stays exact; 52.6% of proof positions sit in merged units under tactic masking |
| R15 | A6, the data additions the v6 view lacks | **all four: V-1 slot-body binder links, V-2 term-target links, V-3 `this` links, V-4 `where`/`let rec` helpers** | V-3/V-4 need scmd-bench-side links; A6 has its own view (the tokenizer drops static locals) |
| R16 | H revisited on the ENCODE view (fitted ids): index overflow at H = 1,024 is 0.08% of loads (0.0% within Lt/Lp), under the 0.1% bar | **revert to H = 1,024 by the rule** (R9's 2,048 rested on the stand-in's base-symbol count, 0.34%) | v6 tiers back to `index_pool = 1024`; the contract's "tier pool ≥ view pool" relaxation stays (harmless) |
| R17 | Lt 1,024 / Ly 512 on the encode view: 59,116 candidates (≈ 9.6%) refused for length — 38,410 kernel-term targets (≈ 24% of term-form rows, mostly FLT statements with no faithful print), 20,627 long proofs | **keep 1,024 / 512**, disclosed | the generation excludes long term-form statements and the longest proofs; held-out slices are drawn from the same population, so reads stay consistent |
| R18 | ~1,733 structure-instance proofs (`theorem … : S where field := …`, 0.28% of the base view) refused as `tokenizer:undeclared_word` — their field label falls below the floor-20 word floor (the cost of R-floor of 2026-10-19, diagnosed by WP-E2-data; not a view defect) | **accept the loss, disclosed** | no rule moves, no rebuild; recorded beside R17's length refusals |
| R19 | the S50 headline and stop-clause checkpoints (WP-M V12-01 BLOCKER, V12-07): the scorer reads a headline only at a whole epoch equal to the run's epochs, and no r4 read (252,300 / 756,900, checkpoints every 8,410) is a whole epoch at 8,629 steps/epoch | **move the READS to whole epochs** (2026-10-25; the recommended "name the headline by optimizer step" was NOT taken) | `scmd.train.loop.epoch_schedule(n, batch)`: spe = ceil(n/batch); 1x = the epoch nearest v5e's 252,300-step budget; 3x = 3 × that; cooldown = round(1x/15) epochs, `decay_frac = c1/E1` for trunk and branch; one checkpoint per epoch; the 1x branch is the arm's own config `--set run.epochs=E1 --set optim.schedule_total_steps=E1·spe`. On the v6a encode view: 29 / 87 epochs, 250,241 / 750,723 steps (1x −0.82% vs v5e), branch from 232,983, epoch 16 = 138,064. Every v6 config_hash moves; the scorer's whole-epoch rule does not |
| R20 | A4 on v6: the tree decoder never applied the shown ambient500 core, and tree + `core_shown` was refused (WP-M V13-01) | **the tree decoder applies the core** (A4 = A0 + tree); population pins per slice (R11); `scmd/data/tree/build.py` may change (V13-07) | new `pilot_v6_tree`/`micro_v6_tree` tiers; the v6 sidecar's population map per slice; the tree sidecar code_sha moves (no v6 sidecar existed) |
| R21 | A6, GAP-M3-006: at init 0.02 the DV toy never learns the ENTRY pointer (cross-attention ×5 learned 0.84; global init 0.1 learned 0.67) | **cross-attention init 0.1 on DV tiers only**, plus an entry-only pointer row | `ScmdConfig.cross_att_init_std`; non-DV tiers bit-identical; GAP-M3-006 closes |
| R22 | WP-M's other open rulings | **the recommended options** | non-gate launches (as every v5e arm); l1seq = 512 steps, refused at draw (V10-02 A); a heldout-advance curriculum STOPS on an eval failure (V09-01 O2); eval micro-batch 32, measured in the GPU pre-flight (V09-04 A); a tree-policy mismatch refused at scoring and the launcher pins `sequential` (V13-02 B+D); P2M verifier need/cap 64/64 (V11-03 B); `native` narrowed (V11-05 B); WPM-052/053/064 recorded outside view code (A) |

## Decisions surfaced to the maintainer by this work (not taken here)

1. Verifier, renamed rows (M7 Part 1 blocker 1): kernel-mode header rename vs compaction-map inversion vs
   print mode. WP-D implemented the compaction-map inversion on candidates (gate 5's `derive`) behind
   `--dense-names {reject,derive}` and MEASURED it (2026-10-19, `/data/scmd/scratch/v6/verify/renamed50`,
   50 compaction-changed gold rows: mathlib 21, Std 20, Init 9): **reject 40/50 accepted** (10 rejected,
   7 of them `Unknown identifier <dense local>`, Std 12/20); **derive 50/50 accepted** (420 substitutions,
   0 fresh names, 64.6 s). Over 1,000 renamed ok rows the compaction changed the proof of 8.3%. The gold
   control's single Init rejection (149/150 under the oracle-side audit) is the same mechanism. The
   maintainer rules the policy; the measurement favours `derive`.
   Also measured: blocker 2 is REAL and FIXED — under the [S43f] command audit Init 0/50 and Std 0/50
   gold proofs verify; under WP-D's oracle-side axiom audit Init 49/50, Std 50/50, mathlib 50/50.
2. Tree dump text for renamed rows (M7 Part 2): original vs served (`--served`). MEASURED by WP-D's
   50-module smoke (2026-10-19, `/data/scmd/scratch/v6/tree/{orig,served}`, 1,502 ok rows: mathlib 623,
   Init 456, NS/Euler 264, P2M 83, Std 76; 0 module failures, maxrss ≤ 4.0 GB, ≈ 5 min wall per mode):
   **original text: R1 (gold accepted) = R2 (tree round-trip) = 1,502/1,502**, with the 53
   compaction-changed rows checked on their original proof (so exactly those 53 have dump src ≠ served
   proof); **served text: R2 1,502/1,502 but R1 1,469/1,502** — 31 `Unknown identifier (local)` (NS/Euler
   25, mathlib 2, P2M 2, Std 2) + 2 other, i.e. the same dense-name capture as decision 1, and 0
   alignment mismatches. Reading: dump on ORIGINAL text (R1 = R2 = 1.0 holds on v6a as it did on v5e)
   and rename the tree's ident leaves through the unit's dense map for the ~3.5% changed rows — the same
   mechanism `derive` inverts — so decisions 1 and 2 are ONE policy. The maintainer rules it. Separately:
   the `exp/tree-print` port (TreePrint/TreeIn/TreeEscape) does NOT apply onto the v4.34.0 line (it sits
   on `exp/proof-syntax-mut`); the tree scorer's print step for A4 needs a re-implementation on
   `v6/wp-d`, not a cherry-pick. **Done by WP-I (2026-10-20, §WP-I):** re-implemented on `v6/wp-d`
   (855a617), gold 1,502/1,502 printed and kernel-accepted.
3. A6 dynamic vocabulary Q1–Q10 (M7 Part 3). Nothing is built until Q1 (static core rows vs D-ids),
   Q2 (embedding/scoring) and Q7 (|D|) are ruled.
4. `pad_norm = "content"` clipping: pre-register a `clip_norm` rescale by the measured median
   `D_base/D_content`, or run the graddiag measurement first (WP-B2 ships the measurement).
5. **cst2k_v6 vocabulary — RULED 2026-10-19 (in chat): word floor 20.** The v6 base at the pre-declared
   floor 10 had 3,038 rows against the pre-registered V = 2,560 (v5e: 1,908; growth in `label`, FLT's
   structure-field/case names, 1,124 vs 367), so the fit would have refused (n_merges −478). Floor 20
   gives 2,257 rows / 303 merges and refuses 7,952 of 628,778 train proofs (1.26%; floor 10: 0.90%) and
   11,009 of 1.27 M renders; the base view is rebuilt (~4 h). Rejected: floor 15 (41 merges), a V rung
   above 2,560 (touches `v_rule`, `VOCAB_SIZES`, `V5E_V_TOK`, every v6 V_out, the R9 band and [S43e]'s
   pre-registration), a label-specific floor (a new rule). Record: `doc/v6-view-build-2026-10-19.md` §3.
6. **Geometry for v6 (OPEN, measured on base symbols, stand-in view):** index overflow at H = 1,024 is
   0.34% of loads (0.68% on `none`) against the 0.1% bar, so the D1 rule returns **H = 2,048**; 13.7%
   of targets exceed Lt 1,024 and 7.9% of proofs Ly 512 in BASE symbols (fitted ids run ~0.5–0.6×, so
   ~7% / ~4–5%); 38.7% of slots with companions exceed Lp 256. The pins are NOT moved by the build; the
   fitted-id re-measurement on the encode view decides. 48,764 P2M rows (7.1%) are duplicates and are
   refused as such.
7. **Loss thresholds on the content key (MEASURED by WP-F, `doc/v6-loss-thresholds-2026-10-19.md`;
   150 rows × 5 consecutive epoch checkpoints of v5e `none` s1, CRN, n = 4 changes):** on
   `heldout_content_loss` (union) the per-read noise is sd 0.103%, max blip +0.129%, so the overfit
   rule's **1% stands (9.7 sd)** and the curriculum advance's **0.5% does not, by a hair (4.8 sd; 0.55%
   would)**; on a single ~80-row slice — what the trigger watches — 0.5% is 1.5–2.7 sd and 1% stands on
   one slice of two; `heldout_contentonly_loss` is noisier (sd 0.26%) and neither stands on it. The
   content key is NOT noisier than the union key (F8's expectation refuted; pad/eos positions are the
   noisy ones). Options for the maintainer: re-pin the advance rule at 0.75% on the union content key,
   or keep 0.5% and credit the three-consecutive-reads structure the 5-sd rule ignores, or watch the
   union key rather than the newest slice. Nothing is re-pinned by this work.

## WP-C — the evaluation side (done 2026-10-19, branch `v6/wp-c-eval`, three `S50(M7)` commits)

Stage id **S50 is PROVISIONAL** (the orchestrator allocates ids). What the other packages consume:

**Rows the in-loop eval writes (WP-B1's `Trigger.observe(step, rows)` input).** `InLoopEval.rows()`
returns `(name, value, n)` triples, logged through `MetricStore.log_eval` with
`extra = {design_sha, in_loop: true}` and `estimator = "mdlm_selfnorm_tgrid_v1"`. Order: `heldout_loss`
(union), `heldout_loss/<split>` per held-out split, then the union's class rows under their bare names
(`heldout_content_loss`, `heldout_tail_loss`, `heldout_ptr_loss`, `heldout_eos_loss`,
`heldout_contentonly_loss`, `heldout_ptr_top1_t1`, `heldout_ptr_slot_top1_t1`, `heldout_ptr_isgold_t1`),
then the same rows per split as `<metric>/<split>` with that population's `n_rows` — so a v6 trigger
reads `heldout_content_loss/<slice>` (content + pointer positions, `1/t`-weighted ratio of sums, the
ranking key) and `heldout_contentonly_loss/<slice>` (CLASS_CONTENT only, the 2026-10-18 review's
statistic). A zero-weight class in a population emits no row. `scored["classes_by_population"]` carries
the same dict per population in memory. Split names are exactly `schemas.V6_SLICES`.

**`[eval]` keys** (beside the seven that existed): `splits` (list or `"a,b"`; a non-empty SUBSET of
`data.split`'s names, default all of them), `stratified` (bool; `limit` spread over the splits by
largest remainder, ≥ 1 per split, an empty slice refused at design time), `limit_per_split`
(`{ init = 4, std = 2 }`; an explicit quota, unnamed splits take every row). `design_sha` is v=1 for
every pre-v6 design (three shas pinned in `test_eval_heldout.py`) and v=2 (slice names + quotas in the
payload) once a design holds out a v6 slice or was drawn stratified. The v5e eval-split rule is now
eval ⊆ train ⊆ view, and the design's rows are checked disjoint from `source.universe`.

**Population fixture format WP-A writes and WP-C reads** (`tests/fixtures/eval_populations_v6.json`):
`{"format": "scmd-v6-population/1" (or the v5e string), "final": bool, "populations": {<slice>:
{"names": sorted list, "names_sha256": sha256("\n".join(sorted names)), "const_ids": [...], "view_id":
..., optionally "n", "seed", "slice", "by_family", ...}}}`. `load_fixture` validates EVERY entry
(sorted duplicate-free names hashing to the sha; `const_ids` one per name; `n` the count).
`draw_slice_populations(view, n_per_slice, seed)` produces the same entries from a view whose
`splits.json` carries the five slices (pool = rows test-side in the slice's OWN split, module root
checked against the slice, one `random.Random(seed)` per slice); `v5e-population --slices
[--n-per-slice mathlib=1000,init=1000,...]` writes the file.

**Scorer keys** (`eval.<stage>_…` via `stage_keys`): a one-seed stanza (`seeds = [1]`) must declare
`min_abs_gain` and emits `eval.<stage>_single_gain.<arm>`, `_single_ci95.<arm>`,
`_single_verdict.<arm>` (better / worse / undecided; the two-seed rows are not emitted). Jobs are
keyed by `arms_by_tier = { "<run_tier>" = "<arm>" }` + `control_tier` when a stage declares them
(X-074 fix (i); otherwise by the view's arm with control `none`, as before). The population sha is read
from `populations_sha = { <slice> = "<sha>" }` at `--population-key`, else the scalar
`test1000_population_sha`. The floor row is `eval.ambient_floor_v5e_<population key>`; floors live at
`floor/<slice>/floor.json`; a slice's score at `score/<slice>/`; `load_jobs` reads only the jobs whose
manifest recorded the population's sha. `v5e-ptr` scores a causal checkpoint teacher-forced
(`arm_path = "ar_teacher_forced"`) and takes `--tree-sidecar`.

**The draft gate block** is `doc/v6-gates-draft-2026-10-19.toml` (`[S50]`, DRAFT/UNSIGNED), NOT in
`config/gates.toml`: a `[S50]` block there would fail `test_every_pre_registered_stage_is_claimed_by_
exactly_one_phase` (no plan row yet) and the producer scan's `s43*`-only rename rule.
`tests/unit/test_v6_gates_draft.py` applies both guards to the draft and scores a synthetic one-seed
campaign through `v5e-score --gates <draft> --stage S50 --population-key mathlib`. Its thresholds are
the deck's only (l1seq, 160 / 64, `min_abs_gain = 0.012`, `seeds = [1]`, `draws_min = 33`); the arm and
tier names and `draw_hosts` are placeholders; the validity bounds are copied from `[S43h]` and say so.

**Not done / left for the orchestrator.** The stop-clause reader still keys on the epoch-16 checkpoint
file (`cmd_v5e_score` filters `epochs_completed == 16`, key `…_epoch16`); the deck's "~16% of steps"
needs a `pointer_emission_epoch` key and a renamed row when the block is signed. `tt_score`'s
pre-registration keys stay `test1000`-shaped (`--population-key` overrides the name only).

## WP-F — the r4 follow-ups (done 2026-10-19, branch `v6/wp-f-r4`, six commits; S50 PROVISIONAL)

The deck's r4 revision (`~/Dropbox/LeanDLLM-literature/scmd-v6beta-arms-2026-10-19-r4-CHANGES.md`,
the maintainer's round-3 rulings D1–D9) added five things to the code; what each package consumes:

- **`[ckpt] keep_all = true`** (review F7, change #14; `5cace09`): the step-keyed keep-every-
  checkpoint switch. OPTIONAL with default false, so no committed `config_hash` moves; needs
  `retain = 0`, `pin_first = 0`, no `keep_epochs`, and `retain = 0` without it is REFUSED
  (`RunSpec.check_keep_all`; `ckpt.prune(keep_all=)` refuses `keep_last = 0` alone). Allowed under
  `[curriculum]`; on `as_dict()` and so on the `start` event. The v6 configs (WP-A) use it with
  `every_steps = 8410`.
- **The single-run rule, r4** (review F3, change #12; `99977ff`): `min_abs_gain = 0.02` — the
  paired-gain seed spread (lean_core −0.012975 vs −0.032192 = 0.0192, rounded up;
  `tests/fixtures/v5e_paired_gain_spread.json` carries the four arms' pairs) — and `holm = true`:
  per-arm two-sided bootstrap p (`p_two_sided`, read off the same resamples as the interval),
  Holm-adjusted over the stanza's arm-vs-control family (`holm_adjust`); `better`/`worse` need the
  adjusted p < 1 − `decision_ci` AND |mean| ≥ the floor. New rows `eval.<stage>_single_p.<arm>`
  (every one-seed stanza) and `eval.<stage>_single_p_holm.<arm>` (with `holm`); the draft block and
  its test carry both. `holm` absent = the pre-v6 rule, byte-for-byte.
- **`[curriculum]` boundaries in absolute steps** (change #15; `64001bd`): `start_step` /
  `floor_step` / `cap_step` per phase, each exclusive with its fraction. A8 is `floor_step = 5046,
  cap_step = 25230` and `50460 / 126150` under `total_steps = 756900`; the last cap is half the
  1× budget, the rule the module docstring records and cannot check.
- **`[eval].draws`** (change #14; `3489dfb`): the default stays 2; `tests/unit/test_v6_configs.py`
  requires every `configs/*-v6*.toml` to WRITE `draws = 4` (one skip until WP-A's first config).
- **The content-key re-measurement** (change #15, F8/D7; `a488997` + this commit):
  `python -m scmd.eval.cli inloop-score` runs WP-C's `InLoopEval` offline over checkpoints with
  common random numbers; `tools/measure/v6_loss_thresholds.py` gives the consecutive-read noise
  per key and each threshold as a multiple of it. **Result (`doc/v6-loss-thresholds-2026-10-19.md`):
  on `heldout_content_loss` (union) 1% stands (9.7 sd) and 0.5% does not, by a hair (4.8 sd; 0.55%
  would); on `heldout_contentonly_loss` neither stands (1.9 / 3.9 sd); on a single ~80-row slice —
  what the trigger watches — 0.5% is 1.5–2.7 sd.** Measured on 150 rows × 5 consecutive epoch
  checkpoints of `none` s1 (n = 4 changes; the 250-row design cost 37 min per checkpoint on CPU and
  did not fit the 2 h budget), which the doc states before its verdicts. Whether to re-pin the
  numbers (0.75% / 1% on the union content key) or to credit the rules' three-consecutive-reads
  structure is the maintainer's decision.

## WP-G — A1 as one knob, and A5's AR twin (done 2026-10-20, branch `v6/wp-g-a1`; S50 PROVISIONAL)

**The A1 design change and its reason.** A1 was a separate view (`config/views/v6a-ml-cst2k-encode-a1.toml`,
shard `corpus_v6_ml_view_a1`) holding only the Mathlib/Init/Std rows. That changed two things at once — the
training rows AND the universe of statements shown (the distractor pool, its popularity table, the ambient
core resolution) — against the project's one-knob-per-arm rule, and it made two of A1's pre-registered
reads impossible: the P2M and NS/Euler held-out targets are not in that view. A1 is now A0's view with ONE
key, `data.train_families = ["mathlib", "init", "std"]` (`configs/pilot40m-v6-a1.toml`; resolved diff vs A0
exactly `data.train_families` + `run.tier`). No second view build is needed; the A1 view spec is kept,
marked SUPERSEDED in its header.

**What the key does** (`scmd.train.curriculum.family_rows`, wired in `scmd.train.run.build_runner`): the
INDEX STREAM iterates the train-universe rows whose family (`module_root_v1`: mathlib, flt, ns_euler, init,
std) is named — a plain `IndexStream` over those rows. The source is untouched: its universe is still the
distractor pool and its frequency table, the eval's exclusion set and `n_examples`; the held-out slices and
the in-loop eval design are A0's; the source's `set_epoch` follows the stream's epoch counter, so the
assembly of a given `(epoch, row)` is bit-identical with and without the key
(`test_a_family_filter_restricts_the_stream_and_nothing_else`).

**Step semantics (chosen to mirror `[curriculum]`).**
- `data.n_examples` stays the VIEW's full trainable count, so `v5e.identity` is unchanged and
  `steps_per_epoch`, `epochs`, `total_steps` are A0's — budget units, not passes over the kept rows. A1 and
  A0 run the same steps under the same `optim.schedule_total_steps = 756900`, which the key REQUIRES (the
  anneal length is declared, never inferred from an `epochs` whose meaning changed). A checkpoint's
  `epochs_completed` (eval side, `step // steps_per_epoch` when the step is a whole number of epochs,
  None otherwise) is therefore an A0-equivalent budget epoch.
- The STREAM's epoch is one pass over the kept rows (stand-in: 226,829 rows → 3,545 steps per pass → ≈ 71
  passes in the 1× budget, ≈ 213 in the 3× trunk) and its digest covers exactly those rows.
- `TrainConfig.train_families` records `{families, n_rows, rows_sha}` (omitted when unset, so every
  existing checkpoint resumes), so a resume under another filter or against a view whose family
  composition moved is a `ConfigDrift`; the `start` event carries the same plus `n_universe`.
- Refused: an unknown family (a slice name such as `p2m` included), a duplicate, a bare string, a non-shard
  source, the combination with `[curriculum]`, `ckpt.keep_epochs`, `ckpt.every_steps = 0`, no
  `schedule_total_steps`; at build time an unmapped module root and a filter keeping 0 rows.
- NOT a `MATCHED_FIELDS` member (the arm's knob): `matched_pair_diff(A0, A1) == {}`; the resolved config
  carries the difference. `configs/micro.toml` declares it at `[]`, as it declares every optional key (its
  hash moves, and `test_train_tree.py` pops it as an inert key); no other committed config's hash moves.
- Bitwise resume: in-process across a fresh runner inside the second pass (`test_train_v5e.py`) and across a
  new interpreter (`test_family_filtered_resume_is_bitwise_across_a_new_process`, `test_train_loop.py`).
- A1's 1× cooldown branch must carry the same `data.train_families`: the trunk's TrainConfig records it and
  `require_branchable` refuses a branch that drops it.

**A5 — the AR twin landed.** A causal model carries the v6 tier with NO code change: `core_shown` acts per
position (the encoder anchors core tokens in the target and slot memory, which neither arm makes causal;
`Scmd.core_input` adds `ptr_in(pooled_j)` at a decoder-input position from that position's own token).
`tests/unit/test_model_v6_ar.py`: `PILOT_V6.matched_ar()` differs in `causal` alone with the same parameter
count; the causal ambient-core decoder's logits before position i are bitwise unchanged when every token from
i on (shown core, unshown core, pointer) is replaced, and do change at i; natural AR trains on it with the
core rows receiving gradient. `configs/ar40m-v6.toml` = `pilot40m-v6-none.toml` + `run.arm = "ar"`, run tier
`ar40m-v6` (the `ar40m-v5e` pattern: a run tier, no model tier registered), `ar_scoring = "natural"`, A0's
diffusion knobs restored. `matched_pair_diff(A0, A5)` reads exactly X-074's ruled cost — `pad_weight`
0.1→1.0, `eos_terminator` True→False, `ar_scoring` all→natural — and nothing else; no host admits the tier.

**Found by WP-G, FIXED by the integrator on 2026-10-20 (the shared config retired):** `pilot40m-v6-cd1x.toml` sets `run.tier = "pilot40m-v6-cd1x"`, and
`TrainConfig.tier` is in the resolved config `require_branchable` compares but not in `ckpt.BRANCH_ALLOWED`:
`require_branchable(TrainConfig(A0), TrainConfig(cd1x))` raises `NotBranchable` on `tier:
'pilot40m-v6-none' -> 'pilot40m-v6-cd1x'`. As committed, every arm's 1× cooldown branch is refused unless
launched with `--set run.tier=<the trunk's tier>` (or `tier` is admitted to `BRANCH_ALLOWED`, a WP-B2 decision). **Fix taken:** neither — the shared config is deleted and every arm's 1× branch is the arm's OWN config with `--set optim.schedule_total_steps=252300`; the cooldown fraction needs no override (16,820 / 252,300 = 50,460 / 756,900), the tier and every arm knob (A1's `data.train_families`) carry over, and `tests/unit/test_train_v6_configs.py` proves, for A0, A1 and A5, that the resolved diff is that one key, `require_branchable` admits it, the LR equals the trunk's up to step 235,480 and the decay starts exactly there; a branch that renames the tier stays refused (kept as a guard).

## WP-H — the evaluation pieces the arms' reads lacked (done 2026-10-20, branch `v6/wp-h-eval`; S50 PROVISIONAL)

Four things the r4 deck reads and no code produced. Each is a `v5e-score` row (or, for X-087 (ii)/(iii),
a post-hoc table), tested on synthetic campaigns; the draft block `doc/v6-gates-draft-2026-10-19.toml`
carries the new keys and `tests/unit/test_v6_gates_draft.py` holds it to the gates file's two guards and
scores a synthetic four-arm campaign through it end to end.

**1. The A1 bridge check (X-080, r4 ruling (9)) — `eval.<stage>_bridge_{n,gain,ci95,pass,ci_inside}`.**
`v5e-score --bridge-reference <per_target.jsonl> --bridge-reference-sampler <signature>
[--bridge-reference-column none.seed1.e100]`, read on the stage's `bridge_slice` (mathlib) only.
`scmd.eval.v5e_score.bridge_check` pairs the stage's `bridge_arm` (a1, seed 1, headline epoch) with the
reference column BY TARGET NAME over: the population fixture's `carry_entries` with `stmt_identical =
true` ∩ the scored population ∩ the reference's targets, minus the targets EITHER side's floor reaches
(the complement, as `decide` scores; a choice stated in the code). Statistic: mean of pass@32(a1) −
pass@32(reference) (Codex's estimator), its target-bootstrap percentile CI (the decision rule's
resampler, `decision_resamples`/`decision_seed`); `bridge_pass` iff |mean| ≤ `bridge_tolerance`.
`bridge_ci_inside` (CI ⊂ ±tolerance) is REPORTED and decides nothing: whether the bridge must also
require it is a pre-registration choice this package does not make. A failed or refused bridge is a
validity failure — every arm's single-run verdict is `undecided`, "UNREAD … ['bridge']" (r4: "or no arm
is read").
- *Like with like.* A draw job's sampler is compared as `sampler_signature(manifest["sampler"])`:
  `confidence/steps=32/T=0.7` ([S43f]'s headline), `l1seq/steps=512/T=0.7` (X-064's sequential sampler);
  `early_exit`, `compact`, `shared_memory`, `oom_halve`, `batch` are left out (each documented as the same
  per-row distribution), every other key — an unknown one included — is in. A pair under different
  signatures, different per-target draw counts, ≤ 32 draws, no identical target, or a population with no
  `carry_entries` is REFUSED. A `per_target.jsonl` records no sampler, so it is DECLARED; a
  `<file>.meta.json` beside it (written from the job's own manifest) wins and a disagreeing declaration
  is refused.
- *The reference that exists.* [S43f]'s committed per-target files (`/data/scmd/data/s43f_v1/
  score-headline/per_target.jsonl`, column `none.seed1.e100`, 160 draws) are the PARALLEL confidence
  sampler — like-for-like only for a parallel-sampler a1 read. For the deck's primary l1seq read the
  like-for-like reference is the post-mortem's l1seq re-draw of `none` s1 e100 on the 1,000
  (`/data/scmd/data/x064_draws/l1seq160/full1000/seed1/none` + `full1000/verdicts/seed1.jsonl`;
  `doc/v5e-postmortem-2026-10-12.md` §4c), which was only ever scored into aggregates.
  `tools/measure/bridge_reference.py` turned it into the reference file **`/data/scmd/scratch/v6/
  bridge-ref/none-l1seq-s1-e100.per_target.jsonl`** (+ `.meta.json`: sampler `l1seq/steps=512/T=0.7`,
  160 draws per target, 1,000 targets, the [S43f] floor's 119) — its complement pass@32 re-derives
  §4c's **0.2254** (881 targets) exactly, and the parallel file's 0.1025. Statement-identical carried
  keys: 805, all in the reference, 793 in the scored population (the bridge pairs identical ∩ the
  scored names ∩ the reference, and 12 identical keys are not names of the provisional fixture's
  mathlib population); 691 after the v5e floor (fewer after v6's own floor) — re-derived when the
  fixture is final (WP-M V12-g01). Caveats: the
  re-draw ran on mixed cards (RTX 5080 / 4090, chunked) — harmless for a level comparison between two
  different models, which GAP-M7-008's one-card rule (a PAIRED difference of one checkpoint) does not
  cover; and the reference assumes a1 draws at `steps = 512` — if the v6 `Ly` decision moves the draw
  budget, the signatures differ and the bridge refuses until a reference is re-drawn or the stanza
  amends the comparison.
- *The fixture.* WP-A's `eval_populations_v6.json` carried only the carry COUNTS. `splits2.
  population_fixture` now writes the mathlib entry's per-entry record `carry_entries: [{key,
  stmt_identical, decl_uid_matched}]`, and the committed (provisional, stand-in) fixture gained it from
  the stand-in view's own `splits.json` (sha = the fixture's `splits_sha256`; 975 entries / 805
  identical / 759 uid-matched, equal to its `carry` counts — a test pins it). The encode view's rewrite
  (`cli2 splits --reuse … --population-fixture`) carries it through `restrict`.
- *Gate keys (draft):* `bridge_arm = "a1"`, `bridge_slice = "mathlib"`, `bridge_tolerance = 0.02`
  (`BRIDGE_TOLERANCE_DECK`), `bridge_reference = "s43f none e100"`; `a1` joins `arms`/`arms_by_tier`
  (tier `pilot40m-v6-a1`, the config's real one) and its single-run rows join `required_measurements`.

**2. Gold and corrupt controls per slice — `eval.<stage>_gold_accept_frac.<slice>`,
`eval.<stage>_corrupt_accepted.<slice>`.** [S43f] ran them per ARM (`controls/<arm>/{gold,corrupt}/` +
`{gold,corrupt}.verdicts.jsonl`, gold 997/1,000, every near miss rejected) and recorded them in prose
only; [S43h] ran none. `v5e-score` now reads `controls/<population key>/` with the same layout whenever
the stage declares `gold_accept_frac_min` (`v5e_cli.load_controls`: a decode error or an unverified gold
is a failure; a near miss with no pointer to move is EXCLUDED and counted). Bounds — the DECK's validity
line (A0's slide: "gold ≥ 0.99, corrupt 0 accepted"), NOT [S43h]'s, which declares none: `gold_accept_
frac_min = 0.99`, `corrupt_accepted_max = 0`. A control that is absent, drawn over another population,
or empty is a validity failure (the slice is UNREAD), never a pass. One control per (view, slice), not
per arm: the deck says "per arm"; arms that share a view decode a gold proof identically (`gold_text`
reads the view, and A0/A1/A5/A2/A8 share the v6 view and core), so per-arm runs would be byte-identical
— A4 (tree) has its own control path (`tools/measure/tree_gold_control.py`) and A6 needs its own view.
If the maintainer wants per-arm controls regardless, the layout extends to `controls/<slice>/<arm>/`.
[S43f]/[S43h] declare no control key and score byte-for-byte as before.

**3. X-087 (ii)/(iii) — `tools/measure/v6_strata.py`, post-hoc tables, NOT decision rows.** From a scored
campaign's `per_target.jsonl` and the view: gold length = the stored proof stream's length (one id per
hole at assembly, i.e. the assembled gold length before `<eos>` — the post-mortem's binning), bins
1–8 / 9–16 / 17+; foundation stratum = the gold (write set `w` ∪ `proof_holes`, target excluded,
through `consts.jsonl`) cites a constant whose module root is `Init`/`Std`, or one in `--ambient` (a
`scmd-view-core/1` list matched by `decl_uid`, e.g. `config/views/cores/ambient500.json` once
`cli2 cores --recipe ambient500` writes it; it does not exist yet). Per column: pass@32 on the floor's
complement, `n_short` (≤ 32 draws, counted, never scored); per non-control column: the paired mean vs
`--control` and its target-bootstrap CI. Tested on `build_view(v6_slices=True)`.

**4. X-087 (i) — the `deps_removed` ablation source for the draw path.** `V5eSource.from_host` refused
every ablation because the §9 ablations (`scmd/data/ablate.py`) rewrite PRE-v5e examples: v5d's
`DepsRemoved.apply` expands each pointer label back into the premise's text, which has no meaning on a
v5e proof stream of holes. No design decision was needed, because the v5e definition already exists at
the assembler — `scmd/data/view/assemble2.py:57-66` (`ABLATIONS = ("deps_removed",)`: each gold slot
replaced by a distractor matched to its stratum from the same pool, slot count kept, no gold constant
re-entering through the context; `acknowledged=True` and `strict=False` required) and `collate_v5e`
(the gold proof withheld) — written for [S43f]'s report-only `eval.s43f_deps_removed_ratio` and never
wired to a source. WP-H wires it: `from_host(ablation=DepsRemoved(acknowledged=True))` (the
acknowledgement IS constructing that object; any other ablation still refused) builds the assembler
with the control and `strict=False`; the source collates with `allow_ablation`, and its `__call__` —
the training and in-loop entry point — REFUSES it. `v5e-draw --ablation deps_removed` (refused with
`--gold`/`--gold-corrupt` and on a tree job) records `ablation` in the manifest; `label_jobs` names the
job `<arm>+deps_removed` (its own `per_target.jsonl` column, never a headline or decision job), and the
scorer emits `eval.<stage>_pass32_deps_removed.<arm>.seed<s>` and `eval.<stage>_deps_removed_ratio.<arm>`
(report-only) — which also gives [S43h]'s required `eval.s43h_deps_removed_ratio.*` a real producer
(they cleared the producer scan only on an over-broad template before). The draft adds
`eval.s50_deps_removed_ratio.a0`.

**Not done / open.** X-087 (iv) (pointer-first order, pointer-block temperature) — no sampler support.
Two pre-registration choices are surfaced, not taken: whether the bridge needs `bridge_ci_inside`
as well as |mean| ≤ 0.02, and whether its population should be the complement of BOTH floors (as
implemented) or every identical row. The draft's tier names stay placeholders except a1's.

## WP-I — the tree-print step on v4.34.0 (done 2026-10-20, branch `v6/wp-i-tree`; scmd-bench `v6/wp-d`; S50 PROVISIONAL)

**The port (scmd-bench `v6/wp-d`, 855a617, on WP-D's ac702ba).** `exp/tree-print` (79cbcaf, aa33f53, 67cd1bf;
v4.33.1) imports `ScmdOracle.Mutate` for the `strip_paren` pipeline's helpers and its `Request` carries mutate
mode's fields; a cherry-pick conflicts in 9 hunks over 3 files. Re-implemented instead: the helpers
`tree_print` calls (`normHyg`, `normTacParen`, `guardTree` and its guards, `stripW`, `firstDiff`,
`cdotScopingParens`, `parseProof`, `kindCats`, `tryIO`) are COPIED byte for byte into
`ScmdOracle/TreeNorm.lean` (namespace `ScmdOracle.TreeNorm`, so a later merge of `exp/proof-syntax-mut`
cannot collide); `TreeIn.lean`/`TreeEscape.lean`/`TreePrint.lean` are `exp/tree-print`'s with only their
import and `open` changed; `Request` carries `treePrint`/`tree` BESIDE WP-D's `audit`; no mutate mode, and
K10 (the per-request wall-clock limit) not ported. **No Lean API changed in a way the printer felt**: the
v4.34.0 compiler took every file unchanged. Oracle rebuild (`lake build` under `systemd-run --user --scope -p
MemoryMax=16G nice -n 10 taskset -c 12-31`): 37 jobs, **6.4 s wall, peak RSS 1.63 GB**
(`/data/scmd/scratch/v6/tree/wpi/oracle-build.log`). scmd-bench tests: unit **442 passed, 2 deselected**
(426 + 16 in `tests/unit/test_tree_json.py`, which also pins "no `ScmdOracle.Mutate`, `tree` beside
`audit`"); lean tier (`test_tree_print.py`, `test_rowcheck.py`, `test_syntax_probe.py`) **12 passed**.

**The gold measurement (node1, 2026-10-20, at 855a617; recorded in scmd-bench 1282ce6).** WP-D's 50-module
smoke on ORIGINAL text (`/data/scmd/scratch/v6/tree/orig`, 1,502 rows, R1 = R2 = 1,502): every gold tree
handed back AS A TREE to `tree_print`, every print checked by the kernel-mode verifier (`v5e_verify`, audit
`auto`: the oracle's axiom audit on Init/Std), one checkout for both —
`tools/measure/tree_gold_control.py --source raw --population all [--strip-paren]`, output
`/data/scmd/scratch/v6/tree/wpi/gold-{asis,strip}/` (`control.json` `by_family`).

| family | rows | as parsed: printed / `eq_p` / **accepted** | print = stored print | parens stripped (model shape): printed / `eq_p` / **accepted** |
|---|---|---|---|---|
| Init | 456 | 456 / 456 / **456** | 456 | 456 / 456 / **456** |
| Std | 76 | 76 / 76 / **76** | 76 | 76 / 76 / **76** |
| Mathlib | 623 | 623 / 623 / **623** | 621 | 623 / 623 / **623** |
| NS/Euler | 264 | 264 / 264 / **264** | 259 | 264 / 263 / **263** |
| P2M | 83 | 83 / 83 / **83** | 81 | 83 / 83 / **83** |
| **all** | **1,502** | 1,502 / 1,502 / **1,502** | 1,493 | 1,502 / 1,501 / **1,501** |

- **Escapes used: 0** in both runs — these are parsed trees, not renders of the K = 500 tree vocabulary, and
  no corpus v6a tree sidecar exists yet; escapes are exercised on the mini fixture only
  (`tests/lean/test_tree_print.py`: term, tactic, slot key, root, and the unparsable text).
- As parsed: 0 `bad_tree`/`escape_parse_error`/`print_error`/`parse_back_error`, 0 guards fired, D24
  `eq_p` modulo choice 1,502. The 9 prints that differ from the stored print are all the redundant-paren
  class 79cbcaf recorded at v4.33.1 (`… := (f …)` in a `calc` step), all accepted. `print_ms` max 14 / p50 1;
  2 min 52 s wall for print + re-parse + verify, peak RSS 4.0 GB.
- Parens stripped (`--strip-paren`: every `Term.paren` lifted except a `·`-scoping one, `scmd.data.tree.canon`'s
  rule — the shape a model's tree has): 3 guards fired; the one miss is NS/Euler's
  `(zeroSection (D := x₀)).contDiff`, printed without its parens (`eq_p` false, rejected `Invalid argument
  name D`) — the `strip_paren` residual mutate mode measured (R1 0.998607 at v4.33.1). Lifting the
  `·`-scoping parens too (a tree no model emits; `gold-strip-all/`) adds 3 rejections (`(· ▸ rfl)`, `(‖·‖)`
  ×2), which is why the data builder keeps them.
- **Against v4.33.1** (`exp/tree-print`): 203/203 sampled gold trees text-identical and `eq_p`; kind cover
  635/635 `eq_p` (29 redundant-paren prints, all accepted); 110 escape rows of the sidecar 110/110 printed,
  106 `eq_p`, 108/110 accepted (67cd1bf). v4.34.0 reproduces the as-parsed result on v6a's five families and
  the same two residual classes; the escape half is not yet measurable on v6 (no sidecar).

**The print step in the scorer path (LeanDLLM, this branch).**
- `scmd/eval/v5e_tree_print.py` (new) holds the logic that lived in `tools/smoke/tree_micro.py`
  `print_tree_jobs`: `tree_renderer` (names from the RECORD by `v5e_draw.tree_names`, the re-assembly at the
  manifest's load only checked; `render.to_plain` → `to_lean_json`), `print_jobs` (every `ok` tree of every
  job in ONE `tree_print.print_trees` pass; a record gains `text`/`proof_sha` or `decode_error`
  `render_error:…` / `tree_print_failed:<status>`, plus `tree_print`, `eq_p`, `tree_sha`; a naming refusal
  `DrawError` stops the pass), `write_printed_job` (WRITE-ONCE; `draws.jsonl`, `prints.jsonl`, then the
  manifest LAST with `printed_by` = `TEXT_LAYER_KEY` {tool, oracle commit/binary sha, pins}, `printed_from`
  {raw job, its `draws.jsonl` sha256}, `print_counts`). It refuses a non-`TreeSampler` job and an
  already-printed layer. The smoke now calls it.
- `v5e-print-trees` (registered beside `v5e-draw`/`v5e-verify`): `--draws J… --out O…` (paired, one pass),
  `--config/--set/--host` + `--tree-sidecar` (the renderer; a job drawn on another view or tree vocabulary is
  refused), `--release/--scmd-bench/--spec` + caps (`v5e_verify.check_pins` →
  `tree_print.bound_tree_rowcheck`; a checkout without `TreePrint.lean` is refused). A campaign draws a tree
  arm OUTSIDE `draws/` (e.g. `trees/<arm>/seed<s>/epoch<e>`) and prints it INTO `draws/`, where `load_jobs`
  reads it and refuses a raw tree job.
- `tools/measure/tree_gold_control.py`: `--scmd-bench`/`--spec` REQUIRED and used for the print AND the
  verdicts (the v4.33.1 default pins `~/scmd-bench-tree-print` / `~/scmd-bench-probe` 9491050 are gone;
  `--verify-scmd-bench`/`--expect-verify-commit` still name a second checkout when wanted); `--audit-mode`
  (default `auto`), K10 off by default, `--population all`, `--strip-paren`, a `by_family` table. The v5e
  smoke spells its old checkouts out (`tree_micro.ORACLE_ARGS`), so its path is unchanged.
- Tests (no Lean): `tests/unit/test_eval_v5e_print_trees.py` (5) — a tree job printed once into a scorable
  layer with a fake oracle (counts, failure classes, one request per distinct tree, write-once, raw job
  untouched), the refusals, the real CLI's binding, and **a six-job tree campaign printed in one pass,
  verified by `v5e_verify.verify` and scored end to end by `v5e-score`** (an unfinished draw is a failure,
  the arm printing more accepted proofs gains); `tests/unit/test_tree_lean_drivers.py` +3.

**What remains for X-082's scoring path:** the corpus v6a tree sidecar (`scmd.data.tree.build` on the v6
view) and a `configs/pilot40m-v6-tree.toml`; the full v6a tree dump; and, once the sidecar exists, the
gold control through the RENDERER (`tree_gold_control.py --source sidecar` on v6, which also measures
escapes). The print step itself no longer blocks.

## WP-J — the pointer-at-sampling controls (done 2026-10-20, branch `v6/wp-j-sampler`; S50 PROVISIONAL)

X-087 (iv), r4 change row 19. The v5e training review (2026-10-18) found the pointer policy present
under teacher forcing (top-1 within the pointer block 0.48, rank ≤ 16 0.95) and gone at sampling
(sampled pointer share 0.014–0.036 against gold 0.12–0.15). The deck's eval-only diagnosis asks three
sampler-side controls; none existed. A POINTER id is any output id `>= V_out`
(`heads.output_vocab(model.cfg)` = tokenizer vocabulary + named core, the `IdLayout` boundary
`v5e_draw`'s `n_ptr` counts); core ids are not pointers. `V_out` is read only when a knob is on.

**The rules, as implemented (`scmd/model/sample.py`, `SamplerConfig` docstrings carry the full text).**
- `ptr_first: bool = False` — within each step's take budget (`_quota`, `max_take_per_step`, the policy
  seam and `seq_prefix_*` all applied first), positions whose CHOICE is a pointer are taken before content
  positions; the choice is the id about to be committed (the draw on a rankable row, the argmax on R10's
  unrankable fallback). Each class keeps the active ranking's order and `_topk_mask`'s tie-break (two exact
  top-k passes, not a shifted key); the take COUNT is `min(quota, eligible)` as before, so the loop length
  and the generator use are unchanged at one take per step. Under `max_take_per_step = 1` (l1seq): if any
  eligible position's choice is a pointer, the highest-ranked such position is committed, else the
  highest-ranked content one. Under l1 the step's takes are settled pointers first. `conf_threshold`
  still applies after.
- `ptr_temperature: float | None = None` — the draw distribution becomes `q(x) ∝ p(x)^(1/T_x)`, `p` the
  step's normalised distribution over the ids the draw is restricted to, `T_x = ptr_temperature` on the
  pointer block and `temperature` elsewhere. It moves both the within-block shape and the pointer block's
  share. Taken on log-probabilities because two temperatures on two blocks of RAW logits are not invariant
  to the logits' offset (tested). `None` is the shipped `logits / temperature` (same expression, same bits);
  a value equal to `temperature` is the same distribution, not the same bits. Refused at `temperature = 0`
  and at `<= 0`. Truncation applies after it; an l1 re-draw (`ViewGrammar.settle`) uses the same tempering;
  ranking keeps the untempered probability of the drawn token.
- `ptr_slots_min: int = 0` — at every step but the last, per row: `need = min(ptr_slots_min, reachable) −
  distinct`, with `distinct` the distinct pointer ids committed so far and `reachable` the distinct pointer
  ids the row can ever commit (fixed at step 1). While `need > 0`, a CANDIDATE is an R10-eligible masked
  position whose `PTR_SLOTS_TOPK = 4` most probable ids include a finite NEW pointer id. A row with a
  candidate draws, at every candidate, from its new pointer ids only (inside the step's single categorical
  call over the same shape — no extra RNG; at T = 0 the most probable new pointer) and takes only
  candidates, at most `min(quota, need)`, in the active order (key: the untempered probability of the drawn
  pointer). A row without a candidate steps as usual — so the minimum is enforced whenever the model offers
  a new pointer in its top 4, and is NOT a guarantee (`Sampled.ptr_forced` counts forced commits). A row
  with fewer reachable slots than the minimum is CAPPED, not refused (`Sampled.ptr_slots_capped`), because
  a 0-slot target is ordinary; refused outright: a negative value, one above the canvas, or one above the
  model's pointer axis (no row could meet it). An l1 re-draw of a forced take is unrestricted — legality
  wins. `PTR_SLOTS_TOPK` is a module constant, recorded beside `ptr_slots_min` in the manifest
  (`ptr_slots_topk`), so changing it changes the sampler signature.

**Inertness.** `tests/fixtures/sampler_ptr_knobs_golden.json` holds 12 seeded draws (two batches of 6 sharing
one generator, six schedules: greedy, the headline parallel draw, l1seq, `top_k` + eligible domain + greedy
pad policy, `eos_mode = cut` + early exit, the positional sequential prefix) — ids and the generator's state
— recorded at `fd211fa` BEFORE the knobs existed; the knobbed sampler at defaults (implicit and explicit)
reproduces every one. Every pre-existing sampler test passes unchanged. The X-064 early-exit exactness
(same text, same generator state) holds with all three knobs on (tested on a model that exits).

**`v5e-draw`.** `--ptr-first`, `--ptr-temperature T`, `--ptr-slots-min K`; `confidence_knobs` /
`confidence_sampler_entry` (`scmd/eval/v5e_cli.py`) put a set knob in the manifest's `sampler` block and
leave an unflagged job's block in the [S43f] shape. The three are not in `v5e_score.SAMPLER_PERF_KNOBS`, so
each is part of `sampler_signature` and the A1 bridge's like-for-like rule refuses a knobbed job against an
unknobbed reference (tested both ways). Refused under `--sampler ar` / `tree` (`_FLAT_KNOBS`); an impossible
combination is refused before a checkpoint loads.

**`tools/measure/gold_path.py` decisions** (the guard
`test_a_new_sampler_knob_cannot_be_added_without_someone_deciding_about_this_tool` was red at `fd211fa` on
`compact`/`early_exit`/`shared_memory`, added by X-064 without a decision): `early_exit`, `compact`,
`shared_memory` are MODELLED AS NO-OPS (an exact shortcut; a per-row skip of finished rows whose draws are
the same per-row process; the same decoder function through another kernel schedule — none moves the
per-row distribution `rollout` prices; their T > 0 regime needs `max_take_per_step = 1`, still refused);
`ptr_first`, `ptr_temperature`, `ptr_slots_min` are UNMODELLED AND REFUSED (each changes the take or the
draw). Recorded beside `_MODELLED`; the guard's expected set is updated and it passes.

**What the diagnosis needs, and what is not done.** Per A0 endpoint: the headline (or l1seq) job plus one
job per knob — e.g. `--ptr-first`, `--ptr-temperature 1.5`, `--ptr-slots-min 1` — each read by its
manifest's `emitted_pointer_share` against the gold share and by pass@32 through `v5e-score`. No knob
value is pre-registered here, and none is measured on a real checkpoint (no GPU in this package); an
untrained tiny v5e model shows the levers move the pointer count in the expected direction only.

## WP-K — the rulings of 2026-10-20 in code (done 2026-10-20, branch `v6/wp-k-rulings`; S50 PROVISIONAL)

**R9, H = 2,048.** `PILOT_V6` / `MICRO_V6` / `SMALL_V6` carry `index_pool = V6_INDEX_POOL = 2048` (the AR twin
is `PILOT_V6.matched_ar()`, so it follows). Index tokens are input-only ids after the pointers, so `V_out`
(3,060), the pointer ids, `out_dim` and R9's exchangeable mass (0.04015) do not move; `<c>` 4,212 → 5,236; the
parameter count gains 1,024 × d: **pilot 47,744,513 → 48,268,801, micro 7,677,697 → 7,939,841, small 407,473 →
456,625 [d]** (checked against the built `SMALL_V6`, whose R9 solve still brackets the v6 target). The contract
(`scmd.train.v5e.contract`) relaxes `index_pool` ONLY: a model pool ≥ the view's recorded H is admitted and
recorded as `model_index_pool` (only when it differs, so every v5e run's record is unchanged); a smaller pool and
every lt/ly/lp/k_max mismatch stay refused. One existing test case moved with it: the "larger pool is a problem"
case of `test_each_geometry_or_vocabulary_disagreement_is_a_problem` became a smaller pool. The v6 view specs keep
`index_pool = 1024` (it is in the building view's `view_id`; comments only).

**R1, renamed rows.** (i) `v5e-verify --dense-names` has no fixed default: `v5e_dense.default_mode` reads the
release's MANIFEST — `derive` on `scmdb/5` with `locals_dense`, `reject` otherwise — and the verdicts meta records
`dense_names_policy {effective, given, release_default}`. (ii) The tree half LANDED, offline, no Lean:
`python -m scmd.lean.v5e_dense tree-maps --trees <dump> --release <v6a> --scmd-bench <checkout> --out maps.jsonl`
derives, per tree row, the compaction's FORWARD substitution in the scmd-bench checkout (`dense_invert.unit_map`
— gate 5's derivation — checked against the served proof; the substitution is `compact.scan`'s and must reproduce
the compacted proof, else `forward_mismatch`); `scmd.data.tree.build --dense-maps maps.jsonl` renames `src`, the
leaf each substitution falls in (a local or the head of a dotted ident) and every byte offset in
`syntax`/`refs`/`term_ranges`; a refused row is a root escape under the appended ledger class
`dense_map_refused`. Tested on real fixture rows renamed away from their view names (length-changing, dotted
head, a swap): align fails before and the three-pass build reproduces the unrenamed rows' arrays exactly after;
the producer is tested against `~/scmd-bench-lead/v6-wpd` on a synthetic release.

**R2, A8.** `configs/pilot40m-v6-curriculum.toml` (header is the spec). Two `[curriculum]` keys were needed:
`watch = "union"` (the per-phase `watch` could name only a slice, and phase 0 may set none, so the first advance
could never read the union) and `delta = "relative"` (the table's rule was ABSOLUTE, `best − min_delta`; the
ruling's 0.75% is a relative change — the statistic the noise was measured in — so `min_delta = 0.0075` is read as
0.75% of the best read). Both appear in `resolved()` only off their defaults. **Eval cadence: 1,000 steps for the
whole run** (one value per run; A0 reads every 5,000): at 5,000 the phase-1 window (5,046 → 25,230) holds 4 reads
and "best + 3 stalls" first fires at the cap, at 1,000 it holds 20 and the earliest advance is step 9,000; price
~13–18% of wall-clock (~757 reads ≈ 25 h over the trunk). **Found and fixed:** `check_curriculum` refused any
`schedule_total_steps` ≠ `[curriculum].total_steps`, so A8's 1× branch (its own config with
`--set optim.schedule_total_steps=252300`) was refused, and moving `curriculum.total_steps` too is refused by
`require_branchable`; a shorter schedule is now admitted iff it ends at or after the last boundary (126,150), so the
branch is the one key and admissible (tested with A0's other arms).

**R12, A1b.** `data.train_subsample = {n, seed}`: the n train-universe rows with the smallest
`sha256("scmd/train-subsample/v1/<seed>/<const id>")`, iterated by the index stream only — `train_families`'
plumbing exactly (record, start event, resume drift, refusals, plus refused beside `train_families`). It is a TRAIN
key, not a view change, so no view code and no `view_id` moved. `configs/pilot40m-v6-a1b.toml`: `n = 226829` is
A1's kept-row count on the STAND-IN view and must be re-pinned on the encode view (a test asserts the equality once
`corpus_v6_ml_view` exists). `configs/micro.toml` declares it inert (`{}`), the only other config whose hash moves.

**R8, R10, R11 in the draft block.** `a2_clip_norm_rule` / `a2_clip_norm_base` and the required row
`train.a2_clip_ratio_median`, which `tools/measure/pad_norm_content.py`'s record now carries (`gate_row`);
`bridge_ci_decides = false` and the clause's "not decided" replaced by the ruling; controls per (view, slice), with
A4's tree view gated on its own `tt.gold_control` (one tt-score run per slice). R4–R7 needed no code here (R4 is an
operations order; R5–R7 are WP-E's, still not started).

**Not done.** WP-E (A6). The A8 phase-keyed eval cadence (a code change; not built). A1b's n re-pin and every
placeholder waiting on the encode view. The A2 ratio measurement (GPU host, needs an A0 trunk checkpoint).


## WP-E2-model — A6 phase 2, the MODEL half (done 2026-10-20, branch `v6/wp-e2-model`; S50 PROVISIONAL)

Six commits on `v6/wp-e2-model` (from 82f4846), all INERT for every existing tier: `af843ac` (the golden),
`74fb312` (collate, M5), `ca3b25e` (model input/output, tiers, [S9]), `14e2877` (R14 noise + objective),
`c23e8b9` (sampler + decoder), and the smoke + this section. Rulings implemented: R5 (no static core rows),
R6 (anchor-only input, pointer output over declarations, numbering derived after decoding), R7 (`|D|` = 2,048,
provisional, a data contract only), R13 (stub entries, P-5's mention-pooled anchor), R14 (coupling at draw time).

**The interface.** WP-E2-data's contract `scmd/data/view/dv_example.py` (`scmd-dv-example/1`, committed on
`v6/wp-e2-data` at 65d677b, not on this branch) is read BY FIELD NAME in `scmd.train.dv.collate_dv` — the thin
adapter — which imports nothing of the view. The tests build the contract's three dataclasses field for field in
`tests/unit/_dv_standin.py` from `allocate()`'s own output (not edited). Integration = replace the stand-in's
dataclasses by the real imports; the adapter needs no change.

**Input (R6 / P-5).** An entity occurrence reads `pos + role + KIND[kind] + is_decl · DECL + anchor` — no per-id
row, no `|D|`-shaped table (`scmd/model/dv.py`). Anchors: an entry head → the entry's pooled vector through
`ptr_in` (as `core_shown`'s late anchoring); an R13 stub → the mean encoder state over its mentions in the entries
and the target; a statement binder read by the decoder → the encoder's final state at the binder; a binder in the
same stream → its layer-0 state (identity) at input, plus, for a PROOF binder, a zero-initialised copy of its
state at the input of decoder layer `dv_bind_layer = n_dec // 2` (`DvModule`'s docstring argues the choice: the
binder has had half the stack to bind its content, the use has half to read it; layer 0 is identity only, the
last layer leaves nothing to use it with; every layer costs `n_dec` gathers and `n_dec·d²`). An unresolved
declaration reads a learned UNKNOWN. Inside an encoder pass, where another entry's pooled vector does not exist
yet, identity across an entity's occurrences is its first in-stream occurrence's layer-0 state.

**Output (R6).** One softmax over `[V_out | K entries | Lt target positions | Ly proof positions | ALLOCATE × 4
kinds]` (`DvLayout`): a syntax token, a pointer at a declaration (entry head; target binder only; proof position
`q < t` that is a committed declaration or — training only, because R14 masks a binder with its uses — still
masked), or ALLOCATE of a kind (Q8 option 1). The entry block is the pointer head's bilinear score against the
pooled keys (`balance` shared), so it is permutation-equivariant; no id number enters or leaves.

**Tiers.** `pilot_v6_dv` / `micro_v6_dv` / `small_v6_dv` = the v6 tiers with `dv`, `n_core = 0` (R5),
`index_pool = 0` / `anchor = "none"` (D1 drops η), `pool_own = False` (P-2: companions are entries),
`n_roles = 0` (the contract carries no row kind), `r9_calibrate = False`, `dynamic_size = 2048`,
`dv_bind_layer = n_dec // 2`. Params [d] = built: **pilot 47,488,005**, micro 7,418,373, small 338,885 (v6
twins 48,268,801 / 7,939,841 / 456,625). `tier_key` gains a DV component on DV tiers only.

**[S9] restated (design note §3).** fp64, `small_v6_dv`, K = 7 entries incl. a stub, 200 random entry
permutations with every entry reference relabelled: max relative error **9.2e-16** (gate 1e-12); fp32 4.1e-7
(gate 1e-5); negative control (proof entry pointers not relabelled) 0.917.

**D6 + R14 (Q9 (c)).** `noise.corrupt_coupled`: one coin per merged unit (a proof declaration's tactic unit or
position ∪ every unit holding a use; union-find, agreeing with `dv_example.coupled_units`). Measured: per-position
mask rate = t (0.3) at all 12 positions within 4 sd over 40,000 draws, for p_tac 0 / 0.5 / 1; D6 on every draw;
`tactic_atomic_frac` 1.0 on the original spans; the closed-form NELBO within 2% over 200,000 draws.
`objective.DvObjective` is MDLM's default estimator over the joint columns; the 1/t weight is unchanged.

**Sampler / decoder.** `model/dv_sample.DvSampler` (confidence order; D6: a pointer only at a declaration
committed in an EARLIER step; the l1 grammar mapped: static entity placeholders BAD, every DV column a NAME,
⟨self⟩ a static NAME). `data/view/decode2.decode_proof_dv` re-runs `allocate` over the served entries + target +
decoded proof (numbering derived after decoding), checks the pre-proof numbering equals the producer's, and writes
`render_pointer` names for constants, `stmt_names` (else fresh) for statement binders, `fresh_name(kind, d)`
(`x₄`, `h₁₂`) for proof declarations. Fake-model end-to-end: allocator example → collate → sampled columns = gold
→ `intro x₄\n  exact _root_.Foo.bar x₄ h` with the producer's D-ids.

**Smoke** (`test_model_dv_smoke.py`, cpu tier, 1,000 steps, one thread, 53 s): loss 5.17 → 0.10; pointer-over-
declarations accuracy on the all-mask canvas 0.000 → **0.943** (entry pointer by content **0.83**, chance 0.167;
proof binder 1.00; target binder 1.00). **Finding:** at the shipped `init_std = 0.02` without R9 the content
pointer sits at chance for 2,000 steps at this toy scale — and so does the SHIPPED non-DV `small` pointer head on
a pure copy task (measured while building this), a small-init saddle (four `N(0, 0.02)` maps in the pointer
logit's path) that the shipped tiers leave through R9's `ptr_q` rescale. The smoke therefore runs at
`init_std = 0.1`; a real A6 run needs R9 restated over the declaration count, or an equivalent pointer-scale
init, BEFORE launch.

**Inert.** `tests/fixtures/model_dv_inert_golden.json`, captured at 82f4846 before any DV code: all 40 registered
tiers keep their state_dict keys/shapes, n_params, seeded draw, global-RNG consumption and `tier_key`; micro_v6
is bit-identical through decode, MdlmObjective and ConfidenceSampler; `test_model_tree_inert`,
`test_model_v5e_defaults`, `test_flat_inert` pass. `corrupt`, `decode_proof`, `encode`/`decode` are unchanged.

**Left for the integrator (not built here).** (1) Swap the stand-in for `scmd.data.view.dv_example` and add a
DV train source (the `V5eSource` analogue: serialise → `DvExample` → `collate_dv`), the run contract
(`dynamic_size` vs the view's pinned |D|, no index pool) and the run wiring of `DvObjective`/`encode_dv`.
(2) R9 restated over the declaration count (or a pointer-scale init) — see the finding above. (3) [S9] at the
pilot tier on real entries and [S10] `tactic_atomic_frac` under R14 (both pass here at small scale). (4) The
eval path: `v5e_draw`/verify on `DvSampler` + `decode_proof_dv`, with statement-binder names from the header
(R1 `derive`, V-2), and the A6 tokenizer's entity placeholder ids for `dv_grammar(entity_ids=)`. (5) The
contract has no per-entry row kind; restoring the role table is one field there and `n_roles` here. (6) The
mention-pooling `scatter_add` is deterministic on CPU; its CUDA determinism under bitwise resume is unverified.

## WP-E2-data — A6's data half, phase 2 (done 2026-10-20, branch `v6/wp-e2-data`; S50 PROVISIONAL)

Rulings R5–R7 and R13–R15; specification `doc/v6-dv-design-2026-10-20.md` (§5, §8, §10). The model half
(WP-E2-model, `~/LeanDLLM-v6-wp-e2-model`) builds in parallel against the contract below; the integrator merges.

**The contract (`scmd/data/view/dv_example.py`, committed alone first, `65d677b`).** `DvExample` per position:
`tok` (the tokenizer id; at an entity occurrence its placeholder — `HOLE_ID` for a constant, a local's kind row
under `cst2k_v6dv`), `dyn` (the D-id: a LABEL, never an input under R6), `is_decl`, `decl_of` (R6's input and
pointer target), `kind` (plain/term/hyp/constant/type as 0–4), `seg`, `rank` (D8: entry 0, target 1, proof 2);
per D-id `anchors` (`entry`: a shown entry's head; `local`: a binder position; `stub`: R13's one-token entry with
its `mentions`, its uses in the entries and the target, never the proof — P-5's pool), `entity_kind`,
`entity_const` (decoder-only); per example `segments`/`entries` (D8 order, tier), `k`, `k_pre`, `proof_spans`
(the [S10] atomic units, global), `couple` (R14: each proof-declared id → its proof uses) and `coupled_units`
(the reference union-find merge). `check()` asserts DV1–DV4, SegOrder, anchors and couples.
`DvSerializer.example(i, seed, epoch, capacity)` returns it, or the refused `Allocation`.

**R13, stubs.** The stub mechanism existed in phase 1 (`q5 = "stub"`); `place_stubs` now puts each stub
immediately before the FIRST entry naming it (a target-only stub after every entry), ties by the per-load
shuffle, and the anchor carries the mentions. Placement moves no count. **Re-measured** (`tools/measure/dv_capacity.py
--view …/v6a-ml-cst2k-base --rows 10000 --variants refuse_cut,stub_cut,stub_enc --fitted-geometry`, this branch at
`29a61f2`, `/data/scmd/scratch/v6/dv/cap-e2-10k`, 29:15 at 4 workers on a loaded node1, 1.9 GB) **[m]**:
`undeclared_constant` **10,000 / 10,000 under `refuse` → 0 / 10,000 under stubs**; stubs per load p50 160 / p90 248
(base geometry), 227 / 343 (encode geometry); k p50 745 / p99 1,456 / max 1,972 at the base geometry (0 loads
above 2,048) and p50 834.5 / p99 1,550 / max 2,134 at the encode geometry (1 of 9,060 served above 2,048,
0.011%; 940 rows over lt/ly not in the encode view): **R7's rule reads |D| = 2,048 on both**, as phase 1's
100k pass did. The other refusals: `unlinked_local` 668 / 539 (`this`, V-3), `undeclared_local` 467 / 1. The
pin stays provisional until the same pass runs on A6's own rebuilt view (the pipeline's `capacity` step).

**V-1 and V-2 (built).** New optional arrays, absent → the shard reads as before: `universe/view_links`
(`[fields] view_links`: every universe segment's binder links — a print's from its render's `locals`, one id per
local number, first occurrence binding; a term's structural) and `examples/stmt_term_links` (`[fields]
stmt_term_links`: a term target's links, its SPINE binders keyed by the database's statement binder ids, so a
proof use resolves by id). Both are computed by `scmd/data/view/dvlinks.py` while the names are still in the
symbols and mapped onto each local's own id (`Cst2k.name_positions`, exact under merges). The allocator reads them
in place of `print_locals`/`term_locals` and the by-name statement-binder step. **Measured on the release's first
1,500 rows** (773 emitted; `tests/unit/test_view_v6_dv_release.py`, measure tier, 3.9 GB): links and the phase-1
name rules group every local token identically on 748 of 755 loads both serve; on the other 7 the name rule
MERGES two binders of one name in a print slot that the render numbers apart (the design note's "unverified on
slots" assumption, now measured to fail rarely — the links are right). Two facts found on the way: (i) the
release's render `locals` omit a few binding occurrences (`Real.log.eq_1`'s `if h₀ : …`, a popular distractor's
equation lemma: 134 of 773 loads refused before the fix); such a symbol is filled BY NAME only when its name has
exactly one local number in the render (`view_links_name_filled`, else `view_links_uncovered` and refused); (ii)
phase 1 counted a term stream's `_` binders as entities; the links do not (a hidden binder is syntax), so k
drops by a few ids per load on term-heavy loads.

**V-3 / V-4 (reader landed and WIRED to the released sidecar).** scmd-bench released the sidecar on 2026-10-20
(`/data/scmd-bench/releases/v6a-59a84fd0825ec6e1-links/`, `scmd-links/1`, generator `627f392`, `links.jsonl` 120,538
lines, sha256 `fc5beff9…`; its README is the format). Both A6 specs carry `[fields] local_links = {path, sha256}`
(checked at load, folded into the view_id). Per row: a `this` binder with a ZERO-WIDTH `anchor` (anonymous
`have`/`haveI`/`let`/`letI`/`replace`/`suffices`, typed, untyped, with binders, term-mode) gets an inserted
declaration token `xthis` there (the decoder writes a fresh name) — followed by an inserted `:` for a colon-less
`suffices P by …` (`suffices`, `term_suffices`: the anchor is the type, so the declaration reads `⟨d⟩ :`); a NAMED
binder's anchor is its own `this` token, linked in place; uses are linked as the sidecar links them (recorded
evidence only). A row with `unlinked_uses > 0` gets NO `this` link and every `this` occurrence (linked uses and the
`unlinked` spans) becomes an unlinked placeholder, so the allocator refuses it (`unlinked_local`) — a `this` that
lexes as Lean's keyword or sits on a tactic record's start (`simp_rw [this]`, found on the release) is a local under
dynamic locals when the sidecar marks it, never syntax. V-4: a helper's declaration and uses are a local of kind
constant; a row whose helper is used ABOVE its declaration (60 of the release's 85 helpers, ≤ 81 rows) is refused at
build, `aux_used_before_decl` (the integrator's ruling). **Measured on the release's first 1,500 rows** (773 emitted,
dynamic base, `/data/scmd/scratch/v6/dv/logs/dvrel-nums.json`): served loads **755 → 770** with the sidecar,
`unlinked_local` **18 → 3**; 33 sidecar rows, 41 `this` binders inserted or linked, 7 `suffices` colons, 6 rows with
unlinked uses; 0 links unmapped. Tested on synthetic sidecars in this format and end to end through a dynamic
tokenizer.

**Report only — the `where` rows WP-A's views refuse (no change made to the A0 view).** scmd-bench: 3,541 served
proofs show `where`/`let rec`, most of them `theorem … : S where field := …` structure instances with no helper.
Measured against the views (`/data/scmd/scratch/v6/dv/tmp/where_rows.py`, rows.jsonl + the cst2k_v6 census +
`examples/row.i64` of the three WP-A views): of the 3,463 such ok rows with no helper, **1,390** are in all three
views, **340** are in none (the `[filters]`), and **1,733 are in the stand-in view but refused by the cst2k_v6 base
view** (20 of them in the base and not the encode view, for length). The cst2k_v6 census symbolises those proofs
cleanly; **1,917 of the 2,021 census-clean rows missing from the base view carry a word the floor-20 base does not
hold — 3,386 missing words, of class `label` (the instance's FIELD labels: `map_surjective`, `cast_injective`,
`eq_of_smul_eq_smul`, …), p50 one per row** — so the refusal is `tokenizer:undeclared_word` (part of the base view's
8,604), the cost of the word floor 20 ruled 2026-10-19 (decision 5), not a view code defect. It affects every arm.
Fixes, all the maintainer's: (a) a label-class floor (rejected on 2026-10-19 as a new rule); (b) read an instance's
field label as a reference to its projection (the database records it as `occ prov=field`), which Article 1 /
3(a)2 currently forbid ("a non-denoting span is syntax and stays text"); (c) accept the loss (~1,700 rows, 0.28% of
the base view).

**The A6 tokenizer (code done; artifact NOT fit).** `BaseRule.dynamic()` replaces the 64+64 canonical rows,
`this` and the machine-local rows by three placeholder rows (`xx` term, `xh` hyp, `xa` helper/constant) and admits
`auxlocal`; a dynamic `Cst2k` keeps names in the symbols and encodes each local as its kind's row, with no per-text
cap (`local_overflow` gone) and V-3's inserted token. Off, every committed card and `tokenizer_id` is unchanged.
The real-release test builds 1,500 rows with a dynamic base made from cst2k_v6's and numbers them from links
alone (contract holds on every served load). `scmd/tok/artifacts/cst2k_v6dv` is produced by
`doc/v6-view-build-2026-10-19/pipelines/dv_pipeline.sh` (census `--dynamic-locals` → base `--word-floor 20
--dynamic-locals` → base view → splits → fit text → fit → encode view → splits → |D| → dv-dump), gated on
"chain2 done" + ≥ 45 GB; expected V = 2,560 (2,257 − 129 local rows + 3 placeholders = 2,131 > 1,536). The specs
are `config/views/v6a-ml-cst2k-dv.toml` (base) and `config/views/v6a-ml-cst2k-dv-encode.toml` (A6's training view,
`[dv] capacity = 2048, stubs = true, couple_decl_uses = true`).

**Tests.** Full `tests/unit` (`SCMD_TIERS=unit,cpu`, at `eab0174`): **6,412 passed, 2 failed, 2 skipped, 5 xfailed**
— `test_model_tree::test_compiled_decode_tree_equals_eager_logits_and_grads_at_the_s9_bar[over0]` (pre-existing, WP-E
phase 1's record) and `test_train_v6_configs::test_a1bs_n_is_a1s_family_count_on_the_view_when_the_view_exists`
(WP-K's re-pin trigger firing as designed now that the encode view exists: `n = 226829`, A1 keeps 217,878 rows of
`corpus_v6_ml_view` — not this branch's, flagged for the integrator); measure tier
`test_view_v6_dv_release.py` 2 passed.

**Not done / blocked.** The fit and both A6 view builds (node1's gate: WP-A's encode pipeline was still in its
universe phase at 20:05Z; chain2 finished 22:06Z and WP-A's queued `measure` then held node1 at ~30 GB available). The cheap head of the chain is QUEUED, not run: the transient
user unit `e2data-dv-pipeline-head` (`STEPS="census base"`, launched 21:28Z) waits for the gate and then runs the
dynamic census (~23 min, ~13 GB) and the base (writes `scmd/tok/artifacts/cst2k_v6dv/` in this worktree,
uncommitted until checked; its log `/data/scmd/scratch/v6/dv/logs/pipeline.log`); everything from `build-base` on
is the integrator's (`STEPS="build-base … dump"`); the A6 collate/contract in
`scmd/train/v5e.py` (the trainer side of the contract — the model package's or the integrator's); the decoder's
fresh names for placeholders and inserted `this` tokens (`decode2.py`); the `[S43e]` tokenizer rows' recertification
on `cst2k_v6dv`.

## The cst2k_v6 `measure` pass — why it never finished, and the repair (2026-10-23)

`tools/measure/cst2k_release.py measure` over the full v6a release died twice in its parent process:
at the 40 GB cap with 8 workers (2026-10-20, proofs phase) and at the 48 GB cap with 4 workers
(2026-10-21 02:41Z, 4 h 15 min in, proofs 17/32, parent anon-rss 49.7 GB). Two causes, both in the
parent, so neither a lower worker count nor a higher cap was the repair:

1. **Every record was held in one list** (`got`) and sorted in memory before `texts.jsonl` was
   written and `summarise_measure` ran over a second materialised copy. Now each record goes to a
   spool on disk as it arrives and into `MeasureAcc` (counters plus three int arrays per length
   population); `texts.jsonl` keeps its order by `w` through a stable C-locale external `sort`.
2. **The fit text is 50 GB** (`/data/scmd/scratch/v6/view/fit/fit_text.txt`) and the summary hashed
   it with `read_bytes()`: any full run would have died at its last step. `sha256_file` reads 16 MB
   blocks (also used for the census's two hashes).

Checks: `summarise_measure` re-derives the stored v5e `measurements.json` exactly over all 640,940
texts — rows AND length tables (the committed test compares rows only; the length tables were
compared by hand). New tests: the spool sort equals Python's `str` order and is stable; the
accumulator's figures equal figures computed independently from the list; the block hash equals the
whole-file hash. Real smoke on v6a (`--limit 1`, 2 workers, 16 GB scope, **the encode view's
splits**): rc 0, 21 min 47 s, peak RSS 10.2 GB, 93,536 texts / 90,288 encoded, `texts.jsonl` sorted.
On that sample `v5e.cst2k_spelled_constants` reads **6** (target 0) — a sample reading, recorded,
not judged; the full run measures it. The full re-run waits for scmd-bench's v6b release (its
roundtrip peaks ~34 GB on node1) and uses `--view-splits` from the encode view, not the stand-in.

## WP-E3 — A6 wired into the trainer and the evaluation path (done 2026-10-23, branch `v6/wp-e3-dvwire` from `19ad2f2`; S50 PROVISIONAL)

Five commits: `101af0c` (M3: R9 over declarations, DvObjective's eos/pad knobs, compile, GAP-M3-006),
`a040143` (M5: DvSource, the DV run contract, build_runner and the in-loop eval), `075ee15` (M7:
`v5e-draw --sampler dv`), `bae2c70` (M5: A6's configs) and this record. The model half's "left for the
integrator" list (§WP-E2-model, items 1–4) and the data half's "trainer side of the contract", built. Every non-DV path is unchanged: `test_flat_inert`,
`test_model_dv_inert` (the pre-DV golden of every registered tier) and the v5e/v6 suites pass
untouched; the only edits outside DV branches are an `absent_ok=False` keyword on R9's solver
(default = the old code) and a `[dv]`-view refusal in `v5e.contract` that no existing view reaches.

**1. The DV training source** (`scmd/train/dv_source.py`, new). `DvSource` serves
`DvSerializer.example(row, seed=run seed, epoch, capacity=|D|)` → the contract's `DvExample` →
`collate_dv`; the plan is the `none` arm's (`allocate.assembler_for`, the construction `dv-dump` and
`dv_capacity.py` measured), `q5 = stub`, the view spec's geometry cut. Pure in `(seed, epoch, row)` —
nothing draws from a global RNG — so epochs, positions and resume are `V5eSource`'s:
`test_dv_resume_is_bitwise_across_a_new_process` runs 12 straight steps against 6 + checkpoint + a new
interpreter + 6 through a real `build_runner` (crossing an epoch) and every tensor, the optimiser, EMA,
RNG and data position are equal. A refused load is SKIPPED deterministically and COUNTED
(`stats["refused"]`, `refused:<reason>`, on every checkpoint event); a micro-batch every example of which
is refused yields `{DV_EMPTY: n}`, which `DvObjective` scores as an empty micro-batch (the loop's
`_empty_micro`: counted, never backward-ed); an all-refused in-loop eval chunk scores zeros and is
counted (`dv_empty_chunks`). `final_k` keys `data.k_bucket` on the entry count (power of two ≥ 16);
`len_bucket` cuts the proof canvas of a TRAINING batch only (a sampling canvas is always `Ly`).
`drain_canvases` prices each step at its real lengths.

**2. The run contract** (`dv_contract`, called by `check_shard_vocab_contract` before the lease and by
`DvSource.from_host`): `dynamic_size` = the view's `[dv] capacity` = `config/views/dv_capacity.json`'s
pin (three-way: a re-measure must move all three in one commit); R13 stubs and R14 coupling on; the
tokenizer is the view's artifact, re-derived (`repo_cst2k_id`) and a dynamic-locals card
(`rule.dynamic_locals` — `cst2k_v6dv`); `V`, `Lt`, `Ly`, `Lp` the model's; no index pool, no core rows
(R5), no role table; the view's `k_max` and audited H recorded as not A6's. A DV tier on a non-DV view
is refused there; a non-DV tier on A6's view is refused by `v5e.contract`; a DV tier on a non-v5e shard
or a synthetic source is refused by `build_runner`. `build_runner` builds `DvSource` + `DvObjective`
(`_dv_objective_for`: `p_tac`, the seed, and A0's two P17 knobs `eos_terminator` and `pad_weight`, now
implemented in `DvObjective` by `MdlmObjective`'s own rules; every other objective knob is refused on a
DV tier), and the in-loop eval scores DV batches through `DvObjective.score_positions` / `fold`
(CLASS_POINTER = a pointer at a declaration; ALLOCATE is content).

**Compile.** `compile_model` on a DV model compiles `encode_dv` / `decode_dv` (the entry points every
A6 path uses; `encode` / `decode` refuse a DV model and stay eager). Measured on node1's CPU (Inductor,
default mode, `micro_v6_dv`): both lower; dynamo graph-breaks at `dv_encode`'s data-dependent refusals
and at the packed slot pass's `_compact_memory` `.item()` (the flat encoder's own break); compiled loss
= eager to the bit, gradients within 2.2e-6 relative; first call 27.7 s, then 0.04 s
(`test_model_dv_compile.py` holds `small_v6_dv` to 1e-5 / 1e-4). For a DV run, `build_runner` compiles
AFTER R9's real-row solve, so the solve runs eager. The flex path on CUDA is untested here (no GPU).

**3. R9 restated over the declaration count** (`scmd.model.dv.dv_r9_calibrate`). At t = 1 under D6 no
proof position is a committed declaration, so a position's pointer block is its example's ENTRIES and
STATEMENT BINDERS: `D` per example, exchangeable point `D / (V_out + D + 4)` (the `4` ALLOCATE
columns), averaged over positions; the solve is the non-DV one (`heads.r9_calibrate`, the same two
knobs `ptr_q` scale and `balance`, the same `r9_target_ratio` / `r9_target_argmax_ratio`), with
`absent_ok=True` because a column a position cannot point at is `-inf` (it adds nothing at any scale;
a test shows a `-inf` column is exactly its absence). It runs at construction on a seeded synthetic DV
batch (`dv_calibration_batch`, `derive(init_seed, "dv/r9")`, after the DV module exists, no global RNG:
every shared parameter but `ptr_q`/`balance` is still the non-DV twin's draw) and again in `build_runner`
on the first `r9_cal_examples` SERVED rows of the train universe at epoch 0 (deterministic), recorded on
the `start` event (`r9_dv`). `r9_calibrate` is now ON in `_dv_tier` (was off); `init_std` stays 0.02.
Construction solve at `small_v6_dv`: scale 18.1, mass 0.0504 on a target 0.0504, argmax rate 0.051 —
inside `[S9.thresholds]`' bands restated (`test_model_dv_r9.py`).

**The smoke with the shipped init — and what it does not fix (GAP-M3-006, filed).** `small_v6_dv`,
`init_std` 0.02, R9 re-solved on the task's own examples, 1,000 steps on one thread: the loss falls
(~5 → ~0.2) and both BINDER pointers (proof binder, statement binder) reach 1.0 within 250 steps;
pointer-over-declarations accuracy rises from 0.08 to 0.72. The ENTRY (content) pointer does not leave
chance: 0.09–0.30 (chance 0.167) at every read through 6,000 steps, at lr 3e-4 / 1e-3 / 3e-3, on
`small_v6_dv` and `micro_v6_dv` (`/home/maxbrain/nvme/tmp/wp-e3/scratch/*.log`). Localised by two
controls, both run in `test_model_dv_smoke.py`: with R9 on, `init_std` 0.1 learns it (0.67 at 1,000
steps — R9 does not block it); at 0.02 with ONLY the decoder cross-attention weights x5 it learns
(0.84 at 2,000 steps), while `ptr_in`/`ptr_k` x5 stays at chance. So the content saddle is the decoder
CROSS-ATTENTION routing the target's anchor to the query — a path R9's `(ptr_q, balance)` cannot reach.
Recorded `xfail(strict=True)` under GAP-M3-006 (`reports/gaps/S50.json`, orphan ledger pinned in
`test_gap_ledgers.py`). **This is a model decision the arm needs before launch**: a cross-attention-
scale init for DV tiers (not done: init is not changed by instruction), or launch and read A6's own
step-0 pointer rows (`heldout_ptr_top1_t1`, `ptr_frac_pred`) at pilot scale — the toy is 0.34M
parameters and six entries, and the v5e pilots learnt pointers at the same init.

**4. The eval path.** `v5e-draw --sampler dv`: the config's tier selects `DvSource` (`_source`);
`draw_target_dv` serialises each target at the eval load (`load_seed`, `load_epoch`), replicates it,
draws with `DvSampler` on the full `Ly` canvas, decodes with `decode2.decode_proof_dv` (pointers →
names via `render_pointer`'s rule and `bare`, ALLOCATE → fresh canonical names, statement binders →
the release's `stmt_locals` names through the view's own target links, `dv_stmt_names_of`); `--syntax
l1` passes the static grammar over `[0, V_out)` and the tokenizer's entity placeholder ids (`LOCAL`-class
rows) to `dv_grammar`. The manifest's `sampler` block is `{"class": "DvSampler", steps, temperature,
[syntax], decoder}` — `sampler_signature` reads `DvSampler/…`, never paired with a flat job. A target
the producer refuses at the eval load is `n` decode FAILURES (`dv_refused: …`, counted
`dv_refused_targets`), never dropped. `--gold` / `--gold-corrupt K` (entry pointers moved among the
non-stub entries) decode exactly as a draw. The CLI refuses `--sampler dv` with a non-DV config or
checkpoint, a flat sampler with an A6 one, and any ConfidenceSampler knob but `--syntax`. The verify
path takes the text as for flat jobs. End to end (`test_eval_v5e_draw_dv.py`): six jobs over the [S43f]
arms × seeds on the A6 fixture view — a fake model scoring the gold columns (the `none` job: every entry
pointer moved one on) — drawn, decoded, kernel-checked against a fake oracle accepting the gold text,
and scored by `v5e-score`: 6 runs complete, 40 draws, 0 conflicts, the gold arms pass@1 1.0 with a
positive paired gain.

**5. Configs.** `configs/pilot40m-v6-dv.toml` (A6: `pilot40m-v6.toml` + `run.tier`, `run.model_tier =
"pilot_v6_dv"`, `data.shard = "corpus_v6_ml_view_dv"`, the refusing view placeholder) and
`configs/micro-v6-dv.toml` (its micro rung). `test_train_v6_dv_configs.py` (a new file, so WP-L's
re-pin of `test_train_v6_configs.py` merges clean) asserts the resolved diff against the A0 rung is
EXACTLY `data.shard, data.view_id, run.model_tier, run.tier` — the tokenizer differs through the view's
artifact under the same key — and that it is NOT a one-knob arm (R5: `matched_pair_diff` non-empty);
`data.n_examples` is A0's inherited placeholder, refused against A6's trainable count at launch.

**Two integration defects found and fixed on the way** (each by the first real collate across the
seam): (i) `DvSerializer.example` served a self-reference (`⟨self⟩`, P-1: static) as the view's HOLE id,
which `collate_dv` refuses as a static token — now the view's `self_id`, as `V5eAssembler` writes it;
(ii) a DV tier without `slot_pack` needs its entries padded to `Lp` (`dv_encode`'s check) — `DvSource`
pads them (every registered DV tier packs, so this binds only test tiers). The model half's stand-in
(`tests/unit/_dv_standin.py`) now imports the REAL contract dataclasses and `check()`s every example it
builds; it stays as the source of small learnable synthetic examples.

**Tests.** Full `tests/unit` (`SCMD_TIERS=unit,cpu`, at `bae2c70`, node1, 35 min under a 16 GB scope,
basetemp on the NVMe): **6,496 passed, 5 failed, 2 skipped, 6 xfailed** (the sixth xfail is GAP-M3-006).
Two failures are the inherited ones (`test_model_tree` compiled decode tolerance `[over0]`, and
`test_train_v6_configs::test_a1bs_n_is_a1s_family_count_on_the_view_when_the_view_exists`, red until WP-L
re-pins A1b). Three are this host's test environment, not the code: `test_common_ids` (git helpers outside
a repo), `test_corpus_lean_options` (binary digest) and `test_pm_registers` (portfolio without git) see a
git repository through the basetemp because `/home/maxbrain` is itself one; with
`GIT_CEILING_DIRECTORIES=/home/maxbrain/nvme` all 58 tests of those files pass.

**Not done / remaining before A6 can launch.** (a) The `cst2k_v6dv` fit and A6's two view builds
(`pipelines/dv_pipeline.sh`), then `data.view_id` and `data.n_examples` re-pinned against that view and
`|D|` re-measured on it (R7) — the configs refuse until then. (b) GAP-M3-006's model decision (above).
(c) [S9] at the pilot tier on real entries and [S10] `tactic_atomic_frac` under R14 (model half's item 3).
(d) `[S43e]` tokenizer rows recertified on `cst2k_v6dv`. (e) `v5e-ptr` (the epoch-16 stop clause) has
no DV path. (f) The CUDA side is unmeasured here: flex + compile on `encode_dv`/`decode_dv`, ms/step,
peak VRAM (entries p50 ~350 at Lp 256 per example) and the `scatter_add` determinism under bitwise
resume on CUDA (model half's item 6). (g) `tokenizer_identity` in the run's provenance still names the
committed default cst2k for every v6 run (pre-existing, unchanged).


## WP-L — the re-pin to the encode view and the first real-view CPU smoke (done 2026-10-23, branch `v6/wp-l-repin`; S49 PROVISIONAL)

**R16 in code (`f0a5312`).** `V6_INDEX_POOL = 1024`: every v6 tier is again its v5e twin with the shown ambient500
core and nothing else moved — pilot **47,744,513**, micro **7,677,697**, small **407,473** parameters, each now BUILT
and counted in `test_model_v6_tiers.py` (R9's 48,268,801 / 7,939,841 / 456,625 re-derived beside them), `<c>` 4,212.
The contract's "tier pool ≥ view pool" relaxation stays (harmless at equality). The DV tiers are untouched
(`index_pool = 0`). `test_model_dv_inert.py`'s never-regenerated golden was captured while R9 stood, so it now builds
the three v6 tiers at the golden's H through `AT_CAPTURE` (one field, one ruling, itself tested) — the DV-inertness
claim stays bit-for-bit.

**The configs pinned (`f939043`).** `data.view_id = 9ba56a78…`, `data.n_examples = 552,219` — the trainable count
`scmd.train.v5e.identity` computes on the view (556,042 shipped − 3,823 held out), RUN on node1, which refuses any
other number ("yields 552219 trainable examples"); ceil(552,219 / 64) = 8,629 steps/epoch, 756,900 / 8,629 = 87.72 →
**`run.epochs = 88`** (759,352 ≥ 756,900 > 87 × 8,629). A1, A1b, A8, A5 inherit; every arm's 1× branch test passes.
A1 keeps **217,878** of the 552,219 rows (`family_rows`, computed) → A1b's `train_subsample.n` re-pinned from the
stand-in's 226,829. A host-gated test runs `identity` against the real view.

**Fixture, core list, draft (`ec9ba53`).** `tests/fixtures/eval_populations_v6.json` re-derived with
`splits2.population_fixture` over the encode view's splits.json — field-for-field the pipeline's copy, plus
`carry_entries` (the pipeline ran the build's b3e32eb view code, which predates WP-H's field) and the `carry` block;
`final = false`. Mathlib slice 964 = 975 carried − 14 not shipped by the encode view (12 statement-identical) + 3
alpha twins, so the bridge reads **793** identical keys. `config/views/cores/ambient500.json` (WP-A's, from this view):
413 of 500 resolve. The draft `[S50]` block's `populations_sha` is filled from the fixture.

**Found, not fixed here (each needs a decision or its own change):**

1. **A gate launch is refused today.** `identity(..., gate=True)` checks `view_code_same`; the view was built from
   b3e32eb's `scmd/data/view` (`422073515e81…`) and the integration head's is `97736c4b58b6…` — A6's `allocate.py`,
   `decode2`'s DV decoder, `cli2 dv-dump` and one `population_fixture` field, all ADDED, no assembly path touched. A
   ruling (or a code sha that admits additive modules) is owed before any `--gate` run.
2. **The per-epoch K-bucket pass is single-threaded and O(rows).** `IndexStream.set_epoch` calls
   `V5eSource.final_k` — a full assembly — for every row of the epoch before the first step. Measured on node1
   (loaded, nice 15): **~650 rows/s → ~14 min per epoch at 552,219 rows** (11.5 min in the probe). On the GPU pilot
   that is a stall at every epoch boundary: 88 × ~14 min ≈ **20 h of idle card over the trunk** unless it is
   prefetched or cached (v5e paid ~1/3.4 of it per epoch at 161k rows).
3. **`[eval].at_step_zero` is inert.** `EvalSpec.due(0)` honours it, but `Runner._maybe_eval` is only called after a
   step (`run.py` `fit`), and nothing scores before the first one — so no run has a step-0 held-out read, whatever
   its config says (`pilot40m-v6.toml`'s "at step zero so a broken eval is broken at the origin" does not happen).

**The real-view CPU smoke.** `configs/micro-v6.toml` on the REAL view, CPU, 2026-10-23, driven by a throwaway
`/data/scmd/scratch/v6/wp-l-smoke/v6_smoke.py` (not committed; it reuses `tools/smoke/tree_micro.py`'s throwaway
host so no production store is written) in `/data/scmd/scratch/v6/wp-l-smoke/run3`. Every process ran alone under
`systemd-run --user --scope -p MemoryMax=16G nice -n 15 taskset -c 12-31`, `TMPDIR` on the NVMe, on a node1 loaded by
the X-082 dump and the scmd-bench build. Overrides: `run.device=cpu`, `perf.compile_model=false`,
`perf.flex_cross_attention=false`, `precision.autocast=fp32`, `optim.warmup_steps=10`, `micro_batch 4 × accum 2`;
a throwaway `smoke.toml` (micro-v6 + the trunk's schedule SHAPE scaled: WSD, `schedule_total_steps 450`,
`decay_frac 0.0666667` → decay at 420; checkpoints every 20 kept; eval every 75 — an override cannot create a key).

| stage | result | wall | peak RSS |
|---|---|---|---|
| A, 150 steps | train loss mean 2.249 → 1.651 (first vs last third), ~11.9 s/step median; `ptr_frac_gold` 0.040 | 51:35 | 7.61 GB |
| in-loop eval (A) | `heldout_content_loss` union 7.515 (step 75) → 6.994 (150); per slice init 7.460 → 6.879, mathlib 7.499 → 6.971, ns_euler 7.617 → 7.142, p2m 7.517 → 7.007, std 7.553 → 7.069; every `heldout_*` family written for all five slices (eval ≈ 2–3 min each) | | |
| B, SIGKILL past step 90, resume from 80 | **bitwise**: 465 checkpoint tensors, 0 differing, identical step-150 `.pt`, 150/150 loss + pre-clip grad-norm rows equal | 24:59 + 48:11 | 7.61 GB |
| 1× branch (`--branch-from` A step 140, `optim.schedule_total_steps=150`, `--stop-at-step 150`, `--run-id <A>-cd1x`) | admitted; step-141 and step-142 losses equal the trunk's bitwise (same state, LR still 3e-4), then the LR decays linearly 2.73e-4 → 5.7e-5 by step 150; eval at 150 written | 35:20 | 7.53 GB |
| A1 micro (`train_families = mathlib,init,std`), 100 steps | loss 2.663 → 1.541; the run record's filter: **`n_rows 217,878` of 552,219** (rows_sha `57b105f8…`); eval rows at 75 | 28:06 | 7.17 GB |
| A8 micro (`[curriculum]` scaled: caps 40 / 80, eval every 10), 100 steps | both boundaries crossed — phase rows **40,487 → 217,878 → 552,219**; each advance at its CAP (the union key improved 0.79–1.19% per read, above 0.75%, so the trigger never stalled); union `heldout_content_loss` 8.050 → 7.298; loss 2.638 → 1.808 | 44:11 | 5.98 GB |

Two procedural notes: two runs started in the same second share a run id (the first, concurrent attempt
`run1` died on the store's `UNIQUE(run_id, seq)`), so the stages ran sequentially; and `--branch-from` requires an
explicit `--run-id`. The step-150 held-out union of A here (6.99394) reproduces `run1`'s A at step 150 (6.99394)
to 6 digits — the in-loop eval is deterministic across processes.

## WP-N — two of WP-L's three findings repaired (2026-10-23, branch `v6/wp-n-loop`; S50 PROVISIONAL)

1. **`[eval].at_step_zero` fires (`d7d4795`).** `Runner._maybe_eval` ran only after a step, so no run
   ever had a step-0 held-out row whatever its config said. `Runner.fit` now scores the initialised
   model once on a fresh run (a resume or a branch starts past step 0). Scoring draws nothing from the
   training generators: the new test shows the loss rows equal the same run's without the read, and it
   fails on the unfixed loop. The step-0 read never feeds A8's trigger (its rule was pre-registered
   against post-step reads; an init-loss `best` would make every later read an improvement). It is the
   read GAP-M3-006's decision names for A6.
2. **The per-epoch K-bucket pass is off the critical path.** `scmd/train/buckets.EpochBuckets` keys an
   epoch in a forked pool (`SCMD_BUCKET_WORKERS`, default `min(8, CPUs − 1)` at ≥ 20,000 rows, serial
   below; an environment knob because it changes no value and must move no `config_hash`) and starts
   the next epoch's keys as soon as an epoch is built. Keys are pure in (seed, epoch, row), so order,
   digest and bitwise resume are the serial ones (tests on a synthetic key and on the stand-in view
   through a forced pool). Measured on the encode view, node1 loaded (tree dump + cst2k measure),
   `taskset 12-31`:

   | | rows/s | one epoch (552,219 rows) |
   |---|---|---|
   | serial `final_k` | 787 | 11.7 min |
   | `EpochBuckets`, 8 workers | 4,034 | 2.3 min (epoch 0 only; later epochs are keyed during the previous one) |

   Peak RSS of the probe 2.8 GB. The pool is forked once, at epoch 0 inside `build_runner` (before the
   supervisor thread), children pinned to one torch thread; Python's "fork in a multi-threaded process"
   warning stands as a disclosed risk (the DataLoader-worker position), and a hung child would hang an
   epoch start visibly. **Not measured:** the effect on GPU step time of 8 busy assembly workers beside
   the trainer's own synchronous assembly (a GPU-host measurement).
3. **Not repaired — a decision:** `identity(..., gate=True)` refuses every gated launch today because the
   view code's sha moved since the build (`422073515e81…` at b3e32eb → `97736c4b58b6…`), by purely
   additive A6 modules (`allocate.py`, the DV decoder in `decode2`, `cli2 dv-dump`, one fixture field;
   no assembly change). Rule that the change is admissible, or make the code sha tolerate added modules.

## WP-M — verification and hardening of generation 1 (done 2026-10-23, branch `v6/wp-m-harden`; S50 PROVISIONAL)

**Verification, by execution only.** BASE `b6002a9` = gen1 `19ad2f2` + `v6/wp-l-repin` + `v6/cleanup-2026-10-21`.
Nineteen sandboxed CPU verifiers (CUDA hidden, `/data` and every tree read-only) took the 352 work-list items of the
moving-pieces map (Dropbox `scmd-v6a-moving-pieces-2026-10-21`) and a completeness critic's gap round: 383 coverage
rows, 314 verified by a probe and 38 by a passing test, 17 re-verified after the two merges, 11 contradicted (each a
finding) and 3 that need a GPU or the REPL. Reading code never counted as verifying it. 118 findings, two of them from
the BASE baseline: the repin × cleanup merge left `test_re_pinning_n_examples_without_re_deriving_epochs_is_refused`
red (its violating input became the admitted config), and two `test_train_v5e.py` tests compared a wall-clock field.
After 12 duplicates merged, every blocker/major defect, guard gap, silent fallback or test gap faced three independent
challenges (reproduce · intended or ruled · reachable by gen 1): 89 confirmed, 2 refuted, 13 for rulings. The ledger
`doc/v6-gen1-hardening-2026-10-23.md` is generated from those records, one entry per finding with its Verify/Close-by.

**Fixed: 13 batches, test-first** (each test red on a pristine BASE export for the stated reason, green here; every batch
approved in its first round by an independent scope/identity/red-check reviewer and, for glue and core, an inertness
reviewer; the identity fingerprint — view code_sha, both tokenizer ids, the config_hash of all 68 configs, view specs,
fixtures, gates, hosts — is 0 of 207 keys moved, and a synthetic CPU run with a resume is bit-identical). Run driver:
(V02-01) run provenance recorded v5e's `cst2k:e0e67e4c…` as the tokenizer of every v6 run; `tokenizer_identity` now
resolves the artifact the view names (`cst2k:1fe53b24…`), before any gen-1 store row exists, since `tokenizer_id` is
immutable there. (V07-02, the maintainer's decision) a run launched with neither `--stop-at-step` nor `--steps` ended at
epochs × steps/epoch — the trunk 2,452 floor-LR steps past 756,900, an uncapped 1× branch 507,052 past 252,300; it now
stops at `schedule_total_steps` and records the realised cap in its start event; explicit caps are unchanged.
(V08-01) `Trainer.branch` did not restore the curriculum plan and trigger, so A8's 1× checkpoints recorded the caps
instead of the trunk's decided boundaries; resume and branch now share one restore. (V09-05) a held-out curriculum whose
eval cadence cannot fire patience + 1 times inside a phase window is refused (A8's 1,000 and A0's 5,000 still load).
(V04-01) the K-bucket key ran the whole assembly for every train row at every epoch start, card leased and idle; it
now reads the load's plan (`k_of`), the plan the assembly takes `k` from — bucketed order and sampler-index sha
identical on 4,000 real rows in two processes, `set_epoch` 4.2–6.4 s → 1.05–1.22 s per 4,000 rows on CPU (about
10–15 → 2.5 min per 552,219-row pass [d]); a row whose fill would raise now raises at its batch. Scoring and draw:
(V10-01) `v5e-draw` recorded `run_tier = None` and `init_seed = 0` for every real checkpoint; it reads the
checkpoint's own tier, never invents a seed and refuses another tier's config. (V12-02/03) step-endpoint checkpoints get
distinct per-target columns and draw-host groups. (V10-03, approved) a headline job drawn under another sampler protocol
than the stanza declares is UNREAD; the finding's paired-arm `load_seed`/`load_epoch` half is deferred. (X3-g01,
approved) a corrupt control whose near misses never reached a verdict is invalid. `[S43f]`'s committed campaign
(`/data/scmd/data/s43f_v1`) re-scores byte-identically at every scoring commit. Also: the draw/tree tokenizer falls
back to the committed artifact only on a matching id (V02-02); `tree` with `core_shown` is refused (V13-01); four
measurement tools that could not read v6 now can (R8's A2 clip tool, the AR throughput arm, the model CLI;
`cst2k_release base` requires an explicit word floor); the constitution suite builds a v6 bundle and Article 13 reads
the matching card (approved; its measure-tier run is owed); about 25 guards no test reached are pinned; comments and
docs are corrected outside view code and `configs/`. `dv_pipeline.sh` requires a REPO containing `b41c872`, and its
guard test runs the real script hermetically.

**Open.** 13 rulings, each framed in the ledger with neutral options. V12-01 is a blocker: the scorer's whole-epoch
headline rule selects no v6 step-endpoint checkpoint, so S50 has no headline read until it is ruled. V13-07's fix
would move the tree sidecar's code_sha (blocked). Filed and not fixed: 39, including V15-03 (A6, for the dvwire owner;
A6 was verify-only here) and X4-06 (`configs/base.toml` comments, not approved). Off-CPU work owed: O1 (GPU pre-flight
of `pilot40m-v6-none` and `ar40m-v6` at full shape) and O4 (a real-seam micro-v6 smoke with resume and branch) were
skipped by the maintainer until the trunk's launch commit, which is where the v6 tiers' host admission belongs; O2
(real-oracle verify controls) and O3 (the encode-spec build diff, one full assemble/collate pass and WP-M's
measure-tier tests) wait for the owner of the WP-D P2M dump.

**Tests at this tip:** the full unit suite (CUDA hidden, unit + cpu) is 6,554 passed · 1 failed · 0 skipped · 5 xfailed · 136 deselected, against BASE's 6,466 passed · 4 failed · 2 skipped. The one failure is `test_model_tree.py::test_compiled_decode_tree_equals_eager_logits_and_grads_at_the_s9_bar[over0]`, the known load flake (red at BASE in the full suite too, green alone at both). BASE's three other reds are fixed (the repin × cleanup refusal test, the two wall-clock comparisons), and its two skips are now measure-tier tests that read node1's dump through the host config instead of a laptop path.

## WP-P — finalising generation 1 for scheduling (2026-10-25; integrator session on node1; S50 PROVISIONAL)

The maintainer: "Let's finalize the code … so that those arms can be scheduled" (X-080…X-089). Rulings
R19–R22 (table above) were taken in this session. The work is five packages on one integrated base.

**Phase 0 — integration (on `v6/gen1`).** `v6/wp-o-v6b-holdout` (769e45c, WP-O's design-A held-out, the
checkout the v6b view is being built from) fast-forwarded gen1; `v6/wp-m-harden` merged (`562861a`: four
text conflicts — WP-N's and WP-M's fixes for the same `build_wall_s` flake collapsed to one helper, gen1's
newer register rows kept); `v6/wp-o-s50pkg` merged (`c3ac248`) with one SEMANTIC conflict resolved in the
merge: WP-M's draw protocol held every headline job to one sampler, and the package reads a4 through the
tree view, which is drawn by the TreeSampler by design — `v5e_score.sampler_protocol` now holds tree arms
to the TreeSampler pins (`tree_sampler_policy = "sequential"` in the draft, R22 / V13-02) and flat arms to
the flat ones. `scmd/data/view` and the vendored reader stay byte-identical to 769e45c, held by
`tests/unit/test_view_code_frozen_v6b.py` (`1b60e8a`, code_sha `0f8b29da…`), so a v6b launch reads
`view_code_same = True` with no ruling (WPM-054 / V07-05 is moot on v6b). R19's helper
`scmd.train.loop.epoch_schedule` (`54532e9`). Main's schema-2 queue parser (X-043) cherry-picked
(`898502e`), with the nine orch/tt schema-1 queue records of 10-16/17 named in the cutoff test (`ca3d5ef`).
Full suite at the merge: 6,692 passed, the known `test_model_tree[over0]` load flake, one docs test fixed.

**Phase 1 — five packages** from `ca3d5ef` (briefs `/data/scmd/scratch/v6/wp-p/briefs/`): WP-P1 whole-epoch
reads (configs, config tests, `[S50]` 1x + `[S50b]` 3x, the stop clause keyed by arm label, l1seq budget at
draw); WP-P2 the run loop's eval rule for A8, A2's config writer, host admission for the pre-flights, the
launch kit `tools/v6_arm_queue.py`, the smoke harness; WP-P3 A4 on v6 (per-slice population pins, tree tiers
with the shown core, the config, tree controls, tt-score policy); WP-P4 A6 (the init knob, the entry-only
pointer row, `v5e-ptr` DV path, [S9]/[S10] DV instruments, the pipeline re-targeted at v6b); WP-P5 the
verifier's two rulings and the draw → verify → score launcher `tools/v6_draw_queue.py`.

**Phase 1–2 — the five packages, merged in the order P1 (`8bbd529`), P5 (`9d917dd`), P2 (`d9ecb0f`), P4
(`a0b43e3`), P3 (`c1468e0`)**; the integrated full suite at `c1468e0` is 6,952 passed, 1 failed (the known
`test_model_tree[over0]` load flake), 5 xfailed. Each package's full report is
`/data/scmd/scratch/v6/wp-p/p<n>/REPORT.md`; what each closed:

- **WP-P1 (R19):** every v6 trunk carries `epoch_schedule`'s literals (87 epochs, 750,723 steps, a checkpoint
  every 8,629, `decay_frac` 2/29; A8's caps 5,005 / 25,024 and 50,048 / 125,120), held to it by test; every
  arm's 1x branch admitted through the real branch check and its last checkpoint a whole-epoch headline
  through the real `_checkpoint`. The draft is two stanzas — `[S50]` the 1x read (epoch 29) and `[S50b]` the
  3x read (87), held identical but for the read — with every gen-1 tier in `arms_by_tier`, the Holm family
  a0, a1, a2, a4, a5, a6, a8 (PROVISIONAL; a1b reported only), `sampler_steps = 512`, and `ar_arms` /
  `dv_arms` beside `tree_arms` (each class held to its own sampler pins). The epoch-16 stop clause is keyed
  by the arm label; an l1seq draw below the model's Ly is refused. [S43f]/[S43h] re-score byte-identically.
- **WP-P2:** a heldout-curriculum run STOPS on a failed or non-finite eval (V09-01 O2); A2's config writer
  (`pad_norm_content.py --write-config`) and its record test; the launch kit `tools/v6_arm_queue.py`
  (pre-flight with one in-loop read, trunk → 1x branch → trunk rest, `read-preflight`); the smoke harness
  `tools/smoke/v6_micro.py` (a0 fit on the real view: loss 3.07 → 2.20 in 20 steps, five-slice eval rows);
  node1 admits A0/A1/A1b/A8/A5 for their pre-flights with `plan/queue/2026-10-27-node1-v6-preflights.toml`
  and the two-sided `tests/unit/test_v6_placement.py`.
- **WP-P3 (R20):** per-slice population pins in the tree sidecar build and `TreeShard`; the run's fixture
  chosen by its view; several `--trees` directories; the tree decoder reads the shown core;
  `pilot_v6_tree`/`micro_v6_tree`; `configs/pilot40m-v6-tree.toml` (A0 + eight tree keys); tree printing and
  the tree gold control under the per-family memory policy and R1's dense names; R11's tree CORRUPT control,
  scored per slice; tt-score refuses another tree policy.
- **WP-P4 (R21):** `cross_att_init_std` (0.1 on DV tiers, inert elsewhere), GAP-M3-006 closed;
  `heldout_ptr_top1_t1_entry`/`_binder`; `v5e-ptr`'s DV path; `dv-invariance` and `s10-gate --dv`;
  `dv_pipeline.sh` on v6b (A0's database split reused, links and population checks); V15-02/03/04 closed.
- **WP-P5 (R22):** the verifier's P2M need/cap 64 GB and a heavy cap above the slice cap refused; `native`
  narrowed to its option spellings (the v6a release's ok gold refused: 30 → 1) plus V11-06's tokens; the
  draw → verify → score launcher `tools/v6_draw_queue.py` (per-arm samplers, controls once per view, X-087's
  draws on a0, the epoch-16 `v5e-ptr`, GAP-M7-008's one-card rule, write-once schema-2 queues).
- **WP-P6** (merged after the record's last commit; report `/data/scmd/scratch/v6/wp-p/p6/REPORT.md`): a6 is
  read against a0 INSIDE the main campaign — `controls/<slice>/dv_{gold,corrupt}/` scored as
  `eval.<stage>_dv_{gold_accept_frac,corrupt_accepted}.<slice>` (a failing DV control leaves only the DV arms
  unread), an A6 draw records its BASE (the shown non-stub entries; without it `--citations on` refused every
  A6 job) and carries A0's slice population by name (same `population_sha` as a0); the launcher draws a6
  into the main campaign and refuses a foreign control on disk (text, DV, tree); DvSampler's exact early
  exit (`--early-exit`, off by default, refused at T > 0 with steps < Ly; bitwise-proven). Ruling owed: A6's
  BASE excludes R13's stubs. Also: `test_model_tree[over0]` now fails deterministically on node1 (1.17e-5
  against its 1e-5 bar, at the base too) — for the tree-compile owner.

**Open after WP-P, by owner.** *External:* the v6b view (r2); scmd-bench's links sidecar for the v6b
release (A6's view refuses at `links-check` without it: 119 covered rows differ from v6a's). *The
maintainer:* signing `[S50]`/`[S50b]` (draws run under `--draw-stage S43f` until then) including the
PROVISIONAL Holm family and the a5/a6 pins; whether `[S50b]` keeps `[S50]`'s 1x-calibrated bridge; R8's A2
measurement before A0 trains (the ratio is weight-independent, WP-P2); X-087's pointer-knob values (1.5, 1
are WP-J's examples); A4's epoch-16 row measured through the flat decode path on a tree checkpoint; R21's
partial toy result (4/8 seeds at 1,000 steps); A6's draw cost if the early exit does not ship. *The
orchestrator:* placement and the pre-flight slot (node1's card is busy until the K7/K8 chain and Stage B).
*The Lean mirror's owner* (`~/LeanDLLM-lp2`): tree tiers, the a4 tier, the Holm family, `[S50b]`, the
tree corrupt row, tt-score's policy refusal. *Recorded only (R22 option A):* WPM-052 (`[filters] statuses`
accepts any value; no v6 spec sets it), WPM-053 (the cst2k_v6 card keeps v5e literals; re-stamping would move
every config hash; the tool no longer reproduces base id 758f125b), WPM-064 (view-code comments say hidden
core / H 512; v6 shows the core at H 1,024).

**Phase 3 — the v6b re-pin (2026-10-26).** The v6b encode view r2 was built 03:55:48Z from 769e45c (11 h 21 min;
peak RSS 33.9 GB against v6a's 19.7 GB; r1's SIGSEGV at row ~580k did not recur on the same code and CPUs, which
points at node1's hardware — WP-O's `diag/DIAG.md`, Memtest86+ still owed). Its manifest's `view.code_sha` is
the freeze literal `0f8b29da…`, so `view_code_same` is true. Linked as `/data/scmd/shards/corpus_v6b_ml_view`
(`corpus_v6_ml_view` still names v6a). WP-P7 (merged `a7974c4`; report `/data/scmd/scratch/v6/wp-p/p7/REPORT.md`)
re-pinned every v6 config: 529,986 trainable rows (the view ships 556,042 and holds out 26,056 = 4,098 evaluated +
21,958 `held`), `splits_sha256 687e80a6…`, `epoch_schedule(529986, 64)` = spe 8,282, 1x at epoch 30 (248,460,
−1.52% vs v5e), 3x at 90 (745,380), branch from 231,896, epoch 16 = 132,512; A1 201,912 rows; A8's caps 4,969 /
24,846 / 49,692 / 124,230 (its earliest trigger moves 9,000 → 8,000); quotas 235/171/65/247/282. The population
fixture was re-derived in place (equal field for field to the build's `eval_populations_v6b.json`; the bridge's
793 identical keys unchanged) and `ambient500.json` regenerated (byte-identical to the build's). All 10 v6 config
hashes move, the other 61 do not. Full suite 7,004 passed + the deterministic `test_model_tree[over0]`; an a0
real-view fit smoke on v6b ok. R1's forward tree maps were built on the v6b release from the v6a dump
(`/data/scmd/scratch/v6/tree/v6b/tree-maps.jsonl`: 846,082 rows, 88,311 renamed, 723 underivable — refused at
the sidecar build, as are rows whose view text differs from the tree, `respell_mismatch`). Still owed from
WP-O's checklist: the noise basis for A8's 0.75% trigger on the v6b union (now ~54% module-drawn init/std rows)
and a module-cluster bootstrap for the module-level slices; `doc/s50-signing-package-2026-10-24.md:90` states
v6a's epochs.

**Phase 3, A4 (2026-10-26).** The first v6b tree sidecar build (from `40ee9ec`) died in pass 1 with
`RecursionError`: `dense_rename` (R1's forward renaming, never run over a full dump before v6) deep-copied
each renamed tree recursively and a v6 tree is deeper than the default limit. Fixed in `b2a92f0` (an iterative
copy, and the module's existing 10,000-frame limit set in every pass worker). The rebuild from `b2a92f0` took
32 min at 4 workers: 846,246 dump rows, 723 `dense_refused`, 164 `no_syntax` in pass 1; K = 500 kinds over
the train rows, 587 constructors; 555,986 of 556,042 view rows encoded (555,882 ok, 104 `no_syntax`, 56
`no_tree_row` — the four excluded Definitions modules); each evaluated population whole (init 1,011, mathlib
961, ns_euler 267, p2m 702, std 1,157), no root escape. node1 admits `pilot40m-v6-tree` for its pre-flight
(`1af62f3`), and `read-preflight` now takes a run's eval switch from its start event (A4's eval is off, so
its pre-flight makes no read by design). The pre-flight queue for all six admitted arms is re-emitted against
the frozen checkout `~/LeanDLLM-v6-1af62f3`: `/data/scmd/scratch/v6/wp-p/launch/2026-10-27-node1-v6-preflights.toml`.


**Phase 3 — the real-view CPU smoke matrix on v6b (2026-10-26).** `tools/smoke/v6_micro.py`, micro scale (160
train rows, batch 8: spe 20, 1x at epoch 4 = step 80, branch from step 60), each process under a 16 GB scope, CUDA
hidden; A0–A5 from the frozen `40ee9ec`, A4 from `1af62f3`. Outputs `/data/scmd/scratch/v6/smoke/v6b-20261026/
<arm>/<stage>.json`, log `/data/scmd/scratch/v6/wp-p/launch/smoke-matrix.log`.

| arm · stage | verdict | read | wall |
|---|---|---|---|
| a0 · fit | ok | loss 2.43 → 1.71 (first vs last third), five-slice `heldout_content_loss` rows | 19 min |
| a0 · kill-resume | ok | SIGKILL after step 30, resume from 20: 465 checkpoint tensors and 80 loss rows bitwise | 1 h 44 min |
| a0 · branch | ok | `--branch-from step_00000060` to 80: first 2 steps equal the trunk's, LR 3e-4 → 2.73e-4 → …; the branch's end reads `epochs_completed` 4 = its `run_epochs` (a whole-epoch headline) | 28 min |
| a1 · fit | ok | loss 2.71 → 1.49 | 58 min |
| a1b · fit | ok | loss 2.52 → 1.68 | 45 min |
| a8 · fit | ok | loss 2.48 → 1.73 | 35 min |
| a5 · fit | **ok on re-judging** | loss 6.59 → 3.97; the harness first failed it for missing `heldout_content_loss/<slice>` rows, but the AR estimator writes `heldout_loss/<slice>` (all five present, union 8.03 → 7.28) — a harness defect, fixed `ba1edc9` (`Arm.heldout_key`), and the run re-judged from its own records (`a5/fit.rejudged.json`) | 12 min |
| a4 · fit | ok | loss 4.44 → 2.83 on the v6b tree sidecar (eval off by design), 4.2 s/step with 8 threads pinned | 6 min |

node1 was at load 30–54 throughout (the X-067 draws and the science session's V-C3a work); the unpinned
torch thread pool made the early stages 7.6–64 s/step (WP-S2's finding — `OMP_NUM_THREADS=8` gives bit-identical
losses several times faster), which is why A4's run, pinned, took minutes. The frozen checkouts `40ee9ec` and
`b2a92f0` are removed; `1af62f3` (the pre-flight queue's) is kept.
## WP-S1 — the measurement contract on the v6 read path (the science session's package; merged `e1369bb`, 2026-10-26)

Chosen by the maintainer on 2026-10-26 (plan `~/.claude-main/plans/finalise-the-necessary-code-typed-hejlsberg.md`,
from the science audit `~/Dropbox/LeanDLLM-literature/scmd-science-audit-2026-10-24.md` §3); built on `40ee9ec` by
the science session (branch `v6/wp-s1-contract` @ `9890330`, 12 commits; report
`/data/scmd/scratch/v6/science/wp-s1/REPORT.md`) and merged here clean on top of Phase 3. Why: the audit found the
pooled held-out pass@32 mostly measures short, verbatim template recall, and no v6b read could satisfy the
contract (pooled pass@32 only, draws dropping their ids, no termination or pointer-recall rows, a target-level
bootstrap on module-held-out slices, a floor without `grind`/`cat_disch`/`fun_prop`/`lia`, an unscored C1
companion).

**What it adds.** `v5e-draw --record-ids` on flat, AR and DV draws (tree draws excluded) and `code_git_sha` in
every draw manifest; `v5e-strata` (gold length in the view's ids, D0/NEAR1 twins against the all-splits-train rows,
module, gold citations); `scmd/eval/contract.py` — M1 pass@32 by length × novelty plus non-gold, M4 from raw ids
(canvas fill, eos, length ratio, loops, pointer recall), M3's run-level rule, a module-cluster bootstrap;
`v5e-floor --battery refresh` as a SECOND, report-only floor (GAP-M7-007's battery byte-unchanged); the C1
companion scored against its own verdicts; `tools/v6_draw_queue.py` turning all of it on; both draft stanzas
carrying `measurement_contract = "s1/1"`, `cluster_slices` and 33 report-only keys each, with
`decision_stratum = "all"` — NOT switched: "8+" is the maintainer's one line at signing.

**Inertness** (the science session's checks; this merge re-ran 307 read-path tests): [S43f]/[S43h] re-score
byte-identical (measurements, per_target, SUMMARY); all 71 config hashes unchanged; the view-code freeze holds
(`git diff 769e45c -- scmd/data/view scmd/data/vendor/scmdb_reader.py` empty); the draft diff purely additive.
WP-S1's full suite: 7,092 passed + the deterministic `test_model_tree[over0]`. Validation: strata on v5e match the
audit's per-target classes on all 1,000 targets; the contract reproduces the out-of-repo scorer within 5e-5 (the
16–23 anchor Δ +0.1234 [+0.0715, +0.1806] exactly).

**v6b measurements.** D0 / NEAR1 twins among the evaluated targets: mathlib 408 / 506 of 961, p2m 186 / 206 of 702,
ns_euler 33 / 43 of 267, init 602 / 693 of 1,011, std 757 / 806 of 1,157. The refreshed floor: `cat_disch` and
`fun_prop` are unknown tactics in Init/Std, and `grind`/`lia` close nothing probed in early Init modules (the grind
runtime constants are absent there).

**Owed / open.** The micro `branch` stage (so a dry-run score has a headline job) and an 8-target draw on a quieter
host (the science session's); the defaults it took are reversible and the maintainer's to rule (D0 and NEAR1 both
reported; the pointer-loop rule; C1 as the M2 companion; twins against all-splits-train rows, an upper bound for
A1/A1b/A8; M1 cells 5 length strata × novelty; `--record-ids` on every non-tree draw). Found, not fixed: [S43f]
manifests record no `init_seed` (M3 reads `distinct: false` on v5e); the accept-rule row excludes `aux/c1`;
A6's `dv_` strata job refuses by name until its view exists; `v5e-score` with the contract reads every job's draws
twice (the 1,800 s timeout floor covers it). **Any draw queue emitted from gen1 before `e1369bb` must be re-emitted**
so its jobs carry `--record-ids`, the strata job and the C1 companion (none had been placed).

## WP-S2 — V-C3a, the mention graph as an encoder attention bias (the science session's package; merged `a6d3aa7`, 2026-10-26)

Chosen by the maintainer on 2026-10-26 with WP-S1 (same plan). Built on `40ee9ec` by the science session (branch
`v6/wp-s2-mgraph` @ `508e5b3`, 8 commits; report `/data/scmd/scratch/v6/science/wp-s2/REPORT.md`) and merged
here clean on top of WP-S1. Registered as **X-091** (CODE PARTIAL), the row written from the science session's
text. **What it adds:** `ScmdConfig.slot_graph` (`"none"` builds nothing; `"mention_bias"`; `"attend"`, the
graph-blind twin), `scmd/model/slot_graph.SlotMentionBias` at the encoder's `slot_refine` seam after pooling and
before late anchoring — the premise–premise mention graph read off the model's own index/core-token match, so no
batch channel and no data or view change; tiers `pilot_v6_mgraph` (47,876,657 parameters) and
`pilot_v6_mgraph_attend` plus micro/small rungs, in `tier_key`/`tier_of_checkpoint` and the FLOP term; the in-run
`mgraph_*` probe (`Runner._maybe_mgraph`, an empty graph refused at start); `tools/measure/v6_mgraph_density.py`;
`configs/pilot40m-v6-mgraph{,-attend}.toml` = A0 + `run.tier` + `run.model_tier`, both PENDING placement; the
UNSIGNED pre-registration stub `doc/v-c3a-mgraph-prereg-2026-10-26.md` (three contrasts, the contract's read, a
proposed kill rule, 8 OPEN defaults).

**Inertness:** every pre-existing config hash unchanged; the view code frozen; the dv, tree and v5e inert goldens
hold, and a new branch-point golden pins all tiers with the knob off; step 0 with the knob on is bitwise A0's
(eager fp32, real R9 solve). This merge re-ran 437 tests (every file it touches, the inert goldens, the v5e and tree
model suites minus `[over0]`, v6 configs, placement, the freeze). **v6b measurements:** every example has an edge,
154 edges per example (density 0.0396), the target names a slot in 99.45%, a gold→gold edge in 40.56% of
examples with ≥ 2 gold slots; in-degree AUC 0.174 gold vs others, 0.541 gold vs distractors (the stub's
context-status exposure risk). Real-view micro smoke: fit (loss 3.405 → 1.757, `out_ratio` 0 → 0.0117),
kill-resume bitwise over 505 tensors, branch reproduces; the twin's `bias_ratio` stays 0.

**Owed:** the maintainer's signature on the stub and its 8 OPEN defaults; the GPU pre-flight (stub §8: ms/step ≤
1.02× A0, peak VRAM with an eval and a probe read, recompiles per K bucket, step-0 equal to A0, GPU bitwise resume,
the edge-type embedding's backward determinism) with host admission. Found, not fixed: `score_positions` returns
fp32 for an fp64 model (the 1e-12 permutation bar holds by rounding); `tools/smoke/v6_micro.py` does not pin
torch's thread count — 4–8× slower on a loaded node1 with bit-identical losses (WP-P's smoke matrix ran unpinned).

## WP-S3 — `v5e-verify --packing heavy` (the science session's package; merged 2026-10-26, report `/data/scmd/scratch/v6/science/wp-s3/REPORT.md`)

**Why, as corrected (ERRATUM 2026-10-27).** `verify()` runs its rowcheck calls strictly in sequence, each call
ending with its slowest module, and never puts two chunks of one module in a call, so a call can run nearly
empty. The package was motivated by K7 tree/seed1's ~70-min calls, first attributed to slow modules running
alone — WRONG, read off each slow call's largest chunk before the job's meta existed. The meta (77,255 s; 201
rowcheck calls = 107 planned + 94 bisect) shows the 107 top-level calls took 13,851 s and **63,022 s went to
`check_bisect`** narrowing six modules' kernel-HANGING candidates, sequentially (GradedAlgebra.HomogeneousLocalization
19,858 s, Combinatorics.Schnirelmann 17,186, Sites.LocallySurjective 9,035, SkewPolynomial.Basic 8,872,
Multiset.Fintype 7,339, Ideal.Operations 732), each hang costing its worker's 3w+600 s at every bisect level; 7
`module_failed` singletons, rejected under A2. So `heavy` packing can win back only part of the top-level time on
a tree job (~10–15% there) and none of the bisect; on a job without hangs (E1) it is the 1.88× below. The merged
`PACKINGS` comment is corrected (`a8d3764`, comment-only). The larger lever for tree jobs is the bisect itself
(see "WP-S4, proposed" below).

**What it adds.** `v5e_verify.plan_calls` and `verify(packing=)`: `module` (the default) is the old plan verbatim;
`heavy` is first-fit decreasing by chunk size, with every constraint kept — chunk size (so each worker's 3w+600 s
budget), one family per call, one chunk of a module per call, `max_requests`. Verdicts are emitted in the `module`
plan's order whatever the mode, so a verdict file's bytes do not depend on it. More than one call in flight was
NOT shipped: the slice admits workers by current usage, not by reservation. Flags: `v5e-verify` / `v5e-floor
--packing {module,heavy}` and `tools/v6_draw_queue.py --verify-packing` (the default adds no flag). Plans with the
committed `plan_calls`: K7 tree s1 107 → 6 calls, K7 flat_ctl s1 53 → 4, [S43f] lean_core s1 e100 71 → 5.

**Evidence (E1).** The whole [S43f] lean_core seed-1 e100 job (74,885 distinct candidates, same pins, `--jobs 6`):
3,494 s → 1,857 s (1.88×); 0 verdict, reason and row mismatches against [S43f]'s committed verification in both
modes; the two modes' files byte-identical; the same 14 timeout rows; 0 unverified, 0 bisects. Full suite at
`b64f0f3`: 7,301 passed + the known `[over0]`.

**E2 (2026-10-27) — and the launcher's default is now `heavy`.** Ten modules of K7 tree/seed1's printed job (5,150
distinct, bisects included), both packings from `f90c20e` under K7's accept rule: 0 verdict and 0 reason
mismatches against the campaign in both modes, byte-identical files, timeout-reason rows 83 (campaign 83),
module_failed 0, unverified 0, 2 bisect calls in each mode; 20 → 7 calls, 3,748 → 2,530 s (1.48×). Under the rule
below, `tools/v6_draw_queue.py --verify-packing` defaults to `heavy`. (E2 also reproduced Ideal.Operations'
cumulative timeout in both modes: a property of the module's budget, not of packing.)

The rule, as set before E2: **the launcher's default stays `module` until E2** — a slow K7 tree subset in both modes, one for one with K7
tree-1's verdicts, reporting timeout/unverified/bisect/module_failed counts — shows no verdict difference and no
timeout rise. E1's flat texts are fast; the risk `heavy` adds is several slow elaborations side by side under CPU
saturation, which only a slow subset can show. If E2 shows timeouts rising, `heavy` stays opt-in for the flat
arms only.

**WP-S4 — `v5e-verify --bisect shared [--bisect-arity k]` (the science session's package; merged `5a7fe58`, 2026-10-27; report `/data/scmd/scratch/v6/science/wp-s4/REPORT.md`).** From WP-S3's erratum. `check_bisect_shared` and `verify(bisect=)`: the failing groups of DIFFERENT modules are narrowed in shared calls level by level, one rowcheck process per call (so its admission and `--jobs` bound), a candidate final `module_failed` only after failing ALONE, a raised call split as `check_bisect` splits one; `--bisect-arity k` splits a failed group k ways, because scmd-bench's worker budget is `3w + 600` s with w the module's ELABORATION weight, so every failing check of a hanging module pays the full budget (SkewPolynomial ~1,257 s at each of 45 / 23 / 12 / 6 / 3 / 2 / 1). Defaults (sequential, arity 2) unchanged in `v5e-verify`; files byte-identical across every packing × bisect × arity. **E3** — the three modules K7 had to narrow (SkewPolynomial: a deterministic hang, rejected; Ideal.Operations: a cumulative timeout; Data.PEquiv: a signal-9 kill, unverified), 328 distinct, K7's pins, packing `module`, one for one with the campaign: sequential 12,370 s, shared ×2 13,253 s (0.93×), **shared ×16 6,745 s (1.83×)**; 0 verdict and 0 reason mismatches in every mode, the three files byte-identical, unverified 1 and timeout rows 65 in every mode, 0 raised. Under the rule set before E3 ran, **`tools/v6_draw_queue.py` now defaults to `--verify-bisect shared --verify-bisect-arity 16`** (shared at arity 2 is never the shared default: with few hanging modules it pays two failing calls per level). Not taken (each verdict-neutral, each needing a small E3b): singleton groups in calls of their own (one module budget saved per hang), arity ~8 (a passing part costs a ~50 s module load). **The live check, closed 2026-10-28 (passes):** the WHOLE of K7's flat_ctl/seed2/epoch100 job (160,000 draws, 62,669 distinct) re-verified with the launcher's new default (`--packing heavy --bisect shared --bisect-arity 16`, the first real-Lean test of the two combined) against the campaign's own verify (module packing, sequential bisect): the verdict file BYTE-IDENTICAL (0 verdict, 0 reason mismatches, no row missing or extra; 734 accepted / 61,935 rejected; the same 7 final `module_failed`, all Measure.Typeclasses.Finite; timeout rows 47 and unverified 0 in both); wall 54,190 → 20,134 s (2.69×), the hanging module's failing checks 40 (~13.8 h) → 13 (~4.5 h). Data `/data/scmd/scratch/v6/science/wp-s3/evidence/race-flat2-compare.json`.

## The step-0 eval and dynamo's budgets (2026-10-28; `a0f8512` + its review)

**Found by the V6b specialist** (`/data/scmd/scratch/v6/place-top/trunk-watch/FINDING.md`) on the first two v6
trunks, A0 and A1 seed 1 on top's RTX 5080s from `v6/place-top` 9c06fc4 (= gen1 `38d3224`, pushed to origin on the
maintainer's yes, plus placement): 21% / 38% slower than their pre-flights and +4 GB VRAM. WP-L's step-0 held-out
eval enters the COMPILED encode/decode under `no_grad`; grad mode is a dynamo global-state guard, so eval and
training entries share each frame's `recompile_limit` (8), and training's K × length shapes then overflowed it on
three frames — the flex cross-attention's among them, which ran torch's unfused reference (the full score matrix)
from then on. Dynamo says so only as a log warning, and the pre-flights switched the step-0 read off and read
`metrics.jsonl` only, so they read `ok`. Workaround on the running trunks (the orchestrator, the maintainer's
approval): stop at `step_00008282` and resume, which skips the step-0 read.

**Fixed in gen1 `a0f8512`** (none of it moves a value or a state_dict): `compile_model` raises dynamo's budgets to
64 per frame / 1,024 per process (`DYNAMO_RECOMPILE_LIMIT`, never lowering a higher setting);
`scmd.train.compile_watch.CompileWatch`, installed when a run compiles, records dynamo's limit hits and the
unfused-flex warning as run events (`dynamo_recompile_limit` per frame, `flex_unfused` once per process — Python's
default warning filter); the pre-flight keeps the trunk's step-0 read and `read-preflight` fails a run that recorded
either event. The specialist's review checked the watch against real dynamo (torch 2.11, CPU), and that check is
now a test (`backend = "eager"`, recompile_limit 2, four shapes → one event). Full suite at `a0f8512`: 7,359
passed + the deterministic `test_model_tree[over0]`. **Owed:** the CUDA check — a pre-flight from a checkout
carrying the fix, step-0 read on, with zero fallback events and tok/s equal to a step-0-off run (the
orchestrator's placement); and the push of `v6/gen1` (and the specialist's local `v6/place-top` f143314, which
merges it so A0/A1 can resume at 8,282 on the fixed code), which is the maintainer's.

**Confirmed on the card, and one addendum (2026-10-28 evening).** A0/A1 resumed on `v6/place-top` f143314 (carrying
`a0f8512`) at pre-flight speed with 0 `dynamo_recompile_limit` / `flex_unfused` events through A1's 20k read — the
fix works. The specialist then found the caching allocator holding 13.8 / 15.2 GB of the 16.3 GB cards against
allocated peaks of 10.3 / 9.8; a run now records `cuda_memory_peaks()` as `vram` events (after each held-out read,
checkpoint and `fit`) and `read-preflight` reports `vram_reserved_peak_gb` and its share of the card (report-only),
so a pre-flight on a 16 GB card shows how close a wider arm (A4) sits to it.

## A6 at full shape — three repairs before its first card run (2026-11-10; the V6b specialist, `v6/gen1b`)

A6 had never run on a card. Placed on ws-rtx5080-top GPU0 (`31f1991`), its pre-flight died before step 1:
`NoiseError: t must be (B,) = (31,), got (32,)` while the in-loop evaluator was built (828 s in, after
the K-bucket pass). CPU measurements on node1 taken while it was being staged had already found two
more problems; all three are fixed in one commit, none moves a computed value, a matched field or a
ruling. Evidence: `/data/scmd/scratch/v6/science/a6-vram/` (`census2.*`, `enc_peak*.jsonl`,
`assembly_*.json`, `real_equiv.py`, `compile_smoke.*.log`).

- **The in-loop eval sized `t` to the chunk, not the batch** (`scmd/eval/inloop.py`). An A6 source
  serves only the rows the allocator does not refuse at load, so a 32-row design chunk can collate
  31. Every `t` is now the served batch's; a refused row scores nothing, as an all-refused chunk
  already did, and is counted (`dv_refused_rows` beside `dv_empty_chunks`). The toy view refuses
  nothing at load, which is why no test saw it; the new test refuses half of one chunk and fails
  on the old code with the pre-flight's own error.
- **Assembly was serial with the step.** One 8-row A6 micro-batch costs 153 ms median on a node1 CPU
  (`serve` 68, `collate_dv` 85) against A0's 10.8, called inline by `Trainer._micro_loss`: ~1.2 s of
  CPU per step before the card works. `scmd.train.prefetch` assembles the stream's next micro-batches
  in a forked pool (`IndexStream.upcoming` is the read; `DvSource.assemble_cpu`/`finish` the pure and
  the side-effect halves of `__call__`), keyed by `(epoch, indices)`; a miss is the inline call. On
  the real view against a simulated 150 ms GPU: `make_batch` 154 → 2.2 ms, wall per micro-batch
  309 → 158 ms. A `build_runner` run with and without the pool is bitwise equal (losses, parameters,
  EMA). `SCMD_BATCH_WORKERS` (env, not identity; `0` off) as `SCMD_BUCKET_WORKERS` is.
- **The slot pass built the per-entry grid.** A6's entries are many and short — 349 per example at
  the median, 632 at p99, 789 max over a 20,000-row census, against A0's cap of 128, with A0's token
  count (p99 12,775 vs 12,454) — and the grid `(B·K, Lp, d)` fp32 is 1.45 GB per tensor on a median
  micro-batch, 3.31 GB on the worst. The encoder held several at once: its CPU activation peak was
  14.6 GB on a median batch (A0 7.15) and 35.3 on the worst (A0 10.85); the in-loop eval's 32-row
  chunk (~10.9 GB per grid tensor) fitted no card. `scmd.model.dv._SlotTokens` runs the packed tiers'
  slot pass over REAL tokens only: 6.79 GB median (now under A0's 6.97), 17.7 on the worst. On a real
  median batch at the pilot init the memory, pooled keys and target states are bit-identical to the
  old path and the gradients agree to 1.6e-6 relative (the mean pool and stub sums reduce over a width
  group, not `Lp`). Two smaller layout fixes went in first and stay: `_gather_rows` and
  `_compact_memory` are flattened `index_select`s (a `torch.gather` saves its whole input for the
  backward), and the shared packed pass slices before selecting. Both are bit-identical for A0's path.
  `tests/unit/test_model_dv_memory.py` holds the token path to the grid path (values and every
  gradient, widths 16…256, padded entries, stubs, binders, constant uses) and asserts that nothing
  the backward keeps is laid out on the grid.

**Owed, and only the card can say it:** the pre-flight from the commit carrying these (top GPU0), for
peak VRAM at micro-batch 8 on a 16 GB card, the eval's VRAM, ms/step, and zero compile-watch events.

**The second pre-flight (r2, from cde6a50) touched illegal memory on the card, and the cause was A6's own
path.** It failed in the step-0 in-loop eval: `CUDA error: an illegal memory access`. Two checks localised
it:
- The eval path run EAGER on node1's CPU, which bounds-checks every index, raised nothing on the real
  held-out chunks; compiled on the CPU it was clean too.
- A four-mode bisect on top GPU0, each mode a fresh process under `CUDA_LAUNCH_BLOCKING=1`
  (`/data/scmd/scratch/v6/science/a6-gpu-diag/`): eager/dense, eager/flex and compiled/dense clean;
  compiled/flex faults, in an Inductor flex-attention kernel inside the compiled `decode_dv`, into which the
  `BlockMask`'s construction (`partial_blocks`, `dense_mask`, `col_indices`, `full_blocks`) was fused.

Why it was built there:
- `Scmd.encode_dv` built the mask at `Ly` = 512, but A6's training and eval batches are length-bucketed
  (canvas 16…512; the faulting chunk's was 256).
- So `dv_hidden` rebuilt it inside the compiled decode.
- The flat path never did: `objective.encode_batch` passes the batch's own canvas.

The fix:
- `encode_dv` builds the mask at `batch["proof"]`'s length.
- `dv_hidden`'s fallback rebuild (R9's short canvas, a sampler given its own `ly`) goes through
  `_block_mask_eager`, which `torch.compiler.disable` keeps out of any graph.
- The mask is the same function at the same length either way.
- `tests/unit/test_model_dv_flex_mask.py` fails on the old code (`[512, 12, …]`) and passes on the new
  `[12, 12, 8]`; flex logits equal dense at both canvases.

**The third pre-flight (r3, from ba4d2b5) ran clean and still failed the read-out, on one reason.**
- Clean: 400 steps; 1,188.8 ms/step median over steps 201–400; peak 13.20 GB allocated and 13.40 reserved of
  16.6; the step-300 read OK; prefetch hits 3,199 against 1 miss.
- The failing reason: `dynamo_recompile_limit` on `encode_dv`, last guard `not batch['spans'][0]`.
- The cause: the compiled `encode_dv` received the whole collated batch, and dynamo guarded on its Python
  values — `spans`, the per-example proof spans, which the encoder never reads. Every batch recompiled the
  frame until its 64 were spent, after which that frame ran eager.
- Measured on node1's CPU over 24 real A6 batches, alternating eval-like and training calls (TORCH_LOGS=
  recompiles; `/data/scmd/scratch/v6/science/a6-gpu-diag/recompiles2.*`): `encode_dv` recompiled 23 times
  with the whole dict, and twice (grad mode, one canvas) once only tensors reached it.
- The fix: `encode_dv` is now an eager filter in front of the compiled `_encode_dv_tensors`, which is what
  `compile_model` compiles, so only tensors reach the frame. The flat path never passed a dict.
- `test_model_dv_compile.py` holds it with dynamo's `error_on_recompile`, with a whole-dict control that does
  recompile.

**A relaunch keyed two epochs before its first step; the keys are cached per run now (2026-11-12).** On
2026-11-11, A6's watcher relaunch spent 43 min from `start` to its first step:
- 25.5 min before `checkpoint_loaded`: `build_runner` keys epoch 0 before it knows a resume follows;
- ~17 min after it: the resume keys the checkpoint's epoch.
A6's bucket rule IS its per-row assembly, ~10 min an epoch at 8 workers on ws-rtx5080-top. The orchestrator
read the 8 busy children as a replay of micro-batch assembly up to the resume step; they were the
`EpochBuckets` pool, and the micro-batch prefetcher had taken 66,767 hits to 1 miss.

`EpochBuckets` now writes each epoch's keys atomically to `<run dir>/bucket_keys/e<epoch>.json` and reads
them back on a relaunch.
- The cache key is `run.bucket_cache_key`: the view, shard, seed, universe, capacity, `k_choices`, and the bytes
  of `scmd/data/**` plus the train sources the rule runs through.
- A file with another key, epoch or row set, or a damaged one, is recomputed, never trusted.
- At most 3 epochs are kept, plus epoch 0, which every relaunch keys while it is built.
- At A6's size a warm read takes 0.17 s against ~10 min, at 6.7 MB a file.
- No key changes, so no order changes, and `IndexStream.load_position`'s digest check would refuse a wrong one
  at resume.
