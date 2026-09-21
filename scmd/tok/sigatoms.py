"""The signature-channel splice list — `ms16ks`'s additions beyond the tactic completions.

FROZEN, WITH PROVENANCE, LIKE `COMPLETION_TACTICS`. Derived once from the sigkeys_v1 export
(`tools/measure/signature_keys.py --export`, sigkeys.jsonl sha256
6050a9c3ece6ad99… — the full digest is in `$corpus_root/sigkeys_v1/summary.json`, node1,
2026-08-21): the 256 most frequent `Name/arity` head atoms over every conclusion (depth 8) and
binder (depth 4) key path of 216,608 declarations — 76.17% of the 1,877,571 const-atom
occurrences. The tail is NOT spliced and that is the honest degradation: a rare constant falls
back to ordinary BPE pieces of its own name, which is still its name, while an UNK or an alias
would be a different constant wearing it.

`SIG_TOKEN` is the channel separator. An ordinary high-id vocab entry, spliced like any other —
NEVER a `SPECIAL_TOKENS` entry, because the eight special ids 0–7 are frozen under every artifact
and shard (`check_vocab_layout` pins them), and never `<ptr:`-shaped, which the layout check
refuses outright. The six structural atoms are DiscrTree's non-const key kinds as
`tools/measure/signature_keys.py` renders them; most are single tokens already and
`plan_completion` skips those for free.
"""
from __future__ import annotations

from typing import Final

#: The channel separator, exactly as `scmd.data.premise.premise_sig_suffix` writes it.
SIG_TOKEN: Final[str] = "<sig>"

#: DiscrTree's non-const key kinds, `signature_keys.py`'s compact alphabet.
SIG_STRUCTURAL_ATOMS: Final[tuple[str, ...]] = ("*", "?", ">", "#", "v", "j")

#: The frozen top-256 head atoms, ranked by (-count, atom) at export time.
SIG_HEAD_ATOMS: Final[tuple[str, ...]] = (
    "Eq/3", "Nat/0", "Real/0", "Set/1",
    "Quiver.Hom/4", "CategoryTheory.Category/1", "TopologicalSpace/1", "Module/4",
    "Iff/2", "CategoryTheory.Functor/4", "LE.le/4", "CommRing/1",
    "NormedAddCommGroup/1", "Int/0", "Subtype/2", "NormedSpace/4",
    "Algebra/4", "MeasurableSpace/1", "Finset/1", "Membership.mem/5",
    "DFunLike.coe/6", "Semiring/1", "AddCommGroup/1", "Submodule/5",
    "Not/1", "AddCommMonoid/1", "Prod/2", "Fin/1",
    "Complex/0", "MeasureTheory.Measure/2", "CommSemiring/1", "ENNReal/0",
    "LT.lt/4", "Membership.mem/4", "Opposite/1", "LinearMap/11",
    "Field/1", "Polynomial/2", "Filter/1", "AlgebraicGeometry.Scheme/0",
    "LinearOrder/1", "NontriviallyNormedField/1", "Preorder/1", "Fintype/1",
    "Ring/1", "RingHom/4", "List/1", "Group/1",
    "PartialOrder/1", "NNReal/0", "Exists/2", "Matrix/3",
    "HMul.hMul/6", "Equiv/2", "DFunLike.coe/5", "Finsupp/3",
    "IsScalarTower/6", "Ordinal/0", "ENat/0", "HasSubset.Subset/4",
    "HAdd.hAdd/6", "HomologicalComplex/5", "ContinuousLinearMap/13", "Subgroup/2",
    "SimplexCategory/0", "Cardinal/0", "RingHom.id/2", "Monoid/1",
    "InnerProductSpace/4", "Multiset/1", "SimpleGraph/1", "WithTop/1",
    "ChartedSpace/4", "CategoryTheory.Discrete/1", "SeminormedAddCommGroup/1", "MonoidHom/4",
    "ModelWithCorners/7", "CategoryTheory.ObjectProperty.FullSubcategory/3", "Function.Injective/3", "Submonoid/2",
    "Filter.Tendsto/5", "Units/2", "Module.Finite/5", "TopologicalSpace.Opens/2",
    "AddMonoidAlgebra/3", "CategoryTheory.Limits.WalkingPair/0", "HPow.hPow/6", "CategoryTheory.Preadditive/2",
    "CategoryTheory.Limits.HasZeroMorphisms/2", "CategoryTheory.Iso/4", "Zero/1", "Nonempty/1",
    "Mul/1", "Fact/1", "Finite/1", "SMul/2",
    "CompleteSpace/2", "CategoryTheory.MorphismProperty/2", "RCLike/1", "SMulCommClass/5",
    "UniformSpace/1", "HSMul.hSMul/6", "AlgHom/8", "Rat/0",
    "IsStrictOrderedRing/3", "CommMonoid/1", "IsDomain/2", "Continuous/5",
    "EReal/0", "StarRing/2", "Opposite.op/2", "HSub.hSub/6",
    "Sum/2", "HasQuotient.Quotient/4", "ComplexShape/1", "CategoryTheory.ShortComplex/3",
    "MvPowerSeries/2", "Nontrivial/1", "CommRingCat/0", "Filter.Eventually/3",
    "CategoryTheory.MonoidalCategory/2", "Norm.norm/3", "LinearEquiv/14", "ProbabilityTheory.Kernel/4",
    "WithBot/1", "AddTorsor/3", "ContinuousMap/4", "CovariantClass/4",
    "SetLike.coe/4", "IsLocalization'/6", "HDiv.hDiv/6", "LieRing/1",
    "LE.le/2", "nhds/3", "MetricSpace/1", "ModuleCat/2",
    "Nat.Prime/1", "Function.Surjective/3", "MeasureTheory.ae/5", "TopCat/0",
    "PUnit/0", "PseudoEMetricSpace/1", "TensorProduct/8", "Dvd.dvd/4",
    "BorelSpace/3", "Sigma/2", "PseudoMetricSpace/1", "Module.Basis/6",
    "MeasurableSet/3", "NatCast.natCast/3", "CategoryTheory.Abelian/2", "Subalgebra/5",
    "Set.image/4", "DFunLike/3", "LieAlgebra/4", "IntermediateField/5",
    "CategoryTheory.GrothendieckTopology/2", "Filter.EventuallyEq/5", "Measurable/5", "CategoryTheory.IsIso/5",
    "MeasureTheory.Integrable/7", "NormedAddTorsor/4", "Matroid/1", "Option/1",
    "ZMod/1", "AddMonoid/1", "CategoryTheory.Limits.WalkingParallelPair/0", "CategoryTheory.Limits.HasLimit/5",
    "CategoryTheory.Limits.WidePullbackShape/1", "NormedField/1", "Finset.sum/5", "IsOrderedAddMonoid/3",
    "OrderTopology/3", "CategoryTheory.MonoidalCategoryStruct.tensorObj/5", "CategoryTheory.HasShift/4", "MulOneClass/1",
    "Neg.neg/3", "NonUnitalNonAssocSemiring/1", "Set.Nonempty/2", "CategoryTheory.Limits.HasZeroObject/2",
    "Or/2", "MulAction/3", "LE/1", "nonZeroDivisors/2",
    "T2Space/2", "AddGroup/1", "MulOpposite/1", "ContinuousOn/6",
    "NeZero/3", "AddMonoidHom/4", "CategoryTheory.Limits.HasColimit/5", "Function.comp/5",
    "setOf/2", "AffineSubspace/7", "Bool/0", "AlgEquiv/8",
    "AddSubgroup/2", "One/1", "FirstOrder.Language/0", "Rep/4",
    "Add/1", "Bundle.TotalSpace/3", "DivisionRing/1", "Inv.inv/3",
    "OreLocalization/6", "WeierstrassCurve/1", "Monotone/5", "And/2",
    "IsTopologicalAddGroup/3", "MeasureTheory.IsFiniteMeasure/3", "Disjoint/5", "IsUnit/3",
    "LieSubmodule/8", "FirstOrder.Language.Structure/2", "RingHomInvPair/6", "Subsingleton/1",
    "IsOpen/3", "Set.Finite/2", "Quotient/2", "IsClosed/3",
    "Filter.atTop/2", "SetLike/2", "NormedAlgebra/4", "RelIso/4",
    "NonAssocSemiring/1", "CategoryTheory.Over/3", "Module.finrank/5", "MeasureTheory.AEEqFun/5",
    "CategoryTheory.Limits.HasLimitsOfShape/4", "CommGroup/1", "Set.range/3", "CharZero/2",
    "ContinuousSMul/5", "Top.top/2", "Multiplicative/1", "UpperHalfPlane/0",
    "CompleteLattice/1", "ContinuousConstSMul/4", "CommMonoidWithZero/1", "PNat/0",
    "OrderDual/1", "CompHausLike/1", "SimpleGraph.Walk/4", "Set.preimage/4",
    "NumberField.InfinitePlace/2", "CategoryTheory.Limits.Cocone/5", "IsWellFounded/2", "CategoryTheory.Mono/5",
    "Min.min/4", "nhdsWithin/4", "LieRingModule/4", "iSup/4",
    "Finset.card/2", "Valuation/4", "Real.Angle/0", "DFinsupp/3",
)

#: Everything `ms16ks` splices beyond `COMPLETION_TACTICS`, in splice order.
SIG_COMPLETIONS: Final[tuple[str, ...]] = (SIG_TOKEN, *SIG_STRUCTURAL_ATOMS, *SIG_HEAD_ATOMS)
