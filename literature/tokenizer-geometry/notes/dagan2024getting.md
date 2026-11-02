# dagan2024getting — Getting the most out of your tokenizer for pre-training and domain adaptation

Gautier Dagan, Gabriel Synnaeve, Baptiste Rozière (Edinburgh / Meta AI)
ICML 2024 (per the citation in liu2025superbpe; KB metadata still says arXiv preprint) · arXiv:2402.01035 (v2 read) · `pdf/dagan2024getting.pdf`

**Tier: T2** — ICML 2024 paper from the Code Llama group with large controlled runs (1.5B/7B, 500B tokens per arm), pass@k with n=200 samples; but single seed per arm, very few from-scratch arms, and one internal inconsistency in the base-model token count.
**Relevance: 3** — Q1 (tokenizer training data, pre-tokenization regex, whitespace), Q2/Q3 (inference- and memory-optimal vocabulary size vs model size, M(v)=2·dim·v), Q4 (compression vs code pass@k, Rényi entropy on code).
**Read:** full text incl. appendices B, H, I, J, K, L

## Summary
The paper studies three levers on a BPE tokenizer's in-domain compression — training-data mix, pre-tokenization regex, vocabulary size — on code. Compression is measured as Normalized Sequence Length (NSL) against the Llama tokenizer. It derives inference-time-optimal and memory-optimal vocabulary sizes from measured latency and a KV-cache+embedding memory model, finding both grow with model size. With GPT-2-XL-shaped 1.5B models (and three 7B Llama-2 runs) fine-tuned for 500B code tokens, it shows the tokenizer of a pre-trained LLM can be swapped (with Fast Vocabulary Transfer init) with negligible pass@1 loss once >50B tokens are seen. Vocabulary size 32k→256k has no significant effect on HumanEval pass@1, while removing pre-tokenization (the "Identity" regex) gives the best compression but clearly worse code generation. Rényi entropy correlates *negatively* with code pass@1, reversing a prior MT finding.

## Key points
- [V] In-domain tokenizer data matters but modestly: varying the code/multilingual share of 10B training characters moves per-subset NSL by only ~5–6 points (§2.3, Fig. 2).
- [V] Maximal compression hurts: the no-pretokenization "Identity" 32k tokenizer compresses code 30% better than Llama's yet is "significantly worse on all metrics" (§3, Table 2).
- [P] In Table 2 the Identity arm is the lowest HumanEval/MBPP pass@1 under every starting checkpoint (random, NL, Code), while Punct and GPT-4 regexes at 32k match or slightly exceed the Llama tokenizer (Table 2; cell values not reused here because pdftotext splits the table cells).
- [V] Vocabulary size 32k/64k/128k/256k with the GPT-4 regex on the 1.5B model: Pearson r(vocab, HumanEval pass@1) = −0.13, p = 0.87 — the authors reject "larger vocab hurts" at this scale (§3.2, Table 3; four data points).
- [V] Tokenizer swap in fine-tuning recovers after ~50B tokens: at 5B tokens Punct-NL trails Llama-NL, by 50B the gap "almost disappears and even inverts" (§3.1, Fig. 6).
- [V] Compression gains saturate: code NSL gains "exponentially decrease" with vocabulary size from 10k to 256k (§2.5.1, Fig. 4 top-left).
- [V] Inference-optimal vocabulary grows with model size (time-optimal); memory-optimal vocabulary depends on batch and sequence length, with extra embedding memory M(v) = 2·dim·v for untied input/output matrices; for short sequences and batch 1 a larger vocabulary is not worth its memory (§2.5.1, Fig. 4 bottom).
- [V] Embedding-share geometry: enlarging the vocabulary barely changes a 70B model but "has a much larger effect" on the parameter count of a 1.5B model (App. B, Fig. 7).
- [V] Rényi entropy (α = 2.5) correlates negatively with code pass@1 (HumanEval r = −0.7765, p = 0.040; MBPP r = −0.9007, p = 0.0057), opposite to Zouhar et al.'s MT result; Identity has the highest Rényi entropy and the worst performance (App. I).
- [V] Token healing matters a lot for tokenizers whose tokens span whitespace/newlines (Identity), negligibly for tokenizers with clean word boundaries (App. L.1).
- [V] Freezing everything except embedding/output layers after a tokenizer swap is worse than full fine-tuning (App. K).
- [P] Recommendation: GPT-4-style regex (digits capped at 3, punctuation allowed to prefix words) as the best compression/performance trade-off; Punct sometimes beats it but compresses ~5% worse (§5).
- [P] Starting from a pre-trained base beats training from scratch with the same tokenizer and data (Table 2, "R" rows vs "NL" rows).

## Verified quotes
> "We also observe that the NSL on any given subset only varies by 5 to 6 percentage points."

> "Compared to the Llama tokenizer, the 32k Identity model compresses code 30% more efficiently but its downstream performance is significantly worse on all metrics."

> "Calculating the Pearson correlation coefficient between the tokenizer vocabulary size and HumanEval Pass@1, results in a correlation coefficient of −0.13 with a p-value of 0.87."

> "we do not find that the vocabulary size (at this magnitude) to have an impact on end-goal performance and reject the hypothesis that larger vocabulary sizes decrease task performance."

> "While we find a large difference between Punct NL and Llama NL when trained on only 5B tokens, this difference almost disappears and even inverts (on Pass@1) after 50B tokens."

> "The gains in compression exponentially decrease as the vocabulary size increases"

> "We find optimal inference time vocabulary size to grow with the size of the LLM."

> "For short sequences (l32k = 1000) and small batches (b = 1) the gains in compression from expanding the vocabulary is not worth the additional memory costs it incurs."

> "M (v) = 2 ∗ dim ∗ v"

> "While increasing the vocabulary size for smaller models, such as a GPT-2 XL 1.5B model, has a much larger effect on the total number of parameters."

> "We found a significant negative correlation between Rényi entropy and Human Eval Pass@1 (Pearson r = −0.7765, p = 0.040) and MBPP Pass@1 (Pearson r = −0.9007, p = 0.0057)."

> "We find token healing to have a negligible effect on tokenizers with well-defined word/token boundaries, however token healing has a large impact on tokenizers such as the Identity tokenizer where alphanumeric tokens are allowed to include new lines and spaces"

> "We find freezing weights to be an ineffective strategy to aligning the vocabulary-specific weights of the model with its internal structure."

> "We showed that BPE tokenizers can compress code sequences by more than 40% compared to the Llama tokenizer, and more than 25% without any performance degradation (using GPT-4 256k)."

> "NL 1.5B is trained for 1T tokens on a general data-mix resembling that of Llama 2"

> "NL 1.5B is trained for 2T tokens on a general data-mix resembling that of Llama 2"

## Methods and evidence
- Data / setting: tokenizers trained with HF `tokenizers` BPE on 10B characters (70% code / 30% English for the code tokenizers); held-out 1,000 files per language/subset (30 programming languages, 28 NL languages). Models: GPT-2-XL-shaped 1.5B (NL base: 1T or 2T tokens — see Limitations; Code base: +500B code tokens), fine-tuned 500B tokens per arm; three Llama-2-7B arms at 80k vocab, 500B tokens. Vocab sizes 10k–256k for compression, 32k–256k for downstream.
- Baselines: Llama tokenizer (kept, as Code Llama did), Code Llama 7B, from-scratch ("R") arms for Identity and GPT-4 only.
- Evaluation: HumanEval, MBPP, n = 200 samples/problem, T = 0.6, top-p 0.95, Codex unbiased pass@k estimator; token-equivalent (500B tokens) main comparison, word-equivalent in App. J. One run per configuration; no seed variance.
- Artifacts: none stated in the text read.

## Limitations and caveats
- Single seed per configuration; the pass@1 differences between regexes (≈1–3 points) are within what seed variance commonly produces at this scale, and no interval is given. The vocab-size null (Table 3) rests on 4 points.
- Internal inconsistency: §3 says NL 1.5B was trained for 1T tokens, App. H says 2T.
- The abstract's "experiments on models trained from scratch" rests on two from-scratch arms (Identity-R, GPT-4-R) at 32k; almost all findings are about swapping the tokenizer of a pre-trained model during continued training.
- The inference/memory-optimal vocabulary analysis is hardware- and software-specific (authors concede) and assumes untied embeddings in M(v).
- Scale: 1.5B–7B, 500B tokens per arm, single-pass code — orders of magnitude from a 47M/145M model on ~21M tokens × 100 epochs. The ">50B tokens to adapt" threshold does not transfer to small data.
- Downstream is only HumanEval/MBPP (Python function synthesis), short prompts.

## Contradictions and tensions
- [[zouhar2023tokenization]]: Zouhar et al. report Rényi entropy correlates positively with MT BLEU; this paper finds a significant *negative* correlation with code pass@1 (App. I). Direct contradiction on Q4's proxy, domain-dependent.
- [[ali2023tokenizer]]: Ali et al. find English 33k best and larger vocabularies costlier with no gain; this paper finds vocab size 32k–256k makes no difference on code at 1.5B. Consistent on "bigger is not better downstream", but Ali measured it at from-scratch pretraining, Dagan at fine-tuning after a swap.
- [[liu2025superbpe]]: agrees that naive removal of whitespace pre-tokenization hurts (Liu cites this paper), but shows a staged curriculum (subwords first, then superwords) improves downstream at 8B — so "Identity is bad" is about the greedy BPE path, not about cross-whitespace tokens per se.
- [[land2024fishing]]: both recommend token-boundary robustness tools (token healing, BPE-dropout).
- [[chirkova2023codebpe]] (round 2): independent small-scale code corroboration. At 140M (PLBART, denoising encoder-decoder), arbitrary composite tokens across whitespace are 40% shorter but significantly worse on code generation and translation (computational accuracy −11 to −13 points). Punctuation-only merges give −17% length at no cost. This is the same shape as the Identity-regex result here, one order of magnitude smaller in scale.
- (round 3) [[singh2024tokenization]] (T3): the recommended GPT-4/cl100k regex caps digit runs at 3 and chunks them **left-to-right**. Singh shows that this exact scheme costs GPT-3.5 22 points on multi-digit addition against right-to-left chunking (75.6% vs 97.8%, inference-time), because chunk boundaries misalign between operands and result. There is no conflict on code pass@1, which rarely needs multi-digit arithmetic. For numeric or index-heavy corpora, however, prefer R2L grouping or single digits over the cl100k default.

## Open questions
- Does the negative Rényi–pass@1 relation hold for formal languages (Lean), and is it confounded with the Identity arm alone (5–7 points)?
- With tied embeddings M(v) halves; at 47M params the embedding share (not KV-cache) dominates — the memory-optimal analysis should be redone for that regime.

## Leads for next round
- term: Normalized Sequence Length (NSL), bytes per token, effective context size, "token-equivalent vs word-equivalent" comparison, Fast Vocabulary Transfer (FVT), VIPI, token healing, pre-tokenization regex (GPT-2 / GPT-4 cl100k / Punct).
- cited: Chirkova & Troshin 2023 (CodeBPE — code subtokenization, up to 17%/40% shorter sequences without loss); Gowda & May 2020 (finding the optimal vocabulary size for NMT); Gee et al. 2022 (FVT); Mosin et al. 2023 (VIPI); Goyal et al. 2023 (pause tokens — compression reduces per-text compute); Liang et al. 2023 (XLM-V vocabulary scaling); Rust et al. 2021 (monolingual vs multilingual tokenizers); Nogueira et al. 2021 / Thawani et al. 2021 (digit tokenization and arithmetic); Fried et al. 2023 (InCoder tokenizer, crosses whitespace).
- author: Gautier Dagan; Baptiste Rozière (Code Llama).
