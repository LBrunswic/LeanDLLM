import Scmd.Geometry

/-!
# Assembly — one load as a pure function of `(seed, epoch, row)`, the epoch's order, the batch

What this file formalises, and from where (`~/LeanDLLM-v6`, `47b70ba`):

* the randomness: `scmd/common/rng.py:42-76` (`derive`, `epoch_seed`). `derive` is blake2b-64 over a
  domain and NUL-joined parts and is a PARAMETER (`Rng.derive`), never reimplemented; so is the
  permutation `random.Random(seed).shuffle` realises (`Rng.perm`): Python's shuffle permutes
  positions, so it is a function of the seed and the length alone;
* the epoch's order: `scmd/train/loop.py:663-690` (`IndexStream.set_epoch`) and `:904-929`
  (`bucketed_order`, the `"k-bucket-order"` domain); since `47b70ba` the keys come from
  `scmd/train/buckets.py:77-160` (`EpochBuckets`, a forked pool one epoch ahead), which is the same
  function of `(seed, epoch, row)` (`EpochBucketsSerialClaim`);
* one load: `scmd/data/view/assemble2.py:337-391` (`V5eAssembler.plan`) and `:444-524` (`assemble`),
  with the SYM-total cutoff implemented in full (`scmd/data/view/cutoff.py:43-71`), the distractor
  draw and the index injection as parameters with their data contracts (`distract.py:83-101`,
  `index.py:30-49`) — the draw's count rule, strata, popularity weights and fallback chain are stated
  as data below (`Pool`, `fallbackChain`, `Draws.PoolLawful`) — and the per-load seed domains
  `v5e/{distractors,cutoff,perm,pi}`;
* the batch: `collate_v5e` (`assemble2.py:607-676`) at the model's geometry, then
  `V5eSource.collate`/`_bucket` (`scmd/train/v5e.py:469-561`): `K` one bucket per micro-batch, and
  the three canvases trimmed to `Lt' ∈ 2^[5,10]`, `Ly' ∈ 2^[4,9]`, `Lp' ∈ 2^[4,8]`.

The Python assembler runs inside the training and draw processes, so it is a SUB-MODEL of the GPU card's
train model, not an External of its own (`Scmd.Assembly.External`: its observations reach us through the
training run's checkpoint `data_position` and step-row `tokens`, which `positionAfter`/`stepTokens` predict;
`batchOf`/`stepBatches` are the micro-batches). The shard it reads is decoded from bytes in
`Scmd.Assembly.Shard`; the manifest header it checks is the view builder's (`Scmd.View.ShardHeader`).

The gen-1 configuration is fixed where Python reads a config: the `sym_total` cutoff at `c_max` (64),
the training path (`strict`, no evaluation control: `deps_removed` is not modelled), `core_shown`
read from the arm, the model tier's `H = indexPool`. No Mathlib and no `import Lean`.
-/

namespace Scmd.Assembly
open Scmd.Geometry

/-! ## Randomness — `scmd/common/rng.py:42-103` -/

/-- The two random primitives every draw is built from.
src: scmd/common/rng.py:42-56 (`derive`), :85-92 (`python_random`)

* `derive dom parts` — `derive(dom, *parts)`: `blake2b(b"scmd/rng/v1", digest_size=8)` over
  `\0 str(part)` for each coordinate, as a 64-bit integer;
* `perm s n` — the order `random.Random(s).shuffle` leaves `n` positions in. -/
structure Rng where
  derive : String → List Nat → UInt64
  perm : UInt64 → Nat → List Nat

/-- The contract on `perm`: a permutation of the positions. -/
def Rng.Lawful (R : Rng) : Prop := ∀ s n, (R.perm s n).Perm (List.range n)

/-- `random.Random(s).shuffle(xs)`, as a value. -/
def Rng.shuffle {α : Type} (R : Rng) (s : UInt64) (xs : List α) : List α :=
  (R.perm s xs.length).filterMap (fun j => xs[j]?)

/-- @mirror scmd.common.rng.epoch_seed — domain `"epoch"`: the epoch's shuffle and the K-bucket order. -/
def domEpoch : String := "epoch"
/-- @mirror scmd.train.loop.bucketed_order — domain `"k-bucket-order"`. -/
def domKBucketOrder : String := "k-bucket-order"
/-- @mirror scmd.data.view.assemble2 — domain `"v5e/distractors"`. -/
def domDistractors : String := "v5e/distractors"
/-- @mirror scmd.data.view.assemble2 — domain `"v5e/cutoff"`. -/
def domCutoff : String := "v5e/cutoff"
/-- @mirror scmd.data.view.assemble2 — domain `"v5e/perm"`. -/
def domPerm : String := "v5e/perm"
/-- @mirror scmd.data.view.assemble2 — domain `"v5e/pi"`. -/
def domPi : String := "v5e/pi"

/-- `epoch_seed(run_seed, epoch)`. src: scmd/common/rng.py:67-73 -/
def epochSeed (R : Rng) (runSeed epoch : Nat) : UInt64 := R.derive domEpoch [runSeed, epoch]

/-- A per-load seed `derive(dom, seed, epoch, row)`. src: scmd/data/view/assemble2.py:328,349,385,468 -/
def loadSeed (R : Rng) (dom : String) (seed epoch row : Nat) : UInt64 := R.derive dom [seed, epoch, row]

/-! ## The epoch's order — `scmd/train/loop.py:663-690, 904-929` -/

/-- `rows` cut into full chunks of `mb` and the remainder. -/
def chunksOf (mb : Nat) (rows : List Nat) : List (List Nat) × List Nat :=
  let n := rows.length / mb
  ((List.range n).map (fun c => (rows.drop (c * mb)).take mb), rows.drop (n * mb))

/-- `bucketed_order(index, keys, micro_batch, seed)`: rows grouped by key (in ascending key order,
each group in its shuffled order), each group cut into full chunks of `mb`; the full chunks of every
key shuffled TOGETHER on `derive("k-bucket-order", seed)`, the remainders last in ascending key
order. src: scmd/train/loop.py:904-929 -/
def bucketedOrder (R : Rng) (index keys : List Nat) (mb : Nat) (seed : UInt64) : List Nat :=
  let pairs := index.zip keys
  let ks := keys.eraseDups.mergeSort (fun a b => decide (a ≤ b))
  let parts := ks.map (fun k => chunksOf mb ((pairs.filter (fun p => p.2 == k)).map Prod.fst))
  let full := parts.flatMap Prod.fst
  let tail := parts.flatMap Prod.snd
  (R.shuffle (R.derive domKBucketOrder [seed.toNat]) full).flatten ++ tail

/-- The epoch's stream: the universe shuffled on `epoch_seed`, then (K-bucketing on) reordered so
each run of `mb` rows shares one `K`. `keyOf epoch row` is the row's final K at that epoch (a pure
function of `(seed, epoch, row)`: `final_k`; `none` where the assembly raises, and then the
unbucketed order is returned where Python raises). src: scmd/train/loop.py:663-690 -/
def epochStream (R : Rng) (runSeed epoch : Nat) (univ : List Nat) (keyOf : Nat → Nat → Option Nat)
    (mb : Nat) : List Nat :=
  let s := epochSeed R runSeed epoch
  let index := R.shuffle s univ
  match index.mapM (keyOf epoch) with
  | some keys => bucketedOrder R index keys mb s
  | none => index

/-- **Closed** (#8, `Scmd.Assembly.Proofs.bucketedOrderPerm_holds`, Mathlib `List.Perm`): under a lawful `perm`,
`bucketedOrder` is a permutation of `index` (same rows, same multiset), which is why `steps_per_epoch` does not
move. -/
def BucketedOrderPermClaim : Prop :=
  ∀ (R : Rng), R.Lawful → ∀ index keys mb s, 0 < mb → index.length = keys.length →
    (bucketedOrder R index keys mb s).Perm index

/-- **Evidenced** (#9, `Scmd.Evidence.DiffBuckets.BucketsLink`, 2 full epochs, 1,104,438 keys; on the evidence
register): `EpochBuckets` (`scmd/train/buckets.py:77-160`, `47b70ba`) computes each epoch's K keys in a
forked worker pool, one epoch ahead (`prefetch`), and its `many(epoch, rows)` returns, for every row, the
key the serial `final_k(epoch, row)` would: the keys are pure in `(seed, epoch, row)`, so the pool changes
when they are computed and never what they are. `serialKey` is the in-process `final_k`, `pooled` what the
pool hands back. -/
def EpochBucketsSerialClaim (serialKey : Nat → Nat → Nat) (pooled : Nat → List Nat → List Nat) : Prop :=
  ∀ epoch rows, pooled epoch rows = rows.map (serialKey epoch)

/-! ## The shard's data contract — `scmd/data/view/shard2.py` as `assemble2` reads it -/

/-- One cell of a stored stream: a token id, or a HOLE carrying the constant it stands for. Python
stores `ids` with `HOLE_ID = -1` and the hole constants as a separate array, zipped in order
(`assemble2.py:451-454`); a `Cell` list is that zip. -/
inductive Cell
  | tok (id : Nat)
  | hole (c : Nat)
  deriving Repr, DecidableEq

/-- The holes of a stream, in order. -/
def holesOf : List Cell → List Nat
  | [] => []
  | .hole c :: t => c :: holesOf t
  | .tok _ :: t => holesOf t

/-- One shard example: its target constant, write set `W`, depth-1 list, and its target and proof
streams. src: scmd/data/view/assemble2.py:340-342,257-266,456-475 (`s.const`, `ex("w")`, `ex("d1")`,
`ex("target"/"target_holes")`, `ex("proof"/"proof_holes")`); the arrays: scmd/data/view/shard2.py:1-50 -/
structure Example where
  const : Nat
  w : List Nat
  d1 : List Nat
  target : List Cell
  proof : List Cell

/-- The universe: each showable constant's slot view (`none`: not in `u_pos`, so it cannot be a slot),
its depth-1 list, its role, and its own-statement length (handle + own view, `V5eSource.own_len`).
src: scmd/data/view/assemble2.py:212-219,257-266,459; scmd/train/v5e.py:506-520 (`own_len`) -/
structure Universe where
  view : Nat → Option (List Cell)
  d1 : Nat → List Nat
  role : Nat → Nat
  ownLen : Nat → Nat

/-- @mirror manifest `companions.marker_ids` `%eqn` — the equation companion's marker row in cst2k_v6. -/
def eqnMarker : Nat := 2231
/-- @mirror manifest `companions.marker_ids` `%ctor` — the constructor companion's marker row. -/
def ctorMarker : Nat := 2232

/-- A companion: its marker token, its constant, its own view. -/
abbrev Companion := Nat × Nat × List Cell

/-- **The companion rule** (`[companions] equations = true, ctors_max = 8`, no arm-3 keys): a DEFINITION's
defining equations, then an inductive's constructors cut to `ctors_max`; a companion whose view does not
encode is left out (the caller passes only encoded ones). `eqns`/`ctors` are the release's, in its order.
src: scmd/data/view/build2.py:604-627,632 -/
def companionsOf (equations : Bool) (ctorsMax : Nat) (isDefinition isInductive : Bool)
    (eqns ctors : List (Nat × List Cell)) : List Companion :=
  (if equations && isDefinition then eqns.map (fun e => (eqnMarker, e.1, e.2)) else []) ++
  (if isInductive then (ctors.take ctorsMax).map (fun e => (ctorMarker, e.1, e.2)) else [])

/-- **The slot layout**: a universe constant's ONE slot stream is its own handle (a hole on itself), its own
view, then each companion as `marker, handle, view`. src: scmd/data/view/build2.py:584-660 (`slot`),
shard2.py:24-27 (`view`, `segs`) -/
def slotStream (c : Nat) (own : List Cell) (comps : List Companion) : List Cell :=
  .hole c :: own ++ comps.flatMap (fun (m, c', v) => .tok m :: .hole c' :: v)

/-- The slot's own-statement length (`own_len`: handle + own view, where the first companion's marker
would begin). -/
theorem slotStream_own_prefix (c : Nat) (own : List Cell) (comps : List Companion) :
    (slotStream c own comps).take (own.length + 1) = .hole c :: own := by
  simp [slotStream]

/-- An inductive that is not a definition gets at most `ctors_max` companions. -/
theorem companionsOf_inductive_le (eq : Bool) (m : Nat) (eqns ctors : List (Nat × List Cell)) :
    (companionsOf eq m false true eqns ctors).length ≤ m := by
  simp only [companionsOf, Bool.and_false, Bool.false_eq_true, ↓reduceIte, List.nil_append, List.length_map,
    List.length_take]
  exact Nat.min_le_left _ _

/-- A D7 arm: its core (const ids in core-token order, `none` where the view lacks one) and the
`[S43h]` `core_shown` switch (every v6 tier shows its core). src: scmd/data/view/assemble2.py:69-82,195-206 -/
structure Arm where
  core : List (Option Nat)
  coreShown : Bool

/-- A core constant's core token `V_tok + j`. src: scmd/data/view/assemble2.py:194 (`core_id`) -/
def Arm.coreTok (A : Arm) (c : Nat) : Option Nat :=
  (A.core.findIdx? (· == some c)).map (vTok + ·)

/-- Whether `c` is a core constant (`arm.core_set`). -/
def Arm.isCore (A : Arm) (c : Nat) : Bool := (A.coreTok c).isSome

/-- The constants every PRESENTATION decision excludes: the core, or nothing under `core_shown`.
src: scmd/data/view/assemble2.py:203 -/
def Arm.hidden (A : Arm) : List Nat := if A.coreShown then [] else A.core.filterMap id

/-- A load's π: the handle of each injected constant, and the constants that overflowed to `⟨c⟩`.
src: scmd/data/view/index.py:24-27 (`Injection`) -/
structure Injection where
  handle : List (Nat × Nat)
  overflow : List Nat

/-- The two draws this file does not reimplement, each a function of its own derived seed.
src: scmd/data/view/distract.py:83-101, scmd/data/view/index.py:30-49

* `distractors s cT gold exclude limit` — `DrawPool.draw(cT, gold, rng=Random(s), how="F",
  exclude, limit)` (popularity-matched per gold stratum);
* `inject s shown inTarget others H` — `draw_injection(shown, inTarget, others, H, s)`: the shown
  constants first, then the target's, then the slots' other constants, each group shuffled, handles
  sampled from `range(H)`. -/
structure Draws where
  distractors : UInt64 → Nat → List Nat → List Nat → Nat → List Nat
  inject : UInt64 → List Nat → List Nat → List Nat → Nat → Injection

/-- The draws' data contracts. src: scmd/data/view/distract.py:83-101 (`excl` grows with every pick;
`strata[:limit]`), :72-81 (`strata_for`: one stratum per gold slot, topped up to 8), scmd/data/view/index.py:30-49 -/
structure Draws.Lawful (D : Draws) : Prop where
  distractors_limit : ∀ s t g e l, (D.distractors s t g e l).length ≤ l
  /-- **The count rule**: at most one distractor per stratum, and there are `max(8, |G|)` strata (8 drawn
  from the pool's gold occurrences when `G` is empty), cut to `limit = k_max − |G|`. -/
  distractors_count : ∀ s t g e l, (D.distractors s t g e l).length ≤ min (max 8 g.length) l
  distractors_nodup : ∀ s t g e l, (D.distractors s t g e l).Nodup
  distractors_fresh : ∀ s t g e l x, x ∈ D.distractors s t g e l → x ≠ t ∧ x ∉ g ∧ x ∉ e
  /-- Every shown constant gets a handle in `[0, H)` (when `|shown| ≤ H`), and handles are distinct. -/
  inject_shown : ∀ s sh it o H, sh.Nodup → sh.length ≤ H →
    ∀ c ∈ sh, ∃ h, (D.inject s sh it o H).handle.lookup c = some h ∧ h < H
  inject_distinct : ∀ s sh it o H, ((D.inject s sh it o H).handle.map Prod.snd).Nodup

/-! ## The distractor pool — `scmd/data/view/distract.py`, `assemble2.py:210-240`, as data

The draw itself (`DrawPool.draw`) stays the parameter `Draws.distractors`; what is stated here is the pool
it draws from and the order it falls back in, so that `Draws.PoolLawful` can say a draw respects them. -/

/-- `length_bucket(n) = ⌊log₂ max(1, n)⌋`. src: scmd/data/view/distract.py:38-39 -/
def lengthBucket (n : Nat) : Nat := Nat.log2 (max 1 n)

/-- A universe constant's FULL slot length: its whole stored slot stream (its handle, its own view and
every companion), which is what the model reads. On a view with `deep/` the strata read `len0` (the slot
without the deep companions) instead; the gen-1 view has none, so this is `u_len0()`.
src: scmd/data/view/assemble2.py:210-214, shard2.py:360-363 (`u_len0`) -/
def Universe.slotLen (U : Universe) (c : Nat) : Nat := ((U.view c).getD []).length

/-- **The gen-1 strata (`strata = "role_len"`)**: a constant's `(role, ⌊log₂ full slot length⌋)`. The length
is the slot's with its companions, so a long companion list moves a constant to a higher bucket — a
coupling between the companion rule (`[companions]`) and the distractor draw.
src: scmd/data/view/assemble2.py:215-219 -/
def Universe.stratum (U : Universe) (c : Nat) : Nat × Nat := (U.role c, lengthBucket (U.slotLen c))

/-- A constant's popularity: how many times it is gold (in `W` and not hidden) over the pool rows.
src: scmd/data/view/assemble2.py:234-237 (`wt.update(...)`) -/
def popularity (rows : List Example) (hidden : List Nat) (c : Nat) : Nat :=
  (rows.map (fun x => (x.w.filter (fun y => !hidden.contains y)).count c)).sum

/-- The pool a load's distractors come from: every constant gold in some POOL row and showable, ascending,
weighted by popularity floored at 1 (`_cum`: `max(1, weight)`), stratified by `role_len`. The pool rows are
the run's TRAIN universe (`data.split`'s train side; `scmd/train/v5e.py:664-672`, `pool_rows=pool`), the
same whatever subset a training arm then iterates. src: scmd/data/view/assemble2.py:234-240,
distract.py:43-70,185-190 (`_cum`) -/
structure Pool where
  members : List Nat
  weight : Nat → Nat
  stratum : Nat → Nat × Nat

def poolOf (U : Universe) (A : Arm) (poolRows : List Example) (univ : List Nat) : Pool where
  members := (univ.filter (fun c => decide (0 < popularity poolRows A.hidden c))).mergeSort
    (fun a b => decide (a ≤ b))
  weight := fun c => max 1 (popularity poolRows A.hidden c)
  stratum := U.stratum

/-- Where one stratum's pick is looked for, in order. src: scmd/data/view/distract.py:103-122 (`_one`) -/
inductive Tier
  /-- the stratum `(role, bucket)`; a bucket below 0 holds nothing -/
  | stratum (role : Nat) (bucket : Int)
  /-- any constant of the role -/
  | role (role : Nat)
  /-- the whole pool -/
  | all
  deriving Repr, DecidableEq

/-- **The fallback chain** of stratum `(role, b)`: the stratum, then the nearest length buckets of the
role `b − d, b + d` for `d = 1 … 8`, then the role, then the whole pool. -/
def fallbackChain (role b : Nat) : List Tier :=
  .stratum role b :: (List.range 8).flatMap (fun d =>
    [.stratum role ((b : Int) - (d + 1 : Nat)), .stratum role ((b : Int) + (d + 1 : Nat))]) ++ [.role role, .all]

theorem fallbackChain_length (role b : Nat) : (fallbackChain role b).length = 19 := by
  simp [fallbackChain, List.length_flatMap]
  rfl

/-- The candidates a tier offers, before exclusion. -/
def Pool.tierMembers (P : Pool) : Tier → List Nat
  | .stratum r b => P.members.filter (fun c => (P.stratum c).1 == r && ((P.stratum c).2 : Int) == b)
  | .role r => P.members.filter (fun c => (P.stratum c).1 == r)
  | .all => P.members

/-- The first tier of the chain that offers a candidate not excluded, and its candidates. `_pick_from` tries
16 weighted draws and then draws from the non-excluded candidates directly, so a tier with any candidate
always yields one. src: scmd/data/view/distract.py:193-211 -/
def Pool.firstTier (P : Pool) (excl : List Nat) : List Tier → Option (Tier × List Nat)
  | [] => none
  | t :: ts =>
    match (P.tierMembers t).filter (fun c => !excl.contains c) with
    | [] => P.firstTier excl ts
    | cs => some (t, cs)

/-- The draws respect the pool: every distractor is a pool member (the chain ends at the whole pool), and
the draw is `F` or `U` over it. `stratumFirst` is the chain's discipline, stated (the stream of `random()`
calls that picks among a tier's candidates stays `Draws.distractors`' own). -/
structure Draws.PoolLawful (D : Draws) (P : Pool) : Prop where
  member : ∀ s t g e l x, x ∈ D.distractors s t g e l → x ∈ P.members
  /-- Each pick comes from the first tier of its stratum's chain that has a candidate. -/
  stratumFirst : ∀ s t g e l, ∀ x ∈ D.distractors s t g e l, ∃ (r b : Nat) (excl : List Nat) (cs : List Nat) (tier : Tier),
    P.firstTier excl (fallbackChain r b) = some (tier, cs) ∧ x ∈ cs

/-! ## Step 3: SYM-total — `scmd/data/view/cutoff.py:43-71`, implemented -/

/-- One round of the deal: each row in order hands out its next constant not yet shown; the round
stops early when the context reaches `budget`. Returns the rows' remaining lists, the context, and
whether anything moved. src: scmd/data/view/cutoff.py:56-68 -/
def symPass (budget : Nat) : List (List Nat) → List Nat → Bool → List (List Nat) × List Nat × Bool
  | [], ctx, moved => ([], ctx, moved)
  | L :: Ls, ctx, moved =>
    match L.dropWhile (fun x => ctx.contains x) with
    | [] =>
      let r := symPass budget Ls ctx moved
      ([] :: r.1, r.2.1, r.2.2)
    | x :: rest =>
      let ctx' := ctx ++ [x]
      if ctx'.length = budget then (rest :: Ls, ctx', true) else
      let r := symPass budget Ls ctx' true
      (rest :: r.1, r.2.1, r.2.2)

/-- Rounds until the budget is met or no row moves. Each continuing round adds a constant, so
`budget + 1` rounds of fuel are enough. src: scmd/data/view/cutoff.py:55-70 -/
def symRounds (budget : Nat) : Nat → List (List Nat) → List Nat → List Nat
  | 0, _, ctx => ctx
  | f + 1, Ls, ctx =>
    if ctx.length < budget then
      let r := symPass budget Ls ctx false
      if r.2.2 then symRounds budget f r.1 r.2.1 else r.2.1
    else ctx

/-- `sym_total(target, base, d1, core, budget, seed)`: the context, in the order it was dealt.
The rows are `base ∪ {target}` sorted, then shuffled on `seed`; each row's list is its `d1` less the
rows themselves and the core; the rows deal round-robin. src: scmd/data/view/cutoff.py:43-71 -/
def symTotal (R : Rng) (seed : UInt64) (target : Nat) (base : List Nat) (d1 : Nat → List Nat)
    (core : List Nat) (budget : Nat) : List Nat :=
  let rows := (target :: base).eraseDups.mergeSort (fun a b => decide (a ≤ b))
  let order := R.shuffle seed rows
  let lists := order.map (fun r => (d1 r).filter (fun x => !rows.contains x && !core.contains x))
  symRounds budget (budget + 1) lists []

/-- @mirror cutoff_v1 `budget = 64` (`config/views/v6a-ml-cst2k-encode.toml` `[cutoff]`). -/
def cMax : Nat := 64

/-! ## Steps 1-5: the plan — `scmd/data/view/assemble2.py:337-391` -/

/-- Why a load cannot be assembled. src: scmd/data/view/assemble2.py:45 (`AssemblyError`), index.py:33-38 -/
inductive AssemblyError
  | goldOverKMax (n : Nat)
  | goldNoView (c : Nat)
  | overBuckets (n : Nat)
  | shownOverH (n : Nat)
  /-- Article 14: the proof writes a constant in no slot, not core, not the target (`strict`). -/
  | writeSetMissing (c : Nat)
  | slotsOverK (n : Nat)
  /-- `refuse_truncation`: an encode-stage view's target or proof was cut at collate. -/
  | truncated
  /-- A row index past the shard (`shard.ex(key, i)` raises `IndexError`). -/
  | rowOutOfRange (i : Nat)
  deriving Repr, DecidableEq

/-- `k_bucket(n, buckets)`: the smallest bucket holding `n` slots. src: scmd/data/view/assemble2.py:140-144 -/
def kBucket (n : Nat) : Option Nat := kBuckets.find? (fun b => decide (n ≤ b))

/-- A slot's tier (diagnostics, never shown to the model). -/
inductive SlotTier
  | gold | distractor | context
  deriving Repr, DecidableEq

/-- One load's decisions before any stream is filled. src: scmd/data/view/assemble2.py:104-129 (`PlanV5e`) -/
structure Plan where
  row : Nat
  seed : Nat
  epoch : Nat
  const : Nat
  k : Nat
  slots : List Nat
  tiers : List SlotTier
  nGold : Nat
  nDistractors : Nat
  nContext : Nat
  contextCut : Nat
  contextUnshowable : Nat
  deriving Repr

/-- `d1_of(i)`: the target's list from its example, a universe constant's from its view, else none.
src: scmd/data/view/assemble2.py:257-266 -/
def d1Of (U : Universe) (x : Example) (c : Nat) : List Nat :=
  if c = x.const then x.d1 else if (U.view c).isSome then U.d1 c else []

def showable (U : Universe) (c : Nat) : Bool := (U.view c).isSome

/-- **Steps 1-5 of a load**: gold, distractors, the context, the slot order and `K`.
src: scmd/data/view/assemble2.py:337-391 (`plan`, `cutoff = "sym_total"`, no ablation) -/
def plan (R : Rng) (D : Draws) (U : Universe) (A : Arm) (x : Example) (seed epoch i : Nat) :
    Except AssemblyError Plan :=
  let cT := x.const
  let hid := A.hidden
  -- 1. gold G = W \ hidden
  let gold := x.w.filter (fun c => !hid.contains c)
  if gold.length > kMax then .error (.goldOverKMax gold.length) else
  match gold.find? (fun c => !showable U c) with
  | some c => .error (.goldNoView c)
  | none =>
  -- 2. distractors, at most k_max − |G|, each with a slot view
  let dists := (D.distractors (loadSeed R domDistractors seed epoch i) cT gold hid
    (kMax - gold.length)).filter (showable U)
  -- 3. the context, from the target and BASE as a set (never the proof, NC-20)
  let base := (gold ++ dists).eraseDups
  let dealt := symTotal R (loadSeed R domCutoff seed epoch i) cT base (d1Of U x) hid cMax
  let unshowable := (dealt.filter (fun c => !showable U c)).length
  let ctx0 := dealt.filter (fun c => showable U c && c != cT)
  -- 4. slots = BASE ∪ context, context cut from the end past k_max
  let room := kMax - base.length
  let ctx := ctx0.take room
  let pre := gold.mergeSort (fun a b => decide (a ≤ b)) ++ dists.mergeSort (fun a b => decide (a ≤ b)) ++ ctx
  -- 5. a uniform slot order
  let slots := R.shuffle (loadSeed R domPerm seed epoch i) pre
  let tierOf := fun c => if ctx.contains c then SlotTier.context
    else if dists.contains c then SlotTier.distractor else SlotTier.gold
  match kBucket slots.length with
  | none => .error (.overBuckets slots.length)
  | some k =>
    .ok { row := i, seed := seed, epoch := epoch, const := cT, k := k, slots := slots,
          tiers := slots.map tierOf,
          nGold := gold.length, nDistractors := dists.length, nContext := ctx.length,
          contextCut := ctx0.length - room, contextUnshowable := unshowable }

/-! ## Steps 6-7: π and the fill — `scmd/data/view/assemble2.py:444-524` -/

/-- A read stream's cell: its token, a core constant's core token, `η_π(c)`, or `⟨c⟩`.
src: scmd/data/view/assemble2.py:397-442 (`_fill_reads`) -/
def fillRead (A : Arm) (inj : Injection) : Cell → Nat
  | .tok i => i
  | .hole c =>
    match A.coreTok c with
    | some v => v
    | none =>
      match inj.handle.lookup c with
      | some h => indexBase + h
      | none => overflowId

/-- A proof cell: its token, `⟨self⟩` for the target, a core token, or the POINTER to the slot
showing the constant; anything else is Article 14 (refused under `strict`).
src: scmd/data/view/assemble2.py:472-497 -/
def fillProof (A : Arm) (cT : Nat) (slots : List Nat) : Cell → Except AssemblyError Nat
  | .tok i => .ok i
  | .hole c =>
    if c = cT then .ok Geometry.selfId else
    match A.coreTok c with
    | some v => .ok v
    | none =>
      match slots.findIdx? (· == c) with
      | some j => .ok (vOut + j)
      | none => .error (.writeSetMissing c)

/-- Fill a proof, left to right; the first unwritable constant refuses the load. -/
def fillProofAll (A : Arm) (cT : Nat) (slots : List Nat) : List Cell → Except AssemblyError (List Nat)
  | [] => .ok []
  | c :: cs =>
    match fillProof A cT slots c with
    | .error e => .error e
    | .ok v =>
      match fillProofAll A cT slots cs with
      | .error e => .error e
      | .ok vs => .ok (v :: vs)

/-- One assembled load. src: scmd/data/view/assemble2.py:85-101 (`AssembledV5e`) -/
structure Assembled where
  row : Nat
  const : Nat
  k : Nat
  target : List Nat
  proof : List Nat
  premises : List (List Nat)
  role : List Nat
  /-- `π(c_j)`, `-1` for a core slot. -/
  handle : List Int
  slotConsts : List Nat
  tiers : List SlotTier
  deriving Repr

/-- **Steps 6-7 of a load** on its plan: π over the non-core slots, the target and the slot views
filled by `fillRead`, the proof by `fillProof`. src: scmd/data/view/assemble2.py:444-524 -/
def assemble (R : Rng) (D : Draws) (U : Universe) (A : Arm) (x : Example) (p : Plan) :
    Except AssemblyError Assembled :=
  let slots := p.slots
  let views := slots.map (fun c => (U.view c).getD [])
  let inTarget := (holesOf x.target).filter (fun c => !A.isCore c)
  let others := ((views.flatMap holesOf).eraseDups).filter (fun c => !A.isCore c)
  let handled := slots.filter (fun c => !A.isCore c)
  if handled.length > indexPool then .error (.shownOverH handled.length) else
  let inj := D.inject (loadSeed R domPi p.seed p.epoch p.row) handled inTarget others indexPool
  match fillProofAll A p.const slots x.proof with
  | .error e => .error e
  | .ok proof =>
    .ok { row := p.row, const := p.const, k := p.k,
          target := x.target.map (fillRead A inj),
          proof,
          premises := views.map (fun v => v.map (fillRead A inj)),
          role := slots.map U.role,
          handle := slots.map (fun c => if A.isCore c then -1 else
            match inj.handle.lookup c with | some h => (h : Int) | none => -1),
          slotConsts := slots, tiers := p.tiers }

/-- **One load**: a pure function of `(seed, epoch, row)` given the shard and the two draws. -/
def load (R : Rng) (D : Draws) (U : Universe) (A : Arm) (x : Example) (seed epoch i : Nat) :
    Except AssemblyError Assembled :=
  match plan R D U A x seed epoch i with
  | .error e => .error e
  | .ok p => assemble R D U A x p

/-! ## The batch — `collate_v5e` (`assemble2.py:607-676`) and `_bucket` (`scmd/train/v5e.py:533-561`) -/

/-- `xs` cut to `n` and padded with `pad` to exactly `n`. -/
def padTo {α : Type} (n : Nat) (pad : α) (xs : List α) : List α :=
  xs.take n ++ List.replicate (n - xs.length) pad

theorem padTo_length {α : Type} (n : Nat) (pad : α) (xs : List α) : (padTo n pad xs).length = n := by
  simp only [padTo, List.length_append, List.length_take, List.length_replicate]
  omega

/-- The collated micro-batch, every array as nested lists. Row `b` of each is example `b`.
src: scmd/data/view/assemble2.py:607-676; `premise_own_len` scmd/train/v5e.py:522-531 -/
structure Batch where
  lt : Nat
  ly : Nat
  lp : Nat
  K : Nat
  target : List (List Nat)
  targetMask : List (List Bool)
  proof : List (List Nat)
  proofMask : List (List Bool)
  premise : List (List (List Nat))
  premiseLen : List (List Nat)
  premiseMask : List (List Bool)
  premiseRole : List (List Nat)
  slotHandle : List (List Int)
  premiseOwnLen : List (List Nat)
  k : List Nat
  deriving Repr, DecidableEq

/-- A real-prefix mask of length `n`. -/
def maskOf (n len : Nat) : List Bool := padTo n false (List.replicate len true)

/-- `collate_v5e` at geometry `(lt, ly, lp, K)`: each stream cut and padded with `<pad> = 0`, roles
padded `0`, handles `-1`. An example with more slots than `K` is refused.
src: scmd/data/view/assemble2.py:607-676 -/
def collateAt (U : Universe) (lt ly lp K : Nat) (batch : List Assembled) : Except AssemblyError Batch :=
  match batch.find? (fun a => decide (a.premises.length > K)) with
  | some a => .error (.slotsOverK a.premises.length)
  | none =>
  let plen := fun (a : Assembled) => a.premises.map (fun t => min t.length lp)
  .ok { lt, ly, lp, K,
        target := batch.map (fun a => padTo lt padId a.target),
        targetMask := batch.map (fun a => maskOf lt a.target.length),
        proof := batch.map (fun a => padTo ly padId a.proof),
        proofMask := batch.map (fun a => maskOf ly a.proof.length),
        premise := batch.map (fun a => padTo K (List.replicate lp padId) (a.premises.map (padTo lp padId))),
        premiseLen := batch.map (fun a => padTo K 0 (plen a)),
        premiseMask := batch.map (fun a => maskOf K a.premises.length),
        premiseRole := batch.map (fun a => padTo K 0 a.role),
        slotHandle := batch.map (fun a => padTo K (-1) a.handle),
        premiseOwnLen := batch.map (fun a =>
          padTo K 0 ((a.slotConsts.zip (plen a)).map (fun p => min (U.ownLen p.1) p.2))),
        k := batch.map Assembled.k }

/-- The doubling loop of `_pow2`, with fuel. -/
def pow2Go : Nat → Nat → Nat → Nat
  | 0, w, _ => w
  | f + 1, w, n => if w < n then pow2Go f (2 * w) n else w

/-- `_pow2(n, lo, hi)`: the first `lo · 2^i ≥ n`, capped at `hi`. `n` doublings of fuel suffice from
`lo ≥ 1`. src: scmd/train/v5e.py:532-537 -/
def pow2 (n lo hi : Nat) : Nat := min (pow2Go n lo n) hi

/-- The largest of a list (0 when empty). -/
def maxOf (xs : List Nat) : Nat := xs.foldl max 0

/-- The batch's target bucket `Lt' = _pow2(max(tl, 1), 32, Lt)`. -/
def ltBucket (tl : Nat) : Nat := pow2 (max tl 1) 32 lt
/-- The batch's proof bucket `Ly' = _pow2(min(yl + 1, Ly), 16, Ly)` (one position kept for `<eos>`). -/
def lyBucket (yl : Nat) : Nat := pow2 (min (yl + 1) ly) 16 ly
/-- The batch's slot bucket `Lp' = _pow2(max(pl, 1), 16, Lp)` (`slot_pack`). -/
def lpBucket (pl : Nat) : Nat := pow2 (max pl 1) 16 lp

/-- Trim a collated batch to its own power-of-two canvas (`len_bucket`); a SAMPLING batch keeps the
full `Ly` (a canvas sized from the gold proof would leak its length). Only padding is dropped
(`content_le_*`). src: scmd/train/v5e.py:539-561 -/
def bucket (b : Batch) (slotPack sampling : Bool) : Batch :=
  let tl := maxOf (b.targetMask.map (fun m => (m.filter id).length))
  let yl := maxOf (b.proofMask.map (fun m => (m.filter id).length))
  let pl := maxOf (b.premiseLen.map maxOf)
  let lt' := ltBucket tl
  let ly' := if sampling then ly else lyBucket yl
  let lp' := if slotPack then lpBucket pl else lp
  { b with lt := lt', ly := ly', lp := lp',
           target := b.target.map (·.take lt'), targetMask := b.targetMask.map (·.take lt'),
           proof := b.proof.map (·.take ly'), proofMask := b.proofMask.map (·.take ly'),
           premise := b.premise.map (·.map (·.take lp')) }

/-- **The gen-1 micro-batch**: `collate_v5e` at the model's `(Lt, Ly, Lp)` with `K` the batch's
largest bucket (`k_bucket = true`), an encode view's hard cut refused (`refuse_truncation`), then
`bucket` (`len_bucket`, `slot_pack`). src: scmd/train/v5e.py:469-495 -/
def collate (U : Universe) (batch : List Assembled) (sampling : Bool := false) : Except AssemblyError Batch :=
  if batch.any (fun a => decide (a.target.length > lt) || decide (a.proof.length > ly)) then .error .truncated else
  match collateAt U lt ly lp (maxOf (batch.map Assembled.k)) batch with
  | .error e => .error e
  | .ok b => .ok (bucket b true sampling)

/-! ## Well-formedness -/

/-- `k_bucket`'s answer holds the slots, is a bucket, and is at most `k_max`. -/
theorem kBucket_spec {n k : Nat} (h : kBucket n = some k) : n ≤ k ∧ k ∈ kBuckets ∧ k ≤ kMax := by
  have hmem := List.mem_of_find?_eq_some h
  have hp := List.find?_some h
  have hb : ∀ b ∈ kBuckets, b ≤ kMax := by decide
  exact ⟨by simpa using hp, hmem, hb k hmem⟩

/-- A plan's `K` holds its slots and is a bucket at most `k_max`. -/
theorem plan_k {R : Rng} {D : Draws} {U : Universe} {A : Arm} {x : Example} {seed epoch i : Nat}
    {p : Plan} (h : plan R D U A x seed epoch i = .ok p) :
    p.slots.length ≤ p.k ∧ p.k ∈ kBuckets ∧ p.k ≤ kMax := by
  unfold plan at h
  dsimp only at h
  split at h
  · cases h
  · split at h
    · cases h
    · split at h
      · cases h
      · next k hk =>
        cases h
        exact kBucket_spec hk

/-- **Gold and distractors fit `k_max`** under the draw's contract: the distractor limit `k_max − |G|` is
never negative on a plan that exists (|G| > k_max is refused first), so `room = k_max − |BASE|` in step 4
never wraps (`ctx[:room]` with a negative room would slice from the end in Python). -/
theorem plan_gold_distractors_le {R : Rng} {D : Draws} (hD : D.Lawful) {U : Universe} {A : Arm} {x : Example}
    {seed epoch i : Nat} {p : Plan} (h : plan R D U A x seed epoch i = .ok p) :
    p.nGold + p.nDistractors ≤ kMax ∧ p.nDistractors ≤ max 8 p.nGold := by
  unfold plan at h
  dsimp only at h
  split at h
  · cases h
  · next hg =>
    split at h
    · cases h
    · split at h
      · cases h
      · cases h
        dsimp only
        have hf := List.length_filter_le (showable U) (D.distractors (loadSeed R domDistractors seed epoch i)
          x.const (x.w.filter (fun c => !A.hidden.contains c)) A.hidden
          (kMax - (x.w.filter (fun c => !A.hidden.contains c)).length))
        have hc := hD.distractors_count (loadSeed R domDistractors seed epoch i)
          x.const (x.w.filter (fun c => !A.hidden.contains c)) A.hidden
          (kMax - (x.w.filter (fun c => !A.hidden.contains c)).length)
        have := Nat.min_le_left (max 8 (x.w.filter (fun c => !A.hidden.contains c)).length)
          (kMax - (x.w.filter (fun c => !A.hidden.contains c)).length)
        have := Nat.min_le_right (max 8 (x.w.filter (fun c => !A.hidden.contains c)).length)
          (kMax - (x.w.filter (fun c => !A.hidden.contains c)).length)
        omega

theorem pow2_le_hi (n lo hi : Nat) : pow2 n lo hi ≤ hi := Nat.min_le_right _ _

/-- Each canvas bucket is at most the model's canvas. -/
theorem buckets_le_canvas (tl yl pl : Nat) : ltBucket tl ≤ lt ∧ lyBucket yl ≤ ly ∧ lpBucket pl ≤ lp :=
  ⟨pow2_le_hi _ _ _, pow2_le_hi _ _ _, pow2_le_hi _ _ _⟩

theorem pow2Go_ge (f w n : Nat) (hw : n ≤ w * 2 ^ f) : n ≤ pow2Go f w n := by
  induction f generalizing w with
  | zero => simpa [pow2Go] using hw
  | succ f ih =>
    simp only [pow2Go]
    split
    · apply ih
      rw [Nat.pow_succ] at hw
      calc n ≤ w * (2 ^ f * 2) := hw
        _ = 2 * w * 2 ^ f := by rw [Nat.mul_comm (2 ^ f) 2, ← Nat.mul_assoc, Nat.mul_comm w 2]
    · omega

theorem pow2Go_pow (f w n : Nat) : ∃ i, pow2Go f w n = w * 2 ^ i := by
  induction f generalizing w with
  | zero => exact ⟨0, by simp [pow2Go]⟩
  | succ f ih =>
    simp only [pow2Go]
    split
    · obtain ⟨i, hi⟩ := ih (2 * w)
      exact ⟨i + 1, by rw [hi, Nat.pow_succ, Nat.mul_comm (2 ^ i) 2, ← Nat.mul_assoc, Nat.mul_comm w 2]⟩
    · exact ⟨0, by simp⟩

/-- **Trimming drops only padding**: a bucket holds the content it was sized from, whenever the
content fits the canvas. -/
theorem le_pow2 (n lo hi : Nat) (hlo : 1 ≤ lo) (hn : n ≤ hi) : n ≤ pow2 n lo hi := by
  have h2 : n ≤ lo * 2 ^ n := by
    have := Nat.lt_two_pow_self (n := n)
    calc n ≤ 1 * 2 ^ n := by omega
      _ ≤ lo * 2 ^ n := Nat.mul_le_mul_right _ hlo
  exact Nat.le_min.mpr ⟨pow2Go_ge n lo n h2, hn⟩

theorem content_le_ltBucket (tl : Nat) (h : tl ≤ lt) : tl ≤ ltBucket tl := by
  have := le_pow2 (max tl 1) 32 lt (by decide) (by simp only [lt] at h ⊢; omega)
  unfold ltBucket; omega

theorem content_le_lyBucket (yl : Nat) (h : yl < ly) : yl + 1 ≤ lyBucket yl := by
  have := le_pow2 (min (yl + 1) ly) 16 ly (by decide) (Nat.min_le_right _ _)
  unfold lyBucket; simp only [ly] at h this ⊢; omega

theorem content_le_lpBucket (pl : Nat) (h : pl ≤ lp) : pl ≤ lpBucket pl := by
  have := le_pow2 (max pl 1) 16 lp (by decide) (by simp only [lp] at h ⊢; omega)
  unfold lpBucket; omega

/-- `min (lo·2^i) (lo·2^k) = lo·2^(min i k)`. -/
theorem min_mul_pow (lo i k : Nat) : min (lo * 2 ^ i) (lo * 2 ^ k) = lo * 2 ^ (min i k) := by
  rcases Nat.le_total i k with hik | hki
  · have : lo * 2 ^ i ≤ lo * 2 ^ k := Nat.mul_le_mul_left _ (Nat.pow_le_pow_right (by decide) hik)
    rw [Nat.min_eq_left this, Nat.min_eq_left hik]
  · have : lo * 2 ^ k ≤ lo * 2 ^ i := Nat.mul_le_mul_left _ (Nat.pow_le_pow_right (by decide) hki)
    rw [Nat.min_eq_right this, Nat.min_eq_right hki]

/-- A bucket is `lo · 2^j` for some `j ≤ k`, when the cap is `lo · 2^k`. -/
theorem pow2_shape (n lo k : Nat) : ∃ j, j ≤ k ∧ pow2 n lo (lo * 2 ^ k) = lo * 2 ^ j := by
  obtain ⟨i, hi⟩ := pow2Go_pow n lo n
  exact ⟨min i k, Nat.min_le_right _ _, by unfold pow2; rw [hi, min_mul_pow]⟩

/-- **`Lt' ∈ 2^[5,10]`.** -/
theorem ltBucket_shape (tl : Nat) : ∃ j, j ≤ 5 ∧ ltBucket tl = 2 ^ (5 + j) := by
  obtain ⟨j, hj, h⟩ := pow2_shape (max tl 1) 32 5
  exact ⟨j, hj, by unfold ltBucket; rw [show lt = 32 * 2 ^ 5 by decide, h, Nat.pow_add]⟩

/-- **`Ly' ∈ 2^[4,9]`.** -/
theorem lyBucket_shape (yl : Nat) : ∃ j, j ≤ 5 ∧ lyBucket yl = 2 ^ (4 + j) := by
  obtain ⟨j, hj, h⟩ := pow2_shape (min (yl + 1) ly) 16 5
  refine ⟨j, hj, ?_⟩
  unfold lyBucket
  rw [show (16 : Nat) * 2 ^ 5 = ly by decide] at h
  rw [h, Nat.pow_add]

/-- **`Lp' ∈ 2^[4,8]`.** -/
theorem lpBucket_shape (pl : Nat) : ∃ j, j ≤ 4 ∧ lpBucket pl = 2 ^ (4 + j) := by
  obtain ⟨j, hj, h⟩ := pow2_shape (max pl 1) 16 4
  exact ⟨j, hj, by unfold lpBucket; rw [show lp = 16 * 2 ^ 4 by decide, h, Nat.pow_add]⟩

/-- Every collated row has exactly the canvas's length. -/
theorem collateAt_rows {U : Universe} {lt' ly' lp' K : Nat} {batch : List Assembled} {b : Batch}
    (h : collateAt U lt' ly' lp' K batch = .ok b) :
    (∀ r ∈ b.target, r.length = lt') ∧ (∀ r ∈ b.proof, r.length = ly') ∧
    (∀ r ∈ b.premise, r.length = K) := by
  unfold collateAt at h
  split at h
  · cases h
  · cases h
    refine ⟨?_, ?_, ?_⟩ <;> intro r hr <;> simp only [List.mem_map] at hr <;>
      obtain ⟨a, _, rfl⟩ := hr <;> exact padTo_length _ _ _

end Scmd.Assembly
