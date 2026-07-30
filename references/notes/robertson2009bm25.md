# robertson2009bm25 — The Probabilistic Relevance Framework: BM25 and Beyond

Stephen Robertson, Hugo Zaragoza
Foundations and Trends in Information Retrieval, Vol. 3, No. 4 (2009), pp. 333–389
DOI 10.1561/1500000019

**No local PDF** — this is a paywalled monograph, not an arXiv preprint. It is the only reference in
the library without a `pdf/` copy.

## Substantiates
- **whitepaper §7.1** — the `retrieval-hard` distractor tier: "top-scoring non-dependencies under
  BM25 over statement text".

## Relevance
- Canonical specification of BM25 (term saturation `k1`, length normalisation `b`, IDF weighting).
  The parameters matter for §7.1: BM25 over Lean *statement text* is unusual — statements are short,
  symbol-dense, and share heavy boilerplate (`{m n : ℕ}`), so default `b`/`k1` tuned for prose may
  behave poorly. Worth tuning or at least reporting the settings used.
- For the practice of mining BM25 top-ranked non-answers as hard negatives, see `karpukhin2020dpr`,
  which is the applied precedent and does have a local PDF.

## Caveats
- BM25 is **lexical**. Two Lean statements can be semantically near-identical with disjoint surface
  tokens (notation, namespace abbreviation), and conversely share tokens while being unrelated. A
  purely lexical `retrieval-hard` tier may therefore be *easier* than intended. Consider adding a
  dense-retrieval tier (cf. `xin2025realprover`'s LeanSearch-PS) to make it genuinely hard.
