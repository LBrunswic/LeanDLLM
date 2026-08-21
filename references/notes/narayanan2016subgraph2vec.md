# narayanan2016subgraph2vec — subgraph2vec: Learning Distributed Representations of Rooted Sub-graphs from Large Graphs

Annamalai Narayanan, Mahinthan Chandramohan, Lihui Chen, Yang Liu (Nanyang Technological
University, Singapore), Santhoshkumar Saminathan (BigCommerce)
MLG workshop 2016 · arXiv:1606.08928 · fetched 2026-08-17 · `pdf/1606.08928.pdf`

## Substantiates

- **The vocabulary-size problem, named and diagnosed — and it is the one arithmetic obstacle
  standing in front of candidate C3.** The paper's motivation is that WL-style kernels treat each
  substructure as a separate feature, so the feature space grows exponentially in the number of
  substructures and only a handful are shared between any two graphs. The consequence has a name:
  **diagonal dominance** — every graph is similar to itself and to nothing else. SCMD's ms16k
  alphabet is 16,384 tokens total; a depth-3 WL relabelling over 100,853 Lean premise DAGs would
  mint far more distinct labels than that, and the ones that matter for ranking are precisely the
  rare ones.
- **It also names the fix the review should carry forward**: give the substructures a *context*, so
  that substructures co-occurring in the same context get nearby representations, and the exact-match
  brittleness `morris2021wlsurvey` complains about softens into a similarity. In token terms that is
  the argument for feeding structural atoms to a model with a *learned embedding table* rather than
  to BM25 — the difference between SCMD's two consumers, and the reason
  `signature_ranking.json`'s signature-alone arm (28,231.34) reads worse than it should.
- **It states the WL-subgraph relationship the review uses throughout**: the WL kernel models the
  subgraph around a root node, and that rooted subgraph *is* the substructure being modelled.

## Verified quotes

What it learns, abstract:

> "for learning latent representations of rooted subgraphs from large graphs inspired by recent advancements in Deep Learning and Graph Kernels. These latent representations encode semantic substructure dependencies in a continuous vector" — abstract

The kernel it builds on, §2:

> "kernel [6] which decomposes graphs into rooted subgraphs" — §2

> "These subgraphs encompass the neighbourhood of certain degree around the root node." — §2

**Diagonal dominance**, §2 — the limitation that binds:

> "Diagonal Dominance. Since graph kernels regard these substructures as separate features, the dimensionality of the feature space often grows exponentially with the number of substructures. Consequently, only a few substructures will be common across graphs. This leads to" — §2

> "that is, a given graph is similar to itself but not to any other graph in the dataset. This leads to poor classification/clustering accuracy." — §2

The proposed remedy, §2:

> "In order to facilitate unsupervised representation learning on graph substructures, the authors of" — §2

> "defined a notion of context among these substructures. Substructures that co-occur in the same context tend to have" — §2

And the WL correspondence, footnote:

> "The WL kernel models the subgraph around a root node" — §2

> "subgraph, we refer to the rooted subgraph as the substructure being modeled in WL kernel, in this work." — §2

## Caveats

- **Scale and setting: a 2016 workshop paper, evaluated on Android malware API-dependency graphs.**
  Not refereed at a main venue, small benchmarks, and the domain has nothing in common with formal
  mathematics beyond the graph abstraction.
- **"Exponentially" is the paper's word for the growth and is not measured.** The review should say
  the vocabulary problem is *named* here and *unmeasured for Lean*, and note that measuring it is
  cheap: relabel the cited premise universe for *k* = 1, 2, 3 and count distinct labels and their
  document frequency. That is a `tools/measure/` script, not a Lean pass, if the DAGs exist.
- **The context notion is skip-gram context, not a transformer's.** The remedy transfers as an
  *argument* — learned embeddings soften exact-match — not as a recipe.
- **Superseded in practice by its own successor** (`narayanan2017graph2vec`, same group, one year
  later), which is why this entry is here for the diagnosis rather than the method.
