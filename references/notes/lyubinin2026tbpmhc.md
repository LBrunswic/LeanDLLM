# lyubinin2026tbpmhc — TBP-mHC: full expressivity for manifold-constrained hyper connections through transportation polytopes

Anton Lyubinin (no institutional affiliation given; contact address is a personal mail domain)
arXiv:2605.21724 · 2026-05-20 · fetched 2026-08-07 · `pdf/2605.21724.pdf`

> **Provenance flag, stated first because it changes how this entry may be used.** This is an
> **unrefereed single-author preprint** with no stated affiliation and no large-scale empirical
> validation. It is in the library for one thing only: it is the clearest published statement of the
> *cost menu* for the doubly-stochastic constraint, and that part is a mathematical claim which can
> be checked rather than an empirical one which must be trusted. **No number from this paper should
> reach `whitepaper.md` or `config/gates.toml`.** Compare `references/DISCREPANCIES.md`'s standing
> rule that a source narrates itself.

## Substantiates

- **whitepaper §5.2 / §5.4 — what the mHC constraint costs per step**, which is the question anyone
  implementing `xie2025mhc` on one GPU has to answer before anything else, and which mHC's own paper
  answers only in aggregate (6.7%, after DeepSeek's kernel programme).

## Verified quotes

> "Hyper-Connections (HC) improve residual networks by introducing learnable mixing across multiple
> residual streams, but" [...] "unconstrained mixing leads to training instability." — Abstract

> "Manifold-Constrained Hyper-Connections (mHC) address this by enforcing approximate double
> stochasticity via Sinkhorn normalization, while mHC-lite ensures exact constraints through convex
> combinations of permutation matrices at the cost of factorial complexity." — Abstract

> "We propose Transportation Birkhoff Polytope (TBP) parameterizations and their Recursive variants
> (RTBP), which construct exactly doubly stochastic mixing matrices" — Abstract

## The menu, which is why the entry exists

Read as a table, the abstract prices four ways of getting a doubly stochastic `n × n` mixing matrix:

| parameterisation | exactness | cost | expressivity |
|---|---|---|---|
| **mHC** (Sinkhorn-Knopp) | **approximate** — finite iterations | iterative, per layer per step | full |
| **mHC-lite** (convex combination of permutations) | exact | **factorial** in `n` | full |
| **KromHC** (Kronecker-factorised) | exact | cheap | restricted submanifold |
| **TBP / RTBP** (this paper) | exact | no iteration | claimed full, `(n−1)²` d.o.f. |

**Two facts here are worth carrying whoever is right about the fourth row.** First, mHC's constraint
is *approximate*: Sinkhorn normalisation run for a finite number of iterations does not land exactly
on the Birkhoff polytope, so mHC's own identity-conservation argument holds to a tolerance rather
than exactly — `dandachi2026gomhc` makes the same observation independently. Second, at `n = 4` —
the expansion rate every empirical result in this lane uses — the whole question is small: `n! = 24`
and `(n−1)² = 9`, so mHC-lite's "factorial complexity" is 24 coefficients per layer. **The
parameterisation debate is a large-`n` debate, and nothing in this lane has measured `n > 8`.**

That is the practical conclusion for SCMD, and it points away from this paper rather than towards
it: at the only expansion rates anyone has evidence for, the constraint is cheap under every
parameterisation, and the binding cost is the one `xie2025mhc` §3.2 measured — memory traffic on the
`n`-wide residual stream, not the algebra of the mixing matrix.
