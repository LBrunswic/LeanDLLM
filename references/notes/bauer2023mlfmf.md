# bauer2023mlfmf — MLFMF: Data Sets for Machine Learning for Mathematical Formalization

Andrej Bauer, Matej Petković, Ljupčo Todorovski (University of Ljubljana; Institute for Mathematics,
Physics and Mechanics; Jožef Stefan Institute)
NeurIPS 2023 Datasets and Benchmarks · arXiv:2310.16005 · fetched 2026-08-17 · `pdf/2310.16005.pdf`

## Substantiates

- **The existence proof for the maintainer's second graph: mathlib itself, published as a
  network.** SCMD's corpus is a list of examples; each is a `TARGET` plus `K` premise slots, and
  nothing anywhere records how the library's entries relate to one another. MLFMF publishes exactly
  that — every library represented **two ways at once**, as a heterogeneous network carrying the
  modular structure and the references between entries, *and* as s-expressions giving the complete
  syntax tree of every entry. Term structure and dependency DAG, side by side, for **Lean 4
  Mathlib** among others.
- **It is the direct precedent for a corpus that carries its own DAG**, which is what
  `doc/signature-tokenization.md`'s open scaling question needs after the corpus_v3 merge: SCMD's
  `deps_v3` records a target's dependency *set*, and `scmd/data/distractors.py` draws over a flat
  premise universe. A library-level reference network is the object neither of those is.
- **Its task is SCMD's retrieval task, stated in the same terms** — which previous entries are
  relevant to a new construction — and it reports baselines from graph *and* word embeddings, tree
  ensembles and instance-based learners. That mixed baseline set is the honest comparison class for
  `signature_ranking.py`'s BM25 arms, and it is the only one in the library that runs over mathlib.

## Verified quotes

What it is, abstract:

> "We introduce MLFMF, a collection of data sets for benchmarking recommendation systems used to support formalization of mathematics with proof assistants. These systems help humans identify which previous entries (theorems, constructions," — abstract

The libraries, abstract:

> "Each data set is derived from a library of formalized mathematics written in proof assistants Agda or Lean. The collection includes the largest Lean 4 library Mathlib, and some of the largest Agda libraries: the standard library, the library of univalent mathematics Agda-unimath, and the TypeTopology library." — abstract

**The two representations**, abstract — the sentence this entry exists for:

> "Each data set represents the corresponding library in two ways: as a heterogeneous network, and as a list of s-expressions representing the syntax trees of all the entries in the library. The network contains the (modular) structure of the library and the references between entries, while the s-expressions give complete and easily parsed information about every entry." — abstract

The baselines and the scale, abstract:

> "We report baseline results using standard graph and word embeddings, tree ensembles, and instance-based learning algorithms." — abstract

> "The methodology used to extract the networks and the s-expressions readily applies to other libraries, and is applicable to other proof assistants. With more than 250 000 entries in total, this is currently the largest collection of formalized mathematical" — abstract

Where it sits in the lineage, §2:

> "the performance of premise selection and automated proving. Indeed, many approaches use graph neural networks to learn from the higher-order structures" — §2

## Caveats

- **Scale and setting: a datasets-and-benchmarks paper, NeurIPS 2023.** Its contribution is the
  extraction methodology and the benchmark, not a model; the baselines are deliberately standard and
  are not competitive systems.
- **Its mathlib snapshot is not SCMD's pin.** Every SCMD figure is keyed to mathlib `fabf563a` at
  toolchain v4.31.0, and `corpus_id` hashes the source list; an outside extraction of a different
  revision is incomparable row-for-row and can only be used for *method*, never for a number.
- **The s-expressions are the elaborated entries, not source text.** SCMD's corpus deliberately
  ships SOURCE for premise slots (with S7b's rendered bank where S2 has no `pp_type`), because the
  round-trip through `LayoutCodec` has to be byte-exact and re-elaborate. Substituting an
  s-expression representation is a corpus-schema change, not a drop-in.
- **A reference network is not a proof DAG.** MLFMF's edges are "entry *b* references entry *a*",
  which is the library's dependency structure; the *internal* structure of a single proof — the
  order and dependence of its tactic steps — is a different graph that this dataset does not carry
  and that SCMD does not carry either.
