

## [0] U c=9442 `AddMonoidHom.mulRight₃_apply` L0 alpha (Mathlib.Algebra.Ring.Associator)
scope lines above:
```
variable {R : Type*}
section NonUnitalNonAssocRing
variable [NonUnitalNonAssocRing R]
open MulOpposite in
end NonUnitalNonAssocRing
section NonUnitalRing
variable [NonUnitalRing R]
end NonUnitalRing
namespace AddMonoidHom
section NonUnitalNonAssocSemiring
variable [NonUnitalNonAssocSemiring R]
```
source header:
```lean
theorem mulRight₃_apply (x y z : R) : mulRight₃ x y z = x * (y * z)
```
render:
```lean
{x₀ : Type u_1} [NonUnitalNonAssocSemiring x₀] (x₁ x₂ x₃ : x₀) :
  ((AddMonoidHom.mulRight₃ x₁) x₂) x₃ = x₁ * (x₂ * x₃)
```


## [1] U c=28074 `Algebra.isAlgebraic_def` L0 alpha (Mathlib.RingTheory.Algebraic.Defs)
scope lines above:
```
universe u v w
open Polynomial
section
variable (R : Type u) {A : Type v} [CommRing R] [Ring A] [Algebra R A]
variable {R}
variable (R A) in
variable (R A) in
variable (R A) in
```
source header:
```lean
lemma Algebra.isAlgebraic_def : Algebra.IsAlgebraic R A ↔ ∀ x : A, IsAlgebraic R x
```
render:
```lean
{x₀ : Type u} {x₁ : Type v} [CommRing x₀] [Ring x₁] [Algebra x₀ x₁] :
  Algebra.IsAlgebraic x₀ x₁ ↔ ∀ (x₂ : x₁), IsAlgebraic x₀ x₂
```


## [2] U c=43573 `Asymptotics.isEquivalent_of_tendsto_one` L0 alpha (Mathlib.Analysis.Asymptotics.AsymptoticEquivalent)
scope lines above:
```
namespace Asymptotics
open Filter Function
open Topology
section NormedAddCommGroup
variable {α β : Type*} [NormedAddCommGroup β]
variable {u v w : α → β} {l : Filter α}
end NormedAddCommGroup
open Asymptotics
section NormedField
variable {α β : Type*} [NormedField β] {u v : α → β} {l : Filter α}
```
source header:
```lean
theorem isEquivalent_of_tendsto_one (huv : Tendsto (u / v) l (𝓝 1)) :
    u ~[l] v
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [NormedField x₁]
  {x₂ x₃ : x₀ → x₁} {x₄ : Filter x₀} (h₀ : Filter.Tendsto (x₂ / x₃) x₄ (nhds 1)) : x₂ ~[x₄] x₃
```


## [3] U c=58680 `CategoryTheory.Abelian.SpectralObject.toCycles_i` L0 alpha_univ (Mathlib.Algebra.Homology.SpectralObject.Cycles)
scope lines above:
```
namespace Abelian
variable {C ι : Type*} [Category* C] [Category* ι] [Abelian C]
namespace SpectralObject
variable (X : SpectralObject C ι)
section
variable {i j k : ι} (f : i ⟶ j) (g : j ⟶ k) (n : ℤ)
set_option backward.isDefEq.respectTransparency false in
set_option backward.isDefEq.respectTransparency false in
end
section
variable {i j k : ι} (f : i ⟶ j) (g : j ⟶ k) (n₀ n₁ : ℤ)
set_option backward.isDefEq.respectTransparency false in
set_option backward.isDefEq.respectTransparency false in
set_option backward.defeqAttrib.useBackward true in
set_option backward.defeqAttrib.useBackward true in
section
variable (hn₁ : n₀ + 1 = n₁) {A : C} (x : A ⟶ (X.H n₀).obj (mk₁ g))
end
section
variable (hn₁ : n₀ + 1 = n₁) {A : C} (x : (X.H n₁).obj (mk₁ f) ⟶ A)
end
end
section
variable {i j k : ι} (f : i ⟶ j) (g : j ⟶ k)
variable (fg : i ⟶ k) (h : f ≫ g = fg) (fg' : i' ⟶ k') (h' : f' ≫ g' = fg')
```
source header:
```lean
lemma toCycles_i (n : ℤ) :
    X.toCycles f g fg h n ≫ X.iCycles f g n = (X.H n).map (twoδ₁Toδ₀ f g fg h)
```
render:
```lean
{x₀ : Type u_1}
  {x₁ : Type u_2} [CategoryTheory.Category x₀] [CategoryTheory.Category x₁]
  [CategoryTheory.Abelian x₀] (x₂ : CategoryTheory.Abelian.SpectralObject x₀ x₁) {x₃ x₄ x₅ : x₁}
  (x₆ : x₃ ⟶ x₄) (x₇ : x₄ ⟶ x₅) (x₈ : x₃ ⟶ x₅) (h₀ : CategoryTheory.CategoryStruct.comp x₆ x₇ = x₈)
  (x₉ : ℤ) :
  CategoryTheory.CategoryStruct.comp
      (CategoryTheory.Abelian.SpectralObject.toCycles x₂ x₆ x₇ x₈ h₀ x₉)
      (CategoryTheory.Abelian.SpectralObject.iCycles x₂ x₆ x₇ x₉) =
    CategoryTheory.Functor.map (CategoryTheory.Abelian.SpectralObject.H x₂ x₉)
      (CategoryTheory.ComposableArrows.twoδ₁Toδ₀ x₆ x₇ x₈ h₀)
```


## [4] U c=138464 `Coalgebra.TensorProduct.assoc_symm_tmul` L0 alpha (Mathlib.RingTheory.Coalgebra.TensorProduct)
scope lines above:
```
open TensorProduct
variable {R S A B : Type*} [CommSemiring R] [CommSemiring S] [AddCommMonoid A] [AddCommMonoid B]
namespace TensorProduct
open Coalgebra
section CoalgebraStruct
variable [CoalgebraStruct R B] [CoalgebraStruct S A]
end CoalgebraStruct
variable [Coalgebra R B] [Coalgebra S A]
open Lean.Parser.Tactic in
scoped macro "hopf_tensor_induction " var:elimTarget "with " var₁:ident var₂:ident : tactic =>
set_option backward.defeqAttrib.useBackward true in
set_option backward.privateInPublic true in
set_option backward.defeqAttrib.useBackward true in
set_option backward.privateInPublic true in
set_option backward.privateInPublic.warn false in
set_option backward.defeqAttrib.useBackward true in
end TensorProduct
namespace Coalgebra
namespace TensorProduct
variable {R S M N P Q : Type*} [CommSemiring R] [CommSemiring S] [Algebra R S]
section
set_option backward.defeqAttrib.useBackward true in
variable (R S M N P)
set_option backward.defeqAttrib.useBackward true in
variable {R S M N P}
```
source header:
```lean
theorem assoc_symm_tmul (x : M) (y : N) (z : P) :
    (Coalgebra.TensorProduct.assoc R S M N P).symm (x ⊗ₜ (y ⊗ₜ z)) = (x ⊗ₜ y) ⊗ₜ z
```
render:
```lean
{x₀ : Type u_5} {x₁ : Type u_6}
  {x₂ : Type u_7} {x₃ : Type u_8} {x₄ : Type u_9} [CommSemiring x₀] [CommSemiring x₁]
  [Algebra x₀ x₁] [AddCommMonoid x₂] [AddCommMonoid x₃] [AddCommMonoid x₄] [Module x₀ x₂]
  [Module x₀ x₃] [Module x₀ x₄] [Module x₁ x₂] [IsScalarTower x₀ x₁ x₂] [Coalgebra x₁ x₂]
  [Module x₁ x₃] [IsScalarTower x₀ x₁ x₃] [Coalgebra x₁ x₃] [Coalgebra x₀ x₄] (x₅ : x₂) (x₆ : x₃)
  (x₇ : x₄) :
  (CoalgEquiv.symm (Coalgebra.TensorProduct.assoc x₀ x₁ x₂ x₃ x₄)) (x₅ ⊗ₜ[x₁] (x₆ ⊗ₜ[x₀] x₇)) =
    x₅ ⊗ₜ[x₁] x₆ ⊗ₜ[x₀] x₇
```


## [5] U c=153139 `Continuous.finset_inf` L0 alpha (Mathlib.Topology.Order.Lattice)
scope lines above:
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


## [6] U c=164253 `DFinsupp.mapRange.addEquiv_symm` L0 alpha_norm (Mathlib.Data.DFinsupp.Defs)
scope lines above:
```
variable (β)
variable {β}
end AddMonoid
section SupportBasic
variable [∀ i, Zero (β i)] [∀ (i) (x : β i), Decidable (x ≠ 0)]
section MapRangeAndZipWith
variable [∀ i, Zero (β₁ i)] [∀ i, Zero (β₂ i)]
omit [DecidableEq ι] in
set_option backward.isDefEq.respectTransparency false in
omit [DecidableEq ι] in
variable [∀ (i) (x : β₁ i), Decidable (x ≠ 0)] [∀ (i) (x : β₂ i), Decidable (x ≠ 0)]
end MapRangeAndZipWith
section FilterAndSubtypeDomain
variable {p : ι → Prop} [DecidablePred p]
end FilterAndSubtypeDomain
end SupportBasic
end DecidableEq
section Equiv
open Finset
variable {κ : Type*}
set_option backward.isDefEq.respectTransparency false in
variable {α : Option ι → Type v}
end Equiv
section MapRange
variable [∀ i, AddZeroClass (β i)] [∀ i, AddZeroClass (β₁ i)] [∀ i, AddZeroClass (β₂ i)]
```
source header:
```lean
theorem mapRange.addEquiv_symm (e : ∀ i, β₁ i ≃+ β₂ i) :
    (mapRange.addEquiv e).symm = mapRange.addEquiv fun i => (e i).symm
```
render:
```lean
{x₀ : Type u} {x₁ : x₀ → Type v₁} {x₂ : x₀ → Type v₂}
  [(x₃ : x₀) → AddZeroClass (x₁ x₃)] [(x₄ : x₀) → AddZeroClass (x₂ x₄)]
  (x₅ : (x₆ : x₀) → x₁ x₆ ≃+ x₂ x₆) :
  AddEquiv.symm (DFinsupp.mapRange.addEquiv x₅) =
    DFinsupp.mapRange.addEquiv fun (x₇ : x₀) ↦ AddEquiv.symm (x₅ x₇)
```


## [7] U c=188106 `Fin.finsetImage_val_Ico` L0 alpha (Mathlib.Order.Interval.Finset.Fin)
scope lines above:
```
open Finset Function
namespace Fin
variable (n : ℕ)
variable {n}
variable {m : ℕ} (a b : Fin n)
section val
```
source header:
```lean
theorem finsetImage_val_Ico : (Ico a b).image val = Ico (a : ℕ) b
```
render:
```lean
{x₀ : ℕ} (x₁ x₂ : Fin x₀) :
  Finset.image Fin.val (Finset.Ico x₁ x₂) = Finset.Ico ↑x₁ ↑x₂
```


## [8] U c=214132 `Graph.Compatible.of_disjoint_edgeSet` L0 alpha (Mathlib.Combinatorics.Graph.Basic)
scope lines above:
```
variable {α β : Type*} {x y z u v w : α} {e f : β}
open Set
namespace Graph
variable {G H : Graph α β}
scoped notation "V(" G ")" => Graph.vertexSet G
scoped notation "E(" G ")" => Graph.edgeSet G
```
source header:
```lean
lemma Compatible.of_disjoint_edgeSet (h : Disjoint E(G) E(H)) : Compatible G H
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2}
  {x₂ x₃ : Graph x₀ x₁} (h₀ : Disjoint (Graph.edgeSet x₂) (Graph.edgeSet x₃)) :
  Graph.Compatible x₂ x₃
```


## [9] U c=218576 `HasFDerivWithinAt.rpow` L0 alpha (Mathlib.Analysis.SpecialFunctions.Pow.Deriv)
scope lines above:
```
noncomputable section
open scoped Real Topology NNReal ENNReal
open Filter
namespace Complex
end Complex
section fderiv
open Complex
variable {E : Type*} [NormedAddCommGroup E] [NormedSpace ℂ E] {f g : E → ℂ} {f' g' : StrongDual ℂ E}
end fderiv
section deriv
open Complex
variable {f g : ℂ → ℂ} {s : Set ℂ} {f' g' x c : ℂ}
end deriv
namespace Real
variable {x y z : ℝ}
end Real
namespace Real
variable {z x y : ℝ}
end Real
section Differentiability
open Real
section fderiv
variable {E : Type*} [NormedAddCommGroup E] [NormedSpace ℝ E] {f g : E → ℝ} {f' g' : StrongDual ℝ E}
```
source header:
```lean
theorem HasFDerivWithinAt.rpow (hf : HasFDerivWithinAt f f' s x) (hg : HasFDerivWithinAt g g' s x)
    (h : 0 < f x) : HasFDerivWithinAt (fun x => f x ^ g x)
      ((g x * f x ^ (g x - 1)) • f' + (f x ^ g x * Real.log (f x)) • g') s x
```
render:
```lean
{x₀ : Type u_1} [NormedAddCommGroup x₀] [NormedSpace ℝ x₀]
  {x₁ x₂ : x₀ → ℝ} {x₃ x₄ : StrongDual ℝ x₀} {x₅ : x₀} {x₆ : Set x₀}
  (h₀ : HasFDerivWithinAt x₁ x₃ x₆ x₅) (h₁ : HasFDerivWithinAt x₂ x₄ x₆ x₅) (h₂ : 0 < x₁ x₅) :
  HasFDerivWithinAt (fun (x₇ : x₀) ↦ x₁ x₇ ^ x₂ x₇)
    ((x₂ x₅ * x₁ x₅ ^ (x₂ x₅ - 1)) • x₃ + (x₁ x₅ ^ x₂ x₅ * Real.log (x₁ x₅)) • x₄) x₆ x₅
```


## [10] U c=236012 `Int.padicValuation_self` L0 alpha (Mathlib.NumberTheory.Padics.PadicNumbers)
scope lines above:
```
open WithZero
set_option linter.flexible false in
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


## [11] U c=318928 `LinearMap.toSpanSingleton_apply_one` L0 alpha (Mathlib.LinearAlgebra.Span.Basic)
scope lines above:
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


## [12] U c=324817 `List.head!_cons` L0 alpha (Mathlib.Data.List.Basic)
scope lines above:
```
open Function
open Nat hiding one_pos
namespace List
universe u v w
variable {ι : Type*} {α : Type u} {β : Type v} {γ : Type w} {l l₁ l₂ : List α}
```
source header:
```lean
@[simp] theorem head!_cons [Inhabited α] (a : α) (l : List α) : head! (a :: l) = a
```
render:
```lean
{x₀ : Type u} [Inhabited x₀] (x₁ : x₀) (x₂ : List x₀) :
  List.head! (x₁ :: x₂) = x₁
```


## [13] U c=351002 `MeasurableSpace.generateFrom_singleton` L0 alpha (Mathlib.MeasureTheory.MeasurableSpace.MeasurablyGenerated)
scope lines above:
```
open Set Filter
universe uι
variable {α β γ δ : Type*} {ι : Sort uι}
namespace MeasurableSpace
```
source header:
```lean
@[simp] theorem generateFrom_singleton (s : Set α) :
    generateFrom {s} = MeasurableSpace.comap (· ∈ s) ⊤
```
render:
```lean
{x₀ : Type u_1} (x₁ : Set x₀) :
  MeasurableSpace.generateFrom {x₁} = MeasurableSpace.comap (fun (x₂ : x₀) ↦ x₂ ∈ x₁) ⊤
```


## [14] U c=354738 `MeasureTheory.Measure.coe_finsetSum` L0 alpha (Mathlib.MeasureTheory.Measure.MeasureSpace)
scope lines above:
```
noncomputable section
open Set
open Filter hiding map
open Function MeasurableSpace Topology Filter ENNReal NNReal Interval MeasureTheory
open scoped symmDiff
variable {α β γ δ ι R R' : Type*}
namespace MeasureTheory
section
variable {m : MeasurableSpace α} {μ μ₁ μ₂ : Measure α} {s s₁ s₂ t : Set α}
end
section OuterMeasure
variable [ms : MeasurableSpace α] {s t : Set α}
end OuterMeasure
section
variable {m0 : MeasurableSpace α} {mβ : MeasurableSpace β} [MeasurableSpace γ]
variable {μ μ₁ μ₂ μ₃ ν ν' ν₁ ν₂ : Measure α} {s s' t : Set α}
namespace Measure
section SMul
variable [SMul R ℝ≥0∞] [IsScalarTower R ℝ≥0∞ ℝ≥0∞]
variable [SMul R' ℝ≥0∞] [IsScalarTower R' ℝ≥0∞ ℝ≥0∞]
end SMul
```
source header:
```lean
theorem coe_finsetSum {_m : MeasurableSpace α} (I : Finset ι) (μ : ι → Measure α) :
    ⇑(∑ i ∈ I, μ i) = ∑ i ∈ I, ⇑(μ i)
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_5}
  {x₂ : MeasurableSpace x₀} (x₃ : Finset x₁) (x₄ : x₁ → MeasureTheory.Measure x₀) :
  ⇑(∑ x₅ ∈ x₃, x₄ x₅) = ∑ x₆ ∈ x₃, ⇑(x₄ x₆)
```


## [15] U c=372828 `MonoidHom.comp_apply` L0 alpha (Mathlib.Algebra.Group.Hom.Defs)
scope lines above:
```
end Add
section add_zero
end add_zero
section One
variable [One M] [One N]
variable [FunLike F M N]
end One
section Mul
variable [Mul M] [Mul N]
variable [FunLike F M N]
end Mul
section mul_one
variable [MulOne M] [MulOne N]
variable [FunLike F M N]
variable [FunLike F G H]
end mul_one
section Coes
namespace MonoidHom
variable [Group G]
variable [MulOneClass M]
end MonoidHom
end Coes
namespace MonoidHom
variable [MulOne M] [MulOne N] [FunLike F M N] [MonoidHomClass F M N]
end MonoidHom
```
source header:
```lean
theorem MonoidHom.comp_apply [MulOne M] [MulOne N] [MulOne P]
    (g : N →* P) (f : M →* N) (x : M) : g.comp f x = g (f x)
```
render:
```lean
{x₀ : Type u_4} {x₁ : Type u_5} {x₂ : Type u_6} [MulOne x₀]
  [MulOne x₁] [MulOne x₂] (x₃ : x₁ →* x₂) (x₄ : x₀ →* x₁) (x₅ : x₀) :
  (MonoidHom.comp x₃ x₄) x₅ = x₃ (x₄ x₅)
```


## [16] U c=379800 `Multiset.filter_eq_self` L0 alpha (Mathlib.Data.Multiset.Filter)
scope lines above:
```
universe v
open List Subtype Nat Function
variable {α : Type*} {β : Type v} {γ : Type*}
namespace Multiset
section
variable (p : α → Prop) [DecidablePred p]
variable {p}
```
source header:
```lean
theorem filter_eq_self {s} : filter p s = s ↔ ∀ a ∈ s, p a
```
render:
```lean
{x₀ : Type u_1} {x₁ : x₀ → Prop} [DecidablePred x₁]
  {x₂ : Multiset x₀} : Multiset.filter x₁ x₂ = x₂ ↔ ∀ (x₃ : x₀), x₃ ∈ x₂ → x₁ x₃
```


## [17] U c=434949 `Profinite.NobelingProof.fin_comap_jointlySurjective` L0 alpha (Mathlib.Topology.Category.Profinite.Nobeling.Span)
scope lines above:
```
universe u
namespace Profinite.NobelingProof
variable {I : Type u} (C : Set (I → Bool)) [LinearOrder I]
section Fin
variable (s : Finset I)
open scoped Classical in
set_option backward.defeqAttrib.useBackward true in
end Fin
```
source header:
```lean
theorem fin_comap_jointlySurjective
    (hC : IsClosed C)
    (f : LocallyConstant C ℤ) : ∃ (s : Finset I)
    (g : LocallyConstant (π C (· ∈ s)) ℤ), f = g.comap ⟨(ProjRestrict C (· ∈ s)),
      continuous_projRestrict _ _⟩
```
render:
```lean
{x₀ : Type u} (x₁ : Set (x₀ → Bool))
  [LinearOrder x₀] (h₀ : IsClosed x₁) (x₂ : LocallyConstant ↑x₁ ℤ) :
  ∃ (x₃ : Finset x₀) (x₄ :
    LocallyConstant ↑(Profinite.NobelingProof.π x₁ fun (x₅ : x₀) ↦ x₅ ∈ x₃) ℤ),
    x₂ =
      LocallyConstant.comap
        { toFun := Profinite.NobelingProof.ProjRestrict x₁ fun (x₆ : x₀) ↦ x₆ ∈ x₃,
          continuous_toFun :=
            Profinite.NobelingProof.continuous_projRestrict x₁ fun (x₇ : x₀) ↦ x₇ ∈ x₃ }
        x₄
```


## [18] U c=446726 `Real.le_sin` L0 alpha (Mathlib.Analysis.SpecialFunctions.Trigonometric.Bounds)
scope lines above:
```
open Set
namespace Real
variable {x : ℝ}
```
source header:
```lean
lemma le_sin (hx : x ≤ 0) : x ≤ sin x
```
render:
```lean
{x₀ : ℝ} (h₀ : x₀ ≤ 0) : x₀ ≤ Real.sin x₀
```


## [19] U c=459720 `SSet.Truncated.HomotopyCategory.lift_obj_mk` L0 alpha_univ (Mathlib.AlgebraicTopology.SimplicialSet.HomotopyCat)
scope lines above:
```
set_option backward.isDefEq.respectTransparency false in
set_option backward.privateInPublic true in
namespace Truncated
set_option backward.privateInPublic true in
set_option backward.privateInPublic.warn false in
set_option backward.privateInPublic true in
set_option backward.privateInPublic.warn false in
set_option backward.privateInPublic true in
set_option backward.privateInPublic.warn false in
end Truncated
namespace OneTruncation₂
variable (V : SSet.Truncated.{u} 2)
end OneTruncation₂
namespace Truncated
variable (V W : SSet.Truncated.{u} 2)
namespace HomotopyCategory
variable {V}
set_option backward.isDefEq.respectTransparency.types false in
variable (V) in
open MorphismProperty in
section
variable {D : Type*} [Category* D]
section
variable (obj : V _⦋0⦌₂ → D) (map : ∀ {x y : V _⦋0⦌₂}, Edge x y → (obj x ⟶ obj y))
set_option backward.isDefEq.respectTransparency.types false in
```
source header:
```lean
lemma lift_obj_mk (x : V _⦋0⦌₂) : (lift obj map map_id map_comp).obj (mk x) = obj x
```
render:
```lean
{x₀ : SSet.Truncated 2} {x₁ : Type u_1}
  [CategoryTheory.Category x₁]
  (x₂ :
    CategoryTheory.Functor.obj x₀
        (Opposite.op { obj := { len := 0 }, property := SSet.OneTruncation₂._proof_1 }) →
      x₁)
  (x₃ :
    {x₄ x₅ :
        CategoryTheory.Functor.obj x₀
          (Opposite.op { obj := { len := 0 }, property := SSet.OneTruncation₂._proof_1 })} →
      SSet.Truncated.Edge x₄ x₅ → (x₂ x₄ ⟶ x₂ x₅))
  (h₀ :
    ∀
      (x₆ :
        CategoryTheory.Functor.obj x₀
          (Opposite.op { obj := { len := 0 }, property := SSet.OneTruncation₂._proof_1 })),
      x₃ (SSet.Truncated.Edge.id x₆) = CategoryTheory.CategoryStruct.id (x₂ x₆))
  (h₁ :
    ∀
      {x₇ x₈ x₉ :
        CategoryTheory.Functor.obj x₀
          (Opposite.op { obj := { len := 0 }, property := SSet.OneTruncation₂._proof_1 })}
      {x₁₀ : SSet.Truncated.Edge x₇ x₈} {x₁₁ : SSet.Truncated.Edge x₈ x₉}
      {x₁₂ : SSet.Truncated.Edge x₇ x₉} (x₁₃ : SSet.Truncated.Edge.CompStruct x₁₀ x₁₁ x₁₂),
      CategoryTheory.CategoryStruct.comp (x₃ x₁₀) (x₃ x₁₁) = x₃ x₁₂)
  (x₁₄ :
    CategoryTheory.Functor.obj x₀
      (Opposite.op { obj := { len := 0 }, property := SSet.OneTruncation₂._proof_1 })) :
  CategoryTheory.Functor.obj
      (SSet.Truncated.HomotopyCategory.lift x₂
        (fun
            {x₁₅ x₁₆ :
              CategoryTheory.Functor.obj x₀
                (Opposite.op { obj := { len := 0 }, property := SSet.OneTruncation₂._proof_1 })} ↦
          x₃)
        h₀
        fun
          {x₁₇ x₁₈ x₁₉ :
            CategoryTheory.Functor.obj x₀
              (Opposite.op { obj := { len := 0 }, property := SSet.OneTruncation₂._proof_1 })}
          {x₂₀ : SSet.Truncated.Edge x₁₇ x₁₈} {x₂₁ : SSet.Truncated.Edge x₁₈ x₁₉}
          {x₂₂ : SSet.Truncated.Edge x₁₇ x₁₉} ↦
        h₁)
      (SSet.Truncated.HomotopyCategory.mk x₁₄) =
    x₂ x₁₄
```


## [20] U c=462164 `SchwartzMap.integral_fourier_smul_eq` L0 alpha (Mathlib.Analysis.Distribution.SchwartzSpace.Fourier)
scope lines above:
```
open Real MeasureTheory MeasureTheory.Measure
open scoped FourierTransform ComplexInnerProductSpace
noncomputable section
namespace SchwartzMap
variable
section definition
variable [CompleteSpace E]
end definition
section eval
variable {𝕜' : Type*} [NormedField 𝕜']
variable (𝕜') in
end eval
section deriv
set_option backward.isDefEq.respectTransparency false in
open LineDeriv
set_option backward.isDefEq.respectTransparency false in
set_option backward.isDefEq.respectTransparency false in
end deriv
section fubini
variable
variable [CompleteSpace E] [CompleteSpace F]
```
source header:
```lean
theorem integral_fourier_smul_eq (f : 𝓢(V, ℂ)) (g : 𝓢(V, F)) :
    ∫ ξ, 𝓕 f ξ • g ξ = ∫ x, f x • 𝓕 g x
```
render:
```lean
{x₀ : Type u_3} [NormedAddCommGroup x₀]
  [InnerProductSpace ℝ x₀] [FiniteDimensional ℝ x₀] [MeasurableSpace x₀] [BorelSpace x₀]
  {x₁ : Type u_4} [NormedAddCommGroup x₁] [NormedSpace ℂ x₁] [CompleteSpace x₁]
  (x₂ : SchwartzMap x₀ ℂ) (x₃ : SchwartzMap x₀ x₁) :
  ∫ (x₄ : x₀), (𝓕 x₂) x₄ • x₃ x₄ = ∫ (x₅ : x₀), x₂ x₅ • (𝓕 x₃) x₅
```


## [21] U c=465884 `Set.Finite.of_preimage` L0 alpha (Mathlib.Data.Set.Finite.Basic)
scope lines above:
```
open Set Function
open scoped symmDiff
universe u v w x
variable {α : Type u} {β : Type v} {ι : Sort w} {γ : Type x}
namespace Set
namespace Finite
variable {s t : Set α} {a : α} (hs : s.Finite) {ht : t.Finite}
variable {hs}
open scoped symmDiff in
end Finite
section FintypeInstances
set_option backward.isDefEq.respectTransparency false in
end FintypeInstances
end Set
namespace Finset
end Finset
namespace Multiset
end Multiset
namespace Finite.Set
end Finite.Set
namespace Set
section SetFiniteConstructors
variable {s t u : Set α} {a : α}
section preimage
variable {f : α → β} {s : Set β}
```
source header:
```lean
theorem Finite.of_preimage (h : (f ⁻¹' s).Finite) (hf : Surjective f) : s.Finite
```
render:
```lean
{x₀ : Type u} {x₁ : Type v} {x₂ : x₀ → x₁} {x₃ : Set x₁}
  (h₀ : Set.Finite (x₂ ⁻¹' x₃)) (h₁ : Function.Surjective x₂) : Set.Finite x₃
```


## [22] U c=469500 `Set.image2_inter_left` L0 alpha (Mathlib.Data.Set.NAry)
scope lines above:
```
open Function
namespace Set
variable {α α' β β' γ γ' δ δ' ε ε' ζ ζ' ν : Type*} {f f' : α → β → γ}
variable {s s' : Set α} {t t' : Set β} {u : Set γ} {v : Set δ} {a : α} {b : β}
variable (f)
set_option backward.isDefEq.respectTransparency false in
variable {f}
```
source header:
```lean
lemma image2_inter_left (hf : Injective2 f) :
    image2 f (s ∩ s') t = image2 f s t ∩ image2 f s' t
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_3} {x₂ : Type u_5}
  {x₃ : x₀ → x₁ → x₂} {x₄ x₅ : Set x₀} {x₆ : Set x₁} (h₀ : Function.Injective2 x₃) :
  Set.image2 x₃ (x₄ ∩ x₅) x₆ = Set.image2 x₃ x₄ x₆ ∩ Set.image2 x₃ x₅ x₆
```


## [23] U c=525687 `Subgroup.lowerCentralSeries_succ_eq_bot` L0 alpha (Mathlib.GroupTheory.Nilpotent)
scope lines above:
```
end Subgroup
namespace Group
variable (G) in
variable (G) in
variable (G) in
end Group
open Group
namespace Subgroup
variable (G)
variable {G}
variable (S : Subgroup G)
end Subgroup
section Classical
variable (G) in
open scoped Classical in
variable [hG : IsNilpotent G]
open scoped Classical in
namespace Subgroup
open scoped Classical in
open scoped Classical in
open scoped Classical in
omit [IsNilpotent G] in
end Subgroup
end Classical
namespace Subgroup
```
source header:
```lean
theorem lowerCentralSeries_succ_eq_bot (S : Subgroup G) {n : ℕ}
    (h : S.lowerCentralSeries n ≤ center G) :
    S.lowerCentralSeries (n + 1) = ⊥
```
render:
```lean
{x₀ : Type u_1} [Group x₀] (x₁ : Subgroup x₀) {x₂ : ℕ}
  (h₀ : Subgroup.lowerCentralSeries x₁ x₂ ≤ Subgroup.center x₀) :
  Subgroup.lowerCentralSeries x₁ (x₂ + 1) = ⊥
```


## [24] U c=565969 `WithBot.le_of_forall_lt_iff_le` L0 alpha (Mathlib.Order.WithBot)
scope lines above:
```
end Equiv
section LE
variable [LE α]
end LE
section LT
variable [LT α]
end LT
namespace WithBot
variable {a b : α}
section LE
variable [LE α] {x y : WithBot α}
end LE
section LT
variable [LT α] {x y : WithBot α}
end LT
section Preorder
variable [Preorder α] [Preorder β] {x y : WithBot α}
end Preorder
section PartialOrder
variable [PartialOrder α] {x y : WithBot α} {a b : α}
variable [NoBotOrder α]
end PartialOrder
section LinearOrder
variable [LinearOrder α] {x y : WithBot α}
variable [DenselyOrdered α] [NoMinOrder α]
```
source header:
```lean
lemma le_of_forall_lt_iff_le : (∀ z : α, x < z → y ≤ z) ↔ y ≤ x
```
render:
```lean
{x₀ : Type u_1} [LinearOrder x₀] {x₁ x₂ : WithBot x₀}
  [DenselyOrdered x₀] [NoMinOrder x₀] : (∀ (x₃ : x₀), x₁ < ↑x₃ → x₂ ≤ ↑x₃) ↔ x₂ ≤ x₁
```


## [25] U c=631510 `WithLp.edist_proj_le_edist_aux` L0 alpha (Mathlib.Analysis.Normed.Lp.ProdLp)
scope lines above:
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


## [26] U c=713132 `dualTensorHom_bijective_of_finite_left_projective_right` L0 alpha (Mathlib.LinearAlgebra.Contraction)
scope lines above:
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
set_option backward.isDefEq.respectTransparency false in
set_option backward.isDefEq.respectTransparency false in
section
variable (h : 1 ∈ (dualTensorHom R M M).range)
include h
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


## [27] U c=739059 `one_lt_zpow` L0 alpha (Mathlib.Algebra.Order.Monoid.Unbundled.Pow)
scope lines above:
```
end Preorder
section SemilatticeSup
variable [SemilatticeSup M] [MulLeftMono M] [MulRightMono M] {a b : M} {n : ℕ}
end SemilatticeSup
section SemilatticeInf
variable [SemilatticeInf M] [MulLeftMono M] [MulRightMono M] {a b : M} {n : ℕ}
end SemilatticeInf
section LinearOrder
variable [LinearOrder M]
section CovariantLE
variable [MulLeftMono M]
end CovariantLE
section CovariantLT
variable [MulLeftStrictMono M] {a : M} {m n : ℕ}
end CovariantLT
section CovariantLESwap
variable [MulLeftMono M] [MulRightMono M]
end CovariantLESwap
section CovariantLTSwap
variable [MulLeftStrictMono M] [MulRightStrictMono M]
end CovariantLTSwap
end LinearOrder
end Monoid
section DivInvMonoid
variable [DivInvMonoid G] [Preorder G] [MulLeftMono G]
```
source header:
```lean
lemma one_lt_zpow {x : G} (hx : 1 < x) {n : ℤ} (hn : 0 < n) : 1 < x ^ n
```
render:
```lean
{x₀ : Type u_2} [DivInvMonoid x₀] [Preorder x₀] [MulLeftMono x₀] {x₁ : x₀}
  (h₀ : 1 < x₁) {x₂ : ℤ} (h₁ : 0 < x₂) : 1 < x₁ ^ x₂
```


## [28] U c=70634 `CategoryTheory.Equivalence.precoherent_isSheaf_iff` L1 alpha (Mathlib.CategoryTheory.Sites.Coherent.Equivalence)
scope lines above:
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


## [29] U c=151551 `ContDiffMapSupportedIn.toBoundedContinuousFunctionCLM_eq_of_scalars` L1 alpha (Mathlib.Analysis.Distribution.ContDiffMapSupportedIn)
scope lines above:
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


## [30] U c=163929 `DFinsupp.coe_strictMono` L1 alpha_norm (Mathlib.Data.DFinsupp.Order)
scope lines above:
```
open Finset
variable {ι : Type*} {α : ι → Type*}
namespace DFinsupp
section Zero
variable [∀ i, Zero (α i)]
section LE
variable [∀ i, LE (α i)] {f g : Π₀ i, α i}
end LE
section Preorder
variable [∀ i, Preorder (α i)] {f g : Π₀ i, α i} {i : ι} {a b : α i}
```
source header:
```lean
lemma coe_strictMono : Monotone ((⇑) : (Π₀ i, α i) → ∀ i, α i)
```
render:
```lean
{x₀ : Type u_1} {x₁ : x₀ → Type u_2} [(x₂ : x₀) → Zero (x₁ x₂)]
  [(x₃ : x₀) → Preorder (x₁ x₃)] :
  Monotone (α := Π₀ (x_scmdb0 : x₀), x₁ x_scmdb0) (DFunLike.coe (β := x₁))
```


## [31] U c=449873 `Rep.coinvariantsShortComplex_shortExact` L1 alpha_norm (Mathlib.RepresentationTheory.Coinvariants)
scope lines above:
```
variable {ρ τ}
end Coinvariants
section
open Coinvariants
variable {k G V : Type*} [CommRing k] [Group G] [AddCommGroup V] [Module k V]
variable (ρ : Representation k G V) (S : Subgroup G) [S.Normal]
end
section Finsupp
open Finsupp Coinvariants
variable {k G V : Type*} [CommRing k] [Group G] [AddCommGroup V] [Module k V]
variable {ρ α}
variable (ρ α) in
variable (ρ α) in
end Finsupp
section TensorProduct
open Coinvariants Finsupp
variable {k G V W : Type*} [CommRing k] [Group G] [AddCommGroup V] [Module k V]
end TensorProduct
end Representation
namespace Rep
open CategoryTheory Representation
variable {k : Type u} {G : Type v} [CommRing k]
noncomputable section
variable [Group G] (A : Rep.{w} k G) (S : Subgroup G) [S.Normal]
set_option backward.isDefEq.respectTransparency.types false in
```
source header:
```lean
lemma coinvariantsShortComplex_shortExact : (coinvariantsShortComplex.{w} A S).ShortExact
```
render:
```lean
{x₀ : Type u} {x₁ : Type v} [CommRing x₀]
  [Group x₁] (x₂ : Rep.{w, u, v} x₀ x₁) (x₃ : Subgroup x₁) [Subgroup.Normal x₃] :
  CategoryTheory.ShortComplex.ShortExact (Rep.coinvariantsShortComplex x₂ x₃)
```


## [32] U c=708850 `comap_coe_Ioo_nhdsLT` L1 defeq_inst (Mathlib.Topology.Order.AtTopBotIxx)
scope lines above:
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


## [33] U c=728127 `isClosedMap_snd_of_compactSpace` L1 alpha_norm (Mathlib.Topology.Maps.Proper.Basic)
scope lines above:
```
open Filter Topology Function Set
open Prod (fst snd)
variable {X Y Z W ι : Type*} [TopologicalSpace X] [TopologicalSpace Y] [TopologicalSpace Z]
```
source header:
```lean
theorem isClosedMap_snd_of_compactSpace [CompactSpace X] :
    IsClosedMap (Prod.snd : X × Y → Y)
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [TopologicalSpace x₀]
  [TopologicalSpace x₁] [CompactSpace x₀] : IsClosedMap (X := x₀ × x₁) Prod.snd
```


## [34] U c=636291 `CategoryTheory.Grothendieck.final_map_small` L2 alpha (Mathlib.CategoryTheory.Limits.Final)
scope lines above:
```
end
end Functor
section Filtered
open CategoryTheory.Functor
variable {C : Type u₁} [Category.{v₁} C]
variable {D : Type u₂} [Category.{v₂} D]
set_option backward.isDefEq.respectTransparency false in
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
set_option backward.isDefEq.respectTransparency false in
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
open Limits
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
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


## [35] U c=732133 `locallyConvexSpace_iff_exists_convex_subset_zero` L2 alpha (Mathlib.Topology.Algebra.Module.LocallyConvex)
scope lines above:
```
open TopologicalSpace Filter Set
open Topology Pointwise
section Semimodule
variable (𝕜 E : Type*) [Semiring 𝕜] [PartialOrder 𝕜]
end Semimodule
section Module
variable (𝕜 E : Type*) [Semiring 𝕜] [PartialOrder 𝕜]
```
source header:
```lean
theorem locallyConvexSpace_iff_exists_convex_subset_zero :
    LocallyConvexSpace 𝕜 E ↔ ∀ U ∈ (𝓝 0 : Filter E), ∃ S ∈ (𝓝 0 : Filter E), Convex 𝕜 S ∧ S ⊆ U
```
render:
```lean
(x₀ : Type u_1) (x₁ : Type u_2)
  [Semiring.{u_1} x₀] [PartialOrder.{u_1} x₀] [AddCommGroup.{u_2} x₁] [Module.{u_1, u_2} x₀ x₁]
  [TopologicalSpace.{u_2} x₁] [IsTopologicalAddGroup.{u_2} x₁] :
  LocallyConvexSpace.{u_1, u_2} x₀ x₁ ↔
    ∀ (x₂ : Set.{u_2} x₁),
      Membership.mem.{u_2, u_2} (nhds.{u_2} 0) x₂ →
        ∃ (x₃ : Set.{u_2} x₁),
          Membership.mem.{u_2, u_2} (nhds.{u_2} 0) x₃ ∧ Convex.{u_1, u_2} x₀ x₃ ∧ x₃ ⊆ x₂
```


## [36] U c=36970 `AlgebraicTopology.DoldKan.QInfty_f_0` L3 alpha (Mathlib.AlgebraicTopology.DoldKan.PInfty)
scope lines above:
```
open CategoryTheory CategoryTheory.Category CategoryTheory.Preadditive
namespace AlgebraicTopology
namespace DoldKan
variable {C : Type*} [Category* C] [Preadditive C] {X : SimplicialObject C}
```
source header:
```lean
theorem QInfty_f_0 : (QInfty.f 0 : X _⦋0⦌ ⟶ X _⦋0⦌) = 0
```
render:
```lean
{x₀ : Type u_1}
  [CategoryTheory.Category.{v_1, u_1} x₀] [CategoryTheory.Preadditive.{v_1, u_1} x₀]
  {x₁ : CategoryTheory.SimplicialObject.{v_1, u_1} x₀} :
  Eq.{v_1 + 1}
    (HomologicalComplex.Hom.f.{v_1, u_1, 0} AlgebraicTopology.DoldKan.QInfty.{v_1, u_1} (0 : ℕ))
    (0 :
      Quiver.Hom.{v_1, u_1}
        (HomologicalComplex.X.{v_1, u_1, 0}
          (AlgebraicTopology.AlternatingFaceMapComplex.obj.{v_1, u_1} x₁) (0 : ℕ))
        (HomologicalComplex.X.{v_1, u_1, 0}
          (AlgebraicTopology.AlternatingFaceMapComplex.obj.{v_1, u_1} x₁) (0 : ℕ)))
```


## [37] U c=49663 `BooleanSubalgebra.coe_top` L3 defeq_inst (Mathlib.Order.BooleanSubalgebra)
scope lines above:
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


## [38] U c=314224 `LinearEquiv.range_comp` L3 alpha (Mathlib.Algebra.Module.Submodule.Equiv)
scope lines above:
```
open Function
variable {R : Type*} {R₁ : Type*} {R₂ : Type*} {R₃ : Type*}
variable {M : Type*} {M₁ : Type*} {M₂ : Type*} {M₃ : Type*}
variable {N : Type*}
namespace LinearEquiv
section AddCommMonoid
section
variable [Semiring R] [Semiring R₂] [Semiring R₃]
variable [AddCommMonoid M] [AddCommMonoid M₂] [AddCommMonoid M₃]
variable {module_M : Module R M} {module_M₂ : Module R₂ M₂} {module_M₃ : Module R₃ M₃}
variable {σ₁₂ : R →+* R₂} {σ₂₁ : R₂ →+* R}
variable {σ₂₃ : R₂ →+* R₃} {σ₁₃ : R →+* R₃} [RingHomCompTriple σ₁₂ σ₂₃ σ₁₃]
variable {σ₃₂ : R₃ →+* R₂}
variable {re₁₂ : RingHomInvPair σ₁₂ σ₂₁} {re₂₁ : RingHomInvPair σ₂₁ σ₁₂}
variable {re₂₃ : RingHomInvPair σ₂₃ σ₃₂} {re₃₂ : RingHomInvPair σ₃₂ σ₂₃}
variable (f : M →ₛₗ[σ₁₂] M₂) (g : M₂ →ₛₗ[σ₂₁] M) (e : M ≃ₛₗ[σ₁₂] M₂) (h : M₂ →ₛₗ[σ₂₃] M₃)
variable (p q : Submodule R M)
variable {p q}
variable (p)
```
source header:
```lean
theorem range_comp [RingHomSurjective σ₂₃] [RingHomSurjective σ₁₃] :
    LinearMap.range (h.comp (e : M →ₛₗ[σ₁₂] M₂) : M →ₛₗ[σ₁₃] M₃) = LinearMap.range h
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_3}
  {x₂ : Type u_4} {x₃ : Type u_5} {x₄ : Type u_7} {x₅ : Type u_8} [Semiring.{u_1} x₀]
  [Semiring.{u_3} x₁] [Semiring.{u_4} x₂] [AddCommMonoid.{u_5} x₃] [AddCommMonoid.{u_7} x₄]
  [AddCommMonoid.{u_8} x₅] {x₆ : Module.{u_1, u_5} x₀ x₃} {x₇ : Module.{u_3, u_7} x₁ x₄}
  {x₈ : Module.{u_4, u_8} x₂ x₅} {x₉ : RingHom.{u_1, u_3} x₀ x₁} {x₁₀ : RingHom.{u_3, u_1} x₁ x₀}
  {x₁₁ : RingHom.{u_3, u_4} x₁ x₂} {x₁₂ : RingHom.{u_1, u_4} x₀ x₂}
  [RingHomCompTriple.{u_1, u_3, u_4} x₉ x₁₁ x₁₂] {h₀ : RingHomInvPair.{u_1, u_3} x₉ x₁₀}
  {h₁ : RingHomInvPair.{u_3, u_1} x₁₀ x₉} (x₁₃ : LinearEquiv.{u_1, u_3, u_5, u_7} x₉ x₃ x₄)
  (x₁₄ : LinearMap.{u_3, u_4, u_7, u_8} x₁₁ x₄ x₅) [RingHomSurjective.{u_3, u_4} x₁₁]
  [RingHomSurjective.{u_1, u_4} x₁₂] :
  Eq.{u_8 + 1}
    (LinearMap.range.{u_1, u_4, u_5, u_8}
      (LinearMap.comp.{u_1, u_3, u_4, u_5, u_7, u_8} x₁₄
        (↑x₁₃ : LinearMap.{u_1, u_3, u_5, u_7} x₉ x₃ x₄)))
    (LinearMap.range.{u_3, u_4, u_7, u_8} x₁₄)
```


## [39] U c=353867 `MeasureTheory.Lp.mem_Lp_of_ae_bound` L3 alpha (Mathlib.MeasureTheory.Function.LpSpace.Basic)
scope lines above:
```
noncomputable section
open MeasureTheory Filter
open scoped NNReal ENNReal
variable {α 𝕜 𝕜' E F : Type*} {m : MeasurableSpace α} {p : ℝ≥0∞} {μ : Measure α}
namespace MeasureTheory
scoped notation:25 α' " →₁[" μ "] " E => MeasureTheory.Lp (α := α') E 1 μ
scoped notation:25 α' " →₂[" μ "] " E => MeasureTheory.Lp (α := α') E 2 μ
namespace MemLp
set_option backward.isDefEq.respectTransparency.types false in
set_option backward.isDefEq.respectTransparency.types false in
end MemLp
namespace Lp
variable (E p μ)
variable {E p μ}
```
source header:
```lean
theorem mem_Lp_of_ae_bound [IsFiniteMeasure μ] {f : α →ₘ[μ] E} (C : ℝ) (hfC : ∀ᵐ x ∂μ, ‖f x‖ ≤ C) :
    f ∈ Lp E p μ
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_4}
  {x₂ : MeasurableSpace.{u_1} x₀} {x₃ : ℝ≥0∞} {x₄ : MeasureTheory.Measure.{u_1} x₀}
  [NormedAddCommGroup.{u_4} x₁] [MeasureTheory.IsFiniteMeasure.{u_1} x₄]
  {x₅ : MeasureTheory.AEEqFun.{u_1, u_4} x₀ x₁ x₄} (x₆ : ℝ)
  (h₀ : ∀ᵐ (x₇ : x₀) ∂x₄, LE.le.{0} (Norm.norm.{u_4} ((↑x₅ : x₀ → x₁) x₇)) x₆) :
  Membership.mem.{max u_1 u_4, max u_1 u_4} (γ :=
    AddSubgroup.{max u_4 u_1} (MeasureTheory.AEEqFun.{u_1, u_4} x₀ x₁ x₄))
    (MeasureTheory.Lp.{u_4, u_1} x₁ x₃ x₄) x₅
```


## [40] S c=29909 `AlgebraicGeometry.LocallyRingedSpace.IsOpenImmersion.of_stalk_iso` L1 defeq_inst (Mathlib.Geometry.RingedSpace.OpenImmersion)
scope lines above:
```
set_option backward.isDefEq.respectTransparency.types false in
set_option backward.isDefEq.respectTransparency.types false in
end
section Prod
variable [HasLimits C] {ι : Type v} (F : Discrete ι ⥤ SheafedSpace.{_, v, v} C) [HasColimit F]
set_option backward.isDefEq.respectTransparency false in
set_option backward.isDefEq.respectTransparency false in
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
set_option backward.defeqAttrib.useBackward true in
end Prod
end SheafedSpace.IsOpenImmersion
namespace LocallyRingedSpace.IsOpenImmersion
noncomputable section Pullback
variable {X Y Z : LocallyRingedSpace} (f : X ⟶ Z) (g : Y ⟶ Z)
variable [H : LocallyRingedSpace.IsOpenImmersion f]
set_option backward.isDefEq.respectTransparency false in
set_option backward.isDefEq.respectTransparency false in
set_option backward.isDefEq.respectTransparency false in
set_option backward.isDefEq.respectTransparency false in
set_option backward.isDefEq.respectTransparency.types false in
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
end Pullback
section OfStalkIso
```
source header:
```lean
theorem of_stalk_iso {X Y : LocallyRingedSpace} (f : X ⟶ Y) (hf : IsOpenEmbedding f.base)
    [stalk_iso : ∀ x : X.1, IsIso (f.stalkMap x)] :
    LocallyRingedSpace.IsOpenImmersion f
```
render:
```lean
{x₀ x₁ : AlgebraicGeometry.LocallyRingedSpace.{u_1}} (x₂ : x₀ ⟶ x₁)
  (h₀ :
    Topology.IsOpenEmbedding (X :=
      ↑↑(AlgebraicGeometry.SheafedSpace.toPresheafedSpace
            (AlgebraicGeometry.LocallyRingedSpace.toSheafedSpace x₀)))
      (Y :=
      ↑↑(AlgebraicGeometry.SheafedSpace.toPresheafedSpace
            (AlgebraicGeometry.LocallyRingedSpace.toSheafedSpace x₁)))
      ⇑(CategoryTheory.ConcreteCategory.hom (FC := fun (x_scmdb0 x_scmdb1 : TopCat.{u_1}) ↦
          C(↑x_scmdb0, ↑x_scmdb1)) (CC := TopCat.carrier)
          (AlgebraicGeometry.PresheafedSpace.Hom.base
            (AlgebraicGeometry.LocallyRingedSpace.Hom.toHom x₂))))
  [h₁ :
    ∀
      (x₃ :
        ↑↑(AlgebraicGeometry.SheafedSpace.toPresheafedSpace
              (AlgebraicGeometry.LocallyRingedSpace.toSheafedSpace x₀))),
      CategoryTheory.IsIso (AlgebraicGeometry.LocallyRingedSpace.Hom.stalkMap x₂ x₃)] :
  AlgebraicGeometry.LocallyRingedSpace.IsOpenImmersion x₂
```


## [41] S c=111679 `CategoryTheory.ParametrizedAdjunction.whiskerLeft_map_counit` L1 alpha_norm (Mathlib.CategoryTheory.Adjunction.Parametrized)
scope lines above:
```
universe v₁ v₂ v₃ u₁ u₂ u₃
namespace CategoryTheory
open Opposite CategoryTheory.Functor
variable {C₁ : Type u₁} {C₂ : Type u₂} {C₃ : Type u₃}
namespace ParametrizedAdjunction
variable {F G}
set_option backward.defeqAttrib.useBackward true in
variable (adj₂ : F ⊣₂ G)
set_option backward.defeqAttrib.useBackward true in
```
source header:
```lean
lemma whiskerLeft_map_counit {X₁ Y₁ : C₁} (f : X₁ ⟶ Y₁) :
    whiskerLeft _ (F.map f) ≫ (adj₂.adj Y₁).counit =
      whiskerRight (G.map f.op) _ ≫ (adj₂.adj X₁).counit
```
render:
```lean
{x₀ : Type u₁}
  {x₁ : Type u₂} {x₂ : Type u₃} [CategoryTheory.Category.{v₁, u₁} x₀]
  [CategoryTheory.Category.{v₂, u₂} x₁] [CategoryTheory.Category.{v₃, u₃} x₂]
  {x₃ : CategoryTheory.Functor x₀ (CategoryTheory.Functor.{v₂, v₃, u₂, u₃} x₁ x₂)}
  {x₄ : CategoryTheory.Functor x₀ᵒᵖ (CategoryTheory.Functor.{v₃, v₂, u₃, u₂} x₂ x₁)} (x₅ : x₃ ⊣₂ x₄)
  {x₆ x₇ : x₀} (x₈ : x₆ ⟶ x₇) :
  CategoryTheory.CategoryStruct.comp
      (CategoryTheory.Functor.whiskerLeft (CategoryTheory.Functor.obj x₄ (Opposite.op x₇))
        (CategoryTheory.Functor.map x₃ x₈))
      (CategoryTheory.Adjunction.counit (CategoryTheory.ParametrizedAdjunction.adj x₅ x₇)) =
    CategoryTheory.CategoryStruct.comp
      (CategoryTheory.Functor.whiskerRight (CategoryTheory.Functor.map x₄ (Quiver.Hom.op x₈))
        (CategoryTheory.Functor.obj x₃ x₆))
      (CategoryTheory.Adjunction.counit (CategoryTheory.ParametrizedAdjunction.adj x₅ x₆))
```


## [42] S c=179147 `Equiv.smulCommClass` L1 alpha (Mathlib.Algebra.Group.Action.TransferInstance)
scope lines above:
```
namespace Equiv
variable {M N O α β : Type*}
variable (M) [Monoid M] in
```
source header:
```lean
protected lemma smulCommClass (e : α ≃ β) [SMulCommClass M N β] :
    letI := e.smul M
    letI := e.smul N
    SMulCommClass M N α
```
render:
```lean
(x₀ : Type u_1) (x₁ : Type u_2) {x₂ : Type u_4}
  {x₃ : Type u_5} [SMul x₀ x₃] [SMul x₁ x₃] (x₄ : x₂ ≃ x₃) [SMulCommClass x₀ x₁ x₃] :
  @SMulCommClass x₀ x₁ x₂ (Equiv.smul x₀ x₄) (Equiv.smul x₁ x₄)
```


## [43] S c=198531 `Finset.univ_of_card_le_two` L1 alpha (Mathlib.RingTheory.Fintype)
scope lines above:
```
open Finset ZMod
section Ring
variable {R : Type*} [Ring R] [Fintype R] [DecidableEq R]
```
source header:
```lean
lemma Finset.univ_of_card_le_two (h : Fintype.card R ≤ 2) :
    (univ : Finset R) = {0, 1}
```
render:
```lean
{x₀ : Type u_1} [Ring x₀] [Fintype x₀] [DecidableEq x₀]
  (h₀ : Fintype.card x₀ ≤ 2) : Eq (α := Finset x₀) Finset.univ {0, 1}
```


## [44] S c=312643 `LieSubmodule.mem_top` L1 alpha (Mathlib.Algebra.Lie.Submodule)
scope lines above:
```
section LieSubmodule
variable (R : Type u) (L : Type v) (M : Type w)
variable [CommRing R] [LieRing L] [AddCommGroup M] [Module R M]
variable [LieRingModule L M]
namespace LieSubmodule
variable {R L M}
variable (N N' : LieSubmodule R L M)
variable [LieAlgebra R L]
variable [LieModule R L M]
end LieSubmodule
variable {R M}
namespace LieSubalgebra
variable {L}
variable [LieAlgebra R L]
variable (K : LieSubalgebra R L)
variable {K}
end LieSubalgebra
end LieSubmodule
namespace LieSubmodule
variable {R : Type u} {L : Type v} {M : Type w}
variable [CommRing R] [LieRing L] [AddCommGroup M] [Module R M]
variable [LieRingModule L M]
variable (N N' : LieSubmodule R L M)
section LatticeStructure
open Set
```
source header:
```lean
theorem mem_top (x : M) : x ∈ (⊤ : LieSubmodule R L M)
```
render:
```lean
{x₀ : Type u} {x₁ : Type v} {x₂ : Type w} [CommRing x₀] [LieRing x₁]
  [AddCommGroup x₂] [Module x₀ x₂] [LieRingModule x₁ x₂] (x₃ : x₂) :
  Membership.mem (γ := LieSubmodule x₀ x₁ x₂) ⊤ x₃
```


## [45] S c=556781 `Units.isEmbedding_val` L1 alpha (Mathlib.Topology.Algebra.Group.Basic)
scope lines above:
```
variable [TopologicalSpace G] [Div G] [ContinuousDiv G]
end ContinuousDiv
section DivInvTopologicalGroup
variable [Group G] [TopologicalSpace G] [IsTopologicalGroup G]
variable [TopologicalSpace H] [CommGroup H] [IsTopologicalGroup H]
end DivInvTopologicalGroup
section FilterMul
section
variable (G) [TopologicalSpace G] [Group G] [ContinuousMul G]
end
section
variable [TopologicalSpace G] [Group G] [IsTopologicalGroup G]
variable (S : Subgroup G) [Subgroup.Normal S] [IsClosed (S : Set G)]
end
section
variable [TopologicalSpace G] [MulOneClass G] [ContinuousMul G]
open MulOpposite
end
section
variable [TopologicalSpace G] [Group G] [IsTopologicalGroup G]
end
section
variable [TopologicalSpace G] [Group G] [IsTopologicalGroup G]
end
end FilterMul
```
source header:
```lean
@[to_additive] theorem Units.isEmbedding_val [Group G] [TopologicalSpace G] [ContinuousInv G] :
    IsEmbedding (val : Gˣ → G)
```
render:
```lean
{x₀ : Type w} [Group x₀] [TopologicalSpace x₀] [ContinuousInv x₀] :
  Topology.IsEmbedding.{w, w} (X := x₀ˣ) Units.val
```


## [46] S c=90544 `CategoryTheory.Limits.HasLimits.has_limits_of_shape` L2 alpha (Mathlib.CategoryTheory.Limits.HasLimits)
scope lines above:
```
noncomputable section
open CategoryTheory CategoryTheory.Category CategoryTheory.Functor Opposite
namespace CategoryTheory.Limits
universe v₁ u₁ v₂ u₂ v₃ u₃ v v' v'' u u' u''
variable {J : Type u₁} [Category.{v₁} J] {K : Type u₂} [Category.{v₂} K]
variable {C : Type u} [Category.{v} C]
variable {F : J ⥤ C}
section Limit
variable (J C)
```
source header:
```lean
theorem HasLimits.has_limits_of_shape {C : Type u} [Category.{v} C] [HasLimits C] (J : Type v)
    [Category.{v} J] : HasLimitsOfShape J C
```
render:
```lean
{x₀ : Type u}
  [CategoryTheory.Category.{v, u} x₀] [CategoryTheory.Limits.HasLimits.{v, u} x₀] (x₁ : Type v)
  [CategoryTheory.Category.{v, v} x₁] : CategoryTheory.Limits.HasLimitsOfShape.{v, v, v, u} x₁ x₀
```


## [47] S c=244338 `IsDedekindDomain.idealFactorsFunOfQuotHom_comp` L2 defeq_inst (Mathlib.RingTheory.DedekindDomain.Ideal.Lemmas)
scope lines above:
```
end IsDedekindDomain
section IsDedekindDomain
variable {T : Type*} [CommRing T] [IsDedekindDomain T] {I J : Ideal T}
open Multiset UniqueFactorizationMonoid
namespace Ideal
end Ideal
end IsDedekindDomain
namespace IsDedekindDomain
variable [IsDedekindDomain R]
variable (v : HeightOneSpectrum R) {R}
namespace HeightOneSpectrum
omit [IsDedekindDomain R] in
variable (R)
section RingEquiv
variable {R} {S : Type*} [CommRing S]
set_option backward.isDefEq.respectTransparency.types false in
end RingEquiv
end HeightOneSpectrum
end IsDedekindDomain
section
open Ideal
variable {R A}
variable [IsDedekindDomain A] {I : Ideal R} {J : Ideal A}
namespace IsDedekindDomain
variable {B : Type*} [CommRing B] [IsDedekindDomain B] {L : Ideal B}
```
source header:
```lean
theorem idealFactorsFunOfQuotHom_comp {f : R ⧸ I →+* A ⧸ J} {g : A ⧸ J →+* B ⧸ L}
    (hf : Function.Surjective f) (hg : Function.Surjective g) :
    (idealFactorsFunOfQuotHom hg).comp (idealFactorsFunOfQuotHom hf) =
      idealFactorsFunOfQuotHom (show Function.Surjective (g.comp f) from hg.comp hf)
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2}
  [CommRing.{u_1} x₀] [CommRing.{u_2} x₁] [IsDedekindDomain.{u_2} x₁] {x₂ : Ideal.{u_1} x₀}
  {x₃ : Ideal.{u_2} x₁} {x₄ : Type u_4} [CommRing.{u_4} x₄] [IsDedekindDomain.{u_4} x₄]
  {x₅ : Ideal.{u_4} x₄}
  {x₆ :
    RingHom.{u_1, u_2} (HasQuotient.Quotient.{u_1, u_1} x₀ x₂)
      (HasQuotient.Quotient.{u_2, u_2} x₁ x₃)}
  {x₇ :
    RingHom.{u_2, u_4} (HasQuotient.Quotient.{u_2, u_2} x₁ x₃)
      (HasQuotient.Quotient.{u_4, u_4} x₄ x₅)}
  (h₀ :
    Function.Surjective.{u_1 + 1, u_2 + 1} (α := HasQuotient.Quotient.{u_1, u_1} x₀ x₂) (β :=
      HasQuotient.Quotient.{u_2, u_2} x₁ x₃) ⇑x₆)
  (h₁ :
    Function.Surjective.{u_2 + 1, u_4 + 1} (α := HasQuotient.Quotient.{u_2, u_2} x₁ x₃) (β :=
      HasQuotient.Quotient.{u_4, u_4} x₄ x₅) ⇑x₇) :
  Eq.{max (u_1 + 1) (u_4 + 1)}
    (OrderHom.comp.{u_1, u_2, u_4} (IsDedekindDomain.idealFactorsFunOfQuotHom.{u_2, u_4} h₁)
      (IsDedekindDomain.idealFactorsFunOfQuotHom.{u_1, u_2} h₀))
    (IsDedekindDomain.idealFactorsFunOfQuotHom.{u_1, u_4} (f := RingHom.comp.{u_1, u_2, u_4} x₇ x₆)
      (have h₂ : Function.Surjective.{u_1 + 1, u_4 + 1} ⇑(RingHom.comp.{u_1, u_2, u_4} x₇ x₆) :=
        Function.Surjective.comp.{u_1 + 1, u_2 + 1, u_4 + 1} h₁ h₀;
      h₂))
```


## [48] S c=321526 `List.Vector.mk_toList` L2 alpha (Mathlib.Data.Vector.Basic)
scope lines above:
```
universe u
variable {α β γ σ φ : Type*} {m n : ℕ}
namespace List.Vector
set_option backward.isDefEq.respectTransparency false in
```
source header:
```lean
theorem mk_toList : ∀ (v : Vector α n) (h), (⟨toList v, h⟩ : Vector α n) = v
```
render:
```lean
{x₀ : Type u_1} {x₁ : ℕ} :
  ∀ (x₂ : List.Vector.{u_1} x₀ x₁)
    (h₀ : Eq.{1} (List.length.{u_1} (List.Vector.toList.{u_1} x₂)) x₁),
    Eq.{u_1 + 1} (Subtype.mk.{u_1 + 1} (List.Vector.toList.{u_1} x₂) h₀) x₂
```


## [49] S c=347293 `Matrix.trace_units_conj` L2 alpha_norm (Mathlib.LinearAlgebra.Matrix.Trace)
scope lines above:
```
open Matrix
namespace Matrix
variable {ι m n p : Type*} {α R S : Type*}
variable [Fintype m] [Fintype n] [Fintype p]
section AddCommMonoid
variable [AddCommMonoid R]
variable (n R)
variable {n R}
variable (n α R)
variable {n α R}
end AddCommMonoid
section AddCommGroup
variable [AddCommGroup R]
end AddCommGroup
section One
variable [DecidableEq n] [AddCommMonoidWithOne R]
end One
section Mul
end Mul
section CommSemiring
variable [DecidableEq m] [CommSemiring R]
```
source header:
```lean
theorem trace_units_conj (M : (Matrix m m R)ˣ) (N : Matrix m m R) :
    trace ((M : Matrix _ _ _) * N * (↑M⁻¹ : Matrix _ _ _)) = trace N
```
render:
```lean
{x₀ : Type u_2} {x₁ : Type u_6} [Fintype.{u_2} x₀]
  [DecidableEq.{u_2 + 1} x₀] [CommSemiring.{u_6} x₁]
  (x₂ : Units.{max u_6 u_2} (Matrix.{u_2, u_2, u_6} x₀ x₀ x₁))
  (x₃ : Matrix.{u_2, u_2, u_6} x₀ x₀ x₁) :
  Eq.{u_6 + 1}
    (Matrix.trace.{u_2, u_6}
      (HMul.hMul.{max u_2 u_6, max u_6 u_2, max u_6 u_2}
        (HMul.hMul.{max u_6 u_2, max u_2 u_6, max u_2 u_6} (↑x₂) x₃) ↑(Inv.inv.{max u_2 u_6} x₂)))
    (Matrix.trace.{u_2, u_6} x₃)
```


## [50] S c=459617 `SSet.Truncated.HomotopyCategory.BinaryProduct.associativity'Iso_hom_app` L2 defeq_inst (Mathlib.AlgebraicTopology.SimplicialSet.HoFunctorMonoidal)
scope lines above:
```
set_option backward.isDefEq.respectTransparency.types false in
variable (X Y)
set_option backward.isDefEq.respectTransparency.types false in
set_option backward.isDefEq.respectTransparency.types false in
set_option backward.isDefEq.respectTransparency.types false in
set_option backward.isDefEq.respectTransparency.types false in
set_option backward.isDefEq.respectTransparency.types false in
variable {X} in
set_option backward.isDefEq.respectTransparency.types false in
variable {Y} in
set_option backward.isDefEq.respectTransparency.types false in
variable {X} in
set_option backward.isDefEq.respectTransparency.types false in
variable {Y} in
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
set_option backward.isDefEq.respectTransparency.types false in
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency.types false in
set_option backward.isDefEq.respectTransparency.types false in
set_option backward.isDefEq.respectTransparency false in
set_option backward.isDefEq.respectTransparency false in
variable (Z)
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
```
source header:
```lean
lemma associativity'Iso_hom_app (xyz) :
    (associativity'Iso X Y Z).hom.app xyz = 𝟙 _
```
render:
```lean
{x₀ x₁ x₂ : SSet.Truncated.{u} 2}
  (x₃ :
    Prod.{u, u} (SSet.Truncated.HomotopyCategory.{u} x₀)
      (Prod.{u, u} (SSet.Truncated.HomotopyCategory.{u} x₁)
        (SSet.Truncated.HomotopyCategory.{u} x₂))) :
  Eq.{u + 1}
    (CategoryTheory.NatTrans.app.{u, u, u, u}
      (CategoryTheory.Iso.hom.{u, u}
        (SSet.Truncated.HomotopyCategory.BinaryProduct.associativity'Iso.{u} x₀ x₁ x₂))
      x₃)
    (CategoryTheory.CategoryStruct.id.{u, u}
      (CategoryTheory.Functor.obj.{u, u, u, u}
        (CategoryTheory.Functor.comp.{u, u, u, u, u, u}
          (CategoryTheory.Equivalence.inverse.{u, u, u, u}
            (CategoryTheory.prod.associativity.{u, u, u, u, u, u}
              (SSet.Truncated.HomotopyCategory.{u} x₀) (SSet.Truncated.HomotopyCategory.{u} x₁)
              (SSet.Truncated.HomotopyCategory.{u} x₂)))
          (CategoryTheory.Functor.comp.{u, u, u, u, u, u}
            (CategoryTheory.Functor.prod.{u, u, u, u, u, u, u, u}
              (SSet.Truncated.HomotopyCategory.BinaryProduct.inverse.{u} x₀ x₁)
              (CategoryTheory.Functor.id.{u, u} (SSet.Truncated.HomotopyCategory.{u} x₂)))
            (CategoryTheory.Functor.comp.{u, u, u, u, u, u}
              (SSet.Truncated.HomotopyCategory.BinaryProduct.inverse.{u}
                (CategoryTheory.MonoidalCategoryStruct.tensorObj.{u, u + 1} (𝒞 :=
                  CategoryTheory.Functor.category.{0, u, 0, u + 1}) x₀ x₁)
                x₂)
              (SSet.Truncated.mapHomotopyCategory.{u}
                (CategoryTheory.Iso.hom.{u, u + 1}
                  (CategoryTheory.MonoidalCategoryStruct.associator.{u, u + 1} x₀ x₁ x₂))))))
        x₃))
```


## [51] S c=742904 `small_type` L2 exact (Mathlib.Logic.Small.Defs)
scope lines above:
```
universe u w v v'
```
source header:
```lean
theorem small_type : Small.{max (u + 1) v} (Type u)
```
render:
```lean
: Small.{max (u + 1) v, u + 1} (Type u)
```


## [52] S c=168526 `DirectSum.decompose_of_mem_ne` L3 alpha (Mathlib.Algebra.DirectSum.Decomposition)
scope lines above:
```
variable {ι R M σ : Type*}
open DirectSum
namespace DirectSum
section AddCommMonoid
variable [DecidableEq ι] [AddCommMonoid M]
variable [SetLike σ M] [AddSubmonoidClass σ M] (ℳ : ι → σ)
variable [Decomposition ℳ]
omit [AddSubmonoidClass σ M] in
```
source header:
```lean
theorem decompose_of_mem_ne {x : M} {i j : ι} (hx : x ∈ ℳ i) (hij : i ≠ j) :
    (decompose ℳ x j : M) = 0
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_3} {x₂ : Type u_4}
  [DecidableEq.{u_1 + 1} x₀] [AddCommMonoid.{u_3} x₁] [SetLike.{u_4, u_3} x₂ x₁]
  [AddSubmonoidClass.{u_4, u_3} x₂ x₁] (x₃ : x₀ → x₂) [DirectSum.Decomposition.{u_1, u_3, u_4} x₃]
  {x₄ : x₁} {x₅ x₆ : x₀} (h₀ : Membership.mem.{u_3, u_4} (x₃ x₅) x₄) (h₁ : Ne.{u_1 + 1} x₅ x₆) :
  Eq.{u_3 + 1}
    (↑((((DirectSum.decompose.{u_1, u_3, u_4} x₃ : x₁ → ⨁ (x_scmdb2 : x₀), ↥(x₃ x_scmdb2)) x₄ :
              ⨁ (x_scmdb2 : x₀), ↥(x₃ x_scmdb2)) :
            (x₇ : x₀) → ↥(x₃ x₇))
          x₆) :
      x₁)
    (0 : x₁)
```


## [53] S c=239437 `IntermediateField.coe_mul` L3 alpha (Mathlib.FieldTheory.IntermediateField.Basic)
scope lines above:
```
open Polynomial
variable (K L L' : Type*) [Field K] [Field L] [Field L'] [Algebra K L] [Algebra K L']
variable {K L L'}
variable (S : IntermediateField K L)
namespace IntermediateField
section InheritedLemmas
```
source header:
```lean
protected theorem coe_mul (x y : S) : (↑(x * y) : L) = ↑x * ↑y
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} [Field.{u_1} x₀]
  [Field.{u_2} x₁] [Algebra.{u_1, u_2} x₀ x₁] (x₂ : IntermediateField.{u_1, u_2} x₀ x₁)
  (x₃ x₅ : ↥x₂) :
  Eq.{u_2 + 1} (↑(HMul.hMul.{u_2, u_2, u_2} x₃ x₅) : x₁)
    (HMul.hMul.{u_2, u_2, u_2} (↑x₃ : x₁) (↑x₅ : x₁))
```


## [54] S c=366261 `Module.Basis.ofZLatticeBasis_comap` L3 alpha (Mathlib.Algebra.Module.ZLattice.Basic)
scope lines above:
```
end ZSpan
section ZLattice
open Submodule Module ZSpan
section NormedLinearOrderedField
variable (K : Type*) [NormedField K] [LinearOrder K] [IsStrictOrderedRing K]
variable {E : Type*} [NormedAddCommGroup E] [NormedSpace K E] [FiniteDimensional K E]
variable [ProperSpace E] (L : Submodule ℤ E) [DiscreteTopology L]
variable {ι : Type*} [hs : IsZLattice K L] (b : Basis ι ℤ L)
namespace Module.Basis
end Module.Basis
open MeasureTheory in
end NormedLinearOrderedField
section Basis
variable {ι : Type*} [Fintype ι] (L : Submodule ℤ (ι → ℝ)) [DiscreteTopology L] [IsZLattice ℝ L]
end Basis
section comap
variable (K : Type*) [NormedField K] {E F : Type*} [NormedAddCommGroup E] [NormedSpace K E]
namespace Module.Basis
end Module.Basis
end comap
section NormedLinearOrderedField_comap
variable (K : Type*) [NormedField K] [LinearOrder K] [IsStrictOrderedRing K] [HasSolidNorm K]
variable {E : Type*} [NormedAddCommGroup E] [NormedSpace K E] [FiniteDimensional K E]
variable {F : Type*} [NormedAddCommGroup F] [NormedSpace K F] [FiniteDimensional K F]
variable (L : Submodule ℤ E) [DiscreteTopology L] [IsZLattice K L]
```
source header:
```lean
theorem Module.Basis.ofZLatticeBasis_comap (e : F ≃L[K] E) {ι : Type*} (b : Basis ι ℤ L) :
    (b.ofZLatticeComap K L e.toLinearEquiv).ofZLatticeBasis K (ZLattice.comap K L e.toLinearMap) =
    (b.ofZLatticeBasis K L).map e.symm.toLinearEquiv
```
render:
```lean
(x₀ : Type u_1) [NormedField.{u_1} x₀]
  [LinearOrder.{u_1} x₀] [IsStrictOrderedRing.{u_1} x₀] [HasSolidNorm.{u_1} x₀] [FloorRing.{u_1} x₀]
  {x₁ : Type u_2} [NormedAddCommGroup.{u_2} x₁] [NormedSpace.{u_1, u_2} x₀ x₁]
  [FiniteDimensional.{u_1, u_2} x₀ x₁] [ProperSpace.{u_2} x₁] {x₂ : Type u_3}
  [NormedAddCommGroup.{u_3} x₂] [NormedSpace.{u_1, u_3} x₀ x₂] [FiniteDimensional.{u_1, u_3} x₀ x₂]
  [ProperSpace.{u_3} x₂] (x₃ : Submodule.{0, u_2} ℤ x₁) [DiscreteTopology.{u_2} ↥x₃]
  [IsZLattice.{u_1, u_2} x₀ x₃]
  (x₅ : ContinuousLinearEquiv.{u_1, u_1, u_3, u_2} (RingHom.id.{u_1} x₀) x₂ x₁) {x₆ : Type u_4}
  (x₇ : Module.Basis.{u_4, 0, u_2} x₆ ℤ ↥x₃) :
  Eq.{max (max (u_1 + 1) (u_3 + 1)) (u_4 + 1)}
    (Module.Basis.ofZLatticeBasis.{u_1, u_3, u_4} x₀
      (ZLattice.comap.{u_1, u_2, u_3} x₀ x₃
        (↑(↑x₅ : LinearEquiv.{u_1, u_1, u_3, u_2} (RingHom.id.{u_1} x₀) x₂ x₁) :
          LinearMap.{u_1, u_1, u_3, u_2} (RingHom.id.{u_1} x₀) x₂ x₁))
      (Module.Basis.ofZLatticeComap.{u_1, u_2, u_3, u_4} x₀ x₃
        (↑x₅ : LinearEquiv.{u_1, u_1, u_3, u_2} (RingHom.id.{u_1} x₀) x₂ x₁) x₇))
    (Module.Basis.map.{u_4, u_1, u_2, u_3} (Module.Basis.ofZLatticeBasis.{u_1, u_2, u_4} x₀ x₃ x₇)
      (↑(ContinuousLinearEquiv.symm.{u_1, u_1, u_3, u_2} x₅) :
        LinearEquiv.{u_1, u_1, u_2, u_3} (RingHom.id.{u_1} x₀) x₁ x₂))
```


## [55] S c=423979 `Polynomial.nthRoots_two_one` L3 alpha (Mathlib.Algebra.Polynomial.Roots)
scope lines above:
```
open Multiset Finset
noncomputable section
namespace Polynomial
universe u v w z
variable {R : Type u} {S : Type v} {T : Type w} {a b : R} {n : ℕ}
section CommRing
variable [CommRing R] [IsDomain R] {p q : R[X]}
section Roots
open scoped Ring in
variable (R) in
variable (R) in
section NthRoots
```
source header:
```lean
lemma nthRoots_two_one : Polynomial.nthRoots 2 (1 : R) = {-1,1}
```
render:
```lean
{x₀ : Type u} [CommRing.{u} x₀] [IsDomain.{u} x₀] :
  Eq.{u + 1} (Polynomial.nthRoots.{u} (2 : ℕ) (1 : x₀))
    (Insert.insert.{u, u} (-1 : x₀) (Singleton.singleton.{u, u} (1 : x₀)))
```


## [56] S c=532353 `Subsemigroup.coe_topologicalClosure` L3 alpha (Mathlib.Topology.Algebra.Monoid)
scope lines above:
```
section PointwiseLimits
variable (M₁ M₂ : Type*) [TopologicalSpace M₂] [T2Space M₂]
section Semigroup
variable {M₁ M₂} [Mul M₁] [Mul M₂] [ContinuousMul M₂]
variable (M₁ M₂)
end Semigroup
section Monoid
variable {M₁ M₂} [MulOneClass M₁] [MulOneClass M₂] [ContinuousMul M₂]
variable (M₁ M₂)
end Monoid
end PointwiseLimits
open MulOpposite in
section MulZeroClass
open Filter
variable {α β : Type*}
variable [TopologicalSpace M] [MulZeroClass M] [ContinuousMul M]
end MulZeroClass
section GroupWithZero
end GroupWithZero
section MulOneClass
variable [TopologicalSpace M] [MulOneClass M] [ContinuousMul M]
end MulOneClass
section ContinuousMul
section Semigroup
variable [TopologicalSpace M] [Semigroup M] [SeparatelyContinuousMul M]
```
source header:
```lean
theorem Subsemigroup.coe_topologicalClosure (s : Subsemigroup M) :
    (s.topologicalClosure : Set M) = _root_.closure (s : Set M)
```
render:
```lean
{x₀ : Type u_3} [TopologicalSpace.{u_3} x₀]
  [Semigroup.{u_3} x₀] [SeparatelyContinuousMul.{u_3} x₀] (x₁ : Subsemigroup.{u_3} x₀) :
  Eq.{u_3 + 1} (↑(Subsemigroup.topologicalClosure.{u_3} x₁) : Set.{u_3} x₀)
    (closure.{u_3} (↑x₁ : Set.{u_3} x₀))
```


## [57] S c=748674 `zero_lt_four` L3 alpha (Mathlib.Algebra.Order.Monoid.NatCast)
scope lines above:
```
variable {α : Type*}
open Function
variable [AddMonoidWithOne α]
section
variable [PartialOrder α] [ZeroLEOneClass α] [NeZero (1 : α)]
section
variable [AddLeftMono α]
```
source header:
```lean
@[simp] lemma zero_lt_four : (0 : α) < 4
```
render:
```lean
{x₀ : Type u_1} [AddMonoidWithOne.{u_1} x₀] [PartialOrder.{u_1} x₀]
  [ZeroLEOneClass.{u_1} x₀] [NeZero.{u_1} (1 : x₀)] [AddLeftMono.{u_1} x₀] :
  LT.lt.{u_1} (0 : x₀) (4 : x₀)
```


## [58] S c=195562 `Finset.map_sym_eq_piAntidiag` L4 defeq_inst (Mathlib.Algebra.Order.Antidiag.Pi)
scope lines above:
```
open Function
variable {ι μ μ' : Type*}
namespace Finset
section AddCommMonoid
variable [DecidableEq ι] [AddCommMonoid μ] [HasAntidiagonal μ] [DecidableEq μ] {n : μ}
variable {s : Finset ι} {n : μ} {f : ι → μ}
end AddCommMonoid
section AddCancelCommMonoid
variable [DecidableEq ι] [AddCancelCommMonoid μ] [HasAntidiagonal μ] [DecidableEq μ] {i : ι}
end AddCancelCommMonoid
section CanonicallyOrderedAddCommMonoid
variable [DecidableEq ι] [AddCommMonoid μ] [PartialOrder μ]
end CanonicallyOrderedAddCommMonoid
section Nat
variable [DecidableEq ι]
open Pointwise
end Nat
```
source header:
```lean
lemma map_sym_eq_piAntidiag [DecidableEq ι] (s : Finset ι) (n : ℕ) :
    (s.sym n).map ⟨fun m a ↦ m.1.count a, Multiset.count_injective.comp Sym.coe_injective⟩ =
      piAntidiag s n
```
render:
```lean
{x₀ : Type u_1} [DecidableEq.{u_1 + 1} x₀] (x₁ : Finset.{u_1} x₀)
  (x₂ : ℕ) :
  Eq.{u_1 + 1}
    (Finset.map.{u_1, u_1}
      (Function.Embedding.mk.{u_1 + 1, u_1 + 1}
        (fun (x₃ : Sym.{u_1} x₀ x₂) (x₄ : x₀) ↦
          Multiset.count.{u_1} x₄
            (Subtype.val.{u_1 + 1} (p := fun (x_scmdb1 : Multiset.{u_1} x₀) ↦
              Eq.{1} (Multiset.card.{u_1} x_scmdb1) x₂) x₃))
        (Function.Injective.comp.{u_1 + 1, u_1 + 1, u_1 + 1} Multiset.count_injective.{u_1}
          Sym.coe_injective.{u_1}))
      (Finset.sym.{u_1} x₁ x₂))
    (Finset.piAntidiag.{u_1, 0} x₁ x₂)
```


## [59] S c=221230 `HomogeneousIdeal.coe_bot` L4 alpha (Mathlib.RingTheory.GradedAlgebra.Homogeneous.Ideal)
scope lines above:
```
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
set_option backward.isDefEq.respectTransparency false in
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
theorem coe_bot : ((⊥ : HomogeneousIdeal 𝒜) : Set A) = 0
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2} {x₂ : Type u_3}
  [Semiring.{u_3} x₂] [DecidableEq.{u_1 + 1} x₀] [AddMonoid.{u_1} x₀] [SetLike.{u_2, u_3} x₁ x₂]
  [AddSubmonoidClass.{u_2, u_3} x₁ x₂] {x₃ : x₀ → x₁} [GradedRing.{u_1, u_3, u_2} x₃] :
  Eq.{u_3 + 1} (SetLike.coe.{u_3, u_3} (A := HomogeneousIdeal.{u_1, u_2, u_3} x₃) Bot.bot.{u_3})
    (OfNat.ofNat.{u_3} (nat_lit 0))
```


## [60] S c=245242 `IsFractionRing.semilinearEquivOfRingEquiv_apply` L4 alpha_norm (Mathlib.RingTheory.Localization.FractionRing)
scope lines above:
```
include A in
end CommRing
variable {B : Type*} [CommRing B] [IsDomain B] [Field K] {L : Type*} [Field L] [Algebra A K]
variable (A) in
section commutes
variable [Algebra A B] {K₁ K₂ : Type*} [Field K₁] [Field K₂] [Algebra A K₁] [Algebra A K₂]
omit [IsDomain B]
end commutes
section Subfield
variable (A K) in
variable {L : Type*} [Field L] {g : A →+* L} {f : K →+* L}
end Subfield
open Function
section liftAlgHom
variable [Algebra R A] [Algebra R K] [IsScalarTower R A K] [Algebra R L]
include hg
end liftAlgHom
section ringEquivOfRingEquiv
variable {A K B L : Type*} [CommRing A] [CommRing B] [CommRing K] [CommRing L]
set_option backward.isDefEq.respectTransparency false in
variable (K L) in
variable (A K)
end ringEquivOfRingEquiv
section semilinearEquivOfRingEquiv
variable {A B : Type*} (K L : Type*) [CommRing A] [CommRing B] [CommRing K] [CommRing L]
```
source header:
```lean
lemma semilinearEquivOfRingEquiv_apply (x : K) :
    (semilinearEquivOfRingEquiv K L f) x = (ringEquivOfRingEquiv f) x
```
render:
```lean
{x₀ : Type u_8}
  {x₁ : Type u_9} (x₂ : Type u_10) (x₃ : Type u_11) [CommRing.{u_8} x₀] [CommRing.{u_9} x₁]
  [CommRing.{u_10} x₂] [CommRing.{u_11} x₃] [Algebra.{u_8, u_10} x₀ x₂]
  [IsFractionRing.{u_8, u_10} x₀ x₂] [Algebra.{u_9, u_11} x₁ x₃] [IsFractionRing.{u_9, u_11} x₁ x₃]
  (x₄ : RingEquiv.{u_8, u_9} x₀ x₁) (x₅ : x₂) :
  Eq.{u_11 + 1} (α := x₃)
    (DFunLike.coe.{max (u_10 + 1) (u_11 + 1), u_10 + 1, u_11 + 1} (F :=
        @LinearEquiv.{u_8, u_9, u_10, u_11} _ _ _ _
          (RingHomClass.toRingHom.{max u_8 u_9, u_8, u_9} x₄) _
          (IsFractionRing.instRingHomInvPairToRingHomRingEquivSymm.{u_8, u_9} x₄)
          (IsFractionRing.instRingHomInvPairToRingHomRingEquivSymm.{u_9, u_8}
            (RingEquiv.symm.{u_8, u_9} x₄))
          x₂ x₃ _ _ _ _)
        (β := fun (x_scmdb0 : x₂) ↦ x₃) (self :=
        @EquivLike.toFunLike.{max (u_10 + 1) (u_11 + 1), u_10 + 1, u_11 + 1} _ _ _
          (@LinearEquiv.instEquivLike.{u_8, u_9, u_10, u_11} _ _ _ _ _ _ _ _ _ _ _ _
            (IsFractionRing.instRingHomInvPairToRingHomRingEquivSymm.{u_8, u_9} x₄)
            (IsFractionRing.instRingHomInvPairToRingHomRingEquivSymm.{u_9, u_8}
              (RingEquiv.symm.{u_8, u_9} x₄))))
        (IsFractionRing.semilinearEquivOfRingEquiv.{u_8, u_9, u_10, u_11} x₂ x₃ x₄) x₅ :
      x₃)
    (DFunLike.coe.{max (u_11 + 1) (u_10 + 1), u_10 + 1, u_11 + 1} (F :=
        RingEquiv.{u_10, u_11} x₂ x₃) (β := fun (x_scmdb0 : x₂) ↦ x₃)
        (IsFractionRing.ringEquivOfRingEquiv.{u_8, u_10, u_9, u_11} x₄) x₅ :
      x₃)
```


## [61] S c=318401 `LinearMap.restrictScalars_mul` L4 alpha (Mathlib.Algebra.Algebra.Bilinear)
scope lines above:
```
open TensorProduct Module
variable {R A B : Type*}
namespace LinearMap
section NonUnitalNonAssoc
variable (R A) [CommSemiring R] [NonUnitalNonAssocSemiring A] [Module R A]
variable [SMulCommClass R A A] [IsScalarTower R A A]
variable {A R}
```
source header:
```lean
lemma restrictScalars_mul {S : Type*} [CommSemiring S] [Module S A] [SMulCommClass S A A]
    [IsScalarTower S A A] [CompatibleSMul A A R S] (a : A) :
    LinearMap.restrictScalars R (LinearMap.mul S A a) = LinearMap.mul R A a
```
render:
```lean
{x₀ : Type u_1} {x₁ : Type u_2}
  [CommSemiring.{u_1} x₀] [NonUnitalNonAssocSemiring.{u_2} x₁] [Module.{u_1, u_2} x₀ x₁]
  [SMulCommClass.{u_1, u_2, u_2} x₀ x₁ x₁] [IsScalarTower.{u_1, u_2, u_2} x₀ x₁ x₁] {x₂ : Type u_4}
  [CommSemiring.{u_4} x₂] [Module.{u_4, u_2} x₂ x₁] [SMulCommClass.{u_4, u_2, u_2} x₂ x₁ x₁]
  [IsScalarTower.{u_4, u_2, u_2} x₂ x₁ x₁]
  [LinearMap.CompatibleSMul.{u_2, u_2, u_1, u_4} x₁ x₁ x₀ x₂] (x₃ : x₁) :
  Eq.{u_2 + 1} (α := LinearMap.{u_1, u_1, u_2, u_2} (RingHom.id.{u_1} x₀) x₁ x₁)
    (LinearMap.restrictScalars.{u_1, u_4, u_2, u_2} x₀ (S := x₂)
      (DFunLike.coe.{u_2 + 1, u_2 + 1, u_2 + 1} (F :=
        LinearMap.{u_4, u_4, u_2, u_2} (RingHom.id.{u_4} x₂) x₁
          (LinearMap.{u_4, u_4, u_2, u_2} (RingHom.id.{u_4} x₂) x₁ x₁))
        (β := fun (x_scmdb0 : x₁) ↦ LinearMap.{u_4, u_4, u_2, u_2} (RingHom.id.{u_4} x₂) x₁ x₁)
        (LinearMap.mul.{u_4, u_2} x₂ x₁) x₃))
    (DFunLike.coe.{u_2 + 1, u_2 + 1, u_2 + 1} (F :=
      LinearMap.{u_1, u_1, u_2, u_2} (RingHom.id.{u_1} x₀) x₁
        (LinearMap.{u_1, u_1, u_2, u_2} (RingHom.id.{u_1} x₀) x₁ x₁))
      (β := fun (x_scmdb1 : x₁) ↦ LinearMap.{u_1, u_1, u_2, u_2} (RingHom.id.{u_1} x₀) x₁ x₁)
      (LinearMap.mul.{u_1, u_2} x₀ x₁) x₃)
```


## [62] S c=398339 `NumberField.InfinitePlace.Completion.algebraMap_toCompletion` L4 defeq_inst (Mathlib.NumberTheory.NumberField.Completion.InfinitePlace)
scope lines above:
```
noncomputable section
namespace NumberField.InfinitePlace
open AbsoluteValue.Completion UniformSpace.Completion NumberField.ComplexEmbedding
variable {K : Type*} [Field K] (v : InfinitePlace K)
namespace Completion
section Algebra
variable (R : Type*) [CommSemiring R] [Algebra R (WithAbs v.1)]
```
source header:
```lean
theorem algebraMap_toCompletion (r : R) :
    (algebraMap R v.Completion r).toCompletion = algebraMap R v.1.Completion r
```
render:
```lean
{x₀ : Type u_1}
  [Field.{u_1} x₀] (x₁ : NumberField.InfinitePlace.{u_1} x₀) (x₂ : Type u_2) [CommSemiring.{u_2} x₂]
  [Algebra.{u_2, u_1} x₂
      (WithAbs.{u_1, 0}
        (Subtype.val.{u_1 + 1} (p := fun (x_scmdb0 : AbsoluteValue.{u_1, 0} x₀ ℝ) ↦
          ∃ (x_scmdb1 : RingHom.{u_1, 0} x₀ ℂ),
            Eq.{u_1 + 1} (NumberField.place.{u_1, 0} x_scmdb1) x_scmdb0)
          x₁))]
  [UniformContinuousConstSMul.{u_2, u_1} x₂
      (WithAbs.{u_1, 0}
        (Subtype.val.{u_1 + 1} (p := fun (x_scmdb2 : AbsoluteValue.{u_1, 0} x₀ ℝ) ↦
          ∃ (x_scmdb3 : RingHom.{u_1, 0} x₀ ℂ),
            Eq.{u_1 + 1} (NumberField.place.{u_1, 0} x_scmdb3) x_scmdb2)
          x₁))]
  (x₃ : x₂) :
  Eq.{u_1 + 1} (α :=
    AbsoluteValue.Completion.{u_1}
      (Subtype.val.{u_1 + 1} (p := fun (x_scmdb4 : AbsoluteValue.{u_1, 0} x₀ ℝ) ↦
        ∃ (x_scmdb5 : RingHom.{u_1, 0} x₀ ℂ),
          Eq.{u_1 + 1} (NumberField.place.{u_1, 0} x_scmdb5) x_scmdb4)
        x₁))
    (NumberField.InfinitePlace.Completion.toCompletion.{u_1}
      (DFunLike.coe.{max (u_1 + 1) (u_2 + 1), u_2 + 1, u_1 + 1} (F :=
        RingHom.{u_2, u_1} x₂ (NumberField.InfinitePlace.Completion.{u_1} x₁)) (β :=
        fun (x_scmdb6 : x₂) ↦ NumberField.InfinitePlace.Completion.{u_1} x₁)
        (Algebra.algebraMap.{u_2, u_1} x₂ (NumberField.InfinitePlace.Completion.{u_1} x₁)) x₃))
    (DFunLike.coe.{max (u_1 + 1) (u_2 + 1), u_2 + 1, u_1 + 1} (F :=
      RingHom.{u_2, u_1} x₂
        (AbsoluteValue.Completion.{u_1}
          (Subtype.val.{u_1 + 1} (p := fun (x_scmdb4 : AbsoluteValue.{u_1, 0} x₀ ℝ) ↦
            ∃ (x_scmdb5 : RingHom.{u_1, 0} x₀ ℂ),
              Eq.{u_1 + 1} (NumberField.place.{u_1, 0} x_scmdb5) x_scmdb4)
            x₁)))
      (β := fun (x_scmdb7 : x₂) ↦
      AbsoluteValue.Completion.{u_1}
        (Subtype.val.{u_1 + 1} (p := fun (x_scmdb8 : AbsoluteValue.{u_1, 0} x₀ ℝ) ↦
          ∃ (x_scmdb9 : RingHom.{u_1, 0} x₀ ℂ),
            Eq.{u_1 + 1} (NumberField.place.{u_1, 0} x_scmdb9) x_scmdb8)
          x₁))
      (Algebra.algebraMap.{u_2, u_1} x₂
        (AbsoluteValue.Completion.{u_1}
          (Subtype.val.{u_1 + 1} (p := fun (x_scmdb4 : AbsoluteValue.{u_1, 0} x₀ ℝ) ↦
            ∃ (x_scmdb5 : RingHom.{u_1, 0} x₀ ℂ),
              Eq.{u_1 + 1} (NumberField.place.{u_1, 0} x_scmdb5) x_scmdb4)
            x₁)))
      x₃)
```


## [63] S c=398352 `NumberField.InfinitePlace.Completion.denseRange_coe` L4 alpha (Mathlib.NumberTheory.NumberField.Completion.InfinitePlace)
scope lines above:
```
noncomputable section
namespace NumberField.InfinitePlace
open AbsoluteValue.Completion UniformSpace.Completion NumberField.ComplexEmbedding
variable {K : Type*} [Field K] (v : InfinitePlace K)
namespace Completion
```
source header:
```lean
theorem denseRange_coe : DenseRange ((↑) : WithAbs v.1 → v.Completion)
```
render:
```lean
{x₀ : Type u_1} [Field.{u_1} x₀]
  (x₁ : NumberField.InfinitePlace.{u_1} x₀) :
  DenseRange.{u_1, u_1} (X := NumberField.InfinitePlace.Completion.{u_1} x₁)
    fun
      (x₂ :
        WithAbs.{u_1, 0}
          (Subtype.val.{u_1 + 1} (p := fun (x_scmdb0 : AbsoluteValue.{u_1, 0} x₀ ℝ) ↦
            ∃ (x_scmdb1 : RingHom.{u_1, 0} x₀ ℂ),
              Eq.{u_1 + 1} (NumberField.place.{u_1, 0} x_scmdb1) x_scmdb0)
            x₁)) ↦
    NumberField.InfinitePlace.Completion.ofCompletion.{u_1} (UniformSpace.Completion.coe'.{u_1} x₂)
```


## [64] S c=38587 `Applicative.ext` L5 alpha (Mathlib.Control.Applicative)
scope lines above:
```
universe u v w
section Lemmas
open Function
variable {F : Type u → Type v}
variable [Applicative F] [LawfulApplicative F]
variable {α β γ σ : Type u}
```
source header:
```lean
theorem Applicative.ext {F} :
    ∀ {A1 : Applicative F} {A2 : Applicative F} [@LawfulApplicative F A1] [@LawfulApplicative F A2],
      (∀ {α : Type u} (x : α), @Pure.pure _ A1.toPure _ x = @Pure.pure _ A2.toPure _ x) →
      (∀ {α β : Type u} (f : F (α → β)) (x : F α),
          @Seq.seq _ A1.toSeq _ _ f (fun _ => x) = @Seq.seq _ A2.toSeq _ _ f (fun _ => x)) →
      A1 = A2
```
render:
```lean
{x₀ : Type u → Type u_1} :
  ∀ {x₁ x₂ : Applicative.{u, u_1} x₀} [@LawfulApplicative.{u, u_1} x₀ x₁]
    [LawfulApplicative.{u, u_1} x₀],
    (∀ {x₃ : Type u} (x₄ : x₃),
        Eq.{u_1 + 1} (α := x₀ x₃)
          (Pure.pure.{u, u_1} (self := Applicative.toPure.{u, u_1} (self := x₁)) x₄)
          (Pure.pure.{u, u_1} x₄)) →
      (∀ {x₅ x₆ : Type u} (x₇ : x₀ (x₅ → x₆)) (x₈ : x₀ x₅),
          Eq.{u_1 + 1}
            (Seq.seq.{u, u_1} (self := Applicative.toSeq.{u, u_1} (self := x₁)) x₇ fun (x₉ : Unit) ↦
              x₈)
            (Seq.seq.{u, u_1} x₇ fun (x₁₀ : Unit) ↦ x₈)) →
        Eq.{max (u + 2) (u_1 + 1)} x₁ x₂
```


## [65] S c=193993 `Finset.empty_ssubset_singleton` L5 alpha (Mathlib.Data.Finset.Insert)
scope lines above:
```
open Multiset Subtype Function
universe u
variable {α : Type*} {β : Type*}
namespace Finset
section Singleton
variable {s : Finset α} {a b : α}
```
source header:
```lean
theorem empty_ssubset_singleton : (∅ : Finset α) ⊂ {a}
```
render:
```lean
{x₀ : Type u_1} {x₁ : x₀} :
  LT.lt.{u_1} (α := Finset.{u_1} x₀) EmptyCollection.emptyCollection.{u_1}
    (Singleton.singleton.{u_1, u_1} x₁)
```


## [66] S c=412493 `PSet.notMem_empty` L5 alpha (Mathlib.SetTheory.ZFC.PSet)
scope lines above:
```
universe u v
namespace PSet
```
source header:
```lean
theorem notMem_empty (x : PSet.{u}) : x ∉ (∅ : PSet.{u})
```
render:
```lean
(x₀ : PSet.{u}) :
  Not (Membership.mem.{u + 1, u + 1} (γ := PSet.{u}) EmptyCollection.emptyCollection.{u + 1} x₀)
```


## [67] S c=460927 `SSet.prod_δ_snd` L5 defeq_inst (Mathlib.AlgebraicTopology.SimplicialSet.Monoidal)
scope lines above:
```
universe u
open Simplicial CategoryTheory MonoidalCategory CartesianMonoidalCategory
namespace SSet
set_option backward.isDefEq.respectTransparency false in
namespace Subcomplex
set_option backward.isDefEq.respectTransparency false in
end Subcomplex
section
variable (X Y : SSet.{u})
section
variable {m n : SimplexCategoryᵒᵖ} (f : m ⟶ n) (z : (X ⊗ Y).obj m)
end
```
source header:
```lean
@[simp, grind =] lemma prod_δ_snd {n : ℕ} (i : Fin (n + 2)) (z : (X ⊗ Y : SSet.{u}) _⦋n + 1⦌) :
    dsimp% ((X ⊗ Y).δ i z).2 = Y.δ i z.2
```
render:
```lean
(x₀ x₁ : SSet.{u}) {x₂ : Nat}
  (x₃ : Fin (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 2))))
  (x₄ :
    CategoryTheory.Functor.obj.{0, u, 0, u + 1}
      (CategoryTheory.MonoidalCategoryStruct.tensorObj.{u, u + 1} (𝒞 :=
        CategoryTheory.Functor.category.{0, u, 0, u + 1}) x₀ x₁)
      (Opposite.op.{1}
        (SimplexCategory.mk (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 1)))))) :
  Eq.{u + 1} (α :=
    CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁ (Opposite.op.{1} (SimplexCategory.mk x₂)))
    (Prod.snd.{u, u} (α :=
        CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₀ (Opposite.op.{1} (SimplexCategory.mk x₂)))
        (DFunLike.coe.{u + 1, u + 1, u + 1} (β :=
          fun
            (x_scmdb0 :
              CategoryTheory.MonoidalCategoryStruct.tensorObj.{u, u + 1} (𝒞 :=
                CategoryTheory.types.{u})
                (CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₀
                  (Opposite.op.{1}
                    (SimplexCategory.mk (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 1))))))
                (CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁
                  (Opposite.op.{1}
                    (SimplexCategory.mk (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 1))))))) ↦
          CategoryTheory.MonoidalCategoryStruct.tensorObj.{u, u + 1} (𝒞 := CategoryTheory.types.{u})
            (CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₀
              (Opposite.op.{1} (SimplexCategory.mk x₂)))
            (CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁
              (Opposite.op.{1} (SimplexCategory.mk x₂))))
          (CategoryTheory.ConcreteCategory.hom.{u, u, u + 1, u} (FC := TypeCat.Fun.{u, u})
            (CategoryTheory.SimplicialObject.δ.{u, u + 1}
              (CategoryTheory.MonoidalCategoryStruct.tensorObj.{u, u + 1} (𝒞 :=
                CategoryTheory.Functor.category.{0, u, 0, u + 1}) x₀ x₁)
              x₃))
          x₄) :
      CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁ (Opposite.op.{1} (SimplexCategory.mk x₂)))
    (DFunLike.coe.{u + 1, u + 1, u + 1} (β :=
        fun
          (x_scmdb2 :
            CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁
              (Opposite.op.{1}
                (SimplexCategory.mk (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 1)))))) ↦
        CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁ (Opposite.op.{1} (SimplexCategory.mk x₂)))
        (CategoryTheory.ConcreteCategory.hom.{u, u, u + 1, u} (FC := TypeCat.Fun.{u, u})
          (CategoryTheory.SimplicialObject.δ.{u, u + 1} x₁ x₃))
        (Prod.snd.{u, u} x₄) :
      CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁ (Opposite.op.{1} (SimplexCategory.mk x₂)))
```


## [68] S c=460929 `SSet.prod_σ_snd` L5 defeq_inst (Mathlib.AlgebraicTopology.SimplicialSet.Monoidal)
scope lines above:
```
universe u
open Simplicial CategoryTheory MonoidalCategory CartesianMonoidalCategory
namespace SSet
set_option backward.isDefEq.respectTransparency false in
namespace Subcomplex
set_option backward.isDefEq.respectTransparency false in
end Subcomplex
section
variable (X Y : SSet.{u})
section
variable {m n : SimplexCategoryᵒᵖ} (f : m ⟶ n) (z : (X ⊗ Y).obj m)
end
```
source header:
```lean
@[simp, grind =] lemma prod_σ_snd {n : ℕ} (i : Fin (n + 1)) (z : (X ⊗ Y : SSet.{u}) _⦋n⦌) :
    dsimp% ((X ⊗ Y).σ i z).2 = Y.σ i z.2
```
render:
```lean
(x₀ x₁ : SSet.{u}) {x₂ : Nat}
  (x₃ : Fin (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 1))))
  (x₄ :
    CategoryTheory.Functor.obj.{0, u, 0, u + 1}
      (CategoryTheory.MonoidalCategoryStruct.tensorObj.{u, u + 1} (𝒞 :=
        CategoryTheory.Functor.category.{0, u, 0, u + 1}) x₀ x₁)
      (Opposite.op.{1} (SimplexCategory.mk x₂))) :
  Eq.{u + 1} (α :=
    CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁
      (Opposite.op.{1} (SimplexCategory.mk (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 1))))))
    (Prod.snd.{u, u} (α :=
        CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₀
          (Opposite.op.{1}
            (SimplexCategory.mk (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 1))))))
        (DFunLike.coe.{u + 1, u + 1, u + 1} (β :=
          fun
            (x_scmdb0 :
              CategoryTheory.MonoidalCategoryStruct.tensorObj.{u, u + 1} (𝒞 :=
                CategoryTheory.types.{u})
                (CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₀
                  (Opposite.op.{1} (SimplexCategory.mk x₂)))
                (CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁
                  (Opposite.op.{1} (SimplexCategory.mk x₂)))) ↦
          CategoryTheory.MonoidalCategoryStruct.tensorObj.{u, u + 1} (𝒞 := CategoryTheory.types.{u})
            (CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₀
              (Opposite.op.{1}
                (SimplexCategory.mk (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 1))))))
            (CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁
              (Opposite.op.{1}
                (SimplexCategory.mk (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 1)))))))
          (CategoryTheory.ConcreteCategory.hom.{u, u, u + 1, u} (FC := TypeCat.Fun.{u, u})
            (CategoryTheory.SimplicialObject.σ.{u, u + 1}
              (CategoryTheory.MonoidalCategoryStruct.tensorObj.{u, u + 1} (𝒞 :=
                CategoryTheory.Functor.category.{0, u, 0, u + 1}) x₀ x₁)
              x₃))
          x₄) :
      CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁
        (Opposite.op.{1}
          (SimplexCategory.mk (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 1))))))
    (DFunLike.coe.{u + 1, u + 1, u + 1} (β :=
        fun
          (x_scmdb2 :
            CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁
              (Opposite.op.{1} (SimplexCategory.mk x₂))) ↦
        CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁
          (Opposite.op.{1}
            (SimplexCategory.mk (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 1))))))
        (CategoryTheory.ConcreteCategory.hom.{u, u, u + 1, u} (FC := TypeCat.Fun.{u, u})
          (CategoryTheory.SimplicialObject.σ.{u, u + 1} x₁ x₃))
        (Prod.snd.{u, u} x₄) :
      CategoryTheory.Functor.obj.{0, u, 0, u + 1} x₁
        (Opposite.op.{1}
          (SimplexCategory.mk (HAdd.hAdd.{0, 0, 0} x₂ (OfNat.ofNat.{0} (nat_lit 1))))))
```


## [69] S c=734742 `mfderiv_subtypeVal_Icc_one` L5 defeq_inst (Mathlib.Geometry.Manifold.Instances.Icc)
scope lines above:
```
open Set WithLp
open scoped Manifold Topology
noncomputable section
variable
variable {x y : ℝ} [h : Fact (x < y)] {n : WithTop ℕ∞}
open Manifold IsManifold
```
source header:
```lean
lemma mfderiv_subtypeVal_Icc_one (z : Icc x y) :
    mfderiv (𝓡∂ 1) 𝓘(ℝ) (Subtype.val : Icc x y → ℝ) z 1 = 1
```
render:
```lean
{x₀ x₁ : Real} [h₀ : Fact (LT.lt.{0} x₀ x₁)]
  (x₂ : Set.Elem.{0} (Set.Icc.{0} x₀ x₁)) :
  Eq.{1}
    (DFunLike.coe.{1, 1, 1} (F :=
      ContinuousLinearMap.{0, 0, 0, 0} (RingHom.id.{0} Real)
        (TangentSpace.{0, 0, 0, 0} (H := EuclideanHalfSpace (OfNat.ofNat.{0} (nat_lit 1)))
          (modelWithCornersEuclideanHalfSpace (OfNat.ofNat.{0} (nat_lit 1))) x₂)
        (TangentSpace.{0, 0, 0, 0} (modelWithCornersSelf.{0, 0} Real Real)
          (Subtype.val.{1} (p := fun (x_scmdb0 : Real) ↦
            Membership.mem.{0, 0} (Set.Icc.{0} x₀ x₁) x_scmdb0) x₂)))
      (β :=
      fun
        (x_scmdb5 :
          TangentSpace.{0, 0, 0, 0} (H := EuclideanHalfSpace (OfNat.ofNat.{0} (nat_lit 1)))
            (modelWithCornersEuclideanHalfSpace (OfNat.ofNat.{0} (nat_lit 1))) x₂) ↦
      TangentSpace.{0, 0, 0, 0} (modelWithCornersSelf.{0, 0} Real Real)
        (Subtype.val.{1} (p := fun (x_scmdb6 : Real) ↦
          Membership.mem.{0, 0} (Set.Icc.{0} x₀ x₁) x_scmdb6) x₂))
      (mfderiv.{0, 0, 0, 0, 0, 0, 0}
        (modelWithCornersEuclideanHalfSpace (OfNat.ofNat.{0} (nat_lit 1)))
        (modelWithCornersSelf.{0, 0} Real Real)
        (Subtype.val.{1} (p := fun (x_scmdb0 : Real) ↦
          Membership.mem.{0, 0} (Set.Icc.{0} x₀ x₁) x_scmdb0))
        x₂)
      (OfNat.ofNat.{0} (nat_lit 1)))
    (OfNat.ofNat.{0} (nat_lit 1))
```


## [70] S c=25273 `Algebra.Extension.ker_baseChange` L6 alpha (Mathlib.RingTheory.Extension.Basic)
scope lines above:
```
universe w u v
open TensorProduct MvPolynomial
variable (R : Type u) (S : Type v) [CommRing R] [CommRing S] [Algebra R S]
namespace Algebra.Extension
variable {R S}
variable (P : Extension.{w} R S)
section Construction
variable (R S) in
section Localization
variable (M : Submonoid S) {S' : Type*} [CommRing S'] [Algebra S S'] [IsLocalization M S']
variable [Algebra R S'] [IsScalarTower R S S']
end Localization
variable {T} [CommRing T] [Algebra R T]
```
source header:
```lean
lemma ker_baseChange :
    (P.baseChange (T := T)).ker = P.ker.map Algebra.TensorProduct.includeRight.toRingHom
```
render:
```lean
{x₀ : Type u} {x₁ : Type v}
  [inst_scmdb0 : CommRing.{u} x₀] [inst_scmdb1 : CommRing.{v} x₁]
  [inst_scmdb2 :
    @Algebra.{u, v} x₀ x₁ (@CommRing.toCommSemiring.{u} x₀ inst_scmdb0)
      (@CommSemiring.toSemiring.{v} x₁ (@CommRing.toCommSemiring.{v} x₁ inst_scmdb1))]
  (x₂ : @Algebra.Extension.{w, u, v} x₀ x₁ inst_scmdb0 inst_scmdb1 inst_scmdb2) (x₃ : Type u_1)
  [inst_scmdb3 : CommRing.{u_1} x₃]
  [inst_scmdb4 :
    @Algebra.{u, u_1} x₀ x₃ (@CommRing.toCommSemiring.{u} x₀ inst_scmdb0)
      (@CommSemiring.toSemiring.{u_1} x₃ (@CommRing.toCommSemiring.{u_1} x₃ inst_scmdb3))] :
  @Eq.{max (w + 1) (u_1 + 1)}
    (@Ideal.{max w u_1}
      (@Algebra.Extension.Ring.{max w u_1, u_1, max v u_1} x₃
        (@TensorProduct.{u, u_1, v} x₀ (@CommRing.toCommSemiring.{u} x₀ inst_scmdb0) x₃ x₁
          (@Semiring.toAddCommMonoid.{u_1} x₃
            (@CommSemiring.toSemiring.{u_1} x₃ (@CommRing.toCommSemiring.{u_1} x₃ inst_scmdb3)))
          (@Semiring.toAddCommMonoid.{v} x₁
            (@CommSemiring.toSemiring.{v} x₁ (@CommRing.toCommSemiring.{v} x₁ inst_scmdb1)))
          (@Algebra.toModule.{u, u_1} x₀ x₃ (@CommRing.toCommSemiring.{u} x₀ inst_scmdb0)
            (@CommSemiring.toSemiring.{u_1} x₃ (@CommRing.toCommSemiring.{u_1} x₃ inst_scmdb3))
            inst_scmdb4)
          (@Algebra.toModule.{u, v} x₀ x₁ (@CommRing.toCommSemiring.{u} x₀ inst_scmdb0)
            (@CommSemiring.toSemiring.{v} x₁ (@CommRing.toCommSemiring.{v} x₁ inst_scmdb1))
            inst_scmdb2))
        inst_scmdb3
        (@Algebra.TensorProduct.instCommRing.{u, u_1, v} x₀ x₃ x₁
          (@CommRing.toCommSemiring.{u} x₀ inst_scmdb0) inst_scmdb3 inst_scmdb4
          (@CommRing.toCommSemiring.{v} x₁ inst_scmdb1) inst_scmdb2)
        (@Algebra.TensorProduct.leftAlgebra.{u, u_1, u_1, v} x₀ x₃ x₃ x₁
          (@CommRing.toCommSemiring.{u} x₀ inst_scmdb0)
          (@CommSemiring.toSemiring.{u_1} x₃ (@CommRing.toCommSemiring.{u_1} x₃ inst_scmdb3))
          inst_scmdb4
          (@CommSemiring.toSemiring.{v} x₁ (@CommRing.toCommSemiring.{v} x₁ inst_scmdb1))
          inst_scmdb2 (@CommRing.toCommSemiring.{u_1} x₃ inst_scmdb3)
          (@Algebra.id.{u_1} x₃ (@CommRing.toCommSemiring.{u_1} x₃ inst_scmdb3))
          (@Algebra.to_smulCommClass.{u, u_1} x₀ x₃ (@CommRing.toCommSemiring.{u} x₀ inst_scmdb0)
            (@CommSemiring.toSemiring.{u_1} x₃ (@CommRing.toCommSemiring.{u_1} x₃ inst_scmdb3))
            inst_scmdb4))
        (@Algebra.Extension.baseChange.{u, v, u_1, w} x₀ x₁ inst_scmdb0 inst_scmdb1 inst_scmdb2 x₃
          inst_scmdb3 inst_scmdb4 x₂))
      (@CommSemiring.toSemiring.{max w u_1}
        (@Algebra.Extension.Ring.{max w u_1, u_1, max v u_1} x₃
          (@TensorProduct.{u, u_1, v} x₀ (@CommRing.toCommSemiring.{u} x₀ inst_scmdb0) x₃ x₁
            (@Semiring.toAddCommMonoid.{u_1} x₃
              (@CommSemiring.toSemiring.{u_1} x₃ (@CommRing.toCommSemiring.{u_1} x₃ inst_scmdb3)))
            (@Semiring.toAddCommMonoid.{v} x₁
              (@CommSemiring.toSemiri
```


## [71] S c=33431 `AlgebraicGeometry.Scheme.Pullback.gluedLiftPullbackMap_fst` L6 alpha (Mathlib.AlgebraicGeometry.Pullbacks)
scope lines above:
```
universe u v w
noncomputable section
open CategoryTheory Functor CartesianMonoidalCategory Limits AlgebraicGeometry
namespace AlgebraicGeometry.Scheme
namespace Pullback
variable {X Y Z : Scheme.{u}} (𝒰 : OpenCover.{u} X) (f : X ⟶ Z) (g : Y ⟶ Z)
variable [∀ i, HasPullback (𝒰.f i ≫ f) g]
set_option backward.isDefEq.respectTransparency.types false in
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency.types false in
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
variable (s : PullbackCone f g)
set_option backward.isDefEq.respectTransparency false in
```
source header:
```lean
theorem gluedLiftPullbackMap_fst (i j : 𝒰.I₀) :
    gluedLiftPullbackMap 𝒰 f g s i j ≫ pullback.fst _ _ =
      pullback.fst _ _ ≫
        (pullbackSymmetry _ _).hom ≫
          pullback.map _ _ _ _ (𝟙 _) s.snd f (Category.id_comp _).symm s.condition
```
render:
```lean
{x₀ x₁ x₂ : AlgebraicGeometry.Scheme.{u}} (x₃ : AlgebraicGeometry.Scheme.OpenCover.{u, u} x₀)
  (x₄ :
    @Quiver.Hom.{u, u + 1} AlgebraicGeometry.Scheme.{u}
      (@CategoryTheory.CategoryStruct.toQuiver.{u, u + 1} AlgebraicGeometry.Scheme.{u}
        (@CategoryTheory.Category.toCategoryStruct.{u, u + 1} AlgebraicGeometry.Scheme.{u}
          AlgebraicGeometry.Scheme.instCategory.{u}))
      x₀ x₂)
  (x₅ :
    @Quiver.Hom.{u, u + 1} AlgebraicGeometry.Scheme.{u}
      (@CategoryTheory.CategoryStruct.toQuiver.{u, u + 1} AlgebraicGeometry.Scheme.{u}
        (@CategoryTheory.Category.toCategoryStruct.{u, u + 1} AlgebraicGeometry.Scheme.{u}
          AlgebraicGeometry.Scheme.instCategory.{u}))
      x₁ x₂)
  [inst_scmdb0 :
    ∀
      (x₆ :
        @CategoryTheory.PreZeroHypercover.I₀.{u, u, u + 1} AlgebraicGeometry.Scheme.{u}
          AlgebraicGeometry.Scheme.instCategory.{u} x₀
          (@CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover.{u, u, u + 1}
            AlgebraicGeometry.Scheme.{u} AlgebraicGeometry.Scheme.instCategory.{u}
            (AlgebraicGeometry.Scheme.precoverage.{u} AlgebraicGeometry.IsOpenImmersion.{u}) x₀
            x₃)),
      @CategoryTheory.Limits.HasPullback.{u, u + 1} AlgebraicGeometry.Scheme.{u}
        AlgebraicGeometry.Scheme.instCategory.{u}
        (@CategoryTheory.PreZeroHypercover.X.{u, u, u + 1} AlgebraicGeometry.Scheme.{u}
          AlgebraicGeometry.Scheme.instCategory.{u} x₀
          (@CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover.{u, u, u + 1}
            AlgebraicGeometry.Scheme.{u} AlgebraicGeometry.Scheme.instCategory.{u}
            (AlgebraicGeometry.Scheme.precoverage.{u} AlgebraicGeometry.IsOpenImmersion.{u}) x₀ x₃)
          x₆)
        x₁ x₂
        (@CategoryTheory.CategoryStruct.comp.{u, u + 1} AlgebraicGeometry.Scheme.{u}
          (@CategoryTheory.Category.toCategoryStruct.{u, u + 1} AlgebraicGeometry.Scheme.{u}
            AlgebraicGeometry.Scheme.instCategory.{u})
          (@CategoryTheory.PreZeroHypercover.X.{u, u, u + 1} AlgebraicGeometry.Scheme.{u}
            AlgebraicGeometry.Scheme.instCategory.{u} x₀
            (@CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover.{u, u, u + 1}
              AlgebraicGeometry.Scheme.{u} AlgebraicGeometry.Scheme.instCategory.{u}
              (AlgebraicGeometry.Scheme.precoverage.{u} AlgebraicGeometry.IsOpenImmersion.{u}) x₀
              x₃)
            x₆)
          x₀ x₂
          (@CategoryTheory.PreZeroHypercover.f.{u, u, u + 1} AlgebraicGeometry.Scheme.{u}
            AlgebraicGeometry.Scheme.instCategory.{u} x₀
            (@CategoryTheory.Precoverage.ZeroHypercover.toPreZeroHypercover.{u, u, u + 1}
              AlgebraicGeometry.Scheme.{u} AlgebraicGeometry.Scheme.instCategory.{u}
              (AlgebraicGeometry.Scheme.precoverage.{u} AlgebraicGeometry.IsOpenImmersion.{u}) x₀
              x₃)
            x₆)
          x₄)
        x₅]
  (x₇ :
    @CategoryTheory.Limits.PullbackCone.{u, u + 1} AlgebraicG
```


## [72] S c=70976 `CategoryTheory.ExponentiableMorphism.pushforwardId_hom_counit` L6 alpha (Mathlib.CategoryTheory.LocallyCartesianClosed.ExponentiableMorphism)
scope lines above:
```
universe v u
namespace CategoryTheory
open Category MonoidalCategory CategoryTheory.Functor Adjunction
open ChosenPullbacksAlong
variable {C : Type u} [Category.{v} C]
namespace ExponentiableMorphism
section
variable {I J : C} (f : I ⟶ J) [ChosenPullbacksAlong f] [ExponentiableMorphism f]
variable {f}
end
section
```
source header:
```lean
theorem pushforwardId_hom_counit (I : C) [ChosenPullbacksAlong (𝟙 I)]
    [ExponentiableMorphism (𝟙 I)] :
    Functor.whiskerRight (pushforwardId I).hom (pullback (𝟙 I)) ≫
      (id I).pullbackPushforwardAdj.counit =
      (pullbackPushforwardAdj (𝟙 I)).counit
```
render:
```lean
{x₀ : Type u}
  [inst_scmdb0 : CategoryTheory.Category.{v, u} x₀] (x₁ : x₀)
  [inst_scmdb1 :
    @CategoryTheory.ChosenPullbacksAlong.{v, u} x₀ inst_scmdb0 x₁ x₁
      (@CategoryTheory.CategoryStruct.id.{v, u} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v, u} x₀ inst_scmdb0) x₁)]
  [inst_scmdb2 :
    @CategoryTheory.ExponentiableMorphism.{v, u} x₀ inst_scmdb0 x₁ x₁
      (@CategoryTheory.CategoryStruct.id.{v, u} x₀
        (@CategoryTheory.Category.toCategoryStruct.{v, u} x₀ inst_scmdb0) x₁)
      inst_scmdb1] :
  @Eq.{max (u + 1) (v + 1)}
    (@Quiver.Hom.{max u v, max u v}
      (@CategoryTheory.Functor.{v, v, max u v, max u v}
        (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
        (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁)
        (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
        (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁))
      (@CategoryTheory.CategoryStruct.toQuiver.{max u v, max u v}
        (@CategoryTheory.Functor.{v, v, max u v, max u v}
          (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
          (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁)
          (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
          (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁))
        (@CategoryTheory.Category.toCategoryStruct.{max u v, max u v}
          (@CategoryTheory.Functor.{v, v, max u v, max u v}
            (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
            (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁)
            (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
            (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁))
          (@CategoryTheory.Functor.category.{v, v, max u v, max u v}
            (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
            (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁)
            (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
            (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁))))
      (@CategoryTheory.Functor.comp.{v, v, v, max u v, max u v, max u v}
        (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
        (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁)
        (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
        (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁)
        (@CategoryTheory.Over.{v, u} x₀ inst_scmdb0 x₁)
        (@CategoryTheory.instCategoryOver.{v, u} x₀ inst_scmdb0 x₁)
        (@CategoryTheory.ExponentiableMorphism.pushforward.{v, u} x₀ inst_scmdb0 x₁ x₁
          (@CategoryTheory.CategoryStruct.id.{v, u} x₀
            (@CategoryTheory.Category.toCategoryStruct.{v, u} x₀ inst_scmdb0) x₁)
          inst_scmdb1 inst_scmdb2)
        (@CategoryTheory.ChosenPullbacksAlong.pullback.{v, u} x₀ inst_scmdb0 x₁ x₁
          (@CategoryTheory.CategoryStruct.id.{v, u} x₀
            (@CategoryTheory.Category.toCategoryStruct.{v, u} x₀ inst_scmdb0) x₁)
          inst_scmdb1))
      (@CategoryTheory.Functor.id.{v, max 
```


## [73] S c=123760 `CategoryTheory.SmallObject.SuccStruct.arrowMap_ofCocone` L6 alpha (Mathlib.CategoryTheory.SmallObject.Iteration.FunctorOfCocone)
scope lines above:
```
universe u
namespace CategoryTheory
open Category Limits
namespace SmallObject
namespace SuccStruct
variable {C : Type*} [Category* C]
namespace ofCocone
set_option backward.defeqAttrib.useBackward true in
end ofCocone
set_option backward.defeqAttrib.useBackward true in
set_option backward.isDefEq.respectTransparency false in
variable {c} in
```
source header:
```lean
lemma arrowMap_ofCocone (i₁ i₂ : J) (h₁₂ : i₁ ≤ i₂) (h₂ : i₂ < j) :
    arrowMap (ofCocone c) i₁ i₂ h₁₂ h₂.le =
      Arrow.mk (F.map (homOfLE h₁₂ : ⟨i₁, lt_of_le_of_lt h₁₂ h₂⟩ ⟶ ⟨i₂, h₂⟩))
```
render:
```lean
{x₀ : Type u_1}
  [inst_scmdb0 : CategoryTheory.Category.{v_1, u_1} x₀] {x₁ : Type u}
  [inst_scmdb1 : LinearOrder.{u} x₁] {x₂ : x₁}
  {x₃ :
    @CategoryTheory.Functor.{u, v_1, u, u_1}
      (@Set.Elem.{u} x₁
        (@Set.Iio.{u} x₁
          (@PartialOrder.toPreorder.{u} x₁
            (@SemilatticeInf.toPartialOrder.{u} x₁
              (@Lattice.toSemilatticeInf.{u} x₁
                (@DistribLattice.toLattice.{u} x₁
                  (@instDistribLatticeOfLinearOrder.{u} x₁ inst_scmdb1)))))
          x₂))
      (@Preorder.smallCategory.{u}
        (@Set.Elem.{u} x₁
          (@Set.Iio.{u} x₁
            (@PartialOrder.toPreorder.{u} x₁
              (@SemilatticeInf.toPartialOrder.{u} x₁
                (@Lattice.toSemilatticeInf.{u} x₁
                  (@DistribLattice.toLattice.{u} x₁
                    (@instDistribLatticeOfLinearOrder.{u} x₁ inst_scmdb1)))))
            x₂))
        (@Subtype.preorder.{u} x₁
          (@PartialOrder.toPreorder.{u} x₁
            (@SemilatticeInf.toPartialOrder.{u} x₁
              (@Lattice.toSemilatticeInf.{u} x₁
                (@DistribLattice.toLattice.{u} x₁
                  (@instDistribLatticeOfLinearOrder.{u} x₁ inst_scmdb1)))))
          fun (x_scmdb0 : x₁) ↦
          @Membership.mem.{u, u} x₁ (Set.{u} x₁) (@Set.instMembership.{u} x₁)
            (@Set.Iio.{u} x₁
              (@PartialOrder.toPreorder.{u} x₁
                (@SemilatticeInf.toPartialOrder.{u} x₁
                  (@Lattice.toSemilatticeInf.{u} x₁
                    (@DistribLattice.toLattice.{u} x₁
                      (@instDistribLatticeOfLinearOrder.{u} x₁ inst_scmdb1)))))
              x₂)
            x_scmdb0))
      x₀ inst_scmdb0}
  (x₄ :
    @CategoryTheory.Limits.Cocone.{u, v_1, u, u_1}
      (@Set.Elem.{u} x₁
        (@Set.Iio.{u} x₁
          (@PartialOrder.toPreorder.{u} x₁
            (@SemilatticeInf.toPartialOrder.{u} x₁
              (@Lattice.toSemilatticeInf.{u} x₁
                (@DistribLattice.toLattice.{u} x₁
                  (@instDistribLatticeOfLinearOrder.{u} x₁ inst_scmdb1)))))
          x₂))
      (@Preorder.smallCategory.{u}
        (@Set.Elem.{u} x₁
          (@Set.Iio.{u} x₁
            (@PartialOrder.toPreorder.{u} x₁
              (@SemilatticeInf.toPartialOrder.{u} x₁
                (@Lattice.toSemilatticeInf.{u} x₁
                  (@DistribLattice.toLattice.{u} x₁
                    (@instDistribLatticeOfLinearOrder.{u} x₁ inst_scmdb1)))))
            x₂))
        (@Subtype.preorder.{u} x₁
          (@PartialOrder.toPreorder.{u} x₁
            (@SemilatticeInf.toPartialOrder.{u} x₁
              (@Lattice.toSemilatticeInf.{u} x₁
                (@DistribLattice.toLattice.{u} x₁
                  (@instDistribLatticeOfLinearOrder.{u} x₁ inst_scmdb1)))))
          fun (x_scmdb1 : x₁) ↦
          @Membership.mem.{u, u} x₁ (Set.{u} x₁) (@Set.instMembership.{u} x₁)
            (@Set.Iio.{u} x₁
              (@PartialOrder.toPreorder.{u} x₁
                (@SemilatticeInf.toPartialOrd
```


## [74] S c=363013 `MeasureTheory.volume_preserving_piFinSuccAbove` L6 alpha (Mathlib.MeasureTheory.Constructions.Pi)
scope lines above:
```
section Tprod
open List
variable {δ : Type*} {X : δ → Type*} [∀ i, MeasurableSpace (X i)]
set_option backward.isDefEq.respectTransparency false in
set_option backward.isDefEq.respectTransparency false in
end Tprod
section Encodable
open List
variable [Encodable ι]
open scoped Classical in
end Encodable
variable {μ}
variable (μ)
variable [∀ i, SigmaFinite (μ i)]
omit [∀ i, SigmaFinite (μ i)] in
variable {μ}
section Intervals
variable [∀ i, PartialOrder (α i)] [∀ i, NullSingletonClass (μ i)]
end Intervals
variable (μ)
end Measure
open Measure
section MeasurePreserving
variable {m : ∀ i, MeasurableSpace (α i)} (μ : ∀ i, Measure (α i)) [∀ i, SigmaFinite (μ i)]
variable [Fintype ι']
```
source header:
```lean
theorem volume_preserving_piFinSuccAbove {n : ℕ} (α : Fin (n + 1) → Type u)
    [∀ i, MeasureSpace (α i)] [∀ i, SigmaFinite (volume : Measure (α i))] (i : Fin (n + 1)) :
    MeasurePreserving (MeasurableEquiv.piFinSuccAbove α i)
```
render:
```lean
{x₀ : Nat}
  (x₁ :
    Fin
        (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
          (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))) →
      Type u)
  [inst_scmdb0 :
    (x₂ :
        Fin
          (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
            (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))) →
      MeasureTheory.MeasureSpace.{u} (x₁ x₂)]
  [∀
      (x₃ :
        Fin
          (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
            (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))),
      @MeasureTheory.SigmaFinite.{u} (x₁ x₃)
        (@MeasureTheory.MeasureSpace.toMeasurableSpace.{u} (x₁ x₃) (inst_scmdb0 x₃))
        (@MeasureTheory.MeasureSpace.volume.{u} (x₁ x₃) (inst_scmdb0 x₃))]
  (x₄ :
    Fin
      (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
        (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))) :
  @MeasureTheory.MeasurePreserving.{u, u}
    ((x_scmdb0 :
        Fin
          (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
            (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))) →
      x₁ x_scmdb0)
    (Prod.{u, u} (x₁ x₄) ((x_scmdb1 : Fin x₀) → x₁ (@Fin.succAbove x₀ x₄ x_scmdb1)))
    (@MeasurableSpace.pi.{0, u}
      (Fin
        (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
          (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
      x₁
      fun
        (x_scmdb2 :
          Fin
            (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
              (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))) ↦
      @MeasureTheory.MeasureSpace.toMeasurableSpace.{u} (x₁ x_scmdb2) (inst_scmdb0 x_scmdb2))
    (@Prod.instMeasurableSpace.{u, u} (x₁ x₄)
      ((x_scmdb1 : Fin x₀) → x₁ (@Fin.succAbove x₀ x₄ x_scmdb1))
      (@MeasureTheory.MeasureSpace.toMeasurableSpace.{u} (x₁ x₄) (inst_scmdb0 x₄))
      (@MeasurableSpace.pi.{0, u} (Fin x₀)
        (fun (x_scmdb3 : Fin x₀) ↦ x₁ (@Fin.succAbove x₀ x₄ x_scmdb3)) fun (x_scmdb4 : Fin x₀) ↦
        @MeasureTheory.MeasureSpace.toMeasurableSpace.{u} (x₁ (@Fin.succAbove x₀ x₄ x_scmdb4))
          (inst_scmdb0 (@Fin.succAbove x₀ x₄ x_scmdb4))))
    (@DFunLike.coe.{u + 1, u + 1, u + 1}
      (@MeasurableEquiv.{u, u}
        ((x_scmdb0 :
            Fin
              (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
                (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1))))) →
          x₁ x_scmdb0)
        (Prod.{u, u} (x₁ x₄) ((x_scmdb1 : Fin x₀) → x₁ (@Fin.succAbove x₀ x₄ x_scmdb1)))
        (@MeasurableSpace.pi.{0, u}
          (Fin
            (@HAdd.hAdd.{0, 0, 0} Nat Nat Nat (@instHAdd.{0} Nat instAddNat) x₀
              (@OfNat.ofNat.{0} Nat (nat_lit 1) (instOfNatNat (nat_lit 1)))))
          x₁
          fun
            (x_scmdb5 :
              Fin
                (@HAdd.hAdd.{0, 0
```


## [75] S c=554248 `UniformConvergenceCLM.isUniformEmbedding_postcomp` L6 alpha (Mathlib.Topology.Algebra.Module.Spaces.UniformConvergenceCLM)
scope lines above:
```
open Bornology Filter Function Set Topology
open scoped UniformConvergence Uniformity
variable {𝕜₁ 𝕜₂ : Type*} [NormedField 𝕜₁] [NormedField 𝕜₂] (σ : 𝕜₁ →+* 𝕜₂)
variable (F)
scoped[UniformConvergenceCLM]
scoped[UniformConvergenceCLM]
namespace UniformConvergenceCLM
section Tower
variable {S T : Type*} [TopologicalSpace F] [IsTopologicalAddGroup F]
variable [Monoid S] [DistribMulAction S F] [SMulCommClass 𝕜₂ S F] [ContinuousConstSMul S F]
variable [Monoid T] [DistribMulAction T F] [SMulCommClass 𝕜₂ T F] [ContinuousConstSMul T F]
end Tower
variable {F} in
variable {σ F} in
variable {σ F} in
set_option backward.isDefEq.respectTransparency false in
variable {F} in
```
source header:
```lean
theorem isUniformEmbedding_postcomp
    [AddCommGroup G] [UniformSpace G] [IsUniformAddGroup G]
    {𝕜₃ : Type*} [NormedField 𝕜₃] [Module 𝕜₃ G]
    {τ : 𝕜₂ →+* 𝕜₃} {ρ : 𝕜₁ →+* 𝕜₃} [RingHomCompTriple σ τ ρ] [UniformSpace F] [IsUniformAddGroup F]
    (g : F →SL[τ] G) (hg : IsUniformEmbedding g) (𝔖 : Set (Set E)) :
    IsUniformEmbedding (α := E →SLᵤ[σ, 𝔖] F) (β := E →SLᵤ[ρ, 𝔖] G)
      g.comp
```
render:
```lean
{x₀ : Type u_1}
  {x₁ : Type u_2} [inst_scmdb0 : NormedField.{u_1} x₀] [inst_scmdb1 : NormedField.{u_2} x₁]
  (x₂ :
    @RingHom.{u_1, u_2} x₀ x₁
      (@Semiring.toNonAssocSemiring.{u_1} x₀
        (@DivisionSemiring.toSemiring.{u_1} x₀
          (@Semifield.toDivisionSemiring.{u_1} x₀
            (@Field.toSemifield.{u_1} x₀ (@NormedField.toField.{u_1} x₀ inst_scmdb0)))))
      (@Semiring.toNonAssocSemiring.{u_2} x₁
        (@DivisionSemiring.toSemiring.{u_2} x₁
          (@Semifield.toDivisionSemiring.{u_2} x₁
            (@Field.toSemifield.{u_2} x₁ (@NormedField.toField.{u_2} x₁ inst_scmdb1))))))
  {x₃ : Type u_3} {x₄ : Type u_4} {x₅ : Type u_5} [inst_scmdb2 : AddCommGroup.{u_3} x₃]
  [inst_scmdb3 :
    @Module.{u_1, u_3} x₀ x₃
      (@DivisionSemiring.toSemiring.{u_1} x₀
        (@Semifield.toDivisionSemiring.{u_1} x₀
          (@Field.toSemifield.{u_1} x₀ (@NormedField.toField.{u_1} x₀ inst_scmdb0))))
      (@AddCommGroup.toAddCommMonoid.{u_3} x₃ inst_scmdb2)]
  [inst_scmdb4 : TopologicalSpace.{u_3} x₃] [inst_scmdb5 : AddCommGroup.{u_4} x₄]
  [inst_scmdb6 :
    @Module.{u_2, u_4} x₁ x₄
      (@DivisionSemiring.toSemiring.{u_2} x₁
        (@Semifield.toDivisionSemiring.{u_2} x₁
          (@Field.toSemifield.{u_2} x₁ (@NormedField.toField.{u_2} x₁ inst_scmdb1))))
      (@AddCommGroup.toAddCommMonoid.{u_4} x₄ inst_scmdb5)]
  [inst_scmdb7 : AddCommGroup.{u_5} x₅] [inst_scmdb8 : UniformSpace.{u_5} x₅]
  [inst_scmdb9 :
    @IsUniformAddGroup.{u_5} x₅ inst_scmdb8 (@AddCommGroup.toAddGroup.{u_5} x₅ inst_scmdb7)]
  {x₆ : Type u_6} [inst_scmdb10 : NormedField.{u_6} x₆]
  [inst_scmdb11 :
    @Module.{u_6, u_5} x₆ x₅
      (@DivisionSemiring.toSemiring.{u_6} x₆
        (@Semifield.toDivisionSemiring.{u_6} x₆
          (@Field.toSemifield.{u_6} x₆ (@NormedField.toField.{u_6} x₆ inst_scmdb10))))
      (@AddCommGroup.toAddCommMonoid.{u_5} x₅ inst_scmdb7)]
  {x₇ :
    @RingHom.{u_2, u_6} x₁ x₆
      (@Semiring.toNonAssocSemiring.{u_2} x₁
        (@DivisionSemiring.toSemiring.{u_2} x₁
          (@Semifield.toDivisionSemiring.{u_2} x₁
            (@Field.toSemifield.{u_2} x₁ (@NormedField.toField.{u_2} x₁ inst_scmdb1)))))
      (@Semiring.toNonAssocSemiring.{u_6} x₆
        (@DivisionSemiring.toSemiring.{u_6} x₆
          (@Semifield.toDivisionSemiring.{u_6} x₆
            (@Field.toSemifield.{u_6} x₆ (@NormedField.toField.{u_6} x₆ inst_scmdb10)))))}
  {x₈ :
    @RingHom.{u_1, u_6} x₀ x₆
      (@Semiring.toNonAssocSemiring.{u_1} x₀
        (@DivisionSemiring.toSemiring.{u_1} x₀
          (@Semifield.toDivisionSemiring.{u_1} x₀
            (@Field.toSemifield.{u_1} x₀ (@NormedField.toField.{u_1} x₀ inst_scmdb0)))))
      (@Semiring.toNonAssocSemiring.{u_6} x₆
        (@DivisionSemiring.toSemiring.{u_6} x₆
          (@Semifield.toDivisionSemiring.{u_6} x₆
            (@Field.toSemifield.{u_6} x₆ (@NormedField.toField.{u_6} x₆ inst_scmdb10)))))}
  [inst_scmdb12 :
    @RingHomCompTriple.{u_1, u_2, u_6} x₀ x₁ x₆
      (@DivisionSemiring.toSemiring.{u_1} x₀
     
```
