# li2025diffusioncode — Beyond Autoregression: An Empirical Study of Diffusion Large Language Models for Code Generation

Chengze Li, Yitong Zhang, Jia Li, Ge Li (Tsinghua University; Nanjing University; Beihang
University)
2025 · arXiv:2509.11252 · fetched 2026-08-17 · `pdf/2509.11252.pdf`

## Substantiates

- **The largest external evidence base for SCMD's paradigm bet on a code-shaped task**, and it reads
  *for* the bet: nine diffusion LLMs on four benchmarks, and the finding is that they are competitive
  with same-size autoregressive models — best diffusion pass@1 **89.6% / 79.4%** on HumanEval and
  MBPP against **84.8% / 70.8%** autoregressive. SCMD's own paired evidence went the other way
  (AR 0.18125 vs SCMD 0.10750, McNemar p = 0.0347), which is recorded in `config/gates.toml`'s
  retirement block as reading *against* SCMD on the gate's own metric. An outside study on a
  neighbouring task, at much larger scale, is exactly the kind of context the retirement decision's
  reasoning rests on and the library did not have.
- **Its second finding bears on R6 and on `Ly = 384`**: diffusion LLMs have **stronger length
  extrapolation** than autoregressive models and do better on long-code understanding. SCMD's
  measured proof-length tail above `Ly = 384` is 0.58–0.69%, and `kim2025flexmdm` is filed as the
  contingency for the excluded tail; this is independent evidence that the length axis is a
  diffusion strength rather than a liability.
- **Its motivating argument is SCMD's claim C1 in a different vocabulary** — programming is a
  *non-sequential process involving back-and-forth editing*, and left-to-right generation is a poor
  fit for it. Proof assembly as selection and arrangement over a presented set is the same shape of
  claim, made about a different artifact.

## Verified quotes

The two limitations it motivates from, abstract:

> "mainly employ autoregressive generation, i.e., generating code token-by-token from left to right. However, the underlying autoregressive generation has two limitations in code generation. First, autoregressive LLMs only generate a token at each step, showing low efficiency in practice. Second, programming is a non-sequential process involving back-and-forth editing, while autoregressive LLMs only employ the left-to-right generation order." — abstract

The study, abstract:

> "present the first empirical study of diffusion LLMs for code generation. Our study involves 9 representative diffusion LLMs and conduct experiments on 4 widely used benchmarks." — abstract

**Finding 1 — the paired comparison**, abstract:

> "Existing diffusion LLMs are competitive with autoregressive LLMs with similar sizes. For example, on HumanEval and MBPP, the best-performing diffusion LLM achieves pass@1 scores" — abstract

> "compared with 84.8% and 70.8% for autoregressive LLMs." — abstract

**Finding 2 — length**, abstract:

> "Diffusion LLMs have a stronger length extrapolation ability than autoregressive LLMs and perform better in long code understanding." — abstract

## Caveats

- **Scale and setting: 2025, nine off-the-shelf diffusion LLMs (LLaDA/Dream class, billions of
  parameters) on HumanEval/MBPP-family benchmarks.** SCMD is 47M/145M trained from scratch on 21.2M
  tokens over ~100 epochs, with a pointer head, over Lean. Nothing here is a number for it, and the
  comparison it reports is between *existing pretrained models*, not a matched-pair control of the
  kind `[S17]` specified and never ran.
- **"Competitive with similar sizes" is a comparison of published models, not of a controlled
  pair.** Backbone maturity, pretraining data and adaptation route all differ across the arms — the
  same confound `leang2026pythagoras` was corrected for in this library (its context-matched control
  put an apparent 23-point gap at 11.4). Do not read this as settling the paradigm question.
- **HumanEval and MBPP are short, self-contained, test-checked functions.** A Lean proof is checked
  by a kernel against a specification it must not weaken; `verified` is three conjuncts, and pass@1
  on a unit-test benchmark is not the same object.
- **Same author group as `zhang2026lookahead`**, archived beside it; treat the two as one lab's line
  rather than as independent corroboration.
