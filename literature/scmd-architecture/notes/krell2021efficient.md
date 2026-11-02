# krell2021efficient — Efficient Sequence Packing without Cross-contamination: Accelerating Large Language Models without Impacting Performance

Mario Michael Krell, Matej Kosec, Sergio P. Perez, Andrew Fitzgibbon (Graphcore)
arXiv preprint 2021 (v2, 5 Oct 2022) · arXiv:2107.02027 · `pdf/krell2021efficient.pdf`

**Tier: T3** — unreviewed preprint (no published venue found in a search on 2026-09-27) with full method detail, released code, deterministic packing measurements and a 10-seed downstream check; held at T3 because every speed figure is measured on the authors' employer's accelerator, the headline table is a cycle-count estimate, and downstream quality is compared with published reference scores rather than an unpacked run of the same setup.
**Relevance: 3** — Q1 (packing as the answer to padding under fixed tensor shapes); the only source in this round that measures what packing changes in the mask, the positions, the loss and the optimiser.
**Read:** full text of the main paper (§1–§5) and appendices A, C, D, H, I, J, K, L, Q, T; appendices E–G (scaling estimate, packing theory, complexity), M–P and the code listings skimmed.

## Summary
Padding to a fixed length wastes half of all tokens when BERT is pre-trained on Wikipedia at length 512. The paper treats the remedy as bin packing: concatenate several short sequences into one fixed-length "pack", chosen by one of two histogram-based algorithms that run in seconds on the whole dataset and leave under 1% padding. To keep the packed model mathematically equivalent to the unpacked one it resets position indices per sequence, masks attention to a block-diagonal so sequences in a pack cannot see each other, and un-packs per-sequence losses. Packing raises the effective batch size, so either the batch is cut by the packing factor or the optimiser's decay parameters are adjusted. On the authors' accelerator the realised speed-up is 1.913 at length 512, with learning curves matching the unpacked run at equal effective batch size and SQuAD scores within 0.3 points of the published reference.

## Key points
- [V] Padding share: on the Wikipedia BERT pre-training set at length 512, padding is 50% of all tokens (4.17 billion of 8.33 billion); only 23.5% of samples are at full length. The theoretical speed-up from removing all padding is about 1.2 at length 128, 1.7 at 384 and 2.0 at 512. (§1, §2, Figure 1)
- [V] Other datasets: SQuAD 1.1 at length 384 has 44.801% real tokens (theoretical speed-up 2.232); GLUE-CoLA at length 128 has 8.849% real tokens and packs by a factor of 9.366. (appendix K Table 5, appendix L Table 6)
- [P] The abstract's "up to 89%" for GLUE-CoLA is the removable share, 1 − 1/9.366 = 89.3%; the raw padding share in Table 6 is 100 − 8.849 = 91.2%. The abstract understates rather than overstates. (abstract, Table 6; arithmetic by this reader)
- [V] Measured speed-up, phase-2 pre-training at length 512 (Table 1): no packing 1.000; greedy concatenation as in T5 about 1.5 at about 78% efficiency; the histogram heuristic at depth 3, 1.716 at 89.4%; the least-squares packer at depth 3, 1.913 at 99.7% efficiency, against a theoretical bound of 2.001. (§4.1, Table 1)
- [V] The cost of the model changes (mask, position lookup, loss un-packing) is 4.283–4.481% of throughput, "less than 5%". (Table 1, §5)
- [V] Table 1's speed-ups are estimates from profiled kernel cycle counts on a 16-chip IPU-M2000, not wall-clock timings; Figure 3 reports a realised total above 2× once data transfer is included. (§4.1, §4.2)
- [V] Full pre-training from scratch (Table 2): packing factor 1.17 and realised speed-up 1.15 at length 128; packing factor 1.70 and realised 1.68 (base) / 1.69 (large) at length 384. (§4.3, Table 2)
- [V] Change 1, positions: the position index restarts at each sequence in a pack, which turns the usual bias-add into an embedding lookup with an extra input. Without it accuracy stalls at 71.8% against a 72.1% target. (§3.2.1, §4.2.1)
- [V] Change 2, attention: a block-diagonal mask applied before the softmax so that sequences in one pack cannot attend to each other. Without it loss and accuracy "worsen drastically" and do not recover. The full attention matrix is still computed and then masked. (§3.2.2, §4.2.1, §4.4)
- [V] Change 3, loss: a naive cross-entropy over packs gives a per-pack weighted loss, so per-sequence losses must be un-packed; the token-level masked-LM loss needs no un-packing. (§3.2.3, appendix T.4)
- [V] Change 4, optimiser: packing increases the effective batch size by the packing factor. The direct fix is to cut the batch by the packing factor and keep everything else; scaling the learning rate with batch size instead slows convergence. (§3.3)
- [P] The alternative fix raises the LAMB decay parameters to the power p (0.81 becomes about 0.66 at p = 2), exact under the assumption that consecutive gradients are equal. (§3.3, appendix D)
- [V] Convergence: at equal effective batch size the packed and unpacked curves "almost" match per sample processed. With the batch kept and only the decay heuristic applied, early convergence is slower and the later stages match; the early behaviour cannot be fully recovered by hyperparameters. (§4.2, Figure 3)
- [V] Final quality: SQuAD 1.1 after packed pre-training, median of 10 fine-tuning seeds — F1 88.32 (base) and 90.65 (large) against reference 88.5 and 90.9; exact match 81.03 and 84.12 against 80.8 and 84.1. Fine-tuning itself was not packed. (§4.3, Table 3)
- [V] Equivalence was tested directly: in FP32, packed and unpacked processing give the same losses and weight updates. (appendix T.5)
- [V] Packing "slightly violates the i.i.d. assumption"; sorted batching violates it more and can slow convergence at large batch size. (§4.3, appendix C)
- [V] Packing pays only under two conditions: a skewed length distribution and hardware that prefers a fixed batch shape. Where variable shapes are efficient, sorted batching or un-padding gives the same or larger gain because the attention matrices are smaller. (appendix A)
- [V] The packers are cheap: the histogram heuristic takes about 0.03 s for the whole dataset, the least-squares packer 28.4 s at depth 3. (§4.1)
- [V] With small micro-batches a mean over real tokens gives tokens of short sequences more weight; the paper proposes dividing by the expected token count instead. (appendix T.6)

## Verified quotes
> "We show that, even after this pre-processing, padding tokens represent 50% of all tokens of the Wikipedia pre-training dataset at sequence length 512." — §1

> "Samples of length 512 represent only 23.5% of the dataset" — §1

> "512 dataset contains 8.33 billion tokens, of which 4.17 billion are padding tokens." — §2

> "the theoretical speed-up is around 1.2, at sequence length 384 this increases to 1.7, and finally at sequence length 512 (commonly used for phase 2 of pre-training) it is 2.0." — §2

> "In less common, but not extreme, cases (e.g. GLUE-cola with sequence length 128), the ratio is up to 89%." — p. 1, abstract

> "Hence, the theoretical un-padding speedup is 2.232." — sec. K

> "44.801 87.597 97.310 97.547" — sec. K, Table 5, efficiency (%) for SQuAD 1.1: no packing, heuristic depth 2, least-squares depth 3, heuristic depth 3/max

> "8.849 82.882" — sec. L, Table 6, efficiency (%) for GLUE-CoLA: depth 1, then depth 13/max

> "1.000 9.366" — sec. L, Table 6, packing factor for GLUE-CoLA: depth 1, then depth 13/max

> "50.0 99.9 ≈78 80.5 89.4 99.7 93.9 98.9 99.6" — sec. 4.1, Table 1, efficiency (%) by row: NONE, SORT, GREEDY, SPFHP depth 2, SPFHP depth 3, NNLSHP depth 3, SPFHP depth 4, 8, max

> "0.000 100 ≈4.48 4.283 4.287 4.287 4.294 4.481 4.477" — sec. 4.1, Table 1, overhead (%), same row order

> "1.000 1.000 ≈1.5 1.544 1.716 1.913 1.803 1.895 1.905" — sec. 4.1, Table 1, realized speed-up, same row order

> "With a value of 1.913, it is close to the theoretical upper bound of 2.001." — §4.1

> "adjustments come with an overhead of less than 5%." — §5

> "Since time measurements are quite noisy, we can profile the kernel and how many cycles it takes for processing a batch." — §4.1

> "Figure 3 shows that the realized total speed-up from packing exceeds 2x." — §4.2

> "1.17 1.70 1.17 1.70" — sec. 4.3, Table 2, packing factor: base at 128, base at 384, large at 128, large at 384

> "1.15 1.68 1.15 1.69" — sec. 4.3, Table 2, realized speed-up, same row order

> "when using the packed data format the position index needs to be reset with each new packed sequence." — §3.2.1

> "However, the accuracy stalls at 71.8% and does not reach the target accuracy of 72.1%." — §4.2.1

> "we propose directly masking the attention matrix with a block-diagonal mask before the attention softmax." — §3.2.2

> "we can see that without our adjustments, training loss and accuracy worsen drastically and a longer training time does not lead to a recovery." — §4.2.1

> "where the attention matrix is computed in its entirety and then masked." — §4.4

> "Simply feeding packs of sequences to the same implementation of cross-entropy would result in a per-pack weighted loss." — §3.2.3

> "Note that the MLM loss is applied on a token level and does not need any loss unpacking." — sec. T.4

> "the primary consequence of packing is an increase in the effective batch size (with respect to number of sequences and real tokens) with some added variation over different iterations." — §3.3

> "A direct solution is to reduce the computational batch size by the packing factor (average number of sequences per pack) and keep all other hyperparameters the same." — §3.3

> "A common approach is to scale the learning rate with the batch size. However, our experiments in Section 4.2 show that this reduces convergence speed." — §3.3

> "In the first setup, we see the curves almost matching perfectly when normalizing by the numbers of samples processed." — §4.2

> "We observe slower convergence early on in training due to the increased batch size." — §4.2

> "However, it is not feasible to completely recover the early convergence behavior of the smaller batch size by adjusting the hyperparameters." — §4.2

> "88.5 88.32 90.9 90.65" — sec. 4.3, Table 3, SQuAD 1.1 F1: base reference, base packed, large reference, large packed

> "80.8 81.03 84.1 84.12" — sec. 4.3, Table 3, SQuAD 1.1 exact match, same row order

> "The scores, computed as the median of 10 different seeds, are displayed in Table 3." — §4.3

> "For the fine-tuning training on SQuAD 1.1, we do not use packing." — §4.3

> "unpacked sequences processed with vanilla BERT result in the exact same losses and weight updates as the packed sequences processed with the modified packed BERT version." — sec. T.5

> "Packing slightly violates the i.i.d. assumption of data." — §4.3

> "Firstly, sorting the data can reduce the overall convergence speed when the batch size is large because it violates the i.i.d. assumption on the data distribution" — sec. C

> "The benefit of our algorithm is based on two assumptions: A skewed length distribution in the training dataset and a hardware setup that trains efficiently on a fixed batch size." — sec. A

> "approaches like FasterTransformer and the fairseq sorted batch approach will result in the same or even larger benefits (due to smaller self-attention matrices)." — sec. A

> "was around 0.03s and independent from the packing depth." — §4.1

> "The best speed-up is obtained with NNLSHP at depth 3 which required 28.4s on the CPU for processing and ran out of memory for larger depth." — §4.1

> "The efficiency of this approach is 78.24% (standard deviation of 0.005) compared to our 99.75% for NNLSHP." — sec. H

> "Instead of averaging using the real number of tokens, we propose using the expected number of tokens instead." — sec. T.6

> "results have been reproduced with a different framework on the Habana Gaudi accelerator" — §4.1

## Methods and evidence
- Data / setting: BERT base and large, masked-LM plus next-sentence objective, Wikipedia dump of 1 October 2020 tokenised at maximum lengths 128, 384 and 512 (more than 16 million sequences). Phase-2 runs follow the MLPerf v0.7 benchmark: from a standard checkpoint, 3 million sequences at length 512, to a target masked-LM accuracy. Full pre-training from scratch for the SQuAD check. LAMB optimiser. Hardware: Graphcore IPU-M2000 with 16 accelerator chips. Packing statistics also for SQuAD 1.1, eight GLUE tasks, LibriSpeech text and audio, PubMed abstracts and QM9 molecules.
- Baselines: no packing; sorted batching; greedy first-come concatenation as in T5 and RoBERTa; un-padding (Effective Transformer) in a simulated scaling study; first-fit-decreasing as the classical packer.
- Evaluation (metrics, seeds, variance, held-out?): packing efficiency, packing factor, overhead and realised speed-up — deterministic, no repetition needed; learning curves on a held-out validation set; SQuAD 1.1 F1 and exact match as the median of 10 fine-tuning seeds. Pre-training itself is one run per configuration. The unpacked comparison for Table 3 is the score published in the BERT paper, not a run on the same system.
- Artifacts (code / data / weights): packing code in appendix U and on the authors' GitHub; sequence-length histograms for the datasets; TensorFlow snippets for the mask and the loss; a public MLPerf submission.

## Limitations and caveats
- The authors concede: the hyperparameter adjustments are heuristics and the curves are "comparable but not identical"; packing is pointless when every sequence is already at full length; packing brings no saving on the quadratic attention cost, which un-padding and sorted batching do.
- Conflict of interest, visible from the affiliations: all four authors work for the vendor of the accelerator every speed figure was measured on, and the argument against sorted batching (recompilation on shape change) is strongest on that hardware. The paper says so itself: sorted batching "can be only efficient on GPUs".
- The reproduction on a second accelerator is cited to a reference that reads only "INTEL, 2021"; it cannot be checked from the text.
- Internal inconsistencies, none of which changes a conclusion: the phase-2 target accuracy is 71.2% in §4.2 and 72.1% in §4.2.1 and Figure 4; the theoretical bound is 2.001 in §4.1 and 2.013 in §4.4.
- Abstract against tables: "2x speedup for phase 2" is 1.913 as the Table 1 estimate and "exceeds 2x" only in Figure 3's wall-clock curve, which includes a data-transfer saving; "without impacting performance" rests on a comparison with published reference scores (F1 lower by 0.2–0.3, exact match higher by 0.02–0.3). The headline is within rounding of the evidence; `claims_exceed_evidence` is left false.
- Scale: BERT base and large on billions of tokens, single pass. No encoder-decoder, no generative objective, no small-data regime.

## Contradictions and tensions
- [[havasi2025edit]] — reports 3× token throughput from variable-length batches with no padding. Its masked baseline pads every sequence to 1024; this paper shows the masked objective itself does not require that, so part of that 3× is recoverable by packing alone. Conversely, this paper's claim that variable shapes are impractical is contradicted in kind by that paper's use of variable-length batches on GPUs.
- [[salhan2025what]] — that paper cites a BabyLM result that "avoiding sequence packing yields better results" at small data. It is a different operation: concatenation into one context with attention across the boundary, which is what this paper calls contamination and masks out. The two agree that unmasked concatenation costs quality.
- [[salhan2025what]] — shared mechanism: more tokens per update means fewer updates at fixed data. This paper finds slower early convergence from the larger effective batch and recommends cutting the batch by the packing factor; that paper finds its short-sequence, many-update runs best on syntactic benchmarks.
- [[references:dong2024flexattention]] — the curated note records that a materialised boolean mask costs throughput that grows with length and that a block mask skips masked blocks. This paper's mask is exactly the materialised kind (computed in full, then masked) and its "less than 5%" overhead is measured at length 512 on different hardware; it should not be assumed on a GPU at other lengths.
- [[gu2019levenshtein]] — no conflict, different axis: that paper removes the padded canvas at inference, this one removes padding at training under a fixed shape.

## Open questions
- How efficient is packing on a length distribution with a heavier tail than Wikipedia's, where a few examples exceed any sensible pack length?
- Does equivalence survive a loss that is weighted per example rather than per token? The paper proves it for a token-level loss and handles the per-sequence loss separately.
- What is the mask overhead on a GPU with a compiled static graph? The 4.3–4.5% is a cycle count on another architecture.
- For SCMD: the mechanism transfers directly, the numbers are an **extrapolation** (BERT base/large, natural language, single pass, a different accelerator). The paper's arithmetic is that realised speed-up tracks the packing factor minus a few percent, so SCMD's measured waste sets the ceiling: an encoder at 67% padding and a decoder canvas at 88% padding are both above the 50% that gave 1.913 here. Three of the paper's changes map onto SCMD and one does not. (i) **Permutation invariance over slots**: packing several premises into one fixed-length row needs the block-diagonal mask and the per-premise position reset; both keep each premise's encoding independent of its pack-mates, and the paper's FP32 test — packed and unpacked give identical losses and updates — is the test to copy, run once per slot permutation. (ii) **The pointer head**: a pointer names a slot, so the pack must carry a slot-to-span map for pooling and for cross-attention; the paper has no counterpart and this bookkeeping is new work. (iii) **The loss**: the masked-diffusion loss is per token but weighted per example by its own noise level, so it is the paper's per-sequence case, not its token-level case, and needs un-packing; the small-micro-batch weighting problem of appendix T.6 applies at micro-batch 8–32. (iv) **The matched autoregressive arm**: packing is independent of the objective and can be applied identically to both arms' encoders, so it does not unbalance the pair. (v) **Bitwise resume**: packing is a deterministic pre-processing step and keeps every tensor shape fixed, so it is compatible with a compiled static graph and exact resume, provided the per-epoch packs are derived from the epoch's seed; distractors are re-drawn every epoch, so packs cannot be computed once offline as here. One warning carries over unchanged: packing multiplies the examples per step, and at a fixed number of epochs that divides the number of optimiser updates; the paper's remedy is to cut the batch, not to raise the learning rate.

## Leads for next round
- term: "sequence packing"; "cross-contamination"; "un-padding"; "sorted batching" / "length bucketing"; "document mask"; "packing factor"; "shortest-pack-first histogram packing"
- cited: [5] ByteDance, Effective Transformer (un-padding with custom kernels); [21] NVIDIA Faster Transformer (sorted batching)
- cited: [16] Liu et al. 2019, RoBERTa — the ablation on mixing documents in one sequence (F1 lower by 0.35%) and on removing next-sentence prediction
- cited: [2] Bottou, Curtis, Nocedal 2018 and [18] Meng et al. 2019 — convergence when batches are not i.i.d. (the argument against sorting)
- cited: [35] You et al. 2019, LAMB optimiser
- search: later encoder work that adopted unpadding or packing as a default (for example the ModernBERT line) — for a GPU-side measurement of the same saving
- author: Mario Michael Krell; Graphcore research
