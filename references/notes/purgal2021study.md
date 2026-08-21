# purgal2021study — A Study of Continuous Vector Representations for Theorem Proving

Stanisław Purgał, Julian Parsert, Cezary Kaliszyk (University of Innsbruck; University of Oxford)
CICM / Journal of Logic and Computation 2021 · arXiv:2101.09142 · fetched 2026-08-17 ·
`pdf/2101.09142.pdf`

## Substantiates

- **The one paper in this tier that asks SCMD's actual question — how much of the term survives the
  encoding? — and answers it by trying to invert.** Instead of measuring a downstream task, it
  trains **decoders** off the embedding: one that recovers the top symbol, one that recovers the
  embeddings of subtrees. Recoverability of the tree shape from the vector is the criterion. That is
  a direct, task-free instrument for the lossiness question `doc/signature-tokenization.md` has no
  way to ask, and the review's §4 answer to open question 1 rests on it.
- **It is the citation for "a Transformer encoder is a candidate formula encoder", from inside this
  field.** The paper's model set includes a Transformer encoder alongside tree-structured networks
  and WaveNet, which matters because SCMD's premise encoder *is* a transformer over tokens and the
  ITP literature is otherwise almost entirely GNNs. Whatever the review concludes about graph
  encodings, this is the entry that keeps the sequence encoder in the comparison honestly rather
  than by default.
- **It names the properties an encoding should preserve, and they are not all structural.** The list
  runs from tree shape through applicability of natural deduction steps to **unifiability** —
  a semantic relation. SCMD's `DiscrTree` keys are, historically, a unifiability pre-filter (see
  `schulz2012fingerprint`), so this paper is where "the encoding was designed for unification and is
  being used for similarity" becomes a statable concern rather than an intuition.

## Verified quotes

The inversion criterion, abstract:

> "that the tree shape of a formula including all symbols can be reconstructed from the dense vector representation. We do that by training two decoders: one that extracts the top symbol of the tree and one that extracts embedding vectors of subtrees." — abstract

The property list:

> "The syntactic and semantic logical properties that we aim to preserve include both structural formula properties, applicability of natural deduction steps, and even more complex operations like unifiability. We propose datasets that can be used to train these syntactic and semantic properties." — abstract

The representation, §2.1:

> "To represent formulas we use labeled, rooted trees. So every node in our trees" — §2.1

> "has some label attached to it, and every tree has a special root node. We refer to the label of the root as the top symbol." — §2.1

The model set, §2 — including the transformer:

> "new neural network models considered (WaveNet model and Transformer model), and a more thorough evaluation." — §2

> "As we are only interested in encoding we use the encoder architecture of a Transformer network" — §2

What the encoding is being asked to support, §1:

> "perform both symbolic operations and" — §1

> "on the representation. By symbolic operations, we mean basic logical inference steps, such as modus" — §1

## Caveats

- **Scale and setting: synthetic and TPTP-derived first-order data, model sizes far below anything
  in modern practice, 2021.** The absolute recoverability rates are properties of those models on
  that data, and the review must not quote one as "how lossy a depth-k code is".
- **Trees, not graphs, and no subexpression sharing.** The representation is a labelled rooted tree,
  so the paper cannot speak to `paliwal2019graphrepr`'s sharing result at all.
- **Reconstruction is trained, not analytic.** A decoder that recovers the top symbol shows the
  information is *present and linearly-ish accessible*, not that it is present in a form a
  downstream masked-diffusion decoder would use. The instrument is the contribution; the numbers are
  not portable.
- **Recommendation for SCMD: this is the shape of the missing experiment.** If the project ever
  wants to know what a depth-8 key path actually throws away, the cheap version is this paper's:
  train a small decoder from the depth-*k* code back to the head symbol and to `n_binders`, and read
  the recovery rate. It needs no Lean pass and no GPU-days, and it would answer open question 1
  directly rather than through BM25.
