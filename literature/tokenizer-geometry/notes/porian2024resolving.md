# porian2024resolving — Resolving Discrepancies in Compute-Optimal Scaling of Language Models

Tomer Porian, Mitchell Wortsman, Jenia Jitsev, Ludwig Schmidt, Yair Carmon
NeurIPS 2024 (the archived arXiv v4 text carries the "38th Conference on Neural Information Processing Systems (NeurIPS 2024)" footer) 2024 · arXiv:2406.19146 · `pdf/porian2024resolving.pdf`

**Tier: T1** — peer-reviewed at NeurIPS, >900 training runs, data/code/checkpoints released, bootstrap confidence intervals on every exponent, replicated on two datasets; its head-FLOP finding is independently reached by [[pearce2024reconciling]] (analytic + tiny runs) and its final configuration reproduces the Chinchilla exponent to within 0.6%. Only the head-FLOP/embedding-accounting part is what this KB reuses, and that part is the independently corroborated one.
**Relevance: 2** — Q3 (the output head / softmax as a real compute cost that dominates small models; how the parameter-counting convention moves fitted exponents) and, secondarily, small-model training hygiene (warmup, β2, LR/batch-size power laws at 5M–901M). It does not vary the vocabulary.
**Read:** full text (main paper, App. B–C in full; App. D–J skimmed for setup and repetition caveats)

## Summary
The paper reproduces Kaplan et al.'s compute-optimal exponent (a ≈ 0.88) in a modern Llama-style setup and then removes it, one correction at a time, until it matches Hoffmann et al. (a ≈ 0.5). Three factors explain the gap: (1) not counting the output head (last linear layer, d·v) in the FLOP estimate, which under-counts compute by ~90% at the smallest models and ~10% at the largest; (2) a fixed, too-long warmup that forces small models past their optimal token count; (3) scale-independent optimizer hyperparameters (batch size, LR, AdamW β2). Cosine decay matched to budget matters little for the exponent, contrary to Hoffmann et al.'s conjecture. Models are 5M–901M, untied, GPT-NeoX tokenizer (v = 50,432), sequence length 2048, essentially single-epoch on RefinedWeb and OpenWebText2.

## Key points
- [V] Three factors cause the Kaplan/Hoffmann discrepancy: last layer computational cost, warmup duration, scale-dependent optimizer tuning (Abstract).
- [V] Not counting the head under-approximates FLOPs by an amount that grows as models shrink — roughly 10% at the largest models to roughly 90% at the smallest (§3.2, Table 2).
- [V] Table 2 per-size head share (N_Kaplan = N − d·v relative to N, v = 50,432): −93.5% at N = 5.173M, −42.1% at 57.38M, −29.7% at 108.5M, −19.0% at 220.9M (App. B, Table 2).
- [V] Counting the head alone reduces the fitted exponent a by more than 0.1 (RefinedWeb 0.835 → 0.706), "closer to Hoffmann et al. but not all the way there" (§3.2, Table 1, Fig. 1b).
- [V] Embedding (lookup) layers contribute negligible FLOPs; the head is a matrix product and is not negligible (App. B).
- [V] Attention FLOPs are a smaller, near-constant correction at sequence length 2048: N_eff/N moves between ~1.1 and ~1.2 over the grid, and using N_eff barely changes the fitted law (App. B, Fig. 7).
- [V] Warmup heuristic: set warmup tokens equal to model size N (§3.3); this moves a to ~0.6.
- [V] AdamW β2 = 0.95 is suboptimal at batch sizes of 128 sequences and below; 0.99/0.999 fixes it (§1, §3.5).
- [V] Rounded hyperparameter laws: BS = 160(N/108e6)^(2/3), LR = 0.0047(N/108e6)^(1/3), fitted on 5M–108M with a 220M validation sweep (§3.5, Fig. 3).
- [V] With tuned hyperparameters and a constant LR, the exponent matches 0.5 to within 0.6% and N* at Chinchilla compute is within 15% of Chinchilla's size (§3.5).
- [V] Shortening warmup and tuning hyperparameters each lowers compute-optimal loss by up to 0.5 nat/token at small compute but hardly at large compute (§4.1).
- [P] Implication for Q3: for a model in the 40–150M range the output head is not a rounding error — it is ~20–50% of the linear-layer FLOPs at v ≈ 50k. Any vocabulary or scaling analysis at this size that drops d·v (Kaplan's N, or C = 6·N_nonemb·D) will mis-price the vocabulary.
- [P] Scale caveat: all runs are AR decoder-only, untied, single-epoch (except small hyperparameter-sweep runs that saw up to 10× repetition on OpenWebText2), English web text, 5M–901M. Nothing here tests repetition at ~100 epochs, masked diffusion, or tied embeddings.

## Verified quotes
> "and identifying three factors causing the difference: last layer computational cost,"

> "that grows smoothly as model size decreases, from roughly 10% at larger models to roughly 90%"

> "0.331 (-93.5%)"

> "33.18 (-42.1%)"

> "76.19 (-29.7%)"

> "178.9 (-19.0%)"

> "a = 0.835 (0.82, 0.85)"

> "a = 0.706 (0.69, 0.72)"

> "also reduces the exponent a by more than 0.1, closer to Hoffmann et al. but not all the way there."

> "embedding layers have a negligible contribution to the model FLOP counts, since they do not require"

> "smoothly between roughly 1.1 to roughly 1.2 and back to 1.1 as our model sizes grow."

> "for each model, we set the number of warmup tokens to be identical to the model"

> "at smaller batch sizes (128 and below), and increasing it allows establishing clear trends from our"

> "BS = 160(N/108e6)2/3"

> "LR = 0.0047(N/108e6) 1/3"

> "with the scaling exponent matching 0.5 to within 0.6% and the predicted model size at"

> "Chinchilla compute within 15% of Chinchilla’s size."

> "(each by up to 0.5 nat per token). However, at larger scales these interventions do not significantly"

> "Figure 1: By analyzing over 900 training runs, we uncover the factors leading to the discrepency"

> "Model set. We search for compute-optimal models over a set consisting of 16 models with sizes"

> "ranging from 5M to 901M."

> "We use the GPT-NeoX-20B tokenizer [10] whose vocabulary size"

> "of 50432 closely matches the vocabulary size of Kaplan et al. [30]."

> "We do not tie the weights of the embeddings"

> "We train language models of size N on D tokens of data (essentially without repetition)."

> "have been repeated up to 10 times."

> "scale, the contribution of the model head becomes negligible, any (fixed) warmup period eventually"

> "they identify the last layer FLOP count as a cause for"

> "Pearce and Song [40] do not identify the warmup duration issue we describe in Section 3.3."

## Methods and evidence
- Data / setting: OpenLM decoder-only Transformers (SwiGLU, qk-LayerNorm, RoPE, z-loss), 16 sizes 5M–901M at aspect ratio d/l 32–64 and 4 heads; RefinedWeb (~600B tokens) and OpenWebText2 (~30B); GPT-NeoX tokenizer v = 50,432; seq 2048; untied embeddings; FLOP grid 1.25e16·2^i, i = 0..11.
- Baselines: Kaplan (0.88; adjusted 0.73) and Hoffmann (0.5) laws; each correction applied cumulatively.
- Evaluation: validation loss on 160M held-out tokens; IsoFLOP curves with noise-and-interpolate bootstrap for N*(C); weighted log-space regression with bootstrap CIs; R² reported per fit. One configuration per (N, D), no seeds beyond bootstrap resampling.
- Artifacts: code and data on GitHub (formll/resolving-scaling-law-discrepancies), checkpoints on Hugging Face.

## Limitations and caveats
- Authors concede the scale is Kaplan-sized (≤901M, ≤~1e20 FLOPs), well below Hoffmann's; and that at scale each issue fades ("the contribution of the model head becomes negligible").
- Hyperparameter sweep was done only at 20 tokens/parameter; App. G.4 argues this is minor.
- Loss-only; no downstream evaluation.
- Not noticed by the authors but relevant here: untied embeddings throughout, so it does not say whether tying changes the head cost (it does not change the FLOPs of the logit matmul, only the parameter count).
- The vocabulary is fixed at 50,432; the paper says nothing about how the optimal vocabulary moves. Abstract and tables agree (claims_exceed_evidence = false).

## Contradictions and tensions
- **Confirms and extends [[pearce2024reconciling]]** — independent, concurrent, ~3 orders of magnitude more compute (Porian §5.1 says so explicitly). Both identify the last-layer/embedding accounting as the primary cause. Porian additionally finds the warmup factor Pearce missed, which is why Pearce's reproduction lands near 0.73 rather than the raw 0.88. This raises the standing of Pearce's head-accounting claim from "analytic + ≤4.6M runs" to "corroborated at 5M–901M". Mirrored in pearce2024reconciling's note.
- Subtle difference from [[pearce2024reconciling]]: Pearce attributes the bias to counting *parameters* (embedding included or not); Porian attributes it to counting *FLOPs* of the head (the input embedding costs no FLOPs). For a tied model the two coincide in parameters but not in FLOPs: the tied matrix is free on input and a full d·v matmul on output.
- Consistent with [[tao2024scaling]]'s choice to charge vocabulary cost as V·d once (on the output side) and with its small-compute preference for small V: at 5–100M the head is a large fraction of compute, so each extra vocabulary row is expensive.
- Consistent with [[huang2025over]]'s input/output split: input rows are FLOP-free, output rows are not.
- Plan row 4 ("Confirms or corrects the 'embedding tax' at small scale, including last-layer (softmax) FLOP cost"): **confirms**, and sharpens it. The tax is real and is mainly a *compute* tax on the output head (≈42% of linear FLOPs at 57M with v ≈ 50k), not an input-embedding tax. For SCMD-scale models with v = 16,384 the head share is roughly a third of that [d: at d = 480, 16,384·480 = 7.9M against 33.18M non-head ≈ 19%]. It does not measure the *capacity* value of embedding parameters, so [[chung2025exploiting]] App. E's "embedding params are worth less" remains the only direct evidence on that half.

## Open questions
- Does the head-FLOP share matter the same way for masked-diffusion training, where logits are computed only at masked positions (a fraction t of the sequence) rather than every position?
- How do the β2 and warmup prescriptions hold under ~100-epoch repetition?

## Leads for next round
- term: N_Kaplan vs N vs N_eff; head FLOPs; IsoFLOP noise-and-interpolate; warmup = N tokens; β2 at small batch
- cited: [15] DeepSeek LLM (2024) — reports a = 0.578 on OpenWebText2, which Porian conjectures is due to data repetition (direct lead for Gap 1, repetition changing the compute-optimal allocation)
- cited: [37] Muennighoff et al. 2023, data-constrained scaling (4 repetitions ≈ marginal)
- cited: [63] Zhang et al. — theory: small batch needs higher β2 for Adam convergence
- cited: [9] Besiroglu et al. 2024, Chinchilla replication attempt
- author: Yair Carmon, Ludwig Schmidt (formll group)
