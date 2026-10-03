# refused, class `no_render`: 20 of 150 (seed 20261003)

## row 7026 `AdicCompletion.val_sum_apply` (Mathlib.RingTheory.AdicCompletion.Basic)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `elab_error` level `6` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]` err `failed to synthesize instance of type class
  AddCommMonoid
    { x_scmdb1 //
      ∀ {x_scmdb2 x_scmdb3 : ℕ} (x_scmdb4 : x_scmdb2 ≤ x_scmdb3),
        (AdicCompletion.transitionMap x₁ x₂ x_scmdb4) (x_scmdb1 x_scmdb3) = x_scmdb1 x_scmdb2 }

Hint: Type class instance resolution failures can be inspec`
- renamed: `None`

err:
```

```

source declaration:
```lean
lemma val_sum_apply {ι : Type*} (s : Finset ι) (f : ι → AdicCompletion I M) (n : ℕ) :
    (∑ i ∈ s, f i).val n = ∑ i ∈ s, (f i).val n := by simp
```

stored statement render:
```lean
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
          (@CommSemiring.toSemiring.{u_1} x₀ (@CommRing.toCommSemiri
```

stored canonical proof:
```lean
<none>
```

## row 7478 `Affine.Simplex.orthogonalProjectionSpan_restrict` (Mathlib.Geometry.Euclidean.Projection)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `too_long` level `6` tries `[[0, 'elab_error'], [1, 'delab_error'], [2, 'delab_error'], [3, 'delab_error'], [4, 'delab_error'], [5, 'delab_error'], [6, 'too_long']]` err `11428698 characters, over maxRenderChars = 262144`
- renamed: `None`

err:
```

```

source declaration:
```lean
@[simp] lemma orthogonalProjectionSpan_restrict {n : ℕ} (s : Simplex 𝕜 P n)
    (S : AffineSubspace 𝕜 P) (hS : affineSpan 𝕜 (Set.range s.points) ≤ S) (p : S) :
    haveI := Nonempty.map (AffineSubspace.inclusion hS) inferInstance
    ((s.restrict S hS).orthogonalProjectionSpan p : P) = s.orthogonalProjectionSpan p := by
  rw [eq_comm]
  convert! (s.restrict S hS).orthogonalProjectionSpan_map S.subtypeₐᵢ p
```

stored statement render:
```lean
<none>
```

stored canonical proof:
```lean
<none>
```

## row 12211 `AlgebraicGeometry.ProjectiveSpectrum.Proj.stalkMap_toSpec` (Mathlib.AlgebraicGeometry.ProjectiveSpectrum.Scheme)

- check `no_render`, raw `None`, tags `['uses_local_notation']`, stmt `stmt`
- render: status `too_long` level `6` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'too_long']]` err `546606 characters, over maxRenderChars = 262144`
- renamed: `None`

err:
```

```

source declaration:
```lean
set_option backward.isDefEq.respectTransparency.types false in
lemma stalkMap_toSpec (f) (x : pbo f) {m} (f_deg : f ∈ 𝒜 m) (hm : 0 < m) :
    (toSpec 𝒜 f).stalkMap x =
      (specStalkEquiv 𝒜 f x f_deg hm).hom ≫ (Proj.stalkIso' 𝒜 x.1).toCommRingCatIso.inv ≫
      ((Proj.toLocallyRingedSpace 𝒜).restrictStalkIso (Opens.isOpenEmbedding _) x).inv := by
  refine CommRingCat.hom_ext <|
    IsLocalization.ringHom_ext (R := A⁰_ f) ((toSpec 𝒜 f).base x).asIdeal.primeCompl
      (S := (Spec.structureSheaf (A⁰_ f)).presheaf.stalk ((toSpec 𝒜 f).base x)) <| ?_
  ext a
  refine congr($(toStalk_stalkMap_toSpec 𝒜 f x) _).trans ?_
  rw [awayToΓ_ΓToStalk, ← toStalk_specStalkEquiv, Category.assoc]; rfl
```

stored statement render:
```lean
<none>
```

stored canonical proof:
```lean
<none>
```

## row 15196 `AlgebraicGeometry.ΓSpec.toSpecΓ_unop` (Mathlib.AlgebraicGeometry.GammaSpecAdjunction)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `too_long` level `6` tries `[[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]` err `1648310 characters, over maxRenderChars = 262144`
- renamed: `None`

err:
```

```

source declaration:
```lean
set_option backward.isDefEq.respectTransparency.types false in
lemma toSpecΓ_unop (R : CommRingCatᵒᵖ) :
    AlgebraicGeometry.toSpecΓ (Opposite.unop R) = CommRingCat.ofHom (algebraMap _ _) := rfl
```

stored statement render:
```lean
<none>
```

stored canonical proof:
```lean
<none>
```

## row 31891 `CategoryTheory.GrothendieckTopology.MayerVietorisSquare.mk₀_f_comp_biprodAddEquiv_symm_biprodIsoProd_hom` (Mathlib.CategoryTheory.Sites.SheafCohomology.MayerVietoris)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `too_long` level `6` tries `[[0, 'mismatch'], [1, 'delab_error'], [2, 'delab_error'], [3, 'delab_error'], [4, 'delab_error'], [5, 'delab_error'], [6, 'too_long']]` err `941672 characters, over maxRenderChars = 262144`
- renamed: `None`

err:
```

```

source declaration:
```lean
set_option backward.isDefEq.respectTransparency false in
attribute [local simp] sub_eq_add_neg in
lemma mk₀_f_comp_biprodAddEquiv_symm_biprodIsoProd_hom
    {n : ℕ} (x : ↑(F.H' n S.X₂ ⊞ F.H' n S.X₃)) :
    (Ext.mk₀ S.shortComplex.f).comp
      (Ext.biprodAddEquiv.symm ((AddCommGrpCat.biprodIsoProd _ _).hom x)) (zero_add n) =
    (S.fromBiprod F n x) := by
  obtain ⟨⟨x₂, x₃⟩, rfl⟩ :=
    (AddCommGrpCat.biprodIsoProd _ _).addCommGroupIsoToAddEquiv.symm.surjective x
  dsimp
  rw [Ext.biprodAddEquiv_symm_apply,
    Iso.addCommGroupIsoToAddEquiv_symm_apply,
    fromBiprod_biprodIsoProd_inv_apply]
  cat_disch
```

stored statement render:
```lean
<none>
```

stored canonical proof:
```lean
<none>
```

## row 59871 `Complex.cpow_ofNat_inv_pow` (Mathlib.Analysis.SpecialFunctions.Pow.Complex)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `mismatch` level `6` tries `[[0, 'elab_error'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]` err `(no structural difference found)`
- renamed: `None`

err:
```

```

source declaration:
```lean
@[simp]
lemma cpow_ofNat_inv_pow (x : ℂ) (n : ℕ) [n.AtLeastTwo] :
    (x ^ ((ofNat(n) : ℂ)⁻¹)) ^ (ofNat(n) : ℕ) = x :=
  cpow_nat_inv_pow _ (NeZero.ne n)
```

stored statement render:
```lean
(x₀ : Complex) (x₁ : Nat) [inst_scmdb0 : Nat.AtLeastTwo x₁] :
  @Eq.{1} Complex
    (@HPow.hPow.{0, 0, 0} Complex Nat Complex
      (@instHPow.{0, 0} Complex Nat
        (@NPow.toPow.{0} Complex
          (@Monoid.toNPow.{0} Complex (@Semiring.toMonoid.{0} Complex Complex.instSemiring))))
      (@HPow.hPow.{0, 0, 0} Complex Complex Complex
        (@instHPow.{0, 0} Complex Complex Complex.instPow) x₀
        (@Inv.inv.{0} Complex Complex.instInv
          (@OfNat.ofNat.{0} Complex x₁
            (@instOfNatAtLeastTwo.{0} Complex x₁ Complex.instNatCast inst_scmdb0))))
      (@OfNat.ofNat.{0} Nat x₁ (instOfNatNat x₁)))
    x₀
```

stored canonical proof:
```lean
<none>
```

## row 60742 `Complex.pow_cpow_ofNat_inv` (Mathlib.Analysis.SpecialFunctions.Pow.Complex)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `mismatch` level `6` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'mismatch']]` err `(no structural difference found)`
- renamed: `None`

err:
```

```

source declaration:
```lean
lemma pow_cpow_ofNat_inv {x : ℂ} {n : ℕ} [n.AtLeastTwo] (hlt : -(π / OfNat.ofNat n) < x.arg)
    (hle : x.arg ≤ π / OfNat.ofNat n) :
    (x ^ ofNat(n)) ^ ((OfNat.ofNat n : ℂ)⁻¹) = x :=
  pow_cpow_nat_inv (NeZero.ne n) hlt hle
```

stored statement render:
```lean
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
         
```

stored canonical proof:
```lean
<none>
```

## row 98385 `HasMFDerivWithinAt.inv'` (Mathlib.Geometry.Manifold.MFDeriv.SpecificFunctions)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `elab_error` level `6` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'binder_info_mismatch'], [6, 'elab_error']]` err `Could not find a model with corners for `x₇`.

Hint: failures to find a model with corners can be debugged with the command `set_option trace.Elab.DiffGeo.MDiff true`.`
- renamed: `None`

err:
```

```

source declaration:
```lean
lemma HasMFDerivWithinAt.inv' (hp : HasMFDerivWithinAt I 𝓘(𝕜, F') p s z p') (hp_ne : p z ≠ 0) :
    HasMFDerivWithinAt I 𝓘(𝕜, F') (p⁻¹) s z (-((p z)⁻¹ •> p' <• (p z)⁻¹) : E →L[𝕜] F') :=
  (hasFDerivAt_inv' hp_ne).hasMFDerivAt.comp_hasMFDerivWithinAt (hf := hp)
```

stored statement render:
```lean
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
              
```

stored canonical proof:
```lean
<none>
```

## row 125372 `Mathlib.Tactic.Algebra.rat_ofNat_smul_2` (Mathlib.Tactic.Algebra.Lemmas)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `mismatch` level `6` tries `[[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]` err `(no structural difference found)`
- renamed: `None`

err:
```

```

source declaration:
```lean
theorem rat_ofNat_smul_2 {R A} [Field R] [Field A] [Algebra R A] {a : A}
    [n.AtLeastTwo] [d.AtLeastTwo] :
    ((- ofNat(n)) / ofNat(d) : R) • a = ((- ofNat(n)) / ofNat(d)) * a := by
  simp [Algebra.smul_def, ← nat_rawCast_2]
```

stored statement render:
```lean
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
         
```

stored canonical proof:
```lean
<none>
```

## row 151345 `NNRat.ofNat_lt_cast` (Mathlib.Data.Rat.Cast.Order)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `mismatch` level `6` tries `[[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]` err `(no structural difference found)`
- renamed: `None`

err:
```

```

source declaration:
```lean
@[simp] lemma ofNat_lt_cast : ofNat(n) < (p : K) ↔ OfNat.ofNat n < p := by
  simp [← cast_lt (K := K)]
```

stored statement render:
```lean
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
                  
```

stored canonical proof:
```lean
<none>
```

## row 152743 `Nat.ceil_add_ofNat` (Mathlib.Algebra.Order.Floor.Semiring)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `mismatch` level `6` tries `[[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]` err `(no structural difference found)`
- renamed: `None`

err:
```

```

source declaration:
```lean
theorem ceil_add_ofNat (ha : 0 ≤ a) (n : ℕ) [n.AtLeastTwo] :
    ⌈a + ofNat(n)⌉₊ = ⌈a⌉₊ + ofNat(n) :=
  ceil_add_natCast ha n
```

stored statement render:
```lean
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
    (@Nat
```

stored canonical proof:
```lean
<none>
```

## row 154006 `Nat.not_ofNat_lt_one` (Mathlib.Data.Nat.Cast.Order.Basic)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `mismatch` level `6` tries `[[0, 'mismatch'], [1, 'mismatch'], [2, 'elab_error'], [3, 'mismatch'], [4, 'elab_error'], [5, 'elab_error'], [6, 'mismatch']]` err `(no structural difference found)`
- renamed: `None`

err:
```

```

source declaration:
```lean
@[simp]
theorem not_ofNat_lt_one : ¬(ofNat(n) : α) < 1 :=
  mt le_of_lt not_ofNat_le_one
```

stored statement render:
```lean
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

stored canonical proof:
```lean
<none>
```

## row 154125 `Nat.ofNat_le` (Mathlib.Data.Nat.Cast.Order.Basic)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `mismatch` level `6` tries `[[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]` err `(no structural difference found)`
- renamed: `None`

err:
```

```

source declaration:
```lean
theorem ofNat_le :
    (ofNat(m) : α) ≤ (ofNat(n) : α) ↔ (OfNat.ofNat m : ℕ) ≤ OfNat.ofNat n :=
  cast_le
```

stored statement render:
```lean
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
          inst_
```

stored canonical proof:
```lean
<none>
```

## row 154126 `Nat.ofNat_le_cast` (Mathlib.Data.Nat.Cast.Order.Basic)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `mismatch` level `6` tries `[[0, 'mismatch'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]` err `(no structural difference found)`
- renamed: `None`

err:
```

```

source declaration:
```lean
@[simp]
theorem ofNat_le_cast : (ofNat(m) : α) ≤ n ↔ (OfNat.ofNat m : ℕ) ≤ n :=
  cast_le
```

stored statement render:
```lean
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

stored canonical proof:
```lean
<none>
```

## row 157513 `NumberField.mixedEmbedding.euclidean.volumePreserving_toMixed_symm` (Mathlib.NumberTheory.NumberField.CanonicalEmbedding.Basic)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `too_long` level `6` tries `[[0, 'binder_info_mismatch'], [1, 'binder_info_mismatch'], [2, 'binder_info_mismatch'], [3, 'binder_info_mismatch'], [4, 'binder_info_mismatch'], [5, 'binder_info_mismatch'], [6, 'too_long']]` err `306114 characters, over maxRenderChars = 262144`
- renamed: `None`

err:
```

```

source declaration:
```lean
open scoped Classical in
theorem volumePreserving_toMixed_symm :
    MeasurePreserving (toMixed K).symm := by
  have : MeasurePreserving (toMixed K).toHomeomorph.toMeasurableEquiv := volumePreserving_toMixed K
  exact this.symm
```

stored statement render:
```lean
<none>
```

stored canonical proof:
```lean
<none>
```

## row 177018 `Quaternion.fst_re_dualNumberEquiv_symm` (Mathlib.Algebra.DualQuaternion)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `too_long` level `6` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]` err `489703 characters, over maxRenderChars = 262144`
- renamed: `None`

err:
```

```

source declaration:
```lean
@[simp]
theorem fst_re_dualNumberEquiv_symm (d : DualNumber (Quaternion R)) :
    (dualNumberEquiv.symm d).re.fst = d.fst.re :=
  rfl
```

stored statement render:
```lean
<none>
```

stored canonical proof:
```lean
<none>
```

## row 177167 `Quaternion.snd_re_dualNumberEquiv_symm` (Mathlib.Algebra.DualQuaternion)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `too_long` level `6` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]` err `489703 characters, over maxRenderChars = 262144`
- renamed: `None`

err:
```

```

source declaration:
```lean
@[simp]
theorem snd_re_dualNumberEquiv_symm (d : DualNumber (Quaternion R)) :
    (dualNumberEquiv.symm d).re.snd = d.snd.re :=
  rfl
```

stored statement render:
```lean
<none>
```

stored canonical proof:
```lean
<none>
```

## row 178278 `RCLike.norm_ofNat` (Mathlib.Analysis.RCLike.Basic)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `mismatch` level `6` tries `[[0, 'elab_error'], [1, 'mismatch'], [2, 'mismatch'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'mismatch']]` err `(no structural difference found)`
- renamed: `None`

err:
```

```

source declaration:
```lean
@[simp, rclike_simps]
theorem norm_ofNat (n : ℕ) [n.AtLeastTwo] : ‖(ofNat(n) : K)‖ = ofNat(n) :=
  norm_natCast n
```

stored statement render:
```lean
{x₀ : Type u_1} [inst_scmdb0 : RCLike.{u_1} x₀] (x₁ : Nat)
  [inst_scmdb1 : Nat.AtLeastTwo x₁] :
  @Eq.{1} Real
    (@Norm.norm.{u_1} x₀
      (@NormedField.toNorm.{u_1} x₀
        (@DenselyNormedField.toNormedField.{u_1} x₀
          (@RCLike.toDenselyNormedField.{u_1} x₀ inst_scmdb0)))
      (@OfNat.ofNat.{u_1} x₀ x₁
        (@instOfNatAtLeastTwo.{u_1} x₀ x₁
          (@AddMonoidWithOne.toNatCast.{u_1} x₀
            (@AddGroupWithOne.toAddMonoidWithOne.{u_1} x₀
              (@Ring.toAddGroupWithOne.{u_1} x₀
                (@DivisionRing.toRing.{u_1} x₀
                  (@Field.toDivisionRing.{u_1} x₀
                    (@NormedField.toField.{u_1} x₀
                      (@DenselyNormedField.toNormedField.{u_1} x₀
                        (@RCLike.toDenselyNormedField.{u_1} x₀ inst_scmdb0))))))))
          inst_scmdb1)))
    (@OfNat.ofNat.{0} Real x₁ (@instOfNatAtLeastTwo.{0} Real x₁ Real.instNatCast inst_scmdb1))
```

stored canonical proof:
```lean
<none>
```

## row 213495 `Traversable.naturality'` (Mathlib.Control.Traversable.Lemmas)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `elab_error` level `6` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'elab_error'], [4, 'elab_error'], [5, 'elab_error'], [6, 'elab_error']]` err `Application type mismatch: The argument
  x₀ x₃
has type
  Type u
of sort `Type (u + 1)` but is expected to have type
  x₁ ?m.1
of sort `Type u` in the application
  (fun {x₆} => x₄.app x₆) (x₀ x₃)`
- renamed: `None`

err:
```

```

source declaration:
```lean
theorem naturality' (η : ApplicativeTransformation F G) (x : t (F α)) :
    η (sequence x) = sequence (@η _ <$> x) := by simp [sequence, naturality, traverse_map]
```

stored statement render:
```lean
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

stored canonical proof:
```lean
<none>
```

## row 217269 `ValuationSubring.unitsModPrincipalUnitsEquivResidueFieldUnits_comp_quotientGroup_mk` (Mathlib.RingTheory.Valuation.ValuationSubring)

- check `no_render`, raw `None`, tags `[]`, stmt `stmt`
- render: status `too_long` level `6` tries `[[0, 'elab_error'], [1, 'elab_error'], [2, 'elab_error'], [3, 'mismatch'], [4, 'mismatch'], [5, 'mismatch'], [6, 'too_long']]` err `298021 characters, over maxRenderChars = 262144`
- renamed: `None`

err:
```

```

source declaration:
```lean
set_option backward.isDefEq.respectTransparency false in
theorem unitsModPrincipalUnitsEquivResidueFieldUnits_comp_quotientGroup_mk :
    (A.unitsModPrincipalUnitsEquivResidueFieldUnits : _ ⧸ Subgroup.comap _ _ →* _).comp
        (QuotientGroup.mk' (A.principalUnitGroup.subgroupOf A.unitGroup)) =
      A.unitGroupToResidueFieldUnits := rfl
```

stored statement render:
```lean
<none>
```

stored canonical proof:
```lean
<none>
```

