# schulz2012fingerprint — Fingerprint Indexing for Paramodulation and Rewriting

Stephan Schulz (Institut für Informatik, Technische Universität München)
IJCAR 2012, LNCS 7364 · **no arXiv preprint, so no `pdf/<id>.pdf` archive** — the author's copy is
public at eprover.org's paper index.

**Retrievable source** (checked 2026-08-17; 7 pp. author copy):

- Author's paper index: <https://wwwlehre.dhbw-stuttgart.de/~sschulz/bibliography.html>
- Direct PDF: <https://wwwlehre.dhbw-stuttgart.de/~sschulz/PAPERS/schulz_fp-index.pdf>
- Publisher: <https://doi.org/10.1007/978-3-642-31365-3_37>

```
curl -sSL -o schulz_fp-index.pdf https://wwwlehre.dhbw-stuttgart.de/~sschulz/PAPERS/schulz_fp-index.pdf
```

Quotes below are from that copy and, being outside `references/pdf/`, are **not** covered by
`tests/unit/test_refs_quotes.py`. They were checked once by hand on 2026-08-17 with
`pdftotext -q schulz_fp-index.pdf - | grep -n '<phrase>'`, which is the standing cost of a NO_PDF row.

## Substantiates

- **Menu candidate C7 — the fixed-width structural code — and the answer to
  `doc/signature-tokenization.md`'s open questions 2 and 4.** SCMD's signature encoding is
  *variable-length*: the conclusion key path has mean 31.535 keys, p90 66, p99 234, max 2,649, and
  every proposed geometry then has to decide what to do with the tail (truncate at *k*, or bucket
  the slot width and manage per-bucket overflow — measured at 52.5% of pools overflowing at a flat
  5% margin). Fingerprint indexing takes the other road: sample a **fixed, pre-chosen list of term
  positions** and record what is found at each. The width is constant by construction, which is what
  `ShardGeometry.lp`'s scalar-with-`assert_current()` shape actually wants.
- **It names what a position-sample loses, precisely.** The fingerprint at a position distinguishes
  four cases: the position holds a variable; it holds a non-variable term; it is absent but could
  exist in some instance; it is absent in the term and in every instance. That four-way distinction
  is strictly *more* than Lean's `DiscrTree` records at a `star`, and it is the mechanism behind the
  paper's soundness claim — two terms whose fingerprints are incompatible cannot be unified.
- **It is also the correct historical framing for `DiscrTree` itself.** Fingerprint indexing is
  presented as a generalisation of top-symbol hashing, in the same family as the discrimination
  trees of Graf's *Term Indexing* (LNAI 1053, Springer 1995), which the paper cites as its
  reference [1]. Lean's `Lean.Meta.DiscrTree` is an instance of that family, so SCMD's C0 is not a
  novel encoding but a fifty-year-old one, and this note is where the review says so.

## Verified quotes

The definition, abstract — the whole of C7 in one sentence:

> "We introduce fingerprint indexing, a non-perfect indexing technique that is based on short, constant length vectors of samples of term positions" — abstract

> "organized in a trie. Fingerprint indexing supports matching and unification as retrieval relations. The algorithms are" — abstract

Its place in the family, §1:

> "we present fingerprint indexing, a new, non-perfect term indexing technique that can be seen as a generalization of top symbol hashing." — §1

The four cases a sampled position resolves to, §3:

> "p is a position in t and t|p is a variable" — §3

> "p is not a position in t, but there exists an instance" — §3

## Caveats

- **Scale and setting: first-order term indexing inside E, evaluated by prover profiling, 2012.**
  There is no learning anywhere in this paper and no notion of a "good" retrieval other than
  soundness plus speed. SCMD's retrieval objective is mean-rank-of-true-deps and, eventually,
  verified pass@k — a different question about the same data structure.
- **"Non-perfect" means the index over-retrieves and the caller must filter.** For a prover that is
  free, because unification runs anyway. For SCMD there is no filter stage, so a fingerprint used as
  a *token sequence* inherits the over-retrieval as genuine ambiguity, not as a cheap pre-pass. This
  is the single most important thing not to lose when porting C7.
- **The position list is hand-chosen and problem-independent.** The paper does not learn it, and
  gives no procedure for choosing one for a new logic. A Lean version would have to pick sample
  positions over dependent-type `Expr`s, where the arity of a head symbol is not fixed across uses
  — a design step this paper does not supply.
- **The 2013 companion, `schulz2013fvindexing`, is the one to read for the *feature-vector* variant**;
  the two are different constructions by the same author and the review keeps them apart.
