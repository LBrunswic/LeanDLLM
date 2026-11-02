import Core.Core
import Scmd.Assembly
import Scmd.Assembly.External
import Scmd.Evidence.DiffCommon

/-!
# Evidence.DiffCheckpoint — `Assembly.External.CheckpointPositionClaim` (#10) as a replayed link

**The External.** A fresh gen-1-view training run writing `<stem>.meta.json`'s `data_position` at each checkpoint
(`IndexStream.position`, `scmd/train/loop.py:742-745`, `scmd/train/ckpt.py:274-310`). The observations are the
WP-L smoke runs on the encode view (`/data/scmd/scratch/v6/wp-l-smoke`, `micro-v6` and its A1 sibling, run seed 0,
`micro_batch = 4`, `accum = 2`, `k_bucket`; 39 checkpoints of 5 fresh runs; the resumed `-cd1x` branch and the A8
curriculum run — whose `phase` `DataPosition` does not model — are outside the sample). Each is transcribed by
`tools/evidence/diff_checkpoint.py` (`C` lines) and re-read from the meta file by `Smoke/DiffCheckpoint.lean`.

**The model** is `positionAfter`, evaluated through `positionWith`: the same definition with the epoch order's
three list-indexing steps (`Rng.shuffle`'s `xs[j]?`, `chunksOf`'s `drop`/`take`) done on arrays, which is equal to
it (`positionWith_eq`, proved), and with the K keys a parameter `keyOf` instead of the Lean assembly's
`finalK P` (`order` IS `epochStream … (finalK P …)`, so `positionWith P.R H c (finalK P c.runSeed) = positionAfter P H
c`, proved). The replay instantiates `keyOf` at Python's serial `final_k` (`diff_buckets.py`'s `serial.tsv`),
`Rng.derive`/`Rng.perm` at the External's recorded primitives, and `Hash.sha256` at coreutils' `sha256sum` of the
exact bytes Lean's `indexDigest`/`bucketedDigest` build. So a corroboration here says: the run's recorded epoch,
cursor, examples seen, epoch seed AND sampler digest are Lean's closed forms and Lean's byte layout of the order,
given the keys; that the keys are Lean's `finalK` is the assembly harness's `LoadLink` (field `k`) and
`DiffBuckets`' link.

No Mathlib, no `import Lean`.
-/

namespace Scmd.Evidence.DiffCheckpoint
open Scmd.Assembly Scmd.Assembly.External Scmd.Evidence

/-! ## The epoch order on arrays, equal to the list definitions -/

/-- `Rng.shuffle` with the source list read as an array. -/
def shuffleA {α : Type} (R : Rng) (s : UInt64) (xs : List α) : List α :=
  let a := xs.toArray
  (R.perm s xs.length).filterMap (fun j => a[j]?)

theorem shuffleA_eq {α : Type} (R : Rng) (s : UInt64) (xs : List α) : shuffleA R s xs = R.shuffle s xs := by
  simp [shuffleA, Rng.shuffle]

/-- `chunksOf` with each chunk cut from an array. -/
def chunksOfA (mb : Nat) (rows : List Nat) : List (List Nat) × List Nat :=
  let a := rows.toArray
  let n := rows.length / mb
  ((List.range n).map (fun c => (a.extract (c * mb) (c * mb + mb)).toList), rows.drop (n * mb))

theorem chunksOfA_eq (mb : Nat) (rows : List Nat) : chunksOfA mb rows = chunksOf mb rows := by
  simp only [chunksOfA, chunksOf, Prod.mk.injEq, and_true]
  apply List.map_congr_left
  intro c _
  simp [List.extract]

def bucketedOrderA (R : Rng) (index keys : List Nat) (mb : Nat) (seed : UInt64) : List Nat :=
  let pairs := index.zip keys
  let ks := keys.eraseDups.mergeSort (fun a b => decide (a ≤ b))
  let parts := ks.map (fun k => chunksOfA mb ((pairs.filter (fun p => p.2 == k)).map Prod.fst))
  let full := parts.flatMap Prod.fst
  let tail := parts.flatMap Prod.snd
  (shuffleA R (R.derive domKBucketOrder [seed.toNat]) full).flatten ++ tail

theorem bucketedOrderA_eq (R : Rng) (index keys : List Nat) (mb : Nat) (seed : UInt64) :
    bucketedOrderA R index keys mb seed = bucketedOrder R index keys mb seed := by
  simp only [bucketedOrderA, bucketedOrder, chunksOfA_eq, shuffleA_eq]

def epochStreamA (R : Rng) (runSeed epoch : Nat) (univ : List Nat) (keyOf : Nat → Nat → Option Nat) (mb : Nat) :
    List Nat :=
  let s := epochSeed R runSeed epoch
  let index := shuffleA R s univ
  match index.mapM (keyOf epoch) with
  | some keys => bucketedOrderA R index keys mb s
  | none => index

theorem epochStreamA_eq (R : Rng) (runSeed epoch : Nat) (univ : List Nat) (keyOf : Nat → Nat → Option Nat)
    (mb : Nat) : epochStreamA R runSeed epoch univ keyOf mb = epochStream R runSeed epoch univ keyOf mb := by
  simp only [epochStreamA, epochStream, shuffleA_eq, bucketedOrderA_eq]
  rfl

/-- The epoch's order at keys `keyOf`. -/
def orderWith (R : Rng) (c : StreamCfg) (keyOf : Nat → Nat → Option Nat) (epoch : Nat) : List Nat :=
  if c.kBucket then epochStreamA R c.runSeed epoch c.univ keyOf c.microBatch
  else shuffleA R (epochSeed R c.runSeed epoch) c.univ

theorem orderWith_eq (P : Params) (c : StreamCfg) (epoch : Nat) :
    orderWith P.R c (finalK P c.runSeed) epoch = order P c epoch := by
  simp only [orderWith, order, epochStreamA_eq, shuffleA_eq]

def samplerShaWith (R : Rng) (H : Hash) (c : StreamCfg) (keyOf : Nat → Nat → Option Nat) (epoch : Nat) : String :=
  if c.kBucket then bucketedDigest H c.microBatch (orderWith R c keyOf epoch)
  else indexDigest H (orderWith R c keyOf epoch)

/-- `positionAfter` at keys `keyOf`, through the array forms. -/
def positionWith (R : Rng) (H : Hash) (c : StreamCfg) (keyOf : Nat → Nat → Option Nat) (s : Nat) : DataPosition :=
  let n := c.univ.length
  let e := epochAfter n c.eb s
  { epoch := e, epochSeed := (epochSeed R c.runSeed e).toNat, samplerIndexSha256 := samplerShaWith R H c keyOf e,
    cursor := cursorAfter n c.eb s, examplesSeen := examplesSeenAfter n c.eb s }

/-- **At the Lean assembly's own keys, `positionWith` is `positionAfter`.** -/
theorem positionWith_eq (P : Params) (H : Hash) (c : StreamCfg) (s : Nat) :
    positionWith P.R H c (finalK P c.runSeed) s = positionAfter P H c s := by
  simp only [positionWith, positionAfter, samplerShaWith, samplerIndexSha, orderWith_eq]

/-! ## The link -/

abbrev surface : Core.Surface := { Input := Nat, Obs := DataPosition }

def actuator : Core.Actuator surface :=
  { id := "a fresh training run's checkpoint meta data_position (IndexStream.position)", channel := .exec,
    admits := fun _ => true }

def model (R : Rng) (H : Hash) (c : StreamCfg) (keyOf : Nat → Nat → Option Nat) : Core.Model surface :=
  { MState := Unit, predict := fun _ s => positionWith R H c keyOf s, next := fun _ _ => (),
    near := fun _ p o => decide (p = o) }

def domain : Core.Domain surface := fun _ => true

/-- **The checkpoint link** at keys `keyOf`: the checkpoint after `s` steps records `positionWith … s`. -/
def CkptLink (R : Rng) (H : Hash) (c : StreamCfg) (keyOf : Nat → Nat → Option Nat) (E : Core.External surface) :
    Prop :=
  Core.Link E (model R H c keyOf) domain (fun _ _ => True)

/-- **The claim from the link**, at the Lean assembly's keys (`finalK P`), for the function the External records. -/
theorem claim_of_link {P : Params} {H : Hash} {c : StreamCfg} {E : Core.External surface}
    (hL : CkptLink P.R H c (finalK P c.runSeed) E) (recorded : Nat → DataPosition)
    (hE : ∀ s, ∃ st st', E.step st s (recorded s) st') : CheckpointPositionClaim P H c recorded := by
  intro s
  obtain ⟨st, st', hst⟩ := hE s
  have ⟨hn, _⟩ := hL st () s (recorded s) st' rfl trivial hst
  rw [← positionWith_eq]
  exact (of_decide_eq_true hn).symm

/-! ## The dump -/

structure CkptRec where
  run : String
  step : Nat
  pos : DataPosition
  univ : String
  mb : Nat
  accum : Nat
  seed : Nat
  kBucket : Bool
  metaPath : String
  deriving Repr

structure Dump where
  univs : List (String × List Nat) := []
  derive : List ((String × List Nat) × Nat) := []
  perm : List ((Nat × Nat) × List Nat) := []
  keys : List (Nat × List Nat × List Nat) := []
  ckpts : List CkptRec := []
  /-- `R` lines: row ↦ (sides, family) -/
  rows : List (Nat × String × String) := []
  /-- `O` lines: (population, epoch, rows) -/
  epochs : List (String × Nat × List Nat) := []

def Dump.add (d : Dump) (l : String) : Option Dump :=
  match fields l with
  | ["U", nm, rs] => do pure { d with univs := (nm, ← natsOf rs) :: d.univs }
  | ["D", dom, parts, v] => do pure { d with derive := ((dom, ← natsOf parts), ← natOf v) :: d.derive }
  | ["P", s, n, p] => do pure { d with perm := ((← natOf s, ← natOf n), ← natsOf p) :: d.perm }
  | ["K", e, rs, ks] => do pure { d with keys := (← natOf e, ← natsOf rs, ← natsOf ks) :: d.keys }
  | ["C", run, st, e, es, sha, cur, ex, u, mb, acc, sd, kb, m] => do
    pure { d with ckpts := { run, step := ← natOf st, univ := u, mb := ← natOf mb, accum := ← natOf acc,
                             seed := ← natOf sd, kBucket := kb == "1", metaPath := m,
                             pos := { epoch := ← natOf e, epochSeed := ← natOf es, samplerIndexSha256 := sha,
                                      cursor := ← natOf cur, examplesSeen := ← natOf ex } } :: d.ckpts }
  | ["R", r, sides, fam] => do pure { d with rows := (← natOf r, sides, fam) :: d.rows }
  | ["O", pop, e, rs] => do pure { d with epochs := (pop, ← natOf e, ← natsOf rs) :: d.epochs }
  | _ => none

def Dump.rng (d : Dump) : Rng where
  derive := fun dom parts => UInt64.ofNat ((d.derive.lookup (dom, parts)).getD 0)
  perm := fun s n => (d.perm.lookup (s.toNat, n)).getD []

/-- The keys as one array per epoch (a row the table lacks has no key). Built once: `keyOfTabs` reads it. -/
def Dump.keyTabs (d : Dump) : List (Nat × Array (Option Nat)) :=
  d.keys.map (fun (e, rs, ks) =>
    (e, (rs.zip ks).foldl (fun a (r, k) => a.set! r (some k)) (Array.replicate (rs.foldl max 0 + 1) none)))

/-- `keyOf epoch row` from the tables. -/
def keyOfTabs (tabs : List (Nat × Array (Option Nat))) (e r : Nat) : Option Nat :=
  match tabs.lookup e with
  | some a => a.getD r none
  | none => none

def CkptRec.cfg (x : CkptRec) (d : Dump) : StreamCfg :=
  { runSeed := x.seed, univ := (d.univs.lookup x.univ).getD [], kBucket := x.kBucket, microBatch := x.mb,
    accum := x.accum }

/-- A digest table as a `Hash` (a byte string it lacks hashes to `""`, which no recorded digest equals). -/
def hashOf (tab : List (ByteArray × String)) : Hash :=
  { sha256 := fun b => match tab.find? (fun p => p.1.data == b.data) with | some p => p.2 | none => "" }

/-- The bytes `indexDigest` hashes. -/
def indexBytes (index : List Nat) : ByteArray :=
  ("scmd/index/v1/" ++ byteorder ++ "/" ++ toString index.length ++ "/").toUTF8 ++ ⟨(index.flatMap u64le).toArray⟩

/-- The bytes `bucketedDigest` hashes, given the inner digest. -/
def bucketedBytes (mb : Nat) (inner : String) : ByteArray :=
  ("scmd/index/bucketed/v1/mb" ++ toString mb ++ "/" ++ inner).toUTF8

theorem indexDigest_bytes (H : Hash) (index : List Nat) : indexDigest H index = H.sha256 (indexBytes index) := rfl
theorem bucketedDigest_bytes (H : Hash) (mb : Nat) (index : List Nat) :
    bucketedDigest H mb index = H.sha256 (bucketedBytes mb (indexDigest H index)) := rfl

/-- @mirror the harness's output on node1. -/
def dumpPath : String := "/data/scmd/scratch/lp2-evidence/checkpoint/dump.tsv"

end Scmd.Evidence.DiffCheckpoint
