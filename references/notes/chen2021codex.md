# chen2021codex — Evaluating Large Language Models Trained on Code

Mark Chen, Jerry Tworek, Heewoo Jun, Qiming Yuan, et al. (OpenAI)
arXiv:2107.03374 · `pdf/2107.03374.pdf`

## Substantiates
- **whitepaper §9** — "Report pass@1, pass@8, pass@32" and the eval-cost arithmetic. The metric is
  used without citation or estimator definition.

## Verified quotes
> "computing pass@k in this way can have high variance. Instead, to evaluate pass@k, we generate
> n ≥ k samples per task (in this paper, we use n = 200 and k ≤ 100), count the number of correct
> samples c ≤ n which pass unit tests, and calculate the unbiased estimator" — §2.1

The estimator is `pass@k = E[1 − C(n−c, k)/C(n, k)]`, their Eq. (1).

> "Calculating this estimator directly results in very large numbers and numerical instability. In
> Figure 3, we include a numerically stable numpy implementation that simplifies the expression and
> evaluates the product term-by-term. One may be tempted to estimate pass@k with 1−(1− p̂)k where p̂
> is the empirical estimate of pass@1, but we show that it is biased in Appendix A." — §2.1

> "While all estimators mentioned previously are consistent, only the empirical estimate used by
> Kulal et al. (2019), and (1) are unbiased. Evaluating pass@k in an unbiased way with any number of
> samples n is important for fair comparison." — Appendix A

## Caveats
- **`n ≥ k`, NOT `n > k` — corrected 2026-08-02, and this note is where the error started.** It
  previously read "the unbiased estimator requires **n > k**", three lines under a quote of the paper
  saying `n ≥ k`. The claim is not Codex's: unbiasedness holds "with any number of samples n"
  (Appendix A), the degenerate `n = k` case IS the Kulal et al. empirical estimate the same sentence
  calls unbiased, and Codex's own reference implementation handles it (`if n - c < k: return 1.0`).
  The error propagated into `whitepaper.md` §9 (four sites), `DISCREPANCIES.md` §5 and
  `plan/P7-eval/`, and all are repaired in the same commit.
- **What Codex actually calls biased is `1 − (1 − p̂)^k`** — the plug-in form, "a consistent
  underestimate … the gap doesn't fully close even when n > 5k". Nothing in the paper says an `n = k`
  value is biased. What it says about the naive per-problem approach is **high variance**.
- **The whitepaper's §9 eval budget assumes n = k = 32,** i.e. "pass@32 over ~1,000 held-out theorems
  is ~32,000 kernel checks". Budgeting `n = 64` for `k = 32` doubles that to ~64,000 checks and the
  stated 1–2 hours to 2–4. That is still the right call, and the reason is **variance, not bias**: at
  `n = k` the estimator returns 0 or 1 per problem and carries no information about the sampling
  distribution at all. `[S14].n_gt_k_enforced` is that decision, made on SCMD's own grounds rather
  than attributed to this paper.
- Codex's unit tests are cheap; SCMD's checker is a Lean kernel call at 1–5 s. The estimator's
  variance reduction is therefore much more expensive to buy here — worth an explicit choice.
