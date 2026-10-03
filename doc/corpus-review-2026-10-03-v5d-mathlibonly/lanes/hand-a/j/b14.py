J(135194,
  ("ok", "same proposition (μ s₁ ≤ μ s₂ with the function coercion implicit)", None),
  ("ok", "= source (h→h₀)", None),
  ("ok", "coeFn_comp_toFiniteMeasure_eq_coeFn→MeasureTheory.ProbabilityMeasure.…, FiniteMeasure.apply_mono→MeasureTheory.FiniteMeasure.apply_mono", None),
  ("ok", "rewrite to the finite-measure view, then apply its lemma", None),
  [])
J(138464,
  ("ok", "same proposition; =ᵐ[μ] notation kept", None),
  ("ok", "= source (hf,hp→h₀,h₁)", None),
  ("ok", "toReal_eLpNorm, .aestronglyMeasurable/.eLpNorm_ne_top→MeasureTheory.MemLp.*, ENNReal.toReal_eq_zero_iff, eLpNorm_eq_zero_iff, .1→And.left", None),
  ("ok", "simp with four instantiated facts", None),
  [])
J(139973,
  ("minor", "same proposition, but `μ.withDensity f ≪ μ` is printed MeasureTheory.Measure.AbsolutelyContinuous (…) x₂: ≪ is scoped[MeasureTheory], active here only through `namespace MeasureTheory`", "MeasureTheory.Measure.AbsolutelyContinuous (MeasureTheory.Measure.withDensity x₂ x₃) x₂"),
  ("ok", "4 lines = source (s,hs₁,hs₂ proof-bound)", None),
  ("ok", "AbsolutelyContinuous.mk→MeasureTheory.Measure.AbsolutelyContinuous.mk (open MeasureTheory.Measure), withDensity_apply, setLIntegral_measure_zero", None),
  ("ok", "three-step proof (refine with a constructor, rewrite, close)", None),
  ["STMT-SCOPED-NOTATION-NAMESPACE"])
