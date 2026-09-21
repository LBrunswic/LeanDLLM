# kaliszyk2012flyspeck — Learning-Assisted Automated Reasoning with Flyspeck

Cezary Kaliszyk, Josef Urban
Journal of Automated Reasoning 53(2), 2014 · arXiv:1211.7012 (v3, 2014) · fetched 2026-08-17 ·
`pdf/1211.7012.pdf`

## Substantiates

- **The single most decision-relevant passage in this tier for SCMD's `star` fraction.** Lean's
  `DiscrTree` replaces every variable and every metavariable with one `star` key, and
  `signature_keys.json` measures that at **0.65305 of every emitted key** — nearly two thirds of the
  representation is a symbol that says only "something was here". This paper ran the experiment of
  varying exactly that choice, over a typed higher-order library, for premise selection: four
  versions of variable normalisation, from "all variables get one name" (the coarsest, and Lean's
  `star`) upward. Its statement of the trade-off is the paragraph the review should quote in full,
  because it names both horns.
- **It is also the origin of the subterm-set representation that `blaauwbroek2024lgarsurvey`
  reports as the field's starting point** — a formula characterised by the set of its normalised
  subterms and types, as strings. That is a bag of structural features over a *typed* logic, which
  is closer to SCMD's setting than any first-order clausal work in this lane, and it is what
  `sig_terms_factory`'s bare-and-depth-prefixed atoms already approximate.
- **`doc/signature-tokenization.md` §3 — the type channel.** The characterisation normalises type
  variables to one variable and *keeps the types*: `Areal^A->bool` is a feature. SCMD's key path
  carries no type information about binders at all, which is menu candidate **C4** again, arriving
  from a second direction.

## Verified quotes

The representation, §5:

> "the most obvious characterization that already works well in large libraries is the" — §5

> "set of symbols appearing in the conjecture." — §5

> "In this work, characterization of HOL formulas by all their subterms (found useful in MaLARea) was used, and adapted to the typed HOL logic." — §5

How the characterisation is built, §5 — the five steps, of which two are normalisations:

> "Normalizing all type variables to just one variable A." — §5

> "Replacing (normalizing) all term variables with their normalized type." — §5

> "Collecting all (normalized) types and their component types recursively." — §5

> "Collecting all (normalized) atomic formulas and their component terms recursively." — §5

**The trade-off, stated in the paper's own words** — this is the `star` question:

> "The normalization of variable names is an interesting topic. It is good if the premise selectors can notice some similarity between two terms with variables," — §5

> "which is hard (when using strings) if the variables have different names. On the other hand, total normalization to just one generic variable name removes also the information that the variables in a particular subterm were (not) equal." — §5

> "terms with differently typed variables should be more distant from each other than those with the same variable types. In total, four versions of variable normalization were tested" — §5

The coarsest arm — the one Lean's `star` implements:

> "All free and bound variables are given the same name A0. This encoding" — §5

> "is the most liberal, i.e., the resulting equality relation on the features is the coarsest one, allowing the premise selectors to see many similarities." — §5

## Caveats

- **Scale and setting: HOL Light, the Flyspeck development, 14,185 theorems, 2012–2014.** That is
  roughly a tenth of mathlib's declaration count and a different logic — simple type theory with
  rank-1 polymorphism, no dependent types, no typeclass instances, no universe levels. Lean's
  `instImplicit` binders (263,696 of 766,826 in SCMD's measured census) have no counterpart here.
- **The paper does not report a clean per-normalisation ranking that SCMD can inherit.** Four
  variants were tested; the review must cite the *trade-off* it articulates, not a winner, and must
  not imply that a finer variable normalisation is known to help. That is precisely the experiment
  SCMD has not run, and saying so is the honest output.
- **The headline 39% is a hammer figure over Flyspeck in a bootstrapping evaluation**, not a premise
  ranking metric, and it is incomparable to `signature_ranking.json`'s mean-rank-of-true-deps or to
  anything SCMD gates on.
- **String features, not tokens.** The features are strings consumed by k-nearest-neighbour and
  naive Bayes with TF-IDF weighting. SCMD's consumer is a transformer over a bounded token budget,
  and a representation that is free as a sparse string set can be unaffordable as a token sequence
  — which is the whole subject of `signature_tokens.json`.
