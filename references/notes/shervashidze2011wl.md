# shervashidze2011wl — Weisfeiler-Lehman Graph Kernels

Nino Shervashidze, Pascal Schweitzer, Erik Jan van Leeuwen, Kurt Mehlhorn, Karsten M. Borgwardt
Journal of Machine Learning Research 12 (2011) 2539–2561 · **no arXiv preprint, so no
`pdf/<id>.pdf` archive** — JMLR is open access.

**Retrievable source** (checked 2026-08-17; 23 pp.):

- Landing page: <https://www.jmlr.org/papers/volume12/shervashidze11a/>
- Direct PDF: <https://www.jmlr.org/papers/volume12/shervashidze11a/shervashidze11a.pdf>

```
curl -sSL -o shervashidze11a.pdf https://www.jmlr.org/papers/volume12/shervashidze11a/shervashidze11a.pdf
```

Quotes below are from that copy and, being outside `references/pdf/`, are **not** covered by
`tests/unit/test_refs_quotes.py`; they were hand-checked once on 2026-08-17.

## Substantiates

- **The formal parent of "depth-k tokenization of a labelled graph", and the paper that makes the
  phrase precise.** The 1-WL procedure relabels each node by hashing its own label together with the
  multiset of its neighbours' labels, and repeats. After *i* iterations, a node's compressed label
  **is** a canonical name for the subtree pattern of height *i* rooted at that node. So "depth-k" is
  not a metaphor: run the refinement *k* times and every node carries an identifier for exactly what
  is visible within *k* hops of it. That is menu candidate **C3**, and this is where it comes from.
- **It is also the answer to "what should the tokens be?"** The WL subtree kernel represents a graph
  by the *histogram of its compressed labels*. Turn the histogram into a token multiset and you have
  a graph tokenizer — which is precisely the move `narayanan2017graph2vec` makes six years later,
  calling the labels *words*. SCMD's `sig_terms_factory` already does the degenerate version of
  this: it emits each key atom bare and depth-prefixed, which is a hand-rolled 0-and-1-iteration
  relabelling with no hashing.
- **The cost is linear in depth, which is the fact that makes C3 affordable to consider at all.**
  `O(hm)` for *h* iterations on *m* edges. SCMD's premise universe is 100,853 distinct premises; a
  three-iteration relabelling over their `Expr` DAGs is not the expensive part of anything. What is
  expensive is *getting* the DAGs, which is a Lean pass `signature_keys.py` deliberately avoids —
  and that, not the kernel, is C3's real cost line.

## Verified quotes

The procedure, §2:

> "neighbouring nodes, and compress these augmented labels into new, short labels. These steps are then repeated until the node label sets of G and G" — §2

**The depth-k statement**, §2.2, *Link with Subtree Patterns*:

> "Note that the compressed labels li (v) correspond to subtree patterns of height i rooted at v" — §2.2

What a subtree pattern is, and why it is not a subtree, §2:

> "the notion of subtrees can be extended to subtree patterns (also called tree-walks, Bach, 2008), which can have nodes that are equal" — §2

> "Note that all subtree kernels compare subtree patterns in two graphs, not" — §2

> "(strict) subtrees." — §2

The height definition — the sense in which *k* is a depth:

> "The height of a subtree is the maximum distance between the root and any other node in the subtree." — §2

The cost, §2.1:

> "The runtime complexity of the 1-dimensional Weisfeiler-Lehman algorithm with h iterations is" — §2.1

> "Hence all these steps result in a total runtime of" — §2.1

> "for h iterations." — §2.1

## Caveats

- **Scale and setting: graph classification on chemoinformatics and bioinformatics benchmarks,
  2011 — small labelled graphs, kernel SVMs.** Nothing about language models, tokens or budgets.
- **1-WL cannot distinguish all non-isomorphic graphs**, and the failures are structural rather than
  exotic — see `morris2021wlsurvey` (triangle counts, cyclic information) and `xu2018gin` for the
  neural restatement. Any depth-k code inherits the bound: two premises whose `Expr` DAGs are
  1-WL-equivalent get the same tokens no matter how large *k* is.
- **The kernel compares label histograms by exact match**, which is the limitation
  `morris2021wlsurvey` names explicitly: near-miss subgraphs get no credit. For a *retrieval*
  application over a 100,853-premise universe that is the failure mode to watch, and BM25's IDF
  weighting mitigates it only in the sense that rare exact matches count for more.
- **A term DAG is not a molecule.** Lean's `Expr` is directed, ordered (argument position matters,
  and `Nat.sub a b` ≠ `Nat.sub b a`) and has typed edges; plain 1-WL is defined over undirected
  unordered neighbourhoods and would have to be adapted. `wang2017deepgraph`'s treelet ranking is
  one published way to keep the order; ignoring it is a silent loss.
