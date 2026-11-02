import ScmdReal.Gpu.ObservableChecks

/-!
# Gpu.ObservableReplay — replays against the discrete link, by evaluation

The example discrete setups and the bundles replayed against `Gpu.Discrete.modelDiscrete`.

The three checks that read the control bundle (`readRaw_exampleControl`, `replay_discrete_control`,
`replay_discrete_control_gold_refutes`) are in `ScmdReal.Gpu.ObservableHeavy`, which no library root imports: each
needs more than 16 GB to kernel-check (see there).

Split out of `ScmdReal.Gpu.Observable` (section 9) on 2026-10-24 so that no single module's elaboration exceeds the
16 GB per-process limit on node1: the `decide +kernel` checks over example ustar bundles together peaked above
16 GB in one file. The statements and proofs are unchanged; the names stay in `ScmdReal.Gpu.Observable`.
-/

namespace ScmdReal.Gpu.Observable

open ScmdReal.Gpu (DataPos DrawRecord ControlRecord)

/-! ### Replay against the discrete link, by evaluation -/

/-- A discrete setup for the examples: every stand-in trivial (a refused launch consults none of them). -/
def exampleDSetup : Discrete.DSetup :=
  { models := fun _ => false, batchesOk := fun _ => false, stepOk := fun _ _ => false,
    position := fun _ _ _ => ⟨0, 0, 0, 0⟩, rng := fun _ _ => "", evalN := fun _ _ => 0, samplerOk := fun _ => false,
    rowOf := fun _ => none, targetOk := fun _ _ => false }

/-- Replay one bundle against the discrete model at step `s`: the status of the one-observation log. -/
def replayDiscrete (D : Discrete.DSetup) (s : Nat) (i : Discrete.DInput) (b : ByteArray) : Option Core.Status :=
  (readDiscrete [] b).map fun o =>
    Core.status (Core.replay (Discrete.modelDiscrete D) D.domain s [{ n := 0, input := i, obs := o }])

/-- **A6's training launch, replayed by evaluation**: its bundle (exit 2, nothing written) corroborates the
discrete link — the refusal is IN the domain and predicted (`Gpu.dvLaunch_predicted`). -/
theorem replay_discrete_refusal :
    replayDiscrete exampleDSetup 0 (.train (dvLaunch []) none) exampleLogits = some .corroborated := by
  decide +kernel

/-- A launch whose `[eval]` table is invalid (`enabled` with `every_steps = 0`). -/
def badEvalLaunch : Launch := { pilotLaunch [] with eval := { enabled := true, everySteps := 0 } }

/-- **The `[eval]` refusal exits 1** (an uncaught `InLoopEvalError`): its bundle `exit 1` corroborates, the old
blanket `.refused 2` would have refuted. -/
theorem replay_discrete_eval_refusal :
    replayDiscrete exampleDSetup 0 (.train badEvalLaunch none) (tarOf [("exit", ascii "1\n")]) = some .corroborated ∧
      replayDiscrete exampleDSetup 0 (.train badEvalLaunch none) exampleLogits = some .refuted := by
  decide +kernel


/-! ### A text control's bundle -/

/-- A `--gold-corrupt 1` job's bundle as `v5e-draw` writes it (`json.dumps(…, sort_keys=True)`): one target with
nothing to corrupt (an EXCLUDED record) and one near miss, its manifest naming the control. -/
def exampleControl : ByteArray := tarOf [("exit", ascii "0\n"),
  ("manifest.json", ascii "{\"format\": \"scmd-v5e-draws/1\", \"gold\": \"corrupted_gold x1\"}\n"),
  ("draws.jsonl", ascii ("{\"c\": 5, \"decode_error\": null, \"draw\": 0, \"excluded\": \"no_pointer_to_move\", " ++
    "\"proof_sha\": null, \"row\": 3, \"target\": \"Foo.bar\", \"text\": null}\n" ++
    "{\"c\": 7, \"decode_error\": null, \"draw\": 0, \"proof_sha\": \"ab\", \"row\": 4, \"target\": \"Foo.baz\", " ++
    "\"text\": \"by simp\"}\n"))]

/-- Without its manifest the same `draws.jsonl` is read as model draws, and refused: a control line carries no
`n_real`. -/
theorem readRaw_control_needs_manifest :
    readRaw [] (tarOf [("exit", ascii "0\n"), ("draws.jsonl", ascii ("{\"draw\": 0, \"row\": 4, " ++
      "\"target\": \"Foo.baz\", \"text\": \"by simp\"}\n"))]) = none := by
  decide +kernel

/-- The control launch of the example: `--gold-corrupt 1` on A5's config (no run id: a control loads no weights). -/
def exampleControlLaunch : DrawLaunch := { arDraw 700 with goldCorrupt := 1, run := "" }

/-- A discrete setup for the control example: both targets resolve and load, `Foo.bar` (row 3) has nothing to
corrupt, every near miss decodes. -/
def exampleControlDSetup : Discrete.DSetup :=
  { exampleDSetup with
    rowOf := fun k => if k = "Foo.bar" then some 3 else if k = "Foo.baz" then some 4 else none,
    controlOk := fun _ => true, controlLoads := fun _ _ => true, corruptExcluded := fun _ row => row == 3,
    corruptDecodes := fun _ _ => true }

end ScmdReal.Gpu.Observable
