import Scmd.Evidence.Exact
import Scmd.Tok.Fit
import Scmd.View.PostBuild

/-!
# Evidence.Hashes — #2 `Scmd.Tok.Fit.TokIdDerivesClaim` and #3 `Scmd.View.ViewIdDerivesClaim`, closed by evidence

Both claims say an identity DERIVES: a pinned id is a hash of named inputs. The hash stays the External's (no
sha256 is computed in Lean); what is observed is the code's own function, run on the committed inputs:

* **#2** — `tools/evidence/tok_id.py`: `scmd.tok.cst.tokenizer.tokenizer_id_of(card, files)` (tokenizer.py:67-73) on
  the committed `scmd/tok/artifacts/cst2k_v6` (`CARD.json` and the three files `fit.py:271-272` hashes), in the run
  tree `ScmdReal.Pipeline.repoRoot`. Reported: the card's recorded id, the derived id, the sha256 of the canonical
  card without its id and of each file.
* **#3** — `tools/evidence/view_id.py`: `scmd.data.view.spec2.view_id2(spec, tokenizer_id, code)` (spec2.py:351-355)
  on the pinned view's own `manifest.json`: its `view.spec` table (`spec.raw`), `view.database_id`,
  `tokenizer.tokenizer_id` and `view.code_sha`. Reported: those four inputs (the spec by its canonical sha256), the
  recorded and the derived id.

The model predicts the recorded and derived ids to be the pinned ones (`Scmd.Tok.cst2kV6Id`,
`Scmd.View.v6aEncodeViewId`) and, for #3, the inputs to be the manifest's (`Scmd.View.v6aEncodeManifest`); the
digests of the inputs are reported, not predicted (`near` ignores them). The transfer theorems need one premise
about the External's hash, stated: that what the instrument printed as `derived` IS the claim's `idOf canon files`
(resp. `viewId2 format db tok specCanon code`) — i.e. that `idOf`/`viewId2` are instantiated as the functions the
script ran.
-/

namespace Scmd.Evidence.Hashes

/-- What is re-derived. -/
inductive Input
  /-- `tok_id.py --artifact <dir>` -/
  | tokId (artifact : String)
  /-- `view_id.py --view <dir>` -/
  | viewId (view : String)
  deriving Repr, DecidableEq

/-- `tok_id.py`'s report. -/
structure TokIdObs where
  recorded : String
  derived : String
  canonSha256 : String
  /-- (file name, sha256), by name -/
  files : List (String × String)
  deriving Repr, DecidableEq

/-- `view_id.py`'s report. -/
structure ViewIdObs where
  viewFormat : String
  databaseId : String
  tokenizerId : String
  codeSha : String
  specCanonSha256 : String
  recorded : String
  derived : String
  deriving Repr, DecidableEq

inductive Obs
  | tokId (o : TokIdObs)
  | viewId (o : ViewIdObs)
  deriving Repr, DecidableEq

abbrev surface : Core.Surface := { Input := Input, Obs := Obs }

def actuator : Core.Actuator surface where
  id := "scmd-lp tools/evidence/{tok_id,view_id}.py"
  channel := .exec
  admits := fun _ => true

/-- @mirror `ScmdReal.Pipeline.repoRoot`: the run tree (`v6/gen1` @ `47b70ba`; `ScmdReal` is not imported here). -/
def runTree : String := "/home/maxbrain/LeanDLLM-v6"

/-- The committed artifact in the run tree. -/
def pinnedArtifact : String := runTree ++ "/" ++ Scmd.Tok.Fit.artifactDir

/-- The three files the id folds, by name (`tokenizer_id_of` sorts them). -/
def tokFiles : List String := ["symbols.json", "tokenizer.json", "tokens.json"]

def domain : Core.Domain surface
  | .tokId a => a == pinnedArtifact
  | .viewId v => v == Scmd.View.PostBuild.pinnedViewDir

/-- The prediction's checked fields. -/
def near (_ : Input) (_p o : Obs) : Bool :=
  match _p, o with
  | .tokId _, .tokId x =>
    x.recorded == Scmd.Tok.cst2kV6Id && x.derived == Scmd.Tok.cst2kV6Id && x.files.map Prod.fst == tokFiles
  | .viewId _, .viewId x =>
    let m := Scmd.View.v6aEncodeManifest
    x.viewFormat == Scmd.View.format && x.databaseId == m.databaseId && x.tokenizerId == m.tokenizerId &&
      x.codeSha == m.codeSha && x.recorded == m.viewId && x.derived == m.viewId
  | _, _ => false

/-- The prediction's shape (its digests are not predicted: `near` reads only the fields above). -/
def predict : Input → Obs
  | .tokId _ => .tokId { recorded := Scmd.Tok.cst2kV6Id, derived := Scmd.Tok.cst2kV6Id, canonSha256 := "",
                         files := tokFiles.map (·, "") }
  | .viewId _ =>
    let m := Scmd.View.v6aEncodeManifest
    .viewId { viewFormat := Scmd.View.format, databaseId := m.databaseId, tokenizerId := m.tokenizerId,
              codeSha := m.codeSha, specCanonSha256 := "", recorded := m.viewId, derived := m.viewId }

def model : Core.Model surface :=
  { MState := Unit, predict := fun _ i => predict i, next := fun _ _ => (), near := near }

/-- **The derivation law**: the code's own hash, run on the committed inputs, returns the pinned id. A premise. -/
def HashLink (E : Core.External surface) : Prop := Core.Link E model domain (fun _ _ => True)

/-- **Transfer, #2**: under the law, a `tok_id.py` run on the pinned artifact closes `TokIdDerivesClaim` for the
hash it ran (the premise `hH`: the reported `derived` is `idOf canon files`). -/
theorem tokIdDerives_of_link {E : Core.External surface} (hL : HashLink E) {s s' : E.State} {o : TokIdObs}
    (hstep : E.step s (.tokId pinnedArtifact) (.tokId o) s')
    (idOf : String → List (String × String) → String) (canon : String) (files : List (String × String))
    (hH : idOf canon files = o.derived) : Scmd.Tok.Fit.TokIdDerivesClaim idOf canon files := by
  have hD : domain (.tokId pinnedArtifact) = true := by simp [domain]
  have ⟨hn, _⟩ := hL s () _ _ s' hD trivial hstep
  simp only [model, near, predict, Bool.and_eq_true, beq_iff_eq] at hn
  simp only [Scmd.Tok.Fit.TokIdDerivesClaim, hH, hn.1.2]

/-- **Transfer, #3**: under the law, a `view_id.py` run on the pinned view closes `ViewIdDerivesClaim` for the hash
it ran (the premise `hH`: the reported `derived` is `viewId2` of the reported inputs and `specCanon`). -/
theorem viewIdDerives_of_link {E : Core.External surface} (hL : HashLink E) {s s' : E.State} {o : ViewIdObs}
    (hstep : E.step s (.viewId Scmd.View.PostBuild.pinnedViewDir) (.viewId o) s')
    (viewId2 : String → String → String → String → String → String) (specCanon : String)
    (hH : viewId2 o.viewFormat o.databaseId o.tokenizerId specCanon o.codeSha = o.derived) :
    Scmd.View.ViewIdDerivesClaim viewId2 specCanon := by
  have hD : domain (.viewId Scmd.View.PostBuild.pinnedViewDir) = true := by simp [domain]
  have ⟨hn, _⟩ := hL s () _ _ s' hD trivial hstep
  simp only [model, near, predict, Bool.and_eq_true, beq_iff_eq] at hn
  obtain ⟨⟨⟨⟨⟨hf, hdb⟩, htok⟩, hcode⟩, _⟩, hder⟩ := hn
  simp only [Scmd.View.ViewIdDerivesClaim, Scmd.View.ViewIdDerives]
  rw [← hf, ← hdb, ← htok, ← hcode, hH, hder]

/-! ## The 2026-10-24 log (node1), recorded literally -/

/-- `tok_id.py` → `/data/scmd/scratch/v6/lp-evidence/tok_id.json` and `view_id.py` →
`/data/scmd/scratch/v6/lp-evidence/view_id.json`; `Smoke/Evidence.lean` re-runs both scripts and re-reads both
files (and the card's and the manifest's recorded ids from their own bytes). -/
def log20261024 : List (Core.Observation surface) :=
  [⟨0, .tokId pinnedArtifact, .tokId
      { recorded := "1fe53b24973496ab2a92f906ea4c4450997d3ac743e4572cc52482b3058f2303",
        derived := "1fe53b24973496ab2a92f906ea4c4450997d3ac743e4572cc52482b3058f2303",
        canonSha256 := "a1c9a3b59fd035cfe743e74af5f7aec96eafb8f8bcf19cc7e8526db7ad2ab85d",
        files := [("symbols.json", "a6431d7526879da21466269b91f8a5843148b54b52e14f93e69389ab7bc0e52f"),
                  ("tokenizer.json", "c571c5f1da9f31b1053ff6a1dffcc14c4ed4dea53aff6d980343e3e18ec7e1e3"),
                  ("tokens.json", "aef37f052c42a7595aea9ebac66c46378b02cb81237ec86a1a4fbc5b53d02d0e")] }⟩,
   ⟨1, .viewId Scmd.View.PostBuild.pinnedViewDir, .viewId
      { viewFormat := "scmd-view/2",
        databaseId := "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272",
        tokenizerId := "1fe53b24973496ab2a92f906ea4c4450997d3ac743e4572cc52482b3058f2303",
        codeSha := "422073515e81491951f1d0758f02940dbaca8a3e067a343274514817f9d66b4d",
        specCanonSha256 := "05ff5e98732412fa62d3bc1294a07cb97ae48ef331581a15fe0ff02ecb513b3e",
        recorded := "9ba56a785b214a99e39625bfe0c4b2f666e45ddd79271c0584aa8105b397fb89",
        derived := "9ba56a785b214a99e39625bfe0c4b2f666e45ddd79271c0584aa8105b397fb89" }⟩]

/-- **Computed**: both derivations corroborate. -/
theorem log20261024_status : Core.status (Core.replay model domain () log20261024) = .corroborated := by
  decide +kernel

theorem log20261024_all_corroborating :
    Core.replay model domain () log20261024 = [.corroborating, .corroborating] := by decide +kernel

end Scmd.Evidence.Hashes
