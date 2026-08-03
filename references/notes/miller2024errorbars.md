# miller2024errorbars — Adding Error Bars to Evals: A Statistical Approach to Language Model Evaluations

Evan Miller (Anthropic)
arXiv:2411.00640 · fetched 2026-08-03 · `pdf/2411.00640.pdf`

## Substantiates
- **R4 — the missing half of the gate.** SCMD pre-registers a *threshold* (diffusion must beat
  matched AR on verified pass@1) but has never stated an **eval set size**, a **resampling count**,
  or a **minimum detectable effect**. This paper gives the formula for all three, and the numbers it
  produces are large.
- **§9 ablations** — the same machinery bounds what five ablations read off one run can support.

## Verified quotes

> "When two models are being compared, conducting statistical inference on the question-level paired
> differences, rather than the population-level summary statistics" — §1, recommendation 4

> "Using power analysis to determine whether an eval (or a random subsample) is capable of testing a
> hypothesis of interest" — §1, recommendation 5

**The sample-size formula (§5, Eq. 9)** is
`n = (z_{α/2} + z_β)² (ω² + σ_A²/K_A + σ_B²/K_B) / δ²`, where `ω²` is the variance of the paired
per-question difference, `σ²` the within-question (resampling) variance, `K` the number of samples
drawn per question, and `δ` the minimum detectable effect.

> "Suppose we wish to detect an absolute difference of δ = 0.03 at least 80% of the time (β = 0.20)
> with a false-positive rate of 5% (α = 0.05). Then the eval will need to contain at least" — §5

> "independent questions. Although these parameters are fictional, they are reasonable, and suggest
> that new evals should contain at least 1,000 questions in order to have good signaling ability."
> — §5

The worked value is **n ≈ 969**.

> "Suppose n = 198, α = 0.05, and β = 0.20. It follows from Equation 10 that increasing KA = KB from
> 1 to 10 reduces the Minimum Detectable Effect from 13.2% to 7.5%." — §5

**Arithmetic for SCMD.** `(z_{0.025} + z_{0.20})² = (1.96 + 0.8416)² = 7.849`. For a paired binary
outcome (verified / not verified) the paired-difference variance is the **discordance rate** ψ — the
fraction of targets where exactly one arm proves it. A from-scratch 47M prover plausibly lands at
pass@1 in the 0.05–0.20 band, which puts ψ somewhere around 0.10–0.25. Then to detect a **5-point**
pass@1 gap at 80% power:

| ψ (discordance) | n required at δ = 0.05 | n at δ = 0.02 |
|---|---|---|
| 0.10 | 314 | 1,962 |
| 0.15 | 471 | 2,944 |
| 0.25 | 785 | 4,906 |

**So R4 needs on the order of 500–1,000 verified targets to resolve a 5-point gap, and several
thousand to resolve a 2-point one.** Every one of those is a Lean REPL verification, which is the
cost SCMD has not budgeted. Inverting: on a 200-target eval the MDE is roughly 11 points at ψ = 0.15
— i.e. any diffusion-vs-AR difference smaller than that would be reported as "no effect" whether or
not one exists.

> "the simplest way to reduce the variance of µ̂ is to increase n, the number of sampled
> questions." — §3

> "Going from K = 1 (no resampling of answers) to K = 2, the total variance is reduced by 1/3.
> Increasing to K = 4, we have a variance reduction of 1/2, and setting K = 6, we reduce variance by
> 5/9. The upper limit on variance reduction via resampling in this example is 2/3." — §3.1

**Resampling is the cheap axis for SCMD** — verifying `K` proofs for one target reuses the same
REPL environment, whereas `n` new targets need `n` new environments. Note this makes pass@1 an
*estimator* (`chen2021codex`'s `1 − C(n−c, 1)/C(n, 1)` at k=1), not a single greedy decode.

> "In neither case should the sampling temperature be adjusted for the sake of reducing variance"
> — §3.3

Directly relevant: SCMD's sampler has confidence-ordered unmasking and a step count, both of which
are temperature-like knobs. Tuning them to make the pass@1 estimate *look* stable injects bias.

> "When questions are drawn in related groups, computing clustered standard errors" — §1,
> recommendation 2

> "We note that the cluster adjustment in our real-world example is far from trivial (up to 3X).
> Failure to adjust standard errors for clustered sampling may lead an unsuspecting analyst to
> suppose that the measurement of the overall eval [the page number falls here in the PDF's text
> layer] score is much more precise than it actually is." — §2.2

**SCMD's eval set is clustered by construction**: targets are drawn from mathlib *files*, and
theorems in one file share imports, notation and premises. Treating 500 targets from 60 files as 500
independent draws could understate the standard error by a factor the paper measures at up to 3×.

## Caveats
- The framework assumes questions are i.i.d. draws from a "super-population". SCMD's held-out split
  is a seed-0 file-level split of mathlib — a fixed, finite, non-random population that is not a
  sample from anything. Every formula here still bounds *sampling* noise; none of it bounds the
  representativeness of mathlib's test files for "theorem proving".
- Worked examples use fictional variances. The `ω²`, `σ_A²`, `σ_B²` that SCMD needs must come from
  SCMD's own pilot data — the note above uses plausible ranges, not measurements.
- The paper is about scalar-scored evals. `verified` is genuinely binary and deterministic given the
  proof, so SCMD is a *cleaner* case than the paper's, not a harder one — the conditional variance
  comes only from the sampler, and is exactly what `K` reduces.
- No treatment of multiple comparisons. SCMD reads five §9 ablations plus R4 off one run; see
  `dror2017replicability` / `card2020power`.
