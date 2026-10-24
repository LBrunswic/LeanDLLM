import Core.Core
import Scmd.Assembly
import Scmd.Evidence.DiffCommon
import Scmd.Evidence.DiffAssembly

/-!
# Evidence.DiffDepsRemoved — `ScmdReal.Gpu.DrawDepsRemovedClaim` (#34) as a replayed link

**The External.** The one-row sampling batch `v5e-draw --ablation deps_removed` assembles for a target at the eval
load: `V5eSource.from_host(..., ablation=DepsRemoved(acknowledged=True))` (`scmd/eval/v5e_cli.py:87-111`),
`src.asm.assemble(row, seed=20261004, epoch=0)`, `src.collate([a], sampling=True)` (`v5e_draw._batch_on`), run by
`tools/evidence/diff_assembly.py --ablation deps_removed` over a sample of held-out rows. The observation is the
batch's `proof_mask`.

**The model** predicts the withheld proof (`collate_v5e`'s `allow_ablation = "deps_removed"`: all `<pad>`, mask off,
`scmd/data/view/assemble2.py:609-650`) — one row of `Ly` falses — with a tolerance that accepts any all-false mask
(the claim's formula; the canvas length is the sampling canvas's, which the claim does not constrain).

**The link** (`DepsRemovedLink`) is a premise; `ScmdReal.Evidence.DiffAssembly.depsRemoved_of_link` turns it into
the claim for the Streams field that is the External's function. Status: `Smoke/DiffDepsRemoved.lean`.

No Mathlib, no `import Lean`.
-/

namespace Scmd.Evidence.DiffDepsRemoved
open Scmd.Evidence

abbrev surface : Core.Surface := { Input := Nat × Nat × Nat, Obs := List (List Bool) }

def actuator : Core.Actuator surface :=
  { id := "v5e-draw --ablation deps_removed one-row batch via tools/evidence/diff_assembly.py", channel := .script,
    admits := fun _ => true }

/-- The mask is all off. -/
def allOff (m : List (List Bool)) : Bool := m.all (·.all (· == false))

def model : Core.Model surface :=
  { MState := Unit, predict := fun _ _ => [List.replicate Scmd.Geometry.ly false], next := fun _ _ => (),
    near := fun _ _ o => allOff o }

def domain : Core.Domain surface := fun _ => true

def DepsRemovedLink (E : Core.External surface) : Prop := Core.Link E model domain (fun _ _ => True)

/-- Under the link, every real answer's mask is all off. -/
theorem allOff_of_link {E : Core.External surface} (hL : DepsRemovedLink E) {s s' : E.State} {i : Nat × Nat × Nat}
    {o : List (List Bool)} (hstep : E.step s i o s') : allOff o = true :=
  (hL s () i o s' rfl trivial hstep).1

/-- The batch records of a deps_removed dump as observations (a refused load has no mask and is skipped: it is
not a batch the draw scores). -/
def observations (d : Scmd.Evidence.DiffAssembly.Dump) : List (Core.Observation surface) :=
  let bs := (d.batches.reverse.filter (·.kind == "draw")).filterMap (fun b => b.batch.map (fun x => (b, x)))
  (bs.zip (List.range bs.length)).map (fun ((b, x), n) =>
    { n, input := (b.seed, b.epoch, b.rows.headD 0), obs := x.proofMask })

theorem replay_map (ms : Unit) (xs : List (Core.Observation surface)) :
    Core.replay model domain ms xs = xs.map (Core.classify model domain ()) := by
  induction xs generalizing ms with
  | nil => rfl
  | cons x xs ih => exact congrArg (List.cons _) (ih _)

/-- @mirror the harness's output on node1. -/
def dumpPath : String := "/data/scmd/scratch/lp2-evidence/deps_removed/dump.tsv"

end Scmd.Evidence.DiffDepsRemoved
