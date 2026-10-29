J(95498,
  ("defect", "faithful (L3, alpha) but unreadable: a one-line formula becomes 16 lines with 19 universe-annotated heads, no arithmetic notation at all (HAdd.hAdd.{0, 0, 0} (HMul.hMul.{0, 0, 0} (Neg.neg.{0} x₀) …)), and an @-explicit integral with four `_` and two instance constants", "@MeasureTheory.integral.{u_2, 0} _ _ _ _ MeasureTheory.MeasureSpace.toMeasurableSpace.{u_2} MeasureTheory.MeasureSpace.volume.{u_2} fun (x₃ : x₁ → ℝ) ↦ cexp (HAdd.hAdd.{0, 0, 0} (HMul.hMul.{0, 0, 0} (Neg.neg.{0} x₀) (∑ x₄ : x₁, HPow.hPow.{0, 0, 0} (↑(x₃ x₄) : ℂ) (2 : ℕ))) …"),
  ("ok", "= source (hb,c→h₀,x₂)", None),
  ("minor", "all 11 rewrite lemmas resolve correctly (cpow_nat_mul→Complex.cpow_nat_mul, integral_cexp_neg_sum_mul_add→GaussianFourier.…); the whole `simp_rw […]` text also carries synthetic Lean.Meta.Simp.Config.failIfUnchanged and Bool.false, not kernel references", "simp_rw [neg_mul, …, div_eq_mul_inv]"),
  ("minor", "a real 11-lemma rewrite chain, but paired with an unreadable statement the lemma choice is hard to learn from", None),
  ["STMT-HEAVY-RENDER", "STMT-UNREADABLE", "STMT-AT-EXPLICIT", "REF-SYNTH-CONFIG"])
J(96194,
  ("defect", "the source statement passes a `(by simpa …)` proof to Graph.mk; the render names the theorem's own auxiliary Graph.mk_eq_self._proof_2, so the statement is not standalone", "isLink_symm := Graph.mk_eq_self._proof_2 x₂ h₀"),
  ("ok", "3 lines = source (G,E,hE,h → x₂,x₃,h₀,h₃)", None),
  ("minor", "E(x₂)→Graph.edgeSet (scoped notation), Set.ext_iff, edge_mem_iff_exists_isLink right; the wildcard case alternative `| _ …` is recorded as a reference to the constructor Graph.mk (the documented case-alternative class; written back as a name it is not a valid alternative)", "cases x₂ with | _ _ _ _ _ _ h₃ _ => simp"),
  ("minor", "correctly refused (aux_proof_not_standalone); the cause is a proof argument inside the statement", None),
  ["REFUSED-AUX-PROOF", "REF-CASE-ALT-LABEL"])
