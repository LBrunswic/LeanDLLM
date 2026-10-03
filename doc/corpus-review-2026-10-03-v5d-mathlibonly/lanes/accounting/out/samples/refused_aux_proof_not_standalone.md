# refused, class `aux_proof_not_standalone`: 20 of 107 (seed 20261003)

## row 12508 `AlgebraicGeometry.Scheme.Hom.appIso_homOfLE_inv` (Mathlib.AlgebraicGeometry.Restrict)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[]`

err:
```
AlgebraicGeometry.Scheme.Hom.appIso_homOfLE_inv._proof_2: (kernel) unknown constant '_private.Mathlib.AlgebraicGeometry.Restrict.0.AlgebraicGeometry.Scheme.Hom.appIso_homOfLE_inv._simp_1'
```

source declaration:
```lean
set_option backward.isDefEq.respectTransparency false in
lemma Scheme.Hom.appIso_homOfLE_inv {X : Scheme.{u}} {U V : X.Opens} (h : U ≤ V)
    (W : (U : Scheme.{u}).Opens) :
    ((X.homOfLE h).appIso W).inv =
      X.presheaf.map (.op <| homOfLE <| by
        suffices V.ι ''ᵁ _ ≤ U.ι ''ᵁ W by simpa
        simp [← Scheme.Hom.comp_image]) := by
  rw [eq_comm, ← Iso.hom_comp_eq_id]
  dsimp
  simp only [appIso_hom, homOfLE_app, homOfLE_leOfHom, eqToHom_op, Opens.toScheme_presheaf_map,
    eqToHom_unop, ← X.presheaf.map_comp, Category.assoc, ← X.presheaf.map_id]
  rfl
```

stored statement render:
```lean
{x₀ : AlgebraicGeometry.Scheme}
  {x₁ x₂ : AlgebraicGeometry.Scheme.Opens x₀} (h₀ : x₁ ≤ x₂)
  (x₃ : AlgebraicGeometry.Scheme.Opens ↑x₁) :
  CategoryTheory.Iso.inv
      (AlgebraicGeometry.Scheme.Hom.appIso (AlgebraicGeometry.Scheme.homOfLE x₀ h₀) x₃) =
    CategoryTheory.Functor.map
      (AlgebraicGeometry.PresheafedSpace.presheaf
        (AlgebraicGeometry.SheafedSpace.toPresheafedSpace
          (AlgebraicGeometry.LocallyRingedSpace.toSheafedSpace
            (AlgebraicGeometry.Scheme.toLocallyRingedSpace x₀))))
      (Quiver.Hom.op
        (CategoryTheory.homOfLE (AlgebraicGeometry.Scheme.Hom.appIso_homOfLE_inv._proof_2 h₀ x₃)))
```

stored canonical proof:
```lean
:= by
  rw [eq_comm, ← Iso.hom_comp_eq_id]
  dsimp
  simp only [appIso_hom, homOfLE_app, homOfLE_leOfHom, eqToHom_op, Opens.toScheme_presheaf_map,
    eqToHom_unop, ← x₀.presheaf.map_comp, Category.assoc, ← x₀.presheaf.map_id]
  rfl
```

## row 15345 `AlgebraicTopology.DoldKan.HigherFacesVanish.comp_σ` (Mathlib.AlgebraicTopology.DoldKan.Degeneracies)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[['j', 'x₇'], ['hj', 'h₂'], ["hj'", 'h₃']]`

err:
```
AlgebraicTopology.DoldKan.HigherFacesVanish.comp_σ._proof_4: (kernel) unknown constant '_private.Mathlib.AlgebraicTopology.DoldKan.Degeneracies.0.AlgebraicTopology.DoldKan.HigherFacesVanish.comp_σ._simp_1'
```

source declaration:
```lean
theorem HigherFacesVanish.comp_σ {Y : C} {X : SimplicialObject C} {n b q : ℕ} {φ : Y ⟶ X _⦋n + 1⦌}
    (v : HigherFacesVanish q φ) (hnbq : n + 1 = b + q) :
    HigherFacesVanish q
      (φ ≫
        X.σ ⟨b, by
          simp only [hnbq, Nat.lt_add_one_iff, le_add_iff_nonneg_right, zero_le]⟩) :=
  fun j hj => by
  rw [assoc, SimplicialObject.δ_comp_σ_of_gt', Fin.pred_succ, v.comp_δ_eq_zero_assoc _ _ hj,
    zero_comp]
  · intro hj'
    simp only [hnbq, add_comm b, add_assoc, hj', Fin.val_zero, zero_add, add_le_iff_nonpos_right,
      nonpos_iff_eq_zero, add_eq_zero, false_and, reduceCtorEq] at hj
  · dsimp
    rw [Fin.lt_def, Fin.val_succ]
    linarith
```

stored statement render:
```lean
{x₀ : Type u_1}
  [CategoryTheory.Category x₀] [CategoryTheory.Preadditive x₀] {x₁ : x₀}
  {x₂ : CategoryTheory.SimplicialObject x₀} {x₃ x₄ x₅ : ℕ} {x₆ : x₁ ⟶ x₂ _⦋x₃ + 1⦌}
  (h₀ : AlgebraicTopology.DoldKan.HigherFacesVanish x₅ x₆) (h₁ : x₃ + 1 = x₄ + x₅) :
  AlgebraicTopology.DoldKan.HigherFacesVanish x₅
    (x₆ ≫
      CategoryTheory.SimplicialObject.σ x₂
        ⟨x₄, AlgebraicTopology.DoldKan.HigherFacesVanish.comp_σ._proof_4 h₁⟩)
```

stored canonical proof:
```lean
:=
  fun x₇ h₂ => by
  rw [assoc, SimplicialObject.δ_comp_σ_of_gt', Fin.pred_succ, h₀.comp_δ_eq_zero_assoc _ _ h₂,
    zero_comp]
  · intro h₃
    simp only [h₁, add_comm x₄, add_assoc, h₃, Fin.val_zero, zero_add, add_le_iff_nonpos_right,
      nonpos_iff_eq_zero, add_eq_zero, false_and, reduceCtorEq] at h₂
  · dsimp
    rw [Fin.lt_def, Fin.val_succ]
    linarith
```

## row 22664 `CategoryTheory.Abelian.SpectralObject.SpectralSequence.pageD_eq` (Mathlib.Algebra.Homology.SpectralObject.SpectralSequence)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `1` tries `[[0, 'mismatch'], [1, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.Abelian.SpectralObject.SpectralSequence.pageD_eq._proof_9: (kernel) unknown constant 'CategoryTheory.Abelian.SpectralObject.SpectralSequence.pageD_eq._auto_3'
```

source declaration:
```lean
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
lemma pageD_eq (r : ℤ) (hr : r₀ ≤ r) (pq pq' : κ) (hpq : (c r).Rel pq pq')
    {i₀ i₁ i₂ i₃ i₄ i₅ : ι} (f₁ : i₀ ⟶ i₁) (f₂ : i₁ ⟶ i₂) (f₃ : i₂ ⟶ i₃)
    (f₄ : i₃ ⟶ i₄) (f₅ : i₄ ⟶ i₅)
    (h₀ : i₀ = data.i₀ r pq') (h₁ : i₁ = data.i₁ pq') (h₂ : i₂ = data.i₀ r pq)
    (h₃ : i₃ = data.i₁ pq) (h₄ : i₄ = data.i₂ pq) (h₅ : i₅ = data.i₃ r pq)
    (n₀ n₁ n₂ n₃ : ℤ) (hn₁' : n₁ = data.deg pq)
    (hn₁ : n₀ + 1 = n₁ := by lia) (hn₂ : n₁ + 1 = n₂ := by lia) (hn₃ : n₂ + 1 = n₃ := by lia) :
    pageD X data r pq pq' =
      (pageXIso _ _ _ _ _ _ _ _ _ h₂ h₃ h₄ h₅ _ _ _ hn₁' _ _).hom ≫
        X.d f₁ f₂ f₃ f₄ f₅ n₀ n₁ n₂ n₃ hn₁ hn₂ hn₃ ≫
        (pageXIso _ _ _ _ _ _ _ _ _ h₀ h₁ (by rw [h₂, data.hc₀₂ r pq pq' hpq])
          (by rw [h₃, data.hc₁₃ r pq pq' hpq]) _ _ _
          (by simpa only [← hn₂, hn₁'] using data.hc r pq pq' hpq) _ _).inv := by
  subst hn₁' h₀ h₁ h₂ h₃ h₄ h₅
  obtain rfl : n₀ = data.deg pq - 1 := by lia
  obtain rfl : n₂ = data.deg pq + 1 := by lia
  obtain rfl : n₃ = data.deg pq + 2 := by lia
  dsimp [pageD, pageXIso]
  rw [dif_pos hpq, Category.id_comp]
  rfl
```

stored statement render:
```lean
{x₀ : Type u_1}
  {x₁ : Type u_2} {x₂ : Type u_3} [CategoryTheory.Category.{v_1, u_1} x₀]
  [CategoryTheory.Abelian.{v_1, u_1} x₀] [Preorder x₁]
  (x₃ : CategoryTheory.Abelian.SpectralObject.{u_1, u_2, v_1, u_2} x₀ x₁) {x₄ : ℤ → ComplexShape x₂}
  {x₅ : ℤ} (x₆ : CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore x₁ x₄ x₅) (x₇ : ℤ)
  (h₀ : x₅ ≤ x₇) (x₈ x₉ : x₂) (h₁ : ComplexShape.Rel (x₄ x₇) x₈ x₉) {x₁₀ x₁₁ x₁₂ x₁₃ x₁₄ x₁₅ : x₁}
  (x₁₆ : x₁₀ ⟶ x₁₁) (x₁₇ : x₁₁ ⟶ x₁₂) (x₁₈ : x₁₂ ⟶ x₁₃) (x₁₉ : x₁₃ ⟶ x₁₄) (x₂₀ : x₁₄ ⟶ x₁₅)
  (h₂ :
    x₁₀ =
      CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₀ x₆ x₇ x₉
        (CategoryTheory.Abelian.SpectralObject.SpectralSequence.pageX._proof_2 x₇ h₀))
  (h₃ : x₁₁ = CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₁ x₆ x₉)
  (h₄ :
    x₁₂ =
      CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₀ x₆ x₇ x₈
        (CategoryTheory.Abelian.SpectralObject.SpectralSequence.pageX._proof_2 x₇ h₀))
  (h₅ : x₁₃ = CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₁ x₆ x₈)
  (h₆ : x₁₄ = CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₂ x₆ x₈)
  (h₇ :
    x₁₅ =
      Categor
```

stored canonical proof:
```lean
:= by
  subst h₈ h₂ h₃ h₄ h₅ h₆ h₇
  obtain rfl : x₂₁ = x₆.deg x₈ - 1 := by lia
  obtain rfl : x₂₃ = x₆.deg x₈ + 1 := by lia
  obtain rfl : x₂₄ = x₆.deg x₈ + 2 := by lia
  dsimp [pageD, pageXIso]
  rw [dif_pos h₁, Category.id_comp]
  rfl
```

## row 23041 `CategoryTheory.Abelian.SpectralObject.spectralSequenceFirstPageXIso_inv` (Mathlib.Algebra.Homology.SpectralObject.FirstPage)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `1` tries `[[0, 'mismatch'], [1, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.Abelian.SpectralObject.spectralSequenceFirstPageXIso_inv._proof_6: (kernel) unknown constant 'CategoryTheory.Abelian.SpectralObject.spectralSequenceFirstPageXIso_inv._auto_1'
```

source declaration:
```lean
@[reassoc]
lemma spectralSequenceFirstPageXIso_inv (pq : κ)
    (i₁ i₂ : ι) (hi₁ : i₁ = data.i₁ pq) (hi₂ : i₂ = data.i₂ pq)
    (n₀ n₁ n₂ : ℤ) (hn₁' : n₁ = data.deg pq)
    (hn₁ : n₀ + 1 = n₁ := by lia) (hn₂ : n₁ + 1 = n₂ := by lia) :
    (X.spectralSequenceFirstPageXIso data pq i₁ i₂ hi₁ hi₂ n₁ hn₁').inv =
      (X.EIsoH _ n₀ n₁ n₂ hn₁ hn₂).inv ≫
      (X.spectralSequencePageXIso data r₀ (by rfl) _ _ _ _ _
        (by rw [hi₁, ← data.hi₀₁]) hi₁ hi₂ (by rw [hi₂, data.hi₂₃]) _ _ _ hn₁').inv := by
  obtain rfl : n₀ = n₁ - 1 := by lia
  obtain rfl := hn₂
  rfl
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3} [CategoryTheory.Category.{u_4, u_1} x₀]
  [CategoryTheory.Abelian.{u_4, u_1} x₀] [Preorder x₁]
  (x₃ : CategoryTheory.Abelian.SpectralObject.{u_1, u_2, u_4, u_2} x₀ x₁) {x₄ : ℤ → ComplexShape x₂}
  {x₅ : ℤ} (x₆ : CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore x₁ x₄ x₅)
  [CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.HasFirstPageComputation x₆]
  [CategoryTheory.Abelian.SpectralObject.HasSpectralSequence x₃ x₆] (x₇ : x₂) (x₈ x₉ : x₁)
  (h₀ : x₈ = CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₁ x₆ x₇)
  (h₁ : x₉ = CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₂ x₆ x₇)
  (x₁₀ x₁₁ x₁₂ : ℤ)
  (h₂ : x₁₁ = CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.deg x₆ x₇)
  (h₃ : x₁₀ + 1 = x₁₁ := by lia) (h₄ : x₁₁ + 1 = x₁₂ := by lia) :
  Eq (α :=
    CategoryTheory.Functor.obj (CategoryTheory.Abelian.SpectralObject.H x₃ x₁₁)
        (CategoryTheory.ComposableArrows.mk₁
          (CategoryTheory.homOfLE
            (CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.le₁₂' x₆ x₇ h₀ h₁))) ⟶
      HomologicalComplex.X
        (CategoryTheory.SpectralSequenc
```

stored canonical proof:
```lean
:= by
  obtain rfl : x₁₀ = x₁₁ - 1 := by lia
  obtain rfl := h₄
  rfl
```

## row 26385 `CategoryTheory.ComposableArrows.IsComplex.cokerToKer_fac` (Mathlib.Algebra.Homology.ExactSequenceFour)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `1` tries `[[0, 'elab_error'], [1, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.ComposableArrows.IsComplex.cokerToKer_fac._proof_4: (kernel) unknown constant 'CategoryTheory.ComposableArrows.IsComplex.cokerToKer_fac._auto_1'
```

source declaration:
```lean
@[reassoc (attr := simp)]
lemma cokerToKer_fac (hk : k ≤ n := by lia)
    [HasCokernel (S.map' k (k + 1))] [HasKernel (S.map' (k + 2) (k + 3))] :
    cokernel.π _ ≫ hS.cokerToKer k hk ≫ kernel.ι _ = S.map' (k + 1) (k + 2) :=
  hS.cokerToKer'_fac k hk _ _ (cokernelIsCokernel _) (kernelIsKernel _)
```

stored statement render:
```lean
{x₀ : Type u_1}
  [CategoryTheory.Category.{u_2, u_1} x₀] [CategoryTheory.Limits.HasZeroMorphisms.{u_2, u_1} x₀]
  {x₁ : ℕ} {x₂ : CategoryTheory.ComposableArrows.{u_2, u_1} x₀ (x₁ + 3)}
  (h₀ : CategoryTheory.ComposableArrows.IsComplex x₂) (x₃ : ℕ) (h₁ : x₃ ≤ x₁ := by lia)
  [CategoryTheory.Limits.HasCokernel (X :=
      CategoryTheory.Functor.obj x₂
        ⟨x₃,
          CategoryTheory.ComposableArrows.map'._proof_6 x₃ (x₃ + 1)
            (CategoryTheory.ComposableArrows.IsComplex.cokerToKer'._proof_2 (n := x₁) x₃)
            (CategoryTheory.ComposableArrows.IsComplex.cokerToKer._proof_4 x₃ h₁)⟩)
      (Y :=
      CategoryTheory.Functor.obj x₂
        ⟨x₃ + 1,
          CategoryTheory.ComposableArrows.map'._proof_8 (x₃ + 1)
            (CategoryTheory.ComposableArrows.IsComplex.cokerToKer._proof_4 x₃ h₁)⟩)
      (CategoryTheory.ComposableArrows.map' x₂ x₃ (x₃ + 1)
          (CategoryTheory.ComposableArrows.IsComplex.cokerToKer'._proof_2 (n := x₁) x₃)
          (CategoryTheory.ComposableArrows.IsComplex.cokerToKer_fac._proof_4 x₃ h₁) :
        CategoryTheory.Functor.obj x₂
            (⟨x₃,
                CategoryTheory.ComposableArrows.map'._proof_6 x₃ (x₃ + 1)
               
```

stored canonical proof:
```lean
:=
  h₀.cokerToKer'_fac x₃ h₁ _ _ (cokernelIsCokernel _) (kernelIsKernel _)
```

## row 26392 `CategoryTheory.ComposableArrows.IsComplex.zero'` (Mathlib.Algebra.Homology.ExactSequence)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `1` tries `[[0, 'elab_error'], [1, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.ComposableArrows.IsComplex.zero'._proof_8: (kernel) unknown constant 'CategoryTheory.ComposableArrows.IsComplex.zero'._auto_1'
```

source declaration:
```lean
@[reassoc]
lemma IsComplex.zero' (hS : S.IsComplex) (i j k : ℕ) (hij : i + 1 = j := by omega)
    (hjk : j + 1 = k := by omega) (hk : k ≤ n := by omega) :
    S.map' i j ≫ S.map' j k = 0 := by
  subst hij hjk
  exact hS.zero i hk
```

stored statement render:
```lean
{x₀ : Type u_1}
  [CategoryTheory.Category.{v_1, u_1} x₀] [CategoryTheory.Limits.HasZeroMorphisms.{v_1, u_1} x₀]
  {x₁ : ℕ} {x₂ : CategoryTheory.ComposableArrows.{v_1, u_1} x₀ x₁}
  (h₀ : CategoryTheory.ComposableArrows.IsComplex x₂) (x₃ x₄ x₅ : ℕ) (h₁ : x₃ + 1 = x₄ := by omega)
  (h₂ : x₄ + 1 = x₅ := by omega) (h₃ : x₅ ≤ x₁ := by omega) :
  CategoryTheory.CategoryStruct.comp (Y :=
      CategoryTheory.Functor.obj x₂
        ⟨x₄,
          CategoryTheory.ComposableArrows.map'._proof_8 x₄
            (CategoryTheory.ComposableArrows.IsComplex.zero'._proof_10 x₃ x₄ x₅ h₂ h₃)⟩)
      (CategoryTheory.ComposableArrows.map' x₂ x₃ x₄
          (CategoryTheory.ComposableArrows.IsComplex.zero'._proof_8 (n := x₁) x₃ x₄ x₅ h₁)
          (CategoryTheory.ComposableArrows.IsComplex.zero'._proof_10 x₃ x₄ x₅ h₂ h₃) :
        CategoryTheory.Functor.obj x₂
            (⟨x₃,
                CategoryTheory.ComposableArrows.map'._proof_6 x₃ x₄
                  (CategoryTheory.ComposableArrows.IsComplex.zero'._proof_8 (n := x₁) x₃ x₄ x₅ h₁)
                  (CategoryTheory.ComposableArrows.IsComplex.zero'._proof_10 x₃ x₄ x₅ h₂ h₃)⟩ :
              Fin (x₁ + 1)) ⟶
          CategoryTheory.Functor.obj x
```

stored canonical proof:
```lean
:= by
  subst h₁ h₂
  exact h₀.zero x₃ h₃
```

## row 34902 `CategoryTheory.Limits.CategoricalPullback.mkNatIso_eq` (Mathlib.CategoryTheory.Limits.Shapes.Pullback.Categorical.Basic)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `1` tries `[[0, 'mismatch'], [1, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.Limits.CategoricalPullback.mkNatIso_eq._proof_3: (kernel) unknown constant 'CategoryTheory.Limits.CategoricalPullback.mkNatIso_eq._auto_1'
```

source declaration:
```lean
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
/-- Comparing mkNatIso with the corresponding construction one can deduce from
`functorEquiv`. -/
lemma mkNatIso_eq
    (coh :
      whiskerRight e₁.hom F ≫ (associator _ _ _).hom ≫
        whiskerLeft K (CatCommSq.iso (π₁ F G) (π₂ F G) F G).hom ≫
        (associator _ _ _).inv =
      (associator _ _ _).hom ≫
        whiskerLeft J (CatCommSq.iso (π₁ F G) (π₂ F G) F G).hom ≫
        (associator _ _ _).inv ≫
        whiskerRight e₂.hom G := by cat_disch) :
    mkNatIso e₁ e₂ coh =
    (functorEquiv F G X).fullyFaithfulFunctor.preimageIso
      (CatCommSqOver.mkIso e₁ e₂
        (by simpa [functorEquiv, toCatCommSqOver] using coh)) := by
  rw [← toCatCommSqOver_mapIso_mkNatIso_eq_mkIso e₁ e₂ coh]
  dsimp [Equivalence.fullyFaithfulFunctor]
  ext <;> simp
```

stored statement render:
```lean
{x₀ : Type u₁} {x₁ : Type u₂} {x₂ : Type u₃} [CategoryTheory.Category.{v₁, u₁} x₀]
  [CategoryTheory.Category.{v₂, u₂} x₁] [CategoryTheory.Category.{v₃, u₃} x₂]
  {x₃ : CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ x₁}
  {x₄ : CategoryTheory.Functor.{v₃, v₂, u₃, u₂} x₂ x₁} {x₅ : Type u₄}
  [CategoryTheory.Category.{v₄, u₄} x₅]
  {x₆ x₇ : CategoryTheory.Functor x₅ (CategoryTheory.Limits.CategoricalPullback x₃ x₄)}
  (x₈ :
    CategoryTheory.Functor.comp x₆ (CategoryTheory.Limits.CategoricalPullback.π₁ x₃ x₄) ≅
      CategoryTheory.Functor.comp x₇ (CategoryTheory.Limits.CategoricalPullback.π₁ x₃ x₄))
  (x₉ :
    CategoryTheory.Functor.comp x₆ (CategoryTheory.Limits.CategoricalPullback.π₂ x₃ x₄) ≅
      CategoryTheory.Functor.comp x₇ (CategoryTheory.Limits.CategoricalPullback.π₂ x₃ x₄))
  (h₀ :
    CategoryTheory.CategoryStruct.comp
        (CategoryTheory.Functor.whiskerRight (CategoryTheory.Iso.hom x₈) x₃)
        (CategoryTheory.CategoryStruct.comp
          (CategoryTheory.Iso.hom
            (CategoryTheory.Functor.associator x₇
              (CategoryTheory.Limits.CategoricalPullback.π₁ x₃ x₄) x₃))
          (CategoryTheory.CategoryStruct.comp
            (CategoryTheory.Functor.wh
```

stored canonical proof:
```lean
:= by
  rw [← toCatCommSqOver_mapIso_mkNatIso_eq_mkIso x₈ x₉ h₀]
  dsimp [Equivalence.fullyFaithfulFunctor]
  ext <;> simp
```

## row 34909 `CategoryTheory.Limits.CategoricalPullback.toCatCommSqOver_mapIso_mkNatIso_eq_mkIso` (Mathlib.CategoryTheory.Limits.Shapes.Pullback.Categorical.Basic)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `1` tries `[[0, 'mismatch'], [1, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.Limits.CategoricalPullback.toCatCommSqOver_mapIso_mkNatIso_eq_mkIso._proof_5: (kernel) unknown constant 'CategoryTheory.Limits.CategoricalPullback.toCatCommSqOver_mapIso_mkNatIso_eq_mkIso._auto_1'
```

source declaration:
```lean
set_option backward.isDefEq.respectTransparency.types false in
@[simp]
lemma toCatCommSqOver_mapIso_mkNatIso_eq_mkIso
    (coh :
      whiskerRight e₁.hom F ≫ (associator _ _ _).hom ≫
        whiskerLeft K (CatCommSq.iso (π₁ F G) (π₂ F G) F G).hom ≫
        (associator _ _ _).inv =
      (associator _ _ _).hom ≫
        whiskerLeft J (CatCommSq.iso (π₁ F G) (π₂ F G) F G).hom ≫
        (associator _ _ _).inv ≫
        whiskerRight e₂.hom G := by cat_disch) :
    (toCatCommSqOver F G X).mapIso (mkNatIso e₁ e₂ coh) =
    CatCommSqOver.mkIso e₁ e₂
      (by simpa [functorEquiv, toCatCommSqOver] using coh) := by
  ext <;> simp
```

stored statement render:
```lean
{x₀ : Type u₁} {x₁ : Type u₂} {x₂ : Type u₃} [CategoryTheory.Category.{v₁, u₁} x₀]
  [CategoryTheory.Category.{v₂, u₂} x₁] [CategoryTheory.Category.{v₃, u₃} x₂]
  {x₃ : CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ x₁}
  {x₄ : CategoryTheory.Functor.{v₃, v₂, u₃, u₂} x₂ x₁} {x₅ : Type u₄}
  [CategoryTheory.Category.{v₄, u₄} x₅]
  {x₆ x₇ : CategoryTheory.Functor x₅ (CategoryTheory.Limits.CategoricalPullback x₃ x₄)}
  (x₈ :
    CategoryTheory.Functor.comp x₆ (CategoryTheory.Limits.CategoricalPullback.π₁ x₃ x₄) ≅
      CategoryTheory.Functor.comp x₇ (CategoryTheory.Limits.CategoricalPullback.π₁ x₃ x₄))
  (x₉ :
    CategoryTheory.Functor.comp x₆ (CategoryTheory.Limits.CategoricalPullback.π₂ x₃ x₄) ≅
      CategoryTheory.Functor.comp x₇ (CategoryTheory.Limits.CategoricalPullback.π₂ x₃ x₄))
  (h₀ :
    CategoryTheory.CategoryStruct.comp
        (CategoryTheory.Functor.whiskerRight (CategoryTheory.Iso.hom x₈) x₃)
        (CategoryTheory.CategoryStruct.comp
          (CategoryTheory.Iso.hom
            (CategoryTheory.Functor.associator x₇
              (CategoryTheory.Limits.CategoricalPullback.π₁ x₃ x₄) x₃))
          (CategoryTheory.CategoryStruct.comp
            (CategoryTheory.Functor.wh
```

stored canonical proof:
```lean
:= by
  ext <;> simp
```

## row 46695 `CategoryTheory.Pretriangulated.commShiftIso_unopUnop_inv_app` (Mathlib.CategoryTheory.Triangulated.Opposite.OpOp)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `1` tries `[[0, 'elab_error'], [1, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.Pretriangulated.commShiftIso_unopUnop_inv_app._proof_4: (kernel) unknown constant 'CategoryTheory.Pretriangulated.commShiftIso_unopUnop_inv_app._auto_1'
```

source declaration:
```lean
@[reassoc]
lemma commShiftIso_unopUnop_inv_app (X : Cᵒᵖᵒᵖ) (n m : ℤ) (hnm : n + m = 0 := by lia) :
    ((unopUnop C).commShiftIso n).inv.app X =
      ((shiftFunctorOpIso C m n (by lia)).hom.app X.unop).unop ≫
        ((shiftFunctorOpIso Cᵒᵖ n m hnm).inv.app X).unop.unop :=
  UnopUnopCommShift.iso_inv_app ..
```

stored statement render:
```lean
{x₀ : Type u_1}
  [CategoryTheory.Category.{v_1, u_1} x₀] [CategoryTheory.HasShift.{v_1, u_1, 0} x₀ ℤ] (x₁ : x₀ᵒᵖᵒᵖ)
  (x₂ x₃ : ℤ) (h₀ : x₂ + x₃ = 0 := by lia) :
  Eq (α :=
    CategoryTheory.Functor.obj.{v_1, v_1, u_1, u_1}
        (CategoryTheory.Functor.comp (CategoryTheory.unopUnop x₀)
          (CategoryTheory.shiftFunctor x₀ x₂))
        x₁ ⟶
      CategoryTheory.Functor.obj.{v_1, v_1, u_1, u_1}
        (CategoryTheory.Functor.comp
          (@CategoryTheory.shiftFunctor x₀ᵒᵖᵒᵖ _ _ _
            (@CategoryTheory.Pretriangulated.Opposite.instHasShiftOppositeInt x₀ᵒᵖ _
              (CategoryTheory.Pretriangulated.Opposite.instHasShiftOppositeInt x₀))
            x₂)
          (CategoryTheory.unopUnop x₀))
        x₁)
    (CategoryTheory.NatTrans.app
      (CategoryTheory.Iso.inv
        (CategoryTheory.Functor.CommShift.commShiftIso (CategoryTheory.unopUnop x₀) x₂))
      x₁)
    (CategoryTheory.CategoryStruct.comp
      (Quiver.Hom.unop
        (CategoryTheory.NatTrans.app
          (CategoryTheory.Iso.hom
            (CategoryTheory.Pretriangulated.shiftFunctorOpIso x₀ x₃ x₂
              (CategoryTheory.Pretriangulated.commShiftIso_unopUnop_inv_app._proof_4 x₂ x₃ h₀)))
    
```

stored canonical proof:
```lean
:=
  UnopUnopCommShift.iso_inv_app ..
```

## row 46780 `CategoryTheory.Pretriangulated.opShiftFunctorEquivalence_add_unitIso_hom_app_eq` (Mathlib.CategoryTheory.Triangulated.Opposite.Basic)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `1` tries `[[0, 'elab_error'], [1, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.Pretriangulated.opShiftFunctorEquivalence_add_unitIso_hom_app_eq._proof_4: (kernel) unknown constant 'CategoryTheory.Pretriangulated.opShiftFunctorEquivalence_add_unitIso_hom_app_eq._auto_1'
```

source declaration:
```lean
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
lemma opShiftFunctorEquivalence_add_unitIso_hom_app_eq
    (X : Cᵒᵖ) (m n p : ℤ) (h : m + n = p := by lia) :
    (opShiftFunctorEquivalence C p).unitIso.hom.app X =
      (opShiftFunctorEquivalence C n).unitIso.hom.app X ≫
      (((opShiftFunctorEquivalence C m).unitIso.hom.app (X⟦n⟧)).unop⟦n⟧').op ≫
      ((shiftFunctorAdd' C m n p h).hom.app _).op ≫
      (((shiftFunctorAdd' Cᵒᵖ n m p (by lia)).inv.app X).unop⟦p⟧').op := by
  dsimp [opShiftFunctorEquivalence]
  simp only [shiftFunctorAdd'_op_inv_app _ n m p (by lia) _ _ _ (add_neg_cancel n)
    (add_neg_cancel m) (add_neg_cancel p), shiftFunctor_op_map _ m (-m),
    Category.assoc, Iso.inv_hom_id_app_assoc]
  erw [Functor.map_id, Functor.map_id, Functor.map_id, Functor.map_id,
    id_comp, id_comp, id_comp, comp_id, comp_id]
  dsimp
  rw [comp_id, shiftFunctorCompIsoId_add'_hom_app _ _ _ _ _ _
    (neg_add_cancel m) (neg_add_cancel n) (neg_add_cancel p) h]
  dsimp
  rw [Category.assoc, Category.assoc]
  rfl
```

stored statement render:
```lean
{x₀ : Type u_1} [CategoryTheory.Category.{v_1, u_1} x₀]
  [CategoryTheory.HasShift.{v_1, u_1, 0} x₀ ℤ] (x₁ : x₀ᵒᵖ) (x₂ x₃ x₄ : ℤ)
  (h₀ : x₂ + x₃ = x₄ := by lia) :
  Eq (α :=
    CategoryTheory.Functor.obj.{v_1, v_1, u_1, u_1} (CategoryTheory.Functor.id x₀ᵒᵖ) x₁ ⟶
      CategoryTheory.Functor.obj.{v_1, v_1, u_1, u_1}
        (CategoryTheory.Functor.comp
          (CategoryTheory.Equivalence.functor
            (CategoryTheory.Pretriangulated.opShiftFunctorEquivalence x₀ x₄))
          (CategoryTheory.Equivalence.inverse
            (CategoryTheory.Pretriangulated.opShiftFunctorEquivalence x₀ x₄)))
        x₁)
    (CategoryTheory.NatTrans.app
      (CategoryTheory.Iso.hom
        (CategoryTheory.Equivalence.unitIso
          (CategoryTheory.Pretriangulated.opShiftFunctorEquivalence x₀ x₄)))
      x₁)
    (CategoryTheory.CategoryStruct.comp (Y :=
      CategoryTheory.Functor.obj.{v_1, v_1, u_1, u_1}
        (CategoryTheory.Functor.comp
          (CategoryTheory.Equivalence.functor
            (CategoryTheory.Pretriangulated.opShiftFunctorEquivalence x₀ x₃))
          (CategoryTheory.Equivalence.inverse
            (CategoryTheory.Pretriangulated.opShiftFunctorEquivalence x₀ x₃)))
   
```

stored canonical proof:
```lean
:= by
  dsimp [opShiftFunctorEquivalence]
  simp only [shiftFunctorAdd'_op_inv_app _ x₃ x₂ x₄ (by lia) _ _ _ (add_neg_cancel x₃)
    (add_neg_cancel x₂) (add_neg_cancel x₄), shiftFunctor_op_map _ x₂ (-x₂),
    Category.assoc, Iso.inv_hom_id_app_assoc]
  erw [Functor.map_id, Functor.map_id, Functor.map_id, Functor.map_id,
    id_comp, id_comp, id_comp, comp_id, comp_id]
  dsimp
  rw [comp_id, shiftFunctorCompIsoId_add'_hom_app _ _ _ _ _ _
    (neg_add_cancel x₂) (neg_add_cancel x₃) (neg_add_cancel x₄) h₀]
  dsimp
  rw [Category.assoc, Category.assoc]
  rfl
```

## row 47232 `CategoryTheory.Pseudofunctor.LocallyDiscreteOpToCat.pullHom_pullHom` (Mathlib.CategoryTheory.Sites.Descent.IsPrestack)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `2` tries `[[0, 'mismatch'], [1, 'mismatch'], [2, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.Pseudofunctor.LocallyDiscreteOpToCat.pullHom_pullHom._proof_10: (kernel) unknown constant 'CategoryTheory.Pseudofunctor.LocallyDiscreteOpToCat.pullHom_pullHom._auto_1'
```

source declaration:
```lean
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
@[simp]
lemma pullHom_pullHom
    ⦃X₁ X₂ : C⦄ ⦃M₁ : F.obj (.mk (op X₁))⦄ ⦃M₂ : F.obj (.mk (op X₂))⦄
    ⦃Y : C⦄ ⦃f₁ : Y ⟶ X₁⦄ ⦃f₂ : Y ⟶ X₂⦄
    (φ : (F.map f₁.op.toLoc).toFunctor.obj M₁ ⟶ (F.map f₂.op.toLoc).toFunctor.obj M₂) ⦃Y' : C⦄
    (g : Y' ⟶ Y) (gf₁ : Y' ⟶ X₁) (gf₂ : Y' ⟶ X₂) ⦃Y'' : C⦄ (g' : Y'' ⟶ Y') (g'f₁ : Y'' ⟶ X₁)
    (g'f₂ : Y'' ⟶ X₂) (hgf₁ : g ≫ f₁ = gf₁ := by cat_disch) (hgf₂ : g ≫ f₂ = gf₂ := by cat_disch)
    (hg'f₁ : g' ≫ gf₁ = g'f₁ := by cat_disch) (hg'f₂ : g' ≫ gf₂ = g'f₂ := by cat_disch) :
    pullHom (pullHom φ g gf₁ gf₂ hgf₁ hgf₂) g' g'f₁ g'f₂ hg'f₁ hg'f₂ =
      pullHom φ (g' ≫ g) g'f₁ g'f₂ := by
  dsimp [pullHom]
  rw [Functor.map_comp_assoc, Functor.map_comp_assoc,
    F.mapComp'_inv_whiskerRight_mapComp'₀₂₃_inv_app _ _ _ _ _ _ _ rfl (by aesop),
    F.mapComp'₀₂₃_hom_comp_mapComp'_hom_whiskerRight_app_assoc _ _ _ _ _ _ _ rfl (by aesop)]
  simp [mapComp'_inv_naturality_assoc, ← reassoc_of% Cat.Hom₂.comp_app]
```

stored statement render:
```lean
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀]
  {x₁ :
    CategoryTheory.Pseudofunctor.{v, max u' v', v, max u' v', u, max (u' + 1) (v' + 1)}
      (CategoryTheory.LocallyDiscrete.{u} (Opposite.{u + 1} x₀)) CategoryTheory.Cat.{v', u'}}
  ⦃x₂ x₃ : x₀⦄
  ⦃x₄ :
    ↑(Prefunctor.obj.{v, max u' v', u, max (u' + 1) (v' + 1)}
        (CategoryTheory.PrelaxFunctorStruct.toPrefunctor.{v, max u' v', v, max u' v', u,
            max (u' + 1) (v' + 1)}
          (CategoryTheory.PrelaxFunctor.toPrelaxFunctorStruct.{v, max u' v', v, max u' v', u,
              max (u' + 1) (v' + 1)}
            (CategoryTheory.Pseudofunctor.toPrelaxFunctor.{v, max u' v', v, max u' v', u,
                max (u' + 1) (v' + 1)}
              x₁)))
        (CategoryTheory.LocallyDiscrete.mk.{u} (Opposite.op.{u + 1} x₂)))⦄
  ⦃x₅ :
    ↑(Prefunctor.obj.{v, max u' v', u, max (u' + 1) (v' + 1)}
        (CategoryTheory.PrelaxFunctorStruct.toPrefunctor.{v, max u' v', v, max u' v', u,
            max (u' + 1) (v' + 1)}
          (CategoryTheory.PrelaxFunctor.toPrelaxFunctorStruct.{v, max u' v', v, max u' v', u,
              max (u' + 1) (v' + 1)}
            (CategoryTheory.Pseudofunctor.toPrelaxFunctor.{v, max u' 
```

stored canonical proof:
```lean
:= by
  dsimp [pullHom]
  rw [Functor.map_comp_assoc, Functor.map_comp_assoc,
    x₁.mapComp'_inv_whiskerRight_mapComp'₀₂₃_inv_app _ _ _ _ _ _ _ rfl (by aesop),
    x₁.mapComp'₀₂₃_hom_comp_mapComp'_hom_whiskerRight_app_assoc _ _ _ _ _ _ _ rfl (by aesop)]
  simp [mapComp'_inv_naturality_assoc, ← reassoc_of% Cat.Hom₂.comp_app]
```

## row 49890 `CategoryTheory.SimplicialObject.Augmented.ExtraDegeneracy.homotopy.h_eq` (Mathlib.AlgebraicTopology.ExtraDegeneracy)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `1` tries `[[0, 'mismatch'], [1, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.SimplicialObject.Augmented.ExtraDegeneracy.homotopy.h_eq._proof_4: (kernel) unknown constant 'CategoryTheory.SimplicialObject.Augmented.ExtraDegeneracy.homotopy.h_eq._auto_1'
```

source declaration:
```lean
@[reassoc]
lemma h_eq {n : ℕ} (i : Fin (n + 1)) (j : ℕ) (hj : j = i.rev.val := by grind) :
    h ed i = X.left.δ₀Iter i.val (by grind) ≫ ed.s j ≫ X.left.σ₀Iter i.val (by grind) := by
  subst hj
  rfl
```

stored statement render:
```lean
{x₀ : Type u_1}
  [CategoryTheory.Category.{v_1, u_1} x₀]
  {x₁ : CategoryTheory.SimplicialObject.Augmented.{v_1, u_1} x₀}
  (x₂ : CategoryTheory.SimplicialObject.Augmented.ExtraDegeneracy x₁) {x₃ : ℕ} (x₄ : Fin (x₃ + 1))
  (x₅ : ℕ) (h₀ : x₅ = ↑(Fin.rev x₄) := by grind) :
  CategoryTheory.SimplicialObject.Augmented.ExtraDegeneracy.homotopy.h x₂ x₄ =
    CategoryTheory.SimplicialObject.δ₀Iter (CategoryTheory.Comma.left x₁) (↑x₄)
        (CategoryTheory.SimplicialObject.Augmented.ExtraDegeneracy.homotopy.h_eq._proof_4 x₄ x₅
          h₀) ≫
      CategoryTheory.SimplicialObject.Augmented.ExtraDegeneracy.s x₂ x₅ ≫
        CategoryTheory.SimplicialObject.σ₀Iter (CategoryTheory.Comma.left x₁) (↑x₄)
          (CategoryTheory.SimplicialObject.Augmented.ExtraDegeneracy.homotopy.h_eq._proof_6 x₄ x₅
            h₀)
```

stored canonical proof:
```lean
:= by
  subst h₀
  rfl
```

## row 50154 `CategoryTheory.SimplicialObject.δ_δ₀Iter'` (Mathlib.AlgebraicTopology.SimplicialObject.DeltaZeroIter)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `1` tries `[[0, 'mismatch'], [1, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.SimplicialObject.δ_δ₀Iter'._proof_6: (kernel) unknown constant 'CategoryTheory.SimplicialObject.δ_δ₀Iter'._auto_1'
```

source declaration:
```lean
@[reassoc]
lemma δ_δ₀Iter' {n : ℕ} (i : Fin (n + 2)) (j : ℕ) {m : ℕ}
    (i' : Fin (m + 2)) (h : n + j = m := by lia)
    (hi'' : i'.val = i.val + j := by grind) :
    X.δ i' ≫ X.δ₀Iter j = X.δ₀Iter j ≫ X.δ i := by
  dsimp [δ, δ₀Iter]
  simp only [← Functor.map_comp, ← op_comp, SimplexCategory.δ₀Iter_δ' _ _ _ _ hi'']
```

stored statement render:
```lean
{x₀ : Type u_1}
  [CategoryTheory.Category.{v_1, u_1} x₀] (x₁ : CategoryTheory.SimplicialObject.{v_1, u_1} x₀)
  {x₂ : ℕ} (x₃ : Fin (x₂ + 2)) (x₄ : ℕ) {x₅ : ℕ} (x₆ : Fin (x₅ + 2)) (h₀ : x₂ + x₄ = x₅ := by lia)
  (h₁ : ↑x₆ = ↑x₃ + x₄ := by grind) :
  CategoryTheory.CategoryStruct.comp (CategoryTheory.SimplicialObject.δ x₁ x₆)
      (CategoryTheory.SimplicialObject.δ₀Iter x₁ x₄
        (CategoryTheory.SimplicialObject.δ_δ₀Iter'._proof_6 x₄ h₀)) =
    CategoryTheory.CategoryStruct.comp
      (CategoryTheory.SimplicialObject.δ₀Iter x₁ x₄
        (CategoryTheory.SimplicialObject.δ_δ₀Iter'._proof_8 x₄ h₀))
      (CategoryTheory.SimplicialObject.δ x₁ x₃)
```

stored canonical proof:
```lean
:= by
  dsimp [δ, δ₀Iter]
  simp only [← Functor.map_comp, ← op_comp, SimplexCategory.δ₀Iter_δ' _ _ _ _ h₁]
```

## row 50158 `CategoryTheory.SimplicialObject.δ₀Iter_succ` (Mathlib.AlgebraicTopology.SimplicialObject.DeltaZeroIter)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `1` tries `[[0, 'mismatch'], [1, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.SimplicialObject.δ₀Iter_succ._proof_4: (kernel) unknown constant 'CategoryTheory.SimplicialObject.δ₀Iter_succ._auto_1'
```

source declaration:
```lean
@[reassoc]
lemma δ₀Iter_succ (i : ℕ) {n m : ℕ} (h : n + i = m := by lia) :
    X.δ₀Iter (i + 1) = X.δ 0 ≫ X.δ₀Iter i h := by
  simp [δ₀Iter, SimplexCategory.δ₀Iter_succ _ h, δ_def]
```

stored statement render:
```lean
{x₀ : Type u_1}
  [CategoryTheory.Category.{v_1, u_1} x₀] (x₁ : CategoryTheory.SimplicialObject.{v_1, u_1} x₀)
  (x₂ : ℕ) {x₃ x₄ : ℕ} (h₀ : x₃ + x₂ = x₄ := by lia) :
  CategoryTheory.SimplicialObject.δ₀Iter x₁ (x₂ + 1)
      (CategoryTheory.SimplicialObject.δ₀Iter_succ._proof_4 x₂ h₀) =
    CategoryTheory.CategoryStruct.comp (CategoryTheory.SimplicialObject.δ x₁ 0)
      (CategoryTheory.SimplicialObject.δ₀Iter x₁ x₂ h₀)
```

stored canonical proof:
```lean
:= by
  simp [δ₀Iter, SimplexCategory.δ₀Iter_succ _ h₀, δ_def]
```

## row 50184 `CategoryTheory.SimplicialObject.σ₀Iter_σ` (Mathlib.AlgebraicTopology.SimplicialObject.DeltaZeroIter)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `1` tries `[[0, 'mismatch'], [1, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
CategoryTheory.SimplicialObject.σ₀Iter_σ._proof_6: (kernel) unknown constant 'CategoryTheory.SimplicialObject.σ₀Iter_σ._auto_1'
```

source declaration:
```lean
@[reassoc]
lemma σ₀Iter_σ (i : ℕ) {n m : ℕ} (j : Fin (m + 1)) (hi : n + i = m := by lia)
    (hj : j.val ≤ i := by grind) :
    X.σ₀Iter i hi ≫ X.σ j = X.σ₀Iter (i + 1) := by
  dsimp [σ, σ₀Iter]
  rw [← Functor.map_comp, ← op_comp, SimplexCategory.σ_σ₀Iter ..]
```

stored statement render:
```lean
{x₀ : Type u_1}
  [CategoryTheory.Category.{v_1, u_1} x₀] (x₁ : CategoryTheory.SimplicialObject.{v_1, u_1} x₀)
  (x₂ : ℕ) {x₃ x₄ : ℕ} (x₅ : Fin (x₄ + 1)) (h₀ : x₃ + x₂ = x₄ := by lia)
  (h₁ : ↑x₅ ≤ x₂ := by grind) :
  CategoryTheory.CategoryStruct.comp (CategoryTheory.SimplicialObject.σ₀Iter x₁ x₂ h₀)
      (CategoryTheory.SimplicialObject.σ x₁ x₅) =
    CategoryTheory.SimplicialObject.σ₀Iter x₁ (x₂ + 1)
      (CategoryTheory.SimplicialObject.σ₀Iter_σ._proof_6 x₂ h₀)
```

stored canonical proof:
```lean
:= by
  dsimp [σ, σ₀Iter]
  rw [← Functor.map_comp, ← op_comp, SimplexCategory.σ_σ₀Iter ..]
```

## row 85273 `Finset.disjiUnion_disjUnion` (Mathlib.Data.Finset.Union)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[]`

err:
```
Finset.disjiUnion_disjUnion._proof_4: (kernel) unknown constant '_private.Mathlib.Data.Finset.Union.0.Finset.disjiUnion_disjUnion._simp_1'
```

source declaration:
```lean
theorem disjiUnion_disjUnion {f g : α → Finset β} (hfg : ∀ a, Disjoint (f a) (g a))
    (hfg' : Set.Pairwise s fun a₁ a₂ ↦ Disjoint (f a₁) (g a₂))
    (hf : Set.PairwiseDisjoint s f) (hg : Set.PairwiseDisjoint s g) :
    s.disjiUnion (fun a ↦ (f a).disjUnion (g a) (hfg a))
        (pairwiseDisjoint_disjUnion hfg hfg' hf hg) =
      (s.disjiUnion f hf).disjUnion (s.disjiUnion g hg) (by
        simp_rw [disjoint_disjiUnion_left, disjoint_disjiUnion_right]
        intros i hi j hj
        specialize hfg' hi hj
        grind) := by
  grind
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Finset x₀}
  {x₃ x₄ : x₀ → Finset x₁} (h₀ : ∀ (x₅ : x₀), Disjoint (x₃ x₅) (x₄ x₅))
  (h₁ : Set.Pairwise ↑x₂ fun (x₆ x₇ : x₀) ↦ Disjoint (x₃ x₆) (x₄ x₇))
  (h₂ : Set.PairwiseDisjoint (↑x₂) x₃) (h₃ : Set.PairwiseDisjoint (↑x₂) x₄) :
  Finset.disjiUnion x₂ (fun (x₈ : x₀) ↦ Finset.disjUnion (x₃ x₈) (x₄ x₈) (h₀ x₈))
      (Finset.pairwiseDisjoint_disjUnion h₀ h₁ h₂ h₃) =
    Finset.disjUnion (Finset.disjiUnion x₂ x₃ h₂) (Finset.disjiUnion x₂ x₄ h₃)
      (Finset.disjiUnion_disjUnion._proof_4 h₀ h₁ h₂ h₃)
```

stored canonical proof:
```lean
:= by
  grind
```

## row 96194 `Graph.mk_eq_self` (Mathlib.Combinatorics.Graph.Basic)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['h', 'h₃']]`

err:
```
Graph.mk_eq_self._proof_2: (kernel) unknown constant '_private.Mathlib.Combinatorics.Graph.Basic.0.Graph.mk_eq_self._simp_1'
```

source declaration:
```lean
/-- `edgeSet` can be determined using `IsLink`, so the graph constructed from `G.vertexSet` and
`G.IsLink` using any value for `edgeSet` is equal to `G` itself. -/
@[simp]
lemma mk_eq_self (G : Graph α β) {E : Set β} (hE : ∀ e, e ∈ E ↔ ∃ x y, G.IsLink e x y) :
    Graph.mk V(G) G.IsLink E
    (by simpa [show E = E(G) by simp [Set.ext_iff, hE, G.edge_mem_iff_exists_isLink]]
      using G.isLink_symm)
    (fun _ _ _ _ _ h h' ↦ h.left_eq_or_eq h') hE
    (fun _ _ _ ↦ IsLink.left_mem) = G := by
  obtain rfl : E = E(G) := by simp [Set.ext_iff, hE, G.edge_mem_iff_exists_isLink]
  cases G with | _ _ _ _ _ _ h _ => simp
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} (x₂ : Graph x₀ x₁) {x₃ : Set x₁}
  (h₀ : ∀ (x₄ : x₁), x₄ ∈ x₃ ↔ ∃ (x₅ : x₀) (x₆ : x₀), Graph.IsLink x₂ x₄ x₅ x₆) :
  { vertexSet := Graph.vertexSet x₂, IsLink := Graph.IsLink x₂, edgeSet := x₃,
      isLink_symm := Graph.mk_eq_self._proof_2 x₂ h₀,
      eq_or_eq_of_isLink_of_isLink :=
        fun (x₇ : x₁) (x₈ x₉ x₁₀ x₁₁ : x₀) (h₁ : Graph.IsLink x₂ x₇ x₈ x₉)
          (h₂ : Graph.IsLink x₂ x₇ x₁₀ x₁₁) ↦
        Graph.IsLink.left_eq_or_eq h₁ h₂,
      edge_mem_iff_exists_isLink := h₀,
      left_mem_of_isLink := fun (x₁₂ : x₁) (x₁₃ x₁₄ : x₀) ↦ Graph.IsLink.left_mem } =
    x₂
```

stored canonical proof:
```lean
:= by
  obtain rfl : x₃ = E(x₂) := by simp [Set.ext_iff, h₀, x₂.edge_mem_iff_exists_isLink]
  cases x₂ with | _ _ _ _ _ _ h₃ _ => simp
```

## row 199609 `SimplexCategory.δ_σ₀Iter` (Mathlib.AlgebraicTopology.SimplexCategory.DeltaZeroIter)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `0` tries `[[0, 'defeq_inst']]` err ``
- renamed: `[['k', 'x₄'], ['hk', 'h₂'], ["hk'", 'h₃']]`

err:
```
SimplexCategory.δ_σ₀Iter._proof_6: (kernel) unknown constant 'SimplexCategory.δ_σ₀Iter._auto_1'
```

source declaration:
```lean
@[reassoc]
lemma δ_σ₀Iter {n : ℕ} (i : Fin (n + 2)) (j : ℕ) {m : ℕ} (h : m + (j + 1) = n + 1 := by lia)
    (hi' : i.val ≤ j + 1 := by grind) :
    δ i ≫ σ₀Iter (j + 1) h = σ₀Iter j := by
  refine ConcreteCategory.hom_ext _ _ (fun k ↦ ?_)
  ext
  dsimp
  rw [dsimp% ConcreteCategory.comp_apply (δ i) (σ₀Iter (j + 1))]
  by_cases! hk : j ≤ k.val
  · rw [σ₀Iter_coe_eq_of_ge j .., coe_δ]
    by_cases! hk' : i ≤ k.castSucc
    · rw [Fin.succAbove_of_le_castSucc _ _ hk', σ₀Iter_coe_eq_of_ge ..]
      simp
    · obtain rfl : j = k.val := by grind [dsimp% Fin.lt_def.1 hk']
      rw [Fin.succAbove_of_castSucc_lt _ _ (by lia),
        σ₀Iter_coe_eq_of_lt .., tsub_self]
  · rw [σ₀Iter_coe_eq_of_lt j .., coe_δ]
    by_cases! hk' : i ≤ k.castSucc
    · rw [Fin.succAbove_of_le_castSucc _ _ hk', σ₀Iter_coe_eq_of_lt ..]
    · rw [Fin.succAbove_of_castSucc_lt _ _ (by lia), σ₀Iter_coe_eq_of_lt ..]
```

stored statement render:
```lean
{x₀ : ℕ} (x₁ : Fin (x₀ + 2)) (x₂ : ℕ) {x₃ : ℕ}
  (h₀ : x₃ + (x₂ + 1) = x₀ + 1 := by lia) (h₁ : ↑x₁ ≤ x₂ + 1 := by grind) :
  SimplexCategory.δ x₁ ≫ SimplexCategory.σ₀Iter (x₂ + 1) h₀ =
    SimplexCategory.σ₀Iter x₂ (SimplexCategory.δ_σ₀Iter._proof_6 x₂ h₀)
```

stored canonical proof:
```lean
:= by
  refine ConcreteCategory.hom_ext _ _ (fun x₄ ↦ ?_)
  ext
  dsimp
  rw [dsimp% ConcreteCategory.comp_apply (δ x₁) (σ₀Iter (x₂ + 1))]
  by_cases! h₂ : x₂ ≤ x₄.val
  · rw [σ₀Iter_coe_eq_of_ge x₂ .., coe_δ]
    by_cases! h₃ : x₁ ≤ x₄.castSucc
    · rw [Fin.succAbove_of_le_castSucc _ _ h₃, σ₀Iter_coe_eq_of_ge ..]
      simp
    · obtain rfl : x₂ = x₄.val := by grind [dsimp% Fin.lt_def.1 h₃]
      rw [Fin.succAbove_of_castSucc_lt _ _ (by lia),
        σ₀Iter_coe_eq_of_lt .., tsub_self]
  · rw [σ₀Iter_coe_eq_of_lt x₂ .., coe_δ]
    by_cases! h₃ : x₁ ≤ x₄.castSucc
    · rw [Fin.succAbove_of_le_castSucc _ _ h₃, σ₀Iter_coe_eq_of_lt ..]
    · rw [Fin.succAbove_of_castSucc_lt _ _ (by lia), σ₀Iter_coe_eq_of_lt ..]
```

## row 199616 `SimplexCategory.δ₀Iter_succ'` (Mathlib.AlgebraicTopology.SimplexCategory.DeltaZeroIter)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `0` tries `[[0, 'defeq_inst']]` err ``
- renamed: `[['k', 'x₃']]`

err:
```
SimplexCategory.δ₀Iter_succ'._proof_4: (kernel) unknown constant 'SimplexCategory.δ₀Iter_succ'._auto_1'
```

source declaration:
```lean
@[reassoc]
lemma δ₀Iter_succ' (i : ℕ) {n m : ℕ} (h : n + (i + 1) = m := by lia) :
    δ₀Iter (i + 1) h = δ 0 ≫ δ₀Iter i := by
  refine ConcreteCategory.hom_ext _ _ (fun k ↦ ?_)
  ext
  rw [dsimp% ConcreteCategory.comp_apply (δ 0) (δ₀Iter i), coe_δ,
    δ₀Iter_apply .., δ₀Iter_apply ..]
  dsimp
  lia
```

stored statement render:
```lean
(x₀ : ℕ) {x₁ x₂ : ℕ} (h₀ : x₁ + (x₀ + 1) = x₂ := by lia) :
  SimplexCategory.δ₀Iter (x₀ + 1) h₀ =
    SimplexCategory.δ 0 ≫ SimplexCategory.δ₀Iter x₀ (SimplexCategory.δ₀Iter_succ'._proof_4 x₀ h₀)
```

stored canonical proof:
```lean
:= by
  refine ConcreteCategory.hom_ext _ _ (fun x₃ ↦ ?_)
  ext
  rw [dsimp% ConcreteCategory.comp_apply (δ 0) (δ₀Iter x₀), coe_δ,
    δ₀Iter_apply .., δ₀Iter_apply ..]
  dsimp
  lia
```

## row 199623 `SimplexCategory.δ₀Iter_σ` (Mathlib.AlgebraicTopology.SimplexCategory.DeltaZeroIter)

- check `aux_proof_not_standalone`, raw `aux_proof_not_standalone`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `0` tries `[[0, 'defeq_inst']]` err ``
- renamed: `[['k', 'x₄']]`

err:
```
SimplexCategory.δ₀Iter_σ._proof_6: (kernel) unknown constant 'SimplexCategory.δ₀Iter_σ._auto_1'
```

source declaration:
```lean
@[reassoc]
lemma δ₀Iter_σ (i : ℕ) {n m : ℕ} (j : Fin (m + 1))
    (hi : n + (i + 1) = m + 1 := by lia)
    (hj : j.val ≤ i := by grind) :
    δ₀Iter (i + 1) hi ≫ σ j = δ₀Iter i := by
  refine ConcreteCategory.hom_ext _ _ (fun k ↦ ?_)
  ext
  rw [dsimp% ConcreteCategory.comp_apply (δ₀Iter (i + 1)) (σ j),
    δ₀Iter_apply .., δ₀Iter_apply .., coe_σ,
    Fin.predAbove_of_castSucc_lt _ _ (by grind)]
  dsimp
```

stored statement render:
```lean
(x₀ : ℕ) {x₁ x₂ : ℕ} (x₃ : Fin (x₂ + 1))
  (h₀ : x₁ + (x₀ + 1) = x₂ + 1 := by lia) (h₁ : ↑x₃ ≤ x₀ := by grind) :
  SimplexCategory.δ₀Iter (x₀ + 1) h₀ ≫ SimplexCategory.σ x₃ =
    SimplexCategory.δ₀Iter x₀ (SimplexCategory.δ₀Iter_σ._proof_6 x₀ h₀)
```

stored canonical proof:
```lean
:= by
  refine ConcreteCategory.hom_ext _ _ (fun x₄ ↦ ?_)
  ext
  rw [dsimp% ConcreteCategory.comp_apply (δ₀Iter (x₀ + 1)) (σ x₃),
    δ₀Iter_apply .., δ₀Iter_apply .., coe_σ,
    Fin.predAbove_of_castSucc_lt _ _ (by grind)]
  dsimp
```

