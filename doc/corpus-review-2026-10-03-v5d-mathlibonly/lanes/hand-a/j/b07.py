J(77620,
  ("ok", "same proposition (the source's `: Set P` ascriptions are dropped; the set type is forced by Collinear/Cospherical)", None),
  ("defect", "comment blanking (Article 13) removed the doc comment that the `#adaptation_note` tactic syntactically requires; the stored proof keeps `#adaptation_note` followed by blank lines, and Lean refuses it: \"Adaptation notes must be followed by a /-- comment -/\" (the row's check record, raw and canonical both elab_error)", "suffices h₁₅ : Cospherical {x₁₀, x₁₃, x₁₂, x₁₄} by\n    #adaptation_note   ⏎(the rest of its line and 4 more lines blanked)\n    simpa [Set.image_insert_eq, …"),
  ("ok", "all 132 constant occurrences read as the text means (Sbtw.wbtw, Wbtw.collinear, Collinear.mem_affineSpan_of_mem_of_ne, Module.Basis.orientation, a private _aux lemma, …); `set … with h` carries a synthetic rfl over the whole tactic", None),
  ("defect", "a rich 40-line Euclidean-geometry proof is refused because the builder's own blanking broke it, not because the row is bad", None),
  ["REFUSED-ADAPTATION-NOTE", "REF-SYNTH-CONFIG"])
