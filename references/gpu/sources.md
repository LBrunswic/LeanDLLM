# Sources — the external claims behind `references/gpu/`, with their quotes

Deliberately **not** in `scmd.bib`. That library is a bibliography of *papers* kept in four-way sync
with `references/INDEX.md`, `CLAUDE.md` and the whitepaper's Appendix B, and every entry must have a
note file and an archived PDF (`tests/unit/test_refs_library.py`, `MIN_KEYS = 248`). Most of what is
below is **vendor documentation** — no arXiv id, no eprint, nothing to archive at `pdf/<id>.pdf` —
so filing it there would mean seven new `NO_PDF` rows and a bibliography that is no longer a
bibliography. It lives here instead, self-contained, and nothing about the four-way sync moves.

**Provenance is marked per source, because it is not uniform.**

| mark | meaning |
|---|---|
| **[local]** | re-derivable offline from `references/gpu/pdf/` with `pdftotext`. The strongest kind. |
| **[fetched]** | transcribed from the live page on 2026-08-03 by `WebFetch`, whose extraction step is itself a model. Treat a `[fetched]` quote as accurate in substance and *approximate in wording* until someone re-reads the page. |

That distinction is this file's whole point. CLAUDE.md's citation-hygiene rule exists because a
web-retrieved summary once misreported `prabhudesai2025diffusion`'s critical-compute fit by 13
orders of magnitude — and **one of the fetches below made exactly that class of error**, see S-3.

---

## S-1. NVIDIA Ada GPU Architecture Whitepaper v2.02 **[local]**

`references/gpu/pdf/nvidia-ada-gpu-architecture-v2.02.pdf` ·
<https://images.nvidia.com/aem-dam/Solutions/geforce/ada/nvidia-ada-gpu-architecture.pdf>

Table 1, *GeForce RTX 4090 vs GeForce RTX 3090 Ti / 2080 Ti Specifications* — the column for the
4090, verbatim:

```
CUDA Cores 16384 · SMs 128 · GPU Boost Clock (MHz) 2520 · FP32 TFLOPS 82.6
Tensor Cores 512 (4th Gen) · Tensor TFLOPS (FP8) 660.6/1321.2¹
Memory Size and Type 24 GB GDDR6X · Memory Clock (Data Rate) 21 Gbps
Memory Bandwidth 1008 GB/sec · L1 Cache/Shared Memory 16384 KB · L2 Cache 73728 KB · TGP 450 W
```

> "1- Using Sparsity feature"

**That footnote is load-bearing.** 660.6 is dense FP8 and 1321.2 is FP8 *with structured sparsity*;
quoting 1321.2 as a dense figure inflates the card by 2×, and quoting 660.6 as *reachable* inflates
it by another 2× (see S-5 and `notes/precision.md`).

Also verbatim:

> "outfitted with 98304 KB of L2 cache, an improvement of 16x over the 6144 KB that shipped in"
> GA102

> "144 Streaming Multiprocessors (SMs), and a 384-bit memory interface with 12" 32-bit controllers
> — the **full** AD102, of which the 4090 ships 128 SMs and 73728 KB.

> "Fourth-Generation Tensor Cores, four Texture Units, a 256 KB Register File, and 128 KB of" L1 —
> per SM; each of its four partitions has "a 64 KB register file, an L0 instruction cache, one warp
> scheduler".

**Two L2 ratios, both true, easily confused**: the full die is 96 MiB = **16×** GA102's 6 MiB; the
4090 ships 72 MiB = **12×**. Say which.

## S-2. NVIDIA Ada GPU Architecture Tuning Guide **[fetched]**

<https://docs.nvidia.com/cuda/ada-tuning-guide/index.html>

> "The maximum number of concurrent warps per SM is 48, remaining the same compared to compute
> capability 8.6 GPUs"

> "the maximum number of thread blocks per SM is 24"

> "the maximum shared memory per thread block is 99 KB" — of "100 KB" per SM, CUDA reserving 1 KB.

> "supports shared memory capacity of 0, 8, 16, 32, 64 or 100 KB per SM"

> "the combined L1 cache capacity is 128 KB"

> "98304 KB in AD102, 16x larger than GA102"

> "Devices of compute capability 8.9 have 2x more FP32 operations per cycle per SM than devices of
> compute capability 8.0"

> "it is recommended to compile explicitly for 8.9 to benefit from the increased FP32 throughput"

The last two are the only *actionable* lines in the guide for SCMD — see `notes/kernels.md` §1.

## S-3. CUDA C++ Programming Guide, Compute Capabilities **[fetched — and it was wrong]**

<https://docs.nvidia.com/cuda/cuda-programming-guide/05-appendices/compute-capabilities.html>

Asked for the 8.9 column, the fetch returned **"Maximum number of resident warps per SM: 64"** and
**"Maximum amount of shared memory per SM: 128 KB"**. Both are the **8.0 (A100)** values. The
table is a wide multi-column grid and the extractor read across the wrong column.

The correct 8.9 values are 48 warps and 100 KB, per S-2, per the measured
`A-device-properties` (`max_threads_per_sm` **1536** = 48 × 32, `shared_memory_per_multiprocessor`
**102400**), and per S-1's per-SM description. **Recorded as a failure, not deleted**: it is the
cheapest available demonstration that a fetched spec table is not evidence, and it is why
`A-device-properties` asks the driver instead of quoting a page.

The one line worth keeping from it: *"Ratio of FP32 to FP64 Throughput: 64:1"* for 8.9 — consistent
with consumer Ada's crippled FP64, and with S-1's note that FP64 exists only so "programs with FP64
code operate correctly".

## S-4. NVIDIA Matrix Multiplication Background User Guide **[fetched]**

<https://docs.nvidia.com/deeplearning/performance/dl-performance-matrix-multiplication/index.html>

> "matrix dimensions would need to be multiples of 8 elements for best efficiency (or 64 elements
> on A100)"

> "We recommend choosing matrix dimensions to be multiples of 16 bytes (8 for FP16 as in Table 1);
> if this is not possible, choosing multiples of a smaller power of two (such as 8 or 4 bytes) often
> still helps performance."

Tile sizes available in cuBLAS, most to least efficient: **"256x128 and 128x256 (most efficient)"**,
then 128x128, 256x64/64x256, 128x64/64x128, then **"64x64 (least efficient)"**.

**Tile quantization** — *"when matrix dimensions are not divisible by the thread block tile size"*:

> "due to tile quantization, the case…executes 1.5x as many arithmetic operations as…despite
> needing only 0.39% more operations algorithmically"

**Wave quantization** — *"the total number of tiles is quantized to the number of multiprocessors on
the GPU"*:

> "GPU utilization will be highest when the number of tiles is an integer multiple of 108 or just
> below" (A100, "108 SMs") — and crossing a boundary makes *"GFLOPS roughly halve and duration
> roughly double"*.

**For node1 substitute 128.** This is the framework that explains the measured `Lp = 80` penalty
(`notes/shapes.md`).

## S-5. FP32-accumulate is half-rate on GeForce **[fetched]**

<https://forums.developer.nvidia.com/t/fp8-fp16-accumulation-on-ada-rtx-4090/294400> ·
<https://forums.developer.nvidia.com/t/ada-geforce-rtx-4090-fp8-cublaslt-performance/250737>

The first thread cites an *"updated Whitepaper"* confirming **"fp32 accumulate is half-rate on
geforce"**. NVIDIA staff (`mnicely`), on FP8 through cuBLASLt:

> "The compute type must be CUBLAS_COMPUTE_32F."

Those two together are the whole story of this card's arithmetic ceiling, and SCMD sits on the
wrong side of both by necessity. **Measured and confirmed on node1** — `F-fp16-accumulate`,
`F-fp8-scaled-mm` — in `notes/precision.md`.

The second thread is a cautionary tale: its author measured ~330 TFLOPS of FP8, compared it against
**660** believing that to be the dense figure, and concluded the card was delivering "roughly 50% of
rated performance". Per S-1's footnote 660.6 *is* dense and 1321.2 is sparse — so the real finding
was the half-rate FP32 accumulate of S-5, not a defect. No NVIDIA staff answered.

## S-6. Molybdenum: *The Case for Co-Designing Model Architectures with Hardware* **[fetched]**

arXiv:2401.14489 · <https://arxiv.org/abs/2401.14489>

The only source found that states width/depth rules as *hardware* constraints rather than as
quality trade-offs:

> "Ensure the inner and outer dimension of the GEMM is divisible by 128 bytes (64 FP16 elements)"

> "Ensure that the number of blocks that the output matrix is divided into is divisible by the
> number of streaming multiprocessors."  — quoting 80 (V100), 108 (A100), 144 (H100)

- vocabulary size "divisible by 64"
- `h/a` (hidden per head) and `h/t` "divisible by a power of two, though there is no further benefit
  to going beyond 64"
- micro-batch `b` "as large as possible"; `(b·s)` "divisible by a power of two"

Reported effect — reshaping GPT-3 2.7B (`h=2560`, `a=32`) to `a=20` is *"almost 20% faster"*, and
overall:

> "the throughput of models with efficient model shapes is up to 39% higher while preserving
> accuracy compared to models with a similar number of parameters but with unoptimized shapes"

**This is a genuine arXiv paper and the one entry here that could justify a `scmd.bib` row** if a
later stage acts on it. It is not filed there yet because nothing has.

## S-7. FlashAttention hardware support **[fetched]**

<https://github.com/Dao-AILab/flash-attention>

> "FlashAttention-2 supports Ampere, Ada, or Hopper GPUs (e.g., A100, RTX 3090, RTX 4090, H100)"

> "supports all head dimensions up to 256"

with the consumer caveat that head dim **> 192 on the backward pass** wants A100/H100, and that
head-dim-256 backward works on consumer cards only without dropout (from 2.5.5). SCMD's head dim is
**64**, so none of this binds today — it binds the moment anyone widens a head.

**FlashAttention-3 is Hopper-only**, because it is built on TMA and `wgmma` (S-8). There is no FA3
on this card, and the practical attention ceiling is FA2's.

## S-8. Asynchronous copy and the Hopper-only primitives **[fetched]**

Colfax Research, *CUTLASS Tutorial: Efficient GEMM kernel designs with Pipelining* ·
<https://research.colfax-intl.com/cutlass-tutorial-design-of-a-gemm-kernel/>

> "Starting with the Ampere architecture, NVIDIA introduced cp.async, which allows memory copy to
> happen asynchronously in the same warps that are also doing math."

and, for the generation SCMD does **not** have:

> "PipelineTmaAsync, can create a multi-stage pipeline used in a Hopper GEMM kernel that overlaps
> TMA with WGMMA, which is the primitive tensor core instruction on Hopper"

Ada (`sm_89`) has `cp.async` and `mma`; it has **neither TMA nor `wgmma`**. Any kernel recipe,
Triton config or CUTLASS example written for `sm_90` is not portable here, and any blog benchmark
quoting Hopper numbers is measuring different instructions.

## S-9. CUDA L2 cache control **[fetched]**

<https://docs.nvidia.com/cuda/cuda-programming-guide/04-special-topics/l2-cache-control.html>

`cudaAccessPolicyWindow` "specifies a contiguous region of global memory and a persistence property
in the L2 cache for accesses within that region"; the reservable share is bounded by
`persistingL2CacheMaxSize` and the window by `accessPolicyMaxWindowSize`. Both are **measured on
node1** in `F-l2-persistence` rather than quoted — 49.5 MiB and 128 MiB. See `notes/kernels.md` §3.

The L1/shared split is chosen with `cudaFuncSetAttribute(...,
cudaFuncAttributePreferredSharedMemoryCarveout, ...)`, unchanged from Ampere.

## S-10. FP8 training requirements — NVIDIA Transformer Engine **[fetched]**

<https://docs.nvidia.com/deeplearning/transformer-engine/user-guide/examples/fp8_primer.html> ·
<https://docs.nvidia.com/deeplearning/transformer-engine/user-guide/features/low_precision_training/fp8_delayed_scaling/fp8_delayed_scaling.html>

What FP8 costs above the silicon, and the grounding for [optimizations](notes/optimizations.md) §3:

- **Delayed scaling** *"maintains a rolling history of amax values and computes the scale from the
  previous iteration's statistics"*. `amax_history_len` defaults to **1024**; the guidance is to
  raise it to **2048–4096** *"if loss spikes during long-horizon training"*.
- **Cold-start divergence:** *"Outlier gradients in early steps can overflow the FP8 range, causing
  NaN loss before the amax history stabilizes."* Mitigation: warm up in BF16 for ~100 steps, or use
  current scaling. *"Check loss curves for divergence in the first 200 steps."*
- **Format split:** E4M3 *"gives higher precision at the cost of narrower dynamic range, making it
  right for weights and activations"*; E5M2 *"covers a wider range with less precision, which suits
  gradients better"*.

**One claim in this material is refuted by this repo's own measurement.** A secondary source states
the RTX 4090 *"lacks the dedicated FP8 Tensor Cores"*. It does not: `F-fp8-scaled-mm` measures
**329.09 TFLOPS**, exactly 2× bf16, which is unreachable without them — and S-2 records NVIDIA's own
description of Ada's fourth-generation cores as *"featuring the Hopper FP8 Transformer Engine"*.

What may well be true in the same source is the **operational** half — that Transformer Engine
targets Hopper/Blackwell and that on Ada `te.Linear` *"will silently fall back to BF16 rather than
error"*. **Unverified here.** It is recorded because it is the expensive failure shape: no error, no
speedup, and a numerics change still to be ruled out.

## S-11. `micikevicius2022fp8` — FP8 Formats for Deep Learning **[fetched]**

arXiv:2209.05433 · the OCP-adopted spec. E4M3 = 1s/4e/3m, **±448**, *"NaN"* only and no infinities —
its range *"is extended by not representing infinities and having only one mantissa bit-pattern for
NaNs"*. E5M2 = 1s/5e/2m, **±57,344**, IEEE 754 specials.

> "The recommended use of FP8 encodings is E4M3 for weight and activation tensors, and E5M2 for
> gradient tensors."

## S-12. `peng2023fp8lm` — FP8-LM: Training FP8 Large Language Models **[local]**

arXiv:2310.18313 · quotes re-derived with `pdftotext`.

> "Nvidia Transformer Engine (TE) … applies FP8 solely for GEMM computation and still retains master
> weights and gradients using high precision, e.g., FP16 or FP32. As a result, the end-to-end
> speed-up, memory and communication cost savings are very limited"

> "we propose two techniques: precision decoupling and automatic scaling for preventing the loss of
> critical information"

> "the gradient statistics can use lower precision, while the master weights necessitate high
> precision. More concretely, the first-order gradient moment can tolerate a high quantization error
> and can be assigned with low-precision FP8, while the second-order moment requires a higher
> precision"

## S-13. `fishman2024scaling` — Scaling FP8 training to trillion-token LLMs **[fetched]**

arXiv:2409.12517 · 7B on 256 Gaudi2, up to 2T tokens, *"a 20-fold increase over previous limits"*.
Instabilities *"were not observable in earlier works with shorter durations"*, traced to
*"outlier amplification by the SwiGLU activation function, which happens only over prolonged
training periods"* and *"linked to a SwiGLU weight alignment process"*. Fix: **Smooth-SwiGLU**, plus
the first FP8 quantization of both Adam moments; ~34% throughput at BF16-parity.

## S-14. `lee2024fp8` — To FP8 and Back Again **[local]**

arXiv:2405.18710 · quotes re-derived with `pdftotext`. The stability paper, and its most useful
result is about **BF16**:

> "we found that the BF16 models diverged for 18 of 188 runs"

with *"no loss divergence … for the 70 TF32 models trained"*, and the authors noting the ~10% rate
*"underestimates the true rate of training loss divergence"*. Also:

> "the naïve application of FP8 to LLM training is unstable and requires additional techniques to
> become viable"

> "Fishman et al. (2024) go further, discovering that Llama 7B models trained in FP8 begin to diverge
> after 200B tokens of training, supporting our claim that reduced-precision methods induce hidden
> instabilities that may emerge only [later]"

Their contribution is *"a metric for quantifying the loss landscape sharpness of models that can
predict when training divergence will occur"*.

## S-15. DeepSeek-V3 — fine-grained FP8, and the 14-bit accumulator **[fetched]**

arXiv:2412.19437 · scaling on a **1×128 tile** basis for activations and **128×128 block** for
weights — *"a fine-grained quantization method that applies scaling at a more granular level to solve
the low-precision training highly sensitive to outliers issue"* — reaching *"relative loss error …
consistently below 0.25%"* against BF16. E4M3 throughout.

The hardware limit it works around:

> "after aligning 32 mantissa products by right-shifting based on the maximum exponent, the Tensor
> Core only maintains their highest 13 fraction bits for addition, and truncates bits exceeding this
> range" — accumulation *"limited to retaining around 14 bits"*

> "GEMM operations with K=4096 can result in maximum relative errors approaching 2%"

**Their fix is WGMMA-based** — promoting to FP32 registers on CUDA cores every `N_c` steps — and is
therefore unavailable on Ada (S-8: no `wgmma`).

## S-16. torchao float8 — what is actually supported on sm89 **[fetched]**

<https://github.com/pytorch/ao> · <https://docs.pytorch.org/ao/stable/workflows/training.html>

Float8 training is enabled on consumer Ada (the 4090) as well as Hopper. **Granularity is the
catch**: tensorwise is *"the default recipe … computes a single scaling factor for each tensor"* and
is supported on sm89, while the **axiswise/rowwise kernel is CUTLASS-based and "not currently
supported on any GPU besides H100"**; 128×128 blockwise is prototype. So on this card FP8 means
**tensorwise scaling only** — the coarsest rung of S-15's ladder.
