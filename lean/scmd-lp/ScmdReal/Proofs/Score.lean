import Mathlib
import Scmd.Score

/-!
# Proof of `Scmd.Score.figure3_eq_exact_Claim`

Codex's Figure 3 product `1 − ∏_{i=n−c+1}^{n} (1 − k/i)` equals the exact binomial ratio `1 − C(n−c,k)/C(n,k)`
wherever the estimator is defined. The core-Lean `Scmd.Score.choose` (Pascal rows) is first identified with
Mathlib's `Nat.choose`, then the telescoping identity `C(N,k)·(N+1) = C(N+1,k)·(N+1−k)` (`Nat.choose_mul_succ_eq`)
closes the product by induction on `c`.
-/

namespace Scmd.Score.Proofs

open Scmd.Score

/-- The Pascal-row `choose` is Mathlib's `Nat.choose`. -/
theorem choose_eq_natChoose : ∀ n k : ℕ, Scmd.Score.choose n k = Nat.choose n k
  | 0, 0 => by rw [choose_zero_right]; rfl
  | 0, k + 1 => by rw [choose_zero_succ]; rfl
  | n + 1, 0 => by rw [choose_zero_right, Nat.choose_zero_right]
  | n + 1, k + 1 => by
    rw [choose_succ_succ, Nat.choose_succ_succ, choose_eq_natChoose n k, choose_eq_natChoose n (k + 1)]

/-- The telescoping product: `∏_{j<c} (1 − k/(m+1+j)) = C(m,k)/C(m+c,k)` for `k ≤ m`. -/
theorem figure3_prod (m k : ℕ) (hk : k ≤ m) : ∀ c : ℕ,
    ((List.range c).map (fun j => 1 - (k : ℚ) / ((m + 1 + j : ℕ) : ℚ))).foldl (· * ·) 1 =
      (Nat.choose m k : ℚ) / (Nat.choose (m + c) k : ℚ)
  | 0 => by
    have : (Nat.choose m k : ℚ) ≠ 0 := by exact_mod_cast (Nat.choose_pos hk).ne'
    simp [this]
  | c + 1 => by
    rw [List.range_succ, List.map_append, List.foldl_append, figure3_prod m k hk c]
    simp only [List.map_cons, List.map_nil, List.foldl_cons, List.foldl_nil]
    set N := m + c with hN
    have hkN : k ≤ N := by omega
    have hpos : (0 : ℚ) < Nat.choose N k := by exact_mod_cast Nat.choose_pos hkN
    have hpos' : (0 : ℚ) < Nat.choose (N + 1) k := by exact_mod_cast Nat.choose_pos (by omega)
    have hid : (Nat.choose N k : ℚ) * (N + 1) = Nat.choose (N + 1) k * ((N : ℚ) + 1 - k) := by
      have := Nat.choose_mul_succ_eq N k
      have h2 : ((N + 1 - k : ℕ) : ℚ) = (N : ℚ) + 1 - k := by rw [Nat.cast_sub (by omega)]; push_cast; ring
      rw [← h2]; exact_mod_cast this
    have e1 : m + (c + 1) = N + 1 := by omega
    have e2 : ((m + 1 + c : ℕ) : ℚ) = (N : ℚ) + 1 := by push_cast [hN]; ring
    rw [e1, e2]
    have hN1 : (0 : ℚ) < (N : ℚ) + 1 := by positivity
    field_simp
    nlinarith [hid]

/-- **#24 closed.** Figure 3's product is the exact estimator wherever `passAtK?` is defined. -/
theorem figure3_eq_exact_holds : figure3_eq_exact_Claim := by
  intro n c k f hf
  unfold passAtK? at hf
  split at hf
  · rename_i hc
    obtain ⟨hk1, hcn, hkn⟩ := hc
    cases hf
    simp only [Frac.toRat, choose_eq_natChoose]
    have hpos : (0 : ℚ) < Nat.choose n k := by exact_mod_cast Nat.choose_pos (by omega)
    have hle : Nat.choose (n - c) k ≤ Nat.choose n k := Nat.choose_le_choose k (by omega)
    rw [Nat.cast_sub hle]
    unfold figure3
    split_ifs with hlt
    · rw [Nat.choose_eq_zero_of_lt hlt]; field_simp; simp
    · have hm : k ≤ n - c := by omega
      rw [figure3_prod (n - c) k hm c, show n - c + c = n by omega]
      field_simp
  · cases hf

end Scmd.Score.Proofs
