# X-064: early exit for the sequential sampler — exact, measured

**What.** `SamplerConfig.early_exit` (CLI `v5e-draw --early-exit`) ends a batch's reverse loop
once, in EVERY row, an `<eos>` is committed and every position left of that row's first
committed `<eos>` is committed. Opt-in, default off; off is bitwise the shipped sampler
(`test_off_is_bitwise_the_shipped_sampler`).

**Why it is exact** (the full argument is the field's docstring in `scmd/model/sample.py`):
the reverse process is absorbing (`take ⊆ masked`; `ViewGrammar.settle` rewrites only takes; the
`eos_mode` fill writes only masked positions), so the prefix and the `<eos>` are final at exit; no
later commit can place an `<eos>` left of it because every position there is committed; every
consumer cuts at the first `<eos>` (`split_at_eos`, `decode2.decode_proof`), so the only positions
later steps could write are discarded; rows never read each other. Right of the first committed
`<eos>` the l1 grammar is not live, so `settle` never re-draws there.

**The generator is left where the full loop would leave it**, so a target's later batches (which
share one generator in `v5e_draw.draw_target`) are identical too. At `temperature > 0` with
`max_take_per_step == 1` (and no `pad_draw_policy = "remask"`), every remaining step takes exactly
one position per row with anything masked, so the full loop would run
`min(max_row_masked, steps - step)` more steps, each one `torch.multinomial` over the same
`(B·Ly, C)` shape; those draws are replayed on a dummy tensor of that shape. Any other combination
at `temperature > 0` is refused at configuration (`SampleError`); at `temperature == 0` there is no
RNG and any schedule is allowed. The masked tail right of the `<eos>` is filled with `<pad>`
without a model call (the post-loop fill would be an argmax over discarded positions).

## Evidence

Unit (CPU, `tests/unit/test_model_sample_early_exit.py`): a deterministic synthetic model whose
logits depend on the canvas; with and without early exit, 6 seeds × 3 batches × 16 rows, seq and
l1+seq, at `steps` = Ly, Ly+8 and Ly/2: identical streams up to the first `<eos>`, identical
generator state after the three batches, no `<mask>` returned, fewer decoder calls.

Real checkpoint — `s43f-none-s1` step 252300 (EMA), the first 4 targets of
`m0_targets_200.txt`, 32 draws each, `--steps 512 --max-take-per-step 1`, temperature 0.7,
draw seed 1, on ws-rtx5080-top (RTX 5080, torch 2.11.0+cu128). Compared on (target, draw):
`text`, `proof_sha`, `decode_error`.

| comparison | batch | identical |
|---|---|---|
| seq, GPU0: no early exit vs early exit | 32 | **128 / 128** |
| seq, GPU1: no early exit vs early exit | 32 | **128 / 128** |
| l1+seq: no early exit (GPU1) vs early exit (GPU0) | 32 | **128 / 128** |
| l1+seq, GPU0: no early exit vs early exit — 2 batches per target, so the generator replay is exercised | 16 | **128 / 128** |
| control: seq GPU0 vs seq GPU1 (no early exit) | 32 | 128 / 128 |

Speed (seconds per candidate, same card, wall including model load):

| sampler | batch | no early exit | early exit | speedup |
|---|---|---|---|---|
| seq | 32 | 3.405 (GPU0) / 3.240 (GPU1) | 0.537 / 0.503 | 6.3× / 6.4× |
| l1+seq | 32 | 3.295 | 0.636 | 5.2× |
| l1+seq | 16 | 3.609 | 0.956 | 3.8× |

At batch 16 the per-step decoder pass is less efficient and the gain is smaller. Batch 32 fits a
16 GB card for these four targets (K = 64 and 128) but not for every target — see `--oom-halve`
below; batch 64 OOMs on a K = 128 target.

**Card equivalence (GAP-M7-008).** The same seq draws on node1's RTX 4090 (`m0-seq`, torch 2.11)
agree with ws-rtx5080-top's on **64 / 128** only (GPU0 and GPU1 alike; l1+seq: also 64 / 128 against
node1's partial `m0-l1seq`): a 512-step sequential trajectory amplifies kernel-level differences
that the 32-step sampler absorbed (60/60 node1 vs ws-rtx4090 at 32 steps). The two cards of
ws-rtx5080-top agree with each other bitwise. Any comparison of a top draw against a node1 draw is
therefore cross-card; the X-064 l1seq160 job draws its own original-sampler baseline on the same
cards.

Artifacts: `$data_root/data/x064_draws/l1seq160/ee/` on node1 (each job's `draws.jsonl` +
`manifest.json`), compared with `compare_draws.py` beside it. REPORT-ONLY: no gate reads this.

## `--oom-halve` (added for the l1seq160 job)

Batch 32 fits a 16 GB RTX 5080 for most targets but not all: the encoder's memory grows with the
example's shape (K up to 128, the premise length bucket), and one target of chunk c00 ran out of
memory at batch 32 (4.31 GiB requested with 2.82 free), killing the job. `DrawConfig.oom_halve`
(CLI `--oom-halve`, default off) re-draws such a target WHOLE at half the batch from a fresh
generator with the same seed — so its draws are exactly that batch's draws — and records the batch
used on every record (`batch`). Off, the manifest and the records keep their [S43f] shape.

## `--compact` — the per-row half

`early_exit` stops a batch only when its LAST row is done, so a target where a few draws never
emit `<eos>` (a runaway to the full 512-position canvas) pays 512 steps for the whole batch of 32.
`SamplerConfig.compact` (CLI `--compact`) runs the decoder on the not-yet-done rows only; a done
row's logits are a constant stand-in and EVERYTHING ELSE in the step still runs over the full batch
— the categorical draw over the same `(B·Ly, C)` shape (so the generator is consumed exactly as
before and each live row reads the same random numbers), `settle` over the full batch (it can never
re-draw in a done row: its masked positions are right of its first committed `<eos>`), the loop's
length (at `temperature > 0` it needs `max_take_per_step == 1`, where a row's take count does not
read its logits). A live row's trajectory is therefore bitwise the uncompacted one iff
`decode(enc[rows], y[rows]) == decode(enc, y)[rows]` — true mathematically, a fact about kernels
for the bits — and that was measured rather than assumed:

| comparison (ws-rtx5080-top, `s43f-none-s1`) | identical | s/candidate |
|---|---|---|
| l1+seq+early, 4 targets × 32, compact (GPU1) vs no early exit, no compact (GPU1) | **128 / 128** | 0.407 (vs 3.295) |
| seq+early, 4 targets × 32, compact (GPU1) vs no early exit (GPU1) | **128 / 128** | 0.400 (vs 3.240) |
| l1+seq+early, chunk c00 (10 targets × 160, batch 32), compact (GPU1) vs not (GPU0) | **1600 / 1600** | 1.294 vs 1.802 |

The c00 chunk is the honest number for a heavy-tailed population: its last target (K = 128, 102
real slots) took ~1,650 s of the 2,883 without compaction, because most of its draws run the
whole canvas and there is nothing to compact. Unit tests: `test_compact_*` in
`tests/unit/test_model_sample_early_exit.py`.

## `--shared-memory` — one encoding, projected once

A draw replicates ONE assembled example across the batch, so every row's memory (`TARGET ; BASE`,
18,944 positions for a K = 128 target) is the same tensor, yet `Scmd.decode` re-projects it into
each of the 9 decoder layers' cross-attention K/V for every row at every step and builds a dense
`(B, 1, Ly, S)` mask per layer. `scmd.model.shared_mem.SharedMemDecoder` (sampler flag
`shared_memory`, CLI `--shared-memory`) projects each layer's K/V once from row 0 (after checking
the rows' memories are bitwise identical — anything else is refused) and folds the batch into the
query axis against a `(1, 1, 1, S)` mask; self-attention, the MLP, the pointer head and the output
constraints are the model's own modules. Same function, different kernel launch — so measured:

| comparison (ws-rtx5080-top GPU1, `s43f-none-s1`) | identical | s/candidate |
|---|---|---|
| decoder logits, K = 128 target, B = 4 and B = 8, random partial canvases | **bitwise** (max abs diff 0.0) | 174 → 134 ms (B=4), 324 → 218 ms (B=8) per decode |
| l1+seq+early+compact+shared, 4 targets × 32 vs no early exit | **128 / 128** | 0.329 (vs 3.295) |
| seq+early+compact+shared, 4 targets × 32 vs no early exit | **128 / 128** | 0.329 (vs 3.240) |
| l1+seq+early+compact+shared, the heavy c00 target × 160 vs GPU0's plain early-exit draw | **160 / 160** | 7.19 (1,150 s vs ~1,650 s) |
| the ORIGINAL [S43f] sampler (32 steps), 4 targets × 32, shared vs not | **128 / 128** | 0.237 (vs 0.300) |

The original sampler's own draws are card-sensitive too: the same 4 × 32 on ws-rtx5080-top vs
[S43f]'s node1 headline draws (same seed, batch 32, so the first batch is the same draw) agree on
**19 / 128** only.

(Dropping the mask by gathering only the real keys was also tried: the memory is already packed
— 18,852 of 18,944 keys real — so it buys ~6% and is not bitwise; not shipped.) The heavy target
is the residual cost: nearly every one of its draws runs the whole 512-position canvas, and a
step at K = 128 is fp32 cross-attention over ~19k keys.
