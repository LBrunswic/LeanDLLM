# chen2023analogbits — Analog Bits: Generating Discrete Data using Diffusion Models with Self-Conditioning

Ting Chen, Ruixiang Zhang, Geoffrey Hinton (Google Research, Brain Team)
ICLR 2023 · arXiv:2208.04202 · fetched 2026-08-03 · `pdf/2208.04202.pdf`

## Substantiates
- **whitepaper §5/§6 — the origin of *self-conditioning*, the one architectural addition to a
  diffusion denoiser that most later diffusion-LM systems adopt** (including `dieleman2022cdcd`, held)
  and that SCMD's §5 does not mention. It is a two-line change to the training loop with a stated
  cost ceiling of "less than 25%" extra training time and negligible sampling cost.
- **§8.1 — *asymmetric time intervals*, and the reason they matter only at low step counts.** The
  effect is measured to shrink to zero as the step budget grows from 100 to 400. SCMD runs 32/64
  steps, i.e. far below the regime where the correction stops mattering.

**Why it is the right source for SCMD's regime.** It is the source, not a re-derivation; and it is
the only paper in the library that ablates self-conditioning *as an isolated variable* on both
discrete and continuous state spaces. That isolation is what makes it citable — every downstream
diffusion LM that uses self-conditioning bundles it with everything else.

## Verified quotes

> "Here we propose a technique for the model to directly condition on previously generated samples of
> its own during the iterative sampling process, which can significantly improve the sample quality
> of diffusion models." — §2

> "However, as shown in Figure 2a, the previously estimated [x̃0] is simply discarded when estimating
> [x0] from a new time step, i.e. the denoising function [f(x_t, t)] does not directly depend on a
> previously estimated [x̃0]." — §2

> "A simple implementation of Self-Conditioning is to concatenate [x_t] with previously estimated
> [x̃0]. Given that [x̃0] is from the earlier prediction of the model in the sampling chain, this
> comes at a negligible extra cost during sampling." — §2

> "With some probability (e.g., 50%), we set [x̃0 = 0] which falls back to modeling without
> Self-Conditioning. At other times, we first estimate [x̃0 = f(x_t, 0, t)] and then use it for
> Self-Conditioning. Note that we do not backpropagate through the estimated [x̃0] so the overall
> increase of training time is small (e.g., less than 25%)." — §2

> "Therefore, we conclude that Self-Conditioning by itself is a generic technique that can benefit
> diffusion models on both continuous and discrete data." — §4

**The 50%-dropout training trick is the part to copy and the part that is easy to get wrong**: half
the batches train `f(x_t, 0, t)` so the model never becomes dependent on a self-conditioning input
that is unavailable at the first sampling step, and the estimate is detached so the extra forward
pass is not an extra backward pass.

**What SCMD would actually gain is narrower than the general framing suggests, and the analysis is
worth writing down because it is easy to over-adopt.** In an absorbing-state masked diffusion the
model *already* sees its own committed predictions — an unmasked position at step `s` is a token the
sampler decided at some earlier step, so a masked diffusion is self-conditioned by construction on
everything it has committed. What it discards, and what self-conditioning would restore, is the
*uncommitted* estimate: the distribution the model produced last step for positions that are **still
masked**. That is exactly the quantity `peng2025pathplanning` and the remasking line
(`wang2025remdm`, both held) exploit by other means. So the SCMD-shaped question is not "should we
add self-conditioning" but "**does feeding back last step's soft prediction at still-masked positions
help a masked diffusion at 32–64 steps**", and **no paper in the library answers it** — Analog Bits
is continuous-state, and none of the masked-diffusion sources ablate it.

> "We find that as the number of steps increases (from 100 to 400), the optimal time difference
> shrinks to 0. For 100 steps, a non-zero time difference leads to a significant improvement of FID."
> — §4

> "We also note that for Bit Diffusion on" — §4

> "using 400 sampling steps actually leads to a drastically worse sample quality than using 100
> steps. This is related to how the Self-Conditioning is applied" — §4

**The second quote is the warning.** More sampling steps made quality *worse*, and the paper
attributes it to the interaction between self-conditioning and the step schedule. Anything SCMD adds
to the denoiser's input that depends on the previous step couples quality to step count in a way the
32-vs-64-step comparison in §9 would then be unable to interpret. **If self-conditioning is ever
adopted, the 32/64 ablation has to be re-run, not carried over.**

## Caveats
- **Continuous-state diffusion over binary encodings of discrete variables, on images and image
  captioning.** There is no `MASK` token, no absorbing state and no `1/t` NELBO anywhere in this
  paper. It is cited for the *mechanism* and its measured cost, not for a transferable number.
- **FID and CIDEr, not likelihood and not correctness.** The self-conditioning ablation is
  Figure 5 — a bar chart — and the paper reports it qualitatively ("greatly improves"); no table of
  deltas is printed, so no magnitude is quoted here.
- Sequence lengths and model sizes are image-scale (CIFAR-10, ImageNet 64×64); the captioning
  experiment is the only text one and it generates short captions.
- The asymmetric-time-interval result is **sampling-side only** ("Note that training remains
  unchanged"), which makes it cheap to test on an already-trained SCMD checkpoint — a genuinely
  low-cost P5 experiment if the 32-step eval sampler underperforms the 64-step one by more than the
  seed noise.
