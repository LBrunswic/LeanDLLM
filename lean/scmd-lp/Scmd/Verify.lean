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
(`accepted_sound`). `rowcheck` runs in the module's full scope and never restricts the candidate to the presented
slots, so by ruling #20 (2026-10-24, `v6/wp-o-s50pkg @ 590cf20`) a candidate drawn under a BASE is credited only through a
SOURCE-LEVEL citation check: every DENOTING reference the oracle records in its proof names a constant of
`slot_consts ∪ core ∪ ambient ∪ {target}` (by user-facing name parts; an internal detail is outside unless it is a
slot or core constant, ruling R-LP-3), and no search tactic is used (`refused_citation` otherwise). That is `BaseBoundedClaim`, PROVED of the model (`baseBounded`) and
transferred to every real `accepted` (`accepted_base_bounded`). It is still NOT `Sufficient` at kernel level — a
`simp` proof reaches lemmas its text never names — and that reading is the report-only measurement
`kernelOutside`, never a claim. The other direction holds as a theorem: a row the constitution certifies has a gold
term the verifier must accept (`gold_proves`), which is what the gold control (≥ 0.99) measures; under the citation
check the gold control additionally needs the gold text's denoting references inside its BASE. That is MEASURED, not
by construction: before R-LP-3 the internal-detail rule refused one gold per arm (`Polynomial.Chebyshev.S_add_two`,
citing its own slots `S.eq_3`/`S.eq_4`), which the shown-slot exemption now accepts (`citesOk_of_shown`).

**What is sent and what comes back.** A request carries what `v5e-verify` receives: a `draws.jsonl` line (target,
constant, drawn text), the run's argv (`--release`, `--database-id`, `--heavy-cap-gb`, `--timeout-verdict`,
`--dense-names`, `--no-guard`), and the pins `check_pins` reads before any request is sent (`OraclePins`, whose
`database_id` is the release identity a verdict is of). The actuator admits, and the domain holds, only a request
whose pins pass: `check_pins` refusing is `VerifyError` before any verdict (`v5e_verify.py:596-649`).
The dense-name inversion `--dense-names derive` applies (`scmdb.dense_invert`) is the External's own function of
the release, a field of the model's `Semantics` (`invert`); the text guard reads the text SENT (the inverted one
under `derive`), and is skipped under `--no-guard`. What comes back is one `verdicts.jsonl` line, read by
`Scmd.Verify.Observable` into the verdict type the scorer also uses (`Scmd.Score.Verdict` is this `Verdict`).

Sources: `scmd/lean/v5e_verify.py`, two commits, lines cited per declaration. Unmarked line numbers are `47b70ba`
(`v6/gen1`, the pin this package mirrors). Lines marked **[wp-o]** are the S50 citation check, the BASE digest, the
Unicode-class scan and the sidecars, cited at **`v6/wp-o-s50pkg @ 590cf20`** (`wpoCommit`; `~/LeanDLLM-s50pkg`, the
S50 package commit — `54135c7` above it changes one doc and no code), file:line AT THAT COMMIT: `_IDENT` :131,
`V_REFUSED_CITATION` :147, `SEARCH_TACTIC_KINDS` :156, `SEARCH_TACTIC_TOKENS` :165, `_search_kind` :170,
`search_token` :174, `norm_parts` :186, `_num_suffix` :191, `is_internal_detail` :195, `base_digest` :215, `Base`
:225 (`presented` :237, `Base.build` :240), `Citations` :263, `CITES_OUTSIDE_MAX` :274, `proof_citations` :277,
`cites_outside_base` :335, `citation_verdict` :349, `text_guard` :483, `user_parts` :502, `classify` :572,
`Checked.as_dict` :697, `verify` :756, `VerdictMap` :1089, `verdict_key` :1154, `read_verdicts` :1159. That file's
sha256 at the commit is `wpoVerifySha256`; `tools/check-pins.sh` checks the commit exists, the digest, and that each
of these names is defined at the cited line. No Mathlib, no `import Lean`.

**Ruling R-LP-3 (maintainer, 2026-10-24, `Scmd.Pressures.rLP3Cite`): "Exempt shown slots".** An internal-detail name
(`S.eq_3`) is outside BASE unless it is itself a slot or core constant of the candidate's BASE (`refOk`, `shownNames`;
`citesOk_of_shown`, `citesOk_shown`): citing a premise the model was shown is never a failure.

**Unicode.** Python's `_IDENT` reads `re.UNICODE` `\w`/`\d`; the model reads the External's own classes
(`Semantics.uclass : UClass`, exact on ASCII), so it never refuses — by text guard or search scan — what Python
accepts for a character class (`hαhint` is one Python token, no search tactic). The ASCII instance (`textGuard`,
`searchTactic`) is what the kernel evaluates; on an all-ASCII text every class agrees (`textGuardU_ascii`,
`searchTacticU_ascii`). Evidence (#22): the ASCII instance is replayed ONE-sided (`Scmd.Evidence.DiffTextGuard`,
`textGuardRefinesClaim`); `textGuardU` at Python's own classes (a dumped table, `Scmd.Evidence.DiffTextGuardU`) is
replayed TWO-sided on the same 2,694,712 texts. `searchTacticU` is replayed by no log.
-/

open SCMDB.Constitution

namespace Scmd.Verify

/-- The Python commit every **[wp-o]** line of this package cites: branch `v6/wp-o-s50pkg` of `~/LeanDLLM-s50pkg`,
commit `590cf20` ("S50(M7): S50 signing package — verifier citation check (R-LP-3), R11 tree control in the scorer,
arms_by_tier keys, write-time sha256 provenance"). `54135c7` above it is doc-only (`git diff 590cf20 54135c7 -- scmd
tools` is empty). Checked by `tools/check-pins.sh` (`git cat-file -e`). -/
def wpoCommit : String := "590cf209cc855750b0344985bbf1344c0f1f4934"

/-- sha256 of `scmd/lean/v5e_verify.py` AT `wpoCommit` (`git show 590cf20:scmd/lean/v5e_verify.py | sha256sum`),
checked by `tools/check-pins.sh`. -/
def wpoVerifySha256 : String := "736520b7d260e5ef8239a30aad7a1ea7800ca7ff7df05ff94de4bd0c65569930"

/-- sha256 of `scmd/eval/v5e_score.py` AT `wpoCommit`, checked by `tools/check-pins.sh`. -/
def wpoScoreSha256 : String := "9f85188c2c859c5b04a5915a4d011de5b87e9ef7e4b11cceb99dfff401a3e1b7"

/-- sha256 of `doc/v6-gates-draft-2026-10-19.toml` AT `wpoCommit`, checked by `tools/check-pins.sh`. -/
def wpoDraftSha256 : String := "ddf6c8b17d64233420144eb27e10b27396f1d9f99617564923dd84bb06ce0d6d"

/-! ## Verdicts — `scmd/lean/v5e_verify.py:106-118` -/

/-- The verifier's verdict on one distinct (target, text). src: `scmd/lean/v5e_verify.py:106-118` (`VERDICTS`). -/
inductive Verdict
  | accepted | rejected | refusedText | refusedAxiom | unverified | decodeError | moduleTooHeavy
  /-- ruling #20 (2026-10-24): the oracle accepted the text but a DENOTING occurrence in the proof names a constant
  outside the request's BASE (`slot_consts ∪ core_consts ∪ ambient ∪ {target}`), or an internal detail. A failure,
  never credited, never `unverified`. -/
  | refusedCitation
  deriving DecidableEq, Repr, Inhabited

/-- src: `scmd/lean/v5e_verify.py:106-118` — the spelling in `verdicts.jsonl`. -/
def Verdict.name : Verdict → String
  | .accepted => "accepted" | .rejected => "rejected" | .refusedText => "refused_text"
  | .refusedAxiom => "refused_axiom" | .unverified => "unverified" | .decodeError => "decode_error"
  | .moduleTooHeavy => "module_too_heavy" | .refusedCitation => "refused_citation"

def Verdict.all : List Verdict :=
  [.accepted, .rejected, .refusedText, .refusedAxiom, .unverified, .decodeError, .moduleTooHeavy, .refusedCitation]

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

/-! ## The text guard — `scmd/lean/v5e_verify.py` (`_IDENT`, `text_guard`)

Python's `_IDENT` (`#?[^\W\d][\w'!?₀-₉ₐ-ₜᵢ-ᵪⱼ]*|«[^»]*»`, `re.UNICODE`) reads Unicode `\w` and `\d`. The Unicode
database is not transcribed: the two classes are a PARAMETER (`UClass`), constrained to be exactly Python's on ASCII
(`UClass.ascii`: `\w` ∩ ASCII = `[A-Za-z0-9_]`, `\d` ∩ ASCII = `[0-9]`). The verifier model reads the External's own
classes (`Semantics.uclass`), so it never refuses a text Python's guard or search scan accepts because of a
character class; `asciiClass` is the ASCII instance, the one the kernel can evaluate (`textGuard`, `searchTactic`),
and on an all-ASCII text every class gives the same answer (`textGuardU_ascii`, `searchTacticU_ascii`). -/

/-- Python's `re.UNICODE` classes `\w` (`word`) and `\d` (`digit`), and `str.isdigit` (`isdigit`), as a parameter: any
predicates that agree with Python on ASCII. -/
structure UClass where
  word : Char → Bool
  digit : Char → Bool
  /-- Python's `str.isdigit` on one character (`_num_suffix`): wider than `\d` (`'₃'.isdigit()` is true). -/
  isdigit : Char → Bool
  ascii : ∀ c : Char, c.toNat < 128 →
    word c = (c.isAlphanum || c == '_') ∧ digit c = c.isDigit ∧ isdigit c = c.isDigit

/-- A start character of `_IDENT`: `[^\W\d]`, a word character that is not a digit. -/
def UClass.start (U : UClass) (c : Char) : Bool := U.word c && !U.digit c

/-- A continuation character of `_IDENT`: `[\w'!?₀-₉ₐ-ₜᵢ-ᵪⱼ]`. -/
def UClass.cont (U : UClass) (c : Char) : Bool :=
  U.word c || c == '\'' || c == '!' || c == '?' ||
    (0x2080 ≤ c.toNat && c.toNat ≤ 0x2089) || (0x2090 ≤ c.toNat && c.toNat ≤ 0x209C) ||
    (0x1D62 ≤ c.toNat && c.toNat ≤ 0x1D6A) || c.toNat == 0x2C7C

/-- The ASCII instance: `\w` = `[A-Za-z0-9_]`, `\d` = `[0-9]` (Python's classes restricted to ASCII). -/
def asciiClass : UClass where
  word c := c.isAlphanum || c == '_'
  digit c := c.isDigit
  isdigit c := c.isDigit
  ascii := by intro c _; exact ⟨rfl, rfl, rfl⟩

/-- On an ASCII character every class is the ASCII one. -/
theorem UClass.agree_ascii (U : UClass) {c : Char} (h : c.toNat < 128) :
    U.start c = asciiClass.start c ∧ U.cont c = asciiClass.cont c := by
  obtain ⟨hw, hd, _⟩ := U.ascii c h
  simp [UClass.start, UClass.cont, hw, hd, asciiClass]

/-- A start character of `_IDENT` under the ASCII class (`isAlpha` or `_`). -/
def startChar (c : Char) : Bool := asciiClass.start c

/-- A continuation character of `_IDENT` under the ASCII class. -/
def contChar (c : Char) : Bool := asciiClass.cont c

/-- The tokens `_IDENT.finditer` yields, scanning left to right, under start/continuation classes `st`/`ct`:
`#?` + a start char + continuation chars, or a guillemet run `«…»` (its content, whole); any other character is
skipped. Fuel is the input length. -/
def identTokensBy (st ct : Char → Bool) : Nat → List Char → List String
  | 0, _ => []
  | _, [] => []
  | n + 1, '«' :: t =>
    match t.span (· != '»') with
    | (inside, '»' :: rest) => String.ofList inside :: identTokensBy st ct n rest
    | _ => identTokensBy st ct n t
  | n + 1, '#' :: c :: t =>
    if st c then
      let (body, rest) := t.span ct
      String.ofList ('#' :: c :: body) :: identTokensBy st ct n rest
    else identTokensBy st ct n (c :: t)
  | n + 1, c :: t =>
    if st c then
      let (body, rest) := t.span ct
      String.ofList (c :: body) :: identTokensBy st ct n rest
    else identTokensBy st ct n t

/-- `_IDENT`'s tokens under the classes `U`. -/
def identTokensU (U : UClass) : Nat → List Char → List String := identTokensBy U.start U.cont

/-- `_IDENT`'s tokens under the ASCII class. -/
def identTokens : Nat → List Char → List String := identTokensU asciiClass

/-- `xs` occurs contiguously in `ys`. -/
def isInfix : List Char → List Char → Bool
  | xs, [] => xs.isEmpty
  | xs, y :: ys => xs.isPrefixOf (y :: ys) || isInfix xs ys

/-- src: `scmd/lean/v5e_verify.py:483` [wp-o] (`text_guard`; `_IDENT` :131), `:239` at `47b70ba` — the first forbidden token, or
`+native` with spaces removed, or `none`, under the classes `U`. Tokens are split at `.` (a no-op on `_IDENT`'s
matches, which contain no `.`) except a guillemet run's content, kept whole. -/
def textGuardU (U : UClass) (proof : String) : Option String :=
  let cs := proof.toList
  match (identTokensU U (cs.length + 1) cs).find? (fun t => forbiddenTokens.contains t) with
  | some t => some t
  | none => if isInfix "+native".toList (cs.filter (· != ' ')) then some "+native" else none

/-- The text guard under the ASCII class: what the kernel evaluates, and what the #22 replay compares against
Python's guard. -/
def textGuard (proof : String) : Option String := textGuardU asciiClass proof

/-- Spans of agreeing predicates agree. -/
theorem spanLoop_congr {p q : Char → Bool} : ∀ (l acc : List Char), (∀ x ∈ l, p x = q x) →
    List.span.loop p l acc = List.span.loop q l acc
  | [], _, _ => rfl
  | x :: xs, acc, h => by
    have hx := h x (List.mem_cons_self ..)
    simp only [List.span.loop, hx]
    cases q x with
    | true => exact spanLoop_congr xs _ (fun y hy => h y (List.mem_cons_of_mem _ hy))
    | false => rfl

theorem span_congr {p q : Char → Bool} (l : List Char) (h : ∀ x ∈ l, p x = q x) : l.span p = l.span q :=
  spanLoop_congr l [] h

theorem spanLoop_snd {p : Char → Bool} :
    ∀ (l acc : List Char) {x : Char}, x ∈ (List.span.loop p l acc).2 → x ∈ l
  | [], _, _, h => by simp [List.span.loop] at h
  | y :: ys, acc, x, h => by
    simp only [List.span.loop] at h
    cases hp : p y with
    | true => rw [hp] at h; exact List.mem_cons_of_mem _ (spanLoop_snd ys _ h)
    | false => rw [hp] at h; exact h

theorem mem_span_snd {p : Char → Bool} {l : List Char} {x : Char} (h : x ∈ (l.span p).2) : x ∈ l :=
  spanLoop_snd l [] h

/-- `_IDENT`'s tokens depend on the classes only at the text's characters. -/
theorem identTokensBy_congr {st ct st' ct' : Char → Bool} :
    ∀ (n : Nat) (cs : List Char), (∀ c ∈ cs, st c = st' c ∧ ct c = ct' c) →
      identTokensBy st ct n cs = identTokensBy st' ct' n cs := by
  intro n
  induction n with
  | zero => intro cs _; simp [identTokensBy]
  | succ n ih =>
    intro cs h
    unfold identTokensBy
    split
    · rfl
    · rfl
    · rename_i n' t hn
      obtain rfl : n' = n := by omega
      split
      · rename_i inside rest heq
        have hr : ∀ c ∈ rest, st c = st' c ∧ ct c = ct' c := by
          intro c hc
          have : c ∈ (t.span (· != '»')).2 := by rw [heq]; exact List.mem_cons_of_mem _ hc
          exact h c (List.mem_cons_of_mem _ (mem_span_snd this))
        rw [ih rest hr]
      · exact ih t (fun c hc => h c (List.mem_cons_of_mem _ hc))
    · rename_i n' c t hn
      obtain rfl : n' = n := by omega
      have hc := h c (List.mem_cons_of_mem _ (List.mem_cons_self ..))
      have ht : ∀ x ∈ t, ct x = ct' x := fun x hx =>
        (h x (List.mem_cons_of_mem _ (List.mem_cons_of_mem _ hx))).2
      simp only [hc.1, span_congr t ht]
      split
      · congr 1
        exact ih _ (fun x hx => h x (List.mem_cons_of_mem _ (List.mem_cons_of_mem _ (mem_span_snd hx))))
      · exact ih _ (fun x hx => h x (List.mem_cons_of_mem _ hx))
    · rename_i n' c t hn _ _
      obtain rfl : n' = n := by omega
      have hc := h c (List.mem_cons_self ..)
      have ht : ∀ x ∈ t, ct x = ct' x := fun x hx => (h x (List.mem_cons_of_mem _ hx)).2
      simp only [hc.1, span_congr t ht]
      split
      · congr 1
        exact ih _ (fun x hx => h x (List.mem_cons_of_mem _ (mem_span_snd hx)))
      · exact ih _ (fun x hx => h x (List.mem_cons_of_mem _ hx))

/-- A text all of whose characters are ASCII. -/
def asciiText (s : String) : Bool := s.toList.all (fun c => decide (c.toNat < 128))

theorem asciiText_mem {s : String} (h : asciiText s = true) : ∀ c ∈ s.toList, c.toNat < 128 := by
  intro c hc
  simpa using List.all_eq_true.1 h c hc

/-- **On an ASCII text the guard is the same under every class**: the ASCII guard IS Python's there. -/
theorem textGuardU_ascii (U : UClass) {s : String} (h : asciiText s = true) : textGuardU U s = textGuard s := by
  have hc : ∀ c ∈ s.toList, U.start c = asciiClass.start c ∧ U.cont c = asciiClass.cont c :=
    fun c hc => U.agree_ascii (asciiText_mem h c hc)
  simp only [textGuard, textGuardU, identTokensU, identTokensBy_congr _ _ hc]

/-- **The ASCII guard refines Python's guard** (#22, evidenced): whatever Python's Unicode guard refuses, the ASCII
guard refuses too (a narrower identifier class only cuts tokens finer). The converse fails — `αsorry` is one Python
token and an ASCII `sorry` — which is why the verifier model reads `Semantics.uclass`, not the ASCII guard. -/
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
  /-- ruling #20: the oracle ACCEPTED a candidate that has a BASE, but its result carries no `src`/`proof_off`/
  `refs` (an oracle without them, or a span that does not map): the citation check cannot be made, and the
  verifier answers `unverified` rather than accept (`citation_verdict`). Predicted only of an accepted request. -/
  | noRefs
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
  | .noRefs => { status := "exact", detail := "", axioms := none }

/-- The audit mode a harness answer arises under (`noAxioms` only under the oracle audit). -/
def Harness.auditMode : Harness → AuditMode
  | .noAxioms => .oracle
  | _ => .command

/-- `Harness.verdict` is `classify`'s verdict of the harness answer's oracle result (every answer but `noRefs`,
which arises after `classify`, in the citation step). -/
theorem Harness.verdict_classify (h : Harness) (tv : TimeoutVerdict) (hn : h ≠ .noRefs) :
    classify h.result tv h.auditMode = h.verdict tv := by
  cases h <;> cases tv <;> first | decide | exact absurd rfl hn

/-- No harness answer is `accepted`. -/
theorem Harness.verdict_ne_accepted (h : Harness) (tv : TimeoutVerdict) : h.verdict tv ≠ .accepted := by
  cases h <;> cases tv <;> decide

/-! ## The citation check — ruling #20 (2026-10-24), source level

`rowcheck` elaborates a candidate in the declaration's FULL scope, so a text citing a lemma the model was never
shown is accepted by the kernel. The maintainer's ruling (#20) adds a check to the verifier, at SOURCE level: after
an accepted status, the oracle's reference records (`refs`: one per identifier occurrence, with its offset) that lie
in the candidate's PROOF SPAN — `[proof_off, proof_off + len(sent))` in UTF-8 bytes of `src`, whatever command it
falls in — and that `occurrence_kind` reads as DENOTING (the same span classifier that defines a row's `W`,
`scmd/data/view/source.py:58,201`) must each name a constant of `slot_consts ∪ core ∪ ambient ∪ {target}` (`core`
the arm's whole manifest core), compared by user-facing name parts (`user_parts`); an internal detail (`T._proof_1`)
counts as outside UNLESS it is a slot or core constant (R-LP-3, `Base.presented`). Otherwise the verdict is
`refused_citation`.

The kernel TERM is deliberately not what is checked: on 3,000 sampled release rows 65.6% of GOLD proofs reach, at
kernel level, a premise-role constant outside `W ∪ ambient500` (`simp`/`omega`/`decide` lemmas no text span names),
and the constitution itself does not claim kernel sufficiency for a source-level BASE. The kernel reading is the
report-only measurement `kernelOutside` below, never a claim. -/

/-- One component of a Lean name as the database writes it (`[kind, part]`: `"s"` a string, `"n"` a number). -/
inductive NamePart
  | str (s : String)
  | num (n : Nat)
  deriving DecidableEq, Repr, Inhabited

/-- A name: its components, outermost first. -/
abbrev Name := List NamePart

def NamePart.isNum : NamePart → Bool
  | .num _ => true
  | .str _ => false

/-- src: `scmd/lean/v5e_verify.py:258-265` (`user_parts`; `:502` [wp-o]) — a private name's user-facing components:
`_private.<module>.0.<rest>` ↦ `<rest>` (everything after the first numeric component); any other name as is. -/
def userParts : Name → Name
  | .str "_private" :: rest =>
    match rest.dropWhile (fun p => !p.isNum) with
    | _ :: after => after
    | [] => .str "_private" :: rest
  | ps => ps

/-- `s` is `pre` followed by at least one digit (`match_1`, `proof_12`), digits by Python's `str.isdigit` (`U.isdigit`:
the subscript `₃` is one). src: `scmd/lean/v5e_verify.py:191` [wp-o] (`_num_suffix`) -/
def numSuffix (U : UClass) (s pre : String) : Bool :=
  let cs := s.toList
  let pc := pre.toList
  pc.isPrefixOf cs && !(cs.drop pc.length).isEmpty && (cs.drop pc.length).all U.isdigit

/-- src: `scmd/lean/v5e_verify.py:195` [wp-o] (`is_internal_detail`) — Lean's `Name.isInternalDetail` on a name's USER
parts: no component at all, a numeric component, a component that starts with `_` (`_proof_1`, `_auxLemma`), or a
last component `match_N`/`proof_N`/`eq_N`. Outside BASE unless the example SHOWED it (`refOk`, ruling R-LP-3): the
view serves equation lemmas (`S.eq_3`) as premises. -/
def isInternal (U : UClass) (n : Name) : Bool :=
  let ps := userParts n
  ps.isEmpty || ps.any (fun p => match p with | .str s => s.startsWith "_" | .num _ => true) ||
    (match ps.getLast? with
     | some (.str s) => ["match_", "proof_", "eq_"].any (numSuffix U s)
     | _ => false)

/-- @mirror scmd.data.view.source.DENOTING — the reference kinds that name a constant. -/
def denotingKinds : List String := ["term", "field_notation", "leading_dot", "alias"]

/-- One oracle reference record (`R`/`U`), as the verifier reads it (`proof_citations`, `scmd/lean/v5e_verify.py:277` [wp-o]): the constant's name, the
record's span `[start, stop)` in UTF-8 bytes of the request's `src`, and the kind `occurrence_kind` gives the
occurrence (`none`: it names no constant — a local `fvar`, a definition site, a docstring). -/
structure OracleRef where
  name : Name
  start : Nat
  stop : Nat
  kind : Option String
  deriving DecidableEq, Repr, Inhabited

/-- The oracle's reference answer for one request: the candidate's proof span in `src` (`proof_off` to
`proof_off + len(sent text)`, so the injected statement, a `universe` line and the appended axiom audit never count),
every reference record, and the first SEARCH tactic its `T` records name inside the span (`_search_kind`, `v5e_verify.py:170` [wp-o]), if any. -/
structure RefAnswer where
  proofOff : Nat
  proofEnd : Nat
  refs : List OracleRef
  searchKind : Option String := none
  deriving DecidableEq, Repr, Inhabited

/-- The references the check reads: inside the proof span, denoting. -/
def RefAnswer.proofRefs (a : RefAnswer) : List OracleRef :=
  a.refs.filter (fun r => decide (a.proofOff ≤ r.start) && decide (r.stop ≤ a.proofEnd) &&
    r.kind.any denotingKinds.contains)

/-- `n` is among `ns` by user-facing name parts (`norm_parts(user_parts(.)) in …`; `norm_parts`
`scmd/lean/v5e_verify.py:186` [wp-o]). -/
def memUser (ns : List Name) (n : Name) : Bool := (ns.map userParts).contains (userParts n)

/-- **A reference the check accepts** (`cites_outside_base` negated, `scmd/lean/v5e_verify.py:335` [wp-o]): its name is in the
allowed set by user-facing parts, and — when it is an internal detail (`T._proof_1`, `match_1`, `S.eq_3`) — it is one
the example PRESENTED (`shown`: a slot or a core constant). Ruling R-LP-3 (maintainer, 2026-10-24, "Exempt shown
slots", `Scmd.Pressures.rLP3Cite`): citing a premise the model was shown is never a failure; an internal-detail name
reached only through the target or the ambient list stays outside. -/
def refOk (U : UClass) (shown allowed : List Name) (r : OracleRef) : Bool :=
  memUser allowed r.name && (!isInternal U r.name || memUser shown r.name)

/-- A reference the check refuses (`cites_outside_base`): outside the allowed set, or an internal detail the example
did not present. -/
def outsideRef (U : UClass) (shown allowed : List Name) (r : OracleRef) : Bool := !refOk U shown allowed r

/-- The names a refused candidate cites outside BASE (`Checked.cites_outside` keeps the first few). -/
def citesOutside (U : UClass) (shown allowed : List Name) (a : RefAnswer) : List Name :=
  (a.proofRefs.filter (outsideRef U shown allowed)).map (·.name)

/-- Every denoting reference of the proof is accepted by `refOk`. -/
def refsInside (U : UClass) (shown allowed : List Name) (a : RefAnswer) : Bool := (citesOutside U shown allowed a).isEmpty

/-- **The citation check** (`citation_verdict`, pure, over the OBSERVED references): no search tactic among the
proof's `T` records, and every denoting reference accepted. -/
def citesOk (U : UClass) (shown allowed : List Name) (a : RefAnswer) : Bool :=
  a.searchKind.isNone && refsInside U shown allowed a

/-- `refsInside` holds exactly when every reference the check reads is accepted. -/
theorem refsInside_iff (U : UClass) (shown allowed : List Name) (a : RefAnswer) :
    refsInside U shown allowed a = true ↔ ∀ r ∈ a.proofRefs, refOk U shown allowed r = true := by
  unfold refsInside citesOutside
  constructor
  · intro h r hr
    cases ho : refOk U shown allowed r with
    | true => rfl
    | false =>
      have hr' : outsideRef U shown allowed r = true := by simp [outsideRef, ho]
      have : r.name ∈ (a.proofRefs.filter (outsideRef U shown allowed)).map (·.name) :=
        List.mem_map.2 ⟨r, List.mem_filter.2 ⟨hr, hr'⟩, rfl⟩
      rw [List.isEmpty_iff] at h
      rw [h] at this
      cases this
  · intro h
    rw [List.isEmpty_iff, List.map_eq_nil_iff, List.filter_eq_nil_iff]
    intro r hr
    simp [outsideRef, h r hr]

/-- `refOk` unfolded: allowed, and not an internal detail unless shown. -/
theorem refOk_iff (U : UClass) (shown allowed : List Name) (r : OracleRef) :
    refOk U shown allowed r = true ↔
      memUser allowed r.name = true ∧ (isInternal U r.name = false ∨ memUser shown r.name = true) := by
  cases h1 : memUser allowed r.name <;> cases h2 : isInternal U r.name <;> cases h3 : memUser shown r.name <;>
    simp [refOk, h1, h2, h3]

/-- `citesOk` is "no search tactic, and every reference accepted". -/
theorem citesOk_iff (U : UClass) (shown allowed : List Name) (a : RefAnswer) :
    citesOk U shown allowed a = true ↔ a.searchKind = none ∧ ∀ r ∈ a.proofRefs, refOk U shown allowed r = true := by
  rw [← refsInside_iff]
  simp [citesOk, Option.isNone_iff_eq_none]

/-- A proof with no denoting reference and no search tactic passes the check, whatever BASE holds. -/
theorem citesOk_nil (U : UClass) (shown allowed : List Name) (off e : Nat) :
    citesOk U shown allowed { proofOff := off, proofEnd := e, refs := [] } = true := by
  simp [citesOk, refsInside, citesOutside, RefAnswer.proofRefs]

/-- An unpresented lemma is refused: a denoting proof reference whose name is not allowed fails the check. -/
theorem citesOk_refuses (U : UClass) (shown allowed : List Name) (a : RefAnswer) (r : OracleRef) (hr : r ∈ a.proofRefs)
    (hout : memUser allowed r.name = false) : citesOk U shown allowed a = false := by
  cases h : citesOk U shown allowed a with
  | false => rfl
  | true =>
    have := ((refOk_iff _ _ _ _).1 ((((citesOk_iff U shown allowed a).1 h).2 r hr))).1
    rw [hout] at this
    cases this

/-- An internal-detail name the example did NOT present is refused, even if the allowed set holds it (the target's or
an ambient constant's auxiliary). -/
theorem citesOk_refuses_unshown_internal (U : UClass) (shown allowed : List Name) (a : RefAnswer) (r : OracleRef)
    (hr : r ∈ a.proofRefs) (hi : isInternal U r.name = true) (hs : memUser shown r.name = false) :
    citesOk U shown allowed a = false := by
  cases h : citesOk U shown allowed a with
  | false => rfl
  | true =>
    have := ((refOk_iff _ _ _ _).1 ((((citesOk_iff U shown allowed a).1 h).2 r hr))).2
    rw [hi, hs] at this
    simp at this

/-- **R-LP-3: citing what was shown is never a failure.** With the shown names among the allowed ones, a proof
with no search tactic whose every denoting reference names a SHOWN constant passes, internal details (`S.eq_3`)
included. -/
theorem citesOk_of_shown (U : UClass) (shown allowed : List Name) (hsub : ∀ n, memUser shown n = true → memUser allowed n = true)
    (a : RefAnswer) (hk : a.searchKind = none) (h : ∀ r ∈ a.proofRefs, memUser shown r.name = true) :
    citesOk U shown allowed a = true :=
  (citesOk_iff _ _ _ _).2 ⟨hk, fun r hr => (refOk_iff _ _ _ _).2 ⟨hsub _ (h r hr), .inr (h r hr)⟩⟩

/-- A search tactic among the proof's `T` records is refused, whatever it cites. -/
theorem citesOk_search (U : UClass) (shown allowed : List Name) (a : RefAnswer) (k : String) (hk : a.searchKind = some k) :
    citesOk U shown allowed a = false := by
  simp [citesOk, hk]

/-- The BASE a candidate was drawn under (`v5e_verify.Base`, built by `v5e_cli.BaseResolver`): the draw record's
`slot_consts` (pointer `V_out + j`'s constant), the job manifest's `core` (the arm's whole core), the release's
ambient constants, and the digest the verdict is keyed by. src: `scmd/lean/v5e_verify.py:225` [wp-o] (`Base`,
`Base.build` :240, `base_digest` :215), `scmd/eval/v5e_draw.py:483` [wp-o] (`base_fields`; `tree_record` :508 writes
the same `base`), `scmd/eval/v5e_cli.py:772` [wp-o] (`BaseResolver`). -/
structure Base where
  /-- `base_digest(c, slots, core)`: the verdict key's third part (the External's sha256, a parameter). -/
  digest : String := ""
  slots : List Nat := []
  /-- the arm's WHOLE core (the job manifest's `core`), not only the rows a draw uses -/
  core : List Nat := []
  /-- the release's ambient constants (`ambient.jsonl`'s ids; v6a's 500) — not in the digest: a verdict file is
  already pinned to its release -/
  ambient : List Nat := []
  deriving DecidableEq, Repr, Inhabited

/-- @mirror scmd.lean.v5e_verify.SEARCH_TACTIC_TOKENS (`v5e_verify.py:165` [wp-o]) — the search tactics the verifier refuses by token before Lean
(ruling #20): a candidate that ASKS Lean for a proof is not one. -/
def searchTactics : List String :=
  ["exact?", "apply?", "rw?", "simp?", "simp?!", "simp_all?", "simp_all?!", "dsimp?", "dsimp?!",
   "simpa?", "simpa?!", "aesop?", "hint", "says", "rw_search", "observe?", "library_search"]

/-- `_IDENT`'s matches with their neighbours, under start/continuation classes `st`/`ct`: the match as written (a
guillemet run with its `«»`), the character before it and the character after it. Fuel is the input length. -/
def identToksBy (st ct : Char → Bool) : Nat → Option Char → List Char → List (String × Option Char × Option Char)
  | 0, _, _ => []
  | _, _, [] => []
  | n + 1, prev, '«' :: t =>
    match t.span (· != '»') with
    | (inside, '»' :: rest) =>
      ("«" ++ String.ofList inside ++ "»", prev, rest.head?) :: identToksBy st ct n (some '»') rest
    | _ => identToksBy st ct n (some '«') t
  | n + 1, prev, '#' :: c :: t =>
    if st c then
      let (body, rest) := t.span ct
      (String.ofList ('#' :: c :: body), prev, rest.head?) :: identToksBy st ct n ((c :: body).getLast?) rest
    else identToksBy st ct n (some '#') (c :: t)
  | n + 1, prev, c :: t =>
    if st c then
      let (body, rest) := t.span ct
      (String.ofList (c :: body), prev, rest.head?) :: identToksBy st ct n ((c :: body).getLast?) rest
    else identToksBy st ct n (some c) t

/-- `identToksBy` depends on the classes only at the text's characters. -/
theorem identToksBy_congr {st ct st' ct' : Char → Bool} :
    ∀ (n : Nat) (prev : Option Char) (cs : List Char), (∀ c ∈ cs, st c = st' c ∧ ct c = ct' c) →
      identToksBy st ct n prev cs = identToksBy st' ct' n prev cs := by
  intro n
  induction n with
  | zero => intro _ cs _; simp [identToksBy]
  | succ n ih =>
    intro prev cs h
    unfold identToksBy
    split
    · rfl
    · rfl
    · rename_i n' t hn
      obtain rfl : n' = n := by omega
      split
      · rename_i inside rest heq
        have hr : ∀ c ∈ rest, st c = st' c ∧ ct c = ct' c := by
          intro c hc
          have : c ∈ (t.span (· != '»')).2 := by rw [heq]; exact List.mem_cons_of_mem _ hc
          exact h c (List.mem_cons_of_mem _ (mem_span_snd this))
        rw [ih _ rest hr]
      · exact ih _ t (fun c hc => h c (List.mem_cons_of_mem _ hc))
    · rename_i n' c t hn
      obtain rfl : n' = n := by omega
      have hc := h c (List.mem_cons_of_mem _ (List.mem_cons_self ..))
      have ht : ∀ x ∈ t, ct x = ct' x := fun x hx =>
        (h x (List.mem_cons_of_mem _ (List.mem_cons_of_mem _ hx))).2
      rw [hc.1, span_congr t ht]
      split
      · rcases hsp : List.span ct' t with ⟨body, rest⟩
        have hr : ∀ x ∈ rest, st x = st' x ∧ ct x = ct' x := fun x hx =>
          h x (List.mem_cons_of_mem _ (List.mem_cons_of_mem _ (mem_span_snd (p := ct') (by rw [hsp]; exact hx))))
        simp only [ih _ rest hr]
      · exact ih _ _ (fun x hx => h x (List.mem_cons_of_mem _ hx))
    · rename_i n' c t _ _ hn
      obtain rfl : n' = n := by omega
      have hc := h c (List.mem_cons_self ..)
      have ht : ∀ x ∈ t, ct x = ct' x := fun x hx => (h x (List.mem_cons_of_mem _ hx)).2
      rw [hc.1, span_congr t ht]
      split
      · rcases hsp : List.span ct' t with ⟨body, rest⟩
        have hr : ∀ x ∈ rest, st x = st' x ∧ ct x = ct' x := fun x hx =>
          h x (List.mem_cons_of_mem _ (mem_span_snd (p := ct') (by rw [hsp]; exact hx)))
        simp only [ih _ rest hr]
      · exact ih _ _ (fun x hx => h x (List.mem_cons_of_mem _ hx))

/-- `_IDENT`'s matches with neighbours under the classes `U`, and under the ASCII class. -/
def identToksU (U : UClass) : Nat → Option Char → List Char → List (String × Option Char × Option Char) :=
  identToksBy U.start U.cont

def identToks : Nat → Option Char → List Char → List (String × Option Char × Option Char) := identToksU asciiClass

/-- src: `scmd/lean/v5e_verify.py:174` [wp-o] (`search_token`) — the first search-tactic token of a
text under the classes `U`, or `none`. A token that is a piece of a dotted name (`h.hint`, `hint.foo`) is not a
tactic and is skipped. -/
def searchTacticU (U : UClass) (proof : String) : Option String :=
  let cs := proof.toList
  ((identToksU U (cs.length + 1) none cs).find? (fun (t, b, a) =>
    b != some '.' && a != some '.' && searchTactics.contains t)).map (·.1)

/-- The search scan under the ASCII class (what the kernel evaluates). -/
def searchTactic (proof : String) : Option String := searchTacticU asciiClass proof

/-- **On an ASCII text the search scan is the same under every class.** Off ASCII it is not: Python reads `hαhint`
as one token (no search tactic) where the ASCII scan finds `hint` — so the model reads `Semantics.uclass`. -/
theorem searchTacticU_ascii (U : UClass) {s : String} (h : asciiText s = true) : searchTacticU U s = searchTactic s := by
  have hc : ∀ c ∈ s.toList, U.start c = asciiClass.start c ∧ U.cont c = asciiClass.cont c :=
    fun c hc => U.agree_ascii (asciiText_mem h c hc)
  simp only [searchTactic, searchTacticU, identToksU, identToksBy_congr _ _ _ hc]

theorem searchTactic_exact : searchTactic "by exact?" = some "exact?" := by decide
theorem searchTactic_simp_all : searchTactic "by simp_all? [x]" = some "simp_all?" := by decide
theorem searchTactic_field : searchTactic "exact h.hint" = none := by decide
theorem searchTactic_clean : searchTactic "by exact Nat.le_refl _" = none := by decide

/-- The examples hold under Python's classes too (each text is ASCII). -/
theorem searchTacticU_examples (U : UClass) :
    searchTacticU U "by exact?" = some "exact?" ∧ searchTacticU U "exact h.hint" = none := by
  rw [searchTacticU_ascii U (by decide), searchTacticU_ascii U (by decide)]
  decide

theorem textGuardU_examples (U : UClass) :
    textGuardU U "by sorry" = some "sorry" ∧ textGuardU U "by simp [Nat.add_comm]" = none := by
  rw [textGuardU_ascii U (by decide), textGuardU_ascii U (by decide)]
  decide

/-- What the citation check read off one ACCEPTED oracle result (`proof_citations`): the names outside BASE and the
first search tactic; `none` when the result carries no references to read. src: `scmd/lean/v5e_verify.py:263,277`
[wp-o] (`Citations`, `proof_citations`). -/
structure CitationRead where
  outside : List Name
  search : Option String
  deriving DecidableEq, Repr, Inhabited

/-- src: `scmd/lean/v5e_verify.py:349` [wp-o] (`citation_verdict`) — no references: `unverified`; a search tactic or a
name outside BASE: `refused_citation`; else `accepted`. -/
def citationVerdict : Option CitationRead → Verdict
  | none => .unverified
  | some c => if c.search.isSome || !c.outside.isEmpty then .refusedCitation else .accepted

/-- The verdict the verifier writes for one oracle result under one BASE (`verify`'s per-base step): `classify`,
then — for a candidate with a BASE that `classify` accepted — the citation check. -/
def classifyBased (r : OracleResult) (tv : TimeoutVerdict) (am : AuditMode) (based : Bool)
    (cr : Option CitationRead) : Verdict :=
  let v := classify r tv am
  if based && v == .accepted then citationVerdict cr else v

/-- `citesOk` read off a reference answer is `citationVerdict`'s acceptance. -/
def RefAnswer.read (U : UClass) (shown allowed : List Name) (a : RefAnswer) : CitationRead :=
  { outside := citesOutside U shown allowed a, search := a.searchKind }

theorem citationVerdict_read (U : UClass) (shown allowed : List Name) (a : RefAnswer) :
    (citationVerdict (some (a.read U shown allowed)) == .accepted) = citesOk U shown allowed a := by
  unfold citationVerdict RefAnswer.read citesOk refsInside
  cases a.searchKind <;> cases citesOutside U shown allowed a <;> rfl

/-- A based candidate is credited only through the citation check. -/
theorem classifyBased_accepted (r : OracleResult) (tv : TimeoutVerdict) (am : AuditMode) (cr : Option CitationRead)
    (h : classifyBased r tv am true cr = .accepted) : classify r tv am = .accepted ∧ citationVerdict cr = .accepted := by
  unfold classifyBased at h
  cases hc : classify r tv am <;> simp_all

/-- …and `classifyBased`'s, for a BASED candidate whose result carries no references: every harness answer. -/
theorem Harness.verdict_classifyBased (h : Harness) (tv : TimeoutVerdict) :
    classifyBased h.result tv h.auditMode true none = h.verdict tv := by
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
  /-- ruling #20: the BASE the candidate was drawn under; `none` — a candidate given without one — is checked
  exactly as before the ruling (no citation check, a verdict line of the old shape). -/
  base : Option Base := none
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
def preLean (U : UClass) (i : Input) : Option Verdict :=
  match i.proof with
  | none => some .decodeError
  | some c =>
    if tooHeavy i.heavyCapGB i.target.module then some .moduleTooHeavy
    else if c.guard && c.dense == .reject && (textGuardU U c.text).isSome then some .refusedText
    -- ruling #20: a search-tactic token refuses a BASED candidate before Lean (the text as drawn is the one sent)
    else if i.base.isSome && c.dense == .reject && (searchTacticU U c.text).isSome then some .refusedCitation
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
  /-- The release's name of a database constant id (its `[kind, part]` components), `none` for an id it does not
  hold. The citation check compares the oracle's reference names against the names of BASE's ids. -/
  nameOf : Nat → Option Name := fun _ => none
  /-- The oracle's reference records for a SENT text in the target's declaration scope (`refs`, with the proof's
  offset): the External's own answer, as `elabText` is. -/
  refsOf : Target → String → RefAnswer := fun _ _ => { proofOff := 0, proofEnd := 0, refs := [] }
  /-- Python's `re.UNICODE` `\w`/`\d` (`_IDENT`'s classes, read by `text_guard` and `search_token`): the External's
  own Unicode database, a parameter as `invert` is, exact on ASCII (`UClass.ascii`). The model guards and scans with
  it, so it never refuses for a character class what the verifier accepts. -/
  uclass : UClass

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

/-- The names the citation check allows a request (ruling #20): BASE's slot and core constants and the target, by the
release's names, and the ambient names. -/
def allowedNames {T : TT} (W : Semantics T) (b : Base) (t : Target) : List Name :=
  (t.constId :: b.slots ++ b.core ++ b.ambient).filterMap W.nameOf

/-- The names the example PRESENTED (`Base.presented`): BASE's slot and core constants, by the release's names. An
internal-detail name among them is not refused (R-LP-3). -/
def shownNames {T : TT} (W : Semantics T) (b : Base) : List Name := (b.slots ++ b.core).filterMap W.nameOf

/-- What was shown is allowed. -/
theorem shown_allowed {T : TT} (W : Semantics T) (b : Base) (t : Target) (n : Name)
    (h : memUser (shownNames W b) n = true) : memUser (allowedNames W b t) n = true := by
  unfold memUser at *
  rw [List.contains_iff_mem, List.mem_map] at *
  obtain ⟨m, hm, he⟩ := h
  refine ⟨m, ?_, he⟩
  unfold shownNames at hm
  unfold allowedNames
  obtain ⟨k, hk, hk'⟩ := List.mem_filterMap.1 hm
  exact List.mem_filterMap.2 ⟨k, List.mem_cons_of_mem _ (List.mem_append_left _ hk), hk'⟩

/-- The citation check on a request's candidate: none without a BASE (checked as before the ruling); with one, the
oracle's references of the SENT text pass `citesOk` against the BASE's allowed names. -/
def CitesOk {T : TT} (W : Semantics T) (i : Input) (c : Candidate) : Bool :=
  match i.base with
  | none => true
  | some b => citesOk W.uclass (shownNames W b) (allowedNames W b i.target) (W.refsOf i.target (c.sent W i.target))

/-- The search-token refusal on the SENT text (`search_token`, before Lean, for a BASED candidate). -/
def SearchRefused {T : TT} (W : Semantics T) (i : Input) (c : Candidate) : Bool :=
  i.base.isSome && (searchTacticU W.uclass (c.sent W i.target)).isSome

/-- The candidate proves its target: the guard (when on) passes the SENT text, and the sent text elaborates. -/
def Proves {T : TT} (W : Semantics T) (t : Target) (c : Candidate) : Prop :=
  (c.guard = true → textGuardU W.uclass (c.sent W t) = none) ∧ Elaborates W t c

/-- No pre-Lean verdict is `accepted`. -/
theorem preLean_ne_accepted (U : UClass) (i : Input) : preLean U i ≠ some .accepted := by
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
candidate (`W.harness`, `Harness.verdict`); else, when the sent text elaborates, `accepted` exactly when the
citation check passes (`CitesOk`, ruling #20) and `refused_citation` otherwise; `rejected` when it does not
elaborate. Noncomputable: it decides `Elaborates` classically. `semVerdictExact` predicts the guard's tag itself. -/
noncomputable def semVerdict {T : TT} (W : Semantics T) (i : Input) : Verdict :=
  match preLean W.uclass i with
  | some v => v
  | none =>
    match i.proof with
    | some p =>
      if p.guard = true ∧ (textGuardU W.uclass (p.sent W i.target)).isSome = true then .rejected
      else if SearchRefused W i p = true then .refusedCitation
      else match W.harness i with
        | some h => h.verdict i.timeoutVerdict
        | none =>
          if Elaborates W i.target p then (if CitesOk W i p then .accepted else .refusedCitation)
          else .rejected
    | none => .decodeError

open Classical in
/-- The verdict tag itself: after `preLean`, the guard on the SENT text (`v5e_verify.py:524-528`), then the
harness, then elaboration, then the citation check. -/
noncomputable def semVerdictExact {T : TT} (W : Semantics T) (i : Input) : Verdict :=
  match preLean W.uclass i with
  | some v => v
  | none =>
    match i.proof with
    | some c =>
      if c.guard = true ∧ (textGuardU W.uclass (c.sent W i.target)).isSome = true then .refusedText
      else if SearchRefused W i c = true then .refusedCitation
      else match W.harness i with
        | some h => h.verdict i.timeoutVerdict
        | none =>
          if Elaborates W i.target c then (if CitesOk W i c then .accepted else .refusedCitation)
          else .rejected
    | none => .decodeError

/-- `semVerdict` and the exact verdict agree on credit (they differ at most by `rejected` vs `refused_text`). -/
theorem semVerdict_credited {T : TT} (W : Semantics T) (i : Input) :
    (semVerdict W i).credited = (semVerdictExact W i).credited := by
  unfold semVerdict semVerdictExact
  cases preLean W.uclass i with
  | some v => rfl
  | none =>
    simp only
    cases i.proof with
    | none => rfl
    | some c =>
      simp only
      by_cases hg : c.guard = true ∧ (textGuardU W.uclass (c.sent W i.target)).isSome = true
      · simp only [hg, and_self, ↓reduceIte]; decide
      · simp only [hg, ↓reduceIte]

/-- `semVerdict` and the exact verdict agree on `unverified`. -/
theorem semVerdict_unverified {T : TT} (W : Semantics T) (i : Input) :
    (semVerdict W i == .unverified) = (semVerdictExact W i == .unverified) := by
  unfold semVerdict semVerdictExact
  cases preLean W.uclass i with
  | some v => rfl
  | none =>
    simp only
    cases i.proof with
    | none => rfl
    | some c =>
      simp only
      by_cases hg : c.guard = true ∧ (textGuardU W.uclass (c.sent W i.target)).isSome = true
      · simp only [hg, and_self, ↓reduceIte]; decide
      · simp only [hg, ↓reduceIte]

/-- An `accepted` semantic verdict: the request went to Lean (no pre-Lean verdict), the harness judged it, and the
candidate proves its target. -/
theorem semVerdict_accepted {T : TT} {W : Semantics T} {i : Input} (h : semVerdict W i = .accepted) :
    ∃ p, i.proof = some p ∧ preLean W.uclass i = none ∧ W.harness i = none ∧ Proves W i.target p ∧
      SearchRefused W i p = false ∧ CitesOk W i p = true := by
  unfold semVerdict at h
  cases hpre : preLean W.uclass i with
  | some v =>
    simp only [hpre] at h
    subst h
    exact absurd hpre (preLean_ne_accepted W.uclass i)
  | none =>
    simp only [hpre] at h
    cases hpf : i.proof with
    | none => simp [hpf] at h
    | some p =>
      simp only [hpf] at h
      by_cases hg : p.guard = true ∧ (textGuardU W.uclass (p.sent W i.target)).isSome = true
      · simp [hg] at h
      · simp only [hg, ↓reduceIte] at h
        cases hs : SearchRefused W i p with
        | true => simp [hs] at h
        | false =>
          simp only [hs, Bool.false_eq_true, ↓reduceIte] at h
          cases hh : W.harness i with
          | some hv =>
            simp only [hh] at h
            exact absurd h (Harness.verdict_ne_accepted hv _)
          | none =>
            simp only [hh] at h
            by_cases he : Elaborates W i.target p
            · cases hc : CitesOk W i p with
              | false => simp [he, hc] at h
              | true =>
                refine ⟨p, rfl, rfl, rfl, ⟨fun hgd => ?_, he⟩, hs, hc⟩
                cases hx : textGuardU W.uclass (p.sent W i.target) with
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

/-- **Accepted is sound under the link**: the text passed the guards, proves its target, and every denoting
reference of its proof names a constant of its BASE, the ambient or the target (ruling #20). -/
theorem accepted_sound {T : TT} {W : Semantics T} {E : Core.External surface} {R : E.State → Unit → Prop}
    (hL : VerifyLink W E R) {s s' : E.State} (hR : R s ()) {i : Input} (hD : domain i = true)
    (hstep : E.step s i .accepted s') :
    ∃ p, i.proof = some p ∧ preLean W.uclass i = none ∧ Proves W i.target p ∧ CitesOk W i p = true := by
  have ⟨hn, _⟩ := hL s () i .accepted s' hD hR hstep
  have hp : semVerdict W i = .accepted := by
    have h' := near_accepted_iff (i := i) (p := semVerdict W i) (o := .accepted) hn
    revert h'; cases semVerdict W i <;> decide
  obtain ⟨p, h1, h2, _, h4, _, h5⟩ := semVerdict_accepted hp
  exact ⟨p, h1, h2, h4, h5⟩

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

/-- **Base-bounded, at source level** (ruling #20, 2026-10-24, with R-LP-3's shown-slot exemption; restated from the
round-6 kernel-level reading, which is now `KernelBaseBoundedReading`, report-only). An `accepted` verdict of the model
is a candidate whose proof CITES only what the request presented: no search tactic (by token, under the External's
own classes, and among the oracle's `T` records), and every DENOTING reference the oracle records in the proof span
(`[proof_off, proof_off + len(sent))` in UTF-8 bytes of `src`) names, by user-facing parts, a constant of BASE
(`slot_consts ∪ core`), the target or the ambient — and, when it is an internal detail, one the example SHOWED (a slot
or core constant, `shownNames`; R-LP-3). Proved of the model (`baseBounded`), and transferred to every real `accepted`
under `VerifyLink` (`accepted_base_bounded`). -/
def BaseBoundedClaim {T : TT} (W : Semantics T) : Prop :=
  ∀ i b, i.base = some b → semVerdict W i = .accepted → ∃ p, i.proof = some p ∧
    searchTacticU W.uclass (p.sent W i.target) = none ∧ (W.refsOf i.target (p.sent W i.target)).searchKind = none ∧
    ∀ r ∈ (W.refsOf i.target (p.sent W i.target)).proofRefs,
      memUser (allowedNames W b i.target) r.name = true ∧
        (isInternal W.uclass r.name = false ∨ memUser (shownNames W b) r.name = true)

/-- What the citation check gives a based candidate it passes. -/
theorem citesOk_based {T : TT} {W : Semantics T} {i : Input} {b : Base} (hb : i.base = some b) {p : Candidate}
    (hs : SearchRefused W i p = false) (hc : CitesOk W i p = true) :
    searchTacticU W.uclass (p.sent W i.target) = none ∧ (W.refsOf i.target (p.sent W i.target)).searchKind = none ∧
    ∀ r ∈ (W.refsOf i.target (p.sent W i.target)).proofRefs,
      memUser (allowedNames W b i.target) r.name = true ∧
        (isInternal W.uclass r.name = false ∨ memUser (shownNames W b) r.name = true) := by
  simp only [CitesOk, hb] at hc
  have hs' : (searchTacticU W.uclass (p.sent W i.target)).isSome = false := by
    simpa [SearchRefused, hb] using hs
  have ⟨h1, h2⟩ := (citesOk_iff _ _ _ _).1 hc
  have h0 : searchTacticU W.uclass (p.sent W i.target) = none := by
    cases hst : searchTacticU W.uclass (p.sent W i.target) with
    | none => rfl
    | some _ => rw [hst] at hs'; cases hs'
  exact ⟨h0, h1, fun r hr => (refOk_iff _ _ _ _).1 (h2 r hr)⟩

/-- **`BaseBoundedClaim` holds of the model**: `accepted` requires the citation check. -/
theorem baseBounded {T : TT} (W : Semantics T) : BaseBoundedClaim W := by
  intro i b hb h
  obtain ⟨p, hp, _, _, _, hs, hc⟩ := semVerdict_accepted h
  exact ⟨p, hp, citesOk_based hb hs hc⟩

/-- **A real `accepted` of a based candidate cites only BASE, the target and the ambient**, under the verifier link
(an internal detail only if shown): what the real verifier accepts passed the source-level citation check on the
oracle's references. -/
theorem accepted_base_bounded {T : TT} {W : Semantics T} {E : Core.External surface} {R : E.State → Unit → Prop}
    (hL : VerifyLink W E R) {s s' : E.State} (hR : R s ()) {i : Input} (hD : domain i = true) {b : Base}
    (hb : i.base = some b) (hstep : E.step s i .accepted s') :
    ∃ p, i.proof = some p ∧ Proves W i.target p ∧
      ∀ r ∈ (W.refsOf i.target (p.sent W i.target)).proofRefs,
        memUser (allowedNames W b i.target) r.name = true ∧
          (isInternal W.uclass r.name = false ∨ memUser (shownNames W b) r.name = true) := by
  have ⟨hn, _⟩ := hL s () i .accepted s' hD hR hstep
  have hp : semVerdict W i = .accepted := by
    have h' := near_accepted_iff (i := i) (p := semVerdict W i) (o := .accepted) hn
    revert h'; cases semVerdict W i <;> decide
  obtain ⟨p, hpf, _, _, hpr, hs, hc⟩ := semVerdict_accepted hp
  exact ⟨p, hpf, hpr, (citesOk_based hb hs hc).2.2⟩

/-- A based candidate citing an unpresented lemma in a denoting position is never accepted by the model. -/
theorem unpresented_not_accepted {T : TT} (W : Semantics T) (i : Input) {b : Base} (hb : i.base = some b)
    (p : Candidate) (hp : i.proof = some p)
    (r : OracleRef) (hr : r ∈ (W.refsOf i.target (p.sent W i.target)).proofRefs)
    (hout : memUser (allowedNames W b i.target) r.name = false) :
    semVerdict W i ≠ .accepted := by
  intro h
  obtain ⟨p', hp', _, _, hall⟩ := baseBounded W i b hb h
  rw [hp] at hp'
  cases hp'
  have := (hall r hr).1
  rw [hout] at this
  cases this

/-- A based candidate citing an internal detail the example did NOT show (the target's `_proof_1`, an ambient
constant's `eq_2`) is never accepted by the model. -/
theorem unshown_internal_not_accepted {T : TT} (W : Semantics T) (i : Input) {b : Base} (hb : i.base = some b)
    (p : Candidate) (hp : i.proof = some p)
    (r : OracleRef) (hr : r ∈ (W.refsOf i.target (p.sent W i.target)).proofRefs)
    (hi : isInternal W.uclass r.name = true) (hs : memUser (shownNames W b) r.name = false) :
    semVerdict W i ≠ .accepted := by
  intro h
  obtain ⟨p', hp', _, _, hall⟩ := baseBounded W i b hb h
  rw [hp] at hp'
  cases hp'
  rcases (hall r hr).2 with h1 | h1
  · rw [hi] at h1; cases h1
  · rw [hs] at h1; cases h1

/-- **R-LP-3 in the model**: the citation check never refuses a based candidate for citing what it was shown — with
no search tactic, a proof whose every denoting reference names a slot or core constant passes `CitesOk`, internal
details (`S.eq_3`) included. -/
theorem citesOk_shown {T : TT} (W : Semantics T) (i : Input) {b : Base} (hb : i.base = some b) (p : Candidate)
    (hk : (W.refsOf i.target (p.sent W i.target)).searchKind = none)
    (h : ∀ r ∈ (W.refsOf i.target (p.sent W i.target)).proofRefs, memUser (shownNames W b) r.name = true) :
    CitesOk W i p = true := by
  simp only [CitesOk, hb]
  exact citesOk_of_shown _ _ _ (shown_allowed W b i.target) _ hk h

/-- A based candidate naming a search tactic is never accepted by the model. -/
theorem search_not_accepted {T : TT} (W : Semantics T) (i : Input) {b : Base} (hb : i.base = some b)
    (p : Candidate) (hp : i.proof = some p) (t : String)
    (ht : searchTacticU W.uclass (p.sent W i.target) = some t) :
    semVerdict W i ≠ .accepted := by
  intro h
  obtain ⟨p', hp', hs, _⟩ := baseBounded W i b hb h
  rw [hp] at hp'
  cases hp'
  rw [ht] at hs
  cases hs

/-! ### The kernel-level reading — a REPORT-ONLY measurement, never a claim

What the round-6 `BaseBoundedClaim` stated: every constant the elaborated TERM reaches is in BASE or the ambient.
Nothing establishes it, and it is not the accept rule (65.6% of gold proofs fail it on a 3,000-row sample: the
`simp`/`omega`/`decide` lemmas no text span names). It is a MEASUREMENT: the fraction of accepted candidates whose
kernel term references (`term_refs`, an opt-in oracle field — a follow-up in scmd-bench `v6/wp-d`'s
`ScmdOracle/RowCheck.lean`, beside `audit`) leave `BASE ∪ ambient ∪ {target}`. It is reported, never gated, and
`Sufficient` is not claimed of an accepted candidate. -/

/-- The kernel reading as a proposition, named so it is never mistaken for an obligation: NOT a claim, NOT in any
claim list. -/
def KernelBaseBoundedReading {T : TT} (W : Semantics T) (refs : T.Expr → List T.Const)
    (base : Target → List T.Const) (ambient : T.Const → Prop) : Prop :=
  ∀ t p, Proves W t p → ∃ π, W.elabText (W.envOf t) (p.sent W t) = some π ∧ ∀ c ∈ refs π, c ∈ base t ∨ ambient c

/-- One accepted candidate's kernel reading: its allowed names and the names its kernel term reaches. -/
structure KernelRefsRow where
  allowed : List Name
  termRefs : List Name
  deriving DecidableEq, Repr, Inhabited

/-- The candidate's kernel term reaches a name outside its allowed set. -/
def KernelRefsRow.outside (x : KernelRefsRow) : Bool :=
  x.termRefs.any (fun n => !(x.allowed.map userParts).contains (userParts n))

/-- **`eval.s50_kernel_cites_outside` (report-only)**: of the accepted candidates measured, how many reach a kernel
constant outside their allowed set: `(n, outside)`. -/
def kernelOutside (xs : List KernelRefsRow) : Nat × Nat := (xs.length, xs.countP KernelRefsRow.outside)

/-- @mirror (report-only) the measurement's row key; its verdict is always `report-only`. -/
def kernelOutsideKey : String := "eval.s50_kernel_cites_outside_frac"

theorem kernelOutside_le (xs : List KernelRefsRow) : (kernelOutside xs).2 ≤ (kernelOutside xs).1 :=
  List.countP_le_length

/-- Evidenced (#21, `Scmd.Evidence.DiffDense`, 30,000 candidates through the real `invert_candidates`; on the
evidence register, not an open claim): the dense inversion neither creates nor removes a forbidden token, so the
guard reads the same verdict on the drawn and the sent text. Stated of the ASCII guard (`textGuard`), the one the
replay evaluates; why the substitution (an ASCII start character then subscript digits, continuation characters of
every class) changes no token boundary under Python's classes either is `Scmd.Evidence.DiffDense`'s header, argued
rather than proved. -/
def DenseGuardInvariantClaim {T : TT} (W : Semantics T) : Prop :=
  ∀ t s, (textGuard (W.invert t s)).isSome = (textGuard s).isSome

/-- **The gold control's theorem.** A row the constitution certifies has a gold term the verifier must accept, when
the declaration's environment holds the release's, the stored type is the row's statement, the gold text (sent as
drawn, guard on) passes the guard and elaborates to the gold term, and the gold term reaches only standard
axioms. -/
theorem gold_proves {T : TT} (W : Semantics T) (E : T.Env) (D : Database T.Const)
    (stmt gold : Row T.Const → T.Expr) (r : Row T.Const) (hc : Certified T E D stmt gold r)
    (t : Target) (goldText : String) (hE : T.refines E (W.envOf t)) (hs : W.stmtOf t = stmt r)
    (hg : textGuardU W.uclass goldText = none)
    (he : W.elabText (W.envOf t) goldText = some (gold r))
    (hax : ∀ a ∈ W.axiomsOf (W.envOf t) (gold r), a ∈ standardAxioms) :
    Proves W t { text := goldText } := by
  refine ⟨fun _ => hg, gold r, he, ?_, hax⟩
  rw [hs]
  exact T.mono hE (T.mono (T.axiomatize_refines E _) hc.kernel)

/-- A pre-Lean refusal under `reject` is the guard's verdict on the drawn text. -/
theorem preLean_refusedText (U : UClass) {i : Input} {c : Candidate} (hp : i.proof = some c)
    (hc : c.dense = .reject) (hg : c.guard = true) (hh : tooHeavy i.heavyCapGB i.target.module = false)
    (ht : (textGuardU U c.text).isSome = true) : preLean U i = some .refusedText := by
  simp [preLean, hp, hc, hg, hh, ht]

/-- Under `--no-guard` nothing is refused for its text before Lean. -/
theorem preLean_noGuard (U : UClass) {i : Input} {c : Candidate} (hp : i.proof = some c) (hg : c.guard = false) :
    preLean U i ≠ some .refusedText := by
  simp only [preLean, hp, hg, Bool.false_and]
  split <;> simp

end Scmd.Verify
