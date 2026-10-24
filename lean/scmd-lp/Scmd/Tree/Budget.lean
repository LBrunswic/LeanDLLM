import Scmd.Tree.Sampler

/-!
# Tree.Budget — the corrected budget claim (#27)

`Scmd.Tree.Sampler.BudgetSoundClaim` (round 6) is FALSE as stated (`Scmd.Tree.Sampler.Proofs.budgetSound_false`): it
quantifies over every row with `LB ≤ ln` and omits the row INVARIANT the sampler's argument needs, so `Row.commit`'s
truncated `lb − (hole_min − 1)` loses mass and a legal constructor overshoots `ln` (`Proofs.cx_overshoot`: `lb = 0`,
`ln = 0`, a legal constructor commits `lb' = 2`). This file states the two hypotheses the finding names and the
corrected claim, which replaced the round-6 one on the A4 chain in round 7; the round-6 claim is kept in
`ScmdReal.Pipeline.refutedClaims` so the refutation names its object.

**Round 8: `BudgetSoundInvClaim` below is itself REFUTED** (`Scmd.Tree.Sampler.Proofs.budgetSoundInv_false`,
`ScmdReal/Proofs/BudgetSoundInv.lean`): rows need not be well formed, and `commit`'s `revealed.set v true` is a no-op
when `revealed` is shorter than the node list, so `v` stays open after its commit (witness: `revealed = []`,
`lb = ln = 2`, a legal leaf commits `lb' = 1` with open sum 2). The corrected `BudgetSoundWfClaim` (adds `Row.Wf`) is
PROVED (`Proofs.budgetSoundWf`) and is on `ScmdReal.Pipeline.closedClaims`; this one is on `refutedClaims`.

(A separate file so `Scmd.Tree.Sampler`, upstream of the GPU actuator's model, is unchanged.)

No Mathlib, no `import Lean`.
-/

namespace Scmd.Tree.Sampler

open Scmd.Tree

/-- **The row invariant the budget argument needs** (#27's finding (a)): `LB` is at least the least completion of the
row's open holes, `Σ_{v open} hole_min[slot v]`. `Row.root` establishes it with equality (`Row.root_lbInv`). -/
def Row.LbInv (holeMin : Nat → Nat) (r : Row) : Prop :=
  (r.openHoles.map (fun v => holeMin (r.t.slot.getD v 0))).foldl (· + ·) 0 ≤ r.lb

/-- `Row.root` satisfies the LB invariant (its one open hole is the root). -/
theorem Row.root_lbInv (rootSlot : Nat) (holeMin : Nat → Nat) (seed draw : Nat) :
    (Row.root rootSlot holeMin seed draw).LbInv holeMin := by
  simp [Row.LbInv, Row.openHoles, Row.root, PartialTree.n, PartialTree.rev]

/-- **The legality tables reach the grammar's least completion** (#27's finding (b), the consistency of `T` with
`G`): at every slot of finite least completion some output is mask-legal at room exactly `hole_min` — the tables do
not forbid the constructor or leaf the fixed point counted. -/
def TablesReachMin (T : LegalTables) (lay : TreeLayout) (k : Nat) (realSlot : Nat → Bool) (cmin : Nat → Nat → Nat)
    (holeMin : Nat → Nat) : Prop :=
  ∀ s, holeMin s < inf → ∃ o, (holeMask T lay k realSlot cmin s (holeMin s)).getD o false = true

/-- **REFUTED (round 8; `budgetSoundInv_false`) — round 7's corrected budget claim** (#27′, which replaced
`BudgetSoundClaim` on the A4 chain until `BudgetSoundWfClaim` replaced it): under the fixed point,
with tables that reach it, a finite `ln`, and a row satisfying the LB invariant with `LB ≤ ln`, every available hole
has a legal choice, and every legal choice commits to a row that keeps `LB ≤ ln` AND the invariant — so,
inductively from `Row.root` (`Row.root_lbInv`), a draw's `illegal` and `canvas_overflow` counters are 0
(`tree_sample.py:37-48, 105-110`). The added hypotheses are exactly the one the counterexample shows necessary (the
invariant) and the one the existence half needs (`TablesReachMin`). -/
def BudgetSoundInvClaim (G : Grammar) (holeMin : Nat → Nat) (cmin : Nat → Nat → Nat) (ln : Nat) : Prop :=
  MinSizesFixed G holeMin cmin → ln < inf →
    ∀ (lay : TreeLayout) (k : Nat) (T : LegalTables) (realSlot : Nat → Bool) (r : Row) (v : Nat),
      TablesReachMin T lay k realSlot cmin holeMin → r.LbInv holeMin → r.lb ≤ ln → v ∈ r.t.available →
      (∃ o, (holeMask T lay k realSlot cmin (r.t.slot.getD v 0) (room ln r.lb (holeMin (r.t.slot.getD v 0)))).getD o
          false = true) ∧
      ∀ o, (holeMask T lay k realSlot cmin (r.t.slot.getD v 0) (room ln r.lb (holeMin (r.t.slot.getD v 0)))).getD o
          false = true → ∀ selfId,
        (r.commit G holeMin lay k selfId v o (r.t.n + ln + 1)).lb ≤ ln ∧
        (r.commit G holeMin lay k selfId v o (r.t.n + ln + 1)).LbInv holeMin

end Scmd.Tree.Sampler
