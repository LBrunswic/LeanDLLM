J(194755,
  ("ok", "same proposition (pointwise •)", None),
  ("ok", "= source", None),
  ("ok", "image2_nonempty_iff→Set.image2_nonempty_iff", None),
  ("minor", "one-token proof (a single lemma name, by unfolding • to image2)", None),
  ["ROW-ONE-TOKEN"])
J(197692,
  ("ok", "same proposition", None),
  ("ok", "`by simp`", None),
  ("ok", "no constant spelled", None),
  ("minor", "one-token `simp`", None),
  ["ROW-ONE-TOKEN", "ZERO-PREMISE-TEXT"])
J(202097,
  ("ok", "same proposition (defeq_inst); the `(0 : StrongDual 𝕜 E)` ascription is dropped but forced by polar's type", None),
  ("ok", "= source (s→x₂)", None),
  ("ok", "LinearMap.zero_mem_polar", None),
  ("ok", "one-lemma term proof (specialising the bilinear-form version)", None),
  ["ONE-LEMMA"])
J(204873,
  ("minor", "faithful but L3: `((-x : p) : M) = -x` becomes Eq.{v + 1} (↑(Neg.neg.{v} x₄) : x₁) (Neg.neg.{v} (↑x₄ : x₁))", "Eq.{v + 1} (↑(Neg.neg.{v} x₄) : x₁) (Neg.neg.{v} (↑x₄ : x₁))"),
  ("ok", "= source", None),
  ("ok", "NegMemClass.coe_neg", None),
  ("ok", "one-lemma term proof", None),
  ["STMT-HEAVY-RENDER", "ONE-LEMMA"])
