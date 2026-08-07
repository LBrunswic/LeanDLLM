# deepseekai2026v4 — DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence

DeepSeek-AI
arXiv:2606.19348 · fetched 2026-08-07 · `pdf/2606.19348.pdf`

## Substantiates

- **whitepaper §5.2 — production adoption, which is a different kind of evidence from a paper.**
  This entry exists for exactly one fact: a frontier model trained on **more than 32T tokens** ships
  mHC in its residual connections. That moves the HC/mHC line from "a result" to "a practice", which
  is the distinction "architecture evolution and best practice" turns on.
- It is **not** cited here for long-context, HCA, or the Muon optimiser. Those are its actual
  headline contributions and they are out of SCMD's lane; quoting this paper for them would be
  citing a model card for architecture advice.

## Verified quote

> "to strengthen the conventional residual connections between adjacent Transformer blocks" — §2.2

The full sentence at §2.2 reads that the DeepSeek-V4 series incorporate Manifold-Constrained
Hyper-Connections (mHC) (Xie et al., 2026) for that purpose, and that "compared with naive
Hyper-Connections (HC) (Zhu et al., 2025), the core idea of mHC is to constrain the residual mapping
onto a specific manifold". The abstract lists mHC as contribution (2) of three.

## What this does and does not license

**Does:** establishes that the mechanism survives a 32T-token production run at frontier scale, in a
team that also authored it, alongside a fresh optimiser (Muon) and a new attention scheme — i.e. it
composes with a lot of other change without being the thing that broke.

**Does not:** it is a preview technical report on a proprietary training run with no ablation of mHC
against a matched baseline **inside this paper**. The ablation lives in `xie2025mhc`, at 3B/9B/27B,
all MoE. Reading V4's existence as evidence of an effect size is the error `[S9]`'s own DEVIATION
discipline names — adoption is not a measurement, and a model card is the weakest form of the
former.

**And it is the same team twice.** `xie2025mhc` and this report share authors and an employer, so
the adoption is not independent replication. The independent evidence in this lane is
`zhu2025hyperconnections` (ByteDance, the origin), `xiao2025muddformer` (Caiyun, ICML 2025) and
`pagliardini2024denseformer` (EPFL) — three different groups reaching the same macro-design idea by
three routes, which is what makes the lane worth a tier rather than a footnote.

## The infrastructure note worth carrying

The report's §2 contents list a section on the "Cost-Effective and Memory-Efficient Implementation
of mHC", and §5 describes "cost-effective mHC implementations via recomputation and fused kernels".
Both corroborate `xie2025mhc` §3.2's cost analysis rather than the origin paper's "negligible":
**two DeepSeek documents in a row treat the implementation as something requiring dedicated
engineering.** For a single-4090 project that is the practical headline of this whole tier.
