import Core.Core
import Scmd.Tok

/-!
# Tok.Fit — fitting cst2k_v6 as an External

The tokenizer stage of the pipeline is three CPU commands (`~/LeanDLLM-v6`, `47b70ba`):

```
tools/measure/cst2k_release.py census --db R --tokens T --out C [--texts] [--term-streams S] [--view-splits P]
tools/measure/cst2k_release.py base   --census C --db R --tokens T --out B [--word-floor F]
tools/measure/cst2k_release.py fit    --fit-text X --base B --out A          (→ python -m scmd.tok.cst.fit … [--merges M])
```
src: tools/measure/cst2k_release.py:439-534 (`cmd_census`, `_write_census`), :538-616 (`cmd_base`), :1197-1200 (`cmd_fit`),
:1256-1311 (argv); scmd/tok/cst/fit.py:218-277 (`fit_artifact`), :297-321 (`main`, `--merges`);
scmd/tok/cst/tokenizer.py:56-73 (`v_rule`, `tokenizer_id_of`).

What comes back is files: `C/census.json` (its `argv` and release), and the artifact directory's
`CARD.json` (`tokenizer_id`, `V`, `n_merges`, the base size, the rule, the fit-text record) and
`tokenizer.json` (the merges). `Scmd.Tok.Observable` parses them. The model predicts:

* the **V rule** (pre-registered): `V = 2048` if the base has at most 1,536 rows, else `2560`; the merges
  fill the rest, `V − |base|` (or `|base| + M` under `--merges M`, recorded `V_from = "n_merges given"`);
* the **pinned artifact**: for the gen-1 recipe (the v6a release, the stand-in view's `splits.json`, word
  floor 20, the V rule), the fitted card of `scmd/tok/artifacts/cst2k_v6` — `tokenizer_id`
  `1fe53b24…` (`Scmd.Tok.cst2kV6Id`), `V = 2560 = Geometry.vTok`, 303 merges over a 2,257-row base.

**Two laws, two domains.** `FitLink` is the law of the COMMANDS (`commandDomain`), the one `fit_real` transfers
through; `ReadBackLink` is the law of `cat` on the committed files (`readBackDomain`), the one `card_real` and the
hand-off use. A read-back never corroborates `FitLink`: its status is computed over the command domain, where the
log's genuine `census` and `fit` observations (the two runs that made the artifact, argv as `/usr/bin/time`
recorded it) corroborate it (`fitLink_status`, `fit_observed`). The registered domain is their union.

`base_symbols` (which symbols clear the floor) and the BPE trainer are NOT reimplemented: the base size
2,257 is the model's prediction for the pinned census at floor 20, and `tokenizer_id` is predicted, not
recomputed (no sha256 here; `TokIdDerivesClaim` names the derivation). No Mathlib and no `import Lean`.
-/

namespace Scmd.Tok.Fit
open Scmd.Geometry

/-! ## The V rule — `scmd/tok/cst/tokenizer.py:56-60` -/

/-- @mirror scmd.tok.cst.tokenizer.V_SMALL -/
def vSmall : Nat := 2048
/-- @mirror scmd.tok.cst.tokenizer.V_LARGE -/
def vLarge : Nat := 2560
/-- @mirror scmd.tok.cst.tokenizer.BASE_LIMIT -/
def baseLimit : Nat := 1536

/-- `v_rule(n_base)`: 2,048, or 2,560 if the base exceeds 1,536 rows. -/
def vRule (nBase : Nat) : Nat := if nBase ≤ baseLimit then vSmall else vLarge

/-- `fit_artifact`'s V and merge count: the V rule, or `|base| + M` for an experiment's `--merges M`.
src: scmd/tok/cst/fit.py:232-240 -/
def vOf (nBase : Nat) : Option Nat → Nat
  | none => vRule nBase
  | some m => nBase + m

/-- Any base past the limit gives the model's `V_tok`. -/
theorem vRule_large (n : Nat) (h : baseLimit < n) : vRule n = vTok := by
  unfold vRule; simp only [show ¬ n ≤ baseLimit by omega, ↓reduceIte]; rfl

/-! ## What is sent -/

/-- `census`'s argv values. -/
structure CensusArgs where
  db : String
  tokens : String
  out : String
  workers : Nat
  texts : Bool
  termStreams : Option String
  viewSplits : Option String
  dynamicLocals : Bool
  deriving Repr, DecidableEq

/-- `base`'s argv values. -/
structure BaseArgs where
  census : String
  db : String
  tokens : String
  out : String
  wordFloor : Nat
  tokensMadeBy : Option String
  dynamicLocals : Bool
  deriving Repr, DecidableEq

/-- `fit`'s argv values; `merges = none` is the V rule. -/
structure FitArgs where
  fitText : String
  base : String
  out : String
  merges : Option Nat
  deriving Repr, DecidableEq

/-- A tokenizer-stage input: a command, or a read-back (`cat`) of a file one wrote. -/
inductive Input
  | census (a : CensusArgs)
  | base (a : BaseArgs)
  | fit (a : FitArgs)
  | readBack (path : String)
  deriving Repr, DecidableEq

private def opt (flag : String) : Option String → List String
  | some v => [flag, v]
  | none => []

/-- `census`'s argv, as `sys.argv` records it in `census.json` (the script path first). -/
def CensusArgs.argv (a : CensusArgs) : List String :=
  ["tools/measure/cst2k_release.py", "census", "--db", a.db, "--tokens", a.tokens, "--out", a.out,
   "--workers", toString a.workers] ++ (if a.texts then ["--texts"] else []) ++
    opt "--term-streams" a.termStreams ++ opt "--view-splits" a.viewSplits ++
    (if a.dynamicLocals then ["--dynamic-locals"] else [])

/-- The argv the actuator runs. src: tools/measure/cst2k_release.py:1256-1311, scmd/tok/cst/fit.py:305-311 -/
def Input.argv : Input → List String
  | .census a => "python" :: a.argv
  | .base a =>
    ["python", "tools/measure/cst2k_release.py", "base", "--census", a.census, "--db", a.db, "--tokens",
     a.tokens, "--out", a.out, "--word-floor", toString a.wordFloor] ++ opt "--tokens-made-by" a.tokensMadeBy ++
      (if a.dynamicLocals then ["--dynamic-locals"] else [])
  | .fit a =>
    match a.merges with
    | none => ["python", "tools/measure/cst2k_release.py", "fit", "--fit-text", a.fitText, "--base", a.base,
               "--out", a.out]
    | some m => ["python", "-m", "scmd.tok.cst.fit", "--fit-text", a.fitText, "--base", a.base, "--out", a.out,
                 "--merges", toString m]
  | .readBack p => ["cat", p]

/-! ## What comes back -/

/-- `CARD.json` at the keys the pipeline reads. A base card has no `V_from`, `base_tokenizer_id` or
`fit_text`. src: tools/measure/cst2k_release.py:585-615, scmd/tok/cst/fit.py:247-271 -/
structure Card where
  key : String
  stage : String
  V : Nat
  nMerges : Nat
  /-- `base.n`: the base symbols, specials and `⟨self⟩` included. -/
  baseN : Nat
  selfId : Nat
  /-- `rule.word_floor`. -/
  wordFloor : Nat
  vFrom : Option String
  baseTokenizerId : Option String
  /-- `fit_text.sha256`: the fit text the merges were fit on (Article 13). -/
  fitTextSha : Option String
  /-- `database.database_id`: the release the census read. -/
  databaseId : String
  /-- `population.census.argv`: the census the base was cut from (its `--view-splits` included). -/
  censusArgv : List String
  tokenizerId : String
  deriving Repr, DecidableEq

/-- `census.json` at its `argv`. -/
structure CensusObs where
  argv : List String
  deriving Repr, DecidableEq

/-- What one input gives back. -/
inductive Obs
  | card (c : Card)
  | census (c : CensusObs)
  /-- `tokenizer.json`: the number of merges in `model.merges`. -/
  | merges (n : Nat)
  | other
  deriving Repr, DecidableEq

abbrev surface : Core.Surface := { Input := Input, Obs := Obs }

/-- The actuator: the three commands and `cat`, over `exec`. It admits what the scripts accept before
any work: a positive worker count, and a `--merges` that leaves at least one merge (`n_merges <= 0` is
refused, `fit.py:239-240`). -/
def actuator : Core.Actuator surface where
  id := "tools/measure/cst2k_release.py census|base|fit"
  channel := .exec
  admits := fun
    | .census a => decide (0 < a.workers)
    | .fit a => match a.merges with | some m => decide (0 < m) | none => true
    | _ => true

/-! ## The pinned recipe and the pinned artifact -/

/-- The gen-1 recipe, as the cst2k_v6 card records it (`population.census.argv`, `rule`, `database`). The
base and fit-text paths are not recorded by the card, so they are the recipe's parameters (the run that made the
pinned artifact used `gen1Recipe`'s). -/
structure Recipe where
  baseDir : String
  fitText : String

/-- The recipe the pinned artifact was made by, as `/usr/bin/time` recorded the two commands on node1
(`/data/scmd/scratch/v6/view/logs/base.time`: `base … --out scmd/tok/artifacts/cst2k_v6 --word-floor 20`;
`fit.time`: `python -m scmd.tok.cst.fit --fit-text /data/scmd/scratch/v6/view/fit/fit_text.txt --base
scmd/tok/artifacts/cst2k_v6 --out /data/scmd/tok/cst2k_v6/fitted`, exit status 0). -/
def gen1Recipe : Recipe where
  baseDir := "scmd/tok/artifacts/cst2k_v6"
  fitText := "/data/scmd/scratch/v6/view/fit/fit_text.txt"

/-- The gen-1 fit's `--out` (`fit.time`). Its `CARD.json` and `tokenizer.json` are byte-identical to the committed
artifact's (sha256 `d6f116f6…` and `c571c5f1…`, checked 2026-10-24). -/
def gen1FitOut : String := "/data/scmd/tok/cst2k_v6/fitted"

/-- @mirror cst2k_v6 CARD `database.release`. -/
def gen1Release : String := "/data/scmd-bench/releases/v6a-59a84fd0825ec6e1"
/-- @mirror cst2k_v6 CARD `population.census.argv` `--tokens`. -/
def gen1Tokens : String := "/data/scmd/scratch/lead-scmd/keywords/v6a/tokens.json"
/-- The census directory. -/
def gen1CensusDir : String := "/data/scmd/tok/cst2k_v6/census"
/-- @mirror cst2k_v6 CARD `population.split.source` — the stand-in view's `splits.json`. -/
def gen1ViewSplits : String := "/data/scmd/scratch/v6/view/v6a-ml-standin/splits.json"
/-- @mirror cst2k_v6 CARD `population.term_streams.path`. -/
def gen1TermStreams : String := "/data/scmd/scratch/v6/view/o1/term_streams.jsonl"
/-- @mirror cst2k_v6 CARD `rule.word_floor`. -/
def gen1WordFloor : Nat := 20

/-- The gen-1 census. -/
def gen1Census : CensusArgs where
  db := gen1Release
  tokens := gen1Tokens
  out := gen1CensusDir
  workers := 8
  texts := true
  termStreams := some gen1TermStreams
  viewSplits := some gen1ViewSplits
  dynamicLocals := false

/-- @mirror cst2k_v6 CARD `base.n` — the base the gen-1 census gives at floor 20 `[m]`. -/
def gen1BaseN : Nat := 2257
/-- @mirror cst2k_v6 CARD `base_tokenizer_id` — the base stage's id. -/
def gen1BaseId : String := "758f125b824b323a7e5d29e1d8786efe5431c14006274a6a50e7776c0fb3802d"
/-- @mirror cst2k_v6 CARD `fit_text.sha256` — the 76,108,490-line fit text (the stand-in view's train
split at epoch 99, seed 0). -/
def gen1FitTextSha : String := "a0305738cf460c0f1c768ec77cb1b2720909577b91e575f2ffcc72bad0662b2f"
/-- @mirror the v6a release id the census read (`database.database_id`). -/
def gen1DatabaseId : String := "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272"

/-- The base card the gen-1 `base` writes. -/
def pinnedBaseCard : Card where
  key := "cst2k"
  stage := "base"
  V := vRule gen1BaseN
  nMerges := vRule gen1BaseN - gen1BaseN
  baseN := gen1BaseN
  selfId := Geometry.selfId
  wordFloor := gen1WordFloor
  vFrom := none
  baseTokenizerId := none
  fitTextSha := none
  databaseId := gen1DatabaseId
  censusArgv := gen1Census.argv
  tokenizerId := gen1BaseId

/-- `fit_artifact`'s card from its base card: the base card less its id, `stage = fitted`, the base's id,
V and the merge count by `vOf`, `V_from`, the fit-text record, and the new id (`tokId`, the digest).
src: scmd/tok/cst/fit.py:245-269 -/
def fitCard (b : Card) (merges : Option Nat) (fitSha tokId : String) : Card :=
  { b with stage := "fitted", baseTokenizerId := some b.tokenizerId,
           V := vOf b.baseN merges, nMerges := vOf b.baseN merges - b.baseN,
           vFrom := some (match merges with | none => "v_rule" | some _ => "n_merges given"),
           fitTextSha := some fitSha, tokenizerId := tokId }

/-- **The pinned artifact**: `scmd/tok/artifacts/cst2k_v6/CARD.json` as the model predicts it. -/
def pinnedCard : Card := fitCard pinnedBaseCard none gen1FitTextSha cst2kV6Id

/-- The pinned card is the gen-1 tokenizer: its id, `V = V_tok`, `⟨self⟩ = 8`, 303 merges by the V rule. -/
theorem pinnedCard_facts :
    pinnedCard.tokenizerId = cst2kV6Id ∧ pinnedCard.V = vTok ∧ pinnedCard.selfId = Geometry.selfId ∧
    pinnedCard.nMerges = 303 ∧ pinnedCard.vFrom = some "v_rule" ∧
    pinnedCard.censusArgv.contains "--view-splits" = true := by decide +kernel

/-- @mirror the merge count `tokenizer.json` holds (`model.merges`). -/
def pinnedMerges : Nat := pinnedCard.nMerges

/-- The committed artifact directory (`[tokenizer] artifact` of the gen-1 view). -/
def artifactDir : String := "scmd/tok/artifacts/cst2k_v6"

/-! ## The model -/

/-- The gen-1 recipe's inputs: the census, the base at floor 20 on it, the fit by the V rule on the base;
and the read-backs of the committed artifact and the census record. -/
def inRecipe (r : Recipe) : Input → Bool
  | .census a => decide (a = gen1Census)
  | .base a => decide (a.census = gen1CensusDir ∧ a.db = gen1Release ∧ a.tokens = gen1Tokens ∧
      a.out = r.baseDir ∧ a.wordFloor = gen1WordFloor ∧ a.dynamicLocals = false)
  | .fit a => decide (a.fitText = r.fitText ∧ a.base = r.baseDir ∧ a.merges = none)
  | .readBack p => decide (p = artifactDir ++ "/CARD.json" ∨ p = artifactDir ++ "/tokenizer.json" ∨
      p = gen1CensusDir ++ "/census.json")

def predict : Input → Obs
  | .census a => .census { argv := a.argv }
  | .base _ => .card pinnedBaseCard
  | .fit _ => .card pinnedCard
  | .readBack p =>
    if p = artifactDir ++ "/CARD.json" then .card pinnedCard
    else if p = artifactDir ++ "/tokenizer.json" then .merges pinnedMerges
    else if p = gen1CensusDir ++ "/census.json" then .census { argv := gen1Census.argv }
    else .other

/-- The COMMAND domain: an admitted census, base or fit of the recipe. This is the domain of `FitLink`, the law the
transfer theorem `fit_real` uses. -/
def commandDomain (r : Recipe) : Core.Domain surface := fun i =>
  match i with
  | .readBack _ => false
  | _ => actuator.admits i && inRecipe r i

/-- The READ-BACK domain: `cat` of one of the three committed/recorded files. A read-back observes what is on disk,
not what a command does, so it corroborates `ReadBackLink` and never `FitLink`. -/
def readBackDomain : Core.Domain surface := fun i =>
  match i with
  | .readBack _ => inRecipe ⟨"", ""⟩ i
  | _ => false

/-- The registered domain: commands of the recipe and the read-backs (`commandDomain r i || readBackDomain i`). -/
def domain (r : Recipe) : Core.Domain surface := fun i => commandDomain r i || readBackDomain i

theorem domain_eq (r : Recipe) (i : Input) : domain r i = (actuator.admits i && inRecipe r i) := by
  cases i <;> simp [domain, commandDomain, readBackDomain, actuator, inRecipe]

def model : Core.Model surface where
  MState := Unit
  predict := fun _ i => predict i
  next := fun _ _ => ()
  near := fun _ p o => decide (p = o)

theorem model_exact (i : surface.Input) : model.exactOn i := fun _ _ h => of_decide_eq_true h

/-- **The tokenizer stage's law**: the gen-1 recipe's COMMANDS write the pinned files. A PREMISE (`Core.Link`),
never an axiom; its status is computed from the log by `Core.status` over `commandDomain` (`fitLink_status`), so only
an observed command corroborates it. -/
def FitLink (r : Recipe) (E : Core.External surface) : Prop :=
  Core.Link E model (commandDomain r) (fun _ _ => True)

/-- **The read-back law**: `cat` of the committed artifact and of the census record returns the pinned files. -/
def ReadBackLink (E : Core.External surface) : Prop :=
  Core.Link E model readBackDomain (fun _ _ => True)

/-- **Transfer**: under the law, the fit of the recipe's base on its fit text writes the gen-1 tokenizer:
the id the view and every gen-1 config pin, and `V = V_tok`. -/
theorem fit_real {r : Recipe} {E : Core.External surface} (hL : FitLink r E) {s s' : E.State} {o : Obs}
    (out : String) (hstep : E.step s (.fit { fitText := r.fitText, base := r.baseDir, out, merges := none }) o s') :
    ∃ c, o = .card c ∧ c.tokenizerId = cst2kV6Id ∧ c.V = vTok ∧ c.selfId = Geometry.selfId := by
  have hD : commandDomain r (.fit { fitText := r.fitText, base := r.baseDir, out, merges := none }) = true := by
    simp [commandDomain, actuator, inRecipe]
  have ⟨hn, _⟩ := hL s () _ o s' hD trivial hstep
  have h := (model_exact _ _ _ hn).symm
  exact ⟨pinnedCard, h, pinnedCard_facts.1, pinnedCard_facts.2.1, pinnedCard_facts.2.2.1⟩

/-- A card the run side can accept as the gen-1 tokenizer: `Scmd.Tok.Tokenizer.IsCst2kV6`'s three
clauses, at the card. -/
def Card.isCst2kV6 (c : Card) : Bool :=
  c.key == "cst2k" && c.stage == "fitted" && c.tokenizerId == cst2kV6Id && c.V == vTok &&
    c.selfId == Geometry.selfId

theorem pinnedCard_isCst2kV6 : pinnedCard.isCst2kV6 = true := by decide +kernel

/-- **The card's half of the tokenizer hand-off** (card → manifest → launch, `Scmd.View.tokHandoffOk`): the
fields the integrator reads off `CARD.json` — the registry key the view spec's `[tokenizer] key` and the launch's
`data.tokenizer` must equal, and the id the manifest's `tokenizer.tokenizer_id` must equal. -/
def Card.handoffFields (c : Card) : String × String := (c.key, c.tokenizerId)

theorem pinnedCard_handoffFields : pinnedCard.handoffFields = ("cst2k", cst2kV6Id) := by decide +kernel

/-- **Evidenced** (#2, `Scmd.Evidence.Hashes.HashLink`, the script re-run; on the evidence register):
`tokenizer_id` derives. With `idOf` the real `tokenizer_id_of` (sha256 of the canonical card
without its id, then `name \0 sha256(file)` for `symbols.json`, `tokenizer.json`, `tokens.json`, sorted),
`canon` the committed card's canonical JSON without the id and `files` the three files' sha256 digests,
the pinned id is `idOf canon files`. Re-derived in Python on 2026-10-24 (`1fe53b24…`); not computed here.
src: scmd/tok/cst/tokenizer.py:67-73 -/
def TokIdDerivesClaim (idOf : String → List (String × String) → String) (canon : String)
    (files : List (String × String)) : Prop :=
  idOf canon files = cst2kV6Id

/-- **Transfer of the read-back**: under the read-back law, `cat` of the committed `CARD.json` returns the gen-1
tokenizer's card. This (not `fit_real`) is what the hand-off reads (`Scmd.View.tokHandoff`). -/
theorem card_real {E : Core.External surface} (hL : ReadBackLink E) {s s' : E.State} {o : Obs}
    (hstep : E.step s (.readBack (artifactDir ++ "/CARD.json")) o s') : o = .card pinnedCard := by
  have hD : readBackDomain (.readBack (artifactDir ++ "/CARD.json")) = true := by
    simp [readBackDomain, inRecipe]
  have ⟨hn, _⟩ := hL s () _ o s' hD trivial hstep
  have h := (model_exact _ _ _ hn).symm
  simpa [model, predict] using h

/-! ## The observation log -/

/-- The gen-1 fit as it ran (`fit.time`; `merges` absent, so the V rule). -/
def gen1Fit : FitArgs := { fitText := gen1Recipe.fitText, base := gen1Recipe.baseDir, out := gen1FitOut,
                           merges := none }

/-- **The 2026-10-24 log**, node1. Two COMMAND observations — what the two commands that made the pinned artifact
wrote at their `--out`, the argv as `/usr/bin/time` recorded it (`/data/scmd/scratch/v6/view/logs/census.time` and
`fit.time`, both exit status 0): the census's `census.json` (its `argv`, parsed by `Scmd.Tok.Observable.read`), and
the fit's `CARD.json` under `gen1FitOut`, byte-identical to the committed card. Then three READ-BACKS of the
committed artifact and the census record. Every parsed value equalled its prediction, so it is recorded by reference
to it (a later read that differs must be recorded literally). The bytes are not committed, so the kernel's
`corroborated` is about these values; that the values are the world's is re-derived by `Smoke/Readbacks.lean` (`lake env lean --run Smoke/Readbacks.lean`): it reads each entry's
file (a command entry's at its `--out`, a read-back's under `ScmdReal.Pipeline.repoRoot`) through
`Scmd.Tok.Observable.fitObservable.read`, checks equality with the entry, checks each command entry's
`/usr/bin/time` record (exit 0, the entry's argv), and exits 1 on any mismatch. (The fit ran as `python -m scmd.tok.cst.fit` without `--merges`, the V rule;
`Input.argv` spells the same `FitArgs` as `cst2k_release.py fit`, which calls it.) -/
def log20261024 : List (Core.Observation surface) :=
  [{ n := 0, input := .census gen1Census, obs := .census { argv := gen1Census.argv } },
   { n := 1, input := .fit gen1Fit, obs := .card pinnedCard },
   { n := 2, input := .readBack (artifactDir ++ "/CARD.json"), obs := .card pinnedCard },
   { n := 3, input := .readBack (artifactDir ++ "/tokenizer.json"), obs := .merges pinnedMerges },
   { n := 4, input := .readBack (gen1CensusDir ++ "/census.json"), obs := .census { argv := gen1Census.argv } }]

/-- Every logged value is its input's prediction. -/
theorem log20261024_exact : ∀ x ∈ log20261024, x.obs = predict x.input := by decide +kernel

/-- A log of predicted values replays to `corroborating` inside the domain and `outOfDomain` outside it. -/
theorem replay_exactLog (D : Core.Domain surface) : ∀ (log : List (Core.Observation surface)),
    (∀ x ∈ log, x.obs = predict x.input) →
    Core.replay model D () log =
      log.map (fun x => if D x.input = true then Core.Class.corroborating else .outOfDomain)
  | [], _ => rfl
  | x :: xs, h => by
    have hx := h x (List.mem_cons_self ..)
    have ih := replay_exactLog D xs (fun y hy => h y (List.mem_cons_of_mem _ hy))
    simp only [Core.replay, Core.classify, List.map_cons]
    rw [show model.next () x.input = () from rfl, ih]
    simp [model, hx]

/-- Such a log is corroborating exactly when some entry is in the domain. -/
theorem status_exactLog (D : Core.Domain surface) (log : List (Core.Observation surface))
    (h : ∀ x ∈ log, x.obs = predict x.input) (hin : ∃ x ∈ log, D x.input = true) :
    Core.status (Core.replay model D () log) = .corroborated := by
  rw [replay_exactLog D log h]
  have h1 : Core.Class.refuting ∉
      log.map (fun x => if D x.input = true then Core.Class.corroborating else .outOfDomain) := by
    simp only [List.mem_map, not_exists, not_and]
    intro x _ hx
    split at hx <;> cases hx
  have h2 : Core.Class.corroborating ∈
      log.map (fun x => if D x.input = true then Core.Class.corroborating else .outOfDomain) := by
    obtain ⟨x, hx, hd⟩ := hin
    exact List.mem_map.2 ⟨x, hx, by simp [hd]⟩
  simp [Core.status, h1, h2]

/-- The registered link (commands and read-backs) is corroborated, for any recipe. -/
theorem log20261024_status (r : Recipe) :
    Core.status (Core.replay model (domain r) () log20261024) = .corroborated :=
  status_exactLog _ _ log20261024_exact
    ⟨_, List.mem_cons_self .., by simp [domain, commandDomain, actuator, inRecipe, gen1Census]⟩

/-- **The command law is corroborated by commands**: replayed over `commandDomain`, the read-backs drop out and the
census (in the domain of every recipe) and the fit corroborate. -/
theorem fitLink_status (r : Recipe) :
    Core.status (Core.replay model (commandDomain r) () log20261024) = .corroborated :=
  status_exactLog _ _ log20261024_exact
    ⟨_, List.mem_cons_self .., by simp [commandDomain, actuator, inRecipe, gen1Census]⟩

/-- **The `.fit` the transfer theorem goes through was observed**: the log's fit entry is the gen-1 recipe's fit
(`fit_real`'s input at `r = gen1Recipe`, `out = gen1FitOut`), inside `FitLink gen1Recipe`'s domain, and it
corroborates. -/
theorem fit_observed :
    { n := 1, input := .fit gen1Fit, obs := .card pinnedCard } ∈ log20261024 ∧
    Input.fit gen1Fit = .fit { fitText := gen1Recipe.fitText, base := gen1Recipe.baseDir, out := gen1FitOut,
                               merges := none } ∧
    Core.classify model (commandDomain gen1Recipe) () { n := 1, input := .fit gen1Fit, obs := .card pinnedCard } =
      .corroborating := by
  refine ⟨by simp [log20261024], rfl, ?_⟩
  simp [Core.classify, commandDomain, actuator, inRecipe, gen1Fit, model, predict]

/-- The read-back law is corroborated by the three read-backs. -/
theorem readBack_status :
    Core.status (Core.replay model readBackDomain () log20261024) = .corroborated :=
  status_exactLog _ _ log20261024_exact
    ⟨⟨2, .readBack (artifactDir ++ "/CARD.json"), .card pinnedCard⟩, by simp [log20261024],
      by simp [readBackDomain, inRecipe]⟩

end Scmd.Tok.Fit
