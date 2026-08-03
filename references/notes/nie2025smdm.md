# nie2025smdm — Scaling up Masked Diffusion Models on Text

Shen Nie, Fengqi Zhu, Chao Du, Tianyu Pang, Qian Liu, Guangtao Zeng, Min Lin, Chongxuan Li
(Renmin University · Sea AI Lab · SUTD) · ICLR 2025 · arXiv:2410.18514 · fetched 2026-08-03 ·
`pdf/2410.18514.pdf`

## Substantiates
- **R4 — the definition of "matched".** This is the paper that measures the MDM/AR compute
  multiplier: **16×** at equal validation loss, with a *compute-optimal MDM about half the size* of
  the compute-optimal AR. SCMD's "matched = same parameter count, one flag different" is therefore
  a match on the one axis that is guaranteed not to be optimal for both arms.
- **§2.3 / §5.4** — it is the IsoFLOP study that SCMD's own sizing table has no diffusion analogue
  for.
- **§6 conditioning / §8.1 sampling** — unsupervised classifier-free guidance for masked diffusion
  that costs **no extra training**, and the exact reason SCMD's never-noised conditioning forecloses
  it. (Merged 2026-08-03 from a duplicate note two lanes produced independently for this same
  arXiv ID; the key kept is the publication-year one, per `ye2025beyond`'s precedent.)

## Verified quotes

> "This paper establishes the first scaling law for MDMs, demonstrating a scaling rate comparable to
> autoregressive models (ARMs) and a relatively small compute gap." — Abstract

> "the validation loss of MDMs decreases according to a power law as the compute budget increases,
> following a rate similar to that of ARMs. However, MDMs still require approximately 16 times more
> computational resources than ARMs to achieve comparable validation losses." — §3

> "The optimal size of MDMs is approximately half that of ARMs across different computations,
> reflecting a similar scaling behavior on utilizing the parameter capacity." — §3

**Read literally against SCMD's spec.** The pilot pair is 47.0M diffusion vs a "matched" 47.0M AR.
This paper says the compute-optimal MDM at a given budget is ~half the compute-optimal AR — so a
parameter-matched pair puts the *AR* arm nearer its own optimum than the diffusion arm is to its.
The direction of that bias is against SCMD's hypothesis, which is the safe direction for a kill
gate, but it is not "matched" and the report should say which match it is.

> "for reference, Gulrajani & Hashimoto (2024) reported that continuous diffusion models (CDMs)
> require 64 times more computational resources than ARMs." — §3

> "Despite the constant gap in computational resources (i.e., MDMs require 16 times more resources
> than ARMs), there is still potential to narrow this gap since optimizations for MDMs in model,
> data, and system remain unexplored." — §3

> "In text generation, MDMs with 16 times more pre-training time offer a flexible trade-off against
> ARMs with the accelerated sampling technique KV-Cache: MDMs match ARMs in performance while being
> 1.4 times faster during sampling." — Abstract

> "In language understanding, the 1.1B MDM outperforms the 1.1B TinyLlama model trained on the same
> data across four of eight zero-shot benchmarks." — Abstract

Four of eight is the honest form of "outperforms", and it is worth noting because it is the closest
thing to a *matched* from-scratch MDM-vs-AR headline in the literature.

**The AR/MDM architectural match this paper used** is the one SCMD should copy:

> "the encoder's self-attention does not use a causal mask. All other architectural settings (e.g.,
> depth, hidden size, and number of heads) remain consistent in both models." — §3

> "For simplicity and fairness, we employ the Llama-2 tokenizer (Touvron et al., 2023b) for both ARMs
> and MDMs." — §3

**The 16× is what makes SCMD's bet coherent, not what refutes it.** SCMD is data-bound, not
compute-bound: 31.6M unique tokens and 2.4 days of a 4090. Paying 16× compute for the same loss is
affordable exactly when compute is the cheap resource. The finding to carry is that **the price is
16× and it is a constant, not a vanishing term** — so the diffusion arm must win on something other
than loss-per-FLOP, and R4 is the test of whether it does.

## Unsupervised classifier-free guidance — the second half of this paper

> "we propose a simple yet effective unsupervised classifier-free guidance that effectively exploits
> large-scale unpaired data, boosting performance for conditional inference" — abstract

Standard CFG (eq. 6) is `p̃_θ(x₀|c, x_t) ∝ p_θ(x₀|c, x_t)^{1+w} / p_θ(x₀|x_t)^w`. The unsupervised
version (eq. 7) replaces the unconditional model's input with an **all-mask condition**:

> "we extend CFG to an unsupervised setting by introducing a new formulation" — §4, eq. (7):
> `p̃_θ(x₀|c, x_t) ∝ p_θ(x₀|c, x_t)^{1+w} / p_θ(x₀|m, x_t)^w`

> "where m is a mask sequence of the same length as c. Compared to Eq. (6), the dummy variable m
> translates the unconditional distribution to a conditional format without adding new information." — §4

> "The core insight is that an MDM already characterizes both distributions employed in Eq. (7) during
> unsupervised pretraining." — §4

**Table 1 — zero-shot accuracy, unsupervised CFG with no paired data and no extra training:**

| | ARC-e | BoolQ | Hellaswag | Obqa | PIQA | RACE | SIQA | LAMBADA |
|---|---|---|---|---|---|---|---|---|
| MDM w/o CFG | 37.42 | 61.50 | 33.46 | 27.00 | 60.34 | 29.28 | 36.95 | 36.00 |
| MDM w/ CFG | 39.02 | 62.17 | 34.10 | **34.20** | 60.39 | 30.81 | 37.41 | **40.99** |

Gains are 0.05–7.2 points; the two large ones (Obqa +7.20, LAMBADA +4.99) are the tasks where the
answer is most tightly determined by the condition — the shape SCMD's TARGET+BASE conditioning has.

> "We report the results with the optimal scale searched in {0.4, 0.6, 0.8, 1} for both CFG approaches." — Table 3

> "our unsupervised CFG outperforms the standard CFG, demonstrating its superior ability to leverage
> large-scale unpaired data considering the paired data for fine-tuning are often of a small scale" — §5.2

> "we also demonstrate that unsupervised CFG outperforms sampling without CFG with half the sampling
> steps (i.e., equal sampling computation)" — §5.2

**That last sentence is the load-bearing one for SCMD's budget.** CFG doubles per-step cost (two
forward passes); the paper shows it still wins at *matched* total compute by halving the steps.

## Caveats
- **Unsupervised CFG requires the model to have seen a masked/absent condition during training.**
  SCMD's §6 says TARGET and BASE are *never corrupted*. A model trained that way has zero density on
  `p_θ(x₀ | all-mask BASE, x_t)`; feeding it an all-mask BASE at inference is out-of-distribution and
  the guidance denominator is meaningless. **To get unsupervised CFG, SCMD must add condition dropout
  (or occasional BASE masking) at training time — a P4/P5 decision, not a P7 one.** This is the
  single most concrete cost of the clean-conditioning choice.
- The guidance scale is searched per benchmark over `{0.4, 0.6, 0.8, 1}`; SCMD would have to fix `w`
  on a validation split before R4.
- CFG sharpens the conditional distribution, which typically *reduces* diversity — the wrong
  direction for pass@k with k > 1. Compare `olausson2026twotemperatures`.
- Decoder-only (encoder-only-style bidirectional) MDMs on SlimPajama, 627B tokens, **single epoch**,
  context 2048, compute `6e18`–`1e20` FLOPs. SCMD is at ~`9e17` FLOPs on **31.6M repeated tokens** —
  below the bottom of the IsoFLOP range, and in the opposite data regime.
- The 16× is measured *in the abundant-data regime*. `ni2025superdata` and `ni2025quokka` argue the
  ordering reverses under data constraint. The two are not in contradiction — they measure different
  budgets — but the 16× must not be quoted as if it applied to SCMD's 100-epoch setting.
- Validation loss again. The downstream numbers (GSM8K, zero-shot commonsense) are multiple-choice
  or short-answer, not functional correctness.
- Architecture differs from SCMD's spec in three ways this paper found helpful and SCMD does not do:
  RMSNorm pre-LN, SwiGLU, RoPE. SCMD uses LayerNorm, GELU and learned absolute positions. (Lanes A
  and B own that comparison.)
