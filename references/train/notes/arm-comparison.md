# The matched pilot pair — the first internally-matched pass@1

**Consumer:** **R4**, the gate that kills the project · `[S17]`'s pre-registered comparison rows ·
`scmd/eval/gate.py` · `plan/P8-gate/`.

**Probe:** `TV-pilot-arm-gap`. **Reading:** `doc/r4-pilot-comparison.md`.

## The measurement

200 targets, `file` split, n = 4, T = 0.7, seed 0, one host. **SCMD 0.10750 · AR 0.18125**, gap
**+7.375 pp to AR**, exact McNemar **b = 6 / c = 17, p = 0.03469** — recomputed by the probe from the
200 per-target cells rather than read from the fixture's headline, so a copied number certifies
nothing.

## What it is not

**Not R4.** R4 draws n = 64 over 1,000 theorems on three splits; this is n = 4 over 200 on one. And
`[S17]`'s six `gate.*` required measurements have no implementation, so the pair landing produces no
verdict on its own — `plan/TO-PLAN.md` §7.

## The decomposition, which cuts both ways

The gap has a decoding term and a proving term, and on this draw the first dominates: SCMD fails to
produce PARSEABLE Lean on **452 of 800** draws against AR's **135** (~3×, robust across three
definitions of "parse failure"). **GAP-M3-005 is one-sided and total** — 194 SCMD draws leave content
alive after their first `<pad>`, which `render_proof` deletes, and none succeeds; the AR arm has zero
such draws by mechanism.

Counterfactual, on this draw only: if the 194 spliced draws scored at the arm's own unspliced rate
(0.1419) the arm lands near 0.1419 — closing roughly half the gap, not all of it. The sampler axis is
`plan/P8-gate/sampler-screen.md`'s, pre-registered 2026-08-09, and is not this KB's.

