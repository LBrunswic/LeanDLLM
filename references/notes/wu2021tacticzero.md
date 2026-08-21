# wu2021tacticzero — TacticZero: Learning to Prove Theorems from Scratch with Deep Reinforcement Learning

Minchao Wu, Michael Norrish, Christian Walder, Amir Dezfouli (Australian National University; CSIRO
Data61)
NeurIPS 2021 · arXiv:2102.09756 · fetched 2026-08-17 · `pdf/2102.09756.pdf`

## Substantiates

- **The end-to-end version of the action space: proof-search strategy *and* tactic-and-argument
  prediction learned together**, with ITP formulated as an MDP whose state is a set of potential
  derivation paths. That last detail is the one worth carrying — the state is not a single goal but
  a *set of paths*, which is the combinatorial object the maintainer's phrasing points at and which
  neither SCMD's encoder nor its decoder represents.
- **It is the closest ITP precedent for what P12 is building.** SCMD's P12 formulates the *denoising
  policy* as the learnable object with Lean's verifiable reward (`[S23]` green: env parity 1.0,
  reward-oracle agreement 1.0). TacticZero formulates the *proof search* as the learnable object.
  Same reward source, different action space — and the dossier should say which one SCMD is choosing
  rather than letting the two blur.
- **Its "from scratch" framing bounds the claim that structured actions need supervision.** No human
  tactic traces are required; the structure comes from the environment. SCMD's corpus *is* human
  traces (gold proofs from mathlib), so this is the arm that shows the alternative exists and costs
  a search loop.

## Verified quotes

The contribution and the MDP, abstract:

> "reinforcement learning. The proposed framework is able to learn proof search strategies as well as tactic and arguments prediction in an end-to-end manner. We formulate the process of ITP as a Markov decision process (MDP) in which each state represents a set of potential derivation paths. This structure allows us to" — abstract

What ITP is, §1 — the definition of a tactic that SCMD's `AMBIENT_V1` classification argues about:

> "Interactive theorem-proving (ITP) is the process of humans interacting with a computer system to develop formal proofs of mathematical theorems. In ITP, a human user can define mathematical objects, and then guide the computer to prove theorems about them using commands called tactics." — §1

> "Tactics are programs that embody high-level proof strategies such as simplification and induction." — §1

## Caveats

- **Scale and setting: HOL4, NeurIPS 2021, reinforcement learning inside an interaction loop with no
  human proof supervision.** Small by any current standard; the absolute results transfer to
  nothing.
- **A search loop is not a sampler.** SCMD emits a whole proof by denoising and scores it with
  pass@k; there is no backtracking, no derivation path, and no state to be in. Reading the MDP
  formulation across requires deciding what SCMD's state *is*, which P12 answered for the *sampler*
  (`scmd/rl/`) and nobody has answered for the proof.
- **"From scratch" also means no premise-selection component**, so it says nothing about the
  premise-representation half of lane C.
- **Archived as the RL corner of the action-space cluster**, alongside `bansal2019holist` (the
  action space) and `yang2019astactic` (the grammar), so the dossier can present the three as one
  design space rather than three unrelated systems.
