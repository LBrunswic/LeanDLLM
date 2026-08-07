# Verified proofs — what the SCMD pilot actually accepted

## Stage A — the unselected 200-target probe, n = 4

The honest population. 200 `file`-test targets drawn by `probe_targets` at seed 0 and pinned by name, 4 draws each, checkpoint `step_00263800` (epoch 99, EMA weights), temperature 0.7, seeded on CUDA. Headline **pass@1 = 0.10375 (83/800)**. The targets are genuinely held out: 0 of the 200 fall inside the 168,807-row training universe.

**83 verified candidates over 27 distinct targets** of 800 drawn.

- **50/83 (60.2%)** are the single string `rfl`.
- **17** distinct accepted proofs in total.
- **55/83** are `zero_gold` targets — the gold proof cites no premise, so there is nothing to select and C1's regime does not apply.
- **59/83** emitted **zero pointers and cite no `BASE` name**: proved without using the presented set at all.

### Accepted proofs by frequency

| n | accepted proof |
|---:|---|
| 50 | `rfl` |
| 4 | `HasDerivAtFilter.add hf hg` |
| 4 | `Set.mem_univ x` |
| 4 | `Set.mem_prod` |
| 4 | `DFunLike.ext' h` |
| 4 | `.rfl` |
| 2 | `Set.mem_bijective` |
| 2 | `by⏎   aesop` |
| 1 | `Function.bijective_id` |
| 1 | `by⏎   simp [PowerSeries.X, PowerSeries.C]` |
| 1 | `Finset.image₂_distrib_subset_right inf_sup_right` |
| 1 | `by⏎   simp [groupCohomology.cocyclesMap]` |
| 1 | `by⏎   ext x⏎   simp` |
| 1 | `by⏎   ⏎   simp` |
| 1 | `hasDerivAtFilter_const_add_iff c` |
| 1 | `by⏎   simp [CategoryTheory.CartesianMonoidalCategory.ofChosenFiniteProducts.tensorHom]` |
| 1 | `by⏎   simp []` |

### Successes that are NOT the gold proof

**13 of 83** accepted proofs differ from gold byte-for-byte — Lean accepts any proof of the statement, so these are routes the model found rather than reproduced. (Byte equality is conservative: whitespace counts as a difference, so this understates agreement and cannot overstate novelty.)

| target | accepted proof | gold proof |
|---|---|---|
| `AdicCompletion.evalOneₐ_comp_algebraMap_eq_mk` | `by⏎   ext x⏎   simp` | `rfl` |
| `AdicCompletion.evalOneₐ_comp_algebraMap_eq_mk` | `by⏎   ⏎   simp` | `rfl` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `CategoryTheory.CartesianMonoidalCategory.ofChosenFiniteProducts.rightUnitor_naturality` | `by⏎   simp []` | `by⏎   simp [CategoryTheory.CartesianMonoidalCategory.ofChosenFiniteProducts.tensorHom]` |
| `PowerSeries.X_apply` | `by⏎   simp [PowerSeries.X, PowerSeries.C]` | `rfl` |
| `SSet.Subcomplex.preimage_unionProd` | `by⏎   aesop` | `rfl` |
| `SSet.Subcomplex.preimage_unionProd` | `by⏎   aesop` | `rfl` |
| `Set.setOf_bijective` | `Set.mem_bijective` | `Function.bijective_id` |
| `Set.setOf_bijective` | `Set.mem_bijective` | `Function.bijective_id` |
| `groupCohomology.cocyclesMap_id` | `by⏎   simp [groupCohomology.cocyclesMap]` | `HomologicalComplex.cyclesMap_id _ _` |

### Every success

`n_gold` is how many premises the gold proof cites; `K` is how many slots `BASE` presented; `ptr` is how many pointer tokens the accepted proof emitted.

| # | target | draw | n_gold | K | ptr | accepted proof | gold proof |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | `AdicCompletion.evalOneₐ_comp_algebraMap_eq_mk` | 1 | 0 | 8 | 0 | `by⏎   ext x⏎   simp` | `rfl` |
| 2 | `AdicCompletion.evalOneₐ_comp_algebraMap_eq_mk` | 3 | 0 | 8 | 0 | `by⏎   ⏎   simp` | `rfl` |
| 3 | `AdicCompletion.evalₐ_of` | 0 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 4 | `AdicCompletion.evalₐ_of` | 1 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 5 | `AdicCompletion.evalₐ_of` | 2 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 6 | `AdicCompletion.evalₐ_of` | 3 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 7 | `AffineEquiv.linear_mk'` | 0 | 0 | 8 | 0 | `rfl` | `rfl` |
| 8 | `AffineEquiv.linear_mk'` | 1 | 0 | 8 | 0 | `rfl` | `rfl` |
| 9 | `AffineEquiv.linear_mk'` | 2 | 0 | 8 | 0 | `rfl` | `rfl` |
| 10 | `AffineEquiv.linear_mk'` | 3 | 0 | 8 | 0 | `rfl` | `rfl` |
| 11 | `AffineEquiv.linear_ofLinearEquiv` | 0 | 0 | 16 | 0 | `rfl` | `rfl` |
| 12 | `AffineEquiv.linear_ofLinearEquiv` | 2 | 0 | 16 | 0 | `rfl` | `rfl` |
| 13 | `AffineEquiv.linear_ofLinearEquiv` | 3 | 0 | 16 | 0 | `rfl` | `rfl` |
| 14 | `CategoryTheory.CartesianMonoidalCategory.ofChosenFiniteProducts.rightUnitor_naturality` | 1 | 1 | 16 | 1 | `by⏎   simp [CategoryTheory.CartesianMonoidalCategory.ofChosenFiniteProducts.tensorHom]` | `by⏎   simp [CategoryTheory.CartesianMonoidalCategory.ofChosenFiniteProducts.tensorHom]` |
| 15 | `CategoryTheory.CartesianMonoidalCategory.ofChosenFiniteProducts.rightUnitor_naturality` | 2 | 1 | 16 | 0 | `by⏎   simp []` | `by⏎   simp [CategoryTheory.CartesianMonoidalCategory.ofChosenFiniteProducts.tensorHom]` |
| 16 | `CommGrpTypeEquivalenceCommGrp.inverse_obj_one` | 0 | 0 | 64 | 0 | `rfl` | `rfl` |
| 17 | `CommGrpTypeEquivalenceCommGrp.inverse_obj_one` | 1 | 0 | 64 | 0 | `rfl` | `rfl` |
| 18 | `CommGrpTypeEquivalenceCommGrp.inverse_obj_one` | 2 | 0 | 64 | 0 | `rfl` | `rfl` |
| 19 | `CommGrpTypeEquivalenceCommGrp.inverse_obj_one` | 3 | 0 | 64 | 0 | `rfl` | `rfl` |
| 20 | `ContinuousAffineMap.vsub_contLinear` | 0 | 0 | 8 | 0 | `rfl` | `rfl` |
| 21 | `ContinuousAffineMap.vsub_contLinear` | 1 | 0 | 8 | 0 | `rfl` | `rfl` |
| 22 | `ContinuousAffineMap.vsub_contLinear` | 2 | 0 | 8 | 0 | `rfl` | `rfl` |
| 23 | `ContinuousAffineMap.vsub_contLinear` | 3 | 0 | 8 | 0 | `rfl` | `rfl` |
| 24 | `Finset.infs_sups_subset_right` | 0 | 2 | 8 | 2 | `Finset.image₂_distrib_subset_right inf_sup_right` | `Finset.image₂_distrib_subset_right inf_sup_right` |
| 25 | `Finsupp.fst_sumFinsuppEquivProdFinsupp` | 0 | 0 | 8 | 0 | `rfl` | `rfl` |
| 26 | `Finsupp.fst_sumFinsuppEquivProdFinsupp` | 1 | 0 | 8 | 0 | `rfl` | `rfl` |
| 27 | `Finsupp.fst_sumFinsuppEquivProdFinsupp` | 2 | 0 | 8 | 0 | `rfl` | `rfl` |
| 28 | `Finsupp.fst_sumFinsuppEquivProdFinsupp` | 3 | 0 | 8 | 0 | `rfl` | `rfl` |
| 29 | `FreeMonoid.toList_ofList` | 0 | 0 | 64 | 0 | `rfl` | `rfl` |
| 30 | `FreeMonoid.toList_ofList` | 2 | 0 | 64 | 0 | `rfl` | `rfl` |
| 31 | `FreeMonoid.toList_one` | 0 | 0 | 32 | 0 | `rfl` | `rfl` |
| 32 | `FreeMonoid.toList_one` | 1 | 0 | 32 | 0 | `rfl` | `rfl` |
| 33 | `FreeMonoid.toList_one` | 2 | 0 | 32 | 0 | `rfl` | `rfl` |
| 34 | `FreeMonoid.toList_one` | 3 | 0 | 32 | 0 | `rfl` | `rfl` |
| 35 | `HasDerivAt.add` | 0 | 1 | 32 | 1 | `HasDerivAtFilter.add hf hg` | `HasDerivAtFilter.add hf hg` |
| 36 | `HasDerivAt.add` | 1 | 1 | 32 | 1 | `HasDerivAtFilter.add hf hg` | `HasDerivAtFilter.add hf hg` |
| 37 | `HasDerivAt.add` | 2 | 1 | 32 | 1 | `HasDerivAtFilter.add hf hg` | `HasDerivAtFilter.add hf hg` |
| 38 | `HasDerivAt.add` | 3 | 1 | 32 | 1 | `HasDerivAtFilter.add hf hg` | `HasDerivAtFilter.add hf hg` |
| 39 | `HopfAlgCat.of_comul` | 0 | 0 | 32 | 0 | `rfl` | `rfl` |
| 40 | `HopfAlgCat.of_comul` | 1 | 0 | 32 | 0 | `rfl` | `rfl` |
| 41 | `HopfAlgCat.of_comul` | 2 | 0 | 32 | 0 | `rfl` | `rfl` |
| 42 | `HopfAlgCat.of_comul` | 3 | 0 | 32 | 0 | `rfl` | `rfl` |
| 43 | `LinearIsometryEquiv.coe_inv` | 0 | 0 | 64 | 0 | `rfl` | `rfl` |
| 44 | `LinearIsometryEquiv.coe_inv` | 1 | 0 | 64 | 0 | `rfl` | `rfl` |
| 45 | `LinearIsometryEquiv.coe_inv` | 2 | 0 | 64 | 0 | `rfl` | `rfl` |
| 46 | `LinearIsometryEquiv.coe_inv` | 3 | 0 | 64 | 0 | `rfl` | `rfl` |
| 47 | `LinearMap.coe_toContinuousLinearMap_symm` | 0 | 0 | 16 | 0 | `rfl` | `rfl` |
| 48 | `LinearMap.coe_toContinuousLinearMap_symm` | 1 | 0 | 16 | 0 | `rfl` | `rfl` |
| 49 | `LinearMap.coe_toContinuousLinearMap_symm` | 2 | 0 | 16 | 0 | `rfl` | `rfl` |
| 50 | `LinearMap.coe_toContinuousLinearMap_symm` | 3 | 0 | 16 | 0 | `rfl` | `rfl` |
| 51 | `Multiset.powersetCard_coe'` | 2 | 0 | 16 | 0 | `rfl` | `rfl` |
| 52 | `NonUnitalAlgebra.mem_top` | 0 | 1 | 64 | 1 | `Set.mem_univ x` | `Set.mem_univ x` |
| 53 | `NonUnitalAlgebra.mem_top` | 1 | 1 | 64 | 1 | `Set.mem_univ x` | `Set.mem_univ x` |
| 54 | `NonUnitalAlgebra.mem_top` | 2 | 1 | 64 | 1 | `Set.mem_univ x` | `Set.mem_univ x` |
| 55 | `NonUnitalAlgebra.mem_top` | 3 | 1 | 64 | 1 | `Set.mem_univ x` | `Set.mem_univ x` |
| 56 | `NonUnitalSubalgebra.mem_prod` | 0 | 1 | 32 | 1 | `Set.mem_prod` | `Set.mem_prod` |
| 57 | `NonUnitalSubalgebra.mem_prod` | 1 | 1 | 32 | 1 | `Set.mem_prod` | `Set.mem_prod` |
| 58 | `NonUnitalSubalgebra.mem_prod` | 2 | 1 | 32 | 1 | `Set.mem_prod` | `Set.mem_prod` |
| 59 | `NonUnitalSubalgebra.mem_prod` | 3 | 1 | 32 | 1 | `Set.mem_prod` | `Set.mem_prod` |
| 60 | `PowerSeries.X_apply` | 1 | 0 | 64 | 2 | `by⏎   simp [PowerSeries.X, PowerSeries.C]` | `rfl` |
| 61 | `ProperCone.mem_dual` | 0 | 0 | 64 | 0 | `.rfl` | `.rfl` |
| 62 | `ProperCone.mem_dual` | 1 | 0 | 64 | 0 | `.rfl` | `.rfl` |
| 63 | `ProperCone.mem_dual` | 2 | 0 | 64 | 0 | `.rfl` | `.rfl` |
| 64 | `ProperCone.mem_dual` | 3 | 0 | 64 | 0 | `.rfl` | `.rfl` |
| 65 | `SSet.Subcomplex.preimage_unionProd` | 1 | 0 | 16 | 0 | `by⏎   aesop` | `rfl` |
| 66 | `SSet.Subcomplex.preimage_unionProd` | 2 | 0 | 16 | 0 | `by⏎   aesop` | `rfl` |
| 67 | `Set.setOf_bijective` | 0 | 1 | 64 | 1 | `Function.bijective_id` | `Function.bijective_id` |
| 68 | `Set.setOf_bijective` | 2 | 1 | 64 | 1 | `Set.mem_bijective` | `Function.bijective_id` |
| 69 | `Set.setOf_bijective` | 3 | 1 | 64 | 1 | `Set.mem_bijective` | `Function.bijective_id` |
| 70 | `SpectralMap.copy_eq` | 0 | 1 | 8 | 1 | `DFunLike.ext' h` | `DFunLike.ext' h` |
| 71 | `SpectralMap.copy_eq` | 1 | 1 | 8 | 1 | `DFunLike.ext' h` | `DFunLike.ext' h` |
| 72 | `SpectralMap.copy_eq` | 2 | 1 | 8 | 1 | `DFunLike.ext' h` | `DFunLike.ext' h` |
| 73 | `SpectralMap.copy_eq` | 3 | 1 | 8 | 1 | `DFunLike.ext' h` | `DFunLike.ext' h` |
| 74 | `WeierstrassCurve.Affine.nonsingularPointEquivSubtype_some` | 0 | 0 | 32 | 0 | `rfl` | `rfl` |
| 75 | `WeierstrassCurve.Affine.nonsingularPointEquivSubtype_some` | 1 | 0 | 32 | 0 | `rfl` | `rfl` |
| 76 | `WeierstrassCurve.Affine.nonsingularPointEquivSubtype_some` | 2 | 0 | 32 | 0 | `rfl` | `rfl` |
| 77 | `WeierstrassCurve.Affine.nonsingularPointEquivSubtype_some` | 3 | 0 | 32 | 0 | `rfl` | `rfl` |
| 78 | `coe_equiv_lpPiLp_symm` | 0 | 0 | 8 | 0 | `rfl` | `rfl` |
| 79 | `coe_equiv_lpPiLp_symm` | 1 | 0 | 8 | 0 | `rfl` | `rfl` |
| 80 | `coe_equiv_lpPiLp_symm` | 2 | 0 | 8 | 0 | `rfl` | `rfl` |
| 81 | `coe_equiv_lpPiLp_symm` | 3 | 0 | 8 | 0 | `rfl` | `rfl` |
| 82 | `groupCohomology.cocyclesMap_id` | 2 | 1 | 64 | 1 | `by⏎   simp [groupCohomology.cocyclesMap]` | `HomologicalComplex.cyclesMap_id _ _` |
| 83 | `hasStrictDerivAt_const_add_iff` | 1 | 1 | 64 | 1 | `hasDerivAtFilter_const_add_iff c` | `hasDerivAtFilter_const_add_iff c` |

## Stage B — 13 selected targets, n = 16

**Targets SELECTED by their Stage A outcome** (4 each from the `ok`/`incorrect`/`inadmissible` classes, plus the single `error` target), so its 0.2885 pass@1 is a property of the selection and must not be quoted as a rate. It exists for the per-target pass@k curve, and its finding is that the curve is flat: every one of the four solved targets solves on 14–16 of 16 draws, and the nine unsolved solve on 0 of 16.

**60 verified candidates over 4 distinct targets** of 208 drawn.

- **60/60 (100.0%)** are the single string `rfl`.
- **1** distinct accepted proofs in total.
- **44/60** are `zero_gold` targets — the gold proof cites no premise, so there is nothing to select and C1's regime does not apply.
- **60/60** emitted **zero pointers and cite no `BASE` name**: proved without using the presented set at all.

### Accepted proofs by frequency

| n | accepted proof |
|---:|---|
| 60 | `rfl` |

### Successes that are NOT the gold proof

**16 of 60** accepted proofs differ from gold byte-for-byte — Lean accepts any proof of the statement, so these are routes the model found rather than reproduced. (Byte equality is conservative: whitespace counts as a difference, so this understates agreement and cannot overstate novelty.)

| target | accepted proof | gold proof |
|---|---|---|
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| `AdicCompletion.evalₐ_of` | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |

### Every success

`n_gold` is how many premises the gold proof cites; `K` is how many slots `BASE` presented; `ptr` is how many pointer tokens the accepted proof emitted.

| # | target | draw | n_gold | K | ptr | accepted proof | gold proof |
|---:|---|---:|---:|---:|---:|---|---|
| 1 | `AdicCompletion.evalₐ_of` | 0 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 2 | `AdicCompletion.evalₐ_of` | 1 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 3 | `AdicCompletion.evalₐ_of` | 2 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 4 | `AdicCompletion.evalₐ_of` | 3 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 5 | `AdicCompletion.evalₐ_of` | 4 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 6 | `AdicCompletion.evalₐ_of` | 5 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 7 | `AdicCompletion.evalₐ_of` | 6 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 8 | `AdicCompletion.evalₐ_of` | 7 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 9 | `AdicCompletion.evalₐ_of` | 8 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 10 | `AdicCompletion.evalₐ_of` | 9 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 11 | `AdicCompletion.evalₐ_of` | 10 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 12 | `AdicCompletion.evalₐ_of` | 11 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 13 | `AdicCompletion.evalₐ_of` | 12 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 14 | `AdicCompletion.evalₐ_of` | 13 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 15 | `AdicCompletion.evalₐ_of` | 14 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 16 | `AdicCompletion.evalₐ_of` | 15 | 1 | 64 | 0 | `rfl` | `by⏎   simp [AdicCompletion.evalₐ]` |
| 17 | `HopfAlgCat.of_comul` | 1 | 0 | 32 | 0 | `rfl` | `rfl` |
| 18 | `HopfAlgCat.of_comul` | 3 | 0 | 32 | 0 | `rfl` | `rfl` |
| 19 | `HopfAlgCat.of_comul` | 4 | 0 | 32 | 0 | `rfl` | `rfl` |
| 20 | `HopfAlgCat.of_comul` | 5 | 0 | 32 | 0 | `rfl` | `rfl` |
| 21 | `HopfAlgCat.of_comul` | 6 | 0 | 32 | 0 | `rfl` | `rfl` |
| 22 | `HopfAlgCat.of_comul` | 7 | 0 | 32 | 0 | `rfl` | `rfl` |
| 23 | `HopfAlgCat.of_comul` | 8 | 0 | 32 | 0 | `rfl` | `rfl` |
| 24 | `HopfAlgCat.of_comul` | 9 | 0 | 32 | 0 | `rfl` | `rfl` |
| 25 | `HopfAlgCat.of_comul` | 10 | 0 | 32 | 0 | `rfl` | `rfl` |
| 26 | `HopfAlgCat.of_comul` | 11 | 0 | 32 | 0 | `rfl` | `rfl` |
| 27 | `HopfAlgCat.of_comul` | 12 | 0 | 32 | 0 | `rfl` | `rfl` |
| 28 | `HopfAlgCat.of_comul` | 13 | 0 | 32 | 0 | `rfl` | `rfl` |
| 29 | `HopfAlgCat.of_comul` | 14 | 0 | 32 | 0 | `rfl` | `rfl` |
| 30 | `HopfAlgCat.of_comul` | 15 | 0 | 32 | 0 | `rfl` | `rfl` |
| 31 | `LinearIsometryEquiv.coe_inv` | 0 | 0 | 64 | 0 | `rfl` | `rfl` |
| 32 | `LinearIsometryEquiv.coe_inv` | 1 | 0 | 64 | 0 | `rfl` | `rfl` |
| 33 | `LinearIsometryEquiv.coe_inv` | 2 | 0 | 64 | 0 | `rfl` | `rfl` |
| 34 | `LinearIsometryEquiv.coe_inv` | 3 | 0 | 64 | 0 | `rfl` | `rfl` |
| 35 | `LinearIsometryEquiv.coe_inv` | 4 | 0 | 64 | 0 | `rfl` | `rfl` |
| 36 | `LinearIsometryEquiv.coe_inv` | 5 | 0 | 64 | 0 | `rfl` | `rfl` |
| 37 | `LinearIsometryEquiv.coe_inv` | 6 | 0 | 64 | 0 | `rfl` | `rfl` |
| 38 | `LinearIsometryEquiv.coe_inv` | 7 | 0 | 64 | 0 | `rfl` | `rfl` |
| 39 | `LinearIsometryEquiv.coe_inv` | 8 | 0 | 64 | 0 | `rfl` | `rfl` |
| 40 | `LinearIsometryEquiv.coe_inv` | 9 | 0 | 64 | 0 | `rfl` | `rfl` |
| 41 | `LinearIsometryEquiv.coe_inv` | 10 | 0 | 64 | 0 | `rfl` | `rfl` |
| 42 | `LinearIsometryEquiv.coe_inv` | 11 | 0 | 64 | 0 | `rfl` | `rfl` |
| 43 | `LinearIsometryEquiv.coe_inv` | 12 | 0 | 64 | 0 | `rfl` | `rfl` |
| 44 | `LinearIsometryEquiv.coe_inv` | 13 | 0 | 64 | 0 | `rfl` | `rfl` |
| 45 | `LinearIsometryEquiv.coe_inv` | 14 | 0 | 64 | 0 | `rfl` | `rfl` |
| 46 | `LinearIsometryEquiv.coe_inv` | 15 | 0 | 64 | 0 | `rfl` | `rfl` |
| 47 | `coe_equiv_lpPiLp_symm` | 0 | 0 | 8 | 0 | `rfl` | `rfl` |
| 48 | `coe_equiv_lpPiLp_symm` | 1 | 0 | 8 | 0 | `rfl` | `rfl` |
| 49 | `coe_equiv_lpPiLp_symm` | 2 | 0 | 8 | 0 | `rfl` | `rfl` |
| 50 | `coe_equiv_lpPiLp_symm` | 3 | 0 | 8 | 0 | `rfl` | `rfl` |
| 51 | `coe_equiv_lpPiLp_symm` | 4 | 0 | 8 | 0 | `rfl` | `rfl` |
| 52 | `coe_equiv_lpPiLp_symm` | 5 | 0 | 8 | 0 | `rfl` | `rfl` |
| 53 | `coe_equiv_lpPiLp_symm` | 7 | 0 | 8 | 0 | `rfl` | `rfl` |
| 54 | `coe_equiv_lpPiLp_symm` | 8 | 0 | 8 | 0 | `rfl` | `rfl` |
| 55 | `coe_equiv_lpPiLp_symm` | 9 | 0 | 8 | 0 | `rfl` | `rfl` |
| 56 | `coe_equiv_lpPiLp_symm` | 10 | 0 | 8 | 0 | `rfl` | `rfl` |
| 57 | `coe_equiv_lpPiLp_symm` | 11 | 0 | 8 | 0 | `rfl` | `rfl` |
| 58 | `coe_equiv_lpPiLp_symm` | 13 | 0 | 8 | 0 | `rfl` | `rfl` |
| 59 | `coe_equiv_lpPiLp_symm` | 14 | 0 | 8 | 0 | `rfl` | `rfl` |
| 60 | `coe_equiv_lpPiLp_symm` | 15 | 0 | 8 | 0 | `rfl` | `rfl` |

