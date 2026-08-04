# kernels — what this card's instruction set actually offers, and the four levers that are real

**Consumer:** anything that reaches below `torch.nn` — a Triton kernel, a CUTLASS config, an
`sdpa_kernel` choice, a compile flag; and every blog recipe copied from an A100 or H100 post, most
of which do not apply.

## The one sentence

**Ada is Ampere's instruction set with a much bigger L2 and a fourth-generation tensor core — it has
`cp.async` and `mma`, and it has neither TMA nor `wgmma`** — so every Hopper kernel recipe is
off-target, and the four levers that are actually available here are `sm_89` codegen, the compiler,
the L2 reservation, and FP8.

## 1. Compile for `sm_89` — the cheapest line in this note

The Ada Tuning Guide (S-2):

> "Devices of compute capability 8.9 have 2x more FP32 operations per cycle per SM than devices of
> compute capability 8.0"

> "it is recommended to compile explicitly for 8.9 to benefit from the increased FP32 throughput"

A binary built for `sm_80` and run on `sm_89` through PTX JIT does not get that. **Check it rather
than assume it** — `torch.cuda.get_arch_list()` should contain `sm_89`, and any hand-built extension
(`TORCH_CUDA_ARCH_LIST`) must name `8.9` explicitly. Cheap to verify, invisible when wrong.

This is an FP32 claim, and SCMD's GEMMs are bf16, so the direct effect on the step is small — but
the non-GEMM third of the step ([OPEN.md](../OPEN.md) G-3) is where fp32 elementwise work lives.

## 2. What the instruction set has and has not

| | Ada `sm_89` | Hopper `sm_90` |
|---|---|---|
| async global→shared copy | **`cp.async`** ✓ | TMA |
| tensor core MMA | `mma` (warp-level) | **`wgmma`** (warpgroup) |
| thread-block clusters / DSMEM | ✗ | ✓ |
| FP8 tensor cores | ✓ (4th gen) | ✓ |

From S-8:

> "Starting with the Ampere architecture, NVIDIA introduced cp.async, which allows memory copy to
> happen asynchronously in the same warps that are also doing math."

and the Hopper pipeline that Ada cannot express:

> "PipelineTmaAsync, can create a multi-stage pipeline used in a Hopper GEMM kernel that overlaps
> TMA with WGMMA, which is the primitive tensor core instruction on Hopper"

**Three consequences worth not rediscovering:**

- **FlashAttention-3 does not run here.** It is built on TMA and `wgmma`. FA2 is the ceiling
  (S-7 — Ada is listed as supported, head dims to 256; SCMD's 64 is far inside).
- **A `sm_90` CUTLASS example or Triton config is not portable.** Stage counts, tile shapes and
  pipeline depths tuned for a warpgroup MMA with TMA prefetch mean something different on `mma` +
  `cp.async`.
- **Any benchmark quoting H100 kernel numbers is measuring different instructions**, not the same
  kernel on smaller silicon.

## 3. The L2 reservation — 49.5 MiB you can pin

`F-l2-persistence`, measured on node1 **[m]**:

| | |
|---|---|
| L2 total | 75,497,472 B (**72 MiB**) |
| **max persisting** | **51,904,512 B (49.5 MiB)** — **68.75%** of L2 |
| max access-policy window | 134,213,632 B (128 MiB) |

`cudaAccessPolicyWindow` (S-9) marks a contiguous global region as persisting, and up to 49.5 MiB of
the L2 will be held for it in preference to streaming traffic. Given [memory](memory.md)'s measured
**4.09× cliff** between L2-resident and HBM-resident working sets, this is the one API on the card
that can move a bandwidth-bound kernel by a large factor.

**It is not a lever for SCMD's training step as shipped** — the pilot's activations peak at 21.9 GB
and nothing hot is 49.5 MiB. It is a lever for a *future* kernel with a small, repeatedly-read
operand: an embedding slice, a shared premise encoding reused across `K` slots, a KV block. Recorded
so that whoever writes such a kernel knows the budget without measuring it again.

The L1/shared split is the other runtime knob, unchanged from Ampere:
`cudaFuncSetAttribute(..., cudaFuncAttributePreferredSharedMemoryCarveout, ...)`, with Ada
supporting *"shared memory capacity of 0, 8, 16, 32, 64 or 100 KB per SM"* out of a *"combined L1
cache capacity is 128 KB"* (S-2).

## 4. Occupancy on Ada is not occupancy on A100

From S-2, and confirmed by `A-device-properties`/`A-occupancy-ceiling` **[m]**:

| | Ada `sm_89` | A100 `sm_80` |
|---|---|---|
| max warps / SM | **48** (1,536 threads) | 64 (2,048) |
| max thread blocks / SM | **24** | 32 |
| 32-bit registers / SM | 64 K | 64 K |
| **registers / thread at 100% occupancy** | **42** | 32 |
| shared memory / SM | 100 KB (99 KB per block) | 164 KB |

Three practical consequences:

- **A block of 1,024 threads can never reach full occupancy** — 1,536 is not a multiple of 1,024, so
  one block resides and 512 threads' worth of slots idle. 256 and 512 divide it; 128 gives the
  finest granularity against the 24-block ceiling (24 × 128 = 3,072 > 1,536, so blocks, not threads,
  stop being the limit below 64 threads).
- **You get 42 registers per thread at full occupancy, not 32.** A kernel spilled down to 32 to hit
  100% on an A100 is leaving a quarter of the register file unused here; re-tune rather than port.
- **Shared memory is 100 KB, not 164 KB.** A kernel sized to an A100's shared memory does not fit,
  and the failure is a launch error rather than a slowdown.

**And beware the spec table.** S-3 records the CUDA Programming Guide's compute-capability grid
being misread — 8.9 returned as 64 warps / 128 KB, which are 8.0's numbers. Ask the driver.

## 5. The compiler is the largest lever actually taken

`torch.compile` is worth **1.22×** on the pilot step, reproducibly (345.88 → 282.85 ms across two
independent runs, `arch_bench` batch1 — [sustained](sustained.md) §4). That is far more than the
few percent the folklore quotes, and [memory](memory.md) §3 offers a candidate reason specific to
this card: fusion keeps intermediates inside a 72 MiB L2 that an A100 does not have.

Ranking of what has been measured, largest first:

| lever | measured | status |
|---|---|---|
| FP8 (`torch._scaled_mm`) | **2.01×** on a GEMM | real, and **not** for the R4 pair — see [precision](precision.md) §2 |
| fp16 accumulate | 1.67× on a GEMM | **refused** — numerically unsafe, [precision](precision.md) §3 |
| **`compile` + FlexAttention** | **1.49× pilot · 1.36× main** on the step | **the adopted stack**, both tiers |
| — `torch.compile` alone | 1.20× pilot · **1.151×** main | G-4 answered; also **−1.66 GB** peak VRAM |
| — FlexAttention `BlockMask` alone | 1.25× on the step | on the **cross-attention** mask ([attention](attention.md)) |
| `max-autotune` over `default` | 1.02× | **not recommended** — bitwise-resume hazard |
| `cudagraphs` over `compile` | 1.00× | nothing at this step size |
| TF32 | 1.006× | nothing; the model is bf16 |

**The gap between a GEMM speedup and a step speedup is the whole caveat — and the step-level work
has now been done.** The "roughly a third of the machine" that MFU 0.371/0.444 left unaccounted was
in large part the **cross-attention mask**, and the adopted stack takes main-tier MFU to **0.602**.
Against a ~0.72 practical ceiling that leaves ~16%, still with no per-module profile (G-3).

**That reorders the kernel work.** Writing a faster GEMM path was never the lever; the mask format
was, and it cost one Inductor flag rather than a week of CUDA. Before the next kernel idea, run
`torch.profiler` with `record_shapes=True` for ten steps and find out what the remaining 16% is.
