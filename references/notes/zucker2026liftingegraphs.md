# zucker2026liftingegraphs — Lifting E-Graphs: A Function Isn't a Constant

Philip Zucker
2026 · arXiv:2606.22734 · fetched 2026-08-17 · `pdf/2606.22734.pdf`
**Unrefereed single-author preprint** — flagged here and in `INDEX.md`; held for the mechanism and
for the fact that it is a *third* independent approach, never for a number.

## Substantiates

- **The third distinct 2025–26 attempt at variables in e-graphs**, after
  `schneider2025slottedegraphs`' slots and `tiurin2025categoricalegraphs`' hierarchical hypergraphs.
  Its device is different again: rigid α-canonical variables obtained by *fattening* e-class
  identifiers with **thinning bitvectors**, plus lift-pulling smart constructors and a
  thinning-aware union-find. Three approaches in two years is the strongest available evidence that
  the problem is live and unsettled, which is the fact the dossier needs before pricing candidate C4
  as a build rather than an adoption.
- **Its opening sentence is the warning the whole lane rests on** — *variables are quite subtle and
  easy to get wrong* — and this project has the receipts: GAP-M2-008's universe rigidity killed a
  substrate, S3's dotted-namespace rule mis-resolved 16.2% of mathlib on the naive reading, and
  `L-6`'s binder-collision rate is still open. Anything that puts Lean binders into a new data
  structure inherits that failure surface.
- **Thinning bitvectors are, structurally, a *presence mask over the binder context*** — which is
  the same object SCMD's unused `binder_kinds` string is (one character per binder,
  `i`/`m`/`s`/`e`, over a censused 766,826 binders). Noting the correspondence is not a claim that
  they are interchangeable; it is the reason this entry is in lane C rather than filed as PL trivia.

## Verified quotes

The claim, abstract:

> "Variables are quite subtle and easy to get wrong. An approach is described to support rigid" — abstract

> "canonical variables in an e-graph. The lifting e-graph has a baked-in notion of functional lifting combinator. It is implemented by fattening the usual integer identifiers with thinning bitvectors, lift-pulling smart constructors, and a special thinning-aware union find" — abstract

## Caveats

- **Unrefereed, single-author, 2026.** The library has precedent for holding such entries (Tier
  G.6's two mHC parameterisation preprints) under an explicit rule: they may ground a *mechanism*
  description and never an empirical claim, and no number from them may reach `whitepaper.md` or
  `config/gates.toml`. The same rule applies here.
- **No evaluation reported in a form comparable to the other two approaches**, so the dossier must
  not rank the three by performance — only note that three exist and that they disagree about the
  representation.
- **Lambda calculus, not dependent type theory** — the same limit as its two siblings, and the
  reason all three are filed as "the capability is new, so this is a build".
- **Read it after `willsey2020egg` and `schneider2025slottedegraphs`**, not before; on its own it is
  a variation without the baseline.
