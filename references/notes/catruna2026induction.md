# catruna2026induction — Induction in Both Directions: A Mechanistic Analysis of In-Context Learning in Masked Diffusion Language Models

Andy Catruna, Emilian Radoi
National University of Science and Technology POLITEHNICA Bucharest / Academy of Romanian Scientists
arXiv preprint 2607.15893 (v2, Jul 2026) · fetched 2026-08-03 · `pdf/2607.15893.pdf`

## Substantiates
- **whitepaper §5.3 and R9 — does a masked diffusion model form a copy circuit at all, and is it
  better than an AR model's?** SCMD's pointer head presupposes that the decoder can find a premise in
  its conditioning and copy a reference to it. This is the only mechanistic study of that capability
  in an absorbing-mask DLM, and it answers **yes, the circuit forms — and no, it is not better than
  the AR one at matched visibility.**
- **C1** — the claim that diffusion beats AR on selection over a presented set. This localises where
  any such advantage can come from.
- **whitepaper §5/§6 — the timestep input.** Causal evidence that a DLM *computes* the mask fraction
  and uses it as an implicit timestep even when none is supplied, which is the mechanistic version of
  `zheng2024timeagnostic` / `ou2024radd` (both held) and sits beside `he2023diffusionbert`'s finding
  that a from-scratch model nonetheless benefits from being given it.

## Verified quotes
> "Our analysis compares attention-only AR models and absorbing-mask DLMs with matched
> architectures. We find that DLMs learn a bidirectional induction circuit, where previous-token and
> next-token heads write local context into the residual stream and later induction heads use it to
> find and copy the answer from the matching source position." — Abstract

> "When only left context is visible, matching what an AR model sees, the DLM does not outperform its
> AR counterpart in induction capabilities. However, we observe it has stronger induction when both
> sides of the masked token are visible, pointing to bidirectional context access rather than a
> stronger one-sided mechanism." — Abstract

> "we provide causal evidence that DLMs compute the global fraction of masked tokens and use it as an
> implicit timestep, even though they are given no explicit timestep embedding." — Abstract

**The locality of the copy circuit, which is the finding that lands hardest on SCMD:**

> "We find that the induction circuit relies on nearby tokens, not on the overall corruption level.
> The DLM keeps a high induction score under heavy masking as long as the tokens near the mask stay
> visible" … "with the " … "neighbours protected, the score even rises slightly as masking reaches
> 90%" … "When the nearby tokens are masked instead, the score collapses to about 0.5. This means the
> models are robust to the corruption level as long as the local window contains the relevant
> information." — §4

**Independent corroboration of `piskorz2026masks`, at the opposite end of the scale range:**

> "We test this by keeping the visible tokens around a masked position fixed and adding extra masks
> only at distant positions." … "the entropy of the prediction at the masked position rises by
> 0.29-0.45 nats across the six DLMs as the global mask fraction increases. Because the local context
> is unchanged, this suggests that the model uses the global corruption level when making
> predictions." — §4

**Implicit timestep, probed and patched:**

> "After layer-0 attention, the same probe reaches high R2 in all six DLMs (0.82-0.91), at both
> masked and visible positions. This shows that the model computes a global corruption-level feature
> even though it is not given an explicit timestep embedding" — §4

> "this patch raises entropy toward the high-corruption condition in all six DLMs, recovering 13-88%
> of the low-to-high entropy gap (mean " … "while an equal-size random-direction patch has little
> effect." — §4

**Setup, verbatim, because the matched design is the reason to cite it:**

> "We train matched attention-only AR and DLM transformers at depths L " … "The AR models use causal
> attention and next-token prediction, whereas the DLMs use bidirectional attention and an
> absorbing-mask diffusion objective" … "Apart from the objective and attention mask, the architecture
> and training recipe are the same for both types of models. For the main behavioural comparisons, we
> train three independent seeds for each family and depth" — §3.1

> "All models use dmodel = 512, 16 attention heads with dhead = 32, and sequence length 512. The DLM
> objective uses T = 100 timesteps and no explicit timestep embedding." — §3.4

> "After training, AR models have lower validation perplexity at every depth (e.g., 64.5 vs. 117.5 at
> L2), although the DLM value is an ELBO-based upper bound on the true perplexity" — §3.4

## Caveats
- **Attention-only transformers at depths 1–3, `d = 512`, no MLPs, deliberately overtrained
  (250k steps × batch 128 on FineWeb-Edu) for circuit legibility.** These are interpretability
  models, not language models. Every number is from a synthetic repeated-random-token induction task.
  The authors say so in their limitations.
- **The masking schedule is *cosine* over `T = 100` discrete timesteps and the loss is averaged over
  masked positions with no `1/t` weight** — neither of SCMD's choices. That matters for the implicit
  timestep result specifically: the mask fraction is monotone in `t` under any schedule, so the
  mechanism should carry, but the induction-vs-corruption robustness curve is schedule-shaped.
- **"Copy from a repeated context in the same sequence" is not "point into a cross-attended encoder
  memory."** SCMD's pointer targets live in a separate stack with no positional relationship to the
  canvas. The induction circuit studied here is built from previous-token and next-token heads, which
  have no analogue across a cross-attention boundary. This is a *suggestive* result for R9, not a
  measurement of it.
- Three seeds per cell, one task, one data source, preprint.

## What it settles for SCMD
1. **C1's mechanism is narrowed, and it is not "diffusion copies better".** At matched context
   visibility the DLM's induction is no better than the AR model's; the gain appears only when both
   sides of the target are visible. Transposed to SCMD: any pointer-head advantage over the matched
   AR baseline should come from the decoder seeing the *whole* partially-built proof around each
   slot, not from a superior selection mechanism. **That is a testable prediction for §9's ablation
   suite** — a left-context-only diffusion arm should lose the advantage entirely — and it is
   cheaper than it sounds because the mask is the only thing that changes.
2. **The copy circuit is local, and SCMD's pointer target is not.** With the ±2 neighbours protected
   the induction score survives 90% masking; with the neighbours masked it collapses from ~4.3 to
   ~0.5. Whatever circuit SCMD's decoder builds to emit a pointer must reach across cross-attention
   into a permutation-invariant memory with no positional cue at all — the *opposite* of the
   condition under which induction works here. Combined with `piskorz2026masks`' locality-bias result
   and its `1/t` attribution, this is now **three independent findings saying an MDLM's context use is
   local and SCMD's architecture requires it to be global.** §5.3 currently treats the pointer head
   as a modelling detail; it is the project's largest untested mechanism.
3. **The mask-distraction effect reproduces at toy scale in a from-scratch model.** Local context
   held fixed, distant masks added, prediction entropy rises 0.29–0.45 nats. `piskorz2026masks`
   measures the same intervention at 8B and gets a 23–27 point accuracy drop. **Two papers, three
   orders of magnitude apart in scale, same sign.** SCMD's decoder carries up to 384 mask positions.
4. **The explicit timestep embedding is not redundant even though the model can compute `t` itself.**
   The probe recovers the mask fraction at R² 0.82–0.91 *after layer 0*, i.e. the model spends its
   first attention layer computing something it could have been handed. At depth 1–3 that is a large
   fraction of the network. Together with `he2023diffusionbert` (from-scratch D3PM: 125.15 vs 82.34
   PPL without the time input), the reading for SCMD is: **keep the timestep embedding — the
   time-agnostic results describe what a model *can* do, not what a small from-scratch model should
   be made to do.**
