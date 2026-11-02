import Core.Core
import ScmdReal.Gpu.Launch
import Scmd.Score
import Scmd.View
/-!
# Pipeline.Config — the configuration channels as Externals: the host files, the gate stanza, the repository

Three things the pipeline reads that round 1 transcribed as Lean constants with no External: a host file edit, a
gate re-pin or a dirty tree would have refuted nothing. Each is now an External (principle 4), whose input is what
the actuator sends (`cat <file>`, `git …`) and whose observation is the bytes that come back, parsed by
`ScmdReal.Pipeline.Observable` (principle 2):

* **the host files** (`Hosts`): `config/hosts/<host>.toml` of every registered card, read as `scmd.common.paths`
  reads it (`[host].role` default `"dev"`, `[gpu].name` default `""`, `[gpu].vram_gb` default `0.0`,
  `[gpu].tiers_allowed` default `()`; the host's name is the file's stem). The model predicts each from the card
  constants (`Card`, moved here from `Pipeline.lean`); the cards agree with `Gpu.hostTiers` (`cards_match_launch`);
  under the link a read returns the card's `tiers_allowed`, so the gen-1 launch is refused on what the FILE says
  (`hosts_refuse_pilot`), not on a transcription.
* **the gate stanza** (`Gate`): `doc/v6-gates-draft-2026-10-19.toml`, `[S50.thresholds]`. The model predicts the
  thirteen values `Scmd.Score.s50Draft` holds; under the link the file holds them (`gate_real`).
* **the repository** (`Repo`): `git rev-parse HEAD`, `git status --porcelain` and the view code's `code_sha` of the
  run tree `~/LeanDLLM-v6` (`scmd.common.ids.git_sha`/`git_dirty`, `scmd.data.view.spec.code_sha`). The model's state
  is the tree pinned at `47b70ba`, clean. One fact the channel exposes, stated: the gen-1 view's recorded `code_sha`
  (`4220735…`) is NOT the view code at `47b70ba` (`73da396…`), so the encode view was built by earlier view code
  (`view_code_not_head`). Nothing in the Python compares them: `check_view_id` re-derives the id from the manifest's
  own `code_sha`.

Each model is exact (`near` is equality, or containment for the gate's table) and each link is a `def … : Prop`
premise. No Mathlib, no `import Lean`.

Sources (`47b70ba`): scmd/common/paths.py:374-391, 591-605; scmd/common/ids.py:145-185; scmd/data/view/spec.py:123-130;
config/hosts/*.toml; doc/v6-gates-draft-2026-10-19.toml:121-171.
-/

namespace ScmdReal.Pipeline

/-! ## The cards (moved from `Pipeline.lean`; the names are unchanged) -/

/-- One GPU card as its host config declares it: the file's stem (`host`, what `SCMD_HOST` selects), `doc/fleet.md`'s
short name, `[host].role`, `[gpu].name`, `[gpu].vram_gb`, `[gpu].tiers_allowed` — and `hostname`, the MACHINE's
`socket.gethostname()` (`config/fleet.toml`'s `[[machine]].hostname`), which is what `v5e-draw`'s `_device` compares
with the stage's `draw_hosts` (`scmd/eval/v5e_cli.py:193-202`). The two differ on a second-GPU card (one host id per
card, one hostname per box: `config/fleet.toml:16-25`) and on the third box, whose hostname is a vendor default.
`hostname` has no `[host]` key of its own in the host file, so the `Hosts` External does not read it. -/
structure Card where
  host : String
  shortName : String
  hostname : String
  role : String
  gpuName : String
  vramGb : Nat
  tiersAllowed : List String
  deriving Repr, DecidableEq

/-- src: config/hosts/node1.toml:8-9,64-105; hostname config/fleet.toml:49 — the training host. -/
def node1 : Card where
  host := "node1"
  shortName := "node1"
  hostname := "node1"
  role := "train"
  gpuName := "NVIDIA GeForce RTX 4090"
  vramGb := 24
  tiersAllowed := ["tiny", "pilot40m", "pilot40m-v3", "ar40m", "main150m", "stretch372m", "pilot40m-gnn",
    "pilot40m-sigbag", "pilot40m-combo", "pilot40m-sig-tele", "pilot40m-sig-d8", "micro-node1", "pilot40m-screen",
    "micro-v5e", "micro-v5e-emit-base", "micro-v5e-emit-eos", "micro-v5e-emit-gate", "micro-v5e-emit-eosgate",
    "pilot40m-v5e-top100", "pilot40m-tree", "pilot40m-v5e-e4d7", "pilot40m-v5e-e3d4", "pilot40m-v5e-e6d5",
    "ar40m-v5e", "pilot40m-tree-ar"]

/-- The micro-batch-resident v5e emission tiers every borrowed card lists. -/
def emitTiers : List String :=
  ["micro-v5e", "micro-v5e-emit-base", "micro-v5e-emit-eos", "micro-v5e-emit-gate", "micro-v5e-emit-eosgate"]

/-- src: config/hosts/jiaming-US-Desktop-Infinite-RS.toml:22-23,48-145; doc/fleet.md:23 (`ws-rtx4090`); hostname
config/fleet.toml:77-79. -/
def wsRtx4090 : Card where
  host := "jiaming-US-Desktop-Infinite-RS"
  shortName := "ws-rtx4090"
  hostname := "jiaming-US-Desktop-Infinite-RS"
  role := "borrowed-gpu"
  gpuName := "NVIDIA GeForce RTX 4090"
  vramGb := 24
  tiersAllowed := ["pilot40m-sig-d8", "pilot40m-sig-d8-dual", "pilot40m-sig-cdepth", "pilot40m-sig-cdepth-dual",
    "micro", "pilot40m", "pilot40m-v3", "pilot40m-screen"] ++ emitTiers ++ ["pilot40m-v5e-leancore", "pilot40m-v5e-ctl"]

/-- src: config/hosts/ws-rtx5080-third.toml:7-9,24-25,35-56; hostname config/fleet.toml:242-248 (`ladmin-System-Product-Name`,
a vendor default naming neither box nor card). -/
def third : Card where
  host := "ws-rtx5080-third"
  shortName := "ws-rtx5080-third"
  hostname := "ladmin-System-Product-Name"
  role := "borrowed-gpu"
  gpuName := "NVIDIA GeForce RTX 5080"
  vramGb := 16
  tiersAllowed := ["micro", "pilot40m", "pilot40m-v3", "pilot40m-screen"] ++ emitTiers ++
    ["pilot40m-v5e-top100", "pilot40m-v5e-e4d7", "pilot40m-v5e-e3d4", "pilot40m-v5e-foundation"]

/-- src: config/hosts/ws-rtx5080-third-gpu1.toml:7-12,25-26,36-55; hostname config/fleet.toml:248 (the third box's, as for
GPU 0). -/
def thirdGpu1 : Card where
  host := "ws-rtx5080-third-gpu1"
  shortName := "ws-rtx5080-third-gpu1"
  hostname := "ladmin-System-Product-Name"
  role := "borrowed-gpu"
  gpuName := "NVIDIA GeForce RTX 5080"
  vramGb := 16
  tiersAllowed := ["micro", "pilot40m", "pilot40m-v3", "pilot40m-screen"] ++ emitTiers ++
    ["pilot40m-v5e-none", "pilot40m-v5e-e4d7", "pilot40m-v5e-foundation"]

/-- src: config/hosts/ws-rtx5080-top.toml:37-38,58-127; hostname config/fleet.toml:174. -/
def top : Card where
  host := "ws-rtx5080-top"
  shortName := "ws-rtx5080-top"
  hostname := "ws-rtx5080-top"
  role := "borrowed-gpu"
  gpuName := "NVIDIA GeForce RTX 5080"
  vramGb := 16
  tiersAllowed := ["micro", "pilot40m", "pilot40m-v3", "pilot40m-screen"] ++ emitTiers ++
    ["pilot40m-v5e-none", "pilot40m-v5e-e3d4"]

/-- src: config/hosts/ws-rtx5080-top-gpu1.toml:7-12,33-34,49-64; hostname config/fleet.toml:174 (the top box's: the card is
selected by `SCMD_HOST=ws-rtx5080-top-gpu1 CUDA_VISIBLE_DEVICES=1` on the same machine). -/
def topGpu1 : Card where
  host := "ws-rtx5080-top-gpu1"
  shortName := "ws-rtx5080-top-gpu1"
  hostname := "ws-rtx5080-top"
  role := "borrowed-gpu"
  gpuName := "NVIDIA GeForce RTX 5080"
  vramGb := 16
  tiersAllowed := ["micro", "pilot40m", "pilot40m-v3", "pilot40m-screen"] ++ emitTiers ++
    ["pilot40m-v5e-leancore", "pilot40m-v5e-e6d5"]

/-- The fleet: every borrowed card. -/
def fleet : List Card := [wsRtx4090, third, thirdGpu1, top, topGpu1]

/-- Every card, node1 first. -/
def cards : List Card := node1 :: fleet

/-- **The two transcriptions agree**: every card's `tiers_allowed` is the one `Gpu.hostTiers` holds for its file. -/
theorem cards_match_launch : ∀ c ∈ cards, Gpu.hostTiers.lookup c.host = some c.tiersAllowed := by decide

/-- **Host id and hostname differ on three of the six cards**: the top box's second card (its machine is GPU 0's)
and both cards of the third box (whose hostname is `ladmin-System-Product-Name`). A draw compares the hostname. -/
theorem hostname_ne_host :
    (cards.filter (fun c => c.hostname != c.host)).map (·.host) =
      ["ws-rtx5080-third", "ws-rtx5080-third-gpu1", "ws-rtx5080-top-gpu1"] ∧
    wsRtx4090.hostname = wsRtx4090.host ∧ topGpu1.hostname = top.hostname ∧ thirdGpu1.hostname = third.hostname := by
  decide

/-- The run tree the gen-1 launches are made from (`v6/gen1` @ `47b70ba`, `doc/v6-gen1-implementation-2026-10-19.md:6`). -/
def repoRoot : String := "/home/maxbrain/LeanDLLM-v6"

/-! ## TOML values: what a config file parses to -/

/-- A scalar TOML value. `other` is a value the reader does not interpret (a date, an `inf`, a nested array or
table inside an array), kept as its raw text so that a file with one still reads. -/
inductive Scalar
  | str (s : String)
  | num (q : Rat)
  | bool (b : Bool)
  | other (raw : String)
  deriving Repr, DecidableEq, Inhabited

/-- A TOML value, the subset the config files use: a scalar, an array of scalars, an inline table of scalars. -/
inductive TVal
  | scalar (s : Scalar)
  | arr (xs : List Scalar)
  | tbl (kvs : List (String × Scalar))
  deriving Repr, DecidableEq, Inhabited

@[match_pattern] abbrev TVal.str (s : String) : TVal := .scalar (.str s)
@[match_pattern] abbrev TVal.num (q : Rat) : TVal := .scalar (.num q)
@[match_pattern] abbrev TVal.bool (b : Bool) : TVal := .scalar (.bool b)

/-- A parsed file: each table's name (`""` the root; `[[a]]` entries repeat) and its key/value pairs, in file order. -/
abbrev TomlDoc := List (String × List (String × TVal))

/-- The value of `key` in the first table named `tbl`. -/
def TomlDoc.get (d : TomlDoc) (tbl key : String) : Option TVal := (d.lookup tbl).bind (·.lookup key)

def Scalar.str? : Scalar → Option String | .str s => some s | _ => none
def TVal.str? : TVal → Option String | .scalar x => x.str? | _ => none
def TVal.num? : TVal → Option Rat | .scalar (.num q) => some q | _ => none
def TVal.strs? : TVal → Option (List String) | .arr xs => xs.mapM Scalar.str? | _ => none

/-- An absolute path ending in `.toml`, over code points (so `decide` evaluates it). -/
def tomlPath (p : String) : Bool := p.toList.head? == some '/' && ".toml".toList.isSuffixOf p.toList

/-! ## 1. The host files -/

namespace Hosts

/-- A host file as `scmd.common.paths._load` reads it, with its defaults. src: scmd/common/paths.py:591-605 -/
structure HostDoc where
  role : String
  gpuName : String
  vramGb : Rat
  tiersAllowed : List String
  deriving Repr, DecidableEq

/-- The fields of a parsed host file, defaulted as the Python defaults them (`role` `"dev"`, `name` `""`,
`vram_gb` `0.0`, `tiers_allowed` `()`). A field of the wrong type reads as its default here, where Python's
`str(...)`/`float(...)` would convert or raise: such a file is outside what the cards declare. -/
def HostDoc.ofToml (d : TomlDoc) : HostDoc where
  role := ((d.get "host" "role").bind TVal.str?).getD "dev"
  gpuName := ((d.get "gpu" "name").bind TVal.str?).getD ""
  vramGb := ((d.get "gpu" "vram_gb").bind TVal.num?).getD 0
  tiersAllowed := ((d.get "gpu" "tiers_allowed").bind TVal.strs?).getD []

/-- The file of a host, under the run tree. src: scmd/common/paths.py:25-27 -/
def fileOf (host : String) : String := repoRoot ++ "/config/hosts/" ++ host ++ ".toml"

/-- What is sent: `cat` of one host file. -/
inductive Input
  | read (path : String)
  deriving Repr, DecidableEq

def Input.argv : Input → List String
  | .read p => ["cat", p]

abbrev surface : Core.Surface := { Input := Input, Obs := HostDoc }

def actuator : Core.Actuator surface :=
  { id := "cat config/hosts/<host>.toml", channel := .exec,
    admits := fun | .read p => tomlPath p }

/-- What the card constants say the file holds. -/
def Card.doc (c : Card) : HostDoc :=
  { role := c.role, gpuName := c.gpuName, vramGb := (c.vramGb : Rat), tiersAllowed := c.tiersAllowed }

/-- Every card's file and what it is predicted to hold. -/
def files : List (String × HostDoc) := cards.map (fun c => (fileOf c.host, Card.doc c))

def predict : Input → HostDoc
  | .read p => (files.lookup p).getD { role := "dev", gpuName := "", vramGb := 0, tiersAllowed := [] }

def model : Core.Model surface :=
  { MState := Unit, predict := fun _ i => predict i, next := fun _ _ => (), near := fun _ p o => decide (p = o) }

theorem model_exact (i : surface.Input) : model.exactOn i := fun _ _ h => of_decide_eq_true h

/-- The domain: a registered card's file. -/
def domain : Core.Domain surface := fun i => actuator.admits i && match i with
  | .read p => (files.lookup p).isSome

/-- **The host files' law** — a premise: reading a card's file gives back what the card constants say. -/
def HostsLink (E : Core.External surface) : Prop := Core.Link E model domain (fun _ _ => True)

/-- Under the law, a card's file declares the card's `tiers_allowed`. -/
theorem read_real {E : Core.External surface} (hL : HostsLink E) (c : Card) (hc : c ∈ cards) {s s' : E.State}
    {o : HostDoc} (hstep : E.step s (.read (fileOf c.host)) o s') : o = Card.doc c := by
  have hall : ∀ c ∈ cards, domain (.read (fileOf c.host)) = true ∧ predict (.read (fileOf c.host)) = Card.doc c := by
    decide +kernel
  have ⟨hn, _⟩ := hL s () _ o s' (hall c hc).1 trivial hstep
  have hp := (model_exact _ _ _ hn).symm
  rw [hp]
  exact (hall c hc).2

/-- **The gen-1 launch is refused on what the files say**: under the law, the `tiers_allowed` read back from any
card's file refuses `configs/pilot40m-v6-none.toml` (`check_host_allows`). -/
theorem hosts_refuse_pilot {E : Core.External surface} (hL : HostsLink E) (c : Card) (hc : c ∈ cards)
    {s s' : E.State} {o : HostDoc} (hstep : E.step s (.read (fileOf c.host)) o s') :
    (Gpu.pilotLaunch o.tiersAllowed).admits = false := by
  rw [read_real hL c hc hstep]
  apply Gpu.pilotLaunch_refused_without_label
  have hall : ∀ c ∈ cards, (Card.doc c).tiersAllowed.contains "pilot40m-v6-none" = false := by decide
  exact hall c hc

/-- **The 2026-10-24 read**, node1: each card's file under the run tree, read with `cat` and parsed by
`ScmdReal.Pipeline.Observable.hostObservable` (the trusted parser); every parsed value equalled its prediction
(`smoke` printed `MATCHES` six times), so it is recorded by reference to it. A later read that differs must be
recorded literally, and then it refutes. The bytes are not committed; `Smoke/Readbacks.lean` (`lake env lean --run Smoke/Readbacks.lean`) re-reads each file through
`hostObservable.read`, checks equality with its entry, and exits 1 on a mismatch. -/
def log20261024 : List (Core.Observation surface) :=
  (files.zip (List.range files.length)).map (fun ((p, d), n) => { n := n, input := .read p, obs := d })

theorem log20261024_status : Core.status (Core.replay model domain () log20261024) = .corroborated := by
  decide +kernel

end Hosts

/-! ## 2. The gate stanza -/

namespace Gate

/-- The S50 draft. -/
def draftPath : String := repoRoot ++ "/doc/v6-gates-draft-2026-10-19.toml"

/-- The table the scorer reads (`--gates`, `--stage S50`). -/
def table : String := "S50.thresholds"

inductive Input
  | read (path : String)
  deriving Repr, DecidableEq

def Input.argv : Input → List String
  | .read p => ["cat", p]

/-- What comes back: the parsed file. -/
abbrev surface : Core.Surface := { Input := Input, Obs := TomlDoc }

def actuator : Core.Actuator surface :=
  { id := "cat <gates>.toml", channel := .exec, admits := fun | .read p => tomlPath p }

/-- The thirteen `[S50.thresholds]` values `Scmd.Score.S50Thresholds` holds, as TOML values of a threshold record. -/
def kvsOf (θ : Scmd.Score.S50Thresholds) : List (String × TVal) :=
  [("draws_per_target", .num θ.drawsPerTarget), ("draws_min", .num θ.drawsMin),
   ("draws_min_pass128", .num θ.drawsMinPass128), ("unverified_frac_max", .num θ.unverifiedFracMax),
   ("verdict_conflicts_max", .num θ.verdictConflictsMax), ("gold_accept_frac_min", .num θ.goldAcceptFracMin),
   ("corrupt_accepted_max", .num θ.corruptAcceptedMax), ("min_abs_gain", .num θ.minAbsGain),
   ("decision_ci", .num θ.decisionCi), ("decision_resamples", .num θ.decisionResamples),
   ("decision_seed", .num θ.decisionSeed), ("holm", .bool θ.holm), ("bridge_tolerance", .num θ.bridgeTolerance)]

/-- The thirteen keys of `[S50.thresholds]` the scorer's model reads, in `kvsOf`'s order. -/
def keys : List String :=
  ["draws_per_target", "draws_min", "draws_min_pass128", "unverified_frac_max", "verdict_conflicts_max",
   "gold_accept_frac_min", "corrupt_accepted_max", "min_abs_gain", "decision_ci", "decision_resamples",
   "decision_seed", "holm", "bridge_tolerance"]

theorem kvsOf_keys (θ : Scmd.Score.S50Thresholds) : (kvsOf θ).map (·.1) = keys := rfl

/-- What the instrument reads of a parsed gates file: the `[S50.thresholds]` table at `keys`, each key the file
holds, in `keys`' order (as `Hosts.HostDoc.ofToml` reads four fields of a host file). The file's other tables and
keys are not observed: the model predicts none of them. -/
def project (d : TomlDoc) : TomlDoc := [(table, keys.filterMap (fun k => (d.get table k).map (k, ·)))]

/-- The prediction: the draft's table holds `Scmd.Score.s50Draft`'s values; any other file, nothing predicted. -/
def predict : Input → TomlDoc
  | .read p => if p = draftPath then [(table, kvsOf Scmd.Score.s50Draft)] else []

/-- Within tolerance: every predicted value is the file's (keys the model does not predict are not compared). -/
def near (p o : TomlDoc) : Bool := p.all (fun (t, kvs) => kvs.all (fun (k, v) => decide (o.get t k = some v)))

def model : Core.Model surface :=
  { MState := Unit, predict := fun _ i => predict i, next := fun _ _ => (), near := fun _ p o => near p o }

def domain : Core.Domain surface := fun i => actuator.admits i && match i with | .read p => decide (p = draftPath)

/-- **The gate stanza's law** — a premise: reading the draft gives back the values the scorer's model uses. -/
def GateLink (E : Core.External surface) : Prop := Core.Link E model domain (fun _ _ => True)

/-- **Transfer**: under the law, every threshold `Scmd.Score.s50Draft` holds is the file's. -/
theorem gate_real {E : Core.External surface} (hL : GateLink E) {s s' : E.State} {o : TomlDoc}
    (hstep : E.step s (.read draftPath) o s') :
    ∀ kv ∈ kvsOf Scmd.Score.s50Draft, o.get table kv.1 = some kv.2 := by
  have hD : domain (.read draftPath) = true := by decide +kernel
  have ⟨hn, _⟩ := hL s () _ o s' hD trivial hstep
  simp only [model, near, predict, ↓reduceIte, List.all_cons, List.all_nil, Bool.and_true,
    List.all_eq_true, decide_eq_true_eq] at hn
  intro kv hkv
  exact hn kv hkv

/-- **The 2026-10-24 read**, node1: the draft read with `cat` and parsed by `gateObservable` (`parseToml`, then
`project`: the thirteen keys of `[S50.thresholds]`). The observation IS what that read returns, and it equals the
prediction, so it is written by reference to it. Not a transcription to trust: `Smoke/Readbacks.lean` re-reads the
file through `gateObservable.read` and checks equality with this entry (exit 1 on a mismatch). Until 2026-10-24's
round-3 fix the observable returned the whole parsed file and the entry recorded only the predicted table, so the
two could not be compared for equality; the projection makes the recorded value re-derivable. -/
def log20261024 : List (Core.Observation surface) :=
  [{ n := 0, input := .read draftPath, obs := predict (.read draftPath) }]

theorem log20261024_status : Core.status (Core.replay model domain () log20261024) = .corroborated := by
  decide +kernel

end Gate

/-! ## 3. The repository -/

namespace Repo

/-- What is sent, in a tree `dir`. src: scmd/common/ids.py:145-185; scmd/data/view/spec.py:123-130 -/
inductive Input
  | revParse (dir : String)
  | status (dir : String)
  | codeSha (dir : String)
  deriving Repr, DecidableEq

def Input.dir : Input → String
  | .revParse d | .status d | .codeSha d => d

def Input.argv : Input → List String
  | .revParse d => ["git", "-C", d, "rev-parse", "HEAD"]
  | .status d => ["git", "-C", d, "status", "--porcelain"]
  | .codeSha d => ["env", "-C", d, "python", "-c", "from scmd.data.view.spec import code_sha; print(code_sha())"]

/-- What comes back: stdout's lines, right-trimmed, empty lines dropped (the exit code is not observed; the domain
is the exit-0 case). -/
abbrev surface : Core.Surface := { Input := Input, Obs := List String }

def actuator : Core.Actuator surface :=
  { id := "git | python -c code_sha", channel := .exec, admits := fun i => i.dir.toList.head? == some '/' }

/-- The model's state: a tree's head, its `status --porcelain` lines and its view code's sha. -/
structure State where
  head : String
  porcelain : List String
  codeSha : String
  deriving Repr, DecidableEq

/-- The run tree at `47b70ba`, clean, and its view code's sha (`code_sha()` re-derived 2026-10-24 on node1). -/
def pinned : State :=
  { head := "47b70ba4ad8b2e8bb3c992824e24cf6122146217", porcelain := [],
    codeSha := "73da3966a53405b49c45f984e94cf5ecc29d736ced34622bb4309e0bade7c30c" }

def predict (st : State) : Input → List String
  | .revParse _ => [st.head]
  | .status _ => st.porcelain
  | .codeSha _ => [st.codeSha]

def model : Core.Model surface :=
  { MState := State, predict := predict, next := fun st _ => st, near := fun _ p o => decide (p = o) }

theorem model_exact (i : surface.Input) : model.exactOn i := fun _ _ h => of_decide_eq_true h

def domain : Core.Domain surface := fun i => actuator.admits i && decide (i.dir = repoRoot)

/-- **The repository's law** — a premise: the run tree answers as the state it is related to. -/
def RepoLink (E : Core.External surface) (R : E.State → State → Prop) : Prop := Core.Link E model domain R

/-- `git_sha`: one lowercase-hex line is the sha, anything else `"unknown"`. src: scmd/common/ids.py:158-167 -/
def gitSha (out : List String) : String :=
  match out with
  | [s] => if !s.isEmpty && s.toList.all (fun c => c.isDigit || ('a' ≤ c && c ≤ 'f')) then s else "unknown"
  | _ => "unknown"

/-- `git_dirty`: dirty iff `status --porcelain` printed anything. src: scmd/common/ids.py:170-185 -/
def gitDirty (out : List String) : Bool := !out.isEmpty

/-- What a launch from the pinned tree records: `git_sha` the pinned head, `git_dirty = false`. -/
theorem pinned_provenance :
    gitSha (predict pinned (.revParse repoRoot)) = "47b70ba4ad8b2e8bb3c992824e24cf6122146217" ∧
      gitDirty (predict pinned (.status repoRoot)) = false := by decide

/-- **The gen-1 view was built by other view code**: its recorded `code_sha` is not the code at `47b70ba`. -/
theorem view_code_not_head : Scmd.View.v6aEncodeCodeSha ≠ pinned.codeSha := by decide

/-- **Transfer**: under the law, from the pinned state, a launch's provenance reads the pinned head and a clean tree. -/
theorem provenance_real {E : Core.External surface} {R : E.State → State → Prop} (hL : RepoLink E R)
    {s s1 s2 : E.State} (hR : R s pinned) {o1 o2 : List String}
    (h1 : E.step s (.revParse repoRoot) o1 s1) (h2 : E.step s1 (.status repoRoot) o2 s2) :
    gitSha o1 = pinned.head ∧ gitDirty o2 = false := by
  have ⟨hn1, hR1⟩ := hL s pinned _ o1 s1 (by decide +kernel) hR h1
  have ⟨hn2, _⟩ := hL s1 pinned _ o2 s2 (by decide +kernel) hR1 h2
  rw [← model_exact _ _ _ hn1, ← model_exact _ _ _ hn2]
  exact ⟨by decide, by decide⟩

/-- **The 2026-10-24 reads**, node1: the three commands in the run tree, their stdout read by `repoObservable`; each
equalled the pinned state's prediction (`smoke`: `MATCHES` three times), recorded literally. `Smoke/Readbacks.lean` (`lake env lean --run Smoke/Readbacks.lean`) runs each
entry's own argv (`IO.Process.output`, exit 0 required), reads stdout through `repoObservable.read` and checks
equality with the entry (exit 1 on a mismatch); a later commit or edit in the run tree makes it fail, which is then a
new observation to record, not this one re-read. -/
def log20261024 : List (Core.Observation surface) :=
  [{ n := 0, input := .revParse repoRoot, obs := ["47b70ba4ad8b2e8bb3c992824e24cf6122146217"] },
   { n := 1, input := .status repoRoot, obs := [] },
   { n := 2, input := .codeSha repoRoot, obs := ["73da3966a53405b49c45f984e94cf5ecc29d736ced34622bb4309e0bade7c30c"] }]

theorem log20261024_status : Core.status (Core.replay model domain pinned log20261024) = .corroborated := by
  decide +kernel

end Repo

end ScmdReal.Pipeline
