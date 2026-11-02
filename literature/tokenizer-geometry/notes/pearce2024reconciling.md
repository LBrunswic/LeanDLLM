# pearce2024reconciling — Reconciling Kaplan and Chinchilla Scaling Laws

Tim Pearce, Jinyeop Song
Transactions on Machine Learning Research (11/2024) 2024 · arXiv:2406.12907 (v3) · `pdf/pearce2024reconciling.pdf`

**Tier: T2** — peer-reviewed (TMLR, OpenReview NLoaLyuUUF), analytical argument with released code; its primary cause is independently reached by the concurrent large-scale study of Porian et al. (2024), but its own experiments are tiny (≤4.6M params, single run per size).
**Relevance: 2** — Q2/Q3: how embedding parameters distort parameter-count scaling fits precisely in the sub-200M regime; the 50/50 embedding/non-embedding transition point.
**Read:** full text

## Summary
The paper explains why Kaplan et al. (N_opt ∝ C^0.73) and Chinchilla (N_opt ∝ C^0.50) disagree. It models total parameters as N_T = N_\E + ω·N_\E^{1/3} (embedding cost (v+h)·d grows as the cube root of non-embedding parameters at fixed aspect ratio), fits ω on Chinchilla's configurations, plugs this into Chinchilla's loss form, and simulates Kaplan's model-size range. Fitting a local power law in non-embedding terms over 0.79k–1.58B parameters reproduces 0.74–0.78, close to Kaplan's 0.73. Tiny experiments (0.8M–4.6M params, GPT-2 50,257 vocab) confirm: counting total params gives 0.49, non-embedding 0.74. The authors recommend reporting total parameters and compute, and an offset term in compute–loss fits.

## Key points
- [V] Most of the Kaplan/Chinchilla discrepancy is attributed to Kaplan counting non-embedding rather than total parameters, combined with small-scale analysis (Abstract).
- [V] Embedding parameters are N_E = (h + v)d; the total/non-embedding relationship curves noticeably below ~200M total params (§3 Step 1, Fig. 2).
- [V] Fit on Chinchilla configs (44M–16B, vocab 32,000): ω = 47491, δ = 0.34, close to the 1/3 exponent (§3 Step 1).
- [V] At N_\E^{2/3} = ω the model is a 50/50 embedding/non-embedding split; the transition region is around N_\E ≈ 1e7 (§3 Step 3, Fig. 3).
- [V] Local scaling coefficients of 0.74 (Chinchilla spec) to 0.78 (Epoch AI spec) emerge in non-embedding terms at small scale (§3 main result, Eqs. 21–22).
- [V] Tiny experiments: five models of 0.8M–4.6M params on BookCorpus, GPT-2 tokenizer (50,257), context 16; fitting on N_T gives 0.49, on N_\E gives 0.74 (§4, Table 1).
- [V] Optimisation scheme matters less than parameter-counting basis: scheme 3→4 moved the coefficient 0.46→0.49, opposite to Chinchilla's claim (§4, Table 1).
- [V] Recommendation: report total, not non-embedding, parameters, and include an offset in compute–loss fits (§7).
- [P] Implication for Q3: at sub-~200M scale with a large vocabulary, whether the embedding matrix is counted changes fitted exponents substantially; embedding parameters should be treated as contributing to capacity (§7 "Why should embedding parameters contribute").

## Verified quotes
> "This paper finds that much of this discrepancy can be attributed to Kaplan counting non-embedding rather than total parameters,"

> "NE = (h + v)d,"

> "Note the curvature at model sizes below around 200M parameters."

> "which produces coefficients, ω = 47491 & δ = 0.34."

> "using the reported vocab size of 32,000"

> "or a 50/50 split between embedding and non-embedding parameters."

> "In Figure 3 we see this transition region occurs around this point;"

> "We show that a local scaling coefficient of 0.74 to 0.78 (close to Kaplan’s 0.73) can arise when computed in terms of non-embedding parameters in the small-parameter regime"

> "We trained five models of sizes, NT ∈ [0.8M, 1.6M, 2.1M, 3.3M, 4.6M ] on the BookCorpus dataset."

> "We used the GPT-2 tokenizer with vocab size of 50,257, and a context length of 16"

> "Table 1 shows that when coefficients are fitted to NT , we find NT ∝ CT0.49 and for N\E , we find"

> "our experiment suggests the opposite is the case, increasing from 0.46 to 0.49."

> "we advise future studies to report total, rather than non-embedding, parameters, and to include an offset in the compute-loss fitting models."

> "if one believes that the embedding layer does more than just ‘translate’ tokens to a vector of the correct dimension, we see no reason to exclude them in the parameter count."

## Methods and evidence
- Data / setting: analytic derivation from Chinchilla's loss form (both original and Epoch AI refit constants); synthetic curves for 20 log-spaced sizes 0.79k–1.58B non-embedding params; verification runs at 0.8M–4.6M total params on BookCorpus, 262M–524M tokens, GPT-2 vocab 50,257, context 16.
- Baselines: Kaplan and Chinchilla reported coefficients; four optimisation schemes.
- Evaluation: coefficient fits via Chinchilla Method 1; one model per size per scheme; no seeds/variance reported.
- Artifacts: analysis code on GitHub (TeaPearce/Reconciling_Kaplan_Chinchilla_Scaling_Laws).

## Limitations and caveats
- Authors concede other differences (dataset, positional embeddings, tokenizers/vocab sizes, warmup, FLOP counting) also affect coefficients, argued to be second-order (§7 Limitations).
- Assumes C = 6ND, which ignores the output-softmax/embedding FLOP asymmetry (a lookup costs ~0 FLOPs, the tied output projection does not) — relevant for a tied-embedding model where the "embedding" also acts as the output head.
- Verification experiments are tiny (≤4.6M), context 16, single run per size; they confirm direction, not exact values.
- The paper models vocabulary as fixed (32k); it does not study how vocabulary size itself should scale. Abstract and tables agree.

## Contradictions and tensions
- Consistent in spirit with [[tang2024pangu]] (embedding share is a first-order design variable below ~1B) and with [[chung2025exploiting]]'s Appendix E (adding embedding parameters is not equivalent to adding non-embedding capacity) — the latter is a tension: Pearce argues embeddings should count as capacity for scaling fits, Chung finds parameter-matched larger-vocab models worse, i.e. embedding parameters are *less* valuable per parameter than body parameters.
- [[tao2024scaling]] splits parameters into non-vocabulary N_nv and vocabulary N_v = V·d and fits separate exponents; Pearce's result means any exponent fitted on one convention does not transfer to the other, especially below ~200M where the split is far from negligible. Tao counts V·d once (FLOPs sit in the output layer), which is exactly the tied-embedding case.
- [[dagan2024getting]] App. B makes the same geometric point qualitatively (vocabulary growth barely moves a 70B model's parameter count but strongly moves a 1.5B model's).
- (round 2) [[porian2024resolving]] (NeurIPS 2024, 5M–901M, >900 runs) independently confirms the head/last-layer accounting as a primary cause of the Kaplan/Chinchilla gap, at ~3 orders of magnitude more compute than this paper's ≤4.6M runs. It also finds a factor Pearce missed, Kaplan's fixed warmup, which explains why Pearce reproduces ~0.73 rather than Kaplan's raw 0.88. One nuance: Porian frames the bias as uncounted head *FLOPs* (d·v; lookups are FLOP-free), where Pearce frames it as uncounted embedding *parameters*. For tied models these coincide in parameters but not in compute. This strengthens this note's head-accounting claim; it does not touch Pearce's embedding-share (50/50 at N_\E ≈ 1e7) analysis.

## Open questions
- How does the embedding-counting bias interact with vocabulary scaling laws that allocate a separate exponent to vocabulary parameters?
- Does the C = 6ND approximation mis-price the softmax for small-d, large-v models (the regime where embeddings dominate)?

## Leads for next round
- term: non-embedding parameters; compute-optimal frontier; local power law; aspect ratio d/l
- cited: Porian et al. 2024 "Resolving discrepancies in compute-optimal scaling of language models" (independent large-scale confirmation, warmup and tuning as secondary causes)
- cited: Besiroglu et al. 2024 "Chinchilla scaling: A replication attempt" (arXiv:2404.10102)
- cited: Bi et al. 2024 DeepSeek LLM (data quality shifts optimal coefficients; uses non-embedding FLOPs/token)
- cited: Hägele et al. 2024 (constant LR + short decays for scaling studies)
- author: Tim Pearce (Microsoft Research)
