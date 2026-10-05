# bian2025scaling — Scaling Laws Meet Model Architecture: Toward Inference-Efficient LLMs

Song Bian, Tao Yu, Shivaram Venkataraman, Youngsuk Park (UW-Madison, Amazon Web Services)
ICLR 2026 (per the header of arXiv v3, 13 May 2026; the KB metadata says preprint) · doi:10.48550/arxiv.2510.18245 · arXiv:2510.18245 · `pdf/bian2025scaling.pdf` (read as `text/bian2025scaling.txt`)

**Tier: T2** — published at ICLR 2026 (as stated on the paper). More than 200 trained models, held-out-scale validation of the fitted law (fit on 80M→predict 145M, …, →1B), and throughput measured across two serving stacks and two GPUs. Not replicated. The abstract's headline pairs numbers from two different models, and the accuracy figure is in points rather than relative percent (claims_exceed_evidence). **Depth is held fixed by design**, so the paper says nothing measured about depth vs width.
**Relevance: 1** — Q1/Q3 only by negative result and context. It is decoder-only AR at 80M–3B on general web text. Layer count is deliberately fixed per size, and the architectural axes studied are hidden size, MLP-to-attention ratio and GQA. There is no encoder-decoder split, no task-specific evaluation, and no depth-vs-width finding.
**Read:** full text (§1–8, App. D Table 4, App. F, App. J skimmed).

## Summary
The paper extends Chinchilla-style scaling laws with architectural information to find architectures that are both accurate and fast at inference. With the number of layers fixed for each non-embedding parameter budget, it varies hidden size (normalised as d_model/√N) and the MLP-to-attention parameter ratio. Training loss is U-shaped in both, and the optimum of d/√N is nearly scale-invariant across 80M–297M. A conditional law fitted on small models predicts the loss of larger variants (Spearman 0.75–0.89). At 1B and 3B (100B tokens), the loss-optimal "Panda" configurations beat LLaMA-3.2 configs by 2.1 and 0.6 points of average zero-shot accuracy. Pareto-searched "Surefire" configurations match LLaMA-3.2 loss with up to 42% higher vLLM throughput (47% under SGLang on H200). Larger hidden size, higher MLP ratio and more GQA all raise throughput at fixed parameter count.

## Key points
- [V] Depth is not studied: "we fix nlayer and focus on the effects of hidden size dmodel and the mlp-to-attention ratio" (§3.1). The authors justify this by noting that varying layer count at fixed parameters "substantially impacts both inference cost and accuracy", citing Tay et al. 2021 and Alabdulmohsin et al. 2023 (§3.1).
- [V] They cite Petty et al. (2023) that depth "strongly influences accuracy: cutting layers tends to impair the model's generalization after fine-tuning" (§1). This is a citation, not their measurement.
- [V] Scale and task: decoder-only LLaMA-3.2-style AR models with N_non-embed ∈ {80M, 145M, 297M, 1B, 3B}, trained on Dolma-v1.7 for 100·N tokens ("5× Chinchilla optimal"). Evaluation is training loss plus zero-shot accuracy on 9 commonsense/QA benchmarks (ARC, LAMBADA, HellaSwag, OBQA, PIQA, SciQ, WinoGrande, CoQA) (§4).
- [V] At 80M the variants are 12 layers at d_model 768 (App. D, Table 4). [P] Across the 200+ small models, layer counts in Table 4 run 12–28 and are fixed within each size.
- [V] Loss is U-shaped in d_model/√N, and "The resulting U-shaped curves ... exhibit nearly identical optima across different model sizes" (§3.3, Fig. 4). Too-large hidden size (fewer heads) degrades accuracy.
- [V] Loss is U-shaped in the MLP-to-attention ratio: "there exists an interior optimum in the allocation of attention parameters, and deviating from it in either direction degrades model performance" (§3.3, Fig. 5). The fitted optima are r ≈ 1.03 (1B) and 1.055 (3B), lower than LLaMA-3.2's 4.8/3.0 (§5.1, Table 1).
- [V] Inference: "larger hidden size (or fewer attention heads) and higher mlp-to-attention ratios improve inference throughput" at fixed N, as does GQA (§3.2, Fig. 3, App. F).
- [V] Table 1 (loss / avg acc): LLaMA-3.2-1B 2.803 / 54.9, Panda-1B 2.782 / 57.0, Surefire-1B 2.804 / 55.4. LLaMA-3.2-3B 2.625 / 61.9, Panda-3B 2.619 / 62.5, Surefire-3B 2.620 / 62.6. All three 1B models have 16 layers and all three 3B models have 28 (Table 1).
- [V] Surefire-1B/3B "deliver up to 42% higher inference throughput" (vLLM, A100), and up to 47% with SGLang on H200 (§5.1).
- [V] The law's coefficients drift with scale: fitting on 1B variants alone predicts 3B better than fitting on 80M–1B (§5.1, Fig. 8).
- [P] Bearing on SCMD: the only usable transfer is (i) at ~80M a 12-layer, 768-wide decoder is the reference shape, and (ii) the hidden-size optimum in d/√N is stable across 80M–297M for AR LM loss. Neither speaks to encoder/decoder allocation or to masked diffusion.

## Verified quotes
> "we fix nlayer and focus on the effects of hidden size dmodel and the mlp-to-attention ratio rmlp/attn on inference efficiency (§3.2) and accuracy (§3.3), noting that nlayer still varies across different Nnon-embed levels."

> "varying nlayer under a fixed Nnon-embed substantially impacts both inference cost and accuracy"

> "Second, the depth of the model strongly influences accuracy: cutting layers tends to impair the model's generalization after fine-tuning Petty et al. (2023)."

> "All models are trained on 100Nnon-emb tokens (5× Chinchilla optimal) to ensure convergence."

> "80M v1 v2 12 12 768 768"

> "The resulting U-shaped curves ... exhibit nearly identical optima across different model sizes."

> "there exists an interior optimum in the allocation of attention parameters, and deviating from it in either direction degrades model performance."

> "larger hidden size (or fewer attention heads) and higher mlp-to-attention ratios improve inference throughput"

> "2.803 2.782 2.804 54.9 57.0 55.4"

> "2.625 2.619 2.620 61.9 62.5 62.6"

> "Panda-1B outperforms the open-weight LLaMA-3.2-1B baseline configs by 2.1% on average across downstream tasks (Table 1)."

> "Panda-3B outperforms the open weight LLaMA-3.2-3B configuration by 0.6% on average across downstream tasks"

> "Surefire-1B and Surefire-3B outperform LLaMA-3.2-1B and LLaMA-3.2-3B on downstream tasks (Table 1 with details in Appendix L) and deliver up to 42% higher inference throughput"

> "achieving up to 47% higher throughput with SGLang on H200"

> "train more than 200 models spanning 80M to 3B parameters and 8B to 100B training tokens"

## Methods and evidence
- Data / setting: Dolma-v1.7 (15 sources, proportional sampling) and the LLaMA-3.2 tokenizer. GQA=4 for the scaling sweep, d_head 64 (≤1B) or 128 (≥3B) (§3.1, §4, App. D).
- Baselines: the LLaMA-3.2-1B/3B architectures retrained under the identical setup (not the released checkpoints).
- Evaluation: the fitted law is checked on held-out larger scales via MSE and Spearman. Accuracy is zero-shot lm-eval-harness on 9 tasks. Throughput is the mean of 5 runs in vLLM (4,096 in / 1,024 out tokens). No training-seed variance is reported for the accuracy deltas.
- Artifacts: none stated in the text read.

## Limitations and caveats
- Authors concede: no 7B, dense only (MoE efficiency measured but no law), pre-training only.
- **The abstract pairs two models' numbers.** "+2.1% accuracy" is Panda-1B (loss-optimal), and "42% throughput" is Surefire (Pareto-searched). Surefire-1B's accuracy gain is only +0.5 points (55.4 vs 54.9), and Panda's throughput is not reported as a headline. The "2.1%" is percentage *points* of average accuracy (57.0 vs 54.9), not relative percent. Hence `claims_exceed_evidence=true`.
- Single training run per configuration. A 0.6-point average-accuracy difference at 3B is within typical seed noise for these benchmarks; this is not assessed.
- Depth is held fixed, so the paper cannot inform depth-vs-width or encoder/decoder allocation. Its own §3.1 says depth matters for both cost and accuracy, and then sets it aside.
- Training loss is the selection objective. Downstream accuracy is general commonsense QA, not code, math or theorem proving.

## Contradictions and tensions
- None measured against other notes, since the paper does not vary depth. Its cited premise that depth strongly drives accuracy (Petty et al. 2023; Tay et al. 2021) points the same way as [[li2022competition]] and [[wang2023codet5]], which put depth in the generating stack, but this paper adds no evidence of its own.

## Open questions
- Does the d/√N optimum stay scale-stable when depth is also free? Its interaction with layer count is untested.
- Would the U-shaped MLP-to-attention optimum shift for a bidirectional masked-diffusion denoiser, where attention does more of the work, or for a cross-attention-heavy decoder?

## Leads for next round
- cited: Petty et al. 2023 — "The impact of depth on compositional generalization in transformer language models" (directly on depth vs width at fixed params; high-priority for Q3)
- cited: Tay et al. 2021 — "Scale efficiently: insights from pre-training and fine-tuning transformers" (depth vs width, encoder-decoder T5 shapes; directly Q1)
- cited: Alabdulmohsin et al. 2023 — "Getting ViT in shape: scaling laws for compute-optimal model design" (shape-optimal scaling)
- cited: Bian et al. 2025 (aspect-ratio-aware scaling law, the authors' prior work) — conditions on hidden size / number of layers
- cited: Sardana et al. 2023 — inference-aware Chinchilla ("Beyond Chinchilla-optimal")
- term: "aspect ratio scaling law", "shape-optimal", "inference-aware scaling law"
