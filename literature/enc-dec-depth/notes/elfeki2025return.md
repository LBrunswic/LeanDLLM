# elfeki2025return — Return of the Encoder: Maximizing Parameter Efficiency for SLMs

Mohamed Elfeki, Rui Liu, Chad Voegele (Microsoft)
arXiv preprint 2025 (v2, 30 Jan 2025) · arXiv:2501.16273 · `pdf/elfeki2025return.pdf`

**Tier: T4** — unreviewed preprint whose prose outruns its own table. The headline "2/3-1/3 consistently outperforms other splits" is false on several Table 1 cells. Split differences are 0.01–0.03 ROUGE-L with no variance on Table 1 (3 seeds appear only in an appendix KD figure). The abstract's "47% / 4.7×" is the best of three platforms (NPU). "Parameter parity" across splits cannot hold exactly as described. Code was promised, not shown. It is still the **only controlled encoder:decoder depth sweep at small scale (330M) in the KB**, so it is a strong lead, not support.
**Relevance: 3** — Q1 (three splits at fixed total depth, four tasks), Q3 (small scale; one code task), Q2 indirectly (long-input efficiency argument).
**Read:** full text (v2), §1–§5 and the supplementary section.

## Summary
The authors pretrain small encoder-decoder and decoder-only models from scratch (span corruption, 100B FineWeb-Edu tokens, RoPE, GQA, pre-LN, Muon). At 330M they fine-tune them with plain seq2seq cross-entropy or with on-policy reverse-KL distillation from a fine-tuned Phi-3.5-mini. At 330M three enc:dec depth splits share 44 total layers: 12/32 ("1/3-2/3"), 22/22, and 32/12 ("2/3-1/3"). They are compared with a 48-layer decoder-only model on SQuAD v2, IELTS essay writing, CodeXGLUE code translation and XSum, scored by ROUGE-L and an LLM-judge (Ragas-GPT). Pretraining perplexity is identical across all variants (2.81 ± 0.02); differences appear only after fine-tuning. The 32/12 split is best on average and clearly best on SQuAD. On code translation and XSum the split barely matters, and on IELTS (open-ended generation) under plain seq2seq the decoder-heavy split scores best on the judge metric. Encoder-decoder beats decoder-only on every task after KD, and is 3.8–4.7× faster at decoding on GPU/CPU/NPU. Scaling to 500M and 1B uses only the 2/3-1/3 split.

## Key points
- [V] Scale and configs: 330M base. Splits: 12 enc / 32 dec, 22 / 22, 32 enc / 12 dec, all 44 layers. The decoder-only baseline has 48 layers "to maintain parameter parity". Larger runs (500M, 1B) use only the 2/3-1/3 split (§3.1, §3.2).
- [P] **Parity is approximate at best.** Only decoder layers carry cross-attention, so the 12/32 model has 20 more cross-attention blocks than the 32/12 model at the same total depth. The splits cannot all have equal parameter counts as described, and no per-split parameter count is given (§3.1, my reasoning).
- [V] Matching claims: "consistent training data, parameter counts, and optimization strategies" and "consistent training FLOPs across all architectural variants". Yet enc-dec pretraining took 250 h vs 350 h for decoder-only. Training compute is therefore not wall-clock matched, and FLOP matching is asserted without numbers (§3, §3.1, §3.3).
- [V] Pretraining: span corruption with 15% noise, span 3, 100B FineWeb-Edu tokens. All variants reach perplexity 2.81 ± 0.02 and indistinguishable MMLU/ARC, so **the split makes no difference to pretraining quality** (§3.3).
- [V] Tasks/metrics: SQuAD v2 (extractive QA, cast as generation), IELTS task-2 writing (open-ended generation), CodeXGLUE code translation, and XSum, scored by ROUGE-L and Ragas-GPT (LLM-as-judge). Max input/output 1024/256 tokens. Decoding is **autoregressive** (§3.3).
- [V] **Table 1, seq2seq fine-tuning (RL/RG), splits 1/3-2/3 → 1/2-1/2 → 2/3-1/3.** SQuAD 0.61/0.91 → 0.64/0.92 → 0.67/0.93; IELTS 0.31/0.29 → 0.31/0.28 → 0.31/0.26; CodeX 0.93/0.65 → 0.93/0.66 → 0.93/0.66; XSum 0.23/0.15 → 0.24/0.17 → 0.25/0.19; average 0.52/0.50 → 0.53/0.51 → 0.54/0.51 (Table 1).
- [V] **Table 1, KD fine-tuning.** SQuAD 0.62/0.93 → 0.60/0.91 → 0.69/0.94; IELTS 0.32/0.40 → 0.32/0.45 → 0.32/0.46; CodeX 0.93/0.70 → 0.93/0.73 → 0.93/0.74; XSum 0.26/0.19 → 0.27/0.20 → 0.27/0.20; average 0.53/0.56 → 0.53/0.57 → 0.55/0.59 (Table 1).
- [V] Decoder-only (48 layers) seq2seq / KD: SQuAD 0.55/0.90, 0.57/0.90; IELTS 0.30/0.29, 0.31/0.40; CodeX 0.91/0.61, 0.93/0.63; XSum 0.19/0.14, 0.24/0.19. On SQuAD F1/EM the decoder-only KD model reaches 70/66 against the 2/3-1/3 enc-dec KD's 78/74 (Table 1, §3.3).
- [P] **Task-by-task reading for the review's thesis.** The encoder-heavy split's advantage is concentrated on **SQuAD**, where the answer is a span copied from the input: +0.06 RL seq2seq, +0.07 KD over 1/3-2/3. On **XSum** it is +0.02/+0.01 RL. On **code translation** RL is flat at 0.93. On **IELTS** (output composed, little to copy) seq2seq RG *falls* from 0.29 (decoder-heavy) to 0.26 (encoder-heavy). That is the one task where the decoder-heavy split wins under plain training, and it reverses under KD (0.40 → 0.46). The more of the output is copied from the input, the more the encoder-heavy split helps (Table 1, my synthesis; single runs, small deltas).
- [V] The prose overstates this: "We find the 2/3-1/3 configuration consistently outperforms other splits". In the same table, KD SQuAD 1/2-1/2 (0.60) is below 1/3-2/3 (0.62), and seq2seq IELTS RG is lowest for 2/3-1/3 (§3.1 vs Table 1).
- [V] Stated reason for the 2/3-1/3 split: the encoder "must capture complex bidirectional relationships and long-range dependencies in the input", while the decoder "requires fewer layers for effective autoregressive modeling". The supporting citation for layer roles (Raffel et al. 2020, "attention pattern analysis") is not a source for that claim (§3.1).
- [V] Efficiency: first-token latency is 42% lower on GPU, 29% on CPU and 47% on NPU; decoding is 3.9×, 3.8× and 4.7× faster. Setup: 330M, ONNX, 512 input / 128 output. The abstract quotes only the NPU figures (§3.4, Table 2).
- [V] FLOPs: enc-dec uses 42% of decoder-only FLOPs at 1024-token inputs, and the gap is 3.2× at 4096 (§3.3). Memory is 11–16% lower and FLOPs 78% at 4096 input / 256 generated (§3.1).
- [V] Scaling: the enc-dec vs dec-only gap is "+7% at 330M to +6% at 1B". At 1B the decoder-only KD model (0.37) is below the base enc-dec without KD (0.39). These come from Figure 2, which I could not read in the extracted text (§3.3).
- [V] Vision-language arm (800M) uses a **balanced** 22/22 split against a 48-layer decoder-only, not the 2/3-1/3 the text recommends (§4.3).
- [V] Architecture choices: GQA and "depth over width", following MobileLLM (§2.1).

## Verified quotes
> "our systematic analysis across GPU, CPU, and NPU platforms reveals that encoder-decoder architectures achieve 47% lower first-token latency and 4.7x higher throughput compared to decoder-only models on edge devices"

> "Our study isolates architectural choice as the key variable by maintaining consistent training data, parameter counts, and optimization strategies across variants."

> "Following (Wang et al., 2022), we maintain consistent training FLOPs across all architectural variants"

> "For our base 330M parameter models, we explore three principal encoder-decoder configurations (Table 1). The first uses a 1/3-2/3 split with 12 encoder and 32 decoder layers, the second employs a balanced 1/21/2 split with 22 layers each, and the third implements a 2/31/3 split with 32 encoder and 12 decoder layers."

> "For comparison, our decoder-only baseline uses 48 layers to maintain parameter parity - the encoder-decoder variants use fewer total layers (44) but achieve parameter matching through additional cross-attention components in their decoder layers."

> "We find the 2/3-1/3 configuration consistently outperforms other splits, which we attribute to the inherent asymmetry in sequence-to-sequence tasks: the encoder must capture complex bidirectional relationships and long-range dependencies in the input, while the decoder’s task of conditional generation can leverage the rich encoded representations and requires fewer layers for effective autoregressive modeling."

> "This aligns with findings from attention pattern analysis showing that early layers predominantly focus on building robust contextual representations, while later layers specialize in task-specific generation (Raffel et al., 2020)."

> "We extend these configurations to 500M and 1B parameters, focusing on the best-performing 2/3-1/3 split for evaluation on SQuAD and XSum (Figure 2)."

> "first conduct pretraining using span corruption (Raffel et al., 2020) with a 15% noise ratio and span length k = 3 on a decontaminated 100B token dataset from FineWeb-Edu"

> "knowledge distillation from a Phi-3.5Mini (3.3B parameters)"

> "Seq2Seq KD 0.55/0.90 0.57/0.90 1/3-2/3 1/2-1/2 2/3-1/3 0.61/0.91 0.64/0.92 0.67/0.93 1/3-2/3 1/2-1/2 2/3-1/3 0.62/0.93 0.60/0.91 0.69/0.94"

> "0.31/0.70 0.93/0.74 0.36/0.28 Decoder-only 0.30/0.29 0.91/0.61 0.19/0.14 0.31/0.40 0.93/0.63 0.24/0.19 Encoder-Decoder (Seq2Seq) 0.31/0.29 0.93/0.65 0.23/0.15 0.31/0.28 0.93/0.66 0.24/0.17 0.31/0.26 0.93/0.66 0.25/0.19 Encoder-Decoder (KD) 0.32/0.40 0.93/0.70 0.26/0.19 0.32/0.45 0.93/0.73 0.27/0.20 0.32/0.46 0.93/0.74 0.27/0.20"

> "0.61/0.67 0.49/0.49 0.51/0.53 0.52/0.50 0.53/0.51 0.54/0.51 0.53/0.56 0.53/0.57 0.55/0.59"

> "After one epoch, all model variants (both encoder-decoder and decoder-only) achieved comparable performance on preplexity (2.81 ± 0.02)"

> "The encoder-decoder (2/3-1/3) model com ... pleted pretraining in 250 hours compared to 350 hours for the decoder-only variant"

> "Our encoder-decoder model uses only 42% of the FLOPs at 1024-token inputs compared to its decoder-only counterpart."

> "with maximum sequence lengths of 1024 and 256 tokens for input and output, respectively"

> "Additionally, on standard SQuAD 2.0 F1/EM metrics, the decoder-only KD model measures 70/66 while the encoderdecoder (2/3-1/3) KD reaches 78/74."

> "while decoder-only (Seq2Seq) initially shows stronger performance in creative writing tasks (IELTS) compared to encoder-decoder (Seq2Seq) variants due to its enhanced generative capabilities and zero-shot generalization"

> "Encoderdecoder models consistently achieve lower first-token latency (42% reduction on GPU, 29% on CPU, 47% on NPU) and significantly higher decoding speed (3.9× on GPU, 3.8× on CPU, 4.7× on NPU)."

> "The performance gap between architectures remains substantial, ranging from +7% at 330M to +6% at 1B parameters."

> "an 1/2-1/2 encoder-decoder model with 800M parameters (22 encoder, 22 decoder layers) and a parameter-matched decoder-only baseline (48 layers)"

> "Error bars show standard deviation across 3 runs."

> "our architecture incorporates GQA and emphasizes depth over width."

## Methods and evidence
- Data / setting: from-scratch pretraining on 100B FineWeb-Edu tokens (≈300 tokens/param at 330M), then per-task fine-tuning (CE or KD from fine-tuned Phi-3.5-mini) on 16 A100s, Muon optimiser with LR 3e-4.
- Baselines: 48-layer decoder-only at about the same parameter count, with the same pretraining data and fine-tuning recipes; Phi-3.5-mini as a ceiling.
- Evaluation: ROUGE-L plus Ragas-GPT (GPT-4 judge) on four tasks. Single runs for Table 1, no variance or significance. SQuAD F1/EM reported only for the two KD models.
- Artifacts: "Code and models will be released at: microsoft/encoder-decoder-slm". Not verified to exist.

## Limitations and caveats
- `claims_exceed_evidence`: (1) "consistently outperforms other splits" is contradicted by two cells of the paper's own Table 1. (2) The abstract's "47% lower first-token latency and 4.7× higher throughput" is the NPU result; GPU is 42% / 3.9×. (3) "+2-4% improvement" and "up to 6 average performance points" are not traceable to a single table cell.
- The split sweep is at one scale (330M), one total depth (44), single seeds, with RL deltas of 0.01–0.03 that are probably within noise. Ragas-GPT is an LLM-judge metric of unclear stability.
- Per-split parameter parity is implausible as described (cross-attention scales with decoder depth). No parameter counts per split are given.
- The tasks are not reasoning or theorem proving. CodeXGLUE here is code *translation* (structure-preserving, largely copy-like), not program synthesis, so it says little about Q3's "generating stack" question.
- The only task with heavily composed output (IELTS) is the one where the encoder-heavy split does *not* win under plain training.

## Contradictions and tensions
- [C: vs li2022competition] and [C: vs wang2023codet5]: those code systems use a shallow encoder and deep decoder (about 1:6). This paper's "2/3 encoder is best" was measured on code *translation* (CodeXGLUE), where RL is split-insensitive (0.93 everywhere), not on program synthesis. The two are reconciled by output type, not contradicted head-on. Neither side has a matched sweep on the other's task.
- With [[zhang2025encoder]]: both find that putting capacity in the encoder buys comprehension/QA (SQuAD here; MMLU/TriviaQA/BoolQ there) and little on generation-heavy reasoning. This paper's IELTS result (decoder-heavy best under seq2seq) is the small-scale analogue of zhang's flat BBH/MATH.
- With [[shleifer2020pre]] and [[gandhi2023distil]]: consistent direction, with encoder depth the more valuable on input-bound tasks. But those papers truncate pretrained balanced models, while this one pretrains each split from scratch.

## Open questions
- Is the SQuAD split effect (0.61 → 0.67 RL) outside seed noise? Table 1 gives no variance.
- What are the actual parameter counts of the three 330M splits, and is the cross-attention width (GQA) small enough to make them near-equal?
- How do splits rank on a composed-output task with a verifiable metric (program synthesis pass@k, math), rather than IELTS + LLM-judge?
- Does the split ranking hold at 500M/1B? Only 2/3-1/3 was run there.

## Leads for next round
- term: "asymmetric encoder-decoder scaling", "encoder-decoder SLM", "on-policy distillation decoder-only to encoder-decoder", "cross-architecture distillation".
- cited: Wang et al. 2022 ICML, "What language model architecture and pretraining objective works best for zero-shot generalization?". Matched-FLOP enc-dec vs dec-only, a key Q1 baseline.
- cited: Fu et al. 2023, "Decoder-only or encoder-decoder? Interpreting language model as a regularized encoder-decoder" (arXiv 2304.04052).
- cited: Tay et al. 2022, UL2 and "Transcending scaling laws with 0.1% extra compute" (UL2R).
- cited: Liu et al. 2024b, MobileLLM (depth over width at sub-1B; already discussed in the SCMD Tier G.6 notes).
- cited: Agarwal et al. 2024, on-policy distillation (GKD).
- check: whether github.com/microsoft/encoder-decoder-slm exists and lists per-split parameter counts.
- author: Mohamed Elfeki (Microsoft); look for a v3 or a venue version that adds variance.
