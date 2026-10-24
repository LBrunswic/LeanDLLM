import Scmd.Verify
/-!
# Score — verdicts, Codex's pass@k as an exact fraction, and the S50 draft decision rule

What the scorer does with the verifier's answers, stated over exact naturals and core `Rat` (no Mathlib, no
`import Lean`; everything here is computable and `#eval`-able). The scorer itself, `v5e-score`, is an External:
`Scmd/Score/External.lean` states it, with this file's computation as its model's prediction.

* the seven verifier verdicts, of which exactly one — `accepted` — is a success;
* per-target counts `(n, c)` from a target's verdicts in draw order;
* Codex's unbiased estimator `pass@k = 1 − C(n−c, k) / C(n, k)`, returned as a fraction `num / den` with
  `den = C(n, k)` and `num = C(n, k) − C(n−c, k)`, and REFUSED (`none`) unless `n > k` — the project's variance rule
  `[S14].n_gt_k_enforced`, not Codex's (Codex asks `n ≥ k`; see `scmd/eval/passk.py`'s docstring);
* the report ks `{1, 32, 128}` and the headline `k = 32`;
* the S50 draft rule (`doc/v6-gates-draft-2026-10-19.toml`, UNSIGNED, provisional id) as data, Holm's step-down
  adjustment, the two-sided bootstrap p-value read off given resampled means, and a `Bool` decision.

Idealisations (the scorer computes in float64; this file computes exactly):
* `pass_at_k` evaluates Figure 3's term-by-term product in floats; `passAtK?` is the exact binomial ratio, which is
  `pass_at_k_exact`. Their agreement is `figure3_eq_exact_Claim` (closed, `Scmd.Score.Proofs.figure3_eq_exact_holds`).
* The bootstrap's resampled means come from numpy's PCG64 (`default_rng(decision_seed)`): `pTwoSided` takes them as
  an argument. The scorer External (`Scmd/Score/External.lean`) computes them from the External's own index
  stream (`Boot`, a model parameter, never re-derived here) over the exact paired gains. `numpy.quantile`'s default
  (`linear`) interpolation is `quantileQ`, over exact rationals at the exact quantile `(1 ∓ ci)/2` (numpy evaluates
  `(1.0 - 0.95) / 2.0 = 0.025000000000000022` in float64): it decides only under `holm = false`.
* `round(x, 6)` is `round6` over exact rationals (half to even on the exact quotient); the ONE definition, which
  `Scmd.Pressures` and `Scmd.Score.External` both read.

Sources: `scmd/eval/passk.py` (commit `47b70ba`), `scmd/eval/v5e_score.py`, `scmd/lean/v5e_verify.py`,
`doc/v6-gates-draft-2026-10-19.toml` `[S50]`.
-/

namespace Scmd.Score

/-! ## Verdicts — one type, the verifier's (`scmd/lean/v5e_verify.py:106-118`) -/

/-- The verifier's verdict on one draw: the SAME type as `Scmd.Verify.Verdict`, so pass@k is computed over exactly
what the verifier External's observable reads back (`Scmd.Verify.Observable`, a `verdicts.jsonl` line).
src: scmd/lean/v5e_verify.py:106-118 (`V_*`, `VERDICTS`) -/
abbrev Verdict := Scmd.Verify.Verdict

/-- The verdict's string as `verdicts.jsonl` carries it: `Verify.Verdict.name`.
src: scmd/lean/v5e_verify.py:106-118 -/
def Verdict.tag (v : Verdict) : String := Scmd.Verify.Verdict.name v

/-- Parse a verdict string; anything else is `none`: `Verify.Verdict.ofName?`.
src: scmd/lean/v5e_verify.py:117-118 (`VERDICTS`) -/
def Verdict.ofTag? (s : String) : Option Verdict := Scmd.Verify.Verdict.ofName? s

theorem Verdict.ofTag?_tag (v : Verdict) : Verdict.ofTag? v.tag = some v := Scmd.Verify.Verdict.ofName_name v

/-- The correspondence with the verifier's spelling is the identity. -/
theorem Verdict.tag_eq_name (v : Verdict) : v.tag = Scmd.Verify.Verdict.name v := rfl
theorem Verdict.ofTag?_eq_ofName? (s : String) : Verdict.ofTag? s = Scmd.Verify.Verdict.ofName? s := rfl

/-- A draw counts toward `c` iff its verdict is `accepted` (`Job.nc`: `sum(1 for x in v if x == ACCEPTED)`).
`accepted` itself means: the row check returned `exact` or `alpha` AND the axiom audit found only the standard axioms
(`v5e_verify.py:81-83`); that conjunction is the verifier's, upstream of this file.
src: scmd/eval/v5e_score.py:88-90 -/
def Verdict.success (v : Verdict) : Bool := v == .accepted

theorem Verdict.success_iff (v : Verdict) : v.success = true ↔ v = .accepted := by
  cases v <;> decide

/-- Scoring's success is the verifier's credit (`Verify.Verdict.credited`). -/
theorem Verdict.success_eq_credited (v : Verdict) : v.success = Scmd.Verify.Verdict.credited v := rfl

/-- `unverified` and `decode_error` are failures, never dropped: they count in `n` and not in `c`. -/
theorem Verdict.unverified_not_success : Verdict.success .unverified = false := rfl
theorem Verdict.decodeError_not_success : Verdict.success .decodeError = false := rfl

/-- A target's `(n, c)`: draws, and accepted draws.
src: scmd/eval/v5e_score.py:88-90 (`Job.nc`) -/
def counts (vs : List Verdict) : Nat × Nat := (vs.length, vs.countP Verdict.success)

theorem counts_c_le_n (vs : List Verdict) : (counts vs).2 ≤ (counts vs).1 := List.countP_le_length

/-! ## Binomial coefficients — computable, by Pascal rows

Core Lean has no `Nat.choose`. `pascalRow n` is row `n` of Pascal's triangle, built once per row, so
`choose 160 32` evaluates in `O(n²)` rather than Pascal recursion's exponential time. -/

/-- Row `n` of Pascal's triangle, length `n + 1`. -/
def pascalRow : Nat → List Nat
  | 0 => [1]
  | n + 1 =>
    let r := pascalRow n
    List.ofFn (fun i : Fin (n + 2) => (if i.val = 0 then 0 else r.getD (i.val - 1) 0) + r.getD i.val 0)

/-- `C(n, k)`; `0` when `k > n` (Python's `math.comb`). -/
def choose (n k : Nat) : Nat := (pascalRow n).getD k 0

theorem length_pascalRow (n : Nat) : (pascalRow n).length = n + 1 := by
  cases n with
  | zero => rfl
  | succ n => simp [pascalRow]

theorem choose_eq_zero_of_lt {n k : Nat} (h : n < k) : choose n k = 0 := by
  unfold choose
  have : (pascalRow n).length ≤ k := by rw [length_pascalRow]; omega
  simp [List.getD_eq_getElem?_getD, List.getElem?_eq_none this]

theorem choose_zero_right (n : Nat) : choose n 0 = 1 := by
  induction n with
  | zero => rfl
  | succ n ih =>
    unfold choose at ih ⊢
    simp [pascalRow, List.getD_eq_getElem?_getD] at ih ⊢
    exact ih

theorem choose_zero_succ (k : Nat) : choose 0 (k + 1) = 0 := choose_eq_zero_of_lt (by omega)

theorem choose_succ_succ (n k : Nat) : choose (n + 1) (k + 1) = choose n k + choose n (k + 1) := by
  by_cases hk : k + 1 < n + 2
  · show (pascalRow (n + 1)).getD (k + 1) 0 = (pascalRow n).getD k 0 + (pascalRow n).getD (k + 1) 0
    simp only [pascalRow, List.getD_eq_getElem?_getD, List.getElem?_ofFn, hk, dite_true,
      Option.getD_some]
    simp
  · rw [choose_eq_zero_of_lt (by omega), choose_eq_zero_of_lt (by omega), choose_eq_zero_of_lt (by omega)]

theorem choose_le_succ (n k : Nat) : choose n k ≤ choose (n + 1) k := by
  cases k with
  | zero => simp [choose_zero_right]
  | succ k => rw [choose_succ_succ]; omega

/-- `C(·, k)` is monotone in its first argument. -/
theorem choose_mono {m n : Nat} (k : Nat) (h : m ≤ n) : choose m k ≤ choose n k := by
  induction n with
  | zero => have : m = 0 := by omega
            subst this; exact Nat.le_refl _
  | succ n ih =>
    by_cases hm : m ≤ n
    · exact Nat.le_trans (ih hm) (choose_le_succ n k)
    · have : m = n + 1 := by omega
      subst this; exact Nat.le_refl _

theorem choose_pos {n k : Nat} (h : k ≤ n) : 0 < choose n k := by
  induction n generalizing k with
  | zero => have : k = 0 := by omega
            subst this; rw [choose_zero_right]; decide
  | succ n ih =>
    cases k with
    | zero => rw [choose_zero_right]; decide
    | succ k => rw [choose_succ_succ]; have := ih (k := k) (by omega); omega

example : choose 5 2 = 10 := by decide
example : choose 10 0 = 1 := by decide

/-! ## pass@k — `scmd/eval/passk.py` -/

/-- An exact non-negative fraction `num / den`. -/
structure Frac where
  num : Nat
  den : Nat
  deriving Repr, DecidableEq

/-- The fraction as a core rational. -/
def Frac.toRat (f : Frac) : Rat := (f.num : Rat) / (f.den : Rat)

/-- Codex's unbiased estimator `1 − C(n−c, k)/C(n, k)` as `(C(n,k) − C(n−c,k)) / C(n,k)`, or `none` when the call
would RAISE: `k ≥ 1`, `0 ≤ c ≤ n`, and `n > k` (the project's variance rule; `n ≥ 1` follows).
src: scmd/eval/passk.py:122-148,180-191 (`_validate`, `_require_n_gt_k`, `pass_at_k_exact`) -/
def passAtK? (n c k : Nat) : Option Frac :=
  if 1 ≤ k ∧ c ≤ n ∧ k < n then some ⟨choose n k - choose (n - c) k, choose n k⟩ else none

/-- `n ≤ k` is refused — never an `n = k` indicator dressed as the estimator. -/
theorem passAtK?_refuses {n c k : Nat} (h : n ≤ k) : passAtK? n c k = none := by
  unfold passAtK?; rw [ite_eq_right (by omega)]

/-- pass@k ∈ [0, 1]: `num ≤ den`, and `den > 0`. -/
theorem passAtK?_mem_unit {n c k : Nat} {f : Frac} (h : passAtK? n c k = some f) :
    f.num ≤ f.den ∧ 0 < f.den := by
  unfold passAtK? at h
  split at h
  · rename_i hc
    cases h
    exact ⟨Nat.sub_le _ _, choose_pos (by omega)⟩
  · cases h

/-- pass@k is monotone in `c`: one more accepted draw never lowers it (same denominator, larger numerator). -/
theorem passAtK?_mono_c {n c c' k : Nat} {f f' : Frac} (hc : c ≤ c')
    (h : passAtK? n c k = some f) (h' : passAtK? n c' k = some f') :
    f.den = f'.den ∧ f.num ≤ f'.num := by
  unfold passAtK? at h h'
  split at h <;> split at h' <;> try cases h <;> try cases h'
  all_goals first
    | exact ⟨rfl, Nat.sub_le_sub_left (choose_mono k (by omega)) _⟩
    | (cases h) | (cases h')

/-- Defined exactly when the call does not raise. -/
theorem passAtK?_isSome {n c k : Nat} (hk : 1 ≤ k) (hc : c ≤ n) (hn : k < n) :
    (passAtK? n c k).isSome = true := by
  unfold passAtK?; rw [ite_eq_left ⟨hk, hc, hn⟩]; rfl

/-- No accepted draw: pass@k is `0`. -/
theorem passAtK?_zero {n k : Nat} {f : Frac} (h : passAtK? n 0 k = some f) : f.num = 0 := by
  unfold passAtK? at h
  split at h
  · cases h; simp
  · cases h

/-- Fewer than `k` failures: every `k`-subset holds a success and pass@k is `1` — Figure 3's `if n - c < k: return
1.0` arriving from the definition. -/
theorem passAtK?_one {n c k : Nat} {f : Frac} (hlt : n - c < k) (h : passAtK? n c k = some f) :
    f.num = f.den := by
  unfold passAtK? at h
  split at h
  · cases h; simp [choose_eq_zero_of_lt hlt]
  · cases h

/-- Figure 3's product, evaluated exactly: `1 − ∏_{i = n−c+1}^{n} (1 − k/i)`, and `1` when `n − c < k`.
src: scmd/eval/passk.py:151-168 (`_figure3`) -/
def figure3 (n c k : Nat) : Rat :=
  if n - c < k then 1
  else 1 - ((List.range c).map (fun j => 1 - (k : Rat) / ((n - c + 1 + j : Nat) : Rat))).foldl (· * ·) 1

/-- **Closed** (#24, `Scmd.Score.Proofs.figure3_eq_exact_holds`, via Mathlib's `Nat.choose`): Figure 3's product
equals the binomial ratio wherever the estimator is defined (the algebraic identity
`C(n−c,k)/C(n,k) = ∏_{i=n−c+1}^{n} (1 − k/i)`; `test_eval_passk.py` also checks it numerically). -/
def figure3_eq_exact_Claim : Prop :=
  ∀ n c k : Nat, ∀ f : Frac, passAtK? n c k = some f → f.toRat = figure3 n c k

/-- The ks every v5e/v6 report carries. src: scmd/eval/v5e_score.py:44 (`REPORT_KS`) -/
def reportKs : List Nat := [1, 32, 128]
/-- @mirror scmd.eval.v5e_score.K_HEADLINE -/
def kHeadline : Nat := 32

/-- One target's pass@k from its verdicts. -/
def passOfVerdicts? (vs : List Verdict) (k : Nat) : Option Frac := passAtK? (counts vs).1 (counts vs).2 k

/-- `key ↦ pass@k` over the targets; `none` if ANY target is refused (`pass_table` raises through `pass_at_k`).
src: scmd/eval/v5e_score.py:143-149 (`pass_table`) -/
def passTable? (ts : List (String × List Verdict)) (k : Nat) : Option (List (String × Frac)) :=
  ts.mapM (fun t => (passOfVerdicts? t.2 k).map (fun f => (t.1, f)))

/-- The benchmark pass@k: the mean over problems of each problem's own estimate (Eq. (1)'s outer `E`); `none` over
zero problems or if any is refused.
src: scmd/eval/passk.py:202-213 (`mean_pass_at_k`) -/
def meanPassAtK? (samples : List (Nat × Nat)) (k : Nat) : Option Rat :=
  match samples.mapM (fun s => passAtK? s.1 s.2 k) with
  | none => none
  | some [] => none
  | some fs => some ((fs.map Frac.toRat).foldl (· + ·) 0 / (fs.length : Rat))

example : passAtK? 64 0 32 = some ⟨0, choose 64 32⟩ := by
  unfold passAtK?; rw [ite_eq_left (by decide)]; simp
example : passAtK? 32 5 32 = none := passAtK?_refuses (by decide)

/-! ## Python's `round(·, 6)` and `numpy.quantile` — over exact rationals -/

/-- `round(a / n, 6)` as Python computes it, over exact rationals: the quotient `a·10⁶ / n` rounded half to even,
then divided by `10⁶`; `0` over `n = 0` (never reached: every caller refuses `n = 0` first). Python rounds the
float64 `a / n`; the two agree except at an exact tie whose reduced denominator has a factor 5 (not representable
in binary, so the float lies on one side of the tie): an idealisation, stated. src: scmd/eval/v5e_score.py:529 -/
def round6 (a n : Nat) : Rat :=
  let num := a * 1000000
  let q := num / n
  let r := num % n
  let q' := if 2 * r > n then q + 1 else if 2 * r < n then q else (if q % 2 = 0 then q else q + 1)
  (q' : Rat) / 1000000

/-- `a / n` rounded to 6 decimals, and `none` over nothing (an empty control is absent, never a pass). -/
def ratio6 (a n : Nat) : Option Rat := if n = 0 then none else some (round6 a n)

/-- The rounding matters at the bar: 9,899,995 of 10,000,000 (0.9899995) rounds to 0.99. -/
theorem round6_at_bar : round6 9899995 10000000 = 99 / 100 ∧ ((9899995 : Rat) / 10000000) < 99 / 100 := by
  decide +kernel

/-- `numpy.quantile(xs, q)` with the default `linear` method: sort, take the virtual index `q·(n − 1)`, and
interpolate between the two order statistics around it. `0` over no values (numpy raises; never reached: the
bootstrap has `decision_resamples ≥ 1` rows). src: scmd/eval/v5e_score.py:175-177 (`ci_of`) -/
def quantileQ (xs : List Rat) (q : Rat) : Rat :=
  let s := xs.mergeSort (fun a b => decide (a ≤ b))
  if s.isEmpty then 0
  else
    let idx := q * ((s.length - 1 : Nat) : Rat)
    let lo := idx.floor.toNat
    let fr := idx - (lo : Rat)
    let a := s.getD lo 0
    let b := s.getD (lo + 1) a
    a + fr * (b - a)

/-- `ci_of`: the percentile interval `[quantile((1 − ci)/2), quantile((1 + ci)/2)]` of the resampled statistics.
src: scmd/eval/v5e_score.py:175-177 -/
def ciOf (stats : List Rat) (ci : Rat) : Rat × Rat := (quantileQ stats ((1 - ci) / 2), quantileQ stats ((1 + ci) / 2))

/-! ## The S50 draft rule — `doc/v6-gates-draft-2026-10-19.toml` `[S50]` (UNSIGNED, provisional id) -/

/-- The thresholds the rule reads. -/
structure S50Thresholds where
  drawsPerTarget : Nat
  drawsMin : Nat
  drawsMinPass128 : Nat
  unverifiedFracMax : Rat
  verdictConflictsMax : Nat
  goldAcceptFracMin : Rat
  corruptAcceptedMax : Nat
  minAbsGain : Rat
  decisionCi : Rat
  decisionResamples : Nat
  decisionSeed : Nat
  holm : Bool
  bridgeTolerance : Rat
  /-- the epoch-16 stop clause's bound (a review trigger; its row fails below it). src:
  doc/v6-gates-draft-2026-10-19.toml:154 -/
  pointerEmissionRatioEpoch16Min : Rat := 1 / 2
  /-- `verify_citations` (S50 #20, WP-O): the accept rule the stanza pre-registers — `some "on"` on the draft; `none`
  on every pre-S50 stanza (no accept-rule row, nothing refused). src: doc/v6-gates-draft-2026-10-19.toml:233 [wp-o]
  (`verify_citations = "on"`), scmd/eval/v5e_score.py:707 [wp-o] (`ACCEPT_RULE_KEY`) — both on branch `v6/wp-o-s50pkg`,
  see commit on v6/wp-o-s50pkg -/
  verifyCitations : Option String := none
  deriving Repr, DecidableEq

/-- The draft block's values.
src: doc/v6-gates-draft-2026-10-19.toml:121-171 (`[S50.thresholds]`) -/
def s50Draft : S50Thresholds :=
  { drawsPerTarget := 160, drawsMin := 33, drawsMinPass128 := 129, unverifiedFracMax := 1 / 100,
    verdictConflictsMax := 0, goldAcceptFracMin := 99 / 100, corruptAcceptedMax := 0, minAbsGain := 2 / 100,
    decisionCi := 95 / 100, decisionResamples := 10000, decisionSeed := 20261004, holm := true,
    bridgeTolerance := 2 / 100, verifyCitations := some "on" }

/-- `alpha = 1 − decision_ci`. src: scmd/eval/v5e_score.py:330 -/
def S50Thresholds.alpha (θ : S50Thresholds) : Rat := 1 - θ.decisionCi

/-- `draws_min = k_headline + 1`: the smallest count the estimator accepts at `k = 32` (and `129 = 128 + 1`). -/
theorem s50Draft_drawsMin : s50Draft.drawsMin = kHeadline + 1 ∧ s50Draft.drawsMinPass128 = 128 + 1 := by decide

/-- The validity measurements of one arm on one slice (the "AN ARM IS UNREAD" list). A control that is absent is
`none`, and an absent control fails.
src: doc/v6-gates-draft-2026-10-19.toml:89-104; scmd/eval/v5e_score.py:583-689 (the `valid[...]` rows) -/
structure Validity where
  runComplete : Bool
  drawsOneCardInHosts : Bool
  populationShaOk : Bool
  /-- fewest draws any scored complement target carries in any headline job -/
  minDraws : Nat
  unverifiedFrac : Rat
  verdictConflicts : Nat
  r9InBand : Bool
  goldAcceptFrac : Option Rat
  corruptAccepted : Option Nat
  /-- the arm is A4's tree view: it additionally needs its own tree gold control -/
  isTree : Bool
  treeGoldAcceptFrac : Option Rat
  deriving Repr

/-- A control bound met; an absent control is a failure. -/
def fracAtLeast (lo : Rat) : Option Rat → Bool
  | some x => decide (lo ≤ x)
  | none => false

def countAtMost (hi : Nat) : Option Nat → Bool
  | some x => decide (x ≤ hi)
  | none => false

/-- Every validity row passes. -/
def Validity.ok (θ : S50Thresholds) (v : Validity) : Bool :=
  v.runComplete && v.drawsOneCardInHosts && v.populationShaOk && decide (θ.drawsMin ≤ v.minDraws)
    && decide (v.unverifiedFrac ≤ θ.unverifiedFracMax) && decide (v.verdictConflicts ≤ θ.verdictConflictsMax)
    && v.r9InBand && fracAtLeast θ.goldAcceptFracMin v.goldAcceptFrac
    && countAtMost θ.corruptAcceptedMax v.corruptAccepted
    && (!v.isTree || fracAtLeast θ.goldAcceptFracMin v.treeGoldAcceptFrac)

/-- The bridge (R10, AS BUILT): `|mean paired pass@32 difference| ≤ bridge_tolerance` decides; `none` is a refused
reference (different sampler or draw count) and fails. The interval is reported only.
src: doc/v6-gates-draft-2026-10-19.toml:106-111,169-171; scmd/eval/v5e_score.py:731-774 -/
def bridgePasses (θ : S50Thresholds) : Option Rat → Bool
  | some d => decide (Rat.abs d ≤ θ.bridgeTolerance)
  | none => false

/-- The two-sided bootstrap p of "gain = 0" from the resampled means: the fraction on the other side of `0` from the
observed mean (`≤ 0` for a positive mean, `≥ 0` for a negative), doubled, clamped to `[0, 1]`; `1` at a zero mean.
Over zero resamples it is `1` (numpy would give `nan`; `decision_resamples = 10000`).
src: scmd/eval/v5e_score.py:180-190 (`p_two_sided`) -/
def pTwoSided (stats : List Rat) (meanGain : Rat) : Rat :=
  if meanGain = 0 ∨ stats.length = 0 then 1
  else
    let other : Nat := if 0 < meanGain then stats.countP (fun s => decide (s ≤ 0))
                       else stats.countP (fun s => decide (0 ≤ s))
    let p := 2 * (other : Rat) / (stats.length : Rat)
    if 1 < p then 1 else if p < 0 then 0 else p

/-- Holm's step-down over the family: sort ascending by `(p, key)`; the `i`-th (1-based) gets
`running = max(running, min(1, (m − i + 1)·p))`.
src: scmd/eval/v5e_score.py:193-208 (`holm_adjust`) -/
def holmAdjust (ps : List (String × Rat)) : List (String × Rat) :=
  let sorted := ps.mergeSort (fun a b => decide (a.2 < b.2) || (decide (a.2 = b.2) && decide (a.1 ≤ b.1)))
  let m := sorted.length
  let rec go : List (String × Rat) → Nat → Rat → List (String × Rat)
    | [], _, _ => []
    | (k, p) :: rest, i, running =>
      let q := (((m - i + 1 : Nat) : Rat) * p)
      let r := if running < (if 1 < q then 1 else q) then (if 1 < q then 1 else q) else running
      (k, r) :: go rest (i + 1) r
  go sorted 1 0

/-- The single-run verdict of one arm against a0.
src: scmd/eval/v5e_score.py:305 (`BETTER, WORSE, UNDECIDED`) -/
inductive Read
  | better | worse | undecided
  deriving Repr, DecidableEq

/-- `better` iff the (Holm-adjusted, under `holm`) p is below alpha AND `|mean gain| ≥ min_abs_gain` AND the mean is
positive; `worse` symmetrically; `undecided` otherwise. Under `holm = false` the caller passes, as `rejects`, whether
the interval excludes 0 — this function takes the rejection as a `Bool` so both rules share it.
src: scmd/eval/v5e_score.py:308-366 (`decide_single`; the verdict at 349-361) -/
def singleRead (θ : S50Thresholds) (rejects : Bool) (meanGain : Rat) : Read :=
  if rejects && decide (θ.minAbsGain ≤ Rat.abs meanGain) then
    if 0 < meanGain then .better else if meanGain < 0 then .worse else .undecided
  else .undecided

/-- The rejection under `holm = true`: adjusted `p < alpha`. -/
def holmRejects (θ : S50Thresholds) (pHolm : Rat) : Bool := decide (pHolm < θ.alpha)

/-- The arm's read: unread (`undecided`) unless every validity row passes and the bridge passes; then the single-run
rule. src: doc/v6-gates-draft-2026-10-19.toml:89-120 -/
def s50Read (θ : S50Thresholds) (v : Validity) (bridgeDiff : Option Rat) (pHolm meanGain : Rat) : Read :=
  if v.ok θ && bridgePasses θ bridgeDiff then singleRead θ (holmRejects θ pHolm) meanGain else .undecided

/-- The decision: is the arm `better` than a0? -/
def s50Better (θ : S50Thresholds) (v : Validity) (bridgeDiff : Option Rat) (pHolm meanGain : Rat) : Bool :=
  s50Read θ v bridgeDiff pHolm meanGain == .better

/-- A `better` read carries every one of its premises. -/
theorem s50Better_sound {θ : S50Thresholds} {v : Validity} {b : Option Rat} {p g : Rat}
    (h : s50Better θ v b p g = true) :
    v.ok θ = true ∧ bridgePasses θ b = true ∧ p < θ.alpha ∧ θ.minAbsGain ≤ Rat.abs g ∧ 0 < g := by
  unfold s50Better s50Read singleRead holmRejects at h
  by_cases h1 : (v.ok θ && bridgePasses θ b) = true
  · rw [ite_eq_left h1] at h
    by_cases h2 : (decide (p < θ.alpha) && decide (θ.minAbsGain ≤ Rat.abs g)) = true
    · rw [ite_eq_left h2] at h
      simp only [Bool.and_eq_true, decide_eq_true_eq] at h1 h2
      by_cases h3 : 0 < g
      · exact ⟨h1.1, h1.2, h2.1, h2.2, h3⟩
      · rw [ite_eq_right h3] at h; split at h <;> cases h
    · rw [ite_eq_right h2] at h; cases h
  · rw [ite_eq_right h1] at h; cases h

/-- An unread arm is never `better`, whatever its gain. -/
theorem s50Read_invalid {θ : S50Thresholds} {v : Validity} {b : Option Rat} {p g : Rat}
    (h : v.ok θ = false) : s50Read θ v b p g = .undecided := by
  unfold s50Read; simp [h]

/-- A gain below the floor is never decided, however small its p. -/
theorem singleRead_small_gain {θ : S50Thresholds} {r : Bool} {g : Rat} (h : Rat.abs g < θ.minAbsGain) :
    singleRead θ r g = .undecided := by
  unfold singleRead
  have : decide (θ.minAbsGain ≤ Rat.abs g) = false := by
    simp only [decide_eq_false_iff_not]; exact Rat.not_le.mpr h
  simp [this]

end Scmd.Score
