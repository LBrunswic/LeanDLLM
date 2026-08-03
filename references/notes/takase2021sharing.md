# takase2021sharing — Lessons on Parameter Sharing across Layers in Transformers

Sho Takase, Shun Kiyono
arXiv:2104.06022 · fetched 2026-08-03 · `pdf/2104.06022.pdf`

## Substantiates
- **whitepaper §5.2 — depth at fixed parameter count, in an encoder-decoder trained from scratch.**
  Its Table 1 is the single most SCMD-shaped table found in three passes over this literature: the
  rows are **61M** and **149M** encoder-decoders, i.e. `pilot-40M`'s and `main-150M`'s budgets,
  compared directly, with depth as the varied axis and parameters held fixed.
- **§5.2/§8.1 — parameter sharing as an alternative to buying depth with parameters.** Three
  assignment strategies (SEQUENCE, CYCLE, CYCLE (REV)) against Universal Transformer's
  share-everything and against genuinely deep unshared baselines.

## Verified quotes

> "We propose a novel parameter sharing method" — §1 (title of the contribution)

> "we prepare parameters for M layers to construct an" — §2

> "reported that higher decoder layers tends to obtain larger" — §2.3

> "Their report implies that higher layers require more degrees of freedom than
> lower layers for their expressiveness. In other words, lower layers probably have redundant
> parameters compared to higher layers. Thus, we propose the CYCLE (REV) strategy reusing parameters
> of lower layers in higher layers." — §2.3

> "Universal (deep) didn't improve the performance from Universal, and thus stacking many layers
> have small effect on BLEU scores when the model shares parameters of one layer with all layers."
> — §3.1.3

> "the proposed strategies (SEQUENCE, CYCLE, and CYCLE (REV)) were faster and achieved slightly
> better scores than Universal when we set M = 6 and N = 12." — §3.1.3

> "These results imply that the strategy in Universal Transformer, which shares parameters of one
> layer with all layers, damages computational time or the quality of output sequences." — §3.1.3

### Table 1 — WMT16 En-De, averaged over newstest2010–2016, three seeds

| method | M | N | #Params | speed | Avg. BLEU |
|---|---|---|---|---|---|
| Vanilla | 6 | 6 | 61M | ×2.02 | 26.48 |
| Universal | 1 | 6 | 63M | ×1.00 | 26.90 |
| Universal (small) | 1 | 6 | 24M | ×2.52 | 25.10 |
| SEQUENCE | 6 | 12 | 61M | ×1.31 | 27.13 |
| CYCLE | 6 | 18 | 61M | ×0.98 | 27.25 |
| **CYCLE (REV)** | **6** | **18** | **61M** | ×0.98 | **27.31** |
| Vanilla (big) | 6 | 6 | **210M** | ×0.81 | 26.81 |
| **Vanilla (deep)** | **18** | **18** | **149M** | ×0.96 | **26.94** |

**A 61M encoder-decoder that reuses six layers' parameters over eighteen layers scores 27.31 —
above a genuinely 18-deep 149M model (26.94) and above a 210M wide one (26.81)**, at comparable
throughput to both. Depth bought with *repetition* outperformed depth bought with *parameters*, at
exactly the two sizes SCMD is choosing between.

## Caveats
- **Autoregressive NMT, WMT16 En-De 4.5M pairs (plus En-Fr/De-En arms), Transformer base geometry,
  single pass, post-LN with Admin.** Not masked diffusion, not repeated data. But note that the
  same effect is now measured *inside* masked diffusion by `lee2026loopmdm` and
  `carballo2026recursivemdm`, which is what makes this table more than a curiosity here.
- **CYCLE (REV) at N = 18 runs at ×0.98 of Universal, i.e. slower than the 61M Vanilla's ×2.02.**
  Depth is free in parameters and not in wall clock — the same trade `tay2022scale` prices at
  1.8× for `Small 16L`. SCMD's binding constraint is the 21.5-hour pilot, so this must be re-costed
  on node1 before it is adopted.
- **Three seeds, one metric, and the margins are small.** 27.31 vs 26.94 is 0.37 BLEU; the
  significance claim in the caption is against *Universal*, not against Vanilla (deep).
- **The CYCLE (REV) rationale is a gradient-norm observation from other papers**, not a mechanism
  established here. What is established is that *which* layers reuse *which* parameters matters
  (SEQUENCE ≠ CYCLE ≠ CYCLE (REV) at the same M, N), which is the same "placement matters"
  conclusion `lee2026loopmdm` reaches for MDMs.

## What it settles for SCMD
**Depth and parameters are separable, and at 61M–149M the separated version wins.** This is the
strongest single answer in this pass to the question "should `main-150M` be deeper?" — because it
does not require SCMD to spend anything to find out. Reusing a 6-layer block twice in the encoder
costs zero parameters, adds encoder depth (the axis `wang2019deeptransformer` and `tay2022scale`
both endorse at 143–144M), and can be reverted with one flag.

Three P4 consequences:
1. **Universal-Transformer-style share-*everything* is the wrong version and is measured as such
   here** (26.90 at ×1.00, and deepening it does nothing). The working version keeps `M` distinct
   layers and repeats the block.
2. **`M = 6, N = 12` is the cheap rung**: ×1.31 speed and +0.65 BLEU over Vanilla. `N = 18` buys
   another 0.18 for 25% of the throughput.
3. **This is the parameter-side twin of `lee2026loopmdm`.** The same intervention, measured in an
   AR encoder-decoder at SCMD's exact sizes and in a masked-diffusion transformer at
   `d = 512`/8 heads, agreeing. That is as close to a transferable result as Tier G.1 has.
