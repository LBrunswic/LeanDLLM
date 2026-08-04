# arithmetic — the dtype ratios, and the tile `Lp = 80` falls off

**Consumer:** MFU's denominator (`arch_bench.measure_peak_tflops`, §2.1's 161.4 **[m]**); §8.1's
bf16 choice and the `tf32_high` variant; `[S9]`'s throughput rows; and **`[S8b]`'s `Lp = 80`**, whose
GEMM cost is measured here for the first time.

## The one sentence

**Among the dtypes `torch.matmul` reaches by default, bf16 is the only one worth having** — TF32 is
half of it, fp16 equals it — **but bf16 is not the card's ceiling**: it is the FP32-accumulate
half-rate, and FP8 measures **2.01×** past it. That is [precision](precision.md); this note is the
shape half, where `Lp = 80` pays up to 1.69× for missing the tile.

> **Superseded in part.** §1's ratios stand, but "bf16 is the best this card does" does not — see
> [precision](precision.md) §1 for the full ladder including FP8 and the accumulate modes, measured
> after this note was written.

## 1. The peaks, measured rather than looked up

`B-gemm-peaks`, dense square GEMM at 8192², node1 **[m]**:

| dtype | TFLOPS | ratio to bf16 |
|---|---|---|
| **bf16** | **164.73** | 1.000 |
| fp16 | 161.81 | 0.982 |
| tf32 | 86.25 | 0.523 |
| fp32 (tensor cores off) | 50.02 | 0.304 |

Three things follow, and each closes a question that was open:

- **FP16 buys nothing *at fp32 accumulate*.** 0.982× is noise: Ada runs bf16 and fp16 at the same
  rate with fp32 accumulate, so fp16's narrower exponent range — and the loss-scaling machinery it
  needs — buys no speed to pay for its risk. §8.1's bf16 is correct and is not a compromise.
  (With **fp16 accumulate** the same GEMM reaches 273.65 TFLOPS, 1.67× — a real speedup this project
  refuses on numerical grounds: [precision](precision.md) §3.)
- **TF32 is *half*.** It is not a cheap upgrade on the way to bf16; it is a downgrade from it. The
  `tf32_high` row in `arch_bench` batch1 moves the pilot step 345.88 → 343.95 ms — 0.56%, which is
  what a knob is worth when the model is already bf16 and the only fp32 left is the optimiser.
- **MFU's denominator is ~164.7, not 161.4.** §2.1's pinned 161.4 and this pass's 164.73 are the same
  measurement on the same card at different thermal states; `arch_bench`'s own startup pass took
  164.07 the same hour. **Report which one a given MFU used** — the spread is 2%, which is larger
  than several of the differences `[S9]` reads off.

## 2. You need a big matrix to see any of it

`B-gemm-size-curve`, bf16 **[m]**:

| n | 512 | 1024 | 2048 | 4096 | 8192 | 16384 |
|---|---|---|---|---|---|---|
| TFLOPS | **21.76** | 74.91 | 142.88 | 142.25 | 153.56 | **156.35** |

512² reaches **13%** of peak. The card has 128 SMs and a 512² bf16 GEMM does not have enough tiles to
fill them, so the whole thing is launch and occupancy rather than arithmetic. This is the structural
argument for keeping the `K` axis in the **batch** dimension rather than the sequence dimension —
see [attention](attention.md) — and it is why a "cheap" small matmul in an inner loop is not cheap.

## 3. `Lp = 80` sits off the K-tile and costs 1.69×

`B-alignment` — bf16 `(8192×K) @ (K×8192)`, so `K` is the reduction dimension **[m]**:

| inner dim `K` | 80 | 81 | 96 | 127 | **128** |
|---|---|---|---|---|---|
| TFLOPS | **71.17** | 55.04 | 83.22 | 83.30 | **120.21** |

**80 is a multiple of 8**, so it passes the alignment rule everyone knows (the one that says a
tensor-core GEMM needs 8-element alignment in fp16/bf16). It is not a multiple of **128**, which is
the K-tile the cuBLAS bf16 kernels actually step in — and the 127 → 128 step, **83.30 → 120.21 with
one element changing**, shows the quantisation with nothing else moving.

Read the row carefully before spending anything on it:

- This is a **skinny-K** GEMM, which is the worst case for tile quantisation and is not exactly any
  layer in SCMD. It bounds the effect; it does not price the model.
- `Lp = 80` was chosen at `[S8b]` by a **pre-registered rule** — the smallest rung of `lp_ladder`
  clearing `premise_under_lp_frac_min = 0.90`, which 64 missed at 0.8994. That rule was right and
  this measurement does not reopen it. What it does is **name the bill**, which was never priced:
  the coverage gate and the tile geometry disagree, and 80 was selected knowing only the first.
- **The rung is 128, not 96.** The published rule is *"divisible by 128 bytes (64 FP16 elements)"*
  (`sources.md` S-6), and 96 fails it exactly as 80 does — which the measurement confirms: 96 buys
  only 1.17× where 128 buys 1.69×. Against `[S8b]`'s coverage ladder (0.944 at 80, 0.964 at 96,
  0.983 at 128) the arithmetic and the coverage agree for once. Still [OPEN.md](../OPEN.md) G-2.

**Do not act on this alone, and read [shapes](shapes.md) §3 before quoting the 1.69×.** In SCMD
`Lp` is a *sequence* length, not a GEMM reduction dimension — the projections reduce over `d` and
see `B·K·Lp = 163,840` rows, which tiles to exact waves. The real cost of `Lp = 80` is in the
slot-attention kernel's sequence tiling (80 into 64-wide tiles = 62.5% useful), and the 1.69× above
is an **upper bound on a shape SCMD does not run**.

## 4. What `arch_bench` says the model actually gets

For context, the same card the same hour, pilot tier, micro-batch 32 **[m]** — MFU against a 164.07
denominator:

| variant | ms/step | MFU |
|---|---|---|
| baseline | 345.88 | 0.371 |
| `tf32_high` | 343.95 | 0.373 |
| `compile` | 288.42 | 0.445 |
| `compile_maxauto` | **282.85** | **0.454** |
| `compile_graphs` | 287.75 | 0.446 |

0.371 against a 72% flash-attention ceiling is not a card problem — it is the geometry, and
`torch.compile` recovers a fifth of it for free. See [sustained](sustained.md).
