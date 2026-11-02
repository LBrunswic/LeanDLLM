import ScmdReal.Gpu
import Scmd.Evidence.DiffCheckpoint

/-!
# Evidence.DiffPopulation — `ScmdReal.Gpu.StreamDrawsPopulationClaim` (#13) as a replayed link

**The External.** The training stream's epoch: the rows a real `IndexStream` iterates in one epoch
(`IndexStream._index`, `scmd/train/loop.py:663-690`), built as `run.py:2985-3019` builds it for the population's
universe — A0 (`data.split` = the five v6 slices) over the source's train universe, A1 over `_family_universe`
(`train_families = mathlib,init,std`, `scmd/train/run.py:3136-3152`) — with the run's K keys and `micro_batch`.
`tools/evidence/diff_checkpoint.py` writes each (population, epoch)'s rows (`O`) and, for every view row, its side
in each slice (`assignment_by_id` through the row's const) and its family (`module_root_v1`) (`R`).

**The model** predicts `Population.universe V sub p phase` with `V` the view's rows from `R`, and the tolerance is
multiset equality (`mergeSort` both sides): the epoch iterates exactly the population's rows, each once. That is
stronger than the claim's membership, which `members_of_link` derives.

Not in the sample: A1b (`sub` is a sha256 subsample, a parameter here — replaying it would table the answer) and A8
(the curriculum's phase universes; its stream is `PhasedIndexStream`). **So the link's DOMAIN is A0's and A1's
populations** (`observedPops`): an epoch of an A1b or A8 population is outside it, and the transfer
(`members_of_link`) gives `StreamDrawsPopulationClaim` for the stream RESTRICTED to those two populations
(`Streams.onPops`), never for A1b's or A8's.
-/

noncomputable section

namespace ScmdReal.Evidence.DiffPopulation
open ScmdReal.Gpu

abbrev surface : Core.Surface := { Input := Population × Nat, Obs := List Nat }

def actuator : Core.Actuator surface :=
  { id := "scmd.train.loop.IndexStream epoch rows via tools/evidence/diff_checkpoint.py", channel := .script,
    admits := fun _ => true }

def sortN (xs : List Nat) : List Nat := xs.mergeSort (fun a b => decide (a ≤ b))

def model (V : ViewRows) (sub : Nat → Nat → List Nat → List Nat) : Core.Model surface :=
  { MState := Unit, predict := fun _ i => i.1.universe V sub i.2, next := fun _ _ => (),
    near := fun _ p o => sortN o == sortN p }

/-- The two populations the dump carries (A0's and A1's launches). -/
def a0 : Population := { split := v6Slices }
def a1 : Population := { split := v6Slices, trainFamilies := ["mathlib", "init", "std"] }

/-- The populations observed. -/
def observedPops : List Population := [a0, a1]

/-- **The domain: an epoch of A0's or A1's population** — not A1b's, not A8's. -/
def domain : Core.Domain surface := fun i => observedPops.contains i.1

/-- A stream restricted to some populations: every other population's attempts carry no rows. -/
def _root_.ScmdReal.Gpu.Streams.onPops (St : Streams) (ps : List Population) : Streams :=
  { St with rows := fun p seed a => if ps.contains p then St.rows p seed a else [] }

/-- **The population link**: an epoch of the stream iterates exactly the population's universe (as a multiset). -/
def PopulationLink (V : ViewRows) (sub : Nat → Nat → List Nat → List Nat) (E : Core.External surface) : Prop :=
  Core.Link E (model V sub) domain (fun _ _ => True)

/-- Under the link, every row an epoch iterates is in the population's universe. -/
theorem mem_of_link {V : ViewRows} {sub : Nat → Nat → List Nat → List Nat} {E : Core.External surface}
    (hL : PopulationLink V sub E) {s s' : E.State} {p : Population} {ph : Nat} {o : List Nat}
    (hp : observedPops.contains p = true) (hstep : E.step s (p, ph) o s') : ∀ r ∈ o, r ∈ p.universe V sub ph := by
  intro r hr
  have ⟨hn, _⟩ := hL s () (p, ph) o s' hp trivial hstep
  have h : sortN o = sortN (p.universe V sub ph) := by simpa [model] using hn
  have : r ∈ sortN o := by simpa [sortN, List.mem_mergeSort] using hr
  rw [h] at this
  simpa [sortN, List.mem_mergeSort] using this

/-- **The claim from the link, on the populations observed**: if every A0/A1 attempt's rows are among the rows of an
epoch the stream iterated at the attempt's phase (the External's observation for that population and phase), the
stream RESTRICTED to A0's and A1's populations (`St.onPops observedPops`) draws the population. Nothing follows for
A1b or A8. -/
theorem members_of_link (St : Streams) (V : ViewRows) (sub : Nat → Nat → List Nat → List Nat)
    (phaseAt : Population → Nat → Nat → Nat) {E : Core.External surface} (hL : PopulationLink V sub E)
    (hE : ∀ p ∈ observedPops, ∀ seed a, ∃ o s s', E.step s (p, phaseAt p seed a) o s' ∧
      ∀ mb ∈ St.rows p seed a, ∀ r ∈ mb, r ∈ o) :
    StreamDrawsPopulationClaim (St.onPops observedPops) V sub phaseAt := by
  intro p seed a mb hmb r hr
  by_cases hp : observedPops.contains p = true
  · simp only [Streams.onPops, hp, ↓reduceIte] at hmb
    obtain ⟨o, s, s', hst, hin⟩ := hE p (List.contains_iff_mem.1 hp) seed a
    exact mem_of_link hL hp hst r (hin mb hmb r hr)
  · simp only [Streams.onPops, hp, Bool.false_eq_true, ↓reduceIte] at hmb
    cases hmb

/-- A1b's and A8's populations are outside the link's domain. -/
theorem domain_excludes {p : Population} (h : p ≠ a0) (h' : p ≠ a1) (ph : Nat) : domain (p, ph) = false := by
  simp [domain, observedPops, h, h']

/-- The view's rows from the dump's `R` lines (sides in `v6Slices` order). -/
def viewRows (d : Scmd.Evidence.DiffCheckpoint.Dump) : ViewRows :=
  let n := d.rows.foldl (fun m x => max m (x.1 + 1)) 0
  let a : Array (String × String) := d.rows.foldl (fun a (r, sd, f) => a.set! r (sd, f)) (Array.replicate n ("", "-"))
  { n,
    trainSide := fun r s => match v6Slices.idxOf? s with
      | some k => ((a.getD r ("", "-")).1.toList[k]?) == some 't'
      | none => false,
    family := fun r => let f := (a.getD r ("", "-")).2; if f == "-" then none else some f }

theorem a0_is_pilot : a0 = (pilotLaunch []).population := rfl
theorem a1_is_a1 : a1 = (a1Launch []).population := rfl

def popOf (name : String) : Population := if name == "a1" then a1 else a0

/-- The (unused by A0/A1) subsample parameter, the identity. -/
def noSub : Nat → Nat → List Nat → List Nat := fun _ _ xs => xs

end ScmdReal.Evidence.DiffPopulation
