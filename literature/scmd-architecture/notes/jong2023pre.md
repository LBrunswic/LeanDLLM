# jong2023pre — Pre-computed memory or on-the-fly encoding? A hybrid approach to retrieval augmentation makes the most of your compute

Michiel de Jong, Yury Zemlyanskiy, Nicholas FitzGerald, Joshua Ainslie, Sumit Sanghai, Fei Sha, William W. Cohen
ICML 2023 (PMLR 202, per the paper's own footer; the KB record says "arXiv preprint") 2023 · arXiv:2301.10448v2 · `pdf/jong2023pre.pdf`

**Tier: T2** — peer-reviewed (ICML 2023), strong baselines (FiD, MemoryFiD) and four ablations; but almost every result is a figure with no printed numbers, no seeds or variance, no released code, and the only follow-up known to this reader is by the same group.
**Relevance: 3** — Q2 (reading a set of premises; where encoder layers go; what conditioning each item on the input is worth).
**Read:** full text (abstract, §1–§6, Appendix A–B, all tables and figure captions).

## Summary
Fusion-in-Decoder (FiD) encodes every retrieved passage together with the question, which is
accurate and expensive. Pre-computing passage representations once ("memory", MemoryFiD) is cheap
and loses a lot of quality, because the stored representation never saw the question. LUMEN splits
the T5 encoder by depth: the first `1 − α` of the layers run offline, per passage, frozen; the last
`α` run live, fine-tuned, over the concatenation of a question representation and the stored
passage representation. With a third of the layers live, LUMEN-XXL matches FiD-XXL on Natural
Questions and TriviaQA. The live fraction needed to match FiD shrinks as the model grows, which
also means it grows as the model shrinks. Ablations separate the two ingredients (conditioning on
the question; fine-tuning the passage encoder) and find that both are needed and that conditioning
is the larger of the two.

## Key points
- [V] The split is by depth: the memory encoder is the first `1 − α` proportion of T5 encoder layers, applied offline and frozen; the live encoder is the remaining `α`, fine-tuned. `α = 0` is MemoryFiD, `α = 1` is close to FiD. (§3.1)
- [V] The live encoder sees the question **jointly** with each passage: a question encoder produces a question representation, which is concatenated with each passage's stored representation separately, and the live encoder self-attends over the pair. Passages still never see each other before the decoder. (§3.1, Fig. 2 caption, §4.5)
- [V] Headline at the largest size: LUMEN-XXL 57.1 / 73.1 EM against FiD-XXL 57.3 / 73.0 (NQ / TriviaQA test). The text says this is reached "with only one third proportion of live layers and FLOPs". (Table 3, §1)
- [P] Table 3's caption does not state LUMEN-XXL's live proportion; Fig. 4 compares "live proportion 0.33" models, so 1/3 is the reading. (Table 3, Fig. 4 caption)
- [V] At Base size, pre-training from scratch with a **24-layer memory encoder under a 12-layer live encoder** beats FiD-Base at the same fine-tuning and inference FLOPs: 48.9 / 65.4 against 47.3 / 64.4 EM (NQ / TriviaQA). (§4.4, Table 2)
- [V] FLOPs per layer: FiD `14·ns·d² + 14·nt·d²`; MemoryFiD `2·ns·d² + 14·nt·d²`; LUMEN `(2 + 12α)·ns·d² + 14·nt·d²`. The residual `2·ns·d²` is the decoder's cross-attention key/value projection over the whole memory, which no amount of pre-computation removes. (Table 1, §3.2, Appendix A)
- [V] The live fraction needed to recover FiD **decreases with model size** (Base → Large → XL → XXL). Read the other way: the smallest model tested needs the largest live fraction. (§4.2, Fig. 3, Fig. 6)
- [V] Ablation: neither conditioning the memory on the question alone, nor fine-tuning the memory alone, recovers FiD; both are needed, and conditioning "may be more helpful by itself than fine-tuning memory". LUMEN-Large, NQ and TriviaQA dev. (§4.5, Fig. 8)
- [V] Ablation on attention direction inside the live encoder: blocking passage→question attention ("no mem2q") is the damaging one; "conditioning the passage on the input is critical, although the passage-conditioned question is still helpful". (§4.5, Fig. 9)
- [V] Freezing the question encoder (so that question and memory encoder are the same weights) costs quality; fine-tuning it "improves performance significantly". (§4.5, Fig. 10)
- [P] The size of the unconditioned-memory penalty is only drawn, never printed. Fig. 1 (LUMEN-XXL, NQ dev) has a y-axis from 45 to 55 EM with "Memory" at the low end and "FiD" at the high end; no endpoint value appears in the text. Do not reuse a number for it. (Fig. 1)
- [V] Inputs: 20 passages per question; FiD truncates question+passage to 256 tokens; LUMEN truncates question and passage separately to 48 and 208. (§4.1)
- [V] Training: T5.1.1 public checkpoints, Adafactor, batch 64, learning rate 0.0001; §4.4's from-scratch pre-training is 500k steps. Parameter counts are not stated anywhere in the paper. (§4.1)
- [V] Latency varies "nearly linearly" with the number of live layers (LUMEN-XXL, fine-tuning and inference). (Appendix B, Fig. 11)
- [V] Transfer from NQ helps most where the live encoder is smallest and the target dataset smallest (WebQuestions). (§4.3, Fig. 7)

## Verified quotes
> "encoder is divided into a large memory encoder which contains the first 1 − α proportion of layers, and a smaller live encoder with the remaining α proportion of layers." — §3.1

> "The LUMEN live encoder jointly processes concatenated passage and input representations." — §4.5

> "a question encoder first generates a representation of the question, which is then separately concatenated with each pre-computed passage representation." — §3, Fig. 2 caption

> "Choosing α = 0 recovers MemoryFiD, while α = 1 yields a model very close to FiD." — §3.1

> "At T5-XXL size LUMEN performs comparably to FiD with only one third proportion of live layers and FLOPs." — §1

> "FiD-XXL (ours) LUMEN -XXL ... 51.4 57.3 57.1 ... 67.6 73.0 73.1" — §4.2, Table 3

> "FiD Base LUMEN Base 24-12 ... 47.3 48.9 ... 64.4 65.4" — §4.4, Table 2

> "Table 2 shows the effect of adding a memory encoder consisting of 24 additional Base layers to an existing T5-Base configuration, yielding increasing performance without increasing compute." — §4.4

> "(2 + 12α)ns d2 + 14nt d2" — §3.2, Table 1

> "Totaling FLOPs from both components, we get FLOPs per layer of 14ns d2 + 14nt d2" — § Appendix A

> "2ns d2 + 14nt d2" — §3.2, Table 1 (MemoryFiD row)

> "as the model size increases, the required live proportion to recover FiD performance decreases" — §4.2

> "Neither conditioning memory on the input nor fine-tuning the memory come close to recovering FiD performance by themselves: both are necessary. However, it seems that conditioning may be more helpful by itself than fine-tuning memory." — §4.5

> "conditioning the passage on the input is critical, although the passage-conditioned question is still helpful." — §4.5

> "Fine-tuning the question encoder improves performance significantly." — §4.5, Fig. 10 caption

> "pre-encoding memory incurs a severe quality penalty as the memory representations are not conditioned on the current input" — § Abstract

> "each sample is paired with the 20 most relevant 100-word Wikipedia passages ranked by DPR" — §4.1

> "the concatenated question and passage pairs are truncated to 256 tokens" — §4.1

> "are individually truncated to 48 and 208 tokens to provide a fair comparison, as they are processed separately." — §4.1

> "using the Adafactor (Shazeer & Stern, 2018) optimizer with batch size 64 and learning rate 0.0001." — §4.1

> "Pre-training follows the standard T5 training recipe except that we train for 500k steps" — §4.1

> "demonstrating that latency varies nearly linearly with the number of remaining live layers" — § Appendix B

> "gains from transfer are higher for smaller live proportion, with minimal gains for FiD and large gains for LUMEN 1/8" — §4.3

> "FLOPs are for single forward step and exclude pre-computation." — §4.2, Fig. 4 caption

## Methods and evidence
- Data / setting: open-domain QA — Natural Questions, TriviaQA, WebQuestions; 20 DPR-retrieved 100-word passages per question. Models are T5.1.1 Base, Large, XL, XXL initialised from public pretrained checkpoints and fine-tuned; only §4.4 pre-trains from scratch (500k steps). Autoregressive decoder, short answers. Metric: exact match.
- Baselines: FiD at every size (their own runs, "FiD-XXL (ours)"); MemoryFiD (`α = 0`); published FiD-L, ATLAS, RETRO, RAG, REALM in Table 3.
- Evaluation (metrics, seeds, variance, held-out?): dev sets for the sweeps (Figs. 1, 3, 7–10), test sets for Figs. 4–5 and Table 3, checkpoint chosen on dev. No seeds, no variance, no confidence intervals. Compute is analytic FLOPs; Appendix B adds wall-clock for XXL only.
- Artifacts (code / data / weights): none released in the text. Built on T5X/JAX/FLAX.

## Limitations and caveats
- The authors concede FLOPs can mislead for FiD inference (decoder memory bandwidth), and answer it with latency measured at one size (XXL) under multi-query attention.
- Every compute comparison **excludes pre-computation** and assumes it is amortised to nothing. That is true for a fixed Wikipedia index read millions of times; it is false whenever the memory encoder's weights are still changing, because a stored representation is then stale after one optimiser step.
- "Outperforms both for any given compute budget" (abstract) is supported for the three sizes and the one live proportion plotted in Figs. 4–5. At the XXL point, LUMEN is 0.2 EM *below* FiD on NQ and 0.1 above on TriviaQA: "comparably", the word §1 uses, is the accurate one. I did not set `claims_exceed_evidence`, because the claim is about the compute–quality frontier and the figures do show it, but the range tested is narrow.
- No printed numbers for the central ablations (Figs. 8–10). The ordering of the curves is reusable; their magnitudes are not.
- All models start from a checkpoint that already has a language prior. Nothing here is from-scratch at small data except Table 2's pre-training, which uses the standard T5 corpus.
- Smallest model is T5-Base. The trend in Figs. 3 and 6 points the wrong way for anything smaller.

## Contradictions and tensions
- [[references:izacard2021fid]] — no contradiction; LUMEN measures what that note argued from first principles. FiD conditions every passage on the question and LUMEN's `α = 0` arm is exactly the unconditioned encoder; the curated note's proposal to prepend TARGET to each slot is LUMEN's `α = 1`, and LUMEN adds the intermediate points.
- [[references:dejong2023fido]] — same group, complementary rather than conflicting: FiDO moves capacity from encoder to decoder and thins cross-attention; LUMEN cuts the live encoder. Both leave the `2·ns·d²·L` cross-attention projection term standing. Tension: FiDO argues the decoder is where a retrieval-augmented model does its work, while LUMEN's Table 2 buys quality by adding 24 *encoder* layers. They are reconciled only by LUMEN's layers being free at inference, which does not hold when training from scratch.
- [[references:jaegle2022perceiverio]] — a latent bottleneck reads the set into a fixed number of vectors; LUMEN keeps every passage token in the memory and changes only who computes it. LUMEN offers no evidence on bottlenecks.
- [[arriola2025encoder]] — if that note reports an encoder-decoder diffusion model that encodes clean tokens once and runs a light decoder many times, it is the same amortisation argument on the time axis; LUMEN's is on the corpus axis. Not checked against that note, which did not exist when this was written.

## Open questions
- What does the unconditioned penalty look like below T5-Base, from scratch, with a bidirectional denoising decoder? Nothing in the paper reaches that regime.
- Does conditioning on the input matter as much when the items are short formal statements (tens of tokens) as when they are 100-word passages in which the answer is a span?
- The live encoder attends over `[question ; passage]`. Is the gain from the passage reading the question, or from extra live depth? Fig. 9 says the former, at one size, without numbers.
- **For SCMD:** this is an **extrapolation**, not a finding at comparable scale — pretrained T5 Base-to-XXL, fine-tuned, autoregressive decoder, 100-word passages, against SCMD's 47M from-scratch model with a bidirectional denoiser. What it says concretely: SCMD's encoder is LUMEN's `α = 0` arm (each premise read without the target), the arm this paper calls a "severe quality penalty", and the paper's cheapest repair is to make only the *last* encoder layers joint over `[target-representation ; premise-representation]`. SCMD already encodes the target once as its own sequence, which is LUMEN's question encoder. In the measured units (target mean 67, premise mean 25 tokens), a live layer would read 92 positions per slot instead of 25; with the pilot's 4 encoder layers and packing, one live layer costs `(3·25 + 92)/(4·25) = 1.67×` encoder token-layers and two cost `(2·25 + 2·92)/(4·25) = 2.34×` [d, this reader's arithmetic, linear-in-tokens as in the paper's own FLOP model]. That is priced against an encoder that is already 64% of compute, so it should be tried only after the 67% padding is removed. **The compute saving does not transfer to training**: SCMD's premise encoder is trained, so nothing can be pre-computed across steps; it transfers to sampling and to evaluation campaigns, where a premise's unconditioned layers could be cached across every target that cites it. Properties touched: **permutation invariance over slots is preserved** (the same target representation is concatenated into every slot, and slots still never attend to each other); the **pointer head** would pool target-conditioned premise vectors, so pointer keys stop being a function of the premise alone and cannot be cached per premise; the **matched autoregressive arm** shares the encoder, so the change must be made in both arms or the comparison is confounded; **bitwise resume** is unaffected unless a cache is introduced, in which case the cache must be keyed on the checkpoint.

## Leads for next round
- term: late interaction in the reader; live encoder; memory encoder; layer-adjustable interaction
- cited: Li, Guo, Kumar 2022, "Decoupled context processing for context augmented language modeling" (arXiv:2210.05758) — the MemoryFiD baseline, and the source of the penalty figure LUMEN cites but does not print
- cited: Milbauer et al. 2023, "LAIT: Efficient multi-segment encoding in transformers with layer-adjustable interaction" (ACL 2023) — the same depth split for multi-segment inputs, outside retrieval; closest to SCMD's K-slot encoder
- cited: Hofstätter et al. 2022, "FiD-Light" (arXiv:2209.14290) — compresses what the decoder cross-attends to; bears on the `2·ns·d²` term LUMEN leaves standing
- cited: Wu et al. 2022b, "An efficient memory-augmented transformer for knowledge-intensive NLP tasks" (arXiv:2210.16773)
- author: de Jong / Zemlyanskiy (Google Research) — the round-1 plan names GLIMMER as the successor; it is not cited here (it postdates this paper) and should be read for whether a reranker over the memory replaces part of the live encoder
