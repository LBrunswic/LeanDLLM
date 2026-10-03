

# sig|alpha

## c=87932 CategoryTheory.Limits.CategoricalPullback.functorEquiv_inverse_map_app_fst  [theorem; Mathlib.CategoryTheory.Limits.Shapes.Pullback.Categorical.Basic]  L6 alpha n=40576 spans=2387/243
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u₁} {x₁ : Type u₂} {x₂ : Type u₃} [inst_scmdb0 : CategoryTheory.Category.{v₁, u₁} x₀]
  [inst_scmdb1 : CategoryTheory.Category.{v₂, u₂} x₁]
  [inst_scmdb2 : CategoryTheory.Category.{v₃, u₃} x₂]
  (x₃ : @CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ inst_scmdb0 x₁ inst_scmdb1)
  (x₄ : @CategoryTheory.Functor.{v₃, v₂, u₃, u₂} x₂ inst_scmdb2 x₁ inst_scmdb1) (x₅ : Type u₄)
  [inst_scmdb3 : CategoryTheory.Category.{v₄, u₄} x₅]
  {x₆ x₇ :
    @CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.{v₁, v₂, v₃, v₄, u₁, u₂, u₃, u₄} x₀ x₁
      x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3}
  (x₈ :
    @Quiver.Hom.{max (max u₄ v₁) v₃, max (max (max (max (max (max u₁ u₃) u₄) v₁) v₂) v₃) v₄}
      (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.{v₁, v₂, v₃, v₄, u₁, u₂, u₃, u₄} x₀
        x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3)
      (@CategoryTheory.CategoryStruct.toQuiver.{max (max u₄ v₁) v₃,
            max (max (max (max (max (max u₁ u₃) u₄) v₁) v₂) v₃) v₄}
        (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.{v₁, v₂, v₃, v₄, u₁, u₂, u₃, u₄}
          x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3)
        (@CategoryTheory.Category.toCategoryStruct.{max (max u₄ v₁) v₃,
              max (max (max (max (max (max u₁ u₃) u₄) v₁) v₂) v₃) v₄}
          (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.{v₁, v₂, v₃, v₄, u₁, u₂, u₃, u₄}
            x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3)
          (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.instCategory.{v₁, v₂, v₃, v₄,
                u₁, u₂, u₃, u₄}
            x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3)))
      x₆ x₇)
  (x₉ : x₅) :
  @Eq.{v₁ + 1}
    (@Quiver.Hom.{v₁, u₁} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v₁, u₁} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v₁, u₁} x₀ inst_scmdb0))
      (@CategoryTheory.Functor.obj.{v₄, v₁, u₄, u₁} x₅ inst_scmdb3 x₀ inst_scmdb0
        (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.fst.{v₁, v₂, v₃, v₄, u₁, u₂, u₃,
              u₄}
          x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmdb3 x₆)
        x₉)
      (@CategoryTheory.Functor.obj.{v₄, v₁, u₄, u₁} x₅ inst_scmdb3 x₀ inst_scmdb0
        (@CategoryTheory.Limits.CategoricalPullback.CatCommSqOver.fst.{v₁, v₂, v₃, v₄, u₁, u₂, u₃,
              u₄}
          x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃ x₄ x₅ inst_scmd
…[truncated]
```

## c=352029 MeasureTheory.ExistsSeqTendstoAe.seqTendstoAeSeq.congr_simp  [theorem; Mathlib.MeasureTheory.Function.ConvergenceInMeasure]  L1 alpha n=976 spans=116/27
tries: [[0, 'binder_info_mismatch'], [1, 'alpha']]
```
{x₀ : Type u_1}
  {x₁ : Type u_4} {x₂ : MeasurableSpace x₀} {x₃ x₄ : MeasureTheory.Measure x₀} (h₀ : x₃ = x₄)
  [PseudoEMetricSpace x₁] {x₅ x₆ : ℕ → x₀ → x₁} (h₁ : x₅ = x₆) {x₇ x₈ : x₀ → x₁} (h₂ : x₇ = x₈)
  (h₃ : MeasureTheory.TendstoInMeasure x₃ x₅ Filter.atTop x₇) (x₉ x₁₀ : ℕ) :
  x₉ = x₁₀ →
    MeasureTheory.ExistsSeqTendstoAe.seqTendstoAeSeq h₃ x₉ =
      MeasureTheory.ExistsSeqTendstoAe.seqTendstoAeSeq (g := x₈)
        (Eq.ndrec (a := x₃) (motive := fun {x_scmdb3 : MeasureTheory.Measure x₀} ↦
          MeasureTheory.TendstoInMeasure x_scmdb3 x₆ Filter.atTop x₈)
          (Eq.ndrec (a := x₅) (motive := fun {x_scmdb6 : ℕ → x₀ → x₁} ↦
              MeasureTheory.TendstoInMeasure x₃ x_scmdb6 Filter.atTop x₈)
              (Eq.ndrec (motive := fun {x_scmdb8 : x₀ → x₁} ↦
                MeasureTheory.TendstoInMeasure x₃ x₅ Filter.atTop x_scmdb8) h₃ h₂)
              h₁ :
            MeasureTheory.TendstoInMeasure x₃ x₆ Filter.atTop x₈)
          h₀)
        x₁₀
```

## c=464514 SeminormedRing.toNonUnitalSeminormedRing  [instance; Mathlib.Analysis.Normed.Ring.Basic]  L0 alpha n=71 spans=9/2
tries: [[0, 'alpha']]
```
{x₀ : Type u_2} [x₁ : SeminormedRing x₀] :
  NonUnitalSeminormedRing x₀
```

## c=444418 RatFunc.instAlgebraOfPolynomial  [instance; Mathlib.FieldTheory.RatFunc.Basic]  L0 alpha n=122 spans=24/7
tries: [[0, 'alpha']]
```
(x₀ : Type u) [CommRing x₀] [IsDomain x₀] (x₁ : Type u_1)
  [CommSemiring x₁] [Algebra x₁ x₀[X]] : Algebra x₁ (RatFunc x₀)
```

## c=321904 List.append_right_eq_self  [theorem; Init.Data.List.Lemmas]  L0 alpha n=59 spans=17/7
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ x₂ : List x₀} : x₁ ++ x₂ = x₁ ↔ x₂ = []
```

## c=418096 PiLp.instNorm  [instance; Mathlib.Analysis.Normed.Lp.PiLp]  L0 alpha n=110 spans=25/5
tries: [[0, 'alpha']]
```
(x₀ : ℝ≥0∞) {x₁ : Type u_2} (x₂ : x₁ → Type u_4) [Fintype x₁]
  [(x₃ : x₁) → Norm (x₂ x₃)] : Norm (PiLp x₀ x₂)
```

## c=355785 MeasureTheory.Measure.pi_noAtoms'  [theorem; Mathlib.MeasureTheory.Constructions.Pi]  L0 alpha n=333 spans=51/8
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ : x₀ → Type u_3} [Fintype x₀]
  [(x₂ : x₀) → MeasurableSpace (x₁ x₂)] {x₃ : (x₄ : x₀) → MeasureTheory.Measure (x₁ x₄)}
  [∀ (x₅ : x₀), MeasureTheory.SigmaFinite (x₃ x₅)] [h₀ : Nonempty x₀]
  [∀ (x₆ : x₀), MeasureTheory.NullSingletonClass (x₃ x₆)] :
  MeasureTheory.NullSingletonClass (MeasureTheory.Measure.pi x₃)
```

## c=190443 FinTrdeg.casesOn  [def; Mathlib.FieldTheory.FinTrdeg]  L0 alpha n=294 spans=53/11
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [Field x₀] [Field x₁] [Algebra x₀ x₁]
  {x₂ : FinTrdeg x₀ x₁ → Sort u} (h₁ : FinTrdeg x₀ x₁)
  (x₃ :
    (h₂ :
        ∃ (x₄ : IntermediateField x₀ x₁), IntermediateField.FG x₄ ∧ Algebra.IsAlgebraic (↥x₄) x₁) →
      x₂ { exists_fg_isAlgebraic := h₂ }) :
  x₂ h₁
```

## c=131368 CategoryTheory.instIsMonHomInvOfIsCommMonObj  [instance; Mathlib.CategoryTheory.Monoidal.Cartesian.Grp]  L6 alpha n=1452 spans=92/16
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u}
  [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀]
  [inst_scmdb1 : @CategoryTheory.CartesianMonoidalCategory.{v, u} x₀ inst_scmdb0] {x₁ : x₀}
  [inst_scmdb2 : @CategoryTheory.GrpObj.{v, u} x₀ inst_scmdb0 inst_scmdb1 x₁]
  [inst_scmdb3 :
    @CategoryTheory.BraidedCategory.{v, u} x₀ inst_scmdb0
      (@CategoryTheory.SemiCartesianMonoidalCategory.toMonoidalCategory.{v, u} x₀ inst_scmdb0
        (@CategoryTheory.CartesianMonoidalCategory.toSemiCartesianMonoidalCategory.{v, u} x₀
          inst_scmdb0 inst_scmdb1))]
  [@CategoryTheory.IsCommMonObj.{v, u} x₀ inst_scmdb0
      (@CategoryTheory.SemiCartesianMonoidalCategory.toMonoidalCategory.{v, u} x₀ inst_scmdb0
        (@CategoryTheory.CartesianMonoidalCategory.toSemiCartesianMonoidalCategory.{v, u} x₀
          inst_scmdb0 inst_scmdb1))
      inst_scmdb3 x₁
      (@CategoryTheory.GrpObj.toMonObj.{v, u} x₀ inst_scmdb0 inst_scmdb1 x₁ inst_scmdb2)] :
  @CategoryTheory.IsMonHom.{v, u} x₀ inst_scmdb0
    (@CategoryTheory.SemiCartesianMonoidalCategory.toMonoidalCategory.{v, u} x₀ inst_scmdb0
      (@CategoryTheory.CartesianMonoidalCategory.toSemiCartesianMonoidalCategory.{v, u} x₀
        inst_scmdb0 inst_scmdb1))
    x₁ x₁ (@CategoryTheory.GrpObj.toMonObj.{v, u} x₀ inst_scmdb0 inst_scmdb1 x₁ inst_scmdb2)
    (@CategoryTheory.GrpObj.toMonObj.{v, u} x₀ inst_scmdb0 inst_scmdb1 x₁ inst_scmdb2)
    (@CategoryTheory.GrpObj.inv.{v, u} x₀ inst_scmdb0 inst_scmdb1 x₁ inst_scmdb2)
```

## c=121826 CategoryTheory.ShortComplex.opMap_τ₂  [theorem; Mathlib.Algebra.Homology.ShortComplex.Basic]  L6 alpha n=2158 spans=146/33
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'alpha']]
```
{x₀ : Type u_1}
  [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  [inst_scmdb1 : @CategoryTheory.Limits.HasZeroMorphisms.{v_1, u_1} x₀ inst_scmdb0]
  {x₁ x₂ : @CategoryTheory.ShortComplex.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1}
  (x₃ :
    @Quiver.Hom.{v_1, max u_1 v_1}
      (@CategoryTheory.ShortComplex.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1)
      (@CategoryTheory.CategoryStruct.toQuiver.{v_1, max u_1 v_1}
        (@CategoryTheory.ShortComplex.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1)
        (@CategoryTheory.Category.toCategoryStruct.{v_1, max u_1 v_1}
          (@CategoryTheory.ShortComplex.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1)
          (@CategoryTheory.ShortComplex.instCategory.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1)))
      x₁ x₂) :
  @Eq.{v_1 + 1}
    (@Quiver.Hom.{v_1, u_1} (Opposite.{u_1 + 1} x₀)
      (@Quiver.opposite.{u_1, v_1} x₀
        (@CategoryTheory.CategoryStruct.toQuiver.{v_1, u_1} x₀
          (@CategoryTheory.Category.toCategoryStruct.{v_1, u_1} x₀ inst_scmdb0)))
      (@Opposite.op.{u_1 + 1} x₀
        (@CategoryTheory.ShortComplex.X₂.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₂))
      (@Opposite.op.{u_1 + 1} x₀
        (@CategoryTheory.ShortComplex.X₂.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₁)))
    (@CategoryTheory.ShortComplex.Hom.τ₂.{v_1, u_1} (Opposite.{u_1 + 1} x₀)
      (@CategoryTheory.Category.opposite.{v_1, u_1} x₀ inst_scmdb0)
      (@CategoryTheory.Limits.hasZeroMorphismsOpposite.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1)
      (@CategoryTheory.ShortComplex.op.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₂)
      (@CategoryTheory.ShortComplex.op.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₁)
      (@CategoryTheory.ShortComplex.opMap.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₁ x₂ x₃))
    (@Quiver.Hom.op.{u_1, v_1} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v_1, u_1} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v_1, u_1} x₀ inst_scmdb0))
      (@CategoryTheory.ShortComplex.X₂.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₁)
      (@CategoryTheory.ShortComplex.X₂.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₂)
      (@CategoryTheory.ShortComplex.Hom.τ₂.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₁ x₂ x₃))
```

## c=435410 ProfiniteAddGrp.toLimitFun  [def; Mathlib.Topology.Algebra.Category.ProfiniteGrp.Limits]  L1 alpha n=365 spans=33/12
tries: [[0, 'mismatch'], [1, 'alpha']]
```
(x₀ : ProfiniteAddGrp.{u}) :
  ↑(CompHausLike.toTop (P := fun (x_scmdb0 : TopCat.{u}) ↦ TotallyDisconnectedSpace.{u} ↑x_scmdb0)
        (ProfiniteAddGrp.toProfinite x₀)) →+
    ↑(CompHausLike.toTop (P := fun (x_scmdb0 : TopCat.{u}) ↦ TotallyDisconnectedSpace.{u} ↑x_scmdb0)
        (ProfiniteAddGrp.toProfinite (ProfiniteAddGrp.limit (ProfiniteAddGrp.diagram x₀))))
```

## c=172577 EMetric.preimage_smul_ball  [theorem; Mathlib.Topology.MetricSpace.IsometricSMul]  L0 alpha n=221 spans=43/12
tries: [[0, 'alpha']]
```
{x₀ : Type v} {x₁ : Type w} [PseudoEMetricSpace x₁] [Group x₀]
  [MulAction x₀ x₁] [IsIsometricSMul x₀ x₁] (x₂ : x₀) (x₃ : x₁) (x₄ : ℝ≥0∞) :
  (fun (x₅ : x₁) ↦ x₂ • x₅) ⁻¹' Metric.eball x₃ x₄ = Metric.eball (x₂⁻¹ • x₃) x₄
```

## c=737680 norm_le_insert  [theorem; Mathlib.Analysis.Normed.Group.Basic]  L0 alpha n=78 spans=21/10
tries: [[0, 'alpha']]
```
{x₀ : Type u_5} [SeminormedAddGroup x₀] (x₁ x₂ : x₀) : ‖x₂‖ ≤ ‖x₁‖ + ‖x₁ - x₂‖
```

## c=329297 List.takeWhile_prefix  [theorem; Init.Data.List.Sublist]  L0 alpha n=79 spans=16/4
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ : List x₀} (x₂ : x₀ → Bool) :
  List.takeWhile x₂ x₁ <+: x₁
```

## c=722977 instFintypeUnitsOfDecidableEq  [instance; Mathlib.Algebra.GroupWithZero.Units.Fintype]  L0 alpha n=73 spans=15/5
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [Monoid x₀] [Fintype x₀] [DecidableEq x₀] :
  Fintype x₀ˣ
```

## c=329489 List.toFinmap  [def; Mathlib.Data.Finmap]  L0 alpha n=86 spans=18/4
tries: [[0, 'alpha']]
```
{x₀ : Type u} {x₁ : x₀ → Type v} [DecidableEq x₀] (x₂ : List (Sigma x₁)) :
  Finmap x₁
```

## c=10594 AddSemigroupIdeal.mem_closure_of_mem  [theorem; Mathlib.Algebra.Group.Ideal]  L0 alpha n=101 spans=20/5
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [Add x₀] {x₁ : Set x₀} {x₂ : x₀}
  (h₀ : x₂ ∈ x₁) : x₂ ∈ AddSemigroupIdeal.closure x₁
```

## c=330271 Localization.AtPrime  [def; Mathlib.RingTheory.Localization.AtPrime.Basic]  L0 alpha n=86 spans=14/3
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [CommSemiring x₀] (x₁ : Ideal x₀)
  [h₀ : Ideal.IsPrime x₁] : Type u_1
```

## c=151009 ContDiff.fun_inv  [theorem; Mathlib.Analysis.Calculus.ContDiff.Operations]  L0 alpha n=288 spans=55/10
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [NontriviallyNormedField x₀] {x₁ : Type uE}
  [NormedAddCommGroup x₁] [NormedSpace x₀ x₁] {x₂ : ℕ∞ω} {x₃ : Type u_4} [NormedField x₃]
  [NormedAlgebra x₀ x₃] {x₄ : x₁ → x₃} (h₀ : ContDiff x₀ x₂ x₄) (h₁ : ∀ (x₅ : x₁), x₄ x₅ ≠ 0) :
  ContDiff x₀ x₂ fun (x₆ : x₁) ↦ (x₄ x₆)⁻¹
```

## c=537487 TemperedDistribution.smulLeftCLM  [def; Mathlib.Analysis.Distribution.TemperedDistribution]  L0 alpha n=230 spans=45/20
tries: [[0, 'alpha']]
```
{x₀ : Type u_3} (x₁ : Type u_4) [NormedAddCommGroup x₀]
  [NormedSpace ℝ x₀] [AddCommGroup x₁] [Module ℂ x₁] [TopologicalSpace x₁]
  [IsTopologicalAddGroup x₁] [ContinuousConstSMul ℂ x₁] (x₂ : x₀ → ℂ) : 𝓢'(x₀, x₁) →L[ℂ] 𝓢'(x₀, x₁)
```

## c=216308 HNNExtension.NormalWord.instFaithfulSMul_1  [instance; Mathlib.GroupTheory.HNNExtension]  L0 alpha n=197 spans=33/7
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [Group x₀] {x₁ x₂ : Subgroup x₀}
  (x₃ : ↥x₁ ≃* ↥x₂) (x₆ : HNNExtension.NormalWord.TransversalPair x₀ x₁ x₂) :
  FaithfulSMul (HNNExtension x₀ x₁ x₂ x₃) (HNNExtension.NormalWord x₆)
```

## c=448825 RelHomClass.recOn  [def; Mathlib.Order.RelIso.Basic]  L0 alpha n=284 spans=64/5
tries: [[0, 'alpha']]
```
{x₀ : Type u_5} {x₁ : Type u_6} {x₂ : Type u_7}
  {x₃ : x₁ → x₁ → Prop} {x₄ : x₂ → x₂ → Prop} [FunLike x₀ x₁ x₂]
  {x₅ : RelHomClass x₀ x₃ x₄ → Sort u} (h₁ : RelHomClass x₀ x₃ x₄)
  (x₆ : (h₂ : ∀ (x₇ : x₀) {x₈ x₉ : x₁}, x₃ x₈ x₉ → x₄ (x₇ x₈) (x₇ x₉)) → x₅ { map_rel := h₂ }) :
  x₅ h₁
```

## c=716382 forall_eq  [theorem; Init.PropLemmas]  L0 alpha n=83 spans=22/2
tries: [[0, 'alpha']]
```
{x₀ : Sort u_1} {x₁ : x₀ → Prop} {x₂ : x₀} : (∀ (x₃ : x₀), x₃ = x₂ → x₁ x₃) ↔ x₁ x₂
```

## c=79141 CategoryTheory.FunctorToTypes.prod_ext'_iff  [theorem; Mathlib.CategoryTheory.Limits.Shapes.FunctorToTypes]  L6 alpha n=101491 spans=4000/1658
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'alpha']]
```
{x₀ : Type u}
  [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀]
  {x₁ x₂ :
    @CategoryTheory.Functor.{v, w, u, w + 1} x₀ inst_scmdb0 (Type w) CategoryTheory.types.{w}}
  {x₃ : x₀}
  {x₄ x₅ :
    @CategoryTheory.Functor.obj.{v, w, u, w + 1} x₀ inst_scmdb0 (Type w) CategoryTheory.types.{w}
      (@CategoryTheory.Limits.prod.{max u w, max (max u v) (w + 1)}
        (@CategoryTheory.Functor.{v, w, u, w + 1} x₀ inst_scmdb0 (Type w) CategoryTheory.types.{w})
        (@CategoryTheory.Functor.category.{v, w, u, w + 1} x₀ inst_scmdb0 (Type w)
          CategoryTheory.types.{w})
        x₁ x₂
        (@CategoryTheory.Limits.functorCategoryHasLimit.{0, v, 0, u, w, w + 1} (Type w)
          CategoryTheory.types.{w} (CategoryTheory.Discrete.{0} CategoryTheory.Limits.WalkingPair)
          (CategoryTheory.discreteCategory.{0} CategoryTheory.Limits.WalkingPair) x₀ inst_scmdb0
          (@CategoryTheory.Limits.pair.{max u w, max (max u v) (w + 1)}
            (@CategoryTheory.Functor.{v, w, u, w + 1} x₀ inst_scmdb0 (Type w)
              CategoryTheory.types.{w})
            (@CategoryTheory.Functor.category.{v, w, u, w + 1} x₀ inst_scmdb0 (Type w)
              CategoryTheory.types.{w})
            x₁ x₂)
          fun (x_scmdb1 : x₀) ↦
          @CategoryTheory.Limits.Types.hasLimit.{0, w, 0}
            (CategoryTheory.Discrete.{0} CategoryTheory.Limits.WalkingPair)
            (CategoryTheory.discreteCategory.{0} CategoryTheory.Limits.WalkingPair)
            (@CategoryTheory.instSmallDiscrete.{w, 0} CategoryTheory.Limits.WalkingPair
              (@UnivLE.small.{0, w} (@univLE_of_max.{0, w} UnivLE.self.{w})
                CategoryTheory.Limits.WalkingPair))
            (@CategoryTheory.Functor.obj.{v, w, u, w + 1} x₀ inst_scmdb0
              (@CategoryTheory.Functor.{0, w, 0, w + 1}
                (CategoryTheory.Discrete.{0} CategoryTheory.Limits.WalkingPair)
                (CategoryTheory.discreteCategory.{0} CategoryTheory.Limits.WalkingPair) (Type w)
                CategoryTheory.types.{w})
              (@CategoryTheory.Functor.category.{0, w, 0, w + 1}
                (CategoryTheory.Discrete.{0} CategoryTheory.Limits.WalkingPair)
                (CategoryTheory.discreteCategory.{0} CategoryTheory.Limits.WalkingPair) (Type w)
                CategoryTheory.types.{w})
              (@CategoryTheory.Functor.flip.{0, v, w, 0, u, w + 1}
                (CategoryTheory.Discrete.{0} CategoryTheory.Limits.WalkingPair)
                (CategoryTheory.discreteC
…[truncated]
```

## c=155110 ContinuousInv₀.continuousAt_inv₀  [projection; Mathlib.Topology.Algebra.GroupWithZero]  L0 alpha n=143 spans=28/7
tries: [[0, 'alpha']]
```
{x₀ : Type u_4} {x₁ : Zero x₀} {x₂ : Inv x₀}
  {x₃ : TopologicalSpace x₀} [h₀ : ContinuousInv₀ x₀] ⦃x₄ : x₀⦄ : x₄ ≠ 0 → ContinuousAt Inv.inv x₄
```


# sig|alpha_aux

## c=46602 BinaryTree.height.eq_def  [theorem; Mathlib.Data.Tree.Basic]  L0 alpha_aux n=197 spans=29/9
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u} (x₁ : BinaryTree x₀) :
  BinaryTree.height x₁ =
    match x₁ with
    | BinaryTree.nil => 0
    | BinaryTree.node x₄ x₅ x₆ => Max.max (BinaryTree.height x₅) (BinaryTree.height x₆) + 1
```

## c=46625 BinaryTree.map.eq_def  [theorem; Mathlib.Data.Tree.Basic]  L0 alpha_aux n=259 spans=39/9
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u} {x₁ : Type u_1} (x₂ : x₀ → x₁) (x₃ : BinaryTree x₀) :
  BinaryTree.map x₂ x₃ =
    match x₃ with
    | BinaryTree.nil => BinaryTree.nil
    | BinaryTree.node x₆ x₇ x₈ =>
      BinaryTree.node (x₂ x₆) (BinaryTree.map x₂ x₇) (BinaryTree.map x₂ x₈)
```

## c=46647 BinaryTree.numLeaves.eq_def  [theorem; Mathlib.Data.Tree.Basic]  L0 alpha_aux n=192 spans=26/8
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u} (x₁ : BinaryTree x₀) :
  BinaryTree.numLeaves x₁ =
    match x₁ with
    | BinaryTree.nil => 1
    | BinaryTree.node x₄ x₅ x₆ => BinaryTree.numLeaves x₅ + BinaryTree.numLeaves x₆
```

## c=46656 BinaryTree.numNodes.eq_def  [theorem; Mathlib.Data.Tree.Basic]  L0 alpha_aux n=193 spans=28/9
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u} (x₁ : BinaryTree x₀) :
  BinaryTree.numNodes x₁ =
    match x₁ with
    | BinaryTree.nil => 0
    | BinaryTree.node x₄ x₅ x₆ => BinaryTree.numNodes x₅ + BinaryTree.numNodes x₆ + 1
```

## c=46683 BinaryTree.traverse.eq_def  [theorem; Mathlib.Data.Tree.Basic]  L0 alpha_aux n=341 spans=52/12
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1 → Type u_2} [Applicative x₀]
  {x₁ : Type u_3} {x₂ : Type u_1} (x₃ : x₁ → x₀ x₂) (x₄ : BinaryTree x₁) :
  BinaryTree.traverse x₃ x₄ =
    match x₄ with
    | BinaryTree.nil => Pure.pure BinaryTree.nil
    | BinaryTree.node x₇ x₈ x₉ =>
      BinaryTree.node <$> x₃ x₇ <*> BinaryTree.traverse x₃ x₈ <*> BinaryTree.traverse x₃ x₉
```

## c=128558 CategoryTheory.WithInitial.liftFromUnder_map_app  [theorem; Mathlib.CategoryTheory.WithTerminal.Cone]  L1 alpha_aux n=1882 spans=126/46
tries: [[0, 'mismatch'], [1, 'alpha_aux']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type w} [CategoryTheory.Category.{w', w} x₁] {x₂ : x₀}
  {x₃ x₄ : x₁ ⥤ CategoryTheory.Under.{v₁, u₁} x₂} (x₅ : x₃ ⟶ x₄)
  (x₆ : CategoryTheory.WithInitial x₁) :
  Eq (α :=
    CategoryTheory.Functor.obj
        (CategoryTheory.WithInitial.ofCommaObject
          (CategoryTheory.Functor.obj CategoryTheory.WithInitial.commaFromUnder x₃))
        x₆ ⟶
      CategoryTheory.Functor.obj
        (CategoryTheory.WithInitial.ofCommaObject
          (CategoryTheory.Functor.obj CategoryTheory.WithInitial.commaFromUnder x₄))
        x₆)
    (CategoryTheory.NatTrans.app
        (CategoryTheory.Functor.map CategoryTheory.WithInitial.liftFromUnder x₅) x₆ :
      CategoryTheory.Functor.obj
          (CategoryTheory.Functor.obj
            (CategoryTheory.Equivalence.inverse CategoryTheory.WithInitial.equivComma)
            (CategoryTheory.Functor.obj CategoryTheory.WithInitial.commaFromUnder x₃))
          x₆ ⟶
        CategoryTheory.Functor.obj
          (CategoryTheory.Functor.obj
            (CategoryTheory.Equivalence.inverse CategoryTheory.WithInitial.equivComma)
            (CategoryTheory.Functor.obj CategoryTheory.WithInitial.commaFromUnder x₄))
          x₆)
    (match x₆ with
      | CategoryTheory.WithInitial.of x₁₄ =>
        CategoryTheory.Under.Hom.right (CategoryTheory.NatTrans.app x₅ x₁₄)
      | CategoryTheory.WithInitial.star => 𝟙 x₂ :
      Quiver.Hom.{v₁, u₁} (V := x₀)
        (match x₆ with
          | CategoryTheory.WithInitial.of x₉ =>
            CategoryTheory.Under.right (CategoryTheory.Functor.obj x₃ x₉)
          | CategoryTheory.WithInitial.star => x₂ :
          x₀)
        (match x₆ with
          | CategoryTheory.WithInitial.of x₁₂ =>
            CategoryTheory.Under.right (CategoryTheory.Functor.obj x₄ x₁₂)
          | CategoryTheory.WithInitial.star => x₂ :
          x₀))
```

## c=128560 CategoryTheory.WithInitial.liftFromUnder_obj_obj  [theorem; Mathlib.CategoryTheory.WithTerminal.Cone]  L1 alpha_aux n=486 spans=43/13
tries: [[0, 'mismatch'], [1, 'alpha_aux']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type w} [CategoryTheory.Category.{w', w} x₁] {x₂ : x₀}
  (x₃ : x₁ ⥤ CategoryTheory.Under.{v₁, u₁} x₂) (x₄ : CategoryTheory.WithInitial x₁) :
  CategoryTheory.Functor.obj
      (CategoryTheory.Functor.obj CategoryTheory.WithInitial.liftFromUnder x₃) x₄ =
    match x₄ with
    | CategoryTheory.WithInitial.of x₆ =>
      CategoryTheory.Under.right (CategoryTheory.Functor.obj x₃ x₆)
    | CategoryTheory.WithInitial.star => x₂
```

## c=128810 CategoryTheory.WithTerminal.liftFromOver_map_app  [theorem; Mathlib.CategoryTheory.WithTerminal.Cone]  L1 alpha_aux n=1886 spans=126/46
tries: [[0, 'mismatch'], [1, 'alpha_aux']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type w} [CategoryTheory.Category.{w', w} x₁] {x₂ : x₀}
  {x₃ x₄ : x₁ ⥤ CategoryTheory.Over.{v₁, u₁} x₂} (x₅ : x₃ ⟶ x₄)
  (x₆ : CategoryTheory.WithTerminal x₁) :
  Eq (α :=
    CategoryTheory.Functor.obj
        (CategoryTheory.WithTerminal.ofCommaObject
          (CategoryTheory.Functor.obj CategoryTheory.WithTerminal.commaFromOver x₃))
        x₆ ⟶
      CategoryTheory.Functor.obj
        (CategoryTheory.WithTerminal.ofCommaObject
          (CategoryTheory.Functor.obj CategoryTheory.WithTerminal.commaFromOver x₄))
        x₆)
    (CategoryTheory.NatTrans.app
        (CategoryTheory.Functor.map CategoryTheory.WithTerminal.liftFromOver x₅) x₆ :
      CategoryTheory.Functor.obj
          (CategoryTheory.Functor.obj
            (CategoryTheory.Equivalence.inverse CategoryTheory.WithTerminal.equivComma)
            (CategoryTheory.Functor.obj CategoryTheory.WithTerminal.commaFromOver x₃))
          x₆ ⟶
        CategoryTheory.Functor.obj
          (CategoryTheory.Functor.obj
            (CategoryTheory.Equivalence.inverse CategoryTheory.WithTerminal.equivComma)
            (CategoryTheory.Functor.obj CategoryTheory.WithTerminal.commaFromOver x₄))
          x₆)
    (match x₆ with
      | CategoryTheory.WithTerminal.of x₁₄ =>
        CategoryTheory.Over.Hom.left (CategoryTheory.NatTrans.app x₅ x₁₄)
      | CategoryTheory.WithTerminal.star => 𝟙 x₂ :
      Quiver.Hom.{v₁, u₁} (V := x₀)
        (match x₆ with
          | CategoryTheory.WithTerminal.of x₉ =>
            CategoryTheory.Over.left (CategoryTheory.Functor.obj x₃ x₉)
          | CategoryTheory.WithTerminal.star => x₂ :
          x₀)
        (match x₆ with
          | CategoryTheory.WithTerminal.of x₁₂ =>
            CategoryTheory.Over.left (CategoryTheory.Functor.obj x₄ x₁₂)
          | CategoryTheory.WithTerminal.star => x₂ :
          x₀))
```

## c=128812 CategoryTheory.WithTerminal.liftFromOver_obj_obj  [theorem; Mathlib.CategoryTheory.WithTerminal.Cone]  L1 alpha_aux n=486 spans=43/13
tries: [[0, 'mismatch'], [1, 'alpha_aux']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type w} [CategoryTheory.Category.{w', w} x₁] {x₂ : x₀}
  (x₃ : x₁ ⥤ CategoryTheory.Over.{v₁, u₁} x₂) (x₄ : CategoryTheory.WithTerminal x₁) :
  CategoryTheory.Functor.obj
      (CategoryTheory.Functor.obj CategoryTheory.WithTerminal.liftFromOver x₃) x₄ =
    match x₄ with
    | CategoryTheory.WithTerminal.of x₆ =>
      CategoryTheory.Over.left (CategoryTheory.Functor.obj x₃ x₆)
    | CategoryTheory.WithTerminal.star => x₂
```

## c=167016 DihedralGroup.equivSum_apply  [theorem; Mathlib.GroupTheory.SpecificGroups.Dihedral]  L0 alpha_aux n=161 spans=24/8
tries: [[0, 'alpha_aux']]
```
{x₀ : ℕ} (x₁ : DihedralGroup x₀) :
  DihedralGroup.equivSum x₁ =
    match x₁ with
    | DihedralGroup.r x₃ => Sum.inl x₃
    | DihedralGroup.sr x₄ => Sum.inr x₄
```

## c=170299 DividedPowerAlgebra.lift'  [def; Mathlib.RingTheory.DividedPowerAlgebra.Init]  L0 alpha_aux n=639 spans=162/58
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_2} {x₁ : Type u_3} [CommSemiring x₀]
  [AddCommMonoid x₁] [Module x₀ x₁] {x₂ : Type u_4} [CommSemiring x₂] [Algebra x₀ x₂]
  {x₃ : ℕ × x₁ → x₂} (h₀ : ∀ (x₄ : x₁), x₃ (0, x₄) = 1)
  (h₁ : ∀ (x₅ : ℕ) (x₆ : x₀) (x₇ : x₁), x₃ (x₅, x₆ • x₇) = x₆ ^ x₅ • x₃ (x₅, x₇))
  (h₂ :
    ∀ (x₈ x₉ : ℕ) (x₁₀ : x₁),
      x₃ (x₈, x₁₀) * x₃ (x₉, x₁₀) = Nat.choose (x₈ + x₉) x₈ • x₃ (x₈ + x₉, x₁₀))
  (h₃ :
    ∀ (x₁₁ : ℕ) (x₁₂ x₁₃ : x₁),
      x₃ (x₁₁, x₁₂ + x₁₃) =
        ∑ x₁₄ ∈ Finset.HasAntidiagonal.antidiagonal x₁₁,
          match x₁₄ with
          | (x₁₆, x₁₇) => x₃ (x₁₆, x₁₂) * x₃ (x₁₇, x₁₃)) :
  DividedPowerAlgebra x₀ x₁ →ₐ[x₀] x₂
```

## c=409356 Ordnode.All.eq_def  [theorem; Mathlib.Data.Ordmap.Invariants]  L0 alpha_aux n=198 spans=38/10
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} (x₁ : x₀ → Prop) (x₂ : Ordnode x₀) :
  Ordnode.All x₁ x₂ =
    match x₂ with
    | Ordnode.nil => True
    | Ordnode.node x₅ x₆ x₇ x₈ => Ordnode.All x₁ x₆ ∧ x₁ x₇ ∧ Ordnode.All x₁ x₈
```

## c=409374 Ordnode.Any.eq_def  [theorem; Mathlib.Data.Ordmap.Invariants]  L0 alpha_aux n=199 spans=38/10
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} (x₁ : x₀ → Prop) (x₂ : Ordnode x₀) :
  Ordnode.Any x₁ x₂ =
    match x₂ with
    | Ordnode.nil => False
    | Ordnode.node x₅ x₆ x₇ x₈ => Ordnode.Any x₁ x₆ ∨ x₁ x₇ ∨ Ordnode.Any x₁ x₈
```

## c=422267 Polynomial.erase_def  [theorem; Mathlib.Algebra.Polynomial.Basic]  L0 alpha_aux n=181 spans=29/10
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} [Semiring x₀] (x₁ : ℕ) (x₂ : Polynomial x₀) :
  Polynomial.erase x₁ x₂ =
    match x₂ with
    | { toFinsupp := x₄ } => { toFinsupp := AddMonoidAlgebra.erase x₁ x₄ }
```

## c=441648 QuotientAddGroup.prodEquiv_apply  [theorem; Mathlib.GroupTheory.QuotientGroup.Basic]  L0 alpha_aux n=345 spans=60/18
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u} [AddGroup x₀] {x₁ : Type v} [AddGroup x₁]
  (x₂ : AddSubgroup x₀) (x₃ : AddSubgroup x₁) (x₄ : (x₀ × x₁) ⧸ AddSubgroup.prod x₂ x₃) :
  (QuotientAddGroup.prodEquiv x₂ x₃) x₄ =
    Quotient.liftOn' x₄
      (fun (x₅ : x₀ × x₁) ↦
        match x₅ with
        | (x₇, x₈) => (↑x₇, ↑x₈))
      (QuotientAddGroup.prodEquiv._proof_8 x₂ x₃)
```

## c=479090 SimpleGraph.Walk.map.eq_def  [theorem; Mathlib.Combinatorics.SimpleGraph.Connectivity.Subgraph]  L0 alpha_aux n=381 spans=51/12
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u} {x₁ : Type v} {x₂ : SimpleGraph x₀}
  {x₃ : SimpleGraph x₁} (x₄ : x₂ →g x₃) {x₅ x₆ : x₀} (x₇ : SimpleGraph.Walk x₂ x₅ x₆) :
  SimpleGraph.Walk.map x₄ x₇ =
    match x₆, x₇ with
    | .(x₅), SimpleGraph.Walk.nil => SimpleGraph.Walk.nil
    | x₁₁, SimpleGraph.Walk.cons h₀ x₁₃ =>
      SimpleGraph.Walk.cons (SimpleGraph.Hom.map_adj x₄ h₀) (SimpleGraph.Walk.map x₄ x₁₃)
```


# sig|alpha_norm

## c=165715 DerivedCategory.instFaithfulFunctorHomotopyCategoryIntUpObjWhiskeringLeftQh  [instance; Mathlib.Algebra.Homology.DerivedCategory.Basic]  L1 alpha_norm n=451 spans=38/14
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
{x₀ : Type u} [CategoryTheory.Category.{v, u} x₀] [CategoryTheory.Abelian.{v, u} x₀]
  [HasDerivedCategory.{w, v, u} x₀] {x₁ : Type u_1} [CategoryTheory.Category.{v_1, u_1} x₁] :
  CategoryTheory.Functor.Faithful (C := DerivedCategory.{w, v, u} x₀ ⥤ x₁)
    (CategoryTheory.Functor.obj
      (CategoryTheory.Functor.whiskeringLeft (HomotopyCategory.{v, u, 0} x₀ (ComplexShape.up ℤ))
        (DerivedCategory.{w, v, u} x₀) x₁)
      DerivedCategory.Qh)
```

## c=59637 CategoryTheory.AddMon.equivLaxMonoidalFunctorPUnit_unitIso_hom_app_hom_app  [theorem; Mathlib.CategoryTheory.Monoidal.Mon]  L1 alpha_norm n=2060 spans=119/50
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
{x₀ : Type u₁} [CategoryTheory.Category.{v₁, u₁} x₀] [CategoryTheory.MonoidalCategory.{v₁, u₁} x₀]
  (x₁ : CategoryTheory.LaxMonoidalFunctor.{w, v₁, w, u₁} (CategoryTheory.Discrete PUnit) x₀)
  (x₂ : CategoryTheory.Discrete PUnit) :
  Eq (α :=
    CategoryTheory.Functor.obj
        (CategoryTheory.LaxMonoidalFunctor.toFunctor
          (CategoryTheory.Functor.obj
            (𝟭
              (CategoryTheory.LaxMonoidalFunctor.{w, v₁, w, u₁} (CategoryTheory.Discrete PUnit) x₀))
            x₁))
        x₂ ⟶
      CategoryTheory.Functor.obj
        (CategoryTheory.LaxMonoidalFunctor.toFunctor
          (CategoryTheory.Functor.obj
            (CategoryTheory.AddMon.EquivLaxMonoidalFunctorPUnit.laxMonoidalToAddMon x₀ ⋙
              CategoryTheory.AddMon.EquivLaxMonoidalFunctorPUnit.addMonToLaxMonoidal x₀)
            x₁))
        x₂)
    (CategoryTheory.NatTrans.app
        (CategoryTheory.LaxMonoidalFunctor.Hom.hom
          (CategoryTheory.NatTrans.app
            (CategoryTheory.Iso.hom
              (CategoryTheory.Equivalence.unitIso
                CategoryTheory.AddMon.equivLaxMonoidalFunctorPUnit))
            x₁))
        x₂ :
      CategoryTheory.Functor.obj
          (CategoryTheory.LaxMonoidalFunctor.toFunctor
            (CategoryTheory.Functor.obj
              (𝟭
                (CategoryTheory.LaxMonoidalFunctor.{w, v₁, w, u₁} (CategoryTheory.Discrete PUnit)
                  x₀))
              x₁))
          x₂ ⟶
        CategoryTheory.Functor.obj
          (CategoryTheory.LaxMonoidalFunctor.toFunctor
            (CategoryTheory.Functor.obj
              (CategoryTheory.AddMon.EquivLaxMonoidalFunctorPUnit.laxMonoidalToAddMon x₀ ⋙
                CategoryTheory.AddMon.EquivLaxMonoidalFunctorPUnit.addMonToLaxMonoidal x₀)
              x₁))
          x₂)
    (𝟙 (CategoryTheory.Functor.obj (CategoryTheory.LaxMonoidalFunctor.toFunctor x₁) x₂) :
      CategoryTheory.Functor.obj (CategoryTheory.LaxMonoidalFunctor.toFunctor x₁) x₂ ⟶
        CategoryTheory.Functor.obj (CategoryTheory.LaxMonoidalFunctor.toFunctor x₁) x₂)
```

## c=25737 Algebra.Generators.Hom.noConfusion  [def; Mathlib.RingTheory.Extension.Generators]  L0 alpha_norm n=1073 spans=191/37
tries: [[0, 'alpha_norm']]
```
{x₀ : Sort u_4} {x₁ : Type u}
  {x₂ : Type v} {x₃ : Type w} {x₄ : CommRing x₁} {x₅ : CommRing x₂} {x₆ : Algebra x₁ x₂}
  {x₇ : Algebra.Generators x₁ x₂ x₃} {x₈ : Type u_1} {x₉ : Type u_2} {x₁₀ : Type u_3}
  {x₁₁ : CommRing x₈} {x₁₂ : CommRing x₉} {x₁₃ : Algebra x₈ x₉} {x₁₄ : Algebra.Generators x₈ x₉ x₁₀}
  {x₁₅ : Algebra x₂ x₉} {x₁₆ : Algebra.Generators.Hom x₇ x₁₄} {x₁₇ : Type u} {x₁₈ : Type v}
  {x₁₉ : Type w} {x₂₀ : CommRing x₁₇} {x₂₁ : CommRing x₁₈} {x₂₂ : Algebra x₁₇ x₁₈}
  {x₂₃ : Algebra.Generators x₁₇ x₁₈ x₁₉} {x₂₄ : Type u_1} {x₂₅ : Type u_2} {x₂₆ : Type u_3}
  {x₂₇ : CommRing x₂₄} {x₂₈ : CommRing x₂₅} {x₂₉ : Algebra x₂₄ x₂₅}
  {x₃₀ : Algebra.Generators x₂₄ x₂₅ x₂₆} {x₃₁ : Algebra x₁₈ x₂₅}
  {x₃₂ : Algebra.Generators.Hom x₂₃ x₃₀} (h₀ : x₁ = x₁₇) (h₁ : x₂ = x₁₈) (h₂ : x₃ = x₁₉)
  (h₃ : x₄ ≍ x₂₀) (h₄ : x₅ ≍ x₂₁) (h₅ : x₆ ≍ x₂₂) (h₆ : x₇ ≍ x₂₃) (h₇ : x₈ = x₂₄) (h₈ : x₉ = x₂₅)
  (h₉ : x₁₀ = x₂₆) (h₁₀ : x₁₁ ≍ x₂₇) (h₁₁ : x₁₂ ≍ x₂₈) (h₁₂ : x₁₃ ≍ x₂₉) (h₁₃ : x₁₄ ≍ x₃₀)
  (h₁₄ : x₁₅ ≍ x₃₁) (h₁₅ : x₁₆ ≍ x₃₂) : Algebra.Generators.Hom.noConfusionType x₀ x₁₆ x₃₂
```

## c=182055 FiberBundle.prod_trivializationAt'  [theorem; Mathlib.Topology.FiberBundle.Constructions]  L0 alpha_norm n=593 spans=93/18
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_1} [TopologicalSpace x₀]
  (x₁ : Type u_2) [TopologicalSpace x₁] (x₂ : x₀ → Type u_3)
  [TopologicalSpace (Bundle.TotalSpace x₁ x₂)] (x₃ : Type u_4) [TopologicalSpace x₃]
  (x₄ : x₀ → Type u_5) [TopologicalSpace (Bundle.TotalSpace x₃ x₄)] [(x₅ : x₀) → Zero (x₂ x₅)]
  [(x₆ : x₀) → Zero (x₄ x₆)] [(x₇ : x₀) → TopologicalSpace (x₂ x₇)]
  [(x₈ : x₀) → TopologicalSpace (x₄ x₈)] [FiberBundle x₁ x₂] [FiberBundle x₃ x₄] (x₉ : x₀) :
  FiberBundle.trivializationAt' x₉ =
    Bundle.Trivialization.prod (FiberBundle.trivializationAt x₁ x₂ x₉)
      (FiberBundle.trivializationAt x₃ x₄ x₉)
```

## c=86250 CategoryTheory.Lax.LaxTrans.rightUnitor_inv_as_app  [theorem; Mathlib.CategoryTheory.Bicategory.FunctorBicategory.Lax]  L1 alpha_norm n=719 spans=46/15
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u₁}
  [CategoryTheory.Bicategory.{w₁, v₁, u₁} x₀] {x₁ : Type u₂}
  [CategoryTheory.Bicategory.{w₂, v₂, u₂} x₁]
  {x₂ x₃ : CategoryTheory.LaxFunctor.{w₁, w₂, v₁, v₂, u₁, u₂} x₀ x₁}
  (x₄ :
    Quiver.Hom (self :=
      CategoryTheory.CategoryStruct.toQuiver (self :=
        CategoryTheory.Lax.LaxTrans.instCategoryStructLaxFunctor))
      x₂ x₃)
  (x₅ : x₀) :
  CategoryTheory.Lax.LaxTrans.Modification.app
      (CategoryTheory.Lax.LaxTrans.Hom.as
        (@CategoryTheory.Iso.inv _ CategoryTheory.Lax.LaxTrans.homCategory _ _
          (CategoryTheory.Lax.LaxTrans.rightUnitor x₄)))
      x₅ =
    CategoryTheory.Iso.inv
      (CategoryTheory.Bicategory.rightUnitor (CategoryTheory.Lax.LaxTrans.app x₄ x₅))
```

## c=408204 Ordinal.enum_symm_apply_coe  [theorem; Mathlib.SetTheory.Ordinal.Basic]  L0 alpha_norm n=162 spans=28/6
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u} (x₁ : x₀ → x₀ → Prop) [IsWellOrder x₀ x₁] (x₂ : x₀) :
  ↑((RelIso.symm (Ordinal.enum x₁)) x₂) = (PrincipalSeg.toRelEmbedding (Ordinal.typein x₁)) x₂
```

## c=77146 CategoryTheory.Functor.mapCoconeWhisker_hom_hom  [theorem; Mathlib.CategoryTheory.Limits.Cones]  L1 alpha_norm n=891 spans=75/22
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type u₂} [CategoryTheory.Category.{v₂, u₂} x₁]
  {x₂ : Type u₃} [CategoryTheory.Category.{v₃, u₃} x₂] {x₃ : Type u₄}
  [CategoryTheory.Category.{v₄, u₄} x₃] (x₄ : CategoryTheory.Functor.{v₃, v₄, u₃, u₄} x₂ x₃)
  {x₅ : CategoryTheory.Functor.{v₁, v₃, u₁, u₃} x₀ x₂}
  {x₆ : CategoryTheory.Functor.{v₂, v₁, u₂, u₁} x₁ x₀} {x₇ : CategoryTheory.Limits.Cocone x₅} :
  Eq (α :=
    CategoryTheory.Limits.Cocone.pt
        (CategoryTheory.Functor.mapCocone x₄ (CategoryTheory.Limits.Cocone.whisker x₆ x₇)) ⟶
      CategoryTheory.Limits.Cocone.pt
        (CategoryTheory.Limits.Cocone.whisker x₆ (CategoryTheory.Functor.mapCocone x₄ x₇)))
    (CategoryTheory.Limits.CoconeMorphism.hom
      (CategoryTheory.Iso.hom (CategoryTheory.Functor.mapCoconeWhisker x₄)))
    (𝟙 (CategoryTheory.Functor.obj x₄ (CategoryTheory.Limits.Cocone.pt x₇)))
```

## c=349649 MaximalSpectrum.equivSubtype_apply_coe  [theorem; Mathlib.RingTheory.Spectrum.Maximal.Basic]  L0 alpha_norm n=132 spans=19/5
tries: [[0, 'alpha_norm']]
```
(x₀ : Type u_1) [CommSemiring x₀]
  (x₁ : MaximalSpectrum x₀) : ↑((MaximalSpectrum.equivSubtype x₀) x₁) = MaximalSpectrum.asIdeal x₁
```

## c=134020 CategoryTheory.uliftCoyonedaEquiv  [def; Mathlib.CategoryTheory.Yoneda]  L1 alpha_norm n=254 spans=26/9
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u₁} [CategoryTheory.Category.{v₁, u₁} x₀]
  {x₁ : x₀ᵒᵖ} {x₂ : CategoryTheory.Functor x₀ (Type (max w v₁))} :
  (CategoryTheory.Functor.obj CategoryTheory.uliftCoyoneda.{w, v₁, u₁} x₁ ⟶ x₂) ≃
    CategoryTheory.Functor.obj x₂ (Opposite.unop x₁)
```

## c=254762 LatticeHom.dual_symm_apply_toFun  [theorem; Mathlib.Order.Hom.Lattice]  L1 alpha_norm n=221 spans=41/12
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
{x₀ : Type u_2} {x₁ : Type u_3} [Lattice x₀]
  [Lattice x₁] (x₂ : LatticeHom.{u_2, u_3} x₀ᵒᵈ x₁ᵒᵈ) (x₃ : x₀ᵒᵈ) :
  Eq.{u_3 + 1} (α := x₁ᵒᵈ) (((Equiv.symm LatticeHom.dual) x₂ : LatticeHom x₀ x₁) x₃ : x₁)
    (x₂ x₃ : x₁ᵒᵈ)
```

## c=78804 CategoryTheory.Functor.uliftCoyonedaCoreprXIso  [def; Mathlib.CategoryTheory.Yoneda]  L1 alpha_norm n=290 spans=23/8
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] (x₁ : CategoryTheory.Functor x₀ (Type (max v v₁)))
  [CategoryTheory.Functor.IsCorepresentable x₁] :
  CategoryTheory.Functor.obj CategoryTheory.uliftCoyoneda.{v, v₁, u₁}
      (Opposite.op (CategoryTheory.Functor.coreprX x₁)) ≅
    x₁
```

## c=8396 AddMonoidAlgebra.mapRingHom_comp_mapDomainRingHom  [theorem; Mathlib.Algebra.MonoidAlgebra.MapDomain]  L0 alpha_norm n=350 spans=49/13
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_3}
  {x₁ : Type u_4} {x₂ : Type u_6} {x₃ : Type u_7} [Semiring x₀] [Semiring x₁] [AddMonoid x₂]
  [AddMonoid x₃] (x₄ : x₀ →+* x₁) (x₅ : x₂ →+ x₃) :
  RingHom.comp (AddMonoidAlgebra.mapRingHom x₃ x₄) (AddMonoidAlgebra.mapDomainRingHom x₀ x₅) =
    RingHom.comp (AddMonoidAlgebra.mapDomainRingHom x₁ x₅) (AddMonoidAlgebra.mapRingHom x₂ x₄)
```

## c=475585 SheafOfModules.pushforwardCongr₂_inv_app_val_app_hom_apply  [theorem; Mathlib.Algebra.Category.ModuleCat.Sheaf.PushforwardContinuous]  L1 alpha_norm n=3460 spans=252/84
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type u₂} [CategoryTheory.Category.{v₂, u₂} x₁]
  {x₂ : CategoryTheory.GrothendieckTopology.{v₁, u₁} x₀}
  {x₃ : CategoryTheory.GrothendieckTopology.{v₂, u₂} x₁}
  {x₄ x₅ : CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ x₁} {x₆ : CategoryTheory.Sheaf x₂ RingCat}
  {x₇ : CategoryTheory.Sheaf x₃ RingCat} [CategoryTheory.Functor.IsContinuous x₄ x₂ x₃]
  [CategoryTheory.Functor.IsContinuous x₅ x₂ x₃]
  (x₈ :
    x₆ ⟶
      CategoryTheory.Functor.obj
        (CategoryTheory.Functor.sheafPushforwardContinuous x₅ RingCat x₂ x₃) x₇)
  {x₉ :
    x₆ ⟶
      CategoryTheory.Functor.obj
        (CategoryTheory.Functor.sheafPushforwardContinuous x₄ RingCat x₂ x₃) x₇}
  (x₁₀ : x₄ ≅ x₅)
  (h₀ :
    x₈ ≫
        CategoryTheory.NatTrans.app
          (CategoryTheory.Functor.sheafPushforwardContinuousNatTrans (CategoryTheory.Iso.hom x₁₀)
            RingCat x₂ x₃)
          x₇ =
      x₉)
  (x₁₁ : SheafOfModules.{v, v₂, u₂, u} x₇) (x₁₂ : x₀ᵒᵖ)
  (x₁₃ :
    ↑(PresheafOfModules.obj
        (SheafOfModules.val (CategoryTheory.Functor.obj (SheafOfModules.pushforward x₉) x₁₁))
        x₁₂)) :
  Eq (α :=
    ↑(PresheafOfModules.obj
        (SheafOfModules.val (CategoryTheory.Functor.obj (SheafOfModules.pushforward x₈) x₁₁)) x₁₂))
    ((ModuleCat.Hom.hom
          (PresheafOfModules.Hom.app
            (SheafOfModules.Hom.val
              (CategoryTheory.NatTrans.app
                (CategoryTheory.Iso.inv (SheafOfModules.pushforwardCongr₂ x₈ x₁₀ h₀)) x₁₁))
            x₁₂))
        x₁₃ :
      ↑(PresheafOfModules.obj
          (SheafOfModules.val (CategoryTheory.Functor.obj (SheafOfModules.pushforward x₈) x₁₁))
          x₁₂))
    ((ModuleCat.Hom.hom'
          (PresheafOfModules.Hom.app
              (SheafOfModules.Hom.val
                (CategoryTheory.NatTrans.app
                  (SheafOfModules.pushforwardNatTrans
                    (x₈ ≫
                      CategoryTheory.NatTrans.app
                        (CategoryTheory.Functor.sheafPushforwardContinuousNatTrans
                          (CategoryTheory.Iso.hom x₁₀) RingCat x₂ x₃)
                        x₇)
                    (CategoryTheory.Iso.inv x₁₀))
                  x₁₁))
              x₁₂ ≫
            PresheafOfModules.Hom.app
              (SheafOfModules.Hom.val
                (CategoryTheory.NatTrans.app
                  (CategoryTheory.Iso.hom
                    (SheafOfModules.pushforwardCongr
                      (SheafOfModules.pushforwa
…[truncated]
```

## c=331002 LocallyConstant.congrRightₗ_apply_apply  [theorem; Mathlib.Topology.LocallyConstant.Algebra]  L0 alpha_norm n=291 spans=55/11
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  [TopologicalSpace x₀] {x₂ : Type u_6} (x₃ : Type u_7) [Semiring x₃] [AddCommMonoid x₁]
  [Module x₃ x₁] [AddCommMonoid x₂] [Module x₃ x₂] (x₄ : x₁ ≃ₗ[x₃] x₂) (x₅ : LocallyConstant x₀ x₁)
  (x₆ : x₀) : ((LocallyConstant.congrRightₗ x₃ x₄) x₅) x₆ = x₄ (x₅ x₆)
```

## c=547747 Turing.TM2.Cfg  [structure; Mathlib.Computability.TuringMachine.StackTuringMachine]  L0 alpha_norm n=111 spans=11/0
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_1} (x₁ : x₀ → Type u_2) (x₂ : Type u_3)
  (x₃ : Type u_4) : Type (max (max (max u_1 u_2) u_3) u_4)
```

## c=557651 UpperSemicontinuous.neg  [theorem; Mathlib.Topology.Semicontinuity.Basic]  L0 alpha_norm n=185 spans=28/7
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_4} [TopologicalSpace x₀] {x₁ : Type u_5}
  {x₂ : x₀ → x₁} [PartialOrder x₁] [AddCommGroup x₁] [IsOrderedAddMonoid x₁] :
  UpperSemicontinuous x₂ → LowerSemicontinuous (-x₂)
```

## c=125292 CategoryTheory.StructuredArrow.map₂CompMap₂Iso_inv_app_right  [theorem; Mathlib.CategoryTheory.Comma.StructuredArrow.Basic]  L1 alpha_norm n=1395 spans=135/33
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
{x₀ : Type u₁} [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type u₂}
  [CategoryTheory.Category.{v₂, u₂} x₁] {x₂ : Type u₃} [CategoryTheory.Category.{v₃, u₃} x₂]
  {x₃ : Type u₄} [CategoryTheory.Category.{v₄, u₄} x₃] {x₄ : x₁}
  {x₅ : CategoryTheory.Functor.{v₁, v₂, u₁, u₂} x₀ x₁} {x₆ : x₃}
  {x₇ : CategoryTheory.Functor.{v₃, v₄, u₃, u₄} x₂ x₃}
  {x₈ : CategoryTheory.Functor.{v₁, v₃, u₁, u₃} x₀ x₂}
  {x₉ : CategoryTheory.Functor.{v₂, v₄, u₂, u₄} x₁ x₃} (x₁₀ : x₆ ⟶ CategoryTheory.Functor.obj x₉ x₄)
  (x₁₁ : CategoryTheory.Functor.comp x₅ x₉ ⟶ CategoryTheory.Functor.comp x₈ x₇) {x₁₂ : Type u₆}
  [CategoryTheory.Category.{v₆, u₆} x₁₂] {x₁₃ : Type u₅} [CategoryTheory.Category.{v₅, u₅} x₁₃]
  {x₁₄ : x₁₃} {x₁₅ : CategoryTheory.Functor.{v₆, v₅, u₆, u₅} x₁₂ x₁₃}
  {x₁₆ : CategoryTheory.Functor.{v₆, v₁, u₆, u₁} x₁₂ x₀}
  {x₁₇ : CategoryTheory.Functor.{v₅, v₂, u₅, u₂} x₁₃ x₁}
  (x₁₈ : x₄ ⟶ CategoryTheory.Functor.obj x₁₇ x₁₄)
  (x₁₉ : CategoryTheory.Functor.comp x₁₅ x₁₇ ⟶ CategoryTheory.Functor.comp x₁₆ x₅)
  (x₂₀ : CategoryTheory.StructuredArrow x₁₄ x₁₅) :
  CategoryTheory.CommaMorphism.right
      (CategoryTheory.NatTrans.app
        (CategoryTheory.Iso.inv (CategoryTheory.StructuredArrow.map₂CompMap₂Iso x₁₀ x₁₁ x₁₈ x₁₉))
        x₂₀) =
    CategoryTheory.CategoryStruct.id
      (CategoryTheory.Functor.obj x₈
        (CategoryTheory.Functor.obj x₁₆ (CategoryTheory.Comma.right x₂₀)))
```

## c=110287 CategoryTheory.Oplax.LaxTrans.whiskerRight  [def; Mathlib.CategoryTheory.Bicategory.FunctorBicategory.Oplax]  L1 alpha_norm n=1175 spans=61/21
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u₁}
  [CategoryTheory.Bicategory.{w₁, v₁, u₁} x₀] {x₁ : Type u₂}
  [CategoryTheory.Bicategory.{w₂, v₂, u₂} x₁]
  {x₂ x₃ x₄ : CategoryTheory.OplaxFunctor.{w₁, w₂, v₁, v₂, u₁, u₂} x₀ x₁}
  {x₅ x₆ :
    Quiver.Hom (self :=
      CategoryTheory.CategoryStruct.toQuiver (self :=
        CategoryTheory.Oplax.LaxTrans.instCategoryStructOplaxFunctor))
      x₂ x₃}
  (x₇ :
    Quiver.Hom (self :=
      CategoryTheory.CategoryStruct.toQuiver (self :=
        CategoryTheory.Category.toCategoryStruct (self :=
          CategoryTheory.Oplax.LaxTrans.homCategory)))
      x₅ x₆)
  (x₈ :
    Quiver.Hom (self :=
      CategoryTheory.CategoryStruct.toQuiver (self :=
        CategoryTheory.Oplax.LaxTrans.instCategoryStructOplaxFunctor))
      x₃ x₄) :
  Quiver.Hom (self :=
    CategoryTheory.CategoryStruct.toQuiver (self :=
      CategoryTheory.Category.toCategoryStruct (self := CategoryTheory.Oplax.LaxTrans.homCategory)))
    (CategoryTheory.CategoryStruct.comp (self :=
      CategoryTheory.Oplax.LaxTrans.instCategoryStructOplaxFunctor) x₅ x₈)
    (CategoryTheory.CategoryStruct.comp (self :=
      CategoryTheory.Oplax.LaxTrans.instCategoryStructOplaxFunctor) x₆ x₈)
```

## c=529790 Submodule.sndEquiv_symm_apply_coe  [theorem; Mathlib.LinearAlgebra.Prod]  L3 alpha_norm n=406 spans=54/11
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha_norm']]
```
(x₀ : Type u) (x₁ : Type v) (x₂ : Type w)
  [Semiring.{u} x₀] [AddCommMonoid.{v} x₁] [AddCommMonoid.{w} x₂] [Module.{u, v} x₀ x₁]
  [Module.{u, w} x₀ x₂] (x₃ : x₂) :
  Eq.{max (v + 1) (w + 1)}
    (↑((LinearEquiv.symm.{u, u, max v w, w} (Submodule.sndEquiv.{u, v, w} x₀ x₁ x₂) :
            x₂ → ↥(Submodule.snd.{u, v, w} x₀ x₁ x₂))
          x₃) :
      Prod.{v, w} x₁ x₂)
    (Prod.mk.{v, w} (0 : x₁) x₃)
```

## c=456604 RootPairing.Hom.mk.noConfusion  [def; Mathlib.LinearAlgebra.RootSystem.Hom]  L1 alpha_norm n=2230 spans=304/73
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u_1}
  {x₁ : Type u_2} {x₂ : Type u_3} {x₃ : Type u_4} {x₄ : CommRing x₁} {x₅ : AddCommGroup x₂}
  {x₆ : Module x₁ x₂} {x₇ : AddCommGroup x₃} {x₈ : Module x₁ x₃} {x₉ : Type u_5} {x₁₀ : Type u_6}
  {x₁₁ : Type u_7} {x₁₂ : AddCommGroup x₁₀} {x₁₃ : Module x₁ x₁₀} {x₁₄ : AddCommGroup x₁₁}
  {x₁₅ : Module x₁ x₁₁} {x₁₆ : RootPairing x₀ x₁ x₂ x₃} {x₁₇ : RootPairing x₉ x₁ x₁₀ x₁₁}
  {x₁₈ : Sort u} {x₁₉ : x₂ →ₗ[x₁] x₁₀} {x₂₀ : x₁₁ →ₗ[x₁] x₃} {x₂₁ : x₀ ≃ x₉}
  {h₀ :
    LinearMap.dualMap x₁₉ ∘ₗ
        ↑(LinearMap.toPerfPair (RootPairing.toLinearMap (RootPairing.flip x₁₇))) =
      ↑(LinearMap.toPerfPair (RootPairing.toLinearMap (RootPairing.flip x₁₆))) ∘ₗ x₂₀}
  {h₁ :
    Eq (α := x₀ → x₁₀)
      (Function.comp.{u_1 + 1, u_3 + 1, u_6 + 1} (β := x₂) ⇑x₁₉ ⇑(RootPairing.root x₁₆))
      (Function.comp.{u_1 + 1, u_5 + 1, u_6 + 1} (β := x₉) ⇑(RootPairing.root x₁₇) ⇑x₂₁)}
  {h₂ :
    Eq (α := x₉ → x₃)
      (Function.comp.{u_5 + 1, u_7 + 1, u_4 + 1} (β := x₁₁) ⇑x₂₀ ⇑(RootPairing.coroot x₁₇))
      (Function.comp.{u_5 + 1, u_1 + 1, u_4 + 1} (β := x₀) ⇑(RootPairing.coroot x₁₆)
        ⇑(Equiv.symm x₂₁))}
  {x₂₂ : x₂ →ₗ[x₁] x₁₀} {x₂₃ : x₁₁ →ₗ[x₁] x₃} {x₂₄ : x₀ ≃ x₉}
  {h₃ :
    LinearMap.dualMap x₂₂ ∘ₗ
        ↑(LinearMap.toPerfPair (RootPairing.toLinearMap (RootPairing.flip x₁₇))) =
      ↑(LinearMap.toPerfPair (RootPairing.toLinearMap (RootPairing.flip x₁₆))) ∘ₗ x₂₃}
  {h₄ :
    Eq (α := x₀ → x₁₀)
      (Function.comp.{u_1 + 1, u_3 + 1, u_6 + 1} (β := x₂) ⇑x₂₂ ⇑(RootPairing.root x₁₆))
      (Function.comp.{u_1 + 1, u_5 + 1, u_6 + 1} (β := x₉) ⇑(RootPairing.root x₁₇) ⇑x₂₄)}
  {h₅ :
    Eq (α := x₉ → x₃)
      (Function.comp.{u_5 + 1, u_7 + 1, u_4 + 1} (β := x₁₁) ⇑x₂₃ ⇑(RootPairing.coroot x₁₇))
      (Function.comp.{u_5 + 1, u_1 + 1, u_4 + 1} (β := x₀) ⇑(RootPairing.coroot x₁₆)
        ⇑(Equiv.symm x₂₄))}
  (h₆ :
    { weightMap := x₁₉, coweightMap := x₂₀, indexEquiv := x₂₁, weight_coweight_transpose := h₀,
        root_weightMap := h₁, coroot_coweightMap := h₂ : RootPairing.Hom x₁₆ x₁₇ } =
      { weightMap := x₂₂, coweightMap := x₂₃, indexEquiv := x₂₄, weight_coweight_transpose := h₃,
        root_weightMap := h₄, coroot_coweightMap := h₅ })
  (x₂₅ : x₁₉ ≍ x₂₂ → x₂₀ ≍ x₂₃ → x₂₁ ≍ x₂₄ → x₁₈) : x₁₈
```

## c=484792 StarMulEquiv.mk.congr_simp  [theorem; Mathlib.Algebra.Star.MonoidHom]  L1 alpha_norm n=598 spans=91/29
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u_6} {x₁ : Type u_7} [Mul x₀] [Mul x₁] [Star x₀]
  [Star x₁] (x₂ x₃ : x₀ ≃* x₁) (h₀ : x₂ = x₃)
  (h₁ :
    ∀ (x₄ : x₀),
      Equiv.toFun (MulEquiv.toEquiv x₂) (Star.star x₄) =
        Star.star (Equiv.toFun (MulEquiv.toEquiv x₂) x₄)) :
  { toMulEquiv := x₂, map_star' := h₁ : x₀ ≃⋆* x₁ } =
    { toMulEquiv := x₃,
      map_star' :=
        Eq.ndrec (motive := fun (x_scmdb0 : x₀ ≃* x₁) ↦
          ∀ (x_scmdb1 : x₀),
            Equiv.toFun (MulEquiv.toEquiv x_scmdb0) (Star.star x_scmdb1) =
              Star.star (Equiv.toFun (MulEquiv.toEquiv x_scmdb0) x_scmdb1))
          h₁ h₀ }
```

## c=72314 CategoryTheory.Functor.CorepresentableBy.equivUliftCoyonedaIso  [def; Mathlib.CategoryTheory.Yoneda]  L1 alpha_norm n=266 spans=25/8
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category.{v₁, u₁} x₀] (x₁ : CategoryTheory.Functor x₀ (Type (max w v₁)))
  (x₂ : x₀) :
  CategoryTheory.Functor.CorepresentableBy x₁ x₂ ≃
    (CategoryTheory.Functor.obj CategoryTheory.uliftCoyoneda.{w, v₁, u₁} (Opposite.op x₂) ≅ x₁)
```

## c=132956 CategoryTheory.prod.associativity_unitIso  [theorem; Mathlib.CategoryTheory.Products.Associator]  L1 alpha_norm n=692 spans=95/36
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
(x₀ : Type u₁)
  [CategoryTheory.Category.{v₁, u₁} x₀] (x₁ : Type u₂) [CategoryTheory.Category.{v₂, u₂} x₁]
  (x₂ : Type u₃) [CategoryTheory.Category.{v₃, u₃} x₂] :
  Eq (α :=
    CategoryTheory.Iso (C := (x₀ × x₁) × x₂ ⥤ (x₀ × x₁) × x₂) (𝟭 ((x₀ × x₁) × x₂))
      (𝟭 ((x₀ × x₁) × x₂)))
    (CategoryTheory.Equivalence.unitIso (CategoryTheory.prod.associativity x₀ x₁ x₂) :
      CategoryTheory.Iso (C := (x₀ × x₁) × x₂ ⥤ (x₀ × x₁) × x₂) (𝟭 ((x₀ × x₁) × x₂))
        (CategoryTheory.Equivalence.functor (CategoryTheory.prod.associativity x₀ x₁ x₂) ⋙
          CategoryTheory.Equivalence.inverse (CategoryTheory.prod.associativity x₀ x₁ x₂)))
    (CategoryTheory.Iso.refl (𝟭 ((x₀ × x₁) × x₂)))
```

## c=5269 AddEquiv.symmEquiv_symm_apply_apply  [theorem; Mathlib.Algebra.Group.Equiv.Defs]  L0 alpha_norm n=154 spans=32/7
tries: [[0, 'alpha_norm']]
```
(x₀ : Type u_9) (x₁ : Type u_10) [Add x₀] [Add x₁]
  (x₂ : x₁ ≃+ x₀) (x₃ : x₀) :
  ((Equiv.symm (AddEquiv.symmEquiv x₀ x₁)) x₂) x₃ = (AddEquiv.symm x₂) x₃
```

## c=27357 Algebra.TensorProduct.liftEquivRight.congr_simp  [theorem; Mathlib.RingTheory.Etale.Finite]  L0 alpha_norm n=325 spans=54/12
tries: [[0, 'alpha_norm']]
```
(x₀ : Type uR) (x₁ : Type uS)
  (x₂ : Type uB) [CommSemiring x₀] [CommSemiring x₁] [Algebra x₀ x₁] [Semiring x₂] [Algebra x₀ x₂]
  (x₃ : Type u_3) [CommRing x₃] [Algebra x₀ x₃] [Algebra x₁ x₃] [IsScalarTower x₀ x₁ x₃] :
  Algebra.TensorProduct.liftEquivRight x₀ x₁ x₂ x₃ =
    Algebra.TensorProduct.liftEquivRight x₀ x₁ x₂ x₃
```


# sig|alpha_univ

## c=222013 HomologicalComplex.cyclesMapIso_hom  [theorem; Mathlib.Algebra.Homology.ShortComplex.HomologicalComplex]  L0 alpha_univ n=404 spans=47/12
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u_1} [CategoryTheory.Category x₀]
  [CategoryTheory.Limits.HasZeroMorphisms x₀] {x₁ : Type u_2} {x₂ : ComplexShape x₁}
  {x₃ x₄ : HomologicalComplex x₀ x₂} (x₅ : x₃ ≅ x₄) (x₆ : x₁) [HomologicalComplex.HasHomology x₃ x₆]
  [HomologicalComplex.HasHomology x₄ x₆] :
  CategoryTheory.Iso.hom (HomologicalComplex.cyclesMapIso x₅ x₆) =
    HomologicalComplex.cyclesMap (CategoryTheory.Iso.hom x₅) x₆
```

## c=202873 FirstOrder.Language.StrongHomClass.toEquiv  [def; Mathlib.ModelTheory.Basic]  L0 alpha_univ n=268 spans=34/6
tries: [[0, 'alpha_univ']]
```
{x₀ : FirstOrder.Language}
  {x₁ : Type u_3} {x₂ : Type u_4} {x₃ : Type u_5} [FirstOrder.Language.Structure x₀ x₂]
  [FirstOrder.Language.Structure x₀ x₃] [EquivLike x₁ x₂ x₃]
  [FirstOrder.Language.StrongHomClass x₀ x₁ x₂ x₃] : x₁ → FirstOrder.Language.Equiv x₀ x₂ x₃
```

## c=121301 CategoryTheory.ShortComplex.homologyMapIso  [def; Mathlib.Algebra.Homology.ShortComplex.Homology]  L0 alpha_univ n=324 spans=30/9
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CategoryTheory.Category x₀]
  [CategoryTheory.Limits.HasZeroMorphisms x₀] {x₁ x₂ : CategoryTheory.ShortComplex x₀}
  (x₃ : x₁ ≅ x₂) [CategoryTheory.ShortComplex.HasHomology x₁]
  [CategoryTheory.ShortComplex.HasHomology x₂] :
  CategoryTheory.ShortComplex.homology x₁ ≅ CategoryTheory.ShortComplex.homology x₂
```

## c=118296 CategoryTheory.RightRigidCategory.recOn  [def; Mathlib.CategoryTheory.Monoidal.Rigid.Basic]  L0 alpha_univ n=274 spans=36/7
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CategoryTheory.Category x₀]
  [CategoryTheory.MonoidalCategory x₀] {x₁ : CategoryTheory.RightRigidCategory x₀ → Sort u_1}
  (x₃ : CategoryTheory.RightRigidCategory x₀)
  (x₄ : [x₅ : (x₆ : x₀) → CategoryTheory.HasRightDual x₆] → x₁ { rightDual := x₅ }) : x₁ x₃
```

## c=70728 CategoryTheory.Equivalence.symmEquivFunctor_obj  [theorem; Mathlib.CategoryTheory.Equivalence.Symmetry]  L0 alpha_univ n=247 spans=27/8
tries: [[0, 'alpha_univ']]
```
(x₀ : Type u_1)
  [CategoryTheory.Category x₀] (x₁ : Type u_2) [CategoryTheory.Category x₁] (x₂ : x₀ ≌ x₁) :
  CategoryTheory.Functor.obj (CategoryTheory.Equivalence.symmEquivFunctor x₀ x₁) x₂ =
    Opposite.op (CategoryTheory.Equivalence.symm x₂)
```

## c=134134 CategoryTheory.unitCompPartialBijectiveAux  [def; Mathlib.CategoryTheory.Adjunction.Reflective]  L0 alpha_univ n=363 spans=43/12
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u₁} {x₁ : Type u₂}
  [CategoryTheory.Category x₀] [CategoryTheory.Category x₁] {x₂ : CategoryTheory.Functor x₁ x₀}
  [CategoryTheory.Reflective x₂] (x₃ : x₀) (x₄ : x₁) :
  (x₃ ⟶ CategoryTheory.Functor.obj x₂ x₄) ≃
    (CategoryTheory.Functor.obj x₂ (CategoryTheory.Functor.obj (CategoryTheory.reflector x₂) x₃) ⟶
      CategoryTheory.Functor.obj x₂ x₄)
```

## c=108128 CategoryTheory.NatTrans.IsMonoidal.whiskerRight  [instance; Mathlib.CategoryTheory.Monoidal.NaturalTransformation]  L0 alpha_univ n=543 spans=55/15
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category x₀] [CategoryTheory.MonoidalCategory x₀] {x₁ : Type u₂}
  [CategoryTheory.Category x₁] [CategoryTheory.MonoidalCategory x₁] {x₂ : Type u₃}
  [CategoryTheory.Category x₂] [CategoryTheory.MonoidalCategory x₂] {x₃ x₄ : x₀ ⥤ x₁} (x₅ : x₃ ⟶ x₄)
  [CategoryTheory.Functor.LaxMonoidal x₃] [CategoryTheory.Functor.LaxMonoidal x₄] {x₆ : x₁ ⥤ x₂}
  [CategoryTheory.Functor.LaxMonoidal x₆] [CategoryTheory.NatTrans.IsMonoidal x₅] :
  CategoryTheory.NatTrans.IsMonoidal (CategoryTheory.Functor.whiskerRight x₅ x₆)
```

## c=3559 AddCommGrpCat.instSMulIntHom  [instance; Mathlib.Algebra.Category.Grp.Preadditive]  L0 alpha_univ n=42 spans=9/4
tries: [[0, 'alpha_univ']]
```
{x₀ x₁ : AddCommGrpCat} : SMul ℤ (x₀ ⟶ x₁)
```

## c=121662 CategoryTheory.ShortComplex.mapCyclesIso  [def; Mathlib.Algebra.Homology.ShortComplex.PreservesHomology]  L0 alpha_univ n=573 spans=48/14
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  [CategoryTheory.Category x₀] [CategoryTheory.Category x₁]
  [CategoryTheory.Limits.HasZeroMorphisms x₀] [CategoryTheory.Limits.HasZeroMorphisms x₁]
  (x₂ : CategoryTheory.ShortComplex x₀) (x₃ : CategoryTheory.Functor x₀ x₁)
  [CategoryTheory.Functor.PreservesZeroMorphisms x₃]
  [CategoryTheory.ShortComplex.HasLeftHomology x₂]
  [CategoryTheory.Functor.PreservesLeftHomologyOf x₃ x₂] :
  CategoryTheory.ShortComplex.cycles (CategoryTheory.ShortComplex.map x₂ x₃) ≅
    CategoryTheory.Functor.obj x₃ (CategoryTheory.ShortComplex.cycles x₂)
```

## c=92388 CategoryTheory.Limits.MultispanShape.ctorIdx  [def; Mathlib.CategoryTheory.Limits.Shapes.Multiequalizer]  L0 alpha_univ n=42 spans=3/2
tries: [[0, 'alpha_univ']]
```
: CategoryTheory.Limits.MultispanShape → ℕ
```

## c=92809 CategoryTheory.Limits.PreservesWellOrderContinuousOfShape.rec  [rec; Mathlib.CategoryTheory.Limits.Preserves.Shapes.Preorder]  L0 alpha_univ n=520 spans=58/11
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u}
  {x₁ : Type u'} [CategoryTheory.Category x₀] [CategoryTheory.Category x₁] {x₂ : Type w}
  [LinearOrder x₂] {x₃ : CategoryTheory.Functor x₀ x₁}
  {x₄ : CategoryTheory.Limits.PreservesWellOrderContinuousOfShape x₂ x₃ → Sort u_1}
  (x₅ :
    (h₁ :
        ∀ (x₆ : x₂),
          Order.IsSuccLimit x₆ →
            CategoryTheory.Limits.PreservesColimitsOfShape (↑(Set.Iio x₆)) x₃) →
      x₄ { preservesColimitsOfShape := h₁ })
  (h₃ : CategoryTheory.Limits.PreservesWellOrderContinuousOfShape x₂ x₃) : x₄ h₃
```

## c=100061 CategoryTheory.Limits.wideCoequalizer.π_epi  [instance; Mathlib.CategoryTheory.Limits.Shapes.WideEqualizers]  L0 alpha_univ n=223 spans=27/6
tries: [[0, 'alpha_univ']]
```
{x₀ : Type w} {x₁ : Type u}
  [CategoryTheory.Category x₁] {x₂ x₃ : x₁} {x₄ : x₀ → (x₂ ⟶ x₃)}
  [CategoryTheory.Limits.HasWideCoequalizer x₄] [Nonempty x₀] :
  CategoryTheory.Epi (CategoryTheory.Limits.wideCoequalizer.π x₄)
```

## c=120370 CategoryTheory.ShortComplex.RightHomologyMapData.smul_φH  [theorem; Mathlib.Algebra.Homology.ShortComplex.Linear]  L0 alpha_univ n=579 spans=54/14
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u_1}
  {x₁ : Type u_2} [Semiring x₀] [CategoryTheory.Category x₁] [CategoryTheory.Preadditive x₁]
  [CategoryTheory.Linear x₀ x₁] {x₂ x₃ : CategoryTheory.ShortComplex x₁} {x₄ : x₂ ⟶ x₃}
  {x₅ : CategoryTheory.ShortComplex.RightHomologyData x₂}
  {x₆ : CategoryTheory.ShortComplex.RightHomologyData x₃}
  (x₇ : CategoryTheory.ShortComplex.RightHomologyMapData x₄ x₅ x₆) (x₈ : x₀) :
  CategoryTheory.ShortComplex.RightHomologyMapData.φH
      (CategoryTheory.ShortComplex.RightHomologyMapData.smul x₇ x₈) =
    x₈ • CategoryTheory.ShortComplex.RightHomologyMapData.φH x₇
```

## c=97172 CategoryTheory.Limits.instEpiFactorThruImageOfHasLimitWalkingParallelPairParallelPair  [instance; Mathlib.CategoryTheory.Limits.Shapes.Images]  L0 alpha_univ n=317 spans=36/9
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CategoryTheory.Category x₀] {x₁ x₂ : x₀} (x₃ : x₁ ⟶ x₂)
  [CategoryTheory.Limits.HasImage x₃]
  [∀ {x₄ : x₀} (x₅ x₆ : CategoryTheory.Limits.image x₃ ⟶ x₄),
      CategoryTheory.Limits.HasLimit (CategoryTheory.Limits.parallelPair x₅ x₆)] :
  CategoryTheory.Epi (CategoryTheory.Limits.factorThruImage x₃)
```

## c=109368 CategoryTheory.ObjectProperty.instHasKernelsFullSubcategoryOfIsClosedUnderKernels  [instance; Mathlib.CategoryTheory.ObjectProperty.Kernels]  L0 alpha_univ n=314 spans=23/7
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u_1} [CategoryTheory.Category x₀] [CategoryTheory.Limits.HasZeroMorphisms x₀]
  (x₁ : CategoryTheory.ObjectProperty x₀) [CategoryTheory.ObjectProperty.IsClosedUnderKernels x₁]
  [CategoryTheory.Limits.HasKernels x₀] :
  CategoryTheory.Limits.HasKernels (CategoryTheory.ObjectProperty.FullSubcategory x₁)
```

## c=90459 CategoryTheory.Limits.HasImageMap.casesOn  [def; Mathlib.CategoryTheory.Limits.Shapes.Images]  L0 alpha_univ n=420 spans=51/13
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CategoryTheory.Category x₀]
  {x₁ x₂ : CategoryTheory.Arrow x₀} [CategoryTheory.Limits.HasImage (CategoryTheory.Arrow.hom x₁)]
  [CategoryTheory.Limits.HasImage (CategoryTheory.Arrow.hom x₂)] {x₃ : x₁ ⟶ x₂}
  {x₄ : CategoryTheory.Limits.HasImageMap x₃ → Sort u_1} (h₁ : CategoryTheory.Limits.HasImageMap x₃)
  (x₅ : (h₂ : Nonempty (CategoryTheory.Limits.ImageMap x₃)) → x₄ { has_image_map := h₂ }) : x₄ h₁
```

## c=103352 CategoryTheory.MonoidalCategory.Arrow.PushoutProduct.associator.congr_simp  [theorem; Mathlib.CategoryTheory.Monoidal.Arrow]  L0 alpha_univ n=2011 spans=128/47
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u}
  [CategoryTheory.Category x₀] [CategoryTheory.Limits.HasPushouts x₀]
  [CategoryTheory.MonoidalCategory x₀] (x₁ x₂ x₃ : CategoryTheory.Arrow x₀)
  [CategoryTheory.Limits.PreservesColimit
      (CategoryTheory.Limits.span
        (CategoryTheory.MonoidalCategoryStruct.whiskerRight (CategoryTheory.Arrow.hom x₁)
          (CategoryTheory.Arrow.left x₂))
        (CategoryTheory.MonoidalCategoryStruct.whiskerLeft (CategoryTheory.Arrow.left x₁)
          (CategoryTheory.Arrow.hom x₂)))
      (CategoryTheory.MonoidalCategory.tensorRight (CategoryTheory.Arrow.left x₃))]
  [CategoryTheory.Limits.PreservesColimit
      (CategoryTheory.Limits.span
        (CategoryTheory.MonoidalCategoryStruct.whiskerRight (CategoryTheory.Arrow.hom x₁)
          (CategoryTheory.Arrow.left x₂))
        (CategoryTheory.MonoidalCategoryStruct.whiskerLeft (CategoryTheory.Arrow.left x₁)
          (CategoryTheory.Arrow.hom x₂)))
      (CategoryTheory.MonoidalCategory.tensorRight (CategoryTheory.Arrow.right x₃))]
  [CategoryTheory.Limits.PreservesColimit
      (CategoryTheory.Limits.span
        (CategoryTheory.MonoidalCategoryStruct.whiskerRight (CategoryTheory.Arrow.hom x₂)
          (CategoryTheory.Arrow.left x₃))
        (CategoryTheory.MonoidalCategoryStruct.whiskerLeft (CategoryTheory.Arrow.left x₂)
          (CategoryTheory.Arrow.hom x₃)))
      (CategoryTheory.MonoidalCategory.tensorLeft (CategoryTheory.Arrow.left x₁))]
  [CategoryTheory.Limits.PreservesColimit
      (CategoryTheory.Limits.span
        (CategoryTheory.MonoidalCategoryStruct.whiskerRight (CategoryTheory.Arrow.hom x₂)
          (CategoryTheory.Arrow.left x₃))
        (CategoryTheory.MonoidalCategoryStruct.whiskerLeft (CategoryTheory.Arrow.left x₂)
          (CategoryTheory.Arrow.hom x₃)))
      (CategoryTheory.MonoidalCategory.tensorLeft (CategoryTheory.Arrow.right x₁))] :
  CategoryTheory.MonoidalCategory.Arrow.PushoutProduct.associator x₁ x₂ x₃ =
    CategoryTheory.MonoidalCategory.Arrow.PushoutProduct.associator x₁ x₂ x₃
```

## c=80420 CategoryTheory.GrothendieckTopology.IsLocalSite.point.congr_simp  [theorem; Mathlib.CategoryTheory.Sites.LocalSite]  L0 alpha_univ n=302 spans=22/7
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u}
  [CategoryTheory.Category x₀] (x₁ : CategoryTheory.GrothendieckTopology x₀)
  [CategoryTheory.LocallySmall x₀] [CategoryTheory.GrothendieckTopology.IsLocalSite x₁] :
  CategoryTheory.GrothendieckTopology.IsLocalSite.point x₁ =
    CategoryTheory.GrothendieckTopology.IsLocalSite.point x₁
```

## c=114546 CategoryTheory.Presieve.FamilyOfElements.localPreimage  [def; Mathlib.CategoryTheory.Sites.LocallySurjective]  L0 alpha_univ n=262 spans=32/9
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u}
  [CategoryTheory.Category x₀] {x₁ x₂ : x₀ᵒᵖ ⥤ Type w} (x₃ : x₁ ⟶ x₂) {x₄ : x₀ᵒᵖ}
  (x₅ : CategoryTheory.Functor.obj x₂ x₄) :
  CategoryTheory.Presieve.FamilyOfElements x₁
    (CategoryTheory.Sieve.arrows (CategoryTheory.Presheaf.imageSieve x₃ x₅))
```

## c=225312 HomotopicalAlgebra.instWeakEquivalenceInlOfIsStableUnderCobaseChangeTrivialCofibrationsOfCofibration  [instance; Mathlib.AlgebraicTopology.ModelCategory.Instances]  L0 alpha_univ n=506 spans=44/12
tries: [[0, 'alpha_univ']]
```
(x₀ : Type u) [CategoryTheory.Category x₀] [HomotopicalAlgebra.CategoryWithWeakEquivalences x₀]
  [HomotopicalAlgebra.CategoryWithCofibrations x₀] {x₁ x₂ x₃ : x₀} (x₄ : x₁ ⟶ x₂) (x₅ : x₁ ⟶ x₃)
  [CategoryTheory.Limits.HasPushout x₄ x₅]
  [CategoryTheory.MorphismProperty.IsStableUnderCobaseChange
      (HomotopicalAlgebra.trivialCofibrations x₀)]
  [HomotopicalAlgebra.Cofibration x₅] [HomotopicalAlgebra.WeakEquivalence x₅] :
  HomotopicalAlgebra.WeakEquivalence (CategoryTheory.Limits.pushout.inl x₄ x₅)
```

## c=541077 TopCat.singularHomology₀ε  [def; Mathlib.AlgebraicTopology.SingularHomology.HomologyZero]  L0 alpha_univ n=314 spans=30/9
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CategoryTheory.Category x₀]
  [CategoryTheory.Limits.HasCoproducts x₀] [CategoryTheory.Preadditive x₀]
  [CategoryTheory.CategoryWithHomology x₀] (x₁ : TopCat) (x₂ : x₀) :
  CategoryTheory.Functor.obj
      (CategoryTheory.Functor.obj (AlgebraicTopology.singularHomologyFunctor x₀ 0) x₂) x₁ ⟶
    x₂
```

## c=118346 CategoryTheory.RingObjCat.X  [projection; Mathlib.CategoryTheory.Monoidal.Ring]  L0 alpha_univ n=169 spans=16/4
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CategoryTheory.Category x₀]
  [CategoryTheory.CartesianMonoidalCategory x₀] [CategoryTheory.BraidedCategory x₀]
  (x₁ : CategoryTheory.RingObjCat x₀) : x₀
```

## c=100032 CategoryTheory.Limits.weakPullback.lift_snd_assoc  [theorem; Mathlib.CategoryTheory.Limits.WeakLimits.WeakPullbacks]  L0 alpha_univ n=353 spans=60/16
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u_1}
  [CategoryTheory.Category x₀] {x₁ x₂ x₃ x₄ : x₀} {x₅ : x₂ ⟶ x₄} {x₆ : x₃ ⟶ x₄}
  [CategoryTheory.Limits.HasWeakPullback x₅ x₆] (x₇ : x₁ ⟶ x₂) (x₈ : x₁ ⟶ x₃)
  (h₀ : x₇ ≫ x₅ = x₈ ≫ x₆) {x₉ : x₀} (x₁₀ : x₃ ⟶ x₉) :
  CategoryTheory.Limits.weakPullback.lift x₇ x₈ h₀ ≫
      CategoryTheory.Limits.weakPullback.snd x₅ x₆ ≫ x₁₀ =
    x₈ ≫ x₁₀
```

## c=55722 Cardinal.lt_cof_power  [theorem; Mathlib.SetTheory.Cardinal.Cofinality.Ordinal]  L0 alpha_univ n=93 spans=20/8
tries: [[0, 'alpha_univ']]
```
{x₀ x₁ : Cardinal} (h₀ : ℵ₀ ≤ x₀) (h₁ : 1 < x₁) :
  x₀ < Ordinal.cof (Cardinal.ord (x₁ ^ x₀))
```

## c=108973 CategoryTheory.ObjectProperty.IsStableUnderRetracts.of_retract  [projection; Mathlib.CategoryTheory.ObjectProperty.Retract]  L0 alpha_univ n=220 spans=29/4
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u}
  {x₁ : CategoryTheory.Category x₀} {x₂ : CategoryTheory.ObjectProperty x₀}
  [h₀ : CategoryTheory.ObjectProperty.IsStableUnderRetracts x₂] {x₃ x₄ : x₀}
  (x₅ : CategoryTheory.Retract x₃ x₄) : x₂ x₄ → x₂ x₃
```


# sig|binder_info_mismatch

## c=165945 DiffeologicalSpace.CorePlotsOn.mk.inj  [theorem; Mathlib.Geometry.Diffeology.Basic]  L6 binder_info_mismatch n=27791 spans=2232/982
tries: [[0, 'elab_error'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'binder_info_mismatch'], [4, 'binder_info_mismatch'], [5, 'binder_info_mismatch'], [6, 'binder_info_mismatch']]
```
{x₀ : Type u_1}
  {x₁ :
    {x₂ : Nat} →
      {x₃ : Set.{0} (EuclideanSpace.{0, 0} Real (Fin x₂))} →
        @IsOpen.{0} (EuclideanSpace.{0, 0} Real (Fin x₂))
            (@PiLp.topologicalSpace.{0, 0}
              (@OfNat.ofNat.{0} ENNReal (nat_lit 2)
                (@instOfNatAtLeastTwo.{0} ENNReal (nat_lit 2)
                  (@AddMonoidWithOne.toNatCast.{0} ENNReal
                    (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} ENNReal
                      ENNReal.instAddCommMonoidWithOne))
                  PiLp.innerProductSpace._proof_1))
              (Fin x₂) (fun (x_scmdb0 : Fin x₂) ↦ Real) fun (x_scmdb1 : Fin x₂) ↦
              @UniformSpace.toTopologicalSpace.{0} Real
                (@PseudoMetricSpace.toUniformSpace.{0} Real Real.pseudoMetricSpace))
            x₃ →
          (EuclideanSpace.{0, 0} Real (Fin x₂) → x₀) → Prop}
  {h₁ :
    ∀ {x₄ : Nat} {x₅ : Set.{0} (EuclideanSpace.{0, 0} Real (Fin x₄))}
      (h₂ :
        @IsOpen.{0} (EuclideanSpace.{0, 0} Real (Fin x₄))
          (@PiLp.topologicalSpace.{0, 0}
            (@OfNat.ofNat.{0} ENNReal (nat_lit 2)
              (@instOfNatAtLeastTwo.{0} ENNReal (nat_lit 2)
                (@AddMonoidWithOne.toNatCast.{0} ENNReal
                  (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} ENNReal
                    ENNReal.instAddCommMonoidWithOne))
                PiLp.innerProductSpace._proof_1))
            (Fin x₄) (fun (x_scmdb0 : Fin x₄) ↦ Real) fun (x_scmdb1 : Fin x₄) ↦
            @UniformSpace.toTopologicalSpace.{0} Real
              (@PseudoMetricSpace.toUniformSpace.{0} Real Real.pseudoMetricSpace))
          x₅)
      {x₆ x₇ : EuclideanSpace.{0, 0} Real (Fin x₄) → x₀},
      @Set.EqOn.{0, u_1} (EuclideanSpace.{0, 0} Real (Fin x₄)) x₀ x₆ x₇ x₅ →
        Iff (@x₁ x₄ x₅ h₂ x₆) (@x₁ x₄ x₅ h₂ x₇)}
  {x₈ : {x₉ : Nat} → (EuclideanSpace.{0, 0} Real (Fin x₉) → x₀) → Prop}
  {h₄ :
    autoParam.{0}
      (∀ {x₁₀ : Nat} {x₁₁ : EuclideanSpace.{0, 0} Real (Fin x₁₀) → x₀},
        Iff
          (@x₁ x₁₀ (@Set.univ.{0} (EuclideanSpace.{0, 0} Real (Fin x₁₀)))
            (@isOpen_univ.{0} (EuclideanSpace.{0, 0} Real (Fin x₁₀))
              (@PiLp.topologicalSpace.{0, 0}
                (@OfNat.ofNat.{0} ENNReal (nat_lit 2)
                  (@instOfNatAtLeastTwo.{0} ENNReal (nat_lit 2)
                    (@AddMonoidWithOne.toNatCast.{0} ENNReal
                      (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} ENNReal
                        ENNReal.instAddCommMonoidWithOne))
        
…[truncated]
```

## c=165946 DiffeologicalSpace.CorePlotsOn.mk.injEq  [theorem; Mathlib.Geometry.Diffeology.Basic]  L6 binder_info_mismatch n=27386 spans=2222/975
tries: [[0, 'elab_error'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'binder_info_mismatch'], [4, 'binder_info_mismatch'], [5, 'binder_info_mismatch'], [6, 'binder_info_mismatch']]
```
{x₀ : Type u_1}
  (x₁ :
    {x₂ : Nat} →
      {x₃ : Set.{0} (EuclideanSpace.{0, 0} Real (Fin x₂))} →
        @IsOpen.{0} (EuclideanSpace.{0, 0} Real (Fin x₂))
            (@PiLp.topologicalSpace.{0, 0}
              (@OfNat.ofNat.{0} ENNReal (nat_lit 2)
                (@instOfNatAtLeastTwo.{0} ENNReal (nat_lit 2)
                  (@AddMonoidWithOne.toNatCast.{0} ENNReal
                    (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} ENNReal
                      ENNReal.instAddCommMonoidWithOne))
                  PiLp.innerProductSpace._proof_1))
              (Fin x₂) (fun (x_scmdb0 : Fin x₂) ↦ Real) fun (x_scmdb1 : Fin x₂) ↦
              @UniformSpace.toTopologicalSpace.{0} Real
                (@PseudoMetricSpace.toUniformSpace.{0} Real Real.pseudoMetricSpace))
            x₃ →
          (EuclideanSpace.{0, 0} Real (Fin x₂) → x₀) → Prop)
  (h₁ :
    ∀ {x₄ : Nat} {x₅ : Set.{0} (EuclideanSpace.{0, 0} Real (Fin x₄))}
      (h₂ :
        @IsOpen.{0} (EuclideanSpace.{0, 0} Real (Fin x₄))
          (@PiLp.topologicalSpace.{0, 0}
            (@OfNat.ofNat.{0} ENNReal (nat_lit 2)
              (@instOfNatAtLeastTwo.{0} ENNReal (nat_lit 2)
                (@AddMonoidWithOne.toNatCast.{0} ENNReal
                  (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} ENNReal
                    ENNReal.instAddCommMonoidWithOne))
                PiLp.innerProductSpace._proof_1))
            (Fin x₄) (fun (x_scmdb0 : Fin x₄) ↦ Real) fun (x_scmdb1 : Fin x₄) ↦
            @UniformSpace.toTopologicalSpace.{0} Real
              (@PseudoMetricSpace.toUniformSpace.{0} Real Real.pseudoMetricSpace))
          x₅)
      {x₆ x₇ : EuclideanSpace.{0, 0} Real (Fin x₄) → x₀},
      @Set.EqOn.{0, u_1} (EuclideanSpace.{0, 0} Real (Fin x₄)) x₀ x₆ x₇ x₅ →
        Iff (@x₁ x₄ x₅ h₂ x₆) (@x₁ x₄ x₅ h₂ x₇))
  (x₈ : {x₉ : Nat} → (EuclideanSpace.{0, 0} Real (Fin x₉) → x₀) → Prop)
  (h₄ :
    ∀ {x₁₀ : Nat} {x₁₁ : EuclideanSpace.{0, 0} Real (Fin x₁₀) → x₀},
      Iff
        (@x₁ x₁₀ (@Set.univ.{0} (EuclideanSpace.{0, 0} Real (Fin x₁₀)))
          (@isOpen_univ.{0} (EuclideanSpace.{0, 0} Real (Fin x₁₀))
            (@PiLp.topologicalSpace.{0, 0}
              (@OfNat.ofNat.{0} ENNReal (nat_lit 2)
                (@instOfNatAtLeastTwo.{0} ENNReal (nat_lit 2)
                  (@AddMonoidWithOne.toNatCast.{0} ENNReal
                    (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} ENNReal
                      ENNReal.instAddCommMonoidWithOne))
                  PiLp.innerProductSpace._proof
…[truncated]
```

## c=165947 DiffeologicalSpace.CorePlotsOn.mk.noConfusion  [def; Mathlib.Geometry.Diffeology.Basic]  L6 binder_info_mismatch n=28907 spans=2324/1017
tries: [[0, 'elab_error'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'binder_info_mismatch'], [4, 'binder_info_mismatch'], [5, 'binder_info_mismatch'], [6, 'binder_info_mismatch']]
```
{x₀ : Type u_1} {x₁ : Sort u}
  {x₂ :
    {x₃ : Nat} →
      {x₄ : Set.{0} (EuclideanSpace.{0, 0} Real (Fin x₃))} →
        @IsOpen.{0} (EuclideanSpace.{0, 0} Real (Fin x₃))
            (@PiLp.topologicalSpace.{0, 0}
              (@OfNat.ofNat.{0} ENNReal (nat_lit 2)
                (@instOfNatAtLeastTwo.{0} ENNReal (nat_lit 2)
                  (@AddMonoidWithOne.toNatCast.{0} ENNReal
                    (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} ENNReal
                      ENNReal.instAddCommMonoidWithOne))
                  PiLp.innerProductSpace._proof_1))
              (Fin x₃) (fun (x_scmdb0 : Fin x₃) ↦ Real) fun (x_scmdb1 : Fin x₃) ↦
              @UniformSpace.toTopologicalSpace.{0} Real
                (@PseudoMetricSpace.toUniformSpace.{0} Real Real.pseudoMetricSpace))
            x₄ →
          (EuclideanSpace.{0, 0} Real (Fin x₃) → x₀) → Prop}
  {h₁ :
    ∀ {x₅ : Nat} {x₆ : Set.{0} (EuclideanSpace.{0, 0} Real (Fin x₅))}
      (h₂ :
        @IsOpen.{0} (EuclideanSpace.{0, 0} Real (Fin x₅))
          (@PiLp.topologicalSpace.{0, 0}
            (@OfNat.ofNat.{0} ENNReal (nat_lit 2)
              (@instOfNatAtLeastTwo.{0} ENNReal (nat_lit 2)
                (@AddMonoidWithOne.toNatCast.{0} ENNReal
                  (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} ENNReal
                    ENNReal.instAddCommMonoidWithOne))
                PiLp.innerProductSpace._proof_1))
            (Fin x₅) (fun (x_scmdb0 : Fin x₅) ↦ Real) fun (x_scmdb1 : Fin x₅) ↦
            @UniformSpace.toTopologicalSpace.{0} Real
              (@PseudoMetricSpace.toUniformSpace.{0} Real Real.pseudoMetricSpace))
          x₆)
      {x₇ x₈ : EuclideanSpace.{0, 0} Real (Fin x₅) → x₀},
      @Set.EqOn.{0, u_1} (EuclideanSpace.{0, 0} Real (Fin x₅)) x₀ x₇ x₈ x₆ →
        Iff (@x₂ x₅ x₆ h₂ x₇) (@x₂ x₅ x₆ h₂ x₈)}
  {x₉ : {x₁₀ : Nat} → (EuclideanSpace.{0, 0} Real (Fin x₁₀) → x₀) → Prop}
  {h₄ :
    autoParam.{0}
      (∀ {x₁₁ : Nat} {x₁₂ : EuclideanSpace.{0, 0} Real (Fin x₁₁) → x₀},
        Iff
          (@x₂ x₁₁ (@Set.univ.{0} (EuclideanSpace.{0, 0} Real (Fin x₁₁)))
            (@isOpen_univ.{0} (EuclideanSpace.{0, 0} Real (Fin x₁₁))
              (@PiLp.topologicalSpace.{0, 0}
                (@OfNat.ofNat.{0} ENNReal (nat_lit 2)
                  (@instOfNatAtLeastTwo.{0} ENNReal (nat_lit 2)
                    (@AddMonoidWithOne.toNatCast.{0} ENNReal
                      (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} ENNReal
                        ENNReal.instAddCommMonoidWi
…[truncated]
```

## c=165948 DiffeologicalSpace.CorePlotsOn.mk.sizeOf_spec  [theorem; Mathlib.Geometry.Diffeology.Basic]  L6 binder_info_mismatch n=13492 spans=1099/485
tries: [[0, 'elab_error'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'binder_info_mismatch'], [4, 'binder_info_mismatch'], [5, 'binder_info_mismatch'], [6, 'binder_info_mismatch']]
```
{x₀ : Type u_1}
  [inst_scmdb0 : SizeOf.{u_1 + 1} x₀]
  (x₁ :
    {x₂ : Nat} →
      {x₃ : Set.{0} (EuclideanSpace.{0, 0} Real (Fin x₂))} →
        @IsOpen.{0} (EuclideanSpace.{0, 0} Real (Fin x₂))
            (@PiLp.topologicalSpace.{0, 0}
              (@OfNat.ofNat.{0} ENNReal (nat_lit 2)
                (@instOfNatAtLeastTwo.{0} ENNReal (nat_lit 2)
                  (@AddMonoidWithOne.toNatCast.{0} ENNReal
                    (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} ENNReal
                      ENNReal.instAddCommMonoidWithOne))
                  PiLp.innerProductSpace._proof_1))
              (Fin x₂) (fun (x_scmdb0 : Fin x₂) ↦ Real) fun (x_scmdb1 : Fin x₂) ↦
              @UniformSpace.toTopologicalSpace.{0} Real
                (@PseudoMetricSpace.toUniformSpace.{0} Real Real.pseudoMetricSpace))
            x₃ →
          (EuclideanSpace.{0, 0} Real (Fin x₂) → x₀) → Prop)
  (h₁ :
    ∀ {x₄ : Nat} {x₅ : Set.{0} (EuclideanSpace.{0, 0} Real (Fin x₄))}
      (h₂ :
        @IsOpen.{0} (EuclideanSpace.{0, 0} Real (Fin x₄))
          (@PiLp.topologicalSpace.{0, 0}
            (@OfNat.ofNat.{0} ENNReal (nat_lit 2)
              (@instOfNatAtLeastTwo.{0} ENNReal (nat_lit 2)
                (@AddMonoidWithOne.toNatCast.{0} ENNReal
                  (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} ENNReal
                    ENNReal.instAddCommMonoidWithOne))
                PiLp.innerProductSpace._proof_1))
            (Fin x₄) (fun (x_scmdb0 : Fin x₄) ↦ Real) fun (x_scmdb1 : Fin x₄) ↦
            @UniformSpace.toTopologicalSpace.{0} Real
              (@PseudoMetricSpace.toUniformSpace.{0} Real Real.pseudoMetricSpace))
          x₅)
      {x₆ x₇ : EuclideanSpace.{0, 0} Real (Fin x₄) → x₀},
      @Set.EqOn.{0, u_1} (EuclideanSpace.{0, 0} Real (Fin x₄)) x₀ x₆ x₇ x₅ →
        Iff (@x₁ x₄ x₅ h₂ x₆) (@x₁ x₄ x₅ h₂ x₇))
  (x₈ : {x₉ : Nat} → (EuclideanSpace.{0, 0} Real (Fin x₉) → x₀) → Prop)
  (h₄ :
    ∀ {x₁₀ : Nat} {x₁₁ : EuclideanSpace.{0, 0} Real (Fin x₁₀) → x₀},
      Iff
        (@x₁ x₁₀ (@Set.univ.{0} (EuclideanSpace.{0, 0} Real (Fin x₁₀)))
          (@isOpen_univ.{0} (EuclideanSpace.{0, 0} Real (Fin x₁₀))
            (@PiLp.topologicalSpace.{0, 0}
              (@OfNat.ofNat.{0} ENNReal (nat_lit 2)
                (@instOfNatAtLeastTwo.{0} ENNReal (nat_lit 2)
                  (@AddMonoidWithOne.toNatCast.{0} ENNReal
                    (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} ENNReal
                      ENNReal.instAddCommMonoidWithOne))
         
…[truncated]
```


# sig|defeq_inst

## c=712530 dist_eq_norm_neg_add'  [theorem; Mathlib.Analysis.Normed.Group.Basic]  L0 defeq_inst n=85 spans=19/7
tries: [[0, 'defeq_inst']]
```
{x₀ : Type u_5} [SeminormedAddGroup x₀] (x₁ x₂ : x₀) :
  Dist.dist x₁ x₂ = ‖-x₂ + x₁‖
```

## c=439449 QuasiSober.casesOn  [def; Mathlib.Topology.Sober]  L0 defeq_inst n=231 spans=47/9
tries: [[0, 'defeq_inst']]
```
{x₀ : Type u_3} [TopologicalSpace x₀] {x₁ : QuasiSober x₀ → Sort u}
  (h₁ : QuasiSober x₀)
  (x₂ :
    (h₂ : ∀ {x₃ : Set x₀}, IsIrreducible x₃ → IsClosed x₃ → ∃ (x₄ : x₀), IsGenericPoint x₄ x₃) →
      x₁ { sober := h₂ }) :
  x₁ h₁
```

## c=104807 CategoryTheory.MonoidalCategory.prodMonoidal_leftUnitor  [theorem; Mathlib.CategoryTheory.Monoidal.Category]  L1 defeq_inst n=440 spans=36/12
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
(x₀ : Type u₁)
  [CategoryTheory.Category.{v₁, u₁} x₀] [CategoryTheory.MonoidalCategory.{v₁, u₁} x₀] (x₁ : Type u₂)
  [CategoryTheory.Category.{v₂, u₂} x₁] [CategoryTheory.MonoidalCategory.{v₂, u₂} x₁]
  (x₂ : x₀ × x₁) :
  CategoryTheory.MonoidalCategoryStruct.leftUnitor x₂ =
    CategoryTheory.Iso.prod (CategoryTheory.MonoidalCategoryStruct.leftUnitor (Prod.fst x₂))
      (CategoryTheory.MonoidalCategoryStruct.leftUnitor (Prod.snd x₂))
```

## c=121754 CategoryTheory.ShortComplex.moduleCatLeftHomologyData_H  [theorem; Mathlib.Algebra.Homology.ShortComplex.ModuleCat]  L1 defeq_inst n=377 spans=34/13
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
{x₀ : Type u} [Ring x₀]
  (x₁ : CategoryTheory.ShortComplex (ModuleCat.{v, u} x₀)) :
  CategoryTheory.ShortComplex.LeftHomologyData.H
      (CategoryTheory.ShortComplex.moduleCatLeftHomologyData x₁) =
    ModuleCat.of x₀
      (↥(LinearMap.ker (ModuleCat.Hom.hom (CategoryTheory.ShortComplex.g x₁))) ⧸
        LinearMap.range (CategoryTheory.ShortComplex.moduleCatToCycles x₁))
```

## c=523202 SubStarSemigroup.recOn  [def; Mathlib.Algebra.Star.NonUnitalSubsemiring]  L0 defeq_inst n=296 spans=53/12
tries: [[0, 'defeq_inst']]
```
{x₀ : Type v} [Mul x₀] [Star x₀] {x₁ : SubStarSemigroup x₀ → Sort u}
  (x₃ : SubStarSemigroup x₀)
  (x₄ :
    (x₅ : Subsemigroup x₀) →
      (h₀ : ∀ {x₆ : x₀}, x₆ ∈ Subsemigroup.carrier x₅ → Star.star x₆ ∈ Subsemigroup.carrier x₅) →
        x₁ { toSubsemigroup := x₅, star_mem' := h₀ }) :
  x₁ x₃
```

## c=68659 CategoryTheory.CreatesColimitsOfShape.mk.noConfusion  [def; Mathlib.CategoryTheory.Limits.Creates]  L6 defeq_inst n=2489 spans=132/21
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'defeq_inst']]
```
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
                      (max (max (max (max (max (u₁ + 1) (w + 1)) (v₁ + 1)) (w' + 1)) (u₂ + 1))
                          (u₁ + 1))
                      (v₂ + 1))
                  (v₁ + 1))
              (w + 1)}
          ({x_scmdb0 : @CategoryTheory.Functor.{w', v₁, w, u₁} x₄ x₅ x₀ x₁} →
            @CategoryTheory.CreatesColimit.{w', w, v₁, v₂, u₁, u₂} x₀ x₁ x₂ x₃ x₄ x₅ x_scmdb0 x₆)
          CategoryTheory.CreatesColimitsOfShape.CreatesColimit._autoParam)
        x₁₀ →
      x₇) :
  x₇
```

## c=440750 Quiver.SchreierGraph.labellingStarEquiv_apply  [theorem; Mathlib.Combinatorics.Quiver.Schreier]  L0 defeq_inst n=273 spans=41/8
tries: [[0, 'defeq_inst']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  [Group x₁] [MulAction x₁ x₀] {x₂ : Type u_3} (x₃ : x₂ → x₁) (x₄ : Quiver.SchreierGraph x₀ x₃)
  (x₅ : Quiver.Star x₄) :
  (Quiver.SchreierGraph.labellingStarEquiv x₃ x₄) x₅ =
    Prefunctor.star (Quiver.SchreierGraph.labelling x₀ x₃) x₄ x₅
```

## c=70040 CategoryTheory.Equalizer.Presieve.Arrows.FirstObj.ext_iff  [theorem; Mathlib.CategoryTheory.Sites.EqualizerSheafCondition]  L1 defeq_inst n=1028 spans=112/24
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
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

## c=747450 uliftZPowersHom_apply_apply  [theorem; Mathlib.Algebra.Category.Grp.ForgetCorepresentable]  L0 defeq_inst n=147 spans=28/9
tries: [[0, 'defeq_inst']]
```
(x₀ : Type u) [Group x₀] (x₁ : x₀) (x₂ : ULift (Multiplicative ℤ)) :
  ((uliftZPowersHom x₀) x₁) x₂ = x₁ ^ Multiplicative.toAdd (MulEquiv.ulift x₂)
```

## c=460957 SSet.relativeCellComplexOfMono.Cell.casesOn  [def; Mathlib.AlgebraicTopology.SimplicialSet.Skeleton]  L1 defeq_inst n=567 spans=78/20
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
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

## c=246286 IsKrasner.casesOn  [def; Mathlib.Analysis.Normed.Field.Krasner]  L0 defeq_inst n=488 spans=95/23
tries: [[0, 'defeq_inst']]
```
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

## c=218770 HasFPowerSeriesWithinOnBall.recOn  [def; Mathlib.Analysis.Analytic.Basic]  L0 defeq_inst n=746 spans=126/24
tries: [[0, 'defeq_inst']]
```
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

## c=740526 prodEquivPiFinTwo_apply  [theorem; Mathlib.Logic.Equiv.Fin.Basic]  L1 defeq_inst n=1928 spans=263/63
tries: [[0, 'elab_error'], [1, 'defeq_inst']]
```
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

## c=142284 CommMonoid.mk.noConfusion  [def; Mathlib.Algebra.Group.Defs]  L1 defeq_inst n=254 spans=55/13
tries: [[0, 'elab_error'], [1, 'defeq_inst']]
```
{x₀ : Type u} {x₁ : Sort u_1} {x₂ : Monoid x₀}
  {h₀ : ∀ (x₃ x₄ : x₀), x₃ * x₄ = x₄ * x₃} {x₅ : Monoid x₀} {h₁ : ∀ (x₆ x₇ : x₀), x₆ * x₇ = x₇ * x₆}
  (h₂ : CommMonoid.mk (toMonoid := x₂) h₀ = { toMonoid := x₅, mul_comm := h₁ })
  (x₈ : x₂ ≍ x₅ → x₁) : x₁
```

## c=464288 SeminormedAddCommGroup.recOn  [def; Mathlib.Analysis.Normed.Group.Defs]  L0 defeq_inst n=361 spans=60/13
tries: [[0, 'defeq_inst']]
```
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

## c=70275 CategoryTheory.Equivalence.counitIso_hom_inv_id_app_assoc  [theorem; Mathlib.CategoryTheory.Equivalence]  L1 defeq_inst n=612 spans=52/15
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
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

## c=5396 AddEquiv.toMultiplicative_symm_apply_symm_apply  [theorem; Mathlib.Algebra.Group.Equiv.TypeTags]  L0 defeq_inst n=288 spans=41/13
tries: [[0, 'defeq_inst']]
```
{x₀ : Type u_2} {x₁ : Type u_3}
  [AddZeroClass x₀] [AddZeroClass x₁] (x₂ : Multiplicative x₀ ≃* Multiplicative x₁) (x₃ : x₁) :
  (AddEquiv.symm ((Equiv.symm AddEquiv.toMultiplicative) x₂)) x₃ =
    ((Equiv.symm AddMonoidHom.toMultiplicative) (MulEquiv.toMonoidHom (MulEquiv.symm x₂))) x₃
```

## c=192738 Finset.addEnergy_comm  [theorem; Mathlib.Combinatorics.Additive.Energy]  L0 defeq_inst n=123 spans=22/6
tries: [[0, 'defeq_inst']]
```
{x₀ : Type u_1} [DecidableEq x₀] [AddCommMonoid x₀]
  (x₁ x₂ : Finset x₀) : Finset.addEnergy x₁ x₂ = Finset.addEnergy x₂ x₁
```

## c=1332 Action.mkIso_hom_hom  [theorem; Mathlib.CategoryTheory.Action.Basic]  L1 defeq_inst n=516 spans=83/27
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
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

## c=97981 CategoryTheory.Limits.kernelSubobjectMap_arrow_apply  [theorem; Mathlib.CategoryTheory.Subobject.Limits]  L1 defeq_inst n=1454 spans=136/28
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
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

## c=34679 AlgebraicGeometry.SheafedSpace.IsOpenImmersion.ofRestrict  [instance; Mathlib.Geometry.RingedSpace.OpenImmersion]  L1 defeq_inst n=562 spans=50/15
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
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

## c=733470 max_le_iff  [theorem; Mathlib.Order.MinMax]  L0 defeq_inst n=89 spans=23/7
tries: [[0, 'defeq_inst']]
```
{x₀ : Type u} [LinearOrder x₀] {x₁ x₂ x₃ : x₀} :
  Max.max x₁ x₂ ≤ x₃ ↔ x₁ ≤ x₃ ∧ x₂ ≤ x₃
```

## c=71993 CategoryTheory.Functor.Braided.copy  [def; Mathlib.CategoryTheory.Monoidal.Braided.Basic]  L6 defeq_inst n=9282 spans=576/97
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'defeq_inst']]
```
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
        (@CategoryTheory.Functor.obj.{v₁, v₂, u₁, u₂} x₀ inst_scmdb0 x₁ inst_scmdb3 x₂
          (@CategoryTheory.MonoidalCategoryStruct.tensorObj.{v₁, u₁} x₀ inst_scmdb0
            (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v₁, u₁} x₀ inst_scmdb0
              inst_scmdb1)
            x₆ x₇)))
  (x₈ :
    @Quiver.Hom.{v₂, u₂} x₁
      (@CategoryTheory.CategoryStruct.toQuiver.{v₂, u₂} x₁
        (@CategoryTheory.Category.toCategoryStruct.{v₂, u₂} x₁ inst_scmdb3))
      (@CategoryTheory.Functor.obj.{v₁, v₂, u₁, u₂} x₀ inst_scmdb0 x₁ inst_scmdb3 x₂
…[truncated]
```

## c=22571 AffineMap.prodMap_linear  [theorem; Mathlib.LinearAlgebra.AffineSpace.AffineMap]  L0 defeq_inst n=533 spans=92/23
tries: [[0, 'defeq_inst']]
```
{x₀ : Type u_1}
  {x₁ : Type u_2} {x₂ : Type u_3} {x₃ : Type u_4} {x₄ : Type u_5} {x₅ : Type u_6} {x₆ : Type u_7}
  {x₇ : Type u_8} {x₈ : Type u_9} [Ring x₀] [AddCommGroup x₁] [Module x₀ x₁] [AffineSpace x₁ x₂]
  [AddCommGroup x₃] [Module x₀ x₃] [AffineSpace x₃ x₄] [AddCommGroup x₅] [Module x₀ x₅]
  [AffineSpace x₅ x₆] [AddCommGroup x₇] [Module x₀ x₇] [AffineSpace x₇ x₈] (x₉ : x₂ →ᵃ[x₀] x₄)
  (x₁₀ : x₆ →ᵃ[x₀] x₈) :
  AffineMap.linear (AffineMap.prodMap x₉ x₁₀) =
    LinearMap.prodMap (AffineMap.linear x₉) (AffineMap.linear x₁₀)
```

## c=66035 CategoryTheory.Comma.mapLeft_obj_hom  [theorem; Mathlib.CategoryTheory.Comma.Basic]  L1 defeq_inst n=565 spans=56/15
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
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


# sig|elab_error

## c=637130 _private.Mathlib.CategoryTheory.Monoidal.Braided.Reflection.0.CategoryTheory.Monoidal.Reflective.adjRetraction  [def; Mathlib.CategoryTheory.Monoidal.Braided.Reflection]  L6 elab_error n=6822 spans=476/70
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: expected token
```
{x₀ : Type u_1}
  {x₁ : Type u_2} [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  [inst_scmdb1 : CategoryTheory.Category.{v_2, u_2} x₁]
  [inst_scmdb2 : @CategoryTheory.MonoidalCategory.{v_2, u_2} x₁ inst_scmdb1]
  [@CategoryTheory.SymmetricCategory.{v_2, u_2} x₁ inst_scmdb1 inst_scmdb2]
  [inst_scmdb3 : @CategoryTheory.MonoidalClosed.{v_2, u_2} x₁ inst_scmdb1 inst_scmdb2]
  {x₂ : @CategoryTheory.Functor.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1}
  [@CategoryTheory.Functor.Faithful.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂]
  [@CategoryTheory.Functor.Full.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂]
  {x₃ : @CategoryTheory.Functor.{v_2, v_1, u_2, u_1} x₁ inst_scmdb1 x₀ inst_scmdb0}
  (x₄ : @CategoryTheory.Adjunction.{v_2, v_1, u_2, u_1} x₁ inst_scmdb1 x₀ inst_scmdb0 x₃ x₂)
  (x₅ : x₀) (x₆ : x₁)
  [@CategoryTheory.IsIso.{v_1, u_1} x₀ inst_scmdb0
      (@CategoryTheory.Functor.obj.{v_2, v_1, u_2, u_1} x₁ inst_scmdb1 x₀ inst_scmdb0 x₃
        (@CategoryTheory.MonoidalCategoryStruct.tensorObj.{v_2, u_2} x₁ inst_scmdb1
          (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v_2, u_2} x₁ inst_scmdb1
            inst_scmdb2)
          (@CategoryTheory.Functor.obj.{v_2, v_2, u_2, u_2} x₁ inst_scmdb1 x₁ inst_scmdb1
            (@CategoryTheory.Functor.id.{v_2, u_2} x₁ inst_scmdb1)
            (x₆ ⟹
              @CategoryTheory.Functor.obj.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₅))
          (@CategoryTheory.Functor.obj.{v_2, v_2, u_2, u_2} x₁ inst_scmdb1 x₁ inst_scmdb1
            (@CategoryTheory.Functor.id.{v_2, u_2} x₁ inst_scmdb1) x₆)))
      (@CategoryTheory.Functor.obj.{v_2, v_1, u_2, u_1} x₁ inst_scmdb1 x₀ inst_scmdb0 x₃
        (@CategoryTheory.MonoidalCategoryStruct.tensorObj.{v_2, u_2} x₁ inst_scmdb1
          (@CategoryTheory.MonoidalCategory.toMonoidalCategoryStruct.{v_2, u_2} x₁ inst_scmdb1
            inst_scmdb2)
          (@CategoryTheory.Functor.obj.{v_2, v_2, u_2, u_2} x₁ inst_scmdb1 x₁ inst_scmdb1
            (@CategoryTheory.Functor.comp.{v_2, v_1, v_2, u_2, u_1, u_2} x₁ inst_scmdb1 x₀
              inst_scmdb0 x₁ inst_scmdb1 x₃ x₂)
            (x₆ ⟹
              @CategoryTheory.Functor.obj.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₅))
          (@CategoryTheory.Functor.obj.{v_2, v_2, u_2, u_2} x₁ inst_scmdb1 x₁ inst_scmdb1
            (@CategoryTheory.Functor.comp.{v_2, v_1, v_2, u_2, u_1, u_2} x₁ inst_scmdb1 x₀
              inst_scmdb0 x₁ inst_scmdb1 x₃ x₂)
  
…[truncated]
```

## c=124268 CategoryTheory.SpectralSequence.mk.noConfusion  [def; Mathlib.Algebra.Homology.SpectralSequence.Basic]  L6 elab_error n=11139 spans=791/195
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  fun x₈ => x₇ x₈ ⋯
has type
  (x₈ : ℤ) → HomologicalComplex x₀ (x₄ x₈)
but is expected to have type
  (r : ℤ) → autoParam (x₅ ≤ r) CategoryTheory.SpectralSequence._auto_1 → HomologicalComplex x₀ (x₄ r)
in the application
  CategoryTheory.SpectralSequence.mk f
```
{x₀ : Type u_1}
  {x₁ : CategoryTheory.Category.{u_3, u_1} x₀} {x₂ : @CategoryTheory.Abelian.{u_3, u_1} x₀ x₁}
  {x₃ : Type u_2} {x₄ : Int → ComplexShape.{u_2} x₃} {x₅ : Int} {x₆ : Sort u}
  {x₇ :
    (x₈ : Int) →
      autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₅ x₈) CategoryTheory.SpectralSequence._auto_1 →
        @HomologicalComplex.{u_3, u_1, u_2} x₃ x₀ x₁
          (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
            (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
          (x₄ x₈)}
  {x₉ :
    (x₁₀ x₁₁ : Int) →
      (x₁₂ : x₃) →
        (h₁ :
            autoParam.{0}
              (@Eq.{1} Int
                (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₁₀
                  (@OfNat.ofNat.{0} Int (nat_lit 1) (@instOfNat (nat_lit 1))))
                x₁₁)
              CategoryTheory.SpectralSequence._auto_3) →
          (h₂ :
              autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₅ x₁₀)
                CategoryTheory.SpectralSequence._auto_5) →
            @CategoryTheory.Iso.{u_3, u_1} x₀ x₁
              (@HomologicalComplex.homology.{u_3, u_1, u_2} x₀ x₁
                (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
                  (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
                x₃ (x₄ x₁₀) (x₇ x₁₀ (CategoryTheory.SpectralSequence._proof_8 x₅ x₁₀ x₁₁ h₁ h₂)) x₁₂
                (@CategoryTheory.CategoryWithHomology.hasHomology.{u_3, u_1} x₀ x₁
                  (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
                    (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
                  (@CategoryTheory.categoryWithHomology_of_abelian.{u_3, u_1} x₀ x₁ x₂)
                  (@HomologicalComplex.sc.{u_3, u_1, u_2} x₀ x₁
                    (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
                      (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
                    x₃ (x₄ x₁₀) (x₇ x₁₀ (CategoryTheory.SpectralSequence._proof_8 x₅ x₁₀ x₁₁ h₁ h₂))
                    x₁₂)))
              (@HomologicalComplex.X.{u_3, u_1, u_2} x₃ x₀ x₁
                (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
                  (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
                (x₄ x₁₁) (x₇ x₁₁ (CategoryTheory.SpectralSequence._proof_10 x₅ x₁₀ x₁₁ h₁ h₂)) x₁₂)}
  {x₁₃ :
    (x₁₄ : Int) →
 
…[truncated]
```

## c=124266 CategoryTheory.SpectralSequence.mk.inj  [theorem; Mathlib.Algebra.Homology.SpectralSequence.Basic]  L6 elab_error n=10511 spans=756/187
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  fun x₇ => x₆ x₇ ⋯
has type
  (x₇ : ℤ) → HomologicalComplex x₀ (x₄ x₇)
but is expected to have type
  (r : ℤ) → autoParam (x₅ ≤ r) CategoryTheory.SpectralSequence._auto_1 → HomologicalComplex x₀ (x₄ r)
in the application
  CategoryTheory.SpectralSequence.mk f
```
{x₀ : Type u_1}
  {x₁ : CategoryTheory.Category.{u_3, u_1} x₀} {x₂ : @CategoryTheory.Abelian.{u_3, u_1} x₀ x₁}
  {x₃ : Type u_2} {x₄ : Int → ComplexShape.{u_2} x₃} {x₅ : Int}
  {x₆ :
    (x₇ : Int) →
      autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₅ x₇) CategoryTheory.SpectralSequence._auto_1 →
        @HomologicalComplex.{u_3, u_1, u_2} x₃ x₀ x₁
          (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
            (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
          (x₄ x₇)}
  {x₈ :
    (x₉ x₁₀ : Int) →
      (x₁₁ : x₃) →
        (h₁ :
            autoParam.{0}
              (@Eq.{1} Int
                (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₉
                  (@OfNat.ofNat.{0} Int (nat_lit 1) (@instOfNat (nat_lit 1))))
                x₁₀)
              CategoryTheory.SpectralSequence._auto_3) →
          (h₂ :
              autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₅ x₉)
                CategoryTheory.SpectralSequence._auto_5) →
            @CategoryTheory.Iso.{u_3, u_1} x₀ x₁
              (@HomologicalComplex.homology.{u_3, u_1, u_2} x₀ x₁
                (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
                  (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
                x₃ (x₄ x₉) (x₆ x₉ (CategoryTheory.SpectralSequence._proof_8 x₅ x₉ x₁₀ h₁ h₂)) x₁₁
                (@CategoryTheory.CategoryWithHomology.hasHomology.{u_3, u_1} x₀ x₁
                  (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
                    (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
                  (@CategoryTheory.categoryWithHomology_of_abelian.{u_3, u_1} x₀ x₁ x₂)
                  (@HomologicalComplex.sc.{u_3, u_1, u_2} x₀ x₁
                    (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
                      (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
                    x₃ (x₄ x₉) (x₆ x₉ (CategoryTheory.SpectralSequence._proof_8 x₅ x₉ x₁₀ h₁ h₂))
                    x₁₁)))
              (@HomologicalComplex.X.{u_3, u_1, u_2} x₃ x₀ x₁
                (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
                  (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
                (x₄ x₁₀) (x₆ x₁₀ (CategoryTheory.SpectralSequence._proof_10 x₅ x₉ x₁₀ h₁ h₂)) x₁₁)}
  {x₁₂ :
    (x₁₃ : Int) →
      autoParam.{0} (@LE.
…[truncated]
```

## c=57633 CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.casesOn  [def; Mathlib.Algebra.Homology.SpectralObject.HasSpectralSequence]  L6 elab_error n=9562 spans=589/153
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  fun x₁₀ a => x₉ x₁₀ a ⋯
has type
  ℤ → x₁ → x₀
but is expected to have type
  (r : ℤ) → x₁ → autoParam (x₃ ≤ r) CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_1 → x₀
in the application
  CategoryTheory.Abelian.SpectralObject.SpectralSeq
```
{x₀ : Type u_2}
  {x₁ : Type u_3} [inst_scmdb0 : Preorder.{u_2} x₀] {x₂ : Int → ComplexShape.{u_3} x₁} {x₃ : Int}
  {x₄ :
    @CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.{u_2, u_3} x₀ x₁ inst_scmdb0 x₂
        x₃ →
      Sort u}
  (x₆ :
    @CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.{u_2, u_3} x₀ x₁ inst_scmdb0 x₂
      x₃)
  (x₇ :
    (x₈ : x₁ → Int) →
      (x₉ :
          (x₁₀ : Int) →
            x₁ →
              autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₃ x₁₀)
                  CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_1 →
                x₀) →
        (x₁₂ x₁₄ : x₁ → x₀) →
          (x₁₆ :
              (x₁₇ : Int) →
                x₁ →
                  autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₃ x₁₇)
                      CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_3 →
                    x₀) →
            (h₂ :
                ∀ (x₁₉ : Int) (x₂₀ : x₁)
                  (h₃ :
                    autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₃ x₁₉)
                      CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_5),
                  @LE.le.{u_2} x₀ (@Preorder.toLE.{u_2} x₀ inst_scmdb0)
                    (x₉ x₁₉ x₂₀
                      (CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._proof_8 x₃
                        x₁₉ h₃))
                    (x₁₂ x₂₀)) →
              (h₄ :
                  ∀ (x₂₁ : x₁),
                    @LE.le.{u_2} x₀ (@Preorder.toLE.{u_2} x₀ inst_scmdb0) (x₁₂ x₂₁) (x₁₄ x₂₁)) →
                (h₅ :
                    ∀ (x₂₂ : Int) (x₂₃ : x₁)
                      (h₆ :
                        autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₃ x₂₂)
                          CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_9),
                      @LE.le.{u_2} x₀ (@Preorder.toLE.{u_2} x₀ inst_scmdb0) (x₁₄ x₂₃)
                        (x₁₆ x₂₂ x₂₃
                          (CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._proof_13
                            x₃ x₂₂ h₆))) →
                  (h₇ :
                      ∀ (x₂₄ : Int) (x₂₅ x₂₆ : x₁),
                        @ComplexShape.Rel.{u_3} x₁ (x₂ x₂₄) x₂₅ x₂₆ →
                          autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₃ x₂₄)
                              CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_14 →
                            @Eq.{1} Int
             
…[truncated]
```

## c=57673 CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.mk.inj  [theorem; Mathlib.Algebra.Homology.SpectralObject.HasSpectralSequence]  L6 elab_error n=12533 spans=1165/322
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  fun x₇ a => x₆ x₇ a ⋯
has type
  ℤ → x₁ → x₀
but is expected to have type
  (r : ℤ) → x₁ → autoParam (x₄ ≤ r) CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_1 → x₀
in the application
  CategoryTheory.Abelian.SpectralObject.SpectralSeque
```
{x₀ : Type u_2}
  {x₁ : Type u_3} {x₂ : Preorder.{u_2} x₀} {x₃ : Int → ComplexShape.{u_3} x₁} {x₄ : Int}
  {x₅ : x₁ → Int}
  {x₆ :
    (x₇ : Int) →
      x₁ →
        autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₄ x₇)
            CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_1 →
          x₀}
  {x₉ x₁₁ : x₁ → x₀}
  {x₁₃ :
    (x₁₄ : Int) →
      x₁ →
        autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₄ x₁₄)
            CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_3 →
          x₀}
  {h₂ :
    ∀ (x₁₆ : Int) (x₁₇ : x₁)
      (h₃ :
        autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₄ x₁₆)
          CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_5),
      @LE.le.{u_2} x₀ (@Preorder.toLE.{u_2} x₀ x₂)
        (x₆ x₁₆ x₁₇
          (CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._proof_8 x₄ x₁₆ h₃))
        (x₉ x₁₇)}
  {h₄ : ∀ (x₁₈ : x₁), @LE.le.{u_2} x₀ (@Preorder.toLE.{u_2} x₀ x₂) (x₉ x₁₈) (x₁₁ x₁₈)}
  {h₅ :
    ∀ (x₁₉ : Int) (x₂₀ : x₁)
      (h₆ :
        autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₄ x₁₉)
          CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_9),
      @LE.le.{u_2} x₀ (@Preorder.toLE.{u_2} x₀ x₂) (x₁₁ x₂₀)
        (x₁₃ x₁₉ x₂₀
          (CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._proof_13 x₄ x₁₉ h₆))}
  {h₇ :
    ∀ (x₂₁ : Int) (x₂₂ x₂₃ : x₁),
      @ComplexShape.Rel.{u_3} x₁ (x₃ x₂₁) x₂₂ x₂₃ →
        autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₄ x₂₁)
            CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_14 →
          @Eq.{1} Int
            (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) (x₅ x₂₂)
              (@OfNat.ofNat.{0} Int (nat_lit 1) (@instOfNat (nat_lit 1))))
            (x₅ x₂₃)}
  {h₁₀ :
    ∀ (x₂₄ : Int) (x₂₅ x₂₆ : x₁),
      @ComplexShape.Rel.{u_3} x₁ (x₃ x₂₄) x₂₅ x₂₆ →
        ∀
          (h₁₂ :
            autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₄ x₂₄)
              CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._auto_16),
          @Eq.{u_2 + 1} x₀
            (x₆ x₂₄ x₂₅
              (CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore._proof_19 x₄ x₂₄ h₁₂))
            (x₁₁ x₂₆)}
  {h₁₃ :
    ∀ (x₂₇ : Int) (x₂₈ x₂₉ : x₁),
      @ComplexShape.Rel.{u_3} x₁ (x₃ x₂₇) x₂₈ x₂₉ →
        ∀
          (h₁₅ :
            autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₄ x₂₇)
              CategoryTheory.Abelian.SpectralObjec
…[truncated]
```

## c=255248 LawfulBitraversable.rec  [rec; Mathlib.Control.Bitraversable.Basic]  L6 elab_error n=5927 spans=593/107
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  x₀ x₃₅ x₃₆
has type
  Type u
of sort `Type (u + 1)` but is expected to have type
  x₂₈ ?m.1
of sort `Type u` in the application
  (fun {x₄₀} => x₃₂.app x₄₀) (x₀ x₃₅ x₃₆)
```
{x₀ : Type u → Type u → Type u}
  [inst_scmdb0 : Bitraversable.{u} x₀] {x₁ : @LawfulBitraversable.{u} x₀ inst_scmdb0 → Sort u_1}
  (x₂ :
    [h₁ : @LawfulBifunctor.{u, u, u} x₀ (@Bitraversable.toBifunctor.{u} x₀ inst_scmdb0)] →
      (h₂ :
          ∀ {x₃ x₄ : Type u} (x₅ : x₀ x₃ x₄),
            @Eq.{u + 1} (Id.{u} (x₀ x₃ x₄))
              (@Bitraversable.bitraverse.{u} x₀ inst_scmdb0 Id.{u}
                (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}) x₃ x₃ x₄ x₄
                (@Pure.pure.{u, u} Id.{u}
                  (@Applicative.toPure.{u, u} Id.{u}
                    (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}))
                  x₃)
                (@Pure.pure.{u, u} Id.{u}
                  (@Applicative.toPure.{u, u} Id.{u}
                    (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}))
                  x₄)
                x₅)
              (@Pure.pure.{u, u} Id.{u}
                (@Applicative.toPure.{u, u} Id.{u}
                  (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}))
                (x₀ x₃ x₄) x₅)) →
        (h₃ :
            ∀ {x₆ x₇ : Type u → Type u} [x₈ : Applicative.{u, u} x₆] [x₉ : Applicative.{u, u} x₇]
              [@LawfulApplicative.{u, u} x₆ x₈] [@LawfulApplicative.{u, u} x₇ x₉]
              {x₁₀ x₁₁ x₁₂ x₁₃ x₁₄ x₁₅ : Type u} (x₁₆ : x₁₂ → x₆ x₁₄) (x₁₇ : x₁₃ → x₆ x₁₅)
              (x₁₈ : x₁₀ → x₇ x₁₂) (x₁₉ : x₁₁ → x₇ x₁₃) (x₂₀ : x₀ x₁₀ x₁₁),
              @Eq.{u + 1} (Functor.Comp.{u, u, u} x₇ x₆ (x₀ x₁₄ x₁₅))
                (@Bitraversable.bitraverse.{u} x₀ inst_scmdb0 (Functor.Comp.{u, u, u} x₇ x₆)
                  (@Functor.Comp.instApplicativeComp.{u, u, u} x₇ x₆ x₉ x₈) x₁₀ x₁₄ x₁₁ x₁₅
                  (@Function.comp.{u + 1, u + 1, u + 1} x₁₀ (x₇ (x₆ x₁₄))
                    (Functor.Comp.{u, u, u} x₇ x₆ x₁₄) (@Functor.Comp.mk.{u, u, u} x₇ x₆ x₁₄)
                    (@Function.comp.{u + 1, u + 1, u + 1} x₁₀ (x₇ x₁₂) (x₇ (x₆ x₁₄))
                      (@Functor.map.{u, u} x₇ (@Applicative.toFunctor.{u, u} x₇ x₉) x₁₂ (x₆ x₁₄)
                        x₁₆)
                      x₁₈))
                  (@Function.comp.{u + 1, u + 1, u + 1} x₁₁ (x₇ (x₆ x₁₅))
                    (Functor.Comp.{u, u, u} x₇ x₆ x₁₅) (@Functor.Comp.mk.{u, u, u} x₇ x₆ x₁₅)
                    (@Function.comp.{u + 1, u + 1, u + 1} x₁₁ (x₇ x₁₃) (x₇ (x₆ x₁₅))
                      (@Functor.map.{u, u} x₇ (@Applicative.toFunctor.{u, u} x₇ x₉) x₁₃ (x₆ x₁₅)
                        x₁₇)
                 
…[truncated]
```

## c=459765 SSet.Truncated.IsStrictSegal.casesOn  [def; Mathlib.AlgebraicTopology.SimplicialSet.StrictSegal]  L6 elab_error n=2630 spans=223/109
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  fun x₄ => h₂ x₄ ?m.1
has type
  ∀ (x₄ : ℕ), Function.Bijective (x₁.spine x₄ ⋯)
but is expected to have type
  ∀ (m : ℕ) (h : autoParam (m ≤ x₀ + 1) SSet.Truncated.IsStrictSegal._auto_1), Function.Bijective (x₁.spine m h)
in the application
  { spine_bijectiv
```
{x₀ : Nat}
  {x₁ :
    SSet.Truncated.{u}
      (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
        (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))}
  {x₂ : @SSet.Truncated.IsStrictSegal.{u} x₀ x₁ → Sort u_1}
  (h₁ : @SSet.Truncated.IsStrictSegal.{u} x₀ x₁)
  (x₃ :
    (h₂ :
        ∀ (x₄ : Nat)
          (h₃ :
            autoParam.{0}
              (@LE.le.{0} Nat instLENat x₄
                (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                  (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
              SSet.Truncated.IsStrictSegal._auto_1),
          @Function.Bijective.{u + 1, u + 1}
            (@CategoryTheory.Functor.obj.{0, u, 0, u + 1}
              (Opposite.{1}
                (SimplexCategory.Truncated
                  (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                    (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))))
              (@CategoryTheory.Category.opposite.{0, 0}
                (SimplexCategory.Truncated
                  (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                    (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
                (@CategoryTheory.ObjectProperty.FullSubcategory.category.{0, 0} SimplexCategory
                  SimplexCategory.smallCategory fun (x_scmdb0 : SimplexCategory) ↦
                  @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb0)
                    (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                      (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))))
              (Type u) CategoryTheory.types.{u} x₁
              (@Opposite.op.{1}
                (SimplexCategory.Truncated
                  (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                    (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
                (@CategoryTheory.ObjectProperty.FullSubcategory.mk.{0, 0} SimplexCategory
                  SimplexCategory.smallCategory
                  (fun (x_scmdb0 : SimplexCategory) ↦
                    @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb0)
                      (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                        (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
                  (SimplexCategory.mk x₄) h₃)))
            (@SSet.Truncated
…[truncated]
```

## c=178285 Equiv.mk  [ctor; Mathlib.Logic.Equiv.Defs]  L6 elab_error n=299 spans=30/3
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: unexpected identifier; expected ')'
```
{x₀ : Sort u_1} {x₁ : Sort u_2} (x₂ : x₀ → x₁) (x₃ : x₁ → x₀)
  (h₀ : @Function.LeftInverse.{u_1, u_2} x₀ x₁ x₃ x₂ := by intro;
    first
    | rfl
    | ext <;> rfl)
  (h₁ : @Function.RightInverse.{u_1, u_2} x₀ x₁ x₃ x₂ := by intro;
    first
    | rfl
    | ext <;> rfl) :
  Equiv.{u_1, u_2} x₀ x₁
```

## c=124267 CategoryTheory.SpectralSequence.mk.injEq  [theorem; Mathlib.Algebra.Homology.SpectralSequence.Basic]  L6 elab_error n=11838 spans=758/188
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  fun x₅ => x₄ x₅ ⋯
has type
  (x₅ : ℤ) → HomologicalComplex x₀ (x₂ x₅)
but is expected to have type
  (r : ℤ) → autoParam (x₃ ≤ r) CategoryTheory.SpectralSequence._auto_1 → HomologicalComplex x₀ (x₂ r)
in the application
  CategoryTheory.SpectralSequence.mk f
```
{x₀ : Type u_1}
  [inst_scmdb0 : CategoryTheory.Category.{u_3, u_1} x₀]
  [inst_scmdb1 : @CategoryTheory.Abelian.{u_3, u_1} x₀ inst_scmdb0] {x₁ : Type u_2}
  {x₂ : Int → ComplexShape.{u_2} x₁} {x₃ : Int}
  (x₄ :
    (x₅ : Int) →
      autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₃ x₅) CategoryTheory.SpectralSequence._auto_1 →
        @HomologicalComplex.{u_3, u_1, u_2} x₁ x₀ inst_scmdb0
          (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ inst_scmdb0
            (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ inst_scmdb0 inst_scmdb1))
          (x₂ x₅))
  (x₆ :
    (x₇ x₈ : Int) →
      (x₉ : x₁) →
        (h₁ :
            autoParam.{0}
              (@Eq.{1} Int
                (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₇
                  (@OfNat.ofNat.{0} Int (nat_lit 1) (@instOfNat (nat_lit 1))))
                x₈)
              CategoryTheory.SpectralSequence._auto_3) →
          (h₂ :
              autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₃ x₇)
                CategoryTheory.SpectralSequence._auto_5) →
            @CategoryTheory.Iso.{u_3, u_1} x₀ inst_scmdb0
              (@HomologicalComplex.homology.{u_3, u_1, u_2} x₀ inst_scmdb0
                (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ inst_scmdb0
                  (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ inst_scmdb0 inst_scmdb1))
                x₁ (x₂ x₇) (x₄ x₇ (CategoryTheory.SpectralSequence._proof_8 x₃ x₇ x₈ h₁ h₂)) x₉
                (@CategoryTheory.CategoryWithHomology.hasHomology.{u_3, u_1} x₀ inst_scmdb0
                  (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ inst_scmdb0
                    (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ inst_scmdb0 inst_scmdb1))
                  (@CategoryTheory.categoryWithHomology_of_abelian.{u_3, u_1} x₀ inst_scmdb0
                    inst_scmdb1)
                  (@HomologicalComplex.sc.{u_3, u_1, u_2} x₀ inst_scmdb0
                    (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀
                      inst_scmdb0
                      (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ inst_scmdb0 inst_scmdb1))
                    x₁ (x₂ x₇) (x₄ x₇ (CategoryTheory.SpectralSequence._proof_8 x₃ x₇ x₈ h₁ h₂))
                    x₉)))
              (@HomologicalComplex.X.{u_3, u_1, u_2} x₁ x₀ inst_scmdb0
                (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3
…[truncated]
```

## c=444255 RatFunc.IntermediateField.adjoinXEquiv  [def; Mathlib.FieldTheory.RatFunc.IntermediateField]  L6 elab_error n=18253 spans=1484/424
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: expected token
```
{x₀ : Type u_1} [inst_scmdb0 : Field.{u_1} x₀]
  (x₁ :
    @IntermediateField.{u_1, u_1} x₀ (@RatFunc.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb0))
      inst_scmdb0
      (@RatFunc.instField.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb0)
        (@instIsDomain.{u_1} x₀ (@Field.toSemifield.{u_1} x₀ inst_scmdb0)))
      (@RatFunc.instAlgebraOfPolynomial.{u_1, u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb0)
        (@instIsDomain.{u_1} x₀ (@Field.toSemifield.{u_1} x₀ inst_scmdb0)) x₀
        (@Semifield.toCommSemiring.{u_1} x₀ (@Field.toSemifield.{u_1} x₀ inst_scmdb0))
        (@Polynomial.algebraOfAlgebra.{u_1, u_1} x₀ x₀
          (@Semifield.toCommSemiring.{u_1} x₀ (@Field.toSemifield.{u_1} x₀ inst_scmdb0))
          (@CommSemiring.toSemiring.{u_1} x₀
            (@CommRing.toCommSemiring.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb0)))
          (@Algebra.id.{u_1} x₀
            (@Semifield.toCommSemiring.{u_1} x₀ (@Field.toSemifield.{u_1} x₀ inst_scmdb0)))))) :
  @AlgEquiv.{u_1, u_1, u_1} (↥x₁)
    (↥(↥x₁)⟮@RatFunc.X.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb0)
          (@instIsDomain.{u_1} x₀ (@Field.toSemifield.{u_1} x₀ inst_scmdb0))⟯)
    (@RatFunc.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb0))
    (@SubsemiringClass.toCommSemiring.{u_1, u_1}
      (@IntermediateField.{u_1, u_1} x₀ (@RatFunc.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb0))
        inst_scmdb0
        (@RatFunc.instField.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb0)
          (@instIsDomain.{u_1} x₀ (@Field.toSemifield.{u_1} x₀ inst_scmdb0)))
        (@RatFunc.instAlgebraOfPolynomial.{u_1, u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb0)
          (@instIsDomain.{u_1} x₀ (@Field.toSemifield.{u_1} x₀ inst_scmdb0)) x₀
          (@Semifield.toCommSemiring.{u_1} x₀ (@Field.toSemifield.{u_1} x₀ inst_scmdb0))
          (@Polynomial.algebraOfAlgebra.{u_1, u_1} x₀ x₀
            (@Semifield.toCommSemiring.{u_1} x₀ (@Field.toSemifield.{u_1} x₀ inst_scmdb0))
            (@CommSemiring.toSemiring.{u_1} x₀
              (@CommRing.toCommSemiring.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb0)))
            (@Algebra.id.{u_1} x₀
              (@Semifield.toCommSemiring.{u_1} x₀ (@Field.toSemifield.{u_1} x₀ inst_scmdb0))))))
      x₁ (@RatFunc.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb0))
      (@Semifield.toCommSemiring.{u_1} (@RatFunc.{u_1} x₀ (@Field.toCommRing.{u_1} x₀ inst_scmdb0))
        (@Field.toSemifield.{u_1} (@RatFunc.{u_1} x₀ (@Field.toCommRing.{u_1} 
…[truncated]
```

## c=459849 SSet.Truncated.StrictSegal.casesOn  [def; Mathlib.AlgebraicTopology.SimplicialSet.StrictSegal]  L6 elab_error n=15674 spans=1159/603
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  fun x₇ => x₆ x₇ ⋯
has type
  (x₇ : ℕ) → x₁.Path x₇ → x₁.obj (Opposite.op { obj := ⦋x₇⦌, property := ⋯ })
but is expected to have type
  (m : ℕ) →
    (h : autoParam (m ≤ x₀ + 1) SSet.Truncated.StrictSegal._auto_1) →
      x₁.Path m → x₁.obj (Opposite.op { ob
```
{x₀ : Nat}
  {x₁ :
    SSet.Truncated.{u}
      (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
        (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))}
  {x₂ : @SSet.Truncated.StrictSegal.{u} x₀ x₁ → Sort u_1}
  (x₄ : @SSet.Truncated.StrictSegal.{u} x₀ x₁)
  (x₅ :
    (x₆ :
        (x₇ : Nat) →
          (h₀ :
              autoParam.{0}
                (@LE.le.{0} Nat instLENat x₇
                  (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                    (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
                SSet.Truncated.StrictSegal._auto_1) →
            @SSet.Truncated.Path.{u} x₀ x₁ x₇ →
              @CategoryTheory.Functor.obj.{0, u, 0, u + 1}
                (Opposite.{1}
                  (SimplexCategory.Truncated
                    (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                      (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))))
                (@CategoryTheory.Category.opposite.{0, 0}
                  (SimplexCategory.Truncated
                    (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                      (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
                  (@CategoryTheory.ObjectProperty.FullSubcategory.category.{0, 0} SimplexCategory
                    SimplexCategory.smallCategory fun (x_scmdb0 : SimplexCategory) ↦
                    @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb0)
                      (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                        (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))))
                (Type u) CategoryTheory.types.{u} x₁
                (@Opposite.op.{1}
                  (SimplexCategory.Truncated
                    (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                      (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
                  (@CategoryTheory.ObjectProperty.FullSubcategory.mk.{0, 0} SimplexCategory
                    SimplexCategory.smallCategory
                    (fun (x_scmdb0 : SimplexCategory) ↦
                      @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb0)
                        (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                          (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
                   
…[truncated]
```

## c=58614 CategoryTheory.Abelian.SpectralObject.spectralSequenceHomologyData_left_K  [theorem; Mathlib.Algebra.Homology.SpectralObject.SpectralSequence]  L6 elab_error n=6089 spans=559/105
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  (x₃.spectralSequenceHomologyData x₆ x₇ x₈ h₀ h₁ x₉ x₁₀ x₁₁ h₂ h₃ x₁₂ x₁₃ x₁₄ x₁₅ x₁₆ x₁₇ h₄ h₅ h₆ h₇ h₈ h₉ x₁₈ x₁₉ x₂₀
      h₁₀ h₁₁ h₁₂).left
has type
  (((x₃.spectralSequence x₆).page x₇ h₁).sc' x₉ x₁₀ x₁₁).LeftHomologyData
but is expected to have type
  (
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  [inst_scmdb1 : @CategoryTheory.Abelian.{v_1, u_1} x₀ inst_scmdb0]
  [inst_scmdb2 : Preorder.{u_2} x₁]
  (x₃ :
    @CategoryTheory.Abelian.SpectralObject.{u_1, u_2, v_1, u_2} x₀ x₁ inst_scmdb0
      (@Preorder.smallCategory.{u_2} x₁ inst_scmdb2) inst_scmdb1)
  {x₄ : Int → ComplexShape.{u_3} x₂} {x₅ : Int}
  (x₆ :
    @CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.{u_2, u_3} x₁ x₂ inst_scmdb2 x₄
      x₅)
  [inst_scmdb3 :
    @CategoryTheory.Abelian.SpectralObject.HasSpectralSequence.{v_1, u_1, u_2, u_3} x₀ x₁ x₂
      inst_scmdb0 inst_scmdb1 inst_scmdb2 x₄ x₅ x₃ x₆]
  (x₇ x₈ : Int)
  (h₀ :
    @Eq.{1} Int
      (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₇
        (@OfNat.ofNat.{0} Int (nat_lit 1) (@instOfNat (nat_lit 1))))
      x₈)
  (h₁ : @LE.le.{0} Int Int.instLEInt x₅ x₇) (x₉ x₁₀ x₁₁ : x₂)
  (h₂ : @Eq.{u_3 + 1} x₂ (@ComplexShape.prev.{u_3} x₂ (x₄ x₇) x₁₀) x₉)
  (h₃ : @Eq.{u_3 + 1} x₂ (@ComplexShape.next.{u_3} x₂ (x₄ x₇) x₁₀) x₁₁)
  (x₁₂ x₁₃ x₁₄ x₁₅ x₁₆ x₁₇ : x₁)
  (h₄ :
    @Eq.{u_2 + 1} x₁ x₁₂
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₀.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₈ x₁₀ (@_proof_27 x₅ x₇ x₈ h₀ h₁)))
  (h₅ :
    @Eq.{u_2 + 1} x₁ x₁₃
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₀.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₇ x₁₀ (@_proof_28 x₅ x₇ x₈ h₀ h₁)))
  (h₆ :
    @Eq.{u_2 + 1} x₁ x₁₄
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₁.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₁₀))
  (h₇ :
    @Eq.{u_2 + 1} x₁ x₁₅
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₂.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₁₀))
  (h₈ :
    @Eq.{u_2 + 1} x₁ x₁₆
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₃.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₇ x₁₀ (@_proof_28 x₅ x₇ x₈ h₀ h₁)))
  (h₉ :
    @Eq.{u_2 + 1} x₁ x₁₇
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₃.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₈ x₁₀ (@_proof_27 x₅ x₇ x₈ h₀ h₁)))
  (x₁₈ x₁₉ x₂₀ : Int)
  (h₁₀ :
    @Eq.{1} Int x₁₉
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.deg.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₁₀))
  (h₁₁ :
    @Eq.{1} Int
      (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₁₈
        (@OfNat.
…[truncated]
```

## c=124234 CategoryTheory.SpectralSequence.Hom.mk.inj  [theorem; Mathlib.Algebra.Homology.SpectralSequence.Basic]  L6 elab_error n=41256 spans=2942/528
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  fun x₉ => x₈ x₉ ⋯
has type
  (x₉ : ℤ) → x₆.page x₉ ⋯ ⟶ x₇.page x₉ ⋯
but is expected to have type
  (r : ℤ) → (hr : autoParam (x₅ ≤ r) CategoryTheory.SpectralSequence.Hom._auto_1) → x₆.page r ⋯ ⟶ x₇.page r ⋯
in the application
  @CategoryTheory.SpectralSequen
```
{x₀ : Type u_1}
  {x₁ : CategoryTheory.Category.{u_3, u_1} x₀} {x₂ : @CategoryTheory.Abelian.{u_3, u_1} x₀ x₁}
  {x₃ : Type u_2} {x₄ : Int → ComplexShape.{u_2} x₃} {x₅ : Int}
  {x₆ x₇ : @CategoryTheory.SpectralSequence.{u_1, u_2, u_3} x₀ x₁ x₂ x₃ x₄ x₅}
  {x₈ :
    (x₉ : Int) →
      (h₀ :
          autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₅ x₉)
            CategoryTheory.SpectralSequence.Hom._auto_1) →
        @Quiver.Hom.{max u_2 u_3, max (max u_1 u_2) u_3}
          (@HomologicalComplex.{u_3, u_1, u_2} x₃ x₀ x₁
            (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
              (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
            (x₄ x₉))
          (@CategoryTheory.CategoryStruct.toQuiver.{max u_2 u_3, max (max u_1 u_2) u_3}
            (@HomologicalComplex.{u_3, u_1, u_2} x₃ x₀ x₁
              (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
                (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
              (x₄ x₉))
            (@CategoryTheory.Category.toCategoryStruct.{max u_2 u_3, max (max u_1 u_2) u_3}
              (@HomologicalComplex.{u_3, u_1, u_2} x₃ x₀ x₁
                (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
                  (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
                (x₄ x₉))
              (@HomologicalComplex.instCategory.{u_3, u_1, u_2} x₃ x₀ x₁
                (@CategoryTheory.Preadditive.preadditiveHasZeroMorphisms.{u_3, u_1} x₀ x₁
                  (@CategoryTheory.Abelian.toPreadditive.{u_3, u_1} x₀ x₁ x₂))
                (x₄ x₉))))
          (@CategoryTheory.SpectralSequence.page.{u_1, u_2, u_3} x₀ x₁ x₂ x₃ x₄ x₅ x₆ x₉
            (@CategoryTheory.SpectralSequence.Hom._proof_4 x₅ x₉ h₀))
          (@CategoryTheory.SpectralSequence.page.{u_1, u_2, u_3} x₀ x₁ x₂ x₃ x₄ x₅ x₇ x₉
            (@CategoryTheory.SpectralSequence.Hom._proof_4 x₅ x₉ h₀))}
  {h₁ :
    autoParam.{0}
      (∀ (x₁₀ x₁₁ : Int) (x₁₂ : x₃)
        (h₂ :
          autoParam.{0}
            (@Eq.{1} Int
              (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₁₀
                (@OfNat.ofNat.{0} Int (nat_lit 1) (@instOfNat (nat_lit 1))))
              x₁₁)
            CategoryTheory.SpectralSequence.Hom._auto_5)
        (h₃ :
          autoParam.{0} (@LE.le.{0} Int Int.instLEInt x₅ x₁₀)
            CategoryTheory.SpectralSequence.Hom._auto_7),
        @Eq.{u_3 + 1}
        
…[truncated]
```

## c=58621 CategoryTheory.Abelian.SpectralObject.spectralSequenceHomologyData_right_H  [theorem; Mathlib.Algebra.Homology.SpectralObject.SpectralSequence]  L6 elab_error n=5911 spans=555/103
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  (x₃.spectralSequenceHomologyData x₆ x₇ x₈ h₀ h₁ x₉ x₁₀ x₁₁ h₂ h₃ x₁₂ x₁₃ x₁₄ x₁₅ x₁₆ x₁₇ h₄ h₅ h₆ h₇ h₈ h₉ x₁₈ x₁₉ x₂₀
      h₁₀ h₁₁ h₁₂).right
has type
  (((x₃.spectralSequence x₆).page x₇ h₁).sc' x₉ x₁₀ x₁₁).RightHomologyData
but is expected to have type
 
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  [inst_scmdb1 : @CategoryTheory.Abelian.{v_1, u_1} x₀ inst_scmdb0]
  [inst_scmdb2 : Preorder.{u_2} x₁]
  (x₃ :
    @CategoryTheory.Abelian.SpectralObject.{u_1, u_2, v_1, u_2} x₀ x₁ inst_scmdb0
      (@Preorder.smallCategory.{u_2} x₁ inst_scmdb2) inst_scmdb1)
  {x₄ : Int → ComplexShape.{u_3} x₂} {x₅ : Int}
  (x₆ :
    @CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.{u_2, u_3} x₁ x₂ inst_scmdb2 x₄
      x₅)
  [inst_scmdb3 :
    @CategoryTheory.Abelian.SpectralObject.HasSpectralSequence.{v_1, u_1, u_2, u_3} x₀ x₁ x₂
      inst_scmdb0 inst_scmdb1 inst_scmdb2 x₄ x₅ x₃ x₆]
  (x₇ x₈ : Int)
  (h₀ :
    @Eq.{1} Int
      (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₇
        (@OfNat.ofNat.{0} Int (nat_lit 1) (@instOfNat (nat_lit 1))))
      x₈)
  (h₁ : @LE.le.{0} Int Int.instLEInt x₅ x₇) (x₉ x₁₀ x₁₁ : x₂)
  (h₂ : @Eq.{u_3 + 1} x₂ (@ComplexShape.prev.{u_3} x₂ (x₄ x₇) x₁₀) x₉)
  (h₃ : @Eq.{u_3 + 1} x₂ (@ComplexShape.next.{u_3} x₂ (x₄ x₇) x₁₀) x₁₁)
  (x₁₂ x₁₃ x₁₄ x₁₅ x₁₆ x₁₇ : x₁)
  (h₄ :
    @Eq.{u_2 + 1} x₁ x₁₂
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₀.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₈ x₁₀ (@_proof_27 x₅ x₇ x₈ h₀ h₁)))
  (h₅ :
    @Eq.{u_2 + 1} x₁ x₁₃
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₀.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₇ x₁₀ (@_proof_28 x₅ x₇ x₈ h₀ h₁)))
  (h₆ :
    @Eq.{u_2 + 1} x₁ x₁₄
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₁.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₁₀))
  (h₇ :
    @Eq.{u_2 + 1} x₁ x₁₅
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₂.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₁₀))
  (h₈ :
    @Eq.{u_2 + 1} x₁ x₁₆
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₃.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₇ x₁₀ (@_proof_28 x₅ x₇ x₈ h₀ h₁)))
  (h₉ :
    @Eq.{u_2 + 1} x₁ x₁₇
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₃.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₈ x₁₀ (@_proof_27 x₅ x₇ x₈ h₀ h₁)))
  (x₁₈ x₁₉ x₂₀ : Int)
  (h₁₀ :
    @Eq.{1} Int x₁₉
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.deg.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₁₀))
  (h₁₁ :
    @Eq.{1} Int
      (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₁₈
        (@OfNat.
…[truncated]
```

## c=58622 CategoryTheory.Abelian.SpectralObject.spectralSequenceHomologyData_right_Q  [theorem; Mathlib.Algebra.Homology.SpectralObject.SpectralSequence]  L6 elab_error n=6091 spans=559/105
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  (x₃.spectralSequenceHomologyData x₆ x₇ x₈ h₀ h₁ x₉ x₁₀ x₁₁ h₂ h₃ x₁₂ x₁₃ x₁₄ x₁₅ x₁₆ x₁₇ h₄ h₅ h₆ h₇ h₈ h₉ x₁₈ x₁₉ x₂₀
      h₁₀ h₁₁ h₁₂).right
has type
  (((x₃.spectralSequence x₆).page x₇ h₁).sc' x₉ x₁₀ x₁₁).RightHomologyData
but is expected to have type
 
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  [inst_scmdb1 : @CategoryTheory.Abelian.{v_1, u_1} x₀ inst_scmdb0]
  [inst_scmdb2 : Preorder.{u_2} x₁]
  (x₃ :
    @CategoryTheory.Abelian.SpectralObject.{u_1, u_2, v_1, u_2} x₀ x₁ inst_scmdb0
      (@Preorder.smallCategory.{u_2} x₁ inst_scmdb2) inst_scmdb1)
  {x₄ : Int → ComplexShape.{u_3} x₂} {x₅ : Int}
  (x₆ :
    @CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.{u_2, u_3} x₁ x₂ inst_scmdb2 x₄
      x₅)
  [inst_scmdb3 :
    @CategoryTheory.Abelian.SpectralObject.HasSpectralSequence.{v_1, u_1, u_2, u_3} x₀ x₁ x₂
      inst_scmdb0 inst_scmdb1 inst_scmdb2 x₄ x₅ x₃ x₆]
  (x₇ x₈ : Int)
  (h₀ :
    @Eq.{1} Int
      (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₇
        (@OfNat.ofNat.{0} Int (nat_lit 1) (@instOfNat (nat_lit 1))))
      x₈)
  (h₁ : @LE.le.{0} Int Int.instLEInt x₅ x₇) (x₉ x₁₀ x₁₁ : x₂)
  (h₂ : @Eq.{u_3 + 1} x₂ (@ComplexShape.prev.{u_3} x₂ (x₄ x₇) x₁₀) x₉)
  (h₃ : @Eq.{u_3 + 1} x₂ (@ComplexShape.next.{u_3} x₂ (x₄ x₇) x₁₀) x₁₁)
  (x₁₂ x₁₃ x₁₄ x₁₅ x₁₆ x₁₇ : x₁)
  (h₄ :
    @Eq.{u_2 + 1} x₁ x₁₂
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₀.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₈ x₁₀ (@_proof_27 x₅ x₇ x₈ h₀ h₁)))
  (h₅ :
    @Eq.{u_2 + 1} x₁ x₁₃
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₀.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₇ x₁₀ (@_proof_28 x₅ x₇ x₈ h₀ h₁)))
  (h₆ :
    @Eq.{u_2 + 1} x₁ x₁₄
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₁.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₁₀))
  (h₇ :
    @Eq.{u_2 + 1} x₁ x₁₅
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₂.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₁₀))
  (h₈ :
    @Eq.{u_2 + 1} x₁ x₁₆
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₃.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₇ x₁₀ (@_proof_28 x₅ x₇ x₈ h₀ h₁)))
  (h₉ :
    @Eq.{u_2 + 1} x₁ x₁₇
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₃.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₈ x₁₀ (@_proof_27 x₅ x₇ x₈ h₀ h₁)))
  (x₁₈ x₁₉ x₂₀ : Int)
  (h₁₀ :
    @Eq.{1} Int x₁₉
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.deg.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₁₀))
  (h₁₁ :
    @Eq.{1} Int
      (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₁₈
        (@OfNat.
…[truncated]
```

## c=255241 LawfulBitraversable.casesOn  [def; Mathlib.Control.Bitraversable.Basic]  L6 elab_error n=5929 spans=593/107
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  x₀ x₃₅ x₃₆
has type
  Type u
of sort `Type (u + 1)` but is expected to have type
  x₂₈ ?m.1
of sort `Type u` in the application
  (fun {x₄₀} => x₃₂.app x₄₀) (x₀ x₃₅ x₃₆)
```
{x₀ : Type u → Type u → Type u}
  [inst_scmdb0 : Bitraversable.{u} x₀] {x₁ : @LawfulBitraversable.{u} x₀ inst_scmdb0 → Sort u_1}
  (h₁ : @LawfulBitraversable.{u} x₀ inst_scmdb0)
  (x₂ :
    [h₂ : @LawfulBifunctor.{u, u, u} x₀ (@Bitraversable.toBifunctor.{u} x₀ inst_scmdb0)] →
      (h₃ :
          ∀ {x₃ x₄ : Type u} (x₅ : x₀ x₃ x₄),
            @Eq.{u + 1} (Id.{u} (x₀ x₃ x₄))
              (@Bitraversable.bitraverse.{u} x₀ inst_scmdb0 Id.{u}
                (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}) x₃ x₃ x₄ x₄
                (@Pure.pure.{u, u} Id.{u}
                  (@Applicative.toPure.{u, u} Id.{u}
                    (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}))
                  x₃)
                (@Pure.pure.{u, u} Id.{u}
                  (@Applicative.toPure.{u, u} Id.{u}
                    (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}))
                  x₄)
                x₅)
              (@Pure.pure.{u, u} Id.{u}
                (@Applicative.toPure.{u, u} Id.{u}
                  (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}))
                (x₀ x₃ x₄) x₅)) →
        (h₄ :
            ∀ {x₆ x₇ : Type u → Type u} [x₈ : Applicative.{u, u} x₆] [x₉ : Applicative.{u, u} x₇]
              [@LawfulApplicative.{u, u} x₆ x₈] [@LawfulApplicative.{u, u} x₇ x₉]
              {x₁₀ x₁₁ x₁₂ x₁₃ x₁₄ x₁₅ : Type u} (x₁₆ : x₁₂ → x₆ x₁₄) (x₁₇ : x₁₃ → x₆ x₁₅)
              (x₁₈ : x₁₀ → x₇ x₁₂) (x₁₉ : x₁₁ → x₇ x₁₃) (x₂₀ : x₀ x₁₀ x₁₁),
              @Eq.{u + 1} (Functor.Comp.{u, u, u} x₇ x₆ (x₀ x₁₄ x₁₅))
                (@Bitraversable.bitraverse.{u} x₀ inst_scmdb0 (Functor.Comp.{u, u, u} x₇ x₆)
                  (@Functor.Comp.instApplicativeComp.{u, u, u} x₇ x₆ x₉ x₈) x₁₀ x₁₄ x₁₁ x₁₅
                  (@Function.comp.{u + 1, u + 1, u + 1} x₁₀ (x₇ (x₆ x₁₄))
                    (Functor.Comp.{u, u, u} x₇ x₆ x₁₄) (@Functor.Comp.mk.{u, u, u} x₇ x₆ x₁₄)
                    (@Function.comp.{u + 1, u + 1, u + 1} x₁₀ (x₇ x₁₂) (x₇ (x₆ x₁₄))
                      (@Functor.map.{u, u} x₇ (@Applicative.toFunctor.{u, u} x₇ x₉) x₁₂ (x₆ x₁₄)
                        x₁₆)
                      x₁₈))
                  (@Function.comp.{u + 1, u + 1, u + 1} x₁₁ (x₇ (x₆ x₁₅))
                    (Functor.Comp.{u, u, u} x₇ x₆ x₁₅) (@Functor.Comp.mk.{u, u, u} x₇ x₆ x₁₅)
                    (@Function.comp.{u + 1, u + 1, u + 1} x₁₁ (x₇ x₁₃) (x₇ (x₆ x₁₅))
                      (@Functor.map.{u, u} x₇ (@Applicative.toFunctor.{u, u} x₇ x₉) x₁₃ (x₆ x₁
…[truncated]
```

## c=63550 CategoryTheory.Bundled.of  [def; Mathlib.CategoryTheory.ConcreteCategory.Bundled]  L6 elab_error n=86 spans=13/1
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: invalid binder annotation, type is not a class instance
  x₀ x₁

Note: Use the command `set_option checkBinderAnnotations false` to disable the check
```
{x₀ : Type u → Type v} (x₁ : Type u) [x₂ : x₀ x₁] :
  CategoryTheory.Bundled.{u, v} x₀
```

## c=334854 Mathlib.Meta.NormNum.Result.mul  [def; Mathlib.Tactic.NormNum.Basic]  L6 elab_error n=2101 spans=182/74
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: unexpected token '('; expected ')'
```
{x₀ : Lean.Level}
  {x₁ : Qq.Quoted (Lean.Expr.sort (Lean.Level.succ x₀))} {x₂ x₃ : Qq.Quoted x₁}
  (x₄ :
    @Mathlib.Meta.NormNum.Result x₀ (@Qq.Quoted.unsafeMk (Lean.Expr.sort (Lean.Level.succ x₀)) x₁)
      (@Qq.Quoted.unsafeMk (@Qq.Quoted.unsafeMk (Lean.Expr.sort (Lean.Level.succ x₀)) x₁) x₂))
  (x₅ :
    @Mathlib.Meta.NormNum.Result x₀ (@Qq.Quoted.unsafeMk (Lean.Expr.sort (Lean.Level.succ x₀)) x₁)
      (@Qq.Quoted.unsafeMk (@Qq.Quoted.unsafeMk (Lean.Expr.sort (Lean.Level.succ x₀)) x₁) x₃))
  (x₆ :
    Qq.Quoted
      (Lean.Expr.app
        (Lean.Expr.const `Semiring (@List.cons.{0} Lean.Level x₀ (@List.nil.{0} Lean.Level)))
        x₁) := by
    exact q(delta% inferInstance)) :
  Lean.Meta.MetaM
    (@Mathlib.Meta.NormNum.Result x₀ (@Qq.Quoted.unsafeMk (Lean.Expr.sort (Lean.Level.succ x₀)) x₁)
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
                    x₆))))
            x₂)
          x₃)))
```

## c=459855 SSet.Truncated.StrictSegal.mk.injEq  [theorem; Mathlib.AlgebraicTopology.SimplicialSet.StrictSegal]  L6 elab_error n=29967 spans=2437/1286
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  fun x₃ => x₂ x₃ ⋯
has type
  (x₃ : ℕ) → x₁.Path x₃ → x₁.obj (Opposite.op { obj := ⦋x₃⦌, property := ⋯ })
but is expected to have type
  (m : ℕ) →
    (h : autoParam (m ≤ x₀ + 1) SSet.Truncated.StrictSegal._auto_1) →
      x₁.Path m → x₁.obj (Opposite.op { ob
```
{x₀ : Nat}
  {x₁ :
    SSet.Truncated.{u}
      (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
        (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))}
  (x₂ :
    (x₃ : Nat) →
      (h₀ :
          autoParam.{0}
            (@LE.le.{0} Nat instLENat x₃
              (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
            SSet.Truncated.StrictSegal._auto_1) →
        @SSet.Truncated.Path.{u} x₀ x₁ x₃ →
          @CategoryTheory.Functor.obj.{0, u, 0, u + 1}
            (Opposite.{1}
              (SimplexCategory.Truncated
                (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                  (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))))
            (@CategoryTheory.Category.opposite.{0, 0}
              (SimplexCategory.Truncated
                (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                  (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
              (@CategoryTheory.ObjectProperty.FullSubcategory.category.{0, 0} SimplexCategory
                SimplexCategory.smallCategory fun (x_scmdb0 : SimplexCategory) ↦
                @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb0)
                  (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                    (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))))
            (Type u) CategoryTheory.types.{u} x₁
            (@Opposite.op.{1}
              (SimplexCategory.Truncated
                (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                  (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
              (@CategoryTheory.ObjectProperty.FullSubcategory.mk.{0, 0} SimplexCategory
                SimplexCategory.smallCategory
                (fun (x_scmdb0 : SimplexCategory) ↦
                  @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb0)
                    (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                      (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
                (SimplexCategory.mk x₃) h₀)))
  (h₁ :
    ∀ (x₄ : Nat)
      (h₂ :
        @LE.le.{0} Nat instLENat x₄
          (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
            (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 
…[truncated]
```

## c=66951 CategoryTheory.ComposableArrows.Exact.recOn  [def; Mathlib.Algebra.Homology.ExactSequence]  L6 elab_error n=1263 spans=107/26
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  fun x₅ => h₃ x₅ ?m.1
has type
  ∀ (x₅ : ℕ), (x₂.sc h₂ x₅ ⋯).Exact
but is expected to have type
  ∀ (i : ℕ) (hi : autoParam (i + 2 ≤ x₁) CategoryTheory.ComposableArrows.Exact._auto_1), (x₂.sc h₂ i hi).Exact
in the application
  { toIsComplex := h₂, exact := f
```
{x₀ : Type u_1}
  [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  [inst_scmdb1 : @CategoryTheory.Limits.HasZeroMorphisms.{v_1, u_1} x₀ inst_scmdb0] {x₁ : Nat}
  {x₂ : @CategoryTheory.ComposableArrows.{v_1, u_1} x₀ inst_scmdb0 x₁}
  {x₃ : @CategoryTheory.ComposableArrows.Exact.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₁ x₂ → Sort u}
  (h₁ : @CategoryTheory.ComposableArrows.Exact.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₁ x₂)
  (x₄ :
    (h₂ : @CategoryTheory.ComposableArrows.IsComplex.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₁ x₂) →
      (h₃ :
          ∀ (x₅ : Nat)
            (h₄ :
              autoParam.{0}
                (@LE.le.{0} Nat instLENat
                  (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₅
                    (@OfNat.ofNat.{0} Nat (nat_lit 2) (instOfNatNat (nat_lit 2))))
                  x₁)
                CategoryTheory.ComposableArrows.Exact._auto_1),
            @CategoryTheory.ShortComplex.Exact.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1
              (@CategoryTheory.ComposableArrows.sc.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₁ x₂ h₂ x₅
                h₄)) →
        x₃
          (@CategoryTheory.ComposableArrows.Exact.mk.{v_1, u_1} x₀ inst_scmdb0 inst_scmdb1 x₁ x₂ h₂
            h₃)) :
  x₃ h₁
```

## c=255246 LawfulBitraversable.mk  [ctor; Mathlib.Control.Bitraversable.Basic]  L6 elab_error n=4752 spans=565/105
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  x₀ x₃₃ x₃₄
has type
  Type u
of sort `Type (u + 1)` but is expected to have type
  x₂₆ ?m.1
of sort `Type u` in the application
  (fun {x₃₈} => x₃₀.app x₃₈) (x₀ x₃₃ x₃₄)
```
{x₀ : Type u → Type u → Type u} [inst_scmdb0 : Bitraversable.{u} x₀]
  [h₀ : @LawfulBifunctor.{u, u, u} x₀ (@Bitraversable.toBifunctor.{u} x₀ inst_scmdb0)]
  (h₁ :
    ∀ {x₁ x₂ : Type u} (x₃ : x₀ x₁ x₂),
      @Eq.{u + 1} (Id.{u} (x₀ x₁ x₂))
        (@Bitraversable.bitraverse.{u} x₀ inst_scmdb0 Id.{u}
          (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}) x₁ x₁ x₂ x₂
          (@Pure.pure.{u, u} Id.{u}
            (@Applicative.toPure.{u, u} Id.{u}
              (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}))
            x₁)
          (@Pure.pure.{u, u} Id.{u}
            (@Applicative.toPure.{u, u} Id.{u}
              (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}))
            x₂)
          x₃)
        (@Pure.pure.{u, u} Id.{u}
          (@Applicative.toPure.{u, u} Id.{u} (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}))
          (x₀ x₁ x₂) x₃))
  (h₂ :
    ∀ {x₄ x₅ : Type u → Type u} [x₆ : Applicative.{u, u} x₄] [x₇ : Applicative.{u, u} x₅]
      [@LawfulApplicative.{u, u} x₄ x₆] [@LawfulApplicative.{u, u} x₅ x₇]
      {x₈ x₉ x₁₀ x₁₁ x₁₂ x₁₃ : Type u} (x₁₄ : x₁₀ → x₄ x₁₂) (x₁₅ : x₁₁ → x₄ x₁₃) (x₁₆ : x₈ → x₅ x₁₀)
      (x₁₇ : x₉ → x₅ x₁₁) (x₁₈ : x₀ x₈ x₉),
      @Eq.{u + 1} (Functor.Comp.{u, u, u} x₅ x₄ (x₀ x₁₂ x₁₃))
        (@Bitraversable.bitraverse.{u} x₀ inst_scmdb0 (Functor.Comp.{u, u, u} x₅ x₄)
          (@Functor.Comp.instApplicativeComp.{u, u, u} x₅ x₄ x₇ x₆) x₈ x₁₂ x₉ x₁₃
          (@Function.comp.{u + 1, u + 1, u + 1} x₈ (x₅ (x₄ x₁₂)) (Functor.Comp.{u, u, u} x₅ x₄ x₁₂)
            (@Functor.Comp.mk.{u, u, u} x₅ x₄ x₁₂)
            (@Function.comp.{u + 1, u + 1, u + 1} x₈ (x₅ x₁₀) (x₅ (x₄ x₁₂))
              (@Functor.map.{u, u} x₅ (@Applicative.toFunctor.{u, u} x₅ x₇) x₁₀ (x₄ x₁₂) x₁₄) x₁₆))
          (@Function.comp.{u + 1, u + 1, u + 1} x₉ (x₅ (x₄ x₁₃)) (Functor.Comp.{u, u, u} x₅ x₄ x₁₃)
            (@Functor.Comp.mk.{u, u, u} x₅ x₄ x₁₃)
            (@Function.comp.{u + 1, u + 1, u + 1} x₉ (x₅ x₁₁) (x₅ (x₄ x₁₃))
              (@Functor.map.{u, u} x₅ (@Applicative.toFunctor.{u, u} x₅ x₇) x₁₁ (x₄ x₁₃) x₁₅) x₁₇))
          x₁₈)
        (@Functor.Comp.mk.{u, u, u} x₅ x₄ (x₀ x₁₂ x₁₃)
          (@Functor.map.{u, u} x₅ (@Applicative.toFunctor.{u, u} x₅ x₇) (x₀ x₁₀ x₁₁)
            (x₄ (x₀ x₁₂ x₁₃))
            (@Bitraversable.bitraverse.{u} x₀ inst_scmdb0 x₄ x₆ x₁₀ x₁₂ x₁₁ x₁₃ x₁₄ x₁₅)
            (@Bitraversable.bitraverse.{u} x₀ inst_scmdb0 x₅ x₇ x₈ x₁₀ x₉ x₁₁ x₁₆ x₁₇ x₁₈))))
  (h₃ :
    ∀ {x₁₉ x₂₀ x₂₁ x₂₂ : Type u} (x
…[truncated]
```

## c=72354 CategoryTheory.Functor.CorepresentableBy.uniqueUpToIso_inv  [theorem; Mathlib.CategoryTheory.Yoneda]  L6 elab_error n=51596 spans=2464/619
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  @CategoryTheory.Coyoneda.ext._proof_6 x₀ inst_scmdb0 x₂ x₃ (fun {x₁₅} => ⇑?m.36) (fun {x₁₇} => ⇑(Equiv.symm ?m.43))
    ?m.46 ?m.48 ?m.50
has type
  ∀ {X Y : x₀} (f : X ⟶ Y),
    CategoryTheory.CategoryStruct.comp ((CategoryTheory.coyoneda.obj (Opposite.op x
```
{x₀ : Type u₁}
  [inst_scmdb0 : CategoryTheory.Category.{v₁, u₁} x₀]
  {x₁ : @CategoryTheory.Functor.{v₁, v, u₁, v + 1} x₀ inst_scmdb0 (Type v) CategoryTheory.types.{v}}
  {x₂ x₃ : x₀} (x₄ : @CategoryTheory.Functor.CorepresentableBy.{v, v₁, u₁} x₀ inst_scmdb0 x₁ x₂)
  (x₅ : @CategoryTheory.Functor.CorepresentableBy.{v, v₁, u₁} x₀ inst_scmdb0 x₁ x₃) :
  @Eq.{v₁ + 1}
    (@Quiver.Hom.{v₁, u₁} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v₁, u₁} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v₁, u₁} x₀ inst_scmdb0))
      (@Opposite.unop.{u₁ + 1} x₀ (@Opposite.op.{u₁ + 1} x₀ x₃))
      (@Opposite.unop.{u₁ + 1} x₀ (@Opposite.op.{u₁ + 1} x₀ x₂)))
    (@CategoryTheory.Iso.inv.{v₁, u₁} x₀ inst_scmdb0 x₂ x₃
      (@CategoryTheory.Functor.CorepresentableBy.uniqueUpToIso.{v, v₁, u₁} x₀ inst_scmdb0 x₁ x₂ x₃
        x₄ x₅))
    (@Quiver.Hom.unop.{u₁, v₁} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v₁, u₁} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v₁, u₁} x₀ inst_scmdb0))
      (@Opposite.op.{u₁ + 1} x₀ x₂) (@Opposite.op.{u₁ + 1} x₀ x₃)
      (@CategoryTheory.Functor.FullyFaithful.preimage.{v₁, max u₁ v₁, u₁, max u₁ (v₁ + 1)}
        (Opposite.{u₁ + 1} x₀) (@CategoryTheory.Category.opposite.{v₁, u₁} x₀ inst_scmdb0)
        (@CategoryTheory.Functor.{v₁, v₁, u₁, v₁ + 1} x₀ inst_scmdb0 (Type v₁)
          CategoryTheory.types.{v₁})
        (@CategoryTheory.Functor.category.{v₁, v₁, u₁, v₁ + 1} x₀ inst_scmdb0 (Type v₁)
          CategoryTheory.types.{v₁})
        (@CategoryTheory.coyoneda.{v₁, u₁} x₀ inst_scmdb0)
        (@CategoryTheory.Coyoneda.fullyFaithful.{v₁, u₁} x₀ inst_scmdb0)
        (@Opposite.op.{u₁ + 1} x₀ x₂) (@Opposite.op.{u₁ + 1} x₀ x₃)
        (@CategoryTheory.Iso.inv.{max u₁ v₁, max u₁ (v₁ + 1)}
          (@CategoryTheory.Functor.{v₁, v₁, u₁, v₁ + 1} x₀ inst_scmdb0 (Type v₁)
            CategoryTheory.types.{v₁})
          (@CategoryTheory.Functor.category.{v₁, v₁, u₁, v₁ + 1} x₀ inst_scmdb0 (Type v₁)
            CategoryTheory.types.{v₁})
          (@CategoryTheory.Functor.obj.{v₁, max u₁ v₁, u₁, max u₁ (v₁ + 1)} (Opposite.{u₁ + 1} x₀)
            (@CategoryTheory.Category.opposite.{v₁, u₁} x₀ inst_scmdb0)
            (@CategoryTheory.Functor.{v₁, v₁, u₁, v₁ + 1} x₀ inst_scmdb0 (Type v₁)
              CategoryTheory.types.{v₁})
            (@CategoryTheory.Functor.category.{v₁, v₁, u₁, v₁ + 1} x₀ inst_scmdb0 (Type v₁)
              CategoryTheory.types.{v₁})
            (@CategoryTheory.coyoneda.{v₁, u₁} x₀ inst_scmdb0) (
…[truncated]
```

## c=255423 LawfulTraversable.casesOn  [def; Mathlib.Control.Traversable.Basic]  L6 elab_error n=4285 spans=434/83
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  x₀ x₂₅
has type
  Type u
of sort `Type (u + 1)` but is expected to have type
  x₁₉ ?m.1
of sort `Type u` in the application
  (fun {x₂₈} => x₂₃.app x₂₈) (x₀ x₂₅)
```
{x₀ : Type u → Type u} [inst_scmdb0 : Traversable.{u} x₀]
  {x₁ : @LawfulTraversable.{u} x₀ inst_scmdb0 → Sort u_1}
  (h₁ : @LawfulTraversable.{u} x₀ inst_scmdb0)
  (x₂ :
    [h₂ : @LawfulFunctor.{u, u} x₀ (@Traversable.toFunctor.{u} x₀ inst_scmdb0)] →
      (h₃ :
          ∀ {x₃ : Type u} (x₄ : x₀ x₃),
            @Eq.{u + 1} (Id.{u} (x₀ x₃))
              (@Traversable.traverse.{u} x₀ inst_scmdb0 Id.{u}
                (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}) x₃ x₃
                (@Pure.pure.{u, u} Id.{u}
                  (@Applicative.toPure.{u, u} Id.{u}
                    (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}))
                  x₃)
                x₄)
              (@Pure.pure.{u, u} Id.{u}
                (@Applicative.toPure.{u, u} Id.{u}
                  (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}))
                (x₀ x₃) x₄)) →
        (h₄ :
            ∀ {x₅ x₆ : Type u → Type u} [x₇ : Applicative.{u, u} x₅] [x₈ : Applicative.{u, u} x₆]
              [@LawfulApplicative.{u, u} x₅ x₇] [@LawfulApplicative.{u, u} x₆ x₈]
              {x₉ x₁₀ x₁₁ : Type u} (x₁₂ : x₁₀ → x₅ x₁₁) (x₁₃ : x₉ → x₆ x₁₀) (x₁₄ : x₀ x₉),
              @Eq.{u + 1} (Functor.Comp.{u, u, u} x₆ x₅ (x₀ x₁₁))
                (@Traversable.traverse.{u} x₀ inst_scmdb0 (Functor.Comp.{u, u, u} x₆ x₅)
                  (@Functor.Comp.instApplicativeComp.{u, u, u} x₆ x₅ x₈ x₇) x₉ x₁₁
                  (@Function.comp.{u + 1, u + 1, u + 1} x₉ (x₆ (x₅ x₁₁))
                    (Functor.Comp.{u, u, u} x₆ x₅ x₁₁) (@Functor.Comp.mk.{u, u, u} x₆ x₅ x₁₁)
                    (@Function.comp.{u + 1, u + 1, u + 1} x₉ (x₆ x₁₀) (x₆ (x₅ x₁₁))
                      (@Functor.map.{u, u} x₆ (@Applicative.toFunctor.{u, u} x₆ x₈) x₁₀ (x₅ x₁₁)
                        x₁₂)
                      x₁₃))
                  x₁₄)
                (@Functor.Comp.mk.{u, u, u} x₆ x₅ (x₀ x₁₁)
                  (@Functor.map.{u, u} x₆ (@Applicative.toFunctor.{u, u} x₆ x₈) (x₀ x₁₀)
                    (x₅ (x₀ x₁₁)) (@Traversable.traverse.{u} x₀ inst_scmdb0 x₅ x₇ x₁₀ x₁₁ x₁₂)
                    (@Traversable.traverse.{u} x₀ inst_scmdb0 x₆ x₈ x₉ x₁₀ x₁₃ x₁₄)))) →
          (h₅ :
              ∀ {x₁₅ x₁₆ : Type u} (x₁₇ : x₁₅ → x₁₆) (x₁₈ : x₀ x₁₅),
                @Eq.{u + 1} (Id.{u} (x₀ x₁₆))
                  (@Traversable.traverse.{u} x₀ inst_scmdb0 Id.{u}
                    (@Monad.toApplicative.{u, u} Id.{u} Id.instMonad.{u}) x₁₅ x₁₆
                    (@Function.comp.{u + 1, 
…[truncated]
```

## c=481676 SimplexCategory.Truncated.Hom.tr_comp'_assoc  [theorem; Mathlib.AlgebraicTopology.SimplexCategory.Defs]  L6 elab_error n=10277 spans=684/335
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: unknown tactic
```
{x₀ : Nat} {x₁ x₂ x₃ : SimplexCategory}
  (x₄ :
    @Quiver.Hom.{0, 0} SimplexCategory
      (@CategoryTheory.CategoryStruct.toQuiver.{0, 0} SimplexCategory
        (@CategoryTheory.Category.toCategoryStruct.{0, 0} SimplexCategory
          SimplexCategory.smallCategory))
      x₁ x₂)
  {h₀ : @LE.le.{0} Nat instLENat (SimplexCategory.len x₂) x₀}
  {h₁ : @LE.le.{0} Nat instLENat (SimplexCategory.len x₃) x₀}
  (x₅ :
    @Quiver.Hom.{0, 0}
      (@CategoryTheory.ObjectProperty.FullSubcategory.{0, 0} SimplexCategory
        SimplexCategory.smallCategory fun (x_scmdb0 : SimplexCategory) ↦
        @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb0) x₀)
      (@CategoryTheory.CategoryStruct.toQuiver.{0, 0}
        (@CategoryTheory.ObjectProperty.FullSubcategory.{0, 0} SimplexCategory
          SimplexCategory.smallCategory fun (x_scmdb0 : SimplexCategory) ↦
          @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb0) x₀)
        (@CategoryTheory.Category.toCategoryStruct.{0, 0}
          (@CategoryTheory.ObjectProperty.FullSubcategory.{0, 0} SimplexCategory
            SimplexCategory.smallCategory fun (x_scmdb0 : SimplexCategory) ↦
            @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb0) x₀)
          (@CategoryTheory.ObjectProperty.FullSubcategory.category.{0, 0} SimplexCategory
            SimplexCategory.smallCategory fun (x_scmdb0 : SimplexCategory) ↦
            @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb0) x₀)))
      (@CategoryTheory.ObjectProperty.FullSubcategory.mk.{0, 0} SimplexCategory
        SimplexCategory.smallCategory
        (fun (x_scmdb0 : SimplexCategory) ↦
          @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb0) x₀)
        x₂ h₀)
      (@CategoryTheory.ObjectProperty.FullSubcategory.mk.{0, 0} SimplexCategory
        SimplexCategory.smallCategory
        (fun (x_scmdb0 : SimplexCategory) ↦
          @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb0) x₀)
        x₃ h₁))
  (h₂ : @LE.le.{0} Nat instLENat (SimplexCategory.len x₁) x₀ := by trunc)
  {x₆ :
    @CategoryTheory.ObjectProperty.FullSubcategory.{0, 0} SimplexCategory
      SimplexCategory.smallCategory fun (x₇ : SimplexCategory) ↦
      @LE.le.{0} Nat instLENat (SimplexCategory.len x₇) x₀}
  (x₈ :
    @Quiver.Hom.{0, 0}
      (@CategoryTheory.ObjectProperty.FullSubcategory.{0, 0} SimplexCategory
        SimplexCategory.smallCategory fun (x_scmdb1 : SimplexCategory) ↦
        @LE.le.{0} Nat instLENat (SimplexCategory.len x_scmdb1) x₀)
      (@C
…[truncated]
```

## c=72353 CategoryTheory.Functor.CorepresentableBy.uniqueUpToIso_hom  [theorem; Mathlib.CategoryTheory.Yoneda]  L6 elab_error n=51596 spans=2464/619
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  @CategoryTheory.Coyoneda.ext._proof_6 x₀ inst_scmdb0 x₂ x₃ (fun {x₁₅} => ⇑?m.36) (fun {x₁₇} => ⇑(Equiv.symm ?m.43))
    ?m.46 ?m.48 ?m.50
has type
  ∀ {X Y : x₀} (f : X ⟶ Y),
    CategoryTheory.CategoryStruct.comp ((CategoryTheory.coyoneda.obj (Opposite.op x
```
{x₀ : Type u₁}
  [inst_scmdb0 : CategoryTheory.Category.{v₁, u₁} x₀]
  {x₁ : @CategoryTheory.Functor.{v₁, v, u₁, v + 1} x₀ inst_scmdb0 (Type v) CategoryTheory.types.{v}}
  {x₂ x₃ : x₀} (x₄ : @CategoryTheory.Functor.CorepresentableBy.{v, v₁, u₁} x₀ inst_scmdb0 x₁ x₂)
  (x₅ : @CategoryTheory.Functor.CorepresentableBy.{v, v₁, u₁} x₀ inst_scmdb0 x₁ x₃) :
  @Eq.{v₁ + 1}
    (@Quiver.Hom.{v₁, u₁} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v₁, u₁} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v₁, u₁} x₀ inst_scmdb0))
      (@Opposite.unop.{u₁ + 1} x₀ (@Opposite.op.{u₁ + 1} x₀ x₂))
      (@Opposite.unop.{u₁ + 1} x₀ (@Opposite.op.{u₁ + 1} x₀ x₃)))
    (@CategoryTheory.Iso.hom.{v₁, u₁} x₀ inst_scmdb0 x₂ x₃
      (@CategoryTheory.Functor.CorepresentableBy.uniqueUpToIso.{v, v₁, u₁} x₀ inst_scmdb0 x₁ x₂ x₃
        x₄ x₅))
    (@Quiver.Hom.unop.{u₁, v₁} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v₁, u₁} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v₁, u₁} x₀ inst_scmdb0))
      (@Opposite.op.{u₁ + 1} x₀ x₃) (@Opposite.op.{u₁ + 1} x₀ x₂)
      (@CategoryTheory.Functor.FullyFaithful.preimage.{v₁, max u₁ v₁, u₁, max u₁ (v₁ + 1)}
        (Opposite.{u₁ + 1} x₀) (@CategoryTheory.Category.opposite.{v₁, u₁} x₀ inst_scmdb0)
        (@CategoryTheory.Functor.{v₁, v₁, u₁, v₁ + 1} x₀ inst_scmdb0 (Type v₁)
          CategoryTheory.types.{v₁})
        (@CategoryTheory.Functor.category.{v₁, v₁, u₁, v₁ + 1} x₀ inst_scmdb0 (Type v₁)
          CategoryTheory.types.{v₁})
        (@CategoryTheory.coyoneda.{v₁, u₁} x₀ inst_scmdb0)
        (@CategoryTheory.Coyoneda.fullyFaithful.{v₁, u₁} x₀ inst_scmdb0)
        (@Opposite.op.{u₁ + 1} x₀ x₃) (@Opposite.op.{u₁ + 1} x₀ x₂)
        (@CategoryTheory.Iso.hom.{max u₁ v₁, max u₁ (v₁ + 1)}
          (@CategoryTheory.Functor.{v₁, v₁, u₁, v₁ + 1} x₀ inst_scmdb0 (Type v₁)
            CategoryTheory.types.{v₁})
          (@CategoryTheory.Functor.category.{v₁, v₁, u₁, v₁ + 1} x₀ inst_scmdb0 (Type v₁)
            CategoryTheory.types.{v₁})
          (@CategoryTheory.Functor.obj.{v₁, max u₁ v₁, u₁, max u₁ (v₁ + 1)} (Opposite.{u₁ + 1} x₀)
            (@CategoryTheory.Category.opposite.{v₁, u₁} x₀ inst_scmdb0)
            (@CategoryTheory.Functor.{v₁, v₁, u₁, v₁ + 1} x₀ inst_scmdb0 (Type v₁)
              CategoryTheory.types.{v₁})
            (@CategoryTheory.Functor.category.{v₁, v₁, u₁, v₁ + 1} x₀ inst_scmdb0 (Type v₁)
              CategoryTheory.types.{v₁})
            (@CategoryTheory.coyoneda.{v₁, u₁} x₀ inst_scmdb0) (
…[truncated]
```


# sig|exact

## c=559705 ValuativeRel.term_<ᵥ_  [def; Mathlib.RingTheory.Valuation.ValuativeRel.Basic]  L0 exact n=26 spans=1/1
tries: [[0, 'exact']]
```
: Lean.TrailingParserDescr
```

## c=334199 Mathlib.Meta.FunProp.LambdaTheoremType.apply  [ctor; Mathlib.Tactic.FunProp.Theorems]  L0 exact n=40 spans=1/1
tries: [[0, 'exact']]
```
: Mathlib.Meta.FunProp.LambdaTheoremType
```

## c=723515 instIsAddCyclicInt  [instance; Mathlib.GroupTheory.SpecificGroups.Cyclic]  L0 exact n=15 spans=3/2
tries: [[0, 'exact']]
```
: IsAddCyclic ℤ
```

## c=272269 Lean.Grind.not_false  [theorem; Init.Grind.Norm]  L0 exact n=17 spans=4/4
tries: [[0, 'exact']]
```
: (¬False) = True
```

## c=342530 Mathlib.Tactic.tacticSwap_var__,,  [def; Mathlib.Tactic.SwapVar]  L0 exact n=18 spans=1/1
tries: [[0, 'exact']]
```
: Lean.ParserDescr
```

## c=482476 Simps.nsmulArgs  [def; Mathlib.Tactic.Simps.NotationClass]  L0 exact n=19 spans=1/1
tries: [[0, 'exact']]
```
: Simps.findArgType
```

## c=425628 PosNum.lxor  [def; Mathlib.Data.Num.Bitwise]  L0 exact n=23 spans=3/2
tries: [[0, 'exact']]
```
: PosNum → PosNum → Num
```

## c=174446 ENat.instUniqueUnits  [instance; Mathlib.Data.ENat.Basic]  L0 exact n=12 spans=4/3
tries: [[0, 'exact']]
```
: Unique ℕ∞ˣ
```

## c=143188 CommSemiRingCat.delabOf  [def; Mathlib.Algebra.Category.Ring.Basic]  L0 exact n=38 spans=1/1
tries: [[0, 'exact']]
```
: Lean.PrettyPrinter.Delaborator.Delab
```

## c=333726 Mathlib.Ineq.divRelConstData  [def; Mathlib.Tactic.LinearCombination.Lemmas]  L0 exact n=41 spans=3/2
tries: [[0, 'exact']]
```
: Mathlib.Ineq.WithStrictness → Lean.Name
```

## c=304830 Lean.Substring.Raw.getRange  [def; Mathlib.Tactic.Linter.EmptyLine]  L0 exact n=35 spans=3/2
tries: [[0, 'exact']]
```
: Substring.Raw → Lean.Syntax.Range
```

## c=70934 CategoryTheory.ExactPairing.termε_  [def; Mathlib.CategoryTheory.Monoidal.Rigid.Basic]  L0 exact n=18 spans=1/1
tries: [[0, 'exact']]
```
: Lean.ParserDescr
```

## c=724175 instLinearOrderChar  [instance; Mathlib.Data.Char]  L0 exact n=18 spans=3/2
tries: [[0, 'exact']]
```
: LinearOrder Char
```

## c=131155 CategoryTheory.instHasFunctorialSurjectiveInjectiveFactorizationTypeFun  [instance; Mathlib.CategoryTheory.MorphismProperty.Concrete]  L0 exact n=90 spans=3/1
tries: [[0, 'exact']]
```
:
  CategoryTheory.ConcreteCategory.HasFunctorialSurjectiveInjectiveFactorization (Type u)
```

## c=341735 Mathlib.Tactic.ToDual.attrTo_dual?_  [def; Mathlib.Tactic.Translate.ToDual]  L0 exact n=18 spans=1/1
tries: [[0, 'exact']]
```
: Lean.ParserDescr
```

## c=164728 DMatrix.term_ᵀ  [def; Mathlib.Data.Matrix.DMatrix]  L0 exact n=26 spans=1/1
tries: [[0, 'exact']]
```
: Lean.TrailingParserDescr
```

## c=257216 Lean.ConstantInfo.updateAll  [def; Mathlib.Lean.Expr.Basic]  L0 exact n=56 spans=7/4
tries: [[0, 'exact']]
```
: Lean.ConstantInfo → List Lean.Name → Lean.ConstantInfo
```

## c=136427 CircleDeg1Lift.instMonoid  [instance; Mathlib.Dynamics.Circle.RotationNumber.TranslationNumber]  L0 exact n=23 spans=3/2
tries: [[0, 'exact']]
```
: Monoid CircleDeg1Lift
```

## c=333480 Mathlib.CrossRef.Database.wikidata  [ctor; Mathlib.Tactic.CrossRefAttribute]  L0 exact n=27 spans=1/1
tries: [[0, 'exact']]
```
: Mathlib.CrossRef.Database
```

## c=333780 Mathlib.Linter.Style.linter.style.cases  [opaque; Mathlib.Tactic.Linter.DeprecatedSyntaxLinter]  L0 exact n=18 spans=3/2
tries: [[0, 'exact']]
```
: Lean.Option Bool
```

## c=145920 Complex.addGroupWithOne  [instance; Mathlib.Data.Complex.Basic]  L0 exact n=19 spans=3/2
tries: [[0, 'exact']]
```
: AddGroupWithOne ℂ
```

## c=473516 Set.term⋂_,_  [def; Mathlib.Order.SetNotation]  L0 exact n=18 spans=1/1
tries: [[0, 'exact']]
```
: Lean.ParserDescr
```

## c=148804 Computability.inclusionBoolΓ'  [def; Mathlib.Computability.Encoding]  L0 exact n=25 spans=3/2
tries: [[0, 'exact']]
```
: Bool → Computability.Γ'
```

## c=175093 EReal.instContinuousNeg  [instance; Mathlib.Topology.Algebra.Ring.Real]  L0 exact n=21 spans=3/2
tries: [[0, 'exact']]
```
: ContinuousNeg EReal
```

## c=43738 Asymptotics.term_=o[_;_]_  [def; Mathlib.Analysis.Asymptotics.TVS]  L0 exact n=26 spans=1/1
tries: [[0, 'exact']]
```
: Lean.TrailingParserDescr
```


# sig|inaccessible

## c=336246 Mathlib.Tactic.BehaviorIfUnchanged.noConfusionType  [def; Mathlib.Util.AtLocation]  L6 inaccessible n=71 spans=6/1
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
(x₀ : Sort v✝)
  (x₁ x₂ : Mathlib.Tactic.BehaviorIfUnchanged) : Sort v✝
```

## c=339667 Mathlib.Tactic.Linarith.SimplexAlgorithm.SimplexAlgorithmException.noConfusionType  [def; Mathlib.Tactic.Linarith.Oracle.SimplexAlgorithm.SimplexAlgorithm]  L6 inaccessible n=103 spans=6/1
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
(x₀ : Sort v✝) (x₁ x₂ : Mathlib.Tactic.Linarith.SimplexAlgorithm.SimplexAlgorithmException) :
  Sort v✝
```

## c=455759 RingQuot.mkRingHom_def  [theorem; Mathlib.Algebra.RingQuot]  L6 inaccessible n=2602 spans=220/55
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Type u_1} [inst_scmdb0 : Semiring.{u_1} x₀]
  (x₁ : x₀ → x₀ → Prop) :
  @Eq.{u_1 + 1}
    (@RingHom.{u_1, u_1} x₀ (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
      (@Semiring.toNonAssocSemiring.{u_1} x₀ inst_scmdb0)
      (@Semiring.toNonAssocSemiring.{u_1} (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
        (@RingQuot.instSemiring.{u_1} x₀ inst_scmdb0 x₁)))
    (@RingQuot.mkRingHom.{u_1} x₀ inst_scmdb0 x₁)
    (@RingHom.mk.{u_1, u_1} x₀ (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
      (@Semiring.toNonAssocSemiring.{u_1} x₀ inst_scmdb0)
      (@Semiring.toNonAssocSemiring.{u_1} (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
        (@RingQuot.instSemiring.{u_1} x₀ inst_scmdb0 x₁))
      (@MonoidHom.mk.{u_1, u_1} x₀ (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
        (@MulOneClass.toMulOne.{u_1} x₀
          (@MulZeroOneClass.toMulOneClass.{u_1} x₀
            (@NonAssocSemiring.toMulZeroOneClass.{u_1} x₀
              (@Semiring.toNonAssocSemiring.{u_1} x₀ inst_scmdb0))))
        (@MulOneClass.toMulOne.{u_1} (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
          (@MulZeroOneClass.toMulOneClass.{u_1} (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
            (@NonAssocSemiring.toMulZeroOneClass.{u_1} (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
              (@Semiring.toNonAssocSemiring.{u_1} (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
                (@RingQuot.instSemiring.{u_1} x₀ inst_scmdb0 x₁)))))
        (@OneHom.mk.{u_1, u_1} x₀ (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
          (@MulOne.toOne.{u_1} x₀
            (@MulOneClass.toMulOne.{u_1} x₀
              (@MulZeroOneClass.toMulOneClass.{u_1} x₀
                (@NonAssocSemiring.toMulZeroOneClass.{u_1} x₀
                  (@Semiring.toNonAssocSemiring.{u_1} x₀ inst_scmdb0)))))
          (@MulOne.toOne.{u_1} (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
            (@MulOneClass.toMulOne.{u_1} (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
              (@MulZeroOneClass.toMulOneClass.{u_1} (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
                (@NonAssocSemiring.toMulZeroOneClass.{u_1} (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
                  (@Semiring.toNonAssocSemiring.{u_1} (@RingQuot.{u_1} x₀ inst_scmdb0 x₁)
                    (@RingQuot.instSemiring.{u_1} x₀ inst_scmdb0 x₁))))))
          (fun (x₂ : x₀) ↦
            @RingQuot.mk.{u_1} x₀ inst_scmdb0 x₁
              (@Quot.mk.{u_1 + 1} x₀ (@RingQuot.Rel.{u_1} x₀ inst_scmdb0 x₁) x₂))
          (@RingQuot.definition._proof_1✝.{u_1} x₀ inst_scmdb0 x₁))
        (@RingQuot.definition._proof_2✝.{u_1} x₀ inst_scmdb0 x₁))
      (@RingQuot.definit
…[truncated]
```

## c=410808 Orientation.volumeForm_def  [theorem; Mathlib.Analysis.InnerProductSpace.Orientation]  L6 inaccessible n=44392 spans=2522/1239
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Type u_2} [inst_scmdb0 : NormedAddCommGroup.{u_2} x₀]
  [inst_scmdb1 :
    @InnerProductSpace.{0, u_2} Real x₀ Real.instRCLike
      (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0)]
  {x₁ : Nat}
  [h₀ :
    Fact
      (@Eq.{1} Nat
        (@Module.finrank.{0, u_2} Real x₀ Real.semiring
          (@AddCommGroup.toAddCommMonoid.{u_2} x₀
            (@NormedAddCommGroup.toAddCommGroup.{u_2} x₀ inst_scmdb0))
          (@NormedSpace.toModule.{0, u_2} Real x₀ Real.normedField
            (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0)
            (@InnerProductSpace.toNormedSpace.{0, u_2} Real x₀ Real.instRCLike
              (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0) inst_scmdb1)))
        x₁)]
  (x₂ :
    @Orientation.{0, u_2, 0} Real Real.instCommSemiring Real.partialOrder
      Real.instIsStrictOrderedRing x₀
      (@AddCommGroup.toAddCommMonoid.{u_2} x₀
        (@NormedAddCommGroup.toAddCommGroup.{u_2} x₀ inst_scmdb0))
      (@NormedSpace.toModule.{0, u_2} Real x₀ Real.normedField
        (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0)
        (@InnerProductSpace.toNormedSpace.{0, u_2} Real x₀ Real.instRCLike
          (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0) inst_scmdb1))
      (Fin x₁)) :
  @Eq.{u_2 + 1}
    (@AlternatingMap.{0, u_2, 0, 0} Real Real.semiring x₀
      (@AddCommGroup.toAddCommMonoid.{u_2} x₀
        (@NormedAddCommGroup.toAddCommGroup.{u_2} x₀ inst_scmdb0))
      (@NormedSpace.toModule.{0, u_2} Real x₀ Real.normedField
        (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0)
        (@InnerProductSpace.toNormedSpace.{0, u_2} Real x₀ Real.instRCLike
          (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0) inst_scmdb1))
      Real Real.instAddCommMonoid (@Semiring.toModule.{0} Real Real.semiring) (Fin x₁))
    (@Orientation.volumeForm.{u_2} x₀ inst_scmdb0 inst_scmdb1 x₁ h₀ x₂)
    (@Nat.casesAuxOn.{u_2 + 1}
      (fun (x_scmdb0 : Nat) ↦
        @Eq.{1} Nat x₁ x_scmdb0 →
          @AlternatingMap.{0, u_2, 0, 0} Real Real.semiring x₀
            (@AddCommGroup.toAddCommMonoid.{u_2} x₀
              (@NormedAddCommGroup.toAddCommGroup.{u_2} x₀ inst_scmdb0))
            (@NormedSpace.toModule.{0, u_2} Real x₀ Real.normedField
              (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0)
              (@InnerProductSpace.toNormedSpace.{0, u_2} Real x₀ Real.instRCLike
     
…[truncated]
```

## c=341314 Mathlib.Tactic.RingNF.RingMode.noConfusionType  [def; Mathlib.Tactic.Ring.RingNF]  L6 inaccessible n=67 spans=6/1
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
(x₀ : Sort v✝)
  (x₁ x₂ : Mathlib.Tactic.RingNF.RingMode) : Sort v✝
```

## c=338397 Mathlib.Tactic.DuplicateDecls.Target.noConfusion  [def; Mathlib.Tactic.DuplicateDecls]  L6 inaccessible n=194 spans=16/4
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Sort v✝}
  {x₁ x₂ : Mathlib.Tactic.DuplicateDecls.Target}
  (h₀ : @Eq.{1} Mathlib.Tactic.DuplicateDecls.Target x₁ x₂) :
  Mathlib.Tactic.DuplicateDecls.Target.noConfusionType.{v✝} x₀ x₁ x₂
```

## c=333807 Mathlib.Linter.TextBased.ErrorFormat.noConfusionType  [def; Mathlib.Tactic.Linter.TextBased]  L6 inaccessible n=73 spans=6/1
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
(x₀ : Sort v✝)
  (x₁ x₂ : Mathlib.Linter.TextBased.ErrorFormat) : Sort v✝
```

## c=360931 MeasureTheory.lintegralPowLePowLIntegralFDerivConst_def  [theorem; Mathlib.Analysis.FunctionalSpaces.SobolevInequality]  L6 inaccessible n=25795 spans=1655/750
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Type u_5}
  [inst_scmdb0 : NormedAddCommGroup.{u_5} x₀]
  [inst_scmdb1 :
    @NormedSpace.{0, u_5} Real x₀ Real.normedField
      (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_5} x₀ inst_scmdb0)]
  [inst_scmdb2 : MeasurableSpace.{u_5} x₀]
  [inst_scmdb3 :
    @BorelSpace.{u_5} x₀
      (@UniformSpace.toTopologicalSpace.{u_5} x₀
        (@PseudoMetricSpace.toUniformSpace.{u_5} x₀
          (@SeminormedAddCommGroup.toPseudoMetricSpace.{u_5} x₀
            (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_5} x₀ inst_scmdb0))))
      inst_scmdb2]
  [inst_scmdb4 :
    @FiniteDimensional.{0, u_5} Real x₀ Real.instDivisionRing
      (@NormedAddCommGroup.toAddCommGroup.{u_5} x₀ inst_scmdb0)
      (@NormedSpace.toModule.{0, u_5} Real x₀ Real.normedField
        (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_5} x₀ inst_scmdb0) inst_scmdb1)]
  (x₁ : @MeasureTheory.Measure.{u_5} x₀ inst_scmdb2)
  [inst_scmdb5 :
    @MeasureTheory.Measure.IsAddHaarMeasure.{u_5} x₀
      (@AddCommGroup.toAddGroup.{u_5} x₀ (@NormedAddCommGroup.toAddCommGroup.{u_5} x₀ inst_scmdb0))
      (@UniformSpace.toTopologicalSpace.{u_5} x₀
        (@PseudoMetricSpace.toUniformSpace.{u_5} x₀
          (@SeminormedAddCommGroup.toPseudoMetricSpace.{u_5} x₀
            (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_5} x₀ inst_scmdb0))))
      inst_scmdb2 x₁]
  (x₂ : Real) :
  @Eq.{1} NNReal
    (@MeasureTheory.lintegralPowLePowLIntegralFDerivConst.{u_5} x₀ inst_scmdb0 inst_scmdb1
      inst_scmdb2 inst_scmdb3 inst_scmdb4 x₁ inst_scmdb5 x₂)
    (let x₃ : Type :=
      Fin
        (@Module.finrank.{0, u_5} Real x₀ Real.semiring
          (@AddCommGroup.toAddCommMonoid.{u_5} x₀
            (@NormedAddCommGroup.toAddCommGroup.{u_5} x₀ inst_scmdb0))
          (@NormedSpace.toModule.{0, u_5} Real x₀ Real.normedField
            (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_5} x₀ inst_scmdb0) inst_scmdb1));
    have h₀ :
      @Eq.{1} Nat
        (@Module.finrank.{0, u_5} Real x₀ Real.semiring
          (@AddCommGroup.toAddCommMonoid.{u_5} x₀
            (@NormedAddCommGroup.toAddCommGroup.{u_5} x₀ inst_scmdb0))
          (@NormedSpace.toModule.{0, u_5} Real x₀ Real.normedField
            (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_5} x₀ inst_scmdb0) inst_scmdb1))
        (@Module.finrank.{0, 0} Real (x₃ → Real) Real.semiring
          (@Pi.addCommMonoid.{0, 0} x₃ (fun (x_scmdb0 : x₃) ↦ Real) fun (x_scmdb1 : x₃) ↦
            Real.instAddCommMonoid)
          (@Pi.Function.module.{0, 0, 0
…[truncated]
```

## c=746729 toPrincipalIdeal_def  [theorem; Mathlib.RingTheory.ClassGroup.Basic]  L6 inaccessible n=22667 spans=1477/410
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
(x₀ : Type u_3) (x₁ : Type u_4) [inst_scmdb0 : CommRing.{u_3} x₀]
  [inst_scmdb1 : Field.{u_4} x₁]
  [inst_scmdb2 :
    @Algebra.{u_3, u_4} x₀ x₁ (@CommRing.toCommSemiring.{u_3} x₀ inst_scmdb0)
      (@DivisionSemiring.toSemiring.{u_4} x₁
        (@Semifield.toDivisionSemiring.{u_4} x₁ (@Field.toSemifield.{u_4} x₁ inst_scmdb1)))]
  [inst_scmdb3 :
    @IsFractionRing.{u_3, u_4} x₀ (@CommRing.toCommSemiring.{u_3} x₀ inst_scmdb0) x₁
      (@Semifield.toCommSemiring.{u_4} x₁ (@Field.toSemifield.{u_4} x₁ inst_scmdb1)) inst_scmdb2] :
  @Eq.{u_4 + 1}
    (@MonoidHom.{u_4, u_4}
      (@Units.{u_4} x₁
        (@Semiring.toMonoid.{u_4} x₁
          (@DivisionSemiring.toSemiring.{u_4} x₁
            (@Semifield.toDivisionSemiring.{u_4} x₁ (@Field.toSemifield.{u_4} x₁ inst_scmdb1)))))
      (@Units.{u_4}
        (@FractionalIdeal.{u_3, u_4} x₀ inst_scmdb0
          (@nonZeroDivisors.{u_3} x₀
            (@Semiring.toMonoidWithZero.{u_3} x₀
              (@CommSemiring.toSemiring.{u_3} x₀ (@CommRing.toCommSemiring.{u_3} x₀ inst_scmdb0))))
          x₁ (@Field.toCommRing.{u_4} x₁ inst_scmdb1) inst_scmdb2)
        (@Semiring.toMonoid.{u_4}
          (@FractionalIdeal.{u_3, u_4} x₀ inst_scmdb0
            (@nonZeroDivisors.{u_3} x₀
              (@Semiring.toMonoidWithZero.{u_3} x₀
                (@CommSemiring.toSemiring.{u_3} x₀
                  (@CommRing.toCommSemiring.{u_3} x₀ inst_scmdb0))))
            x₁ (@Field.toCommRing.{u_4} x₁ inst_scmdb1) inst_scmdb2)
          (@CommSemiring.toSemiring.{u_4}
            (@FractionalIdeal.{u_3, u_4} x₀ inst_scmdb0
              (@nonZeroDivisors.{u_3} x₀
                (@Semiring.toMonoidWithZero.{u_3} x₀
                  (@CommSemiring.toSemiring.{u_3} x₀
                    (@CommRing.toCommSemiring.{u_3} x₀ inst_scmdb0))))
              x₁ (@Field.toCommRing.{u_4} x₁ inst_scmdb1) inst_scmdb2)
            (@FractionalIdeal.commSemiring.{u_3, u_4} x₀ inst_scmdb0
              (@nonZeroDivisors.{u_3} x₀
                (@Semiring.toMonoidWithZero.{u_3} x₀
                  (@CommSemiring.toSemiring.{u_3} x₀
                    (@CommRing.toCommSemiring.{u_3} x₀ inst_scmdb0))))
              x₁ (@Field.toCommRing.{u_4} x₁ inst_scmdb1) inst_scmdb2))))
      (@MulOneClass.toMulOne.{u_4}
        (@Units.{u_4} x₁
          (@Semiring.toMonoid.{u_4} x₁
            (@DivisionSemiring.toSemiring.{u_4} x₁
              (@Semifield.toDivisionSemiring.{u_4} x₁ (@Field.toSemifield.{u_4} x₁ inst_scmdb1)))))
        (@Units.instMulOne
…[truncated]
```

## c=455774 RingQuot.preLiftAlgHom_def  [theorem; Mathlib.Algebra.RingQuot]  L6 inaccessible n=5281 spans=453/75
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
(x₀ : Type u_1) [inst_scmdb0 : CommSemiring.{u_1} x₀]
  {x₁ : Type u_2} [inst_scmdb1 : Semiring.{u_2} x₁]
  [inst_scmdb2 : @Algebra.{u_1, u_2} x₀ x₁ inst_scmdb0 inst_scmdb1] {x₂ : Type u_3}
  [inst_scmdb3 : Semiring.{u_3} x₂]
  [inst_scmdb4 : @Algebra.{u_1, u_3} x₀ x₂ inst_scmdb0 inst_scmdb3] {x₃ : x₁ → x₁ → Prop}
  {x₄ :
    @AlgHom.{u_1, u_2, u_3} x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb3 inst_scmdb2 inst_scmdb4}
  (h₀ :
    ∀ ⦃x₅ x₆ : x₁⦄,
      x₃ x₅ x₆ →
        @Eq.{u_3 + 1} x₂
          (@DFunLike.coe.{max (u_2 + 1) (u_3 + 1), u_2 + 1, u_3 + 1}
            (@AlgHom.{u_1, u_2, u_3} x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb3 inst_scmdb2
              inst_scmdb4)
            x₁ (fun (x_scmdb0 : x₁) ↦ x₂)
            (@AlgHom.funLike.{u_1, u_2, u_3} x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb3
              inst_scmdb2 inst_scmdb4)
            x₄ x₅)
          (@DFunLike.coe.{max (u_2 + 1) (u_3 + 1), u_2 + 1, u_3 + 1}
            (@AlgHom.{u_1, u_2, u_3} x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb3 inst_scmdb2
              inst_scmdb4)
            x₁ (fun (x_scmdb0 : x₁) ↦ x₂)
            (@AlgHom.funLike.{u_1, u_2, u_3} x₀ x₁ x₂ inst_scmdb0 inst_scmdb1 inst_scmdb3
              inst_scmdb2 inst_scmdb4)
            x₄ x₆)) :
  @Eq.{max (u_2 + 1) (u_3 + 1)}
    (@AlgHom.{u_1, u_2, u_3} x₀ (@RingQuot.{u_2} x₁ inst_scmdb1 x₃) x₂ inst_scmdb0
      (@RingQuot.instSemiring.{u_2} x₁ inst_scmdb1 x₃) inst_scmdb3
      (@RingQuot.instAlgebra.{u_2, u_1} x₁ inst_scmdb1 x₀ inst_scmdb0 inst_scmdb2 x₃) inst_scmdb4)
    (@RingQuot.preLiftAlgHom.{u_1, u_2, u_3} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2 x₂
      inst_scmdb3 inst_scmdb4 x₃ x₄ h₀)
    (@AlgHom.mk.{u_1, u_2, u_3} x₀ (@RingQuot.{u_2} x₁ inst_scmdb1 x₃) x₂ inst_scmdb0
      (@RingQuot.instSemiring.{u_2} x₁ inst_scmdb1 x₃) inst_scmdb3
      (@RingQuot.instAlgebra.{u_2, u_1} x₁ inst_scmdb1 x₀ inst_scmdb0 inst_scmdb2 x₃) inst_scmdb4
      (@RingHom.mk.{u_2, u_3} (@RingQuot.{u_2} x₁ inst_scmdb1 x₃) x₂
        (@Semiring.toNonAssocSemiring.{u_2} (@RingQuot.{u_2} x₁ inst_scmdb1 x₃)
          (@RingQuot.instSemiring.{u_2} x₁ inst_scmdb1 x₃))
        (@Semiring.toNonAssocSemiring.{u_3} x₂ inst_scmdb3)
        (@MonoidHom.mk.{u_2, u_3} (@RingQuot.{u_2} x₁ inst_scmdb1 x₃) x₂
          (@MulOneClass.toMulOne.{u_2} (@RingQuot.{u_2} x₁ inst_scmdb1 x₃)
            (@MulZeroOneClass.toMulOneClass.{u_2} (@RingQuot.{u_2} x₁ inst_scmdb1 x₃)
              (@NonAssocSemiring.toMulZeroOneClass.{u_2} (@RingQuot.{u_2} x₁ ins
…[truncated]
```

## c=334459 Mathlib.Meta.FunProp.TheoremForm.noConfusionType  [def; Mathlib.Tactic.FunProp.Theorems]  L6 inaccessible n=69 spans=6/1
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
(x₀ : Sort v✝)
  (x₁ x₂ : Mathlib.Meta.FunProp.TheoremForm) : Sort v✝
```

## c=410725 Orientation.rightAngleRotation_def  [theorem; Mathlib.Analysis.InnerProductSpace.TwoDim]  L6 inaccessible n=6233 spans=425/187
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Type u_2} [inst_scmdb0 : NormedAddCommGroup.{u_2} x₀]
  [inst_scmdb1 :
    @InnerProductSpace.{0, u_2} Real x₀ Real.instRCLike
      (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0)]
  [inst_scmdb2 :
    Fact
      (@Eq.{1} Nat
        (@Module.finrank.{0, u_2} Real x₀ Real.semiring
          (@AddCommGroup.toAddCommMonoid.{u_2} x₀
            (@NormedAddCommGroup.toAddCommGroup.{u_2} x₀ inst_scmdb0))
          (@NormedSpace.toModule.{0, u_2} Real x₀ Real.normedField
            (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0)
            (@InnerProductSpace.toNormedSpace.{0, u_2} Real x₀ Real.instRCLike
              (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0) inst_scmdb1)))
        (@OfNat.ofNat.{0} Nat (nat_lit 2) (instOfNatNat (nat_lit 2))))]
  (x₁ :
    @Orientation.{0, u_2, 0} Real Real.instCommSemiring Real.partialOrder
      Real.instIsStrictOrderedRing x₀
      (@AddCommGroup.toAddCommMonoid.{u_2} x₀
        (@NormedAddCommGroup.toAddCommGroup.{u_2} x₀ inst_scmdb0))
      (@NormedSpace.toModule.{0, u_2} Real x₀ Real.normedField
        (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0)
        (@InnerProductSpace.toNormedSpace.{0, u_2} Real x₀ Real.instRCLike
          (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0) inst_scmdb1))
      (Fin (@OfNat.ofNat.{0} Nat (nat_lit 2) (instOfNatNat (nat_lit 2))))) :
  @Eq.{u_2 + 1}
    (@LinearIsometryEquiv.{0, 0, u_2, u_2} Real Real Real.semiring Real.semiring
      (@RingHom.id.{0} Real (@Semiring.toNonAssocSemiring.{0} Real Real.semiring))
      (@RingHom.id.{0} Real (@Semiring.toNonAssocSemiring.{0} Real Real.semiring))
      (@RingHomInvPair.ids.{0} Real Real.semiring) (@RingHomInvPair.ids.{0} Real Real.semiring) x₀
      x₀ (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0)
      (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0)
      (@NormedSpace.toModule.{0, u_2} Real x₀ Real.normedField
        (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0)
        (@InnerProductSpace.toNormedSpace.{0, u_2} Real x₀ Real.instRCLike
          (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0) inst_scmdb1))
      (@NormedSpace.toModule.{0, u_2} Real x₀ Real.normedField
        (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₀ inst_scmdb0)
        (@InnerProductSpace.toNormedSpace.{0, u_2} Real x₀ Real.instRCLike
          (@NormedAddCommG
…[truncated]
```

## c=476283 SignType.noConfusionType  [def; Mathlib.Data.Sign.Defs]  L6 inaccessible n=43 spans=6/1
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
(x₀ : Sort v✝) (x₁ x₂ : SignType) : Sort v✝
```

## c=430912 ProbabilityTheory.Kernel.condKernel_def  [theorem; Mathlib.Probability.Kernel.Disintegration.StandardBorel]  L6 inaccessible n=2887 spans=262/47
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Type u_5} {x₁ : Type u_6}
  {x₂ : Type u_7} {x₃ : MeasurableSpace.{u_5} x₀} {x₄ : MeasurableSpace.{u_6} x₁}
  {x₅ : MeasurableSpace.{u_7} x₂} [inst_scmdb0 : @StandardBorelSpace.{u_7} x₂ x₅]
  [inst_scmdb1 : Nonempty.{u_7 + 1} x₂]
  [h₀ : @MeasurableSpace.CountableOrCountablyGenerated.{u_5, u_6} x₀ x₁ x₄]
  (x₆ :
    @ProbabilityTheory.Kernel.{u_5, max u_7 u_6} x₀ (Prod.{u_6, u_7} x₁ x₂) x₃
      (@Prod.instMeasurableSpace.{u_6, u_7} x₁ x₂ x₄ x₅))
  [inst_scmdb2 :
    @ProbabilityTheory.IsFiniteKernel.{u_5, max u_6 u_7} x₀ (Prod.{u_6, u_7} x₁ x₂) x₃
      (@Prod.instMeasurableSpace.{u_6, u_7} x₁ x₂ x₄ x₅) x₆] :
  @Eq.{max ((max u_6 u_5) + 1) (u_7 + 1)}
    (@ProbabilityTheory.Kernel.{max u_6 u_5, u_7} (Prod.{u_5, u_6} x₀ x₁) x₂
      (@Prod.instMeasurableSpace.{u_5, u_6} x₀ x₁ x₃ x₄) x₅)
    (@ProbabilityTheory.Kernel.condKernel.{u_5, u_6, u_7} x₀ x₁ x₂ x₃ x₄ x₅ inst_scmdb0 inst_scmdb1
      h₀ x₆ inst_scmdb2)
    (@dite.{max (max (u_5 + 1) (u_6 + 1)) (u_7 + 1)}
      (@ProbabilityTheory.Kernel.{max u_6 u_5, u_7} (Prod.{u_5, u_6} x₀ x₁) x₂
        (@Prod.instMeasurableSpace.{u_5, u_6} x₀ x₁ x₃ x₄) x₅)
      (Countable.{u_5 + 1} x₀) (Classical.propDecidable (Countable.{u_5 + 1} x₀))
      (fun (h₁ : Countable.{u_5 + 1} x₀) ↦
        @ProbabilityTheory.Kernel.condKernelCountable.{u_5, u_6, u_7} x₀ x₁ x₂ x₃ x₄ x₅ h₁
          (fun (x₇ : x₀) ↦
            @MeasureTheory.Measure.condKernel.{u_6, u_7} x₁ x₂ x₄ x₅ inst_scmdb0 inst_scmdb1
              (@DFunLike.coe.{max (max (u_5 + 1) (u_6 + 1)) (u_7 + 1), u_5 + 1,
                    max (u_6 + 1) (u_7 + 1)}
                (@ProbabilityTheory.Kernel.{u_5, max u_7 u_6} x₀ (Prod.{u_6, u_7} x₁ x₂) x₃
                  (@Prod.instMeasurableSpace.{u_6, u_7} x₁ x₂ x₄ x₅))
                x₀
                (fun (x_scmdb0 : x₀) ↦
                  @MeasureTheory.Measure.{max u_6 u_7} (Prod.{u_6, u_7} x₁ x₂)
                    (@Prod.instMeasurableSpace.{u_6, u_7} x₁ x₂ x₄ x₅))
                (@ProbabilityTheory.Kernel.instFunLike.{u_5, max u_6 u_7} x₀ (Prod.{u_6, u_7} x₁ x₂)
                  x₃ (@Prod.instMeasurableSpace.{u_6, u_7} x₁ x₂ x₄ x₅))
                x₆ x₇)
              (@ProbabilityTheory.Kernel.definition._proof_2✝.{u_6, u_7, u_5} x₀ x₁ x₂ x₃ x₄ x₅ x₆
                inst_scmdb2 x₇))
          fun (x₈ x₉ : x₀)
            (h₂ :
              @Membership.mem.{u_5, u_5} x₀ (Set.{u_5} x₀) (@Set.instMembership.{u_5} x₀)
                (@measurableAtom.{u_5} x₀ x₃ x₉) x₈) ↦
          @ProbabilityThe
…[truncated]
```

## c=651082 _private.Mathlib.Data.Real.Basic.0.Real.mul_def  [theorem; Mathlib.Data.Real.Basic]  L6 inaccessible n=1841 spans=133/95
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'inaccessible'], [6, 'inaccessible']]
```
(x₀ x₁ : Real) :
  @Eq.{1} Real (Real.mul x₀ x₁)
    (Real.definition.match_1✝.{1} (fun (x₂ x₃ : Real) ↦ Real) x₀ x₁
      fun
        (x₄ x₅ :
          @CauSeq.Completion.Cauchy.{0, 0} Rat Rat.instField Rat.linearOrder
            Rat.instIsStrictOrderedRing Rat (@DivisionRing.toRing.{0} Rat Rat.instDivisionRing)
            (@abs.{0} Rat Rat.instLattice Rat.addGroup) Real.equivCauchy._proof_1) ↦
      {
        cauchy :=
          @HMul.hMul.{0, 0, 0}
            (@CauSeq.Completion.Cauchy.{0, 0} Rat Rat.instField Rat.linearOrder
              Rat.instIsStrictOrderedRing Rat (@DivisionRing.toRing.{0} Rat Rat.instDivisionRing)
              (@abs.{0} Rat Rat.instLattice Rat.addGroup) Real.equivCauchy._proof_1)
            (@CauSeq.Completion.Cauchy.{0, 0} Rat Rat.instField Rat.linearOrder
              Rat.instIsStrictOrderedRing Rat (@DivisionRing.toRing.{0} Rat Rat.instDivisionRing)
              (@abs.{0} Rat Rat.instLattice Rat.addGroup) Real.equivCauchy._proof_1)
            (@CauSeq.Completion.Cauchy.{0, 0} Rat Rat.instField Rat.linearOrder
              Rat.instIsStrictOrderedRing Rat (@DivisionRing.toRing.{0} Rat Rat.instDivisionRing)
              (@abs.{0} Rat Rat.instLattice Rat.addGroup) Real.equivCauchy._proof_1)
            (@instHMul.{0}
              (@CauSeq.Completion.Cauchy.{0, 0} Rat Rat.instField Rat.linearOrder
                Rat.instIsStrictOrderedRing Rat (@DivisionRing.toRing.{0} Rat Rat.instDivisionRing)
                (@abs.{0} Rat Rat.instLattice Rat.addGroup) Real.equivCauchy._proof_1)
              (@CauSeq.Completion.instMulCauchy.{0, 0} Rat Rat.instField Rat.linearOrder
                Rat.instIsStrictOrderedRing Rat (@DivisionRing.toRing.{0} Rat Rat.instDivisionRing)
                (@abs.{0} Rat Rat.instLattice Rat.addGroup) Real.equivCauchy._proof_1))
            x₄ x₅ })
```

## c=537074 Tactic.ComputeAsymptotics.UnitMonomial.Sign.noConfusion  [def; Mathlib.Tactic.ComputeAsymptotics.Multiseries.Monomial.Predicates]  L6 inaccessible n=215 spans=16/4
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Sort v✝}
  {x₁ x₂ : Tactic.ComputeAsymptotics.UnitMonomial.Sign}
  (h₀ : @Eq.{1} Tactic.ComputeAsymptotics.UnitMonomial.Sign x₁ x₂) :
  Tactic.ComputeAsymptotics.UnitMonomial.Sign.noConfusionType.{v✝} x₀ x₁ x₂
```

## c=537834 TensorAlgebra.ι_def  [theorem; Mathlib.LinearAlgebra.TensorAlgebra.Basic]  L6 inaccessible n=4590 spans=357/68
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
(x₀ : Type u_3) [inst_scmdb0 : CommSemiring.{u_3} x₀] {x₁ : Type u_4}
  [inst_scmdb1 : AddCommMonoid.{u_4} x₁]
  [inst_scmdb2 :
    @Module.{u_3, u_4} x₀ x₁ (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0) inst_scmdb1] :
  @Eq.{max (u_4 + 1) ((max u_4 u_3) + 1)}
    (@LinearMap.{u_3, u_3, u_4, max u_4 u_3} x₀ x₀ (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0)
      (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0)
      (@RingHom.id.{u_3} x₀
        (@Semiring.toNonAssocSemiring.{u_3} x₀ (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0)))
      x₁ (@TensorAlgebra.{u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2) inst_scmdb1
      (@Semiring.toAddCommMonoid.{max u_3 u_4}
        (@TensorAlgebra.{u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2)
        (@TensorAlgebra.instSemiring.{u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2))
      inst_scmdb2
      (@Algebra.toModule.{u_3, max u_3 u_4} x₀
        (@TensorAlgebra.{u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2) inst_scmdb0
        (@TensorAlgebra.instSemiring.{u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2)
        (@TensorAlgebra.instAlgebra.{u_3, u_3, u_4} x₀ x₀ x₁ inst_scmdb0 inst_scmdb1 inst_scmdb0
          (@Algebra.id.{u_3} x₀ inst_scmdb0) inst_scmdb2 inst_scmdb2
          (@IsScalarTower.left.{u_3, u_4} x₀ x₁
            (@Semiring.toMonoid.{u_3} x₀ (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0))
            (@DistribMulAction.toMulAction.{u_3, u_4} x₀ x₁
              (@Semiring.toMonoid.{u_3} x₀ (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0))
              (@AddCommMonoid.toAddMonoid.{u_4} x₁ inst_scmdb1)
              (@Module.toDistribMulAction.{u_3, u_4} x₀ x₁
                (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0) inst_scmdb1 inst_scmdb2))))))
    (@TensorAlgebra.ι.{u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2)
    (@LinearMap.mk.{u_3, u_3, u_4, max u_3 u_4} x₀ x₀
      (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0)
      (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0)
      (@RingHom.id.{u_3} x₀
        (@Semiring.toNonAssocSemiring.{u_3} x₀ (@CommSemiring.toSemiring.{u_3} x₀ inst_scmdb0)))
      x₁ (@TensorAlgebra.{u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2) inst_scmdb1
      (@Semiring.toAddCommMonoid.{max u_3 u_4}
        (@TensorAlgebra.{u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2)
        (@TensorAlgebra.instSemiring.{u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2))
      inst_scmdb2
      (@Algebra.toModule.{u_3, max u_3 u_4} 
…[truncated]
```

## c=547229 Turing.PartrecToTM2.Γ'.noConfusion  [def; Mathlib.Computability.TuringMachine.ToPartrec]  L6 inaccessible n=148 spans=16/4
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Sort v✝} {x₁ x₂ : Turing.PartrecToTM2.Γ'}
  (h₀ : @Eq.{1} Turing.PartrecToTM2.Γ' x₁ x₂) : Turing.PartrecToTM2.Γ'.noConfusionType.{v✝} x₀ x₁ x₂
```

## c=430837 ProbabilityTheory.Kernel.compProd_def  [theorem; Mathlib.Probability.Kernel.Composition.CompProd]  L6 inaccessible n=6941 spans=611/139
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Type u_4} {x₁ : Type u_5}
  {x₂ : Type u_6} {x₃ : MeasurableSpace.{u_4} x₀} {x₄ : MeasurableSpace.{u_5} x₁}
  {x₅ : MeasurableSpace.{u_6} x₂} (x₆ : @ProbabilityTheory.Kernel.{u_4, u_5} x₀ x₁ x₃ x₄)
  (x₇ :
    @ProbabilityTheory.Kernel.{max u_5 u_4, u_6} (Prod.{u_4, u_5} x₀ x₁) x₂
      (@Prod.instMeasurableSpace.{u_4, u_5} x₀ x₁ x₃ x₄) x₅) :
  @Eq.{max (u_4 + 1) ((max u_6 u_5) + 1)}
    (@ProbabilityTheory.Kernel.{u_4, max u_6 u_5} x₀ (Prod.{u_5, u_6} x₁ x₂) x₃
      (@Prod.instMeasurableSpace.{u_5, u_6} x₁ x₂ x₄ x₅))
    (@ProbabilityTheory.Kernel.compProd.{u_4, u_5, u_6} x₀ x₁ x₂ x₃ x₄ x₅ x₆ x₇)
    (@ProbabilityTheory.Kernel.comp.{u_4, u_4, max u_5 u_6} x₀ (Prod.{u_4, u_4} x₀ x₀)
      (Prod.{u_5, u_6} x₁ x₂) x₃ (@Prod.instMeasurableSpace.{u_4, u_4} x₀ x₀ x₃ x₃)
      (@Prod.instMeasurableSpace.{u_5, u_6} x₁ x₂ x₄ x₅)
      (@ProbabilityTheory.Kernel.comp.{u_4, max u_5 u_4, max u_5 u_6} (Prod.{u_4, u_4} x₀ x₀)
        (Prod.{u_4, u_5} x₀ x₁) (Prod.{u_5, u_6} x₁ x₂)
        (@Prod.instMeasurableSpace.{u_4, u_4} x₀ x₀ x₃ x₃)
        (@Prod.instMeasurableSpace.{u_4, u_5} x₀ x₁ x₃ x₄)
        (@Prod.instMeasurableSpace.{u_5, u_6} x₁ x₂ x₄ x₅)
        (@ProbabilityTheory.Kernel.comp.{max u_5 u_4, max u_5 u_4, max u_5 u_6}
          (Prod.{u_4, u_5} x₀ x₁) (Prod.{u_4, u_5} x₀ (Prod.{u_5, u_5} x₁ x₁))
          (Prod.{u_5, u_6} x₁ x₂) (@Prod.instMeasurableSpace.{u_4, u_5} x₀ x₁ x₃ x₄)
          (@Prod.instMeasurableSpace.{u_4, u_5} x₀ (Prod.{u_5, u_5} x₁ x₁) x₃
            (@Prod.instMeasurableSpace.{u_5, u_5} x₁ x₁ x₄ x₄))
          (@Prod.instMeasurableSpace.{u_5, u_6} x₁ x₂ x₄ x₅)
          (@ProbabilityTheory.Kernel.comp.{max u_5 u_4, max u_4 u_5, max u_5 u_6}
            (Prod.{u_4, u_5} x₀ (Prod.{u_5, u_5} x₁ x₁))
            (Prod.{max u_4 u_5, u_5} (Prod.{u_4, u_5} x₀ x₁) x₁) (Prod.{u_5, u_6} x₁ x₂)
            (@Prod.instMeasurableSpace.{u_4, u_5} x₀ (Prod.{u_5, u_5} x₁ x₁) x₃
              (@Prod.instMeasurableSpace.{u_5, u_5} x₁ x₁ x₄ x₄))
            (@Prod.instMeasurableSpace.{max u_4 u_5, u_5} (Prod.{u_4, u_5} x₀ x₁) x₁
              (@Prod.instMeasurableSpace.{u_4, u_5} x₀ x₁ x₃ x₄) x₄)
            (@Prod.instMeasurableSpace.{u_5, u_6} x₁ x₂ x₄ x₅)
            (@ProbabilityTheory.Kernel.comp.{max u_4 u_5, max u_5 u_6, max u_5 u_6}
              (Prod.{max u_4 u_5, u_5} (Prod.{u_4, u_5} x₀ x₁) x₁) (Prod.{u_6, u_5} x₂ x₁)
              (Prod.{u_5, u_6} x₁ x₂)
              (@Prod.instMeasurableSpace.{max u_4 u_5, u_5} (Prod.{u_4, u_5} x₀ x₁
…[truncated]
```

## c=476282 SignType.noConfusion  [def; Mathlib.Data.Sign.Defs]  L6 inaccessible n=106 spans=16/4
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Sort v✝} {x₁ x₂ : SignType} (h₀ : @Eq.{1} SignType x₁ x₂) :
  SignType.noConfusionType.{v✝} x₀ x₁ x₂
```

## c=338922 Mathlib.Tactic.ITauto.AndKind.noConfusion  [def; Mathlib.Tactic.ITauto]  L6 inaccessible n=171 spans=16/4
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Sort v✝}
  {x₁ x₂ : Mathlib.Tactic.ITauto.AndKind} (h₀ : @Eq.{1} Mathlib.Tactic.ITauto.AndKind x₁ x₂) :
  Mathlib.Tactic.ITauto.AndKind.noConfusionType.{v✝} x₀ x₁ x₂
```

## c=316852 LinearMap.detAux_def  [theorem; Mathlib.LinearAlgebra.Determinant]  L6 inaccessible n=20793 spans=1383/351
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Type u_7} [inst_scmdb0 : AddCommGroup.{u_7} x₀]
  {x₁ : Type u_8} [inst_scmdb1 : DecidableEq.{u_8 + 1} x₁] [inst_scmdb2 : Fintype.{u_8} x₁]
  {x₂ : Type u_9} [inst_scmdb3 : CommRing.{u_9} x₂]
  [inst_scmdb4 :
    @Module.{u_9, u_7} x₂ x₀
      (@CommSemiring.toSemiring.{u_9} x₂ (@CommRing.toCommSemiring.{u_9} x₂ inst_scmdb3))
      (@AddCommGroup.toAddCommMonoid.{u_7} x₀ inst_scmdb0)] :
  @Eq.{max (max (u_9 + 1) (u_8 + 1)) (u_7 + 1)}
    (Trunc.{max (max (u_7 + 1) (u_9 + 1)) (u_8 + 1)}
        (@Module.Basis.{u_8, u_9, u_7} x₁ x₂ x₀
          (@CommSemiring.toSemiring.{u_9} x₂ (@CommRing.toCommSemiring.{u_9} x₂ inst_scmdb3))
          (@AddCommGroup.toAddCommMonoid.{u_7} x₀ inst_scmdb0) inst_scmdb4) →
      @MonoidHom.{u_7, u_9}
        (@LinearMap.{u_9, u_9, u_7, u_7} x₂ x₂
          (@CommSemiring.toSemiring.{u_9} x₂ (@CommRing.toCommSemiring.{u_9} x₂ inst_scmdb3))
          (@CommSemiring.toSemiring.{u_9} x₂ (@CommRing.toCommSemiring.{u_9} x₂ inst_scmdb3))
          (@RingHom.id.{u_9} x₂
            (@Semiring.toNonAssocSemiring.{u_9} x₂
              (@CommSemiring.toSemiring.{u_9} x₂ (@CommRing.toCommSemiring.{u_9} x₂ inst_scmdb3))))
          x₀ x₀ (@AddCommGroup.toAddCommMonoid.{u_7} x₀ inst_scmdb0)
          (@AddCommGroup.toAddCommMonoid.{u_7} x₀ inst_scmdb0) inst_scmdb4 inst_scmdb4)
        x₂
        (@MulOneClass.toMulOne.{u_7}
          (@LinearMap.{u_9, u_9, u_7, u_7} x₂ x₂
            (@CommSemiring.toSemiring.{u_9} x₂ (@CommRing.toCommSemiring.{u_9} x₂ inst_scmdb3))
            (@CommSemiring.toSemiring.{u_9} x₂ (@CommRing.toCommSemiring.{u_9} x₂ inst_scmdb3))
            (@RingHom.id.{u_9} x₂
              (@Semiring.toNonAssocSemiring.{u_9} x₂
                (@CommSemiring.toSemiring.{u_9} x₂
                  (@CommRing.toCommSemiring.{u_9} x₂ inst_scmdb3))))
            x₀ x₀ (@AddCommGroup.toAddCommMonoid.{u_7} x₀ inst_scmdb0)
            (@AddCommGroup.toAddCommMonoid.{u_7} x₀ inst_scmdb0) inst_scmdb4 inst_scmdb4)
          (@MulZeroOneClass.toMulOneClass.{u_7}
            (@LinearMap.{u_9, u_9, u_7, u_7} x₂ x₂
              (@CommSemiring.toSemiring.{u_9} x₂ (@CommRing.toCommSemiring.{u_9} x₂ inst_scmdb3))
              (@CommSemiring.toSemiring.{u_9} x₂ (@CommRing.toCommSemiring.{u_9} x₂ inst_scmdb3))
              (@RingHom.id.{u_9} x₂
                (@Semiring.toNonAssocSemiring.{u_9} x₂
                  (@CommSemiring.toSemiring.{u_9} x₂
                    (@CommRing.toCommSemiring.{u_9} x₂ inst_scmdb3))))
             
…[truncated]
```

## c=731994 lipschitzExtensionConstant_def  [theorem; Mathlib.Analysis.Normed.Module.FiniteDimension]  L6 inaccessible n=93623 spans=4764/2300
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'binder_info_mismatch'], [4, 'binder_info_mismatch'], [5, 'binder_info_mismatch'], [6, 'inaccessible']]
```
(x₀ : Type u_1) [inst_scmdb0 : NormedAddCommGroup.{u_1} x₀]
  [inst_scmdb1 :
    @NormedSpace.{0, u_1} Real x₀ Real.normedField
      (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_1} x₀ inst_scmdb0)]
  [inst_scmdb2 :
    @FiniteDimensional.{0, u_1} Real x₀ Real.instDivisionRing
      (@NormedAddCommGroup.toAddCommGroup.{u_1} x₀ inst_scmdb0)
      (@NormedSpace.toModule.{0, u_1} Real x₀ Real.normedField
        (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_1} x₀ inst_scmdb0) inst_scmdb1)] :
  @Eq.{1} NNReal (@lipschitzExtensionConstant.{u_1} x₀ inst_scmdb0 inst_scmdb1 inst_scmdb2)
    (have x₁ :
      @ContinuousLinearEquiv.{0, 0, u_1, u_1} Real Real
        (@DivisionSemiring.toSemiring.{0} Real
          (@Semifield.toDivisionSemiring.{0} Real
            (@Field.toSemifield.{0} Real
              (@NormedField.toField.{0} Real
                (@NontriviallyNormedField.toNormedField.{0} Real
                  (@DenselyNormedField.toNontriviallyNormedField.{0} Real
                    Real.denselyNormedField))))))
        (@DivisionSemiring.toSemiring.{0} Real
          (@Semifield.toDivisionSemiring.{0} Real
            (@Field.toSemifield.{0} Real
              (@NormedField.toField.{0} Real
                (@NontriviallyNormedField.toNormedField.{0} Real
                  (@DenselyNormedField.toNontriviallyNormedField.{0} Real
                    Real.denselyNormedField))))))
        (@RingHom.id.{0} Real
          (@Semiring.toNonAssocSemiring.{0} Real
            (@DivisionSemiring.toSemiring.{0} Real
              (@Semifield.toDivisionSemiring.{0} Real
                (@Field.toSemifield.{0} Real
                  (@NormedField.toField.{0} Real
                    (@NontriviallyNormedField.toNormedField.{0} Real
                      (@DenselyNormedField.toNontriviallyNormedField.{0} Real
                        Real.denselyNormedField))))))))
        (@RingHom.id.{0} Real
          (@Semiring.toNonAssocSemiring.{0} Real
            (@DivisionSemiring.toSemiring.{0} Real
              (@Semifield.toDivisionSemiring.{0} Real
                (@Field.toSemifield.{0} Real
                  (@NormedField.toField.{0} Real
                    (@NontriviallyNormedField.toNormedField.{0} Real
                      (@DenselyNormedField.toNontriviallyNormedField.{0} Real
                        Real.denselyNormedField))))))))
        definition._proof_1✝ definition._proof_1✝ x₀
        (@UniformSpace.toTopologicalSpace.{u_1} x₀
          (@PseudoMetricSp
…[truncated]
```

## c=341682 Mathlib.Tactic.TermCongr.CongrType.noConfusion  [def; Mathlib.Tactic.TermCongr]  L6 inaccessible n=188 spans=16/4
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
{x₀ : Sort v✝}
  {x₁ x₂ : Mathlib.Tactic.TermCongr.CongrType}
  (h₀ : @Eq.{1} Mathlib.Tactic.TermCongr.CongrType x₁ x₂) :
  Mathlib.Tactic.TermCongr.CongrType.noConfusionType.{v✝} x₀ x₁ x₂
```

## c=334334 Mathlib.Meta.FunProp.MorApplication.noConfusionType  [def; Mathlib.Tactic.FunProp.FunctionData]  L6 inaccessible n=72 spans=6/1
tries: [[0, 'inaccessible'], [1, 'inaccessible'], [2, 'inaccessible'], [3, 'inaccessible'], [4, 'inaccessible'], [5, 'inaccessible'], [6, 'inaccessible']]
```
(x₀ : Sort v✝)
  (x₁ x₂ : Mathlib.Meta.FunProp.MorApplication) : Sort v✝
```


# sig|mismatch

## c=80124 CategoryTheory.Grothendieck.map_map_fiber  [theorem; Mathlib.CategoryTheory.Grothendieck]  L6 mismatch n=124009 spans=5737/1833
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (Mathlib.Tactic.TermCongr.cHole.{max (succ u₂) (succ v₂)} (CategoryTheory.Cat.instQuiver.{v₂, u₂}.1 (#5.1 #2.1) (#4.1 #1.1)) (CategoryTheory.Cat.category.{v₂, u₂}.1.3 (#5.1 #2.1) (#4.1 #2.1) (#4.1 #1.  ≠  ([mdata _private.Mathlib.Tactic.TermCongr.0.Mathlib.Tactic.TermCongr.congrHoleForLhsKey:1 _priv
```
{x₀ : Type u}
  [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀]
  {x₁ x₂ :
    @CategoryTheory.Functor.{v, max u₂ v₂, u, max (u₂ + 1) (v₂ + 1)} x₀ inst_scmdb0
      CategoryTheory.Cat.{v₂, u₂} CategoryTheory.Cat.category.{v₂, u₂}}
  (x₃ :
    @Quiver.Hom.{max (max u u₂) v₂, max (max (max u (u₂ + 1)) v) (v₂ + 1)}
      (@CategoryTheory.Functor.{v, max u₂ v₂, u, max (u₂ + 1) (v₂ + 1)} x₀ inst_scmdb0
        CategoryTheory.Cat.{v₂, u₂} CategoryTheory.Cat.category.{v₂, u₂})
      (@CategoryTheory.CategoryStruct.toQuiver.{max (max u u₂) v₂,
            max (max (max u (u₂ + 1)) v) (v₂ + 1)}
        (@CategoryTheory.Functor.{v, max u₂ v₂, u, max (u₂ + 1) (v₂ + 1)} x₀ inst_scmdb0
          CategoryTheory.Cat.{v₂, u₂} CategoryTheory.Cat.category.{v₂, u₂})
        (@CategoryTheory.Category.toCategoryStruct.{max (max u u₂) v₂,
              max (max (max u (u₂ + 1)) v) (v₂ + 1)}
          (@CategoryTheory.Functor.{v, max u₂ v₂, u, max (u₂ + 1) (v₂ + 1)} x₀ inst_scmdb0
            CategoryTheory.Cat.{v₂, u₂} CategoryTheory.Cat.category.{v₂, u₂})
          (@CategoryTheory.Functor.category.{v, max u₂ v₂, u, max (u₂ + 1) (v₂ + 1)} x₀ inst_scmdb0
            CategoryTheory.Cat.{v₂, u₂} CategoryTheory.Cat.category.{v₂, u₂})))
      x₁ x₂)
  {x₄ x₅ : @CategoryTheory.Grothendieck.{u, v, u₂, v₂} x₀ inst_scmdb0 x₁}
  (x₆ :
    @Quiver.Hom.{max v v₂, max u u₂} (@CategoryTheory.Grothendieck.{u, v, u₂, v₂} x₀ inst_scmdb0 x₁)
      (@CategoryTheory.CategoryStruct.toQuiver.{max v v₂, max u u₂}
        (@CategoryTheory.Grothendieck.{u, v, u₂, v₂} x₀ inst_scmdb0 x₁)
        (@CategoryTheory.Category.toCategoryStruct.{max v v₂, max u u₂}
          (@CategoryTheory.Grothendieck.{u, v, u₂, v₂} x₀ inst_scmdb0 x₁)
          (@CategoryTheory.Grothendieck.instCategory.{u, v, u₂, v₂} x₀ inst_scmdb0 x₁)))
      x₄ x₅) :
  @Eq.{v₂ + 1}
    (@Quiver.Hom.{v₂, u₂}
      (@CategoryTheory.Bundled.α.{u₂, max u₂ (v₂ + 1)} CategoryTheory.Category.{v₂, u₂}
        (@CategoryTheory.Functor.obj.{v, max u₂ v₂, u, max (u₂ + 1) (v₂ + 1)} x₀ inst_scmdb0
          CategoryTheory.Cat.{v₂, u₂} CategoryTheory.Cat.category.{v₂, u₂} x₂
          (@CategoryTheory.Grothendieck.base.{u, v, u₂, v₂} x₀ inst_scmdb0 x₂
            (@CategoryTheory.Grothendieck.mk.{u, v, u₂, v₂} x₀ inst_scmdb0 x₂
              (@CategoryTheory.Grothendieck.base.{u, v, u₂, v₂} x₀ inst_scmdb0 x₁ x₅)
              (@CategoryTheory.Functor.obj.{v₂, v₂, u₂, u₂}
                (@CategoryTheory.Bundled.α.{u₂, max u₂ (v₂ + 1)} CategoryTheory
…[truncated]
```

## c=326026 List.lookup_cons  [theorem; Init.Data.List.Basic]  L6 mismatch n=536 spans=76/17
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u} {x₁ : Type u_1} {x₂ : x₁}
  {x₃ : List.{max u_1 u} (Prod.{u, u_1} x₀ x₁)} {x₄ : x₀} [inst_scmdb0 : BEq.{u} x₀] {x₅ : x₀} :
  @Eq.{u_1 + 1} (Option.{u_1} x₁)
    (@List.lookup.{u, u_1} x₀ x₁ inst_scmdb0 x₄
      (@List.cons.{max u_1 u} (Prod.{u, u_1} x₀ x₁) (@Prod.mk.{u, u_1} x₀ x₁ x₅ x₂) x₃))
    (List.filter.match_1.{u_1 + 1} (fun (x₆ : Bool) ↦ Option.{u_1} x₁)
      (@BEq.beq.{u} x₀ inst_scmdb0 x₄ x₅) (fun (x₇ : Unit) ↦ @Option.some.{u_1} x₁ x₂)
      fun (x₈ : Unit) ↦ @List.lookup.{u, u_1} x₀ x₁ inst_scmdb0 x₄ x₃)
```


# sig|too_long

## c=140023 CochainComplex.mappingCone.rotateHomotopyEquiv_comm₂_assoc  [theorem; Mathlib.Algebra.Homology.HomotopyCategory.Pretriangulated]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 298882 characters, over maxRenderChars = 262144
```

```

## c=62348 CategoryTheory.Bicategory.Prod.fst_mapId_hom  [theorem; Mathlib.CategoryTheory.Bicategory.Product]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 513890 characters, over maxRenderChars = 262144
```

```

## c=539791 TopCat.GlueData.ofOpenSubsets_toGlueData_f  [theorem; Mathlib.Topology.Gluing]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 4509625 characters, over maxRenderChars = 262144
```

```

## c=62350 CategoryTheory.Bicategory.Prod.fst_map₂  [theorem; Mathlib.CategoryTheory.Bicategory.Product]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 268552 characters, over maxRenderChars = 262144
```

```

## c=112563 CategoryTheory.PreOneHypercover.cylinder_p₁  [theorem; Mathlib.CategoryTheory.Sites.Hypercover.Homotopy]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 515413 characters, over maxRenderChars = 262144
```

```

## c=708971 commHopfAlgCatEquivCogrpCommAlgCat_counitIso_hom_app  [theorem; Mathlib.Algebra.Category.CommHopfAlgCat]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 763654 characters, over maxRenderChars = 262144
```

```

## c=677868 _private.Mathlib.RingTheory.Extension.Cotangent.Basis.0.Algebra.Generators.PresentationOfFreeCotangent.Aux.tensorCotangentEquiv  [def; Mathlib.RingTheory.Extension.Cotangent.Basis]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 1518671 characters, over maxRenderChars = 262144
```

```

## c=30157 AlgebraicGeometry.LocallyRingedSpace.toΓSpecSheafedSpace_hom_c_app  [theorem; Mathlib.AlgebraicGeometry.GammaSpecAdjunction]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 2279520 characters, over maxRenderChars = 262144
```

```

## c=717916 groupHomology.chainsMap_f_1_comp_chainsIso₁_apply  [theorem; Mathlib.RepresentationTheory.Homological.GroupHomology.Functoriality]  L6 too_long n=0 spans=0/0
tries: [[0, 'binder_info_mismatch'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'binder_info_mismatch'], [4, 'binder_info_mismatch'], [5, 'binder_info_mismatch'], [6, 'too_long']]
err: 517435 characters, over maxRenderChars = 262144
```

```

## c=62364 CategoryTheory.Bicategory.Prod.sectL_mapId_hom  [theorem; Mathlib.CategoryTheory.Bicategory.Product]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 783985 characters, over maxRenderChars = 262144
```

```

## c=116841 CategoryTheory.Pseudofunctor.Grothendieck.categoryStruct_comp_fiber  [theorem; Mathlib.CategoryTheory.Bicategory.Grothendieck]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 673743 characters, over maxRenderChars = 262144
```

```

## c=154834 ContinuousCohomology.cocycles₀Iso  [def; Mathlib.RepresentationTheory.Homological.ContCohomology.LowDegree]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 970735 characters, over maxRenderChars = 262144
```

```

## c=126520 CategoryTheory.Sum.associativityFunctorEquivNaturalityFunctorIso_hom_app_snd_snd  [theorem; Mathlib.CategoryTheory.Sums.Products]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 291926 characters, over maxRenderChars = 262144
```

```

## c=62396 CategoryTheory.Bicategory.Prod.snd_mapComp_inv  [theorem; Mathlib.CategoryTheory.Bicategory.Product]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 715452 characters, over maxRenderChars = 262144
```

```

## c=36137 AlgebraicGeometry.morphismRestrictRestrictBasicOpen  [def; Mathlib.AlgebraicGeometry.Restrict]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 4963134 characters, over maxRenderChars = 262144
```

```

## c=150014 Condensed.isoFinYoneda_inv_app_hom_apply  [theorem; Mathlib.Condensed.Discrete.Colimit]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'binder_info_mismatch'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 1053093 characters, over maxRenderChars = 262144
```

```

## c=81333 CategoryTheory.GrothendieckTopology.pseudofunctorOver_mapComp_inv_toNatTrans_app_hom_app  [theorem; Mathlib.CategoryTheory.Sites.PseudofunctorSheafOver]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 395913 characters, over maxRenderChars = 262144
```

```

## c=33813 AlgebraicGeometry.Scheme.coprodPresheafObjIso_hom_fst_assoc  [theorem; Mathlib.AlgebraicGeometry.Limits]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 6729471 characters, over maxRenderChars = 262144
```

```

## c=717922 groupHomology.chainsMap_f_3_comp_chainsIso₃_apply  [theorem; Mathlib.RepresentationTheory.Homological.GroupHomology.Functoriality]  L6 too_long n=0 spans=0/0
tries: [[0, 'binder_info_mismatch'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'binder_info_mismatch'], [4, 'binder_info_mismatch'], [5, 'binder_info_mismatch'], [6, 'too_long']]
err: 521647 characters, over maxRenderChars = 262144
```

```

## c=718155 groupHomology.isoCycles₂_hom_comp_i_apply  [theorem; Mathlib.RepresentationTheory.Homological.GroupHomology.LowDegree]  L6 too_long n=0 spans=0/0
tries: [[0, 'binder_info_mismatch'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'binder_info_mismatch'], [4, 'binder_info_mismatch'], [5, 'binder_info_mismatch'], [6, 'too_long']]
err: 293521 characters, over maxRenderChars = 262144
```

```

## c=116346 CategoryTheory.Pseudofunctor.CoGrothendieck.map_map_fiber  [theorem; Mathlib.CategoryTheory.Bicategory.Grothendieck]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 2048478 characters, over maxRenderChars = 262144
```

```

## c=61979 CategoryTheory.Bicategory.InducedBicategory.forget_mapId_inv  [theorem; Mathlib.CategoryTheory.Bicategory.InducedBicategory]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 422236 characters, over maxRenderChars = 262144
```

```

## c=458311 SSet.OneTruncation₂.ofNerve₂.natIso_inv_app_map  [theorem; Mathlib.AlgebraicTopology.SimplicialSet.HomotopyCat]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 568668 characters, over maxRenderChars = 262144
```

```

## c=112698 CategoryTheory.PreOneHypercover.isoMk_inv_h₁  [theorem; Mathlib.CategoryTheory.Sites.Hypercover.One]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 2421541 characters, over maxRenderChars = 262144
```

```

## c=116460 CategoryTheory.Pseudofunctor.DescentData.ofObj_hom  [theorem; Mathlib.CategoryTheory.Sites.Descent.DescentData]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 928415 characters, over maxRenderChars = 262144
```

```


# stmt|alpha

## c=383648 MvPowerSeries.trunc'_C_mul  [theorem; Mathlib.RingTheory.MvPowerSeries.Trunc]  L0 alpha n=237 spans=42/12
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [DecidableEq x₀]
  [CommSemiring x₁] (x₂ : x₀ →₀ ℕ) (x₃ : x₁) (x₄ : MvPowerSeries x₀ x₁) :
  (MvPowerSeries.trunc' x₁ x₂) (MvPowerSeries.C x₃ * x₄) =
    MvPolynomial.C x₃ * (MvPowerSeries.trunc' x₁ x₂) x₄
```

## c=476455 SimpleGraph.Coloring.mem_colorClass  [theorem; Mathlib.Combinatorics.SimpleGraph.Coloring.Vertex]  L0 alpha n=147 spans=23/4
tries: [[0, 'alpha']]
```
{x₀ : Type u} {x₁ : SimpleGraph x₀} {x₂ : Type u_2}
  (x₃ : SimpleGraph.Coloring x₁ x₂) (x₄ : x₀) : x₄ ∈ SimpleGraph.Coloring.colorClass x₃ (x₃ x₄)
```

## c=456783 RootPairing.RootPositiveForm.form_apply_root_ne_zero  [theorem; Mathlib.LinearAlgebra.RootSystem.RootPositive]  L0 alpha n=452 spans=76/16
tries: [[0, 'alpha']]
```
{x₀ : Type u_1}
  {x₁ : Type u_2} {x₂ : Type u_3} {x₃ : Type u_4} {x₄ : Type u_5} [CommRing x₂] [LinearOrder x₂]
  [CommRing x₁] [Algebra x₂ x₁] [AddCommGroup x₃] [Module x₁ x₃] [AddCommGroup x₄] [Module x₁ x₄]
  {x₅ : RootPairing x₀ x₁ x₃ x₄} [RootPairing.IsValuedIn x₅ x₂]
  (x₆ : RootPairing.RootPositiveForm x₂ x₅) [FaithfulSMul x₂ x₁] (x₇ : x₀) :
  ((RootPairing.RootPositiveForm.form x₆) ((RootPairing.root x₅) x₇)) ((RootPairing.root x₅) x₇) ≠ 0
```

## c=735831 mul_le_of_forall_lt  [theorem; Mathlib.Algebra.Order.Group.DenselyOrdered]  L0 alpha n=185 spans=43/10
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [CommGroup x₀] [LinearOrder x₀] [MulLeftMono x₀]
  [DenselyOrdered x₀] {x₁ x₂ x₃ : x₀}
  (h₀ : ∀ (x₄ : x₀), x₄ < x₁ → ∀ (x₅ : x₀), x₅ < x₂ → x₄ * x₅ ≤ x₃) : x₁ * x₂ ≤ x₃
```

## c=557331 UpperHalfPlane.im_ne_zero  [theorem; Mathlib.Analysis.Complex.UpperHalfPlane.Basic]  L0 alpha n=35 spans=7/3
tries: [[0, 'alpha']]
```
(x₀ : ℍ) : UpperHalfPlane.im x₀ ≠ 0
```

## c=369472 ModuleCat.hasProjectiveDimensionLE_of_semiLinearEquiv  [theorem; Mathlib.Algebra.Category.ModuleCat.ProjectiveDimension]  L3 alpha n=581 spans=62/15
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : Type u} [Ring.{u} x₀]
  [Small.{v, u} x₀] {x₁ : Type u'} [Ring.{u'} x₁] [Small.{v', u'} x₁] (x₂ : RingEquiv.{u, u'} x₀ x₁)
  {x₃ : ModuleCat.{v, u} x₀} {x₄ : ModuleCat.{v', u'} x₁}
  (x₅ :
    @LinearEquiv.{u, u', v, v'} _ _ _ _ (↑x₂ : RingHom.{u, u'} x₀ x₁) _
      (RingHomInvPair.of_ringEquiv.{u, u'} x₂)
      (RingHomInvPair.of_ringEquiv.{u', u} (RingEquiv.symm.{u, u'} x₂)) (↑x₃ : Type v)
      (↑x₄ : Type v') _ _ _ _)
  (x₆ : ℕ) [CategoryTheory.HasProjectiveDimensionLE.{v, max u (v + 1)} x₃ x₆] :
  CategoryTheory.HasProjectiveDimensionLE.{v', max u' (v' + 1)} x₄ x₆
```

## c=712064 differentiableAt_of_isInvertible_fderiv  [theorem; Mathlib.Analysis.Calculus.FDeriv.Const]  L0 alpha n=303 spans=48/10
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [NontriviallyNormedField x₀]
  {x₁ : Type u_2} [AddCommGroup x₁] [Module x₀ x₁] [TopologicalSpace x₁] {x₂ : Type u_3}
  [AddCommGroup x₂] [Module x₀ x₂] [TopologicalSpace x₂] {x₃ : x₁ → x₂} {x₄ : x₁}
  (h₀ : ContinuousLinearMap.IsInvertible (fderiv x₀ x₃ x₄)) : DifferentiableAt x₀ x₃ x₄
```

## c=470554 Set.inv_mem_Ico_iff  [theorem; Mathlib.Algebra.Order.Interval.Set.Group]  L0 alpha n=135 spans=31/11
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [CommGroup x₀] [PartialOrder x₀] [IsOrderedMonoid x₀]
  {x₁ x₂ x₃ : x₀} : x₁⁻¹ ∈ Set.Ico x₂ x₃ ↔ x₁ ∈ Set.Ioc x₃⁻¹ x₂⁻¹
```

## c=155909 ContinuousLinearMap.IsPositive.conj_starProjection  [theorem; Mathlib.Analysis.InnerProductSpace.Positive]  L0 alpha n=330 spans=43/13
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  [RCLike x₀] [NormedAddCommGroup x₁] [InnerProductSpace x₀ x₁] (x₂ : Submodule x₀ x₁)
  {x₃ : x₁ →L[x₀] x₁} (h₀ : ContinuousLinearMap.IsPositive x₃)
  [Submodule.HasOrthogonalProjection x₂] :
  ContinuousLinearMap.IsPositive
    (Submodule.starProjection x₂ ∘SL x₃ ∘SL Submodule.starProjection x₂)
```

## c=535282 Sylow.not_dvd_index'  [theorem; Mathlib.GroupTheory.Sylow]  L3 alpha n=352 spans=54/17
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha']]
```
{x₀ : ℕ} {x₁ : Type u_1} [Group.{u_1} x₁] [h₀ : Fact (Nat.Prime x₀)]
  [Finite.{u_1 + 1} (Sylow.{u_1} x₀ x₁)] (x₂ : Sylow.{u_1} x₀ x₁)
  (h₁ :
    Ne.{1}
      (Subgroup.relIndex.{u_1} (↑x₂ : Subgroup.{u_1} x₁)
        (Subgroup.normalizer.{u_1} (↑x₂ : Set.{u_1} x₁)))
      (0 : ℕ)) :
  ¬Dvd.dvd.{0} x₀ (Subgroup.index.{u_1} (↑x₂ : Subgroup.{u_1} x₁))
```

## c=415374 Path.isUniformEmbedding_coe  [theorem; Mathlib.Topology.UniformSpace.Path]  L1 alpha n=120 spans=21/8
tries: [[0, 'elab_error'], [1, 'alpha']]
```
{x₀ : Type u_1} [UniformSpace x₀] {x₁ x₂ : x₀} :
  IsUniformEmbedding (α := Path x₁ x₂) (β := C(↑I, x₀)) toContinuousMap
```

## c=210853 Function.Semiconj₂.isAssociative_right  [theorem; Mathlib.Logic.Function.Conjugate]  L0 alpha n=197 spans=32/4
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : x₀ → x₁}
  {x₃ : x₀ → x₀ → x₀} {x₄ : x₁ → x₁ → x₁} [Std.Associative x₃] (h₀ : Function.Semiconj₂ x₂ x₃ x₄)
  (h₁ : Function.Surjective x₂) : Std.Associative x₄
```

## c=747379 two_mul_nat_card_alternatingGroup  [theorem; Mathlib.GroupTheory.SpecificGroups.Alternating]  L0 alpha n=128 spans=25/9
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [Fintype x₀] [DecidableEq x₀]
  [Nontrivial x₀] : 2 * Nat.card ↥(alternatingGroup x₀) = Nat.card (Equiv.Perm x₀)
```

## c=389870 Nat.log_antitone_left  [theorem; Mathlib.Data.Nat.Log]  L0 alpha n=64 spans=14/5
tries: [[0, 'alpha']]
```
{x₀ : ℕ} : AntitoneOn (fun (x₁ : ℕ) ↦ Nat.log x₁ x₀) (Set.Ioi 1)
```

## c=566658 WithLp.dist_snd_le  [theorem; Mathlib.Analysis.Normed.Lp.ProdLp]  L0 alpha n=206 spans=39/12
tries: [[0, 'alpha']]
```
{x₀ : ℝ≥0∞} {x₁ : Type u_2} {x₂ : Type u_3} [h₀ : Fact (1 ≤ x₀)]
  [PseudoMetricSpace x₁] [PseudoMetricSpace x₂] (x₃ x₄ : WithLp x₀ (x₁ × x₂)) :
  Dist.dist (WithLp.snd x₃) (WithLp.snd x₄) ≤ Dist.dist x₃ x₄
```

## c=206900 FreeAbelianGroup.zero_ne_of  [theorem; Mathlib.GroupTheory.FreeAbelianGroup]  L0 alpha n=52 spans=9/2
tries: [[0, 'alpha']]
```
{x₀ : Type u} (x₁ : x₀) : 0 ≠ FreeAbelianGroup.of x₁
```

## c=739037 one_lt_of_gt  [theorem; Mathlib.Algebra.Order.IsBotOne]  L0 alpha n=96 spans=21/5
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} {x₁ x₂ : x₀} [Preorder x₀] [One x₀] [IsBotOneClass x₀]
  (h₀ : x₁ < x₂) : 1 < x₂
```

## c=447523 Real.self_le_rpow_of_le_one  [theorem; Mathlib.Analysis.SpecialFunctions.Pow.Real]  L0 alpha n=68 spans=20/6
tries: [[0, 'alpha']]
```
{x₀ x₁ : ℝ} (h₀ : 0 ≤ x₀) (h₁ : x₀ ≤ 1) (h₂ : x₁ ≤ 1) : x₀ ≤ x₀ ^ x₁
```

## c=194358 Finset.filter_piFinset_eq_map_snocEquiv  [theorem; Mathlib.Data.Fin.Tuple.Finset]  L0 alpha n=339 spans=73/19
tries: [[0, 'alpha']]
```
{x₀ : ℕ} {x₁ : Fin (x₀ + 1) → Type u_1}
  (x₂ : (x₃ : Fin (x₀ + 1)) → Finset (x₁ x₃)) (x₄ : ((x₅ : Fin x₀) → x₁ (Fin.castSucc x₅)) → Prop)
  [DecidablePred x₄] :
  {x₆ ∈ Fintype.piFinset x₂ | x₄ (Fin.init x₆)} =
    Finset.map (Equiv.toEmbedding (Fin.snocEquiv x₁))
      (x₂ (Fin.last x₀) ×ˢ {x₈ ∈ Fintype.piFinset (Fin.init x₂) | x₄ x₈})
```

## c=368612 Module.length_pi_of_fintype  [theorem; Mathlib.RingTheory.Length]  L0 alpha n=247 spans=54/7
tries: [[0, 'alpha']]
```
(x₀ : Type u_1) [Ring x₀] :
  ∀ {x₁ : Type u_5} [x₂ : Fintype x₁] (x₃ : x₁ → Type u_6) [x₄ : (x₅ : x₁) → AddCommGroup (x₃ x₅)]
    [x₆ : (x₇ : x₁) → Module x₀ (x₃ x₇)],
    Module.length x₀ ((x₈ : x₁) → x₃ x₈) = ∑ x₉ : x₁, Module.length x₀ (x₃ x₉)
```

## c=469856 Set.image_subtype_val_Icc  [theorem; Mathlib.Order.Interval.Set.OrdConnected]  L0 alpha n=130 spans=29/8
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [Preorder x₀] {x₁ : Set x₀} [Set.OrdConnected x₁]
  (x₂ x₃ : ↑x₁) : Subtype.val '' Set.Icc x₂ x₃ = Set.Icc ↑x₂ ↑x₃
```

## c=197125 Finset.sdiff_subset_sdiff_right  [theorem; Mathlib.Data.Finset.SDiff]  L0 alpha n=106 spans=25/5
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [DecidableEq x₀] {x₁ x₂ : Finset x₀}
  (x₃ : Finset x₀) (h₀ : x₁ ⊆ x₂) : x₃ \ x₂ ⊆ x₃ \ x₁
```

## c=151208 ContDiffBump.hasCompactSupport  [theorem; Mathlib.Analysis.Calculus.BumpFunction.Basic]  L0 alpha n=165 spans=26/8
tries: [[0, 'alpha']]
```
{x₀ : Type u_1} [NormedAddCommGroup x₀] [NormedSpace ℝ x₀]
  [HasContDiffBump x₀] {x₁ : x₀} (x₂ : ContDiffBump x₁) [FiniteDimensional ℝ x₀] :
  HasCompactSupport ↑x₂
```

## c=211105 Function.Surjective.of_comp  [theorem; Mathlib.Logic.Function.Basic]  L0 alpha n=141 spans=23/3
tries: [[0, 'alpha']]
```
{x₀ : Sort u_1} {x₁ : Sort u_2} {x₂ : Sort u_3}
  {x₃ : x₀ → x₁} {x₄ : x₂ → x₀} (h₀ : Function.Surjective (x₃ ∘ x₄)) : Function.Surjective x₃
```

## c=192152 Finset.Ici_eq_cons_Ioi  [theorem; Mathlib.Order.Interval.Finset.Basic]  L0 alpha n=144 spans=21/7
tries: [[0, 'alpha']]
```
{x₀ : Type u_2} [PartialOrder x₀] [LocallyFiniteOrderTop x₀]
  (x₁ : x₀) : Finset.Ici x₁ = Finset.cons x₁ (Finset.Ioi x₁) Finset.notMem_Ioi_self
```


# stmt|alpha_aux

## c=51397 BoundingSieve.inv_selbergTerms_eq_sum_divisors_moebius_nu  [theorem; Mathlib.NumberTheory.SelbergSieve]  L1 alpha_aux n=329 spans=57/23
tries: [[0, 'elab_error'], [1, 'alpha_aux']]
```
{x₀ : BoundingSieve} {x₁ : ℕ}
  (h₀ : Squarefree x₁) (h₁ : (BoundingSieve.nu x₀) x₁ ≠ 0) :
  Eq (α := ℝ) (((BoundingSieve.selbergTerms (s := x₀)) x₁)⁻¹ : ℝ)
    (∑ x₂ ∈ Nat.divisorsAntidiagonal x₁,
        match x₂ with
        | (x₄, x₅) => HMul.hMul (α := ℝ) (β := ℝ) (↑(μ x₄) : ℝ) (((BoundingSieve.nu x₀) x₅)⁻¹ : ℝ) :
      ℝ)
```

## c=114243 CategoryTheory.Presheaf.isSeparating  [theorem; Mathlib.CategoryTheory.Generator.Presheaf]  L1 alpha_aux n=543 spans=52/14
tries: [[0, 'mismatch'], [1, 'alpha_aux']]
```
(x₀ : Type u)
  [CategoryTheory.Category.{v, u} x₀] {x₁ : Type u'} [CategoryTheory.Category.{v', u'} x₁]
  [CategoryTheory.Limits.HasCoproducts.{v, v', u'} x₁] {x₂ : Type w} {x₃ : x₂ → x₁}
  (h₀ :
    CategoryTheory.ObjectProperty.IsSeparating.{v', u'} (CategoryTheory.ObjectProperty.ofObj x₃)) :
  CategoryTheory.ObjectProperty.IsSeparating (C := CategoryTheory.Functor.{v, v', u, u'} x₀ᵒᵖ x₁)
    (CategoryTheory.ObjectProperty.ofObj fun (x₄ : x₀ × x₂) ↦
      match x₄ with
      | (x₆, x₇) => CategoryTheory.Presheaf.freeYoneda x₆ (x₃ x₇))
```

## c=118643 CategoryTheory.Sheaf.isSeparating  [theorem; Mathlib.CategoryTheory.Generator.Sheaf]  L1 alpha_aux n=650 spans=60/15
tries: [[0, 'mismatch'], [1, 'alpha_aux']]
```
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] (x₁ : CategoryTheory.GrothendieckTopology.{v, u} x₀)
  {x₂ : Type u'} [CategoryTheory.Category.{v', u'} x₂]
  [CategoryTheory.Limits.HasCoproducts.{v, v', u'} x₂]
  [CategoryTheory.HasWeakSheafify.{v, v', u, u'} x₁ x₂] {x₃ : Type w} {x₄ : x₃ → x₂}
  (h₀ :
    CategoryTheory.ObjectProperty.IsSeparating.{v', u'} (CategoryTheory.ObjectProperty.ofObj x₄)) :
  CategoryTheory.ObjectProperty.IsSeparating (C := CategoryTheory.Sheaf.{v, v', u, u'} x₁ x₂)
    (CategoryTheory.ObjectProperty.ofObj fun (x₅ : x₀ × x₃) ↦
      match x₅ with
      | (x₇, x₈) => CategoryTheory.Sheaf.freeYoneda x₁ x₇ (x₄ x₈))
```

## c=141071 Combinatorics.Line.toSubspace_isMono  [theorem; Mathlib.Combinatorics.HalesJewett]  L0 alpha_aux n=371 spans=58/10
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  {x₂ : Type u_3} {x₃ : Type u_4} {x₄ : Combinatorics.Line (x₀ → x₁) x₂}
  {x₅ : (x₂ × x₀ → x₁) → x₃} :
  Combinatorics.Subspace.IsMono x₅ (Combinatorics.Line.toSubspace x₄) ↔
    Combinatorics.Line.IsMono
      (fun (x₆ : x₂ → x₀ → x₁) ↦
        x₅ fun (x₇ : x₂ × x₀) ↦
          match x₇ with
          | (x₉, x₁₀) => x₆ x₉ x₁₀)
      x₄
```

## c=169426 DiscreteQuotient.comp_finsetClopens  [theorem; Mathlib.Topology.DiscreteQuotient]  L0 alpha_aux n=345 spans=41/14
tries: [[0, 'alpha_aux']]
```
(x₀ : Type u_2) [TopologicalSpace x₀] [CompactSpace x₀] :
  ((Set.image fun (x₁ : TopologicalSpace.Clopens x₀) ↦ TopologicalSpace.Clopens.carrier x₁) ∘
        SetLike.coe) ∘
      DiscreteQuotient.finsetClopens x₀ =
    fun (x₂ : DiscreteQuotient x₀) ↦
    match x₂ with
    | { toSetoid := x₄, isOpen_setOfPred_rel := h₀ } => Setoid.classes x₄
```

## c=170303 DividedPowerAlgebra.lift'_apply  [theorem; Mathlib.RingTheory.DividedPowerAlgebra.Init]  L0 alpha_aux n=713 spans=176/61
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_2} {x₁ : Type u_3} [CommSemiring x₀]
  [AddCommMonoid x₁] [Module x₀ x₁] {x₂ : Type u_4} [CommSemiring x₂] [Algebra x₀ x₂]
  {x₃ : ℕ × x₁ → x₂} (h₀ : ∀ (x₄ : x₁), x₃ (0, x₄) = 1)
  (h₁ : ∀ (x₅ : ℕ) (x₆ : x₀) (x₇ : x₁), x₃ (x₅, x₆ • x₇) = x₆ ^ x₅ • x₃ (x₅, x₇))
  (h₂ :
    ∀ (x₈ x₉ : ℕ) (x₁₀ : x₁),
      x₃ (x₈, x₁₀) * x₃ (x₉, x₁₀) = Nat.choose (x₈ + x₉) x₈ • x₃ (x₈ + x₉, x₁₀))
  (h₃ :
    ∀ (x₁₁ : ℕ) (x₁₂ x₁₃ : x₁),
      x₃ (x₁₁, x₁₂ + x₁₃) =
        ∑ x₁₄ ∈ Finset.HasAntidiagonal.antidiagonal x₁₁,
          match x₁₄ with
          | (x₁₆, x₁₇) => x₃ (x₁₆, x₁₂) * x₃ (x₁₇, x₁₃))
  (x₁₈ : MvPolynomial (ℕ × x₁) x₀) :
  (DividedPowerAlgebra.lift' h₀ h₁ h₂ h₃) ↑x₁₈ = (MvPolynomial.aeval x₃) x₁₈
```

## c=170304 DividedPowerAlgebra.lift'_apply_dp  [theorem; Mathlib.RingTheory.DividedPowerAlgebra.Init]  L0 alpha_aux n=718 spans=178/62
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_2} {x₁ : Type u_3} [CommSemiring x₀]
  [AddCommMonoid x₁] [Module x₀ x₁] {x₂ : Type u_4} [CommSemiring x₂] [Algebra x₀ x₂]
  {x₃ : ℕ × x₁ → x₂} (h₀ : ∀ (x₄ : x₁), x₃ (0, x₄) = 1)
  (h₁ : ∀ (x₅ : ℕ) (x₆ : x₀) (x₇ : x₁), x₃ (x₅, x₆ • x₇) = x₆ ^ x₅ • x₃ (x₅, x₇))
  (h₂ :
    ∀ (x₈ x₉ : ℕ) (x₁₀ : x₁),
      x₃ (x₈, x₁₀) * x₃ (x₉, x₁₀) = Nat.choose (x₈ + x₉) x₈ • x₃ (x₈ + x₉, x₁₀))
  (h₃ :
    ∀ (x₁₁ : ℕ) (x₁₂ x₁₃ : x₁),
      x₃ (x₁₁, x₁₂ + x₁₃) =
        ∑ x₁₄ ∈ Finset.HasAntidiagonal.antidiagonal x₁₁,
          match x₁₄ with
          | (x₁₆, x₁₇) => x₃ (x₁₆, x₁₂) * x₃ (x₁₇, x₁₃))
  (x₁₈ : ℕ) (x₁₉ : x₁) :
  (DividedPowerAlgebra.lift' h₀ h₁ h₂ h₃) (DividedPowerAlgebra.dp x₀ x₁₈ x₁₉) = x₃ (x₁₈, x₁₉)
```

## c=199363 Finsupp.image_sumElim_product_antidiagonal  [theorem; Mathlib.Data.Finsupp.Antidiagonal]  L0 alpha_aux n=437 spans=75/36
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u} [DecidableEq x₀] {x₁ : Type u_1}
  [DecidableEq x₁] {x₂ : x₀ →₀ ℕ} {x₃ : x₁ →₀ ℕ} :
  Finset.image
      (fun (x₄ : ((x₀ →₀ ℕ) × (x₀ →₀ ℕ)) × (x₁ →₀ ℕ) × (x₁ →₀ ℕ)) ↦
        match x₄ with
        | ((x₆, x₇), x₈, x₉) => (Finsupp.sumElim x₆ x₈, Finsupp.sumElim x₇ x₉))
      (Finset.HasAntidiagonal.antidiagonal x₂ ×ˢ Finset.HasAntidiagonal.antidiagonal x₃) =
    Finset.HasAntidiagonal.antidiagonal (Finsupp.sumElim x₂ x₃)
```

## c=201950 FirstOrder.Language.DirectLimit.unify_sigma_mk_self  [theorem; Mathlib.ModelTheory.DirectLimit]  L1 alpha_aux n=997 spans=141/24
tries: [[0, 'mismatch'], [1, 'alpha_aux']]
```
{x₀ : FirstOrder.Language.{u_2, u_3}} {x₁ : Type v} [Preorder x₁] {x₂ : x₁ → Type w}
  [(x₃ : x₁) → FirstOrder.Language.Structure.{u_2, u_3, w} x₀ (x₂ x₃)]
  (x₄ : (x₅ x₆ : x₁) → x₅ ≤ x₆ → x₂ x₅ ↪[x₀] x₂ x₆)
  [DirectedSystem x₂ fun (x₇ x₈ : x₁) (h₀ : x₇ ≤ x₈) ↦ ⇑(x₄ x₇ x₈ h₀)] {x₉ : Type u_1} {x₁₀ : x₁}
  {x₁₁ : x₉ → x₂ x₁₀} :
  (FirstOrder.Language.DirectLimit.unify (G := x₂) x₄
      (fun (x₁₂ : x₉) ↦ FirstOrder.Language.Structure.Sigma.mk (G := x₂) x₄ x₁₀ (x₁₁ x₁₂)) x₁₀
      fun (x₁₃ : x₁)
        (h₁ :
          Membership.mem (γ := Set x₁)
            (Set.range.{v, u_1 + 1} (ι := x₉)
              (Function.comp (β := (x_scmdb2 : x₁) × x₂ x_scmdb2)
                (Sigma.fst (β := fun (x_scmdb2 : x₁) ↦ x₂ x_scmdb2)) fun (x₁₄ : x₉) ↦
                FirstOrder.Language.Structure.Sigma.mk (G := x₂) x₄ x₁₀ (x₁₁ x₁₄)))
            x₁₃) ↦
      match h₁ with
      | Exists.intro x₁₆ h₃ =>
        _root_.trans (r := LE.le) (le_of_eq (Eq.symm h₃)) (refl (r := LE.le) x₁₀)) =
    x₁₁
```

## c=248815 IsNoetherianRing.exists_relSeries_isQuotientEquivQuotientPrime  [theorem; Mathlib.RingTheory.Ideal.AssociatedPrime.Finiteness]  L0 alpha_aux n=306 spans=58/24
tries: [[0, 'alpha_aux']]
```
(x₀ : Type u) [CommRing x₀]
  (x₁ : Type v) [AddCommGroup x₁] [Module x₀ x₁] [IsNoetherianRing x₀] [Module.Finite x₀ x₁] :
  ∃ (x₂ :
    RelSeries
      {(x₅, x₆) : Submodule x₀ x₁ × Submodule x₀ x₁ |
        Submodule.IsQuotientEquivQuotientPrime x₅ x₆}),
    RelSeries.head x₂ = ⊥ ∧ RelSeries.last x₂ = ⊤
```

## c=321488 List.Vector.mapAccumr₂_mapAccumr₂_left_left  [theorem; Mathlib.Data.Vector.MapLemmas]  L0 alpha_aux n=753 spans=145/38
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1}
  {x₁ : Type u_2} {x₂ : Type u_3} {x₃ : Type u_6} {x₄ : Type u_7} {x₅ : Type u_8} {x₆ : ℕ} {x₇ : x₃}
  {x₈ : x₄} (x₉ : List.Vector x₀ x₆) (x₁₀ : List.Vector x₁ x₆) (x₁₁ : x₂ → x₀ → x₃ → x₃ × x₅)
  (x₁₂ : x₀ → x₁ → x₄ → x₄ × x₂) :
  List.Vector.mapAccumr₂ x₁₁ (Prod.snd (List.Vector.mapAccumr₂ x₁₂ x₉ x₁₀ x₈)) x₉ x₇ =
    have x₁₃ : (x₃ × x₄) × List.Vector x₅ x₆ :=
      List.Vector.mapAccumr₂
        (fun (x₁₄ : x₀) (x₁₅ : x₁) (x₁₆ : x₃ × x₄) ↦
          match x₁₆ with
          | (x₁₈, x₁₉) =>
            have x₂₀ : x₄ × x₂ := x₁₂ x₁₄ x₁₅ x₁₉;
            have x₂₁ : x₃ × x₅ := x₁₁ (Prod.snd x₂₀) x₁₄ x₁₈;
            ((Prod.fst x₂₁, Prod.fst x₂₀), Prod.snd x₂₁))
        x₉ x₁₀ (x₇, x₈);
    (Prod.fst (Prod.fst x₁₃), Prod.snd x₁₃)
```

## c=325990 List.lookmap_cons  [theorem; Mathlib.Data.List.Lookmap]  L0 alpha_aux n=195 spans=38/10
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} (x₁ : x₀ → Option x₀) {x₂ : x₀} {x₃ : List x₀} :
  List.lookmap x₁ (x₂ :: x₃) =
    match x₁ x₂ with
    | Option.none => x₂ :: List.lookmap x₁ x₃
    | Option.some x₆ => x₆ :: x₃
```

## c=343606 Matrix.SpecialLinearGroup.diag2_coe  [theorem; Mathlib.LinearAlgebra.Matrix.SpecialLinearGroup]  L0 alpha_aux n=190 spans=31/7
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} [Field x₀] (x₁ : x₀) (h₀ : x₁ ≠ 0) :
  ↑(Matrix.SpecialLinearGroup.diag2 x₁ h₀) =
    Matrix.diagonal fun (x₂ : Fin 2) ↦
      match x₂ with
      | 0 => x₁
      | 1 => x₁⁻¹
```

## c=364366 Metric.isSeparated_iff_setRelIsSeparated  [theorem; Mathlib.Topology.MetricSpace.MetricSeparated]  L0 alpha_aux n=166 spans=37/16
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} [PseudoEMetricSpace x₀] {x₁ : Set x₀}
  {x₂ : ℝ≥0∞} :
  Metric.IsSeparated x₂ x₁ ↔ SetRel.IsSeparated {(x₅, x₆) : x₀ × x₀ | EDist.edist x₅ x₆ ≤ x₂} x₁
```

## c=391711 Nat.smoothNumbersUpTo_subset_image  [theorem; Mathlib.NumberTheory.SmoothNumbers]  L0 alpha_aux n=263 spans=48/21
tries: [[0, 'alpha_aux']]
```
(x₀ x₁ : ℕ) :
  Nat.smoothNumbersUpTo x₀ x₁ ⊆
    Finset.image
      (fun (x₂ : Finset ℕ × ℕ) ↦
        match x₂ with
        | (x₄, x₅) => x₅ ^ 2 * Finset.prod x₄ id)
      (Finset.powerset (Nat.primesBelow x₁) ×ˢ Finset.erase (Finset.range (Nat.sqrt x₀ + 1)) 0)
```

## c=627270 _private.Mathlib.Analysis.Calculus.FDeriv.OfCompLeft.0.HasFDerivAtFilter.of_comp_aux  [theorem; Mathlib.Analysis.Calculus.FDeriv.OfCompLeft]  L0 alpha_aux n=871 spans=179/46
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  {x₃ : Type u_4} [NontriviallyNormedField x₀] [NormedAddCommGroup x₁] [NormedSpace x₀ x₁]
  [NormedAddCommGroup x₂] [NormedSpace x₀ x₂] [NormedAddCommGroup x₃] [NormedSpace x₀ x₃]
  {x₄ : x₁ → x₂} {x₅ : x₂ → x₃} {x₆ : x₁ → x₃} {x₇ : x₁ →L[x₀] x₂} {x₈ : x₂ →L[x₀] x₃}
  {x₉ : x₁ →L[x₀] x₃} {x₁₀ : Filter (x₁ × x₁)} {x₁₁ : Filter (x₂ × x₂)}
  (h₀ : Topology.IsEmbedding ⇑x₈) (h₁ : Filter.Tendsto (Prod.map x₄ x₄) x₁₀ x₁₁)
  (h₂ : HasFDerivAtFilter x₆ x₉ x₁₀) (h₃ : HasFDerivAtFilter x₅ x₈ x₁₁)
  (h₄ : Prod.map (x₅ ∘ x₄) (x₅ ∘ x₄) =ᶠ[x₁₀] Prod.map x₆ x₆)
  (h₅ :
    (fun (x₁₂ : x₁ × x₁) ↦
        match x₁₂ with
        | (x₁₄, x₁₅) => x₄ x₁₄ - x₄ x₁₅ - x₇ (x₁₄ - x₁₅)) =O[x₀;
      x₁₀] fun (x₁₆ : x₁ × x₁) ↦
      match x₁₆ with
      | (x₁₈, x₁₉) => x₈ (x₄ x₁₈ - x₄ x₁₉) - x₉ (x₁₈ - x₁₉)) :
  HasFDerivAtFilter x₄ x₇ x₁₀
```

## c=642805 _private.Mathlib.Combinatorics.SimpleGraph.Triangle.Counting.0.SimpleGraph.triangle_split_helper  [theorem; Mathlib.Combinatorics.SimpleGraph.Triangle.Counting]  L0 alpha_aux n=597 spans=107/30
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} (x₁ : SimpleGraph x₀)
  [DecidableRel (SimpleGraph.Adj x₁)] {x₂ : ℝ} {x₃ x₄ x₅ : Finset x₀} [DecidableEq x₀] :
  (Finset.biUnion (x₃ \ (SimpleGraph.badVertices x₁ x₂ x₃ x₄ ∪ SimpleGraph.badVertices x₁ x₂ x₃ x₅))
      fun (x₆ : x₀) ↦
      Finset.image (fun (x₇ : x₀ × x₀) ↦ (x₆, x₇))
        (SimpleGraph.interedges x₁ ({x₈ ∈ x₄ | SimpleGraph.Adj x₁ x₆ x₈})
          ({x₉ ∈ x₅ | SimpleGraph.Adj x₁ x₆ x₉}))) ⊆
    {x₁₀ ∈ x₃ ×ˢ x₄ ×ˢ x₅ |
      match x₁₀ with
      | (x₁₂, x₁₃, x₁₄) =>
        SimpleGraph.Adj x₁ x₁₂ x₁₃ ∧ SimpleGraph.Adj x₁ x₁₂ x₁₄ ∧ SimpleGraph.Adj x₁ x₁₃ x₁₄}
```

## c=677543 _private.Mathlib.RingTheory.DividedPowerAlgebra.Init.0.DividedPowerAlgebra.lift'_imp  [theorem; Mathlib.RingTheory.DividedPowerAlgebra.Init]  L0 alpha_aux n=763 spans=182/62
tries: [[0, 'alpha_aux']]
```
(x₀ : Type u_2) (x₁ : Type u_3) [CommSemiring x₀]
  [AddCommMonoid x₁] [Module x₀ x₁] {x₂ : Type u_4} [CommSemiring x₂] [Algebra x₀ x₂]
  {x₃ : ℕ × x₁ → x₂} (h₀ : ∀ (x₄ : x₁), x₃ (0, x₄) = 1)
  (h₁ : ∀ (x₅ : ℕ) (x₆ : x₀) (x₇ : x₁), x₃ (x₅, x₆ • x₇) = x₆ ^ x₅ • x₃ (x₅, x₇))
  (h₂ :
    ∀ (x₈ x₉ : ℕ) (x₁₀ : x₁),
      x₃ (x₈, x₁₀) * x₃ (x₉, x₁₀) = Nat.choose (x₈ + x₉) x₈ • x₃ (x₈ + x₉, x₁₀))
  (h₃ :
    ∀ (x₁₁ : ℕ) (x₁₂ x₁₃ : x₁),
      x₃ (x₁₁, x₁₂ + x₁₃) =
        ∑ x₁₄ ∈ Finset.HasAntidiagonal.antidiagonal x₁₁,
          match x₁₄ with
          | (x₁₆, x₁₇) => x₃ (x₁₆, x₁₂) * x₃ (x₁₇, x₁₃))
  (x₁₈ x₁₉ : MvPolynomial (ℕ × x₁) x₀) (h₄ : DividedPowerAlgebra.Rel x₀ x₁ x₁₈ x₁₉) :
  (MvPolynomial.eval₂AlgHom x₀ x₃) x₁₈ = (MvPolynomial.eval₂AlgHom x₀ x₃) x₁₉
```

## c=680561 _private.Mathlib.RingTheory.MvPowerSeries.Rename.0.MvPowerSeries.renameFunAuxImage  [theorem; Mathlib.RingTheory.MvPowerSeries.Rename]  L0 alpha_aux n=412 spans=71/31
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} {x₁ : Type u_2} (x₂ : x₀ → x₁)
  [Filter.TendstoCofinite x₂] [DecidableEq x₀] [DecidableEq x₁] (x₃ : x₁ →₀ ℕ) :
  Finset.image
      (fun (x₄ : ((x₁ →₀ ℕ) × (x₁ →₀ ℕ)) × (x₀ →₀ ℕ) × (x₀ →₀ ℕ)) ↦
        match x₄ with
        | (x₆, x₇) => (Prod.fst x₇ + Prod.snd x₇, x₇))
      (Set.Finite.toFinset (MvPowerSeries.renameFunAux' x₂ x₃)) =
    Set.Finite.toFinset (MvPowerSeries.renameFunAux x₂ x₃)
```

## c=481568 SimpleGraph.unreduced_edges_subset  [theorem; Mathlib.Combinatorics.SimpleGraph.Regularity.Uniform]  L0 alpha_aux n=783 spans=132/44
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [Field x₁]
  [LinearOrder x₁] [DecidableEq x₀] {x₂ : Finset x₀} {x₃ : Finpartition x₂} {x₄ : SimpleGraph x₀}
  [DecidableRel (SimpleGraph.Adj x₄)] {x₅ : x₁} :
  {x₆ ∈ x₂ ×ˢ x₂ |
      match x₆ with
      | (x₈, x₉) =>
        SimpleGraph.Adj x₄ x₈ x₉ ∧
          ¬SimpleGraph.Adj (SimpleGraph.regularityReduced x₃ x₄ (x₅ / 8) (x₅ / 4)) x₈ x₉} ⊆
    (Finset.biUnion (Finpartition.nonUniforms x₃ x₄ (x₅ / 8)) fun (x₁₀ : Finset x₀ × Finset x₀) ↦
          match x₁₀ with
          | (x₁₂, x₁₃) => x₁₂ ×ˢ x₁₃) ∪
        Finset.biUnion (Finpartition.parts x₃) Finset.offDiag ∪
      Finset.biUnion (Finpartition.sparsePairs x₃ x₄ (x₅ / 4)) fun (x₁₄ : Finset x₀ × Finset x₀) ↦
        match x₁₄ with
        | (x₁₆, x₁₇) => SimpleGraph.interedges x₄ x₁₆ x₁₇
```

## c=530576 Submonoid.LocalizationMap.ofMulEquivOfDom_id  [theorem; Mathlib.GroupTheory.MonoidLocalization.Maps]  L0 alpha_aux n=571 spans=82/26
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} [CommMonoid x₀]
  {x₁ : Submonoid x₀} {x₂ : Type u_2} [CommMonoid x₂] (x₃ : Submonoid.LocalizationMap x₁ x₂) :
  Submonoid.LocalizationMap.ofMulEquivOfDom x₃
      (have h₀ : Submonoid.map (MulEquiv.toMonoidHom (MulEquiv.refl x₀)) x₁ = x₁ :=
        Submonoid.ext fun (x₄ : x₀) ↦
          {
            mp := fun (h₁ : x₄ ∈ Submonoid.map (MulEquiv.toMonoidHom (MulEquiv.refl x₀)) x₁) ↦
              match h₁ with
              | Exists.intro x₅ ⟨h₃, h₄⟩ => h₄ ▸ h₃,
            mpr := fun (h₅ : x₄ ∈ x₁) ↦ Exists.intro x₄ ⟨h₅, rfl⟩ };
      h₀) =
    x₃
```

## c=642785 _private.Mathlib.Combinatorics.SimpleGraph.Triangle.Counting.0.SimpleGraph.good_vertices_triangle_card  [theorem; Mathlib.Combinatorics.SimpleGraph.Triangle.Counting]  L0 alpha_aux n=703 spans=139/40
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u_1} (x₁ : SimpleGraph x₀)
  [DecidableRel (SimpleGraph.Adj x₁)] {x₂ : ℝ} {x₃ x₄ x₅ : Finset x₀} [DecidableEq x₀]
  (h₀ : 2 * x₂ ≤ ↑(SimpleGraph.edgeDensity x₁ x₃ x₄))
  (h₁ : 2 * x₂ ≤ ↑(SimpleGraph.edgeDensity x₁ x₃ x₅))
  (h₂ : 2 * x₂ ≤ ↑(SimpleGraph.edgeDensity x₁ x₄ x₅)) (h₃ : SimpleGraph.IsUniform x₁ x₂ x₄ x₅)
  (x₆ : x₀)
  (h₄ : x₆ ∈ x₃ \ (SimpleGraph.badVertices x₁ x₂ x₃ x₄ ∪ SimpleGraph.badVertices x₁ x₂ x₃ x₅)) :
  x₂ ^ 3 * ↑(#x₄) * ↑(#x₅) ≤
    ↑(#(Finset.image (fun (x₇ : x₀ × x₀) ↦ (x₆, x₇))
          ({x₈ ∈ {x₁₂ ∈ x₄ | SimpleGraph.Adj x₁ x₆ x₁₂} ×ˢ {x₁₃ ∈ x₅ | SimpleGraph.Adj x₁ x₆ x₁₃} |
            match x₈ with
            | (x₁₀, x₁₁) => SimpleGraph.Adj x₁ x₁₀ x₁₁})))
```

## c=569493 WriterT.run_map  [theorem; Mathlib.Control.Monad.Writer]  L1 alpha_aux n=380 spans=65/17
tries: [[0, 'elab_error'], [1, 'alpha_aux']]
```
{x₀ : Type u → Type v} {x₁ x₂ x₃ : Type u} [Monad x₀] (x₄ : x₃)
  (x₅ : x₃ → x₃ → x₃) (x₆ : x₁ → x₂) (x₇ : WriterT x₃ x₀ x₁) :
  WriterT.run
      (Functor.map (self :=
        Applicative.toFunctor (self := Monad.toApplicative (self := WriterT.monad x₄ x₅))) x₆ x₇) =
    (fun (x₈ : x₁ × x₃) ↦
        match x₈ with
        | (x₁₀, x₁₁) => (x₆ x₁₀, x₁₁)) <$>
      WriterT.run x₇
```

## c=569496 WriterT.run_pass  [theorem; Mathlib.Control.Monad.Writer]  L0 alpha_aux n=258 spans=57/19
tries: [[0, 'alpha_aux']]
```
{x₀ : Type u → Type v} {x₁ x₂ : Type u} [Monad x₀]
  (x₃ : WriterT x₂ x₀ (x₁ × (x₂ → x₂))) :
  WriterT.run (MonadWriter.pass x₃) =
    (fun (x₄ : (x₁ × (x₂ → x₂)) × x₂) ↦
        match x₄ with
        | ((x₆, x₇), x₈) => (x₆, x₇ x₈)) <$>
      WriterT.run x₃
```

## c=618857 _private.Mathlib.Algebra.Order.Antidiag.Nat.0.Nat.card_pair_lcm_eq.f_img  [theorem; Mathlib.Algebra.Order.Antidiag.Nat]  L0 alpha_aux n=226 spans=46/16
tries: [[0, 'alpha_aux']]
```
{x₀ : ℕ} (h₀ : Squarefree x₀) (x₁ : Fin 3 → ℕ)
  (h₁ : x₁ ∈ Nat.finMulAntidiag 3 x₀) :
  Nat.card_pair_lcm_eq.f x₁ h₁ ∈
    {x₂ ∈ Nat.divisors x₀ ×ˢ Nat.divisors x₀ |
      match x₂ with
      | (x₄, x₅) => Nat.lcm x₄ x₅ = x₀}
```


# stmt|alpha_norm

## c=532739 Subsemiring.closure_induction₂  [theorem; Mathlib.Algebra.Ring.Subsemiring.Basic]  L0 alpha_norm n=1947 spans=347/62
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u} [NonAssocSemiring x₀] {x₁ : Set x₀}
  {x₂ : (x₃ x₄ : x₀) → x₃ ∈ Subsemiring.closure x₁ → x₄ ∈ Subsemiring.closure x₁ → Prop}
  (h₀ :
    ∀ (x₅ x₆ : x₀) (h₁ : x₅ ∈ x₁) (h₂ : x₆ ∈ x₁),
      x₂ x₅ x₆ (Subsemiring.subset_closure h₁) (Subsemiring.subset_closure h₂))
  (h₃ :
    ∀ (x₇ : x₀) (h₄ : x₇ ∈ Subsemiring.closure x₁),
      x₂ 0 x₇ (ZeroMemClass.zero_mem (Subsemiring.closure x₁)) h₄)
  (h₅ :
    ∀ (x₈ : x₀) (h₆ : x₈ ∈ Subsemiring.closure x₁),
      x₂ x₈ 0 h₆ (ZeroMemClass.zero_mem (Subsemiring.closure x₁)))
  (h₇ :
    ∀ (x₉ : x₀) (h₈ : x₉ ∈ Subsemiring.closure x₁),
      x₂ 1 x₉ (OneMemClass.one_mem (Subsemiring.closure x₁)) h₈)
  (h₉ :
    ∀ (x₁₀ : x₀) (h₁₀ : x₁₀ ∈ Subsemiring.closure x₁),
      x₂ x₁₀ 1 h₁₀ (OneMemClass.one_mem (Subsemiring.closure x₁)))
  (h₁₁ :
    ∀ (x₁₁ x₁₂ x₁₃ : x₀) (h₁₂ : x₁₁ ∈ Subsemiring.closure x₁) (h₁₃ : x₁₂ ∈ Subsemiring.closure x₁)
      (h₁₄ : x₁₃ ∈ Subsemiring.closure x₁),
      x₂ x₁₁ x₁₃ h₁₂ h₁₄ →
        x₂ x₁₂ x₁₃ h₁₃ h₁₄ → x₂ (x₁₁ + x₁₂) x₁₃ (AddMemClass.add_mem h₁₂ h₁₃) h₁₄)
  (h₁₅ :
    ∀ (x₁₄ x₁₅ x₁₆ : x₀) (h₁₆ : x₁₄ ∈ Subsemiring.closure x₁) (h₁₇ : x₁₅ ∈ Subsemiring.closure x₁)
      (h₁₈ : x₁₆ ∈ Subsemiring.closure x₁),
      x₂ x₁₄ x₁₅ h₁₆ h₁₇ →
        x₂ x₁₄ x₁₆ h₁₆ h₁₈ → x₂ x₁₄ (x₁₅ + x₁₆) h₁₆ (AddMemClass.add_mem h₁₇ h₁₈))
  (h₁₉ :
    ∀ (x₁₇ x₁₈ x₁₉ : x₀) (h₂₀ : x₁₇ ∈ Subsemiring.closure x₁) (h₂₁ : x₁₈ ∈ Subsemiring.closure x₁)
      (h₂₂ : x₁₉ ∈ Subsemiring.closure x₁),
      x₂ x₁₇ x₁₉ h₂₀ h₂₂ →
        x₂ x₁₈ x₁₉ h₂₁ h₂₂ → x₂ (x₁₇ * x₁₈) x₁₉ (MulMemClass.mul_mem h₂₀ h₂₁) h₂₂)
  (h₂₃ :
    ∀ (x₂₀ x₂₁ x₂₂ : x₀) (h₂₄ : x₂₀ ∈ Subsemiring.closure x₁) (h₂₅ : x₂₁ ∈ Subsemiring.closure x₁)
      (h₂₆ : x₂₂ ∈ Subsemiring.closure x₁),
      x₂ x₂₀ x₂₁ h₂₄ h₂₅ →
        x₂ x₂₀ x₂₂ h₂₄ h₂₆ → x₂ x₂₀ (x₂₁ * x₂₂) h₂₄ (MulMemClass.mul_mem h₂₅ h₂₆))
  {x₂₃ x₂₄ : x₀} (h₂₇ : x₂₃ ∈ Subsemiring.closure x₁) (h₂₈ : x₂₄ ∈ Subsemiring.closure x₁) :
  x₂ x₂₃ x₂₄ h₂₇ h₂₈
```

## c=706714 autAdjoinRootXPowSubCEquiv_root  [theorem; Mathlib.FieldTheory.KummerExtension]  L3 alpha_norm n=1168 spans=168/58
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha_norm']]
```
{x₀ : Type u} [Field.{u} x₀] {x₁ : ℕ}
  (h₀ : Finset.Nonempty.{u} (primitiveRoots.{u} x₁ x₀)) {x₂ : x₀}
  (h₁ :
    Irreducible.{u}
      (HSub.hSub.{u, u, u} (β := Polynomial.{u} x₀)
        (HPow.hPow.{u, 0, u} (α := Polynomial.{u} x₀) Polynomial.X.{u} x₁)
        ((Polynomial.C.{u} : x₀ → Polynomial.{u} x₀) x₂ : Polynomial.{u} x₀)))
  [NeZero.{0} x₁] (x₃ : ↥(rootsOfUnity.{u} x₁ x₀)) :
  Eq.{u + 1}
    ((((autAdjoinRootXPowSubCEquiv.{u} h₀ h₁ :
              ↥(rootsOfUnity.{u} x₁ x₀) → AlgEquiv.{u, u, u} x₀ K[x₁√x₂] K[x₁√x₂])
            x₃ :
          AlgEquiv.{u, u, u} x₀ K[x₁√x₂] K[x₁√x₂]) :
        K[x₁√x₂] → K[x₁√x₂])
      (AdjoinRoot.root.{u}
        (HSub.hSub.{u, u, u} (β := Polynomial.{u} x₀)
          (HPow.hPow.{u, 0, u} (α := Polynomial.{u} x₀) Polynomial.X.{u} x₁)
          ((Polynomial.C.{u} : x₀ → Polynomial.{u} x₀) x₂ : Polynomial.{u} x₀))))
    (HSMul.hSMul.{u, u, u} (↑(↑x₃ : Units.{u} x₀) : x₀)
      (AdjoinRoot.root.{u}
        (HSub.hSub.{u, u, u} (β := Polynomial.{u} x₀)
          (HPow.hPow.{u, 0, u} (α := Polynomial.{u} x₀) Polynomial.X.{u} x₁)
          ((Polynomial.C.{u} : x₀ → Polynomial.{u} x₀) x₂ : Polynomial.{u} x₀))))
```

## c=460166 SSet.const_comp  [theorem; Mathlib.AlgebraicTopology.SimplicialSet.Basic]  L1 alpha_norm n=249 spans=39/15
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ x₁ x₂ : SSet.{u}} (x₃ : x₁ _⦋0⦌) (x₄ : x₁ ⟶ x₂) :
  Eq (α := x₀ ⟶ x₂) (SSet.const x₃ ≫ x₄)
    (SSet.const
      ((CategoryTheory.ConcreteCategory.hom (FC := TypeCat.Fun)
          (CategoryTheory.NatTrans.app x₄ (Opposite.op ⦋0⦌)))
        x₃))
```

## c=27614 Algebra.TensorProduct.toLinearMap_map  [theorem; Mathlib.RingTheory.TensorProduct.Maps]  L0 alpha_norm n=540 spans=95/25
tries: [[0, 'alpha_norm']]
```
{x₀ : Type uR} {x₁ : Type uS}
  {x₂ : Type uA} {x₃ : Type uB} {x₄ : Type uC} {x₅ : Type uD} [CommSemiring x₀] [CommSemiring x₁]
  [Algebra x₀ x₁] [Semiring x₂] [Algebra x₀ x₂] [Algebra x₁ x₂] [IsScalarTower x₀ x₁ x₂]
  [Semiring x₃] [Algebra x₀ x₃] [Semiring x₄] [Algebra x₀ x₄] [Algebra x₁ x₄]
  [IsScalarTower x₀ x₁ x₄] [Semiring x₅] [Algebra x₀ x₅] (x₆ : x₂ →ₐ[x₁] x₄) (x₇ : x₃ →ₐ[x₀] x₅) :
  AlgHom.toLinearMap (Algebra.TensorProduct.map x₆ x₇) =
    TensorProduct.AlgebraTensorModule.map (AlgHom.toLinearMap x₆) (AlgHom.toLinearMap x₇)
```

## c=160687 ContinuousOn.comp_fract'  [theorem; Mathlib.Topology.Algebra.Order.Floor]  L0 alpha_norm n=412 spans=78/19
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3} [Ring x₀]
  [LinearOrder x₀] [FloorRing x₀] [TopologicalSpace x₀] [IsStrictOrderedRing x₀] [OrderTopology x₀]
  [TopologicalSpace x₁] [TopologicalSpace x₂] {x₃ : x₁ → x₀ → x₂}
  (h₀ : ContinuousOn (Function.uncurry x₃) (Set.univ ×ˢ Set.Icc 0 1))
  (h₁ : ∀ (x₄ : x₁), x₃ x₄ 0 = x₃ x₄ 1) :
  Continuous fun (x₅ : x₁ × x₀) ↦ x₃ (Prod.fst x₅) (Int.fract (Prod.snd x₅))
```

## c=406660 OrderIso.symm_bijective  [theorem; Mathlib.Order.Hom.Basic]  L1 alpha_norm n=100 spans=16/5
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u_2} {x₁ : Type u_3} [LE x₀] [LE x₁] :
  Function.Bijective (α := x₀ ≃o x₁) OrderIso.symm
```

## c=54702 CStarMatrix.reindexₐ_symm  [theorem; Mathlib.Analysis.CStarAlgebra.CStarMatrix]  L0 alpha_norm n=274 spans=49/13
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  {x₃ : Type u_5} [Fintype x₀] [Fintype x₁] [Semiring x₂] [AddCommMonoid x₃] [Mul x₃] [Module x₂ x₃]
  [Star x₃] {x₄ : x₀ ≃ x₁} :
  CStarMatrix.reindexₐ x₂ x₃ (Equiv.symm x₄) = StarAlgEquiv.symm (CStarMatrix.reindexₐ x₂ x₃ x₄)
```

## c=137169 CliffordAlgebra.evenOdd_map_reverse  [theorem; Mathlib.LinearAlgebra.CliffordAlgebra.Conjugation]  L0 alpha_norm n=231 spans=35/10
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_1} [CommRing x₀] {x₁ : Type u_2}
  [AddCommGroup x₁] [Module x₀ x₁] (x₂ : QuadraticForm x₀ x₁) (x₃ : ZMod 2) :
  Submodule.map CliffordAlgebra.reverse (CliffordAlgebra.evenOdd x₂ x₃) =
    CliffordAlgebra.evenOdd x₂ x₃
```

## c=478272 SimpleGraph.TripartiteFromTriangles.cliqueFinset_eq_map  [theorem; Mathlib.Combinatorics.SimpleGraph.Triangle.Tripartite]  L0 alpha_norm n=371 spans=46/15
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_1}
  {x₁ : Type u_2} {x₂ : Type u_3} (x₃ : Finset (x₀ × x₁ × x₂)) [DecidableEq x₀] [DecidableEq x₁]
  [DecidableEq x₂] [Fintype x₀] [Fintype x₁] [Fintype x₂]
  [SimpleGraph.TripartiteFromTriangles.NoAccidental x₃] :
  SimpleGraph.cliqueFinset (SimpleGraph.TripartiteFromTriangles.graph x₃) 3 =
    Finset.map SimpleGraph.TripartiteFromTriangles.toTriangle x₃
```

## c=14755 AdicCompletion.AdicCauchySequence.mk_eq_mk  [theorem; Mathlib.RingTheory.AdicCompletion.Basic]  L3 alpha_norm n=867 spans=93/27
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha_norm']]
```
{x₀ : Type u_1} [CommRing.{u_1} x₀]
  {x₁ : Ideal.{u_1} x₀} {x₂ : Type u_4} [AddCommGroup.{u_4} x₂] [Module.{u_1, u_4} x₀ x₂]
  {x₃ x₄ : ℕ} (h₀ : LE.le.{0} x₃ x₄) (x₅ : AdicCompletion.AdicCauchySequence.{u_1, u_4} x₁ x₂) :
  Eq.{u_4 + 1} (α :=
    HasQuotient.Quotient.{u_4, u_4} x₂
      (HSMul.hSMul.{u_1, u_4, u_4} (β := Submodule.{u_1, u_4} x₀ x₂) (HPow.hPow.{u_1, 0, u_1} x₁ x₃)
        Top.top.{u_4}))
    (Submodule.Quotient.mk.{u_1, u_4} ((↑x₅ : ℕ → x₂) x₄) :
      HasQuotient.Quotient.{u_4, u_4} x₂
        (HSMul.hSMul.{u_1, u_4, u_4} (β := Submodule.{u_1, u_4} x₀ x₂)
          (HPow.hPow.{u_1, 0, u_1} x₁ x₃) Top.top.{u_4}))
    (Submodule.Quotient.mk.{u_1, u_4} ((↑x₅ : ℕ → x₂) x₃) :
      HasQuotient.Quotient.{u_4, u_4} x₂
        (HSMul.hSMul.{u_1, u_4, u_4} (β := Submodule.{u_1, u_4} x₀ x₂)
          (HPow.hPow.{u_1, 0, u_1} x₁ x₃) Top.top.{u_4}))
```

## c=26446 Algebra.IsStandardSmoothOfRelativeDimension.exists_etale_mvPolynomial  [theorem; Mathlib.RingTheory.RingHom.StandardSmooth]  L0 alpha_norm n=224 spans=38/11
tries: [[0, 'alpha_norm']]
```
(x₀ : ℕ) (x₁ : Type u)
  (x₂ : Type v) [CommRing x₁] [CommRing x₂] [Algebra x₁ x₂]
  [Algebra.IsStandardSmoothOfRelativeDimension x₀ x₁ x₂] :
  ∃ (x₃ : MvPolynomial (Fin x₀) x₁ →ₐ[x₁] x₂), RingHom.Etale (AlgHom.toRingHom x₃)
```

## c=347088 Matrix.toLinAlgEquiv_symm  [theorem; Mathlib.LinearAlgebra.Matrix.ToLin]  L0 alpha_norm n=238 spans=37/10
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_1} [CommSemiring x₀] {x₁ : Type u_4}
  [Fintype x₁] [DecidableEq x₁] {x₂ : Type u_5} [AddCommMonoid x₂] [Module x₀ x₂]
  (x₃ : Module.Basis x₁ x₀ x₂) :
  AlgEquiv.symm (Matrix.toLinAlgEquiv x₃) = LinearMap.toMatrixAlgEquiv x₃
```

## c=177939 Equiv.eq_comp_symm  [theorem; Mathlib.Logic.Equiv.Defs]  L0 alpha_norm n=139 spans=33/7
tries: [[0, 'alpha_norm']]
```
{x₀ : Sort u_1} {x₁ : Sort u_2} {x₂ : Sort u_3} (x₃ : x₀ ≃ x₁)
  (x₄ : x₁ → x₂) (x₅ : x₀ → x₂) : x₄ = x₅ ∘ ⇑(Equiv.symm x₃) ↔ x₄ ∘ ⇑x₃ = x₅
```

## c=216959 HahnSeries.SummableFamily.orderTop_hsum_binomialFamily_pos  [theorem; Mathlib.RingTheory.HahnSeries.Binomial]  L0 alpha_norm n=379 spans=55/16
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_1}
  {x₁ : Type u_2} {x₂ : Type u_3} [LinearOrder x₀] [AddCommMonoid x₀] [IsOrderedCancelAddMonoid x₀]
  [CommRing x₁] [BinomialRing x₁] [CommRing x₂] [Algebra x₁ x₂] {x₃ : HahnSeries x₀ x₂}
  (h₀ : 0 < HahnSeries.orderTop (x₃ - 1)) (x₄ : x₁) :
  0 <
    HahnSeries.orderTop
      (HahnSeries.SummableFamily.hsum (HahnSeries.SummableFamily.binomialFamily x₃ x₄) - 1)
```

## c=418070 PiLp.hasFDerivAt_toLp  [theorem; Mathlib.Analysis.Calculus.FDeriv.WithLp]  L3 alpha_norm n=660 spans=76/15
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : x₁ → Type u_3}
  [NontriviallyNormedField.{u_1} x₀] [(x₃ : x₁) → NormedAddCommGroup.{u_3} (x₂ x₃)]
  [(x₄ : x₁) → NormedSpace.{u_1, u_3} x₀ (x₂ x₄)] [Finite.{u_2 + 1} x₁] (x₅ : ENNReal)
  [Fact (LE.le.{0} (1 : ENNReal) x₅)] (x₆ : (x₇ : x₁) → x₂ x₇) :
  HasFDerivAt.{u_1, max u_2 u_3, max u_2 u_3} (WithLp.toLp.{max u_2 u_3} x₅)
    (↑(ContinuousLinearEquiv.symm.{u_1, u_1, max u_3 u_2, max u_3 u_2}
          (PiLp.continuousLinearEquiv.{u_1, u_2, u_3} x₅ x₀ x₂)) :
      ContinuousLinearMap.{u_1, u_1, max u_3 u_2, max u_3 u_2} (RingHom.id.{u_1} x₀)
        ((x_scmdb0 : x₁) → x₂ x_scmdb0) (PiLp.{u_2, u_3} x₅ x₂))
    x₆
```

## c=317122 LinearMap.finrank_le_finrank_of_surjective  [theorem; Mathlib.LinearAlgebra.Dimension.StrongRankCondition]  L0 alpha_norm n=275 spans=50/13
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u} {x₁ : Type v} [Semiring x₀]
  [AddCommMonoid x₁] [Module x₀ x₁] [StrongRankCondition x₀] {x₂ : Type u_2} [AddCommMonoid x₂]
  [Module x₀ x₂] [Module.Finite x₀ x₁] {x₃ : x₁ →ₗ[x₀] x₂} (h₀ : Function.Surjective ⇑x₃) :
  Module.finrank x₀ x₂ ≤ Module.finrank x₀ x₁
```

## c=177113 Equiv.Perm.subtypeEquivSubtypePerm_apply_of_not_mem  [theorem; Mathlib.Algebra.Group.End]  L3 alpha_norm n=584 spans=69/13
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'alpha_norm']]
```
{x₀ : Type u_4} {x₁ : x₀ → Prop}
  [DecidablePred.{u_4 + 1} x₁] {x₂ : x₀} (x₃ : Equiv.Perm.{max 1 (u_4 + 1)} (Subtype.{u_4 + 1} x₁))
  (h₀ : ¬x₁ x₂) :
  Eq.{u_4 + 1}
    (((↑((Equiv.Perm.subtypeEquivSubtypePerm.{u_4} x₁ :
                Equiv.Perm.{u_4 + 1} (Subtype.{u_4 + 1} x₁) →
                  Subtype.{u_4 + 1} fun (x_scmdb6 : Equiv.Perm.{u_4 + 1} x₀) ↦
                    ∀ (x_scmdb7 : x₀),
                      ¬x₁ x_scmdb7 → Eq.{u_4 + 1} ((x_scmdb6 : x₀ → x₀) x_scmdb7) x_scmdb7)
              x₃) :
          Equiv.Perm.{u_4 + 1} x₀) :
        x₀ → x₀)
      x₂)
    x₂
```

## c=156854 ContinuousLinearMap.isUniformEmbedding_postcomp  [theorem; Mathlib.Topology.Algebra.Module.Spaces.ContinuousLinearMap]  L1 alpha_norm n=597 spans=97/25
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u_1}
  {x₁ : Type u_2} {x₂ : Type u_3} [NormedField x₀] [NormedField x₁] [NormedField x₂]
  {x₃ : x₀ →+* x₁} {x₄ : x₁ →+* x₂} {x₅ : x₀ →+* x₂} [RingHomCompTriple x₃ x₄ x₅] {x₆ : Type u_4}
  {x₇ : Type u_5} {x₈ : Type u_6} [AddCommGroup x₆] [Module x₀ x₆] [AddCommGroup x₇] [Module x₁ x₇]
  [AddCommGroup x₈] [Module x₂ x₈] [TopologicalSpace x₆] [UniformSpace x₇] [IsUniformAddGroup x₇]
  [UniformSpace x₈] [IsUniformAddGroup x₈] (x₉ : x₇ →SL[x₄] x₈)
  (h₀ : IsUniformEmbedding.{u_5, u_6} (α := x₇) (β := x₈) ⇑x₉) :
  IsUniformEmbedding (α := x₆ →SL[x₃] x₇) (ContinuousLinearMap.comp x₉)
```

## c=362552 MeasureTheory.squareCylinders_eq_iUnion_image  [theorem; Mathlib.MeasureTheory.Constructions.Cylinders]  L0 alpha_norm n=215 spans=46/10
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_2} {x₁ : x₀ → Type u_1}
  (x₂ : (x₃ : x₀) → Set (Set (x₁ x₃))) :
  MeasureTheory.squareCylinders x₂ =
    ⋃ (x₄ : Finset x₀), (fun (x₅ : (x₆ : x₀) → Set (x₁ x₆)) ↦ Set.pi (↑x₄) x₅) '' Set.pi Set.univ x₂
```

## c=617760 _private.Mathlib.Algebra.Lie.Weights.IsSimple.0.LieAlgebra.IsKilling.chi_not_in_q_aux  [theorem; Mathlib.Algebra.Lie.Weights.IsSimple]  L0 alpha_norm n=1492 spans=266/79
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [Field x₀]
  [CharZero x₀] [LieRing x₁] [LieAlgebra x₀ x₁] [FiniteDimensional x₀ x₁]
  [LieAlgebra.IsKilling x₀ x₁] {x₂ : LieSubalgebra x₀ x₁} [LieSubalgebra.IsCartanSubalgebra x₂]
  [LieModule.IsTriangularizable x₀ (↥x₂) x₁] (x₄ : Submodule x₀ (Module.Dual x₀ ↥x₂))
  (h₀ :
    ∀ (x₆ : ↥LieSubalgebra.root),
      x₄ ∈
        Module.End.invtSubmodule ↑(RootPairing.reflection (LieAlgebra.IsKilling.rootSystem x₂) x₆))
  (x₉ : LieModule.Weight x₀ (↥x₂) x₁) (x₁₁ x₁₂ : x₁) (h₁ : x₁₁ ∈ LieModule.genWeightSpace x₁ ⇑x₉)
  (x₁₃ : LieModule.Weight x₀ (↥x₂) x₁) (h₂ : LieModule.Weight.toLinear x₀ (↥x₂) x₁ x₁₃ ∈ x₄)
  (h₃ : LieModule.Weight.IsNonZero x₁₃)
  (h₄ : LieModule.Weight.toLinear x₀ (↥x₂) x₁ x₉ + LieModule.Weight.toLinear x₀ (↥x₂) x₁ x₁₃ ≠ 0)
  (h₅ : LieModule.Weight.toLinear x₀ (↥x₂) x₁ x₉ - LieModule.Weight.toLinear x₀ (↥x₂) x₁ x₁₃ ≠ 0)
  (h₆ : LieModule.Weight.toLinear x₀ (↥x₂) x₁ x₉ ≠ 0) (x₂₁ x₂₂ : x₁) (x₂₃ : ↥x₂)
  (h₇ : x₂₃ ∈ LieAlgebra.corootSpace ⇑x₁₃) (h₈ : ⁅x₁₁, x₁₂⁆ = ⁅x₁₁, x₂₁⁆ + ⁅x₁₁, x₂₂⁆ + ⁅x₁₁, ↑x₂₃⁆)
  (h₉ : ⁅x₁₁, x₂₁⁆ ∈ LieModule.genWeightSpace x₁ (⇑x₉ + ⇑x₁₃))
  (h₁₀ : ⁅x₁₁, x₂₂⁆ ∈ LieModule.genWeightSpace x₁ (⇑x₉ - ⇑x₁₃))
  (h₁₁ : LieModule.Weight.toLinear x₀ (↥x₂) x₁ x₉ ∉ x₄) :
  ⁅x₁₁, x₁₂⁆ ∈
    ⨆ (x₂₆ :
      { x₂₇ : LieModule.Weight x₀ (↥x₂) x₁ //
        LieModule.Weight.toLinear x₀ (↥x₂) x₁ x₂₇ ∈ x₄ ∧ LieModule.Weight.IsNonZero x₂₇ }),
      LieAlgebra.IsKilling.sl2SubmoduleOfRoot (And.right (Subtype.property x₂₆))
```

## c=91445 CategoryTheory.Limits.IsLimit.ofConeEquiv_symm_apply_lift  [theorem; Mathlib.CategoryTheory.Limits.IsLimit]  L1 alpha_norm n=1058 spans=88/27
tries: [[0, 'mismatch'], [1, 'alpha_norm']]
```
{x₀ : Type u₁} [CategoryTheory.Category.{v₁, u₁} x₀] {x₁ : Type u₂}
  [CategoryTheory.Category.{v₂, u₂} x₁] {x₂ : Type u₃} [CategoryTheory.Category.{v₃, u₃} x₂]
  {x₃ : CategoryTheory.Functor.{v₁, v₃, u₁, u₃} x₀ x₂} {x₄ : Type u₄}
  [CategoryTheory.Category.{v₄, u₄} x₄] {x₅ : CategoryTheory.Functor.{v₂, v₄, u₂, u₄} x₁ x₄}
  (x₆ : CategoryTheory.Limits.Cone x₅ ≌ CategoryTheory.Limits.Cone x₃)
  {x₇ : CategoryTheory.Limits.Cone x₅} (x₈ : CategoryTheory.Limits.IsLimit x₇)
  (x₉ : CategoryTheory.Limits.Cone x₃) :
  CategoryTheory.Limits.IsLimit.lift
      ((Equiv.symm (CategoryTheory.Limits.IsLimit.ofConeEquiv x₆)) x₈) x₉ =
    CategoryTheory.Limits.ConeMorphism.hom
        (CategoryTheory.NatTrans.app
          (CategoryTheory.Iso.inv (CategoryTheory.Equivalence.counitIso x₆)) x₉) ≫
      CategoryTheory.Limits.ConeMorphism.hom
        (CategoryTheory.Functor.map (CategoryTheory.Equivalence.functor x₆)
          (CategoryTheory.Limits.IsLimit.liftConeMorphism x₈
            (CategoryTheory.Functor.obj (CategoryTheory.Equivalence.inverse x₆) x₉)))
```

## c=376764 MulEquiv.symm_monoidHomCongrRightEquiv  [theorem; Mathlib.Algebra.Group.Equiv.Basic]  L1 alpha_norm n=256 spans=38/12
tries: [[0, 'elab_error'], [1, 'alpha_norm']]
```
{x₀ : Type u_4} {x₁ : Type u_9}
  {x₂ : Type u_10} [MulOneClass x₀] [Monoid x₁] [Monoid x₂] (x₃ : x₁ ≃* x₂) :
  Eq (α := (x₀ →* x₂) ≃ (x₀ →* x₁)) (Equiv.symm (MulEquiv.monoidHomCongrRightEquiv x₃))
    (MulEquiv.monoidHomCongrRightEquiv (MulEquiv.symm x₃))
```

## c=482631 SkewMonoidAlgebra.coeff_sum  [theorem; Mathlib.Algebra.SkewMonoidAlgebra.Basic]  L0 alpha_norm n=347 spans=55/9
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2} [AddCommMonoid x₀]
  {x₂ : Type u_3} {x₃ : Type u_4} [AddCommMonoid x₂] {x₄ : SkewMonoidAlgebra x₀ x₁}
  {x₅ : x₁ → x₀ → SkewMonoidAlgebra x₂ x₃} {x₆ : x₃} :
  (SkewMonoidAlgebra.coeff (SkewMonoidAlgebra.sum x₄ x₅)) x₆ =
    SkewMonoidAlgebra.sum x₄ fun (x₇ : x₁) (x₈ : x₀) ↦ (SkewMonoidAlgebra.coeff (x₅ x₇ x₈)) x₆
```

## c=176902 Equiv.Perm.ofSubtype_apply_of_mem  [theorem; Mathlib.Algebra.Group.End]  L0 alpha_norm n=157 spans=34/7
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_4} {x₁ : x₀ → Prop} [DecidablePred x₁]
  {x₂ : x₀} (x₃ : Equiv.Perm (Subtype x₁)) (h₀ : x₁ x₂) :
  (Equiv.Perm.ofSubtype x₃) x₂ = ↑(x₃ ⟨x₂, h₀⟩)
```

## c=355835 MeasureTheory.Measure.prod_sum_left  [theorem; Mathlib.MeasureTheory.Measure.Prod]  L0 alpha_norm n=340 spans=43/10
tries: [[0, 'alpha_norm']]
```
{x₀ : Type u_1} {x₁ : Type u_2}
  [MeasurableSpace x₀] [MeasurableSpace x₁] {x₂ : Type u_4} (x₃ : x₂ → MeasureTheory.Measure x₀)
  (x₄ : MeasureTheory.Measure x₁) [MeasureTheory.SFinite x₄] :
  MeasureTheory.Measure.prod (MeasureTheory.Measure.sum x₃) x₄ =
    MeasureTheory.Measure.sum fun (x₅ : x₂) ↦ MeasureTheory.Measure.prod (x₃ x₅) x₄
```


# stmt|alpha_univ

## c=72600 CategoryTheory.Functor.Final.reflectsColimit_of_comp  [theorem; Mathlib.CategoryTheory.Limits.Final]  L0 alpha_univ n=454 spans=49/11
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category x₀] {x₁ : Type u₂} [CategoryTheory.Category x₁]
  (x₂ : CategoryTheory.Functor x₀ x₁) [CategoryTheory.Functor.Final x₂] {x₃ : Type u₃}
  [CategoryTheory.Category x₃] {x₄ : CategoryTheory.Functor x₁ x₃} {x₅ : Type u₄}
  [CategoryTheory.Category x₅] {x₆ : CategoryTheory.Functor x₃ x₅}
  [CategoryTheory.Limits.ReflectsColimit (CategoryTheory.Functor.comp x₂ x₄) x₆] :
  CategoryTheory.Limits.ReflectsColimit x₄ x₆
```

## c=93375 CategoryTheory.Limits.Sigma.ι_map  [theorem; Mathlib.CategoryTheory.Limits.Shapes.Products]  L0 alpha_univ n=328 spans=48/10
tries: [[0, 'alpha_univ']]
```
{x₀ : Type w} {x₁ : Type u} [CategoryTheory.Category x₁]
  {x₂ x₃ : x₀ → x₁} [CategoryTheory.Limits.HasCoproduct x₂] [CategoryTheory.Limits.HasCoproduct x₃]
  (x₄ : (x₅ : x₀) → x₂ x₅ ⟶ x₃ x₅) (x₆ : x₀) :
  CategoryTheory.Limits.Sigma.ι x₂ x₆ ≫ CategoryTheory.Limits.Sigma.map x₄ =
    x₄ x₆ ≫ CategoryTheory.Limits.Sigma.ι x₃ x₆
```

## c=62579 CategoryTheory.Bicategory.adjointifyCounit_left_triangle  [theorem; Mathlib.CategoryTheory.Bicategory.Adjunction.Basic]  L0 alpha_univ n=486 spans=51/16
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u₁}
  [CategoryTheory.Bicategory x₀] {x₁ x₂ : x₀} {x₃ : x₁ ⟶ x₂} {x₄ : x₂ ⟶ x₁}
  (x₅ : CategoryTheory.CategoryStruct.id x₁ ≅ CategoryTheory.CategoryStruct.comp x₃ x₄)
  (x₆ : CategoryTheory.CategoryStruct.comp x₄ x₃ ≅ CategoryTheory.CategoryStruct.id x₂) :
  CategoryTheory.Bicategory.leftZigzagIso x₅ (CategoryTheory.Bicategory.adjointifyCounit x₅ x₆) =
    CategoryTheory.Bicategory.leftUnitor x₃ ≪≫
      CategoryTheory.Iso.symm (CategoryTheory.Bicategory.rightUnitor x₃)
```

## c=67518 CategoryTheory.ComposableArrows.threeδ₃Toδ₂_app_zero  [theorem; Mathlib.CategoryTheory.ComposableArrows.Three]  L0 alpha_univ n=393 spans=53/13
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u}
  [CategoryTheory.Category x₀] {x₁ x₂ x₃ x₄ : x₀} (x₅ : x₁ ⟶ x₂) (x₆ : x₂ ⟶ x₃) (x₇ : x₃ ⟶ x₄)
  (x₈ : x₂ ⟶ x₄) (h₀ : CategoryTheory.CategoryStruct.comp x₆ x₇ = x₈) :
  CategoryTheory.NatTrans.app (CategoryTheory.ComposableArrows.threeδ₃Toδ₂ x₅ x₆ x₇ x₈ h₀) 0 =
    CategoryTheory.CategoryStruct.id
      (CategoryTheory.Functor.obj (CategoryTheory.ComposableArrows.mk₂ x₅ x₆) 0)
```

## c=454790 RingHom.finiteType_holdsForLocalizationAway  [theorem; Mathlib.RingTheory.RingHom.FiniteType]  L0 alpha_univ n=56 spans=3/2
tries: [[0, 'alpha_univ']]
```
:
  RingHom.HoldsForLocalizationAway @RingHom.FiniteType
```

## c=99568 CategoryTheory.Limits.reflectsColimit_rightOp  [theorem; Mathlib.CategoryTheory.Limits.Preserves.Opposites]  L0 alpha_univ n=321 spans=36/10
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category x₀] {x₁ : Type u₂} [CategoryTheory.Category x₁] {x₂ : Type w}
  [CategoryTheory.Category x₂] (x₃ : x₂ ⥤ x₀) (x₄ : x₀ᵒᵖ ⥤ x₁)
  [CategoryTheory.Limits.ReflectsLimit (CategoryTheory.Functor.op x₃) x₄] :
  CategoryTheory.Limits.ReflectsColimit x₃ (CategoryTheory.Functor.rightOp x₄)
```

## c=138847 CochainComplex.HomComplex.Cochain.neg_comp  [theorem; Mathlib.Algebra.Homology.HomotopyCategory.HomComplex]  L0 alpha_univ n=358 spans=50/14
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CategoryTheory.Category x₀]
  [CategoryTheory.Preadditive x₀] {x₁ x₂ x₃ : CochainComplex x₀ ℤ} {x₄ x₅ x₆ : ℤ}
  (x₇ : CochainComplex.HomComplex.Cochain x₁ x₂ x₄)
  (x₈ : CochainComplex.HomComplex.Cochain x₂ x₃ x₅) (h₀ : x₄ + x₅ = x₆) :
  CochainComplex.HomComplex.Cochain.comp (-x₇) x₈ h₀ =
    -CochainComplex.HomComplex.Cochain.comp x₇ x₈ h₀
```

## c=85858 CategoryTheory.Join.mkFunctor_map_inclLeft  [theorem; Mathlib.CategoryTheory.Join.Basic]  L0 alpha_univ n=572 spans=67/17
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u₁}
  [CategoryTheory.Category x₀] {x₁ : Type u₂} [CategoryTheory.Category x₁] {x₂ : Type u₃}
  [CategoryTheory.Category x₂] (x₃ : CategoryTheory.Functor x₀ x₂)
  (x₄ : CategoryTheory.Functor x₁ x₂)
  (x₅ :
    CategoryTheory.Functor.comp (CategoryTheory.Prod.fst x₀ x₁) x₃ ⟶
      CategoryTheory.Functor.comp (CategoryTheory.Prod.snd x₀ x₁) x₄)
  {x₆ x₇ : x₀} (x₈ : x₆ ⟶ x₇) :
  CategoryTheory.Functor.map (CategoryTheory.Join.mkFunctor x₃ x₄ x₅)
      (CategoryTheory.Functor.map (CategoryTheory.Join.inclLeft x₀ x₁) x₈) =
    CategoryTheory.Functor.map x₃ x₈
```

## c=461118 SSet.stdSimplex.face_singleton_compl  [theorem; Mathlib.AlgebraicTopology.SimplicialSet.StdSimplex]  L0 alpha_univ n=154 spans=24/12
tries: [[0, 'alpha_univ']]
```
{x₀ : ℕ} (x₁ : Fin (x₀ + 2)) :
  SSet.stdSimplex.face {x₁}ᶜ =
    SSet.Subcomplex.ofSimplex ((Equiv.symm SSet.stdSimplex.objEquiv) (SimplexCategory.δ x₁))
```

## c=55428 Cardinal.eq_of_add_eq_of_aleph0_le  [theorem; Mathlib.SetTheory.Cardinal.Arithmetic]  L0 alpha_univ n=83 spans=21/7
tries: [[0, 'alpha_univ']]
```
{x₀ x₁ x₂ : Cardinal} (h₀ : x₀ + x₁ = x₂) (h₁ : x₀ < x₂)
  (h₂ : ℵ₀ ≤ x₂) : x₁ = x₂
```

## c=63889 CategoryTheory.CartesianMonoidalCategory.tensorμ_fst  [theorem; Mathlib.CategoryTheory.Monoidal.Cartesian.Basic]  L0 alpha_univ n=605 spans=45/12
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u}
  [CategoryTheory.Category x₀] [CategoryTheory.CartesianMonoidalCategory x₀]
  [CategoryTheory.BraidedCategory x₀] (x₁ x₂ x₃ x₄ : x₀) :
  CategoryTheory.CategoryStruct.comp (CategoryTheory.MonoidalCategory.tensorμ x₁ x₂ x₃ x₄)
      (CategoryTheory.SemiCartesianMonoidalCategory.fst
        (CategoryTheory.MonoidalCategoryStruct.tensorObj x₁ x₃)
        (CategoryTheory.MonoidalCategoryStruct.tensorObj x₂ x₄)) =
    CategoryTheory.MonoidalCategoryStruct.tensorHom
      (CategoryTheory.SemiCartesianMonoidalCategory.fst x₁ x₂)
      (CategoryTheory.SemiCartesianMonoidalCategory.fst x₃ x₄)
```

## c=1302 Action.inv_hom_hom  [theorem; Mathlib.CategoryTheory.Action.Basic]  L0 alpha_univ n=226 spans=37/12
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u_1} [CategoryTheory.Category x₀] {x₁ : Type u_2}
  [Monoid x₁] {x₂ x₃ : Action x₀ x₁} (x₄ : x₂ ≅ x₃) :
  Action.Hom.hom (CategoryTheory.Iso.inv x₄) ≫ Action.Hom.hom (CategoryTheory.Iso.hom x₄) =
    𝟙 (Action.V x₃)
```

## c=121102 CategoryTheory.ShortComplex.cyclesMap_id  [theorem; Mathlib.Algebra.Homology.ShortComplex.LeftHomology]  L0 alpha_univ n=338 spans=26/9
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u_1} [CategoryTheory.Category x₀]
  [CategoryTheory.Limits.HasZeroMorphisms x₀] (x₁ : CategoryTheory.ShortComplex x₀)
  [CategoryTheory.ShortComplex.HasLeftHomology x₁] :
  CategoryTheory.ShortComplex.cyclesMap (CategoryTheory.CategoryStruct.id x₁) =
    CategoryTheory.CategoryStruct.id (CategoryTheory.ShortComplex.cycles x₁)
```

## c=86964 CategoryTheory.Limits.Bicone.ι_of_isLimit  [theorem; Mathlib.CategoryTheory.Limits.Shapes.Biproducts]  L0 alpha_univ n=472 spans=53/12
tries: [[0, 'alpha_univ']]
```
{x₀ : Type w} {x₁ : Type uC}
  [CategoryTheory.Category x₁] [CategoryTheory.Limits.HasZeroMorphisms x₁] {x₂ : x₀ → x₁}
  {x₃ : CategoryTheory.Limits.Bicone x₂}
  (x₄ : CategoryTheory.Limits.IsLimit (CategoryTheory.Limits.Bicone.toCone x₃)) (x₅ : x₀) :
  CategoryTheory.Limits.Bicone.ι x₃ x₅ =
    CategoryTheory.Limits.IsLimit.lift x₄
      (CategoryTheory.Limits.Fan.mk (x₂ x₅) fun (x₆ : x₀) ↦
        if h₀ : x₅ = x₆ then CategoryTheory.eqToHom (congr_arg x₂ h₀) else 0)
```

## c=104161 CategoryTheory.MonoidalCategory.MonoidalLeftAction.oppositeLeftAction_actionObj_op  [theorem; Mathlib.CategoryTheory.Monoidal.Action.Opposites]  L0 alpha_univ n=413 spans=36/10
tries: [[0, 'alpha_univ']]
```
(x₀ : Type u_1) (x₁ : Type u_2) [CategoryTheory.Category x₀] [CategoryTheory.MonoidalCategory x₀]
  [CategoryTheory.Category x₁] [CategoryTheory.MonoidalCategory.MonoidalLeftAction x₀ x₁] (x₂ : x₀)
  (x₃ : x₁) :
  CategoryTheory.MonoidalCategory.MonoidalLeftActionStruct.actionObj (Opposite.op x₂)
      (Opposite.op x₃) =
    Opposite.op (CategoryTheory.MonoidalCategory.MonoidalLeftActionStruct.actionObj x₂ x₃)
```

## c=63770 CategoryTheory.CartesianMonoidalCategory.lift_snd_comp_fst_comp  [theorem; Mathlib.CategoryTheory.Monoidal.Cartesian.Basic]  L0 alpha_univ n=588 spans=53/15
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u}
  [CategoryTheory.Category x₀] [CategoryTheory.CartesianMonoidalCategory x₀]
  [CategoryTheory.BraidedCategory x₀] {x₁ x₂ x₃ x₄ : x₀} (x₅ : x₁ ⟶ x₂) (x₆ : x₃ ⟶ x₄) :
  CategoryTheory.CartesianMonoidalCategory.lift
      (CategoryTheory.CategoryStruct.comp (CategoryTheory.SemiCartesianMonoidalCategory.snd x₁ x₃)
        x₆)
      (CategoryTheory.CategoryStruct.comp (CategoryTheory.SemiCartesianMonoidalCategory.fst x₁ x₃)
        x₅) =
    CategoryTheory.CategoryStruct.comp (CategoryTheory.Iso.hom (β_ x₁ x₃))
      (CategoryTheory.MonoidalCategoryStruct.tensorHom x₆ x₅)
```

## c=459138 SSet.Subcomplex.Pairing.strongInnerAnodyneExtensions  [theorem; Mathlib.AlgebraicTopology.SimplicialSet.AnodyneExtensions.Inner.Basic]  L0 alpha_univ n=222 spans=23/7
tries: [[0, 'alpha_univ']]
```
{x₀ : SSet} {x₁ : SSet.Subcomplex x₀}
  (x₂ : SSet.Subcomplex.Pairing x₁) [h₀ : SSet.Subcomplex.Pairing.IsRegular x₂]
  [h₁ : SSet.Subcomplex.Pairing.IsInner x₂] :
  SSet.strongInnerAnodyneExtensions (SSet.Subcomplex.ι x₁)
```

## c=81586 CategoryTheory.Grp.Hom.hom_hom_zpow  [theorem; Mathlib.CategoryTheory.Monoidal.Cartesian.Grp]  L0 alpha_univ n=406 spans=42/15
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CategoryTheory.Category x₀]
  [CategoryTheory.CartesianMonoidalCategory x₀] [CategoryTheory.BraidedCategory x₀]
  {x₁ x₂ : CategoryTheory.Grp x₀} [CategoryTheory.IsCommMonObj (CategoryTheory.Grp.X x₂)]
  (x₃ : x₁ ⟶ x₂) (x₄ : ℤ) :
  CategoryTheory.Mon.Hom.hom (CategoryTheory.InducedCategory.Hom.hom (x₃ ^ x₄)) =
    CategoryTheory.Mon.Hom.hom (CategoryTheory.InducedCategory.Hom.hom x₃) ^ x₄
```

## c=75992 CategoryTheory.Functor.hasLiftingProperty_iff_of_isEquivalence  [theorem; Mathlib.CategoryTheory.MorphismProperty.LiftingProperty]  L0 alpha_univ n=380 spans=46/11
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u}
  [CategoryTheory.Category x₀] {x₁ : Type u_1} [CategoryTheory.Category x₁]
  (x₂ : CategoryTheory.Functor x₀ x₁) [CategoryTheory.Functor.IsEquivalence x₂] {x₃ x₄ x₅ x₆ : x₀}
  (x₇ : x₃ ⟶ x₄) (x₈ : x₅ ⟶ x₆) :
  CategoryTheory.HasLiftingProperty (CategoryTheory.Functor.map x₂ x₇)
      (CategoryTheory.Functor.map x₂ x₈) ↔
    CategoryTheory.HasLiftingProperty x₇ x₈
```

## c=408751 Ordinal.mul_sSup  [theorem; Mathlib.SetTheory.Ordinal.Family]  L0 alpha_univ n=110 spans=22/10
tries: [[0, 'alpha_univ']]
```
(x₀ : Ordinal) (x₁ : Set Ordinal) :
  x₀ * SupSet.sSup x₁ = SupSet.sSup ((fun (x₂ : Ordinal) ↦ x₀ * x₂) '' x₁)
```

## c=61149 CategoryTheory.Arrow.hom_inv_id_left  [theorem; Mathlib.CategoryTheory.Comma.Arrow]  L0 alpha_univ n=328 spans=32/11
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CategoryTheory.Category x₀]
  {x₁ x₂ : CategoryTheory.Arrow x₀} (x₃ : x₁ ≅ x₂) :
  CategoryTheory.CategoryStruct.comp (CategoryTheory.Arrow.Hom.left (CategoryTheory.Iso.hom x₃))
      (CategoryTheory.Arrow.Hom.left (CategoryTheory.Iso.inv x₃)) =
    CategoryTheory.CategoryStruct.id (CategoryTheory.Arrow.left x₁)
```

## c=55571 Cardinal.le_sum  [theorem; Mathlib.SetTheory.Cardinal.Order]  L0 alpha_univ n=70 spans=15/3
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} (x₁ : x₀ → Cardinal) (x₂ : x₀) : x₁ x₂ ≤ Cardinal.sum x₁
```

## c=460748 SSet.opObjEquiv_mem_degenerate_iff  [theorem; Mathlib.AlgebraicTopology.SimplicialSet.Degenerate]  L0 alpha_univ n=130 spans=29/12
tries: [[0, 'alpha_univ']]
```
(x₀ : SSet) {x₁ : ℕ} (x₂ : SSet.op x₀ _⦋x₁⦌) :
  SSet.opObjEquiv x₂ ∈ SSet.degenerate x₀ x₁ ↔ x₂ ∈ SSet.degenerate (SSet.op x₀) x₁
```

## c=99153 CategoryTheory.Limits.pullbackConeOfLeftIso_fst  [theorem; Mathlib.CategoryTheory.Limits.Shapes.Pullback.Iso]  L0 alpha_univ n=244 spans=32/9
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CategoryTheory.Category x₀]
  {x₁ x₂ x₃ : x₀} (x₄ : x₁ ⟶ x₃) (x₅ : x₂ ⟶ x₃) [CategoryTheory.IsIso x₄] :
  CategoryTheory.Limits.PullbackCone.fst (CategoryTheory.Limits.pullbackConeOfLeftIso x₄ x₅) =
    x₅ ≫ CategoryTheory.inv x₄
```

## c=141229 CommAlgCat.forget₂_algCat_obj  [theorem; Mathlib.Algebra.Category.CommAlgCat.Basic]  L0 alpha_univ n=158 spans=26/8
tries: [[0, 'alpha_univ']]
```
{x₀ : Type u} [CommRing x₀] (x₁ : CommAlgCat x₀) :
  CategoryTheory.Functor.obj (CategoryTheory.forget₂ (CommAlgCat x₀) (AlgCat x₀)) x₁ =
    AlgCat.of x₀ ↑x₁
```


# stmt|binder_info_mismatch

## c=438868 QuadraticMap.Ring.associated_pi  [theorem; Mathlib.LinearAlgebra.QuadraticForm.Prod]  L6 binder_info_mismatch n=73144 spans=5488/1144
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'binder_info_mismatch'], [4, 'elab_error'], [5, 'elab_error'], [6, 'binder_info_mismatch']]
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_7}
  {x₃ : x₀ → Type u_8} [inst_scmdb0 : CommRing.{u_2} x₁]
  [inst_scmdb1 : (x₄ : x₀) → AddCommGroup.{u_8} (x₃ x₄)] [inst_scmdb2 : AddCommGroup.{u_7} x₂]
  [inst_scmdb3 :
    (x₅ : x₀) →
      @Module.{u_2, u_8} x₁ (x₃ x₅)
        (@CommSemiring.toSemiring.{u_2} x₁ (@CommRing.toCommSemiring.{u_2} x₁ inst_scmdb0))
        (@AddCommGroup.toAddCommMonoid.{u_8} (x₃ x₅) (inst_scmdb1 x₅))]
  [inst_scmdb4 :
    @Module.{u_2, u_7} x₁ x₂
      (@CommSemiring.toSemiring.{u_2} x₁ (@CommRing.toCommSemiring.{u_2} x₁ inst_scmdb0))
      (@AddCommGroup.toAddCommMonoid.{u_7} x₂ inst_scmdb2)]
  [inst_scmdb5 : Fintype.{u_1} x₀]
  [inst_scmdb6 :
    @Invertible.{u_2} x₁
      (@Distrib.toMul.{u_2} x₁
        (@instDistribOfSemiring.{u_2} x₁
          (@CommSemiring.toSemiring.{u_2} x₁ (@CommRing.toCommSemiring.{u_2} x₁ inst_scmdb0))))
      (@AddMonoidWithOne.toOne.{u_2} x₁
        (@AddGroupWithOne.toAddMonoidWithOne.{u_2} x₁
          (@Ring.toAddGroupWithOne.{u_2} x₁ (@CommRing.toRing.{u_2} x₁ inst_scmdb0))))
      (@OfNat.ofNat.{u_2} x₁ (nat_lit 2)
        (@instOfNatAtLeastTwo.{u_2} x₁ (nat_lit 2)
          (@AddMonoidWithOne.toNatCast.{u_2} x₁
            (@AddGroupWithOne.toAddMonoidWithOne.{u_2} x₁
              (@Ring.toAddGroupWithOne.{u_2} x₁ (@CommRing.toRing.{u_2} x₁ inst_scmdb0))))
          (@Nat.instAtLeastTwoHAddOfNat
            (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))
            (@Nat.instNeZeroSucc (@OfNat.ofNat.{0} Nat (nat_lit 0) (instOfNatNat (nat_lit 0)))))))]
  (x₆ :
    (x₇ : x₀) →
      @QuadraticMap.{u_2, u_8, u_7} x₁ (x₃ x₇) x₂ (@CommRing.toCommSemiring.{u_2} x₁ inst_scmdb0)
        (@AddCommGroup.toAddCommMonoid.{u_8} (x₃ x₇) (inst_scmdb1 x₇)) (inst_scmdb3 x₇)
        (@AddCommGroup.toAddCommMonoid.{u_7} x₂ inst_scmdb2) inst_scmdb4) :
  @Eq.{max (max (u_1 + 1) (u_7 + 1)) (u_8 + 1)}
    (@LinearMap.BilinMap.{u_2, max u_1 u_8, u_7} x₁ (@CommRing.toCommSemiring.{u_2} x₁ inst_scmdb0)
      ((x_scmdb0 : x₀) → x₃ x_scmdb0) x₂
      (@AddCommGroup.toAddCommMonoid.{max u_1 u_8} ((x_scmdb0 : x₀) → x₃ x_scmdb0)
        (@Pi.addCommGroup.{u_1, u_8} x₀ x₃ inst_scmdb1))
      (@AddCommGroup.toAddCommMonoid.{u_7} x₂ inst_scmdb2)
      (@Pi.module.{u_1, u_8, u_2} x₀ x₃ x₁
        (@CommSemiring.toSemiring.{u_2} x₁ (@CommRing.toCommSemiring.{u_2} x₁ inst_scmdb0))
        (fun (x_scmdb1 : x₀) ↦
          @AddCommGroup.toAddCommMonoid.{u_8} (x₃ x_scmdb1) (inst_scmdb1 x_scmdb1))
        inst_scmdb
…[truncated]
```


# stmt|defeq_inst

## c=743990 stdSimplexEquivIcc_zero  [theorem; Mathlib.Analysis.Convex.StdSimplex]  L0 defeq_inst n=138 spans=27/9
tries: [[0, 'defeq_inst']]
```
(x₀ : Type u_1) [Ring x₀] [PartialOrder x₀] [IsOrderedRing x₀] :
  (stdSimplexEquivIcc x₀) ⟨Pi.single 0 1, single_mem_stdSimplex x₀ 0⟩ = 0
```

## c=83469 CategoryTheory.InjectiveResolution.iso_inv_naturality  [theorem; Mathlib.CategoryTheory.Abelian.Injective.Resolution]  L1 defeq_inst n=1143 spans=102/38
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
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

## c=33379 AlgebraicGeometry.Scheme.Pullback.cocycle_fst_snd  [theorem; Mathlib.AlgebraicGeometry.Pullbacks]  L1 defeq_inst n=2175 spans=156/47
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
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
            (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover x₃) x₇)
        (CategoryTheory.PreZeroHypercover.f
          (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover x₃) x₈)
```

## c=373619 MonoidWithZeroHom.ValueGroup₀.restrict₀_of_ne_zero  [theorem; Mathlib.Algebra.GroupWithZero.Range]  L2 defeq_inst n=730 spans=77/17
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'defeq_inst']]
```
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

## c=421723 Polynomial.cyclotomic_eq_prod_X_pow_sub_one_pow_moebius  [theorem; Mathlib.RingTheory.Polynomial.Cyclotomic.Basic]  L0 defeq_inst n=300 spans=49/19
tries: [[0, 'defeq_inst']]
```
{x₀ : ℕ} (x₁ : Type u_1) [CommRing x₁]
  [IsDomain x₁] :
  (Algebra.algebraMap x₁[X] (RatFunc x₁)) (Polynomial.cyclotomic x₀ x₁) =
    ∏ x₂ ∈ Nat.divisorsAntidiagonal x₀,
      (Algebra.algebraMap x₁[X] (RatFunc x₁)) (Polynomial.X ^ Prod.snd x₂ - 1) ^
        ArithmeticFunction.moebius (Prod.fst x₂)
```

## c=30550 AlgebraicGeometry.Proj.add_apply  [theorem; Mathlib.AlgebraicGeometry.ProjectiveSpectrum.StructureSheaf]  L4 defeq_inst n=9330 spans=460/147
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'defeq_inst']]
```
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
                  (AlgebraicGeometry.ProjectiveSpectrum.StructureSheaf.isFractionPrelocal._proof_2.{u_1,
                      u_2}
                    x₂ x_scmdb3))
              (Subtype.val.{u_1 + 1} (p :=
                fun (x_scmdb4 : TopCat.carrier.{u_1} (ProjectiveSpectrum.top.{u_1, u_2} x₂)) ↦
                Membership.mem.{u_1, u_1} (Opposite.unop.{u_1 + 1} x₃) x_scmdb4) x_scmdb2)) ↦
      TopCat.PrelocalPredicate.pred.{u_1, u_1} (X := ProjectiveSpectrum.top.{u_1, u_2} x₂) (T :=
        fun (x_scmdb3 : TopCat.carrier.{u_1} (ProjectiveSpectrum.top.{u_1, u_2} x₂)
…[truncated]
```

## c=121783 CategoryTheory.ShortComplex.moduleCat_exact_iff  [theorem; Mathlib.Algebra.Homology.ShortComplex.ModuleCat]  L1 defeq_inst n=736 spans=74/21
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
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

## c=54087 CFC.rpow_rpow  [theorem; Mathlib.Analysis.SpecialFunctions.ContinuousFunctionalCalculus.Rpow.Basic]  L0 defeq_inst n=351 spans=60/22
tries: [[0, 'defeq_inst']]
```
{x₀ : Type u_1} [PartialOrder x₀] [Ring x₀] [StarRing x₀] [TopologicalSpace x₀]
  [StarOrderedRing x₀] [Algebra ℝ x₀] [ContinuousFunctionalCalculus ℝ x₀ IsSelfAdjoint]
  [NonnegSpectrumClass ℝ x₀] [IsSemitopologicalRing x₀] [T2Space x₀] (x₁ : x₀) (x₂ x₃ : ℝ)
  (h₀ : x₂ ≠ 0) (h₁ : IsStrictlyPositive x₁ := by cfc_tac) : (x₁ ^ x₂) ^ x₃ = x₁ ^ (x₂ * x₃)
```

## c=566958 WithLp.volume_preserving_toLp  [theorem; Mathlib.MeasureTheory.Measure.Haar.InnerProductSpace]  L1 defeq_inst n=398 spans=48/19
tries: [[0, 'elab_error'], [1, 'defeq_inst']]
```
(x₀ : Type u_4) (x₁ : Type u_5) [NormedAddCommGroup x₀]
  [InnerProductSpace ℝ x₀] [MeasurableSpace x₀] [BorelSpace x₀] [FiniteDimensional ℝ x₀]
  [NormedAddCommGroup x₁] [InnerProductSpace ℝ x₁] [MeasurableSpace x₁] [BorelSpace x₁]
  [FiniteDimensional ℝ x₁] :
  MeasureTheory.MeasurePreserving (α := x₀ × x₁) (WithLp.toLp 2) MeasureTheory.MeasureSpace.volume
    MeasureTheory.MeasureSpace.volume
```

## c=139445 CochainComplex.acyclic_truncGE_iff  [theorem; Mathlib.Algebra.Homology.Embedding.CochainComplex]  L1 defeq_inst n=391 spans=43/14
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
{x₀ : Type u_2}
  [CategoryTheory.Category.{u_3, u_2} x₀] [CategoryTheory.Limits.HasZeroMorphisms.{u_3, u_2} x₀]
  [CategoryTheory.Limits.HasZeroObject.{u_3, u_2} x₀] (x₁ : CochainComplex.{u_3, u_2, 0} x₀ ℤ)
  [∀ (x₂ : ℤ), HomologicalComplex.HasHomology x₁ x₂] (x₃ x₄ : ℤ) (h₀ : x₃ + 1 = x₄ := by lia) :
  HomologicalComplex.Acyclic (CochainComplex.truncGE x₁ x₄) ↔ CochainComplex.IsLE x₁ x₃
```

## c=460900 SSet.prodStdSimplex.pairingCore.isIndex_succ  [theorem; Mathlib.AlgebraicTopology.SimplicialSet.AnodyneExtensions.UnionProd]  L2 defeq_inst n=1342 spans=152/59
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'defeq_inst']]
```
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

## c=143862 CompHausLike.const_comp  [theorem; Mathlib.Topology.Category.CompHausLike.Basic]  L1 defeq_inst n=496 spans=66/17
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
{x₀ : TopCat.{u} → Prop} {x₁ x₂ x₃ : CompHausLike x₀}
  (x₄ : ↑(CompHausLike.toTop (P := x₀) x₁)) (x₅ : x₁ ⟶ x₃) :
  CompHausLike.const (P := x₀) x₂ x₄ ≫ x₅ =
    CompHausLike.const (P := x₀) x₂
      ((CategoryTheory.ConcreteCategory.hom (FC := fun (x_scmdb0 x_scmdb1 : CompHausLike x₀) ↦
          C(↑(CompHausLike.toTop (P := x₀) x_scmdb0), ↑(CompHausLike.toTop (P := x₀) x_scmdb1)))
          (CC := fun (x_scmdb2 : CompHausLike x₀) ↦ ↑(CompHausLike.toTop (P := x₀) x_scmdb2)) x₅)
        x₄)
```

## c=151962 ContMDiff.add_section  [theorem; Mathlib.Geometry.Manifold.VectorBundle.ContMDiffSection]  L1 defeq_inst n=985 spans=173/36
tries: [[0, 'elab_error'], [1, 'defeq_inst']]
```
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

## c=455202 RingHom.surjective_iff_epi_and_finite  [theorem; Mathlib.Algebra.Category.Ring.Epi]  L1 defeq_inst n=322 spans=37/12
tries: [[0, 'mismatch'], [1, 'defeq_inst']]
```
{x₀ x₁ : CommRingCat.{u_1}} {x₂ : x₀ ⟶ x₁} :
  Function.Surjective (α := ↑x₀) (β := ↑x₁)
      ⇑(CategoryTheory.ConcreteCategory.hom (FC := fun (x_scmdb0 x_scmdb1 : CommRingCat.{u_1}) ↦
          ↑x_scmdb0 →+* ↑x_scmdb1) (CC := CommRingCat.carrier) x₂) ↔
    CategoryTheory.Epi x₂ ∧ RingHom.Finite (CommRingCat.Hom.hom x₂)
```

## c=190893 FiniteField.bijective_frobeniusAlgHom_pow  [theorem; Mathlib.FieldTheory.Finite.Basic]  L1 defeq_inst n=266 spans=48/14
tries: [[0, 'elab_error'], [1, 'defeq_inst']]
```
(x₀ : Type u_1) [Field x₀] [Fintype x₀]
  (x₁ : Type u_3) [Field x₁] [Algebra x₀ x₁] [Finite x₁] :
  Function.Bijective.{1, u_3 + 1} (β := x₁ →ₐ[x₀] x₁) fun (x₂ : Fin (Module.finrank x₀ x₁)) ↦
    HPow.hPow (α := x₁ →ₐ[x₀] x₁) (FiniteField.frobeniusAlgHom x₀ x₁) ↑x₂
```

## c=157360 ContinuousLinearMap.rTensor_comp_commIsometry  [theorem; Mathlib.Analysis.InnerProductSpace.TensorProduct]  L3 defeq_inst n=1591 spans=128/32
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'defeq_inst']]
```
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

## c=114991 CategoryTheory.Pretriangulated.Opposite.UnopUnopCommShift.iso_inv_app  [theorem; Mathlib.CategoryTheory.Triangulated.Opposite.OpOp]  L1 defeq_inst n=1543 spans=107/40
tries: [[0, 'elab_error'], [1, 'defeq_inst']]
```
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

## c=340242 Mathlib.Tactic.NoncommRing.nat_lit_mul_eq_nsmul  [theorem; Mathlib.Tactic.NoncommRing]  L0 defeq_inst n=122 spans=23/8
tries: [[0, 'defeq_inst']]
```
{x₀ : Type u_1} [NonAssocSemiring x₀]
  (x₁ : x₀) (x₂ : ℕ) [Nat.AtLeastTwo x₂] : OfNat.ofNat x₂ * x₁ = OfNat.ofNat x₂ • x₁
```

## c=461967 SchwartzMap.eLpNorm_le_seminorm  [theorem; Mathlib.Analysis.Distribution.SchwartzSpace.Basic]  L0 defeq_inst n=577 spans=87/28
tries: [[0, 'defeq_inst']]
```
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

## c=433249 ProbabilityTheory.stronglyMeasurable_uncurry_gaussianPDFReal  [theorem; Mathlib.Probability.Distributions.Gaussian.Real]  L0 defeq_inst n=144 spans=23/11
tries: [[0, 'defeq_inst']]
```
:
  MeasureTheory.StronglyMeasurable fun (x₀ : ℝ × ℝ≥0 × ℝ) ↦
    match x₀ with
    | (x₂, x₃, x₄) => ProbabilityTheory.gaussianPDFReal x₂ x₃ x₄
```

## c=250246 IsPurelyInseparable.injective_restrictDomain  [theorem; Mathlib.FieldTheory.PurelyInseparable.Basic]  L1 defeq_inst n=338 spans=63/17
tries: [[0, 'elab_error'], [1, 'defeq_inst']]
```
(x₀ : Type u) (x₁ : Type v) [Field x₀]
  [Field x₁] [Algebra x₀ x₁] [IsPurelyInseparable x₀ x₁] (x₂ : Type u_1) (x₃ : Type u_2)
  [CommSemiring x₂] [Algebra x₂ x₀] [Algebra x₂ x₁] [CommRing x₃] [IsReduced x₃] [Algebra x₂ x₃]
  [IsScalarTower x₂ x₀ x₁] :
  Function.Injective (α := x₁ →ₐ[x₂] x₃) (β := x₀ →ₐ[x₂] x₃) (AlgHom.domRestrict x₀)
```

## c=15165 AdicCompletion.val_add  [theorem; Mathlib.RingTheory.AdicCompletion.Basic]  L4 defeq_inst n=4865 spans=358/110
tries: [[0, 'binder_info_mismatch'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'elab_error'], [4, 'defeq_inst']]
```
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
                  (HPow.hPow.{u_1, 0, u_1} x₁ x_scmdb0) Top.top.{u_4})) ↦
        ∀ {x_scmdb2 x_scmdb3 : ℕ} (x_scmdb4 : LE.le.{0} x_scmdb2 x_scmdb3),
          Eq.{u_4 + 1}
            (DFunLike.coe.{u_4 + 1, u_4 + 1, u_4 + 1} (F :=
              LinearMap.{u_1, u_1, u_4, u_4} (RingHom.id.{u_1} x₀)
                (HasQuotient.Quotient.{u_4, u_4} x₂
                  (HSMul.hSMul.{u_1, u_4, u_4} (β := Submodule.{u_1, u_4} x₀ x₂)
                    (HPow.hPow.{u_1, 0, u_1} x₁ x_scmdb3) Top.top.{u_4}))
                (H
…[truncated]
```

## c=93793 CategoryTheory.Limits.Types.isPushout_of_isPullback_of_mono  [theorem; Mathlib.CategoryTheory.Limits.Types.Pushouts]  L0 defeq_inst n=840 spans=121/29
tries: [[0, 'defeq_inst']]
```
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

## c=471730 Set.one_le_ncard_insert  [theorem; Mathlib.Data.Set.Card]  L0 defeq_inst n=119 spans=20/5
tries: [[0, 'defeq_inst']]
```
{x₀ : Type u_1} (x₁ : x₀) (x₂ : Set x₀)
  (h₀ : Set.Finite x₂ := by toFinite_tac) : 1 ≤ Set.ncard (Insert.insert x₁ x₂)
```

## c=400585 OfNat.ofNat_ne_zero  [theorem; Mathlib.Algebra.CharZero.Defs]  L3 defeq_inst n=141 spans=20/6
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'defeq_inst']]
```
{x₀ : Type u_1} [AddMonoidWithOne.{u_1} x₀] [CharZero.{u_1} x₀] (x₁ : ℕ)
  [Nat.AtLeastTwo x₁] : Ne.{u_1 + 1} (OfNat.ofNat.{u_1} x₁) (0 : x₀)
```


# stmt|elab_error

## c=545849 Traversable.naturality'  [theorem; Mathlib.Control.Traversable.Lemmas]  L6 elab_error n=898 spans=112/14
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  x₀ x₃
has type
  Type u
of sort `Type (u + 1)` but is expected to have type
  x₁ ?m.1
of sort `Type u` in the application
  (fun {x₆} => x₄.app x₆) (x₀ x₃)
```
{x₀ : Type u → Type u} [inst_scmdb0 : Traversable.{u} x₀]
  [@LawfulTraversable.{u} x₀ inst_scmdb0] {x₁ x₂ : Type u → Type u}
  [inst_scmdb1 : Applicative.{u, u} x₁] [@LawfulApplicative.{u, u} x₁ inst_scmdb1]
  [inst_scmdb2 : Applicative.{u, u} x₂] [@LawfulApplicative.{u, u} x₂ inst_scmdb2] {x₃ : Type u}
  (x₄ : @ApplicativeTransformation.{u, u, u} x₁ inst_scmdb1 x₂ inst_scmdb2) (x₅ : x₀ (x₁ x₃)) :
  @Eq.{u + 1} (x₂ (x₀ x₃))
    ((@fun {x₆ : Type u} ↦
        @ApplicativeTransformation.app.{u, u, u} x₁ inst_scmdb1 x₂ inst_scmdb2 x₄ x₆)
      (x₀ x₃) (@sequence.{u} x₀ x₃ x₁ inst_scmdb1 inst_scmdb0 x₅))
    (@sequence.{u} x₀ x₃ x₂ inst_scmdb2 inst_scmdb0
      (@Functor.map.{u, u} x₀ (@Traversable.toFunctor.{u} x₀ inst_scmdb0) (x₁ x₃) (x₂ x₃)
        ((@fun {x₇ : Type u} ↦
            @ApplicativeTransformation.app.{u, u, u} x₁ inst_scmdb1 x₂ inst_scmdb2 x₄ x₇)
          x₃)
        x₅))
```

## c=15183 AdicCompletion.val_sum_apply  [theorem; Mathlib.RingTheory.AdicCompletion.Basic]  L6 elab_error n=138092 spans=9121/2505
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: failed to synthesize instance of type class
  AddCommMonoid
    { x_scmdb1 //
      ∀ {x_scmdb2 x_scmdb3 : ℕ} (x_scmdb4 : x_scmdb2 ≤ x_scmdb3),
        (AdicCompletion.transitionMap x₁ x₂ x_scmdb4) (x_scmdb1 x_scmdb3) = x_scmdb1 x_scmdb2 }

Hint: Type class instance resolution failures can be inspec
```
{x₀ : Type u_1} [inst_scmdb0 : CommRing.{u_1} x₀]
  {x₁ :
    @Ideal.{u_1} x₀
      (@CommSemiring.toSemiring.{u_1} x₀ (@CommRing.toCommSemiring.{u_1} x₀ inst_scmdb0))}
  {x₂ : Type u_4} [inst_scmdb1 : AddCommGroup.{u_4} x₂]
  [inst_scmdb2 :
    @Module.{u_1, u_4} x₀ x₂
      (@CommSemiring.toSemiring.{u_1} x₀ (@CommRing.toCommSemiring.{u_1} x₀ inst_scmdb0))
      (@AddCommGroup.toAddCommMonoid.{u_4} x₂ inst_scmdb1)]
  {x₃ : Type u_6} (x₄ : Finset.{u_6} x₃)
  (x₅ : x₃ → @AdicCompletion.{u_1, u_4} x₀ inst_scmdb0 x₁ x₂ inst_scmdb1 inst_scmdb2) (x₆ : Nat) :
  @Eq.{u_4 + 1}
    (@HasQuotient.Quotient.{u_4, u_4} x₂
      (@Submodule.{u_1, u_4} x₀ x₂
        (@CommSemiring.toSemiring.{u_1} x₀ (@CommRing.toCommSemiring.{u_1} x₀ inst_scmdb0))
        (@AddCommGroup.toAddCommMonoid.{u_4} x₂ inst_scmdb1) inst_scmdb2)
      (@Submodule.hasQuotient.{u_1, u_4} x₀ x₂ (@CommRing.toRing.{u_1} x₀ inst_scmdb0) inst_scmdb1
        inst_scmdb2)
      (@HSMul.hSMul.{u_1, u_4, u_4}
        (@Ideal.{u_1} x₀
          (@CommSemiring.toSemiring.{u_1} x₀ (@CommRing.toCommSemiring.{u_1} x₀ inst_scmdb0)))
        (@Submodule.{u_1, u_4} x₀ x₂
          (@CommSemiring.toSemiring.{u_1} x₀ (@CommRing.toCommSemiring.{u_1} x₀ inst_scmdb0))
          (@AddCommGroup.toAddCommMonoid.{u_4} x₂ inst_scmdb1) inst_scmdb2)
        (@Submodule.{u_1, u_4} x₀ x₂
          (@CommSemiring.toSemiring.{u_1} x₀ (@CommRing.toCommSemiring.{u_1} x₀ inst_scmdb0))
          (@AddCommGroup.toAddCommMonoid.{u_4} x₂ inst_scmdb1) inst_scmdb2)
        (@instHSMul.{u_1, u_4}
          (@Ideal.{u_1} x₀
            (@CommSemiring.toSemiring.{u_1} x₀ (@CommRing.toCommSemiring.{u_1} x₀ inst_scmdb0)))
          (@Submodule.{u_1, u_4} x₀ x₂
            (@CommSemiring.toSemiring.{u_1} x₀ (@CommRing.toCommSemiring.{u_1} x₀ inst_scmdb0))
            (@AddCommGroup.toAddCommMonoid.{u_4} x₂ inst_scmdb1) inst_scmdb2)
          (@Submodule.instSMul.{u_1, u_1, u_4} x₀
            (@CommSemiring.toSemiring.{u_1} x₀ (@CommRing.toCommSemiring.{u_1} x₀ inst_scmdb0)) x₀
            (@CommSemiring.toSemiring.{u_1} x₀ (@CommRing.toCommSemiring.{u_1} x₀ inst_scmdb0))
            (@Semiring.toModule.{u_1} x₀
              (@CommSemiring.toSemiring.{u_1} x₀ (@CommRing.toCommSemiring.{u_1} x₀ inst_scmdb0)))
            x₂ (@AddCommGroup.toAddCommMonoid.{u_4} x₂ inst_scmdb1) inst_scmdb2 inst_scmdb2
            (@Hausdorffification._proof_1.{u_1, u_4} x₀ inst_scmdb0 x₂ inst_scmdb1 inst_scmdb2)))
        (@HPow.hPow.{u_1, 0, u_1}
          (@Id
…[truncated]
```

## c=38640 ApplicativeTransformation.preserves_map'  [theorem; Mathlib.Control.Traversable.Basic]  L6 elab_error n=933 spans=115/14
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  x₄
has type
  Type u
of sort `Type (u + 1)` but is expected to have type
  x₀ ?m.1
of sort `Type v` in the application
  (fun {x₆} => x₂.app x₆) x₄
```
{x₀ : Type u → Type v}
  [inst_scmdb0 : Applicative.{u, v} x₀] {x₁ : Type u → Type w} [inst_scmdb1 : Applicative.{u, w} x₁]
  (x₂ : @ApplicativeTransformation.{u, v, w} x₀ inst_scmdb0 x₁ inst_scmdb1)
  [@LawfulApplicative.{u, v} x₀ inst_scmdb0] [@LawfulApplicative.{u, w} x₁ inst_scmdb1]
  {x₃ x₄ : Type u} (x₅ : x₃ → x₄) :
  @Eq.{max (v + 1) (w + 1)} (x₀ x₃ → x₁ x₄)
    (@Function.comp.{v + 1, v + 1, w + 1} (x₀ x₃) (x₀ x₄) (x₁ x₄)
      ((@fun {x₆ : Type u} ↦
          @ApplicativeTransformation.app.{u, v, w} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₆)
        x₄)
      (@Functor.map.{u, v} x₀ (@Applicative.toFunctor.{u, v} x₀ inst_scmdb0) x₃ x₄ x₅))
    (@Function.comp.{v + 1, w + 1, w + 1} (x₀ x₃) (x₁ x₃) (x₁ x₄)
      (@Functor.map.{u, w} x₁ (@Applicative.toFunctor.{u, w} x₁ inst_scmdb1) x₃ x₄ x₅)
      ((@fun {x₇ : Type u} ↦
          @ApplicativeTransformation.app.{u, v, w} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₇)
        x₃))
```

## c=57499 CategoryTheory.Abelian.SpectralObject.SpectralSequence.HomologyData.kf_w  [theorem; Mathlib.Algebra.Homology.SpectralObject.SpectralSequence]  L6 elab_error n=16119 spans=1448/195
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Unknown identifier `_proof_27`

Note: It is not possible to treat `_proof_27` as an implicitly bound variable here because the `autoImplicit` option is set to `false`.
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  [inst_scmdb1 : @CategoryTheory.Abelian.{v_1, u_1} x₀ inst_scmdb0]
  [inst_scmdb2 : Preorder.{u_2} x₁]
  (x₃ :
    @CategoryTheory.Abelian.SpectralObject.{u_1, u_2, v_1, u_2} x₀ x₁ inst_scmdb0
      (@Preorder.smallCategory.{u_2} x₁ inst_scmdb2) inst_scmdb1)
  {x₄ : Int → ComplexShape.{u_3} x₂} {x₅ : Int}
  (x₆ :
    @CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.{u_2, u_3} x₁ x₂ inst_scmdb2 x₄
      x₅)
  (x₇ x₈ : Int)
  (h₀ :
    @Eq.{1} Int
      (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₇
        (@OfNat.ofNat.{0} Int (nat_lit 1) (@instOfNat (nat_lit 1))))
      x₈)
  (h₁ : @LE.le.{0} Int Int.instLEInt x₅ x₇) (x₉ x₁₀ : x₂) (x₁₁ x₁₂ x₁₃ x₁₄ x₁₅ : x₁)
  (h₂ :
    @Eq.{u_2 + 1} x₁ x₁₁
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₀.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₈ x₉ (@_proof_27 x₅ x₇ x₈ h₀ h₁)))
  (h₃ :
    @Eq.{u_2 + 1} x₁ x₁₂
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₀.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₇ x₉ (@_proof_28 x₅ x₇ x₈ h₀ h₁)))
  (h₄ :
    @Eq.{u_2 + 1} x₁ x₁₃
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₁.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₉))
  (h₅ :
    @Eq.{u_2 + 1} x₁ x₁₄
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₂.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₉))
  (h₆ :
    @Eq.{u_2 + 1} x₁ x₁₅
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.i₃.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₇ x₉ (@_proof_28 x₅ x₇ x₈ h₀ h₁)))
  (x₁₆ x₁₇ x₁₈ : Int)
  (h₇ :
    @Eq.{1} Int x₁₇
      (@CategoryTheory.Abelian.SpectralObject.SpectralSequenceDataCore.deg.{u_2, u_3} x₁ x₂
        inst_scmdb2 x₄ x₅ x₆ x₉))
  (h₈ :
    @Eq.{1} Int
      (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₁₆
        (@OfNat.ofNat.{0} Int (nat_lit 1) (@instOfNat (nat_lit 1))))
      x₁₇ := by
    lia)
  (h₉ :
    @Eq.{1} Int
      (@HAdd.hAdd.{0, 0, 0} Int Int Int (@instHAdd.{0} Int Int.instAdd) x₁₇
        (@OfNat.ofNat.{0} Int (nat_lit 1) (@instOfNat (nat_lit 1))))
      x₁₈ := by
    lia) :
  @Eq.{v_1 + 1}
    (@Quiver.Hom.{v_1, u_1} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v_1, u_1} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v_1, u_1} x₀ inst_scmdb0))
      (@CategoryTheory.Abelian.SpectralObject.E.{v_1, u
…[truncated]
```

## c=82725 CategoryTheory.Idempotents.Karoubi.sum_hom  [theorem; Mathlib.CategoryTheory.Idempotents.Karoubi]  L6 elab_error n=1310 spans=96/19
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: failed to synthesize instance of type class
  AddCommMonoid (x₁.Hom x₂)

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
```
{x₀ : Type u_1}
  [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  [inst_scmdb1 : @CategoryTheory.Preadditive.{v_1, u_1} x₀ inst_scmdb0]
  {x₁ x₂ : @CategoryTheory.Idempotents.Karoubi.{v_1, u_1} x₀ inst_scmdb0} {x₃ : Type u_2}
  (x₄ : Finset.{u_2} x₃)
  (x₅ :
    x₃ →
      @Quiver.Hom.{v_1, max u_1 v_1} (@CategoryTheory.Idempotents.Karoubi.{v_1, u_1} x₀ inst_scmdb0)
        (@CategoryTheory.CategoryStruct.toQuiver.{v_1, max u_1 v_1}
          (@CategoryTheory.Idempotents.Karoubi.{v_1, u_1} x₀ inst_scmdb0)
          (@CategoryTheory.Category.toCategoryStruct.{v_1, max u_1 v_1}
            (@CategoryTheory.Idempotents.Karoubi.{v_1, u_1} x₀ inst_scmdb0)
            (@CategoryTheory.Idempotents.Karoubi.instCategory.{v_1, u_1} x₀ inst_scmdb0)))
        x₁ x₂) :
  @Eq.{v_1 + 1}
    (@Quiver.Hom.{v_1, u_1} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v_1, u_1} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v_1, u_1} x₀ inst_scmdb0))
      (@CategoryTheory.Idempotents.Karoubi.X.{v_1, u_1} x₀ inst_scmdb0 x₁)
      (@CategoryTheory.Idempotents.Karoubi.X.{v_1, u_1} x₀ inst_scmdb0 x₂))
    (@CategoryTheory.Idempotents.Karoubi.Hom.f.{v_1, u_1} x₀ inst_scmdb0 x₁ x₂ (∑ x₆ ∈ x₄, x₅ x₆))
    (∑ x₇ ∈ x₄, @CategoryTheory.Idempotents.Karoubi.Hom.f.{v_1, u_1} x₀ inst_scmdb0 x₁ x₂ (x₅ x₇))
```

## c=108160 CategoryTheory.NatTrans.app_sum  [theorem; Mathlib.CategoryTheory.Preadditive.FunctorCategory]  L6 elab_error n=1631 spans=126/20
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: failed to synthesize instance of type class
  AddCommMonoid (CategoryTheory.NatTrans x₂ x₃)

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
```
{x₀ : Type u_1} {x₁ : Type u_2}
  [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀]
  [inst_scmdb1 : CategoryTheory.Category.{v_2, u_2} x₁]
  [inst_scmdb2 : @CategoryTheory.Preadditive.{v_2, u_2} x₁ inst_scmdb1]
  {x₂ x₃ : @CategoryTheory.Functor.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1}
  {x₄ : Type u_3} (x₅ : Finset.{u_3} x₄) (x₆ : x₀)
  (x₇ :
    x₄ →
      @Quiver.Hom.{max u_1 v_2, max (max (max u_1 u_2) v_1) v_2}
        (@CategoryTheory.Functor.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1)
        (@CategoryTheory.CategoryStruct.toQuiver.{max u_1 v_2, max (max (max u_1 u_2) v_1) v_2}
          (@CategoryTheory.Functor.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1)
          (@CategoryTheory.Category.toCategoryStruct.{max u_1 v_2, max (max (max u_1 u_2) v_1) v_2}
            (@CategoryTheory.Functor.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1)
            (@CategoryTheory.Functor.category.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1)))
        x₂ x₃) :
  @Eq.{v_2 + 1}
    (@Quiver.Hom.{v_2, u_2} x₁
      (@CategoryTheory.CategoryStruct.toQuiver.{v_2, u_2} x₁
        (@CategoryTheory.Category.toCategoryStruct.{v_2, u_2} x₁ inst_scmdb1))
      (@CategoryTheory.Functor.obj.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₆)
      (@CategoryTheory.Functor.obj.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1 x₃ x₆))
    (@CategoryTheory.NatTrans.app.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₃
      (∑ x₈ ∈ x₅, x₇ x₈) x₆)
    (∑ x₉ ∈ x₅,
      @CategoryTheory.NatTrans.app.{v_1, v_2, u_1, u_2} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₃ (x₇ x₉)
        x₆)
```

## c=545850 Traversable.naturality_pf  [theorem; Mathlib.Control.Traversable.Lemmas]  L6 elab_error n=1001 spans=130/14
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  x₄
has type
  Type u
of sort `Type (u + 1)` but is expected to have type
  x₁ ?m.1
of sort `Type u` in the application
  (fun {x₇} => x₅.app x₇) x₄
```
{x₀ : Type u → Type u} [inst_scmdb0 : Traversable.{u} x₀]
  [@LawfulTraversable.{u} x₀ inst_scmdb0] {x₁ x₂ : Type u → Type u}
  [inst_scmdb1 : Applicative.{u, u} x₁] [@LawfulApplicative.{u, u} x₁ inst_scmdb1]
  [inst_scmdb2 : Applicative.{u, u} x₂] [@LawfulApplicative.{u, u} x₂ inst_scmdb2] {x₃ x₄ : Type u}
  (x₅ : @ApplicativeTransformation.{u, u, u} x₁ inst_scmdb1 x₂ inst_scmdb2) (x₆ : x₃ → x₁ x₄) :
  @Eq.{u + 1} (x₀ x₃ → x₂ (x₀ x₄))
    (@Traversable.traverse.{u} x₀ inst_scmdb0 x₂ inst_scmdb2 x₃ x₄
      (@Function.comp.{u + 1, u + 1, u + 1} x₃ (x₁ x₄) (x₂ x₄)
        ((@fun {x₇ : Type u} ↦
            @ApplicativeTransformation.app.{u, u, u} x₁ inst_scmdb1 x₂ inst_scmdb2 x₅ x₇)
          x₄)
        x₆))
    (@Function.comp.{u + 1, u + 1, u + 1} (x₀ x₃) (x₁ (x₀ x₄)) (x₂ (x₀ x₄))
      ((@fun {x₈ : Type u} ↦
          @ApplicativeTransformation.app.{u, u, u} x₁ inst_scmdb1 x₂ inst_scmdb2 x₅ x₈)
        (x₀ x₄))
      (@Traversable.traverse.{u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₃ x₄ x₆))
```

## c=178371 Equiv.naturality  [theorem; Mathlib.Control.Traversable.Equiv]  L6 elab_error n=1003 spans=134/14
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  x₁ x₈
has type
  Type u
of sort `Type (u + 1)` but is expected to have type
  x₄ ?m.1
of sort `Type u` in the application
  (fun {x₁₁} => x₆.app x₁₁) (x₁ x₈)
```
{x₀ x₁ : Type u → Type u}
  (x₂ : (x₃ : Type u) → Equiv.{u + 1, u + 1} (x₀ x₃) (x₁ x₃)) [inst_scmdb0 : Traversable.{u} x₀]
  [@LawfulTraversable.{u} x₀ inst_scmdb0] {x₄ x₅ : Type u → Type u}
  [inst_scmdb1 : Applicative.{u, u} x₄] [inst_scmdb2 : Applicative.{u, u} x₅]
  [@LawfulApplicative.{u, u} x₄ inst_scmdb1] [@LawfulApplicative.{u, u} x₅ inst_scmdb2]
  (x₆ : @ApplicativeTransformation.{u, u, u} x₄ inst_scmdb1 x₅ inst_scmdb2) {x₇ x₈ : Type u}
  (x₉ : x₇ → x₄ x₈) (x₁₀ : x₁ x₇) :
  @Eq.{u + 1} (x₅ (x₁ x₈))
    ((@fun {x₁₁ : Type u} ↦
        @ApplicativeTransformation.app.{u, u, u} x₄ inst_scmdb1 x₅ inst_scmdb2 x₆ x₁₁)
      (x₁ x₈) (@Equiv.traverse.{u} x₀ x₁ x₂ inst_scmdb0 x₄ inst_scmdb1 x₇ x₈ x₉ x₁₀))
    (@Equiv.traverse.{u} x₀ x₁ x₂ inst_scmdb0 x₅ inst_scmdb2 x₇ x₈
      (@Function.comp.{u + 1, u + 1, u + 1} x₇ (x₄ x₈) (x₅ x₈)
        ((@fun {x₁₂ : Type u} ↦
            @ApplicativeTransformation.app.{u, u, u} x₄ inst_scmdb1 x₅ inst_scmdb2 x₆ x₁₂)
          x₈)
        x₉)
      x₁₀)
```

## c=188972 Fin.pi_lex_lt_cons_cons  [theorem; Mathlib.Order.Fin.Tuple]  L6 elab_error n=2847 spans=341/135
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Type mismatch
  x₈
has type
  x₁ x₁₄.succ → x₁ x₁₄.succ → Prop
but is expected to have type
  x₁ i✝.succ → Prop
```
{x₀ : Nat}
  {x₁ :
    Fin
        (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
          (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))) →
      Type u_1}
  {x₂ x₃ :
    x₁
      (@OfNat.ofNat.{0}
        (Fin
          (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
            (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
        (nat_lit 0)
        (@Fin.instOfNat
          (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
            (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))
          (@instNeZeroNatHAdd_1 x₀ (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))
            (@Nat.instNeZeroSucc (@OfNat.ofNat.{0} Nat (nat_lit 0) (instOfNatNat (nat_lit 0)))))
          (nat_lit 0)))}
  {x₄ x₆ : (x₇ : Fin x₀) → x₁ (@Fin.succ x₀ x₇)}
  (x₈ : {x₉ : Fin (Nat.succ x₀)} → x₁ x₉ → x₁ x₉ → Prop) :
  Iff
    (@Pi.Lex.{0, u_1} (Fin (Nat.succ x₀)) x₁
      (fun (x₁₀ x₁₁ : Fin (Nat.succ x₀)) ↦
        @LT.lt.{0} (Fin (Nat.succ x₀)) (@instLTFin (Nat.succ x₀)) x₁₀ x₁₁)
      x₈ (@Fin.cons.{u_1 + 1} x₀ x₁ x₂ x₄) (@Fin.cons.{u_1 + 1} x₀ x₁ x₃ x₆))
    (Or
      (@x₈
        (@OfNat.ofNat.{0}
          (Fin
            (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
              (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
          (nat_lit 0)
          (@Fin.instOfNat
            (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
              (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))
            (@instNeZeroNatHAdd_1 x₀ (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))
              (@Nat.instNeZeroSucc (@OfNat.ofNat.{0} Nat (nat_lit 0) (instOfNatNat (nat_lit 0)))))
            (nat_lit 0)))
        x₂ x₃)
      (And
        (@Eq.{u_1 + 1}
          (x₁
            (@OfNat.ofNat.{0}
              (Fin
                (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                  (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
              (nat_lit 0)
              (@Fin.instOfNat
                (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                  (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))
                (@instNeZeroNatHAdd_1 x₀
                  (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))
                  (@Nat.instNeZeroSucc
                    
…[truncated]
```

## c=534478 Sum.naturality  [theorem; Mathlib.Control.Traversable.Instances]  L6 elab_error n=865 spans=109/14
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  x₀ ⊕ x₅
has type
  Type u
of sort `Type (u + 1)` but is expected to have type
  x₁ ?m.1
of sort `Type u` in the application
  (fun {x₈} => x₃.app x₈) (x₀ ⊕ x₅)
```
{x₀ : Type u} {x₁ x₂ : Type u → Type u}
  [inst_scmdb0 : Applicative.{u, u} x₁] [inst_scmdb1 : Applicative.{u, u} x₂]
  [@LawfulApplicative.{u, u} x₂ inst_scmdb1] [@LawfulApplicative.{u, u} x₁ inst_scmdb0]
  (x₃ : @ApplicativeTransformation.{u, u, u} x₁ inst_scmdb0 x₂ inst_scmdb1) {x₄ : Type u_1}
  {x₅ : Type u} (x₆ : x₄ → x₁ x₅) (x₇ : Sum.{u, u_1} x₀ x₄) :
  @Eq.{u + 1} (x₂ (Sum.{u, u} x₀ x₅))
    ((@fun {x₈ : Type u} ↦
        @ApplicativeTransformation.app.{u, u, u} x₁ inst_scmdb0 x₂ inst_scmdb1 x₃ x₈)
      (Sum.{u, u} x₀ x₅) (@Sum.traverse.{u, u_1} x₀ x₁ inst_scmdb0 x₄ x₅ x₆ x₇))
    (@Sum.traverse.{u, u_1} x₀ x₂ inst_scmdb1 x₄ x₅
      (@Function.comp.{u_1 + 1, u + 1, u + 1} x₄ (x₁ x₅) (x₂ x₅)
        ((@fun {x₉ : Type u} ↦
            @ApplicativeTransformation.app.{u, u, u} x₁ inst_scmdb0 x₂ inst_scmdb1 x₃ x₉)
          x₅)
        x₆)
      x₇)
```

## c=219041 HasMFDerivAt.inv'  [theorem; Mathlib.Geometry.Manifold.MFDeriv.SpecificFunctions]  L6 elab_error n=52401 spans=3107/745
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'binder_info_mismatch'], [6, 'elab_error']]
err: Could not find a model with corners for `x₆`.

Hint: failures to find a model with corners can be debugged with the command `set_option trace.Elab.DiffGeo.MDiff true`.
```
{x₀ : Type u_1}
  [inst_scmdb0 : NontriviallyNormedField.{u_1} x₀] {x₁ : Type u_2}
  [inst_scmdb1 : NormedAddCommGroup.{u_2} x₁]
  [inst_scmdb2 :
    @NormedSpace.{u_1, u_2} x₀ x₁ (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)
      (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₁ inst_scmdb1)]
  {x₂ : Type u_3} [inst_scmdb3 : TopologicalSpace.{u_3} x₂]
  {x₃ : @ModelWithCorners.{u_1, u_2, u_3} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2 x₂ inst_scmdb3}
  {x₄ : Type u_4} [inst_scmdb4 : TopologicalSpace.{u_4} x₄]
  [inst_scmdb5 : @ChartedSpace.{u_3, u_4} x₂ inst_scmdb3 x₄ inst_scmdb4] {x₅ : x₄} {x₆ : Type u_21}
  [inst_scmdb6 : NormedDivisionRing.{u_21} x₆]
  [inst_scmdb7 :
    @NormedAlgebra.{u_1, u_21} x₀ x₆ (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)
      (@NormedRing.toSeminormedRing.{u_21} x₆
        (@NormedDivisionRing.toNormedRing.{u_21} x₆ inst_scmdb6))]
  {x₇ : x₄ → x₆}
  {x₈ :
    @ContinuousLinearMap.{u_1, u_1, u_2, u_21} x₀ x₀
      (@DivisionSemiring.toSemiring.{u_1} x₀
        (@Semifield.toDivisionSemiring.{u_1} x₀
          (@Field.toSemifield.{u_1} x₀
            (@NormedField.toField.{u_1} x₀
              (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)))))
      (@DivisionSemiring.toSemiring.{u_1} x₀
        (@Semifield.toDivisionSemiring.{u_1} x₀
          (@Field.toSemifield.{u_1} x₀
            (@NormedField.toField.{u_1} x₀
              (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)))))
      (@RingHom.id.{u_1} x₀
        (@Semiring.toNonAssocSemiring.{u_1} x₀
          (@DivisionSemiring.toSemiring.{u_1} x₀
            (@Semifield.toDivisionSemiring.{u_1} x₀
              (@Field.toSemifield.{u_1} x₀
                (@NormedField.toField.{u_1} x₀
                  (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)))))))
      (@TangentSpace.{u_2, u_1, u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2 x₂ inst_scmdb3
        x₃ x₄ inst_scmdb4 inst_scmdb5 x₅)
      (@instTopologicalSpaceTangentSpace.{u_2, u_1, u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1
        inst_scmdb2 x₂ inst_scmdb3 x₃ x₄ inst_scmdb4 inst_scmdb5 x₅)
      (@AddCommGroup.toAddCommMonoid.{u_2}
        (@TangentSpace.{u_2, u_1, u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2 x₂ inst_scmdb3
          x₃ x₄ inst_scmdb4 inst_scmdb5 x₅)
        (@instAddCommGroupTangentSpace.{u_2, u_1, u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1
          inst_scmdb2 x₂ inst_scmdb3 x₃ x₄ inst_scmdb4 inst_scmdb5 
…[truncated]
```

## c=219068 HasMFDerivWithinAt.inv'  [theorem; Mathlib.Geometry.Manifold.MFDeriv.SpecificFunctions]  L6 elab_error n=52427 spans=3113/746
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'binder_info_mismatch'], [6, 'elab_error']]
err: Could not find a model with corners for `x₇`.

Hint: failures to find a model with corners can be debugged with the command `set_option trace.Elab.DiffGeo.MDiff true`.
```
{x₀ : Type u_1}
  [inst_scmdb0 : NontriviallyNormedField.{u_1} x₀] {x₁ : Type u_2}
  [inst_scmdb1 : NormedAddCommGroup.{u_2} x₁]
  [inst_scmdb2 :
    @NormedSpace.{u_1, u_2} x₀ x₁ (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)
      (@NormedAddCommGroup.toSeminormedAddCommGroup.{u_2} x₁ inst_scmdb1)]
  {x₂ : Type u_3} [inst_scmdb3 : TopologicalSpace.{u_3} x₂]
  {x₃ : @ModelWithCorners.{u_1, u_2, u_3} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2 x₂ inst_scmdb3}
  {x₄ : Type u_4} [inst_scmdb4 : TopologicalSpace.{u_4} x₄]
  [inst_scmdb5 : @ChartedSpace.{u_3, u_4} x₂ inst_scmdb3 x₄ inst_scmdb4] {x₅ : Set.{u_4} x₄}
  {x₆ : x₄} {x₇ : Type u_21} [inst_scmdb6 : NormedDivisionRing.{u_21} x₇]
  [inst_scmdb7 :
    @NormedAlgebra.{u_1, u_21} x₀ x₇ (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)
      (@NormedRing.toSeminormedRing.{u_21} x₇
        (@NormedDivisionRing.toNormedRing.{u_21} x₇ inst_scmdb6))]
  {x₈ : x₄ → x₇}
  {x₉ :
    @ContinuousLinearMap.{u_1, u_1, u_2, u_21} x₀ x₀
      (@DivisionSemiring.toSemiring.{u_1} x₀
        (@Semifield.toDivisionSemiring.{u_1} x₀
          (@Field.toSemifield.{u_1} x₀
            (@NormedField.toField.{u_1} x₀
              (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)))))
      (@DivisionSemiring.toSemiring.{u_1} x₀
        (@Semifield.toDivisionSemiring.{u_1} x₀
          (@Field.toSemifield.{u_1} x₀
            (@NormedField.toField.{u_1} x₀
              (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)))))
      (@RingHom.id.{u_1} x₀
        (@Semiring.toNonAssocSemiring.{u_1} x₀
          (@DivisionSemiring.toSemiring.{u_1} x₀
            (@Semifield.toDivisionSemiring.{u_1} x₀
              (@Field.toSemifield.{u_1} x₀
                (@NormedField.toField.{u_1} x₀
                  (@NontriviallyNormedField.toNormedField.{u_1} x₀ inst_scmdb0)))))))
      (@TangentSpace.{u_2, u_1, u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2 x₂ inst_scmdb3
        x₃ x₄ inst_scmdb4 inst_scmdb5 x₆)
      (@instTopologicalSpaceTangentSpace.{u_2, u_1, u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1
        inst_scmdb2 x₂ inst_scmdb3 x₃ x₄ inst_scmdb4 inst_scmdb5 x₆)
      (@AddCommGroup.toAddCommMonoid.{u_2}
        (@TangentSpace.{u_2, u_1, u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1 inst_scmdb2 x₂ inst_scmdb3
          x₃ x₄ inst_scmdb4 inst_scmdb5 x₆)
        (@instAddCommGroupTangentSpace.{u_2, u_1, u_3, u_4} x₀ inst_scmdb0 x₁ inst_scmdb1
          inst_scmdb2 x₂ inst_scmdb3 x₃ x₄ inst
…[truncated]
```

## c=320645 List.Nat.antidiagonalTuple_pairwise_pi_lex  [theorem; Mathlib.Data.Fin.Tuple.NatAntidiagonal]  L6 elab_error n=311 spans=56/18
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Type mismatch
  fun x₄ x₅ x₆ => x₅ < x₆
has type
  Fin x₀ → ℕ → ℕ → Prop
but is expected to have type
  ℕ → ℕ → Prop
the following variables have been introduced by the implicit lambda feature
  i✝ : Fin x₀
you can disable implicit lambdas using `@` or writing a lambda expression with `{}` or `[]` b
```
:
  ∀ (x₀ x₁ : Nat),
    @List.Pairwise.{0} (Fin x₀ → Nat)
      (@Pi.Lex.{0, 0} (Fin x₀) (fun (x_scmdb1 : Fin x₀) ↦ Nat)
        (fun (x₂ x₃ : Fin x₀) ↦ @LT.lt.{0} (Fin x₀) (@instLTFin x₀) x₂ x₃)
        fun (x₄ : Fin x₀) (x₅ x₆ : Nat) ↦ @LT.lt.{0} Nat instLTNat x₅ x₆)
      (List.Nat.antidiagonalTuple x₀ x₁)
```

## c=321415 List.Vector.inductionOn_cons  [theorem; Mathlib.Data.Vector.Basic]  L6 elab_error n=1016 spans=154/27
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Type mismatch
  fun x_scmdb0 x_scmdb1 => x₁ x_scmdb1
has type
  (x_scmdb0 : ℕ) → List.Vector x₀ x_scmdb0 → Sort u_6
but is expected to have type
  List.Vector x₀ n✝ → Sort u_6
the following variables have been introduced by the implicit lambda feature
  n✝ : ℕ
you can disable implicit lambdas using 
```
{x₀ : Type u_1}
  {x₁ : {x₂ : Nat} → List.Vector.{u_1} x₀ x₂ → Sort u_6} {x₃ : Nat} (x₄ : x₀)
  (x₅ : List.Vector.{u_1} x₀ x₃)
  (x₆ :
    @x₁ (@OfNat.ofNat.{0} Nat (nat_lit 0) (instOfNatNat (nat_lit 0))) (@List.Vector.nil.{u_1} x₀))
  (x₇ :
    {x₈ : Nat} →
      {x₉ : x₀} →
        {x₁₀ : List.Vector.{u_1} x₀ x₈} →
          @x₁ x₈ x₁₀ → @x₁ (Nat.succ x₈) (@List.Vector.cons.{u_1} x₀ x₈ x₉ x₁₀)) :
  @Eq.{u_6} (@x₁ (Nat.succ x₃) (@List.Vector.cons.{u_1} x₀ x₃ x₄ x₅))
    (@List.Vector.inductionOn.{u_1, u_6} x₀
      (fun (x_scmdb0 : Nat) (x_scmdb1 : List.Vector.{u_1} x₀ x_scmdb0) ↦ @x₁ x_scmdb0 x_scmdb1)
      (Nat.succ x₃) (@List.Vector.cons.{u_1} x₀ x₃ x₄ x₅) x₆
      fun {x₁₁ : Nat} {x₁₂ : x₀} {x₁₃ : List.Vector.{u_1} x₀ x₁₁} ↦ @x₇ x₁₁ x₁₂ x₁₃)
    (@x₇ x₃ x₄ x₅
      (@List.Vector.inductionOn.{u_1, u_6} x₀
        (fun (x_scmdb2 : Nat) (x_scmdb3 : List.Vector.{u_1} x₀ x_scmdb2) ↦ @x₁ x_scmdb2 x_scmdb3) x₃
        x₅ x₆ fun {x₁₄ : Nat} {x₁₅ : x₀} {x₁₆ : List.Vector.{u_1} x₀ x₁₄} ↦ @x₇ x₁₄ x₁₅ x₁₆))
```

## c=321534 List.Vector.naturality  [theorem; Mathlib.Data.Vector.Basic]  L6 elab_error n=866 spans=108/15
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  List.Vector x₅ x₀
has type
  Type u
of sort `Type (u + 1)` but is expected to have type
  x₁ ?m.1
of sort `Type u` in the application
  (fun {x₈} => x₃.app x₈) (List.Vector x₅ x₀)
```
{x₀ : Nat} {x₁ x₂ : Type u → Type u}
  [inst_scmdb0 : Applicative.{u, u} x₁] [inst_scmdb1 : Applicative.{u, u} x₂]
  [@LawfulApplicative.{u, u} x₂ inst_scmdb1] [@LawfulApplicative.{u, u} x₁ inst_scmdb0]
  (x₃ : @ApplicativeTransformation.{u, u, u} x₁ inst_scmdb0 x₂ inst_scmdb1) {x₄ x₅ : Type u}
  (x₆ : x₄ → x₁ x₅) (x₇ : List.Vector.{u} x₄ x₀) :
  @Eq.{u + 1} (x₂ (List.Vector.{u} x₅ x₀))
    ((@fun {x₈ : Type u} ↦
        @ApplicativeTransformation.app.{u, u, u} x₁ inst_scmdb0 x₂ inst_scmdb1 x₃ x₈)
      (List.Vector.{u} x₅ x₀) (@List.Vector.traverse.{u} x₀ x₁ inst_scmdb0 x₄ x₅ x₆ x₇))
    (@List.Vector.traverse.{u} x₀ x₂ inst_scmdb1 x₄ x₅
      (@Function.comp.{u + 1, u + 1, u + 1} x₄ (x₁ x₅) (x₂ x₅)
        ((@fun {x₉ : Type u} ↦
            @ApplicativeTransformation.app.{u, u, u} x₁ inst_scmdb0 x₂ inst_scmdb1 x₃ x₉)
          x₅)
        x₆)
      x₇)
```

## c=623217 _private.Mathlib.AlgebraicGeometry.StructureSheaf.0.AlgebraicGeometry.StructureSheaf.toBasicOpenₗ_mk  [theorem; Mathlib.AlgebraicGeometry.StructureSheaf]  L6 elab_error n=82392 spans=4876/1616
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Unknown identifier `AlgebraicGeometry.StructureSheaf.toBasicOpenₗ_mk._simp_1`
```
{x₀ x₁ : Type u}
  [inst_scmdb0 : CommRing.{u} x₀] [inst_scmdb1 : AddCommGroup.{u} x₁]
  [inst_scmdb2 :
    @Module.{u, u} x₀ x₁
      (@CommSemiring.toSemiring.{u} x₀ (@CommRing.toCommSemiring.{u} x₀ inst_scmdb0))
      (@AddCommGroup.toAddCommMonoid.{u} x₁ inst_scmdb1)]
  (x₂ : x₀) (x₃ : x₁)
  (x₄ :
    ↥(@Submonoid.powers.{u} x₀
        (@Semiring.toMonoid.{u} x₀
          (@CommSemiring.toSemiring.{u} x₀ (@CommRing.toCommSemiring.{u} x₀ inst_scmdb0)))
        x₂)) :
  @Eq.{u + 1}
    (@CategoryTheory.Functor.obj.{u, u, u, u + 1}
      (Opposite.{u + 1}
        (@TopologicalSpace.Opens.{u}
          (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
          (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))))
      (@CategoryTheory.Category.opposite.{u, u}
        (@TopologicalSpace.Opens.{u}
          (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
          (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0)))
        (@Preorder.smallCategory.{u}
          (@TopologicalSpace.Opens.{u}
            (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
            (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0)))
          (@PartialOrder.toPreorder.{u}
            (@TopologicalSpace.Opens.{u}
              (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
              (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0)))
            (@TopologicalSpace.Opens.instPartialOrder.{u}
              (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
              (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))))))
      (Type u) CategoryTheory.types.{u}
      (@CategoryTheory.ObjectProperty.FullSubcategory.obj.{u, u + 1}
        (@CategoryTheory.Functor.{u, u, u, u + 1}
          (Opposite.{u + 1}
            (@TopologicalSpace.Opens.{u}
              (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
              (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))))
          (@CategoryTheory.Category.opposite.{u, u}
            (@TopologicalSpace.Opens.{u}
              (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
              (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0)))
            (
…[truncated]
```

## c=369514 ModuleCat.hom_sum  [theorem; Mathlib.Algebra.Category.ModuleCat.Basic]  L6 elab_error n=1400 spans=137/29
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: failed to synthesize instance of type class
  AddCommMonoid (x₁.Hom x₂)

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
```
{x₀ : Type u} [inst_scmdb0 : Ring.{u} x₀]
  {x₁ x₂ : @ModuleCat.{v, u} x₀ inst_scmdb0} {x₃ : Type u_1}
  (x₄ :
    x₃ →
      @Quiver.Hom.{v, max u (v + 1)} (@ModuleCat.{v, u} x₀ inst_scmdb0)
        (@CategoryTheory.CategoryStruct.toQuiver.{v, max u (v + 1)}
          (@ModuleCat.{v, u} x₀ inst_scmdb0)
          (@CategoryTheory.Category.toCategoryStruct.{v, max u (v + 1)}
            (@ModuleCat.{v, u} x₀ inst_scmdb0) (@ModuleCat.moduleCategory.{v, u} x₀ inst_scmdb0)))
        x₁ x₂)
  (x₅ : Finset.{u_1} x₃) :
  @Eq.{v + 1}
    (@LinearMap.{u, u, v, v} x₀ x₀ (@Ring.toSemiring.{u} x₀ inst_scmdb0)
      (@Ring.toSemiring.{u} x₀ inst_scmdb0)
      (@RingHom.id.{u} x₀
        (@Semiring.toNonAssocSemiring.{u} x₀ (@Ring.toSemiring.{u} x₀ inst_scmdb0)))
      (@ModuleCat.carrier.{v, u} x₀ inst_scmdb0 x₁) (@ModuleCat.carrier.{v, u} x₀ inst_scmdb0 x₂)
      (@AddCommGroup.toAddCommMonoid.{v} (@ModuleCat.carrier.{v, u} x₀ inst_scmdb0 x₁)
        (@ModuleCat.isAddCommGroup.{v, u} x₀ inst_scmdb0 x₁))
      (@AddCommGroup.toAddCommMonoid.{v} (@ModuleCat.carrier.{v, u} x₀ inst_scmdb0 x₂)
        (@ModuleCat.isAddCommGroup.{v, u} x₀ inst_scmdb0 x₂))
      (@ModuleCat.isModule.{v, u} x₀ inst_scmdb0 x₁) (@ModuleCat.isModule.{v, u} x₀ inst_scmdb0 x₂))
    (@ModuleCat.Hom.hom.{v, u} x₀ inst_scmdb0 x₁ x₂ (∑ x₆ ∈ x₅, x₄ x₆))
    (∑ x₇ ∈ x₅, @ModuleCat.Hom.hom.{v, u} x₀ inst_scmdb0 x₁ x₂ (x₄ x₇))
```

## c=380329 Multiset.naturality  [theorem; Mathlib.Data.Multiset.Functor]  L6 elab_error n=937 spans=105/14
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  Multiset x₄
has type
  Type u_1
of sort `Type (u_1 + 1)` but is expected to have type
  x₀ ?m.1
of sort `Type u_1` in the application
  (fun {x₇} => x₂.app x₇) (Multiset x₄)
```
{x₀ x₁ : Type u_1 → Type u_1} [inst_scmdb0 : Applicative.{u_1, u_1} x₀]
  [inst_scmdb1 : Applicative.{u_1, u_1} x₁]
  [inst_scmdb2 : @CommApplicative.{u_1, u_1} x₀ inst_scmdb0]
  [inst_scmdb3 : @CommApplicative.{u_1, u_1} x₁ inst_scmdb1]
  (x₂ : @ApplicativeTransformation.{u_1, u_1, u_1} x₀ inst_scmdb0 x₁ inst_scmdb1) {x₃ x₄ : Type u_1}
  (x₅ : x₃ → x₀ x₄) (x₆ : Multiset.{u_1} x₃) :
  @Eq.{u_1 + 1} (x₁ (Multiset.{u_1} x₄))
    ((@fun {x₇ : Type u_1} ↦
        @ApplicativeTransformation.app.{u_1, u_1, u_1} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₇)
      (Multiset.{u_1} x₄) (@Multiset.traverse.{u_1} x₀ inst_scmdb0 inst_scmdb2 x₃ x₄ x₅ x₆))
    (@Multiset.traverse.{u_1} x₁ inst_scmdb1 inst_scmdb3 x₃ x₄
      (@Function.comp.{u_1 + 1, u_1 + 1, u_1 + 1} x₃ (x₀ x₄) (x₁ x₄)
        ((@fun {x₈ : Type u_1} ↦
            @ApplicativeTransformation.app.{u_1, u_1, u_1} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₈)
          x₄)
        x₅)
      x₆)
```

## c=402979 Option.naturality  [theorem; Mathlib.Control.Traversable.Instances]  L6 elab_error n=848 spans=102/14
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Application type mismatch: The argument
  Option x₄
has type
  Type u
of sort `Type (u + 1)` but is expected to have type
  x₀ ?m.1
of sort `Type u` in the application
  (fun {x₇} => x₂.app x₇) (Option x₄)
```
{x₀ x₁ : Type u → Type u} [inst_scmdb0 : Applicative.{u, u} x₀]
  [inst_scmdb1 : Applicative.{u, u} x₁] [@LawfulApplicative.{u, u} x₁ inst_scmdb1]
  (x₂ : @ApplicativeTransformation.{u, u, u} x₀ inst_scmdb0 x₁ inst_scmdb1)
  [@LawfulApplicative.{u, u} x₀ inst_scmdb0] {x₃ : Type u_1} {x₄ : Type u} (x₅ : x₃ → x₀ x₄)
  (x₆ : Option.{u_1} x₃) :
  @Eq.{u + 1} (x₁ (Option.{u} x₄))
    ((@fun {x₇ : Type u} ↦
        @ApplicativeTransformation.app.{u, u, u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₇)
      (Option.{u} x₄) (@Option.traverse.{u, u, u_1} x₀ inst_scmdb0 x₃ x₄ x₅ x₆))
    (@Option.traverse.{u, u, u_1} x₁ inst_scmdb1 x₃ x₄
      (@Function.comp.{u_1 + 1, u + 1, u + 1} x₃ (x₀ x₄) (x₁ x₄)
        ((@fun {x₈ : Type u} ↦
            @ApplicativeTransformation.app.{u, u, u} x₀ inst_scmdb0 x₁ inst_scmdb1 x₂ x₈)
          x₄)
        x₅)
      x₆)
```

## c=448853 RelIso.coe_fn_mk  [theorem; Mathlib.Order.RelIso.Basic]  L6 elab_error n=1480 spans=136/22
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Type mismatch
  h₀
has type
  ∀ ⦃x₅ x₆ : x₀⦄, x₃ (x₄ x₅) (x₄ x₆) ↔ x₂ x₅ x₆
but is expected to have type
  x₃ (x₄ a✝) (x₄ b✝) ↔ x₂ a✝ b✝
the following variables have been introduced by the implicit lambda feature
  a✝ : x₀
  b✝ : x₀
you can disable implicit lambdas using `@` or writing a lambda expr
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : x₀ → x₀ → Prop}
  {x₃ : x₁ → x₁ → Prop} (x₄ : Equiv.{u_1 + 1, u_2 + 1} x₀ x₁)
  (h₀ :
    ∀ ⦃x₅ x₆ : x₀⦄,
      Iff
        (x₃
          (@DFunLike.coe.{max (u_1 + 1) (u_2 + 1), u_1 + 1, u_2 + 1}
            (Equiv.{u_1 + 1, u_2 + 1} x₀ x₁) x₀ (fun (x_scmdb0 : x₀) ↦ x₁)
            (@EquivLike.toFunLike.{max (u_1 + 1) (u_2 + 1), u_1 + 1, u_2 + 1}
              (Equiv.{u_1 + 1, u_2 + 1} x₀ x₁) x₀ x₁
              (@Equiv.instEquivLike.{u_1 + 1, u_2 + 1} x₀ x₁))
            x₄ x₅)
          (@DFunLike.coe.{max (u_1 + 1) (u_2 + 1), u_1 + 1, u_2 + 1}
            (Equiv.{u_1 + 1, u_2 + 1} x₀ x₁) x₀ (fun (x_scmdb0 : x₀) ↦ x₁)
            (@EquivLike.toFunLike.{max (u_1 + 1) (u_2 + 1), u_1 + 1, u_2 + 1}
              (Equiv.{u_1 + 1, u_2 + 1} x₀ x₁) x₀ x₁
              (@Equiv.instEquivLike.{u_1 + 1, u_2 + 1} x₀ x₁))
            x₄ x₆))
        (x₂ x₅ x₆)) :
  @Eq.{max (u_1 + 1) (u_2 + 1)} (x₀ → x₁)
    (@DFunLike.coe.{max (u_1 + 1) (u_2 + 1), u_1 + 1, u_2 + 1} (@RelIso.{u_1, u_2} x₀ x₁ x₂ x₃) x₀
      (fun (x_scmdb2 : x₀) ↦ x₁) (@RelIso.instFunLike.{u_1, u_2} x₀ x₁ x₂ x₃)
      (@RelIso.mk.{u_1, u_2} x₀ x₁ x₂ x₃ x₄ h₀))
    (@DFunLike.coe.{max (u_1 + 1) (u_2 + 1), u_1 + 1, u_2 + 1} (Equiv.{u_1 + 1, u_2 + 1} x₀ x₁) x₀
      (fun (x_scmdb2 : x₀) ↦ x₁)
      (@EquivLike.toFunLike.{max (u_1 + 1) (u_2 + 1), u_1 + 1, u_2 + 1}
        (Equiv.{u_1 + 1, u_2 + 1} x₀ x₁) x₀ x₁ (@Equiv.instEquivLike.{u_1 + 1, u_2 + 1} x₀ x₁))
      x₄)
```

## c=450436 Rep.sum_hom  [theorem; Mathlib.RepresentationTheory.Rep.Basic]  L6 elab_error n=1586 spans=171/27
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: failed to synthesize instance of type class
  AddCommMonoid (x₂.Hom x₃)

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
```
{x₀ : Type u} {x₁ : Type v} [inst_scmdb0 : Semiring.{u} x₀]
  [inst_scmdb1 : Monoid.{v} x₁] {x₂ x₃ : @Rep.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1}
  {x₄ : Type u'}
  (x₅ :
    x₄ →
      @Quiver.Hom.{w, max (max u v) (w + 1)} (@Rep.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1)
        (@CategoryTheory.CategoryStruct.toQuiver.{w, max (max u v) (w + 1)}
          (@Rep.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1)
          (@CategoryTheory.Category.toCategoryStruct.{w, max (max u v) (w + 1)}
            (@Rep.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1)
            (@Rep.instCategory.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1)))
        x₂ x₃)
  (x₆ : Finset.{u'} x₄) :
  @Eq.{w + 1}
    (@Representation.IntertwiningMap.{u, v, w, w} x₀ x₁
      (@Rep.V.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 x₂)
      (@Rep.V.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 x₃) inst_scmdb0 inst_scmdb1
      (@AddCommGroup.toAddCommMonoid.{w} (@Rep.V.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 x₂)
        (@Rep.hV1.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 x₂))
      (@AddCommGroup.toAddCommMonoid.{w} (@Rep.V.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 x₃)
        (@Rep.hV1.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 x₃))
      (@Rep.hV2.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 x₂)
      (@Rep.hV2.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 x₃)
      (@Rep.ρ.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 x₂)
      (@Rep.ρ.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 x₃))
    (@Rep.Hom.hom.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 x₂ x₃ (∑ x₇ ∈ x₆, x₅ x₇))
    (∑ x₈ ∈ x₆, @Rep.Hom.hom.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 x₂ x₃ (x₅ x₈))
```

## c=461195 SSet.stdSimplex.not_hasDimensionLT  [theorem; Mathlib.AlgebraicTopology.SimplicialSet.StdSimplex]  L6 elab_error n=546 spans=30/18
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Invalid field `not_hasDimensionLT`: The environment does not contain `CategoryTheory.Functor.not_hasDimensionLT`, so it is not possible to project the field `not_hasDimensionLT` from an expression
  SSet.stdSimplex
of type `SimplexCategory ⥤ SSet`
```
(x₀ : Nat) :
  autoParam.{0}
      (SSet.HasDimensionLT.{u}
        (@CategoryTheory.Functor.obj.{0, u, 0, u + 1} SimplexCategory SimplexCategory.smallCategory
          SSet.{u}
          (@CategoryTheory.Functor.category.{0, u, 0, u + 1} (Opposite.{1} SimplexCategory)
            (@CategoryTheory.Category.opposite.{0, 0} SimplexCategory SimplexCategory.smallCategory)
            (Type u) CategoryTheory.types.{u})
          SSet.stdSimplex.{u} (SimplexCategory.mk x₀))
        x₀)
      SSet.stdSimplex.not_hasDimensionLT._auto_1 →
    False
```

## c=463874 SemimoduleCat.hom_sum  [theorem; Mathlib.Algebra.Category.ModuleCat.Semi]  L6 elab_error n=1210 spans=114/22
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: failed to synthesize instance of type class
  AddCommMonoid (x₁.Hom x₂)

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
```
{x₀ : Type u} [inst_scmdb0 : Semiring.{u} x₀]
  {x₁ x₂ : @SemimoduleCat.{v, u} x₀ inst_scmdb0} {x₃ : Type u_1}
  (x₄ :
    x₃ →
      @Quiver.Hom.{v, max u (v + 1)} (@SemimoduleCat.{v, u} x₀ inst_scmdb0)
        (@CategoryTheory.CategoryStruct.toQuiver.{v, max u (v + 1)}
          (@SemimoduleCat.{v, u} x₀ inst_scmdb0)
          (@CategoryTheory.Category.toCategoryStruct.{v, max u (v + 1)}
            (@SemimoduleCat.{v, u} x₀ inst_scmdb0)
            (@SemimoduleCat.moduleCategory.{v, u} x₀ inst_scmdb0)))
        x₁ x₂)
  (x₅ : Finset.{u_1} x₃) :
  @Eq.{v + 1}
    (@LinearMap.{u, u, v, v} x₀ x₀ inst_scmdb0 inst_scmdb0
      (@RingHom.id.{u} x₀ (@Semiring.toNonAssocSemiring.{u} x₀ inst_scmdb0))
      (@SemimoduleCat.carrier.{v, u} x₀ inst_scmdb0 x₁)
      (@SemimoduleCat.carrier.{v, u} x₀ inst_scmdb0 x₂)
      (@SemimoduleCat.isAddCommMonoid.{v, u} x₀ inst_scmdb0 x₁)
      (@SemimoduleCat.isAddCommMonoid.{v, u} x₀ inst_scmdb0 x₂)
      (@SemimoduleCat.isModule.{v, u} x₀ inst_scmdb0 x₁)
      (@SemimoduleCat.isModule.{v, u} x₀ inst_scmdb0 x₂))
    (@SemimoduleCat.Hom.hom.{v, u} x₀ inst_scmdb0 x₁ x₂ (∑ x₆ ∈ x₅, x₄ x₆))
    (∑ x₇ ∈ x₅, @SemimoduleCat.Hom.hom.{v, u} x₀ inst_scmdb0 x₁ x₂ (x₄ x₇))
```

## c=481560 SimpleGraph.two_mul_card_edgeFinset  [theorem; Mathlib.Combinatorics.SimpleGraph.DegreeSum]  L6 elab_error n=746 spans=89/27
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: failed to synthesize instance of type class
  DecidablePred fun x₂ => SimpleGraph.two_mul_card_edgeFinset.match_1 (fun x₃ => Prop) x₂ fun x₄ x₅ => x₁.Adj x₄ x₅

Hint: Type class instance resolution failures can be inspected with the `set_option trace.Meta.synthInstance true` command.
```
{x₀ : Type u} (x₁ : SimpleGraph.{u} x₀)
  [inst_scmdb0 : Fintype.{u} x₀]
  [inst_scmdb1 : @DecidableRel.{u + 1, u + 1} x₀ x₀ (@SimpleGraph.Adj.{u} x₀ x₁)] :
  @Eq.{1} Nat
    (@HMul.hMul.{0, 0, 0} Nat Nat Nat (@instHMul.{0} Nat instMulNat)
      (@OfNat.ofNat.{0} Nat (nat_lit 2) (instOfNatNat (nat_lit 2)))
      (@Finset.card.{u} (Sym2.{u} x₀)
        (@SimpleGraph.edgeFinset.{u} x₀ x₁
          (@SimpleGraph.fintypeEdgeSet.{u} x₀ x₁ (@Sym2.instFintype.{u} x₀ inst_scmdb0)
            inst_scmdb1))))
    (@Finset.card.{u} (Prod.{u, u} x₀ x₀)
      {x₂ : Prod.{u, u} x₀ x₀ |
        @SimpleGraph.two_mul_card_edgeFinset.match_1.{u, 1} x₀ (fun (x₃ : Prod.{u, u} x₀ x₀) ↦ Prop)
          x₂ fun (x₄ x₅ : x₀) ↦ @SimpleGraph.Adj.{u} x₀ x₁ x₄ x₅})
```

## c=530181 Submodule.toSubalgebra_mk  [theorem; Mathlib.Algebra.Algebra.Subalgebra.Basic]  L6 elab_error n=6386 spans=507/107
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]
err: Type mismatch
  h₁
has type
  ∀ (x₃ x₄ : x₁), x₃ ∈ x₂ → x₄ ∈ x₂ → x₃ * x₄ ∈ x₂
but is expected to have type
  a✝ ∈ ↑x₂ → b✝ ∈ ↑x₂ → a✝ * b✝ ∈ ↑x₂
the following variables have been introduced by the implicit lambda feature
  a✝ : x₁
  b✝ : x₁
you can disable implicit lambdas using `@` or writing a la
```
{x₀ : Type u_1} {x₁ : Type u_2}
  [inst_scmdb0 : CommSemiring.{u_1} x₀] [inst_scmdb1 : Semiring.{u_2} x₁]
  [inst_scmdb2 : @Algebra.{u_1, u_2} x₀ x₁ inst_scmdb0 inst_scmdb1]
  (x₂ :
    @Submodule.{u_1, u_2} x₀ x₁ (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0)
      (@Semiring.toAddCommMonoid.{u_2} x₁ inst_scmdb1)
      (@Algebra.toModule.{u_1, u_2} x₀ x₁ inst_scmdb0 inst_scmdb1 inst_scmdb2))
  (h₀ :
    @Membership.mem.{u_2, u_2} x₁
      (@Submodule.{u_1, u_2} x₀ x₁ (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0)
        (@Semiring.toAddCommMonoid.{u_2} x₁ inst_scmdb1)
        (@Algebra.toModule.{u_1, u_2} x₀ x₁ inst_scmdb0 inst_scmdb1 inst_scmdb2))
      (@SetLike.instMembership.{u_2, u_2}
        (@Submodule.{u_1, u_2} x₀ x₁ (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0)
          (@Semiring.toAddCommMonoid.{u_2} x₁ inst_scmdb1)
          (@Algebra.toModule.{u_1, u_2} x₀ x₁ inst_scmdb0 inst_scmdb1 inst_scmdb2))
        x₁
        (@Submodule.setLike.{u_1, u_2} x₀ x₁ (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0)
          (@Semiring.toAddCommMonoid.{u_2} x₁ inst_scmdb1)
          (@Algebra.toModule.{u_1, u_2} x₀ x₁ inst_scmdb0 inst_scmdb1 inst_scmdb2)))
      x₂
      (@OfNat.ofNat.{u_2} x₁ (nat_lit 1)
        (@One.toOfNat1.{u_2} x₁
          (@AddMonoidWithOne.toOne.{u_2} x₁
            (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_2} x₁
              (@NonAssocSemiring.toAddCommMonoidWithOne.{u_2} x₁
                (@Semiring.toNonAssocSemiring.{u_2} x₁ inst_scmdb1)))))))
  (h₁ :
    ∀ (x₃ x₄ : x₁),
      @Membership.mem.{u_2, u_2} x₁
          (@Submodule.{u_1, u_2} x₀ x₁ (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0)
            (@Semiring.toAddCommMonoid.{u_2} x₁ inst_scmdb1)
            (@Algebra.toModule.{u_1, u_2} x₀ x₁ inst_scmdb0 inst_scmdb1 inst_scmdb2))
          (@SetLike.instMembership.{u_2, u_2}
            (@Submodule.{u_1, u_2} x₀ x₁ (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0)
              (@Semiring.toAddCommMonoid.{u_2} x₁ inst_scmdb1)
              (@Algebra.toModule.{u_1, u_2} x₀ x₁ inst_scmdb0 inst_scmdb1 inst_scmdb2))
            x₁
            (@Submodule.setLike.{u_1, u_2} x₀ x₁ (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0)
              (@Semiring.toAddCommMonoid.{u_2} x₁ inst_scmdb1)
              (@Algebra.toModule.{u_1, u_2} x₀ x₁ inst_scmdb0 inst_scmdb1 inst_scmdb2)))
          x₂ x₃ →
        @Membership.mem.{u_2, u_2} x₁
            (@Submodule.{u_1, u_2} x₀ x₁ (@CommSemiring.toSemiring.{u_1} x₀ inst_scmdb0)

…[truncated]
```


# stmt|exact

## c=94285 CategoryTheory.Limits.WalkingReflexivePair.leftCompReflexion_eq  [theorem; Mathlib.CategoryTheory.Limits.Shapes.Reflexive]  L6 exact n=760 spans=19/15
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'exact']]
```
:
  @Eq.{1}
    (CategoryTheory.Limits.WalkingReflexivePair.Hom CategoryTheory.Limits.WalkingReflexivePair.one
      CategoryTheory.Limits.WalkingReflexivePair.one)
    CategoryTheory.Limits.WalkingReflexivePair.Hom.leftCompReflexion
    (@CategoryTheory.CategoryStruct.comp.{0, 0} CategoryTheory.Limits.WalkingReflexivePair
      (@CategoryTheory.Category.toCategoryStruct.{0, 0} CategoryTheory.Limits.WalkingReflexivePair
        CategoryTheory.Limits.WalkingReflexivePair.category)
      CategoryTheory.Limits.WalkingReflexivePair.one CategoryTheory.Limits.WalkingReflexivePair.zero
      CategoryTheory.Limits.WalkingReflexivePair.one
      CategoryTheory.Limits.WalkingReflexivePair.Hom.left
      CategoryTheory.Limits.WalkingReflexivePair.Hom.reflexion)
```

## c=234842 Int.isClosedEmbedding_coe_rat  [theorem; Mathlib.Topology.Instances.Rat]  L1 exact n=46 spans=4/3
tries: [[0, 'elab_error'], [1, 'exact']]
```
: Topology.IsClosedEmbedding (Y := ℚ) Int.cast
```

## c=163228 Cubic.monic_of_d_eq_one'  [theorem; Mathlib.Algebra.CubicDiscriminant]  L0 exact n=68 spans=14/4
tries: [[0, 'exact']]
```
: Polynomial.Monic (Cubic.toPoly { a := 0, b := 0, c := 0, d := 1 })
```

## c=146594 Complex.exp_neg_pi_div_two_mul_I  [theorem; Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic]  L0 exact n=54 spans=12/9
tries: [[0, 'exact']]
```
: Complex.exp (-↑Real.pi / 2 * Complex.I) = -Complex.I
```

## c=447340 Real.range_sin  [theorem; Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic]  L0 exact n=37 spans=9/4
tries: [[0, 'exact']]
```
: Set.range Real.sin = Set.Icc (-1) 1
```

## c=445794 Real.cos_pi_div_five  [theorem; Mathlib.Analysis.SpecialFunctions.Trigonometric.Basic]  L0 exact n=39 spans=12/7
tries: [[0, 'exact']]
```
: Real.cos (Real.pi / 5) = (1 + √5) / 4
```

## c=94100 CategoryTheory.Limits.WalkingPair.equivBool_apply_right  [theorem; Mathlib.CategoryTheory.Limits.Shapes.BinaryProducts]  L0 exact n=100 spans=5/4
tries: [[0, 'exact']]
```
:
  CategoryTheory.Limits.WalkingPair.equivBool CategoryTheory.Limits.WalkingPair.right = Bool.false
```

## c=386150 Nat.Partrec.Code.primrec_pappAck_step  [theorem; Mathlib.Computability.Ackermann]  L0 exact n=39 spans=3/2
tries: [[0, 'exact']]
```
: Primrec Nat.Partrec.Code.pappAck.step
```

## c=387412 Nat.centralBinom_strictMono  [theorem; Mathlib.Data.Nat.Choose.Central]  L0 exact n=29 spans=3/2
tries: [[0, 'exact']]
```
: StrictMono Nat.centralBinom
```

## c=388689 Nat.fib_strictMonoOn  [theorem; Mathlib.Data.Nat.Fib.Basic]  L0 exact n=34 spans=6/3
tries: [[0, 'exact']]
```
: StrictMonoOn Nat.fib (Set.Ici 2)
```

## c=145534 Complex.Gammaℂ_one  [theorem; Mathlib.Analysis.SpecialFunctions.Gamma.Deligne]  L0 exact n=27 spans=8/4
tries: [[0, 'exact']]
```
: Complex.Gammaℂ 1 = 1 / ↑π
```

## c=447940 Real.surjOn_log  [theorem; Mathlib.Analysis.SpecialFunctions.Log.Basic]  L0 exact n=42 spans=7/4
tries: [[0, 'exact']]
```
: Set.SurjOn Real.log (Set.Ioi 0) Set.univ
```

## c=391257 Nat.prime_eleven  [theorem; Mathlib.Data.Nat.Prime.Defs]  L0 exact n=14 spans=3/1
tries: [[0, 'exact']]
```
: Nat.Prime 11
```

## c=412206 PNat.isUniformEmbedding_coe  [theorem; Mathlib.Topology.Instances.PNat]  L0 exact n=29 spans=3/2
tries: [[0, 'exact']]
```
: IsUniformEmbedding PNat.val
```

## c=233274 Int.addLeft_one_isCycle  [theorem; Mathlib.GroupTheory.Perm.Cycle.Basic]  L3 exact n=52 spans=6/3
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'exact']]
```
: Equiv.Perm.IsCycle.{0} (Equiv.addLeft.{0} (1 : ℤ))
```

## c=56534 Cardinal.univ_pos  [theorem; Mathlib.SetTheory.Ordinal.Univ]  L2 exact n=52 spans=4/2
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'exact']]
```
: LT.lt.{max (u + 2) (v + 1)} 0 Cardinal.univ.{u, v}
```

## c=446165 Real.exp_monotone  [theorem; Mathlib.Analysis.Complex.Exponential]  L0 exact n=19 spans=3/2
tries: [[0, 'exact']]
```
: Monotone Real.exp
```

## c=174884 EReal.bot_ne_zero  [theorem; Mathlib.Data.EReal.Basic]  L3 exact n=32 spans=5/3
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'exact']]
```
: Ne.{1} Bot.bot.{0} (0 : EReal)
```

## c=387822 Nat.descFactorial_eq_descFactorialBinary  [theorem; Mathlib.Data.Nat.Factorial.Basic]  L0 exact n=45 spans=3/3
tries: [[0, 'exact']]
```
: Nat.descFactorial = Nat.descFactorialBinary
```

## c=174395 ENat.gc_toENNReal_floor  [theorem; Mathlib.Algebra.Order.Floor.Extended]  L0 exact n=44 spans=4/3
tries: [[0, 'exact']]
```
: GaloisConnection ENat.toENNReal ENat.floor
```

## c=146190 Complex.conj_neg_I  [theorem; Mathlib.Data.Complex.Basic]  L0 exact n=42 spans=8/6
tries: [[0, 'exact']]
```
: (starRingEnd ℂ) (-Complex.I) = Complex.I
```

## c=447567 Real.sign_zero  [theorem; Mathlib.Data.Real.Sign]  L0 exact n=17 spans=5/2
tries: [[0, 'exact']]
```
: Real.sign 0 = 0
```

## c=174605 ENat.range_natCast  [theorem; Mathlib.Topology.Instances.ENat]  L1 exact n=51 spans=11/7
tries: [[0, 'elab_error'], [1, 'exact']]
```
: Eq (α := Set ℕ∞) (Set.range Nat.cast) (Set.Iio ⊤)
```

## c=384658 NNReal.continuous_sqrt  [theorem; Mathlib.Analysis.Real.Sqrt]  L0 exact n=25 spans=4/2
tries: [[0, 'exact']]
```
: Continuous ⇑NNReal.sqrt
```

## c=445507 Real.binEntropy_strictMonoOn  [theorem; Mathlib.Analysis.SpecialFunctions.BinaryEntropy]  L0 exact n=46 spans=8/4
tries: [[0, 'exact']]
```
: StrictMonoOn Real.binEntropy (Set.Icc 0 2⁻¹)
```


# stmt|mismatch

## c=390839 Nat.ofNat_pos  [theorem; Mathlib.Data.Nat.Cast.Order.Ring]  L6 mismatch n=796 spans=70/19
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'mismatch'], [4, 'elab_error'], [5, 'elab_error'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_3} [inst_scmdb0 : Semiring.{u_3} x₀]
  [inst_scmdb1 : PartialOrder.{u_3} x₀] [@IsOrderedRing.{u_3} x₀ inst_scmdb0 inst_scmdb1]
  [Nontrivial.{u_3} x₀] {x₁ : Nat} [inst_scmdb2 : Nat.AtLeastTwo x₁] :
  @LT.lt.{u_3} x₀ (@Preorder.toLT.{u_3} x₀ (@PartialOrder.toPreorder.{u_3} x₀ inst_scmdb1))
    (@OfNat.ofNat.{u_3} x₀ (nat_lit 0)
      (@Zero.toOfNat0.{u_3} x₀
        (@MulZeroClass.toZero.{u_3} x₀ (@instMulZeroClassOfSemiring.{u_3} x₀ inst_scmdb0))))
    (@OfNat.ofNat.{u_3} x₀ x₁
      (@instOfNatAtLeastTwo.{u_3} x₀ x₁
        (@AddMonoidWithOne.toNatCast.{u_3} x₀
          (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_3} x₀
            (@NonAssocSemiring.toAddCommMonoidWithOne.{u_3} x₀
              (@Semiring.toNonAssocSemiring.{u_3} x₀ inst_scmdb0))))
        inst_scmdb2))
```

## c=4766 AddConstMapClass.map_add_ofNat'  [theorem; Mathlib.Algebra.AddConstMap.Basic]  L6 mismatch n=1662 spans=162/38
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [inst_scmdb0 : FunLike.{u_1 + 1, u_2 + 1, u_3 + 1} x₀ x₁ x₂] {x₃ : x₂}
  [inst_scmdb1 : AddMonoidWithOne.{u_2} x₁] [inst_scmdb2 : AddMonoid.{u_3} x₂]
  [@AddConstMapClass.{u_1, u_2, u_3} x₀ x₁ x₂
      (@AddSemigroup.toAdd.{u_2} x₁
        (@AddMonoid.toAddSemigroup.{u_2} x₁ (@AddMonoidWithOne.toAddMonoid.{u_2} x₁ inst_scmdb1)))
      (@AddSemigroup.toAdd.{u_3} x₂ (@AddMonoid.toAddSemigroup.{u_3} x₂ inst_scmdb2))
      (@OfNat.ofNat.{u_2} x₁ (nat_lit 1)
        (@One.toOfNat1.{u_2} x₁ (@AddMonoidWithOne.toOne.{u_2} x₁ inst_scmdb1)))
      x₃ inst_scmdb0]
  (x₄ : x₀) (x₅ : x₁) (x₆ : Nat) [inst_scmdb3 : Nat.AtLeastTwo x₆] :
  @Eq.{u_3 + 1} x₂
    (@DFunLike.coe.{u_1 + 1, u_2 + 1, u_3 + 1} x₀ x₁ (fun (x_scmdb0 : x₁) ↦ x₂) inst_scmdb0 x₄
      (@HAdd.hAdd.{u_2, u_2, u_2} x₁ x₁ x₁
        (@instHAdd.{u_2} x₁
          (@AddSemigroup.toAdd.{u_2} x₁
            (@AddMonoid.toAddSemigroup.{u_2} x₁
              (@AddMonoidWithOne.toAddMonoid.{u_2} x₁ inst_scmdb1))))
        x₅
        (@OfNat.ofNat.{u_2} x₁ x₆
          (@instOfNatAtLeastTwo.{u_2} x₁ x₆ (@AddMonoidWithOne.toNatCast.{u_2} x₁ inst_scmdb1)
            inst_scmdb3))))
    (@HAdd.hAdd.{u_3, u_3, u_3} x₂ x₂ x₂
      (@instHAdd.{u_3} x₂
        (@AddSemigroup.toAdd.{u_3} x₂ (@AddMonoid.toAddSemigroup.{u_3} x₂ inst_scmdb2)))
      (@DFunLike.coe.{u_1 + 1, u_2 + 1, u_3 + 1} x₀ x₁ (fun (x_scmdb0 : x₁) ↦ x₂) inst_scmdb0 x₄ x₅)
      (@HSMul.hSMul.{0, u_3, u_3} Nat x₂ x₂
        (@instHSMul.{0, u_3} Nat x₂
          (@NSMul.toSMul.{u_3} x₂ (@AddMonoid.toNSMul.{u_3} x₂ inst_scmdb2)))
        (@OfNat.ofNat.{0} Nat x₆ (instOfNatNat x₆)) x₃))
```

## c=623152 _private.Mathlib.AlgebraicGeometry.StructureSheaf.0.AlgebraicGeometry.StructureSheaf.exists_le_iSup_basicOpen_and_smul_eq_smul_and_eq_const  [theorem; Mathlib.AlgebraicGeometry.StructureSheaf]  L6 mismatch n=45329 spans=2473/819
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (AlgebraicGeometry.PrimeSpectrum.Top.{u} #12 #10).1  ≠  PrimeSpectrum.{u} #12 (CommRing.toCommSemiring.{u} #12 #10)
```
{x₀ x₁ : Type u} [inst_scmdb0 : CommRing.{u} x₀] [inst_scmdb1 : AddCommGroup.{u} x₁]
  [inst_scmdb2 :
    @Module.{u, u} x₀ x₁
      (@CommSemiring.toSemiring.{u} x₀ (@CommRing.toCommSemiring.{u} x₀ inst_scmdb0))
      (@AddCommGroup.toAddCommMonoid.{u} x₁ inst_scmdb1)]
  (x₂ :
    @TopologicalSpace.Opens.{u}
      (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
      (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0)))
  (h₀ :
    @IsCompact.{u} (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
      (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
      (@SetLike.coe.{u, u}
        (@TopologicalSpace.Opens.{u}
          (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
          (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0)))
        (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
        (@TopologicalSpace.Opens.instSetLike.{u}
          (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
          (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0)))
        x₂))
  (x₃ :
    @CategoryTheory.Functor.obj.{u, u, u, u + 1}
      (Opposite.{u + 1}
        (@TopologicalSpace.Opens.{u}
          (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
          (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))))
      (@CategoryTheory.Category.opposite.{u, u}
        (@TopologicalSpace.Opens.{u}
          (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
          (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0)))
        (@Preorder.smallCategory.{u}
          (@TopologicalSpace.Opens.{u}
            (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
            (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0)))
          (@PartialOrder.toPreorder.{u}
            (@TopologicalSpace.Opens.{u}
              (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
              (TopCat.str.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0)))
            (@TopologicalSpace.Opens.instPartialOrder.{u}
              (TopCat.carrier.{u} (@AlgebraicGeometry.PrimeSpectrum.Top.{u} x₀ inst_scmdb0))
              (TopCat.str.{u} (@AlgebraicGeometr
…[truncated]
```

## c=390831 Nat.ofNat_lt  [theorem; Mathlib.Data.Nat.Cast.Order.Basic]  L6 mismatch n=1334 spans=128/39
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_1} [inst_scmdb0 : AddMonoidWithOne.{u_1} x₀]
  [inst_scmdb1 : PartialOrder.{u_1} x₀]
  [@AddLeftMono.{u_1} x₀
      (@AddSemigroup.toAdd.{u_1} x₀
        (@AddMonoid.toAddSemigroup.{u_1} x₀ (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0)))
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@ZeroLEOneClass.{u_1} x₀
      (@AddZero.toZero.{u_1} x₀
        (@AddZeroClass.toAddZero.{u_1} x₀
          (@AddMonoid.toAddZeroClass.{u_1} x₀
            (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0))))
      (@AddMonoidWithOne.toOne.{u_1} x₀ inst_scmdb0)
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@CharZero.{u_1} x₀ inst_scmdb0] {x₁ x₂ : Nat} [inst_scmdb2 : Nat.AtLeastTwo x₂]
  [inst_scmdb3 : Nat.AtLeastTwo x₁] :
  Iff
    (@LT.lt.{u_1} x₀ (@Preorder.toLT.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))
      (@OfNat.ofNat.{u_1} x₀ x₁
        (@instOfNatAtLeastTwo.{u_1} x₀ x₁ (@AddMonoidWithOne.toNatCast.{u_1} x₀ inst_scmdb0)
          inst_scmdb3))
      (@OfNat.ofNat.{u_1} x₀ x₂
        (@instOfNatAtLeastTwo.{u_1} x₀ x₂ (@AddMonoidWithOne.toNatCast.{u_1} x₀ inst_scmdb0)
          inst_scmdb2)))
    (@LT.lt.{0} Nat instLTNat (@OfNat.ofNat.{0} Nat x₁ (instOfNatNat x₁))
      (@OfNat.ofNat.{0} Nat x₂ (instOfNatNat x₂)))
```

## c=4782 AddConstMapClass.map_ofNat_add  [theorem; Mathlib.Algebra.AddConstMap.Basic]  L6 mismatch n=2139 spans=177/41
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [inst_scmdb0 : FunLike.{u_1 + 1, u_2 + 1, u_3 + 1} x₀ x₁ x₂]
  [inst_scmdb1 : AddCommMonoidWithOne.{u_2} x₁] [inst_scmdb2 : AddMonoidWithOne.{u_3} x₂]
  [@AddConstMapClass.{u_1, u_2, u_3} x₀ x₁ x₂
      (@AddCommMagma.toAdd.{u_2} x₁
        (@AddCommSemigroup.toAddCommMagma.{u_2} x₁
          (@AddCommMonoid.toAddCommSemigroup.{u_2} x₁
            (@AddCommMonoidWithOne.toAddCommMonoid.{u_2} x₁ inst_scmdb1))))
      (@AddSemigroup.toAdd.{u_3} x₂
        (@AddMonoid.toAddSemigroup.{u_3} x₂ (@AddMonoidWithOne.toAddMonoid.{u_3} x₂ inst_scmdb2)))
      (@OfNat.ofNat.{u_2} x₁ (nat_lit 1)
        (@One.toOfNat1.{u_2} x₁
          (@AddMonoidWithOne.toOne.{u_2} x₁
            (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_2} x₁ inst_scmdb1))))
      (@OfNat.ofNat.{u_3} x₂ (nat_lit 1)
        (@One.toOfNat1.{u_3} x₂ (@AddMonoidWithOne.toOne.{u_3} x₂ inst_scmdb2)))
      inst_scmdb0]
  (x₃ : x₀) (x₄ : Nat) [inst_scmdb3 : Nat.AtLeastTwo x₄] (x₅ : x₁) :
  @Eq.{u_3 + 1} x₂
    (@DFunLike.coe.{u_1 + 1, u_2 + 1, u_3 + 1} x₀ x₁ (fun (x_scmdb0 : x₁) ↦ x₂) inst_scmdb0 x₃
      (@HAdd.hAdd.{u_2, u_2, u_2} x₁ x₁ x₁
        (@instHAdd.{u_2} x₁
          (@AddCommMagma.toAdd.{u_2} x₁
            (@AddCommSemigroup.toAddCommMagma.{u_2} x₁
              (@AddCommMonoid.toAddCommSemigroup.{u_2} x₁
                (@AddCommMonoidWithOne.toAddCommMonoid.{u_2} x₁ inst_scmdb1)))))
        (@OfNat.ofNat.{u_2} x₁ x₄
          (@instOfNatAtLeastTwo.{u_2} x₁ x₄
            (@AddMonoidWithOne.toNatCast.{u_2} x₁
              (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_2} x₁ inst_scmdb1))
            inst_scmdb3))
        x₅))
    (@HAdd.hAdd.{u_3, u_3, u_3} x₂ x₂ x₂
      (@instHAdd.{u_3} x₂
        (@AddSemigroup.toAdd.{u_3} x₂
          (@AddMonoid.toAddSemigroup.{u_3} x₂
            (@AddMonoidWithOne.toAddMonoid.{u_3} x₂ inst_scmdb2))))
      (@DFunLike.coe.{u_1 + 1, u_2 + 1, u_3 + 1} x₀ x₁ (fun (x_scmdb0 : x₁) ↦ x₂) inst_scmdb0 x₃ x₅)
      (@OfNat.ofNat.{u_3} x₂ x₄
        (@instOfNatAtLeastTwo.{u_3} x₂ x₄ (@AddMonoidWithOne.toNatCast.{u_3} x₂ inst_scmdb2)
          inst_scmdb3)))
```

## c=417617 Pi.ofNat_apply  [theorem; Mathlib.Data.Nat.Cast.Basic]  L6 mismatch n=324 spans=51/6
tries: [[0, 'elab_error'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_1} {x₁ : x₀ → Type u_3} (x₂ : Nat)
  [inst_scmdb0 : (x₃ : x₀) → OfNat.{u_3} (x₁ x₃) x₂] (x₄ : x₀) :
  @Eq.{u_3 + 1} (x₁ x₄)
    ((@OfNat.ofNat.{max u_1 u_3} ((x_scmdb0 : x₀) → x₁ x_scmdb0) x₂
        (@Pi.instOfNat.{u_1, u_3} x₀ x₁ x₂ inst_scmdb0))
      x₄)
    (@OfNat.ofNat.{u_3} (x₁ x₄) x₂ (inst_scmdb0 x₄))
```

## c=733310 map_ofNat  [theorem; Mathlib.Data.Nat.Cast.Basic]  L6 mismatch n=1015 spans=87/18
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_3} {x₁ : Type u_4} {x₂ : Type u_5}
  [inst_scmdb0 : NonAssocSemiring.{u_3} x₀] [inst_scmdb1 : NonAssocSemiring.{u_4} x₁]
  [inst_scmdb2 : FunLike.{u_5 + 1, u_3 + 1, u_4 + 1} x₂ x₀ x₁]
  [@RingHomClass.{u_5, u_3, u_4} x₂ x₀ x₁ inst_scmdb0 inst_scmdb1 inst_scmdb2] (x₃ : x₂) (x₄ : Nat)
  [inst_scmdb3 : Nat.AtLeastTwo x₄] :
  @Eq.{u_4 + 1} x₁
    (@DFunLike.coe.{u_5 + 1, u_3 + 1, u_4 + 1} x₂ x₀ (fun (x_scmdb0 : x₀) ↦ x₁) inst_scmdb2 x₃
      (@OfNat.ofNat.{u_3} x₀ x₄
        (@instOfNatAtLeastTwo.{u_3} x₀ x₄
          (@AddMonoidWithOne.toNatCast.{u_3} x₀
            (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_3} x₀
              (@NonAssocSemiring.toAddCommMonoidWithOne.{u_3} x₀ inst_scmdb0)))
          inst_scmdb3)))
    (@OfNat.ofNat.{u_4} x₁ x₄
      (@instOfNatAtLeastTwo.{u_4} x₁ x₄
        (@AddMonoidWithOne.toNatCast.{u_4} x₁
          (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_4} x₁
            (@NonAssocSemiring.toAddCommMonoidWithOne.{u_4} x₁ inst_scmdb1)))
        inst_scmdb3))
```

## c=390841 Nat.ofNat_pos'  [theorem; Mathlib.Data.Nat.Cast.Order.Ring]  L6 mismatch n=1571 spans=133/38
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'mismatch'], [4, 'elab_error'], [5, 'elab_error'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_2} [inst_scmdb0 : AddMonoidWithOne.{u_2} x₀]
  [inst_scmdb1 : PartialOrder.{u_2} x₀]
  [@AddLeftMono.{u_2} x₀
      (@AddSemigroup.toAdd.{u_2} x₀
        (@AddMonoid.toAddSemigroup.{u_2} x₀ (@AddMonoidWithOne.toAddMonoid.{u_2} x₀ inst_scmdb0)))
      (@Preorder.toLE.{u_2} x₀ (@PartialOrder.toPreorder.{u_2} x₀ inst_scmdb1))]
  [@ZeroLEOneClass.{u_2} x₀
      (@AddZero.toZero.{u_2} x₀
        (@AddZeroClass.toAddZero.{u_2} x₀
          (@AddMonoid.toAddZeroClass.{u_2} x₀
            (@AddMonoidWithOne.toAddMonoid.{u_2} x₀ inst_scmdb0))))
      (@AddMonoidWithOne.toOne.{u_2} x₀ inst_scmdb0)
      (@Preorder.toLE.{u_2} x₀ (@PartialOrder.toPreorder.{u_2} x₀ inst_scmdb1))]
  [@NeZero.{u_2} x₀
      (@AddZero.toZero.{u_2} x₀
        (@AddZeroClass.toAddZero.{u_2} x₀
          (@AddMonoid.toAddZeroClass.{u_2} x₀
            (@AddMonoidWithOne.toAddMonoid.{u_2} x₀ inst_scmdb0))))
      (@OfNat.ofNat.{u_2} x₀ (nat_lit 1)
        (@One.toOfNat1.{u_2} x₀ (@AddMonoidWithOne.toOne.{u_2} x₀ inst_scmdb0)))]
  {x₁ : Nat} [inst_scmdb2 : Nat.AtLeastTwo x₁] :
  @LT.lt.{u_2} x₀ (@Preorder.toLT.{u_2} x₀ (@PartialOrder.toPreorder.{u_2} x₀ inst_scmdb1))
    (@OfNat.ofNat.{u_2} x₀ (nat_lit 0)
      (@Zero.toOfNat0.{u_2} x₀
        (@AddZero.toZero.{u_2} x₀
          (@AddZeroClass.toAddZero.{u_2} x₀
            (@AddMonoid.toAddZeroClass.{u_2} x₀
              (@AddMonoidWithOne.toAddMonoid.{u_2} x₀ inst_scmdb0))))))
    (@OfNat.ofNat.{u_2} x₀ x₁
      (@instOfNatAtLeastTwo.{u_2} x₀ x₁ (@AddMonoidWithOne.toNatCast.{u_2} x₀ inst_scmdb0)
        inst_scmdb2))
```

## c=743897 star_ofNat  [theorem; Mathlib.Algebra.Star.Basic]  L6 mismatch n=1209 spans=88/24
tries: [[0, 'elab_error'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u} [inst_scmdb0 : NonAssocSemiring.{u} x₀]
  [inst_scmdb1 :
    @StarRing.{u} x₀ (@NonAssocSemiring.toNonUnitalNonAssocSemiring.{u} x₀ inst_scmdb0)]
  (x₁ : Nat) [inst_scmdb2 : Nat.AtLeastTwo x₁] :
  @Eq.{u + 1} x₀
    (@Star.star.{u} x₀
      (@InvolutiveStar.toStar.{u} x₀
        (@StarAddMonoid.toInvolutiveStar.{u} x₀
          (@AddCommMonoid.toAddMonoid.{u} x₀
            (@NonUnitalNonAssocSemiring.toAddCommMonoid.{u} x₀
              (@NonAssocSemiring.toNonUnitalNonAssocSemiring.{u} x₀ inst_scmdb0)))
          (@StarRing.toStarAddMonoid.{u} x₀
            (@NonAssocSemiring.toNonUnitalNonAssocSemiring.{u} x₀ inst_scmdb0) inst_scmdb1)))
      (@OfNat.ofNat.{u} x₀ x₁
        (@instOfNatAtLeastTwo.{u} x₀ x₁
          (@AddMonoidWithOne.toNatCast.{u} x₀
            (@AddCommMonoidWithOne.toAddMonoidWithOne.{u} x₀
              (@NonAssocSemiring.toAddCommMonoidWithOne.{u} x₀ inst_scmdb0)))
          inst_scmdb2)))
    (@OfNat.ofNat.{u} x₀ x₁
      (@instOfNatAtLeastTwo.{u} x₀ x₁
        (@AddMonoidWithOne.toNatCast.{u} x₀
          (@AddCommMonoidWithOne.toAddMonoidWithOne.{u} x₀
            (@NonAssocSemiring.toAddCommMonoidWithOne.{u} x₀ inst_scmdb0)))
        inst_scmdb2))
```

## c=390829 Nat.ofNat_le_cast  [theorem; Mathlib.Data.Nat.Cast.Order.Basic]  L6 mismatch n=1183 spans=113/34
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_1} [inst_scmdb0 : AddMonoidWithOne.{u_1} x₀]
  [inst_scmdb1 : PartialOrder.{u_1} x₀]
  [@AddLeftMono.{u_1} x₀
      (@AddSemigroup.toAdd.{u_1} x₀
        (@AddMonoid.toAddSemigroup.{u_1} x₀ (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0)))
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@ZeroLEOneClass.{u_1} x₀
      (@AddZero.toZero.{u_1} x₀
        (@AddZeroClass.toAddZero.{u_1} x₀
          (@AddMonoid.toAddZeroClass.{u_1} x₀
            (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0))))
      (@AddMonoidWithOne.toOne.{u_1} x₀ inst_scmdb0)
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@CharZero.{u_1} x₀ inst_scmdb0] {x₁ x₂ : Nat} [inst_scmdb2 : Nat.AtLeastTwo x₁] :
  Iff
    (@LE.le.{u_1} x₀ (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))
      (@OfNat.ofNat.{u_1} x₀ x₁
        (@instOfNatAtLeastTwo.{u_1} x₀ x₁ (@AddMonoidWithOne.toNatCast.{u_1} x₀ inst_scmdb0)
          inst_scmdb2))
      (@Nat.cast.{u_1} x₀ (@AddMonoidWithOne.toNatCast.{u_1} x₀ inst_scmdb0) x₂))
    (@LE.le.{0} Nat instLENat (@OfNat.ofNat.{0} Nat x₁ (instOfNatNat x₁)) x₂)
```

## c=89402 CategoryTheory.Limits.CoproductsFromFiniteFiltered.finiteSubcoproductsCocone_ι_app_eq_sum  [theorem; Mathlib.CategoryTheory.Preadditive.LiftToFinset]  L6 mismatch n=11182 spans=783/241
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (CategoryTheory.Limits.CoproductsFromFiniteFiltered.liftToFinsetObj.{w, v, u} #8 #7 #4 #5 (CategoryTheory.Discrete.functor.{v, w, u} #8 #7 #4 #2)).1  ≠  CategoryTheory.Limits.sigmaObj.{w, v, u} (Subtype.{succ w} (CategoryTheory.Discrete.{w} #4) (fun (x : CategoryTheory.Discrete.{w} #4) => ((SetLike.
```
{x₀ : Type u} [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀]
  [inst_scmdb1 : @CategoryTheory.Preadditive.{v, u} x₀ inst_scmdb0]
  [inst_scmdb2 : @CategoryTheory.Limits.HasFiniteCoproducts.{v, u} x₀ inst_scmdb0] {x₁ : Type w}
  [inst_scmdb3 : DecidableEq.{w + 1} x₁] (x₂ : x₁ → x₀)
  [inst_scmdb4 : @CategoryTheory.Limits.HasCoproduct.{w, v, u} x₁ x₀ inst_scmdb0 x₂]
  (x₃ : Finset.{w} (CategoryTheory.Discrete.{w} x₁)) :
  @Eq.{v + 1}
    (@Quiver.Hom.{v, u} x₀
      (@CategoryTheory.CategoryStruct.toQuiver.{v, u} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v, u} x₀ inst_scmdb0))
      (@CategoryTheory.Functor.obj.{w, v, w, u} (Finset.{w} (CategoryTheory.Discrete.{w} x₁))
        (@Preorder.smallCategory.{w} (Finset.{w} (CategoryTheory.Discrete.{w} x₁))
          (@PartialOrder.toPreorder.{w} (Finset.{w} (CategoryTheory.Discrete.{w} x₁))
            (@Finset.instPartialOrder.{w} (CategoryTheory.Discrete.{w} x₁))))
        x₀ inst_scmdb0
        (@CategoryTheory.Limits.CoproductsFromFiniteFiltered.liftToFinsetObj.{w, v, u} x₀
          inst_scmdb0 x₁ inst_scmdb2
          (@CategoryTheory.Discrete.functor.{v, w, u} x₀ inst_scmdb0 x₁ x₂))
        x₃)
      (@CategoryTheory.Functor.obj.{w, v, w, u} (Finset.{w} (CategoryTheory.Discrete.{w} x₁))
        (@Preorder.smallCategory.{w} (Finset.{w} (CategoryTheory.Discrete.{w} x₁))
          (@PartialOrder.toPreorder.{w} (Finset.{w} (CategoryTheory.Discrete.{w} x₁))
            (@Finset.instPartialOrder.{w} (CategoryTheory.Discrete.{w} x₁))))
        x₀ inst_scmdb0
        (@CategoryTheory.Functor.obj.{v, max w v, u, max (max w u) v} x₀ inst_scmdb0
          (@CategoryTheory.Functor.{w, v, w, u} (Finset.{w} (CategoryTheory.Discrete.{w} x₁))
            (@Preorder.smallCategory.{w} (Finset.{w} (CategoryTheory.Discrete.{w} x₁))
              (@PartialOrder.toPreorder.{w} (Finset.{w} (CategoryTheory.Discrete.{w} x₁))
                (@Finset.instPartialOrder.{w} (CategoryTheory.Discrete.{w} x₁))))
            x₀ inst_scmdb0)
          (@CategoryTheory.Functor.category.{w, v, w, u}
            (Finset.{w} (CategoryTheory.Discrete.{w} x₁))
            (@Preorder.smallCategory.{w} (Finset.{w} (CategoryTheory.Discrete.{w} x₁))
              (@PartialOrder.toPreorder.{w} (Finset.{w} (CategoryTheory.Discrete.{w} x₁))
                (@Finset.instPartialOrder.{w} (CategoryTheory.Discrete.{w} x₁))))
            x₀ inst_scmdb0)
          (@CategoryTheory.Functor.const.{w, v, w, u} (Finset.{w} (CategoryTheory.Discrete
…[truncated]
```

## c=390828 Nat.ofNat_le  [theorem; Mathlib.Data.Nat.Cast.Order.Basic]  L6 mismatch n=1334 spans=128/39
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_1} [inst_scmdb0 : AddMonoidWithOne.{u_1} x₀]
  [inst_scmdb1 : PartialOrder.{u_1} x₀]
  [@AddLeftMono.{u_1} x₀
      (@AddSemigroup.toAdd.{u_1} x₀
        (@AddMonoid.toAddSemigroup.{u_1} x₀ (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0)))
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@ZeroLEOneClass.{u_1} x₀
      (@AddZero.toZero.{u_1} x₀
        (@AddZeroClass.toAddZero.{u_1} x₀
          (@AddMonoid.toAddZeroClass.{u_1} x₀
            (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0))))
      (@AddMonoidWithOne.toOne.{u_1} x₀ inst_scmdb0)
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@CharZero.{u_1} x₀ inst_scmdb0] {x₁ x₂ : Nat} [inst_scmdb2 : Nat.AtLeastTwo x₂]
  [inst_scmdb3 : Nat.AtLeastTwo x₁] :
  Iff
    (@LE.le.{u_1} x₀ (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))
      (@OfNat.ofNat.{u_1} x₀ x₁
        (@instOfNatAtLeastTwo.{u_1} x₀ x₁ (@AddMonoidWithOne.toNatCast.{u_1} x₀ inst_scmdb0)
          inst_scmdb3))
      (@OfNat.ofNat.{u_1} x₀ x₂
        (@instOfNatAtLeastTwo.{u_1} x₀ x₂ (@AddMonoidWithOne.toNatCast.{u_1} x₀ inst_scmdb0)
          inst_scmdb2)))
    (@LE.le.{0} Nat instLENat (@OfNat.ofNat.{0} Nat x₁ (instOfNatNat x₁))
      (@OfNat.ofNat.{0} Nat x₂ (instOfNatNat x₂)))
```

## c=147494 Complex.pow_cpow_ofNat_inv  [theorem; Mathlib.Analysis.SpecialFunctions.Pow.Complex]  L6 mismatch n=1280 spans=129/79
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Complex} {x₁ : Nat} [inst_scmdb0 : Nat.AtLeastTwo x₁]
  (h₀ :
    @LT.lt.{0} Real Real.instLT
      (@Neg.neg.{0} Real Real.instNeg
        (@HDiv.hDiv.{0, 0, 0} Real Real Real
          (@instHDiv.{0} Real (@DivInvMonoid.toDiv.{0} Real Real.instDivInvMonoid)) Real.pi
          (@OfNat.ofNat.{0} Real x₁
            (@instOfNatAtLeastTwo.{0} Real x₁ Real.instNatCast inst_scmdb0))))
      (Complex.arg x₀))
  (h₁ :
    @LE.le.{0} Real Real.instLE (Complex.arg x₀)
      (@HDiv.hDiv.{0, 0, 0} Real Real Real
        (@instHDiv.{0} Real (@DivInvMonoid.toDiv.{0} Real Real.instDivInvMonoid)) Real.pi
        (@OfNat.ofNat.{0} Real x₁
          (@instOfNatAtLeastTwo.{0} Real x₁ Real.instNatCast inst_scmdb0)))) :
  @Eq.{1} Complex
    (@HPow.hPow.{0, 0, 0} Complex Complex Complex (@instHPow.{0, 0} Complex Complex Complex.instPow)
      (@HPow.hPow.{0, 0, 0} Complex Nat Complex
        (@instHPow.{0, 0} Complex Nat
          (@NPow.toPow.{0} Complex
            (@Monoid.toNPow.{0} Complex (@Semiring.toMonoid.{0} Complex Complex.instSemiring))))
        x₀ (@OfNat.ofNat.{0} Nat x₁ (instOfNatNat x₁)))
      (@Inv.inv.{0} Complex Complex.instInv
        (@OfNat.ofNat.{0} Complex x₁
          (@instOfNatAtLeastTwo.{0} Complex x₁ Complex.instNatCast inst_scmdb0))))
    x₀
```

## c=390871 Nat.one_le_ofNat  [theorem; Mathlib.Data.Nat.Cast.Order.Basic]  L6 mismatch n=1123 spans=101/28
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'mismatch'], [4, 'elab_error'], [5, 'elab_error'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_1} [inst_scmdb0 : AddMonoidWithOne.{u_1} x₀]
  [inst_scmdb1 : PartialOrder.{u_1} x₀]
  [@AddLeftMono.{u_1} x₀
      (@AddSemigroup.toAdd.{u_1} x₀
        (@AddMonoid.toAddSemigroup.{u_1} x₀ (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0)))
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@ZeroLEOneClass.{u_1} x₀
      (@AddZero.toZero.{u_1} x₀
        (@AddZeroClass.toAddZero.{u_1} x₀
          (@AddMonoid.toAddZeroClass.{u_1} x₀
            (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0))))
      (@AddMonoidWithOne.toOne.{u_1} x₀ inst_scmdb0)
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@CharZero.{u_1} x₀ inst_scmdb0] {x₁ : Nat} [inst_scmdb2 : Nat.AtLeastTwo x₁] :
  @LE.le.{u_1} x₀ (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))
    (@OfNat.ofNat.{u_1} x₀ (nat_lit 1)
      (@One.toOfNat1.{u_1} x₀ (@AddMonoidWithOne.toOne.{u_1} x₀ inst_scmdb0)))
    (@OfNat.ofNat.{u_1} x₀ x₁
      (@instOfNatAtLeastTwo.{u_1} x₀ x₁ (@AddMonoidWithOne.toNatCast.{u_1} x₀ inst_scmdb0)
        inst_scmdb2))
```

## c=390660 Nat.not_ofNat_lt_one  [theorem; Mathlib.Data.Nat.Cast.Order.Basic]  L6 mismatch n=1143 spans=103/29
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'mismatch'], [4, 'elab_error'], [5, 'elab_error'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_1} [inst_scmdb0 : AddMonoidWithOne.{u_1} x₀]
  [inst_scmdb1 : PartialOrder.{u_1} x₀]
  [@AddLeftMono.{u_1} x₀
      (@AddSemigroup.toAdd.{u_1} x₀
        (@AddMonoid.toAddSemigroup.{u_1} x₀ (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0)))
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@ZeroLEOneClass.{u_1} x₀
      (@AddZero.toZero.{u_1} x₀
        (@AddZeroClass.toAddZero.{u_1} x₀
          (@AddMonoid.toAddZeroClass.{u_1} x₀
            (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0))))
      (@AddMonoidWithOne.toOne.{u_1} x₀ inst_scmdb0)
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@CharZero.{u_1} x₀ inst_scmdb0] {x₁ : Nat} [inst_scmdb2 : Nat.AtLeastTwo x₁] :
  Not
    (@LT.lt.{u_1} x₀ (@Preorder.toLT.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))
      (@OfNat.ofNat.{u_1} x₀ x₁
        (@instOfNatAtLeastTwo.{u_1} x₀ x₁ (@AddMonoidWithOne.toNatCast.{u_1} x₀ inst_scmdb0)
          inst_scmdb2))
      (@OfNat.ofNat.{u_1} x₀ (nat_lit 1)
        (@One.toOfNat1.{u_1} x₀ (@AddMonoidWithOne.toOne.{u_1} x₀ inst_scmdb0))))
```

## c=336113 Mathlib.Tactic.Algebra.rat_ofNat_smul_2  [theorem; Mathlib.Tactic.Algebra.Lemmas]  L6 mismatch n=4071 spans=299/83
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ x₁ : Nat} {x₂ : Type u_3} {x₃ : Type u_4}
  [inst_scmdb0 : Field.{u_3} x₂] [inst_scmdb1 : Field.{u_4} x₃]
  [inst_scmdb2 :
    @Algebra.{u_3, u_4} x₂ x₃
      (@Semifield.toCommSemiring.{u_3} x₂ (@Field.toSemifield.{u_3} x₂ inst_scmdb0))
      (@DivisionSemiring.toSemiring.{u_4} x₃
        (@Semifield.toDivisionSemiring.{u_4} x₃ (@Field.toSemifield.{u_4} x₃ inst_scmdb1)))]
  {x₄ : x₃} [inst_scmdb3 : Nat.AtLeastTwo x₀] [inst_scmdb4 : Nat.AtLeastTwo x₁] :
  @Eq.{u_4 + 1} x₃
    (@HSMul.hSMul.{u_3, u_4, u_4} x₂ x₃ x₃
      (@instHSMul.{u_3, u_4} x₂ x₃
        (@Algebra.toSMul.{u_3, u_4} x₂ x₃
          (@Semifield.toCommSemiring.{u_3} x₂ (@Field.toSemifield.{u_3} x₂ inst_scmdb0))
          (@DivisionSemiring.toSemiring.{u_4} x₃
            (@Semifield.toDivisionSemiring.{u_4} x₃ (@Field.toSemifield.{u_4} x₃ inst_scmdb1)))
          inst_scmdb2))
      (@HDiv.hDiv.{u_3, u_3, u_3} x₂ x₂ x₂
        (@instHDiv.{u_3} x₂
          (@DivInvMonoid.toDiv.{u_3} x₂
            (@DivisionRing.toDivInvMonoid.{u_3} x₂ (@Field.toDivisionRing.{u_3} x₂ inst_scmdb0))))
        (@Neg.neg.{u_3} x₂
          (@NegZeroClass.toNeg.{u_3} x₂
            (@SubNegZeroMonoid.toNegZeroClass.{u_3} x₂
              (@SubtractionMonoid.toSubNegZeroMonoid.{u_3} x₂
                (@SubtractionCommMonoid.toSubtractionMonoid.{u_3} x₂
                  (@AddCommGroup.toDivisionAddCommMonoid.{u_3} x₂
                    (@Ring.toAddCommGroup.{u_3} x₂
                      (@DivisionRing.toRing.{u_3} x₂
                        (@Field.toDivisionRing.{u_3} x₂ inst_scmdb0))))))))
          (@OfNat.ofNat.{u_3} x₂ x₀
            (@instOfNatAtLeastTwo.{u_3} x₂ x₀
              (@AddMonoidWithOne.toNatCast.{u_3} x₂
                (@AddGroupWithOne.toAddMonoidWithOne.{u_3} x₂
                  (@Ring.toAddGroupWithOne.{u_3} x₂
                    (@DivisionRing.toRing.{u_3} x₂ (@Field.toDivisionRing.{u_3} x₂ inst_scmdb0)))))
              inst_scmdb3)))
        (@OfNat.ofNat.{u_3} x₂ x₁
          (@instOfNatAtLeastTwo.{u_3} x₂ x₁
            (@AddMonoidWithOne.toNatCast.{u_3} x₂
              (@AddGroupWithOne.toAddMonoidWithOne.{u_3} x₂
                (@Ring.toAddGroupWithOne.{u_3} x₂
                  (@DivisionRing.toRing.{u_3} x₂ (@Field.toDivisionRing.{u_3} x₂ inst_scmdb0)))))
            inst_scmdb4)))
      x₄)
    (@HMul.hMul.{u_4, u_4, u_4} x₃ x₃ x₃
      (@instHMul.{u_4} x₃
        (@Distrib.toMul.{u_4} x₃
          (@instDistribOfSemiring.{u_4} x₃
            (@DivisionSemiring.toSemiri
…[truncated]
```

## c=344352 Matrix.conjTranspose_inv_ofNat_smul  [theorem; Mathlib.LinearAlgebra.Matrix.ConjTranspose]  L6 mismatch n=4575 spans=335/85
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_2} {x₁ : Type u_3}
  {x₂ : Type u_7} {x₃ : Type v} [inst_scmdb0 : DivisionSemiring.{u_7} x₂]
  [inst_scmdb1 : AddCommMonoid.{v} x₃]
  [inst_scmdb2 : @StarAddMonoid.{v} x₃ (@AddCommMonoid.toAddMonoid.{v} x₃ inst_scmdb1)]
  [inst_scmdb3 :
    @Module.{u_7, v} x₂ x₃ (@DivisionSemiring.toSemiring.{u_7} x₂ inst_scmdb0) inst_scmdb1]
  (x₄ : Nat) [inst_scmdb4 : Nat.AtLeastTwo x₄] (x₅ : Matrix.{u_2, u_3, v} x₀ x₁ x₃) :
  @Eq.{max (max (u_2 + 1) (u_3 + 1)) (v + 1)} (Matrix.{u_3, u_2, v} x₁ x₀ x₃)
    (@Matrix.conjTranspose.{v, u_2, u_3} x₀ x₁ x₃
      (@InvolutiveStar.toStar.{v} x₃
        (@StarAddMonoid.toInvolutiveStar.{v} x₃ (@AddCommMonoid.toAddMonoid.{v} x₃ inst_scmdb1)
          inst_scmdb2))
      (@HSMul.hSMul.{u_7, max (max u_2 u_3) v, max (max u_2 u_3) v} x₂
        (Matrix.{u_2, u_3, v} x₀ x₁ x₃) (Matrix.{u_2, u_3, v} x₀ x₁ x₃)
        (@instHSMul.{u_7, max (max u_2 u_3) v} x₂ (Matrix.{u_2, u_3, v} x₀ x₁ x₃)
          (@Matrix.smul.{v, u_2, u_3, u_7} x₀ x₁ x₂ x₃
            (@SMulZeroClass.toSMul.{u_7, v} x₂ x₃
              (@AddZero.toZero.{v} x₃
                (@AddZeroClass.toAddZero.{v} x₃
                  (@AddMonoid.toAddZeroClass.{v} x₃
                    (@AddCommMonoid.toAddMonoid.{v} x₃ inst_scmdb1))))
              (@DistribSMul.toSMulZeroClass.{u_7, v} x₂ x₃
                (@AddMonoid.toAddZeroClass.{v} x₃ (@AddCommMonoid.toAddMonoid.{v} x₃ inst_scmdb1))
                (@DistribMulAction.toDistribSMul.{u_7, v} x₂ x₃
                  (@Semiring.toMonoid.{u_7} x₂ (@DivisionSemiring.toSemiring.{u_7} x₂ inst_scmdb0))
                  (@AddCommMonoid.toAddMonoid.{v} x₃ inst_scmdb1)
                  (@Module.toDistribMulAction.{u_7, v} x₂ x₃
                    (@DivisionSemiring.toSemiring.{u_7} x₂ inst_scmdb0) inst_scmdb1
                    inst_scmdb3))))))
        (@Inv.inv.{u_7} x₂
          (@InvOneClass.toInv.{u_7} x₂
            (@DivInvOneMonoid.toInvOneClass.{u_7} x₂
              (@DivisionMonoid.toDivInvOneMonoid.{u_7} x₂
                (@GroupWithZero.toDivisionMonoid.{u_7} x₂
                  (@DivisionSemiring.toGroupWithZero.{u_7} x₂ inst_scmdb0)))))
          (@OfNat.ofNat.{u_7} x₂ x₄
            (@instOfNatAtLeastTwo.{u_7} x₂ x₄
              (@AddMonoidWithOne.toNatCast.{u_7} x₂
                (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_7} x₂
                  (@NonAssocSemiring.toAddCommMonoidWithOne.{u_7} x₂
                    (@Semiring.toNonAssocSemiring.{u_7} x₂
                      (@DivisionSe
…[truncated]
```

## c=390658 Nat.not_ofNat_le_one  [theorem; Mathlib.Data.Nat.Cast.Order.Basic]  L6 mismatch n=1143 spans=103/29
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'mismatch'], [4, 'elab_error'], [5, 'elab_error'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_1} [inst_scmdb0 : AddMonoidWithOne.{u_1} x₀]
  [inst_scmdb1 : PartialOrder.{u_1} x₀]
  [@AddLeftMono.{u_1} x₀
      (@AddSemigroup.toAdd.{u_1} x₀
        (@AddMonoid.toAddSemigroup.{u_1} x₀ (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0)))
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@ZeroLEOneClass.{u_1} x₀
      (@AddZero.toZero.{u_1} x₀
        (@AddZeroClass.toAddZero.{u_1} x₀
          (@AddMonoid.toAddZeroClass.{u_1} x₀
            (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0))))
      (@AddMonoidWithOne.toOne.{u_1} x₀ inst_scmdb0)
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@CharZero.{u_1} x₀ inst_scmdb0] {x₁ : Nat} [inst_scmdb2 : Nat.AtLeastTwo x₁] :
  Not
    (@LE.le.{u_1} x₀ (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))
      (@OfNat.ofNat.{u_1} x₀ x₁
        (@instOfNatAtLeastTwo.{u_1} x₀ x₁ (@AddMonoidWithOne.toNatCast.{u_1} x₀ inst_scmdb0)
          inst_scmdb2))
      (@OfNat.ofNat.{u_1} x₀ (nat_lit 1)
        (@One.toOfNat1.{u_1} x₀ (@AddMonoidWithOne.toOne.{u_1} x₀ inst_scmdb0))))
```

## c=346000 Matrix.map_star_eq_ofNat  [theorem; Mathlib.LinearAlgebra.Matrix.ConjTranspose]  L6 mismatch n=2283 spans=176/46
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_3} {x₁ : Type v}
  [inst_scmdb0 : DecidableEq.{u_3 + 1} x₀] [inst_scmdb1 : Semiring.{v} x₁]
  [inst_scmdb2 :
    @StarRing.{v} x₁
      (@NonAssocSemiring.toNonUnitalNonAssocSemiring.{v} x₁
        (@Semiring.toNonAssocSemiring.{v} x₁ inst_scmdb1))]
  {x₂ : Matrix.{u_3, u_3, v} x₀ x₀ x₁} {x₃ : Nat} [inst_scmdb3 : Nat.AtLeastTwo x₃] :
  Iff
    (@Eq.{max (u_3 + 1) (v + 1)} (Matrix.{u_3, u_3, v} x₀ x₀ x₁)
      (@Matrix.map.{v, v, u_3, u_3} x₀ x₀ x₁ x₁ x₂
        (@Star.star.{v} x₁
          (@InvolutiveStar.toStar.{v} x₁
            (@StarAddMonoid.toInvolutiveStar.{v} x₁
              (@AddCommMonoid.toAddMonoid.{v} x₁
                (@NonUnitalNonAssocSemiring.toAddCommMonoid.{v} x₁
                  (@NonAssocSemiring.toNonUnitalNonAssocSemiring.{v} x₁
                    (@Semiring.toNonAssocSemiring.{v} x₁ inst_scmdb1))))
              (@StarRing.toStarAddMonoid.{v} x₁
                (@NonAssocSemiring.toNonUnitalNonAssocSemiring.{v} x₁
                  (@Semiring.toNonAssocSemiring.{v} x₁ inst_scmdb1))
                inst_scmdb2)))))
      (@OfNat.ofNat.{max u_3 v} (Matrix.{u_3, u_3, v} x₀ x₀ x₁) x₃
        (@instOfNatAtLeastTwo.{max u_3 v} (Matrix.{u_3, u_3, v} x₀ x₀ x₁) x₃
          (@Matrix.instNatCastOfZero.{v, u_3} x₀ x₁ inst_scmdb0
            (@MulZeroClass.toZero.{v} x₁ (@instMulZeroClassOfSemiring.{v} x₁ inst_scmdb1))
            (@AddMonoidWithOne.toNatCast.{v} x₁
              (@AddCommMonoidWithOne.toAddMonoidWithOne.{v} x₁
                (@NonAssocSemiring.toAddCommMonoidWithOne.{v} x₁
                  (@Semiring.toNonAssocSemiring.{v} x₁ inst_scmdb1)))))
          inst_scmdb3)))
    (@Eq.{max (u_3 + 1) (v + 1)} (Matrix.{u_3, u_3, v} x₀ x₀ x₁) x₂
      (@OfNat.ofNat.{max u_3 v} (Matrix.{u_3, u_3, v} x₀ x₀ x₁) x₃
        (@instOfNatAtLeastTwo.{max u_3 v} (Matrix.{u_3, u_3, v} x₀ x₀ x₁) x₃
          (@Matrix.instNatCastOfZero.{v, u_3} x₀ x₁ inst_scmdb0
            (@MulZeroClass.toZero.{v} x₁ (@instMulZeroClassOfSemiring.{v} x₁ inst_scmdb1))
            (@AddMonoidWithOne.toNatCast.{v} x₁
              (@AddCommMonoidWithOne.toAddMonoidWithOne.{v} x₁
                (@NonAssocSemiring.toAddCommMonoidWithOne.{v} x₁
                  (@Semiring.toNonAssocSemiring.{v} x₁ inst_scmdb1)))))
          inst_scmdb3)))
```

## c=440449 Quiver.Hom.unop_op'  [theorem; Mathlib.CategoryTheory.Opposites]  L6 mismatch n=551 spans=60/14
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u₁} [inst_scmdb0 : Quiver.{v₁, u₁} x₀]
  {x₁ x₂ : Opposite.{u₁ + 1} x₀}
  {x₃ :
    @Quiver.Hom.{v₁, u₁} x₀ inst_scmdb0 (@Opposite.unop.{u₁ + 1} x₀ x₂)
      (@Opposite.unop.{u₁ + 1} x₀ x₁)} :
  @Eq.{v₁ + 1}
    (@Quiver.Hom.{v₁, u₁} x₀ inst_scmdb0 (@Opposite.unop.{u₁ + 1} x₀ x₂)
      (@Opposite.unop.{u₁ + 1} x₀ x₁))
    (@Quiver.Hom.unop.{u₁, v₁} x₀ inst_scmdb0 x₁ x₂
      (@Opposite.op.{v₁ + 1}
        (@Quiver.Hom.{v₁, u₁} x₀ inst_scmdb0 (@Opposite.unop.{u₁ + 1} x₀ x₂)
          (@Opposite.unop.{u₁ + 1} x₀ x₁))
        x₃))
    x₃
```

## c=387376 Nat.ceil_add_ofNat  [theorem; Mathlib.Algebra.Order.Floor.Semiring]  L6 mismatch n=2366 spans=185/57
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_1} [inst_scmdb0 : Semiring.{u_1} x₀]
  [inst_scmdb1 : LinearOrder.{u_1} x₀]
  [inst_scmdb2 :
    @FloorSemiring.{u_1} x₀ inst_scmdb0
      (@SemilatticeInf.toPartialOrder.{u_1} x₀
        (@Lattice.toSemilatticeInf.{u_1} x₀
          (@DistribLattice.toLattice.{u_1} x₀
            (@instDistribLatticeOfLinearOrder.{u_1} x₀ inst_scmdb1))))]
  {x₁ : x₀}
  [@IsStrictOrderedRing.{u_1} x₀ inst_scmdb0
      (@SemilatticeInf.toPartialOrder.{u_1} x₀
        (@Lattice.toSemilatticeInf.{u_1} x₀
          (@DistribLattice.toLattice.{u_1} x₀
            (@instDistribLatticeOfLinearOrder.{u_1} x₀ inst_scmdb1))))]
  (h₀ :
    @LE.le.{u_1} x₀
      (@Preorder.toLE.{u_1} x₀
        (@PartialOrder.toPreorder.{u_1} x₀
          (@SemilatticeInf.toPartialOrder.{u_1} x₀
            (@Lattice.toSemilatticeInf.{u_1} x₀
              (@DistribLattice.toLattice.{u_1} x₀
                (@instDistribLatticeOfLinearOrder.{u_1} x₀ inst_scmdb1))))))
      (@OfNat.ofNat.{u_1} x₀ (nat_lit 0)
        (@Zero.toOfNat0.{u_1} x₀
          (@MulZeroClass.toZero.{u_1} x₀ (@instMulZeroClassOfSemiring.{u_1} x₀ inst_scmdb0))))
      x₁)
  (x₂ : Nat) [inst_scmdb3 : Nat.AtLeastTwo x₂] :
  @Eq.{1} Nat
    (@Nat.ceil.{u_1} x₀ inst_scmdb0
      (@SemilatticeInf.toPartialOrder.{u_1} x₀
        (@Lattice.toSemilatticeInf.{u_1} x₀
          (@DistribLattice.toLattice.{u_1} x₀
            (@instDistribLatticeOfLinearOrder.{u_1} x₀ inst_scmdb1))))
      inst_scmdb2
      (@HAdd.hAdd.{u_1, u_1, u_1} x₀ x₀ x₀
        (@instHAdd.{u_1} x₀ (@Distrib.toAdd.{u_1} x₀ (@instDistribOfSemiring.{u_1} x₀ inst_scmdb0)))
        x₁
        (@OfNat.ofNat.{u_1} x₀ x₂
          (@instOfNatAtLeastTwo.{u_1} x₀ x₂
            (@AddMonoidWithOne.toNatCast.{u_1} x₀
              (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_1} x₀
                (@NonAssocSemiring.toAddCommMonoidWithOne.{u_1} x₀
                  (@Semiring.toNonAssocSemiring.{u_1} x₀ inst_scmdb0))))
            inst_scmdb3))))
    (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat)
      (@Nat.ceil.{u_1} x₀ inst_scmdb0
        (@SemilatticeInf.toPartialOrder.{u_1} x₀
          (@Lattice.toSemilatticeInf.{u_1} x₀
            (@DistribLattice.toLattice.{u_1} x₀
              (@instDistribLatticeOfLinearOrder.{u_1} x₀ inst_scmdb1))))
        inst_scmdb2 x₁)
      (@OfNat.ofNat.{0} Nat x₂ (instOfNatNat x₂)))
```

## c=384383 NNRat.ofNat_le_cast  [theorem; Mathlib.Data.Rat.Cast.Order]  L6 mismatch n=2263 spans=155/63
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_5} [inst_scmdb0 : Semifield.{u_5} x₀]
  [inst_scmdb1 : LinearOrder.{u_5} x₀]
  [@IsStrictOrderedRing.{u_5} x₀
      (@DivisionSemiring.toSemiring.{u_5} x₀ (@Semifield.toDivisionSemiring.{u_5} x₀ inst_scmdb0))
      (@SemilatticeInf.toPartialOrder.{u_5} x₀
        (@Lattice.toSemilatticeInf.{u_5} x₀
          (@DistribLattice.toLattice.{u_5} x₀
            (@instDistribLatticeOfLinearOrder.{u_5} x₀ inst_scmdb1))))]
  {x₁ : NNRat} {x₂ : Nat} [inst_scmdb2 : Nat.AtLeastTwo x₂] :
  Iff
    (@LE.le.{u_5} x₀
      (@Preorder.toLE.{u_5} x₀
        (@PartialOrder.toPreorder.{u_5} x₀
          (@SemilatticeInf.toPartialOrder.{u_5} x₀
            (@Lattice.toSemilatticeInf.{u_5} x₀
              (@DistribLattice.toLattice.{u_5} x₀
                (@instDistribLatticeOfLinearOrder.{u_5} x₀ inst_scmdb1))))))
      (@OfNat.ofNat.{u_5} x₀ x₂
        (@instOfNatAtLeastTwo.{u_5} x₀ x₂
          (@AddMonoidWithOne.toNatCast.{u_5} x₀
            (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_5} x₀
              (@NonAssocSemiring.toAddCommMonoidWithOne.{u_5} x₀
                (@Semiring.toNonAssocSemiring.{u_5} x₀
                  (@DivisionSemiring.toSemiring.{u_5} x₀
                    (@Semifield.toDivisionSemiring.{u_5} x₀ inst_scmdb0))))))
          inst_scmdb2))
      (@NNRat.cast.{u_5} x₀
        (@DivisionSemiring.toNNRatCast.{u_5} x₀
          (@Semifield.toDivisionSemiring.{u_5} x₀ inst_scmdb0))
        x₁))
    (@LE.le.{0} NNRat
      (@Preorder.toLE.{0} NNRat
        (@PartialOrder.toPreorder.{0} NNRat
          (@SemilatticeInf.toPartialOrder.{0} NNRat
            (@Lattice.toSemilatticeInf.{0} NNRat
              (@DistribLattice.toLattice.{0} NNRat
                (@instDistribLatticeOfLinearOrder.{0} NNRat instLinearOrderNNRat))))))
      (@OfNat.ofNat.{0} NNRat x₂
        (@instOfNatAtLeastTwo.{0} NNRat x₂
          (@AddMonoidWithOne.toNatCast.{0} NNRat
            (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} NNRat
              (@NonAssocSemiring.toAddCommMonoidWithOne.{0} NNRat
                (@Semiring.toNonAssocSemiring.{0} NNRat
                  (@DivisionSemiring.toSemiring.{0} NNRat
                    (@Semifield.toDivisionSemiring.{0} NNRat NNRat.instSemifield))))))
          inst_scmdb2))
      x₁)
```

## c=384385 NNRat.ofNat_lt_cast  [theorem; Mathlib.Data.Rat.Cast.Order]  L6 mismatch n=2263 spans=155/63
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_5} [inst_scmdb0 : Semifield.{u_5} x₀]
  [inst_scmdb1 : LinearOrder.{u_5} x₀]
  [@IsStrictOrderedRing.{u_5} x₀
      (@DivisionSemiring.toSemiring.{u_5} x₀ (@Semifield.toDivisionSemiring.{u_5} x₀ inst_scmdb0))
      (@SemilatticeInf.toPartialOrder.{u_5} x₀
        (@Lattice.toSemilatticeInf.{u_5} x₀
          (@DistribLattice.toLattice.{u_5} x₀
            (@instDistribLatticeOfLinearOrder.{u_5} x₀ inst_scmdb1))))]
  {x₁ : NNRat} {x₂ : Nat} [inst_scmdb2 : Nat.AtLeastTwo x₂] :
  Iff
    (@LT.lt.{u_5} x₀
      (@Preorder.toLT.{u_5} x₀
        (@PartialOrder.toPreorder.{u_5} x₀
          (@SemilatticeInf.toPartialOrder.{u_5} x₀
            (@Lattice.toSemilatticeInf.{u_5} x₀
              (@DistribLattice.toLattice.{u_5} x₀
                (@instDistribLatticeOfLinearOrder.{u_5} x₀ inst_scmdb1))))))
      (@OfNat.ofNat.{u_5} x₀ x₂
        (@instOfNatAtLeastTwo.{u_5} x₀ x₂
          (@AddMonoidWithOne.toNatCast.{u_5} x₀
            (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_5} x₀
              (@NonAssocSemiring.toAddCommMonoidWithOne.{u_5} x₀
                (@Semiring.toNonAssocSemiring.{u_5} x₀
                  (@DivisionSemiring.toSemiring.{u_5} x₀
                    (@Semifield.toDivisionSemiring.{u_5} x₀ inst_scmdb0))))))
          inst_scmdb2))
      (@NNRat.cast.{u_5} x₀
        (@DivisionSemiring.toNNRatCast.{u_5} x₀
          (@Semifield.toDivisionSemiring.{u_5} x₀ inst_scmdb0))
        x₁))
    (@LT.lt.{0} NNRat
      (@Preorder.toLT.{0} NNRat
        (@PartialOrder.toPreorder.{0} NNRat
          (@SemilatticeInf.toPartialOrder.{0} NNRat
            (@Lattice.toSemilatticeInf.{0} NNRat
              (@DistribLattice.toLattice.{0} NNRat
                (@instDistribLatticeOfLinearOrder.{0} NNRat instLinearOrderNNRat))))))
      (@OfNat.ofNat.{0} NNRat x₂
        (@instOfNatAtLeastTwo.{0} NNRat x₂
          (@AddMonoidWithOne.toNatCast.{0} NNRat
            (@AddCommMonoidWithOne.toAddMonoidWithOne.{0} NNRat
              (@NonAssocSemiring.toAddCommMonoidWithOne.{0} NNRat
                (@Semiring.toNonAssocSemiring.{0} NNRat
                  (@DivisionSemiring.toSemiring.{0} NNRat
                    (@Semifield.toDivisionSemiring.{0} NNRat NNRat.instSemifield))))))
          inst_scmdb2))
      x₁)
```

## c=388786 Nat.floor_add_ofNat  [theorem; Mathlib.Algebra.Order.Floor.Semiring]  L6 mismatch n=2368 spans=185/57
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_1} [inst_scmdb0 : Semiring.{u_1} x₀]
  [inst_scmdb1 : LinearOrder.{u_1} x₀]
  [inst_scmdb2 :
    @FloorSemiring.{u_1} x₀ inst_scmdb0
      (@SemilatticeInf.toPartialOrder.{u_1} x₀
        (@Lattice.toSemilatticeInf.{u_1} x₀
          (@DistribLattice.toLattice.{u_1} x₀
            (@instDistribLatticeOfLinearOrder.{u_1} x₀ inst_scmdb1))))]
  {x₁ : x₀}
  [@IsStrictOrderedRing.{u_1} x₀ inst_scmdb0
      (@SemilatticeInf.toPartialOrder.{u_1} x₀
        (@Lattice.toSemilatticeInf.{u_1} x₀
          (@DistribLattice.toLattice.{u_1} x₀
            (@instDistribLatticeOfLinearOrder.{u_1} x₀ inst_scmdb1))))]
  (h₀ :
    @LE.le.{u_1} x₀
      (@Preorder.toLE.{u_1} x₀
        (@PartialOrder.toPreorder.{u_1} x₀
          (@SemilatticeInf.toPartialOrder.{u_1} x₀
            (@Lattice.toSemilatticeInf.{u_1} x₀
              (@DistribLattice.toLattice.{u_1} x₀
                (@instDistribLatticeOfLinearOrder.{u_1} x₀ inst_scmdb1))))))
      (@OfNat.ofNat.{u_1} x₀ (nat_lit 0)
        (@Zero.toOfNat0.{u_1} x₀
          (@MulZeroClass.toZero.{u_1} x₀ (@instMulZeroClassOfSemiring.{u_1} x₀ inst_scmdb0))))
      x₁)
  (x₂ : Nat) [inst_scmdb3 : Nat.AtLeastTwo x₂] :
  @Eq.{1} Nat
    (@Nat.floor.{u_1} x₀ inst_scmdb0
      (@SemilatticeInf.toPartialOrder.{u_1} x₀
        (@Lattice.toSemilatticeInf.{u_1} x₀
          (@DistribLattice.toLattice.{u_1} x₀
            (@instDistribLatticeOfLinearOrder.{u_1} x₀ inst_scmdb1))))
      inst_scmdb2
      (@HAdd.hAdd.{u_1, u_1, u_1} x₀ x₀ x₀
        (@instHAdd.{u_1} x₀ (@Distrib.toAdd.{u_1} x₀ (@instDistribOfSemiring.{u_1} x₀ inst_scmdb0)))
        x₁
        (@OfNat.ofNat.{u_1} x₀ x₂
          (@instOfNatAtLeastTwo.{u_1} x₀ x₂
            (@AddMonoidWithOne.toNatCast.{u_1} x₀
              (@AddCommMonoidWithOne.toAddMonoidWithOne.{u_1} x₀
                (@NonAssocSemiring.toAddCommMonoidWithOne.{u_1} x₀
                  (@Semiring.toNonAssocSemiring.{u_1} x₀ inst_scmdb0))))
            inst_scmdb3))))
    (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat)
      (@Nat.floor.{u_1} x₀ inst_scmdb0
        (@SemilatticeInf.toPartialOrder.{u_1} x₀
          (@Lattice.toSemilatticeInf.{u_1} x₀
            (@DistribLattice.toLattice.{u_1} x₀
              (@instDistribLatticeOfLinearOrder.{u_1} x₀ inst_scmdb1))))
        inst_scmdb2 x₁)
      (@OfNat.ofNat.{0} Nat x₂ (instOfNatNat x₂)))
```

## c=387292 Nat.cast_lt_ofNat  [theorem; Mathlib.Data.Nat.Cast.Order.Basic]  L6 mismatch n=1183 spans=113/34
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]
err: (no structural difference found)
```
{x₀ : Type u_1} [inst_scmdb0 : AddMonoidWithOne.{u_1} x₀]
  [inst_scmdb1 : PartialOrder.{u_1} x₀]
  [@AddLeftMono.{u_1} x₀
      (@AddSemigroup.toAdd.{u_1} x₀
        (@AddMonoid.toAddSemigroup.{u_1} x₀ (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0)))
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@ZeroLEOneClass.{u_1} x₀
      (@AddZero.toZero.{u_1} x₀
        (@AddZeroClass.toAddZero.{u_1} x₀
          (@AddMonoid.toAddZeroClass.{u_1} x₀
            (@AddMonoidWithOne.toAddMonoid.{u_1} x₀ inst_scmdb0))))
      (@AddMonoidWithOne.toOne.{u_1} x₀ inst_scmdb0)
      (@Preorder.toLE.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))]
  [@CharZero.{u_1} x₀ inst_scmdb0] {x₁ x₂ : Nat} [inst_scmdb2 : Nat.AtLeastTwo x₂] :
  Iff
    (@LT.lt.{u_1} x₀ (@Preorder.toLT.{u_1} x₀ (@PartialOrder.toPreorder.{u_1} x₀ inst_scmdb1))
      (@Nat.cast.{u_1} x₀ (@AddMonoidWithOne.toNatCast.{u_1} x₀ inst_scmdb0) x₁)
      (@OfNat.ofNat.{u_1} x₀ x₂
        (@instOfNatAtLeastTwo.{u_1} x₀ x₂ (@AddMonoidWithOne.toNatCast.{u_1} x₀ inst_scmdb0)
          inst_scmdb2)))
    (@LT.lt.{0} Nat instLTNat x₁ (@OfNat.ofNat.{0} Nat x₂ (instOfNatNat x₂)))
```


# stmt|too_long

## c=677804 _private.Mathlib.RingTheory.Extension.Cotangent.Basis.0.Algebra.Generators.PresentationOfFreeCotangent.Aux.basis_inl  [theorem; Mathlib.RingTheory.Extension.Cotangent.Basis]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 13460734 characters, over maxRenderChars = 262144
```

```

## c=439638 Quaternion.fst_re_dualNumberEquiv_symm  [theorem; Mathlib.Algebra.DualQuaternion]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 489703 characters, over maxRenderChars = 262144
```

```

## c=439679 Quaternion.imJ_snd_dualNumberEquiv  [theorem; Mathlib.Algebra.DualQuaternion]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 332434 characters, over maxRenderChars = 262144
```

```

## c=26467 Algebra.IsUnramifiedAt.exists_primesOver_under_adjoin_eq_singleton_and_residueField_bijective  [theorem; Mathlib.RingTheory.Unramified.LocalStructure]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 264462 characters, over maxRenderChars = 262144
```

```

## c=483962 StandardEtalePair.aeval_X_g_mul_mk_X  [theorem; Mathlib.RingTheory.Etale.StandardEtale]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 326934 characters, over maxRenderChars = 262144
```

```

## c=439660 Quaternion.imI_snd_dualNumberEquiv  [theorem; Mathlib.Algebra.DualQuaternion]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 332434 characters, over maxRenderChars = 262144
```

```

## c=456463 RootPairing.GeckConstruction.coe_genWeightSpace_zero_eq_span_range_u  [theorem; Mathlib.LinearAlgebra.RootSystem.GeckConstruction.Semisimple]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'binder_info_mismatch'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 285331 characters, over maxRenderChars = 262144
```

```

## c=529025 Submodule.mulMap_op  [theorem; Mathlib.LinearAlgebra.TensorProduct.Submodule]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 647304 characters, over maxRenderChars = 262144
```

```

## c=399526 NumberField.mixedEmbedding.euclidean.volumePreserving_toMixed_symm  [theorem; Mathlib.NumberTheory.NumberField.CanonicalEmbedding.Basic]  L6 too_long n=0 spans=0/0
tries: [[0, 'binder_info_mismatch'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'binder_info_mismatch'], [4, 'binder_info_mismatch'], [5, 'binder_info_mismatch'], [6, 'too_long']]
err: 306114 characters, over maxRenderChars = 262144
```

```

## c=253551 KaehlerDifferential.End_equiv_aux  [theorem; Mathlib.RingTheory.Kaehler.Basic]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 3570106 characters, over maxRenderChars = 262144
```

```

## c=439921 Quaternion.snd_re_dualNumberEquiv_symm  [theorem; Mathlib.Algebra.DualQuaternion]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 489703 characters, over maxRenderChars = 262144
```

```

## c=112753 CategoryTheory.PreOneHypercover.sieve₁'_cylinder  [theorem; Mathlib.CategoryTheory.Sites.Hypercover.Homotopy]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 401566 characters, over maxRenderChars = 262144
```

```

## c=30811 AlgebraicGeometry.ProjectiveSpectrum.Proj.toStalk_stalkMap_toSpec  [theorem; Mathlib.AlgebraicGeometry.ProjectiveSpectrum.Scheme]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 420257 characters, over maxRenderChars = 262144
```

```

## c=32283 AlgebraicGeometry.Scheme.IdealSheafData.ideal_le_comap_ideal  [theorem; Mathlib.AlgebraicGeometry.IdealSheaf.Basic]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 289118 characters, over maxRenderChars = 262144
```

```

## c=32364 AlgebraicGeometry.Scheme.IdealSheafData.isLocalization_away  [theorem; Mathlib.AlgebraicGeometry.IdealSheaf.Subscheme]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 604142 characters, over maxRenderChars = 262144
```

```

## c=112689 CategoryTheory.PreOneHypercover.isoMk_aux  [theorem; Mathlib.CategoryTheory.Sites.Hypercover.One]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 7296828 characters, over maxRenderChars = 262144
```

```

## c=439635 Quaternion.fst_imI_dualNumberEquiv_symm  [theorem; Mathlib.Algebra.DualQuaternion]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 489705 characters, over maxRenderChars = 262144
```

```

## c=116539 CategoryTheory.Pseudofunctor.DescentData.subtypeCompatibleHomEquiv_toCompatible_presheafHomObjHomEquiv  [theorem; Mathlib.CategoryTheory.Sites.Descent.DescentData]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 435635 characters, over maxRenderChars = 262144
```

```

## c=677844 _private.Mathlib.RingTheory.Extension.Cotangent.Basis.0.Algebra.Generators.PresentationOfFreeCotangent.Aux.map_ofComp_mk  [theorem; Mathlib.RingTheory.Extension.Cotangent.Basis]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 13918927 characters, over maxRenderChars = 262144
```

```

## c=139489 CochainComplex.cm5b.i_f_comp  [theorem; Mathlib.Algebra.Homology.Factorizations.CM5b]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 267664 characters, over maxRenderChars = 262144
```

```

## c=682418 _private.Mathlib.RingTheory.Smooth.NoetherianDescent.0.Algebra.Smooth.DescentAux.exists_kerSquareLift_comp_eq_id  [theorem; Mathlib.RingTheory.Smooth.NoetherianDescent]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 2513006 characters, over maxRenderChars = 262144
```

```

## c=439920 Quaternion.snd_imK_dualNumberEquiv_symm  [theorem; Mathlib.Algebra.DualQuaternion]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 489705 characters, over maxRenderChars = 262144
```

```

## c=439649 Quaternion.imI_fst_dualNumberEquiv  [theorem; Mathlib.Algebra.DualQuaternion]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 332434 characters, over maxRenderChars = 262144
```

```

## c=439687 Quaternion.imK_fst_dualNumberEquiv  [theorem; Mathlib.Algebra.DualQuaternion]  L6 too_long n=0 spans=0/0
tries: [[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]
err: 332434 characters, over maxRenderChars = 262144
```

```

## c=112523 CategoryTheory.PreOneHypercover.congrIndexOneOfEq_equiv  [theorem; Mathlib.CategoryTheory.Sites.Hypercover.One]  L6 too_long n=0 spans=0/0
tries: [[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]
err: 474935 characters, over maxRenderChars = 262144
```

```
