# bansal2019holist — HOList: An Environment for Machine Learning of Higher-Order Theorem Proving

Kshitij Bansal, Sarah M. Loos, Markus N. Rabe, Christian Szegedy, Stewart Wilcox (Google Research)
ICML 2019 · arXiv:1904.03241 · fetched 2026-08-17 · `pdf/1904.03241.pdf`

## Substantiates

- **The paper that fixes the ITP action space as *(tactic, arguments)* — the decomposition the
  maintainer's "combinatorics of tactics and Premises combinations" names.** DeepHOL predicts the
  tactic *and its arguments* that lead to a successful proof, and the arguments are premises. SCMD's
  architecture is the same decomposition realised differently: the pointer head selects premises
  (`vinyals2015pointer`, §5.3) while the vocabulary head emits the tactic word, and R9's
  pointer/vocab logit competition is precisely the tension between the two halves of this action.
  HOList is where that action space was first stated cleanly.
- **It is the environment `paliwal2019graphrepr` (Tier I) runs in**, which makes it the missing
  context for round 1's single controlled representation ablation: the 49.95% / 45.67% / 37.36%
  proofs-closed figures are HOList numbers, and the *task* those representations were serving is
  tactic-and-argument prediction. Round 1 quoted the ablation without the environment; this
  archives it.
- **Its framing of why a benchmark matters** — the LibriSpeech/ImageNet analogy — is the
  counterpoint the dossier needs when it observes that SCMD's targets have a zero-parameter ambient
  floor of 0.2650 (GAP-M7-007). A benchmark whose floor nobody measured is the failure this project
  found in its own; naming that HOList is the genre's reference point is fair to both.

## Verified quotes

What it is, abstract:

> "We present an environment, benchmark, and deep learning driven automated theorem prover for higher-order logic. Higher-order interactive theorem provers enable the formalization of arbitrary mathematical theories and thereby present an interesting, open-ended challenge for deep learning." — abstract

The benchmark's provenance and the prover, abstract:

> "Kepler conjecture, from which we derive a challenging benchmark for automated reasoning. We also present a deep reinforcement learning driven automated theorem prover, DeepHOL, with strong initial results on this" — abstract

**The action space**, §1:

> "the tactic (and its arguments) that leads to a successful proof." — §1

> "Thereby, DeepHOL achieves theorem proving capabilities that are comparable to much more complicated state-of-the-art automated theorem proving systems." — §1

The benchmark argument, §1:

> "Well-defined, large-scale benchmarks were instrumental for" — §1

## Caveats

- **Scale and setting: HOL Light, the Flyspeck development, 2019, an RL-driven prover inside an
  interaction loop.** Simply-typed higher-order logic, 41 tactics, and a proof-search loop; SCMD
  generates a whole proof by denoising with no search.
- **"Strong initial results" is the paper's own qualifier** and the absolute rates are long
  superseded. Cite it for the action space and the environment, never for a number.
- **The argument list is selected from a bounded premise pool per goal**, which is close to SCMD's
  `BASE` of `K` slots and is not the same thing: HOList's pool is retrieved, SCMD's is *presented
  with a sufficiency guarantee*. That guarantee is claim C1 and has no counterpart here.
- **Archived largely as context for `paliwal2019graphrepr`**, whose ablation is the load-bearing
  measurement in this whole tier's lane C.
