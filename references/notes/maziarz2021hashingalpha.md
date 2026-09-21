# maziarz2021hashingalpha — Hashing Modulo Alpha-Equivalence

Krzysztof Maziarz, Tom Ellis, Alan Lawrence, Andrew Fitzgibbon, Simon Peyton Jones
(Microsoft Research, Cambridge)
PLDI 2021 · arXiv:2105.02856 · fetched 2026-08-17 · `pdf/2105.02856.pdf`

## Substantiates

- **The correction to the assumption a Lean reader will make first: de Bruijn indexing does not
  solve subterm α-equivalence.** Lean's `Expr` represents bound variables by de Bruijn index, so it
  is natural to assume that any structural code SCMD derives from it is α-invariant by
  construction. The paper says explicitly that switching to de Bruijn indexing does *not* solve the
  problem, and shows why in §2.4: under de Bruijn, two subterms that should be shared can look
  different because their indices are relative to different enclosing binder depths, and two that
  should *not* be shared can look identical — false positives that cannot be removed by unique
  naming, because with de Bruijn there are no binders to name. This is the single most useful
  correction in lane I.5 for this project.
- **It establishes the cost of doing it properly** — `O(n(log n)²)`, later improved to `O(n log n)`
  by `blaauwbroek2024hashingcontext` — and the technique: a weak commutative hash combiner used at
  exactly one point, proved nevertheless to give low collision probability. Cheap enough that
  "canonical subterm identity" is an available primitive for candidate **C5** rather than an
  aspiration.
- **It also documents that this was an unsolved gap in the wider literature as of 2021**, which is
  the kind of statement `references/SOLUTIONS.md`'s "searched, and nothing exists" section exists
  to record: the CSE and program-fragment-hashing literatures barely mention the problem.

## Verified quotes

The contribution, abstract:

> "a new, asymptotically efficient way to hash modulo alphaequivalence. A key insight of our method is to use a weak (commutative) hash combiner at exactly one point in the construction, which admits an algorithm with" — abstract

> "time complexity. We prove that the use of the commutative combiner nevertheless yields a strong hash with low collision probability. Numerical benchmarks attest to the asymptotic behaviour of the method." — abstract

**The de Bruijn correction**, §1:

> "Somewhat surprisingly, the CSE literature barely mentions the challenge of hashing modulo" — §1

> "One might wonder whether switching to de Bruijn indexing would solve the problem, but it does not, as we show in Section 2.4." — §1

Why unique naming cannot rescue it, §2.4:

> "This has two occurrences of" — §2.4

> "which might be great for structure sharing, but is wrong for CSE." — §2.4

> "these false positives cannot be eliminated by giving every binder a unique name" — §2.4

> "with de Bruijn there are no binders!" — §2.4

And the engineering cost of the de Bruijn representation itself, §2.4:

> "using de Bruijn indexing as the internal representation of an expression in a compiler incurs serious costs of its own, because terms need to be repeatedly traversed as they are substituted under other binders, to adjust their" — §2.4

The problem statement, §1:

> "This paper addresses the problem of hashing abstract syntax trees while respecting alpha equivalence." — §1

## Caveats

- **Scale and setting: compiler common-subexpression elimination, PLDI 2021.** The benchmarks are
  asymptotic-behaviour benchmarks, not learning experiments; nothing here is about representation
  quality for a downstream model.
- **Ordinary α-equivalence, not context-sensitive.** The successor
  (`blaauwbroek2024hashingcontext`) shows that the ordinary notion equates too few or too many
  subterms in context, which is precisely SCMD's situation when a depth-*k* code slices a subterm
  out of a premise's type. Read the two together, successor first.
- **The de Bruijn argument is about *sharing/CSE*, and the mismatch it identifies is between
  syntactic identity and semantic sharing.** SCMD's use of `Expr` is not CSE, so the concrete
  failures in §2.4 are not automatically SCMD's failures — what transfers is that the invariance a
  reader expects from de Bruijn is narrower than they think, and that any claim of α-invariance for
  a subterm-level code needs checking rather than assuming.
- **No connection to graph learning is made in this paper.** The bridge is the successor's
  bisimulation theorem; this note is the prerequisite.
