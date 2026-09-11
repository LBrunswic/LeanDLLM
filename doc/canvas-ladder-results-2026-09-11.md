# The decoder-canvas ladder: what it found, what it cannot say, and what it changes for corpus_v5

**2026-09-11, node1 + hyperlolipop.** The result half of `doc/canvas-ladder-2026-09-10.md`, which
pre-registered the arms, the metric and the reading rule. That document is not edited here; this one
reports against it.

**Nothing here is a gated measurement.** `tools/measure/pad_share.py` writes no `measurements.json`,
the training arms use a canvas no shipped config declares, and the cost ladder in §4 is a scratch
pass (`/tmp/canvas_cost2.py`, reproduced in §7) rather than `s9-gate`. No threshold moves and no
`[m]` figure in any committed report is touched.

## 0 · The short version

1. The five arms **ran to completion on 2026-09-10 between 15:08 and 18:29 UTC and were never
   read.** They are read here.
2. **The ladder cannot answer the question it was built to ask.** Shortening the canvas necessarily
   re-weights the objective — the loss is normalised over *masked positions*, and the canvas decides
   how many of those are tail — so the four arms differ in the canvas **and** in the effective
   learning rate on content, by 2–3×. Measured, not argued: §3.
3. **The pre-registered seed floor was an over-estimate for the comparison it was used in**, because
   the seed control also re-drew the evaluation design. Decomposed in §2: the same-design
   training-seed floor is **0.0734**, not 0.0989.
4. **The cost model the corpus_v5 geometry plan rests on is refuted, in the direction that matters.**
   `LT` is free to raise and `LY` is strongly sublinear (§4). `LT = 1024, LY = 2048` costs **2.33×**
   per example against the 6.24× `.scratch-v5/corpus-v5-preliminary-2026-09-10.md` §3 predicted.
5. Consequence for corpus_v5: **`LT` should move first, alone, and it is nearly free** — it is also
   the wall (only 30.0% of FLT's `theorem solution` statements fit `LT = 128`). §5.

## 1 · The arms, as they ran

Five arms, `--tier pilot` on corpus_v2, 5,276 optimizer steps each (2.11 epochs at 2,501 steps/epoch),
`data.max_proof_tokens = 96` on every arm so all five trained on the same 160,038 rows, 0 skipped
steps. Scored on content positions only over the same `<= 96` held-out population, 2,000 rows x 4
stratified `t` midpoints. **[m]** node1, `/data/scmd/data/canvas_ladder/`.

| arm | `ly` | design | content | mixture | tail | positions on tail | train loss |
|---|---:|---|---:|---:|---:|---:|---:|
| c384 (control) | 384 | `b204a9fe` | 4.061343 | 0.211448 | 0.003647 | 94.88% | 0.180581 |
| c384s1 (seed 1) | 384 | `b7802626` | 3.962427 | 0.204943 | 0.003335 | 94.89% | 0.171496 |
| c192 | 192 | `b204a9fe` | 3.942699 | 0.412331 | 0.007351 | 89.73% | 0.349735 |
| c128 | 128 | `b204a9fe` | 3.951879 | 0.616463 | 0.011238 | 84.61% | 0.526813 |
| c96 | 96 | `b204a9fe` | 3.901546 | 0.813949 | 0.015208 | 79.48% | 0.700788 |

The **mixture** column is the arithmetic the pre-registration predicted and is worth one line: it
rises 3.9× as the canvas shortens, entirely because the near-zero tail is a smaller share of it.
Ranking these arms on the reported held-out loss would have ranked the dilution and put the control
first. That part of the design worked.

## 2 · The seed floor was measuring two things

`heldout_design` takes `run_seed=spec.seed`, so `c384s1` — seed 1 — was scored on a **different draw
of held-out rows** than the other four (`design_sha` `b7802626` against `b204a9fe`). The driver's
reported floor of **0.098916** is therefore training-seed noise *plus* evaluation-draw noise, while
the four canvas arms share a design and carry only the first.

Decomposed by re-scoring the seed-1 checkpoint under the seed-0 design (23 s, **[m]** node1
2026-09-11, `c384s1_under_s0design.json`):

| | content | Δ vs c384 |
|---|---:|---:|
| c384 — seed 0 weights, seed-0 design | 4.061343 | — |
| c384s1 — seed 1 weights, **seed-0 design** | 3.987974 | **0.073369** ← training seed alone |
| c384s1 — seed 1 weights, seed-1 design | 3.962427 | 0.098916 ← as the driver reported |

So the floor that applies to the ladder is **0.0734**, and the evaluation draw is worth a further
0.0255 on top of it. Both are ~17–23× the 0.0043 the pre-registration derived by scaling the `arch`
batch's micro-tier figure — **the micro tier's seed floor does not transfer to the pilot tier**, and
`c384s1` is the reason that is known rather than assumed. It was the right arm to include.

Against a 0.0734 floor the four canvas arms span 0.1598 — about two floors, with the control's own
two seeds accounting for 0.073 of it, and the ordering non-monotone (c128 above c192). The
pre-registered rule for that case says: *"the ladder has measured noise it cannot resolve and the
answer is more seeds, not a story."* That rule is not reached, because §3 says the arms were not
comparable in the first place.

## 3 · The ladder moved two fields, not one

`MdlmObjective` reduces as `loss = Σ(ce·w) / Σ(w)` over **every masked position**
(`_terms_from_positions`, `denom = weights.sum()`). Content positions are 5.12% of that denominator
at `ly = 384` and 20.49% at `ly = 96`. The proofs are the same proofs — the population is held fixed
— so shortening the canvas 4× multiplies the weight the loss puts on each content position by 4.

That is not a modelling inference. It is visible in three independent columns of the runs' own
metrics **[m]**:

| arm | `ly` | `ptr_frac_gold` | ratio to c384 | grad norm pre-clip | post-clip | steps clipped |
|---|---:|---:|---:|---:|---:|---:|
| c384 | 384 | 0.00432 | 1.00× | 0.5229 | 0.3327 | 10.0% |
| c192 | 192 | 0.00867 | 2.01× | 1.0045 | 0.5041 | 19.4% |
| c128 | 128 | 0.01297 | 3.00× | 1.5226 | 0.6507 | 28.2% |
| c96 | 96 | 0.01736 | 4.02× | 1.5288 | 0.7179 | 29.4% |

`ptr_frac_gold` is the gold-pointer share of scored positions, and it tracks 1/`ly` to three
digits — the dilution arithmetic confirming itself on an instrument that was not built to report it.
Gradient norm follows to c128 and then saturates, and clipping fires on 10% of c384's steps against
29% of c96's, so the re-weighting is partly returned by the clip and the *effective* factor is
nearer 2× than 4×.

**So "shorter is better by 0.07–0.16" is not attributable to the canvas.** A 2–3× change in the
effective learning rate on the only term being scored is a sufficient explanation for a difference of
that size and sign, and this ladder contains no arm that separates the two. What the ladder does
establish is the **negative that it was built to look for**: across a 4× range of canvas there is no
degradation of content prediction in any arm, at any `t`. The risk the pre-registration named —
that the tail is load-bearing for content and shortening it would show up as worse content loss —
did not materialise in the direction it would have had to.

**What it would take to answer the original question**: hold the content term's share of the
denominator fixed across arms (re-weight the tail to a constant share), so the canvas moves alone.
That is a change to the objective's reduction and therefore a decision, not a fix — every loss figure
this project has published is under the current reduction. It is recorded here as the amendment the
ladder earned, not made.

## 4 · Cost: both directions measured, and the analytic model refuted

**Downward**, from the five training runs themselves — real data, real dataloader, `micro_batch 16 ×
accum_steps 4`, adopted stack on **[m]**:

| arm | `ly` | ms/step | rel | **predicted x-attn** | MFU | peak VRAM |
|---|---:|---:|---:|---:|---:|---:|
| c384 | 384 | 465.26 | 1.000× | 1.000× | 0.5678 | 10.799 |
| c192 | 192 | 422.93 | 0.909× | 0.500× | 0.5472 | 9.883 |
| c128 | 128 | 408.51 | 0.878× | 0.333× | 0.5421 | 9.549 |
| c96 | 96 | 458.72 | **0.986×** | 0.167× | 0.4790 | 9.409 |

A 4× canvas cut buys 12% at best and then reverses, with MFU collapsing 0.568 → 0.479. The decoder
canvas is not where this geometry's time goes; the encoder's `K·Lp = 5,120` memory positions are.

**Upward**, through `scmd.model.cli.throughput` verbatim (same AdamW / autocast bf16 /
fwd+bwd+step as the committed `model.pilot_step_ms` rows), flex + compile on, at the **largest
micro-batch that fits**, normalised per example **[m]** node1 2026-09-11:

| `LT` | `LY` | `mem_len` | batch | ms/step | **ms/example** | **rel** | §3 predicted | peak VRAM | params |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 128 | 96 | 5,248 | 16 | 326.74 | 20.42 | 1.470× | 0.167× | 8.761 | 47.068M |
| 128 | 192 | 5,248 | 16 | 194.66 | **12.17** | **0.876×** | 0.500× | 9.339 | 47.117M |
| 128 | 384 | 5,248 | 16 | 222.32 | 13.90 | 1.000× | 1.000× | 10.488 | 47.216M |
| 128 | 768 | 5,248 | 8 | 144.92 | 18.11 | 1.304× | ~2.0× | 6.739 | 47.412M |
| 128 | 1536 | 5,248 | 8 | 203.21 | 25.40 | 1.828× | ~4.0× | 9.051 | 47.805M |
| 128 | 2048 | 5,248 | 4 | 127.03 | 31.76 | 2.286× | ~5.3× | 5.642 | 48.068M |
| 256 | 768 | 5,376 | 8 | 128.90 | 16.11 | 1.160× | 2.05× | 6.830 | 47.478M |
| 512 | 768 | 5,632 | 8 | 144.20 | 18.03 | 1.297× | 2.15× | 7.015 | 47.609M |
| 1024 | 768 | 6,144 | 8 | 144.76 | 18.10 | 1.302× | — | 7.387 | 47.871M |
| 512 | 2048 | 5,632 | 4 | 117.11 | 29.28 | 2.107× | 5.72× | 5.967 | 48.264M |
| 1024 | 2048 | 6,144 | 4 | 129.69 | 32.42 | 2.333× | 6.24× | 6.348 | 48.526M |

Three readings, in descending order of what they change:

- **`LT` is free.** 128 → 1024 at `LY = 768` moves `mem_len` 5,248 → 6,144 (+17%) and ms/example
  18.11 → 18.10. The `LT = 256` row at 16.11 sits 11% *below* both, which is kernel selection rather
  than a real minimum — read it as bounding the whole `LT` effect inside noise. Memory does move,
  monotonically and mildly: 6.739 → 7.387 GB, +9.6% for 8× `LT`.
- **`LY` is strongly sublinear**, and the preliminary document's `LY·(LT + K·Lp)` model over-prices
  it by 2.0–2.7× at every rung. `LT = 1024, LY = 2048` — 8× and 5.3× today's budgets — is **2.33×**,
  not 6.24×.
- **The cheapest canvas on this card is `ly = 192`, not the shortest.** 0.876× against `ly = 384`,
  while `ly = 96` is 1.47× — the same reversal the training arms found at c96, on a second
  instrument. Below ~192 the decoder stops filling the card.

**The ratios reproduce and the absolute times do not**, which is the GPU KB's standing rule
arriving again. A second draw of two of these points on the same idle card, hours apart **[m]**,
read `LT=128, LY=384` at **171.64** ms/step against the table's 222.32 — a 23% swing in the absolute
— while `LT=512, LY=768` relative to it came back **1.257×** against the table's 1.297×, a 3%
agreement. Read every figure in this table as a ratio; the ms/step column is provenance, not a pin.

Two biases, both stated because both run *against* the upward conclusion: the `LY ≥ 768` rows
amortise one AdamW step over 8 or 4 examples rather than 16, which inflates their ms/example by
roughly 2%; and `ly = 96` ran first in the loop and carries first-shape compile warm-up, so its
1.47× is an upper bound. Neither changes a sign. The `ly ≥ 768` rows also **did not fit at
micro-batch 16** — the upward direction is memory-bound before it is compute-bound, which is a
constraint on the batch schedule, not on the geometry.

## 5 · What this changes for corpus_v5

The preliminary analysis established that **`LT`, not `LY`, is the wall** for FLT's guaranteed-
sufficient targets: 30.0% of `theorem solution` statements fit `LT = 128` against 52.0% of their
proofs fitting `LY = 384`. §4 now adds that **`LT` is the free axis**. Those two facts point the same
way and they were not known together before today: *raise `LT` first, alone, and measure the corpus
yield it buys.* It is the one geometry move that costs nothing but doors.

The second thing §3 adds is a dilution term that no corpus_v5 document carries. Content share of the
decoder stream is `E[proof] / LY`, and it sets the weight the objective puts on content. Over the
FLT 200-file sample against corpus_v2's shipped 6.67% **[m]/[d]**:

| FLT @ | in budget | mean proof | content share | vs corpus_v2 | cost/example |
|---|---:|---:|---:|---:|---:|
| `LT=128, LY=384` | 84.0% | 69.0 | 17.97% | 2.70× | 1.000× |
| `LT=256, LY=768` | 92.9% | 95.2 | 12.40% | 1.86× | 1.160× |
| **`LT=512, LY=768`** | **94.7%** | 98.6 | **12.83%** | **1.93×** | **1.297×** |
| `LT=512, LY=2048` | 97.3% | 126.9 | 6.20% | 0.93× | 2.107× |
| `LT=1024, LY=2048` | 97.8% | 130.5 | 6.37% | 0.96× | 2.333× |

`LY = 2048` buys three points of coverage over `LY = 768` and gives back **all** of the content
density, landing below corpus_v2's own — while costing 1.8× more per example. On these numbers
`LT = 512, LY = 768` is the rung to beat: 94.7% of FLT's declarations in budget, 1.93× the content
density the shipped corpus trains on, for 1.297× per example.

And the dilution objection does **not** bind against the corpus_v5 move itself, which is worth
stating because it is the natural worry after §3: FLT's proofs are long enough that even at
`LY = 2048` its content share (6.20%) is within a whisker of corpus_v2's at `LY = 384` (6.67%).
Lengthening the canvas dilutes *mathlib*; on FLT-shaped data it roughly breaks even, and at
`LY = 768` it is nearly 2× better than today.

## 6 · What is NOT claimed

- **Not that the canvas is a free parameter.** §3 says this ladder cannot separate the canvas from
  the objective re-weighting it causes. What is claimed is the negative: no arm degraded.
- **Not that termination survives a shorter canvas.** Content loss cannot see it;
  `tools/measure/pad_confidence.py` on each arm is the pass that could, and it has not been run.
- **Not a transfer to FLT by measurement.** Every training figure here is corpus_v2. The FLT columns
  in §5 are a 200-file seed-0 sample through a lexical split, not S2's REPL extraction.
- **Not a `required_measurement`.** §4's upward table came from a scratch script; it reuses
  `throughput()` so the quantity is the same as the gated rows, but the pass is not `s9-gate` and no
  attestation was produced.
- **Not a claim about `micro_batch`.** The `LY ≥ 768` rows report the largest batch that fit on an
  idle card under one allocator state. A run config would need its own pin.

## 7 · Re-derivation

```bash
# the five arms and the ladder table (node1, ~3.4 h; already run 2026-09-10)
bash tools/canvas_ladder.sh 5276

# the seed-floor decomposition: seed-1 weights under the seed-0 design (~25 s)
python tools/measure/pad_share.py \
  --run pilot40m-scmd-20260910T155053Z-0884be85-204ffe99 \
  --config configs/pilot40m-canvas.toml \
  --set data.max_proof_tokens=96 --set data.n_examples=160038 \
  --set run.model_tier=pilot --set seed=0 \
  --draws 4 --limit 2000 --out $data_root/data/canvas_ladder/c384s1_under_s0design.json
```

The §4 downward table is `metrics.sqlite3`'s `step_metric` over the five run ids, `step > 50`. The
upward table is `tools/measure/canvas_cost.py`, added with this document; its output is committed at
`$data_root/data/canvas_ladder/upward_cost.json` and reproduced in §4 in full.
