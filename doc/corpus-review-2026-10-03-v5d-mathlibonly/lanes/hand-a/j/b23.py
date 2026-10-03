J(181807,
  ("ok", "same proposition (∏ notation kept; its Finset.prod/univ carry no span)", None),
  ("ok", "= source (h→h₀)", None),
  ("ok", "volume_pi_Ioc→Real.volume_pi_Ioc, ENNReal.toReal_prod, ENNReal.toReal_ofReal, sub_nonneg, .2→Iff.mpr", None),
  ("ok", "simp only with three lemmas, one instantiated", None),
  [])
J(182531,
  ("ok", "same proposition (≫ kept: the file says `open CategoryTheory`)", None),
  ("ok", "= source", None),
  ("minor", "add_hom→Rep.add_hom and Representation.IntertwiningMap.add_comp resolve as written, but Rep.add_hom is not a kernel reference of the row (simp used it by unfolding, or not at all)", "simp [add_hom, …]"),
  ("ok", "ext1 + simp with two lemmas", None),
  ["REF-OCC-OUTSIDE-REFERENCES"])
J(182809,
  ("ok", "same proposition; the unqualified δ resolved (via the file's `open … Representation.LinearizeMonoidal`) and printed with its full name", None),
  ("ok", "`rfl`", None),
  ("ok", "rfl", None),
  ("minor", "one-token rfl", None),
  ["ROW-ONE-TOKEN"])
