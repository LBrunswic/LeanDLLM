# wies2021which — Which transformer architecture fits my data? A vocabulary bottleneck in self-attention

Noam Wies, Yoav Levine, Daniel Jannai, Amnon Shashua (Hebrew University of Jerusalem)
ICML 2021 (PMLR 139) · arXiv:2105.03928 · `pdf/wies2021which.pdf`

**Tier: T2** — published at ICML 2021 (the archived text carries the PMLR proceedings line); a theorem with a stated proof plus targeted experiments, with variance measured (5 reruns of 7 architectures, test-loss std ≤ 3.1e-3). Not independently replicated in this KB. The analysis covers single-stack (decoder-only) models only, and the theory uses a simplified self-attention (no softmax, no FFN).
**Relevance: 3** — bears on the round-2 plan row 1 question: does a small vocabulary push depth into every stack that reads tokens, the encoder included? It also feeds Q1/Q3 through the depth-vs-width mechanism. **Answer for SCMD's geometry: the bottleneck is not predicted to bind** (see Key points, derivation).
**Read:** full text (§1–§6, Theorems 1–2, §4.2 implications, §5 experiments, Appendix C experimental details and Tables 1–4, C.4).

## Summary
The paper proves that the rank r of the input embedding matrix caps the contribution of width to a transformer's expressivity, measured as the separation rank of the function it computes. The log separation rank grows as L · min{r, d_x}. When the width d_x exceeds the embedding rank (r ≤ min{d_x, V}), extra width is wasted and depth is "exponentially favorable" over widening. The authors test this on decoder-only language models (Wikipedia + BookCorpus + OpenWebText, 1M steps). Depth-24 and depth-48 networks are compared at matched parameter count with BPE vocabularies of V = 257, 500 and 2000. The smaller the vocabulary, the earlier the deeper network wins, and the crossover happens roughly where the shallow network's width reaches V. At V = 2000, and with GPT-2's 50,257 vocabulary, the crossover point is the same up to widths of 1,064. In other words, V = 2000 is not a bottleneck there. A rank-restricted V = 2000 (r = 500) control separates the rank effect from the "less text per sequence" confound. The same framework flags ALBERT's factorised embedding (~25% redundancy) and T5-11B's H·d_a = 16·d_x attention (~45% redundancy).

## Key points
- [V] **The condition.** Depth is favoured over width when the width exceeds the input embedding rank. r is the rank of the vocabulary matrix, with r ≤ min{d_x, V}. A small vocabulary size or rank "dictates an added advantage of depth over width" (Abstract, §1, §2.1 eq. 3).
- [V] **The experimental form of the condition.** At the same embedding rank and parameter count, shallow and deep networks perform comparably when d_x^shallow ≤ r. The deeper network is better when d_x^shallow > r (§4.2.2).
- [V] **The experiments.** Depths L = 24 vs L = 48, sizes 5M–110M, BPE vocabularies V = 257, 500, 2000, plus GPT-2's 50,257 in the appendix. Decoder-only autoregressive LMs, 1M steps, batch 512 × 128 tokens, 2 heads per layer (§5.2.1, App. C, Table 3).
- [V] **Crossover tracks V.** "the smaller the vocabulary, the sooner the deeper networks begin outperforming the shallow ones". At the crossover, the shallow network's width "is around the vocabulary size" (§5.2.1).
- [V] **At V = 2000 there is no bottleneck up to width 1,064.** The GPT-2-vocabulary crossover matches the V = 2000 one, "since the largest network width in this experiment is 1064, and clearly the V = 2000 vocabulary does not constitutes a width bottleneck" (App. C.2, Fig. 5).
- [V] The effective rank can sit below V. At V = 500, depth starts winning at d_x^shallow ≈ 408, earlier than at the rank-500/V = 2000 control (≈ 504). The authors conjecture that "not all tokens are equally utilized" in a small vocabulary (§5.2.2). So the usable rank of a small vocabulary is somewhat below V.
- [V] **Rank control.** With V = 2000 but the embedding rank restricted to 500, "the deeper network surpassed the shallower one when the latter’s width reached its rank". This isolates rank from the confound that a smaller vocabulary means less text per sequence (§5.2.2, Fig. 3).
- [V] **Rank degradation.** A depth-12, width-680 model at r/d_x = 16/680 is matched by a full-rank model 25% smaller. ALBERT's 128/4096 setting means "a low rank network is surpassed by a full rank network with 75% of the parameters" (§4.2.1, §5.1).
- [V] **Variance is low.** Test loss is stable to 10^-3 over 5 reruns of 7 architectures; App. Tables 2 and 4 give std 5.1e-4 to 3.1e-3 (§5, App. C).
- [V] **Separate, vocabulary-independent depth regime (from Levine et al. 2020, as reported here).** For L < log₃ d_x, deepening is favourable over widening. Theorem 2's tight bound needs L > log₃ d_x, which "holds for networks of practical depths ∼ 8 and above" at widths in the 1000s (§4, after Theorem 2).
- [V] The other side: "for a given parameter budget, a network can be too deep" (§6, citing Levine et al. 2020).
- [P] **Scope: single stack.** The theory and every experiment are on encoder-only or decoder-only variants "for the sake of simplicity", and the experiments are decoder-only only. Nothing addresses the encoder/decoder *split*. Extending the argument to "every stack that reads token embeddings" is a reader's derivation, not a claim of the paper (§2, §5).
- [P] **Derivation for SCMD (mine, from the paper's stated condition only).**
  - The condition r ≤ min{d_x, V} with r < d_x requires V < d_x (or a deliberately low-rank embedding).
  - SCMD: V = 2,560 token rows, plus a 1,024-row index-token table and up to 128 pointer rows, at d_model = 512. Each of the 2,560 and 1,024 tables alone has V > 512, so a full-rank embedding with r = 512 = d_x is possible. The bottleneck is **not predicted to bind**.
  - The paper's own evidence goes further: V = 2000 showed no bottleneck at any width up to 1,064. The ~20% under-utilisation seen at V = 500 would still leave a 2,560-row table above 512.
  - Only a stack whose input came solely from the 128 pointer rows, or any table with fewer than 512 rows, would be rank-capped. No SCMD stack reads only that.
  - **Implication for encoder depth: the vocabulary-bottleneck argument gives no reason to deepen the encoder (or the decoder) at V = 2,560, d = 512.** It neither supports nor undercuts "starve the encoder".
- [P] **Derivation (mine).** log₃ 512 ≈ 5.68. Under Levine et al. 2020's vocabulary-independent result as Wies reports it, a d = 512 stack with fewer than ~6 layers sits in the depth-efficient regime regardless of vocabulary. This is an expressivity bound, not an optimisation or data-efficiency result.

## Verified quotes
> "We thus directly tie the input vocabulary size and rank to the optimal depth-to-width ratio, since a small vocabulary size or rank dictates an added advantage of depth over width."

> "Furthermore, we show that when the width exceeds the input embedding rank, deepening is exponentially favorable over widening."

> "For the vocabulary embedding method, r ≤ min{dx , V } is the rank of the vocabulary matrix"

> "the network’s capacity to model dependencies is harmed by a low rank embedding"

> "with the same embedding rank r and the same number of parameters, the two networks perform comparably when dshallow"

> "deeper network is better when dshallow > r."

> "rank of 500, at dshallow = 504, while in the V = 500"

> "setting of figure 1b the transition occurs earlier, around dshallow = 408."

> "We compared networks of depths Lshallow = 24, Ldeep = 48, of sizes ranging between 5M and 110M, when three different BPE (Sennrich et al., 2016) vocabularies of sizes V = 257, 500, 2000 are used"

> "the smaller the vocabulary, the sooner the deeper networks begin outperforming the shallow ones. Moreover, at the “depth-efficiency” point, for which the deeper network starts outperforming the shallow one, the width of the shallower network is around the vocabulary size."

> "This is directly in line with the vocabulary bottleneck prediction since the largest network width in this experiment is 1064, and clearly the V = 2000 vocabulary does not constitutes a width bottleneck."

> "itself is small, not all tokens are equally utilized, whereas for a low rank vocabulary matrix with a larger vocabulary, a better utilization of the rank is achieved."

> "the deeper network surpassed the shallower one when the latter’s width reached its rank."

> "a low rank network is surpassed by a full rank network with 75% of the parameters."

> "Since unidirectional models are more stable to vocabulary variations than bidirectional models (Levine et al., 2021), we trained decoder-only language models, by optimizing the autoregressive log-likelihood of the training examples for 1M steps."

> "For the sake of simplicity, we will analyze such variants."

> "we estimated the variance of the pretraining and evaluation procedure by rerunning 7 of the trained architectures five times each, and found it to be very low – the reported test loss is stable up to 10−3"

> "a batch size of 512 sequences of 128 tokens"

> "we kept the number of heads per layer constant at 2"

> "For the complementary regime of L < log3 dx they prove a “depth-efficiency” result, by which deepening is favorable over widening."

> "for typical width dx of 1000s, the log implies that the bound holds for networks of practical depths ∼ 8 and above"

> "for a given parameter budget, a network can be too deep."

## Methods and evidence
- Data / setting: English Wikipedia + BookCorpus + OpenWebText (60G), held-out 40K sequences. Decoder-only autoregressive LMs, 1M steps, context 128, AdamW, lr 1.6e-3 cosine.
- Baselines: matched-parameter shallow (L = 24) vs deep (L = 48) pairs. Full-rank baselines of reduced width against low-rank embeddings (depth 12, width 680). Own GPT-2 reproduction as a sanity check on the recipe (App. Table 1).
- Evaluation: test loss only. Variance measured with 5 reruns of 7 architectures. No downstream tasks.
- Artifacts: no code release is mentioned in the text.

## Limitations and caveats
- Single-stack (decoder-only) experiments only; no encoder-decoder, and no split between encoder and decoder depth.
- The theory analyses unnormalised attention with no FFN, i.e. expressivity (separation rank), not trainability or sample efficiency.
- The depths tested (24 vs 48) and sizes (5M–110M) bracket the 40–100M range, but every depth is far deeper than the 4–12-layer stacks relevant to SCMD. Nothing is measured at L ≤ 12 for the V-vs-d effect.
- The metric is LM loss, not task accuracy, reasoning, or anything selection-shaped.
- Abstract vs evidence: the abstract's "25%−50%" redundancy maps to ALBERT ~25% (§5.1) and T5-11B ~45% (§5.3), both derived from loss curves. The abstract is proportionate; no mismatch found.

## Contradictions and tensions
- [[xue2021byt5]] cites this paper for "tiny vocabularies benefit from additional depth" and turns it into an *encoder-specific* claim (the "soft lexicon"). Wies predicts extra depth for any stack reading a sub-d_x-rank embedding. ByT5's input is ~259 bytes at d_model 1472–1536, so V ≪ d and Wies's condition holds. But Wies cannot say *which* stack should get the depth.
  - The ByT5 decoder also reads the byte vocabulary, so by Wies alone it is rank-capped too.
  - ByT5's encoder-over-decoder preference therefore needs its other reason (2–9× more decoder passes per output), not Wies.
  - Consistent with Wies: mT5 (V ≫ d) gains much less from the 36/12 switch (+0.4/+1.8/+0.7 vs +2.9/+4.8/+5.2). That is a partial confirmation.
- Round-1 framing, "the low-V argument pushes depth into every stack" (round-2 plan row 1): **this does not apply at SCMD's V = 2,560, d = 512.** The paper's own V = 2000 result shows no bottleneck up to width 1,064. That neutralises the vocabulary argument for SCMD rather than weakening "starve the encoder".
- [[petty2023impact]] reports a perplexity optimum of 4–5 layers at d 512 for a 41M model. Levine et al. 2020, as reported here, puts the depth-efficient regime at L < log₃ 512 ≈ 5.7 (my arithmetic). Consistent: the optimum sits right at the regime boundary. This is a derivation, not a claim of either paper.

## Open questions
- Does the bottleneck apply to a decoder whose input is mostly [MASK] tokens plus cross-attention? There the information enters through cross-attention (rank ≤ d), not the token embedding.
- Does a pointer head over K slots behave like a small output vocabulary? The paper deliberately untied the output softmax and says nothing about the output side (the separate "softmax bottleneck", Yang et al. 2018).

## Leads for next round
- term: "separation rank", "depth-efficiency regime", "embedding rank bottleneck", "softmax bottleneck"
- cited: Levine et al. 2020, *Limits to depth efficiencies of self-attention* (NeurIPS 2020). It is the vocabulary-independent depth-to-width optimum per size and the source of the L vs log₃ d_x regimes.
- cited: Henighan et al. 2020, *Scaling laws for autoregressive generative modeling* (Fig. 4 depth-to-width per modality).
- cited: Yang et al. 2018, *Breaking the softmax bottleneck* (output-side rank).
- author: Yoav Levine / Amnon Shashua group (depth-efficiency theory).
