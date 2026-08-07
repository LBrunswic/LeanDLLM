# S9b — CUDA kernel optimization and the GPU efficiency sweep

**A pre-registered benchmark and kernel-engineering program for §7.4's blind spot.**
Status: DESIGN, unrun on `node1`. No figure here is `[m]`. Target: `node1` (1× RTX 4090 desktop,
AD102, 128 SM, 72 MB L2, 1008 GB/s, 161.4 TFLOPS dense bf16 measured, sm_89).
Written 2026-08-03 against `d273b3d`.

> **Provenance of the numbers below.** Section 1 is arithmetic over committed `[m]` figures.
> Sections 2–3 are **advisory measurements taken on the laptop's RTX 4090 Laptop GPU**
> (torch 2.13.0+cu130) and are reported as **ratios and time-shares only, never absolutes** — the
> `gpu24` tier refuses a throughput attestation from a card under 23 GB and that rule is right.
> Backend-dispatch facts (which SDPA kernel accepts which mask) are host-independent and are
> asserted as facts; node1 runs torch 2.10.0+cu128 and must re-probe them.

---

## 1. The blind spot, and what it costs

§7.4 files four findings — F-9 depth, F-10 cross-attention shape, F-11 pointer init, F-12
positions. Every one is **quality per parameter**, answered from the literature. None asks what the
card does with the geometry, and the report's only throughput figure (341.916 ms/step) is a
*consequence* of a geometry chosen without the card in the room.

**Start with the accounting gap.** The six named terms of `run.flops_per_example`, evaluated at the
shipped geometry and compared to the committed step time:

| | pilot-40M | main-150M |
|---|---:|---:|
| forward FLOP/example | 218.97 G | 676.87 G |
| fwd+bwd at batch, **at 100% of measured peak** | 130.2 ms | 100.7 ms |
| elementwise/norm traffic, **at 100% of spec bandwidth** | 44.4 ms | 24.5 ms |
| **committed measurement** | **341.9 ms** | **221.9 ms** |
| **unexplained by either roofline** | **167.3 ms (49%)** | **96.8 ms (44%)** |

Roughly **half the step is not arithmetic anyone has counted and not bandwidth anyone has
counted.** It is kernel inefficiency, and at 49% of a 4.8-day pilot pair it is worth ~2.4 days.
That is the blind spot, and it is a CUDA-level problem, not a geometry-level one.

Two secondary arithmetic facts, because they reframe two of the existing findings:

**~35% of every training FLOP is spent on `<pad>`.** `enc_proj` is 60.3% (pilot) / 65.9% (main) of
forward, and the mean rendered premise is **34.483 tokens [m]** in an 80-token slot — 57% dead
positions. `zhai2023bytetransformer` decomposes this exact penalty on a bidirectional encoder at
lengths 64–384 into 24% (linear/elementwise) + 20% (attention), at *less* padding than SCMD has.
F-10 flagged cross-attention (~26% of forward); the encoder is 2.4× larger.

**Iso-parameter is not iso-FLOP here**, so F-9's "cheap" arm is not cheap. An encoder layer runs
over 5,248 positions and a decoder layer over 384: 13.7× the FLOPs for 0.75× the parameters. F-9's
own recipe (`n_enc` up, FFN narrowed as ModernBERT does) at constant 47.22 M:

| `n_enc` | 4 (shipped) | 6 | 8 | 10 | 12 |
|---|---:|---:|---:|---:|---:|
| ffn mult to re-match | 4.00 | 3.00 | 2.28 | 1.75 | 1.33 |
| forward FLOP vs shipped | 1.00× | 1.15× | **1.26×** | 1.34× | 1.40× |

Every depth fit §7.4 cites is parameter-denominated on single-stack models where depth is roughly
FLOP-neutral at fixed parameters. At a Fusion-in-Decoder shape it is not, and the transfer fails
silently. **+1.24 days across the two pilot arms at the middle rung.**

---

## 2. Where the 49% actually goes — measured

Full pilot-40M step (fwd + bwd + fused AdamW), micro-batch 8, `torch.profiler` CUDA activity,
95 distinct kernels. Percentages are of total self-CUDA time and are **advisory** (laptop card),
but the *ranking* and the *shape of the defect* transfer.

| kernel class | share of step | share of FLOPs | verdict |
|---|---:|---:|---|
| **memory-efficient attention** — `fmha_cutlassF/B_bf16_aligned_64x64_*_sm80` | **26.2%** | ~13% | **2× over-cost, and it is not FlashAttention** |
| cuBLAS GEMM, `s16816` (`mma.m16n8k16`, full rate), 3-stage | ~19.5% | | healthy |
| cuBLAS GEMM, **`s1688`** (`mma.m16n8k8`, **half rate**), **`stages_32x1`** (no `cp.async` pipeline) | **~19.4%** | | **suspect — see K2** |
| elementwise: residual adds in **fp32**, bf16 casts (163 launches), GELU | ~15.9% | 0% | fusable |
| LayerNorm fwd + `layer_norm_grad_input` + `GammaBetaBackward` | 6.5% | 0% | fusable into GEMM epilogue |
| `CatArrayBatchedCopy` — materialising the 5,248-position `mem` | 2.0% | 0% | avoidable |

Three findings fall straight out.

**(i) The attention is running on the wrong kernel, and this is confirmed, not inferred.**
`layers.py:170` calls `F.scaled_dot_product_attention(q, k, v, attn_mask=m)` with `m` a materialised
boolean tensor — always, at both FLOP-dominant call sites (`flat_tok_mask` for encoder
self-attention, `mem_mask` for decoder cross-attention). PyTorch's flash backend accepts
`attn_mask=None` and `is_causal` only. Probed directly at SCMD's exact shapes:

```
ENCODER self-attn (B·K=2048, h=8, Lp=80, hd=64)
  attn_mask=None      -> flash  mem_eff  math
  attn_mask=bool      -> flash:NO  mem_eff  math      <- SHIPPED
DECODER cross-attn (B=8, h=8, Ly=384, S=5248, hd=64)
  attn_mask=None      -> flash  mem_eff  math
  attn_mask=bool      -> flash:NO  mem_eff  math      <- SHIPPED
```

So 26.2% of the step is a CUTLASS memory-efficient kernel consuming ~2× its FLOP share. Advisory
ratios for what replacing it is worth:

| | shipped (mem_eff + bool mask) | flash, mask removed | flash, padding actually skipped |
|---|---:|---:|---:|
| encoder self-attn | 1.00× | 1.17× | **1.30×** |
| decoder cross-attn | 1.00× | 1.59× | **3.34×** |

**(ii) ~19% of the step may be running at half tensor-core rate.** cuBLAS is selecting
`ampere_bf16_s1688gemm_bf16_128x128_ldg8_f2f_stages_32x1` for two of the top-three GEMM call sites.
`s1688` is `mma.m16n8k8`; `s16816` is `mma.m16n8k16`, which retires twice the K per instruction at
the same issue rate. `stages_32x1` is a **single-stage** pipeline — no `cp.async` overlap, which on
Ampere/Ada is where a GEMM hides its global-memory latency. `K` is 512–2048 at every call site, so
there is no shape reason to prefer the k8 instruction. The likely cause is **occupancy, not
precision**: the decoder GEMMs have `M = B·Ly = 3072` at micro-batch 8, which at 128×128 tiles and
`N = 512` is 96 CTAs against 128 SMs — under one wave — and cuBLAS's heuristic switches to a
low-latency single-stage config for small-M problems. This is a hypothesis with a named
measurement (K2) and it must not be reported as a finding until Nsight Compute confirms it.

**(iii) 22.4% of the step does zero arithmetic.** Elementwise plus LayerNorm. Note
`vectorized_elementwise_kernel<CUDAFunctor_add<float>>` at 4.8% — the residual stream is **fp32**
under autocast, so every residual add moves 4-byte data through a bandwidth-bound kernel, and
`bfloat16_copy_kernel_cuda` fires **163 times per step** doing nothing but dtype churn.

---

## 3. The kernel program

Ada constraints that bound every design below, stated once: **no `wgmma`, no TMA, no thread-block
clusters** — all Hopper-only, so CUTLASS 3.x warp-specialised templates do not apply. What sm_89
does have: `cp.async` (sm_80+) for multistage software pipelining, `mma.m16n8k16` bf16, **100 KB
dynamic shared memory per block** (opt-in via `cudaFuncAttributeMaxDynamicSharedMemorySize`), a
**72 MB L2** that is unusually large for the class, and **FP8 e4m3/e5m2 tensor cores at 2× bf16**.

Ranked by (predicted win × confidence) ÷ effort.

### K1 — the decoder cross-attention mask. MEASURED on node1: 65 ms of a 287 ms step.

**Superseded 2026-08-03 by `batch1b` on node1, and the supersession is the point.** This section
previously proposed a bespoke *encoder* attention kernel, reasoning that one premise slot's q/k/v
plus a full fp32 80x80 score matrix is 55 KB against Ada's 100 KB shared memory per block, so a
single-pass resident kernel with no online softmax was available and no library ships it. The
shape arithmetic is still true. The premise was not: **the encoder attention is not where the time
is.** Splitting the mask ceiling by call site (`arch_bench --batch batch1b`, idle card, settled):

| ceiling, on top of `torch.compile` | ms/step | vs compile |
|---|---:|---:|
| cross-attention mask removed | 221.754 | **1.294x** |
| both masks removed | 232.138 | 1.236x |
| *(reference: compile, masks intact)* | 286.952 | 1.000x |
| encoder self-attention mask removed | 297.740 | **0.964x** |

The rows are additive to 0.4 ms (65.2 - 10.8 = 54.4 against 54.8 measured), so this is structure,
not noise. **Removing the encoder mask is a 10.8 ms regression**: at `(B·K = 2048, h = 8, Lp = 80,
hd = 64)` the memory-efficient CUTLASS kernel *with* a mask beats flash *without* one, because
flash's tiling and softmax-rescaling overhead does not amortise over 80-token sequences. An earlier
advisory microbenchmark on the laptop's RTX 4090 Laptop GPU reported the opposite (1.17x in flash's
favour) and was wrong on the target card — the reason every timing now comes from node1.

So the item is the **cross-attention**: its mask is `(B, 1, 1, 5248)` broadcast over 384 queries,
it disqualifies flash across the entire 5,248-key memory, and it costs **65.2 ms of a 287 ms
step**. This is F-10's finding arriving from measurement rather than from FiDO's FLOP accounting.

Candidates to benchmark as *real* (function-preserving) variants, not ceilings:
`flex_attention` with a `BlockMask` built from `premise_len` at `BLOCK_SIZE` 32/64/128 — the block
grid runs over the memory axis where each slot is 80 contiguous positions, so full blocks are
skipped and only partial blocks pay a `mask_mod`; the two-call log-sum-exp split (target keys need
no mask at all); and varlen packing of the memory. Each must clear the fp32 1e-5 equivalence check
before it is anything but a number.

**REALISED 2026-08-03, and it clears the equivalence bar.** `flex_attention` with a `BlockMask`
over the memory axis, built once per step and shared across all `n_dec` decoder layers
(`arch_bench --batch batch1c`, idle card, settled, micro-batch 32):

| | ms/step | steps/s | MFU | VRAM | vs compile |
|---|---:|---:|---:|---:|---:|
| ! cross-attn mask removed (ceiling) | 221.901 | 4.51 | 0.577 | 20.29 | 1.292x |
| **flex128** | **229.094** | **4.37** | **0.559** | **20.29** | **1.252x** |
| flex64 | 230.029 | 4.35 | 0.557 | 20.29 | 1.247x |
| compile (reference) | 286.779 | 3.49 | 0.447 | 20.29 | 1.000x |

**88.9% of the mask cost recovered** (57.7 ms of the ceiling's 64.9 ms) by a function-preserving
change, net of building the `BlockMask` every step. **Block size does not matter** — 128 and 64
differ by 0.4%, which retires this document's earlier argument that `Lp = 80` not dividing 128 would
force a small block: the cross-attention's sparsity is real-vs-pad *within* slots and both
granularities capture it. `BLOCK_SIZE = 32` has no valid Triton config on torch 2.10 and is not an
option. Take 128, the default.

Equivalence, on `[S9]`'s own metric (`cli.py:199`, max abs error over a global reference scale) and
its own 1e-5 bar: **rel_err 8.733e-06 PASS**, permutation invariance under the new path
**8.733e-06 PASS**, `-inf` pattern identical over 1,536 non-finite and 25.3M compared logits.
**Read the margin, though**: the shipped path's own fp32 permutation noise is 4.4e-7--5.0e-7, some
20x below the bar, and this sits at 0.87x of it. The bar was calibrated for reduction-order
variation *within* one kernel and is being used here for a *different* kernel; it passes, with far
less headroom than anything else the project has measured against it. Anyone tightening
`perm_rel_err_fp32_max` should know this row exists.

**Stacked against the shipped code**: 342.3 -> 229.1 ms/step, MFU 0.374 -> 0.559,
VRAM 21.95 -> 20.29 GB, i.e. **1.494x** and **1.58 days off the R4 pilot pair** (4.78 -> 3.20),
from one flag and one call site with no geometry change and no custom CUDA.

### K1b — the encoder's padding is a PACKING problem, not an attention problem

`enc_proj` is 60.3% of forward FLOPs (pilot) and 57% of encoder positions are `<pad>`, so ~35% of
every training FLOP is spent on padding — but the ceiling above shows none of that is recoverable
by changing the attention kernel. It lives in the *projections*, and the lever is a variable-length
fold (`cu_seqlens`-style packing of the `(B·K, Lp)` batch) rather than a fused kernel.
`krell2022packing` prices the masking overhead at 4.3% against a ~2x ceiling;
`zhai2023bytetransformer` splits the win 24% (linear/elementwise) + 20% (attention) — and this
measurement says SCMD can expect the first term and not the second. Bound it before building it:
an `Lp = 40` ceiling row costs one benchmark and brackets what packing to the 34.483-token mean
could return.

### K1c — WIDTH x Lp at fixed depth: the width effect is an optimum, the Lp effect is a price

`arch_bench --batch batch4_wlp`, node1, idle card, settled, `n_enc=4 n_dec=6`, compile + flex128,
`--micro auto` (a fixed micro-batch would delete the `d=768/Lp=128` corner, which cannot fit at 32).
21 points; three flagged >3% inter-repeat spread and were re-measured at 30 iterations, all
confirming within 0.25%.

**examples/s** (micro-batch in parens) — the comparable metric across differing batch sizes, and
what epochs/day derives from:

| d \ Lp | 48 | 64 | 80 | 96 | 128 |
|---|---:|---:|---:|---:|---:|
| **384** | 305.5 (32) | 248.4 (32) | 205.5 (32) | 178.1 (32) | 140.0 (32) |
| **512** | 210.3 (32) | 169.5 (32) | **139.6 (32)** | 120.4 (32) | 92.8 (16) |
| **640** | 151.3 (32) | 118.4 (16) | 98.2 (16) | 84.5 (16) | 64.3 (8) |
| **768** | 115.8 (32) | 90.0 (16) | 74.6 (16) | 64.2 (16) | 48.5 (8) |

**The two axes separate cleanly, and only one of them is an optimisation.**

**Width is an efficiency optimum.** Mean MFU by width: **0.489 / 0.558 / 0.592 / 0.632** at
d = 384 / 512 / 640 / 768 — monotone, **+29%** end to end — and **independent of `Lp`** (within
±0.02 across the whole `Lp` range at every width). So a wider model is *cheaper per parameter* than
its FLOP count implies, and the pilot→main width step (512→768) costs less than the FLOP ratio
says. This bears directly on **F-9**: every depth-vs-width fit §7.4 cites is parameter-denominated,
and on this hardware parameters spent on width return more real throughput than the same parameters
spent elsewhere. It is measured on the card rather than transferred from a paper.

**`Lp` is a price, and the price curve is steeply superlinear.** Against S8b's committed coverage
table, at the shipped `d = 512`, in days for the R4 pilot **pair** (2 arms x 100 epochs):

| rung | Δ days | Δ coverage (citation-weighted) | **days per pp** |
|---|---:|---:|---:|
| 48 → 64 | +0.51 | +6.9 pp | 0.074 |
| 64 → **80** (shipped) | +0.56 | +2.6 pp | 0.217 |
| 80 → 96 | +0.51 | +1.4 pp | 0.364 |
| 96 → 128 | +1.10 | +1.1 pp | **1.003** |

13.5x from the first rung to the last; the shipped `Lp = 80` sits just past the knee.

**One fact recorded, and its status stated so it is not misread.** `[S8b]` pre-registered "the
smallest rung of `lp_ladder` clearing `premise_under_lp_frac_min = 0.90`"; `Lp = 64` measured
**0.8994** on the *distinct* population — a miss by 0.0006 — and the rule took 80. That 0.0006 is
now priced at **0.57 days on the pilot pair**, more on main. On the *citation-weighted* population
`Lp = 64` is 0.941, comfortably clear. **This is not a case for changing `Lp`.** The
pre-registration did exactly its job — rule fixed first, rule applied, no judgement taken — and
re-deciding once the number is visible is WR-20's move. What is genuinely new is that *which
population the 0.90 bar applies to* was settled by the rule's wording rather than argued, and that
specification question now has a price tag attached to it.

**An iso-throughput trade nobody had priced**, because width and `Lp` had never been swept together
(confirmed at 30 iterations: 139.8 vs 139.4 examples/s, 0.3% apart):

```
d=384, Lp=128:  139.8 ex/s   28.19 M params   coverage 0.983 distinct / 0.992 weighted
d=512, Lp= 80:  139.4 ex/s   47.22 M params   coverage 0.944 / 0.967          <- SHIPPED
```

For the *same wall clock*: near-complete premise coverage with a 40%-smaller model, or the current
coverage with the current model. It is a cost-equivalent pair, not a quality-equivalent one —
`d = 384` gives up MFU (0.511 vs 0.560) and 19 M parameters, and F-9's fits argue against narrow.
Priced, not proposed.

### K1d — head_dim is the hardware constraint; width is not (batches 8-9)

`n_enc=4 n_dec=6`, compile + flex128, micro-16, node1 idle and settled. Within each block the
parameter count is IDENTICAL (attention is `4d^2` whatever `h` is), so these are pure kernel effects.

**Width is free on the 64-grid.** With head_dim held at 64 and `d` stepping by 64 from 384 to 768,
MFU rises smoothly 0.468 -> 0.632 (+35%) and the odd multiples of 64 (448/576/704) sit ~1% off the
interpolated line. With head_dim held at **32** and `d` crossing the grid, off-grid widths (480, 544)
cost only **2.1%** and **2.7%** against their neighbours' midpoint. So `d` is a quality decision.

**head_dim is not.** At two fixed on-grid widths, iso-parameter:

| d = 512 | hd 64 | hd 32 | hd 128 | hd 16 |
|---|---:|---:|---:|---:|
| ms/step | **118.1** | 121.3 | 125.9 | 132.5 |
| penalty | — | +2.7% | +6.6% | +12.2% |

| d = 576 | hd 64 | hd 48 | hd 24 | hd 96 | hd 72 | **hd 36** |
|---|---:|---:|---:|---:|---:|---:|
| ms/step | **140.7** | 148.3 | 153.6 | 153.8 | 164.4 | **181.0** |
| penalty | — | +5.4% | +9.2% | +8.8% | +16.3% | **+28.7%** |

**Two tiers, and only the first is a rule.** Every head_dim that is a multiple of 8 costs
2.7-16.3%; every one that is not (36, 60, 68) costs 17-31%. The classes separate almost cleanly,
touching only at 72 (16.3%) and 60 (~17%) — consistent with a 16-byte vectorised load, 8 elements in
bf16, along the head axis. `hd 36` also uses **15% more VRAM** (13.53 vs 11.73 GB), which reads as a
fallback path rather than a slower tuned one. Within the multiples of 8 a second effect looked
unexplained -- 56 costs 3.5% and 72 costs 16.3% despite the same divisibility class -- and it is
resolved below.

So: **head_dim must be a multiple of 8** (hard, 17-31%), and **64 is a tuned optimum** worth a
further 3-16% with no exploitable gradient.

**A confound worth recording, because it was published internally before it was caught.** The first
sweep sat at `h = 8`, where `d = 8 x head_dim` makes "`d` on the 64-grid" and "head_dim a multiple
of 8" *the same statement* — not correlated, identical. It was read as a head_dim result costing
3-34%, and only breaking the identity (varying `h`) separated a ~2.5% width effect from a
17-31% head_dim one. **Location:** the projections are `d x d` GEMMs independent of `h`, so a
head_dim effect cannot originate there; and the penalty survives both the flex and the dense
cross-attention (1.47x and 1.41x at hd 68), so it is not the cross-attention kernel either. By
elimination it is the self-attention SDPA path, where head_dim is the kernel's inner dimension.

**LOCATED, by taking the model away.** `arch_bench --sdpa-sweep` runs `F.scaled_dot_product_attention`
alone at SCMD's two self-attention shapes, same `d`, same total attention work, no model around it
(node1, bf16, fwd+bwd, `enc` = `(B*K=1024, h, 80, hd)` with a key-padding mask, `dec_self` =
`(16, h, 384, hd)` without one):

| head_dim | 16 | **18** | 24 | 32 | **36** | 48 | **64** | 72 | 96 | 144 | 192 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| multiple of 8 | y | **n** | y | y | **n** | y | y | y | y | y | y |
| encoder shape, vs 64 | 2.26 | **10.37** | 1.68 | 1.39 | **6.38** | 1.17 | **1.00** | 1.42 | 1.23 | 2.10 | 1.87 |
| decoder self, vs 64 | 1.75 | 2.03 | 1.28 | 0.99 | 1.81 | 1.21 | 1.00 | 1.17 | 1.06 | 1.15 | 1.28 |

Three things follow, and together they close the question.

**(1) The divisibility rule is real and the step measurement understated it by an order of
magnitude.** The two non-multiples of 8 cost **10.37x** and **6.38x** at the encoder shape; every
multiple of 8 is inside 1.00-2.26x. No overlap. The 17-31% seen in the full step is that cliff
diluted by everything else the step does.

**(2) The 72 anomaly reproduces with nothing but SDPA present** -- 1.42x against 1.00x at 64, 1.17x
at 48 and 1.23x at 96, i.e. worse than the values on *both* sides. So it is a property of the
attention kernel, not of the model around it, and the earlier "second, unexplained effect" needs no
further explanation at the model level: there is nothing at the model level to explain.

**(3) It is the ENCODER shape that carries it.** Decoder self-attention -- same head dims, longer
sequence, no mask -- shows a far weaker spread (1.81x worst; head_dim 32 is a hair *faster* than
64). The encoder is the site with a key-padding mask, which disqualifies flash and pins it to the
memory-efficient backend. So head_dim sensitivity is a property of **the memory-efficient kernel at
short sequence lengths**. That is the same kernel K1's ceiling split found the encoder is better off
staying on (removing its mask was a 0.964x regression), so these two results are one kernel seen
from two directions.

**Replication:** `d=512 / hd=64` was measured in four separate batches — 116.750, 116.967, 118.096,
117.446 ms — a 1.2% spread.

### K2 — find out why 19% of the step is on the half-rate MMA, before changing anything

Pure measurement, no code change. Nsight Compute per kernel, correlated to call site:

```
ncu --set full --kernel-name-base demangled \
    --metrics sm__inst_executed_pipe_tensor_op_hmma.sum,\
sm__pipe_tensor_op_hmma_cycles_active.avg.pct_of_peak_sustained_active,\
sm__throughput.avg.pct_of_peak_sustained_elapsed,\
dram__bytes.sum.per_second,lts__t_sector_hit_rate.pct,\
launch__occupancy_limit_registers,launch__waves_per_multiprocessor
```

`launch__waves_per_multiprocessor < 1` on the `s1688` kernels confirms the occupancy hypothesis; a
tensor-pipe utilisation near 50% of peak on them confirms the half-rate reading. If both hold, the
fix is not a kernel — it is micro-batch and it collides with K6, which is why both are measured
before either is decided. If neither holds, `torch.compile(mode="max-autotune")` (Triton templates
+ cuBLAS candidates, autotuned per shape) is the off-the-shelf remedy and costs one flag.

### K3 — fuse the 22.4% that does no arithmetic

Three Triton fusions, in descending value:

1. **GELU into the `f1` GEMM epilogue.** The `4d`-wide intermediate is the largest tensor in the
   model; writing it, reading it, applying GELU, writing it again, reading it into `f2` is four
   passes over `4·A` bytes per layer. A fused epilogue removes two.
2. **`residual add + LayerNorm` as one kernel**, keeping the residual stream in **bf16**. This kills
   both the `CUDAFunctor_add<float>` line (4.8%) and most of the 163 `bfloat16_copy` launches.
   Numerics caveat: an fp32 residual accumulator is a real mixed-precision safeguard
   (`micikevicius2018mixed`'s swamping argument, which `zamirai2021bfloat16` locates entirely in the
   weight update). The honest form is bf16 residual with **fp32 LayerNorm statistics**, which is
   what every production bf16 recipe ships — and it goes through the same equivalence check as
   everything else in Stage A.
3. **`GammaBetaBackward` (2.0%)** is a known-slow PyTorch kernel for skinny reductions; a Triton
   replacement with a two-stage reduction is standard.

### K4 — stop materialising the 5,248-position memory

`encoder.py:167` does `torch.cat([xt, xp.view(b, k*lp, d)], dim=1)` plus a second `cat` for the
mask — 2.0% of the step and a fresh `(B, 5248, d)` allocation on a card where VRAM is the binding
constraint. Two routes: write both streams into one preallocated buffer at the source, or drop the
`cat` entirely and run cross-attention as **two calls combined by log-sum-exp** (target keys,
premise keys), which is exact and makes the premise half naturally block-sparse over the 64 slots
— i.e. it composes with K1's second kernel instead of fighting it.

### K5 — the benchmark measures a heavier loss than the run does

`cli.py`'s `throughput()` computes `F.cross_entropy(logits.reshape(-1, out_dim).float(), …)` over
**all 384 positions**, materialising a 404 MB bf16 logits tensor and an 808 MB fp32 copy at
micro-batch 32. The real objective (`objective.py:207`) gathers to the masked positions **first**,
so training touches roughly half of that. **The committed 341.916 ms therefore measures work the
run does not do**, and this must be corrected before any re-pin, not after. Separately, a chunked
or fused cross-entropy removes the fp32 materialisation entirely — worth VRAM *and* time on a tier
that peaks at 21.946 of 25.281 GB.

### K6 — the 72 MB L2 is an Ada lever nobody has pulled, and it opposes K2

Encoder activation is **5.37 MB/example** (pilot) / 8.06 MB/example (main). So the encoder's working
set is **L2-resident at micro-batch ≤ 13** (pilot) / **≤ 8** (main), and streams from HBM at 32.
Ada L2 delivers roughly 2–3× HBM bandwidth, and 22.4% of the step is bandwidth-bound.

This **contradicts K2's occupancy argument**, which wants larger micro-batches. The two must be
resolved by measurement, not by preference — sweep micro-batch 4…32 reporting
`dram__bytes.sum.per_second`, `lts__t_sector_hit_rate.pct` and `launch__waves_per_multiprocessor`
together. The result lands directly on **GAP-M5-006**, which is currently deciding micro-batch on
VRAM grounds alone. `cudaStreamSetAttribute` L2 persistence for the memory tensor is the follow-on
if residency turns out to be the dominant term.

### K7 — FP8, as a report-only arm

Ada's e4m3/e5m2 tensor cores run at 2× bf16 (330 vs 165 TFLOPS dense). The encoder is 62–66% of
FLOPs and its output passes through a LayerNorm before anything reads it — the most forgiving site
in the model for reduced precision. Ceiling if the encoder GEMMs halve: ~1.3× on the whole step.
**Report-only, never adopted on a throughput result**: the acceptance criterion is a loss-curve
equivalence check over a smoke run, and `kumar2024precision` is the reason (BF16 is the
infinite-precision reference across its 465 runs; FP8 is below the floor where precision stops
paying, at scales larger than SCMD's).

### K8 — CUDA graphs

95 distinct kernels and several hundred launches per step, on a model whose shapes are **static by
construction** (everything padded to `Lp`, `Ly`, `K_MAX`). `torch.compile(mode="reduce-overhead")`
or manual graph capture. Cheapest item on the list; `torch.compile` appears nowhere in the codebase
(`grep -rn "compile" scmd/` returns only `re.compile`).

### What NOT to do, and the reason, so the effort is not spent

**MQA/GQA on the cross-attention.** Its arithmetic intensity is **2147 FLOP/byte** against a 4090
ridge of **160** — compute-bound by a factor of 13. A KV-bandwidth cut buys nothing at training.
That confirms FiDO's own reading analytically and closes the axis. (At *sampling* the picture
inverts, because the memory is fixed across all 32–64 denoising steps and the per-layer cross-attn
K/V projections can be computed once per candidate and reused — function-preserving, and the
largest sampling lever available. It belongs to a separate S13/P7 pass, not here.)

**Note the near-miss:** the encoder self-attention's AI is **162.3 FLOP/byte against a ridge of
160**. It sits *exactly* on the roofline knee, which means a perfect kernel is simultaneously
compute- and bandwidth-saturated and *any* imperfection — an HBM round-trip for scores, a
materialised mask, non-contiguous q/k/v from `.transpose(1,2)` — drops it straight into
memory-bound. That is why it costs 2× its FLOP share today, and why K1 is worth writing rather than
tuning around.

---

## 4. What `tok/s` has to mean here

SCMD has no single token axis: 5,248 encoder positions per example (57% padding), 384 decoder
positions, ~192 of them scored. Four denominators, and they rank variants differently.

| metric | role |
|---|---|
| `examples_per_s` | **headline** — the only one that converts to epochs/day and therefore to days |
| `mfu` | 6-term FLOP count ÷ 161.4 TFLOPS — is the card being used |
| `scored_tok_per_s` | the learning-signal currency C2 and `chen2026augmentation` use |
| `useful_enc_tok_per_s` | non-`<pad>` encoder positions — makes the padding waste visible |

`peng2025dlmefficiency` names inconsistent denominators as a primary DLM-efficiency failure mode,
and prescribes *"throughput under fixed resource constraints"*. **Pre-registered rule: no variant
is ranked on a tok/s figure alone.** A kernel that raises `enc_tok_per_s` by processing more
padding is slower, and `examples_per_s` at fixed effective batch 64 is the only number that cannot
be gamed that way.

---

## 5. Two stages, and why they must not merge

> **Stage A — kernels and implementation** (K1–K8). Leaves the *function* intact. No quality
> question arises, so the rule is mechanical: adopt the fastest variant passing an equivalence
> check. No pass@1, no maintainer decision.
>
> **Stage B — geometry.** Alters the model. **Priced, never chosen.** Output is a days-per-arm
> column attached to §7.4's existing quality proposals; pass@1 at the smoke tier still decides.

Stage A's winner is adopted in the same commit that re-pins `[S9].pilot_step_ms` and friends as a
**disclosed DEVIATION block**, old and new both visible, exactly as the `Lp` re-pin did. A faster
kernel that quietly moves a committed `[m]` row is the failure this project has spent nine audit
editions on.

### The geometry box (Stage B)

Fixed, because moving them rebuilds `corpus_v2` and changes `corpus_id`: `Lp=80`, `Lt=128`,
`Ly=384`, `K=64`, head dim 64 (`bhojanapalli2020lowrank`), `causal=False`, exact permutation
invariance. Parameters held at 47.22 M ± 1.5 / 145.35 M ± 1.5.

| axis | range | lower bound | upper bound |
|---|---|---|---|
| `n_enc` | 4→12 (pilot), 6→22 (main) | ModernBERT 22L@149M; MobileLLM 24–30@135M; Tay `Small 32EL`; Raffel +1.93 GLUE | `levine2020depthwidth` fits 23L@125M **and** reports depth hurting at small width; `narang2021modifications` flat 6→24L, 5 seeds, best-matched setting in the set |
| `n_dec` | 4→12 | `xu2021tradinglayers`: 8-4 is +0.65, 11-1 is −1.59 | `kasai2021deepshallow` — a shallow decoder is free for AR and costs BLEU for the **iterative-NAR** arm, i.e. SCMD's decoder type. The only bound in the box measured on SCMD's decoder, and it forbids the cheap direction |
| `d` (h = d/64) | 384/512/640/768 | at 47 M, `d=512` buys ~10 layers and `d=384` buys ~20 | `levine2020depthwidth`'s too-deep-at-small-width failure |
| FFN form | 4×d GELU / 2.67×d GEGLU / sq-ReLU | `shazeer2020glu`; ModernBERT 1.5×d GeGLU; `so2021primer` | `narang2021modifications`, `portes2023mosaicbert` |
| cross-attn frequency | every 1/2/3/6 dec layers | `dejong2023fido` (24% fwd, 64% sampling, ≈0.2 EM); `xiao2019sharedattention` (+38.8% throughput, +0.06 BLEU) | `yang2020sublayer` — cross-attention leads the decoder's trajectory; space it, do not remove it |

Priced by the same arithmetic as §1: layer-sparse cross-attention saves **13.7% / 18.3% / 22.9%**
of forward at every-2nd / every-3rd / one-of-six, reproducing FiDO's 24% claim independently.

---

## 6. Protocol

**Per measurement point.**

```
build model on CPU (R9 calibration seeded → bitwise reproducible)
assert n_params within tier tolerance                    # else not iso-parameter; skip
VRAM ladder: largest micro_batch in (64,32,16,8,4,2,1) that fits
for micro_batch in {largest, largest/2, target}:         # target = the one accum reaches 64
    warmup 10 steps (30 if compiled, after compilation completes)
    3 independent repeats × 30 timed steps
    torch.profiler: per-kernel self time, grouped by class
    ncu on one step: the K2 metric set above
emit examples_per_s, mfu, scored_tok_per_s, useful_enc_tok_per_s, epochs_per_day, days_100ep
```

**Validity criteria, pre-registered.** A point failing any of these is reported invalid, never
silently averaged:

1. inter-repeat spread of ms/step ≤ 3%;
2. `nvidia-smi` reports no throttle reason other than `SW Power Cap` in the timed window;
3. `expected_params()` matches the built module (already asserted at S9);
4. **Stage A only** — the variant's forward output matches the shipped implementation to fp32
   relative error ≤ 1e-5, the same bar `[S9].perm_rel_err_fp32_max` uses, **and** S9's full
   permutation-invariance suite passes under the new path. Custom kernels, `torch.compile` and
   varlen packing all change reduction order, so this is a tolerance and not a bitwise check —
   and it is the tolerance the project already defends.

**Sustained vs burst — MEASURED 2026-08-04, and a training step does not decay.**
`arch_bench --sustain-min 30`, adopted stack, pilot micro-32, node1 verified idle throughout
(`contended: False` on every one of ~155 windows of 50 steps):

```
first 231.785 ms   last 230.579 ms   drift 0.9948   sustained/burst 1.0052
best  229.362 ms   worst 233.029 ms  (1.6% total spread over 30 min)
steady state: 77-80 C, SM 2595-2670 MHz, 407-425 W against a 450 W board limit
```

**The last window is 0.5% FASTER than the first.** There is no thermal decay in a training step at
all, and `[S9b]`'s draft stop clause (`sustained_ratio > 1.10`) is nowhere near firing.

This is the opposite of what extrapolating the GEMM probe would give, and the KB predicted the
direction: `references/gpu/OPEN.md` G-1 says a back-to-back 8192^2 GEMM is a *harder* duty cycle
than a training step, so its `sustained/burst = 0.9506` is an upper bound on the loss rather than an
estimate of it. The measurement says the bound is not merely loose, it is not reached. Note the
training step draws MORE power than the decaying GEMM did (416 W here against 398 W there) and still
does not decay -- power draw alone does not predict throughput decay, because the training step
interleaves memory-bound phases that a dense GEMM does not.

**So R4's calendar needs no sustained haircut**: pilot 1.60 days and main 4.61 (4.34 at micro-16)
stand as measured, and `[S16]`/`[S18]`'s `epochs_per_day` bands need no re-derivation on this
account. What remains unmeasured is anything past 30 minutes -- a 4.6-day run also exercises case
temperature, VRM heat-soak and driver clock policy that half an hour cannot reach (G-1's own
caveat, unchanged).

**The instrument this replaces.** `throughput()` times 3 warmup + 10 iterations
≈ **4.4 seconds**. A desktop 4090 holds boost far longer than that, so **341.916 ms is a
boost-clock figure** and every epochs/day pin derived from it inherits the optimism. Measure: 10
minutes of continuous steps, `nvidia-smi` at 1 Hz (SM clock, power, temperature, throttle reasons),
report `sustained_ratio`. At 1.08, 100 pilot epochs is 2.58 days and `[S16]`'s ±15% still passes
while being wrong. 20 minutes per tier.

**Two harness gaps to close first.** (a) `synthetic_batch` draws `premise_len ~ U[40, 80]`, whose
*floor* is above the corpus mean of 34.483 — so every padding-sensitive variant (K1, K3, K4) must
run on a real `corpus_v2` shard sample, not on the synthetic batch. (b) K5: the benchmark's loss is
heavier than the objective's.

---

## 7. Cost

| | GPU-min |
|---|---:|
| K2 measurement pass (ncu, both tiers, micro-batch sweep) | 45 |
| Stage A single-factor points, 2 tiers | 42 |
| compiled variants (compilation time dominates) | 56 |
| Stage A compositions | 18 |
| Stage B geometry, 2 tiers | 40 |
| sustained-clock, 2 tiers | 40 |
| re-runs / invalid points, 25% | 60 |
| **total measurement** | **≈ 5 GPU-hours** |

Engineering time is the real cost and it is not GPU-bound: K1 is ~150 lines of Triton plus a
backward, K3 three fusions, K4/K5/K8 are refactors. Estimate 3–5 focused days. **Against 4.8 days
of pilot arms plus 6.19 days of main, with ~49% of the step currently unexplained, the payback is
one run.**

---

## 8. Pre-registration — draft `config/gates.toml` block

Committed **before** the sweep runs, which is what makes the decision rule a rule.

```toml
# ═════════════════════════════════════════════════════════════════════════════════════════════════
[S9b]
module = "M3"
title = "CUDA kernel optimization and the iso-parameter throughput frontier on node1's 4090"
required_tiers = ["unit", "gpu24"]
required_measurements = [
  "bench.baseline_examples_per_s", "bench.baseline_mfu", "bench.sustained_ratio",
  "bench.attn_kernel_time_frac", "bench.tensor_pipe_util_pct", "bench.l2_hit_rate_pct",
  "bench.best_impl_speedup", "bench.best_impl_equiv_rel_err",
  "bench.pad_waste_frac", "bench.f9_depth_arm_cost_frac", "bench.f10_lsa_saving_frac",
]
do_not_proceed_if = """
`bench.sustained_ratio` exceeds 1.10 — the committed `[S9]` ms/step pins and every epochs/day
figure derived from them (`[S16]`, `[S18]`) are burst-clock measurements over a 4.4-second window,
and a >10% sustained penalty means the 2.38-day and 6.19-day headlines are wrong by more than
`[S18]`'s own tolerance. Re-pin against a sustained measurement before authorising either run.
"""
[S9b.thresholds]
# ── STAGE A: adopt the fastest variant that computes the SAME FUNCTION. No quality question
# arises, so the rule is mechanical and is written before the numbers exist.
impl_equiv_rel_err_max = 1e-5       # same bar as [S9].perm_rel_err_fp32_max. Custom kernels,
                                    # torch.compile and varlen packing all change reduction order,
                                    # so this is a tolerance, not a bitwise check.
impl_adopt_min_speedup = 1.05       # below this the maintenance surface is not worth it
impl_must_pass_s9_invariance = true # the adopted path re-runs S9's WHOLE suite, not a subset
fp8_report_only = true              # K7 is never adopted on a throughput result; the acceptance
                                    # criterion is a loss-curve equivalence check on a smoke run

# ── STAGE B: geometry is PRICED, NOT CHOSEN. No threshold here, on purpose. A geometry that wins
# throughput has not thereby won anything — pass@1 at the smoke tier decides, and this sweep exists
# to put a days-per-arm number beside each of §7.4's quality proposals so that decision is made
# with the cost visible. Selecting a geometry on tok/s is WR-20's move aimed at the hardware.
report_only = ["geometry_frontier"]

# ── The headline is examples_per_s at a FIXED effective batch of 64 over corpus_v2. NOT any tok/s
# figure: `peng2025dlmefficiency` §3 names inconsistent denominators as a primary failure mode of
# DLM efficiency reporting, and an encoder-token rate rewards a variant for processing more <pad>.
# The three tok/s columns are reported beside it and rank nothing.
headline_metric = "examples_per_s"
effective_batch = 64
sustained_window_s = 600
repeats = 3
timed_steps = 30
inter_repeat_spread_max = 0.03
```

---

## 9. What this cannot answer

- **It cannot choose a geometry.** Throughput is not the objective; verified pass@1 is. Stage B
  produces a cost column and stops.
- **It measures training, not sampling.** F-10's 64% lever and the cross-attention K/V reuse across
  denoising steps are *sampling* levers, where the decoder is 95% of cost at 32–64 passes ×
  64 candidates. Same harness, separate design, S13/P7.
- **One card, one torch build.** Every figure is node1-only by the same rule that makes `[S9]`'s
  four throughput rows node1-only, and it expires when the interpreter or the torch build moves.
  Section 2's shares were taken on a *laptop* 4090 and are advisory ranking evidence, not `[m]`.
- **The `s1688` reading is a hypothesis.** It is consistent with the kernel names and with the
  occupancy arithmetic, and it is falsifiable by the K2 metric set. It must not enter a report as a
  finding until Nsight Compute has confirmed it on node1.

---

## Appendix — ready-to-paste §7.4 finding

To insert in `doc/techreport/sections/08-gaps.tex` immediately after F-9.

```latex
\textbf{F-9b --- Half the step time is unexplained by either roofline, the attention is running on
the wrong kernel, and F-9's own proposal is 15--40\% more FLOPs at fixed parameters.}
Every §7.4 finding is denominated in quality per \emph{parameter}; the binding constraint is 4.8
days of one card, and the two do not convert. Against the committed \meas{341.916}\,ms/step, the
six named terms of \code{flops\_per\_example} account for \derived{130.2}\,ms at 100\% of measured
peak and the elementwise traffic for \derived{44.4}\,ms at 100\% of spec bandwidth --- leaving
\derived{49\%} of the step in neither, i.e.\ $\sim$2.4 days of the pilot pair in kernel
inefficiency. A profile of the real step attributes \derived{26.2\%} to
\code{fmha\_cutlass\{F,B\}\_bf16\_aligned\_64x64\_sm80} against a $\sim$13\% FLOP share: the
materialised boolean \code{attn\_mask} at \code{layers.py:170} disqualifies the FlashAttention
backend at both dominant call sites, verified by direct dispatch probe. Yet the shape does not need
FlashAttention at all --- one premise slot's q/k/v plus a \emph{full} fp32 $80\times80$ score
matrix is \derived{55\,KB} against Ada's 100\,KB shared memory per block, so a single-pass resident
kernel with no online softmax and no recompute is available and no library ships it. A further
\derived{22.4\%} does zero arithmetic (fp32 residual adds, 163 \code{bfloat16\_copy} launches,
LayerNorm), \derived{$\sim$19\%} sits on \code{s1688} (\code{mma.m16n8k16}'s half-rate predecessor)
in single-stage configurations, and \code{torch.compile} appears nowhere in the codebase on a model
whose shapes are static by construction. Separately, \code{throughput()} times 4.4 seconds, so
\meas{341.916}\,ms is a boost-clock figure that \gategate{S16} and \gategate{S18} inherit, and it
scores a \emph{heavier} loss than \code{objective.py:207} does. Meanwhile the largest term nothing
names is padding: \code{enc\_proj} is \derived{60.3\%} of forward and the mean premise is
\meas{34.483} tokens in an 80-token slot, so \derived{$\sim$35\%} of every training FLOP is spent on
\code{<pad>} --- the regime \parencite{zhai2023bytetransformer} decomposes as 24\% $+$ 20\%. And
iso-parameter is not iso-FLOP at a Fusion-in-Decoder shape: an encoder layer costs
$\sim$13.7$\times$ a decoder layer in FLOPs for 0.75$\times$ the parameters, so F-9's own
re-matching recipe costs \derived{1.15/1.26/1.34/1.40$\times$} forward at
\code{n\_enc} $= 6/8/10/12$, i.e.\ \derived{+1.24 days} across the two pilot arms at the middle
rung. \textbf{Proposal} (P4 entry, pre-registered as \gategate{S9b}, $\approx$5 GPU-hours and 3--5
engineering days against 11 days of runs): a two-stage program --- Stage~A adopts
\emph{function-preserving} kernel work (bespoke resident attention, epilogue fusion, no
\code{mem} materialisation, chunked CE, CUDA graphs) under an fp32 $10^{-5}$ equivalence check plus
S9's full invariance suite, and re-pins the four \gategate{S9} throughput rows as a disclosed
DEVIATION exactly as the $L_p$ re-pin did; Stage~B \emph{prices} each literature-endorsed geometry
in days-per-arm and chooses nothing, so F-9's depth arm and F-10's LSA arm reach the maintainer
with a cost beside them.
```
