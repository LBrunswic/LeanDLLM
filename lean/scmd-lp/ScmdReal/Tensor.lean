import Mathlib.Analysis.SpecialFunctions.Exp
import Mathlib.Analysis.SpecialFunctions.Log.Basic
import Mathlib.Analysis.SpecialFunctions.Pow.Real
import Mathlib.MeasureTheory.Integral.IntervalIntegral.Basic
import Mathlib.Data.Matrix.Mul
import Mathlib.Logic.Equiv.Fin.Basic

/-!
# Tensor — the ℝ primitives the GPU actuator's model is written in

The maintainer's simplification (2026-10-24): the PyTorch core is modelled as **exact real arithmetic**, neglecting
floating-point error. Every operation below is the mathematical function torch approximates in fp32/bf16. Nothing
here is computable — that is the price of ℝ — so a GPU observation is compared with these values only in proofs,
never by `#eval` (see `ScmdReal/Gpu.lean`).

Shapes are carried in types: a vector is `Fin n → ℝ`, a weight a `Matrix (Fin m) (Fin n) ℝ`, a sequence of `L`
vectors `Fin L → Vec d`. A key mask is `Fin L → Bool`; masked positions are excluded by restricting a sum's
support, never by `-∞` (ℝ has none).

Sources: `scmd/model/layers.py` (attention, LayerNorm, FFN), `scmd/model/heads.py` (softmax over the joint space).
-/

noncomputable section

open Real

namespace ScmdReal

/-- A vector of `n` reals. -/
abbrev Vec (n : ℕ) := Fin n → ℝ
/-- A weight matrix `m × n`, applied as `W.mulVec x : Vec m` for `x : Vec n` (torch's `x @ W.T`, no bias). -/
abbrev Mat (m n : ℕ) := Matrix (Fin m) (Fin n) ℝ
/-- A sequence of `L` vectors of width `d`. -/
abbrev Seq (L d : ℕ) := Fin L → Vec d

/-- A linear map without bias — every Linear in the v6 model is `bias=False`. -/
def linear {m n : ℕ} (W : Mat m n) (x : Vec n) : Vec m := W.mulVec x

/-- The dot product. -/
def dot {n : ℕ} (x y : Vec n) : ℝ := ∑ i, x i * y i

/-! ## Softmax over a support -/

/-- `softmax` restricted to the positions where `S` holds; zero elsewhere. This is torch's
`softmax(masked_fill(x, ~S, -inf))` whenever `S` is nonempty. -/
def softmaxOn {n : ℕ} (S : Fin n → Bool) (x : Vec n) : Vec n :=
  fun i => if S i then exp (x i) / ∑ j, (if S j then exp (x j) else 0) else 0

/-- Plain softmax: every position is in the support. -/
def softmax {n : ℕ} (x : Vec n) : Vec n := softmaxOn (fun _ => true) x

/-- Cross-entropy of the target `y` under logits `x` restricted to `S`: `-log softmaxOn S x y`. -/
def crossEntropyOn {n : ℕ} (S : Fin n → Bool) (x : Vec n) (y : Fin n) : ℝ := -log (softmaxOn S x y)

/-- Binary cross-entropy with logits, `−[y log σ(s) + (1−y) log(1−σ(s))] = log(1 + eˢ) − y·s` (torch's
`binary_cross_entropy_with_logits`, mean taken by the caller). -/
def bceWithLogits (s y : ℝ) : ℝ := Real.log (1 + exp s) - y * s

/-- The BCE is nonnegative for a label in `[0, 1]`. -/
theorem bceWithLogits_nonneg (s y : ℝ) (h0 : 0 ≤ y) (h1 : y ≤ 1) : 0 ≤ bceWithLogits s y := by
  unfold bceWithLogits
  have hpos : (0 : ℝ) < 1 + exp s := by positivity
  rcases le_or_gt 0 s with hs | hs
  · have : s ≤ Real.log (1 + exp s) := by
      rw [Real.le_log_iff_exp_le hpos]; linarith
    nlinarith
  · have : 0 ≤ Real.log (1 + exp s) := Real.log_nonneg (by linarith [exp_pos s])
    nlinarith

/-! ## LayerNorm — torch's, elementwise affine, ε not set in code (torch default 1e-5 assumed) -/

/-- The LayerNorm ε. torch's default; `layers.py` never sets it (idealisation register). -/
def lnEps : ℝ := 1 / 100000

def mean {n : ℕ} (x : Vec n) : ℝ := (∑ i, x i) / n

/-- Biased variance, as torch's LayerNorm computes it. -/
def var {n : ℕ} (x : Vec n) : ℝ := (∑ i, (x i - mean x) ^ 2) / n

/-- `LN(x) = γ ⊙ (x - μ) / √(σ² + ε) + β`. -/
def layerNorm {n : ℕ} (γ β : Vec n) (x : Vec n) : Vec n :=
  fun i => γ i * (x i - mean x) / Real.sqrt (var x + lnEps) + β i

/-- The LayerNorm parameters of one norm site. Initialised at `(1, 0)` (`scmd.py:1287-1306`). -/
structure LN (n : ℕ) where
  γ : Vec n
  β : Vec n

def LN.apply {n : ℕ} (p : LN n) (x : Vec n) : Vec n := layerNorm p.γ p.β x

/-! ## GELU — exact (`approximate="none"`), through the error function -/

/-- The error function, defined as its integral: Mathlib at this pin has no `Real.erf`. -/
def erf (x : ℝ) : ℝ := 2 / Real.sqrt π * ∫ t in (0 : ℝ)..x, exp (-(t ^ 2))

/-- Exact GELU, `x · Φ(x) = x/2 · (1 + erf(x/√2))`. -/
def gelu (x : ℝ) : ℝ := x / 2 * (1 + erf (x / Real.sqrt 2))

/-! ## The feed-forward block — `W₂ · GELU(W₁ x)`, width `ffMult · d`, no bias -/

structure FFN (d f : ℕ) where
  W1 : Mat f d
  W2 : Mat d f

def FFN.apply {d f : ℕ} (p : FFN d f) (x : Vec d) : Vec d := linear p.W2 (fun i => gelu (linear p.W1 x i))

/-! ## Multi-head attention

`h` heads of width `dk`, model width `h * dk`. Scale `1/√dk`. A query attends to the keys its mask admits; a query
with **no** admitted key outputs `0` (`layers.py:230-255`), which `softmaxOn` already gives: its support is empty,
so every weight is `0`. -/

/-- Split a width-`h*dk` vector into heads. -/
def splitHeads {h dk : ℕ} (x : Vec (h * dk)) (a : Fin h) : Vec dk := fun c => x (finProdFinEquiv (a, c))

/-- Merge heads back into one width-`h*dk` vector. -/
def mergeHeads {h dk : ℕ} (y : Fin h → Vec dk) : Vec (h * dk) := fun i =>
  let p := finProdFinEquiv.symm i
  y p.1 p.2

/-- The four projections of one attention site. -/
structure Attn (h dk : ℕ) where
  Wq : Mat (h * dk) (h * dk)
  Wk : Mat (h * dk) (h * dk)
  Wv : Mat (h * dk) (h * dk)
  Wo : Mat (h * dk) (h * dk)

/-- Attention of `Lq` queries over `Lk` keys/values. `allow i j` says whether query `i` may read key `j`: the key
padding mask, intersected with the causal mask where one applies (A5's decoder self-attention only). -/
def Attn.apply {h dk Lq Lk : ℕ} (p : Attn h dk) (allow : Fin Lq → Fin Lk → Bool)
    (X : Seq Lq (h * dk)) (M : Seq Lk (h * dk)) : Seq Lq (h * dk) := fun i =>
  let q := splitHeads (h := h) (dk := dk) (linear p.Wq (X i))
  let k := fun j => splitHeads (h := h) (dk := dk) (linear p.Wk (M j))
  let v := fun j => splitHeads (h := h) (dk := dk) (linear p.Wv (M j))
  let heads : Fin h → Vec dk := fun a =>
    let w := softmaxOn (allow i) (fun j => dot (q a) (k j a) / Real.sqrt dk)
    fun c => ∑ j, w j * v j a c
  linear p.Wo (mergeHeads heads)

/-! ## Basic facts -/

theorem softmaxOn_nonneg {n : ℕ} (S : Fin n → Bool) (x : Vec n) (i : Fin n) : 0 ≤ softmaxOn S x i := by
  unfold softmaxOn
  split_ifs
  · apply div_nonneg (exp_pos _).le
    exact Finset.sum_nonneg fun j _ => by split_ifs <;> simp [(exp_pos _).le]
  · exact le_refl 0

end ScmdReal
