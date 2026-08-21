# willsey2020egg — egg: Fast and Extensible Equality Saturation

Max Willsey, Chandrakana Nandi, Yisu Remy Wang, Zachary Tatlock (University of Washington),
Oliver Flatt, Pavel Panchekha (University of Utah)
POPL 2021 · arXiv:2004.03082 · fetched 2026-08-17 · `pdf/2004.03082.pdf`

## Substantiates

- **The canonical data structure for the thing the maintainer named: the combinatorics of rewriting
  a term with a set of lemmas.** An e-graph represents a congruence relation over many expressions,
  compactly, by sharing sub-terms — an exponential set of equivalent programs in space that grows
  with the *sharing*, not with the enumeration. SCMD's task is "choose which premise, oriented how,
  plugged where" over a presented `BASE` of `K` premises; equality saturation is what that
  combinatorial space is called in programming languages, and it has a mature implementation.
- **Its provenance closes a loop this project keeps rediscovering.** E-graphs were *originally
  developed for automated theorem provers* and were later repurposed for compiler optimisation; the
  paper says so in its own first paragraph. So round 1's finding — that Lean's `DiscrTree` is
  fifty-year-old term indexing — has a sibling: the structure that represents *equalities between*
  terms comes from the same place, and the PL community has spent a decade making it fast while the
  ITP-ML community was building GNNs.
- **The two contributions are what make it usable rather than a curiosity.** *Rebuilding* amortises
  invariant restoration to match equality saturation's actual workload, and *e-class analyses* let a
  domain-specific analysis ride along inside the e-graph instead of being bolted on. For SCMD the
  second is the interesting one: a Lean-side analysis (does this e-class's term typecheck against
  the goal? is it admissible under `AMBIENT_V1`?) is exactly the shape an e-class analysis takes.
- **It is also where the `star` question leads if pushed.** An e-graph's whole efficiency comes from
  representing equal sub-terms **uniquely**, which is `blaauwbroek2024hashingcontext`'s canonical
  hash used as a data structure rather than as a comparison. Round 1 established the hash; this is
  what it is for.

## Verified quotes

What an e-graph is and where it came from, abstract:

> "An e-graph efficiently represents a congruence relation over many expressions. Although they were originally developed in the late 1970s for use in automated theorem provers, a more recent technique known as equality saturation repurposes e-graphs to implement state-of-the-art, rewrite-driven compiler optimizations and program synthesizers." — abstract

The gap it closes, abstract:

> "However, e-graphs remain unspecialized for this newer use case. Equality saturation workloads exhibit distinct characteristics and often require ad hoc e-graph extensions to incorporate transformations beyond purely syntactic rewrites." — abstract

The two contributions, abstract:

> "A new amortized invariant restoration technique called rebuilding takes advantage of equality saturation's distinct workload, providing asymptotic speedups over current techniques in practice. A general mechanism called e-class analyses integrates domain-specific analyses into the e-graph, reducing the need for ad hoc manipulation." — abstract

The library, abstract:

> "We implemented these techniques in a new open-source library called egg. Our case studies on three previously published applications of equality saturation highlight how egg's performance and flexibility enable state-of-the-art results across diverse domains." — abstract

The mechanism, §1:

> "extend union-find" — §1

> "to compactly represent equivalence classes of expressions while maintaining a key invariant: the equivalence relation is closed under congruence." — §1

> "equality saturation constructs an e-graph" — §1

> "that represents a large set of programs equivalent to" — §1

> "and then extracts the" — §1

> "program from" — §1

> "The e-graph is grown by repeatedly applying pattern-based rewrites." — §1

## Caveats

- **Scale and setting: compiler optimisation and program synthesis, POPL 2021.** The case studies
  are floating-point accuracy (Herbie), CAD and linear algebra — no formal mathematics, no
  dependent types, and no learning anywhere in the paper.
- **Plain e-graphs have no support for binders**, which is the whole reason
  `schneider2025slottedegraphs` and `tiurin2025categoricalegraphs` exist. A Lean `Expr` is nothing
  *but* binders. Cite this for the structure and the vocabulary; cite the successors for whether it
  can hold a lambda term at all.
- **Rewrites are supplied, not learned.** Equality saturation needs a rewrite *rule set*, and
  mathlib's ~97,393-lemma default simp set is not a rule set in that sense — it is a tactic's
  database with its own confluence and termination story. What a Lean rule set for an e-graph would
  be is unaddressed here and is a genuine design question the dossier must not skip.
- **`egg` is Rust**, so adopting it is a dependency decision, not an import. Under the maintainer's
  "ignore contracts" instruction the dossier ranks it on merit and records that fact as a line item;
  the repo goes to Tier D, pinned and read rather than installed.
