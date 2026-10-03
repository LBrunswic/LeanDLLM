J(45532,
  ("defect", "no render: L0–L5 read back as mismatch (the statement carries `(by simp)` proof arguments of pullback.map), L6 is 401,566 characters (> 262,144), so no statement text is stored", None),
  ("minor", "not stored (refused rows carry no proof); the source proof is a real 13-line tactic proof", None),
  ("ok", "nothing stored to check", None),
  ("minor", "correctly refused (no faithful render exists); the loss is a substantial sieve proof", None),
  ["REFUSED-NO-RENDER"])
J(46625,
  ("ok", "same proposition: `include hT` becomes h₀, the named instance [hC : Pretriangulated C] becomes [x₂ : …]; distTriang C printed as the implicit-argument constant distinguishedTriangles; ∃ has no span (Exists hidden)", None),
  ("ok", "= source (T,hT,X,f,g,hg₁ → x₃,h₀,x₄,x₅,x₇,h₂)", None),
  ("minor", "the 4 term references are right (complete_distinguished_triangle_morphism is a Pretriangulated field, contractible_distinguished₁, ⟨…⟩→Exists.intro, .symm→Eq.symm), but the `cat_disch` token carries 6 synthetic occurrences of its macro's aesop configuration (id, Option.some, Lean.Meta.TransparencyMode.default, Aesop.Options.introsTransparency?, Bool.true, Aesop.Options.terminal), none of them a kernel reference of the row", "cat_disch"),
  ("ok", "real two-step proof (obtain from the triangle axiom, then exact with simpa)", None),
  ["REF-SYNTH-CONFIG"])
J(50151,
  ("ok", "same proposition; {X' X} becomes {x₁ x₂} in written order; the scoped ⦋n⦌ notation is printed as the structure instance { len := x₄ } with a span to SimplexCategory.mk", None),
  ("ok", "= source (f→x₃)", None),
  ("ok", "x₃.naturality→CategoryTheory.NatTrans.naturality", None),
  ("ok", "one-projection term proof", None),
  ["ONE-LEMMA"])
J(52559,
  ("ok", "same proposition", None),
  ("ok", "`Or.inl ⟨x₃⟩` = source", None),
  ("ok", "Or.inl, ⟨x₃⟩→Nonempty.intro (synthetic over the anonymous constructor)", None),
  ("ok", "short term proof that needs Zag's definition (an Or of Nonempty)", None),
  ["ONE-LEMMA"])
