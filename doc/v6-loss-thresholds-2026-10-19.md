# The 0.5% / 1% loss thresholds re-measured on the content key · 2026-10-19

> *WP-F deliverable 3 (deck r4 change #15; review F8; ruling D7). The `[curriculum]` advance rule
> ("< 0.5% improvement over three consecutive held-out reads") and the overfit rule ("≥ 1% above the
> running minimum for three reads") are written on `heldout_content_loss`. Review F8 measured their
> safety on the UNION key only — the 4-draw offline curves in `/data/scmd/data/s43f_v1/heldout/*.json`
> carry nothing else, and the s43f runs had no `[eval]` table — and asked for the content key before
> the numbers are pinned. Rule applied here, as handed down: a threshold STANDS on a key when it is at
> least 5 sd above that key's consecutive-read relative change over the last half of training.
> Everything below is report-only (`not_an_m_figure`); nothing gated reads it. Host node1, CPU.*

## 1 · Verdict

| key (population) | sd of a consecutive read | 0.5% (A8 advance) | 1% (overfit onset) | value a 5-sd rule needs |
|---|---|---|---|---|
| `heldout_loss`, union, 1,000 rows (offline, 3 curves) | 0.117–0.143% | **does not stand** (3.5–4.3 sd) | stands (7.0–8.5 sd) | 0.60–0.75% |
| `heldout_content_loss`, union, 150 rows | 0.103% | **does not stand** (4.8 sd) | **stands** (9.7 sd) | 0.55% |
| `heldout_content_loss/file`, 81 rows | 0.326% | does not stand (1.5 sd) | does not stand (3.1 sd) | 1.65% |
| `heldout_content_loss/novel_premises`, 78 rows | 0.185% | does not stand (2.7 sd) | stands (5.4 sd) | 0.95% |
| `heldout_contentonly_loss`, union, 150 rows | 0.259% | does not stand (1.9 sd) | **does not stand** (3.9 sd) | 1.30% |

**On the content key the rules are written on (`heldout_content_loss`, the union, the ranking key):
1% stands with margin (9.7 sd); 0.5% does not, by a hair (4.8 sd), and 0.55% would.** On
`heldout_contentonly_loss` (CLASS_CONTENT alone, the 2026-10-18 review's statistic) neither stands:
its read-to-read noise is 2.5× the content key's, and 1% is 3.9 sd. On a per-slice row — which is
what `[curriculum]`'s trigger actually watches (`metric_key` is `heldout_content_loss/<slice>`) —
the noise at ~80 rows is 1.8–3.2× the union's, so 0.5% is 1.5–2.7 sd and 1% stands on one slice of
two. Two things this measurement does NOT say, stated before the numbers are used:

- **n = 4 changes.** Five consecutive epoch checkpoints give four read-to-read changes, and the sd of
  a 4-sample sd is ~41% of itself. "4.8 sd" is therefore "between roughly 3.4 and 8 sd", which is why
  the 0.5% verdict on the union content key is reported as "does not stand, by a hair" and not as a
  refutation; the 1% verdict (9.7) survives the uncertainty, the contentonly verdicts (1.9 / 3.9) do
  not need it.
- **150 rows, one run, the e96–e100 plateau of `none` seed 1.** The 2 h CPU budget bought 5 × 150
  rows (one 250-row checkpoint cost 37 min in a timing pilot), not the 4–6 × 250 asked for. The union
  row at 150 rows (sd 0.153%) beside the 1,000-row offline union (0.117–0.143%) is the check that the
  population size is not the dominant term: common random numbers make a read-to-read change mostly
  the model's own change, and 6.7× fewer rows cost ~1.1–1.3× in sd, not 2.6×.

**What would stand, if the 5-sd rule is the rule.** Advance threshold **0.75%** on the union content
key (≥ 7 sd here and the value the 1,000-row union key itself needs); overfit threshold **1%** as
written, on the union content key only. If the trigger keeps watching a single slice at the deck's
eval sizes (`[eval] limit = 250` stratified over five slices ≈ 50 rows per slice — a third of the 81
measured here, so ~1.5–1.8× the noise), neither 0.5% nor 1% stands on that row and the thresholds
would want ~1.5% / ~2%, or the watched population widened. The cheaper repair is structural rather
than numerical: the rules already require three consecutive reads, which the 5-sd rule does not
credit — and the decision between "re-pin the number" and "credit the three-read structure" is the
maintainer's, not this measurement's.

## 2 · Method

- **Offline union curves**: `s43f_v1/heldout/{none.seed1,none.seed2,lean_core.seed1}.json`
  (`scmd-v5e-heldout/1`, 1,000 rows, 4 draws, common random numbers, epochs 1–16, 50, 85–100).
  Window: the last half of the run by step (≥ 126,150), i.e. epochs 50 and 85–100; the 50 → 85 pair is
  35 epochs apart and is the curve's slope, not a read-to-read change, so the tool differences only
  pairs one cadence apart (15 changes per curve). This reproduces review F8 to the digit (sd
  0.117–0.143%, largest upward blip +0.266%).
- **Content key**: `python -m scmd.eval.cli inloop-score --config configs/pilot40m-v5e-none.toml
  --run s43f-none-s1 --steps 242208,244731,247254,249777,252300 --device cpu --limit 150 --draws 4
  --micro-batch 16` — WP-C's `InLoopEval` built ONCE (design `52cf946544fbaac7`: 150 rows over the
  v5e view's held-out complement, 81 of them test-side in `file` and 78 in `novel_premises` (a row
  may be in both),
  t-grid {0.126, 0.375, 0.625, 0.874} + one t = 1 draw for the pointer rows, EMA weights) and every
  checkpoint scored against the identical tensors. Run as two 10-thread processes on cores 12–21 and
  22–31 (`taskset`, `nice -n 10`, `ionice -c2 -n7`, `systemd-run --user --scope -p MemoryMax=16G`
  each), 36 GB available at launch; 16:35–17:10Z wall, 646–847 s per checkpoint, ~5.5 GB RSS each.
  Artifacts: `/data/scmd/data/v6_thresholds/none-s1-l150{,-a,-b}.json` (sha256 of the merged file
  `27e27cde5fc983e3…`), the 250-row timing pilot `none-s1-pilot.json` (one checkpoint, not used), and
  `thresholds.{json,md}` from `tools/measure/v6_loss_thresholds.py --window 0.5`.
- **Statistic**: consecutive-read relative change `100 × (v_i − v_{i−1}) / v_{i−1}`; sd with
  ddof = 1; "stands" iff threshold / sd ≥ 5; "would need" = ⌈5 × sd / 0.05%⌉ × 0.05%.

## 3 · The reads

| step | epoch | `heldout_loss` | `heldout_content_loss` | `…/file` | `…/novel_premises` | `heldout_contentonly_loss` |
|---|---|---|---|---|---|---|
| 242,208 | 96 | 0.191376 | 1.229284 | 1.150565 | 1.285030 | 1.122210 |
| 244,731 | 97 | 0.191472 | 1.230393 | 1.144564 | 1.289510 | 1.125875 |
| 247,254 | 98 | 0.191830 | 1.231980 | 1.145091 | 1.291269 | 1.128282 |
| 249,777 | 99 | 0.191499 | 1.231350 | 1.145555 | 1.290555 | 1.125871 |
| 252,300 | 100 | 0.191685 | 1.230361 | 1.139592 | 1.290225 | 1.124526 |

The 150-row union reads sit 1.0–1.5% above the 1,000-row offline curve's e96–e100 values
(0.189052–0.189535): a different population and a different draw, so the LEVELS are not comparable
and only the read-to-read changes are read.

## 4 · The full table (`tools/measure/v6_loss_thresholds.py`, window 0.5, 5 sd)

| source | key | reads (window) | sd % | mean % | max up % | max down % | 0.5% = x sd | 1% = x sd | 5 sd would need |
|---|---|---|---|---|---|---|---|---|---|
| none.seed1.json | `heldout_loss` | 17 of 33 (steps 126150–252300; 15 changes, 1 gap skipped) | 0.1426 | -0.0331 | +0.2663 | -0.3294 | 3.5 (NO) | 7.0 (stands) | 0.75% |
| none.seed2.json | `heldout_loss` | 17 of 33 (steps 126150–252300; 15 changes, 1 gap skipped) | 0.1171 | -0.0321 | +0.1711 | -0.2371 | 4.3 (NO) | 8.5 (stands) | 0.60% |
| lean_core.seed1.json | `heldout_loss` | 17 of 33 (steps 126150–252300; 15 changes, 1 gap skipped) | 0.1267 | -0.0117 | +0.2022 | -0.2813 | 3.9 (NO) | 7.9 (stands) | 0.65% |
| none-s1-l150.json | `heldout_content_loss` | 5 of 5 (steps 242208–252300; 4 changes) | 0.1032 | +0.0219 | +0.1290 | -0.0803 | 4.8 (NO) | 9.7 (stands) | 0.55% |
| none-s1-l150.json | `heldout_content_loss/file` | 5 of 5 (steps 242208–252300; 4 changes) | 0.3259 | -0.2389 | +0.0461 | -0.5216 | 1.5 (NO) | 3.1 (NO) | 1.65% |
| none-s1-l150.json | `heldout_content_loss/novel_premises` | 5 of 5 (steps 242208–252300; 4 changes) | 0.1853 | +0.1010 | +0.3486 | -0.0553 | 2.7 (NO) | 5.4 (stands) | 0.95% |
| none-s1-l150.json | `heldout_contentonly_loss` | 5 of 5 (steps 242208–252300; 4 changes) | 0.2592 | +0.0518 | +0.3265 | -0.2136 | 1.9 (NO) | 3.9 (NO) | 1.30% |
| none-s1-l150.json | `heldout_contentonly_loss/file` | 5 of 5 (steps 242208–252300; 4 changes) | 0.4573 | -0.2193 | +0.2210 | -0.7901 | 1.1 (NO) | 2.2 (NO) | 2.30% |
| none-s1-l150.json | `heldout_contentonly_loss/novel_premises` | 5 of 5 (steps 242208–252300; 4 changes) | 0.3642 | +0.1167 | +0.5935 | -0.2937 | 1.4 (NO) | 2.7 (NO) | 1.85% |
| none-s1-l150.json | `heldout_eos_loss` | 5 of 5 (steps 242208–252300; 4 changes) | 1.5720 | -0.1294 | +1.0503 | -2.2815 | 0.3 (NO) | 0.6 (NO) | 7.90% |
| none-s1-l150.json | `heldout_loss` | 5 of 5 (steps 242208–252300; 4 changes) | 0.1530 | +0.0405 | +0.1870 | -0.1727 | 3.3 (NO) | 6.5 (stands) | 0.80% |
| none-s1-l150.json | `heldout_loss/file` | 5 of 5 (steps 242208–252300; 4 changes) | 0.3057 | -0.2507 | +0.1455 | -0.5982 | 1.6 (NO) | 3.3 (NO) | 1.55% |
| none-s1-l150.json | `heldout_loss/novel_premises` | 5 of 5 (steps 242208–252300; 4 changes) | 0.2176 | +0.1665 | +0.4280 | -0.1004 | 2.3 (NO) | 4.6 (NO) | 1.10% |
| none-s1-l150.json | `heldout_ptr_loss` | 5 of 5 (steps 242208–252300; 4 changes) | 0.5076 | -0.0782 | +0.5092 | -0.7134 | 1.0 (NO) | 2.0 (NO) | 2.55% |
| none-s1-l150.json | `heldout_tail_loss` | 5 of 5 (steps 242208–252300; 4 changes) | 2.8535 | +0.4855 | +3.7324 | -2.6743 | 0.2 (NO) | 0.4 (NO) | 14.30% |
| s43f-none-s1 | `train_loss_epoch_mean` | 51 of 100 (steps 126150–252300; 50 changes) | 0.8347 | -0.5746 | +1.8319 | -2.2367 | 0.6 (NO) | 1.2 (NO) | 4.20% |

(The per-slice `eos`/`tail`/`ptr` rows are in `thresholds.md`; the training loss per epoch is shown
for scale only — its 0.83% is the per-epoch distractor reshuffle, not a held-out read.)

## 5 · Two findings beside the question asked

- **The content key is NOT noisier than the union key at the same population**, contrary to F8's
  expectation ("content is 13–15% of the denominator"): 0.103% against 0.153% on the same 150 rows
  and the same reads. The content loss is 6.4× the union's level (1.23 vs 0.19), and the pad/eos
  positions the union averages in are the noisy ones (`heldout_eos_loss` sd 1.6%, `heldout_tail_loss`
  2.9%), so removing them from the ratio removes noise. The key that IS noisier is `contentonly`.
- **0.5% does not clear the 5-sd rule on ANY key measured, the 1,000-row union included** (3.5–4.3
  sd). F8 called both rules "safe against measured noise" at ≈ 7 sd for the 1% rule and did not put
  a multiple on the 0.5% rule; under the 5-sd rule handed to this measurement the advance threshold
  was never safe on the union key either. This is a property of the rule's multiple, not of the key.
