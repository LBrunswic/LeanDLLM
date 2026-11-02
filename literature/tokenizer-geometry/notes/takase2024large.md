# takase2024large — Large Vocabulary Size Improves Large Language Models

Sho Takase, Ryokan Ri, Shun Kiyono, Takuya Kato (SB Intuitions)
arXiv preprint (v2, 28 May 2025; no venue stated in the text) · arXiv:2406.16508 · `pdf/takase2024large.pdf`

**Tier: T3** — a preprint with concrete methods but a small, uncontrolled evaluation. There is one internal model size (680M) for from-scratch training, one run per vocabulary, no variance, and vocabulary size is not separated from compute (no IsoFLOP). The authors are credible (Megatron-scale training, stable-embedding work).
**Relevance: 2** — Q2 (vocabulary size vs performance, at several data sizes) and Q3 (a parameter-matched control shows extra embedding *parameters* alone do not help). It is also a Q1 lead (Unigram/SentencePiece). The scale is far above SCMD's and the setting is single-pass.
**Read:** full text, including Appendices A–E.

## Summary
The paper trains a GPT-3-Large-shaped model (24 layers, d = 1536, 680M non-vocabulary parameters) from scratch on English (SlimPajama minus books) and Japanese (CCNet CommonCrawl). It uses SentencePiece Unigram vocabularies of 5K, 10K, 50K, 100K and 500K, under two budgets: 1T tokens, and 1 epoch. The average accuracy on commonsense tasks rises with vocabulary size in both languages and both budgets. The gain is larger in Japanese, driven by the generative QA task JAQKET. A parameter-matched control, enlarging the 5K model's embedding with a factorised projection up to 100K-model size, gives no gain. The authors read this as "vocab size ≠ vocab parameters". A second part proposes "Swap&Insert" to replace Llama-2's vocabulary during continual training on Japanese.

## Key points
- [V] Vocabularies: SentencePiece Unigram at 5k, 10k, 50k, 100k and 500k (§2), trained on a 50GB sample per language (§2).
- [V] Model: 24 layers, hidden size 1536, 680M internal-layer parameters (§3.1). The "scaled embed" technique is used for stability (§3.1).
- [V] English, 1T tokens: average accuracy over 6 tasks goes from 47.8 (5k) to 50.3 (500k), +2.5 (Table 2). English, 1 epoch: 47.9 → 49.4, +1.5 (Table 2).
- [V] Japanese, 1T tokens: 49.4 → 58.6, +9.2 (Table 3). The authors attribute this largely to JAQKET (a generative factoid QA task), suggesting "a larger vocabulary size particularly benefits generation tasks" (§3.2).
- [V] Under a fixed number of tokens, the 500k model sees ~1.5 epochs (English) / 2 epochs (Japanese) of the data against 1 for 5k (§3.1). This is why the 1-epoch control exists.
- [V] At a fixed epoch count in Japanese, the 100k setting uses 0.7× the GPU hours of the 5k one (§3.2). Larger V is cheaper per byte at this scale.
- [V] Parameter-matched control (App. D, Japanese, 1T tokens): 5k with the embedding widened to d_e = 30720 plus a projection scores 49.2 (−0.2 vs 5k), while 100k scores 57.1. "The increase of the parameter size related to the vocabulary has no positive" effect.
- [V] App. E: at 10B tokens (English) the average still rises from 36.9 (5k) to 38.8 (500k). The authors conclude the findings are "independent from the amount of training data" (App. E, Tables 9–10).
- [P] Per-task results are **not monotone**. English 1T WinoGrande goes 55.2/55.2/54.5/54.8/57.5 and OBQA 33.2/33.4/32.8/33.4/34.0 (Table 2). Only the averages are monotone.
- [V] Conceded limits: 680M internal parameters from scratch (7B in continual training), vocabulary capped at 500k. The authors *assume* vocabulary size is "orthogonal to the parameter size of internal layers" but do not test it (Limitations).
- [V] They note that a larger vocabulary slows the output-distribution computation and suggest adaptive softmax in practice (§3.2, footnote).
- [P] Continual training (Llama-2 7B, 100B Japanese tokens): a new 100k Japanese vocabulary with Swap&Insert init averages 73.1, against 70.1 for keeping Llama-2's 32k vocabulary (Table 4). Only ~6.9K of 100K subwords are shared with the Llama-2 vocabulary (Table 7).

## Verified quotes
> "sizes: 5k, 10k, 50k, 100k and 500k."

> "use the unigram language model implemented in"

> "Brown et al. (2020). We set the number of layers 24 and the hidden dimension size 1536. In"

> "layers is 680M. We use Megatron-LM (Shoeybi"

> "As shown by the average scores, for both English and Japanese, larger vocabulary sizes lead"

> "47.8 (±0.0)"

> "50.3 (+2.5)"

> "49.4 (+1.5)"

> "58.6 (+9.2)"

> "benefits generation tasks."

> "1.5 epochs in English and 2 epochs in Japanese,"

> "are 0.7 times shorter than in the 5k when we fix"

> "49.2 (−0.2)"

> "This result suggests that the increase of the parameter size related to the vocabulary has no positive"

> "36.9 (±0.0)"

> "38.8 (+1.9)"

> "3. These tables indicate that our findings are independent from the amount of training data."

> "Furthermore, the parameter sizes of internal layers are 680M in training from scratch, and 7B in"

> "the continual training. We consider that the discussions on subword vocabulary size are orthogonal to the parameter size of internal layers, but we"

> "Since the larger vocabulary size slows the computation"

## Methods and evidence
- Data / setting: English SlimPajama (books removed) and Japanese CCNet-filtered CommonCrawl. Token counts per vocabulary: English 830B (5k) → 640B (500k) tokens for one epoch; Japanese 950B → 490B (Table 1). Megatron-LM, GPT-3 Large hyperparameters (App. A, Table 5).
- Scale range: 680M internal params (from scratch); total params grow with V (d = 1536, so 500k adds ~0.77B per table [d]; tying is not stated). Data 10B–1T tokens, V 5k–500k. Continual training: Llama-2 7B, 100B tokens.
- Baselines: 5k vocabulary as reference; Llama-2 32k vocabulary and Fujii et al. 2024 init for continual training.
- Evaluation: zero-shot/likelihood-normalised accuracy on PIQA, OBQA, HellaSwag, WinoGrande, ARC-e/c (EN) and JSQuAD, JCQA, XWinograd, JAQKET (JA). **One run per cell, no error bars, no held-out loss.**
- Artifacts: none mentioned.

## Limitations and caveats
- A single from-scratch model size, so no scaling claim is possible. The title's "Improves Large Language Models" generalises from one 680M configuration. The limitations section concedes this.
- There is no compute/IsoFLOP control. The two budgets (fixed tokens, fixed epochs) bracket the confound but do not remove it. At 1 epoch the large-V models see the same bytes with fewer FLOPs, so the gain there is a genuine efficiency result. At 1T tokens they see more bytes.
- The differences are small (English +1.5 to +2.5 average points) with n = 1 and no variance. Per-task results are non-monotone, so the "monotone" claim holds only for averages.
- Vocabulary parameters are not reported per configuration. Tied vs untied is unstated. For the 500k model the embedding table (~0.77B per matrix at d = 1536 [d]) exceeds the 680M body, so "vocab size" and "embedding share" are entangled in the main tables. App. D is the only disentangling control, and it is Japanese-only and uses one factorisation scheme.
- The "data-size independence" (App. E) spans 10B–1T tokens at 680M. That is ≥15 tokens/parameter, single-pass throughout. It does **not** probe a data-scarce multi-epoch regime like SCMD's (~21M tokens × 100 epochs, 47M params).
- All evaluation is multiple-choice/QA on natural language, with nothing on code. The Japanese gain is concentrated in one generative task.

## Contradictions and tensions
- [[tao2024scaling]] — tao finds a *finite* compute-optimal V that is ~24–43K at ~3B and that shrinks when data is scarce (16K → 10K at 302M). Takase finds monotone gains up to 500K at 680M, even at 10B tokens. The settings differ: takase measures downstream accuracy without FLOP matching and uses Unigram, while tao measures unigram-normalised loss at IsoFLOP with BPE. Takase's 1-epoch arm, where larger V costs fewer FLOPs, is closest to a compute-fair comparison, and it still favours large V. Unresolved; flag as a tension, not a refutation.
- [[limisiewicz2026compute]] — finds a non-monotone optimum in compression (≈ 4 bytes/token) when evaluation context is matched in bytes. Takase's larger vocabularies compress more (Table 1). Its accuracy-based evaluation is not a BPB comparison, so the two measure different things. Limisiewicz's App. E critique of token-matched evaluation (tao) does not transfer directly to takase's multiple-choice tasks.
- [[huang2025over]] — agrees that more *input* vocabulary helps. But its CFG experiment shows a larger *output* vocabulary hurts small models, which takase could not see at one 680M size.
- App. D ("vocab parameters alone do not help") is compatible with [[huang2025over]]'s finding that *how* the embedding capacity is structured (n-gram, hierarchical) matters more than its raw size.
- [[chung2025exploiting]] (App. E) and [[tang2024pangu]]: at *fixed total* parameters, a larger vocabulary can hurt small models. Takase grows total parameters with V (no fixed-total control), so its monotone result does not contradict them. It answers a different question.
- [[dagan2024getting]] and [[schmidt2024tokenization]]: both find vocabulary size (~32k–256k on code; ~33k–50k on English) matters little downstream, which weakens the generality of takase's monotone trend.
- [[gowda2020finding]] (round 2): in NMT the BLEU-vs-V curve is a hill whose peak moves with data size (500 → 64K). 32K+ was optimal only at ~110M target tokens. That adds a second, data-size-controlled source against reading takase's monotone trend as general. It is consistent with takase if takase's 10B-token regime is simply far right of the peak.

## Open questions
- Does the monotone trend survive at <100M internal params, where a 500k × d table would dwarf the body and rare rows would be under-trained?
- Is the Japanese gain a character-inventory effect (a CJK-rich script) that does not transfer to code with a small alphabet?
- With tied embeddings, does the App. D null result still hold?

## Leads for next round
- term: scaled embed (Takase et al. 2024 "Spike no more"); vocabulary swap / vocabulary replacement in continual pre-training; adaptive softmax; Unigram LM tokenizer (Kudo 2018); vocabulary expansion
- cited: Takase et al. 2024 (scaled embed / "Spike No More"); Kiyono et al. 2020 (vocabulary size vs performance, ≤32k); Fujii et al. 2024 (Japanese continual pre-training of Llama 2, embedding init); Minixhofer et al. 2022 (WECHSEL); Grave et al. 2017 (adaptive softmax); Takase & Kobayashi 2020 (ALONE — compact embeddings); Libovický et al. 2022 (vocabulary-size "magic numbers"); Chen et al. 2019 (variational vocabulary selection); Lan et al. 2020 (ALBERT factorised embedding)
- author: Sho Takase; Shun Kiyono (SB Intuitions)
