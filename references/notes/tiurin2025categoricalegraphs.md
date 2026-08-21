# tiurin2025categoricalegraphs — Categorical E-Graphs for Lambda Calculi

Aleksei Tiurin (University of Birmingham), Dan R. Ghica (University of Birmingham), Nick Hu
(University of Birmingham and Huawei Central Software Institute)
2025 · arXiv:2505.00807 · fetched 2026-08-17 · `pdf/2505.00807.pdf`

## Substantiates

- **The second, independent attack on the same open problem, and the one that says the problem was
  real.** Two separate 2025 papers — this and `schneider2025slottedegraphs` — exist because e-graphs
  *lacked native support for variable binding*, which limited them to languages without binders.
  That two groups converged on it in the same year is the evidence that "put a lambda term in an
  e-graph" was genuinely unsolved rather than merely unattempted, which is the thing the dossier
  needs to know before pricing candidate C4.
- **It is explicitly designed for lambda calculi and explicitly compares itself to slots**, so the
  two entries together give the design space rather than one point in it. The construction is
  categorical — e-graphs as string diagrams in symmetric monoidal semilattice-enriched categories
  with a monoidal closed structure — realised concretely as **hierarchical hypergraphs** with a
  double-pushout rewriting system, and the equivalence between term rewriting and DPO rewriting is
  established rather than assumed.
- **The hierarchical-hypergraph realisation is the interesting part for SCMD.** Round 1's lane I.2
  found that `olsak2019property` and `jakubuv2020enigmaanon`'s neural arm both use *hypergraphs* to
  represent clauses. A hierarchical hypergraph is the same family with nesting for binders, which
  makes it the natural common object between the search structure (this paper) and the learned
  representation (Tier I's lane I.2) — a bridge nobody has built and which the dossier records as
  such.

## Verified quotes

The problem and the approach, abstract:

> "data structures called equality graphs (e-graphs). Despite their numerous advantages, until recently e-graphs lacked native support for variable binding, limiting their applicability to programming languages. We propose to address this problem from a categorical perspective by extending the interpretation of e-graphs as string diagrams" — abstract

The concrete realisation, abstract:

> "We further define a concrete representation using hierarchical hypergraphs, and introduce a corresponding double-pushout" — abstract

> "rewriting system. Finally, we establish the equivalence between term rewriting and DPO rewriting, with the combinatorial model inherently absorbing the equations of the symmetric monoidal" — abstract

The positioning against slots, abstract:

> "Our approach, specifically designed for lambda calculi, is compared and contrasted with slotted e-graphs" — abstract

> "an alternative method for incorporating variable binding within e-graphs." — abstract

What e-graphs are for, §1 — and the phase-ordering property that makes them a search structure:

> "an efficient data structure for non-destructive rewriting, incorporating equivalence representation, used in automated theorem proving, compiler optimisation, and program analysis. They mitigate the phase-ordering problem of term rewriting" — §1

## Caveats

- **Scale and setting: a theory paper, 2025, with no implementation benchmark reported in the
  abstract and no learning component.** Its contribution is a semantics and a correspondence
  theorem. `willsey2020egg` is the engineering entry and `schneider2025slottedegraphs` the
  implemented alternative; this is the one that says what the object *is*.
- **Lambda calculi, not dependent type theory.** Same limit as the slotted paper: Lean's binders
  carry dependent types, implicit/instance binder info and universe levels. A monoidal closed
  structure models simply-typed abstraction; nothing here claims to model `Π`-types.
- **"Until recently e-graphs lacked native support for variable binding" is the load-bearing
  historical claim** and the review uses it that way — as evidence that this capability is new,
  therefore that no mature Lean-side tooling exists, therefore that candidate C4 is a build rather
  than an adoption.
- **Do not quote a performance number from this paper**; it does not report one in a form comparable
  to anything SCMD measures.
