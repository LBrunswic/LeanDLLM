# refused, class `elab_error_raw_fails`: 20 of 869 (seed 20261003)

## row 7927 `AffineIsometry.coe_id` (Mathlib.Analysis.Normed.Affine.Isometry)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha` level `4` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]` err ``
- renamed: `[]`

err:
```
typeclass instance problem is stuck
  NormedSpace ?m.26 x₁

Note: Lean will not try to resolve this typeclass instance problem because the first and third type arguments to `NormedSpace` are metavariables. These arguments must be fully determined before Lean will try to resolve the typeclass.

Hint:
```

source declaration:
```lean
@[simp, norm_cast]
theorem coe_id : ⇑(id : P →ᵃⁱ[𝕜] P) = _root_.id :=
  rfl
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_10}
  [NormedField.{u_1} x₀] [SeminormedAddCommGroup.{u_2} x₁] [NormedSpace.{u_1, u_2} x₀ x₁]
  [PseudoMetricSpace.{u_10} x₂] [NormedAddTorsor.{u_2, u_10} x₁ x₂] :
  Eq.{u_10 + 1} (α := x₂ → x₂)
    (DFunLike.coe.{max (u_10 + 1) (u_2 + 1), u_10 + 1, u_10 + 1} (F :=
      AffineIsometry.{u_1, u_2, u_2, u_10, u_10} x₀ x₂ x₂) (β := fun (x_scmdb1 : x₂) ↦ x₂)
      AffineIsometry.id.{u_1, u_2, u_10})
    id.{u_10 + 1}
```

stored canonical proof:
```lean
:=
  rfl
```

## row 9606 `Algebra.FormallyEtale.of_formallyUnramified_of_field` (Mathlib.RingTheory.Etale.Field)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['I', 'x₂']]`

err:
```
failed to synthesize instance of type class
  Module.Finite x₀ x₁

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
```

source declaration:
```lean
attribute [local instance] Ideal.Quotient.field FormallyUnramified.finite_of_free in
lemma of_formallyUnramified_of_field [EssFiniteType K A] [FormallyUnramified K A] :
    FormallyEtale K A := by
  have := FormallyUnramified.isReduced_of_field K A
  have : IsArtinianRing A := .of_finite K A
  have (I : MaximalSpectrum A) : FormallyEtale K (A ⧸ I.asIdeal) := by
    rw [FormallyEtale.iff_isSeparable, ← FormallyUnramified.iff_isSeparable]
    infer_instance
  exact .of_equiv ((IsArtinianRing.equivPi A).restrictScalars K).symm
```

stored statement render:
```lean
(x₀ : Type u_1) (x₁ : Type u)
  [Field x₀] [CommRing x₁] [Algebra x₀ x₁] [Algebra.EssFiniteType x₀ x₁]
  [Algebra.FormallyUnramified x₀ x₁] : Algebra.FormallyEtale x₀ x₁
```

stored canonical proof:
```lean
:= by
  have := FormallyUnramified.isReduced_of_field x₀ x₁
  have : IsArtinianRing x₁ := .of_finite x₀ x₁
  have (x₂ : MaximalSpectrum x₁) : FormallyEtale x₀ (x₁ ⧸ x₂.asIdeal) := by
    rw [FormallyEtale.iff_isSeparable, ← FormallyUnramified.iff_isSeparable]
    infer_instance
  exact .of_equiv ((IsArtinianRing.equivPi x₁).restrictScalars x₀).symm
```

## row 10431 `Algebra.TensorProduct.lmul'_ulift` (Mathlib.RingTheory.TensorProduct.Maps)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha` level `6` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]` err ``
- renamed: `[]`

err:
```
No applicable extensionality theorem found for type
  ULift.{u₂, u_5} x₁ ⊗[ULift.{u₁, u_4} x₀] ULift.{u₂, u_5} x₁ →ₐ[ULift.{u₁, u_4} x₀] ULift.{u₂, u_5} x₁

Note: Extensionality theorems can be registered by marking them with the `[ext]` attribute
```

source declaration:
```lean
set_option backward.isDefEq.respectTransparency false in
attribute [local instance] ULift.algebra' in
lemma Algebra.TensorProduct.lmul'_ulift :
    TensorProduct.lmul' (S := ULift.{u₂} S) (ULift.{u₁} R) =
      (TensorProduct.lmul' (S := S) R).ulift.comp
        (uliftEquiv _ _ _ _).symm.toAlgHom := by
  ext <;> simp
```

stored statement render:
```lean
(x₀ : Type u_4) (x₁ : Type u_5)
  [inst_scmdb0 : CommSemiring.{u_4} x₀] [inst_scmdb1 : CommSemiring.{u_5} x₁]
  [inst_scmdb2 :
    @Algebra.{u_4, u_5} x₀ x₁ inst_scmdb0 (@CommSemiring.toSemiring.{u_5} x₁ inst_scmdb1)] :
  @Eq.{max (u_5 + 1) (u₂ + 1)}
    (@AlgHom.{max u₁ u_4, max u₂ u_5, max u₂ u_5} (ULift.{u₁, u_4} x₀)
      (@TensorProduct.{max u₁ u_4, max u₂ u_5, max u₂ u_5} (ULift.{u₁, u_4} x₀)
        (@ULift.commSemiring.{u_4, u₁} x₀ inst_scmdb0) (ULift.{u₂, u_5} x₁) (ULift.{u₂, u_5} x₁)
        (@Semiring.toAddCommMonoid.{max u₂ u_5} (ULift.{u₂, u_5} x₁)
          (@CommSemiring.toSemiring.{max u₂ u_5} (ULift.{u₂, u_5} x₁)
            (@ULift.commSemiring.{u_5, u₂} x₁ inst_scmdb1)))
        (@Semiring.toAddCommMonoid.{max u₂ u_5} (ULift.{u₂, u_5} x₁)
          (@CommSemiring.toSemiring.{max u₂ u_5} (ULift.{u₂, u_5} x₁)
            (@ULift.commSemiring.{u_5, u₂} x₁ inst_scmdb1)))
        (@Algebra.toModule.{max u₁ u_4, max u₂ u_5} (ULift.{u₁, u_4} x₀) (ULift.{u₂, u_5} x₁)
          (@ULift.commSemiring.{u_4, u₁} x₀ inst_scmdb0)
          (@CommSemiring.toSemiring.{max u₂ u_5} (ULift.{u₂, u_5} x₁)
            (@ULift.commSemiring.{u_5, u₂} x₁ inst_scmdb1))
          (@ULift.al
```

stored canonical proof:
```lean
:= by
  ext <;> simp
```

## row 13131 `AlgebraicGeometry.Scheme.Modules.pseudofunctor_right_unitality` (Mathlib.AlgebraicGeometry.Modules.Sheaf)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[['e₁', 'x₃'], ['e₂', 'x₄'], ['e₃', 'x₅']]`

err:
```
failed to synthesize instance of type class
  (SheafOfModules.pushforward (Hom.toRingCatSheafHom x₂)).IsRightAdjoint

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
```

source declaration:
```lean
set_option backward.isDefEq.respectTransparency false in
@[reassoc]
lemma pseudofunctor_right_unitality :
    (pullbackComp (𝟙 X) f).inv ≫
      Functor.whiskerLeft (pullback f) (pullbackId X).hom ≫ (Functor.rightUnitor _).hom =
        eqToHom (by simp) := by
  let e₁ := pullbackComp (𝟙 _) f
  let e₂ := Functor.isoWhiskerLeft (pullback f) (pullbackId _)
  let e₃ := (pullback f).rightUnitor
  change e₁.inv ≫ e₂.hom ≫ e₃.hom = _
  have : e₁.hom = e₂.hom ≫ e₃.hom :=
    congr_arg Iso.hom (SheafOfModules.pullback_comp_id.{u} f.toRingCatSheafHom)
  simp [← this]
```

stored statement render:
```lean
{x₀ x₁ : AlgebraicGeometry.Scheme} (x₂ : x₀ ⟶ x₁) :
  CategoryTheory.Iso.inv (AlgebraicGeometry.Scheme.Modules.pullbackComp (𝟙 x₀) x₂) ≫
      CategoryTheory.Functor.whiskerLeft (AlgebraicGeometry.Scheme.Modules.pullback x₂)
          (CategoryTheory.Iso.hom (AlgebraicGeometry.Scheme.Modules.pullbackId x₀)) ≫
        CategoryTheory.Iso.hom
          (CategoryTheory.Functor.rightUnitor (AlgebraicGeometry.Scheme.Modules.pullback x₂)) =
    CategoryTheory.eqToHom
      (AlgebraicGeometry.Scheme.Modules.pseudofunctor_right_unitality._proof_1 x₂)
```

stored canonical proof:
```lean
:= by
  let x₃ := pullbackComp (𝟙 _) x₂
  let x₄ := Functor.isoWhiskerLeft (pullback x₂) (pullbackId _)
  let x₅ := (pullback x₂).rightUnitor
  change x₃.inv ≫ x₄.hom ≫ x₅.hom = _
  have : x₃.hom = x₄.hom ≫ x₅.hom :=
    congr_arg Iso.hom (SheafOfModules.pullback_comp_id.{u} x₂.toRingCatSheafHom)
  simp [← this]
```

## row 25752 `CategoryTheory.Cokleisli.hom_ext` (Mathlib.CategoryTheory.Monad.Kleisli)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[]`

err:
```
Unknown constant `CategoryTheory.Cokleisli.Hom.ext`
```

source declaration:
```lean
variable {T} in
attribute [local ext] Hom in
@[ext]
lemma hom_ext {x y : Cokleisli U} {f g : x ⟶ y} (h : f.of = g.of) : f = g :=
  Hom.ext h
```

stored statement render:
```lean
{x₀ : Type u} [CategoryTheory.Category x₀]
  (x₁ : CategoryTheory.Comonad x₀) {x₂ x₃ : CategoryTheory.Cokleisli x₁} {x₄ x₅ : x₂ ⟶ x₃}
  (h₀ : CategoryTheory.Cokleisli.Hom.of x₄ = CategoryTheory.Cokleisli.Hom.of x₅) : x₄ = x₅
```

stored canonical proof:
```lean
:=
  Hom.ext h₀
```

## row 30943 `CategoryTheory.Functor.prod_μ_fst` (Mathlib.CategoryTheory.Monoidal.Functor)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[]`

err:
```
Application type mismatch: The argument
  μ (x₄.prod x₅) x₆ x₇
has type
  (x₄.prod x₅).obj x₆ ⊗ (x₄.prod x₅).obj x₇ ⟶ (x₄.prod x₅).obj (x₆ ⊗ x₇)
but is expected to have type
  Type ?u.58
in the application
  @Prod.fst (μ (x₄.prod x₅) x₆ x₇)
```

source declaration:
```lean
@[simp] lemma prod_μ_fst (X Y : C × E) : (μ (prod F G) X Y).1 = μ F _ _ := rfl
```

stored statement render:
```lean
{x₀ : Type u₁}
  [CategoryTheory.Category x₀] [CategoryTheory.MonoidalCategory x₀] {x₁ : Type u₂}
  [CategoryTheory.Category x₁] [CategoryTheory.MonoidalCategory x₁] {x₂ : Type u₃}
  [CategoryTheory.Category x₂] [CategoryTheory.MonoidalCategory x₂] {x₃ : Type u₁'}
  [CategoryTheory.Category x₃] (x₄ : CategoryTheory.Functor x₀ x₁)
  (x₅ : CategoryTheory.Functor x₂ x₃) [CategoryTheory.MonoidalCategory x₃]
  [CategoryTheory.Functor.LaxMonoidal x₄] [CategoryTheory.Functor.LaxMonoidal x₅]
  (x₆ x₇ : x₀ × x₂) :
  Prod.fst (CategoryTheory.Functor.LaxMonoidal.μ (CategoryTheory.Functor.prod x₄ x₅) x₆ x₇) =
    CategoryTheory.Functor.LaxMonoidal.μ x₄ (Prod.fst x₆) (Prod.fst x₇)
```

stored canonical proof:
```lean
:= rfl
```

## row 51026 `CategoryTheory.StructuredArrow.w_prod_fst` (Mathlib.CategoryTheory.Comma.StructuredArrow.Basic)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[]`

err:
```
Application type mismatch: The argument
  x₈.hom
has type
  (x₄, x₅) ⟶ (x₆.prod x₇).obj x₈.right
but is expected to have type
  Type ?u.67
in the application
  @Prod.fst x₈.hom
```

source declaration:
```lean
@[reassoc (attr := simp)]
theorem StructuredArrow.w_prod_fst {X Y : StructuredArrow (S, S') (T.prod T')}
    (f : X ⟶ Y) : X.hom.1 ≫ T.map f.right.1 = Y.hom.1 :=
  congr_arg _root_.Prod.fst (StructuredArrow.w f)
```

stored statement render:
```lean
{x₀ : Type u₁}
  [CategoryTheory.Category x₀] {x₁ : Type u₂} [CategoryTheory.Category x₁] {x₂ : Type u₃}
  [CategoryTheory.Category x₂] {x₃ : Type u₄} [CategoryTheory.Category x₃] (x₄ : x₁) (x₅ : x₃)
  (x₆ : CategoryTheory.Functor x₀ x₁) (x₇ : CategoryTheory.Functor x₂ x₃)
  {x₈ x₉ : CategoryTheory.StructuredArrow (x₄, x₅) (CategoryTheory.Functor.prod x₆ x₇)}
  (x₁₀ : x₈ ⟶ x₉) :
  CategoryTheory.CategoryStruct.comp (Prod.fst (CategoryTheory.StructuredArrow.hom x₈))
      (CategoryTheory.Functor.map x₆ (Prod.fst (CategoryTheory.StructuredArrow.Hom.right x₁₀))) =
    Prod.fst (CategoryTheory.StructuredArrow.hom x₉)
```

stored canonical proof:
```lean
:=
  congr_arg _root_.Prod.fst (StructuredArrow.w x₁₀)
```

## row 52860 `CategoryTheory.coyonedaPairing_map` (Mathlib.CategoryTheory.Yoneda)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `0` tries `[[0, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
Application type mismatch: The argument
  x₃
has type
  x₁ ⟶ x₂
but is expected to have type
  Type ?u.53
in the application
  @Prod.fst x₃
```

source declaration:
```lean
@[simp]
theorem coyonedaPairing_map (P Q : C × (C ⥤ Type v₁)) (α : P ⟶ Q) (β : (coyonedaPairing C).obj P) :
    (coyonedaPairing C).map α β = coyoneda.map α.1.op ≫ β ≫ α.2 :=
  rfl
```

stored statement render:
```lean
(x₀ : Type u₁) [CategoryTheory.Category x₀]
  (x₁ x₂ : x₀ × CategoryTheory.Functor x₀ (Type v₁)) (x₃ : x₁ ⟶ x₂)
  (x₄ : CategoryTheory.Functor.obj (CategoryTheory.coyonedaPairing x₀) x₁) :
  (CategoryTheory.ConcreteCategory.hom
        (CategoryTheory.Functor.map (CategoryTheory.coyonedaPairing x₀) x₃))
      x₄ =
    CategoryTheory.CategoryStruct.comp
      (CategoryTheory.Functor.map CategoryTheory.coyoneda (Quiver.Hom.op (Prod.fst x₃)))
      (CategoryTheory.CategoryStruct.comp x₄ (Prod.snd x₃))
```

stored canonical proof:
```lean
:=
  rfl
```

## row 69896 `DerivedCategory.Plus.Qh_map_bijective_of_isKInjective` (Mathlib.Algebra.Homology.DerivedCategory.Plus)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha_norm` level `1` tries `[[0, 'elab_error'], [1, 'alpha_norm']]` err ``
- renamed: `[]`

err:
```
failed to synthesize instance of type class
  CochainComplex.IsKInjective x₂.obj.as

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
```

source declaration:
```lean
set_option backward.isDefEq.respectTransparency false in
lemma Qh_map_bijective_of_isKInjective (K L : HomotopyCategory.Plus C)
    (_ : CochainComplex.IsKInjective L.1.as) : Function.Bijective (Qh.map : (K ⟶ L) → _) := by
  have := CochainComplex.IsKInjective.Qh_map_bijective K.1 L.1.as
  rw [← Function.Bijective.of_comp_iff _
    ((HomotopyCategory.Plus.fullyFaithfulι C).map_bijective _ _)] at this
  rwa [← Function.Bijective.of_comp_iff' (t.plus.fullyFaithfulι.map_bijective _ _)]
```

stored statement render:
```lean
{x₀ : Type u_1}
  [CategoryTheory.Category.{v_1, u_1} x₀] [CategoryTheory.Abelian.{v_1, u_1} x₀]
  [HasDerivedCategory.{u_2, v_1, u_1} x₀] (x₁ x₂ : HomotopyCategory.Plus.{v_1, u_1} x₀) :
  CochainComplex.IsKInjective
      (CategoryTheory.Quotient.as (r := homotopic x₀ (ComplexShape.up ℤ))
        (CategoryTheory.ObjectProperty.FullSubcategory.obj (P := HomotopyCategory.plus x₀) x₂)) →
    Function.Bijective.{v_1 + 1, u_2 + 1} (α := x₁ ⟶ x₂) (β :=
      Quiver.Hom (V := DerivedCategory.Plus.{u_2, v_1, u_1} x₀)
        (CategoryTheory.Functor.obj DerivedCategory.Plus.Qh x₁)
        (CategoryTheory.Functor.obj DerivedCategory.Plus.Qh x₂))
      (CategoryTheory.Functor.map DerivedCategory.Plus.Qh)
```

stored canonical proof:
```lean
:= by
  have := CochainComplex.IsKInjective.Qh_map_bijective x₁.1 x₂.1.as
  rw [← Function.Bijective.of_comp_iff _
    ((HomotopyCategory.Plus.fullyFaithfulι x₀).map_bijective _ _)] at this
  rwa [← Function.Bijective.of_comp_iff' (t.plus.fullyFaithfulι.map_bijective _ _)]
```

## row 93613 `FunOnFinite.map_id` (Mathlib.LinearAlgebra.Finsupp.Pi)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha` level `1` tries `[[0, 'elab_error'], [1, 'alpha']]` err ``
- renamed: `[['s', 'x₂']]`

err:
```
failed to synthesize instance of type class
  AddCommMonoid x₁

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
```

source declaration:
```lean
variable (M) in
lemma map_id [Finite X] : map (_root_.id : X → X) (M := M) = _root_.id := by
  ext s
  simp [map]
```

stored statement render:
```lean
(x₀ : Type u_5) [AddCommMonoid x₀] {x₁ : Type u_6} [Finite x₁] :
  Eq (α := (x₁ → x₀) → x₁ → x₀) (FunOnFinite.map id) id
```

stored canonical proof:
```lean
:= by
  ext x₂
  simp [map]
```

## row 96631 `GrpCat.SurjectiveOfEpiAuxs.h_apply_infinity` (Mathlib.Algebra.Category.Grp.EpiMono)

- check `elab_error`, raw `elab_error`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[]`

err:
```
Unknown constant `f✝`
```

source declaration:
```lean
theorem h_apply_infinity (x : B) (hx : x ∈ f.hom.range) : (h x) ∞ = ∞ := by
  change ((τ).symm.trans (g x)).trans τ _ = _
  simp only [Equiv.coe_trans, Function.comp_apply]
  rw [τ_symm_apply_infinity, g_apply_fromCoset]
  exact τ_apply_fromCoset' f x hx
```

stored statement render:
```lean
{x₀ x₁ : GrpCat} (x₂ : x₀ ⟶ x₁) (x₃ : ↑x₁)
  (h₀ : x₃ ∈ MonoidHom.range (GrpCat.Hom.hom x₂)) :
  ((GrpCat.SurjectiveOfEpiAuxs.h x₂) x₃) GrpCat.SurjectiveOfEpiAuxs.XWithInfinity.infinity =
    GrpCat.SurjectiveOfEpiAuxs.XWithInfinity.infinity
```

stored canonical proof:
```lean
:= by
  change (((tau x₂)).symm.trans ((g x₂) x₃)).trans (tau x₂) _ = _
  simp only [Equiv.coe_trans, Function.comp_apply]
  rw [τ_symm_apply_infinity, g_apply_fromCoset]
  exact τ_apply_fromCoset' x₂ x₃ h₀
```

## row 125767 `Mathlib.Tactic.Ring.Common.mul_pow_mul` (Mathlib.Tactic.Ring.Common)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `defeq_inst` level `0` tries `[[0, 'defeq_inst']]` err ``
- renamed: `[]`

err:
```
unsolved goals
x₀ : Type u_1
inst✝ : CommSemiring x₀
x₁ x₂ : x₀
x₃ x₄ x₅ : ℕ
x₆ x₇ x₈ : x₀
⊢ x₃ * x₄ = x₅ → x₁ ^ x₄ = x₂ → x₆ ^ x₅ = x₇ → x₇ * x₂ = x₈ → (x₆ ^ x₃) ^ x₄ * x₁ ^ x₄ = x₈
```

source declaration:
```lean
theorem mul_pow_mul {ea₁ b c₁ : ℕ} {xa₁ c₃ d : R} (_ : ea₁ * b = c₁) (_ : a₂ ^ b = c₂)
    (_ : xa₁ ^ c₁ * (nat_lit 1).rawCast = c₃) (_ : c₃ * c₂ = d) :
    (xa₁ ^ ea₁ * a₂ : R) ^ b = d := by
  subst_vars; simp [_root_.mul_pow, pow_mul, Nat.rawCast]
```

stored statement render:
```lean
{x₀ : Type u_1} [CommSemiring x₀] {x₁ x₂ : x₀}
  {x₃ x₄ x₅ : ℕ} {x₆ x₇ x₈ : x₀} :
  x₃ * x₄ = x₅ →
    x₁ ^ x₄ = x₂ → x₆ ^ x₅ * Nat.rawCast 1 = x₇ → x₇ * x₂ = x₈ → (x₆ ^ x₃ * x₁) ^ x₄ = x₈
```

stored canonical proof:
```lean
:= by
  subst_vars; simp [_root_.mul_pow, pow_mul, Nat.rawCast]
```

## row 125960 `Matrix.IsAdjMatrix.compl_inj` (Mathlib.Combinatorics.SimpleGraph.AdjMatrix)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['h', 'h₂'], ['i', 'x₄'], ['j', 'x₅']]`

err:
```
Adaptation notes must be followed by a /-- comment -/
```

source declaration:
```lean
theorem IsAdjMatrix.compl_inj [Zero α] [One α] {A B : Matrix V V α}
    (hA : A.IsAdjMatrix) (hB : B.IsAdjMatrix) : A.compl = B.compl ↔ A = B :=
  ⟨fun h ↦ ext fun i j ↦ by
    #adaptation_note /-- Before https://github.com/leanprover/lean4/pull/13166
    (replacing grind's canonicalizer with a type-directed normalizer), `grind` closed this goal
    without the `simp`. This is probably a problem at Mathlib's end rather than `grind`'s,
    as we are relying on seeing through the definition of `Matrix`, and `of`.
    The original proof was: `grind [of, congr($h i j), compl, IsAdjMatrix]` -/
    simp [compl] at h; grind [congr($h i j), IsAdjMatrix], fun h ↦ h ▸ rfl⟩
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [DecidableEq x₀]
  [DecidableEq x₁] [Zero x₀] [One x₀] {x₂ x₃ : Matrix x₁ x₁ x₀} (h₀ : Matrix.IsAdjMatrix x₂)
  (h₁ : Matrix.IsAdjMatrix x₃) : Matrix.compl x₂ = Matrix.compl x₃ ↔ x₂ = x₃
```

stored canonical proof:
```lean
:=
  ⟨fun h₂ ↦ ext fun x₄ x₅ ↦ by
    #adaptation_note                                                          
                                                                                               
                                                                                          
                                                                             
                                                                              
    simp [compl] at h₂; grind [congr($h₂ x₄ x₅), IsAdjMatrix], fun h₂ ↦ h₂ ▸ rfl⟩
```

## row 143022 `Module.algebraMap_surjective_of_rankAtStalk_le_one` (Mathlib.RingTheory.Flat.Rank)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['P', 'x₃'], ['p', 'x₄'], ['hr', 'h₁']]`

err:
```
failed to synthesize instance of type class
  (p : Ideal x₀) → [inst : p.IsMaximal] → Algebra x₁ (Localization.AtPrime p ⊗[x₀] x₁)

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
```

source declaration:
```lean
attribute [local instance] Algebra.TensorProduct.rightAlgebra in
lemma Module.algebraMap_surjective_of_rankAtStalk_le_one (h : ∀ p, rankAtStalk (R := R) S p ≤ 1) :
    Function.Surjective (algebraMap R S) := by
  apply surjective_of_isLocalization_isMaximal (fun P _ ↦ Localization.AtPrime P)
    (fun P _ ↦ Localization.AtPrime P ⊗[R] S)
  intro p _
  by_cases hr : Module.rankAtStalk S ⟨p, inferInstance⟩ = 0
  · have : Subsingleton (Localization.AtPrime p ⊗[R] S) := by
      apply Module.subsingleton_of_rank_zero (R := Localization.AtPrime p)
      simp [← finrank_eq_rank, ← rankAtStalk_eq_finrank_tensorProduct ⟨p, inferInstance⟩, hr]
    exact Function.surjective_to_subsingleton _
  · refine (Free.bijective_algebraMap_of_finrank_eq_one ?_).2
    grind [rankAtStalk_eq_finrank_tensorProduct ⟨p, inferInstance⟩]
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2}
  [CommRing x₀] [CommRing x₁] [Algebra x₀ x₁] [Module.Flat x₀ x₁] [Module.Finite x₀ x₁]
  (h₀ : ∀ (x₂ : PrimeSpectrum x₀), Module.rankAtStalk x₁ x₂ ≤ 1) :
  Function.Surjective ⇑(Algebra.algebraMap x₀ x₁)
```

stored canonical proof:
```lean
:= by
  apply surjective_of_isLocalization_isMaximal (fun x₃ _ ↦ Localization.AtPrime x₃)
    (fun x₃ _ ↦ Localization.AtPrime x₃ ⊗[x₀] x₁)
  intro x₄ _
  by_cases h₁ : Module.rankAtStalk x₁ ⟨x₄, inferInstance⟩ = 0
  · have : Subsingleton (Localization.AtPrime x₄ ⊗[x₀] x₁) := by
      apply Module.subsingleton_of_rank_zero (R := Localization.AtPrime x₄)
      simp [← finrank_eq_rank, ← rankAtStalk_eq_finrank_tensorProduct ⟨x₄, inferInstance⟩, h₁]
    exact Function.surjective_to_subsingleton _
  · refine (Free.bijective_algebraMap_of_finrank_eq_one ?_).2
    grind [rankAtStalk_eq_finrank_tensorProduct ⟨x₄, inferInstance⟩]
```

## row 143696 `ModuleCat.hasProjectiveDimensionLE_iff_forall_maximalSpectrum` (Mathlib.RingTheory.LocalProperties.ProjectiveDimension)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha_univ` level `0` tries `[[0, 'alpha_univ']]` err ``
- renamed: `[['h', 'h₀'], ['p', 'x₄'], ['hp', 'h₁'], ['ih', 'h₂'], ['P', 'x₅'], ['f', 'x₆'], ['surjf', 'h₃'], ['S', 'x₇'], ['S_exact', 'h₄'], ['proj', 'h₅'], ['Sp', 'x₈'], ['Sp_exact', 'h₆'], ['projp', 'h₇']]`

err:
```
failed to synthesize instance of type class
  Small.{v, u} (x₀ × ↥x₄.asIdeal.primeCompl)

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
```

source declaration:
```lean
lemma hasProjectiveDimensionLE_iff_forall_maximalSpectrum (n : ℕ) [Small.{v} R]
    [IsNoetherianRing R] (M : ModuleCat.{v} R) [Module.Finite R M] : HasProjectiveDimensionLE M n ↔
    ∀ (m : MaximalSpectrum R), HasProjectiveDimensionLE (M.localizedModule m.1.primeCompl) n := by
  induction n generalizing M with
  | zero =>
    simp only [HasProjectiveDimensionLE, zero_add, ← projective_iff_hasProjectiveDimensionLT_one]
    refine ⟨fun h p ↦ ?_, fun h ↦ ?_⟩
    · let : Small.{v} (Localization p.asIdeal.primeCompl) :=
        small_of_surjective Localization.mkHom_surjective
      rw [← IsProjective.iff_projective]
      exact Module.projective_of_isLocalizedModule p.1.primeCompl
        (M.localizedModuleMkLinearMap p.1.primeCompl)
    · rw [← IsProjective.iff_projective]
      have : Module.FinitePresentation R M := Module.finitePresentation_of_finite R M
      apply Module.projective_of_localization_maximal (fun p hp ↦ ?_)
      have : Module.Projective (Localization.AtPrime p) (M.localizedModule p.primeCompl) := by
        let : Small.{v} (Localization.AtPrime p) :=
          small_of_surjective Localization.mkHom_surjective
        simpa [IsProjective.iff_projective] using h ⟨p, hp⟩
      exact Module.Projective.of_equiv (LinearEquiv.extendScalarsOfIsLocalization p.primeCompl
        (Localization.AtPrime p) (IsLocalizedModule.linearEquiv p.primeCompl
        (M.localizedModuleMkLinearMap p.primeCompl)
        (LocalizedModule.mkLinearMap p.primeCompl M)))
  | succ n ih =>
    rcases Module.exists_finite_presentation R M with ⟨P, _, _, _, _, f, surjf⟩
    let S := f.shortComplexKer
    have S_exact := LinearMap.shortExact_shortComplexKer surjf
    have proj := ModuleCat.projective_of_categoryTheory_projective S.X₂
    let Sp (p : MaximalSpectrum R) := S.map (ModuleCat.localizedModuleFunctor p.1.primeCompl)
    have Sp_exact (p : MaximalSpectrum R) : (Sp p).ShortExact :=
      S_exact.map_of_exact (ModuleCat.localizedModuleFunctor p.asIdeal.primeCompl)
    specialize ih (ModuleCat.of R (LinearMap.ker f))
    have projp (p : MaximalSpectrum R) : Projective (Sp p).X₂ :=
      (ModuleCat.localizedModuleFunctor.{v} p.1.primeCompl).projective_obj_of_projective proj
    simp only [HasProjectiveDimensionLE] at ih ⊢
    rw [S_exact.hasProjectiveDimensionLT_X₃_iff n proj, ih]
    exact (forall_congr' (fun p ↦ (Sp_exact p).hasProjectiveDimensionLT_X₃_iff n (projp p))).symm
```

stored statement render:
```lean
{x₀ : Type u} [CommRing x₀]
  (x₁ : ℕ) [Small x₀] [IsNoetherianRing x₀] (x₂ : ModuleCat x₀) [Module.Finite x₀ ↑x₂] :
  CategoryTheory.HasProjectiveDimensionLE x₂ x₁ ↔
    ∀ (x₃ : MaximalSpectrum x₀),
      CategoryTheory.HasProjectiveDimensionLE
        (ModuleCat.localizedModule x₂ (Ideal.primeCompl (MaximalSpectrum.asIdeal x₃))) x₁
```

stored canonical proof:
```lean
:= by
  induction x₁ generalizing x₂ with
  | zero =>
    simp only [HasProjectiveDimensionLE, zero_add, ← projective_iff_hasProjectiveDimensionLT_one]
    refine ⟨fun h₀ x₄ ↦ ?_, fun h₀ ↦ ?_⟩
    · let : Small.{v} (Localization x₄.asIdeal.primeCompl) :=
        small_of_surjective Localization.mkHom_surjective
      rw [← IsProjective.iff_projective]
      exact Module.projective_of_isLocalizedModule x₄.1.primeCompl
        (x₂.localizedModuleMkLinearMap x₄.1.primeCompl)
    · rw [← IsProjective.iff_projective]
      have : Module.FinitePresentation x₀ x₂ := Module.finitePresentation_of_finite x₀ x₂
      apply Module.projective_of_localization_maximal (fun x₄ h₁ ↦ ?_)
      have : Module.Projective (Localization.AtPrime x₄) (x₂.localizedModule x₄.primeCompl) := by
        let : Small.{v} (Localization.AtPrime x₄) :=
          small_of_surjective Localization.mkHom_surjective
        simpa [IsProjective.iff_projective] using h₀ ⟨x₄, h₁⟩
      exact Module.Projective.of_equiv (LinearEquiv.extendScalarsOfIsLocalization x₄.primeCompl
        (Localization.AtPrime x₄) (IsLocalizedModule.linearEquiv x₄.primeCompl
        (x₂.localizedModuleMkLinearMap x₄.primeCompl)
        (LocalizedModule.mkLinearMap x₄.primeCompl x₂)))
  | succ x₁ h₂ =>
    rcases Module.exists_finite_presentation x₀ x₂ with ⟨x₅, _, _, _, _, x₆, h₃⟩
    let x₇ := x₆.shortComplexKer
    have h₄ := LinearMap.shortExact_shortComplexKer h₃
    have h₅ := ModuleCat.projective_of_categoryTheory_projective x₇.X₂
    
```

## row 166220 `PiTensorProduct.norm_eval_le_injectiveSeminorm` (Mathlib.Analysis.Normed.Module.PiTensorProduct.InjectiveSeminorm)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha_norm` level `0` tries `[[0, 'alpha_norm']]` err ``
- renamed: `[['G', 'x₉'], ['i', 'x₁₀'], ["G'", 'x₁₁'], ['e', 'x₁₂'], ["f'₀", 'x₁₃'], ["hf'₀", 'h₀'], ["f'", 'x₁₄'], ['hnorm', 'h₁'], ['heq', 'h₂'], ['hx', 'h₃'], ['hy', 'h₄'], ['h', 'h₅'], ['hle', 'h₆']]`

err:
```
synthesized type class instance is not definitionally equal to expression inferred by typing rules, synthesized
  QuotientModule.Quotient.topologicalSpace (lift x₆.toMultilinearMap).ker
inferred
  PseudoMetricSpace.toUniformSpace.toTopologicalSpace
```

source declaration:
```lean
set_option backward.isDefEq.respectTransparency false in
attribute [-instance] instSeminormedAddCommGroup in
@[deprecated
  "`injectiveSeminorm` is deprecated in favor of the extensionally equal `projectiveSeminorm`"
  (since := "2026-06-10")]
theorem norm_eval_le_injectiveSeminorm (f : ContinuousMultilinearMap 𝕜 E F) (x : ⨂[𝕜] i, E i) :
    ‖lift f.toMultilinearMap x‖ ≤ ‖f‖ * injectiveSeminorm x := by
    /- If `F` were in `Type (max uι u𝕜 uE)` (which is the type of `⨂[𝕜] i, E i`), then the
    property that we want to prove would hold by definition of `injectiveSeminorm`. This is
    not necessarily true, but we will show that there exists a normed vector space `G` in
    `Type (max uι u𝕜 uE)` and an injective isometry from `G` to `F` such that `f` factors
    through a continuous multilinear map `f'` from `E = Π i, E i` to `G`, to which we can apply
    the definition of `injectiveSeminorm`. The desired inequality for `f` then follows
    immediately.
    The idea is very simple: the multilinear map `f` corresponds by `PiTensorProduct.lift`
    to a linear map from `⨂[𝕜] i, E i` to `F`, say `l`. We want to take `G` to be the image of
    `l`, with the norm induced from that of `F`; to make sure that we are in the correct universe,
    it is actually more convenient to take `G` equal to the coimage of `l` (i.e. the quotient
    of `⨂[𝕜] i, E i` by the kernel of `l`), which is canonically isomorphic to its image by
    `LinearMap.quotKerEquivRange`. -/
  set G := (⨂[𝕜] i, E i) ⧸ LinearMap.ker (lift f.toMultilinearMap)
  set G' := LinearMap.range (lift f.toMultilinearMap)
  set e := LinearMap.quotKerEquivRange (lift f.toMultilinearMap)
  let := SeminormedAddCommGroup.induced G G' e
  let := NormedSpace.induced 𝕜 G G' e
  set f'₀ := lift.symm (e.symm.toLinearMap ∘ₗ LinearMap.rangeRestrict (lift f.toMultilinearMap))
  have hf'₀ : ∀ (x : Π (i : ι), E i), ‖f'₀ x‖ ≤ ‖f‖ * ∏ i, ‖x i‖ := fun x ↦ by
    change ‖e (f'₀ x)‖ ≤ _
    simp only [lift_symm, LinearMap.compMultilinearMap_apply, LinearMap.coe_comp,
        LinearEquiv.coe_coe, Function.comp_apply, LinearEquiv.apply_symm_apply, Submodule.coe_norm,
        LinearMap.codRestrict_apply, lift.tprod, ContinuousMultilinearMap.coe_coe, e, f'₀]
    exact f.le_opNorm x
  set f' := MultilinearMap.mkContinuous f'₀ ‖f‖ hf'₀
  have hnorm : ‖f'‖ ≤ ‖f‖ := (f'.opNorm_le_iff (norm_nonneg f)).mpr hf'₀
  have heq : e (lift f'.toMultilinearMap x) = lift f.toMultilinearMap x := by
    induction x using PiTensorProduct.induction
```

stored statement render:
```lean
{x₀ : Type uι} [Fintype x₀]
  {x₁ : Type u𝕜} [NontriviallyNormedField x₁] {x₂ : x₀ → Type uE}
  [(x₃ : x₀) → SeminormedAddCommGroup (x₂ x₃)] [(x₄ : x₀) → NormedSpace x₁ (x₂ x₄)] {x₅ : Type u_1}
  [SeminormedAddCommGroup x₅] [NormedSpace x₁ x₅] (x₆ : ContinuousMultilinearMap x₁ x₂ x₅)
  (x₇ : ⨂[x₁] (x₈ : x₀), x₂ x₈) :
  ‖(PiTensorProduct.lift (ContinuousMultilinearMap.toMultilinearMap x₆)) x₇‖ ≤
    ‖x₆‖ * PiTensorProduct.injectiveSeminorm x₇
```

stored canonical proof:
```lean
:= by
                                                                                          
                                                                                           
                                                                                         
                                                                                         
                                                                                               
                                                                                      
                
                                                                                          
                                                                                              
                                                                                                  
                                                                                             
                                                                                           
                                     
  set x₉ := (⨂[x₁] x₁₀, x₂ x₁₀) ⧸ LinearMap.ker (lift x₆.toMultilinearMap)
  set x₁₁ := LinearMap.range (lift x₆.toMultilinearMap)
  set x₁₂ := LinearMap.quotKerEquivRange (lift x₆.toMultilinearMap)
  let := SeminormedAddCommGroup.induced x₉ x₁₁ x₁₂
  let := NormedSpace.induced x₁ x₉ x₁₁ x₁₂
  set x₁₃ := lift.symm (x₁₂.symm.toLinearMap ∘ₗ LinearMap.rangeRestrict (lift x₆.toMultilinearMap))
  have h₀ : ∀ (x₇ : Π (x₁₀ : 
```

## row 168521 `Polynomial.hasseDeriv_coeff` (Mathlib.Algebra.Polynomial.HasseDeriv)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['i', 'x₄'], ['_hi', 'h₀'], ['hink', 'h₁'], ['hik', 'h₂'], ['h', 'h₃']]`

err:
```
Adaptation notes must be followed by a /-- comment -/
```

source declaration:
```lean
theorem hasseDeriv_coeff (n : ℕ) :
    (hasseDeriv k f).coeff n = (n + k).choose k * f.coeff (n + k) := by
  rw [hasseDeriv_apply, coeff_sum, sum_def, Finset.sum_eq_single (n + k), coeff_monomial]
  · simp
  · #adaptation_note
    /-- Prior to nightly-2025-08-14, this was working as
    `grind [coeff_monomial, Nat.choose_eq_zero_of_lt, Nat.cast_zero, zero_mul]` -/
    intro i _hi hink
    rw [coeff_monomial]
    by_cases hik : i < k
    · simp only [Nat.choose_eq_zero_of_lt hik, ite_self, Nat.cast_zero, zero_mul]
    · grind
  · intro h
    simp only [notMem_support_iff.mp h, monomial_zero_right, mul_zero, coeff_zero]
```

stored statement render:
```lean
{x₀ : Type u_1} [Semiring x₀] (x₁ : ℕ) (x₂ : Polynomial x₀)
  (x₃ : ℕ) :
  Polynomial.coeff ((Polynomial.hasseDeriv x₁) x₂) x₃ =
    ↑(Nat.choose (x₃ + x₁) x₁) * Polynomial.coeff x₂ (x₃ + x₁)
```

stored canonical proof:
```lean
:= by
  rw [hasseDeriv_apply, coeff_sum, sum_def, Finset.sum_eq_single (x₃ + x₁), coeff_monomial]
  · simp
  · #adaptation_note
                                                        
                                                                                  
    intro x₄ h₀ h₁
    rw [coeff_monomial]
    by_cases h₂ : x₄ < x₁
    · simp only [Nat.choose_eq_zero_of_lt h₂, ite_self, Nat.cast_zero, zero_mul]
    · grind
  · intro h₃
    simp only [notMem_support_iff.mp h₃, monomial_zero_right, mul_zero, coeff_zero]
```

## row 185475 `RootPairing.ext` (Mathlib.LinearAlgebra.RootSystem.Basic)

- check `elab_error`, raw `elab_error`, tags `[]`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['hp', 'h₃'], ["hc'", 'h₄'], ['i', 'x₆'], ['j', 'x₇'], ['p₁', 'x₈'], ['p₂', 'x₉']]`

err:
```
Adaptation notes must be followed by a /-- comment -/
```

source declaration:
```lean
/-- In characteristic zero if there is no torsion, the correspondence between roots and coroots is
unique.

Formally, the point is that the hypothesis `hc` depends only on the range of the coroot mappings. -/
@[ext]
protected lemma ext [CharZero R] [IsDomain R] [IsTorsionFree R M]
    {P₁ P₂ : RootPairing ι R M N}
    (he : P₁.toLinearMap = P₂.toLinearMap)
    (hr : P₁.root = P₂.root)
    (hc : range P₁.coroot = range P₂.coroot) :
    P₁ = P₂ := by
  have hp (hc' : P₁.coroot = P₂.coroot) : P₁.reflectionPerm = P₂.reflectionPerm := by
    ext i j
    refine P₁.root.injective ?_
    conv_rhs => rw [hr]
    simp only [root_reflectionPerm, reflection_apply, coroot']
    simp only [hr, he, hc']
  suffices P₁.coroot = P₂.coroot by
    obtain ⟨p₁⟩ := P₁; obtain ⟨p₂⟩ := P₂
    #adaptation_note /-- Before https://github.com/leanprover/lean4/pull/13166
    (replacing grind's canonicalizer with a type-directed normalizer), `grind` closed this goal.
    It is not yet clear whether this is due to defeq abuse in Mathlib or a problem in the new
    canonicalizer; a minimization would help. The original proof was: `grind` -/
    simp_all
  have : IsAddTorsionFree M := .of_isTorsionFree R M
  ext i
  apply P₁.injOn_dualMap_subtype_span_root_coroot (mem_range_self i) (hc ▸ mem_range_self i)
  simp only [LinearMap.coe_comp, comp_apply]
  apply Dual.eq_of_preReflection_mapsTo' (finite_range P₁.root)
  · exact Submodule.subset_span (mem_range_self i)
  · exact P₁.coroot_root_two i
  · exact P₁.mapsTo_reflection_root i
  · exact hr ▸ he ▸ P₂.coroot_root_two i
  · exact hr ▸ he ▸ P₂.mapsTo_reflection_root i
```

stored statement render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3} {x₃ : Type u_4}
  [CommRing x₁] [AddCommGroup x₂] [Module x₁ x₂] [AddCommGroup x₃] [Module x₁ x₃] [Finite x₀]
  [CharZero x₁] [IsDomain x₁] [Module.IsTorsionFree x₁ x₂] {x₄ x₅ : RootPairing x₀ x₁ x₂ x₃}
  (h₀ : RootPairing.toLinearMap x₄ = RootPairing.toLinearMap x₅)
  (h₁ : RootPairing.root x₄ = RootPairing.root x₅)
  (h₂ : Set.range ⇑(RootPairing.coroot x₄) = Set.range ⇑(RootPairing.coroot x₅)) : x₄ = x₅
```

stored canonical proof:
```lean
:= by
  have h₃ (h₄ : x₄.coroot = x₅.coroot) : x₄.reflectionPerm = x₅.reflectionPerm := by
    ext x₆ x₇
    refine x₄.root.injective ?_
    conv_rhs => rw [h₁]
    simp only [root_reflectionPerm, reflection_apply, coroot']
    simp only [h₁, h₀, h₄]
  suffices x₄.coroot = x₅.coroot by
    obtain ⟨x₈⟩ := x₄; obtain ⟨x₉⟩ := x₅
    #adaptation_note                                                          
                                                                                                
                                                                                             
                                                                                
    simp_all
  have : IsAddTorsionFree x₂ := .of_isTorsionFree x₁ x₂
  ext x₆
  apply x₄.injOn_dualMap_subtype_span_root_coroot (mem_range_self x₆) (h₂ ▸ mem_range_self x₆)
  simp only [LinearMap.coe_comp, comp_apply]
  apply Dual.eq_of_preReflection_mapsTo' (finite_range x₄.root)
  · exact Submodule.subset_span (mem_range_self x₆)
  · exact x₄.coroot_root_two x₆
  · exact x₄.mapsTo_reflection_root x₆
  · exact h₁ ▸ h₀ ▸ x₅.coroot_root_two x₆
  · exact h₁ ▸ h₀ ▸ x₅.mapsTo_reflection_root x₆
```

## row 224207 `_private.Mathlib.NumberTheory.Padics.Hensel.0.newton_seq_dist_to_a` (Mathlib.NumberTheory.Padics.Hensel)

- check `elab_error`, raw `elab_error`, tags `['uses_local_notation', 'self_recursive']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[['_h', 'h₂'], ['k', 'x₅'], ['hlt', 'h₃'], ["hne'", 'h₄']]`

err:
```
Application type mismatch: The argument
  succ_pos ?m.410
has type
  0 < succ ?m.410
but is expected to have type
  (Polynomial.aeval ?m.402) ?m.401 ≠ 0
in the application
  newton_seq_dist_to_a ?m.409 (succ_pos ?m.410)
```

source declaration:
```lean
set_option backward.isDefEq.respectTransparency false in
private theorem newton_seq_dist_to_a :
    ∀ n : ℕ, 0 < n → ‖newton_seq n - a‖ = ‖F.aeval a‖ / ‖F.derivative.aeval a‖
  | 1, _h => by simp [sub_eq_add_neg, add_assoc, newton_seq_gen, newton_seq_aux, ih_n]
  | k + 2, _h =>
    have hlt : ‖newton_seq (k + 2) - newton_seq (k + 1)‖ < ‖newton_seq (k + 1) - a‖ := by
      rw [newton_seq_dist_to_a (k + 1) (succ_pos _)]; apply newton_seq_succ_dist_weak
      assumption
    have hne' : ‖newton_seq (k + 2) - newton_seq (k + 1)‖ ≠ ‖newton_seq (k + 1) - a‖ := ne_of_lt hlt
    calc
      ‖newton_seq (k + 2) - a‖ =
          ‖newton_seq (k + 2) - newton_seq (k + 1) + (newton_seq (k + 1) - a)‖ := by
        rw [← sub_add_sub_cancel]
      _ = max ‖newton_seq (k + 2) - newton_seq (k + 1)‖ ‖newton_seq (k + 1) - a‖ :=
        (PadicInt.norm_add_eq_max_of_ne hne')
      _ = ‖newton_seq (k + 1) - a‖ := max_eq_right_of_lt hlt
      _ = ‖Polynomial.aeval a F‖ / ‖Polynomial.aeval a (Polynomial.derivative F)‖ :=
        newton_seq_dist_to_a (k + 1) (succ_pos _)
```

stored statement render:
```lean
{x₀ : ℕ} [Fact (Nat.Prime x₀)] {x₁ : Type u_1} [CommSemiring x₁]
  [Algebra x₁ ℤ_[x₀]] {x₂ : Polynomial x₁} {x₃ : ℤ_[x₀]}
  (h₀ : ‖(Polynomial.aeval x₃) x₂‖ < ‖(Polynomial.aeval x₃) (Polynomial.derivative x₂)‖ ^ 2)
  (h₁ : (Polynomial.aeval x₃) x₂ ≠ 0) :
  ∀ (x₄ : ℕ),
    0 < x₄ →
      ‖newton_seq_gen h₀ x₄ - x₃‖ =
        ‖(Polynomial.aeval x₃) x₂‖ / ‖(Polynomial.aeval x₃) (Polynomial.derivative x₂)‖
```

stored canonical proof:
```lean
| 1, h₂ => by simp [sub_eq_add_neg, add_assoc, newton_seq_gen, newton_seq_aux, ih_n]
  | x₅ + 2, h₂ =>
    have h₃ : ‖(newton_seq_gen h₀) (x₅ + 2) - (newton_seq_gen h₀) (x₅ + 1)‖ < ‖(newton_seq_gen h₀) (x₅ + 1) - x₃‖ := by
      rw [newton_seq_dist_to_a (x₅ + 1) (succ_pos _)]; apply newton_seq_succ_dist_weak
      assumption
    have h₄ : ‖(newton_seq_gen h₀) (x₅ + 2) - (newton_seq_gen h₀) (x₅ + 1)‖ ≠ ‖(newton_seq_gen h₀) (x₅ + 1) - x₃‖ := ne_of_lt h₃
    calc
      ‖(newton_seq_gen h₀) (x₅ + 2) - x₃‖ =
          ‖(newton_seq_gen h₀) (x₅ + 2) - (newton_seq_gen h₀) (x₅ + 1) + ((newton_seq_gen h₀) (x₅ + 1) - x₃)‖ := by
        rw [← sub_add_sub_cancel]
      _ = max ‖(newton_seq_gen h₀) (x₅ + 2) - (newton_seq_gen h₀) (x₅ + 1)‖ ‖(newton_seq_gen h₀) (x₅ + 1) - x₃‖ :=
        (PadicInt.norm_add_eq_max_of_ne h₄)
      _ = ‖(newton_seq_gen h₀) (x₅ + 1) - x₃‖ := max_eq_right_of_lt h₃
      _ = ‖Polynomial.aeval x₃ x₂‖ / ‖Polynomial.aeval x₃ (Polynomial.derivative x₂)‖ :=
        newton_seq_dist_to_a (x₅ + 1) (succ_pos _)
```

## row 250195 `spectrum.scalar_eq` (Mathlib.Algebra.Algebra.Spectrum.Basic)

- check `elab_error`, raw `elab_error`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `alpha` level `0` tries `[[0, 'alpha']]` err ``
- renamed: `[]`

err:
```
Invalid rewrite argument: The pattern to be substituted is a metavariable (`?m.20`) in this equality
  ?m.20 = ?m.20 + 0
```

source declaration:
```lean
@[simp]
theorem scalar_eq [Nontrivial A] (k : 𝕜) : σ (↑ₐ k) = {k} := by
  rw [← add_zero (↑ₐ k), ← singleton_add_eq, zero_eq, Set.singleton_add_singleton, add_zero]
```

stored statement render:
```lean
{x₀ : Type u} {x₁ : Type v} [Field x₀] [Ring x₁] [Algebra x₀ x₁]
  [Nontrivial x₁] (x₂ : x₀) : spectrum x₀ ((Algebra.algebraMap x₀ x₁) x₂) = {x₂}
```

stored canonical proof:
```lean
:= by
  rw [← add_zero ((algebraMap R x₁) x₂), ← singleton_add_eq, zero_eq, Set.singleton_add_singleton, add_zero]
```

