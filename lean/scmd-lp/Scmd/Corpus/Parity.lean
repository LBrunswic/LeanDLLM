import Core.Core
import Core.Instances
import Scmd.Corpus
/-!
# Corpus.Parity — the v6a release gen-1 reads, related to the v6b release scmd-check certifies (D-B5)

Gen-1's view (`config/views/v6a-ml-cst2k-encode.toml:8`) reads the Python-built v6a release `59a84fd0…`
(`Scmd.Corpus.betaPath`). The Lean-built v6b release `2a5b22d5…` (`Scmd.Corpus.pinnedPath`) is the one with a green
`scmd-check` certificate (`Scmd.Corpus.v6bCertObservation`). The maintainer ACCEPTED their parity on 2026-10-23
(**D-B5**, `docs/V6B-PLAN.md:94-96` at scmd-bench `d7502f0`): equal byte for byte but for Lean's elaboration
nondeterminism (the timeout wording, one wall-clock elab timeout) and 4 budget labels. This file states that, in
the Core language:

* **The comparison is an External** (`surface`): an input names the two release directories and which table to
  compare (`MANIFEST.json`'s `files`, path ↦ sha256; or `sufficiency.jsonl`, line ↦ text); what comes back is the
  list of entries that differ. The actuator is `Scmd.Corpus.Observable.diffManifests` / `diffLines` (a Lean
  program reading both releases read-only); the model predicts the diff from the two releases' tables
  (`diffTables`), and `ParityLink` is the premise that the real comparison answers what the model does.
* **The accepted exceptions are data** (`fileExceptions`: 17 paths, all under `text/`; `budgetExceptions`: 4
  `sufficiency.jsonl` lines), each with its cause.
* **The ruling is a human observation** (`dB5Ruling`, on `Core.Human.surface`), and the parity pressure's source
  is its id: the requirement "the two releases differ only at the accepted exceptions" is the maintainer's.
* **What gen-1's corpus rests on** (`gen1CorpusStatuses`): the v6b certificate (its articles: a kernel proof,
  `Scmd.Corpus.allPass_articles`, through `CorpusLink`) and the parity link (corroborated by the observed diff,
  whose content the ruling accepted). `files_agree_off_exceptions` is the transfer: under the parity link, every
  file of the v6a release outside the 17 exceptions is the v6b release's, byte for byte (by sha256).

What the parity does NOT give, stated: two of the certificate's 19 input files (`text/renders.jsonl`,
`text/rows.jsonl`) are exceptions (`certInputs_touched`), so the v6b certificate's DB04-renders and DB13 verdicts do
not transfer to the v6a database by the parity alone (`BetaArticlesClaim`, open), and DB05 (the pin) is the v6b
identity by construction.

Measured 2026-10-24 on node1, read-only (the two `MANIFEST.json` `files` tables, 86,583 and 86,581 entries; the two
`sufficiency.jsonl`, 981,826 lines each; the two `text/rows.jsonl`, 981,826 lines, 839 differing). No Mathlib, no
`import Lean`.
-/

namespace Scmd.Corpus.Parity

/-! ## The accepted exceptions — `docs/V6B-PLAN.md:98-147` (scmd-bench `d7502f0`) -/

/-- Why a file differs between the two releases (`docs/V6B-PLAN.md`, the "What differs" table). -/
inductive Cause
  /-- Lean's `(deterministic) timeout at \`X\`` wording, run-to-run nondeterminism. -/
  | timeoutWording
  /-- One module's wall-clock elab timeout under node1's load (`P2M.Sol.S_AutomorphicForm_exists_isOpen_…`): its
  839 rows `elab_failed`, its 829 constants rendered by the render stage, its 2 module files absent in v6b. -/
  | elabTimeout
  /-- A roundtrip budget label: `over 24 GB anon` (v6a.1's row budget) against `over 20 GB anon` (the builder's
  default) on 4 of the 30 unjudged rows. -/
  | budgetLabel
  deriving DecidableEq, Repr

/-- One `MANIFEST.json` `files` entry that differs: its path, its sha256 in each release (`none`: absent). -/
structure FileException where
  path : String
  v6a : Option String
  v6b : Option String
  causes : List Cause
  deriving DecidableEq, Repr

/-- src: `/data/scmd-bench/releases/v6a-59a84fd0825ec6e1/MANIFEST.json` and
`/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da/MANIFEST.json`, key `files` — every path whose sha256 differs,
in path order (read 2026-10-24). 14 `text/modules` files (13 timeout wording, 1 absent in v6b), `text/renders.jsonl`
(19 renders' wording and the 829 renders of the timed-out module), `text/rows.jsonl` (its 839 rows) and one
`text/src` file (absent in v6b). Every other of the 86,581 shared paths has the same sha256. -/
def fileExceptions : List FileException := [
  { path := "text/modules/Definitions.Def_CerednikDrinfeld_MumfordTower.jsonl",
    v6a := some "a5c92e33d7e5d468a1e7f2c4e14c93379aa422af5554c0582f8ebdbab5aa0ccc",
    v6b := some "12c7405dc17aa763b0f9f3f8b571f6355e4451cba3c68605aac1ca0aafdb5e9e", causes := [.timeoutWording] },
  { path := "text/modules/P2M.Sol.S_AlgebraicCurve_CurveModel_nonempty_pullback_foldr_ofPoint_pow_iso_foldr_ofPoint_pointEquivPlace_symm_of_pointEquivPlace_comp_eq_restrictAlong.jsonl",
    v6a := some "aa0ba5d5404a4177770c7386f8c4eb8d221ac1e79689d02db97604d2f6ca2b9d",
    v6b := some "243f943e26ac305d34d4a6e86895d8c4f91f824d634c71510e2175ebfd068d2e", causes := [.timeoutWording] },
  { path := "text/modules/P2M.Sol.S_AutomorphicForm_exists_isOpen_one_mem_forall_exists_isLocalTestFn_of_forall_mul_sigmaTensor_ne.jsonl",
    v6a := some "b4780ae104f48da97049398e32b4ab2900ce0f90952835a31484c9503f1a6953",
    v6b := none, causes := [.elabTimeout] },
  { path := "text/modules/P2M.Sol.S_AutomorphicForm_setIntegral_sigmaCentralizerDomain_eq_mul_apply_centralScalar_of_normClassMap_eq_mk_scalar_of_central_transfer.jsonl",
    v6a := some "2975b5fd806e38996a91f9df15871f0a4a193a4d7caf72f5a3acd79a471924ae",
    v6b := some "343d48b26a0c40e55dcac54b34bcd1016f1e029020bc9629207316016a0fe3d2", causes := [.timeoutWording] },
  { path := "text/modules/P2M.Sol.S_CerednikDrinfeld_QM_FakeEllipticCurve_Rigidification_exists_isTranslateBy_of_isIsogenyPair.jsonl",
    v6a := some "e812bb155abca7e600c10ec1ae051c566814b87b42274f7c5bd45bad28794bd7",
    v6b := some "0aa2b17bc9a2df67a8243ca3cbe94cdee8c8b01e1c536268d8fc8ea3f1c0039e", causes := [.timeoutWording] },
  { path := "text/modules/P2M.Sol.S_CerednikDrinfeld_QM_FakeEllipticCurve_exists_fullLevel_transport_and_eq_of_rigidification_normLevelTransport.jsonl",
    v6a := some "08b8d378d173302dd2a12a5ab972c32ac03dd8190d36f417c8bddcf2ece1cd0e",
    v6b := some "b094cd8986427eaf399ae5a7cbe1cdbcbf7308c46847058ba670d5a62b266e80", causes := [.timeoutWording] },
  { path := "text/modules/P2M.Sol.S_CerednikDrinfeld_QM_FakeEllipticCurve_trace_eq_of_isPullback_algebraMap_of_injective.jsonl",
    v6a := some "28298866a89cd2c5b87686b269e4e90366a49766d7a7c5c4eeb00c363067fa08",
    v6b := some "0aaced7c781b70c813eaa1f0728ea814650ce796f8dc63fbe268fe7d09938b56", causes := [.timeoutWording] },
  { path := "text/modules/P2M.Sol.S_CerednikDrinfeld_QM_ModuliTowerWitnessD_exists_algEquiv_level_comp_phi_eq_of_pt_pullback_of_two_mul_dvd.jsonl",
    v6a := some "7419e76b82cb2b94c808e1f0aa7378d1477d8ceda1e1d43f1c0856a1993eac4c",
    v6b := some "e4b5591080ee4178a77ac9d7273004139fb357a547b50b4c19b9fb6471705663", causes := [.timeoutWording] },
  { path := "text/modules/P2M.Sol.S_GoodReductionJacobian_BareDeformation_exists_pointDerivations_forall_map_hom_obstruction_cocycle_add_sub_eq_zero_of_separabilityElement_bare.jsonl",
    v6a := some "60c4f3fe5fcd718d59259680833ecef1ab1a296ce006ee6d2926a8a526b7e9aa",
    v6b := some "a4da8992ed00237e31b8160efe0bbc31b1d797cdb56965646aaffdff7ddef958", causes := [.timeoutWording] },
  { path := "text/modules/P2M.Sol.S_GoodReductionJacobian_RelativeGroupLaw_exists_bialgHom_of_schemeHomOver_of_forall_mul.jsonl",
    v6a := some "ce7746bead7f4752798e22b69a26ecb2610893869ad000115d65168e31394e5b",
    v6b := some "f5465b98aa95c1164fc10ffd9bebc8808d748ad8f677b1cec5663c56cbacec38", causes := [.timeoutWording] },
  { path := "text/modules/P2M.Sol.S_GoodReductionJacobian_RelativeGroupLaw_exists_intermediateField_forall_exists_relativeGroupLaw_of_isPullback_algebraMap.jsonl",
    v6a := some "555120a5427c116a6367102fda6b88d7314abbc2a1f83c061be0cb4f2cead360",
    v6b := some "12790f78cd70fe99933c71b6b26da53ae82fbab5dcfbd09b541ce22261035acf", causes := [.timeoutWording] },
  { path := "text/modules/P2M.Sol.S_ModularCurve_DRModelPackageLevel_comp_eq_zero_of_exists_schemeHomOver_of_depthCompLaw_of_abelJacobiPin_of_surjective_red_of_sp_eq_spPlace.jsonl",
    v6a := some "16fae584fcbd2c6566e05619843f37498fe6c8949f1bfe10c55b2320cb8541b1",
    v6b := some "af21dc25219c69ac027fff9b3b9ff431f5455e7ae91dec113f94c9877fdb4323", causes := [.timeoutWording] },
  { path := "text/modules/P2M.Sol.S_ModularCurve_SSLevelDatum_degeneracyMatrix_mul_correspondence_heckeAlphaC_heckeBetaC_of_dvd.jsonl",
    v6a := some "c9baa65e1c8c147578d594d9803a08724ad00b154a62a391bf1793bce48f41b3",
    v6b := some "30978cc5b9599e84e7bc72cc706a016e8f1da71f45222d3d35133cba5c610972", causes := [.timeoutWording] },
  { path := "text/modules/P2M.Sol.S_ModularCurve_exists_bialgHom_levelTorsion_raynaudQuotient_baseChange_spec_comp_eq_of_finPtsWitness.jsonl",
    v6a := some "ddb0ae8b43c6f926e5c38ef82acc5eab203c254a292c4a15a425b0d66a935bd9",
    v6b := some "c55aff60b9315d4f28ee6769404e84e69f7a138250bd295a5025bfeed2906bd5", causes := [.timeoutWording] },
  { path := "text/renders.jsonl",
    v6a := some "92c0f310f85f1ad937611830b57b967d62114e05a03a49657109075dd89ac64a",
    v6b := some "c9b310dc0473e38bf1b7983ebb157bc81c5214071d934a0e05b57ffab6915194", causes := [.timeoutWording, .elabTimeout] },
  { path := "text/rows.jsonl",
    v6a := some "c8f84b973b21fbfbd712e1ba25d866dd7c8c133311ac654f5392b4ce2d17f41e",
    v6b := some "849c9365c9d1f3eb30799104b87608efacc8ed49b57e0432c416ac123f958a01", causes := [.elabTimeout] },
  { path := "text/src/P2M.Sol.S_AutomorphicForm_exists_isOpen_one_mem_forall_exists_isLocalTestFn_of_forall_mul_sigmaTensor_ne.lean",
    v6a := some "4afb2bd65296a23bd6c176721a51c9d39e7af9c8530a73585263290738f68a1b",
    v6b := none, causes := [.elabTimeout] }
]

theorem fileExceptions_length : fileExceptions.length = 17 := rfl

/-- Every exception is in the text layer. -/
theorem fileExceptions_text : ∀ x ∈ fileExceptions, "text/".toList.isPrefixOf x.path.toList = true := by
  decide +kernel

/-- The paths the parity excepts. -/
def exceptedPaths : List String := fileExceptions.map (·.path)

/-- @mirror the v6a builder's row budget label (v6a.1, 24 GB). -/
def labelV6a : String := "unjudged: over 24 GB anon"
/-- @mirror the Lean builder's default row budget label (20 GB). -/
def labelV6b : String := "unjudged: over 20 GB anon"

/-- One `sufficiency.jsonl` line that differs: its 1-based line number, its target, the line in each release. The
v6b line is the v6a line with `labelV6a` replaced by `labelV6b` and nothing else (checked when the data was read:
`line_b == line_a.replace("over 24 GB anon", "over 20 GB anon")`). -/
structure BudgetException where
  line : Nat
  target : String
  v6aLine : String
  v6bLine : String
  deriving DecidableEq, Repr

/-- src: the two releases' `sufficiency.jsonl` (981,826 lines each), compared line by line 2026-10-24: exactly these
4 lines differ, and each only in its budget label. (`RELEASE.json` records the file's sha256: `3edb2d26…` in v6a,
`28620be6…` in v6b.) -/
def budgetExceptions : List BudgetException := [
  { line := 299076, target := "P2MW.S_AlgebraicGeometry_Polarisation_exists_free_complex_cech_sliceAt_stalk_and_seesaw.solution",
    v6aLine := "{\"error\":\"unjudged: over 24 GB anon\",\"n_axiomatised\":0,\"n_premises\":17,\"ok\":false,\"target\":\"P2MW.S_AlgebraicGeometry_Polarisation_exists_free_complex_cech_sliceAt_stalk_and_seesaw.solution\",\"unjudged\":true}",
    v6bLine := "{\"error\":\"unjudged: over 20 GB anon\",\"n_axiomatised\":0,\"n_premises\":17,\"ok\":false,\"target\":\"P2MW.S_AlgebraicGeometry_Polarisation_exists_free_complex_cech_sliceAt_stalk_and_seesaw.solution\",\"unjudged\":true}" },
  { line := 299471, target := "P2MW.S_AlgebraicGeometry_Polarisation_forall_exists_baseChange_iff_forall_exists_pullbackSection_of_quasiIso_cech_sliceAt_stalk_of_forall.solution",
    v6aLine := "{\"error\":\"unjudged: over 24 GB anon\",\"n_axiomatised\":0,\"n_premises\":11,\"ok\":false,\"target\":\"P2MW.S_AlgebraicGeometry_Polarisation_forall_exists_baseChange_iff_forall_exists_pullbackSection_of_quasiIso_cech_sliceAt_stalk_of_forall.solution\",\"unjudged\":true}",
    v6bLine := "{\"error\":\"unjudged: over 20 GB anon\",\"n_axiomatised\":0,\"n_premises\":11,\"ok\":false,\"target\":\"P2MW.S_AlgebraicGeometry_Polarisation_forall_exists_baseChange_iff_forall_exists_pullbackSection_of_quasiIso_cech_sliceAt_stalk_of_forall.solution\",\"unjudged\":true}" },
  { line := 299487, target := "P2MW.S_AlgebraicGeometry_Polarisation_forall_exists_pullbackSection_eq_iff_exists_comp_eq_of_mem_range.solution",
    v6aLine := "{\"error\":\"unjudged: over 24 GB anon\",\"n_axiomatised\":0,\"n_premises\":22,\"ok\":false,\"target\":\"P2MW.S_AlgebraicGeometry_Polarisation_forall_exists_pullbackSection_eq_iff_exists_comp_eq_of_mem_range.solution\",\"unjudged\":true}",
    v6bLine := "{\"error\":\"unjudged: over 20 GB anon\",\"n_axiomatised\":0,\"n_premises\":22,\"ok\":false,\"target\":\"P2MW.S_AlgebraicGeometry_Polarisation_forall_exists_pullbackSection_eq_iff_exists_comp_eq_of_mem_range.solution\",\"unjudged\":true}" },
  { line := 302450, target := "P2MW.S_AlgebraicGeometry_RelEffCartierDiv_exists_I_eq_zeroSchemeIdeal_of_eulerChar_eq.T1Ws13.invModuleSection_comp_eqToHom",
    v6aLine := "{\"error\":\"unjudged: over 24 GB anon\",\"n_axiomatised\":0,\"n_premises\":5,\"ok\":false,\"target\":\"P2MW.S_AlgebraicGeometry_RelEffCartierDiv_exists_I_eq_zeroSchemeIdeal_of_eulerChar_eq.T1Ws13.invModuleSection_comp_eqToHom\",\"unjudged\":true}",
    v6bLine := "{\"error\":\"unjudged: over 20 GB anon\",\"n_axiomatised\":0,\"n_premises\":5,\"ok\":false,\"target\":\"P2MW.S_AlgebraicGeometry_RelEffCartierDiv_exists_I_eq_zeroSchemeIdeal_of_eulerChar_eq.T1Ws13.invModuleSection_comp_eqToHom\",\"unjudged\":true}" }
]

theorem budgetExceptions_length : budgetExceptions.length = 4 := rfl

/-- src: the two releases' `text/rows.jsonl`, compared line by line 2026-10-24: 839 of 981,826 lines differ, the
timed-out module's rows (`Cause.elabTimeout`). -/
def textRowsDifferingLines : Nat := 839

/-- src: `v6bCertPath` key `inputs[].file` — the 19 files `scmd-check certify` read, each `matches_manifest`. -/
def certInputs : List String :=
  ["text/renders.jsonl", "text/rows.jsonl", "constants.jsonl", "ambient.jsonl", "rows.jsonl",
   "relations/aliases.jsonl", "relations/equations.jsonl", "relations/structures.jsonl", "exclusions.jsonl",
   "names.jsonl", "levels.jsonl", "dag/strs.jsonl", "dag/lvl.i64", "dag/tag.u8", "dag/f0.i64", "dag/f1.i64",
   "dag/f2.i64", "dag/f3.i64", "dag/f4.i64"]

/-- **Two of the certificate's inputs are excepted**: the text layer's renders and rows. The other 17 are
byte-identical between the releases (under the parity link). -/
theorem certInputs_touched : certInputs.filter (fun f => exceptedPaths.contains f) =
    ["text/renders.jsonl", "text/rows.jsonl"] := by decide +kernel

/-! ## Tables and their difference -/

/-- A release table: `MANIFEST.json`'s `files` (path ↦ sha256), or `sufficiency.jsonl` (line number ↦ line). -/
abbrev Table := List (String × String)

/-- The value a table records for a key (the first entry; a JSON object's keys are distinct). -/
def tlookup : Table → String → Option String
  | [], _ => none
  | (k, v) :: t, p => if k = p then some v else tlookup t p

theorem mem_keys_of_tlookup {a : Table} {p v : String} (h : tlookup a p = some v) : p ∈ a.map Prod.fst := by
  induction a with
  | nil => simp [tlookup] at h
  | cons x t ih =>
    obtain ⟨k, w⟩ := x
    simp only [tlookup] at h
    split at h
    · rename_i hk; subst hk; simp
    · exact List.mem_cons_of_mem _ (ih h)

/-- One differing entry: the key and each side's value (`none`: absent on that side). -/
structure DiffEntry where
  key : String
  left : Option String
  right : Option String
  deriving DecidableEq, Repr, Inhabited

/-- The keys whose values differ: the left table's keys, then the right's that the left lacks. -/
def diffKeys (a b : Table) : List String :=
  (a.map Prod.fst ++ (b.map Prod.fst).filter (fun p => (tlookup a p).isNone)).filter
    (fun p => tlookup a p != tlookup b p)

/-- The difference of two tables. -/
def diffTables (a b : Table) : List DiffEntry := (diffKeys a b).map (fun p => ⟨p, tlookup a p, tlookup b p⟩)

/-- **The difference is complete**: a key on which the tables disagree is in it. -/
theorem mem_diffTables {a b : Table} {p : String} (h : tlookup a p ≠ tlookup b p) :
    (⟨p, tlookup a p, tlookup b p⟩ : DiffEntry) ∈ diffTables a b := by
  refine List.mem_map.2 ⟨p, ?_, rfl⟩
  simp only [diffKeys, List.mem_filter, List.mem_append, bne_iff_ne, ne_eq]
  refine ⟨?_, h⟩
  cases ha : tlookup a p with
  | some v => exact .inl (mem_keys_of_tlookup ha)
  | none =>
    cases hb : tlookup b p with
    | none => rw [ha, hb] at h; exact absurd rfl h
    | some w => exact .inr ⟨mem_keys_of_tlookup hb, by simp⟩

/-- Two diffs hold the same entries. -/
def sameEntries (p o : List DiffEntry) : Bool :=
  p.length == o.length && p.all (o.contains ·) && o.all (p.contains ·)

theorem sameEntries_sub {p o : List DiffEntry} (h : sameEntries p o = true) : ∀ e ∈ p, e ∈ o := by
  intro e he
  simp only [sameEntries, Bool.and_eq_true, List.all_eq_true] at h
  simpa using h.1.2 e he

theorem sameEntries_sup {p o : List DiffEntry} (h : sameEntries p o = true) : ∀ e ∈ o, e ∈ p := by
  intro e he
  simp only [sameEntries, Bool.and_eq_true, List.all_eq_true] at h
  simpa using h.2 e he

/-! ## The comparison as an External -/

/-- What a release is, for the comparison: its two tables. -/
structure Content where
  files : Table
  sufficiency : Table

/-- The model's state: the two releases (v6a first). -/
structure MState where
  v6a : Content
  v6b : Content

/-- A comparison command: the two release directories, and the table. -/
inductive Cmd
  /-- Compare `<a>/MANIFEST.json` and `<b>/MANIFEST.json`, key `files`. -/
  | manifestFiles (a b : String)
  /-- Compare `<a>/sufficiency.jsonl` and `<b>/sufficiency.jsonl`, line by line. -/
  | sufficiencyLines (a b : String)
  deriving DecidableEq, Repr, Inhabited

/-- The argv: the smoke runs the comparison (`Smoke/Corpus.lean`, `Scmd.Corpus.Observable.diffManifests` /
`diffLines`). -/
def Cmd.argv : Cmd → List String
  | .manifestFiles a b => ["lake", "env", "lean", "--run", "Smoke/Corpus.lean", "parity-manifest", a, b]
  | .sufficiencyLines a b => ["lake", "env", "lean", "--run", "Smoke/Corpus.lean", "parity-sufficiency", a, b]

/-- The comparison surface: a command in, the differing entries out. -/
abbrev surface : Core.Surface := { Input := Cmd, Obs := List DiffEntry }

/-- The actuator admits absolute release directories. -/
def Cmd.admits : Cmd → Bool
  | .manifestFiles a b => absPath a && absPath b
  | .sufficiencyLines a b => absPath a && absPath b

/-- The comparison actuator: a Lean program reading both releases, read-only. -/
def actuator : Core.Actuator surface := { id := "scmd-lp release-diff", channel := .script, admits := Cmd.admits }

/-- The predicted diff. -/
def predict (ms : MState) : Cmd → List DiffEntry
  | .manifestFiles .. => diffTables ms.v6a.files ms.v6b.files
  | .sufficiencyLines .. => diffTables ms.v6a.sufficiency ms.v6b.sufficiency

/-- The comparison model: exact on the set of entries; the releases do not change. -/
def model : Core.Model surface :=
  { MState := MState, predict := predict, next := fun ms _ => ms, near := fun _ p o => sameEntries p o }

/-- The domain: the v6a release against the v6b release, in that order. -/
def domain : Core.Domain surface := fun c =>
  c.admits && match c with
    | .manifestFiles a b => a == betaPath && b == pinnedPath
    | .sufficiencyLines a b => a == betaPath && b == pinnedPath

/-- **The parity link** — a premise, never an axiom: the real comparison of the two releases answers the
difference of the tables the model holds. Its content is that the comparison program reads both files faithfully. -/
def ParityLink (E : Core.External surface) (R : E.State → MState → Prop) : Prop :=
  Core.Link E model domain R

def manifestCmd : Cmd := .manifestFiles betaPath pinnedPath
def sufficiencyCmd : Cmd := .sufficiencyLines betaPath pinnedPath

theorem manifestCmd_in_domain : domain manifestCmd = true := by decide +kernel
theorem sufficiencyCmd_in_domain : domain sufficiencyCmd = true := by decide +kernel

/-- The accepted file exceptions as diff entries. -/
def acceptedFileDiff : List DiffEntry := fileExceptions.map (fun x => ⟨x.path, x.v6a, x.v6b⟩)

/-- The accepted budget-label exceptions as diff entries (key: the line number). -/
def acceptedSufficiencyDiff : List DiffEntry :=
  budgetExceptions.map (fun b => ⟨toString b.line, some b.v6aLine, some b.v6bLine⟩)

/-- An entry is one the ruling accepts. -/
def Accepted : Cmd → DiffEntry → Bool
  | .manifestFiles .., e => acceptedFileDiff.contains e
  | .sufficiencyLines .., e => acceptedSufficiencyDiff.contains e

/-! ## The observations, and the ruling -/

/-- **The comparison log**, measured 2026-10-24 on node1 (read-only): the manifest comparison returned exactly the 17
file exceptions, the sufficiency comparison exactly the 4 budget lines. `Smoke/Corpus.lean parity-manifest`
re-runs the first through the Lean actuator. -/
def parityLog : List (Core.Observation surface) :=
  [⟨0, manifestCmd, acceptedFileDiff⟩, ⟨1, sufficiencyCmd, acceptedSufficiencyDiff⟩]

/-- Every observed difference is an accepted one. -/
theorem parityLog_accepted : ∀ x ∈ parityLog, ∀ e ∈ x.obs, Accepted x.input e = true := by decide +kernel

/-- The id the parity pressure cites: the maintainer's ruling. -/
def dB5RulingId : String := "human:5 D-B5 (maintainer, 2026-10-23)"

/-- **The maintainer's ruling D-B5**, as an observation on the human surface: spontaneous words, never predicted,
the ground truth (`Core.Human.model`). Recorded at `docs/V6B-PLAN.md:94-96` in scmd-bench (`~/scmd-bench-v2` @
`d7502f0`, the file's sha256 `95d58e87d409e58917994d74cc791ac5c1489e85222936c470c45ccc0ef7dcea`; commit `f55149b`
"parity ACCEPTED (D-B5, maintainer 2026-10-23)"). Its number continues `Scmd.Pressures.rulings` (0–4). -/
def dB5Ruling : Core.Observation Core.Human.surface :=
  ⟨5, .listen, "D-B5 (maintainer, 2026-10-23, \"Accept + merge\"): the Lean builder's parity with v6a is ACCEPTED " ++
    "modulo Lean's elaboration nondeterminism (the timeout wording, a wall-clock elab timeout) and 4 budget labels, " ++
    "on the evidence below; main fast-forwards to v6b/v6a1-port. [docs/V6B-PLAN.md:94-96, scmd-bench d7502f0, sha256 " ++
    "95d58e87d409e58917994d74cc791ac5c1489e85222936c470c45ccc0ef7dcea]"⟩

/-- The ruling corroborates the human model, whatever its confirmation hash. -/
theorem dB5Ruling_corroborates (sha : String → String) :
    Core.classify (Core.Human.model sha) (fun _ => true) () dB5Ruling = .corroborating := rfl

/-- **The parity pressure**: every difference a comparison of the two releases returns is one D-B5 accepts. Its
source is the ruling. -/
def parityPressure : Core.Pressure surface model where
  id := "corpus.v6a_v6b_parity_d_b5"
  source := dB5RulingId
  domain := domain
  goal := fun t _ => ∀ x ∈ t, ∀ e ∈ x.2, Accepted x.1 e = true

/-- The parity pressure is tolerant: the comparison's tolerance is exact on the set of entries. -/
theorem parityPressure_tolerant : parityPressure.Tolerant := by
  intro t t' _ hn hg
  induction hn with
  | nil => intro x hx; cases hx
  | @cons i p o tt tt' hpo _ ih =>
    intro x hx e he
    rcases List.mem_cons.1 hx with h | h
    · subst h
      exact hg (i, p) (List.mem_cons_self ..) e (sameEntries_sup hpo e he)
    · exact ih (fun y hy => hg y (List.mem_cons_of_mem _ hy)) x h e he

/-- The model state D-B5 describes: its diffs are exactly the accepted ones. -/
def ParityHolds (ms : MState) : Prop :=
  sameEntries (diffTables ms.v6a.files ms.v6b.files) acceptedFileDiff = true ∧
    sameEntries (diffTables ms.v6a.sufficiency ms.v6b.sufficiency) acceptedSufficiencyDiff = true

/-- Where the parity holds, the log corroborates the link. -/
theorem parityLog_corroborates (ms : MState) (h : ParityHolds ms) :
    Core.status (Core.replay model domain ms parityLog) = .corroborated := by
  simp only [parityLog, Core.replay, Core.classify, ↓reduceIte, model, predict, manifestCmd, sufficiencyCmd, h.1, h.2]
  rfl

/-- **The transfer: files.** Under the parity link, a real manifest comparison whose every entry the ruling accepts
makes every file of the v6a release outside the 17 exceptions the v6b release's (same sha256, or both absent). -/
theorem files_agree_off_exceptions {E : Core.External surface} {R : E.State → MState → Prop}
    (hL : ParityLink E R) {s s' : E.State} {ms : MState} (hR : R s ms) {o : List DiffEntry}
    (hstep : E.step s manifestCmd o s') (ho : ∀ e ∈ o, Accepted manifestCmd e = true) :
    ∀ p, p ∉ exceptedPaths → tlookup ms.v6a.files p = tlookup ms.v6b.files p := by
  intro p hp
  apply Classical.byContradiction
  intro hne
  have ⟨hn, _⟩ := hL s ms manifestCmd o s' manifestCmd_in_domain hR hstep
  have hin := sameEntries_sub hn _ (mem_diffTables hne)
  have hacc := ho _ hin
  simp only [Accepted, manifestCmd, acceptedFileDiff, List.contains_iff_mem, List.mem_map] at hacc
  obtain ⟨x, hx, hxe⟩ := hacc
  exact hp (List.mem_map.2 ⟨x, hx, congrArg DiffEntry.key hxe⟩)

/-- The keys the budget exceptions name. -/
def exceptedLines : List String := budgetExceptions.map (toString ·.line)

/-- **The transfer: sufficiency.** Likewise every `sufficiency.jsonl` line outside the 4 budget lines is the same in
both releases. -/
theorem sufficiency_agree_off_exceptions {E : Core.External surface} {R : E.State → MState → Prop}
    (hL : ParityLink E R) {s s' : E.State} {ms : MState} (hR : R s ms) {o : List DiffEntry}
    (hstep : E.step s sufficiencyCmd o s') (ho : ∀ e ∈ o, Accepted sufficiencyCmd e = true) :
    ∀ p, p ∉ exceptedLines → tlookup ms.v6a.sufficiency p = tlookup ms.v6b.sufficiency p := by
  intro p hp
  apply Classical.byContradiction
  intro hne
  have ⟨hn, _⟩ := hL s ms sufficiencyCmd o s' sufficiencyCmd_in_domain hR hstep
  have hin := sameEntries_sub hn _ (mem_diffTables hne)
  have hacc := ho _ hin
  simp only [Accepted, sufficiencyCmd, acceptedSufficiencyDiff, List.contains_iff_mem, List.mem_map] at hacc
  obtain ⟨b, hb, hbe⟩ := hacc
  exact hp (List.mem_map.2 ⟨b, hb, congrArg DiffEntry.key hbe⟩)

/-- Each certificate input outside the two excepted ones is the same file in both releases, under the link. -/
theorem certInputs_agree {E : Core.External surface} {R : E.State → MState → Prop}
    (hL : ParityLink E R) {s s' : E.State} {ms : MState} (hR : R s ms) {o : List DiffEntry}
    (hstep : E.step s manifestCmd o s') (ho : ∀ e ∈ o, Accepted manifestCmd e = true) :
    ∀ f ∈ certInputs, f ≠ "text/renders.jsonl" → f ≠ "text/rows.jsonl" →
      tlookup ms.v6a.files f = tlookup ms.v6b.files f := by
  intro f hf h1 h2
  apply files_agree_off_exceptions hL hR hstep ho
  intro hm
  have : f ∈ certInputs.filter (fun f => exceptedPaths.contains f) :=
    List.mem_filter.2 ⟨hf, by simpa using hm⟩
  rw [certInputs_touched] at this
  simp at this
  rcases this with h | h <;> contradiction

/-! ## What the gen-1 headline's corpus rests on -/

/-- open: the v6b certificate's articles also hold of the v6a database, read as the checkers would read it
(`fBeta`, a `Flat` loaded from `betaPath`). NOT established: `scmd-check certify` has never run on `59a84fd0…`;
the parity makes 17 of the certificate's 19 inputs byte-identical (`certInputs_agree`) but not `text/renders.jsonl`
and `text/rows.jsonl`, which DB04 (renders) and DB13 read, and DB05 is the v6b pin by construction. -/
def BetaArticlesClaim (fBeta : ScmdCheck.Flat) : Prop :=
  ∀ r ∈ articleVerdicts fBeta (hexDigest? betaDatabaseId), r.2 = .pass

/-- The statuses the gen-1 corpus rests on: the corpus link's, replayed on the v6b certificate, and the parity
link's, replayed on the comparison log. -/
def gen1CorpusStatuses (msC : Scmd.Corpus.MState) (msP : MState) : List Core.Status :=
  [Core.status (Core.replay Scmd.Corpus.model Scmd.Corpus.domain msC [v6bCertObservation]),
   Core.status (Core.replay model domain msP parityLog)]

/-- The tier of gen-1's corpus claim: the checkers' correctness (`allPass_articles`, kernel) joined with the two
links' statuses. -/
def gen1CorpusTier (msC : Scmd.Corpus.MState) (msP : MState) : Core.Tier :=
  Core.effectiveTier .kernel (gen1CorpusStatuses msC msP)

/-- **Both links corroborated, the corpus claim is evidence-tier**: it rests on the v6b certificate and the parity,
nothing else. -/
theorem gen1CorpusTier_evidence (msC : Scmd.Corpus.MState) (msP : MState)
    (hrec : msC.flat.recorded.map Digest.hex = some pinnedDatabaseId)
    (hart : articleVerdicts msC.flat (hexDigest? pinnedDatabaseId) = v6bArticles) (hP : ParityHolds msP) :
    gen1CorpusTier msC msP = .evidence := by
  have h1 : Core.status (Core.replay Scmd.Corpus.model Scmd.Corpus.domain msC [v6bCertObservation]) =
      .corroborated := by
    simp only [Core.replay, v6bCert_corroborates msC hrec hart]
    rfl
  simp only [gen1CorpusTier, gen1CorpusStatuses, h1, parityLog_corroborates msP hP]
  rfl

/-- **The gen-1 corpus, assembled.** Under the corpus link and the parity link: a green v6b certificate observed on
the pinned release makes the constitution's certified articles hold of the database the model's v6b `Flat`
denotes, and a manifest comparison the ruling accepts makes every v6a file outside the 17 text-layer exceptions the
v6b release's. -/
theorem gen1_database_rests_on {EC : Core.External Scmd.Corpus.surface}
    {RC : EC.State → Scmd.Corpus.MState → Prop} (hC : CorpusLink EC RC) {sc sc' : EC.State}
    {msC : Scmd.Corpus.MState} (hRC : RC sc msC) {oc : Obs} {c : CertObs}
    (hcert : EC.step sc (certifyPinned none) oc sc') (hc : oc.cert = some c) (hpass : ∀ r ∈ c.articles, r.2 = .pass)
    {EP : Core.External surface} {RP : EP.State → MState → Prop} (hP : ParityLink EP RP) {sp sp' : EP.State}
    {msP : MState} (hRP : RP sp msP) {op : List DiffEntry} (hdiff : EP.step sp manifestCmd op sp')
    (hacc : ∀ e ∈ op, Accepted manifestCmd e = true) :
    (∃ p, hexDigest? pinnedDatabaseId = some p ∧ msC.database.digest = p ∧
      SCMDB.Constitution.DB02 msC.database ∧ SCMDB.Constitution.DB04 msC.database ∧
      SCMDB.Constitution.DB12 msC.database ∧ SCMDB.Constitution.DB13 msC.database) ∧
    (∀ f, f ∉ exceptedPaths → tlookup msP.v6a.files f = tlookup msP.v6b.files f) := by
  obtain ⟨p, hp, hd, h02, h04, h12, h13, _⟩ := certify_green_transfers hC hRC hcert hc hpass
  exact ⟨⟨p, hp, hd, h02, h04, h12, h13⟩, files_agree_off_exceptions hP hRP hdiff hacc⟩

end Scmd.Corpus.Parity
