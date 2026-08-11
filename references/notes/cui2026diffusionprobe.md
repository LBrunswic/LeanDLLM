# cui2026diffusionprobe — Diffusion Probe: Generated Image Result Prediction Using CNN Probes

Benlei Cui*, Bukun Huang*, Zhizeng Ye, Xuemei Dong, Tuo Chen, Hui Xue, Dingkang Yang,
Longtao Huang, Jingqun Tang, Haiwen Hong
Alibaba Group / Zhejiang Gongshang University / Southeast University / Fudan / ByteDance
arXiv preprint 2602.23783 (Feb 2026, v4 Mar 2026) · fetched 2026-08-11 · `pdf/2602.23783.pdf`

*(Added 2026-08-11 with the executive decision that opened P12 — one of the maintainer's four
citations. **This is a computer-vision paper** — text-to-image diffusion, cs.CV — and it is held
as a cross-domain precedent, flagged as such: nothing in it is a language-model or
theorem-proving result. What it precedents is the *shape* of the maintainer's baseline policy: a
lightweight CNN probe reading the diffusion process's internal state early, predicting outcome
quality, and steering sampling away from low-potential trajectories before they are paid for.)*

## Substantiates

- **The probe shape of P12's baseline policy, cross-domain.** A lightweight predictor over
  statistical properties of intermediate diffusion state (here: early cross-attention maps)
  forecasts final-result quality well before synthesis completes — the same bet as a shallow CNN
  on logits with max-pooling reading a partially-denoised proof.
- **Early-signal-guided sampling as a budget saver**: the probe's use cases (seed selection,
  prompt optimisation, accelerated RL training) all spend the early signal to avoid completing
  bad trajectories — directly relevant to a Lean reward that costs a verification per completed
  candidate (P12 caveat 2).

## Verified quotes

> "we first reveal a strong correlation between the attention distribution in the early
> diffusion process and the final image quality." — Abstract

> "We propose a lightweight predictor, trained to establish a direct mapping from statistical
> properties of these nascent crossattention distributions—extracted from the initial denoising
> steps—to the final image's comprehensive quality." — Abstract

> "the probe's early signal enables more targeted sampling strategies, preempting costly
> computations on low-potential paths." — Abstract

## Caveats

- **Wrong domain for any number.** Continuous image diffusion with hundreds of denoising steps
  and perceptual quality metrics (PCC/AUC-ROC targets) — not masked discrete diffusion, not
  32-step schedules, not a binary verifier. Held for the mechanism only; no figure from this
  paper may ground an SCMD claim.
- The probe *predicts* quality; it does not act. P12's policy acts (demask/remask); the bridge
  between "predict early" and "act on the prediction" is SCMD's own design work.

Quotes re-derive with: `pdftotext -q references/pdf/2602.23783.pdf - | grep -n '<phrase>'`.
