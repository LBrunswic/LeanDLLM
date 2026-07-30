# wu2021int — INT: An Inequality Benchmark for Evaluating Generalization in Theorem Proving

Yuhuai Wu, Albert Qiaochu Jiang, Jimmy Ba, Roger Grosse · ICLR 2021 · arXiv:2007.02924
`pdf/2007.02924.pdf`

## Substantiates
- **whitepaper §11 phase P5** — "a forward-saturation generator (à la INT …) … it manufactures
  (TARGET, sufficient BASE, proof) triples with sufficiency free by construction, in unbounded
  quantity."

## Verified quotes
> "INT is based on a theorem generator, which provides theoretically infinite [data]" — abstract

> "It can generate a theoretically unlimited number of theorems and proofs in the domain of algebraic
> equalities and inequalities." — §1

> "Synthetic datasets that rely on procedural generation provide a potentially unlimited amount of
> data." — §1

Also provides knobs to measure **6 distinct types of generalization** — directly useful for SCMD's
§9 robustness curves.

## Caveats
- INT's domain is **algebraic equalities and inequalities**, not mathlib-scale dependent type theory.
  "Unbounded quantity" is real but the distribution is narrow; training a 372M model predominantly on
  INT-like synthetic data risks a model that generalises to synthetic structure, not to mathlib. The
  whitepaper is right to gate this behind P3.
- INT generates forward from axioms, so its `BASE` is sufficient **by construction** — which also
  means it never exercises the *distractor discrimination* skill §7.1 says is the whole experiment.
  Synthetic data would need distractors layered on separately.
