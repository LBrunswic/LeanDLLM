# schulz2013fvindexing — Simple and Efficient Clause Subsumption with Feature Vector Indexing

Stephan Schulz (Institut für Informatik, Technische Universität München)
In *Automated Reasoning and Mathematics: Essays in Memory of William W. McCune*, LNAI 7788,
Springer 2013 · **no arXiv preprint, so no `pdf/<id>.pdf` archive** — the author's copy is public at
eprover.org's paper index.

**Retrievable source** (checked 2026-08-17; 23 pp. author copy):

- Author's paper index: <https://wwwlehre.dhbw-stuttgart.de/~sschulz/bibliography.html>
- Direct PDF: <https://wwwlehre.dhbw-stuttgart.de/~sschulz/PAPERS/Schulz2013-FVI.pdf>
- Publisher: <https://doi.org/10.1007/978-3-642-36675-8_3>

```
curl -sSL -o Schulz2013-FVI.pdf https://wwwlehre.dhbw-stuttgart.de/~sschulz/PAPERS/Schulz2013-FVI.pdf
```

Quotes below are from that copy and, being outside `references/pdf/`, are **not** covered by
`tests/unit/test_refs_quotes.py`; they were hand-checked once on 2026-08-17.

## Substantiates

- **The second half of menu candidate C7, and the one whose shape is closest to what SCMD already
  emits.** `signature_keys.py` records, per premise, a handful of scalars beside the key path —
  `n_keys`, `n_tele_keys`, `n_binders`, `binder_kinds`, `head` — and then encodes only the path.
  Those scalars *are* a feature vector in this paper's sense: cheap, order-free numeric summaries
  whose comparison soundly bounds a relation you would otherwise have to compute term by term. The
  paper is the argument that such a vector is worth its width.
- **The `is easy to implement` clause is load-bearing for the review's cost column.** C3 (a WL
  relabelling of the `Expr` DAG) and C6 (learned codes) both need machinery SCMD does not have; C7
  in this form needs a counter. When the review ranks candidates by cost-to-first-measurement, this
  is the paper that puts the fixed-width family at the cheap end.
- **The adaptivity clause matters more than it looks.** Restricting *which* features enter the index
  makes the same machinery work modulo AC theories, or degrade to set subsumption. Translated: the
  feature list is a tuning surface with a known monotone trade — fewer features, coarser index, less
  work. That is precisely the knob `doc/signature-tokenization.md`'s bucketing question needs and
  its depth ladder does not have, because truncating a *path* at depth *k* removes the deep
  structure while truncating a *feature list* removes chosen features.

## Verified quotes

The construction and its properties, abstract:

> "This paper describes feature vector indexing, a new, nonperfect indexing method for clause subsumption. It is suitable for both" — abstract

> "all subsumed clauses in a set) subsumption. Moreover, it is easy to implement, but still yields excellent performance in practice." — abstract

The tuning surface, abstract, immediately after:

> "by restricting the selection of features used in the index, our" — abstract

> "with only minor loss of efficiency. Alternatively, the feature selection can" — abstract

> "be restricted to result in set subsumption." — abstract

Why indexing is worth anything at all here, §1:

> "the sheer number of possible subsumption relations to test for means that a prover can spend a significant amount of time" — §1

## Caveats

- **Scale and setting: clause subsumption in a first-order saturating prover, profiled on TPTP,
  2013.** The retrieval relation is *subsumption*, which has no analogue in SCMD; the transferable
  content is the data structure and its cost profile, not the task.
- **The paper's success criterion is a sound over-approximation** — the index must never miss a real
  subsumer, and may return spurious candidates freely. SCMD's ranking has no soundness obligation
  and no filter stage, so "non-perfect" is a cost here where it is free there. Same warning as
  `schulz2012fingerprint`, and it applies to both.
- **Nothing here is learned or trained**, and the feature list is chosen by the implementer. A
  Lean-side feature list would have to be designed, and the obvious candidates — binder-kind counts,
  head arity, path length — are already emitted by `signature_keys.py` and already unused.
- **Subsumption is NP-complete and the paper says the worst case is rare in practice.** That is an
  empirical claim about prover workloads, not about mathlib, and it does not license any statement
  about SCMD's premise universe.
