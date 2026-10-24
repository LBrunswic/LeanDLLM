import Core.Core
import Constitution
import ScmdCheck.Flat
import ScmdCheck.Check
import ScmdCheck.Assume
/-!
# Corpus — the v6b corpus as a Core external: build, release, store, certify

The corpus is scmd-bench's product, and to LeanDLLM it is a world-facing thing: a directory of bytes on node1
that a pipeline of executables writes and a certified checker reads. This file states it in the Core language.

* **Surface.** Inputs are the four commands of the v6b toolchain (`scmd-build build <spec>`, `scmd-build release
  <spec>`, `scmd-build db <release> <out.sqlite>`, `scmd-check certify <release> --pin <id> --out <cert.json>`)
  plus `inspect`, the read of a release's own `RELEASE.json`/`MANIFEST.json`. Observables are the exit code, the
  release's recorded identity and counts, and a certificate's verdict per article.
* **Two releases.** The domain holds both: the Lean-built v6b release `2a5b22d5…` (the one `scmd-check` certifies)
  and the Python-built v6a release `59a84fd0…` (the one gen-1's view reads, `gen1ViewDatabaseId`). The model's
  state carries both releases' records (`MState.release`, `MState.beta`). What relates them is the maintainer's
  accepted parity (D-B5), stated with its exceptions as data in `Scmd/Corpus/Parity.lean`.
* **Actuator.** Channel `exec`; it admits a well-formed argv under the pinned toolchain.
* **Model.** The state is the release *as the checkers read it*: a `ScmdCheck.Flat`, whose denotation
  `Flat.denote` is a constitution `Database Nat`, beside the release's own bookkeeping. Its prediction for
  `certify` is the proved checkers' verdicts on that `Flat` (`articleVerdicts`, the table `ScmdCheck.Cert.verdicts`
  computes), so a pass means what `checkDB02_correct` … `checkDB07_correct` say it means.
* **Link.** `CorpusLink` is a `def … : Prop`, a premise, never an axiom. Under it, a green certificate observed on
  the pinned release transfers to the constitution's own articles of the denoted database
  (`certify_green_transfers`).

What the certificate does NOT cover is stated, not hidden: `Constitutional` also asks DB01, DB03, DB03k, DB09 and
the roundtrip (`Certified`) of every judged row, none of which `scmd-check` decides (`ConstitutionalBeyondCert`).

Sources: `.lake/packages/scmd-spec/spec/Constitution.lean` (Parts II–IV), `ScmdCheck/{Flat,Check,Assume,Cert,Cli}.lean`,
`ScmdBuild/Cli.lean` (usage, lines 55-61), `docs/V6B-PLAN.md`, `docs/V6B-W3-CHECK.md`, the pinned release
`/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da/{RELEASE,MANIFEST}.json` and the v6a release
`/data/scmd-bench/releases/v6a-59a84fd0825ec6e1/{RELEASE,MANIFEST}.json` (both read 2026-10-24, node1, read-only),
and the v6b certificate `/home/maxbrain/nvme/scmd-bench/v6b/integ/checkers/cert.json` (2026-10-23 19:34, node1).

No `import Lean`: `ScmdCheck.Flat`, `.Check` and `.Assume` import only `Constitution` and `Std.Data.HashSet`.
-/

open SCMDB.Constitution

namespace Scmd.Corpus

/-! ## Digests as hex — `ScmdCheck/Load/Release.lean:131-144` -/

/-- One hex digit's value. -/
def hexDigit? (c : Char) : Option Nat :=
  if '0' ≤ c && c ≤ '9' then some (c.toNat - 48)
  else if 'a' ≤ c && c ≤ 'f' then some (c.toNat - 87)
  else if 'A' ≤ c && c ≤ 'F' then some (c.toNat - 55) else none

/-- Pairs of hex digits into bytes. -/
def hexPairs? : List Char → Option (List Nat)
  | a :: b :: t => do
    let x ← hexDigit? a
    let y ← hexDigit? b
    let r ← hexPairs? t
    pure ((16 * x + y) :: r)
  | [] => some []
  | [_] => none

/-- src: `.lake/packages/scmd-check/lean/scmd-check/ScmdCheck/Load/Release.lean:131-144` (`hexBytes`) — a hex
string as the constitution's `Digest`. An odd length or a non-hex character is `none`. -/
def hexDigest? (s : String) : Option Digest := (hexPairs? s.toList).map (⟨·⟩)

/-- A byte as two lowercase hex digits. -/
def byteHex (b : Nat) : String :=
  let d (n : Nat) : Char := if n < 10 then Char.ofNat (48 + n) else Char.ofNat (87 + n)
  String.ofList [d ((b / 16) % 16), d (b % 16)]

/-- A digest as lowercase hex, the spelling `MANIFEST.json` records. -/
def Digest.hex (d : Digest) : String := String.join (d.bytes.map byteHex)

/-- Whether a string is a sha256 in lowercase hex (64 digits), the only pin spelling the actuator admits. -/
def isSha256Hex (s : String) : Bool :=
  s.length == 64 && s.toList.all (fun c => ('0' ≤ c && c ≤ '9') || ('a' ≤ c && c ≤ 'f'))

/-! ## The pinned release -/

/-- The pinned v6b release directory (node1). -/
def pinnedPath : String := "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da"

/-- src: `/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da/RELEASE.json` key `database_id` (= `MANIFEST.json`
key `database_id`). -/
def pinnedDatabaseId : String := "2a5b22d52b99f0dadc4458cf4f33143cab55ffb7ea58bf360c96de3c8df7003a"

/-- src: `/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da/MANIFEST.json` key `format`. -/
def pinnedFormat : String := "scmdb/5"

/-- src: `MANIFEST.json` `source.toolchain` of the pinned release, and this package's `lean-toolchain`. -/
def pinnedToolchain : String := "leanprover/lean4:v4.34.0"

/-- The counts a release records about itself, as the corpus observable reports them. -/
structure Counts where
  /-- `MANIFEST.json` `counts.examples.n_rows`: the target rows. -/
  rows : Nat
  /-- `RELEASE.json` `roundtrip_gate.n_sufficiency_unjudged`: rows kept, not certified (LC.DB.03r amendment). -/
  unjudged : Nat
  /-- `MANIFEST.json` `counts.merge.n_constants`. -/
  constants : Nat
  /-- `MANIFEST.json` `counts.merge.n_modules`. -/
  modules : Nat
  deriving DecidableEq, Repr, Inhabited

/-- src: `/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da/{MANIFEST,RELEASE}.json` — the pinned release's
counts, read 2026-10-24: `counts.examples.n_rows` 981,826; `roundtrip_gate.n_sufficiency_unjudged` 30;
`counts.merge.n_constants` 2,195,742; `counts.merge.n_modules` 74,396. -/
def pinnedCounts : Counts := { rows := 981826, unjudged := 30, constants := 2195742, modules := 74396 }

/-- src: `MANIFEST.json` `counts.examples.n_target_theorems` (Article 7's `nIn`) and `n_excluded`. -/
def pinnedTargetTheorems : Nat := 1724549
/-- src: `MANIFEST.json` `counts.examples.n_excluded`. -/
def pinnedExcluded : Nat := 742723

/-- @mirror database_id (`config/views/v6a-ml-cst2k-encode.toml:8`) — the release the gen-1 view at `47b70ba`
actually pins: `v6.beta-59a84fd0825ec6e1`, not the v6b release above. -/
def gen1ViewDatabaseId : String := "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272"

/-- The v6a release directory gen-1's view reads (node1): the Python builder's, `database_id` `59a84fd0…`. -/
def betaPath : String := "/data/scmd-bench/releases/v6a-59a84fd0825ec6e1"

/-- src: `/data/scmd-bench/releases/v6a-59a84fd0825ec6e1/{RELEASE,MANIFEST}.json` key `database_id` (equal in both
files): the release gen-1's view pins. -/
def betaDatabaseId : String := gen1ViewDatabaseId

/-- src: `/data/scmd-bench/releases/v6a-59a84fd0825ec6e1/{MANIFEST,RELEASE}.json` — the v6a release's counts, read
2026-10-24: `counts.examples.n_rows` 981,826; `roundtrip_gate.n_sufficiency_unjudged` 30; `counts.merge.n_constants`
2,195,742; `counts.merge.n_modules` 74,396 (format `scmdb/5`, toolchain `v4.34.0`, `constitutional` true). -/
def betaCounts : Counts := { rows := 981826, unjudged := 30, constants := 2195742, modules := 74396 }

/-- src: `config/views/v6a-ml-cst2k-encode.toml:69` — the release-stage skip list the gen-1 view applies on top of
the v6a release: gate 5's uncertified rows (6,741 rows in 427 modules unjudged; the 20,291 text rows of those modules
skipped, maintainer option A, 2026-10-18), pinned by sha256. -/
def betaSkipListPath : String := "/data/scmd-bench/releases/v6.beta-59a84fd0825ec6e1/UNCERTIFIED.jsonl"
/-- src: `config/views/v6a-ml-cst2k-encode.toml:69` (`skip.sha256`). -/
def betaSkipListSha : String := "3cd665abe6844d9399226cc165d124099efa25a24835160d5ab4e2c2926586b2"

theorem pinnedDatabaseId_wellFormed : isSha256Hex pinnedDatabaseId = true := by decide

theorem betaDatabaseId_wellFormed : isSha256Hex betaDatabaseId = true := by decide

/-- The two releases record the same counts: rows, unjudged rows, constants and modules. -/
theorem beta_counts_eq_pinned : betaCounts = pinnedCounts := rfl

/-- The gen-1 view does not consume the v6b release: the two identities differ. -/
theorem gen1View_not_v6b : gen1ViewDatabaseId ≠ pinnedDatabaseId := by decide

/-- Article 7's identity on the pinned counts: every target theorem is a row or an itemised exclusion. -/
theorem pinned_accounting_identity : pinnedTargetTheorems = pinnedCounts.rows + pinnedExcluded := by decide

/-- LC.DB.03r's resource tolerance (`UnjudgedTolerance`: `1000 · |unjudged| ≤ |rows|`) on the pinned counts. -/
theorem pinned_unjudged_within_tolerance : 1000 * pinnedCounts.unjudged ≤ pinnedCounts.rows := by decide

/-! ## Surface -/

/-- One command of the v6b toolchain. src: `ScmdBuild/Cli.lean:55-61` (usage) and `ScmdCheck/Cli.lean:1-34`. -/
inductive Cmd
  /-- `scmd-build build <spec.toml> [--jobs N] [--until <stage>]`. -/
  | build (spec : String) (jobs : Option Nat) (untilStage : Option String)
  /-- `scmd-build release <spec.toml> [--jobs N]`. -/
  | release (spec : String) (jobs : Option Nat)
  /-- `scmd-build db <release-dir> <out.sqlite>`. -/
  | db (releaseDir out : String)
  /-- `scmd-check certify <release-dir> [--pin <database_id>] [--out <cert.json>]`. -/
  | certify (releaseDir : String) (pin : Option String) (out : Option String)
  /-- Read a release's `RELEASE.json` and `MANIFEST.json`; runs nothing. -/
  | inspect (releaseDir : String)
  deriving DecidableEq, Repr, Inhabited

/-- An input: a command and the toolchain it is run under. -/
structure Input where
  toolchain : String
  cmd : Cmd
  deriving DecidableEq, Repr, Inhabited

/-- The argv a command is sent as. -/
def Cmd.argv : Cmd → List String
  | .build s j u => ["scmd-build", "build", s] ++ (j.map (fun n => ["--jobs", toString n])).getD [] ++
      (u.map (fun st => ["--until", st])).getD []
  | .release s j => ["scmd-build", "release", s] ++ (j.map (fun n => ["--jobs", toString n])).getD []
  | .db r o => ["scmd-build", "db", r, o]
  | .certify r p o => ["scmd-check", "certify", r] ++ (p.map (fun x => ["--pin", x])).getD [] ++
      (o.map (fun x => ["--out", x])).getD []
  | .inspect r => ["cat", r ++ "/RELEASE.json", r ++ "/MANIFEST.json"]

/-- A certificate's verdict per article, as `scmd-check` writes it (`articles[].article`, `.verdict`). -/
structure CertObs where
  format : String
  databaseId : Option String
  pinned : Option String
  green : Bool
  articles : List (String × Verdict)
  deriving DecidableEq, Repr

/-- A release's identity and counts, as its `RELEASE.json`/`MANIFEST.json` record them. -/
structure ReleaseObs where
  databaseId : String
  format : String
  counts : Counts
  deriving DecidableEq, Repr, Inhabited

/-- What comes back: the exit code, and what the command wrote that the observable reads. -/
structure Obs where
  exit : Nat
  release : Option ReleaseObs
  cert : Option CertObs
  deriving DecidableEq, Repr

/-- The corpus surface. -/
abbrev surface : Core.Surface := { Input := Input, Obs := Obs }

/-- The v6a release's record, as `inspect` reads it. -/
def betaRelease : ReleaseObs := { databaseId := betaDatabaseId, format := pinnedFormat, counts := betaCounts }

/-- The v6b release's record, as `inspect` reads it. -/
def pinnedRelease : ReleaseObs := { databaseId := pinnedDatabaseId, format := pinnedFormat, counts := pinnedCounts }


/-! ## Actuator: the argv is well formed and the toolchain is the pinned one -/

/-- An absolute path (`/…`, no NUL). Stated over `String.toList` so `decide` evaluates it. -/
def absPath (p : String) : Bool := p.toList.head? == some '/' && !p.toList.contains (Char.ofNat 0)

/-- `s` ends with `suf`, over code points. -/
def endsWith (s suf : String) : Bool := suf.toList.isSuffixOf s.toList

/-- The argv-level well-formedness of a command: absolute paths, a `.toml` spec, positive jobs, a pin in lowercase
sha256 hex, an `.sqlite`/`.json` out file. -/
def Cmd.wellFormed : Cmd → Bool
  | .build s j _ => absPath s && endsWith s ".toml" && j.all (· > 0)
  | .release s j => absPath s && endsWith s ".toml" && j.all (· > 0)
  | .db r o => absPath r && absPath o && endsWith o ".sqlite"
  | .certify r p o => absPath r && p.all isSha256Hex && o.all (fun x => absPath x && endsWith x ".json")
  | .inspect r => absPath r

/-- The actuator's instruction set: a well-formed command under the pinned toolchain. -/
def Input.admits (i : Input) : Bool := i.toolchain == pinnedToolchain && i.cmd.wellFormed

/-- The corpus actuator: the v6b executables, by `exec`. -/
def actuator : Core.Actuator surface := { id := "scmd-bench-v6b", channel := .exec, admits := Input.admits }

/-! ## The proved checkers' verdict table -/

/-- The certificate's article keys, in its order. src: `ScmdCheck/Cert.lean:190-211` (`articles`). -/
def articleKeys (linksDeclared : Bool) : List String :=
  ["LC.DB.05", "LC.DB.04", "LC.DB.04 (renders)"] ++
    (if linksDeclared then ["LC.DB.04b (DV1)", "LC.DB.04b (DV2)"] else []) ++
    ["LC.DB.13", "LC.DB.02", "LC.DB.12", "LC.DB.07"]

/-- src: `ScmdCheck/Cert.lean:216-227` (`verdicts`) — each article's checker on the flat input. The binder-link
rows exist only when the release declares `binder_links` (never an empty pass). -/
def articleVerdicts (f : ScmdCheck.Flat) (pinned : Option Digest) : List (String × Verdict) :=
  [("LC.DB.05", ScmdCheck.checkPin f.recorded pinned), ("LC.DB.04", ScmdCheck.checkDB04 f),
    ("LC.DB.04 (renders)", ScmdCheck.checkDB04r f)] ++
    (if f.linksDeclared then
      [("LC.DB.04b (DV1)", ScmdCheck.checkDV1 f), ("LC.DB.04b (DV2)", ScmdCheck.checkDV2 f)] else []) ++
    [("LC.DB.13", ScmdCheck.checkDB13 f), ("LC.DB.02", ScmdCheck.checkDB02 f),
      ("LC.DB.12", ScmdCheck.checkDB12 f), ("LC.DB.07", ScmdCheck.checkDB07 f)]

theorem articleVerdicts_keys (f : ScmdCheck.Flat) (p : Option Digest) :
    (articleVerdicts f p).map Prod.fst = articleKeys f.linksDeclared := by
  unfold articleVerdicts articleKeys
  cases f.linksDeclared <;> rfl

theorem articleKeys_nodup (b : Bool) : (articleKeys b).Nodup := by
  cases b <;> decide

/-- src: `ScmdCheck/Cert.lean:293-296` — the certificate's status: the constitution's `gate` over one
zero-tolerance criterion per article. -/
def certGreen (f : ScmdCheck.Flat) (pinned : Option Digest) : Bool :=
  let vs := articleVerdicts f pinned
  gate (vs.map (ScmdCheck.articleTolerance ∘ Prod.fst)) (vs.map ScmdCheck.articleMeasurement)

/-- Green is exactly every article passing (`gate_articles_correct`, the keys being distinct). -/
theorem certGreen_iff (f : ScmdCheck.Flat) (p : Option Digest) :
    certGreen f p = true ↔ ∀ r ∈ articleVerdicts f p, r.2 = .pass := by
  have hnd : ((articleVerdicts f p).map Prod.fst).Nodup := by
    rw [articleVerdicts_keys]; exact articleKeys_nodup _
  exact (ScmdCheck.gate_articles_correct _ hnd).2

/-- **What every article passing means, in the constitution's terms**, of the database the flat input denotes:
its identity is the pinned one, Articles 2, 4, 12 and 13 hold of it, Article 4's flat form holds of the faithful
renders, Article 4b holds of the binder-linked units when the release declares them, and Article 7's counts are
`Accounted`. Each conjunct is one checker's correctness theorem (`ScmdCheck.Check`). -/
theorem allPass_articles (f : ScmdCheck.Flat) (p : Digest)
    (h : ∀ r ∈ articleVerdicts f (some p), r.2 = .pass) :
    f.denote.digest = p ∧ DB02 f.denote ∧ DB04 f.denote ∧ DB12 f.denote ∧ DB13 f.denote ∧
      DB04Texts (f.renders.toList.map (fun x => x.body.names)) ∧
      (f.linksDeclared = true → DB04b f.units.toList) ∧
      (∃ n, f.nIn = some n ∧ Accounted n f.nRows f.refusals f.declared f.ceilings) := by
  have m : ∀ k v, (k, v) ∈ articleVerdicts f (some p) → v = .pass := fun k v hm => h _ hm
  unfold articleVerdicts at m
  have hpin := m "LC.DB.05" (ScmdCheck.checkPin f.recorded (some p)) (by simp)
  have h04 := m "LC.DB.04" (ScmdCheck.checkDB04 f) (by simp)
  have h04r := m "LC.DB.04 (renders)" (ScmdCheck.checkDB04r f) (by simp)
  have h13 := m "LC.DB.13" (ScmdCheck.checkDB13 f) (by simp)
  have h02 := m "LC.DB.02" (ScmdCheck.checkDB02 f) (by simp)
  have h12 := m "LC.DB.12" (ScmdCheck.checkDB12 f) (by simp)
  have h07 := m "LC.DB.07" (ScmdCheck.checkDB07 f) (by simp)
  refine ⟨ScmdCheck.checkPin_digest f p hpin, (ScmdCheck.checkDB02_correct f).pass h02,
    (ScmdCheck.checkDB04_correct f).pass h04, (ScmdCheck.checkDB12_correct f).pass h12,
    (ScmdCheck.checkDB13_correct f).pass h13, (ScmdCheck.checkDB04r_correct f).pass h04r, ?_, ?_⟩
  · intro hl
    have h1 := m "LC.DB.04b (DV1)" (ScmdCheck.checkDV1 f) (by simp [hl])
    have h2 := m "LC.DB.04b (DV2)" (ScmdCheck.checkDV2 f) (by simp [hl])
    exact ((ScmdCheck.checkDB04b_correct f).mp ⟨h1, h2⟩).2
  · obtain ⟨_, n, hn, ha⟩ := (ScmdCheck.checkDB07_correct f).1.mp h07
    exact ⟨n, hn, ha⟩

/-! ## Model: the release as the checkers read it -/

/-- The model's state: the v6b release as a `Flat` (what `ScmdCheck.Load.load` builds; its denotation is a constitution
`Database Nat`), beside the bookkeeping the `Flat` does not carry (format, unjudged, modules), and the v6a release's
record (`beta`, defaulted to what its files record; no `Flat` of it is loaded: `scmd-check` has never certified it,
and the corpus link reaches it only through the parity, `Scmd/Corpus/Parity.lean`). -/
structure MState where
  flat : ScmdCheck.Flat
  release : ReleaseObs
  beta : ReleaseObs := betaRelease

/-- The model state's two halves agree where they overlap: the recorded identity, the row count, the constant
count. -/
def MState.Consistent (ms : MState) : Prop :=
  ms.flat.recorded.map Digest.hex = some ms.release.databaseId ∧
    ms.flat.nRows = ms.release.counts.rows ∧ ms.flat.graph.size = ms.release.counts.constants

/-- The database a model state denotes (`ScmdCheck.Flat.denote`). -/
def MState.database (ms : MState) : Database Nat := ms.flat.denote

/-- src: `ScmdCheck/Cert.lean:350` — the certificate format. -/
def certFormat : String := "scmd-corpus-rule-certificate/1"

/-- The predicted certificate of `certify --pin p` on the model state. -/
def predictCert (ms : MState) (pin : Option String) : CertObs :=
  let p := pin.bind hexDigest?
  { format := certFormat, databaseId := ms.flat.recorded.map Digest.hex, pinned := pin,
    green := certGreen ms.flat p, articles := articleVerdicts ms.flat p }

/-- src: `ScmdCheck/Cli.lean:19-34`, `ScmdCheck/Certify.lean:36-38` — exit 0 green, 1 red. -/
def predict (ms : MState) (i : Input) : Obs :=
  match i.cmd with
  | .inspect r => { exit := 0, release := some (if r == betaPath then ms.beta else ms.release), cert := none }
  | .certify _ pin _ =>
    let c := predictCert ms pin
    { exit := if c.green then 0 else 1, release := none, cert := some c }
  | _ => { exit := 0, release := none, cert := none }

/-- The tolerance. `inspect` and `certify` are exact on what they report (a certificate's format string and file
list are not compared, only identity, status and verdicts); a build, release or store load is compared on its exit
code alone. -/
def near (i : Input) (p o : Obs) : Bool :=
  match i.cmd with
  | .inspect _ => p == o
  | .certify .. =>
    p.exit == o.exit &&
      p.cert.map (fun c => (c.databaseId, c.green, c.articles)) ==
        o.cert.map (fun c => (c.databaseId, c.green, c.articles))
  | _ => p.exit == o.exit

/-- The corpus model. The releases do not change under any command the domain admits (`next` is the identity): the
model is of two releases, the pinned v6b one (inspected and certified) and the v6a one gen-1 reads (inspected). -/
def model : Core.Model surface :=
  { MState := MState, predict := predict, next := fun ms _ => ms, near := near }

/-- The domain: admitted inputs that only read a modelled release — `inspect` of the v6b or the v6a release, and
`certify` of the v6b release pinned to its own identity. A build, a release or a store load writes a new product
the model does not describe; `certify` of the v6a release is outside too (its certification is the parity's). -/
def domain : Core.Domain surface := fun i =>
  i.admits && match i.cmd with
    | .inspect r => r == pinnedPath || r == betaPath
    | .certify r (some pin) _ => r == pinnedPath && pin == pinnedDatabaseId
    | _ => false

/-- **The corpus link** — a premise, never an axiom: inside the domain, what the real toolchain answers on the real
release is within tolerance of the checkers' verdicts on the model's `Flat`. Its content is the conjunction of
`ScmdCheck.Assume.Toolchain.compiledEval` and `ScmdCheck.Assume.Release.loaderFaithful`, plus the observable's
faithful reading of the certificate. `R` relates the external's state to the model's (the release on disk is the one
the `Flat` was loaded from). -/
def CorpusLink (E : Core.External surface) (R : E.State → MState → Prop) : Prop :=
  Core.Link E model domain R

/-- The canonical certify input on the pinned release. -/
def certifyPinned (out : Option String := none) : Input :=
  { toolchain := pinnedToolchain, cmd := .certify pinnedPath (some pinnedDatabaseId) out }

theorem certifyPinned_in_domain : domain (certifyPinned none) = true := by decide

/-- The canonical inspect input on the pinned release. -/
def inspectPinned : Input := { toolchain := pinnedToolchain, cmd := .inspect pinnedPath }

theorem inspectPinned_in_domain : domain inspectPinned = true := by decide

/-- The canonical inspect input on the v6a release gen-1 reads. -/
def inspectBeta : Input := { toolchain := pinnedToolchain, cmd := .inspect betaPath }

theorem inspectBeta_in_domain : domain inspectBeta = true := by decide

/-- `inspect` of the v6a release predicts its record. -/
theorem predict_inspectBeta (ms : MState) : predict ms inspectBeta = { exit := 0, release := some ms.beta, cert := none } := by
  simp [predict, inspectBeta]

/-! ## The v6b certificate, observed -/

/-- Where `scmd-check certify --out` wrote the v6b release's certificate (node1, 2026-10-23 19:34Z, D-B4's run:
`/home/maxbrain/nvme/scmd-bench/v6b/integ/checkers/run.sh`, checker built from `scmd-bench-lead/v6b-v6a1`, sources
sha256 `66a0a655…`, toolchain v4.34.0; 11 min 43 s, max RSS 18.3 GB under a 48 GB cap, `Exit status: 0` in its
`time-certify.txt`). sha256 of the file: `3439c8012f7c3fcab496085593195ddc9839d72622bfe67a3ea28d5f8acb96e9`. -/
def v6bCertPath : String := "/home/maxbrain/nvme/scmd-bench/v6b/integ/checkers/cert.json"

/-- src: `v6bCertPath` (`articles[].article`, `.verdict`): every article `pass`. -/
def v6bArticles : List (String × Verdict) :=
  [("LC.DB.05", .pass), ("LC.DB.04", .pass), ("LC.DB.04 (renders)", .pass), ("LC.DB.04b (DV1)", .pass),
   ("LC.DB.04b (DV2)", .pass), ("LC.DB.13", .pass), ("LC.DB.02", .pass), ("LC.DB.12", .pass), ("LC.DB.07", .pass)]

/-- src: `v6bCertPath` — the certificate as the observable reads it (`format`, `subject.database_id`,
`subject.pinned`, `status` green, the nine articles). -/
def v6bCert : CertObs :=
  { format := "scmd-corpus-rule-certificate/1", databaseId := some pinnedDatabaseId, pinned := some pinnedDatabaseId,
    green := true, articles := v6bArticles }

/-- **The v6b certificate as an observation** of the corpus surface: `scmd-check certify <v6b> --pin <its id> --out
<v6bCertPath>`, exit 0, the green certificate. Read off the file by `Scmd.Corpus.Observable.readCertificate`
(`Smoke/Corpus.lean` checks the two agree). -/
def v6bCertObservation : Core.Observation surface :=
  ⟨0, certifyPinned (some v6bCertPath), { exit := 0, release := none, cert := some v6bCert }⟩

theorem v6bCertObservation_in_domain : domain v6bCertObservation.input = true := by decide

/-- Every article of the observed certificate passes. -/
theorem v6bCert_allPass : ∀ a ∈ v6bCert.articles, a.2 = .pass := by decide

/-- The observed certificate's articles are exactly the keys the checkers emit when binder links are declared. -/
theorem v6bArticles_keys : v6bArticles.map Prod.fst = articleKeys true := by decide

/-- **The certificate corroborates the model** at any state whose `Flat` records the pinned identity and on which
the proved checkers all pass. -/
theorem v6bCert_corroborates (ms : MState) (hrec : ms.flat.recorded.map Digest.hex = some pinnedDatabaseId)
    (hart : articleVerdicts ms.flat (hexDigest? pinnedDatabaseId) = v6bArticles) :
    Core.classify model domain ms v6bCertObservation = .corroborating := by
  have hg : certGreen ms.flat (hexDigest? pinnedDatabaseId) = true := by
    obtain ⟨p, hp⟩ : ∃ p, hexDigest? pinnedDatabaseId = some p := ⟨_, rfl⟩
    rw [hp] at hart ⊢
    exact (certGreen_iff _ _).2 (by rw [hart]; exact v6bCert_allPass)
  simp only [Core.classify, ↓reduceIte, model, predict, v6bCertObservation,
    certifyPinned, predictCert, Option.bind_some, hg, near, hrec, hart, v6bCert]
  decide

/-- **The transfer.** Under the corpus link, a certificate observed on the pinned release whose every article
passes makes the constitution's articles hold of the database the model's `Flat` denotes, with its identity the
pinned one. Laws below (the link), proof above (the checkers' correctness theorems). -/
theorem certify_green_transfers {E : Core.External surface} {R : E.State → MState → Prop}
    (hL : CorpusLink E R) {s s' : E.State} {ms : MState} (hR : R s ms) {o : Obs} {c : CertObs}
    (hstep : E.step s (certifyPinned none) o s') (hc : o.cert = some c)
    (hpass : ∀ r ∈ c.articles, r.2 = .pass) :
    ∃ p, hexDigest? pinnedDatabaseId = some p ∧ ms.database.digest = p ∧ DB02 ms.database ∧
      DB04 ms.database ∧ DB12 ms.database ∧ DB13 ms.database ∧
      (ms.flat.linksDeclared = true → DB04b ms.flat.units.toList) := by
  have ⟨hnear, _⟩ := hL s ms _ o s' certifyPinned_in_domain hR hstep
  obtain ⟨p, hp⟩ : ∃ p, hexDigest? pinnedDatabaseId = some p := ⟨_, rfl⟩
  have harts : c.articles = articleVerdicts ms.flat (some p) := by
    simp only [model, near, certifyPinned, predict, predictCert, Bool.and_eq_true, beq_iff_eq] at hnear
    rw [hc] at hnear
    simp only [Option.bind_some, hp, Option.map_some, Option.some.injEq, Prod.mk.injEq] at hnear
    exact hnear.2.2.2.symm
  rw [harts] at hpass
  obtain ⟨hd, h02, h04, h12, h13, _, hb, _⟩ := allPass_articles ms.flat p hpass
  exact ⟨p, hp, hd, h02, h04, h12, h13, hb⟩

/-! ## The constitution's full claim, and what the certificate leaves open -/

/-- The four database articles a green certificate decides of the denoted database. -/
def CertifiedFragment (D : Database Nat) : Prop := DB02 D ∧ DB04 D ∧ DB12 D ∧ DB13 D

/-- `Constitutional` implies the fragment: the certificate's articles are among the constitution's. -/
theorem constitutional_fragment (T : TT) (E : T.Env) (names tokens : List (List Nat))
    (D : Database T.Const) (stmt gold : Row T.Const → T.Expr)
    (h : Constitutional T E names tokens D stmt gold) : DB02 D ∧ DB04 D ∧ DB12 D ∧ DB13 D :=
  ⟨h.db02, h.db04, h.db12, h.db13⟩

/-- **The sufficiency guarantee a constitutional corpus gives every judged row** (the training instance's one
promise): its statement is provable with its kernel boundary axiomatised, citing only that boundary and the declared
ambient. `certified_sufficient` of the constitution, through `Constitutional.certified`. -/
theorem row_sufficient (T : TT) (E : T.Env) (names tokens : List (List Nat)) (D : Database T.Const)
    (stmt gold : Row T.Const → T.Expr) (h : Constitutional T E names tokens D stmt gold)
    (r : Row T.Const) (hr : r ∈ D.rows) (hj : r.const ∉ D.unjudged) :
    Sufficient T E (stmt r) r.termRefs r.transparent (· ∈ D.ambient) :=
  certified_sufficient T E D stmt gold r (h.certified r hr hj)

/-- open: that the pinned release is `Constitutional`. A green `scmd-check` certificate decides only
`CertifiedFragment` (plus the pin, DB04 over renders, DB04b and DB07). `Constitutional` also asks `populated`,
`stmtRendered`, DB01 (no spelled constant), DB03 (source boundary), DB03k (kernel boundary), DB09 (distinct
ordinals), `Certified` of every judged row (the roundtrip stage, no certified function), `unjudgedRows` and
`UnjudgedTolerance`. And `Flat.denote` sets `unjudged := []`, so the 30 unjudged rows of the pinned release are not
represented in the denoted database at all: `certified` would have to hold of them too. -/
def ConstitutionalBeyondCert (ms : MState) : Prop :=
  ∃ (T : TT) (h : T.Const = Nat) (E : T.Env) (names tokens : List (List Nat)) (stmt gold : Row T.Const → T.Expr),
    Constitutional T E names tokens (cast (congrArg Database h.symm) ms.database) stmt gold

/-! ## Pressure: the pinned release certifies green -/

/-- The requirement: every `certify` of the pinned release in a plan comes back green, with every article `pass`. -/
def greenPressure : Core.Pressure surface model :=
  { id := "corpus.pinned_release_certifies_green"
    -- a PENDING confirmation of the human surface (`Scmd.Pressures.pCorpusGreen`): the package brief ("v6b corpus
    -- integrated fully", lean/scmd-lp, 2026-10-24) is not the maintainer's verbatim words, so it is untested
    source := "human:confirm corpus.pinned_release_certifies_green (package brief)"
    domain := domain
    goal := fun t _ => ∀ x ∈ t, (∃ r p o, x.1.cmd = .certify r p o) →
      ∃ c, x.2.cert = some c ∧ c.green = true ∧ ∀ a ∈ c.articles, a.2 = .pass }

end Scmd.Corpus
