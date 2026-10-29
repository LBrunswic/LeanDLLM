J(208344,
  ("ok", "same proposition", None),
  ("ok", "`rfl`", None),
  ("ok", "rfl", None),
  ("minor", "one-token rfl simp lemma", None),
  ["ROW-ONE-TOKEN"])
J(210698,
  ("ok", "same proposition; `Thunk.mk f` printed as the structure instance { fn := x₁ } (span on `{`/`}` to Thunk.mk)", None),
  ("ok", "`rfl`", None),
  ("ok", "rfl", None),
  ("minor", "one-token rfl about core's Thunk (Mathlib.Lean infrastructure)", None),
  ["ROW-ONE-TOKEN", "ROW-LEAN-INFRA"])
J(210699,
  ("ok", "same proposition", None),
  ("ok", "`rfl`", None),
  ("ok", "rfl", None),
  ("minor", "one-token rfl about core's Thunk (Mathlib.Lean infrastructure)", None),
  ["ROW-ONE-TOKEN", "ROW-LEAN-INFRA"])
J(213392,
  ("minor", "faithful (L1, alpha), but the source's explicit `[@IsScott α univ _ S]` is printed [Topology.IsScott x₀ Set.univ], which leaves the topology to instance resolution between the two local TopologicalSpace binders (the round trip confirms it resolves to x₂ = S); `IsClosed[L] s` becomes @IsClosed _ x₁ x₃ (@-noise)", "(x₁ x₂ : TopologicalSpace x₀) [@Topology.IsLawson x₀ _ x₁] [Topology.IsScott x₀ Set.univ] … @IsClosed _ x₁ x₃ ↔ DirSupClosed x₃"),
  ("ok", "= source (L,S,h→x₁,x₂,h₀); `include S in` is honoured: x₂ is bound although only the instance uses it", None),
  ("ok", "lawsonClosed_iff_scottClosed_of_isLowerSet, @IsScott.isClosed_iff_…→Topology.IsScott.… (two occurrences on the same @-ident, same constant)", None),
  ("ok", "two rewrites then simp_all", None),
  ["STMT-AT-EXPLICIT"])
