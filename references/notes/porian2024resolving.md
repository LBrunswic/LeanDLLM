# porian2024resolving — Resolving Discrepancies in Compute-Optimal Scaling of Language Models

Tomer Porian, Mitchell Wortsman, Jenia Jitsev, Ludwig Schmidt, Yair Carmon (Tel Aviv University ·
University of Washington · JSC/LAION) · NeurIPS 2024 · arXiv:2406.19146 (v4) · fetched 2026-12-23 ·
`pdf/2406.19146.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, the Kaplan/Chinchilla resolution** — the
  experimental half (900+ runs) of why `kaplan2020scaling`'s `a = 0.88/0.73` and
  `hoffmann2022chinchilla`'s `a = 0.5` differ, and the independent reproduction of a roughly
  constant tokens-per-parameter ratio (`ρ*` ≈ 14–16 over its compute range, 16.5 extrapolated to
  Chinchilla's budget) once the methodology is fixed.
- **The ICML figure-1 headline rule** — corroborates that a compute-optimal ratio of order 20 is a
  property of correctly-tuned training, not of Chinchilla's dataset or its cosine schedule.

## Verified quotes

> "We explain the discrepancy by reproducing the Kaplan et al. scaling law on two datasets
> (OpenWebText2 and RefinedWeb) and identifying three factors causing the difference: last layer
> computational cost, warmup duration, and scale-dependent optimizer tuning. With these factors
> corrected, we obtain excellent agreement with the Hoffmann et al. (i.e., “Chinchilla”) scaling
> law." — Abstract

> "Counter to a hypothesis implied in Hoffmann et al. [25], we find that careful learning rate decay
> is not essential for the validity of their scaling law." — Abstract

> "finding that tuning the AdamW β2 parameter is essential at lower batch sizes" — Abstract

> "Kaplan et al. [30] proposed a scaling law predicting that the optimal ratio of tokens to
> parameters decays as a power of C." — §1

> "Hoffmann et al. [25] challenged its validity, arguing instead that the optimal token-to-parameter
> ratio should be approximately independent of C" — §1

> "the constant-length warmup period of Kaplan et al. [30] is too long for smaller models, inflating
> the optimal number of tokens at lower compute budgets" — §1

> "we observe that setting the AdamW β2 parameter to be 0.95 is suboptimal at smaller batch sizes
> (128 and below)" — §1

> "We train language models of size N on D tokens of data (essentially without repetition)." — §2.1

> "N excludes embedding layers, but includes the model’s head: the final linear layer producing the
> predicted token logits." — §2.1

> "they report a higher exponent a = 0.578 for OpenWebText2 (i.e., predicting lower
> token-parameter-ratio at scale), which they attribute to the superior quality of the dataset." —
> §5.1, on `bi2024deepseekllm`

> "We conjecture the larger exponent might be due to repeating training data, which likely occurred
> in their experiment given the dataset’s limited size and their compute budget." — §5.1

> "Scaling may effectively mitigate each of the issues we identify: with scale, the contribution of
> the model head becomes negligible, any (fixed) warmup period eventually becomes reasonably long,
> and hyperparameter sensitivity decreases" — §5.2 Limitations

**Table 1, transcribed (exponent `a` in `N* ∝ C^a`; `ρ*` range = tokens/parameter over the fitted
compute range; RefinedWeb column):** reproducing Kaplan 0.835 (ρ* 8–1536); + last-layer FLOPs 0.706
(9–232); + warmup correction 0.602 (7–50); + cosine decay 0.571 (10–39); optimizer tuning, constant
LR, no decay **0.497 (14–16)**. OpenWebText2 final row: 0.518 (11–22). Reference rows: Hoffmann 0.5,
Kaplan 0.88, adjusted Kaplan 0.73.

**Figure 13, transcribed:** for the final (tuned, RefinedWeb) configuration the fitted ratio
exponent is `r = 0.00594 (−0.01, 0.02)` and `ρ*(C_C) = 16.51 (13.03, 19.94)` at
`C_C = 5.88e23` (Chinchilla's budget); the Kaplan reproduction gives `r = −0.668` and
`ρ*(C_C) = 0.01`. Figure 1 gives `N*(C_C) = 77B (70B, 86B)` for the final configuration.

## Caveats
- **Scale:** compute roughly that of Kaplan (≈1e16–1e19 FLOPs fitted), models up to ~900M,
  OpenLM/Llama-style decoder, RefinedWeb and OpenWebText2 — "substantially smaller than those of
  Hoffmann et al." (§5.2). Single-epoch by design ("essentially without repetition"), so it says
  nothing about the repeated-data regime figure 1's Lean line lives in.
- `N` excludes input embeddings but includes the head; this is neither Kaplan's nor Chinchilla's
  convention. At SCMD's 47.7M with a 16k vocabulary the convention moves a ratio by tens of percent.
- The hyperparameter sweep trained each model for "only 20N steps" (§5.2), which the authors argue
  does not bias the ratio; it is a limitation they state.
- Its small-batch finding (β2 = 0.95 suboptimal at batch ≤ 128) bears on SCMD's own training recipe
  (batch 64, β2 = 0.95) but is outside this note's question.
