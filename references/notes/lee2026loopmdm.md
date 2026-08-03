# lee2026loopmdm — Looped Diffusion Language Models (LoopMDM)

Sanghyun Lee, Chunsan Hong, Seungryong Kim, Jonghyun Lee, Jongho Park, Dongmin Park
arXiv:2605.26106 · fetched 2026-08-03 · `pdf/2605.26106.pdf`

## Substantiates
- **whitepaper §5.2 — the depth question, asked inside a masked diffusion model for the first
  time.** Every depth source the library held before this pass is autoregressive or single-mask
  MLM. `liu2024mobilellm`'s note already flagged the mechanism gap: depth is supposed to buy
  sequential computation, and an MDM's 32–64 denoising steps may already supply it. **This paper
  asks that exact question and answers it.**
- **§5.4/§8.1 — inference-time compute scaling** that is orthogonal to the step count.
- **C3 — iterative revision.** Its Sudoku experiment isolates within-step revision from
  across-step revision by *removing* adaptive unmasking.

## Verified quotes

> "the effective design of transformer architectures for MDMs remains underexplored" — Abstract

> "selectively looping the early-middle transformer layers significantly improves both training
> efficiency and model performance in MDMs" — Abstract

> "looping layers at training-time yields a depth-scaling effect without adding parameters, while
> varying the number of loops at inference-time enables flexible compute scaling" — Abstract

> "It even surpasses deeper non-looped MDMs trained with comparable per-step compute, indicating
> that selective looping is more effective than naive depth scaling." — Abstract

> "It is unclear whether looping should help in this setting since MDMs already perform iterative
> computation across denoising steps." — §1

> "Table 4(a) shows that loop position is highly consequential." — §4.3

> "placing the loop near the input or output layers consistently" — §4.3

> "A small number of looped layers already captures most of the gains, while larger values of nm
> consistently degrade performance under the same compute budget. In particular, looping more than
> six layers underperforms the baseline" — §4.3

> "LoopMDM improves over a same-size baseline by up to +8.5 points while matching its final accuracy
> with only 43% of the training FLOPs" — §4.2

> "it outperforms a 21-layer baseline with comparable per-step FLOPs, achieving gains of +2.7 at S =
> 8 and +3.4 points at S = 16. These results show that repeated application of a shared block is
> more effective than increasing depth for the reasoning task." — §4.2

> "As S increases, errors sharply decrease (24" — Figure 4 caption

> "suggesting that looping allows masked positions to revise globally inconsistent early predictions
> before token commitment." — Figure 4 caption

### The setup, which is SCMD's geometry almost exactly

> "we use a 125M MDM with Qwen2-style attention" — §4.2

`hidden size 512, 14 layers, 8 heads` — against SCMD's `pilot-40M` at `d_model = 512`, 8 heads, and
`main-150M`'s 14 total layers. Baselines at 14, 18 and **21 layers**, the 21-layer one sized to match
LoopMDM's per-step FLOPs. Pretraining corpora: OpenWebText, LM1B, FineWeb-Edu (170M model);
downstream: TinyGSM → GSM8K, three seeds.

## Caveats
- **Decoder-only masked diffusion, not an encoder-decoder**, and with rotary positions and adaptive
  layer normalisation — three architecture lines SCMD does not share. What transfers is the
  *objective* (masked diffusion) and the *scale*, which is more than any previously held depth
  source offered.
- **170M pretraining and 125M downstream, on 11.8M-problem TinyGSM and web corpora, single pass.**
  Not 31.6M tokens repeated 100×. The FLOP-efficiency headline (3.3×) is a training-compute claim,
  and SCMD is not training-compute-limited — it is *data*-limited with wall clock as the constraint.
  Looping raises per-step cost, so on SCMD's budget it spends the scarce resource.
- **"Loop the early-middle layers, few of them, moderately often" is a three-way tuned optimum**
  and all three knobs degrade the model when set wrong — loop position near input or output is
  worse than baseline, `n_m > 6` is worse than baseline, and `S_max` too large is worse. This is not
  a free flag.
- **The reasoning gains are on GSM8K and Sudoku**, i.e. structured combinatorial tasks. That is
  arguably *closer* to SCMD's C1 regime than web-text perplexity is, but it is not Lean.

## What it settles for SCMD
**Depth still pays inside a masked diffusion model, and the denoising steps do not substitute for
it.** That is the answer to the open question `liu2024mobilellm`'s note raised and the second pass
could not close, and it is measured at `d = 512`/8 heads — SCMD's own width — against 14-, 18- and
21-layer baselines.

The stronger and more surprising half: **repeated application of a shared block beat genuine extra
depth at matched per-step FLOPs** (+2.7 to +3.4 points over the 21-layer baseline). Together with
`takase2021sharing`'s AR encoder-decoder result at 61M/149M — a 6-layer block cycled to 18 layers
beating a genuinely-18-deep 149M model — two independent papers, one AR and one masked diffusion,
now say the same thing at SCMD's two parameter tiers.

**P4 should therefore treat "how many layers" and "how many distinct layers" as two knobs, not one**,
and the cheap first experiment is looping a small early-middle block of the *decoder* — the stack
that already runs 32–64 times per sample, and the one whose revision behaviour C3 depends on. The
Sudoku figure is the mechanistic argument: with adaptive unmasking disabled, more loops took errors
from 24 → 7 → 0, which is within-step revision, i.e. exactly what SCMD's repair claim needs and
what `yu2026revise`'s (held) *preservation bias* says an MDM does not do by default.
