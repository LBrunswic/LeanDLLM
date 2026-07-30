# chowdhery2022palm — PaLM: Scaling Language Modeling with Pathways

Aakanksha Chowdhery, Sharan Narang, Jacob Devlin, et al. (Google)
JMLR 2023 · arXiv:2204.02311 · `pdf/2204.02311.pdf`

## Substantiates
- **whitepaper §2.2** — the MFU column in the measured throughput table, and §2.3's "measured 95
  TFLOPS". MFU is used throughout with no definition or citation.

## Verified quotes
> "comparison of system efficiency, called model FLOPs utilization (MFU). This is the ratio of the
> observed [throughput to the theoretical maximum throughput]" — §5

> "compute the forward+backward passes, and not rematerialization. MFU therefore allows fair
> comparisons [across systems]" — §5

PaLM's own reference point: **46.2% MFU** across two TPU v4 Pods.

## Caveats
- **MFU by definition excludes rematerialization** (activation-checkpointing recompute). The
  whitepaper's §2.2 table is measured with "no checkpointing", so its MFU numbers are directly
  comparable — good. But §2.3's extrapolated "≈ 2.5B adding activation checkpointing" would *not* be
  at the same MFU, since checkpointing adds recompute that MFU deliberately does not credit.
- The whitepaper's 33%–65% MFU range is plausible against PaLM's 46.2%, and the observation that MFU
  *rises* with model size is consistent with small models being launch/bandwidth-bound.
