
## lane[5] c=153139 `Continuous.finset_inf` stmt L0 alpha (Mathlib.Topology.Order.Lattice)
scope lines above (last 25):
```
variable {L X : Type*} [TopologicalSpace L] [TopologicalSpace X]
namespace Filter.Tendsto
section SupInf
variable {α : Type*} {l : Filter α} {f g : α → L} {x y : L}
end SupInf
open Finset
variable {ι α : Type*} {s : Finset ι} {f : ι → α → L} {l : Filter α} {g : ι → L}
end Filter.Tendsto
section Sup
variable [Max L] [ContinuousSup L] {f g : X → L} {s : Set X} {x : X}
end Sup
section Inf
variable [Min L] [ContinuousInf L] {f g : X → L} {s : Set X} {x : X}
end Inf
section FinsetSup'
variable {ι : Type*} [SemilatticeSup L] [ContinuousSup L] {s : Finset ι}
end FinsetSup'
section FinsetSup
variable {ι : Type*} [SemilatticeSup L] [OrderBot L] [ContinuousSup L] {s : Finset ι}
end FinsetSup
section FinsetInf'
variable {ι : Type*} [SemilatticeInf L] [ContinuousInf L] {s : Finset ι}
end FinsetInf'
section FinsetInf
variable {ι : Type*} [SemilatticeInf L] [OrderTop L] [ContinuousInf L] {s : Finset ι}
```
source header:
```lean
lemma Continuous.finset_inf (hs : ∀ i ∈ s, Continuous (f i)) : Continuous (s.inf f)
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [TopologicalSpace x₀]
  [TopologicalSpace x₁] {x₂ : Type u_3} [SemilatticeInf x₀] [OrderTop x₀] [ContinuousInf x₀]
  {x₃ : Finset x₂} {x₄ : x₂ → x₁ → x₀} (h₀ : ∀ x₅ ∈ x₃, Continuous (x₄ x₅)) :
  Continuous (Finset.inf x₃ x₄)
```
kernel type (DAG, explicit):
```
∀ {L : Sort}, ∀ {X : Sort}, ∀ [inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.4 : (TopologicalSpace L)], ∀ [inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.7 : (TopologicalSpace X)], ∀ {ι : Sort}, ∀ [inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.11 : (SemilatticeInf L)], ∀ [inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.14 : (OrderTop L (Preorder.toLE L (PartialOrder.toPreorder L (SemilatticeInf.toPartialOrder L inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.11))))], ∀ [inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.17 : (ContinuousInf L inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.4 (SemilatticeInf.toMin L inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.11))], ∀ {s : (Finset ι)}, ∀ {f : ∀ (a._@._internal._hyg.0 : ι), ∀ (a._@._internal._hyg.0 : X), L}, ∀ (hs : ∀ (i : ι), ∀ (a._@._internal._hyg.0 : (Membership.mem ι (Finset ι) (SetLike.instMembership (Finset ι) ι (Finset.instSetLike ι)) s i)), (Continuous X L inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.7 inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.4 (f i))), (Continuous X L inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.7 inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.4 (Finset.inf ∀ (a._@._internal._hyg.0 : X), L ι (Pi.instSemilatticeInf X fun (a._@._internal._hyg.0 : X), L fun (i : X), inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.11) (Pi.instOrderTop X fun (a._@._internal._hyg.0 : X), L fun (i : X), (Preorder.toLE L (PartialOrder.toPreorder L (SemilatticeInf.toPartialOrder L inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.11))) fun (i : X), inst._@.Mathlib.Topology.Order.Lattice.2510480356._hygCtx._hyg.14) s f))
```

## lane[10] c=236012 `Int.padicValuation_self` stmt L0 alpha (Mathlib.NumberTheory.Padics.PadicNumbers)
scope lines above (last 25):
```
open WithZero
```
source header:
```lean
lemma Int.padicValuation_self (p : ℕ) [Fact p.Prime] :
    Int.padicValuation p p = exp (-1)
```
render:
```lean
(x₀ : ℕ) [Fact (Nat.Prime x₀)] :
  (Int.padicValuation x₀) ↑x₀ = WithZero.exp (-1)
```
kernel type (DAG, explicit):
```
∀ (p : Nat), ∀ [inst._@.Mathlib.NumberTheory.Padics.PadicNumbers.4003299952._hygCtx._hyg.5 : (Fact (Nat.Prime p))], (Eq (WithZero (Multiplicative Int)) (DFunLike.coe (Valuation Int (WithZero (Multiplicative Int)) (WithZero.instLinearOrderedCommMonoidWithZero (Multiplicative Int) (Multiplicative.commMonoid Int Int.instAddCommMonoid) (Multiplicative.linearOrder Int Int.instLinearOrder) (Multiplicative.isOrderedCancelMonoid Int Int.instAddCommMonoid (PartialOrder.toPreorder Int (SemilatticeInf.toPartialOrder Int (Lattice.toSemilatticeInf Int (DistribLattice.toLattice Int (instDistribLatticeOfLinearOrder Int Int.instLinearOrder))))) (IsStrictOrderedRing.toIsOrderedCancelAddMonoid Int Int.instSemiring (ConditionallyCompletePartialOrderSup.toPartialOrder Int (ConditionallyCompletePartialOrder.toConditionallyCompletePartialOrderSup Int (ConditionallyCompleteLattice.toConditionallyCompletePartialOrder Int (ConditionallyCompleteLinearOrder.toConditionallyCompleteLattice Int Int.instConditionallyCompleteLinearOrder)))) Int.instIsStrictOrderedRing))) Int.instRing) Int fun (x._@.Mathlib.Data.FunLike.Basic.2582841819._hygCtx._hyg.11 : Int), (WithZero (Multiplicative Int)) (Valuation.instFunLike Int (WithZero (Multiplicative Int)) Int.instRing (WithZero.instLinearOrderedCommMonoidWithZero (Multiplicative Int) (Multiplicative.commMonoid Int Int.instAddCommMonoid) (Multiplicative.linearOrder Int Int.instLinearOrder) (Multiplicative.isOrderedCancelMonoid Int Int.instAddCommMonoid (PartialOrder.toPreorder Int (SemilatticeInf.toPartialOrder Int (Lattice.toSemilatticeInf Int (DistribLattice.toLattice Int (instDistribLatticeOfLinearOrder Int Int.instLinearOrder))))) (IsStrictOrderedRing.toIsOrderedCancelAddMonoid Int Int.instSemiring (ConditionallyCompletePartialOrderSup.toPartialOrder Int (ConditionallyCompletePartialOrder.toConditionallyCompletePartialOrderSup Int (ConditionallyCompleteLattice.toConditionallyCompletePartialOrder Int (ConditionallyCompleteLinearOrder.toConditionallyCompleteLattice Int Int.instConditionallyCompleteLinearOrder)))) Int.instIsStrictOrderedRing)))) (Int.padicValuation p inst._@.Mathlib.NumberTheory.Padics.PadicNumbers.4003299952._hygCtx._hyg.5) (Nat.cast Int instNatCastInt p)) (WithZero.exp Int (Neg.neg Int Int.instNegInt (OfNat.ofNat Int 1 (instOfNat 1)))))
```

## lane[11] c=318928 `LinearMap.toSpanSingleton_apply_one` stmt L0 alpha (Mathlib.LinearAlgebra.Span.Basic)
scope lines above (last 25):
```
section AddCommGroup
variable [Semiring R] [Semiring R₂]
variable [AddCommGroup M] [Module R M] [AddCommGroup M₂] [Module R₂ M₂]
variable {τ₁₂ : R →+* R₂} [RingHomSurjective τ₁₂]
end AddCommGroup
section Ring
variable [Ring R] [Semiring R₂]
variable [AddCommGroup M] [Module R M] [AddCommGroup M₂] [Module R₂ M₂]
variable {τ₁₂ : R →+* R₂} [RingHomSurjective τ₁₂]
variable {p p' : Submodule R M}
end Ring
section DivisionRing
variable [DivisionRing K] [AddCommGroup V] [Module K V] {s : Submodule K V} {x : V}
end DivisionRing
end Submodule
namespace LinearMap
open Submodule Function
section AddCommGroup
variable [Semiring R] [Semiring R₂]
variable [AddCommGroup M] [AddCommGroup M₂]
variable [Module R M] [Module R₂ M₂]
variable {τ₁₂ : R →+* R₂} [RingHomSurjective τ₁₂]
end AddCommGroup
section
variable (R) (M) [Semiring R] [AddCommMonoid M] [Module R M]
```
source header:
```lean
theorem toSpanSingleton_apply_one (x : M) : toSpanSingleton R M x 1 = x
```
render:
```lean
(x₀ : Type u_1) (x₁ : Type u_4) [Semiring x₀]
  [AddCommMonoid x₁] [Module x₀ x₁] (x₂ : x₁) : (LinearMap.toSpanSingleton x₀ x₁ x₂) 1 = x₂
```
kernel type (DAG, explicit):
```
∀ (R : Sort), ∀ (M : Sort), ∀ [inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9 : (Semiring R)], ∀ [inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.12 : (AddCommMonoid M)], ∀ [inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.15 : (Module R M inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9 inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.12)], ∀ (x : M), (Eq M (DFunLike.coe (LinearMap R R inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9 inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9 (RingHom.id R (Semiring.toNonAssocSemiring R inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9)) R M (Semiring.toAddCommMonoid R inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9) inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.12 (Semiring.toModule R inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9) inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.15) R fun (x._@.Mathlib.Data.FunLike.Basic.2582841819._hygCtx._hyg.11 : R), M (LinearMap.instFunLike R R R M inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9 inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9 (Semiring.toAddCommMonoid R inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9) inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.12 (Semiring.toModule R inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9) inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.15 (RingHom.id R (Semiring.toNonAssocSemiring R inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9))) (LinearMap.toSpanSingleton R M inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9 inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.12 inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.15 x) (OfNat.ofNat R 1 (One.toOfNat1 R (AddMonoidWithOne.toOne R (AddCommMonoidWithOne.toAddMonoidWithOne R (NonAssocSemiring.toAddCommMonoidWithOne R (Semiring.toNonAssocSemiring R inst._@.Mathlib.LinearAlgebra.Span.Basic.843992929._hygCtx._hyg.9))))))) x)
```

## lane[25] c=631510 `WithLp.edist_proj_le_edist_aux` stmt L0 alpha (Mathlib.Analysis.Normed.Lp.ProdLp)
scope lines above (last 25):
```
section equiv
variable {p α β}
end equiv
section DistNorm
section EDist
variable [EDist α] [EDist β]
variable {p α β}
end EDist
section EDistProp
variable {α β}
variable [PseudoEMetricSpace α] [PseudoEMetricSpace β]
end EDistProp
section Dist
variable [Dist α] [Dist β]
variable {p α β}
end Dist
section Norm
variable [Norm α] [Norm β]
variable {p α β}
end Norm
end DistNorm
section Aux
variable [hp : Fact (1 ≤ p)]
variable {α β}
variable (α β)
```
source header:
```lean
private theorem edist_proj_le_edist_aux [PseudoEMetricSpace α] [PseudoEMetricSpace β]
    (x y : WithLp p (α × β)) :
    edist x.fst y.fst ≤ edist x y ∧ edist x.snd y.snd ≤ edist x y
```
render:
```lean
(x₀ : ℝ≥0∞) {x₁ : Type u_2} {x₂ : Type u_3}
  [h₀ : Fact (1 ≤ x₀)] [PseudoEMetricSpace x₁] [PseudoEMetricSpace x₂]
  (x₃ x₄ : WithLp x₀ (x₁ × x₂)) :
  EDist.edist (WithLp.fst x₃) (WithLp.fst x₄) ≤ EDist.edist x₃ x₄ ∧
    EDist.edist (WithLp.snd x₃) (WithLp.snd x₄) ≤ EDist.edist x₃ x₄
```
kernel type (DAG, explicit):
```
∀ (p : ENNReal), ∀ {α : Sort}, ∀ {β : Sort}, ∀ [hp : (Fact (LE.le ENNReal ENNReal.instLE (OfNat.ofNat ENNReal 1 (One.toOfNat1 ENNReal ENNReal.instOne)) p))], ∀ [inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.16 : (PseudoEMetricSpace α)], ∀ [inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.19 : (PseudoEMetricSpace β)], ∀ (x : (WithLp p (Prod α β))), ∀ (y : (WithLp p (Prod α β))), (And (LE.le ENNReal ENNReal.instLE (EDist.edist α (WeakPseudoEMetricSpace.toEDist α (UniformSpace.toTopologicalSpace α (PseudoEMetricSpace.toUniformSpace α inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.16)) (PseudoEMetricSpace.toWeakPseudoEMetricSpace α inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.16)) (WithLp.fst p α β x) (WithLp.fst p α β y)) (EDist.edist (WithLp p (Prod α β)) (WithLp.instProdEDist p α β (WeakPseudoEMetricSpace.toEDist α (UniformSpace.toTopologicalSpace α (PseudoEMetricSpace.toUniformSpace α inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.16)) (PseudoEMetricSpace.toWeakPseudoEMetricSpace α inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.16)) (WeakPseudoEMetricSpace.toEDist β (UniformSpace.toTopologicalSpace β (PseudoEMetricSpace.toUniformSpace β inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.19)) (PseudoEMetricSpace.toWeakPseudoEMetricSpace β inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.19))) x y)) (LE.le ENNReal ENNReal.instLE (EDist.edist β (WeakPseudoEMetricSpace.toEDist β (UniformSpace.toTopologicalSpace β (PseudoEMetricSpace.toUniformSpace β inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.19)) (PseudoEMetricSpace.toWeakPseudoEMetricSpace β inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.19)) (WithLp.snd p α β x) (WithLp.snd p α β y)) (EDist.edist (WithLp p (Prod α β)) (WithLp.instProdEDist p α β (WeakPseudoEMetricSpace.toEDist α (UniformSpace.toTopologicalSpace α (PseudoEMetricSpace.toUniformSpace α inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.16)) (PseudoEMetricSpace.toWeakPseudoEMetricSpace α inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.16)) (WeakPseudoEMetricSpace.toEDist β (UniformSpace.toTopologicalSpace β (PseudoEMetricSpace.toUniformSpace β inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.19)) (PseudoEMetricSpace.toWeakPseudoEMetricSpace β inst._@.Mathlib.Analysis.Normed.Lp.ProdLp.214400613._hygCtx._hyg.19))) x y)))
```

## lane[26] c=713132 `dualTensorHom_bijective_of_finite_left_projective_right` stmt L0 alpha (Mathlib.LinearAlgebra.Contraction)
scope lines above (last 25):
```
variable {ι : Type*} (R M N P Q : Type*)
section Contraction
open TensorProduct LinearMap Matrix Module
open TensorProduct
section CommSemiring
variable [CommSemiring R]
variable [AddCommMonoid M] [AddCommMonoid N] [AddCommMonoid P] [AddCommMonoid Q]
variable [Module R M] [Module R N] [Module R P] [Module R Q]
variable (b : Basis ι R M)
variable {R M N P Q}
section
variable (h : 1 ∈ (dualTensorHom R M M).range)
end
section Fintype
variable [DecidableEq ι] [Fintype ι]
end Fintype
```
source header:
```lean
theorem dualTensorHom_bijective_of_finite_left_projective_right [Module.Finite R M]
    [Projective R N] : Function.Bijective (dualTensorHom R M N)
```
render:
```lean
{x₀ : Type u_2}
  {x₁ : Type u_3} {x₂ : Type u_4} [CommSemiring x₀] [AddCommMonoid x₁] [AddCommMonoid x₂]
  [Module x₀ x₁] [Module x₀ x₂] [Module.Finite x₀ x₁] [Module.Projective x₀ x₂] :
  Function.Bijective ⇑(dualTensorHom x₀ x₁ x₂)
```
kernel type (DAG, explicit):
```
∀ {R : Sort}, ∀ {M : Sort}, ∀ {N : Sort}, ∀ [inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8 : (CommSemiring R)], ∀ [inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.11 : (AddCommMonoid M)], ∀ [inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.14 : (AddCommMonoid N)], ∀ [inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.23 : (Module R M (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8) inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.11)], ∀ [inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.27 : (Module R N (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8) inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.14)], ∀ [inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.43 : (Module.Finite R M (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8) inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.11 inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.23)], ∀ [inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.47 : (Module.Projective R (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8) N inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.14 inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.27)], (Function.Bijective (TensorProduct R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8 (Module.Dual R M (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8) inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.11 inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.23) N (LinearMap.addCommMonoid R R M R (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8) (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8) inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.11 (Semiring.toAddCommMonoid R (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8)) inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.23 (Semiring.toModule R (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8)) (RingHom.id R (Semiring.toNonAssocSemiring R (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8)))) inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.14 (LinearMap.module R R R M R (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8) (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8) inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.11 (Semiring.toAddCommMonoid R (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8)) inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.23 (Semiring.toModule R (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8)) (RingHom.id R (Semiring.toNonAssocSemiring R (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hygCtx._hyg.8))) (CommSemiring.toSemiring R inst._@.Mathlib.LinearAlgebra.Contraction.3041684101._hyg
```

## lane[28] c=70634 `CategoryTheory.Equivalence.precoherent_isSheaf_iff` stmt L1 alpha (Mathlib.CategoryTheory.Sites.Coherent.Equivalence)
scope lines above (last 25):
```
namespace CategoryTheory
variable {C : Type*} [Category* C]
open GrothendieckTopology
namespace Equivalence
variable {D : Type*} [Category* D]
section Coherent
variable [Precoherent C]
variable (A : Type*) [Category* A]
open Presheaf
```
source header:
```lean
theorem precoherent_isSheaf_iff (e : C ≌ D) (F : Cᵒᵖ ⥤ A) : haveI := e.precoherent
    IsSheaf (coherentTopology C) F ↔ IsSheaf (coherentTopology D) (e.inverse.op ⋙ F)
```
render:
```lean
{x₀ : Type u_1}
  [CategoryTheory.Category.{v_1, u_1} x₀] {x₁ : Type u_2} [CategoryTheory.Category.{v_2, u_2} x₁]
  [CategoryTheory.Precoherent.{v_1, u_1} x₀] (x₂ : Type u_3) [CategoryTheory.Category.{v_3, u_3} x₂]
  (x₃ : CategoryTheory.Equivalence.{v_1, v_2, u_1, u_2} x₀ x₁)
  (x₄ : CategoryTheory.Functor.{v_1, v_3, u_1, u_3} x₀ᵒᵖ x₂) :
  CategoryTheory.Presheaf.IsSheaf (CategoryTheory.coherentTopology x₀) x₄ ↔
    CategoryTheory.Presheaf.IsSheaf
      (@CategoryTheory.coherentTopology x₁ _ (CategoryTheory.Equivalence.precoherent x₃))
      (CategoryTheory.Functor.comp
        (CategoryTheory.Functor.op (CategoryTheory.Equivalence.inverse x₃)) x₄)
```
kernel type (DAG, explicit):
```
∀ {C : Sort}, ∀ [inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.3 : (CategoryTheory.Category C)], ∀ {D : Sort}, ∀ [inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.7 : (CategoryTheory.Category D)], ∀ [inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.10 : (CategoryTheory.Precoherent C inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.3)], ∀ (A : Sort), ∀ [inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.14 : (CategoryTheory.Category A)], ∀ (e : (CategoryTheory.Equivalence C D inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.3 inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.7)), ∀ (F : (CategoryTheory.Functor (Opposite C) (CategoryTheory.Category.opposite C inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.3) A inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.14)), (Iff (CategoryTheory.Presheaf.IsSheaf C inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.3 A inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.14 (CategoryTheory.coherentTopology C inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.3 inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.10) F) (CategoryTheory.Presheaf.IsSheaf D inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.7 A inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.14 (CategoryTheory.coherentTopology D inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.7 (CategoryTheory.Equivalence.precoherent C inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.3 D inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.7 inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.10 e)) (CategoryTheory.Functor.comp (Opposite D) (CategoryTheory.Category.opposite D inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.7) (Opposite C) (CategoryTheory.Category.opposite C inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.3) A inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.14 (CategoryTheory.Functor.op D inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.7 C inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.3 (CategoryTheory.Equivalence.inverse C D inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.3 inst._@.Mathlib.CategoryTheory.Sites.Coherent.Equivalence.2492359486._hygCtx._hyg.7 e)) F)))
```

## lane[29] c=151551 `ContDiffMapSupportedIn.toBoundedContinuousFunctionCLM_eq_of_scalars` stmt L1 alpha (Mathlib.Analysis.Distribution.ContDiffMapSupportedIn)
scope lines above (last 25):
```
scoped[Distributions] notation "𝓓_{" K "}(" E ", " F ")" =>
open Distributions
open ContDiffMapSupportedInClass
namespace ContDiffMapSupportedInClass
end ContDiffMapSupportedInClass
namespace ContDiffMapSupportedIn
variable {E F F'}
section AddCommGroup
end AddCommGroup
section Module
end Module
variable {𝕜} in
open scoped Classical in
open scoped Classical in
variable (n k) in
variable (n k) in
variable (n) in
section Topology
variable (n) in
variable (E F n K)
scoped[Distributions] notation "N[" 𝕜 "]_{" K ", " n ", " i "}" =>
scoped[Distributions] notation "N[" 𝕜 "]_{" K ", " i "}" =>
scoped[Distributions] notation "N[" 𝕜 "; " F "]_{" K ", " n ", " i "}" =>
scoped[Distributions] notation "N[" 𝕜 "; " F "]_{" K ", " i "}" =>
variable {E F n K}
```
source header:
```lean
lemma toBoundedContinuousFunctionCLM_eq_of_scalars (𝕜' : Type*) [NontriviallyNormedField 𝕜']
    [NormedSpace 𝕜' F] [SMulCommClass ℝ 𝕜' F] :
    (toBoundedContinuousFunctionCLM 𝕜 : 𝓓^{n}_{K}(E, F) → _) = toBoundedContinuousFunctionCLM 𝕜'
```
render:
```lean
(x₀ : Type u_1) {x₁ : Type u_2} {x₂ : Type u_3} [NontriviallyNormedField x₀]
  [NormedAddCommGroup x₁] [NormedSpace ℝ x₁] [NormedAddCommGroup x₂] [NormedSpace ℝ x₂]
  [NormedSpace x₀ x₂] [SMulCommClass ℝ x₀ x₂] {x₃ : ℕ∞} {x₄ : TopologicalSpace.Compacts x₁}
  (x₅ : Type u_5) [NontriviallyNormedField x₅] [NormedSpace x₅ x₂] [SMulCommClass ℝ x₅ x₂] :
  Eq (α := 𝓓^{x₃}_{x₄}(x₁, x₂) → x₁ →ᵇ x₂)
    ⇑(ContDiffMapSupportedIn.toBoundedContinuousFunctionCLM x₀)
    ⇑(ContDiffMapSupportedIn.toBoundedContinuousFunctionCLM x₅)
```
kernel type (DAG, explicit):
```
∀ (𝕜 : Sort), ∀ {E : Sort}, ∀ {F : Sort}, ∀ [inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.6 : (NontriviallyNormedField 𝕜)], ∀ [inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.9 : (NormedAddCommGroup E)], ∀ [inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.12 : (NormedSpace Real E Real.normedField (NormedAddCommGroup.toSeminormedAddCommGroup E inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.9))], ∀ [inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.18 : (NormedAddCommGroup F)], ∀ [inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.21 : (NormedSpace Real F Real.normedField (NormedAddCommGroup.toSeminormedAddCommGroup F inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.18))], ∀ [inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.27 : (NormedSpace 𝕜 F (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.6) (NormedAddCommGroup.toSeminormedAddCommGroup F inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.18))], ∀ [inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.31 : (SMulCommClass Real 𝕜 F (SMulZeroClass.toSMul Real F (AddZero.toZero F (AddZeroClass.toAddZero F (AddMonoid.toAddZeroClass F (SubNegMonoid.toAddMonoid F (AddGroup.toSubNegMonoid F (AddCommGroup.toAddGroup F (NormedAddCommGroup.toAddCommGroup F inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.18))))))) (DistribSMul.toSMulZeroClass Real F (AddMonoid.toAddZeroClass F (SubNegMonoid.toAddMonoid F (AddGroup.toSubNegMonoid F (AddCommGroup.toAddGroup F (NormedAddCommGroup.toAddCommGroup F inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.18))))) (DistribMulAction.toDistribSMul Real F Real.instMonoid (SubNegMonoid.toAddMonoid F (AddGroup.toSubNegMonoid F (AddCommGroup.toAddGroup F (NormedAddCommGroup.toAddCommGroup F inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.18)))) (Module.toDistribMulAction Real F Real.semiring (AddCommGroup.toAddCommMonoid F (NormedAddCommGroup.toAddCommGroup F inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.18)) (NormedSpace.toModule Real F Real.normedField (NormedAddCommGroup.toSeminormedAddCommGroup F inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.18) inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.21))))) (SMulZeroClass.toSMul 𝕜 F (AddZero.toZero F (AddZeroClass.toAddZero F (AddMonoid.toAddZeroClass F (SubNegMonoid.toAddMonoid F (AddGroup.toSubNegMonoid F (AddCommGroup.toAddGroup F (NormedAddCommGroup.toAddCommGroup F inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.18))))))) (DistribSMul.toSMulZeroClass 𝕜 F (AddMonoid.toAddZeroClass F (SubNegMonoid.toAddMonoid F (AddGroup.toSubNegMonoid F (AddCommGroup.toAddGroup F (NormedAddCommGroup.toAddCommGroup F inst._@.Mathlib.Analysis.Distribution.ContDiffMapSupportedIn.3376840733._hygCtx._hyg.18))))) (DistribMulAction.toDistribSMul 𝕜 F (Semiring.toMonoid 𝕜 (DivisionSemiring.toSemiring 𝕜 (Semifield.toDivisionSemiring 𝕜 (Field.toSemifield 𝕜 (Nor
```

## lane[32] c=708850 `comap_coe_Ioo_nhdsLT` stmt L1 defeq_inst (Mathlib.Topology.Order.AtTopBotIxx)
scope lines above (last 25):
```
open Set Filter Order OrderDual
open scoped Topology
variable {X : Type*} [LinearOrder X] [TopologicalSpace X] [OrderTopology X]
```
source header:
```lean
theorem comap_coe_Ioo_nhdsLT (a b : X) (hb : IsSuccPrelimit b := by exact .of_dense _) :
    comap ((↑) : Ioo a b → X) (𝓝[<] b) = atTop
```
render:
```lean
{x₀ : Type u_1} [LinearOrder x₀] [TopologicalSpace x₀] [OrderTopology x₀]
  (x₁ x₂ : x₀) (h₀ : Order.IsSuccPrelimit x₂ := by exact .of_dense _) :
  Eq (α := Filter { x_scmdb0 : x₀ // x_scmdb0 ∈ Set.Ioo x₁ x₂ })
    (Filter.comap (Subtype.val (p := fun (x_scmdb0 : x₀) ↦ x_scmdb0 ∈ Set.Ioo x₁ x₂)) (𝓝[<] x₂))
    Filter.atTop
```
kernel type (DAG, explicit):
```
∀ {X : Sort}, ∀ [inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.3 : (LinearOrder X)], ∀ [inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.6 : (TopologicalSpace X)], ∀ [inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.9 : (OrderTopology X inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.6 (PartialOrder.toPreorder X (SemilatticeInf.toPartialOrder X (Lattice.toSemilatticeInf X (DistribLattice.toLattice X (instDistribLatticeOfLinearOrder X inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.3))))))], ∀ (a : X), ∀ (b : X), ∀ (hb : (autoParam (Order.IsSuccPrelimit X (Preorder.toLT X (PartialOrder.toPreorder X (SemilatticeInf.toPartialOrder X (Lattice.toSemilatticeInf X (DistribLattice.toLattice X (instDistribLatticeOfLinearOrder X inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.3)))))) b) comap_coe_Ioo_nhdsLT._auto_1)), (Eq (Filter (Subtype X fun (x : X), (Membership.mem X (Set X) (Set.instMembership X) (Set.Ioo X (PartialOrder.toPreorder X (SemilatticeInf.toPartialOrder X (Lattice.toSemilatticeInf X (DistribLattice.toLattice X (instDistribLatticeOfLinearOrder X inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.3))))) a b) x))) (Filter.comap (Subtype X fun (x : X), (Membership.mem X (Set X) (Set.instMembership X) (Set.Ioo X (PartialOrder.toPreorder X (SemilatticeInf.toPartialOrder X (Lattice.toSemilatticeInf X (DistribLattice.toLattice X (instDistribLatticeOfLinearOrder X inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.3))))) a b) x)) X (Subtype.val X fun (x : X), (Membership.mem X (Set X) (Set.instMembership X) (Set.Ioo X (PartialOrder.toPreorder X (SemilatticeInf.toPartialOrder X (Lattice.toSemilatticeInf X (DistribLattice.toLattice X (instDistribLatticeOfLinearOrder X inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.3))))) a b) x)) (nhdsWithin X inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.6 b (Set.Iio X (PartialOrder.toPreorder X (SemilatticeInf.toPartialOrder X (Lattice.toSemilatticeInf X (DistribLattice.toLattice X (instDistribLatticeOfLinearOrder X inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.3))))) b))) (Filter.atTop (Subtype X fun (x : X), (Membership.mem X (Set X) (Set.instMembership X) (Set.Ioo X (PartialOrder.toPreorder X (SemilatticeInf.toPartialOrder X (Lattice.toSemilatticeInf X (DistribLattice.toLattice X (instDistribLatticeOfLinearOrder X inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.3))))) a b) x)) (Subtype.preorder X (PartialOrder.toPreorder X (SemilatticeInf.toPartialOrder X (Lattice.toSemilatticeInf X (DistribLattice.toLattice X (instDistribLatticeOfLinearOrder X inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.3))))) fun (x : X), (Membership.mem X (Set X) (Set.instMembership X) (Set.Ioo X (PartialOrder.toPreorder X (SemilatticeInf.toPartialOrder X (Lattice.toSemilatticeInf X (DistribLattice.toLattice X (instDistribLatticeOfLinearOrder X inst._@.Mathlib.Topology.Order.AtTopBotIxx.513214854._hygCtx._hyg.3))))) a b) x))))
```

## lane[34] c=636291 `CategoryTheory.Grothendieck.final_map_small` stmt L2 alpha (Mathlib.CategoryTheory.Limits.Final)
scope lines above (last 25):
```
end
section
variable {C : Type u₁} [Category.{v₁} C] {c : C}
end
section
variable {C D : Type*} [Category* C] [Category* D]
end
end Functor
section Filtered
open CategoryTheory.Functor
variable {C : Type u₁} [Category.{v₁} C]
variable {D : Type u₂} [Category.{v₂} D]
end Filtered
section
variable {C : Type u₁} [Category.{v₁} C]
variable {D : Type u₂} [Category.{v₂} D]
variable {E : Type u₃} [Category.{v₃} E]
open CategoryTheory.Functor
end
section Grothendieck
variable {C : Type u₁} [Category.{v₁} C]
variable {D : Type u₂} [Category.{v₂} D]
variable (F : D ⥤ Cat) (G : C ⥤ D)
open CategoryTheory.Functor
open Limits
```
source header:
```lean
private lemma Grothendieck.final_map_small {C : Type u₁} [SmallCategory C] {F G : C ⥤ Cat.{u₁, u₁}}
    (α : F ⟶ G) [hα : ∀ X, Final (α.app X).toFunctor] : Final (map α)
```
render:
```lean
{x₀ : Type u₁}
  [CategoryTheory.SmallCategory.{u₁} x₀]
  {x₁ x₂ : CategoryTheory.Functor.{u₁, u₁, u₁, u₁ + 1} x₀ CategoryTheory.Cat.{u₁, u₁}}
  (x₃ : Quiver.Hom.{u₁, u₁ + 1} x₁ x₂)
  [h₀ :
    ∀ (x₄ : x₀),
      CategoryTheory.Functor.Final.{u₁, u₁, u₁, u₁}
        (CategoryTheory.Cat.Hom.toFunctor.{u₁, u₁}
          (CategoryTheory.NatTrans.app.{u₁, u₁, u₁, u₁ + 1} x₃ x₄))] :
  CategoryTheory.Functor.Final.{u₁, u₁, u₁, u₁}
    (CategoryTheory.Grothendieck.map.{u₁, u₁, u₁, u₁} x₃)
```
kernel type (DAG, explicit):
```
∀ {C : Sort}, ∀ [inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 : (CategoryTheory.SmallCategory C)], ∀ {F : (CategoryTheory.Functor C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category)}, ∀ {G : (CategoryTheory.Functor C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category)}, ∀ (α : (Quiver.Hom (CategoryTheory.Functor C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category) (CategoryTheory.CategoryStruct.toQuiver (CategoryTheory.Functor C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category) (CategoryTheory.Category.toCategoryStruct (CategoryTheory.Functor C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category) (CategoryTheory.Functor.category C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category))) F G)), ∀ [hα : ∀ (X : C), (CategoryTheory.Functor.Final (CategoryTheory.Bundled.α CategoryTheory.Category (CategoryTheory.Functor.obj C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category F X)) (CategoryTheory.Cat.str (CategoryTheory.Functor.obj C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category F X)) (CategoryTheory.Bundled.α CategoryTheory.Category (CategoryTheory.Functor.obj C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category G X)) (CategoryTheory.Cat.str (CategoryTheory.Functor.obj C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category G X)) (CategoryTheory.Cat.Hom.toFunctor (CategoryTheory.Functor.obj C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category F X) (CategoryTheory.Functor.obj C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category G X) (CategoryTheory.NatTrans.app C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 CategoryTheory.Cat CategoryTheory.Cat.category F G α X)))], (CategoryTheory.Functor.Final (CategoryTheory.Grothendieck C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 F) (CategoryTheory.Grothendieck.instCategory C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 F) (CategoryTheory.Grothendieck C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 G) (CategoryTheory.Grothendieck.instCategory C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 G) (CategoryTheory.Grothendieck.map C inst._@.Mathlib.CategoryTheory.Limits.Final.1755673360._hygCtx._hyg.21 F G α))
```

## lane[37] c=49663 `BooleanSubalgebra.coe_top` stmt L3 defeq_inst (Mathlib.Order.BooleanSubalgebra)
scope lines above (last 25):
```
open Function Set
variable {ι : Sort*} {α β γ : Type*}
variable (α) in
namespace BooleanSubalgebra
section BooleanAlgebra
variable [BooleanAlgebra α] [BooleanAlgebra β] [BooleanAlgebra γ] {L M : BooleanSubalgebra α}
```
source header:
```lean
@[simp, norm_cast] lemma coe_top : (⊤ : BooleanSubalgebra α) = (univ : Set α)
```
render:
```lean
{x₀ : Type u_2} [BooleanAlgebra.{u_2} x₀] :
  Eq.{u_2 + 1} (↑Top.top.{u_2} : Set.{u_2} x₀) Set.univ.{u_2}
```
kernel type (DAG, explicit):
```
∀ {α : Sort}, ∀ [inst._@.Mathlib.Order.BooleanSubalgebra.2113776470._hygCtx._hyg.6 : (BooleanAlgebra α)], (Eq (Set α) (SetLike.coe (BooleanSubalgebra α inst._@.Mathlib.Order.BooleanSubalgebra.2113776470._hygCtx._hyg.6) α (BooleanSubalgebra.instSetLike α inst._@.Mathlib.Order.BooleanSubalgebra.2113776470._hygCtx._hyg.6) (Top.top (BooleanSubalgebra α inst._@.Mathlib.Order.BooleanSubalgebra.2113776470._hygCtx._hyg.6) (BooleanSubalgebra.instTop α inst._@.Mathlib.Order.BooleanSubalgebra.2113776470._hygCtx._hyg.6))) (Set.univ α))
```

## sl4 c=13799 `AddSubsemigroup.coe_bot` sig L3 defeq_inst (Mathlib.Algebra.Group.Subsemigroup.Defs)
scope lines above (last 25):
```
variable {M : Type*} {N : Type*}
section NonAssoc
variable [Mul M] {s : Set M}
namespace Subsemigroup
variable {S : Subsemigroup M}
variable (S)
```
source header:
```lean
theorem coe_bot : ((⊥ : Subsemigroup M) : Set M) = ∅
```
render:
```lean
{x₀ : Type u_1} [Add.{u_1} x₀] :
  Eq.{u_1 + 1} (↑Bot.bot.{u_1} : Set.{u_1} x₀) EmptyCollection.emptyCollection.{u_1}
```
kernel type (DAG, explicit):
```
∀ {M : Sort}, ∀ [inst._@.Mathlib.Algebra.Group.Subsemigroup.Defs.4138616263._hygCtx._hyg.4 : (Add M)], (Eq (Set M) (SetLike.coe (AddSubsemigroup M inst._@.Mathlib.Algebra.Group.Subsemigroup.Defs.4138616263._hygCtx._hyg.4) M (AddSubsemigroup.instSetLike M inst._@.Mathlib.Algebra.Group.Subsemigroup.Defs.4138616263._hygCtx._hyg.4) (Bot.bot (AddSubsemigroup M inst._@.Mathlib.Algebra.Group.Subsemigroup.Defs.4138616263._hygCtx._hyg.4) (AddSubsemigroup.instBot M inst._@.Mathlib.Algebra.Group.Subsemigroup.Defs.4138616263._hygCtx._hyg.4))) (EmptyCollection.emptyCollection (Set M) (Set.instEmptyCollection M)))
```

## sl6 c=22712 `AffineSubspace.bot_coe` stmt L3 defeq_inst (Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs)
scope lines above (last 25):
```
end
namespace AffineSubspace
variable {k V P : Type*} [Ring k] [AddCommGroup V] [Module k V] [AffineSpace V P]
end AffineSubspace
namespace Submodule
variable {k V : Type*} [Ring k] [AddCommGroup V] [Module k V]
end Submodule
namespace AffineSubspace
variable {k : Type*} {V : Type*} {P : Type*} [Ring k] [AddCommGroup V] [Module k V]
end AffineSubspace
namespace Submodule
variable {k V : Type*} [Ring k] [AddCommGroup V] [Module k V]
end Submodule
section affineSpan
variable (k : Type*) {V : Type*} {P : Type*} [Ring k] [AddCommGroup V] [Module k V]
variable {k}
end affineSpan
namespace AffineSubspace
variable {k : Type*} {V : Type*} {P : Type*} [Ring k] [AddCommGroup V] [Module k V]
variable (k V)
variable (P)
variable {k V P}
variable (k V) {p₁ p₂ : P}
variable (P) in
variable (P)
```
source header:
```lean
theorem bot_coe : ((⊥ : AffineSubspace k P) : Set P) = ∅
```
render:
```lean
(x₀ : Type u_1) (x₁ : Type u_2) (x₂ : Type u_3)
  [Ring.{u_1} x₀] [AddCommGroup.{u_2} x₁] [Module.{u_1, u_2} x₀ x₁]
  [x₃ : AddTorsor.{u_2, u_3} x₁ x₂] :
  Eq.{u_3 + 1} (↑Bot.bot.{u_3} : Set.{u_3} x₂) EmptyCollection.emptyCollection.{u_3}
```
kernel type (DAG, explicit):
```
∀ (k : Sort), ∀ (V : Sort), ∀ (P : Sort), ∀ [inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.5 : (Ring k)], ∀ [inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.8 : (AddCommGroup V)], ∀ [inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.11 : (Module k V (Ring.toSemiring k inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.5) (AddCommGroup.toAddCommMonoid V inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.8))], ∀ [S : (AddTorsor V P (AddCommGroup.toAddGroup V inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.8))], (Eq (Set P) (SetLike.coe (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.11 S) P (AffineSubspace.instSetLike k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.11 S) (Bot.bot (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.11 S) (OrderBot.toBot (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.11 S) (Preorder.toLE (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.11 S) (PartialOrder.toPreorder (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.11 S) (SemilatticeSup.toPartialOrder (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.11 S) (Lattice.toSemilatticeSup (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.11 S) (CompleteLattice.toLattice (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.373821470._hygCtx._hyg.11 S
```

## sl7 c=23115 `AffineSubspace.top_coe` stmt L3 defeq_inst (Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs)
scope lines above (last 25):
```
variable [AffineSpace V P]
variable (P) in
end
namespace AffineSubspace
variable {k V P : Type*} [Ring k] [AddCommGroup V] [Module k V] [AffineSpace V P]
end AffineSubspace
namespace Submodule
variable {k V : Type*} [Ring k] [AddCommGroup V] [Module k V]
end Submodule
namespace AffineSubspace
variable {k : Type*} {V : Type*} {P : Type*} [Ring k] [AddCommGroup V] [Module k V]
end AffineSubspace
namespace Submodule
variable {k V : Type*} [Ring k] [AddCommGroup V] [Module k V]
end Submodule
section affineSpan
variable (k : Type*) {V : Type*} {P : Type*} [Ring k] [AddCommGroup V] [Module k V]
variable {k}
end affineSpan
namespace AffineSubspace
variable {k : Type*} {V : Type*} {P : Type*} [Ring k] [AddCommGroup V] [Module k V]
variable (k V)
variable (P)
variable {k V P}
variable (k V) {p₁ p₂ : P}
```
source header:
```lean
theorem top_coe : ((⊤ : AffineSubspace k P) : Set P) = Set.univ
```
render:
```lean
(x₀ : Type u_1) (x₁ : Type u_2) (x₂ : Type u_3)
  [Ring.{u_1} x₀] [AddCommGroup.{u_2} x₁] [Module.{u_1, u_2} x₀ x₁]
  [x₃ : AddTorsor.{u_2, u_3} x₁ x₂] : Eq.{u_3 + 1} (↑Top.top.{u_3} : Set.{u_3} x₂) Set.univ.{u_3}
```
kernel type (DAG, explicit):
```
∀ (k : Sort), ∀ (V : Sort), ∀ (P : Sort), ∀ [inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.5 : (Ring k)], ∀ [inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.8 : (AddCommGroup V)], ∀ [inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.11 : (Module k V (Ring.toSemiring k inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.5) (AddCommGroup.toAddCommMonoid V inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.8))], ∀ [S : (AddTorsor V P (AddCommGroup.toAddGroup V inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.8))], (Eq (Set P) (SetLike.coe (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.11 S) P (AffineSubspace.instSetLike k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.11 S) (Top.top (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.11 S) (OrderTop.toTop (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.11 S) (Preorder.toLE (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.11 S) (PartialOrder.toPreorder (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.11 S) (SemilatticeSup.toPartialOrder (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.11 S) (Lattice.toSemilatticeSup (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.11 S) (CompleteLattice.toLattice (AffineSubspace k V P inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.5 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.8 inst._@.Mathlib.LinearAlgebra.AffineSpace.AffineSubspace.Defs.254224571._hygCtx._hyg.11 S
```

## sl8 c=49663 `BooleanSubalgebra.coe_top` stmt L3 defeq_inst (Mathlib.Order.BooleanSubalgebra)
scope lines above (last 25):
```
open Function Set
variable {ι : Sort*} {α β γ : Type*}
variable (α) in
namespace BooleanSubalgebra
section BooleanAlgebra
variable [BooleanAlgebra α] [BooleanAlgebra β] [BooleanAlgebra γ] {L M : BooleanSubalgebra α}
```
source header:
```lean
@[simp, norm_cast] lemma coe_top : (⊤ : BooleanSubalgebra α) = (univ : Set α)
```
render:
```lean
{x₀ : Type u_2} [BooleanAlgebra.{u_2} x₀] :
  Eq.{u_2 + 1} (↑Top.top.{u_2} : Set.{u_2} x₀) Set.univ.{u_2}
```
kernel type (DAG, explicit):
```
∀ {α : Sort}, ∀ [inst._@.Mathlib.Order.BooleanSubalgebra.2113776470._hygCtx._hyg.6 : (BooleanAlgebra α)], (Eq (Set α) (SetLike.coe (BooleanSubalgebra α inst._@.Mathlib.Order.BooleanSubalgebra.2113776470._hygCtx._hyg.6) α (BooleanSubalgebra.instSetLike α inst._@.Mathlib.Order.BooleanSubalgebra.2113776470._hygCtx._hyg.6) (Top.top (BooleanSubalgebra α inst._@.Mathlib.Order.BooleanSubalgebra.2113776470._hygCtx._hyg.6) (BooleanSubalgebra.instTop α inst._@.Mathlib.Order.BooleanSubalgebra.2113776470._hygCtx._hyg.6))) (Set.univ α))
```

## sl9 c=49836 `BooleanSubalgebra.val_bot` stmt L1 defeq_inst (Mathlib.Order.BooleanSubalgebra)
scope lines above (last 25):
```
open Function Set
variable {ι : Sort*} {α β γ : Type*}
variable (α) in
namespace BooleanSubalgebra
section BooleanAlgebra
variable [BooleanAlgebra α] [BooleanAlgebra β] [BooleanAlgebra γ] {L M : BooleanSubalgebra α}
```
source header:
```lean
@[simp, norm_cast] lemma val_bot : (⊥ : L) = (⊥ : α)
```
render:
```lean
{x₀ : Type u_2} [BooleanAlgebra x₀] {x₁ : BooleanSubalgebra x₀} :
  Eq.{u_2 + 1} (α := x₀) ↑⊥ ⊥
```
kernel type (DAG, explicit):
```
∀ {α : Sort}, ∀ [inst._@.Mathlib.Order.BooleanSubalgebra.1181294241._hygCtx._hyg.6 : (BooleanAlgebra α)], ∀ {L : (BooleanSubalgebra α inst._@.Mathlib.Order.BooleanSubalgebra.1181294241._hygCtx._hyg.6)}, (Eq α (Subtype.val α fun (x : α), (Membership.mem α (BooleanSubalgebra α inst._@.Mathlib.Order.BooleanSubalgebra.1181294241._hygCtx._hyg.6) (SetLike.instMembership (BooleanSubalgebra α inst._@.Mathlib.Order.BooleanSubalgebra.1181294241._hygCtx._hyg.6) α (BooleanSubalgebra.instSetLike α inst._@.Mathlib.Order.BooleanSubalgebra.1181294241._hygCtx._hyg.6)) L x) (Bot.bot (Subtype α fun (x : α), (Membership.mem α (BooleanSubalgebra α inst._@.Mathlib.Order.BooleanSubalgebra.1181294241._hygCtx._hyg.6) (SetLike.instMembership (BooleanSubalgebra α inst._@.Mathlib.Order.BooleanSubalgebra.1181294241._hygCtx._hyg.6) α (BooleanSubalgebra.instSetLike α inst._@.Mathlib.Order.BooleanSubalgebra.1181294241._hygCtx._hyg.6)) L x)) (BooleanSubalgebra.instBotCoe α inst._@.Mathlib.Order.BooleanSubalgebra.1181294241._hygCtx._hyg.6 L))) (Bot.bot α (BooleanAlgebra.toBot α inst._@.Mathlib.Order.BooleanSubalgebra.1181294241._hygCtx._hyg.6)))
```

## sl11 c=56915 `CategoryTheory.Abelian.Ext.mk₀_hom` stmt L1 defeq_inst (Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic)
scope lines above (last 25):
```
universe w'' w' w v u
namespace CategoryTheory
variable (C : Type u) [Category.{v} C] [Abelian C]
open Localization Limits ZeroObject DerivedCategory Pretriangulated
variable {C}
variable [HasExt.{w} C]
namespace Abelian
namespace Ext
variable {X Y Z T : C}
section
variable [HasDerivedCategory.{w'} C]
end
```
source header:
```lean
lemma mk₀_hom [HasDerivedCategory.{w'} C] (f : X ⟶ Y) :
    (mk₀ f).hom = ShiftedHom.mk₀ _ (by simp) ((singleFunctor C 0).map f)
```
render:
```lean
{x₀ : Type u} [CategoryTheory.Category.{v, u} x₀]
  [CategoryTheory.Abelian.{v, u} x₀] [CategoryTheory.HasExt.{w, v, u} x₀] {x₁ x₂ : x₀}
  [HasDerivedCategory.{w', v, u} x₀] (x₃ : x₁ ⟶ x₂) :
  CategoryTheory.Abelian.Ext.hom.{w', w, v, u} (CategoryTheory.Abelian.Ext.mk₀ x₃) =
    CategoryTheory.ShiftedHom.mk₀ (↑0) CategoryTheory.Abelian.Ext.mk₀._proof_1
      (CategoryTheory.Functor.map (DerivedCategory.singleFunctor x₀ 0) x₃)
```
kernel type (DAG, explicit):
```
∀ {C : Sort}, ∀ [inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3 : (CategoryTheory.Category C)], ∀ [inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.6 : (CategoryTheory.Abelian C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3)], ∀ [inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.9 : (CategoryTheory.HasExt C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.6)], ∀ {X : C}, ∀ {Y : C}, ∀ [inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.16 : (HasDerivedCategory C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.6)], ∀ (f : (Quiver.Hom C (CategoryTheory.CategoryStruct.toQuiver C (CategoryTheory.Category.toCategoryStruct C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3)) X Y)), (Eq (CategoryTheory.ShiftedHom (DerivedCategory C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.16) (instCategoryDerivedCategory C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.16) Int Int.instAddMonoid (DerivedCategory.instHasShiftInt C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.16) (CategoryTheory.Functor.obj C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3 (DerivedCategory C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.16) (instCategoryDerivedCategory C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.16) (DerivedCategory.singleFunctor C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.16 (OfNat.ofNat Int 0 (instOfNat 0))) X) (CategoryTheory.Functor.obj C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3 (DerivedCategory C inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Homology.DerivedCategory.Ext.Basic.2993295542._hygCtx._hyg.16) (instCategoryDerivedCategory C inst._@.Mathlib.Algebra.Homo
```

## sl12 c=137545 `ClopenUpperSet.coe_bot` stmt L3 defeq_inst (Mathlib.Topology.Sets.Order)
scope lines above (last 25):
```
open Set TopologicalSpace
variable {α : Type*} [TopologicalSpace α] [LE α]
namespace ClopenUpperSet
```
source header:
```lean
theorem coe_bot : (↑(⊥ : ClopenUpperSet α) : Set α) = ∅
```
render:
```lean
{x₀ : Type u_1} [TopologicalSpace.{u_1} x₀] [LE.{u_1} x₀] :
  Eq.{u_1 + 1} (↑Bot.bot.{u_1} : Set.{u_1} x₀) EmptyCollection.emptyCollection.{u_1}
```
kernel type (DAG, explicit):
```
∀ {α : Sort}, ∀ [inst._@.Mathlib.Topology.Sets.Order.4138616263._hygCtx._hyg.3 : (TopologicalSpace α)], ∀ [inst._@.Mathlib.Topology.Sets.Order.4138616263._hygCtx._hyg.6 : (LE α)], (Eq (Set α) (SetLike.coe (ClopenUpperSet α inst._@.Mathlib.Topology.Sets.Order.4138616263._hygCtx._hyg.3 inst._@.Mathlib.Topology.Sets.Order.4138616263._hygCtx._hyg.6) α (ClopenUpperSet.instSetLike α inst._@.Mathlib.Topology.Sets.Order.4138616263._hygCtx._hyg.3 inst._@.Mathlib.Topology.Sets.Order.4138616263._hygCtx._hyg.6) (Bot.bot (ClopenUpperSet α inst._@.Mathlib.Topology.Sets.Order.4138616263._hygCtx._hyg.3 inst._@.Mathlib.Topology.Sets.Order.4138616263._hygCtx._hyg.6) (ClopenUpperSet.instBot α inst._@.Mathlib.Topology.Sets.Order.4138616263._hygCtx._hyg.3 inst._@.Mathlib.Topology.Sets.Order.4138616263._hygCtx._hyg.6))) (EmptyCollection.emptyCollection (Set α) (Set.instEmptyCollection α)))
```

## sl19 c=145269 `CompleteSublattice.coe_bot` stmt L1 defeq_inst (Mathlib.Order.CompleteSublattice)
scope lines above (last 25):
```
open Function Set
variable (α β : Type*) [CompleteLattice α] [CompleteLattice β] (f : CompleteLatticeHom α β)
variable {α β}
namespace CompleteSublattice
variable {L : CompleteSublattice α}
```
source header:
```lean
@[simp] theorem coe_bot : (↑(⊥ : L) : α) = ⊥
```
render:
```lean
{x₀ : Type u_1} [CompleteLattice x₀] {x₁ : CompleteSublattice x₀} :
  Eq.{u_1 + 1} (α := x₀) ↑⊥ ⊥
```
kernel type (DAG, explicit):
```
∀ {α : Sort}, ∀ [inst._@.Mathlib.Order.CompleteSublattice.4138616263._hygCtx._hyg.4 : (CompleteLattice α)], ∀ {L : (CompleteSublattice α inst._@.Mathlib.Order.CompleteSublattice.4138616263._hygCtx._hyg.4)}, (Eq α (Subtype.val α fun (x : α), (Membership.mem α (CompleteSublattice α inst._@.Mathlib.Order.CompleteSublattice.4138616263._hygCtx._hyg.4) (SetLike.instMembership (CompleteSublattice α inst._@.Mathlib.Order.CompleteSublattice.4138616263._hygCtx._hyg.4) α (CompleteSublattice.instSetLike α inst._@.Mathlib.Order.CompleteSublattice.4138616263._hygCtx._hyg.4)) L x) (Bot.bot (Subtype α fun (x : α), (Membership.mem α (CompleteSublattice α inst._@.Mathlib.Order.CompleteSublattice.4138616263._hygCtx._hyg.4) (SetLike.instMembership (CompleteSublattice α inst._@.Mathlib.Order.CompleteSublattice.4138616263._hygCtx._hyg.4) α (CompleteSublattice.instSetLike α inst._@.Mathlib.Order.CompleteSublattice.4138616263._hygCtx._hyg.4)) L x)) (CompleteSublattice.instBot α inst._@.Mathlib.Order.CompleteSublattice.4138616263._hygCtx._hyg.4 L))) (Bot.bot α (OrderBot.toBot α (Preorder.toLE α (PartialOrder.toPreorder α (SemilatticeSup.toPartialOrder α (Lattice.toSemilatticeSup α (CompleteLattice.toLattice α inst._@.Mathlib.Order.CompleteSublattice.4138616263._hygCtx._hyg.4))))) (BoundedOrder.toOrderBot α (Preorder.toLE α (PartialOrder.toPreorder α (SemilatticeSup.toPartialOrder α (Lattice.toSemilatticeSup α (CompleteLattice.toLattice α inst._@.Mathlib.Order.CompleteSublattice.4138616263._hygCtx._hyg.4))))) (CompleteLattice.toBoundedOrder α inst._@.Mathlib.Order.CompleteSublattice.4138616263._hygCtx._hyg.4)))))
```

## sl27 c=221235 `HomogeneousIdeal.coe_top` stmt L3 defeq_inst (Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal)
scope lines above (last 25):
```
variable (I : Ideal A)
variable {𝒜}
end HomogeneousDef
section HomogeneousCore
variable [Semiring A]
variable [SetLike σ A] (𝒜 : ι → σ)
variable (I : Ideal A)
end HomogeneousCore
section IsHomogeneousIdealDefs
variable [Semiring A]
variable [SetLike σ A] [AddSubmonoidClass σ A] (𝒜 : ι → σ)
variable [DecidableEq ι] [AddMonoid ι] [GradedRing 𝒜]
variable (I : Ideal A)
variable {𝒜 I}
variable (𝒜 I)
end IsHomogeneousIdealDefs
section Operations
section Semiring
variable [Semiring A] [DecidableEq ι] [AddMonoid ι]
variable [SetLike σ A] [AddSubmonoidClass σ A] (𝒜 : ι → σ) [GradedRing 𝒜]
namespace Ideal.IsHomogeneous
variable {𝒜}
end Ideal.IsHomogeneous
variable {𝒜}
namespace HomogeneousIdeal
```
source header:
```lean
theorem coe_top : ((⊤ : HomogeneousIdeal 𝒜) : Set A) = univ
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [Semiring.{u_3} x₂] [DecidableEq.{u_1 + 1} x₀] [AddMonoid.{u_1} x₀] [SetLike.{u_2, u_3} x₁ x₂]
  [AddSubmonoidClass.{u_2, u_3} x₁ x₂] {x₃ : x₀ → x₁} [GradedRing.{u_1, u_3, u_2} x₃] :
  Eq.{u_3 + 1} (↑Top.top.{u_3} : Set.{u_3} x₂) Set.univ.{u_3}
```
kernel type (DAG, explicit):
```
∀ {ι : Sort}, ∀ {σ : Sort}, ∀ {A : Sort}, ∀ [inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.5 : (Semiring A)], ∀ [inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.8 : (DecidableEq ι)], ∀ [inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.11 : (AddMonoid ι)], ∀ [inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.14 : (SetLike σ A)], ∀ [inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.18 : (AddSubmonoidClass σ A (AddMonoid.toAddZeroClass A (AddMonoidWithOne.toAddMonoid A (AddCommMonoidWithOne.toAddMonoidWithOne A (NonAssocSemiring.toAddCommMonoidWithOne A (Semiring.toNonAssocSemiring A inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.5))))) inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.14)], ∀ {𝒜 : ∀ (a._@._internal._hyg.0 : ι), σ}, ∀ [inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.25 : (GradedRing ι A σ inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.8 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.5 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.14 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.18 𝒜)], (Eq (Set A) (SetLike.coe (HomogeneousIdeal ι σ A inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.5 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.14 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.18 𝒜 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.8 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.25) A (HomogeneousIdeal.setLike ι σ A inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.5 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.14 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.18 𝒜 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.8 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.25) (Top.top (HomogeneousIdeal ι σ A inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.5 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.14 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.18 𝒜 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.8 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.25) (HomogeneousIdeal.instTop ι σ A inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.5 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.8 inst._@.Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RingTh
```

## sl41 c=395313 `NonUnitalSubsemiring.coe_top` stmt L3 defeq_inst (Mathlib.RingTheory.NonUnitalSubsemiring.Defs)
scope lines above (last 25):
```
universe u v w
section neg_mul
variable {R S : Type*} [Mul R] [HasDistribNeg R] [SetLike S R] [MulMemClass S R] {s : S}
end neg_mul
variable {R : Type u} {S : Type v} {T : Type w} [NonUnitalNonAssocSemiring R]
namespace NonUnitalSubsemiringClass
variable [SetLike S R] [NonUnitalSubsemiringClass S R] (s : S)
open AddSubmonoidClass
variable {s} in
end NonUnitalSubsemiringClass
namespace NonUnitalSubsemiring
end NonUnitalSubsemiring
namespace NonUnitalSubsemiring
variable [NonUnitalNonAssocSemiring S]
variable {F : Type*} [FunLike F R S] [NonUnitalRingHomClass F R S] (s : NonUnitalSubsemiring R)
```
source header:
```lean
theorem coe_top : ((⊤ : NonUnitalSubsemiring R) : Set R) = Set.univ
```
render:
```lean
{x₀ : Type u} [NonUnitalNonAssocSemiring.{u} x₀] :
  Eq.{u + 1} (↑Top.top.{u} : Set.{u} x₀) Set.univ.{u}
```
kernel type (DAG, explicit):
```
∀ {R : Sort}, ∀ [inst._@.Mathlib.RingTheory.NonUnitalSubsemiring.Defs.2113776470._hygCtx._hyg.5 : (NonUnitalNonAssocSemiring R)], (Eq (Set R) (SetLike.coe (NonUnitalSubsemiring R inst._@.Mathlib.RingTheory.NonUnitalSubsemiring.Defs.2113776470._hygCtx._hyg.5) R (NonUnitalSubsemiring.instSetLike R inst._@.Mathlib.RingTheory.NonUnitalSubsemiring.Defs.2113776470._hygCtx._hyg.5) (Top.top (NonUnitalSubsemiring R inst._@.Mathlib.RingTheory.NonUnitalSubsemiring.Defs.2113776470._hygCtx._hyg.5) (NonUnitalSubsemiring.instTop R inst._@.Mathlib.RingTheory.NonUnitalSubsemiring.Defs.2113776470._hygCtx._hyg.5))) (Set.univ R))
```

## sl46 c=402055 `OpenSubgroup.toSubgroup_top` stmt L1 defeq_inst (Mathlib.Topology.Algebra.OpenSubgroup)
scope lines above (last 25):
```
open TopologicalSpace Topology Function
namespace OpenSubgroup
variable {G : Type*} [Group G] [TopologicalSpace G]
variable {U V : OpenSubgroup G} {g : G}
variable (U)
variable {U}
```
source header:
```lean
theorem toSubgroup_top : ((⊤ : OpenSubgroup G) : Subgroup G) = ⊤
```
render:
```lean
{x₀ : Type u_1} [Group x₀] [TopologicalSpace x₀] :
  Eq.{u_1 + 1} (α := Subgroup x₀) ↑⊤ ⊤
```
kernel type (DAG, explicit):
```
∀ {G : Sort}, ∀ [inst._@.Mathlib.Topology.Algebra.OpenSubgroup.1980931831._hygCtx._hyg.3 : (Group G)], ∀ [inst._@.Mathlib.Topology.Algebra.OpenSubgroup.1980931831._hygCtx._hyg.6 : (TopologicalSpace G)], (Eq (Subgroup G inst._@.Mathlib.Topology.Algebra.OpenSubgroup.1980931831._hygCtx._hyg.3) (OpenSubgroup.toSubgroup G inst._@.Mathlib.Topology.Algebra.OpenSubgroup.1980931831._hygCtx._hyg.3 inst._@.Mathlib.Topology.Algebra.OpenSubgroup.1980931831._hygCtx._hyg.6 (Top.top (OpenSubgroup G inst._@.Mathlib.Topology.Algebra.OpenSubgroup.1980931831._hygCtx._hyg.3 inst._@.Mathlib.Topology.Algebra.OpenSubgroup.1980931831._hygCtx._hyg.6) (OpenSubgroup.instTop G inst._@.Mathlib.Topology.Algebra.OpenSubgroup.1980931831._hygCtx._hyg.3 inst._@.Mathlib.Topology.Algebra.OpenSubgroup.1980931831._hygCtx._hyg.6))) (Top.top (Subgroup G inst._@.Mathlib.Topology.Algebra.OpenSubgroup.1980931831._hygCtx._hyg.3) (Subgroup.instTop G inst._@.Mathlib.Topology.Algebra.OpenSubgroup.1980931831._hygCtx._hyg.3)))
```

## sl50 c=451233 `Representation.invtSubmodule.coe_top` stmt L1 defeq_inst (Mathlib.RepresentationTheory.Submodule)
scope lines above (last 25):
```
open scoped MonoidAlgebra
variable {k G V : Type*} [CommSemiring k] [Monoid G] [AddCommMonoid V] [Module k V]
namespace Representation
namespace invtSubmodule
```
source header:
```lean
@[simp] protected lemma coe_top : (↑(⊤ : ρ.invtSubmodule) : Submodule k V) = ⊤
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [CommSemiring x₀] [Monoid x₁] [AddCommMonoid x₂] [Module x₀ x₂] (x₃ : Representation x₀ x₁ x₂) :
  Eq.{u_3 + 1} (α := Submodule x₀ x₂) ↑⊤ ⊤
```
kernel type (DAG, explicit):
```
∀ {k : Sort}, ∀ {G : Sort}, ∀ {V : Sort}, ∀ [inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.5 : (CommSemiring k)], ∀ [inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.8 : (Monoid G)], ∀ [inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.11 : (AddCommMonoid V)], ∀ [inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.14 : (Module k V (CommSemiring.toSemiring k inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.5) inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.11)], ∀ (ρ : (Representation k G V (CommSemiring.toSemiring k inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.5) inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.8 inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.14)), (Eq (Submodule k V (CommSemiring.toSemiring k inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.5) inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.14) (Subtype.val (Submodule k V (CommSemiring.toSemiring k inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.5) inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.14) fun (x : (Submodule k V (CommSemiring.toSemiring k inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.5) inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.14)), (Membership.mem (Submodule k V (CommSemiring.toSemiring k inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.5) inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.14) (Sublattice (Submodule k V (CommSemiring.toSemiring k inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.5) inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.14) (ConditionallyCompleteLattice.toLattice (Submodule k V (CommSemiring.toSemiring k inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.5) inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.14) (CompleteLattice.toConditionallyCompleteLattice (Submodule k V (CommSemiring.toSemiring k inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.5) inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.14) (Submodule.completeLattice k V (CommSemiring.toSemiring k inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.5) inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.14)))) (SetLike.instMembership (Sublattice (Submodule k V (CommSemiring.toSemiring k inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.5) inst._@.Mathlib.RepresentationTheory.Submodule.2113776470._hygCtx._hyg.11 inst._@.Mathlib.RepresentationTheory.Su
```

## sl53 c=466278 `Set.Ici.coe_top` stmt L1 defeq_inst (Mathlib.Order.LatticeIntervals)
scope lines above (last 25):
```
variable {α : Type*}
namespace Set
namespace Ico
end Ico
namespace Iio
end Iio
namespace Ioc
end Ioc
namespace Ioi
end Ioi
namespace Iic
variable {a : α}
end Iic
namespace Ici
```
source header:
```lean
protected lemma coe_top [Preorder α] [OrderTop α] (a : α) : ↑(⊤ : Ici a) = (⊤ : α)
```
render:
```lean
{x₀ : Type u_1} [Preorder x₀] [OrderTop x₀] (x₁ : x₀) :
  Eq.{u_1 + 1} (α := x₀) ↑⊤ ⊤
```
kernel type (DAG, explicit):
```
∀ {α : Sort}, ∀ [inst._@.Mathlib.Order.LatticeIntervals.2113776472._hygCtx._hyg.3 : (Preorder α)], ∀ [inst._@.Mathlib.Order.LatticeIntervals.2113776472._hygCtx._hyg.6 : (OrderTop α (Preorder.toLE α inst._@.Mathlib.Order.LatticeIntervals.2113776472._hygCtx._hyg.3))], ∀ (a : α), (Eq α (Subtype.val α fun (x : α), (Membership.mem α (Set α) (Set.instMembership α) (Set.Ici α inst._@.Mathlib.Order.LatticeIntervals.2113776472._hygCtx._hyg.3 a) x) (Top.top (Set.Elem α (Set.Ici α inst._@.Mathlib.Order.LatticeIntervals.2113776472._hygCtx._hyg.3 a)) (OrderTop.toTop (Set.Elem α (Set.Ici α inst._@.Mathlib.Order.LatticeIntervals.2113776472._hygCtx._hyg.3 a)) (Subtype.instLE α (Preorder.toLE α inst._@.Mathlib.Order.LatticeIntervals.2113776472._hygCtx._hyg.3) fun (x : α), (Membership.mem α (Set α) (Set.instMembership α) (Set.Ici α inst._@.Mathlib.Order.LatticeIntervals.2113776472._hygCtx._hyg.3 a) x)) (Set.Ici.orderTop α inst._@.Mathlib.Order.LatticeIntervals.2113776472._hygCtx._hyg.3 inst._@.Mathlib.Order.LatticeIntervals.2113776472._hygCtx._hyg.6 a)))) (Top.top α (OrderTop.toTop α (Preorder.toLE α inst._@.Mathlib.Order.LatticeIntervals.2113776472._hygCtx._hyg.3) inst._@.Mathlib.Order.LatticeIntervals.2113776472._hygCtx._hyg.6)))
```

## sl55 c=476951 `SimpleGraph.Finsubgraph.coe_bot` stmt L1 defeq_inst (Mathlib.Combinatorics.SimpleGraph.Finsubgraph)
scope lines above (last 25):
```
open Set CategoryTheory
universe u v
variable {V : Type u} {W : Type v} {G : SimpleGraph V} {F : SimpleGraph W}
namespace SimpleGraph
namespace Finsubgraph
```
source header:
```lean
@[simp, norm_cast] lemma coe_bot : (⊥ : G.Finsubgraph) = (⊥ : G.Subgraph)
```
render:
```lean
{x₀ : Type u} {x₁ : SimpleGraph x₀} :
  Eq.{u + 1} (α := SimpleGraph.Subgraph x₁) ↑⊥ ⊥
```
kernel type (DAG, explicit):
```
∀ {V : Sort}, ∀ {G : (SimpleGraph V)}, (Eq (SimpleGraph.Subgraph V G) (Subtype.val (SimpleGraph.Subgraph V G) fun (G' : (SimpleGraph.Subgraph V G)), (Set.Finite V (SimpleGraph.Subgraph.verts V G G')) (Bot.bot (SimpleGraph.Finsubgraph V G) (OrderBot.toBot (SimpleGraph.Finsubgraph V G) (Subtype.instLE (SimpleGraph.Subgraph V G) (Preorder.toLE (SimpleGraph.Subgraph V G) (PartialOrder.toPreorder (SimpleGraph.Subgraph V G) (SimpleGraph.Subgraph.instPartialOrder V G))) fun (G' : (SimpleGraph.Subgraph V G)), (Set.Finite V (SimpleGraph.Subgraph.verts V G G'))) (SimpleGraph.Finsubgraph.instOrderBot V G)))) (Bot.bot (SimpleGraph.Subgraph V G) (SimpleGraph.Subgraph.instBot V G)))
```

## sl64 c=532330 `Subsemigroup.coe_bot` stmt L3 defeq_inst (Mathlib.Algebra.Group.Subsemigroup.Defs)
scope lines above (last 25):
```
variable {M : Type*} {N : Type*}
section NonAssoc
variable [Mul M] {s : Set M}
namespace Subsemigroup
variable {S : Subsemigroup M}
variable (S)
```
source header:
```lean
theorem coe_bot : ((⊥ : Subsemigroup M) : Set M) = ∅
```
render:
```lean
{x₀ : Type u_1} [Mul.{u_1} x₀] :
  Eq.{u_1 + 1} (↑Bot.bot.{u_1} : Set.{u_1} x₀) EmptyCollection.emptyCollection.{u_1}
```
kernel type (DAG, explicit):
```
∀ {M : Sort}, ∀ [inst._@.Mathlib.Algebra.Group.Subsemigroup.Defs.4138616263._hygCtx._hyg.4 : (Mul M)], (Eq (Set M) (SetLike.coe (Subsemigroup M inst._@.Mathlib.Algebra.Group.Subsemigroup.Defs.4138616263._hygCtx._hyg.4) M (Subsemigroup.instSetLike M inst._@.Mathlib.Algebra.Group.Subsemigroup.Defs.4138616263._hygCtx._hyg.4) (Bot.bot (Subsemigroup M inst._@.Mathlib.Algebra.Group.Subsemigroup.Defs.4138616263._hygCtx._hyg.4) (Subsemigroup.instBot M inst._@.Mathlib.Algebra.Group.Subsemigroup.Defs.4138616263._hygCtx._hyg.4))) (EmptyCollection.emptyCollection (Set M) (Set.instEmptyCollection M)))
```

## sl68 c=542161 `TopologicalSpace.Clopens.coe_top` stmt L3 defeq_inst (Mathlib.Topology.Sets.Closeds)
scope lines above (last 25):
```
open Order OrderDual Set Topology
variable {ι α β : Type*} [TopologicalSpace α] [TopologicalSpace β]
namespace TopologicalSpace
namespace Closeds
end Closeds
variable (α)
variable {α}
namespace Clopens
```
source header:
```lean
@[simp, norm_cast] lemma coe_top : (↑(⊤ : Clopens α) : Set α) = univ
```
render:
```lean
{x₀ : Type u_2} [TopologicalSpace.{u_2} x₀] :
  Eq.{u_2 + 1} (↑Top.top.{u_2} : Set.{u_2} x₀) Set.univ.{u_2}
```
kernel type (DAG, explicit):
```
∀ {α : Sort}, ∀ [inst._@.Mathlib.Topology.Sets.Closeds.2113776471._hygCtx._hyg.5 : (TopologicalSpace α)], (Eq (Set α) (SetLike.coe (TopologicalSpace.Clopens α inst._@.Mathlib.Topology.Sets.Closeds.2113776471._hygCtx._hyg.5) α (TopologicalSpace.Clopens.instSetLike α inst._@.Mathlib.Topology.Sets.Closeds.2113776471._hygCtx._hyg.5) (Top.top (TopologicalSpace.Clopens α inst._@.Mathlib.Topology.Sets.Closeds.2113776471._hygCtx._hyg.5) (TopologicalSpace.Clopens.instTop α inst._@.Mathlib.Topology.Sets.Closeds.2113776471._hygCtx._hyg.5))) (Set.univ α))
```

## mine-u0 c=400005 `NumberField.of_tower` stmt L0 alpha (Mathlib.NumberTheory.NumberField.Basic)
scope lines above (last 25):
```
open Function Module
open scoped nonZeroDivisors
namespace NumberField
variable (K L : Type*) [Field K] [Field L]
variable {K} {L} in
variable {K} in
```
source header:
```lean
theorem of_tower [NumberField K] [NumberField L] [Algebra K L] (E : Type*) [Field E]
    [Algebra K E] [Algebra E L] [IsScalarTower K E L] : NumberField E
```
render:
```lean
(x₀ : Type u_1) (x₁ : Type u_2) [Field x₀] [Field x₁]
  [NumberField x₀] [NumberField x₁] [Algebra x₀ x₁] (x₂ : Type u_3) [Field x₂] [Algebra x₀ x₂]
  [Algebra x₂ x₁] [IsScalarTower x₀ x₂ x₁] : NumberField x₂
```
kernel type (DAG, explicit):
```
∀ (K : Sort), ∀ (L : Sort), ∀ [inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.4 : (Field K)], ∀ [inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.7 : (Field L)], ∀ [inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.10 : (NumberField K inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.4)], ∀ [inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.13 : (NumberField L inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.7)], ∀ [inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.16 : (Algebra K L (Semifield.toCommSemiring K (Field.toSemifield K inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.4)) (DivisionSemiring.toSemiring L (Semifield.toDivisionSemiring L (Field.toSemifield L inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.7))))], ∀ (E : Sort), ∀ [inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.21 : (Field E)], ∀ [inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.24 : (Algebra K E (Semifield.toCommSemiring K (Field.toSemifield K inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.4)) (DivisionSemiring.toSemiring E (Semifield.toDivisionSemiring E (Field.toSemifield E inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.21))))], ∀ [inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.28 : (Algebra E L (Semifield.toCommSemiring E (Field.toSemifield E inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.21)) (DivisionSemiring.toSemiring L (Semifield.toDivisionSemiring L (Field.toSemifield L inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.7))))], ∀ [inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.32 : (IsScalarTower K E L (Algebra.toSMul K E (Semifield.toCommSemiring K (Field.toSemifield K inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.4)) (DivisionSemiring.toSemiring E (Semifield.toDivisionSemiring E (Field.toSemifield E inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.21))) inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.24) (Algebra.toSMul E L (Semifield.toCommSemiring E (Field.toSemifield E inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.21)) (DivisionSemiring.toSemiring L (Semifield.toDivisionSemiring L (Field.toSemifield L inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.7))) inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.28) (Algebra.toSMul K L (Semifield.toCommSemiring K (Field.toSemifield K inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.4)) (DivisionSemiring.toSemiring L (Semifield.toDivisionSemiring L (Field.toSemifield L inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.7))) inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.16))], (NumberField E inst._@.Mathlib.NumberTheory.NumberField.Basic.1594698691._hygCtx._hyg.21)
```

## mine-u1 c=157079 `ContinuousLinearMap.norm_iteratedFDerivWithin_comp_left` stmt L0 alpha (Mathlib.Analysis.Calculus.ContDiff.Bounds)
scope lines above (last 25):
```
noncomputable section
open scoped NNReal Nat ContDiff
universe u uD uE uF uG
open Set Fin Filter Function
variable {𝕜 : Type*} [NontriviallyNormedField 𝕜] {D : Type uD} [NormedAddCommGroup D]
    universe. -/
section
variable {𝕜' : Type*} [NormedField 𝕜'] [NormedAlgebra 𝕜 𝕜'] [NormedSpace 𝕜' F]
end
section
variable {ι : Type*} {A : Type*} [NormedRing A] [NormedAlgebra 𝕜 A] {A' : Type*} [NormedCommRing A']
end
universe, to make an induction possible. Use instead `norm_iteratedFDerivWithin_comp_le` that
section Apply
```
source header:
```lean
theorem ContinuousLinearMap.norm_iteratedFDerivWithin_comp_left (L : F →L[𝕜] G) {f : E → F}
    {s : Set E} {x : E} {N : ℕ∞ω} {n : ℕ} (hf : ContDiffWithinAt 𝕜 N f s x)
    (hs : UniqueDiffOn 𝕜 s) (hx : x ∈ s) (hn : n ≤ N) :
    ‖iteratedFDerivWithin 𝕜 n (L ∘ f) s x‖ ≤ ‖L‖ * ‖iteratedFDerivWithin 𝕜 n f s x‖
```
render:
```lean
{x₀ : Type u_1}
  [NontriviallyNormedField x₀] {x₁ : Type uE} [NormedAddCommGroup x₁] [NormedSpace x₀ x₁]
  {x₂ : Type uF} [NormedAddCommGroup x₂] [NormedSpace x₀ x₂] {x₃ : Type uG} [NormedAddCommGroup x₃]
  [NormedSpace x₀ x₃] (x₄ : x₂ →L[x₀] x₃) {x₅ : x₁ → x₂} {x₆ : Set x₁} {x₇ : x₁} {x₈ : ℕ∞ω} {x₉ : ℕ}
  (h₀ : ContDiffWithinAt x₀ x₈ x₅ x₆ x₇) (h₁ : UniqueDiffOn x₀ x₆) (h₂ : x₇ ∈ x₆) (h₃ : ↑x₉ ≤ x₈) :
  ‖iteratedFDerivWithin x₀ x₉ (⇑x₄ ∘ x₅) x₆ x₇‖ ≤ ‖x₄‖ * ‖iteratedFDerivWithin x₀ x₉ x₅ x₆ x₇‖
```
kernel type (DAG, explicit):
```
∀ {𝕜 : Sort}, ∀ [inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.3 : (NontriviallyNormedField 𝕜)], ∀ {E : Sort}, ∀ [inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.15 : (NormedAddCommGroup E)], ∀ [inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.18 : (NormedSpace 𝕜 E (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.3) (NormedAddCommGroup.toSeminormedAddCommGroup E inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.15))], ∀ {F : Sort}, ∀ [inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.23 : (NormedAddCommGroup F)], ∀ [inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.26 : (NormedSpace 𝕜 F (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.3) (NormedAddCommGroup.toSeminormedAddCommGroup F inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.23))], ∀ {G : Sort}, ∀ [inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.31 : (NormedAddCommGroup G)], ∀ [inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.34 : (NormedSpace 𝕜 G (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.3) (NormedAddCommGroup.toSeminormedAddCommGroup G inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.31))], ∀ (L : (ContinuousLinearMap 𝕜 𝕜 (DivisionSemiring.toSemiring 𝕜 (Semifield.toDivisionSemiring 𝕜 (Field.toSemifield 𝕜 (NormedField.toField 𝕜 (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.3))))) (DivisionSemiring.toSemiring 𝕜 (Semifield.toDivisionSemiring 𝕜 (Field.toSemifield 𝕜 (NormedField.toField 𝕜 (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.3))))) (RingHom.id 𝕜 (Semiring.toNonAssocSemiring 𝕜 (DivisionSemiring.toSemiring 𝕜 (Semifield.toDivisionSemiring 𝕜 (Field.toSemifield 𝕜 (NormedField.toField 𝕜 (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.3))))))) F (UniformSpace.toTopologicalSpace F (PseudoMetricSpace.toUniformSpace F (SeminormedAddCommGroup.toPseudoMetricSpace F (NormedAddCommGroup.toSeminormedAddCommGroup F inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.23)))) (AddCommGroup.toAddCommMonoid F (NormedAddCommGroup.toAddCommGroup F inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.23)) G (UniformSpace.toTopologicalSpace G (PseudoMetricSpace.toUniformSpace G (SeminormedAddCommGroup.toPseudoMetricSpace G (NormedAddCommGroup.toSeminormedAddCommGroup G inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.31)))) (AddCommGroup.toAddCommMonoid G (NormedAddCommGroup.toAddCommGroup G inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.31)) (NormedSpace.toModule 𝕜 F (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.3) (NormedAddCommGroup.toSeminormedAddCommGroup F inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.23) inst._@.Mathlib.Analysis.Calculus.ContDiff.Bounds.750567550._hygCtx._hyg.26) (NormedSpace.toModule 𝕜 G (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Calcu
```

## mine-u2 c=37529 `AlternatingMap.mkContinuousLinear_norm_le` stmt L0 alpha (Mathlib.Analysis.Normed.Module.Alternating.Basic)
scope lines above (last 25):
```
section
variable (𝕜 E)
variable (ι F) in
end
variable (𝕜 E F G) in
variable (𝕜 E) in
section restrictScalars
variable {𝕜' : Type*} [NontriviallyNormedField 𝕜'] [NormedAlgebra 𝕜' 𝕜]
variable [NormedSpace 𝕜' F] [IsScalarTower 𝕜' 𝕜 F]
variable [NormedSpace 𝕜' E] [IsScalarTower 𝕜' 𝕜 E]
variable (𝕜')
end restrictScalars
end ContinuousAlternatingMap
variable [Fintype ι]
namespace ContinuousLinearMap
end ContinuousLinearMap
open ContinuousAlternatingMap
section
namespace ContinuousAlternatingMap
variable [DecidableEq ι]
variable (G) in
end ContinuousAlternatingMap
end
open ContinuousAlternatingMap
namespace AlternatingMap
```
source header:
```lean
theorem mkContinuousLinear_norm_le (f : F →ₗ[𝕜] E [⋀^ι]→ₗ[𝕜] G) {C : ℝ} (hC : 0 ≤ C)
    (H : ∀ x m, ‖f x m‖ ≤ C * ‖x‖ * ∏ i, ‖m i‖) : ‖mkContinuousLinear f C H‖ ≤ C
```
render:
```lean
{x₀ : Type u} {x₁ : Type wE}
  {x₂ : Type wF} {x₃ : Type wG} {x₄ : Type v} [NontriviallyNormedField x₀]
  [SeminormedAddCommGroup x₁] [NormedSpace x₀ x₁] [SeminormedAddCommGroup x₂] [NormedSpace x₀ x₂]
  [SeminormedAddCommGroup x₃] [NormedSpace x₀ x₃] [Fintype x₄] (x₅ : x₂ →ₗ[x₀] x₁ [⋀^x₄]→ₗ[x₀] x₃)
  {x₆ : ℝ} (h₀ : 0 ≤ x₆)
  (h₁ : ∀ (x₇ : x₂) (x₈ : x₄ → x₁), ‖(x₅ x₇) x₈‖ ≤ x₆ * ‖x₇‖ * ∏ x₉ : x₄, ‖x₈ x₉‖) :
  ‖AlternatingMap.mkContinuousLinear x₅ x₆ h₁‖ ≤ x₆
```
kernel type (DAG, explicit):
```
∀ {𝕜 : Sort}, ∀ {E : Sort}, ∀ {F : Sort}, ∀ {G : Sort}, ∀ {ι : Sort}, ∀ [inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.10 : (NontriviallyNormedField 𝕜)], ∀ [inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.13 : (SeminormedAddCommGroup E)], ∀ [inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.16 : (NormedSpace 𝕜 E (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.10) inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.13)], ∀ [inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.20 : (SeminormedAddCommGroup F)], ∀ [inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.23 : (NormedSpace 𝕜 F (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.10) inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.20)], ∀ [inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.27 : (SeminormedAddCommGroup G)], ∀ [inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.30 : (NormedSpace 𝕜 G (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.10) inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.27)], ∀ [inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.34 : (Fintype ι)], ∀ (f : (LinearMap 𝕜 𝕜 (DivisionSemiring.toSemiring 𝕜 (Semifield.toDivisionSemiring 𝕜 (Field.toSemifield 𝕜 (NormedField.toField 𝕜 (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.10))))) (DivisionSemiring.toSemiring 𝕜 (Semifield.toDivisionSemiring 𝕜 (Field.toSemifield 𝕜 (NormedField.toField 𝕜 (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.10))))) (RingHom.id 𝕜 (Semiring.toNonAssocSemiring 𝕜 (DivisionSemiring.toSemiring 𝕜 (Semifield.toDivisionSemiring 𝕜 (Field.toSemifield 𝕜 (NormedField.toField 𝕜 (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.10))))))) F (AlternatingMap 𝕜 (DivisionSemiring.toSemiring 𝕜 (Semifield.toDivisionSemiring 𝕜 (Field.toSemifield 𝕜 (NormedField.toField 𝕜 (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.10))))) E (AddCommGroup.toAddCommMonoid E (SeminormedAddCommGroup.toAddCommGroup E inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.13)) (NormedSpace.toModule 𝕜 E (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.10) inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.13 inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.16) G (AddCommGroup.toAddCommMonoid G (SeminormedAddCommGroup.toAddCommGroup G inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.27)) (NormedSpace.toModule 𝕜 G (NontriviallyNormedField.toNormedField 𝕜 inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.2318384972._hygCtx._hyg.10) inst._@.Mathlib.Analysis.Normed.Module.Alternating.Basic.23183849
```

## mine-u3 c=642532 `SzemerediRegularity.distinctPairs_increment` stmt L0 alpha (Mathlib.Combinatorics.SimpleGraph.Regularity.Increment)
scope lines above (last 25):
```
open Finset Fintype SimpleGraph SzemerediRegularity
open scoped SzemerediRegularity.Positivity
variable {α : Type*} [Fintype α] [DecidableEq α] {P : Finpartition (univ : Finset α)}
namespace SzemerediRegularity
open Finpartition Finpartition.IsEquipartition
variable {hP G ε}
variable (hP G ε)
variable {hP G ε}
```
source header:
```lean
private theorem distinctPairs_increment :
    P.parts.offDiag.attach.biUnion (distinctPairs hP G ε) ⊆ (increment hP G ε).parts.offDiag
```
render:
```lean
{x₀ : Type u_1} [Fintype x₀] [DecidableEq x₀]
  {x₁ : Finpartition Finset.univ} {h₀ : Finpartition.IsEquipartition x₁} {x₂ : SimpleGraph x₀}
  [DecidableRel (SimpleGraph.Adj x₂)] {x₃ : ℝ} :
  Finset.biUnion (Finset.attach (Finset.offDiag (Finpartition.parts x₁)))
      (SzemerediRegularity.distinctPairs h₀ x₂ x₃) ⊆
    Finset.offDiag (Finpartition.parts (SzemerediRegularity.increment h₀ x₂ x₃))
```
kernel type (DAG, explicit):
```
∀ {α : Sort}, ∀ [inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.3 : (Fintype α)], ∀ [inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.6 : (DecidableEq α)], ∀ {P : (Finpartition (Finset α) (Finset.instLattice α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.6) (Finset.instOrderBot α) (Finset.univ α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.3))}, ∀ {hP : (Finpartition.IsEquipartition α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.6 (Finset.univ α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.3) P)}, ∀ {G : (SimpleGraph α)}, ∀ [inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.18 : (DecidableRel α α (SimpleGraph.Adj α G))], ∀ {ε : Real}, (LE.le (Finset (Prod (Finset α) (Finset α))) (Preorder.toLE (Finset (Prod (Finset α) (Finset α))) (PartialOrder.toPreorder (Finset (Prod (Finset α) (Finset α))) (Finset.instPartialOrder (Prod (Finset α) (Finset α))))) (Finset.biUnion (Subtype (Prod (Finset α) (Finset α)) fun (x : (Prod (Finset α) (Finset α))), (Membership.mem (Prod (Finset α) (Finset α)) (Finset (Prod (Finset α) (Finset α))) (SetLike.instMembership (Finset (Prod (Finset α) (Finset α))) (Prod (Finset α) (Finset α)) (Finset.instSetLike (Prod (Finset α) (Finset α)))) (Finset.offDiag (Finset α) (Finpartition.parts (Finset α) (Finset.instLattice α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.6) (Finset.instOrderBot α) (Finset.univ α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.3) P)) x)) (Prod (Finset α) (Finset α)) fun (a : (Prod (Finset α) (Finset α))), fun (b : (Prod (Finset α) (Finset α))), (instDecidableEqProd (Finset α) (Finset α) fun (a : (Finset α)), fun (b : (Finset α)), (Finset.decidableEq α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.6 a b) fun (a : (Finset α)), fun (b : (Finset α)), (Finset.decidableEq α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.6 a b) a b) (Finset.attach (Prod (Finset α) (Finset α)) (Finset.offDiag (Finset α) (Finpartition.parts (Finset α) (Finset.instLattice α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.6) (Finset.instOrderBot α) (Finset.univ α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.3) P))) (_private.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.0.SzemerediRegularity.distinctPairs α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.3 inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.6 P hP G inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.18 ε)) (Finset.offDiag (Finset α) (Finpartition.parts (Finset α) (Finset.instLattice α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.6) (Finset.instOrderBot α) (Finset.univ α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.3) (SzemerediRegularity.increment α inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.3 inst._@.Mathlib.Combinatorics.SimpleGraph.Regularity.Increment.3326626931._hygCtx._hyg.6 P hP G inst._
```

## mine-u4 c=382380 `MvPolynomial.monomial_mem_coeffsIn` stmt L0 alpha (Mathlib.Algebra.MvPolynomial.Basic)
scope lines above (last 25):
```
variable {σ : Type*} {a a' a₁ a₂ : R} {e : ℕ} {n m : σ} {s : σ →₀ ℕ}
section CommSemiring
variable [CommSemiring R] [CommSemiring S₁] {p q : MvPolynomial σ R}
variable (R σ)
variable {R σ}
variable (σ R)
variable {σ R}
section Support
end Support
section Coeff
variable (R) in
open scoped symmDiff in
end Coeff
section ConstantCoeff
variable (σ) in
variable (R) in
variable (σ R)
end ConstantCoeff
section AsSum
end AsSum
section coeffsIn
variable {R S σ : Type*} [CommSemiring R] [CommSemiring S]
section Module
variable [Module R S] {M N : Submodule R S} {p : MvPolynomial σ S} {s : σ} {i : σ →₀ ℕ} {x : S}
variable (σ M) in
```
source header:
```lean
lemma monomial_mem_coeffsIn : monomial i x ∈ coeffsIn σ M ↔ x ∈ M
```
render:
```lean
{x₀ : Type u_2} {x₁ : Type u_3} {x₂ : Type u_4}
  [CommSemiring x₀] [CommSemiring x₁] [Module x₀ x₁] {x₃ : Submodule x₀ x₁} {x₄ : x₂ →₀ ℕ}
  {x₅ : x₁} : (MvPolynomial.monomial x₄) x₅ ∈ MvPolynomial.coeffsIn x₂ x₃ ↔ x₅ ∈ x₃
```
kernel type (DAG, explicit):
```
∀ {R : Sort}, ∀ {S : Sort}, ∀ {σ : Sort}, ∀ [inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.38 : (CommSemiring R)], ∀ [inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41 : (CommSemiring S)], ∀ [inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.44 : (Module R S (CommSemiring.toSemiring R inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.38) (Semiring.toAddCommMonoid S (CommSemiring.toSemiring S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41)))], ∀ {M : (Submodule R S (CommSemiring.toSemiring R inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.38) (Semiring.toAddCommMonoid S (CommSemiring.toSemiring S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41)) inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.44)}, ∀ {i : (Finsupp σ Nat (MulZeroClass.toZero Nat Nat.instMulZeroClass))}, ∀ {x : S}, (Iff (Membership.mem (MvPolynomial σ S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41) (Submodule R (MvPolynomial σ S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41) (CommSemiring.toSemiring R inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.38) (AddMonoidAlgebra.instAddCommMonoid S (Finsupp σ Nat (MulZeroClass.toZero Nat Nat.instMulZeroClass)) (CommSemiring.toSemiring S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41)) (AddMonoidAlgebra.instModule R S (Finsupp σ Nat (MulZeroClass.toZero Nat Nat.instMulZeroClass)) (CommSemiring.toSemiring R inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.38) (CommSemiring.toSemiring S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41) inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.44)) (SetLike.instMembership (Submodule R (MvPolynomial σ S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41) (CommSemiring.toSemiring R inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.38) (AddMonoidAlgebra.instAddCommMonoid S (Finsupp σ Nat (MulZeroClass.toZero Nat Nat.instMulZeroClass)) (CommSemiring.toSemiring S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41)) (AddMonoidAlgebra.instModule R S (Finsupp σ Nat (MulZeroClass.toZero Nat Nat.instMulZeroClass)) (CommSemiring.toSemiring R inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.38) (CommSemiring.toSemiring S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41) inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.44)) (MvPolynomial σ S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41) (Submodule.setLike R (MvPolynomial σ S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41) (CommSemiring.toSemiring R inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.38) (AddMonoidAlgebra.instAddCommMonoid S (Finsupp σ Nat (MulZeroClass.toZero Nat Nat.instMulZeroClass)) (CommSemiring.toSemiring S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41)) (AddMonoidAlgebra.instModule R S (Finsupp σ Nat (MulZeroClass.toZero Nat Nat.instMulZeroClass)) (CommSemiring.toSemiring R inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.38) (CommSemiring.toSemiring S inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.41) inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hygCtx._hyg.44))) (MvPolynomial.coeffsIn R S σ inst._@.Mathlib.Algebra.MvPolynomial.Basic.41048880._hy
```

## mine-u5 c=375838 `MulArchimedeanClass.mk_right_le_mk_div` stmt L0 alpha (Mathlib.Algebra.Order.Archimedean.Class)
scope lines above (last 25):
```
section ArchimedeanOrder
variable {M : Type*}
variable (M) in
namespace MulArchimedeanOrder
variable [Group M] [Lattice M]
variable {M : Type*}
variable [CommGroup M] [LinearOrder M] [IsOrderedMonoid M] {a b : M}
variable {N : Type*} [CommGroup N] [LinearOrder N] [IsOrderedMonoid N]
end MulArchimedeanOrder
end ArchimedeanOrder
variable {M : Type*}
variable [CommGroup M] [LinearOrder M] [IsOrderedMonoid M] {a b : M}
variable (M) in
namespace MulArchimedeanClass
variable (M) in
variable (M) in
  open scoped Classical in
```
source header:
```lean
theorem mk_right_le_mk_div (hba : mk b ≤ mk a) : mk b ≤ mk (a / b)
```
render:
```lean
{x₀ : Type u_1} [CommGroup x₀] [LinearOrder x₀]
  [IsOrderedMonoid x₀] {x₁ x₂ : x₀} (h₀ : MulArchimedeanClass.mk x₂ ≤ MulArchimedeanClass.mk x₁) :
  MulArchimedeanClass.mk x₂ ≤ MulArchimedeanClass.mk (x₁ / x₂)
```
kernel type (DAG, explicit):
```
∀ {M : Sort}, ∀ [inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3 : (CommGroup M)], ∀ [inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.6 : (LinearOrder M)], ∀ [inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.9 : (IsOrderedMonoid M (CommGroup.toCommMonoid M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3) (PartialOrder.toPreorder M (SemilatticeInf.toPartialOrder M (Lattice.toSemilatticeInf M (DistribLattice.toLattice M (instDistribLatticeOfLinearOrder M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.6))))))], ∀ {a : M}, ∀ {b : M}, ∀ (hba : (LE.le (MulArchimedeanClass M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.9) (Preorder.toLE (MulArchimedeanClass M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.9) (PartialOrder.toPreorder (MulArchimedeanClass M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.9) (SemilatticeInf.toPartialOrder (MulArchimedeanClass M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.9) (Lattice.toSemilatticeInf (MulArchimedeanClass M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.9) (DistribLattice.toLattice (MulArchimedeanClass M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.9) (instDistribLatticeOfLinearOrder (MulArchimedeanClass M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.9) (MulArchimedeanClass.instLinearOrder M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.9))))))) (MulArchimedeanClass.mk M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.9 b) (MulArchimedeanClass.mk M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.6 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.9 a))), (LE.le (MulArchimedeanClass M inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._hyg.3 inst._@.Mathlib.Algebra.Order.Archimedean.Class.3241455642._hygCtx._h
```

## mine-u6 c=346686 `Matrix.scalar_comm_iff` stmt L0 alpha (Mathlib.Data.Matrix.Basic)
scope lines above (last 25):
```
open Matrix
namespace Matrix
section Diagonal
variable [DecidableEq n]
variable (n α)
variable (R)
variable {n α R}
section One
variable [Zero α] [One α]
end One
end Diagonal
section Diag
variable (n α)
variable (R)
variable {n α R}
end Diag
open Matrix
section NonAssocSemiring
variable [NonAssocSemiring α]
variable (α n)
end NonAssocSemiring
section Semiring
variable [Semiring α]
section Scalar
variable [DecidableEq n] [Fintype n] [DecidableEq m] [Fintype m]
```
source header:
```lean
theorem scalar_comm_iff {r : α} {M : Matrix m n α} :
    scalar m r * M = M * scalar n r ↔ r • M = MulOpposite.op r • M
```
render:
```lean
{x₀ : Type u_2} {x₁ : Type u_3} {x₂ : Type u_11}
  [Semiring x₂] [DecidableEq x₁] [Fintype x₁] [DecidableEq x₀] [Fintype x₀] {x₃ : x₂}
  {x₄ : Matrix x₀ x₁ x₂} :
  (Matrix.scalar x₀) x₃ * x₄ = x₄ * (Matrix.scalar x₁) x₃ ↔ x₃ • x₄ = MulOpposite.op x₃ • x₄
```
kernel type (DAG, explicit):
```
∀ {m : Sort}, ∀ {n : Sort}, ∀ {α : Sort}, ∀ [inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19 : (Semiring α)], ∀ [inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.22 : (DecidableEq n)], ∀ [inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.25 : (Fintype n)], ∀ [inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.28 : (DecidableEq m)], ∀ [inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.31 : (Fintype m)], ∀ {r : α}, ∀ {M : (Matrix m n α)}, (Iff (Eq (Matrix m n α) (HMul.hMul (Matrix m m α) (Matrix m n α) (Matrix m n α) (Matrix.instHMulOfFintypeOfMulOfAddCommMonoid m m n α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.31 (Distrib.toMul α (instDistribOfSemiring α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19)) (Semiring.toAddCommMonoid α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19)) (DFunLike.coe (RingHom α (Matrix m m α) (Semiring.toNonAssocSemiring α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19) (Matrix.nonAssocSemiring m α (Semiring.toNonAssocSemiring α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19) inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.31 inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.28)) α fun (x._@.Mathlib.Data.FunLike.Basic.2582841819._hygCtx._hyg.11 : α), (Matrix m m α) (RingHom.instFunLike α (Matrix m m α) (Semiring.toNonAssocSemiring α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19) (Matrix.nonAssocSemiring m α (Semiring.toNonAssocSemiring α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19) inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.31 inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.28)) (Matrix.scalar α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19 m inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.28 inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.31) r) M) (HMul.hMul (Matrix m n α) (Matrix n n α) (Matrix m n α) (Matrix.instHMulOfFintypeOfMulOfAddCommMonoid m n n α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.25 (Distrib.toMul α (instDistribOfSemiring α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19)) (Semiring.toAddCommMonoid α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19)) M (DFunLike.coe (RingHom α (Matrix n n α) (Semiring.toNonAssocSemiring α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19) (Matrix.nonAssocSemiring n α (Semiring.toNonAssocSemiring α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19) inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.25 inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.22)) α fun (x._@.Mathlib.Data.FunLike.Basic.2582841819._hygCtx._hyg.11 : α), (Matrix n n α) (RingHom.instFunLike α (Matrix n n α) (Semiring.toNonAssocSemiring α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19) (Matrix.nonAssocSemiring n α (Semiring.toNonAssocSemiring α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19) inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.25 inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.22)) (Matrix.scalar α inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.19 n inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.22 inst._@.Mathlib.Data.Matrix.Basic.365028329._hygCtx._hyg.25) r))) (Eq (Matrix m n α) (HSMul.hSMul α (Matrix m n α) (Matrix m n α) (instHSMul α (Matrix m n α) (Matrix.smul m n α α (instSMulOfMul α (Distrib.toMul α (instDistribOfSemiring α inst._@.Math
```

## mine-u7 c=252456 `IsUniformInducing.isInducing` stmt L0 alpha (Mathlib.Topology.UniformSpace.UniformEmbedding)
scope lines above (last 25):
```
open Filter Function Set Uniformity Topology
open scoped SetRel
section
universe u v w
variable {α : Type u} {β : Type v} {γ : Type w} [UniformSpace α] [UniformSpace β] [UniformSpace γ]
```
source header:
```lean
theorem IsUniformInducing.isInducing {f : α → β} (h : IsUniformInducing f) : IsInducing f
```
render:
```lean
{x₀ : Type u} {x₁ : Type v} [UniformSpace x₀] [UniformSpace x₁]
  {x₂ : x₀ → x₁} (h₀ : IsUniformInducing x₂) : Topology.IsInducing x₂
```
kernel type (DAG, explicit):
```
∀ {α : Sort}, ∀ {β : Sort}, ∀ [inst._@.Mathlib.Topology.UniformSpace.UniformEmbedding.2999653429._hygCtx._hyg.5 : (UniformSpace α)], ∀ [inst._@.Mathlib.Topology.UniformSpace.UniformEmbedding.2999653429._hygCtx._hyg.8 : (UniformSpace β)], ∀ {f : ∀ (a._@._internal._hyg.0 : α), β}, ∀ (h : (IsUniformInducing α β inst._@.Mathlib.Topology.UniformSpace.UniformEmbedding.2999653429._hygCtx._hyg.5 inst._@.Mathlib.Topology.UniformSpace.UniformEmbedding.2999653429._hygCtx._hyg.8 f)), (Topology.IsInducing α β (UniformSpace.toTopologicalSpace α inst._@.Mathlib.Topology.UniformSpace.UniformEmbedding.2999653429._hygCtx._hyg.5) (UniformSpace.toTopologicalSpace β inst._@.Mathlib.Topology.UniformSpace.UniformEmbedding.2999653429._hygCtx._hyg.8) f)
```

## mine-u8 c=189823 `Fin.xor_zero` stmt L0 alpha (Mathlib.Data.Fin.Init)
scope lines above (last 25):
```
namespace Fin
variable {n k : ℕ}
```
source header:
```lean
@[simp] theorem xor_zero [NeZero k] (a : Fin k) : a ^^^ 0 = a
```
render:
```lean
{x₀ : ℕ} [NeZero x₀] (x₁ : Fin x₀) : x₁ ^^^ 0 = x₁
```
kernel type (DAG, explicit):
```
∀ {k : Nat}, ∀ [inst._@.Mathlib.Data.Fin.Init.1825432531._hygCtx._hyg.8 : (NeZero Nat (Zero.ofOfNat0 Nat (instOfNatNat 0)) k)], ∀ (a : (Fin k)), (Eq (Fin k) (HXor.hXor (Fin k) (Fin k) (Fin k) (instHXorOfXorOp (Fin k) (Fin.instXorOp k)) a (OfNat.ofNat (Fin k) 0 (Fin.instOfNat k inst._@.Mathlib.Data.Fin.Init.1825432531._hygCtx._hyg.8 0))) a)
```

## mine-u9 c=467375 `Set.Nonempty.zero_div` stmt L0 alpha (Mathlib.Algebra.GroupWithZero.Pointwise.Set.Basic)
scope lines above (last 25):
```
open Function
open scoped Pointwise
variable {α : Type*}
namespace Set
section MulZeroClass
variable [MulZeroClass α] {s : Set α}
end MulZeroClass
section GroupWithZero
variable [GroupWithZero α] {s : Set α}
```
source header:
```lean
lemma Nonempty.zero_div (hs : s.Nonempty) : 0 / s = 0
```
render:
```lean
{x₀ : Type u_1} [GroupWithZero x₀] {x₁ : Set x₀}
  (h₀ : Set.Nonempty x₁) : 0 / x₁ = 0
```
kernel type (DAG, explicit):
```
∀ {α : Sort}, ∀ [inst._@.Mathlib.Algebra.GroupWithZero.Pointwise.Set.Basic.895398002._hygCtx._hyg.3 : (GroupWithZero α)], ∀ {s : (Set α)}, ∀ (hs : (Set.Nonempty α s)), (Eq (Set α) (HDiv.hDiv (Set α) (Set α) (Set α) (instHDiv (Set α) (Set.div α (DivInvMonoid.toDiv α (GroupWithZero.toDivInvMonoid α inst._@.Mathlib.Algebra.GroupWithZero.Pointwise.Set.Basic.895398002._hygCtx._hyg.3)))) (OfNat.ofNat (Set α) 0 (Zero.toOfNat0 (Set α) (Set.zero α (MulZeroClass.toZero α (MulZeroOneClass.toMulZeroClass α (MonoidWithZero.toMulZeroOneClass α (GroupWithZero.toMonoidWithZero α inst._@.Mathlib.Algebra.GroupWithZero.Pointwise.Set.Basic.895398002._hygCtx._hyg.3))))))) s) (OfNat.ofNat (Set α) 0 (Zero.toOfNat0 (Set α) (Set.zero α (MulZeroClass.toZero α (MulZeroOneClass.toMulZeroClass α (MonoidWithZero.toMulZeroOneClass α (GroupWithZero.toMonoidWithZero α inst._@.Mathlib.Algebra.GroupWithZero.Pointwise.Set.Basic.895398002._hygCtx._hyg.3))))))))
```

## mine-u10 c=449468 `Relation.fibration_iff_image_Ici` stmt L0 alpha (Mathlib.Order.UpperLower.Fibration)
scope lines above (last 25):
```
open Set
namespace Relation
variable {α β : Type*} {f : α → β}
```
source header:
```lean
lemma fibration_iff_image_Ici [Preorder α] [Preorder β] (hf : Monotone f) :
    Fibration (· ≥ ·) (· ≥ ·) f ↔ ∀ x, f '' Ici x = Ici (f x)
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : x₀ → x₁}
  [Preorder x₀] [Preorder x₁] (h₀ : Monotone x₂) :
  Relation.Fibration (fun (x₃ x₄ : x₀) ↦ x₃ ≥ x₄) (fun (x₅ x₆ : x₁) ↦ x₅ ≥ x₆) x₂ ↔
    ∀ (x₇ : x₀), x₂ '' Set.Ici x₇ = Set.Ici (x₂ x₇)
```
kernel type (DAG, explicit):
```
∀ {α : Sort}, ∀ {β : Sort}, ∀ {f : ∀ (a._@._internal._hyg.0 : α), β}, ∀ [inst._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.7 : (Preorder α)], ∀ [inst._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.10 : (Preorder β)], ∀ (hf : (Monotone α β inst._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.7 inst._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.10 f)), (Iff (Relation.Fibration α β fun (x1._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.21 : α), fun (x2._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.21 : α), (GE.ge α (Preorder.toLE α inst._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.7) x1._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.21 x2._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.21) fun (x1._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.33 : β), fun (x2._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.33 : β), (GE.ge β (Preorder.toLE β inst._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.10) x1._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.33 x2._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.33) f) ∀ (x : α), (Eq (Set β) (Set.image α β f (Set.Ici α inst._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.7 x)) (Set.Ici β inst._@.Mathlib.Order.UpperLower.Fibration.729566907._hygCtx._hyg.10 (f x))))
```

## mine-u11 c=33390 `AlgebraicGeometry.Scheme.Pullback.diagonalCover_map` stmt L1 defeq_inst (Mathlib.AlgebraicGeometry.Pullbacks)
scope lines above (last 25):
```
universe u v w
noncomputable section
open CategoryTheory Functor CartesianMonoidalCategory Limits AlgebraicGeometry
namespace AlgebraicGeometry.Scheme
namespace Pullback
variable {X Y Z : Scheme.{u}} (𝒰 : OpenCover.{u} X) (f : X ⟶ Z) (g : Y ⟶ Z)
variable [∀ i, HasPullback (𝒰.f i ≫ f) g]
variable (s : PullbackCone f g)
open pullback in
variable (f : X ⟶ Y) (𝒰 : OpenCover.{u} Y) (𝒱 : ∀ i, OpenCover.{w} ((𝒰.pullback₁ f).X i))
```
source header:
```lean
lemma diagonalCover_map (I) : (diagonalCover f 𝒰 𝒱).f I =
    pullback.map _ _ _ _
    ((𝒱 I.fst).f _ ≫ pullback.fst _ _) ((𝒱 I.fst).f _ ≫ pullback.fst _ _) (𝒰.f _)
    (by simp)
    (by simp)
```
render:
```lean
{x₀ x₁ : AlgebraicGeometry.Scheme.{u}}
  (x₂ : x₀ ⟶ x₁) (x₃ : AlgebraicGeometry.Scheme.OpenCover x₁)
  (x₄ :
    (x₅ :
        CategoryTheory.PreZeroHypercover.I₀
          (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover
            (CategoryTheory.Precoverage.ZeroHypercover.pullback₁ x₂ x₃))) →
      AlgebraicGeometry.Scheme.OpenCover.{w, u}
        (CategoryTheory.PreZeroHypercover.X
          (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover
            (CategoryTheory.Precoverage.ZeroHypercover.pullback₁ x₂ x₃))
          x₅))
  (x₆ :
    CategoryTheory.PreZeroHypercover.I₀
      (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover
        (AlgebraicGeometry.Scheme.Pullback.diagonalCover x₂ x₃ x₄))) :
  CategoryTheory.PreZeroHypercover.f
      (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover
        (AlgebraicGeometry.Scheme.Pullback.diagonalCover x₂ x₃ x₄))
      x₆ =
    CategoryTheory.Limits.pullback.map
      (CategoryTheory.PreZeroHypercover.f
          (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover
            (x₄
              (Sigma.fst (β :=
                fun
                  (x_scmdb3 :
                    CategoryTheory.PreZeroHypercover.I₀
                      (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover
                        (AlgebraicGeometry.Scheme.Pullback.openCoverOfBase x₃ x₂ x₂))) ↦
                CategoryTheory.PreZeroHypercover.I₀.{w, u, u + 1} (C := AlgebraicGeometry.Scheme)
                  (S :=
                  CategoryTheory.PreZeroHypercover.X
                    (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover
                      (AlgebraicGeometry.Scheme.Pullback.openCoverOfBase x₃ x₂ x₂))
                    x_scmdb3)
                  ((fun
                        (x_scmdb4 :
                          CategoryTheory.PreZeroHypercover.I₀
                            (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover
                              (AlgebraicGeometry.Scheme.Pullback.openCoverOfBase x₃ x₂ x₂))) ↦
                      (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover (J :=
                          AlgebraicGeometry.Scheme.precoverage AlgebraicGeometry.IsOpenImmersion)
                          ((fun
                                (x_scmdb5 :
                                  CategoryTheory.PreZeroHypercover.I₀
                                    (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover
                                      (AlgebraicGeometry.Scheme.Pullback.openCoverOfBase x₃ x₂
                                        x₂))) ↦
                              (AlgebraicGeometry.Scheme.Pullback.openCoverOfLeftRight (x₄ x_scmdb5)
                                  (x₄ x_scmdb5)
                                  (AlgebraicGeometry.Scheme.Cover.pullbackHom (P :=
                                    AlgebraicGeometry.IsOpenImmersion) x₃ x₂ x_scmdb5)
     
```
kernel type (DAG, explicit):
```
∀ {X : AlgebraicGeometry.Scheme}, ∀ {Y : AlgebraicGeometry.Scheme}, ∀ (f : (Quiver.Hom AlgebraicGeometry.Scheme (CategoryTheory.CategoryStruct.toQuiver AlgebraicGeometry.Scheme (CategoryTheory.Category.toCategoryStruct AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory)) X Y)), ∀ (𝒰 : (AlgebraicGeometry.Scheme.OpenCover Y)), ∀ (𝒱 : ∀ (i : (CategoryTheory.PreZeroHypercover.I₀ AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory X (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory (AlgebraicGeometry.Scheme.precoverage AlgebraicGeometry.IsOpenImmersion) X (CategoryTheory.Precoverage.ZeroHypercover.pullback₁ AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory (AlgebraicGeometry.Scheme.precoverage AlgebraicGeometry.IsOpenImmersion) X Y (AlgebraicGeometry.Scheme.instIsStableUnderBaseChangePrecoverageOfIsJointlySurjectivePreservingOfIsStableUnderBaseChange AlgebraicGeometry.IsOpenImmersion AlgebraicGeometry.Scheme.instIsJointlySurjectivePreservingIsOpenImmersion AlgebraicGeometry.isOpenImmersion_stableUnderBaseChange) f 𝒰 fun (i : (CategoryTheory.PreZeroHypercover.I₀ AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory Y (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory (AlgebraicGeometry.Scheme.precoverage AlgebraicGeometry.IsOpenImmersion) Y 𝒰))), (AlgebraicGeometry.Scheme.Pullback.instHasPullback X (CategoryTheory.PreZeroHypercover.X AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory Y (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory (AlgebraicGeometry.Scheme.precoverage AlgebraicGeometry.IsOpenImmersion) Y 𝒰) i) Y f (CategoryTheory.PreZeroHypercover.f AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory Y (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory (AlgebraicGeometry.Scheme.precoverage AlgebraicGeometry.IsOpenImmersion) Y 𝒰) i)))))), (AlgebraicGeometry.Scheme.OpenCover (CategoryTheory.PreZeroHypercover.X AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory X (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory (AlgebraicGeometry.Scheme.precoverage AlgebraicGeometry.IsOpenImmersion) X (CategoryTheory.Precoverage.ZeroHypercover.pullback₁ AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory (AlgebraicGeometry.Scheme.precoverage AlgebraicGeometry.IsOpenImmersion) X Y (AlgebraicGeometry.Scheme.instIsStableUnderBaseChangePrecoverageOfIsJointlySurjectivePreservingOfIsStableUnderBaseChange AlgebraicGeometry.IsOpenImmersion AlgebraicGeometry.Scheme.instIsJointlySurjectivePreservingIsOpenImmersion AlgebraicGeometry.isOpenImmersion_stableUnderBaseChange) f 𝒰 fun (i : (CategoryTheory.PreZeroHypercover.I₀ AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory Y (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory (AlgebraicGeometry.Scheme.precoverage AlgebraicGeometry.IsOpenImmersion) Y 𝒰))), (AlgebraicGeometry.Scheme.Pullback.instHasPullback X (CategoryTheory.PreZeroHypercover.X AlgebraicGeometry.Scheme AlgebraicGeometry.Scheme.instCategory Y (CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover Algebrai
```

## mine-L4 c=559997 `Valued.isOpen_integer` stmt L4 alpha (Mathlib.Topology.Algebra.Valued.ValuationTopology)
scope lines above (last 25):
```
open scoped Topology uniformity
open MonoidWithZeroHom MonoidWithZeroHom.ValueGroup₀ Set Valuation
noncomputable section
universe v u
variable {R K : Type u} [Ring R] [DivisionRing K] {Γ₀ : Type v} [LinearOrderedCommGroupWithZero Γ₀]
namespace Valuation
variable (v : Valuation R Γ₀)
end Valuation
namespace Valued
variable (R Γ₀)
variable [_i : Valued R Γ₀]
open Uniformity in
variable {R Γ₀}
section Discrete
end Discrete
variable (R)
```
source header:
```lean
theorem isOpen_integer : IsOpen (_i.v.integer : Set R)
```
render:
```lean
(x₀ : Type u) [Ring.{u} x₀] {x₁ : Type v}
  [LinearOrderedCommGroupWithZero.{v} x₁] [x₂ : Valued.{v, u} x₀ x₁] :
  IsOpen.{u} (SetLike.coe.{u, u} (A := Subring.{u} x₀) (Valuation.integer.{u, v} Valued.v.{v, u}))
```
kernel type (DAG, explicit):
```
∀ (R : Sort), ∀ [inst._@.Mathlib.Topology.Algebra.Valued.ValuationTopology.383621215._hygCtx._hyg.4 : (Ring R)], ∀ {Γ₀ : Sort}, ∀ [inst._@.Mathlib.Topology.Algebra.Valued.ValuationTopology.383621215._hygCtx._hyg.11 : (LinearOrderedCommGroupWithZero Γ₀)], ∀ [_i : (Valued R inst._@.Mathlib.Topology.Algebra.Valued.ValuationTopology.383621215._hygCtx._hyg.4 Γ₀ inst._@.Mathlib.Topology.Algebra.Valued.ValuationTopology.383621215._hygCtx._hyg.11)], (IsOpen R (UniformSpace.toTopologicalSpace R (Valued.toUniformSpace R inst._@.Mathlib.Topology.Algebra.Valued.ValuationTopology.383621215._hygCtx._hyg.4 Γ₀ inst._@.Mathlib.Topology.Algebra.Valued.ValuationTopology.383621215._hygCtx._hyg.11 _i)) (SetLike.coe (Subring R (Ring.toNonAssocRing R inst._@.Mathlib.Topology.Algebra.Valued.ValuationTopology.383621215._hygCtx._hyg.4)) R (Subring.instSetLike R (Ring.toNonAssocRing R inst._@.Mathlib.Topology.Algebra.Valued.ValuationTopology.383621215._hygCtx._hyg.4)) (Valuation.integer R Γ₀ inst._@.Mathlib.Topology.Algebra.Valued.ValuationTopology.383621215._hygCtx._hyg.4 inst._@.Mathlib.Topology.Algebra.Valued.ValuationTopology.383621215._hygCtx._hyg.11 (Valued.v R inst._@.Mathlib.Topology.Algebra.Valued.ValuationTopology.383621215._hygCtx._hyg.4 Γ₀ inst._@.Mathlib.Topology.Algebra.Valued.ValuationTopology.383621215._hygCtx._hyg.11 _i))))
```

## mine-L5 c=202991 `FirstOrder.Language.Substructure.coe_topEquiv` stmt L5 alpha (Mathlib.ModelTheory.Substructures)
scope lines above (last 25):
```
variable {S : Set (Set M)}
end ClosedUnder
end ClosedUnder
variable (L) (M)
variable {L} {M}
namespace Substructure
end Substructure
variable {S : L.Substructure M}
namespace Substructure
variable (L)
variable {L} {s : Set M}
open Set
variable (L)
variable {L} (S)
variable (L) (M)
variable {L} {M}
variable (L) (M)
variable {L} {M}
section GaloisCoinsertion
variable {ι : Type*} {f : M →[L] N}
variable (hf : Function.Injective f)
end GaloisCoinsertion
section GaloisInsertion
variable {ι : Type*} {f : M →[L] N} (hf : Function.Surjective f)
end GaloisInsertion
```
source header:
```lean
theorem coe_topEquiv :
    ⇑(topEquiv : (⊤ : L.Substructure M) ≃[L] M) = ((↑) : (⊤ : L.Substructure M) → M)
```
render:
```lean
{x₀ : FirstOrder.Language.{u, v}}
  {x₁ : Type w} [FirstOrder.Language.Structure.{u, v, w} x₀ x₁] :
  Eq.{w + 1} (α :=
    (Subtype.{w + 1} fun (x_scmdb1 : x₁) ↦
        Membership.mem.{w, w} (γ := FirstOrder.Language.Substructure.{u, v, w} x₀ x₁) Top.top.{w}
          x_scmdb1) →
      x₁)
    (DFunLike.coe.{w + 1, w + 1, w + 1} (F :=
      FirstOrder.Language.Equiv.{u, v, w, w} x₀
        (Subtype.{w + 1} fun (x_scmdb1 : x₁) ↦
          Membership.mem.{w, w} (γ := FirstOrder.Language.Substructure.{u, v, w} x₀ x₁) Top.top.{w}
            x_scmdb1)
        x₁)
      (β :=
      fun
        (x_scmdb2 :
          Subtype.{w + 1} fun (x_scmdb1 : x₁) ↦
            Membership.mem.{w, w} (γ := FirstOrder.Language.Substructure.{u, v, w} x₀ x₁)
              Top.top.{w} x_scmdb1) ↦
      x₁) FirstOrder.Language.Substructure.topEquiv.{u, v, w})
    (Subtype.val.{w + 1} (p := fun (x_scmdb1 : x₁) ↦
      Membership.mem.{w, w} (γ := FirstOrder.Language.Substructure.{u, v, w} x₀ x₁) Top.top.{w}
        x_scmdb1))
```
kernel type (DAG, explicit):
```
∀ {L : FirstOrder.Language}, ∀ {M : Sort}, ∀ [inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6 : (FirstOrder.Language.Structure L M)], (Eq ∀ (a : (Subtype M fun (x : M), (Membership.mem M (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) (SetLike.instMembership (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) M (FirstOrder.Language.Substructure.instSetLike L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6)) (Top.top (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) (FirstOrder.Language.Substructure.instTop L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6)) x))), M (DFunLike.coe (FirstOrder.Language.Equiv L (Subtype M fun (x : M), (Membership.mem M (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) (SetLike.instMembership (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) M (FirstOrder.Language.Substructure.instSetLike L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6)) (Top.top (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) (FirstOrder.Language.Substructure.instTop L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6)) x)) M (FirstOrder.Language.Substructure.inducedStructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6 (Top.top (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) (FirstOrder.Language.Substructure.instTop L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6))) inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) (Subtype M fun (x : M), (Membership.mem M (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) (SetLike.instMembership (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) M (FirstOrder.Language.Substructure.instSetLike L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6)) (Top.top (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) (FirstOrder.Language.Substructure.instTop L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6)) x)) fun (x._@.Mathlib.Data.FunLike.Basic.2582841819._hygCtx._hyg.11 : (Subtype M fun (x : M), (Membership.mem M (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) (SetLike.instMembership (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) M (FirstOrder.Language.Substructure.instSetLike L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6)) (Top.top (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) (FirstOrder.Language.Substructure.instTop L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6)) x))), M (EquivLike.toFunLike (FirstOrder.Language.Equiv L (Subtype M fun (x : M), (Membership.mem M (FirstOrder.Language.Substructure L M inst._@.Mathlib.ModelTheory.Substructures.4207788446._hygCtx._hyg.6) (SetLike.instMembership (FirstOrder.Lang
```

## mine-L6 c=71848 `CategoryTheory.FreeMonoidalCategory.mk_comp` stmt L6 alpha (Mathlib.CategoryTheory.Monoidal.Free.Basic)
scope lines above (last 25):
```
universe v' u u'
namespace CategoryTheory
open MonoidalCategory
variable {C : Type u}
section
variable (C)
end
local notation "F" => FreeMonoidalCategory
namespace FreeMonoidalCategory
section
open FreeMonoidalCategory.HomEquiv
```
source header:
```lean
theorem mk_comp {X Y Z : F C} (f : X ⟶ᵐ Y) (g : Y ⟶ᵐ Z) :
    ⟦f.comp g⟧ = @CategoryStruct.comp (F C) _ _ _ _ ⟦f⟧ ⟦g⟧
```
render:
```lean
{x₀ : Type u}
  {x₁ x₂ x₃ : CategoryTheory.FreeMonoidalCategory.{u} x₀}
  (x₄ : @CategoryTheory.FreeMonoidalCategory.Hom.{u} x₀ x₁ x₂)
  (x₅ : @CategoryTheory.FreeMonoidalCategory.Hom.{u} x₀ x₂ x₃) :
  @Eq.{u + 1}
    (@Quotient.{u + 1} (@CategoryTheory.FreeMonoidalCategory.Hom.{u} x₀ x₁ x₃)
      (@CategoryTheory.FreeMonoidalCategory.setoidHom.{u} x₀ x₁ x₃))
    (@Quotient.mk.{u + 1} (@CategoryTheory.FreeMonoidalCategory.Hom.{u} x₀ x₁ x₃)
      (@CategoryTheory.FreeMonoidalCategory.setoidHom.{u} x₀ x₁ x₃)
      (@CategoryTheory.FreeMonoidalCategory.Hom.comp.{u} x₀ x₁ x₂ x₃ x₄ x₅))
    (@CategoryTheory.CategoryStruct.comp.{u, u} (CategoryTheory.FreeMonoidalCategory.{u} x₀)
      (@CategoryTheory.Category.toCategoryStruct.{u, u} (CategoryTheory.FreeMonoidalCategory.{u} x₀)
        (@CategoryTheory.FreeMonoidalCategory.categoryFreeMonoidalCategory.{u} x₀))
      x₁ x₂ x₃
      (@Quotient.mk.{u + 1} (@CategoryTheory.FreeMonoidalCategory.Hom.{u} x₀ x₁ x₂)
        (@CategoryTheory.FreeMonoidalCategory.setoidHom.{u} x₀ x₁ x₂) x₄)
      (@Quotient.mk.{u + 1} (@CategoryTheory.FreeMonoidalCategory.Hom.{u} x₀ x₂ x₃)
        (@CategoryTheory.FreeMonoidalCategory.setoidHom.{u} x₀ x₂ x₃) x₅))
```
kernel type (DAG, explicit):
```
∀ {C : Sort}, ∀ {X : (CategoryTheory.FreeMonoidalCategory C)}, ∀ {Y : (CategoryTheory.FreeMonoidalCategory C)}, ∀ {Z : (CategoryTheory.FreeMonoidalCategory C)}, ∀ (f : (CategoryTheory.FreeMonoidalCategory.Hom C X Y)), ∀ (g : (CategoryTheory.FreeMonoidalCategory.Hom C Y Z)), (Eq (Quotient (CategoryTheory.FreeMonoidalCategory.Hom C X Z) (CategoryTheory.FreeMonoidalCategory.setoidHom C X Z)) (Quotient.mk (CategoryTheory.FreeMonoidalCategory.Hom C X Z) (CategoryTheory.FreeMonoidalCategory.setoidHom C X Z) (CategoryTheory.FreeMonoidalCategory.Hom.comp C X Y Z f g)) (CategoryTheory.CategoryStruct.comp (CategoryTheory.FreeMonoidalCategory C) (CategoryTheory.Category.toCategoryStruct (CategoryTheory.FreeMonoidalCategory C) (CategoryTheory.FreeMonoidalCategory.categoryFreeMonoidalCategory C)) X Y Z (Quotient.mk (CategoryTheory.FreeMonoidalCategory.Hom C X Y) (CategoryTheory.FreeMonoidalCategory.setoidHom C X Y) f) (Quotient.mk (CategoryTheory.FreeMonoidalCategory.Hom C Y Z) (CategoryTheory.FreeMonoidalCategory.setoidHom C Y Z) g)))
```
