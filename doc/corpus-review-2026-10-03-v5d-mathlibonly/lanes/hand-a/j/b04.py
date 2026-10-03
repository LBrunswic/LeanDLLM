J(52923,
  ("minor", "same proposition, but `g ≫ f` is printed CategoryTheory.CategoryStruct.comp x₅ x₄: ≫ is a scoped notation of CategoryTheory, which this file activates by `namespace CategoryTheory` (no `open`), and the printer does not use namespace-activated scoped notation", "[CategoryTheory.EffectiveEpi (CategoryTheory.CategoryStruct.comp x₅ x₄)]"),
  ("ok", "5 lines = source (f,g,X,Y→x₄,x₅,x₂,x₃); the named-argument labels (X := …)(Y := …) correctly keep the lemma's parameter names", None),
  ("minor", "term references right (effectiveEpi_iff_effectiveEpiFamily, .mp→Iff.mp, inferInstance, ≫→comp); each `fun () ↦` pattern carries synthetic Unit.unit+PUnit.unit occurrences (×4) that are not kernel references", "fun () ↦ x₂"),
  ("ok", "real term-mode proof with two `have`s and instance inference", None),
  ["STMT-SCOPED-NOTATION-NAMESPACE", "REF-SYNTH-CONFIG"])
J(55025,
  ("minor", "same proposition, but ≫ printed as CategoryTheory.CategoryStruct.comp throughout (scoped notation activated only by `namespace CategoryTheory`) and `f.unop` as Quiver.Hom.unop f", "CategoryTheory.CategoryStruct.comp (Quiver.Hom.unop (CategoryTheory.CategoryStruct.comp x₄ x₅)) x₇ = …"),
  ("ok", "= source", None),
  ("minor", "both simp lemmas resolve correctly (unop_comp→CategoryTheory.unop_comp, Category.assoc), but unop_comp is a rfl-lemma simp uses by unfolding, so it is NOT a kernel reference of the row: the proof text cites a lemma the row's references omit although the proof needs it", "unop_comp"),
  ("ok", "simp only with a two-lemma list", None),
  ["STMT-SCOPED-NOTATION-NAMESPACE", "REF-OCC-OUTSIDE-REFERENCES"])
J(58037,
  ("minor", "faithful (L1, defeq_inst) but `(𝟙 X : X → X) = id` becomes four lines with (α := …), (FC := fun (x_scmdb1 x_scmdb2 : CommGrpCat.{u_1}) ↦ ↑x_scmdb1 →* ↑x_scmdb2), (CC := CommGrpCat.carrier)", "Eq (α := ↑x₀ → ↑x₀) (⇑(CategoryTheory.ConcreteCategory.hom (FC := fun (x_scmdb1 x_scmdb2 : CommGrpCat.{u_1}) ↦ ↑x_scmdb1 →* ↑x_scmdb2) (CC := CommGrpCat.carrier) (𝟙 x₀))) id"),
  ("ok", "`rfl`", None),
  ("ok", "rfl; statement heads right", None),
  ("minor", "one-token rfl", None),
  ["STMT-HEAVY-RENDER", "STMT-SCMDB-NAME", "ROW-ONE-TOKEN"])
J(59350,
  ("ok", "exact: `: Complex.I ^ 4 = 1`", None),
  ("ok", "= source", None),
  ("ok", "pow_mul, I_sq→Complex.I_sq, neg_one_sq", None),
  ("ok", "a 4-step rewrite chain with an inline `(by simp : 4 = 2 * 2)`", None),
  [])
