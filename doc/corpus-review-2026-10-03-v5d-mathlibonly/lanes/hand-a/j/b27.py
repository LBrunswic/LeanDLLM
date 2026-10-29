J(218892,
  ("defect", "the render uses the FILE-LOCAL notations `local notation3 \"x\" => (0 : Fin 3)`, `\"y\" => (1 : Fin 3)`, `\"z\" => (2 : Fin 3)` (lines 64–68 of the source): the statement says `x₂ z`, `x₂ x * x₃ z`, `x₂ y * x₃ z`, which only means P 2, P 0 * Q 2, … where those notations are in scope. The row check passed because it reads back in the file's environment; standalone, `x`/`y`/`z` look like free variables and their values (0/1/2) appear nowhere (the spans only say OfNat.ofNat)", "(h₂ : x₂ z ≠ 0) (h₃ : x₃ z ≠ 0) (h₄ : x₂ x * x₃ z = x₃ x * x₂ z) (h₅ : x₂ y * x₃ z ≠ x₃ y * x₂ z)"),
  ("ok", "= source (hP,hQ,hPz,hQz,hx,hy → h₀…h₅)", None),
  ("ok", "dblZ_ne_zero_of_Y_ne→WeierstrassCurve.Projective.…, .isUnit→Ne.isUnit", None),
  ("minor", "the proof is a real one-lemma application, but the statement it proves is not interpretable without the file", None),
  ["STMT-LOCAL-NOTATION", "ONE-LEMMA"])
J(222232,
  ("ok", "same proposition (the author's C₀(α, β) printed with the sibling scoped notation α →C₀ β, both from `open ZeroAtInfty`)", None),
  ("ok", "`rfl`", None),
  ("ok", "rfl", None),
  ("minor", "one-token rfl simp lemma", None),
  ["ROW-ONE-TOKEN"])
J(222385,
  ("ok", "same proposition (ℤ√d notation kept)", None),
  ("ok", "`rfl`", None),
  ("ok", "rfl", None),
  ("minor", "one-token rfl simp lemma", None),
  ["ROW-ONE-TOKEN"])
