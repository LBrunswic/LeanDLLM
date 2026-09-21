# kogkalidis2024quill — Learning Structure-Aware Representations of Dependent Types

Konstantinos Kogkalidis (Aalto University; Utrecht University), Orestis Melkonian (IOG),
Jean-Philippe Bernardy (University of Gothenburg)
NeurIPS 2024 · arXiv:2402.02104 · fetched 2026-08-17 · `pdf/2402.02104.pdf`

## Substantiates

- **The closest published system to what SCMD's premise slots should be, and it names the property
  in the maintainer's own words: *structural rather than nominal*.** Its object language is
  dependent type theory (Agda), its task is premise selection, its consumer is a **Transformer**
  rather than a GNN, and its whole design principle is that names are not the representation. SCMD
  randomised its slot names on 2026-08-01 and then measured (GAP-M2-020) that the randomised name is
  *worse than no name* for retrieval (14147.60 against rest-only's 12944.88 mean rank) while the
  real name — which the model structurally cannot see — is worth half the lexical retriever's
  performance. This paper is what a representation built for that situation looks like.
- **It supplies the de Bruijn critique SCMD needs, and the fix.** Lean's `Expr` uses de Bruijn
  indices, so it is tempting to assume name-freedom is free. The paper says a de Bruijn index is
  *not much good in itself* — enumerably infinite, and carrying no meaning beyond an address whose
  interpretation depends on the referring node's ancestry — and **resolves** it instead into a
  pointer to the binder node, encoded as a composition of two orthogonal positional matrices. That
  is a concrete, transformer-native answer to round 1's finding that `star` (65.305% of SCMD's key
  path) deletes co-reference. `maziarz2021hashingalpha` says why de Bruijn is not enough;
  this says what to do instead.
- **Its "Reference Representations" section is the proof/dependency DAG, encoded.** Lemmas in a file
  form a poset under the transitive closure of what they reference; the ASTs are partitioned into
  dependency levels and encoded level by level into a dynamic embedding table, so a node referring
  to another lemma queries that lemma's own representation. **Adaptive-depth encoding by a
  fixed-depth network**, with full parallelism inside each level. SCMD encodes every premise slot
  independently from its own rendered type and has no channel by which one premise's encoding could
  inform another's.
- **It also states the two failure modes bounding the alternatives.** The plain Transformer baseline
  *"collapses, utterly and completely"*; and message-passing GNNs become invariant to AST depth at
  the cost of a perceptive field limited to a fixed-size local neighbourhood — which is round 1's
  `alon2020bottleneck` and `xu2018gin` arriving from inside the dependent-type setting.

## Verified quotes

The design principle, abstract:

> "sub-type level, we propose a novel neural architecture targeted at faithfully representing dependently-typed programs on the basis of structural rather than nominal" — abstract

> "principles. We instantiate and evaluate our architecture in a premise selection setup, where it achieves promising initial results, surpassing strong baselines." — abstract

The two properties it claims over the nearest prior work, §3 — and the prior work is Tier I's
`blaauwbroek2024graph2tac`:

> "builds dynamic object representations that are derived on the basis of structural rather than nominal" — §3

> "principles. Unlike Blaauwbroek et al." — §3

> "our representations are also: (1) complete, in the sense of allowing the representation of any item in the object language, and (2) respectful of" — §3

> "equivalence, in the sense of being invariant to variable renaming and substitution." — §3

**The de Bruijn critique**, §4:

> "A canonical way to make the representations name-agnostic is de Bruijn indexing" — §4

> "where names are replaced with an integer indicating the relative binder-distance to the variable's introduction. For representation learning purposes, substituting variable names with de Bruijn indices is not much good in itself. Despite the normalized vocabulary, there are still enumerably infinite indices to learn embeddings for. Furthermore, a single index carries no" — §4

> "of its own, other" — §4

And the fix:

> "In order to facilitate learning, we take the extra step of actually resolving the indexing instruction, substituting the de Bruijn index with a pointer to the node introducing the referent." — §4

> "This constitutes a name-free indexing scheme with a clean and transparent interpretation, abolishing the need for an ad-hoc nominal embedding strategy." — §4

**The dependency-level encoding** — the proof DAG as a curriculum over the encoder, §4:

> "Topologically sorted, the lemmas within a file (and, by proxy, their ASTs) form a poset." — §4

> "Based on this ordering, the collection of ASTs can be partitioned into a strictly ordered collection of mutually exclusive subsets, each subset containing the ASTs of lemmas of a specific dependency level. We follow along this sequential order, using the encoder to iteratively populate a dynamic embedding table of AST representations, using each AST's" — §4

> "token as an aggregate summary. Any time we encounter a node referencing another lemma, we can query the embedding table for the corresponding AST representation. Parallelism is still fully maintained within each partition, where entries do not depend on one another." — §4

> "makes for an adaptive-depth encoding strategy, implemented by a fixed-depth network." — §4

The GNN bound, §4:

> "architectures become invariant to AST depth, thresholding temporal complexity. This, however, comes at a cost, as the model's perceptive field becomes significantly limited. Updated node features are obtained from a fixed-size local neighborhood, and their aggregation has no means to account for" — §4

The baseline result, §5:

> "The baseline Transformer collapses, utterly and completely failing at capturing the task." — §5

## Caveats

- **Scale and setting: Agda, a new dataset extracted with `agda2train`, premise selection scored by
  average precision and R-precision, NeurIPS 2024.** The paper's own word for its results is
  *"promising initial"*. Agda's standard library is orders of magnitude smaller than mathlib, and
  its type theory — while dependent — has no typeclass-instance machinery, so the 263,696
  `instImplicit` binders SCMD censuses have no counterpart.
- **The task is *ranking* premises, not generating a proof.** SCMD's premise encoder feeds a
  masked-diffusion decoder with a pointer head; nothing here speaks to generation, and the
  representation's value for selection does not automatically transfer to arrangement.
- **Variable-sized batches are a stated requirement**, and file-by-file processing is its
  consequence. SCMD's geometry is the opposite by design — `mem_len = lt + k_max·lp` is a static
  shape, `torch.compile` contributes 1.19× *because* every shape is static, and the
  `(B·K, Lp)` reshape is what deleted the encoder's itemized mask. Adopting the encoding without the
  batching is the open question; adopting the batching costs the compile win.
- **The "unlike Blaauwbroek et al." claim is the authors' own comparison** and is not adjudicated by
  an experiment against Graph2Tac. Both entries are archived here; the review reports the claim as
  a claim.
- **`agda2train` is Agda-side.** Any Lean port is a new M1 pass over `Expr`, which is the cost line
  the dossier states rather than elides.
