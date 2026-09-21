# rowney2026dslean — DSLean: A Framework for Type-Correct Interoperability Between Lean 4 and External DSLs

Tate Rowney, Riyaz Ahuja, Jeremy Avigad, Sean Welleck (Carnegie Mellon University)
FMCAD 2026 · arXiv:2602.18657 · fetched 2026-08-17 · `pdf/2602.18657.pdf`

## Substantiates

- **The framework for the translation SCMD performs by hand, in both directions.** DSLean does
  **bidirectional** translation between Lean expressions and an external syntax, requiring only a
  specification of the external language and its Lean equivalents, and abstracting away the
  meta-level implementation. SCMD's M1 is full of exactly that chore written by hand:
  `hypo.py`'s five-rung pretty-printer ladder rendering a premise into a parseable binder type
  (0.992639 over 110,181, each rung defeq-verified), `verify.py`'s stage-1 lexer re-deriving
  admissibility from atoms, `tactics.py`'s span reconstruction, and the `DumpEnvNames` /
  `DumpModuleDecls` CoreM snippets.
- **It bears directly on the seam round 1 named as the Layer 3→4 problem**: `ppExpr` prints for a
  reader, not for a parser, which is why S7b needed a *ladder* and why `pp.fullNames` changed
  nothing. A framework whose contract is *type-correct* round-tripping between `Expr` and an
  external syntax is the principled version of that ladder — and if lane B ever needs a Lean tactic
  grammar (the B3 feasibility question), a specification-driven Lean↔external-syntax bridge is
  where such a specification would live.
- **Its demonstrated use is three new automation tactics wrapping external solvers**, which puts it
  in the same ambient-reach hazard class as `mohamed2025leansmt`: every such tactic that lands in
  the pinned mathlib raises the zero-parameter floor SCMD's model must beat.

## Verified quotes

The problem and the framework, abstract:

> "Domain-specific languages (DSLs) mediate interactions between interactive proof assistants and external automation, but translating between the prover's internal representation and such DSLs is a tedious engineering chore. To simplify this task, we present DSLean, a framework for bidirectional translation between expressions in the Lean proof assistant and external syntax." — abstract

The contract, abstract:

> "DSLean requires only a specification of an external language and its Lean equivalents, abstracting away meta-level implementation details." — abstract

The demonstration, abstract:

> "We demonstrate DSLean's capabilities by implementing three new automation tactics, providing access to external solvers for interval arithmetic, ordinary differential" — abstract

## Caveats

- **Scale and setting: FMCAD 2026, a framework paper demonstrated on three solver-backed tactics.**
  No machine learning, no corpus extraction, and no evaluation SCMD could quote.
- **Its direction is Lean → external DSL → Lean.** SCMD's problem is Lean → *tokens* → Lean, where
  the middle language is a learned alphabet with a layout codec and 16,384 tokens, not a DSL with a
  declared grammar. The transfer is the *specification-driven* discipline, not the framework.
- **"Type-correct" is a Lean-side guarantee about the round trip**, not about what a model emits
  between the two ends. Nothing here constrains a generator.
- **Same group as `hu2024minictx` and `cmu-l3/ntp-toolkit`** (Tier D), so treat CMU's Lean-ML
  tooling as one line rather than as independent corroboration.
