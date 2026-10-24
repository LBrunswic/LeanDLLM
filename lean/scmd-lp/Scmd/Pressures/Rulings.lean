import Core.Core
import Core.Instances
import Scmd.Corpus.Parity
/-!
# Pressures.Rulings — the maintainer's log on `Core.Human.surface`, and what every pressure's source names

Principle 5 (`lean/LeanPrince2/doc/doc.md`): a requirement is an observable FROM THE HUMAN that becomes a pressure on
the internal model. So a `Core.Pressure`'s `source` names an observation of the human surface, and this file is that
surface's log.

* **Rulings** (`humanTable`): the maintainer's spontaneous words, each a `listen` observation (never predicted, the
  ground truth: `Core.Human.model`). Each carries its date and where the words are recorded (file, lines, and the
  file's sha256 at the pinned tree where it is a repository file), and its id (`human:<n> <tag>`), which is what a
  pressure's `source` holds. Ruling 5 is `Scmd.Corpus.Parity.dB5Ruling` itself, so its id is
  `Scmd.Corpus.Parity.dB5RulingId`.
* **Pending confirmations** (`pending`): a requirement whose words are NOT the maintainer's yet — a line of the
  UNSIGNED S50 draft (`doc/v6-gates-draft-2026-10-19.toml`, "DRAFT — UNSIGNED — NOT IN config/gates.toml"), or the
  package brief. It is a `Core.Human.Prompt.confirm` of a rendering that has not been answered: no observation of it
  is in the log, so its status is `untested` (`pending_untested`), never `corroborated`. A pressure resting on one
  says so by its source (`human:confirm …`).

`sourceStatus` is computed from the log, never written: `corroborated` for a ruling (`ruling_sources_corroborated`),
`untested` for a pending confirmation, `untested` for a name the log does not hold.

Sources, at the pinned tree `~/LeanDLLM-v6` = `/home/maxbrain/LeanDLLM-lp2` @ `47b70ba`: `config/gates.toml` (sha256
`021a1fa1fb2f51d74fca6d6c9f1eb07be1eb1ee4623c51dff5bb3785a473492c`), `doc/v6-gen1-implementation-2026-10-19.md`
(`6ade2ba8665b86b09f3ca4bc76f8f208df81ca6127ec6e3add17bb1602c45d1d`), `doc/v6-gates-draft-2026-10-19.toml`
(`bf9a32d62501f6d7b513ba6403533e404516aed1b2cec9133569e6aa982f24ee`); scmd-bench
`docs/V6B-PLAN.md` @ `d7502f0` (in `Scmd.Corpus.Parity`); `lean/scmd-lp/RULINGS.md` (R-LP-1's quoted block,
sha256 `3733f393…5cd9`, `rLP1BlockSha`). No Mathlib, no `import Lean`.
-/

namespace Scmd.Pressures

/-! ## The rulings -/

/-- A ruling as recorded: the id a pressure cites, its date, where the words are recorded, the words. -/
structure Ruling where
  id : String
  date : String
  ref : String
  words : String
  deriving Repr, DecidableEq

/-- A ruling as an observation of the human surface: a `listen`, its words with their record. -/
def Ruling.obs (n : Nat) (r : Ruling) : Core.Observation Core.Human.surface :=
  ⟨n, .listen, r.words ++ " [" ++ r.date ++ "; " ++ r.ref ++ "]"⟩

def gatesToml : String := "config/gates.toml @ 47b70ba (sha256 021a1fa1…492c)"
def implDoc : String := "doc/v6-gen1-implementation-2026-10-19.md @ 47b70ba (sha256 6ade2ba8…2d1d)"

/-- R4's retirement. src: config/gates.toml:2657-2663 (the block above `[S17]`; pre-registration row 16) -/
def rR4 : Ruling where
  id := "human:0 R4-retirement (maintainer, 2026-08-11)"
  date := "2026-08-11"
  ref := gatesToml ++ ":2657-2663, pre-registration row 16"
  words := "RETIRED AS MIS-SPECIFIED — EXECUTIVE DECISION, 2026-08-11 (maintainer). The gate's headline is paired " ++
    "verified pass@1 — a single-success indicator per theorem, however many draws feed it. The maintainer's reading " ++
    "is that this mismeasures the method the project exists to test: SCMD's observed value is DIVERSITY — its " ++
    "pass@k curve saturates more slowly than the matched AR arm's — and the 2026-08-09 executive decision that " ++
    "verified pass@32+ is the ranking key had already moved the project's own evaluation standard off pass@1."

/-- R16. src: doc/v6-gen1-implementation-2026-10-19.md:41,60 -/
def rR16 : Ruling where
  id := "human:1 R16 (maintainer, 2026-10-20)"
  date := "2026-10-20"
  ref := implDoc ++ ":41,60 (RULINGS — the maintainer, 2026-10-20, in chat)"
  words := "R16 | H revisited on the ENCODE view (fitted ids): index overflow at H = 1,024 is 0.08% of loads (0.0% " ++
    "within Lt/Lp), under the 0.1% bar | revert to H = 1,024 by the rule (R9's 2,048 rested on the stand-in's " ++
    "base-symbol count, 0.34%)"

/-- R10. src: doc/v6-gen1-implementation-2026-10-19.md:41,54 -/
def rR10 : Ruling where
  id := "human:2 R10 (maintainer, 2026-10-20)"
  date := "2026-10-20"
  ref := implDoc ++ ":41,54"
  words := "R10 | A1's bridge check | as built: |paired mean pass@32 difference| <= 0.02 on the statement-identical " ++
    "carried rows minus floor-solved targets; the interval reported only"

/-- R11. src: doc/v6-gen1-implementation-2026-10-19.md:41,55 -/
def rR11 : Ruling where
  id := "human:3 R11 (maintainer, 2026-10-20)"
  date := "2026-10-20"
  ref := implDoc ++ ":41,55"
  words := "R11 | gold/corrupt controls | per view and slice | A4's tree view gets its own set"

/-- The sha256 of R-LP-1's quoted block in `lean/scmd-lp/RULINGS.md`: lines 9-17 of the file exactly as they stand
(each line with its `>` quote marker — `> ` before text, a bare `>` on the four blank lines — and `\n`-terminated):
369 bytes (`awk 'NR>=9 && NR<=17' RULINGS.md | wc -c`) whose digest is this (`… | sha256sum`), both recomputed
2026-10-24. `RULINGS.md` is the package's record of what the maintainer typed in the commissioning session; it is not
yet committed, so its provenance is this digest, not a commit. -/
def rLP1BlockSha : String := "3733f393ed86a91f814f22981738a021a2c17a68187d8a264f2de609ed225cd9"

/-- The GPU simplification: the maintainer's words of R-LP-1 (`RULINGS.md`, the commissioning session, 2026-10-24),
the sentence about the GPU quoted verbatim. Its formalisation (ε = 0, `ScmdReal.Gpu.model0`) is RULINGS.md's own
"Reading, recorded so it can be contested" (lines 19-20), not the maintainer's words, and is appended as such.
src: lean/scmd-lp/RULINGS.md:7-20 (block sha256 `rLP1BlockSha`) -/
def rGpuEps : Ruling where
  id := "human:4 GPU-epsilon-0 (maintainer, 2026-10-24)"
  date := "2026-10-24"
  ref := "lean/scmd-lp/RULINGS.md:9-17 (R-LP-1, the quoted block; sha256 " ++ rLP1BlockSha ++ ")"
  words := "Leave pytorch core GPU functionality as an actuator simplified as a real arithmetic model, neglecting the " ++
    "float point arithmetic error. [reading, RULINGS.md:19-20, contestable: the GPU link's tolerance is ε = 0]"

/-- R-LP-1's block digest is the one the ruling cites. -/
theorem rGpuEps_cites_block :
    rGpuEps.ref = "lean/scmd-lp/RULINGS.md:9-17 (R-LP-1, the quoted block; sha256 " ++ rLP1BlockSha ++ ")" := rfl

/-- GAP-RUNS-016's correction. src: config/gates.toml:411-417 (pre-registration row 23) -/
def rGapRuns016 : Ruling where
  id := "human:6 GAP-RUNS-016-correction (maintainer, 2026-08-16)"
  date := "2026-08-16"
  ref := gatesToml ++ ":411-417, pre-registration row 23"
  words := "GAP-RUNS-016's correction ladder, rung 1: a real-shard smoke PAIR whose rows are the instruments whose " ++
    "absence let s18 train pointer-blind (maintainer, 2026-08-16)"

/-- R1. src: doc/v6-gen1-implementation-2026-10-19.md:41,45 -/
def rR1 : Ruling where
  id := "human:7 R1 (maintainer, 2026-10-20)"
  date := "2026-10-20"
  ref := implDoc ++ ":41,45"
  words := "R1 | renamed rows: verifier policy (decision 1) and tree-dump text (decision 2), one mechanism | original " ++
    "text + compaction-map inversion | `v5e-verify --dense-names derive` becomes the v6 default (reject stays the v5e " ++
    "default)"

/-- R17. src: doc/v6-gen1-implementation-2026-10-19.md:41,61 -/
def rR17 : Ruling where
  id := "human:8 R17 (maintainer, 2026-10-20)"
  date := "2026-10-20"
  ref := implDoc ++ ":41,61"
  words := "R17 | Lt 1,024 / Ly 512 on the encode view: 59,116 candidates (≈ 9.6%) refused for length | keep 1,024 / " ++
    "512, disclosed"

/-- The rulings of 2026-10-19. src: doc/v6-gen1-implementation-2026-10-19.md:3-8 -/
def r20261019 : Ruling where
  id := "human:9 rulings-2026-10-19 (maintainer)"
  date := "2026-10-19"
  ref := implDoc ++ ":3-8"
  words := "the maintainer's rulings of 2026-10-19 (view = option C; stubs skipped; order A0 → A4 → A6 → A8 → A1, A7, " ++
    "A5, A2; Init/Std held-out slices carry pass@k; one seed per arm; `[curriculum]` and `--branch-from` " ++
    "authorised; \"implement required code\")"

/-- The sha256 of R-LP-2's quoted block in `lean/scmd-lp/RULINGS.md`: line 35 exactly as it stands (`> ` and the
maintainer's sentence, `\n`-terminated), 153 bytes (`awk 'NR==35' RULINGS.md | wc -c`; `… | sha256sum`), recomputed
2026-10-24. R-LP-2 is in the file as committed at `fbf053c`. -/
def rLP2BlockSha : String := "5ec0cd07f755985e21c33dcd4e87f47da3328073add57c9fbc4101cd5f0121bc"

/-- **R-LP-2** (maintainer, 2026-10-24, the commissioning session): the GPU stays perfect arithmetic, permanently.
The words are quoted verbatim; that they make `GpuLinkIdeal` a PERMANENT premise is RULINGS.md's reading (lines
37-39), appended as such. src: lean/scmd-lp/RULINGS.md:33-39 (block sha256 `rLP2BlockSha`) -/
def rLP2 : Ruling where
  id := "human:10 R-LP-2 GPU-perfect-arithmetic (maintainer, 2026-10-24)"
  date := "2026-10-24"
  ref := "lean/scmd-lp/RULINGS.md:35 (R-LP-2, the quoted block; sha256 " ++ rLP2BlockSha ++ "; committed at fbf053c)"
  words := "Keep gpu approximation as perfect arithmetic from now. Full fledge precision control is a LeanPTX/ML " ++
    "objective and a load of work of different nature. [reading, RULINGS.md:37-39, contestable: GpuLinkIdeal " ++
    "(ε = 0) is a permanent premise, never replayed against fp logs]"

/-- The sha256 of R-LP-3's section body in `lean/scmd-lp/RULINGS.md`: lines 43-48 exactly as they stand (the two
bullets — each question the session sent, quoted, and the maintainer's answer in bold quotes — `\n`-terminated),
627 bytes (`awk 'NR>=43 && NR<=48' RULINGS.md | wc -c`; `… | sha256sum`), recomputed 2026-10-24. R-LP-3 is NOT yet
in a commit of the file (fbf053c holds R-LP-0…R-LP-2), so its provenance is this digest. -/
def rLP3BlockSha : String := "4338b9e82ec840180030a12687bdbcb23ec42904891a265530f39c2b5d32d4d3"

/-- **R-LP-3, first confirmation** (maintainer, 2026-10-24): R-LP-2 extends to the tree decoder's GPU link. The
session asked "R-LP-2 says the GPU stays perfect arithmetic. I extended that to the tree decoder's GPU link
(TreeGpuIdeal) … Confirm?" and the maintainer answered "Yes, same ruling". So `ScmdReal.Tree.TreeGpuIdeal` is a
premise BY RULING (this observation), not by the session's reading of R-LP-2. src: lean/scmd-lp/RULINGS.md:43-45
(block sha256 `rLP3BlockSha`) -/
def rLP3Tree : Ruling where
  id := "human:11 R-LP-3 tree-GPU-same-ruling (maintainer, 2026-10-24)"
  date := "2026-10-24"
  ref := "lean/scmd-lp/RULINGS.md:43-45 (R-LP-3, first bullet; section body sha256 " ++ rLP3BlockSha ++ ")"
  words := "Yes, same ruling [answer to: \"R-LP-2 says the GPU stays perfect arithmetic. I extended that to the " ++
    "tree decoder's GPU link (TreeGpuIdeal) … Confirm?\"; RULINGS.md:44-45: R-LP-2 covers every GPU computation, " ++
    "the tree decoder included]"

/-- **R-LP-3, second confirmation** (maintainer, 2026-10-24): the citation check exempts shown slots. Asked "Keep the
rule or exempt internal names that are themselves slots?", the maintainer answered "Exempt shown slots": an
internal-detail name is outside BASE unless it is itself a slot or core constant of the candidate's BASE
(`Scmd.Verify.outsideRef`). src: lean/scmd-lp/RULINGS.md:46-48 (block sha256 `rLP3BlockSha`) -/
def rLP3Cite : Ruling where
  id := "human:12 R-LP-3 exempt-shown-slots (maintainer, 2026-10-24)"
  date := "2026-10-24"
  ref := "lean/scmd-lp/RULINGS.md:46-48 (R-LP-3, second bullet; section body sha256 " ++ rLP3BlockSha ++ ")"
  words := "Exempt shown slots [answer to: \"Keep the rule or exempt internal names that are themselves slots?\"; " ++
    "RULINGS.md:47-48: an internal-detail name (e.g. S.eq_3) is outside BASE unless it is itself a slot or core " ++
    "constant of the candidate's BASE]"

theorem rLP2_cites_block :
    rLP2.ref = "lean/scmd-lp/RULINGS.md:35 (R-LP-2, the quoted block; sha256 " ++ rLP2BlockSha ++
      "; committed at fbf053c)" := rfl
theorem rLP3_cites_block :
    rLP3Tree.ref = "lean/scmd-lp/RULINGS.md:43-45 (R-LP-3, first bullet; section body sha256 " ++ rLP3BlockSha ++ ")" ∧
    rLP3Cite.ref = "lean/scmd-lp/RULINGS.md:46-48 (R-LP-3, second bullet; section body sha256 " ++ rLP3BlockSha ++
      ")" := ⟨rfl, rfl⟩

/-- **The human log**: each ruling's id and its observation, in log order. Observation 5 is D-B5
(`Scmd.Corpus.Parity.dB5Ruling`), recorded where it was made; 10-12 are R-LP-2 and R-LP-3's two confirmations. -/
def humanTable : List (String × Core.Observation Core.Human.surface) :=
  [ (rR4.id, rR4.obs 0), (rR16.id, rR16.obs 1), (rR10.id, rR10.obs 2), (rR11.id, rR11.obs 3),
    (rGpuEps.id, rGpuEps.obs 4), (Scmd.Corpus.Parity.dB5RulingId, Scmd.Corpus.Parity.dB5Ruling),
    (rGapRuns016.id, rGapRuns016.obs 6), (rR1.id, rR1.obs 7), (rR17.id, rR17.obs 8), (r20261019.id, r20261019.obs 9),
    (rLP2.id, rLP2.obs 10), (rLP3Tree.id, rLP3Tree.obs 11), (rLP3Cite.id, rLP3Cite.obs 12) ]

/-- A spontaneous statement of the maintainer as a `listen` observation (the round-1 constructor, kept). -/
def ruling (n : Nat) (words : String) : Core.Observation Core.Human.surface := ⟨n, .listen, words⟩

/-- The rulings' ids. -/
def rulingIds : List String := humanTable.map Prod.fst

/-- The human log, in order (the name the registry's human External replays). -/
def rulings : List (Core.Observation Core.Human.surface) := humanTable.map Prod.snd

/-- The log's positions are its order. -/
theorem rulings_numbered : rulings.map (·.n) = List.range rulings.length := by decide

/-- A prompt is a `listen`. -/
def isListen : Core.Human.Prompt → Bool
  | .listen => true
  | .confirm _ => false

theorem eq_listen_of_isListen {p : Core.Human.Prompt} (h : isListen p = true) : p = .listen := by
  cases p with
  | listen => rfl
  | confirm _ => cases h

/-- Every ruling is a `listen`: words, never a prompt we sent. -/
theorem rulings_listen : ∀ x ∈ rulings, isListen x.input = true := by decide

/-- D-B5 is observation 5 of the log, exactly as `Scmd.Corpus.Parity` records it. -/
theorem dB5_in_log : rulings[5]? = some Scmd.Corpus.Parity.dB5Ruling := rfl

/-! ## Pending confirmations: requirements whose words are not (yet) the maintainer's -/

/-- A rendering sent for confirmation (`Core.Human.Prompt.confirm`) that has no answer in the log. -/
structure Pending where
  id : String
  rendering : String
  deriving Repr, DecidableEq

def Pending.prompt (p : Pending) : Core.Human.Prompt := .confirm p.rendering

def draftToml : String := "doc/v6-gates-draft-2026-10-19.toml @ 47b70ba (sha256 bf9a32d6…24ee), a block marked " ++
  "\"DRAFT — UNSIGNED — NOT IN config/gates.toml\""

def pGold : Pending where
  id := "human:confirm S50.gold_accept_frac_min (UNSIGNED draft)"
  rendering := "gold_accept_frac_min = 0.99: each slice's gold control accepts at least 0.99 (the deck's validity " ++
    "line, r4) — " ++ draftToml ++ ":164"

def pCorrupt : Pending where
  id := "human:confirm S50.corrupt_accepted_max (UNSIGNED draft)"
  rendering := "corrupt_accepted_max = 0: no near miss of a gold is accepted (the deck's validity line, r4) — " ++
    draftToml ++ ":165"

def pUnverified : Pending where
  id := "human:confirm S50.unverified_frac_max (UNSIGNED draft)"
  rendering := "unverified_frac_max = 0.01, COPIED from [S43h] (\"not the deck's; to be confirmed at signing\") — " ++
    draftToml ++ ":149-152"

def pDrawsMin : Pending where
  id := "human:confirm S50.draws_min (UNSIGNED draft)"
  rendering := "draws_min = 33: every scored target carries at least k + 1 = 33 valid draws (the deck's validity " ++
    "line) — " ++ draftToml ++ ":141"

def pCorpusGreen : Pending where
  id := "human:confirm corpus.pinned_release_certifies_green (package brief)"
  rendering := "the pinned v6b release certifies green under scmd-check, every article pass — the package brief " ++
    "(\"v6b corpus integrated fully\", lean/scmd-lp, 2026-10-24); no verbatim maintainer words for it were found, " ++
    "and D-B5 covers the parity, not certification"

/-- The shard–vocabulary contract (`Scmd.Pressures.pilotContract`). Its earlier source was ruling 6, whose words are
about GAP-RUNS-016's smoke-pair INSTRUMENTS, not this contract; the contract is the code's guard
(`check_shard_vocab_contract`), which the project text records (CLAUDE.md: "The guard now exists") and no
maintainer words state. So the rendering is sent for confirmation and, unanswered, is `untested`. -/
def pShardVocab : Pending where
  id := "human:confirm run.shard_vocab_contract (GAP-RUNS-016 guard)"
  rendering := "every manifest the view builder writes for a run carries the run's declared view id and passes " ++
    "v5e.contract for the run's tokenizer, tier and core (check_shard_vocab_contract, scmd/train/run.py:2310-2359) " ++
    "— the guard GAP-RUNS-016 motivated; ruling 6 (config/gates.toml:411-417) names the smoke pair's instruments, " ++
    "not this contract"

/-- The headline pressure (`Scmd.Pressures.headlineDecided`). Ruling 0 says verified pass@32+ is the evaluation
standard; it does not say which rows decide S50. The rendering — every S50 score exits 0 and writes, for each arm
read against a0, its pass@32 complement row and its single-run verdict row — is sent for confirmation. -/
def pHeadline : Pending where
  id := "human:confirm eval.s50_headline_decided (rendering of ruling 0)"
  rendering := "the S50 headline is decided when every S50 score exits 0 and writes, for each of a1, a4, a8 (read " ++
    "against a0), its eval.pass32_v5e_complement.<arm>.seed<s> row and its eval.s50_single_verdict.<arm> row — " ++
    "the Lean rendering of ruling 0 (\"verified pass@32+ is the ranking key\", config/gates.toml:2657-2663); " ++
    "ruling 0 names the metric, not the rows, and whether a verdict is better/worse/undecided stays the campaign's"

/-- Every pending confirmation. -/
def pending : List Pending := [pGold, pCorrupt, pUnverified, pDrawsMin, pCorpusGreen, pShardVocab, pHeadline]

def pendingIds : List String := pending.map (·.id)

/-- No pending confirmation shares an id with a ruling. -/
theorem pending_not_rulings : ∀ p ∈ pendingIds, p ∉ rulingIds := by decide

/-! ## The status of a source, computed -/

/-- The human domain: every prompt. -/
def humanDomain : Core.Domain Core.Human.surface := fun _ => true

/-- The observations a source id names. -/
def sourceObservations (id : String) : List (Core.Observation Core.Human.surface) :=
  (humanTable.filter (·.1 == id)).map Prod.snd

/-- **A source's status**: the human link's status on the observations that source names. -/
def sourceStatus (sha : String → String) (id : String) : Core.Status :=
  Core.status (Core.replay (Core.Human.model sha) humanDomain () (sourceObservations id))

/-- The source ids a pressure may cite: a ruling, or a pending confirmation. -/
def knownSource (id : String) : Bool := rulingIds.contains id || pendingIds.contains id

/-- Replaying `listen`s corroborates each of them. -/
theorem replay_listen (sha : String → String) (xs : List (Core.Observation Core.Human.surface))
    (h : ∀ x ∈ xs, isListen x.input = true) (ms : (Core.Human.model sha).MState) :
    Core.replay (Core.Human.model sha) humanDomain ms xs = xs.map (fun _ => Core.Class.corroborating) := by
  induction xs generalizing ms with
  | nil => rfl
  | cons x xs ih =>
    obtain ⟨n, i, o⟩ := x
    have hx : i = .listen := eq_listen_of_isListen (h _ (List.mem_cons_self ..))
    subst hx
    simp only [Core.replay, List.map_cons]
    rw [ih (fun y hy => h y (List.mem_cons_of_mem _ hy))]
    rfl

/-- A non-empty log of `listen`s is corroborated. -/
theorem status_listen (sha : String → String) (xs : List (Core.Observation Core.Human.surface))
    (h : ∀ x ∈ xs, isListen x.input = true) (hne : xs.isEmpty = false) (ms : (Core.Human.model sha).MState) :
    Core.status (Core.replay (Core.Human.model sha) humanDomain ms xs) = .corroborated := by
  rw [replay_listen sha xs h ms]
  cases xs with
  | nil => cases hne
  | cons x xs => simp [Core.status]

/-- **The whole log corroborates the human model**, whatever its confirmation hash: a `listen` is never refuted. -/
theorem rulings_status (sha : String → String) :
    Core.status (Core.replay (Core.Human.model sha) humanDomain () rulings) = .corroborated :=
  status_listen sha rulings rulings_listen (by decide) ()

/-- The observations a ruling's id names: non-empty, all `listen`. -/
theorem sourceObservations_ruling : ∀ id ∈ rulingIds,
    (sourceObservations id).isEmpty = false ∧ ∀ x ∈ sourceObservations id, isListen x.input = true := by
  decide

/-- **Every ruling a pressure cites is corroborated.** -/
theorem ruling_sources_corroborated (sha : String → String) (id : String) (h : id ∈ rulingIds) :
    sourceStatus sha id = .corroborated :=
  status_listen sha _ (sourceObservations_ruling id h).2 (sourceObservations_ruling id h).1 ()

/-- **A pending confirmation is untested**: no observation of it is in the log. -/
theorem pending_untested (sha : String → String) (id : String) (h : id ∈ pendingIds) :
    sourceStatus sha id = .untested := by
  have h0 : ∀ id ∈ pendingIds, (sourceObservations id).isEmpty = true := by decide
  have : sourceObservations id = [] := List.isEmpty_iff.mp (h0 id h)
  simp only [sourceStatus, this, Core.replay]
  rfl

/-! ## What each permanent premise rests on

The premises register (`ScmdReal.Pipeline.premises`) holds statements no log is ever replayed against. Each cites
exactly what it rests on — and only a maintainer's words are a ruling:

* `ScmdReal.Gpu.GpuLinkIdeal` — rulings R-LP-1 (`rGpuEps`) and R-LP-2 (`rLP2`);
* `ScmdReal.Tree.TreeGpuIdeal` — R-LP-2 (`rLP2`) as extended to the tree decoder by R-LP-3's first confirmation
  (`rLP3Tree`);
* `Scmd.Pressures.FloatIeeePremise` — not a ruling: the IEEE 754-2008 semantics of Lean's `Float`;
* `Scmd.Score.External.Sha256CollisionResistant` (from which `DrawDigestFaithful` / `VerdictDigestFaithful` are
  DERIVED) — not a ruling: the standard cryptographic assumption, sha256 collision resistance.

Both GPU premises equate the card's output with the `ScmdReal` model's. The rulings make the ARITHMETIC exact; the
premise also carries the fidelity of `ScmdReal`'s transcription of the PyTorch code, which is reviewed against
the cited `file:line` (doc/lean-surface-2026-10-24.md), not ruled. The basis strings say so. -/

/-- The kind of thing a premise rests on. -/
inductive PremiseKind
  /-- the maintainer's words: observations of the human log, each `corroborated` (`ruling_sources_corroborated`) -/
  | ruling (ids : List String)
  /-- a standard assumption of the field, stated with its source; no maintainer words -/
  | standard (name : String) (source : String)
  deriving Repr, DecidableEq

/-- What a premise rests on, and the text the register prints. -/
structure PremiseBasis where
  kind : PremiseKind
  text : String
  deriving Repr, DecidableEq

/-- `GpuLinkIdeal`: R-LP-1 (ε = 0) and R-LP-2 (permanent). -/
def gpuIdealBasis : PremiseBasis where
  kind := .ruling [rGpuEps.id, rLP2.id]
  text := "RULINGS by the maintainer: R-LP-1 (" ++ rGpuEps.ref ++ ") and R-LP-2 (" ++ rLP2.ref ++ "): the PyTorch " ++
    "core is exact real arithmetic (ε = 0), permanently; the premise also carries the fidelity of ScmdReal's " ++
    "transcription of the PyTorch code (reviewed against file:line, not ruled)"

/-- `TreeGpuIdeal`: R-LP-2, extended to the tree decoder by the maintainer's own confirmation (R-LP-3). -/
def treeGpuIdealBasis : PremiseBasis where
  kind := .ruling [rLP2.id, rLP3Tree.id]
  text := "RULINGS by the maintainer: R-LP-2 (" ++ rLP2.ref ++ "), extended to the tree decoder's GPU link by " ++
    "R-LP-3 (" ++ rLP3Tree.ref ++ ", \"Yes, same ruling\"); the premise also carries the fidelity of " ++
    "ScmdReal.Tree's transcription of decode_tree (reviewed against file:line, not ruled)"

/-- `FloatIeeePremise`: IEEE 754 binary64 comparison, as Lean's `Float` documents it. -/
def floatIeeeBasis : PremiseBasis where
  kind := .standard "IEEE 754 binary64 comparison"
    ("Lean's `Float` is \"64-bit floating-point numbers\" with IEEE 754 semantics (Init/Data/Float.lean, toolchain " ++
     "v4.34.0: `Float.beq`/`Float.lt` are `@[extern \"lean_float_beq\"]`/`\"lean_float_decLt\"`, the C `==`/`<` on " ++
     "`double`); IEEE 754-2008 §5.11: comparisons are exact, `x == y` with `0 < x` gives `0 < y`")
  text := "NOT a ruling: the IEEE 754-2008 semantics of Lean's Float comparison (Init/Data/Float.lean @ v4.34.0, the " ++
    "@[extern] C double ==/< the kernel cannot reduce; IEEE 754-2008 §5.11, comparison is exact)"

/-- `Sha256CollisionResistant`: the standard cryptographic assumption. -/
def sha256Basis : PremiseBasis where
  kind := .standard "sha256 collision resistance"
    "FIPS 180-4 (SHA-256); collision resistance is the standard cryptographic assumption on it (no collision known)"
  text := "NOT a ruling: the standard cryptographic assumption (sha256 collision resistance; FIPS 180-4) — no two " ++
    "distinct byte strings the campaign met share a digest"

/-- The rulings the two GPU premises cite are in the human log. -/
theorem gpuBases_rulings :
    (∀ id ∈ [rGpuEps.id, rLP2.id], id ∈ rulingIds) ∧ (∀ id ∈ [rLP2.id, rLP3Tree.id], id ∈ rulingIds) := by decide

/-- **Every ruling a GPU premise cites is corroborated** — computed from the human log. -/
theorem gpuBases_corroborated (sha : String → String) :
    (∀ id ∈ [rGpuEps.id, rLP2.id], sourceStatus sha id = .corroborated) ∧
      (∀ id ∈ [rLP2.id, rLP3Tree.id], sourceStatus sha id = .corroborated) :=
  ⟨fun id h => ruling_sources_corroborated sha id (gpuBases_rulings.1 id h),
   fun id h => ruling_sources_corroborated sha id (gpuBases_rulings.2 id h)⟩

/-- The citation check's shown-slot exemption cites R-LP-3's second confirmation, which is in the log. -/
theorem rLP3Cite_corroborated (sha : String → String) : sourceStatus sha rLP3Cite.id = .corroborated :=
  ruling_sources_corroborated sha _ (by decide)

/-- Neither standard premise cites a ruling. -/
theorem standard_bases_not_rulings :
    (∃ n s, floatIeeeBasis.kind = .standard n s) ∧ (∃ n s, sha256Basis.kind = .standard n s) :=
  ⟨⟨_, _, rfl⟩, ⟨_, _, rfl⟩⟩

end Scmd.Pressures
