# ni2025quokka — Training Optimal Large Diffusion Language Models (Quokka)

Jinjie Ni, Qian Liu, Chao Du, Longxu Dou, Hang Yan, Zili Wang, Tianyu Pang, Michael Qizhe Shieh
(NUS · Sea AI Lab · StepFun) · arXiv:2510.03280 · fetched 2026-08-03 · `pdf/2510.03280.pdf`

## Substantiates
- **whitepaper §2.3 / §8.1 — the 100-epoch decision and the 47M/145M sizing.** This is the only
  scaling law fitted *on diffusion LMs* in both the compute-constrained and the data-constrained
  regime, and its grid **contains SCMD's operating point** rather than extrapolating to it.
- **C2** — it replaces `muennighoff2023scaling`'s AR-fitted `R_D*` with a DLM-fitted epoch law.

## Verified quotes

> "With fixed FLOPs 𝐶, the optimal parameters 𝑁opt ∝ 𝐶 0.5 and data size 𝐷opt ∝ 𝐶 0.5, scaling at the
> same pace; DLMs are 2–5× more data-hungry than autoregressive (AR) models at the same 𝐶 — favor
> smaller models and larger corpora" — Takeaways

> "Validation loss is U-shaped in epochs 𝑒; the onset of overfitting scales roughly as 𝑒opt ∝ 𝑈
> 𝐷0.39 / 𝑁 0.55, where 𝑁 is the model size and 𝑈 𝐷 is the unique data size; e.g., a 10B model on 1T
> unique tokens tolerates ∼1,100 epochs before degradation." — Takeaways

> "Empirically, Quokka exhibits a 2.2–6.7× larger 𝑘 𝐷 than Chinchilla, implying substantially more
> [data]" — §3.3

> "DLMs also exhibit a higher irreducible loss than AR models (2.41 vs. 1.69)." — §3.3

Table 1's fitted exponents: Quokka approach 1 `a = 0.51, b = 0.49`; approach 2 `a = 0.50, b = 0.50`,
`E = 2.41`. Compare Chinchilla approach 3 `E = 1.69`. Approach-2 fit (Eq. 13):
`L(N,D) ≈ 2.413 + 798.6/N^0.379 + 4604.9/D^0.378`.

**The data-constrained fit is Eq. (15)**, over 23,145 runs, with peak-overfitting epoch
`e_p = 254.35 · U_D^0.39 / N^0.55`. **Table 4 — the one SCMD should read** — gives the joint optimum
of parameters and epochs for a *fixed unique-data budget*:

| unique tokens | parameters | epochs | FLOPs |
|---|---|---|---|
| 10 M | 41 M | 247 | 6.07e+17 |
| 100 M | 95 M | 356 | 2.04e+19 |
| 1 B | 222 M | 569 | 7.59e+20 |

**Arithmetic against SCMD.** `corpus_v2` is ~31.6M unique tokens. Log-interpolating Table 4 between
the 10M and 100M rows (`log10(31.6/10) = 0.5`): `N_opt ≈ 41 · (95/41)^0.5 = 62 M` parameters and
`e_opt ≈ 247 · (356/247)^0.5 ≈ 297` epochs. **SCMD's 47M pilot is within ~25% of the fitted optimal
size; its 100 epochs is ~3× *below* the fitted optimum.** Under this law SCMD's plan is
conservative — the risk at 100 epochs is under-training, not overfitting. Note the authors' own
correction direction:

> "The fitted contours tend to overshoot epochs and underestimate model size." — §4.2, *Caveats* (2)

which pushes the true optimum toward *fewer* epochs and a *larger* model than the table says — i.e.
toward SCMD's actual configuration, but from the other side.

The remaining takeaways bear directly on P4/P5 choices:

> "Absorbing-mask transitions consistently outperform uniform ones on pretrain loss and downstream
> metrics" — §5.1

> "A linear 𝛼𝑡 schedule is strongest in most cases and most stable; poly2 performs better on some
> benchmarks" — §5.2

> "MaskGIT loss (no importance sampling) converges faster initially, but the principled diffusion
> ELBO attains better final performance" — §5.3

> "Batch-size and learning-rate laws from AR models can be carried over for DLM training" — §5.4

> "Little benefit at one epoch, but useful in long multi-epoch runs and for controlling parameter
> norms (stability in bf16); keep WD when repeating data heavily" — §5.5, on weight decay

Four of these confirm SCMD's spec as written (absorbing mask, linear `α_t`, ELBO not MaskGIT,
`wd = 0.1` retained under 100× repetition). The batch/LR transfer result is the licence SCMD
implicitly used when it took AR warmup and cosine settings.

## Caveats
- **SCMD's token accounting is not Quokka's.** `corpus_v2` is 192,836 examples × ~164 proof tokens =
  31.6M *loss-bearing* tokens, but each example costs a forward pass over a **5,248-position
  encoder**. Quokka's `U_D` is tokens that are simultaneously compute and loss. SCMD's
  FLOPs-per-loss-token is roughly 30× a plain DLM's, so the Table 4 FLOPs column understates SCMD's
  cost by that factor even where the parameter/epoch cell transfers. The *epoch* recommendation
  depends on `U_D` and `N` only and is unaffected; the *FLOPs* column is not usable.
- Validation loss, not downstream accuracy, is the fitted objective, and the paper says so:
  "Validation loss values depend heavily on the choice of validation set and tokenizer, making
  absolute values less meaningful." SCMD's gate is verified pass@1 — see `feng2025theoreticalmdm`
  for why that dissociation is not merely a technicality.
- Decoder-only, unconditional/prefix DLMs on web text. No encoder–decoder, no cross-attention, no
  pointer head, no clean conditioning. The permutation-invariant encoder is a large architectural
  difference from the models the law was fitted on.
- The paper self-describes as "an initial draft that will be further improved" and is not
  peer-reviewed. The epoch law has ten free coefficients and the authors decline to claim
  universality: "We do not have a strict theoretical justification for our formulation, and thus
  cannot claim it holds universally."
- Corpus quality: Quokka's `U_D` is web text. mathlib proofs are far more repetitive and structured
  than web text, which plausibly moves the overfitting onset in *either* direction and is not
  measured by anyone.

## Added 2026-12-23 (tokens-per-parameter pass)

> "given a fixed unique data budget and unbounded compute, what is the optimal allocation of model
> size and training epochs?" — §4.2

Table 4 in full, transcribed (unique tokens → parameters, epochs): 10M → 41M, 247; 100M → 95M, 356;
1B → 222M, 569; 10B → 518M, 910; 100B → 1.6B, 1151; 1T → 3.7B, 1842; 10T → 8.7B, 2947; 100T → 20.2B,
4715; 1000T → 47.1B, 7543. **Between 10M and 10B the parameter column is a single power law to
within 1%: `N_opt ≈ 41M·(U/10M)^0.367` [d]** (log10(518/41)/3 = 0.367; it reproduces 95M, 222M and
518M). Tokens per parameter therefore *rise* with U — 0.24 at 10M, 4.5 at 1B [d] — because the
optimum spends compute on epochs. The paper does not say whether `N` counts embedding parameters.
