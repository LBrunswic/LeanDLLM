# olsak2019property — Property Invariant Embedding for Automated Reasoning

Miroslav Olšák, Cezary Kaliszyk, Josef Urban
ECAI 2020 · arXiv:1911.12073 · fetched 2026-08-17 · `pdf/1911.12073.pdf`

## Substantiates

- **The strongest form of name-invariance in this tier, and the network behind
  `jakubuv2020enigmaanon`'s neural arm.** `jakubuv2020enigmaanon` anonymises by *arity bucketing* —
  a lossy hash of the symbol. This paper does not hash the symbol at all: a symbol is a **node**,
  the network is given no label whatsoever, and the meaning is recovered from the pattern of
  incidences. For SCMD, whose slot names are randomised by design, this is the ceiling of what
  name-free structure can carry, and its measured proxy is startling.
- **The symbol-guessing result is the number to quote.** Given no labels at all, the model recovers
  **65% of the symbol names** from structure alone. That is the closest thing in the literature to a
  measurement of how much of a premise's identity is *structural* rather than *lexical* — and it is
  the strongest available argument that a name-free depth-k code is not obviously crippled, against
  `paliwal2019graphrepr`'s finding that blinding costs 12.6 points.
- **It states the invariances explicitly, including one SCMD's own S9 suite cares about.** The
  network is invariant under renaming of variables, of function and predicate symbols, under symbol
  negation, **and under reordering of clauses**. That last one is `[S9]`'s permutation invariance
  arriving from the formula-representation side: a set of premises has no order, and a
  representation that leaks one is measurably wrong. SCMD's `main_perm_rel_err_fp32` has 4.93e-07 of
  headroom against 1e-5, and any new per-slot channel has to survive it — see the review's axis 5.

## Verified quotes

The construction, abstract:

> "by nodes in the graph, without giving the network any knowledge of the original labels. We provide additional links between such nodes that allow the network to recover the meaning and therefore correctly embed such nodes irrespective of the given labels." — abstract

The measured proxy, abstract:

> "the premise selection task and a newly introduced symbol guessing task, and shown to correctly predict 65% of the symbol names." — abstract

The full invariance set, §1:

> "We present a network that is invariant not only under renaming of variables, but also under renaming of arbitrary function and predicate symbols. It is also" — §1

> "invariant under replacement of the symbols by their negated versions. This is achieved by a novel conversion of the input formulas into a hypergraph, followed by a particularly designed graph neural network (GNN) capable of maintaining the invariance under negation." — §1

Why the invariance holds by construction rather than by training, §2:

> "By the design of the network, it is apparent that the output is invariant under the names of the symbols. Indeed, the names are used only for determining which symbol nodes and term nodes should be the same" — §2

And the permutation invariance:

> "It is also worth noticing that the network is invariant under reordering of literals in clauses, and under reordering of clauses." — §2

## Caveats

- **Scale and setting: first-order clausal logic, a tableau connection prover and Mizar premise
  selection, 2019.** No dependent types, no typeclasses, no universe levels. The hypergraph
  construction is defined over clauses, and SCMD has none.
- **65% symbol guessing is an *upper bound on recoverability under this construction*, not a
  statement that names are 65% redundant.** The task is closed-vocabulary prediction over a fixed
  symbol set that the model saw during training; a genuinely novel constant is a different problem,
  and it is SCMD's problem — the `novel_premises` split is defined precisely by premises the
  training side never saw.
- **The consumer is a GNN with message passing, not a token budget.** Nothing here serialises. The
  invariance is a property of a network, and SCMD would have to obtain it from the *encoding*
  instead, which is strictly harder and is the reason lane I.4's expressivity results matter.
- **Recommendation for SCMD: cite this for the invariance argument, and `paliwal2019graphrepr` for
  its price, in the same breath.** Neither alone is the honest reading; see
  `references/DISCREPANCIES.md` **I-1**.
