J(140640,
  ("ok", "same proposition", None),
  ("ok", "= source (x proof-bound; hδ→h₀)", None),
  ("ok", "mem_closure_iff_infEDist_zero→Metric.…, cthickening→Metric.cthickening (unfolded), ENNReal.ofReal_eq_zero, .2→Iff.mpr", None),
  ("ok", "ext + simp with a definition unfolding and an instantiated iff", None),
  [])
J(141807,
  ("ok", "same proposition (alpha_norm); `(b.sumCoords : M → R) = ∑ i, b.coord i` printed ⇑(sumCoords x₃) = ⇑(∑ x₄ : x₀, coord x₃ x₄), the kernel's own reading; ∑ hides Finset.sum/univ", None),
  ("ok", "5 lines = source (m→x₅)", None),
  ("minor", "all 12 simp-list names resolve as written, but 5 of them (LinearMap.id_coe, LinearEquiv.coe_coe, Finsupp.coe_lsum, LinearMap.coe_comp, comp_apply) are not kernel references of the row (rfl-lemmas simp applies by unfolding, or unused), so the proof spells constants the row's reference set omits", "LinearMap.id_coe, LinearEquiv.coe_coe, … Finsupp.coe_lsum, LinearMap.coe_comp, comp_apply"),
  ("ok", "ext + simp only with a 12-lemma selection", None),
  ["REF-OCC-OUTSIDE-REFERENCES"])
