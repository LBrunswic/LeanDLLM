# wang2017deepgraph — Premise Selection for Theorem Proving by Deep Graph Embedding

Mingzhe Wang, Yihe Tang, Jian Wang, Jia Deng (University of Michigan, Ann Arbor)
NeurIPS 2017 · arXiv:1709.09994 · fetched 2026-08-17 · `pdf/1709.09994.pdf`

## Substantiates

- **The paper that states the review's thesis in one sentence: a formula graph can be invariant to
  variable renaming and lose nothing.** SCMD's premise slots carry randomised names, and Lean's
  `DiscrTree` achieves its own renaming invariance by *deletion* — every variable becomes `star`,
  measured at 0.65305 of the key path, and the information that two occurrences were the *same*
  variable is gone. FormulaNet's graph gets the same invariance by *rewiring*: a variable's identity
  becomes an edge to its binder, so co-reference survives. This is the mechanism behind menu
  candidate **C5**, and the reason the review can say `star` is a lossy shortcut rather than the
  only way to be name-invariant.
- **"Treelets" are the learned cousin of ENIGMA's horizontal features.** A treelet is an ordered
  triple (head, left child, right child) — one node's branching, at depth one. FormulaNet's whole
  contribution over FormulaNet-basic is including them, and the paper reports the pair as its own
  ablation. SCMD's key path carries **no** branching signal beyond the arity suffix in
  `Name/arity`, which makes this the clearest statement of what C0 drops.
- **`doc/signature-tokenization.md` §3 — why a sequence is the wrong shape for a term.** The paper's
  motivating example is two formulas sharing a top-level structure that a token sequence hides. That
  is precisely the failure mode BM25-over-key-paths is exposed to, and it is why the review keeps
  the bag-of-terms caveat rather than treating the hybrid's 13.4% mean-rank reduction as the ceiling.

## Verified quotes

The claim, abstract:

> "represent a higher-order logic formula as a graph that is invariant to variable renaming but still fully preserves syntactic and semantic information. We then embed the graph into a vector via a novel embedding method that preserves the information of edge ordering." — abstract

Why a graph and not a sequence, §1:

> "Our hypothesis is that such graph representations are better than sequential forms because a graph makes explicit key syntactic and semantic structures such as composition, variable binding, and" — §1

> "co-reference. Such an explicit representation helps the learning of invariant feature representations." — §1

The losslessness claim, §3:

> "By construction, our graph is invariant to variable renaming, yet no syntactic or semantic information is lost. This is because for a variable node (either as a function or value), its original name in the formula is irrelevant in the graph" — §3

> "the graph structure already encodes where it is syntactically and" — §3

The treelet, §3.3 — a depth-1 branching triple:

> "We define a treelet of graph G" — §3.3

> "such that (1) both (v, u) and (v, w) are edges in the graph and (2) (v, u) is ranked before (v, w) among all outgoing edges of v. In other words, a treelet is a subgraph that consists of a head node v, a left child u and a right child w." — §3.3

The ablation it defines:

> "To distinguish the two variants of our approach, we call the method with the treelet update terms FormulaNet, as opposed to the basic FormulaNet-basic without considering edge ordering." — §3.3

## Caveats

- **Scale and setting: HolStep, HOL Light higher-order logic, 2017, binary usefulness
  classification.** The reported improvement — classification accuracy 83% → 90.3% — is on that
  benchmark and that task; it is not a premise *ranking* number and has no relation to
  `signature_ranking.json`'s mean-rank-of-true-deps.
- **Simply-typed higher-order logic, not dependent type theory.** Lean's implicit and
  instance-implicit binders, universe levels and definitional unfolding have no analogue in the
  construction; a Lean version of this graph is `blaauwbroek2024hashingcontext`'s problem, not this
  paper's.
- **The consumer is a GNN, not a token sequence.** Nothing here says how to serialise the graph into
  tokens, which is the step SCMD needs and which lane I.3 covers. Reading this note as licensing a
  token encoding would skip the hard part.
- **"No information is lost" is a claim about the *graph*, not about the embedding.** The embedding
  is a fixed-width vector produced by message passing and is emphatically lossy;
  `xu2018gin` bounds how lossy. The losslessness belongs to the intermediate representation only.
