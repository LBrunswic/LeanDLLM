# chirkova2023codebpe — CodeBPE: Investigating Subtokenization Options for Large Language Model Pretraining on Source Code

Nadezhda Chirkova, Sergey Troshin (HSE University; now Naver Labs Europe / University of Amsterdam)
arXiv 2023 · arXiv:2308.00683 (v1 read) · `pdf/chirkova2023codebpe.pdf`. The page header reads "Published as a conference paper at ICLR 2023". I could not confirm this against the ICLR 2023 proceedings, and the KB metadata lists it as a preprint, so it is treated as unreviewed.

**Tier: T3** — venue unconfirmed (arXiv; an ICLR 2023 header in the PDF that I could not check), so there is no confirmed peer review. The design is concrete and controlled: one dimension changes at a time on a fixed PLBART recipe, with 4 fine-tuning runs per cell, mean ± sd and a numerical appendix. Against that: **one pre-training run per subtokenizer**, the vocabulary-size arms are not parameter-matched, and "significance" means a gap of about one standard deviation over 4 fine-tunes. There is also an internal inconsistency on whether the 10K/2K arms use Level 0 or Level 1 preprocessing. No independent replication in the KB.
**Relevance: 3** — the closest round-2 setting to the application: a **140M encoder-decoder, denoising (BART) objective, on code**. It covers Q1 (merge granularity across punctuation and whitespace, UnigramLM vs BPE, transfer across languages), Q2/Q3 (a 10K vocabulary beats 50K at ~140M) and Q4 (shorter is not better for generation).
**Read:** full text (§1–8, App. A–D incl. Table 6 numbers)

## Summary
The paper takes PLBART as a fixed test bed: a 6+6-layer, d=768 encoder-decoder (140M) with a denoising objective, pre-trained for 100k updates on 230M Python and 470M Java functions plus 47M StackOverflow texts. It changes one subtokenization option at a time and fine-tunes on 8 code task/language cells (generation, summarization, translation with CodeBLEU and computational accuracy, clone detection). Options are: how complex a composite token may be (Levels 0–4, from "no merges across punctuation or whitespace" to "arbitrary"), BPE vs UnigramLM, vocabulary size 50K/10K/2K, and training the tokenizer on one language vs both. Merging only runs of punctuation (e.g. `])`, "Level 1", named CodeBPE/CodeUnigramLM) cuts length by 17% with no quality loss. Unrestricted composites cut length by ~40% but significantly hurt code generation and translation. UnigramLM is equal or slightly better than BPE. A 10K vocabulary improves some generative tasks over 50K, at a 3–19% length cost and with a smaller model.

## Key points
- [V] Level 1 (punctuation-only composite tokens, 3.4% of the vocabulary) reduces average length by 17% (97 → 80.7) with no quality drop on any task (§3, Fig. 2).
- [V] Level 4 (arbitrary composites, 48.6% of the vocabulary) is 40% shorter than Level 0. It is significantly worse on code-generative tasks and similar or better on understanding tasks (clone detection) (§3).
- [V] With computational accuracy (fraction of translated programs passing tests), Level 4 falls from 65.3 to 54.3 (Py) and from 57.1 to 43.7 (Ja) against Level 0 (App. D, Table 6).
- [V] Syntactically correct outputs in Java→Python translation: Level 0 1226, Level 1 1239, Level 3 1163 (§3).
- [V] Vocabulary size at ~140M: 10K improves Java code generation over 50K (CodeBLEU 39.1 vs 38.2; 2K also 39.1). BPE 10K beats BPE 50K (38.9 vs 37.7). Clone detection gets worse as V shrinks (§5, Table 6).
- [V] The vocabulary arms are **not parameter-matched**: 139M (50K), 108M (10K), 102M (2K). The smaller-vocabulary models win on generation *with fewer parameters* (§5).
- [V] Sequence length cost of a smaller vocabulary: +9.5% (10K) and +33% (2K) vs 50K on pre-training data (§5).
- [V] UnigramLM beats BPE by about one standard deviation in three tasks and ties elsewhere. It aligns better with CamelCase/snake_case splits (Jaccard with native subtokens 26.6% vs 15.2%; 55.2% vs 47.9% after re-splitting) (§4).
- [P] Subtokenizers transfer across programming languages. A Python-only tokenizer lengthens Java by 6.5% (Level 0) and 13% (Level 4), and quality changes by at most one sd either way (§6).
- [P] Proposed mechanism: finer subtokens raise input–output subtoken overlap (Jaccard) in seq2seq tasks, making correct tokens easier to "copy". Rare, long composite tokens depress the frequencies, and so the embedding quality, of the basic subtokens (App. C).
- [P] Aggressive composites cause a failure mode in generation: a wrong "long" token (e.g. `range ( 0 ,`) commits the rest of the line (§3).
- [V] Compute: about 5K A100 and 4K V100 GPU-hours (Broader Impact).

## Verified quotes
> "Though such punctuation composite tokens constitute only 3.4% of the vocabulary, their use reduces average length by 17%: from 97 to 80.7"

> "The two extreme cases are no composite tokens (Level 0, equal to the baseline subtokenization) and unrestricted composite tokens complexity (Level 4, composite tokens constitute 48.6% of the vocabulary). The average sequence length in Level 4 is 40% less than that in Level 0."

> "in code-generative tasks (translation and generation), Level 4 performs significantly worse than Level 0, and in code understanding tasks, Level 4 is either similar / marginally worse than Level 0 (code summarization) or even significantly better (clone detection)."

> "65.3 67.3 67.0 56.7 54.3 65.7 66.1 68.3"

> "57.1 19.7 57.8 19.7 56.8 19.5 45.5 19.5 43.7 19.5"

> "Level 0 and Level 1 models generate a similar number of syntactically correct test code snippets: 1226 and 1239 correspondingly. At the same time, for the Level 3 model, this quantity only equals 1163."

> "38.2 38.2 37.3 37.5 36.7 39.1 39.1 38.6"

> "45.5 47.7 66.5 57.4 19.3 18.8 37.7 98.0"

> "45.5 48.1 66.5 57.2 19.5 19.2 38.9 97.9"

> "with the large vocabulary, sequences are shorter than with the smaller vocabulary by 9.5% (10K) and 33% (2K), but the model size is larger (139M for 50K, 108M for 10K, and 102M for 2K)."

> "In code generation, the medium vocabulary significantly outperforms the large one. Finally, in clone detection, decreasing the vocabulary size deteriorates quality."

> "The resulting score for UnigramLM, 26.6%, is much higher than for BPE, 15.2%."

> "UnigramLM's score, 55.2%, is still much higher than BPE's, 47.9%"

> "we use an encoder-decoder Transformer architecture with 6 layers in each part, with the model dimension of 768 and 12 heads (140M parameters)."

> "We pretrain all our PLBART models for 100k updates, as in the original paper."

> "Results on various subtokenization granularity, averaged over 4 finetuning runs (mean ± standard deviation)."

> "training the subtokenizer without Java (Only Py) shortens Python sequences marginally and increases Java sequences by 6.5% compared to the baseline subtokenizer trained on all data (Py+Ja)."

> "In our experiments the UnigramLM-10K subtokenizer was 0.5–2% more effective than the commonly-used BPE 50K in 5/8 experiments, but with 3.5–19% length increase."

> "10K and 2K subtokenizations are based on Level 1 preprocessing"

> "Both 2K and 10K subtokenizations use Level 0 preprocessing"

> "(∼5K Tesla A-100 GPU hours and ∼4K Tesla V-100 GPU hours at the internal cluster)."

> "and VOLT (Radford et al., 2018) automates the search of a proper subtoken vocabulary"

## Methods and evidence
- Data / setting: PLBART (BART-style denoising encoder-decoder, 6+6 layers, d=768, 140M at V=50K). Pre-training data: 230M Python + 470M Java functions + 47M NL texts, 100k updates, not reported in tokens or epochs. SentencePiece, trained on 10M sampled sequences. Comments are removed, and Python `\n`/indent/dedent become NEW_LINE/INDENT/DEDENT tokens (layout is *explicit*, much like SCMD's `↵<n>` codec). Sequences are clipped at 510 subtokens (250 for summarization).
- Baselines: UnigramLM 50K Level 0 (the paper's own baseline) and BPE 50K (the common practice).
- Evaluation: 8 task/language cells, 4 fine-tuning runs each (mean ± sd), **one pre-training run per subtokenizer**. "Significant" is judged by eye against the sd. App. C re-runs three tasks with byte-fair cropping, and the conclusions hold.
- Artifacts: none stated beyond the PLBART code it builds on.

## Limitations and caveats
- Conceded: only one model (PLBART), code only, only BPE vs UnigramLM (§8).
- Not conceded: every pre-training arm is a single run, so the reported variance covers fine-tuning noise only. Differences of ~1 CodeBLEU on a single pre-training may not survive a second pre-training seed.
- Not conceded: the vocabulary-size arms differ in total parameters (139M/108M/102M) and in sequence length. The 10K win is therefore a *joint* result: fewer embedding parameters, finer identifiers, more tokens per example. It supports "a smaller V does not hurt at ~100M". It does not isolate why.
- Internal inconsistency: Table 3's caption says the 10K/2K arms use Level 1 preprocessing, while Fig. 7's caption and Table 6's row labels say Level 0.
- Citation error: the related work attributes VOLT to "Radford et al., 2018" (VOLT is Xu et al. 2021). This is cosmetic, but it signals light copy-editing.
- The "stochastic subtokenization" dimension announced in §2 has no reported results anywhere in the text.
- Scale range validated: ~100–140M params, encoder-decoder, denoising objective, Python/Java plus NL, 100k updates. The data are much larger than 21M tokens; the epoch count is not reported.

## Contradictions and tensions
- [[dagan2024getting]]: **independent corroboration on code at a different scale.** Dagan, at 1.5B: removing pre-tokenization compresses ~30% better but is worse on pass@1. Chirkova, at 140M: arbitrary composite tokens are 40% shorter but significantly worse on generation and translation. Both find that merges across syntactic boundaries buy compression and cost generation. Chirkova adds a safe middle ground: punctuation-only merges give −17% length at no cost. Mirrored in dagan's note.
- [[liu2025superbpe]]: superword tokens help at 8B but lose on HumanEval. That is consistent with Chirkova's finding that cross-whitespace composites hurt code generation at 140M.
- [[chung2025exploiting]] (App. E) and [[tao2024scaling]] (data-limited arm prefers smaller V): consistent. At ~140M on code, 10K ≥ 50K on generative tasks even though the 10K model has 22% fewer parameters. This is a second small-scale datum that embedding parameters are worth little below ~200M. Mirrored in chung's note.
- [[dagan2024getting]]: Dagan finds vocabulary size 32k–256k irrelevant at 1.5B. Chirkova finds that going *down* to 10K helps some generation tasks at 140M. These are different ranges and scales, and they are not in conflict.
- [[goldman2024unpacking]], [[schmidt2024tokenization]]: Q4. Chirkova's shortest tokenizations (Level 3/4, 50K vs 10K) are not the best for generation, which adds a code datum to "compression is not a proxy". The authors' own recommendation weighs length (speed) against quality explicitly.
- **Plan row 3 ("Small-scale code evidence on how aggressive merges can be"):** answered for ~140M code models. Merge runs of punctuation freely (−17% length, no loss, syntactic validity unchanged). Allowing dots to attach to identifiers is task-dependent (−23 to −24%, hurts Java generation). Do not merge across whitespace or mix punctuation with identifiers for generation (−40% length, −11 to −13 points of computational accuracy). Smaller vocabularies (10K) are at least as good as 50K for generation. For a Lean tokenizer at 16k this points to allowing punctuation-run merges and keeping identifier/whitespace boundaries.
- (round 3) [[karampatsis2020big]] (ICSE 2020) independently corroborates the small-V result on code from a different model family and data scale. It trains a single-layer GRU LM with BPE at 2K/5K/10K on a 15.74M-token Java training set (up to 50 epochs), measuring per-token entropy normalised to lexer tokens. 2K is within 0.13 bits of 10K (4.90 vs 4.77), and better with project adaptation; 10K pulls ahead only at 1.44B tokens. The two agree that ~2K–10K is enough for code at small data. Neither is parameter-matched.

## Open questions
- Do the Level 1 and 10K results survive a second pre-training seed?
- Lean is heavier in Unicode notation and qualified names (`Finset.sum_le_sum`) than Python/Java. Is attaching dots to identifiers (Level 2) better or worse there? Qualified names are the premise identifiers that SCMD's pointer head must resolve.
- The input–output copying mechanism (App. C) suggests finer identifier subtokens help copying. Does that matter for a model that copies premise names from BASE?

## Leads for next round
- term: composite tokens / subtokenization granularity levels; native (CamelCase/snake_case) subtokenization; input–output subtoken overlap.
- cited: Ding et al. 2019, "A call for prudent choice of subword merge operations in NMT" (MT Summit) — 0–4K vocabularies beat large ones by up to 4 BLEU; Karampatsis et al. 2020, "Big code != big vocabulary" (ICSE); Bostrom & Durrett 2020 (UnigramLM > BPE for pretraining); Wang et al. 2021a (stochastic subtokenization for pretrained LMs); Iyer et al. 2019 / Shin et al. 2019 (code idioms); VOLT (Xu et al. 2021, mis-cited here).
- author: Nadezhda Chirkova (tokenization/OOV for code; also Chirkova & Troshin 2021, NAACL, OOV identifiers).
