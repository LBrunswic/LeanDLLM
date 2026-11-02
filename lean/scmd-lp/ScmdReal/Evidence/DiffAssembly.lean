import ScmdReal.Gpu
import Scmd.Evidence.DiffAssembly
import Scmd.Evidence.DiffDecode
import Scmd.Evidence.DiffDepsRemoved

/-!
# Evidence.DiffAssembly (ScmdReal) — the GPU claims from the replayed assembly, decode and ablation links

`Scmd.Evidence.DiffAssembly`, `DiffDecode` and `DiffDepsRemoved` state the links the differential harnesses replay
(`Smoke/DiffAssembly.lean`, `Smoke/DiffDecode.lean`, `Smoke/DiffDepsRemoved.lean`). This file turns each into the
`ScmdReal.Gpu` claim it is evidence for, under the one coupling the GPU model cannot see: that the card's batches,
draw batches, control loads and decoded texts ARE what the probed Python code answers for the same request (the
training and draw processes run those entry points in-process — `V5eSource.__call__`, `v5e_draw._batch_on`,
`gold_text`, `V5eSource.decode` — so this is "the same code, called in another process", stated as a hypothesis
`hE` of each theorem, never assumed):

* `stream_of_link` — `StreamIsAssemblyClaim` from `Scmd.Assembly.External.AssemblyLink` (#12);
* `draw_of_link` — `DrawIsAssemblyClaim` from the same link (#17);
* `control_of_link` — `ControlIsAssemblyClaim` from `LoadLink` (#19);
* `decodeIsTok_of_link` — `DecodeIsTokClaim` from `DecodeLink` (#18);
* `depsRemoved_of_link` — `DrawDepsRemovedClaim` from `DepsRemovedLink` (#34).

The shard is the claims' total `ex : Nat → Example`; the probe's `Params.shard` is `some ∘ ex`.
-/

noncomputable section

namespace ScmdReal.Evidence.DiffAssembly
open Scmd.Assembly Scmd.Assembly.External
open ScmdReal.Gpu (Streams Setup StreamIsAssemblyClaim DrawIsAssemblyClaim ControlIsAssemblyClaim DecodeIsTokClaim
  DrawDepsRemovedClaim)

/-- The probe's parameters at the claims' primitives and total shard. -/
def paramsOf (R : Rng) (D : Draws) (U : Universe) (A : Scmd.Assembly.Arm) (ex : Nat → Example) : Params :=
  { R, D, U, A, shard := fun r => some (ex r) }

/-- `batchOf` at a total shard is the claims' do-block. -/
theorem batchOf_total (R : Rng) (D : Draws) (U : Universe) (A : Scmd.Assembly.Arm) (ex : Nat → Example) (i : LoadInput) :
    batchOf (paramsOf R D U A ex) i =
      (do let xs ← i.rows.mapM (fun r => load R D U A (ex r) i.seed i.epoch r); collate U xs i.sampling) := by
  simp only [batchOf, paramsOf]
  cases i.rows.mapM (fun r => load R D U A (ex r) i.seed i.epoch r) <;> rfl

/-- The gen-1 request for `rows` at `(seed, epoch)`. -/
def req (seed epoch : Nat) (rows : List Nat) (sampling : Bool) : LoadInput :=
  { config := gen1Config, seed := seed, epoch := epoch, rows := rows, sampling := sampling }

/-- A probe observation of a batch is the model's batch, under the link. -/
theorem batch_of_step {P : Params} {E : Core.External Scmd.Assembly.External.surface} (hL : AssemblyLink P E)
    {s s' : E.State} {i : LoadInput} {b : Batch} (hD : Scmd.Assembly.External.domain (.load i) = true)
    (hstep : E.step s (.load i) (.batch b) s') :
    batchOf P i = .ok b := by
  have h := load_real hL hD hstep
  cases hb : batchOf P i with
  | error e => rw [hb] at h; cases h
  | ok b' => rw [hb] at h; cases h; rfl

private theorem mapM_ok_of {α β ε : Type} (f : α → Except ε β) :
    ∀ (xs : List α) (ys : List β), xs.length = ys.length →
      (∀ j (h₁ : j < xs.length) (h₂ : j < ys.length), f xs[j] = .ok ys[j]) → xs.mapM f = .ok ys
  | [], [], _, _ => rfl
  | [], _ :: _, h, _ => by cases h
  | _ :: _, [], h, _ => by cases h
  | x :: xs, y :: ys, hl, h => by
    have h0 : f x = .ok y := h 0 (by simp) (by simp)
    have hr := mapM_ok_of f xs ys (by simpa using hl) (fun j h₁ h₂ => by
      have := h (j + 1) (by simp only [List.length_cons]; omega) (by simp only [List.length_cons]; omega)
      simpa only [List.getElem_cons_succ] using this)
    rw [List.mapM_cons, h0, hr]
    rfl

/-- **#12 from the probe's link.** If, for every attempt, the card's micro-batch `j` is what the probed assembly
code answers to the training request for rows `j` (non-empty) at the run seed and the attempt's epoch, the
stream's batches are the Lean assembly's. -/
theorem stream_of_link (St : Streams) (R : Rng) (D : Draws) (U : Universe) (A : Scmd.Assembly.Arm) (ex : Nat → Example)
    (epochAt : ScmdReal.Gpu.Population → Nat → Nat → Nat) {E : Core.External Scmd.Assembly.External.surface}
    (hL : AssemblyLink (paramsOf R D U A ex) E)
    (hE : ∀ p seed a, (St.rows p seed a).length = (St.batches p seed a).length ∧
      ∀ j (h₁ : j < (St.rows p seed a).length) (h₂ : j < (St.batches p seed a).length),
        (St.rows p seed a)[j] ≠ [] ∧ ∃ s s', E.step s
          (.load (req seed (epochAt p seed a) (St.rows p seed a)[j] false)) (.batch (St.batches p seed a)[j]) s') :
    StreamIsAssemblyClaim St R D U A ex epochAt := by
  intro p seed a
  obtain ⟨hl, hj⟩ := hE p seed a
  apply mapM_ok_of _ _ _ hl
  intro j h₁ h₂
  obtain ⟨hne, s, s', hst⟩ := hj j h₁ h₂
  have hD : Scmd.Assembly.External.domain (.load (req seed (epochAt p seed a) (St.rows p seed a)[j] false)) = true := by
    simp [Scmd.Assembly.External.domain, req, hne]
  have hb := batch_of_step hL hD hst
  rw [batchOf_total] at hb
  simpa only [req] using hb

/-- **#17 from the probe's link.** If the draw's one-row batch is what the probed code answers to the sampling
request `[row]` at `(load_seed, load_epoch)`, it is the Lean assembly's. -/
theorem draw_of_link (St : Streams) (R : Rng) (D : Draws) (U : Universe) (A : Scmd.Assembly.Arm) (ex : Nat → Example)
    {E : Core.External Scmd.Assembly.External.surface} (hL : AssemblyLink (paramsOf R D U A ex) E)
    (hE : ∀ ls le row, ∃ s s', E.step s
      (.load (req ls le [row] true)) (.batch (St.drawExample ls le row)) s') :
    DrawIsAssemblyClaim St R D U A ex := by
  intro ls le row
  obtain ⟨s, s', hst⟩ := hE ls le row
  have hb := batch_of_step hL (by simp [Scmd.Assembly.External.domain, req]) hst
  rw [batchOf_total] at hb
  simp only [req, List.mapM_cons, List.mapM_nil] at hb
  revert hb
  cases load R D U A (ex row) ls le row <;> simp [bind, Except.bind, pure, Except.pure]

/-- **#19 from the assembly-level link.** If the text controls read `(proof, |slots|)` of the load the probed
code answers at `(load_seed, load_epoch, row)`, they read the Lean assembly's. -/
theorem control_of_link (St : Streams) (R : Rng) (D : Draws) (U : Universe) (A : Scmd.Assembly.Arm) (ex : Nat → Example)
    {E : Core.External Scmd.Evidence.DiffAssembly.loadSurface}
    (hL : Scmd.Evidence.DiffAssembly.LoadLink (paramsOf R D U A ex) E)
    (answer : Nat → Nat → Nat → Option Scmd.Evidence.DiffAssembly.AsmObs)
    (hE : ∀ ls le row, ∃ s s', E.step s (ls, le, row) (answer ls le row) s')
    (hC : ∀ ls le row, St.controlLoad ls le row = (answer ls le row).map (fun a => (a.proof, a.slotConsts.length))) :
    ControlIsAssemblyClaim St R D U A ex := by
  intro ls le row
  obtain ⟨s, s', hst⟩ := hE ls le row
  rw [hC, Scmd.Evidence.DiffAssembly.load_real hL hst]
  simp only [Scmd.Evidence.DiffAssembly.predictLoad, paramsOf]
  cases load R D U A (ex row) ls le row <;> rfl

/-- **#18 from the decoder link.** If the setup's decoder is the probed decoder, it is `decodeProof`'s. -/
theorem decodeIsTok_of_link {ι : Type} (S : Setup ι) (T : Scmd.Tok.Tokenizer)
    (envOf : Nat → Nat → Nat → Scmd.Tok.ProofEnv) {E : Core.External Scmd.Evidence.DiffDecode.surface}
    (hL : Scmd.Evidence.DiffDecode.DecodeLink T envOf E)
    (hE : ∀ ls le row ids, ∃ s s', E.step s (ls, le, row, ids) (S.decode ls le row ids) s') :
    DecodeIsTokClaim S T envOf := by
  intro ls le row ids
  obtain ⟨s, s', hst⟩ := hE ls le row ids
  rw [Scmd.Evidence.DiffDecode.decode_real hL hst]
  rfl

/-- **#34 from the ablation link.** If the deps_removed draw batch's proof mask is what the probed code answers,
it is all off. -/
theorem depsRemoved_of_link (St : Streams) {E : Core.External Scmd.Evidence.DiffDepsRemoved.surface}
    (hL : Scmd.Evidence.DiffDepsRemoved.DepsRemovedLink E)
    (hE : ∀ ls le row, ∃ s s', E.step s (ls, le, row) (St.drawExampleDepsRemoved ls le row).proofMask s') :
    DrawDepsRemovedClaim St := by
  intro ls le row
  obtain ⟨s, s', hst⟩ := hE ls le row
  exact Scmd.Evidence.DiffDepsRemoved.allOff_of_link hL hst

end ScmdReal.Evidence.DiffAssembly
