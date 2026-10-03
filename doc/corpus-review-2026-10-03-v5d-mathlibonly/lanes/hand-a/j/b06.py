J(76976,
  ("ok", "same proposition", None),
  ("ok", "`rfl`", None),
  ("ok", "rfl; Equiv.symm/Equiv.swap heads", None),
  ("minor", "one-token rfl simp lemma", None),
  ["ROW-ONE-TOKEN"])
J(77233,
  ("ok", "same proposition", None),
  ("ok", "5 lines = source (y,z,h1,h2,hz → x₂,x₃,h₀,h₁,h₂)", None),
  ("ok", "7 refs right: mul_zero→MulZeroClass.mul_zero, div_zero/eq_div_of_mul_eq_right/mul_div_mul_cancel→EuclideanDomain.*, mul_comm, eq_or_ne; the rcases `rfl` pattern carries no reference (correct)", None),
  ("ok", "real case split + rewrite proof", None),
  [])
J(85542,
  ("ok", "same proposition; `∃ x ∈ s, ∀ x' ∈ s, …` binder notation kept (its Exists/Membership.mem carry no span)", None),
  ("ok", "4 lines = source (y,hy,x,hx,x',hx' proof-bound; h,f header)", None),
  ("ok", "9 refs right (Finset.max_of_nonempty, Finset.Nonempty.image, Finset.mem_image, Iff.mp, Finset.mem_of_max, ⟨…⟩→Exists.intro+And.intro, Finset.le_max_of_eq, Finset.mem_image_of_mem); rcases `rfl` carries none", None),
  ("ok", "real 3-step proof", None),
  [])
