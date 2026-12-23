# hu2024minicpm — MiniCPM: Unveiling the Potential of Small Language Models with Scalable Training Strategies

Shengding Hu, Yuge Tu, Xu Han, Chaoqun He, Ganqu Cui, Xiang Long, Zhi Zheng, Yewei Fang,
Yuxiang Huang, Weilin Zhao, Xinrong Zhang, Zheng Leng Thai, Kaihuo Zhang, Chongyi Wang,
Yuan Yao, Chenyang Zhao, Jie Zhou, Jie Cai, Zhongwu Zhai, Ning Ding, Chao Jia, Guoyang Zeng,
Dahai Li, Zhiyuan Liu, Maosong Sun (Tsinghua University · Modelbest Inc.)
COLM 2024 · arXiv:2404.06395 · fetched 2026-08-03 · `pdf/2404.06395.pdf`

## Substantiates
- **whitepaper §8.1, LR schedule row** — the origin of Warmup-Stable-Decay; the *decay-phase* result
  and the "10% steps are enough" number.
- **§8.1, effective batch 64 examples** — the only fitted batch-size law found that is calibrated at
  0.009B–0.17B, i.e. *below* SCMD's 47M pilot rather than above it.
- **§8.1, peak LR 6e-4 / 3e-4** — its μP-based LR-invariance check across 0.04B→2.1B.

## Verified quotes

> "the WSD LRS contains three stages: the warmup stage (whose end step is denoted by W), the stable
> training stage (whose end step is denoted by T), and the remaining decay stage." — §4.2

> "in the decay stage, as the learning rate begins to decrease, the loss experiences a significant
> rapid decline and quickly decreases to be equal to or lower than the Cosine LRS at step T = S." —
> §4.3

**The gain lands in the decay phase, and it lands late.** For a run that will be evaluated by a slow,
external oracle (SCMD's Lean verifier), this means intermediate pass@1 measurements taken during the
stable phase systematically understate the model.

> "among all three stable training checkpoints in 40N, 60N, and 80N training data, having a decay of
> 10% of the total tokens is sufficient to achieve the best results, while a decay of 2.5% of total
> tokens falls short." — §4.3, "10% Steps are Enough"

10% and 2.5% bracket SCMD's decision. At ~301k optimizer steps (192,836 examples ÷ 64 = 3,013
steps/epoch × 100 epochs), 10% ≈ **30k steps**, 2.5% ≈ 7.5k. Compare `hagele2024cooldown`'s
10–20% plateau with 5% near-parity — the two papers bracket **5–20%**, and 2.5% is measured to be
too short in this one.

> "the model checkpoints experience significant updates preceding the learning rate's decay, yet the
> loss exhibits minimal reduction. Conversely, during the decay stage, despite less pronounced weight
> alterations, there is an accelerated decrease in loss." — §4.4

> "obtain the following relationship between batch size bs and C4 Loss L: bs = 1.21 L6.24" — §3.2

(`pdftotext` reflows the fraction and strips the `×10⁹` onto the preceding line: the equation is
**`bs = 1.21×10⁹ / L^6.24`**, tokens per batch as
a function of the target C4 loss.) Fitted on **0.009B, 0.03B and 0.17B** models — the only
batch-size law found whose calibration range *contains* SCMD's 47M pilot. Read as a shape rather
than a value: optimal batch grows steeply as loss falls, so a batch chosen at initialisation is
undersized by the end.

> "although the model size has increased by ten times, the optimal base learning rate 2 does not
> show a noticeable shift and remains around 0.01. We further conduct a simple validation on a scale
> of 2.1B and confirm that a learning rate of 0.01 indeed achieves the lowest loss." — §3.3

This is a **μP base LR** (they use Tensor Programs), not a raw LR — under μP the LR that transfers
is the base LR, with per-tensor multipliers applied. It is the empirical support for SCMD's
pilot→main HP-transfer plan, but only if SCMD actually parameterises in μP. SCMD currently plans
**6e-4 at 47M and 3e-4 at 145M** — i.e. it assumes LR *halves* with a 3× width increase, which is
standard-parameterisation practice and is exactly what μP claims to remove.

> "Despite the last point of the 0.036B series being trained with many more tokens than Chinchilla
> Optimal (Hoffmann et al., 2022), it still has space for performance improvement." — §4.3

> "a 0.036B model can match the performance of a 0.17B model with an acceptable increase (∼ 4 times)
> in training compute" — §4.3

Relevant to R4's matched-baseline design: at ≤0.2B, extreme over-training of the *smaller* model is
a real substitute for scale, so a pilot-vs-main comparison confounds size with token budget unless
both are trained to the same over-training ratio.

## Caveats
- Decoder-only autoregressive, **single-pass over unique web text (C4 / open corpora)**. The
  "10% decay" number was fitted where every token is new; SCMD repeats 31.6M tokens ~100×, so the
  stable phase is re-traversing the same data and the decay phase's "descend into a nearby basin"
  story may interact with memorisation in a way nothing here measures.
- `bs = 1.21×10⁹ / L^6.24` is in **tokens** and keyed to **C4 cross-entropy**. SCMD's objective is a
  `1/t`-weighted NELBO over a joint vocab+pointer space whose absolute value is not on the same
  scale; the formula cannot be evaluated for SCMD without first establishing a loss correspondence.
  Use its exponent (batch should grow during training), not its constant.
- The LR-invariance claim is *conditional on μP*. SCMD's spec is standard parameterisation with two
  hand-set LRs; this paper's number does not license carrying 6e-4 from 47M to 145M.
- 2.4B MiniCPM used a two-stage data recipe (high-quality data injected in the decay phase). SCMD
  has one corpus; the decay-phase gain reported here is partly a data-mixture effect at the 2.4B
  scale, and only the 0.036B/0.17B ablations isolate the schedule.

## Added 2026-12-23 (tokens-per-parameter pass)

For `doc/tokens-per-parameter-literature-2026-12.md`: MiniCPM's WSD-based data-model scaling fit is
the published case that the compute-optimal ratio is **~10× Chinchilla's** in a modern recipe.

> "from which we derive the much higher compute optimal data-model ratio than Chinchilla Optimal." — Abstract

> "We measure the scaling law along the data and model axes by training SLMs of 6 sizes ranging from
> 0.04B to 2B, each with 6 decayed models starting from the checkpoint of 10N to 60N data during the
> stable training stage." — §4.5 (Measuring the Scaling Law with WSD LRS)

> "Specifically, the data size should be 192 times larger than the model size on average, as opposed
> to 20 times in Hoffmann et al. (2022)." — §4.5

> "on average, we have α = 0.29, β = 0.23, K2 = 0.01, η = −0.10." — §4.5

> "Stable Training Stage. We utilize around 1T data" — §6.2

Fit form (Eq. 2, transcribed, formula not quote-checked): `L(N,D) = C_N N^−α + C_D D^−β + L0`, with
`N_opt/D_opt = K² (C/6)^η` (Eq. 3). Table 2 (transcribed) lists 1.1T total training tokens for both
MiniCPM-1.2B and -2.4B (non-embedding counts), i.e. **~920 and ~460 tokens per non-embedding
parameter [d]** — the shipped models are themselves trained well past the fitted 192.

Caveats specific to this number: the fitted grid tops out at **60N tokens** per model, so 192 is an
extrapolation beyond the largest data point measured; the losses are bytes-normalised held-out
losses (not C4 cross-entropy), N is non-embedding, and `η = −0.10` means the ratio itself drifts
with compute — 192 is "on average" over the fitted range, not a constant.
