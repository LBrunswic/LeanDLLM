# refused, class `elab_error_raw_ok`: 20 of 91 (seed 20261003)

## row 7196 `Affine.Simplex.acuteAngled_reindex_iff` (Mathlib.Geometry.Euclidean.Simplex)

- check `elab_error`, raw `exact`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['h', 'h₀'], ['i₁', 'x₆'], ['i₂', 'x₇'], ['i₃', 'x₈'], ['h₁₂', 'h₁'], ['h₁₃', 'h₂'], ['h₂₃', 'h₃']]`

err:
```
Invalid argument name `x₆` for function

Hint: Perhaps you meant one of the following parameter names:
  • `i₁`: x̵₆̵i̲₁̲
  • `i₂`: x̵₆̵i̲₂̲
  • `i₃`: x̵₆̵i̲₃̲
```

source declaration:
```lean
@[simp] lemma acuteAngled_reindex_iff {s : Simplex ℝ P m} (e : Fin (m + 1) ≃ Fin (n + 1)) :
    (s.reindex e).AcuteAngled ↔ s.AcuteAngled := by
  refine ⟨fun h {i₁ i₂ i₃} h₁₂ h₁₃ h₂₃ ↦ ?_, fun h {i₁ i₂ i₃} h₁₂ h₁₃ h₂₃ ↦ ?_⟩
  · convert! h (i₁ := e i₁) (i₂ := e i₂) (i₃ := e i₃) ?_ ?_ ?_ using 1 <;> simp [*]
  · convert! h (i₁ := e.symm i₁) (i₂ := e.symm i₂) (i₃ := e.symm i₃) ?_ ?_ ?_ using 1 <;> simp [*]
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2}
  [NormedAddCommGroup x₀] [InnerProductSpace ℝ x₀] [MetricSpace x₁] [NormedAddTorsor x₀ x₁]
  {x₂ x₃ : ℕ} {x₄ : Affine.Simplex ℝ x₁ x₂} (x₅ : Fin (x₂ + 1) ≃ Fin (x₃ + 1)) :
  Affine.Simplex.AcuteAngled (Affine.Simplex.reindex x₄ x₅) ↔ Affine.Simplex.AcuteAngled x₄
```

stored canonical proof:
```lean
:= by
  refine ⟨fun h₀ {x₆ x₇ x₈} h₁ h₂ h₃ ↦ ?_, fun h₀ {x₆ x₇ x₈} h₁ h₂ h₃ ↦ ?_⟩
  · convert! h₀ (x₆ := x₅ x₆) (x₇ := x₅ x₇) (x₈ := x₅ x₈) ?_ ?_ ?_ using 1 <;> simp [*]
  · convert! h₀ (x₆ := x₅.symm x₆) (x₇ := x₅.symm x₇) (x₈ := x₅.symm x₈) ?_ ?_ ?_ using 1 <;> simp [*]
```

## row 11748 `AlgebraicGeometry.IsZariskiLocalAtTarget.of_range_subset_iSup` (Mathlib.AlgebraicGeometry.Morphisms.Basic)

- check `elab_error`, raw `alpha_univ`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[['g', 'x₈'], ['i', 'x₉'], ['heq', 'h₂'], ['e', 'x₁₀']]`

err:
```
Invalid field `x₄`: The environment does not contain `TopologicalSpace.Opens.x₄`, so it is not possible to project the field `x₄` from an expression
  ⨆ x₉, x₅ x₉
of type `Opens ↥x₂`
```

source declaration:
```lean
set_option backward.defeqAttrib.useBackward true in
lemma of_range_subset_iSup [P.RespectsRight @IsOpenImmersion] {ι : Type*} (U : ι → Y.Opens)
    (H : Set.range f ⊆ (⨆ i, U i : Y.Opens)) (hf : ∀ i, P (f ∣_ U i)) : P f := by
  let g : X ⟶ (⨆ i, U i : Y.Opens) := IsOpenImmersion.lift (Scheme.Opens.ι _) f (by simpa using H)
  rw [← IsOpenImmersion.lift_fac (⨆ i, U i).ι f (by simpa using H)]
  apply MorphismProperty.RespectsRight.postcomp (Q := @IsOpenImmersion) _ inferInstance
  rw [iff_of_iSup_eq_top (P := P) (U := fun i : ι ↦ (⨆ i, U i).ι ⁻¹ᵁ U i)]
  · intro i
    have heq : g ⁻¹ᵁ (⨆ i, U i).ι ⁻¹ᵁ U i = f ⁻¹ᵁ U i := by
      change (g ≫ (⨆ i, U i).ι) ⁻¹ᵁ U i = _
      simp [g]
    let e : Arrow.mk (g ∣_ (⨆ i, U i).ι ⁻¹ᵁ U i) ≅ Arrow.mk (f ∣_ U i) :=
        Arrow.isoMk (X.isoOfEq heq) (Scheme.Opens.isoOfLE (le_iSup U i)) <| by
      simp [← CategoryTheory.cancel_mono (U i).ι, g]
    rw [P.arrow_mk_iso_iff e]
    exact hf i
  apply (⨆ i, U i).ι.image_injective
  dsimp
  rw [Scheme.Hom.image_iSup, Scheme.Hom.image_top_eq_opensRange, Scheme.Opens.opensRange_ι]
  simp [Scheme.Hom.image_preimage_eq_opensRange_inf, le_iSup U]
```

stored statement render:
```lean
{x₀ : CategoryTheory.MorphismProperty AlgebraicGeometry.Scheme}
  [AlgebraicGeometry.IsZariskiLocalAtTarget x₀] {x₁ x₂ : AlgebraicGeometry.Scheme} {x₃ : x₁ ⟶ x₂}
  [CategoryTheory.MorphismProperty.RespectsRight x₀ AlgebraicGeometry.IsOpenImmersion]
  {x₄ : Type u_1} (x₅ : x₄ → AlgebraicGeometry.Scheme.Opens x₂)
  (h₀ : Set.range ⇑x₃ ⊆ ↑(⨆ (x₆ : x₄), x₅ x₆)) (h₁ : ∀ (x₇ : x₄), x₀ (x₃ ∣_ x₅ x₇)) : x₀ x₃
```

stored canonical proof:
```lean
:= by
  let x₈ : x₁ ⟶ (⨆ x₉, x₅ x₉ : x₂.Opens) := IsOpenImmersion.lift (Scheme.Opens.ι _) x₃ (by simpa using h₀)
  rw [← IsOpenImmersion.lift_fac (⨆ x₉, x₅ x₉).ι x₃ (by simpa using h₀)]
  apply MorphismProperty.RespectsRight.postcomp (Q := @IsOpenImmersion) _ inferInstance
  rw [iff_of_iSup_eq_top (P := x₀) (U := fun x₉ : x₄ ↦ (⨆ x₉, x₅ x₉).ι ⁻¹ᵁ x₅ x₉)]
  · intro x₉
    have h₂ : x₈ ⁻¹ᵁ (⨆ x₉, x₅ x₉).ι ⁻¹ᵁ x₅ x₉ = x₃ ⁻¹ᵁ x₅ x₉ := by
      change (x₈ ≫ (⨆ x₉, x₅ x₉).ι) ⁻¹ᵁ x₅ x₉ = _
      simp [x₈]
    let x₁₀ : Arrow.mk (x₈ ∣_ (⨆ x₉, x₅ x₉).ι ⁻¹ᵁ x₅ x₉) ≅ Arrow.mk (x₃ ∣_ x₅ x₉) :=
        Arrow.isoMk (x₁.isoOfEq h₂) (Scheme.Opens.isoOfLE (le_iSup x₅ x₉)) <| by
      simp [← CategoryTheory.cancel_mono (x₅ x₉).ι, x₈]
    rw [x₀.arrow_mk_iso_iff x₁₀]
    exact h₁ x₉
  apply (⨆ x₉, x₅ x₉).x₄.image_injective
  dsimp
  rw [Scheme.Hom.image_iSup, Scheme.Hom.image_top_eq_opensRange, Scheme.Opens.opensRange_ι]
  simp [Scheme.Hom.image_preimage_eq_opensRange_inf, le_iSup x₅]
```

## row 12778 `AlgebraicGeometry.Scheme.Hom.quasiFiniteAt` (Mathlib.AlgebraicGeometry.Morphisms.QuasiFinite)

- check `elab_error`, raw `alpha_univ`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[['hf', 'h₀']]`

err:
```
x₂ is not of type `RingHom`
```

source declaration:
```lean
lemma Scheme.Hom.quasiFiniteAt [LocallyQuasiFinite f] (x : X) :
    f.QuasiFiniteAt x := by
  refine HasRingHomProperty.stalkMap ?_ ‹_› x
  introv hf
  algebraize [f]
  refine .of_comp (g := algebraMap R _) ?_
  convert!
    RingHom.quasiFinite_algebraMap.mpr
      (inferInstance : Algebra.QuasiFinite R (Localization.AtPrime J))
  ext; simp; rfl
```

stored statement render:
```lean
{x₀ x₁ : AlgebraicGeometry.Scheme} (x₂ : x₀ ⟶ x₁)
  [AlgebraicGeometry.LocallyQuasiFinite x₂] (x₃ : ↥x₀) :
  AlgebraicGeometry.Scheme.Hom.QuasiFiniteAt x₂ x₃
```

stored canonical proof:
```lean
:= by
  refine HasRingHomProperty.stalkMap ?_ ‹_› x₃
  introv h₀
  algebraize [x₂]
  refine .of_comp (g := algebraMap R _) ?_
  convert!
    RingHom.quasiFinite_algebraMap.mpr
      (inferInstance : Algebra.QuasiFinite R (Localization.AtPrime J))
  ext; simp; rfl
```

## row 28695 `CategoryTheory.Functor.IsStronglyCartesian.isIso_of_base_isIso` (Mathlib.CategoryTheory.FiberedCategory.Cartesian)

- check `elab_error`, raw `alpha_univ`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[["φ'", 'x₉'], ['inv_hom', 'h₀'], ['h₁', 'h₁']]`

err:
```
Unknown identifier `x₃`
```

source declaration:
```lean
/-- A strongly Cartesian morphism lying over an isomorphism is an isomorphism. -/
lemma isIso_of_base_isIso (φ : a ⟶ b) [IsStronglyCartesian p f φ] [IsIso f] : IsIso φ := by
  subst_hom_lift p f φ; clear a b R S
  -- Let `φ` be the morphism induced by applying universal property to `𝟙 b` lying over `f⁻¹ ≫ f`.
  let φ' := map p (p.map φ) φ (IsIso.inv_hom_id (p.map φ)).symm (𝟙 b)
  use φ'
  -- `φ' ≫ φ = 𝟙 b` follows immediately from the universal property.
  have inv_hom : φ' ≫ φ = 𝟙 b := fac p (p.map φ) φ _ (𝟙 b)
  refine ⟨?_, inv_hom⟩
  -- We will now show that `φ ≫ φ' = 𝟙 a` by showing that `(φ ≫ φ') ≫ φ = 𝟙 a ≫ φ`.
  have h₁ : IsHomLift p (𝟙 (p.obj a)) (φ ≫ φ') := by
    rw [← IsIso.hom_inv_id (p.map φ)]
    apply IsHomLift.comp
  apply IsStronglyCartesian.ext p (p.map φ) φ (𝟙 (p.obj a))
  simp only [assoc, inv_hom, comp_id, id_comp]
```

stored statement render:
```lean
{x₀ : Type u₁}
  {x₁ : Type u₂} [CategoryTheory.Category x₀] [CategoryTheory.Category x₁] (x₂ : x₁ ⥤ x₀)
  {x₃ x₄ : x₀} {x₅ x₆ : x₁} (x₇ : x₃ ⟶ x₄) (x₈ : x₅ ⟶ x₆)
  [CategoryTheory.Functor.IsStronglyCartesian x₂ x₇ x₈] [CategoryTheory.IsIso x₇] :
  CategoryTheory.IsIso x₈
```

stored canonical proof:
```lean
:= by
  subst_hom_lift x₂ x₇ x₈; clear x₅ x₆ x₃ x₄
                                                                                                  
  let x₉ := map x₂ (x₂.map x₈) x₈ (IsIso.inv_hom_id (x₂.map x₈)).symm (𝟙 x₆)
  use x₉
                                                                    
  have h₀ : x₉ ≫ x₈ = 𝟙 x₆ := fac x₂ (x₂.map x₈) x₈ _ (𝟙 x₆)
  refine ⟨?_, h₀⟩
                                                                                   
  have h₁ : IsHomLift x₂ (𝟙 (x₂.obj x₅)) (x₈ ≫ x₉) := by
    rw [← IsIso.hom_inv_id (x₂.map x₈)]
    apply IsHomLift.comp
  apply IsStronglyCartesian.ext x₂ (x₂.map x₈) x₈ (𝟙 (x₂.obj x₅))
  simp only [assoc, h₀, comp_id, id_comp]
```

## row 28705 `CategoryTheory.Functor.IsStronglyCartesian.universal_property` (Mathlib.CategoryTheory.FiberedCategory.Cartesian)

- check `elab_error`, raw `alpha_univ`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[]`

err:
```
Unknown identifier `x₄`
```

source declaration:
```lean
/-- The universal property of a strongly Cartesian morphism.

This lemma is more flexible with respect to non-definitional equalities than the field
`universal_property'` of `IsStronglyCartesian`. -/
lemma universal_property {R' : 𝒮} {a' : 𝒳} (g : R' ⟶ R) (f' : R' ⟶ S) (hf' : f' = g ≫ f)
    (φ' : a' ⟶ b) [IsHomLift p f' φ'] : ∃! χ : a' ⟶ a, IsHomLift p g χ ∧ χ ≫ φ = φ' := by
  subst_hom_lift p f' φ'; clear a b R S
  have : p.IsHomLift (g ≫ f) φ' := (hf' ▸ inferInstance)
  apply IsStronglyCartesian.universal_property' f
```

stored statement render:
```lean
{x₀ : Type u₁}
  {x₁ : Type u₂} [CategoryTheory.Category x₀] [CategoryTheory.Category x₁] (x₂ : x₁ ⥤ x₀)
  {x₃ x₄ : x₀} {x₅ x₆ : x₁} (x₇ : x₃ ⟶ x₄) (x₈ : x₅ ⟶ x₆)
  [CategoryTheory.Functor.IsStronglyCartesian x₂ x₇ x₈] {x₉ : x₀} {x₁₀ : x₁} (x₁₁ : x₉ ⟶ x₃)
  (x₁₂ : x₉ ⟶ x₄) (h₀ : x₁₂ = x₁₁ ≫ x₇) (x₁₃ : x₁₀ ⟶ x₆)
  [CategoryTheory.Functor.IsHomLift x₂ x₁₂ x₁₃] :
  ∃! x₁₄ : x₁₀ ⟶ x₅, CategoryTheory.Functor.IsHomLift x₂ x₁₁ x₁₄ ∧ x₁₄ ≫ x₈ = x₁₃
```

stored canonical proof:
```lean
:= by
  subst_hom_lift x₂ x₁₂ x₁₃; clear x₅ x₆ x₃ x₄
  have : x₂.IsHomLift (x₁₁ ≫ x₇) x₁₃ := (h₀ ▸ inferInstance)
  apply IsStronglyCartesian.universal_property' x₇
```

## row 43542 `CategoryTheory.NonPreadditiveAbelian.sub_zero` (Mathlib.CategoryTheory.Abelian.NonPreadditive)

- check `elab_error`, raw `alpha_univ`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[]`

err:
```
Case tag `x₃.g` not found.

Hint: Available tags:
  • `a.f`: x̵₃̵.̵g̵a̲.̲f̲
  • `a.g`: x̵₃̵a̲.g
  • `a`: x̵₃̵.̵g̵a̲
```

source declaration:
```lean
theorem sub_zero {X Y : C} (a : X ⟶ Y) : a - 0 = a := by
  rw [sub_def]
  conv_lhs =>
    congr; congr; rw [← Category.comp_id a]
    case a.g => rw [show 0 = a ≫ (0 : Y ⟶ Y) by simp]
  rw [← prod.comp_lift, Category.assoc, lift_σ, Category.comp_id]
```

stored statement render:
```lean
{x₀ : Type u} [CategoryTheory.Category x₀]
  [CategoryTheory.NonPreadditiveAbelian x₀] {x₁ x₂ : x₀} (x₃ : x₁ ⟶ x₂) : x₃ - 0 = x₃
```

stored canonical proof:
```lean
:= by
  rw [sub_def]
  conv_lhs =>
    congr; congr; rw [← Category.comp_id x₃]
    case x₃.g => rw [show 0 = x₃ ≫ (0 : x₂ ⟶ x₂) by simp]
  rw [← prod.comp_lift, Category.assoc, lift_σ, Category.comp_id]
```

## row 66409 `ContinuousMap.continuous_mkD_restrict_of_uncurry` (Mathlib.Topology.CompactOpen)

- check `elab_error`, raw `alpha`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['x', 'x₇'], ['hz', 'h₁'], ['xz', 'x₈']]`

err:
```
Unknown identifier `x₇`
```

source declaration:
```lean
open Set in
lemma continuous_mkD_restrict_of_uncurry {t : Set X}
    (f : T → X → Y) (g : C(t, Y)) (f_cont : ContinuousOn (Function.uncurry f) (univ ×ˢ t)) :
    Continuous (fun x ↦ mkD (t.domRestrict (f x)) g) := by
  have (x : _) : ContinuousOn (f x) t :=
    f_cont.comp (Continuous.prodMk_right x).continuousOn fun _ hz ↦ ⟨trivial, hz⟩
  refine continuous_of_continuous_uncurry _ ?_
  conv in mkD _ _ => rw [mkD_of_continuousOn (this x)]
  exact f_cont.comp_continuous (.prodMap continuous_id continuous_subtype_val)
    fun xz ↦ ⟨trivial, xz.2.2⟩
```

stored statement render:
```lean
{x₀ : Type u_2} {x₁ : Type u_3}
  {x₂ : Type u_5} [TopologicalSpace x₀] [TopologicalSpace x₁] [TopologicalSpace x₂] {x₃ : Set x₀}
  (x₄ : x₂ → x₀ → x₁) (x₅ : C(↑x₃, x₁)) (h₀ : ContinuousOn (Function.uncurry x₄) (Set.univ ×ˢ x₃)) :
  Continuous fun (x₆ : x₂) ↦ ContinuousMap.mkD (Set.domRestrict x₃ (x₄ x₆)) x₅
```

stored canonical proof:
```lean
:= by
  have (x₇ : _) : ContinuousOn (x₄ x₇) x₃ :=
    h₀.comp (Continuous.prodMk_right x₇).continuousOn fun _ h₁ ↦ ⟨trivial, h₁⟩
  refine continuous_of_continuous_uncurry _ ?_
  conv in mkD _ _ => rw [mkD_of_continuousOn (this x₇)]
  exact h₀.comp_continuous (.prodMap continuous_id continuous_subtype_val)
    fun x₈ ↦ ⟨trivial, x₈.2.2⟩
```

## row 70618 `DifferentiableWithinAt.hasFDerivWithinAt` (Mathlib.Analysis.Calculus.FDeriv.Basic)

- check `elab_error`, raw `alpha`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[]`

err:
```
Application type mismatch: The argument
  h₀
has type
  ¬HasFDerivWithinAt x₃ 0 x₅ x₄
but is expected to have type
  ∃ x, ?m.48 x
in the application
  Classical.choose_spec h₀
```

source declaration:
```lean
theorem DifferentiableWithinAt.hasFDerivWithinAt (h : DifferentiableWithinAt 𝕜 f s x) :
    HasFDerivWithinAt f (fderivWithin 𝕜 f s x) s x := by
  simp only [fderivWithin, dif_pos h]
  split_ifs with h₀
  exacts [h₀, Classical.choose_spec h]
```

stored statement render:
```lean
{x₀ : Type u_1}
  [NontriviallyNormedField x₀] {x₁ : Type u_2} [AddCommGroup x₁] [Module x₀ x₁]
  [TopologicalSpace x₁] {x₂ : Type u_3} [AddCommGroup x₂] [Module x₀ x₂] [TopologicalSpace x₂]
  {x₃ : x₁ → x₂} {x₄ : x₁} {x₅ : Set x₁} (h₀ : DifferentiableWithinAt x₀ x₃ x₅ x₄) :
  HasFDerivWithinAt x₃ (fderivWithin x₀ x₃ x₅ x₄) x₅ x₄
```

stored canonical proof:
```lean
:= by
  simp only [fderivWithin, dif_pos h₀]
  split_ifs with h₀
  exacts [h₀, Classical.choose_spec h₀]
```

## row 84968 `Finset.ciInf_eq_min'_image` (Mathlib.Order.ConditionallyCompleteLattice.Finset)

- check `elab_error`, raw `defeq_inst`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `0` tries `[[0, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
could not synthesize default value for parameter 'h'' using tactics
```

source declaration:
```lean
theorem Finset.ciInf_eq_min'_image {s : Finset ι} (h : ∃ x ∈ s, f x ≤ sInf ∅)
    (h' : (s.image f).Nonempty := by exact image_nonempty.mpr (h.imp fun _ ↦ And.left)) :
    ⨅ i ∈ s, f i = (s.image f).min' h' := by
  rw [← OrderDual.toDual_inj, toDual_min', toDual_iInf]
  simp only [toDual_iInf]
  rw [ciSup_eq_max'_image _ h]
  simp only [image_image]
  congr
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2}
  [ConditionallyCompleteLinearOrder x₁] (x₂ : x₀ → x₁) {x₃ : Finset x₀}
  (h₀ : ∃ x₄ ∈ x₃, x₂ x₄ ≤ InfSet.sInf ∅)
  (h₁ : Finset.Nonempty (Finset.image x₂ x₃) := by
    exact image_nonempty.mpr (h.imp fun _ ↦ And.left)) :
  ⨅ x₅ ∈ x₃, x₂ x₅ = Finset.min' (Finset.image x₂ x₃) h₁
```

stored canonical proof:
```lean
:= by
  rw [← OrderDual.toDual_inj, toDual_min', toDual_iInf]
  simp only [toDual_iInf]
  rw [ciSup_eq_max'_image _ h₀]
  simp only [image_image]
  congr
```

## row 86362 `Finset.intervalGapsWithin_fst_le_snd` (Mathlib.Order.Interval.Finset.Gaps)

- check `elab_error`, raw `exact`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['hj₁', 'h₄'], ['hk', 'h₅'], ['hj₂', 'h₆'], ['hj₃', 'h₇'], ['G', 'x₈'], ['hG', 'h₈'], ['hFabi', 'h₉']]`

err:
```
Invalid argument name `z` for function

Hint: Perhaps you meant one of the following parameter names:
  • `x₆`: z̵x̲₆̲
```

source declaration:
```lean
set_option backward.isDefEq.respectTransparency false in
theorem intervalGapsWithin_fst_le_snd {a b : α} (hab : a ≤ b)
    (hFab : ∀ ⦃z⦄, z ∈ F → a ≤ z.1 ∧ z.1 ≤ z.2 ∧ z.2 ≤ b)
    (hF : (SetLike.coe F).PairwiseDisjoint (fun z ↦ Set.Icc z.1 z.2)) :
    (F.intervalGapsWithin h a b j).1 ≤ (F.intervalGapsWithin h a b j).2 := by
  wlog hj : j < k + 1 generalizing j
  · convert! this (j : Fin (k + 1)) (by grind) using 3 <;> grind [cast_val_eq_self]
  by_cases hj₁ : j = 0
  · simp only [hj₁]
    by_cases hk : 0 = k
    · simp only [natCast_zero, intervalGapsWithin_zero_fst]
      simp [show 0 = last k by grind, hab]
    · exact hFab (F.intervalGapsWithin_mapsTo h a b (x := 0) (by grind)) |>.left
  have hk : k - 1 + 1 = k := by omega
  by_cases hj₂ : j = k
  · simp only [hj₂, natCast_eq_last, intervalGapsWithin_last_snd, ge_iff_le]
    convert! hFab (F.intervalGapsWithin_mapsTo h a b (x := j - 1) (by grind)) |>.right.right using 1
    simp [hj₂, hk]
  rw [intervalGapsWithin_fst_of_lt_lt (hj₁ := by omega) (hj₂ := by omega),
      intervalGapsWithin_snd_of_lt (hj := by omega)]
  have hj₃ : (⟨j - 1, by omega⟩ : Fin k) ≠ ⟨j, by omega⟩ := by grind
  set G := F.orderEmbOfFin (α := α ×ₗ α) h
  have := hF (by simp [G, F.orderEmbOfFin_mem (α := α ×ₗ α)])
    (by simp [G, F.orderEmbOfFin_mem (α := α ×ₗ α)]) (G.injective.ne (hj₃))
  contrapose! this
  simp only [Set.not_disjoint_iff, Set.mem_Icc]
  use (G ⟨j, by omega⟩).1
  have hG : (G ⟨j - 1, by omega⟩).1 ≤ (G ⟨j, by omega⟩).1 :=
    Prod.Lex.le_iff'.mp (G.monotone (by simp [le_iff_val_le_val])) |>.left
  have hFabi := hFab (z := G ⟨j, by omega⟩) (by simp [G, F.orderEmbOfFin_mem (α := α ×ₗ α)])
  simp [hFabi, this.le, hG]
```

stored statement render:
```lean
{x₀ : Type u_1} [LinearOrder x₀] (x₁ : Finset (x₀ × x₀))
  {x₂ : ℕ} (h₀ : Finset.card x₁ = x₂) (x₃ : ℕ) {x₄ x₅ : x₀} (h₁ : x₄ ≤ x₅)
  (h₂ : ∀ ⦃x₆ : x₀ × x₀⦄, x₆ ∈ x₁ → x₄ ≤ Prod.fst x₆ ∧ Prod.fst x₆ ≤ Prod.snd x₆ ∧ Prod.snd x₆ ≤ x₅)
  (h₃ : Set.PairwiseDisjoint ↑x₁ fun (x₇ : x₀ × x₀) ↦ Set.Icc (Prod.fst x₇) (Prod.snd x₇)) :
  Prod.fst (Finset.intervalGapsWithin x₁ h₀ x₄ x₅ ↑x₃) ≤
    Prod.snd (Finset.intervalGapsWithin x₁ h₀ x₄ x₅ ↑x₃)
```

stored canonical proof:
```lean
:= by
  wlog hj : x₃ < x₂ + 1 generalizing x₃
  · convert! this (x₃ : Fin (x₂ + 1)) (by grind) using 3 <;> grind [cast_val_eq_self]
  by_cases h₄ : x₃ = 0
  · simp only [h₄]
    by_cases h₅ : 0 = x₂
    · simp only [natCast_zero, intervalGapsWithin_zero_fst]
      simp [show 0 = last x₂ by grind, h₁]
    · exact h₂ (x₁.intervalGapsWithin_mapsTo h₀ x₄ x₅ (x := 0) (by grind)) |>.left
  have h₅ : x₂ - 1 + 1 = x₂ := by omega
  by_cases h₆ : x₃ = x₂
  · simp only [h₆, natCast_eq_last, intervalGapsWithin_last_snd, ge_iff_le]
    convert! h₂ (x₁.intervalGapsWithin_mapsTo h₀ x₄ x₅ (x := x₃ - 1) (by grind)) |>.right.right using 1
    simp [h₆, h₅]
  rw [intervalGapsWithin_fst_of_lt_lt (hj₁ := by omega) (hj₂ := by omega),
      intervalGapsWithin_snd_of_lt (hj := by omega)]
  have h₇ : (⟨x₃ - 1, by omega⟩ : Fin x₂) ≠ ⟨x₃, by omega⟩ := by grind
  set x₈ := x₁.orderEmbOfFin (α := x₀ ×ₗ x₀) h₀
  have := h₃ (by simp [x₈, x₁.orderEmbOfFin_mem (α := x₀ ×ₗ x₀)])
    (by simp [x₈, x₁.orderEmbOfFin_mem (α := x₀ ×ₗ x₀)]) (x₈.injective.ne (h₇))
  contrapose! this
  simp only [Set.not_disjoint_iff, Set.mem_Icc]
  use (x₈ ⟨x₃, by omega⟩).1
  have h₈ : (x₈ ⟨x₃ - 1, by omega⟩).1 ≤ (x₈ ⟨x₃, by omega⟩).1 :=
    Prod.Lex.le_iff'.mp (x₈.monotone (by simp [le_iff_val_le_val])) |>.left
  have h₉ := h₂ (z := x₈ ⟨x₃, by omega⟩) (by simp [x₈, x₁.orderEmbOfFin_mem (α := x₀ ×ₗ x₀)])
  simp [h₉, this.le, h₈]
```

## row 102772 `Ideal.height_eq_zero_iff` (Mathlib.RingTheory.Ideal.Height)

- check `elab_error`, raw `alpha`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['h', 'h₀'], ['hI', 'h₁'], ["hI'", 'h₂'], ['b', 'x₂'], ['hb', 'h₃'], ['P', 'x₃'], ['hP₁', 'h₄'], ['hP₂', 'h₅'], ['hP₃', 'h₆']]`

err:
```
Invalid argument name `x₂` for function

Hint: Perhaps you meant one of the following parameter names:
  • `b`: x̵₂̵b̲
  • `x`: x₂̵
```

source declaration:
```lean
/-- A prime ideal has height zero if and only if it is minimal -/
lemma Ideal.height_eq_zero_iff {I : Ideal R} [I.IsPrime] : height I = 0 ↔ I ∈ minimalPrimes R := by
  rw [Ideal.height_eq_primeHeight, Ideal.primeHeight, Order.height_eq_zero,
    minimalPrimes_eq_minimals]
  refine ⟨fun h ↦ ⟨‹_›, ?_⟩, fun ⟨hI, hI'⟩ b hb ↦ hI' b.isPrime hb⟩
  by_contra! ⟨P, ⟨hP₁, ⟨hP₂, hP₃⟩⟩⟩
  exact hP₃ (h (b := ⟨P, hP₁⟩) hP₂)
```

stored statement render:
```lean
{x₀ : Type u_1} [CommRing x₀] {x₁ : Ideal x₀} [Ideal.IsPrime x₁] :
  Ideal.height x₁ = 0 ↔ x₁ ∈ minimalPrimes x₀
```

stored canonical proof:
```lean
:= by
  rw [Ideal.height_eq_primeHeight, Ideal.primeHeight, Order.height_eq_zero,
    minimalPrimes_eq_minimals]
  refine ⟨fun h₀ ↦ ⟨‹_›, ?_⟩, fun ⟨h₁, h₂⟩ x₂ h₃ ↦ h₂ x₂.isPrime h₃⟩
  by_contra! ⟨x₃, ⟨h₄, ⟨h₅, h₆⟩⟩⟩
  exact h₆ (h₀ (x₂ := ⟨x₃, h₄⟩) h₅)
```

## row 102834 `Ideal.iSup_primaryComponent_eq_top` (Mathlib.Algebra.Module.Torsion.PrimaryComponent)

- check `elab_error`, raw `alpha`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['x', 'x₃'], ['a', 'x₄'], ['ha', 'h₁'], ['hmem', 'h₂'], ['ha0', 'h₃'], ['v', 'x₅'], ['S', 'x₆'], ['i', 'x₇'], ['htop', 'h₄'], ['hPairwise', 'h₅'], ['j', 'x₈'], ['r', 'x₉'], ['hr', 'h₆'], ['s', 'x₁₀'], ['hs', 'h₇'], ['hrs', 'h₈'], ['P', 'x₁₁'], ['hxmem', 'h₉'], ['hPS', 'h₁₀'], ['b', 'h₁₁']]`

err:
```
Invalid argument name `x₃` for function

Hint: Perhaps you meant one of the following parameter names:
  • `x`: x₃̵
```

source declaration:
```lean
theorem iSup_primaryComponent_eq_top (h : IsTorsion A M) :
    ⨆ P : HeightOneSpectrum A, primaryComponent M (P : Ideal A) = ⊤ := by
  rw [eq_top_iff']
  intro x
  obtain ⟨⟨a : A, ha : a ∈ A⁰⟩, hmem : a • x = 0⟩ := h (x := x)
  replace hmem : x ∈ torsionBySet A M (span {a}) := by
    simp_all [← torsionBySet_eq_torsionBySet_span {a}]
  have ha0 : span {a} ≠ ⊥ := by simpa using nonZeroDivisors.ne_zero ha
  rw [← iInf_maxPowDividing_eq ha0] at hmem
  let : Fintype (mulSupport fun v : HeightOneSpectrum A => v.maxPowDividing (span {a})) :=
    Finite.fintype (hasFiniteMulSupport ha0)
  let S := (mulSupport fun v : HeightOneSpectrum A => v.maxPowDividing (span {a})).toFinset
  have : (⨅ i : HeightOneSpectrum A, i.maxPowDividing (span {a})) =
      (⨅ i ∈ S, i.maxPowDividing (span {a})) := by
    ext x
    constructor
    · aesop
    · simp only [mem_iInf]
      intro h i
      by_cases htop : i.maxPowDividing (span {a}) = ⊤ <;> simp_all [S]
  have hPairwise : (S : Set (HeightOneSpectrum _)).Pairwise
      fun i j ↦ i.maxPowDividing (span {a}) ⊔ j.maxPowDividing (span {a}) = ⊤ :=
    fun r hr s hs hrs ↦ (isCoprime_pow_of_ne _ _ hrs _ _).sup_eq
  rw [this, ← iSup_torsionBySet_ideal_eq_torsionBySet_iInf hPairwise] at hmem
  revert x
  rw [← SetLike.le_def]
  refine iSup_mono (fun P x hxmem ↦ ?_)
  by_cases hPS : P ∈ S
  · simp_all only [mem_nonZeroDivisors_iff_ne_zero, ne_eq, mem_toFinset, mem_mulSupport,
      one_eq_top, primaryComponent_mem, mem_torsionBySet_iff, SetLike.coe_sort_coe,
      Subtype.forall, iSup_pos, S]
    exact ⟨(Associates.mk P.asIdeal).count (Associates.mk (span {a})).factors, fun _ b ↦ hxmem _ b⟩
  · simp_all
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [CommRing x₀]
  [AddCommGroup x₁] [Module x₀ x₁] [IsDedekindDomain x₀] (h₀ : Module.IsTorsion x₀ x₁) :
  ⨆ (x₂ : IsDedekindDomain.HeightOneSpectrum x₀),
      Ideal.primaryComponent x₁ (IsDedekindDomain.HeightOneSpectrum.asIdeal x₂) =
    ⊤
```

stored canonical proof:
```lean
:= by
  rw [eq_top_iff']
  intro x₃
  obtain ⟨⟨x₄ : x₀, h₁ : x₄ ∈ x₀⁰⟩, h₂ : x₄ • x₃ = 0⟩ := h₀ (x₃ := x₃)
  replace h₂ : x₃ ∈ torsionBySet x₀ x₁ (span {x₄}) := by
    simp_all [← torsionBySet_eq_torsionBySet_span {x₄}]
  have h₃ : span {x₄} ≠ ⊥ := by simpa using nonZeroDivisors.ne_zero h₁
  rw [← iInf_maxPowDividing_eq h₃] at h₂
  let : Fintype (mulSupport fun x₅ : HeightOneSpectrum x₀ => x₅.maxPowDividing (span {x₄})) :=
    Finite.fintype (hasFiniteMulSupport h₃)
  let x₆ := (mulSupport fun x₅ : HeightOneSpectrum x₀ => x₅.maxPowDividing (span {x₄})).toFinset
  have : (⨅ x₇ : HeightOneSpectrum x₀, x₇.maxPowDividing (span {x₄})) =
      (⨅ x₇ ∈ x₆, x₇.maxPowDividing (span {x₄})) := by
    ext x₃
    constructor
    · aesop
    · simp only [mem_iInf]
      intro h₀ x₇
      by_cases h₄ : x₇.maxPowDividing (span {x₄}) = ⊤ <;> simp_all [x₆]
  have h₅ : (x₆ : Set (HeightOneSpectrum _)).Pairwise
      fun x₇ x₈ ↦ x₇.maxPowDividing (span {x₄}) ⊔ x₈.maxPowDividing (span {x₄}) = ⊤ :=
    fun x₉ h₆ x₁₀ h₇ h₈ ↦ (isCoprime_pow_of_ne _ _ h₈ _ _).sup_eq
  rw [this, ← iSup_torsionBySet_ideal_eq_torsionBySet_iInf h₅] at h₂
  revert x₃
  rw [← SetLike.le_def]
  refine iSup_mono (fun x₁₁ x₃ h₉ ↦ ?_)
  by_cases h₁₀ : x₁₁ ∈ x₆
  · simp_all only [mem_nonZeroDivisors_iff_ne_zero, ne_eq, mem_toFinset, mem_mulSupport,
      one_eq_top, primaryComponent_mem, mem_torsionBySet_iff, SetLike.coe_sort_coe,
      Subtype.forall, iSup_pos, x₆]
    exact ⟨(Associates.mk x₁₁.asIdeal).count (Associates.mk (s
```

## row 117891 `LinearEquiv.transvection.inv_eq` (Mathlib.LinearAlgebra.Transvection.Basic)

- check `elab_error`, raw `defeq_inst`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `0` tries `[[0, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
could not synthesize default value for parameter 'hv'' using tactics
```

source declaration:
```lean
theorem inv_eq {f : Dual R V} {v : V}
    (hv : f v = 0) (hv' : f (-v) = 0 := by simp [hv]) :
    (transvection hv)⁻¹ = transvection hv' :=
  symm_eq hv
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [Ring x₀]
  [AddCommGroup x₁] [Module x₀ x₁] {x₂ : Module.Dual x₀ x₁} {x₃ : x₁} (h₀ : x₂ x₃ = 0)
  (h₁ : x₂ (-x₃) = 0 := by simp [hv]) :
  (LinearEquiv.transvection h₀)⁻¹ = LinearEquiv.transvection h₁
```

stored canonical proof:
```lean
:=
  symm_eq h₀
```

## row 149949 `MvPolynomial.irreducible_of_forall_totalDegree_le` (Mathlib.FieldTheory.SeparablyGenerated)

- check `elab_error`, raw `exact`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[["h'", 'h₃'], ['q₁', 'x₆'], ['q₂', 'x₇'], ['e', 'h₄'], ['ne', 'h₅']]`

err:
```
invalid `▸` notation, the equality
  h₄
has type 
  x₄ = x₆ * x₇
but neither side of the equality is mentioned in the type
  (aeval x₃) x₆ = 0
```

source declaration:
```lean
/-- If `F` has minimal total degree among the relations of `a`, then `F` is irreducible. -/
lemma irreducible_of_forall_totalDegree_le (hF0 : F ≠ 0) (hFa : F.aeval a = 0) : Irreducible F := by
  refine ⟨fun h' ↦ (h'.map (aeval a)).ne_zero hFa, fun q₁ q₂ e ↦ ?_⟩
  wlog h₁ : aeval a q₁ = 0 generalizing q₁ q₂
  · exact .symm (this q₂ q₁ (e.trans (mul_comm ..)) <| by
      simpa [h₁, hFa] using Eq.symm <| congr(aeval a $e))
  have ne := mul_ne_zero_iff.mp (e ▸ hF0)
  have := HF q₁ ne.1 h₁
  rw [e, totalDegree_mul_of_isDomain ne.1 ne.2, add_le_iff_nonpos_right, nonpos_iff_eq_zero] at this
  refine .inr (isUnit_iff_totalDegree_of_isReduced.mpr ⟨?_, this⟩)
  rw [totalDegree_eq_zero_iff_eq_C.mp this] at ne
  simpa using ne.2
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2}
  {x₂ : Type u_3} [Field x₀] [Field x₁] [Algebra x₀ x₁] {x₃ : x₂ → x₁} {x₄ : MvPolynomial x₂ x₀}
  (h₀ :
    ∀ (x₅ : MvPolynomial x₂ x₀),
      x₅ ≠ 0 →
        (MvPolynomial.aeval x₃) x₅ = 0 → MvPolynomial.totalDegree x₄ ≤ MvPolynomial.totalDegree x₅)
  (h₁ : x₄ ≠ 0) (h₂ : (MvPolynomial.aeval x₃) x₄ = 0) : Irreducible x₄
```

stored canonical proof:
```lean
:= by
  refine ⟨fun h₃ ↦ (h₃.map (aeval x₃)).ne_zero h₂, fun x₆ x₇ h₄ ↦ ?_⟩
  wlog h₁ : aeval x₃ x₆ = 0 generalizing x₆ x₇
  · exact .symm (this x₇ x₆ (h₄.trans (mul_comm ..)) <| by
      simpa [h₁, h₂] using Eq.symm <| congr(aeval x₃ $h₄))
  have h₅ := mul_ne_zero_iff.mp (h₄ ▸ h₁)
  have := h₀ x₆ h₅.1 h₁
  rw [h₄, totalDegree_mul_of_isDomain h₅.1 h₅.2, add_le_iff_nonpos_right, nonpos_iff_eq_zero] at this
  refine .inr (isUnit_iff_totalDegree_of_isReduced.mpr ⟨?_, this⟩)
  rw [totalDegree_eq_zero_iff_eq_C.mp this] at h₅
  simpa using h₅.2
```

## row 163056 `PFunctor.M.ext_aux` (Mathlib.Data.PFunctor.Univariate.M)

- check `elab_error`, raw `alpha_univ`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[['n_ih', 'h₃'], ['a', 'x₆'], ['f₃', 'x₇'], ['f₂', 'x₈'], ['hAgree₂', 'h₄'], ['h₂', 'h₅'], ['f₁', 'x₉'], ['h₁', 'h₆'], ['hAgree₁', 'h₇'], ['clr', 'h₈'], ['i', 'x₁₀'], ['h', 'h₉']]`

err:
```
Unknown identifier `ps`
```

source declaration:
```lean
theorem ext_aux [Inhabited (M F)] [DecidableEq F.A] {n : ℕ} (x y z : M F) (hx : Agree' n z x)
    (hy : Agree' n z y) (hrec : ∀ ps : Path F, n = ps.length → iselect ps x = iselect ps y) :
    x.approx (n + 1) = y.approx (n + 1) := by
  induction n generalizing x y z with
  | zero =>
    specialize hrec [] rfl
    induction x using PFunctor.M.casesOn'
    induction y using PFunctor.M.casesOn'
    simp only [iselect_nil] at hrec
    subst hrec
    simp only [approx_mk, heq_iff_eq, CofixA.intro.injEq,
      eq_iff_true_of_subsingleton, and_self]
  | succ n n_ih =>
    cases hx
    cases hy
    induction x using PFunctor.M.casesOn'
    induction y using PFunctor.M.casesOn'
    subst z
    iterate 3 (have := mk_inj ‹_›; cases this)
    rename_i n_ih a f₃ f₂ hAgree₂ _ _ h₂ _ _ f₁ h₁ hAgree₁ clr
    simp only [approx_mk]
    have := mk_inj h₁
    cases this; clear h₁
    have := mk_inj h₂
    cases this; clear h₂
    congr
    ext i
    apply n_ih
    · solve_by_elim
    · solve_by_elim
    introv h
    specialize hrec (⟨_, i⟩ :: ps) (congr_arg _ h)
    simp only [iselect_cons] at hrec
    exact hrec
```

stored statement render:
```lean
{x₀ : PFunctor} [Inhabited (PFunctor.M x₀)]
  [DecidableEq (PFunctor.A x₀)] {x₁ : ℕ} (x₂ x₃ x₄ : PFunctor.M x₀)
  (h₀ : PFunctor.M.Agree' x₁ x₄ x₂) (h₁ : PFunctor.M.Agree' x₁ x₄ x₃)
  (h₂ :
    ∀ (x₅ : PFunctor.Approx.Path x₀),
      x₁ = List.length x₅ → PFunctor.M.iselect x₅ x₂ = PFunctor.M.iselect x₅ x₃) :
  PFunctor.MIntl.approx x₂ (x₁ + 1) = PFunctor.MIntl.approx x₃ (x₁ + 1)
```

stored canonical proof:
```lean
:= by
  induction x₁ generalizing x₂ x₃ x₄ with
  | zero =>
    specialize h₂ [] rfl
    induction x₂ using PFunctor.M.casesOn'
    induction x₃ using PFunctor.M.casesOn'
    simp only [iselect_nil] at h₂
    subst h₂
    simp only [approx_mk, heq_iff_eq, CofixA.intro.injEq,
      eq_iff_true_of_subsingleton, and_self]
  | succ x₁ h₃ =>
    cases h₀
    cases h₁
    induction x₂ using PFunctor.M.casesOn'
    induction x₃ using PFunctor.M.casesOn'
    subst x₄
    iterate 3 (have := mk_inj ‹_›; cases this)
    rename_i h₃ x₆ x₇ x₈ h₄ _ _ h₅ _ _ x₉ h₆ h₇ h₈
    simp only [approx_mk]
    have := mk_inj h₆
    cases this; clear h₆
    have := mk_inj h₅
    cases this; clear h₅
    congr
    ext x₁₀
    apply h₃
    · solve_by_elim
    · solve_by_elim
    introv h₉
    specialize h₂ (⟨_, x₁₀⟩ :: ps) (congr_arg _ h₉)
    simp only [iselect_cons] at h₂
    exact h₂
```

## row 164543 `Partition.IsRepFun.exists_extend_partial` (Mathlib.Order.Partition.Basic)

- check `elab_error`, raw `exact`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['f', 'x₁₁'], ['a', 'x₁₂'], ['ha', 'h₃'], ['hb', 'h₄'], ['b', 'x₁₃'], ['hfdef', 'h₅'], ['hab', 'h₆']]`

err:
```
Function expected at
  h₂
but this term has type
  ∃ x₁₃_1, x₃.Rel x₁₃ ↑x₁₃_1

Note: Expected a function because this term is being applied to the argument
  _
```

source declaration:
```lean
/-- Any partially defined representative function extends to a complete one. -/
lemma exists_extend_partial (P : Partition u) (f₀ : t → α)
    (h_notMem : ∀ x : t, x.1 ∉ u → f₀ x = x) (h_mem : ∀ x : t, x.1 ∈ u → P.Rel x (f₀ x))
    (h_eq : ∀ x y : t, P.Rel x y → f₀ x = f₀ y) : ∃ f, IsRepFun P f ∧ ∀ x : t, f x = f₀ x := by
  classical
  set f : α → α := fun a ↦ if ha : a ∈ u then
    (if hb : ∃ b : t, P.Rel a b then f₀ hb.choose else P.rep (P.partOf_mem ha)) else a with hfdef
  refine ⟨f, ⟨fun a ha ↦ by simp [hfdef, ha], fun a ha ↦ ?_, fun a b hab ↦ ?_⟩, fun a ↦ ?_⟩
  · simp only [hfdef, ha, ↓reduceDIte]
    split_ifs with h
    · exact h.choose_spec.trans <| h_mem h.choose h.choose_spec.right_mem
    push Not at h
    exact P.rep_rel (P.partOf_mem ha) (P.mem_partOf ha)
  · simp_rw [hfdef, dif_pos hab.left_mem, dif_pos hab.right_mem]
    split_ifs with h₁ h₂ h₂
    · exact h_eq _ _ <| (hab.symm.trans h₁.choose_spec).symm.trans h₂.choose_spec
    · exact h₂ ⟨_, hab.symm.trans h₁.choose_spec⟩ |>.elim
    · exact h₁ ⟨_, hab.trans h₂.choose_spec⟩ |>.elim
    congr 1
    rwa [← rel_iff_partOf_eq_partOf_of_mem _ hab.left_mem hab.right_mem]
  obtain (ha | ha) := em (a.1 ∈ u) |>.symm
  · simp [hfdef, ha, h_notMem _ ha]
  simp only [hfdef, ha, ↓reduceDIte]
  split_ifs with h
  · exact h_eq _ _ h.choose_spec |>.symm
  exact h ⟨a, rel_rfl_iff.mpr ha⟩ |>.elim
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ x₂ : Set x₀} (x₃ : Partition x₂)
  (x₄ : ↑x₁ → x₀) (h₀ : ∀ (x₅ : ↑x₁), ↑x₅ ∉ x₂ → x₄ x₅ = ↑x₅)
  (h₁ : ∀ (x₆ : ↑x₁), ↑x₆ ∈ x₂ → Partition.Rel x₃ (↑x₆) (x₄ x₆))
  (h₂ : ∀ (x₇ x₈ : ↑x₁), Partition.Rel x₃ ↑x₇ ↑x₈ → x₄ x₇ = x₄ x₈) :
  ∃ (x₉ : x₀ → x₀), Partition.IsRepFun x₃ x₉ ∧ ∀ (x₁₀ : ↑x₁), x₉ ↑x₁₀ = x₄ x₁₀
```

stored canonical proof:
```lean
:= by
  classical
  set x₁₁ : x₀ → x₀ := fun x₁₂ ↦ if h₃ : x₁₂ ∈ x₂ then
    (if h₄ : ∃ x₁₃ : x₁, x₃.Rel x₁₂ x₁₃ then x₄ h₄.choose else x₃.rep (x₃.partOf_mem h₃)) else x₁₂ with h₅
  refine ⟨x₁₁, ⟨fun x₁₂ h₃ ↦ by simp [h₅, h₃], fun x₁₂ h₃ ↦ ?_, fun x₁₂ x₁₃ h₆ ↦ ?_⟩, fun x₁₂ ↦ ?_⟩
  · simp only [h₅, h₃, ↓reduceDIte]
    split_ifs with h
    · exact h.choose_spec.trans <| h₁ h.choose h.choose_spec.right_mem
    push Not at h
    exact x₃.rep_rel (x₃.partOf_mem h₃) (x₃.mem_partOf h₃)
  · simp_rw [h₅, dif_pos h₆.left_mem, dif_pos h₆.right_mem]
    split_ifs with h₁ h₂ h₂
    · exact h₂ _ _ <| (h₆.symm.trans h₁.choose_spec).symm.trans h₂.choose_spec
    · exact h₂ ⟨_, h₆.symm.trans h₁.choose_spec⟩ |>.elim
    · exact h₁ ⟨_, h₆.trans h₂.choose_spec⟩ |>.elim
    congr 1
    rwa [← rel_iff_partOf_eq_partOf_of_mem _ h₆.left_mem h₆.right_mem]
  obtain (h₃ | h₃) := em (x₁₂.1 ∈ x₂) |>.symm
  · simp [h₅, h₃, h₀ _ h₃]
  simp only [h₅, h₃, ↓reduceDIte]
  split_ifs with h
  · exact h₂ _ _ h.choose_spec |>.symm
  exact h ⟨x₁₂, rel_rfl_iff.mpr h₃⟩ |>.elim
```

## row 196351 `SimpContFract.determinant` (Mathlib.Algebra.ContinuedFractions.Determinant)

- check `elab_error`, raw `alpha`, tags `[]`, stmt `stmt`
- render: status `alpha` level `3` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]` err ``
- renamed: `[['i', 'x₃'], ['hi', 'h₁'], ['gp', 'x₄'], ['s_ith_eq', 'h₂']]`

err:
```
Invalid field `x₁`: The environment does not contain `GenContFract.x₁`, so it is not possible to project the field `x₁` from an expression
  ↑x₁
of type `GenContFract x₀`
```

source declaration:
```lean
/-- The determinant formula `Aₙ * Bₙ₊₁ - Bₙ * Aₙ₊₁ = (-1) ^ (n + 1)` for `SimpContFract`. -/
theorem determinant (not_terminatedAt_n : ¬(↑s : GenContFract K).TerminatedAt n) :
    (↑s : GenContFract K).nums n * (↑s : GenContFract K).dens (n + 1) -
      (↑s : GenContFract K).dens n * (↑s : GenContFract K).nums (n + 1) = (-1) ^ (n + 1) := calc
  _ = ∏ i ∈ Finset.range (n + 1), - ((↑s : GenContFract K).partNums.get? i).getD 0 :=
    (↑s : GenContFract K).determinant
  _ = ∏ i ∈ Finset.range (n + 1), -1 := Finset.prod_congr rfl fun i hi ↦ by
    rw [Finset.mem_range] at hi
    obtain ⟨gp, s_ith_eq⟩ : ∃ gp, (↑s : GenContFract K).s.get? i = some gp :=
      Option.ne_none_iff_exists'.1 <| mt (terminated_stable <| Nat.le_of_succ_le_succ hi) ‹_›
    rw [partNum_eq_s_a s_ith_eq, s.property i gp.a <| partNum_eq_s_a s_ith_eq, Option.getD_some]
  _ = (-1) ^ (n + 1) := by rw [Finset.prod_const, Finset.card_range]
```

stored statement render:
```lean
{x₀ : Type u_1} [Field.{u_1} x₀] {x₁ : SimpContFract.{u_1} x₀}
  {x₂ : ℕ} (h₀ : ¬GenContFract.TerminatedAt.{u_1} (↑x₁ : GenContFract.{u_1} x₀) x₂) :
  Eq.{u_1 + 1}
    (HSub.hSub.{u_1, u_1, u_1}
      (HMul.hMul.{u_1, u_1, u_1} (GenContFract.nums.{u_1} (↑x₁ : GenContFract.{u_1} x₀) x₂)
        (GenContFract.dens.{u_1} (↑x₁ : GenContFract.{u_1} x₀) (HAdd.hAdd.{0, 0, 0} x₂ (1 : ℕ))))
      (HMul.hMul.{u_1, u_1, u_1} (GenContFract.dens.{u_1} (↑x₁ : GenContFract.{u_1} x₀) x₂)
        (GenContFract.nums.{u_1} (↑x₁ : GenContFract.{u_1} x₀) (HAdd.hAdd.{0, 0, 0} x₂ (1 : ℕ)))))
    (HPow.hPow.{u_1, 0, u_1} (-1 : x₀) (HAdd.hAdd.{0, 0, 0} x₂ (1 : ℕ)))
```

stored canonical proof:
```lean
:= calc
  _ = ∏ x₃ ∈ Finset.range (x₂ + 1), - ((↑x₁ : GenContFract x₀).partNums.get? x₃).getD 0 :=
    (↑x₁ : GenContFract x₀).determinant
  _ = ∏ x₃ ∈ Finset.range (x₂ + 1), -1 := Finset.prod_congr rfl fun x₃ h₁ ↦ by
    rw [Finset.mem_range] at h₁
    obtain ⟨x₄, h₂⟩ : ∃ x₄, (↑x₁ : GenContFract x₀).x₁.get? x₃ = some x₄ :=
      Option.ne_none_iff_exists'.1 <| mt (terminated_stable <| Nat.le_of_succ_le_succ h₁) ‹_›
    rw [partNum_eq_s_a h₂, x₁.property x₃ x₄.a <| partNum_eq_s_a h₂, Option.getD_some]
  _ = (-1) ^ (x₂ + 1) := by rw [Finset.prod_const, Finset.card_range]
```

## row 208290 `Succ.rec` (Mathlib.Order.SuccPred.Archimedean)

- check `elab_error`, raw `alpha`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['ih', 'h₄']]`

err:
```
Type mismatch
  h₀
has type
  succ^[0] x₁ = x₅
but is expected to have type
  x₂ x₅ h₃
```

source declaration:
```lean
/-- Induction principle on a type with a `SuccOrder` for all elements above a given element `m`. -/
@[to_dual (attr := elab_as_elim) Pred.rec
/-- Induction principle on a type with a `PredOrder` for all elements below a given element `m`. -/]
theorem Succ.rec {m : α} {P : ∀ n, m ≤ n → Prop} (rfl : P m le_rfl)
    (succ : ∀ n (hmn : m ≤ n), P n hmn → P (succ n) (hmn.trans <| le_succ _)) ⦃n : α⦄
    (hmn : m ≤ n) : P n hmn := by
  obtain ⟨n, rfl⟩ := hmn.exists_succ_iterate
  induction n with
  | zero => exact rfl
  | succ n ih =>
    simp_rw [Function.iterate_succ_apply']
    exact succ _ (id_le_iterate_of_id_le le_succ n m) (ih _)
```

stored statement render:
```lean
{x₀ : Type u_1} [Preorder x₀] [SuccOrder x₀] [IsSuccArchimedean x₀] {x₁ : x₀}
  {x₂ : (x₃ : x₀) → x₁ ≤ x₃ → Prop} (h₀ : x₂ x₁ le_rfl)
  (h₁ :
    ∀ (x₄ : x₀) (h₂ : x₁ ≤ x₄), x₂ x₄ h₂ → x₂ (Order.succ x₄) (LE.le.trans h₂ (Order.le_succ x₄)))
  ⦃x₅ : x₀⦄ (h₃ : x₁ ≤ x₅) : x₂ x₅ h₃
```

stored canonical proof:
```lean
:= by
  obtain ⟨x₅, h₀⟩ := h₃.exists_succ_iterate
  induction x₅ with
  | zero => exact h₀
  | succ x₅ h₄ =>
    simp_rw [Function.iterate_succ_apply']
    exact h₁ _ (id_le_iterate_of_id_le le_succ x₅ x₁) (h₄ _)
```

## row 228593 `continuousOn_cfcₙ_nnreal_setProd_nhdsSet` (Mathlib.Analysis.CStarAlgebra.ContinuousFunctionalCalculus.Continuity)

- check `elab_error`, raw `alpha_norm`, tags `[]`, stmt `stmt`
- render: status `alpha_norm` level `0` tries `[[0, 'alpha_norm']]` err ``
- renamed: `[['f', 'x₈'], ['a', 'x₉'], ['hf', 'h₀'], ['ha', 'h₁'], ['has', 'h₂'], ['hs', 'h₃'], ['k', 'x₁₀'], ['hka', 'h₄'], ['hk', 'h₅'], ['hks', 'h₆'], ['x', 'x₁₁'], ['t', 'x₁₂'], ["ha'", 'h₇']]`

err:
```
Unknown identifier `fa`
```

source declaration:
```lean
open UniformOnFun in
theorem continuousOn_cfcₙ_nnreal_setProd_nhdsSet [CompleteSpace A] {s : Set ℝ≥0} :
    ContinuousOn (fun fa : (ℝ≥0 →ᵤ[{t | IsCompact t ∧ t ⊆ s}] ℝ≥0) × A ↦ cfcₙ (toFun {s} fa.1) fa.2)
      ({f | ContinuousOn (toFun {t | IsCompact t ∧ t ⊆ s} f) s ∧ f 0 = 0} ×ˢ
        {a | 0 ≤ a ∧ s ∈ 𝓝ˢ (quasispectrum ℝ≥0 a)}) := by
  refine continuousOn_of_locally_continuousOn fun (f, a) ⟨hf, ha, has⟩ ↦ ?_
  have hs := NonUnitalContinuousFunctionalCalculus.isCompact_quasispectrum (R := ℝ≥0) a
  obtain ⟨k, ⟨hka, hk⟩, hks⟩ := hs.nhdsSet_basis_isCompact.mem_iff.mp has
  have := (upperHemicontinuous_quasispectrum_nnreal A).isOpen k
  refine ⟨Set.univ ×ˢ {x | k ∈ 𝓝ˢ (quasispectrum ℝ≥0 x)}, isOpen_univ.prod this, by simpa, ?_⟩
  conv in cfcₙ _ =>
    equals cfcₙ (toFun {k} (ofFun {k} (toFun {t | IsCompact t ∧ t ⊆ s} fa.1))) => rfl
  refine continuousOn_cfcₙ_nnreal_setProd hk |>.comp'
    (uniformContinuous_ofFun_toFun_of_mem _ {t | IsCompact t ∧ t ⊆ s} _ ⟨hk, hks⟩ |>.prodMap
      uniformContinuous_id).continuous.continuousOn ?_
  intro (f, a) ⟨⟨hf, ha⟩, ⟨_, ha'⟩⟩
  exact ⟨⟨hf.1.mono hks, hf.2⟩, ha.1, subset_of_mem_nhdsSet ha'⟩
```

stored statement render:
```lean
{x₀ : Type u_2} [NonUnitalNormedRing x₀]
  [StarRing x₀] [NormedSpace ℝ x₀] [IsScalarTower ℝ x₀ x₀] [SMulCommClass ℝ x₀ x₀]
  [ContinuousStar x₀] [NonUnitalIsometricContinuousFunctionalCalculus ℝ x₀ IsSelfAdjoint]
  [PartialOrder x₀] [StarOrderedRing x₀] [NonnegSpectrumClass ℝ x₀] [T2Space x₀]
  [IsSemitopologicalRing x₀] [CompleteSpace x₀] {x₁ : Set ℝ≥0} :
  ContinuousOn
    (fun (x₂ : (ℝ≥0 →ᵤ[{x₃ : Set ℝ≥0 | IsCompact x₃ ∧ x₃ ⊆ x₁}] ℝ≥0) × x₀) ↦
      cfcₙ ((UniformOnFun.toFun {x₁}) (Prod.fst x₂)) (Prod.snd x₂))
    ({x₄ : ℝ≥0 →ᵤ[{x₅ : Set ℝ≥0 | IsCompact x₅ ∧ x₅ ⊆ x₁}] ℝ≥0 |
        ContinuousOn ((UniformOnFun.toFun {x₆ : Set ℝ≥0 | IsCompact x₆ ∧ x₆ ⊆ x₁}) x₄) x₁ ∧
          x₄ 0 = 0} ×ˢ
      {x₇ : x₀ | 0 ≤ x₇ ∧ x₁ ∈ 𝓝ˢ (quasispectrum ℝ≥0 x₇)})
```

stored canonical proof:
```lean
:= by
  refine continuousOn_of_locally_continuousOn fun (x₈, x₉) ⟨h₀, h₁, h₂⟩ ↦ ?_
  have h₃ := NonUnitalContinuousFunctionalCalculus.isCompact_quasispectrum (R := ℝ≥0) x₉
  obtain ⟨x₁₀, ⟨h₄, h₅⟩, h₆⟩ := h₃.nhdsSet_basis_isCompact.mem_iff.mp h₂
  have := (upperHemicontinuous_quasispectrum_nnreal x₀).isOpen x₁₀
  refine ⟨Set.univ ×ˢ {x₁₁ | x₁₀ ∈ 𝓝ˢ (quasispectrum ℝ≥0 x₁₁)}, isOpen_univ.prod this, by simpa, ?_⟩
  conv in cfcₙ _ =>
    equals cfcₙ (toFun {x₁₀} (ofFun {x₁₀} (toFun {x₁₂ | IsCompact x₁₂ ∧ x₁₂ ⊆ x₁} fa.1))) => rfl
  refine continuousOn_cfcₙ_nnreal_setProd h₅ |>.comp'
    (uniformContinuous_ofFun_toFun_of_mem _ {x₁₂ | IsCompact x₁₂ ∧ x₁₂ ⊆ x₁} _ ⟨h₅, h₆⟩ |>.prodMap
      uniformContinuous_id).continuous.continuousOn ?_
  intro (x₈, x₉) ⟨⟨h₀, h₁⟩, ⟨_, h₇⟩⟩
  exact ⟨⟨h₀.1.mono h₆, h₀.2⟩, h₁.1, subset_of_mem_nhdsSet h₇⟩
```

## row 228595 `continuousOn_cfcₙ_setProd_nhdsSet` (Mathlib.Analysis.CStarAlgebra.ContinuousFunctionalCalculus.Continuity)

- check `elab_error`, raw `alpha_norm`, tags `[]`, stmt `stmt`
- render: status `alpha_norm` level `0` tries `[[0, 'alpha_norm']]` err ``
- renamed: `[['f', 'x₁₀'], ['a', 'x₁₁'], ['hf', 'h₀'], ['ha', 'h₁'], ['has', 'h₂'], ['hs', 'h₃'], ['k', 'x₁₂'], ['hka', 'h₄'], ['hk', 'h₅'], ['hks', 'h₆'], ['x', 'x₁₃'], ['t', 'x₁₄'], ["ha'", 'h₇']]`

err:
```
Unknown identifier `fa`
```

source declaration:
```lean
open UniformOnFun in
theorem continuousOn_cfcₙ_setProd_nhdsSet [CompleteSpace A] {s : Set 𝕜} :
    ContinuousOn (fun fa : (𝕜 →ᵤ[{t | IsCompact t ∧ t ⊆ s}] 𝕜) × A ↦ cfcₙ (toFun {s} fa.1) fa.2)
      ({f | ContinuousOn (toFun {t | IsCompact t ∧ t ⊆ s} f) s ∧ f 0 = 0} ×ˢ
        {a | p a ∧ s ∈ 𝓝ˢ (quasispectrum 𝕜 a)}) := by
  refine continuousOn_of_locally_continuousOn fun (f, a) ⟨hf, ha, has⟩ ↦ ?_
  have hs := NonUnitalContinuousFunctionalCalculus.isCompact_quasispectrum (R := 𝕜) a
  obtain ⟨k, ⟨hka, hk⟩, hks⟩ := hs.nhdsSet_basis_isCompact.mem_iff.mp has
  have := (upperHemicontinuous_quasispectrum 𝕜 A).isOpen k
  refine ⟨Set.univ ×ˢ {x | k ∈ 𝓝ˢ (quasispectrum 𝕜 x)}, isOpen_univ.prod this, by simpa, ?_⟩
  conv in cfcₙ _ =>
    equals cfcₙ (toFun {k} (ofFun {k} (toFun {t | IsCompact t ∧ t ⊆ s} fa.1))) => rfl
  refine continuousOn_cfcₙ_setProd hk |>.comp'
    (uniformContinuous_ofFun_toFun_of_mem _ {t | IsCompact t ∧ t ⊆ s} _ ⟨hk, hks⟩ |>.prodMap
      uniformContinuous_id).continuous.continuousOn ?_
  intro (f, a) ⟨⟨hf, ha⟩, ⟨_, ha'⟩⟩
  exact ⟨⟨hf.1.mono hks, hf.2⟩, ha.1, subset_of_mem_nhdsSet ha'⟩
```

stored statement render:
```lean
{x₀ : Type u_2} {x₁ : Type u_3} {x₂ : x₁ → Prop}
  [RCLike x₀] [NonUnitalNormedRing x₁] [StarRing x₁] [NormedSpace x₀ x₁] [IsScalarTower x₀ x₁ x₁]
  [SMulCommClass x₀ x₁ x₁] [ContinuousStar x₁]
  [NonUnitalIsometricContinuousFunctionalCalculus x₀ x₁ x₂] [CompleteSpace x₁] {x₃ : Set x₀} :
  ContinuousOn
    (fun (x₄ : (x₀ →ᵤ[{x₅ : Set x₀ | IsCompact x₅ ∧ x₅ ⊆ x₃}] x₀) × x₁) ↦
      cfcₙ ((UniformOnFun.toFun {x₃}) (Prod.fst x₄)) (Prod.snd x₄))
    ({x₆ : x₀ →ᵤ[{x₇ : Set x₀ | IsCompact x₇ ∧ x₇ ⊆ x₃}] x₀ |
        ContinuousOn ((UniformOnFun.toFun {x₈ : Set x₀ | IsCompact x₈ ∧ x₈ ⊆ x₃}) x₆) x₃ ∧
          x₆ 0 = 0} ×ˢ
      {x₉ : x₁ | x₂ x₉ ∧ x₃ ∈ 𝓝ˢ (quasispectrum x₀ x₉)})
```

stored canonical proof:
```lean
:= by
  refine continuousOn_of_locally_continuousOn fun (x₁₀, x₁₁) ⟨h₀, h₁, h₂⟩ ↦ ?_
  have h₃ := NonUnitalContinuousFunctionalCalculus.isCompact_quasispectrum (R := x₀) x₁₁
  obtain ⟨x₁₂, ⟨h₄, h₅⟩, h₆⟩ := h₃.nhdsSet_basis_isCompact.mem_iff.mp h₂
  have := (upperHemicontinuous_quasispectrum x₀ x₁).isOpen x₁₂
  refine ⟨Set.univ ×ˢ {x₁₃ | x₁₂ ∈ 𝓝ˢ (quasispectrum x₀ x₁₃)}, isOpen_univ.prod this, by simpa, ?_⟩
  conv in cfcₙ _ =>
    equals cfcₙ (toFun {x₁₂} (ofFun {x₁₂} (toFun {x₁₄ | IsCompact x₁₄ ∧ x₁₄ ⊆ x₃} fa.1))) => rfl
  refine continuousOn_cfcₙ_setProd h₅ |>.comp'
    (uniformContinuous_ofFun_toFun_of_mem _ {x₁₄ | IsCompact x₁₄ ∧ x₁₄ ⊆ x₃} _ ⟨h₅, h₆⟩ |>.prodMap
      uniformContinuous_id).continuous.continuousOn ?_
  intro (x₁₀, x₁₁) ⟨⟨h₀, h₁⟩, ⟨_, h₇⟩⟩
  exact ⟨⟨h₀.1.mono h₆, h₀.2⟩, h₁.1, subset_of_mem_nhdsSet h₇⟩
```

