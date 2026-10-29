J(242662,
  ("defect", "faithful (L3, alpha) but unreadable: a 3-line source statement becomes 17 lines with 23 universe-annotated heads and every notation gone — `y ∈ (extChartAt I x).source` is Membership.mem.{u_3, u_3} (PartialEquiv.source.{u_3, u_2} (extChartAt.{u_1, u_2, u_3, u_4} x₄ x₆)) x₇, 𝓝[…] is nhdsWithin.{u_2}, ∩ is Inter.inter.{u_2}, ⁻¹' is Set.preimage.{u_2, u_3}", "Eq.{u_3 + 1} (Filter.map.{u_2, u_3} (↑(PartialEquiv.symm.{u_3, u_2} (extChartAt.{u_1, u_2, u_3, u_4} x₄ x₆)) : x₁ → x₂) (nhdsWithin.{u_2} … (Inter.inter.{u_2} (Set.preimage.{u_2, u_3} …"),
  ("ok", "= source (I→x₄)", None),
  ("ok", "map_extend_symm_nhdsWithin→OpenPartialHomeomorph.… (open OpenPartialHomeomorph), extChartAt_source", None),
  ("minor", "one lemma plus a rewrite, paired with an unreadable statement", None),
  ["STMT-HEAVY-RENDER", "STMT-UNREADABLE", "ONE-LEMMA"])
J(243022,
  ("minor", "same proposition, but MDiff[s] f (manifold notation, `open scoped Manifold`) carries no span, so MDifferentiableOn is hidden, and it silently consumes the two ModelWithCorners binders x₃, x₇ (the documented untagged-notation case)", "(h₀ : ∀ x₁₁ ∈ x₁₀, ∃ (x₁₂ : Set x₄), IsOpen x₁₂ ∧ x₁₁ ∈ x₁₂ ∧ MDiff[x₁₀ ∩ x₁₂] x₉) : MDiff[x₁₀] x₉"),
  ("ok", "4 lines = source (x,xs,t,t_open,xt,ht proof-bound; xs/xt/t_open → h-names as hypotheses)", None),
  ("ok", "mdifferentiableWithinAt_inter, .mem_nhds→IsOpen.mem_nhds, .1→Iff.mp, ⟨…⟩→And.intro", None),
  ("ok", "intro, destructure, apply a locality lemma", None),
  ["STMT-NOTATION-UNTAGGED"])
