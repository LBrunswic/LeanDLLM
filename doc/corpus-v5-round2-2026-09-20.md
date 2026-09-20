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

## The FLT gold control

_In flight on node1: 200 light (< 20 KB) Sol targets, seed 0, re-extracted by `gold-fixtures
--source flt_p2m --names-from` on the STOCK v4.33.1 REPL (node1-v5's pin), then scored by
`eval.cli oracle --names env_names_v1.flt_p2m.tsv`._
