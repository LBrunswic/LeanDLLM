# precision — the 165 TFLOPS ceiling is a market segmentation, and FP8 is a measured 2× past it

**Consumer:** §8.1's bf16 + fp32-master-weights choice; MFU's denominator everywhere; and the
largest single unclaimed speedup on this card — larger than `torch.compile`'s 1.22×.

## The one sentence

**The 164.7 TFLOPS this card gives a bf16 training GEMM is exactly half its dense tensor rate, and
the half is deliberate — GeForce runs FP32-accumulate tensor ops at half speed** — so the ceiling
SCMD trains against is a product decision, and the two ways past it are fp16 accumulate (**1.67×
measured**, numerically unsafe) and FP8 (**2.01× measured**, and it keeps FP32 accumulate).

## 1. The ladder, measured on node1

`B-gemm-peaks` and `F-*`, dense 8192² GEMM, bf16 denominators re-taken alongside each row **[m]**:

| mode | TFLOPS | vs bf16/fp32-accum | vendor dense |
|---|---|---|---|
| **FP8 e4m3**, `torch._scaled_mm`, fp32 accum | **329.09** | **2.013×** | 660.6 |
| fp16, **fp16 accumulate** | **273.65** | 1.667× | 330.3 |
| **bf16, fp32 accumulate** ← *what SCMD runs* | **164.73** | 1.000× | 165.15 |
| fp16, fp32 accumulate | 161.81 | 0.982× | 165.15 |
| TF32 | 86.25 | 0.523× | 82.6 |
| fp32, tensor cores off | 50.02 | 0.304× | 82.6 (vector) |

**The bf16 row is 99.7% of vendor spec** (164.73 against 165.15). Nothing is being left on the table
by the framework, the driver or the geometry — that row *is* the card, and the reason it is 165 and
not 330 is S-5:

> "fp32 accumulate is half-rate on geforce"

So every "the 4090 does 330 TFLOPS of BF16" claim is true only with **fp16 accumulate**, which no
sane training run uses, and every "660 TFLOPS of FP8" claim is the same halving one dtype down.
1321.2 is neither — it is FP8 *with structural sparsity* (S-1's footnote 1).

## 2. FP8 is a real 2×, and it is the one that survives contact with training

`F-fp8-scaled-mm` **[m]**: **329.09 TFLOPS** at `use_fast_accum=False`, against bf16's 163.48 taken
in the same probe — **2.013×**.

Three things make this more interesting than the fp16-accumulate row:

- **It keeps FP32 accumulate — with a caveat added 2026-08-03.** NVIDIA's constraint is *"The compute
  type must be CUBLAS_COMPUTE_32F"* (S-5), so FP8 is *already* paying the half-rate — 329.09 is
  almost exactly half of 660.6 — and still comes out 2× ahead. **But `CUBLAS_COMPUTE_32F` is the
  compute type, not the tensor core's internal accumulator width.** DeepSeek-V3 measured that FP8
  MMA *"only maintains their highest 13 fraction bits"*, i.e. accumulation *"limited to retaining
  around 14 bits"*, with K=4096 GEMMs reaching *"maximum relative errors approaching 2%"* (S-15).
  The sentence "the accumulator is as wide as bf16's" was **wrong**; only the final accumulation is.
  Their mitigation is WGMMA-based and Ada has no `wgmma`. See [fp8](fp8.md) §4.
- **`use_fast_accum=True` is SLOWER here** — 295.90 against 329.09, a 10% *loss*. That is the
  opposite of its name's promise and of its behaviour on Hopper. Do not switch it on by reflex.
- **The literature disagrees with itself and the card settles it.** One source reports Ada FP8 as
  *"up to 1.45 times speedup compared to FP16"*, another reports it as *"comparable to BF16 or
  slightly faster"* with VRAM as the only real win. On node1, at 8192², it is **2.013×**.

**None of that makes FP8 free.** What is measured is a *GEMM*, not a step:

- SCMD's step is **MFU 0.371** — roughly a third of the machine is not GEMM at all
  ([OPEN.md](../OPEN.md) G-3), so a 2× on the GEMM half is at most ~1.35× on the step, and probably
  less.
- FP8 training needs per-tensor scaling and amax history, which is real machinery and real risk.
  Nothing here measures convergence, and C2's 100-epoch repetition regime is not where anyone should
  first discover an FP8 numerics problem.
- SCMD is **data-constrained, not compute-constrained** in the sense that matters: R4 is a
  *quality* gate on verified pass@1. Buying 1.3× of wall clock is worth having and is worth nothing
  if it moves pass@1.

**The honest recommendation: do not put FP8 in the R4 pair.** The matched-arm comparison must not
carry an unmeasured numerics change on one side, and 6.19 days is affordable. Revisit it after R4,
where 2× on the GEMM is worth a week of somebody's time.

## 3. fp16 accumulate: 1.67× and do not take it

`F-fp16-accumulate` **[m]**: `torch.backends.cuda.matmul.allow_fp16_accumulation` moves fp16 from
**164.13 → 273.65 TFLOPS**, a **1.667×**.

It is the wrong 1.67×. Accumulating a `k = 4096` dot product in fp16 is precisely the summation
whose dynamic range fp32 masters exist to protect; §8.1 already commits to fp32 master weights on
`micikevicius2018mixed`'s swamping argument, and `zamirai2021bfloat16` puts the entire 16-bit penalty
in the weight update, worsening as the LR decays. Turning on fp16 accumulate re-introduces that
error in the *forward and backward* GEMMs as well, in a run whose last epochs are the ones that
matter.

Recorded because it explains the 330-vs-165 discrepancy in every spec sheet — not as a candidate.

## 4. TF32 is a downgrade, and the fp32 row is not a peak

TF32 measures **86.25**, essentially the vendor FP32 figure of 82.6 and **0.523×** of bf16. For a
model already in bf16 there is nothing here: `arch_bench`'s `tf32_high` variant moves the pilot step
345.88 → 343.95 ms, **0.56%**, which is the optimiser and nothing else.

The 50.02 fp32 row is a plain non-tensor `matmul`, not the card's 82.6 vector peak — a square
`a @ b` in fp32 with tensor cores off does not saturate the FP32 pipes. Do not read it as "the
4090's fp32 is 50 TFLOPS"; read it as "an fp32 matmul gets 50".

## 5. What to quote

**Use 164.7 as the MFU denominator** for anything bf16 — it is the measured, vendor-matching,
training-relevant rate, and it is what §2.1's 161.4 and `arch_bench`'s 164.07/164.16 are all draws
of. Never quote 330 or 660 or 1321 for SCMD without naming the accumulate mode and the sparsity
assumption; all three describe modes this project does not run.
