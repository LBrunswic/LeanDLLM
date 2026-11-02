# gu2019levenshtein — Levenshtein Transformer

Jiatao Gu, Changhan Wang, Jake Zhao (Junbo) (Facebook AI Research; New York University / Tigerobo)
NeurIPS 2019 · arXiv:1905.11006v2 · `pdf/gu2019levenshtein.pdf`

**Tier: T2** — peer-reviewed at NeurIPS with code released in fairseq and a full algorithm listing; held at T2 because every score is a single run, parity with autoregression on the large dataset depends on distillation from an autoregressive teacher, and replication by others was not checked inside this KB (a candidate for T1 if round 2 confirms it).
**Relevance: 2** — Q1 (length decided by a learned insertion count, no padded canvas at inference) and Q5 (output heads of a non-autoregressive decoder). All evidence is translation, summarisation and post-editing.
**Read:** full text, §1–§6 and appendices A–D.

## Summary
The Levenshtein Transformer (LevT) generates a sequence by alternating deletion and insertion instead of filling a canvas of fixed length. One refinement iteration runs three classifiers on the same encoder-decoder Transformer: mark tokens to delete, predict how many placeholders to insert in each gap, then fill the placeholders with tokens; every operation inside a stage is parallel. It is trained by imitation learning against an expert derived from the Levenshtein distance, with inputs drawn from a mixture of noised targets and the model's own output. At Transformer-base size it matches the autoregressive baseline on translation and summarisation when trained on distilled targets, and decodes in about two iterations, 1.8–4× faster in latency and up to 5× with early exit.

## Key points
- [V] Three policies per iteration, each parallel across positions: delete tokens, insert placeholders, replace placeholders with tokens. (§2.2)
- [V] Length is decided by the placeholder classifier: for every adjacent pair of positions it predicts a count from 0 to K_max of tokens to insert, from the concatenation of the two hidden states. No separate length predictor and no pad-filled canvas. The value of K_max is not given. (§3.1, eq. 4)
- [V] Deletion is a binary keep/delete decision per token; the fill step is a softmax over the vocabulary whose weights are tied to the embedding matrix. Only insertion and deletion are modelled, no substitution. (§3.1 eq. 3 and 5, footnote 2)
- [V] The three heads share one decoder by default, so one iteration costs three full decoder passes; early exit for the deletion and placeholder heads reduces this. (§3.1)
- [V] Training is imitation learning. The expert is either an oracle computed from the Levenshtein distance by dynamic programming or the same oracle applied to an autoregressive teacher's beam output. (§3.2)
- [V] Model size: Transformer base — width 512, feed-forward 2048, 8 heads, 6 layers — trained on 8 GPUs for at most 300K steps at about 65,536 tokens per step. The paper gives no parameter count. (§4.1, appendix C.1)
- [V] Data: 608,319 (Ro-En), 4,500,966 (En-De), 2,000,000 (En-Ja) sentence pairs and 3,803,957 Gigaword pairs; BPE vocabularies of 18k–37k. (appendix B, Table 4)
- [V] Quality against autoregression with beam 4 (Table 1, BLEU): Ro-En 32.30 vs LevT 33.02 (oracle) and 33.26 (distillation); En-De 27.17 vs 25.20 and 27.27; En-Ja 43.68 vs 42.36 and 43.17. Gigaword ROUGE-L 35.13 vs 34.34 and 34.51. (Table 1)
- [P] Without distillation LevT beats autoregression only on the smallest dataset (Ro-En, +0.72 BLEU) and loses on En-De (−1.97), En-Ja (−1.32) and Gigaword. With distillation it is within ±1 BLEU everywhere. Differences derived from the Table 1 cells quoted below. (Table 1)
- [V] Speed (Table 1, latency in ms / decoder iterations, one sentence at a time on one V100): Ro-En 349 / 27.1 for beam-4 autoregression vs 90 / 2.03 for distilled LevT; En-De 369 / 28.1 vs 92 / 2.05; Gigaword 149 / 10.1 vs 84 / 1.73. (Table 1, §4.1)
- [P] The speed advantage shrinks with output length: about 3.9× and 4.0× on translation (27–28 autoregressive steps) but 1.8× on Gigaword (10.1 steps), and 1.4× against greedy autoregression there (116 ms vs 84 ms). Ratios derived from the quoted cells. (Table 1)
- [V] The "up to ×5" headline is the early-exit variant, which the paper says costs some quality. (§4.1, Figure 4b)
- [V] On En-De with a cap of 10 iterations, the average is 2.43 iterations and most sentences finish in 1–4. (appendix C.4, Table 6)
- [V] Weight sharing (Table 2a, En-De, distillation): sharing all three heads 27.27; sharing placeholder and token heads with a separate deletion decoder 27.73; no sharing 25.11. The paper reads this as +0.5 BLEU for a separate deletion decoder. (§4.1, Table 2a)
- [V] Against other refinement models on the same table: Mask-Predict with one length candidate 26.56, iterative refinement (Lee et al.) 21.61, LevT 27.27. (Table 2a)
- [V] Training on the model's own roll-in matters: replacing it with pure denoising drops Ro-En BLEU from 33.02 to 31.78 although the deletion loss is lower. (§4.1, Table 2b)
- [V] Beam search and noisy parallel decoding give little gain; the model's log-probability is a poor score for ranking outputs. (§3.3)
- [V] The placeholder head is biased toward inserting nothing, which shortens outputs; a penalty γ ∈ [0, 3] on the zero-insertion logit is tuned at decoding. (§3.3)
- [V] With oracle deletions, and further with oracle placeholder counts, quality rises sharply (Figure 5): the where-and-how-many decisions are the bottleneck, not token filling. (§4.2)

## Verified quotes
> "We essentially decompose one iteration of our sequence generator into three phases" — §2.2

> "Within each stage, all operations are performed in parallel." — §2.2

> "Placeholder Classifier: LevT predicts the number of tokens to be inserted at every consecutive position pairs, by casting the representation to a categorical distribution" — §3.1

> "of tokens it predicts, we insert the considered number of placeholders at the current position." — §3.1

> "Deletion Classifier: LevT scans over the input tokens (except for the boundaries) and predict" — §3.1

> "with parameters being shared with the embedding matrix." — §3.1

> "We only consider the variant which only computes insertion and deletion. No substitution is considered." — §3.2, footnote 2

> "there is room for improvement as one decoding iteration requires three full passes of the network." — §3.1

> "We use imitation learning to train the Levenshtein Transformer." — §3.2

> "we first train an autoregressive teacher model using the same datasets and then replace the ground-truth sequence" — §3.2

> "We adopt the model architecture of Transformer base (Vaswani et al., 2017) for the proposed LevT model and the autoregressive baseline." — §4.1

> "By default, we set dmodel = 512, dhidden = 2048, nheads = 8, nlayers = 6, lrmax = 0.0005, label-smooth = 0.1, warmup = 10000 and dropout = 0.3." — sec. C.1

> "trained on 8 Nvidia Volta GPUs with maximum 300K steps and a total batch-size of around 65, 536 tokens per step" — §4.1

> "608,319 4,500,966 2,000,000" — sec. B, Table 4, training-set sizes: Ro-En, En-De, En-Ja

> "3,803,957" — sec. B, Table 4, Gigaword training pairs

> "34,983 37,009 17,952 / 17,801" — sec. B, Table 4, vocabulary sizes: Ro-En, En-De, En-Ja (source / target)

> "31.67 26.89 42.86 37.31 18.10 34.65" — sec. 4.1, Table 1, autoregressive greedy column: Ro-En, En-De, En-Ja BLEU, then Gigaword ROUGE-1/2/L

> "32.30 27.17 43.68 37.87 18.92 35.13" — sec. 4.1, Table 1, autoregressive beam-4 column, same row order

> "33.02 25.20 42.36 36.14 17.14 34.34" — sec. 4.1, Table 1, LevT trained on the oracle, same row order

> "33.26 27.27 43.17 37.40 18.33 34.51" — sec. 4.1, Table 1, LevT trained with distillation, same row order

> "326 / 27.1 343 / 28.1 261 / 22.6 116 / 10.1" — sec. 4.1, Table 1, latency ms / iterations, autoregressive greedy: Ro-En, En-De, En-Ja, Gigaword

> "349 / 27.1 369 / 28.1 306 / 22.6 149 / 10.1" — sec. 4.1, Table 1, autoregressive beam 4, same row order

> "90 / 2.03 92 / 2.05 106 / 1.97 84 / 1.73" — sec. 4.1, Table 1, LevT with distillation, same row order

> "We measure the speed by the averaged generation latency of generating one sequence at a time on single Nvidia V100 GPU." — §4.1

> "shows that although it compromises the quality a bit, our model with early exit achieves up to ×5 speed-up (execution time) comparing against a strong autoregressive Transformer using beam-search." — §4.1

> "most predictions are gotten in 1-4 iterations, and the average number of iterations is 2.43." — sec. C.4

> "25.50 27.73" — sec. 4.1, Table 2a, placeholder and token heads shared, deletion separate: oracle, distillation

> "25.20 27.27" — sec. 4.1, Table 2a, all three heads shared: oracle, distillation

> "− 25.11" — sec. 4.1, Table 2a, no sharing: oracle not run, distillation

> "− 21.61" — sec. 4.1, Table 2a, iterative refinement (Lee et al.), distillation

> "− 26.56" — sec. 4.1, Table 2a, Mask-Predict with length beam 1, distillation

> "Also, it shows another +0.5 BLEU improvement by not sharing the deletion operation with insertion compared to the default setting" — §4.1

> "For fair comparison, we use the result with length beam 1 from Ghazvininejad et al. (2019)." — §4.1

> "33.02 31.78" — sec. 4.1, Table 2b, Ro-En BLEU: mixed roll-in, then pure denoising

> "Moreover, we find that using search (instead of greedy decoding) or nosiy parallel decoding (Cho, 2016) does not yield much gain in LevT." — §3.3

> "the log-probability of LevT is not a good metric to select the best output." — §3.3

> "Overly inserting “empty” placeholders may result in shorter output." — §3.3

> "penalty term γ ∈ [0, 3] is subtracted from the logits of 0 in Eq. (4)." — §3.3

> "both MT and PE tasks have huge improvement if every step the oracle deletion is given." — §4.2

## Methods and evidence
- Data / setting: WMT'16 Ro-En, WMT'14 En-De, WAT'17 Small-NMT En-Ja, English Gigaword; synthetic and real (WMT'17) automatic post-editing. Conditional generation from a source sentence through a standard encoder; the decoder starts from an empty sequence for generation or from another system's output for refinement.
- Baselines: an autoregressive Transformer base (greedy and beam 4), which is also the distillation teacher; published numbers for iterative refinement (Lee et al. 2018) and Mask-Predict (Ghazvininejad et al. 2019) at length beam 1.
- Evaluation (metrics, seeds, variance, held-out?): BLEU, ROUGE-1/2/L, TER on the standard test sets; latency at batch size 1 on one GPU plus decoder-iteration counts. Checkpoints selected on validation BLEU or ROUGE-2 because the training loss contains random terms. One run per cell; no seeds or intervals.
- Artifacts (code / data / weights): code released in fairseq (`examples/nonautoregressive_translation`); training and decoding algorithms listed in appendix A.

## Limitations and caveats
- The authors concede that early exit trades quality for speed and that search does not help.
- Not conceded: parity with autoregression on the 4.5M-pair dataset is reached only with sequence-level distillation from the autoregressive baseline itself. On raw targets LevT is 1.97 BLEU behind on En-De.
- Latency is measured at batch size 1. Decoder iterations (about 2 against 27) overstate the saving, because each LevT iteration is up to three decoder passes; the paper reports both and the latency ratio is the honest one. Throughput at large batch is not reported.
- The abstract's "comparable or even better performance with much-improved efficiency" agrees with Table 1 for the distilled model. The "×5" in the contributions list is the early-exit point of Figure 4b, not a Table 1 row, and is labelled as such in §4.1. `claims_exceed_evidence` is left false.
- K_max and the parameter count are not stated.
- Decoding is greedy and deterministic. Nothing is said about drawing diverse samples, which a pass@k evaluation needs.

## Contradictions and tensions
- [[havasi2025edit]] — classes LevT among edit models that are "heuristic-based and do not show that they properly sample from the target distribution": LevT is trained by imitation of an expert policy and has no likelihood or probability path. The present paper agrees in effect, reporting that its own log-probability does not rank outputs.
- [[references:ghazvininejad2019maskpredict]] — LevT's Table 2a compares against Mask-Predict restricted to one length candidate (26.56 on En-De). The curated note's Table 5 records the same 26.56 at one candidate, 27.09 at three candidates and 27.27 at the gold length. Allowed its own length mechanism, Mask-Predict is 0.18 BLEU behind LevT's 27.27, not 0.71; and LevT with a learned length equals Mask-Predict with the true length. The two papers therefore agree that length is worth about 0.7 BLEU on En-De and disagree only on how the comparison should be framed.
- [[references:kim2025flexmdm]] — the masked-diffusion descendant of the same idea: a learned expected number of insertions per gap, inside a likelihood-based objective rather than imitation learning.
- [[krell2021efficient]] — no conflict, different axis: packing removes padding at training time under a fixed shape; LevT removes the padded canvas at inference. The LevT paper says nothing about padding in its training batches.

## Open questions
- Does the two-to-three-iteration convergence hold without distillation, where the targets are multi-modal? The paper attributes the low iteration count to the teacher's output having fewer modes.
- How does the placeholder head behave on a heavy-tailed length distribution? All four datasets are sentences.
- For SCMD: the model is at **comparable size** (Transformer base, width 512, six layers per stack — the pilot's width) but on a **different task and data regime** (0.6M–4.5M sentence pairs, BLEU, single pass with a distillation teacher), so the architecture is a precedent at scale and the numbers are an extrapolation. What it offers is a concrete mechanism for the 88%-padded decoder canvas: decide length with a per-gap insertion-count classifier and refine in two or three iterations rather than denoise a fixed canvas. Four properties are touched. (i) **The pointer head**: the fill step is a softmax tied to the embedding matrix; extending it to a joint softmax over syntax tokens and K slot pointers changes nothing structurally, but the placeholder and deletion heads add two more outputs to supervise and the paper tests no copy mechanism. (ii) **The matched autoregressive arm**: parity here needed distillation from the autoregressive model; using SCMD's autoregressive arm as a teacher would make the two arms dependent, and without it the precedent is a loss of about 2 BLEU on the large dataset. (iii) **Bitwise resume**: the training inputs are partly the model's own samples, so the data stream depends on the weights and the sampler state; resume is possible but the state to restore is larger than a data cursor. (iv) Permutation invariance over slots is untouched, since the encoder is unchanged. Two cautions specific to SCMD's measurements: a third of proofs are 8 tokens or fewer, where this paper's own speed advantage falls to 1.4–1.8×; and greedy deterministic decoding gives one proof per target, while the project's evaluation standard is pass@32 and above.

## Leads for next round
- term: "dual policy learning"; "placeholder prediction"; "insertion-deletion non-autoregressive"; "roll-in policy"; "sequence-level knowledge distillation" for non-autoregressive models
- cited: Stern et al. 2019, "Insertion Transformer: Flexible sequence generation via insertion operations"
- cited: Lee, Mansimov, Cho 2018, "Deterministic non-autoregressive neural sequence modeling by iterative refinement" — the iterative-refinement baseline and the length-prediction convention
- cited: Gu, Liu, Cho 2019, "Insertion-based decoding with automatically inferred generation order" (arXiv:1902.01370)
- cited: Kim and Rush 2016, sequence-level knowledge distillation
- cited: Welleck et al. 2019, non-monotonic sequential text generation
- not cited, from this reader's memory and to be verified before use: Kasai et al., "Deep Encoder, Shallow Decoder: Reevaluating Non-autoregressive Machine Translation" (ICLR 2021) — a published re-evaluation of the speed comparisons this literature makes against autoregression
- author: Jiatao Gu (non-autoregressive translation line)
