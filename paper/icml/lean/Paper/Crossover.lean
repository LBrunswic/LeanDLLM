import Mathlib

/-!
# Pass@k crossover: coverage decides the large-budget ranking

A *sampler* on a finite set of targets `ι` is a map `p : ι → ℝ` giving, for each target, the
probability that one independent draw proves it. Drawing `k` times independently proves target `i`
with probability `1 - (1 - p i) ^ k`; `passAt p k` is the mean over targets. The *coverage* of a
sampler is the fraction of targets it proves with positive probability.
-/

namespace Paper

open Filter Topology

variable {ι : Type*} [Fintype ι]

/-- A sampler is valid when every per-target success probability lies in `[0, 1]`. -/
def Valid (p : ι → ℝ) : Prop := ∀ i, 0 ≤ p i ∧ p i ≤ 1

/-- Expected number of targets proved by `k` independent draws. -/
noncomputable def solved (p : ι → ℝ) (k : ℕ) : ℝ := ∑ i, (1 - (1 - p i) ^ k)

/-- `pass@k`: expected fraction of targets proved by `k` independent draws. -/
noncomputable def passAt (p : ι → ℝ) (k : ℕ) : ℝ := solved p k / Fintype.card ι

/-- Number of targets a sampler proves with positive probability. -/
noncomputable def covered (p : ι → ℝ) : ℕ := (Finset.univ.filter fun i => 0 < p i).card

/-- Coverage: fraction of targets a sampler proves with positive probability. -/
noncomputable def coverage (p : ι → ℝ) : ℝ := (covered p : ℝ) / Fintype.card ι

omit [Fintype ι] in
lemma term_eq_zero {p : ι → ℝ} (hp : Valid p) {i : ι} (h : ¬ 0 < p i) (k : ℕ) :
    1 - (1 - p i) ^ k = 0 := by
  have : p i = 0 := le_antisymm (not_lt.mp h) (hp i).1
  simp [this]

omit [Fintype ι] in
lemma term_le_one {p : ι → ℝ} (hp : Valid p) (i : ι) (k : ℕ) : 1 - (1 - p i) ^ k ≤ 1 := by
  have : 0 ≤ (1 - p i) ^ k := pow_nonneg (by linarith [(hp i).2]) k
  linarith

/-- The sum splits over covered targets: uncovered targets contribute nothing. -/
lemma solved_eq_filter {p : ι → ℝ} (hp : Valid p) (k : ℕ) :
    solved p k = ∑ i ∈ Finset.univ.filter (fun i => 0 < p i), (1 - (1 - p i) ^ k) := by
  unfold solved
  rw [Finset.sum_filter]
  refine Finset.sum_congr rfl fun i _ => ?_
  split_ifs with h
  · rfl
  · exact term_eq_zero hp h k

/-- A sampler never solves more targets in expectation than it covers. -/
lemma solved_le_covered {p : ι → ℝ} (hp : Valid p) (k : ℕ) : solved p k ≤ covered p := by
  rw [solved_eq_filter hp, covered]
  calc ∑ i ∈ Finset.univ.filter (fun i => 0 < p i), (1 - (1 - p i) ^ k)
      ≤ ∑ _i ∈ Finset.univ.filter (fun i => 0 < p i), (1 : ℝ) :=
        Finset.sum_le_sum fun i _ => term_le_one hp i k
    _ = _ := by simp

/-- If every covered target has success probability at least `δ`, `k` draws solve at least
`covered q * (1 - (1 - δ) ^ k)` targets in expectation. -/
lemma covered_mul_le_solved {q : ι → ℝ} (hq : Valid q) {δ : ℝ}
    (hδ : ∀ i, 0 < q i → δ ≤ q i) (k : ℕ) :
    (covered q : ℝ) * (1 - (1 - δ) ^ k) ≤ solved q k := by
  rw [solved_eq_filter hq, covered]
  calc ((Finset.univ.filter fun i => 0 < q i).card : ℝ) * (1 - (1 - δ) ^ k)
      = ∑ _i ∈ Finset.univ.filter (fun i => 0 < q i), (1 - (1 - δ) ^ k) := by
        rw [Finset.sum_const, nsmul_eq_mul]
    _ ≤ _ := by
      refine Finset.sum_le_sum fun i hi => ?_
      have hi' : 0 < q i := (Finset.mem_filter.mp hi).2
      have h0 : 0 ≤ 1 - q i := by linarith [(hq i).2]
      have h1 : 1 - q i ≤ 1 - δ := by linarith [hδ i hi']
      have := pow_le_pow_left₀ h0 h1 k
      linarith

/-- **Explicit crossover.** Assume both samplers are valid and every target covered by `q` has
per-draw success probability at least `δ`. Then at every `k` with
`coverage q * (1 - δ)^k < coverage q - coverage p`, `q`'s pass@k is strictly larger than `p`'s. -/
theorem crossover_explicit {p q : ι → ℝ} (hp : Valid p) (hq : Valid q) {δ : ℝ}
    (hδ : ∀ i, 0 < q i → δ ≤ q i) {k : ℕ}
    (hk : coverage q * (1 - δ) ^ k < coverage q - coverage p) :
    passAt p k < passAt q k := by
  unfold coverage at hk
  unfold passAt
  have hn : (0 : ℝ) < Fintype.card ι := by
    rcases Nat.eq_zero_or_pos (Fintype.card ι) with h | h
    · simp [h] at hk
    · exact_mod_cast h
  rw [div_lt_div_iff_of_pos_right hn]
  have h1 := solved_le_covered hp k
  have h2 := covered_mul_le_solved hq hδ k
  have hk' : (covered q : ℝ) * (1 - δ) ^ k < covered q - covered p := by
    have := mul_lt_mul_of_pos_right hk hn
    field_simp at this
    linarith
  nlinarith

/-- `pass@k` converges to coverage as the number of draws grows. -/
theorem tendsto_passAt {p : ι → ℝ} (hp : Valid p) :
    Tendsto (fun k => passAt p k) atTop (𝓝 (coverage p)) := by
  unfold passAt coverage
  refine Tendsto.div_const ?_ _
  have hs : solved p =
      fun k => ∑ i ∈ Finset.univ.filter (fun i => 0 < p i), (1 - (1 - p i) ^ k) := by
    funext k; exact solved_eq_filter hp k
  rw [hs, covered]
  have : ((Finset.univ.filter fun i => 0 < p i).card : ℝ) =
      ∑ _i ∈ Finset.univ.filter (fun i => 0 < p i), (1 : ℝ) := by simp
  rw [this]
  refine tendsto_finsetSum _ fun i hi => ?_
  have hi' : 0 < p i := (Finset.mem_filter.mp hi).2
  have h0 : 0 ≤ 1 - p i := by linarith [(hp i).2]
  have h1 : 1 - p i < 1 := by linarith
  simpa using (tendsto_pow_atTop_nhds_zero_of_lt_one h0 h1).const_sub (1 : ℝ)


/-- `pass@k` never exceeds coverage. -/
theorem passAt_le_coverage {p : ι → ℝ} (hp : Valid p) (k : ℕ) : passAt p k ≤ coverage p := by
  unfold passAt coverage
  exact div_le_div_of_nonneg_right (solved_le_covered hp k) (Nat.cast_nonneg _)

/-- **The explicit threshold.** With `0 < δ < 1` and `coverage p < coverage q`, every
`k > log (coverage q / (coverage q - coverage p)) / (-log (1 - δ))` satisfies the hypothesis of
`crossover_explicit`. -/
theorem kstar_suffices {cp cq δ : ℝ} (h : cp < cq) (hp0 : 0 ≤ cp) (hδ0 : 0 < δ) (hδ1 : δ < 1)
    {k : ℕ} (hk : Real.log (cq / (cq - cp)) / (-Real.log (1 - δ)) < k) :
    cq * (1 - δ) ^ k < cq - cp := by
  have hq : 0 < cq := lt_of_le_of_lt hp0 h
  have hg : 0 < cq - cp := by linarith
  have hb0 : 0 < 1 - δ := by linarith
  have hb1 : 1 - δ < 1 := by linarith
  have hl : Real.log (1 - δ) < 0 := Real.log_neg hb0 hb1
  have hnl : 0 < -Real.log (1 - δ) := by linarith
  have h1 : Real.log (cq / (cq - cp)) < k * (-Real.log (1 - δ)) := by
    rwa [div_lt_iff₀ hnl] at hk
  -- log((1-δ)^k) = k log(1-δ) < -log(cq/(cq-cp)) = log((cq-cp)/cq)
  have h2 : Real.log ((1 - δ) ^ k) < Real.log ((cq - cp) / cq) := by
    rw [Real.log_pow, Real.log_div hg.ne' hq.ne', Real.log_div hq.ne' hg.ne'] at *
    linarith
  have h3 : (1 - δ) ^ k < (cq - cp) / cq :=
    (Real.log_lt_log_iff (pow_pos hb0 k) (div_pos hg hq)).mp h2
  calc cq * (1 - δ) ^ k < cq * ((cq - cp) / cq) := mul_lt_mul_of_pos_left h3 hq
    _ = cq - cp := by field_simp

/-- `coverage` is nonnegative. -/
lemma coverage_nonneg (p : ι → ℝ) : 0 ≤ coverage p := by
  unfold coverage; positivity

/-- **Crossover criterion.** Of two valid samplers, the one with strictly larger coverage has
strictly larger pass@k for all sufficiently large `k`, whatever their pass@1. -/
theorem crossover_eventually {p q : ι → ℝ} (hp : Valid p) (hq : Valid q)
    (h : coverage p < coverage q) : ∀ᶠ k in atTop, passAt p k < passAt q k :=
  (tendsto_passAt hp).eventually_lt (tendsto_passAt hq) h

/-- **Cost-matched crossover.** Let one draw of `p` cost `cp > 0` and one draw of `q` cost
`cq > 0`. At budget `B`, `p` gets `⌊B / cp⌋` draws and `q` gets `⌊B / cq⌋`. If `q` has strictly
larger coverage, it has strictly larger pass@k at every sufficiently large budget, whatever the
price ratio. -/
theorem crossover_cost_matched {p q : ι → ℝ} (hp : Valid p) (hq : Valid q)
    (h : coverage p < coverage q) {cp cq : ℝ} (hcp : 0 < cp) (hcq : 0 < cq) :
    ∀ᶠ B in atTop, passAt p ⌊B / cp⌋₊ < passAt q ⌊B / cq⌋₊ := by
  have hfp : Tendsto (fun B : ℝ => ⌊B / cp⌋₊) atTop atTop :=
    tendsto_nat_floor_atTop.comp (tendsto_id.atTop_div_const hcp)
  have hfq : Tendsto (fun B : ℝ => ⌊B / cq⌋₊) atTop atTop :=
    tendsto_nat_floor_atTop.comp (tendsto_id.atTop_div_const hcq)
  exact ((tendsto_passAt hp).comp hfp).eventually_lt ((tendsto_passAt hq).comp hfq) h

end Paper
