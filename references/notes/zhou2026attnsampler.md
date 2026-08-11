# zhou2026attnsampler — Attention-Based Sampler for Diffusion Language Models

Yuyan Zhou, Kai Syun Hou, Weiyu Chen, James Kwok
Hong Kong University of Science and Technology
arXiv preprint 2604.08564 (Apr 2026, v2 Jun 2026) · fetched 2026-08-11 · `pdf/2604.08564.pdf`

*(Added 2026-08-11 with the executive decision that opened P12 — one of the maintainer's four
citations for lightweight sampler improvements. This is the training-free end of the same
question S23 answers with training: which order to unmask in. Its value here is twofold — a
hardness result that frames why the shipped confidence heuristic and any trained policy are both
approximations, and a zero-parameter baseline a trained policy should have to beat.)*

## Substantiates

- **The order-selection problem is NP-hard**, formalised as log-likelihood maximisation over
  unmasking orders — so neither `ConfidenceSampler`'s greedy confidence rule nor a learned policy
  is leaving an exactly-solvable problem on the table; both are heuristics over an intractable
  objective, and the question is only which heuristic is better on the task.
- **A principled training-free alternative**: sampling in descending order of attention-matrix
  column sums optimises their tractable surrogate. For P12 this is a **control arm** — if a
  trained policy cannot beat a training-free attention rule at pass@32, the training is not
  earning its cost (`[S24]`'s no-success-bar delta reads either way).
- Decision point 5's "many simple approaches we can leverage that are light weight", literally:
  training-free, no new parameters.

## Verified quotes

> "we study the sampling order selection problem from the perspective of log-likelihood
> maximization. We show that this problem is NP-hard" — Abstract

> "the tractable objective is optimized by sampling tokens in descending order of their
> attention-matrix column sums." — Abstract

> "a new training-free sampling algorithm, termed Attn-Sampler, and further propose dynamic
> attention thresholding for practical acceleration." — Abstract

## Caveats

- The likelihood surrogate is the model's own log-likelihood, not task success — for SCMD the
  ranking key is verified pass@32, and a likelihood-optimal order is not automatically a
  proof-success-optimal order (the `olausson2026twotemperatures` pass@1/pass@k tension, one
  level up).
- Decoder-only dLLMs on general benchmarks; SCMD's cross-attended `BASE` changes what the
  attention columns mean, so the rule's transfer is a hypothesis to measure, not a result to
  quote.

Quotes re-derive with: `pdftotext -q references/pdf/2604.08564.pdf - | grep -n '<phrase>'`.
