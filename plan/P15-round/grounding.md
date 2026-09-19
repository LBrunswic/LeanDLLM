# P15 — grounding

Where each number this phase argues from comes from, so the next reader checks a file rather than
trusting a paragraph.

## The ceiling, and its decomposition

| claim | figure | source |
|---|---|---|
| pass@128 on the pinned 200 | 0.291383 | `doc/ceiling-review-2026-09.md` |
| ambient-trivial share of the pinned 200 | 53 / 200 | `tests/fixtures/ambient_baseline.json` (`reachable_decls`), GAP-M7-007 |
| ambient floor on `heldout600` | 98 / 600 = 0.163333 | `$data_root/data/ceiling_v1/pop/ambient-heldout600.summary.json` |
| pilot pass@32, whole 600 | 0.163704 | `[S38]`'s `headline` arm, reported beside the complement row |
| **pilot pass@32, complement-502** | **0.070565** | `reports/S38-runs-runs.json`, `eval.pass32_complement_headline` |
| memorisation gap | 1.94× (0.316740 / 0.163704) | `doc/ceiling-review-2026-09.md` |

## The populations, which are pinned rather than described

`tests/fixtures/eval_populations.json` carries all three draws — `heldout600`, `train400`,
`pinned200` — each with its names, `file_sha256`, `names_sha256`, seed and shard.
`tests/unit/test_eval_populations.py` asserts the shas, asserts **all three pairs disjoint** via
`itertools.combinations`, and asserts that `pinned200`'s provenance asymmetry (hand-pinned at S17,
no seed exists to record) is **declared** rather than merely absent.

`heldout600` is a seeded draw of 600 from 23,787 eligible on `corpus_v2_ms32k`, seed 20260823 — it
is **not** the union of the three per-split test sides, which is the 24,083-name *pool* it was drawn
from. Population sha `324b6804645fed23`.

## The attribution campaign

All figures below are pass@32 on the complement-502, variant `C1_quota_over_eligible`, 64 draws,
0 verdict conflicts, and all of them are report-only rows of a retrospective stanza:

| arm | pass@32 | ever solved | source |
|---|---|---|---|
| headline | 0.070565 | 41 | `$data_root/data/s38_v1/headline-h600` |
| `gold_only` (BASE = the target's own deps) | 0.131918 | 77 | `…/gold_only-h600` |
| `deps_removed` (gold deps deleted) | 0.026631 | 15 | `…/deps_removed-h600` |

`gold_only` vs headline: McNemar b 43 / c 7, p = 2.1e-07. `deps_removed` vs headline: b 1 / c 27,
p = 2.2e-07.

**The dose curve**, membership held fixed and only the slot count moved:

| \|BASE\| | 8 | 16 | 32 | 64 |
|---|---|---|---|---|
| pilot-40M | 0.111315 | 0.091345 | 0.058558 | 0.062937 |
| main-150M | 0.086334 | — | 0.068296 | 0.062899 |

Proving falls with the NUMBER of slots and is flat from 32 to 64 at **both** tiers — 3.08× the
parameters does not move it, which is what makes the curve geometry rather than capacity.

## The screen

`[S37]`, twelve arms at pilot tier with a cosine that finishes, three seeds (0 on node1, 3 and 4 on
`ws-rtx5080-top`; seeds 1 and 2 lost with `ws-rtx5080-bottom`'s withdrawal). The full ΔNELBO table
per arm per seed is in `configs/pilot40m-tuned.toml`'s header, which is the winner's own file.
Exactly two arms cleared the sign-agreement rule and both are the same change, `beta2 = 0.95 →
0.999` — the resolution of a 50× `warmup`/`beta2` inconsistency shipped since S9
(`ma2021warmup`'s `2/(1−β2)` returns 40 at 0.95 and 2,000 at 0.999; `configs/base.toml` shipped 2000
with 0.95, which is neither corner).

`[S37c]` tested whether the one arm with a large pointer-MRR gain converts to proofs:
[`doc/s37c-ptraux-conversion-2026-09-11.md`](../../doc/s37c-ptraux-conversion-2026-09-11.md). It did
not answer — signs disagree across the two seeds and neither is significant — and the third of three
pre-registered branches is what was recorded.

## The fleet

| card | `SCMD_HOST` | may carry |
|---|---|---|
| node1 | `node1` | `[m] node1`, `gpu24`, 8 Lean workers, every cross-arm draw |
| ws-rtx4090 | `jiaming-US-Desktop-Infinite-RS` | training; within-card contrasts |
| ws-rtx5080-top ×2 | `ws-rtx5080-top` / `-gpu1` | training; within-BOX contrasts (GPU0 vs GPU1 is still two cards) |
| ws-rtx5080-bottom ×2 | — | **withdrawn** by the maintainer 2026-09-08 after three unclean crashes and zero completed arms |

A 100-epoch pilot arm is **1.41 GPU-days** on a 4090 (263,800 steps at a mean 459.5 ms, peak
10.87 GB) and ~1.9 on a 5080, from the measured **1.3497×** clock ratio.
