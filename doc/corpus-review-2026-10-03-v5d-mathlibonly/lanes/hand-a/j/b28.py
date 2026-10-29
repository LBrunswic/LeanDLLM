J(224660,
  ("ok", "same proposition (a private theorem; `.inl x` printed Sum.inl x₈)", None),
  ("ok", "7 lines = source (Φ,Ψ,ε,H,x,y,z header; p,q proof-bound)", None),
  ("minor", "all 14 term references right (Metric.glueDist, le_ciInf_add, dist_triangle4, abs_le, .1→Iff.mp, .2→And.right, …); synthetic failIfUnchanged/Bool.false over simp_rw", "simp_rw [glueDist, add_add_add_comm _ x₅, add_assoc]"),
  ("ok", "real 6-step proof ending in linarith with three supplied facts; note its kernel `premises` list carries ~40 linarith/ring/norm_num certificate lemmas (Mathlib.Tactic.Ring.Common.*, Mathlib.Meta.NormNum.*) the text never names", None),
  ["REF-SYNTH-CONFIG", "PREMISES-TACTIC-INTERNAL"])
