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
