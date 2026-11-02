# wies2021which — Which Transformer Architecture Fits My Data? A Vocabulary Bottleneck in Self-Attention

Noam Wies, Yoav Levine, Daniel Jannai, Amnon Shashua (Hebrew University of Jerusalem)
ICML 2021 (PMLR 139; the text carries the ICML proceedings footer) · arXiv:2105.03928 (v2 read) · `pdf/wies2021which.pdf`

**Tier: T2** — peer-reviewed at ICML. It pairs a proof (separation-rank upper bound, with a lower bound under stated assumptions) with controlled experiments that measure their own variance: 7 architectures re-run 5 times each, test loss stable to ~10⁻³, and per-point standard deviations in App. C. The depth-for-tiny-vocabulary observation is independently consistent with [[xue2022byt5]]'s heavy-encoder ablation (T1), which cites this paper, but no one has re-derived the V < d transition. Against that: the theory analyses a simplified network (unnormalised attention, no FFN), the experiments are AR decoder-only at 128-token context with 2 heads per layer, and the abstract's "25%–50% redundancy in ALBERT and T5" is a projection by ratio from 30M–75M models, not a measurement on ALBERT or T5 (`claims_exceed_evidence`).
**Relevance: 3** — Q5 (depth/width vs a small vocabulary; rank bottlenecks) and Q3 (embedding rank as a geometry constraint). It answers plan row A1 directly.
**Read:** full text, including App. C (experimental details, Tables 1–5, Figs. 5–7). The App. A/B proofs were skimmed for their assumptions, not checked line by line.

## Summary
The paper asks why the best depth-to-width ratio seems to differ by modality: image and protein Transformers are much deeper and narrower than language models. Its answer is expressivity, not modality. The separation rank of a self-attention stack is bounded by an exponent in L · min(r, d_x), where r = rank of the input embedding matrix ≤ min(d_x, V). When r < d_x, the width parameters above r are wasted, and deepening beats widening at once, even in the L > log₃ d_x regime where depth would otherwise be inefficient. Experiments on English LM (decoder-only, 60 GB, 1M steps) back this up in three ways. (i) Factorising the input embedding to rank 16 at width 680 (~70M) costs as much as shrinking the network 25%. (ii) With BPE vocabularies of 257, 500 and 2000 and depths 24 vs 48 at 5M–110M, the deeper net starts winning when the shallow net's width passes about V. (iii) The same happens with V = 2000 when the embedding rank is capped at 500. With V = 2000 at full rank, or GPT-2's 50k, the vocabulary has negligible effect on where depth starts to pay. A separate result caps the internal attention dimension H·d_a at d_x.

## Key points
- [V] The embedding rank is r ≤ min{d_x, V} (§2.1). The separation-rank upper bound grows "exponentially with depth L times the minimum between the network width dx and the embedding rank r". It is tight for L > log₃ d_x (§4). **The condition that makes the vocabulary matter is r < d_x. Otherwise V drops out of the depth/width question.**
- [V] The lower bound further assumes H < r and N → ∞. The authors call L > log₃ d_x "practical depths ∼ 8 and above" for widths in the 1000s (§4, Thm. 2 discussion).
- [V] For L < log₃ d_x, Levine et al. (2020) prove a "depth-efficiency" result: deepening beats widening whatever the vocabulary. Wies et al. add that a low-rank embedding makes depth-efficiency "kick in immediately" even for L > log₃ d_x (§4).
- [V] Rank bottleneck at ~70M: width 680 with r/d_x = 16/680 performs like a non-bottlenecked network 25% smaller. The classification head is deliberately **untied and kept full rank**, so the softmax bottleneck is excluded (§5.1, App. C.1).
- [V] Vocabulary sweep: depths 24 vs 48, 5M–110M parameters, BPE vocabularies V = 257, 500, 2000. "The smaller the vocabulary, the sooner the deeper networks begin outperforming the shallow ones", and at the crossover "the width of the shallower network is around the vocabulary size" (§5.2.1, Fig. 1).
- [V] With V = 2000 but the embedding rank capped at 500, the crossover sits at shallow width 504. With V = 500 it comes earlier, at 408. The authors' conjecture: with a small vocabulary "not all tokens are equally utilized", so the *effective* rank is below V (§5.2.2, Fig. 3).
- [V] When V exceeds the width, V has "negligible effect on the 'depth-efficiency' point". GPT-2's 50,257 vocabulary puts the crossover very close to V = 2000's, at shallow width 704 in both. V = 2000 is never a bottleneck in their grid, because the largest width is 1064 (§5.2.1; App. C.2, Fig. 5, Table 3).
- [V] Figure 1(c), V = 2000, which is larger than the widths in the main-text range: "the advantage of the deeper networks disappears" (Fig. 1 caption).
- [V] Confound acknowledged: at fixed N, a smaller vocabulary means less text seen. The rank-capped V = 2000 arm is the control that isolates rank (§5.2.2).
- [V] Mid-architecture bottleneck: adding parameters to the attention dimension beyond H·d_a = d_x is "inferior to simply increasing the width". Measured at 30M–70M (§4.2.3, §5.3). They project T5-11B to be ∼45% redundant (§1).
- [V] Setting: decoder-only AR on English Wikipedia + BookCorpus + OpenWebText, 60G. AdamW, 1M steps × 512 sequences × 128 tokens. **2 heads per layer** in all but §5.3. Variance from 7 architectures × 5 reruns is stable to 10⁻³ (§5; App. C).
- [P] Their recipe matches GPT-2 perplexity at 117M/345M on an OpenWebText held-out set, as a sanity check that the models are trained competently (App. C, Table 1).
- [V] The authors also note (citing Levine et al. 2020) that "for a given parameter budget, a network can be too deep" (§6).
- [P] Positional-embedding rank matters far less than vocabulary rank: rank-16 positions are on par with full rank at L = 12, d = 512, V = 2000 (App. C.4, Fig. 7).

**Derived for the regime (this reader's arithmetic, not the paper's):**
- [P] **V ≈ 2k, d ≈ 512–768.** With a full-rank embedding, tied or untied, r = min(d, V) = d. So r = 512 or 768 and **there is no vocabulary bottleneck**: V/d = 3.9 at d = 512 and 2.6 at d = 768. This is the paper's own V = 2000 arm, which is bottleneck-free at every width up to 1064. The paper therefore predicts no vocabulary-driven tilt towards depth for this regime. The shape question falls back to Levine et al. (2020)'s vocabulary-independent rule, which is `[[references:levine2020depthwidth]]`.
- [P] **Effective-rank margin.** Apply the paper's measured under-use at small V (transition at 408 for V = 500, i.e. ≈0.82·V) to V = 2000. That gives an effective rank of ≈1,630, still 2.1× above d = 768. The bottleneck would bind only if fewer than ~26% (d = 512) or ~38% (d = 768) of a 2k vocabulary's directions were effectively used. This is an extrapolation from one V = 500 point.
- [P] **Depth threshold.** log₃ 512 ≈ 5.68 and log₃ 768 ≈ 6.05. SCMD's pilot encoder (4 layers, d = 512) and main encoder (6 layers, d = 768) sit at or below log₃ d. That is Levine's depth-efficiency regime, where deepening beats widening *independently of V*. This is an extrapolation, because the theory covers self-attention-only stacks and not encoder-decoder cross-attention.
- [P] **Factorising the embedding buys nothing at V = 2k.** A 2000 × 512 table is 1.02M parameters (≈2% of 50M) and 2000 × 768 is 1.54M. An ALBERT-style factorisation would save almost nothing, and §5.1 prices r < d at ~25% of model size.

## Verified quotes
> "We thus directly tie the input vocabulary size and rank to the optimal depth-to-width ratio, since a small vocabulary size or rank dictates an added advantage of depth over width."

> "Published in the proceedings of the 38 th International Conference on Machine Learning (ICML), PMLR 139, 2021."

> "For the vocabulary embedding method, r ≤ min{dx , V } is the rank of the vocabulary matrix"

> "we prove an upper bound on the separation rank of the analyzed Transformer architecture that grows exponentially with depth L times the minimum between the network width dx and the embedding rank r, and show it is tight for L > log3 dx"

> "For the complementary regime of L < log3 dx they prove a “depth-efficiency” result, by which deepening is favorable over widening."

> "Our results imply that when the embedding rank is lower than the network width, the width related parameters are underutilized and “depthefficiency” kicks in immediately, even within the more practical L > log3 dx regime."

> "for typical width dx of 1000s, the log implies that the bound holds for networks of practical depths ∼ 8 and above"

> "A network with ∼ 70 million parameters and an “embedding-rank to width” ratio of r/dx = 16/680, is comparable in performance to a non-bottlenecked network that is 25% smaller."

> "did not perform the above weight tying, and kept the classification weights matrix a fully ranked V × dx matrix, even when we decreased the rank of the input embedding matrix."

> "We compared networks of depths Lshallow = 24, Ldeep = 48, of sizes ranging between 5M and 110M, when three different BPE (Sennrich et al., 2016) vocabularies of sizes V = 257, 500, 2000 are used"

> "Figures 1(a)-(c) show a clear trend: the smaller the vocabulary, the sooner the deeper networks begin outperforming the shallow ones. Moreover, at the “depth-efficiency” point, for which the deeper network starts outperforming the shallow one, the width of the shallower network is around the vocabulary size."

> "rank of 500, at dshallow = 504, while in the V = 500"

> "setting of figure 1b the transition occurs earlier, around dshallow = 408"

> "not all tokens are equally utilized, whereas for a low rank vocabulary matrix with a larger vocabulary, a better utilization of the rank is achieved"

> "Similarly to the vocabulary varying experiments in figure 1, the deeper network surpassed the shallower one when the latter’s width reached its rank."

> "In addition, we show in the appendix that this does not occur when the vocabulary size exceeds the network width and does not constitute a bottleneck. In this case, the vocabulary size has negligible effect on the “depth-efficiency” point."

> "we show that the “depth-efficiency” point of GPT-2’s vocabulary (Radford et al., 2019) remains very close to that of our V = 2000 vocabulary, even though the GPT-2 vocabulary is ∼ 25X larger."

> "shallow width = 704"

> "bottleneck prediction since the largest network width in this experiment is 1064, and clearly the V = 2000 vocabulary does not constitutes a width bottleneck."

> "Figure (c) uses a vocabulary size that is larger than the network width, as commonly done for language models, and the advantage of the deeper networks disappears."

> "Notably, since the input sequence length N is fixed, using a smaller vocabulary implies that the model sees less text."

> "adding parameters to the internal attention representation beyond H · da = dx is inferior to simply increasing the width dx"

> "project T5-11B to be ∼ 45% redundant"

> "We trained networks of sizes ranging between 30M and 70M, while varying the bottleneck ratio"

> "Our training set was English Wikipedia, BookCorpus and OpenWebText, with a total size of 60G."

> "rerunning 7 of the trained architectures five times each, and found it to be very low – the reported test loss is stable up to 10−3"

> "for 1M steps and a batch size of 512 sequences of 128 tokens"

> "we kept the number of heads per layer constant at 2"

> "we prove and validate empirically that when the vocabulary size or rank is smaller than the network width, the contribution of depth to expressivity is boosted and the optimal depth-to-width ratio per Transformer architecture size increases."

> "for a given parameter budget, a network can be too deep."

> "even positional rank of 16 perform on par with full positional embedding"

## Methods and evidence
- Data / setting: English Wikipedia + BookCorpus + OpenWebText (60 GB). Decoder-only autoregressive LM, 128-token context, 1M steps × 512 sequences, i.e. 65.5B token positions [d]. That is roughly 1–3 passes, depending on how many tokens a vocabulary produces from 60 GB [d, not stated in the paper]. Vocabulary sweep at 5M–110M, depths 24/48, widths 104–1064. Rank sweep at depth 12, width 680 (~50–75M). Attention-dimension sweep at 30M–70M, depths 12/18/24.
- Baselines: full-rank networks of varying width (the rank sweep), and a V = 50,257 GPT-2 vocabulary (App. C.2).
- Evaluation: held-out test loss on 40K sequences. Variance comes from 5 reruns of 7 architectures, with std 5.1e-4 to 3.1e-3 (Tables 2, 4). Crossover points are read off curves, with no fitted uncertainty on the transition width.
- Artifacts: no code release stated.

## Limitations and caveats
- Conceded: the theory analyses unnormalised attention without FFN layers. The lower bound's N → ∞ assumption is unrealistic, and the authors conjecture N = Ω(r·L / log₃ r) suffices.
- Conceded: at fixed N, a smaller vocabulary means less text seen. The rank-capped V = 2000 arm is the control that addresses this.
- Not conceded: **2 heads per layer** throughout §5.2, and a 128-token context. The crossover widths may shift with the usual d/64 heads.
- Not conceded: the abstract's "size redundancies of 25%–50% in leading NLP models such as ALBERT and T5" are projections. ALBERT is matched by its r/d ratio to a 70M experiment, and T5-11B by its H·d_a/d_x ratio to 30M–70M experiments. Neither model is trained or ablated. The vocabulary/depth claim itself is measured, which is why the flag applies to the redundancy headline only.
- Scale validated: 5M–110M, AR decoder-only, English natural language, single-pass-ish (65.5B positions over 60 GB [d]). No encoder-decoder, no masked or denoising objective, no repetition at ~100 epochs, no code or formal language. **The parameter range covers SCMD's 47M/145M. The objective, the data and the architecture do not.**

## Contradictions and tensions
- [[xue2022byt5]]: **consistent**, and cites this paper ("models with tiny vocabularies benefit from additional depth"). ByT5's 259-way vocabulary at d_model ≥ 1472 is deep in the r < d regime, and its heavy-encoder gain (+2.9 to +5.2 vs ≤ +1.8 for mT5) is what Wies predicts. It is also the reason ByT5's lesson does **not** carry over to V = 2k at d ≤ 768: there r = d.
- [[alrfou2018character]]: consistent. A 256-way output, with 27 or 205 symbols used, at d = 512 is an extreme r < d case. That paper needed 64 layers plus auxiliary losses and found >10 layers hard to train without them.
- [[ding2019call]]: **tension**. Ding's best Transformer vocabularies are 0–1k merges at d = 512, i.e. V < d, the rank-bottlenecked regime, with 6 layers, on low-resource MT. Wies's expressivity bottleneck evidently is not what binds at small data. Ding's own table does show the character-level penalty is larger for the 2-layer than for the 6-layer Transformer (1.35 vs 0.51 BLEU mean [d]), which is Wies's direction.
- [[tang2024pangu]]: at 1B its vocabulary ablation co-varies V and depth, with V ≫ d. Wies predicts V has no depth effect there, so PanGu's depth finding should be read as vocabulary-independent (Levine-type).
- [[huang2025over]]: not a contradiction but a different mechanism. Huang's input-vocabulary gains occur at V ≫ d, where Wies says rank is no longer binding. Gains beyond d must therefore come from lookup capacity (more rows), not from rank.
- `[[references:levine2020depthwidth]]`: the parent paper, from the same group. It deliberately trained at V = 2000 so that embeddings stay a small fraction of parameters. Wies confirms that V = 2000 did not bias Levine's depth rule for widths ≤ 1064.
- **Plan row A1 ("A theory tying V to optimal depth/width would size a 2k-vocab model's shape (d vs L)"): answered, and the answer is negative for this regime.** The theory exists and ties V to shape only through r = min(d, V) < d. At V ≈ 2k and d ≤ ~1.6k it predicts no vocabulary effect, which the paper's own V = 2000 arm confirms (widths to 1064). So a 2k vocabulary does **not** size d vs L at 512–768. The shape must come from the vocabulary-independent rule (`[[references:levine2020depthwidth]]`). SYNTHESIS Q3.5 ("a small vocabulary wants depth") should be scoped to V < d.

## Open questions
- Does masked diffusion change the input-rank argument? At high mask ratios most decoder input rows are the single `[MASK]` embedding, and the conditioning arrives through cross-attention from a full-rank encoder stream. The theory does not cover either.
- What is the effective rank of a trained 2k Lean embedding? De Bruijn index tokens and a skewed tactic/constant distribution could lower utilisation. A singular-value spectrum of the trained table would settle it cheaply.
- Does the V < d transition survive d/64 heads and longer context?
- **For the regime:** a 50–100M, ~2k-vocabulary de Bruijn Lean action model at d ≈ 512–768 is **outside** Wies's bottleneck, since V > d and r = d. So the vocabulary gives no reason to go deeper or narrower. This is a direct reading of the paper's own V = 2000 arm, at comparable parameter counts (5M–110M) but on AR English. The depth/width choice should follow `[[references:levine2020depthwidth]]`'s vocabulary-independent rule. By Levine's log₃ d threshold, SCMD's 4- and 6-layer encoders are shallow enough that deepening pays anyway, but that part is an extrapolation of a self-attention-only theory to an encoder-decoder. The bottleneck would return only if the vocabulary fell below the width, around V ≲ 500–800, or if the embedding were factorised. Neither should be done.

## Leads for next round
- term: separation rank; embedding rank bottleneck; depth-efficiency / depth-inefficiency regimes; mid-architecture bottleneck (H·d_a > d_x); low-rank positional embedding.
- cited: Levine et al. 2020 "Limits to depth efficiencies of self-attention" (already `[[references:levine2020depthwidth]]`); Henighan et al. 2020 (per-modality optimal depth/width; images and math ≈10× deeper); Bhojanapalli et al. 2020 (low-rank bottleneck in multi-head attention; d_x < N); Levine et al. 2021 PMI-masking (cited for "unidirectional models are more stable to vocabulary variations than bidirectional models", which bears directly on masked objectives); Yang et al. 2018 (softmax bottleneck, see [[godey2024why]]).
- author: Yoav Levine, Noam Wies, Amnon Shashua (expressivity of self-attention).
