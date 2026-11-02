# goldman2024unpacking — Unpacking Tokenization: Evaluating Text Compression and its Correlation with Model Performance

Omer Goldman, Avi Caciularu, Matan Eyal, Kris Cao, Idan Szpektor, Reut Tsarfaty (Bar-Ilan / Google Research / Google DeepMind)
Findings of ACL 2024 · doi:10.18653/v1/2024.findings-acl.134 · arXiv:2403.06265 (v2 read) · `pdf/goldman2024unpacking.pdf`

**Tier: T2** — peer-reviewed (Findings of ACL). It is a clean single-knob design: only the tokenizer's training support varies, at three model sizes, with 5 fine-tuning runs per cell and a Turkish replication. Against that: one pre-training run per cell, n = 6 points per correlation, and the knob confounds compression with vocabulary size (1k–32k) and with the amount of text seen (fixed token budget, which the authors concede in fn. 5). The abstract's "reliable intrinsic indicator" says more than a 6-point correlation driven by degenerate tokenizers can show.
**Relevance: 3** — Q4 directly (compression vs downstream at 10M–1B). Q1 (how much data a BPE tokenizer needs; rare words are where an under-supported tokenizer loses). Q3 indirectly (small models suffer more from poor tokenization).
**Read:** full text (§1–8, App. A)

## Summary
The paper argues that compression is a sensible intrinsic metric, treating a BPE compressor as a "0-gram" language model, and tests it empirically. It varies one thing: how many C4 documents the 32k BPE tokenizer is trained on (1M, 1k, 100, 10, 1, or none = characters). Six English tokenizers are paired with decoder-only models of 10M, 128M and 1B non-embedding parameters. The models are pre-trained on C4 with T5X span corruption for 200k steps × 512 × 1024 tokens and fine-tuned on QQP, MultiNLI, XSum and QG-QA. Less support gives longer texts (up to +121% for 1-doc and +323% for chars) and lower downstream scores. Pearson correlations between dev-set token count and performance are strongly negative (−0.71 to −0.996). They are stronger for generation than for classification and larger in effect size for the 10M model. The compression gap sits mostly in rare words, and so does the performance gap. A Turkish subset (3 tokenizers) shows the same trend.

## Key points
- [V] Compression degrades non-linearly with tokenizer support. 1K-doc is only +2% longer than 1M-doc, 100-doc +12%, 10-doc +62%, 1-doc +121%, and the character tokenizer +323% (Table 1).
- [V] The support manipulation also changes vocabulary size. The 32k cap is not reached with little data: 100-doc has 23k types, 10-doc 3.7k and 1-doc 1k (App. A). **Compression is therefore confounded with V.**
- [V] Token budget is fixed (200k steps, batch 512, 1024 tokens), so worse-compressing tokenizers see less text. The authors call this "another boon of well-compressing tokenizers" (App. A, fn. 5). **Compression is also confounded with data seen.**
- [V] Pearson correlation between dev-set length in tokens and performance: QQP −0.980/−0.971/−0.870 (1B/128m/10m); XSum/QG-QA columns −0.93 to −0.996; the weakest is −0.710 (a 10m classification cell, not significant). Significance needs |r| > 0.729 at n = 6 (§5.3, Table 4).
- [V] Spearman correlation with support is not significant for classification at 1B (QQP 0.714, MNLI 0.600; threshold 0.829) (§5.3, Table 3).
- [V] Within the well-supported regime, differences are small and non-monotone. At 1B, QQP F1 is 88.02 (1M), 87.38 (1K) and 88.30 (100-doc). At 128m, 1K-doc (82.29) beats 1M-doc (82.13) (Table 2). The correlation is carried by the 10-doc/1-doc/char arms.
- [P] Smaller models are hurt more (in relative generation performance) by poorly compressing tokenizers. The 10M model drops most (Fig. 1). The authors' explanation is that larger LMs can compensate (§5.3, Intro).
- [V] At 10m, the char tokenizer loses 7.6 QQP F1 against 1M-doc (71.65 → 64.01). At 1B it loses 4.9 (88.02 → 83.13) (Table 2).
- [P] Tokenizers agree on frequent words and diverge on rare words. The performance gap between tokenizers is concentrated in examples with rarer words. The authors call word frequency "a major confounding factor" linking compression and performance (§6, Figs. 3–5).
- [V] English words appearing ≥10^6 times in a 3M-document sample number 162 and cover 47% of word tokens. In Turkish, 71 such words cover 26% (§6).
- [P] Generation tasks are more tokenizer-sensitive than classification tasks, so the authors recommend evaluating tokenizers on generation (§5.3, §7).
- [P] Pre-training objective is T5X span corruption on a decoder-only model (App. A). This is a denoising objective, nearer to masked diffusion than plain next-token AR.

## Verified quotes
> "with tokenizers trained on a minimal amount of data having tokenized texts more than 60% longer compared to the best compressing tokenizer."

> "— +2% +12% +62% +121% +323%"

> "Specifically, for English, the vocabulary size of 100- DOC is 23k, of 10- DOC – 3.7k, and of 1- DOC – 1k."

> "on the span corruption task (Raffel et al., 2020) for 200k training steps, with a batch size of 512. Every training example was truncated to the maximal length of 1024 tokens."

> "The fixed example length in terms of tokens leads of course to differences in the amount of data seen by the models during training based on their tokenizers. We consider this as another boon of well-compressing tokenizers"

> "-0.980** -0.971** -0.870*"

> "-0.994** -0.988** -0.996**"

> "-0.974** -0.863* -0.710"

> "above 0.729 in absolute value. No numerical correlation could be computed for the Turkish results"

> "Note that due to the small sample size the correlation is statistically significant (α = 0.05) only for coefficients larger than 0.829."

> "0.714 0.943** 0.943**"

> "with the clear exception of classification tasks on the 1B model."

> "88.02±0.18 87.38±0.05 88.30±0.09 87.44±0.07 86.07±0.20 83.13±0.23"

> "82.13±0.14 82.29±0.06 81.75±0.28 80.14±0.19 78.71±0.19 76.27±0.23"

> "71.65±0.81 69.97±0.11 71.26±0.28 66.51±0.22 66.25±0.11 64.01±0.14"

> "Results are averaged over 5 finetues."

> "Our results also show that smaller models are especially vulnerable to poor tokenizations, with the smallest 10m parameter model suffering from more significant drops in performance compared to our largest 1B model."

> "It is thus highly probable that word frequency is a major confounding factor the connects compression with downstream performance."

> "at least 106 times in the sampled corpus, 162 in number, cover 47% of the words in the corpus."

> "only 71 words answer this criterion, covering 26% of the corpus."

> "The model sizes exclude the parameters dedicated to the embedding layer, as its size may differ across tokenizers."

> "suggesting that compression is a reliable intrinsic indicator of tokenization quality."

## Methods and evidence
- Data / setting: English C4 (and Turkish mC4) pre-training. The BPE tokenizers are trained on the first N documents of C4, capped at 32k. Decoder-only models of 10M/128M/1B **non-embedding** params, span-corruption objective (T5X), 200k steps × 512 × 1024 tokens (~105B tokens), single pass. Fine-tuning: 4k steps for classification, 20k for generation.
- Baselines: the 1M-doc tokenizer is the reference. No other tokenizer algorithms are compared (deliberately BPE-only).
- Evaluation: 4 English tasks; Turkish uses 3 tasks × 3 tokenizers. 5 fine-tuning runs per cell (± reported), but **one pre-training run per cell**. Correlations are over n = 6 tokenizers per size and task. No correlation is computed for Turkish (n = 3).
- Artifacts: none released that I could find in the text.

## Limitations and caveats
- Conceded: compute limits the replication, and Turkish coverage is partial (§8).
- Not conceded: compression is confounded with **vocabulary size** (1k–32k) and **text seen** (fixed token budget). The effect cannot be attributed to compression per se. It could equally be "a 1k-vocab tokenizer trained on one document is bad" or "the model saw 4× less text".
- Not conceded: the correlation's strength comes from degenerate tokenizers (10-doc, 1-doc, char). Across the realistic range (1K-doc to 1M-doc, a 2% length difference) outcomes are within noise and non-monotone. So the result says under-trained tokenizers hurt. It does not say that the better compressor among reasonable tokenizers is better. **The abstract's "reliable intrinsic indicator" exceeds the evidence** (`claims_exceed_evidence`).
- The "smaller models suffer more" claim rests on relative drops in Fig. 1 with no significance test. The 10M model also has the weakest classification correlations (−0.710, −0.870).
- Scale range validated: 10M–1B non-embedding params, ~105B tokens, single epoch, English and Turkish natural language, denoising pre-training. No code, no formal language, no repetition.

## Contradictions and tensions
- [[schmidt2024tokenization]]: apparent contradiction on Q4 (Schmidt: CTC weakly *positively* correlated with accuracy, r = 0.241 at 350M; Goldman: strong negative length–performance correlation). **Resolved by the manipulation, not the scale.** Schmidt varies algorithms and pre-tokenization among competent tokenizers at fixed V. Goldman degrades one tokenizer by starving it of data, which also shrinks V and the text seen. Both are consistent with "compression discriminates broken tokenizers from working ones, not among working ones". Schmidt's note already lists Goldman as a cited-but-not-in-KB tension. Mirrored there.
- [[lotz2025beyond]]: Lotz finds compression the most significant English-MC predictor at 2.7B but with small effects. Goldman finds the effect *larger* at small scale. The two agree in sign; neither isolates compression from V.
- [[dagan2024getting]]: on code, the best-compressing tokenizer (no pre-tokenization) is worse. Goldman's compression gains come from more tokenizer support, not from removing pre-tokenization, so they do not conflict. Goldman's result just does not cover the "over-merging" direction.
- [[chung2025exploiting]] and [[tao2024scaling]]: all three locate the tokenizer effect in the **rare-word tail**. Goldman: the performance gap sits in rare-word examples. Chung: large V raises rare-word loss. Tao: data scarcity pushes V down because of rare-token under-fitting. Goldman adds that an *under-trained* tokenizer over-fragments rare words. These are opposite failure directions on the same tail.
- **Plan row 2 ("If compression predicts quality at small scale, Q4's 'not a proxy' conclusion is scale-dependent"):** only partly. The effect of a bad tokenizer is larger at 10M than at 1B (supports scale-dependence of *sensitivity*). But the evidence that compression *predicts* quality comes from tokenizers trained on ≤10 documents with 1k–3.7k vocabularies. Among reasonable tokenizers (1K-doc vs 1M-doc) there is no ranking signal. **Q4's conclusion stands for choosing among competent tokenizers. It gains the qualifier that grossly under-compressing tokenizers are reliably worse, and more so for small models.**

## Open questions
- Would the correlation survive at matched V (e.g. forcing all arms to 1k) and matched text (byte-budgeted training)?
- Does the rare-word mechanism transfer to code identifiers or Lean names, whose frequency tail is heavier than English's?
- Tokenizer support saturates by ~1k C4 documents (+2% length). How does that translate to a domain corpus like Lean (plan row 8, `reddy2025how`)?

## Leads for next round
- term: tokenizer "support" (training-corpus size for the tokenizer); challenge sets of rare words for tokenizer evaluation; 0-gram view of compression.
- cited: Gallé 2019, "Investigating the effectiveness of BPE: the power of shorter sequences" (EMNLP-IJCNLP) — compression as intrinsic metric; Gutierrez-Vasques et al. 2023 (Computational Linguistics 49(4)) — BPE compression across languages; Bostrom & Durrett 2020 — BPE suboptimal for LM pretraining; Saleva & Lignos 2023 — randomly chosen BPE merges change little.
- author: Omer Goldman / Reut Tsarfaty (tokenization evaluation).
