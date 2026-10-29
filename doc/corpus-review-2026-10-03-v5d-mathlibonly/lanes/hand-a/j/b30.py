J(239876,
  ("ok", "same proposition", None),
  ("ok", "= source", None),
  ("minor", "both rewrite lemmas resolve; synthetic failIfUnchanged/Bool.false over the simp_rw", "simp_rw [isPGroup_iff_pow_pow_eq_one, orderOf_dvd_iff_pow_eq_one]"),
  ("ok", "two-lemma rewrite", None),
  ["REF-SYNTH-CONFIG"])
J(240011,
  ("ok", "same proposition (⋃₀ ↑x₂ for the Finset coerced to a Set); docstring not carried", None),
  ("ok", "= source", None),
  ("ok", "Set.exists_finite_iff_finset", None),
  ("minor", "one-token proof (a single lemma name, by unfolding)", None),
  ["ROW-ONE-TOKEN"])
J(241112,
  ("ok", "same proposition", None),
  ("ok", "= source (i→x₃)", None),
  ("ok", "le_sSup, ⟨…⟩→Exists.intro, rfl", None),
  ("ok", "one-lemma term proof with an explicit witness", None),
  ["ONE-LEMMA"])
