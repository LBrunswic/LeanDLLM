import Core.Core
import Scmd.Assembly
import Scmd.Evidence.DiffCommon

/-!
# Evidence.DiffBuckets — `Assembly.EpochBucketsSerialClaim` (#9) as a replayed link

**The External.** `scmd.train.buckets.EpochBuckets(source.final_k)` (`~/LeanDLLM-lp2`, `v6/gen1` @ `47b70ba`,
`scmd/train/buckets.py:77-160`) as the training run drives it: a real `IndexStream` over the gen-1 train universe
(`configs/pilot40m-v6.toml`, 552,219 rows, `micro_batch = 8`, run seed 0) calls `many(epoch, index)` at each
`set_epoch` — epoch 0 in the forked pool, epoch 1 from the PREFETCH started at the end of epoch 0
(`scmd/train/loop.py:663-690`). `tools/evidence/diff_buckets.py` records every call and its answer
(`pooled.tsv`): the observation is the key list, the input `(epoch, rows)`.

**The model.** `rows.map (serialKey epoch)`, where `serialKey` is the in-process `final_k`, tabled by the same
harness serially in the parent process over every universe row (`serial.tsv`). Exact tolerance.

**The link** (`BucketsLink serialKey`) is a premise; `claim_of_link` gives `EpochBucketsSerialClaim serialKey pooled`
for the function the External computes. Its status is computed by `Smoke/DiffBuckets.lean` from the two files.
That `serialKey` is ITSELF `Scmd.Assembly.External.finalK` of the Lean assembly is the assembly harness's link
(`Scmd.Evidence.DiffAssembly`), sampled there; this file only says the pool changes nothing.

No Mathlib, no `import Lean`.
-/

namespace Scmd.Evidence.DiffBuckets

abbrev surface : Core.Surface := { Input := Nat × List Nat, Obs := List Nat }

def actuator : Core.Actuator surface :=
  { id := "scmd.train.buckets.EpochBuckets.many via tools/evidence/diff_buckets.py", channel := .script,
    admits := fun _ => true }

/-- One log line: `epoch TAB rows TAB keys`. -/
def parseLine (l : String) : Option (Nat × List Nat × List Nat) :=
  match Scmd.Evidence.fields l with
  | [e, rs, ks] => do pure (← Scmd.Evidence.natOf e, ← Scmd.Evidence.natsOf rs, ← Scmd.Evidence.natsOf ks)
  | _ => none

def observable : Core.Observable surface :=
  { id := "diff_buckets pooled.tsv line", instrument := actuator.id, channel := .script,
    read := fun bs => do
      let ls ← Scmd.Evidence.logLines bs
      match ls with
      | [l] => (parseLine l).map (fun x => x.2.2)
      | _ => none }

def model (serialKey : Nat → Nat → Nat) : Core.Model surface :=
  { MState := Unit, predict := fun _ i => i.2.map (serialKey i.1), next := fun _ _ => (),
    near := fun _ p o => decide (p = o) }

def domain : Core.Domain surface := fun _ => true

/-- **The link**: the pool's keys are the serial ones, call for call. A premise. -/
def BucketsLink (serialKey : Nat → Nat → Nat) (E : Core.External surface) : Prop :=
  Core.Link E (model serialKey) domain (fun _ _ => True)

/-- **The claim from the link.** -/
theorem claim_of_link {serialKey : Nat → Nat → Nat} {E : Core.External surface} (hL : BucketsLink serialKey E)
    (pooled : Nat → List Nat → List Nat) (hE : ∀ e rows, ∃ st st', E.step st (e, rows) (pooled e rows) st') :
    Scmd.Assembly.EpochBucketsSerialClaim serialKey pooled := by
  intro e rows
  obtain ⟨st, st', hst⟩ := hE e rows
  have ⟨hn, _⟩ := hL st () (e, rows) (pooled e rows) st' rfl trivial hst
  exact (of_decide_eq_true hn).symm

theorem replay_map (serialKey : Nat → Nat → Nat) (ms : Unit) (xs : List (Core.Observation surface)) :
    Core.replay (model serialKey) domain ms xs = xs.map (Core.classify (model serialKey) domain ()) := by
  induction xs generalizing ms with
  | nil => rfl
  | cons x xs ih => exact congrArg (List.cons _) (ih _)

/-- The serial table: per epoch, an array indexed by row (rows outside the universe hold 0, a value no K bucket
takes, so a pooled answer for such a row refutes). -/
structure Table where
  epochs : List (Nat × Array Nat)

def Table.key (T : Table) (e r : Nat) : Nat :=
  match T.epochs.lookup e with
  | some a => a.getD r 0
  | none => 0

/-- Build the table from `serial.tsv`'s parsed lines. -/
def Table.ofLines (xs : List (Nat × List Nat × List Nat)) : Table :=
  { epochs := xs.map (fun (e, rows, ks) =>
      let n := rows.foldl max 0 + 1
      (e, (rows.zip ks).foldl (fun a (r, k) => a.set! r k) (Array.replicate n 0))) }

/-- @mirror the harness's output directory on node1. -/
def logDir : String := "/data/scmd/scratch/lp2-evidence/buckets"

/-- A transcribed sanity table and log: two rows, two epochs. -/
def sanityTable : Table := Table.ofLines [(0, [3, 5], [32, 64]), (1, [3, 5], [16, 64])]
def sanityLog : List (Core.Observation surface) :=
  [{ n := 0, input := (0, [5, 3]), obs := [64, 32] }, { n := 1, input := (1, [3, 5]), obs := [16, 64] }]

theorem sanity_status :
    Core.status (Core.replay (model sanityTable.key) domain () sanityLog) = .corroborated := by decide

end Scmd.Evidence.DiffBuckets
