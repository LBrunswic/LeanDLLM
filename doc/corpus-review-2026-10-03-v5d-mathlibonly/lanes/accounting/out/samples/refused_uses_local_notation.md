# refused, class `uses_local_notation`: 20 of 232 (seed 20261003)

## row 21088 `CStarModule.norm_triangle` (Mathlib.Analysis.CStarAlgebra.Module.Defs)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
include A in
variable (A) in
protected lemma norm_triangle (x y : E) : ‖x + y‖ ≤ ‖x‖ + ‖y‖ := by
  have h : ‖x + y‖ ^ 2 ≤ (‖x‖ + ‖y‖) ^ 2 := by
    calc _ ≤ ‖⟪x, x⟫ + ⟪y, x⟫‖ + ‖⟪x, y⟫‖ + ‖⟪y, y⟫‖ := by
          simp only [norm_eq_sqrt_norm_inner_self (A := A), inner_add_right, inner_add_left,
            ← add_assoc, norm_nonneg, Real.sq_sqrt]
          exact norm_add₃_le
      _ ≤ ‖⟪x, x⟫‖ + ‖⟪y, x⟫‖ + ‖⟪x, y⟫‖ + ‖⟪y, y⟫‖ := by gcongr; exact norm_add_le _ _
      _ ≤ ‖⟪x, x⟫‖ + ‖y‖ * ‖x‖ + ‖x‖ * ‖y‖ + ‖⟪y, y⟫‖ := by gcongr <;> exact norm_inner_le E
      _ = ‖x‖ ^ 2 + ‖y‖ * ‖x‖ + ‖x‖ * ‖y‖ + ‖y‖ ^ 2 := by
          simp [norm_eq_sqrt_norm_inner_self (A := A)]
      _ = (‖x‖ + ‖y‖) ^ 2 := by simp only [add_pow_two, add_left_inj]; ring
  refine (pow_le_pow_iff_left₀ (CStarModule.norm_nonneg A) ?_ (by simp)).mp h
  exact add_nonneg (CStarModule.norm_nonneg A) (CStarModule.norm_nonneg A)
```

stored statement render:
```lean
(x₀ : Type u_1) {x₁ : Type u_2} [NonUnitalCStarAlgebra x₀]
  [PartialOrder x₀] [AddCommGroup x₁] [Module ℂ x₁] [SMul x₀ x₁] [Norm x₁] [CStarModule x₀ x₁]
  [StarOrderedRing x₀] (x₂ x₃ : x₁) : ‖x₂ + x₃‖ ≤ ‖x₂‖ + ‖x₃‖
```

stored canonical proof:
```lean
<none>
```

## row 68612 `CoxeterSystem.getElem_rightInvSeq` (Mathlib.GroupTheory.Coxeter.Inversion)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `1` tries `[[0, 'elab_error'], [1, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
lemma getElem_rightInvSeq (ω : List B) (j : ℕ) (h : j < ω.length) :
    (ris ω)[j]'(by simp [h]) =
    (π (ω.drop (j + 1)))⁻¹
      * (Option.map (cs.simple) ω[j]?).getD 1
      * π (ω.drop (j + 1)) := by
  rw [← List.getD_eq_getElem (ris ω) 1, getD_rightInvSeq]
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [Group x₁]
  {x₂ : CoxeterMatrix x₀} (x₃ : CoxeterSystem x₂ x₁) (x₄ : List x₀) (x₅ : ℕ)
  (h₀ : x₅ < List.length x₄) :
  GetElem.getElem (valid := fun (x_scmdb0 : List x₁) (x_scmdb1 : ℕ) ↦
      x_scmdb1 < List.length x_scmdb0) (CoxeterSystem.rightInvSeq x₃ x₄) x₅
      (CoxeterSystem.getElem_rightInvSeq._proof_1 x₃ x₄ x₅ h₀) =
    (CoxeterSystem.wordProd x₃ (List.drop (x₅ + 1) x₄))⁻¹ *
        Option.getD
          (Option.map (CoxeterSystem.simple x₃)
            (GetElem?.getElem? (valid := fun (x_scmdb2 : List x₀) (x_scmdb3 : ℕ) ↦
              x_scmdb3 < List.length x_scmdb2) x₄ x₅))
          1 *
      CoxeterSystem.wordProd x₃ (List.drop (x₅ + 1) x₄)
```

stored canonical proof:
```lean
<none>
```

## row 68619 `CoxeterSystem.isLeftInversion_of_mem_leftInvSeq` (Mathlib.GroupTheory.Coxeter.Inversion)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
theorem isLeftInversion_of_mem_leftInvSeq {ω : List B} (hω : cs.IsReduced ω) {t : W}
    (ht : t ∈ lis ω) : cs.IsLeftInversion (π ω) t := by
  constructor
  · exact cs.isReflection_of_mem_leftInvSeq ω ht
  · obtain ⟨j, hj, rfl⟩ := List.mem_iff_getElem.mp ht
    rw [← List.getD_eq_getElem _ 1 hj, getD_leftInvSeq_mul_wordProd]
    rw [cs.length_leftInvSeq] at hj
    calc
      ℓ (π (ω.eraseIdx j))
      _ ≤ (ω.eraseIdx j).length := cs.length_wordProd_le _
      _ < ω.length := by rw [← List.length_eraseIdx_add_one hj]; exact lt_add_one _
      _ = ℓ (π ω) := hω.symm
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2}
  [Group x₁] {x₂ : CoxeterMatrix x₀} (x₃ : CoxeterSystem x₂ x₁) {x₄ : List x₀}
  (h₀ : CoxeterSystem.IsReduced x₃ x₄) {x₅ : x₁} (h₁ : x₅ ∈ CoxeterSystem.leftInvSeq x₃ x₄) :
  CoxeterSystem.IsLeftInversion x₃ (CoxeterSystem.wordProd x₃ x₄) x₅
```

stored canonical proof:
```lean
<none>
```

## row 68653 `CoxeterSystem.length_mul_simple_ne` (Mathlib.GroupTheory.Coxeter.Length)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
theorem length_mul_simple_ne (w : W) (i : B) : ℓ (w * s i) ≠ ℓ w := by
  intro eq
  have length_mod_two := cs.length_mul_mod_two w (s i)
  rw [eq, length_simple] at length_mod_two
  lia
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [Group x₁]
  {x₂ : CoxeterMatrix x₀} (x₃ : CoxeterSystem x₂ x₁) (x₄ : x₁) (x₅ : x₀) :
  CoxeterSystem.length x₃ (x₄ * CoxeterSystem.simple x₃ x₅) ≠ CoxeterSystem.length x₃ x₄
```

stored canonical proof:
```lean
<none>
```

## row 107952 `IsCoercive.antilipschitz` (Mathlib.Analysis.InnerProductSpace.LaxMilgram)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
theorem antilipschitz (coercive : IsCoercive B) : ∃ C : ℝ≥0, 0 < C ∧ AntilipschitzWith C B♯ := by
  rcases coercive.bounded_below with ⟨C, C_pos, below_bound⟩
  refine ⟨C⁻¹.toNNReal, Real.toNNReal_pos.mpr (inv_pos.mpr C_pos), ?_⟩
  refine ContinuousLinearMap.antilipschitz_of_bound B♯ ?_
  simp_rw [Real.coe_toNNReal', max_eq_left_of_lt (inv_pos.mpr C_pos), ←
    inv_mul_le_iff₀ (inv_pos.mpr C_pos)]
  simpa using below_bound
```

stored statement render:
```lean
{x₀ : Type u} [NormedAddCommGroup x₀] [InnerProductSpace ℝ x₀]
  [CompleteSpace x₀] {x₁ : x₀ →L[ℝ] x₀ →L[ℝ] ℝ} (h₀ : IsCoercive x₁) :
  ∃ (x₂ : ℝ≥0), 0 < x₂ ∧ AntilipschitzWith x₂ ⇑(InnerProductSpace.continuousLinearMapOfBilin x₁)
```

stored canonical proof:
```lean
<none>
```

## row 107955 `IsCoercive.isClosed_range` (Mathlib.Analysis.InnerProductSpace.LaxMilgram)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `3` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
theorem isClosed_range (coercive : IsCoercive B) : IsClosed (B♯.range : Set V) := by
  rcases coercive.antilipschitz with ⟨_, _, antilipschitz⟩
  exact antilipschitz.isClosed_range B♯.uniformContinuous
```

stored statement render:
```lean
{x₀ : Type u} [NormedAddCommGroup.{u} x₀]
  [InnerProductSpace.{0, u} ℝ x₀] [CompleteSpace.{u} x₀]
  {x₁ :
    ContinuousLinearMap.{0, 0, u, u} (RingHom.id.{0} ℝ) x₀
      (ContinuousLinearMap.{0, 0, u, 0} (RingHom.id.{0} ℝ) x₀ ℝ)}
  (h₀ : IsCoercive.{u} x₁) :
  IsClosed.{u}
    (↑(LinearMap.range.{0, 0, u, u}
          (↑(InnerProductSpace.continuousLinearMapOfBilin.{0, u} x₁) :
            LinearMap.{0, 0, u, u} (RingHom.id.{0} ℝ) x₀ x₀)) :
      Set.{u} x₀)
```

stored canonical proof:
```lean
<none>
```

## row 108671 `IsCyclotomicExtension.Rat.ramificationIdx_eq` (Mathlib.NumberTheory.NumberField.Cyclotomic.Ideal)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `1` tries `[[0, 'mismatch'], [1, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
theorem ramificationIdx_eq (hn : n = p ^ (k + 1) * m) (hm : ¬ p ∣ m) :
    ramificationIdx P ℤ = p ^ k * (p - 1) := by
  have : IsGalois ℚ K := isGalois {n} ℚ K
  rw [← ramificationIdxIn_eq_ramificationIdx 𝒑 P Gal(K/ℚ), ramificationIdxIn_eq n K hn hm]
```

stored statement render:
```lean
(x₀ : ℕ) {x₁ x₂ x₃ : ℕ}
  [h₀ : Fact (Nat.Prime x₂)] (x₄ : Type u_1) [Field x₄] [NumberField x₄]
  (x₅ : Ideal (NumberField.RingOfIntegers x₄)) [h₁ : Ideal.IsPrime x₅]
  [h₂ : Ideal.LiesOver (A := ℤ) x₅ (Ideal.span {↑x₂})] [IsCyclotomicExtension {x₀} ℚ x₄]
  (h₃ : x₀ = x₂ ^ (x₃ + 1) * x₁) (h₄ : ¬x₂ ∣ x₁) : Ideal.ramificationIdx x₅ ℤ = x₂ ^ x₃ * (x₂ - 1)
```

stored canonical proof:
```lean
<none>
```

## row 118986 `LinearMap.IsSymmetric.continuous` (Mathlib.Analysis.InnerProductSpace.Symmetric)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
/-- The **Hellinger--Toeplitz theorem**: if a symmetric operator is defined on a complete space,
  then it is automatically continuous. -/
theorem IsSymmetric.continuous [CompleteSpace E] {T : E →ₗ[𝕜] E} (hT : IsSymmetric T) :
    Continuous T := by
  -- We prove it by using the closed graph theorem
  refine T.continuous_of_seq_closed_graph fun u x y hu hTu => ?_
  rw [← sub_eq_zero, ← @inner_self_eq_zero 𝕜]
  have hlhs : ∀ k : ℕ, ⟪T (u k) - T x, y - T x⟫ = ⟪u k - x, T (y - T x)⟫ := by
    intro k
    rw [← T.map_sub, hT]
  refine tendsto_nhds_unique ((hTu.sub_const _).inner tendsto_const_nhds) ?_
  simp_rw [Function.comp_apply, hlhs]
  rw [← inner_zero_left (T (y - T x))]
  refine Filter.Tendsto.inner ?_ tendsto_const_nhds
  rw [← sub_self x]
  exact hu.sub_const _
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [RCLike x₀]
  [NormedAddCommGroup x₁] [InnerProductSpace x₀ x₁] [CompleteSpace x₁] {x₂ : x₁ →ₗ[x₀] x₁}
  (h₀ : LinearMap.IsSymmetric x₂) : Continuous ⇑x₂
```

stored canonical proof:
```lean
<none>
```

## row 119045 `LinearMap.IsSymmetric.zero` (Mathlib.Analysis.InnerProductSpace.Symmetric)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `3` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
@[simp]
protected theorem IsSymmetric.zero : (0 : E →ₗ[𝕜] E).IsSymmetric := fun x y =>
  (inner_zero_right x : ⟪x, 0⟫ = 0).symm ▸ (inner_zero_left y : ⟪0, y⟫ = 0)
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [RCLike.{u_1} x₀]
  [SeminormedAddCommGroup.{u_2} x₁] [InnerProductSpace.{u_1, u_2} x₀ x₁] :
  LinearMap.IsSymmetric.{u_1, u_2} (0 : LinearMap.{u_1, u_1, u_2, u_2} (RingHom.id.{u_1} x₀) x₁ x₁)
```

stored canonical proof:
```lean
<none>
```

## row 162708 `OrthogonalFamily.inner_sum` (Mathlib.Analysis.InnerProductSpace.Subspace)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
nonrec theorem OrthogonalFamily.inner_sum (l₁ l₂ : ∀ i, G i) (s : Finset ι) :
    ⟪∑ i ∈ s, V i (l₁ i), ∑ j ∈ s, V j (l₂ j)⟫ = ∑ i ∈ s, ⟪l₁ i, l₂ i⟫ := by
  classical
  calc
    ⟪∑ i ∈ s, V i (l₁ i), ∑ j ∈ s, V j (l₂ j)⟫ = ∑ j ∈ s, ∑ i ∈ s, ⟪V i (l₁ i), V j (l₂ j)⟫ := by
      simp only [sum_inner, inner_sum]
    _ = ∑ j ∈ s, ∑ i ∈ s, ite (i = j) ⟪V i (l₁ i), V j (l₂ j)⟫ 0 := by
      congr with i
      congr with j
      apply hV.eq_ite
    _ = ∑ i ∈ s, ⟪l₁ i, l₂ i⟫ := by
      simp only [Finset.sum_ite_of_true, Finset.sum_ite_eq', LinearIsometry.inner_map_map,
        imp_self, imp_true_iff]
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [RCLike x₀]
  [SeminormedAddCommGroup x₁] [InnerProductSpace x₀ x₁] {x₂ : Type u_4} {x₃ : x₂ → Type u_5}
  [(x₄ : x₂) → NormedAddCommGroup (x₃ x₄)] [(x₅ : x₂) → InnerProductSpace x₀ (x₃ x₅)]
  {x₆ : (x₇ : x₂) → x₃ x₇ →ₗᵢ[x₀] x₁} (h₀ : OrthogonalFamily x₀ x₃ x₆)
  (x₈ x₁₀ : (x₁₁ : x₂) → x₃ x₁₁) (x₁₂ : Finset x₂) :
  Inner.inner x₀ (∑ x₁₃ ∈ x₁₂, (x₆ x₁₃) (x₈ x₁₃)) (∑ x₁₄ ∈ x₁₂, (x₆ x₁₄) (x₁₀ x₁₄)) =
    ∑ x₁₅ ∈ x₁₂, Inner.inner x₀ (x₈ x₁₅) (x₁₀ x₁₅)
```

stored canonical proof:
```lean
<none>
```

## row 166387 `PointedCone.hull_le_span` (Mathlib.Geometry.Convex.Cone.Pointed)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
variable (R) in
lemma hull_le_span (s : Set E) : hull R s ≤ span R s := span_le_restrictScalars R≥0 R s
```

stored statement render:
```lean
(x₀ : Type u_1) {x₁ : Type u_2} [Semiring x₀] [PartialOrder x₀]
  [IsOrderedRing x₀] [AddCommMonoid x₁] [Module x₀ x₁] (x₂ : Set x₁) :
  PointedCone.hull x₀ x₂ ≤ ↑(Submodule.span x₀ x₂)
```

stored canonical proof:
```lean
<none>
```

## row 206351 `Submodule.starProjection_singleton` (Mathlib.Analysis.InnerProductSpace.Projection.Basic)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
/-- Formula for orthogonal projection onto a single vector. -/
theorem starProjection_singleton {v : E} (w : E) :
    (𝕜 ∙ v).starProjection w = (⟪v, w⟫ / ((‖v‖ ^ 2 : ℝ) : 𝕜)) • v := by
  by_cases hv : v = 0
  · rw [hv]
    simp [Submodule.span_zero_singleton 𝕜]
  have hv' : ‖v‖ ≠ 0 := ne_of_gt (norm_pos_iff.mpr hv)
  have key :
    (((‖v‖ ^ 2 : ℝ) : 𝕜)⁻¹ * ((‖v‖ ^ 2 : ℝ) : 𝕜)) • (𝕜 ∙ v).starProjection w =
      (((‖v‖ ^ 2 : ℝ) : 𝕜)⁻¹ * ⟪v, w⟫) • v := by
    simp [mul_smul, smul_starProjection_singleton 𝕜 w, -map_pow]
  convert! key using 1 <;> match_scalars <;> field_simp [hv']
```

stored statement render:
```lean
(x₀ : Type u_1) {x₁ : Type u_2} [RCLike x₀]
  [NormedAddCommGroup x₁] [InnerProductSpace x₀ x₁] {x₂ : x₁} (x₃ : x₁) :
  (Submodule.starProjection (x₀ ∙ x₂)) x₃ = (Inner.inner x₀ x₂ x₃ / ↑(‖x₂‖ ^ 2)) • x₂
```

stored canonical proof:
```lean
<none>
```

## row 223386 `_private.Mathlib.Combinatorics.SimpleGraph.Regularity.Chunk.0.SzemerediRegularity.card_nonuniformWitness_sdiff_biUnion_star` (Mathlib.Combinatorics.SimpleGraph.Regularity.Chunk)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
private theorem card_nonuniformWitness_sdiff_biUnion_star (hV : V ∈ P.parts) (hUV : U ≠ V)
    (h₂ : ¬G.IsUniform ε U V) :
    #(G.nonuniformWitness ε U V \ (star hP G ε hU V).biUnion id) ≤ 2 ^ (#P.parts - 1) * m := by
  have hX : G.nonuniformWitness ε U V ∈ P.nonuniformWitnesses G ε U :=
    nonuniformWitness_mem_nonuniformWitnesses h₂ hV hUV
  have q : G.nonuniformWitness ε U V \ (star hP G ε hU V).biUnion id ⊆
      {B ∈ (atomise U <| P.nonuniformWitnesses G ε U).parts |
        B ⊆ G.nonuniformWitness ε U V ∧ B.Nonempty}.biUnion
        fun B => B \ {A ∈ (chunk hP G ε hU).parts | A ⊆ B}.biUnion id := by
    intro x hx
    rw [← biUnion_filter_atomise hX (G.nonuniformWitness_subset h₂), star, mem_sdiff,
      mem_biUnion] at hx
    simp only [not_exists, mem_biUnion, and_imp, mem_filter,
      not_and, mem_sdiff, id, mem_sdiff] at hx ⊢
    obtain ⟨⟨B, hB₁, hB₂⟩, hx⟩ := hx
    exact ⟨B, hB₁, hB₂, fun A hA AB => hx A hA <| AB.trans hB₁.2.1⟩
  apply (card_le_card q).trans (card_biUnion_le.trans _)
  trans ∑ B ∈ (atomise U <| P.nonuniformWitnesses G ε U).parts with
    B ⊆ G.nonuniformWitness ε U V ∧ B.Nonempty, m
  · suffices ∀ B ∈ (atomise U <| P.nonuniformWitnesses G ε U).parts,
        #(B \ {A ∈ (chunk hP G ε hU).parts | A ⊆ B}.biUnion id) ≤ m by
      gcongr with B hB
      exact this B <| filter_subset _ _ hB
    intro B hB
    unfold chunk
    split_ifs with h₁
    · convert! card_parts_equitabilise_subset_le _ (card_aux₁ h₁) hB
    · convert! card_parts_equitabilise_subset_le _ (card_aux₂ hP hU h₁) hB
  grw [sum_const, smul_eq_mul, card_filter_atomise_le_two_pow (s := U) hX,
    Finpartition.card_nonuniformWitnesses_le, filter_subset] <;> simp
```

stored statement render:
```lean
{x₀ : Type u_1} [Fintype x₀]
  [DecidableEq x₀] {x₁ : Finpartition Finset.univ} {h₀ : Finpartition.IsEquipartition x₁}
  {x₂ : SimpleGraph x₀} [DecidableRel (SimpleGraph.Adj x₂)] {x₃ : ℝ} {x₄ : Finset x₀}
  {h₁ : x₄ ∈ Finpartition.parts x₁} {x₅ : Finset x₀} (h₂ : x₅ ∈ Finpartition.parts x₁)
  (h₃ : x₄ ≠ x₅) (h₄ : ¬SimpleGraph.IsUniform x₂ x₃ x₄ x₅) :
  #(SimpleGraph.nonuniformWitness x₂ x₃ x₄ x₅ \
        Finset.biUnion (SzemerediRegularity.star h₀ x₂ x₃ h₁ x₅) id) ≤
    2 ^ (#(Finpartition.parts x₁) - 1) *
      (Fintype.card x₀ / SzemerediRegularity.stepBound #(Finpartition.parts x₁))
```

stored canonical proof:
```lean
<none>
```

## row 223394 `_private.Mathlib.Combinatorics.SimpleGraph.Regularity.Chunk.0.SzemerediRegularity.one_sub_le_m_div_m_add_one_sq` (Mathlib.Combinatorics.SimpleGraph.Regularity.Chunk)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `1` tries `[[0, 'elab_error'], [1, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
private theorem one_sub_le_m_div_m_add_one_sq [Nonempty α]
    (hPα : #P.parts * 16 ^ #P.parts ≤ card α) (hPε : ↑100 ≤ ↑4 ^ #P.parts * ε ^ 5) :
    ↑1 - ε ^ 5 / ↑50 ≤ (m / (m + 1 : ℝ)) ^ 2 := by
  have : (m : ℝ) / (m + 1) = 1 - 1 / (m + 1) := by
    rw [one_sub_div coe_m_add_one_pos.ne', add_sub_cancel_right]
  rw [this, sub_sq, one_pow, mul_one]
  refine le_trans ?_ (le_add_of_nonneg_right <| sq_nonneg _)
  rw [sub_le_sub_iff_left, ← le_div_iff₀' (show (0 : ℝ) < 2 by simp), div_div,
    one_div_le coe_m_add_one_pos, one_div_div]
  · refine le_trans ?_ (le_add_of_nonneg_right zero_le_one)
    norm_num
    apply hundred_div_ε_pow_five_le_m hPα hPε
  sz_positivity
```

stored statement render:
```lean
{x₀ : Type u_1} [Fintype x₀]
  [DecidableEq x₀] {x₁ : Finpartition (α := Finset x₀) Finset.univ} {x₂ : ℝ} [Nonempty x₀]
  (h₀ : #(Finpartition.parts x₁) * 16 ^ #(Finpartition.parts x₁) ≤ Fintype.card x₀)
  (h₁ : 100 ≤ 4 ^ #(Finpartition.parts x₁) * x₂ ^ 5) :
  1 - x₂ ^ 5 / 50 ≤
    (↑(Fintype.card x₀ / SzemerediRegularity.stepBound #(Finpartition.parts x₁)) /
        (↑(Fintype.card x₀ / SzemerediRegularity.stepBound #(Finpartition.parts x₁)) + 1)) ^
      2
```

stored canonical proof:
```lean
<none>
```

## row 223943 `_private.Mathlib.NumberTheory.FLT.Three.0.FermatLastTheoremForThreeGen.Solution.Solution'_descent_multiplicity` (Mathlib.NumberTheory.FLT.Three)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
/-- We have that `S.Solution'_descent.multiplicity = S.multiplicity - 1`. -/
lemma Solution'_descent_multiplicity : S.Solution'_descent.multiplicity = S.multiplicity - 1 := by
  refine multiplicity_eq_of_dvd_of_not_dvd
    (by simp [Solution'_descent]) (fun h ↦ S.lambda_not_dvd_X ?_)
  obtain ⟨k, hk : λ ^ (S.multiplicity - 1) * S.X = λ ^ (S.multiplicity - 1 + 1) * k⟩ := h
  rw [pow_succ, mul_assoc] at hk
  simp only [mul_eq_mul_left_iff, pow_eq_zero_iff', hζ.zeta_sub_one_prime'.ne_zero, ne_eq,
    false_and, or_false] at hk
  simp [hk]
```

stored statement render:
```lean
{x₀ : Type u_1}
  [Field x₀] {x₁ : x₀} {h₀ : IsPrimitiveRoot x₁ 3} (x₂ : FermatLastTheoremForThreeGen.Solution h₀)
  [NumberField x₀] [IsCyclotomicExtension {3} ℚ x₀] :
  FermatLastTheoremForThreeGen.Solution'.multiplicity
      (FermatLastTheoremForThreeGen.Solution.Solution'_descent x₂) =
    FermatLastTheoremForThreeGen.Solution.multiplicity x₂ - 1
```

stored canonical proof:
```lean
<none>
```

## row 223966 `_private.Mathlib.NumberTheory.FLT.Three.0.FermatLastTheoremForThreeGen.Solution.lambda_dvd_a_add_eta_sq_mul_b` (Mathlib.NumberTheory.FLT.Three)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
/-- Given `(S : Solution)`, we have that `λ ∣ (S.a + η ^ 2 * S.b)`. -/
lemma lambda_dvd_a_add_eta_sq_mul_b : λ ∣ (S.a + η ^ 2 * S.b) := by
  rw [show S.a + η ^ 2 * S.b = (S.a + S.b) + λ ^ 2 * S.b + 2 * λ * S.b by rw [coe_eta]; ring]
  exact dvd_add (dvd_add (dvd_trans (dvd_pow_self _ (by decide)) S.hab) ⟨λ * S.b, by ring⟩)
    ⟨2 * S.b, by ring⟩
```

stored statement render:
```lean
{x₀ : Type u_1} [Field x₀]
  {x₁ : x₀} {h₀ : IsPrimitiveRoot x₁ 3} (x₂ : FermatLastTheoremForThreeGen.Solution h₀) :
  IsPrimitiveRoot.toInteger h₀ - 1 ∣
    FermatLastTheoremForThreeGen.Solution'.a
        (FermatLastTheoremForThreeGen.Solution.toSolution' x₂) +
      ↑(IsUnit.unit
              (IsPrimitiveRoot.isUnit (IsPrimitiveRoot.toInteger_isPrimitiveRoot h₀)
                (of_decide_eq_true (id (Eq.refl Bool.true))))) ^
          2 *
        FermatLastTheoremForThreeGen.Solution'.b
          (FermatLastTheoremForThreeGen.Solution.toSolution' x₂)
```

stored canonical proof:
```lean
<none>
```

## row 224246 `_private.Mathlib.NumberTheory.SiegelsLemma.0.Int.Matrix.card_T_eq` (Mathlib.NumberTheory.SiegelsLemma)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `3` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
private lemma card_T_eq [DecidableEq β] : #T = (B + 1) ^ n := by
  rw [Pi.card_Icc 0 B']
  simp only [Pi.zero_apply, card_Icc, sub_zero, toNat_natCast_add_one, prod_const, card_univ]
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [Fintype.{u_1} x₀]
  [Fintype.{u_2} x₁] (x₂ : Matrix.{u_1, u_2, 0} x₀ x₁ ℤ) [DecidableEq.{u_2 + 1} x₁] :
  Eq.{1}
    (Finset.card.{u_2}
      (Finset.Icc.{u_2} (0 : x₁ → ℤ) fun (x₃ : x₁) ↦
        (↑(Nat.floor.{0}
              (HPow.hPow.{0, 0, 0}
                (HMul.hMul.{0, 0, 0} (↑(Fintype.card.{u_2} x₁) : ℝ)
                  (Max.max.{0} (1 : ℝ) (Norm.norm.{max u_1 u_2} x₂)))
                (HDiv.hDiv.{0, 0, 0} (↑(Fintype.card.{u_1} x₀) : ℝ)
                  (HSub.hSub.{0, 0, 0} (α := ℝ) (↑(Fintype.card.{u_2} x₁) : ℝ)
                    (↑(Fintype.card.{u_1} x₀) : ℝ))))) :
          ℤ)))
    (HPow.hPow.{0, 0, 0}
      (HAdd.hAdd.{0, 0, 0}
        (Nat.floor.{0}
          (HPow.hPow.{0, 0, 0}
            (HMul.hMul.{0, 0, 0} (↑(Fintype.card.{u_2} x₁) : ℝ)
              (Max.max.{0} (1 : ℝ) (Norm.norm.{max u_1 u_2} x₂)))
            (HDiv.hDiv.{0, 0, 0} (↑(Fintype.card.{u_1} x₀) : ℝ)
              (HSub.hSub.{0, 0, 0} (α := ℝ) (↑(Fintype.card.{u_2} x₁) : ℝ)
                (↑(Fintype.card.{u_1} x₀) : ℝ)))))
        (1 : ℕ))
      (Fintype.card.{u_2} x₁))
```

stored canonical proof:
```lean
<none>
```

## row 241332 `le_of_mul_le_mul_left` (Mathlib.Algebra.Order.GroupWithZero.Defs)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
theorem le_of_mul_le_mul_left [PosMulReflectLE α] (bc : a * b ≤ a * c) (a0 : 0 < a) : b ≤ c :=
  @ContravariantClass.elim α>0 α (fun x y => x * y) (· ≤ ·) _ ⟨a, a0⟩ _ _ bc
```

stored statement render:
```lean
{x₀ : Type u_1} [Mul x₀] [Zero x₀] [Preorder x₀] {x₁ x₂ x₃ : x₀}
  [PosMulReflectLE x₀] (h₀ : x₁ * x₂ ≤ x₁ * x₃) (h₁ : 0 < x₁) : x₂ ≤ x₃
```

stored canonical proof:
```lean
<none>
```

## row 241812 `linearIndependent_of_ne_zero_of_inner_eq_zero` (Mathlib.Analysis.InnerProductSpace.Basic)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
/-- A family of vectors is linearly independent if they are nonzero
and orthogonal. -/
theorem linearIndependent_of_ne_zero_of_inner_eq_zero {ι : Type*} {v : ι → E} (hz : ∀ i, v i ≠ 0)
    (ho : Pairwise fun i j => ⟪v i, v j⟫ = 0) : LinearIndependent 𝕜 v := by
  rw [linearIndependent_iff']
  intro s g hg i hi
  have h' : g i * ⟪v i, v i⟫ = ⟪v i, ∑ j ∈ s, g j • v j⟫ := by
    rw [inner_sum]
    symm
    convert! Finset.sum_eq_single (M := 𝕜) i ?_ ?_
    · rw [inner_smul_right]
    · intro j _hj hji
      rw [inner_smul_right, ho hji.symm, mul_zero]
    · exact fun h => False.elim (h hi)
  simpa [hg, hz] using h'
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2}
  [RCLike x₀] [NormedAddCommGroup x₁] [InnerProductSpace x₀ x₁] {x₂ : Type u_4} {x₃ : x₂ → x₁}
  (h₀ : ∀ (x₄ : x₂), x₃ x₄ ≠ 0)
  (h₁ : Pairwise fun (x₅ x₆ : x₂) ↦ Inner.inner x₀ (x₃ x₅) (x₃ x₆) = 0) : LinearIndependent x₀ x₃
```

stored canonical proof:
```lean
<none>
```

## row 246384 `norm_torusIntegral_le_of_norm_le_const` (Mathlib.MeasureTheory.Integral.TorusIntegral)

- check `uses_local_notation`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `None`

err:
```
the proof expands a local notation over a local the declaration does not bind (a section variable)
```

source declaration:
```lean
/-- If for all `θ : ℝⁿ`, `‖f (torusMap c R θ)‖` is less than or equal to a constant `C : ℝ`, then
`‖∯ x in T(c, R), f x‖` is less than or equal to `(2 * π)^n * (∏ i, |R i|) * C` -/
theorem norm_torusIntegral_le_of_norm_le_const {C : ℝ} (hf : ∀ θ, ‖f (torusMap c R θ)‖ ≤ C) :
    ‖∯ x in T(c, R), f x‖ ≤ ((2 * π) ^ (n : ℕ) * ∏ i, |R i|) * C :=
  calc
    ‖∯ x in T(c, R), f x‖ ≤ (∏ i, |R i|) * C * (volume (Icc (0 : ℝⁿ) fun _ => 2 * π)).toReal :=
      norm_setIntegral_le_of_norm_le_const measure_Icc_lt_top fun θ _ =>
        calc
          ‖(∏ i : Fin n, R i * exp (θ i * I) * I : ℂ) • f (torusMap c R θ)‖ =
              (∏ i : Fin n, |R i|) * ‖f (torusMap c R θ)‖ := by simp [norm_smul]
          _ ≤ (∏ i : Fin n, |R i|) * C := mul_le_mul_of_nonneg_left (hf _) <| by positivity
    _ = ((2 * π) ^ (n : ℕ) * ∏ i, |R i|) * C := by
      simp only [Pi.zero_def, Real.volume_Icc_pi_toReal fun _ => Real.two_pi_pos.le, sub_zero,
        Fin.prod_const, mul_assoc, mul_comm ((2 * π) ^ (n : ℕ))]
```

stored statement render:
```lean
{x₀ : ℕ} {x₁ : Type u_1} [NormedAddCommGroup x₁]
  [NormedSpace ℂ x₁] {x₂ : (Fin x₀ → ℂ) → x₁} {x₃ : Fin x₀ → ℂ} {x₄ : Fin x₀ → ℝ} {x₅ : ℝ}
  (h₀ : ∀ (x₆ : Fin x₀ → ℝ), ‖x₂ (torusMap x₃ x₄ x₆)‖ ≤ x₅) :
  ‖∯ (x₇ : Fin x₀ → ℂ) in T(x₃, x₄), x₂ x₇‖ ≤ ((2 * π) ^ x₀ * ∏ x₈ : Fin x₀, |x₄ x₈|) * x₅
```

stored canonical proof:
```lean
<none>
```

