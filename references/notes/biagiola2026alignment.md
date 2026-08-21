# biagiola2026alignment — The Alignment Problem in Constrained Code Generation

Matteo Biagiola, Jahrim Gabriele Cesario, Luca Di Grazia (University of St. Gallen and Università
della Svizzera italiana)
2026 · arXiv:2606.21619 · fetched 2026-08-17 · `pdf/2606.21619.pdf`

## Substantiates

- **The finding that could kill lane B for SCMD, and it must be read before anything is built.**
  When the constrainer is **incomplete** — rejecting programs that are in fact valid — *unconstrained
  decoding significantly outperforms constrained decoding on functional correctness*. The mechanism
  is named: incompleteness pushes the model into low-probability regions of the program space, so
  generation frequently times out. This is the precise failure mode a **Lean sublanguage grammar**
  would have, because Lean's grammar is extensible and any static approximation is incomplete by
  construction. Lane B's candidates are not safe-by-default; an incomplete constrainer is worse than
  none.
- **Its second number reframes the whole lane's value.** Only about **6% of compilation errors in
  generated TypeScript are purely syntactic** — the rest are type errors and other semantic
  failures. SCMD's analogue is `verified = admissible ∧ closed ∧ axioms_ok`: a syntax constrainer
  addresses parse failures only, and the pilot's audit attributes the 3.15–3.86× parse-failure ratio
  to SCMD but has never decomposed how much of the *remaining* pass@1 gap is syntactic. That
  decomposition is the measurement the dossier should demand before any constrainer is built.
- **It names the three-way alignment that has to hold**: constrainer, language model, and target
  specification language. SCMD's version has a fourth party — the pointer head over `[vocab;
  pointer]` — which no paper in this lane models at all.

## Verified quotes

The problem, abstract:

> "or type errors that result in compilation failures. Constrained decoding has been proposed as a solution to mitigate compilation errors by construction, improving functional correctness as a byproduct." — abstract

> "However, previous works overlook a critical aspect of constrained decoding: the alignment between constrainer (e.g., types), language model and the target specification language (e.g., TypeScript). Misalignment is caused by the constrainer being incomplete" — abstract

**The result**, abstract:

> "target languages, two constrainers, enforcing types and syntax during decoding, and we study how language models react to varying levels of incompleteness. On three benchmarks, when the constrainer is incomplete, unconstrained decoding significantly outperforms constrained decoding in terms of functional correctness." — abstract

> "Incompleteness pushes the model into low-probability regions of the program space, causing the generation to frequently time out," — abstract

The contribution, abstract:

> "effects of misalignment in constrained decoding, and provide quantitative insights on how to design constrainers that are beneficial for code generation systems with formal guarantees." — abstract

**How much of the problem syntax actually is**, §1:

> "failures dominate these errors" — §1

> "Indeed, only about 6% of compilation errors in generated TypeScript code are purely syntactic," — §1

## Caveats

- **Scale and setting: 2026 preprint, TypeScript and two other target languages, autoregressive
  models, three benchmarks.** The 6% figure is TypeScript-specific and says nothing directly about
  Lean, where the analogous decomposition has never been run.
- **The constrainers studied are type and syntax constrainers for AR decoding.** The diffusion
  entries in this lane (`muendler2025constraineddiffusion`, `dang2026automatadiffusion`,
  `jin2026epic`, `zhang2026lookahead`) are not evaluated here, and none of them reports an
  incompleteness study. That absence is the dossier's finding: the lane's newest work has not been
  audited by the lane's sharpest critic.
- **"Timing out" is a symptom of their generation budget.** SCMD's failure under a low-probability
  push would look different — degenerate proofs, more `<pad>` pathology (GAP-M3-005), or a pass@k
  collapse — so the *mechanism* transfers and the *symptom* does not.
- **Read beside `park2024grammaraligned`**: that paper shows constraining distorts the
  distribution even when the constrainer is *correct*; this shows what happens when it is not. The
  two together are the case for measuring pass@1 **and** pass@32 with and without any constrainer
  before adopting one.
