# provilkov2020bpe — BPE-Dropout: Simple and Effective Subword Regularization

Ivan Provilkov, Dmitrii Emelianenko, Elena Voita (Yandex; MIPT; HSE; Edinburgh; Amsterdam)
ACL 2020 · doi:10.18653/v1/2020.acl-main.170 · arXiv:1910.13267 · `pdf/provilkov2020bpe.pdf`

**Tier: T1** — peer-reviewed at ACL main, and a standard, widely reimplemented baseline for stochastic segmentation: it ships in HF `tokenizers` and SentencePiece and is used or compared by [[dagan2024getting]], [[land2024fishing]], [[liu2025superbpe]], [[limisiewicz2026compute]] and LiteToken [[sun2026litetoken]]. Twelve translation directions, significance by bootstrap, a Kudo (2018) baseline. The limits are that it is NMT-only, uses Transformer-base and a single run per cell, and all its evidence is on natural-language translation.
**Relevance: 2** — Q1 (training-time segmentation as a tokenizer-side lever; rare-subword under-training); Gap 1 (regularisation under repeated data); Q3 marginally (reduces sensitivity to V).
**Read:** full text (§1–8). Appendix tables on training steps and cased data were not in the extracted text.

## Summary
BPE is deterministic, so frequent substrings almost always appear inside larger tokens and rarely as tokens in their own right, and rare-word subwords end up poorly trained. BPE-dropout keeps the learned merge table but drops each candidate merge with probability p at every step during *training* segmentation. It uses standard BPE (p=0) at inference. That yields many segmentations of each word without training a separate Unigram model as Kudo (2018) does. On Transformer-base NMT across IWSLT15/17, WMT14 and ASPEC it beats BPE on every pair: by more than 1.5 BLEU on six pairs and by 0.5–1.4 on the rest. It beats Kudo's subword regularisation on 8 of 12 pairs. The gain shrinks as data grow, and at 16M sentence pairs applying it on both sides *hurts*. The embeddings it learns have more character-sharing neighbours, rare tokens are no longer a separated cluster, and robustness to synthetic misspellings improves by 1.6–2.3 BLEU.

## Key points
- [V] Method: at each merge step, drop each candidate merge with probability p; p=0 is standard BPE and p=1 is characters. p=0.1 is used in training (0.6 for Zh/Ja) and p=0 at inference (§3).
- [V] Headline: up to 2.3 BLEU over BPE and up to 0.9 over Kudo (2018) (Abstract). Table 2 **matches**: En-Zh 20.48 → 22.84 (+2.36) is the largest gain over BPE, and Ar-En 32.80 → 33.72 (+0.92) the largest over Kudo. On En-Zh BPE-dropout (22.84) is *below* Kudo (23.01), and on En-Ja it underperforms Kudo (§5.1, Table 2).
- [V] The gain shrinks with data size. On WMT14 En-Fr subsets, BPE → BPE-dropout (both sides) is 26.94 → 28.40 at 250k sentence pairs. At 16m, both-sides BPE-dropout is 33.66, *below* BPE's 34.37, while source-only is 34.82 (Table 3, §5.2).
- [V] Best p = 0.1 on 500k En-Fr. High p fails because of the train/inference segmentation mismatch (§5.3, Fig. 2). p=0.1 makes sentences about 1.25× longer (footnote 6).
- [V] Less sensitivity to V: with BPE-dropout, 4k and 32k vocabularies differ much less than under standard BPE, so V can be chosen for parameter count or inference time instead of tuned per dataset (§5.4, Fig. 3).
- [V] Deterministic BPE hides frequent substrings: for the top-10% most frequent substrings, the token/substring ratio is shifted to zero under BPE and shifts away from zero under BPE-dropout (§6.1, Fig. 5).
- [V] Embedding quality: character 4-gram precision of the top-10 nearest neighbours is 0.29 with BPE-dropout vs 0.18 with BPE. In an SVD view, rare tokens form a separated cluster under BPE and do not under BPE-dropout (§6.2, Fig. 7).
- [V] Robustness: on source text with synthetic misspellings, BPE-dropout gains 1.6–2.3 BLEU over BPE, even on large data (Table 5, §6.3).
- [V] Inference cost is essentially unchanged (1.03 vs 1.0 relative time at 32k). A 4k vocabulary is >1.4× slower than 32k (Table 4).
- [P] Vocabulary: the BPE vocabulary is kept, and BPE-dropout emits a small number of UNKs for merges absent from it (0.00585 / 0.00085 of tokens for 32k / 4k on IWSLT15 En). Adding all reachable tokens made no difference (§4.2).

## Verified quotes
> "Using BPE-dropout during training and the standard BPE during inference improves translation quality up to 2.3 BLEU compared to BPE and up to 0.9 BLEU compared to the previous subword regularization."

> "If p is set to 0, the segmentation is equivalent to the standard BPE; if p is set to 1, the segmentation splits words into distinct characters."

> "We use p > 0 (usually p = 0.1) in training time to expose a model to different segmentations and p = 0 during inference"

> "For all datasets, BPE-dropout improves significantly over the standard BPE: more than 1.5 BLEU for En-Vi, Vi-En, En-Zh, Zh-En, Ar-En, De-En, and 0.5-1.4"

> "Compared to Kudo (2018), among the 12 datasets we use BPE-dropout is beneficial for 8 datasets with improvements up to 0.92 BLEU, is not significantly different for 3 datasets and underperforms only on En-Ja."

> "En-Zh 20.48"

> "22.84"

> "Interestingly, using BPE-dropout for both source and target languages hurts performance for large datasets."

> "For larger corpora (e.g., starting from 4m instances), it is better to use BPE-dropout only on the source side (Table 3)."

> "26.94"

> "28.40"

> "33.66"

> "34.37"

> "34.82"

> "32.80"

> "33.72"

> "23.01"

> "1.03"

> "1.44"

> "The best quality is achieved with p = 0.1."

> "p = 0.1 sentences become on average about 1.25 times longer compared to segmented with BPE"

> "models trained with subword regularization are less sensitive to the choice of vocabulary size: differences in performance of models with 4k and 32k vocabulary are much less than for models trained with the standard BPE."

> "BPE-dropout vanishes when a corpora size gets bigger."

> "embeddings of BPE-dropout have higher character 4-gram precision (0.29) compared to the precision of BPE (0.18)."

> "For the model trained with BPE, rare tokens are in general separated from the rest; for the model trained with BPE-dropout, this is not the case."

> "for misspelled test set the improvements are a lot larger: 1.6-2.3 BLEU."

> "For frequent substrings, the distribution of token to substring ratio is clearly shifted to zero, which confirms our hypothesis: frequent sequences of characters rarely appear in a segmented text as individual tokens."

> "these UNKs make up 0.00585 and 0.00085 of all tokens for 32k and 4k vocabularies, respectively."

## Methods and evidence
- Data / setting: IWSLT15 En↔Vi and En↔Zh (133k, 209k), IWSLT17 En↔Fr and En↔Ar (~232k), WMT14 En↔De (4.5M), ASPEC En↔Ja (2M). WMT14 En-Fr random subsets from 250k to 16m for the data-size and side ablations. V = 4k for ≤500k pairs and 16k/32k above.
- Model: Transformer-base (6 layers, d=512, FFN 2048, 8 heads), ~60M-class [d, not stated], trained to convergence, beam 4, last-5 checkpoint averaging.
- Baselines: deterministic BPE; Kudo (2018) Unigram subword regularisation (l=64, α=0.1).
- Evaluation: SacreBLEU (lowercased in the main text); bootstrap significance at p<0.05 (Table 2/3 bold). **One training run per cell.** Misspelling robustness via synthetic edit-distance-1 noise on 10% of words.
- Artifacts: the method is trivially reimplemented and standard in HF `tokenizers` (`dropout=`) and SentencePiece. The paper names no code release.

## Limitations and caveats
- **Scale and task.** Transformer-base NMT on 133k–16m sentence pairs. No LM pretraining, no code or formal languages, nothing below ~50M or above ~100M params, no masked-diffusion objective. Gains are measured in BLEU only.
- **The target side matters for us.** In NMT the target side is what is *generated*, and dropout there *hurts* at large data (Table 3). For a masked-diffusion denoiser, input and target are the same sequence: training with stochastic segmentation means the model must predict tokens under a segmentation it will never emit at inference, the "train/inference mismatch" the authors cite for high p.
- Multi-epoch interaction is untested directly. The paper frames the benefit as regularisation that fades with more (unique) data, which argues it *should* matter more when 21M tokens are repeated ~100×. That is an inference, not a result.
- The abstract matches the tables (2.36 → "up to 2.3"; 0.92 → "up to 0.9"). It does not mention the En-Ja loss to Kudo or the large-data both-sides regression, but the body reports both. `claims_exceed_evidence` = false.
- Lowercased main results. Cased results are in an appendix not present in the text layer.

## Contradictions and tensions
- [[dagan2024getting]], [[land2024fishing]], [[liu2025superbpe]] each recommend BPE-dropout for prompt-boundary and token-boundary robustness. This paper supports the robustness to *input noise*; boundary robustness in LLM prompting is their extrapolation, not tested here.
- [[land2024fishing]] — land notes BPE-dropout "has no direct comparison on SOTA models". This paper's embedding analysis (rare tokens stop forming a separated cluster) is the closest evidence that it counters under-training of rare subwords, the mechanism behind land's glitch tokens.
- [[yu2021rare]] — consistent mechanism: Yu shows rare-token embeddings degenerate first and drag the rest. Provilkov's Fig. 7 shows BPE-dropout removes the separated rare cluster, by giving rare subwords more training occurrences (every dropped merge exposes the pieces).
- [[gowda2020finding]] — complementary: Gowda raises the rare-tail frequency by shrinking V. BPE-dropout raises it at fixed V by exposing sub-units, and additionally flattens the V-sensitivity Gowda measures (Fig. 3 here).
- [[schmidt2024tokenization]] / [[dagan2024getting]] (pre-tokenization and compression are not what matters): BPE-dropout makes sequences ~1.25× longer (worse compression) and gets better BLEU, one more instance of compression ≠ quality (Q4).
- **Plan row #5 ("Subword regularisation as a lever when data repeats ~100×"): weakly supported, direction plausible, untested in the target regime.** Evidence that it helps most in the low-data regime is solid (+1.46 at 250k vs ~+0.5 at 4m on the source side); that it lowers V-sensitivity is solid. That it helps under ~100-epoch repetition, in an LM or diffusion objective, or on code is not tested. The target-side regression at large data flags a specific risk for a model whose input and output share one segmentation.
- (round 3) [[hou2025actionpiece]] (ICML 2025) — first repeated-data evidence for stochastic segmentation in this KB, from recommendation, not LM. Its set permutation regularisation re-samples the segmentation of a fixed BPE-style merge table *every epoch* (≤200 epochs, 4.46M–13.11M non-embedding params, 40k vocab). Removing it from training costs 27% NDCG@10 on Sports (0.0264 → 0.0192), the largest single ablation effect. Measured mechanism: token utilisation 56.89% (deterministic) → 95.33% by epoch 5. It is applied to the *input* only (labels are raw features), which sidesteps the target-side regression this paper found at large data. This moves plan row #5 from 'untested under repetition' to 'supported once under ~100–200-epoch repetition, input side, AR recommendation'. Diffusion and code are still untested.

## Open questions
- Does training-time stochastic segmentation of the *target* help or hurt a masked-diffusion denoiser, whose loss is on the same tokens it conditions on?
- Under ~100 epochs over 21M tokens, is the 250k-pair regime (large gain) or the 16m regime (both-sides harm) the better analogue? Unique data size says the former; total exposures say the latter.
- Does BPE-dropout interact with a pointer/copy head that must reproduce exact premise-name token spans?

## Leads for next round
- term: "subword regularization", "stochastic tokenization", "segmentation sampling", "StochasTok", "random BPE merges".
- cited: Kudo 2018 (Unigram subword regularisation); Ding, Renduchintala & Duh 2019 (vocab size vs data size in NMT); Sennrich & Zhang 2019 (low-resource NMT, small V); Gong et al. 2018 FRAGE (frequency-agnostic embeddings); Cherry et al. 2018 (character-level NMT capacity/compression); Kreutzer & Sokolov 2018 (learned segmentation prefers near-character).
- later: Sims et al. 2025 StochasTok; Sälevä & Lignos 2023 random-BPE (both cited by [[sun2026litetoken]]).
- author: Elena Voita (Yandex/Edinburgh).
