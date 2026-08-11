# jazbec2025unmasking — Learning Unmasking Policies for Diffusion Language Models

Metod Jazbec*, Theo X. Olausson*, Louis Béthune, Pierre Ablin, Michael Kirchhof, João Monteiro,
Victor Turrisi, Jason Ramapuram, Marco Cuturi
Apple / University of Amsterdam / MIT
arXiv preprint 2512.09106 (Dec 2025, v4 Jun 2026) · fetched 2026-08-11 · `pdf/2512.09106.pdf`

*(Added 2026-08-11 with the executive decision that opened P12 — one of the maintainer's four
citations for the RL/GFN denoising-policy module. It is the closest external precedent to S23 as
specified: the same MDP, the same observable, the same action space, and the policy is trained
with **GRPO** — the same trainer family `[S23]` builds first. Note the author overlap with two
entries already held: Jazbec and Olausson co-author `olausson2026twotemperatures`, and Jazbec
co-authors `frkovic2026remasking` — this is the same lab lane arriving at the training-based
answer to the failure modes those two papers measured.)*

## Substantiates

- **P12/S23's environment spec, externally.** The maintainer's spec (observable =
  logits/probabilities, action = token to demask) is this paper's formalisation: the dLLM is the
  MDP environment and a lightweight policy reads per-token confidences and picks unmasking
  decisions. SCMD's `ConfidenceSampler` is the heuristic this replaces; `[S23]`'s
  `env_parity_frac_min = 1.0` gate (fixed policy reproduces the shipped sampler) is the identity
  this paper's framing makes precise.
- **The GRPO-first trainer choice.** The policy is trained with group relative policy
  optimization — the exact family `[S23]` implements first — with one deviation worth knowing:
  they drop the KL term when training from scratch.
- **The heuristic's failure region.** Confidence heuristics degrade as the block grows — SCMD's
  full-sequence (non-block) decoding is exactly the "full-diffusion setting" where the trained
  policy wins.

## Verified quotes

> "we formalize masked diffusion sampling as a Markov decision process in which the dLLM serves
> as the environment, and propose a lightweight policy based on a single-layer transformer that
> maps dLLM token confidences to unmasking decisions." — Abstract

> "recent work has found that heuristic strategies such as confidence thresholding improve both
> sample quality and token throughput compared to random unmasking. However, such heuristics have
> downsides: they require manual tuning, and we observe that their performance degrades with
> larger block sizes." — Abstract

> "these trained policies match the performance of state-of-the-art heuristics when combined with
> semi-autoregressive (block) generation, while outperforming them in the full-diffusion
> setting." — Abstract

> "To train our sampling policy, we adopt group relative policy optimization (GRPO) (Shao et al.,
> 2024)" — §3.3

> "from scratch, we remove the KL regularization term in our GRPO objective." — §3.3

## Caveats

- Policy inputs are **confidences only** (a single-layer transformer over them); SCMD's baseline
  (shallow CNN on logits with max-pooling) reads the richer observable the maintainer specified.
  The paper neither supports nor contradicts that choice.
- Rewards are task/quality-based on general dLLM benchmarks — not a binary verifier. Lean's
  verifiable reward is sparser and harder than anything rewarded here; caveat 2 of
  `plan/P12-rl/caveats.md` (reward budget) has no analogue in this paper.
- Scale: 7B-class open dLLMs, general text/code tasks — none of it is a number for a 47M
  encoder-decoder prover.

Quotes re-derive with: `pdftotext -q references/pdf/2512.09106.pdf - | grep -n '<phrase>'`.
