# tao2024scaling — Scaling Laws with Vocabulary: Larger Models Deserve Larger Vocabularies

Chaofan Tao, Qian Liu, Longxu Dou, Niklas Muennighoff, Zhongwei Wan, Ping Luo, Min Lin, Ngai Wong
NeurIPS 2024 (arXiv 2407.13623v3; the text itself carries the "38th Conference on Neural Information Processing Systems (NeurIPS 2024)" footer) · arXiv:2407.13623 · `pdf/tao2024scaling.pdf`

**Tier: T2** — peer-reviewed at NeurIPS, code and demo released, three fitting approaches that agree with each other. But the pre-training runs have one seed and no error bars, the downstream "validation" is one 3B model per arm, and a stronger-scale study in this KB contests how the result should be read ([[limisiewicz2026compute]]).
**Relevance: 3** — the central paper for Q2 (optimal V against N and data, including a data-limited arm). Also bears on Q3 (it counts vocabulary parameters as `V·d`, fixes `d` from `N_nv`) and Q4 (it uses a unigram-normalised loss because raw loss is not comparable across V).
**Read:** full text, appendices A–B included.

## Summary
The paper splits parameters into non-vocabulary `N_nv` and vocabulary `N_v = V·d`, and measures data in characters rather than tokens. It fits the tokens-per-character ratio as a quadratic in `log V`. To compare runs with different V it uses a unigram-normalised loss `L_u`. Three approaches (IsoFLOP power laws, the zero of dFLOPs/dV, and a Chinchilla-style parametric loss fit) all predict that the optimal vocabulary grows with compute. Vocabulary parameters grow more slowly than non-vocabulary parameters (`N_v ∝ N_nv^γ`, γ ≈ 0.83–0.84). On that basis most public LLMs are said to be under-vocabularied. Validation is a matched pair of 2.87B-non-vocab models, 32K against the predicted V, under compute-optimal, under-trained and over-trained budgets. In the data-limited arm at `N_nv = 302M`, the optimal V moves *down* (16K → 10K).

## Key points
- [V] Models were trained from 33M to 3B parameters, on up to 500B characters (Abstract). The grid runs `N_nv` ∈ {33, 85, 151, 302, 631, 1130, 2870}M, with V from 4K to 96K (§4.1, Table 4).
- [V] Approach-1 fitted power laws: `N_nv = 0.08·C^0.50`, `N_v = 0.20·C^0.42`, `H = 6.42·C^0.50`. So `γ = 0.42/0.50 = 0.84 < 1`: vocabulary parameters should grow more slowly than the rest of the model (§4.1, Fig. 5).
- [V] Approach 2 (derivative) gives γ = 0.83 (§4.2).
- [V] Approach-3 parametric fit: `L_u = −E + A1/N_nv^α1 + A2/N_v^α2 + B/D^β`, with A1 = 1.831, A2 = 0.196, B = 2.124, E = 5.533, α1 = β = 0.447, α2 = 0.671 (§4.3). α1 = β is imposed, not fitted, following Muennighoff et al.
- [V] **Data-limited arm:** with `N_nv = 302M` fixed and V ∈ {8K, 10K, 16K, 24K, 32K, 48K}, the optimal V falls 16K → 10K when data is the bottleneck. The authors read this as "a mechanism to prevent over-fitting" (§5, Fig. 7). With excess data it rises 16K → 24K.
- [P] "Data-constrained" here means **fewer training characters at a fixed N_nv (under-training)**, not repeated epochs. No multi-epoch run appears in the paper (§5, Fig. 7). The 16K → 10K direction is therefore evidence about data scarcity, not about repetition tolerance.
- [V] Vocabulary parameters are counted as `V·d` rather than `2V·d`, because FLOPs sit mainly in the output layer (§2.2, footnote 1). Whether the embeddings were tied is **not stated** anywhere I could find. [P]
- [P] The embedding width `d` is a step function of `N_nv`: d = 512 for N_nv ≤ 50M and d = 768 for 50–200M (Table 5). This follows Kaplan's claim that depth/width shape matters little (§A.7.2). Depth/width was therefore **not** varied jointly with V.
- [V] Tokens per character is modelled as `f(V) = a·log²V + b·logV + c`, fitted on 25 BPE tokenizers from 1K to 1024K on SlimPajama (a = 0.0064, b = −0.1581, c = 1.2047) (§2.2, §A.8). The quadratic turns up above ~218K, so V is clipped at 200K (§A.9).
- [V] A single mid-size V = 16384 fixes the data/FLOP budget for each `N_nv` family (§A.7.1).
- [V] `L_u` correlates with bits-per-character at ρ = 0.9888 (§A.5). Raw LM loss correlates with downstream accuracy in the *wrong* direction across V, because larger-V models have higher raw loss (§A.10, Fig. 13). **For Q4: raw per-token loss/NELBO is not comparable across tokenizers.**
- [V] Headline downstream result: at a 2.3e21-FLOP over-trained budget, moving from 32K to 43K lifts ARC-C from 29.1 to 32.0 (Abstract, Table 3). Across the three budgets the 7-task averages move +0.6 (48.5 vs 47.9), +0.7 (43.9 vs 43.2) and +1.3 (51.6 vs 50.3) (Tables 2–3).
- [V] In the under-trained arm (2.8e20 FLOPs) the predicted optimum is **smaller** than 32K (V_opt = 24K) (Table 3).
- [V] Approach 1 has no pre-training error bars "due to their computational cost". The stds reported in Tables 2–3 are the lighteval per-task standard errors (NeurIPS checklist §7).
- [V] Authors' mechanism (§1): a larger V improves fertility, but "the risk of under-fitting for rare tokens increases with larger vocabulary sizes, especially in the data-constrained regime".

## Verified quotes
> "models ranging from 33M to 3B parameters on up to 500B characters with various"

> "Results and Usage In Figure 5, we display the fitted power laws: Nnv = 0.08 ∗ C 0.50 , Nv ="

> "0.20∗C 0.42 and H = 6.42∗C 0.50 , where C is the FLOPs budget.The low RMSE and high R2 values"

> "γ = 0.42/0.50 = 0.84 < 1. We hypothesize the reason is that: once a sufficiently rich embedding"

> "where the scaling proportion γ = 0.83 after our fitting. Consistent with the observation in Approach"

> "A1 = 1.831, A2 = 0.196, B = 2.124, E = 5.533, α1 = β = 0.447, α2 = 0.671. The detailed"

> "parameters fixed. The choices of vocabulary size are 8K, 10K, 16K, 24K, 32K and 48K. Taking"

> "Nnv = 302M as an example, when available data is the bottleneck, the optimal vocabulary size"

> "decreases empirically, i.e. 16K → 10K. This is a mechanism to prevent over-fitting. Conversely,"

> "paper, for clarity and analytical simplicity, we employ V d rather than 2V d to represent the vocabulary parameters."

> "By fitting several tokenizers with V ranging from 1K to 1024K, we obtain a = 0.0064, b = −0.1581"

> "FLOP budget. We use the middle-sized V of 16384 to determine the number of training characters"

> "The high correlation coefficient (ρ = 0.9888) and low error (e = 0.0683) indicate a strong linear"

> "32K to 43K, we improve performance on ARC-Challenge from 29.1 to 32.0 with"

> "V =32K 0.10B 128.5B 509.1B 29.1±1.3 53.5±1.0 53.0±0.5 33.0±2.1 52.0±1.4 72.0±1.1 59.5±0.9"

> "V opt =43K 0.14B 127.0B 517.5B 32.0±1.4 54.7±1.0 54.1±0.5 33.0±2.1 52.8±1.4 72.6±1.0 61.9±0.9"

> "V =32K 0.10B 15.7B 62.2B 23.6±1.2 40.8±1.0 34.4±0.5 29.0±2.0 49.7±1.4 64.9±1.1 59.8±0.9"

> "V opt =24K 0.08B 15.8B 60.8B 24.2±1.3 42.2±1.0 36.0±0.5 28.6±2.0 50.0±1.4 64.9±1.1 61.5±0.9"

> "do not provide error bars due to their computational cost. Specifically, our variables are"

> "under-fitting for rare tokens increases with larger vocabulary sizes, especially in the data-constrained"

> "We have shown that our predictions hold for models with up to three billion parameters (§5). However,"

## Methods and evidence
- Data / setting: SlimPajama (English web mix), uniformly sampled. Llama architecture, BPE tokenizers, sequence length 2048, global batch 512, max LR 4e-4 decaying to 4e-5, AdamW, bf16. Single pass: 4.3B characters for the 33M family, 509B for 2.87B (Table 4).
- Scale range: `N_nv` 33M–2.87B; V 4K–96K in the fits (and 1K–1024K for `f(V)` only); compute from ~1e18 up to 2.3e21 FLOPs for the validation runs. At N_nv = 33M, d = 512, 8 layers, 8 heads.
- Baselines: V = 32K (Llama-2 convention) in the 3B validation runs.
- Evaluation: held-out SlimPajama validation `L_u`. Seven zero-shot tasks via lighteval for the 3B runs. One run per configuration, IsoFLOP points partly **interpolated** (§A.7.4).
- Artifacts: code (github.com/sail-sg/scaling-with-vocab) and an HF demo.

## Limitations and caveats
- **Abstract vs table.** "Adopting our predicted optimal vocabulary size consistently improves downstream performance." The 7-task *average* does improve in all three budgets, but by only +0.6/+0.7/+1.3 points, and per task the gains mostly sit inside the reported ±1–2 standard errors. In the under-trained arm OBQA goes the other way (29.0 → 28.6). The ARC-C 29.1 → 32.0 headline is the largest single-task gain picked from 7 tasks × 3 budgets, with n = 1 model per arm. Hence `claims_exceed_evidence=true` (mild).
- The Llama2-70B "should have been at least 216K" is an extrapolation ~25× beyond the largest trained model. The authors concede validation reaches only 3B (§B.2).
- IsoFLOP points are interpolated rather than all trained. The fits have no seed variance.
- Evaluation context is matched in **tokens**, not bytes/characters. [[limisiewicz2026compute]] Appendix E argues this favours high-compression (large-V) tokenizers, because later positions are easier. [P, from that paper]
- The width `d` is fixed per `N_nv` bucket, so V is the only geometry knob. Tied vs untied embeddings is not discussed. The `V·d` (not `2V·d`) accounting means the paper never asks what an input table costs as a separate question.
- The data-limited arm is single-epoch under-training at one `N_nv` (302M), not multi-epoch repetition. It does not transfer directly to a ~100-epoch regime.
- English web text only. Nothing on code or formal languages.
- **Application note (not a finding of the paper):** SCMD's pilot sits at N_nv ≈ 39M with d ≈ 512 [d: 0.178 × 47.0M / 16384 ≈ 511], the same geometry as this paper's 33M family. It trains ~2.1B token-passes (21M × 100), roughly 6e17 FLOPs [d: 6 × 47e6 × 2.1e9], which is below the paper's smallest budget. The only arm that speaks to that regime is the data-limited one, and it points to a *smaller* V (10K at 302M).

## Contradictions and tensions
- [[limisiewicz2026compute]] — contested reading. Tao varies V, which moves **both** compression and the embedding/softmax cost, and finds the optimal V (and so the compression) grows with compute. Limisiewicz holds vocabulary cost ~fixed (BLT, masked BPE, SuperBPE) and varies bytes/token alone. It finds the compute-optimal compression T\* ≈ 4 bytes/token, falling slowly with compute (3.69 at 1e20 → 3.33 at 2e21). Its Appendix E blames the gap on (i) tao coupling compression to embedding cost, so small budgets prefer small V to save embedding FLOPs, (ii) BPE's narrow compression range (T ∈ [3, 4.5]), and (iii) token-matched rather than byte-matched eval context. **Precise resolution:** tao's result is about the optimal *vocabulary size under BPE, embedding cost included*. Limisiewicz's is about the optimal *bytes-per-token at fixed embedding cost*. They conflict only if "larger V ⇒ higher compression is what helps". Limisiewicz's masked-vocabulary result (90% masked BPE slightly beats full BPE at the largest budget) says compression is not what helps at scale. Both agree that at *small* compute a smaller V is preferred.
- [[takase2024large]] — at 680M internal params, 5K → 500K Unigram vocabularies improve monotonically, even at 10B tokens. That sits in tension with tao's finding that a data-scarce 302M model prefers 10K. The settings differ (Unigram vs BPE, raw downstream accuracy vs `L_u`, no IsoFLOP control in takase).
- [[huang2025over]] builds on tao but splits the question: input vocabulary scaling helps at every size, while a large *output* vocabulary hurts small models. Tao's `V·d` counts only the output side.
- [[chung2025exploiting]] (App. E) and [[tang2024pangu]]: at *fixed total* parameters in small models (~120M; ~1B), a larger vocabulary can hurt. That is consistent with tao's small-budget / data-scarce preference for smaller V. Both of those notes name rare-token under-fitting, tao's own stated mechanism.
- [[dagan2024getting]]: on code at 1.5B, vocabularies of 32k–256k made no measurable pass@1 difference (fine-tuning after a swap). The downstream sensitivity to V is weaker than tao's framing implies, at least on code.
- [[gowda2020finding]] (round 2): **independent corroboration** of tao's data-limited arm from NMT (encoder-decoder, ~60M-class, BLEU, single seed). The optimal V rises with data. Below ~1.3M sentences (≲30M tokens) the BLEU peak is at ≤ 8K–16K, and only ~110M-token sets peak at 32K+. Same named mechanism (rare-class under-training). This strengthens the 'smaller V when data are scarce' reading, still without seeds or repeated data.

## Open questions
- Does the 16K → 10K data-scarcity shift persist, or strengthen, under repeated epochs rather than fewer characters?
- How does γ behave below N_nv = 33M, and for tied embeddings where input and output share the `V·d` table?
- Would the conclusions survive byte-matched evaluation (limisiewicz's critique)?
- For a code/formal-language corpus, the `f(V)` curve differs (Lean ms16k is 3.82 chars/token on the holdout). Does the optimum move?

## Leads for next round
- term: unigram-normalized perplexity; vocabulary-insensitive loss; bits-per-character; IsoFLOP; tokens-characters ratio f(V); "data-constrained" vs "over-trained" vocabulary optimum
- cited: [54] Roh et al. 2020 "Unigram-normalized perplexity as a language model performance measure with different vocabulary sizes"; [18] Dagan et al. 2024 (`dagan2024getting`, in KB); [44] Muennighoff et al. 2023 data-constrained scaling; [80] Xue et al. 2024 "To repeat or not to repeat"; [35] Liao et al. 2021 low-frequency embeddings; [19] Dou et al. 2024 Sailor (vocab expansion degradation); [57] Sardana & Frankle 2023 inference-aware scaling; [54]/[63] Takahashi & Tanaka-Ishii 2017
- author: Qian Liu, Longxu Dou (Sea AI Lab); Niklas Muennighoff
- follow-up: replications or critiques of "scaling laws with vocabulary" at <100M params or multi-epoch; `yu2025scaling` (vocabulary curriculum) and `yu2025scalinga` (scaling embedding layers) are already KB candidates
