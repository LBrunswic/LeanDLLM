J(244220,
  ("ok", "same proposition", None),
  ("ok", "5 lines = source (hs,R,s header; hp proof-bound, both `fun hp` → h₁)", None),
  ("minor", "all 10 references resolve as written, but the six simp-only names (RingHom.mem_ker, RingHom.coe_comp, Polynomial.coe_evalRingHom, Polynomial.coe_mapRingHom, Function.comp_apply, Polynomial.eval_map_algebraMap) are not kernel references of the row", "simpa only [RingHom.mem_ker, RingHom.coe_comp, coe_evalRingHom, coe_mapRingHom, Function.comp_apply, eval_map_algebraMap] using …"),
  ("ok", "two-direction term proof, the second by simpa with a 6-lemma set", None),
  ["REF-OCC-OUTSIDE-REFERENCES"])
J(244370,
  ("ok", "same proposition (∃ᶠ … in …, 𝓝 kept; named Prop-class instance [t : …] → [h₀ : …])", None),
  ("ok", "= source (hF,hlim header; hi,x proof-bound)", None),
  ("ok", "monotoneOn_univ, .1→Iff.mp, monotoneOn_of_frequently_monotoneOn_of_tendsto, .mono→Filter.Frequently.mono, .monotoneOn→Monotone.monotoneOn", None),
  ("ok", "a compact term proof composing three lemmas", None),
  [])
