# huang2022datransformer — Directed Acyclic Transformer for Non-Autoregressive Machine Translation

Fei Huang, Hao Zhou, Yang Liu, Hang Li, Minlie Huang
Tsinghua University / ByteDance AI Lab · ICML 2022 · arXiv:2205.07459 · fetched 2026-08-03 · `pdf/2205.07459.pdf`

## Substantiates
- **R4 — the second no-distillation matched comparison the library needed.** The second Tier G.3 pass
  rested the "parallel decoding can match AR on *raw* targets" claim on one table
  (`zheng2024rdm`, ≤0.1 BLEU). This paper is the independent one, and it reports **three seeds with
  standard deviations** — the only NAT-vs-AR table in the library that does.
- **whitepaper §9 / §11** — a measured seed-noise floor for a matched parallel-vs-AR comparison,
  which is what `card2020power` and `miller2024errorbars` (both held) say R4 is missing.

## Verified quotes
> "Experiments on the raw training data of WMT benchmark show that DA-Transformer substantially
> outperforms previous NATs by about 3 BLEU on average, which is the first NAT model that achieves
> competitive results with autoregressive Transformers without relying on knowledge distillation."
> — Abstract

> "KD is simple yet effective, which always leads to significant BLEU improvements, e.g., about
> 8 BLEU points on WMT14 En-De for vanilla NATs." — §1

> "Unlike existing NATs which heavily rely on KD, our model with Lookahead outperforms the best
> baselines on the raw data by 2.2 BLEU on average, verifying that DA-Transformer can effectively
> alleviate the multi-modality problem without simplifying the training data." — §4.1

> "We present DA-Transformer' results with mean and standard deviation of three runs with different
> random seeds." — Table 1 caption

**Table 1 — WMT14 En-De, Raw vs KD targets, against the authors' own retrained AR baseline.**
`Average Gap` is the mean BLEU deficit against the best AT model across all four language pairs.

| model | iters | En-De Raw | En-De KD | **Avg gap (Raw)** | Avg gap (KD) |
|---|---|---|---|---|---|
| Transformer (ours, AR) | M | 28.07 | 28.54 | 0 | 0 |
| CMLM (`ghazvininejad2019maskpredict`) | 10 | 24.61 | 27.03 | 3.00 | 1.37 |
| CMLMC | 10 | 26.40 | 28.37 | 1.35 | 0.15 |
| Vanilla NAT | 1 | 11.79 | 19.99 | 15.78 | 8.26 |
| CTC + GLAT | 1 | 25.02 | 26.39 | 3.52 | 1.98 |
| DA-Transformer + Greedy | 1 | 26.08 ±.25 | 27.31 ±.08 | **1.58** | 0.75 |
| DA-Transformer + Lookahead | 1 | 26.57 ±.21 | 27.49 ±.05 | **1.22** | 0.57 |
| DA-Transformer + BeamSearch | 1 | 27.02 ±.15 | 27.78 ±.07 | 0.53 | 0.16 |
| + BeamSearch + 5-gram LM | 1 | 27.25 ±.12 | 27.91 ±.07 | **0.32** | 0.08 |

And the caveat the headline hides, stated by the authors:

> "It should be noticed that BeamSearch requires sequential operations and does not preserve the
> non-autoregressive nature." — §3.2

## Caveats
- **Machine translation at 4.5M–20M sentence pairs, transformer-base geometry, BLEU.** Not code, not
  a formal language, not a correctness oracle, and ~2× SCMD's pilot in parameters.
- **DA-Transformer is not a diffusion model.** Its mechanism — a decoder whose hidden states form a
  DAG, so different paths carry different translations — is a *representational* fix for
  multi-modality, not an iterative-refinement one. SCMD cannot borrow it: a DAG over 384 canvas
  positions has no analogue in absorbing-state masked diffusion, and the paths are decoded by a
  search SCMD does not run. The transferable content is the **measurement**, not the method.
- The paper's own AR baseline is stronger than the published one because it was retrained under the
  NAT training budget (300k steps, 64k tokens/batch vs the literature's 100k/32k). This is the right
  methodology and it is exactly the correction `kasai2021deepshallow` and `wen2025optimizers` (the
  latter held) demand — but it means the gaps above are *larger* than the ones most NAT papers report.
- Three seeds is better than one and still small; the reported σ (0.03–0.25 BLEU) is a
  within-configuration training-seed spread on a fixed data split, not a data-resampling interval.

## What it settles for SCMD
1. **The no-distillation parity claim survives an independent replication, and its price is named.**
   `zheng2024rdm` reached parity with a 25-iteration absorbing diffusion; this reaches 0.32 average
   gap with a single-pass DAG decoder. Two different mechanisms, same conclusion: raw targets are
   workable. R4's premise is not exotic.
2. **But parity is bought with a *sequential search*, and SCMD does not have one.** Strip the beam
   and the raw-data gap goes 0.32 → **1.58** (Greedy) or 1.22 (Lookahead) — a 4–5× widening from the
   decoding rule alone, on the same trained model. SCMD's sampler is confidence-ordered parallel
   unmasking with no search over candidates, which is the Greedy row's regime. **§9 should not read
   this literature's "NAT matches AR without KD" headlines as applying to a search-free sampler.**
3. **A measured seed floor for the arm shape R4 runs.** σ ≈ 0.05–0.25 BLEU across three seeds at
   transformer-base, against arm-to-arm differences of 0.3–1.6 BLEU. The signal-to-seed-noise ratio
   in the closest published analogue of R4 is therefore roughly **2–6×**, not 50×. Combined with
   `wang2026blockwise`'s ≥3-seeds-per-arm recommendation (held), this is concrete: **a
   one-seed-per-arm R4 is not a decisive experiment**, and the pilot budget should be planned as
   3 seeds × 2 arms rather than 1 × 2.
4. **KD's own effect size on a *single-pass* decoder is ~8 BLEU** ("about 8 BLEU points on WMT14
   En-De for vanilla NATs"), consistent with `zhou2020understanding`'s Fig. 4 (11.40 → 20.28). The
   two independent sources agree on the magnitude of the thing SCMD is choosing to forgo.
