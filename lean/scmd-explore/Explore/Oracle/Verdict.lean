import Lean.Data.Json
import Scmd.Verify
import Explore.Api.Json
import Explore.Oracle.Refs

/-! # Explore.Oracle.Verdict — the verdict of a live candidate, computed in Lean with the surface model

The pipeline of `v5e_verify.verify` for one candidate, stated with `Scmd.Verify`'s computable halves:

1. `preLean` (decode, `tooHeavy`, the text guard `textGuardU`, the search-token refusal `searchTacticU` for a
   BASED candidate) — before Lean;
2. `classify` of the oracle's answer (`OracleResult`: status, detail, axioms) under the module's audit mode;
3. for a based candidate `classify` accepted, the citation check: the answer's references are read
   (`Explore.Oracle.Refs.read`) into a `RefAnswer` and decided by `citationVerdict (a.read U shown allowed)`
   (`citesOk`, ruling #20 with R-LP-3's shown-slot exemption) — `classifyBased`.

The result is compared with Python's verdict on the same oracle answer (`parity`), and the observation
`(Input, python verdict)` is classified against the computable verifier model whose prediction is step 1–3
(`Core.classify` with `Scmd.Verify.near` and `Scmd.Verify.domain`), and blamed with `Core.blame`. -/

open Lean Scmd.Verify

namespace Explore.Oracle

/-- The BASE a candidate is checked against, with the release's names of its constants. -/
structure LiveBase where
  digest : String := ""
  slots : List Nat := []
  core : List Nat := []
  ambient : List Nat := []
  /-- the names of BASE's slot and core constants (`shownNames`) -/
  shown : List VName := []
  /-- slots ∪ core ∪ ambient ∪ {target} by name (`allowedNames`) -/
  allowed : List VName := []

def LiveBase.toBase (b : LiveBase) : Base := { digest := b.digest, slots := b.slots, core := b.core, ambient := b.ambient }

structure Live where
  target : Target
  /-- the text AS DRAWN / typed (keyed by `proof_sha`), and the text SENT to Lean (no audit command) -/
  text : String
  sent : String
  base : Option LiveBase
  release : String
  databaseId : String
  heavyCapGB : Nat := 8
  timeoutVerdict : TimeoutVerdict := .unverified
  /-- `derive` when the release's dense-name inversion rewrote the text (`sent ≠ text` possible) -/
  dense : DenseMode := .reject

def Live.input (l : Live) : Input :=
  { target := l.target, proof := some { text := l.text, dense := l.dense }, heavyCapGB := l.heavyCapGB,
    timeoutVerdict := l.timeoutVerdict, release := l.release, pins := OraclePins.forRelease l.databaseId,
    base := l.base.map LiveBase.toBase }

/-! ## The explorer-local stricter text guard (EXPLORER-LOCAL — not the committed verifier)

The committed `Scmd.Verify.textGuardU` splits an identifier at `.` only (Python's `_IDENT`), so
`by_elab` — a single `_IDENT` token, distinct from `elab` — slips through it. In the explorer the text
is elaborated LIVE from anyone on the LAN, and the review demonstrated `by_elab do …` running arbitrary
IO through that gap. This pre-check refuses, in addition to `forbiddenTokens`, any token that is a known
metaprogramming entry point AND any token one of whose `_`-separated components is a `forbiddenTokens`
member (so `by_elab`/`term_elab`/`…_elab` are caught). It is applied ONLY by the explorer, in
`Live.pre`; it does NOT change `Scmd.Verify`'s semantics or the committed S50 verifier in
`LeanDLLM-s50pkg`. **The bubblewrap sandbox, not this list, is the security boundary** — this list only
keeps obviously-hostile text from reaching Lean at all. -/

/-- Metaprogramming entry points refused as WHOLE tokens by the explorer, beyond `forbiddenTokens`. -/
def explorerForbiddenExtra : List String :=
  ["by_elab", "term_elab", "command_elab", "tactic_elab", "attr_elab", "run_meta", "run_elab",
   "run_cmd", "run_tac", "declare_syntax_cat", "register_label_attr", "register_option",
   "initialize", "builtin_initialize"]

/-- The explorer's stricter guard: the committed guard first, then the whole-token extras and the
`_`-component scan. Returns the offending token, or `none`. -/
def explorerGuard (U : UClass) (proof : String) : Option String :=
  match textGuardU U proof with
  | some t => some t
  | none =>
    let cs := proof.toList
    (identTokensU U (cs.length + 1) cs).find? fun t =>
      explorerForbiddenExtra.contains t || ((t.splitOn "_").any forbiddenTokens.contains)

/-- The verdicts reached before Lean, in `semVerdictExact`'s order: the explorer-local stricter guard
(on the drawn and the sent text), then `preLean` at the explorer's Unicode class (decode, too heavy, the
guard / search scan on the text as drawn under `reject`), then the guard on the SENT text
(`refused_text`), then — for a based candidate — the search scan on the SENT text (`refused_citation`). -/
def Live.pre (l : Live) : Option (Verdict × String) :=
  match explorerGuard explorerClass l.text <|> explorerGuard explorerClass l.sent with
  | some t => some (.refusedText, s!"forbidden token {t} (explorer-local guard)")
  | none =>
  match preLean explorerClass l.input with
  | some .moduleTooHeavy => some (.moduleTooHeavy, s!"family {familyOf l.target.module} needs more than {l.heavyCapGB} GB")
  | some .refusedText => some (.refusedText, s!"forbidden token {(textGuardU explorerClass l.text).getD ""}")
  | some .refusedCitation => some (.refusedCitation, s!"search tactic token {(searchTacticU explorerClass l.text).getD ""}")
  | some v => some (v, v.name)
  | none =>
    match textGuardU explorerClass l.sent with
    | some t => some (.refusedText, s!"forbidden token {t}")
    | none =>
      if l.base.isSome then
        match searchTacticU explorerClass l.sent with
        | some t => some (.refusedCitation, s!"search tactic token {t}")
        | none => none
      else none

/-- The verdict of an oracle answer (steps 2–3), with the citation reading. -/
def Live.afterOracle (l : Live) (rd : Reading) : Verdict × Option CitationRead :=
  let r : OracleResult := { status := rd.status, detail := rd.detail, axioms := rd.axioms }
  let am := auditModeFor l.target.module
  let cr : Option CitationRead := match l.base, rd.refAnswer with
    | some b, some a => some (a.read explorerClass b.shown b.allowed)
    | _, _ => none
  (classifyBased r l.timeoutVerdict am l.base.isSome cr, cr)

/-- The reason string the verifier writes (`classify`'s second half, `citation_verdict`'s). -/
def reasonOf (v : Verdict) (rd : Reading) (cr : Option CitationRead) : String :=
  match v with
  | .accepted => rd.status
  | .refusedCitation =>
    match cr with
    | some c =>
      match c.search with
      | some k => s!"search tactic {k}"
      | none => s!"cites outside BASE: {", ".intercalate (c.outside.map display |>.take 8)}"
    | none => "refused_citation"
  | .unverified =>
    if rd.status == "module_failed" && rd.detail == "timeout" then "unverified (timeout)"
    else if acceptedStatuses.contains rd.status && rd.axioms.isNone then
      s!"unverified ({rd.status}, but no axioms came back under the oracle audit)"
    else if rd.refAnswer.isNone && acceptedStatuses.contains rd.status then "unverified (no refs to read)"
    else s!"{rd.status}: {rd.detail.take 300}"
  | .refusedAxiom => s!"axiom audit: {rd.detail.take 300}"
  | _ => if rd.detail.isEmpty then rd.status else s!"{rd.status}: {rd.detail.take 300}"

/-- The computable verifier model whose prediction is `predicted` for this request (the `Semantics` is
instantiated on the oracle's observed answer: `elabText`/`harness`/`refsOf` are what the oracle said), with
the surface's tolerance and domain. -/
def modelFor (predicted : Verdict) : Core.Model surface :=
  { MState := Unit, predict := fun _ _ => predicted, next := fun _ _ => (), near := near }

def classStr : Core.Class → String
  | .corroborating => "corroborating" | .refuting => "refuting" | .outOfDomain => "out_of_domain"

def layerStr : Core.Layer → String
  | .intent => "intent" | .model => "model" | .optimizer => "optimizer" | .checker => "checker"
  | .law => "law" | .external => "external"

/-- `model:{predicted, observed, classified, blame, in_domain}` for the observation `(input, observed)`. -/
def modelJson (l : Live) (predicted : Verdict) (observed : Option Verdict) : Json :=
  let m := modelFor predicted
  let i := l.input
  let dom := domain i
  match observed with
  | none => Json.mkObj [("predicted", .str predicted.name), ("observed", .null), ("classified", .null),
      ("blame", .null), ("in_domain", .bool dom), ("near", .null)]
  | some o =>
    let cls := Core.classify m domain () ⟨0, i, o⟩
    Json.mkObj [("predicted", .str predicted.name), ("observed", .str o.name), ("classified", .str (classStr cls)),
      ("blame", match Core.blame false cls with | some l => .str (layerStr l) | none => .null),
      ("in_domain", .bool dom), ("near", .bool (near i predicted o)),
      ("model", .str "Scmd.Verify (preLean · classifyBased · citesOk) at the observed oracle answer; near = Scmd.Verify.near")]

end Explore.Oracle
