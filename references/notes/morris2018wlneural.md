# morris2018wlneural — Weisfeiler and Leman Go Neural: Higher-order Graph Neural Networks

Christopher Morris, Martin Ritzert, Matthias Fey, William L. Hamilton, Jan Eric Lenssen,
Gaurav Rattan, Martin Grohe (TU Dortmund; RWTH Aachen; McGill/MILA)
AAAI 2019 · arXiv:1810.02244 · fetched 2026-08-17 · `pdf/1810.02244.pdf`

## Substantiates

- **The same ceiling as `xu2018gin`, established independently and stated in the form the review
  needs: the shortcomings are shared.** GNNs have the same expressiveness as 1-WL, so *both
  algorithms also have the same shortcomings*. For SCMD that sentence is the licence to reason about
  a depth-*k* token code's blind spots by reasoning about 1-WL's, with no neural theory in between.
- **It is also the constructive escape, and the escape is priced.** *k*-GNNs lift the refinement
  from nodes to *k*-tuples of nodes, which strictly increases what can be distinguished at a cost
  that grows with *k*. That is the same axis SCMD's depth ladder walks, and the same axis
  `signature_tokens.json` prices: `head_sockets` 8.93 tokens → `depth8` 14.50 → `depth16` 22.20 →
  `full` 35.18, against 45.094 free positions. The review's point is that these are two *different*
  knobs — refinement depth and refinement dimension — and SCMD has only ever turned the first.
- **"Higher-order structures at multiple scales" is the phrase that names candidate C2's advantage
  over C0.** A path is one scale; a multiset of length-3 walks plus horizontal cuts is several.

## Verified quotes

The bound and its consequence, abstract:

> "show that GNNs have the same expressiveness as the 1-WL in terms of distinguishing non-isomorphic (sub-)graphs. Hence, both algorithms also have the same shortcomings." — abstract

The lift, abstract:

> "we propose a generalization of GNNs, so-called k-dimensional GNNs (k-GNNs), which can take higher-order graph structures at multiple scales into account. These higher-order structures" — abstract

> "play an essential role in the characterization of social networks and molecule graphs. Our experimental evaluation confirms" — abstract

> "our theoretical findings as well as confirms that higher-order information is useful in the task of graph classification and regression." — abstract

The framing of GNNs as neural 1-WL, §1:

> "1-WL algorithm, where colors are replaced by continuous feature vectors and neural networks are used to aggregate over node neighborhoods" — §1

And the kernel lineage, §1:

> "kernel counterpart of the classical 1-WL algorithm." — §1

## Caveats

- **Scale and setting: graph classification and regression benchmarks, 2018–2019.** No formal-maths
  data of any kind, and the "higher-order structures matter" evidence is drawn from social networks
  and molecules — domains whose important motifs (triangles, rings) have no obvious analogue in a
  term DAG, which is close to a tree.
- **That last point is the honest limit of this entry.** 1-WL's canonical blind spots are *cyclic*,
  and Lean `Expr` DAGs are acyclic with sharing. Whether 1-WL's failure modes bite on term graphs at
  all is unmeasured, and the review says so rather than importing the molecule intuition.
- **`k`-GNN cost grows sharply in `k`** — the paper's own local variants exist to make it tractable
  — so "just use a higher-dimensional refinement" is not a free suggestion for SCMD, and the review
  should present it as an axis rather than a recommendation.
- **Same direction-of-application caveat as `xu2018gin`**: the theorem bounds message passing, and
  SCMD's consumer is a transformer. The bound applies to the *encoding process*, which is where
  SCMD's loss occurs.
