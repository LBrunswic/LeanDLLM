import Core.Core
import Constitution
/-!
# Verify — the verifier as a Core external: a candidate proof, checked as a database row

A candidate is a target row (its population key, database constant, declaring module) and a decoded proof text.
scmd-bench's `scmdb rowcheck` elaborates `theorem <name> <the row's STORED kernel type>\n<proof>` in the
declaration's own scope and compares the type it gets with the kernel's; the verifier credits `exact` and `alpha`
and nothing else, after two guards of its own (a lexical text guard and an axiom audit). This file states that
surface, the verdict enum, the pure halves of the Python (the guard, the memory refusal, `classify`), and a model
of what an `accepted` verdict means over the constitution's abstract kernel `TT`.

**`unverified` is predicted, not tolerated.** The harness's answers that judge nothing (a singleton module timeout, a
worker failure, a target status, no axioms under the oracle audit) are the model's `Semantics.harness`, a parameter
like the dense inversion; `near` compares credit AND `unverified`-ness, so an `unverified` the model did not predict
refutes `VerifyLink` (`unverified_predicted`) instead of corroborating it.

**What `accepted` means, and what it does not.** Under the link, `accepted` gives a term the kernel checks against
the row's stored type *in the declaration's own environment*, with only the three standard axioms
(`accepted_sound`). It does NOT give `Sufficient`'s second half (every cited constant in `BASE` or the ambient):
`rowcheck` runs in the module's full scope and never restricts the candidate to the presented slots
(`scmd/lean/v5e_verify.py:1-10`, kernel mode). That stronger reading is `BaseBoundedClaim`, left open. The other
direction holds as a theorem: a row the constitution certifies has a gold term the verifier must accept
(`gold_proves`), which is what the gold control (≥ 0.99) measures.

**What is sent and what comes back.** A request carries what `v5e-verify` receives: a `draws.jsonl` line (target,
constant, drawn text), the run's argv (`--release`, `--database-id`, `--heavy-cap-gb`, `--timeout-verdict`,
`--dense-names`, `--no-guard`), and the pins `check_pins` reads before any request is sent (`OraclePins`, whose
`database_id` is the release identity a verdict is of). The actuator admits, and the domain holds, only a request
whose pins pass: `check_pins` refusing is `VerifyError` before any verdict (`v5e_verify.py:596-649`).
The dense-name inversion `--dense-names derive` applies (`scmdb.dense_invert`) is the External's own function of
the release, a field of the model's `Semantics` (`invert`); the text guard reads the text SENT (the inverted one
under `derive`), and is skipped under `--no-guard`. What comes back is one `verdicts.jsonl` line, read by
`Scmd.Verify.Observable` into the verdict type the scorer also uses (`Scmd.Score.Verdict` is this `Verdict`).

Sources: `scmd/lean/v5e_verify.py` (`47b70ba`), lines cited per declaration. No Mathlib, no `import Lean`.
-/

open SCMDB.Constitution

namespace Scmd.Verify

/-! ## Verdicts — `scmd/lean/v5e_verify.py:106-118` -/

/-- The verifier's verdict on one distinct (target, text). src: `scmd/lean/v5e_verify.py:106-118` (`VERDICTS`). -/
inductive Verdict
  | accepted | rejected | refusedText | refusedAxiom | unverified | decodeError | moduleTooHeavy
  deriving DecidableEq, Repr, Inhabited

/-- src: `scmd/lean/v5e_verify.py:106-118` — the spelling in `verdicts.jsonl`. -/
def Verdict.name : Verdict → String
  | .accepted => "accepted" | .rejected => "rejected" | .refusedText => "refused_text"
  | .refusedAxiom => "refused_axiom" | .unverified => "unverified" | .decodeError => "decode_error"
  | .moduleTooHeavy => "module_too_heavy"

def Verdict.all : List Verdict :=
  [.accepted, .rejected, .refusedText, .refusedAxiom, .unverified, .decodeError, .moduleTooHeavy]

def Verdict.ofName? (s : String) : Option Verdict := Verdict.all.find? (·.name == s)

theorem Verdict.ofName_name (v : Verdict) : Verdict.ofName? v.name = some v := by cases v <;> decide

/-- Only `accepted` is credited in scoring; every other verdict is a failure (`v5e_verify.py:80-81`; scored in
`scmd/eval/v5e_score.py:88-90`). -/
def Verdict.credited (v : Verdict) : Bool := v == .accepted

/-! ## Pinned lists — `scmd/lean/v5e_verify.py:81-99,207-212,324-325` -/

/-- @mirror scmd.lean.v5e_verify.ACCEPTED — the oracle statuses credited. -/
def acceptedStatuses : List String := ["exact", "alpha"]
/-- @mirror scmd.lean.v5e_verify.STANDARD_AXIOMS -/
def standardAxioms : List String := ["propext", "Classical.choice", "Quot.sound"]
/-- @mirror scmd.lean.v5e_verify.AUDIT_TAG -/
def auditTag : String := "SCMD_AXIOM_AUDIT"
/-- @mirror scmd.lean.v5e_verify.FORBIDDEN_TOKENS -/
def forbiddenTokens : List String :=
  ["sorry", "admit", "sorryAx", "native_decide", "native", "ofReduceBool", "ofReduceNat",
   "trustCompiler", "skipKernelTC", "axiom", "opaque", "implemented_by", "extern",
   "#exit", "#eval", "run_cmd", "run_tac", "run_elab", "run_meta", "elab", "elab_rules",
   "macro", "macro_rules", "syntax"]
/-- @mirror scmd.lean.v5e_verify.TARGET_STATUSES — statuses that say nothing about the candidate. -/
def targetStatuses : List String :=
  ["chain_misaligned", "no_command", "not_a_theorem", "no_declId", "no_command_state", "not_in_env",
   "no_context", "canon_error", "aux_proof_not_standalone", "exception", "module_failed"]
/-- @mirror scmd.lean.v5e_verify.MODULE_TIMEOUT_DETAIL -/
def moduleTimeoutDetail : String := "timeout"
/-- @mirror scmd.lean.v5e_verify.FORMAT -/
def verdictsFormat : String := "scmd-v5e-verdicts/1"

/-! ## The text guard — `scmd/lean/v5e_verify.py:103,239-255` -/

/-- A start character of `_IDENT` (`[^\W\d]`), restricted to ASCII letters and `_`. -/
def startChar (c : Char) : Bool := c.isAlpha || c == '_'

/-- A continuation character of `_IDENT` (`[\w'!?₀-₉ₐ-ₜᵢ-ᵪⱼ]`), with `\w` restricted to ASCII alphanumerics and `_`. -/
def contChar (c : Char) : Bool :=
  c.isAlphanum || c == '_' || c == '\'' || c == '!' || c == '?' ||
    (0x2080 ≤ c.toNat && c.toNat ≤ 0x2089) || (0x2090 ≤ c.toNat && c.toNat ≤ 0x209C) ||
    (0x1D62 ≤ c.toNat && c.toNat ≤ 0x1D6A) || c.toNat == 0x2C7C

/-- The tokens `_IDENT.finditer` yields, scanning left to right: `#?` + a start char + continuation chars, or a
guillemet run `«…»` (its content, whole); any other character is skipped. Fuel is the input length. -/
def identTokens : Nat → List Char → List String
  | 0, _ => []
  | _, [] => []
  | n + 1, '«' :: t =>
    match t.span (· != '»') with
    | (inside, '»' :: rest) => String.ofList inside :: identTokens n rest
    | _ => identTokens n t
  | n + 1, '#' :: c :: t =>
    if startChar c then
      let (body, rest) := t.span contChar
      String.ofList ('#' :: c :: body) :: identTokens n rest
    else identTokens n (c :: t)
  | n + 1, c :: t =>
    if startChar c then
      let (body, rest) := t.span contChar
      String.ofList (c :: body) :: identTokens n rest
    else identTokens n t

/-- `xs` occurs contiguously in `ys`. -/
def isInfix : List Char → List Char → Bool
  | xs, [] => xs.isEmpty
  | xs, y :: ys => xs.isPrefixOf (y :: ys) || isInfix xs ys

/-- src: `scmd/lean/v5e_verify.py:239-255` (`text_guard`) — the first forbidden token, or `+native` with spaces
removed, or `none`. Tokens are split at `.` (a no-op on `_IDENT`'s matches, which contain no `.`) except a
guillemet run's content, kept whole. The identifier classes are ASCII here where Python's `\w` is Unicode: the
token sets differ, and `textGuardRefinesClaim` states the direction the difference goes. -/
def textGuard (proof : String) : Option String :=
  let cs := proof.toList
  match (identTokens (cs.length + 1) cs).find? (fun t => forbiddenTokens.contains t) with
  | some t => some t
  | none => if isInfix "+native".toList (cs.filter (· != ' ')) then some "+native" else none

/-- open: the ASCII guard refuses at least what Python's Unicode guard refuses (`textGuard` is a refinement in the
safe direction: a narrower identifier class only cuts tokens finer, so a forbidden ASCII token Python isolates is
isolated here too). Argued, not proved. -/
def textGuardRefinesClaim (pythonGuard : String → Option String) : Prop :=
  ∀ s, (pythonGuard s).isSome → (textGuard s).isSome

theorem textGuard_sorry : textGuard "by sorry" = some "sorry" := by decide
theorem textGuard_native : textGuard "by decide +native" = some "native" := by decide
theorem textGuard_guillemet : textGuard "exact «sorry»" = some "sorry" := by decide
theorem textGuard_clean : textGuard "by simp [Nat.add_comm]" = none := by decide

/-! ## Module families and the up-front memory refusal — `scmd/lean/v5e_verify.py:124-190` -/

/-- src: `scmd/lean/v5e_verify.py:124-138` (`FAMILY_PREFIXES`, `family_of_module`). -/
def familyOf (module : String) : String :=
  let pre : List (String × String) :=
    [("Mathlib.", "mathlib"), ("Init.", "init"), ("Std.", "std"), ("NavierStokes", "ns_euler"),
     ("Euler", "ns_euler"), ("P2M.", "p2m"), ("Definitions.", "p2m"), ("Theorems.", "p2m")]
  match pre.find? (fun (p, _) => module == p.dropEndWhile (· == '.') || module.startsWith p) with
  | some (_, f) => f
  | none => "other"

/-- src: `scmd/lean/v5e_verify.py:144-147` (`FAMILY_CAPS`) — (cap, heavy, slice) GB. -/
def familyCaps (f : String) : Nat × Nat × Nat :=
  if f == "mathlib" then (8, 16, 24) else if f == "init" then (4, 8, 16) else if f == "std" then (4, 8, 16)
  else if f == "ns_euler" then (8, 16, 24) else if f == "p2m" then (24, 60, 64) else (8, 16, 24)

/-- src: `scmd/lean/v5e_verify.py:152-154` (`FAMILY_NEED_GB`), in tenths of a GB (2.0 → 20). -/
def familyNeedDeciGB (f : String) : Nat :=
  if f == "mathlib" then 20 else if f == "init" then 12 else if f == "std" then 12
  else if f == "ns_euler" then 72 else if f == "p2m" then 600 else 0

/-- src: `scmd/lean/v5e_verify.py:170-181` (`caps_for`, `too_heavy`) — refused up front when the family needs more
than the heavy cap the run can give it (`min(family heavy, --heavy-cap-gb)`). -/
def tooHeavy (heavyCapGB : Nat) (module : String) : Bool :=
  let f := familyOf module
  familyNeedDeciGB f > 10 * min (familyCaps f).2.1 heavyCapGB

/-! ## Classify — `scmd/lean/v5e_verify.py:324-357` -/

/-- How a singleton module timeout is scored. src: `scmd/lean/v5e_verify.py:324` (`TIMEOUT_VERDICTS`). -/
inductive TimeoutVerdict | unverified | rejected
  deriving DecidableEq, Repr, Inhabited

/-- How the axiom audit runs for a request. src: `scmd/lean/v5e_verify.py:191-195` (`AUDIT_MODES`). -/
inductive AuditMode | command | oracle
  deriving DecidableEq, Repr, Inhabited

/-- src: `scmd/lean/v5e_verify.py:195-203` (`ORACLE_AUDIT_FAMILIES`, `audit_mode_for`, `auto`). -/
def auditModeFor (module : String) : AuditMode :=
  let f := familyOf module
  if f == "init" || f == "std" then .oracle else .command

/-- One oracle result: its status, detail, and (audit mode `oracle`) the axioms it collected. -/
structure OracleResult where
  status : String
  detail : String
  axioms : Option (List String)
  deriving DecidableEq, Repr

/-- src: `scmd/lean/v5e_verify.py:328-357` (`classify`) — the verdict of one oracle result. -/
def classify (r : OracleResult) (tv : TimeoutVerdict) (am : AuditMode) : Verdict :=
  if acceptedStatuses.contains r.status then
    match am with
    | .command => .accepted
    | .oracle =>
      match r.axioms with
      | none => .unverified
      | some axs => if axs.all standardAxioms.contains then .accepted else .refusedAxiom
  else if r.status == "elab_error" && r.detail.startsWith auditTag then .refusedAxiom
  else if r.status == "module_failed" && r.detail == moduleTimeoutDetail && tv == .rejected then .rejected
  else if targetStatuses.contains r.status then .unverified
  else .rejected

/-- `classify` credits exactly the oracle's `exact`/`alpha`, and under oracle audit only with standard axioms. -/
theorem classify_accepted (r : OracleResult) (tv : TimeoutVerdict) (am : AuditMode)
    (h : classify r tv am = .accepted) :
    acceptedStatuses.contains r.status = true ∧
      (am = .oracle → ∃ axs, r.axioms = some axs ∧ axs.all standardAxioms.contains = true) := by
  unfold classify at h
  split at h
  · rename_i hs
    refine ⟨hs, fun ham => ?_⟩
    subst ham
    simp only at h
    split at h
    · cases h
    · rename_i axs hax
      split at h
      · exact ⟨axs, hax, by assumption⟩
      · cases h
  · exfalso
    split at h
    · cases h
    · split at h
      · cases h
      · split at h <;> cases h

/-! ## What the harness answers without judging a candidate — `scmd/lean/v5e_verify.py:316-357` -/

/-- What the oracle can answer for a request WITHOUT judging its candidate, after the bisect has isolated it
(`check_bisect`: a singleton that still fails is answered `module_failed`): the singleton module worker timed out
(`module_failed`, detail `timeout`); it failed otherwise (an OOM `signal_9`, a crash, `rowcheck raised`:
`module_failed` with another detail); the oracle answered a target status (`TARGET_STATUSES`, which says nothing
about the candidate); or, under the oracle audit, an accepted status came back without `axioms`. These are the
External's resource and harness behaviour, not Lean's semantics of the text. src: `scmd/lean/v5e_verify.py:316-357`
(`TIMEOUT_VERDICTS`, `classify`), `:378-381` (the bisect's singleton). -/
inductive Harness
  | timeout | workerFailed | targetStatus | noAxioms
  deriving DecidableEq, Repr, Inhabited

/-- The verdict `classify` gives a harness answer: a singleton timeout is `rejected` under `--timeout-verdict
rejected`; everything else here is `unverified`. -/
def Harness.verdict : Harness → TimeoutVerdict → Verdict
  | .timeout, .rejected => .rejected
  | _, _ => .unverified

/-- A representative oracle result of each harness answer (the detail of a worker failure is any other string). -/
def Harness.result : Harness → OracleResult
  | .timeout => { status := "module_failed", detail := moduleTimeoutDetail, axioms := none }
  | .workerFailed => { status := "module_failed", detail := "signal_9", axioms := none }
  | .targetStatus => { status := "no_command", detail := "", axioms := none }
  | .noAxioms => { status := "exact", detail := "", axioms := none }

/-- The audit mode a harness answer arises under (`noAxioms` only under the oracle audit). -/
def Harness.auditMode : Harness → AuditMode
  | .noAxioms => .oracle
  | _ => .command

/-- `Harness.verdict` is `classify`'s verdict of the harness answer's oracle result. -/
theorem Harness.verdict_classify (h : Harness) (tv : TimeoutVerdict) :
    classify h.result tv h.auditMode = h.verdict tv := by
  cases h <;> cases tv <;> decide

/-- No harness answer is `accepted`. -/
theorem Harness.verdict_ne_accepted (h : Harness) (tv : TimeoutVerdict) : h.verdict tv ≠ .accepted := by
  cases h <;> cases tv <;> decide

/-! ## Surface -/

/-- A target row as the verifier names it. src: `scmd/lean/v5e_verify.py:219-231` (`Target`). -/
structure Target where
  key : String
  constId : Nat
  module : String
  deriving DecidableEq, Repr, Inhabited

/-- `--dense-names`: what the verifier does to a drawn text before checking it on a `locals_dense` release.
`reject` checks it as drawn; `derive` first inverts the unit's dense-name compaction (`scmdb.dense_invert`).
src: `scmd/lean/v5e_dense.py:38` (`DENSE_MODES`), `scmd/eval/v5e_cli.py:714-727` (`_rewrite`), `1421-1426` (the
flag; its default is the release's, `v5e_dense.py:43-55`, `derive` on `scmdb/5` with `locals_dense`). -/
inductive DenseMode | reject | derive
  deriving DecidableEq, Repr, Inhabited

/-- One candidate as `v5e-verify` receives it: the drawn text (`draws.jsonl` `text`), and the two run flags that
decide what is sent to Lean: `--dense-names` and `--no-guard` (`guard = false`, NEGATIVE CONTROL ONLY).
src: `scmd/eval/v5e_cli.py:735-751`, `1416`, `1421`; `scmd/lean/v5e_verify.py:477-528`. -/
structure Candidate where
  text : String
  dense : DenseMode := .reject
  guard : Bool := true
  deriving DecidableEq, Repr, Inhabited

/-- What `check_pins` cross-checks before any request is sent: the release's two records agree on `database_id` (and
it is the expected one, when one is given); the oracle workspace's toolchain is the release's and the spec's; the
root package and every pinned package are at the revision the release was built at and the spec expects.
src: `scmd/lean/v5e_verify.py:596-649` (`check_pins`). -/
structure OraclePins where
  releaseDatabaseId : String
  manifestDatabaseId : String
  expectDatabaseId : Option String := none
  workspaceToolchain : String
  releaseToolchain : String
  specToolchain : String
  /-- (package, workspace rev, release-built rev, spec-expected rev) -/
  packages : List (String × Option String × Option String × Option String)
  deriving DecidableEq, Repr, Inhabited

/-- `check_pins` passes. A refusal raises `VerifyError` and no verdict is written. -/
def OraclePins.ok (p : OraclePins) : Bool :=
  p.releaseDatabaseId == p.manifestDatabaseId && p.expectDatabaseId.all (· == p.releaseDatabaseId) &&
    p.workspaceToolchain == p.releaseToolchain && p.workspaceToolchain == p.specToolchain &&
    p.packages.all (fun (_, ws, built, want) => ws == want && built == want)

/-- The pins of a verification against the v6b release under the package's toolchain: its identity, v4.34.0. -/
def OraclePins.forRelease (dbId : String) : OraclePins :=
  { releaseDatabaseId := dbId, manifestDatabaseId := dbId, expectDatabaseId := some dbId,
    workspaceToolchain := "leanprover/lean4:v4.34.0", releaseToolchain := "leanprover/lean4:v4.34.0",
    specToolchain := "leanprover/lean4:v4.34.0", packages := [] }

theorem OraclePins.forRelease_ok (d : String) : (OraclePins.forRelease d).ok = true := by
  simp [OraclePins.ok, OraclePins.forRelease]

/-- One verification request: the target, the candidate (`none`: the draw did not decode, so it is never sent;
the scorer's `join` counts it `decode_error`), the run's heavy cap and timeout reading. Every field is something
the actuator sends: a `draws.jsonl` line (`target`, `c`, `text`), the module the release names for `c`, and argv
(`--heavy-cap-gb`, `--timeout-verdict`, `--dense-names`, `--no-guard`). -/
structure Input where
  target : Target
  proof : Option Candidate
  heavyCapGB : Nat
  timeoutVerdict : TimeoutVerdict
  /-- `--release`: the scmdb/5 release directory the run verifies against (argv; required by `_oracle_args`,
  `v5e_cli.py:1282`). -/
  release : String := ""
  /-- What `check_pins` reads off `--release`, `--spec` and the workspace before any request is sent; its
  `releaseDatabaseId` is the RELEASE IDENTITY the verdict is of (`OraclePins.database_id`). -/
  pins : OraclePins := default
  deriving DecidableEq, Repr, Inhabited

/-- The release identity a request is verified against: the `database_id` `check_pins` read. -/
def Input.releaseId (i : Input) : String := i.pins.releaseDatabaseId

/-- The argv flags a request's run carries. src: `scmd/eval/v5e_cli.py:1289,1411-1426`. -/
def Input.flags (i : Input) : List String :=
  ["--release", i.release] ++ (match i.pins.expectDatabaseId with | some d => ["--database-id", d] | none => []) ++
  ["--heavy-cap-gb", toString i.heavyCapGB,
   "--timeout-verdict", match i.timeoutVerdict with | .unverified => "unverified" | .rejected => "rejected"] ++
  (match i.proof with
   | some c => ["--dense-names", match c.dense with | .reject => "reject" | .derive => "derive"] ++
       (if c.guard then [] else ["--no-guard"])
   | none => [])

/-- The verifier surface: a request in, a verdict out. -/
abbrev surface : Core.Surface := { Input := Input, Obs := Verdict }

/-- The actuator admits a request naming a target and a module, with a positive heavy cap, against a named release
whose pins pass `check_pins` (a refusal there raises `VerifyError` before any verdict is written,
`v5e_cli.py:699`, `v5e_verify.py:596-649`): the release's guard is the actuator's. -/
def Input.admits (i : Input) : Bool :=
  !i.target.key.isEmpty && !i.target.module.isEmpty && i.heavyCapGB > 0 &&
    !i.release.isEmpty && !i.releaseId.isEmpty && i.pins.ok

/-- The verifier actuator: `python -m scmd.eval.cli v5e-verify` (registered by `scmd/eval/v5e_cli.py:1411`), which
runs `scmdb rowcheck`. -/
def actuator : Core.Actuator surface := { id := "v5e-verify", channel := .exec, admits := Input.admits }

/-- The verdicts the Python reaches before Lean that a request alone decides, in its order: decode error
(`v5e_cli`), too heavy, the text guard on the text AS DRAWN when nothing rewrites it (`--dense-names reject`, guard
on). src: `scmd/lean/v5e_verify.py:516-528`. Under `derive` the guard reads the INVERTED text, which only the
External computes; that half is in `Proves` (and exactly in `semVerdictExact`). `none`: the request goes on. -/
def preLean (i : Input) : Option Verdict :=
  match i.proof with
  | none => some .decodeError
  | some c =>
    if tooHeavy i.heavyCapGB i.target.module then some .moduleTooHeavy
    else if c.guard && c.dense == .reject && (textGuard c.text).isSome then some .refusedText
    else none

/-! ## Model: what acceptance means over the constitution's kernel -/

/-- The semantics a verifier is stated against: the abstract kernel, the environment a target's declaration is
elaborated in, the row's stored kernel type, how a text elaborates, the axioms a term reaches, and the release's
dense-name inversion (`scmdb.dense_invert`, run by the verifier under `--dense-names derive`: the External's own
function of the release, given here as a parameter; `v5e_dense.py:66-112`). -/
structure Semantics (T : TT) where
  envOf : Target → T.Env
  stmtOf : Target → T.Expr
  elabText : T.Env → String → Option T.Expr
  axiomsOf : T.Env → T.Expr → List String
  invert : Target → String → String := fun _ s => s
  /-- The harness's answer for a request that reaches the oracle, when it does not judge the candidate (a module
  timeout, a worker failure, a target status, no axioms under the oracle audit); `none` when the oracle judges it.
  The External's own wall-clock and memory behaviour, a parameter of the model like `invert`: a log replays against a
  model whose `harness` is fixed before the log, and every `unverified` it did not predict refutes the link. -/
  harness : Input → Option Harness := fun _ => none

/-- The text the verifier sends to Lean: as drawn, or its dense-name inversion. src:
`scmd/lean/v5e_verify.py:518` (`sent, info = rewritten.get((key, text), (text, None))`). The verdict is keyed by
the text AS DRAWN (`proof_sha(text)`, line 517). -/
def Candidate.sent {T : TT} (W : Semantics T) (t : Target) (c : Candidate) : String :=
  match c.dense with
  | .reject => c.text
  | .derive => W.invert t c.text

/-- The sent text elaborates to a term the kernel checks against the stored type in the declaration's
environment, reaching only the standard axioms. -/
def Elaborates {T : TT} (W : Semantics T) (t : Target) (c : Candidate) : Prop :=
  ∃ π, W.elabText (W.envOf t) (c.sent W t) = some π ∧ T.checks (W.envOf t) π (W.stmtOf t) ∧
    ∀ a ∈ W.axiomsOf (W.envOf t) π, a ∈ standardAxioms

/-- The candidate proves its target: the guard (when on) passes the SENT text, and the sent text elaborates. -/
def Proves {T : TT} (W : Semantics T) (t : Target) (c : Candidate) : Prop :=
  (c.guard = true → textGuard (c.sent W t) = none) ∧ Elaborates W t c

/-- No pre-Lean verdict is `accepted`. -/
theorem preLean_ne_accepted (i : Input) : preLean i ≠ some .accepted := by
  unfold preLean
  split
  · simp
  · split
    · simp
    · split <;> simp

open Classical in
/-- The verdict the semantics determines, in the verifier's order: the pre-Lean verdict if any; else the text guard
on the SENT text (`v5e_verify.py:524-528`; predicted `rejected` here, `refused_text` by the verifier, both
uncredited and neither `unverified`, so within `near`); else the harness's answer when it does not judge the
candidate (`W.harness`, `Harness.verdict`); else `accepted` exactly when the sent text elaborates, `rejected`
otherwise. Noncomputable: it decides `Elaborates` classically. `semVerdictExact` predicts the guard's tag itself. -/
noncomputable def semVerdict {T : TT} (W : Semantics T) (i : Input) : Verdict :=
  match preLean i with
  | some v => v
  | none =>
    match i.proof with
    | some p =>
      if p.guard = true ∧ (textGuard (p.sent W i.target)).isSome = true then .rejected
      else match W.harness i with
        | some h => h.verdict i.timeoutVerdict
        | none => if Elaborates W i.target p then .accepted else .rejected
    | none => .decodeError

open Classical in
/-- The verdict tag itself: after `preLean`, the guard on the SENT text (`v5e_verify.py:524-528`), then the
harness, then elaboration. -/
noncomputable def semVerdictExact {T : TT} (W : Semantics T) (i : Input) : Verdict :=
  match preLean i with
  | some v => v
  | none =>
    match i.proof with
    | some c =>
      if c.guard = true ∧ (textGuard (c.sent W i.target)).isSome = true then .refusedText
      else match W.harness i with
        | some h => h.verdict i.timeoutVerdict
        | none => if Elaborates W i.target c then .accepted else .rejected
    | none => .decodeError

/-- `semVerdict` and the exact verdict agree on credit (they differ at most by `rejected` vs `refused_text`). -/
theorem semVerdict_credited {T : TT} (W : Semantics T) (i : Input) :
    (semVerdict W i).credited = (semVerdictExact W i).credited := by
  unfold semVerdict semVerdictExact
  cases preLean i with
  | some v => rfl
  | none =>
    simp only
    cases i.proof with
    | none => rfl
    | some c =>
      simp only
      by_cases hg : c.guard = true ∧ (textGuard (c.sent W i.target)).isSome = true
      · simp only [hg, and_self, ↓reduceIte]; decide
      · simp only [hg, ↓reduceIte]

/-- `semVerdict` and the exact verdict agree on `unverified`. -/
theorem semVerdict_unverified {T : TT} (W : Semantics T) (i : Input) :
    (semVerdict W i == .unverified) = (semVerdictExact W i == .unverified) := by
  unfold semVerdict semVerdictExact
  cases preLean i with
  | some v => rfl
  | none =>
    simp only
    cases i.proof with
    | none => rfl
    | some c =>
      simp only
      by_cases hg : c.guard = true ∧ (textGuard (c.sent W i.target)).isSome = true
      · simp only [hg, and_self, ↓reduceIte]; decide
      · simp only [hg, ↓reduceIte]

/-- An `accepted` semantic verdict: the request went to Lean (no pre-Lean verdict), the harness judged it, and the
candidate proves its target. -/
theorem semVerdict_accepted {T : TT} {W : Semantics T} {i : Input} (h : semVerdict W i = .accepted) :
    ∃ p, i.proof = some p ∧ preLean i = none ∧ W.harness i = none ∧ Proves W i.target p := by
  unfold semVerdict at h
  cases hpre : preLean i with
  | some v =>
    simp only [hpre] at h
    subst h
    exact absurd hpre (preLean_ne_accepted i)
  | none =>
    simp only [hpre] at h
    cases hpf : i.proof with
    | none => simp [hpf] at h
    | some p =>
      simp only [hpf] at h
      by_cases hg : p.guard = true ∧ (textGuard (p.sent W i.target)).isSome = true
      · simp [hg] at h
      · simp only [hg, ↓reduceIte] at h
        cases hh : W.harness i with
        | some hv =>
          simp only [hh] at h
          exact absurd h (Harness.verdict_ne_accepted hv _)
        | none =>
          simp only [hh] at h
          by_cases he : Elaborates W i.target p
          · refine ⟨p, rfl, rfl, rfl, fun hgd => ?_, he⟩
            cases hx : textGuard (p.sent W i.target) with
            | none => rfl
            | some _ => exact absurd ⟨hgd, by simp [hx]⟩ hg
          · simp [he] at h

/-- The tolerance: the observed verdict agrees with the predicted one on credit (only `accepted` counts) AND on being
`unverified`. An `unverified` the model did not predict — a harness failure on a request `W.harness` says the oracle
judges — REFUTES the link, so a verifier that times out on everything cannot corroborate it; one the model predicts
(`W.harness i = some _`, read `unverified` by `Harness.verdict`) is matched only by `unverified`. -/
def near (_ : Input) (p o : Verdict) : Bool :=
  p.credited == o.credited && ((p == .unverified) == (o == .unverified))

/-- Under `near`, an observation is `unverified` exactly when the prediction is. -/
theorem near_unverified_iff {i : Input} {p o : Verdict} (h : near i p o = true) :
    (o == .unverified) = (p == .unverified) := by
  unfold near at h; revert h; cases p <;> cases o <;> decide

/-- Under `near`, an observation is `accepted` exactly when the prediction is. -/
theorem near_accepted_iff {i : Input} {p o : Verdict} (h : near i p o = true) :
    (o == .accepted) = (p == .accepted) := by
  unfold near at h; revert h; cases p <;> cases o <;> decide

/-- The verifier model: stateless, predicting `semVerdict`. -/
noncomputable def model {T : TT} (W : Semantics T) : Core.Model surface :=
  { MState := Unit, predict := fun _ i => semVerdict W i, next := fun _ _ => (), near := near }

/-- The domain: admitted requests — so a request whose pins `check_pins` refuses is outside it. -/
def domain : Core.Domain surface := Input.admits

/-- A request whose pins fail is not admitted: no verdict is predicted for it. -/
theorem admits_pins {i : Input} (h : i.admits = true) : i.pins.ok = true ∧ i.releaseId ≠ "" := by
  simp only [Input.admits, Bool.and_eq_true, Bool.not_eq_eq_eq_not, Bool.not_true,
    String.isEmpty_eq_false_iff] at h
  exact ⟨h.2, by simpa using h.1.2⟩

/-- A request against a release whose `RELEASE.json` and `MANIFEST.json` disagree is outside the domain. -/
theorem domain_refuses_split_release {i : Input} (h : i.pins.releaseDatabaseId ≠ i.pins.manifestDatabaseId) :
    domain i = false := by
  have : i.pins.ok = false := by
    simp only [OraclePins.ok, Bool.and_eq_false_iff, beq_eq_false_iff_ne]
    left; left; left; left; exact h
  simp [domain, Input.admits, this]

/-- **The verifier link** — a premise: what the real verifier answers is within tolerance of the semantics. Its
content is the oracle's soundness (an `exact`/`alpha` status means the kernel accepted), the axiom audit's, the
dense inversion's fidelity to `W.invert`, `classify`'s fidelity, and the harness's fidelity to `W.harness`. -/
def VerifyLink {T : TT} (W : Semantics T) (E : Core.External surface) (R : E.State → Unit → Prop) : Prop :=
  Core.Link E (model W) domain R

/-- **Accepted is sound under the link**: the text passed the guards and proves its target. -/
theorem accepted_sound {T : TT} {W : Semantics T} {E : Core.External surface} {R : E.State → Unit → Prop}
    (hL : VerifyLink W E R) {s s' : E.State} (hR : R s ()) {i : Input} (hD : domain i = true)
    (hstep : E.step s i .accepted s') :
    ∃ p, i.proof = some p ∧ preLean i = none ∧ Proves W i.target p := by
  have ⟨hn, _⟩ := hL s () i .accepted s' hD hR hstep
  have hp : semVerdict W i = .accepted := by
    have h' := near_accepted_iff (i := i) (p := semVerdict W i) (o := .accepted) hn
    revert h'; cases semVerdict W i <;> decide
  obtain ⟨p, h1, h2, _, h4⟩ := semVerdict_accepted hp
  exact ⟨p, h1, h2, h4⟩

/-- **An unverified verdict is predicted under the link**: the real verifier answers `unverified` only where the
harness model says the oracle does not judge the request. -/
theorem unverified_predicted {T : TT} {W : Semantics T} {E : Core.External surface} {R : E.State → Unit → Prop}
    (hL : VerifyLink W E R) {s s' : E.State} (hR : R s ()) {i : Input} (hD : domain i = true)
    (hstep : E.step s i .unverified s') : semVerdict W i = .unverified := by
  have ⟨hn, _⟩ := hL s () i .unverified s' hD hR hstep
  have h' := near_unverified_iff (i := i) (p := semVerdict W i) (o := .unverified) hn
  revert h'; cases semVerdict W i <;> decide

/-- Accepted gives a term the kernel checks in the declaration's environment: `sufficient_full`'s conclusion
without its citation clause. -/
theorem accepted_checks {T : TT} {W : Semantics T} {t : Target} {p : Candidate} (h : Proves W t p) :
    ∃ π, T.checks (W.envOf t) π (W.stmtOf t) :=
  let ⟨_, π, _, hc, _⟩ := h; ⟨π, hc⟩

/-- open: NOT established by the code. The reading "accepted ⇒ a proof checked under the row's BASE ∪ ambient"
(`Sufficient`, with every cited constant in `BASE` or the ambient). `rowcheck` elaborates in the declaration's full
scope (`scmd/lean/v5e_verify.py:3-10`) and nothing checks the candidate's citations against the presented slots, so
a candidate citing an unpresented lemma is accepted. -/
def BaseBoundedClaim {T : TT} (W : Semantics T) (refs : T.Expr → List T.Const) (base : Target → List T.Const)
    (ambient : T.Const → Prop) : Prop :=
  ∀ t p, Proves W t p → ∃ π, W.elabText (W.envOf t) (p.sent W t) = some π ∧ ∀ c ∈ refs π, c ∈ base t ∨ ambient c

/-- open: the dense inversion neither creates nor removes a forbidden token, so the guard reads the same verdict
on the drawn and the sent text and `preLean`'s drawn-text guard is the verifier's under `derive` too. Not checked
anywhere: `scmdb.dense_invert` substitutes the release's original binder names, and a binder may be named
anything the guard lists that Lean admits as an identifier. -/
def DenseGuardInvariantClaim {T : TT} (W : Semantics T) : Prop :=
  ∀ t s, (textGuard (W.invert t s)).isSome = (textGuard s).isSome

/-- **The gold control's theorem.** A row the constitution certifies has a gold term the verifier must accept, when
the declaration's environment holds the release's, the stored type is the row's statement, the gold text (sent as
drawn, guard on) passes the guard and elaborates to the gold term, and the gold term reaches only standard
axioms. -/
theorem gold_proves {T : TT} (W : Semantics T) (E : T.Env) (D : Database T.Const)
    (stmt gold : Row T.Const → T.Expr) (r : Row T.Const) (hc : Certified T E D stmt gold r)
    (t : Target) (goldText : String) (hE : T.refines E (W.envOf t)) (hs : W.stmtOf t = stmt r)
    (hg : textGuard goldText = none)
    (he : W.elabText (W.envOf t) goldText = some (gold r))
    (hax : ∀ a ∈ W.axiomsOf (W.envOf t) (gold r), a ∈ standardAxioms) :
    Proves W t { text := goldText } := by
  refine ⟨fun _ => hg, gold r, he, ?_, hax⟩
  rw [hs]
  exact T.mono hE (T.mono (T.axiomatize_refines E _) hc.kernel)

/-- A pre-Lean refusal under `reject` is the guard's verdict on the drawn text. -/
theorem preLean_refusedText {i : Input} {c : Candidate} (hp : i.proof = some c) (hc : c.dense = .reject)
    (hg : c.guard = true) (hh : tooHeavy i.heavyCapGB i.target.module = false)
    (ht : (textGuard c.text).isSome = true) : preLean i = some .refusedText := by
  simp [preLean, hp, hc, hg, hh, ht]

/-- Under `--no-guard` nothing is refused for its text before Lean. -/
theorem preLean_noGuard {i : Input} {c : Candidate} (hp : i.proof = some c) (hg : c.guard = false) :
    preLean i ≠ some .refusedText := by
  simp only [preLean, hp, hg, Bool.false_and]
  split <;> simp

end Scmd.Verify
