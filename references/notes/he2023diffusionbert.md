# he2023diffusionbert — DiffusionBERT: Improving Generative Masked Language Models with Diffusion Models

Zhengfu He, Tianxiang Sun, Kuanning Wang, Xuanjing Huang, Xipeng Qiu
Fudan University · ACL 2023 (long) · arXiv:2211.15029 · fetched 2026-08-03 · `pdf/2211.15029.pdf`

## Substantiates
- **whitepaper §6 — masking granularity as a function of what is being masked.** The second Tier G.3
  pass found exactly one source making corruption a function of the noise level
  (`li2026granularity`, held) and none making it a function of the *token*. This is that source, and
  it predates the field's current framing by three years: the **spindle schedule** gives every token
  its own `α_t` from its entropy, so the forward process masks informative tokens first and the
  reverse process recovers easy ones first.
- **whitepaper §5/§6 — the timestep input, and this is the finding P4 must not miss.** The paper runs
  the time-agnostic ablation on *two* models, one pretrained and one from scratch, and gets **opposite
  signs**. SCMD trains from scratch.

## Verified quotes
> "We explore training BERT to learn the reverse process of a discrete diffusion process with an
> absorbing state and elucidate several designs to improve it." — Abstract

> "such a schedule assumes all tokens carry the same amount of information and does not consider the
> linguistic difference among the tokens in a sequence" — §3.1

> "it violates the easy-first-generation nature of denoising language models. That is, the model
> tends to generate tokens that are most frequently appearing (and is least surprising) in the
> training corpus to achieve a higher likelihood." — §3.1

> "we mask the most informative tokens at the start of the forward process and mask the least
> informative tokens at the end of the forward process such that the learnable reverse process
> follows an easy-first generative behavior" — §3.1

> "We expect that " … "such that easy (low-information) tokens emerges earlier than hard
> (high-information) tokens during the reverse process." — §3.1

**Table 2 — LM1B, unconditional generation.** `LTE` = layer-wise time embedding, `PTE` = prefix time
embedding, `TAD` = time-agnostic decoding (no time input at all).

| model | schedule | time step | PPL ↓ | BLEU ↑ | Self-BLEU ↓ |
|---|---|---|---|---|---|
| D3PM (**from scratch**) | `(T−t+1)⁻¹` | LTE | 82.34 | 0.3897 | 0.2347 |
| D3PM (**from scratch**) | `(T−t+1)⁻¹` | **TAD** | **125.15** | 0.3390 | 0.2720 |
| D3PM (**from scratch**) | **spindle** | LTE | **77.50** | 0.4241 | 0.2288 |
| Diffusion-LM | cosine | LTE | 118.62 | 0.3553 | 0.2668 |
| BERT-Mouth | — | — | 142.89 | 0.2867 | 0.1240 |
| DiffusionBERT (**pretrained**) | `(T−t+1)⁻¹` | LTE | 92.53 | 0.3995 | 0.2118 |
| DiffusionBERT (**pretrained**) | `(T−t+1)⁻¹` | PTE | 79.95 | 0.3886 | 0.2156 |
| DiffusionBERT (**pretrained**) | `(T−t+1)⁻¹` | **TAD** | 78.76 | 0.4213 | 0.2116 |
| DiffusionBERT (**pretrained**) | **spindle** | **TAD** | **63.78** | **0.4358** | 0.2151 |

> "In terms of both likelihood and generation quality, the layer-wise time embedding (LTE) lags far
> behind the other two time step designs for DiffusionBERT while time-agnostic decoding (TAD)
> achieves the best result. By contrast, D3PM without time step embedding performs significantly
> worse. In a nutshell, simplifying time step design has positive effect on DiffusionBERT but is
> quite harmful for D3PM." — §4.3

> "[This suggests that initializing the model with a pretrained LM enables] DiffusionBERT to perform
> generation without explicitly providing time information yet achieving better generation results.
> The resemblance between BERT pre-training objective and absorbing diffusion models makes it easier
> for DiffusionBERT to generalize to noisier scenarios while a Transformer encoder trained from
> scratch needs a specific time-aware module to model the reverse process." — §4.3

> "We try our proposed spindle noise schedule on both DiffusionBERT and D3PM. The perplexity is
> improved by 18% and 19% for D3PM and DiffusionBERT, respectively." — §4.3

## Caveats
- **LM1B unconditional generation, BERT-base geometry (~110M), discrete-time D3PM-style diffusion
  with a fixed T.** SCMD is a continuous-time MDLM with `t ~ U(0.001, 0.999)`, an encoder-decoder,
  and a conditional task. "Perplexity" here is an ELBO-derived bound on unconditional text, not a
  proxy for verified pass@1.
- **The spindle schedule needs a per-token entropy estimate.** The paper takes it from unigram
  frequency in the training corpus, which is cheap; for Lean it would be `H(token)` over
  `corpus_v2`. But the schedule as constructed is *not* what SCMD's `p_tac` does — spindle keeps the
  masking i.i.d. per token and varies the *rate* by token identity, while `p_tac` masks contiguous
  tactic spans. They are orthogonal axes and the paper measures only its own.
- The 18%/19% figures are the authors' summary across their evaluation, not a difference computable
  from Table 2's PPL column alone (82.34 → 77.50 is 5.9%); quote the numbers with that attribution.
- The TAD-vs-LTE comparison is confounded with initialisation *by design* — that is its point — but
  it means the from-scratch arm is D3PM's architecture, not DiffusionBERT's, so "from scratch hurts"
  and "this architecture hurts" are not separated.

## What it settles for SCMD
1. **SCMD must keep its timestep embedding, and the library previously suggested otherwise.**
   `zheng2024timeagnostic` (held) is titled *Masked Diffusion Models are Secretly Time-Agnostic
   Masked Models* and `ou2024radd` (held) shows the time input is theoretically redundant for an
   absorbing process. Both are true of a **converged** model. This paper measures the training
   consequence and finds **125.15 vs 82.34 PPL — a 52% degradation — for the from-scratch model
   without a time input**, while the pretrained one *improves*. **SCMD trains from scratch at 47M on
   31.6M tokens: it is squarely in D3PM's condition.** §5's timestep input is load-bearing, and any
   future "the time input is provably redundant, drop it" simplification is now pre-registered as
   prohibited for the pretraining run.
2. **The easy-first phenomenon is the same one `huang2026uncode` measures as Trivial Token Bias, seen
   from the training side rather than the sampling side.** Spindle's premise is that a denoiser
   *naturally* recovers low-information tokens first, and it repairs the mismatch by making the
   forward process agree. In Lean, tactic keywords and delimiters are the low-entropy class and
   premise names the high-entropy one, so the two papers make the same prediction about SCMD's
   canvas from opposite directions. A spindle-style schedule would be the *training-side* fix to the
   bias `huang2026uncode` patches at sampling time — cheap to compute over `corpus_v2`, and
   currently unconsidered.
3. **It is a third independent instance of "granularity/schedule should not be uniform over
   positions"** (with `li2026granularity` and `levine2021pmimasking`, both held). None of the three
   supports `p_tac = 0.5` as a constant, and none contradicts tactic-granular masking as an idea —
   the unsupported part remains the constant, not the unit.
