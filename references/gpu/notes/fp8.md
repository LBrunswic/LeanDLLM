# fp8 — the 2× is real, the stabilisation recipe that makes it safe is Hopper-only, and the failure is late

**Consumer:** [optimizations](optimizations.md) O-4; §8.1's bf16 + fp32-master decision; R4's matched
arms; and R8, whose detector `[S16]` already carries. This note is why O-4 says *"after R4"*.

> **AND END-TO-END IT IS A 1.72× REGRESSION, measured 2026-08-03. The 2.013× does not transfer.**
> `arch_bench`, pilot, micro-8, e4m3 on all three GEMMs via `torch._scaled_mm`, scales fixed at 1.0,
> numerics deliberately unchecked (a ceiling, not a candidate) **[m]**:
>
> | | ms/step | vs adopted stack |
> |---|---|---|
> | compile + flex128 (adopted) | 61.95 | 1.000× |
> | **! FP8 e4m3 + compile** | **106.65** | **0.581×** |
> | ! FP8 e4m3, uncompiled | 115.51 | — |
> | ! FP8, weight re-quantised per call | 116.68 | — |
> | bf16 uncompiled control | 90.29 | — |
>
> **Three independent causes, none of which a better recipe removes.** (1) Amdahl: `nn.Linear` is
> ~60% of forward FLOPs, so even at zero conversion cost the ceiling is ~1.4×, not 2×. (2)
> Conversion traffic is O(activations) per layer per step — hoisting the weight casts and the
> column-major weight copy out of the call moved 116.7 → 115.5 ms, **1%**, so it was never the
> weights; it is casting activations to e4m3 and the transposed activation copy `wgrad` requires,
> which every real FP8 trainer also pays. (3) It **forfeits `torch.compile`**: FP8 compiled (106.7)
> is barely better than FP8 uncompiled (115.5), so a custom `autograd.Function` gives up nearly all
> of compile's 1.19× and FP8 must beat that just to break even.
>
> A competent implementation needs TransformerEngine-shaped machinery — fused cast-and-transpose
> kernels, both activation layouts resident, compile-visible ops — to claw back ground that
> [packing](packing.md) gets for free at a measured **1.866×** with no numerics risk at all. **This
> note's "after R4" recommendation is right; the reason is now stronger than stability alone.**

## The one sentence

**On this card FP8 gives a measured 2.013×, and every published method for making FP8 training stable
at scale — fine-grained tile/block scaling, and FP32 promotion to escape the tensor core's ~14-bit
internal accumulator — depends on hardware or kernels the 4090 does not have**, so adopting it means
taking the coarsest scaling recipe on the least-supported path, against a failure mode that
*by construction does not appear in a short run*.

## 1. The formats

`micikevicius2022fp8` (arXiv:2209.05433), the OCP-adopted spec:

| | bits | max magnitude | specials |
|---|---|---|---|
| **E4M3** | 1s · 4e · 3m | **±448** | NaN only — no infinities |
| **E5M2** | 1s · 5e · 2m | **±57,344** | IEEE 754 conventions: ±inf, NaN |

> "The recommended use of FP8 encodings is E4M3 for weight and activation tensors, and E5M2 for
> gradient tensors."

E4M3 buys range by *"not representing infinities and having only one mantissa bit-pattern for
NaNs"*. **Three mantissa bits** is the number to keep in mind: everything below is a consequence of
it. DeepSeek-V3 uses E4M3 throughout rather than the split.

## 2. "FP8 training" names at least three different things

`peng2023fp8lm` (FP8-LM) is explicit that the usual meaning is the weakest one:

> "Nvidia Transformer Engine (TE) … applies FP8 solely for GEMM computation and still retains master
> weights and gradients using high precision, e.g., FP16 or FP32. As a result, the end-to-end
> speed-up, memory and communication cost savings are very limited"

| level | what is FP8 | what SCMD would get |
|---|---|---|
| **L1 — GEMM only** | forward/backward matmul inputs | the 2.013× on the GEMM, diluted to the GEMM's share of the step |
| L2 — + gradients / comm | reduce-scatter payloads | nothing — single GPU, no collectives |
| L3 — + optimizer states | Adam moments | memory, not speed |

**SCMD is a single-GPU run, so L2 is worth zero and L3 buys VRAM it does not need** (12.6 GB of
25.3 at the main tier under the adopted stack). **Only L1 is on the table**, and L1 is the level
FP8-LM calls "very limited" end-to-end — consistent with this KB's own caveat that MFU 0.602 means
the GEMM is not the whole step.

FP8-LM's rule for L3, worth recording because it is counter-intuitive and cheap:

> "the gradient statistics can use lower precision, while the master weights necessitate high
> precision … the first-order gradient moment can tolerate a high quantization error and can be
> assigned with low-precision FP8, while the second-order moment requires a higher precision"

**Master weights stay FP32 in every published recipe.** §8.1 already commits to that on
`micikevicius2018mixed`'s swamping argument; FP8 does not change it.

## 3. The scaling ladder — and where the 4090 sits on it

FP8's 3 mantissa bits mean the *scale* carries the dynamic range, and granularity is the whole
stability story:

| recipe | granularity | outlier tolerance | **on sm89** |
|---|---|---|---|
| **tensorwise** (delayed or current) | one scale per tensor | worst | **✓ the only supported option** |
| **rowwise / axiswise** | per row / column of the operand | better | ✗ — CUTLASS kernel, **H100 only** |
| **tile / block** (DeepSeek-V3: 1×128 activations, 128×128 weights) | per 128-group | best | ✗ (torchao blockwise is prototype) |
| MXFP8 / NVFP4 | hardware microscaling | — | ✗ — Blackwell |

torchao does enable float8 training on consumer Ada, **but tensorwise only** — the axiswise kernel
is CUTLASS-based and not supported outside H100. So the 4090 offers **the coarsest, most
outlier-sensitive scaling**, which is precisely the thing DeepSeek-V3 replaced in order to train
stably:

> "a fine-grained quantization method that applies scaling at a more granular level to solve the
> low-precision training highly sensitive to outliers issue"

with the result that *"the relative loss error of the FP8-training model remains consistently below
0.25%"*. **That result is not transferable to a tensorwise recipe.**

## 4. The ~14-bit accumulator, and why Ada cannot apply the fix

This qualifies a claim [precision](precision.md) made. cuBLAS requires `CUBLAS_COMPUTE_32F` for
FP8 — but that is the *compute type*, not the width of the tensor core's internal accumulator:

> "after aligning 32 mantissa products by right-shifting based on the maximum exponent, the Tensor
> Core only maintains their highest 13 fraction bits for addition, and truncates bits exceeding this
> range" — accumulation precision *"limited to retaining around 14 bits"*

and the consequence:

> "GEMM operations with K=4096 can result in maximum relative errors approaching 2% due to limited
> accumulation precision"

**DeepSeek-V3's fix is to promote to CUDA cores** — copying intermediate results to FP32 registers
every `N_c` accumulation steps — and it is built on **WGMMA**, the Hopper warpgroup MMA instruction.
[kernels](kernels.md) §2 already establishes that **Ada has `mma` and `cp.async`, and neither TMA nor
`wgmma`**. So the mitigation is not merely unimplemented here; the instruction it is written against
does not exist on this card.

SCMD's reduction dimensions are `d = 512/768` and FFN `2048/3072` — below the K=4096 at which the 2%
was measured, so the error is smaller. **Smaller, and unmeasured.**

## 5. The failure is late, and that breaks the validation plan

This is the finding that changes the *procedure*, not just the risk rating.

`fishman2024scaling` trained to 2T tokens — *"a 20-fold increase over previous limits"* — and found
instabilities **invisible at shorter horizons**, traced to *"outlier amplification by the SwiGLU
activation function, which happens only over prolonged training periods"*. `lee2024fp8` restates it:

> "Fishman et al. (2024) go further, discovering that Llama 7B models trained in FP8 begin to diverge
> **after 200B tokens** of training, supporting our claim that reduced-precision methods induce
> hidden instabilities that may emerge only [later]"

and, on the naive path:

> "the naïve application of FP8 to LLM training is unstable and requires additional techniques to
> become viable"

**`[S16]`'s 20-epoch smoke run cannot clear FP8.** For every other change in the register a smoke run
is the right vehicle; for this one it is a null result by construction. That is the single most
important line in this note.

**Where SCMD's run sits against 200B tokens — and it is not comfortably below:**

| basis | tokens over 100 epochs |
|---|---|
| total streamed through the model (5,632/example × 192,836 × 100) | **108.6 B** — **0.54×** the observed onset |
| unique corpus presentations (31.6 M × 100) | 3.16 B — 0.016× |
| optimizer steps at effective batch 64 | 301,306 |

Which basis governs is **unknown**, and the gap between the two readings is 34×. On the total-token
basis SCMD reaches half the distance to a documented divergence point. That is not a safety margin.

## 6. What SCMD does and does not have

**Good news, and it is structural: SCMD's FFN is not gated.** `scmd/model/layers.py:190` is
`self.f2(F.gelu(self.f1(x)))` — a plain 4× GELU MLP, bias-free. `fishman2024scaling`'s mechanism is
*SwiGLU weight alignment* amplifying outliers, and **SCMD has no gate for it to align.** The
best-documented late-emerging FP8 instability has a mechanism this architecture lacks.

**That is a coupling worth naming, because Tier G argues the other way.** `shazeer2020glu` and
`warner2024modernbert` both push toward GeGLU/SwiGLU, and `narang2021modifications` measures a
single activation change worth 0.049 nats — more than its whole 6→24 layer depth span. **If SCMD
ever adopts a gated FFN it imports the FP8 risk with it**, and the two decisions should be taken in
the same breath rather than six months apart.

**Two SCMD-specific hazards no paper covers:**

1. **The `1/t` NELBO weight.** MDLM's continuous-time loss weights by `1/t`, unbounded as `t → 0`.
   That is a deliberate, large, *per-example* dynamic-range spread in the gradient — exactly the
   distribution a tensorwise scale handles worst, since one scalar must cover the whole tensor.
   `piskorz2026masks` already traces locality bias to this weight; nothing measures its interaction
   with FP8. `nie2026illada` runs `t ~ U[0,1]` with no floor at 8B/12T in bf16.
2. **The pointer head.** §5.3 puts copy and vocabulary logits through **one softmax** (`gu2016copying`
   is the exact form). A shared normaliser over heterogeneous logit populations is a classic outlier
   site — `stollenwerk2026oec`'s output-embedding centering exists for this — and R9 already tracks
   its collapse modes.

## 7. Mixed precision is not a solved background either

The most sobering number in this literature is not about FP8. `lee2024fp8`, on **nanoGPT in BF16**:

> "we found that the BF16 models diverged for 18 of 188 runs"

≈ **10% seed-dependent divergence**, with *"no loss divergence … for the 70 TF32 models trained"*,
and the authors suspecting 10% *"underestimates the true rate"*. Their contribution is a
**loss-landscape sharpness metric that predicts divergence** before it happens — cheaper than a
re-run and not currently instrumented anywhere in SCMD.

Two consequences that stand regardless of FP8:

- **§8.1's bf16 is not a zero-risk baseline.** It is the right choice, and it carries a divergence
  tail. `[S16]`'s R8 detector (sustained grad norm > 5× baseline) is the right instrument and is
  already pre-registered.
- **R4 is exposed to this directly.** One run per arm, and a ~10% per-run divergence probability at
  small scale, means a kill-gate verdict could be a seed. `picard2021seed` and `sellam2022multiberts`
  are already in the library for exactly this; `agarwal2021precipice` gives the interval method.
  **This is an argument about R4's design, not about FP8**, and it is the more urgent of the two.

## 8. Verdict

**Unchanged from [optimizations](optimizations.md) O-4 — after R4, not before, and never in the
pair — and now for stated reasons rather than caution:**

1. Only **L1** (GEMM-only) is available to a single-GPU run, which is the level its own authors call
   *"very limited"* end-to-end.
2. The scaling recipe that makes FP8 stable at scale is **not available on sm89** — tensorwise only.
3. The accumulator fix requires **`wgmma`**, which this card does not have.
4. The characteristic failure appears **after ~200B tokens**, and SCMD's run is **0.54×** of that on
   the token basis — so `[S16]`'s smoke run cannot clear it, and only the full 100-epoch run could.
5. Against a 2.013× GEMM that is worth perhaps 1.3× on a step at MFU 0.602.

**What would change the verdict:** a card with `wgmma` and rowwise scaling, or a torchao blockwise
path leaving prototype, or an SCMD run short enough that 200B tokens is out of reach. None is true
today.

**The cheap thing to take from this note instead:** SCMD's plain-GELU FFN is an asset it did not know
it had, and the BF16 divergence-rate finding in §7 is a live risk to R4 that costs nothing to think
about now.
