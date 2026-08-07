# xie2025mhc — mHC: Manifold-Constrained Hyper-Connections

Zhenda Xie, Yixuan Wei, Huanqi Cao, Chenggang Zhao, Chengqi Deng, Jiashi Li, Damai Dai, Huazuo Gao,
Jiang Chang, Kuai Yu, Liang Zhao, Shangyan Zhou, Zhean Xu, Zhengyan Zhang, Wangding Zeng,
Shengding Hu, Yuqing Wang, Jingyang Yuan, Lean Wang, Wenfeng Liang (DeepSeek-AI)
arXiv:2512.24880 · v1 2025-12-31, v2 2026-01-05 · fetched 2026-08-07 · `pdf/2512.24880.pdf`

> **Citation-form note.** `deepseekai2026v4` cites this as *"(Xie et al., 2026)"*, after the January
> 2026 revision. The key here follows this library's convention of the arXiv submission year for a
> preprint (`lee2026loopmdm` = 2605, `carballo2026recursivemdm` = 2606), so it is `xie2025mhc` for
> a 2512 eprint. Both forms name the same paper; the difference will otherwise look like two.

## Substantiates

- **whitepaper §5.2 — the residual topology, corrected.** This is the paper that says what
  `zhu2025hyperconnections` got wrong and what it costs to run: HC breaks the identity-mapping
  property, which shows up as training instability at scale, and its `n`-wide residual stream is an
  **I/O** problem rather than a FLOP problem.
- **§5.4 and R8** — the only measured throughput figure for this family (`6.7%` at `n = 4`, after
  DeepSeek's own kernel work), and a stability argument for why the constraint is worth its cost.
- **§2.3 / C2 — the macro-design axis.** Its related-work section is the cleanest published
  statement of *why* this line is "MoE-like": see below.

## The claim, and the correction it makes

> "While yielding substantial performance gains, this diversification fundamentally compromises the
> identity mapping property intrinsic to the residual connection, which causes severe training
> instability and restricted scalability, and additionally incurs notable memory access overhead."
> — Abstract

mHC constrains each mixing matrix to the **Birkhoff polytope** — the manifold of doubly stochastic
matrices — enforced approximately by Sinkhorn normalisation. Because a product of doubly stochastic
matrices is doubly stochastic, the composition across arbitrary depth conserves the property, so the
identity path is restored end to end rather than layer by layer.

> "Despite their potential, these approaches compromise the inherent identity mapping property of
> the residual connection, thereby introducing instability and hindering scalability. Furthermore,
> they incur significant memory access overhead due to expanded feature widths." — §2.2

## The cost, which is the part that matters on one GPU

> "The analysis reveals that HC increases the memory access cost by a factor approximately
> proportional to n." — §3.2

The section is worth reading in full before anyone prices this for SCMD, because it names **three
separate costs** and only the first is obvious:

1. **Memory traffic**, ~`n×` per residual layer, which "significantly degrades training throughput
   without the mitigation of fused kernels".
2. **Activation memory** — the pre/post/res mappings carry learnable parameters, so their
   intermediate activations are retained for backward, "often necessitating gradient checkpointing
   to maintain feasible memory usage".
3. **Pipeline-parallel communication**, `n`-fold, which is irrelevant to SCMD (one card, no PP) and
   is the reason the paper's own headline overhead number is not portable.

> "In-house large-scale training indicates that mHC supports training at scale and introduces only
> a 6.7% additional time overhead when expansion rate n = 4." — §1

**Read the 6.7% as a floor, not a quote.** It is measured after TileLang mixed-precision fused
kernels, selective recomputation, and DualPipe communication overlap — an infrastructure programme,
not a flag. A naive PyTorch implementation on one 4090 has none of that and pays cost (1) and (2)
undamped. For SCMD the relevant arithmetic is that `pilot-40M` measures **10.485 GB** peak of a
**25.281 GB** card at micro-16, so cost (2) has measured headroom; the adopted stack's 225.533 ms
step is what cost (1) would be charged against.

## Why this is the "MoE-like" axis — the framing quote

> "FFNs have been generalized into sparse computing paradigms via Mixture-of-Experts (MoE)" — §2.1

> "More recently, the focus of macro-design has shifted toward expanding the width of the residual
> stream" — §2.2

The paper splits architecture into **micro-design** (inside the block: attention variants, FFN → MoE)
and **macro-design** (the topology between blocks: DenseNet, FractalNet, DLA, HC, RMT, MUDDFormer).
MoE is the sparse-capacity trick on the micro axis; residual-stream widening is the capacity trick on
the macro axis. **They are orthogonal, and the paper's own experiments prove it** — every arm here is
an MoE model *with* HC or mHC on top. That is the precise sense in which this line "opens MoE-like
optimisation": it is the same trade (more capacity, sub-proportional compute) on the axis a small
dense model still has available, since SCMD cannot spend the MoE trick — routing at 47M parameters
buys nothing a single GPU can use, and `[S17]`'s matched-pair rule would have to match the router
across both arms.

## Scale, and the caveat that matters most

> "Utilizing MoE architectures inspired by DeepSeek-V3" — §5.1

**Validated at:** 3B, 9B and 27B **MoE** decoder-only models, compute-optimal data, plus a separate
3B arm on a fixed 1T tokens for the token-scaling curve. Compute scaling shows the advantage
"robustly maintained ... showing only marginal attenuation" from 3B to 27B.

**There is no dense arm and no small arm.** Every comparison in the paper — baseline vs HC vs mHC —
is run on an MoE architecture at ≥3B. So the paper demonstrates that mHC composes with MoE and
survives scaling *up*; it says nothing measured about a 47M dense encoder-decoder, and the scaling
curve's direction (advantage attenuates marginally as scale *rises*) cannot be read backwards. The
lane's evidence at SCMD-adjacent scale is `pagliardini2024denseformer` (data-efficiency at small
size) and `xiao2025muddformer` (from 405M on 7B tokens), not this paper.

## Follow-ups on the constraint's cost

`lyubinin2026tbpmhc` gives the clearest summary of the parameterisation menu (Sinkhorn is
*approximate* and iterative; exact alternatives exist at various costs) and `dandachi2026gomhc`
proposes another. Both are unrefereed preprints — see their notes.
