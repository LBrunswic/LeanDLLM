# huang2020tfixup — Improving Transformer Optimization Through Better Initialization (T-Fixup)

Xiao Shi Huang, Felipe Pérez, Jimmy Ba, Maksims Volkovs
ICML 2020 · PMLR v119 · fetched 2026-08-03 · **no arXiv preprint — NO_PDF entry**

Source used for every quote below (open access, PMLR):
`https://proceedings.mlr.press/v119/huang20f/huang20f.pdf`
Reproduce with:
```
curl -sL -A "Mozilla/5.0" https://proceedings.mlr.press/v119/huang20f/huang20f.pdf -o /tmp/tfixup.pdf
pdftotext -q /tmp/tfixup.pdf - | grep -n '<phrase>'
```
Page/section references below are to that file; it is not archived under `references/pdf/` because
that directory is keyed by arXiv eprint and `test_refs_library.py`'s
`test_every_archived_pdf_is_claimed_by_a_bib_entry` would reject a non-eprint filename. See
**Merge notes** in `references/.staging/tierG1-architecture-pass3.md` for the one-line
`NO_PDF` frozenset edit this entry needs.

## Substantiates
- **whitepaper §5.2 — encoder-decoder initialisation.** The **third** published derivation of
  *separate* encoder and decoder initialisation constants, and it disagrees with both of the two the
  library already holds (`wang2022deepnet`, `wang2022magneto`). The second pass's finding (c) —
  "the two derivations contradict each other" — becomes three-way here.
- **§8.1 warmup.** The strongest claim in the literature that the 2,000-step warmup is removable,
  with a mechanism (Adam's second-moment variance interacting with backprop through LayerNorm) and
  an alternative that removes LayerNorm too.
- **§5.2/§8.1 small-data depth.** Its IWSLT'14 arm is a from-scratch encoder-decoder on ~160k
  sentence pairs — the closest published *data-constrained* encoder-decoder depth curve.

## Verified quotes

> "we first investigate and empirically validate the source of optimization problems in the
> encoder-decoder Transformer architecture; we then propose a new weight initialization scheme with
> theoretical justification, that enables training without warmup or layer normalization."
> — Abstract

> "allowing to train deep Transformer models with 200 layers in both encoder and decoder (over 1000
> attention/MLP blocks) without difficulty." — Abstract

> "Baseline uses warmup and layer normalization, removing warmup makes gradients vanish
> destabilizing Adam." — Figure 2 caption

> "Given that an N -layer Transformer has Le = 2N and Ld = 3N blocks in the encoder and decoder
> respectively" — §3.3

> "Apply Xavier initialization for all parameters excluding input embeddings." — §3.3

> "After initialisation, we remove layer normalization from all blocks and train without learning
> rate warmup." — §3.3

> "T-Fixup with 6 layers performs comparably to Pre-LN and DLCL baselines with 20 and 25 layers
> respectively." — §4.5

> "We also see that the Pre-LN version tends to hurt performance, particularly for the big model,
> with over half point drop in BLEU on the WMT'17 En-De dataset." — §4.4

> "After 50 layers we observe over-fitting which can be attributed to the small dataset size."
> — §4.5

> "with appropriate initialization, a much higher initial learning rate (5e-4 instead of 1e-7) can
> be used without destabilizing training." — §4.5

### The initialisation rule, and why it is a *third* answer

For an `N`-layer encoder-decoder T-Fixup scales:

| block | scale |
|---|---|
| decoder attention `v_d`, `w_d`; decoder MLP; **both input embeddings** | `(9N)^(−1/4)` |
| encoder attention `v_e`, `w_e`; encoder MLP | `0.67 · N^(−1/4)` |

At `N = 6` [d]: decoder `0.3689`, encoder `0.4281`. At `N = 20` [d]: decoder `0.2730`, encoder
`0.3168`. Compare the encoder constant the two derivations the library already holds prescribe, at
`N = 4` encoder / `M = 6` decoder layers:
`wang2022deepnet` prescribes an encoder scale of **0.550**, `wang2022magneto` prints **1.415**.
Three derivations, three answers, and T-Fixup's is the only one that also *removes LayerNorm*, so
its constants are not even measuring the same object.

### Table 1 — test BLEU, all baselines using warmup and LayerNorm, T-Fixup using neither

| | IWSLT'14 De-En (small) | IWSLT'14 En-De (small) | WMT'18 Fi-En (base) | WMT'17 En-De (base) | WMT'17 En-De (big) |
|---|---|---|---|---|---|
| Baseline | 34.2 | 28.6 | 25.25 | 27.3 | 29.3 |
| Pre-LN | – | – | – | 27.1 | 28.7 |
| R-Fixup | 34.5 | – | – | – | 29.3 |
| RAdam, no warmup | 34.8 | 28.5 | – | – | – |
| **T-Fixup** | **35.5** | **29.4** | **25.7** | **29.1** | **29.7** |

## Caveats
- **Autoregressive NMT only** (IWSLT'14, WMT'17, WMT'18), Transformer small/base/big, single pass.
  No masked or diffusion objective, no bidirectional decoder, and no model below ~40M except the
  deliberately shrunk `64-128-2` configuration used for the 200-layer stunt.
- **Its formula assumes the encoder and decoder have the *same* depth `N`.** SCMD's stacks are
  asymmetric (4+6 pilot, 6+8 main), and the derivation offers no rule for that case. `wang2022deepnet`
  and `wang2022magneto` at least parameterise on both depths — a point in their favour that has
  nothing to do with which constant is right.
- **It removes LayerNorm entirely**, which is a much larger change than an initialisation swap and
  interacts with everything in `notes/kim2025perilin.md`, `notes/shleifer2021normformer.md` and
  `notes/walsh2025olmo2.md`. Adopting T-Fixup's constants *while keeping* pre-norm LayerNorm is not
  what the paper validated.
- **`walsh2025olmo2` measured a depth-scaled initialisation family and abandoned it** for a flat
  `N(0, 0.02)`; `narang2021modifications` (held) found Fixup the worst row in its sweep. The
  second pass's recommendation — plain `N(0, 0.02)`, no depth term — is not overturned by this
  entry. It is *complicated* by it: T-Fixup is the only member of the family that is both
  encoder-decoder-specific and measured to beat its baselines on five datasets.
- **The 200-layer result overfits after 50 layers** on the small dataset. Read as a depth ceiling
  under data constraint, that is the most SCMD-relevant sentence in the paper and it is one
  sentence with no table behind it.

## What it settles for SCMD
1. **The encoder-decoder initialisation question is now three-way contradictory, and that is the
   finding.** No P4 decision should be made by picking one of `wang2022deepnet`,
   `wang2022magneto` or T-Fixup; they disagree by factors of 2–3 and only one of them was
   *chosen after measurement* against alternatives (`walsh2025olmo2`, which chose flat).
2. **Warmup is a speed knob, not a crash guard — third independent statement.**
   `xiong2020onlayernorm` (held) says pre-norm removes the *need*; `ma2021warmup` (held) says the
   rule is `2/(1−β₂)`, i.e. 40 steps at SCMD's `β₂ = 0.95`; T-Fixup removes warmup entirely and
   raises the *initial* LR from 1e-7 to 5e-4 without divergence. `[S9.thresholds]`'s
   `warmup = 2,000` has no source that requires it.
3. **The one number worth pinning is the small-data depth ceiling: ~50 layers before overfitting on
   160k sentence pairs.** SCMD is at 14 total layers on 31.6M tokens. Depth is not where SCMD's
   overfitting risk lives, which retires an objection to the depth recommendations in
   `takase2021sharing`, `wang2019deeptransformer` and `tay2022scale`.
