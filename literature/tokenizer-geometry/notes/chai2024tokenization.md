# chai2024tokenization — Tokenization Falling Short: On Subword Robustness in Large Language Models

Yekun Chai, Yewei Fang, Qiwei Peng, Xuhong Li (Baidu / ModelBest / University of Copenhagen)
arXiv 2024 · arXiv:2406.11687 (v3, 4 Oct 2024, read; the PDF was fetched manually from arxiv.org/pdf/2406.11687v3) · `pdf/chai2024tokenization.pdf`. The acknowledgements thank "anonymous reviewers", but no venue is named in the text, so it is treated as a preprint.

**Tier: T4** — a preprint that evaluates off-the-shelf LLMs (Llama3-8B/70B, Mistral-7B, Mixtral-8x7B, GPT-4 Turbo) on probing tasks, with code and data released. Its causal claims are not supported by controlled evidence. "Scaling parameters mitigates the curse of tokenization" compares models that differ in data, training and vocabulary as well as size. "BPE-dropout mitigates it" rests on one fine-tuning run of Mistral-7B on synthetic, template-generated probe tasks, evaluated on the same templates and reported only as figures. There is no variance and no significance test, and the fine-tuning set size is stated inconsistently (111k in §6 vs "approximate 30k" in Limitations). The text is complete (v3, appendices A–D present), so the tier is not capped for truncation.
**Relevance: 1** — Q1 (a tokenizer caveat: token-internal structure is opaque; subword regularization as a remedy). It does not bear on Q2–Q4 or on small models. The smallest model tested is 7B.
**Read:** full text (§1–7, Limitations, App. A–D)

## Summary
The paper names "the curse of tokenization": subword LLMs are sensitive to typos and length variation and blind to the characters inside a token. It probes this with three groups of tasks. The first is complex problem solving: anagrams (BIG-bench Cycled Letters, Word Unscrambling) and LaTeX theorem identification (IMT). The second is token-structure probes: character count, n-th character, n-th character from the end, case conversion, common substrings, longest common substring and subsequence. The third is typographical variation, with character- and token-level permutation and noise injected into MMLU, TruthfulQA, GSM8K and HumanEval prompts. Bigger or stronger models (70B, GPT-4 Turbo) do better on most probes but still fail on character-level tasks. All models are more sensitive to noise than to reordering, and more to character-level than token-level perturbation. Finally, Mistral-7B is post-trained for 5 epochs on synthetic probe data with BPE-dropout p ∈ {0, 0.2, 0.4, 0.6, 0.8}. p = 0.2 "frequently surpasses" the baseline, and p ≥ 0.6 is worse.

## Key points
- [V] Illustrative embedding non-compositionality: cos("assignment", "assign"+"ment") = 0.21 and cos("import", "im"+"port") = 0.13 (Fig. 1). **The model whose embeddings were used is not stated.**
- [V] Few-shot examples substitute for size on the intra-token probes. Llama3-8B character count goes from 0% (0-shot) to 81% (3-shot). Llama3-70B n-th character goes from 1% to 55% (§4.1).
- [V] LaTeX theorem identification (54 problems): Llama3-70B 62.26% zero-shot and 79.25% one-shot, with non-monotone gains in shots (Table 1).
- [P] LLMs are more sensitive to noise (insertion/deletion/replacement) than to reordering, and to character-level than token-level perturbation, on all four benchmarks (§5, Fig. 6).
- [P] "Scaling mitigates" is supported only by cross-family comparisons (8B vs 70B vs Mixtral vs GPT-4) that also differ in data and tokenizer (Llama3 V = 128,256; Mistral V = 32,000) (§3–4, App. B.1). It is not a controlled scaling result.
- [V] BPE-dropout at moderate p (0.2) "frequently surpasses" the no-dropout baseline on the probe tasks after 5 epochs of post-training. Higher p (0.6, 0.8) is worse, which the authors attribute to insufficient training (§6, Figs. 7–8).
- [V] BPE-dropout set-up: Mistral-7B, AdamW β2 = 0.95, peak LR 5e-5, 5 epochs, global batch 16, 4096-token packed context (§6).
- [V] Internal inconsistency: the training set is 111k examples in §6 (Table 2: 111,070) but "approximate 30k" in Limitations.

## Verified quotes
> "“assignment” decomposed into “assign” and “ment” shows a cosine similarity of 0.21 and an angle of 78.16°."

> "“import” decomposed into “im” and “port” shows a cosine similarity of 0.13 and an angle of 82.47°."

> "Llama3-8B's accuracy improves from 0% in the zero-shot setting to 81% in the three-shot setting."

> "Llama3-70B, for instance, improves from 1% in the zero-shot setting to 55% in the three-shot setting."

> "achieving a score of 62.26% in the zero-shot setting and improving to 79.25% with one-shot learning."

> "Across all datasets and models, there is a consistent trend showing that LLMs are much more sensitive to noise (solid lines) than to reordering (dashed lines)."

> "The results indicated that models generally performed better with token-level permutations than with character-level shuffles and noise injection."

> "Our findings reveal that scaling model parameters can mitigate the issue of tokenization; however, LLMs still suffer from biases induced by typos and other text format variations."

> "Llama3-8B is a dense pretrained model with a vocab size of 128256"

> "Mistral-7B (Jiang et al., 2023) is a dense model with a vocab size of 32000"

> "Interestingly, the introduction of a moderate"

> "BPE-dropout rate (p = 0.2) frequently surpasses the baseline, highlighting the benefits of inducing variability during tokenization."

> "Our analysis reveals that higher dropout rates (p = 0.6 and p = 0.8) exhibit relatively lower performance across most tasks. This decline can be attributed to insufficient training, as the dataset was trained for only five epochs."

> "we post-train Mistral-7B (Jiang et al., 2023) on the training split for 5 epochs with a global batch size of 16."

> "For the training data, we synthesized a dataset consisting of 111k examples specifically designed for RQ2."

> "of approximate 30k examples."

> "Initially, we manually collected a set of around 300 words from the web"

## Methods and evidence
- Data / setting: evaluation of pretrained LLMs (7B–70B plus GPT-4 Turbo) on BIG-bench anagram and IMT tasks, synthetic probe tasks built from ~300 hand-collected words, and perturbed MMLU/TruthfulQA/GSM8K/HumanEval. Post-training: Mistral-7B on template-generated probe data with BPE-dropout.
- Baselines: unperturbed performance; p = 0 (no dropout) for the BPE-dropout arm.
- Evaluation: exact match; pass@1 for HumanEval at temperature 0.2. Temperature 0 elsewhere. No seeds, no variance, no significance tests. Results are mostly figures, with few numbers in the text. The BPE-dropout test set is drawn from the same templates and ~300-word pool as training, so it is not an out-of-distribution test of robustness.
- Artifacts: code and data at github.com/FloatAI/TKEval (stated).

## Limitations and caveats
- Conceded: synthetic data may lack diversity; BPE-dropout adds variance; only character/token typos are covered; generalization is unclear.
- Not conceded: the "scaling mitigates" claim is confounded by model family, data and tokenizer (Llama3's 128k vs Mistral's 32k vocabulary). The paper never holds the tokenizer or the data fixed while varying size.
- Not conceded: BPE-dropout is applied only at *post-training* of a model pre-trained without it. The authors themselves say the high-p arms are under-trained. So the result is about adapting a 7B model to a noisier segmentation, not about pre-training with subword regularization.
- Not conceded: Fig. 1's cosine similarities come from an unnamed model and are a single illustrative pair. A sum of two subword embeddings is not expected to equal the whole-word embedding in any standard architecture.
- Scale range: ≥7B pretrained LLMs only; English; natural language plus some LaTeX and HumanEval. **Nothing below 7B.**

## Contradictions and tensions
- [[goldman2024unpacking]]: both claim larger models compensate better for tokenization deficits. Goldman shows it with a controlled design (same data, same tokenizer family, 10M/128M/1B); Chai's evidence is cross-family and uncontrolled. Goldman is the one to cite for scale-dependent tokenizer sensitivity.
- [[xue2022byt5]]: consistent in direction. A parameter-matched byte model is far more robust to case noise and repetitions than a subword model (ByT5 Table 6). ByT5 is the controlled version of Chai's robustness claim.
- [[land2024fishing]] and [[dagan2024getting]] recommend boundary-robustness tools (token healing, BPE-dropout). Chai adds weak evidence that BPE-dropout at p ≈ 0.2 helps character-structure tasks after post-training, and that p ≥ 0.6 hurts within a 5-epoch budget.
- `provilkov2020bpe` (round-2 plan row 5; not yet read in this KB): Chai uses Provilkov's method in a post-training setting. Provilkov's original evidence is from MT training from scratch.
- **Plan row 9 ("If small models are *more* tokenizer-sensitive, round 1's null vocabulary effects (≥350M) do not transfer down"):** **not answered by this paper.** It tests nothing below 7B, and its "scaling helps" comparison is confounded. The row is better served by [[goldman2024unpacking]] (a controlled 10M–1B design with larger relative drops at 10M) and [[xue2022byt5]] (byte vs subword gaps largest at Small/Base). The lead that motivated the row (small models compensate less) is supported by those two papers, not by this one.

## Open questions
- Does BPE-dropout *during pre-training* at small scale help robustness or pointer/copy behaviour when data repeat ~100×? That is the multi-epoch regularization question in plan row 5. Chai does not test it.
- Are character-structure probes relevant to formal code, where identifiers are copied whole rather than spelled?

## Leads for next round
- term: "curse of tokenization"; intra-token vs inter-token probing; character-level vs token-level typographical variation.
- cited: Cao et al. 2023, "Unnatural error correction: GPT-4 can almost perfectly handle unnatural scrambled text" (EMNLP 2023); Provilkov et al. 2020 (BPE-dropout); Rust et al. 2023 (pixel LMs, tokenizer-free); Chai et al. 2024 (autoregressive pre-training on pixels); Aghajanyan et al. 2022 (HTLM, length unawareness).
- author: Yekun Chai (tokenization/pixel-based LMs, Baidu).
