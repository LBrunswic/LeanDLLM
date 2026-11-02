# gowda2020finding — Finding the Optimal Vocabulary Size for Neural Machine Translation

Thamme Gowda, Jonathan May (USC ISI)
Findings of EMNLP 2020 · doi:10.18653/v1/2020.findings-emnlp.352 · arXiv:2004.02334 · `pdf/gowda2020finding.pdf`

**Tier: T2** — peer-reviewed (Findings EMNLP); code and outputs released; wide sweep (Char, 500 to 64K × 4 language pairs × 30K to 4.5M sentences). But every cell is one run with no variance, BLEU is the only quality metric, and the "95% ≥ 100" rule is a post-hoc heuristic read off the same figures it is meant to explain. It is cited as the rule of thumb (by [[cognetta2024two]], [[zouhar2023tokenization]], [[dagan2024getting]]) but has not been re-validated as a predictor.
**Relevance: 2** — Q2 (vocabulary size against data size, a corpus-frequency ceiling on V); Q3 indirectly (the classifier/softmax view of the output vocabulary); Q4 (a frequency statistic, not compression, as the intrinsic predictor).
**Read:** full text, including Appendix A/B. Figure panels are flattened in the text layer, so per-panel numbers were reconstructed from label order (see caveats).

## Summary
The paper recasts NMT as an autoregressive feature extractor feeding a token classifier. The BPE merge count then trades two things against each other: class imbalance, which gets worse as V grows (measured by divergence D from uniform and by F95%, the frequency of the 95th-percentile class), and target sequence length µ, which gets shorter as V grows and so favours the autoregressor. The authors sweep Char, 500 and 1K to 64K target vocabularies for a Transformer-base encoder-decoder, on EN↔DE (30K, 0.5M, 1M and 4.5M sentences), EN→HI (0.5M, 1.3M) and EN→LT (0.6M). BLEU against V is hill-shaped. The peak moves toward larger V as data grows. Only the 4.5M-sentence sets peak at 32K or above; the small and medium sets peak at 8K or below. A per-class analysis shows the rarer a class, the lower its recall (Pearson ρ between class rank and recall is negative), and that bias shrinks as D falls. The recommendation is to use the largest V such that at least 95% of classes occur 100 or more times in training.

## Key points
- [V] Heuristic: the near-optimal V is the largest vocabulary at which µ is small while F95% ≥ ~100 (§4; §7 Conclusion).
- [V] 32K or larger is unlikely to be optimal unless the data are large (the 4.5M-sentence DE↔EN sets). The BLEU-vs-V curve is hill-shaped and its peak shifts to larger V with more data, with large variance: from 500 types (0.5M EN→HI) to 64K (4.5M DE→EN) (§4).
- [V] For small (30K) to medium (1.3M) data sizes, 8K is a good trade-off between µ and D/F95% (§4, observation 3).
- [V] Character vocabularies were never best for any language pair or data size (§4).
- [V] Frequency bias: rarer target classes have lower recall. The bias shrinks as D falls or data grow, and non-zero D always leaves some (§5.2, Fig. 6; §7).
- [P] Heuristic against best: on most Figure 5 panels the heuristic's pick is within ~0.7 BLEU of the best, or equal to it (e.g. "Heuristic: 8K, 30.2" vs "Best: 2K, 30.4"; "Heuristic: 32K, 35.9" vs "Best: 48K, 64K, 36.2"). One panel reads "Heuristic: 1K types, 7.5 BLEU" beside "Best: 8K types, 9.3 BLEU", which by Fig. 3b's values is EN→DE at 30K sentences, a ~20% relative miss at the smallest data size. The pairing of labels to panels is reconstructed from the flattened text layer (Fig. 5).
- [V] Data scale: the 1M-sentence DE→EN set is 25.7M English tokens and the 4.5M set is 116M English tokens (Table 1). ~21M tokens therefore sits in the "medium" regime, where 8K was a good trade-off.
- [P] Training ran to convergence with early stopping (patience 10 validations × 1,000 steps), so the small sets were seen for many epochs. F95% counts occurrences in the corpus, not training exposures (§3.2, §2.1).
- [P] The target decoder input embeddings are tied to the classifier (output) embeddings. Source and target vocabularies are learned separately, so there is no three-way tying (§3.2).

## Verified quotes
> "Our recommendation for Transformer NMT is to use the largest possible BPE vocabulary such that at least 95% of classes have 100 or more examples in training."

> "the near-optimal vocabulary size is where sentence length µ is small, while F95% is approximately 100 or higher."

> "A vocabulary of 32K or larger is unlikely to produce optimal results unless the data set is large e.g. the 4.5M DE↔EN sets."

> "one extreme is at 500 types on 0.5M EN→HI, and the other extreme is at 64K types in 4.5M DE→EN."

> "On small (30K) to medium (1.3M) data sizes, the vocabulary size of 8K seems to find a good trade-off between µ and D, as well as between µ and F95% ."

> "smaller vocabulary such as characters have not produced the best BLEU for any of our language pairs or dataset sizes."

> "Only the large dataset with 4.5M sentences has its best performance at a large vocabulary; all others peak at an 8K or smaller vocabulary size."

> "Heuristic: 1K types, 7.5 BLEU"

> "Best: 8K types, 9.3 BLEU"

> "Best: 2K types, 30.4 BLEU"

> "Heuristic: 8K types, 30.2 BLEU"

> "Best: 48K, 64K types, 36.2 BLEU"

> "Heuristic: 32K types, 35.9 BLEU"

> "The class distributions after applying BPE contain sufficient imbalance for inducing the frequency based bias, especially affecting the recall of rare classes."

> "All models are trained until no improvement in validation loss is observed, with a patience of 10 validations, each done at 1,000 update steps apart."

> "For the target language, however, we share weights between the decoder’s input and the classifier’s class embeddings."

> "25.7M"

> "116M"

## Methods and evidence
- Data / setting: WMT19 News EN↔DE (30K, 0.5M, 1M, 4.5M sentence subsets), IITB EN→HI (0.5M, 1.3M), Europarl EN→LT (0.6M). Moses/IndicNLP pre-tokenization, then BPE with separate source and target vocabularies from 500 to 64K, plus characters.
- Model: 6-layer Transformer-base encoder-decoder (d=512, 8 heads, FFN 2048), label smoothing 0.1, dropout 0.1, batch 6K–24K tokens by data size, early stopping, last-10 checkpoint averaging, beam 4. No parameter count is given. Transformer-base is ~60M+ [d, not in paper], so the model grows with V and total parameters are **not** held fixed.
- Baselines: the vocabulary sweep is its own baseline. There is no comparison with other V-selection methods (e.g. Salesky et al. 2018).
- Evaluation: SacreBLEU on the test sets (validation in the appendix). Per-class unigram precision and recall against class rank. **Single run per cell, no seeds, no confidence intervals.**
- Artifacts: github.com/thammegowda/005-nmt-imbalance (tools, configs, outputs).

## Limitations and caveats
- **Scale and task.** An NMT encoder-decoder, ~60M-class, on natural-language translation, measured by BLEU. It does not test LM pretraining, masked diffusion, code or formal languages, or any model below ~50M or above ~100M. The optimum is also confounded with total parameter count, since the embedding and softmax grow with V.
- The heuristic is fitted post hoc to the same experiments. There is no held-out test of it, and "µ is small" is not operationalised, so "largest V with F95% ≥ 100" is the only mechanical part.
- The rule's threshold (95%, 100) is a round-number choice. The authors do not sweep P% or the count threshold.
- Single seed. BLEU differences of <1 between neighbouring V are probably within noise, so the "peak" is flat on several panels.
- F95% counts occurrences per corpus pass. Under ~100-epoch training, the model sees each type ~100× more often than the rule assumes. Whether the rule should use corpus counts or exposure counts is untested. Their own small-data runs were implicitly multi-epoch (early stopping), which slightly favours corpus counts, but that inference is ours.
- Abstract vs body: the abstract makes no numeric claim, so there is no headline–table mismatch. `claims_exceed_evidence` = false.

## Contradictions and tensions
- [[tao2024scaling]] — **confirms** tao's data-limited arm (the optimum moves *down*, 16K → 10K, when data are scarce) from an independent task (NMT), architecture (encoder-decoder) and metric (BLEU): the optimal V rises with data, and at ~1M sentences (≈25M tokens) it is ≤ 8K–16K. Both name rare-token under-training as the mechanism.
- [[takase2024large]] — **tension**: takase finds monotone gains up to 500K at 680M/10B tokens. Gowda finds a hill with a peak ≤ 8K below ~1.3M sentences. Different regime (data size ≥ 100× larger in takase, LM not NMT); consistent with "the optimum scales with data", but not with "bigger is monotonically better" as a general claim.
- [[chung2025exploiting]] — consistent: Chung's rising loss on the rarest words with larger V is the LM analogue of Gowda's falling rare-class recall.
- [[zouhar2023tokenization]] — Zouhar generalises F95% into an interval-frequency baseline and finds Rényi efficiency (penalising *very frequent* tokens) predicts BLEU better than Gowda's rare-tail statistic. So the two disagree on *which end of the distribution* matters, in the same task (MT).
- [[cognetta2024two]] cites this as the percentile-frequency rule; its adversarial critique targets Rényi efficiency, not F95%. F95% has no published adversarial test in this KB.
- **Plan row #1 ("A frequency rule … would give a corpus-size-based ceiling on V that applies directly at 21M tokens"): partially satisfied.** The rule exists and is mechanical: compute F95% of the trained tokenizer's type distribution on the training corpus and take the largest V with F95% ≥ 100. Gowda's own data put ~25M-token corpora in the "≤ 8K–16K" regime. What remains open: (i) it was validated only on NMT/BLEU at ~60M; (ii) whether a 100-epoch regime should count exposures (which would lift the ceiling ~100×) or occurrences; (iii) no seeds. It gives a **candidate ceiling to compute**, not a validated one.
- (round 3) [[muller2019byte]] (T4) reached a structurally similar small-data rule independently for text-to-SQL. BPE merging stops once any validation token would occur fewer than m=100 times in training (m=300 for Advising). The same threshold (100) appears in a different task and unit (whole-token merges). Unlike F95%, Müller's rule was never ablated against a fixed merge count, so it adds no validation to Gowda's rule. It is a convergent heuristic only.
- [[ding2019call]] (round 3): independent corroboration on Transformers. On low-resource IWSLT (corpus size unstated), 0–4k merges beat 16k–32k by 2.4–4.0 BLEU at 18.8M/39.8M, d = 512, and the trend reverses at 2.61M sentence pairs, the same data-driven shift Gowda reports. Tension: Ding's 6-layer Transformer is best at the *character* level in 2 of 8 directions, whereas Gowda finds characters never best. Both are single runs.
- (round 3) [[karampatsis2020big]] (ICSE 2020) is a code-LM datum consistent with the data-size ceiling. At 15.74M training tokens, BPE 2K ≈ 5K ≈ 10K (static entropy 4.90/4.78/4.77 bits per token). At 1.44B tokens 10K wins (3.59/3.35/3.15). It is a second domain (code) and model family (GRU LM) where the optimal V grows with training data. No F95% statistic is reported.

## Open questions
- What is F95% of the shipped 16k Metaspace BPE on the 21M-token Lean corpus, and at which V does it cross 100? (Directly computable; no training needed.)
- Does the rule hold for a bidirectional masked-diffusion denoiser, where the output "classifier" is applied only at masked positions (fewer supervised examples per type per epoch than in AR)?
- Occurrences or exposures: does repeating data ~100× move the optimum as if data were 100× larger (it should not, by [[tao2024scaling]]'s unique-data arguments), or not at all?

## Leads for next round
- term: "percentile frequency" / F95%; "class imbalance in NMT"; "frequency-based bias"; "segmentation granularity".
- cited: Salesky et al. 2018 "Optimizing segmentation granularity for NMT" (efficient V search); Ding, Renduchintala & Duh 2019 "A call for prudent choice of subword merge operations" (small V for low resource); Sennrich & Zhang 2019 "Revisiting low-resource NMT"; Morishita et al. 2018 (hierarchical subword features); Gong et al. 2018 FRAGE (frequency-agnostic embeddings).
- author: Thamme Gowda, Jonathan May (later "Many-to-English" and imbalance work).
