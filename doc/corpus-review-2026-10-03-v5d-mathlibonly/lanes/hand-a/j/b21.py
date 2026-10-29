J(169293,
  ("ok", "same proposition (R[X] kept: the file says `open Polynomial`)", None),
  ("minor", "19 lines = source, but `hpn` bound by `split_ifs with hpn` is not renamed and survives in `rw [← Nat.div_mul_cancel hpn]` (an author name in the canonical proof); the label (R := WithBot ℕ) correctly keeps Nat.cast_inj's parameter name", "split_ifs with hpn … rw [← Nat.div_mul_cancel hpn]"),
  ("minor", "35 refs right (Nat.eq_zero_or_pos, Polynomial.*, MulZeroClass.mul_zero/zero_mul, .1/.2→Iff.mp/mpr); `leadingCoeff` also carries a synthetic Polynomial.leadingCoeff.eq_1 and `by_cases`/`split_ifs` synthetic dite — the eq_1 is not a reference of the row", "rw [coeff_expand_mul h₀, ← leadingCoeff]"),
  ("ok", "a rich 19-line proof (case splits, degree/natDegree transfer, coefficient argument)", None),
  ["PROOF-LOCAL-NOT-CANONICAL", "REF-SYNTH-CONFIG"])
