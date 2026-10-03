
## [0] sig c=1332 `Action.mkIso_hom_hom` L1 (Mathlib.CategoryTheory.Action.Basic)
hidden non-instance: [('Action.mkIso._auto_1', 'definition'), ('CategoryTheory.End', 'definition'), ('DFunLike.coe', 'projection'), ('MonoidHom', 'inductive'), ('autoParam', 'definition')]
render:
```lean
{x₀ : Type u_1} [CategoryTheory.Category.{v_1, u_1} x₀]
  {x₁ : Type u_2} [Monoid x₁] {x₂ x₃ : Action.{v_1, u_1, u_2} x₀ x₁}
  (x₄ : Action.V x₂ ≅ Action.V x₃)
  (h₀ :
    ∀ (x₅ : x₁),
      Eq.{v_1 + 1} (α := Action.V x₂ ⟶ Action.V x₃)
        ((Action.ρ x₂) x₅ ≫ CategoryTheory.Iso.hom x₄ : Action.V x₂ ⟶ Action.V x₃)
        (CategoryTheory.Iso.hom x₄ ≫ (Action.ρ x₃) x₅ : Action.V x₂ ⟶ Action.V x₃) := by
    cat_disch) :
  Action.Hom.hom (CategoryTheory.Iso.hom (Action.mkIso x₄ h₀)) = CategoryTheory.Iso.hom x₄
```

## [1] sig c=5396 `AddEquiv.toMultiplicative_symm_apply_symm_apply` L0 (Mathlib.Algebra.Group.Equiv.TypeTags)
hidden non-instance: [('AddEquiv', 'inductive'), ('AddMonoidHom', 'inductive'), ('DFunLike.coe', 'projection'), ('Equiv', 'inductive'), ('MonoidHom', 'inductive')]
render:
```lean
{x₀ : Type u_2} {x₁ : Type u_3}
  [AddZeroClass x₀] [AddZeroClass x₁] (x₂ : Multiplicative x₀ ≃* Multiplicative x₁) (x₃ : x₁) :
  (AddEquiv.symm ((Equiv.symm AddEquiv.toMultiplicative) x₂)) x₃ =
    ((Equiv.symm AddMonoidHom.toMultiplicative) (MulEquiv.toMonoidHom (MulEquiv.symm x₂))) x₃
```

## [2] sig c=22571 `AffineMap.prodMap_linear` L0 (Mathlib.LinearAlgebra.AffineSpace.AffineMap)
hidden non-instance: [('LinearMap', 'inductive'), ('Prod', 'inductive'), ('RingHom.id', 'definition')]
render:
```lean
{x₀ : Type u_1}
  {x₁ : Type u_2} {x₂ : Type u_3} {x₃ : Type u_4} {x₄ : Type u_5} {x₅ : Type u_6} {x₆ : Type u_7}
  {x₇ : Type u_8} {x₈ : Type u_9} [Ring x₀] [AddCommGroup x₁] [Module x₀ x₁] [AffineSpace x₁ x₂]
  [AddCommGroup x₃] [Module x₀ x₃] [AffineSpace x₃ x₄] [AddCommGroup x₅] [Module x₀ x₅]
  [AffineSpace x₅ x₆] [AddCommGroup x₇] [Module x₀ x₇] [AffineSpace x₇ x₈] (x₉ : x₂ →ᵃ[x₀] x₄)
  (x₁₀ : x₆ →ᵃ[x₀] x₈) :
  AffineMap.linear (AffineMap.prodMap x₉ x₁₀) =
    LinearMap.prodMap (AffineMap.linear x₉) (AffineMap.linear x₁₀)
```

## [3] sig c=34679 `AlgebraicGeometry.SheafedSpace.IsOpenImmersion.ofRestrict` L1 (Mathlib.Geometry.RingedSpace.OpenImmersion)
hidden non-instance: [('AlgebraicGeometry.PresheafedSpace.carrier', 'projection'), ('AlgebraicGeometry.SheafedSpace.restrict', 'definition'), ('DFunLike.coe', 'projection')]
render:
```lean
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] {x₁ : TopCat.{w}}
  (x₂ : AlgebraicGeometry.SheafedSpace.{u, v, w} x₀)
  {x₃ : x₁ ⟶ ↑(AlgebraicGeometry.SheafedSpace.toPresheafedSpace x₂)}
  (h₀ :
    Topology.IsOpenEmbedding (X := ↑x₁) (Y :=
      ↑↑(AlgebraicGeometry.SheafedSpace.toPresheafedSpace x₂))
      ⇑(CategoryTheory.ConcreteCategory.hom (FC := fun (x_scmdb0 x_scmdb1 : TopCat.{w}) ↦
          C(↑x_scmdb0, ↑x_scmdb1)) (CC := TopCat.carrier) x₃)) :
  AlgebraicGeometry.SheafedSpace.IsOpenImmersion (AlgebraicGeometry.SheafedSpace.ofRestrict x₂ h₀)
```

## [4] sig c=66035 `CategoryTheory.Comma.mapLeft_obj_hom` L1 (Mathlib.CategoryTheory.Comma.Basic)
hidden non-instance: [('CategoryTheory.Comma.right', 'projection')]
render:
```lean
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type u₂} [CategoryTheory.Category.{v₂, u₂} x₁]
  {x₂ : Type u₃} [CategoryTheory.Category.{v₃, u₃} x₂]
  (x₃ : CategoryTheory.Functor.{v₂, v₃, u₂, u₃} x₁ x₂)
  {x₄ x₅ : CategoryTheory.Functor.{v₁, v₃, u₁, u₃} x₀ x₂} (x₆ : x₄ ⟶ x₅)
  (x₇ : CategoryTheory.Comma x₅ x₃) :
  CategoryTheory.Comma.hom (CategoryTheory.Functor.obj (CategoryTheory.Comma.mapLeft x₃ x₆) x₇) =
    CategoryTheory.CategoryStruct.comp
      (CategoryTheory.NatTrans.app x₆ (CategoryTheory.Comma.left x₇)) (CategoryTheory.Comma.hom x₇)
```

## [5] sig c=68659 `CategoryTheory.CreatesColimitsOfShape.mk.noConfusion` L6 (Mathlib.CategoryTheory.Limits.Creates)
hidden non-instance: []
render:
```lean
{x₀ : Type u₁}
  {x₁ : CategoryTheory.Category.{v₁, u₁} x₀} {x₂ : Type u₂}
  {x₃ : CategoryTheory.Category.{v₂, u₂} x₂} {x₄ : Type w} {x₅ : CategoryTheory.Category.{w', w} x₄}
  {x₆ : @CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ x₁ x₂ x₃} {x₇ : Sort u}
  {x₈ x₁₀ :
    autoParam.{max
          (max
              (max
                  (max (max (max (max (max (u₁ + 1) (w + 1)) (v₁ + 1)) (w' + 1)) (u₂ + 1)) (u₁ + 1))
                  (v₂ + 1))
              (v₁ + 1))
          (w + 1)}
      ({x₁₁ : @CategoryTheory.Functor.{w', v₁, w, u₁} x₄ x₅ x₀ x₁} →
        @CategoryTheory.CreatesColimit.{w', w, v₁, v₂, u₁, u₂} x₀ x₁ x₂ x₃ x₄ x₅ x₁₁ x₆)
      CategoryTheory.CreatesColimitsOfShape.CreatesColimit._autoParam}
  (h₀ :
    @Eq.{max (max (max (max (max (u₁ + 1) (u₂ + 1)) (v₁ + 1)) (v₂ + 1)) (w + 1)) (w' + 1)}
      (@CategoryTheory.CreatesColimitsOfShape.{w', w, v₁, v₂, u₁, u₂} x₀ x₁ x₂ x₃ x₄ x₅ x₆)
      (@CategoryTheory.CreatesColimitsOfShape.mk.{w', w, v₁, v₂, u₁, u₂} x₀ x₁ x₂ x₃ x₄ x₅ x₆ x₈)
      (@CategoryTheory.CreatesColimitsOfShape.mk.{w', w, v₁, v₂, u₁, u₂} x₀ x₁ x₂ x₃ x₄ x₅ x₆ x₁₀))
  (x₁₂ :
    @HEq.{max
              (max
                  (max
                      (max (max (max (max (max (u₁ + 1) (w + 1)) (v₁ + 1)) (w' + 1)) (u₂ + 1))
                          (u₁ + 1))
                      (v₂ + 1))
                  (v₁ + 1))
              (w + 1)}
        (autoParam.{max
              (max
                  (max
                      (max (max (max (max (max (u₁ + 1) (w + 1)) (v₁ + 1)) (w' + 1)) (u₂ + 1))
                          (u₁ + 1))
                      (v₂ + 1))
                  (v₁ + 1))
              (w + 1)}
          ({x_scmdb0 : @CategoryTheory.Functor.{w', v₁, w, u₁} x₄ x₅ x₀ x₁} →
            @CategoryTheory.CreatesColimit.{w', w, v₁, v₂, u₁, u₂} x₀ x₁ x₂ x₃ x₄ x₅ x_scmdb0 x₆)
          CategoryTheory.CreatesColimitsOfShape.CreatesColimit._autoParam)
        x₈
        (autoParam.{max
              (max
                  (max
      
```

## [6] sig c=70040 `CategoryTheory.Equalizer.Presieve.Arrows.FirstObj.ext_iff` L1 (Mathlib.CategoryTheory.Sites.EqualizerSheafCondition)
hidden non-instance: [('CategoryTheory.Equalizer.Presieve.Arrows.FirstObj._proof_1', 'premise'), ('CategoryTheory.Limits.piObj', 'definition'), ('DFunLike.coe', 'projection')]
render:
```lean
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] {x₁ : CategoryTheory.Functor.{v, w, u, w + 1} x₀ᵒᵖ (Type w)}
  {x₂ : Type t} [Small x₂] {x₃ : x₂ → x₀}
  {x₄ x₅ : CategoryTheory.Equalizer.Presieve.Arrows.FirstObj x₁ x₃} :
  x₄ = x₅ ↔
    ∀ (x₆ : x₂),
      Eq (α :=
        (fun (x_scmdb0 : Type w) ↦ x_scmdb0) (CategoryTheory.Functor.obj x₁ (Opposite.op (x₃ x₆))))
        ((CategoryTheory.ConcreteCategory.hom (FC := TypeCat.Fun)
              (CategoryTheory.Limits.Pi.π
                (fun (x₇ : x₂) ↦ CategoryTheory.Functor.obj x₁ (Opposite.op (x₃ x₇))) x₆))
            x₄ :
          (fun (x_scmdb0 : Type w) ↦ x_scmdb0)
            (CategoryTheory.Functor.obj x₁ (Opposite.op (x₃ x₆))))
        ((CategoryTheory.ConcreteCategory.hom (FC := TypeCat.Fun)
              (CategoryTheory.Limits.Pi.π
                (fun (x₈ : x₂) ↦ CategoryTheory.Functor.obj x₁ (Opposite.op (x₃ x₈))) x₆))
            x₅ :
          (fun (x_scmdb0 : Type w) ↦ x_scmdb0)
            (CategoryTheory.Functor.obj x₁ (Opposite.op (x₃ x₆))))
```

## [7] sig c=70275 `CategoryTheory.Equivalence.counitIso_hom_inv_id_app_assoc` L1 (Mathlib.CategoryTheory.Equivalence)
hidden non-instance: [('CategoryTheory.Functor.comp', 'definition'), ('CategoryTheory.Functor.id', 'definition')]
render:
```lean
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type u₂} [CategoryTheory.Category.{v₂, u₂} x₁]
  (x₂ : CategoryTheory.Equivalence.{v₁, v₂, u₁, u₂} x₀ x₁) (x₃ : x₁) {x₄ : x₁}
  (x₅ :
    CategoryTheory.Functor.obj (CategoryTheory.Equivalence.functor x₂)
        (CategoryTheory.Functor.obj (CategoryTheory.Equivalence.inverse x₂) x₃) ⟶
      x₄) :
  CategoryTheory.CategoryStruct.comp
      (CategoryTheory.NatTrans.app (CategoryTheory.Equivalence.counit x₂) x₃)
      (CategoryTheory.CategoryStruct.comp
        (CategoryTheory.NatTrans.app (CategoryTheory.Equivalence.counitInv x₂) x₃) x₅) =
    x₅
```

## [8] sig c=71993 `CategoryTheory.Functor.Braided.copy` L6 (Mathlib.CategoryTheory.Monoidal.Braided.Basic)
hidden non-instance: [('CategoryTheory.Functor.Braided.copy._auto_1', 'definition'), ('CategoryTheory.Functor.Braided.copy._auto_3', 'definition'), ('CategoryTheory.Functor.Braided.copy._auto_5', 'definition'), ('CategoryTheory.Functor.Braided.copy._auto_7', 'definition'), ('autoParam', 'definition')]
render:
```lean
{x₀ : Type u₁}
  [inst_scmdb0 : CategoryTheory.Category.{v₁, u₁} x₀]
  [inst_scmdb1 : @CategoryTheory.MonoidalCategory.{v₁, u₁} x₀ inst_scmdb0]
  [inst_scmdb2 : @CategoryTheory.BraidedCategory.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1] {x₁ : Type u₂}
  [inst_scmdb3 : CategoryTheory.Category.{v₂, u₂} x₁]
  [inst_scmdb4 : @CategoryTheory.MonoidalCategory.{v₂, u₂} x₁ inst_scmdb3]
  [inst_scmdb5 : @CategoryTheory.BraidedCategory.{v₂, u₂} x₁ inst_scmdb3 inst_scmdb4]
  {x₂ : @CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ inst_scmdb0 x₁ inst_scmdb3}
  (x₃ :
    @CategoryTheory.Functor.Braided.{v₁, v₂, u₁, u₂} x₀ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₁
      inst_scmdb3 inst_scmdb4 inst_scmdb5 x₂)
  (x₄ :
    @Quiver.Hom.{v₂, u₂} x₁
      (@CategoryTheory.CategoryStruct.toQuiver.{v₂, u₂} x₁
        (@CategoryTheory.Category.toCategoryStruct.{v₂, u₂} x₁ inst_scmdb3))
      (@CategoryTheory.MonoidalCategoryStruct.tensorUnit.{v₂, u₂} x₁ inst_scmdb3
        (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v₂, u₂} x₁ inst_scmdb3
          inst_scmdb4))
      (@CategoryTheory.Functor.obj.{v₁, v₂, u₁, u₂} x₀ inst_scmdb0 x₁ inst_scmdb3 x₂
        (@CategoryTheory.MonoidalCategoryStruct.tensorUnit.{v₁, u₁} x₀ inst_scmdb0
          (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v₁, u₁} x₀ inst_scmdb0
            inst_scmdb1))))
  (x₅ :
    (x₆ x₇ : x₀) →
      @Quiver.Hom.{v₂, u₂} x₁
        (@CategoryTheory.CategoryStruct.toQuiver.{v₂, u₂} x₁
          (@CategoryTheory.Category.toCategoryStruct.{v₂, u₂} x₁ inst_scmdb3))
        (@CategoryTheory.MonoidalCategoryStruct.tensorObj.{v₂, u₂} x₁ inst_scmdb3
          (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v₂, u₂} x₁ inst_scmdb3
            inst_scmdb4)
          (@CategoryTheory.Functor.obj.{v₁, v₂, u₁, u₂} x₀ inst_scmdb0 x₁ inst_scmdb3 x₂ x₆)
          (@CategoryTheory.Functor.obj.{v₁, v₂, u₁, u₂} x₀ inst_scmdb0 x₁ inst_scmdb3 x₂ x₇))
        (@CategoryTheory.Functor.obj.{v₁, v₂, u₁, u₂} x₀ inst_scmdb0 x
```

## [9] sig c=97981 `CategoryTheory.Limits.kernelSubobjectMap_arrow_apply` L1 (Mathlib.CategoryTheory.Subobject.Limits)
hidden non-instance: [('CategoryTheory.Arrow', 'definition'), ('CategoryTheory.Subobject', 'definition'), ('DFunLike.coe', 'projection')]
render:
```lean
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] {x₁ x₂ : x₀}
  [CategoryTheory.Limits.HasZeroMorphisms.{v, u} x₀] {x₃ : x₁ ⟶ x₂}
  [CategoryTheory.Limits.HasKernel x₃] {x₄ x₅ : x₀} {x₆ : x₄ ⟶ x₅}
  [CategoryTheory.Limits.HasKernel x₆]
  (x₇ : CategoryTheory.Arrow.mk x₃ ⟶ CategoryTheory.Arrow.mk x₆) {x₈ : x₀ → x₀ → Type uF}
  {x₁₁ : x₀ → Type w}
  {x₁₃ : (x₁₄ x₁₅ : x₀) → FunLike.{uF + 1, w + 1, w + 1} (x₈ x₁₄ x₁₅) (x₁₁ x₁₄) (x₁₁ x₁₅)}
  [x₁₆ : CategoryTheory.ConcreteCategory.{w, v, u, uF} x₀ x₈ (CC := x₁₁)]
  (x₁₇ :
    x₁₁
      (CategoryTheory.Functor.obj CategoryTheory.Subobject.underlying
        (CategoryTheory.Limits.kernelSubobject x₃))) :
  Eq (α := x₁₁ x₄)
    ((CategoryTheory.ConcreteCategory.hom (FC := x₈) (CC := x₁₁)
          (CategoryTheory.Subobject.arrow (CategoryTheory.Limits.kernelSubobject x₆)))
        ((CategoryTheory.ConcreteCategory.hom (FC := x₈) (CC := x₁₁)
              (CategoryTheory.Limits.kernelSubobjectMap x₇))
            x₁₇ :
          x₁₁
            (CategoryTheory.Functor.obj CategoryTheory.Subobject.underlying
              (CategoryTheory.Limits.kernelSubobject x₆))) :
      x₁₁ x₄)
    ((CategoryTheory.ConcreteCategory.hom (FC := x₈) (CC := x₁₁) (CategoryTheory.Arrow.Hom.left x₇))
        ((CategoryTheory.ConcreteCategory.hom (FC := x₈) (CC := x₁₁)
              (CategoryTheory.Subobject.arrow (CategoryTheory.Limits.kernelSubobject x₃)))
            x₁₇ :
          x₁₁ x₁) :
      x₁₁ x₄)
```

## [10] sig c=104807 `CategoryTheory.MonoidalCategory.prodMonoidal_leftUnitor` L1 (Mathlib.CategoryTheory.Monoidal.Category)
hidden non-instance: [('CategoryTheory.Iso', 'inductive'), ('CategoryTheory.MonoidalCategoryStruct.tensorObj', 'projection'), ('CategoryTheory.MonoidalCategoryStruct.tensorUnit', 'projection'), ('Prod.mk', 'constructor')]
render:
```lean
(x₀ : Type u₁)
  [CategoryTheory.Category.{v₁, u₁} x₀] [CategoryTheory.MonoidalCategory.{v₁, u₁} x₀] (x₁ : Type u₂)
  [CategoryTheory.Category.{v₂, u₂} x₁] [CategoryTheory.MonoidalCategory.{v₂, u₂} x₁]
  (x₂ : x₀ × x₁) :
  CategoryTheory.MonoidalCategoryStruct.leftUnitor x₂ =
    CategoryTheory.Iso.prod (CategoryTheory.MonoidalCategoryStruct.leftUnitor (Prod.fst x₂))
      (CategoryTheory.MonoidalCategoryStruct.leftUnitor (Prod.snd x₂))
```

## [11] sig c=121754 `CategoryTheory.ShortComplex.moduleCatLeftHomologyData_H` L1 (Mathlib.Algebra.Homology.ShortComplex.ModuleCat)
hidden non-instance: [('CategoryTheory.ShortComplex.X₁', 'projection'), ('CategoryTheory.ShortComplex.X₂', 'projection'), ('CategoryTheory.ShortComplex.X₃', 'projection'), ('CategoryTheory.ShortComplex.moduleCatMkOfKerLERange._proof_1', 'premise'), ('Membership.mem', 'projection'), ('ModuleCat.carrier', 'projection'), ('RingHom.id', 'definition'), ('Submodule', 'inductive'), ('Subtype', 'inductive')]
render:
```lean
{x₀ : Type u} [Ring x₀]
  (x₁ : CategoryTheory.ShortComplex (ModuleCat.{v, u} x₀)) :
  CategoryTheory.ShortComplex.LeftHomologyData.H
      (CategoryTheory.ShortComplex.moduleCatLeftHomologyData x₁) =
    ModuleCat.of x₀
      (↥(LinearMap.ker (ModuleCat.Hom.hom (CategoryTheory.ShortComplex.g x₁))) ⧸
        LinearMap.range (CategoryTheory.ShortComplex.moduleCatToCycles x₁))
```

## [12] sig c=142284 `CommMonoid.mk.noConfusion` L1 (Mathlib.Algebra.Group.Defs)
hidden non-instance: [('CommMonoid', 'class')]
render:
```lean
{x₀ : Type u} {x₁ : Sort u_1} {x₂ : Monoid x₀}
  {h₀ : ∀ (x₃ x₄ : x₀), x₃ * x₄ = x₄ * x₃} {x₅ : Monoid x₀} {h₁ : ∀ (x₆ x₇ : x₀), x₆ * x₇ = x₇ * x₆}
  (h₂ : CommMonoid.mk (toMonoid := x₂) h₀ = { toMonoid := x₅, mul_comm := h₁ })
  (x₈ : x₂ ≍ x₅ → x₁) : x₁
```

## [13] sig c=192738 `Finset.addEnergy_comm` L0 (Mathlib.Combinatorics.Additive.Energy)
hidden non-instance: [('Nat', 'inductive')]
render:
```lean
{x₀ : Type u_1} [DecidableEq x₀] [AddCommMonoid x₀]
  (x₁ x₂ : Finset x₀) : Finset.addEnergy x₁ x₂ = Finset.addEnergy x₂ x₁
```

## [14] sig c=218770 `HasFPowerSeriesWithinOnBall.recOn` L0 (Mathlib.Analysis.Analytic.Basic)
hidden non-instance: [('ContinuousMultilinearMap', 'inductive'), ('DFunLike.coe', 'projection'), ('OfNat.ofNat', 'projection'), ('SummationFilter.unconditional', 'definition')]
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [NontriviallyNormedField x₀] [NormedAddCommGroup x₁] [NormedSpace x₀ x₁] [NormedAddCommGroup x₂]
  [NormedSpace x₀ x₂] {x₃ : x₁ → x₂} {x₄ : FormalMultilinearSeries x₀ x₁ x₂} {x₅ : Set x₁} {x₆ : x₁}
  {x₇ : ℝ≥0∞} {x₈ : HasFPowerSeriesWithinOnBall x₃ x₄ x₅ x₆ x₇ → Sort u}
  (h₁ : HasFPowerSeriesWithinOnBall x₃ x₄ x₅ x₆ x₇)
  (x₉ :
    (h₂ : x₇ ≤ FormalMultilinearSeries.radius x₄) →
      (h₃ : 0 < x₇) →
        (h₄ :
            ∀ {x₁₀ : x₁},
              x₆ + x₁₀ ∈ Insert.insert x₆ x₅ →
                x₁₀ ∈ Metric.eball 0 x₇ →
                  HasSum (fun (x₁₁ : ℕ) ↦ (x₄ x₁₁) fun (x₁₂ : Fin x₁₁) ↦ x₁₀) (x₃ (x₆ + x₁₀))) →
          x₈ { r_le := h₂, r_pos := h₃, hasSum := h₄ }) :
  x₈ h₁
```

## [15] sig c=246286 `IsKrasner.casesOn` L0 (Mathlib.Analysis.Normed.Field.Krasner)
hidden non-instance: [('IntermediateField', 'inductive'), ('IntermediateField.adjoin', 'definition'), ('Real', 'inductive'), ('Set', 'definition'), ('Singleton.singleton', 'projection')]
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [NormedField x₁] [Field x₀]
  [Algebra x₀ x₁] {x₂ : IsKrasner x₀ x₁ → Sort u} (h₁ : IsKrasner x₀ x₁)
  (x₃ :
    (h₂ :
        ∀ {x₄ x₅ : x₁},
          IsSeparable x₀ x₄ →
            Polynomial.Splits (Polynomial.map (Algebra.algebraMap x₀ x₁) (minpoly x₀ x₄)) →
              IsIntegral x₀ x₅ →
                (∀ (x₆ : x₁), IsConjRoot x₀ x₄ x₆ → x₄ ≠ x₆ → ‖x₄ - x₅‖ < ‖x₄ - x₆‖) →
                  x₄ ∈ x₀⟮x₅⟯) →
      x₂ { krasner' := h₂ }) :
  x₂ h₁
```

## [16] sig c=439449 `QuasiSober.casesOn` L0 (Mathlib.Topology.Sober)
hidden non-instance: [('Exists', 'inductive')]
render:
```lean
{x₀ : Type u_3} [TopologicalSpace x₀] {x₁ : QuasiSober x₀ → Sort u}
  (h₁ : QuasiSober x₀)
  (x₂ :
    (h₂ : ∀ {x₃ : Set x₀}, IsIrreducible x₃ → IsClosed x₃ → ∃ (x₄ : x₀), IsGenericPoint x₄ x₃) →
      x₁ { sober := h₂ }) :
  x₁ h₁
```

## [17] sig c=440750 `Quiver.SchreierGraph.labellingStarEquiv_apply` L0 (Mathlib.Combinatorics.Quiver.Schreier)
hidden non-instance: [('DFunLike.coe', 'projection'), ('Equiv', 'inductive'), ('Prefunctor.obj', 'projection'), ('Quiver.SingleObj', 'definition'), ('Quiver.SingleObj.star', 'definition')]
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2}
  [Group x₁] [MulAction x₁ x₀] {x₂ : Type u_3} (x₃ : x₂ → x₁) (x₄ : Quiver.SchreierGraph x₀ x₃)
  (x₅ : Quiver.Star x₄) :
  (Quiver.SchreierGraph.labellingStarEquiv x₃ x₄) x₅ =
    Prefunctor.star (Quiver.SchreierGraph.labelling x₀ x₃) x₄ x₅
```

## [18] sig c=460957 `SSet.relativeCellComplexOfMono.Cell.casesOn` L1 (Mathlib.AlgebraicTopology.SimplicialSet.Skeleton)
hidden non-instance: [('DFunLike.coe', 'projection'), ('Not', 'definition'), ('Opposite', 'inductive'), ('Set', 'definition'), ('SimplexCategory', 'inductive')]
render:
```lean
{x₀ x₁ : SSet.{u}} {x₂ : x₀ ⟶ x₁} {x₃ : ℕ}
  {x₄ : SSet.relativeCellComplexOfMono.Cell x₂ x₃ → Sort u_1}
  (x₆ : SSet.relativeCellComplexOfMono.Cell x₂ x₃)
  (x₇ :
    (x₈ : x₁ _⦋x₃⦌) →
      (h₀ : x₈ ∈ SSet.nonDegenerate x₁ x₃) →
        (h₁ :
            x₈ ∉
              Set.range (ι := (fun (x_scmdb0 : Type u) ↦ x_scmdb0) (x₀ _⦋x₃⦌))
                ⇑(CategoryTheory.ConcreteCategory.hom (FC := TypeCat.Fun)
                    (CategoryTheory.NatTrans.app x₂ (Opposite.op ⦋x₃⦌)))) →
          x₄ { simplex := x₈, nonDegenerate := h₀, notMem := h₁ }) :
  x₄ x₆
```

## [19] sig c=464288 `SeminormedAddCommGroup.recOn` L0 (Mathlib.Analysis.Normed.Group.Defs)
hidden non-instance: [('Real', 'inductive')]
render:
```lean
{x₀ : Type u_8} {x₁ : SeminormedAddCommGroup x₀ → Sort u}
  (x₃ : SeminormedAddCommGroup x₀)
  (x₄ :
    [x₅ : Norm x₀] →
      [x₆ : AddCommGroup x₀] →
        [x₇ : PseudoMetricSpace x₀] →
          (h₀ : ∀ (x₈ x₉ : x₀), Dist.dist x₈ x₉ = ‖-x₈ + x₉‖) →
            x₁ { toNorm := x₅, toAddCommGroup := x₆, toPseudoMetricSpace := x₇, dist_eq := h₀ }) :
  x₁ x₃
```

## [20] sig c=523202 `SubStarSemigroup.recOn` L0 (Mathlib.Algebra.Star.NonUnitalSubsemiring)
hidden non-instance: [('Set', 'definition')]
render:
```lean
{x₀ : Type v} [Mul x₀] [Star x₀] {x₁ : SubStarSemigroup x₀ → Sort u}
  (x₃ : SubStarSemigroup x₀)
  (x₄ :
    (x₅ : Subsemigroup x₀) →
      (h₀ : ∀ {x₆ : x₀}, x₆ ∈ Subsemigroup.carrier x₅ → Star.star x₆ ∈ Subsemigroup.carrier x₅) →
        x₁ { toSubsemigroup := x₅, star_mem' := h₀ }) :
  x₁ x₃
```

## [21] sig c=712530 `dist_eq_norm_neg_add'` L0 (Mathlib.Analysis.Normed.Group.Basic)
hidden non-instance: [('Real', 'inductive')]
render:
```lean
{x₀ : Type u_5} [SeminormedAddGroup x₀] (x₁ x₂ : x₀) :
  Dist.dist x₁ x₂ = ‖-x₂ + x₁‖
```

## [22] sig c=733470 `max_le_iff` L0 (Mathlib.Order.MinMax)
hidden non-instance: []
render:
```lean
{x₀ : Type u} [LinearOrder x₀] {x₁ x₂ x₃ : x₀} :
  Max.max x₁ x₂ ≤ x₃ ↔ x₁ ≤ x₃ ∧ x₂ ≤ x₃
```

## [23] sig c=740526 `prodEquivPiFinTwo_apply` L1 (Mathlib.Logic.Equiv.Fin.Basic)
hidden non-instance: [('DFunLike.coe', 'projection'), ('Equiv', 'inductive'), ('Matrix.vecCons', 'definition'), ('Matrix.vecEmpty', 'definition'), ('Nat', 'inductive'), ('Nat.succ', 'constructor'), ('OfNat.ofNat', 'projection'), ('piFinTwoEquiv._proof_2', 'premise'), ('prodEquivPiFinTwo._proof_1', 'premise')]
render:
```lean
(x₀ x₁ : Type u) :
  Eq (α :=
    Fin.cons (α := fun (x_scmdb1 : Fin 2) ↦ Type u) x₀
          (Fin.cons (α := fun (x_scmdb2 : Fin 1) ↦ Type u) x₁
            (finZeroElim (α := fun (x_scmdb3 : Fin 0) ↦ Type u)))
          0 ×
        Fin.cons (α := fun (x_scmdb1 : Fin 2) ↦ Type u) x₀
          (Fin.cons (α := fun (x_scmdb2 : Fin 1) ↦ Type u) x₁
            (finZeroElim (α := fun (x_scmdb3 : Fin 0) ↦ Type u)))
          1 →
      (x_scmdb4 : Fin 2) →
        Fin.cons (α := fun (x_scmdb1 : Fin 2) ↦ Type u) x₀
          (Fin.cons (α := fun (x_scmdb2 : Fin 1) ↦ Type u) x₁
            (finZeroElim (α := fun (x_scmdb3 : Fin 0) ↦ Type u)))
          x_scmdb4)
    ⇑(prodEquivPiFinTwo x₀ x₁)
    fun
      (x₂ :
        Fin.cons (α := fun (x_scmdb1 : Fin 2) ↦ Type u) x₀
            (Fin.cons (α := fun (x_scmdb2 : Fin 1) ↦ Type u) x₁
              (finZeroElim (α := fun (x_scmdb3 : Fin 0) ↦ Type u)))
            0 ×
          Fin.cons (α := fun (x_scmdb1 : Fin 2) ↦ Type u) x₀
            (Fin.cons (α := fun (x_scmdb2 : Fin 1) ↦ Type u) x₁
              (finZeroElim (α := fun (x_scmdb3 : Fin 0) ↦ Type u)))
            1) ↦
    Fin.cons (α :=
      Fin.cons (α := fun (x_scmdb1 : Fin 2) ↦ Type u) x₀
        (Fin.cons (α := fun (x_scmdb2 : Fin 1) ↦ Type u) x₁
          (finZeroElim (α := fun (x_scmdb3 : Fin 0) ↦ Type u))))
      (Prod.fst x₂)
      (Fin.cons (α := fun (x_scmdb8 : Fin 1) ↦
        Fin.cons (α := fun (x_scmdb1 : Fin 2) ↦ Type u) x₀
          (Fin.cons (α := fun (x_scmdb2 : Fin 1) ↦ Type u) x₁
            (finZeroElim (α := fun (x_scmdb3 : Fin 0) ↦ Type u)))
          (Fin.succ x_scmdb8))
        (Prod.snd x₂)
        (finZeroElim (α := fun (x_scmdb9 : Fin 0) ↦
          Fin.cons (α := fun (x_scmdb1 : Fin 2) ↦ Type u) x₀
            (Fin.cons (α := fun (x_scmdb2 : Fin 1) ↦ Type u) x₁
              (finZeroElim (α := fun (x_scmdb3 : Fin 0) ↦ Type u)))
            (Fin.succ (Fin.succ x_scmdb9)))))
```

## [24] sig c=747450 `uliftZPowersHom_apply_apply` L0 (Mathlib.Algebra.Category.Grp.ForgetCorepresentable)
hidden non-instance: [('DFunLike.coe', 'projection'), ('Equiv', 'inductive'), ('MonoidHom', 'inductive'), ('MulEquiv', 'inductive')]
render:
```lean
(x₀ : Type u) [Group x₀] (x₁ : x₀) (x₂ : ULift (Multiplicative ℤ)) :
  ((uliftZPowersHom x₀) x₁) x₂ = x₁ ^ Multiplicative.toAdd (MulEquiv.ulift x₂)
```

## [25] stmt c=15165 `AdicCompletion.val_add` L4 (Mathlib.RingTheory.AdicCompletion.Basic)
hidden non-instance: [('AdicCompletion._proof_1', 'premise'), ('AdicCompletion._proof_2', 'premise'), ('Hausdorffification._proof_1', 'premise'), ('Hausdorffification._proof_2', 'premise')]
source:
```lean
@[simp, norm_cast] lemma val_add (f g : AdicCompletion I M) : (f + g).val = f.val + g.val
```
render:
```lean
{x₀ : Type u_1} [CommRing.{u_1} x₀] {x₁ : Ideal.{u_1} x₀}
  {x₂ : Type u_4} [AddCommGroup.{u_4} x₂] [Module.{u_1, u_4} x₀ x₂]
  (x₃ x₄ : AdicCompletion.{u_1, u_4} x₁ x₂) :
  Eq.{u_4 + 1}
    (Subtype.val.{u_4 + 1} (p :=
      fun
        (x_scmdb1 :
          (x_scmdb0 : ℕ) →
            HasQuotient.Quotient.{u_4, u_4} x₂
              (HSMul.hSMul.{u_1, u_4, u_4} (β := Submodule.{u_1, u_4} x₀ x₂)
                (HPow.hPow.{u_1, 0, u_1} x₁ x_scmdb0) Top.top.{u_4})) ↦
      ∀ {x_scmdb2 x_scmdb3 : ℕ} (x_scmdb4 : LE.le.{0} x_scmdb2 x_scmdb3),
        Eq.{u_4 + 1}
          (DFunLike.coe.{u_4 + 1, u_4 + 1, u_4 + 1} (F :=
            LinearMap.{u_1, u_1, u_4, u_4} (RingHom.id.{u_1} x₀)
              (HasQuotient.Quotient.{u_4, u_4} x₂
                (HSMul.hSMul.{u_1, u_4, u_4} (β := Submodule.{u_1, u_4} x₀ x₂)
                  (HPow.hPow.{u_1, 0, u_1} x₁ x_scmdb3) Top.top.{u_4}))
              (HasQuotient.Quotient.{u_4, u_4} x₂
                (HSMul.hSMul.{u_1, u_4, u_4} (β := Submodule.{u_1, u_4} x₀ x₂)
                  (HPow.hPow.{u_1, 0, u_1} x₁ x_scmdb2) Top.top.{u_4})))
            (β :=
            fun
              (x_scmdb5 :
                HasQuotient.Quotient.{u_4, u_4} x₂
                  (HSMul.hSMul.{u_1, u_4, u_4} (β := Submodule.{u_1, u_4} x₀ x₂)
                    (HPow.hPow.{u_1, 0, u_1} x₁ x_scmdb3) Top.top.{u_4})) ↦
            HasQuotient.Quotient.{u_4, u_4} x₂
              (HSMul.hSMul.{u_1, u_4, u_4} (β := Submodule.{u_1, u_4} x₀ x₂)
                (HPow.hPow.{u_1, 0, u_1} x₁ x_scmdb2) Top.top.{u_4}))
            (AdicCompletion.transitionMap.{u_1, u_4} x₁ x₂ x_scmdb4) (x_scmdb1 x_scmdb3))
          (x_scmdb1 x_scmdb2))
      (HAdd.hAdd.{u_4, u_4, u_4} x₃ x₄))
    (HAdd.hAdd.{u_4, u_4, u_4}
      (Subtype.val.{u_4 + 1} (p :=
        fun
          (x_scmdb1 :
            (x_scmdb0 : ℕ) →
              HasQuotient.Quotient.{u_4, u_4} x₂
                (HSMul.hSMul.{u_1, u_4, u_4} (β := Submodule.{u_1, u_4} x₀ x₂)
                  (HPow.h
```

## [26] stmt c=30550 `AlgebraicGeometry.Proj.add_apply` L4 (Mathlib.AlgebraicGeometry.ProjectiveSpectrum.StructureSheaf)
hidden non-instance: [('AlgebraicGeometry.ProjectiveSpectrum.StructureSheaf.IsFraction._proof_1', 'premise'), ('Ideal.primeCompl', 'definition'), ('Subtype', 'inductive')]
source:
```lean
@[simp] theorem Proj.add_apply : (s + t).1 x = s.1 x + t.1 x
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [CommRing.{u_1} x₀]
  [SetLike.{u_2, u_1} x₁ x₀] [AddSubgroupClass.{u_2, u_1} x₁ x₀] (x₂ : ℕ → x₁)
  [GradedRing.{0, u_1, u_2} x₂]
  {x₃ :
    Opposite.{u_1 + 1}
      (TopologicalSpace.Opens.{u_1} (TopCat.carrier.{u_1} (ProjectiveSpectrum.top.{u_1, u_2} x₂)))}
  (x₄ x₅ :
    CommRingCat.carrier.{u_1}
      (CategoryTheory.Functor.obj.{u_1, u_1, u_1, u_1 + 1}
        (CategoryTheory.ObjectProperty.FullSubcategory.obj.{u_1, u_1 + 1} (P :=
            (CategoryTheory.Presheaf.IsSheaf.{u_1, u_1, u_1, u_1 + 1}
                (Opens.grothendieckTopology.{u_1}
                  (TopCat.carrier.{u_1} (ProjectiveSpectrum.top.{u_1, u_2} x₂))) :
              CategoryTheory.Functor.{u_1, u_1, u_1, u_1 + 1}
                  (Opposite.{u_1 + 1}
                    (TopologicalSpace.Opens.{u_1}
                      (TopCat.carrier.{u_1} (ProjectiveSpectrum.top.{u_1, u_2} x₂))))
                  CommRingCat.{u_1} →
                Prop))
            (AlgebraicGeometry.ProjectiveSpectrum.Proj.structureSheaf.{u_1, u_2} x₂ :
              TopCat.Sheaf.{u_1, u_1, u_1 + 1} CommRingCat.{u_1}
                (ProjectiveSpectrum.top.{u_1, u_2} x₂)) :
          CategoryTheory.Functor.{u_1, u_1, u_1, u_1 + 1}
            (Opposite.{u_1 + 1}
              (TopologicalSpace.Opens.{u_1}
                (TopCat.carrier.{u_1} (ProjectiveSpectrum.top.{u_1, u_2} x₂))))
            CommRingCat.{u_1})
        x₃))
  (x₆ : ↥(Opposite.unop.{u_1 + 1} x₃)) :
  Eq.{u_1 + 1}
    (Subtype.val.{u_1 + 1} (p :=
      fun
        (x_scmdb5 :
          (x_scmdb2 : ↥(Opposite.unop.{u_1 + 1} x₃)) →
            (fun (x_scmdb3 : TopCat.carrier.{u_1} (ProjectiveSpectrum.top.{u_1, u_2} x₂)) ↦
                @HomogeneousLocalization.AtPrime.{0, u_1, u_2} _ _ _ _ _ x₂
                  (HomogeneousIdeal.toIdeal.{0, u_2, u_1}
                    (ProjectiveSpectrum.asHomogeneousIdeal.{u_1, u_2} x_scmdb3))
                  (AlgebraicGeometry.ProjectiveSpectrum.StructureSheaf.isFract
```

## [27] stmt c=33379 `AlgebraicGeometry.Scheme.Pullback.cocycle_fst_snd` L1 (Mathlib.AlgebraicGeometry.Pullbacks)
hidden non-instance: [('AlgebraicGeometry.IsOpenImmersion', 'definition'), ('AlgebraicGeometry.Scheme.Pullback.v', 'definition'), ('AlgebraicGeometry.Scheme.Pullback.v._proof_1', 'premise'), ('AlgebraicGeometry.Scheme.precoverage', 'definition'), ('CategoryTheory.Limits.pullback', 'definition'), ('CategoryTheory.PreZeroHypercover.X', 'projection')]
source:
```lean
theorem cocycle_fst_snd (i j k : 𝒰.I₀) :
    t' 𝒰 f g i j k ≫ t' 𝒰 f g j k i ≫ t' 𝒰 f g k i j ≫ pullback.fst _ _ ≫ pullback.snd _ _ =
      pullback.fst _ _ ≫ pullback.snd _ _
```
render:
```lean
{x₀ x₁ x₂ : AlgebraicGeometry.Scheme.{u}}
  (x₃ : AlgebraicGeometry.Scheme.OpenCover x₀) (x₄ : x₀ ⟶ x₂) (x₅ : x₁ ⟶ x₂)
  [∀
      (x₆ :
        CategoryTheory.PreZeroHypercover.I₀
          (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover x₃)),
      CategoryTheory.Limits.HasPullback
        (CategoryTheory.PreZeroHypercover.f
            (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover x₃) x₆ ≫
          x₄)
        x₅]
  (x₇ x₈ x₉ :
    CategoryTheory.PreZeroHypercover.I₀
      (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover x₃)) :
  AlgebraicGeometry.Scheme.Pullback.t' x₃ x₄ x₅ x₇ x₈ x₉ ≫
      AlgebraicGeometry.Scheme.Pullback.t' x₃ x₄ x₅ x₈ x₉ x₇ ≫
        AlgebraicGeometry.Scheme.Pullback.t' x₃ x₄ x₅ x₉ x₇ x₈ ≫
          CategoryTheory.Limits.pullback.fst (AlgebraicGeometry.Scheme.Pullback.fV x₃ x₄ x₅ x₇ x₈)
              (AlgebraicGeometry.Scheme.Pullback.fV x₃ x₄ x₅ x₇ x₉) ≫
            CategoryTheory.Limits.pullback.snd
              (CategoryTheory.Limits.pullback.fst
                  (CategoryTheory.PreZeroHypercover.f
                      (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover x₃) x₇ ≫
                    x₄)
                  x₅ ≫
                CategoryTheory.PreZeroHypercover.f
                  (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover x₃) x₇)
              (CategoryTheory.PreZeroHypercover.f
                (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover x₃) x₈) =
    CategoryTheory.Limits.pullback.fst (AlgebraicGeometry.Scheme.Pullback.fV x₃ x₄ x₅ x₇ x₈)
        (AlgebraicGeometry.Scheme.Pullback.fV x₃ x₄ x₅ x₇ x₉) ≫
      CategoryTheory.Limits.pullback.snd
        (CategoryTheory.Limits.pullback.fst
            (CategoryTheory.PreZeroHypercover.f
                (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover x₃) x₇ ≫
              x₄)
            x₅ ≫
          CategoryTheory.PreZeroHypercover.f
            (CategoryTheory.Prec
```

## [28] stmt c=54087 `CFC.rpow_rpow` L0 (Mathlib.Analysis.SpecialFunctions.ContinuousFunctionalCalculus.Rpow.Basic)
hidden non-instance: [('CFC.rpow_rpow._auto_1', 'definition'), ('OfNat.ofNat', 'projection'), ('autoParam', 'definition')]
source:
```lean
lemma rpow_rpow [IsSemitopologicalRing A] [T2Space A]
    (a : A) (x y : ℝ) (hx : x ≠ 0) (ha : IsStrictlyPositive a := by cfc_tac) :
    (a ^ x) ^ y = a ^ (x * y)
```
render:
```lean
{x₀ : Type u_1} [PartialOrder x₀] [Ring x₀] [StarRing x₀] [TopologicalSpace x₀]
  [StarOrderedRing x₀] [Algebra ℝ x₀] [ContinuousFunctionalCalculus ℝ x₀ IsSelfAdjoint]
  [NonnegSpectrumClass ℝ x₀] [IsSemitopologicalRing x₀] [T2Space x₀] (x₁ : x₀) (x₂ x₃ : ℝ)
  (h₀ : x₂ ≠ 0) (h₁ : IsStrictlyPositive x₁ := by cfc_tac) : (x₁ ^ x₂) ^ x₃ = x₁ ^ (x₂ * x₃)
```

## [29] stmt c=83469 `CategoryTheory.InjectiveResolution.iso_inv_naturality` L1 (Mathlib.CategoryTheory.Abelian.Injective.Resolution)
hidden non-instance: [('CochainComplex', 'definition'), ('CochainComplex.single₀', 'definition'), ('HAdd.hAdd', 'projection'), ('HomologicalComplex', 'inductive'), ('HomologicalComplex.X', 'projection'), ('HomotopyCategory', 'definition'), ('OfNat.ofNat', 'projection')]
source:
```lean
lemma InjectiveResolution.iso_inv_naturality {X Y : C} (f : X ⟶ Y)
    (I : InjectiveResolution X) (J : InjectiveResolution Y)
    (φ : I.cocomplex ⟶ J.cocomplex) (comm : I.ι.f 0 ≫ φ.f 0 = f ≫ J.ι.f 0) :
    I.iso.inv ≫ (injectiveResolutions C).map f =
      (HomotopyCategory.quotient _ _).map φ ≫ J.iso.inv
```
render:
```lean
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] [CategoryTheory.Abelian.{v, u} x₀]
  [CategoryTheory.HasInjectiveResolutions.{v, u} x₀] {x₁ x₂ : x₀} (x₃ : x₁ ⟶ x₂)
  (x₄ : CategoryTheory.InjectiveResolution.{v, u} x₁)
  (x₅ : CategoryTheory.InjectiveResolution.{v, u} x₂)
  (x₆ :
    CategoryTheory.InjectiveResolution.cocomplex x₄ ⟶
      CategoryTheory.InjectiveResolution.cocomplex x₅)
  (h₀ :
    HomologicalComplex.Hom.f (CategoryTheory.InjectiveResolution.ι x₄) 0 ≫
        HomologicalComplex.Hom.f x₆ 0 =
      x₃ ≫ HomologicalComplex.Hom.f (CategoryTheory.InjectiveResolution.ι x₅) 0) :
  Eq (α :=
    CategoryTheory.Functor.obj (HomotopyCategory.quotient x₀ (ComplexShape.up ℕ))
        (CategoryTheory.InjectiveResolution.cocomplex x₄) ⟶
      CategoryTheory.Functor.obj (CategoryTheory.injectiveResolutions x₀) x₂)
    (CategoryTheory.Iso.inv (CategoryTheory.InjectiveResolution.iso x₄) ≫
      CategoryTheory.Functor.map (CategoryTheory.injectiveResolutions x₀) x₃)
    (CategoryTheory.Functor.map (HomotopyCategory.quotient x₀ (ComplexShape.up ℕ)) x₆ ≫
      CategoryTheory.Iso.inv (CategoryTheory.InjectiveResolution.iso x₅))
```

## [30] stmt c=93793 `CategoryTheory.Limits.Types.isPushout_of_isPullback_of_mono` L0 (Mathlib.CategoryTheory.Limits.Types.Pushouts)
hidden non-instance: [('DFunLike.coe', 'projection'), ('Max.max', 'projection'), ('Membership.mem', 'projection'), ('Not', 'definition'), ('Set', 'definition'), ('TypeCat.Fun', 'inductive')]
source:
```lean
lemma isPushout_of_isPullback_of_mono {k : X₄ ⟶ X₅}
    {r' : X₂ ⟶ X₅} {b' : X₃ ⟶ X₅} (h₁ : IsPullback t l r' b')
    (facr : r ≫ k = r') (facb : b ≫ k = b') [Mono r'] [Mono k]
    (h₂ : Set.range r ⊔ Set.range b = Set.univ)
    (H : ∀ (x₃ y₃ : X₃) (_ : x₃ ∉ Set.range l) (_ : y₃ ∉ Set.range l),
      b' x₃ = b' y₃ → x₃ = y₃) :
    IsPushout t l r b
```
render:
```lean
{x₀ x₁ x₂ x₃ x₄ : Type u}
  {x₅ : x₀ ⟶ x₁} {x₆ : x₁ ⟶ x₃} {x₇ : x₀ ⟶ x₂} {x₈ : x₂ ⟶ x₃} {x₉ : x₃ ⟶ x₄} {x₁₀ : x₁ ⟶ x₄}
  {x₁₁ : x₂ ⟶ x₄} (h₀ : CategoryTheory.IsPullback x₅ x₇ x₁₀ x₁₁)
  (h₁ : CategoryTheory.CategoryStruct.comp x₆ x₉ = x₁₀)
  (h₂ : CategoryTheory.CategoryStruct.comp x₈ x₉ = x₁₁) [CategoryTheory.Mono x₁₀]
  [CategoryTheory.Mono x₉]
  (h₃ :
    Set.range ⇑(CategoryTheory.ConcreteCategory.hom x₆) ⊔
        Set.range ⇑(CategoryTheory.ConcreteCategory.hom x₈) =
      Set.univ)
  (h₄ :
    ∀ (x₁₂ x₁₃ : x₂),
      x₁₂ ∉ Set.range ⇑(CategoryTheory.ConcreteCategory.hom x₇) →
        x₁₃ ∉ Set.range ⇑(CategoryTheory.ConcreteCategory.hom x₇) →
          (CategoryTheory.ConcreteCategory.hom x₁₁) x₁₂ =
              (CategoryTheory.ConcreteCategory.hom x₁₁) x₁₃ →
            x₁₂ = x₁₃) :
  CategoryTheory.IsPushout x₅ x₇ x₆ x₈
```

## [31] stmt c=114991 `CategoryTheory.Pretriangulated.Opposite.UnopUnopCommShift.iso_inv_app` L1 (Mathlib.CategoryTheory.Triangulated.Opposite.OpOp)
hidden non-instance: [('CategoryTheory.Functor', 'inductive'), ('CategoryTheory.Functor.op', 'definition'), ('CategoryTheory.Pretriangulated.Opposite.UnopUnopCommShift.iso_inv_app._auto_1', 'definition'), ('OfNat.ofNat', 'projection'), ('autoParam', 'definition')]
source:
```lean
lemma iso_inv_app (X : Cᵒᵖᵒᵖ) (n m : ℤ) (hnm : n + m = 0 := by lia) :
    (iso C n).inv.app X =
      ((shiftFunctorOpIso C m n (by lia)).hom.app X.unop).unop ≫
        ((shiftFunctorOpIso Cᵒᵖ n m hnm).inv.app X).unop.unop
```
render:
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
      (CategoryTheory.Iso.inv (CategoryTheory.Pretriangulated.Opposite.UnopUnopCommShift.iso x₀ x₂))
      x₁)
    (CategoryTheory.CategoryStruct.comp
      (Quiver.Hom.unop
        (CategoryTheory.NatTrans.app
          (CategoryTheory.Iso.hom
            (CategoryTheory.Pretriangulated.shiftFunctorOpIso x₀ x₃ x₂
              (CategoryTheory.Pretriangulated.Opposite.UnopUnopCommShift.iso_inv_app._proof_4 x₂ x₃
                h₀)))
          (Opposite.unop x₁)))
      (Quiver.Hom.unop
        (Quiver.Hom.unop
          (CategoryTheory.NatTrans.app
            (CategoryTheory.Iso.inv
              (@CategoryTheory.Pretriangulated.shiftFunctorOpIso x₀ᵒᵖ _
                (CategoryTheory.Pretriangulated.Opposite.instHasShiftOppositeInt x₀) x₂ x₃ h₀))
            x₁))))
```

## [32] stmt c=121783 `CategoryTheory.ShortComplex.moduleCat_exact_iff` L1 (Mathlib.Algebra.Homology.ShortComplex.ModuleCat)
hidden non-instance: [('CategoryTheory.ShortComplex.X₃', 'projection'), ('DFunLike.coe', 'projection'), ('Exists', 'inductive'), ('OfNat.ofNat', 'projection'), ('RingHom.id', 'definition')]
source:
```lean
lemma moduleCat_exact_iff :
    S.Exact ↔ ∀ (x₂ : S.X₂) (_ : S.g x₂ = 0), ∃ (x₁ : S.X₁), S.f x₁ = x₂
```
render:
```lean
{x₀ : Type u} [Ring x₀]
  (x₁ : CategoryTheory.ShortComplex (ModuleCat.{v, u} x₀)) :
  CategoryTheory.ShortComplex.Exact x₁ ↔
    ∀ (x₂ : ↑(CategoryTheory.ShortComplex.X₂ x₁)),
      (CategoryTheory.ConcreteCategory.hom (FC := fun (x_scmdb0 x_scmdb1 : ModuleCat.{v, u} x₀) ↦
              ↑x_scmdb0 →ₗ[x₀] ↑x_scmdb1) (CC := ModuleCat.carrier)
              (CategoryTheory.ShortComplex.g x₁))
            x₂ =
          0 →
        ∃ (x₃ : ↑(CategoryTheory.ShortComplex.X₁ x₁)),
          (CategoryTheory.ConcreteCategory.hom (FC :=
                fun (x_scmdb5 x_scmdb6 : ModuleCat.{v, u} x₀) ↦ ↑x_scmdb5 →ₗ[x₀] ↑x_scmdb6) (CC :=
                ModuleCat.carrier) (CategoryTheory.ShortComplex.f x₁))
              x₃ =
            x₂
```

## [33] stmt c=139445 `CochainComplex.acyclic_truncGE_iff` L1 (Mathlib.Algebra.Homology.Embedding.CochainComplex)
hidden non-instance: [('CochainComplex.acyclic_truncGE_iff._auto_1', 'definition'), ('ComplexShape.up', 'definition'), ('OfNat.ofNat', 'projection'), ('autoParam', 'definition')]
source:
```lean
lemma acyclic_truncGE_iff (n₀ n₁ : ℤ) (h : n₀ + 1 = n₁ := by lia) :
    (K.truncGE n₁).Acyclic ↔ K.IsLE n₀
```
render:
```lean
{x₀ : Type u_2}
  [CategoryTheory.Category.{u_3, u_2} x₀] [CategoryTheory.Limits.HasZeroMorphisms.{u_3, u_2} x₀]
  [CategoryTheory.Limits.HasZeroObject.{u_3, u_2} x₀] (x₁ : CochainComplex.{u_3, u_2, 0} x₀ ℤ)
  [∀ (x₂ : ℤ), HomologicalComplex.HasHomology x₁ x₂] (x₃ x₄ : ℤ) (h₀ : x₃ + 1 = x₄ := by lia) :
  HomologicalComplex.Acyclic (CochainComplex.truncGE x₁ x₄) ↔ CochainComplex.IsLE x₁ x₃
```

## [34] stmt c=143862 `CompHausLike.const_comp` L1 (Mathlib.Topology.Category.CompHausLike.Basic)
hidden non-instance: [('DFunLike.coe', 'projection'), ('TopCat.carrier', 'projection')]
source:
```lean
lemma const_comp {P : TopCat.{u} → Prop} {S T U : CompHausLike.{u} P}
    (s : S) (g : S ⟶ U) : T.const s ≫ g = T.const (g s)
```
render:
```lean
{x₀ : TopCat.{u} → Prop} {x₁ x₂ x₃ : CompHausLike x₀}
  (x₄ : ↑(CompHausLike.toTop (P := x₀) x₁)) (x₅ : x₁ ⟶ x₃) :
  CompHausLike.const (P := x₀) x₂ x₄ ≫ x₅ =
    CompHausLike.const (P := x₀) x₂
      ((CategoryTheory.ConcreteCategory.hom (FC := fun (x_scmdb0 x_scmdb1 : CompHausLike x₀) ↦
          C(↑(CompHausLike.toTop (P := x₀) x_scmdb0), ↑(CompHausLike.toTop (P := x₀) x_scmdb1)))
          (CC := fun (x_scmdb2 : CompHausLike x₀) ↦ ↑(CompHausLike.toTop (P := x₀) x_scmdb2)) x₅)
        x₄)
```

## [35] stmt c=151962 `ContMDiff.add_section` L1 (Mathlib.Geometry.Manifold.VectorBundle.ContMDiffSection)
hidden non-instance: [("Bundle.TotalSpace.mk'", 'definition'), ('ENat', 'definition'), ('ModelProd', 'definition'), ('Prod', 'inductive')]
source:
```lean
lemma ContMDiff.add_section (hs : CMDiff n (T% s)) (ht : CMDiff n (T% t)) :
    CMDiff n (T% (s + t))
```
render:
```lean
{x₀ : Type u_1} [NontriviallyNormedField x₀]
  {x₁ : Type u_2} [NormedAddCommGroup x₁] [NormedSpace x₀ x₁] {x₂ : Type u_3} [TopologicalSpace x₂]
  {x₃ : ModelWithCorners x₀ x₁ x₂} {x₄ : Type u_4} [TopologicalSpace x₄] [ChartedSpace x₂ x₄]
  {x₅ : Type u_5} [NormedAddCommGroup x₅] [NormedSpace x₀ x₅] {x₆ : ℕ∞ω} {x₇ : x₄ → Type u_6}
  [TopologicalSpace (Bundle.TotalSpace x₅ x₇)] [(x₈ : x₄) → TopologicalSpace (x₇ x₈)]
  [FiberBundle x₅ x₇] [(x₉ : x₄) → AddCommGroup (x₇ x₉)]
  [(x₁₀ : x₄) → Module.{u_1, u_6} x₀ (x₇ x₁₀)] [VectorBundle x₀ x₅ x₇]
  {x₁₁ x₁₃ : (x₁₄ : x₄) → x₇ x₁₄}
  (h₀ :
    ContMDiff x₃ (ModelWithCorners.prod x₃ 𝓘(x₀, x₅)) (M' := Bundle.TotalSpace x₅ x₇) x₆
      fun (x₁₅ : x₄) ↦ ⟨x₁₅, x₁₁ x₁₅⟩)
  (h₁ :
    ContMDiff x₃ (ModelWithCorners.prod x₃ 𝓘(x₀, x₅)) (M' := Bundle.TotalSpace x₅ x₇) x₆
      fun (x₁₆ : x₄) ↦ ⟨x₁₆, x₁₃ x₁₆⟩) :
  ContMDiff x₃ (ModelWithCorners.prod x₃ 𝓘(x₀, x₅)) (M' := Bundle.TotalSpace x₅ x₇) x₆
    fun (x₁₇ : x₄) ↦ ⟨x₁₇, (x₁₁ + x₁₃) x₁₇⟩
```

## [36] stmt c=157360 `ContinuousLinearMap.rTensor_comp_commIsometry` L3 (Mathlib.Analysis.InnerProductSpace.TensorProduct)
hidden non-instance: [('ContinuousLinearEquiv.toContinuousLinearMap', 'definition'), ('LinearIsometryEquiv.toContinuousLinearEquiv', 'definition')]
source:
```lean
theorem rTensor_comp_commIsometry (g : E →L[𝕜] F) :
    g.rTensor G ∘L commIsometry 𝕜 G E = commIsometry 𝕜 G F ∘L g.lTensor G
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2}
  {x₂ : Type u_3} (x₃ : Type u_4) [RCLike.{u_1} x₀] [NormedAddCommGroup.{u_2} x₁]
  [InnerProductSpace.{u_1, u_2} x₀ x₁] [NormedAddCommGroup.{u_3} x₂]
  [InnerProductSpace.{u_1, u_3} x₀ x₂] [NormedAddCommGroup.{u_4} x₃]
  [InnerProductSpace.{u_1, u_4} x₀ x₃]
  (x₄ : ContinuousLinearMap.{u_1, u_1, u_2, u_3} (RingHom.id.{u_1} x₀) x₁ x₂) :
  Eq.{max (max (u_2 + 1) (u_3 + 1)) (u_4 + 1)}
    (ContinuousLinearMap.comp.{u_1, u_1, u_1, max u_2 u_4, max u_2 u_4, max u_3 u_4}
      (ContinuousLinearMap.rTensor.{u_1, u_2, u_3, u_4} x₃ x₄)
      (↑(↑(TensorProduct.commIsometry.{u_1, u_4, u_2} x₀ x₃ x₁) :
            ContinuousLinearEquiv.{u_1, u_1, max u_2 u_4, max u_2 u_4} (RingHom.id.{u_1} x₀)
              (TensorProduct.{u_1, u_4, u_2} x₀ x₃ x₁) (TensorProduct.{u_1, u_2, u_4} x₀ x₁ x₃)) :
        ContinuousLinearMap.{u_1, u_1, max u_2 u_4, max u_2 u_4} (RingHom.id.{u_1} x₀)
          (TensorProduct.{u_1, u_4, u_2} x₀ x₃ x₁) (TensorProduct.{u_1, u_2, u_4} x₀ x₁ x₃)))
    (ContinuousLinearMap.comp.{u_1, u_1, u_1, max u_2 u_4, max u_3 u_4, max u_3 u_4}
      (↑(↑(TensorProduct.commIsometry.{u_1, u_4, u_3} x₀ x₃ x₂) :
            ContinuousLinearEquiv.{u_1, u_1, max u_3 u_4, max u_3 u_4} (RingHom.id.{u_1} x₀)
              (TensorProduct.{u_1, u_4, u_3} x₀ x₃ x₂) (TensorProduct.{u_1, u_3, u_4} x₀ x₂ x₃)) :
        ContinuousLinearMap.{u_1, u_1, max u_3 u_4, max u_3 u_4} (RingHom.id.{u_1} x₀)
          (TensorProduct.{u_1, u_4, u_3} x₀ x₃ x₂) (TensorProduct.{u_1, u_3, u_4} x₀ x₂ x₃))
      (ContinuousLinearMap.lTensor.{u_1, u_2, u_3, u_4} x₃ x₄))
```

## [37] stmt c=190893 `FiniteField.bijective_frobeniusAlgHom_pow` L1 (Mathlib.FieldTheory.Finite.Basic)
hidden non-instance: [('Fin.val', 'projection'), ('Nat', 'inductive')]
source:
```lean
theorem bijective_frobeniusAlgHom_pow :
    Function.Bijective fun n : Fin (Module.finrank K L) ↦ frobeniusAlgHom K L ^ n.1
```
render:
```lean
(x₀ : Type u_1) [Field x₀] [Fintype x₀]
  (x₁ : Type u_3) [Field x₁] [Algebra x₀ x₁] [Finite x₁] :
  Function.Bijective.{1, u_3 + 1} (β := x₁ →ₐ[x₀] x₁) fun (x₂ : Fin (Module.finrank x₀ x₁)) ↦
    HPow.hPow (α := x₁ →ₐ[x₀] x₁) (FiniteField.frobeniusAlgHom x₀ x₁) ↑x₂
```

## [38] stmt c=250246 `IsPurelyInseparable.injective_restrictDomain` L1 (Mathlib.FieldTheory.PurelyInseparable.Basic)
hidden non-instance: []
source:
```lean
theorem injective_restrictDomain [CommRing L] [IsReduced L] [Algebra R L] [IsScalarTower R F E] :
    Function.Injective (AlgHom.domRestrict (A := R) F (C := E) (D := L))
```
render:
```lean
(x₀ : Type u) (x₁ : Type v) [Field x₀]
  [Field x₁] [Algebra x₀ x₁] [IsPurelyInseparable x₀ x₁] (x₂ : Type u_1) (x₃ : Type u_2)
  [CommSemiring x₂] [Algebra x₂ x₀] [Algebra x₂ x₁] [CommRing x₃] [IsReduced x₃] [Algebra x₂ x₃]
  [IsScalarTower x₂ x₀ x₁] :
  Function.Injective (α := x₁ →ₐ[x₂] x₃) (β := x₀ →ₐ[x₂] x₃) (AlgHom.domRestrict x₀)
```

## [39] stmt c=340242 `Mathlib.Tactic.NoncommRing.nat_lit_mul_eq_nsmul` L0 (Mathlib.Tactic.NoncommRing)
hidden non-instance: []
source:
```lean
lemma nat_lit_mul_eq_nsmul [n.AtLeastTwo] : ofNat(n) * r = OfNat.ofNat n • r
```
render:
```lean
{x₀ : Type u_1} [NonAssocSemiring x₀]
  (x₁ : x₀) (x₂ : ℕ) [Nat.AtLeastTwo x₂] : OfNat.ofNat x₂ * x₁ = OfNat.ofNat x₂ • x₁
```

## [40] stmt c=373619 `MonoidWithZeroHom.ValueGroup₀.restrict₀_of_ne_zero` L2 (Mathlib.Algebra.GroupWithZero.Range)
hidden non-instance: [('DFunLike.coe', 'projection'), ('Membership.mem', 'projection'), ('OfNat.ofNat', 'projection'), ('Subgroup', 'inductive'), ('Subtype', 'inductive'), ('Units', 'inductive'), ('Units.val', 'projection'), ('WithZero.coe', 'definition')]
source:
```lean
lemma restrict₀_of_ne_zero {a : A} (h : f a ≠ 0) :
    restrict₀ f a = (⟨Units.mk0 (f a) h, mem_valueGroup _ ⟨a, rfl⟩⟩ : valueGroup f)
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2}
  [MonoidWithZero.{u_1} x₀] [GroupWithZero.{u_2} x₁] {x₂ : MonoidWithZeroHom.{u_1, u_2} x₀ x₁}
  {x₃ : x₀} (h₀ : Ne.{u_2 + 1} (x₂ x₃) 0) :
  Eq.{u_2 + 1} (α := MonoidWithZeroHom.ValueGroup₀.{u_1, u_2} x₂)
    ((MonoidWithZeroHom.ValueGroup₀.restrict₀.{u_1, u_2} x₂) x₃ :
      MonoidWithZeroHom.ValueGroup₀.{u_1, u_2} x₂)
    (↑(Subtype.mk.{u_2 + 1} (Units.mk0.{u_2} (x₂ x₃) h₀)
          (MonoidWithZeroHom.mem_valueGroup.{u_1, u_2} x₂
            (Exists.intro.{u_1 + 1} (p := fun (x_scmdb4 : x₀) ↦
              Eq.{u_2 + 1} (α := x₁) (x₂ x_scmdb4 : x₁) (↑(Units.mk0.{u_2} (x₂ x₃) h₀) : x₁)) x₃
              rfl.{u_2 + 1}))) :
      WithZero.{u_2} ↥(MonoidWithZeroHom.valueGroup.{u_1, u_2} x₂))
```

## [41] stmt c=400585 `OfNat.ofNat_ne_zero` L3 (Mathlib.Algebra.CharZero.Defs)
hidden non-instance: []
source:
```lean
@[simp] lemma ofNat_ne_zero (n : ℕ) [n.AtLeastTwo] : (ofNat(n) : R) ≠ 0
```
render:
```lean
{x₀ : Type u_1} [AddMonoidWithOne.{u_1} x₀] [CharZero.{u_1} x₀] (x₁ : ℕ)
  [Nat.AtLeastTwo x₁] : Ne.{u_1 + 1} (OfNat.ofNat.{u_1} x₁) (0 : x₀)
```

## [42] stmt c=421723 `Polynomial.cyclotomic_eq_prod_X_pow_sub_one_pow_moebius` L0 (Mathlib.RingTheory.Polynomial.Cyclotomic.Basic)
hidden non-instance: [('ArithmeticFunction', 'definition'), ('DFunLike.coe', 'projection'), ('Finset.prod', 'definition'), ('Int', 'inductive'), ('OfNat.ofNat', 'projection'), ('Prod', 'inductive'), ('RingHom', 'inductive')]
source:
```lean
theorem cyclotomic_eq_prod_X_pow_sub_one_pow_moebius {n : ℕ} (R : Type*) [CommRing R]
    [IsDomain R] : algebraMap _ (RatFunc R) (cyclotomic n R) =
      ∏ i ∈ n.divisorsAntidiagonal, algebraMap R[X] _ (X ^ i.snd - 1) ^ μ i.fst
```
render:
```lean
{x₀ : ℕ} (x₁ : Type u_1) [CommRing x₁]
  [IsDomain x₁] :
  (Algebra.algebraMap x₁[X] (RatFunc x₁)) (Polynomial.cyclotomic x₀ x₁) =
    ∏ x₂ ∈ Nat.divisorsAntidiagonal x₀,
      (Algebra.algebraMap x₁[X] (RatFunc x₁)) (Polynomial.X ^ Prod.snd x₂ - 1) ^
        ArithmeticFunction.moebius (Prod.fst x₂)
```

## [43] stmt c=433249 `ProbabilityTheory.stronglyMeasurable_uncurry_gaussianPDFReal` L0 (Mathlib.Probability.Distributions.Gaussian.Real)
hidden non-instance: [('ProbabilityTheory.measurable_uncurry_gaussianPDFReal.match_1', 'definition')]
source:
```lean
lemma stronglyMeasurable_uncurry_gaussianPDFReal :
    StronglyMeasurable (fun (μ, v, x) ↦ gaussianPDFReal μ v x)
```
render:
```lean
:
  MeasureTheory.StronglyMeasurable fun (x₀ : ℝ × ℝ≥0 × ℝ) ↦
    match x₀ with
    | (x₂, x₃, x₄) => ProbabilityTheory.gaussianPDFReal x₂ x₃ x₄
```

## [44] stmt c=455202 `RingHom.surjective_iff_epi_and_finite` L1 (Mathlib.Algebra.Category.Ring.Epi)
hidden non-instance: [('DFunLike.coe', 'projection')]
source:
```lean
lemma RingHom.surjective_iff_epi_and_finite {R S : CommRingCat} {f : R ⟶ S} :
    Function.Surjective f ↔ Epi f ∧ RingHom.Finite f.hom
```
render:
```lean
{x₀ x₁ : CommRingCat.{u_1}} {x₂ : x₀ ⟶ x₁} :
  Function.Surjective (α := ↑x₀) (β := ↑x₁)
      ⇑(CategoryTheory.ConcreteCategory.hom (FC := fun (x_scmdb0 x_scmdb1 : CommRingCat.{u_1}) ↦
          ↑x_scmdb0 →+* ↑x_scmdb1) (CC := CommRingCat.carrier) x₂) ↔
    CategoryTheory.Epi x₂ ∧ RingHom.Finite (CommRingCat.Hom.hom x₂)
```

## [45] stmt c=460900 `SSet.prodStdSimplex.pairingCore.isIndex_succ` L2 (Mathlib.AlgebraicTopology.SimplicialSet.AnodyneExtensions.UnionProd)
hidden non-instance: [('CategoryTheory.Functor.obj', 'projection'), ('CategoryTheory.MonoidalCategoryStruct.tensorObj', 'projection'), ('DFunLike.coe', 'projection'), ('OfNat.ofNat', 'projection'), ('Opposite', 'inductive'), ('Opposite.op', 'constructor'), ('SSet', 'definition'), ('SSet.stdSimplex', 'definition'), ('SimplexCategory', 'inductive'), ('SimplexCategory.mk', 'constructor')]
source:
```lean
lemma isIndex_succ (l : Fin d) :
    IsIndex x hd l.succ ↔
      (x.cast hd).simplex.1 l.castSucc = k.castSucc ∧
      (x.cast hd).simplex.1 l.succ = k.succ ∧
      (x.cast hd).simplex.2 l.succ = (x.cast hd).simplex.2 l.castSucc
```
render:
```lean
{x₀ : ℕ} {x₁ : Fin (HAdd.hAdd.{0, 0, 0} x₀ 1)}
  {x₂ : ℕ}
  (x₃ :
    SSet.Subcomplex.N.{u}
      (SSet.Subcomplex.unionProd.{u} Λ[HAdd.hAdd.{0, 0, 0} x₀ 1, Fin.castSucc x₁] ∂Δ[x₂]))
  {x₄ : ℕ} (h₀ : Eq.{1} (SSet.S.dim.{u} (SSet.N.toS.{u} (SSet.Subcomplex.N.toN.{u} x₃))) x₄)
  (x₅ : Fin x₄) :
  SSet.prodStdSimplex.pairingCore.IsIndex.{u} x₃ h₀ (Fin.succ x₅) ↔
    Eq.{1}
        ((Prod.fst.{u, u}
            (SSet.S.simplex.{u}
              (SSet.N.toS.{u} (SSet.Subcomplex.N.toN.{u} (SSet.Subcomplex.N.cast.{u} x₃ h₀)))))
          (Fin.castSucc x₅))
        (Fin.castSucc x₁) ∧
      Eq.{1}
          ((Prod.fst.{u, u}
              (SSet.S.simplex.{u}
                (SSet.N.toS.{u} (SSet.Subcomplex.N.toN.{u} (SSet.Subcomplex.N.cast.{u} x₃ h₀)))))
            (Fin.succ x₅))
          (Fin.succ x₁) ∧
        Eq.{1} (α := Fin (HAdd.hAdd.{0, 0, 0} x₂ 1))
          ((Prod.snd.{u, u}
                (SSet.S.simplex.{u}
                  (SSet.N.toS.{u} (SSet.Subcomplex.N.toN.{u} (SSet.Subcomplex.N.cast.{u} x₃ h₀)))))
              (Fin.succ x₅) :
            Fin (HAdd.hAdd.{0, 0, 0} x₂ 1))
          ((Prod.snd.{u, u}
                (SSet.S.simplex.{u}
                  (SSet.N.toS.{u} (SSet.Subcomplex.N.toN.{u} (SSet.Subcomplex.N.cast.{u} x₃ h₀)))))
              (Fin.castSucc x₅) :
            Fin (HAdd.hAdd.{0, 0, 0} x₂ 1))
```

## [46] stmt c=461967 `SchwartzMap.eLpNorm_le_seminorm` L0 (Mathlib.Analysis.Distribution.SchwartzSpace.Basic)
hidden non-instance: [('DFunLike.coe', 'projection'), ('ENNReal.ofNNReal', 'definition'), ('Exists', 'inductive'), ('OfNat.ofNat', 'projection'), ('Prod', 'inductive'), ('Prod.fst', 'projection'), ('Prod.snd', 'projection'), ('SchwartzMap.eLpNorm_le_seminorm._auto_1', 'definition'), ('Seminorm', 'inductive'), ('autoParam', 'definition')]
source:
```lean
theorem eLpNorm_le_seminorm (p : ℝ≥0∞) (μ : Measure E := by volume_tac)
    [hμ : μ.HasTemperateGrowth] :
    ∃ (k : ℕ) (C : ℝ≥0), ∀ (f : 𝓢(E, F)), eLpNorm f p μ ≤
      C * ENNReal.ofReal ((Finset.Iic (k, 0)).sup (schwartzSeminormFamily 𝕜 E F) f)
```
render:
```lean
(x₀ : Type u_2) {x₁ : Type u_5} (x₂ : Type u_6)
  [NormedAddCommGroup x₁] [NormedSpace ℝ x₁] [NormedAddCommGroup x₂] [NormedSpace ℝ x₂]
  [MeasurableSpace x₁] [OpensMeasurableSpace x₁] [NormedField x₀] [NormedSpace x₀ x₂]
  [SMulCommClass ℝ x₀ x₂] (x₃ : ENNReal) (x₄ : MeasureTheory.Measure x₁ := by volume_tac)
  [h₀ : MeasureTheory.Measure.HasTemperateGrowth x₄] :
  ∃ (x₅ : ℕ) (x₆ : ℝ≥0),
    ∀ (x₇ : SchwartzMap x₁ x₂),
      MeasureTheory.eLpNorm (⇑x₇) x₃ x₄ ≤
        ↑x₆ *
          ENNReal.ofReal ((Finset.sup (Finset.Iic (x₅, 0)) (schwartzSeminormFamily x₀ x₁ x₂)) x₇)
```

## [47] stmt c=471730 `Set.one_le_ncard_insert` L0 (Mathlib.Data.Set.Card)
hidden non-instance: [('Nat', 'inductive'), ('OfNat.ofNat', 'projection'), ('Set.one_le_ncard_insert._auto_1', 'definition'), ('autoParam', 'definition')]
source:
```lean
theorem one_le_ncard_insert (a : α) (s : Set α) (hs : s.Finite := by toFinite_tac) :
    1 ≤ (insert a s).ncard
```
render:
```lean
{x₀ : Type u_1} (x₁ : x₀) (x₂ : Set x₀)
  (h₀ : Set.Finite x₂ := by toFinite_tac) : 1 ≤ Set.ncard (Insert.insert x₁ x₂)
```

## [48] stmt c=566958 `WithLp.volume_preserving_toLp` L1 (Mathlib.MeasureTheory.Measure.Haar.InnerProductSpace)
hidden non-instance: [('ENNReal', 'definition'), ('Nat', 'inductive'), ('OfNat.ofNat', 'projection'), ('WithLp', 'inductive')]
source:
```lean
theorem WithLp.volume_preserving_toLp : MeasurePreserving (@toLp 2 (U × V))
```
render:
```lean
(x₀ : Type u_4) (x₁ : Type u_5) [NormedAddCommGroup x₀]
  [InnerProductSpace ℝ x₀] [MeasurableSpace x₀] [BorelSpace x₀] [FiniteDimensional ℝ x₀]
  [NormedAddCommGroup x₁] [InnerProductSpace ℝ x₁] [MeasurableSpace x₁] [BorelSpace x₁]
  [FiniteDimensional ℝ x₁] :
  MeasureTheory.MeasurePreserving (α := x₀ × x₁) (WithLp.toLp 2) MeasureTheory.MeasureSpace.volume
    MeasureTheory.MeasureSpace.volume
```

## [49] stmt c=743990 `stdSimplexEquivIcc_zero` L0 (Mathlib.Analysis.Convex.StdSimplex)
hidden non-instance: [('DFunLike.coe', 'projection'), ('Equiv', 'inductive'), ('Fin', 'inductive'), ('Membership.mem', 'projection'), ('Nat', 'inductive'), ('OfNat.ofNat', 'projection'), ('Set', 'definition'), ('Set.Elem', 'definition'), ('Set.Icc', 'definition'), ('stdSimplex', 'definition')]
source:
```lean
lemma stdSimplexEquivIcc_zero :
    stdSimplexEquivIcc 𝕜 ⟨_, single_mem_stdSimplex 𝕜 0⟩ = 0
```
render:
```lean
(x₀ : Type u_1) [Ring x₀] [PartialOrder x₀] [IsOrderedRing x₀] :
  (stdSimplexEquivIcc x₀) ⟨Pi.single 0 1, single_mem_stdSimplex x₀ 0⟩ = 0
```
