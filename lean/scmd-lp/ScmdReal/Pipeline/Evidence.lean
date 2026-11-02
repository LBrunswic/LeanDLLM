import ScmdReal.Pipeline.Claims
import Scmd.Evidence.TrainRows
import Scmd.Evidence.StepTokens
import Scmd.Evidence.Hashes
import Scmd.Evidence.View
import Scmd.Evidence.Tree
import Scmd.Evidence.DiffTextGuard
import Scmd.Evidence.DiffDense
import Scmd.Evidence.DiffBuckets
import Scmd.Evidence.DiffCheckpoint
import Scmd.Evidence.DiffDecode
import Scmd.Evidence.DiffDepsRemoved
import Scmd.Evidence.DiffAssembly
import ScmdReal.Evidence.DiffAssembly
import ScmdReal.Evidence.DiffPopulation

/-!
# Pipeline.Evidence — the claims closed by EVIDENCE, each with its computed status

A claim closed by evidence (plan Part C3, 2026-10-24) is one whose premise became a `Core.Link` with an Observable
and a replay log: its transfer theorem turns the link into the claim, and the headline folds the link's status
COMPUTED from the log — `Core.status (Core.replay model domain init log)` — in place of the hard `.untested` an open
claim contributes. An `EvidenceClaim` carries the claim's declaration (so a rename breaks the build), the link's
name, the transfer theorem itself (`TheoremRef`; `none` when the claim IS the link), the Smoke reader, the log's
path, and the status computed from the log `EvLogs` holds.

**Two kinds of log, and what the kernel sees of each.**
* **Lean-literal logs** (#2, #3, #5, #6, #7, #11, #26, #30, #31): the observations are Lean values in
  `Scmd.Evidence.*` (`log20261024`, `ruleLog20261024`, …), each re-derived from the bytes by `Smoke/Evidence.lean`;
  they are `EvLogs`' defaults, so `logsNow` replays them and the kernel computes their statuses
  (`literal_statuses_now`): **all nine corroborated**. #11 `StepTokensClaim` was refuted in round 7 (the dense
  `Trainer._log` count); round 8 fixed the MODEL — a step is priced from the canvases it drained
  (`Scmd.Assembly.External.priceDec`, `run.py:2483-2547`) — and the same 300 micro-v6 rows now corroborate it, while
  the round-7 dense model stays refuted on them (`Scmd.Evidence.StepTokens.denseLog_refuted`).
* **Scope.** #26/#30/#31 are links whose domains name the v5e sidecar (`laneEvidence`); A4's v6 obligations are open
  on `ScmdReal.Tree.laneClaims`. #13's domain is A0's and A1's populations, so it is folded per arm
  (`populationArmStatus`), `.untested` for A1b/A8.
* **Disk logs** (#9, #10, #12, #13, #17, #18, #19, #21, #22, #34): millions of observations under
  `/data/scmd/scratch/lp2-evidence/`, with model parameters (serial tables, assembly tables, tokenizer tables) read
  from the same files. The kernel cannot read a file, so `EvLogs`' default for each is `none`/`[]`: its status in
  `logsNow` is `Core.status []` = `untested`, computed, not written. The status the Smoke reader computes from the
  file (`lake env lean --run Smoke/Diff*.lean`, exit 0 iff `corroborated`) is that of `EvLogs` filled with the file's
  contents; the headline theorems quantify over every `EvLogs`, so they hold of that value too.

No `import Lean`.
-/

namespace ScmdReal.Pipeline.Evidence

open ScmdReal.Pipeline

/-- A replay's computed status. -/
def replayStatus {S : Core.Surface} (m : Core.Model S) (D : Core.Domain S) (ms : m.MState)
    (log : List (Core.Observation S)) : Core.Status :=
  Core.status (Core.replay m D ms log)

/-- **A claim closed by evidence**: its declaration, its link, the transfer theorem (`none`: the claim is the link
itself), the Smoke reader that computes the status from the log on disk, the log, and the COMPUTED status. -/
structure EvidenceClaim : Type 2 where
  claim : OpenClaim.{1}
  link : String
  transfer : Option TheoremRef
  smoke : String
  log : String
  status : Core.Status
  note : String := ""

/-- The checkpoint link's model parameters (the run's Rng/Hash tables, its stream config and the serial keys). -/
structure CkptParams where
  R : Scmd.Assembly.Rng
  H : Scmd.Assembly.External.Hash
  c : Scmd.Assembly.External.StreamCfg
  keyOf : Nat → Nat → Option Nat

/-- The decoder link's model parameters (the tokenizer tables and each held-out row's proof environment). -/
structure DecodeParams where
  T : Scmd.Tok.Tokenizer
  envOf : Nat → Nat → Nat → Scmd.Tok.ProofEnv

/-- The population link's model parameters (the per-row split/family table and the A1b subset rule). -/
structure PopulationParams where
  V : ScmdReal.Gpu.ViewRows
  sub : Nat → Nat → List Nat → List Nat

/-- **The evidence logs.** Lean-literal logs default to the recorded ones; disk logs default to nothing (the kernel
cannot read them; see the header). -/
structure EvLogs where
  /-- #2/#3 — `Scmd.Evidence.Hashes.HashLink` -/
  hashes : List (Core.Observation Scmd.Evidence.Hashes.surface) := Scmd.Evidence.Hashes.log20261024
  /-- #5 — `Scmd.Evidence.View.SlotLayoutLink` -/
  layout : List (Core.Observation Scmd.Evidence.View.layoutSurface) := Scmd.Evidence.View.layoutLog20261024
  /-- #6 — `Scmd.Evidence.View.UniverseRuleLink` -/
  rule : List (Core.Observation Scmd.Evidence.View.ruleSurface) := Scmd.Evidence.View.ruleLog20261024
  /-- #7 — `Scmd.Evidence.TrainRows.TrainRowsLink` -/
  trainRows : List (Core.Observation Scmd.Evidence.TrainRows.surface) := Scmd.Evidence.TrainRows.log20261024
  /-- #11 — `Scmd.Evidence.StepTokens.StepTokensLink` -/
  stepTokens : List (Core.Observation Scmd.Evidence.StepTokens.surface) := Scmd.Evidence.StepTokens.log20261024
  /-- #26 — `Scmd.Evidence.Tree.GrammarLink` -/
  grammar : List (Core.Observation Scmd.Evidence.Tree.gSurface) := Scmd.Evidence.Tree.grammarLog20261024
  /-- #30 — `Scmd.Evidence.Tree.SidecarLinkV5e` at the v5e sidecar's state -/
  sidecar : Scmd.Tree.Sidecar.BuildState × List (Core.Observation Scmd.Tree.Sidecar.surface) :=
    (Scmd.Evidence.Tree.sidecarState, Scmd.Evidence.Tree.sidecarLog)
  /-- #31 — `Scmd.Evidence.Tree.GoldLinkV5e` at the v5e gold control's state -/
  gold : Scmd.Tree.GoldControl.GoldState × List (Core.Observation Scmd.Tree.GoldControl.surface) :=
    (Scmd.Evidence.Tree.goldState, Scmd.Evidence.Tree.goldLog)
  /-- #22 — `Scmd.Evidence.DiffTextGuard.GuardLink` (disk: `textguard/obs.tsv`) -/
  textGuard : List (Core.Observation Scmd.Evidence.DiffTextGuard.surface) := []
  /-- #21 — `Scmd.Evidence.DiffDense.DenseLink` (disk: `dense/inversion.tsv`) -/
  dense : List (Core.Observation Scmd.Evidence.DiffDense.surface) := []
  /-- #9 — `Scmd.Evidence.DiffBuckets.BucketsLink` (disk: `buckets/{serial,pooled}.tsv`) -/
  buckets : Option (Scmd.Evidence.DiffBuckets.Table × List (Core.Observation Scmd.Evidence.DiffBuckets.surface)) := none
  /-- #10 — `Scmd.Evidence.DiffCheckpoint.CkptLink` (disk: `checkpoint/dump.tsv`) -/
  checkpoint : Option (CkptParams × List (Core.Observation Scmd.Evidence.DiffCheckpoint.surface)) := none
  /-- #12/#17 — `Scmd.Assembly.External.AssemblyLink` (disk: `assembly/dump.tsv`) -/
  assembly : Option (Scmd.Assembly.External.Params × List (Core.Observation Scmd.Assembly.External.surface)) := none
  /-- #19 — `Scmd.Evidence.DiffAssembly.LoadLink` (disk: `assembly/dump.tsv`) -/
  loads : Option (Scmd.Assembly.External.Params × List (Core.Observation Scmd.Evidence.DiffAssembly.loadSurface)) :=
    none
  /-- #13 — `ScmdReal.Evidence.DiffPopulation.PopulationLink` (disk: `checkpoint/dump.tsv`) -/
  population : Option (PopulationParams × List (Core.Observation ScmdReal.Evidence.DiffPopulation.surface)) := none
  /-- #18 — `Scmd.Evidence.DiffDecode.DecodeLink` (disk: `decode/dump.tsv`) -/
  decode : Option (DecodeParams × List (Core.Observation Scmd.Evidence.DiffDecode.surface)) := none
  /-- #34 — `Scmd.Evidence.DiffDepsRemoved.DepsRemovedLink` (disk: `deps_removed/dump.tsv`) -/
  depsRemoved : List (Core.Observation Scmd.Evidence.DiffDepsRemoved.surface) := []

/-! ## The computed statuses, one per link -/

def hashesStatus (E : EvLogs) : Core.Status :=
  replayStatus Scmd.Evidence.Hashes.model Scmd.Evidence.Hashes.domain () E.hashes
def layoutStatus (E : EvLogs) : Core.Status :=
  replayStatus Scmd.Evidence.View.layoutModel Scmd.Evidence.View.layoutDomain () E.layout
def ruleStatus (E : EvLogs) : Core.Status :=
  replayStatus Scmd.Evidence.View.ruleModel Scmd.Evidence.View.ruleDomain () E.rule
def trainRowsStatus (E : EvLogs) : Core.Status :=
  replayStatus Scmd.Evidence.TrainRows.model Scmd.Evidence.TrainRows.domain () E.trainRows
def stepTokensStatus (E : EvLogs) : Core.Status :=
  replayStatus Scmd.Evidence.StepTokens.model Scmd.Evidence.StepTokens.domain () E.stepTokens
def grammarStatus (E : EvLogs) : Core.Status :=
  replayStatus Scmd.Evidence.Tree.gModel Scmd.Evidence.Tree.gDomain () E.grammar
/-- #30, on the v5e sidecar's domain (`Scmd.Evidence.Tree.v5eSidecarDomain`): a v6 build is outside it. -/
def sidecarStatus (E : EvLogs) : Core.Status :=
  replayStatus Scmd.Tree.Sidecar.model Scmd.Evidence.Tree.v5eSidecarDomain E.sidecar.1 E.sidecar.2
/-- #31, on the v5e gold control's domain (`Scmd.Evidence.Tree.v5eGoldDomain`): a v6 control is outside it. -/
def goldStatus (E : EvLogs) : Core.Status :=
  replayStatus Scmd.Tree.GoldControl.model Scmd.Evidence.Tree.v5eGoldDomain E.gold.1 E.gold.2
def textGuardStatus (E : EvLogs) : Core.Status :=
  replayStatus Scmd.Evidence.DiffTextGuard.model Scmd.Evidence.DiffTextGuard.domain () E.textGuard
def denseStatus (E : EvLogs) : Core.Status :=
  replayStatus Scmd.Evidence.DiffDense.model Scmd.Evidence.DiffDense.domain () E.dense
def depsRemovedStatus (E : EvLogs) : Core.Status :=
  replayStatus Scmd.Evidence.DiffDepsRemoved.model Scmd.Evidence.DiffDepsRemoved.domain () E.depsRemoved

/-- A disk link's status: `Core.status []` (untested) when the kernel holds no log, else the replay's. -/
def bucketsStatus (E : EvLogs) : Core.Status :=
  match E.buckets with
  | none => Core.status []
  | some (T, log) => replayStatus (Scmd.Evidence.DiffBuckets.model T.key) Scmd.Evidence.DiffBuckets.domain () log
def checkpointStatus (E : EvLogs) : Core.Status :=
  match E.checkpoint with
  | none => Core.status []
  | some (θ, log) =>
    replayStatus (Scmd.Evidence.DiffCheckpoint.model θ.R θ.H θ.c θ.keyOf) Scmd.Evidence.DiffCheckpoint.domain () log
def assemblyStatus (E : EvLogs) : Core.Status :=
  match E.assembly with
  | none => Core.status []
  | some (P, log) => replayStatus (Scmd.Assembly.External.model P) Scmd.Assembly.External.domain () log
def loadsStatus (E : EvLogs) : Core.Status :=
  match E.loads with
  | none => Core.status []
  | some (P, log) => replayStatus (Scmd.Evidence.DiffAssembly.loadModel P) Scmd.Evidence.DiffAssembly.loadDomain () log
def populationStatus (E : EvLogs) : Core.Status :=
  match E.population with
  | none => Core.status []
  | some (θ, log) =>
    replayStatus (ScmdReal.Evidence.DiffPopulation.model θ.V θ.sub) ScmdReal.Evidence.DiffPopulation.domain () log
def decodeStatus (E : EvLogs) : Core.Status :=
  match E.decode with
  | none => Core.status []
  | some (θ, log) => replayStatus (Scmd.Evidence.DiffDecode.model θ.T θ.envOf) Scmd.Evidence.DiffDecode.domain () log

/-! ## The evidenced claims, by where the headline rests on them -/

/-- The run directory on node1 the replay logs live under. -/
def ev : String := "/data/scmd/scratch/lp2-evidence/"

/-- The Lean-literal evidence's dumps. -/
def lp : String := "/data/scmd/scratch/v6/lp-evidence/"

/-- **The chain's evidenced claims** (fourteen, for every S50 arm), each with its status computed from `E`. #13 is
not here: its link's domain is A0's and A1's populations, so it is per arm (`populationEvidence`). -/
def chainEvidence (E : EvLogs) : List EvidenceClaim :=
  [ { claim := .of "Scmd.Tok.Fit.TokIdDerivesClaim" @Scmd.Tok.Fit.TokIdDerivesClaim,
      link := "Scmd.Evidence.Hashes.HashLink",
      transfer := some (.of "Scmd.Evidence.Hashes.tokIdDerives_of_link" @Scmd.Evidence.Hashes.tokIdDerives_of_link),
      smoke := "Smoke/Evidence.lean", log := lp ++ "tok_id.json", status := hashesStatus E,
      note := "#2: tokenizer_id_of on the committed cst2k_v6 = the recorded id (1 observation)" },
    { claim := .of "Scmd.View.ViewIdDerivesClaim" @Scmd.View.ViewIdDerivesClaim,
      link := "Scmd.Evidence.Hashes.HashLink",
      transfer := some (.of "Scmd.Evidence.Hashes.viewIdDerives_of_link" @Scmd.Evidence.Hashes.viewIdDerives_of_link),
      smoke := "Smoke/Evidence.lean", log := lp ++ "view_id.json", status := hashesStatus E,
      note := "#3: view_id2 of the manifest's own inputs = the recorded view id (1 observation)" },
    { claim := .of "Scmd.View.SlotLayoutClaim" @Scmd.View.SlotLayoutClaim,
      link := "Scmd.Evidence.View.SlotLayoutLink",
      transfer := some (.of "Scmd.Evidence.View.slotLayoutOn_of_count" @Scmd.Evidence.View.slotLayoutOn_of_count),
      smoke := "Smoke/Evidence.lean", log := lp ++ "slot_layout.json", status := layoutStatus E,
      note := "#5: all 526,399 universe rows (Python) and 10,528 (Lean, stride 50); companion lists not re-derived" },
    { claim := .of "Scmd.View.UniverseRuleClaim" @Scmd.View.UniverseRuleClaim,
      link := "Scmd.Evidence.View.UniverseRuleLink",
      transfer := some (.of "Scmd.Evidence.View.universeRule_of_link" @Scmd.Evidence.View.universeRule_of_link),
      smoke := "Smoke/Evidence.lean", log := lp ++ "universe_rule.json", status := ruleStatus E,
      note := "#6: in full, no sample; premise encodable c := c ∈ universe/ids.i64" },
    { claim := .of "Scmd.View.PostBuild.TrainRowsStatClaim" @Scmd.View.PostBuild.TrainRowsStatClaim,
      link := "Scmd.Evidence.TrainRows.TrainRowsLink",
      transfer := some (.of "Scmd.Evidence.TrainRows.trainRowsStat_of_link"
        @Scmd.Evidence.TrainRows.trainRowsStat_of_link),
      smoke := "Smoke/Evidence.lean", log := lp ++ "train_rows.json", status := trainRowsStatus E,
      note := "#7: 552,219 train-side rows of 556,042, recounted by Python and by Lean" },
    { claim := .of "Scmd.Assembly.EpochBucketsSerialClaim" @Scmd.Assembly.EpochBucketsSerialClaim,
      link := "Scmd.Evidence.DiffBuckets.BucketsLink",
      transfer := some (.of "Scmd.Evidence.DiffBuckets.claim_of_link" @Scmd.Evidence.DiffBuckets.claim_of_link),
      smoke := "Smoke/DiffBuckets.lean", log := ev ++ "buckets/{serial,pooled,digests}.tsv",
      status := bucketsStatus E, note := "#9: 2 full epochs, 1,104,438 keys" },
    { claim := .of "Scmd.Assembly.External.CheckpointPositionClaim" @Scmd.Assembly.External.CheckpointPositionClaim,
      link := "Scmd.Evidence.DiffCheckpoint.CkptLink",
      transfer := some (.of "Scmd.Evidence.DiffCheckpoint.claim_of_link" @Scmd.Evidence.DiffCheckpoint.claim_of_link),
      smoke := "Smoke/DiffCheckpoint.lean", log := ev ++ "checkpoint/dump.tsv", status := checkpointStatus E,
      note := "#10: 39 checkpoints of 5 fresh micro-v6 runs on the encode view" },
    { claim := .of "Scmd.Assembly.External.StepTokensClaim" @Scmd.Assembly.External.StepTokensClaim,
      link := "Scmd.Evidence.StepTokens.StepTokensLink",
      transfer := some (.of "Scmd.Evidence.StepTokens.claim_of_link" @Scmd.Evidence.StepTokens.claim_of_link),
      smoke := "Smoke/Evidence.lean",
      log := "micro-v6 metrics.jsonl + " ++ lp ++ "step_canvases.json", status := stepTokensStatus E,
      note := "#11: corroborated, 300/300 rows priced from the drained canvases (run.py:2483-2547); the round-7 " ++
        "dense model is refuted on the same rows (denseLog_refuted)" },
    { claim := .of "ScmdReal.Gpu.StreamIsAssemblyClaim" @ScmdReal.Gpu.StreamIsAssemblyClaim,
      link := "Scmd.Assembly.External.AssemblyLink",
      transfer := some (.of "ScmdReal.Evidence.DiffAssembly.stream_of_link"
        @ScmdReal.Evidence.DiffAssembly.stream_of_link),
      smoke := "Smoke/DiffAssembly.lean", log := ev ++ "assembly/dump.tsv", status := assemblyStatus E,
      note := "#12: 46 training micro-batches (368 loads), epochs 0 and 1" },
    { claim := .of "ScmdReal.Gpu.DrawIsAssemblyClaim" @ScmdReal.Gpu.DrawIsAssemblyClaim,
      link := "Scmd.Assembly.External.AssemblyLink",
      transfer := some (.of "ScmdReal.Evidence.DiffAssembly.draw_of_link" @ScmdReal.Evidence.DiffAssembly.draw_of_link),
      smoke := "Smoke/DiffAssembly.lean", log := ev ++ "assembly/dump.tsv", status := assemblyStatus E,
      note := "#17: 200 held-out rows' one-row sampling batches" },
    { claim := .of "ScmdReal.Gpu.DecodeIsTokClaim" @ScmdReal.Gpu.DecodeIsTokClaim,
      link := "Scmd.Evidence.DiffDecode.DecodeLink",
      transfer := some (.of "ScmdReal.Evidence.DiffAssembly.decodeIsTok_of_link"
        @ScmdReal.Evidence.DiffAssembly.decodeIsTok_of_link),
      smoke := "Smoke/DiffDecode.lean", log := ev ++ "decode/dump.tsv", status := decodeStatus E,
      note := "#18: 3,300 decodes over 300 held-out rows" },
    { claim := .of "ScmdReal.Gpu.ControlIsAssemblyClaim" @ScmdReal.Gpu.ControlIsAssemblyClaim,
      link := "Scmd.Evidence.DiffAssembly.LoadLink",
      transfer := some (.of "ScmdReal.Evidence.DiffAssembly.control_of_link"
        @ScmdReal.Evidence.DiffAssembly.control_of_link),
      smoke := "Smoke/DiffAssembly.lean", log := ev ++ "assembly/dump.tsv", status := loadsStatus E,
      note := "#19: 568 assembled loads, inputs re-decoded from the shard bytes" },
    { claim := .of "Scmd.Verify.DenseGuardInvariantClaim" @Scmd.Verify.DenseGuardInvariantClaim,
      link := "Scmd.Evidence.DiffDense.DenseLink",
      transfer := some (.of "Scmd.Evidence.DiffDense.invariant_of_link" @Scmd.Evidence.DiffDense.invariant_of_link),
      smoke := "Smoke/DiffDense.lean", log := ev ++ "dense/inversion.tsv", status := denseStatus E,
      note := "#21: 30,000 candidates through the real invert_candidates" },
    { claim := .of "Scmd.Verify.textGuardRefinesClaim" @Scmd.Verify.textGuardRefinesClaim,
      link := "Scmd.Evidence.DiffTextGuard.GuardLink",
      transfer := some (.of "Scmd.Evidence.DiffTextGuard.refines_of_link" @Scmd.Evidence.DiffTextGuard.refines_of_link),
      smoke := "Smoke/DiffTextGuard.lean", log := ev ++ "textguard/obs.tsv", status := textGuardStatus E,
      note := "#22: 2,694,712 distinct texts (fuzz + every drawn text)" } ]

/-- **The v5e tree evidence** (#26, #30, #31) — links whose DOMAINS name the v5e sidecar and view
(`Scmd.Evidence.Tree.gDomain`, `v5eSidecarDomain`, `v5eGoldDomain`), each corroborated by its log. They are NOT the
A4 arm's obligations: A4 needs the v6 sidecar, and its three v6 obligations (`Scmd.Tree.Sidecar.SidecarLink`,
`Scmd.Tree.GoldControl.GoldLink`, `Scmd.Tree.Sampler.GrammarContractClaim`) are OPEN on `ScmdReal.Tree.laneClaims`,
contributing `.untested` to A4 (no v6 sidecar exists). So these statuses are registered but folded into no arm. The
2026-10-13 control would also be refused by the S50 scorer (`Scmd.Evidence.Tree.goldTreeDoc_refused_s50`: it predates
the citation rule). -/
def laneEvidence (E : EvLogs) : List EvidenceClaim :=
  [ { claim := .of "Scmd.Evidence.Tree.GrammarLink" @Scmd.Evidence.Tree.GrammarLink,
      link := "Scmd.Evidence.Tree.GrammarLink", transfer := none,
      smoke := "Smoke/Evidence.lean", log := lp ++ "grammar_table.json", status := grammarStatus E,
      note := "#26 (v5e): the v5e sidecar, 178,717 rows (Python) and Lean stride 20 (8,936 rows)" },
    { claim := .of "Scmd.Evidence.Tree.SidecarLinkV5e" @Scmd.Evidence.Tree.SidecarLinkV5e,
      link := "Scmd.Evidence.Tree.SidecarLinkV5e",
      transfer := none, smoke := "Smoke/Evidence.lean", log := lp ++ "sidecar_state.json", status := sidecarStatus E,
      note := "#30 (v5e): the v5e sidecar build (exit 0, manifest)" },
    { claim := .of "Scmd.Evidence.Tree.GoldLinkV5e" @Scmd.Evidence.Tree.GoldLinkV5e,
      link := "Scmd.Evidence.Tree.GoldLinkV5e", transfer := none, smoke := "Smoke/Evidence.lean",
      log := lp ++ "gold_state.json", status := goldStatus E,
      note := "#31 (v5e): gold-control-full 2026-10-13 on the v5e sidecar, 997/1000 (pre-citation-rule)" } ]

/-- **The training stream's population claim** (#13), for an arm drawing A0's or A1's population: the link's domain
is those two populations (`ScmdReal.Evidence.DiffPopulation.observedPops`), and the transfer gives the claim for the
stream restricted to them (`St.onPops observedPops`). An A1b or A8 arm contributes `.untested` instead
(`populationArmStatus`). -/
def populationEvidence (E : EvLogs) : EvidenceClaim :=
  { claim := .of "ScmdReal.Gpu.StreamDrawsPopulationClaim" @ScmdReal.Gpu.StreamDrawsPopulationClaim,
    link := "ScmdReal.Evidence.DiffPopulation.PopulationLink",
    transfer := some (.of "ScmdReal.Evidence.DiffPopulation.members_of_link"
      @ScmdReal.Evidence.DiffPopulation.members_of_link),
    smoke := "Smoke/DiffPopulation.lean", log := ev ++ "checkpoint/dump.tsv", status := populationStatus E,
    note := "#13: A0 and A1, epochs 0 and 1 (the claim for St.onPops observedPops; not A1b, not A8)" }

/-- The S50 arms whose training population is in #13's domain (A0's and A1's populations). -/
def populationArms : List String := ["a0", "a1"]

/-- **#13's contribution to a flat arm**: the computed status for A0/A1, `.untested` for any other population. -/
def populationArmStatus (E : EvLogs) (arm : String) : Core.Status :=
  if arm ∈ populationArms then (populationEvidence E).status else .untested

/-- **The `--ablation deps_removed` draw's evidenced claim** (an arm drawn under that ablation rests on it). -/
def depsRemovedEvidence (E : EvLogs) : EvidenceClaim :=
  { claim := .of "ScmdReal.Gpu.DrawDepsRemovedClaim" @ScmdReal.Gpu.DrawDepsRemovedClaim,
    link := "Scmd.Evidence.DiffDepsRemoved.DepsRemovedLink",
    transfer := some (.of "ScmdReal.Evidence.DiffAssembly.depsRemoved_of_link"
      @ScmdReal.Evidence.DiffAssembly.depsRemoved_of_link),
    smoke := "Smoke/DiffDepsRemoved.lean", log := ev ++ "deps_removed/dump.tsv", status := depsRemovedStatus E,
    note := "#34: 300 held-out rows, every proof mask all off" }

/-- Every evidenced claim's computed status: the chain's, the v5e tree evidence's, the population's and the
ablation's. -/
def evidenceStatuses (E : EvLogs) : List Core.Status :=
  (chainEvidence E ++ laneEvidence E ++ [populationEvidence E, depsRemovedEvidence E]).map (·.status)

/-- The evidence statuses, unfolded to the per-link statuses (definitional). -/
theorem evidenceStatuses_eq (E : EvLogs) :
    evidenceStatuses E =
      [hashesStatus E, hashesStatus E, layoutStatus E, ruleStatus E, trainRowsStatus E, bucketsStatus E,
       checkpointStatus E, stepTokensStatus E, assemblyStatus E, assemblyStatus E,
       decodeStatus E, loadsStatus E, denseStatus E, textGuardStatus E, grammarStatus E, sidecarStatus E,
       goldStatus E, populationStatus E, depsRemovedStatus E] := rfl

theorem chainEvidence_status_mem {E : EvLogs} {s : Core.Status} (h : s ∈ (chainEvidence E).map (·.status)) :
    s ∈ evidenceStatuses E := by
  simp only [evidenceStatuses, List.map_append, List.mem_append]
  exact .inl (.inl h)

theorem laneEvidence_status_mem {E : EvLogs} {s : Core.Status} (h : s ∈ (laneEvidence E).map (·.status)) :
    s ∈ evidenceStatuses E := by
  simp only [evidenceStatuses, List.map_append, List.mem_append]
  exact .inl (.inr h)

theorem depsRemoved_status_mem (E : EvLogs) : (depsRemovedEvidence E).status ∈ evidenceStatuses E := by
  simp [evidenceStatuses]

theorem population_status_mem (E : EvLogs) : (populationEvidence E).status ∈ evidenceStatuses E := by
  simp [evidenceStatuses]

/-- #13's contribution to an arm is `.untested` or the population link's computed status. -/
theorem populationArmStatus_cases (E : EvLogs) (arm : String) :
    populationArmStatus E arm = .untested ∨ populationArmStatus E arm ∈ evidenceStatuses E := by
  unfold populationArmStatus
  split
  · exact .inr (population_status_mem E)
  · exact .inl rfl

/-- The chain carries fourteen evidenced claims, the v5e tree evidence three. -/
theorem chainEvidence_length (E : EvLogs) : (chainEvidence E).length = 14 := rfl
theorem laneEvidence_length (E : EvLogs) : (laneEvidence E).length = 3 := rfl

/-! ## Today's statuses, computed -/

/-- **The Lean-literal logs, replayed by the kernel**: #2/#3, #5, #6, #7, #11, #26, #30, #31 — all nine corroborated
(#30/#31 on their v5e domains; #11 priced from the drained canvases). -/
theorem literal_statuses_now :
    hashesStatus {} = .corroborated ∧ layoutStatus {} = .corroborated ∧ ruleStatus {} = .corroborated ∧
    trainRowsStatus {} = .corroborated ∧ grammarStatus {} = .corroborated ∧ sidecarStatus {} = .corroborated ∧
    goldStatus {} = .corroborated ∧ stepTokensStatus {} = .corroborated :=
  ⟨Scmd.Evidence.Hashes.log20261024_status, Scmd.Evidence.View.layoutLog20261024_status,
   Scmd.Evidence.View.ruleLog20261024_status, Scmd.Evidence.TrainRows.log20261024_status,
   Scmd.Evidence.Tree.grammarLog20261024_status, Scmd.Evidence.Tree.sidecarLogV5e_status,
   Scmd.Evidence.Tree.goldLogV5e_status, Scmd.Evidence.StepTokens.log20261024_status⟩

/-- **The disk logs, as the kernel sees them**: no log, so `untested` — computed (`Core.status []`). -/
theorem disk_statuses_now :
    bucketsStatus {} = .untested ∧ checkpointStatus {} = .untested ∧ assemblyStatus {} = .untested ∧
    loadsStatus {} = .untested ∧ populationStatus {} = .untested ∧ decodeStatus {} = .untested ∧
    denseStatus {} = .untested ∧ textGuardStatus {} = .untested ∧ depsRemovedStatus {} = .untested :=
  ⟨rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl⟩

/-- **The chain's evidence statuses today**, in order. -/
theorem chainEvidence_statuses_now :
    (chainEvidence {}).map (·.status) =
      [.corroborated, .corroborated, .corroborated, .corroborated, .corroborated, .untested, .untested,
       .corroborated, .untested, .untested, .untested, .untested, .untested, .untested] := by
  obtain ⟨h1, h2, h3, h4, _, _, _, h8⟩ := literal_statuses_now
  simp only [chainEvidence, List.map, h1, h2, h3, h4, h8]
  rfl

/-- **The v5e tree evidence's statuses today**: all three corroborated (folded into no arm). -/
theorem laneEvidence_statuses_now : (laneEvidence {}).map (·.status) = [.corroborated, .corroborated, .corroborated] := by
  obtain ⟨_, _, _, _, h5, h6, h7, _⟩ := literal_statuses_now
  simp only [laneEvidence, List.map, h5, h6, h7]

/-- **No evidence log refutes today**: every evidenced claim's computed status at `{}` is corroborated or untested. -/
theorem evidenceStatuses_now : ∀ s ∈ evidenceStatuses {}, s ≠ .refuted := by
  obtain ⟨h1, h2, h3, h4, h5, h6, h7, h8⟩ := literal_statuses_now
  obtain ⟨d1, d2, d3, d4, d5, d6, d7, d8, d9⟩ := disk_statuses_now
  intro s hs
  rw [evidenceStatuses_eq, h1, h2, h3, h4, h5, h6, h7, h8, d1, d2, d3, d4, d5, d6, d7, d8, d9] at hs
  simp only [List.mem_cons, List.not_mem_nil, or_false] at hs
  rcases hs with h | h | h | h | h | h | h | h | h | h | h | h | h | h | h | h | h | h | h <;> (subst h; decide)

end ScmdReal.Pipeline.Evidence
