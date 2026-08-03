# cardei2026selfcond — Simple Self-Conditioning Adaptation for Masked Diffusion Models

Michael Cardei, Huu Binh Ta, Ferdinando Fioretto
University of Virginia · arXiv preprint 2604.26985 (v2, Jun 2026) · fetched 2026-08-03 · `pdf/2604.26985.pdf`

## Substantiates
- **whitepaper §5 / §6 — self-conditioning for a *masked* diffusion.** The second Tier G.3 pass
  closed with "no source in the library ablates self-conditioning for a masked diffusion" and pointed
  at `chen2023analogbits` (held, continuous) for the recipe. This is that ablation. It is the first
  entry in the library that measures self-conditioning inside an absorbing-mask MDM and it
  **contradicts Analog Bits' 50%-dropout recipe** in one of the two regimes.
- **§8.1 — the step-count interaction**, and **R4** — a clean instance of the generative-quality /
  likelihood dissociation that `shi2025reweighted` and `lourie2025unreliable` (both held) describe.

## Verified quotes
> "In standard MDMs, if a token remains masked after a reverse update, the model discards its
> clean-state prediction for that position. Thus, still-masked positions must be repeatedly inferred
> from the mask token alone. This design choice limits cross-step refinement." — Abstract

> "the paper shows that partial self-conditioning, including the commonly used 50% dropout strategy
> for training self-conditioned models from scratch, is suboptimal in the post-training regime"
> — Abstract

> "While prior approaches often rely on stochastic unconditional dropout (e.g., a 50/50 mixture of
> conditioned and unconditioned updates" — §1

> "From scratch, both unconditional denoising and self-conditioned refinement are initially unsolved,
> so mixing the two objectives can stabilize learning. In post-training, however, the pretrained
> backbone has already learned the unconditional masked denoising task." — §6

> "while the training phase employs a two-pass forward mechanism to internalize the refinement
> objective, the inference procedure retains an identical amount of denoiser calls to standard MDMs
> by effectively reusing clean-state predictions from the preceding denoising steps" — §4

> "This is important because, without stop-gradient, the model could reduce the loss by shaping the
> first-pass output to assist the second pass, rather than to provide a faithful clean-state
> estimate." — §4

**Table 2 — generative perplexity vs denoising steps, MDLM backbone (OWT, 262B pretraining tokens),
GPT-2-Large evaluator.** `λ` is the self-conditioning *dropout* rate; the unlabelled `SCMDM` rows use
full (always-on) self-conditioning.

| model | 1 step | 128 | 256 | 512 | 1000 |
|---|---|---|---|---|---|
| MDLM (baseline) | 4169.20 | 87.64 | 65.67 | 55.35 | 42.89 |
| MDLM param-matched | 4085.08 | 85.60 | 65.70 | 54.92 | 43.96 |
| SCMDM λ = 0.25 | 4060.36 | 68.57 | 53.38 | 43.97 | 35.49 |
| **SCMDM λ = 0.5** (Analog Bits' recipe) | 4194.39 | 71.79 | 55.84 | 45.98 | 37.04 |
| SCMDM λ = 0.75 | 4129.75 | 73.49 | 55.31 | 47.15 | 38.37 |
| **SCMDM (full, concat)** | 4059.77 | **44.59** | **34.02** | **27.96** | **23.72** |
| SCMDM (full, add) | 4572.87 | 45.47 | 35.22 | 28.15 | 24.48 |

Three readings, all load-bearing:
- **At 1 step self-conditioning buys nothing** (4169 → 4060, inside the noise of the param-matched
  control at 4085). The benefit is entirely a *cross-step* effect and scales with the step budget.
- **The relative gain is largest at the smallest multi-step budget measured**: 49.1% at 128 steps
  against 44.7% at 1000.
- **Analog Bits' 50% dropout captures under a third of the available gain** here (42.89 → 37.04
  against → 23.72). The paper's own summary: the partial→full step is more than twice the
  vanilla→partial step.

**Table 4 — and the likelihood barely moves.** Test perplexity on OWT at 262B tokens:
AR 17.54 · SEDD ≤24.10 · MDLM ≤23.73 · SCMDM-Add ≤23.11 · **SCMDM-Concat ≤23.10**. A 0.63 PPL
improvement accompanies a 45% generative-perplexity improvement. Table 3 rules out the cheap
explanations: token entropy and both autoregressiveness statistics are unchanged.

## Caveats
- **The headline regime is post-training adaptation of a converged 262B-token MDLM. SCMD is
  from-scratch on 31.6M tokens × 100 epochs, which is the *other* regime**, and the paper explicitly
  says the two optimise different problems and that the from-scratch answer is the mixed one. So the
  transferable claim for SCMD is **not** "use full self-conditioning" — it is "self-conditioning is
  worth measuring in an MDM at all, and if SCMD ever *finetunes* (the planned Lean-reward step), the
  λ = 0.5 default is wrong there."
- **Training cost is two forward passes per step**, because post-training samples timesteps
  independently and has to synthesise the previous-step estimate. `chen2023analogbits`' "less than
  25%" ceiling is a *from-scratch* figure obtained by reusing the sampler's own previous estimate;
  this paper's approximation is nearer 2× on the forward pass. Inference cost is unchanged in both.
- **No result below 128 sampling steps except the degenerate 1-step column.** SCMD samples at 32 and
  64. The interpolation is favourable (the gain grows as steps fall from 1000 to 128) but it is an
  interpolation, and `chen2023analogbits` warns in the opposite direction — that self-conditioning
  interacts with the step schedule badly enough that 400 steps was worse than 100.
- 92.4M-parameter backbones on the non-language domains, MDLM-scale (~170M) on OWT; unconditional
  generation only. **Nothing about a conditional encoder, a pointer head, or a joint softmax.**
- Preprint, not peer-reviewed.

## What it settles for SCMD
1. **The self-conditioning question posed by the second pass now has a masked-diffusion answer, and
   it is "yes, and by a lot" — 44.7–49.1% generative perplexity at multi-step budgets, from a
   denoiser-input change with no objective change and no inference cost.** That is the largest
   effect-per-line-of-code in this pass.
2. **But the whole gain is invisible to likelihood** (≤23.73 → ≤23.10 test PPL). If P4 evaluates a
   self-conditioning ablation on validation NELBO it will conclude the change does nothing. This is
   the same instrument failure `tay2022scale` documents for depth and `shi2025reweighted` for loss
   weighting — three independent instances now, which is enough to make it a standing rule: **§9's
   ablations must be read on generation metrics, and the R4 gate's choice of verified pass@1 is
   vindicated a third time.**
3. **For SCMD's from-scratch pretraining the recommended setting is still Analog Bits' λ = 0.5**, on
   this paper's own reasoning. The finding that matters at P4 is the *cost*: from scratch,
   self-conditioning is one extra input tensor and (per Analog Bits) <25% training time — but the
   32-vs-64-step ablation would have to be re-run rather than carried over, and at 32 steps SCMD sits
   4× below the lowest budget anyone has measured this at.
4. **The mechanism is worth stating in §6 because it is the missing half of an existing argument.**
   The second pass observed that in a masked diffusion "an unmasked position *is* a committed
   prediction", so self-conditioning would only add the previous step's *soft* estimate at
   still-masked positions. This paper measures exactly that quantity and shows it is worth ~45%.
   The corollary for SCMD's premise slots: a pointer decision at a still-masked position currently
   restarts from `MASK` at every one of 32–64 steps.
