# wang2025kimina — Kimina-Prover Preview: Towards Large Formal Reasoning Models with Reinforcement Learning

Haiming Wang, Mert Unsal, Xiaohan Lin, Mantas Baksys, Junqi Liu, Marco Dos Santos, et al. (Numina &
Kimi Team; the PDF byline is the team name, the arXiv listing carries the individual authors) ·
arXiv:2504.11354 (technical report) · fetched 2026-12-23 · `pdf/2504.11354.pdf`

## Substantiates
- **`doc/tokens-per-parameter-literature-2026-12.md`, practice section, Lean provers.** A 72B
  prover built by RL from a general base (Qwen2.5-72B) with a ~20K-example Lean SFT cold start, and
  1.5B/7B distillates. Like `lin2025goedelv2`, it is not a Lean-pretrained model, and it says
  in its own words why: formal Lean 4 is under-represented in pretraining corpora.

## Verified quotes

> "Trained with a large-scale reinforcement learning pipeline from Qwen2.5-72B, Kimina-Prover
> demonstrates strong performance in Lean 4 proof generation" — Abstract

> "We open source distilled versions with 1.5B and 7B parameters of Kimina-Prover" — Abstract

> "We then ask Claude 3.7 Sonnet (Anthropic 2025) to synthesize a thinking block output combining the
> the informal and formal proofs to synthesize a mini-SFT dataset of around 20K examples" — §2.2,
> cold start (the doubled article is in the paper)

> "In practice, our RL training is conducted starting from Qwen2.5-72B (Qwen-Team 2024)." — §2.3

> "We train our 1.5B and 7B models by rolling out data from the Kimina-Prover-Preview model with 72B
> parameters and performing SFT, initializing from Qwen2.5-Math-1.5B-Instruct and
> Qwen2.5-Math-7B-Instruct, respectively. We use packing and cosine learning rate scheduling with lr
> = 2 × 10−5 for 3 epochs." — §3.1, distillation

> "This turbulent but ultimately successful trend highlights how formal reasoning can still scale
> effectively, even without vast pretraining corpora." — §3.2.4

> "Prior to these LLMs' knowledge cutoff dates, Lean 3 dominated online repositories and
> documentation, while Lean 4—with its substantial syntax differences—remained relatively new and
> underrepresented." — Appendix C.2

**What is not stated:** any Lean token count, the size of the RL prompt set in tokens, or any Lean
pretraining.

## Caveats
- **Scale line:** 72B (RL), 1.5B/7B (SFT distillation, 3 epochs); Lean data at post-training scale
  (~20K cold-start examples plus an RL prompt set).
- The "Lean 4 underrepresented" sentence is the authors' attribution of other models' Lean 3 output
  to pretraining data, not a measurement of corpus composition.
- Technical report ("Preview"), unrefereed at fetch.
