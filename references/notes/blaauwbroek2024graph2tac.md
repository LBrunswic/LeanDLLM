# blaauwbroek2024graph2tac — Graph2Tac: Online Representation Learning of Formal Math Concepts

Lasse Blaauwbroek, Miroslav Olšák, Jason Rute, Fidel Ivan Schaposnik Massolo, Jelle Piepenbrock,
Vasily Pestun (IHES; University of Cambridge; IBM Research; Radboud University)
ICML 2024 · arXiv:2401.02949 · fetched 2026-08-17 · `pdf/2401.02949.pdf`

## Substantiates

- **The closest system in the literature to what SCMD is building, on the representation axis.** It
  is a dependent-type-theory proof assistant (Coq), a faithful graph encoding of terms, a
  name-independent representation, and a premise/argument selection problem over a library whose
  definitions the model must handle *without having seen them*. That last property is SCMD's
  `novel_premises` split, and Graph2Tac is the paper that treats it as the primary problem rather
  than a held-out slice.
- **Hierarchical definition embeddings are the mechanism SCMD's `BASE` slots do not have.** A
  definition's representation depends on the graph of that definition *and* on the representations
  of the definitions it is built from. SCMD encodes each premise slot independently, from its own
  rendered type, with no channel by which `Finset.sum`'s encoding could inform a premise that
  mentions it. The measured value of the definition task here — **17.4% to 26.1%, a 1.5×
  improvement in theorems solved** — is the strongest evidence in this tier that per-premise
  independence is leaving something on the table.
- **It is the anchor for candidate C5's implementation.** The mono-graph encoding shares equal terms
  across the whole library, and the sharing is decided by the graph-hashing construction its
  companion paper `blaauwbroek2024hashingcontext` supplies. That pairing — a faithful graph plus a
  canonical hash that makes equal subterms literally the same node — is the concrete version of what
  `paliwal2019graphrepr` measured as "subexpression sharing".

## Verified quotes

What the model is, abstract:

> "with a novel approach to build hierarchical representations for new definitions." — abstract

> "online definition task realizes a 1.5" — abstract

> "improvement in theorems solved over an offline baseline. The k-NN and Graph2Tac solvers rely on orthogonal online data, making them highly complementary." — abstract

Why online matters — the property SCMD's `novel_premises` split measures, §1:

> "mathematician can grok a new math concept from its definition and perhaps by looking at a few examples. For an AI, this amounts to" — §1

> "online representation learning" — §1

> "It must have a procedure to quickly build new representations for" — §1

The hierarchy, §1:

> "embeddings, we co-train with a definition embedding task" — §1

> "which keeps them aligned. Each calculated embedding is hierarchical, depending not only on the graph of this definition, but the representations of component definitions." — §1

The contributions and the numbers, §1:

> "Section 3.2 introduces a new definition training task for GNNs that improves performance from" — §1

> "Our Graph2Tac model is based on an encoding of Coq's mathematical knowledge as a single interconnected mono-graph (Section 2) that enables calculating hierarchical representations of definitions." — §1

Formal libraries are hierarchical, §1:

> "Formal libraries of mathematics are structured hierarchically." — §1

> "Definitions build on top of each other and lemmas are proven" — §1

## Caveats

- **Scale and setting: Coq, the Tactician platform, a GNN inside an interactive prover, 2024.** The
  model predicts *tactics with arguments* at a proof state; SCMD generates whole proof source by
  masked diffusion from a presented premise set. The tasks touch at premise/argument selection and
  nowhere else.
- **The 1.5× and 1.72× figures are theorems-solved ratios on their benchmark**, incomparable to
  `signature_ranking.json`'s mean rank or to SCMD's pass@k. They bound *whether the mechanism is
  worth building*, not how much it would buy here.
- **The online setting is the paper's point and SCMD does not have it.** Graph2Tac adapts at the
  user's keyboard, to a project it has never seen. SCMD's corpus is frozen at build time and its
  eval pin is fixed. The transferable part is the hierarchical *encoding*, not the online loop.
- **Coq's type theory is not Lean's**, and the paper's graph is defined against Coq's kernel terms.
  A Lean port would be a real M1 pass over `Expr`, which is the cost line the review must state for
  candidate C5 rather than eliding.
