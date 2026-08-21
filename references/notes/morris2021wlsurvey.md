# morris2021wlsurvey — Weisfeiler and Leman go Machine Learning: The Story so far

Christopher Morris, Yaron Lipman, Haggai Maron, Bastian Rieck, Nils M. Kriege, Martin Grohe,
Matthias Fey, Karsten Borgwardt
Journal of Machine Learning Research 24 (2023) · arXiv:2112.09992 · fetched 2026-08-17 ·
`pdf/2112.09992.pdf`

## Substantiates

- **The lane's map, and the source of the single most useful criticism of SCMD's current
  encoding.** The survey names the limitation of exactly the class of methods SCMD is using: a
  feature-vector representation that enumerates subgraph classes, compared by *finding exactly
  matching pairs*. A `DiscrTree` key path fed to BM25 is that construction — atoms are subgraph
  names, and BM25 scores exact term overlap. Two premises whose structures are near-misses share no
  atoms at the depth where they differ, and receive no partial credit for being close. That is the
  mechanism behind `signature_ranking.json`'s most awkward number: **signature-alone ranks at
  28,231.34 mean rank against lexical BM25's 8,698.15, more than 3× worse** — while the *hybrid*
  improves monotonically with depth to 7,532.51. Exact-match brittleness explains both halves.
- **It states 1-WL's concrete blind spots**, which is what turns `xu2018gin`'s bound from an
  abstraction into something checkable: triangle counts, cyclic information. It also gives the
  standard lift (k-WL over k-tuples) and its lineage back to `shervashidze2011wl`.
- **It supplies the review's vocabulary.** "Color refinement", "subtree pattern", "feature vector of
  color counts" — these are the terms the graph-learning literature uses for what
  `doc/signature-tokenization.md` calls a depth-truncated key path, and naming the correspondence is
  half the value of this tier.

## Verified quotes

What 1-WL is, §1:

> "or color refinement algorithm is a well-known heuristic for deciding whether two graphs are isomorphic, i.e., exactly match structure-wise." — §1

Its blind spots, §1:

> "easy to see that the algorithm cannot distinguish all non-isomorphic graphs" — §1

> "For example, it cannot distinguish graphs with different triangle counts, see Figure 3, or, in general, cyclic information" — §1

The lift to k-WL, §1:

> "To increase the algorithm's expressive power, it has been generalized from labeling nodes to k-tuples, defined over the set of nodes, leading to a more powerful graph isomorphism heuristic, denoted k-dimensional Weisfeiler" — §1

The kernel, and what it computes, §1:

> "The kernel's idea is to compute the 1-WL for a fixed number of steps, resulting in a color histogram or feature vector of color counts for each graph." — §1

**The limitation that binds on SCMD**, §1:

> "limitation, in particular of the most efficient graph kernels, is that their feature vector representation corresponds to enumerating particular classes of subgraphs, and kernel computation corresponds to finding exactly matching pairs of these subgraphs in two graphs" — §1

And the neural response to it:

> "as a machine learning framework that aims to address these limitations. Primarily, they can be viewed as a neural version of the 1-WL algorithm, where continuous feature vectors replace colors, and neural networks are used to aggregate over local node neighborhoods" — §1

## Caveats

- **A survey (59 pages, JMLR 2023), so every result in it belongs to a cited paper.** The primaries
  for the two claims the review leans on are archived in this tier: `shervashidze2011wl` for the
  kernel and `xu2018gin`/`morris2018wlneural` for the bound.
- **Its domain is graph learning at large** — molecules, social networks, combinatorial optimisation
  — and it contains nothing about formal mathematics, term graphs, or tokens.
- **The exact-match criticism is aimed at kernels, and SCMD's consumer is a transformer once the
  tokens are inside the model.** The brittleness bites at the *retrieval* stage
  (`scmd/data/bm25.py`, where distractors are drawn) and much less at the *encoder* stage, where a
  learned embedding can place near-miss atoms near each other. The review must keep those two
  consumers apart, because `signature_ranking.py` measures only the first.
- **The cyclic blind spots may not transfer.** Term DAGs are acyclic; whether 1-WL's known failures
  have term-graph analogues is an open question this survey cannot answer, and the review records
  it as one.
