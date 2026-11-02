# deschenaux2025partition — Partition Generative Modeling: Masked Modeling Without Masks

Justin Deschenaux, Lan Tran, Caglar Gulcehre (EPFL)
ICLR 2026 (per the archived PDF's header; the KB record still lists the venue as arXiv) · arXiv:2505.18883v3 · `pdf/deschenaux2025partition.pdf`

**Tier: T2** — peer-reviewed (ICLR 2026 header), baselines reproduce MDLM's published perplexities, the complementary-masking effect is isolated by a control, timings carry mean ± s.d.; held at T2 and flagged because a stated contribution (a 1.95 perplexity gain for PGM on LM1B) disagrees with the paper's own Table 1 (0.87), the quality match at L = 1024 needs 19–58% more parameters, the complementary-masking control costs 2× compute with no equal-compute arm, and perplexities are single runs.
**Relevance: 3** — Q4 (process only unmasked positions; predict only the positions to be decoded), Q3 (encoder/decoder depth split), with the only short-context (L = 128) measurements of this idea.
**Read:** full text — main body, Appendices A–E (image tables D.3 skimmed).

## Summary
PGM replaces the mask token with a partition. Each training sequence is split into two groups;
group-wise attention stops information crossing between them, and the network predicts each group
from the other, so every position is supervised in one forward pass and the MDLM objective is
evaluated at two complementary masking rates at once. The Partition Transformer has an encoder with
group-wise self-attention, a GroupSwap cross-attention layer that moves each position's information
to the opposite group, and a decoder of cross-attention-only layers. At sampling time the encoder
sees only clean tokens and the decoder computes logits only at the positions about to be decoded.
On OpenWebText (L = 1024) this gives 5.3× the sampling throughput of MDLM, but matching MDLM's
perplexity there needs more parameters and training is 16–22% slower. On LM1B (L = 128) a PGM of the
same size is 0.87 perplexity better, samples 1.79× faster and trains at no loss of throughput.

## Key points
- [V] Partitioning: each token goes to group 1 with probability 1 − α_t and to group 0 otherwise; predictions at group-0 positions depend only on group-1 tokens and vice versa. (§3.1)
- [V] One forward pass evaluates the MDLM objective at two complementary masking rates, with loss weight w(t) on one group and w(1 − t) on the other; the loss is computed at every position. (§3.1, Eq. 7–8)
- [V] Encoder: group-wise self-attention blocks, standard bidirectional blocks except that tokens in different groups cannot attend to each other. (§4)
- [V] Decoder: cross-attention to the encoder output only, no self-attention, so predictions are computed solely at the positions that will be decoded. (§4)
- [V] Sampling throughput at L = 1024 (OWT, batch 32): 5,585.57 tok/s (PGM 8/8) and 5,518.09 (PGM 6/6, dim 1024) against 1,043.22 for MDLM. (Table 1)
- [V] Sampling throughput at L = 128 (LM1B): 1,930.93 tok/s (PGM 6/6) against 1,081.57 for MDLM — 1.79× [d], a third of the long-context gain. (Table 1)
- [V] Quality at L = 128, equal size: validation PPL 26.80 (PGM 6/6, 171M) against 27.67 (MDLM, 170M); MDLM with complementary masking at 2× batch reaches 25.72. (Table 1)
- [V] Quality at L = 1024 needs more parameters: PPL 22.61 (PGM 8/8, 203M) and 21.43 (PGM 6/6 at dim 1024, 268M) against 23.07 (MDLM, 170M). (Table 1)
- [V] At the same depth and width as MDLM, PGM is worse at L = 1024: 26.96 (PGM 6/6) against 25.35 (MDLM) after 200k steps on OWT. (Table 5 right, §5.1)
- [C: vs its own Table 1] The introduction, §5.1 and the Table 5 caption state that PGM is 1.95 perplexity better than MDLM on LM1B. Table 1 gives 27.67 − 26.80 = 0.87 for PGM; 1.95 is 27.67 − 25.72, the MDLM-with-complementary-masking control. (§1 contribution 3 vs Table 1)
- [V] Training is not cheaper. Forward + backward throughput on one A100: LM1B 794.42 seq/s (PGM 6/6) against 714.80 (MDLM); OWT 68.04 (PGM 8/8) and 62.85 (PGM 6/6, dim 1024) against 80.86 (MDLM). (Table 3)
- [V] The authors attribute the training overhead to dense attention masks in PyTorch's default kernel and note the attention matrices become block-diagonal once tokens are reordered by group. (App. A, E.1)
- [V] Depth split, LM1B at 200k steps (validation PPL): MDLM 34.29; PGM 8/4 32.83, 10/2 33.55, 4/8 32.84, 6/6 32.69. Balanced is best, encoder-heavy 10/2 is worst among PGMs. (Table 5 left)
- [V] Data-independent GroupSwap queries do as well as data-dependent ones: 32.69 against 32.70 (logsumexp) and 33.89 (mean). (Table 5 left, §5.1)
- [V] Complementary masking in isolation (a standard bidirectional MDLM trained on two complementary masked copies of each sequence, at double the batch size) improves LM1B PPL from 27.67 to 25.72 and OWT from 23.07 to 22.98. (Table 1, §5.3)
- [V] That control used twice the compute. (App. E.1)
- [V] The gain from complementary masking depends on length, not dataset: on OWT at context 128 it gives 37.92 against 39.90 after 200k steps, and the authors conclude PGMs may need no extra parameters when sequences are short. (App. D.1)
- [V] Complementary masking produces occasional spikes in the training loss, in MDLM and PGM alike; all runs converged. (App. D.4)
- [V] Scale: 12 or 16 layers, width 768 or 1024, 170M–268M parameters, batch 512, 1M steps, Adam at 3e-4; LM1B at L = 128 padded (bert-base-uncased tokenizer), OWT at L = 1024 packed (GPT-2 tokenizer). Training took about 22 hours for LM1B and 4.5 days for OWT. (§5.1, App. C, E.1)
- [P] Downstream multiple-choice accuracy (eight lm-eval tasks, ranked by NELBO) is similar for PGM and MDLM; PGM is ahead on six of eight before distillation. (Table 2)

## Verified quotes
> "Published as a conference paper at ICLR 2026"

> "On OpenWebText, PGMs achieve 5–5.5× higher throughput than MDLM while producing samples with lower Generative Perplexity."

> "group 1 with probability pt = 1 − αt , and to group 0 otherwise."

> "Predictions at positions in group 0 depend only on tokens in group 1, and vice-versa (Figure 2)."

> "single forward pass, PGMs evaluate the MDLM training objective at two complementary masking rates."

> "PGMs compute the loss at every position, yielding two gradient contributions per training sample."

> "The encoder is made of partition-wise self-attention blocks, which are similar to standard bidirectional transformer blocks except that tokens in separate groups do not attend to each other."

> "Importantly, there is no self-attention layer in the decoder, which allows efficient generation, as we can compute predictions solely at the positions that we will decode."

> "We show that PGM are trained with denser supervision than MGM. Since each group predicts the other, a single sequence yields two complementary training signals. This reduces gradient variance and yields a 1.95 reduction in validation perplexity on LM1B (Chelba et al., 2014) compared to MDLM with the same number of layers."

Table 1 is printed column by column in the text layer. LM1B rows are MDLM, MDLM (complementary
masking), PGM 6/6; OWT rows are MDLM, MDLM (complementary masking), PGM 8/8, PGM 6/6 (dim 1024).

> "170M 170M 171M"

> "27.67 25.72 26.80"

> "3.78 3.78 2.12"

> "1'081.57 1'081.57 1'930.93"

> "170M 170M 203M 268M"

> "23.07 22.98 22.61 21.43"

> "31.41 31.41 5.86 5.93"

> "1'043.22 1'043.22 5'585.57 5'518.09"

Table 3, forward + backward sequences per second: LM1B rows MDLM, PGM 6/6; OWT rows MDLM, PGM 8/8,
PGM 6/6 (dim 1024).

> "714.80 ± 15.47 794.42 ± 18.81"

> "80.86 ± 0.15 68.04 ± 0.08 62.85 ± 0.19"

> "On LM1B, PGM introduces a negligible overhead over MDLM. On OWT, our PGM with 6 encoder and decoder layers and an embedding dimension of 1024 achieves around 75% of the training throughput of MDLM."

> "To match the validation perplexity of the MDLM baseline at a context length of 1024, our models require a slight increase in parameters."

> "PGMs offer faster inference, their training is slightly more computationally expensive (Section E), as we use torch's default attention implementation"

> "By reordering tokens according to their group assignment, the self-attention matrices becomes block-diagonal."

> "On OpenWebText, PGMs with the same number of layers and embedding dimension as MDLM slightly underperform (Table 5, right)."

Table 5, 200k steps. LM1B rows: MDLM, MDLM (complementary masking), PGM 8/4, 10/2, 4/8, 6/6,
6/6 (lsm), 6/6 (mean). OWT rows: MDLM, MDLM (complementary masking), PGM 6/6, 8/8, 10/6,
6/6 (dim 1024).

> "34.29 30.87 32.83 33.55 32.84 32.69 32.70 33.89"

> "25.35 25.32 26.96 25.10 25.19 23.75"

> "Table 5 (left) shows that balanced models with equal numbers of encoder and decoder layers outperform imbalanced variants."

> "we isolate the effect of complementary masking (Sec. 3) by training a standard bidirectional Transformer with double the batch size."

> "Experiments with complementary masking required twice the computational resources due to larger batch sizes and gradient accumulation."

> "Indeed, after 200k training step, the MDLM with complementary masking achieved a validation PPL of 37.92, outperforming the standard MDLM, which reached 39.90. This suggests that PGMs may not need extra parameters when the sequence length is short."

> "Complementary masking introduces occasional spikes in the training loss in both MDLMs and PGMs"

> "with 12 layers and an embedding dimension of 768, without time conditioning. We train with a global batch size of 512 for 1M steps, dropout of 0.1, and the Adam optimizer with learning rate 3 × 10−4"

> "For PGM, we use the Partition Transformer architecture (Sec. 4) with 12 or 16 layers, embedding dimensions of 768 or 1024, and varying numbers of encoder and decoder layers."

> "LM1B, all models use a context length of 128, with shorter documents padded and tokenized using"

> "approximately 22 hours for LM1B, 4.5 days for OWT, and 3.8 days for ImageNet."

> "On LM1B, we obtain a validation perplexity of 27.67 after 1M steps (compared to MDLM's reported 27.04), while on OWT, we reach 23.07 (versus MDLM's 23.21)."

> "Our code and model artifacts will be released under the MIT license."

## Methods and evidence
- Data / setting: LM1B (L = 128, padded) and OpenWebText (L = 1024, packed, last 100k documents
  held out), plus class-conditional ImageNet-256 in VQGAN tokens (1,024 tokens, 24 blocks, 500k
  steps). Objective: the MDLM NELBO applied to both groups. All models trained from scratch for 1M
  steps at batch 512.
- Baselines: MDLM (12 layers, width 768, 170M) re-trained by the authors and reproducing the
  published perplexities; MDLM with complementary masking; MaskGIT for images; GPT-2 small with KV
  cache as a throughput reference (Fig. 1).
- Evaluation (metrics, seeds, variance, held-out?): validation perplexity (NELBO bound, Monte-Carlo),
  generative perplexity under GPT-2 Large with float64 sampling and unigram entropy over 1,024
  samples, eight downstream multiple-choice tasks, FID/IS over 50k images. Latency and throughput
  are mean ± s.d. over 20–100 batches on one A100. No seed variance on any quality metric.
- Artifacts (code / data / weights): promised under MIT licence; no URL in the archived text.

## Limitations and caveats
- The authors concede the extra parameters at L = 1024 (attributed to the GroupSwap layer) and the
  slower training.
- **Text and table disagree.** Contribution (3), §5.1 and the Table 5 caption credit PGM with a
  1.95 perplexity gain on LM1B; Tables 1 and 5 show 0.87 for PGM and 1.95 for the
  complementary-masking MDLM control. The abstract's own numbers (5–5.5×, 7.5×, FID 4.56, 3.9×) do
  match the tables, so `factor.claims_exceed_evidence=true` is set for the introduction's claim,
  not the abstract's.
- "Lower Generative Perplexity than MDLM" on OWT is achieved by models with 203M and 268M
  parameters against 170M.
- The complementary-masking control doubles the batch and the compute. No arm trains a plain MDLM
  at the same doubled batch with independent masks, so the 1.95 gain is not separated from the gain
  of a larger batch.
- The training-throughput claim is an implementation statement (dense masks under `sdpa`); the
  block-diagonal kernel that would make training cheaper is future work, so no training saving is
  measured anywhere in the paper.
- LM1B sequences are padded to 128, so the L = 128 throughput figures include padding positions.

## Contradictions and tensions
- [[arriola2025encoder]] — E2D2 puts 71–88% of its layers in the encoder (10/2, 20/8, 28/4); PGM's
  only split ablation finds 10/2 the worst PGM and 6/6 the best on perplexity. The decoders differ
  (E2D2's has fused self- and cross-attention, PGM's has cross-attention only), so the two results
  bound rather than contradict each other.
- [[sahoo2025esoteric]] — both restrict the forward pass to clean tokens plus the positions being
  decoded. Eso-LM does it with causal attention over a shuffled sequence and pays about 4–5
  perplexity points at α0 = 1; PGM keeps bidirectional attention within a group and pays
  parameters at L = 1024 and nothing at L = 128. PGM describes Eso-LM as still using mask tokens in
  training (§6).
- [[feng2025theoretical]] — PGM makes each sampling step cheaper and leaves the number of steps
  unchanged; it does not address the sequence-error bound, which concerns tokens sampled together.
- [[references:zheng2024timeagnostic]] — followed: logits are cast to float64 before sampling, so
  the generative-perplexity figures do not carry the float32 truncation artefact.
- [[references:sahoo2024mdlm]] — the baseline; re-trained numbers agree with the published ones to
  within 0.63 (LM1B) and 0.14 (OWT) perplexity [d].

## Open questions
- Does complementary masking beat a plain MDLM given the same total compute?
- What does a group-sorted, block-diagonal attention kernel do to training throughput? The paper
  predicts a saving and measures none.
- Does the cross-attention-only decoder survive a conditional setting, where the decoder must also
  attend to an external memory?
- For SCMD: the L = 128 result is the nearest published regime to SCMD's proofs (median 18, mean 85
  tokens), and there PGM costs neither parameters nor training throughput while improving
  perplexity by 0.87 and sampling 1.79× faster. It is still an **extrapolation**: 170M parameters,
  single-pass natural language, unconditional, against 47M, ~100 epochs and a premise-conditioned
  decoder. Two things follow. (i) Mask-free decoding attacks the wrong cost for SCMD. The gain comes
  from not computing on masked positions in the denoiser; SCMD's denoiser is 36% of compute and its
  canvas is 88% *padding*, which PGM does not remove, while the 64% spent in the premise encoder is
  untouched. (ii) The transferable idea is the dense supervision. Because SCMD's encoder output is
  independent of the proof mask, two complementary masks of one proof could share a single encoder
  pass, so the second decoder pass would add roughly 36% to a step rather than 100% [d, from the
  brief's 64/36 split]; the paper's own control only shows the benefit at 2× compute, and warns of
  loss spikes. Properties touched: the **matched autoregressive arm** (GroupSwap has no AR
  counterpart, so `causal` would stop being the only difference between arms; complementary masking
  alone keeps the arms matched); the **pointer head** (logits are produced only at positions to
  decode, which is compatible with a joint vocabulary-plus-slot softmax but untested);
  **slot permutation invariance** is unaffected because the partition is over proof positions;
  **bitwise resume** needs the group assignment drawn from the checkpointed RNG stream, as the mask
  already is.

## Leads for next round
- term: "complementary masking"; "group-wise attention"; "GroupSwap"; "Halton sampler" for unmasking order.
- cited: Besnier et al. 2025, "Halton scheduler for masked generative image transformer", arXiv:2503.17076 — far-apart positions are decoded together to cut the mutual information between parallel tokens.
- cited: Deschenaux & Gulcehre 2024, "Promises, outlooks and challenges of diffusion language modeling", arXiv:2406.11473 — source of the claim that decoding on shorter sequences than trained degrades quality.
- cited: Deschenaux & Gulcehre 2025, "Beyond autoregression: Fast LLMs via self-distillation through time" (SDTT), arXiv:2410.21035.
- cited: Guo & Ermon 2025, "Reviving any-subset autoregressive models with principled parallel sampling and speculative decoding", arXiv:2504.20456.
- cited: Ma et al. 2025, "dKV-Cache", arXiv:2505.15781 — post-hoc caching for bidirectional MDMs.
- cited: Havasi et al. 2025, Edit Flows — already in this KB as [[havasi2025edit]].
- author: Deschenaux, Gulcehre (EPFL).
