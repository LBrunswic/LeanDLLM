import Scmd.Tree.Sampler

/-!
# #27 — `BudgetSoundClaim` is FALSE as stated: a counterexample

The claim quantifies over EVERY row `r` with `r.lb ≤ ln`, but the sampler's soundness argument needs the row
INVARIANT that `LB` bounds the least completion of the row: `lb ≥ Σ_{open holes v} hole_min[slot v]` (the root row
starts at `lb = hole_min[root]`, and every `commit` preserves it). Without it, `Row.commit`'s truncated subtraction
`lb − (hole_min[slot v] − 1)` (Nat) loses mass and a LEGAL constructor overshoots `ln`.

The witness is honest everywhere else: the grammar's tables ARE its fixed point (`MinSizesFixed`, proved), the
legality tables `T` agree with the grammar (slot 0 allows exactly constructor 0), the hole is available, the chosen
output passes `holeMask` (D10 ∧ budget), and yet the committed row has `lb = 2 > ln = 0`.

* grammar: slot 0 allows constructor 0, which opens two leaf holes at slot 1; slot 1 allows a leaf.
  `hole_min = [3, 1, ∞…]`, `cons_min[0, 0] = 3`;
* the row: the root hole alone (slot 0), but with `lb = 0` (the invariant would require `lb ≥ 3`); `ln = 0`;
* room at the root `= ln − lb + hole_min[0] = 3 ≥ cons_min[0,0] = 3`, so constructor 0 is legal;
* commit: `lb ← 0 − (3 − 1) + (1 + 1) = 2` in Nat.

The second conjunct fails. The corrected statement, `Scmd.Tree.Sampler.BudgetSoundInvClaim` (`Scmd/Tree/Budget.lean`),
adds `Row.LbInv` (`r.lb ≥ Σ_{v ∈ r.openHoles} holeMin (slot v)`) and `TablesReachMin` (the consistency of `T` with
`G`) as hypotheses; it replaces this claim on the A4 chain and is the remaining L-sized proof.
-/

namespace Scmd.Tree.Sampler.Proofs

open Scmd.Tree Scmd.Tree.Sampler

/-- The witness grammar. -/
def cxG : Grammar :=
  { nSlots := 2, nCons := 1,
    allowedCons := fun s => if s = 0 then [0] else [],
    leafLegal := fun s => s == 1,
    expand := fun c s => if c = 0 ∧ s = 0 then [{ slot := 1 }, { slot := 1 }] else [] }

def cxHoleMin (s : Nat) : Nat := if s = 0 then 3 else if s = 1 then 1 else inf

def cxCmin (s c : Nat) : Nat := if s = 0 ∧ c = 0 then 3 else inf

/-- The tables are the grammar's fixed point. -/
theorem cx_fixed : MinSizesFixed cxG cxHoleMin cxCmin := by
  refine ⟨fun s c => ?_, fun s => ?_⟩
  · unfold consCost cxG cxCmin
    by_cases hs : s = 0
    · subst hs
      by_cases hc : c = 0
      · subst hc; decide
      · simp [hc]
    · simp [hs]
  · unfold holeCost cxG cxHoleMin cxCmin
    by_cases hs : s = 0
    · subst hs; decide
    · by_cases h1 : s = 1
      · subst h1; decide
      · simp [hs, h1]

/-- A layout with no vocabulary and one constructor. -/
def cxLay : TreeLayout := { vocabSize := 0, nCore := 0, kMax := 0, H := 0, nCons := 1 }

/-- Legality tables consistent with the grammar: slot 0 allows constructor 0, slot 1 a TOKEN leaf. -/
def cxT : LegalTables :=
  { allowedCons := [[0], []], allowedLeaf := [[], [leafToken]], tokenClass := [], constClass := [] }

/-- The root hole, with `lb = 0`. -/
def cxRow : Row := { (Row.root 0 cxHoleMin 0 0) with lb := 0 }

theorem cx_available : 0 ∈ cxRow.t.available := by decide

/-- Constructor 0 (output index `V_out + K + 0 = 0`) is legal at the root. -/
theorem cx_legal :
    (holeMask cxT cxLay 0 (fun _ => false) cxCmin (cxRow.t.slot.getD 0 0)
      (room 0 cxRow.lb (cxHoleMin (cxRow.t.slot.getD 0 0)))).getD 0 false = true := by decide

/-- … and committing it overshoots the budget. -/
theorem cx_overshoot : (cxRow.commit cxG cxHoleMin cxLay 0 0 0 0 (cxRow.t.n + 0 + 1)).lb = 2 := by decide

/-- **#27: the claim as stated is false.** -/
theorem budgetSound_false : ¬ BudgetSoundClaim cxG cxHoleMin cxCmin 0 := by
  intro h
  have h2 := (h cx_fixed cxLay 0 cxT (fun _ => false) cxRow 0 (Nat.le_refl _) cx_available).2 0 cx_legal 0
  rw [cx_overshoot] at h2
  exact absurd h2 (by decide)

end Scmd.Tree.Sampler.Proofs
