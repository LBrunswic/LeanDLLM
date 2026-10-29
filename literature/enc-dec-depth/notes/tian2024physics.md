# tian2024physics — Physics of Language Models: Part 2.1, Grade-School Math and the Hidden Reasoning Process

Tian Ye, Zicheng Xu, Yuanzhi Li, Zeyuan Allen-Zhu (metadata lists the first author as "Ye Tian")
arXiv preprint 2024 (v1, 29 Jul 2024) · arXiv:2407.20311 · `pdf/tian2024physics.pdf`

**Tier: T3** — The archived copy is an unreviewed arXiv v1. Any later venue version was not checked. The synthetic design is fully controlled (data generated on the fly, so there is no contamination) and the group has a track record. The depth-vs-width table, however, reports the **best of 2 seeds × 2 beam settings** with no variance, and the intro's headline configuration ("16-layer, 576-dim") does not match the paper's own model list.
**Relevance: 3** — Q3: depth vs width at matched size for multi-step math reasoning, at ~GPT2-small scale. The probing evidence ties depth to a *planning* computation over the input (which parameters are necessary), which is close to premise selection.
**Read:** full text (§1, §2, §4.1–4.2 skimmed, §6 in full, App. A/F). Figure 9's table had to be reconstructed from a scrambled text layer, so only the "avg" column is used numerically.

## Summary
The authors build iGSM, a synthetic generator of grade-school-math-style problems. Difficulty is controlled by op, the number of operations in the solution (the "reasoning length"). GPT-2-style decoder-only models with RoPE are pretrained from scratch on it. Models reach ~99% in distribution and generalize out of distribution to longer op than trained. Linear-ish "V-probing" shows the model computes, before generating, which parameters are necessary for the query (nece(A)), and even all-pair dependencies. For depth, they compare 4/8/12/16/20-layer models at two sizes (size-1 ≈ GPT2-small, size-2 ≈ 2×), trading width for depth. A 4-layer model underperforms even at 1920 dims; deeper narrow models do well. Layer-wise probing shows deeper layers resolve necessary parameters that sit farther from the query, so the needed depth grows with the dependency distance the model must resolve "mentally".

## Key points
- [V] Task and metric: iGSM synthetic grade-school math (arithmetic mod 23). Accuracy is full-solution correctness checked by a parser over intermediate steps, not just the answer, averaged over 4096 problems. Out-of-distribution means larger op than seen in training, e.g. evaluating op ≥ 28 when trained on op ≤ 21 (§2, App. F.1).
- [V] Configurations: GPT2-ℓ-h is ℓ layers with 64h dims. Size-1 is GPT2-4-21, 8-15, 12-12, 16-10, 20-9, all ≈ GPT2-small. Size-2 is GPT2-4-30, 8-21, 12-17, 16-15, 20-13, ≈2× size-1 (§6 fn. 20, App. F).
- [V] Headline: "a 16-layer, 576-dim transformer solves harder problems (in reasoning length) than a 4-layer, 1920-dim one, despite the latter being twice as large. This holds even when Chain-of-Thought (CoT) is used." (§1 Result 7+8)
- [P] Internal inconsistency: under the paper's own GPT2-ℓ-h scheme, 576 dims is GPT2-20-9 (20 layers). The 16-layer models are 640 dims (size-1) and 960 dims (size-2). §6 restates it correctly as "a 20-layer 576-dim" model. 1920 dims is GPT2-4-30 (size-2) (§1 vs §6 fn. 20).
- [V] Figure 9 "avg" column: 72.2, 68.6, 90.3, 91.3, 91.9, 92.1, 92.5, 95.0, 94.0, 94.7 (Fig. 9).
- [P] Read in row order (depth 4/8/12/16/20 × size 1/2, which is how the figure's row labels are listed), the column says:
  - 4 → 8 layers adds ~+18 to +23 points.
  - 8 → 20 layers adds only ~+3.5.
  - At depth 4 the 2× wider model is *not* better (68.6 vs 72.2).
  - So depth's benefit is steep up to ~8 layers and flattens after. The row-to-value mapping is inferred from the extraction order, so read this as [P].
- [V] Mechanism: probing nece(A) per layer, "Shallower layers excel at predicting nece(A) for parameters A closer to the query, whereas deeper layers are more accurate and can predict nece(A) for parameters further from the query." (§6, Fig. 10, 14)
- [V] The model "(mentally!) preprocesses the full set of necessary parameters before it starts any generation". In other words, the necessary-set planning is computed over the problem text before any output token (§1 Result 4).
- [V] The authors caution: this "does not imply that 'a t-step mental thinking requires a depth-t transformer'". One layer may implement more than one step, and they give no exact depth/steps correlation (§6).
- [V] If the backward-thinking process is written out as CoT in the data, "deep mental thinking is no longer required, reducing the language model's depth requirement" (§6).
- [V] Selection protocol: "we pretrain using two different random seeds, and evaluate with both beam=1/4; we then present the best accuracies in each entry with respect to the 2 seeds and 2 beam choices." (App. F.1)
- [V] Contrast with knowledge tasks: for knowledge storage and extraction "only model size matters (even for 2-layer transformers)" (§6, citing their Part 3.3).
- [P] Bearing on the target project: the depth-hungry computation is *dependency resolution over the presented set* (which givens the query needs), done at the end of the input, before generation. In a decoder-only model the reading stack and the generating stack are the same stack, so this paper cannot say whether that depth must sit in an encoder or a decoder. It does show that it is a planning/selection computation, not a token-emission one (§4.2, §6).

## Verified quotes
> "a 16-layer, 576-dim transformer solves harder problems (in reasoning length) than a 4-layer, 1920-dim one, despite the latter being twice as large. This holds even when Chain-of-Thought (CoT) is used."

> "we observe that a 4-layer transformer, even with 1920 hidden dimensions, underperforms on our math datasets. Conversely, deeper but smaller models, such as a 20-layer 576-dim, perform very well."

> "GPT2-ℓ-h represents an ℓ-layer, h-head, 64h-dimensional GPT2 model."

> "Size-1 models are GPT2-4-21, GPT2-815, GPT2-12-12, GPT2-16-10, GPT2-20-9, with similar parameter counts; size-2 models are GPT2-4-30, GPT2-8-21, GPT2-12-17, GPT2-16-15, GPT2-20-13, approximately twice the size of size-1 models."

> "avg 72.2 68.6 90.3 91.3 91.9 92.1 92.5 95.0 94.0 94.7"

> "Shallower layers excel at predicting nece(A) for parameters A closer to the query, whereas deeper layers are more accurate and can predict nece(A) for parameters further from the query."

> "A t-step mental reasoning, such as mentally computing nece(A) for parameters A that are a distance t from the query, may require deeper models for larger t, assuming all other hyperparameters remain constant."

> "the above claim does not imply that “a t-step mental thinking requires a depth-t transformer”."

> "if the “backward thinking process” is added as CoT to the data (see the end of Section 4.2), then deep mental thinking is no longer required, reducing the language model’s depth requirement."

> "we discover the model (mentally!) preprocesses the full set of necessary parameters before it starts any generation."

> "we pretrain using two different random seeds, and evaluate with both beam=1/4; we then present the best accuracies in each entry with respect to the 2 seeds and 2 beam choices."

> "We perform OOD evaluation such as on op ≥ 28 while providing only op ≤ 21 training samples."

> "Recent studies have demonstrated that for knowledge storage and extraction, only model size matters (even for 2-layer transformers)"

> "Our main accuracies are presented in Figure 3, where each entry is averaged over 4096 math problems of that type."

## Methods and evidence
- Data / setting: iGSM-med (op ≤ 15) and iGSM-hard (op ≤ 21), generated on the fly with unlimited data. GPT-2 with RoPE, decoder-only. 100k steps at batch 512 (med) or 200k steps at batch 256 (hard).
- Baselines: within-study depth/width grid at two parameter budgets. GPT-4/4o few-shot as a qualitative reference.
- Evaluation: 4096 problems per cell, full-solution parser. The depth table reports the max over 2 seeds × 2 beam settings, with no spread.
- Artifacts: project page and video. No code or data release is stated in the read sections.

## Limitations and caveats
- Synthetic and English-templated; arithmetic mod 23. The authors argue it connects to practice through similar GPT-4 errors.
- **Best-of-4 reporting** (2 seeds × 2 beams) with no variance makes small differences, such as 8 vs 20 layers (~3.5 points), uninterpretable. Only the 4 → 8 jump is large enough to be robust.
- The intro mislabels the headline model (16-layer vs 20-layer at 576 dims). The qualitative claim stands in §6, so this is not flagged as `claims_exceed_evidence`.
- Parameter counts are not given exactly ("roughly the same size as GPT2-small"). Size-1 is ~85M non-embedding by GPT-2-small analogy, which is my inference and not stated. That puts it at the upper end of the 40–100M band.
- Single-stack causal decoder only. No encoder-decoder, no bidirectional/diffusion denoiser.

## Contradictions and tensions
- [[petty2023impact]]: Petty's compositional-generalization benefit saturates at 2–6 layers at constant size. Here math-reasoning accuracy needs ≥8 layers, and its probing says the required depth grows with dependency distance. The tension is by task: bounded-nesting parsing vs multi-step dependency resolution.
- [[kohli2026loop]]: consistent. The learnable hop depth is bounded by layer count, and weight-tied recurrence extends it.
- [[yehudai2025compositional]]: consistent in direction (depth must scale with composition depth). Tian refuses the literal "t steps needs t layers" reading, and Yehudai's construction uses one layer per tree level.
- [[li2022competition]] / [[wang2023codet5]]: both put depth in the decoder for generation-heavy tasks. Tian's evidence locates the depth need in a planning computation *over the input*, which, if anything, argues that the stack reading the problem needs depth too.

## Open questions
- In an encoder–decoder split, does nece-style dependency planning happen in the encoder (reading the presented set) or in the decoder via cross-attention?
- How do the 4 → 8 → 20 results look with variance instead of best-of-4?
- Does a bidirectional denoiser's multi-step sampling act like the "CoT" that, per §6, reduces the depth requirement?

## Leads for next round
- cited: [4] Allen-Zhu & Li, Physics of LMs Part 3.3 (knowledge capacity; "only model size matters" for storage). A useful contrast for selection-vs-reasoning depth needs.
- cited: [21] Physics of LMs Part 2.2 (learning from mistakes on iGSM). [1] Part 1 (language structures / dynamic programming, CFG depth).
- cited: [5] theoretical deep-learning work on depth/width suggesting minimal impact. [14] Kaplan et al. 2020, whose shape result is that depth/width matters little for perplexity.
- term: "reasoning length (op)", "V-probing", "nece(A) planning", "mental (implicit) reasoning depth".
- check: whether a peer-reviewed version (e.g. ICLR 2025) exists, with a revised Figure 9 or variance.
