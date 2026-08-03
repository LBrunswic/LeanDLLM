# stollenwerk2026oec — Output Embedding Centering for Stable LLM Pretraining

Felix Stollenwerk, Anna Lokrantz, Niclas Hertzberg (AI Sweden)
Preprint · arXiv:2601.02031 · fetched 2026-08-03 · `pdf/2601.02031.pdf`

## Substantiates
- **R9 (pointer/vocab logit competition)** — the most directly on-target paper found for SCMD's
  output head. It is a **350-run controlled study of output-logit calibration at 16M–221M
  parameters, run with and without weight tying**, comparing the four mechanisms SCMD could adopt:
  baseline, logit soft-capping, z-loss, and output-embedding centering.
- **whitepaper §5.3 / §8.1** — SCMD currently uses *none* of these; this paper prices each one.
- **§5.3 embedding tying** — it is one of the very few papers that runs the *same* grid twice, tied
  and untied, so the interaction can actually be read off.

## Verified quotes

> "Our 5 model sizes, N ∈ {16M, 29M, 57M, 109M, 221M}" — §4

> "The experiments are conducted with and without weight tying" — §4

> "For each of the 7 x 5 x 2 = 70 combinations of learning rate, model size and weight tying ... we
> train five different models: A baseline model with the standard language modeling head, and models
> using soft-capping, z-loss, µ-loss as well as µ-centering." — §4

**16M–221M brackets SCMD's 47M and 145M exactly.** 350 runs, 7 learning rates
`η ∈ {3e-4, 1e-3, 3e-3, 1e-2, 3e-2, 1e-1, 3e-1}` — SCMD's peak LR of 6e-4 (pilot) / 3e-4 (main) sits
at or just above the *bottom* of that sweep, which is the regime where none of these interventions
is load-bearing for stability.

> "The above methods all have in common that they address the symptoms rather than the cause of
> output logit divergence." — §1

> "Our results indicate that the optimal value for z-loss is λ = 10−1 , which is significantly
> larger than the previously assumed optimal value of 10−4 . Importantly, however, even for the
> optimal λ, z-loss is outperformed by both µ-loss and µ-centering." — §5

**This is the headline for SCMD.** The z-loss coefficient everyone copies — `1e-4`, from PaLM and
propagated through `wortsman2023proxies` and `zhang2025redllm` — is **three orders of magnitude
below this paper's optimum** at 16M–221M. If SCMD adds z-loss to control the joint
`[vocab ; pointer]` softmax, `1e-4` is a *default*, not a tuned value, and the sweep
`λ ∈ {1e-7, 1e-4, 1e-1, 1e2}` is cheap at pilot scale.

> "both variants outperform z-loss in terms of training stability, while being on par with logit
> soft-capping. This holds true both in the presence and the absence of weight tying." — abstract

> "For µ-loss, hyperparameter tuning is notably straightforward: the regularization coefficient only
> needs to be sufficiently large to enforce the centering effect." — §5

µ-centering/µ-loss is **hyperparameter-insensitive for λ ≥ 1e-4** while z-loss "requires more
careful tuning" and diverges at λ = 1e2. For a project with one GPU and no budget for an
output-head sweep, the insensitive method is worth more than the marginally better one.

**The loss cost is nil.** Their Table 2 (untied) reports final loss identical to three decimals
across all five variants — 3.20/3.20/3.20/3.20/3.20 at 109M and 3.05/3.04/3.05/3.05/3.05 at 221M;
the tied grid (Table 6) is the same at 3.16/3.15/3.15/3.16/3.16 and 3.00/3.00/3.00/3.00/3.01.
**These are stability interventions, not quality interventions** — they buy learning-rate headroom,
and nothing else.

## What this note adds beyond the paper — the R9 init arithmetic

The paper does not treat a *heterogeneous* softmax, so the following is **derived here, not
measured, and should be checked empirically at P4.**

SCMD's vocab logits come from a tied embedding `E ~ N(0, σ_e²)` with `σ_e = 0.02`, so for a
final-LN'd hidden state with unit per-entry RMS the vocab logit has
`std ≈ σ_e · √d`. The pointer logits come from a *bilinear* form `h_dec^T W h_slot` with `W ∈ R^{d×d}`;
if `W ~ N(0, σ_w²)` then `Var = d² σ_w²`, so the pointer logit has `std ≈ σ_w · d`.

Matching the two requires `σ_w = σ_e / √d`. A default Xavier/`1/√d` init gives `σ_w = 1/√d`, i.e.

  `ratio = (1/√d) / (σ_e/√d) = 1/σ_e = 50`, **independent of `d`**.

**A bilinear pointer scorer initialised with the standard `1/√d` rule produces logits ≈ 50× larger
than a tied-embedding vocab head at `N(0, 0.02)`** — the pointer branch wins the joint softmax at
step 0 by construction, at every width. The fix is a one-line init change (`σ_w = 0.02/√d`, i.e.
8.84e-4 at `d = 512`, 7.22e-4 at `d = 768`), and it is far cheaper than any auxiliary loss. `1/σ_e`
being scale-free means the same defect would be invisible in a width sweep.

## Caveats
- **Decoder-only causal LM on FineWeb, GPT-2 tokenizer, V = 50,304, single-epoch, 13.1B tokens.**
  SCMD is an encoder-decoder masked-diffusion model, V = 16,384/32,768, 31.6M tokens × 100 epochs.
- **Uses SwiGLU and non-truncated Xavier init**, so its baseline is not SCMD's (GELU + N(0,0.02)).
- **The instability being studied is driven by high learning rate** (up to 3e-1). SCMD's 3e-4–6e-4
  is at the bottom of the sweep; on this evidence SCMD does *not* need any of these methods for
  stability. The reason to care is R9's **heterogeneous** logits, which this paper does not study —
  it is one softmax over one homogeneous head.
- The µ-loss/µ-centering derivation assumes the logits are produced by a **single** embedding
  matrix (Lemma 1: "The mean logit is proportional to the mean embedding"). SCMD's pointer branch
  does not have output embeddings, so µ-centering as written applies only to the vocab half — a real
  gap, and arguably the reason SCMD should reach for per-branch logit normalisation instead.
- Preprint, under review; not yet independently replicated.
