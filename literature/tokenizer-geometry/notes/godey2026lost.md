# godey2026lost — Lost in Backpropagation: The LM Head is a Gradient Bottleneck

Nathan Godey, Yoav Artzi (Cornell University)
arXiv 2026 · arXiv:2603.10145 (v2, 10 Jul 2026, read) · `pdf/godey2026lost.pdf`. The v2 header reads "Published as a conference paper at COLM 2026"; a web search on 2026-09-25 did not confirm this against a COLM proceedings page, so it is treated as unreviewed.

**Tier: T3** — venue unconfirmed (COLM 2026 header only). The theory is concrete: propositions with proofs (rank of the logit update ≤ 2D, prediction error near full rank V−1, the same bound for any head g). Measurements span five public model families, plus a controlled 8-run pretraining sweep and a synthetic language. Against that: one seed per arm; "code, data and checkpoints will be released shortly" (no artifacts yet); and the headline pretraining experiment changes the head's **forward** rank as well as its backward rank, so it does not isolate the optimisation effect it is quoted for. A later preprint (Murugan 2026, arXiv 2608.16671, not in the KB, [S]) tests that confound directly.
**Relevance: 3** — Q5 ("softmax or rank bottlenecks" at small d with small V) and Q3 (head geometry: how V/d governs what the output layer passes back to the body). It is the only KB source that turns V/d into an optimisation argument, not just a parameter or FLOP count.
**Read:** full text (§1–5, App. A–H; proofs in App. B skimmed for statements, not re-derived)

## Summary
The softmax bottleneck is usually framed as expressivity: logits of rank ≤ D cannot match an arbitrary V-way distribution. The authors first show this is weak, since D ≥ 2 already suffices to hit any top-1 probability (Prop. A.4). They then argue the real cost is **optimisation**. The logit gradient diag(f)(P−Ñ) is structurally near full rank V−1, including within mini-batches near convergence, while any gradient step through a rank-D head can move the logits only in a rank ≤ 2D subspace. The residual is the tail of the singular values beyond 2D. Empirically, projecting real logit gradients onto the null space of Wᵀ removes 95–99% of their norm across GPT-2, Pythia, Llama 3, OLMo 2 and Qwen 3 (D/V ≈ 0.02–0.10), and updating hidden states is far less loss-efficient than updating logits directly. Two controlled experiments follow. (1) Eight 2B models (6 layers, d_model 4096, V=49,152, ~11B tokens), whose heads are factorised to rank D = 32…4096, where larger D converges faster (×16 between D=32 and 4096). (2) SpamLang, a trivially expressible synthetic language (one symbol repeated), on a 106M-non-embedding model with D=576 and V = 1,024 … 131,072, which becomes harder to learn as V grows until no learning rate converges.

## Key points
- [V] Expressivity is not the binding constraint for greedy prediction: with D ≥ 2 the model can assign the correct top-1 probability to arbitrary precision, "regardless of vocabulary size V" (§2.1, Prop. A.4).
- [V] The optimisation claim: the logit update induced by gradient descent has rank at most 2D. Near convergence the per-batch prediction error has rank close to V−1, so the residual is lower-bounded by the singular values of (P−Ñ) beyond index 2D (§2.2–2.3, Eq. 7, Prop. A.6–A.8).
- [P] Consequence [d from Prop. A.6]: the bound is **vacuous when 2D ≥ V−1**. For V≈2,048 that happens at d ≥ 1,024. At d=512–768 the residual covers only the tail singular values 1,025/1,537 … 2,047. At V=16,384 with d≈480 it covers everything past index 960.
- [V] Measured compression: projecting the logit gradient onto ker(Wᵀ) "destroys 95–99% of the gradient norm" across GPT-2, Pythia, Llama 3, OLMo 2 and Qwen 3. The cosine similarity of the surviving part is 0.1–0.2 in §2.4 and "between 0.1 and 0.3" in §3.3 (a small internal inconsistency). The families span D/V ≈ 0.02–0.10 (§2.4, §3.3, Fig. 4 axis).
- [P] Caveat not in the paper [d]: for a *random* D-dimensional subspace of R^V the expected surviving norm fraction is √(D/V), so the lost fraction is √(1−D/V) — 99.0% at D/V=0.02 and 94.9% at 0.10. The reported 95–99% therefore coincides with a random-projection baseline, which is consistent with the authors' statement that W "does not optimize for this compression". It also means the *norm* loss stays large at small V: √(1−0.25) ≈ 87% at D/V=0.25. What changes at small V is the rank argument, not this norm statistic.
- [V] The spectrum is not flat. 70% of the logit gradient is captured by <1,000 SVD components, but 99.9% needs up to 30,000 components at a 500k-token batch (Pythia-1B) (App. A.3.1, Fig. 7b).
- [V] 2B controlled run: 6 layers, d_model 4096, head factorised W = AB with D = 2^i, i ∈ [5, 12]; SmolLM2 tokenizer, V = 49,152; ~11B FineWeb-Edu tokens; no weight tying; ~760 B200-hours (§3.1, App. G.2, Table 4).
- [V] D=4096 reaches D=32's final loss within 700M tokens (×16). The final average downstream gap between D=2048 and D=4096 is +0.55 points (§3.1).
- [P] The 2B experiment changes the head's forward rank together with its backward rank, so the ×16 mixes the classical expressivity bottleneck with the gradient one. The paper says the backbone is "equally expressive", which is true of the body and not of the head. D=32 is also far below any real model (§3.1).
- [V] SpamLang: 106M non-embedding params, D=576, 30 layers, sequence length 64, batch 128, 5,000 steps (= 41M tokens, a single pass); V from 1,024 to 131,072, with each token seen ~300 times even at the largest V (§3.2, App. G.1, Table 3).
- [P] SpamLang outcome: small vocabularies train across most learning rates. As V grows, training becomes sensitive to high learning rates, and at the largest V no tested learning rate converges. Greedy samples are correct at V=16,384 and wrong from 32,768 up (§3.2, Fig. 3, Table 1). The per-V losses are only in a heat-map and are not recoverable from the text.
- [V] Tied vs untied embeddings on SpamLang: "no strong effect" (App. G.1, Fig. 13).
- [V] The update-efficiency loss depends on the hidden dimension, not on model size: Pythia 1B and 1.4B, which share a hidden size, give overlapping curves (§3.4, Fig. 6).
- [V] Three post-hoc mitigations (orthogonality regularisation of W, an alignment auxiliary loss, feedback alignment) "all" slowed convergence (§4).
- [P] Every alternative head g (mixture of softmaxes, non-linear heads) passes gradients through a Jacobian of rank ≤ D, so expressivity fixes do not address the optimisation bottleneck (§2.3, Eq. 10).

## Verified quotes
> "When the hidden dimension D ≥ 2, a neural LM as described above has sufficient expressivity to assign the correct top-1 next-token probability to arbitrary precision, regardless of vocabulary size V."

> "the logit update has rank at most 2D"

> "Near convergence, the prediction error within each mini-batch has rank close to V − 1, as in the full-batch setting."

> "destroys 95–99% of the gradient norm across GPT-2, Pythia, Llama 3, OLMo 2, and Qwen 3, with a cosine similarity between the surviving signal and the original of only 0.1–0.2"

> "0.02 0.04 0.06 D/V 0.08"

> "We observe that most values are comprised between 0.1 and 0.3 showing that the projection is in general mildly aligned with the original gradient."

> "Although 70% of the gradient can be expressed with less than 1,000 components, almost exact approximation (up to 99.9%) requires an increasing number of components as we add tokens in the batch, with up to 30,000 components for our maximal batch size (500,000 tokens)."

> "with a hidden dimension of dm = 4096 and 6 hidden layers, representing a total of 2B parameters (or 1.8B without the output embeddings)."

> "However, the language modeling head of each model mimics a hidden dimension D ≤ dm by adopting a low-rank structure"

> "As a result, the Transformer backbone is equally expressive across all compared models, but D provides control over the strength of the gradient bottleneck."

> "We train 8 such 2B parameter models on ∼11B tokens of Fineweb-Edu data (Penedo et al., 2024), with D = 2i for i ∈ [5, 12]."

> "we use the relatively compact SmolLM2 tokenizer (Allal et al., 2025) that counts V = 49,152 tokens."

> "The D = 4096 reaches the final loss level of the D = 32 variant within 700M tokens, displaying a ×16 speedup in convergence."

> "The final average score gap for D = 2048 and D = 4096 is +0.55"

> "We train a Transformer-based LM with 106M nonembedding parameters and D = 576 on 41M tokens of SpamLang for vocabulary sizes V ranging from 1,024 to 131,072."

> "Critically, even for the largest vocabulary size, each distinct token should occur roughly 300 times in expectation."

> "Convergence is increasingly difficult as the ... vocabulary size increases compared to our fixed ... hidden dimension."

> "16384 AAAAAAAAAAAAAAAAAAAA"

> "Num. Layers Head Dimension Num. Attention Heads Num. KV Heads Hidden size Intermediate size 30 64 9 3 576 1536"

> "Sequence Length 64 Batch Size 128 Total Training Steps 5000"

> "We report untied and tied embedding setups, and observe no strong effect from this hyperparameter choice."

> "This phenomenon is independent of model size, as the loss curves for the 1B and 1.4B Pythia models that share the same hidden dimension hyperparameter collapse into each other."

> "All approaches led to slower convergence."

> "Code, data and checkpoints will be released shortly."

> "Experiments were run on B200 GPUs, totaling ∼760 hours."

> "Published as a conference paper at COLM 2026"

## Methods and evidence
- Data / setting: (a) gradient analysis of pretrained GPT-2, Pythia (70M–6.9B), Llama 3/3.1 (8B, 70B), OLMo 2 (1B, 32B) and Qwen 3 on FineWeb/Pile samples; (b) 8 × 2B Llama-3-style decoders (6 layers, d=4096) with rank-D factorised heads, V=49,152, ~11B tokens, WSD schedule with three cooldowns; (c) SpamLang synthetic, 106M non-embedding, D=576, V=1,024–131,072, 41M tokens. All autoregressive, all natural-language or synthetic.
- Baselines: the D=4096 arm (full-rank head) in (b); smaller V in (c).
- Evaluation: validation loss and zero-shot downstream (ARC, HellaSwag, PIQA, SciQ, OpenBookQA, Lambada) after cooldown; the fraction of gradient norm projected to ker(Wᵀ); loss change per unit logit-update norm. One seed per arm, no variance reported; SpamLang has a learning-rate sweep and a tied/untied check.
- Artifacts: promised, not released at v2.

## Limitations and caveats
- Conceded: the theory establishes that compression is inevitable but not how severe it is; severity is argued empirically. The 2B arms differ slightly in parameter count (1.8B–2.0B).
- Not conceded: the factorised-head design reduces forward expressivity along with backward rank, so the 2B ×16 cannot be attributed to the gradient path alone. SpamLang is the paper's only clean separation, and it is a degenerate language.
- Not conceded: the 95–99% norm figure is close to what a random rank-D projection would give (√(1−D/V)) over the tested D/V range; no random-subspace baseline is plotted.
- Not conceded: the 2B backbone is 6 layers × 4096, an unusual shallow-wide shape. The paper itself cites Petty et al. (2024) on depth as a confound, which it avoids only by fixing the body.
- Scope: autoregressive next-token prediction only; the smallest measured D/V is ~0.02 and the largest ~0.10 for real models (SpamLang reaches D/V ≈ 0.56 at V=1,024). No masked/denoising objective, no code or formal language, no multi-epoch data (SpamLang is one pass).
- Scale validated: 106M non-embedding (synthetic) and 2B (natural language, ~11B tokens); pretrained-model analyses from 70M to 70B.

## Contradictions and tensions
- [[huang2025over]]: a larger *output* vocabulary hurts small models (2.4M) and helps at 85M. This paper supplies a candidate mechanism for the output side: the head's gradient compression grows with V/D, and small models have small D. The two are consistent in direction.
- [[yu2021rare]]: a second output-head mechanism. There, rare output rows in a tied softmax degenerate the embedding (42M, V=44k); here, every step's logit gradient is squeezed to rank 2D. Both penalise large V at small d through the head, by different routes, and neither paper tests the other's.
- [[chung2025exploiting]]: parameter-matched 49K loses to 24K at ~120M. A larger V at fixed d is exactly a lower D/V, so the result is consistent with this mechanism, but chung also shrinks d (768→648), which this paper would count as a second penalty.
- [[takase2024large]]: larger V is better up to 500k at 680M. That is in tension with a bottleneck that worsens with V/D. It is not a contradiction, because Takase's gains come from shorter sequences at fixed data, and this paper's SpamLang controls tokens per type.
- [[xue2022byt5]]: tiny vocabularies want depth. This paper is silent on depth, and its 2B body is deliberately shallow. The two do not interact, but a 2k-vocab model freed from the head bottleneck may still need depth for the ByT5 reason (longer sequences).
- [[porian2024resolving]]: counts the head as FLOPs. This paper adds that the head also throttles the signal reaching the body, so at small d the head costs more than its FLOPs.
- Same plan row A2: `godey2024why` (saturation of small LMs via the softmax bottleneck), which this paper extends from expressivity/representation degeneration to optimisation.
- [S, not in KB] Murugan 2026 (arXiv 2608.16671, "Does the LM Head Create a Harmful Gradient Bottleneck? A Causal Test") holds the forward head fixed and lowers only the backward rank. Per its abstract (web search, unread), a backward-only rank cut raises loss much less than an equally ranked factorised forward head. If that holds, it supports the confound above and weakens this paper's ×16 as evidence for the gradient mechanism. It is not used as a `contradicted_by` factor because it is not in the KB and was not read.
- **Plan row A2 ("If d<1000 saturates because of the head, then V=2k (V/d≈3–4) relieves or removes that bottleneck"): answered in direction, not in magnitude.** The theory says the rank bottleneck *vanishes* when 2D ≥ V−1 (for V≈2k, at d ≥ 1,024) and is confined to a short singular-value tail at d=512–768 [d]. SpamLang at comparable scale (106M non-embedding, D=576) shows learning is robust at the small-V end (from V=1,024) and fails at large V. So V=2k *relieves* the head bottleneck, and *removes* it only if d ≥ V/2. None of this is measured on natural or formal language at V/d≈3. The 2B evidence sits at V/d ≥ 12 and confounds forward rank.
- (round 3, lead reader) [[murugan2026does]] runs the causal control this paper lacks: backward-only rank cuts hurt far less than the factorised forward head (+0.0586 vs +0.1795 at half rank, 2.26M BPE-8192, 5 paired seeds), the orthogonal component is used by the head's own update, and SpamLang's failure is confounded by independent draws per symbol. The geometry stands; the harmful-bottleneck causation is unproven.

## Open questions
- What does the loss-vs-D curve look like when V/d is 2–4 on real text? Every natural-language arm here has V/d ≥ 12.
- Does a bidirectional masked-denoising head, which predicts many masked positions per sequence, face a lower-rank per-batch error matrix than next-token prediction? The Prop. A.7 density argument is phrased for AR contexts.
- Is a random-subspace baseline (√(1−D/V)) the right null for the 95–99% figure? If W were no better than random, the finding is "the head does not learn to preserve gradient"; if worse, it is stronger.
- For the regime: at V≈2k with d=512–768 the paper's own bound says the logit-update rank limit (2D = 1,024–1,536) is within a factor ~2 of the error rank (≤2,047), and disappears at d ≥ 1,024. SCMD's current ms16k at d≈480 sits inside the band the paper measures as destructive (D/V≈0.03). So shrinking V to ~2k is one of the few levers that moves D/V by ~8×, and the pointer head's K slot logits fall under the same argument. This is an **extrapolation** from theory plus one synthetic experiment at comparable non-embedding scale (106M, D=576). It is not a finding on Lean, masked diffusion or 100-epoch data, and the norm-based "95–99%" statistic would still read ~79–87% lost at D/V=0.25–0.375 even if the optimisation cost had largely gone. Measure it with this paper's own Fig. 6 probe (loss change per unit logit-update norm, hidden-state vs logit direction) on an ms16k and a 2k checkpoint.

## Leads for next round
<!-- Concrete handles for round N+1: terms of art you had not searched, named methods, datasets,
     benchmarks, authors/groups, specific cited works (with the reference number from the paper). -->
- term: gradient bottleneck; logit-gradient rank; spectral saturation of the LM head; low-rank factorised head; backward-only rank intervention.
- cited: Basri & Jacobs (ICLR 2026), "The softmax bottleneck does not limit the probabilities of the most likely tokens"; Grivas et al. (ACL 2022), unargmaxable classes; Chang & McCallum (ACL 2022); Mircea et al. (2024), "Gradient dissent in language model training and saturation"; Finlayson et al. (ICLR 2024); Yang et al. (ICLR 2018), MoS; Petty et al. (NAACL 2024), depth and compositional generalisation (depth/width lead for plan row A1).
- follow-up (web search, unread): Murugan 2026, arXiv 2608.16671 (causal test, backward-only rank reduction, paired seeds on byte-level and BPE-8192 WikiText-2); arXiv 2608.22253, "Toward a First-Principles Update Geometry for the Language-Model Head".
- author: Nathan Godey (also `godey2024why`), Yoav Artzi.
