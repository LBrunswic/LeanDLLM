/-!
# Geometry — the gen-1 constants and the id layout

The frozen numbers every other module of the surface is stated over. Each `def` carries a `@mirror` tag naming the
Python constant it copies, with its file; `tools/check-pins.sh` greps the literal back out of the Python, so a moved
constant turns the pin check red before anything here can drift.

Source of truth: `~/LeanDLLM-v6` (branch `v6/gen1`, `47b70ba`), the same commit this worktree is cut from.

The id layout of a v6 tier (`scmd/model/scmd.py:601-627`):

```
[0, V_tok)                       tokenizer ids (specials 0..7 inside, ⟨self⟩ = 8)
[V_tok, V_out)                   the shown static core (n_core rows)
[V_out, V_out + K)               pointers, one per presented slot: WRITTEN by the pointer head and READ
                                 back by the decoder in the proof canvas (an input id too)
[indexBase, indexBase + H)       index tokens η_h — read-only (input space only, never written)
overflowId = indexBase + H       ⟨c⟩, the overflow index — read-only (input space only)
```

So the output space is `[0, V_out + K)` and the input space is all of `[0, inDim)`: the output space is
a prefix of the input space, and only `η_h` and `⟨c⟩` are input-only. src: scmd/model/scmd.py:601-627
(`in_dim` is "out_dim, plus H + 1 read-only ids"), scmd/model/scmd.py:1668 (`split_ptr_in_ids` on the
noisy proof canvas), scmd/data/view/assemble2.py:555-605 (`check_v5e_batch`: proof ids in `[0, V_out + K)`).

No Mathlib and no `import Lean`: everything here is decidable and checked by `decide`.
-/

namespace Scmd.Geometry

/-! ## Tokenizer and specials — `scmd/common/schemas.py:155-170` -/

/-- @mirror scmd.model.scmd.V5E_V_TOK (`scmd/model/scmd.py`) — the cst2k_v6 tokenizer's size. -/
def vTok : Nat := 2560

/-- @mirror scmd.common.schemas.PAD_ID -/
def padId : Nat := 0
/-- @mirror scmd.common.schemas.MASK_ID -/
def maskId : Nat := 1
/-- @mirror scmd.common.schemas.TARGET_ID -/
def targetId : Nat := 2
/-- @mirror scmd.common.schemas.BASE_ID -/
def baseId : Nat := 3
/-- @mirror scmd.common.schemas.PREMISE_ID -/
def premiseId : Nat := 4
/-- @mirror scmd.common.schemas.PROOF_ID -/
def proofId : Nat := 5
/-- @mirror scmd.common.schemas.EOS_ID -/
def eosId : Nat := 6
/-- @mirror scmd.common.schemas.UNK_ID — never emitted by cst2k_v6: an unencodable row is refused. -/
def unkId : Nat := 7
/-- `⟨self⟩`, the target's own name (`tok.self_id`, `scmd/data/view/decode2.py:101`). -/
def selfId : Nat := 8

/-- @mirror scmd.common.schemas.N_SPECIAL -/
def nSpecial : Nat := 8

/-! ## View geometry — `config/views/v6a-ml-cst2k-encode.toml`, `scmd/model/scmd.py:963-1054` -/

/-- Target canvas. -/
def lt : Nat := 1024
/-- Proof canvas (a draw keeps it whole). -/
def ly : Nat := 512
/-- One premise slot. -/
def lp : Nat := 256
/-- @mirror scmd.model.scmd.PILOT_V5E k_max — the pointer slots. -/
def kMax : Nat := 128
/-- The K buckets a micro-batch is drawn from; `max = kMax`. -/
def kBuckets : List Nat := [16, 32, 64, 128]
/-- @mirror scmd.model.scmd.V6_INDEX_POOL — `H`, ruling R16 (2026-10-20). -/
def indexPool : Nat := 1024
/-- @mirror scmd.model.scmd.V6_N_CORE — the shown static core (`ambient500`). -/
def nCore : Nat := 500
/-- @mirror scmd.model.scmd.V5E_N_ROLES -/
def nRoles : Nat := 11
/-- FFN width multiplier (`layers.py`: `4 * d`). -/
def ffMult : Nat := 4

/-! ## The derived layout — `scmd/model/scmd.py:601-627` -/

/-- `V_out = V_tok + n_core`: the rows the model writes from its vocabulary half. -/
def vOut : Nat := vTok + nCore
/-- `V_out + K`: the joint output space. -/
def outDim : Nat := vOut + kMax
/-- `η_0 = V_out + k_max`, static whatever a batch's K. -/
def indexBase : Nat := vOut + kMax
/-- `⟨c⟩ = indexBase + H`. -/
def overflowId : Nat := indexBase + indexPool
/-- The whole input id space. -/
def inDim : Nat := overflowId + 1

/-- The kind of an id, read off the layout. -/
inductive IdKind
  | special | token | core | pointer (slot : Nat) | index (h : Nat) | overflow | outOfRange
  deriving Repr, DecidableEq

/-- Classify an id. Exactly one kind per id, by construction of the `if` chain. -/
def kind (i : Nat) : IdKind :=
  if i < nSpecial then .special
  else if i < vTok then .token
  else if i < vOut then .core
  else if i < outDim then .pointer (i - vOut)
  else if i < overflowId then .index (i - indexBase)
  else if i = overflowId then .overflow
  else .outOfRange

theorem vOut_eq : vOut = 3060 := by decide
theorem indexBase_eq : indexBase = 3188 := by decide
theorem overflowId_eq : overflowId = 4212 := by decide
theorem inDim_eq : inDim = 4213 := by decide

/-- The specials sit inside the tokenizer (no off-by-eight anywhere). -/
theorem specials_inside : nSpecial ≤ vTok ∧ selfId < vTok := by decide

/-- Output space and index space do not overlap: an index or overflow id can never be written. (Pointers
`[V_out, V_out + K)` sit below `indexBase`, inside both spaces.) -/
theorem index_after_output : outDim ≤ indexBase := by decide

/-- Every id the model can read fits a `uint16` shard cell. -/
theorem inDim_fits_uint16 : inDim ≤ 65536 := by decide

/-- The output space is a prefix of the input space: every id the model writes (token, core, pointer) is one
it reads back in the proof canvas. -/
theorem output_inside_input : outDim < inDim := by decide

/-- The largest bucket is `k_max` (the `v5e.contract` clause `max(k_buckets) = k_max`). -/
theorem kBuckets_max : kBuckets.foldl max 0 = kMax := by decide

/-- The exchangeable pointer mass R9 calibrates to, as a rational: `128 / 3188` (≈ 0.04015). -/
def r9PointerMass : Nat × Nat := (kMax, vOut + kMax)

/-! ## Tiers — `scmd/model/scmd.py:741-1054` -/

/-- An architecture tier: width, heads, encoder and decoder depth. Every v6 tier shares the geometry above. -/
structure Tier where
  name : String
  d : Nat
  h : Nat
  nEnc : Nat
  nDec : Nat
  deriving Repr, DecidableEq

/-- @mirror scmd.model.scmd.PILOT_V6 — d 512, h 8, 2 + 9; 47,744,513 parameters [d]. -/
def pilotV6 : Tier := { name := "pilot_v6", d := 512, h := 8, nEnc := 2, nDec := 9 }
/-- @mirror scmd.model.scmd.MICRO_V6 — d 256, h 8, 1 + 5; 7,677,697 parameters [d]. -/
def microV6 : Tier := { name := "micro_v6", d := 256, h := 8, nEnc := 1, nDec := 5 }
/-- @mirror scmd.model.scmd.SMALL_V6 — d 48, h 4, 2 + 2; 407,473 parameters [d]. -/
def smallV6 : Tier := { name := "small_v6", d := 48, h := 4, nEnc := 2, nDec := 2 }

def tiers : List Tier := [pilotV6, microV6, smallV6]

/-- Every tier's width splits evenly into its heads. -/
theorem heads_divide : ∀ t ∈ tiers, t.d % t.h = 0 := by decide

end Scmd.Geometry
