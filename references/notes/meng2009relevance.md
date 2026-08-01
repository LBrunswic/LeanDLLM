# meng2009relevance — Lightweight Relevance Filtering for Machine-Generated Resolution Problems

Jia Meng (NICTA), Lawrence C. Paulson (Cambridge)
Journal of Applied Logic 7(1):41–57, 2009 · DOI 10.1016/j.jal.2007.07.004

**No local PDF** — a journal article, not an arXiv preprint. The second of two references without a
`pdf/` copy (the other is `robertson2009bm25`). The author copy the quotes below were taken from is
public and stable: `https://www.cl.cam.ac.uk/~lp15/papers/Automation/filtering.pdf`.

## Substantiates

- **whitepaper §7.1 — the `retrieval-hard` tier's instrument.** §7.1 scores premises with BM25 and
  cautions that *"default `k1`/`b` are tuned for prose"*. This is the interactive-theorem-proving
  precedent for lexical relevance scoring over *formal* statements: MePo, the filter Isabelle's
  Sledgehammer has shipped since 2009 and the baseline every learned premise selector is measured
  against (`mikula2024magnushammer`, `zhu2025premise`).

## Verified quotes

> "Irrelevant clauses in resolution problems increase the search space, making it hard to find proofs
> in a reasonable time. Simple relevance filtering methods, based on counting function symbols in
> clauses, improve the success rate for a variety of automatic theorem provers and with various
> initial settings." — abstract

The score itself — a coverage ratio, fully normalised by clause length:

> "If a clause mentions n functions, of which m are relevant, then the clause receives a score
> (relevance mark) of m/n. The clause is rejected unless its score exceeds a given pass mark, a real
> number between 0 and 1." — §4

On iteration and the tightening acceptance threshold:

> "If a clause is accepted, all of its functions become relevant. Iterate this process until no new
> clauses are accepted. To prevent too many clauses from being accepted, somehow the test must
> become stricter with each iteration." — §4

> "we increase the pass mark after each successive iteration by the formula p′ = p + (1 − p)/c,
> where c is an arbitrary convergence parameter." — §4

On rarity weighting, which is the part that bears on the idf decision:

> "Some functions are common while others are rare. An occurrence of a rare function would seem to
> be a strong indicator of relevance, while its very rarity would ensure that not too many new
> clauses are included. In the relevance quotient m/n, we boost m to take rarity into account.
> while leaving n to denote the total number of functions." — §4.5 *(sic — the stray full stop is
> in the original)*

> "This strategy requires a suitable frequency function, which calculates the weight of a symbol
> according to the number of its occurrences in the entire set of axiom clauses." — §4.5

> "The relevance mark of a clause C calculated by clause_mark is not the percentage of relevant
> functions in C any more. Instead, we use func_weight function to compute the sum of relevant
> functions' marks weighted by their frequencies." — §4.5

## Why it belongs in the library

**It answers the "is BM25 a prose transplant?" objection with fifteen years of production use.** The
worry in §7.1 and in `robertson2009bm25`'s note is that a bag-of-words scorer tuned on English
prose might be the wrong instrument for short, symbol-dense, boilerplate-heavy formal statements.
MePo is a bag-of-symbols scorer built *for* formal statements from the start, and its two
load-bearing choices are the two `scmd/data/bm25.py` makes:

- **Rarity weighting.** MePo weights a shared symbol by its inverse frequency in the fact base. That
  is idf, arrived at independently from the ITP side. It is the direct precedent for S7's clamped
  Robertson–Sparck-Jones idf, and it says the term that matters over a formal corpus is symbol
  rarity rather than document length.
- **Symbols, not words.** MePo counts *function symbols*; S7's documents are the rendered
  `name : type` slot text, tokenised the way the shard carries it. Same object, different
  granularity.

**And it explains the shape S7's sweep already measured.** MePo's relevance mark is `m/n` — matched
symbols over the clause's *total* symbol count — so it is **fully normalised by document length**
(BM25's `b = 1`, not the prose default 0.75) and it has **no term-frequency saturation term at all**
(no `k1`). The reason is a property of the corpus rather than a tuning choice: over a fact base a
long statement that shares four symbols with the goal is not four symbols' worth of relevant because
it had more chances to share them, and a repeated symbol is a repeated occurrence of the same
object, so saturating it is wrong.

S7's `k1`/`b` grid, run over the real premise universe, reports exactly those two shapes —
**GAP-M2-002**: `b`'s argmin sits at the 1 boundary, and mean-rank-of-true-deps improves
monotonically in `k1` (9,397 at `k1=2` → 8,698 at `k1=20`, the committed re-measured series), so the shipped `k1 = 20` is the
flattest point of a plateau and effectively disables saturation. Two independent routes to the same
instrument seventeen years apart.

**Record it as a corroboration, not a prediction.** The sweep ran before this note was written. A
number that agrees with a source found afterwards is weaker evidence than one written down first —
that is WR-11's distinction, and it costs one word to keep. What MePo does *not* settle is
GAP-M2-002's open half: which end of the ranking the distractor tier should be tuned for, given
recall@10 peaks at `k1 = 3.0` while mean rank keeps improving and `retrieval-hard` draws from the
head. MePo's pass mark selects the head, but it selects premises to *help* a prover — this tier's
exact inverse — so it is not evidence either way. S16's re-decision against verified pass@1 stands.

**Where the two designs diverge, and it matters for S7.** MePo is *iterative and goal-driven*: it
starts from the conjecture's symbols, accepts a round of facts, adds their symbols to the relevant
set, and repeats with a stricter pass mark. S7's BM25 is single-shot. The iterative form is what
lets MePo reach a premise that shares nothing with the goal but shares everything with a premise
that does — the transitive case a single-shot lexical scorer structurally cannot see, and the exact
case §7.1 worries about (*"two statements can be semantically near-identical with disjoint surface
tokens"*). That is not an argument for adopting MePo at S7; it is the concrete statement of what a
single-shot lexical tier misses, and the cheap experiment — score a second round seeded by round
one's top-k — needs no trained model, unlike `mikula2024magnushammer`'s dense route.

## Caveats

- **Isabelle/HOL clauses translated for resolution provers, not Lean 4 statements.** Its unit is a
  clause in first-order form after translation; SCMD's is a dependently-typed statement rendered as
  source. Type-class boilerplate, implicit binders and unicode notation have no analogue in the 2009
  setting.
- **Its objective is a hammer's, not a distractor sampler's.** MePo selects facts to *help* a prover
  succeed; §7.1 selects the top-scoring facts that are *not* dependencies precisely so they mislead.
  The scorer is shared, the acceptance direction is inverted — the same relationship
  `karpukhin2020dpr` has to §7.1.
- **Superseded as a selector, not as evidence.** Learned selectors beat MePo comfortably
  (`mikula2024magnushammer`: 59.5% vs Sledgehammer's 38.3% on PISA). It is cited here for what a
  lexical filter over formal statements is *for* and how it is built, not as a recommended tier.
