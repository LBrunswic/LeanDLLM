J(214046,
  ("ok", "same proposition (→. and ≤ᵀ notation kept)", None),
  ("ok", "= source", None),
  ("ok", ".refl→TuringReducible.refl", None),
  ("minor", "one-token closure by a leading-dot lemma", None),
  ["ROW-ONE-TOKEN"])
J(215368,
  ("ok", "same proposition", None),
  ("ok", "= source; the author's h₁,h₂,h₃ become h₀,h₁,h₂ (canonical names shift by one, so the text's h₂ is the author's h₃ — consistent, but a reader comparing with the source must not assume names coincide)", None),
  ("minor", "UniqueFactorizationMonoid.irreducible_iff_prime, WfDvdMonoid.induction_on_irreducible right; synthetic failIfUnchanged/Bool.false over the simp_rw", "simp_rw [← UniqueFactorizationMonoid.irreducible_iff_prime] at h₂"),
  ("ok", "rewrite a hypothesis then apply the general induction principle", None),
  ["REF-SYNTH-CONFIG"])
J(216085,
  ("minor", "faithful but L3: `(mapContinuousMulEquiv f : Mˣ ≃* Nˣ) = mapEquiv f` becomes Eq.{max (u_1 + 1) (u_2 + 1)} (↑(Units.mapContinuousMulEquiv.{u_1, u_2} x₂) : MulEquiv.{u_1, u_2} (Units.{u_1} x₀) (Units.{u_2} x₁)) …; ≃ₜ*, ≃*, ˣ all lost", "Eq.{max (u_1 + 1) (u_2 + 1)} (↑(Units.mapContinuousMulEquiv.{u_1, u_2} x₂) : MulEquiv.{u_1, u_2} (Units.{u_1} x₀) (Units.{u_2} x₁)) (Units.mapEquiv.{u_1, u_2} (↑x₂ : MulEquiv.{u_1, u_2} x₀ x₁))"),
  ("ok", "`rfl`", None),
  ("ok", "rfl", None),
  ("minor", "one-token rfl simp lemma", None),
  ["STMT-HEAVY-RENDER", "ROW-ONE-TOKEN"])
J(216176,
  ("ok", "same proposition (ℍ kept: the file says `open UpperHalfPlane`; ↑ hides UpperHalfPlane.coe)", None),
  ("ok", "`rfl`", None),
  ("ok", "rfl", None),
  ("minor", "one-token rfl simp lemma", None),
  ["ROW-ONE-TOKEN"])
