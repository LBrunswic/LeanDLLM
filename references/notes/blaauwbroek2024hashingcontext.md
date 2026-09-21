# blaauwbroek2024hashingcontext — Hashing Modulo Context-Sensitive α-Equivalence

Lasse Blaauwbroek, Miroslav Olšák (Institut des Hautes Études Scientifiques, France),
Herman Geuvers (Radboud University, The Netherlands)
PLDI 2024 / Proc. ACM Program. Lang. · arXiv:2401.02948 · fetched 2026-08-17 ·
`pdf/2401.02948.pdf`

## Substantiates

- **The paper that makes the user's premise formal: a typed λ-term *is* a labelled graph, and the
  right equality on it is bisimulation.** Context-sensitive α-equivalence of two open subterms
  coincides exactly with bisimulation equivalence when λ-terms are read as graphs. That is not an
  analogy — it is a theorem, and it is the load-bearing sentence of this entire tier. Everything the
  graph-learning literature says about labelled graphs (`shervashidze2011wl`'s refinement,
  `xu2018gin`'s bound, `narayanan2017graph2vec`'s tokens) applies to Lean `Expr`s *because of this
  result*, and without it the transfer would be hand-waving.
- **It supplies the canonical hash candidate C5 needs, at a cost SCMD can pay.** `O(n log n)`,
  and subterms receive the same hash **if and only if** they are context-sensitive α-equivalent —
  an iff, not a one-sided guarantee. This is the construction behind
  `blaauwbroek2024tacticianweb`'s mono-graph and `blaauwbroek2024graph2tac`'s sharing, and the
  abstract says so: the algorithm was employed to build exactly that Coq graph.
- **It names the failure mode of the naive fix, which is the one Lean users reach for first.** Free
  variables are the problem, and the Barendregt convention does not solve it — depending on how you
  apply it you equate too few subterms or too many. `maziarz2021hashingalpha` establishes
  separately that de Bruijn indexing does not solve it either. Lean's `Expr` uses de Bruijn indices
  for bound variables, so a reader could reasonably assume SCMD gets α-invariance for free; for
  *closed* terms it largely does, and for the *subterms in context* that a depth-*k* code slices out
  it does not. That correction is the most practically useful thing in this note.

## Verified quotes

The problem, abstract:

> "However, due to the primitive treatment of free variables, this notion falls short when comparing subterms occurring within a larger context. Depending on the usage of the Barendregt convention (choosing different variable names for all involved binders), it will equate either too few or too many subterms." — abstract

**The graph result**, abstract:

> "We introduce a formal notion of context-sensitive" — abstract

> "equivalence, where two open terms can be compared within a context that resolves their free variables. We show that this equivalence coincides exactly with the notion of bisimulation equivalence." — abstract

The algorithm and its bound, abstract:

> "runtime hashing scheme that identifies" — abstract

> "terms modulo context-sensitive" — abstract

> "equivalence, generalizing over traditional bisimulation partitioning algorithms and improving upon a previously established" — abstract

The application — which is `blaauwbroek2024tacticianweb`'s dataset:

> "We have employed the algorithm to obtain a large-scale, densely packed, interconnected graph of mathematical knowledge from the Coq proof assistant for machine learning purposes." — abstract

The iff, §1:

> "time hashing algorithm that respects this equivalence, in the sense that sub-terms receive the same hash if and only if they are context-sensitive" — §1

Why it matters for de-duplication at library scale, §1:

> "has particular importance in case one wants to semantically compare and de-duplicate the subterms of huge" — §1

## Caveats

- **Scale and setting: programming-language theory, λ-calculus, PLDI 2024.** The empirical content is
  algorithmic complexity and a Coq dataset build; there is no learning experiment and no downstream
  metric.
- **Coq's terms, not Lean's.** Lean `Expr` adds `mdata`, metavariables, universe-polymorphic
  constants, `letE` and instance arguments. The bisimulation result is about λ-terms and would need
  re-establishing over Lean's actual constructor set — a real but bounded piece of work, and the
  honest cost line for candidate C5.
- **A canonical hash is the *lossless* end of the axis, which is the wrong end for retrieval.**
  Same warning as `blaauwbroek2024tacticianweb`: an iff-hash gives no similarity gradient. Its use
  to SCMD is as the *sharing primitive inside* a depth-*k* code — it tells you which subterms are the
  same node so the refinement can share them — not as the code itself.
- **`maziarz2021hashingalpha` is the predecessor and is archived beside it**; this paper improves
  its bound from `O(n log² n)` and generalises the equivalence. Cite the successor for the
  bisimulation result and the predecessor for the de Bruijn argument.
