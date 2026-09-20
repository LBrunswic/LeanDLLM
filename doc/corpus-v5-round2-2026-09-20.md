# corpus_v5 extraction — round 2 (2026-09-19/20)

Continues `doc/corpus-v5-gcp-run-2026-09-14-skeleton.md`. Everything here was run from
`corpus/v5-build` (the `corpus/v5-flt` lineage merged with `p15/round` at `4e4625d` and the
cloud-offload branch at `5f90d50`), on node1 for the tallies and on `v5x` for the elaboration.

## What was found before spending

`WORK_REVIEW.md` eighteenth edition (2026-09-19 23:20Z), scoped to P16: every S42 count re-derives
to the unit from the artifact on node1; the skeleton-REPL equivalence re-tallies 41 / 39 / 2 / 0;
char offsets reproduce the original sources 4,979/4,979 over 400 modules; the `.ilean` census is
exact. Four findings — WR-126 (S40 measured, never emitted), WR-127 (stale plan cell), WR-128
(MAJOR: the append-log carries no provenance; two binaries, one options fix, 8,095 superseded lines,
and `node1-v5.toml` pins the stock binary while v6 ran the skeleton), WR-129 (MAJOR: no eval entry
point could verify an FLT row). WR-126/127 closed with the S40 emission (`379aded`); WR-128/129 are
narrowed by `record_provenance`, the `corpus_id` digest fold, `v5_canonical_records.py` and the
`sources=` plumbing; WR-130 (the oracle's ambient table chosen by `data_root`) was found on the
way and closed.

## v7 — the heavy tail, on the skeleton REPL

The maintainer's v7 (instance metadata, 2026-09-15: *"the FULL heavy tail on the skeleton REPL
(maintainer: yes, ~£8)"*) had failed to start on 2026-09-15 04:53Z with
`ZONE_RESOURCE_POOL_EXHAUSTED` (n2-highmem-80 stockout in us-central1-a) and nothing had retried
it. Started 2026-09-19 23:26Z: setup reused (v7 marker absent, so the repo and host file were
refreshed from the bucket), `lake env` OK, 5,375 pending files (5,373 heavy + the 2 light
timeouts), 72 workers, `--heavy-slots 72 --timeout-scale 2 --tolerate-timeouts --smallest-first`,
6 h cap. Rate 0.90–0.95 files/s through the first 2,000; 1 failure by then (the 12,277 B
`S_WeierstrassCurve_eq_of_veluQuotient2_j_eq_of_not_isIntegral_j`, a second 886 s timeout — a
genuinely slow file, not a budget artifact).

**Result.** `RUN ENDED 2026-09-20T02:12:18Z`, 2 h 41 m wall: 5,357 of 5,375 files extracted, 18
without a record — 8 REPL timeouts (886–1,884 s at `--timeout-scale 2`) and 10 `ScannerStalled`
crashes in `lean_atoms` (the Python lexer, GAP-M1-007's class, on 200 KB+ files). Rate fell from
0.95 to 0.61 files/s as the tail got heavier. Pulled to node1 02:14Z: 37,396 record lines / 29,288
modules, deps 29,288.

## v8 — ran 02:16Z–05:14Z, four sources, rc=0 each

Started by the post-v7 sequence the moment v7's box powered off. P2M resume 02:17–02:35 (the 18
v7 failures re-attempted under the new code: all 18 now carry a record with `provenance`),
`flt_definitions` 02:35–02:52, `flt_theorems` 02:52–04:41, `mathlib` at `db584cd6` 04:41–05:14.
`RUN ENDED 2026-09-20T05:14:38Z`; the box powered itself off. Bucket: records 9,121,313,231 B,
deps 575,276,300 B. (node1's hourly pull hung from 03:37 on a `gcloud storage cp` of the growing
9 GB file and held the lock until 07:18; killed and re-pulled.)

**Canonical v8 artifact** (`tools/corpus/v5_canonical_records.py`, `canon_v8/`): 76,686 record lines
/ 68,578 modules (8,108 superseded), 68,578 deps rows, 0 sha mismatches, 140 `ok=false` (all mathlib
— the non-elaborating class S2 met at v4.31, 177 there), **68,438 modules kept**: flt_p2m **29,306 /
29,306 admitted**, flt_definitions 1,450, flt_theorems 29,511, mathlib 8,171 / 8,311. Every
Definitions, Theorems and mathlib record carries `provenance`; of P2M's 29,306 only the 18 written
by v8 do. 679,312 parsed pairs, 711,200 deps rows, mean |deps| 4.91 — bands 0 / 1–2 / 3–8 / >8 =
18.6 / 34.9 / 30.7 / 15.9%.

## v8 as prepared (2026-09-19 23:59Z)

Installed as the instance's startup script (marker `v8`) while v7 ran; takes effect at the next
boot. Chains four `extract-corpus --fused-deps` runs into the same out dir — a P2M resume (skips
everything v7 wrote), `flt_definitions`, `flt_theorems`, `mathlib` — each with its own name table
(`env_names_v1.flt_definitions.tsv`, `env_names_v1.flt_theorems.tsv`, `env_names_v5_mathlib.tsv`,
uploaded 2026-09-19 23:31Z), the repo at `379aded` (records now carry `provenance`, with
`SCMD_CODE_SHA` set by the launcher because an exported tree has no `.git`), and a host file
carrying the two FLT sources with FLT's `leanOptions`. 8 h cap.

## The resolver control, on the partial P2M artifact

`tools/measure/v5_resolver_control.py` — see `a0762d3`. Strong 0.998706 (7,716/7,726), weak
0.999938 (16,016/16,017), per-dep 0.999962; 13 named mis-resolutions. Population definition: the
strong form is "no `import Mathlib` root" (7,726 of the 23,929 scored), not the block's lexical
5,491; 16,162 import the root, 18,563 import any mathlib module, 16,128 import a `Thm_`.

## The helper-admission arbiter, pre-measured

`[S41.thresholds].local_helpers_rule = nonempty_deps_and_not_degenerate`, arbiter [0.60, 0.95],
lexical prediction 0.78–0.85. On the partial P2M artifact (23,942 Sol modules): 231,803 helper
deps rows, 192,803 with a non-empty resolved dep set, 15,304 helpers dropped by the degenerate
screen at extraction (`:= rfl` 14,835, `by decide` 420, `by decide +kernel` 49) — **admitted
fraction 0.7802**, inside the band and on the prediction. Light-biased until v7 lands.

## S41's rows, from artifacts (`tools/measure/v5_flt_audit.py`, `5dc531d`)

| row | measured [m] node1 | bound | verdict |
|---|---:|---|---|
| `flt.modules_built` | 60,475 (29,513 + 29,511 + 1,450 + 1) | >= 60,475 | PASS |
| `flt.build_wall_s` | subset 1,691 · mathlib 1,847 · Theorems-and-P2M 47,574 (sum 51,112) | subset + full present | PASS |
| `flt.build_peak_rss_gb` | **76.0** (`free` used, Theorems/P2M pass) | <= 70.0 | **FAIL** |
| `flt.sol_targets` | 29,511 | 29,511 | PASS |
| `flt.subtractive_modules` | Sol 14,293/29,511 = 0.4843 · Theorems 16,090/29,511 = 0.5452 · Definitions 0 | report-only | — |
| `flt.p2m_prefix_parse_frac` | flt_p2m 29,306/29,306 · flt_theorems 29,511/29,511 · flt_definitions 1,450/1,450 = 1.0 (full; was 0.8166 partial) | >= 0.95 per lean_lib | PASS |
| `flt.local_lemma_count` | 650,612 | 650,612 | PASS |
| `flt.emitted_sorry_count` | 0 over FLT (`classify_sorry`; 16 mathlib declarations carry the word in strings/docstrings/ITauto's constructor, reported beside it) | <= 0 | PASS |
| `flt.local_helpers_admitted_frac` | 0.7781 (full; 0.7805 partial) | [0.60, 0.95] | PASS |

**S41 is EMITTED RED** (`reports/S41-M1-lean.md`, 3,917 tests passed, one failing row, GAP-M1-017). The 76 GB is the number: the bound was written when the two subset phases had measured 41, and the
full pass on 32 threads peaked at 76 of 93. The row stays as pre-registered and the stage carries
it RED unless the maintainer moves it in a commit that says why. (`doc/corpus-v5-buildcost-2026-09-11.md`
totals 51,934 s; the three artifacts this tool reads sum to 51,112 — the 822 s difference is not
in any artifact and is reported as the doc's, not the tool's.)

## S42's rows so far (`scmd/report/s42.py`, `229aff9`)

On the FULL canonical artifact (68,438 modules): resolver strong **0.998483** over 9,887 targets, weak
**0.999952** over 20,865, per-dep 0.99996, 0 unresolved names; cross-revision mathlib `fabf563a` →
`db584cd6`: **identical 233,911 / 245,946 = 0.951**, restated 5,176, renamed 189, new 6,670, gone
2,075; **K-coverage 8 0.8414 · 16 0.9384 · 32 0.9830 · 64 0.99728 · 128 0.99988.** (Partial P2M-only
figures, for the record: strong 0.998706, weak 0.999938; K 8 0.7808 · 16 0.9080 · 32 0.9731 · 64
0.99601 · 128 0.99990.) K=64 clears 0.996 (0.99728 on the full population; it had cleared by 1e-5 on the P2M-only partial), and **the K=32 arm fails
`k_coverage_min_at_arm_k`** (0.9830 full, 0.9731 P2M-only): 2.7% of P2M rows have more than 32 gold premises, and at
K=32 those rows cannot carry the sufficiency guarantee — they are dropped, not truncated, so the
guarantee holds on what is emitted and the yield pays. This is the failure the row was added for
(`6ac0e8c`). `sufficiency`, `leakage`, `near_dup` need the v5 shard build, which needs v8's mathlib
rows (a P2M-only build reaches the splits and stops there: the temporal split's test side is empty
when FLT is declared unavailable and no mathlib row is present).

## S43's temporal cut: FLT is one commit, so its temporal split is UNAVAILABLE (`da27a34`)

The FLT workspace's `git log` holds exactly one commit (`aa2d8b34`, 2026-09-03 19:12:20Z). Under
the anchor-date rule every FLT file postdates mathlib's cut and is held out — the degenerate split
`[S43]` named. `temporal_split_per_source` implements the pre-registered rule: each source cut on its
own calendar inside [0.03, 0.12], a source that cannot be cut declared `unavailable` and kept
train-side, mathlib's own selection byte-identical to the anchor rule's. The build records the
per-source statuses as `shard.temporal_cut` and the per-source pins as `shard.eval_source_pin`.

## The FLT gold control

200 light (< 20 KB) Sol targets drawn at seed 0 from the extracted records; `gold-fixtures --source
flt_p2m --names-from` re-extracted them on the STOCK v4.33.1 REPL (node1-v5's pin — an independent
binary from the skeleton that wrote the corpus) and produced **174 triples** (26 targets' `solution`
did not re-extract under the fixed draw's population rule: 136 tactic, 38 term, mean |deps| 8.82,
56 zero-dep). `eval.cli --host node1-v5 oracle --names env_names_v1.flt_p2m.tsv` (WR-130: the
table the fused extraction resolved against, not the host's default v4.31 table):

**`gold_oracle = 0.9770` over 174 targets, render-exact 1.0000**, 2,828 s, 161 session recycles.
The four failures are one class, GAP-M4-001's: `Invalid alternative name \`Finsupp.single\``,
`\`TensorProduct.lift.tmul\``, `\`WeierstrassCurve.Affine.Point.zero\`` — a case-alternative label
expanded to its full name — and one `Invalid field \`Matrix\`` projection. The harness artifact
already characterised on mathlib (197/200), now at the same rate on FLT; nothing in it is FLT's.
WR-129 closes on this. Artifacts: `/data/scmd/data/s42_v1/flt_gold_oracle.{log,fixture.jsonl}`.

## The first full corpus_v5 build (probe, not the freeze)

`scmd.data.cli --host node1-v5 build … --temporal-rule per_source --no-hypo-bank --stage S21` over
the canonical v8 artifact, 5 h 43 m on node1: **392,087 examples** (2.033x corpus_v2), corpus_id
`dcdd7ee4f6789b0d`, per source flt_p2m 219,472 · mathlib 154,724 · flt_definitions 10,167 ·
flt_theorems 7,724; **sufficiency 1.0, leakage 0**, `<unk>` rows 796, spans 756,111 exact of
757,506, position-impossible 2,299 deps dropped, 210 cross-source rows dropped, cross-library dup
5,387 names (0.023, FAIL on [S21]'s bound), `own_name_coverage_min` 0.9929, sorry 0. Temporal cut
per source: mathlib cut, 358 of 35,662 files held; the three FLT sources `unavailable` (one
commit); `temporal_test_frac` 0.0109. `shard.eval_source_pin` per source.

Two numbers the freeze must rule on, filed as findings: **`near_dup_frac` 0.238** (WR-132 — the
P2M helper population, not the two-revision axis) and **the frozen eval populations leak** (WR-131 —
186 of heldout600 and 142 of pinned200 trainable, 215 absent; `build --hold-out-names` now
enforces the rule at the split and the freeze build has to be run with it).

**S42 is EMITTED GREEN** (`reports/S42-M2-dataset.md`, 3,917 tests, every required row from an
artifact). **S41 is EMITTED RED** on `build_peak_rss_gb` (GAP-M1-017). The per-arm BM25
hard-negative cache (`hard_negatives_build.py --shard corpus_v5_probe`) is building.

## The route to 5x corpus_v2 (maintainer's target, 2026-09-20): where the examples are

corpus_v2 is 192,836 examples; 5x is **964,180**. The probe build emits 392,087 from 703,970 blocks,
and the ceiling of the sources on hand is the theorem-keyword population itself: **679,312 blocks**
(flt_p2m 453,829 · mathlib 180,289 · flt_theorems 29,512 · flt_definitions 15,682) — **3.52x** if
every one of them were emitted. So 5x is not reachable from FLT + mathlib alone; the two levers
below take the corpus to ~3.5x and the rest is new sources.

**Lever 1 — the untyped-premise drop, 237,563 blocks (`n_unrenderable_premise`).** 32,043
distinct cited names have no type record: 13,023 mathlib names generated by `to_additive`,
`to_dual`, `@[simps]` and equation lemmas (`inf_lt_right`, `Fintype.sum_unique`,
`RingHom.mapMatrix_apply` — GAP-M2-001's class, which S7b's bank solved at `fabf563a`), 17,882 P2M
and 1,138 Definitions names of the same kind, 1,908 in the 138 mathlib modules that do not elaborate
under the REPL (the S2 class — declId-less generated declarations and lexer desyncs; re-running them
with mathlib's own options recovered 2 of 140). `tools/corpus/v5_bank.py` renders them on S7b's
ladder in a per-chunk scope that imports the modules the names live in (median 2 names per module
over 9,747 modules, so 40 modules per environment): the smoke run rendered 400/400 mathlib names
(root 348 · fix 11 · analyze 27 · analyzeI 8 · explicit 6), the full pass is at 2,782 rendered / 18
failed after 14 of 250 chunks (~1 h). Expected recovery: most of the 237k blocks.

**Lever 2 — the statement/proof budget, 68,326 blocks over `LT = 128`.** Measured with ms16k over
every theorem block (`/data/scmd/data/s42_v1/budget_fit_ms16k.json`):

| source | n | LT<=128 | LT<=384 | LY<=384 | LY<=1024 | fits 128x384 | fits 384x1024 |
|---|---:|---:|---:|---:|---:|---:|---:|
| flt_p2m | 453,829 | 0.776 | 0.954 | 0.892 | 0.966 | **0.742** | **0.936** |
| flt_theorems | 29,512 | 0.267 | 0.650 | 1.000 | 1.000 | 0.267 | 0.650 |
| flt_definitions | 15,682 | 0.958 | 0.996 | 0.973 | 0.996 | 0.937 | 0.992 |
| mathlib | 180,289 | 0.991 | 0.999 | 0.993 | 0.999 | 0.984 | 0.998 |

The variants doc's step (LT 384, LY 1024; +4.9% encoder, 2.67x cross-attention) keeps 93.6% of P2M
instead of 74.2% — about +100k blocks over the four sources. A geometry decision for the freeze.

**What that leaves.** Bank + geometry: ~650–690k, **3.4–3.6x**. The remaining ~300k must come
from sources the pin does not yet cover: (a) the Reservoir cohort at `v4.33` — `reservoir_cohort.py`
finds **224 candidates, 191 as committed** (the v4.31 cohort of 249 admitted 78 repos worth 127,798
usable proof declarations); (b) `openai/NavierStokesAndEuler` (v4.34.0-rc2, deferred at the pin
decision, 0.34x mathlib's bytes); (c) the 92k P2M `def`/`abbrev`/`instance` blocks and 58k mathlib
ones that the `source_keyword` population excludes — legitimate selection examples only if the
maintainer widens what a TARGET is. Sizing (a) from S19's own audit: **52 of the 78 repos admitted at v4.31 are v4.33 candidates**,
284,710 proof declarations of which 185,378 are mathlib itself — **~99k non-mathlib proof
declarations** (linglib 32,510 · Physlib 8,938 · Foundation 7,452 · QuantumAlg 4,573 · VCVio
4,441 · CompPoly 3,371 · Arklib 2,610 · carleson 2,583 · compfiles 2,465 …), i.e. ~+75k examples
after budgets; 26 admitted repos are not at v4.33 (PrimeNumberTheoremAnd 7,091 the largest); 172
of the 224 candidates were never audited (`formal_conjectures`, `cslib`, `leancopilot`,
`physlib`…) and need the S19 sweep at the new pin. (a)+(b) plausibly +130–200k (4.2–4.5x); **5x
needs (c) or the unaudited 172 to carry ~100k more.** `n_no_deps` 113,216 is exactly (c)'s
population plus genuinely empty rows.
