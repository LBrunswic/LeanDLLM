# sedykh2026not — Not All Denoising Steps Are Equal: Model Scheduling for Faster Masked Diffusion Language Models

Ivan Sedykh, Nikita Sorokin, Valentin Malykh (MWS AI, ITMO University)
arXiv preprint 2026 (v2, 11 Apr 2026) · doi:10.48550/arxiv.2604.02340 · arXiv:2604.02340 · `pdf/sedykh2026not.pdf` (read as `text/sedykh2026not.txt`)

**Tier: T3** — unreviewed preprint. The design is clean: one depth family (4/6/8/10/12 blocks at width 768) on the MDLM codebase, a pattern replicated on two datasets, hand-crafted plus exhaustive coarse search, and loss/KL analyses that agree. Weaknesses: one trained model per depth with no training-seed variance (CIs are over samples only), generative perplexity under GPT-2 as the only quality metric, unconditional/prefix LM only, and an inconsistent LM1B caption. The FLOPs headline overstates the wall-clock gain.
**Relevance: 2** — Q4 and Q3 adjacent. It is a masked-diffusion denoiser (encoder-only, no separate encoder) at ~SCMD scale, showing *where along the sampling trajectory* denoiser depth matters and what removing 8 of 12 blocks costs. It has no encoder/decoder split and no conditional seq2seq task.
**Read:** full text (§1–5, App. A–E).

## Summary
The paper trains a family of MDLM denoisers that differ only in depth (4, 6, 8, 10, 12 bidirectional transformer blocks, hidden 768) on OpenWebText (1M steps, ~262B masked tokens, seq 1024). A second family is trained on LM1B (seq 128). At sampling time a fraction of the 1,000 denoising steps of the 12-block "heavy" model is replaced by a "light" model. Replacing the middle of the trajectory hurts generative perplexity most. Replacing the ends (near fully masked, and near fully unmasked) hurts least, and a "sandwich" schedule (light at both ends) is best or near-best. A 4-block light model on 25% of steps (16.7% FLOP saving) costs 3.4% gen-PPL on OWT. Loss-difference and KL-difference curves between light and heavy models peak at t ≈ 0.4–0.6. Wall-clock savings are much smaller than FLOP savings because the vocabulary projection dominates runtime at this scale.

## Key points
- [V] Setting: unconditional and prefix-conditional text generation with MDLM (linear schedule α_t = 1−t, no remasking). Metric is generative perplexity under GPT-2, plus token entropy for diversity. Sampling uses 1,600 samples × 1,024 tokens at T = 1,000 steps (§3.1). It is **iterative (masked diffusion)**, with no AR comparison.
- [V] Models: encoder-only denoisers that "differ only in depth (4/6/8/10/12 blocks)" at fixed width "hidden size 768, MLP ratio 4". The 12-block model is the heavy baseline. Training is on OWT with ~262B masked tokens (§3.1). Parameter counts are not stated. [P] By construction this matches MDLM's small configuration.
- [V] Depth alone (all steps light, Table 5, OWT unconditional): 4-block 53.4 gen-PPL vs 12-block 42.9. The schedules for 25% light steps (4-block) are L250→H750 44.6, H250→L250→H500 48.0, H500→L250→H250 47.1, H750→L250 45.4, and sandwich L125→H750→L125 44.3 (App. D, Table 5).
- [V] Light-model depth sweep, sandwich at 25% light (Table 1): gen-PPL 44.31 (4b), 43.67 (6b), 43.45 (8b), 42.90 (10b), 42.85 (12b). The PPL drop is 3.41% / 1.94% / 1.40% / 0.12% / 0.00% for FLOP savings of 16.67% / 12.50% / 8.33% / 4.17% / 0%.
- [V] Light-step fraction sweep, 12b/4b sandwich (Table 2): gen-PPL rises smoothly from 42.9 (0%) through 43.1, 43.8, 44.7, 45.9, 47.2, 48.6, 50.1, 51.4, 52.5 (10–90%) to 53.4 (100%). Wall-clock speedup is only 3.0%–22.7% over that range, and 28.3% at 100% light (66.7% FLOPs saved).
- [V] Wall clock vs FLOPs: the output (vocabulary) layer takes ≈81.6% of the 4-block model's runtime and ≈59.9% of the 12-block model's. The authors say FLOP savings should be read "as an upper bound on wall-clock gains" (§3.4).
- [V] Step importance: light-vs-heavy loss difference and seed-baselined KL "peaks near the middle (t ≈ 0.4–0.6) and is substantially smaller at both ends", with t = 1 the fully masked start (§4.1, Figs. 4–5). The exhaustive 210-schedule search (10 segments, 4 light) agrees: middle segments have positive (harmful) influence, end segments negative (§3.3, §4.2, Fig. 6).
- [V] Prefix-conditional (256-token prefix): the sandwich scores 40.9 vs all-heavy 39.3, with the same ranking as unconditional. Entropy is 5.40–5.42 across schedules (§3.5, Table 3).
- [V] LM1B replication (Table 4, 4b/12b, 25% light): all-heavy 188.8, all-light 242.0, L32→H96 207.9, H32→L32→H64 215.5, H64→L32→H32 211.9, H96→L32 209.1, sandwich 210.5. [P] The middle is still worst, but **the sandwich is not best on LM1B** (first- or last-segment placement is marginally better, within CI). The 25% swap costs ~10% PPL there vs ~3.4% on OWT.
- [P] Implication for capacity: with 1,000 steps, a 3× shallower denoiser is nearly as good at the most-masked and least-masked steps. The full-depth model earns its keep in the middle of the trajectory, where about half the tokens are visible and the per-token prediction is most context-dependent (§4).

## Verified quotes
> "We train a family of Transformer-encoder denoisers ... that differ only in depth (4/6/8/10/12 blocks) while keeping width fixed (hidden size 768, MLP ratio 4, same vocabulary/tokenizer)."

> "This corresponds to approximately 262B masked tokens during training."

> "Unless stated otherwise, we generate 1600 independent samples of length 1024 using T = 1000 denoising steps"

> "early and late denoising steps are substantially more robust to such replacement than middle steps, enabling up to a 17% reduction in FLOPs with only modest degradation in generative perplexity"

> "from 3.4% perplexity degradation at 16.7% FLOPs savings to larger reductions at higher substitution rates"

> "4b 6b 8b 10b 12b 44.31 ± 0.76 43.67 ± 0.67 43.45 ± 0.73 42.90 ± 0.70 42.85 ± 0.71 3.41% 1.94% 1.40% 0.12% 0.00%"

> "43.1 43.8 44.7 45.9 47.2 48.6 50.1 51.4 52.5"

> "3.0% 5.8% 8.5% 11.3% 14.0% 17.0% 17.3% 22.2% 22.7%"

> "53.4 ± 0.62 44.6 ± 0.50 48.0 ± 0.54 47.1 ± 0.52 45.4 ± 0.50 44.3 ± 0.50 42.9 ± 0.47"

> "242.0 ± 4.69 207.9 ± 3.96 215.5 ± 4.66 211.9 ± 4.83 209.1 ± 4.48 210.5 ± 4.16 188.8 ± 4.35"

> "for the 4-block model, the output layer accounts for the majority of runtime (≈ 81.6%),"

> "Thus, FLOPs savings should be viewed as an upper bound on wall-clock gains"

> "disagreement peaks near the middle (t ≈ 0.4–0.6) and is substantially smaller at both ends."

> "Here t = 1 corresponds to the fully masked state (start of sampling)"

> "the sandwich schedule remains close to the all-heavy baseline (40.9 vs. 39.3)."

> "Entropy stays stable across all schedules (5.40–5.42)"

## Methods and evidence
- Data / setting: OpenWebText (GPT-2 tokenizer, seq 1024, 1M steps, batch 512) and LM1B (seq 128, same recipe). MDLM codebase and defaults. AdamW with lr 3e-4, warmup 2,500, β=(0.9, 0.999) (§3.1).
- Baselines: the all-heavy and all-light schedules. There is no comparison with other acceleration methods and no AR model.
- Evaluation: GPT-2 gen-PPL with 95% CIs over samples. The exhaustive search uses 160 samples per schedule with fixed seeds. KL is baselined against a second 12-block seed (§4.1). There is one training run per depth.
- Artifacts: none mentioned.

## Limitations and caveats
- Authors concede: gen-PPL can be unreliable, MDLM families at larger scale are not available, and the wall-clock gain is bounded by the non-depth components.
- **The abstract's "significantly accelerate" outruns Table 2.** The headline 17% is a FLOP figure. Measured wall-clock speedup is 3–9% in the 10–30% light-step range, where degradation is modest, and reaches 17% only at 60% light steps, where gen-PPL is 48.6 vs 42.9 (+13%). Hence `claims_exceed_evidence=true`.
- The "sandwich consistently best" framing does not hold on LM1B (Table 4). Only "middle is worst" replicates.
- Inconsistency: the LM1B Table 4 caption says "32/128 light steps" while the Figure 11 caption says "250/1000 light steps".
- Unconditional/prefix LM only. There is no encoder, no cross-attention and no short-output conditional task, so transfer to a few-step conditional decoder (Whisfusion-like or SCMD-like) is untested.
- Depth is varied only in the light model at a fixed heavy depth of 12 and fixed width. Nothing compares depth with width at matched parameters.

## Contradictions and tensions
- vs [[kwon2025whisfusion]]: here the most-masked steps tolerate a 3× shallower denoiser (T=1,000). In Whisfusion's N=3 regime the first fully-masked step dominates quality (high-mask specialization −1.8/−3.1 pp at N=1). The step budget probably explains the difference: with 1,000 steps each early step unmasks very few tokens, while with 3 steps the first commits a third of them. A schedule rule fitted at T=1,000 should not be assumed to hold at small N.

## Open questions
- Does the middle-of-trajectory sensitivity persist at small step counts (N ≤ 32) and under conditional generation with cross-attention?
- How much of the 4-block model's deficit at mid-t is depth vs total capacity? A width-matched shallow arm would separate them.
- Would a training-time capacity schedule (step-aware architecture, e.g. DDSM) beat inference-time model swapping?

## Leads for next round
- term: "model scheduling", "step-aware diffusion models", "timestep-dependent compute allocation", "T-Stitch", "OMS-DPM"
- cited: DDSM — Yang et al. 2024, "Denoising Diffusion Step-Aware Models" (step-dependent capacity)
- cited: T-Stitch (Pan et al., 2023/2024); OMS-DPM (Liu et al., 2023) — per-timestep model assignment in image diffusion
- cited: DyDiT++ (Zhao et al., 2025) — loss difference small vs large diffusion transformers across timesteps (reported monotonic, contrasting with this paper)
- cited: Ni et al. 2025; Rütte et al. 2025 — diffusion LMs as stronger learners in data-constrained settings
- author: Valentin Malykh (ITMO / MWS AI)
