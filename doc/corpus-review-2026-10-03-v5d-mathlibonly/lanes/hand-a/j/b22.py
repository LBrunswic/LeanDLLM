J(169870,
  ("ok", "same proposition", None),
  ("ok", "= source", None),
  ("ok", "no constant spelled", None),
  ("minor", "`ext; simp`: generic automation with no premise selection", None),
  ["ROW-ONE-TOKEN", "ZERO-PREMISE-TEXT"])
J(172280,
  ("minor", "faithful (L1) but `Primrec₂ (@List.getI α _)` becomes Primrec₂.{u_1, 0, u_1} (α := List x₀) List.getI", "Primrec₂.{u_1, 0, u_1} (α := List x₀) List.getI"),
  ("ok", "= source", None),
  ("ok", "list_getD→Primrec.list_getD", None),
  ("ok", "one-lemma term proof", None),
  ["STMT-HEAVY-RENDER", "ONE-LEMMA"])
J(177016,
  ("defect", "no render: L0–L3 elab_error, L4–L5 mismatch, L6 489,705 characters (> 262,144); a one-line source statement `(dualNumberEquiv.symm d).imJ.fst = d.fst.imJ` has no faithful print", None),
  ("minor", "not stored (refused); the source proof is `rfl`", None),
  ("ok", "nothing stored to check", None),
  ("minor", "correctly refused; the loss is a one-token rfl simp lemma", None),
  ["REFUSED-NO-RENDER", "ROW-ONE-TOKEN"])
