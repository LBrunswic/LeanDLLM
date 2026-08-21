# nagashima2018pamper — PaMpeR: Proof Method Recommendation System for Isabelle/HOL

Yutaka Nagashima (CIIRC, Czech Technical University in Prague), Yilun He (University of Innsbruck)
ASE 2018 · arXiv:1806.07239 · fetched 2026-08-17 · `pdf/1806.07239.pdf`

## Substantiates

- **The opposite end of the representation axis from every other entry in this tier, and the reason
  the review has a floor.** Every other candidate encodes term *structure* automatically — walks,
  key paths, WL labels, learned codes. PaMpeR encodes a proof state as a fixed array of booleans
  produced by **108 hand-written assertions**, each expressing something a domain expert thought
  mattered. It works well enough to ship, which is the empirical fact that keeps "just write down
  the twenty things that matter about a Lean signature" on the table as a control arm rather than a
  strawman.
- **It is the closest published analogue of what `signature_keys.py` already emits and does not
  use.** Its scalars — `n_binders` (mean 6.96), `binder_kinds` over a census of 316,131 implicit /
  263,696 instImplicit / 186,308 explicit / 691 strictImplicit, `head` (the conclusion head symbol;
  `Eq/3` alone is 40%), `n_keys`, `n_tele_keys` — are PaMpeR-style assertions in all but name. The
  review's menu candidate **C4** is the claim that these should be *encoded* rather than *counted*,
  and this paper is the precedent that a small hand-chosen feature array is a real representation.
- **The name-independence remark is a direct hit on SCMD's randomised slot names.** PaMpeR's
  assertions deliberately do not depend on user-defined constants, for the same reason SCMD's
  encoding should not depend on premise names: the developers cannot know, at feature-design time,
  which constants a future user will write. SCMD's version is stronger — the names are randomised on
  purpose — but the design principle is the same one, stated first here.

## Verified quotes

The mechanism, §III:

> "The key component of PaMpeR is its feature extractor: the extractor converts proof goals, chained facts, and proof contexts into arrays of boolean values by applying assertions to them." — §III

The count and provenance of the assertions, §III:

> "Currently we employ 108 assertions manually written in Isabelle's implementation language, Standard ML, based on" — §III

> "our expertise in Isabelle/HOL." — §III

Their two families:

> "Most of these assertions fall into two categories: assertions about proof goals themselves, and assertions about the relation between proof goals and information stored in the corresponding proof context." — §III

The name-independence, immediately after:

> "Note that PaMpeR's assertions do not directly rely on any user-defined constants because PaMpeR's developers cannot" — §III

## Caveats

- **Scale and setting: Isabelle/HOL, the Archive of Formal Proofs, 2018, and the task is
  *proof-method recommendation*, not premise selection.** It predicts which tactic to invoke, which
  in SCMD's decomposition is the decoder's job, not the premise encoder's. Cite it for the
  representation, never for the task.
- **108 assertions is a human-effort number, not a capacity number.** Nothing here says 108 is
  enough, or that a comparable Lean set would be 108, or that hand-written assertions beat learned
  features — the paper has no learned baseline of the ENIGMA or GNN kind to compare against.
- **The features are boolean.** SCMD's slot budget is measured in *tokens*, and a boolean array has
  to be serialised into tokens before it costs anything; a 20-assertion array is plausibly cheaper
  than depth8's measured 14.50 tokens, but that is arithmetic the review must do rather than inherit.
- **Recommendation for SCMD: C4 is the cheapest untested candidate on the menu and this is its
  precedent.** The telescope side is already measured (`n_tele_keys` mean 54.91) and thrown away;
  Lean's own `#discr_tree_key` discards hypotheses entirely, so anything binder-side is signal no
  `DiscrTree` consumer has ever seen.
