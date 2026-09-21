# crouse2019subgraphpooling — Improving Graph Neural Network Representations of Logical Formulae with Subgraph Pooling

Maxwell Crouse, Ibrahim Abdelaziz, Cristina Cornelio, Veronika Thost, Lingfei Wu, Kenneth Forbus,
Achille Fokoue (Northwestern University; IBM Research; MIT-IBM Watson AI Lab)
2019–2020 · arXiv:1911.06904 · fetched 2026-08-17 · `pdf/1911.06904.pdf`

## Substantiates

- **The paper that names the failure mode of every purely local depth-k encoding, and it is SCMD's
  failure mode.** Its diagnosis of prior work is that a formula's representation is a pooling over
  node embeddings, each of which sees only itself and its local neighbourhood. A `DiscrTree` key
  path truncated at depth 8 is the same shape of object: a summary assembled from a bounded
  neighbourhood of the root, with everything beyond the horizon absent. The paper's fix — pool over
  *subgraphs* rather than over nodes, and produce initial embeddings that already reach beyond the
  local neighbourhood — is the argument for the review's candidate **C2** over **C0**, from the
  neural side rather than the feature-engineering side.
- **It works over the DAG, not the tree, and says the DAG structure is what it exploits.** That is
  `paliwal2019graphrepr`'s subexpression-sharing result restated as an architectural commitment, and
  a third independent vote for candidate C5.
- **It gives the lane its one large deployment-shaped number**: wired into E as the premise-selection
  mechanism, it finds 61.6% more proofs in a large-theory setting. The review uses it to make the
  point that premise *representation* changes, not just premise *scoring* changes, move an
  end-to-end proving metric — which is the claim `doc/signature-tokenization.md` cannot yet make
  because its signal has only been read through BM25 mean rank.

## Verified quotes

The diagnosis, §1:

> "the whole formula consists of a simple pooling operation over individual node embeddings; each representing only themselves and their local neighborhoods. Additionally, most prior approaches have embedded the premise and conjecture formulae independently of each other" — §1

The fix, §1:

> "the DAG representations of logical formulae and is designed with careful consideration to their particular properties. Our method first produces an initial set of high-quality embeddings for nodes that incorporates more than just their local neighborhoods." — §1

The contributions, §1 — including the end-to-end number:

> "mechanism, allowing it to find more proofs (61.6% improvement) in a large-theory setting." — §1

> "We show how to leverage the DAG structure implicit in logical formulae to produce more effective embeddings than traditional approaches operating over the local neighborhoods of individual nodes" — §1

Why structure is hard here at all, §1:

> "the complex and structured nature of logical formulae has made this development challenging. Neural approaches that take into account a formula's structure (e.g., its parse tree), have been shown to outperform their more basic" — §1

## Caveats

- **Scale and setting: first-order logic, premise selection and proof-step classification on
  MPTP/HolStep-class datasets, with E as the downstream prover, 2019–2020.** No dependent types.
- **The 61.6% is a relative improvement in proofs found by E in a large-theory configuration**, and
  it is a comparison against E's own default premise selection, not against a strong learned
  baseline. It bounds "does representation matter end to end", not "how much would this buy SCMD".
- **The premise-and-conjecture-jointly point does not transfer cleanly.** The paper's second
  complaint is that premises and conjectures are embedded independently; SCMD's encoder *is*
  independent per slot by design, because `[S9]`'s permutation invariance requires it and the
  `(B·K, Lp)` reshape depends on it. Making the premise encoding conditional on the target would be
  an architecture change with a measured invariance cost, not a free improvement — which is exactly
  the kind of thing the review flags rather than recommends.
- **Subgraph pooling is a network operation, not an encoding.** SCMD would have to obtain the
  equivalent from the *token sequence*, and lane I.4's expressivity bounds say how far that can go.
