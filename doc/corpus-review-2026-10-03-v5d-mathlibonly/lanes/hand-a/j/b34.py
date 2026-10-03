J(249918,
  ("ok", "same proposition", None),
  ("ok", "4 lines = source; `rcases … with rfl | hc` rebinds hc and both become h₀; the label (k := x₀) keeps asymptoticCone_nonempty's parameter name", None),
  ("ok", "eq_or_lt→LE.le.eq_or_lt, zero_smul, zero_mem_asymptoticCone, asymptoticCone_nonempty, ⟨…⟩→Exists.intro, smul_mem_asymptoticCone_iff; the rcases `rfl` carries none", None),
  ("ok", "case split on 0 ≤ c with a rewrite in each branch", None),
  [])
J(251444,
  ("ok", "same proposition", None),
  ("ok", "= source (h→h₀ in both lambdas)", None),
  ("ok", "⟨…⟩→Iff.intro and ⟨h₀⟩→T0Space.mk (synthetic, on the anonymous constructors)", None),
  ("ok", "short term proof unwrapping a one-field class", None),
  [])
J(253077,
  ("defect", "no statement: the source's type is itself a tactic block (`: by haveI := sInf uas; haveI := sInf ubs; exact @UniformContinuous _ _ _ uc …`), the builder finds no statement/proof split (after_colon = -1) and stores neither render nor proof", None),
  ("minor", "not stored (refused); the source proof is a real 4-step term-style tactic proof", None),
  ("ok", "nothing stored to check", None),
  ("minor", "correctly refused (no_split) given a by-block in the type; the loss is a real proof", None),
  ["REFUSED-NO-SPLIT"])
