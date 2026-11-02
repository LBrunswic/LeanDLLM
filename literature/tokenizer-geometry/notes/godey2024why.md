# godey2024why — Why Do Small Language Models Underperform? Studying LM Saturation via the Softmax Bottleneck

Nathan Godey, Éric de la Clergerie, Benoît Sagot (Inria Paris / Sorbonne Université)
arXiv:2404.07647 v1 (read; marked "Preprint. Under review.") · HAL hal-04546134 · `pdf/godey2024why.pdf`. A web search (2026-09-25) and [[godey2026lost]]'s bibliography indicate COLM 2024 publication (OpenReview forum `MoitXWlXcS`). That is [S] only: I did not read the camera-ready version.

**Tier: T3** — venue probably COLM 2024 [S], but the evidence has notable methodological weaknesses. The saturation–degeneration link is **correlational, within one model suite** (Pythia, all with the same ~50k vocabulary). The "<1000" threshold comes from rank-constrained heads trained on *frozen* pretrained backbones for 150M tokens, which tests head rank and not a small model's hidden size during training. The theory is loose, and the authors say so ("not particularly strong", App. A.2 remark). There is no variance and no seed repeats. The abstract's causal framing ("can be explained by") and its "<1000 hidden dimensions" line outrun this. Pythia-410M (d = 1024) also saturates by the paper's own Fig. 1a (`claims_exceed_evidence`). [[godey2026lost]], a follow-up by the first author, reframes the mechanism as an optimisation (gradient) bottleneck rather than an expressivity one.
**Relevance: 3** — Q5 (softmax/rank bottleneck at d ≤ 768 and whether a small V escapes it) and Q3 (head geometry at small scale). It answers plan row A2.
**Read:** full text, including App. A (proofs) and App. B (hyperparameters).

## Summary
Small Pythia models (14M–410M) show "saturation": in-domain loss and several downstream scores get worse late in a 300B-token single-pass run. The final checkpoints underperform a Chinchilla-style extrapolation from larger models by ~8%. The authors link this to representation degeneration. Last-layer anisotropy appears abruptly in the ≤160M models around the saturation point. Their LM heads' singular-value distributions flatten towards uniform and then collapse into a spiked spectrum. They then (i) train rank-constrained heads W = AB on frozen large-model representations and find performance falls once rank(W) < ~1000, (ii) estimate the rank of 5-gram contextual probability matrices at V = 30k/50k and find the approximation error only becomes negligible after 10–15k dimensions, and (iii) prove a loose bound: the loss gap of a rank-d head is O(√Σ_{i>d} σ_i²) of the ideal head's spectrum. They conclude that a hidden dimension below ~1000 limits small LMs through the softmax bottleneck, and they do not recommend widening at the expense of depth.

## Key points
- [V] Headline: saturation "can be explained by a mismatch between the hidden dimension of smaller models and the high rank of the target contextual probability distribution". Models "based on less than 1000 hidden dimensions" adopt degenerate representations late in pretraining (Abstract).
- [V] **The formal statement is d relative to the rank of the ideal head, and that rank is at most V.** The Eckart–Young step is stated for "the set of matrices in R^{V×∞} of rank d < V = rank(W*)", and Theorem 5.3's gap is controlled by the singular values σ_{d+1…V} "when d → V" (§5.2, Lemma 5.2, Thm. 5.3). The inherited definition (Yang et al. 2018) is "a hidden dimension inferior to the rank of the contextual probability matrix" (§2).
- [V] **The number 1000 is empirical, and it was measured only at V = 30k–50k.** The rank-constrained head experiment finds performance affected "when rank(W) < 1000" / "inferior to 1000, regardless of the model size" (§1, §5.1, Fig. 6). The W-error estimate uses tokenizers of 30k (Llama-2) and 50k (Pythia), and error "can be halved using 1000 or 2000 dimensions" but becomes negligible only "after 10,000-15,000 dimensions" (§5.1, Fig. 7). No smaller vocabulary is tested anywhere.
- [V] The authors call the theoretical relation "not particularly strong" (§5.2). Empirically, performance starts to drop only once W-error exceeds 0.6 on Pythia-1B (§5.2, Fig. 8).
- [V] Saturation scope: "models up to 410M parameters suffer from the saturation phenomenon" (§3, Fig. 1a). Last-layer anisotropy affects "only models containing 160M or fewer parameters" (§4.1). Pythia widths are 14M/d = 128, 70M/d = 512, 160M/d = 768 and 410M/d = 1024 (Fig. 1). **410M has d = 1024 > 1000 yet saturates. The abstract's "<1000" line does not match its own Fig. 1a.**
- [V] Final checkpoints underperform the extrapolated scaling law "by 8% in average" (§3). Pythia-160M best vs final: Lambada ppl 24.6 → 32.9, SciQ 79.6 → 73.4 (Table 1).
- [V] The head experiment freezes the backbone and trains heads "on roughly 150M tokens" (§5.1, App. B.1). **This tests the head's rank given good representations. It does not test what a small-d model learns in training.**
- [V] Authors' own remedies: they doubt that trading depth for width helps ("may not be promising") and point to "more expressive softmax alternatives" (§6).
- [V] Conceded limitation: "the relatively small amount of saturated language models we studied", and "this paper does not show that all small models should suffer from saturation" (Limitations).
- [P] Measurement instruments worth reusing: last-layer average cosine similarity (anisotropy), and "singular entropy", the KL divergence of the normalised singular-value distribution of the head from uniform, tracked across checkpoints (§4.1–4.2, Fig. 5).

**Derived for the regime (this reader's arithmetic, not the paper's):**
- [P] **Is it d alone, or d relative to V?** The headline says hidden dimension alone ("<1000"). The mathematics says d relative to rank(W*) ≤ V. A 2k vocabulary caps rank(W*) at 2000, so W-error(d) reaches exactly 0 at d = 2000. At d = 512 the head keeps at most 512 of ≤2000 directions (d/V = 0.26), and at d = 768 it keeps 768 (0.38). That is 8–16× more room than ms16k at d = 512 (0.031) or ms32k at d = 768 (0.023).
- [P] **Does V ≈ 2k with d ≈ 512 escape?** Not formally. It escapes only if d ≥ rank(W*), which needs d ≥ 2000 or a contextual distribution of rank ≤ 512. The paper measured the spectrum for natural language at 30–50k vocabularies only, so whether a Lean/de Bruijn distribution over 2k tokens has most of its mass in its top 512 singular values is **unmeasured**. The "1000" figure does not transfer: it is a property of 30–50k natural-language heads.
- [P] **SCMD's joint head changes the arithmetic.** Pointer logits over up to K = 64 BASE slots come from encoder states (a context partition), not from rows of W. `[[references:chang2023pointer]]` attributes pointer gains to breaking the softmax bottleneck. The effective output rank of `[vocab ; pointer]` can therefore exceed d, which is an extrapolation.
- [P] **Token budget.** Pythia saturates in a 300B-token single pass. SCMD sees ~21M tokens × ~100 epochs ≈ 2.1B token-exposures, about 140× fewer. Whether saturation, a late-training phenomenon here, appears under heavy repetition at small token counts is untested.

## Verified quotes
> "such saturation can be explained by a mismatch between the hidden dimension of smaller models and the high rank of the target contextual probability distribution"

> "find that models based on less than 1000 hidden dimensions tend to adopt degenerate latent representations in late pretraining, which leads to reduced evaluation performance"

> "a linear head W substantially affects performance when rank (W ) < 1000"

> "where the authors show that a model using a hidden dimension inferior to the rank of the contextual probability matrix cannot predict correctly in every context."

> "In Figure 6, we observe that perplexity starts to noticeably decrease when the rank of the language modeling head W is inferior to 1000, regardless of the model size."

> "using two tokenizers of varying vocabulary sizes (30k tokens for Llama-2 and 50k tokens for Pythia)"

> "while W-error can be halved using 1000 or 2000 dimensions, it only becomes negligible after 10,000-15,000 dimensions."

> "the set of matrices in RV ×∞ of rank d < V = rank (W ∗ )"

> "when d → V, the loss gap induced by a d-dimensional bottleneck on the linear LM head follows"

> "the relation obtained in Theorem 5.3 is not particularly strong"

> "We notice that the performance starts decreasing when the W-error outgrows 0.6."

> "In Figure 1a, we clearly see that models up to 410M parameters suffer from the saturation phenomenon"

> "only models containing 160M or fewer parameters seem affected by last-layer anisotropy"

> "70M params | d = 512"

> "160M params | d = 768"

> "410M params | d = 1024"

> "We observe that the final checkpoints underperform the extrapolation by 8% in average."

> "24.6 32.9"

> "79.6 73.4"

> "We freeze the language models and train the rank-constrained heads on their output representations on roughly 150M tokens"

> "One way to address the problem at hand could be to train shallow small language models, increasing hidden dimension at the expense of other hyperparameters, such as layer count or feed-forward dimension. However, we believe that such research directions may not be promising in this context."

> "Another possible way forward consists in implementing more expressive softmax alternatives"

> "The main limitation of this article is the relatively small amount of saturated language models we studied."

> "we argue that this paper does not show that all small models should suffer from saturation"

## Methods and evidence
- Data / setting: Pythia checkpoints (14M–410M saturating; larger models used for the scaling-law fit) evaluated on 50k Pile tokens and on LM-Eval-Harness tasks. Anisotropy is measured on GPT-2, OPT, Pythia and Gemma. Rank-constrained heads are trained on frozen Pythia models and Llama-7B for 150M Pile tokens, with an LR search per rank (App. B.1). 5-gram matrices come from IMDb, Wikitext and the Pile.
- Baselines: the scaling-law extrapolation (fixed B, β, E from Hoffmann et al.) for saturation; full-rank heads for the rank sweep.
- Evaluation: no seeds or variance anywhere. Correlations are visual (Figs. 3–5). The threshold "1000" is read off Fig. 6, and the exact Pythia sizes in Fig. 6 are not listed in the text.
- Artifacts: none stated in v1.

## Limitations and caveats
- Conceded: one model suite shows saturation; the theorem is loose; "ideal" representations are ill-defined.
- Not conceded: **every model studied has V ≥ 30k.** The claim is stated in terms of hidden dimension, but the evidence cannot separate "d < 1000" from "d ≪ V". A reader at V = 2k cannot apply the 1000 threshold.
- Not conceded: Pythia-410M, at d = 1024, is said to saturate (Fig. 1a) while the abstract locates the problem below 1000 dimensions.
- Not conceded: saturation is shown on Pythia's single 300B-token run with its own LR schedule. Other explanations (LR schedule, data order, logit-gradient dynamics; see [[godey2026lost]] and its citation of Mircea et al. 2024) are not ruled out.
- Scale validated: 14M–410M AR decoder-only models on the Pile, single epoch, V ≈ 50k, English. **No masked or denoising objective, no repetition, no small vocabulary, no code or formal language.**

## Contradictions and tensions
- [[godey2026lost]] (same first author, COLM 2026 per its header): **reframes this paper.** It argues the expressivity view is weak, since with D ≥ 2 a model can still get the top-1 token right regardless of V. It locates the harm in *optimisation*: a low-rank gradient bottleneck through the head. It describes this paper as showing degeneration "can coincide with" a performance drop. That is correlation, which supports the T3 grading here.
- [[wies2021which]]: the **input-side** analogue. Wies untied and kept the output head full rank precisely to exclude the softmax bottleneck. Wies's bottleneck needs V < d and does not bind at V = 2k, d ≤ 768. Godey's needs d < rank(W*) ≤ V and, formally, *does* bind at V = 2k, d = 512. The two bottlenecks point in opposite directions in V: a small V hurts the input side, a large V hurts the output side. V ≈ 2–4× d satisfies Wies and shrinks Godey's gap without closing it.
- [[huang2025over]]: consistent in direction. A larger *output* vocabulary hurt its 2.4M model (d = 128) and helped its 85M model (d = 768), which fits a head-rank limitation at small d.
- [[yu2021rare]]: a complementary degeneration mechanism, rare-token gradients pushing a tied embedding into a cone at d = 512 / V = 44k. Godey's last-layer anisotropy and Yu's embedding anisotropy may be two faces of the same small-d, large-V geometry.
- [[xue2022byt5]]: ByT5 runs a 259-way softmax at d_model ≥ 1472, trivially free of this bottleneck, and wins at small sizes. That is consistent with, though not evidence for, head-rank limits of large-V small models.
- `[[references:chang2023pointer]]`: pointer and context-partition heads help *because* they break the softmax bottleneck. That bears on SCMD's joint vocab+pointer head.
- **Plan row A2 ("If d<1000 saturates because of the head, then V=2k (V/d≈3–4) relieves or removes that bottleneck"): partly supported, with both premises weakened.** (i) The "d < 1000" link is correlational, from one suite at V ≈ 50k, and its mechanism is disputed by [[godey2026lost]]. (ii) Formally the gap depends on d relative to rank(W*) ≤ V. V = 2k therefore **relieves** the bottleneck (d/V 0.26–0.38 against 0.02–0.03 for 16k/32k) but **does not remove it** unless d ≥ V. The 1000 threshold is unmeasured at V = 2k.

## Open questions
- What is the singular spectrum of the ideal contextual distribution for Lean with de Bruijn indices at V ≈ 2k? How much of it lies beyond 512 or 768 dimensions? A 5-gram W-error curve like Fig. 7, computed on the rendered Lean corpus, needs no model training.
- Does saturation (late-training degradation with head-spectrum collapse) occur under ~100-epoch repetition at ~2B token-exposures, or only in long single-pass runs?
- Does a masked-diffusion objective, which predicts per-position marginals conditioned on a partially masked context, have a higher- or lower-rank target distribution than next-token AR?
- **For the regime:** at d ≈ 512–768 with V ≈ 2k, a tied or untied linear head keeps 26–38% of the at most 2000 possible output directions. That is far better than 16k/32k (2–3%), but not bottleneck-free. The paper's "<1000 hidden dimensions" threshold was measured only at V = 30–50k on English AR and **does not transfer**. The finding for this regime is an extrapolation: a 2k vocabulary relieves the softmax bottleneck but does not remove it unless d ≥ V. SCMD's pointer partition adds output rank beyond d. The paper's anisotropy and singular-entropy instruments could be pointed at SCMD's head checkpoints for free.

## Leads for next round
- term: softmax bottleneck; representation degeneration; anisotropy; spectral saturation / singular entropy; LM saturation; rank-constrained LM head; W-error (Eckart–Young on n-gram matrices).
- cited: Yang et al. 2018 (Breaking the softmax bottleneck; mixture of softmaxes); Chang & McCallum 2022 (softmax bottleneck and multi-mode distributions); Kanai et al. 2018 (sigsoftmax); Terashima et al. 2003 (SVD of n-gram matrices, the W-error method); Gao et al. 2019 (representation degeneration); Biderman et al. 2023 (Pythia); Meister et al. 2023 (token frequency in the LM head).
- cited in [[godey2026lost]]: Mircea et al. 2024 (logit-gradient tug-of-war explaining Pythia saturation — a competing mechanism); Finlayson et al. 2024 (token entanglement); Basri & Jacobs (the softmax bottleneck does not limit probabilities of top tokens).
- author: Nathan Godey, Benoît Sagot (Inria ALMAnaCH).
