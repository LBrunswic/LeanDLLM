import Core.Core
import Scmd.Assembly
import Scmd.Assembly.External
import Scmd.Assembly.Shard
import Scmd.Evidence.DiffCommon

/-!
# Evidence.DiffAssembly — the assembler's Python against `Scmd.Assembly.load` / `collate`, primitives tabled

**What is compared.** `tools/evidence/diff_assembly.py` runs the gen-1 source the training and draw processes
build (`RunSpec.load(configs/pilot40m-v6.toml)`, `V5eSource.from_host`; `~/LeanDLLM-lp2`, `v6/gen1` @ `47b70ba`),
with the four primitives `Scmd.Assembly` keeps as parameters RECORDED at every call (`Rng.derive` = `rng.derive`,
`Rng.perm` = `random.Random(s).shuffle`'s position permutation, `Draws.distractors` = `DrawPool.draw`,
`Draws.inject` = `draw_injection`), and dumps for each sampled load the example, the universe entries the load
reads, the arm, the tables, and what Python produced: the assembled load (`L`) and the collated batch (`B`):

* training micro-batches taken from the REAL epoch order (`IndexStream` with the run's K keys) at the run seed;
* the draw path: the one-row SAMPLING batch `v5e-draw` assembles at the eval load `(20261004, 0)` for held-out
  rows (`v5e_draw._batch_on` collates `[a] * b`; the harness also checks the replicated rows equal the one-row
  batch's).

**The two links.**

* `LoadLink P` — the assembly-level probe: a request `(seed, epoch, row)` answers the assembled load's fields
  (`k`, target, proof, premises, roles, handles, slot constants, tiers), or a refusal. Model: `Scmd.Assembly.load`
  on the shard row, at the tabled `P`. The text controls read `(proof, |slot_consts|)` of exactly this load
  (`ControlIsAssemblyClaim`, `ScmdReal.Evidence.DiffAssembly.control_of_link`).
* `Scmd.Assembly.External.AssemblyLink P` (= `ProbeLink`) — the batch-level probe the package already states,
  whose log was empty: a `.load` request answers `batchOf P` — `collate` of the loads. The training micro-batches
  and the draw batches are its observations (`StreamIsAssemblyClaim`, `DrawIsAssemblyClaim`).

**What the tables do and do not say.** `Dump.params` instantiates `Rng`, `Draws`, `Universe`, `Arm` and the shard
from the dump. The primitive tables agree with Python's primitives at exactly the points Python queried; off
them they answer a default (`0`, `[]`, an empty injection), which can only make Lean's answer differ. The
example and universe entries are additionally re-decoded by `Scmd.Assembly.Shard` from the shard's BYTES
(`Smoke/DiffAssembly.lean`, `crossCheck`), so the model's data is the shard's, not Python's transcription of it.

No Mathlib, no `import Lean`.
-/

namespace Scmd.Evidence.DiffAssembly
open Scmd.Assembly Scmd.Evidence

/-! ## The dump -/

/-- One universe entry: whether the constant has a slot view, and (for a slot constant) its view, D1, role, own
length. A showable constant that is not a slot of any sampled load carries an empty view. -/
structure UEntry where
  showable : Bool
  view : List Cell
  d1 : List Nat
  role : Nat
  ownLen : Nat
  deriving Repr, DecidableEq

/-- What Python produced for one load. -/
structure AsmObs where
  k : Nat
  target : List Nat
  proof : List Nat
  premises : List (List Nat)
  role : List Nat
  handle : List Int
  slotConsts : List Nat
  tiers : List Char
  deriving Repr, DecidableEq

/-- The tier letter `diff_assembly.py` writes (`t[0]` of `"gold"`, `"distractor"`, `"context"`). -/
def SlotTier.letter : SlotTier → Char
  | .gold => 'g' | .distractor => 'd' | .context => 'c'

def AsmObs.ofAssembled (a : Assembled) : AsmObs :=
  { k := a.k, target := a.target, proof := a.proof, premises := a.premises, role := a.role, handle := a.handle,
    slotConsts := a.slotConsts, tiers := a.tiers.map SlotTier.letter }

/-- One batch observation: the request and the batch (`none`: Python refused). -/
structure BatchRec where
  kind : String
  seed : Nat
  epoch : Nat
  rows : List Nat
  sampling : Bool
  batch : Option Batch
  deriving Repr

structure Dump where
  arm : Arm
  univ : List (Nat × UEntry)
  derive : List ((String × List Nat) × Nat)
  perm : List ((Nat × Nat) × List Nat)
  /-- seed ↦ (cT, gold, excl, limit, result) -/
  dist : List (Nat × (Nat × List Nat × List Nat × Nat × List Nat))
  /-- seed ↦ (shown, inTarget set, others set, H, handles, overflow) -/
  inj : List (Nat × (List Nat × List Nat × List Nat × Nat × List (Nat × Nat) × List Nat))
  examples : List (Nat × Example)
  loads : List ((Nat × Nat × Nat) × Option AsmObs)
  batches : List BatchRec

def Dump.empty : Dump := ⟨⟨[], true⟩, [], [], [], [], [], [], [], []⟩

/-- A cell as written: a token id, or `-(c+1)` for a hole on `c`. -/
def cellOf (x : Int) : Cell := if x < 0 then .hole (-x - 1).toNat else .tok x.toNat

def cellsOf (s : String) : Option (List Cell) := (intsOf s).map (·.map cellOf)

def pairsOf (s : String) : Option (List (Nat × Nat)) :=
  if s == "_" then some [] else (s.splitOn ";").mapM (fun p => match p.splitOn "," with
    | [a, b] => do pure (← natOf a, ← natOf b)
    | _ => none)

def batchOf? (fs : List String) : Option Batch :=
  match fs with
  | [lt, ly, lp, K, t, tm, p, pm, pr, pl, prm, ro, ha, ow, k] => do
    pure { lt := ← natOf lt, ly := ← natOf ly, lp := ← natOf lp, K := ← natOf K, target := ← natss t,
           targetMask := ← boolss tm, proof := ← natss p, proofMask := ← boolss pm, premise := ← natsss pr,
           premiseLen := ← natss pl, premiseMask := ← boolss prm, premiseRole := ← natss ro,
           slotHandle := ← intss ha, premiseOwnLen := ← natss ow, k := ← natsOf k }
  | _ => none

/-- Add one record line to the dump (`none`: the line does not parse). -/
def Dump.add (d : Dump) (l : String) : Option Dump :=
  match fields l with
  | ["A", core, shown] => do
    let cs ← intsOf core
    pure { d with arm := { core := cs.map (fun x => if x < 0 then none else some x.toNat), coreShown := shown == "1" } }
  | ["U", c, sh, v, d1, ro, ow] => do
    let e : UEntry := { showable := sh == "1", view := ← cellsOf v, d1 := ← natsOf d1, role := ← natOf ro,
                        ownLen := ← natOf ow }
    pure { d with univ := (← natOf c, e) :: d.univ }
  | ["D", dom, parts, v] => do pure { d with derive := ((dom, ← natsOf parts), ← natOf v) :: d.derive }
  | ["P", s, n, p] => do pure { d with perm := ((← natOf s, ← natOf n), ← natsOf p) :: d.perm }
  | ["X", s, ct, g, e, lim, r] => do
    pure { d with dist := (← natOf s, (← natOf ct, ← natsOf g, ← natsOf e, ← natOf lim, ← natsOf r)) :: d.dist }
  | ["I", s, sh, it, ot, h, hd, ov] => do
    pure { d with inj := (← natOf s, (← natsOf sh, ← natsOf it, ← natsOf ot, ← natOf h, ← pairsOf hd, ← natsOf ov))
                          :: d.inj }
  | ["E", r, c, w, d1, t, p] => do
    let x : Example := { const := ← natOf c, w := ← natsOf w, d1 := ← natsOf d1, target := ← cellsOf t,
                         proof := ← cellsOf p }
    pure { d with examples := (← natOf r, x) :: d.examples }
  | ["L", s, e, r, "refused"] => do pure { d with loads := ((← natOf s, ← natOf e, ← natOf r), none) :: d.loads }
  | ["L", s, e, r, "ok", k, t, p, pr, ro, ha, sc, ti] => do
    let o : AsmObs := { k := ← natOf k, target := ← natsOf t, proof := ← natsOf p, premises := ← natss pr,
                        role := ← natsOf ro, handle := ← intsOf ha, slotConsts := ← natsOf sc,
                        tiers := if ti.isEmpty then [] else (ti.splitOn ",").map (fun x => x.toList.headD '?') }
    pure { d with loads := ((← natOf s, ← natOf e, ← natOf r), some o) :: d.loads }
  | "B" :: kind :: s :: e :: rows :: smp :: st :: rest => do
    let b ← if st == "ok" then (batchOf? rest).map some else if st == "refused" then some none else none
    pure { d with batches := { kind, seed := ← natOf s, epoch := ← natOf e, rows := ← natsOf rows,
                               sampling := smp == "1", batch := b } :: d.batches }
  | _ => none

/-! ## The parameters the dump instantiates -/

/-- A lookup table over constants, as an array indexed by constant id. -/
def univArray (xs : List (Nat × UEntry)) : Array (Option UEntry) :=
  let n := xs.foldl (fun m p => max m p.1) 0 + 1
  xs.foldl (fun a (c, e) => a.set! c (some e)) (Array.replicate n none)

def Dump.rng (d : Dump) : Rng where
  derive := fun dom parts => UInt64.ofNat ((d.derive.lookup (dom, parts)).getD 0)
  perm := fun s n => (d.perm.lookup (s.toNat, n)).getD []

/-- The order-and-duplicate-free form `draw_injection` reads its two set arguments in (`index.py:30-49` sorts
`set(in_target) - shown` and `set(others) - shown - in_target`: a function of the SETS). -/
def normSet (xs : List Nat) : List Nat := xs.eraseDups.mergeSort (fun a b => decide (a ≤ b))

def Dump.draws (d : Dump) : Draws where
  distractors := fun s cT gold excl limit =>
    match d.dist.lookup s.toNat with
    | some (c, g, e, l, r) => if c = cT ∧ g = gold ∧ e = normSet excl ∧ l = limit then r else []
    | none => []
  inject := fun s sh it o H =>
    match d.inj.lookup s.toNat with
    | some (sh', it', o', H', hd, ov) =>
      if sh' = sh ∧ it' = normSet it ∧ o' = normSet o ∧ H' = H then { handle := hd, overflow := ov }
      else { handle := [], overflow := [] }
    | none => { handle := [], overflow := [] }

def Dump.universe (d : Dump) : Universe :=
  let a := univArray d.univ
  { view := fun c => match a.getD c none with
      | some e => if e.showable then some e.view else none
      | none => none
    d1 := fun c => match a.getD c none with | some e => e.d1 | none => []
    role := fun c => match a.getD c none with | some e => e.role | none => 0
    ownLen := fun c => match a.getD c none with | some e => e.ownLen | none => 0 }

def Dump.params (d : Dump) : Scmd.Assembly.External.Params :=
  { R := d.rng, D := d.draws, U := d.universe, A := d.arm, shard := fun r => d.examples.lookup r }

/-! ## The assembly-level probe and its link -/

/-- The request: `(seed, epoch, row)`; the answer: the assembled load's fields, or a refusal. -/
abbrev loadSurface : Core.Surface := { Input := Nat × Nat × Nat, Obs := Option AsmObs }

def loadActuator : Core.Actuator loadSurface :=
  { id := "scmd.data.view.assemble2.V5eAssembler.assemble via tools/evidence/diff_assembly.py", channel := .script,
    admits := fun _ => true }

/-- The model's answer: `load` on the shard row (a row the shard lacks refuses). -/
def predictLoad (P : Scmd.Assembly.External.Params) (i : Nat × Nat × Nat) : Option AsmObs :=
  match P.shard i.2.2 with
  | none => none
  | some x => match load P.R P.D P.U P.A x i.1 i.2.1 i.2.2 with
    | .ok a => some (AsmObs.ofAssembled a)
    | .error _ => none

def loadModel (P : Scmd.Assembly.External.Params) : Core.Model loadSurface :=
  { MState := Unit, predict := fun _ i => predictLoad P i, next := fun _ _ => (), near := fun _ p o => decide (p = o) }

def loadDomain : Core.Domain loadSurface := fun _ => true

/-- **The assembly-level link**: the assembler's code answers `load` at `P`, field for field, refusal for refusal. -/
def LoadLink (P : Scmd.Assembly.External.Params) (E : Core.External loadSurface) : Prop :=
  Core.Link E (loadModel P) loadDomain (fun _ _ => True)

/-- **Transfer**: under the link, a real answer is the model's. -/
theorem load_real {P : Scmd.Assembly.External.Params} {E : Core.External loadSurface} (hL : LoadLink P E)
    {s s' : E.State} {i : Nat × Nat × Nat} {o : Option AsmObs} (hstep : E.step s i o s') : o = predictLoad P i := by
  have ⟨hn, _⟩ := hL s () i o s' rfl trivial hstep
  exact (of_decide_eq_true hn).symm

theorem replayLoad_map (P : Scmd.Assembly.External.Params) (ms : Unit) (xs : List (Core.Observation loadSurface)) :
    Core.replay (loadModel P) loadDomain ms xs = xs.map (Core.classify (loadModel P) loadDomain ()) := by
  induction xs generalizing ms with
  | nil => rfl
  | cons x xs ih => exact congrArg (List.cons _) (ih _)

def Dump.loadLog (d : Dump) : List (Core.Observation loadSurface) :=
  (d.loads.reverse.zip (List.range d.loads.length)).map (fun ((i, o), n) => { n, input := i, obs := o })

/-! ## The batch-level probe (`Scmd.Assembly.External`'s own surface) -/

/-- A batch record as an observation of the package's probe (`Scmd.Assembly.External.surface`): a gen-1 request
(`configs/pilot40m-v6.toml`), the batch or `.refused`. -/
def BatchRec.obs (b : BatchRec) (n : Nat) : Core.Observation Scmd.Assembly.External.surface :=
  { n, input := .load { config := Scmd.Assembly.External.gen1Config, seed := b.seed, epoch := b.epoch, rows := b.rows,
                        sampling := b.sampling },
    obs := match b.batch with | some x => .batch x | none => .refused }

def Dump.batchLog (d : Dump) (kind : String) : List (Core.Observation Scmd.Assembly.External.surface) :=
  let bs := d.batches.reverse.filter (·.kind == kind)
  (bs.zip (List.range bs.length)).map (fun (b, n) => b.obs n)

theorem replayBatch_map (P : Scmd.Assembly.External.Params) (ms : Unit)
    (xs : List (Core.Observation Scmd.Assembly.External.surface)) :
    Core.replay (Scmd.Assembly.External.model P) Scmd.Assembly.External.domain ms xs =
      xs.map (Core.classify (Scmd.Assembly.External.model P) Scmd.Assembly.External.domain ()) := by
  induction xs generalizing ms with
  | nil => rfl
  | cons x xs ih => exact congrArg (List.cons _) (ih _)

/-! ## The byte cross-check: the dump's inputs are the shard's -/

/-- `u_pos` as an array over constant ids, built in one pass over `ids.i64` (the FIRST position of each id, as
`UniverseFiles.pos`'s `find?` returns it). -/
def posArray (G : Scmd.Assembly.Shard.UniverseFiles) : Array (Option Nat) :=
  let n := Scmd.Assembly.Shard.i64Count G.ids
  let top := (List.range n).foldl (fun m j => max m (Scmd.Assembly.Shard.u64At G.ids (8 * j))) 0 + 1
  (List.range n).foldl (fun a j =>
    let c := Scmd.Assembly.Shard.u64At G.ids (8 * j)
    match a.getD c none with
    | some _ => a
    | none => a.set! c (some j)) (Array.replicate top none)

/-- `universeOf G`'s fields at a constant, through a position table. With `pos = posArray G` this is
`Scmd.Assembly.Shard.universeOf G`'s definition with `G.pos` replaced by the table lookup. -/
def entryAt (G : Scmd.Assembly.Shard.UniverseFiles) (pos : Array (Option Nat)) (c : Nat) :
    Option (List Cell) × List Nat × Nat × Nat :=
  open Scmd.Assembly.Shard in
  let p := pos.getD c none
  (do let j ← p; cells (← ragged G.viewOff G.view j) (← ragged G.viewHolesOff G.viewHoles j),
   ((p >>= ragged G.d1Off G.d1 >>= nats).getD []),
   (match p with | some j => byteAt G.role j | none => 0),
   (match p >>= ragged G.segsOff G.segs with
    | some (_ :: e :: _) => e.toNat
    | _ => match p >>= ragged G.viewOff G.view with | some v => v.length | none => 0))

/-- A dumped universe entry agrees with the bytes: its showability, and (when it carries a view) the view, D1,
role and own length. -/
def UEntry.agrees (e : UEntry) (b : Option (List Cell) × List Nat × Nat × Nat) : Bool :=
  e.showable == b.1.isSome &&
    (e.view.isEmpty || (some e.view == b.1 && e.d1 == b.2.1 && e.role == b.2.2.1 && e.ownLen == b.2.2.2))

/-- @mirror the harness's output on node1. -/
def dumpPath : String := "/data/scmd/scratch/lp2-evidence/assembly/dump.tsv"
/-- @mirror the pinned shard directory (`Scmd.View.pinnedShardDir`). -/
def shardDir : String := Scmd.Assembly.External.pinnedShardDir

end Scmd.Evidence.DiffAssembly
