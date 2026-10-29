J(117229,
  ("ok", "same proposition (X.obj printed CategoryTheory.ObjectProperty.FullSubcategory.obj x₁); docstring not carried", None),
  ("ok", "= source (X→x₁)", None),
  ("ok", "isSheaf_iff_…→CategoryTheory.Presheaf.… (open Presheaf), .obj/.property→FullSubcategory fields, .mp→Iff.mp, .2→And.right", None),
  ("ok", "one-lemma term proof with pipeline projections", None),
  ["ONE-LEMMA"])
J(118426,
  ("ok", "same proposition (α : unitary 𝕜 printed (x₄ : ↥(unitary x₀)))", None),
  ("ok", "`rfl`", None),
  ("ok", "rfl", None),
  ("minor", "one-token rfl simp lemma", None),
  ["ROW-ONE-TOKEN"])
J(125118,
  ("ok", "same proposition; the source's binder split (∀ after the colon) is kept", None),
  ("ok", "= source: an equation-compiler alternative `| _, …, rfl, ⟨rfl⟩, ⟨rfl⟩, rfl => …` with no `:=` (the row check accepted it)", None),
  ("minor", "the four `rfl` match patterns are recorded as references to the constant rfl (a real @[match_pattern] reference, but not a kernel reference: the compiled match uses Eq.casesOn), and one `rfl` also carries a synthetic occurrence of Nat; ⟨…⟩→IsNat.mk, Nat.cast_mul, .symm→Eq.symm right", "| _, _, _, _, _, _, rfl, ⟨rfl⟩, ⟨rfl⟩, rfl =>"),
  ("minor", "norm_num infrastructure lemma (`f = HMul.hMul → IsNat a a' → …`): a valid statement, but its shape exists for the tactic's term construction and the proof is pure pattern matching", None),
  ["REF-OCC-OUTSIDE-REFERENCES", "REF-SYNTH-CONFIG", "ROW-TACTIC-INFRA"])
