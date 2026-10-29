J(157624,
  ("ok", "same proposition (w.1 printed ↑x₂; the subtype binder notation kept)", None),
  ("ok", "9 lines = source; the shadowing `hx` of the `add`/`smul` alternatives maps to h₀ like the header's (bijection on names)", None),
  ("defect", "three case-alternative labels are recorded as references to unrelated constants: `| zero =>`→Submodule.zero, `| add …`→Submodule.add, `| smul …`→Submodule.smul (prov term, original — the documented case-alternative class; `mem` gets none); the other 13 refs are right (Submodule.span_induction, completeFamily, dif_neg, Subtype.prop, NumberField.Units.coe_ne_zero, …)", "| zero => simp\n  | add _ _ _ _ h₀ h₂ => …\n  | smul _ _ _ h₀ => …"),
  ("ok", "real structured induction over a span", None),
  ["REF-CASE-ALT-LABEL", "REF-SYNTH-CONFIG", "REF-OCC-OUTSIDE-REFERENCES"])
J(157817,
  ("ok", "same proposition; #s card notation kept (open Finset)", None),
  ("ok", "= source", None),
  ("ok", ".mpr/.mp→Iff.mpr/Iff.mp, .trans_le→LT.lt.trans_le", None),
  ("ok", "a compact term proof", None),
  [])
