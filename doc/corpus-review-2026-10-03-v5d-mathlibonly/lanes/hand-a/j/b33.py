J(248387,
  ("minor", "faithful but L4: 18 universe-annotated heads and named arguments (p := x₂), (A := StarSubalgebra.{u_1, u_2} x₀ x₁); `(cfcHom ha).range` becomes SetLike.coe.{u_2, u_2} (A := …) (StarAlgHom.range.{u_1, u_1, u_2} (cfcHom.{u_1, u_2} (p := x₂) h₁))", "Eq.{u_2 + 1} (Set.range.{u_2, u_1 + 1} fun (x₄ : x₀ → x₀) ↦ cfc.{u_1, u_2} (p := x₂) x₄ x₃) (SetLike.coe.{u_2, u_2} (A := StarSubalgebra.{u_1, u_2} x₀ x₁) …)"),
  ("ok", "6 lines = source; the inner `fun hf ha ↦` shadows the header's ha and both become h₁ (bijection on names)", None),
  ("ok", "cfc_cases, zero_mem→ZeroMemClass.zero_mem, ⟨…⟩→Exists.intro, rfl (term), Subtype.val.extend→Subtype.val + Function.extend, cfcHom_eq_cfc_extend, .symm→Eq.symm; the rintro `rfl` pattern carries none", None),
  ("ok", "real two-direction set-extensionality proof", None),
  ["STMT-HEAVY-RENDER"])
J(249126,
  ("ok", "same proposition; #{a ∈ Ioc 0 n | a ∈ A} filter/card notation kept", None),
  ("ok", "= source", None),
  ("ok", "le_iff_forall_pos_lt_add, schnirelmannDensity_lt_iff", None),
  ("ok", "rewrite then simp only with the companion lemma", None),
  [])
