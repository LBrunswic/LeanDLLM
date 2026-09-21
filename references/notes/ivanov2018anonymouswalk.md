# ivanov2018anonymouswalk — Anonymous Walk Embeddings

Sergey Ivanov, Evgeny Burnaev (Skolkovo Institute of Science and Technology; Criteo)
ICML 2018 · arXiv:1805.11921 · fetched 2026-08-17 · `pdf/1805.11921.pdf`

## Substantiates

- **A *reconstruction* guarantee for a name-free depth-bounded encoding — the strongest positive
  result in lane I.4, and the one that says anonymisation need not be fatal.** An anonymous walk
  records the *pattern of first occurrences* of nodes along a walk rather than their identities:
  the same walk under any renaming gives the same anonymous walk. The cited result is that the
  distribution of anonymous walks starting at a node is **sufficient to reconstruct the subgraph
  induced by all vertices within a fixed distance** of it, and that no two different such subgraphs
  share a distribution. So: name-free, depth-bounded, and lossless up to that radius.
- **It is the formal counterweight to `paliwal2019graphrepr`'s variable-blinding result, and the
  reconciliation is in the difference between deleting an identity and recording its
  co-occurrence pattern.** Lean's `star` does the first — every metavariable becomes the same
  symbol, and the fact that position 3 and position 7 held the *same* variable is destroyed. An
  anonymous walk does the second, at no extra alphabet cost. For SCMD, whose key path is **65.305%
  star**, this is the cheapest identified upgrade to the existing encoding that is not a new Lean
  pass: renumber the stars along the path by first occurrence.
- **`doc/signature-tokenization.md` §3 — the distribution, not the sequence, is the object.** The
  guarantee is about a *distribution* of walks. That is a bag, which means lane I.4's own positive
  result also endorses the bag consumer the doc flags as its load-bearing caveat — the caveat is
  about the *atoms*, not about bagging them.

## Verified quotes

What an anonymous walk buys, abstract:

> "kernels. For this we describe a recently discovered graph object, anonymous walk, on which we design task-independent algorithms for learning graph representations in explicit and distributed" — abstract

**The reconstruction result**, §1:

> "reconstruct network proximity of a node exactly. In particular, distribution of anonymous walks starting at node u is sufficient for reconstruction of a subgraph induced by all vertices within a fixed distance from u; and such distribution uniquely determines underlying Markov processes from u," — §1

> "i.e. no two different subgraphs exist having the same distribution of anonymous walks. This implies that two graphs with similar distributions of anonymous walks should be topologically similar." — §1

The consequence they build on:

> "We therefore define feature-based network embeddings on distribution of anonymous walks and show an efficient sampling approach that approximates distributions for large networks." — §1

## Caveats

- **Scale and setting: graph classification benchmarks, ICML 2018.** The reconstruction result is
  cited to Micali & Allen Zhu (2016) rather than proved here; this paper's contribution is the
  embedding built on it, and its own numbers are classification accuracies on small graphs.
- **The guarantee is for the *exact* distribution, and the method samples.** At any practical
  sampling budget the reconstruction property is approximate, and the paper's own contribution is
  the approximation. Do not quote the guarantee as a property of what an implementation computes.
- **Anonymous walks are defined over walks, so they inherit the linear-substructure limitation
  `narayanan2017graph2vec` argues against.** The two positive results in this lane — anonymous walks
  and WL relabelling — do not agree about whether linear or non-linear substructures are the right
  primitive, and the review presents that as unsettled rather than picking.
- **Ordered arguments are not handled.** In a term DAG the *k*-th argument of a constant is not
  interchangeable with the *j*-th; an anonymous walk over an undirected graph loses that. A term
  version would have to record edge labels, which enlarges the alphabet and weakens the counting
  argument the guarantee rests on. Nothing here says by how much.
