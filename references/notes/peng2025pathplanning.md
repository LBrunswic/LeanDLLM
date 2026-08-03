# peng2025pathplanning — Path Planning for Diffusion Language Model Sampling

Fred Zhangzhi Peng, Zachary Bezemek, Sawan Patel, Jarrid Rector-Brooks, Sherwood Yao,
Avishek Joey Bose, Alexander Tong, Pranam Chatterjee
Duke / Atom Bioworks / Mila – Université de Montréal / Oxford / Aithyra / UPenn ·
arXiv:2502.03540 · fetched 2026-08-03 · `pdf/2502.03540.pdf`

## Substantiates
- **whitepaper §8.1 sampling and C3 (verifier-guided repair).** P2 is the general form of
  "unmask + remask" and it reports the effect **on pass@1**, which is SCMD's own metric.
- **R5** — a unified account of every unmasking-order strategy, with SCMD's confidence ordering as one
  cell of Table 1.

## Verified quotes
> "current popular MDMs depart from their successful continuous diffusion model counterparts with
> simplified masked inference wherein unmasked tokens cannot be iteratively refined—even if there is a
> mistake" — abstract

> "solely using P2 inference, we observe relative improvements of 22% in protein sequence foldability,
> 8% in RNA sequence pLDDT, 4% in math reasoning, 68% in story generation (ROUGE score), and 33% in
> code generation for the challenging pass@1 metric." — abstract

> "on code generation, DiffuLLaMA with P2 achieves a 17.6% pass@1, significantly outperforming both
> ancestral sampling (13.2%) and LLaMA2 (1.7%). On ROCStories, P2 boosts ROUGE-1/2/L scores by more
> than 5 absolute points." — §4.3

**Table 6 — HumanEval pass@1 ablation at 7B (DiffuLLaMA), sampler-only changes:**

| Method | pass@1 |
|---|---|
| Vanilla Ancestral | 0.121 |
| **Greedy Ancestral** (≈ SCMD's confidence ordering) | **0.161** |
| DFM Sampling | 0.116 |
| RDM Sampling | 0.132 |
| **P2-Self** (self-planning + remasking) | **0.180** |

Two numbers matter here, and they are different claims. Confidence-greedy over ancestral is
**+33% relative** and is *already* what SCMD specifies — good. P2-Self over confidence-greedy is a
further **+12% relative** (0.161 → 0.180), obtained by allowing already-unmasked positions to be
remasked and resampled.

> "the planner at every step selects appropriate tokens that are marked to be updated, which can then
> be sampled using the denoiser" — abstract

> "We propose a self-planning mechanism by leveraging the denoiser's own predicted" [probabilities] —
> §3.3 (Self-Planning)

Self-planning needs **no second model**: the denoiser's own confidences serve as the planner for
masked positions, and for unmasked positions the planner decides whether to keep them. Table 1 shows
SCMD's current sampler is the special case "self-planning without stochasticity control and with
`G_U(z,x) = 1`", i.e. remasking disabled.

> "The final component of P2 is a stochasticity parameter η, which controls the frequency of
> remasking" — §3.2

They sweep `η ∈ [0, 2.0]` in steps of 0.2 and report the per-task best (§4.3) — so `η` is a real
tuned hyperparameter, not a constant.

> "We evaluate P2 (Trained Planner, 108M) on protein sequence generation with varying sampling
> steps: {50,100,150,200,250,300}, generating 300 sequences of length 200 for each setting. As shown
> in Figure 3, P2 consistently improves foldability with increased sampling steps and maintains its
> advantage beyond 200 steps, where other methods plateau." — §4.5

(**The paper is internally inconsistent about this planner's size.** §4.5 says 108M here; five lines
later the same subsection says "the 8M P2 planner—used in all protein experiments", and Table S4 is
headed "P2 (Trained Planner, 8M)". Do not carry either number as settled.)

## Caveats
- **The pass@1 numbers are at 7B (DiffuLLaMA) and 1.1B (MDM), on HumanEval.** Nothing at ≤200M. The
  *trained planner* arm that gives the inference-scaling curve is small (the paper says 108M in one
  sentence and 8M in the next), but that arm is protein sequence generation, not code.
- **P2's remasking overlaps C3's REPL-guided repair and may be redundant or may conflict.** SCMD already
  runs 4 verifier-guided repair rounds, i.e. it has a *ground-truth* planner (the Lean error location)
  that P2 approximates from model confidence. The right experiment is P2-Self **versus** repair, and
  P2-Self **inside** each repair round, not P2 as an unconditional addition.
- `yu2026revise` (already in the library) is the counterweight: remasking samplers exhibit
  *preservation bias*, and P2 does not measure it.
- `η` is swept per task and the best reported. That is a tuned-on-test protocol; SCMD would need to
  fix `η` on a validation split before any R4 claim, or the comparison against the matched AR arm is
  not matched.
- Reported improvements are **relative**; the absolute pass@1 values (0.12–0.18) are low enough that
  variance across seeds is not reported and may be comparable to the effect.
