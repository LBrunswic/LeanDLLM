# jakubuv2020enigmaanon — ENIGMA Anonymous: Symbol-Independent Inference Guiding Machine (system description)

Jan Jakubův, Karel Chvalovský, Miroslav Olšák, Bartosz Piotrowski, Martin Suda, Josef Urban
(Czech Technical University in Prague; IHES)
IJCAR 2020 · arXiv:2002.05406 · fetched 2026-08-17 · `pdf/2002.05406.pdf`

## Substantiates

- **The direct answer to SCMD's randomised slot names, and the source for menu candidate C1.** SCMD
  decided on 2026-08-01 that every `BASE` slot carries a randomised, Lean-conventional name, so a
  premise's real mathlib name is a string the model never sees. Any encoding that leans on constant
  names is therefore leaning on something the deployment distribution does not supply. This paper
  states the property that fixes it — *symbol-independence* — and gives the cheapest known
  construction: substitute each function symbol of arity *n* by a single abstract name determined by
  *n* alone, and each predicate symbol of arity *m* likewise. Two clauses that differ only by a
  consistent renaming then have **identical** feature vectors, by construction rather than by
  training.
- **It prices the trade honestly, which is the part SCMD needs.** Anonymisation merges features, so
  the representation loses the ability to separate symbols the names would have separated. The paper
  says so in the same breath as the construction, and compensates with statistics rather than
  pretending nothing was lost. SCMD's key path is measured at **0.30234 const** — that fraction is
  exactly what C1 would abstract, and the review must present the merge as the cost it is.
- **`references/lean/notes/signature-keys.md` — the `star` fraction has a sibling here.** Lean's
  `DiscrTree` already anonymises *variables* (to `star`, 65.305% of the path). C1 extends the same
  move one step further, to constants. The two are the same idea applied at two levels, and this is
  the paper that makes the second level a citable design rather than an invention.

## Verified quotes

The property, §1:

> "symbol-independence we mean that no information about the symbol names is used by the learned guidance. In particular, if all symbols in a particular ATP problem are consistently renamed to new symbols, the learned guidance will result in the same proof search and the same proof modulo the renaming." — §1

The construction, §3 (the arity substitution itself; the two abstract names it introduces are quoted
in prose above rather than inside this block, because the paper writes them in quotation marks):

> "New Symbol-Independent Features: We develop a feature anonymization method based on symbol arities." — §3

The cost, in the paper's own words, immediately after:

> "Such features lose the ability to distinguish different symbol names, and many features are merged together. Vector representations of two clauses with renamed symbols are clearly equal." — §3

The abstract's summary of both halves — the engineered arm and the learned arm:

> "not depend on consistent symbol names across problems. For the gradientboosting guidance, we manually create abstracted features by considering arity-based encodings of formulas. For the neural guidance, we use symbol-independent graph neural networks (GNNs) and their embedding of the terms and clauses." — abstract

## Caveats

- **Scale and setting: E on Mizar Mathematical Library problems, 2020, first-order clausal.** SCMD
  is dependent type theory with implicit and instance-implicit binders, and its "symbols" carry
  universe levels and typeclass structure that a first-order arity does not summarise. An arity-only
  abstraction is strictly cruder here than there.
- **This is a system description, not a controlled ablation of anonymisation.** It reports that the
  anonymous methods are competitive and complementary on a large benchmark; it does not isolate "how
  much does anonymisation cost on its own", because the anonymous and named arms also differ in
  classifier. Do not quote a delta from it.
- **Arity is not enough on its own and the paper knows it** — it adds variable and symbol statistics
  precisely because arity-anonymised clauses collide. Any SCMD version of C1 inherits that
  obligation: an arity-only key path will merge premises that the ranking has to separate, and the
  compensating signal has to come from somewhere (the telescope side, candidate **C4**, is the
  obvious untapped source, since `signature_keys.py` already counts 766,826 binders it never
  encodes).
- **Recommendation for SCMD: C1 is cheap enough to measure rather than argue about.** It is a
  rendering change in `signature_keys.py`'s `Key` printer plus a re-run of the two existing sweeps —
  no new Lean pass, no new artifact — and the outcome is decision-relevant either way, because
  randomised names are already committed.
