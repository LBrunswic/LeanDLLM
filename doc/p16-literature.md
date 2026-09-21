# P17 literature: `<pad>` overweight, measured learning rate, optimiser choice

**2026-09-16, node1.** Written for the P17 campaign (`tests/fixtures/p17_prereg.json`, plan
`we-should-start-designing-iterative-kay.md`). The maintainer's brief:
- a pad-weight sweep first;
- a learning-rate schedule chosen from the known overfitting profile;
- Dream-style weighting and denoising;
- hyperparameters chosen from gradient-noise and curvature measurement rather than blind screens;
- Muon or a sharpness-aware method as candidates.

Three surveys were run on the same day. Keys marked *(lib)* were already in `references/`; the others
are added to the library as Tier K (`references/INDEX.md`), with notes, verbatim quotes and archived PDFs. Quotes reported
through a web summariser, not a PDF, are marked *(summary)* and must not be quoted without
re-checking the PDF.

## 0 · What the repo already measured, and what the literature has to beat

| Fact | Source |
|---|---|
| `<pad>` is 91.3% of scored decoder positions and **1.2% of loss mass**; tail CE is 0.003, learned by epoch 1 | `pad_share.py`, s17 pilot |
| Cutting pad share 95% → 75% (canvas 384 → 96) moves content CE by less than seed noise at 2 epochs | canvas ladder |
| Clipping is inactive after epoch 1 (pre-clip norm 0.22–0.47 vs `clip_norm` 1.0, clipped on <2% of steps) | `step_metric` |
| Full-output pointer top-1 at t = 1 is 0.053 on 3–8-premise **train** rows; slot-only argmax 0.31, gold-slot pick 0.88 | teacher-forced fit, s37-v2-control |

The consequence for the literature below: AdamW cancels a constant rescale of the loss, so a pad
weight can act only through (a) the gradient *direction* coordinate by coordinate, (b) gradient
noise, and (c) Adam's `eps`. Every mechanism is scored against those three channels.

## 1 · `<pad>` / `<eos>` in diffusion LMs

- **Padding with the terminator causes early termination.** `nie2025llada` *(lib)* App. B.4: heavy
  |EOS| padding in SFT makes pure diffusion sampling emit mostly |EOS|; their fix is sampling-side
  (EOS confidence set to 0). `kim2025rainbowpadding` *(lib)* §4:
  - one `<eos>` followed by a cycle of K distinct pad ids;
  - MATH 0.9 → 34.3 at length 1024 (Table 1);
  - pad loss converges within 5% of an epoch;
  - confidence suppression "often causes the model to overshoot the true response length".
- **VoidPadding** (2606.17999):
  - training target `[response] [EOS] [VOID]*`; `[VOID]` logit −∞ at sampling; stop at the leftmost `[EOS]`;
  - four-task mean: LLaDA 43.28 / Rainbow 46.75 / Void 50.34, and Dream 42.37 / 53.26 / 60.21 *(summary)*;
  - the EOS cut is worth +9.64 **only on the model trained with the separate `[VOID]` pad**; on the
    original LLaDA it is −0.13 and on RainbowPadding −0.01 (Table 5, checked against the PDF). So a
    sampler-side `<eos>` cut is not expected to help a checkpoint trained without `eos_terminator`,
    and the G variants are refused on one.
  - **SCMD's `G1_eos_cut` / `G2_eos_void` and `objective.eos_terminator` are this, with `EOS_ID = 6`
    already in the vocabulary.**
- **Never set pad loss to zero.**
  - DLLM-VSR (2605.28456): WER 17.8% at oracle length vs **275%** when the model chose the length
    with pad excluded from the loss; restoring pad loss gives 20.5% *(summary)*.
  - d1 (2504.12216) App. D.2: small batches need pad loss to terminate *(summary)*.
  - → `pad_weight = 0` is refused in code.
- **Dream / CART** (`ye2025dream` *(lib)* §4.2, Eq. 5): `w(t,x_t,n) = ½ Σ_i 1[x_t^i unmasked] Geo(p, |n−i|−1)`.
  - No isolated ablation; p is not reported.
  - The maintainer's reading, adopted: at high noise the far-right tail pads have no unmasked
    neighbour, so CART **down-weights the bloated tail implicitly**, while content near the clean
    conditioning keeps its weight.
  - In SCMD the conditioning reaches the decoder only through cross-attention, hence the
    `cart_prefix` virtual clean token at position −1.
- **Dream-Coder** (2509.01142) §4.1:
  - randomly truncates responses to a batch example's length ("reducing wasted computation on [PAD] tokens");
  - applies a decaying PAD logit penalty at inference against premature termination *(summary)*.
- **Length at sampling time, no retraining:** DAEDAL (2508.00819), ρ-EOS (2601.22527), SmartCrop
  (2603.06123), survival-guided length (2608.26374) *(summary)*. Held for Phase 3 if termination breaks.
- **Loss weighting within the ELBO family.** `ou2024radd`, `zheng2024rdm` *(lib)*: a per-t scalar
  hits the vocab and pointer logits equally, so only a **per-class** weight can change the
  pad-vs-pointer competition. `shi2025reweighted` *(lib, images)*: flat weight beats ELBO weight.
  `kim2026confidenceshortcut` *(lib)*: a confidence-weighted loss raised hard-tail error 38× — ruled out.

## 2 · Schedules under repetition, and "second-order" features after the dominant one

- **WSD and cooldowns:**
  - `hu2024minicpm` *(lib)*: a 10% decay suffices; 2.5% falls short.
  - `hagele2024cooldown` *(lib)*: a (1−sqrt) cooldown matches cosine; gains plateau around 20%;
    branches can start from any checkpoint.
  - River valley (2410.05192): a high LR progresses along the "river" while bouncing between hills;
    the decay removes the bouncing. Decay portion 8–12% is insensitive.
  - Cooldown dynamics (2508.01483): raising β2 during the cooldown helps. This is the
    literature-consistent reading of s37-tuned (β2 0.999 better early, overfits late) →
    `optim.cooldown_beta2`.
- **Decay to zero** (`bergsma2025d2z` *(lib)*) beats the 10× floor at small batch.
  `defazio2024linear` *(lib)*: cosine wins past ~30 epochs. Unsettled at 100 epochs.
- **Under repetition:**
  - `xue2023repeat` *(lib)*: dropout is the one regulariser that helps; wd + dropout went NaN.
  - `chen2026augmentation` *(lib, 150M, 100 epochs, WSD)*: decay gains are ≤0.017 *except* where
    objectives interfere (−0.086). Pad-vs-content could be such an interference, and that is the
    best argument that the maintainer's hypothesis could show up as a decay-phase effect.
- **Dominant class first, tail later:**
  - Chang et al. (2308.15419): frequent tokens are learned early.
  - `hernandez2022repeated` *(lib)*: repetition damages copying first, and the pointer head is a
    copying mechanism.
  - Kunstner et al. (2402.19449): GD is slow on infrequent classes; Adam's per-coordinate
    normalisation is what rescues them.
  - Nothing found measures a *schedule* × class-imbalance interaction. A schedule-only arm is
    therefore an extrapolation, which is why Phase 0 measures the channels first.

## 3 · Measuring instead of guessing

| Tool | Estimator | P17 use |
|---|---|---|
| Gradient noise scale, `mccandlish2018noisescale` *(lib)* App. A.1 | two-batch unbiased |G|², tr Σ; B_simple = tr Σ / \|G\|²; ε_opt = ε_max/(1 + B_noise/B) | batch / LR headroom (D2) |
| Surge (2405.14578) | Adam-optimal LR ∝ √(B/B_noise) for B ≪ B_noise | LR multiplier cap |
| Malladi et al. (2205.10287) | Adam batch scaling: η√κ, 1−β2 scaled by κ | the κ-batch Phase-2 arm |
| GSNR (2001.07384); Balles & Hennig (1705.07774) | mean²/var per coordinate; Adam's step factor √(GSNR/(1+GSNR)) | which parameter groups Adam shrinks (D3) → Muon admission |
| Gradient conflict, PCGrad (2001.06782) | negative cosine + curvature + norm gap | reading D1's class cosines |
| Adam edge of stability, Cohen et al. (2207.14484; GD 2103.00065) | λ1(P⁻¹H) ≈ 38/η at β1 = 0.9 | D4: is the step pinned at stability (→ decay is the lever) or not (→ LR headroom) |
| Kalra & Barkeshli (2406.09405) | warmup moves to well-conditioned regions; λ_P for Adam | reading early checkpoints |
| PyHessian (1912.07145) | power iteration / Hutchinson / SLQ | D4 implementation pattern |
| "Stepping on the Edge" (2407.06183) | greedy quadratic LR under-performs long-term | D5 is a ceiling, never a setting |
| Byrd & Lipton (1812.03372) | reweighting fades once classes separate; L2 restores some | the prior against the pad sweep |

## 4 · Optimisers

- **Muon:**
  - `liu2025muon` *(lib)*: `match_rms_adamw` (0.2·√max(A,B)) reuses AdamW's LR and wd; embeddings
    and head stay on AdamW.
  - Wang et al. (2509.26030): Muon learns tail classes better (synthetic extreme-tail group 0.976 vs
    0.264) — the pointer class's profile.
  - `marek2025smallbatch` *(lib)*: at small batch all optimisers land together.
  - `wen2025optimizers` *(lib)*: 1.4× at 0.1B shrinking with scale; SOAP beats Muon at high
    data-to-model ratio.
  - `torch.optim.Muon` ships in torch 2.10 (2-D only, `adjust_lr_fn="match_rms_adamw"`).
- **SAM:**
  - Foret et al. (2010.01412): ρ = 0.05 default, 2 backward passes. ASAM (2102.11600).
  - Bahri et al. (2110.08529): gains largest with limited data (T5 fine-tuning); ~25% overhead with
    an approximation.
  - "Sharp" was read as SAM. SharpMuon does not exist; Sophia (2305.14342) shows no gain under
    0.5B (`wen2025optimizers`).
- **Schedule-free** (2405.15682): matched or beaten by cooldowns at 210M (`hagele2024cooldown`). Not run.
- **No Muon or SAM study under data repetition was found.**

## 5 · What P17 takes from this, in one table

| Lever | Channel it can act through | Where it lives | Admitted by |
|---|---|---|---|
| `pad_weight` (never 0), `pad_norm` | gradient direction; `weighted` also step size (clip) | `scmd/model/objective.py` | always (the maintainer's direct test); width set by D1b |
| `eos_terminator` + `G1_eos_cut` / `G2_eos_void` | the target and the sampler (splice) | objective + `scmd/model/sample.py` | always |
| `t_weight = cart` (+ prefix) | per-position weight by context distance | objective | always; p from D1b |
| WSD + `cooldown_beta2` | decay phase; β2 half-life | `scmd/train/loop.py` | D4: S ≥ 0.7 · 38/η |
| `muon_hybrid` | per-matrix orthogonalised step (tail classes) | `scmd/train/optim.py` | D3 GSNR / pointer-share collapse |
| `sam_rho` | flatness | `Trainer.run_step` | D7 gap growth / D4 |
| κ-batch (Malladi) | noise | config | D2: B_simple ≥ 4 × 64 |
