# limisiewicz2026compute — Compute Optimal Tokenization

Tomasz Limisiewicz, Artidoro Pagnoni, Srini Iyer, Mike Lewis, Sachin Mehta, Alisa Liu, Margaret Li, Gargi Ghosh, Luke Zettlemoyer (FAIR at Meta, University of Washington)
arXiv preprint 2026 (v2, 26 May 2026) · arXiv:2605.01188 · `pdf/limisiewicz2026compute.pdf`

**Tier: T3** — an unreviewed preprint, but a very large and careful study: 988 BLT runs plus 320 subword runs, IsoFLOP grids, CIs from a numeric Hessian, released code, and a group with a track record in tokenization/BLT. It stays at T3 for three reasons: it is a preprint, there is one LR setting across all budgets (conceded), and the headline "decreases with compute" rests on a slow trend.
**Relevance: 3** — Q2 (compute-optimal data unit and compression vs compute) and Q4 (compression is non-monotone in quality; BPB matched on bytes). It is the direct counterweight to [[tao2024scaling]].
**Read:** full text, including Appendices A–F (figure data partly garbled by pdftotext; tables read where legible).

## Summary
The paper asks how the granularity of tokens (compression rate T = bytes/token) interacts with compute-optimal scaling. BLT latent tokenization lets it set T in {1, 2, 4, 6, 8, 12} while the vocabulary/embedding cost stays roughly fixed. It then repeats the analysis with subword models: character-level, BPE, BPE with 75%/90% of the vocabulary masked, and SuperBPE. **Scaling Law I:** the compute-optimal data-to-parameter ratio is constant in **bytes** (ρ\* ≈ 60 bytes/param for English), not in tokens. **Scaling Law II:** at each budget there is an optimal compression rate T\* ≈ 4 bytes/token that *slowly decreases* with compute, and loss rises on both sides of it. Masking 90% of the BPE vocabulary (lower compression, same embedding FLOPs) slightly beats full BPE at the largest budgets. The optimal T and ρ are language-specific and track cross-lingual byte parity.

## Key points
- [V] 988 BLT and 320 subword-tokenized models were trained, 50M to 6.7B parameters, from 4B to 1.1T bytes (§2.2). The compute range is 5e18 to 2e21 FLOPs (§2.2).
- [V] Scaling Law I (BLT): B0 = 17.5, N0 = 9.5e−3, α = 0.465, β = 0.471. Both are close to 0.5, so the optimal bytes-per-parameter is ~constant across compute *and* compression (§3.2, Finding 1). For English, "ρ⋆ ≈ 60" (§6.1).
- [V] Scaling Law I (subword): B0 = 2.8, N0 = 59e−3, α = 0.501, β = 0.446 (§4.1). This is consistent with BLT (Table 1, which gives 95% CIs only for the subword fit).
- [V] The loss minimum over compression is at T\* ≈ 4 and rises on both sides (§3.4). The fitted T\* is 3.69 at C = 1e20 and 3.33 at C = 2e21 (§3.4, Finding 2). That is a ~10% fall over a 20× compute range.
- [V] Subword arm: character T = 1.01 (V = 148,000); Llama-3 BPE T = 4.57 (V ≈ 126K); masked BPE T = 4.16 / 3.71 (75% / 90% masked, FLOPs still counted at full V); SuperBPE T = 6.16 (V = 200K) (§2.1).
- [V] "Strikingly, a model with 90% of the BPE vocabulary masked performs slightly better than standard BPE in our largest runs" (§7).
- [V] Loss sensitivity: near T\* the loss barely changes. Far from it, BPB worsens by up to 0.2 (subword) and 0.1 (latent) (App. B.4, Fig. 16).
- [V] Evaluation is BPB on C4 validation, with context **matched in bytes** (8192 bytes per example) (§2.2).
- [V] **Appendix E is the paper's own reconciliation with tao:** tao controls compression through V and so couples it to embedding size, which "leads to a preference for smaller vocabularies at low compute and parameter budgets". BPE covers only T ∈ [3, 4.5]. And token-matched eval context favours high compression because "early bytes are harder than later bytes" (App. E).
- [V] At inference-compute-matched cost, a 3.3B T = 4 model beats a 6.7B T = 8 model on HellaSwag (74.1% vs 68.2%) (§3.5).
- [P] Multilingual (BLT, C = 1e20): ρ\* and T\* both vary with language and correlate with FLORES byte parity. Popular multilingual tokenizers over-compress high-resource languages and under-compress low-resource ones (§5, Table 3, Fig. 15).
- [V] Conceded: one LR schedule for every budget, with no per-budget tuning (§7.2).
- [V] Code is named only as future work ("vision, speech, and code") (§7.1). **No code or formal-language data is used.**
- [P] All training is single-pass on DCLM (English). **No multi-epoch / data-constrained regime is studied.**

## Verified quotes
> "bytes of text per token), affects scaling trends. We train 988 latent tokenized models (BLT) ranging"

> "we train 988 latently and 320 subword tokenized models with sizes from 50M to 6.7B parameters on training"

> "We train models under compute budgets (C) expressed in FLOPs, ranging from 5 × 1018 to 2 × 1021 FLOPs."

> "B0 = 17.5, N0 = 9.5 × 10−3 , α = 0.465, β = 0.471. Crucially, both the values of α and β are close to 0.5,"

> "The Scaling Law I fit shows results close to the latent tokenization case: B0 = 2.8, N0 = 59 × 10−3 , α = 0.501,"

> "byte-per-parameter ratio: ρ⋆ ≈ 60 (for English data)."

> "compression rate T and L⋆ is non-monotonic. Specifically, the loss obtains a minimum for T ⋆ ≈ 4 and rises"

> "e.g. T ⋆ = 3.69 for C = 1020 and T ⋆ = 3.33 for C = 2 × 1021 . This allows us to answer the second research"

> "tokenization algorithms. Specifically: character tokenization (T = 1.01, V = 148, 000) the BPE tokenizer of"

> "with 75% and 90% of vocabulary masked, obtaining compression rates of T = 4.16 and T = 3.71 respectively."

> "of the BPE vocabulary masked performs slightly better than standard BPE in our largest runs (even though"

> "rate close to optimal has minimal impact on loss, yet diverging further from the optimum can cause up to 0.2"

> "and 0.1 deterioration in test BPB for subword and latent tokenized models respectively."

> "evaluation example, we fix context to contain the same number of 8192 bytes (e.g., with compression rate"

> "increase with model scale. Meanwhile, we observe that the compute optimal compression rate does not"

> "size, which affects the size of the embedding layer. This leads to a preference for smaller vocabularies at"

> "low compute and parameter budgets, so the FLOPs saved in embedding layers can be used for significantly"

> "Considered compression range BPE achieves a narrow compression rate range (by our estimates, T ∈ [3, 4.5]"

> "tokens). Because early bytes are harder than later bytes, matching validation context in tokens can favor"

> "former achieves higher score on the endtask accuracy (74.1% vs. 68.2%). We present further results for AI2"

> "not tune the learning rate for specific training budgets or adapt any hyperparameters other than those named."

> "data compression to be equally relevant for other modalities, such as vision, speech, and code. Currently,"

## Methods and evidence
- Data / setting: DCLM (plain English) for training, C4 validation for BPB, FineWeb-2 for the five other languages plus an inflated "English ×2". Llama-3-style global model with width and depth scaled 1:1. BLT without hash n-gram embeddings. Batch 2M bytes, LR 4e-4, AdamW, WSD schedule. Exact FLOP counting.
- Scale range: 50M–6.7B params; 5e18–2e21 FLOPs; 4B–1.1T bytes; T from 1 to 12 bytes/token; subword V from 126K to 200K (character V = 148K, likely a multilingual-character inventory; not explained further).
- Baselines: the Llama-3 BPE tokenizer (T = 4.57) as the "popular" reference point; SuperBPE; character level.
- Evaluation: IsoFLOP parabolas (2D per T and 3D joint), two-stage power-law fits with multiple inits, 95% CIs by numeric Hessian (App. B.5). BPB on held-out C4. HellaSwag/ARC for the inference analysis. One training run per grid point (no seed variance reported).
- Artifacts: code at github.com/facebookresearch/compute-optimal-tokenization, plus a blog post.

## Limitations and caveats
- **Abstract vs evidence.** "The optimal compression rate … decreases with compute" is supported, but the effect is small (3.69 → 3.33 over 20× compute). App. E states it more cautiously: T\* "does not increase with model scale". The subword T0/δ parameters have wide CIs in Table 1 (e.g. L0 CI [171, 6896]). Also "7B" in the abstract vs "6.7B" in §2.2 (trivial). I do not set `claims_exceed_evidence`, since the text does not overstate the table, but the trend's magnitude should be quoted with the numbers, not as a slogan.
- The subword arm is confounded. Its five tokenizers differ in algorithm *and* V (148K / 126K / 200K), and the masked-vocabulary models still pay full-V embedding FLOPs, so the subword results do not isolate V from compression the way BLT does.
- The fixed LR across budgets is conceded (§7.2). The compute optimum could shift with LR tuning.
- Everything is single-epoch. Nothing tells us how compression interacts with repeated data. That is the regime that matters for small-corpus training.
- The smallest budget (5e18) is still ~10× above a 47M model × 2.1B token-passes (~6e17 FLOPs [d]). The ≥50M models here are not "small-model" evidence in the <200M-parameter sense of Q3.
- No code/formal-language evaluation. Whether "≈ 4 bytes/token optimal" transfers to Lean (ms16k gives 3.82 chars/token on SCMD's holdout) is unknown. The paper shows T\* is corpus- and language-dependent (tracks parity), which argues *against* transferring the English number.
- The inference-cost analysis favours higher compression for deployment. The paper's "optimal" is training-compute-optimal only.

## Contradictions and tensions
- [[tao2024scaling]] — **resolved precisely by what each measures.** Tao: optimal *vocabulary size V* (BPE, embedding/softmax cost included, token-matched eval, single-pass SlimPajama) grows with compute, `N_v ∝ C^0.42`. Limisiewicz: optimal *compression rate T (bytes/token)* at ~fixed embedding cost (BLT; masked-V subword) is ~4 and slowly falls with compute. The two coincide only if "larger V is better because it compresses more", and this paper's masked-BPE result refutes that at its largest budgets. Tao's growth in V at scale is then attributable to (a) the embedding cost becoming negligible and (b) token-matched evaluation. Both papers agree on the low-compute end, where smaller vocabularies/lower embedding cost are preferred. They also share the Chinchilla-like 1:1 data:param scaling, once data is measured in characters (tao) or bytes (here).
- [[takase2024large]] reports monotone gains from 5K to 500K Unigram at 680M internal params, measured on downstream accuracy with no IsoFLOP control. Limisiewicz's App. E evaluation critique (context matched in tokens favours high compression) and its non-monotone T profile cut against reading takase as "bigger is always better".
- [[huang2025over]]: huge *input* n-gram vocabularies help at every size. That is compatible with this paper, because Over-Encoding does not change the model's sequence compression (the sequence stays at the base-tokenizer granularity). It adds input capacity, not compression.
- Related KB entries (not yet read by me): `liu2025superbpe` (the SuperBPE BPB-vs-downstream divergence this paper cites), `schmidt2024tokenization` ("higher compression is not inherently beneficial"), `goldman2024unpacking` (compression ↔ downstream correlation).
- [[liu2025superbpe]]: SuperBPE (T ≈ 6.16) gives worse BPB than BPE but better downstream accuracy at 8B. Limisiewicz cites this as agreement on BPB, but the downstream divergence means "compute-optimal compression" by BPB need not be downstream-optimal (a Q4 tension).
- [[schmidt2024tokenization]]: agrees that higher compression is not inherently beneficial (weak CTC–accuracy correlation at 350M).

## Open questions
- Does T\* move under multi-epoch training on a fixed small corpus? Repetition could favour lower compression (more tokens per byte = more gradient steps per byte) or higher.
- For code/formal text with very repetitive identifiers, where is T\*? The paper's parity result suggests measuring it per corpus.
- How much of the masked-BPE gain is the "more tokens = more inference compute per byte" effect the authors hypothesise, versus rare-token undertraining in the full vocabulary?

## Leads for next round
- term: compression rate (bytes per token); bytes-per-parameter ratio ρ\*; latent tokenization; entropy patching; byte parity; vocabulary masking; BPB with byte-matched context
- cited: Pagnoni et al. 2025 BLT (Byte Latent Transformer); Liu et al. 2025 SuperBPE (`liu2025superbpe`); Schmidt et al. 2024 (`schmidt2024tokenization`); Goldman et al. 2024 (`goldman2024unpacking`); Gallé 2019 "Investigating the effectiveness of BPE: the power of shorter sequences"; Rust et al. 2021; Petrov et al. 2023 (tokenization parity); Li, Kudugunta & Zettlemoyer 2025 "(Mis)fitting scaling laws"; Pearce & Song 2024 (`pearce2024reconciling`) and Porian et al. 2024 (embedding-inclusion as a source of Kaplan/Chinchilla divergence); Yang et al. 2025 "Scaling laws for code: every programming language matters"; Provilkov et al. 2020 BPE-dropout; Hwang, Wang & Gu 2025 dynamic chunking (H-Net)
- author: Tomasz Limisiewicz; Artidoro Pagnoni; Luke Zettlemoyer; Alisa Liu
