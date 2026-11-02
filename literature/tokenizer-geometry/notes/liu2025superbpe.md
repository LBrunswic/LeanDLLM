# liu2025superbpe — SuperBPE: Space Travel for Language Models

Alisa Liu, Jonathan Hayase, Valentin Hofmann, Sewoong Oh, Noah A. Smith, Yejin Choi (UW / NVIDIA / AI2)
COLM 2025 (header of arXiv v3 reads "Published as a conference paper at COLM 2025"; KB metadata says preprint) · arXiv:2503.13423 · `pdf/liu2025superbpe.pdf`

**Tier: T2** — peer-reviewed (COLM 2025), strong controlled design (model size, vocab, train FLOPs and byte-context fixed; only the vocabulary algorithm varies), McNemar significance per task, code/tokenizers released; but one run per arm at 8B, no independent replication in this KB yet, and all evidence is English web text at ≥680M.
**Relevance: 2** — Q1 (pre-tokenization as a design lever; tokenizer-training data size, dedup and long-document caveats), Q4 (compression is not monotone in downstream quality; BPB and task rankings disagree), Q3 marginally (compute scaling with bytes/token ratio α).
**Read:** full text incl. appendices A.1, B.1, B.4, C

## Summary
SuperBPE adds a two-stage pre-tokenization curriculum to BPE: up to a transition point t it learns ordinary whitespace-bounded subwords, after it lifts whitespace pre-tokenization so merges can span words ("superwords"). At a 200k vocabulary this raises encoding efficiency from 4.45 to 6.63 bytes/token on held-out OLMo-2 data, beyond the 4.68 bytes/token ceiling any whitespace-bounded BPE can reach. Pretraining 8B models from scratch with fixed parameters, vocabulary, byte-context and train FLOPs, the t = 180k SuperBPE model beats BPE by +4.0% averaged over 30 tasks (wins 25/30) with 27% less inference compute. BPB is essentially equal (and slightly worse for SuperBPE-8B), so the gain is attributed to a more uniform per-token difficulty distribution. The most compressive tokenizer (t = 80k) is not the best for downstream quality.

## Key points
- [V] Whitespace-bounded BPE saturates early: 4.45 bytes/token at 200k vocab against a hard ceiling of 4.68 (the mean word length); SuperBPE passes that ceiling at ~12k vocab, reaching 5.55 at 50k and 6.63 at 200k (§2.3, Fig. 1).
- [V] 8B, 200k vocab, ~330B tokens, fixed train FLOPs: SuperBPE (t = 180k) +4.0% average over 30 tasks, +8.2% MMLU, wins 25/30, 27% less inference compute (Abstract, §3.2, Table 1).
- [V] Compression is not the objective: the most encoding-efficient transition t = 80k gives +3.1% (and −35% inference compute), less than t = 180k; "higher compression does not necessarily improve performance" (§3.2, fn. 7).
- [V] Language-modelling loss does not rank models the way tasks do: final BPB 0.7465 (BPE 8B) / 0.7482 (SuperBPE 8B) / 0.7445 (SuperBPE 11B) (§4.1).
- [V] Excluding just three very common tokens (the, of, to), SuperBPE's BPB becomes 0.02 lower than BPE's — the BPB gap is carried by a few trivially predictable tokens (§4.2).
- [V] Vocabulary utilisation: BPE needs only 57% of its tokens to cover 99% of data (long tail of rare tokens); SuperBPE needs 90% (t = 80k) / 70% (t = 180k) (App. C.2).
- [V] Tokenizer-training data: beyond ~10 MB, more data did not change encoding efficiency; they nonetheless used 10 GB (App. A.1.1).
- [V] Tokenizer-training caveat: extremely long / duplicated documents (one paper duplicated 2,224 times in one document) produce odd tokens; they truncate the longest 1% of documents and cap superwords at 4 words (App. A.1.1–A.1.2).
- [V] Naive removal of whitespace pre-tokenization is worse than the curriculum, because greedy BPE makes early cross-word merges of word-ends with next-word-starts (§2.3).
- [V] Scaling (680M, 1.9B; ~20–80 tokens/param): matching parameter count, SuperBPE has lower BPB only in the under-trained regime; in the over-trained regime it is worse than BPE, while the inference-compute-matched larger SuperBPE model is best (§4.3, App. B.4.3).
- [P] Coding is the exception: HumanEval pass@10 is one of the five tasks where SuperBPE is lower than BPE (not significant), MBPP slightly higher (Table 1).
- [P] Prompt-boundary distortion: whitespace pre-tokenization partly protects the prompt/completion boundary for English but "cannot fix the underlying issue" for programming languages and constrained generation; fixes are BPE-dropout, token healing, or segmentation enumeration (App. C.3).
- [V] Compute arithmetic for a tokenizer α× more efficient: 1/α² attention compute, 1/α non-attention compute and activation memory, at fixed byte context (App. B.4).
- [V] Digits pre-tokenized in right-aligned groups of 3 in both arms (App. A.1.3).

## Verified quotes
> "BPE quickly plateaus around a vocabulary size of ∼50K, achieving 4.45 bytes-per-token at a vocabulary size of 200k."

> "SuperBPE exceeds this upper bound with a mere ∼12k vocabulary size and reaches 5.55 bytes-per-token at 50K and 6.63 at 200k."

> "Our model trained with SuperBPE achieves an average +4.0% absolute improvement over the BPE baseline across 30 downstream tasks (including +8.2% on MMLU), while simultaneously requiring 27% less compute at inference time."

> "outperforms the baseline by 4.0% on average and wins on 25 of 30 individual tasks."

> "When using the most encoding-efficient transition point, i.e., t = 80k, we see a +3.1% task improvement over BPE and inference compute reduced by 35%."

> "providing further evidence that higher compression does not necessarily improve performance."

> "We find that BPE 8B, SuperBPE 8B (t = 180k), and SuperBPE 11B attain 0.7465, 0.7482, and 0.7445 BPB, respectively, at the end of training."

> "the ranking of models according to BPB and downstream task performance are not consistent."

> "When excluding these three token types alone, the BPB ranking reverses, with SuperBPE achieving 0.02 lower BPB than BPE."

> "For BPE, the relation is striking—only 57% of tokens are needed to encode 99% of the data!"

> "For t = 80k and t = 180k, this statistic is 90% and 70% of tokens, respectively."

> "We use a 10 GB subset because early experiments showed that data beyond even ∼10 MB does not make a difference in the resulting tokenizer’s encoding efficiency."

> "a full academic paper (specifically Veluri et al., 2023) is duplicated 2,224 times back-to-back inside one document"

> "we enforce an upper bound of 4 words in our tokens."

> "Since BPE is a greedy algorithm, completely disabling whitespace pretokenization may cause it to make highly suboptimal choices early on."

> "In the over-trained regime, the ranking from worst to best is SuperBPE (matching parameter count), BPE, and SuperBPE (matching inference compute)."

> "We train 680M and 1.9B sized BPE models on various numbers of tokens—ranging from ≈ 20 to ≈ 80 tokens per parameter—to establish a baseline scaling trend."

> "A 1/α2 reduction in attention compute."

> "However, there are many settings where whitespace pretokenization cannot fix the underlying issue, including natural languages that do not use whitespace to separate words (like Chinese and Japanese), programming languages, and constrained generation"

## Methods and evidence
- Data / setting: HF `tokenizers`, trained on a 10 GB uniform sample of OLMo-2 stage-2 mix (English web + curated); vocab 200k fixed for LM experiments; transition points t ∈ {80k, 160k, 180k}. Models: OLMo-2 7B config → 8.12B params (vocab-enlarged), ~330B tokens, fixed byte context; plus an 11B SuperBPE arm matched on train + inference compute; scaling at 680M/912M and 1.9B/2.5B, 0.5×–4× base tokens.
- Baselines: BPE with GPT-2-style whitespace regex (contractions rule removed); BPE without pre-tokenization (compression only).
- Evaluation: 30 tasks (knowledge, math, code, reading comprehension, commonsense, string manipulation), McNemar test per task; BPB on held-out pretraining data. One training run per arm; no seed variance. Downstream not reported for small scaling models ("too noisy").
- Artifacts: code and tokenizers at superbpe.github.io.

## Limitations and caveats
- Single run per arm at 8B; the +4.0% average and per-task McNemar tests account for evaluation sampling, not training-seed variance.
- Abstract vs tables: the abstract's "up to 33% fewer tokens" is the most-efficient tokenizer (t = 80k), while the headline +4.0% is t = 180k, whose inference saving is 27% — the abstract pairs them correctly on inspection but readers can conflate them. No numeric overclaim found.
- Evidence is English natural language; the one code task family (HumanEval) goes slightly the other way, and the authors note pre-tokenization cannot protect prompt boundaries in programming languages. Transfer to Lean is unestablished; in Lean, "superwords" would span identifiers, operators and tactic syntax where whitespace/indentation is semantic.
- Scaling result is unfavourable for the parameter-matched setting when over-trained (many tokens per parameter) — a heavily multi-epoch small model is the over-trained regime.
- Smallest model 680M; 200k vocabulary — far from a 16k vocabulary on 47M/145M params, where a 200k embedding would dominate the parameter budget.

## Contradictions and tensions
- [[dagan2024getting]]: Dagan finds removing pre-tokenization (Identity) hurts code generation; SuperBPE agrees for the naive version but shows a staged curriculum helps on English — tension on whether cross-whitespace tokens are harmful per se or only the greedy path to them. Unresolved for code, where SuperBPE's own HumanEval result is slightly negative.
- [[ali2023tokenizer]]: both find intrinsic compression metrics do not reliably predict downstream quality (fertility/parity there, bytes/token here).
- [[schmidt2024tokenization]]: cited by this paper (fn. 7) as prior evidence that compression is not what matters; consistent.
- [[land2024fishing]]: this paper hypothesises (App. C.2) that SuperBPE's flatter frequency tail reduces glitch tokens; untested.

## Open questions
- Does a curriculum like SuperBPE help on formal/code text if superwords are constrained to syntactic units (e.g. tactic + argument patterns) rather than raw whitespace spans?
- In the over-trained, parameter-matched regime SuperBPE loses on BPB; what happens under ~100-epoch data repetition?
- Does per-token-difficulty uniformity matter for masked diffusion, where every position is predicted in parallel?

## Leads for next round
- term: superword tokens, pretokenization curriculum, transition point, bits-per-byte (BPB), per-token difficulty distribution, prompt-boundary problem, token healing, segmentation enumeration.
- cited: Schmidt et al. 2024 (Tokenization is more than compression); Goldman et al. 2024 (Unpacking tokenization: compression vs performance); Gallé 2019 (power of shorter sequences); Huang et al. 2025 (over-tokenized transformers — decoupled input/output vocab, n-gram input tokens); Tao et al. 2024 (vocabulary scaling law, cited for 200k at 8B); Pagnoni et al. 2024 (BLT, fixed byte context); Hayase et al. 2024 (data mixture inference from BPE merges); Gee et al. 2023 (multi-word tokenization); Singh & Strouse 2024 (right-to-left digit grouping); Phan et al. 2024 / Vieira et al. 2024 (exact prompt-boundary correction); Sims et al. 2025 (merge dropout).
- author: Alisa Liu, Jonathan Hayase, Valentin Hofmann.
