# mohamed2025leansmt — lean-smt: An SMT tactic for discharging proof goals in Lean

Abdalrhman Mohamed, Harun Khan, Yicheng Qian, Clark Barrett (Stanford University), Andrew Reynolds,
Cesare Tinelli (University of Iowa), Tomaz Mascarenhas, Haniel Barbosa (UFMG)
CAV 2025 · arXiv:2505.15796 · fetched 2026-08-17 · `pdf/2505.15796.pdf`

## Substantiates

- **The ambient-reach question, from the tooling side.** SCMD measured that a *zero-parameter*
  policy — emit one tactic word — closes **53 of 200** held-out targets (0.2650, GAP-M7-007),
  because a one-word tactic is admissible by construction and reaches mathlib's 97,393-lemma default
  simp set without occupying a `BASE` slot. lean-smt is that phenomenon industrialised: a tactic
  that translates a Lean goal to SMT, calls a proof-producing solver, and **reconstructs the SMT
  proof into a native Lean proof**. Every such tactic added to the ambient theory raises the floor
  SCMD's model must beat, and the dossier's job is to say so before anyone treats new automation as
  free.
- **Proof reconstruction is the mechanism that matters here, and it is the same one C3 needs.** The
  paper's emphasis is not "call a solver" but "turn the solver's certificate back into a checked
  Lean proof" — a structured object mapped into Lean's own terms. §6's repair loop needs the inverse
  direction: turn Lean's *failure* into a structured object the model can act on, which is
  GAP-M7-003 (the `Verdict` carries no error position and no tactic spans).
- **Its trusted-base framing is directly relevant to `AMBIENT_V1`.** SCMD's `verified` is
  `admissible ∧ closed ∧ axioms_ok`, and the allowed axiom set is data with a frozen digest
  (`0d7206a64be4000c`). A reconstructing tactic is precisely a tool designed so the trusted base does
  *not* grow — the same discipline, arrived at independently.

## Verified quotes

The Sledgehammer lineage and the contribution, abstract:

> "Sledgehammer tactic in Isabelle/HOL. A key aspect of Sledgehammer is the use of proof-producing SMT solvers to prove a translated proof goal and the reconstruction of the resulting proof into valid justifications for the original goal. We present lean-smt, a tactic providing this functionality in Lean." — abstract

> "We detail how the tactic converts Lean goals into SMT problems and, more importantly, how it reconstructs SMT proofs into native Lean proofs." — abstract

The evaluation and the trusted base, abstract:

> "We evaluate the tactic on established benchmarks used to evaluate Sledgehammer's SMT integration, with promising results. We also evaluate lean-smt as a standalone proof checker for proofs of SMT-LIB problems. We show that lean-smt offers a smaller trusted" — abstract

What a tactic is, §1 — the definition SCMD's `AMBIENT_V1` classification argues over:

> "Automation is generally achieved via tactics, proof-producing algorithms, traditionally written in a special-purpose language, that discharge proof obligations for certain classes of subgoals, often by simulating common proof techniques, such as case analysis or induction." — §1

## Caveats

- **Scale and setting: CAV 2025, SMT-LIB and Sledgehammer-derived benchmarks.** SMT's fragment is
  quantifier-light first-order-plus-theories; mathlib's theorems are mostly outside it, so the
  ambient-reach effect on *SCMD's* held-out targets is unmeasured and could be small.
- **Adding it to `AMBIENT_V1` would move every downstream number.** The digest is frozen by test,
  `ambient_version_of` supplies 2 for any widening, and R1's deps-removed floor (0.907582) plus
  every pass@k figure are measured against the current set. This entry is filed as a *hazard to
  price*, not as a proposal.
- **It is not in the pinned mathlib.** SCMD's ambient theory is whatever `fabf563a` at v4.31.0
  provides; a tactic from an external package is a corpus-and-ambient change, not a tactic the model
  could learn to emit today.
- **Related work already in the library**: `clune2024duper` (superposition for dependent type theory)
  and `qian2025leanauto` (the Lean↔ATP interface) are the two neighbouring entries, both read at the
  S7b substrate fork; this is the SMT member of the same family.
