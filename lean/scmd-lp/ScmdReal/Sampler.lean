import ScmdReal.Tensor
import Scmd.Geometry

/-!
# Sampler — the `ConfidenceSampler`'s reverse trajectory and the `ArSampler`'s left-to-right pass over ℝ, with every random choice explicit

The second sampler, A5's `ArSampler` (`sample.py:1120-1310`, as `v5e-draw --sampler ar` builds it), is the section
"The `ArSampler`" at the end of this file (`arSample`; its absorbing `<eos>`, which makes the X-074 early exit exact,
is `arSample_pad_after_eos`). Everything below up to that section is the `ConfidenceSampler`.

`scmd/model/sample.py:653-1118` (`ConfidenceSampler.sample`, returning at 1108), one row, for a generic denoiser. The denoiser is a
function of the canvas: at each position it gives real logits and a SUPPORT — the ids whose logit is finite. The
support carries every `-inf` the Python writes: the head's `logit[<mask>] = −∞` and absent pointer slots
(`heads.py`), and, under `--syntax l1`, the view grammar's illegal ids (`grammar.allowed`, `sample.py:808-811`).
ℝ has no `−∞`, so a distribution is `softmaxOn support logits` (`Tensor.lean`).

One reverse step `k = 1 … steps` (`sample.py:745-1023`), as formalised:

1. `p = softmax(logits)` on the support; `greedy = argmax p` (first maximiser, `torch.argmax`).
2. `pred`: at `T > 0` a categorical draw from `softmax(logits / T)` — by inverse CDF from a GIVEN uniform per
   position; at `T = 0` the argmax. `conf = p[pred]`, the UNTEMPERED probability (`sample.py:818-824`).
3. R10 (`exclude_pad_from_ranking`): a masked position whose ARGMAX is `<pad>` is excluded from the ranking; if
   nothing remains rankable, every masked position is ranked (the fallback, `sample.py:850-856`).
4. The quota (`_quota`, `sample.py:618-650`): `max(1, remaining − round(n0 · (1 − k/steps)))` (half-to-even, torch's
   `round`) under `schedule_domain = "block"` (the default) or `max(1, ceil(eligible / (steps − k + 1)))` under
   `"eligible"`; then clamped to `max_take_per_step` when set; and `remaining` at `k = steps`, whatever the clamp.
5. The take: the top-`quota` eligible positions by `conf`, ties broken by a GIVEN permutation (torch's `argsort` is
   unstable: the tie order is arbitrary, so it is an input). Commit `pred` (or `greedy` on an unrankable row).
6. Never re-mask: only masked positions are taken (theorem `stepCanvas_keeps`).
7. Early exit (`early_exit`, `sample.py:1013-1042`): once the leftmost committed `<eos>` has no mask to its left,
   every remaining mask becomes `<pad>`.

After the loop, any position still masked is filled with the argmax at the final canvas (`sample.py:1043-1075`).

Under `--syntax l1` (X-063) the step's takes go through `ViewGrammar.settle` (`syntax.py:208-260`): committed one at
a time in rank order, each re-checked against the canvas as it now stands and re-drawn from the legal ids when an
earlier take of the same step made it illegal. `sampleG` models that exactly (§"The grammar's settle"), given the
grammar's legality as a parameter and the re-draw uniforms as explicit noise; `sampleG_eq_sample` proves it equals
the settle-free `sample` whenever `Config.SettleExact` holds (`max_take_per_step = 1` and `steps ≥` the masks to
fill — then every step takes at most one position, the last step's `quota = remaining` included, and the post-loop
fill is never reached).

Randomness. `torch.multinomial` draws for every position of every step whatever is masked, so a step's randomness is
a family indexed by position: `Noise.u`. The generator itself (`torch.Generator(blake2b(draw_seed ‖ key))`,
`v5e_draw.py:130-132,263-264`) is NOT formalised. Its uniforms are the draw process's own state, not something the
actuator sends: the GPU model takes them as explicit, seed-derived parameters (`noise k`, and `ρ k` for the l1
re-draws), and a `v5e-draw` argv carries only `--draw-seed`. The draw's DISTRIBUTION, not torch's bit stream, is what
is modelled (`multinomial`'s internal algorithm is not inverse CDF).

Not formalised (all default OFF in `SamplerConfig`, `sample.py:177-374`, and off in every gen-1 draw):
`guidance_scale`, `pad_logit_bias`, `eos_mode`, `top_k`/`top_p`, `pad_draw_policy ≠ "commit"`, `seq_prefix_frac`,
`conf_threshold`, `ptr_first`, `ptr_temperature`, `ptr_slots_min`, a `DenoisePolicy`, `compact`, `shared_memory`;
the trace counters. `carry_over_unmask` only changes committed positions' distributions, which the trajectory never
reads (ranking masks them out), so it is omitted. `sample` takes the grammar's `settle` as the identity; `sampleG`
does not, and the two agree exactly under `Config.SettleExact` (theorem `sampleG_eq_sample`).

Floating point is neglected (the GPU link's ε = 0). Sources: `scmd/model/sample.py`, `scmd/model/heads.py:273-292`,
`scmd/eval/v5e_draw.py`, `doc/v6-gates-draft-2026-10-19.toml:144-148`.
-/

noncomputable section

open scoped Classical

namespace ScmdReal.Sampler

/-! ## Canvas, denoiser, configuration, noise -/

/-- A proof canvas of `L` positions over the joint id space `Fin n`; `none` is `<mask>`. -/
abbrev Canvas (L n : ℕ) := Fin L → Option (Fin n)

/-- The all-`<mask>` canvas a draw starts from (`sample.py:715-718`, `y_init = None`). -/
def allMask (L n : ℕ) : Canvas L n := fun _ => none

/-- A denoiser: logits and their finite support at every position, as a function of the canvas (the encoder ran
once; the example's memory is fixed inside the closure).
src: scmd/model/sample.py:757-787 (`_decode(enc, y)` then the `-inf` writes) -/
structure Denoiser (L n : ℕ) where
  logits : Canvas L n → Fin L → Vec n
  support : Canvas L n → Fin L → Fin n → Bool

/-- The knobs this file formalises. `maxTake = 0` is "off".
src: scmd/model/sample.py:177-430 (`SamplerConfig` and its `__post_init__`, 376-430) -/
structure Config (n : ℕ) where
  steps : ℕ
  temperature : ℝ
  padId : Fin n
  eosId : Fin n
  excludePad : Bool
  maxTake : ℕ
  earlyExit : Bool
  /-- `schedule_domain = "eligible"` (F2); `false` is `"block"`, the default. -/
  eligibleDomain : Bool

/-- One step's randomness: a uniform on `[0, 1)` per position (the multinomial draw) and the tie order of the ranking
(the unstable `argsort`'s choice among equal confidences: smaller wins). -/
structure Noise (L : ℕ) where
  u : Fin L → ℝ
  tie : Equiv.Perm (Fin L)

variable {L n : ℕ} [NeZero n]

/-! ## Distributions, argmax, categorical draw -/

/-- The step's distribution at a position: `softmax(logits)` over the support.
src: scmd/model/sample.py:788 -/
def probs (D : Denoiser L n) (c : Canvas L n) (i : Fin L) : Vec n := softmaxOn (D.support c i) (D.logits c i)

/-- The tempered distribution `softmax(logits / T)` over the same support.
src: scmd/model/sample.py:810-817 -/
def tempered (D : Denoiser L n) (T : ℝ) (c : Canvas L n) (i : Fin L) : Vec n :=
  softmaxOn (D.support c i) (fun a => D.logits c i a / T)

theorem exists_max (p : Vec n) : ∃ i, ∀ j, p j ≤ p i := by
  obtain ⟨i, -, hi⟩ := Finset.exists_max_image Finset.univ p Finset.univ_nonempty
  exact ⟨i, fun j => hi j (Finset.mem_univ j)⟩

/-- The FIRST maximiser — `torch.argmax`/`max(dim)`'s documented tie rule. -/
def argmaxFirst (p : Vec n) : Fin n :=
  (Finset.univ.filter (fun i => ∀ j, p j ≤ p i)).min'
    (by obtain ⟨i, hi⟩ := exists_max p; exact ⟨i, by simp [hi]⟩)

theorem argmaxFirst_max (p : Vec n) (j : Fin n) : p j ≤ p (argmaxFirst p) := by
  have h := Finset.min'_mem (Finset.univ.filter (fun i => ∀ j, p j ≤ p i))
    (by obtain ⟨i, hi⟩ := exists_max p; exact ⟨i, by simp [hi]⟩)
  simp only [Finset.mem_filter, Finset.mem_univ, true_and] at h
  exact h j

/-- The cumulative distribution in id order. -/
def cdf (q : Vec n) (j : Fin n) : ℝ := ∑ i, if i ≤ j then q i else 0

/-- A categorical draw by inverse CDF from the uniform `u`: the least `j` with `u < cdf q j`. If none exists (only
when `u ≥ total mass`, which a uniform on `[0, 1)` against a normalised `q` never is), the argmax.
src: scmd/model/sample.py:1661-1667 (`_categorical`; distribution, not bit stream) -/
def catSample (q : Vec n) (u : ℝ) : Fin n :=
  if h : (Finset.univ.filter (fun j => u < cdf q j)).Nonempty then
    (Finset.univ.filter (fun j => u < cdf q j)).min' h
  else argmaxFirst q

/-! ## One step -/

section Step

variable (D : Denoiser L n) (cfg : Config n) (ν : Noise L) (c : Canvas L n)

/-- The argmax of the untempered distribution (`greedy`, kept whatever `T` does).
src: scmd/model/sample.py:789-793 -/
def greedy (i : Fin L) : Fin n := argmaxFirst (probs D c i)

/-- The id about to be committed if ranked: the draw at `T > 0`, the argmax at `T = 0`.
src: scmd/model/sample.py:789, 805-817 -/
def pred (i : Fin L) : Fin n :=
  if 0 < cfg.temperature then catSample (tempered D cfg.temperature c i) (ν.u i) else greedy D c i

/-- The ranking key: the UNTEMPERED probability of `pred`.
src: scmd/model/sample.py:818-824 -/
def conf (i : Fin L) : ℝ := probs D c i (pred D cfg ν c i)

/-- R10's candidates: masked, and not (R10 on and argmax `<pad>`).
src: scmd/model/sample.py:836-849 -/
def cand (i : Fin L) : Prop := c i = none ∧ ¬ (cfg.excludePad = true ∧ greedy D c i = cfg.padId)

/-- Some position is rankable.
src: scmd/model/sample.py:850 -/
def rankable : Prop := ∃ i, cand D cfg c i

/-- The take domain: the candidates if any, else (the fallback) every masked position.
src: scmd/model/sample.py:855-863 -/
def elig (i : Fin L) : Prop := if rankable D cfg c then cand D cfg c i else c i = none

/-- `j` outranks `i`: higher confidence, or equal confidence and earlier in the tie order. -/
def beats (j i : Fin L) : Prop :=
  conf D cfg ν c i < conf D cfg ν c j ∨ (conf D cfg ν c j = conf D cfg ν c i ∧ ν.tie j < ν.tie i)

/-- Masked positions left. src: scmd/model/sample.py:858 -/
def remaining : ℕ := (Finset.univ.filter (fun i => c i = none)).card

/-- The eligible count. src: scmd/model/sample.py:864 -/
def nElig : ℕ := (Finset.univ.filter (fun i => elig D cfg c i)).card

end Step

/-! ## The quota — computable -/

/-- `round(a / b)` half to even (torch's `round`); `0` at `b = 0`. -/
def roundHalfEven (a b : ℕ) : ℕ :=
  if b = 0 then 0
  else
    let q := a / b
    let r := a % b
    if 2 * r < b then q else if b < 2 * r then q + 1 else if q % 2 = 0 then q else q + 1

/-- The block schedule: `target = round(n0 · (1 − k/steps))`, `q = max(0, remaining − target)`, at least 1 while
anything remains. src: scmd/model/sample.py:643-647 -/
def quotaBlock (steps k n0 rem : ℕ) : ℕ :=
  let target := roundHalfEven (n0 * (steps - k)) steps
  let q := rem - target
  if 0 < rem then max q 1 else q

/-- The eligible schedule (F2): `ceil(eligible / left)`, `left = max(steps − k + 1, 1)`, at least 1 while anything
remains. src: scmd/model/sample.py:648-650 -/
def quotaElig (steps k rem e : ℕ) : ℕ :=
  let left := max (steps - k + 1) 1
  let q := (e + left - 1) / left
  if 0 < rem then max q 1 else 0

/-- The step's quota, after the `max_take_per_step` clamp and the last-step override (in that order).
src: scmd/model/sample.py:865, 888-892 -/
def quota (cfg : Config n) (n0 k rem e : ℕ) : ℕ :=
  let q0 := if cfg.eligibleDomain then quotaElig cfg.steps k rem e else quotaBlock cfg.steps k n0 rem
  let q1 := if cfg.maxTake = 0 then q0 else min q0 cfg.maxTake
  if k = cfg.steps then rem else q1

omit [NeZero n] in
theorem quota_pos (cfg : Config n) (n0 k rem e : ℕ) (h : 0 < rem) : 0 < quota cfg n0 k rem e := by
  unfold quota quotaElig quotaBlock
  by_cases hk : k = cfg.steps
  · simp [hk, h]
  · simp only [hk, ite_false, h, ite_true]
    split <;> split <;> omega

omit [NeZero n] in
/-- At the last step the quota is everything left: the budget is spent. -/
theorem quota_last (cfg : Config n) (n0 rem e : ℕ) : quota cfg n0 cfg.steps rem e = rem := by
  simp [quota]

/-! ## The take, the commit, the step -/

section Step2

variable (D : Denoiser L n) (cfg : Config n) (ν : Noise L) (n0 k : ℕ) (c : Canvas L n)

/-- The take: eligible, and fewer than `quota` eligible positions outrank it — the top-`quota` set.
src: scmd/model/sample.py:925 (`_topk_mask`, `sample.py:1497-1510`) -/
def take (i : Fin L) : Prop :=
  elig D cfg c i ∧
    (Finset.univ.filter (fun j => elig D cfg c j ∧ beats D cfg ν c j i)).card <
      quota cfg n0 k (remaining c) (nElig D cfg c)

/-- The committed id: the draw on a rankable row, the argmax on the fallback.
src: scmd/model/sample.py:947 -/
def commit (i : Fin L) : Fin n := if rankable D cfg c then pred D cfg ν c i else greedy D c i

/-- One reverse step `k`: commit every taken position, leave the rest.
src: scmd/model/sample.py:973-977 -/
def stepCanvas : Canvas L n := fun i => if take D cfg ν n0 k c i then some (commit D cfg ν c i) else c i

end Step2

/-- Every masked position becomes `<pad>` (the early exit's fill).
src: scmd/model/sample.py:1036-1042 -/
def fillPad (cfg : Config n) (c : Canvas L n) : Canvas L n := fun i => some ((c i).getD cfg.padId)

/-- The early-exit test: some committed `<eos>` has no mask to its left (equivalently, the leftmost committed `<eos>`
does not).
src: scmd/model/sample.py:1013-1018 -/
def done (cfg : Config n) (c : Canvas L n) : Prop := ∃ i, c i = some cfg.eosId ∧ ∀ j, j < i → c j ≠ none

/-- The loop: `while masked.any() and step < steps`, with the early exit. `fuel` is the steps left; `k` the number of
the step about to run.
src: scmd/model/sample.py:745-1023 -/
def go (D : Denoiser L n) (cfg : Config n) (noise : ℕ → Noise L) (n0 : ℕ) : ℕ → ℕ → Canvas L n → Canvas L n
  | 0, _, c => c
  | fuel + 1, k, c =>
    if ∀ i, c i ≠ none then c
    else
      let c' := stepCanvas D cfg (noise k) n0 k c
      if cfg.earlyExit = true ∧ done cfg c' then fillPad cfg c' else go D cfg noise n0 fuel (k + 1) c'

/-- The post-loop fill: anything still masked takes the argmax at the final canvas.
src: scmd/model/sample.py:1043-1075 -/
def fillArgmax (D : Denoiser L n) (c : Canvas L n) : Fin L → Fin n := fun i => (c i).getD (greedy D c i)

/-- One draw from the canvas `c0` (`n0` its mask count), steps `1 … steps`, then the fill. Total by type: no position
of the result is masked. src: scmd/model/sample.py:653-1118 -/
def sample (D : Denoiser L n) (cfg : Config n) (noise : ℕ → Noise L) (c0 : Canvas L n) : Fin L → Fin n :=
  fillArgmax D (go D cfg noise (remaining c0) cfg.steps 1 c0)

/-! ## Never re-mask -/

theorem elig_masked {D : Denoiser L n} {cfg : Config n} {c : Canvas L n} {i : Fin L} (h : elig D cfg c i) :
    c i = none := by
  unfold elig at h
  split at h
  · exact h.1
  · exact h

theorem take_masked {D : Denoiser L n} {cfg : Config n} {ν : Noise L} {n0 k : ℕ} {c : Canvas L n} {i : Fin L}
    (h : take D cfg ν n0 k c i) : c i = none := elig_masked h.1

/-- A committed position is never re-masked, nor changed, by a step. -/
theorem stepCanvas_keeps (D : Denoiser L n) (cfg : Config n) (ν : Noise L) (n0 k : ℕ) {c : Canvas L n}
    {i : Fin L} {a : Fin n} (h : c i = some a) : stepCanvas D cfg ν n0 k c i = some a := by
  unfold stepCanvas
  by_cases ht : take D cfg ν n0 k c i
  · rw [take_masked ht] at h; cases h
  · simp [ht, h]

omit [NeZero n] in
theorem fillPad_keeps (cfg : Config n) {c : Canvas L n} {i : Fin L} {a : Fin n} (h : c i = some a) :
    fillPad cfg c i = some a := by
  simp [fillPad, h]

/-- Across the whole loop, a committed position keeps its id. -/
theorem go_keeps (D : Denoiser L n) (cfg : Config n) (noise : ℕ → Noise L) (n0 : ℕ) :
    ∀ (fuel k : ℕ) {c : Canvas L n} {i : Fin L} {a : Fin n}, c i = some a →
      go D cfg noise n0 fuel k c i = some a := by
  intro fuel
  induction fuel with
  | zero => intro k c i a h; simpa [go] using h
  | succ fuel ih =>
    intro k c i a h
    simp only [go]
    split
    · exact h
    · have h' := stepCanvas_keeps D cfg (noise k) n0 k h
      split
      · exact fillPad_keeps cfg h'
      · exact ih (k + 1) h'

/-- A draw agrees with its initial canvas wherever that canvas was committed. -/
theorem sample_keeps (D : Denoiser L n) (cfg : Config n) (noise : ℕ → Noise L) {c0 : Canvas L n} {i : Fin L}
    {a : Fin n} (h : c0 i = some a) : sample D cfg noise c0 i = a := by
  simp [sample, fillArgmax, go_keeps D cfg noise _ cfg.steps 1 h]

/-! ## R10: nothing is committed against a `<pad>` argmax -/

/-- `against_argmax = 0` (`sample.py:967`): under R10, a taken position whose argmax is `<pad>` commits `<pad>`
— on a rankable row it is never taken, on the fallback the argmax is what is committed. -/
theorem commit_pad_of_greedy_pad {D : Denoiser L n} {cfg : Config n} {ν : Noise L} {n0 k : ℕ} {c : Canvas L n}
    {i : Fin L} (hR10 : cfg.excludePad = true) (ht : take D cfg ν n0 k c i)
    (hg : greedy D c i = cfg.padId) : commit D cfg ν c i = cfg.padId := by
  unfold commit
  by_cases hr : rankable D cfg c
  · have he := ht.1
    unfold elig at he
    rw [ite_eq_left hr] at he
    exact absurd ⟨hR10, hg⟩ he.2
  · rw [ite_eq_right hr]; exact hg

/-! ## Progress: at least one, at most `quota`, positions per step -/

section Progress

variable (D : Denoiser L n) (cfg : Config n) (ν : Noise L) (n0 k : ℕ) (c : Canvas L n)

theorem elig_nonempty (h : ∃ i, c i = none) : (Finset.univ.filter (fun i => elig D cfg c i)).Nonempty := by
  by_cases hr : rankable D cfg c
  · obtain ⟨i, hi⟩ := hr
    refine ⟨i, Finset.mem_filter.mpr ⟨Finset.mem_univ _, ?_⟩⟩
    unfold elig; rw [ite_eq_left ⟨i, hi⟩]; exact hi
  · obtain ⟨i, hi⟩ := h
    refine ⟨i, Finset.mem_filter.mpr ⟨Finset.mem_univ _, ?_⟩⟩
    unfold elig; rw [ite_eq_right hr]; exact hi

/-- While anything is masked, the step takes at least one position (the quota is `≥ 1` and the best-ranked eligible
position is outranked by nobody). -/
theorem take_exists (h : ∃ i, c i = none) : ∃ i, take D cfg ν n0 k c i := by
  set E := Finset.univ.filter (fun i => elig D cfg c i) with hE
  have hne := elig_nonempty D cfg c h
  obtain ⟨i0, hi0, hmax⟩ := Finset.exists_max_image E (conf D cfg ν c) hne
  set E' := E.filter (fun j => conf D cfg ν c j = conf D cfg ν c i0)
  have hne' : E'.Nonempty := ⟨i0, by simp [E', hi0]⟩
  obtain ⟨i1, hi1, hmin⟩ := Finset.exists_min_image E' (fun j => ν.tie j) hne'
  simp only [E', Finset.mem_filter] at hi1
  refine ⟨i1, by simpa [E] using hi1.1, ?_⟩
  have hzero : (Finset.univ.filter (fun j => elig D cfg c j ∧ beats D cfg ν c j i1)) = ∅ := by
    apply Finset.filter_eq_empty_iff.mpr
    intro j _ ⟨hj, hb⟩
    have hjE : j ∈ E := by simp [E, hj]
    rcases hb with hlt | ⟨heq, htie⟩
    · have := hmax j hjE; rw [hi1.2] at hlt; linarith
    · have hjE' : j ∈ E' := by simp [E', hjE, heq, hi1.2]
      have := hmin j hjE'
      exact absurd htie (not_lt.mpr this)
  rw [hzero, Finset.card_empty]
  have hrem : 0 < remaining c := by
    obtain ⟨i, hi⟩ := h
    exact Finset.card_pos.mpr ⟨i, by simp [hi]⟩
  exact quota_pos cfg n0 k _ _ hrem

/-- A step takes at most `quota` positions. -/
theorem take_card_le :
    (Finset.univ.filter (fun i => take D cfg ν n0 k c i)).card ≤
      quota cfg n0 k (remaining c) (nElig D cfg c) := by
  set T := Finset.univ.filter (fun i => take D cfg ν n0 k c i) with hT
  rcases T.eq_empty_or_nonempty with h0 | hne
  · rw [h0]; exact Nat.zero_le _
  obtain ⟨w0, hw0, hmin⟩ := Finset.exists_min_image T (conf D cfg ν c) hne
  set T' := T.filter (fun j => conf D cfg ν c j = conf D cfg ν c w0)
  have hne' : T'.Nonempty := ⟨w0, by simp [T', hw0]⟩
  obtain ⟨w, hw, hmax⟩ := Finset.exists_max_image T' (fun j => ν.tie j) hne'
  simp only [T', Finset.mem_filter] at hw
  have hwT : take D cfg ν n0 k c w := by simpa [T] using hw.1
  have hsub : T.erase w ⊆ Finset.univ.filter (fun j => elig D cfg c j ∧ beats D cfg ν c j w) := by
    intro t ht
    rw [Finset.mem_erase] at ht
    have htT : take D cfg ν n0 k c t := by simpa [T] using ht.2
    refine Finset.mem_filter.mpr ⟨Finset.mem_univ t, htT.1, ?_⟩
    have hle : conf D cfg ν c w ≤ conf D cfg ν c t := by rw [hw.2]; exact hmin t ht.2
    rcases lt_or_eq_of_le hle with hlt | heq
    · exact Or.inl hlt
    · right
      refine ⟨heq.symm, ?_⟩
      have htT' : t ∈ T' := by simp [T', ht.2, ← heq, hw.2]
      have hle' := hmax t htT'
      rcases lt_or_eq_of_le hle' with h1 | h1
      · exact h1
      · exact absurd (ν.tie.injective h1) ht.1
  have h1 := Finset.card_le_card hsub
  rw [Finset.card_erase_of_mem hw.1] at h1
  have h2 := hwT.2
  omega

/-- A step strictly lowers the mask count while anything is masked. -/
theorem remaining_step_lt (h : ∃ i, c i = none) :
    remaining (stepCanvas D cfg ν n0 k c) < remaining c := by
  unfold remaining
  apply Finset.card_lt_card
  rw [Finset.ssubset_iff_of_subset]
  · obtain ⟨i, hi⟩ := take_exists D cfg ν n0 k c h
    refine ⟨i, by simp [take_masked hi], ?_⟩
    intro hmem
    have h2 := (Finset.mem_filter.mp hmem).2
    unfold stepCanvas at h2
    rw [ite_eq_left hi] at h2
    cases h2
  · intro j hj
    simp only [Finset.mem_filter, Finset.mem_univ, true_and] at hj ⊢
    cases hc : c j with
    | none => rfl
    | some a => rw [stepCanvas_keeps D cfg ν n0 k hc] at hj; cases hj

end Progress

omit [NeZero n] in
theorem fillPad_total (cfg : Config n) (c : Canvas L n) (i : Fin L) : fillPad cfg c i ≠ none := by
  simp [fillPad]

/-- The loop alone leaves nothing masked when it has at least as many steps as masks. With the all-mask canvas this
needs `steps ≥ Ly` (`v5e_cli.py`'s `--max-take-per-step` help: "a genuinely sequential draw needs --steps >= Ly");
at the shipped `steps = 32 < Ly = 512` the R10-refused tail reaches `fillArgmax`. -/
theorem go_complete (D : Denoiser L n) (cfg : Config n) (noise : ℕ → Noise L) (n0 : ℕ) :
    ∀ (fuel k : ℕ) (c : Canvas L n), remaining c ≤ fuel → ∀ i, go D cfg noise n0 fuel k c i ≠ none := by
  intro fuel
  induction fuel with
  | zero =>
    intro k c h i
    have h0 : remaining c = 0 := by omega
    unfold remaining at h0
    rw [Finset.card_eq_zero, Finset.filter_eq_empty_iff] at h0
    simpa [go] using h0 (Finset.mem_univ i)
  | succ fuel ih =>
    intro k c h i
    simp only [go]
    split
    · rename_i hall; exact hall i
    · rename_i hall
      have hex : ∃ j, c j = none := by
        by_contra hno
        exact hall (fun j hj => hno ⟨j, hj⟩)
      split
      · exact fillPad_total cfg _ i
      · have := remaining_step_lt D cfg (noise k) n0 k c hex
        exact ih (k + 1) _ (by omega) i

/-- The draw is total — no position of the result is `<mask>` — and the loop alone achieves it when
`remaining c0 ≤ steps`. -/
theorem sample_loop_complete (D : Denoiser L n) (cfg : Config n) (noise : ℕ → Noise L) (c0 : Canvas L n)
    (h : remaining c0 ≤ cfg.steps) (i : Fin L) : go D cfg noise (remaining c0) cfg.steps 1 c0 i ≠ none :=
  go_complete D cfg noise _ cfg.steps 1 c0 h i

/-! ## Support facts: every draw lands in the support -/

omit [NeZero n] in
theorem softmaxOn_pos {S : Fin n → Bool} (x : Vec n) {i : Fin n} (hi : S i = true) : 0 < softmaxOn S x i := by
  unfold softmaxOn
  rw [ite_eq_left_iff.mpr (fun h => absurd hi h)]
  refine div_pos (Real.exp_pos _) ?_
  have := Finset.single_le_sum (f := fun j => if S j then Real.exp (x j) else 0)
    (fun j _ => by split_ifs <;> simp [(Real.exp_pos _).le]) (Finset.mem_univ i)
  simp only [hi, ↓reduceIte] at this
  exact lt_of_lt_of_le (Real.exp_pos _) this

omit [NeZero n] in
/-- A position with positive `softmaxOn` mass is in the support (off it the weight is `0`, the `-inf` logit). -/
theorem support_of_softmaxOn_pos {S : Fin n → Bool} {x : Vec n} {i : Fin n} (h : 0 < softmaxOn S x i) :
    S i = true := by
  by_contra hn
  simp [softmaxOn, Bool.eq_false_iff.mpr hn] at h

/-- On a nonempty support the argmax lies in it. -/
theorem argmaxFirst_support {S : Fin n → Bool} (x : Vec n) (hS : ∃ j, S j = true) :
    S (argmaxFirst (softmaxOn S x)) = true := by
  obtain ⟨j, hj⟩ := hS
  exact support_of_softmaxOn_pos (lt_of_lt_of_le (softmaxOn_pos x hj) (argmaxFirst_max _ j))

omit [NeZero n] in
/-- The cumulative distribution steps by `q j` at `j`: `cdf q j = cdf q j' + q j` for `j = j' + 1`. -/
theorem cdf_succ (q : Vec n) (j j' : Fin n) (h : j.val = j'.val + 1) : cdf q j = cdf q j' + q j := by
  unfold cdf
  have : ∀ i : Fin n, (if i ≤ j then q i else 0) = (if i ≤ j' then q i else 0) + (if j = i then q i else 0) := by
    intro i
    simp only [Fin.le_iff_val_le_val, Fin.ext_iff]
    split_ifs <;> first | (exfalso; omega) | simp
  simp only [this, Finset.sum_add_distrib, Finset.sum_ite_eq, Finset.mem_univ, ite_true]

/-- **The categorical draw lands in the support** for a uniform `u ≥ 0`: the least `j` with `u < cdf q j` carries
positive mass (else the cdf would already exceed `u` one id earlier, or be `0` at id `0`). -/
theorem catSample_support {S : Fin n → Bool} (x : Vec n) (hS : ∃ j, S j = true) {u : ℝ} (hu : 0 ≤ u) :
    S (catSample (softmaxOn S x) u) = true := by
  unfold catSample
  split
  · rename_i hne
    set F := Finset.univ.filter (fun j => u < cdf (softmaxOn S x) j)
    set j0 := F.min' hne
    have hj0 : u < cdf (softmaxOn S x) j0 := (Finset.mem_filter.mp (F.min'_mem hne)).2
    refine support_of_softmaxOn_pos (lt_of_le_of_ne (softmaxOn_nonneg S x j0) fun h0 => ?_)
    rcases Nat.eq_zero_or_pos j0.val with hz | hp
    · have hc : cdf (softmaxOn S x) j0 = softmaxOn S x j0 := by
        unfold cdf
        rw [Finset.sum_eq_single j0]
        · simp
        · intro b _ hb
          have : ¬ b ≤ j0 := by
            intro hle
            exact hb (Fin.ext (by have : b.val ≤ j0.val := hle; omega))
          simp [this]
        · simp
      rw [hc, ← h0] at hj0
      linarith
    · set j' : Fin n := ⟨j0.val - 1, by omega⟩
      have hc := cdf_succ (softmaxOn S x) j0 j' (by simp [j']; omega)
      rw [hc, ← h0, add_zero] at hj0
      have hmem : j' ∈ F := Finset.mem_filter.mpr ⟨Finset.mem_univ _, hj0⟩
      have hle : j0 ≤ j' := F.min'_le j' hmem
      have : j0.val ≤ j0.val - 1 := hle
      omega
  · exact argmaxFirst_support x hS

/-- Every position's support is nonempty: some id has a finite logit (the gen-1 head always has the vocabulary
minus `<mask>`; under `--syntax l1` the grammar's own completability rule keeps one legal id). -/
def SupportNonempty (D : Denoiser L n) : Prop := ∀ c i, ∃ k, D.support c i k = true

/-- What a step commits is in the support of the step-start canvas, whenever the multinomial uniform is `≥ 0`. -/
theorem commit_support (D : Denoiser L n) (cfg : Config n) (ν : Noise L) (c : Canvas L n) (i : Fin L)
    (hS : SupportNonempty D) (hu : 0 ≤ ν.u i) : D.support c i (commit D cfg ν c i) = true := by
  have hg : D.support c i (greedy D c i) = true := argmaxFirst_support _ (hS c i)
  unfold commit pred
  split_ifs
  · exact catSample_support _ (hS c i) hu
  · exact hg
  · exact hg

/-! ## The grammar's settle (`--syntax l1`) -/

/-- The view grammar as the sampler reads it (`scmd.model.syntax.ViewGrammar`): which ids are `NAME`s (committed
without a check) and the legality of id `k` at position `i` of a canvas (`allowed` / `legal_at`, which agree at a
masked live position). NOT modelled: the grammar's scan itself (`syntax.py:133-206`), a parameter here.
src: scmd/model/syntax.py:86-206 -/
structure Grammar (L n : ℕ) where
  isName : Fin n → Bool
  legal : Canvas L n → Fin L → Fin n → Bool

/-- The pending take settled next: highest key, ties to the smallest position (`key.argmax(dim=1)`).
src: scmd/model/syntax.py:229-233 -/
def pickTop (key : Fin L → ℝ) (P : Finset (Fin L)) (h : P.Nonempty) : Fin L :=
  (P.filter (fun j => ∀ k ∈ P, key k ≤ key j)).min' (by
    obtain ⟨j, hj, hmax⟩ := Finset.exists_max_image P key h
    exact ⟨j, Finset.mem_filter.mpr ⟨hj, hmax⟩⟩)

theorem pickTop_mem (key : Fin L → ℝ) (P : Finset (Fin L)) (h : P.Nonempty) : pickTop key P h ∈ P :=
  (Finset.mem_filter.mp (Finset.min'_mem _ _)).1

/-- A re-draw at `i`: the step-start logits restricted to what is legal on the canvas as it now stands; the legal
argmax where `greedyAt`, else a tempered draw from the uniform `ρ i`. src: scmd/model/syntax.py:236-249 -/
def redraw (D : Denoiser L n) (G : Grammar L n) (T : ℝ) (greedyAt : Fin L → Bool) (ρ : Fin L → ℝ)
    (c cur : Canvas L n) (i : Fin L) : Fin n :=
  let S : Fin n → Bool := fun k => D.support c i k && G.legal cur i k
  if greedyAt i = true ∨ ¬ 0 < T then argmaxFirst (softmaxOn S (D.logits c i))
  else catSample (softmaxOn S (fun k => D.logits c i k / T)) (ρ i)

/-- The settle loop: take the top pending position, keep its commit when legal on `cur`, else re-draw; commit it to
`cur`; repeat. `fuel` is the pending count. src: scmd/model/syntax.py:226-260 -/
def settleGo (D : Denoiser L n) (G : Grammar L n) (T : ℝ) (greedyAt : Fin L → Bool) (ρ : Fin L → ℝ)
    (c : Canvas L n) (key : Fin L → ℝ) : ℕ → Canvas L n → Finset (Fin L) → (Fin L → Fin n) → (Fin L → Fin n)
  | 0, _, _, com => com
  | fuel + 1, cur, P, com =>
    if h : P.Nonempty then
      let pos := pickTop key P h
      let tok := if G.legal cur pos (com pos) = true then com pos else redraw D G T greedyAt ρ c cur pos
      settleGo D G T greedyAt ρ c key fuel (Function.update cur pos (some tok)) (P.erase pos)
        (Function.update com pos tok)
    else com

/-- `ViewGrammar.settle`: the `NAME` takes are committed first, unchecked; the rest one at a time in `key` order.
src: scmd/model/syntax.py:208-260 -/
def settle (D : Denoiser L n) (G : Grammar L n) (T : ℝ) (greedyAt : Fin L → Bool) (ρ : Fin L → ℝ)
    (c : Canvas L n) (takes : Finset (Fin L)) (com : Fin L → Fin n) (key : Fin L → ℝ) : Fin L → Fin n :=
  let names := takes.filter (fun i => G.isName (com i) = true)
  let cur0 : Canvas L n := fun i => if i ∈ names then some (com i) else c i
  let P := takes \ names
  settleGo D G T greedyAt ρ c key P.card cur0 P com

theorem settleGo_empty (D : Denoiser L n) (G : Grammar L n) (T : ℝ) (greedyAt : Fin L → Bool) (ρ : Fin L → ℝ)
    (c : Canvas L n) (key : Fin L → ℝ) (fuel : ℕ) (cur : Canvas L n) (com : Fin L → Fin n) :
    settleGo D G T greedyAt ρ c key fuel cur ∅ com = com := by
  cases fuel <;> simp [settleGo]

/-- **The identity settle is exact on a step that takes at most one position** whose commit is legal on the
step-start canvas: with one take there is no earlier take to make it illegal. -/
theorem settle_of_card_le_one (D : Denoiser L n) (G : Grammar L n) (T : ℝ) (greedyAt : Fin L → Bool)
    (ρ : Fin L → ℝ) (c : Canvas L n) (takes : Finset (Fin L)) (com : Fin L → Fin n) (key : Fin L → ℝ)
    (hT : takes.card ≤ 1) (hleg : ∀ i ∈ takes, G.legal c i (com i) = true) :
    settle D G T greedyAt ρ c takes com key = com := by
  rcases Finset.eq_empty_or_nonempty takes with h0 | ⟨x, hxm⟩
  · subst h0; simp [settle, settleGo_empty]
  · have h1 : takes = {x} :=
      Finset.eq_singleton_iff_unique_mem.mpr ⟨hxm, fun y hy => Finset.card_le_one.mp hT y hy x hxm⟩
    subst h1
    by_cases hn : G.isName (com x) = true
    · have hP : ({x} : Finset (Fin L)) \ ({x} : Finset (Fin L)).filter (fun i => G.isName (com i) = true) = ∅ := by
        simp [Finset.filter_singleton, hn]
      simp only [settle, hP, settleGo_empty]
    · have hnames : ({x} : Finset (Fin L)).filter (fun i => G.isName (com i) = true) = ∅ := by
        simp [Finset.filter_singleton, hn]
      have hcur : (fun i => if i ∈ (∅ : Finset (Fin L)) then some (com i) else c i) = c := by
        funext i; simp
      simp only [settle, hnames, Finset.sdiff_empty, hcur, Finset.card_singleton]
      have hne : ({x} : Finset (Fin L)).Nonempty := Finset.singleton_nonempty x
      have hpick : pickTop key {x} hne = x := Finset.mem_singleton.mp (pickTop_mem key {x} hne)
      simp only [settleGo, hne, ↓reduceDIte, hpick, hleg x (Finset.mem_singleton_self x), ↓reduceIte,
        Function.update_eq_self]

section StepG

variable (D : Denoiser L n) (G : Grammar L n) (cfg : Config n)

/-- Where the settle's re-draw is the argmax: an unrankable row (its commit is the argmax) or `T = 0`.
src: scmd/model/sample.py:951-955 -/
def greedyAt (c : Canvas L n) : Fin L → Bool := fun _ => decide (¬ rankable D cfg c) || decide (¬ 0 < cfg.temperature)

/-- One reverse step under `--syntax l1`: the takes of `stepCanvas`, their commits passed through `settle` with the
ranking key. src: scmd/model/sample.py:925-977 -/
def stepCanvasG (ν : Noise L) (ρ : Fin L → ℝ) (n0 k : ℕ) (c : Canvas L n) : Canvas L n :=
  let T := Finset.univ.filter (fun i => take D cfg ν n0 k c i)
  let com := settle D G cfg.temperature (greedyAt D cfg c) ρ c T (commit D cfg ν c) (conf D cfg ν c)
  fun i => if take D cfg ν n0 k c i then some (com i) else c i

/-- The loop under `--syntax l1`; `ρ k` is step `k`'s re-draw uniforms (the same generator's later draws).
src: scmd/model/sample.py:745-1023 -/
def goG (noise : ℕ → Noise L) (ρ : ℕ → Fin L → ℝ) (n0 : ℕ) : ℕ → ℕ → Canvas L n → Canvas L n
  | 0, _, c => c
  | fuel + 1, k, c =>
    if ∀ i, c i ≠ none then c
    else
      let c' := stepCanvasG D G cfg (noise k) (ρ k) n0 k c
      if cfg.earlyExit = true ∧ done cfg c' then fillPad cfg c' else goG noise ρ n0 fuel (k + 1) c'

/-- The post-loop fill under `--syntax l1`: the argmax at every masked position, settled at `T = 0` with the argmax's
own probability as the key. src: scmd/model/sample.py:1043-1075 -/
def fillArgmaxG (ρ : Fin L → ℝ) (c : Canvas L n) : Fin L → Fin n :=
  let T := Finset.univ.filter (fun i => c i = none)
  let com := settle D G 0 (fun _ => true) ρ c T (greedy D c) (fun i => probs D c i (greedy D c i))
  fun i => (c i).getD (com i)

/-- One draw under `--syntax l1`, the settle modelled. -/
def sampleG (noise : ℕ → Noise L) (ρ : ℕ → Fin L → ℝ) (c0 : Canvas L n) : Fin L → Fin n :=
  fillArgmaxG D G (ρ (cfg.steps + 1)) (goG D G cfg noise ρ (remaining c0) cfg.steps 1 c0)

end StepG

/-- **Settle exactness**: `max_take_per_step = 1` and at least as many steps as masks to fill. Then every step takes
at most one position — including the last, where `quota = remaining ≤ 1` — and the loop leaves nothing for the
post-loop fill. On the all-mask canvas the second half is `steps ≥ Ly` (`v5e_cli.py:1338-1340`: "a genuinely
sequential draw needs --steps >= Ly"; the bridge's `l1seq/steps=512`, `v5e_score.py:381-400`). -/
def Config.SettleExact (cfg : Config n) (rem : ℕ) : Prop := cfg.maxTake = 1 ∧ rem ≤ cfg.steps

/-- The same test on the CLI's integers (`--max-take-per-step`, `--steps`, the canvas length), for a `Bool` domain. -/
def settleExactNat (maxTake steps rem : ℕ) : Bool := decide (maxTake = 1 ∧ rem ≤ steps)

omit [NeZero n] in
theorem settleExact_iff (cfg : Config n) (rem : ℕ) :
    cfg.SettleExact rem ↔ settleExactNat cfg.maxTake cfg.steps rem = true := by
  simp [Config.SettleExact, settleExactNat]

omit [NeZero n] in
theorem remaining_allMask : remaining (allMask L n) = L := by
  simp [remaining, allMask]

/-- Under `max_take_per_step = 1`, a step with at most one position left to take, or before the last step, takes at
most one position. -/
theorem take_card_le_one (D : Denoiser L n) (cfg : Config n) (ν : Noise L) (n0 k : ℕ) (c : Canvas L n)
    (hm : cfg.maxTake = 1) (hk : k = cfg.steps → remaining c ≤ 1) :
    (Finset.univ.filter (fun i => take D cfg ν n0 k c i)).card ≤ 1 := by
  refine le_trans (take_card_le D cfg ν n0 k c) ?_
  unfold quota
  by_cases h : k = cfg.steps
  · simp only [h, ↓reduceIte]; exact hk h
  · simp only [h, ↓reduceIte, hm, one_ne_zero]; exact min_le_right _ _

theorem stepCanvasG_eq (D : Denoiser L n) (G : Grammar L n) (cfg : Config n) (ν : Noise L) (ρ : Fin L → ℝ)
    (n0 k : ℕ) (c : Canvas L n) (hG : ∀ c i a, D.support c i a = true → G.legal c i a = true)
    (hS : SupportNonempty D) (hu : ∀ i, 0 ≤ ν.u i)
    (hcard : (Finset.univ.filter (fun i => take D cfg ν n0 k c i)).card ≤ 1) :
    stepCanvasG D G cfg ν ρ n0 k c = stepCanvas D cfg ν n0 k c := by
  have hset := settle_of_card_le_one D G cfg.temperature (greedyAt D cfg c) ρ c _ (commit D cfg ν c)
    (conf D cfg ν c) hcard (fun i _ => hG c i _ (commit_support D cfg ν c i hS (hu i)))
  funext i
  simp only [stepCanvasG, stepCanvas, hset]

/-- The `--syntax l1` loop is the settle-free loop, while the steps outnumber the masks and one position is taken a
step. -/
theorem goG_eq_go (D : Denoiser L n) (G : Grammar L n) (cfg : Config n) (noise : ℕ → Noise L)
    (ρ : ℕ → Fin L → ℝ) (n0 : ℕ) (hG : ∀ c i a, D.support c i a = true → G.legal c i a = true)
    (hS : SupportNonempty D) (hu : ∀ k i, 0 ≤ (noise k).u i) (hm : cfg.maxTake = 1) :
    ∀ (fuel k : ℕ) (c : Canvas L n), fuel + k = cfg.steps + 1 → remaining c ≤ fuel →
      goG D G cfg noise ρ n0 fuel k c = go D cfg noise n0 fuel k c := by
  intro fuel
  induction fuel with
  | zero => intro k c _ _; rfl
  | succ fuel ih =>
    intro k c hfk hrem
    simp only [goG, go]
    split
    · rfl
    · rename_i hall
      have hex : ∃ j, c j = none := by
        by_contra hno
        exact hall (fun j hj => hno ⟨j, hj⟩)
      have hcard := take_card_le_one D cfg (noise k) n0 k c hm (fun hk => by omega)
      rw [stepCanvasG_eq D G cfg (noise k) (ρ k) n0 k c hG hS (hu k) hcard]
      split
      · rfl
      · exact ih (k + 1) _ (by omega) (by have := remaining_step_lt D cfg (noise k) n0 k c hex; omega)

/-- **`sampleG_eq_sample`: under `Config.SettleExact` the `--syntax l1` draw IS the settle-free `sample`** — the
grammar enters only as the denoiser's support (`hG`: the support at a canvas is inside the grammar's legal set, as
`grammar.allowed` masks the logits, `sample.py:785-787`). This is the domain on which the GPU link may treat
`settle` as the identity. -/
theorem sampleG_eq_sample (D : Denoiser L n) (G : Grammar L n) (cfg : Config n) (noise : ℕ → Noise L)
    (ρ : ℕ → Fin L → ℝ) (c0 : Canvas L n) (hG : ∀ c i a, D.support c i a = true → G.legal c i a = true)
    (hS : SupportNonempty D) (hu : ∀ k i, 0 ≤ (noise k).u i) (hx : cfg.SettleExact (remaining c0)) :
    sampleG D G cfg noise ρ c0 = sample D cfg noise c0 := by
  have hgo := goG_eq_go D G cfg noise ρ (remaining c0) hG hS hu hx.1 cfg.steps 1 c0 rfl hx.2
  funext i
  have hc := sample_loop_complete D cfg noise c0 hx.2 i
  simp only [sampleG, sample, fillArgmaxG, fillArgmax, hgo]
  cases h : go D cfg noise (remaining c0) cfg.steps 1 c0 i with
  | none => exact absurd h hc
  | some a => rfl

/-- The all-mask draw (`v5e-draw`'s): exact under `max_take_per_step = 1` and `steps ≥ Ly`. -/
theorem sampleG_allMask_eq (D : Denoiser L n) (G : Grammar L n) (cfg : Config n) (noise : ℕ → Noise L)
    (ρ : ℕ → Fin L → ℝ) (hG : ∀ c i a, D.support c i a = true → G.legal c i a = true)
    (hS : SupportNonempty D) (hu : ∀ k i, 0 ≤ (noise k).u i) (hx : cfg.SettleExact L) :
    sampleG D G cfg noise ρ (allMask L n) = sample D cfg noise (allMask L n) :=
  sampleG_eq_sample D G cfg noise ρ _ hG hS hu (by rw [remaining_allMask]; exact hx)

/-! ## `SamplerConfig`'s guards -/

/-- `SamplerConfig.__post_init__`'s refusals on the knobs this file models: `steps ≥ 1`, `T ≥ 0`, and `early_exit`
at `T > 0` only with `max_take_per_step = 1` (`compact` and `pad_draw_policy = "remask"` are not modelled).
src: scmd/model/sample.py:376-414 -/
def Config.Valid (cfg : Config n) : Prop :=
  1 ≤ cfg.steps ∧ 0 ≤ cfg.temperature ∧ (cfg.earlyExit = true → 0 < cfg.temperature → cfg.maxTake = 1)

/-- The guards on the CLI's integers (`--steps`, `--temperature` in thousandths, `--max-take-per-step`,
`--early-exit`), for a `Bool` domain. -/
def validNat (steps temperatureMilli maxTake : ℕ) (earlyExit : Bool) : Bool :=
  decide (1 ≤ steps) && (!earlyExit || temperatureMilli == 0 || maxTake == 1)

omit [NeZero n] in
theorem valid_of_validNat (cfg : Config n) (tm : ℕ) (ht : cfg.temperature = (tm : ℝ) / 1000)
    (h : validNat cfg.steps tm cfg.maxTake cfg.earlyExit = true) : cfg.Valid := by
  simp only [validNat, Bool.and_eq_true, decide_eq_true_eq, Bool.or_eq_true, Bool.not_eq_true',
    beq_iff_eq] at h
  refine ⟨h.1, by rw [ht]; positivity, fun he hT => ?_⟩
  rcases h.2 with (h1 | h1) | h1
  · rw [h1] at he; cases he
  · rw [ht, h1] at hT; simp at hT
  · exact h1

/-- **The model's validity for a draw**: `SamplerConfig`'s guards and, under `--syntax l1`, settle exactness on the
canvas to fill (`l1seq` needs `steps ≥ Ly`: the code does not refuse a shorter one, it is not sequential and the
bridge refuses its signature, `v5e_score.py:455-459`). -/
def Config.valid (cfg : Config n) (syntaxL1 : Bool) (rem : ℕ) : Prop :=
  cfg.Valid ∧ (syntaxL1 = true → cfg.SettleExact rem)

/-! ## The gen-1 draw configurations — `doc/v6-gates-draft-2026-10-19.toml:144-148`, `scmd/eval/v5e_draw.py:46-47` -/

/-- The joint output space of an example with `K` presented slots: `V_out + K`. -/
abbrev OutDim (K : ℕ) : ℕ := Scmd.Geometry.vOut + K

instance (K : ℕ) : NeZero (OutDim K) := ⟨by unfold OutDim Scmd.Geometry.vOut Scmd.Geometry.vTok; omega⟩

/-- @mirror scmd.common.schemas.PAD_ID, in the joint space. -/
def padOut (K : ℕ) : Fin (OutDim K) := ⟨Scmd.Geometry.padId, by
  unfold OutDim Scmd.Geometry.vOut Scmd.Geometry.vTok Scmd.Geometry.padId; omega⟩
/-- @mirror scmd.common.schemas.EOS_ID, in the joint space. -/
def eosOut (K : ℕ) : Fin (OutDim K) := ⟨Scmd.Geometry.eosId, by
  unfold OutDim Scmd.Geometry.vOut Scmd.Geometry.vTok Scmd.Geometry.eosId; omega⟩

/-- The [S43f]/[S43h] campaign draw: 32 steps, `T = 0.7`, R10 on, every schedule knob off.
src: scmd/eval/v5e_draw.py:46-47,57-61; scmd/model/sample.py:204-225 -/
def campaignDraw (K : ℕ) : Config (OutDim K) :=
  { steps := 32, temperature := 7 / 10, padId := padOut K, eosId := eosOut K, excludePad := true, maxTake := 0,
    earlyExit := false, eligibleDomain := false }

/-- The S50 draft's primary sampler (`l1seq`): `max_take_per_step = 1`, `early_exit = true`, `T = 0.7`, and
`steps = Ly = 512` — the bridge reference's `l1seq/steps=512/T=0.7` (`v5e_score.py:381-400, 455-459`; a draw at the
CLI's default 32 would sign `l1seq/steps=32` and be refused). `--syntax l1` lives in the denoiser's support.
src: doc/v6-gates-draft-2026-10-19.toml:144-148; scmd/eval/v5e_cli.py:1338-1340 -/
def s50Draw (K : ℕ) (steps : ℕ := 512) : Config (OutDim K) :=
  { campaignDraw K with steps := steps, maxTake := 1, earlyExit := true }

/-- The default is the frozen proof canvas `Ly`. -/
theorem s50Draw_steps (K : ℕ) : (s50Draw K).steps = Scmd.Geometry.ly := rfl

/-- The `l1seq` draw at its pinned 512 steps. -/
abbrev l1seqDraw (K : ℕ) : Config (OutDim K) := s50Draw K

/-- `l1seq` is settle-exact on the all-mask `Ly` canvas, and valid. -/
theorem s50Draw_settleExact (K : ℕ) : (s50Draw K).SettleExact Scmd.Geometry.ly := ⟨rfl, le_of_eq (s50Draw_steps K).symm⟩

theorem s50Draw_valid (K : ℕ) : (s50Draw K).valid true Scmd.Geometry.ly :=
  ⟨⟨by norm_num [s50Draw, campaignDraw, Scmd.Geometry.ly], by norm_num [s50Draw, campaignDraw], fun _ _ => rfl⟩,
    fun _ => s50Draw_settleExact K⟩

theorem campaignDraw_valid (K : ℕ) : (campaignDraw K).Valid :=
  ⟨by norm_num [campaignDraw], by norm_num [campaignDraw], fun h => by simp [campaignDraw] at h⟩

/-- At `T = 0` the draw is the argmax. -/
theorem pred_greedy (D : Denoiser L n) (cfg : Config n) (ν : Noise L) (c : Canvas L n) (i : Fin L)
    (h : cfg.temperature = 0) : pred D cfg ν c i = greedy D c i := by
  simp [pred, h]

/-- The configuration with the early exit switched on / off. -/
def Config.withExit (cfg : Config n) (b : Bool) : Config n := { cfg with earlyExit := b }

/-- The loop with the exit is either the loop without it, or the pad-fill of a `done` canvas on its trajectory —
whose committed positions the exit-free loop keeps. -/
theorem go_exit_cases (D : Denoiser L n) (cfg : Config n) (noise : ℕ → Noise L) (n0 : ℕ) :
    ∀ (fuel k : ℕ) (c : Canvas L n),
      go D (cfg.withExit true) noise n0 fuel k c = go D (cfg.withExit false) noise n0 fuel k c ∨
      ∃ c', done cfg c' ∧ go D (cfg.withExit true) noise n0 fuel k c = fillPad cfg c' ∧
        ∀ i a, c' i = some a → go D (cfg.withExit false) noise n0 fuel k c i = some a := by
  intro fuel
  induction fuel with
  | zero => intro k c; left; rfl
  | succ fuel ih =>
    intro k c
    have hs : stepCanvas D (cfg.withExit true) (noise k) n0 k c =
        stepCanvas D (cfg.withExit false) (noise k) n0 k c := rfl
    by_cases hall : ∀ i, c i ≠ none
    · left; simp only [go, ite_eq_left hall]
    · by_cases hd : done cfg (stepCanvas D (cfg.withExit false) (noise k) n0 k c)
      · right
        refine ⟨stepCanvas D (cfg.withExit false) (noise k) n0 k c, hd, ?_, ?_⟩
        · simp only [go, ite_eq_right hall]
          rw [ite_eq_left ⟨rfl, by rw [hs]; exact hd⟩, hs]; rfl
        · intro i a h
          simp only [go, ite_eq_right hall]
          rw [ite_eq_right (by simp [Config.withExit])]
          exact go_keeps D _ noise n0 fuel (k + 1) h
      · have e1 : go D (cfg.withExit true) noise n0 (fuel + 1) k c =
            go D (cfg.withExit true) noise n0 fuel (k + 1) (stepCanvas D (cfg.withExit false) (noise k) n0 k c) := by
          simp only [go, ite_eq_right hall]
          rw [ite_eq_right (by rw [hs]; exact fun h => hd h.2), hs]
        have e0 : go D (cfg.withExit false) noise n0 (fuel + 1) k c =
            go D (cfg.withExit false) noise n0 fuel (k + 1) (stepCanvas D (cfg.withExit false) (noise k) n0 k c) := by
          simp only [go, ite_eq_right hall]
          rw [ite_eq_right (by simp [Config.withExit])]
        rw [e1, e0]
        exact ih (k + 1) _

/-- The early exit is EXACT (`SamplerConfig.early_exit`'s claim, X-064), one row: the draw with the exit agrees with
the draw without it at every position up to and including its first `<eos>` — which is all any decoder reads
(`decode2.py:85-149` cuts at the first `<eos>`). Not represented: the batch exits only when EVERY row is done
(`done.all()`), and the generator's burned draws (`sample.py:1025-1035`) — here each step's noise is indexed by the
step, so nothing needs burning. -/
theorem earlyExit_exact (D : Denoiser L n) (cfg : Config n) (noise : ℕ → Noise L) (c0 : Canvas L n) (i : Fin L)
    (hpre : ∀ j, j < i → sample D (cfg.withExit true) noise c0 j ≠ cfg.eosId) :
    sample D (cfg.withExit true) noise c0 i = sample D (cfg.withExit false) noise c0 i := by
  have hst : (cfg.withExit true).steps = (cfg.withExit false).steps := rfl
  unfold sample at hpre ⊢
  rw [hst] at hpre ⊢
  rcases go_exit_cases D cfg noise (remaining c0) (cfg.withExit false).steps 1 c0 with heq | ⟨c', ⟨e, he, hlt⟩, h1, h0⟩
  · rw [heq]
  · rw [h1] at hpre ⊢
    cases hc : c' i with
    | some a =>
      have := h0 i a hc
      simp [fillArgmax, fillPad, hc, this]
    | none =>
      exfalso
      have hei : e < i := by
        rcases lt_trichotomy e i with h | h | h
        · exact h
        · subst h; rw [he] at hc; cases hc
        · exact absurd hc (hlt i h)
      exact hpre e hei (by simp [fillArgmax, fillPad, he])

/-! ## The `ArSampler` — A5's left-to-right decoding

`scmd/model/sample.py:1120-1310` (`ArSampler.sample`), one row, as `v5e-draw --sampler ar` builds it
(`scmd/eval/v5e_cli.py:441-462`, `ar_sampler`): `bos_id = PROOF_ID`, `eos_id = EOS_ID`, `early_exit = True`,
`compact = False`, the run's `--temperature`, every other knob `ArSampler`'s default (`honour_pad_argmax = True`,
`pad_draw_policy = "commit"`, `top_p = None`, `top_k = 0`, `pad_logit_bias = 0`).

The loop, per position `i = 0 … L−1` (`sample.py:1238-1302`):

1. the decoder input is `[<proof>, y_0, …, y_{L−2}]` (`y_in = cat([bos, y[:, :-1]])`), with every `y_j`, `j ≥ i`,
   still the initial `<pad>`; the logits at `i` (a causal decoder reads only `[0, i]` of it);
2. `greedy = argmax logits` (first maximiser on the support; the head's `−∞` writes are the support);
3. at `T ≤ 0` the commit is `greedy`; at `T > 0` a categorical draw from `softmax(logits / T)` by inverse CDF from a
   GIVEN uniform (`_categorical`; distribution, not bit stream — as for the confidence sampler);
4. R10 on this arm (`honour_pad_argmax`): where `greedy = <pad>`, the commit is `<pad>`;
5. `y_i = <pad>` once the row is `done` (absorbing), else the commit; `done ← done ∨ y_i = <eos>`.

The EARLY EXIT is exact (`sample.py:1172-1194`): once every row is done every later position is `<pad>` in the full
loop and already `<pad>` in `y`; so the model runs the full loop, and `arSample_pad_after_eos` proves the absorbing
half one row at a time. The generator's burned draws keep a target's later batches identical; here each position's
uniform is indexed by the draw and the position, so nothing needs burning. Not formalised (default/off in every
`v5e-draw`): `compact`, `top_k`/`top_p`, `pad_logit_bias`, `pad_draw_policy = "greedy"`, the trace counters. -/

/-- A causal decoder as the AR sampler reads it: the logits at position `i` of the decoder INPUT `x`, and the head's
finite support at `i`. -/
structure ArDenoiser (L n : ℕ) where
  logits : (Fin L → Fin n) → Fin L → Vec n
  support : Fin L → Fin n → Bool

/-- `ArSampler`'s knobs as `v5e-draw` builds it. src: scmd/model/sample.py:1133-1194, scmd/eval/v5e_cli.py:441-462 -/
structure ArConfig (n : ℕ) where
  temperature : ℝ
  bosId : Fin n
  padId : Fin n
  eosId : Fin n
  honourPadArgmax : Bool := true

section Ar

variable (D : ArDenoiser L n) (cfg : ArConfig n)

/-- Teacher-forced shift of the canvas: position `j` reads `[<proof>, y_0, …, y_{L−2}]`. src: scmd/model/sample.py:1239-1240 -/
def arShift (y : Fin L → Fin n) : Fin L → Fin n := fun j =>
  if h : j.val = 0 then cfg.bosId else y ⟨j.val - 1, by omega⟩

/-- The argmax at `i` on the canvas `y`. src: scmd/model/sample.py:1260 -/
def arGreedy (y : Fin L → Fin n) (i : Fin L) : Fin n :=
  argmaxFirst (softmaxOn (D.support i) (D.logits (arShift cfg y) i))

/-- The commit at `i` before the `done` rule: the argmax at `T ≤ 0`, the tempered draw from `u` at `T > 0`, and
`<pad>` wherever the argmax is `<pad>` (R10). src: scmd/model/sample.py:1260-1283 -/
def arNext (u : ℝ) (y : Fin L → Fin n) (i : Fin L) : Fin n :=
  let g := arGreedy D cfg y i
  let d := if 0 < cfg.temperature then
      catSample (softmaxOn (D.support i) (fun a => D.logits (arShift cfg y) i a / cfg.temperature)) u
    else g
  if cfg.honourPadArgmax = true ∧ g = cfg.padId then cfg.padId else d

/-- One position of the loop: commit (`<pad>` once `done`), then update `done`. src: scmd/model/sample.py:1288-1302 -/
def arStep (u : Fin L → ℝ) (st : (Fin L → Fin n) × Bool) (i : Fin L) : (Fin L → Fin n) × Bool :=
  let yi := if st.2 then cfg.padId else arNext D cfg (u i) st.1 i
  (Function.update st.1 i yi, st.2 || decide (yi = cfg.eosId))

/-- The state after the positions `< k`, from the all-`<pad>` canvas (`y = full(pad)`, `done = False`). -/
def arGo (u : Fin L → ℝ) : ℕ → (Fin L → Fin n) × Bool
  | 0 => (fun _ => cfg.padId, false)
  | k + 1 => if h : k < L then arStep D cfg u (arGo u k) ⟨k, h⟩ else arGo u k

/-- **The AR draw of one row**: `y` after all `L` positions. `u i` is position `i`'s uniform. -/
def arSample (u : Fin L → ℝ) : Fin L → Fin n := (arGo D cfg u L).1

/-- At `T ≤ 0` the AR draw reads no randomness. -/
theorem arSample_greedy_indep (hT : cfg.temperature ≤ 0) (u u' : Fin L → ℝ) :
    arSample D cfg u = arSample D cfg u' := by
  have hs : ∀ k, arGo D cfg u k = arGo D cfg u' k := by
    intro k
    induction k with
    | zero => rfl
    | succ k ih =>
      simp only [arGo]
      split
      · rw [ih]
        simp only [arStep, arNext, not_lt.mpr hT, ↓reduceIte]
      · exact ih
  exact congrArg Prod.fst (hs L)

/-- Positions not yet reached are `<pad>`. -/
theorem arGo_future (u : Fin L → ℝ) : ∀ k (j : Fin L), k ≤ j.val → (arGo D cfg u k).1 j = cfg.padId := by
  intro k
  induction k with
  | zero => intro j _; rfl
  | succ k ih =>
    intro j hj
    simp only [arGo]
    split
    · rename_i h
      simp only [arStep]
      rw [Function.update_of_ne (fun e => by rw [e] at hj; simp at hj)]
      exact ih j (by omega)
    · exact ih j (by omega)

/-- Positions already reached never change. -/
theorem arGo_stable (u : Fin L → ℝ) (j : Fin L) : ∀ k, j.val < k → (arGo D cfg u (k + 1)).1 j = (arGo D cfg u k).1 j := by
  intro k hk
  simp only [arGo]
  split
  · simp only [arStep]
    exact Function.update_of_ne (fun e => by rw [e] at hk; simp at hk) _ _
  · rfl

theorem arGo_stable_le (u : Fin L → ℝ) (j : Fin L) (k : ℕ) (hk : j.val < k) :
    ∀ m, (arGo D cfg u (k + m)).1 j = (arGo D cfg u k).1 j := by
  intro m
  induction m with
  | zero => rfl
  | succ m ih => rw [← Nat.add_assoc, arGo_stable D cfg u j _ (by omega), ih]

/-- `done` is absorbing. -/
theorem arGo_done_mono (u : Fin L → ℝ) (k : ℕ) (h : (arGo D cfg u k).2 = true) : ∀ m, (arGo D cfg u (k + m)).2 = true := by
  intro m
  induction m with
  | zero => exact h
  | succ m ih =>
    rw [← Nat.add_assoc]
    simp only [arGo]
    split
    · simp only [arStep, ih, Bool.true_or]
    · exact ih

/-- The final value at `j` is the one written at `j`. -/
theorem arSample_eq (u : Fin L → ℝ) (j : Fin L) : arSample D cfg u j = (arGo D cfg u (j.val + 1)).1 j := by
  unfold arSample
  have h := arGo_stable_le D cfg u j (j.val + 1) (by omega) (L - (j.val + 1))
  rw [show j.val + 1 + (L - (j.val + 1)) = L by omega] at h
  exact h

/-- **The absorbing `<eos>`** (what makes the early exit exact): after a committed `<eos>`, every later position of
the row is `<pad>`. src: scmd/model/sample.py:1288-1302 (`y[:, i] = where(done, pad, nxt)`) -/
theorem arSample_pad_after_eos (u : Fin L → ℝ) (i j : Fin L) (hij : i < j) (he : arSample D cfg u i = cfg.eosId) :
    arSample D cfg u j = cfg.padId := by
  have hdone : (arGo D cfg u (i.val + 1)).2 = true := by
    rw [arSample_eq] at he
    revert he
    simp only [arGo, i.isLt, ↓reduceDIte, arStep, Function.update_self]
    intro he
    simp [he]
  have hd := arGo_done_mono D cfg u (i.val + 1) hdone (j.val - (i.val + 1))
  rw [show i.val + 1 + (j.val - (i.val + 1)) = j.val by have : i.val < j.val := hij; omega] at hd
  rw [arSample_eq]
  simp only [arGo, j.isLt, ↓reduceDIte, arStep, hd, ↓reduceIte, Function.update_self]

end Ar

/-- `<proof>` (`PROOF_ID`, `ArSampler.bos_id`'s default) in the joint space. -/
def proofOut (K : ℕ) : Fin (OutDim K) := ⟨Scmd.Geometry.proofId, by
  unfold OutDim Scmd.Geometry.vOut Scmd.Geometry.vTok Scmd.Geometry.proofId; omega⟩

/-- `v5e-draw --sampler ar`'s sampler at `K` slots and temperature `T`. src: scmd/eval/v5e_cli.py:441-462 -/
def arDraw (K : ℕ) (T : ℝ) : ArConfig (OutDim K) :=
  { temperature := T, bosId := proofOut K, padId := padOut K, eosId := eosOut K }

end ScmdReal.Sampler
