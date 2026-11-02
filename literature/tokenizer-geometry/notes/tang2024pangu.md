# tang2024pangu — PanGu-π Pro: Rethinking Optimization and Architecture for Tiny Language Models

Yehui Tang, Kai Han, Fangcheng Liu, Yunsheng Ni, Yuchuan Tian, Zheyuan Bai, Yi-Qi Hu, Sichao Liu, Shangling Jui, Yunhe Wang
ICML 2024 (PMLR 235) · arXiv:2402.02791 (v4) · `pdf/tang2024pangu.pdf`

**Tier: T3** — peer-reviewed (ICML 2024) but the vocabulary ablation is single-run, three benchmarks, 50B tokens, with vocabulary size confounded with depth and the tokenizer derived by pruning an inherited 100k vocabulary; internal numeric inconsistencies (8.87 vs 8.77; 8k coverage 78.68% vs "less than 70%").
**Relevance: 2** — Q3 (embedding+head share of params for a small model; vocabulary pruning); scale is 1B, ~7–20× SCMD's.
**Read:** full text

## Summary
A recipe paper for ~1B-parameter "tiny" LMs, adding four components to PanGu-π-1B: a compact tokenizer, depth/width tweaks, parameter inheritance from a 7B model, and multi-round training. For the tokenizer, the authors observe that the inherited 100,883-token multilingual vocabulary puts ~37% of a 1B model's parameters in the embedding and head, and that the top-48k tokens cover 97.86% of a 1.6T-token corpus. An ablation over {8k…100k} at 1B total parameters (model size held fixed by adjusting depth; 50B tokens; ARC-E, HellaSwag, C3) peaks at 48k, and they recommend a vocabulary covering >90% of the corpus with embedding+head share below 20%. Depth is found to be the dominant architectural factor (~20 layers recommended at 1B with a 48k vocab).

## Key points
- [V] With the inherited 100k tokenizer, embedding+head is 36.8% of the 1B model (12 layers, width 2048); for 7B models with 100–152k vocabularies it is 10.91–16.12% (§2.1).
- [V] Six vocabulary sizes {8k,16k,32k,48k,72k,100k} cover 78.68%, 87.24%, 94.49%, 97.86%, 99.84%, 100% of corpus frequency (§2.1, Fig. 2).
- [V] "Over 50%" of vocabulary entries cater to less than 3% of the corpus (§2.1).
- [V] At 48k the embedding+head is 18.07% of the 1B model and gives the best average, followed by 32k (§2.1, Table 1).
- [V] The vocabulary ablation holds total size at 1B by adjusting depth — so vocab size and depth co-vary (Table 1 footnote).
- [V] Recommendation: a compact tokenizer covering >90% of the corpus, with embedding+head share <20% (§2.1).
- [V] 48k has a compression rate similar to the original 100k on the training corpus (§2.1).
- [V] The compact tokenizer raised the full-benchmark average 42.41→44.11 in the cumulative build-up (§5, Fig. 1).
- [V] Depth dominates: going deeper than 20 layers at 1B buys 41.19→42.02 while speed drops 29.49→12.81 tok/s; ~20 layers recommended for 1B with 48k vocab (§2.2, Table 2).
- [P] Table 1 averages rise from 8k to a 48k peak and dip at 72k/100k; the spread among 32k–100k is about one average point, from single runs with no variance reported (Table 1).
- [V] Multi-round training (repeating data): two rounds with 50% loss-weighted resampling recommended; third round saturates (§4.2, Tables 6–7).

## Verified quotes
> "sees the head and embedding layers’ parameters comprising a substantial 36.8% of the total (Figure 3)."

> "The parameters of their heads and embedding layers account for 16.12% ,13.72%, 10.91% of the overall parameters."

> "We conduct experiments with six vocabulary sizes {8k, 16k, 32k, 48k, 72k, 100k}, which account for 78.68%, 87.24%, 94.49%, 97.86%, 99.84% and 100% accumulated frequency respectively."

> "Over 50% vocabularies may be redundant as they cater to less than 3% of the corpus."

> "The embedding and head layers constitute 18.07% of the 1B model’s parameters when using a vocabulary of 48k, showcasing the best average performance followed by the model with a vocabulary of 32k."

> "All model’s sizes are controlled to 1B by adjusting depth."

> "For instance, with an 8k tokenizer covering less than 70% of the corpus, the model exhibits subpar performance on C3 and ARC-E datasets."

> "The tokenizer with a size of 48k also exhibits a similar compression rate to that of the original 100k size tokenizer"

> "Therefore, we recommend using a compact tokenizer covering over 90% of the corpus, while ensuring the parameter proportion of embedding and head layers remains below 20%."

> "the removal of low-frequency vocabularies leads to an improvement of average performance from 42.41 to 44.11"

> "the performance improvement (41.19 → 42.02) by designing deeper architectures is minimal compared to the decrease of the inference speed (29.49 → 12.81)."

> "we recommend setting the number of layers to around 20 for 1B-parameter model with a 48k tokenizer."

> "yield a notable average improvement of 8.87 on benchmark evaluation sets for PanGu-π-1B Pro"

> "We observe a notable improvement of 8.77 on average performance from PanGu-π-1B to PanGu-π-1B Pro."

> "we recommend to train the model with two rounds and set sampling rate to 50%."

> "By initializing the tokenizers with the 100k ... vocabularies inherited from the PanGu-π model, we conducted a frequency analysis across a vast corpus comprising approximately 1.6T tokens."

## Methods and evidence
- Data / setting: ablations at 1B params on 50B tokens (50/50 Chinese/English) sampled from a 1.6T corpus; architecture sweeps on 5B tokens; final models on 1.6T tokens; Huawei Ascend 910.
- Baselines: PanGu-π-1B (100,883 vocab, 12 layers, width 2048); open 1–3B models (TinyLLaMA, Qwen-1.8B, Phi2 etc.) for the final comparison.
- Evaluation: ARC-E, HellaSwag, C3 for ablations; OpenCompass suite for final. One run per configuration; no seeds or confidence intervals.
- Artifacts: code at github.com/YuchuanTian/RethinkTinyLM.

## Limitations and caveats
- Vocabulary effect is confounded with depth (size held at 1B by changing depth), and depth is the paper's own dominant factor — the 8k/16k "degradation" and the 48k optimum cannot be attributed to vocabulary alone.
- The compact tokenizer is derived by frequency-pruning an inherited 100k vocabulary (§2.1), though §5 says the 48k tokenizer is SentencePiece BPE built on their data — which procedure produced the Table 1 tokenizers is not fully clear.
- Differences among 32k–100k are about one average point on three benchmarks with a single run: within plausible noise.
- Internal inconsistencies: abstract 8.87 vs §5 text 8.77; 8k coverage stated as 78.68% in one place and "less than 70%" in another; Table 1's embedding-share column gives a different figure for 100k than the text's 36.8% (hand-read from Table 1).
- Scale: 1B params, 1.6T tokens, natural language (zh/en); no code/formal-language data. "Tiny" here is ~7–20× larger than SCMD's 47M/145M, so the "<20% embedding share" rule is an extrapolation at SCMD scale.
- factor.claims_exceed_evidence: mild — "empirically proved especially effective" for tokenizer compression rests on the confounded single-run ablation.

## Contradictions and tensions
- Agrees with [[chung2025exploiting]] Appendix E in direction: at fixed total parameters, a larger vocabulary can hurt a small model (Chung: 24K beats a size-matched 49K). Disagrees with the "bigger vocab helps" main result of [[chung2025exploiting]], which grows total params with vocabulary.
- [[pearce2024reconciling]] shows embedding share is large and non-negligible below ~200M; PanGu's <20% heuristic is one practical response.
- [[tao2024scaling]]: broadly consistent in direction — Tao's optimum shrinks at small compute and in the data-scarce arm (16K→10K at 302M non-vocab params). PanGu's 48k at 1B/50B tokens is a different regime (multilingual zh/en, pruned vocabulary, depth confounded), so the two numbers are not directly comparable.
- [[dagan2024getting]]: on code at 1.5B, vocabulary 32k–256k made no measurable difference to pass@1 (r = −0.13, four points) — weaker vocabulary sensitivity than PanGu's Table 1 suggests, though Dagan's arms are fine-tuned after a swap, not trained from scratch at fixed total params.

## Open questions
- Does the 48k optimum survive when depth is held fixed and only width compensates?
- Is "corpus coverage > 90%" a transferable criterion for a narrow-domain corpus (Lean) where a 16k vocab may already cover far more?

## Leads for next round
- term: vocabulary pruning / vocabulary trimming; embedding-and-head parameter proportion; compact tokenizer; multiple-round training
- cited: Wang et al. 2023 PanGu-π (baseline architecture and 100k tokenizer)
- cited: MobileLLM (Liu et al. 2024) — depth-over-width for sub-billion models (not cited here, but same claim)
- cited: Xia et al. 2023 Sheared-LLaMA (learned-mask pruning used for inheritance)
- author: Yunhe Wang, Kai Han (Huawei Noah's Ark)
