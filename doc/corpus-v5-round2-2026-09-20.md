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

_Result: filled in below when the box powers itself off._

## v8 — Definitions, Theorems, mathlib at `db584cd6` (prepared, not yet run)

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
| `flt.p2m_prefix_parse_frac` | flt_p2m 23,931/29,306 = 0.8166 (partial); Definitions, Theorems 0 (not yet extracted) | >= 0.95 per lean_lib | FAIL until v7/v8 |
| `flt.local_lemma_count` | 650,612 | 650,612 | PASS |
| `flt.emitted_sorry_count` | 0 | <= 0 | PASS |
| `flt.local_helpers_admitted_frac` | 0.7805 | [0.60, 0.95] | PASS |

The 76 GB is the number: the bound was written when the two subset phases had measured 41, and the
full pass on 32 threads peaked at 76 of 93. The row stays as pre-registered and the stage carries
it RED unless the maintainer moves it in a commit that says why. (`doc/corpus-v5-buildcost-2026-09-11.md`
totals 51,934 s; the three artifacts this tool reads sum to 51,112 — the 822 s difference is not
in any artifact and is reported as the doc's, not the tool's.)

## S42's rows so far (`scmd/report/s42.py`, `229aff9`)

On the partial canonical P2M deps (23,931 modules): resolver strong 0.998706, weak 0.999938;
**K-coverage 8 0.7808 · 16 0.9080 · 32 0.9731 · 64 0.99601 · 128 0.99990.** K=64 clears 0.996 by
1e-5 with the heavy tail 1,000 files short of complete, and **the K=32 arm fails
`k_coverage_min_at_arm_k`** (0.9731): 2.7% of P2M rows have more than 32 gold premises, and at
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

_In flight on node1: 200 light (< 20 KB) Sol targets, seed 0, re-extracted by `gold-fixtures
--source flt_p2m --names-from` on the STOCK v4.33.1 REPL (node1-v5's pin), then scored by
`eval.cli oracle --names env_names_v1.flt_p2m.tsv`._
