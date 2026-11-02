import ScmdReal.Objective

/-!
# Proofs of the objective's two distributional claims

* `maskBitsBernoulli_holds : MaskBitsBernoulliClaim` — under Lebesgue measure on the unit cube, the set of
  uniforms whose mask bits are `m` has measure `maskLaw t m` (the product of `t` and `1 − t`).
* `nelboUnbiased_holds : NelboUnbiasedClaim` — the `1/t`-weighted masked sum is unbiased for `Σ c_i`.
-/

noncomputable section

open MeasureTheory Finset

namespace ScmdReal.Objective.Proofs

open ScmdReal.Objective

/-- The set of uniforms in the cube giving mask bits `m` is a box. -/
theorem maskBits_set_eq {L : ℕ} {t : ℝ} (ht0 : 0 ≤ t) (ht1 : t < 1) (m : Fin L → Bool) :
    {u : Fin L → ℝ | (∀ i, u i ∈ Set.Ico (0 : ℝ) 1) ∧ maskBits t u = m} =
      Set.univ.pi (fun i => if m i then Set.Ico (0 : ℝ) t else Set.Ico t 1) := by
  ext u
  simp only [Set.mem_ofPred_eq, Set.mem_pi, Set.mem_univ, true_implies, maskBits, maskProb_eq, funext_iff,
    ← forall_and]
  refine forall_congr' fun i => ?_
  cases hm : m i
  · simp only [Set.mem_Ico, decide_eq_false_iff_not, Bool.false_eq_true, ite_false, not_lt]
    constructor
    · rintro ⟨⟨_, h1⟩, h2⟩; exact ⟨h2, h1⟩
    · rintro ⟨h0, h1⟩; exact ⟨⟨le_trans ht0 h0, h1⟩, h0⟩
  · simp only [Set.mem_Ico, decide_eq_true_iff, ite_true]
    constructor
    · rintro ⟨⟨h0, _⟩, h2⟩; exact ⟨h0, h2⟩
    · rintro ⟨h0, h1⟩; exact ⟨⟨h0, by linarith⟩, h1⟩

/-- **#35 closed.** The mask bits are i.i.d. Bernoulli(`t`) under i.i.d. uniforms. -/
theorem maskBitsBernoulli_holds : MaskBitsBernoulliClaim := by
  intro L t ht m
  have ht0 : 0 ≤ t := by unfold TimeOk tMin at ht; linarith [ht.1]
  have ht1 : t < 1 := by unfold TimeOk tMax at ht; linarith [ht.2]
  rw [maskBits_set_eq ht0 ht1 m, volume_pi_pi, maskLaw, ENNReal.ofReal_prod_of_nonneg]
  · refine Finset.prod_congr rfl fun i _ => ?_
    cases m i <;> simp [Real.volume_Ico, maskProb_eq]
  · intro i _
    cases m i <;> simp [maskProb_eq] <;> linarith

/-- The marginal of one coordinate: the total mass of the masks with `m i = true` is `t`. -/
theorem sum_maskLaw_mem {L : ℕ} (t : ℝ) (i : Fin L) :
    ∑ m : Fin L → Bool, (if m i then maskLaw t m else 0) = t := by
  set g : Fin L → Bool → ℝ := fun j (b : Bool) => if j = i then (if b then t else 0) else (if b then t else 1 - t)
    with hg
  have key : ∀ m : Fin L → Bool, (if m i then maskLaw t m else 0) = ∏ j, g j (m j) := by
    intro m
    unfold maskLaw
    rw [← Finset.mul_prod_erase _ _ (Finset.mem_univ i), ← Finset.mul_prod_erase _ _ (Finset.mem_univ i)]
    have hrest : ∏ x ∈ Finset.univ.erase i, g x (m x) =
        ∏ x ∈ Finset.univ.erase i, (if m x then maskProb t else 1 - maskProb t) := by
      refine Finset.prod_congr rfl fun x hx => ?_
      rw [Finset.mem_erase] at hx
      simp [hg, hx.1, maskProb_eq]
    rw [hrest]
    cases m i <;> simp [hg, maskProb_eq]
  rw [Finset.sum_congr rfl fun m _ => key m,
    show (∑ m : Fin L → Bool, ∏ j, g j (m j)) = ∏ j, ∑ b, g j b from (Fintype.prod_sum g).symm]
  rw [← Finset.mul_prod_erase _ _ (Finset.mem_univ i)]
  have : ∏ x ∈ Finset.univ.erase i, ∑ b : Bool, g x b = 1 := by
    refine Finset.prod_eq_one fun x hx => ?_
    rw [Finset.mem_erase] at hx
    simp [hg, hx.1]
  rw [this]
  simp [hg]

/-- **#36 closed.** The NELBO estimator is unbiased. -/
theorem nelboUnbiased_holds : NelboUnbiasedClaim := by
  intro L t ht0 _ c
  have hw : weight t = 1 / t := weight_eq t
  calc ∑ m : Fin L → Bool, maskLaw t m * ∑ i, (if m i then weight t * c i else 0)
      = ∑ i, weight t * c i * ∑ m : Fin L → Bool, (if m i then maskLaw t m else 0) := by
        simp_rw [Finset.mul_sum]
        rw [Finset.sum_comm]
        refine Finset.sum_congr rfl fun i _ => Finset.sum_congr rfl fun m _ => ?_
        split_ifs <;> ring
    _ = ∑ i, c i := by
        refine Finset.sum_congr rfl fun i _ => ?_
        rw [sum_maskLaw_mem, hw]
        field_simp

end ScmdReal.Objective.Proofs
