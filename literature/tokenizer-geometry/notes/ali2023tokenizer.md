# ali2023tokenizer — Tokenizer Choice For LLM Training: Negligible or Crucial?

Mehdi Ali, Michael Fromm, Klaudia Thellmann, et al. (Fraunhofer IAIS / Lamarr / TU Dresden / FZ Jülich / DFKI / Aleph Alpha; OpenGPT-X)
arXiv 2023 (v4, 17 Mar 2024 read; a later Findings-of-NAACL 2024 version is plausible but NOT verified from the text) · arXiv:2310.08754 · `pdf/ali2023tokenizer.pdf`

**Tier: T3** — large, well-controlled from-scratch ablation (26 models at 2.6B, same data and hyper-parameters, only the tokenizer varied), but unreviewed as read, one seed per arm, no hyper-parameter tuning per tokenizer, and the headline "significantly impact" is not backed by any significance test while the monolingual average spread is ~2 points.
**Relevance: 3** — Q1 (BPE vs Unigram, HF vs SentencePiece implementations, tokenizer/model data alignment), Q2 (vocab size 33k–100k vs downstream, mono vs multilingual), Q4 (fertility and parity as proxies — found unreliable).
**Read:** full text (main body, limitations; appendix tables not needed beyond Table 11 reference)

## Summary
The authors train 24 tokenizers (BPE via HuggingFace and SentencePiece, Unigram via SentencePiece; vocab 33k/50k/82k/100k; English-only and five-language European corpora) plus a GPT-2 baseline, and pretrain one 2.6B decoder-only model per tokenizer for 52.6B tokens (Chinchilla-style) on data with the same domain mix as the tokenizer's. Intrinsic metrics (fertility, parity) are compared with zero-shot accuracy on a broad NLU suite. For English, 33k (SentencePiece BPE) is best on average and larger vocabularies raise training compute per word without downstream gain; multilingual tokenizers need ~3× the vocabulary. Using an English tokenizer on multilingual data increases training cost up to 68% and degrades performance. Fertility/parity correlate with downstream accuracy only within limited vocabulary ranges and are, in the authors' words, perhaps necessary but not sufficient.

## Key points
- [V] Setup: 24 tokenizers, one 2.6B decoder-only model each, trained 52.6B tokens following Chinchilla; plus GPT-2-tokenizer baselines (Abstract, §5.1).
- [V] Training all 26 models once cost ≈59,000 GPU hours; no per-tokenizer hyper-parameter tuning and no seed repeats (Limitations).
- [V] English: fertility is nearly converged by 33k, "implying that 33k might be a sufficiently large vocabulary" (§4.1, Fig. 1b).
- [V] English best average: BPE-SP-33 (SentencePiece BPE, 33k), followed by the GPT-2 tokenizer; multilingual best: BPE-SP-100, then BPE-SP-82 (§5.2, Table 3).
- [P] The whole monolingual Table 3 spans roughly two accuracy points across 13 tokenizers (single seed each), so the English ranking is not statistically established (Table 3; cell values not reused because pdftotext splits the table).
- [V] Per-task spreads can be large, e.g. ARC-Easy differs by 9% between best and worst tokenizer (§5.2, Table 4).
- [V] Compute: increasing vocabulary beyond 50k raises per-word training compute in all cases — lower fertility does not compensate for the bigger embedding/softmax (§5.3, Fig. 3; compute from Narayanan et al.'s C = 96Bslh(1 + s/6h + V/16lh)).
- [V] English-centric tokenizer on multilingual data: up to 68% more training compute (Multi-UNI-SP-50 vs EN-UNI-SP-100 on German) (§5.3, Table 11).
- [V] Multilingual (5 European languages) tokenizers need about three times the English vocabulary (Abstract, §6).
- [V] Fertility and parity are "not always predictive" of downstream performance; correlation is task-specific; low fertility is plausibly "a necessary criterion but not as a sufficient one" (Abstract, §6, Fig. 4).
- [P] Implementation matters: HuggingFace and SentencePiece BPE at the same vocabulary size have a "rather low" vocabulary overlap, roughly constant across sizes and lower for multilingual (§4.2, Table 1; cell values not reused).
- [V] BPE-SP beats BPE-HF on average in both mono- and multilingual settings (§5.2.1, Table 5).
- [P] Algorithm: neither BPE nor Unigram dominates; German/English favour BPE, French/Spanish favour Unigram, Italian mixed (§5.2.2, Table 5).
- [P] Tokenizer and model training data were deliberately drawn with the same domain proportions to avoid tokenizer/model domain shift (§3.1).

## Verified quotes
> "we conduct a comprehensive study on the influence of tokenizer choice on LLM downstream performance by training 24 mono- and multilingual LLMs at a 2.6 B parameter scale"

> "We trained our models for 52.6 B tokens following the scaling laws proposed by Hoffmann et al. (2022b)"

> "considering that training all 26 models only once required ≈ 59.000 GPU hours."

> "we did not investigate the effect of different random seeds on the model performance for a given tokenizer due to the additional computational costs."

> "implying that 33k might be a sufficiently large vocabulary."

> "Table 3 demonstrates that the BPE-SP-33 tokenizer, on average, is the best-performing tokenizer, followed by the GPT2 tokenizer."

> "Table 3 shows that the BPE-SP-100 tokenizer is the best-performing tokenizer followed by the BPE-SP-82 tokenizer."

> "For instance, for ARC-Easy, a commonsense reasoning task, the gap between the best and worst tokenizer is 9%."

> "our findings in Fig. 3 show that increasing the vocabulary size from 50k to larger vocabulary sizes increases the computational costs in all cases."

> "This highlights that the potentially lower fertility of larger vocabulary sizes cannot compensate for the additional costs introduced by the larger vocabulary size."

> "the training costs can increase up to 68% (comparing Multi-UNI-SP-50 to EN-UNI-SP-100 for German documents) for a given dataset."

> "multilingual tokenizers trained on the five most frequent European languages require vocabulary size increases of factor three in comparison to English."

> "we find that the common tokenizer evaluation metrics fertility and parity are not always predictive of model downstream performance, rendering these metrics a questionable proxy for the model’s downstream performance."

> "Low fertility scores might be regarded as a necessary criterion but not as a sufficient one."

> "The overlap is roughly constant across different vocabulary sizes, and the total overlap tends to"

> "Table 5 demonstrates that BPE-SP, on average, outperforms BPE-HF in the monolingual and multilingual setting across all languages."

> "Our studies highlight that the tokenizer choice can significantly impact the model’s downstream performance and training costs."

## Methods and evidence
- Data / setting: two 70B-word datasets (English; EN/DE/FR/IT/ES), 80% web / 20% curated, filtered and deduplicated; tokenizer and model data share domain proportions. Tokenizers: BPE (HF, SP) and Unigram (SP), vocab 33k/50k/82k/100k. Models: 2.6B decoder-only, causal LM, 52.6B tokens (single pass), fixed hyper-parameters (App. C Table 10).
- Baselines: GPT-2 (50k) tokenizer, mono and multilingual.
- Evaluation: zero-shot accuracy on NLI, QA, reading comprehension, commonsense, classification tasks across 5 languages; per-language averaging; Spearman correlation of fertility/parity with task accuracy (Pearson/Kendall "similar"). Fertility on 10,000 held-out documents; parity on FLORES-200. One run per tokenizer; no significance tests.
- Artifacts: none stated.

## Limitations and caveats
- Authors concede: no per-tokenizer hyper-parameter tuning, no seed variance, no extrapolation to larger models, zero-shot only.
- Abstract vs tables: "tokenizer choice can significantly impact the model's downstream performance" is supported by large per-task gaps (Table 4) and the English-tokenizer-on-multilingual case, but the monolingual averages (Table 3) differ by about two points with one seed each and no test — "significantly" is not statistical. Set `claims_exceed_evidence`.
- The vocab-size conclusion for English ("small is better") rests on the same ~2-point, single-seed spread; the compute conclusion (Fig. 3, >50k costs more per word) is analytic and robust.
- Fertility here is tokens per whitespace word — ill-defined for code/formal languages; the paper includes no code.
- Scale: 2.6B, 52.6B tokens, single epoch, natural language. SCMD's 47M/145M on ~21M tokens × 100 epochs is far outside; the per-word compute formula's V/(16lh) term matters much more at small l·h, which argues for the paper's compute conclusion transferring *more* strongly at small size.
- Venue unverified from the text; treated as preprint.

## Contradictions and tensions
- [[dagan2024getting]]: Dagan finds vocab size (32k–256k) irrelevant to code pass@1 at 1.5B after a tokenizer swap; Ali finds English 33k slightly best at 2.6B from scratch. Both say bigger vocabularies do not buy downstream quality; Dagan says they buy inference speed at large model sizes, Ali says they cost training compute per word above 50k at 2.6B — consistent once the cost axis is named.
- [[liu2025superbpe]] and [[schmidt2024tokenization]]: agree that intrinsic compression metrics are unreliable proxies for downstream quality.
- [[tao2024scaling]]: vocabulary-scaling-law work predicts larger optimal vocabularies with scale; Ali's 2.6B English optimum at 33k is a single-scale, single-seed point to check against that law.

## Open questions
- Would the 33k-vs-100k English ordering survive 3+ seeds?
- Is there a fertility analogue for code/Lean (tokens per lexeme / per AST node) that behaves better as a proxy?
- The HF vs SentencePiece gap: which pre-processing option drives it (normalization, byte fallback, split rules)?

## Leads for next round
- term: fertility, parity (tokenization premium), intrinsic vs extrinsic tokenizer evaluation, vocabulary overlap between implementations, per-word training compute.
- cited: Petrov et al. 2023 (language model tokenizers introduce unfairness — parity/premium); Rust et al. 2021 (How good is your tokenizer?); Toraman et al. 2023 (Turkish tokenizers at medium scale); Chirkova & Troshin 2022 (CodeBPE — code subtokenization, up to 40% shorter sequences); Yehezkel & Pinter 2023 (SAGE, context-aware tokenizer training); Narayanan et al. 2021 (Megatron FLOP formula with V term); Shliazhko et al. 2022 (mGPT tokenizer preprocessing ablation); Stollenwerk 2023 (GPT-SW3 tokenizer).
- author: Mehdi Ali, Michael Fromm (OpenGPT-X / Teuken tokenizer work).
