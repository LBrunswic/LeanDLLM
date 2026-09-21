# xu2018gin — How Powerful are Graph Neural Networks?

Keyulu Xu (MIT), Weihua Hu (Stanford), Jure Leskovec (Stanford), Stefanie Jegelka (MIT)
ICLR 2019 · arXiv:1810.00826 · fetched 2026-08-17 · `pdf/1810.00826.pdf`

## Substantiates

- **The ceiling result for every candidate on the review's menu that is built from local
  neighbourhood aggregation — which is all of C0, C2, C3 and C8.** Message passing is *at most as
  powerful as* the 1-WL test at distinguishing graph structures, and no amount of depth, width or
  training moves that bound. Translated into the review's terms: if two premises' term DAGs are
  1-WL-equivalent, then no depth-*k* structural code built by neighbourhood refinement can separate
  them, and the model has to recover the difference from something else — the name (which SCMD
  randomises), the binder telescope (which SCMD does not encode), or nothing.
- **It says exactly *what* makes a depth-k scheme reach that ceiling: injectivity of the multiset
  aggregation.** A code that sums or averages its neighbours' labels is strictly weaker than one
  that hashes their multiset injectively. SCMD's `sig_terms_factory` currently emits atoms into a
  BM25 bag — a *sum* over positions — and drops `star` as a stopword. Both are non-injective
  aggregations, so the current encoding sits below the 1-WL bound rather than at it, and the gap is
  recoverable at no structural cost by making the aggregation injective (hash the sorted multiset,
  as `shervashidze2011wl` does) rather than additive.
- **`references/lean/notes/signature-keys.md` — the `star` question gets a formal reading here.** A
  `star` key is the maximally non-injective label: every metavariable and every ignored subterm maps
  to the same symbol, so the refinement cannot separate neighbourhoods that differ only inside those
  positions. At 0.65305 of the emitted path, that is the majority of the representation collapsed
  into one class before refinement even starts.

## Verified quotes

The bound and the condition, abstract:

> "the most expressive among the class of GNNs and is as powerful as the WeisfeilerLehman graph isomorphism test." — abstract

The mechanism, §1:

> "the WL test iteratively updates a given node's feature vector by aggregating feature vectors of its network neighbors. What makes the WL test so powerful is its injective aggregation update that maps different node neighborhoods to different feature vectors." — §1

> "Our key insight is that a GNN can have as large discriminative power as the WL test if the GNN's aggregation scheme is highly expressive and can model injective functions." — §1

The multiset framing, §1:

> "our framework first represents the set of feature vectors of a given node's neighbors as a multiset, i.e., a set with possibly repeating elements." — §1

> "to have strong representational power, a GNN must be able to aggregate different multisets into different representations." — §1

> "The more discriminative the multiset function is, the more powerful the representational power of the underlying GNN." — §1

The three results, §1:

> "We show that GNNs are at most as powerful as the WL test in distinguishing graph structures." — §1

> "We establish conditions on the neighbor aggregation and graph readout functions under which the resulting GNN is as powerful as the WL test." — §1

> "We identify graph structures that cannot be distinguished by popular GNN variants, such as" — §1

## Caveats

- **Scale and setting: graph classification benchmarks (bioinformatics and social networks), 2018.**
  The theory is about *distinguishing power*, which is an upper bound on what a representation can
  express and says nothing about what a given task needs. Two premises being 1-WL-indistinguishable
  matters only if the ranking has to separate them.
- **The bound is about message-passing GNNs, and SCMD's premise encoder is a transformer over
  tokens.** A transformer with full self-attention over a serialised structure is not a
  message-passing GNN and the theorem does not directly apply to it — but the *encoding* SCMD feeds
  it is built by exactly the local-neighbourhood process the theorem bounds, so the loss happens
  before the transformer sees anything. Getting this direction wrong in either sense would be a
  misreading, and the review states it explicitly.
- **The paper's positive construction (GIN) is a sum over a learned MLP**, which is injective under
  conditions on countable feature spaces. Those conditions are satisfiable for discrete labels of
  the kind a `DiscrTree` key path already has, which is the good news buried in the negative result.
- **1-WL-equivalence over Lean `Expr`s is unmeasured, here and everywhere.** The review must not
  assert that it bites on mathlib; what it can say is that the bound exists, that nothing has
  checked it, and that the check is cheap — hash each premise's depth-*k* refinement and count
  collisions over the 100,853-premise universe.
