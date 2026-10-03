J(90290,
  ("ok", "same proposition; `[∀ m : M, Decidable (m ≠ 0)]` printed as the pi form [(x₂ : x₁) → Decidable (x₂ ≠ 0)]", None),
  ("ok", "= source", None),
  ("ok", "DFunLike.coe_injective, rfl", None),
  ("ok", "one-lemma term proof (injectivity of coercion + rfl)", None),
  ["ONE-LEMMA"])
J(90361,
  ("minor", "faithful (L1) but the scoped Fintype instance is spelled out with @: the statement names IsSimpleOrder.instFintypeOfDecidableEq and adds (α := Finset x₀)", "Eq (α := Finset x₀) (@Finset.univ _ IsSimpleOrder.instFintypeOfDecidableEq) {⊤, ⊥}"),
  ("ok", "= source", None),
  ("ok", "eq_bot_or_eq_top→IsSimpleOrder.eq_bot_or_eq_top, .symm→Or.symm", None),
  ("ok", "short real proof (ext, simpa using a symmetric disjunction)", None),
  ["STMT-HEAVY-RENDER", "STMT-AT-EXPLICIT"])
J(92272,
  ("minor", "faithful but L3: `(⊥ : FractionalIdeal S P) = 0` becomes Eq.{u_2 + 1} Bot.bot.{u_2} (0 : FractionalIdeal.{u_1, u_2} x₁ x₂)", "Eq.{u_2 + 1} Bot.bot.{u_2} (0 : FractionalIdeal.{u_1, u_2} x₁ x₂)"),
  ("ok", "`rfl`", None),
  ("ok", "rfl", None),
  ("minor", "one-token rfl simp lemma", None),
  ["STMT-HEAVY-RENDER", "ROW-ONE-TOKEN"])
J(94823,
  ("ok", "same proposition with the file's ^[ ] notation and ∘", None),
  ("ok", "= source (f,n→x₁,x₂)", None),
  ("ok", "iterate_succ→Function.iterate_succ, Commute.self_iterate→Function.Commute.self_iterate (open Function (Commute)), .comp_eq→Function.Semiconj.comp_eq", None),
  ("ok", "two-step rewrite with an instantiated commutation lemma", None),
  [])
