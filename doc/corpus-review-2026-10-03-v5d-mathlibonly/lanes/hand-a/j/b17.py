J(150852,
  ("ok", "same proposition", None),
  ("minor", "= source, but the local `h` bound by `split_ifs with h` is NOT renamed (it stays `h` in `simp only [h]` twice): no binder record sits on its text, so Article 4's rename never sees it", "split_ifs with h\n  · simp only [h]\n  · simp only [h, WithTop.coe_ne_top]"),
  ("ok", "lexOrder→MvPowerSeries.lexOrder (unfold), WithTop.coe_ne_top; `split_ifs with h` carries a synthetic dite", None),
  ("ok", "unfold + case split on the definition's `if`", None),
  ["PROOF-LOCAL-NOT-CANONICAL"])
J(151448,
  ("minor", "same proposition; `.1/.2` printed Prod.fst/Prod.snd applications, and the author's ℝ≥0 (scoped notation of NNReal, active only through `namespace NNReal`) printed NNReal", "{x₀ x₁ : NNReal} … (NNReal.sqrt (Prod.fst (NNReal.agmSequences x₀ x₁ x₂) * Prod.snd (…)), …)"),
  ("ok", "= source", None),
  ("minor", "agmSequences→NNReal.agmSequences, iterate_succ'→Function.iterate_succ', comp_apply→Function.comp_apply are right; each `agmSequences` token also carries a synthetic occurrence of the equation lemma NNReal.agmSequences.eq_1, an internal auxiliary that is not a reference of the row", "rw [agmSequences, agmSequences, iterate_succ', comp_apply]"),
  ("ok", "rewrite chain unfolding a recursive definition", None),
  ["STMT-SCOPED-NOTATION-NAMESPACE", "REF-SYNTH-CONFIG"])
J(153962,
  ("ok", "same proposition ((· % a) printed as fun (x₂ : ℕ) ↦ x₂ % x₁)", None),
  ("ok", "= source (n,a→x₀,x₁)", None),
  ("ok", "10 refs right (Nat.image_Ico_mod, Multiset.nodup_map_iff_inj_on, Finset.nodup, .2→Iff.mpr, Multiset.Nodup.dedup, Eq.symm, Nat.mod_injOn_Ico)", None),
  ("ok", "real 3-step proof (convert from the Finset version, injectivity, dedup)", None),
  [])
