# uzan2024greed — Greed is All You Need: An Evaluation of Tokenizer Inference Methods

Omri Uzan, Craig W. Schmidt, Chris Tanner, Yuval Pinter (Ben-Gurion / Kensho / MIT)
ACL 2024 (Volume 2: Short Papers), pp. 813–822 — venue taken from the full citation in [[reddy2025how]]'s reference list; the archived arXiv v2 text carries no venue footer, but it thanks "the anonymous reviewers" · arXiv:2403.01289 · `pdf/uzan2024greed.pdf`

**Tier: T2** — a peer-reviewed short paper whose claims stay within its evidence. The experiment is a controlled, deterministic comparison (same vocabulary, varied inference), released as a benchmark with code and data, and the observations are consistent across three vocabulary sizes. What limits it is scope rather than soundness: it evaluates intrinsically only, on English morphology and cognition, and trains no model. Not independently replicated, but its suite is reused by [[reddy2025how]].
**Relevance: 1** — Q1 (the inference/segmentation method as a knob separate from vocabulary training) and, weakly, Q4 (inter-metric correlations). No LM evaluation and no code or formal-language data.
**Read:** full text (including appendices A–C)

## Summary
The paper separates a tokenizer's *vocabulary* from its *inference method* (how a pre-token is segmented with that vocabulary). It evaluates seven inference methods: greedy longest-prefix / longest-suffix / longest-token, BPE merge rules (deterministic and dropout), and likelihood-based (Unigram likelihood, least-tokens). These are applied to four vocabularies (BPE, WordPiece, UnigramLM, SaGe) at 32,768 / 40,960 / 49,152 tokens, trained on MiniPile with identical byte-level pre-tokenization. The evaluation is a new intrinsic suite: morphological alignment over seven resources, cognitive plausibility, Rényi efficiency, tokens per word, and the share of pre-tokens segmented differently from the default. For BPE and WordPiece, greedy longest-prefix/longest-token segmentations align much better with morphology than BPE's own merge rules while leaving compression essentially unchanged. SaGe is best on morphology. The inference method changes only a small fraction of pre-tokens for the deterministic methods.

## Key points
- [V] Headline: for the most common tokenizers, greedy inference "performs surprisingly well" (Abstract).
- [V] BPE-40K morphological alignment: longest prefix .8584, longest token .8738, against the default deterministic merges .6309 and dropout .6081 (Table 3).
- [V] Compression is nearly invariant to the deterministic inference method. BPE-40K tokens per word: least tokens 1.4237, merges 1.4308, longest prefix 1.4273. BPE-dropout rises to 1.5793 (Table 3).
- [V] The share of pre-tokens segmented differently from BPE's default is .0382–.0502 for the greedy / least-token methods and .1313 for dropout (Table 3, "Decoding diff").
- [V] The authors state that the inference methods "do not change much of the token" sequences (§4).
- [V] Likelihood-based inference scores poorly on Rényi efficiency; dropout scores well (§4).
- [V] Part of BPE's morphology deficit relative to UnigramLM "can be attributed not to the vocabulary but to the" inference method (§4).
- [V] Across tokenizers and inference methods, tokens-per-word correlates −.9588 with cognitive plausibility and +.5726 with morphological alignment (App. C, Table 7).
- [V] All key observations are consistent across the 32K / 40K / 49K vocabularies (§4; App. A, Table 4).
- [P] For Q1: at a fixed vocabulary, the lever this paper finds is *alignment to linguistic units*, not compression. Compression moves by <1% across the deterministic methods [d: 1.4237 vs 1.4308 = 0.5%].
- [P] Scale caveat: no model trained. English only, MiniPile-trained vocabularies of 32K–49K, byte-level HF pre-tokenization. Morphological gold standards have no analogue for Lean identifiers.

## Verified quotes
> "performs surprisingly well; and that SaGe, a"

> "We train vocabularies of sizes 32,768, 40,960, and 49,152, using the HuggingFace"

> "Tokenizers library, with identical pre-tokenization,"

> ".8584"

> ".8738"

> ".6309"

> ".6081"

> "1.4237"

> "1.4308"

> "1.4273"

> "1.5793"

> ".0382"

> ".0502"

> ".1313"

> "inference methods do not change much of the token"

> "Finally, we observe that likelihood-based inference performs poorly in terms of Rényi efficieny,"

> "can be attributed not to the vocabulary but to the"

> "−.9588"

> ".5726"

> "all our key observations are consistent across vocabulary sizes"

> "Our evaluation is limited to intrinsic measures."

## Methods and evidence
- Data / setting: MiniPile train split for vocabulary construction; MiniPile test split for Rényi efficiency, tokens per word and decoding diff; morphological resources (LADEC, MorphoLex, MorphyNet, DagoBert, UniMorph, UnBlend, CompoundPiece) and the Beinborn & Pinter cognitive data. UnigramLM initialised from 1M n-grams; SaGe from a 262K Unigram vocabulary.
- Baselines: each tokenizer's default inference method.
- Evaluation: deterministic metrics, so no seeds. BPE-dropout is stochastic, and no dropout rate or number of draws is reported in the text read. Macro-F1 over the morphological resources. Correlations in Table 7 pool all vocabularies and methods, so they mix a between-tokenizer confound with within-tokenizer inference effects.
- Artifacts: code and data released (github.com/MeLeLBGU/tokenizers_intrinsic_benchmark).

## Limitations and caveats
- Authors concede: English only; intrinsic only, and the link from these metrics to end-task performance is "incomplete".
- Not stated: a BPE model is trained on the default merge segmentation. Switching inference at test time without retraining changes the input distribution for ~4–5% of pre-tokens, and the paper does not measure what that costs a model.
- The morphology metrics reward splitting at morpheme boundaries. For code and formal languages the analogous units (identifier segments at `.`, `_`, camelCase) are not tested.
- The Table 7 correlations are across heterogeneous tokenizers and should not be read as "fewer tokens per word ⇒ better". The positive tokens-per-word/morphology correlation is driven by SaGe/Unigram having both more tokens per word and higher morphology scores.
- Abstract and tables agree (claims_exceed_evidence = false).

## Contradictions and tensions
- [[schmidt2024tokenization]] (same group): there, PathPiece's "least tokens" objective gave the best compression and poor downstream results. Here least-tokens inference barely changes compression for BPE (1.4237 vs 1.4308), so it gives little leverage either way. This is consistent with "compression is not the lever".
- [[zouhar2023tokenization]] / [[cognetta2024two]]: Uzan uses Rényi efficiency as one metric among several, and explicitly cites the Cognetta misalignment as the reason for a multi-metric suite. BPE-dropout scores *highest* on Rényi efficiency while being worst on morphology and cognition. This is another case where the metric and other quality signals diverge.
- [[dagan2024getting]]: dagan recommends BPE-dropout/token healing for boundary robustness on code. Uzan shows dropout's cost at inference: +10% tokens per word [d: 1.5793/1.4308] and 13% of pre-tokens segmented differently. It is a training-time regulariser, not a good inference method.
- Plan row 10 ("Whether segmentation at inference (not the vocabulary) is the lever"): **answered in the negative for compression, and open for model quality.** At fixed vocabulary, inference changes only ~4–5% of pre-tokens (deterministic methods) and moves tokens/word by ≤0.5%. The only substantial effect is morphological alignment, whose value for model quality this paper does not measure. For a Lean tokenizer there is no evidence that switching inference would help. Our view does not change: the vocabulary and pre-tokenization are the levers, not the segmentation rule.

## Open questions
- Does greedy longest-prefix inference over a BPE vocabulary change downstream LM quality when the model is *trained* with it?
- For code/Lean, is there an alignment target (identifier-component boundaries) under which the inference method matters?

## Leads for next round
- term: inference method / segmentation decoupled from vocabulary; longest-prefix (WordPiece-style) inference; SaGe; decoding diff
- cited: Hofmann et al. 2022, "An embarrassingly simple method to mitigate undesirable properties of pretrained language model tokenizers" (longest-token inference; reported downstream gains)
- cited: He et al. 2020, Dynamic programming encoding (DPE) for subword segmentation
- cited: Saleva & Lignos 2023, "What changes when you randomly choose BPE merge operations? Not much."
- cited: Bostrom & Durrett 2020, "Byte pair encoding is suboptimal for language model pretraining" (Unigram vs BPE downstream)
- cited: Gow-Smith et al. 2022, alternative treatment of spaces (relevant to Metaspace choices)
- author: Yuval Pinter, Craig W. Schmidt
