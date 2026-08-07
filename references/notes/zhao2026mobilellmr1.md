# zhao2026mobilellmr1 — MobileLLM-R1: Exploring the Limits of Sub-Billion Language Model Reasoners with Open Training Recipes

Changsheng Zhao, Ernie Chang, Chia-Jung Chang et al. (Meta AI)
ICLR 2026 · arXiv:2509.24945 · fetched 2026-08-07 · `pdf/2509.24945.pdf`

## Substantiates

- **whitepaper §5.2 — what the MobileLLM team ships two years after `liu2024mobilellm`.** Tier
  G.1's depth-vs-width guidance rests on a February 2024 paper. This is the same lab's successor,
  at the same parameter scale, and its Table 3 is the strongest available answer to "did
  deep-and-thin survive?".
- **§5.3 embedding tying** and **§5.2 QK-norm** — both carried forward unchanged, which is itself
  the finding for those two lines.

## The shipped configurations — Table 3

| model | layers | heads | KV-heads | dim | FFN hidden | params |
|---|---|---|---|---|---|---|
| MobileLLM-R1-140M | **15** | 9 | 3 | 576 | 2048 | 140.2M |
| MobileLLM-R1-360M | **15** | 16 | 4 | 1024 | 4096 | 359.4M |
| MobileLLM-R1-950M | **22** | 24 | 6 | 1536 | 6144 | 949.2M |

**The 140M model ships 15 layers where `liu2024mobilellm` ships 30 at the same size and says the
optimum is "near 30 layers for sub-billion scale models".** That looks like the same lab reversing
itself, and it is worth working out why before anyone reads it that way.

## Why the depth halved — and it is not a reversal

The confound is the tokenizer, and it is large enough to explain the whole change.
`liu2024mobilellm` §2 uses a **32k** vocabulary; this paper adopts the **LLaMA-3.2 tokenizer with a
128k subword vocabulary** — 4×. Both tie input and output embeddings, so the embedding matrix is
counted once. **[d]**, from the two papers' own numbers:

| | vocab × dim = embedding | total | body | layers | body/layer |
|---|---|---|---|---|---|
| MobileLLM-125M (30L, dim 512) | 32,000 × 512 = 16.4M | 135.0M | 118.6M | 30 | **4.0M** |
| MobileLLM-R1-140M (15L, dim 576) | 128,000 × 576 = **73.7M** | 140.2M | 66.5M | 15 | **4.4M** |

**52.6% of MobileLLM-R1-140M is its embedding table.** The body it had left to be deep with is
*half* MobileLLM-125M's, and at a comparable budget per layer it bought half the layers. The
deep-and-thin conclusion is not contradicted here; it was outbid by a tokenizer chosen for
compatibility with an existing model family, and this paper runs no depth ablation of its own to
re-open the question.

**This is `tao2024scalingvocab`'s finding arriving from the other direction** — that entry fits the
embedding-vs-body split from 33M to 3B and reports that in the *data-constrained* arm the empirical
optimum moves **16K → 10K**, because a larger vocabulary starts to cost more than it saves.

### What that implies for SCMD, which is the reason to record it

SCMD's tokenizer is **ms16k**: 16,384 entries at `d = 512` (pilot) and `d = 768` (main), tied.
Embedding is therefore **8.4M of 47.2M (17.8%)** and **12.6M of 145.4M (8.7%)** **[d]** — a third
and a sixth of MobileLLM-R1-140M's share. So SCMD has *more* body per parameter than the successor
model does, and `liu2024mobilellm`'s Table 11 — the actual depth evidence — applies to it more
directly, not less. Tier G.1's existing note already prices SCMD's 14 layers at ~0.9 points below
that sweep's 24–30-layer optimum; nothing in this paper moves that reading.

## Verified quotes

> "Following MobileLLM, we adopt weight sharing between the input and output embeddings to improve
> parameter efficiency." — Appendix A.1

> "We also incorporate QK-norm to mitigate training instabilities in the self-attention block."
> — Appendix A.1

QK-norm is the addition relative to `liu2024mobilellm`, and it lands on the same side as
`henry2020qknorm`, `rybakov2024stability` and `walsh2025olmo2` in Tier G.1 — with the caveat
`DISCREPANCIES.md` G-2 already records, that OLMo 2 found QK-norm and norm placement do not work
alone.

## Scale, and what this entry is not

**This is a data and training-recipe paper, not an architecture paper.** Its contribution is an open
reasoning-data curation pipeline; the architecture section is one appendix page stating what was
built, with no ablation. Cite it for *what a competent lab ships at 140M–950M in 2026*, which is a
real and useful fact, and never for *why*. The architecture evidence in this library is still
`liu2024mobilellm`, `turc2019wellread`, `tay2022scale`, `levine2020depthwidth` and
`narang2021modifications`, and the last of those remains the null hypothesis for any depth change in
an encoder-decoder — 0.026 nats, non-monotone, over 6→24 layers at five seeds.
