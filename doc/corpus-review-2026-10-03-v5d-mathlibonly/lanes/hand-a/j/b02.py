J(17197,
  ("minor", "faithful but L3: `(0 : Associates α).factors = ⊤` becomes Eq.{u_1 + 1} (Associates.factors.{u_1} (0 : Associates.{u_1} x₀)) Top.top.{u_1}", "Eq.{u_1 + 1} (Associates.factors.{u_1} (0 : Associates.{u_1} x₀)) Top.top.{u_1}"),
  ("ok", "`dif_pos rfl` = source", None),
  ("ok", "dif_pos, rfl correct", None),
  ("ok", "short term proof; needs the definition of Associates.factors (a dite), which no statement shows", None),
  ["STMT-HEAVY-RENDER", "ONE-LEMMA"])
J(17728,
  ("ok", "same proposition with =Θ[·] notation kept; section variables bound and only the used ones present", None),
  ("ok", "`⟨h₀.1.sup h₁.1, h₀.2.sup h₁.2⟩` = source (h,h'→h₀,h₁)", None),
  ("ok", "7 refs: ⟨…⟩→And.intro (synthetic, whole span), .1/.2→And.left/And.right, .sup→Asymptotics.IsBigO.sup", None),
  ("ok", "compact term proof combining two lemma uses", None),
  ["NOTATION-SPAN-WIDE"])
J(19152,
  ("ok", "same proposition; the source's anonymous `{_ : Bornology α}` becomes {x₁ : Bornology x₀}; `insert x s` printed Insert.insert x₃ x₂", None),
  ("ok", "= source (h→h₀)", None),
  ("ok", "isBounded_singleton→Bornology.isBounded_singleton, .union→Bornology.IsBounded.union", None),
  ("ok", "two-lemma term proof", None),
  ["ONE-LEMMA"])
J(22252,
  ("minor", "same proposition, but the author's ℵ₀ is printed Cardinal.aleph0: ℵ₀ is a scoped notation of Cardinal, activated here only by `namespace Cardinal`, which the printer does not honour", "(h₀ : x₀ < Cardinal.aleph0) (h₁ : x₁ < Cardinal.aleph0)"),
  ("ok", "4 lines = source (c,hc,d,hd → x₀,h₀,x₁,h₁)", None),
  ("ok", "ℕ→Nat (original termℕ + synthetic ident, both on the same token); `to`/`using` keywords", None),
  ("ok", "real short tactic proof (lift twice, norm_cast)", None),
  ["STMT-SCOPED-NOTATION-NAMESPACE"])
