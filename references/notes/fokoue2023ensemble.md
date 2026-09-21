# fokoue2023ensemble — An Ensemble Approach for Automated Theorem Proving Based on Efficient Name Invariant Graph Neural Representations

Achille Fokoue, Ibrahim Abdelaziz, Maxwell Crouse, Shajith Ikbal, Akihiro Kishimoto, Guilherme Lima,
Ndivhuwo Makondo, Radu Marinescu (IBM Research)
IJCAI 2023 · arXiv:2305.08676 · fetched 2026-08-17 · `pdf/2305.08676.pdf`

## Substantiates

- **The explicit statement that name-invariance and cost are a *trade*, which is the frame the
  review's cost column needs.** NIAGRA's stated design goal is a name-invariant representation that
  balances fidelity to the formula's semantics against computation overhead. Every other
  name-invariant construction in this tier (`olsak2019property`, `wang2017deepgraph`,
  `blaauwbroek2024tacticianweb`) presents invariance as free once you have built the right graph;
  this one prices it. SCMD's version of the same trade is measured in tokens: `head_sockets` at
  8.93 mean tokens with 0.9689 citation-weighted fit against `full` at 35.18 and 0.8040.
- **It is the fourth independent vote for name-invariance in a lane where the one controlled
  ablation (`paliwal2019graphrepr`) votes the other way.** That imbalance is itself the finding, and
  it is why `references/DISCREPANCIES.md` **I-1** exists: the invariance papers and the blinding
  ablation are not measuring the same node class, and the review must not present four assertions as
  outvoting one measurement.
- **Anonymised variables specifically, as a named mechanism** — the same operation Lean's
  `DiscrTree` performs when it emits `star`, and 0.65305 of SCMD's key path.

## Verified quotes

The construction and its two halves, abstract:

> "ensemble Name InvAriant Graph RepresentAtion." — abstract

> "addresses this problem by using 1) improved Graph Neural Networks for learning nameinvariant formula representations that is tailored for their unique characteristics and 2) an efficient ensemble approach for automated theorem proving." — abstract

The trade, stated as a contribution, §1:

> "A name invariant graph representation for logical formulas that attempts to balance between being faithful to the semantics of these formulas while providing minimal computation overhead." — §1

Variable anonymisation as the mechanism, §1:

> "with anonymized variables to ensure renaming invariance." — §1

Why independence per formula is what makes it cheap, §1 — the property SCMD's `(B·K, Lp)` encoder
reshape also relies on:

> "processed independently of one another. This simple approach is very efficient in terms of run-time performance and computational overhead for two main reasons: (1) it enables the parallel computation of each formula's graph embedding," — §1

And the ambition, §1:

> "Graph RepresentAtion). NIAGRA aims to achieve a representational fidelity that surpasses previous works while" — §1

## Caveats

- **Scale and setting: first-order ATP over multiple standard datasets, IBM's reasoner ensemble,
  2023.** State-of-the-art is claimed on those datasets; none of them is a dependent-type library
  and none of the metrics is comparable to SCMD's.
- **"Efficient" is a claim about GNN inference inside a prover loop.** SCMD's premise encoding is
  materialised into the shard at build time, so this paper's efficiency argument is about a cost
  SCMD does not pay in the same place.
- **The ensemble is the paper's other half and is irrelevant here.** Do not cite the headline
  performance as evidence about the representation: the two contributions are not separated in the
  reported results.
- **No token serialisation, again.** Lane I.2 is unanimous on this: it produces vectors, not
  sequences, and the gap between the two is the whole of lane I.3.
