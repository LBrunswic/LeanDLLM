# huang2025over — Over-Tokenized Transformer: Vocabulary is Generally Worth Scaling

Hongzhi Huang, Defa Zhu, Banggu Wu, Yutao Zeng, Ya Wang, Qiyang Min, Xun Zhou (ByteDance Seed)
ICML 2025 (PMLR 267; the text carries the "Proceedings of the 42nd International Conference on Machine Learning" footer) · arXiv:2501.16975 · `pdf/huang2025over.pdf`

**Tier: T2** — peer-reviewed at ICML. The ablations are extensive and controlled (the same embedding-parameter budget across configurations), and the throughput and inference overhead are measured. Against that: every run is single-seed, the headline claims rest mostly on *training* loss, and the abstract's "no additional cost" is looser than the measured overhead (see Limitations). Not independently replicated.
**Relevance: 2** — Q3 (it separates input embedding from output softmax, and shows a large output vocabulary hurts small models while a large input vocabulary helps at every size). Also Q2 (log-linear loss in input-vocabulary size). Its natural-language scale (151M–7B, 400B–1T tokens) is far above SCMD's, but a small-model, multi-epoch synthetic arm (CFG, 2.4M/85M, 10 epochs) speaks directly to Q3.
**Read:** full text, including Appendices A–C.

## Summary
The paper argues that "vocabulary size" should be split into the input (embedding) vocabulary and the output (unembedding) vocabulary, because they cost and behave differently. A synthetic CFG study (GPT-2 at 2.4M and 85M, 12 layers) finds that a 3-gram *input* helps both sizes, while a 3-gram *output* (or tokenizer) helps the larger model and hurts the smaller one. For real LMs they propose Over-Encoding (OE). The input embedding becomes the sum of 1-, 2- and 3-gram embeddings from hashed (modulo-m) tables of up to m = 12.8M rows, sliced into low-rank pieces, while the output vocabulary stays at the base tokenizer. On OLMo2 (151M/400M/1B dense) and OLMoE (1.3B/7B MoE), OE lowers training loss. The 400M+OE-12.8M model matches the 1B baseline's training loss, and loss falls log-linearly in m. Over-Decoding via MTP helps only with OE plugged in.

## Key points
- [V] Published at ICML 2025 (PMLR 267) (front matter).
- [V] CFG synthetic: "3-gram improves larger (85M parameters) models but harms smaller (2.4M parameters) ones" (Fig. 2). "The large input vocabulary is always positive while the large output vocabulary can be negative for smaller models" (§3.1).
- [V] The CFG models train for 10 epochs on a fixed 20M-sentence set (App. B.2). This is the only multi-epoch evidence in the paper. [P] The smaller model has hidden size 128 and the larger 768, both with 12 layers (App. B.2).
- [V] Log-linear fit on OLMoE-1.3B at 500B tokens: L = 2.6754 − 0.0256 × log10 m, i.e. "for every 4× increase in m, the training loss decreases by 0.015" (§4.2, Fig. 5). **This is training loss, for n = 2 and k = 1.**
- [V] The 400M OE-12.8M model matches the training loss of a baseline "2.5 times larger" (1B) (§4.1, Fig. 1).
- [V] On OLMo2-1B, OE's training-loss gain is 0.12 at 400B tokens and 0.14 at 1T. Convergence is "5.7× speedup" on training loss (§4.1, Fig. 4).
- [V] OLMoE-1.3B (260M active parameters): training loss 2.554 → 2.472 (−0.082), downstream average 0.510 → 0.524 (+0.014). OLMoE-7B: downstream +0.007 (Table 1). The OE embedding table is 13.1B parameters on the 1.3B model (Table 1).
- [V] Held-out C4 eval loss on OLMoE-1.3B: 2.924 → 2.862 (−0.062), smaller than the training-loss gain of −0.082 (Table 2, first vs last row).
- [V] The downstream gain "diminishes" at 7B MoE, which the authors hypothesise is overlap with MoE sparsity (§4.1).
- [V] "The larger vocabulary size requires longer" training until the gains converge. The model "needs to be sufficiently trained to capture these patterns" (§4.2, Fig. 9). [P] The CFG appendix notes the same "slow-start" of large input vocabularies (App. B.2).
- [V] Measured training throughput: −4.63% (OLMoE-1.3B, 32×A100) and −8.3% (OLMoE-7B, 64×A100) (Table 6). With their sharding, "less than 5%" on FSDP; without it, 25% slowdown and OOM beyond m = 5e6 (§3.3).
- [V] The 1-gram part of OE stays consistent with "tied weight" design, i.e. the output head can remain tied to the base 1-gram table (§3.2).
- [P] Hashing m to a multiple of V increases collisions and erodes the gain. Choose m coprime with V (§4.2, Table 4). Dropping the 1-gram table and keeping only 2-grams *hurts* (Table 3).
- [V] MTP alone gives nothing at OLMoE-1.3B scale ("Limited by model capacity") and helps only when combined with OE (OT-12.8M, +0.013 downstream over OE) (§4.3, Table 5).

## Verified quotes
> "Proceedings of the 42 nd International Conference on Machine"

> "tokenizers, showing that 3-gram improves larger (85M parameters) models but harms smaller (2.4M parameters) ones."

> "input vocabulary is always positive while the large output"

> "vocabulary can be negative for smaller models. We hypothesize that the difference lies in their respective roles: the"

> "The models are trained with cosine learning rate scheduler for 10 epoch. To evaluate model performance, we 10,000 sample"

> "Figure 5: Log-linear relationship is observed between vocabulary size m and training loss L, i.e. L = 2.6754 −"

> "0.0256 × log10 m. The values are collected with 500B tokens’ training on OLMoE-1.3B models."

> "training loss decreases by 0.015. Finally, we extracted the"

> "is 2.5 times larger in model scale (comparing the 400M OE"

> "improvement of 0.12 at 400B tokens that expands to 0.14"

> "at 1T tokens. From the perspective of convergence acceleration, training loss achieves a remarkable 5.7× speedup."

> "OLMoE-1.3B refers to a model with 260M active parameters and a total of 1.3B parameters, while OLMoE-7B refers"

> "2.472 -0.082"

> "0.524 +0.014"

> "0.608 +0.007"

> "2.554 12.864 2.924 18.625"

> "(x(−i) ) 2.472 11.854 2.862 17.494"

> "performance improvement of OE diminishes. We hypothesize that this reduction is related to the sparse parameters"

> "V + m. It is worth noting that the model needs to be sufficiently trained to capture these patterns. Figure 9 shows the"

> "training loss and loss diff curves in the vocabulary size scaling experiments. The larger vocabulary size requires longer"

> "1.155 -4.63%"

> "0.453 -8.3%"

> "throughput by less than 5%. In contrast, without this optimization, FSDP experiences a 25% slowdown and easily runs out of memory for vocabulary sizes exceeding"

> "where the 1-gram embedding EV ×d (x(−1) ) is implemented"

> "Results are shown in Table 5. Limited by model capacity, MTP shows no improvement, as well as its stronger"

> "we achieve performance comparable to doublesized baselines with no additional cost. Our findings highlight the importance of tokenization in"

## Methods and evidence
- Data / setting: the OLMo2 and OLMoE training recipes (their open data mixes). Base tokenizers V = 100,278 (OLMo2) and V = 50,280 (OLMoE). Plus a CFG (cfg3f from Allen-Zhu & Li) synthetic with a 3-symbol alphabet and sequences up to 729.
- Scale range: dense 151M/400M (400B tokens) and 1B (1T tokens); MoE 1.3B total/260M active and 7B total/1.3B active (500B tokens); input tables m from 20K to 12.8M (36M in-house); CFG at 2.4M/85M parameters for 10 epochs over 20M sentences. Ablations at 50B tokens for weak variants.
- Baselines: the unmodified OLMo2/OLMoE; MTP and MTP-DS; the vocabulary-size scan against the base tokenizer.
- Evaluation: training loss/PPL, C4 eval loss/PPL, and five "stable" zero-shot tasks (MMLU-Var, HellaSwag, ARC-C/E, PIQA), chosen because others were volatile (§4). Single run per configuration; curves smoothed by EMA.
- Artifacts: PyTorch-style pseudocode in the appendix. No released weights or code mentioned in the text.

## Limitations and caveats
- **Abstract vs tables.** "comparable to double-sized baselines with no additional cost". (a) The comparison is on *training* loss (Fig. 1). Held-out eval-loss gains are smaller (−0.062 vs −0.082 on OLMoE-1.3B) and downstream gains are +0.014/+0.007. (b) "No additional cost" is FLOPs-only (<0.5% per Table 8). Measured training throughput drops 4.6–8.3%, and the model carries a 13.1B–26.3B-parameter embedding table that needs custom sharding or CPU offload. (c) "Regardless of model size" is shown for input vocabularies at 151M–7B plus the 2.4M CFG model. So `claims_exceed_evidence=true`.
- The log-linear law is fitted on one model (OLMoE-1.3B) with one n-gram configuration, at one token budget, on training loss.
- Every result is single-seed, and the downstream task set was pre-filtered for stability, which is a mild selection risk.
- The gains need long training ("slow start"). In a small-corpus, multi-epoch regime, a hashed n-gram table of millions of rows would see each row far less often. The paper offers no evidence either way outside the synthetic CFG (which has only 3^n n-grams, so no hashing).
- The CFG "output vocabulary hurts small models" result is a synthetic 3-symbol grammar. Transfer to real subword vocabularies at <200M is plausible but untested here.
- Nothing on code or formal languages.

## Contradictions and tensions
- [[tao2024scaling]] — tao counts vocabulary cost as `V·d` on the output side and finds a finite optimum that grows with compute. Huang argues the input and output should be scaled separately. The input side keeps paying off log-linearly (no optimum observed up to 12.8M), while the output side is what penalises small models. That is consistent with tao's small-compute preference for small V, if that preference is driven by softmax cost and output-side under-fitting.
- [[limisiewicz2026compute]] — no direct conflict. OE adds input capacity without changing the sequence compression, whereas limisiewicz varies compression at fixed embedding cost. Together they suggest that "vocabulary size" confounds three knobs: compression, input capacity and output granularity.
- [[takase2024large]] — takase's App. D says extra embedding *parameters* (a factorised wider table at 5k) do not help. Huang says extra *n-gram input rows* do help. These are compatible: huang's gain comes from new contextual (n-gram) identities, not from parameter count per se. Huang's C-3 ablation (one table, larger m, smaller d) also underperforms the sliced multi-table design.
- [[chung2025exploiting]]: its App. E reversal (a larger V hurts at fixed total params, ~120M) is named in that note as possibly explained by huang's output-vocabulary penalty for small models.
- (round 2) [[yu2025scalinga]] (NeurIPS 2025, Google) independently reproduces the direction of this paper's input-side claim with a different mechanism: n-gram input embeddings produced by a separate transformer, not hashed tables. The output vocabulary stays fixed, and it beats OE-12.8M head-to-head on OLMo-1B (Table 1: 54.9 vs 54.4 average at 10M f-grams). Yu attributes OE's smaller gain to direct back-propagation into a large table (rare-row update sparsity: 97.6% vs 7.3% of rows get >100 updates at 32K vs 2M over 100M tokens). This moves the input/output-decoupling claim from single-group to two-group support, at ≥76M non-embedding params only.
- (round 3) [[hou2025actionpiece]] (ICML 2025) — a third domain consistent with input/output decoupling, at *small* scale and many epochs. A 40k merged vocabulary is used on the input side while decoder labels stay raw features (its App. H). Larger input vocabulary improves NDCG@10 monotonically up to 40k at 4.46M non-embedding params (Fig. 4). Enlarging the emitted semantic-ID vocabulary of the TIGER baseline (1k → 49k/66k) hurts (0.0225 → 0.0162/0.0194, Sports). The TIGER arm is confounded by ID length, so this is corroboration, not a clean test. It is the first non-synthetic point below ~76M non-embedding params in this line (huang's own 2.4M arm is a synthetic CFG).
- (round 3) [[godey2026lost]] (T3) supplies a candidate mechanism for the output-side penalty. Back-propagating through a rank-D head limits each logit update to rank ≤ 2D, while the logit-gradient error is near rank V−1. A synthetic 106M-non-embedding model at D=576 trains robustly at small V and fails at large V. That is consistent with a larger output vocabulary hurting small-d models; it is an explanation, not a replication of huang's arms.

## Open questions
- Does over-encoding help a <50M model trained ~100 epochs on ~20M tokens, where each hashed n-gram row gets few updates? Or does the slow-start dominate?
- With a pointer/copy head or a bidirectional (masked-diffusion) objective, does the input/output asymmetry hold? Masked diffusion predicts at masked positions whose input embedding is `[MASK]`, so input n-gram context comes only from unmasked neighbours.
- Would untying the output head from an enlarged input table change the small-model penalty on the output side?

## Leads for next round
- term: over-encoding; over-decoding; decoupled input/output vocabulary; hashed n-gram embeddings; multi-token prediction (MTP, MTP-DS); embedding parameters as a sparse scaling dimension
- cited: Allen-Zhu & Li 2024 "Physics of language models: Part 1" (CFG setup); Gloeckle et al. 2024 multi-token prediction; DeepSeek-V3 MTP; Roy et al. 2022 N-grammer; Huang et al. 2021 lookup-table recurrent LMs; Pagnoni et al. 2024 BLT (hash n-gram embeddings); Liu et al. 2024 ∞-gram; Fang et al. 2022 frequency-aware embedding cache
- follow-up: `yu2025scalinga` "Scaling Embedding Layers in Language Models" (in KB, candidate) is likely the direct successor/competitor (unread; check whether it reports small-model or data-constrained results)
- author: Hongzhi Huang, Defa Zhu (ByteDance Seed)
