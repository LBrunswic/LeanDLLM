

# sig|L0

## c=329320 List.take_add  [theorem; Init.Data.List.Nat.TakeDrop]  L0 alpha n=121 spans=28/9
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ : List x₀} {x₂ x₃ : ℕ} :
  List.take (x₂ + x₃) x₁ = List.take x₂ x₁ ++ List.take x₃ (List.drop x₂ x₁)
```

## c=123021 CategoryTheory.SimplicialObject.Splitting.toKaroubiNondegComplexIsoN₁  [def; Mathlib.AlgebraicTopology.DoldKan.SplitSimplicialObject]  L0 alpha_univ n=396 spans=32/12
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u_1}
  [CategoryTheory.Category x₀] {x₁ : CategoryTheory.SimplicialObject x₀}
  (x₂ : CategoryTheory.SimplicialObject.Splitting x₁) [CategoryTheory.Preadditive x₀] :
  CategoryTheory.Functor.obj (CategoryTheory.Idempotents.toKaroubi (ChainComplex x₀ ℕ))
      (CategoryTheory.SimplicialObject.Splitting.nondegComplex x₂) ≅
    CategoryTheory.Functor.obj AlgebraicTopology.DoldKan.N₁ x₁
```

## c=463375 SemigroupAction.noConfusion  [def; Mathlib.Algebra.Group.Action.Defs]  L0 alpha n=286 spans=49/9
tries: [[0, 'alpha']]
```
{x₀ : Sort u} {x₁ : Type u_9} {x₂ : Type u_10}
  {x₃ : Semigroup x₁} {x₄ : SemigroupAction x₁ x₂} {x₅ : Type u_9} {x₆ : Type u_10}
  {x₇ : Semigroup x₅} {x₈ : SemigroupAction x₅ x₆} (h₀ : x₁ = x₅) (h₁ : x₂ = x₆) (h₂ : x₃ ≍ x₇)
  (h₃ : x₄ ≍ x₈) : SemigroupAction.noConfusionType x₀ x₄ x₈
```

## c=537119 Tactic.ComputeAsymptotics.UnitMonomial.toLogFun  [def; Mathlib.Tactic.ComputeAsymptotics.Multiseries.Monomial.Basic]  L0 alpha n=94 spans=7/4
tries: [[0, 'alpha']]
```
(x₀ : Tactic.ComputeAsymptotics.UnitMonomial)
  (x₁ : Tactic.ComputeAsymptotics.Basis) : ℝ → ℝ
```

## c=454050 RingEquiv.subringCongr  [def; Mathlib.Algebra.Ring.Subring.Basic]  L0 alpha n=83 spans=19/4
tries: [[0, 'alpha']]
```
{x₀ : Type u} [NonAssocRing x₀] {x₁ x₂ : Subring x₀} (h₀ : x₁ = x₂) :
  ↥x₁ ≃+* ↥x₂
```

## c=240642 InvolutiveStar.noConfusionType  [def; Mathlib.Algebra.Star.Basic]  L0 alpha n=106 spans=15/2
tries: [[0, 'alpha']]
```
(x₀ : Sort u_1) {x₁ : Type u} (x₂ : InvolutiveStar x₁)
  {x₃ : Type u} (x₄ : InvolutiveStar x₃) : Sort u_1
```

## c=176394 Equiv.Perm.OnCycleFactors.Subgroup.Centralizer.cycleFactorsFinset_mulAction  [def; Mathlib.GroupTheory.Perm.Centralizer]  L0 alpha n=147 spans=24/8
tries: [[0, 'alpha']]
```
{x₀ : Type u_1}
  [DecidableEq x₀] [Fintype x₀] (x₁ : Equiv.Perm x₀) :
  MulAction ↥(Subgroup.centralizer {x₁}) ↥(Equiv.Perm.cycleFactorsFinset x₁)
```

## c=466887 Set.Ioc_eq_empty_of_le  [theorem; Mathlib.Order.Interval.Set.Basic]  L0 alpha n=79 spans=18/5
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [Preorder x₀] {x₁ x₂ : x₀} (h₀ : x₁ ≤ x₂) :
  Set.Ioc x₂ x₁ = ∅
```

## c=309248 Lex.instDivisionAddCommMonoid  [instance; Mathlib.Algebra.Order.Group.Synonym]  L0 alpha n=77 spans=10/3
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [SubtractionCommMonoid x₀] :
  SubtractionCommMonoid (Lex x₀)
```

## c=154048 ContinuousAlgEquiv.noConfusion  [def; Mathlib.Topology.Algebra.Algebra.Equiv]  L0 alpha n=731 spans=135/30
tries: [[0, 'alpha']]
```
{x₀ : Sort u} {x₁ : Type u_1} {x₂ : Type u_2}
  {x₃ : Type u_3} {x₄ : CommSemiring x₁} {x₅ : Semiring x₂} {x₆ : TopologicalSpace x₂}
  {x₇ : Semiring x₃} {x₈ : TopologicalSpace x₃} {x₉ : Algebra x₁ x₂} {x₁₀ : Algebra x₁ x₃}
  {x₁₁ : x₂ ≃A[x₁] x₃} {x₁₂ : Type u_1} {x₁₃ : Type u_2} {x₁₄ : Type u_3} {x₁₅ : CommSemiring x₁₂}
  {x₁₆ : Semiring x₁₃} {x₁₇ : TopologicalSpace x₁₃} {x₁₈ : Semiring x₁₄}
  {x₁₉ : TopologicalSpace x₁₄} {x₂₀ : Algebra x₁₂ x₁₃} {x₂₁ : Algebra x₁₂ x₁₄}
  {x₂₂ : x₁₃ ≃A[x₁₂] x₁₄} (h₀ : x₁ = x₁₂) (h₁ : x₂ = x₁₃) (h₂ : x₃ = x₁₄) (h₃ : x₄ ≍ x₁₅)
  (h₄ : x₅ ≍ x₁₆) (h₅ : x₆ ≍ x₁₇) (h₆ : x₇ ≍ x₁₈) (h₇ : x₈ ≍ x₁₉) (h₈ : x₉ ≍ x₂₀) (h₉ : x₁₀ ≍ x₂₁)
  (h₁₀ : x₁₁ ≍ x₂₂) : ContinuousAlgEquiv.noConfusionType x₀ x₁₁ x₂₂
```

## c=31029 AlgebraicGeometry.Scheme.AffineZariskiSite.instPartialOrder  [instance; Mathlib.AlgebraicGeometry.Sites.SmallAffineZariski]  L0 alpha_univ n=96 spans=7/3
tries: [[0, 'alpha_univ']]
```
{x₀ : AlgebraicGeometry.Scheme} :
  PartialOrder (AlgebraicGeometry.Scheme.AffineZariskiSite x₀)
```

## c=341748 Mathlib.Tactic.ToDual.translations  [opaque; Mathlib.Tactic.Translate.ToDual]  L0 exact n=64 spans=3/2
tries: [[0, 'exact']]
```
: Lean.NameMapExtension Mathlib.Tactic.Translate.TranslationInfo
```

## c=96987 CategoryTheory.Limits.imageMonoIsoSource_hom_self_assoc  [theorem; Mathlib.CategoryTheory.Limits.Shapes.Images]  L0 alpha_univ n=251 spans=36/11
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u}
  [CategoryTheory.Category x₀] {x₁ x₂ : x₀} (x₃ : x₁ ⟶ x₂) [CategoryTheory.Mono x₃] {x₄ : x₀}
  (x₅ : x₂ ⟶ x₄) :
  CategoryTheory.Iso.hom (CategoryTheory.Limits.imageMonoIsoSource x₃) ≫ x₃ ≫ x₅ =
    CategoryTheory.Limits.image.ι x₃ ≫ x₅
```

## c=190522 Finite.Set.finite_inter_of_right  [instance; Mathlib.Data.Set.Finite.Basic]  L0 alpha n=63 spans=17/4
tries: [[0, 'alpha']]
```
{x₀ : Type u} (x₁ x₂ : Set x₀) [Finite ↑x₂] : Finite ↑(x₁ ∩ x₂)
```

## c=91870 CategoryTheory.Limits.MonoFactorisation.compMono_I  [theorem; Mathlib.CategoryTheory.Limits.Shapes.Images]  L0 alpha_univ n=334 spans=35/9
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CategoryTheory.Category x₀]
  {x₁ x₂ : x₀} {x₃ : x₁ ⟶ x₂} (x₄ : CategoryTheory.Limits.MonoFactorisation x₃) {x₅ : x₀}
  (x₆ : x₂ ⟶ x₅) [CategoryTheory.Mono x₆] :
  CategoryTheory.Limits.MonoFactorisation.I
      (CategoryTheory.Limits.MonoFactorisation.compMono x₄ x₆) =
    CategoryTheory.Limits.MonoFactorisation.I x₄
```

## c=325185 List.instBEq  [instance; Init.Data.List.Basic]  L0 alpha n=38 spans=10/3
tries: [[0, 'alpha']]
```
{x₀ : Type u} [BEq x₀] : BEq (List x₀)
```

## c=435020 Profinite.NobelingProof.term  [def; Mathlib.Topology.Category.Profinite.Nobeling.Basic]  L0 alpha n=123 spans=23/6
tries: [[0, 'alpha']]
```
(x₀ : Type u) [LinearOrder x₀] [WellFoundedLT x₀] {x₁ : Ordinal}
  (h₀ : x₁ < Ordinal.type fun (x₂ x₃ : x₀) ↦ x₂ < x₃) : x₀
```

## c=98880 CategoryTheory.Limits.prod  [def; Mathlib.CategoryTheory.Limits.Shapes.BinaryProducts]  L0 alpha_univ n=109 spans=13/2
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CategoryTheory.Category x₀] (x₁ x₂ : x₀)
  [CategoryTheory.Limits.HasBinaryProduct x₁ x₂] : x₀
```

## c=245954 IsInertiaField.toIsGaloisGroup  [instance; Mathlib.NumberTheory.RamificationInertia.HilbertTheory]  L0 alpha n=324 spans=63/11
tries: [[0, 'alpha']]
```
{x₀ : Type u_2} {x₁ : Type u_3} {x₂ : Type u_4}
  {x₃ : Field x₀} {x₄ : Field x₁} {x₅ : Algebra x₀ x₁} {x₆ : CommRing x₂} {x₇ : Ideal x₂}
  {x₈ : Type u_6} {x₉ : Field x₈} {x₁₀ : Algebra x₈ x₁} {x₁₁ : MulSemiringAction Gal(x₁/x₀) x₂}
  [h₀ : IsInertiaField x₀ x₁ x₇ x₈] : IsGaloisGroup (↥(Ideal.inertia Gal(x₁/x₀) x₇)) x₈ x₁
```

## c=564835 WeierstrassCurve.map_a₁  [theorem; Mathlib.AlgebraicGeometry.EllipticCurve.Weierstrass]  L0 alpha n=184 spans=30/8
tries: [[0, 'alpha']]
```
{x₀ : Type u} [CommRing x₀] (x₁ : WeierstrassCurve x₀) {x₂ : Type v}
  [CommRing x₂] (x₃ : x₀ →+* x₂) :
  WeierstrassCurve.a₁ (WeierstrassCurve.map x₁ x₃) = x₃ (WeierstrassCurve.a₁ x₁)
```

## c=9575 AddMonoidHom.restrictHom  [def; Mathlib.Algebra.Group.Submonoid.Operations]  L0 alpha n=166 spans=30/7
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [AddZeroClass x₀] {x₁ : Type u_5}
  [SetLike x₁ x₀] [AddSubmonoidClass x₁ x₀] (x₂ : x₁) (x₃ : Type u_6) [AddCommMonoid x₃] :
  (x₀ →+ x₃) →+ ↥x₂ →+ x₃
```

## c=517331 StrictMono.dual_left  [theorem; Mathlib.Order.Monotone.Basic]  L0 alpha n=126 spans=24/6
tries: [[0, 'alpha']]
```
{x₀ : Type u} {x₁ : Type v} [Preorder x₀] [Preorder x₁] {x₂ : x₀ → x₁} :
  StrictMono x₂ → StrictAnti (x₂ ∘ ⇑OrderDual.ofDual)
```

## c=331826 LowerSemicontinuousOn.of_frequently  [theorem; Mathlib.Topology.Semicontinuity.Defs]  L0 alpha n=217 spans=50/11
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [TopologicalSpace x₀]
  [LinearOrder x₁] {x₂ : x₀ → x₁} {x₃ : Set x₀} :
  (∀ x₄ ∈ x₃, ∀ (x₅ : x₁), (∃ᶠ (x₆ : x₀) in 𝓝[x₃] x₄, x₂ x₆ ≤ x₅) → x₂ x₄ ≤ x₅) →
    LowerSemicontinuousOn x₂ x₃
```

## c=62633 CategoryTheory.Bicategory.comp_whiskerRight  [projection; Mathlib.CategoryTheory.Bicategory.Basic]  L0 alpha_univ n=369 spans=46/11
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u}
  [x₁ : CategoryTheory.Bicategory x₀] {x₂ x₃ x₄ : x₀} {x₅ x₆ x₇ : x₂ ⟶ x₃} (x₈ : x₅ ⟶ x₆)
  (x₉ : x₆ ⟶ x₇) (x₁₀ : x₃ ⟶ x₄) :
  CategoryTheory.Bicategory.whiskerRight (CategoryTheory.CategoryStruct.comp x₈ x₉) x₁₀ =
    CategoryTheory.CategoryStruct.comp (CategoryTheory.Bicategory.whiskerRight x₈ x₁₀)
      (CategoryTheory.Bicategory.whiskerRight x₉ x₁₀)
```

## c=365970 Module.Basis.end_repr_symm_apply  [theorem; Mathlib.LinearAlgebra.Matrix.ToLin]  L0 defeq_inst n=342 spans=60/15
tries: [[0, 'defeq_inst']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_5}
  [CommSemiring x₀] [AddCommMonoid x₁] [Module x₀ x₁] [Fintype x₂] [DecidableEq x₂]
  (x₃ : Module.Basis x₂ x₀ x₁) (x₄ : x₂ × x₂ →₀ x₀) :
  (LinearEquiv.symm (Module.Basis.repr (Module.Basis.end x₃))) x₄ =
    (Matrix.toLin x₃ x₃) ((Finsupp.linearCombination x₀ ⇑(Matrix.stdBasis x₀ x₂ x₂)) x₄)
```


# sig|L1

## c=331738 LowerAdjoint.mk.sizeOf_spec  [theorem; Mathlib.Order.Closure]  L1 alpha n=212 spans=43/11
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_4} [Preorder x₀] [Preorder x₁]
  {x₂ : x₁ → x₀} [SizeOf x₀] [SizeOf x₁] (x₃ : x₀ → x₁) (h₀ : GaloisConnection x₃ x₂) :
  SizeOf.sizeOf { toFun := x₃, gc' := h₀ : LowerAdjoint x₂ } = 1
```

## c=309725 LieAlgebra.Extension.L  [projection; Mathlib.Algebra.Lie.Extension]  L1 alpha n=198 spans=30/6
tries: [[0, 'mismatch'], [1, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_4}
  [CommRing x₀] [LieRing x₁] [LieAlgebra x₀ x₁] [LieRing x₂] [LieAlgebra x₀ x₂]
  (x₃ : LieAlgebra.Extension.{u_1, u_2, u_4, u_5} x₀ x₁ x₂) : Type u_5
```

## c=64669 CategoryTheory.CechNerveTerminalFrom.wideCospan.limitIsoPi_hom_comp_pi_assoc  [theorem; Mathlib.AlgebraicTopology.CechNerve]  L1 defeq_inst n=1307 spans=109/30
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] [CategoryTheory.Limits.HasTerminal.{v, u} x₀] (x₁ : Type w)
  [CategoryTheory.Limits.HasFiniteProducts.{v, u} x₀] [Finite x₁] (x₂ : x₀) (x₃ : x₁) {x₄ : x₀}
  (x₅ : x₂ ⟶ x₄) :
  Eq (α :=
    CategoryTheory.Limits.limit.{w, w, v, u}
        (CategoryTheory.CechNerveTerminalFrom.wideCospan x₁ x₂) ⟶
      x₄)
    (CategoryTheory.CategoryStruct.comp (Y :=
        CategoryTheory.Limits.piObj.{w, v, u} fun (x_scmdb0 : x₁) ↦ x₂)
        (CategoryTheory.Iso.hom (CategoryTheory.CechNerveTerminalFrom.wideCospan.limitIsoPi x₁ x₂) :
          CategoryTheory.Limits.limit.{w, w, v, u}
              (CategoryTheory.CechNerveTerminalFrom.wideCospan x₁ x₂) ⟶
            CategoryTheory.Limits.piObj.{w, v, u} fun (x_scmdb0 : x₁) ↦ x₂)
        (CategoryTheory.Limits.Pi.π (fun (x₆ : x₁) ↦ x₂) x₃ ≫ x₅ :
          (CategoryTheory.Limits.piObj.{w, v, u} fun (x_scmdb0 : x₁) ↦ x₂) ⟶ x₄) :
      CategoryTheory.Limits.limit.{w, w, v, u}
          (CategoryTheory.CechNerveTerminalFrom.wideCospan x₁ x₂) ⟶
        x₄)
    (CategoryTheory.Limits.WidePullback.π (fun (x₇ : x₁) ↦ CategoryTheory.Limits.terminal.from x₂)
          x₃ ≫
        x₅ :
      CategoryTheory.Limits.limit.{w, w, v, u}
          (CategoryTheory.CechNerveTerminalFrom.wideCospan x₁ x₂) ⟶
        x₄)
```

## c=31179 AlgebraicGeometry.Scheme.Cover.LocallyDirected  [class; Mathlib.AlgebraicGeometry.Cover.Directed]  L1 alpha_norm n=384 spans=21/8
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
{x₀ : CategoryTheory.MorphismProperty AlgebraicGeometry.Scheme}
  {x₁ : AlgebraicGeometry.Scheme.{u}}
  (x₂ : AlgebraicGeometry.Scheme.Cover.{u_1, u} (AlgebraicGeometry.Scheme.precoverage x₀) x₁)
  [CategoryTheory.Category.{v_1, u_1}
      (CategoryTheory.PreZeroHypercover.I₀
        (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover x₂))] :
  Type (max (max u u_1) v_1)
```

## c=462841 SemiRingCat.Hom.casesOn  [def; Mathlib.Algebra.Category.Ring.Basic]  L1 defeq_inst n=150 spans=32/6
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
{x₀ x₁ : SemiRingCat.{u}} {x₂ : SemiRingCat.Hom x₀ x₁ → Sort u_1}
  (x₄ : SemiRingCat.Hom x₀ x₁) (x₅ : (x₆ : ↑x₀ →+* ↑x₁) → x₂ { hom' := x₆ }) : x₂ x₄
```

## c=29831 AlgebraicGeometry.LocallyRingedSpace.HasCoequalizer.imageBasicOpen  [def; Mathlib.Geometry.RingedSpace.LocallyRingedSpace.HasColimits]  L1 alpha n=764 spans=48/16
tries: [[0, 'mismatch'], [1, 'alpha']]
```
{x₀ x₁ : AlgebraicGeometry.LocallyRingedSpace.{v}} (x₂ x₃ : x₀ ⟶ x₁)
  (x₄ :
    TopologicalSpace.Opens
      ↑↑(AlgebraicGeometry.SheafedSpace.toPresheafedSpace
            (CategoryTheory.Limits.coequalizer (AlgebraicGeometry.LocallyRingedSpace.Hom.toShHom x₂)
              (AlgebraicGeometry.LocallyRingedSpace.Hom.toShHom x₃))))
  (x₅ :
    ↑(CategoryTheory.Functor.obj
        (AlgebraicGeometry.PresheafedSpace.presheaf
          (AlgebraicGeometry.SheafedSpace.toPresheafedSpace
            (CategoryTheory.Limits.coequalizer (AlgebraicGeometry.LocallyRingedSpace.Hom.toShHom x₂)
              (AlgebraicGeometry.LocallyRingedSpace.Hom.toShHom x₃))))
        (Opposite.op x₄))) :
  TopologicalSpace.Opens ↑(AlgebraicGeometry.LocallyRingedSpace.toTopCat x₁)
```

## c=60156 CategoryTheory.Adjunction.RightAdjointCommShift.iso_hom_app_assoc  [theorem; Mathlib.CategoryTheory.Shift.Adjunction]  L1 defeq_inst n=3997 spans=279/85
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [CategoryTheory.Category.{v_1, u_1} x₀]
  [CategoryTheory.Category.{v_2, u_2} x₁] {x₂ : CategoryTheory.Functor.{v_1, v_2, u_1, u_2} x₀ x₁}
  {x₃ : CategoryTheory.Functor.{v_2, v_1, u_2, u_1} x₁ x₀} (x₄ : x₂ ⊣ x₃) {x₅ : Type u_3}
  [AddGroup x₅] [CategoryTheory.HasShift.{v_1, u_1, u_3} x₀ x₅]
  [CategoryTheory.HasShift.{v_2, u_2, u_3} x₁ x₅] (x₆ x₇ : x₅) (h₀ : x₇ + x₆ = 0)
  [CategoryTheory.Functor.CommShift x₂ x₅] (x₈ : x₁) {x₉ : x₀}
  (x₁₀ :
    CategoryTheory.Functor.obj.{v_1, v_1, u_1, u_1} (CategoryTheory.shiftFunctor x₀ x₆)
        (CategoryTheory.Functor.obj x₃ x₈) ⟶
      x₉) :
  Eq (α :=
    CategoryTheory.Functor.obj x₃
        (CategoryTheory.Functor.obj.{v_2, v_2, u_2, u_2} (CategoryTheory.shiftFunctor x₁ x₆) x₈) ⟶
      x₉)
    (CategoryTheory.CategoryStruct.comp
      (CategoryTheory.NatTrans.app
        (CategoryTheory.Iso.hom (CategoryTheory.Adjunction.RightAdjointCommShift.iso x₄ x₆)) x₈)
      x₁₀)
    (CategoryTheory.CategoryStruct.comp (Y :=
      CategoryTheory.Functor.obj.{v_1, v_1, u_1, u_1} (CategoryTheory.shiftFunctor x₀ x₆)
        (CategoryTheory.Functor.obj.{v_1, v_1, u_1, u_1} (CategoryTheory.shiftFunctor x₀ x₇)
          (CategoryTheory.Functor.obj x₃
            (CategoryTheory.Functor.obj.{v_2, v_2, u_2, u_2} (CategoryTheory.shiftFunctor x₁ x₆)
              x₈))))
      (CategoryTheory.NatTrans.app
        (CategoryTheory.Iso.inv (CategoryTheory.shiftFunctorCompIsoId x₀ x₇ x₆ h₀))
        (CategoryTheory.Functor.obj x₃
          (CategoryTheory.Functor.obj.{v_2, v_2, u_2, u_2} (CategoryTheory.shiftFunctor x₁ x₆) x₈)))
      (CategoryTheory.CategoryStruct.comp
        (CategoryTheory.Functor.map (CategoryTheory.shiftFunctor x₀ x₆)
          (CategoryTheory.NatTrans.app (CategoryTheory.Adjunction.unit x₄)
            (CategoryTheory.Functor.obj.{v_1, v_1, u_1, u_1} (CategoryTheory.shiftFunctor x₀ x₇)
              (CategoryTheory.Functor.obj x₃
                (CategoryTheory.Functor.obj.{v_2, v_2, u_2, u_2} (CategoryTheory.shiftFunctor x₁ x₆)
                  x₈)))))
        (CategoryTheory.CategoryStruct.comp (Y :=
          CategoryTheory.Functor.obj.{v_1, v_1, u_1, u_1} (CategoryTheory.shiftFunctor x₀ x₆)
            (CategoryTheory.Functor.obj x₃
              (CategoryTheory.Functor.obj.{v_2, v_2, u_2, u_2} (CategoryTheory.shiftFunctor x₁ x₇)
                (CategoryTheory.Functor.obj x₂
                  (CategoryTheory.Functor.obj x₃
                    (CategoryTheory.Functor.obj.{v_2
…[truncated]
```

## c=255261 LawfulFix.recOn  [def; Mathlib.Control.LawfulFix]  L1 alpha n=310 spans=52/10
tries: [[0, 'binder_info_mismatch'], [1, 'alpha']]
```
{x₀ : Type u_3} [OmegaCompletePartialOrder x₀] {x₁ : LawfulFix x₀ → Sort u}
  (x₃ : LawfulFix x₀)
  (x₄ :
    [x₅ : Fix x₀] →
      (h₀ :
          ∀ {x₆ : x₀ → x₀},
            OmegaCompletePartialOrder.ωScottContinuous x₆ → Fix.fix x₆ = x₆ (Fix.fix x₆)) →
        x₁ { toFix := x₅, fix_eq := @h₀ }) :
  x₁ x₃
```

## c=139188 CochainComplex.HomComplex.Triplet.mk.noConfusion  [def; Mathlib.Algebra.Homology.HomotopyCategory.HomComplex]  L1 alpha n=249 spans=55/16
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : ℤ} {x₁ : Sort u} {x₂ x₃ : ℤ}
  {h₀ : x₂ + x₀ = x₃} {x₄ x₅ : ℤ} {h₁ : x₄ + x₀ = x₅}
  (h₂ :
    { p := x₂, q := x₃, hpq := h₀ : CochainComplex.HomComplex.Triplet x₀ } =
      { p := x₄, q := x₅, hpq := h₁ })
  (x₆ : x₂ = x₄ → x₃ = x₅ → x₁) : x₁
```

## c=473945 Set.vadd_set_sUnion  [theorem; Mathlib.Algebra.Group.Pointwise.Set.Lattice]  L1 alpha n=212 spans=35/11
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u_2} {x₁ : Type u_3} [VAdd x₀ x₁] (x₂ : x₀)
  (x₃ : Set (Set x₁)) :
  HVAdd.hVAdd (self := @instHVAdd _ _ Set.vaddSet) x₂ (⋃₀ x₃) =
    ⋃ x₄ ∈ x₃, HVAdd.hVAdd (self := @instHVAdd _ _ Set.vaddSet) x₂ x₄
```

## c=251925 IsTopologicalAddGroup.t2Space_iff_zero_closed  [theorem; Mathlib.Topology.Algebra.Group.Pointwise]  L1 alpha n=116 spans=21/8
tries: [[0, 'mismatch'], [1, 'alpha']]
```
{x₀ : Type w} [TopologicalSpace x₀] [AddGroup x₀]
  [IsTopologicalAddGroup x₀] : T2Space x₀ ↔ IsClosed (X := x₀) {0}
```

## c=540965 TopCat.presheafToTop  [def; Mathlib.Topology.Sheaves.PresheafOfFunctions]  L1 alpha n=54 spans=7/2
tries: [[0, 'mismatch'], [1, 'alpha']]
```
(x₀ x₁ : TopCat.{u_1}) : TopCat.Presheaf (Type u_1) x₀
```

## c=563807 WeierstrassCurve.Jacobian.Point.mk.injEq  [theorem; Mathlib.AlgebraicGeometry.EllipticCurve.Jacobian.Point]  L1 alpha n=449 spans=52/17
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type r} [CommRing x₀]
  {x₁ : WeierstrassCurve.Jacobian x₀} {x₂ : WeierstrassCurve.Jacobian.PointClass x₀}
  (h₀ : WeierstrassCurve.Jacobian.NonsingularLift x₁ x₂)
  (x₃ : WeierstrassCurve.Jacobian.PointClass x₀)
  (h₁ : WeierstrassCurve.Jacobian.NonsingularLift x₁ x₃) :
  ({ point := x₂, nonsingular := h₀ : WeierstrassCurve.Jacobian.Point x₁ } =
      { point := x₃, nonsingular := h₁ : WeierstrassCurve.Jacobian.Point x₁ }) =
    (x₂ = x₃)
```

## c=523120 SubMulAction.subtype  [def; Mathlib.GroupTheory.GroupAction.SubMulAction]  L1 alpha n=118 spans=20/4
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u} {x₁ : Type v} [SMul x₀ x₁] (x₂ : SubMulAction x₀ x₁) :
  MulActionHom.{u, u, v, v} (M := x₀) id (↥x₂) x₁
```

## c=114837 CategoryTheory.Presieve.pullbackArrows.casesOn  [def; Mathlib.CategoryTheory.Sites.Sieves]  L1 alpha n=627 spans=81/12
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ x₂ : x₀} {x₃ : x₂ ⟶ x₁}
  {x₄ : CategoryTheory.Presieve.{v₁, u₁} x₁} [CategoryTheory.Presieve.HasPullbacks x₄ x₃]
  {x₅ : ⦃x₆ : x₀⦄ → (x₇ : x₆ ⟶ x₂) → CategoryTheory.Presieve.pullbackArrows x₃ x₄ x₇ → Prop}
  ⦃x₈ : x₀⦄ {x₉ : x₈ ⟶ x₂} (h₁ : CategoryTheory.Presieve.pullbackArrows x₃ x₄ x₉)
  (h₂ :
    ∀ (x₁₀ : x₀) (x₁₁ : x₁₀ ⟶ x₁) (h₃ : x₄ x₁₁),
      x₅
        (@CategoryTheory.Limits.pullback.snd _ _ _ _ _ x₁₁ x₃
          (CategoryTheory.Presieve.hasPullback (R := x₄) x₃ h₃))
        (CategoryTheory.Presieve.pullbackArrows.mk (R := x₄) x₁₀ x₁₁ h₃)) :
  x₅ x₉ h₁
```

## c=81284 CategoryTheory.GrothendieckTopology.plusFunctor_obj  [theorem; Mathlib.CategoryTheory.Sites.Plus]  L1 alpha_norm n=724 spans=63/17
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] (x₁ : CategoryTheory.GrothendieckTopology.{v, u} x₀)
  (x₂ : Type w) [CategoryTheory.Category.{w', w} x₂]
  [∀ (x₃ : CategoryTheory.Functor.{v, w', u, w} x₀ᵒᵖ x₂) (x₄ : x₀)
      (x₅ : CategoryTheory.GrothendieckTopology.Cover x₁ x₄),
      CategoryTheory.Limits.HasMultiequalizer
        (CategoryTheory.GrothendieckTopology.Cover.index x₅ x₃)]
  [∀ (x₆ : x₀),
      CategoryTheory.Limits.HasColimitsOfShape (CategoryTheory.GrothendieckTopology.Cover x₁ x₆)ᵒᵖ
        x₂]
  (x₇ : CategoryTheory.Functor.{v, w', u, w} x₀ᵒᵖ x₂) :
  CategoryTheory.Functor.obj (CategoryTheory.GrothendieckTopology.plusFunctor x₁ x₂) x₇ =
    CategoryTheory.GrothendieckTopology.plusObj x₁ x₇
```

## c=95424 CategoryTheory.Limits.colim_map  [theorem; Mathlib.CategoryTheory.Limits.HasLimits]  L1 alpha_norm n=561 spans=49/17
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
{x₀ : Type u₁} [CategoryTheory.Category.{v₁, u₁} x₀]
  {x₁ : Type u} [CategoryTheory.Category.{v, u} x₁]
  [CategoryTheory.Limits.HasColimitsOfShape.{v₁, u₁, v, u} x₀ x₁]
  {x₂ x₃ : CategoryTheory.Functor.{v₁, v, u₁, u} x₀ x₁} (x₄ : x₂ ⟶ x₃) :
  Eq (α := CategoryTheory.Limits.colimit x₂ ⟶ CategoryTheory.Limits.colimit x₃)
    (CategoryTheory.Functor.map CategoryTheory.Limits.colim x₄ :
      CategoryTheory.Functor.obj CategoryTheory.Limits.colim x₂ ⟶
        CategoryTheory.Functor.obj CategoryTheory.Limits.colim x₃)
    (CategoryTheory.Limits.colimMap x₄)
```

## c=30229 AlgebraicGeometry.PresheafedSpace.GlueData.snd_invApp_t_app_assoc  [theorem; Mathlib.Geometry.RingedSpace.PresheafedSpace.Gluing]  L1 defeq_inst n=9623 spans=466/167
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] (x₁ : AlgebraicGeometry.PresheafedSpace.GlueData.{v, u} x₀)
  (x₂ x₃ x₄ : CategoryTheory.GlueData.J (AlgebraicGeometry.PresheafedSpace.GlueData.toGlueData x₁))
  (x₅ :
    TopologicalSpace.Opens
      ↑↑(CategoryTheory.Limits.pullback
            (CategoryTheory.GlueData.f (AlgebraicGeometry.PresheafedSpace.GlueData.toGlueData x₁) x₂
              x₃)
            (CategoryTheory.GlueData.f (AlgebraicGeometry.PresheafedSpace.GlueData.toGlueData x₁) x₂
              x₄)))
  {x₆ : x₀}
  (x₇ :
    CategoryTheory.Functor.obj
        (CategoryTheory.Functor.obj
          (TopCat.Presheaf.pushforward x₀
            (AlgebraicGeometry.PresheafedSpace.Hom.base
              (CategoryTheory.GlueData.t (AlgebraicGeometry.PresheafedSpace.GlueData.toGlueData x₁)
                x₄ x₂)))
          (AlgebraicGeometry.PresheafedSpace.presheaf
            (CategoryTheory.GlueData.V (AlgebraicGeometry.PresheafedSpace.GlueData.toGlueData x₁)
              (x₄, x₂))))
        (Opposite.op
          (CategoryTheory.Functor.obj
            (AlgebraicGeometry.PresheafedSpace.IsOpenImmersion.opensFunctor
              (CategoryTheory.Limits.pullback.snd
                (CategoryTheory.GlueData.f
                  (AlgebraicGeometry.PresheafedSpace.GlueData.toGlueData x₁) x₂ x₃)
                (CategoryTheory.GlueData.f
                  (AlgebraicGeometry.PresheafedSpace.GlueData.toGlueData x₁) x₂ x₄)))
            x₅)) ⟶
      x₆) :
  AlgebraicGeometry.PresheafedSpace.IsOpenImmersion.invApp
        (CategoryTheory.Limits.pullback.snd
          (CategoryTheory.GlueData.f (AlgebraicGeometry.PresheafedSpace.GlueData.toGlueData x₁) x₂
            x₃)
          (CategoryTheory.GlueData.f (AlgebraicGeometry.PresheafedSpace.GlueData.toGlueData x₁) x₂
            x₄))
        x₅ ≫
      CategoryTheory.NatTrans.app
          (AlgebraicGeometry.PresheafedSpace.Hom.c
            (CategoryTheory.GlueData.t (AlgebraicGeometry.PresheafedSpace.GlueData.toGlueData x₁) x₄
              x₂))
          (Opposite.op
            (CategoryTheory.Functor.obj
              (AlgebraicGeometry.PresheafedSpace.IsOpenImmersion.opensFunctor
                (CategoryTheory.Limits.pullback.snd
                  (CategoryTheory.GlueData.f
                    (AlgebraicGeometry.PresheafedSpace.GlueData.toGlueData x₁) x₂ x₃)
                  (CategoryTheory.GlueData.f
                    (AlgebraicGeometry.PresheafedSpace.GlueData.toGlueData x₁) x₂ x₄)))
    
…[truncated]
```

## c=84597 CategoryTheory.IsPullback.hasPullback_biprod_fst_biprod_snd  [instance; Mathlib.CategoryTheory.Limits.Shapes.Pullback.IsPullback.BicartesianSq]  L1 alpha n=434 spans=29/8
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] [CategoryTheory.Limits.HasZeroObject.{v₁, u₁} x₀]
  [CategoryTheory.Limits.HasZeroMorphisms.{v₁, u₁} x₀] {x₁ x₂ : x₀}
  [CategoryTheory.Limits.HasBinaryBiproduct.{v₁, u₁} x₁ x₂] :
  CategoryTheory.Limits.HasPullback.{v₁, u₁} (C := x₀) (X := x₁) (Y := x₂) (Z :=
    CategoryTheory.Limits.biprod.{v₁, u₁} x₁ x₂) CategoryTheory.Limits.biprod.inl
    CategoryTheory.Limits.biprod.inr
```

## c=30285 AlgebraicGeometry.PresheafedSpace.IsOpenImmersion.hasPullback_of_right  [instance; Mathlib.Geometry.RingedSpace.OpenImmersion]  L1 alpha_norm n=249 spans=27/6
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] {x₁ x₂ x₃ : AlgebraicGeometry.PresheafedSpace.{v, u, u_1} x₀}
  (x₄ : x₁ ⟶ x₃) [h₀ : AlgebraicGeometry.PresheafedSpace.IsOpenImmersion x₄] (x₅ : x₂ ⟶ x₃) :
  CategoryTheory.Limits.HasPullback x₅ x₄
```

## c=125378 CategoryTheory.StructuredArrow.ofDiagEquivalence  [def; Mathlib.CategoryTheory.Comma.Over.Basic]  L1 alpha n=309 spans=31/11
tries: [[0, 'mismatch'], [1, 'alpha']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] (x₁ : x₀ × x₀) :
  CategoryTheory.StructuredArrow.{v₁, v₁, u₁, u₁} x₁ (CategoryTheory.Functor.diag x₀) ≌
    CategoryTheory.StructuredArrow (C := CategoryTheory.Under.{v₁, u₁} (Prod.fst x₁)) (Prod.snd x₁)
      (CategoryTheory.Under.forget (Prod.fst x₁))
```

## c=61695 CategoryTheory.Bicategory.Adj.iso₂Mk_hom_τr  [theorem; Mathlib.CategoryTheory.Bicategory.Adjunction.Adj]  L1 defeq_inst n=702 spans=61/20
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
{x₀ : Type u}
  [CategoryTheory.Bicategory.{w, v, u} x₀] {x₁ x₂ : CategoryTheory.Bicategory.Adj.{w, v, u} x₀}
  {x₃ x₄ : x₁ ⟶ x₂}
  (x₅ : CategoryTheory.Bicategory.Adj.Hom.l x₃ ≅ CategoryTheory.Bicategory.Adj.Hom.l x₄)
  (x₆ : CategoryTheory.Bicategory.Adj.Hom.r x₄ ≅ CategoryTheory.Bicategory.Adj.Hom.r x₃)
  (h₀ :
    (CategoryTheory.Bicategory.conjugateEquiv (CategoryTheory.Bicategory.Adj.Hom.adj x₄)
          (CategoryTheory.Bicategory.Adj.Hom.adj x₃))
        (CategoryTheory.Iso.hom x₅) =
      CategoryTheory.Iso.hom x₆ := by
    cat_disch) :
  CategoryTheory.Bicategory.Adj.Hom₂.τr
      (CategoryTheory.Iso.hom (CategoryTheory.Bicategory.Adj.iso₂Mk x₅ x₆ h₀)) =
    CategoryTheory.Iso.hom x₆
```

## c=440480 Quiver.Path.addWeightOfEPs_nil  [theorem; Mathlib.Combinatorics.Quiver.Path.Weight]  L1 alpha n=181 spans=23/5
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u_1} [Quiver.{u_3, u_1} x₀]
  {x₁ : Type u_2} [AddMonoid x₁] (x₂ : x₀ → x₀ → x₁) (x₃ : x₀) :
  Quiver.Path.addWeightOfEPs.{u_1, u_2, u_3} x₂ (i := x₃) Quiver.Path.nil = 0
```

## c=10467 AddRightCancelSemigroup.mk.noConfusion  [def; Mathlib.Algebra.Group.Defs]  L1 alpha n=325 spans=42/10
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u} {x₁ : Sort u_1} {x₂ : AddSemigroup x₀}
  {h₀ : IsRightCancelAdd x₀} {x₃ : AddSemigroup x₀} {h₁ : IsRightCancelAdd x₀}
  (h₂ :
    Eq.{u + 1} (α := AddRightCancelSemigroup x₀) (AddRightCancelSemigroup.mk (toAddSemigroup := x₂))
      { toAddSemigroup := x₃, toIsRightCancelAdd := h₁ })
  (x₄ : x₂ ≍ x₃ → x₁) : x₁
```

## c=34692 AlgebraicGeometry.SheafedSpace.IsOpenImmersion.sheafedSpace_pullback_snd_of_left  [instance; Mathlib.Geometry.RingedSpace.OpenImmersion]  L1 alpha_norm n=341 spans=33/8
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
{x₀ : Type u} [CategoryTheory.Category.{v, u} x₀]
  {x₁ x₂ x₃ : AlgebraicGeometry.SheafedSpace.{u, v, u_1} x₀} (x₄ : x₁ ⟶ x₃) (x₅ : x₂ ⟶ x₃)
  [h₀ : AlgebraicGeometry.SheafedSpace.IsOpenImmersion x₄] :
  AlgebraicGeometry.SheafedSpace.IsOpenImmersion (X := CategoryTheory.Limits.pullback x₄ x₅)
    (CategoryTheory.Limits.pullback.snd x₄ x₅)
```


# sig|L2

## c=408977 Ordinal.preOmega  [def; Mathlib.SetTheory.Cardinal.Aleph]  L2 exact n=55 spans=4/3
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'exact']]
```
: OrderEmbedding.{u + 1, u + 1} Ordinal.{u} Ordinal.{u}
```

## c=93637 CategoryTheory.Limits.Types.binaryProductIso_inv_comp_fst_apply  [theorem; Mathlib.CategoryTheory.Limits.Types.Products]  L2 alpha n=497 spans=33/11
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'alpha']]
```
(x₀ x₁ : Type u)
  (x₂ : Prod.{u, u} x₀ x₁) :
  Eq.{u + 1}
    ((CategoryTheory.ConcreteCategory.hom.{u, u, u + 1, u} (FC := TypeCat.Fun.{u, u})
        CategoryTheory.Limits.prod.fst.{u, u + 1})
      ((CategoryTheory.ConcreteCategory.hom.{u, u, u + 1, u} (FC := TypeCat.Fun.{u, u})
            (CategoryTheory.Iso.inv.{u, u + 1}
              (CategoryTheory.Limits.Types.binaryProductIso.{u} x₀ x₁)))
          x₂ :
        CategoryTheory.Limits.prod.{u, u + 1} x₀ x₁))
    (Prod.fst.{u, u} x₂)
```

## c=34919 AlgebraicGeometry.Spec.toSheafedSpace  [def; Mathlib.AlgebraicGeometry.Spec]  L2 exact n=149 spans=8/5
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'exact']]
```
:
  CategoryTheory.Functor.{u, u, u + 1, u + 1} (Opposite.{u + 2} CommRingCat.{u})
    (AlgebraicGeometry.SheafedSpace.{u + 1, u, u} CommRingCat.{u})
```

## c=452841 RingCat.FilteredColimits.colimit  [def; Mathlib.Algebra.Category.Ring.FilteredColimits]  L2 alpha n=203 spans=14/5
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type v} [CategoryTheory.SmallCategory.{v} x₀]
  [CategoryTheory.IsFiltered.{v, v} x₀]
  (x₁ : CategoryTheory.Functor.{v, max u v, v, max (u + 1) (v + 1)} x₀ RingCat.{max v u}) :
  RingCat.{max v u}
```

## c=36442 AlgebraicGeometry.structurePresheafInCommRingCat  [def; Mathlib.AlgebraicGeometry.StructureSheaf]  L2 alpha n=126 spans=11/4
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
(x₀ : Type u) [CommRing.{u} x₀] :
  TopCat.Presheaf.{u, u, u + 1} CommRingCat.{u} (AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀)
```

## c=395908 NonemptyFinLinOrd.of  [def; Mathlib.Order.Category.NonemptyFinLinOrd]  L2 alpha n=109 spans=12/4
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
(x₀ : Type u_1) [Nonempty.{u_1 + 1} x₀] [Fintype.{u_1} x₀]
  [LinearOrder.{u_1} x₀] : NonemptyFinLinOrd.{u_1}
```

## c=190045 FinBddDistLat.instCategory  [instance; Mathlib.Order.Category.FinBddDistLat]  L2 exact n=54 spans=3/2
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'exact']]
```
: CategoryTheory.Category.{u, u + 1} FinBddDistLat.{u}
```

## c=463539 SemilatInfCat.of  [ctor; Mathlib.Order.Category.Semilat]  L2 alpha n=87 spans=11/3
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
(x₀ : Type u) [x₁ : SemilatticeInf.{u} x₀] [x₂ : OrderTop.{u} x₀] :
  SemilatInfCat.{u}
```

## c=109356 CategoryTheory.ObjectProperty.instEssentiallySmallOppositeOp  [instance; Mathlib.CategoryTheory.ObjectProperty.Small]  L2 alpha n=272 spans=17/5
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] (x₁ : CategoryTheory.ObjectProperty.{v, u} x₀)
  [CategoryTheory.ObjectProperty.EssentiallySmall.{w, v, u} x₁] :
  CategoryTheory.ObjectProperty.EssentiallySmall.{w, v, u}
    (CategoryTheory.ObjectProperty.op.{v, u} x₁)
```

## c=408992 Ordinal.pred  [def; Mathlib.SetTheory.Ordinal.Arithmetic]  L2 alpha n=36 spans=3/2
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
(x₀ : Ordinal.{u_4}) : Ordinal.{u_4}
```

## c=749113 ωCPO.instCoeSortType  [instance; Mathlib.Order.Category.OmegaCompletePartialOrder]  L2 exact n=50 spans=4/2
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'exact']]
```
: CoeSort.{u_1 + 2, u_1 + 2} ωCPO.{u_1} (Type u_1)
```

## c=114167 CategoryTheory.Presheaf.instIsIsoFunctorOfIsLeftKanExtensionOppositeType  [instance; Mathlib.CategoryTheory.Limits.Presheaf]  L2 alpha n=1171 spans=44/13
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'alpha']]
```
{x₀ : Type u₁} [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type u₂}
  [CategoryTheory.Category.{v₂, u₂} x₁] {x₂ : CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ x₁}
  [CategoryTheory.Functor.HasPointwiseLeftKanExtension.{v₁, u₁, max (max (max v₂ w) u₁) v₁,
        max (max (max (v₂ + 1) (w + 1)) u₁) (v₁ + 1), v₂, u₂}
      CategoryTheory.uliftYoneda.{max w v₂, v₁, u₁} x₂]
  (x₃ :
    CategoryTheory.Functor.{max (max (max u₁ v₁) v₂) w, v₂,
        max (max (max (max (max (v₁ + 1) (v₂ + 1)) (w + 1)) u₁) (max v₁ v₂) w) v₁, u₂}
      (CategoryTheory.Functor.{v₁, max (max v₁ v₂) w, u₁, max (max (v₁ + 1) (v₂ + 1)) (w + 1)}
        (Opposite.{u₁ + 1} x₀) (Type (max w v₁ v₂)))
      x₁)
  (x₄ :
    Quiver.Hom.{max u₁ v₂, max (max (max u₁ u₂) v₁) v₂} x₂
      (CategoryTheory.Functor.comp.{v₁, max (max (max u₁ v₁) v₂) w, v₂, u₁,
          max (max (max u₁ (v₁ + 1)) (v₂ + 1)) (w + 1), u₂}
        CategoryTheory.uliftYoneda.{max w v₂, v₁, u₁} x₃))
  [CategoryTheory.Functor.IsLeftKanExtension.{v₁, u₁, v₂, u₂, max (max (max u₁ v₁) v₂) w,
        max (max (max u₁ (v₁ + 1)) (v₂ + 1)) (w + 1)}
      x₃ x₄] :
  CategoryTheory.IsIso.{max u₁ v₂, max (max (max u₁ u₂) v₁) v₂} x₄
```

## c=81325 CategoryTheory.GrothendieckTopology.preservesLimits_diagramFunctor  [instance; Mathlib.CategoryTheory.Sites.LeftExact]  L2 alpha n=817 spans=53/13
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] {x₁ : CategoryTheory.GrothendieckTopology.{v, u} x₀}
  {x₂ : Type w} [CategoryTheory.Category.{t, w} x₂]
  [∀ (x₃ : CategoryTheory.Functor.{v, t, u, w} (Opposite.{u + 1} x₀) x₂) (x₄ : x₀)
      (x₅ : CategoryTheory.GrothendieckTopology.Cover.{v, u} x₁ x₄),
      CategoryTheory.Limits.HasMultiequalizer.{max u v, max u v, t, w}
        (CategoryTheory.GrothendieckTopology.Cover.index.{t, w, v, u} x₅ x₃)]
  (x₆ : x₀) [CategoryTheory.Limits.HasLimitsOfSize.{max t u v, max t u v, t, w} x₂] :
  CategoryTheory.Limits.PreservesLimits.{max t u, max (max t u) v, max (max (max t u) v) w,
      max (max (max t u) v) w}
    (C := CategoryTheory.Functor.{v, t, u, w} (Opposite.{u + 1} x₀) x₂)
    (CategoryTheory.GrothendieckTopology.diagramFunctor.{t, w, v, u} x₁ x₂ x₆)
```

## c=116807 CategoryTheory.Pseudofunctor.DescentDataAsCoalgebra.recOn  [def; Mathlib.CategoryTheory.Sites.Descent.DescentDataAsCoalgebra]  L2 defeq_inst n=10251 spans=325/97
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'defeq_inst']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀]
  {x₁ :
    CategoryTheory.Pseudofunctor.{v, max u' v', v, max u' v', u, max (u' + 1) (v' + 1)}
      (CategoryTheory.LocallyDiscrete.{u} (Opposite.{u + 1} x₀))
      (CategoryTheory.Bicategory.Adj.{max u' v', max u' v', max (u' + 1) (v' + 1)}
        CategoryTheory.Cat.{v', u'})}
  {x₂ : Type t} {x₃ : x₀} {x₄ : x₂ → x₀} {x₅ : (x₆ : x₂) → Quiver.Hom.{v, u} (x₄ x₆) x₃}
  {x₇ : CategoryTheory.Pseudofunctor.DescentDataAsCoalgebra.{t, v', v, u', u} x₁ x₅ → Sort u_1}
  (x₉ : CategoryTheory.Pseudofunctor.DescentDataAsCoalgebra.{t, v', v, u', u} x₁ x₅)
  (x₁₀ :
    (x₁₁ :
        (x₁₂ : x₂) →
          ↑(CategoryTheory.Bicategory.Adj.obj.{max u' v', max u' v', max (u' + 1) (v' + 1)}
              (Prefunctor.obj.{v, max u' v', u, max (u' + 1) (v' + 1)}
                (CategoryTheory.PrelaxFunctorStruct.toPrefunctor.{v, max u' v', v, max u' v', u,
                    max (u' + 1) (v' + 1)}
                  (CategoryTheory.PrelaxFunctor.toPrelaxFunctorStruct.{v, max u' v', v, max u' v',
                      u, max (u' + 1) (v' + 1)}
                    (CategoryTheory.Pseudofunctor.toPrelaxFunctor.{v, max u' v', v, max u' v', u,
                        max (u' + 1) (v' + 1)}
                      x₁)))
                (CategoryTheory.LocallyDiscrete.mk.{u} (Opposite.op.{u + 1} (x₄ x₁₂)))))) →
      (x₁₃ :
          (x₁₄ x₁₅ : x₂) →
            Quiver.Hom.{v', u'} (x₁₁ x₁₄)
              (CategoryTheory.Functor.obj.{v', v', u', u'}
                (CategoryTheory.Cat.Hom.toFunctor.{v', u'}
                  (CategoryTheory.Bicategory.Adj.Hom.l.{max u' v', max u' v', max (u' + 1) (v' + 1)}
                    (Prefunctor.map.{v, max u' v', u, max (u' + 1) (v' + 1)}
                      (CategoryTheory.PrelaxFunctorStruct.toPrefunctor.{v, max u' v', v, max u' v',
                          u, max (u' + 1) (v' + 1)}
                        (CategoryTheory.PrelaxFunctor.toPrelaxFunctorStruct.{v, max u' v', v,
                            max u' v', u, max (u' + 1) (v' + 1)}
                          (CategoryTheory.Pseudofunctor.toPrelaxFunctor.{v, max u' v', v, max u' v',
                              u, max (u' + 1) (v' + 1)}
                            x₁)))
                      (Quiver.Hom.toLoc.{v, u} (Quiver.Hom.op.{u, v} (x₅ x₁₄))))))
                (CategoryTheory.Functor.obj.{v', v', u', u'}
                  (CategoryTheory.Cat.Hom.toFunctor.{v', u'}
                    (CategoryTheory.Bicategory.Adj.Hom.
…[truncated]
```

## c=541815 TopPair.of  [def; Mathlib.Topology.Category.TopPair]  L2 defeq_inst n=334 spans=31/8
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'defeq_inst']]
```
{x₀ x₁ : TopCat.{u}} (x₂ : Quiver.Hom.{u, u + 1} x₀ x₁)
  (h₀ :
    Topology.IsEmbedding.{u, u} (X := ↑x₀) (Y := ↑x₁)
      ⇑(CategoryTheory.ConcreteCategory.hom.{u, u, u + 1, u} (FC :=
          fun (x_scmdb0 x_scmdb1 : TopCat.{u}) ↦ ContinuousMap.{u, u} ↑x_scmdb0 ↑x_scmdb1) (CC :=
          TopCat.carrier.{u}) x₂)) :
  TopPair.{u}
```

## c=23477 AlgCat.forget₂Module_preservesLimitsOfSize  [instance; Mathlib.Algebra.Category.AlgCat.Limits]  L2 defeq_inst n=561 spans=46/13
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'defeq_inst']]
```
{x₀ : Type u} [CommRing.{u} x₀]
  [UnivLE.{v, w}] :
  CategoryTheory.Limits.PreservesLimitsOfSize.{t, v, w, w, max u (w + 1), max u (w + 1)}
    (CategoryTheory.forget₂.{w, w, max (w + 1) u, w, w, max (w + 1) u, w} (AlgCat.{w, u} x₀) (FC :=
      fun (x_scmdb0 x_scmdb1 : AlgCat.{w, u} x₀) ↦ AlgHom.{u, w, w} x₀ ↑x_scmdb0 ↑x_scmdb1) (CC :=
      AlgCat.carrier.{w, u}) (ModuleCat.{w, u} x₀) (FD :=
      fun (x_scmdb4 x_scmdb5 : ModuleCat.{w, u} x₀) ↦
      LinearMap.{u, u, w, w} (RingHom.id.{u} x₀) ↑x_scmdb4 ↑x_scmdb5) (CD :=
      ModuleCat.carrier.{w, u}))
```

## c=215940 GrpCat.instCoeMonCat  [instance; Mathlib.Algebra.Category.Grp.Basic]  L2 exact n=42 spans=4/3
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'exact']]
```
: Coe.{u + 2, u + 2} GrpCat.{u} MonCat.{u}
```

## c=117079 CategoryTheory.Pseudofunctor.StrongTrans.categoryStruct  [instance; Mathlib.CategoryTheory.Bicategory.NaturalTransformation.Pseudo]  L2 alpha n=304 spans=16/4
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type u₁}
  [CategoryTheory.Bicategory.{w₁, v₁, u₁} x₀] {x₁ : Type u₂}
  [CategoryTheory.Bicategory.{w₂, v₂, u₂} x₁] :
  CategoryTheory.CategoryStruct.{max (max (max u₁ v₂) v₁) w₂,
      max (max (max (max (max u₂ u₁) v₂) v₁) w₂) w₁}
    (CategoryTheory.Pseudofunctor.{w₁, w₂, v₁, v₂, u₁, u₂} x₀ x₁)
```

## c=109355 CategoryTheory.ObjectProperty.instEssentiallySmallOfSmall  [instance; Mathlib.CategoryTheory.ObjectProperty.Small]  L2 alpha n=215 spans=15/4
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] (x₁ : CategoryTheory.ObjectProperty.{v, u} x₀)
  [CategoryTheory.ObjectProperty.Small.{w, v, u} x₁] :
  CategoryTheory.ObjectProperty.EssentiallySmall.{w, v, u} x₁
```

## c=116659 CategoryTheory.Pseudofunctor.DescentData'.pullHom'.congr_simp  [theorem; Mathlib.CategoryTheory.Sites.Descent.DescentDataPrime]  L2 defeq_inst n=3610 spans=236/52
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'defeq_inst']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀]
  {x₁ :
    CategoryTheory.Pseudofunctor.{v, max u' v', v, max u' v', u, max (u' + 1) (v' + 1)}
      (CategoryTheory.LocallyDiscrete.{u} (Opposite.{u + 1} x₀)) CategoryTheory.Cat.{v', u'}}
  {x₂ : Type t} {x₃ : x₀} {x₄ : x₂ → x₀} {x₅ : (x₆ : x₂) → Quiver.Hom.{v, u} (x₄ x₆) x₃}
  {x₇ : (x₈ x₉ : x₂) → CategoryTheory.Limits.ChosenPullback.{v, u} (x₅ x₈) (x₅ x₉)}
  {x₁₀ x₁₂ :
    (x₁₃ : x₂) →
      ↑(Prefunctor.obj.{v, max u' v', u, max (u' + 1) (v' + 1)}
          (CategoryTheory.PrelaxFunctorStruct.toPrefunctor.{v, max u' v', v, max u' v', u,
              max (u' + 1) (v' + 1)}
            (CategoryTheory.PrelaxFunctor.toPrelaxFunctorStruct.{v, max u' v', v, max u' v', u,
                max (u' + 1) (v' + 1)}
              (CategoryTheory.Pseudofunctor.toPrelaxFunctor.{v, max u' v', v, max u' v', u,
                  max (u' + 1) (v' + 1)}
                x₁)))
          (CategoryTheory.LocallyDiscrete.mk.{u} (Opposite.op.{u + 1} (x₄ x₁₃))))}
  (x₁₄ x₁₇ :
    (x₁₈ x₁₉ : x₂) →
      Quiver.Hom.{v', u'}
        (CategoryTheory.Functor.obj.{v', v', u', u'}
          (CategoryTheory.Cat.Hom.toFunctor.{v', u'}
            (Prefunctor.map.{v, max u' v', u, max (u' + 1) (v' + 1)}
              (CategoryTheory.PrelaxFunctorStruct.toPrefunctor.{v, max u' v', v, max u' v', u,
                  max (u' + 1) (v' + 1)}
                (CategoryTheory.PrelaxFunctor.toPrelaxFunctorStruct.{v, max u' v', v, max u' v', u,
                    max (u' + 1) (v' + 1)}
                  (CategoryTheory.Pseudofunctor.toPrelaxFunctor.{v, max u' v', v, max u' v', u,
                      max (u' + 1) (v' + 1)}
                    x₁)))
              (Quiver.Hom.toLoc.{v, u}
                (Quiver.Hom.op.{u, v}
                  (CategoryTheory.Limits.ChosenPullback.p₁.{v, u} (x₇ x₁₈ x₁₉))))))
          (x₁₀ x₁₈))
        (CategoryTheory.Functor.obj.{v', v', u', u'}
          (CategoryTheory.Cat.Hom.toFunctor.{v', u'}
            (Prefunctor.map.{v, max u' v', u, max (u' + 1) (v' + 1)}
              (CategoryTheory.PrelaxFunctorStruct.toPrefunctor.{v, max u' v', v, max u' v', u,
                  max (u' + 1) (v' + 1)}
                (CategoryTheory.PrelaxFunctor.toPrelaxFunctorStruct.{v, max u' v', v, max u' v', u,
                    max (u' + 1) (v' + 1)}
                  (CategoryTheory.Pseudofunctor.toPrelaxFunctor.{v, max u' v', v, max u' v', u,
                      max (u' + 1) (v' + 1)}
                    x₁)))
      
…[truncated]
```

## c=717785 groupHomology.H0  [def; Mathlib.RepresentationTheory.Homological.GroupHomology.LowDegree]  L2 alpha n=100 spans=17/4
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ x₁ : Type u} [CommRing.{u} x₀] [Group.{u} x₁] (x₂ : Rep.{u, u, u} x₀ x₁) :
  ModuleCat.{u, u} x₀
```

## c=116732 CategoryTheory.Pseudofunctor.DescentDataAsCoalgebra.Hom.mk.congr_simp  [theorem; Mathlib.CategoryTheory.Sites.Descent.DescentDataAsCoalgebra]  L2 defeq_inst n=5807 spans=229/65
tries: [[0, 'elab_error'], [1, 'mismatch'], [2, 'defeq_inst']]
```
{x₀ : Type u} [CategoryTheory.Category.{v, u} x₀]
  {x₁ :
    CategoryTheory.Pseudofunctor.{v, max u' v', v, max u' v', u, max (u' + 1) (v' + 1)}
      (CategoryTheory.LocallyDiscrete.{u} (Opposite.{u + 1} x₀))
      (CategoryTheory.Bicategory.Adj.{max u' v', max u' v', max (u' + 1) (v' + 1)}
        CategoryTheory.Cat.{v', u'})}
  {x₂ : Type t} {x₃ : x₀} {x₄ : x₂ → x₀} {x₅ : (x₆ : x₂) → Quiver.Hom.{v, u} (x₄ x₆) x₃}
  {x₇ x₈ : CategoryTheory.Pseudofunctor.DescentDataAsCoalgebra.{t, v', v, u', u} x₁ x₅}
  (x₉ x₁₁ :
    (x₁₂ : x₂) →
      Quiver.Hom.{v', u'}
        (CategoryTheory.Pseudofunctor.DescentDataAsCoalgebra.obj.{t, v', v, u', u} x₇ x₁₂)
        (CategoryTheory.Pseudofunctor.DescentDataAsCoalgebra.obj.{t, v', v, u', u} x₈ x₁₂))
  (h₀ : Eq.{max (t + 1) (v' + 1)} x₉ x₁₁)
  (h₁ :
    ∀ (x₁₃ x₁₄ : x₂),
      Eq.{v' + 1}
        (CategoryTheory.CategoryStruct.comp.{v', u'}
          (CategoryTheory.Pseudofunctor.DescentDataAsCoalgebra.hom.{t, v', v, u', u} x₇ x₁₃ x₁₄)
          (CategoryTheory.Functor.map.{v', v', u', u'}
            (CategoryTheory.Cat.Hom.toFunctor.{v', u'}
              (CategoryTheory.Bicategory.Adj.Hom.l.{max u' v', max u' v', max (u' + 1) (v' + 1)}
                (Prefunctor.map.{v, max u' v', u, max (u' + 1) (v' + 1)}
                  (CategoryTheory.PrelaxFunctorStruct.toPrefunctor.{v, max u' v', v, max u' v', u,
                      max (u' + 1) (v' + 1)}
                    (CategoryTheory.PrelaxFunctor.toPrelaxFunctorStruct.{v, max u' v', v, max u' v',
                        u, max (u' + 1) (v' + 1)}
                      (CategoryTheory.Pseudofunctor.toPrelaxFunctor.{v, max u' v', v, max u' v', u,
                          max (u' + 1) (v' + 1)}
                        x₁)))
                  (Quiver.Hom.toLoc.{v, u} (Quiver.Hom.op.{u, v} (x₅ x₁₃))))))
            (CategoryTheory.Functor.map.{v', v', u', u'}
              (CategoryTheory.Cat.Hom.toFunctor.{v', u'}
                (CategoryTheory.Bicategory.Adj.Hom.r.{max u' v', max u' v', max (u' + 1) (v' + 1)}
                  (Prefunctor.map.{v, max u' v', u, max (u' + 1) (v' + 1)}
                    (CategoryTheory.PrelaxFunctorStruct.toPrefunctor.{v, max u' v', v, max u' v', u,
                        max (u' + 1) (v' + 1)}
                      (CategoryTheory.PrelaxFunctor.toPrelaxFunctorStruct.{v, max u' v', v,
                          max u' v', u, max (u' + 1) (v' + 1)}
                        (CategoryTheory.Pseudofunctor.toPrelaxFunctor.{v, max u' v', v, m
…[truncated]
```

## c=141148 CommAlgCat.FiniteEtale.fiber  [def; Mathlib.RingTheory.Etale.Finite]  L2 alpha n=254 spans=22/7
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
(x₀ : Type u) [CommRing.{u} x₀] (x₁ : Type w) [Field.{w} x₁]
  [Algebra.{u, w} x₀ x₁] :
  CategoryTheory.Functor.{v, max v w, max u (v + 1), max (v + 1) (w + 1)}
    (Opposite.{max (v + 2) (u + 1)} (CommAlgCat.FiniteEtale.{v, u} x₀)) FintypeCat.{max v w}
```

## c=570016 ZFSet.sep  [def; Mathlib.SetTheory.ZFC.Basic]  L2 alpha n=53 spans=7/3
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
(x₀ : ZFSet.{u_1} → Prop) : ZFSet.{u_1} → ZFSet.{u_1}
```

## c=79759 CategoryTheory.GradedObject.mapBifunctorObjSingle₀ObjIsInitial  [def; Mathlib.CategoryTheory.GradedObject.Unitor]  L2 alpha_norm n=1389 spans=83/21
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3} {x₃ : Type u_4}
  [CategoryTheory.Category.{v_1, u_1} x₀] [CategoryTheory.Category.{v_2, u_2} x₁] [Zero.{u_3} x₂]
  [DecidableEq.{u_3 + 1} x₂] [CategoryTheory.Limits.HasInitial.{v_1, u_1} x₀]
  (x₄ :
    CategoryTheory.Functor.{v_1, max u_2 v_2, u_1, max u_2 v_2} x₀
      (CategoryTheory.Functor.{v_2, v_2, u_2, u_2} x₁ x₁))
  (x₅ : x₀)
  [∀ (x₆ : x₁),
      CategoryTheory.Limits.PreservesColimit.{0, 0, v_1, v_2, u_1, u_2}
        (CategoryTheory.Functor.empty.{0, v_1, u_1} x₀)
        (CategoryTheory.Functor.obj.{v_2, max u_1 v_2, u_2, max (max (max u_1 u_2) v_1) v_2}
          (CategoryTheory.Functor.flip.{v_1, v_2, v_2, u_1, u_2, u_2} x₄) x₆)]
  (x₇ : CategoryTheory.GradedObject.{u_4, u_2} x₃ x₁) (x₈ : Prod.{u_3, u_4} x₂ x₃)
  (h₀ : Ne.{u_3 + 1} (Prod.fst.{u_3, u_4} x₈) 0) :
  CategoryTheory.Limits.IsInitial.{v_2, u_2}
    (CategoryTheory.Functor.obj.{max u_4 v_2, max (max u_3 u_4) v_2, max u_2 u_4,
        max (max u_2 u_3) u_4}
      (CategoryTheory.Functor.obj.{max u_3 v_1, max (max (max u_2 u_3) u_4) v_2, max u_1 u_3,
          max (max (max u_2 u_3) u_4) v_2}
        (CategoryTheory.GradedObject.mapBifunctor.{v_1, u_1, v_2, u_2, v_2, u_2, u_3, u_4} x₄ x₂ x₃)
        (CategoryTheory.Functor.obj.{v_1, max u_3 v_1, u_1, max u_3 u_1}
          (CategoryTheory.GradedObject.single₀.{u_3, v_1, u_1} x₂) x₅))
      x₇ x₈)
```


# sig|L3

## c=439272 QuadraticModuleCat.instMonoidalCategory.tensorObj  [def; Mathlib.LinearAlgebra.QuadraticForm.QuadraticModuleCat.Monoidal]  L3 alpha n=129 spans=17/4
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u} [CommRing.{u} x₀]
  [Invertible.{u} (2 : x₀)] (x₁ x₂ : QuadraticModuleCat.{u, u} x₀) : QuadraticModuleCat.{u, u} x₀
```

## c=442208 RCLike.I_mul_I_ax  [projection; Mathlib.Analysis.RCLike.Basic]  L3 defeq_inst n=201 spans=24/9
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'defeq_inst']]
```
{x₀ : semiOutParam.{u_1 + 2} (Type u_1)} [x₁ : RCLike.{u_1} x₀] :
  Eq.{u_1 + 1} RCLike.I.{u_1} (0 : x₀) ∨
    Eq.{u_1 + 1} (HMul.hMul.{u_1, u_1, u_1} (α := x₀) RCLike.I.{u_1} RCLike.I.{u_1}) (-1 : x₀)
```

## c=716179 finsum_zero  [theorem; Mathlib.Algebra.BigOperators.Finprod]  L3 alpha n=107 spans=18/4
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_2} {x₁ : Sort u_4} [AddCommMonoid.{u_2} x₀] :
  Eq.{u_2 + 1} (∑ᶠ (x₂ : x₁), (0 : x₀)) (0 : x₀)
```

## c=343574 Matrix.SpecialLinearGroup.center_equiv_rootsOfUnity'_symm_apply_coe_coe  [theorem; Mathlib.LinearAlgebra.Matrix.SpecialLinearGroup]  L3 alpha n=630 spans=67/16
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u}
  [DecidableEq.{u + 1} x₀] [Fintype.{u} x₀] {x₁ : Type v} [CommRing.{v} x₁] (x₂ : x₀)
  (x₃ : ↥(rootsOfUnity.{v} (Fintype.card.{u} x₀) x₁)) :
  Eq.{(max u v) + 1}
    (↑(↑((MulEquiv.symm.{max u v, v}
                  (Matrix.SpecialLinearGroup.center_equiv_rootsOfUnity'.{u, v} x₂) :
                ↥(rootsOfUnity.{v} (Fintype.card.{u} x₀) x₁) →
                  ↥(Subgroup.center.{max v u} (Matrix.SpecialLinearGroup.{u, v} x₀ x₁)))
              x₃) :
          Matrix.SpecialLinearGroup.{u, v} x₀ x₁) :
      Matrix.{u, u, v} x₀ x₀ x₁)
    (HSMul.hSMul.{v, max u v, max u v} x₃ (1 : Matrix.{u, u, v} x₀ x₀ x₁))
```

## c=383921 MvQPF.repr  [projection; Mathlib.Data.QPF.Multivariate.Basic]  L3 alpha n=154 spans=31/6
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : ℕ} {x₁ : TypeVec.{u} x₀ → Type u_1} [x₂ : MvQPF.{u, u_1} x₁]
  {x₃ : TypeVec.{u} x₀} : x₁ x₃ → (↑(MvQPF.P.{u, u_1} x₁) : TypeVec.{u} x₀ → Type u) x₃
```

## c=11543 AddSubgroup.isOpen_mono  [theorem; Mathlib.Topology.Algebra.OpenSubgroup]  L3 defeq_inst n=235 spans=36/9
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'defeq_inst']]
```
{x₀ : Type u_1} [AddGroup.{u_1} x₀] [TopologicalSpace.{u_1} x₀]
  [SeparatelyContinuousAdd.{u_1} x₀] {x₁ x₂ : AddSubgroup.{u_1} x₀} (h₀ : LE.le.{u_1} x₁ x₂)
  (h₁ : IsOpen.{u_1} (↑x₁ : Set.{u_1} x₀)) : IsOpen.{u_1} (↑x₂ : Set.{u_1} x₀)
```

## c=90100 CategoryTheory.Limits.FormalCoproduct.isLimitPullbackCone  [def; Mathlib.CategoryTheory.Limits.FormalCoproducts.Basic]  L3 alpha n=1496 spans=96/27
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] {x₁ x₂ x₃ : CategoryTheory.Limits.FormalCoproduct.{w, u} x₀}
  (x₄ : Quiver.Hom.{max v w, max u (w + 1)} x₁ x₃) (x₅ : Quiver.Hom.{max v w, max u (w + 1)} x₂ x₃)
  (x₆ :
    (x₇ :
        Function.Pullback.{w, w + 1, w} (CategoryTheory.Limits.FormalCoproduct.Hom.f.{w, v, u} x₄)
          (CategoryTheory.Limits.FormalCoproduct.Hom.f.{w, v, u} x₅)) →
      CategoryTheory.Limits.PullbackCone.{v, u}
        (CategoryTheory.CategoryStruct.comp.{v, u}
          (CategoryTheory.Limits.FormalCoproduct.Hom.φ.{w, v, u} x₄
            (Prod.fst.{w, w}
              (↑x₇ :
                Prod.{w, w} (CategoryTheory.Limits.FormalCoproduct.I.{w, u} x₁)
                  (CategoryTheory.Limits.FormalCoproduct.I.{w, u} x₂))))
          (CategoryTheory.eqToHom.{v, u} (_proof_107.{u, w, v} x₄ x₅ x₇)))
        (CategoryTheory.Limits.FormalCoproduct.Hom.φ.{w, v, u} x₅
          (Prod.snd.{w, w}
            (↑x₇ :
              Prod.{w, w} (CategoryTheory.Limits.FormalCoproduct.I.{w, u} x₁)
                (CategoryTheory.Limits.FormalCoproduct.I.{w, u} x₂)))))
  (x₈ :
    (x₉ :
        Function.Pullback.{w, w + 1, w} (CategoryTheory.Limits.FormalCoproduct.Hom.f.{w, v, u} x₄)
          (CategoryTheory.Limits.FormalCoproduct.Hom.f.{w, v, u} x₅)) →
      CategoryTheory.Limits.IsLimit.{0, v, 0, u} (x₆ x₉)) :
  CategoryTheory.Limits.IsLimit.{0, max v w, 0, max u (w + 1)}
    (CategoryTheory.Limits.FormalCoproduct.pullbackCone.{w, v, u} x₄ x₅ x₆)
```

## c=343280 Matrix.IsTotallyUnimodular.fromRows_one  [theorem; Mathlib.LinearAlgebra.Matrix.Determinant.TotallyUnimodular]  L3 alpha n=330 spans=33/7
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_3}
  {x₂ : Type u_5} [CommRing.{u_5} x₂] [DecidableEq.{u_3 + 1} x₁]
  (x₃ : Matrix.{u_1, u_3, u_5} x₀ x₁ x₂) :
  Matrix.IsTotallyUnimodular.{u_1, u_3, u_5} x₃ →
    Matrix.IsTotallyUnimodular.{max u_1 u_3, u_3, u_5}
      (Matrix.fromRows.{u_5, u_1, u_3, u_3} x₃ (1 : Matrix.{u_3, u_3, u_5} x₁ x₁ x₂))
```

## c=401816 OpenPartialHomeomorph.restr_symm_apply  [theorem; Mathlib.Topology.OpenPartialHomeomorph.IsImage]  L3 alpha n=360 spans=38/8
tries: [[0, 'binder_info_mismatch'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_3}
  [TopologicalSpace.{u_1} x₀] [TopologicalSpace.{u_3} x₁]
  (x₂ : OpenPartialHomeomorph.{u_1, u_3} x₀ x₁) (x₃ : Set.{u_1} x₀) :
  Eq.{max (u_1 + 1) (u_3 + 1)}
    (↑(OpenPartialHomeomorph.symm.{u_1, u_3} (OpenPartialHomeomorph.restr.{u_1, u_3} x₂ x₃)) :
      x₁ → x₀)
    (↑(OpenPartialHomeomorph.symm.{u_1, u_3} x₂) : x₁ → x₀)
```

## c=14441 AddUnits.val_eq_zero  [theorem; Mathlib.Algebra.Group.Units.Defs]  L3 alpha n=128 spans=24/6
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'alpha']]
```
{x₀ : Type u} [AddMonoid.{u} x₀] {x₁ : AddUnits.{u} x₀} :
  Eq.{u + 1} (↑x₁ : x₀) (0 : x₀) ↔ Eq.{u + 1} x₁ (0 : AddUnits.{u} x₀)
```

## c=247436 IsLocalization.disjoint_comap_iff  [theorem; Mathlib.RingTheory.Localization.Ideal]  L3 alpha n=317 spans=46/13
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} [CommSemiring.{u_1} x₀]
  (x₁ : Submonoid.{u_1} x₀) (x₂ : Type u_2) [CommSemiring.{u_2} x₂] [Algebra.{u_1, u_2} x₀ x₂]
  [IsLocalization.{u_1, u_2} x₁ x₂] (x₃ : Ideal.{u_2} x₂) :
  Disjoint.{u_1} (↑x₁ : Set.{u_1} x₀) (↑(Ideal.under.{u_1, u_2} x₀ x₃) : Set.{u_1} x₀) ↔
    Ne.{u_2 + 1} x₃ Top.top.{u_2}
```

## c=78520 CategoryTheory.Functor.sectionsEquivHom_apply_app  [theorem; Mathlib.CategoryTheory.Yoneda]  L3 alpha_norm n=1478 spans=88/21
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha_norm']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀]
  (x₁ : CategoryTheory.Functor.{v₁, u₂, u₁, u₂ + 1} x₀ (Type u₂)) (x₂ : Type u₂)
  [Unique.{u₂ + 1} x₂]
  (x₃ : (↑(CategoryTheory.Functor.sections.{v₁, u₂, u₁} x₁) : Type (max u₁ u₂))) (x₄ : x₀) :
  Eq.{u₂ + 1} (α :=
    Quiver.Hom.{u₂, u₂ + 1}
      (CategoryTheory.Functor.obj.{v₁, u₂, u₁, u₂ + 1}
        (CategoryTheory.Functor.obj.{u₂, max u₁ u₂, u₂ + 1, max (max (max u₁ v₁) (u₂ + 1)) u₂}
          (CategoryTheory.Functor.const.{v₁, u₂, u₁, u₂ + 1} x₀) x₂)
        x₄)
      (CategoryTheory.Functor.obj.{v₁, u₂, u₁, u₂ + 1} x₁ x₄))
    (CategoryTheory.NatTrans.app.{v₁, u₂, u₁, u₂ + 1}
      ((CategoryTheory.Functor.sectionsEquivHom.{v₁, u₁, u₂} x₁ x₂ :
          (↑(CategoryTheory.Functor.sections.{v₁, u₂, u₁} x₁) : Type (max u₁ u₂)) →
            Quiver.Hom.{max u₁ u₂, max (max (max u₁ v₁) (u₂ + 1)) u₂}
              (CategoryTheory.Functor.obj.{u₂, max u₁ u₂, u₂ + 1, max (max (max u₁ v₁) (u₂ + 1)) u₂}
                (CategoryTheory.Functor.const.{v₁, u₂, u₁, u₂ + 1} x₀) x₂)
              x₁)
        x₃)
      x₄)
    (TypeCat.ofHom.{u₂}
      fun
        (x₅ :
          CategoryTheory.Functor.obj.{v₁, u₂, u₁, u₂ + 1}
            (CategoryTheory.Functor.obj.{u₂, max u₁ u₂, u₂ + 1, max (max (max u₁ v₁) (u₂ + 1)) u₂}
              (CategoryTheory.Functor.const.{v₁, u₂, u₁, u₂ + 1} x₀) x₂)
            x₄) ↦
      (↑x₃ : (x_scmdb3 : x₀) → CategoryTheory.Functor.obj.{v₁, u₂, u₁, u₂ + 1} x₁ x_scmdb3) x₄)
```

## c=723696 instIsManifoldRealEuclideanSpaceFinOfNatNatEuclideanHalfSpaceModelWithCornersEuclideanHalfSpaceElemIcc  [instance; Mathlib.Geometry.Manifold.Instances.Real]  L3 alpha n=143 spans=23/10
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : WithTop.{0} ℕ∞} :
  IsManifold.{0, 0, 0, 0} (H := EuclideanHalfSpace (1 : ℕ)) (𝓡∂ (1 : ℕ)) x₀
    (↑(Set.Icc.{0} (0 : ℝ) (1 : ℝ)) : Type)
```

## c=743645 spinGroup.val_toUnits_apply  [theorem; Mathlib.LinearAlgebra.CliffordAlgebra.SpinGroup]  L3 alpha_norm n=432 spans=48/12
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha_norm']]
```
{x₀ : Type u_1} [CommRing.{u_1} x₀] {x₁ : Type u_2}
  [AddCommGroup.{u_2} x₁] [Module.{u_1, u_2} x₀ x₁] {x₂ : QuadraticForm.{u_1, u_2} x₀ x₁}
  (x₃ : ↥(spinGroup.{u_1, u_2} x₂)) :
  Eq.{(max u_1 u_2) + 1}
    (↑((spinGroup.toUnits.{u_1, u_2} :
            ↥(spinGroup.{u_1, u_2} x₂) → Units.{max u_2 u_1} (CliffordAlgebra.{u_1, u_2} x₂))
          x₃) :
      CliffordAlgebra.{u_1, u_2} x₂)
    (↑x₃ : CliffordAlgebra.{u_1, u_2} x₂)
```

## c=453874 RingEquiv.nonUnitalSubsemiringMap_symm_apply_coe  [theorem; Mathlib.RingTheory.NonUnitalSubsemiring.Basic]  L3 defeq_inst n=728 spans=77/15
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'defeq_inst']]
```
{x₀ : Type u} {x₁ : Type v}
  [NonUnitalNonAssocSemiring.{u} x₀] [NonUnitalNonAssocSemiring.{v} x₁]
  (x₂ : RingEquiv.{u, v} x₀ x₁) (x₃ : NonUnitalSubsemiring.{u} x₀)
  (x₄ :
    (↑(Set.image.{u, v}
          (⇑(↑(RingEquiv.toAddEquiv.{u, v} x₂) : Equiv.{u + 1, v + 1} x₀ x₁) : x₀ → x₁)
          (↑(NonUnitalSubsemiring.toAddSubmonoid.{u} x₃) : Set.{u} x₀)) :
      Type v)) :
  Eq.{u + 1} (α := x₀)
    ((↑((RingEquiv.symm.{u, v} (RingEquiv.nonUnitalSubsemiringMap.{u, v} x₂ x₃) :
              ↥(NonUnitalSubsemiring.map.{u, v, max u v} (RingEquiv.toNonUnitalRingHom.{u, v} x₂)
                    x₃) →
                ↥x₃)
            x₄) :
        x₀) :
      x₀)
    ((RingEquiv.symm.{u, v} x₂ : x₁ → x₀) (↑x₄ : x₁) : x₀)
```

## c=11544 AddSubgroup.isOpen_of_isClosed_of_finiteIndex  [theorem; Mathlib.Topology.Algebra.Group.ClosedSubgroup]  L3 defeq_inst n=226 spans=33/9
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'defeq_inst']]
```
{x₀ : Type u} [AddGroup.{u} x₀]
  [TopologicalSpace.{u} x₀] [SeparatelyContinuousAdd.{u} x₀] (x₁ : AddSubgroup.{u} x₀)
  [AddSubgroup.FiniteIndex.{u} x₁] (h₀ : IsClosed.{u} (↑x₁ : Set.{u} x₀)) :
  IsOpen.{u} (↑x₁ : Set.{u} x₀)
```

## c=10616 AddSemigrp.addEquiv_coe_eq  [theorem; Mathlib.Algebra.Category.Semigrp.Basic]  L3 defeq_inst n=324 spans=40/10
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'defeq_inst']]
```
{x₀ x₁ : Type u_1} [AddSemigroup.{u_1} x₀] [AddSemigroup.{u_1} x₁]
  (x₂ : AddEquiv.{u_1, u_1} x₀ x₁) :
  Eq.{u_1 + 1} (AddSemigrp.Hom.hom.{u_1} (AddSemigrp.ofHom.{u_1} (↑x₂ : AddHom.{u_1, u_1} x₀ x₁)))
    (↑x₂ :
      AddHom.{u_1, u_1} (↑(AddSemigrp.of.{u_1} x₀) : Type u_1)
        (↑(AddSemigrp.of.{u_1} x₁) : Type u_1))
```

## c=331924 LowerSet.coe_ssubset_coe  [theorem; Mathlib.Order.UpperLower.CompleteLattice]  L3 alpha n=125 spans=26/6
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} [LE.{u_1} x₀] {x₁ x₂ : LowerSet.{u_1} x₀} :
  (↑x₁ : Set.{u_1} x₀) ⊂ (↑x₂ : Set.{u_1} x₀) ↔ LT.lt.{u_1} x₁ x₂
```

## c=562406 VectorPrebundle.IsContMDiff.mk  [ctor; Mathlib.Geometry.Manifold.VectorBundle.Basic]  L3 alpha n=2864 spans=225/48
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  {x₂ : Type u_4} {x₃ : x₁ → Type u_6} [NontriviallyNormedField.{u_1} x₀] {x₄ : Type u_7}
  [NormedAddCommGroup.{u_7} x₄] [NormedSpace.{u_1, u_7} x₀ x₄] {x₅ : Type u_8}
  [TopologicalSpace.{u_8} x₅] {x₆ : ModelWithCorners.{u_1, u_7, u_8} x₀ x₄ x₅}
  [TopologicalSpace.{u_2} x₁] [ChartedSpace.{u_8, u_2} x₅ x₁]
  [(x₇ : x₁) → AddCommMonoid.{u_6} (x₃ x₇)] [(x₈ : x₁) → Module.{u_1, u_6} x₀ (x₃ x₈)]
  [NormedAddCommGroup.{u_4} x₂] [NormedSpace.{u_1, u_4} x₀ x₂]
  [(x₉ : x₁) → TopologicalSpace.{u_6} (x₃ x₉)] {x₁₀ : VectorPrebundle.{u_1, u_2, u_4, u_6} x₀ x₂ x₃}
  {x₁₁ : WithTop.{0} ℕ∞}
  (h₀ :
    ∀
      (x₁₂ :
        Bundle.Pretrivialization.{u_2, u_4, max u_2 u_6} (B := x₁) x₂ (Z :=
          Bundle.TotalSpace.{u_2, u_4, u_6} x₂ x₃)
          (Bundle.TotalSpace.proj.{u_2, u_4, u_6} (E := x₃))),
      Membership.mem.{max (max u_2 u_4) u_6, max (max u_2 u_4) u_6}
          (VectorPrebundle.pretrivializationAtlas.{u_1, u_2, u_4, u_6} (E := x₃) x₁₀) x₁₂ →
        ∀
          (x₁₃ :
            Bundle.Pretrivialization.{u_2, u_4, max u_2 u_6} (B := x₁) x₂ (Z :=
              Bundle.TotalSpace.{u_2, u_4, u_6} x₂ x₃)
              (Bundle.TotalSpace.proj.{u_2, u_4, u_6} (E := x₃))),
          Membership.mem.{max (max u_2 u_4) u_6, max (max u_2 u_4) u_6}
              (VectorPrebundle.pretrivializationAtlas.{u_1, u_2, u_4, u_6} (E := x₃) x₁₀) x₁₃ →
            ∃ (x₁₄ : x₁ → ContinuousLinearMap.{u_1, u_1, u_4, u_4} (RingHom.id.{u_1} x₀) x₂ x₂),
              ContMDiffOn.{u_1, u_7, u_8, u_2, u_4, u_4, u_4} x₆ (E' :=
                  ContinuousLinearMap.{u_1, u_1, u_4, u_4} (RingHom.id.{u_1} x₀) x₂ x₂)
                  (modelWithCornersSelf.{u_1, u_4} x₀
                    (ContinuousLinearMap.{u_1, u_1, u_4, u_4} (RingHom.id.{u_1} x₀) x₂ x₂))
                  x₁₁ x₁₄
                  (Inter.inter.{u_2} (Bundle.Pretrivialization.baseSet.{u_2, u_4, max u_2 u_6} x₁₂)
                    (Bundle.Pretrivialization.baseSet.{u_2, u_4, max u_2 u_6} x₁₃)) ∧
                ∀ (x₁₅ : x₁),
                  Membership.mem.{u_2, u_2}
                      (Inter.inter.{u_2}
                        (Bundle.Pretrivialization.baseSet.{u_2, u_4, max u_2 u_6} x₁₂)
                        (Bundle.Pretrivialization.baseSet.{u_2, u_4, max u_2 u_6} x₁₃))
                      x₁₅ →
                    ∀ (x₁₆ : x₂),
                      Eq.{u_4 + 1} ((x₁₄ x₁₅ : x₂ → x₂) x₁₆)
                        (Prod.snd.{u_2, u_4}
                          ((↑x₁₃ : 
…[truncated]
```

## c=35091 AlgebraicGeometry.StructureSheaf.sectionsSubalgebra  [def; Mathlib.AlgebraicGeometry.StructureSheaf]  L3 alpha n=358 spans=39/8
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u} (x₁ : Type u)
  [CommRing.{u} x₀] [CommRing.{u} x₁] [Algebra.{u, u} x₀ x₁]
  (x₂ : TopologicalSpace.Opens.{u} (↑(AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀) : Type u)) :
  Subalgebra.{u, u} x₀
    ((x₃ : ↥x₂) →
      AlgebraicGeometry.StructureSheaf.Localizations.{u} x₁
        (↑x₃ : (↑(AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀) : Type u)))
```

## c=375220 MulAction.one_smul  [projection; Mathlib.Algebra.Group.Action.Defs]  L3 alpha n=167 spans=23/4
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_9} {x₁ : Type u_10} {x₂ : Monoid.{u_9} x₀}
  [x₃ : MulAction.{u_9, u_10} x₀ x₁] (x₄ : x₁) :
  Eq.{u_10 + 1} (HSMul.hSMul.{u_9, u_10, u_10} (1 : x₀) x₄) x₄
```

## c=134770 CauSeq.ext_iff  [theorem; Mathlib.Algebra.Order.CauSeq.Basic]  L3 alpha n=259 spans=50/11
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [Field.{u_1} x₀] [LinearOrder.{u_1} x₀]
  [IsStrictOrderedRing.{u_1} x₀] [Ring.{u_2} x₁] {x₂ : x₁ → x₀} {x₃ x₄ : CauSeq.{u_1, u_2} x₁ x₂} :
  Eq.{u_2 + 1} x₃ x₄ ↔ ∀ (x₅ : ℕ), Eq.{u_2 + 1} ((↑x₃ : ℕ → x₁) x₅) ((↑x₄ : ℕ → x₁) x₅)
```

## c=465986 Set.Finite.toFinset_zero  [theorem; Mathlib.Algebra.Group.Pointwise.Finset.Basic]  L3 alpha n=197 spans=26/8
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_2} [Zero.{u_2} x₀]
  (h₀ : Set.Finite.{u_2} (0 : Set.{u_2} x₀) := Set.finite_zero.{u_2}) :
  Eq.{u_2 + 1} (Set.Finite.toFinset.{u_2} (s := (0 : Set.{u_2} x₀)) h₀) (0 : Finset.{u_2} x₀)
```

## c=728013 isBot_zero  [theorem; Mathlib.Algebra.Order.IsBotOne]  L3 alpha n=96 spans=15/4
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} [LE.{u_1} x₀] [Zero.{u_1} x₀] [IsBotZeroClass.{u_1} x₀] :
  IsBot.{u_1} (0 : x₀)
```

## c=435970 Projectivization.lift  [def; Mathlib.LinearAlgebra.Projectivization.Basic]  L3 alpha n=455 spans=71/11
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [DivisionRing.{u_1} x₀]
  [AddCommGroup.{u_2} x₁] [Module.{u_1, u_2} x₀ x₁] {x₂ : Type u_3}
  (x₃ : (Subtype.{u_2 + 1} fun (x₄ : x₁) ↦ Ne.{u_2 + 1} x₄ (0 : x₁)) → x₂)
  (h₀ :
    ∀ (x₅ x₇ : Subtype.{u_2 + 1} fun (x₈ : x₁) ↦ Ne.{u_2 + 1} x₈ (0 : x₁)) (x₉ : x₀),
      Eq.{u_2 + 1} (↑x₅ : x₁) (HSMul.hSMul.{u_1, u_2, u_2} x₉ (↑x₇ : x₁)) →
        Eq.{u_3 + 1} (x₃ x₅) (x₃ x₇))
  (x₁₀ : Projectivization.{u_1, u_2} x₀ x₁) : x₂
```


# sig|L4

## c=8612 AddMonoidAlgebra.singleZeroRingHom_apply  [theorem; Mathlib.Algebra.MonoidAlgebra.Defs]  L4 alpha_norm n=724 spans=54/15
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_4}
  [Semiring.{u_1} x₀] [AddZeroClass.{u_4} x₁] (x₂ : x₀) :
  Eq.{max (u_1 + 1) (u_4 + 1)} (α := AddMonoidAlgebra.{u_1, u_4} x₀ x₁)
    (DFunLike.coe.{max (u_1 + 1) ((max u_4 u_1) + 1), u_1 + 1, (max u_4 u_1) + 1} (F :=
        RingHom.{u_1, max u_4 u_1} x₀ (AddMonoidAlgebra.{u_1, u_4} x₀ x₁)) (β :=
        fun (x_scmdb0 : x₀) ↦ AddMonoidAlgebra.{u_1, u_4} x₀ x₁)
        AddMonoidAlgebra.singleZeroRingHom.{u_1, u_4} x₂ :
      AddMonoidAlgebra.{u_1, u_4} x₀ x₁)
    (ZeroHom.toFun.{u_1, max u_4 u_1}
        (AddMonoidHom.toZeroHom.{u_1, max u_4 u_1}
          (AddMonoidAlgebra.singleAddHom.{u_1, u_4} (OfNat.ofNat.{u_4} (nat_lit 0))))
        x₂ :
      AddMonoidAlgebra.{u_1, u_4} x₀ x₁)
```

## c=539723 TopCat.GlueData.MkCore.casesOn  [def; Mathlib.Topology.Gluing]  L4 defeq_inst n=8534 spans=545/114
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'defeq_inst']]
```
{x₀ : TopCat.GlueData.MkCore.{u} → Sort u_1}
  (x₂ : TopCat.GlueData.MkCore.{u})
  (x₃ :
    {x₄ : Type u} →
      (x₅ : x₄ → TopCat.{u}) →
        (x₆ : (x₇ : x₄) → x₄ → TopologicalSpace.Opens.{u} (TopCat.carrier.{u} (x₅ x₇))) →
          (x₈ :
              (x₉ x₁₀ : x₄) →
                Quiver.Hom.{u, u + 1}
                  (CategoryTheory.Functor.obj.{u, u, u, u + 1}
                    (TopologicalSpace.Opens.toTopCat.{u} (x₅ x₉)) (x₆ x₉ x₁₀))
                  (CategoryTheory.Functor.obj.{u, u, u, u + 1}
                    (TopologicalSpace.Opens.toTopCat.{u} (x₅ x₁₀)) (x₆ x₁₀ x₉))) →
            (h₀ : ∀ (x₁₁ : x₄), Eq.{u + 1} (x₆ x₁₁ x₁₁) Top.top.{u}) →
              (h₁ :
                  ∀ (x₁₂ : x₄),
                    Eq.{u + 1} (α :=
                      TopCat.carrier.{u}
                          (CategoryTheory.Functor.obj.{u, u, u, u + 1}
                            (TopologicalSpace.Opens.toTopCat.{u} (x₅ x₁₂)) (x₆ x₁₂ x₁₂)) →
                        TopCat.carrier.{u}
                          (CategoryTheory.Functor.obj.{u, u, u, u + 1}
                            (TopologicalSpace.Opens.toTopCat.{u} (x₅ x₁₂)) (x₆ x₁₂ x₁₂)))
                      (DFunLike.coe.{u + 1, u + 1, u + 1} (β :=
                        fun
                          (x_scmdb3 :
                            TopCat.carrier.{u}
                              (CategoryTheory.Functor.obj.{u, u, u, u + 1}
                                (TopologicalSpace.Opens.toTopCat.{u} (x₅ x₁₂)) (x₆ x₁₂ x₁₂))) ↦
                        TopCat.carrier.{u}
                          (CategoryTheory.Functor.obj.{u, u, u, u + 1}
                            (TopologicalSpace.Opens.toTopCat.{u} (x₅ x₁₂)) (x₆ x₁₂ x₁₂)))
                        (CategoryTheory.ConcreteCategory.hom.{u, u, u + 1, u} (FC :=
                          fun (x_scmdb1 x_scmdb2 : TopCat.{u}) ↦
                          ContinuousMap.{u, u} (TopCat.carrier.{u} x_scmdb1)
                            (TopCat.carrier.{u} x_scmdb2))
                          (CC := TopCat.carrier.{u}) (x₈ x₁₂ x₁₂)))
                      id.{u + 1}) →
                (h₂ :
                    ∀ ⦃x₁₃ x₁₄ : x₄⦄ (x₁₅ : x₄) (x₁₆ : ↥(x₆ x₁₃ x₁₄)),
                      Membership.mem.{u, u} (x₆ x₁₃ x₁₅)
                          (Subtype.val.{u + 1} (p := fun (x_scmdb6 : TopCat.carrier.{u} (x₅ x₁₃)) ↦
                            Membership.mem.{u, u} (x₆ x₁₃ x₁₄) x_scmdb6) x₁₆) →
                        Membership.mem.{u, u} (x₆ x₁₄ x₁₅)

…[truncated]
```

## c=180840 EuclideanHalfSpace.ext_iff  [theorem; Mathlib.Geometry.Manifold.Instances.Real]  L4 alpha n=504 spans=61/22
tries: [[0, 'binder_info_mismatch'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : ℕ} [NeZero.{0} x₀] {x₁ x₂ : EuclideanHalfSpace x₀} :
  Eq.{1} x₁ x₂ ↔
    Eq.{1}
      (Subtype.val.{1} (p := fun (x_scmdb0 : EuclideanSpace.{0, 0} ℝ (Fin x₀)) ↦
        LE.le.{0} (OfNat.ofNat.{0} (nat_lit 0))
          (WithLp.ofLp.{0} x_scmdb0 (OfNat.ofNat.{0} (nat_lit 0))))
        x₁)
      (Subtype.val.{1} (p := fun (x_scmdb0 : EuclideanSpace.{0, 0} ℝ (Fin x₀)) ↦
        LE.le.{0} (OfNat.ofNat.{0} (nat_lit 0))
          (WithLp.ofLp.{0} x_scmdb0 (OfNat.ofNat.{0} (nat_lit 0))))
        x₂)
```

## c=470396 Set.instNonemptyTop  [instance; Mathlib.Data.Set.Basic]  L4 alpha n=93 spans=11/4
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u} [Nonempty.{u + 1} x₀] :
  Nonempty.{u + 1} (Set.Elem.{u} (α := x₀) Top.top.{u})
```

## c=50237 BotHom.bot_apply  [theorem; Mathlib.Order.Hom.Bounded]  L4 alpha n=314 spans=34/8
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'binder_info_mismatch'], [4, 'alpha']]
```
{x₀ : Type u_2} {x₁ : Type u_3} [Bot.{u_2} x₀] [LE.{u_3} x₁]
  [OrderBot.{u_3} x₁] (x₂ : x₀) :
  Eq.{u_3 + 1} (α := x₁)
    (DFunLike.coe.{max (u_2 + 1) (u_3 + 1), u_2 + 1, u_3 + 1} (F := BotHom.{u_2, u_3} x₀ x₁) (β :=
        fun (x_scmdb0 : x₀) ↦ x₁) Bot.bot.{max u_2 u_3} x₂ :
      x₁)
    (Bot.bot.{u_3} : x₁)
```

## c=138369 CoalgHomClass.casesOn  [def; Mathlib.RingTheory.Coalgebra.Hom]  L4 alpha n=1584 spans=130/32
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  {x₃ : Type u_4} [CommSemiring.{u_2} x₁] [AddCommMonoid.{u_3} x₂] [Module.{u_2, u_3} x₁ x₂]
  [AddCommMonoid.{u_4} x₃] [Module.{u_2, u_4} x₁ x₃] [CoalgebraStruct.{u_2, u_3} x₁ x₂]
  [CoalgebraStruct.{u_2, u_4} x₁ x₃] [FunLike.{u_1 + 1, u_3 + 1, u_4 + 1} x₀ x₂ x₃]
  {x₄ : CoalgHomClass.{u_1, u_2, u_3, u_4} x₀ x₁ x₂ x₃ → Sort u}
  (h₁ : CoalgHomClass.{u_1, u_2, u_3, u_4} x₀ x₁ x₂ x₃)
  (x₅ :
    [h₂ : SemilinearMapClass.{u_1, u_2, u_2, u_3, u_4} x₀ (RingHom.id.{u_2} x₁) x₂ x₃] →
      (h₃ :
          ∀ (x₆ : x₀),
            Eq.{max (u_2 + 1) (u_3 + 1)} (α :=
              LinearMap.{u_2, u_2, u_3, u_2} (RingHom.id.{u_2} x₁) x₂ x₁)
              (CoalgebraStruct.counit.{u_2, u_4} ∘ₗ
                SemilinearMapClass.semilinearMap.{u_2, u_2, u_3, u_4, u_1} x₆)
              CoalgebraStruct.counit.{u_2, u_3}) →
        (h₄ :
            ∀ (x₇ : x₀),
              Eq.{max (u_3 + 1) (u_4 + 1)} (α :=
                LinearMap.{u_2, u_2, u_3, u_4} (RingHom.id.{u_2} x₁) x₂
                  (TensorProduct.{u_2, u_4, u_4} x₁ x₃ x₃))
                (TensorProduct.map.{u_2, u_2, u_3, u_3, u_4, u_4}
                    (SemilinearMapClass.semilinearMap.{u_2, u_2, u_3, u_4, u_1} x₇)
                    (SemilinearMapClass.semilinearMap.{u_2, u_2, u_3, u_4, u_1} x₇) ∘ₗ
                  CoalgebraStruct.comul.{u_2, u_3})
                (CoalgebraStruct.comul.{u_2, u_4} ∘ₗ
                  SemilinearMapClass.semilinearMap.{u_2, u_2, u_3, u_4, u_1} x₇)) →
          x₄ (CoalgHomClass.mk.{u_1, u_2, u_3, u_4} h₃ h₄)) :
  x₄ h₁
```

## c=398356 NumberField.InfinitePlace.Completion.equivCompletion  [def; Mathlib.NumberTheory.NumberField.Completion.InfinitePlace]  L4 alpha n=401 spans=37/12
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} [Field.{u_1} x₀]
  (x₁ : NumberField.InfinitePlace.{u_1} x₀) :
  Equiv.{u_1 + 1, u_1 + 1} (NumberField.InfinitePlace.Completion.{u_1} x₁)
    (AbsoluteValue.Completion.{u_1}
      (Subtype.val.{u_1 + 1} (p := fun (x_scmdb0 : AbsoluteValue.{u_1, 0} x₀ ℝ) ↦
        ∃ (x_scmdb1 : RingHom.{u_1, 0} x₀ ℂ),
          Eq.{u_1 + 1} (NumberField.place.{u_1, 0} x_scmdb1) x_scmdb0)
        x₁))
```

## c=94667 CategoryTheory.Limits.binaryCofanZeroRight  [def; Mathlib.CategoryTheory.Limits.Constructions.ZeroObjects]  L4 alpha n=361 spans=24/7
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1}
  [CategoryTheory.Category.{v_1, u_1} x₀] [CategoryTheory.Limits.HasZeroObject.{v_1, u_1} x₀]
  [CategoryTheory.Limits.HasZeroMorphisms.{v_1, u_1} x₀] (x₁ : x₀) :
  CategoryTheory.Limits.BinaryCofan.{v_1, u_1} x₁
    (OfNat.ofNat.{u_1} (nat_lit 0) (self :=
      @Zero.toOfNat0.{u_1} _ (CategoryTheory.Limits.HasZeroObject.zero'.{v_1, u_1} x₀)))
```

## c=138377 CoalgHomClass.rec  [rec; Mathlib.RingTheory.Coalgebra.Hom]  L4 alpha n=1582 spans=130/32
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  {x₃ : Type u_4} [CommSemiring.{u_2} x₁] [AddCommMonoid.{u_3} x₂] [Module.{u_2, u_3} x₁ x₂]
  [AddCommMonoid.{u_4} x₃] [Module.{u_2, u_4} x₁ x₃] [CoalgebraStruct.{u_2, u_3} x₁ x₂]
  [CoalgebraStruct.{u_2, u_4} x₁ x₃] [FunLike.{u_1 + 1, u_3 + 1, u_4 + 1} x₀ x₂ x₃]
  {x₄ : CoalgHomClass.{u_1, u_2, u_3, u_4} x₀ x₁ x₂ x₃ → Sort u}
  (x₅ :
    [h₁ : SemilinearMapClass.{u_1, u_2, u_2, u_3, u_4} x₀ (RingHom.id.{u_2} x₁) x₂ x₃] →
      (h₂ :
          ∀ (x₆ : x₀),
            Eq.{max (u_2 + 1) (u_3 + 1)} (α :=
              LinearMap.{u_2, u_2, u_3, u_2} (RingHom.id.{u_2} x₁) x₂ x₁)
              (CoalgebraStruct.counit.{u_2, u_4} ∘ₗ
                SemilinearMapClass.semilinearMap.{u_2, u_2, u_3, u_4, u_1} x₆)
              CoalgebraStruct.counit.{u_2, u_3}) →
        (h₃ :
            ∀ (x₇ : x₀),
              Eq.{max (u_3 + 1) (u_4 + 1)} (α :=
                LinearMap.{u_2, u_2, u_3, u_4} (RingHom.id.{u_2} x₁) x₂
                  (TensorProduct.{u_2, u_4, u_4} x₁ x₃ x₃))
                (TensorProduct.map.{u_2, u_2, u_3, u_3, u_4, u_4}
                    (SemilinearMapClass.semilinearMap.{u_2, u_2, u_3, u_4, u_1} x₇)
                    (SemilinearMapClass.semilinearMap.{u_2, u_2, u_3, u_4, u_1} x₇) ∘ₗ
                  CoalgebraStruct.comul.{u_2, u_3})
                (CoalgebraStruct.comul.{u_2, u_4} ∘ₗ
                  SemilinearMapClass.semilinearMap.{u_2, u_2, u_3, u_4, u_1} x₇)) →
          x₄ (CoalgHomClass.mk.{u_1, u_2, u_3, u_4} h₂ h₃))
  (h₄ : CoalgHomClass.{u_1, u_2, u_3, u_4} x₀ x₁ x₂ x₃) : x₄ h₄
```

## c=4589 AddConstEquiv.coe_val_inv_equivUnits_apply  [theorem; Mathlib.Algebra.AddConstMap.Equiv]  L4 defeq_inst n=822 spans=84/18
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'defeq_inst']]
```
{x₀ : Type u_1} [Add.{u_1} x₀] {x₁ : x₀}
  (x₂ : AddConstEquiv.{u_1, u_1} x₀ x₀ x₁ x₁) (x₃ : x₀) :
  Eq.{u_1 + 1} (α := x₀)
    (DFunLike.coe.{u_1 + 1, u_1 + 1, u_1 + 1} (F := AddConstMap.{u_1, u_1} x₀ x₀ x₁ x₁) (β :=
        fun (x_scmdb0 : x₀) ↦ x₀)
        (Units.val.{u_1}
          (Inv.inv.{u_1}
            (DFunLike.coe.{u_1 + 1, u_1 + 1, u_1 + 1} (F :=
              MulEquiv.{u_1, u_1} (AddConstEquiv.{u_1, u_1} x₀ x₀ x₁ x₁)
                (Units.{u_1} (AddConstMap.{u_1, u_1} x₀ x₀ x₁ x₁)))
              (β := fun (x_scmdb1 : AddConstEquiv.{u_1, u_1} x₀ x₀ x₁ x₁) ↦
              Units.{u_1} (AddConstMap.{u_1, u_1} x₀ x₀ x₁ x₁)) AddConstEquiv.equivUnits.{u_1} x₂)))
        x₃ :
      x₀)
    (DFunLike.coe.{u_1 + 1, u_1 + 1, u_1 + 1} (β := fun (x_scmdb0 : x₀) ↦ x₀) (Inv.inv.{u_1} x₂)
        x₃ :
      x₀)
```

## c=350189 MeasurableEquiv.Set.singleton  [def; Mathlib.MeasureTheory.MeasurableSpace.Embedding]  L4 alpha n=149 spans=16/5
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} [MeasurableSpace.{u_1} x₀] (x₁ : x₀) :
  MeasurableEquiv.{u_1, 0} (Set.Elem.{u_1} (α := x₀) (Singleton.singleton.{u_1, u_1} x₁)) Unit
```

## c=470369 Set.instIsEmptyElemEmptyCollection  [instance; Mathlib.Data.Set.Basic]  L4 alpha n=94 spans=8/3
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
(x₀ : Type u) :
  IsEmpty.{u + 1} (Set.Elem.{u} (α := x₀) EmptyCollection.emptyCollection.{u})
```

## c=398599 NumberField.InfinitePlace.instCompletableTopFieldWithAbsRealValAbsoluteValueExistsRingHomComplexEqPlace  [instance; Mathlib.NumberTheory.NumberField.Completion.InfinitePlace]  L4 alpha n=338 spans=34/11
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} [Field.{u_1} x₀] (x₁ : NumberField.InfinitePlace.{u_1} x₀) :
  CompletableTopField.{u_1}
    (WithAbs.{u_1, 0}
      (Subtype.val.{u_1 + 1} (p := fun (x_scmdb0 : AbsoluteValue.{u_1, 0} x₀ ℝ) ↦
        ∃ (x_scmdb1 : RingHom.{u_1, 0} x₀ ℂ),
          Eq.{u_1 + 1} (NumberField.place.{u_1, 0} x_scmdb1) x_scmdb0)
        x₁))
```

## c=164215 DFinsupp.linearEquivFunOnFintype_apply  [theorem; Mathlib.LinearAlgebra.DFinsupp]  L4 defeq_inst n=757 spans=91/16
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'defeq_inst']]
```
{x₀ : Type u_1} {x₁ : Type u_3}
  {x₂ : x₀ → Type u_5} [Semiring.{u_3} x₁] [(x₃ : x₀) → AddCommMonoid.{u_5} (x₂ x₃)]
  [(x₄ : x₀) → Module.{u_3, u_5} x₁ (x₂ x₄)] [Fintype.{u_1} x₀] (x₅ : Π₀ (x₆ : x₀), x₂ x₆)
  (x₇ : x₀) :
  Eq.{u_5 + 1}
    (DFunLike.coe.{max ((max u_5 u_1) + 1) ((max u_1 u_5) + 1), (max u_5 u_1) + 1,
        (max u_1 u_5) + 1}
      (F :=
      LinearEquiv.{u_3, u_3, max u_5 u_1, max u_1 u_5} (RingHom.id.{u_3} x₁)
        (Π₀ (x_scmdb1 : x₀), x₂ x_scmdb1) ((x_scmdb3 : x₀) → x₂ x_scmdb3))
      (β := fun (x_scmdb4 : Π₀ (x_scmdb1 : x₀), x₂ x_scmdb1) ↦ (x_scmdb5 : x₀) → x₂ x_scmdb5)
      (DFinsupp.linearEquivFunOnFintype.{u_1, u_3, u_5} (M := x₂)) x₅ x₇)
    (DFunLike.coe.{max (u_1 + 1) (u_5 + 1), u_1 + 1, u_5 + 1} (β := x₂) x₅ x₇)
```

## c=5859 AddGroupExtension.Splitting.mk.injEq  [theorem; Mathlib.GroupTheory.GroupExtension.Defs]  L4 alpha n=998 spans=81/21
tries: [[0, 'elab_error'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [AddGroup.{u_1} x₀] [AddGroup.{u_2} x₁] [AddGroup.{u_3} x₂]
  {x₃ : AddGroupExtension.{u_1, u_2, u_3} x₀ x₁ x₂} (x₄ : AddMonoidHom.{u_3, u_2} x₂ x₁)
  (h₀ :
    Function.RightInverse.{u_2 + 1, u_3 + 1}
      (ZeroHom.toFun.{u_3, u_2} (AddMonoidHom.toZeroHom.{u_3, u_2} x₄))
      (DFunLike.coe.{max (u_2 + 1) (u_3 + 1), u_2 + 1, u_3 + 1} (β := fun (x_scmdb0 : x₁) ↦ x₂)
        (AddGroupExtension.rightHom.{u_1, u_2, u_3} x₃)))
  (x₅ : AddMonoidHom.{u_3, u_2} x₂ x₁)
  (h₁ :
    Function.RightInverse.{u_2 + 1, u_3 + 1}
      (ZeroHom.toFun.{u_3, u_2} (AddMonoidHom.toZeroHom.{u_3, u_2} x₅))
      (DFunLike.coe.{max (u_2 + 1) (u_3 + 1), u_2 + 1, u_3 + 1} (β := fun (x_scmdb1 : x₁) ↦ x₂)
        (AddGroupExtension.rightHom.{u_1, u_2, u_3} x₃))) :
  Eq.{1}
    (Eq.{max (u_2 + 1) (u_3 + 1)} (AddGroupExtension.Splitting.mk.{u_1, u_2, u_3} x₄ h₀)
      (AddGroupExtension.Splitting.mk.{u_1, u_2, u_3} x₅ h₁))
    (Eq.{max (u_3 + 1) (u_2 + 1)} x₄ x₅)
```

## c=359529 MeasureTheory.diracProbaInverse  [def; Mathlib.MeasureTheory.Measure.DiracProba]  L4 alpha n=183 spans=15/5
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} [MeasurableSpace.{u_1} x₀] :
  Set.Elem.{u_1} (α := MeasureTheory.ProbabilityMeasure.{u_1} x₀)
      (Set.range.{u_1, u_1 + 1} MeasureTheory.diracProba.{u_1}) →
    x₀
```

## c=153584 ContinuousAddMonoidHom.mk.injEq  [theorem; Mathlib.Topology.Algebra.ContinuousMonoidHom]  L4 defeq_inst n=632 spans=58/17
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'mismatch'], [4, 'defeq_inst']]
```
{x₀ : Type u_7} {x₁ : Type u_8} [AddMonoid.{u_7} x₀]
  [AddMonoid.{u_8} x₁] [TopologicalSpace.{u_7} x₀] [TopologicalSpace.{u_8} x₁]
  (x₂ : AddMonoidHom.{u_7, u_8} x₀ x₁)
  (h₀ :
    Continuous.{u_7, u_8} (ZeroHom.toFun.{u_7, u_8} (AddMonoidHom.toZeroHom.{u_7, u_8} x₂)) := by
    fun_prop)
  (x₃ : AddMonoidHom.{u_7, u_8} x₀ x₁)
  (h₁ :
    Continuous.{u_7, u_8} (ZeroHom.toFun.{u_7, u_8} (AddMonoidHom.toZeroHom.{u_7, u_8} x₃)) := by
    fun_prop) :
  Eq.{1}
    (Eq.{max (u_7 + 1) (u_8 + 1)} (ContinuousAddMonoidHom.mk.{u_7, u_8} x₂ h₀)
      (ContinuousAddMonoidHom.mk.{u_7, u_8} x₃ h₁))
    (Eq.{max (u_7 + 1) (u_8 + 1)} x₂ x₃)
```

## c=705165 addMonoidAlgebraAlgEquivDirectSum_symm_apply  [theorem; Mathlib.Algebra.MonoidAlgebra.ToDirectSum]  L4 alpha_norm n=832 spans=77/23
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  {x₂ : Type u_4} [DecidableEq.{u_1 + 1} x₀] [AddMonoid.{u_1} x₀] [CommSemiring.{u_2} x₁]
  [Semiring.{u_4} x₂] [Algebra.{u_2, u_4} x₁ x₂]
  [(x₃ : x₂) → Decidable (Ne.{u_4 + 1} x₃ (OfNat.ofNat.{u_4} (nat_lit 0)))] :
  Eq.{max (u_1 + 1) (u_4 + 1)} (α := (⨁ (x_scmdb1 : x₀), x₂) → AddMonoidAlgebra.{u_4, u_1} x₂ x₀)
    (DFunLike.coe.{max ((max u_1 u_4) + 1) ((max u_4 u_1) + 1), (max u_4 u_1) + 1,
        (max u_1 u_4) + 1}
      (F :=
      AlgEquiv.{u_2, max u_4 u_1, max u_1 u_4} x₁ (⨁ (x_scmdb3 : x₀), x₂)
        (AddMonoidAlgebra.{u_4, u_1} x₂ x₀))
      (β := fun (x_scmdb5 : ⨁ (x_scmdb3 : x₀), x₂) ↦ AddMonoidAlgebra.{u_4, u_1} x₂ x₀)
      (AlgEquiv.symm.{u_2, max u_1 u_4, max u_4 u_1}
        addMonoidAlgebraAlgEquivDirectSum.{u_1, u_2, u_4}))
    DirectSum.toAddMonoidAlgebra.{u_1, u_4}
```

## c=207659 FreeAlgebra.Rel.casesOn  [def; Mathlib.Algebra.FreeAlgebra]  L4 alpha n=9782 spans=715/185
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [CommSemiring.{u_1} x₀]
  {x₂ : (x₃ x₄ : FreeAlgebra.Pre.{u_1, u_2} x₀ x₁) → FreeAlgebra.Rel.{u_1, u_2} x₀ x₁ x₃ x₄ → Prop}
  {x₅ x₆ : FreeAlgebra.Pre.{u_1, u_2} x₀ x₁} (h₁ : FreeAlgebra.Rel.{u_1, u_2} x₀ x₁ x₅ x₆)
  (h₂ :
    ∀ {x₇ x₈ : x₀},
      x₂ (FreeAlgebra.Pre.ofScalar.{u_1, u_2} (HAdd.hAdd.{u_1, u_1, u_1} x₇ x₈))
        (HAdd.hAdd.{max u_1 u_2, max u_1 u_2, max u_1 u_2} (α := FreeAlgebra.Pre.{u_1, u_2} x₀ x₁)
          (self := @instHAdd.{max u_1 u_2} _ (FreeAlgebra.Pre.hasAdd.{u_1, u_2} x₀ x₁))
          (FreeAlgebra.Pre.ofScalar.{u_1, u_2} x₇) (FreeAlgebra.Pre.ofScalar.{u_1, u_2} x₈))
        FreeAlgebra.Rel.add_scalar.{u_1, u_2})
  (h₃ :
    ∀ {x₉ x₁₀ : x₀},
      x₂ (FreeAlgebra.Pre.ofScalar.{u_1, u_2} (HMul.hMul.{u_1, u_1, u_1} x₉ x₁₀))
        (HMul.hMul.{max u_1 u_2, max u_1 u_2, max u_1 u_2} (α := FreeAlgebra.Pre.{u_1, u_2} x₀ x₁)
          (self := @instHMul.{max u_1 u_2} _ (FreeAlgebra.Pre.hasMul.{u_1, u_2} x₀ x₁))
          (FreeAlgebra.Pre.ofScalar.{u_1, u_2} x₉) (FreeAlgebra.Pre.ofScalar.{u_1, u_2} x₁₀))
        FreeAlgebra.Rel.mul_scalar.{u_1, u_2})
  (h₄ :
    ∀ {x₁₁ : x₀} {x₁₂ : FreeAlgebra.Pre.{u_1, u_2} x₀ x₁},
      x₂
        (HMul.hMul.{max u_1 u_2, max u_1 u_2, max u_1 u_2} (self :=
          @instHMul.{max u_1 u_2} _ (FreeAlgebra.Pre.hasMul.{u_1, u_2} x₀ x₁))
          (FreeAlgebra.Pre.ofScalar.{u_1, u_2} x₁₁) x₁₂)
        (HMul.hMul.{max u_1 u_2, max u_1 u_2, max u_1 u_2} (self :=
          @instHMul.{max u_1 u_2} _ (FreeAlgebra.Pre.hasMul.{u_1, u_2} x₀ x₁)) x₁₂
          (FreeAlgebra.Pre.ofScalar.{u_1, u_2} x₁₁))
        FreeAlgebra.Rel.central_scalar.{u_1, u_2})
  (h₅ :
    ∀ {x₁₃ x₁₄ x₁₅ : FreeAlgebra.Pre.{u_1, u_2} x₀ x₁},
      x₂
        (HAdd.hAdd.{max u_1 u_2, max u_1 u_2, max u_1 u_2} (self :=
          @instHAdd.{max u_1 u_2} _ (FreeAlgebra.Pre.hasAdd.{u_1, u_2} x₀ x₁))
          (HAdd.hAdd.{max u_1 u_2, max u_1 u_2, max u_1 u_2} (self :=
            @instHAdd.{max u_1 u_2} _ (FreeAlgebra.Pre.hasAdd.{u_1, u_2} x₀ x₁)) x₁₃ x₁₄)
          x₁₅)
        (HAdd.hAdd.{max u_1 u_2, max u_1 u_2, max u_1 u_2} (self :=
          @instHAdd.{max u_1 u_2} _ (FreeAlgebra.Pre.hasAdd.{u_1, u_2} x₀ x₁)) x₁₃
          (HAdd.hAdd.{max u_1 u_2, max u_1 u_2, max u_1 u_2} (self :=
            @instHAdd.{max u_1 u_2} _ (FreeAlgebra.Pre.hasAdd.{u_1, u_2} x₀ x₁)) x₁₄ x₁₅))
        FreeAlgebra.Rel.add_assoc.{u_1, u_2})
  (h₆ :
    ∀ {x₁₆ x₁₇ : FreeAlgebra.Pre.{u_1, u_2} x₀ x₁},
      x₂
        (HAdd.hAdd.{m
…[truncated]
```

## c=120921 CategoryTheory.ShortComplex.Splitting.rightHomologyData_H  [theorem; Mathlib.Algebra.Homology.ShortComplex.Exact]  L4 alpha n=559 spans=34/11
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1}
  [CategoryTheory.Category.{v_1, u_1} x₀] [CategoryTheory.Preadditive.{v_1, u_1} x₀]
  {x₁ : CategoryTheory.ShortComplex.{v_1, u_1} x₀}
  [CategoryTheory.Limits.HasZeroObject.{v_1, u_1} x₀]
  (x₂ : CategoryTheory.ShortComplex.Splitting.{v_1, u_1} x₁) :
  Eq.{u_1 + 1}
    (CategoryTheory.ShortComplex.RightHomologyData.H.{v_1, u_1}
      (CategoryTheory.ShortComplex.Splitting.rightHomologyData.{v_1, u_1} x₂))
    (OfNat.ofNat.{u_1} (nat_lit 0) (self :=
      @Zero.toOfNat0.{u_1} _ (CategoryTheory.Limits.HasZeroObject.zero'.{v_1, u_1} x₀)))
```

## c=83121 CategoryTheory.InducedCategory.homLinearEquiv_symm_apply_hom  [theorem; Mathlib.CategoryTheory.Linear.Basic]  L4 alpha n=750 spans=80/17
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] [CategoryTheory.Preadditive.{v, u} x₀] {x₁ : Type w}
  [Semiring.{w} x₁] [CategoryTheory.Linear.{w, v, u} x₁ x₀] {x₂ : Type u'} {x₃ : x₂ → x₀}
  {x₄ x₅ : CategoryTheory.InducedCategory.{u', u} x₀ x₃} (x₆ : Quiver.Hom.{v, u} (x₃ x₄) (x₃ x₅)) :
  Eq.{v + 1}
    (CategoryTheory.InducedCategory.Hom.hom.{v, u', u}
      (DFunLike.coe.{v + 1, v + 1, v + 1} (F :=
        LinearEquiv.{w, w, v, v} (RingHom.id.{w} x₁) (Quiver.Hom.{v, u} (x₃ x₄) (x₃ x₅))
          (Quiver.Hom.{v, u'} x₄ x₅))
        (β := fun (x_scmdb0 : Quiver.Hom.{v, u} (x₃ x₄) (x₃ x₅)) ↦ Quiver.Hom.{v, u'} x₄ x₅)
        (LinearEquiv.symm.{w, w, v, v} CategoryTheory.InducedCategory.homLinearEquiv.{w, v, u, u'})
        x₆))
    x₆
```

## c=86745 CategoryTheory.LiftLeftAdjoint.constructLeftAdjointEquiv_symm_apply  [theorem; Mathlib.CategoryTheory.Adjunction.Lifting.Left]  L4 defeq_inst n=43331 spans=1894/574
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'defeq_inst']]
```
{x₀ : Type u₁} {x₁ : Type u₂} {x₂ : Type u₃} [CategoryTheory.Category.{v₁, u₁} x₀]
  [CategoryTheory.Category.{v₂, u₂} x₁] [CategoryTheory.Category.{v₃, u₃} x₂]
  {x₃ : CategoryTheory.Functor.{v₂, v₃, u₂, u₃} x₁ x₂}
  {x₄ : CategoryTheory.Functor.{v₃, v₂, u₃, u₂} x₂ x₁}
  (x₅ : CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ x₁)
  (x₆ : CategoryTheory.Functor.{v₃, v₁, u₃, u₁} x₂ x₀)
  (x₇ : CategoryTheory.Adjunction.{v₃, v₂, u₃, u₂} x₄ x₃)
  (x₈ :
    CategoryTheory.Adjunction.{v₃, v₁, u₃, u₁} x₆
      (CategoryTheory.Functor.comp.{v₁, v₂, v₃, u₁, u₂, u₃} x₅ x₃))
  [CategoryTheory.Limits.HasReflexiveCoequalizers.{v₁, u₁} x₀]
  (x₉ :
    (x₁₀ : x₁) →
      CategoryTheory.RegularEpi.{v₂, u₂}
        (CategoryTheory.NatTrans.app.{v₂, v₂, u₂, u₂}
          (CategoryTheory.Adjunction.counit.{v₃, v₂, u₃, u₂} x₇) x₁₀))
  (x₁₁ : x₀) (x₁₂ : x₁)
  (x₁₃ : Quiver.Hom.{v₂, u₂} x₁₂ (CategoryTheory.Functor.obj.{v₁, v₂, u₁, u₂} x₅ x₁₁)) :
  Eq.{v₁ + 1} (α :=
    Quiver.Hom.{v₁, u₁}
      (CategoryTheory.LiftLeftAdjoint.constructLeftAdjointObj.{v₁, v₂, v₃, u₁, u₂, u₃} x₅ x₆ x₇ x₈
        x₁₂)
      x₁₁)
    (DFunLike.coe.{max (v₁ + 1) (v₂ + 1), v₂ + 1, v₁ + 1} (F :=
        Equiv.{v₂ + 1, v₁ + 1}
          (Quiver.Hom.{v₂, u₂} x₁₂ (CategoryTheory.Functor.obj.{v₁, v₂, u₁, u₂} x₅ x₁₁))
          (Quiver.Hom.{v₁, u₁}
            (CategoryTheory.LiftLeftAdjoint.constructLeftAdjointObj.{v₁, v₂, v₃, u₁, u₂, u₃} x₅ x₆
              x₇ x₈ x₁₂)
            x₁₁))
        (β :=
        fun
          (x_scmdb0 :
            Quiver.Hom.{v₂, u₂} x₁₂ (CategoryTheory.Functor.obj.{v₁, v₂, u₁, u₂} x₅ x₁₁)) ↦
        Quiver.Hom.{v₁, u₁}
          (CategoryTheory.LiftLeftAdjoint.constructLeftAdjointObj.{v₁, v₂, v₃, u₁, u₂, u₃} x₅ x₆ x₇
            x₈ x₁₂)
          x₁₁)
        (Equiv.symm.{v₁ + 1, v₂ + 1}
            (CategoryTheory.LiftLeftAdjoint.constructLeftAdjointEquiv.{v₁, v₂, v₃, u₁, u₂, u₃} x₅ x₆
              x₇ x₈ x₉ x₁₁ x₁₂) :
          Equiv.{v₂ + 1, v₁ + 1}
            (Quiver.Hom.{v₂, u₂} x₁₂ (CategoryTheory.Functor.obj.{v₁, v₂, u₁, u₂} x₅ x₁₁))
            (Quiver.Hom.{v₁, u₁}
              (CategoryTheory.LiftLeftAdjoint.constructLeftAdjointObj.{v₁, v₂, v₃, u₁, u₂, u₃} x₅ x₆
                x₇ x₈ x₁₂)
              x₁₁))
        x₁₃ :
      Quiver.Hom.{v₁, u₁}
        (CategoryTheory.LiftLeftAdjoint.constructLeftAdjointObj.{v₁, v₂, v₃, u₁, u₂, u₃} x₅ x₆ x₇ x₈
          x₁₂)
        x₁₁)
    (DFunLike.coe.{max 1 (v₁ + 1), v₁ + 1, v₁ + 1} (F :=
        Equiv.{v₁ + 1, v₁ + 1}
       
…[truncated]
```

## c=15096 AdicCompletion.ofValEqZeroAux  [def; Mathlib.RingTheory.AdicCompletion.Completeness]  L4 defeq_inst n=2266 spans=187/57
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'defeq_inst']]
```
{x₀ : Type u_1} [CommRing.{u_1} x₀] (x₁ : Ideal.{u_1} x₀)
  {x₂ : Type u_2} [AddCommGroup.{u_2} x₂] [Module.{u_1, u_2} x₀ x₂] {x₃ x₄ x₅ : ℕ}
  {x₆ : AdicCompletion.{u_1, u_2} x₁ x₂} (h₀ : Eq.{1} x₅ (HAdd.hAdd.{0, 0, 0} x₄ x₃))
  (h₁ :
    Eq.{u_2 + 1}
      (Subtype.val.{u_2 + 1} (p :=
        fun
          (x_scmdb1 :
            (x_scmdb0 : ℕ) →
              HasQuotient.Quotient.{u_2, u_2} x₂
                (HSMul.hSMul.{u_1, u_2, u_2} (β := Submodule.{u_1, u_2} x₀ x₂)
                  (HPow.hPow.{u_1, 0, u_1} x₁ x_scmdb0) Top.top.{u_2})) ↦
        ∀ {x_scmdb2 x_scmdb3 : ℕ} (x_scmdb4 : LE.le.{0} x_scmdb2 x_scmdb3),
          Eq.{u_2 + 1}
            (DFunLike.coe.{u_2 + 1, u_2 + 1, u_2 + 1} (F :=
              LinearMap.{u_1, u_1, u_2, u_2} (RingHom.id.{u_1} x₀)
                (HasQuotient.Quotient.{u_2, u_2} x₂
                  (HSMul.hSMul.{u_1, u_2, u_2} (β := Submodule.{u_1, u_2} x₀ x₂)
                    (HPow.hPow.{u_1, 0, u_1} x₁ x_scmdb3) Top.top.{u_2}))
                (HasQuotient.Quotient.{u_2, u_2} x₂
                  (HSMul.hSMul.{u_1, u_2, u_2} (β := Submodule.{u_1, u_2} x₀ x₂)
                    (HPow.hPow.{u_1, 0, u_1} x₁ x_scmdb2) Top.top.{u_2})))
              (β :=
              fun
                (x_scmdb5 :
                  HasQuotient.Quotient.{u_2, u_2} x₂
                    (HSMul.hSMul.{u_1, u_2, u_2} (β := Submodule.{u_1, u_2} x₀ x₂)
                      (HPow.hPow.{u_1, 0, u_1} x₁ x_scmdb3) Top.top.{u_2})) ↦
              HasQuotient.Quotient.{u_2, u_2} x₂
                (HSMul.hSMul.{u_1, u_2, u_2} (β := Submodule.{u_1, u_2} x₀ x₂)
                  (HPow.hPow.{u_1, 0, u_1} x₁ x_scmdb2) Top.top.{u_2}))
              (AdicCompletion.transitionMap.{u_1, u_2} x₁ x₂ x_scmdb4) (x_scmdb1 x_scmdb3))
            (x_scmdb1 x_scmdb2))
        x₆ x₃)
      (OfNat.ofNat.{u_2} (nat_lit 0))) :
  HasQuotient.Quotient.{u_2, u_2}
    (↥(HSMul.hSMul.{u_1, u_2, u_2} (β := Submodule.{u_1, u_2} x₀ x₂) (HPow.hPow.{u_1, 0, u_1} x₁ x₃)
        Top.top.{u_2}))
    (HSMul.hSMul.{u_1, u_2, u_2} (β :=
      Submodule.{u_1, u_2} x₀
        ↥(HSMul.hSMul.{u_1, u_2, u_2} (β := Submodule.{u_1, u_2} x₀ x₂)
            (HPow.hPow.{u_1, 0, u_1} x₁ x₃) Top.top.{u_2}))
      (HPow.hPow.{u_1, 0, u_1} x₁ x₄) Top.top.{u_2})
```

## c=152394 ContMDiffMonoidMorphism.mk.inj  [theorem; Mathlib.Geometry.Manifold.Algebra.Monoid]  L4 alpha n=1288 spans=133/29
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'mismatch'], [4, 'alpha']]
```
{x₀ : Type u_1}
  {x₁ : NontriviallyNormedField.{u_1} x₀} {x₂ : Type u_2} {x₃ : TopologicalSpace.{u_2} x₂}
  {x₄ : Type u_3} {x₅ : NormedAddCommGroup.{u_3} x₄} {x₆ : NormedSpace.{u_1, u_3} x₀ x₄}
  {x₇ : Type u_5} {x₈ : TopologicalSpace.{u_5} x₇} {x₉ : Type u_6}
  {x₁₀ : NormedAddCommGroup.{u_6} x₉} {x₁₁ : NormedSpace.{u_1, u_6} x₀ x₉}
  {x₁₂ : ModelWithCorners.{u_1, u_3, u_2} x₀ x₄ x₂}
  {x₁₃ : ModelWithCorners.{u_1, u_6, u_5} x₀ x₉ x₇} {x₁₄ : WithTop.{0} ℕ∞} {x₁₅ : Type u_8}
  {x₁₆ : TopologicalSpace.{u_8} x₁₅} {x₁₇ : ChartedSpace.{u_2, u_8} x₂ x₁₅} {x₁₈ : Monoid.{u_8} x₁₅}
  {x₁₉ : Type u_9} {x₂₀ : TopologicalSpace.{u_9} x₁₉} {x₂₁ : ChartedSpace.{u_5, u_9} x₇ x₁₉}
  {x₂₂ : Monoid.{u_9} x₁₉} {x₂₃ : MonoidHom.{u_8, u_9} x₁₅ x₁₉}
  {h₀ :
    ContMDiff.{u_1, u_3, u_2, u_8, u_6, u_5, u_9} x₁₂ x₁₃ x₁₄
      (OneHom.toFun.{u_8, u_9} (MonoidHom.toOneHom.{u_8, u_9} x₂₃))}
  {x₂₄ : MonoidHom.{u_8, u_9} x₁₅ x₁₉}
  {h₁ :
    ContMDiff.{u_1, u_3, u_2, u_8, u_6, u_5, u_9} x₁₂ x₁₃ x₁₄
      (OneHom.toFun.{u_8, u_9} (MonoidHom.toOneHom.{u_8, u_9} x₂₄))} :
  Eq.{max (u_8 + 1) (u_9 + 1)}
      (ContMDiffMonoidMorphism.mk.{u_1, u_2, u_3, u_5, u_6, u_8, u_9} x₂₃ h₀)
      (ContMDiffMonoidMorphism.mk.{u_1, u_2, u_3, u_5, u_6, u_8, u_9} x₂₄ h₁) →
    Eq.{max (u_8 + 1) (u_9 + 1)} x₂₃ x₂₄
```

## c=154147 ContinuousAlgHom.cont  [projection; Mathlib.Topology.Algebra.Algebra]  L4 alpha n=503 spans=48/14
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'mismatch'], [4, 'alpha']]
```
{x₀ : Type u_3} [CommSemiring.{u_3} x₀] {x₁ : Type u_4}
  [Semiring.{u_4} x₁] [TopologicalSpace.{u_4} x₁] {x₂ : Type u_5} [Semiring.{u_5} x₂]
  [TopologicalSpace.{u_5} x₂] [Algebra.{u_3, u_4} x₀ x₁] [Algebra.{u_3, u_5} x₀ x₂]
  (x₃ : ContinuousAlgHom.{u_3, u_4, u_5} x₀ x₁ x₂) :
  Continuous.{u_4, u_5}
    (OneHom.toFun.{u_4, u_5}
      (MonoidHom.toOneHom.{u_4, u_5}
        (RingHom.toMonoidHom.{u_4, u_5}
          (AlgHom.toRingHom.{u_3, u_4, u_5} (ContinuousAlgHom.toAlgHom.{u_3, u_4, u_5} x₃)))))
```


# sig|L5

## c=201738 FirstOrder.Language.BoundedFormula.restrictFreeVar.eq_def  [theorem; Mathlib.ModelTheory.Semantics]  L5 alpha n=6606 spans=374/106
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : FirstOrder.Language.{u, v}} {x₁ : Type u'} {x₂ : Type v'} [DecidableEq.{u' + 1} x₁]
  (x₃ : Nat) (x₄ : FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₁ x₃)
  (x₅ :
    (Subtype.{u' + 1} fun (x₆ : x₁) ↦
        Membership.mem.{u', u'} (FirstOrder.Language.BoundedFormula.freeVarFinset.{u, v, u'} x₄)
          x₆) →
      x₂) :
  Eq.{(max u v v') + 1} (FirstOrder.Language.BoundedFormula.restrictFreeVar.{u, v, u', v'} x₄ x₅)
    (FirstOrder.Language.BoundedFormula.restrictFreeVar.match_1.{u, v, u',
        max (max (u + 1) (v + 1)) (v' + 1), v'}
      (fun (x₇ : Nat) (x₈ : FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₁ x₇)
          (x₉ :
            (Subtype.{u' + 1} fun (x₁₀ : x₁) ↦
                Membership.mem.{u', u'}
                  (FirstOrder.Language.BoundedFormula.freeVarFinset.{u, v, u'} x₈) x₁₀) →
              x₂) ↦
        FirstOrder.Language.BoundedFormula.{u, v, v'} x₀ x₂ x₇)
      x₃ x₄ x₅
      (fun (x₁₁ : Nat)
          (x₁₂ :
            (Subtype.{u' + 1} fun (x₁₃ : x₁) ↦
                Membership.mem.{u', u'} (γ := Finset.{u'} x₁)
                  (FirstOrder.Language.BoundedFormula.freeVarFinset.{u, v, u'} (L := x₀) (n := x₁₁)
                    FirstOrder.Language.BoundedFormula.falsum.{u, v, u'})
                  x₁₃) →
              x₂) ↦
        FirstOrder.Language.BoundedFormula.falsum.{u, v, v'})
      (fun (x₁₄ : Nat) (x₁₅ x₁₆ : FirstOrder.Language.Term.{u, v, u'} x₀ (Sum.{u', 0} x₁ (Fin x₁₄)))
          (x₁₇ :
            (Subtype.{u' + 1} fun (x₁₈ : x₁) ↦
                Membership.mem.{u', u'}
                  (FirstOrder.Language.BoundedFormula.freeVarFinset.{u, v, u'}
                    (FirstOrder.Language.BoundedFormula.equal.{u, v, u'} x₁₅ x₁₆))
                  x₁₈) →
              x₂) ↦
        FirstOrder.Language.BoundedFormula.equal.{u, v, v'}
          (FirstOrder.Language.Term.restrictVarLeft.{u, v, u', v', 0} x₁₅
            (Function.comp.{u' + 1, u' + 1, v' + 1} x₁₇
              (Set.inclusion.{u'} (s :=
                SetLike.coe.{u', u'} (FirstOrder.Language.Term.varFinsetLeft.{u, v, u', 0} x₁₅))
                (t :=
                SetLike.coe.{u', u'}
                  (FirstOrder.Language.BoundedFormula.freeVarFinset.{u, v, u'}
                    (FirstOrder.Language.BoundedFormula.equal.{u, v, u'} x₁₅ x₁₆)))
                (FirstOrder.Language.BoundedFormula.restrictFreeVar._proof_1.{u', u, v} x₁₄ x₁₅
                  x₁₆))))
          (FirstOrder.Language.Term.restrictVarLeft.{u
…[truncated]
```

## c=526529 Subgroup.upperCentralSeriesAux.match_1.congr_eq_2  [theorem; Mathlib.GroupTheory.Nilpotent]  L5 alpha n=243 spans=43/11
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
(x₀ : Nat → Sort u_1) (x₁ : Nat)
  (x₂ : Unit → x₀ (OfNat.ofNat.{0} (nat_lit 0))) (x₄ : (x₅ : Nat) → x₀ (Nat.succ x₅)) (x₆ : Nat)
  (h₀ : Eq.{1} x₁ (Nat.succ x₆)) :
  HEq.{u_1} (Subgroup.upperCentralSeriesAux.match_1.{u_1} x₀ x₁ x₂ x₄) (x₄ x₆)
```

## c=27367 Algebra.TensorProduct.linearEquivIncludeRange  [def; Mathlib.LinearAlgebra.TensorProduct.Subalgebra]  L5 defeq_inst n=1044 spans=82/23
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'defeq_inst']]
```
(x₀ : Type u_1) (x₁ : Type u_2)
  (x₂ : Type u_3) [CommSemiring.{u_1} x₀] [Semiring.{u_2} x₁] [Algebra.{u_1, u_2} x₀ x₁]
  [Semiring.{u_3} x₂] [Algebra.{u_1, u_3} x₀ x₂] :
  LinearEquiv.{u_1, u_1, max u_3 u_2, max u_2 u_3} (RingHom.id.{u_1} x₀)
    (TensorProduct.{u_1, u_2, u_3} x₀ x₁ x₂)
    (TensorProduct.{u_1, max u_2 u_3, max u_2 u_3} x₀
      (Subtype.{(max u_2 u_3) + 1} fun (x₃ : TensorProduct.{u_1, u_2, u_3} x₀ x₁ x₂) ↦
        Membership.mem.{max u_2 u_3, max u_2 u_3} (γ :=
          Subalgebra.{u_1, max u_2 u_3} x₀ (TensorProduct.{u_1, u_2, u_3} x₀ x₁ x₂))
          (AlgHom.range.{u_1, u_2, max u_2 u_3}
            Algebra.TensorProduct.includeLeft.{u_1, u_1, u_2, u_3})
          x₃)
      (Subtype.{(max u_2 u_3) + 1} fun (x₄ : TensorProduct.{u_1, u_2, u_3} x₀ x₁ x₂) ↦
        Membership.mem.{max u_2 u_3, max u_2 u_3} (γ :=
          Subalgebra.{u_1, max u_2 u_3} x₀ (TensorProduct.{u_1, u_2, u_3} x₀ x₁ x₂))
          (AlgHom.range.{u_1, u_3, max u_2 u_3} Algebra.TensorProduct.includeRight.{u_1, u_2, u_3})
          x₄))
```

## c=1874 AddAction.orbitRel.Quotient.quotient_vadd_eq  [theorem; Mathlib.GroupTheory.GroupAction.Defs]  L5 alpha n=296 spans=34/8
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  [AddGroup.{u_1} x₀] [AddAction.{u_1, u_2} x₀ x₁] {x₂ : x₀} {x₃ : x₁} :
  Eq.{u_2 + 1}
    (Quotient.mk.{u_2 + 1} (AddAction.orbitRel.{u_1, u_2} x₀ x₁)
      (HVAdd.hVAdd.{u_1, u_2, u_2} x₂ x₃))
    (Quotient.mk.{u_2 + 1} (AddAction.orbitRel.{u_1, u_2} x₀ x₁) x₃)
```

## c=409748 Ordnode.foldr.eq_def  [theorem; Mathlib.Data.Ordmap.Invariants]  L5 alpha n=436 spans=66/10
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Sort u_2} (x₂ : x₀ → x₁ → x₁)
  (x₃ : Ordnode.{u_1} x₀) (x₄ : x₁) :
  Eq.{u_2} (Ordnode.foldr.{u_1, u_2} x₂ x₃ x₄)
    (Ordnode.foldr.match_1.{u_1, u_2, u_2} (fun (x₅ : Ordnode.{u_1} x₀) (x₆ : x₁) ↦ x₁) x₃ x₄
      (fun (x₇ : x₁) ↦ x₇)
      fun (x₈ : Nat) (x₉ : Ordnode.{u_1} x₀) (x₁₀ : x₀) (x₁₁ : Ordnode.{u_1} x₀) (x₁₂ : x₁) ↦
      Ordnode.foldr.{u_1, u_2} x₂ x₉ (x₂ x₁₀ (Ordnode.foldr.{u_1, u_2} x₂ x₁₁ x₁₂)))
```

## c=201616 FirstOrder.Language.BoundedFormula.mapTermRel.eq_def  [theorem; Mathlib.ModelTheory.Syntax]  L5 alpha n=2491 spans=232/55
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : FirstOrder.Language.{u, v}} {x₁ : FirstOrder.Language.{u_2, u_3}} {x₂ : Type u'}
  {x₃ : Type v'} {x₄ : Nat → Nat}
  (x₅ :
    (x₆ : Nat) →
      FirstOrder.Language.Term.{u, v, u'} x₀ (Sum.{u', 0} x₂ (Fin x₆)) →
        FirstOrder.Language.Term.{u_2, u_3, v'} x₁ (Sum.{v', 0} x₃ (Fin (x₄ x₆))))
  (x₇ :
    (x₈ : Nat) →
      FirstOrder.Language.Relations.{u, v} x₀ x₈ → FirstOrder.Language.Relations.{u_2, u_3} x₁ x₈)
  (x₉ :
    (x₁₀ : Nat) →
      FirstOrder.Language.BoundedFormula.{u_2, u_3, v'} x₁ x₃
          (x₄ (HAdd.hAdd.{0, 0, 0} x₁₀ (OfNat.ofNat.{0} (nat_lit 1)))) →
        FirstOrder.Language.BoundedFormula.{u_2, u_3, v'} x₁ x₃
          (HAdd.hAdd.{0, 0, 0} (x₄ x₁₀) (OfNat.ofNat.{0} (nat_lit 1))))
  (x₁₁ : Nat) (x₁₂ : FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₂ x₁₁) :
  Eq.{(max u_2 u_3 v') + 1}
    (FirstOrder.Language.BoundedFormula.mapTermRel.{u, v, u', v', u_2, u_3} x₅ x₇ x₉ x₁₂)
    (FirstOrder.Language.BoundedFormula.freeVarFinset.match_1.{u, v, u',
        max (max (v' + 1) (u_3 + 1)) (u_2 + 1)}
      (fun (x₁₃ : Nat) (x₁₄ : FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₂ x₁₃) ↦
        FirstOrder.Language.BoundedFormula.{u_2, u_3, v'} x₁ x₃ (x₄ x₁₃))
      x₁₁ x₁₂ (fun (x₁₅ : Nat) ↦ FirstOrder.Language.BoundedFormula.falsum.{u_2, u_3, v'})
      (fun (x₁₆ : Nat)
          (x₁₇ x₁₈ : FirstOrder.Language.Term.{u, v, u'} x₀ (Sum.{u', 0} x₂ (Fin x₁₆))) ↦
        FirstOrder.Language.BoundedFormula.equal.{u_2, u_3, v'} (x₅ x₁₆ x₁₇) (x₅ x₁₆ x₁₈))
      (fun (x₁₉ x₂₀ : Nat) (x₂₁ : FirstOrder.Language.Relations.{u, v} x₀ x₂₀)
          (x₂₂ : Fin x₂₀ → FirstOrder.Language.Term.{u, v, u'} x₀ (Sum.{u', 0} x₂ (Fin x₁₉))) ↦
        FirstOrder.Language.BoundedFormula.rel.{u_2, u_3, v'} (x₇ x₂₀ x₂₁) fun (x₂₃ : Fin x₂₀) ↦
          x₅ x₁₉ (x₂₂ x₂₃))
      (fun (x₂₄ : Nat) (x₂₅ x₂₆ : FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₂ x₂₄) ↦
        FirstOrder.Language.BoundedFormula.imp.{u_2, u_3, v'}
          (FirstOrder.Language.BoundedFormula.mapTermRel.{u, v, u', v', u_2, u_3} x₅ x₇ x₉ x₂₅)
          (FirstOrder.Language.BoundedFormula.mapTermRel.{u, v, u', v', u_2, u_3} x₅ x₇ x₉ x₂₆))
      fun (x₂₇ : Nat)
        (x₂₈ :
          FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₂
            (HAdd.hAdd.{0, 0, 0} x₂₇ (OfNat.ofNat.{0} (nat_lit 1)))) ↦
      FirstOrder.Language.BoundedFormula.all.{u_2, u_3, v'}
        (x₉ x₂₇
          (FirstOrder.Language.BoundedFormula.mapTermRel.{u, v, u', v', u_2, u_3} x₅ x₇ x₉ x₂₈)))
```

## c=148575 Composition.recOnSingleAppend.eq_def  [theorem; Mathlib.Combinatorics.Enumerative.Composition]  L5 defeq_inst n=2580 spans=274/79
tries: [[0, 'elab_error'], [1, 'mismatch'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'defeq_inst']]
```
{x₀ : (x₁ : Nat) → Composition x₁ → Sort u_1} {x₂ : Nat}
  (x₃ : Composition x₂)
  (x₄ : x₀ (OfNat.ofNat.{0} (nat_lit 0)) (Composition.ones (OfNat.ofNat.{0} (nat_lit 0))))
  (x₅ :
    (x₆ x₇ : Nat) →
      (x₈ : Composition x₇) →
        x₀ x₇ x₈ →
          x₀ (HAdd.hAdd.{0, 0, 0} (HAdd.hAdd.{0, 0, 0} x₆ (OfNat.ofNat.{0} (nat_lit 1))) x₇)
            (Composition.append
              (Composition.single (HAdd.hAdd.{0, 0, 0} x₆ (OfNat.ofNat.{0} (nat_lit 1)))
                (Nat.succ_pos x₆))
              x₈)) :
  Eq.{u_1} (Composition.recOnSingleAppend.{u_1} (motive := x₀) x₃ x₄ x₅)
    (Composition.recOnSingleAppend.match_3.{u_1} (fun (x₉ : Nat) (x₁₀ : Composition x₉) ↦ x₀ x₉ x₁₀)
      x₂ x₃
      fun (x₁₁ : List.{0} Nat)
        (h₀ :
          ∀ {x₁₂ : Nat},
            Membership.mem.{0, 0} x₁₁ x₁₂ → LT.lt.{0} (OfNat.ofNat.{0} (nat_lit 0)) x₁₂) ↦
      Composition.recOnSingleAppend.match_1.{u_1}
        (fun (x₁₃ : List.{0} Nat)
            (h₁ :
              ∀ {x₁₄ : Nat},
                Membership.mem.{0, 0} x₁₃ x₁₄ → LT.lt.{0} (OfNat.ofNat.{0} (nat_lit 0)) x₁₄) ↦
          x₀ (List.sum.{0} x₁₃)
            { blocks := x₁₃, blocks_pos := @h₁,
              blocks_sum := Composition.recOnSingleAppend._proof_1 x₁₃ :
              Composition (List.sum.{0} x₁₃) })
        x₁₁ (@h₀)
        (fun
            (h₂ :
              ∀ {x₁₅ : Nat},
                Membership.mem.{0, 0} (γ := List.{0} Nat) List.nil.{0} x₁₅ →
                  LT.lt.{0} (OfNat.ofNat.{0} (nat_lit 0)) x₁₅) ↦
          x₄)
        (fun (x₁₆ : List.{0} Nat)
            (h₃ :
              ∀ {x₁₇ : Nat},
                Membership.mem.{0, 0} (List.cons.{0} (OfNat.ofNat.{0} (nat_lit 0)) x₁₆) x₁₇ →
                  LT.lt.{0} (OfNat.ofNat.{0} (nat_lit 0)) x₁₇) ↦
          False.elim.{u_1} (Composition.recOnSingleAppend._proof_3 x₁₆ @h₃))
        fun (x₁₈ : Nat) (x₁₉ : List.{0} Nat)
          (h₄ :
            ∀ {x₂₀ : Nat},
              Membership.mem.{0, 0}
                  (List.cons.{0} (HAdd.hAdd.{0, 0, 0} x₁₈ (OfNat.ofNat.{0} (nat_lit 1))) x₁₉) x₂₀ →
                LT.lt.{0} (OfNat.ofNat.{0} (nat_lit 0)) x₂₀) ↦
        x₅ x₁₈ (List.sum.{0} x₁₉)
          { blocks := x₁₉, blocks_pos := @Composition.recOnSingleAppend._proof_4 x₁₈ x₁₉ @h₄,
            blocks_sum := Composition.recOnSingleAppend._proof_5 x₁₉ }
          (Composition.recOnSingleAppend.{u_1} (motive := x₀)
            { blocks := x₁₉, blocks_pos := @Composition.recOnSingleAppend._proof_4 x₁₈ x₁₉ @h₄,
            
…[truncated]
```

## c=479624 SimpleGraph.bipartiteDoubleCover.match_1.congr_eq_2  [theorem; Mathlib.Combinatorics.SimpleGraph.Bipartite]  L5 alpha n=529 spans=84/13
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1}
  (x₁ : Sum.{u_1, u_1} x₀ x₀ → Sum.{u_1, u_1} x₀ x₀ → Sort u_2) (x₂ x₃ : Sum.{u_1, u_1} x₀ x₀)
  (x₄ : (x₅ x₆ : x₀) → x₁ (Sum.inl.{u_1, u_1} x₅) (Sum.inr.{u_1, u_1} x₆))
  (x₇ : (x₈ x₉ : x₀) → x₁ (Sum.inr.{u_1, u_1} x₈) (Sum.inl.{u_1, u_1} x₉))
  (x₁₀ : (x₁₁ x₁₂ : Sum.{u_1, u_1} x₀ x₀) → x₁ x₁₁ x₁₂) (x₁₃ x₁₄ : x₀)
  (h₀ : Eq.{u_1 + 1} x₂ (Sum.inr.{u_1, u_1} x₁₃)) (h₁ : Eq.{u_1 + 1} x₃ (Sum.inl.{u_1, u_1} x₁₄)) :
  HEq.{u_2} (SimpleGraph.bipartiteDoubleCover.match_1.{u_1, u_2} x₁ x₂ x₃ x₄ x₇ x₁₀) (x₇ x₁₃ x₁₄)
```

## c=190458 FinVec.Exists.eq_def  [theorem; Mathlib.Data.Fin.Tuple.Reflection]  L5 alpha n=544 spans=85/18
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} (x₁ : Nat) (x₂ : (Fin x₁ → x₀) → Prop) :
  Eq.{1} (FinVec.Exists.{u_1} x₂)
    (FinVec.Forall.match_1.{1, u_1} (fun (x₃ : Nat) (x₄ : (Fin x₃ → x₀) → Prop) ↦ Prop) x₁ x₂
      (fun (x₅ : (Fin (OfNat.ofNat.{0} (nat_lit 0)) → x₀) → Prop) ↦ x₅ Matrix.vecEmpty.{u_1})
      fun (x₆ : Nat)
        (x₇ : (Fin (HAdd.hAdd.{0, 0, 0} x₆ (OfNat.ofNat.{0} (nat_lit 1))) → x₀) → Prop) ↦
      Exists.{u_1 + 1} fun (x₈ : x₀) ↦
        FinVec.Exists.{u_1} (α := x₀) (m := x₆) fun (x₉ : Fin x₆ → x₀) ↦
          x₇ (Matrix.vecCons.{u_1} x₈ x₉))
```

## c=530194 Submodule.topEquiv_symm_apply_coe  [theorem; Mathlib.Algebra.Module.Submodule.Lattice]  L5 alpha n=812 spans=73/21
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_3} [Semiring.{u_1} x₀]
  [AddCommMonoid.{u_3} x₁] [Module.{u_1, u_3} x₀ x₁] (x₂ : x₁) :
  Eq.{u_3 + 1}
    (Subtype.val.{u_3 + 1} (p := fun (x_scmdb0 : x₁) ↦
      Membership.mem.{u_3, u_3} (γ := Submodule.{u_1, u_3} x₀ x₁) Top.top.{u_3} x_scmdb0)
      (DFunLike.coe.{u_3 + 1, u_3 + 1, u_3 + 1} (F :=
        LinearEquiv.{u_1, u_1, u_3, u_3} (RingHom.id.{u_1} x₀) x₁
          (Subtype.{u_3 + 1} fun (x_scmdb0 : x₁) ↦
            Membership.mem.{u_3, u_3} (γ := Submodule.{u_1, u_3} x₀ x₁) Top.top.{u_3} x_scmdb0))
        (β := fun (x_scmdb1 : x₁) ↦
        Subtype.{u_3 + 1} fun (x_scmdb2 : x₁) ↦
          Membership.mem.{u_3, u_3} (γ := Submodule.{u_1, u_3} x₀ x₁) Top.top.{u_3} x_scmdb2)
        (LinearEquiv.symm.{u_1, u_1, u_3, u_3} Submodule.topEquiv.{u_1, u_3}) x₂))
    x₂
```

## c=710295 continuousMultilinearCurryLeftEquiv  [def; Mathlib.Analysis.Normed.Module.Multilinear.Curry]  L5 alpha n=632 spans=83/21
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
(x₀ : Type u) {x₁ : Nat}
  (x₂ : Fin (Nat.succ x₁) → Type wEi) (x₃ : Type wG) [NontriviallyNormedField.{u} x₀]
  [(x₄ : Fin (Nat.succ x₁)) → NormedAddCommGroup.{wEi} (x₂ x₄)]
  [(x₅ : Fin (Nat.succ x₁)) → NormedSpace.{u, wEi} x₀ (x₂ x₅)] [NormedAddCommGroup.{wG} x₃]
  [NormedSpace.{u, wG} x₀ x₃] :
  LinearIsometryEquiv.{u, u, max wG wEi, max wG wEi} (RingHom.id.{u} x₀)
    (ContinuousMultilinearMap.{u, 0, wEi, wG} x₀ x₂ x₃)
    (ContinuousLinearMap.{u, u, wEi, max wG wEi} (RingHom.id.{u} x₀)
      (x₂ (OfNat.ofNat.{0} (nat_lit 0)))
      (ContinuousMultilinearMap.{u, 0, wEi, wG} x₀ (fun (x₆ : Fin x₁) ↦ x₂ (Fin.succ x₆)) x₃))
```

## c=529543 Submodule.rTensorOne  [def; Mathlib.LinearAlgebra.TensorProduct.Submodule]  L5 alpha n=448 spans=58/15
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u} {x₁ : Type v} [CommSemiring.{u} x₀] [Semiring.{v} x₁]
  [Algebra.{u, v} x₀ x₁] (x₂ : Submodule.{u, v} x₀ x₁) :
  LinearEquiv.{u, u, v, v} (RingHom.id.{u} x₀)
    (TensorProduct.{u, v, v} x₀ (Subtype.{v + 1} fun (x₃ : x₁) ↦ Membership.mem.{v, v} x₂ x₃)
      (Subtype.{v + 1} fun (x₄ : x₁) ↦
        Membership.mem.{v, v} (γ := Subalgebra.{u, v} x₀ x₁) Bot.bot.{v} x₄))
    (Subtype.{v + 1} fun (x₅ : x₁) ↦ Membership.mem.{v, v} x₂ x₅)
```

## c=733673 mdifferentiable_addInvariantVectorField  [theorem; Mathlib.Geometry.Manifold.GroupLieAlgebra]  L5 alpha_norm n=867 spans=78/19
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha_norm']]
```
{x₀ : Type u_1}
  [NontriviallyNormedField.{u_1} x₀] {x₁ : Type u_2} [TopologicalSpace.{u_2} x₁] {x₂ : Type u_3}
  [NormedAddCommGroup.{u_3} x₂] [NormedSpace.{u_1, u_3} x₀ x₂]
  {x₃ : ModelWithCorners.{u_1, u_3, u_2} x₀ x₂ x₁} {x₄ : Type u_4} [TopologicalSpace.{u_4} x₄]
  [ChartedSpace.{u_2, u_4} x₁ x₄] [AddGroup.{u_4} x₄]
  [LieAddGroup.{u_1, u_2, u_3, u_4} x₃ (minSmoothness.{u_1} x₀ (OfNat.ofNat.{0} (nat_lit 3))) x₄]
  (x₅ : AddGroupLieAlgebra.{u_1, u_2, u_3, u_4} x₃ x₄) :
  MDifferentiable.{u_1, u_3, u_2, u_4, u_3, max u_2 u_3, max u_3 u_4} x₃
    (ModelWithCorners.tangent.{u_1, u_3, u_2} x₃) (M' :=
    Bundle.TotalSpace.{u_4, u_3, u_3} (B := x₄) x₂ (TangentSpace.{u_3, u_1, u_2, u_4} x₃))
    fun (x₆ : x₄) ↦
    Bundle.TotalSpace.mk.{u_4, u_3, u_3} (E := TangentSpace.{u_3, u_1, u_2, u_4} x₃) x₆
      (addInvariantVectorField.{u_1, u_2, u_3, u_4} x₅ x₆)
```

## c=11478 AddSubgroup.instUniqueSubtypeMemBot  [instance; Mathlib.Algebra.Group.Subgroup.Lattice]  L5 alpha n=173 spans=19/6
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} [AddGroup.{u_1} x₀] :
  Unique.{u_1 + 1}
    (Subtype.{u_1 + 1} fun (x₁ : x₀) ↦
      Membership.mem.{u_1, u_1} (γ := AddSubgroup.{u_1} x₀) Bot.bot.{u_1} x₁)
```

## c=479240 SimpleGraph.Walk.ofBoxProdRight.eq_def  [theorem; Mathlib.Combinatorics.SimpleGraph.Prod]  L5 alpha n=1943 spans=180/50
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  {x₂ : SimpleGraph.{u_1} x₀} {x₃ : SimpleGraph.{u_2} x₁} [DecidableEq.{u_1 + 1} x₀]
  [DecidableRel.{u_2 + 1, u_2 + 1} (SimpleGraph.Adj.{u_2} x₃)] {x₄ x₅ : Prod.{u_1, u_2} x₀ x₁}
  (x₆ : SimpleGraph.Walk.{max u_1 u_2} (SimpleGraph.boxProd.{u_1, u_2} x₂ x₃) x₄ x₅) :
  Eq.{u_2 + 1} (SimpleGraph.Walk.ofBoxProdRight.{u_1, u_2} x₆)
    (SimpleGraph.Walk.ofBoxProdLeft.match_1.{u_1, u_2, u_2 + 1}
      (fun (x₇ : Prod.{u_1, u_2} x₀ x₁)
          (x₈ : SimpleGraph.Walk.{max u_1 u_2} (SimpleGraph.boxProd.{u_1, u_2} x₂ x₃) x₄ x₇) ↦
        SimpleGraph.Walk.{u_2} x₃ (Prod.snd.{u_1, u_2} x₄) (Prod.snd.{u_1, u_2} x₇))
      x₅ x₆ (fun (x₉ : Unit) ↦ SimpleGraph.Walk.nil.{u_2})
      fun (x₁₀ x₁₁ : Prod.{u_1, u_2} x₀ x₁)
        (h₀ : SimpleGraph.Adj.{max u_1 u_2} (SimpleGraph.boxProd.{u_1, u_2} x₂ x₃) x₄ x₁₁)
        (x₁₂ : SimpleGraph.Walk.{max u_1 u_2} (SimpleGraph.boxProd.{u_1, u_2} x₂ x₃) x₁₁ x₁₀) ↦
      Or.by_cases.{u_2 + 1} (SimpleGraph.Walk.ofBoxProdRight._proof_1.{u_2, u_1} x₁₁ h₀)
        (fun
            (h₁ :
              And (SimpleGraph.Adj.{u_2} x₃ (Prod.snd.{u_1, u_2} x₄) (Prod.snd.{u_1, u_2} x₁₁))
                (Eq.{u_1 + 1} (Prod.fst.{u_1, u_2} x₄) (Prod.fst.{u_1, u_2} x₁₁))) ↦
          SimpleGraph.Walk.cons.{u_2} (SimpleGraph.Walk.ofBoxProdRight._proof_2.{u_2, u_1} x₁₁ h₁)
            (SimpleGraph.Walk.ofBoxProdRight.{u_1, u_2} x₁₂))
        fun
          (h₂ :
            And (SimpleGraph.Adj.{u_1} x₂ (Prod.fst.{u_1, u_2} x₄) (Prod.fst.{u_1, u_2} x₁₁))
              (Eq.{u_2 + 1} (Prod.snd.{u_1, u_2} x₄) (Prod.snd.{u_1, u_2} x₁₁))) ↦
        Eq.rec.{u_2 + 1, u_2 + 1} (motive :=
          fun (x_scmdb0 : x₁) (x_scmdb1 : Eq.{u_2 + 1} (Prod.snd.{u_1, u_2} x₁₁) x_scmdb0) ↦
          SimpleGraph.Walk.{u_2} x₃ x_scmdb0 (Prod.snd.{u_1, u_2} x₁₀))
          (SimpleGraph.Walk.ofBoxProdRight.{u_1, u_2} x₁₂)
          (SimpleGraph.Walk.ofBoxProdRight._proof_3.{u_2, u_1} x₁₁ h₂))
```

## c=555833 UnitAddTorus.mFourierBasis  [def; Mathlib.Analysis.Fourier.AddCircleMulti]  L5 defeq_inst n=587 spans=41/19
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'defeq_inst']]
```
{x₀ : Type u_1} [Fintype.{u_1} x₀] :
  HilbertBasis.{u_1, 0, u_1} (x₀ → Int) Complex
    (Subtype.{u_1 + 1}
      fun
        (x₁ :
          MeasureTheory.AEEqFun.{u_1, 0} (UnitAddTorus.{u_1} x₀) Complex
            MeasureTheory.MeasureSpace.volume.{u_1}) ↦
      Membership.mem.{u_1, u_1} (γ :=
        AddSubgroup.{u_1}
          (MeasureTheory.AEEqFun.{u_1, 0} (UnitAddTorus.{u_1} x₀) Complex
            MeasureTheory.MeasureSpace.volume.{u_1}))
        (MeasureTheory.Lp.{0, u_1} Complex (OfNat.ofNat.{0} (nat_lit 2))
          MeasureTheory.MeasureSpace.volume.{u_1})
        x₁)
```

## c=547482 Turing.TM0to1.tr.match_1.congr_eq_1  [theorem; Mathlib.Computability.TuringMachine.PostTuringMachine]  L5 alpha n=511 spans=63/16
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  (x₂ : Option.{max u_1 u_2} (Prod.{u_2, u_1} x₁ (Turing.TM0.Stmt.{u_1} x₀)) → Sort u_3)
  (x₃ : Option.{max u_1 u_2} (Prod.{u_2, u_1} x₁ (Turing.TM0.Stmt.{u_1} x₀)))
  (x₄ : Unit → x₂ Option.none.{max u_1 u_2})
  (x₆ :
    (x₇ : x₁) →
      (x₈ : Turing.TM0.Stmt.{u_1} x₀) → x₂ (Option.some.{max u_1 u_2} (Prod.mk.{u_2, u_1} x₇ x₈)))
  (h₀ : Eq.{(max u_1 u_2) + 1} x₃ Option.none.{max u_1 u_2}) :
  HEq.{u_3} (Turing.TM0to1.tr.match_1.{u_1, u_2, u_3} x₂ x₃ x₄ x₆) (x₄ Unit.unit)
```

## c=189493 Fin.succAboveOrderIso  [def; Mathlib.Order.Fin.SuccAboveOrderIso]  L5 alpha n=423 spans=51/19
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Nat} (x₁ : Fin (HAdd.hAdd.{0, 0, 0} x₀ (OfNat.ofNat.{0} (nat_lit 2)))) :
  OrderIso.{0, 0} (Fin (HAdd.hAdd.{0, 0, 0} x₀ (OfNat.ofNat.{0} (nat_lit 1))))
    (Subtype.{1} fun (x₂ : Fin (HAdd.hAdd.{0, 0, 0} x₀ (OfNat.ofNat.{0} (nat_lit 2)))) ↦
      Membership.mem.{0, 0} (γ :=
        Finset.{0} (Fin (HAdd.hAdd.{0, 0, 0} x₀ (OfNat.ofNat.{0} (nat_lit 2)))))
        (Compl.compl.{0} (Singleton.singleton.{0, 0} x₁)) x₂)
```

## c=530193 Submodule.topEquiv_apply  [theorem; Mathlib.Algebra.Module.Submodule.Lattice]  L5 alpha n=902 spans=83/24
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_3} [Semiring.{u_1} x₀]
  [AddCommMonoid.{u_3} x₁] [Module.{u_1, u_3} x₀ x₁]
  (x₂ :
    Subtype.{u_3 + 1} fun (x₃ : x₁) ↦
      Membership.mem.{u_3, u_3} (γ := Submodule.{u_1, u_3} x₀ x₁) Top.top.{u_3} x₃) :
  Eq.{u_3 + 1}
    (DFunLike.coe.{u_3 + 1, u_3 + 1, u_3 + 1} (F :=
      LinearEquiv.{u_1, u_1, u_3, u_3} (RingHom.id.{u_1} x₀)
        (Subtype.{u_3 + 1} fun (x_scmdb0 : x₁) ↦
          Membership.mem.{u_3, u_3} (γ := Submodule.{u_1, u_3} x₀ x₁) Top.top.{u_3} x_scmdb0)
        x₁)
      (β :=
      fun
        (x_scmdb1 :
          Subtype.{u_3 + 1} fun (x_scmdb0 : x₁) ↦
            Membership.mem.{u_3, u_3} (γ := Submodule.{u_1, u_3} x₀ x₁) Top.top.{u_3} x_scmdb0) ↦
      x₁) Submodule.topEquiv.{u_1, u_3} x₂)
    (Subtype.val.{u_3 + 1} (p := fun (x_scmdb0 : x₁) ↦
      Membership.mem.{u_3, u_3} (γ := Submodule.{u_1, u_3} x₀ x₁) Top.top.{u_3} x_scmdb0) x₂)
```

## c=92338 CategoryTheory.Limits.MultispanIndex.multispanMapIso_inv_app  [theorem; Mathlib.CategoryTheory.Limits.Preserves.Shapes.Multiequalizer]  L5 alpha_norm n=1887 spans=95/28
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [CategoryTheory.Category.{v_1, u_1} x₀]
  [CategoryTheory.Category.{v_2, u_2} x₁] {x₂ : CategoryTheory.Limits.MultispanShape.{w, w'}}
  (x₃ : CategoryTheory.Limits.MultispanIndex.{w, w', v_1, u_1} x₂ x₀)
  (x₄ : CategoryTheory.Functor.{v_1, v_2, u_1, u_2} x₀ x₁)
  (x₅ : CategoryTheory.Limits.WalkingMultispan.{w, w'} x₂) :
  Eq.{v_2 + 1}
    (CategoryTheory.NatTrans.app.{max w w', v_2, max w w', u_2}
      (CategoryTheory.Iso.inv.{max (max v_2 w) w', max (max (max u_2 v_2) w) w'}
        (CategoryTheory.Limits.MultispanIndex.multispanMapIso.{w, w', v_1, u_1, v_2, u_2} x₃ x₄))
      x₅)
    (CategoryTheory.Iso.inv.{v_2, u_2}
      (CategoryTheory.Limits.MultispanIndex.multispanMapIso.match_1.{w, w', v_2 + 1}
        (fun (x₆ : CategoryTheory.Limits.WalkingMultispan.{w, w'} x₂) ↦
          CategoryTheory.Iso.{v_2, u_2}
            (CategoryTheory.Functor.obj.{max w w', v_2, max w w', u_2}
              (CategoryTheory.Limits.MultispanIndex.multispan.{w, w', v_2, u_2}
                (CategoryTheory.Limits.MultispanIndex.map.{w, w', v_1, u_1, v_2, u_2} x₃ x₄))
              x₆)
            (CategoryTheory.Functor.obj.{v_1, v_2, u_1, u_2} x₄
              (CategoryTheory.Functor.obj.{max w w', v_1, max w w', u_1}
                (CategoryTheory.Limits.MultispanIndex.multispan.{w, w', v_1, u_1} x₃) x₆)))
        x₅
        (fun (x₇ : CategoryTheory.Limits.MultispanShape.L.{w, w'} x₂) ↦
          CategoryTheory.Iso.refl.{v_2, u_2}
            (CategoryTheory.Functor.obj.{v_1, v_2, u_1, u_2} x₄
              (CategoryTheory.Limits.MultispanIndex.left.{w, w', v_1, u_1} x₃ x₇)))
        fun (x₈ : CategoryTheory.Limits.MultispanShape.R.{w, w'} x₂) ↦
        CategoryTheory.Iso.refl.{v_2, u_2}
          (CategoryTheory.Functor.obj.{v_1, v_2, u_1, u_2} x₄
            (CategoryTheory.Limits.MultispanIndex.right.{w, w', v_1, u_1} x₃ x₈))))
```

## c=26891 Algebra.RingHom.adjoinAlgebraMap  [def; Mathlib.RingTheory.Adjoin.Singleton]  L5 alpha n=902 spans=88/21
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [CommSemiring.{u_1} x₀] [CommSemiring.{u_2} x₁] [CommSemiring.{u_3} x₂] [Algebra.{u_1, u_2} x₀ x₁]
  [Algebra.{u_2, u_3} x₁ x₂] [Algebra.{u_1, u_3} x₀ x₂] [IsScalarTower.{u_1, u_2, u_3} x₀ x₁ x₂]
  (x₃ : x₁) :
  RingHom.{u_2, u_3}
    (Subtype.{u_2 + 1} fun (x₄ : x₁) ↦
      Membership.mem.{u_2, u_2} (γ := Subalgebra.{u_1, u_2} x₀ x₁)
        (Algebra.adjoin.{u_1, u_2} x₀ (Singleton.singleton.{u_2, u_2} x₃)) x₄)
    (Subtype.{u_3 + 1} fun (x₅ : x₂) ↦
      Membership.mem.{u_3, u_3} (γ := Subalgebra.{u_1, u_3} x₀ x₂)
        (Algebra.adjoin.{u_1, u_3} x₀
          (Singleton.singleton.{u_3, u_3} (α := x₂)
            (DFunLike.coe.{max (u_2 + 1) (u_3 + 1), u_2 + 1, u_3 + 1} (F :=
                RingHom.{u_2, u_3} x₁ x₂) (β := fun (x_scmdb0 : x₁) ↦ x₂)
                (Algebra.algebraMap.{u_2, u_3} x₁ x₂) x₃ :
              x₂)))
        x₅)
```

## c=201792 FirstOrder.Language.BoundedFormula.toPrenexImpRight.eq_def  [theorem; Mathlib.ModelTheory.Complexity]  L5 alpha n=1681 spans=117/30
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : FirstOrder.Language.{u, v}} {x₁ : Type u'} (x₂ : Nat)
  (x₃ x₄ : FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₁ x₂) :
  Eq.{(max u v u') + 1} (FirstOrder.Language.BoundedFormula.toPrenexImpRight.{u, v, u'} x₃ x₄)
    (FirstOrder.Language.BoundedFormula.toPrenexImpRight.match_1.{u, v, u',
        max (max (u + 1) (u' + 1)) (v + 1)}
      (fun (x₅ : Nat) (x₆ x₇ : FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₁ x₅) ↦
        FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₁ x₅)
      x₂ x₃ x₄
      (fun (x₈ : Nat) (x₉ : FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₁ x₈)
          (x₁₀ :
            FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₁
              (HAdd.hAdd.{0, 0, 0} x₈ (OfNat.ofNat.{0} (nat_lit 1)))) ↦
        FirstOrder.Language.BoundedFormula.ex.{u, v, u'}
          (FirstOrder.Language.BoundedFormula.toPrenexImpRight.{u, v, u'}
            (FirstOrder.Language.BoundedFormula.liftAt.{u, v, u'} (OfNat.ofNat.{0} (nat_lit 1)) x₈
              x₉)
            x₁₀))
      (fun (x₁₁ : Nat) (x₁₂ : FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₁ x₁₁)
          (x₁₃ :
            FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₁
              (HAdd.hAdd.{0, 0, 0} x₁₁ (OfNat.ofNat.{0} (nat_lit 1)))) ↦
        FirstOrder.Language.BoundedFormula.all.{u, v, u'}
          (FirstOrder.Language.BoundedFormula.toPrenexImpRight.{u, v, u'}
            (FirstOrder.Language.BoundedFormula.liftAt.{u, v, u'} (OfNat.ofNat.{0} (nat_lit 1)) x₁₁
              x₁₂)
            x₁₃))
      fun (x₁₄ : Nat) (x₁₅ x₁₆ : FirstOrder.Language.BoundedFormula.{u, v, u'} x₀ x₁ x₁₄) ↦
      FirstOrder.Language.BoundedFormula.imp.{u, v, u'} x₁₅ x₁₆)
```

## c=395501 NonUnitalSubsemiring.topEquiv  [def; Mathlib.RingTheory.NonUnitalSubsemiring.Basic]  L5 alpha n=192 spans=20/6
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u} [NonUnitalNonAssocSemiring.{u} x₀] :
  RingEquiv.{u, u}
    (Subtype.{u + 1} fun (x₁ : x₀) ↦
      Membership.mem.{u, u} (γ := NonUnitalSubsemiring.{u} x₀) Top.top.{u} x₁)
    x₀
```

## c=419928 Polynomial.Bivariate.Transcendental.algEquivAdjoin  [def; Mathlib.RingTheory.Adjoin.Polynomial.Bivariate]  L5 alpha n=434 spans=49/13
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  [CommRing.{u_1} x₀] [Ring.{u_2} x₁] [Algebra.{u_1, u_2} x₀ x₁] {x₂ : x₁}
  (h₀ : Transcendental.{u_1, u_2} x₀ x₂) :
  AlgEquiv.{u_1, u_1, u_2} x₀ (Polynomial.{u_1} (Polynomial.{u_1} x₀))
    (Polynomial.{u_2}
      (Subtype.{u_2 + 1} fun (x₃ : x₁) ↦
        Membership.mem.{u_2, u_2} (γ := Subalgebra.{u_1, u_2} x₀ x₁)
          (Algebra.adjoin.{u_1, u_2} x₀ (Singleton.singleton.{u_2, u_2} x₂)) x₃))
```

## c=202667 FirstOrder.Language.LHom.onTerm.eq_def  [theorem; Mathlib.ModelTheory.Syntax]  L5 alpha n=911 spans=75/18
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : FirstOrder.Language.{u, v}}
  {x₁ : FirstOrder.Language.{u_2, u_3}} {x₂ : Type u'}
  (x₃ : FirstOrder.Language.LHom.{u, v, u_2, u_3} x₀ x₁)
  (x₄ : FirstOrder.Language.Term.{u, v, u'} x₀ x₂) :
  Eq.{(max u_2 u') + 1} (FirstOrder.Language.LHom.onTerm.{u, v, u', u_2, u_3} x₃ x₄)
    (FirstOrder.Language.Term.varFinset.match_1.{u, v, u', max (u' + 1) (u_2 + 1)}
      (fun (x₅ : FirstOrder.Language.Term.{u, v, u'} x₀ x₂) ↦
        FirstOrder.Language.Term.{u_2, u_3, u'} x₁ x₂)
      x₄ (fun (x₆ : x₂) ↦ FirstOrder.Language.Term.var.{u_2, u_3, u'} x₆)
      fun (x₇ : Nat) (x₈ : FirstOrder.Language.Functions.{u, v} x₀ x₇)
        (x₉ : Fin x₇ → FirstOrder.Language.Term.{u, v, u'} x₀ x₂) ↦
      FirstOrder.Language.Term.func.{u_2, u_3, u'}
        (FirstOrder.Language.LHom.onFunction.{u, v, u_2, u_3} x₃ x₈) fun (x₁₀ : Fin x₇) ↦
        FirstOrder.Language.LHom.onTerm.{u, v, u', u_2, u_3} x₃ (x₉ x₁₀))
```


# sig|L6

## c=120018 CategoryTheory.ShortComplex.RightHomologyData.canonical_ι  [theorem; Mathlib.Algebra.Homology.ShortComplex.Homology]  L6 alpha n=1105 spans=76/14
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u}
  [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀]
  [inst_scmdb1 : @CategoryTheory.Limits.HasZeroMorphisms.{v, u} x₀ inst_scmdb0]
  (x₁ : @CategoryTheory.ShortComplex.{v, u} x₀ inst_scmdb0 inst_scmdb1)
  [inst_scmdb2 : @CategoryTheory.ShortComplex.HasHomology.{v, u} x₀ inst_scmdb0 inst_scmdb1 x₁] :
  @Eq.{v + 1}
    (@Quiver.Hom.{v, u} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v, u} x₀ inst_scmdb0))
      (@CategoryTheory.ShortComplex.homology.{v, u} x₀ inst_scmdb0 inst_scmdb1 x₁ inst_scmdb2)
      (@CategoryTheory.ShortComplex.opcycles.{v, u} x₀ inst_scmdb0 inst_scmdb1 x₁
        (@CategoryTheory.ShortComplex.hasRightHomology_of_hasHomology.{v, u} x₀ inst_scmdb0
          inst_scmdb1 x₁ inst_scmdb2)))
    (@CategoryTheory.ShortComplex.RightHomologyData.ι.{v, u} x₀ inst_scmdb0 inst_scmdb1 x₁
      (@CategoryTheory.ShortComplex.RightHomologyData.canonical.{v, u} x₀ inst_scmdb0 inst_scmdb1 x₁
        inst_scmdb2))
    (@CategoryTheory.ShortComplex.homologyι.{v, u} x₀ inst_scmdb0 inst_scmdb1 x₁ inst_scmdb2)
```

## c=123188 CategoryTheory.SimplicialObject.whiskering_map_app_app  [theorem; Mathlib.AlgebraicTopology.SimplicialObject.Basic]  L6 alpha n=22763 spans=1127/510
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
(x₀ : Type u)
  [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀] (x₁ : Type u_1)
  [inst_scmdb1 : CategoryTheory.Category.{v_1, u_1} x₁]
  {x₂ x₃ : @CategoryTheory.Functor.{v, v_1, u, u_1} x₀ inst_scmdb0 x₁ inst_scmdb1}
  (x₄ :
    @Quiver.Hom.{max u v_1, max (max (max u u_1) v) v_1}
      (@CategoryTheory.Functor.{v, v_1, u, u_1} x₀ inst_scmdb0 x₁ inst_scmdb1)
      (@CategoryTheory.CategoryStruct.toQuiver.{max u v_1, max (max (max u u_1) v) v_1}
        (@CategoryTheory.Functor.{v, v_1, u, u_1} x₀ inst_scmdb0 x₁ inst_scmdb1)
        (@CategoryTheory.Category.toCategoryStruct.{max u v_1, max (max (max u u_1) v) v_1}
          (@CategoryTheory.Functor.{v, v_1, u, u_1} x₀ inst_scmdb0 x₁ inst_scmdb1)
          (@CategoryTheory.Functor.category.{v, v_1, u, u_1} x₀ inst_scmdb0 x₁ inst_scmdb1)))
      x₂ x₃)
  (x₅ :
    @CategoryTheory.Functor.{0, v, 0, u} (Opposite.{1} SimplexCategory)
      (@CategoryTheory.Category.opposite.{0, 0} SimplexCategory SimplexCategory.smallCategory) x₀
      inst_scmdb0)
  (x₆ : Opposite.{1} SimplexCategory) :
  @Eq.{v_1 + 1}
    (@Quiver.Hom.{v_1, u_1} x₁
      (@CategoryTheory.CategoryStruct.toQuiver.{v_1, u_1} x₁
        (@CategoryTheory.Category.toCategoryStruct.{v_1, u_1} x₁ inst_scmdb1))
      (@CategoryTheory.Functor.obj.{v, v_1, u, u_1} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂
        (@CategoryTheory.Functor.obj.{0, v, 0, u} (Opposite.{1} SimplexCategory)
          (@CategoryTheory.Category.opposite.{0, 0} SimplexCategory SimplexCategory.smallCategory)
          x₀ inst_scmdb0 x₅ x₆))
      (@CategoryTheory.Functor.obj.{v, v_1, u, u_1} x₀ inst_scmdb0 x₁ inst_scmdb1 x₃
        (@CategoryTheory.Functor.obj.{0, v, 0, u} (Opposite.{1} SimplexCategory)
          (@CategoryTheory.Category.opposite.{0, 0} SimplexCategory SimplexCategory.smallCategory)
          x₀ inst_scmdb0 x₅ x₆)))
    (@CategoryTheory.NatTrans.app.{0, v_1, 0, u_1} (Opposite.{1} SimplexCategory)
      (@CategoryTheory.Category.opposite.{0, 0} SimplexCategory SimplexCategory.smallCategory) x₁
      inst_scmdb1
      (@CategoryTheory.Functor.obj.{v, v_1, max u v, max u_1 v_1}
        (@CategoryTheory.Functor.{0, v, 0, u} (Opposite.{1} SimplexCategory)
          (@CategoryTheory.Category.opposite.{0, 0} SimplexCategory SimplexCategory.smallCategory)
          x₀ inst_scmdb0)
        (@CategoryTheory.Functor.category.{0, v, 0, u} (Opposite.{1} SimplexCategory)
          (@CategoryTheory.Category.opposite.{0, 0} SimplexCategory SimplexCategory.smallCategory)
          x₀
…[truncated]
```

## c=91804 CategoryTheory.Limits.LimitPresentation.map_π  [theorem; Mathlib.CategoryTheory.Limits.Presentation]  L6 alpha n=5776 spans=385/62
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u}
  [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀] {x₁ : Type w}
  [inst_scmdb1 : CategoryTheory.Category.{t, w} x₁] {x₂ : x₀}
  (x₃ : @CategoryTheory.Limits.LimitPresentation.{t, w, v, u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂)
  {x₄ : Type u_1} [inst_scmdb2 : CategoryTheory.Category.{v_1, u_1} x₄]
  (x₅ : @CategoryTheory.Functor.{v, v_1, u, u_1} x₀ inst_scmdb0 x₄ inst_scmdb2)
  [inst_scmdb3 :
    @CategoryTheory.Limits.PreservesLimitsOfShape.{t, w, v, v_1, u, u_1} x₀ inst_scmdb0 x₄
      inst_scmdb2 x₁ inst_scmdb1 x₅] :
  @Eq.{(max v_1 w) + 1}
    (@Quiver.Hom.{max v_1 w, max (max (max t u_1) v_1) w}
      (@CategoryTheory.Functor.{t, v_1, w, u_1} x₁ inst_scmdb1 x₄ inst_scmdb2)
      (@CategoryTheory.CategoryStruct.toQuiver.{max v_1 w, max (max (max t u_1) v_1) w}
        (@CategoryTheory.Functor.{t, v_1, w, u_1} x₁ inst_scmdb1 x₄ inst_scmdb2)
        (@CategoryTheory.Category.toCategoryStruct.{max v_1 w, max (max (max t u_1) v_1) w}
          (@CategoryTheory.Functor.{t, v_1, w, u_1} x₁ inst_scmdb1 x₄ inst_scmdb2)
          (@CategoryTheory.Functor.category.{t, v_1, w, u_1} x₁ inst_scmdb1 x₄ inst_scmdb2)))
      (@CategoryTheory.Functor.obj.{v_1, max w v_1, u_1, max (max (max t w) u_1) v_1} x₄ inst_scmdb2
        (@CategoryTheory.Functor.{t, v_1, w, u_1} x₁ inst_scmdb1 x₄ inst_scmdb2)
        (@CategoryTheory.Functor.category.{t, v_1, w, u_1} x₁ inst_scmdb1 x₄ inst_scmdb2)
        (@CategoryTheory.Functor.const.{t, v_1, w, u_1} x₁ inst_scmdb1 x₄ inst_scmdb2)
        (@CategoryTheory.Functor.obj.{v, v_1, u, u_1} x₀ inst_scmdb0 x₄ inst_scmdb2 x₅ x₂))
      (@CategoryTheory.Functor.comp.{t, v, v_1, w, u, u_1} x₁ inst_scmdb1 x₀ inst_scmdb0 x₄
        inst_scmdb2
        (@CategoryTheory.Limits.LimitPresentation.diag.{t, w, v, u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂
          x₃)
        x₅))
    (@CategoryTheory.Limits.LimitPresentation.π.{t, w, v_1, u_1} x₄ inst_scmdb2 x₁ inst_scmdb1
      (@CategoryTheory.Functor.obj.{v, v_1, u, u_1} x₀ inst_scmdb0 x₄ inst_scmdb2 x₅ x₂)
      (@CategoryTheory.Limits.LimitPresentation.map.{t, w, v, u, v_1, u_1} x₀ inst_scmdb0 x₁
        inst_scmdb1 x₂ x₃ x₄ inst_scmdb2 x₅ inst_scmdb3))
    (@CategoryTheory.CategoryStruct.comp.{max v_1 w, max (max (max t u_1) v_1) w}
      (@CategoryTheory.Functor.{t, v_1, w, u_1} x₁ inst_scmdb1 x₄ inst_scmdb2)
      (@CategoryTheory.Category.toCategoryStruct.{max v_1 w, max (max (max t u_1) v_1) w}
        (@CategoryTheory.Functor.{t, v_1, w, u_1} x₁ inst_scmdb1 x₄ inst_scmdb2)
      
…[truncated]
```

## c=126806 CategoryTheory.TransfiniteCompositionOfShape.ofComposableArrows_isoBot  [theorem; Mathlib.CategoryTheory.Limits.Shapes.Preorder.TransfiniteCompositionOfShape]  L6 alpha n=17952 spans=1595/882
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u}
  [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀] {x₁ : Nat}
  (x₂ : @CategoryTheory.ComposableArrows.{v, u} x₀ inst_scmdb0 x₁) :
  @Eq.{v + 1}
    (@CategoryTheory.Iso.{v, u} x₀ inst_scmdb0
      (@CategoryTheory.Functor.obj.{0, v, 0, u}
        (Fin
          (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₁
            (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
        (@Preorder.smallCategory.{0}
          (Fin
            (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₁
              (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
          (@PartialOrder.toPreorder.{0}
            (Fin
              (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₁
                (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
            (@SemilatticeInf.toPartialOrder.{0}
              (Fin
                (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₁
                  (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
              (@Lattice.toSemilatticeInf.{0}
                (Fin
                  (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₁
                    (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
                (@DistribLattice.toLattice.{0}
                  (Fin
                    (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₁
                      (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
                  (@instDistribLatticeOfLinearOrder.{0}
                    (Fin
                      (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₁
                        (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
                    (@Fin.instLinearOrder
                      (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₁
                        (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))))))))
        x₀ inst_scmdb0 x₂
        (@Bot.bot.{0}
          (Fin
            (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₁
              (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
          (@OrderBot.toBot.{0}
            (Fin
              (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₁
                (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
            (@Preord
…[truncated]
```

## c=340997 Mathlib.Tactic.Ring.Common.RingCompute.isOne  [projection; Mathlib.Tactic.Ring.Common]  L6 alpha n=2171 spans=172/73
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Lean.Level}
  {x₁ : Qq.Quoted (Lean.Expr.sort (Lean.Level.succ x₀))} {x₂ : Qq.Quoted x₁ → Type}
  {x₃ :
    Qq.Quoted
      (Lean.Expr.app
        (Lean.Expr.const `CommSemiring (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
        x₁)}
  (x₄ : @Mathlib.Tactic.Ring.Common.RingCompute x₀ x₁ x₂ x₃) {x₅ : Qq.Quoted x₁} :
  x₂ x₅ →
    Option.{0}
      (Qq.Quoted
        (Lean.Expr.app
          (Lean.Expr.app
            (Lean.Expr.app
              (Lean.Expr.app
                (Lean.Expr.const `Mathlib.Meta.NormNum.IsNat
                  (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                x₁)
              (Lean.Expr.app
                (Lean.Expr.app
                  (Lean.Expr.const `AddCommMonoidWithOne.toAddMonoidWithOne
                    (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                  x₁)
                (Lean.Expr.app
                  (Lean.Expr.app
                    (Lean.Expr.const `NonAssocSemiring.toAddCommMonoidWithOne
                      (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                    x₁)
                  (Lean.Expr.app
                    (Lean.Expr.app
                      (Lean.Expr.const `Semiring.toNonAssocSemiring
                        (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                      x₁)
                    (Lean.Expr.app
                      (Lean.Expr.app
                        (Lean.Expr.const `CommSemiring.toSemiring
                          (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                        x₁)
                      x₃)))))
            x₅)
          (Lean.Expr.app
            (Lean.Expr.app
              (Lean.Expr.app
                (Lean.Expr.const `OfNat.ofNat
                  (@List.cons.{0} Lean.Level Lean.Level.zero (@List.nil.{0} Lean.Level)))
                (Lean.Expr.const `Nat (@List.nil.{0} Lean.Level)))
              (Lean.Expr.lit (Lean.Literal.natVal (nat_lit 1))))
            (Lean.Expr.app (Lean.Expr.const `instOfNatNat (@List.nil.{0} Lean.Level))
              (Lean.Expr.lit (Lean.Literal.natVal (nat_lit 1)))))))
```

## c=81335 CategoryTheory.GrothendieckTopology.pseudofunctorOver_mapId_inv_toNatTrans_app_hom_app  [theorem; Mathlib.CategoryTheory.Sites.PseudofunctorSheafOver]  L6 alpha n=167077 spans=9528/2974
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u} [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀]
  (x₁ : @CategoryTheory.GrothendieckTopology.{v, u} x₀ inst_scmdb0) (x₂ : Type u')
  [inst_scmdb1 : CategoryTheory.Category.{v', u'} x₂]
  (x₃ : CategoryTheory.LocallyDiscrete.{u} (Opposite.{u + 1} x₀))
  (x₄ :
    @CategoryTheory.Sheaf.{v, v', max u v, u'}
      (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0
        (@Opposite.unop.{u + 1} x₀
          (@CategoryTheory.LocallyDiscrete.as.{u} (Opposite.{u + 1} x₀) x₃)))
      (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0
        (@Opposite.unop.{u + 1} x₀
          (@CategoryTheory.LocallyDiscrete.as.{u} (Opposite.{u + 1} x₀) x₃)))
      (@CategoryTheory.GrothendieckTopology.over.{v, u} x₀ inst_scmdb0 x₁
        (@Opposite.unop.{u + 1} x₀
          (@CategoryTheory.LocallyDiscrete.as.{u} (Opposite.{u + 1} x₀) x₃)))
      x₂ inst_scmdb1)
  (x₅ :
    Opposite.{(max u v) + 1}
      (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0
        (@Opposite.unop.{u + 1} x₀
          (@CategoryTheory.LocallyDiscrete.as.{u} (Opposite.{u + 1} x₀) x₃)))) :
  @Eq.{v' + 1}
    (@Quiver.Hom.{v', u'} x₂
      (@CategoryTheory.CategoryStruct.toQuiver.{v', u'} x₂
        (@CategoryTheory.Category.toCategoryStruct.{v', u'} x₂ inst_scmdb1))
      (@CategoryTheory.Functor.obj.{v, v', max u v, u'}
        (Opposite.{(max u v) + 1}
          (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0
            (@Opposite.unop.{u + 1} x₀
              (@CategoryTheory.LocallyDiscrete.as.{u} (Opposite.{u + 1} x₀) x₃))))
        (@CategoryTheory.Category.opposite.{v, max u v}
          (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0
            (@Opposite.unop.{u + 1} x₀
              (@CategoryTheory.LocallyDiscrete.as.{u} (Opposite.{u + 1} x₀) x₃)))
          (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0
            (@Opposite.unop.{u + 1} x₀
              (@CategoryTheory.LocallyDiscrete.as.{u} (Opposite.{u + 1} x₀) x₃))))
        x₂ inst_scmdb1
        (@CategoryTheory.ObjectProperty.FullSubcategory.obj.{max v' u v,
              max (max (max v' u') u v) v}
          (@CategoryTheory.Functor.{v, v', max u v, u'}
            (Opposite.{(max u v) + 1}
              (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0
                (@Opposite.unop.{u + 1} x₀
                  (@CategoryTheory.LocallyDiscrete.as.{u} (Opposite.{u + 1} x₀) x₃))))
            (@CategoryTheory.Category.opposite.{v, max u v}
              (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0
                (@Opposi
…[truncated]
```

## c=114062 CategoryTheory.Presheaf.coherentExtensiveEquivalence_inverse_map_hom  [theorem; Mathlib.CategoryTheory.Sites.Coherent.SheafComparison]  L6 alpha n=22179 spans=1146/278
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u_1} [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀] {x₁ : Type u₃}
  [inst_scmdb1 : CategoryTheory.Category.{v₃, u₃} x₁]
  [inst_scmdb2 : @CategoryTheory.Preregular.{v_1, u_1} x₀ inst_scmdb0]
  [inst_scmdb3 : @CategoryTheory.FinitaryExtensive.{v_1, u_1} x₀ inst_scmdb0]
  [inst_scmdb4 : ∀ (x₂ : x₀), @CategoryTheory.Projective.{v_1, u_1} x₀ inst_scmdb0 x₂]
  {x₃ x₄ :
    @CategoryTheory.Sheaf.{v_1, v₃, u_1, u₃} x₀ inst_scmdb0
      (@CategoryTheory.extensiveTopology.{v_1, u_1} x₀ inst_scmdb0
        (@CategoryTheory.FinitaryExtensive.toFinitaryPreExtensive.{v_1, u_1} x₀ inst_scmdb0
          inst_scmdb3))
      x₁ inst_scmdb1}
  (x₅ :
    @Quiver.Hom.{max u_1 v₃, max (max (max u_1 u₃) v_1) v₃}
      (@CategoryTheory.Sheaf.{v_1, v₃, u_1, u₃} x₀ inst_scmdb0
        (@CategoryTheory.extensiveTopology.{v_1, u_1} x₀ inst_scmdb0
          (@CategoryTheory.FinitaryExtensive.toFinitaryPreExtensive.{v_1, u_1} x₀ inst_scmdb0
            inst_scmdb3))
        x₁ inst_scmdb1)
      (@CategoryTheory.CategoryStruct.toQuiver.{max u_1 v₃, max (max (max u_1 u₃) v_1) v₃}
        (@CategoryTheory.Sheaf.{v_1, v₃, u_1, u₃} x₀ inst_scmdb0
          (@CategoryTheory.extensiveTopology.{v_1, u_1} x₀ inst_scmdb0
            (@CategoryTheory.FinitaryExtensive.toFinitaryPreExtensive.{v_1, u_1} x₀ inst_scmdb0
              inst_scmdb3))
          x₁ inst_scmdb1)
        (@CategoryTheory.Category.toCategoryStruct.{max u_1 v₃, max (max (max u_1 u₃) v_1) v₃}
          (@CategoryTheory.Sheaf.{v_1, v₃, u_1, u₃} x₀ inst_scmdb0
            (@CategoryTheory.extensiveTopology.{v_1, u_1} x₀ inst_scmdb0
              (@CategoryTheory.FinitaryExtensive.toFinitaryPreExtensive.{v_1, u_1} x₀ inst_scmdb0
                inst_scmdb3))
            x₁ inst_scmdb1)
          (@CategoryTheory.ObjectProperty.FullSubcategory.category.{max u_1 v₃,
                max (max (max u_1 u₃) v_1) v₃}
            (@CategoryTheory.Functor.{v_1, v₃, u_1, u₃} (Opposite.{u_1 + 1} x₀)
              (@CategoryTheory.Category.opposite.{v_1, u_1} x₀ inst_scmdb0) x₁ inst_scmdb1)
            (@CategoryTheory.Functor.category.{v_1, v₃, u_1, u₃} (Opposite.{u_1 + 1} x₀)
              (@CategoryTheory.Category.opposite.{v_1, u_1} x₀ inst_scmdb0) x₁ inst_scmdb1)
            (@CategoryTheory.Presheaf.IsSheaf.{v_1, v₃, u_1, u₃} x₀ inst_scmdb0 x₁ inst_scmdb1
              (@CategoryTheory.extensiveTopology.{v_1, u_1} x₀ inst_scmdb0
                (@CategoryTheory.FinitaryExtensive.toFinitaryPreExtensive.{v_1, u_1} x₀
…[truncated]
```

## c=706738 autEquivZmod.congr_simp  [theorem; Mathlib.FieldTheory.KummerExtension]  L6 alpha n=27105 spans=1838/557
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u} [inst_scmdb0 : Field.{u} x₀] {x₁ : Nat} {x₂ x₃ : x₀}
  (h₀ : @Eq.{u + 1} x₀ x₂ x₃)
  (h₁ :
    @Irreducible.{u}
      (@Polynomial.{u} x₀
        (@DivisionSemiring.toSemiring.{u} x₀
          (@Semifield.toDivisionSemiring.{u} x₀ (@Field.toSemifield.{u} x₀ inst_scmdb0))))
      (@Semiring.toMonoid.{u}
        (@Polynomial.{u} x₀
          (@DivisionSemiring.toSemiring.{u} x₀
            (@Semifield.toDivisionSemiring.{u} x₀ (@Field.toSemifield.{u} x₀ inst_scmdb0))))
        (@Polynomial.semiring.{u} x₀
          (@DivisionSemiring.toSemiring.{u} x₀
            (@Semifield.toDivisionSemiring.{u} x₀ (@Field.toSemifield.{u} x₀ inst_scmdb0)))))
      (@HSub.hSub.{u, u, u}
        (@Polynomial.{u} x₀
          (@DivisionSemiring.toSemiring.{u} x₀
            (@Semifield.toDivisionSemiring.{u} x₀ (@Field.toSemifield.{u} x₀ inst_scmdb0))))
        (@Polynomial.{u} x₀
          (@DivisionSemiring.toSemiring.{u} x₀
            (@Semifield.toDivisionSemiring.{u} x₀ (@Field.toSemifield.{u} x₀ inst_scmdb0))))
        (@Polynomial.{u} x₀
          (@DivisionSemiring.toSemiring.{u} x₀
            (@Semifield.toDivisionSemiring.{u} x₀ (@Field.toSemifield.{u} x₀ inst_scmdb0))))
        (@instHSub.{u}
          (@Polynomial.{u} x₀
            (@DivisionSemiring.toSemiring.{u} x₀
              (@Semifield.toDivisionSemiring.{u} x₀ (@Field.toSemifield.{u} x₀ inst_scmdb0))))
          (@Polynomial.instSub.{u} x₀
            (@DivisionRing.toRing.{u} x₀ (@Field.toDivisionRing.{u} x₀ inst_scmdb0))))
        (@HPow.hPow.{u, 0, u}
          (@Polynomial.{u} x₀
            (@DivisionSemiring.toSemiring.{u} x₀
              (@Semifield.toDivisionSemiring.{u} x₀ (@Field.toSemifield.{u} x₀ inst_scmdb0))))
          Nat
          (@Polynomial.{u} x₀
            (@DivisionSemiring.toSemiring.{u} x₀
              (@Semifield.toDivisionSemiring.{u} x₀ (@Field.toSemifield.{u} x₀ inst_scmdb0))))
          (@instHPow.{u, 0}
            (@Polynomial.{u} x₀
              (@DivisionSemiring.toSemiring.{u} x₀
                (@Semifield.toDivisionSemiring.{u} x₀ (@Field.toSemifield.{u} x₀ inst_scmdb0))))
            Nat
            (@NPow.toPow.{u}
              (@Polynomial.{u} x₀
                (@DivisionSemiring.toSemiring.{u} x₀
                  (@Semifield.toDivisionSemiring.{u} x₀ (@Field.toSemifield.{u} x₀ inst_scmdb0))))
              (@Monoid.toNPow.{u}
                (@Polynomial.{u} x₀
                  (@DivisionSemiring.toSemiring.{u} x₀
                    (@Semi
…[truncated]
```

## c=110899 CategoryTheory.Over.conePostIso_inv_app_hom  [theorem; Mathlib.CategoryTheory.Limits.Constructions.Over.Connected]  L6 alpha n=53066 spans=3627/651
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u'}
  [inst_scmdb0 : CategoryTheory.Category.{v', u'} x₀] {x₁ : Type u}
  [inst_scmdb1 : CategoryTheory.Category.{v, u} x₁]
  (x₂ : @CategoryTheory.Functor.{v', v, u', u} x₀ inst_scmdb0 x₁ inst_scmdb1) (x₃ : x₀)
  (x₄ : @CategoryTheory.Limits.Cone.{v', v, u', u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂) :
  @Eq.{v + 1}
    (@Quiver.Hom.{v, u} x₁
      (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₁
        (@CategoryTheory.Category.toCategoryStruct.{v, u} x₁ inst_scmdb1))
      (@CategoryTheory.Limits.Cone.pt.{v', v, max u' v', u}
        (@CategoryTheory.Over.{v', u'} x₀ inst_scmdb0 x₃)
        (@CategoryTheory.instCategoryOver.{v', u'} x₀ inst_scmdb0 x₃) x₁ inst_scmdb1
        (@CategoryTheory.Functor.comp.{v', v, v, max u' v', max u v, u}
          (@CategoryTheory.Over.{v', u'} x₀ inst_scmdb0 x₃)
          (@CategoryTheory.instCategoryOver.{v', u'} x₀ inst_scmdb0 x₃)
          (@CategoryTheory.Over.{v, u} x₁ inst_scmdb1
            (@CategoryTheory.Functor.obj.{v', v, u', u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₃))
          (@CategoryTheory.instCategoryOver.{v, u} x₁ inst_scmdb1
            (@CategoryTheory.Functor.obj.{v', v, u', u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₃))
          x₁ inst_scmdb1
          (@CategoryTheory.Over.post.{v', v, u', u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₃ x₂)
          (@CategoryTheory.Over.forget.{v, u} x₁ inst_scmdb1
            (@CategoryTheory.Functor.obj.{v', v, u', u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₃)))
        (@CategoryTheory.Functor.obj.{v, v, max (max u u') v, max (max (max u u') v) v'}
          (@CategoryTheory.Limits.Cone.{v', v, u', u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂)
          (@CategoryTheory.Limits.Cone.category.{v', v, u', u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂)
          (@CategoryTheory.Limits.Cone.{v', v, max u' v', u}
            (@CategoryTheory.Over.{v', u'} x₀ inst_scmdb0 x₃)
            (@CategoryTheory.instCategoryOver.{v', u'} x₀ inst_scmdb0 x₃) x₁ inst_scmdb1
            (@CategoryTheory.Functor.comp.{v', v, v, max u' v', max u v, u}
              (@CategoryTheory.Over.{v', u'} x₀ inst_scmdb0 x₃)
              (@CategoryTheory.instCategoryOver.{v', u'} x₀ inst_scmdb0 x₃)
              (@CategoryTheory.Over.{v, u} x₁ inst_scmdb1
                (@CategoryTheory.Functor.obj.{v', v, u', u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₃))
              (@CategoryTheory.instCategoryOver.{v, u} x₁ inst_scmdb1
                (@CategoryTheory.Functor.obj.{v', v, u', u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₃))
      
…[truncated]
```

## c=61826 CategoryTheory.Bicategory.Comonad.counit_def  [theorem; Mathlib.CategoryTheory.Bicategory.Monad.Basic]  L6 alpha n=3726 spans=221/57
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u}
  [inst_scmdb0 : CategoryTheory.Bicategory.{w, v, u} x₀] {x₁ : x₀} :
  @Eq.{w + 1}
    (@Quiver.Hom.{w, v}
      (@Quiver.Hom.{v, u} x₀
        (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₀
          (@CategoryTheory.Bicategory.toCategoryStruct.{w, v, u} x₀ inst_scmdb0))
        x₁ x₁)
      (@CategoryTheory.CategoryStruct.toQuiver.{w, v}
        (@Quiver.Hom.{v, u} x₀
          (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₀
            (@CategoryTheory.Bicategory.toCategoryStruct.{w, v, u} x₀ inst_scmdb0))
          x₁ x₁)
        (@CategoryTheory.Category.toCategoryStruct.{w, v}
          (@Quiver.Hom.{v, u} x₀
            (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₀
              (@CategoryTheory.Bicategory.toCategoryStruct.{w, v, u} x₀ inst_scmdb0))
            x₁ x₁)
          (@CategoryTheory.instCategoryEndMonoidal.{w, v, u} x₀ inst_scmdb0 x₁)))
      (@CategoryTheory.MonoidalCategoryStruct.tensorUnit.{w, v}
        (@Quiver.Hom.{v, u} x₀
          (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₀
            (@CategoryTheory.Bicategory.toCategoryStruct.{w, v, u} x₀ inst_scmdb0))
          x₁ x₁)
        (@CategoryTheory.instCategoryEndMonoidal.{w, v, u} x₀ inst_scmdb0 x₁)
        (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{w, v}
          (@Quiver.Hom.{v, u} x₀
            (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₀
              (@CategoryTheory.Bicategory.toCategoryStruct.{w, v, u} x₀ inst_scmdb0))
            x₁ x₁)
          (@CategoryTheory.instCategoryEndMonoidal.{w, v, u} x₀ inst_scmdb0 x₁)
          (@CategoryTheory.instMonoidalCategoryHom.{w, v, u} x₀ inst_scmdb0 x₁)))
      (@CategoryTheory.MonoidalCategoryStruct.tensorUnit.{w, v}
        (@Quiver.Hom.{v, u} x₀
          (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₀
            (@CategoryTheory.Bicategory.toCategoryStruct.{w, v, u} x₀ inst_scmdb0))
          x₁ x₁)
        (@CategoryTheory.instCategoryEndMonoidal.{w, v, u} x₀ inst_scmdb0 x₁)
        (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{w, v}
          (@Quiver.Hom.{v, u} x₀
            (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₀
              (@CategoryTheory.Bicategory.toCategoryStruct.{w, v, u} x₀ inst_scmdb0))
            x₁ x₁)
          (@CategoryTheory.instCategoryEndMonoidal.{w, v, u} x₀ inst_scmdb0 x₁)
          (@CategoryTheory.instMonoidalCategoryHom.{w, v, u} x₀ inst_scmdb0 x₁))))
    (@CategoryTheory.ComonObj.counit.{w, v}
      (@Quiver.Ho
…[truncated]
```

## c=338456 Mathlib.Tactic.FieldSimp.DenomCondition.positive  [ctor; Mathlib.Tactic.FieldSimp]  L6 alpha n=7604 spans=542/245
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Lean.Level}
  {x₁ : Qq.Quoted (Lean.Expr.sort (Lean.Level.succ x₀))}
  {x₂ :
    Qq.Quoted
      (Lean.Expr.app
        (Lean.Expr.const `GroupWithZero (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
        x₁)}
  (x₃ :
    Qq.Quoted
      (Lean.Expr.app
        (Lean.Expr.const `PartialOrder (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
        x₁))
  (x₄ :
    Qq.Quoted
      (Lean.Expr.app
        (Lean.Expr.app
          (Lean.Expr.app
            (Lean.Expr.app
              (Lean.Expr.const `PosMulStrictMono
                (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
              x₁)
            (Lean.Expr.app
              (Lean.Expr.app
                (Lean.Expr.const `MulZeroClass.toMul
                  (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                x₁)
              (Lean.Expr.app
                (Lean.Expr.app
                  (Lean.Expr.const `MulZeroOneClass.toMulZeroClass
                    (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                  x₁)
                (Lean.Expr.app
                  (Lean.Expr.app
                    (Lean.Expr.const `MonoidWithZero.toMulZeroOneClass
                      (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                    x₁)
                  (Lean.Expr.app
                    (Lean.Expr.app
                      (Lean.Expr.const `GroupWithZero.toMonoidWithZero
                        (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                      x₁)
                    x₂)))))
          (Lean.Expr.app
            (Lean.Expr.app
              (Lean.Expr.const `MulZeroClass.toZero
                (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
              x₁)
            (Lean.Expr.app
              (Lean.Expr.app
                (Lean.Expr.const `MulZeroOneClass.toMulZeroClass
                  (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                x₁)
              (Lean.Expr.app
                (Lean.Expr.app
                  (Lean.Expr.const `MonoidWithZero.toMulZeroOneClass
                    (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                  x₁)
                (Lean.Expr.app
                  (Lean.Expr.app
                    (Lean.Expr.const `GroupWithZero.toMonoidWithZero
                      (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                    x₁)
                  x₂)))
…[truncated]
```

## c=87767 CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.precomposeObjId_hom_app_snd_app  [theorem; Mathlib.CategoryTheory.Limits.Shapes.Pullback.Categorical.Basic]  L6 alpha n=23804 spans=1176/132
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u₁} {x₁ : Type u₂} {x₂ : Type u₃} [inst_scmdb0 : CategoryTheory.Category.{v₁, u₁} x₀]
  [inst_scmdb1 : CategoryTheory.Category.{v₂, u₂} x₁]
  [inst_scmdb2 : CategoryTheory.Category.{v₃, u₃} x₂]
  (x₃ : @CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ inst_scmdb0 x₁ inst_scmdb1)
  (x₄ : @CategoryTheory.Functor.{v₃, v₂, u₃, u₂} x₂ inst_scmdb2 x₁ inst_scmdb1) (x₅ : Type u₄)
  [inst_scmdb3 : CategoryTheory.Category.{v₄, u₄} x₅]
  (x₆ :
    @CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.{v₁, v₂, v₃, v₄, u₁, u₂, u₃, u₄} x₀ x₁
      x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3)
  (x₇ : x₅) :
  @Eq.{v₃ + 1}
    (@Quiver.Hom.{v₃, u₃} x₂
      (@CategoryTheory.CategoryStruct.toQuiver.{v₃, u₃} x₂
        (@CategoryTheory.Category.toCategoryStruct.{v₃, u₃} x₂ inst_scmdb2))
      (@CategoryTheory.Functor.obj.{v₄, v₃, u₄, u₃} x₅ inst_scmdb3 x₂ inst_scmdb2
        (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.snd.{v₁, v₂, v₃, v₄, u₁, u₂, u₃,
              u₄}
          x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3 x₆)
        x₇)
      (@CategoryTheory.Functor.obj.{v₄, v₃, u₄, u₃} x₅ inst_scmdb3 x₂ inst_scmdb2
        (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.snd.{v₁, v₂, v₃, v₄, u₁, u₂, u₃,
              u₄}
          x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3 x₆)
        x₇))
    (@CategoryTheory.NatTrans.app.{v₄, v₃, u₄, u₃} x₅ inst_scmdb3 x₂ inst_scmdb2
      (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.snd.{v₁, v₂, v₃, v₄, u₁, u₂, u₃, u₄}
        x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3
        (@CategoryTheory.Functor.obj.{max (max u₄ v₁) v₃, max (max u₄ v₁) v₃,
              max (max (max (max (max (max u₁ u₃) u₄) v₁) v₂) v₃) v₄,
              max (max (max (max (max (max u₁ u₃) u₄) v₁) v₂) v₃) v₄}
          (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.{v₁, v₂, v₃, v₄, u₁, u₂, u₃, u₄}
            x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3)
          (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.instCategory.{v₁, v₂, v₃, v₄,
                u₁, u₂, u₃, u₄}
            x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3)
          (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.{v₁, v₂, v₃, v₄, u₁, u₂, u₃, u₄}
            x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3)
          (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.ins
…[truncated]
```

## c=564802 WeierstrassCurve.j.congr_simp  [theorem; Mathlib.AlgebraicGeometry.EllipticCurve.IsomOfJ]  L6 alpha n=528 spans=58/12
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u} [inst_scmdb0 : CommRing.{u} x₀]
  (x₁ x₂ : WeierstrassCurve.{u} x₀) (h₀ : @Eq.{u + 1} (WeierstrassCurve.{u} x₀) x₁ x₂)
  [inst_scmdb1 : @WeierstrassCurve.IsElliptic.{u} x₀ inst_scmdb0 x₁] :
  @Eq.{u + 1} x₀ (@WeierstrassCurve.j.{u} x₀ inst_scmdb0 x₁ inst_scmdb1)
    (@WeierstrassCurve.j.{u} x₀ inst_scmdb0 x₂
      (@Eq.ndrec.{0, u + 1} (WeierstrassCurve.{u} x₀) x₁
        (fun (x_scmdb0 : WeierstrassCurve.{u} x₀) ↦
          @WeierstrassCurve.IsElliptic.{u} x₀ inst_scmdb0 x_scmdb0)
        inst_scmdb1 x₂ h₀))
```

## c=81184 CategoryTheory.GrothendieckTopology.liftToDiagramLimitObjAux_fac_assoc  [theorem; Mathlib.CategoryTheory.Sites.LeftExact]  L6 alpha n=81725 spans=4288/990
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u}
  [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀]
  {x₁ : @CategoryTheory.GrothendieckTopology.{v, u} x₀ inst_scmdb0} {x₂ : Type w}
  [inst_scmdb1 : CategoryTheory.Category.{t, w} x₂]
  [inst_scmdb2 :
    ∀
      (x₃ :
        @CategoryTheory.Functor.{v, t, u, w} (Opposite.{u + 1} x₀)
          (@CategoryTheory.Category.opposite.{v, u} x₀ inst_scmdb0) x₂ inst_scmdb1)
      (x₄ : x₀) (x₅ : @CategoryTheory.GrothendieckTopology.Cover.{v, u} x₀ inst_scmdb0 x₁ x₄),
      @CategoryTheory.Limits.HasMultiequalizer.{max u v, max u v, t, w} x₂ inst_scmdb1
        (@CategoryTheory.GrothendieckTopology.Cover.shape.{v, u} x₀ inst_scmdb0 x₄ x₁ x₅)
        (@CategoryTheory.GrothendieckTopology.Cover.index.{t, w, v, u} x₀ inst_scmdb0 x₄ x₁ x₂
          inst_scmdb1 x₅ x₃)]
  {x₆ : x₀} {x₇ : Type s} [inst_scmdb3 : CategoryTheory.SmallCategory.{s} x₇]
  [inst_scmdb4 : @CategoryTheory.Limits.HasLimitsOfShape.{s, s, t, w} x₇ inst_scmdb3 x₂ inst_scmdb1]
  {x₈ :
    Opposite.{max (u + 1) (v + 1)}
      (@CategoryTheory.GrothendieckTopology.Cover.{v, u} x₀ inst_scmdb0 x₁ x₆)}
  (x₉ :
    @CategoryTheory.Functor.{s, max t u, s, max (max (max w u) t) v} x₇ inst_scmdb3
      (@CategoryTheory.Functor.{v, t, u, w} (Opposite.{u + 1} x₀)
        (@CategoryTheory.Category.opposite.{v, u} x₀ inst_scmdb0) x₂ inst_scmdb1)
      (@CategoryTheory.Functor.category.{v, t, u, w} (Opposite.{u + 1} x₀)
        (@CategoryTheory.Category.opposite.{v, u} x₀ inst_scmdb0) x₂ inst_scmdb1))
  (x₁₀ :
    @CategoryTheory.Limits.Cone.{s, t, s, w} x₇ inst_scmdb3 x₂ inst_scmdb1
      (@CategoryTheory.Functor.comp.{s, max t u, t, s, max (max (max t u) v) w, w} x₇ inst_scmdb3
        (@CategoryTheory.Functor.{v, t, u, w} (Opposite.{u + 1} x₀)
          (@CategoryTheory.Category.opposite.{v, u} x₀ inst_scmdb0) x₂ inst_scmdb1)
        (@CategoryTheory.Functor.category.{v, t, u, w} (Opposite.{u + 1} x₀)
          (@CategoryTheory.Category.opposite.{v, u} x₀ inst_scmdb0) x₂ inst_scmdb1)
        x₂ inst_scmdb1 x₉
        (@CategoryTheory.Functor.comp.{max t u, max (max t u) v, t, max (max (max t u) v) w,
              max (max (max t u) v) w, w}
          (@CategoryTheory.Functor.{v, t, u, w} (Opposite.{u + 1} x₀)
            (@CategoryTheory.Category.opposite.{v, u} x₀ inst_scmdb0) x₂ inst_scmdb1)
          (@CategoryTheory.Functor.category.{v, t, u, w} (Opposite.{u + 1} x₀)
            (@CategoryTheory.Category.opposite.{v, u} x₀ inst_scmdb0) x₂ inst_scmdb1)
          (@CategoryTheory.Functor.{max 
…[truncated]
```

## c=75549 CategoryTheory.Functor.coreComp_hom_app_iso_inv  [theorem; Mathlib.CategoryTheory.Core]  L6 alpha n=8316 spans=542/137
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u₁}
  [inst_scmdb0 : CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type u₂}
  [inst_scmdb1 : CategoryTheory.Category.{v₂, u₂} x₁] {x₂ : Type u₃}
  [inst_scmdb2 : CategoryTheory.Category.{v₃, u₃} x₂]
  (x₃ : @CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ inst_scmdb0 x₁ inst_scmdb1)
  (x₄ : @CategoryTheory.Functor.{v₂, v₃, u₂, u₃} x₁ inst_scmdb1 x₂ inst_scmdb2)
  (x₅ : CategoryTheory.Core.{u₁} x₀) :
  @Eq.{v₃ + 1}
    (@Quiver.Hom.{v₃, u₃} x₂
      (@CategoryTheory.CategoryStruct.toQuiver.{v₃, u₃} x₂
        (@CategoryTheory.Category.toCategoryStruct.{v₃, u₃} x₂ inst_scmdb2))
      (@CategoryTheory.Core.of.{u₃} x₂
        (@CategoryTheory.Functor.obj.{v₁, v₃, u₁, u₃} (CategoryTheory.Core.{u₁} x₀)
          (@CategoryTheory.Groupoid.toCategory.{v₁, u₁} (CategoryTheory.Core.{u₁} x₀)
            (@CategoryTheory.coreCategory.{v₁, u₁} x₀ inst_scmdb0))
          (CategoryTheory.Core.{u₃} x₂)
          (@CategoryTheory.Groupoid.toCategory.{v₃, u₃} (CategoryTheory.Core.{u₃} x₂)
            (@CategoryTheory.coreCategory.{v₃, u₃} x₂ inst_scmdb2))
          (@CategoryTheory.Functor.core.{v₁, v₃, u₁, u₃} x₀ inst_scmdb0 x₂ inst_scmdb2
            (@CategoryTheory.Functor.comp.{v₁, v₂, v₃, u₁, u₂, u₃} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂
              inst_scmdb2 x₃ x₄))
          x₅))
      (@CategoryTheory.Core.of.{u₃} x₂
        (@CategoryTheory.Functor.obj.{v₁, v₃, u₁, u₃} (CategoryTheory.Core.{u₁} x₀)
          (@CategoryTheory.Groupoid.toCategory.{v₁, u₁} (CategoryTheory.Core.{u₁} x₀)
            (@CategoryTheory.coreCategory.{v₁, u₁} x₀ inst_scmdb0))
          (CategoryTheory.Core.{u₃} x₂)
          (@CategoryTheory.Groupoid.toCategory.{v₃, u₃} (CategoryTheory.Core.{u₃} x₂)
            (@CategoryTheory.coreCategory.{v₃, u₃} x₂ inst_scmdb2))
          (@CategoryTheory.Functor.core.{v₁, v₃, u₁, u₃} x₀ inst_scmdb0 x₂ inst_scmdb2
            (@CategoryTheory.Functor.comp.{v₁, v₂, v₃, u₁, u₂, u₃} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂
              inst_scmdb2 x₃ x₄))
          x₅)))
    (@CategoryTheory.Iso.inv.{v₃, u₃} x₂ inst_scmdb2
      (@CategoryTheory.Core.of.{u₃} x₂
        (@CategoryTheory.Functor.obj.{v₁, v₃, u₁, u₃} (CategoryTheory.Core.{u₁} x₀)
          (@CategoryTheory.Groupoid.toCategory.{v₁, u₁} (CategoryTheory.Core.{u₁} x₀)
            (@CategoryTheory.coreCategory.{v₁, u₁} x₀ inst_scmdb0))
          (CategoryTheory.Core.{u₃} x₂)
          (@CategoryTheory.Groupoid.toCategory.{v₃, u₃} (CategoryTheory.Core.{u₃} x₂)
            (@CategoryTheory.coreCategory.{
…[truncated]
```

## c=121689 CategoryTheory.ShortComplex.mapLeftHomologyIso_inv_naturality_assoc  [theorem; Mathlib.Algebra.Homology.ShortComplex.PreservesHomology]  L6 alpha n=10117 spans=650/92
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  [inst_scmdb1 : CategoryTheory.Category.{v_2, u_2} x₁]
  [inst_scmdb2 : @CategoryTheory.Limits.HasZeroMorphisms.{v_1, u_1} x₀ inst_scmdb0]
  [inst_scmdb3 : @CategoryTheory.Limits.HasZeroMorphisms.{v_2, u_2} x₁ inst_scmdb1]
  {x₂ x₃ : @CategoryTheory.ShortComplex.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb2}
  (x₄ :
    @Quiver.Hom.{v_1, max u_1 v_1}
      (@CategoryTheory.ShortComplex.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb2)
      (@CategoryTheory.CategoryStruct.toQuiver.{v_1, max u_1 v_1}
        (@CategoryTheory.ShortComplex.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb2)
        (@CategoryTheory.Category.toCategoryStruct.{v_1, max u_1 v_1}
          (@CategoryTheory.ShortComplex.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb2)
          (@CategoryTheory.ShortComplex.instCategory.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb2)))
      x₂ x₃)
  (x₅ : @CategoryTheory.Functor.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1)
  [inst_scmdb4 :
    @CategoryTheory.Functor.PreservesZeroMorphisms.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁
      inst_scmdb1 inst_scmdb2 inst_scmdb3 x₅]
  [inst_scmdb5 :
    @CategoryTheory.ShortComplex.HasLeftHomology.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb2 x₂]
  [inst_scmdb6 :
    @CategoryTheory.ShortComplex.HasLeftHomology.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb2 x₃]
  [inst_scmdb7 :
    @CategoryTheory.Functor.PreservesLeftHomologyOf.{v_1, u_1, v_2, u_2} x₀ x₁ inst_scmdb0
      inst_scmdb1 inst_scmdb2 inst_scmdb3 x₅ inst_scmdb4 x₂]
  [inst_scmdb8 :
    @CategoryTheory.Functor.PreservesLeftHomologyOf.{v_1, u_1, v_2, u_2} x₀ x₁ inst_scmdb0
      inst_scmdb1 inst_scmdb2 inst_scmdb3 x₅ inst_scmdb4 x₃]
  {x₆ : x₁}
  (x₇ :
    @Quiver.Hom.{v_2, u_2} x₁
      (@CategoryTheory.CategoryStruct.toQuiver.{v_2, u_2} x₁
        (@CategoryTheory.Category.toCategoryStruct.{v_2, u_2} x₁ inst_scmdb1))
      (@CategoryTheory.ShortComplex.leftHomology.{v_2, u_2} x₁ inst_scmdb1 inst_scmdb3
        (@CategoryTheory.ShortComplex.map.{v_1, u_1, v_2, u_2} x₀ x₁ inst_scmdb0 inst_scmdb1
          inst_scmdb2 inst_scmdb3 x₃ x₅ inst_scmdb4)
        (@CategoryTheory.ShortComplex.hasLeftHomology_of_preserves.{v_1, u_1, v_2, u_2} x₀ x₁
          inst_scmdb0 inst_scmdb1 inst_scmdb2 inst_scmdb3 x₃ x₅ inst_scmdb4 inst_scmdb6
          inst_scmdb8))
      x₆) :
  @Eq.{v_2 + 1}
    (@Quiver.Hom.{v_2, u_2} x₁
      (@CategoryTheory.CategoryStruct.toQuiver.{v_2, u_2} x₁
        (@CategoryTheory.Category.toCategoryStruct.{v_
…[truncated]
```

## c=341221 Mathlib.Tactic.Ring.RingCompute.mul  [def; Mathlib.Tactic.Ring.Basic]  L6 alpha n=2139 spans=173/70
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Lean.Level}
  {x₁ : Qq.Quoted (Lean.Expr.sort (Lean.Level.succ x₀))}
  (x₂ :
    Qq.Quoted
      (Lean.Expr.app
        (Lean.Expr.const `CommSemiring (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
        x₁))
  {x₃ x₄ : Qq.Quoted x₁} (x₅ : @Mathlib.Tactic.Ring.RatCoeff x₀ x₁ x₃)
  (x₆ : @Mathlib.Tactic.Ring.RatCoeff x₀ x₁ x₄) :
  Lean.Meta.MetaM
    (@Mathlib.Tactic.Ring.Common.Result.{0} x₀
      (@Qq.Quoted.unsafeMk (Lean.Expr.sort (Lean.Level.succ x₀)) x₁)
      (@Mathlib.Tactic.Ring.RatCoeff x₀
        (@Qq.Quoted.unsafeMk (Lean.Expr.sort (Lean.Level.succ x₀)) x₁))
      (@Qq.Quoted.unsafeMk (@Qq.Quoted.unsafeMk (Lean.Expr.sort (Lean.Level.succ x₀)) x₁)
        (Lean.Expr.app
          (Lean.Expr.app
            (Lean.Expr.app
              (Lean.Expr.app
                (Lean.Expr.app
                  (Lean.Expr.app
                    (Lean.Expr.const `HMul.hMul
                      (@List.cons.{0} Lean.Level x₀
                        (@List.cons.{0} Lean.Level x₀
                          (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))))
                    x₁)
                  x₁)
                x₁)
              (Lean.Expr.app
                (Lean.Expr.app
                  (Lean.Expr.const `instHMul
                    (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                  x₁)
                (Lean.Expr.app
                  (Lean.Expr.app
                    (Lean.Expr.const `Distrib.toMul
                      (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                    x₁)
                  (Lean.Expr.app
                    (Lean.Expr.app
                      (Lean.Expr.const `instDistribOfSemiring
                        (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                      x₁)
                    (Lean.Expr.app
                      (Lean.Expr.app
                        (Lean.Expr.const `CommSemiring.toSemiring
                          (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
                        x₁)
                      x₂)))))
            x₃)
          x₄)))
```

## c=30987 AlgebraicGeometry.Scheme.AffineOpenCover.ofIsOpenCover_f  [theorem; Mathlib.AlgebraicGeometry.AffineScheme]  L6 alpha n=4601 spans=202/89
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : AlgebraicGeometry.Scheme.{u}} {x₁ : Type u_1}
  (x₂ : x₁ → AlgebraicGeometry.Scheme.Opens.{u} x₀)
  (h₀ :
    @TopologicalSpace.IsOpenCover.{u_1, u} x₁ (↥x₀)
      (@AlgebraicGeometry.SheafedSpace.instTopologicalSpaceCarrierCarrier.{u + 1, u, u}
        CommRingCat.{u} CommRingCat.instCategory.{u}
        (AlgebraicGeometry.LocallyRingedSpace.toSheafedSpace.{u}
          (AlgebraicGeometry.Scheme.toLocallyRingedSpace.{u} x₀)))
      x₂)
  (h₁ : ∀ (x₃ : x₁), @AlgebraicGeometry.IsAffineOpen.{u} x₀ (x₂ x₃)) (x₄ : x₁) :
  @Eq.{u + 1}
    (@Quiver.Hom.{u, u + 1} AlgebraicGeometry.Scheme.{u}
      (@CategoryTheory.CategoryStruct.toQuiver.{u, u + 1} AlgebraicGeometry.Scheme.{u}
        (@CategoryTheory.Category.toCategoryStruct.{u, u + 1} AlgebraicGeometry.Scheme.{u}
          AlgebraicGeometry.Scheme.instCategory.{u}))
      (AlgebraicGeometry.Spec.{u}
        (@CategoryTheory.Functor.obj.{u, u, u, u + 1}
          (Opposite.{u + 1}
            (@TopologicalSpace.Opens.{u} (↥x₀)
              (TopCat.str.{u}
                (@AlgebraicGeometry.PresheafedSpace.carrier.{u, u + 1, u} CommRingCat.{u}
                  CommRingCat.instCategory.{u}
                  (@AlgebraicGeometry.SheafedSpace.toPresheafedSpace.{u + 1, u, u} CommRingCat.{u}
                    CommRingCat.instCategory.{u}
                    (AlgebraicGeometry.LocallyRingedSpace.toSheafedSpace.{u}
                      (AlgebraicGeometry.Scheme.toLocallyRingedSpace.{u} x₀)))))))
          (@CategoryTheory.Category.opposite.{u, u}
            (@TopologicalSpace.Opens.{u} (↥x₀)
              (TopCat.str.{u}
                (@AlgebraicGeometry.PresheafedSpace.carrier.{u, u + 1, u} CommRingCat.{u}
                  CommRingCat.instCategory.{u}
                  (@AlgebraicGeometry.SheafedSpace.toPresheafedSpace.{u + 1, u, u} CommRingCat.{u}
                    CommRingCat.instCategory.{u}
                    (AlgebraicGeometry.LocallyRingedSpace.toSheafedSpace.{u}
                      (AlgebraicGeometry.Scheme.toLocallyRingedSpace.{u} x₀))))))
            (@Preorder.smallCategory.{u}
              (@TopologicalSpace.Opens.{u} (↥x₀)
                (TopCat.str.{u}
                  (@AlgebraicGeometry.PresheafedSpace.carrier.{u, u + 1, u} CommRingCat.{u}
                    CommRingCat.instCategory.{u}
                    (@AlgebraicGeometry.SheafedSpace.toPresheafedSpace.{u + 1, u, u} CommRingCat.{u}
                      CommRingCat.instCategory.{u}
                      (AlgebraicGeometry.Lo
…[truncated]
```

## c=222262 HomologicalComplex.extend.homologyData'_left_i  [theorem; Mathlib.Algebra.Homology.Embedding.ExtendHomology]  L6 alpha n=4454 spans=409/55
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  {x₂ : ComplexShape.{u_1} x₀} {x₃ : ComplexShape.{u_2} x₁} {x₄ : Type u_3}
  [inst_scmdb0 : CategoryTheory.Category.{v_1, u_3} x₄]
  [inst_scmdb1 : @CategoryTheory.Limits.HasZeroMorphisms.{v_1, u_3} x₄ inst_scmdb0]
  [inst_scmdb2 : @CategoryTheory.Limits.HasZeroObject.{v_1, u_3} x₄ inst_scmdb0]
  (x₅ : @HomologicalComplex.{v_1, u_3, u_1} x₀ x₄ inst_scmdb0 inst_scmdb1 x₂)
  (x₆ : @ComplexShape.Embedding.{u_1, u_2} x₀ x₁ x₂ x₃) {x₇ x₈ x₉ : x₀} {x₁₀ : x₁}
  (h₀ : @Eq.{u_2 + 1} x₁ (@ComplexShape.Embedding.f.{u_1, u_2} x₀ x₁ x₂ x₃ x₆ x₈) x₁₀)
  (h₁ : @Eq.{u_1 + 1} x₀ (@ComplexShape.prev.{u_1} x₀ x₂ x₈) x₇)
  (h₂ : @Eq.{u_1 + 1} x₀ (@ComplexShape.next.{u_1} x₀ x₂ x₈) x₉)
  (x₁₁ :
    @CategoryTheory.ShortComplex.HomologyData.{v_1, u_3} x₄ inst_scmdb0 inst_scmdb1
      (@HomologicalComplex.sc'.{v_1, u_3, u_1} x₄ inst_scmdb0 inst_scmdb1 x₀ x₂ x₅ x₇ x₈ x₉)) :
  @Eq.{v_1 + 1}
    (@Quiver.Hom.{v_1, u_3} x₄
      (@CategoryTheory.CategoryStruct.toQuiver.{v_1, u_3} x₄
        (@CategoryTheory.Category.toCategoryStruct.{v_1, u_3} x₄ inst_scmdb0))
      (@CategoryTheory.ShortComplex.LeftHomologyData.K.{v_1, u_3} x₄ inst_scmdb0 inst_scmdb1
        (@HomologicalComplex.sc'.{v_1, u_3, u_1} x₄ inst_scmdb0 inst_scmdb1 x₀ x₂ x₅ x₇ x₈ x₉)
        (@CategoryTheory.ShortComplex.HomologyData.left.{v_1, u_3} x₄ inst_scmdb0 inst_scmdb1
          (@HomologicalComplex.sc'.{v_1, u_3, u_1} x₄ inst_scmdb0 inst_scmdb1 x₀ x₂ x₅ x₇ x₈ x₉)
          x₁₁))
      (@CategoryTheory.ShortComplex.X₂.{v_1, u_3} x₄ inst_scmdb0 inst_scmdb1
        (@HomologicalComplex.sc'.{v_1, u_3, u_2} x₄ inst_scmdb0 inst_scmdb1 x₁ x₃
          (@HomologicalComplex.extend.{u_1, u_2, v_1, u_3} x₀ x₁ x₂ x₃ x₄ inst_scmdb0 inst_scmdb2
            inst_scmdb1 x₅ x₆)
          (@ComplexShape.prev.{u_2} x₁ x₃ x₁₀) x₁₀ (@ComplexShape.next.{u_2} x₁ x₃ x₁₀))))
    (@CategoryTheory.ShortComplex.LeftHomologyData.i.{v_1, u_3} x₄ inst_scmdb0 inst_scmdb1
      (@HomologicalComplex.sc'.{v_1, u_3, u_2} x₄ inst_scmdb0 inst_scmdb1 x₁ x₃
        (@HomologicalComplex.extend.{u_1, u_2, v_1, u_3} x₀ x₁ x₂ x₃ x₄ inst_scmdb0 inst_scmdb2
          inst_scmdb1 x₅ x₆)
        (@ComplexShape.prev.{u_2} x₁ x₃ x₁₀) x₁₀ (@ComplexShape.next.{u_2} x₁ x₃ x₁₀))
      (@CategoryTheory.ShortComplex.HomologyData.left.{v_1, u_3} x₄ inst_scmdb0 inst_scmdb1
        (@HomologicalComplex.sc.{v_1, u_3, u_2} x₄ inst_scmdb0 inst_scmdb1 x₁ x₃
          (@HomologicalComplex.extend.{u_1, u_2, v_1, u_3} x₀ x₁ x₂ x₃ x₄ inst_scmdb0 i
…[truncated]
```

## c=89573 CategoryTheory.Limits.DiagramOfCocones.coconePoints_map  [theorem; Mathlib.CategoryTheory.Limits.Fubini]  L6 alpha n=9005 spans=541/87
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  [inst_scmdb1 : CategoryTheory.Category.{v_2, u_2} x₁] {x₂ : Type u_3}
  [inst_scmdb2 : CategoryTheory.Category.{v_3, u_3} x₂]
  {x₃ :
    @CategoryTheory.Functor.{v_1, max u_2 v_3, u_1, max (max (max u_3 u_2) v_3) v_2} x₀ inst_scmdb0
      (@CategoryTheory.Functor.{v_2, v_3, u_2, u_3} x₁ inst_scmdb1 x₂ inst_scmdb2)
      (@CategoryTheory.Functor.category.{v_2, v_3, u_2, u_3} x₁ inst_scmdb1 x₂ inst_scmdb2)}
  (x₄ :
    @CategoryTheory.Limits.DiagramOfCocones.{v_1, u_1, v_2, u_2, v_3, u_3} x₀ x₁ inst_scmdb0
      inst_scmdb1 x₂ inst_scmdb2 x₃)
  {x₅ x₆ : x₀}
  (x₇ :
    @Quiver.Hom.{v_1, u_1} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v_1, u_1} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v_1, u_1} x₀ inst_scmdb0))
      x₅ x₆) :
  @Eq.{v_3 + 1}
    (@Quiver.Hom.{v_3, u_3} x₂
      (@CategoryTheory.CategoryStruct.toQuiver.{v_3, u_3} x₂
        (@CategoryTheory.Category.toCategoryStruct.{v_3, u_3} x₂ inst_scmdb2))
      (@CategoryTheory.Limits.Cocone.pt.{v_2, v_3, u_2, u_3} x₁ inst_scmdb1 x₂ inst_scmdb2
        (@CategoryTheory.Functor.obj.{v_1, max u_2 v_3, u_1, max (max (max u_2 u_3) v_2) v_3} x₀
          inst_scmdb0 (@CategoryTheory.Functor.{v_2, v_3, u_2, u_3} x₁ inst_scmdb1 x₂ inst_scmdb2)
          (@CategoryTheory.Functor.category.{v_2, v_3, u_2, u_3} x₁ inst_scmdb1 x₂ inst_scmdb2) x₃
          x₅)
        (@CategoryTheory.Limits.DiagramOfCocones.obj.{v_1, u_1, v_2, u_2, v_3, u_3} x₀ x₁
          inst_scmdb0 inst_scmdb1 x₂ inst_scmdb2 x₃ x₄ x₅))
      (@CategoryTheory.Limits.Cocone.pt.{v_2, v_3, u_2, u_3} x₁ inst_scmdb1 x₂ inst_scmdb2
        (@CategoryTheory.Functor.obj.{v_1, max u_2 v_3, u_1, max (max (max u_2 u_3) v_2) v_3} x₀
          inst_scmdb0 (@CategoryTheory.Functor.{v_2, v_3, u_2, u_3} x₁ inst_scmdb1 x₂ inst_scmdb2)
          (@CategoryTheory.Functor.category.{v_2, v_3, u_2, u_3} x₁ inst_scmdb1 x₂ inst_scmdb2) x₃
          x₅)
        (@CategoryTheory.Functor.obj.{v_3, v_3, max (max u_2 u_3) v_3, max (max u_2 u_3) v_3}
          (@CategoryTheory.Limits.Cocone.{v_2, v_3, u_2, u_3} x₁ inst_scmdb1 x₂ inst_scmdb2
            (@CategoryTheory.Functor.obj.{v_1, max u_2 v_3, u_1, max (max (max u_2 u_3) v_2) v_3} x₀
              inst_scmdb0
              (@CategoryTheory.Functor.{v_2, v_3, u_2, u_3} x₁ inst_scmdb1 x₂ inst_scmdb2)
              (@CategoryTheory.Functor.category.{v_2, v_3, u_2, u_3} x₁ inst_scmdb1 x₂ inst_scmdb2)
              x
…[truncated]
```

## c=336043 Mathlib.Tactic.Algebra.Cache.noConfusion  [def; Mathlib.Tactic.Algebra.Basic]  L6 alpha n=1057 spans=130/42
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Sort u} {x₁ : Lean.Level}
  {x₂ : Qq.Quoted (Lean.Expr.sort (Lean.Level.succ x₁))}
  {x₃ :
    Qq.Quoted
      (Lean.Expr.app
        (Lean.Expr.const `CommSemiring (@List.cons.{0} Lean.Level x₁ (@List.nil.{0} Lean.Level)))
        x₂)}
  {x₄ : @Mathlib.Tactic.Algebra.Cache x₁ x₂ x₃} {x₅ : Lean.Level}
  {x₆ : Qq.Quoted (Lean.Expr.sort (Lean.Level.succ x₅))}
  {x₇ :
    Qq.Quoted
      (Lean.Expr.app
        (Lean.Expr.const `CommSemiring (@List.cons.{0} Lean.Level x₅ (@List.nil.{0} Lean.Level)))
        x₆)}
  {x₈ : @Mathlib.Tactic.Algebra.Cache x₅ x₆ x₇} (h₀ : @Eq.{1} Lean.Level x₁ x₅)
  (h₁ : @Eq.{1} (Qq.Quoted (Lean.Expr.sort (Lean.Level.succ x₁))) x₂ x₆)
  (h₂ :
    @Eq.{1}
      (Qq.Quoted
        (Lean.Expr.app
          (Lean.Expr.const `CommSemiring (@List.cons.{0} Lean.Level x₁ (@List.nil.{0} Lean.Level)))
          x₂))
      x₃ x₇)
  (h₃ :
    @HEq.{1} (@Mathlib.Tactic.Algebra.Cache x₁ x₂ x₃) x₄ (@Mathlib.Tactic.Algebra.Cache x₅ x₆ x₇)
      x₈) :
  @Mathlib.Tactic.Algebra.Cache.noConfusionType.{u} x₀ x₁ x₂ x₃ x₄ x₅ x₆ x₇ x₈
```

## c=522332 StrongNormalizedGCDMonoid.casesOn  [def; Mathlib.Algebra.GCDMonoid.Basic]  L6 alpha n=1198 spans=114/18
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u_2}
  [inst_scmdb0 : CommMonoidWithZero.{u_2} x₀]
  {x₁ : @StrongNormalizedGCDMonoid.{u_2} x₀ inst_scmdb0 → Sort u}
  (x₃ : @StrongNormalizedGCDMonoid.{u_2} x₀ inst_scmdb0)
  (x₄ :
    [x₅ : @StrongNormalizationMonoid.{u_2} x₀ inst_scmdb0] →
      [x₆ : @GCDMonoid.{u_2} x₀ inst_scmdb0] →
        (h₀ :
            ∀ (x₇ x₈ : x₀),
              @Eq.{u_2 + 1} x₀
                (@normalize.{u_2} x₀ (@CommMonoidWithZero.toMonoidWithZero.{u_2} x₀ inst_scmdb0)
                  (@StrongNormalizationMonoid.toNormalizationMonoid.{u_2} x₀ inst_scmdb0 x₅)
                  (@GCDMonoid.gcd.{u_2} x₀ inst_scmdb0 x₆ x₇ x₈))
                (@GCDMonoid.gcd.{u_2} x₀ inst_scmdb0 x₆ x₇ x₈)) →
          (h₁ :
              ∀ (x₉ x₁₀ : x₀),
                @Eq.{u_2 + 1} x₀
                  (@normalize.{u_2} x₀ (@CommMonoidWithZero.toMonoidWithZero.{u_2} x₀ inst_scmdb0)
                    (@StrongNormalizationMonoid.toNormalizationMonoid.{u_2} x₀ inst_scmdb0 x₅)
                    (@GCDMonoid.lcm.{u_2} x₀ inst_scmdb0 x₆ x₉ x₁₀))
                  (@GCDMonoid.lcm.{u_2} x₀ inst_scmdb0 x₆ x₉ x₁₀)) →
            x₁ (@StrongNormalizedGCDMonoid.mk.{u_2} x₀ inst_scmdb0 x₅ x₆ h₀ h₁)) :
  x₁ x₃
```

## c=63492 CategoryTheory.BraidedCategory.ofBifunctor.Reverse.secondMap₂_app_app_app  [theorem; Mathlib.CategoryTheory.Monoidal.Braided.Multifunctor]  L6 alpha n=7362 spans=405/77
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
(x₀ : Type u_1)
  [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  [inst_scmdb1 : @CategoryTheory.MonoidalCategory.{v_1, u_1} x₀ inst_scmdb0] (x₁ x₂ x₃ : x₀) :
  @Eq.{v_1 + 1}
    (@Quiver.Hom.{v_1, u_1} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v_1, u_1} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v_1, u_1} x₀ inst_scmdb0))
      (@CategoryTheory.MonoidalCategoryStruct.tensorObj.{v_1, u_1} x₀ inst_scmdb0
        (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v_1, u_1} x₀ inst_scmdb0
          inst_scmdb1)
        x₁
        (@CategoryTheory.MonoidalCategoryStruct.tensorObj.{v_1, u_1} x₀ inst_scmdb0
          (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v_1, u_1} x₀ inst_scmdb0
            inst_scmdb1)
          x₃ x₂))
      (@CategoryTheory.MonoidalCategoryStruct.tensorObj.{v_1, u_1} x₀ inst_scmdb0
        (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v_1, u_1} x₀ inst_scmdb0
          inst_scmdb1)
        (@CategoryTheory.MonoidalCategoryStruct.tensorObj.{v_1, u_1} x₀ inst_scmdb0
          (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v_1, u_1} x₀ inst_scmdb0
            inst_scmdb1)
          x₁ x₃)
        x₂))
    (@CategoryTheory.NatTrans.app.{v_1, v_1, u_1, u_1} x₀ inst_scmdb0 x₀ inst_scmdb0
      (@CategoryTheory.Functor.obj.{v_1, max u_1 v_1, u_1, max u_1 v_1} x₀ inst_scmdb0
        (@CategoryTheory.Functor.{v_1, v_1, u_1, u_1} x₀ inst_scmdb0 x₀ inst_scmdb0)
        (@CategoryTheory.Functor.category.{v_1, v_1, u_1, u_1} x₀ inst_scmdb0 x₀ inst_scmdb0)
        (@CategoryTheory.Functor.obj.{v_1, max u_1 v_1, u_1, max u_1 v_1} x₀ inst_scmdb0
          (@CategoryTheory.Functor.{v_1, max u_1 v_1, u_1, max u_1 v_1} x₀ inst_scmdb0
            (@CategoryTheory.Functor.{v_1, v_1, u_1, u_1} x₀ inst_scmdb0 x₀ inst_scmdb0)
            (@CategoryTheory.Functor.category.{v_1, v_1, u_1, u_1} x₀ inst_scmdb0 x₀ inst_scmdb0))
          (@CategoryTheory.Functor.category.{v_1, max u_1 v_1, u_1, max u_1 v_1} x₀ inst_scmdb0
            (@CategoryTheory.Functor.{v_1, v_1, u_1, u_1} x₀ inst_scmdb0 x₀ inst_scmdb0)
            (@CategoryTheory.Functor.category.{v_1, v_1, u_1, u_1} x₀ inst_scmdb0 x₀ inst_scmdb0))
          (@CategoryTheory.BraidedCategory.Hexagon.functor₁₃₂'.{v_1, u_1} x₀ inst_scmdb0
            inst_scmdb1)
          x₁)
        x₂)
      (@CategoryTheory.Functor.obj.{v_1, max u_1 v_1, u_1, max u_1 v_1} x₀ inst_scmdb0
        (@CategoryTheory.Functor.{v_1, v_1, u_1, u_1} x₀ 
…[truncated]
```

## c=716592 frobenius.congr_simp  [theorem; Mathlib.Algebra.CharP.Frobenius]  L6 alpha n=1083 spans=91/25
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
(x₀ : Type u_3) [inst_scmdb0 : CommSemiring.{u_3} x₀] (x₁ x₂ : Nat)
  (h₀ : @Eq.{1} Nat x₁ x₂)
  [inst_scmdb1 :
    @ExpChar.{u_3} x₀
      (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_3} x₀
        (@NonAssocSemiring.toAddCommMonoidWithOne.{u_3} x₀
          (@Semiring.toNonAssocSemiring.{u_3} x₀ (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0))))
      x₁] :
  @Eq.{u_3 + 1}
    (@RingHom.{u_3, u_3} x₀ x₀
      (@Semiring.toNonAssocSemiring.{u_3} x₀ (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0))
      (@Semiring.toNonAssocSemiring.{u_3} x₀ (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0)))
    (@frobenius.{u_3} x₀ inst_scmdb0 x₁ inst_scmdb1)
    (@frobenius.{u_3} x₀ inst_scmdb0 x₂
      (@Eq.ndrec.{0, 1} Nat x₁
        (fun (x_scmdb0 : Nat) ↦
          @ExpChar.{u_3} x₀
            (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_3} x₀
              (@NonAssocSemiring.toAddCommMonoidWithOne.{u_3} x₀
                (@Semiring.toNonAssocSemiring.{u_3} x₀
                  (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0))))
            x_scmdb0)
        inst_scmdb1 x₂ h₀))
```

## c=66413 CategoryTheory.Comon.trivial_comon_counit  [theorem; Mathlib.CategoryTheory.Monoidal.Comon_]  L6 alpha n=1458 spans=81/19
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
(x₀ : Type u₁)
  [inst_scmdb0 : CategoryTheory.Category.{v₁, u₁} x₀]
  [inst_scmdb1 : @CategoryTheory.MonoidalCategory.{v₁, u₁} x₀ inst_scmdb0] :
  @Eq.{v₁ + 1}
    (@Quiver.Hom.{v₁, u₁} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v₁, u₁} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v₁, u₁} x₀ inst_scmdb0))
      (@CategoryTheory.MonoidalCategoryStruct.tensorUnit.{v₁, u₁} x₀ inst_scmdb0
        (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v₁, u₁} x₀ inst_scmdb0
          inst_scmdb1))
      (@CategoryTheory.MonoidalCategoryStruct.tensorUnit.{v₁, u₁} x₀ inst_scmdb0
        (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v₁, u₁} x₀ inst_scmdb0
          inst_scmdb1)))
    (@CategoryTheory.ComonObj.counit.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1
      (@CategoryTheory.MonoidalCategoryStruct.tensorUnit.{v₁, u₁} x₀ inst_scmdb0
        (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v₁, u₁} x₀ inst_scmdb0
          inst_scmdb1))
      (@CategoryTheory.Comon.comon.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1
        (@CategoryTheory.Comon.trivial.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)))
    (@CategoryTheory.CategoryStruct.id.{v₁, u₁} x₀
      (@CategoryTheory.Category.toCategoryStruct.{v₁, u₁} x₀ inst_scmdb0)
      (@CategoryTheory.MonoidalCategoryStruct.tensorUnit.{v₁, u₁} x₀ inst_scmdb0
        (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v₁, u₁} x₀ inst_scmdb0
          inst_scmdb1)))
```


# stmt|L0

## c=379598 Multiset.count_zero  [theorem; Mathlib.Data.Multiset.Count]  L0 alpha n=68 spans=13/3
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [DecidableEq x₀] (x₁ : x₀) : Multiset.count x₁ 0 = 0
```

## c=69198 CategoryTheory.Discrete.monoidal_tensorUnit_as  [theorem; Mathlib.CategoryTheory.Monoidal.Discrete]  L0 alpha n=94 spans=13/5
tries: [[0, 'alpha']]
```
(x₀ : Type u) [Monoid x₀] :
  CategoryTheory.Discrete.as (𝟙_ (CategoryTheory.Discrete x₀)) = 1
```

## c=447772 Real.smoothTransition.zero  [theorem; Mathlib.Analysis.SpecialFunctions.SmoothTransition]  L0 exact n=29 spans=5/2
tries: [[0, 'exact']]
```
: Real.smoothTransition 0 = 0
```

## c=31077 AlgebraicGeometry.Scheme.BirationalOver.trans  [theorem; Mathlib.AlgebraicGeometry.Birational.Birational]  L0 alpha_univ n=245 spans=31/7
tries: [[0, 'alpha_univ']]
```
{x₀ x₁ x₂ x₃ : AlgebraicGeometry.Scheme}
  {x₄ : x₁ ⟶ x₀} {x₅ : x₂ ⟶ x₀} {x₆ : x₃ ⟶ x₀} (h₀ : AlgebraicGeometry.Scheme.BirationalOver x₄ x₅)
  (h₁ : AlgebraicGeometry.Scheme.BirationalOver x₅ x₆) :
  AlgebraicGeometry.Scheme.BirationalOver x₄ x₆
```

## c=555859 UnitAddTorus.mFourierSubalgebra_closure_eq_top  [theorem; Mathlib.Analysis.Fourier.AddCircleMulti]  L0 alpha n=107 spans=12/5
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [Fintype x₀] :
  StarSubalgebra.topologicalClosure (UnitAddTorus.mFourierSubalgebra x₀) = ⊤
```

## c=247443 IsLocalization.eq_mk'_of_mul_eq  [theorem; Mathlib.RingTheory.Localization.Defs]  L0 alpha n=244 spans=48/10
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [CommSemiring x₀] {x₁ : Submonoid x₀}
  {x₂ : Type u_2} [CommSemiring x₂] [Algebra x₀ x₂] [IsLocalization x₁ x₂] {x₃ : x₀} {x₄ : ↥x₁}
  {x₆ : x₀} (h₀ : x₆ * ↑x₄ = x₃) : (Algebra.algebraMap x₀ x₂) x₆ = IsLocalization.mk' x₂ x₃ x₄
```

## c=121 AEMeasurable.inf  [theorem; Mathlib.MeasureTheory.Order.Lattice]  L0 alpha n=243 spans=42/8
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [MeasurableSpace x₀] {x₁ : Type u_2}
  {x₂ : MeasurableSpace x₁} {x₃ : MeasureTheory.Measure x₁} {x₄ x₅ : x₁ → x₀} [Min x₀]
  [MeasurableInf₂ x₀] (h₀ : AEMeasurable x₄ x₃) (h₁ : AEMeasurable x₅ x₃) :
  AEMeasurable (x₄ ⊓ x₅) x₃
```

## c=530049 Submodule.sup_torsionBySet_ideal_eq_torsionBySet_inf  [theorem; Mathlib.Algebra.Module.Torsion.Basic]  L0 alpha n=241 spans=47/10
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  [CommSemiring x₀] [AddCommMonoid x₁] [Module x₀ x₁] (x₂ x₃ : Ideal x₀) {h₀ : x₂ ⊔ x₃ = ⊤} :
  Submodule.torsionBySet x₀ x₁ ↑x₂ ⊔ Submodule.torsionBySet x₀ x₁ ↑x₃ =
    Submodule.torsionBySet x₀ x₁ ↑(x₂ ⊓ x₃)
```

## c=390300 Nat.modEq_modulus_add_iff  [theorem; Mathlib.Data.Nat.ModEq]  L0 alpha n=57 spans=19/9
tries: [[0, 'alpha']]
```
{x₀ x₁ x₂ : ℕ} : x₁ ≡ x₀ + x₂ [MOD x₀] ↔ x₁ ≡ x₂ [MOD x₀]
```

## c=408826 Ordinal.not_bddAbove_fp  [theorem; Mathlib.SetTheory.Ordinal.FixedPoint]  L0 alpha_univ n=89 spans=14/6
tries: [[0, 'alpha_univ']]
```
{x₀ : Ordinal → Ordinal} (h₀ : Order.IsNormal x₀) :
  ¬BddAbove (Function.fixedPoints x₀)
```

## c=729042 isLocalMinOn_univ_iff  [theorem; Mathlib.Topology.Order.LocalExtr]  L0 alpha n=139 spans=26/6
tries: [[0, 'alpha']]
```
{x₀ : Type u} {x₁ : Type v} [TopologicalSpace x₀] [Preorder x₁]
  {x₂ : x₀ → x₁} {x₃ : x₀} : IsLocalMinOn x₂ Set.univ x₃ ↔ IsLocalMin x₂ x₃
```

## c=342914 Matrix.GeneralLinearGroup.map_scalar  [theorem; Mathlib.LinearAlgebra.Matrix.GeneralLinearGroup.Defs]  L0 alpha n=278 spans=45/11
tries: [[0, 'alpha']]
```
{x₀ : Type u} [DecidableEq x₀] [Fintype x₀]
  {x₁ : Type v} [CommRing x₁] {x₂ : Type u_1} [CommRing x₂] (x₃ : x₁ →+* x₂) (x₄ : x₁ˣ) :
  (Matrix.GeneralLinearGroup.map x₃) ((Matrix.GeneralLinearGroup.scalar x₀) x₄) =
    (Matrix.GeneralLinearGroup.scalar x₀) ((Units.map ↑x₃) x₄)
```

## c=335294 Mathlib.Meta.NormNum.not_isSquare_of_isRat_neg  [theorem; Mathlib.Tactic.NormNum.IsSquare]  L0 alpha n=123 spans=25/8
tries: [[0, 'alpha']]
```
(x₀ : ℚ) (x₁ x₂ : ℕ) (h₀ : x₁ ≠ 0) (h₁ : x₂ ≠ 0)
  (h₂ : Mathlib.Meta.NormNum.IsRat x₀ (Int.negOfNat x₁) x₂) : ¬IsSquare x₀
```

## c=212037 Function.surjective_iff_isEmpty  [theorem; Mathlib.Logic.IsEmpty.Basic]  L0 alpha n=99 spans=18/4
tries: [[0, 'alpha']]
```
{x₀ : Type u_4} {x₁ : Type u_5} [IsEmpty x₀]
  (x₂ : x₀ → x₁) : Function.Surjective x₂ ↔ IsEmpty x₁
```

## c=375162 MulAction.mem_aestabilizer  [theorem; Mathlib.MeasureTheory.Group.AEStabilizer]  L0 alpha n=253 spans=46/12
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [Group x₀] [MulAction x₀ x₁]
  {x₂ : MeasurableSpace x₁} {x₃ : MeasureTheory.Measure x₁}
  [MeasureTheory.SMulInvariantMeasure x₀ x₁ x₃] {x₄ : x₀} {x₅ : Set x₁} :
  x₄ ∈ MulAction.aestabilizer x₀ x₃ x₅ ↔ x₄ • x₅ =ᵐ[x₃] x₅
```

## c=398293 NumberField.HeightOneSpectrum.one_lt_absNorm  [theorem; Mathlib.NumberTheory.NumberField.Completion.FinitePlace]  L0 alpha n=208 spans=27/10
tries: [[0, 'alpha']]
```
{x₀ : Type u_2} [CommRing x₀]
  [IsDedekindDomain x₀] (x₁ : IsDedekindDomain.HeightOneSpectrum x₀) [Module.Finite ℤ x₀]
  [Module.Free ℤ x₀] : 1 < Ideal.absNorm (IsDedekindDomain.HeightOneSpectrum.asIdeal x₁)
```

## c=732194 log_deriv_riemannZeta_eq_neg_inv_sub_add  [theorem; Mathlib.NumberTheory.Harmonic.ZetaAsymp]  L0 alpha n=124 spans=32/18
tries: [[0, 'alpha']]
```
:
  ∀ᶠ (x₀ : ℂ) in 𝓝[≠] 1,
    deriv riemannZeta x₀ / riemannZeta x₀ = -(x₀ - 1)⁻¹ + deriv riemannZeta₁ x₀ / riemannZeta₁ x₀
```

## c=445819 Real.cos_sub_pi_div_two  [theorem; Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic]  L0 alpha n=52 spans=13/7
tries: [[0, 'alpha']]
```
(x₀ : ℝ) : Real.cos (x₀ - Real.pi / 2) = Real.sin x₀
```

## c=76921 CategoryTheory.Functor.mapAction_μ_hom  [theorem; Mathlib.CategoryTheory.Action.Monoidal]  L0 alpha_univ n=462 spans=54/15
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u_1}
  [CategoryTheory.Category x₀] {x₁ : Type u_2} [Monoid x₁] {x₂ : Type u_3}
  [CategoryTheory.Category x₂] [CategoryTheory.MonoidalCategory x₀]
  [CategoryTheory.MonoidalCategory x₂] (x₃ : x₀ ⥤ x₂) [CategoryTheory.Functor.LaxMonoidal x₃]
  (x₄ x₅ : Action x₀ x₁) :
  Action.Hom.hom
      (CategoryTheory.Functor.LaxMonoidal.μ (CategoryTheory.Functor.mapAction x₃ x₁) x₄ x₅) =
    CategoryTheory.Functor.LaxMonoidal.μ x₃ (Action.V x₄) (Action.V x₅)
```

## c=564708 WeierstrassCurve.c₄_of_isCharNeTwoNF  [theorem; Mathlib.AlgebraicGeometry.EllipticCurve.NormalForms]  L0 alpha n=185 spans=29/11
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [CommRing x₀] (x₁ : WeierstrassCurve x₀)
  [WeierstrassCurve.IsCharNeTwoNF x₁] :
  WeierstrassCurve.c₄ x₁ = 16 * WeierstrassCurve.a₂ x₁ ^ 2 - 48 * WeierstrassCurve.a₄ x₁
```

## c=643668 _private.Mathlib.Computability.Reduce.0.ManyOneDegree.le_antisymm  [theorem; Mathlib.Computability.Reduce]  L0 alpha n=53 spans=14/4
tries: [[0, 'alpha']]
```
{x₀ x₁ : ManyOneDegree} : x₀ ≤ x₁ → x₁ ≤ x₀ → x₀ = x₁
```

## c=529563 Submodule.range_map_nonempty  [theorem; Mathlib.Algebra.Module.Submodule.Map]  L0 alpha n=302 spans=55/14
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_3} {x₂ : Type u_5}
  {x₃ : Type u_7} [Semiring x₀] [Semiring x₁] [AddCommMonoid x₂] [AddCommMonoid x₃] [Module x₀ x₂]
  [Module x₁ x₃] {x₄ : x₀ →+* x₁} [RingHomSurjective x₄] (x₅ : Submodule x₀ x₂) :
  Set.Nonempty (Set.range fun (x₆ : x₂ →ₛₗ[x₄] x₃) ↦ Submodule.map x₆ x₅)
```

## c=365869 Module.Basis.coe_dualBasis  [theorem; Mathlib.LinearAlgebra.Dual.Basis]  L0 alpha n=213 spans=36/9
tries: [[0, 'alpha']]
```
{x₀ : Type uR} {x₁ : Type uM} {x₂ : Type uι}
  [CommSemiring x₀] [AddCommMonoid x₁] [Module x₀ x₁] [DecidableEq x₂] (x₃ : Module.Basis x₂ x₀ x₁)
  [Finite x₂] : ⇑(Module.Basis.dualBasis x₃) = Module.Basis.coord x₃
```

## c=228284 Ideal.IsHomogeneous.iInf  [theorem; Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal]  L0 alpha n=306 spans=57/9
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [Semiring x₂] [DecidableEq x₀] [AddMonoid x₀] [SetLike x₁ x₂] [AddSubmonoidClass x₁ x₂]
  {x₃ : x₀ → x₁} [GradedRing x₃] {x₄ : Sort u_4} {x₅ : x₄ → Ideal x₂}
  (h₀ : ∀ (x₆ : x₄), Ideal.IsHomogeneous x₃ (x₅ x₆)) : Ideal.IsHomogeneous x₃ (⨅ (x₇ : x₄), x₅ x₇)
```

## c=200324 Finsupp.sum_ite_self_eq  [theorem; Mathlib.Algebra.BigOperators.Finsupp.Basic]  L0 alpha n=177 spans=36/9
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [DecidableEq x₀] {x₁ : Type u_16}
  [AddCommMonoid x₁] (x₂ : x₀ →₀ x₁) (x₃ : x₀) :
  (Finsupp.sum x₂ fun (x₄ : x₀) (x₅ : x₁) ↦ if x₃ = x₄ then x₅ else 0) = x₂ x₃
```


# stmt|L1

## c=527523 Submodule.bot_orthogonal_eq_top  [theorem; Mathlib.Analysis.InnerProductSpace.Orthogonal]  L1 alpha n=138 spans=23/8
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [RCLike x₀]
  [NormedAddCommGroup x₁] [InnerProductSpace x₀ x₁] : Eq.{u_2 + 1} (α := Submodule x₀ x₁) ⊥ᗮ ⊤
```

## c=557964 UpperSet.mem_mk  [theorem; Mathlib.Order.UpperLower.CompleteLattice]  L1 alpha n=133 spans=31/10
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u_1} [LE x₀] {x₁ : Set x₀} (h₀ : IsUpperSet x₁) {x₂ : x₀} :
  x₂ ∈ { carrier := x₁, upper' := h₀ : UpperSet x₀ } ↔ x₂ ∈ x₁
```

## c=358174 MeasureTheory.UniformIntegrable.uniformIntegrable_of_tendstoInMeasure  [theorem; Mathlib.MeasureTheory.Function.UniformIntegrable]  L1 alpha_norm n=506 spans=74/15
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3} {x₃ : MeasurableSpace x₀}
  {x₄ : MeasureTheory.Measure x₀} [NormedAddCommGroup x₁] {x₅ : ℝ≥0∞} {x₆ : Type u_4}
  (x₇ : Filter x₆) [Filter.NeBot x₇] [Filter.IsCountablyGenerated x₇] {x₈ : x₂ → x₀ → x₁}
  (h₀ : MeasureTheory.UniformIntegrable x₈ x₅ x₄) :
  MeasureTheory.UniformIntegrable (β := x₁)
    (fun
        (x₉ :
          ↑{x₁₀ : x₀ → x₁ |
              ∃ (x₁₁ : x₆ → x₂), MeasureTheory.TendstoInMeasure x₄ (x₈ ∘ x₁₁) x₇ x₁₀}) ↦
      ↑x₉)
    x₅ x₄
```

## c=223045 HomologicalComplex.mapBifunctor₂₃.ι_eq  [theorem; Mathlib.Algebra.Homology.BifunctorAssociator]  L1 alpha_norm n=3605 spans=391/92
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_4} {x₃ : Type u_5} {x₄ : Type u_6}
  [CategoryTheory.Category.{v_1, u_1} x₀] [CategoryTheory.Category.{v_2, u_2} x₁]
  [CategoryTheory.Category.{v_3, u_5} x₃] [CategoryTheory.Category.{v_4, u_6} x₄]
  [CategoryTheory.Category.{v_6, u_4} x₂] [CategoryTheory.Limits.HasZeroMorphisms.{v_1, u_1} x₀]
  [CategoryTheory.Limits.HasZeroMorphisms.{v_2, u_2} x₁]
  [CategoryTheory.Limits.HasZeroMorphisms.{v_3, u_5} x₃] [CategoryTheory.Preadditive.{v_6, u_4} x₂]
  [CategoryTheory.Preadditive.{v_4, u_6} x₄]
  (x₅ : x₀ ⥤ CategoryTheory.Functor.{v_6, v_4, u_4, u_6} x₂ x₄)
  (x₆ : x₁ ⥤ CategoryTheory.Functor.{v_3, v_6, u_5, u_4} x₃ x₂)
  [CategoryTheory.Functor.PreservesZeroMorphisms x₆]
  [∀ (x₇ : x₁), CategoryTheory.Functor.PreservesZeroMorphisms (CategoryTheory.Functor.obj x₆ x₇)]
  [CategoryTheory.Functor.PreservesZeroMorphisms x₅]
  [∀ (x₈ : x₀), CategoryTheory.Functor.Additive (CategoryTheory.Functor.obj x₅ x₈)] {x₉ : Type u_7}
  {x₁₀ : Type u_8} {x₁₁ : Type u_9} {x₁₂ : Type u_10} {x₁₃ : Type u_11} {x₁₄ : Type u_12}
  [DecidableEq x₁₄] {x₁₅ : ComplexShape x₉} {x₁₆ : ComplexShape x₁₀} {x₁₇ : ComplexShape x₁₁}
  (x₁₈ : HomologicalComplex.{v_1, u_1, u_7} x₀ x₁₅)
  (x₁₉ : HomologicalComplex.{v_2, u_2, u_8} x₁ x₁₆)
  (x₂₀ : HomologicalComplex.{v_3, u_5, u_9} x₃ x₁₇) (x₂₁ : ComplexShape x₁₂)
  (x₂₂ : ComplexShape x₁₃) (x₂₃ : ComplexShape x₁₄) [TotalComplexShape x₁₅ x₁₆ x₂₁]
  [TotalComplexShape x₂₁ x₁₇ x₂₃] [TotalComplexShape x₁₆ x₁₇ x₂₂] [TotalComplexShape x₁₅ x₂₂ x₂₃]
  [HomologicalComplex.HasMapBifunctor x₁₉ x₂₀ x₆ x₂₂]
  [ComplexShape.Associative x₁₅ x₁₆ x₁₇ x₂₁ x₂₂ x₂₃] [DecidableEq x₁₃]
  [HomologicalComplex.HasMapBifunctor x₁₈ (HomologicalComplex.mapBifunctor x₁₉ x₂₀ x₆ x₂₂) x₅ x₂₃]
  (x₂₄ : x₉) (x₂₅ : x₁₀) (x₂₆ : x₁₁) (x₂₇ : x₁₃) (x₂₈ : x₁₄)
  (h₀ : ComplexShape.π x₁₆ x₁₇ x₂₂ (x₂₅, x₂₆) = x₂₇)
  (h₁ : ComplexShape.π x₁₅ x₂₂ x₂₃ (x₂₄, x₂₇) = x₂₈) :
  Eq (α :=
    CategoryTheory.Functor.obj (CategoryTheory.Functor.obj x₅ (HomologicalComplex.X x₁₈ x₂₄))
        (CategoryTheory.Functor.obj (CategoryTheory.Functor.obj x₆ (HomologicalComplex.X x₁₉ x₂₅))
          (HomologicalComplex.X x₂₀ x₂₆)) ⟶
      HomologicalComplex.X
        (HomologicalComplex.mapBifunctor x₁₈ (HomologicalComplex.mapBifunctor x₁₉ x₂₀ x₆ x₂₂) x₅
          x₂₃)
        x₂₈)
    (HomologicalComplex.mapBifunctor₂₃.ι x₅ x₆ x₁₈ x₁₉ x₂₀ x₂₁ x₂₂ x₂₃ x₂₄ x₂₅ x₂₆ x₂₈
        (HomologicalComplex.mapBifunctor₂₃.ι_eq._proof_1 x₂₁ x₂₂ x₂₃ x₂₄ x₂₅ x₂₆ x₂₇ x₂₈ h₀ h₁) :

…[truncated]
```

## c=523821 Subalgebra.range_isScalarTower_toAlgHom  [theorem; Mathlib.Algebra.Algebra.Subalgebra.Tower]  L1 alpha n=261 spans=42/10
tries: [[0, 'elab_error'], [1, 'alpha']]
```
(x₀ : Type u) (x₁ : Type w) [CommSemiring x₀]
  [CommSemiring x₁] [Algebra x₀ x₁] (x₂ : Subalgebra x₀ x₁) :
  Eq (α := Submodule x₀ x₁)
    (LinearMap.range (M := ↥x₂) (τ₁₂ := RingHom.id x₀) ↑(IsScalarTower.toAlgHom x₀ (↥x₂) x₁))
    (Subalgebra.toSubmodule x₂)
```

## c=191587 Finmap.toFinmap_nil  [theorem; Mathlib.Data.Finmap]  L1 alpha_norm n=104 spans=20/7
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u} {x₁ : x₀ → Type v} [DecidableEq x₀] :
  Eq (α := Finmap x₁) (List.toFinmap (β := x₁) []) ∅
```

## c=345067 Matrix.fromRows_inj  [theorem; Mathlib.Data.Matrix.ColumnRowPartitioned]  L1 alpha_norm n=151 spans=21/4
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_3} {x₂ : Type u_4}
  {x₃ : Type u_5} :
  Function.Injective2 (α := Matrix x₁ x₃ x₀) (β := Matrix x₂ x₃ x₀) Matrix.fromRows
```

## c=175916 Encodable.decode_option_succ  [theorem; Mathlib.Logic.Encodable.Basic]  L1 alpha n=166 spans=25/10
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u_1} [Encodable x₀] (x₁ : ℕ) :
  Eq.{u_1 + 1} (α := Option (Option x₀)) (Encodable.decode (Nat.succ x₁))
    (Option.map Option.some (Encodable.decode x₁))
```

## c=331386 LocallyConstant.separatesPoints_range_toContinuousMapAlgHom  [theorem; Mathlib.Topology.ContinuousMap.LocallyConstant]  L1 alpha_norm n=344 spans=40/11
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u_1}
  {x₁ : Type u_2} [TopologicalSpace x₀] [TopologicalSpace x₁] (x₂ : Type u_3) [CommSemiring x₂]
  [TotallySeparatedSpace x₀] [Semiring x₁] [Algebra x₂ x₁] [IsTopologicalSemiring x₁]
  [Nontrivial x₁] :
  Subalgebra.SeparatesPoints.{u_1, u_3, u_2} (α := x₀) (A := x₁)
    (AlgHom.range (LocallyConstant.toContinuousMapAlgHom x₂))
```

## c=69590 CategoryTheory.Endofunctor.Coalgebra.ext  [theorem; Mathlib.CategoryTheory.Endofunctor.Algebra]  L1 defeq_inst n=315 spans=31/8
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
{x₀ : Type u} [CategoryTheory.Category.{v, u} x₀]
  {x₁ : CategoryTheory.Functor.{v, v, u, u} x₀ x₀} {x₂ x₃ : CategoryTheory.Endofunctor.Coalgebra x₁}
  {x₄ x₅ : x₂ ⟶ x₃}
  (h₀ :
    CategoryTheory.Endofunctor.Coalgebra.Hom.f x₄ =
      CategoryTheory.Endofunctor.Coalgebra.Hom.f x₅ := by
    cat_disch) :
  x₄ = x₅
```

## c=748383 volume_set_coe_def  [theorem; Mathlib.MeasureTheory.Measure.Restrict]  L1 defeq_inst n=384 spans=36/11
tries: [[0, 'elab_error'], [1, 'defeq_inst']]
```
{x₀ : Type u_2} [MeasureTheory.MeasureSpace x₀] (x₁ : Set x₀) :
  Eq.{u_2 + 1} (α := MeasureTheory.Measure ↑x₁)
    (MeasureTheory.MeasureSpace.volume (self :=
      MeasureTheory.Measure.Subtype.measureSpace (p := fun (x_scmdb0 : x₀) ↦ x_scmdb0 ∈ x₁)))
    (MeasureTheory.Measure.comap (Subtype.val (p := fun (x_scmdb0 : x₀) ↦ x_scmdb0 ∈ x₁))
      MeasureTheory.MeasureSpace.volume)
```

## c=67249 CategoryTheory.ComposableArrows.homMk₅_app_one  [theorem; Mathlib.CategoryTheory.ComposableArrows.Basic]  L1 defeq_inst n=2447 spans=211/80
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
{x₀ : Type u_1}
  [CategoryTheory.Category.{v_1, u_1} x₀] {x₁ x₂ : CategoryTheory.ComposableArrows.{v_1, u_1} x₀ 5}
  (x₃ :
    CategoryTheory.ComposableArrows.obj' x₁ 0 _proof_449 ⟶
      CategoryTheory.ComposableArrows.obj' x₂ 0 _proof_449)
  (x₄ :
    CategoryTheory.ComposableArrows.obj' x₁ 1 _proof_450 ⟶
      CategoryTheory.ComposableArrows.obj' x₂ 1 _proof_450)
  (x₅ :
    CategoryTheory.ComposableArrows.obj' x₁ 2 _proof_451 ⟶
      CategoryTheory.ComposableArrows.obj' x₂ 2 _proof_451)
  (x₆ :
    CategoryTheory.ComposableArrows.obj' x₁ 3 _proof_452 ⟶
      CategoryTheory.ComposableArrows.obj' x₂ 3 _proof_452)
  (x₇ :
    CategoryTheory.ComposableArrows.obj' x₁ 4 _proof_453 ⟶
      CategoryTheory.ComposableArrows.obj' x₂ 4 _proof_453)
  (x₈ :
    CategoryTheory.ComposableArrows.obj' x₁ 5 _proof_454 ⟶
      CategoryTheory.ComposableArrows.obj' x₂ 5 _proof_454)
  (h₀ :
    CategoryTheory.CategoryStruct.comp
        (CategoryTheory.ComposableArrows.map' x₁ 0 1 CategoryTheory.ComposableArrows.homMk₁._proof_4
          _proof_450)
        x₄ =
      CategoryTheory.CategoryStruct.comp x₃
        (CategoryTheory.ComposableArrows.map' x₂ 0 1 CategoryTheory.ComposableArrows.homMk₁._proof_4
          _proof_450) := by
    cat_disch)
  (h₁ :
    CategoryTheory.CategoryStruct.comp
        (CategoryTheory.ComposableArrows.map' x₁ 1 2 _proof_246 _proof_451) x₅ =
      CategoryTheory.CategoryStruct.comp x₄
        (CategoryTheory.ComposableArrows.map' x₂ 1 2 _proof_246 _proof_451) := by
    cat_disch)
  (h₂ :
    CategoryTheory.CategoryStruct.comp
        (CategoryTheory.ComposableArrows.map' x₁ 2 3 _proof_299 _proof_452) x₆ =
      CategoryTheory.CategoryStruct.comp x₅
        (CategoryTheory.ComposableArrows.map' x₂ 2 3 _proof_299 _proof_452) := by
    cat_disch)
  (h₃ :
    CategoryTheory.CategoryStruct.comp
        (CategoryTheory.ComposableArrows.map' x₁ 3 4 _proof_364 _proof_453) x₇ =
      CategoryTheory.CategoryStruct.comp x₆
        (CategoryTheory.ComposableArrows.map' x₂ 3 4 _proof_364 _proof_453) := by
    cat_disch)
  (h₄ :
    CategoryTheory.CategoryStruct.comp
        (CategoryTheory.ComposableArrows.map' x₁ 4 5 _proof_453 _proof_454) x₈ =
      CategoryTheory.CategoryStruct.comp x₇
        (CategoryTheory.ComposableArrows.map' x₂ 4 5 _proof_453 _proof_454) := by
    cat_disch) :
  CategoryTheory.NatTrans.app
      (CategoryTheory.ComposableArrows.homMk₅ x₃ x₄ x₅ x₆ x₇ x₈ h₀ h₁ h₂ h₃ h₄) 1 =
    x₄
```

## c=727544 inv_surjective  [theorem; Mathlib.Algebra.Group.Basic]  L1 alpha n=95 spans=9/3
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u_3} [InvolutiveInv x₀] :
  Function.Surjective.{u_3 + 1, u_3 + 1} (α := x₀) Inv.inv
```

## c=335193 Mathlib.Meta.NormNum.isNat_one  [theorem; Mathlib.Tactic.NormNum.Basic]  L1 defeq_inst n=94 spans=10/3
tries: [[0, 'elab_error'], [1, 'defeq_inst']]
```
(x₀ : Type u_1) [AddMonoidWithOne x₀] :
  Mathlib.Meta.NormNum.IsNat.{u_1} (α := x₀) One.one 1
```

## c=95455 CategoryTheory.Limits.colimit.homIso_hom  [theorem; Mathlib.CategoryTheory.Limits.HasLimits]  L1 defeq_inst n=667 spans=66/23
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type u} [CategoryTheory.Category.{v, u} x₁]
  (x₂ : CategoryTheory.Functor.{v₁, v, u₁, u} x₀ x₁) [CategoryTheory.Limits.HasColimit x₂]
  {x₃ : x₁} :
  Eq (α :=
    ULift.{u₁, v} (CategoryTheory.Limits.colimit x₂ ⟶ x₃) ⟶
      CategoryTheory.Functor.obj (CategoryTheory.Functor.cocones x₂) x₃)
    (CategoryTheory.Iso.hom (CategoryTheory.Limits.colimit.homIso x₂ x₃))
    (↾fun (x₄ : ULift.{u₁, v} (CategoryTheory.Limits.colimit x₂ ⟶ x₃)) ↦
      CategoryTheory.Limits.Cocone.ι (CategoryTheory.Limits.colimit.cocone x₂) ≫
        CategoryTheory.Functor.map (CategoryTheory.Functor.const x₀) (ULift.down x₄))
```

## c=218292 HasFDerivAt.abs  [theorem; Mathlib.Analysis.Calculus.Deriv.Abs]  L1 alpha n=250 spans=53/14
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u_1} [NormedAddCommGroup x₀] [NormedSpace ℝ x₀] {x₁ : x₀ → ℝ}
  {x₂ : StrongDual ℝ x₀} {x₃ : x₀} (h₀ : HasFDerivAt x₁ x₂ x₃) (h₁ : x₁ x₃ ≠ 0) :
  HasFDerivAt (fun (x₄ : x₀) ↦ |x₁ x₄|) (HSMul.hSMul (α := ℝ) (↑(SignType.sign (x₁ x₃))) x₂) x₃
```

## c=543609 TopologicalSpace.Opens.mk_inf_mk  [theorem; Mathlib.Topology.Sets.Opens]  L1 alpha n=307 spans=53/16
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u_2} [TopologicalSpace x₀] {x₁ x₂ : Set x₀}
  {h₀ : IsOpen x₁} {h₁ : IsOpen x₂} :
  { carrier := x₁, is_open' := h₀ : TopologicalSpace.Opens x₀ } ⊓
      { carrier := x₂, is_open' := h₁ : TopologicalSpace.Opens x₀ } =
    { carrier := x₁ ⊓ x₂, is_open' := IsOpen.inter (s := x₁) (t := x₂) h₀ h₁ }
```

## c=394783 NonUnitalSubalgebra.starClosure_mono  [theorem; Mathlib.Algebra.Star.NonUnitalSubalgebra]  L1 alpha n=310 spans=45/12
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u} {x₁ : Type v} [CommSemiring x₀]
  [StarRing x₀] [NonUnitalSemiring x₁] [StarRing x₁] [Module x₀ x₁] [StarModule x₀ x₁]
  [IsScalarTower x₀ x₁ x₁] [SMulCommClass x₀ x₁ x₁] :
  Monotone.{v, v} (α := NonUnitalSubalgebra x₀ x₁) (β := NonUnitalStarSubalgebra x₀ x₁)
    NonUnitalSubalgebra.starClosure
```

## c=158400 ContinuousMap.coe_injective  [theorem; Mathlib.Topology.ContinuousMap.Defs]  L1 alpha_norm n=179 spans=26/7
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [TopologicalSpace x₀]
  [TopologicalSpace x₁] :
  Function.Injective (α := C(x₀, x₁)) (β := x₀ → x₁) (DFunLike.coe (β := fun (x_scmdb1 : x₀) ↦ x₁))
```

## c=371337 Monoid.CoprodI.iSup_mrange_of  [theorem; Mathlib.GroupTheory.CoprodI]  L1 alpha_norm n=217 spans=37/9
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : x₀ → Type u_2}
  [(x₂ : x₀) → Monoid (x₁ x₂)] :
  Eq (α := Submonoid (Monoid.CoprodI x₁))
    (⨆ (x₃ : x₀), MonoidHom.mrange (F := x₁ x₃ →* Monoid.CoprodI x₁) (Monoid.CoprodI.of (M := x₁)))
    ⊤
```

## c=556490 Unitization.toProd_injective  [theorem; Mathlib.Algebra.Algebra.Unitization]  L1 alpha_norm n=98 spans=11/3
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2} :
  Function.Injective (α := Unitization x₀ x₁) Unitization.toProd
```

## c=64425 CategoryTheory.CatEnrichedOrdinary.homEquiv_comp  [theorem; Mathlib.CategoryTheory.Bicategory.CatEnriched]  L1 alpha_univ n=819 spans=63/22
tries: [[0, 'mismatch'], [1, 'alpha_univ']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀]
  [CategoryTheory.EnrichedOrdinaryCategory CategoryTheory.Cat x₀]
  {x₁ x₂ x₃ : CategoryTheory.CatEnrichedOrdinary x₀} (x₄ : x₁ ⟶ x₂) (x₅ : x₂ ⟶ x₃) :
  Eq.{u' + 1} (α :=
    CategoryTheory.CatEnrichedOrdinary.toBase x₁ ⟶ CategoryTheory.CatEnrichedOrdinary.toBase x₃)
    (CategoryTheory.CatEnrichedOrdinary.homEquiv (CategoryTheory.CategoryStruct.comp x₄ x₅) :
      CategoryTheory.CatEnrichedOrdinary.toBase x₁ ⟶ CategoryTheory.CatEnrichedOrdinary.toBase x₃)
    (CategoryTheory.CategoryStruct.comp (Y := CategoryTheory.CatEnrichedOrdinary.toBase x₂)
        (CategoryTheory.CatEnrichedOrdinary.homEquiv x₄)
        (CategoryTheory.CatEnrichedOrdinary.homEquiv x₅) :
      CategoryTheory.CatEnrichedOrdinary.toBase x₁ ⟶ CategoryTheory.CatEnrichedOrdinary.toBase x₃)
```

## c=321455 List.Vector.mOfFn_pure  [theorem; Mathlib.Data.Vector.Basic]  L1 alpha n=252 spans=46/11
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u_6 → Type u_7} [Monad x₀] [LawfulMonad x₀]
  {x₁ : Type u_6} :
  ∀ {x₂ : ℕ} (x₃ : Fin x₂ → x₁),
    Eq.{u_7 + 1} (α := x₀ (List.Vector x₁ x₂))
      (List.Vector.mOfFn fun (x₄ : Fin x₂) ↦ Pure.pure (x₃ x₄)) (Pure.pure (List.Vector.ofFn x₃))
```

## c=78793 CategoryTheory.Functor.toUnder_comp_forget  [theorem; Mathlib.CategoryTheory.Comma.Over.Basic]  L1 alpha n=512 spans=66/13
tries: [[0, 'mismatch'], [1, 'alpha']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type u₂} [CategoryTheory.Category.{v₂, u₂} x₁]
  (x₂ : CategoryTheory.Functor.{v₂, v₁, u₂, u₁} x₁ x₀) (x₃ : x₀)
  (x₄ : (x₅ : x₁) → x₃ ⟶ CategoryTheory.Functor.obj x₂ x₅)
  (h₀ :
    ∀ {x₆ x₇ : x₁} (x₈ : x₆ ⟶ x₇),
      CategoryTheory.CategoryStruct.comp (x₄ x₆) (CategoryTheory.Functor.map x₂ x₈) = x₄ x₇) :
  CategoryTheory.Functor.comp (CategoryTheory.Functor.toUnder x₂ x₃ x₄ fun {x₉ x₁₀ : x₁} ↦ h₀)
      (CategoryTheory.Under.forget x₃) =
    x₂
```

## c=154438 ContinuousAlternatingMap.isEmbedding_restrictScalars  [theorem; Mathlib.Topology.Algebra.Module.Alternating.Topology]  L1 alpha_norm n=524 spans=84/23
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u_1}
  {x₁ : Type u_2} {x₂ : Type u_3} {x₃ : Type u_4} [NormedField x₀] [AddCommGroup x₁] [Module x₀ x₁]
  [TopologicalSpace x₁] [AddCommGroup x₂] [Module x₀ x₂] [TopologicalSpace x₂]
  [IsTopologicalAddGroup x₂] [ContinuousSMul x₀ x₁] {x₄ : Type u_5} [NontriviallyNormedField x₄]
  [NormedAlgebra x₄ x₀] [Module x₄ x₁] [IsScalarTower x₄ x₀ x₁] [Module x₄ x₂]
  [IsScalarTower x₄ x₀ x₂] :
  Topology.IsEmbedding (X := x₁ [⋀^x₃]→L[x₀] x₂) (Y := x₁ [⋀^x₃]→L[x₄] x₂)
    (ContinuousAlternatingMap.restrictScalars x₄)
```


# stmt|L2

## c=56532 Cardinal.univ_ne_zero  [theorem; Mathlib.SetTheory.Ordinal.Univ]  L2 exact n=49 spans=4/2
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'exact']]
```
: Ne.{max (u + 3) (v + 2)} Cardinal.univ.{u, v} 0
```

## c=99585 CategoryTheory.Limits.reflectsColimitsOfSize_of_leftOp  [theorem; Mathlib.CategoryTheory.Limits.Preserves.Opposites]  L2 alpha n=387 spans=25/7
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type u₂} [CategoryTheory.Category.{v₂, u₂} x₁]
  (x₂ : CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ (Opposite.{u₂ + 1} x₁))
  [CategoryTheory.Limits.ReflectsLimitsOfSize.{w, w', v₁, v₂, u₁, u₂}
      (CategoryTheory.Functor.leftOp.{v₁, v₂, u₁, u₂} x₂)] :
  CategoryTheory.Limits.ReflectsColimitsOfSize.{w, w', v₁, v₂, u₁, u₂} x₂
```

## c=106162 CategoryTheory.MorphismProperty.IsMultiplicative.ind_of_preIndSpreads  [theorem; Mathlib.CategoryTheory.MorphismProperty.Ind]  L2 alpha n=674 spans=41/12
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] {x₁ : CategoryTheory.MorphismProperty.{v, u} x₀}
  [∀ (x₂ : x₀),
      CategoryTheory.IsFinitelyAccessibleCategory.{w, v, max u v} (CategoryTheory.Under.{v, u} x₂)]
  [CategoryTheory.Limits.HasPushouts.{v, u} x₀]
  [CategoryTheory.MorphismProperty.IsMultiplicative.{v, u} x₁]
  [CategoryTheory.MorphismProperty.IsStableUnderCobaseChange.{v, u} x₁]
  [CategoryTheory.MorphismProperty.PreIndSpreads.{w, v, u} x₁]
  (h₀ : LE.le.{max u v} x₁ (CategoryTheory.MorphismProperty.isFinitelyPresentable.{w, v, u} x₀)) :
  CategoryTheory.MorphismProperty.IsMultiplicative.{v, u}
    (CategoryTheory.MorphismProperty.ind.{w, v, u} x₁)
```

## c=106363 CategoryTheory.MorphismProperty.IsStableUnderTransfiniteComposition.shrink  [theorem; Mathlib.CategoryTheory.MorphismProperty.TransfiniteComposition]  L2 alpha n=288 spans=16/5
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type u} [CategoryTheory.Category.{v, u} x₀] (x₁ : CategoryTheory.MorphismProperty.{v, u} x₀)
  [CategoryTheory.MorphismProperty.IsStableUnderTransfiniteComposition.{w', v, u} x₁]
  [UnivLE.{w, w'}] :
  CategoryTheory.MorphismProperty.IsStableUnderTransfiniteComposition.{w, v, u} x₁
```

## c=69139 CategoryTheory.Discrete.id_def'  [theorem; Mathlib.CategoryTheory.Discrete.Basic]  L2 alpha n=181 spans=18/6
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'alpha']]
```
{x₀ : Type u₁} (x₁ : x₀) :
  Eq.{u₁ + 1} (ULift.up.{u₁, 0} (PLift.up.{0} (Eq.refl.{u₁ + 1} x₁)))
    (CategoryTheory.CategoryStruct.id.{u₁, u₁} (CategoryTheory.Discrete.mk.{u₁} x₁))
```

## c=452449 Ring.multichoose_neg_self  [theorem; Mathlib.RingTheory.Binomial]  L2 alpha n=93 spans=16/5
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'alpha']]
```
(x₀ : ℕ) :
  Eq.{1} (Ring.multichoose.{0} (Neg.neg.{0} ↑x₀) x₀) (HPow.hPow.{0, 0, 0} (-1) x₀)
```

## c=710636 continuous_from_compactlyGenerated  [theorem; Mathlib.Topology.Compactness.CompactlyGeneratedSpace]  L2 alpha n=508 spans=52/14
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type w} {x₁ : Type x} [TopologicalSpace.{w} x₀]
  [x₂ : TopologicalSpace.{x} x₁] (x₃ : x₀ → x₁)
  (h₀ :
    ∀ (x₄ : CompHaus.{u})
      (x₅ :
        ContinuousMap.{u, w}
          (↑(CompHausLike.toTop.{u} (P := fun (x_scmdb0 : TopCat.{u}) ↦ True) x₄)) x₀),
      Continuous.{u, x} (X :=
        ↑(CompHausLike.toTop.{u} (P := fun (x_scmdb0 : TopCat.{u}) ↦ True) x₄))
        (Function.comp.{u + 1, w + 1, x + 1} x₃ ⇑x₅)) :
  @Continuous.{w, x} _ _ (TopologicalSpace.compactlyGenerated.{u, w} x₀) _ x₃
```

## c=458303 SSet.OneTruncation₂.nerve_hom_ext  [theorem; Mathlib.AlgebraicTopology.SimplicialSet.HomotopyCat]  L2 alpha n=348 spans=35/10
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : SSet.Truncated.{u} 2} {x₁ : Type u}
  [CategoryTheory.Category.{u, u} x₁]
  {x₂ x₃ :
    Quiver.Hom.{u, u + 1} x₀
      (CategoryTheory.Functor.obj.{u, u, u + 1, u + 1} (SSet.truncation.{u} 2)
        (CategoryTheory.nerve.{u, u} x₁))}
  (h₀ : Eq.{u + 1} (SSet.OneTruncation₂.map.{u} x₂) (SSet.OneTruncation₂.map.{u} x₃)) :
  Eq.{u + 1} x₂ x₃
```

## c=203549 FirstOrder.Language.Theory.exists_large_model_of_infinite_model  [theorem; Mathlib.ModelTheory.Satisfiability]  L2 alpha n=434 spans=35/10
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : FirstOrder.Language.{u, v}} (x₁ : FirstOrder.Language.Theory.{u, v} x₀) (x₂ : Cardinal.{w})
  (x₃ : Type w') [FirstOrder.Language.Structure.{u, v, w'} x₀ x₃]
  [FirstOrder.Language.Theory.Model.{u, v, w'} x₃ x₁] [Infinite.{w' + 1} x₃] :
  ∃ (x₄ : FirstOrder.Language.Theory.ModelType.{u, v, max u v w} x₁),
    LE.le.{max (max (u + 1) (v + 1)) (w + 1)} (Cardinal.lift.{max u v w, w} x₂)
      (Cardinal.mk.{max (max u v) w} ↑x₄)
```

## c=189655 Fin.sum_neg_one_pow_eq_zero  [theorem; Mathlib.Algebra.BigOperators.Fin]  L2 alpha n=556 spans=99/23
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'alpha']]
```
{x₀ : Type u_3} [AddCommGroup.{u_3} x₀] {x₁ : ℕ}
  (x₂ : Fin (HAdd.hAdd.{0, 0, 0} x₁ 2) → x₀) (x₃ : Fin (HAdd.hAdd.{0, 0, 0} x₁ 1) → x₀)
  (h₀ : Eq.{u_3 + 1} (x₂ 0) (x₃ 0))
  (h₁ :
    ∀ (x₄ : Fin x₁),
      Eq.{u_3 + 1} (x₂ (Fin.castSucc (Fin.succ x₄)))
        (HAdd.hAdd.{u_3, u_3, u_3} (x₃ (Fin.castSucc x₄)) (x₃ (Fin.succ x₄))))
  (h₂ : Eq.{u_3 + 1} (x₂ (Fin.last (HAdd.hAdd.{0, 0, 0} x₁ 1))) (x₃ (Fin.last x₁))) :
  Eq.{u_3 + 1}
    (∑ x₅ : Fin (HAdd.hAdd.{0, 0, 0} x₁ 2),
      HSMul.hSMul.{0, u_3, u_3} (HPow.hPow.{0, 0, 0} (-1) ↑x₅) (x₂ x₅))
    0
```

## c=233405 Int.alternating_sum_range_choose  [theorem; Mathlib.Data.Nat.Choose.Sum]  L2 alpha n=181 spans=32/9
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'alpha']]
```
{x₀ : ℕ} :
  Eq.{1}
    (∑ x₁ ∈ Finset.range (HAdd.hAdd.{0, 0, 0} x₀ 1),
      HMul.hMul.{0, 0, 0} (HPow.hPow.{0, 0, 0} (-1) x₁) ↑(Nat.choose x₀ x₁))
    (ite.{1} (Eq.{1} x₀ 0) 1 0)
```

## c=361291 MeasureTheory.lpNorm_mul_natCast  [theorem; Mathlib.MeasureTheory.Function.LpSeminorm.LpNorm]  L2 alpha n=385 spans=47/12
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'alpha']]
```
{x₀ : Type u_1} {x₁ : MeasurableSpace.{u_1} x₀}
  {x₂ : Type u_3} [NormedField.{u_3} x₂] [NormedSpace.{0, u_3} ℝ x₂] (x₃ : x₀ → x₂) (x₄ : ℕ)
  (x₅ : ℝ≥0∞) (x₆ : MeasureTheory.Measure.{u_1} x₀) :
  Eq.{1}
    (MeasureTheory.lpNorm.{u_1, u_3} (HMul.hMul.{max u_1 u_3, max u_1 u_3, max u_1 u_3} x₃ ↑x₄) x₅
      x₆)
    (HMul.hMul.{0, 0, 0} (MeasureTheory.lpNorm.{u_1, u_3} x₃ x₅ x₆) ↑x₄)
```

## c=408798 Ordinal.nfpFamily_monotone  [theorem; Mathlib.SetTheory.Ordinal.FixedPoint]  L2 alpha n=187 spans=25/6
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type u_1} {x₁ : x₀ → Ordinal.{u} → Ordinal.{u}}
  [Small.{u, u_1} x₀] (h₀ : ∀ (x₂ : x₀), Monotone.{u + 1, u + 1} (x₁ x₂)) :
  Monotone.{u + 1, u + 1} (Ordinal.nfpFamily.{u, u_1} x₁)
```

## c=351369 MeasureTheory.AEEqFun.comp_mk  [theorem; Mathlib.MeasureTheory.Function.AEEqFun]  L2 alpha n=586 spans=56/12
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [MeasurableSpace.{u_1} x₀] {x₃ : MeasureTheory.Measure.{u_1} x₀} [TopologicalSpace.{u_2} x₁]
  [TopologicalSpace.{u_3} x₂] (x₄ : x₁ → x₂) (h₀ : Continuous.{u_2, u_3} x₄) (x₅ : x₀ → x₁)
  (h₁ : MeasureTheory.AEStronglyMeasurable.{u_1, u_2} x₅ x₃) :
  Eq.{max (u_1 + 1) (u_3 + 1)}
    (MeasureTheory.AEEqFun.comp.{u_1, u_2, u_3} x₄ h₀ (MeasureTheory.AEEqFun.mk.{u_1, u_2} x₅ h₁))
    (MeasureTheory.AEEqFun.mk.{u_1, u_3} (Function.comp.{u_1 + 1, u_2 + 1, u_3 + 1} x₄ x₅)
      (Continuous.comp_aestronglyMeasurable.{u_1, u_2, u_3} h₀ h₁))
```

## c=408577 Ordinal.lift_type_eq  [theorem; Mathlib.SetTheory.Ordinal.Basic]  L2 alpha n=329 spans=39/10
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'alpha']]
```
{x₀ : Type u} {x₁ : Type v} {x₂ : x₀ → x₀ → Prop}
  {x₃ : x₁ → x₁ → Prop} [IsWellOrder.{u} x₀ x₂] [IsWellOrder.{v} x₁ x₃] :
  Eq.{max (max (u + 2) (v + 2)) (w + 2)} (Ordinal.lift.{max v w, u} (Ordinal.type.{u} x₂))
      (Ordinal.lift.{max u w, v} (Ordinal.type.{v} x₃)) ↔
    Nonempty.{max (v + 1) (u + 1)} (RelIso.{u, v} x₂ x₃)
```

## c=93724 CategoryTheory.Limits.Types.hasLimit_iff_small_sections  [theorem; Mathlib.CategoryTheory.Limits.Types.Limits]  L2 alpha n=238 spans=20/6
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type v}
  [CategoryTheory.Category.{w, v} x₀] (x₁ : CategoryTheory.Functor.{w, u, v, u + 1} x₀ (Type u)) :
  CategoryTheory.Limits.HasLimit.{w, v, u, u + 1} x₁ ↔
    Small.{u, max u v} ↑(CategoryTheory.Functor.sections.{w, u, v} x₁)
```

## c=81222 CategoryTheory.GrothendieckTopology.ofArrows_mem_iff_isLocallySurjective_cofanIsColimitDesc_shrinkYoneda_map  [theorem; Mathlib.CategoryTheory.Sites.LocallySurjective]  L2 alpha n=1233 spans=85/21
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type u} [CategoryTheory.Category.{v, u} x₀]
  (x₁ : CategoryTheory.GrothendieckTopology.{v, u} x₀) [CategoryTheory.LocallySmall.{w, v, u} x₀]
  {x₂ : x₀} {x₃ : Type u_2} [Small.{w, u_2} x₃] {x₄ : x₃ → x₀}
  (x₅ : (x₆ : x₃) → Quiver.Hom.{v, u} (x₄ x₆) x₂)
  {x₇ :
    CategoryTheory.Limits.Cofan.{u_2, max u w, max (max (w + 1) u) v} (C :=
      CategoryTheory.Functor.{v, w, u, w + 1} (Opposite.{u + 1} x₀) (Type w)) fun (x₈ : x₃) ↦
      CategoryTheory.Functor.obj.{v, max w u, u, max (max (w + 1) u) v}
        CategoryTheory.shrinkYoneda.{w, v, u} (x₄ x₈)}
  (x₉ : CategoryTheory.Limits.IsColimit.{u_2, max u w, u_2, max (max u v) (w + 1)} x₇) :
  Membership.mem.{max u v, max u v} (x₁ x₂) (CategoryTheory.Sieve.ofArrows.{v, u, u_2} x₄ x₅) ↔
    CategoryTheory.Presheaf.IsLocallySurjective.{v, u, w, w + 1, w, w} x₁ (FA := TypeCat.Fun.{w, w})
      (G :=
      CategoryTheory.Functor.obj.{v, max w u, u, max (max (w + 1) u) v}
        CategoryTheory.shrinkYoneda.{w, v, u} x₂)
      (CategoryTheory.Limits.Cofan.IsColimit.desc.{u_2, max u w, max (max u v) (w + 1)} x₉
        fun (x₁₀ : x₃) ↦
        CategoryTheory.Functor.map.{v, max w u, u, max (max (w + 1) u) v}
          CategoryTheory.shrinkYoneda.{w, v, u} (x₅ x₁₀))
```

## c=71156 CategoryTheory.FinallySmall.preservesColimitsOfShape_of_isFiltered  [theorem; Mathlib.CategoryTheory.Filtered.FinallySmall]  L2 alpha n=520 spans=36/9
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
(x₀ : Type u) [CategoryTheory.Category.{v, u} x₀] [CategoryTheory.IsFiltered.{v, u} x₀]
  [CategoryTheory.LocallySmall.{w, v, u} x₀] [CategoryTheory.FinallySmall.{w, v, u} x₀]
  {x₁ : Type u_1} {x₂ : Type u_2} [CategoryTheory.Category.{v_1, u_1} x₁]
  [CategoryTheory.Category.{v_2, u_2} x₂] (x₃ : CategoryTheory.Functor.{v_1, v_2, u_1, u_2} x₁ x₂)
  [CategoryTheory.Limits.PreservesFilteredColimitsOfSize.{w, w, v_1, v_2, u_1, u_2} x₃] :
  CategoryTheory.Limits.PreservesColimitsOfShape.{v, u, v_1, v_2, u_1, u_2} x₀ x₃
```

## c=35479 AlgebraicGeometry.exists_map_eq_top  [theorem; Mathlib.AlgebraicGeometry.AffineTransitionLimit]  L2 defeq_inst n=1537 spans=102/31
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'defeq_inst']]
```
{x₀ : Type u} [CategoryTheory.Category.{u, u} x₀]
  (x₁ : CategoryTheory.Functor.{u, u, u, u + 1} x₀ AlgebraicGeometry.Scheme.{u})
  (x₂ : CategoryTheory.Limits.Cone.{u, u, u, u + 1} x₁)
  (x₃ : CategoryTheory.Limits.IsLimit.{u, u, u, u + 1} x₂) [CategoryTheory.IsCofiltered.{u, u} x₀]
  [∀ {x₄ x₅ : x₀} (x₆ : Quiver.Hom.{u, u} x₄ x₅),
      AlgebraicGeometry.IsAffineHom.{u} (CategoryTheory.Functor.map.{u, u, u, u + 1} x₁ x₆)]
  [∀ (x₇ : x₀), CompactSpace.{u} ↥(CategoryTheory.Functor.obj.{u, u, u, u + 1} x₁ x₇)] {x₈ : x₀}
  (x₉ : AlgebraicGeometry.Scheme.Opens.{u} (CategoryTheory.Functor.obj.{u, u, u, u + 1} x₁ x₈))
  (h₀ :
    Eq.{u + 1}
      (CategoryTheory.Functor.obj.{u, u, u, u}
        (TopologicalSpace.Opens.map.{u}
          (AlgebraicGeometry.PresheafedSpace.Hom.base.{u, u + 1, u}
            (AlgebraicGeometry.LocallyRingedSpace.Hom.toHom.{u}
              (AlgebraicGeometry.Scheme.Hom.toLRSHom'.{u}
                (CategoryTheory.NatTrans.app.{u, u, u, u + 1}
                  (CategoryTheory.Limits.Cone.π.{u, u, u, u + 1} x₂) x₈)))))
        x₉)
      Top.top.{u}) :
  ∃ (x₁₀ : x₀) (x₁₁ : Quiver.Hom.{u, u} x₁₀ x₈),
    Eq.{u + 1}
      (CategoryTheory.Functor.obj.{u, u, u, u}
        (TopologicalSpace.Opens.map.{u}
          (AlgebraicGeometry.PresheafedSpace.Hom.base.{u, u + 1, u}
            (AlgebraicGeometry.LocallyRingedSpace.Hom.toHom.{u}
              (AlgebraicGeometry.Scheme.Hom.toLRSHom'.{u}
                (CategoryTheory.Functor.map.{u, u, u, u + 1} x₁ x₁₁)))))
        x₉)
      Top.top.{u}
```

## c=714011 equivShrink_symm_div  [theorem; Mathlib.Algebra.Group.Shrink]  L2 alpha n=380 spans=45/12
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type u_2} [Small.{v, u_2} x₀] [Div.{u_2} x₀]
  (x₁ x₂ : Shrink.{v, u_2} x₀) :
  Eq.{u_2 + 1} ((Equiv.symm.{u_2 + 1, v + 1} (equivShrink.{v, u_2} x₀)) (HDiv.hDiv.{v, v, v} x₁ x₂))
    (HDiv.hDiv.{u_2, u_2, u_2} (α := x₀) (β := x₀)
      ((Equiv.symm.{u_2 + 1, v + 1} (equivShrink.{v, u_2} x₀)) x₁ : x₀)
      ((Equiv.symm.{u_2 + 1, v + 1} (equivShrink.{v, u_2} x₀)) x₂ : x₀))
```

## c=407954 Ordinal.blsub_eq_of_brange_eq  [theorem; Mathlib.SetTheory.Ordinal.Family]  L2 alpha n=781 spans=80/24
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'alpha']]
```
{x₀ : Ordinal.{u}} {x₁ : Ordinal.{v}}
  {x₂ : (x₃ : Ordinal.{u}) → LT.lt.{u + 1} x₃ x₀ → Ordinal.{max (max u v) w}}
  {x₄ : (x₅ : Ordinal.{v}) → LT.lt.{v + 1} x₅ x₁ → Ordinal.{max (max u v) w}}
  (h₀ :
    Eq.{(max (max u v) w) + 2} (α := Set.{(max (max u v) w) + 1} Ordinal.{max (max u v) w})
      (Set.ofPred.{(max (max u v) w) + 1} fun (x₆ : Ordinal.{max (max u v) w}) ↦
        ∃ (x₇ : Ordinal.{u}) (h₁ : LT.lt.{u + 1} x₇ x₀), Eq.{(max (max u v) w) + 2} (x₂ x₇ h₁) x₆)
      (Set.ofPred.{(max (max u v) w) + 1} fun (x₈ : Ordinal.{max (max u v) w}) ↦
        ∃ (x₉ : Ordinal.{v}) (h₂ : LT.lt.{v + 1} x₉ x₁),
          Eq.{(max (max u v) w) + 2} (x₄ x₉ h₂) x₈)) :
  Eq.{max (max (u + 2) (v + 2)) (w + 2)} (Ordinal.blsub.{u, max v w} x₀ x₂)
    (Ordinal.blsub.{v, max u w} x₁ x₄)
```

## c=76465 CategoryTheory.Functor.isAccessible_of_isCardinalAccessible  [theorem; Mathlib.CategoryTheory.Presentable.Basic]  L2 alpha n=356 spans=29/8
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type u₂} [CategoryTheory.Category.{v₂, u₂} x₁]
  (x₂ : CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ x₁) (x₃ : Cardinal.{w})
  [Fact (Cardinal.IsRegular.{w} x₃)]
  [CategoryTheory.Functor.IsCardinalAccessible.{w, v₁, v₂, u₁, u₂} x₂ x₃] :
  CategoryTheory.Functor.IsAccessible.{w, v₁, v₂, u₁, u₂} x₂
```

## c=130153 CategoryTheory.essentiallySmall_monoOver_iff_small_subobject  [theorem; Mathlib.CategoryTheory.Subobject.WellPowered]  L2 alpha n=217 spans=18/6
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v, u₁} x₀] (x₁ : x₀) :
  CategoryTheory.EssentiallySmall.{w, v, max u₁ v} (CategoryTheory.MonoOver.{v, u₁} x₁) ↔
    Small.{w, max u₁ v} (CategoryTheory.Subobject.{v, u₁} x₁)
```

## c=72602 CategoryTheory.Functor.Final.zigzag_of_eqvGen_colimitTypeRel  [theorem; Mathlib.CategoryTheory.Limits.Final]  L2 alpha n=994 spans=77/20
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'alpha']]
```
{x₀ : Type v}
  [CategoryTheory.Category.{v, v} x₀] {x₁ : Type u₁} [CategoryTheory.Category.{v, u₁} x₁]
  {x₂ : CategoryTheory.Functor.{v, v, v, u₁} x₀ x₁} {x₃ : x₁}
  {x₄ x₆ : (x₇ : x₀) × Quiver.Hom.{v, u₁} x₃ (CategoryTheory.Functor.obj.{v, v, v, u₁} x₂ x₇)}
  (h₀ :
    Relation.EqvGen.{v}
      (CategoryTheory.Functor.ColimitTypeRel.{v, v, v}
        (CategoryTheory.Functor.comp.{v, v, v, v, u₁, v + 1} x₂
          (CategoryTheory.Functor.obj.{v, max u₁ v, u₁, max u₁ (v + 1)}
            CategoryTheory.coyoneda.{v, u₁} (Opposite.op.{u₁ + 1} x₃))))
      x₄ x₆) :
  CategoryTheory.Zigzag.{v, v}
    (CategoryTheory.StructuredArrow.mk.{v, v, v, u₁}
      (Sigma.snd.{v, v} (β := fun (x_scmdb1 : x₀) ↦
        Quiver.Hom.{v, u₁} x₃ (CategoryTheory.Functor.obj.{v, v, v, u₁} x₂ x_scmdb1)) x₄))
    (CategoryTheory.StructuredArrow.mk.{v, v, v, u₁}
      (Sigma.snd.{v, v} (β := fun (x_scmdb1 : x₀) ↦
        Quiver.Hom.{v, u₁} x₃ (CategoryTheory.Functor.obj.{v, v, v, u₁} x₂ x_scmdb1)) x₆))
```

## c=344872 Matrix.eq_zero_of_forall_pow_sum_mul_pow_eq_zero  [theorem; Mathlib.LinearAlgebra.Vandermonde]  L2 alpha n=308 spans=51/11
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'alpha']]
```
{x₀ : Type u_1} [CommRing.{u_1} x₀] {x₁ : ℕ}
  [IsDomain.{u_1} x₀] {x₂ x₃ : Fin x₁ → x₀} (h₀ : Function.Injective.{1, u_1 + 1} x₂)
  (h₁ :
    ∀ (x₄ : Fin x₁),
      Eq.{u_1 + 1}
        (∑ x₅ : Fin x₁, HMul.hMul.{u_1, u_1, u_1} (x₃ x₅) (HPow.hPow.{u_1, 0, u_1} (x₂ x₅) ↑x₄))
        0) :
  Eq.{u_1 + 1} x₃ 0
```


# stmt|L3

## c=196093 Finset.mul_noncommProd_erase  [theorem; Mathlib.Data.Finset.NoncommProd]  L3 alpha n=1070 spans=142/31
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_3} {x₁ : Type u_4} [Monoid.{u_4} x₁]
  [DecidableEq.{u_3 + 1} x₀] (x₂ : Finset.{u_3} x₀) {x₃ : x₀} (h₀ : Membership.mem.{u_3, u_3} x₂ x₃)
  (x₄ : x₀ → x₁)
  (h₁ :
    Set.Pairwise.{u_3} (↑x₂ : Set.{u_3} x₀) (Function.onFun.{u_3 + 1, u_4 + 1, 1} Commute.{u_4} x₄))
  (h₂ :
    ∀ (x₅ : x₀),
      Membership.mem.{u_3, u_3} (↑(Finset.erase.{u_3} x₂ x₃) : Set.{u_3} x₀) x₅ →
        ∀ (x₆ : x₀),
          Membership.mem.{u_3, u_3} (↑(Finset.erase.{u_3} x₂ x₃) : Set.{u_3} x₀) x₆ →
            Ne.{u_3 + 1} x₅ x₆ → Function.onFun.{u_3 + 1, u_4 + 1, 1} Commute.{u_4} x₄ x₅ x₆ :=
    fun (x₇ : x₀) (h₆ : Membership.mem.{u_3, u_3} (↑(Finset.erase.{u_3} x₂ x₃) : Set.{u_3} x₀) x₇)
      (x₈ : x₀) (h₇ : Membership.mem.{u_3, u_3} (↑(Finset.erase.{u_3} x₂ x₃) : Set.{u_3} x₀) x₈)
      (h₈ : Ne.{u_3 + 1} x₇ x₈) ↦
    h₁ (Finset.mem_of_mem_erase.{u_3} h₆) (Finset.mem_of_mem_erase.{u_3} h₇) h₈) :
  Eq.{u_4 + 1}
    (HMul.hMul.{u_4, u_4, u_4} (x₄ x₃)
      (Finset.noncommProd.{u_3, u_4} (Finset.erase.{u_3} x₂ x₃) x₄ h₂))
    (Finset.noncommProd.{u_3, u_4} x₂ x₄ h₁)
```

## c=395311 NonUnitalSubsemiring.coe_toAddSubmonoid  [theorem; Mathlib.RingTheory.NonUnitalSubsemiring.Defs]  L3 alpha n=180 spans=23/6
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u} [NonUnitalNonAssocSemiring.{u} x₀]
  (x₁ : NonUnitalSubsemiring.{u} x₀) :
  Eq.{u + 1} (↑(NonUnitalSubsemiring.toAddSubmonoid.{u} x₁) : Set.{u} x₀) (↑x₁ : Set.{u} x₀)
```

## c=746911 totallyBounded_iff_ultrafilter  [theorem; Mathlib.Topology.UniformSpace.Cauchy]  L3 alpha n=218 spans=37/10
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u} [x₁ : UniformSpace.{u} x₀] {x₂ : Set.{u} x₀} :
  TotallyBounded.{u} x₂ ↔
    ∀ (x₃ : Ultrafilter.{u} x₀),
      LE.le.{u} (↑x₃ : Filter.{u} x₀) (Filter.principal.{u} x₂) → Cauchy.{u} (↑x₃ : Filter.{u} x₀)
```

## c=522838 SubMulAction.coe_mul  [theorem; Mathlib.GroupTheory.GroupAction.SubMulAction.Pointwise]  L3 alpha n=321 spans=47/11
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [Monoid.{u_1} x₀]
  [MulAction.{u_1, u_2} x₀ x₁] [Mul.{u_2} x₁] [IsScalarTower.{u_1, u_2, u_2} x₀ x₁ x₁]
  (x₂ x₃ : SubMulAction.{u_1, u_2} x₀ x₁) :
  Eq.{u_2 + 1} (↑(HMul.hMul.{u_2, u_2, u_2} x₂ x₃) : Set.{u_2} x₁)
    (HMul.hMul.{u_2, u_2, u_2} (↑x₂ : Set.{u_2} x₁) (↑x₃ : Set.{u_2} x₁))
```

## c=545239 Topology.RelCWComplex.injective_map_zero  [theorem; Mathlib.Topology.CWComplex.Classical.Basic]  L3 alpha n=373 spans=48/13
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} [x₁ : TopologicalSpace.{u_1} x₀]
  {x₂ : Set.{u_1} x₀} (x₃ : Set.{u_1} x₀) [Topology.RelCWComplex.{u_1} x₃ x₂] :
  Function.Injective.{u_1 + 1, u_1 + 1} (β := x₀)
    fun (x₄ : @Topology.RelCWComplex.cell.{u_1} _ x₁ x₃ x₂ _ (0 : ℕ)) ↦
    (↑(Topology.RelCWComplex.map.{u_1} (C := x₃) (D := x₂) (0 : ℕ) x₄) : (Fin (0 : ℕ) → ℝ) → x₀)
      Matrix.vecEmpty.{0}
```

## c=239337 IntermediateField.adjoin_rank_le_of_isAlgebraic_left  [theorem; Mathlib.FieldTheory.IntermediateField.Adjoin.Basic]  L3 alpha n=465 spans=61/14
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1}
  [Field.{u_1} x₀] (x₁ : Type u_2) [Field.{u_2} x₁] [Algebra.{u_1, u_2} x₀ x₁] {x₂ : Type u_3}
  [Field.{u_3} x₂] [Algebra.{u_1, u_3} x₀ x₂] [Algebra.{u_2, u_3} x₁ x₂]
  [IsScalarTower.{u_1, u_2, u_3} x₀ x₁ x₂] (x₃ : IntermediateField.{u_1, u_3} x₀ x₂)
  [h₀ : Algebra.IsAlgebraic.{u_1, u_2} x₀ x₁] :
  LE.le.{u_3 + 1}
    (Module.rank.{u_2, u_3} x₁ ↥(IntermediateField.adjoin.{u_2, u_3} x₁ (↑x₃ : Set.{u_3} x₂)))
    (Module.rank.{u_1, u_3} x₀ ↥x₃)
```

## c=174988 EReal.coe_sub_bot  [theorem; Mathlib.Data.EReal.Operations]  L3 alpha n=77 spans=11/6
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
(x₀ : ℝ) : Eq.{1} (HSub.hSub.{0, 0, 0} (↑x₀ : EReal) Bot.bot.{0}) Top.top.{0}
```

## c=718597 hasDerivAt_zero  [theorem; Mathlib.Analysis.Calculus.Deriv.Basic]  L3 alpha n=175 spans=25/4
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u} [NontriviallyNormedField.{u} x₀] {x₁ : Type v}
  [NormedAddCommGroup.{v} x₁] [NormedSpace.{u, v} x₀ x₁] (x₂ : x₀) :
  HasDerivAt.{u, v} (0 : x₀ → x₁) (0 : x₁) x₂
```

## c=217590 HahnSeries.single_zero_one  [theorem; Mathlib.RingTheory.HahnSeries.Multiplication]  L3 alpha n=265 spans=36/8
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_3} [Zero.{u_1} x₀]
  [PartialOrder.{u_1} x₀] [Zero.{u_3} x₁] [One.{u_3} x₁] :
  Eq.{max (u_1 + 1) (u_3 + 1)}
    ((HahnSeries.single.{u_1, u_3} (0 : x₀) : x₁ → HahnSeries.{u_1, u_3} x₀ x₁) (1 : x₁))
    (1 : HahnSeries.{u_1, u_3} x₀ x₁)
```

## c=742960 smoothSheaf.eval_germ  [theorem; Mathlib.Geometry.Manifold.Sheaf.Smooth]  L3 alpha_norm n=1961 spans=180/38
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha_norm']]
```
{x₀ : Type u_1}
  [NontriviallyNormedField.{u_1} x₀] {x₁ : Type u_2} [NormedAddCommGroup.{u_2} x₁]
  [NormedSpace.{u_1, u_2} x₀ x₁] {x₂ : Type u_3} [TopologicalSpace.{u_3} x₂]
  {x₃ : ModelWithCorners.{u_1, u_2, u_3} x₀ x₁ x₂} {x₄ : Type u_4} [NormedAddCommGroup.{u_4} x₄]
  [NormedSpace.{u_1, u_4} x₀ x₄] {x₅ : Type u_5} [TopologicalSpace.{u_5} x₅]
  {x₆ : ModelWithCorners.{u_1, u_4, u_5} x₀ x₄ x₅} {x₇ : Type u} [TopologicalSpace.{u} x₇]
  [ChartedSpace.{u_3, u} x₂ x₇] {x₈ : Type u} [TopologicalSpace.{u} x₈]
  [ChartedSpace.{u_5, u} x₅ x₈] (x₉ : TopologicalSpace.Opens.{u} x₇) (x₁₀ : x₇)
  (h₀ : Membership.mem.{u, u} x₉ x₁₀)
  (x₁₁ :
    CategoryTheory.Functor.obj.{u, u, u, u + 1}
      (TopCat.Sheaf.presheaf.{u, u, u + 1} (smoothSheaf.{u, u_1, u_2, u_3, u_4, u_5} x₃ x₆ x₇ x₈))
      (Opposite.op.{u + 1} x₉)) :
  Eq.{u + 1}
    (smoothSheaf.eval.{u, u_1, u_2, u_3, u_4, u_5} x₃ x₆ x₈ x₁₀
      ((CategoryTheory.ConcreteCategory.hom.{u, u, u + 1, u} (FC := TypeCat.Fun.{u, u})
            (TopCat.Presheaf.germ.{u, u + 1}
              (TopCat.Sheaf.presheaf.{u, u, u + 1}
                (smoothSheaf.{u, u_1, u_2, u_3, u_4, u_5} x₃ x₆ x₇ x₈))
              x₉ x₁₀ h₀) :
          (fun (x_scmdb0 : Type u) ↦ x_scmdb0)
              (CategoryTheory.Functor.obj.{u, u, u, u + 1}
                (TopCat.Sheaf.presheaf.{u, u, u + 1}
                  (smoothSheaf.{u, u_1, u_2, u_3, u_4, u_5} x₃ x₆ x₇ x₈))
                (Opposite.op.{u + 1} x₉)) →
            (fun (x_scmdb0 : Type u) ↦ x_scmdb0)
              (TopCat.Presheaf.stalk.{u, u + 1}
                (TopCat.Sheaf.presheaf.{u, u, u + 1}
                  (smoothSheaf.{u, u_1, u_2, u_3, u_4, u_5} x₃ x₆ x₇ x₈))
                x₁₀))
        x₁₁))
    ((↑x₁₁ :
        (x_scmdb2 : ↥(Opposite.unop.{u + 1} (Opposite.op.{u + 1} x₉))) →
          (fun (x_scmdb4 : (↑(TopCat.of.{u} x₇) : Type u)) ↦ x₈)
            (↑x_scmdb2 : (↑(TopCat.of.{u} x₇) : Type u)))
      (Subtype.mk.{u + 1} x₁₀ h₀))
```

## c=412063 PNat.dvd_iff  [theorem; Mathlib.Data.PNat.Basic]  L3 alpha n=66 spans=16/6
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'alpha']]
```
{x₀ x₁ : ℕ+} : Dvd.dvd.{0} x₀ x₁ ↔ Dvd.dvd.{0} (↑x₀ : ℕ) (↑x₁ : ℕ)
```

## c=710116 contMDiff_neg_sphere  [theorem; Mathlib.Geometry.Manifold.Instances.Sphere]  L3 defeq_inst n=488 spans=70/26
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'defeq_inst']]
```
{x₀ : Type u_1} [NormedAddCommGroup.{u_1} x₀]
  [InnerProductSpace.{0, u_1} ℝ x₀] {x₁ : WithTop.{0} ℕ∞} {x₂ : ℕ}
  [Fact (Eq.{1} (Module.finrank.{0, u_1} ℝ x₀) (HAdd.hAdd.{0, 0, 0} x₂ (1 : ℕ)))] :
  ContMDiff.{0, 0, 0, u_1, 0, 0, u_1} (E := EuclideanSpace.{0, 0} ℝ (Fin x₂)) (𝓡 x₂) (E' :=
    EuclideanSpace.{0, 0} ℝ (Fin x₂)) (𝓡 x₂) (M' :=
    (↑(Metric.sphere.{u_1} (0 : x₀) (1 : ℝ)) : Type u_1)) x₁
    fun (x₃ : (↑(Metric.sphere.{u_1} (0 : x₀) (1 : ℝ)) : Type u_1)) ↦ Neg.neg.{u_1} x₃
```

## c=399133 NumberField.abs_discr_rpow_ge_of_isTotallyComplex  [theorem; Mathlib.NumberTheory.NumberField.Discriminant.Basic]  L3 alpha n=619 spans=75/37
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
(x₀ : Type u_1) [Field.{u_1} x₀]
  [NumberField.{u_1} x₀] [NumberField.IsTotallyComplex.{u_1} x₀] :
  LE.le.{0}
    (HDiv.hDiv.{0, 0, 0}
      (HPow.hPow.{0, 0, 0} (α := ℝ) (↑(Module.finrank.{0, u_1} ℚ x₀) : ℝ) (2 : ℕ))
      (HMul.hMul.{0, 0, 0} (HDiv.hDiv.{0, 0, 0} (4 : ℝ) Real.pi)
        (HPow.hPow.{0, 0, 0} (α := ℝ) (↑(Nat.factorial (Module.finrank.{0, u_1} ℚ x₀)) : ℝ)
          (HMul.hMul.{0, 0, 0} (2 : ℝ) (Inv.inv.{0} (↑(Module.finrank.{0, u_1} ℚ x₀) : ℝ))))))
    (HPow.hPow.{0, 0, 0} (α := ℝ) (β := ℝ) (↑(abs.{0} (NumberField.discr.{u_1} x₀)) : ℝ)
      (Inv.inv.{0} (↑(Module.finrank.{0, u_1} ℚ x₀) : ℝ)))
```

## c=362865 MeasureTheory.tilted_zero_measure  [theorem; Mathlib.MeasureTheory.Measure.Tilted]  L3 alpha n=198 spans=23/6
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} {x₁ : MeasurableSpace.{u_1} x₀}
  (x₂ : x₀ → ℝ) :
  Eq.{u_1 + 1} (MeasureTheory.Measure.tilted.{u_1} (0 : MeasureTheory.Measure.{u_1} x₀) x₂)
    (0 : MeasureTheory.Measure.{u_1} x₀)
```

## c=670198 _private.Mathlib.NumberTheory.Padics.Hensel.0.newton_seq_norm_tendsto_zero  [theorem; Mathlib.NumberTheory.Padics.Hensel]  L3 alpha n=1079 spans=149/64
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : ℕ} [Fact (Nat.Prime x₀)] {x₁ : Type u_1}
  [CommSemiring.{u_1} x₁] [Algebra.{u_1, 0} x₁ ℤ_[x₀]] {x₂ : Polynomial.{u_1} x₁} {x₃ : ℤ_[x₀]}
  (h₀ :
    LT.lt.{0}
      (Norm.norm.{0} (E := ℤ_[x₀])
        (((Polynomial.aeval.{u_1, 0} x₃ : AlgHom.{u_1, u_1, 0} x₁ (Polynomial.{u_1} x₁) ℤ_[x₀]) :
              Polynomial.{u_1} x₁ → ℤ_[x₀])
            x₂ :
          ℤ_[x₀]))
      (HPow.hPow.{0, 0, 0}
        (Norm.norm.{0} (E := ℤ_[x₀])
          (((Polynomial.aeval.{u_1, 0} x₃ : AlgHom.{u_1, u_1, 0} x₁ (Polynomial.{u_1} x₁) ℤ_[x₀]) :
                Polynomial.{u_1} x₁ → ℤ_[x₀])
              ((Polynomial.derivative.{u_1} : Polynomial.{u_1} x₁ → Polynomial.{u_1} x₁) x₂) :
            ℤ_[x₀]))
        (2 : ℕ))) :
  Filter.Tendsto.{0, 0}
    (fun (x₄ : ℕ) ↦
      Norm.norm.{0} (E := ℤ_[x₀])
        (((Polynomial.aeval.{u_1, 0} ((↑(newton_cau_seq.{u_1} h₀) : ℕ → ℤ_[x₀]) x₄) :
                AlgHom.{u_1, u_1, 0} x₁ (Polynomial.{u_1} x₁) ℤ_[x₀]) :
              Polynomial.{u_1} x₁ → ℤ_[x₀])
            x₂ :
          ℤ_[x₀]))
    Filter.atTop.{0} (nhds.{0} (0 : ℝ))
```

## c=360246 MeasureTheory.integrableAtFilter_zero  [theorem; Mathlib.MeasureTheory.Integral.IntegrableOn]  L3 alpha n=226 spans=27/5
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_5}
  {x₂ : MeasurableSpace.{u_1} x₀} [NormedAddCommGroup.{u_5} x₁]
  {x₃ : MeasureTheory.Measure.{u_1} x₀} {x₄ : Filter.{u_1} x₀} :
  MeasureTheory.IntegrableAtFilter.{u_1, u_5} (0 : x₀ → x₁) x₄ x₃
```

## c=421131 Polynomial.aeval_natCast  [theorem; Mathlib.Algebra.Polynomial.AlgebraMap]  L3 alpha_norm n=249 spans=39/8
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha_norm']]
```
{x₀ : Type u} {x₁ : Type z} [CommSemiring.{u} x₀] [Semiring.{z} x₁]
  [Algebra.{u, z} x₀ x₁] (x₂ : x₁) (x₃ : ℕ) :
  Eq.{z + 1} (α := x₁)
    ((Polynomial.aeval.{u, z} x₂ : Polynomial.{u} x₀ → x₁) (↑x₃ : Polynomial.{u} x₀) : x₁)
    ((↑x₃ : x₁) : x₁)
```

## c=716549 fourier_gaussian_innerProductSpace'  [theorem; Mathlib.Analysis.SpecialFunctions.Gaussian.FourierTransform]  L3 alpha n=1088 spans=128/55
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : ℂ} {x₁ : Type u_1} [NormedAddCommGroup.{u_1} x₁]
  [InnerProductSpace.{0, u_1} ℝ x₁] [FiniteDimensional.{0, u_1} ℝ x₁] [MeasurableSpace.{u_1} x₁]
  [BorelSpace.{u_1} x₁] (h₀ : LT.lt.{0} (0 : ℝ) (Complex.re x₀)) (x₂ x₃ : x₁) :
  Eq.{1}
    (FourierTransform.fourier.{u_1, u_1} (E := x₁ → ℂ)
      (fun (x₄ : x₁) ↦
        cexp
          (HAdd.hAdd.{0, 0, 0}
            (HMul.hMul.{0, 0, 0} (Neg.neg.{0} x₀)
              (HPow.hPow.{0, 0, 0} (↑(Norm.norm.{u_1} x₄) : ℂ) (2 : ℕ)))
            (HMul.hMul.{0, 0, 0}
              (HMul.hMul.{0, 0, 0} (HMul.hMul.{0, 0, 0} (2 : ℂ) (↑π : ℂ)) Complex.I)
              (↑(Inner.inner.{0, u_1} ℝ x₂ x₄) : ℂ))))
      x₃)
    (HMul.hMul.{0, 0, 0}
      (HPow.hPow.{0, 0, 0} (HDiv.hDiv.{0, 0, 0} (↑π : ℂ) x₀)
        (HDiv.hDiv.{0, 0, 0} (↑(Module.finrank.{0, u_1} ℝ x₁) : ℂ) (2 : ℂ)))
      (cexp
        (HDiv.hDiv.{0, 0, 0}
          (HMul.hMul.{0, 0, 0} (Neg.neg.{0} (HPow.hPow.{0, 0, 0} (↑π : ℂ) (2 : ℕ)))
            (HPow.hPow.{0, 0, 0} (↑(Norm.norm.{u_1} (HSub.hSub.{u_1, u_1, u_1} x₂ x₃)) : ℂ)
              (2 : ℕ)))
          x₀)))
```

## c=153647 ContinuousAffineEquiv.coe_toEquiv  [theorem; Mathlib.Topology.Algebra.ContinuousAffineEquiv]  L3 alpha n=585 spans=70/13
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  {x₂ : Type u_3} {x₃ : Type u_6} {x₄ : Type u_7} [Ring.{u_1} x₀] [AddCommGroup.{u_6} x₃]
  [Module.{u_1, u_6} x₀ x₃] [AddTorsor.{u_6, u_2} x₃ x₁] [TopologicalSpace.{u_2} x₁]
  [AddCommGroup.{u_7} x₄] [Module.{u_1, u_7} x₀ x₄] [AddTorsor.{u_7, u_3} x₄ x₂]
  [TopologicalSpace.{u_3} x₂] (x₅ : ContinuousAffineEquiv.{u_1, u_2, u_3, u_6, u_7} x₀ x₁ x₂) :
  Eq.{max (u_2 + 1) (u_3 + 1)} (α := x₁ → x₂)
    (⇑(AffineEquiv.toEquiv.{u_1, u_2, u_3, u_6, u_7}
          (↑x₅ : AffineEquiv.{u_1, u_2, u_3, u_6, u_7} x₀ x₁ x₂)) :
      x₁ → x₂)
    (⇑x₅ : x₁ → x₂)
```

## c=526584 SubgroupClass.coe_div  [theorem; Mathlib.Algebra.Group.Subgroup.Defs]  L3 alpha n=247 spans=37/6
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'alpha']]
```
{x₀ : Type u_1} [Group.{u_1} x₀] {x₁ : Type u_4} {x₂ : x₁}
  [SetLike.{u_4, u_1} x₁ x₀] [SubgroupClass.{u_4, u_1} x₁ x₀] (x₃ x₅ : ↥x₂) :
  Eq.{u_1 + 1} (↑(HDiv.hDiv.{u_1, u_1, u_1} x₃ x₅) : x₀)
    (HDiv.hDiv.{u_1, u_1, u_1} (↑x₃ : x₀) (↑x₅ : x₀))
```

## c=318424 LinearMap.restrict_comp  [theorem; Mathlib.Algebra.Module.Submodule.LinearMap]  L3 defeq_inst n=1438 spans=184/38
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'defeq_inst']]
```
{x₀ : Type u_1} {x₁ : Type u_3}
  {x₂ : Type u_4} {x₃ : Type u_5} {x₄ : Type u_7} {x₅ : Type u_8} [Semiring.{u_1} x₀]
  [Semiring.{u_3} x₁] [Semiring.{u_4} x₂] [AddCommMonoid.{u_5} x₃] [AddCommMonoid.{u_7} x₄]
  [AddCommMonoid.{u_8} x₅] [Module.{u_1, u_5} x₀ x₃] [Module.{u_3, u_7} x₁ x₄]
  [Module.{u_4, u_8} x₂ x₅] {x₆ : RingHom.{u_1, u_3} x₀ x₁} {x₇ : RingHom.{u_3, u_4} x₁ x₂}
  {x₈ : RingHom.{u_1, u_4} x₀ x₂} [RingHomCompTriple.{u_1, u_3, u_4} x₆ x₇ x₈]
  {x₉ : Submodule.{u_1, u_5} x₀ x₃} {x₁₀ : Submodule.{u_3, u_7} x₁ x₄}
  {x₁₁ : Submodule.{u_4, u_8} x₂ x₅} {x₁₂ : LinearMap.{u_1, u_3, u_5, u_7} x₆ x₃ x₄}
  {x₁₃ : LinearMap.{u_3, u_4, u_7, u_8} x₇ x₄ x₅}
  (h₀ : Set.MapsTo.{u_5, u_7} (⇑x₁₂ : x₃ → x₄) (↑x₉ : Set.{u_5} x₃) (↑x₁₀ : Set.{u_7} x₄))
  (h₁ : Set.MapsTo.{u_7, u_8} (⇑x₁₃ : x₄ → x₅) (↑x₁₀ : Set.{u_7} x₄) (↑x₁₁ : Set.{u_8} x₅))
  (h₂ :
    Set.MapsTo.{u_5, u_8} (⇑(LinearMap.comp.{u_1, u_3, u_4, u_5, u_7, u_8} x₁₃ x₁₂) : x₃ → x₅)
      (↑x₉ : Set.{u_5} x₃) (↑x₁₁ : Set.{u_8} x₅) :=
    Set.MapsTo.comp.{u_5, u_7, u_8} (s := (↑x₉ : Set.{u_5} x₃)) (t := (↑x₁₀ : Set.{u_7} x₄)) (p :=
      (↑x₁₁ : Set.{u_8} x₅)) h₁ h₀) :
  Eq.{max (u_5 + 1) (u_8 + 1)}
    (LinearMap.restrict.{u_1, u_4, u_5, u_8} (LinearMap.comp.{u_1, u_3, u_4, u_5, u_7, u_8} x₁₃ x₁₂)
      h₂)
    (LinearMap.comp.{u_1, u_3, u_4, u_5, u_7, u_8} (LinearMap.restrict.{u_3, u_4, u_7, u_8} x₁₃ h₁)
      (LinearMap.restrict.{u_1, u_3, u_5, u_7} x₁₂ h₀))
```

## c=424428 Polynomial.rootsExpandPowToRoots_apply  [theorem; Mathlib.FieldTheory.Perfect]  L3 alpha n=856 spans=92/24
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} [CommRing.{u_1} x₀] [IsDomain.{u_1} x₀]
  (x₁ x₂ : ℕ) [ExpChar.{u_1} x₀ x₁] (x₃ : Polynomial.{u_1} x₀) [DecidableEq.{u_1 + 1} x₀]
  (x₄ :
    ↥(Multiset.toFinset.{u_1}
        (Polynomial.roots.{u_1}
          ((Polynomial.expand.{u_1} x₀ (HPow.hPow.{0, 0, 0} x₁ x₂) :
              Polynomial.{u_1} x₀ → Polynomial.{u_1} x₀)
            x₃)))) :
  Eq.{u_1 + 1}
    (↑((Polynomial.rootsExpandPowToRoots.{u_1} x₁ x₂ x₃ :
            ↥(Multiset.toFinset.{u_1}
                  (Polynomial.roots.{u_1}
                    ((Polynomial.expand.{u_1} x₀ (HPow.hPow.{0, 0, 0} x₁ x₂) :
                        Polynomial.{u_1} x₀ → Polynomial.{u_1} x₀)
                      x₃))) →
              ↥(Multiset.toFinset.{u_1} (Polynomial.roots.{u_1} x₃)))
          x₄) :
      x₀)
    (HPow.hPow.{u_1, 0, u_1} (↑x₄ : x₀) (HPow.hPow.{0, 0, 0} x₁ x₂))
```

## c=21062 Affine.Simplex.centroid_vsub_eq  [theorem; Mathlib.LinearAlgebra.AffineSpace.Simplex.Centroid]  L3 alpha n=575 spans=69/18
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [DivisionRing.{u_1} x₀] [AddCommGroup.{u_2} x₁] [Module.{u_1, u_2} x₀ x₁]
  [AddTorsor.{u_2, u_3} x₁ x₂] {x₃ : ℕ} [CharZero.{u_1} x₀]
  (x₄ : Affine.Simplex.{u_1, u_2, u_3} x₀ x₂ x₃) (x₅ : x₂) :
  Eq.{u_2 + 1} (VSub.vsub.{u_2, u_3} (Affine.Simplex.centroid.{u_1, u_2, u_3} x₄) x₅)
    (HSMul.hSMul.{u_1, u_2, u_2} (β := x₁)
      (Inv.inv.{u_1} (HAdd.hAdd.{u_1, u_1, u_1} (↑x₃ : x₀) (1 : x₀)))
      (∑ x₆ : Fin (HAdd.hAdd.{0, 0, 0} x₃ (1 : ℕ)),
        VSub.vsub.{u_2, u_3} (Affine.Simplex.points.{u_1, u_2, u_3} x₄ x₆) x₅))
```

## c=712248 differentiable_zero  [theorem; Mathlib.Analysis.Calculus.FDeriv.Const]  L3 alpha n=294 spans=36/8
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u_1} [NontriviallyNormedField.{u_1} x₀]
  {x₁ : Type u_2} [AddCommGroup.{u_2} x₁] [Module.{u_1, u_2} x₀ x₁] [TopologicalSpace.{u_2} x₁]
  {x₂ : Type u_3} [AddCommGroup.{u_3} x₂] [Module.{u_1, u_3} x₀ x₂] [TopologicalSpace.{u_3} x₂] :
  Differentiable.{u_1, u_2, u_3} x₀ (0 : x₁ → x₂)
```

## c=527636 Submodule.coe_span_eq_span_of_surjective  [theorem; Mathlib.Algebra.Algebra.Tower]  L3 alpha n=473 spans=67/15
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
(x₀ : Type u) (x₁ : Type w) {x₂ : Type v₁}
  [CommSemiring.{u} x₀] [Semiring.{w} x₁] [Algebra.{u, w} x₀ x₁] [AddCommMonoid.{v₁} x₂]
  [Module.{u, v₁} x₀ x₂] [Module.{w, v₁} x₁ x₂] [IsScalarTower.{u, w, v₁} x₀ x₁ x₂]
  (h₀ :
    Function.Surjective.{u + 1, w + 1} (α := x₀) (β := x₁)
      (⇑(Algebra.algebraMap.{u, w} x₀ x₁) : x₀ → x₁))
  (x₃ : Set.{v₁} x₂) :
  Eq.{v₁ + 1} (↑(Submodule.span.{w, v₁} x₁ x₃) : Set.{v₁} x₂)
    (↑(Submodule.span.{u, v₁} x₀ x₃) : Set.{v₁} x₂)
```


# stmt|L4

## c=311121 LieIdeal.map_toSubmodule  [theorem; Mathlib.Algebra.Lie.Ideal]  L4 alpha n=651 spans=71/19
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'mismatch'], [4, 'alpha']]
```
{x₀ : Type u} {x₁ : Type v} {x₂ : Type w₂} [CommRing.{u} x₀]
  [LieRing.{v} x₁] [LieRing.{w₂} x₂] [LieAlgebra.{u, w₂} x₀ x₂] [LieAlgebra.{u, v} x₀ x₁]
  (x₃ : LieHom.{u, v, w₂} x₀ x₁ x₂) (x₄ : LieIdeal.{u, v} x₀ x₁)
  (h₀ :
    Eq.{w₂ + 1} (SetLike.coe.{w₂, w₂} (LieIdeal.map.{u, v, w₂} x₃ x₄))
      (Set.image.{v, w₂}
        (DFunLike.coe.{max (v + 1) (w₂ + 1), v + 1, w₂ + 1} (β := fun (x_scmdb0 : x₁) ↦ x₂) x₃)
        (SetLike.coe.{v, v} x₄))) :
  Eq.{w₂ + 1} (LieSubmodule.toSubmodule.{u, w₂, w₂} (LieIdeal.map.{u, v, w₂} x₃ x₄))
    (Submodule.map.{u, u, v, w₂} (LieHom.toLinearMap.{u, v, w₂} x₃)
      (LieSubmodule.toSubmodule.{u, v, v} x₄))
```

## c=526590 SubgroupClass.coe_subtype  [theorem; Mathlib.Algebra.Group.Subgroup.Defs]  L4 alpha n=409 spans=47/9
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} [Group.{u_1} x₀] {x₁ : Type u_4} (x₂ : x₁)
  [SetLike.{u_4, u_1} x₁ x₀] [SubgroupClass.{u_4, u_1} x₁ x₀] :
  Eq.{u_1 + 1} (α := ↥x₂ → x₀)
    (DFunLike.coe.{u_1 + 1, u_1 + 1, u_1 + 1} (F := MonoidHom.{u_1, u_1} (↥x₂) x₀) (β :=
      fun (x_scmdb2 : ↥x₂) ↦ x₀) (SubgroupClass.subtype.{u_1, u_4} x₂))
    (Subtype.val.{u_1 + 1} (p := fun (x_scmdb1 : x₀) ↦ Membership.mem.{u_1, u_4} x₂ x_scmdb1))
```

## c=309893 LieAlgebra.IsKilling.coe_corootSpace_eq_span_singleton  [theorem; Mathlib.Algebra.Lie.Weights.Killing]  L4 defeq_inst n=774 spans=73/18
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'defeq_inst']]
```
{x₀ : Type u_2} {x₁ : Type u_3}
  [LieRing.{u_3} x₁] [Field.{u_2} x₀] [LieAlgebra.{u_2, u_3} x₀ x₁]
  [FiniteDimensional.{u_2, u_3} x₀ x₁] {x₂ : LieSubalgebra.{u_2, u_3} x₀ x₁}
  [LieSubalgebra.IsCartanSubalgebra.{u_2, u_3} x₂] [LieAlgebra.IsKilling.{u_2, u_3} x₀ x₁]
  [LieModule.IsTriangularizable.{u_2, u_3, u_3} x₀ (↥x₂) x₁] [CharZero.{u_2} x₀]
  (x₄ : LieModule.Weight.{u_2, u_3, u_3} x₀ (↥x₂) x₁) :
  Eq.{u_3 + 1} (α := Submodule.{u_2, u_3} x₀ ↥x₂)
    (LieSubmodule.toSubmodule.{u_2, u_3, u_3}
      (LieAlgebra.corootSpace.{u_2, u_3}
        (DFunLike.coe.{max (u_2 + 1) (u_3 + 1), u_3 + 1, u_2 + 1} (β := fun (x_scmdb1 : ↥x₂) ↦ x₀)
          x₄)))
    (Submodule.span.{u_2, u_3} x₀
      (Singleton.singleton.{u_3, u_3} (LieAlgebra.IsKilling.coroot.{u_2, u_3} x₄)))
```

## c=213643 GradedAlgHom.restrictScalars_coe_linearMap  [theorem; Mathlib.RingTheory.GradedAlgebra.AlgHom]  L4 alpha n=1296 spans=128/28
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1}
  {x₁ : Type u_6} {x₂ : Type u_7} {x₃ : Type u_10} [CommSemiring.{u_1} x₀] [Semiring.{u_6} x₁]
  [Semiring.{u_7} x₂] [Algebra.{u_1, u_6} x₀ x₁] [Algebra.{u_1, u_7} x₀ x₂]
  [DecidableEq.{u_10 + 1} x₃] [AddMonoid.{u_10} x₃] {x₄ : x₃ → Submodule.{u_1, u_6} x₀ x₁}
  {x₅ : x₃ → Submodule.{u_1, u_7} x₀ x₂} [GradedAlgebra.{u_10, u_1, u_6} x₄]
  [GradedAlgebra.{u_10, u_1, u_7} x₅] (x₆ : Type u_11) [CommSemiring.{u_11} x₆]
  [Algebra.{u_11, u_1} x₆ x₀] [Algebra.{u_11, u_6} x₆ x₁] [Algebra.{u_11, u_7} x₆ x₂]
  [IsScalarTower.{u_11, u_1, u_6} x₆ x₀ x₁] [IsScalarTower.{u_11, u_1, u_7} x₆ x₀ x₂]
  (x₇ : GradedAlgHom.{u_1, u_6, u_7, u_10} x₀ x₄ x₅) :
  Eq.{max (u_6 + 1) (u_7 + 1)} (α := LinearMap.{u_11, u_11, u_6, u_7} (RingHom.id.{u_11} x₆) x₁ x₂)
    (LinearMap.restrictScalars.{u_11, u_1, u_6, u_7} x₆
      (SemilinearMapClass.semilinearMap.{u_1, u_1, u_6, u_7, max u_6 u_7} x₇))
    (SemilinearMapClass.semilinearMap.{u_11, u_11, u_6, u_7, max u_6 u_7} (F :=
      GradedAlgHom.{u_11, u_6, u_7, u_10} x₆ (A := x₁) (B := x₂)
        (fun (x_scmdb0 : x₃) ↦ Submodule.restrictScalars.{u_11, u_1, u_6} x₆ (x₄ x_scmdb0))
        fun (x_scmdb1 : x₃) ↦ Submodule.restrictScalars.{u_11, u_1, u_7} x₆ (x₅ x_scmdb1))
      (GradedAlgHom.restrictScalars.{u_1, u_6, u_7, u_10, u_11} x₆ x₇))
```

## c=361379 MeasureTheory.measurableEquiv_range_coe_nat_of_infinite_of_countable  [theorem; Mathlib.MeasureTheory.Constructions.Polish.EmbeddingReal]  L4 alpha_norm n=246 spans=25/10
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha_norm']]
```
(x₀ : Type u_1)
  [MeasurableSpace.{u_1} x₀] [StandardBorelSpace.{u_1} x₀] [Infinite.{u_1 + 1} x₀]
  [Countable.{u_1 + 1} x₀] :
  Nonempty.{max 1 (u_1 + 1)}
    (MeasurableEquiv.{u_1, 0} x₀ (Set.Elem.{0} (α := ℝ) (Set.range.{0, 1} Nat.cast.{0})))
```

## c=199572 Finsupp.lcoeFun_apply  [theorem; Mathlib.LinearAlgebra.Finsupp.Pi]  L4 alpha_norm n=668 spans=64/12
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_5}
  [Semiring.{u_5} x₂] [AddCommMonoid.{u_2} x₁] [Module.{u_5, u_2} x₂ x₁]
  (x₃ : Finsupp.{u_1, u_2} x₀ x₁) :
  Eq.{max (u_1 + 1) (u_2 + 1)} (α := x₀ → x₁)
    (DFunLike.coe.{max (u_2 + 1) (u_1 + 1), max (u_2 + 1) (u_1 + 1), max (u_2 + 1) (u_1 + 1)} (F :=
        LinearMap.{u_5, u_5, max u_2 u_1, max u_1 u_2} (RingHom.id.{u_5} x₂)
          (Finsupp.{u_1, u_2} x₀ x₁) (x₀ → x₁))
        (β := fun (x_scmdb3 : Finsupp.{u_1, u_2} x₀ x₁) ↦ x₀ → x₁) Finsupp.lcoeFun.{u_1, u_2, u_5}
        x₃ :
      x₀ → x₁)
    (DFunLike.coe.{max (u_1 + 1) (u_2 + 1), u_1 + 1, u_2 + 1} (β := fun (x_scmdb5 : x₀) ↦ x₁) x₃ :
      x₀ → x₁)
```

## c=369879 ModuleCat.monoidalClosed_pre_app  [theorem; Mathlib.Algebra.Category.ModuleCat.Monoidal.Closed]  L4 defeq_inst n=608 spans=50/18
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'defeq_inst']]
```
{x₀ : Type u} [CommRing.{u} x₀] {x₁ x₂ : ModuleCat.{u, u} x₀}
  (x₃ : ModuleCat.{u, u} x₀) (x₄ : Quiver.Hom.{u, u + 1} x₂ x₁) :
  Eq.{u + 1}
    (CategoryTheory.NatTrans.app.{u, u, u + 1, u + 1}
      (CategoryTheory.MonoidalClosed.pre.{u, u + 1} x₄) x₃)
    (ModuleCat.ofHom.{u, u}
      (LinearEquiv.toLinearMap.{u, u, u, u}
          (LinearEquiv.symm.{u, u, u, u} ModuleCat.homLinearEquiv.{u, u, u}) ∘ₗ
        LinearMap.lcomp.{u, u, u, u, u} x₀ (ModuleCat.carrier.{u, u} x₃)
            (ModuleCat.Hom.hom.{u, u} x₄) ∘ₗ
          LinearEquiv.toLinearMap.{u, u, u, u} ModuleCat.homLinearEquiv.{u, u, u}))
```

## c=543230 TopologicalSpace.OpenNhds.le_def  [theorem; Mathlib.Topology.Category.TopCat.OpenNhds]  L4 alpha n=443 spans=46/14
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : TopCat.{u}} {x₁ : TopCat.carrier.{u} x₀}
  (x₂ x₃ : TopologicalSpace.OpenNhds.{u} x₁) :
  LE.le.{u} x₂ x₃ ↔
    LE.le.{u}
      (Subtype.val.{u + 1} (p :=
        fun (x_scmdb0 : TopologicalSpace.Opens.{u} (TopCat.carrier.{u} x₀)) ↦
        Membership.mem.{u, u} x_scmdb0 x₁) x₂)
      (Subtype.val.{u + 1} (p :=
        fun (x_scmdb0 : TopologicalSpace.Opens.{u} (TopCat.carrier.{u} x₀)) ↦
        Membership.mem.{u, u} x_scmdb0 x₁) x₃)
```

## c=407225 OrderRingIso.trans_toRingEquiv_aux  [theorem; Mathlib.Algebra.Order.Hom.Ring]  L4 alpha n=518 spans=59/17
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'alpha']]
```
{x₀ : Type u_2} {x₁ : Type u_3} {x₂ : Type u_4}
  [Mul.{u_2} x₀] [Add.{u_2} x₀] [LE.{u_2} x₀] [Mul.{u_3} x₁] [Add.{u_3} x₁] [LE.{u_3} x₁]
  [Mul.{u_4} x₂] [Add.{u_4} x₂] [LE.{u_4} x₂] (x₃ : OrderRingIso.{u_2, u_3} x₀ x₁)
  (x₄ : OrderRingIso.{u_3, u_4} x₁ x₂) :
  Eq.{max (u_2 + 1) (u_4 + 1)}
    (RingEquivClass.toRingEquiv.{max u_4 u_2, u_2, u_4} (OrderRingIso.trans.{u_2, u_3, u_4} x₃ x₄))
    (RingEquiv.trans.{u_2, u_3, u_4} (OrderRingIso.toRingEquiv.{u_2, u_3} x₃)
      (OrderRingIso.toRingEquiv.{u_3, u_4} x₄))
```

## c=443313 Rat.cast_ofNat  [theorem; Mathlib.Data.Rat.Cast.Defs]  L4 defeq_inst n=156 spans=21/7
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'defeq_inst']]
```
{x₀ : Type u_3} [DivisionRing.{u_3} x₀] (x₁ : ℕ) [Nat.AtLeastTwo x₁] :
  Eq.{u_3 + 1} (α := x₀) (Rat.cast.{u_3} (OfNat.ofNat.{0} x₁)) (OfNat.ofNat.{u_3} x₁)
```

## c=321621 List.Vector.tail_val  [theorem; Mathlib.Data.Vector.Basic]  L4 alpha n=475 spans=55/18
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} {x₁ : ℕ} :
  ∀ (x₂ : List.Vector.{u_1} x₀ (Nat.succ x₁)),
    Eq.{u_1 + 1}
      (Subtype.val.{u_1 + 1} (p := fun (x_scmdb0 : List.{u_1} x₀) ↦
        Eq.{1} (List.length.{u_1} x_scmdb0)
          (HSub.hSub.{0, 0, 0} (Nat.succ x₁) (OfNat.ofNat.{0} (nat_lit 1))))
        (List.Vector.tail.{u_1} x₂))
      (List.tail.{u_1}
        (Subtype.val.{u_1 + 1} (p := fun (x_scmdb1 : List.{u_1} x₀) ↦
          Eq.{1} (List.length.{u_1} x_scmdb1) (Nat.succ x₁)) x₂))
```

## c=253799 KaehlerDifferential.tensorKaehlerEquiv_left_inv  [theorem; Mathlib.RingTheory.Kaehler.TensorProduct]  L4 defeq_inst n=1351 spans=117/29
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'defeq_inst']]
```
(x₀ : Type u_1) (x₁ : Type u_2)
  (x₂ : Type u_3) (x₃ : Type u_4) [CommRing.{u_1} x₀] [CommRing.{u_2} x₁] [Algebra.{u_1, u_2} x₀ x₁]
  [CommRing.{u_3} x₂] [CommRing.{u_4} x₃] [Algebra.{u_1, u_3} x₀ x₂] [Algebra.{u_1, u_4} x₀ x₃]
  [Algebra.{u_3, u_4} x₂ x₃] [Algebra.{u_2, u_4} x₁ x₃] [IsScalarTower.{u_1, u_3, u_4} x₀ x₂ x₃]
  [IsScalarTower.{u_1, u_2, u_4} x₀ x₁ x₃] [Algebra.IsPushout.{u_2, u_1, u_3, u_4} x₀ x₁ x₂ x₃] :
  Eq.{max (u_2 + 1) (u_3 + 1)} (α :=
    LinearMap.{u_2, u_2, max u_2 u_3, max u_2 u_3} (RingHom.id.{u_2} x₁)
      (TensorProduct.{u_1, u_2, u_3} x₀ x₁ (KaehlerDifferential.{u_1, u_3} x₀ x₂))
      (TensorProduct.{u_1, u_2, u_3} x₀ x₁ (KaehlerDifferential.{u_1, u_3} x₀ x₂)))
    (@LinearMap.restrictScalars.{u_2, u_4, u_4, max u_2 u_3} x₁ _ _ _ _ _ _ _ _ _ _
        (KaehlerDifferential.moduleBaseChange'.{u_1, u_2, u_3, u_4} x₀ x₁ x₂ x₃) _
        (@Derivation.liftKaehlerDifferential.{u_2, u_4, max u_2 u_3} _ _ _ _ _ _ _ _
          (KaehlerDifferential.moduleBaseChange'.{u_1, u_2, u_3, u_4} x₀ x₁ x₂ x₃) _
          (KaehlerDifferential.derivationTensorProduct.{u_1, u_2, u_3, u_4} x₀ x₁ x₂ x₃)) ∘ₗ
      LinearMap.liftBaseChange.{u_1, u_3, u_4, u_2} x₁
        (LinearMap.restrictScalars.{u_1, u_3, u_3, u_4} x₀
          (KaehlerDifferential.map.{u_1, u_2, u_3, u_4} x₀ x₁ x₂ x₃)))
    LinearMap.id.{u_2, max u_2 u_3}
```

## c=523367 Subalgebra.centralizer_coe_map_includeRight_eq_center_tensorProduct  [theorem; Mathlib.Algebra.Algebra.Subalgebra.Centralizer]  L4 defeq_inst n=1463 spans=121/34
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'defeq_inst']]
```
(x₀ : Type u_1)
  [CommSemiring.{u_1} x₀] (x₁ : Type u_2) [Semiring.{u_2} x₁] [Algebra.{u_1, u_2} x₀ x₁]
  (x₂ : Type u_3) [Semiring.{u_3} x₂] [Algebra.{u_1, u_3} x₀ x₂] (x₃ : Subalgebra.{u_1, u_3} x₀ x₂)
  [Module.Free.{u_1, u_2} x₀ x₁] :
  Eq.{max (u_2 + 1) (u_3 + 1)} (α :=
    Subalgebra.{u_1, max u_2 u_3} x₀ (TensorProduct.{u_1, u_2, u_3} x₀ x₁ x₂))
    (Subalgebra.centralizer.{u_1, max u_2 u_3} x₀
        (SetLike.coe.{max u_2 u_3, max u_2 u_3} (A :=
          Subalgebra.{u_1, max u_2 u_3} x₀ (TensorProduct.{u_1, u_2, u_3} x₀ x₁ x₂))
          (Subalgebra.map.{u_1, u_3, max u_2 u_3} Algebra.TensorProduct.includeRight.{u_1, u_2, u_3}
            x₃)) :
      Subalgebra.{u_1, max u_2 u_3} x₀ (TensorProduct.{u_1, u_2, u_3} x₀ x₁ x₂))
    (AlgHom.range.{u_1, max u_2 u_3, max u_2 u_3} (A :=
        TensorProduct.{u_1, u_2, u_3} x₀ x₁
          ↥(Subalgebra.centralizer.{u_1, u_3} x₀ (SetLike.coe.{u_3, u_3} x₃)))
        (Algebra.TensorProduct.map.{u_1, u_1, u_2, u_3, u_2, u_3} (AlgHom.id.{u_1, u_2} x₀ x₁)
            (Subalgebra.val.{u_1, u_3}
              (Subalgebra.centralizer.{u_1, u_3} x₀ (SetLike.coe.{u_3, u_3} x₃))) :
          AlgHom.{u_1, max u_3 u_2, max u_3 u_2} x₀
            (TensorProduct.{u_1, u_2, u_3} x₀ x₁
              ↥(Subalgebra.centralizer.{u_1, u_3} x₀ (SetLike.coe.{u_3, u_3} x₃)))
            (TensorProduct.{u_1, u_2, u_3} x₀ x₁ x₂)) :
      Subalgebra.{u_1, max u_2 u_3} x₀ (TensorProduct.{u_1, u_2, u_3} x₀ x₁ x₂))
```

## c=346901 Matrix.subsemigroupCenter_eq_scalar_map  [theorem; Mathlib.Data.Matrix.Basis]  L4 defeq_inst n=622 spans=55/17
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'defeq_inst']]
```
{x₀ : Type u_3} {x₁ : Type u_7}
  [DecidableEq.{u_3 + 1} x₀] [Fintype.{u_3} x₀] [Semiring.{u_7} x₁] :
  Eq.{max (u_3 + 1) (u_7 + 1)} (α := Subsemigroup.{max u_7 u_3} (Matrix.{u_3, u_3, u_7} x₀ x₀ x₁))
    (Subsemigroup.center.{max u_7 u_3} (Matrix.{u_3, u_3, u_7} x₀ x₀ x₁) :
      Subsemigroup.{max u_7 u_3} (Matrix.{u_3, u_3, u_7} x₀ x₀ x₁))
    (Subsemigroup.map.{u_7, max u_3 u_7}
        (MonoidHom.toMulHom.{u_7, max u_3 u_7}
          (RingHom.toMonoidHom.{u_7, max u_7 u_3} (Matrix.scalar.{u_3, u_7} x₀)))
        (Subsemigroup.center.{u_7} x₁) :
      Subsemigroup.{max u_3 u_7} (Matrix.{u_3, u_3, u_7} x₀ x₀ x₁))
```

## c=23830 AlgEquiv.coe_refl  [theorem; Mathlib.Algebra.Algebra.Equiv]  L4 alpha n=299 spans=32/8
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type uR} {x₁ : Type uA₁} [CommSemiring.{uR} x₀]
  [Semiring.{uA₁} x₁] [Algebra.{uR, uA₁} x₀ x₁] :
  Eq.{uA₁ + 1} (α := x₁ → x₁)
    (DFunLike.coe.{uA₁ + 1, uA₁ + 1, uA₁ + 1} (F := AlgEquiv.{uR, uA₁, uA₁} x₀ x₁ x₁) (β :=
      fun (x_scmdb1 : x₁) ↦ x₁) AlgEquiv.refl.{uR, uA₁})
    id.{uA₁ + 1}
```

## c=248200 IsLprojection.coe_bot  [theorem; Mathlib.Analysis.Normed.Module.MStructure]  L4 alpha n=304 spans=33/9
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} [NormedAddCommGroup.{u_1} x₀] {x₁ : Type u_2}
  [Ring.{u_2} x₁] [Module.{u_2, u_1} x₁ x₀] [FaithfulSMul.{u_2, u_1} x₁ x₀] :
  Eq.{u_2 + 1}
    (Subtype.val.{u_2 + 1} (p := fun (x_scmdb0 : x₁) ↦ IsLprojection.{u_1, u_2} x₀ x_scmdb0)
      Bot.bot.{u_2})
    (OfNat.ofNat.{u_2} (nat_lit 0))
```

## c=479134 SimpleGraph.Walk.map_mapToSubgraph_eq_induce_id  [theorem; Mathlib.Combinatorics.SimpleGraph.Connectivity.Subgraph]  L4 alpha_norm n=5826 spans=430/133
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha_norm']]
```
{x₀ : Type u} {x₁ : SimpleGraph.{u} x₀}
  {x₂ x₃ : x₀} (x₄ : SimpleGraph.Walk.{u} x₁ x₂ x₃) :
  Eq.{u + 1} (α :=
    SimpleGraph.Walk.{u} (V :=
      Set.Elem.{u} (α := x₀) fun (x_scmdb0 : x₀) ↦
        List.Mem.{u} x_scmdb0 (SimpleGraph.Walk.support.{u} x₄))
      (SimpleGraph.induce.{u}
        (fun (x_scmdb0 : x₀) ↦ List.Mem.{u} x_scmdb0 (SimpleGraph.Walk.support.{u} x₄)) x₁)
      (DFunLike.coe.{u + 1, u + 1, u + 1} (F :=
        SimpleGraph.Hom.{u, u} (W :=
          Set.Elem.{u} (α := x₀) fun (x_scmdb0 : x₀) ↦
            List.Mem.{u} x_scmdb0 (SimpleGraph.Walk.support.{u} x₄))
          (SimpleGraph.Subgraph.coe.{u} (SimpleGraph.Walk.toSubgraph.{u} x₄))
          (SimpleGraph.induce.{u}
            (fun (x_scmdb0 : x₀) ↦ List.Mem.{u} x_scmdb0 (SimpleGraph.Walk.support.{u} x₄)) x₁))
        (β :=
        fun
          (x_scmdb1 :
            Set.Elem.{u} (SimpleGraph.Subgraph.verts.{u} (SimpleGraph.Walk.toSubgraph.{u} x₄))) ↦
        Set.Elem.{u} (α := x₀) fun (x_scmdb2 : x₀) ↦
          List.Mem.{u} x_scmdb2 (SimpleGraph.Walk.support.{u} x₄))
        (RelHom.mk.{u, u} (r :=
          SimpleGraph.Adj.{u} (SimpleGraph.Subgraph.coe.{u} (SimpleGraph.Walk.toSubgraph.{u} x₄)))
          (s :=
          SimpleGraph.Adj.{u}
            (SimpleGraph.induce.{u}
              (fun (x_scmdb0 : x₀) ↦ List.Mem.{u} x_scmdb0 (SimpleGraph.Walk.support.{u} x₄)) x₁))
          (fun
              (x_scmdb3 :
                Set.Elem.{u}
                  (SimpleGraph.Subgraph.verts.{u} (SimpleGraph.Walk.toSubgraph.{u} x₄))) ↦
            Subtype.mk.{u + 1}
              (Subtype.val.{u + 1} (p := fun (x_scmdb6 : x₀) ↦
                Membership.mem.{u, u}
                  (SimpleGraph.Subgraph.verts.{u} (SimpleGraph.Walk.toSubgraph.{u} x₄)) x_scmdb6)
                x_scmdb3)
              (Iff.mp (SimpleGraph.Walk.mem_verts_toSubgraph.{u} x₄)
                (Subtype.prop.{u + 1} (p := fun (x_scmdb6 : x₀) ↦
                  Membership.mem.{u, u}
                    (SimpleGraph.Subgraph.verts.{u} (SimpleGraph.Walk.toSubgraph.{u} x₄)) x_scmdb6)
                  x_scmdb3)))
          fun
            {x_scmdb7 x_scmdb8 :
              Set.Elem.{u} (SimpleGraph.Subgraph.verts.{u} (SimpleGraph.Walk.toSubgraph.{u} x₄))} ↦
          SimpleGraph.Subgraph.adj_sub.{u} (SimpleGraph.Walk.toSubgraph.{u} x₄))
        (Subtype.mk.{u + 1} x₂ (SimpleGraph.Walk.start_mem_verts_toSubgraph.{u} x₄)))
      (DFunLike.coe.{u + 1, u + 1, u + 1} (F :=
        SimpleGraph.Hom.{u, u} (W :=
 
…[truncated]
```

## c=137700 ClosedSubmodule.coe_bot  [theorem; Mathlib.Topology.Algebra.Module.ClosedSubmodule]  L4 alpha n=318 spans=34/11
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'mismatch'], [4, 'alpha']]
```
{x₀ : Type u_2} {x₁ : Type u_3} [Semiring.{u_2} x₀]
  [AddCommMonoid.{u_3} x₁] [TopologicalSpace.{u_3} x₁] [Module.{u_2, u_3} x₀ x₁]
  [T1Space.{u_3} x₁] :
  Eq.{u_3 + 1} (SetLike.coe.{u_3, u_3} (A := ClosedSubmodule.{u_2, u_3} x₀ x₁) Bot.bot.{u_3})
    (Singleton.singleton.{u_3, u_3} (OfNat.ofNat.{u_3} (nat_lit 0)))
```

## c=421370 Polynomial.coe_X  [theorem; Mathlib.RingTheory.PowerSeries.Basic]  L4 alpha n=156 spans=14/6
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} [Semiring.{u_1} x₀] :
  Eq.{u_1 + 1} (α := PowerSeries.{u_1} x₀) (Polynomial.toPowerSeries.{u_1} Polynomial.X.{u_1})
    PowerSeries.X.{u_1}
```

## c=625809 _private.Mathlib.Analysis.CStarAlgebra.CStarMatrix.0.CStarMatrix.lipschitzWith_toMatrixAux  [theorem; Mathlib.Analysis.CStarAlgebra.CStarMatrix]  L4 alpha_norm n=1447 spans=82/27
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  {x₂ : Type u_3} [Fintype.{u_1} x₀] [Fintype.{u_2} x₁] [NonUnitalCStarAlgebra.{u_3} x₂]
  [PartialOrder.{u_3} x₂] [StarOrderedRing.{u_3} x₂] :
  @LipschitzWith.{max (max u_1 u_2) u_3, max (max u_1 u_2) u_3}
    (CStarMatrix.{u_1, u_2, u_3} x₀ x₁ x₂) (Matrix.{u_1, u_2, u_3} x₀ x₁ x₂)
    (EMetricSpace.toPseudoEMetricSpace.{max (max u_1 u_2) u_3} (self :=
      @MetricSpace.toEMetricSpace.{max (max u_1 u_2) u_3} _
        (NormedAddCommGroup.toMetricSpace.{max (max u_1 u_2) u_3} (self :=
          CStarMatrix.normedAddCommGroupAux.{u_1, u_2, u_3}))))
    (EMetricSpace.toPseudoEMetricSpace.{max (max u_1 u_2) u_3} (self :=
      @MetricSpace.toEMetricSpace.{max (max u_1 u_2) u_3} _
        (NormedAddCommGroup.toMetricSpace.{max (max u_1 u_2) u_3} (self :=
          Matrix.normedAddCommGroup.{u_1, u_2, u_3}))))
    (OfNat.ofNat.{0} (nat_lit 1))
    (DFunLike.coe.{max (max (u_3 + 1) (u_2 + 1)) (u_1 + 1), max (max (u_3 + 1) (u_2 + 1)) (u_1 + 1),
        max (max (u_3 + 1) (u_2 + 1)) (u_1 + 1)}
      (F :=
      LinearEquiv.{0, 0, max (max u_3 u_2) u_1, max (max u_3 u_2) u_1} (RingHom.id.{0} ℂ)
        (CStarMatrix.{u_1, u_2, u_3} x₀ x₁ x₂) (Matrix.{u_1, u_2, u_3} x₀ x₁ x₂))
      (β := fun (x_scmdb0 : CStarMatrix.{u_1, u_2, u_3} x₀ x₁ x₂) ↦ Matrix.{u_1, u_2, u_3} x₀ x₁ x₂)
      (LinearEquiv.symm.{0, 0, max (max u_3 u_2) u_1, max (max u_3 u_2) u_1}
        CStarMatrix.ofMatrixₗ.{u_1, u_2, 0, u_3}))
```

## c=741671 sSupHom.bot_apply  [theorem; Mathlib.Order.Hom.CompleteLattice]  L4 alpha n=316 spans=32/7
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'binder_info_mismatch'], [4, 'alpha']]
```
{x₀ : Type u_2} {x₁ : Type u_3} [SupSet.{u_2} x₀]
  {x₂ : CompleteLattice.{u_3} x₁} (x₃ : x₀) :
  Eq.{u_3 + 1} (α := x₁)
    (DFunLike.coe.{max (u_2 + 1) (u_3 + 1), u_2 + 1, u_3 + 1} (F := sSupHom.{u_2, u_3} x₀ x₁) (β :=
        fun (x_scmdb0 : x₀) ↦ x₁) Bot.bot.{max u_2 u_3} x₃ :
      x₁)
    (Bot.bot.{u_3} : x₁)
```

## c=38751 ArchimedeanClass.FiniteElement.val_add  [theorem; Mathlib.Algebra.Order.Ring.StandardPart]  L4 alpha_norm n=2848 spans=212/76
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'elab_error'], [4, 'alpha_norm']]
```
{x₀ : Type u_1} [LinearOrder.{u_1} x₀] [Field.{u_1} x₀]
  [IsOrderedRing.{u_1} x₀] (x₁ x₂ : ArchimedeanClass.FiniteElement.{u_1} x₀) :
  Eq.{u_1 + 1}
    (Subtype.val.{u_1 + 1} (p := fun (x_scmdb0 : x₀) ↦
      Membership.mem.{u_1, u_1} (γ := ValuationSubring.{u_1} x₀)
        (Valuation.valuationSubring.{u_1, u_1} (Γ :=
          Multiplicative.{u_1} (OrderDual.{u_1} (ArchimedeanClass.{u_1} x₀)))
          (DFunLike.coe.{u_1 + 1, u_1 + 1, u_1 + 1} (F :=
            Equiv.{u_1 + 1, u_1 + 1} (AddValuation.{u_1, u_1} x₀ (ArchimedeanClass.{u_1} x₀))
              (Valuation.{u_1, u_1} x₀
                (Multiplicative.{u_1} (OrderDual.{u_1} (ArchimedeanClass.{u_1} x₀)))))
            (β := fun (x_scmdb1 : AddValuation.{u_1, u_1} x₀ (ArchimedeanClass.{u_1} x₀)) ↦
            Valuation.{u_1, u_1} x₀
              (Multiplicative.{u_1} (OrderDual.{u_1} (ArchimedeanClass.{u_1} x₀))))
            AddValuation.toValuation.{u_1, u_1} (ArchimedeanClass.addValuation.{u_1} x₀)))
        x_scmdb0)
      (HAdd.hAdd.{u_1, u_1, u_1} x₁ x₂))
    (HAdd.hAdd.{u_1, u_1, u_1}
      (Subtype.val.{u_1 + 1} (p := fun (x_scmdb0 : x₀) ↦
        Membership.mem.{u_1, u_1} (γ := ValuationSubring.{u_1} x₀)
          (Valuation.valuationSubring.{u_1, u_1} (Γ :=
            Multiplicative.{u_1} (OrderDual.{u_1} (ArchimedeanClass.{u_1} x₀)))
            (DFunLike.coe.{u_1 + 1, u_1 + 1, u_1 + 1} (F :=
              Equiv.{u_1 + 1, u_1 + 1} (AddValuation.{u_1, u_1} x₀ (ArchimedeanClass.{u_1} x₀))
                (Valuation.{u_1, u_1} x₀
                  (Multiplicative.{u_1} (OrderDual.{u_1} (ArchimedeanClass.{u_1} x₀)))))
              (β := fun (x_scmdb1 : AddValuation.{u_1, u_1} x₀ (ArchimedeanClass.{u_1} x₀)) ↦
              Valuation.{u_1, u_1} x₀
                (Multiplicative.{u_1} (OrderDual.{u_1} (ArchimedeanClass.{u_1} x₀))))
              AddValuation.toValuation.{u_1, u_1} (ArchimedeanClass.addValuation.{u_1} x₀)))
          x_scmdb0)
        x₁)
      (Subtype.val.{u_1 + 1} (p := fun (x_scmdb0 : x₀) ↦
        Membership.mem.{u_1, u_1} (γ := ValuationSubring.{u_1} x₀)
          (Valuation.valuationSubring.{u_1, u_1} (Γ :=
            Multiplicative.{u_1} (OrderDual.{u_1} (ArchimedeanClass.{u_1} x₀)))
            (DFunLike.coe.{u_1 + 1, u_1 + 1, u_1 + 1} (F :=
              Equiv.{u_1 + 1, u_1 + 1} (AddValuation.{u_1, u_1} x₀ (ArchimedeanClass.{u_1} x₀))
                (Valuation.{u_1, u_1} x₀
                  (Multiplicative.{u_1} (OrderDual.{u_1} (ArchimedeanClass.{u_1} x₀)
…[truncated]
```

## c=239590 IntermediateField.finrank_adjoin_eq_one_iff  [theorem; Mathlib.FieldTheory.IntermediateField.Adjoin.Basic]  L4 alpha n=327 spans=41/12
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'alpha']]
```
{x₀ : Type u_1} [Field.{u_1} x₀]
  {x₁ : Type u_2} [Field.{u_2} x₁] [Algebra.{u_1, u_2} x₀ x₁] {x₂ : Set.{u_2} x₁} :
  Eq.{1} (Module.finrank.{u_1, u_2} x₀ ↥(IntermediateField.adjoin.{u_1, u_2} x₀ x₂))
      (OfNat.ofNat.{0} (nat_lit 1)) ↔
    x₂ ⊆ SetLike.coe.{u_2, u_2} (A := IntermediateField.{u_1, u_2} x₀ x₁) Bot.bot.{u_2}
```

## c=437489 PseudoMetric.coe_bot  [theorem; Mathlib.Topology.MetricSpace.BundledFun]  L4 alpha n=335 spans=28/7
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [AddZeroClass.{u_2} x₁]
  [Preorder.{u_2} x₁] :
  Eq.{max (u_1 + 1) (u_2 + 1)}
    (DFunLike.coe.{max (u_1 + 1) (u_2 + 1), u_1 + 1, max (u_1 + 1) (u_2 + 1)} (F :=
      PseudoMetric.{u_1, u_2} x₀ x₁) (β := fun (x_scmdb2 : x₀) ↦ x₀ → x₁) Bot.bot.{max u_1 u_2})
    (OfNat.ofNat.{max u_1 u_2} (nat_lit 0))
```

## c=248019 IsLocalizedModule.restrictScalars  [theorem; Mathlib.Algebra.Module.LocalizedModule.Basic]  L4 alpha n=667 spans=77/18
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'alpha']]
```
{x₀ : Type u_1} [CommSemiring.{u_1} x₀]
  {x₁ : Type u_2} [AddCommMonoid.{u_2} x₁] {x₂ : Type u_5} [CommSemiring.{u_5} x₂]
  [Algebra.{u_1, u_5} x₀ x₂] [Module.{u_1, u_2} x₀ x₁] (x₃ : Submonoid.{u_1} x₀)
  [Module.{u_5, u_2} x₂ x₁] {x₄ : Type u_6} [AddCommMonoid.{u_6} x₄] [Module.{u_1, u_6} x₀ x₄]
  [Module.{u_5, u_6} x₂ x₄] [IsScalarTower.{u_1, u_5, u_2} x₀ x₂ x₁]
  [IsScalarTower.{u_1, u_5, u_6} x₀ x₂ x₄]
  (x₅ : LinearMap.{u_5, u_5, u_2, u_6} (RingHom.id.{u_5} x₂) x₁ x₄)
  [h₀ : IsLocalizedModule.{u_5, u_2, u_6} (Algebra.algebraMapSubmonoid.{u_1, u_5} x₂ x₃) x₅] :
  IsLocalizedModule.{u_1, u_2, u_6} x₃ (LinearMap.restrictScalars.{u_1, u_5, u_2, u_6} x₀ x₅)
```


# stmt|L5

## c=332378 MDifferentiable.prod  [theorem; Mathlib.Geometry.Manifold.MFDeriv.SpecificFunctions]  L5 alpha n=815 spans=92/16
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} [NontriviallyNormedField.{u_1} x₀]
  {x₁ : Type u_2} [NormedAddCommGroup.{u_2} x₁] [NormedSpace.{u_1, u_2} x₀ x₁] {x₂ : Type u_3}
  [TopologicalSpace.{u_3} x₂] {x₃ : ModelWithCorners.{u_1, u_2, u_3} x₀ x₁ x₂} {x₄ : Type u_4}
  [TopologicalSpace.{u_4} x₄] [ChartedSpace.{u_3, u_4} x₂ x₄] {x₅ : Type u_21}
  [NormedCommRing.{u_21} x₅] [NormedAlgebra.{u_1, u_21} x₀ x₅] {x₆ : Type} {x₇ : Finset.{0} x₆}
  {x₈ : x₆ → x₄ → x₅}
  (h₀ :
    ∀ (x₉ : x₆),
      Membership.mem.{0, 0} x₇ x₉ →
        MDifferentiable.{u_1, u_2, u_3, u_4, u_21, u_21, u_21} x₃
          (modelWithCornersSelf.{u_1, u_21} x₀ x₅) (x₈ x₉)) :
  MDifferentiable.{u_1, u_2, u_3, u_4, u_21, u_21, u_21} x₃ (M := x₄)
    (modelWithCornersSelf.{u_1, u_21} x₀ x₅) (M' := x₅)
    (Finset.prod.{0, max u_21 u_4} x₇ fun (x₁₀ : x₆) ↦ x₈ x₁₀)
```

## c=219074 HasMFDerivWithinAt.mul  [theorem; Mathlib.Geometry.Manifold.MFDeriv.SpecificFunctions]  L5 defeq_inst n=1205 spans=117/23
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'defeq_inst']]
```
{x₀ : Type u_1} [NontriviallyNormedField.{u_1} x₀]
  {x₁ : Type u_2} [NormedAddCommGroup.{u_2} x₁] [NormedSpace.{u_1, u_2} x₀ x₁] {x₂ : Type u_3}
  [TopologicalSpace.{u_3} x₂] {x₃ : ModelWithCorners.{u_1, u_2, u_3} x₀ x₁ x₂} {x₄ : Type u_4}
  [TopologicalSpace.{u_4} x₄] [ChartedSpace.{u_3, u_4} x₂ x₄] {x₅ : Set.{u_4} x₄} {x₆ : x₄}
  {x₇ : Type u_21} [NormedCommRing.{u_21} x₇] [NormedAlgebra.{u_1, u_21} x₀ x₇] {x₈ x₉ : x₄ → x₇}
  {x₁₀ x₁₁ :
    ContinuousLinearMap.{u_1, u_1, u_2, u_21} (RingHom.id.{u_1} x₀)
      (TangentSpace.{u_2, u_1, u_3, u_4} x₃ x₆) x₇}
  (h₀ :
    HasMFDerivWithinAt.{u_1, u_2, u_3, u_4, u_21, u_21, u_21} x₃
      (modelWithCornersSelf.{u_1, u_21} x₀ x₇) x₈ x₅ x₆ x₁₀)
  (h₁ :
    HasMFDerivWithinAt.{u_1, u_2, u_3, u_4, u_21, u_21, u_21} x₃
      (modelWithCornersSelf.{u_1, u_21} x₀ x₇) x₉ x₅ x₆ x₁₁) :
  HasMFDerivWithinAt.{u_1, u_2, u_3, u_4, u_21, u_21, u_21} x₃
    (modelWithCornersSelf.{u_1, u_21} x₀ x₇)
    (HMul.hMul.{max u_21 u_4, max u_21 u_4, max u_21 u_4} x₈ x₉) x₅ x₆
    (HAdd.hAdd.{max u_2 u_21, max u_2 u_21, max u_2 u_21}
      (HSMul.hSMul.{u_21, max u_2 u_21, max u_2 u_21} (x₈ x₆) x₁₁)
      (HSMul.hSMul.{u_21, max u_2 u_21, max u_2 u_21} (x₉ x₆) x₁₀))
```

## c=243630 IsCyclic.card_powMonoidHom_range  [theorem; Mathlib.GroupTheory.SpecificGroups.Cyclic]  L5 alpha n=374 spans=45/15
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
(x₀ : Type u_2) [CommGroup.{u_2} x₀] [h₀ : IsCyclic.{u_2} x₀]
  [Finite.{u_2 + 1} x₀] (x₁ : Nat) :
  Eq.{1}
    (Nat.card.{u_2}
      (Subtype.{u_2 + 1} fun (x₂ : x₀) ↦
        Membership.mem.{u_2, u_2} (γ := Subgroup.{u_2} x₀)
          (MonoidHom.range.{u_2, u_2} (powMonoidHom.{u_2} x₁)) x₂))
    (HDiv.hDiv.{0, 0, 0} (Nat.card.{u_2} x₀) (Nat.gcd (Nat.card.{u_2} x₀) x₁))
```

## c=747720 uniqueMDiffWithinAt_univ  [theorem; Mathlib.Geometry.Manifold.MFDeriv.Basic]  L5 alpha n=378 spans=41/9
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} [NontriviallyNormedField.{u_1} x₀]
  {x₁ : Type u_2} [NormedAddCommGroup.{u_2} x₁] [NormedSpace.{u_1, u_2} x₀ x₁] {x₂ : Type u_3}
  [TopologicalSpace.{u_3} x₂] (x₃ : ModelWithCorners.{u_1, u_2, u_3} x₀ x₁ x₂) {x₄ : Type u_4}
  [TopologicalSpace.{u_4} x₄] [ChartedSpace.{u_3, u_4} x₂ x₄] {x₅ : x₄} :
  UniqueMDiffWithinAt.{u_1, u_2, u_3, u_4} x₃ Set.univ.{u_4} x₅
```

## c=160192 ContinuousMultilinearMap.curry_uncurryRight  [theorem; Mathlib.Analysis.Normed.Module.Multilinear.Curry]  L5 alpha n=668 spans=84/21
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u} {x₁ : Nat}
  {x₂ : Fin (Nat.succ x₁) → Type wEi} {x₃ : Type wG} [NontriviallyNormedField.{u} x₀]
  [(x₄ : Fin (Nat.succ x₁)) → NormedAddCommGroup.{wEi} (x₂ x₄)]
  [(x₅ : Fin (Nat.succ x₁)) → NormedSpace.{u, wEi} x₀ (x₂ x₅)] [NormedAddCommGroup.{wG} x₃]
  [NormedSpace.{u, wG} x₀ x₃]
  (x₆ :
    ContinuousMultilinearMap.{u, 0, wEi, max wG wEi} x₀ (fun (x₇ : Fin x₁) ↦ x₂ (Fin.castSucc x₇))
      (ContinuousLinearMap.{u, u, wEi, wG} (RingHom.id.{u} x₀) (x₂ (Fin.last x₁)) x₃)) :
  Eq.{max (wEi + 1) (wG + 1)}
    (ContinuousMultilinearMap.curryRight.{u, wEi, wG} (Ei := x₂)
      (ContinuousMultilinearMap.uncurryRight.{u, wEi, wG} (Ei := x₂) x₆))
    x₆
```

## c=368618 Module.length_top  [theorem; Mathlib.RingTheory.Length]  L5 alpha n=308 spans=36/10
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [Ring.{u_1} x₀] [AddCommGroup.{u_2} x₁]
  [Module.{u_1, u_2} x₀ x₁] :
  Eq.{1}
    (Module.length.{u_1, u_2} x₀
      (Subtype.{u_2 + 1} fun (x₂ : x₁) ↦
        Membership.mem.{u_2, u_2} (γ := Submodule.{u_1, u_2} x₀ x₁) Top.top.{u_2} x₂))
    (Module.length.{u_1, u_2} x₀ x₁)
```

## c=312905 LightCondensed.ihomPoints_symm_apply  [theorem; Mathlib.Condensed.Light.InternallyProjective]  L5 defeq_inst n=8560 spans=364/152
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'defeq_inst']]
```
(x₀ : Type u) [CommRing.{u} x₀]
  (x₁ x₂ : LightCondMod.{u} x₀) (x₃ : LightProfinite.{u})
  (x₄ :
    Quiver.Hom.{u + 1, u + 1}
      (CategoryTheory.MonoidalCategoryStruct.tensorObj.{u + 1, u + 1} (𝒞 :=
        CategoryTheory.ObjectProperty.FullSubcategory.category.{u + 1, u + 1}
          (CategoryTheory.Presheaf.IsSheaf.{u, u, u + 1, u + 1}
            (CategoryTheory.coherentTopology.{u, u + 1} LightProfinite.{u})))
        x₁
        (CategoryTheory.Functor.obj.{u + 1, u + 1, u + 1, u + 1} (LightCondensed.free.{u} x₀)
          (LightProfinite.toCondensed.{u} x₃)))
      x₂) :
  Eq.{u + 1} (α :=
    ModuleCat.carrier.{u, u}
      (CategoryTheory.Functor.obj.{u, u, u + 1, u + 1}
        (CategoryTheory.ObjectProperty.FullSubcategory.obj.{u + 1, u + 1} (P :=
          CategoryTheory.Presheaf.IsSheaf.{u, u, u + 1, u + 1}
            (CategoryTheory.coherentTopology.{u, u + 1} LightProfinite.{u}))
          (CategoryTheory.Functor.obj.{u + 1, u + 1, u + 1, u + 1}
            (CategoryTheory.ihom.{u + 1, u + 1} x₁) x₂))
        (Opposite.op.{u + 2} x₃)))
    (DFunLike.coe.{u + 2, u + 2, u + 1} (β :=
        fun
          (x_scmdb1 :
            Quiver.Hom.{u + 1, u + 1}
              (CategoryTheory.MonoidalCategoryStruct.tensorObj.{u + 1, u + 1} (𝒞 :=
                CategoryTheory.ObjectProperty.FullSubcategory.category.{u + 1, u + 1}
                  (CategoryTheory.Presheaf.IsSheaf.{u, u, u + 1, u + 1}
                    (CategoryTheory.coherentTopology.{u, u + 1} LightProfinite.{u})))
                x₁
                (CategoryTheory.Functor.obj.{u + 1, u + 1, u + 1, u + 1}
                  (LightCondensed.free.{u} x₀) (LightProfinite.toCondensed.{u} x₃)))
              x₂) ↦
        ModuleCat.carrier.{u, u}
          (CategoryTheory.Functor.obj.{u, u, u + 1, u + 1}
            (CategoryTheory.ObjectProperty.FullSubcategory.obj.{u + 1, u + 1} (P :=
              CategoryTheory.Presheaf.IsSheaf.{u, u, u + 1, u + 1}
                (CategoryTheory.coherentTopology.{u, u + 1} LightProfinite.{u}))
              (CategoryTheory.Functor.obj.{u + 1, u + 1, u + 1, u + 1}
                (CategoryTheory.ihom.{u + 1, u + 1} x₁) x₂))
            (Opposite.op.{u + 2} x₃)))
        (Equiv.symm.{u + 1, u + 2} (LightCondensed.ihomPoints.{u} x₀ x₁ x₂ x₃)) x₄ :
      ModuleCat.carrier.{u, u}
        (CategoryTheory.Functor.obj.{u, u, u + 1, u + 1}
          (CategoryTheory.ObjectProperty.FullSubcategory.obj.{u + 1, u + 1} (P :=
            CategoryTheory.Presheaf.
…[truncated]
```

## c=531725 Subring.card_top  [theorem; Mathlib.Algebra.Ring.Subring.Basic]  L5 alpha n=239 spans=27/9
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
(x₀ : Type u_1) [NonAssocRing.{u_1} x₀] [Fintype.{u_1} x₀] :
  Eq.{1}
    (Fintype.card.{u_1}
      (Subtype.{u_1 + 1} fun (x₁ : x₀) ↦
        Membership.mem.{u_1, u_1} (γ := Subring.{u_1} x₀) Top.top.{u_1} x₁))
    (Fintype.card.{u_1} x₀)
```

## c=557983 UpperSet.notMem_top  [theorem; Mathlib.Order.UpperLower.CompleteLattice]  L5 alpha n=117 spans=16/5
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} [LE.{u_1} x₀] {x₁ : x₀} :
  Not (Membership.mem.{u_1, u_1} (γ := UpperSet.{u_1} x₀) Top.top.{u_1} x₁)
```

## c=523825 Subalgebra.rank_bot  [theorem; Mathlib.LinearAlgebra.Dimension.Constructions]  L5 alpha n=428 spans=48/14
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_2} {x₁ : Type u_3} [CommRing.{u_2} x₀]
  [IsDomain.{u_2} x₀] [Ring.{u_3} x₁] [Algebra.{u_2, u_3} x₀ x₁] [StrongRankCondition.{u_2} x₀]
  [Module.IsTorsionFree.{u_2, u_3} x₀ x₁] [Nontrivial.{u_3} x₁] :
  Eq.{u_3 + 2}
    (Module.rank.{u_2, u_3} x₀
      (Subtype.{u_3 + 1} fun (x₂ : x₁) ↦
        Membership.mem.{u_3, u_3} (γ := Subalgebra.{u_2, u_3} x₀ x₁) Bot.bot.{u_3} x₂))
    (OfNat.ofNat.{u_3 + 1} (nat_lit 1))
```

## c=191574 Finmap.notMem_empty  [theorem; Mathlib.Data.Finmap]  L5 alpha n=159 spans=17/4
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u} {x₁ : x₀ → Type v} {x₂ : x₀} :
  Not
    (Membership.mem.{u, max u v} (γ := Finmap.{u, v} x₁) EmptyCollection.emptyCollection.{max u v}
      x₂)
```

## c=733609 mdifferentiableOn_fst  [theorem; Mathlib.Geometry.Manifold.MFDeriv.SpecificFunctions]  L5 alpha n=773 spans=79/18
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1}
  [NontriviallyNormedField.{u_1} x₀] {x₁ : Type u_2} [NormedAddCommGroup.{u_2} x₁]
  [NormedSpace.{u_1, u_2} x₀ x₁] {x₂ : Type u_3} [TopologicalSpace.{u_3} x₂]
  {x₃ : ModelWithCorners.{u_1, u_2, u_3} x₀ x₁ x₂} {x₄ : Type u_4} [TopologicalSpace.{u_4} x₄]
  [ChartedSpace.{u_3, u_4} x₂ x₄] {x₅ : Type u_5} [NormedAddCommGroup.{u_5} x₅]
  [NormedSpace.{u_1, u_5} x₀ x₅] {x₆ : Type u_6} [TopologicalSpace.{u_6} x₆]
  {x₇ : ModelWithCorners.{u_1, u_5, u_6} x₀ x₅ x₆} {x₈ : Type u_7} [TopologicalSpace.{u_7} x₈]
  [ChartedSpace.{u_6, u_7} x₆ x₈] {x₉ : Set.{max u_7 u_4} (Prod.{u_4, u_7} x₄ x₈)} :
  MDifferentiableOn.{u_1, max u_2 u_5, max u_3 u_6, max u_4 u_7, u_2, u_3, u_4}
    (ModelWithCorners.prod.{u_1, u_2, u_3, u_5, u_6} x₃ x₇) x₃ Prod.fst.{u_4, u_7} x₉
```

## c=194343 Finset.filter_le_lt_eq_Ico  [theorem; Mathlib.Order.Interval.Finset.Basic]  L5 alpha n=345 spans=51/14
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'alpha']]
```
{x₀ : Type u_2} (x₁ x₂ : x₀) [Preorder.{u_2} x₀]
  [LocallyFiniteOrder.{u_2} x₀] [Fintype.{u_2} x₀]
  [DecidablePred.{u_2 + 1} fun (x₃ : x₀) ↦ And (LE.le.{u_2} x₁ x₃) (LT.lt.{u_2} x₃ x₂)] :
  Eq.{u_2 + 1}
    (Finset.filter.{u_2} (fun (x₄ : x₀) ↦ And (LE.le.{u_2} x₁ x₄) (LT.lt.{u_2} x₄ x₂))
      Finset.univ.{u_2})
    (Finset.Ico.{u_2} x₁ x₂)
```

## c=182367 Field.fg_iff_fg_top_bot  [theorem; Mathlib.FieldTheory.IntermediateField.Adjoin.Defs]  L5 alpha n=263 spans=26/9
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} [Field.{u_1} x₀] :
  Iff (Field.FG.{u_1} x₀)
    (IntermediateField.FG.{u_1, u_1} (F :=
      Subtype.{u_1 + 1} fun (x_scmdb0 : x₀) ↦
        Membership.mem.{u_1, u_1} (γ := Subfield.{u_1} x₀) Bot.bot.{u_1} x_scmdb0)
      (E := x₀) Top.top.{u_1})
```

## c=441105 Quotient.eq_iff_equiv  [theorem; Mathlib.Data.Quot]  L5 alpha n=154 spans=25/6
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Sort u_1} {x₁ : Setoid.{u_1} x₀} {x₂ x₃ : x₀} :
  Iff (Eq.{u_1} (Quotient.mk.{u_1} x₁ x₂) (Quotient.mk.{u_1} x₁ x₃)) (HasEquiv.Equiv.{u_1, 0} x₂ x₃)
```

## c=744680 sum_embeddings_eq_finrank_mul  [theorem; Mathlib.RingTheory.Trace.Basic]  L5 defeq_inst n=1303 spans=126/30
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'defeq_inst']]
```
{x₀ : Type u_4} {x₁ : Type u_5} [Field.{u_4} x₀]
  [Field.{u_5} x₁] [Algebra.{u_4, u_5} x₀ x₁] (x₂ : Type u_6) [Field.{u_6} x₂]
  [Algebra.{u_5, u_6} x₁ x₂] [Algebra.{u_4, u_6} x₀ x₂] [IsScalarTower.{u_4, u_5, u_6} x₀ x₁ x₂]
  (x₃ : Type u_7) [Field.{u_7} x₃] [Algebra.{u_4, u_7} x₀ x₃] [IsAlgClosed.{u_7} x₃]
  [FiniteDimensional.{u_4, u_6} x₀ x₂] [Algebra.IsSeparable.{u_4, u_6} x₀ x₂]
  (x₄ : PowerBasis.{u_4, u_5} x₀ x₁) :
  Eq.{u_7 + 1}
    (Finset.sum.{max u_6 u_7, u_7} Finset.univ.{max u_6 u_7}
      fun (x₅ : AlgHom.{u_4, u_6, u_7} x₀ x₂ x₃) ↦
      DFunLike.coe.{max (u_6 + 1) (u_7 + 1), u_6 + 1, u_7 + 1} (α := x₂) (β := fun (x_scmdb0 : x₂) ↦
        x₃) x₅
        (DFunLike.coe.{max (u_5 + 1) (u_6 + 1), u_5 + 1, u_6 + 1} (F := RingHom.{u_5, u_6} x₁ x₂)
            (β := fun (x_scmdb1 : x₁) ↦ x₂) (Algebra.algebraMap.{u_5, u_6} x₁ x₂)
            (PowerBasis.gen.{u_4, u_5} x₄) :
          x₂))
    (HSMul.hSMul.{0, u_7, u_7} (β := x₃) (Module.finrank.{u_5, u_6} x₁ x₂)
      (Finset.sum.{max u_5 u_7, u_7}
        (@Finset.univ.{max u_7 u_5} _ (PowerBasis.AlgHom.fintype.{u_5, u_4, u_7} x₄))
        fun (x₆ : AlgHom.{u_4, u_5, u_7} x₀ x₁ x₃) ↦
        DFunLike.coe.{max (u_5 + 1) (u_7 + 1), u_5 + 1, u_7 + 1} (β := fun (x_scmdb2 : x₁) ↦ x₃) x₆
          (PowerBasis.gen.{u_4, u_5} x₄)))
```

## c=101373 CategoryTheory.Mat.comp_apply  [theorem; Mathlib.CategoryTheory.Preadditive.Mat]  L5 alpha n=564 spans=57/13
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
(x₀ : Type u) [Semiring.{u} x₀]
  {x₁ x₂ x₃ : CategoryTheory.Mat.{u} x₀} (x₄ : Quiver.Hom.{u, u + 1} x₁ x₂)
  (x₅ : Quiver.Hom.{u, u + 1} x₂ x₃)
  (x₆ : CategoryTheory.ObjectProperty.FullSubcategory.obj.{u, u + 1} x₁)
  (x₇ : CategoryTheory.ObjectProperty.FullSubcategory.obj.{u, u + 1} x₃) :
  Eq.{u + 1} (CategoryTheory.CategoryStruct.comp.{u, u + 1} x₄ x₅ x₆ x₇)
    (Finset.sum.{u, u} (@Finset.univ.{u} _ FintypeCat.fintype.{u})
      fun (x₈ : CategoryTheory.ObjectProperty.FullSubcategory.obj.{u, u + 1} x₂) ↦
      HMul.hMul.{u, u, u} (x₄ x₆ x₈) (x₅ x₈ x₇))
```

## c=524876 Subgroup.card_bot  [theorem; Mathlib.Algebra.Group.Subgroup.Finite]  L5 alpha n=216 spans=24/8
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} [Group.{u_1} x₀] :
  Eq.{1}
    (Nat.card.{u_1}
      (Subtype.{u_1 + 1} fun (x₁ : x₀) ↦
        Membership.mem.{u_1, u_1} (γ := Subgroup.{u_1} x₀) Bot.bot.{u_1} x₁))
    (OfNat.ofNat.{0} (nat_lit 1))
```

## c=239969 IntermediateField.rank_bot  [theorem; Mathlib.FieldTheory.IntermediateField.Adjoin.Basic]  L5 alpha n=318 spans=35/10
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} [Field.{u_1} x₀] {x₁ : Type u_2}
  [Field.{u_2} x₁] [Algebra.{u_1, u_2} x₀ x₁] :
  Eq.{u_2 + 2}
    (Module.rank.{u_1, u_2} x₀
      (Subtype.{u_2 + 1} fun (x₂ : x₁) ↦
        Membership.mem.{u_2, u_2} (γ := IntermediateField.{u_1, u_2} x₀ x₁) Bot.bot.{u_2} x₂))
    (OfNat.ofNat.{u_2 + 1} (nat_lit 1))
```

## c=332369 MDifferentiable.inv  [theorem; Mathlib.Geometry.Manifold.MFDeriv.SpecificFunctions]  L5 alpha n=734 spans=78/16
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1} [NontriviallyNormedField.{u_1} x₀]
  {x₁ : Type u_2} [NormedAddCommGroup.{u_2} x₁] [NormedSpace.{u_1, u_2} x₀ x₁] {x₂ : Type u_3}
  [TopologicalSpace.{u_3} x₂] {x₃ : ModelWithCorners.{u_1, u_2, u_3} x₀ x₁ x₂} {x₄ : Type u_4}
  [TopologicalSpace.{u_4} x₄] [ChartedSpace.{u_3, u_4} x₂ x₄] {x₅ : Type u_21}
  [NormedDivisionRing.{u_21} x₅] [NormedAlgebra.{u_1, u_21} x₀ x₅] {x₆ : x₄ → x₅}
  (h₀ :
    MDifferentiable.{u_1, u_2, u_3, u_4, u_21, u_21, u_21} x₃
      (modelWithCornersSelf.{u_1, u_21} x₀ x₅) x₆)
  (h₁ : ∀ (x₇ : x₄), Ne.{u_21 + 1} (x₆ x₇) (OfNat.ofNat.{u_21} (nat_lit 0))) :
  MDifferentiable.{u_1, u_2, u_3, u_4, u_21, u_21, u_21} x₃ (modelWithCornersSelf.{u_1, u_21} x₀ x₅)
    (Inv.inv.{max u_21 u_4} x₆)
```

## c=733685 mdifferentiable_mulInvariantVectorField  [theorem; Mathlib.Geometry.Manifold.GroupLieAlgebra]  L5 alpha n=858 spans=78/19
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u_1}
  [NontriviallyNormedField.{u_1} x₀] {x₁ : Type u_2} [TopologicalSpace.{u_2} x₁] {x₂ : Type u_3}
  [NormedAddCommGroup.{u_3} x₂] [NormedSpace.{u_1, u_3} x₀ x₂]
  {x₃ : ModelWithCorners.{u_1, u_3, u_2} x₀ x₂ x₁} {x₄ : Type u_4} [TopologicalSpace.{u_4} x₄]
  [ChartedSpace.{u_2, u_4} x₁ x₄] [Group.{u_4} x₄]
  [LieGroup.{u_1, u_2, u_3, u_4} x₃ (minSmoothness.{u_1} x₀ (OfNat.ofNat.{0} (nat_lit 3))) x₄]
  (x₅ : GroupLieAlgebra.{u_1, u_2, u_3, u_4} x₃ x₄) :
  MDifferentiable.{u_1, u_3, u_2, u_4, u_3, max u_2 u_3, max u_3 u_4} x₃
    (ModelWithCorners.tangent.{u_1, u_3, u_2} x₃) (M' :=
    Bundle.TotalSpace.{u_4, u_3, u_3} (B := x₄) x₂ (TangentSpace.{u_3, u_1, u_2, u_4} x₃))
    fun (x₆ : x₄) ↦
    Bundle.TotalSpace.mk.{u_4, u_3, u_3} (E := TangentSpace.{u_3, u_1, u_2, u_4} x₃) x₆
      (mulInvariantVectorField.{u_1, u_2, u_3, u_4} x₅ x₆)
```

## c=194345 Finset.filter_lt_le_eq_Ioc  [theorem; Mathlib.Order.Interval.Finset.Basic]  L5 alpha n=345 spans=51/14
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'alpha']]
```
{x₀ : Type u_2} (x₁ x₂ : x₀) [Preorder.{u_2} x₀]
  [LocallyFiniteOrder.{u_2} x₀] [Fintype.{u_2} x₀]
  [DecidablePred.{u_2 + 1} fun (x₃ : x₀) ↦ And (LT.lt.{u_2} x₁ x₃) (LE.le.{u_2} x₃ x₂)] :
  Eq.{u_2 + 1}
    (Finset.filter.{u_2} (fun (x₄ : x₀) ↦ And (LT.lt.{u_2} x₁ x₄) (LE.le.{u_2} x₄ x₂))
      Finset.univ.{u_2})
    (Finset.Ioc.{u_2} x₁ x₂)
```

## c=157089 ContinuousLinearMap.norm_map_removeNth_le  [theorem; Mathlib.Analysis.Normed.Module.Multilinear.Curry]  L5 alpha n=1585 spans=196/45
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u} {x₁ : Nat}
  {x₂ : Fin (Nat.succ x₁) → Type wEi} {x₃ : Type wG} [NontriviallyNormedField.{u} x₀]
  [(x₄ : Fin (Nat.succ x₁)) → NormedAddCommGroup.{wEi} (x₂ x₄)]
  [(x₅ : Fin (Nat.succ x₁)) → NormedSpace.{u, wEi} x₀ (x₂ x₅)] [NormedAddCommGroup.{wG} x₃]
  [NormedSpace.{u, wG} x₀ x₃] {x₆ : Fin (HAdd.hAdd.{0, 0, 0} x₁ (OfNat.ofNat.{0} (nat_lit 1)))}
  (x₇ :
    ContinuousLinearMap.{u, u, wEi, max wG wEi} (RingHom.id.{u} x₀) (x₂ x₆)
      (ContinuousMultilinearMap.{u, 0, wEi, wG} x₀ (fun (x₈ : Fin x₁) ↦ x₂ (Fin.succAbove x₆ x₈))
        x₃))
  (x₉ : (x₁₀ : Fin (Nat.succ x₁)) → x₂ x₁₀) :
  LE.le.{0}
    (Norm.norm.{wG} (E := x₃)
      (DFunLike.coe.{max (wEi + 1) (wG + 1), wEi + 1, wG + 1} (F :=
          ContinuousMultilinearMap.{u, 0, wEi, wG} x₀
            (fun (x_scmdb5 : Fin x₁) ↦ x₂ (Fin.succAbove x₆ x_scmdb5)) x₃)
          (β := fun (x_scmdb10 : (x_scmdb9 : Fin x₁) → x₂ (Fin.succAbove x₆ x_scmdb9)) ↦ x₃)
          (DFunLike.coe.{max (wEi + 1) (wG + 1), wEi + 1, max (wEi + 1) (wG + 1)} (β :=
              fun (x_scmdb12 : x₂ x₆) ↦
              ContinuousMultilinearMap.{u, 0, wEi, wG} x₀
                (fun (x_scmdb13 : Fin x₁) ↦ x₂ (Fin.succAbove x₆ x_scmdb13)) x₃)
              x₇ (x₉ x₆) :
            ContinuousMultilinearMap.{u, 0, wEi, wG} x₀
              (fun (x_scmdb13 : Fin x₁) ↦ x₂ (Fin.succAbove x₆ x_scmdb13)) x₃)
          (Fin.removeNth.{wEi + 1} (α := x₂) x₆ x₉) :
        x₃))
    (HMul.hMul.{0, 0, 0} (Norm.norm.{max wEi wG} x₇)
      (Finset.prod.{0, 0} Finset.univ.{0} fun (x₁₁ : Fin (Nat.succ x₁)) ↦ Norm.norm.{wEi} (x₉ x₁₁)))
```

## c=156380 ContinuousLinearMap.curry_uncurryLeft  [theorem; Mathlib.Analysis.Normed.Module.Multilinear.Curry]  L5 alpha n=679 spans=84/21
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
{x₀ : Type u} {x₁ : Nat}
  {x₂ : Fin (Nat.succ x₁) → Type wEi} {x₃ : Type wG} [NontriviallyNormedField.{u} x₀]
  [(x₄ : Fin (Nat.succ x₁)) → NormedAddCommGroup.{wEi} (x₂ x₄)]
  [(x₅ : Fin (Nat.succ x₁)) → NormedSpace.{u, wEi} x₀ (x₂ x₅)] [NormedAddCommGroup.{wG} x₃]
  [NormedSpace.{u, wG} x₀ x₃]
  (x₆ :
    ContinuousLinearMap.{u, u, wEi, max wG wEi} (RingHom.id.{u} x₀)
      (x₂ (OfNat.ofNat.{0} (nat_lit 0)))
      (ContinuousMultilinearMap.{u, 0, wEi, wG} x₀ (fun (x₇ : Fin x₁) ↦ x₂ (Fin.succ x₇)) x₃)) :
  Eq.{max (wEi + 1) (wG + 1)}
    (ContinuousMultilinearMap.curryLeft.{u, wEi, wG} (Ei := x₂)
      (ContinuousLinearMap.uncurryLeft.{u, wEi, wG} (Ei := x₂) x₆))
    x₆
```

## c=716038 finrank_top  [theorem; Mathlib.LinearAlgebra.Dimension.Finrank]  L5 alpha n=283 spans=36/10
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'alpha']]
```
(x₀ : Type u) (x₁ : Type v) [Semiring.{u} x₀] [AddCommMonoid.{v} x₁]
  [Module.{u, v} x₀ x₁] :
  Eq.{1}
    (Module.finrank.{u, v} x₀
      (Subtype.{v + 1} fun (x₂ : x₁) ↦
        Membership.mem.{v, v} (γ := Submodule.{u, v} x₀ x₁) Top.top.{v} x₂))
    (Module.finrank.{u, v} x₀ x₁)
```


# stmt|L6

## c=81613 CategoryTheory.Grp.forget₂Mon_obj_one  [theorem; Mathlib.CategoryTheory.Monoidal.Grp]  L6 alpha n=5362 spans=266/60
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u₁}
  [inst_scmdb0 : CategoryTheory.Category.{v₁, u₁} x₀]
  [inst_scmdb1 : @CategoryTheory.CartesianMonoidalCategory.{v₁, u₁} x₀ inst_scmdb0]
  (x₁ : @CategoryTheory.Grp.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1) :
  @Eq.{v₁ + 1}
    (@Quiver.Hom.{v₁, u₁} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v₁, u₁} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v₁, u₁} x₀ inst_scmdb0))
      (@CategoryTheory.MonoidalCategoryStruct.tensorUnit.{v₁, u₁} x₀ inst_scmdb0
        (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v₁, u₁} x₀ inst_scmdb0
          (@CategoryTheory.SemiCartesianMonoidalCategory.toMonoidalCategory.{v₁, u₁} x₀ inst_scmdb0
            (@CategoryTheory.CartesianMonoidalCategory.toSemiCartesianMonoidalCategory.{v₁, u₁} x₀
              inst_scmdb0 inst_scmdb1))))
      (@CategoryTheory.Mon.X.{v₁, u₁} x₀ inst_scmdb0
        (@CategoryTheory.SemiCartesianMonoidalCategory.toMonoidalCategory.{v₁, u₁} x₀ inst_scmdb0
          (@CategoryTheory.CartesianMonoidalCategory.toSemiCartesianMonoidalCategory.{v₁, u₁} x₀
            inst_scmdb0 inst_scmdb1))
        (@CategoryTheory.Functor.obj.{v₁, v₁, max u₁ v₁, max u₁ v₁}
          (@CategoryTheory.Grp.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)
          (@CategoryTheory.Grp.instCategory.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)
          (@CategoryTheory.Mon.{v₁, u₁} x₀ inst_scmdb0
            (@CategoryTheory.SemiCartesianMonoidalCategory.toMonoidalCategory.{v₁, u₁} x₀
              inst_scmdb0
              (@CategoryTheory.CartesianMonoidalCategory.toSemiCartesianMonoidalCategory.{v₁, u₁} x₀
                inst_scmdb0 inst_scmdb1)))
          (@CategoryTheory.Mon.instCategory.{v₁, u₁} x₀ inst_scmdb0
            (@CategoryTheory.SemiCartesianMonoidalCategory.toMonoidalCategory.{v₁, u₁} x₀
              inst_scmdb0
              (@CategoryTheory.CartesianMonoidalCategory.toSemiCartesianMonoidalCategory.{v₁, u₁} x₀
                inst_scmdb0 inst_scmdb1)))
          (@CategoryTheory.Grp.forget₂Mon.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1) x₁)))
    (@CategoryTheory.MonObj.one.{v₁, u₁} x₀ inst_scmdb0
      (@CategoryTheory.SemiCartesianMonoidalCategory.toMonoidalCategory.{v₁, u₁} x₀ inst_scmdb0
        (@CategoryTheory.CartesianMonoidalCategory.toSemiCartesianMonoidalCategory.{v₁, u₁} x₀
          inst_scmdb0 inst_scmdb1))
      (@CategoryTheory.Mon.X.{v₁, u₁} x₀ inst_scmdb0
        (@CategoryTheory.SemiCartesianMonoidalCategory.toMonoidalCategory.{v₁, u₁} x₀ inst_scmdb0
          (@CategoryTh
…[truncated]
```

## c=740416 preimage_nhds_coinduced  [theorem; Mathlib.Topology.Order]  L6 alpha n=496 spans=65/14
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  [inst_scmdb0 : TopologicalSpace.{u_1} x₀] {x₂ : x₀ → x₁} {x₃ : Set.{u_2} x₁} {x₄ : x₀}
  (h₀ :
    @Membership.mem.{u_2, u_2} (Set.{u_2} x₁) (Filter.{u_2} x₁) (@Filter.instMembership.{u_2} x₁)
      (@nhds.{u_2} x₁ (@TopologicalSpace.coinduced.{u_1, u_2} x₀ x₁ x₂ inst_scmdb0) (x₂ x₄)) x₃) :
  @Membership.mem.{u_1, u_1} (Set.{u_1} x₀) (Filter.{u_1} x₀) (@Filter.instMembership.{u_1} x₀)
    (@nhds.{u_1} x₀ inst_scmdb0 x₄) (@Set.preimage.{u_1, u_2} x₀ x₁ x₂ x₃)
```

## c=135377 ChainComplex.fromSingle₀Equiv_symm_apply_f_zero  [theorem; Mathlib.Algebra.Homology.Single]  L6 alpha n=34819 spans=1683/935
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u}
  [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀]
  [inst_scmdb1 : @CategoryTheory.Limits.HasZeroMorphisms.{v, u} x₀ inst_scmdb0]
  [inst_scmdb2 : @CategoryTheory.Limits.HasZeroObject.{v, u} x₀ inst_scmdb0]
  {x₁ :
    @ChainComplex.{v, u, 0} x₀ inst_scmdb0 inst_scmdb1 Nat
      (@AddRightCancelMonoid.toAddRightCancelSemigroup.{0} Nat
        (@AddCancelMonoid.toAddRightCancelMonoid.{0} Nat
          (@AddCancelCommMonoid.toAddCancelMonoid.{0} Nat Nat.instAddCancelCommMonoid)))
      Nat.instOne}
  {x₂ : x₀}
  (x₃ :
    @Quiver.Hom.{v, u} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v, u} x₀ inst_scmdb0))
      x₂
      (@HomologicalComplex.X.{v, u, 0} Nat x₀ inst_scmdb0 inst_scmdb1
        (@ComplexShape.down.{0} Nat
          (@AddSemigroup.toAdd.{0} Nat
            (@AddRightCancelSemigroup.toAddSemigroup.{0} Nat
              (@AddRightCancelMonoid.toAddRightCancelSemigroup.{0} Nat
                (@AddCancelMonoid.toAddRightCancelMonoid.{0} Nat
                  (@AddCancelCommMonoid.toAddCancelMonoid.{0} Nat Nat.instAddCancelCommMonoid)))))
          (@AddRightCancelSemigroup.toIsRightCancelAdd.{0} Nat
            (@AddRightCancelMonoid.toAddRightCancelSemigroup.{0} Nat
              (@AddCancelMonoid.toAddRightCancelMonoid.{0} Nat
                (@AddCancelCommMonoid.toAddCancelMonoid.{0} Nat Nat.instAddCancelCommMonoid))))
          Nat.instOne)
        x₁ (@OfNat.ofNat.{0} Nat (nat_lit 0) (instOfNatNat (nat_lit 0))))) :
  @Eq.{v + 1}
    (@Quiver.Hom.{v, u} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v, u} x₀ inst_scmdb0))
      x₂
      (@HomologicalComplex.X.{v, u, 0} Nat x₀ inst_scmdb0 inst_scmdb1
        (@ComplexShape.down.{0} Nat
          (@AddSemigroup.toAdd.{0} Nat
            (@AddRightCancelSemigroup.toAddSemigroup.{0} Nat
              (@AddRightCancelMonoid.toAddRightCancelSemigroup.{0} Nat
                (@AddCancelMonoid.toAddRightCancelMonoid.{0} Nat
                  (@AddCancelCommMonoid.toAddCancelMonoid.{0} Nat Nat.instAddCancelCommMonoid)))))
          (@AddRightCancelSemigroup.toIsRightCancelAdd.{0} Nat
            (@AddRightCancelMonoid.toAddRightCancelSemigroup.{0} Nat
              (@AddCancelMonoid.toAddRightCancelMonoid.{0} Nat
                (@AddCancelCommMonoid.toAddCancelMonoid.{0} Nat Nat.instAddCancelCommMonoid))))
          Nat.instOne)
        x₁ (@OfNat.ofNat.{
…[truncated]
```

## c=312049 LieRingModule.compLieHom_apply  [theorem; Mathlib.Algebra.Lie.Basic]  L6 alpha n=1268 spans=130/17
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u} {x₁ : Type v} {x₂ : Type w}
  (x₃ : Type w₁) [inst_scmdb0 : CommRing.{u} x₀] [inst_scmdb1 : LieRing.{v} x₁]
  [inst_scmdb2 : @LieAlgebra.{u, v} x₀ x₁ inst_scmdb0 inst_scmdb1] [inst_scmdb3 : LieRing.{w} x₂]
  [inst_scmdb4 : @LieAlgebra.{u, w} x₀ x₂ inst_scmdb0 inst_scmdb3]
  [inst_scmdb5 : AddCommGroup.{w₁} x₃]
  [inst_scmdb6 : @LieRingModule.{w, w₁} x₂ x₃ inst_scmdb3 inst_scmdb5]
  (x₄ : @LieHom.{u, v, w} x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 inst_scmdb3 inst_scmdb4)
  (x₅ : x₁) (x₆ : x₃) :
  @Eq.{w₁ + 1} x₃
    (@Bracket.bracket.{v, w₁} x₁ x₃
      (@LieRingModule.toBracket.{v, w₁} x₁ x₃ inst_scmdb1 inst_scmdb5
        (@LieRingModule.compLieHom.{u, v, w, w₁} x₀ x₁ x₂ x₃ inst_scmdb0 inst_scmdb1 inst_scmdb2
          inst_scmdb3 inst_scmdb4 inst_scmdb5 inst_scmdb6 x₄))
      x₅ x₆)
    (@Bracket.bracket.{w, w₁} x₂ x₃
      (@LieRingModule.toBracket.{w, w₁} x₂ x₃ inst_scmdb3 inst_scmdb5 inst_scmdb6)
      (@DFunLike.coe.{max (v + 1) (w + 1), v + 1, w + 1}
        (@LieHom.{u, v, w} x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 inst_scmdb3 inst_scmdb4) x₁
        (fun (x_scmdb0 : x₁) ↦ x₂)
        (@LieHom.instFunLike.{u, v, w} x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 inst_scmdb3
          inst_scmdb4)
        x₄ x₅)
      x₆)
```

## c=438096 Qq.QuotedDefEq.rfl  [theorem; Mathlib.Util.Qq]  L6 alpha n=106 spans=18/5
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Lean.Level} {x₁ : Qq.Quoted (Lean.Expr.sort x₀)} {x₂ : Qq.Quoted x₁} :
  @Qq.QuotedDefEq x₀ x₁ x₂ x₂
```

## c=428268 PresheafOfModules.braiding_hom_app  [theorem; Mathlib.Algebra.Category.ModuleCat.Presheaf.Monoidal]  L6 alpha n=180996 spans=9856/3924
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u_1}
  [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  {x₁ :
    @CategoryTheory.Functor.{v_1, u, u_1, u + 1} (Opposite.{u_1 + 1} x₀)
      (@CategoryTheory.Category.opposite.{v_1, u_1} x₀ inst_scmdb0) CommRingCat.{u}
      CommRingCat.instCategory.{u}}
  (x₂ x₃ :
    @PresheafOfModules.{u, v_1, u_1, u} x₀ inst_scmdb0
      (@CategoryTheory.Functor.comp.{v_1, u, u, u_1, u + 1, u + 1} (Opposite.{u_1 + 1} x₀)
        (@CategoryTheory.Category.opposite.{v_1, u_1} x₀ inst_scmdb0) CommRingCat.{u}
        CommRingCat.instCategory.{u} RingCat.{u} RingCat.instCategory.{u} x₁
        (@CategoryTheory.forget₂.{u, u, u + 1, u, u, u + 1, u} CommRingCat.{u}
          CommRingCat.instCategory.{u}
          (fun (x_scmdb0 x_scmdb1 : CommRingCat.{u}) ↦
            @RingHom.{u, u} (CommRingCat.carrier.{u} x_scmdb0) (CommRingCat.carrier.{u} x_scmdb1)
              (@Semiring.toNonAssocSemiring.{u} (CommRingCat.carrier.{u} x_scmdb0)
                (@CommSemiring.toSemiring.{u} (CommRingCat.carrier.{u} x_scmdb0)
                  (@CommRing.toCommSemiring.{u} (CommRingCat.carrier.{u} x_scmdb0)
                    (CommRingCat.commRing.{u} x_scmdb0))))
              (@Semiring.toNonAssocSemiring.{u} (CommRingCat.carrier.{u} x_scmdb1)
                (@CommSemiring.toSemiring.{u} (CommRingCat.carrier.{u} x_scmdb1)
                  (@CommRing.toCommSemiring.{u} (CommRingCat.carrier.{u} x_scmdb1)
                    (CommRingCat.commRing.{u} x_scmdb1)))))
          CommRingCat.carrier.{u}
          (fun (x_scmdb2 x_scmdb3 : CommRingCat.{u}) ↦
            @RingHom.instFunLike.{u, u} (CommRingCat.carrier.{u} x_scmdb2)
              (CommRingCat.carrier.{u} x_scmdb3)
              (@Semiring.toNonAssocSemiring.{u} (CommRingCat.carrier.{u} x_scmdb2)
                ((fun (x_scmdb4 : CommRingCat.{u}) ↦
                    @CommSemiring.toSemiring.{u} (CommRingCat.carrier.{u} x_scmdb4)
                      (@CommRing.toCommSemiring.{u} (CommRingCat.carrier.{u} x_scmdb4)
                        (CommRingCat.commRing.{u} x_scmdb4)))
                  x_scmdb2))
              (@Semiring.toNonAssocSemiring.{u} (CommRingCat.carrier.{u} x_scmdb3)
                (@CommSemiring.toSemiring.{u} (CommRingCat.carrier.{u} x_scmdb3)
                  (@CommRing.toCommSemiring.{u} (CommRingCat.carrier.{u} x_scmdb3)
                    (CommRingCat.commRing.{u} x_scmdb3)))))
          CommRingCat.instConcreteCategoryRingHomCarrier.{u} RingCat.{u} RingCat.instCategory.{u}
       
…[truncated]
```

## c=158018 ContinuousMap.Homotopy.apply_one_path  [theorem; Mathlib.AlgebraicTopology.FundamentalGroupoid.InducedMaps]  L6 alpha n=135354 spans=7527/4420
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ x₁ : TopCat.{u}}
  {x₂ x₃ :
    @ContinuousMap.{u, u} (TopCat.carrier.{u} x₀) (TopCat.carrier.{u} x₁) (TopCat.str.{u} x₀)
      (TopCat.str.{u} x₁)}
  (x₄ :
    @ContinuousMap.Homotopy.{u, u} (TopCat.carrier.{u} x₀) (TopCat.carrier.{u} x₁)
      (TopCat.str.{u} x₀) (TopCat.str.{u} x₁) x₂ x₃)
  {x₅ x₆ : TopCat.carrier.{u} x₀}
  (x₇ :
    @Quiver.Hom.{u, u}
      (@CategoryTheory.Bundled.α.{u, u + 1} CategoryTheory.Groupoid.{u, u}
        (@CategoryTheory.Functor.obj.{u, u, u + 1, u + 1} TopCat.{u} TopCat.instCategory.{u}
          CategoryTheory.Grpd.{u, u} CategoryTheory.Grpd.category.{u, u}
          FundamentalGroupoid.fundamentalGroupoidFunctor.{u} x₀))
      (@CategoryTheory.CategoryStruct.toQuiver.{u, u}
        (@CategoryTheory.Bundled.α.{u, u + 1} CategoryTheory.Groupoid.{u, u}
          (@CategoryTheory.Functor.obj.{u, u, u + 1, u + 1} TopCat.{u} TopCat.instCategory.{u}
            CategoryTheory.Grpd.{u, u} CategoryTheory.Grpd.category.{u, u}
            FundamentalGroupoid.fundamentalGroupoidFunctor.{u} x₀))
        (@CategoryTheory.Category.toCategoryStruct.{u, u}
          (@CategoryTheory.Bundled.α.{u, u + 1} CategoryTheory.Groupoid.{u, u}
            (@CategoryTheory.Functor.obj.{u, u, u + 1, u + 1} TopCat.{u} TopCat.instCategory.{u}
              CategoryTheory.Grpd.{u, u} CategoryTheory.Grpd.category.{u, u}
              FundamentalGroupoid.fundamentalGroupoidFunctor.{u} x₀))
          (@CategoryTheory.Groupoid.toCategory.{u, u}
            (@CategoryTheory.Bundled.α.{u, u + 1} CategoryTheory.Groupoid.{u, u}
              (@CategoryTheory.Functor.obj.{u, u, u + 1, u + 1} TopCat.{u} TopCat.instCategory.{u}
                CategoryTheory.Grpd.{u, u} CategoryTheory.Grpd.category.{u, u}
                FundamentalGroupoid.fundamentalGroupoidFunctor.{u} x₀))
            (CategoryTheory.Grpd.str'.{u, u}
              (@CategoryTheory.Functor.obj.{u, u, u + 1, u + 1} TopCat.{u} TopCat.instCategory.{u}
                CategoryTheory.Grpd.{u, u} CategoryTheory.Grpd.category.{u, u}
                FundamentalGroupoid.fundamentalGroupoidFunctor.{u} x₀)))))
      (@FundamentalGroupoid.fromTop.{u} x₀ x₅) (@FundamentalGroupoid.fromTop.{u} x₀ x₆)) :
  @Eq.{u + 1}
    (@Quiver.Hom.{u, u}
      (@CategoryTheory.Bundled.α.{u, u + 1} CategoryTheory.Groupoid.{u, u}
        (@CategoryTheory.Functor.obj.{u, u, u + 1, u + 1} TopCat.{u} TopCat.instCategory.{u}
          CategoryTheory.Grpd.{u, u} CategoryTheory.Grpd.category.{u, u}
          FundamentalGroupoi
…[truncated]
```

## c=64787 CategoryTheory.Center.ofBraided_δ_f  [theorem; Mathlib.CategoryTheory.Monoidal.Center]  L6 alpha n=6194 spans=375/75
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u₁}
  [inst_scmdb0 : CategoryTheory.Category.{v₁, u₁} x₀]
  [inst_scmdb1 : @CategoryTheory.MonoidalCategory.{v₁, u₁} x₀ inst_scmdb0]
  [inst_scmdb2 : @CategoryTheory.BraidedCategory.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1] (x₁ x₂ : x₀) :
  @Eq.{v₁ + 1}
    (@Quiver.Hom.{v₁, u₁} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v₁, u₁} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v₁, u₁} x₀ inst_scmdb0))
      (@Sigma.fst.{u₁, max u₁ v₁} x₀
        (fun (x_scmdb0 : x₀) ↦
          @CategoryTheory.HalfBraiding.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1 x_scmdb0)
        (@CategoryTheory.Functor.obj.{v₁, v₁, u₁, max u₁ v₁} x₀ inst_scmdb0
          (@CategoryTheory.Center.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)
          (@CategoryTheory.Center.instCategory.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)
          (@CategoryTheory.Center.ofBraided.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1 inst_scmdb2)
          (@CategoryTheory.MonoidalCategoryStruct.tensorObj.{v₁, u₁} x₀ inst_scmdb0
            (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v₁, u₁} x₀ inst_scmdb0
              inst_scmdb1)
            x₁ x₂)))
      (@Sigma.fst.{u₁, max u₁ v₁} x₀
        (fun (x_scmdb0 : x₀) ↦
          @CategoryTheory.HalfBraiding.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1 x_scmdb0)
        (@CategoryTheory.MonoidalCategoryStruct.tensorObj.{v₁, max u₁ v₁}
          (@CategoryTheory.Center.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)
          (@CategoryTheory.Center.instCategory.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)
          (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v₁, max u₁ v₁}
            (@CategoryTheory.Center.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)
            (@CategoryTheory.Center.instCategory.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)
            (@CategoryTheory.Center.instMonoidalCategory.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1))
          (@CategoryTheory.Functor.obj.{v₁, v₁, u₁, max u₁ v₁} x₀ inst_scmdb0
            (@CategoryTheory.Center.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)
            (@CategoryTheory.Center.instCategory.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)
            (@CategoryTheory.Center.ofBraided.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1 inst_scmdb2) x₁)
          (@CategoryTheory.Functor.obj.{v₁, v₁, u₁, max u₁ v₁} x₀ inst_scmdb0
            (@CategoryTheory.Center.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)
            (@CategoryTheory.Center.instCategory.{v₁, u₁} x₀ inst_scmdb0 inst_scmdb1)
            (@CategoryTheory.Center.ofBraided.{v₁, u₁} x₀ inst_scmdb0 inst_sc
…[truncated]
```

## c=215287 GroupFilterBasis.t2Space_iff  [theorem; Mathlib.Topology.Algebra.FilterBasis]  L6 alpha n=776 spans=78/22
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u} [inst_scmdb0 : Group.{u} x₀]
  [x₁ : TopologicalSpace.{u} x₀] (x₂ : @GroupFilterBasis.{u} x₀ inst_scmdb0)
  (h₀ :
    @Eq.{u + 1} (TopologicalSpace.{u} x₀) (@GroupFilterBasis.topology.{u} x₀ inst_scmdb0 x₂) x₁) :
  Iff (@T2Space.{u} x₀ x₁)
    (@Eq.{u + 1} (Set.{u} x₀)
      (@Set.sInter.{u} x₀
        (@FilterBasis.sets.{u} x₀ (@GroupFilterBasis.toFilterBasis.{u} x₀ inst_scmdb0 x₂)))
      (@Singleton.singleton.{u, u} x₀ (Set.{u} x₀) (@Set.instSingletonSet.{u} x₀)
        (@OfNat.ofNat.{u} x₀ (nat_lit 1)
          (@One.toOfNat1.{u} x₀
            (@InvOneClass.toOne.{u} x₀
              (@DivInvOneMonoid.toInvOneClass.{u} x₀
                (@DivisionMonoid.toDivInvOneMonoid.{u} x₀
                  (@Group.toDivisionMonoid.{u} x₀ inst_scmdb0))))))))
```

## c=38753 ArchimedeanClass.FiniteElement.val_one  [theorem; Mathlib.Algebra.Order.Ring.StandardPart]  L6 alpha n=15872 spans=883/232
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'elab_error'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u_1} [inst_scmdb0 : LinearOrder.{u_1} x₀]
  [inst_scmdb1 : Field.{u_1} x₀]
  [inst_scmdb2 :
    @IsOrderedRing.{u_1} x₀
      (@DivisionSemiring.toSemiring.{u_1} x₀
        (@Semifield.toDivisionSemiring.{u_1} x₀ (@Field.toSemifield.{u_1} x₀ inst_scmdb1)))
      (@SemilatticeInf.toPartialOrder.{u_1} x₀
        (@Lattice.toSemilatticeInf.{u_1} x₀
          (@DistribLattice.toLattice.{u_1} x₀
            (@instDistribLatticeOfLinearOrder.{u_1} x₀ inst_scmdb0))))] :
  @Eq.{u_1 + 1} x₀
    (@Subtype.val.{u_1 + 1} x₀
      (fun (x_scmdb0 : x₀) ↦
        @Membership.mem.{u_1, u_1} x₀ (@ValuationSubring.{u_1} x₀ inst_scmdb1)
          (@SetLike.instMembership.{u_1, u_1} (@ValuationSubring.{u_1} x₀ inst_scmdb1) x₀
            (@ValuationSubring.instSetLike.{u_1} x₀ inst_scmdb1))
          (@Valuation.valuationSubring.{u_1, u_1} x₀ inst_scmdb1
            (Multiplicative.{u_1}
              (OrderDual.{u_1}
                (@ArchimedeanClass.{u_1} x₀
                  (@Ring.toAddCommGroup.{u_1} x₀
                    (@CommRing.toRing.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb1)))
                  inst_scmdb0
                  (@ArchimedeanClass.FiniteElement._proof_1.{u_1} x₀ inst_scmdb0 inst_scmdb1
                    inst_scmdb2))))
            (@instLinearOrderedCommGroupWithZeroMultiplicativeOrderDualOfLinearOrderedAddCommGroupWithTop.{u_1}
              (@ArchimedeanClass.{u_1} x₀
                (@Ring.toAddCommGroup.{u_1} x₀
                  (@CommRing.toRing.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb1)))
                inst_scmdb0
                (@ArchimedeanClass.FiniteElement._proof_1.{u_1} x₀ inst_scmdb0 inst_scmdb1
                  inst_scmdb2))
              (@ArchimedeanClass.instLinearOrderedAddCommGroupWithTop.{u_1} x₀ inst_scmdb0
                inst_scmdb1 inst_scmdb2))
            (@DFunLike.coe.{u_1 + 1, u_1 + 1, u_1 + 1}
              (Equiv.{u_1 + 1, u_1 + 1}
                (@AddValuation.{u_1, u_1} x₀
                  (@CommRing.toRing.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb1))
                  (@ArchimedeanClass.{u_1} x₀
                    (@Ring.toAddCommGroup.{u_1} x₀
                      (@CommRing.toRing.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb1)))
                    inst_scmdb0
                    (@ArchimedeanClass.FiniteElement._proof_1.{u_1} x₀ inst_scmdb0 inst_scmdb1
                      inst_scmdb2))
                  (@ArchimedeanClass.instLinearOrderedAddCommMonoidWithTop.{u_1} x₀
…[truncated]
```

## c=81462 CategoryTheory.GrothendieckTopology.uliftYonedaOpCompCoyoneda_app_app  [theorem; Mathlib.CategoryTheory.Sites.Subcanonical]  L6 alpha n=152181 spans=5099/1843
tries: [[0, 'elab_error'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u}
  [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀]
  (x₁ : @CategoryTheory.GrothendieckTopology.{v, u} x₀ inst_scmdb0)
  [inst_scmdb1 : @CategoryTheory.GrothendieckTopology.Subcanonical.{v, u} x₀ inst_scmdb0 x₁]
  (x₂ : Opposite.{u + 1} x₀)
  (x₃ :
    @CategoryTheory.Sheaf.{v, max v v', u, max (v + 1) (v' + 1)} x₀ inst_scmdb0 x₁ (Type (max v v'))
      CategoryTheory.types.{max v v'}) :
  @Eq.{max (max (u + 1) (v + 1)) (v' + 1)}
    (@CategoryTheory.Iso.{max (max u v) v', max (max (u + 1) (v + 1)) (v' + 1)}
      (Type (max (max u v) v')) CategoryTheory.types.{max (max u v) v'}
      (@CategoryTheory.Functor.obj.{max (max u v) v', max (max u v) v',
            max (max u (v + 1)) (v' + 1), max (max (u + 1) (v + 1)) (v' + 1)}
        (@CategoryTheory.Sheaf.{v, max v v', u, max (v + 1) (v' + 1)} x₀ inst_scmdb0 x₁
          (Type (max v v')) CategoryTheory.types.{max v v'})
        (@CategoryTheory.ObjectProperty.FullSubcategory.category.{max (max u v) v',
              max (max u (v + 1)) (v' + 1)}
          (@CategoryTheory.Functor.{v, max v v', u, max (v + 1) (v' + 1)} (Opposite.{u + 1} x₀)
            (@CategoryTheory.Category.opposite.{v, u} x₀ inst_scmdb0) (Type (max v v'))
            CategoryTheory.types.{max v v'})
          (@CategoryTheory.Functor.category.{v, max v v', u, max (v + 1) (v' + 1)}
            (Opposite.{u + 1} x₀) (@CategoryTheory.Category.opposite.{v, u} x₀ inst_scmdb0)
            (Type (max v v')) CategoryTheory.types.{max v v'})
          (@CategoryTheory.Presheaf.IsSheaf.{v, max v v', u, max (v + 1) (v' + 1)} x₀ inst_scmdb0
            (Type (max v v')) CategoryTheory.types.{max v v'} x₁))
        (Type (max (max u v) v')) CategoryTheory.types.{max (max u v) v'}
        (@CategoryTheory.Functor.obj.{v, max (max u (v + 1)) (v' + 1), u,
              max (max (u + 1) (v + 1)) (v' + 1)}
          (Opposite.{u + 1} x₀) (@CategoryTheory.Category.opposite.{v, u} x₀ inst_scmdb0)
          (@CategoryTheory.Functor.{max (max u v) v', max (max u v) v',
                max (max u (v + 1)) (v' + 1), (max (max u v) v') + 1}
            (@CategoryTheory.Sheaf.{v, max v v', u, max (v + 1) (v' + 1)} x₀ inst_scmdb0 x₁
              (Type (max v v')) CategoryTheory.types.{max v v'})
            (@CategoryTheory.ObjectProperty.FullSubcategory.category.{max (max u v) v',
                  max (max u (v + 1)) (v' + 1)}
              (@CategoryTheory.Functor.{v, max v v', u, max (v + 1) (v' + 1)} (Opposite.{u + 1} x₀)
                (
…[truncated]
```

## c=220480 HolorIndex.cast_type  [theorem; Mathlib.Data.Holor]  L6 alpha n=800 spans=112/48
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ x₁ : List.{0} Nat} (x₂ : List.{0} Nat) (h₀ : @Eq.{1} (List.{0} Nat) x₀ x₁)
  (h₁ : @List.Forall₂.{0, 0} Nat Nat (fun (x₃ x₄ : Nat) ↦ @LT.lt.{0} Nat instLTNat x₃ x₄) x₂ x₀) :
  @Eq.{1} (List.{0} Nat)
    (@Subtype.val.{1} (List.{0} Nat)
      (fun (x_scmdb0 : List.{0} Nat) ↦
        @List.Forall₂.{0, 0} Nat Nat
          (fun (x_scmdb1 x_scmdb2 : Nat) ↦ @LT.lt.{0} Nat instLTNat x_scmdb1 x_scmdb2) x_scmdb0 x₁)
      (@cast.{1} (HolorIndex x₀) (HolorIndex x₁)
        (@congr_arg.{1, 2} (List.{0} Nat) Type x₀ x₁ HolorIndex h₀)
        (@Subtype.mk.{1} (List.{0} Nat)
          (fun (x_scmdb3 : List.{0} Nat) ↦
            @List.Forall₂.{0, 0} Nat Nat
              (fun (x_scmdb1 x_scmdb2 : Nat) ↦ @LT.lt.{0} Nat instLTNat x_scmdb1 x_scmdb2) x_scmdb3
              x₀)
          x₂ h₁)))
    x₂
```

## c=195220 Finset.intervalGapsWithin_succ_fst_of_lt  [theorem; Mathlib.Order.Interval.Finset.Gaps]  L6 alpha n=2743 spans=295/106
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u_1} [inst_scmdb0 : LinearOrder.{u_1} x₀]
  (x₁ : Finset.{u_1} (Prod.{u_1, u_1} x₀ x₀)) {x₂ : Nat}
  (h₀ : @Eq.{1} Nat (@Finset.card.{u_1} (Prod.{u_1, u_1} x₀ x₀) x₁) x₂) (x₃ x₄ : x₀) (x₅ : Nat)
  (h₁ : @LT.lt.{0} Nat instLTNat x₅ x₂) :
  @Eq.{u_1 + 1} x₀
    (@Prod.fst.{u_1, u_1} x₀ x₀
      (@Finset.intervalGapsWithin.{u_1} x₀ inst_scmdb0 x₁ x₂ h₀ x₃ x₄
        (@Nat.cast.{0}
          (Fin
            (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₂
              (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
          (@Fin.NatCast.instNatCast
            (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₂
              (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))
            (@instNeZeroNatHAdd_1 x₂ (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))
              (@Nat.instNeZeroSucc (@OfNat.ofNat.{0} Nat (nat_lit 0) (instOfNatNat (nat_lit 0))))))
          (Nat.succ x₅))))
    (@Prod.snd.{u_1, u_1} x₀ x₀
      (@DFunLike.coe.{u_1 + 1, 1, u_1 + 1}
        (@OrderEmbedding.{0, u_1} (Fin x₂) (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀)) (@instLEFin x₂)
          (@Preorder.toLE.{u_1} (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
            (@PartialOrder.toPreorder.{u_1} (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
              (@SemilatticeInf.toPartialOrder.{u_1} (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
                (@Lattice.toSemilatticeInf.{u_1} (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
                  (@DistribLattice.toLattice.{u_1} (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
                    (@instDistribLatticeOfLinearOrder.{u_1} (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
                      (@Prod.Lex.instLinearOrder.{u_1, u_1} x₀ x₀ inst_scmdb0 inst_scmdb0))))))))
        (Fin x₂) (fun (x_scmdb0 : Fin x₂) ↦ Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
        (@instFunLikeOrderEmbedding.{0, u_1} (Fin x₂) (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
          (@instLEFin x₂)
          (@Preorder.toLE.{u_1} (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
            (@PartialOrder.toPreorder.{u_1} (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
              (@SemilatticeInf.toPartialOrder.{u_1} (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
                (@Lattice.toSemilatticeInf.{u_1} (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
                  (@DistribLattice.toLattice.{u_1} (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
                    (@instDistribLatticeOfLinearOrder.{u_1} (Lex.{u_1} (Prod.{u_1, u_1} x₀ x₀))
                      (@Prod.Lex.instLinearOr
…[truncated]
```

## c=211483 Function.invFunOn_neg  [theorem; Mathlib.Data.Set.Function]  L6 alpha n=443 spans=62/12
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Set.{u_1} x₀} {x₃ : x₀ → x₁}
  {x₄ : x₁} [inst_scmdb0 : Nonempty.{u_1 + 1} x₀]
  (h₀ :
    Not
      (@Exists.{u_1 + 1} x₀ fun (x₅ : x₀) ↦
        And (@Membership.mem.{u_1, u_1} x₀ (Set.{u_1} x₀) (@Set.instMembership.{u_1} x₀) x₂ x₅)
          (@Eq.{u_2 + 1} x₁ (x₃ x₅) x₄))) :
  @Eq.{u_1 + 1} x₀ (@Function.invFunOn.{u_1, u_2} x₀ x₁ inst_scmdb0 x₃ x₂ x₄)
    (@Classical.choice.{u_1 + 1} x₀ inst_scmdb0)
```

## c=70958 CategoryTheory.ExponentiableMorphism.id_pushforward  [theorem; Mathlib.CategoryTheory.LocallyCartesianClosed.ExponentiableMorphism]  L6 alpha n=1087 spans=80/17
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u}
  [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀] (x₁ : x₀)
  [inst_scmdb1 :
    @CategoryTheory.ChosenPullbacksAlong.{v, u} x₀ inst_scmdb0 x₁ x₁
      (@CategoryTheory.CategoryStruct.id.{v, u} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v, u} x₀ inst_scmdb0) x₁)] :
  @Eq.{max (u + 1) (v + 1)}
    (@CategoryTheory.Functor.{v, v, max u v, max u v}
      (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
      (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁)
      (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
      (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁))
    (@CategoryTheory.ExponentiableMorphism.pushforward.{v, u} x₀ inst_scmdb0 x₁ x₁
      (@CategoryTheory.CategoryStruct.id.{v, u} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v, u} x₀ inst_scmdb0) x₁)
      inst_scmdb1 (@CategoryTheory.ExponentiableMorphism.id.{v, u} x₀ inst_scmdb0 x₁ inst_scmdb1))
    (@CategoryTheory.Functor.id.{v, max u v} (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
      (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁))
```

## c=718717 hasFDerivAt_list_prod'  [theorem; Mathlib.Analysis.Calculus.FDeriv.Mul]  L6 alpha n=58206 spans=3287/911
tries: [[0, 'elab_error'], [1, 'binder_info_mismatch'], [2, 'elab_error'], [3, 'binder_info_mismatch'], [4, 'binder_info_mismatch'], [5, 'binder_info_mismatch'], [6, 'alpha']]
```
{x₀ : Type u_1}
  [inst_scmdb0 : NontriviallyNormedField.{u_1} x₀] {x₁ : Type u_5} {x₂ : Type u_7}
  [inst_scmdb1 : NormedCommRing.{u_7} x₂]
  [inst_scmdb2 :
    @NormedAlgebra.{u_1, u_7} x₀ x₂ (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)
      (@SeminormedCommRing.toSeminormedRing.{u_7} x₂
        (@NormedCommRing.toSeminormedCommRing.{u_7} x₂ inst_scmdb1))]
  [Finite.{u_5 + 1} x₁] {x₃ : List.{u_5} x₁} {x₄ : x₁ → x₂} :
  @HasFDerivAt.{u_1, max u_7 u_5, u_7} x₀ inst_scmdb0 (x₁ → x₂)
    (@Pi.addCommGroup.{u_5, u_7} x₁ (fun (x_scmdb1 : x₁) ↦ x₂) fun (x_scmdb2 : x₁) ↦
      @Ring.toAddCommGroup.{u_7} x₂
        (@CommRing.toRing.{u_7} x₂ (@NormedCommRing.toCommRing.{u_7} x₂ inst_scmdb1)))
    (@Pi.Function.module.{u_5, u_1, u_7} x₁ x₀ x₂
      (@DivisionSemiring.toSemiring.{u_1} x₀
        (@Semifield.toDivisionSemiring.{u_1} x₀
          (@Field.toSemifield.{u_1} x₀
            (@NormedField.toField.{u_1} x₀
              (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)))))
      (@Semiring.toAddCommMonoid.{u_7} x₂
        (@Ring.toSemiring.{u_7} x₂
          (@CommRing.toRing.{u_7} x₂ (@NormedCommRing.toCommRing.{u_7} x₂ inst_scmdb1))))
      (@NormedSpace.toModule.{u_1, u_7} x₀ x₂
        (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)
        (@NonUnitalSeminormedRing.toSeminormedAddCommGroup.{u_7} x₂
          (@NonUnitalSeminormedCommRing.toNonUnitalSeminormedRing.{u_7} x₂
            (@SeminormedCommRing.toNonUnitalSeminormedCommRing.{u_7} x₂
              (@NormedCommRing.toSeminormedCommRing.{u_7} x₂ inst_scmdb1))))
        (@NormedAlgebra.toNormedSpace.{u_1, u_7} x₀ x₂
          (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)
          (@SeminormedCommRing.toSeminormedRing.{u_7} x₂
            (@NormedCommRing.toSeminormedCommRing.{u_7} x₂ inst_scmdb1))
          inst_scmdb2)))
    (@Pi.topologicalSpace.{u_7, u_5} x₁ (fun (x_scmdb1 : x₁) ↦ x₂) fun (x_scmdb3 : x₁) ↦
      @UniformSpace.toTopologicalSpace.{u_7} x₂
        (@PseudoMetricSpace.toUniformSpace.{u_7} x₂
          (@SeminormedRing.toPseudoMetricSpace.{u_7} x₂
            (@SeminormedCommRing.toSeminormedRing.{u_7} x₂
              (@NormedCommRing.toSeminormedCommRing.{u_7} x₂ inst_scmdb1)))))
    x₂
    (@Ring.toAddCommGroup.{u_7} x₂
      (@CommRing.toRing.{u_7} x₂ (@NormedCommRing.toCommRing.{u_7} x₂ inst_scmdb1)))
    (@NormedSpace.toModule.{u_1, u_7} x₀ x₂
      (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)
    
…[truncated]
```

## c=355730 MeasureTheory.Measure.nullSingletonClass_hausdorff  [theorem; Mathlib.MeasureTheory.Measure.Hausdorff]  L6 alpha n=622 spans=52/17
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
(x₀ : Type u_2)
  [inst_scmdb0 : EMetricSpace.{u_2} x₀] [inst_scmdb1 : MeasurableSpace.{u_2} x₀]
  [inst_scmdb2 :
    @BorelSpace.{u_2} x₀
      (@UniformSpace.toTopologicalSpace.{u_2} x₀
        (@PseudoEMetricSpace.toUniformSpace.{u_2} x₀
          (@EMetricSpace.toPseudoEMetricSpace.{u_2} x₀ inst_scmdb0)))
      inst_scmdb1]
  {x₁ : Real}
  (h₀ :
    @LT.lt.{0} Real Real.instLT
      (@OfNat.ofNat.{0} Real (nat_lit 0) (@Zero.toOfNat0.{0} Real Real.instZero)) x₁) :
  @MeasureTheory.NullSingletonClass.{u_2} x₀ inst_scmdb1
    (@MeasureTheory.Measure.hausdorffMeasure.{u_2} x₀ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₁)
```

## c=359818 MeasureTheory.eventuallyConst_inv_set_ae  [theorem; Mathlib.MeasureTheory.Group.Prod]  L6 alpha n=1848 spans=147/40
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u_1}
  [inst_scmdb0 : MeasurableSpace.{u_1} x₀] [inst_scmdb1 : Group.{u_1} x₀]
  [@MeasurableMul₂.{u_1} x₀ inst_scmdb0
      (@MulOne.toMul.{u_1} x₀
        (@MulOneClass.toMulOne.{u_1} x₀
          (@Monoid.toMulOneClass.{u_1} x₀
            (@DivInvMonoid.toMonoid.{u_1} x₀ (@Group.toDivInvMonoid.{u_1} x₀ inst_scmdb1)))))]
  (x₁ : @MeasureTheory.Measure.{u_1} x₀ inst_scmdb0)
  [@MeasureTheory.SFinite.{u_1} x₀ inst_scmdb0 x₁] {x₂ : Set.{u_1} x₀}
  [@MeasurableInv.{u_1} x₀
      (@InvOneClass.toInv.{u_1} x₀
        (@DivInvOneMonoid.toInvOneClass.{u_1} x₀
          (@DivisionMonoid.toDivInvOneMonoid.{u_1} x₀
            (@Group.toDivisionMonoid.{u_1} x₀ inst_scmdb1))))
      inst_scmdb0]
  [@MeasureTheory.Measure.IsMulLeftInvariant.{u_1} x₀ inst_scmdb0
      (@MulOne.toMul.{u_1} x₀
        (@MulOneClass.toMulOne.{u_1} x₀
          (@Monoid.toMulOneClass.{u_1} x₀
            (@DivInvMonoid.toMonoid.{u_1} x₀ (@Group.toDivInvMonoid.{u_1} x₀ inst_scmdb1)))))
      x₁] :
  Iff
    (@Filter.EventuallyConst.{u_1, 0} x₀ Prop
      (@Inv.inv.{u_1} (Set.{u_1} x₀)
        (@Set.inv.{u_1} x₀
          (@InvOneClass.toInv.{u_1} x₀
            (@DivInvOneMonoid.toInvOneClass.{u_1} x₀
              (@DivisionMonoid.toDivInvOneMonoid.{u_1} x₀
                (@Group.toDivisionMonoid.{u_1} x₀ inst_scmdb1)))))
        x₂)
      (@MeasureTheory.ae.{u_1, u_1} x₀ (@MeasureTheory.Measure.{u_1} x₀ inst_scmdb0)
        (@MeasureTheory.Measure.instFunLike.{u_1} x₀ inst_scmdb0)
        (@MeasureTheory.Measure.instOuterMeasureClass.{u_1} x₀ inst_scmdb0) x₁))
    (@Filter.EventuallyConst.{u_1, 0} x₀ Prop x₂
      (@MeasureTheory.ae.{u_1, u_1} x₀ (@MeasureTheory.Measure.{u_1} x₀ inst_scmdb0)
        (@MeasureTheory.Measure.instFunLike.{u_1} x₀ inst_scmdb0)
        (@MeasureTheory.Measure.instOuterMeasureClass.{u_1} x₀ inst_scmdb0) x₁))
```

## c=713639 eq_borel_upgradeStandardBorel  [theorem; Mathlib.MeasureTheory.Constructions.Polish.Basic]  L6 alpha n=318 spans=28/7
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
(x₀ : Type u_1) [inst_scmdb0 : MeasurableSpace.{u_1} x₀]
  [inst_scmdb1 : @StandardBorelSpace.{u_1} x₀ inst_scmdb0] :
  @Eq.{u_1 + 1} (MeasurableSpace.{u_1} x₀) inst_scmdb0
    (@borel.{u_1} x₀
      (@UpgradedStandardBorel.toTopologicalSpace.{u_1} x₀
        (@upgradeStandardBorel.{u_1} x₀ inst_scmdb0 inst_scmdb1)))
```

## c=247586 IsLocalization.localization_isScalarTower_of_submonoid_le  [theorem; Mathlib.RingTheory.Localization.LocalizationLocalization]  L6 alpha n=2228 spans=181/40
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u_1}
  [inst_scmdb0 : CommSemiring.{u_1} x₀] (x₁ : Type u_2) [inst_scmdb1 : CommSemiring.{u_2} x₁]
  [inst_scmdb2 :
    @Algebra.{u_1, u_2} x₀ x₁ inst_scmdb0 (@CommSemiring.toSemiring.{u_2} x₁ inst_scmdb1)]
  (x₂ : Type u_3) [inst_scmdb3 : CommSemiring.{u_3} x₂]
  [inst_scmdb4 :
    @Algebra.{u_1, u_3} x₀ x₂ inst_scmdb0 (@CommSemiring.toSemiring.{u_3} x₂ inst_scmdb3)]
  (x₃ x₄ :
    @Submonoid.{u_1} x₀
      (@MulZeroOneClass.toMulOneClass.{u_1} x₀
        (@instMulZeroOneClassOfSemiring.{u_1} x₀ (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0))))
  (h₀ :
    @LE.le.{u_1}
      (@Submonoid.{u_1} x₀
        (@MulZeroOneClass.toMulOneClass.{u_1} x₀
          (@instMulZeroOneClassOfSemiring.{u_1} x₀
            (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0))))
      (@Preorder.toLE.{u_1}
        (@Submonoid.{u_1} x₀
          (@MulZeroOneClass.toMulOneClass.{u_1} x₀
            (@instMulZeroOneClassOfSemiring.{u_1} x₀
              (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0))))
        (@PartialOrder.toPreorder.{u_1}
          (@Submonoid.{u_1} x₀
            (@MulZeroOneClass.toMulOneClass.{u_1} x₀
              (@instMulZeroOneClassOfSemiring.{u_1} x₀
                (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0))))
          (@Submonoid.instPartialOrder.{u_1} x₀
            (@MulZeroOneClass.toMulOneClass.{u_1} x₀
              (@instMulZeroOneClassOfSemiring.{u_1} x₀
                (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0))))))
      x₃ x₄)
  [inst_scmdb5 : @IsLocalization.{u_1, u_2} x₀ inst_scmdb0 x₃ x₁ inst_scmdb1 inst_scmdb2]
  [inst_scmdb6 : @IsLocalization.{u_1, u_3} x₀ inst_scmdb0 x₄ x₂ inst_scmdb3 inst_scmdb4] :
  @IsScalarTower.{u_1, u_2, u_3} x₀ x₁ x₂
    (@Algebra.toSMul.{u_1, u_2} x₀ x₁ inst_scmdb0 (@CommSemiring.toSemiring.{u_2} x₁ inst_scmdb1)
      inst_scmdb2)
    (@Algebra.toSMul.{u_2, u_3} x₁ x₂ inst_scmdb1 (@CommSemiring.toSemiring.{u_3} x₂ inst_scmdb3)
      (@IsLocalization.localizationAlgebraOfSubmonoidLe.{u_1, u_2, u_3} x₀ inst_scmdb0 x₁
        inst_scmdb1 inst_scmdb2 x₂ inst_scmdb3 inst_scmdb4 x₃ x₄ h₀ inst_scmdb5 inst_scmdb6))
    (@Algebra.toSMul.{u_1, u_3} x₀ x₂ inst_scmdb0 (@CommSemiring.toSemiring.{u_3} x₂ inst_scmdb3)
      inst_scmdb4)
```

## c=540958 TopCat.piIsoPi_inv_π_apply  [theorem; Mathlib.Topology.Category.TopCat.Limits.Products]  L6 alpha n=15264 spans=832/302
tries: [[0, 'binder_info_mismatch'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'binder_info_mismatch'], [4, 'binder_info_mismatch'], [5, 'binder_info_mismatch'], [6, 'alpha']]
```
{x₀ : Type v} (x₁ : x₀ → TopCat.{max v u}) (x₂ : x₀)
  (x₃ : (x₄ : x₀) → TopCat.carrier.{max u v} (x₁ x₄)) :
  @Eq.{max (u + 1) (v + 1)} (TopCat.carrier.{max u v} (x₁ x₂))
    (@DFunLike.coe.{(max u v) + 1, (max u v) + 1, (max u v) + 1}
      ((fun (x_scmdb0 x_scmdb1 : TopCat.{max u v}) ↦
          @ContinuousMap.{max u v, max u v} (TopCat.carrier.{max u v} x_scmdb0)
            (TopCat.carrier.{max u v} x_scmdb1) (TopCat.str.{max u v} x_scmdb0)
            (TopCat.str.{max u v} x_scmdb1))
        (@CategoryTheory.Limits.piObj.{v, max u v, max (u + 1) (v + 1)} x₀ TopCat.{max v u}
          TopCat.instCategory.{max u v} x₁
          (@CategoryTheory.Limits.instHasLimitOfHasLimitsOfShape.{v, v, max u v,
                max (u + 1) (v + 1)}
            TopCat.{max v u} TopCat.instCategory.{max u v} (CategoryTheory.Discrete.{v} x₀)
            (CategoryTheory.discreteCategory.{v} x₀)
            (@TopCat.topCat_hasLimitsOfShape.{v, v, max u v} (CategoryTheory.Discrete.{v} x₀)
              (CategoryTheory.discreteCategory.{v} x₀)
              (@CategoryTheory.instSmallDiscrete.{max u v, v} x₀
                (@UnivLE.small.{v, max u v} (@univLE_of_max.{v, max u v} UnivLE.self.{max u v})
                  x₀)))
            (@CategoryTheory.Discrete.functor.{max u v, v, max (u + 1) (v + 1)} TopCat.{max v u}
              TopCat.instCategory.{max u v} x₀ x₁)))
        (x₁ x₂))
      (TopCat.carrier.{max u v}
        (@CategoryTheory.Limits.piObj.{v, max u v, max (u + 1) (v + 1)} x₀ TopCat.{max v u}
          TopCat.instCategory.{max u v} x₁
          (@CategoryTheory.Limits.instHasLimitOfHasLimitsOfShape.{v, v, max u v,
                max (u + 1) (v + 1)}
            TopCat.{max v u} TopCat.instCategory.{max u v} (CategoryTheory.Discrete.{v} x₀)
            (CategoryTheory.discreteCategory.{v} x₀)
            (@TopCat.topCat_hasLimitsOfShape.{v, v, max u v} (CategoryTheory.Discrete.{v} x₀)
              (CategoryTheory.discreteCategory.{v} x₀)
              (@CategoryTheory.instSmallDiscrete.{max u v, v} x₀
                (@UnivLE.small.{v, max u v} (@univLE_of_max.{v, max u v} UnivLE.self.{max u v})
                  x₀)))
            (@CategoryTheory.Discrete.functor.{max u v, v, max (u + 1) (v + 1)} TopCat.{max v u}
              TopCat.instCategory.{max u v} x₀ x₁))))
      (fun
          (x_scmdb2 :
            TopCat.carrier.{max u v}
              (@CategoryTheory.Limits.piObj.{v, max u v, max (u + 1) (v + 1)} x₀ TopCat.{max v u}
                TopCat.
…[truncated]
```

## c=129233 CategoryTheory.bot_apply  [theorem; Mathlib.CategoryTheory.Sites.Sieves]  L6 alpha n=2145 spans=140/37
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u₁} [inst_scmdb0 : CategoryTheory.Category.{v₁, u₁} x₀]
  {x₁ x₂ : x₀}
  (x₃ :
    @Quiver.Hom.{v₁, u₁} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v₁, u₁} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v₁, u₁} x₀ inst_scmdb0))
      x₂ x₁) :
  Iff
    (@Bot.bot.{max u₁ v₁} (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
      (@OrderBot.toBot.{max u₁ v₁} (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
        (@Preorder.toLE.{max u₁ v₁} (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
          (@PartialOrder.toPreorder.{max u₁ v₁}
            (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
            (@SemilatticeSup.toPartialOrder.{max u₁ v₁}
              (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
              (@Lattice.toSemilatticeSup.{max u₁ v₁}
                (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
                (@CompleteLattice.toLattice.{max u₁ v₁}
                  (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
                  (@CategoryTheory.instCompleteLatticePresieve.{u₁, v₁} x₀ inst_scmdb0 x₁))))))
        (@BoundedOrder.toOrderBot.{max u₁ v₁} (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
          (@Preorder.toLE.{max u₁ v₁} (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
            (@PartialOrder.toPreorder.{max u₁ v₁}
              (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
              (@SemilatticeSup.toPartialOrder.{max u₁ v₁}
                (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
                (@Lattice.toSemilatticeSup.{max u₁ v₁}
                  (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
                  (@CompleteLattice.toLattice.{max u₁ v₁}
                    (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
                    (@CategoryTheory.instCompleteLatticePresieve.{u₁, v₁} x₀ inst_scmdb0 x₁))))))
          (@CompleteLattice.toBoundedOrder.{max u₁ v₁}
            (@CategoryTheory.Presieve.{v₁, u₁} x₀ inst_scmdb0 x₁)
            (@CategoryTheory.instCompleteLatticePresieve.{u₁, v₁} x₀ inst_scmdb0 x₁))))
      x₂ x₃)
    False
```

## c=643637 _private.Mathlib.Computability.Primrec.List.0.list_reverse'  [theorem; Mathlib.Computability.Primrec.List]  L6 alpha n=577 spans=65/20
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u_2} [inst_scmdb0 : Primcodable.{u_2} x₀]
  (h₀ :
    Nat.Primrec fun (x₁ : Nat) ↦
      @Encodable.encode.{u_2} (Option.{u_2} (List.{u_2} x₀))
        (@Option.encodable.{u_2} (List.{u_2} x₀)
          (@List.encodable.{u_2} x₀ (@Primcodable.toEncodable.{u_2} x₀ inst_scmdb0)))
        (@Encodable.decode.{u_2} (List.{u_2} x₀)
          (@List.encodable.{u_2} x₀ (@Primcodable.toEncodable.{u_2} x₀ inst_scmdb0)) x₁)) :
  @Primrec.{u_2, u_2} (List.{u_2} x₀) (List.{u_2} x₀) (@prim.{u_2} x₀ inst_scmdb0 h₀)
    (@prim.{u_2} x₀ inst_scmdb0 h₀) (@List.reverse.{u_2} x₀)
```

## c=85299 CategoryTheory.Iso.eHomCongr_inv_comp  [theorem; Mathlib.CategoryTheory.Enriched.HomCongr]  L6 alpha n=30964 spans=1640/317
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
(x₀ : Type u')
  [inst_scmdb0 : CategoryTheory.Category.{v', u'} x₀]
  [inst_scmdb1 : @CategoryTheory.MonoidalCategory.{v', u'} x₀ inst_scmdb0] {x₁ : Type u}
  [inst_scmdb2 : CategoryTheory.Category.{v, u} x₁]
  [inst_scmdb3 :
    @CategoryTheory.EnrichedOrdinaryCategory.{v', v, u, u'} x₀ inst_scmdb0 inst_scmdb1 x₁
      inst_scmdb2]
  {x₂ x₃ x₄ x₅ x₆ x₇ : x₁} (x₈ : @CategoryTheory.Iso.{v, u} x₁ inst_scmdb2 x₂ x₅)
  (x₉ : @CategoryTheory.Iso.{v, u} x₁ inst_scmdb2 x₃ x₆)
  (x₁₀ : @CategoryTheory.Iso.{v, u} x₁ inst_scmdb2 x₄ x₇)
  (x₁₁ :
    @Quiver.Hom.{v, u} x₁
      (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₁
        (@CategoryTheory.Category.toCategoryStruct.{v, u} x₁ inst_scmdb2))
      x₅ x₆)
  (x₁₂ :
    @Quiver.Hom.{v, u} x₁
      (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₁
        (@CategoryTheory.Category.toCategoryStruct.{v, u} x₁ inst_scmdb2))
      x₆ x₇) :
  @Eq.{v' + 1}
    (@Quiver.Hom.{v', u'} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v', u'} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v', u'} x₀ inst_scmdb0))
      (@CategoryTheory.MonoidalCategoryStruct.tensorUnit.{v', u'} x₀ inst_scmdb0
        (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v', u'} x₀ inst_scmdb0
          inst_scmdb1))
      (@CategoryTheory.EnrichedCategory.Hom.{v', u', u} x₀ inst_scmdb0 inst_scmdb1 x₁
        (@CategoryTheory.EnrichedOrdinaryCategory.toEnrichedCategory.{v', v, u, u'} x₀ inst_scmdb0
          inst_scmdb1 x₁ inst_scmdb2 inst_scmdb3)
        x₂ x₄))
    (@CategoryTheory.CategoryStruct.comp.{v', u'} x₀
      (@CategoryTheory.Category.toCategoryStruct.{v', u'} x₀ inst_scmdb0)
      (@CategoryTheory.MonoidalCategoryStruct.tensorUnit.{v', u'} x₀ inst_scmdb0
        (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v', u'} x₀ inst_scmdb0
          inst_scmdb1))
      (@CategoryTheory.EnrichedCategory.Hom.{v', u', u} x₀ inst_scmdb0 inst_scmdb1 x₁
        (@CategoryTheory.EnrichedOrdinaryCategory.toEnrichedCategory.{v', v, u, u'} x₀ inst_scmdb0
          inst_scmdb1 x₁ inst_scmdb2 inst_scmdb3)
        x₅ x₇)
      (@CategoryTheory.EnrichedCategory.Hom.{v', u', u} x₀ inst_scmdb0 inst_scmdb1 x₁
        (@CategoryTheory.EnrichedOrdinaryCategory.toEnrichedCategory.{v', v, u, u'} x₀ inst_scmdb0
          inst_scmdb1 x₁ inst_scmdb2 inst_scmdb3)
        x₂ x₄)
      (@DFunLike.coe.{max (v' + 1) (v + 1), v + 1, v' + 1}
        (Equiv.{v + 1, v' + 1}
          (@Quiver.Hom.{v, u} x₁
            (@CategoryTheory.Cat
…[truncated]
```

## c=245244 IsFractionRing.semilinearEquivOfRingEquiv_symm_apply  [theorem; Mathlib.RingTheory.Localization.FractionRing]  L6 alpha n=68252 spans=4328/1266
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u_8}
  {x₁ : Type u_9} (x₂ : Type u_10) (x₃ : Type u_11) [inst_scmdb0 : CommRing.{u_8} x₀]
  [inst_scmdb1 : CommRing.{u_9} x₁] [inst_scmdb2 : CommRing.{u_10} x₂]
  [inst_scmdb3 : CommRing.{u_11} x₃]
  [inst_scmdb4 :
    @Algebra.{u_8, u_10} x₀ x₂ (@CommRing.toCommSemiring.{u_8} x₀ inst_scmdb0)
      (@CommSemiring.toSemiring.{u_10} x₂ (@CommRing.toCommSemiring.{u_10} x₂ inst_scmdb2))]
  [inst_scmdb5 :
    @IsFractionRing.{u_8, u_10} x₀ (@CommRing.toCommSemiring.{u_8} x₀ inst_scmdb0) x₂
      (@CommRing.toCommSemiring.{u_10} x₂ inst_scmdb2) inst_scmdb4]
  [inst_scmdb6 :
    @Algebra.{u_9, u_11} x₁ x₃ (@CommRing.toCommSemiring.{u_9} x₁ inst_scmdb1)
      (@CommSemiring.toSemiring.{u_11} x₃ (@CommRing.toCommSemiring.{u_11} x₃ inst_scmdb3))]
  [inst_scmdb7 :
    @IsFractionRing.{u_9, u_11} x₁ (@CommRing.toCommSemiring.{u_9} x₁ inst_scmdb1) x₃
      (@CommRing.toCommSemiring.{u_11} x₃ inst_scmdb3) inst_scmdb6]
  (x₄ :
    @RingEquiv.{u_8, u_9} x₀ x₁
      (@Distrib.toMul.{u_8} x₀
        (@instDistribOfSemiring.{u_8} x₀
          (@CommSemiring.toSemiring.{u_8} x₀ (@CommRing.toCommSemiring.{u_8} x₀ inst_scmdb0))))
      (@Distrib.toMul.{u_9} x₁
        (@instDistribOfSemiring.{u_9} x₁
          (@CommSemiring.toSemiring.{u_9} x₁ (@CommRing.toCommSemiring.{u_9} x₁ inst_scmdb1))))
      (@Distrib.toAdd.{u_8} x₀
        (@instDistribOfSemiring.{u_8} x₀
          (@CommSemiring.toSemiring.{u_8} x₀ (@CommRing.toCommSemiring.{u_8} x₀ inst_scmdb0))))
      (@Distrib.toAdd.{u_9} x₁
        (@instDistribOfSemiring.{u_9} x₁
          (@CommSemiring.toSemiring.{u_9} x₁ (@CommRing.toCommSemiring.{u_9} x₁ inst_scmdb1)))))
  (x₅ : x₃) :
  @Eq.{u_10 + 1} x₂
    (@DFunLike.coe.{max (u_10 + 1) (u_11 + 1), u_11 + 1, u_10 + 1}
      (@LinearEquiv.{u_9, u_8, u_11, u_10} x₁ x₀
        (@CommSemiring.toSemiring.{u_9} x₁ (@CommRing.toCommSemiring.{u_9} x₁ inst_scmdb1))
        (@CommSemiring.toSemiring.{u_8} x₀ (@CommRing.toCommSemiring.{u_8} x₀ inst_scmdb0))
        (@RingHomClass.toRingHom.{max u_8 u_9, u_9, u_8}
          (@RingEquiv.{u_9, u_8} x₁ x₀
            (@Distrib.toMul.{u_9} x₁
              (@instDistribOfSemiring.{u_9} x₁
                (@CommSemiring.toSemiring.{u_9} x₁
                  (@CommRing.toCommSemiring.{u_9} x₁ inst_scmdb1))))
            (@Distrib.toMul.{u_8} x₀
              (@instDistribOfSemiring.{u_8} x₀
                (@CommSemiring.toSemiring.{u_8} x₀
                  (@CommRing.toCommSemiring.{u_8} x₀ inst_scmdb0))))
            (@Distr
…[truncated]
```
