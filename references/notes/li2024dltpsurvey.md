# li2024dltpsurvey — A Survey on Deep Learning for Theorem Proving

Zhaoyu Li, Jialiang Sun, Logan Murphy, Qidong Su, Zenan Li, Xian Zhang, Kaiyu Yang, Xujie Si
(University of Toronto; Nanjing University; Microsoft Research Asia; Meta FAIR; CIFAR AI Chair)
COLM 2024 · arXiv:2404.09939 · fetched 2026-08-17 · `pdf/2404.09939.pdf`

## Substantiates

- **The outside map of lane I.2, written by a different community from `blaauwbroek2024lgarsurvey`
  and reaching the same ordering.** Its premise-selection section traces the arc from binary
  classification with CNNs/RNNs, through better feature representations and Transformers, to
  tree-structured networks and GNNs — and it names exactly the three papers this tier archives as
  the structural line: FormulaNet, Olšák et al., Paliwal et al. Two independent surveys converging
  on the same three entries is the strongest available evidence that lane I.2 is complete rather
  than curated to taste.
- **It states premise selection in the form SCMD's `BASE` construction inverts.** The survey's
  definition is retrieval from a large collection; SCMD *presents* a sufficient set and asks for
  selection and arrangement within it, which is claim **C1**. The review uses this definition to say
  precisely what SCMD's task is not, and therefore which of this lane's metrics do not apply.
- **It is the entry that puts a dependency graph over the library on the map** as a distinct
  approach from a graph over a single formula — a distinction the review needs, because
  `blaauwbroek2024graph2tac`'s hierarchical embeddings are the former and SCMD's signature encoding
  is the latter.

## Verified quotes

The task definition, §3.2:

> "Given a large collection of previously proven lemmas, premise selection is to retrieve the helpful lemmas that can contribute to a successful proof. It is an enduring challenge in both mathematical research and ATP/ITP systems" — §3.2

The arc, §3.2:

> "model premise selection as a binary classification task, embedding theorems and premises with a variety of neural networks including convolutional neural networks (CNNs), recurrent neural networks" — §3.2

> "frameworks by using a better representation of features or more sophisticated architectures like Wavenet" — §3.2

The structural line, §3.2 — naming this tier's three I.2 anchors:

> "parses formal statements into trees or graphs and leverages tree-structured neural networks" — §3.2

> "proposes a graph embedding method that preserves the information of edge ordering." — §3.2

> "introduces a GNN framework that captures several logical invariances in FOL formulas. Paliwal et al. (2020) conducts comprehensive experiments to evaluate various designs for the graph representations of formulas in HOL" — §3.2

And the library-level graph as a separate thing:

> "construct a dependency graph over a large" — §3.2

The survey's own scope, abstract:

> "across various tasks such as autoformalization, premise selection, proofstep generation, and proof search; (ii) an extensive summary of curated datasets and strategies for synthetic data generation" — abstract

## Caveats

- **A survey, so nothing in it is a primary measurement**; every figure belongs to a cited work, and
  this tier archives the primaries for the three it names.
- **Its centre of gravity is LLM-based proving as of early 2024** — autoformalization, proofstep
  generation with language models, proof search. The graph-representation lane is one subsection,
  and the survey does not adjudicate between the designs it lists.
- **It has nothing on tokenization.** The word does not appear in its premise-selection treatment,
  which is itself informative: the ITP community's structural representations feed GNNs, and the
  question of turning one into *tokens for a sequence model* is not asked here. That gap is why
  lane I.3 exists in this tier and why the review's candidate menu has to bridge two literatures
  that do not cite each other.
- **Published COLM 2024, so it predates nothing in this tier except the 2026 entries** — but it also
  predates SCMD's own problem statement, and no part of it addresses a presented-and-sufficient
  `BASE` set.
