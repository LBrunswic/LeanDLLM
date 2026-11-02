# sun2026litetoken — LiteToken: Removing Intermediate Merge Residues From BPE Tokenizers

Yike Sun, Haotong Yang, Zhouchen Lin, Muhan Zhang (Peking University)
arXiv preprint, Feb 2026 · arXiv:2602.04706 · `pdf/sun2026litetoken.pdf`

**Tier: T3** — an unreviewed preprint with a concrete, reproducible detection method (FI ratio + neighbour entropy over public tokenizers and C4), and its prevalence counts (Table 4) can be checked. Held down by: `claims_exceed_evidence` (the abstract says LiteToken "reduces token fragmentation", but its own tables show *more* tokens per text and slightly *worse* perplexity); internal inconsistencies in the thresholds it reports; no training-from-scratch experiment; robustness gains of ≤1.6 points on a self-built perturbation set. The prevalence numbers are usable. The downstream-benefit claims are a lead only.
**Relevance: 2** — Q1 (the "dead-vocabulary" caveat of BPE training: intermediate merge residues, a.k.a. scaffold tokens); Q3 (wasted embedding and softmax rows as a share of parameters in small tied models).
**Read:** full text (§1–8). No appendix in the extracted text.

## Summary
BPE keeps every merge product in the vocabulary. Many tokens are frequent at the moment they are created and then almost always absorbed by later merges (e.g. Qwen's " includ" inside " include"/" including"), so they are rarely emitted when the finished tokenizer is applied. The paper detects these "intermediate merge residues" with two statistics. The final/intermediate frequency ratio R = F1/(F1+F2) compares a token's own frequency after tokenization with how often its merge-tree descendants occur. A neighbour-entropy score keeps affixes and free-standing words, which have diverse neighbours. It removes the residues at inference by splitting any emitted residue back into its merge parents and re-merging with the unmasked merges, and it masks their output columns. Measured with C4-en counts, 4–10% of the Latin/ASCII tokens of six production tokenizers are residues after the entropy filter (6–16% before it). Applying the pruned tokenizer to Qwen3 and Llama-3.1 without fine-tuning changes perplexity, token count and SQuAD F1 very little. It modestly improves accuracy on a self-built misspelling set.

## Key points
- [V] Prevalence: after the entropy filter, the residue share of the English vocabulary is 5.07% (Qwen), 6.48% (DeepSeek-V3), 4.07% (BLOOM), 10.36% (Gemma-3), 8.12% (Llama-3) and 8.02% (GPT o200k). Before it, 5.97–15.63% (Table 4).
- [V] Parameter waste, estimated at an assumed 10% useless tokens with Qwen configs: 2.6% of parameters at 0.6B (tied), 1.8% at 1.7B, 1.0% at 4B, and 0.5–1.6% for untied 8B–32B (Table 1). The waste share is largest in small tied models.
- [P] The authors assert, but do not measure, that residues are "particularly pronounced for large vocabularies, where longer portions of the merge trajectory are retained" (§1). No V sweep is run.
- [V] Pruning without fine-tuning (Qwen3-8B, C4): vocabulary 94,376 → 89,592, perplexity 9.412 → 9.875 (worse), tokens per sample 171.16 → 173.76 (more), SQuAD F1 0.8329 → 0.8292. Without re-merge: PPL 10.176, 174.51 tokens (Table 9).
- [V] Robustness on a 10,000-example perturbed HotpotQA-question set: error-correction accuracy for Qwen-3-8B goes 89.77 → 90.69, and the clean-vs-perturbed F1 gap narrows from 1.78 to 0.82 points (Table 7).
- [V] Abstract vs table: the abstract says LiteToken "reduces token fragmentation" and "preserv[es] overall performance". Table 5/9 show token counts *rise* (171.16 → 173.76 on C4, 199.54 → 204.30 on RedPajama for Qwen) and PPL *rises* 9.412 → 9.875. The text phrases the latter as "9.9 v.s. 9.4". "Fragmentation" holds only for words that contained a residue (§4.2, Table 3), not in aggregate. → `claims_exceed_evidence = true`.
- [P] Threshold inconsistency: §6.2 gives an FI ratio threshold of 0.15 for standard BPE, while the Table 4 caption says 0.25. For tiktoken, §6.2 and the caption say 0.05 but the §6.6 ablation text says 0.15. Which thresholds produced Table 4 is ambiguous (§6.2, Table 4, §6.6).
- [P] Frequencies are estimated on C4-en (~171B Qwen tokens), not on each tokenizer's training data. The authors state that any corpus "whose distribution closely matches" can be used (§3.2, §6.1).
- [P] Only Latin/ASCII tokens are analysed. Chinese analogues exist (a three-character idiom residue in Qwen) but are left alone (§6.1, §8).

## Verified quotes
> "tokens that are frequent during merge learning so that retained in the final vocabulary, but are mostly further merged and rarely emitted when tokenizing the corpus during tokenizer usage."

> "This phenomenon becomes particularly pronounced for large vocabularies, where longer portions of the merge trajectory are retained in the vocabulary."

> "Empirically, We find that in some widely used LLM tokenizer, about 10% of tokens can be identified as intermediate merge residues."

> "For all of these six models, about 5% to 10% tokens are identified by our"

> "5.07"

> "6.48"

> "4.07"

> "10.36"

> "8.12"

> "8.02"

> "15.63"

> "5.97"

> "Param and Flops waste with 10% useless token. Estimated with Qwen family’s configuration."

> "for these smaller models, the intermediate merging residues causes about 1% -3% parameters and flops waste."

> "2.6"

> "Experiments show that LiteToken reduces token fragmentation, reduces parameters, and improves robustness to noisy or misspelled inputs, while preserving overall performance."

> "Original tokenizer 94376 9.412 171.16 0.8329"

> "LiteToken w/o remerge 89592 10.176 174.51 0.8288"

> "LiteToken 89592 9.875 173.76 0.8292"

> "C4-en 171.16 173.76 171.04 173.71"

> "RedPajama 199.54 204.30 199.77 208.70"

> "The difference in perplexity between the original tokenizer and the LiteToken tokenizer is less than 0.5 (9.9 v.s. 9.4 for Qwen-3-8B on C4-en; 6.7 v.s. 6.5 for Llama-3.1-70B on C4-en)"

> "For the standard BPE tokenizers (Qwen, DeepSeek and BLOOM), we choose the FI ratio threshold as 0.15 and the entropy score threshold as 4.0."

> "We select a moderate value as our filter: tokens with FI ratio< 0.25 and entropy score < 4"

> "the results indicate that within our setting ratio 0.25 and entropy 4 for standard BPE (above) and ratio 0.15 and entropy 3.5 for tiktoken BPE (below)"

> "89.77±0.01 79.66±0.03 81.44±0.01"

> "90.69±0.01 80.16±0.03 80.98±0.01"

> "whereas LiteToken reduces the drop to 0.82% and 0.29%."

> "In this paper, we focus on the Latin tokens (primarily in English), which are fully composed by ASCII characters."

> "We construct 10,000 examples, which are all extracted from the “question” part of HotpotQA dataset"

> "(1.78% and 0.98% for Qwen-3-8B and Qwen-3-32B, respectively)"

## Methods and evidence
- Data / setting: six production tokenizers (Qwen, DeepSeek-V3, BLOOM: standard BPE; Gemma-3, Llama-3, GPT o200k: tiktoken-style), with frequencies from C4-en. LM eval on 10k sampled sentences containing a residue, from C4-en and RedPajama (arXiv and Wikipedia subsets). Models Qwen3-8B/32B and Llama-3.1-8B/70B, used *without* fine-tuning.
- Baselines: the original tokenizer only. No comparison with Scaffold-BPE (Lian et al. 2024), which removes the same tokens at tokenizer-training time, or with BPE-dropout.
- Evaluation: perplexity on residue-containing sentences, tokens per sample, SQuAD F1, and the self-built perturbation set (error-correction accuracy, perturbed-QA F1). The "±0.01" figures are not explained (seeds? bootstrap?). There is no statistical test.
- Artifacts: no code link in the extracted text.

## Limitations and caveats
- **Scale and setting.** Everything is post hoc on 8B–70B pretrained models with 72k–150k vocabularies on English web text. The parameter-waste table covers 0.6B–32B. It includes no training from scratch, nothing under 0.6B, no code or formal-language corpus, and no small-V (≤16k) tokenizer.
- The claimed benefit ("removing residues helps") is never tested where it would matter most: training a model *with* the lite vocabulary from scratch, where the freed rows could go to real tokens. The plug-and-play results can only show "not much worse".
- The residue criterion is corpus-relative. A token can be a residue on C4 but not on the tokenizer's own training mix, so the prevalence figures partly measure domain mismatch, the mechanism [[land2024fishing]] names.
- Threshold inconsistencies (above) mean Table 4 cannot be exactly reproduced from the text.
- The robustness set is constructed by perturbing exactly the residue tokens, which is the case the method is designed for. It is favourable to the method by construction.

## Contradictions and tensions
- [[land2024fishing]] — **quantifies** land's qualitative finding that BPE retains intermediate merge products as under-trained "junk" fragments (`_TheNitrome` inside `_TheNitromeFan`). Land finds *verified* under-trained tokens at 0.1–1% of V. LiteToken's residues are 4–10% of the English vocabulary, a broader, frequency-based class, most of which are presumably trained somewhat but rarely. The two numbers measure different things (under-trained vs rarely emitted) and should not be conflated.
- [[yu2021rare]] — residues are by construction in the rare tail. Under yu's mechanism, every residue row in a tied model receives the part-(b) push-away gradient without much part-(a) pull, so residues are not only wasted parameters but, plausibly, contributors to degeneration. Neither paper tests this.
- [[provilkov2020bpe]] — opposite remedies for the same artefact. BPE-dropout *exposes* intermediate tokens during training (so residues get trained). LiteToken *removes* them. The paper cites BPE-dropout but does not compare.
- [[chung2025exploiting]] App. E / [[pearce2024reconciling]] — the embedding tax at small scale. Table 1's waste share rises as models shrink (2.6% at 0.6B tied). At 47M with 16k tied, the embedding share is far larger, so a residue fraction of the same size would waste proportionally more. That is an extrapolation.
- **Plan row #7 ("Size of the dead-vocabulary fraction in a BPE vocabulary, and whether removing it helps"): size answered for large English tokenizers (4–10% after filtering, 6–16% before); "helps" not established.** Post-hoc removal is roughly neutral (PPL slightly worse, tokens +1.5–2.4%, F1 −0.004) with small robustness gains on a favourable test. No evidence that training with a lite vocabulary helps. Whether a 16k Lean BPE has a comparable residue fraction is untested. The authors' claim that residues grow with V suggests a smaller share at 16k, but it is unmeasured.

## Open questions
- What is the FI-ratio residue fraction of the shipped 16k Metaspace Lean BPE on its own training corpus? It is computable from the merge list plus the corpus, with no model needed.
- At fixed parameters, does training from scratch with residues removed (Scaffold-BPE style) beat keeping them? Lian et al. 2024 claims this; it is not read here.
- Are Lean identifier fragments (e.g. partial namespace components) residues by this criterion, and would removing them hurt a pointer/copy head that must reproduce exact spans?

## Leads for next round
- term: "intermediate merge residues", "scaffold tokens", "FI ratio (final/intermediate frequency)", "neighbour entropy", "vocabulary pruning", "tokenizer boundary problem", "glitch tokens".
- cited: Lian et al. 2024 **Scaffold-BPE** (removes scaffold tokens during tokenizer training; the training-time counterpart, higher priority than LiteToken itself); Li et al. 2024 "Glitch tokens in LLMs: categorization taxonomy and effective detection"; Sims et al. 2025 StochasTok; Sälevä & Lignos 2023 random-BPE; Schmidt et al. 2025 BoundlessBPE; Cheng et al. 2026 Engram (n-gram conditional memory); Phan et al. 2024 (exact prompt-boundary correction); Lu et al. 2025 (vocabulary waste in small models, cited for Table 1).
- author: Muhan Zhang, Zhouchen Lin (PKU).
