# wang2020generatetheorems — Learning to Prove Theorems by Learning to Generate Theorems

Mingzhe Wang, Jia Deng (Princeton University)
NeurIPS 2020 · arXiv:2002.07019 · fetched 2026-08-17 · `pdf/2002.07019.pdf`

## Substantiates

- **The construction that makes the *proof DAG* a generative object rather than a static one.**
  MetaGen's generator produces new theorems *and their proofs* by repeatedly applying inference
  rules to existing theorems and combining the results — that is, it walks the derivation DAG
  forward, and the walk *is* the proof. SCMD manufactures training instances by taking a mathlib
  theorem and its source-level dependencies; it never builds a derivation, and the proof it trains
  on is a token sequence with no recorded internal structure.
- **It is the closest published relative of the project's own parked P5 synthetic-generator work.**
  `references/SOLUTIONS.md:83` records `wu2025alchemy` as the archived precedent and P5 as gated on
  P3; MetaGen is the other member of that family and the one whose objects are *proofs* rather than
  mutated statements. The dossier files it as the generation-side answer to "what would it mean to
  represent the proof's structure": if you can generate along the DAG, you have the DAG.
- **Its scale is the honest bound**: Metamath, where an inference step is a single substitution into
  a schematic statement. Lean tactics are programs, so a step is not a rule application, and the
  transfer costs exactly the gap between those two notions of step.

## Verified quotes

The proposal and the result, abstract:

> "limitation, we propose to learn a neural generator that automatically synthesizes theorems and proofs for the purpose of training a theorem prover. Experiments on real-world tasks demonstrate that synthetic data from our approach improves the" — abstract

The system, §1:

> "a generator that automatically synthesizes new theorems and their proofs, which serve to augment human-written data for training the prover." — §1

**The derivation walk**, §1:

> "To generate a new theorem and its proof, the generator performs a sequence of symbol manipulations, similar to a prover. It repeatedly applies inference rules on a set of existing theorems and combines" — §1

## Caveats

- **Scale and setting: Metamath, NeurIPS 2020.** Metamath's inference step is substitution into a
  schematic axiom — the simplest possible notion of a proof step. Lean's tactics are arbitrary
  metaprograms that can close many goals at once, so "apply an inference rule" has no direct
  analogue and the derivation DAG SCMD would build is a different object.
- **The evaluation is data augmentation for a prover**, not a representation study. It shows
  synthetic proofs help; it does not show that representing proof structure helps, which is the
  claim lane C is examining.
- **SCMD's own version of this axis is parked, and for a stated reason** — P5 is gated on P3, and
  `wu2025alchemy` was already read and re-read as `paraphrase`'s precedent rather than as a
  generator to build. This entry does not reopen that decision; it supplies the second data point.
- **Nothing here touches the encoder.** For the representation half of lane C the entries are
  `kogkalidis2024quill`, `bauer2023mlfmf` and Tier I's lane I.2.
