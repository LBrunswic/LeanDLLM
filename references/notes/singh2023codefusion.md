# singh2023codefusion — CodeFusion: A Pre-trained Diffusion Model for Code Generation

Mukul Singh, José Cambronero, Sumit Gulwani, Vu Le, Carina Negreanu, Gust Verbruggen
Microsoft / Microsoft Research · EMNLP 2023 (main, oral) · arXiv:2310.17680 · fetched 2026-08-03 · `pdf/2310.17680.pdf`

> **PROVENANCE — read this before citing.** The arXiv version of this paper was **withdrawn by its
> first author**; `https://arxiv.org/pdf/2310.17680` now serves a withdrawal page, not a PDF. The
> withdrawal notice concerns an unsourced conjecture about a third-party model's parameter count in
> the baseline table, **not** the diffusion results quoted here. The archived
> `pdf/2310.17680.pdf` is therefore the **EMNLP 2023 published version** from the ACL Anthology
> (`https://aclanthology.org/2023.emnlp-main.716.pdf`), which is the peer-reviewed version of
> record. This is the only entry in `references/pdf/` whose bytes did not come from arXiv; the
> eprint field is kept so the library's PDF↔bib linkage still resolves. Every quote below is
> verified against the archived (ACL) PDF.

## Substantiates
- **R4 — the metric hazard, measured on code at SCMD's parameter scale.** The second Tier G.3 pass
  raised the worry that a diffusion model's advantage over AR may appear at `k > 1` while R4 gates on
  **pass@1**, sourcing it from `gong2023diffuseq`'s prose about "sentence-level diversity". This
  paper is the same shape with numbers, on **code**, at **75M parameters**.
- **whitepaper §9** — the pass@k ablation's expected shape; **§5.1** — a natural-language-conditioned
  encoder feeding a denoiser, the closest published architecture to SCMD's outside translation.

## Verified quotes
> "Experiments show that CODEFU SION (75M parameters) performs on par with state-of-the-art
> auto-regressive systems (350M-175B parameters) in top-1 accuracy and outperforms them in top-3 and
> top-5 accuracy, due to its better balance in diversity versus quality." — Abstract

> "In top-1, CODEFUSION performs on par with or even better than (much larger) auto-regressive
> models. For Python, only GPT-3 (175B) performs better than CODEFUSION (75M). In top-3 and top5,
> CODEFUSION outperforms all baselines, consistent with previous observations that auto-regressive
> models with high top-1 performance sacrifice diversity in their generations" — §5.1

> "Like CODEFUSION, other diffusion methods (Diffusion-LM and GENIE) improve for top-3 and top-5
> relative to top-1. They fall short of CODEFU SION as a result of generating syntactically invalid
> programs." — §5.1

**Table 1 — the k-dependence, three languages.** CodeFusion is 75M; the AR rows are 350M–175B.

| system | #P | Python@1 | Python@3 | Python@5 | Bash@1 | Bash@5 | CF@1 | CF@5 |
|---|---|---|---|---|---|---|---|---|
| GPT-3 | 175B | **82.5** | 83.7 | 85.8 | 66.9 | 68.4 | 70.3 | 72.8 |
| CodeT5 | 770M | 80.5 | 83.1 | 85.0 | **67.6** | 70.5 | 72.7 | 75.8 |
| CodeGen | 350M | 80.1 | 81.8 | 83.7 | 67.2 | 70.3 | 71.4 | 75.0 |
| Diffusion-LM | 50M | 70.4 | 74.3 | 76.5 | 59.4 | 62.0 | 62.4 | 68.2 |
| GENIE | 93M | 73.2 | 77.1 | 80.3 | 60.0 | 62.3 | 62.9 | 68.7 |
| **CodeFusion** | **75M** | 80.7 | **86.3** | **90.3** | 66.7 | **72.0** | **72.8** | **78.5** |

On Python the diffusion model is **1.8 points behind** the best AR system at top-1 and **4.5 points
ahead** at top-5 — a **6.3-point swing produced by `k` alone**, on one pair of fixed models.

## Caveats
- **This is not masked diffusion.** CodeFusion is continuous *embedding-space* diffusion (a
  Diffusion-LM/GENIE descendant) with a CodeT5 encoder, a denoiser over a fixed-dimension embedding
  canvas, 6 decoder layers and a classification head. The forward process, the loss and the sampler
  all differ from SCMD's absorbing-state MDLM. What transfers is the **k-shape of the AR-vs-diffusion
  comparison in a code domain at ~75M**, not any hyperparameter.
- **The task is NL → short program**, with `top-1/3/5` scored by CodeBERT similarity (Python), a
  template match (Bash) and execution (Excel CF rules). Only the CF-rule column is a correctness
  oracle, and it is the shortest and most constrained language of the three. None of it is proof
  search, and none of it has a premise set.
- The AR baselines are used **in-context with five examples** (ChatGPT, StarCoder, CodeT5+) or
  fine-tuned (T5, CodeT5, CodeGen) — not a matched-compute, matched-data comparison in the sense R4
  requires. This is a "small diffusion model is competitive with big AR models" claim, and its
  controls are much weaker than `vicentino2026controlled` or `xu2026dataconstrained` (both held).
- Single run per cell; no seeds, no intervals.

## What it settles for SCMD
1. **The `k > 1` hazard is real and is worth 6.3 points in the one code-domain measurement that
   exists.** R4 gates on **verified pass@1**. If SCMD's diffusion arm behaves like every diffusion
   model in this literature, pass@1 is the *worst* `k` at which to grade it, and a diffusion arm that
   loses R4 at `k = 1` may still be the better prover at `k = 5`. This is not an argument for moving
   the gate — pass@1 is the deployment metric and moving a threshold after seeing the data is what
   WR-20 refuses — but **§9 should pre-register pass@{1,3,5} on both arms so the shape is measured
   rather than inferred**, and `olausson2026twotemperatures` (held) already says confidence-ordered
   unmasking is what *makes* the pass@1/pass@k trade sharp.
2. **A 75M diffusion model reaching AR parity at top-1 on code is the single most encouraging
   external datapoint for SCMD's parameter budget.** 47.0M (pilot) and 144.8M (main) straddle it.
   Note carefully what that does *not* say: CodeFusion's encoder is a pretrained CodeT5 and its
   corpus is GitHub/StackOverflow-scale. SCMD trains everything from scratch on 31.6M tokens.
3. **Syntactic validity is the failure mode that separated the diffusion models from each other**,
   not from the AR models — Diffusion-LM and GENIE lose to CodeFusion by generating invalid programs,
   and CodeFusion is 33.8% more often syntactically valid than diffusion models not designed for
   code. For SCMD every invalid proof is a verified-pass@1 zero, and the `repair` step (C3) is the
   mechanism that is supposed to absorb it. This is corroboration that a code-shaped diffusion model
   needs a code-shaped inductive bias, which is what §6's tactic-granular masking is for.
