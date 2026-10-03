# not_written Prop-valued instances: seeded sample (20 of 14783, seed 20261003)

## row 814 `AddAction.finite_quotient_of_finite_quotient_of_finite_quotient` (Mathlib.GroupTheory.GroupAction.Quotient) — body form `:= by`

```lean
@[to_additive]
instance finite_quotient_of_finite_quotient_of_finite_quotient {H : Subgroup G}
    [Finite (orbitRel.Quotient G X)] [Finite (G ⧸ H)] :
    Finite <| orbitRel.Quotient H X := by
  rw [(equivSubgroupOrbits X H).finite_iff]
  infer_instance
```

## row 8397 `AffineSubspace.instNonemptySubtypeMemMk'` (Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs) — body form `:= term`

```lean
instance (p : P) (direction : Submodule k V) : Nonempty (mk' p direction) :=
  ⟨⟨p, self_mem_mk' p direction⟩⟩
```

## row 13085 `AlgebraicGeometry.Scheme.Modules.instFaithfulPresheafAbCarrierCommRingCatToPresheaf` (Mathlib.AlgebraicGeometry.Modules.Sheaf) — body form `:= term`

```lean
instance : (toPresheaf X).Faithful := .comp _ (PresheafOfModules.toPresheaf _)
```

## row 19045 `BooleanSubalgebra.instSubsingletonOfIsEmpty` (Mathlib.Order.BooleanSubalgebra) — body form `:= term`

```lean
instance [IsEmpty α] : Subsingleton (BooleanSubalgebra α) := SetLike.coe_injective.subsingleton
```

## row 40902 `CategoryTheory.Mono.ι_of_coproductDisjoint` (Mathlib.CategoryTheory.Limits.Shapes.DisjointCoproduct) — body form `:= term`

```lean
instance _root_.CategoryTheory.Mono.ι_of_coproductDisjoint [HasCoproduct X] (i : ι) :
    Mono (Sigma.ι X i) :=
  CoproductDisjoint.mono_inj (colimit.isColimit _) i
```

## row 42814 `CategoryTheory.MorphismProperty.instHasPushoutsAlongOfHasPushouts` (Mathlib.CategoryTheory.MorphismProperty.Limits) — body form `where`

```lean
instance [P.HasPushouts] {X Y : C} {f : X ⟶ Y} : P.HasPushoutsAlong f where
  hasPushout _ := hasPushout _
```

## row 46737 `CategoryTheory.Pretriangulated.instHasBinaryBiproducts` (Mathlib.CategoryTheory.Triangulated.Pretriangulated) — body form `:= term`

```lean
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
instance : HasBinaryBiproducts C := ⟨fun X₁ X₃ => by
  obtain ⟨X₂, inl, snd, mem⟩ := distinguished_cocone_triangle₂ (0 : X₃ ⟶ X₁⟦(1 : ℤ)⟧)
  obtain ⟨inr : X₃ ⟶ X₂, inr_snd : 𝟙 _ = inr ≫ snd⟩ :=
    Triangle.coyoneda_exact₃ _ mem (𝟙 X₃) (by simp)
  obtain ⟨fst : X₂ ⟶ X₁, hfst : 𝟙 X₂ - snd ≫ inr = fst ≫ inl⟩ :=
    Triangle.coyoneda_exact₂ _ mem (𝟙 X₂ - snd ≫ inr) (by
      dsimp
      simp only [sub_comp, assoc, id_comp, ← inr_snd, comp_id, sub_self])
  refine ⟨⟨binaryBiproductData _ mem rfl inr inr_snd.symm fst ?_⟩⟩
  dsimp
  simp only [← hfst, sub_add_cancel]⟩
```

## row 53431 `CategoryTheory.instHasInjectiveDimensionLTSucc` (Mathlib.CategoryTheory.Abelian.Injective.Dimension) — body form `:= term`

```lean
instance [HasInjectiveDimensionLT X n] :
    HasInjectiveDimensionLT X n.succ :=
  inferInstanceAs (HasInjectiveDimensionLT X (n + 1))
```

## row 73463 `ENNReal.instMeasurableMul₂` (Mathlib.MeasureTheory.Constructions.BorelSpace.Real) — body form `:= by`

```lean
instance instMeasurableMul₂ : MeasurableMul₂ ℝ≥0∞ := by
  refine ⟨measurable_of_measurable_nnreal_nnreal ?_ ?_ ?_⟩
  · simp only [← ENNReal.coe_mul, measurable_mul.coe_nnreal_ennreal]
  · simp only [ENNReal.top_mul', ENNReal.coe_eq_zero]
    exact measurable_const.piecewise (measurableSet_singleton _) measurable_const
  · simp only [ENNReal.mul_top', ENNReal.coe_eq_zero]
    exact measurable_const.piecewise (measurableSet_singleton _) measurable_const
```

## row 83180 `Finite.Set.finite_image2` (Mathlib.Data.Finite.Prod) — body form `:= by`

```lean
instance finite_image2 (f : α → β → γ) (s : Set α) (t : Set β) [Finite s] [Finite t] :
    Finite (image2 f s t : Set γ) := by
  rw [← image_prod]
  infer_instance
```

## row 91733 `FirstOrder.Language.instOrderedStructure` (Mathlib.ModelTheory.Order) — body form `:= by`

```lean
instance : @OrderedStructure L M _ (L.leOfStructure M) _ := by
  let := L.leOfStructure M
  constructor
  simp only [Fin.forall_fin_succ_pi, Fin.cons_zero, Fin.forall_fin_zero_pi]
  intros
  rfl
```

## row 95009 `Function.nontrivial` (Mathlib.Logic.Nontrivial.Basic) — body form `:= term`

```lean
instance Function.nontrivial [h : Nonempty α] [Nontrivial β] : Nontrivial (α → β) :=
  h.elim fun a ↦ Pi.nontrivial_at a
```

## row 116123 `LieDerivation.IsKilling.instIsKilling_range_ad` (Mathlib.Algebra.Lie.Derivation.Killing) — body form `:= term`

```lean
instance instIsKilling_range_ad : LieAlgebra.IsKilling R 𝕀 :=
  (LieEquiv.ofInjective (ad R L) (injective_ad_of_center_eq_bot <| by simp)).isKilling
```

## row 130794 `MeasurableSMul₂.toMeasurableSMul` (Mathlib.MeasureTheory.Group.Arithmetic) — body form `where`

```lean
@[to_additive]
instance (priority := 100) MeasurableSMul₂.toMeasurableSMul [MeasurableSMul₂ M X] :
    MeasurableSMul M X where
```

## row 165862 `Pi.supConvergenceClass` (Mathlib.Topology.Order.MonotoneConvergence) — body form `:= by`

```lean
instance Pi.supConvergenceClass
    {ι : Type*} {α : ι → Type*} [∀ i, Preorder (α i)] [∀ i, TopologicalSpace (α i)]
    [∀ i, SupConvergenceClass (α i)] : SupConvergenceClass (∀ i, α i) := by
  refine ⟨fun f s h => ?_⟩
  simp only [isLUB_pi, ← range_domRestrict] at h
  exact tendsto_pi_nhds.2 fun i => tendsto_atTop_isLUB ((monotone_eval _).domRestrict _) (h i)
```

## row 196229 `Sigma.instIsTransLex` (Mathlib.Data.Sigma.Lex) — body form `:= term`

```lean
instance [IsTrans ι r] [∀ i, IsTrans (α i) (s i)] : IsTrans _ (Lex r s) :=
  ⟨by
    rintro _ _ _ (⟨a, b, hij⟩ | ⟨a, b, hab⟩) (⟨_, c, hk⟩ | ⟨_, c, hc⟩)
    · exact Lex.left _ _ (_root_.trans hij hk)
    · exact Lex.left _ _ hij
    · exact Lex.left _ _ hk
    · exact Lex.right _ _ (_root_.trans hab hc)⟩
```

## row 215058 `UniformSpace.Completion.completeSpace` (Mathlib.Topology.UniformSpace.Completion) — body form `:= term`

```lean
instance completeSpace : CompleteSpace (Completion α) :=
  SeparationQuotient.instCompleteSpace
```

## row 215760 `Unitization.instSMulCommClass` (Mathlib.Algebra.Algebra.Unitization) — body form `:= term`

```lean
instance instSMulCommClass [SMul T R] [SMul T A] [SMul S R] [SMul S A] [SMulCommClass T S R]
    [SMulCommClass T S A] : SMulCommClass T S (Unitization R A) :=
  equiv.smulCommClass T S
```

## row 237205 `instR1SpaceProd` (Mathlib.Topology.Separation.Basic) — body form `:= term`

```lean
instance [TopologicalSpace Y] [R1Space Y] : R1Space (X × Y) :=
  .inf (.induced _) (.induced _)
```

## row 239674 `isNoetherian_of_isNoetherianRing_of_finite` (Mathlib.RingTheory.Noetherian.Basic) — body form `:= term`

```lean
instance isNoetherian_of_isNoetherianRing_of_finite (R M : Type*)
    [Ring R] [AddCommGroup M] [Module R M] [IsNoetherianRing R] [Module.Finite R M] :
    IsNoetherian R M :=
  have ⟨_, _, h⟩ := Module.Finite.exists_fin' R M
  isNoetherian_of_surjective _ (LinearMap.range_eq_top.mpr h)
```

