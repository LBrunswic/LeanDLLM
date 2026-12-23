# pearce2024reconciling — Reconciling Kaplan and Chinchilla Scaling Laws

Tim Pearce (Microsoft Research), Jinyeop Song (MIT) · TMLR (11/2024) · arXiv:2406.12907 (v3) ·
fetched 2026-12-23 · `pdf/2406.12907.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, the Kaplan/Chinchilla resolution** — the
  analytical half: most of the `0.73` vs `0.50` gap is explained by Kaplan counting
  **non-embedding** parameters at **small scale**, where embeddings are a large share of the model.
  Simulating Chinchilla's fitted law under Kaplan's conventions and model range reproduces a local
  exponent of 0.78.
- **The ICML figure-1 caveat on parameter counting** — at SCMD's scale (47.7M, 16k vocabulary) the
  embedding share is not negligible, so a tokens-per-parameter rule must say which `N` it means.

## Verified quotes

> "This paper finds that much of this discrepancy can be attributed to Kaplan counting
> non-embedding rather than total parameters, combined with their analysis being performed at small
> scale." — Abstract

> "Simulating the Chinchilla study under these conditions produces biased scaling coefficients close
> to Kaplan’s. Hence, this paper reaffirms Chinchilla’s scaling coefficients, by explaining the
> primary cause of Kaplan’s original overestimation." — Abstract

> "These findings lead us to recommend that future scaling studies use total parameters and
> compute." — Abstract

> "Find power law scaling coefficient of 0.51, close to Chinchilla’s 0.50" — Figure 1

> "Find local power law scaling coefficient of 0.78, close to Kaplan’s 0.73" — Figure 1

> "There have been suggestions that differences could be explained by different optimization
> schemes (Hoffmann et al., 2022) or datasets (Bi et al., 2024). This note finds these suggestions
> incomplete" — §1

> "We will see that for large NT , NE becomes a negligible portion of the model’s parameters and
> compute cost. Hence in the large parameter regime the two coefficients directly conflict with each
> other." — §2.2

> "At smaller values of NT , NE is not negligible (this is the regime considered in Kaplan’s study –
> 768 to 1.5B parameters)." — §2.2

> "However, our work suggested these factors impact coefficients in a more minor way." — §6
> Limitations, on datasets, positional embeddings, tokenizers, optimisation and FLOP counting

**Definitions, transcribed:** `N_T = N_E + N_\E` (Eq. 1); `N_E = (h + v)·d` with `v` vocabulary, `d`
width, `h` context length only if positions are learned (Eq. 2); `C_T = 6 N_T D`, `C_\E = 6 N_\E D`
(Eqs. 3–4). Kaplan: `N_opt ∝ C^0.73, D_opt ∝ C^0.27`; Chinchilla: `N_opt ∝ C^0.50, D_opt ∝ C^0.50`;
loss: Kaplan `L_opt ∝ C^−0.057`, Chinchilla `L_opt − E ∝ C^−0.178` (§1).

## Caveats
- **Scale:** the main result is a re-analysis of Chinchilla's fitted law, not new large runs; its
  verification experiments are tiny (per `porian2024resolving` §5.1: up to 5M parameters and 530M
  tokens). Single-epoch AR language modelling throughout.
- It does not identify the warmup-length effect `porian2024resolving` finds, so its reproduction of
  Kaplan lands at ~0.73–0.78 rather than Kaplan's raw 0.88. The two papers are complementary, not
  duplicates.
- Its recommendation (total parameters) is the convention figure 1 should use; it does not by
  itself change the ~20 tokens/parameter figure, which it reaffirms rather than re-measures.
