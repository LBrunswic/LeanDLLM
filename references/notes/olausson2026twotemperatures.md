# olausson2026twotemperatures — A Tale of Two Temperatures: Simple, Efficient, and Diverse Sampling from Diffusion Language Models

Theo X. Olausson, Metod Jazbec, Xi Wang, Armando Solar-Lezama, Christian A. Naesseth,
Stephan Mandt, Eric Nalisnick (MIT · UvA-Bosch Delta Lab · Johns Hopkins · UC Irvine)
arXiv:2604.09921 · fetched 2026-08-03 · `pdf/2604.09921.pdf`

## Substantiates
- **R4's metric, R5, and C3 — one finding hits all three.** SCMD's sampler is **confidence-ordered
  unmasking**; its gate is **pass@1**; and its repair mechanism (C3) is **4 REPL-guided rounds**,
  which is a `k > 1` budget in disguise. This paper says confidence-ordered unmasking is the
  strategy that maximises single-sample accuracy *and* collapses sample diversity — so the sampler
  SCMD chose is optimal for the metric it gates on and pessimal for the mechanism it is betting on.

## Verified quotes

> "Surprisingly, Ni et al. (2026) found that confidence-based heuristics yielding high single[-]sample
> accuracy lead to worse diversity than left-to-right autoregressive generation. By delaying uncertain
> tokens, such heuristics avoid genuine branching points in the reasoning process." — §1

> "Ni et al. (2026) investigated pass@k scaling for dLLMs and found that low-confidence remasking,
> despite its strong greedy performance, exhibits notably flatter pass@k curves than autoregressive
> (left-to-right) decoding. They attribute this to a phenomenon they dub entropy degradation, where
> low-confidence systematically defers high-entropy branching positions until surrounding context has
> already been established, collapsing the entropy that would otherwise enable qualitatively diverse
> samples." — §2

> "Autoregressive decoding, Ni et al. (2026) argue, sidesteps this by resolving tokens in a fixed
> positional order agnostic to confidence, forcing the model to commit to branching points as they
> arise." — §2

**Reproduced by these authors on four benchmarks and two models:**

> "We first note that our results echo the findings of Ni et al. (2026), as the low-confidence
> baseline underperforms autoregressive generation for both models, on all four datasets." — §4.1

**Why this is a gate-design problem and not a sampler-tuning problem.** The two metrics rank the
strategies *oppositely*: confidence-ordered wins at `k = 1`, AR-order wins as `k` grows. SCMD gates
at `k = 1`. So R4 is being read at the single point on the curve most favourable to SCMD's own
sampler choice — and a pass there does **not** license the repair rounds, which consume exactly the
diversity confidence-ordering destroys.

> "many practical applications require diverse sets of samples; in this case the more important
> metric becomes pass@k, the probability that at least one of k independent samples solves a given
> problem" — §2

**The fix is cheap and is a single scalar.**

> "it is the greedy nature of existing heuristics, not parallel generation in itself, that limits
> diversity. By replacing them with softened, tempered approximations thereof—for example, sampling
> positions proportional to their tempered confidence instead of selecting them greedily based on the
> highest confidence—we demonstrate that the diversity can be recovered while preserving speed and
> simplicity." — §1

> "This provides a knob complementary to the standard token-level temperature Ttoken : Ttoken governs
> the entropy of what token is predicted at each position, while Tpos governs how stochastic the order
> in which positions are committed to is." — §1

> "We empirically validate that TLC recovers pass@k scaling comparable to AR rollouts across multiple
> benchmarks and models, confirming that tempering the remasking strategy is sufficient to restore
> diversity" — §1

> "the proposed tempered heuristics close the exploration gap (pass@k) between existing
> confidence-based and autoregressive sampling, hence outperforming both when controlling for cost
> (pass@NFE)." — Abstract

**A second-order warning about the metric itself:**

> "we also report pass@NFE—the pass rate as a function of the cumulative NFEs required. This metric
> was also used in recent work by Shen et al. (2026), and avoids pass@k's bias towards methods that
> use more compute per sample" — §4.1

`pass@NFE` (pass rate against cumulative network function evaluations) is the honest cross-paradigm
metric, and it is the one SCMD's R4 report should carry beside pass@1: SCMD's diffusion arm spends
32–64 denoise steps plus 4 repair rounds per sample, against one AR forward pass per token.

> "too much randomness in sampling unmasking positions (i.e., Tpos = ∞) can hurt the performance."
> — §4.1

Random-order unmasking closes the gap on math but not on **coding** (HumanEval, MBPP) — a caution
against "just randomise the order" for a structured formal language.

## Caveats
- 7B–8B instruction-tuned dLLMs (LLaDA-8B-Instruct, Dream-7B-Instruct) at sequence length 256 with
  32-token blocks. SCMD is 47M from scratch at `Ly = 384` with no blocks. The mechanism
  (entropy degradation at fork positions) is architecture-independent; the magnitudes are not.
- **The entropy-degradation result is not this paper's** — it is attributed to "Ni et al. (2026)",
  which this note quotes second-hand *as reported here*. The primary source was not fetched and is
  recorded in the manifest's `unverified`.
- Benchmarks are GSM8K/MATH-class and HumanEval/MBPP. Verified pass@1 on Lean is closer to the
  coding pair, which is where the *random*-order baseline fails worst.
- Fork tokens are defined relative to "semantic outcomes under the data distribution". A Lean proof
  has forks of a very particular kind (which tactic, which premise pointer), and whether the
  pointer head's slots behave as fork positions is unmeasured.
- Preprint, under review.
