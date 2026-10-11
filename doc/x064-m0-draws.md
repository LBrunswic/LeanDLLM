# X-064 M0 and X-063 level-1 draws: the `none` arm at epoch 100, on the [S43f] cards

Branch `exp/x064-m0-draws`, cut from `0285070` (`exp/syntax-decoder-l1`, X-063 level 1). This is
report-only. No gate, no report and no `[m]` figure moves. Lean verification of these draws is a
later step (X-064 B3).

## What the code adds

`scmd/eval/v5e_cli.py`, `v5e-draw`:

- `--targets-file F`: a subset of the population, one name per line, kept in population order. A
  name outside the population is refused. A target's draws depend only on `(draw_seed, key)`
  (`v5e_draw.target_seed`), so a subset re-draws each target exactly as the full job did.
- `--max-take-per-step`, `--seq-prefix-frac`, `--seq-prefix-order` and `--schedule-domain`: the
  `SamplerConfig` knobs. Each one defaults to the sampler's own default. A knob is written into the
  manifest's `sampler` block only when it differs from that default, so a default job has the
  manifest shape of every [S43f] job.

**Default reproduces the campaign.** On node1's card, `none` seed 1, step 252300, n = 32,
batch 32, the first two of the 200 targets below: **64 of 64 draws are identical** to
`/data/scmd/data/s43f_v1/draws/none/seed1/epoch100/draws.jsonl` in `(proof_sha, decode_error)`.
The smoke directory is `/data/scmd/data/x064_draws/_smoke/off-s1`, and the comparator is
`/data/scmd/data/x064_draws/cmp_sha.py`.

## The sequential-commitment setting, and why it is `--steps 512 --max-take-per-step 1`

`ConfidenceSampler.sample` (`scmd/model/sample.py`) has three relevant rules:

- The loop runs **at most `steps` steps**. It does not run longer.
- `max_take_per_step` is clamped into the quota **before** the line `if step == cfg.steps: quota =
  remaining`. So on the last step everything still eligible is committed in parallel.
- A row whose remaining positions all predict `<pad>` falls back to plain confidence. That fallback
  is clamped to 1 per step as well.

`max_take_per_step = 1` at the campaign's 32 steps therefore does not make a draw sequential. The
first 31 positions are committed one at a time and the rest at step 32 in parallel. Over the 200
targets below, the [S43f] off draws have median `n_real` 21 (seed 1) and 20 (seed 2). Their p90 is
510 / 509, because 41% of draws exceed 31 real tokens.

With `steps = Ly = 512`, every step commits exactly one position:

1. At least one position is eligible on every step.
2. 512 positions take 512 steps.
3. The final take-all and the post-loop fill have nothing left to do.

The cost is 16x the decoder passes of the campaign.

A trace confirms this (`ConfidenceSampler(...).sample(trace=True)` on target 1, 8 rows, EMA
weights):

| schedule | steps | max positions taken in one step | steps on which a row committed content |
|---|---|---|---|
| default (32) | 32 | 39 | 1–2 per row (8 content tokens in one step) |
| `--steps 512 --max-take-per-step 1` | 512 | **1** | 8 per row (one token per step) |
| `--seq-prefix-frac 0.5` (32) | 32 | 88 | 5 per row (up to 4 content tokens in one step) |

`--seq-prefix-frac 0.5` is the existing F2b knob at the campaign's 32 steps. It serialises about
the first half of the proof's estimated extent, in confidence order, and then reverts to the block
schedule.

## Runs

| setting | flags | targets | n |
|---|---|---|---|
| `l1` | `--syntax l1` | all 1,000 | 64 |
| `m0-seq` | `--steps 512 --max-take-per-step 1` | 200 | 32 |
| `m0-seqprefix` | `--seq-prefix-frac 0.5` | 200 | 32 |
| `m0-l1seq` | `--syntax l1 --steps 512 --max-take-per-step 1` | 200 | 32 |

All runs use the same temperature (0.7), `draw_seed` 1, `load_seed` 20261004, batch 32 and EMA
weights. The 200 targets are the first 200 of the 881-target floor complement, in population order
(`floor = false` in `/data/scmd/data/s43f_v1/score-headline/per_target.jsonl`). The list is
`/data/scmd/data/x064_draws/m0_targets_200.txt`.

Seed 1 runs on node1's RTX 4090 and seed 2 on ws-rtx4090. These are the cards the [S43f] groups
were drawn on, so every comparison is within one card (GAP-M7-008). The outputs are
`/data/scmd/data/x064_draws/<setting>/seed<S>/`.

Results are in the section below. It is filled in when the runs finish.
