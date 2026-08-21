# blaauwbroek2024lgarsurvey — Learning Guided Automated Reasoning: A Brief Survey

Lasse Blaauwbroek, David Cerna, Thibault Gauthier, Jan Jakubův, Cezary Kaliszyk, Martin Suda,
Josef Urban (Czech Technical University in Prague; IHES; University of Innsbruck)
2024 · arXiv:2403.04017 · fetched 2026-08-17 · `pdf/2403.04017.pdf`

## Substantiates

- **The lane's own map, written by the people who built most of it.** It places SCMD's question —
  how do you turn a formula into something a learner can read — as §3, *before* any learning
  method, and it says representation is the thing that decides the outcome. That is the framing
  `doc/signature-tokenization.md` arrived at independently and the review can now cite rather than
  assert.
- **It supplies the historical ordering the review needs**: symbol overlap and rarity (MePo, SInE)
  → subterms with normalisation (`kaliszyk2012flyspeck`) → term walks (`jakubuv2017enigma`) →
  semantic model-based features → term graphs. SCMD's `DiscrTree` key path sits between rungs two
  and three: it is a normalised structural walk, but a single path rather than a multiset of them.
- **It names TF-IDF weighting as what made the string-feature representations work**, which is the
  bridge to `scmd/data/bm25.py`. SCMD's hybrid arm is BM25 over signature terms, and BM25 is the
  saturating successor of TF-IDF; that this lane converged on the same weighting is corroboration
  that a bag-of-structural-terms consumer is the field's default, not an SCMD shortcut. It is also
  what makes GAP-M2-002's finding — no interior `k1` optimum for lexical terms, but interior optima
  at **k1 = 6.0** (`signature_d4`) and **k1 = 10.0** (`signature_d8`) for typed terms — worth
  reading rather than dismissing: term-frequency saturation behaves differently on structural atoms
  than on Lean source tokens.

## Verified quotes

Where the field started, §2:

> "The early non-learning systems typically focus on symbols and symbolic features in the formulas, with MePo and SInE using metrics such as symbolic overlap (Jaccard index) and symbol rarity" — §2

> "later adding more complicated syntactic features such as term walks and also semantic model-based features" — §2

Representation as the first-class question, §3:

> "methods for classifying mathematical expressions, analogously, proper representation is essential to extracting the necessary semantic notions." — §3

The syntactic-feature lineage, §3.1:

> "the work on premise selection started with syntactic characterizations of conjectures and premises. The early methods extend the extraction of symbols" — §3.1

> "by using subterms as additional features, applying various normalizations to them to increase the feature matching between the formulas, and using syntactic representation of types and their connections." — §3.1

The normalisation menu, restated by the survey:

> "included features based on the subterms normalized by replacing variables by their types, their de Bruijn numbers, or merging all variables." — §3.1

The weighting, and why it mattered:

> "The above approach resulted in many unique features, for which various feature weighting schemes were explored for" — §3.1

> "cient use with the premise selection predictors. The most e" — §3.1

> "cient schemes were based on the linguistic TF-IDF" — §3.1

Term graphs, and what they buy:

> "through term graphs were considered. Adding such features again allows the abstraction of the global term structure and better sharing of such automatically created concepts/features between the statements." — §3.1

## Caveats

- **A survey, so nothing in it is a primary measurement.** Every number it reports belongs to a
  cited paper, and the review should quote the primary source where one is in this tier.
  It is here for the taxonomy and for the ordering.
- **Its subject is saturation-style and tableau ATP guidance plus hammer premise selection**, in
  first-order and simply-typed higher-order settings. Lean's dependent type theory appears only
  glancingly, and the survey has no notion of a token budget, a masked-diffusion decoder, or a
  fixed-width premise slot.
- **`pdftotext` splits this PDF's ligatures inconsistently** (the "efficient"/"first" family), which
  is why two fragments above are quoted around the break rather than across it. That is an artifact
  of the extraction, not of the paper.
- **The de Bruijn normalisation it lists is unexplored in SCMD and unexplored here.** The survey
  names it as one of three variable-normalisation options; neither this survey nor
  `kaliszyk2012flyspeck` reports it as a winner, so the review records it as an open arm rather
  than a recommendation.
