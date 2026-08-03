# li2025steplaw — Predictable Scale: Part I, Step Law – Optimal Hyperparameter Scaling Law in Large Language Model Pre-training

Houyi Li, Wenzhen Zheng, Hanshan Zhang, Zili Wang, YuanTao Fan, Shijie Xuyang, Ning Ding,
Zhenyu Ding, Qiufeng Wang, Shuigeng Zhou, Haoying Wang, Xiangyu Zhang, Daxin Jiang
(StepFun · Fudan University · Xi'an Jiaotong University · Megvii Technology)
arXiv:2503.04715 · fetched 2026-08-03 · `pdf/2503.04715.pdf`

## Substantiates
- **whitepaper §8.1, `peak LR 6e-4 / 3e-4` and `effective batch 64 examples`** — the largest fitted
  law found (3,700 models, ~1M H800 GPU-hours) that gives **closed-form optima for both LR and batch
  size** as functions of parameter count and dataset size, and therefore the one number SCMD can
  evaluate for its own configuration today.

## Verified quotes

> "we conduct an unprecedented empirical investigation- training over 3,700 LLMs from scratch across
> 100 trillion tokens, consuming nearly one million NVIDIA H800 GPU hours to establish a universal
> Scaling Law for hyperparameter optimization in LLM Pre-training, called Step Law." — Abstract

> "We empirically observe that, under fixed model size (N ) and dataset size (D), the hyperparameter
> landscape exhibits convexity with a broad optimum, substantially reducing the complexity of
> hyperparameter search." — Abstract

> "The optimal learning rate follows a power-law relationship with N and D, while the optimal batch
> size is primarily influenced by D and remains largely invariant to N ." — Abstract

Independent corroboration of `zhang2024criticalbatch`'s decoupling result, from a 3,700-run fit
rather than a controlled sweep.

> "η(N, D) = 1.79N −0.713 D0.307 (1) B(D) = 0.58D0.571" — §1, Eq. (1)

i.e. **`η = 1.79 · N^(−0.713) · D^(0.307)`** and **`B = 0.58 · D^(0.571)`**, with

> "D: Dataset size in tokens. • N : Number of non-embedding parameters in the model." — App. A.1

> "BS: Batch size (in tokens). • η(N, D): Optimal peak learning rate for a given parameter count N
> and dataset size D. • B(N, D): Optimal batch size (in tokens) for given parameter N and dataset
> size D." — App. A.1

**Evaluated for SCMD.** Non-embedding parameters: the pilot's tied embedding is 16,384 × 512 =
8.4M of 47.0M ⇒ `N ≈ 38.6M`; the main's is 32,768 × 768 = 25.2M of 144.8M ⇒ `N ≈ 119.6M`. `D` is
ambiguous for a 100-epoch run, so both readings are given — **unique** 31.6M tokens and
**processed** 3.16B:

| | N (non-emb) | η at D = 31.6M | η at D = 3.16B | SCMD spec |
|---|---|---|---|---|
| pilot-40M | 38.6M | **1.4e-3** | **5.8e-3** | 6e-4 |
| main-150M | 119.6M | **6.2e-4** | **2.6e-3** | 3e-4 |

**Every reading puts SCMD's peak LR 2×–10× low.** And the *ratio* is the good news: Step Law's
pilot/main ratio is `(38.6/119.6)^(−0.713) = 2.24`, against SCMD's chosen `6e-4 / 3e-4 = 2.0`. SCMD
guessed the scaling almost exactly right and the level almost certainly wrong.

`B = 0.58 · D^0.571` gives **11,118 tokens** at D = 31.6M and **153,932 tokens** at D = 3.16B.
SCMD's supervised signal per step is `64 examples × Ly 384 × E[mask rate] ≈ 12,288` positions —
right on the unique-data reading, 12.5× below the processed-data reading.

> "Notably, our estimated optima deviate from the global best performance found via exhaustive search
> by merely 0.094% on the test set." — Abstract

> "we observe that the loss surface demonstrates a stable region around the optimal configuration,
> evidenced by the plateau-like behavior shown in Fig. 4. This stability provides practical tolerance
> for small deviations in hyperparameter selection while maintaining near-optimal performance." — §3

The plateau is what makes a wrong-by-2× LR survivable rather than fatal — and also what makes a
coarse sweep sufficient.

> "For each of the 6 model shapes, we conduct extensive hyperparameter tuning to identify the optimal
> LR and BS. The results show a clear pattern: across all configurations, the optimal LR and BS
> consistently fall within a narrow range, despite large variations in model topology. This
> consistency supports our hypothesis that Step Law is invariant to architectural changes. In
> particular, variations in depth, attention heads, or feedforward width do not alter the scaling
> relationships among LR, BS, model size N , and dataset size D." — §3.5.1

**Architecture-invariance at fixed N** is the property that would let SCMD use the law at all,
since SCMD's shape (encoder–decoder, two stacks, cross-attention) is nothing like the dense
decoder-only models fitted. It is tested over six *decoder-only* shapes at 430M, which is a much
narrower notion of "architecture" than SCMD's.

> "We observe that compared to using a fixed final learning rate, setting it as lrmax /10 shows
> distinct optimal hyperparameter points and an overall left-skewed distribution of suboptimal
> learning rate and batch size combinations." — §3

The final-LR choice moves the *optimal peak LR*, which means SCMD cannot change its decay floor and
keep its peak.

## Caveats
- **Dense and MoE decoder-only transformers on standard web data recipes, single pass.** Every model
  is autoregressive; none is masked-diffusion, encoder–decoder, or trained with repeated data. The
  formula is an extrapolation to SCMD, not a measurement of it.
- **`D` is undefined for a 100-epoch run.** The fit was made where unique tokens = processed tokens.
  The two readings differ by 4× in the LR and 14× in the batch size for SCMD; nothing in the paper
  chooses between them, and this is the single largest source of uncertainty in the table above.
- The batch-size formula is in **tokens on which the loss is computed**. SCMD's supervised positions
  per step are a *random variable* (masked positions only, mask rate `~U(0,1)`), so 12,288 is a mean,
  not a batch size in the paper's sense.
- The `1/t`-weighted NELBO has a different gradient magnitude from plain cross-entropy — the loss
  weight is unbounded as `t → 0.001` — so the LR that the law predicts for a cross-entropy objective
  is not directly the LR SCMD should use. This alone could account for a factor of several.
- Reported architecture-invariance is over six shapes at one size (430M). Depth/width transfer is
  exactly where `wortsman2023proxies` §3.2.3 finds LR sensitivity differs.
