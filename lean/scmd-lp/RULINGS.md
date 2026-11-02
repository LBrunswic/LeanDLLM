# Maintainer instructions this package formalises, verbatim

Each entry records what the maintainer typed in the session that commissioned this package, quoted exactly,
spelling included. `Scmd/Pressures/Rulings.lean` cites these entries by heading. A ruling's provenance is
this file at a commit; the sha256 of the quoted block is what an `Observation` on the human surface carries.

## R-LP-1 — 2026-10-24 — the surface and the GPU simplification

> Copy LeanPrince2 code in a new worktree.
>
> Formalize the surface needed to rebuild LeanDLLM in Lean.
>
> Leave pytorch core GPU functionality as an actuator simplified as a real arithmetic model, neglecting the float point arithmetic error.
>
> Scmd corpus v6b is already in Lean and can thus be integrated fully.
>
> You can leverage agents and workshops at will.

Reading, recorded so it can be contested:
- "neglecting the float point arithmetic error" is the GPU link's tolerance `ε = 0` (`ScmdReal.Gpu.model0`).
- "integrated fully" is the v6b packages being required as Lean (constitution, checker, DB reader). The release
  is the corpus External's model state.

## R-LP-0 — 2026-10-23/24 — the structural choices (answers to the session's questions)

- **Structure:** follow LeanPrince 2 principles (on hyperlolipop).
- **Scope of the earlier feasibility study:** Lean-native only.
- **Worktree:** LeanDLLM off `v6/gen1`.
- **Pin:** v4.34.0 with mathlib `5ed2965`.
- **Copy:** copy all of LeanPrince2 and build Core only.
- **Corpus depth:** spec, checker and DB reader.

## R-LP-2 — 2026-10-24 — the GPU stays perfect arithmetic, permanently

> Keep gpu approximation as perfect arithmetic from now. Full fledge precision control is a LeanPTX/ML objective and a load of work of different nature.

Reading: `GpuLinkIdeal` (ε = 0) is a **permanent premise**. It is not an open item awaiting error bounds, and it
is never replayed against fp logs (doing so would refute it, stickily, by `replay_head_refuted`). Precision control
belongs to LeanPTX/LeanML, not to this package. The tree decoder's GPU link (`TreeGpuIdeal`) is the same premise.

## R-LP-3 — 2026-10-24 — two confirmations (answers to the session's questions)

- **Tree decoder's GPU link:** "R-LP-2 says the GPU stays perfect arithmetic. I extended that to the tree
  decoder's GPU link (TreeGpuIdeal) … Confirm?" → **"Yes, same ruling"**: R-LP-2 covers every GPU computation,
  the tree decoder included. `TreeGpuIdeal` is a premise by ruling, not by reading.
- **Citation check, internal names:** "Keep the rule or exempt internal names that are themselves slots?" →
  **"Exempt shown slots"**: an internal-detail name (e.g. `S.eq_3`) is outside BASE unless it is itself a slot or
  core constant of the candidate's BASE. Citing a premise the model was shown is never a failure.
