# ye2025dream — Dream 7B: Diffusion Large Language Models

Jiacheng Ye*, Zhihui Xie*, Lin Zheng*, Jiahui Gao*, Zirui Wu, Xin Jiang, Zhenguo Li,
Lingpeng Kong
The University of Hong Kong / Huawei Noah's Ark Lab
arXiv preprint 2508.15487 (Aug 2025) · fetched 2026-08-11 · `pdf/2508.15487.pdf`

*(Added 2026-08-11 with the executive decision that opened P12 — the maintainer's citation for
**sampler-aware training**. First author is `ye2025beyond`'s (the C1 paper) — the same group,
two years on, shipping the training-side half of the sampling question: if the sampler will
denoise adaptively, train the model under a schedule that matches. Distinct key from
`ye2025beyond`; do not conflate the two when citing.)*

## Substantiates

- **Sampler-aware training exists at scale and is credited as load-bearing.** Dream 7B's recipe
  names two techniques, and one is context-adaptive **token-level** noise rescheduling — the
  training-side mirror of what P12 does at inference. For SCMD the relevance is the pairing
  claim in the decision's point 5: the denoising strategy can be trained into the model
  ("sampler aware training ... or the whole model"), not only bolted on as a policy.
- **Arbitrary-order generation and planning as measured strengths** of a masked dLLM at 7B —
  the capability class C1 bets on, demonstrated outside theorem proving.

## Verified quotes

> "These results are achieved through simple yet effective training techniques, including
> AR-based LLM initialization and context-adaptive token-level noise rescheduling." — Abstract

> "Dream 7B demonstrates superior planning abilities and inference flexibility, including
> arbitrary-order generation, infilling capabilities, and tunable quality-speed trade-offs." —
> Abstract

## Caveats

- The other credited technique is **AR-based LLM initialization** — unavailable to SCMD's
  from-scratch, Lean-only, encoder-decoder design (and adjacent to R11's cheap-adaptation risk:
  a diffusion model initialised from AR is partly an AR artifact).
- 7B, general corpora, no verifier in the loop. Nothing here is a number for SCMD; the entry is
  held for the mechanism (token-level noise rescheduling) and the precedent, not for effect
  sizes.

Quotes re-derive with: `pdftotext -q references/pdf/2508.15487.pdf - | grep -n '<phrase>'`.
