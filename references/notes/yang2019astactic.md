# yang2019astactic — Learning to Prove Theorems via Interacting with Proof Assistants

Kaiyu Yang, Jia Deng (Princeton University)
ICML 2019 · arXiv:1905.09381 · fetched 2026-08-17 · `pdf/1905.09381.pdf`

## Substantiates

- **The direct ITP precedent for the maintainer's "the tokenization should help guide the
  combinatorics": ASTactic generates tactics as *programs in the form of abstract syntax trees*,
  under a context-free grammar fixed at training and test time.** Where earlier systems pick from a
  fixed tactic set, ASTactic *constructs* a tactic — head plus arguments — inside a grammar, so a
  syntactically impossible tactic is not merely unlikely, it is unreachable. SCMD's decoder emits
  raw `ms16k` source tokens into a flat `Ly = 384` sequence and can, and does, produce Lean that
  does not parse — measured at **3.15–3.86× the matched AR arm's rate** (`plan/TO-PLAN.md:455`),
  recorded there as the largest identified cause of the pilot's pass@1 deficit.
- **It is the bridge between this tier's lane B and lane C.** Grammar-constrained *decoding* (lane
  B) enforces legality at sampling time over an unchanged output alphabet; a grammar *action space*
  (this) changes what the model emits at all. They are two answers to one problem and the dossier
  must present them as alternatives rather than as a stack.
- **CoqGym is the dataset shape SCMD's corpus is not.** 71K human proofs from 123 projects, with an
  environment in which an agent starts from *a set of premises and a goal* and issues a sequence of
  tactics — which is SCMD's `BASE` + `TARGET` framing, arrived at from the interactive side. The
  difference is that SCMD generates the whole proof at once by denoising, so the "sequence of
  tactics" is a *sample*, not an interaction.

## Verified quotes

The contribution, abstract:

> "we study the problem of using machine learning to automate the interaction with proof assistants. We construct CoqGym, a large-scale dataset and learning environment containing 71K human-written proofs from 123 projects developed with the Coq proof assistant." — abstract

**The grammar action space**, abstract:

> "We develop ASTactic, a deep learning-based model that generates tactics as programs in the form of abstract syntax trees (ASTs). Experiments show that ASTactic trained on CoqGym can generate effective tactics and can be used to prove new theorems not previously provable by automated methods." — abstract

The environment, §3 — the premises-and-goal framing:

> "The agent starts with a set of premises and a goal (theorem) to prove; it interacts with the proof assistant by issuing a sequence of tactics." — §3

The dataset, §3:

> "We construct CoqGym, a dataset and learning environment for theorem proving in proof assistants. It includes 71K human-written proofs from 123 open-source software projects in the Coq proof assistant" — §3

## Caveats

- **Scale and setting: Coq, 2019, an RNN-based decoder over a hand-written CFG for a restricted
  tactic language.** The absolute proving rates are low by 2026 standards and transfer to nothing;
  cite the *mechanism*.
- **The grammar is for a restricted tactic sublanguage that the authors chose**, not for Coq. That
  is the same restriction lane B's B3 question asks about for Lean, and this paper is evidence the
  restriction is workable rather than evidence that a full grammar is available. Lean 4's parser is
  Pratt-based with a mutable token table, so a *full* Lean grammar does not exist as a static
  object; a tactic-block sublanguage might.
- **One tactic at a time, autoregressively, inside an interaction loop.** SCMD emits a whole proof
  by parallel denoising with a pointer head over `K` slots. A tree-structured decoder is a different
  architecture, not a decoding-time option, and adopting it would touch `scmd/model/` and every
  invariance and resume guarantee attached to it.
- **A grammar action space fixes syntax, not admissibility.** SCMD's `verified` is
  `admissible ∧ closed ∧ axioms_ok`; a well-formed tactic that cites a premise outside `BASE ∪ A` is
  still refused by stage 1. Nothing here addresses that conjunct.
