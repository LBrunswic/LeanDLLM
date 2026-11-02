# zouhar2023tokenization — Tokenization and the Noiseless Channel

Vilém Zouhar, Clara Meister, Juan Luis Gastaldi, Li Du, Mrinmaya Sachan, Ryan Cotterell
ACL 2023 (Long, pp. 5184–5207 — venue per the bibliographies of cognetta2024two, schmidt2024tokenization and lotz2025beyond; the archived text is arXiv v1) · arXiv:2306.16842 · `pdf/zouhar2023tokenization.pdf`

**Tier: T2** — peer-reviewed at ACL 2023 and a standard reference point, but its central empirical claim is contested (adversarially by cognetta2024two, on natural LM tokenizers by schmidt2024tokenization), α was grid-searched on the same experiment it is reported on, and its own appendix replication (other language direction / metrics) is much weaker than the headline.
**Relevance: 3** — Q4 directly (is compression a valid proxy; proposes Rényi efficiency instead); Q2 marginally (vocab 2k–32k sweep in MT).
**Read:** full text (§1–7, Limitations, App. D, Table 2 in appendix)

## Summary
Frames tokenization as coding over a noiseless channel and defines tokenizer *efficiency* as the entropy of the unigram token distribution normalised by log|V|. Because Shannon entropy tolerates many very rare tokens, it generalises to Rényi entropy of order α (via Campbell's discounted code length), which with α>1 penalises very high-frequency tokens. The "compression principle" (Hyp. 5.1) states that for a suitable α Rényi efficiency predicts downstream performance. On En–De MT (1M CommonCrawl pairs, fairseq transformer_iwslt_de_en) with BPE at 2k–32k vocab and stochastic merge noise, Rényi efficiency at α=2.5 reaches Pearson 0.78 with BLEU while sequence length (the compression proxy) is −0.32 and not significant. A second experiment across BPE/Unigram/WordPiece/LZW/Morfessor shows tokenizer identity carries predictive power orthogonal to efficiency.

## Key points
- [V] Headline: Rényi efficiency (α=2.5) Pearson 0.78 (p<0.001) with BLEU vs −0.32 (p=0.118) for sequence length (Table 1, Fig. 2).
- [V] Full Table 1: percentile frequency 0.76, Shannon entropy 0.22, Shannon efficiency 0.56, Rényi entropy 0.49, Rényi efficiency 0.78 (Pearson) (Table 1).
- [V] Rényi efficiency and the best percentile-frequency predictor F0.03,0.83 correlate 0.96 with each other — "the same underlying effect"; percentile frequency is essentially as good (0.76 vs 0.78) (§6.1).
- [V] α was selected by grid search maximising Pearson correlation on half of the data (α*=2.5; γ1*=0.03, γ2*=0.83) (§6.1, Fig. 3).
- [P] Interpretation: best α>1 means very high-frequency tokens hurt most — not the rare-token tail that Gowda & May's 100-occurrence rule targets (§5, §6.1).
- [P] Experiment 2 (5 tokenizer families × tokenizer-training size 2k/8k/100k lines × vocab 4k/8k/16k): Rényi efficiency predicts held-out BLEU better than tokenizer family, but the two are orthogonal — "additional qualities" exist that efficiency misses (§6.2, Fig. 5).
- [P] Appendix Table 2 (variance explained, only 3 MT seeds): for En→De BLEU Rényi efficiency explains 53% vs percentile freq 9%; but for Cs→En percentile frequency beats Rényi efficiency on all four metrics (e.g. BLEURT 86% vs 17%) and sequence length explains 51% of BLEURT. Read from a pdftotext-scrambled table; column assignment is my reconstruction (App. Table 2).
- [V] Cost: 270 MT models for Exp. 1 and 225 for Exp. 2, ~800 GPU-days (App. D).
- [P] Simplifying assumption Cov(L_enc, L)=0 is used throughout; authors say it is "negative and small" from preliminary results (§6).

## Verified quotes
> "In machine translation, we find that across multiple tokenizers, the Rényi entropy with α = 2.5 has a very strong correlation with B LEU: 0.78 in comparison to just −0.32 for compressed length."

> "Sequence len. −0.32 (=0.118) −0.24 (=0.239)"

> "Percentile freq. 0.76 (<0.001)"

> "Rényi eff. 0.78 (<0.001) 0.66 (<0.001)"

> "Entropy 0.22 (=0.281) 0.12 (=0.578)"

> "Entropy eff. 0.56 (=0.004) 0.38 (=0.006)"

> "Rényi entropy 0.49 (=0.001) 0.38 (=0.006)"

> "we use half of the data to perform a grid-search, selecting the hyperparameters that lead to the highest Pearson correlation."

> "(F0.03,0.83 ) is 0.96, which suggests that both predictors are capturing the same underlying effect."

> "This finding suggests that there are additional qualities of a good tokenization scheme that Rényi efficiency alone cannot capture."

> "For the first experiment we trained 5 × 6 × 9 = 270 MT models. For the second experiment we trained 5 × 5 × 3 × 3 = 225 MT models."

> "Overall, we estimate 800 GPU days."

> "we can conclude that tokenization schemes that result in fewer very high-frequency tokens are the best for downstream performance."

> "0% 9% 0% 22% 7% 53%"

> "51% 86% 58% 3% 24% 17%"

> "The highest is for 3rd to 83th percentile with ρ = 0.81."

> "From our preliminary results, Cov Lencs∆ , L is negative and small."

## Methods and evidence
- Data / setting: En–De CommonCrawl, 1M train / 50k dev pairs; fairseq `transformer_iwslt_de_en` (small encoder–decoder MT model; parameter count not stated). Exp. 1: BPE at 2k, 4k, 8k, 16k, 32k with Boltzmann-sampled merges (temperature τ) to vary compression; each (vocab, τ) a data point; BLEU averaged over 5 runs. Exp. 2: BPE, Unigram, WordPiece, LZW, Morfessor.
- Baselines: sequence length (compression), Shannon entropy/efficiency, Rényi entropy, Gowda & May's percentile frequency (generalised to an interval).
- Evaluation: Pearson/Spearman with t-test p-values; Exp. 2 uses mixed-effects linear models with 10-fold CV on Δ log-likelihood. α selected on half the data; it is not explicit whether the reported 0.78 is on the held-out half (Fig. 3 caption says "on train data").
- Artifacts: `tokenization-scorer` package released (github.com/zouharvi/tokenization-scorer); training code promised.

## Limitations and caveats
- Authors concede possible hidden effects of language pair, model, data size; only limited extra experiments (App. Table 2).
- **Claims exceed evidence (moderately):** the abstract's 0.78 vs −0.32 contrast is real (Table 1) but (a) α is tuned on the same experiment, (b) percentile frequency is statistically indistinguishable (0.76, and 0.81 at its own optimum in Fig. 4), and (c) the appendix replication in Cs→En shows Rényi efficiency explaining less variance than percentile frequency and, for BLEURT, than sequence length. The general "compression principle" is supported only for one MT setup.
- Internal inconsistencies: abstract/intro say German→English, §6 and App. D say English→German; intro quotes Shannon 0.22 / sequence length −0.30, Table 1 says −0.32.
- Varying compression via *noised* BPE merges makes low-efficiency points systematically "worse BPE", so the correlation may partly track "how far from greedy BPE", not a distributional property per se.
- Scale: small MT transformer, vocab 2k–32k, 1M sentence pairs; no language-model pretraining, no code/formal language, no model-size variation.

## Contradictions and tensions
- [[cognetta2024two]]: constructs BPE variants (RANDOM-DROP, DUPLICATION) that raise Rényi efficiency while lowering BLEU — refutes Hyp. 5.1 as a sufficient criterion. Shares an author (Zouhar). This paper's own Exp. 2 anticipated that efficiency is incomplete.
- [[schmidt2024tokenization]]: across 18 tokenizer variants for 350M LMs, Rényi efficiency correlates weakly *negatively* with average accuracy (−0.14 to −0.22 over α=1.5–3.5), and correlates −0.891 with corpus token count — i.e., in that setting Rényi efficiency is largely a compression proxy and does not predict quality.
- [[lotz2025beyond]]: proposes Zipf-deviation metrics instead; argues distributional alignment matters mainly for unseen languages and not for in-language English tasks.
- [[dagan2024getting]]: on code (1.5B models, HumanEval/MBPP), Rényi entropy (α=2.5) correlates significantly *negatively* with pass@1 — the opposite sign to this paper's MT finding; domain-dependent at best, and directly relevant to a Lean (code-like) consumer.
- [[chung2025exploiting]]: finds token-frequency *imbalance* helps monolingual LM loss, contrary to this paper's "fewer very high-frequency tokens is better"; they attribute the difference to MT's rare-word sensitivity.

## Open questions
- Is the optimal α task/model dependent (the hypothesis allows "some α dependent on M"), making the metric unfalsifiable without per-setting tuning?
- Does the high-frequency-token penalty transfer to code/formal languages where a few tokens (brackets, `:=`, whitespace markers) are structurally extremely frequent?

## Leads for next round
- term: "Rényi efficiency", "compression principle", "channel efficiency", "Campbell discounted code length", "relative redundancy"
- cited: Gowda & May (2020) optimal NMT vocab size (Findings EMNLP 2020); Gallé (2019) "Investigating the effectiveness of BPE: the power of shorter sequences" (EMNLP-IJCNLP); Sälevä & Lignos (2023) random BPE merges; Campbell (1965) coding theorem
- method: `tokenization-scorer` — compute Rényi efficiency / percentile frequency on the Lean ms16k vs ms32k artifacts as a cheap intrinsic check
- author: Ryan Cotterell / Clara Meister group (formal BPE analysis; Zouhar et al. 2023b "A formal perspective on byte-pair encoding")
