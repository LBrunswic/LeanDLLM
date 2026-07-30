# chen2021codex — Evaluating Large Language Models Trained on Code

Mark Chen, Jerry Tworek, Heewoo Jun, Qiming Yuan, et al. (OpenAI)
arXiv:2107.03374 · `pdf/2107.03374.pdf`

## Substantiates
- **whitepaper §9** — "Report pass@1, pass@8, pass@32" and the eval-cost arithmetic. The metric is
  used without citation or estimator definition.

## Verified quotes
> "computing pass@k in this way can have high variance. Instead, to evaluate pass@k, we generate
> n ≥ k samples per task (in this paper, we use n = 200 and k ≤ 100), count the number of correct
> samples c ≤ n which pass unit tests, and calculate the unbiased estimator" — §2

The estimator is `pass@k = E[1 − C(n−c, k)/C(n, k)]`.

## Caveats
- **The whitepaper's §9 eval budget assumes the naive estimator, not this one.** It says "pass@32
  over ~1,000 held-out theorems is ~32,000 kernel checks", i.e. n = k = 32. The unbiased estimator
  requires **n > k** (Codex uses n = 200 for k ≤ 100). Doing pass@32 properly at, say, n = 64 doubles
  the kernel checks to ~64,000 and the stated 1–2 hours to 2–4 hours. Either budget n > k, or state
  that pass@32 is the naive high-variance version.
- Codex's unit tests are cheap; SCMD's checker is a Lean kernel call at 1–5 s. The estimator's
  variance reduction is therefore much more expensive to buy here — worth an explicit choice.
