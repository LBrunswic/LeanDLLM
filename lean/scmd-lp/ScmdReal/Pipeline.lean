import ScmdReal.Gpu
import ScmdReal.Gpu.Observable
import Scmd.Corpus.Observable
import Scmd.Tok.Observable
import Scmd.View.Observable
import Scmd.View.PostBuild.Observable
import Scmd.Assembly.Observable
import Scmd.Store.Observable
import Scmd.Verify.Observable
import Scmd.Score.Observable
import Scmd.Pressures
import Scmd.Score
import ScmdReal.Pipeline.Config
import ScmdReal.Pipeline.Observable
import ScmdReal.Tree.Lane
import ScmdReal.Pipeline.Claims
import ScmdReal.Pipeline.Evidence
import ScmdReal.Proofs.Agrees
import ScmdReal.Proofs.Objective
import ScmdReal.Proofs.Score
import ScmdReal.Proofs.Assembly
import ScmdReal.Proofs.SlotPack
import ScmdReal.Proofs.TreeAr
import Scmd.Proofs.BudgetSound
import ScmdReal.Proofs.BudgetSoundInv
import ScmdReal.TreeArNoPeek
import Constitution

/-!
# Pipeline — every External of the LeanDLLM rebuild, the end-to-end plan, and the headline's tier

The registry of the world-facing things the gen-1 pipeline acts on, each as LeanPrince2 asks (principle 4): a
`Core.Surface`, the `Core.Actuator` that reaches it, the `Core.Observable` that reads it back, the `Core.Model` that
predicts it, the domain its link is claimed on, and the observation log its link's status is computed from.

| external (registry name) | surface / model | actuator | observable | log |
|---|---|---|---|---|
| `corpus-v6b` (both releases) | `Scmd.Corpus` | `scmd-build`, `scmd-check`, `cat` (exec) | `Scmd.Corpus.Observable` | the v6b certificate, `inspect` of both releases (2026-10-24) |
| `corpus-parity` (D-B5) | `Scmd.Corpus.Parity` | the release diff (script) | `Corpus.Observable.diffObservable` | `parityLog` (2026-10-24) |
| `tokenizer-fit` (commands, `Fit.FitLink`) | `Scmd.Tok.Fit`, `commandDomain` | `cst2k_release.py census/base/fit` | `Tok.Observable.fitObservable` | `Fit.log20261024` (census, fit) |
| `tokenizer-readback` (`Fit.ReadBackLink`) | `Scmd.Tok.Fit`, `readBackDomain` | `cat` of the artifact | `Tok.Observable.fitObservable` | `Fit.log20261024` (3 read-backs) |
| `tokenizer-codec` | `Scmd.Tok.Codec` | `cst2k_release.py measure` | `Tok.Observable.measureObservable` | none |
| `view-builder` | `Scmd.View` | `scmd.data.view.cli2 build` | `Scmd.View.Observable` | `View.buildLog20261024` |
| `view-post-build` (commands, `PostBuildLink`) | `Scmd.View.PostBuild`, `commandDomain` | `cli2 splits/cores/audit` | `PostBuild.Observable` | `PostBuild.log20261024` (3 commands) |
| `view-post-build-readback` (`PostBuild.ReadBackLink`) | `Scmd.View.PostBuild`, `readBackDomain` | `cat` of the pinned files | `PostBuild.Observable` | `PostBuild.log20261024` (5 read-backs) |
| `assembler` | `Scmd.Assembly.External` | `V5eSource` (script) | `Assembly.Observable` | none (`untested`: no `dumpScript` load replayed; the shard header's read-back is the view builder's) |
| `gpu:<host>`, one per card | `ScmdReal.Gpu` at ε = 0 (`GpuLinkIdeal`) | `scmd.train.run`, `v5e-draw` | `Gpu.Observable.observableWith` (ustar bundle) | none: a permanent premise by ruling R-LP-2 (see below) |
| `gpu-discrete:<host>`, one per card | `Gpu.Discrete.modelDiscrete` (`GpuLinkDiscrete`) | the same two processes | `Gpu.Observable.observableDiscrete` (same bundle, discrete fields) | none |
| `tree-sidecar` (A4) | `Scmd.Tree.Sidecar` | `scmd.data.tree.build` | `Tree.Observable.buildObservable` | none |
| `tree-gold-control` (A4, R11) | `Scmd.Tree.GoldControl` | `tools/measure/tree_gold_control.py` | `Tree.Observable.goldObservable` | none |
| `tt-score` (A4, R11) | `Scmd.Tree.GoldControl.ttModel` | `tt-score` | `Tree.Observable.ttObservable` | none |
| `verifier` | `Scmd.Verify` | `v5e-verify` | `Verify.Observable` (`verdicts.jsonl` line) | none |
| `metric-store` | `Scmd.Store` | `sqlite3` (read-only) | `Store.Observable` (the index's answer) | none |
| `run-provenance` (`Store.RunProvenanceLink`) | `Store.runModel` (a run row's `tokenizer_id`) | `sqlite3` (read-only) | `Store.Observable.runObservable` | none |
| `scorer` | `Scmd.Score.External` | `v5e-score` | `Score.Observable` (`measurements.json`) | none |
| `ambient-floor` | `Score.External.floorModel` | `v5e-floor` | `Score.Observable.floorObservable` | none |
| `config-hosts` | `Config.Hosts` | `cat config/hosts/*.toml` | `Pipeline.Observable.hostObservable` | 2026-10-24 |
| `gate-stanza` | `Config.Gate` | `cat` of the S50 draft | `Pipeline.Observable.gateObservable` | 2026-10-24 |
| `repository` | `Config.Repo` | `git`, `code_sha` | `Pipeline.Observable.repoObservable` | 2026-10-24 |
| `maintainer` | `Core.Human` | words | `humanWords` (UTF-8) | `Scmd.Pressures.rulings` |

**A command law and a read-back law are two Externals.** For the tokenizer fit and the post-build step, a `cat` of a
file a command wrote earlier observes what is on disk, not what the command does; so each is registered twice —
the COMMAND link (`Fit.FitLink`, `PostBuild.PostBuildLink`, the laws the transfer theorems use, over
`commandDomain`) and the READ-BACK link (`ReadBackLink`, over `readBackDomain`) — replaying the same log, in which
the read-backs are out of the command domain and the commands out of the read-back domain. Each is corroborated by
its own kind of observation (`Fit.fitLink_status`, `Fit.readBack_status`, `PostBuild.commandLog_status`,
`PostBuild.readBack_status`).

**Two Externals per card: the two-link design.** A lease is per card and multi-GPU is modelled as several hosts
(`doc/fleet.md` §2). So node1's RTX 4090 and each fleet card is its own External with its own link and its own log —
TWICE. `gpu:<host>` carries the ℝ model at ε = 0 (`cardLink`, `Gpu.GpuLinkIdeal`, ruling R-LP-1): at ε = 0 `near` is
equality on every value, so replaying a real fp32/bf16 observation against it refutes, stickily
(`Gpu.replay_head_refuted`). **It is a permanent premise by ruling R-LP-2** (`RULINGS.md`: the GPU stays perfect
arithmetic; precision control is LeanPTX/LeanML's): never replayed, so its computed status is `untested`, it is in
the premises register (`premises`, `chainPremises`), and every result resting on it is capped at `open`
(`headline_open_or_failed`). `gpu-discrete:<host>` carries the same launches' DISCRETE fields
(`dcardLink`, `Gpu.Discrete.GpuLinkDiscrete`), a computable model a real bundle IS replayed against by evaluation;
under `Gpu.Discrete.Agrees` the ideal link implies it (`dcardLink_of_ideal`), so a refuted discrete link refutes the
premise and fails the headline (`headline_failed_of_gpu_refuted`). A link stated once for the GPU model restricts to
each card (`gpuLink_restricts`); the converse is a separate premise per card, because an RTX 5080 is not node1's
part. The card's `tiers_allowed` are read back from the files by the `config-hosts` External
(`Config.Hosts.hosts_refuse_pilot`).

**A draw is pinned to its card's MACHINE.** `v5e-draw`'s `_device` refuses a `--device cuda*` draw on a host outside
the `--stage` stanza's `draw_hosts` (`Gpu.DrawLaunch.hostOk`), and the host is the process's `socket.gethostname()` —
the machine's hostname (`Card.hostname`, `config/fleet.toml`), NOT the host id `SCMD_HOST` selects (`Card.host`, the
`config/hosts/*.toml` stem). The two differ on `ws-rtx5080-top-gpu1` (hostname `ws-rtx5080-top`) and on both cards of
the third box (hostname `ladmin-System-Product-Name`): `hostname_ne_host`. So a card's domain holds a draw only
when the draw's `host` is the card's hostname (`cardDomain`, `dcardDomain`), and the plan sends each arm's draw with
`host := drawCard.hostname` (`flatArm`, `gen1Headline`). Under `S43f` a CUDA draw on `ws-rtx5080-top-gpu1` is
therefore ADMITTED (`flat_draw_on_topGpu1`), as Python admits it, and one on either third-box card is a predicted
REFUSAL, in the domain (`flat_draw_on_third`).

**The text controls are planned.** The S50 validity row `controls.<slice>` (`gold_accept_frac_min = 0.99`,
`corrupt_accepted_max = 0`, a conjunct of every decided verdict) reads `controls/<slice>/{gold,corrupt}`: per slice,
`v5e-draw --gold` and `v5e-draw --gold-corrupt K` over the slice's population, then `v5e-verify` of their texts. Each
slice's two control jobs are a `ControlPlan` of the headline (`Headline.controls`, `s50ControlPlan`), sent to the
control card's two GPU Externals (`controlUses`) — the same `v5e-draw` process, on `--device cpu`, whose model is
`Gpu.Setup.controlRecords` (no checkpoint, no forward: `Gpu.control_reads_no_checkpoint`); their verification goes to
the verifier External with the draws' requests. `obsControlKind` is the kind `Score.External.CampaignIsObservedClaim`'s
control limbs read off a GPU observation (`gen1Headline_controls`, `control_observed_on_card`).

**The A4 lane** (`ScmdReal.Tree.lane`) adds three Externals (the tree sidecar build, R11's tree gold control,
`tt-score`'s gold row). Its `--sampler tree` draw IS an instruction of the GPU surface (round 3: the four tree flags
are `Gpu.DrawLaunch` fields and `DrawLaunch.admits` is its real guards), so the plan sends it to its draw card's two
GPU Externals: a refused tree draw is predicted there, and an ADMITTED one is outside every GPU domain
(`ScmdReal.Tree.tree_draw_out_of_gpu_domain`, no tree arm in `Setup.samplerFollowed`), so the A4 draw use is
uncovered (`a4_draw_uncovered`) and contributes `.untested`. Its training launch (`ScmdReal.Tree.TreeLaunch`) is on no
GPU surface (`Launch.tierOk` is v6-only) and has no config for the draft's tier: an uncovered use of the training
card. What no link covers — the card computing `decodeTree` — is the lane's permanent premise
`ScmdReal.Tree.TreeGpuIdeal` (R-LP-2; `lane.statuses`).

**The plan** follows the constitution's Part VII product flow (`SCMDB.Constitution.Product`, `upstream`):
release → tokenizer → view → post-build → assembly → train → draw → verify → score (`plan_flow`). Every stage names
the registered Externals it acts on (`Stage.externals`, `stage_externals_registered`); no stage is "a pure function
with no link" any more. The typed hand-offs (`Handoff`) carry the identities across EVERY boundary of the flow plus
two that skip stages: train → score (`run_tier` → `arms_by_tier`) and the run row's tokenizer provenance (tokenizer →
train: the `tokenizer_id` the run records is the card's): ten checks (`Handoff.checks`, `handoff_covers_plan`). The
verify → score check now includes the score command's `--gates`: the stanza the scorer reads is `[S50.thresholds]`
OF THE FILE IT NAMES (`stanzaRead`), and at `47b70ba` only the UNSIGNED draft holds one. **Today** (`gen1_beta_ok`),
for A0: the eight flow boundaries hold (with `--gates doc/v6-gates-draft-2026-10-19.toml`; without it verify → score
fails too, `gen1_default_gates_fails`); train → score FAILS (the pinned A0 launch's `run.tier` is
`pilot40m-v6-none`, the draft's `arms_by_tier` key is the placeholder `pilot40m-v6-a0`); and the provenance FAILS
(`tokenizer_identity` hashes the committed DEFAULT cst2k artifact `e0e67e4c…`, not the view's `cst2k_v6`
`1fe53b24…`: `Scmd.Pressures.runTokenizerHandoff_fails`). For A1 every check holds but the provenance
(`a1_handoff_ok`); for A8 train → score and the provenance fail (`a8_handoff_score_fails`). The gen-1
view pins the v6a release `59a84fd0…`, not the v6b release `2a5b22d5…` the certificate is of
(`gen1_breaks_at_view`); the two are related by the D-B5 parity, so the headline rests on BOTH the corpus link and the
parity link (`releaseExts`, `gen1_headline_rests_on_parity`).

**The headline's tier is computed from what it rests on** (doc.md §6–§8). The S50 headline is a PLAN
(`Headline`): every arm of the draft (`a0`, `a1`, `a4`, `a8`, `gen1Headline`), each with its training and draw launch
on the card it is allocated to (a card per arm), the read-backs the run consumes, and the score command. Each
External the plan crosses is a `Use`: the External, and the instructions the plan sends it — checked against that
link's DOMAIN (`Use.covered`), or `none` where the inputs are produced at run time (verification requests from the
draws, the assembler's loads inside training, the store's queries). `Core.classify` drops an out-of-domain
observation, so an instruction outside the domain is one the link promises nothing about: an uncovered use adds an
`.untested` status (`Use.statuses`), and the headline cannot be `kernel` or `evidence` while any is uncovered
(`headline_uncovered_open`). A8 is the case in point: on a card that admits it, its held-out-advance curriculum is
outside `Gpu.domain` (`a8_train_uncovered`); A4's admitted tree draw is outside every GPU domain (`a4_draw_uncovered`) and its training on no GPU surface. The statuses are
exactly those uses' COMPUTED link statuses (`headlineStatuses`), plus one `.untested` per OPEN claim the chain uses
(`chainClaims`, and the A4 lane's `lane.statuses`, each an `OpenClaim` carrying its declaration, so the lists are
checked by the elaborator; the claims NOT on the chain are listed with the reason, `offChainClaims`), plus the
COMPUTED status of every EVIDENCED claim (`Evidence.chainEvidence`, `Evidence.laneEvidence`: the link's
`Core.status (Core.replay …)` of its log in `Logs.ev`), plus one `Core.status []` (= `untested`) per permanent
PREMISE (`chainPremises`, `ScmdReal.Tree.lanePremises`), plus the release gap, plus **the intent layer** (principles 3 and 5, doc.md §8): the human External's own status (`intentUses`) and
the COMPUTED status of each pending confirmation the headline rests on (`intentStatuses`) — its own pressure's source
`pHeadline` (the rendering of ruling 0 that names the deciding rows) and the four S50 bounds the scorer's validity
reads (`pGold`, `pCorrupt`, `pUnverified`, `pDrawsMin`, UNSIGNED). An unanswered `.confirm` is `untested`, so while
any is pending the headline is `open` at best (`headline_open_of_pending`); an answer that is not the sha of the
rendering refutes it and fails the headline (`headline_failed_of_misrendered`, blame: intent). The proof's own tier is that of the
headline's CERTIFICATE (`HeadlineCert`: a non-empty score plan that `Core.Resolves` the headline pressure in the
scorer's model), `open` when none is supplied (none has been built; under the 47b70ba draft none could exist,
`no_cert_under_draft_47b70ba`, and the fixed WP-O draft labels A0, `Scmd.Score.External.a0_handoff_label`). So the
headline is never `kernel` (`headline_not_kernel`), and never `evidence` — PERMANENTLY, because every arm rests on
the GPU-ideal premise (R-LP-2), whatever the logs (`headline_open_or_failed`, `headline_capped_by_premise`). **Today
it is exactly `open`** (`headline_open_now`, for the gen-1 headline at a corpus model state the 2026-10-24
observations corroborate): no log refutes — #11 `StepTokensClaim`, refuted in round 7 by the dense model, is
corroborated on the same 300 micro-v6 rows by the canvas-priced model (`Evidence.literal_statuses_now`) — and it is
held there by: the GPU-ideal premise (permanent), the four open chain claims, the lane's five open claims (its v6
sidecar obligations among them) and its `TreeGpuIdeal` premise, #13's population link for A8 (outside its domain),
the uncovered uses, the untested Externals, and the five pending confirmations (`headline_open_reasons`); with any
evidence logs that refute nothing it stays `open` (`headline_open_of_ev`). It is `failed` once any link it uses is
refuted (`headline_failed_of_refuted`, `headline_failed_of_gpu_refuted`, `gen1_headline_failed_of_parity_refuted`,
`headline_failed_of_evidence_refuted`).

**The import rule, precisely.** LeanPrince2's rule is about DIRECT imports: in `Scmd/`, only files named
`Observable.lean` write `import Lean` (and `Scmd/` imports no Mathlib). It is not a closure property, and in
`ScmdReal/` it cannot be one: every Mathlib-importing `ScmdReal` file transitively imports Lean's metaprogramming.
This file is not an Observable and writes no `import Lean`, but it registers the Observables, so it transitively
imports `Lean.Data.Json` (through `Scmd.*.Observable`) and leansqlite (through `Scmd.Store.Observable`), whose
`SQLite/FFI.lean` carries `@[extern]`. The trusted base therefore includes, beside the kernel and the `read` fields:
Mathlib, Lean's JSON parser and leansqlite's FFI (only the IO helper `Scmd.Store.Observable.sqliteSteps` reaches it;
no `read` does). The configuration channels' parser (`ScmdReal.Pipeline.Observable`) imports no Lean at all.

Sources: `config/hosts/*.toml` (`47b70ba`), `doc/fleet.md:23`, `.lake/packages/scmd-spec/spec/Constitution.lean`
Part VII (`Product`, `upstream`, `Authorised`), `doc/v6-gates-draft-2026-10-19.toml` `[S50]`,
`scmd/eval/v5e_cli.py:1320-1394` (`v5e-draw`).
-/

noncomputable section

open SCMDB.Constitution (Product upstream)

namespace ScmdReal.Pipeline

/-! ## 1. A registry entry -/

/-- One External as the registry carries it. `log` is the observation log replayed against `model` from `init`.
The link's status is computed from it (`Ext.status`), never written. -/
structure Ext where
  name : String
  /-- The products of Part VII this external produces or reads back. -/
  products : List Product
  S : Core.Surface
  actuator : Core.Actuator S
  observable : Option (Core.Observable S)
  model : Core.Model S
  domain : Core.Domain S
  init : model.MState
  log : List (Core.Observation S)

/-- The external's link status: `Core.status` of the replayed log. -/
def Ext.status (e : Ext) : Core.Status := Core.status (Core.replay e.model e.domain e.init e.log)

/-- An empty log leaves a link `untested`. -/
theorem Ext.status_nil (e : Ext) (h : e.log = []) : e.status = .untested := by
  simp only [Ext.status, h, Core.replay]
  rfl

/-! ## 2. The cards (`Card`, `cards` are in `ScmdReal.Pipeline.Config`) -/

/-- The gen-1 pilot's v6 tier label is listed by no card: today the pinned launch is refused everywhere
(`check_host_allows`), on node1 and on every fleet card. -/
theorem pilotV6_refused_on_every_card : ∀ c ∈ cards, (Gpu.pilotLaunch c.tiersAllowed).admits = false := by
  intro c hc
  apply Gpu.pilotLaunch_refused_without_label
  revert c
  decide

/-- The pilot launch on a card, with the card torch would report. -/
def launchOn (c : Card) : Gpu.Launch := { Gpu.pilotLaunch c.tiersAllowed with foundGpu := c.gpuName }

/-- An arm's launch on a card: the arm's resolved config (`mk` of the card's `tiers_allowed`), with the card torch
would report. -/
def armLaunchOn (mk : List String → Gpu.Launch) (c : Card) : Gpu.Launch :=
  { mk c.tiersAllowed with foundGpu := c.gpuName }

theorem launchOn_eq (c : Card) : launchOn c = armLaunchOn Gpu.pilotLaunch c := rfl

/-! ## 3. The GPU, two Externals per card -/

variable {ι : Type} [Fintype ι] [DecidableEq ι]

/-- The card condition both domains add: a training launch carries this card's `tiers_allowed` and part. -/
def onCard (c : Card) (l : Gpu.Launch) : Bool := l.hostTiersAllowed == c.tiersAllowed && l.foundGpu == c.gpuName

/-- A card's domain: the GPU model's, with every launch on this card — a training launch carries its
`tiers_allowed` and its reported part, a draw runs on its MACHINE (`_device` reads `socket.gethostname()`,
`Gpu.DrawLaunch.hostOk`: the card's `hostname`, not its host id). src: scmd/eval/v5e_cli.py:193-202 -/
def cardDomain (S : Gpu.Setup ι) (c : Card) : Core.Domain (Gpu.surface ι) := fun i =>
  Gpu.domain S i && match i with
    | .init l _ => l.hostTiersAllowed == c.tiersAllowed && l.foundGpu == c.gpuName
    | .draw l _ _ => l.host == c.hostname

omit [Fintype ι] [DecidableEq ι] in
/-- The card's domain is inside the GPU model's. -/
theorem cardDomain_le (S : Gpu.Setup ι) (c : Card) (i : Gpu.Input ι) (h : cardDomain S c i = true) :
    Gpu.domain S i = true := by
  simp only [cardDomain, Bool.and_eq_true] at h
  exact h.1

/-- **The card's ideal link** (`Gpu.GpuLinkIdeal` restricted to the card) — a premise per card, stated and never
assumed: card `c`'s torch, from states related by `R`, answers every in-domain instruction exactly as the ℝ model
predicts (ε = 0, ruling R-LP-1). -/
def cardLink (S : Gpu.Setup ι) (c : Card) (E : Core.External (Gpu.surface ι)) (R : E.State → Optim.OptState ι → Prop) :
    Prop :=
  Core.Link E (Gpu.model0 S) (cardDomain S c) R

/-- A link restricts to any smaller domain. -/
theorem link_restrict {Su : Core.Surface} {E : Core.External Su} {m : Core.Model Su} {D D' : Core.Domain Su}
    {R : E.State → m.MState → Prop} (hD : ∀ i, D' i = true → D i = true) (hL : Core.Link E m D R) :
    Core.Link E m D' R :=
  fun s ms i o s' hi hR hs => hL s ms i o s' (hD i hi) hR hs

/-- The GPU link at ε = 0 gives each card's link. (Not conversely: each card's is its own premise.) -/
theorem gpuLink_restricts (S : Gpu.Setup ι) (c : Card) {E : Core.External (Gpu.surface ι)}
    {R : E.State → Optim.OptState ι → Prop} (hL : Gpu.GpuLink S 0 E R) : cardLink S c E R :=
  link_restrict (cardDomain_le S c) hL

/-- A card's DISCRETE domain: the discrete model's (`Gpu.Discrete.DSetup.domain`), with every launch on this card (a
training launch's `tiers_allowed` and part, a draw's machine hostname). -/
def dcardDomain (D : Gpu.Discrete.DSetup) (c : Card) : Core.Domain Gpu.Discrete.dsurface := fun i =>
  D.domain i && match i with
    | .train l _ => l.hostTiersAllowed == c.tiersAllowed && l.foundGpu == c.gpuName
    | .draw l _ _ => l.host == c.hostname

/-- The card's discrete domain is inside the discrete model's. -/
theorem dcardDomain_le (D : Gpu.Discrete.DSetup) (c : Card) (i : Gpu.Discrete.DInput)
    (h : dcardDomain D c i = true) : D.domain i = true := by
  simp only [dcardDomain, Bool.and_eq_true] at h
  exact h.1

/-- **The card's discrete link** (`Gpu.Discrete.GpuLinkDiscrete` restricted to the card): replayable by evaluation. -/
def dcardLink (D : Gpu.Discrete.DSetup) (c : Card) (E' : Core.External Gpu.Discrete.dsurface)
    (R' : E'.State → Nat → Prop) : Prop :=
  Core.Link E' (Gpu.Discrete.modelDiscrete D) (dcardDomain D c) R'

/-- The two-link design per card: under the agreement of the discrete setup with the ℝ one, the IDEAL GPU link gives
the card's DISCRETE link of the same card seen at its discrete fields (`Gpu.Discrete.discrete_of_ideal`). So a
refuted discrete card link refutes the ideal premise. -/
theorem dcardLink_of_ideal {S : Gpu.Setup ι} {D : Gpu.Discrete.DSetup}
    (hA : Gpu.Discrete.Agrees S D) (c : Card) {E : Core.External (Gpu.surface ι)}
    {R : E.State → Optim.OptState ι → Prop} (hL : Gpu.GpuLinkIdeal S E R) :
    dcardLink D c (Gpu.Discrete.discreteExt E) (fun s k => ∃ ms, R s ms ∧ ms.step = k) :=
  link_restrict (dcardDomain_le D c) (Gpu.Discrete.discrete_of_ideal hA hL)

/-- The ideal GPU External of one card. Its observable reads the run bundle at the parameter layout
(`observableWith`), so a bundle carrying a checkpoint reads for any `N`. Its log is empty by ruling R-LP-2: a
permanent premise (the header). -/
def gpuExt {N : Nat} (enum : ι ≃ Fin N) (layout : Gpu.Observable.Layout) (S : Gpu.Setup ι) (c : Card)
    (st : Optim.OptState ι) (log : List (Core.Observation (Gpu.surface ι))) : Ext where
  name := "gpu:" ++ c.host
  products := [.run, .eval]
  S := Gpu.surface ι
  actuator := { (Gpu.actuator (ι := ι)) with id := (Gpu.actuator (ι := ι)).id ++ " @ " ++ c.host }
  observable := some (Gpu.Observable.observableWith enum layout)
  model := Gpu.model0 S
  domain := cardDomain S c
  init := st
  log := log

/-- The discrete GPU actuator: the same two processes, admitting what they admit. -/
def dactuator (c : Card) : Core.Actuator Gpu.Discrete.dsurface where
  id := "scmd.train.run | scmd.eval.cli v5e-draw (discrete fields) @ " ++ c.host
  channel := .exec
  admits := fun i => match i with
    | .train l _ => l.admits
    | .draw l _ _ => l.admits

/-- The discrete GPU External of one card: the same bundle read at its discrete fields
(`Gpu.Observable.observableDiscrete`), replayed against the computable discrete model. -/
def gpuDiscreteExt (layout : Gpu.Observable.Layout) (D : Gpu.Discrete.DSetup) (c : Card) (s0 : Nat)
    (log : List (Core.Observation Gpu.Discrete.dsurface)) : Ext where
  name := "gpu-discrete:" ++ c.host
  products := [.run, .eval]
  S := Gpu.Discrete.dsurface
  actuator := dactuator c
  observable := some (Gpu.Observable.observableDiscrete layout)
  model := Gpu.Discrete.modelDiscrete D
  domain := dcardDomain D c
  init := s0
  log := log

/-! ## 4. The other Externals -/

/-- The maintainer's words, as UTF-8 text. -/
def humanWords : Core.Observable Core.Human.surface where
  id := "human.words"
  instrument := "the maintainer"
  channel := .words
  read := String.fromUTF8?

/-- The human's actuator: words in (a prompt), words out. -/
def humanActuator : Core.Actuator Core.Human.surface := { id := "maintainer", channel := .words, admits := fun _ => true }

/-- The round-1 verifier observable (one bare verdict tag), kept for callers; the registry reads a `verdicts.jsonl`
line with `Scmd.Verify.Observable.observable`. -/
def verdictTag : Core.Observable Scmd.Verify.surface where
  id := "verifier.verdict-tag"
  instrument := "v5e-verify verdicts.jsonl (verdict field)"
  channel := .exec
  read := fun b => (String.fromUTF8? b).bind Scmd.Verify.Verdict.ofName?

/-- Everything the registry is parametrised by and does not compute: the GPU's parameter layout and setup, and its
discrete setup and per-card starting step; the kernel the verifier's semantics is stated over; the two releases as
the checkers and the comparison read them; the tokenizer recipe and interface; the assembler's randomness and shard;
the store's journal; the scoring campaign and the floor's verdicts; the A4 lane's three model states; the human
model's confirmation hash; and each card's optimiser state at the start of its log. -/
structure Params (ι : Type) where
  N : Nat
  enum : ι ≃ Fin N
  layout : Gpu.Observable.Layout
  setup : Gpu.Setup ι
  /-- the computable deciders the registry's discrete setup is built from (`Gpu.Discrete.Deciders`): sound tests for
  `Matches` and `batches`, an exact one for `0 < Σ den` at `θ = 0` — what a registry instance owes for #16 -/
  deciders : Gpu.Discrete.Deciders setup
  T : SCMDB.Constitution.TT
  W : Scmd.Verify.Semantics T
  corpus : Scmd.Corpus.MState
  parity : Scmd.Corpus.Parity.MState
  recipe : Scmd.Tok.Fit.Recipe
  tok : Scmd.Tok.Tokenizer
  tokPop : List Scmd.Tok.Codec.Text
  tokOut : String
  asm : Scmd.Assembly.External.Params
  journal : Scmd.Store.Journal
  campaign : Scmd.Score.External.Campaign
  floor : Scmd.Score.External.FloorState
  sha : String → String
  gpuInit : Card → Optim.OptState ι
  /-- each card's step at the start of its discrete log -/
  dInit : Card → Nat := fun _ => 0
  treeBuild : Scmd.Tree.Sidecar.BuildState
  treeGold : Scmd.Tree.GoldControl.GoldState
  treeTt : Scmd.Tree.GoldControl.TtState

/-- **The registry's discrete GPU setup is COMPUTABLE** (`Gpu.Discrete.dsetupComputable`): eleven fields evaluated
off the ℝ setup and three from the registry's own deciders (`Params.deciders`), so a discrete replay is evaluated, not
merely stated, and can be re-run by `#eval`/`decide`. Its agreement with the ℝ setup is a theorem for every setup and
every deciders value (`Params.agrees`, #16 closed); the classical `Gpu.Discrete.Proofs.dsetupOf` is kept only as the
noncomputable reference. -/
def Params.dsetup (P : Params ι) : Gpu.Discrete.DSetup := Gpu.Discrete.dsetupComputable P.setup P.deciders

/-- **#16 closed, for the computable setup**: every registry's ℝ setup agrees with its computable discrete setup
(`Gpu.Discrete.Proofs.agreesComputable`; the deciders' specifications are fields of `Gpu.Discrete.Deciders`, and the
one hypothesis `agreesComputable_of` takes is discharged by `denSignIndep_all`), so the discrete card link follows
from the ideal one and is replayable. -/
theorem Params.agrees (P : Params ι) : Gpu.Discrete.Agrees P.setup P.dsetup :=
  Gpu.Discrete.Proofs.agreesComputable P.setup P.deciders

/-- **The corpus log, 2026-10-24** (node1, read-only): the v6b certificate (`Scmd.Corpus.v6bCertObservation`), and
`inspect` of both releases through `Scmd.Corpus.Observable` — `Smoke/Corpus.lean` printed "matches Scmd.Corpus.v6b
record: true" and "matches Scmd.Corpus.v6a record: true", so each is recorded by reference to the record it matched.
-/
def corpusLog : List (Core.Observation Scmd.Corpus.surface) :=
  [Scmd.Corpus.v6bCertObservation,
   ⟨1, Scmd.Corpus.inspectPinned, { exit := 0, release := some Scmd.Corpus.pinnedRelease, cert := none }⟩,
   ⟨2, Scmd.Corpus.inspectBeta, { exit := 0, release := some Scmd.Corpus.betaRelease, cert := none }⟩]

/-- One observation log per external; a card's logs are its own. The defaults are the logs as they stand.
`gpu` is the IDEAL card's log: empty by ruling R-LP-2, a permanent premise (ε = 0 refutes any fp observation; the
header). Real bundles go to `gpuDiscrete`. -/
structure Logs (ι : Type) where
  corpus : List (Core.Observation Scmd.Corpus.surface) := corpusLog
  parity : List (Core.Observation Scmd.Corpus.Parity.surface) := Scmd.Corpus.Parity.parityLog
  fit : List (Core.Observation Scmd.Tok.Fit.surface) := Scmd.Tok.Fit.log20261024
  codec : List (Core.Observation Scmd.Tok.Codec.surface) := []
  view : List (Core.Observation Scmd.View.surface) := Scmd.View.buildLog20261024
  postBuild : List (Core.Observation Scmd.View.PostBuild.surface) := Scmd.View.PostBuild.log20261024
  assembly : List (Core.Observation Scmd.Assembly.External.surface) := Scmd.Assembly.External.log20261024
  verify : List (Core.Observation Scmd.Verify.surface) := []
  store : List (Core.Observation Scmd.Store.surface) := []
  /-- the run row's provenance (`Scmd.Store.runSurface`): none replayed -/
  run : List (Core.Observation Scmd.Store.runSurface) := []
  score : List (Core.Observation Scmd.Score.External.surface) := []
  floor : List (Core.Observation Scmd.Score.External.floorSurface) := []
  hosts : List (Core.Observation Hosts.surface) := Hosts.log20261024
  gate : List (Core.Observation Gate.surface) := Gate.log20261024
  repo : List (Core.Observation Repo.surface) := Repo.log20261024
  human : List (Core.Observation Core.Human.surface) := Scmd.Pressures.rulings
  gpu : Card → List (Core.Observation (Gpu.surface ι)) := fun _ => []
  gpuDiscrete : Card → List (Core.Observation Gpu.Discrete.dsurface) := fun _ => []
  treeSidecar : List (Core.Observation Scmd.Tree.Sidecar.surface) := []
  treeGold : List (Core.Observation Scmd.Tree.GoldControl.surface) := []
  treeTt : List (Core.Observation Scmd.Tree.GoldControl.ttSurface) := []
  /-- the evidenced claims' links' logs (`Evidence.EvLogs`: the Lean-literal ones recorded, the disk ones absent) -/
  ev : Evidence.EvLogs := {}

/-- The logs as they stand (2026-10-24): the read-backs of the corpus, the parity, the tokenizer fit, the view and
its post-build (commands and read-backs) and the three configuration channels; the human rulings; nothing replayed
against the codec, the assembler, either GPU External of any card, the verifier, the store, the run provenance, the
scorer, the floor or the A4 lane's registry Externals — and no answer to any pending confirmation. The evidence logs
(`ev`) hold the 2026-10-24 Lean-literal replays (eight corroborated, `StepTokensLink` refuted) and none of the disk
ones (`Evidence.disk_statuses_now`). -/
def logsNow : Logs ι := {}

def corpusExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "corpus-v6b", products := [.database], S := Scmd.Corpus.surface, actuator := Scmd.Corpus.actuator,
    observable := some Scmd.Corpus.Observable.observable, model := Scmd.Corpus.model,
    domain := Scmd.Corpus.domain, init := P.corpus, log := L.corpus }

def parityExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "corpus-parity", products := [.database], S := Scmd.Corpus.Parity.surface,
    actuator := Scmd.Corpus.Parity.actuator, observable := some Scmd.Corpus.Observable.diffObservable,
    model := Scmd.Corpus.Parity.model, domain := Scmd.Corpus.Parity.domain, init := P.parity, log := L.parity }

/-- The tokenizer fit's COMMAND External: `census`/`base`/`fit` of the recipe (`Scmd.Tok.Fit.FitLink`'s domain, the
law `fit_real` transfers through). The read-backs in the log are out of its domain. -/
def fitExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "tokenizer-fit", products := [.tokenizer], S := Scmd.Tok.Fit.surface, actuator := Scmd.Tok.Fit.actuator,
    observable := some Scmd.Tok.Observable.fitObservable, model := Scmd.Tok.Fit.model,
    domain := Scmd.Tok.Fit.commandDomain P.recipe, init := (), log := L.fit }

/-- The tokenizer artifact's READ-BACK External: `cat` of the committed `CARD.json`/`tokenizer.json` and the census
record (`Scmd.Tok.Fit.ReadBackLink`; what the hand-off reads, `Scmd.Tok.Fit.card_real`). -/
def fitReadBackExt (L : Logs ι) : Ext :=
  { name := "tokenizer-readback", products := [.tokenizer], S := Scmd.Tok.Fit.surface,
    actuator := { Scmd.Tok.Fit.actuator with id := "cat (" ++ Scmd.Tok.Fit.artifactDir ++ ")" },
    observable := some Scmd.Tok.Observable.fitObservable, model := Scmd.Tok.Fit.model,
    domain := Scmd.Tok.Fit.readBackDomain, init := (), log := L.fit }

def codecExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "tokenizer-codec", products := [.tokenizer], S := Scmd.Tok.Codec.surface,
    actuator := Scmd.Tok.Codec.actuator, observable := some Scmd.Tok.Observable.measureObservable,
    model := Scmd.Tok.Codec.model P.tok P.tokPop, domain := Scmd.Tok.Codec.domain P.tokOut, init := (),
    log := L.codec }

def viewExt (L : Logs ι) : Ext :=
  { name := "view-builder", products := [.view], S := Scmd.View.surface, actuator := Scmd.View.actuator,
    observable := some Scmd.View.Observable.observable, model := Scmd.View.model, domain := Scmd.View.domain,
    init := (), log := L.view }

/-- The post-build step's COMMAND External: `cli2 splits/cores/audit` (`Scmd.View.PostBuild.PostBuildLink`'s domain,
the law `splits_real` and `ambient500_real` transfer through). -/
def postBuildExt (L : Logs ι) : Ext :=
  { name := "view-post-build", products := [.view], S := Scmd.View.PostBuild.surface,
    actuator := Scmd.View.PostBuild.actuator, observable := some Scmd.View.PostBuild.Observable.observable,
    model := Scmd.View.PostBuild.model, domain := Scmd.View.PostBuild.commandDomain, init := (), log := L.postBuild }

/-- The post-build files' READ-BACK External: `cat` of the pinned files (`Scmd.View.PostBuild.ReadBackLink`). -/
def postBuildReadBackExt (L : Logs ι) : Ext :=
  { name := "view-post-build-readback", products := [.view], S := Scmd.View.PostBuild.surface,
    actuator := { Scmd.View.PostBuild.actuator with id := "cat (the view's post-build files)" },
    observable := some Scmd.View.PostBuild.Observable.observable, model := Scmd.View.PostBuild.model,
    domain := Scmd.View.PostBuild.readBackDomain, init := (), log := L.postBuild }

def assemblyExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "assembler", products := [.shard], S := Scmd.Assembly.External.surface,
    actuator := Scmd.Assembly.External.actuator, observable := some Scmd.Assembly.Observable.observable,
    model := Scmd.Assembly.External.model P.asm, domain := Scmd.Assembly.External.domain, init := (),
    log := L.assembly }

def verifyExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "verifier", products := [.eval], S := Scmd.Verify.surface, actuator := Scmd.Verify.actuator,
    observable := some Scmd.Verify.Observable.observable, model := Scmd.Verify.model P.W,
    domain := Scmd.Verify.domain, init := (), log := L.verify }

def storeExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "metric-store", products := [.run], S := Scmd.Store.surface, actuator := Scmd.Store.actuator,
    observable := some Scmd.Store.Observable.observable, model := Scmd.Store.model,
    domain := fun _ => true, init := P.journal, log := L.store }

/-- The run row's provenance: the index's `tokenizer_id` for a run, predicted from the launch's
`tokenizer_identity` (`Scmd.Store.RunProvenanceLink`). -/
def runExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "run-provenance", products := [.run], S := Scmd.Store.runSurface, actuator := Scmd.Store.runActuator,
    observable := some Scmd.Store.Observable.runObservable, model := Scmd.Store.runModel,
    domain := Scmd.Store.runDomain, init := P.journal, log := L.run }

def scoreExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "scorer", products := [.eval], S := Scmd.Score.External.surface, actuator := Scmd.Score.External.actuator,
    observable := some Scmd.Score.Observable.observable, model := Scmd.Score.External.model,
    domain := Scmd.Score.External.domain, init := P.campaign, log := L.score }

def floorExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "ambient-floor", products := [.eval], S := Scmd.Score.External.floorSurface,
    actuator := Scmd.Score.External.floorActuator, observable := some Scmd.Score.Observable.floorObservable,
    model := Scmd.Score.External.floorModel, domain := Scmd.Score.External.floorDomain, init := P.floor,
    log := L.floor }

def hostsExt (L : Logs ι) : Ext :=
  { name := "config-hosts", products := [.run], S := Hosts.surface, actuator := Hosts.actuator,
    observable := some Observable.hostObservable, model := Hosts.model, domain := Hosts.domain, init := (),
    log := L.hosts }

def gateExt (L : Logs ι) : Ext :=
  { name := "gate-stanza", products := [.eval], S := Gate.surface, actuator := Gate.actuator,
    observable := some Observable.gateObservable, model := Gate.model, domain := Gate.domain, init := (),
    log := L.gate }

def repoExt (L : Logs ι) : Ext :=
  { name := "repository", products := [.view, .run], S := Repo.surface, actuator := Repo.actuator,
    observable := some Observable.repoObservable, model := Repo.model, domain := Repo.domain, init := Repo.pinned,
    log := L.repo }

def humanExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "maintainer", products := [], S := Core.Human.surface, actuator := humanActuator,
    observable := some humanWords, model := Core.Human.model P.sha, domain := Scmd.Pressures.humanDomain,
    init := (), log := L.human }

/-- The ideal GPU External of card `c`. -/
def cardExt (P : Params ι) (L : Logs ι) (c : Card) : Ext :=
  gpuExt P.enum P.layout P.setup c (P.gpuInit c) (L.gpu c)

/-- The discrete GPU External of card `c`. -/
def dcardExt (P : Params ι) (L : Logs ι) (c : Card) : Ext :=
  gpuDiscreteExt P.layout P.dsetup c (P.dInit c) (L.gpuDiscrete c)

/-- The A4 lane's tree sidecar build (`ScmdReal.Tree.lane.sidecar`). -/
def sidecarExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "tree-sidecar", products := [.view], S := Scmd.Tree.Sidecar.surface,
    actuator := Scmd.Tree.Sidecar.actuator, observable := some Scmd.Tree.Observable.buildObservable,
    model := Scmd.Tree.Sidecar.model, domain := Scmd.Tree.Sidecar.domain, init := P.treeBuild, log := L.treeSidecar }

/-- The A4 lane's tree gold control (R11, `ScmdReal.Tree.lane.gold`). -/
def treeGoldExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "tree-gold-control", products := [.eval], S := Scmd.Tree.GoldControl.surface,
    actuator := Scmd.Tree.GoldControl.actuator, observable := some Scmd.Tree.Observable.goldObservable,
    model := Scmd.Tree.GoldControl.model, domain := Scmd.Tree.GoldControl.domain, init := P.treeGold,
    log := L.treeGold }

/-- The A4 lane's `tt-score` gold row (R11, `ScmdReal.Tree.lane.tt`). -/
def ttExt (P : Params ι) (L : Logs ι) : Ext :=
  { name := "tt-score", products := [.eval], S := Scmd.Tree.GoldControl.ttSurface,
    actuator := Scmd.Tree.GoldControl.ttActuator, observable := some Scmd.Tree.Observable.ttObservable,
    model := Scmd.Tree.GoldControl.ttModel, domain := Scmd.Tree.GoldControl.ttActuator.admits, init := P.treeTt,
    log := L.treeTt }

omit [Fintype ι] [DecidableEq ι] in
/-- The lane's three Externals are the lane record's pieces: same actuator ids and observable ids. -/
theorem lane_wired (P : Params ι) (L : Logs ι) :
    (sidecarExt P L).actuator.id = ScmdReal.Tree.lane.sidecar.actuator.id ∧
    (treeGoldExt P L).actuator.id = ScmdReal.Tree.lane.gold.actuator.id ∧
    (ttExt P L).actuator.id = ScmdReal.Tree.lane.tt.actuator.id := ⟨rfl, rfl, rfl⟩

/-- **The registry**: every External of the rebuild (the tokenizer fit and the post-build step each as a command
link and a read-back link; the store's step rows and its run-row provenance), the A4 lane's three, and two GPU
Externals per card (the ideal one and the discrete one). -/
def registry (P : Params ι) (L : Logs ι) : List Ext :=
  [corpusExt P L, parityExt P L, fitExt P L, fitReadBackExt L, codecExt P L, viewExt L, postBuildExt L,
   postBuildReadBackExt L, assemblyExt P L, verifyExt P L, storeExt P L, runExt P L, scoreExt P L, floorExt P L,
   hostsExt L, gateExt L, repoExt L, humanExt P L, sidecarExt P L, treeGoldExt P L, ttExt P L] ++
    cards.map (cardExt P L) ++ cards.map (dcardExt P L)

/-- The names of the registry's non-GPU Externals. -/
def externalNames : List String :=
  ["corpus-v6b", "corpus-parity", "tokenizer-fit", "tokenizer-readback", "tokenizer-codec", "view-builder",
   "view-post-build", "view-post-build-readback", "assembler", "verifier", "metric-store", "run-provenance", "scorer",
   "ambient-floor", "config-hosts", "gate-stanza", "repository", "maintainer", "tree-sidecar", "tree-gold-control",
   "tt-score"]

theorem registry_length (P : Params ι) (L : Logs ι) : (registry P L).length = 33 := rfl

/-- The registry's names, in order. -/
theorem registry_names (P : Params ι) (L : Logs ι) :
    (registry P L).map Ext.name =
      externalNames ++ cards.map (fun c => "gpu:" ++ c.host) ++ cards.map (fun c => "gpu-discrete:" ++ c.host) := rfl

/-- Every External of the registry has an Observable. -/
theorem registry_observed (P : Params ι) (L : Logs ι) : ∀ e ∈ registry P L, e.observable.isSome = true := by
  intro e he
  simp only [registry, List.mem_append, List.mem_cons, List.mem_map, List.mem_nil_iff, or_false] at he
  rcases he with (h | ⟨c, _, rfl⟩) | ⟨c, _, rfl⟩
  · rcases h with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl |
      rfl | rfl | rfl | rfl <;> rfl
  · rfl
  · rfl

omit [Fintype ι] [DecidableEq ι] in
/-- The maintainer's link is corroborated by the rulings. -/
theorem human_corroborated (P : Params ι) : (humanExt P logsNow).status = .corroborated :=
  Scmd.Pressures.rulings_status P.sha

/-! ## 5. The pressures, indexed -/

/-- Every pressure the surface states: its id, its source (an observation of the human surface, principle 5) and the
External it lives on. -/
def pressureIndex (P : Params ι) (targets : List String) : List (String × String × String) :=
  [ (Scmd.Pressures.ptrNotBlind.id, Scmd.Pressures.ptrNotBlind.source, "metric-store"),
    ((Scmd.Pressures.goldControl P.W Scmd.Score.s50Draft).id,
      (Scmd.Pressures.goldControl P.W Scmd.Score.s50Draft).source, "verifier"),
    ((Scmd.Pressures.corruptControl P.W Scmd.Score.s50Draft).id,
      (Scmd.Pressures.corruptControl P.W Scmd.Score.s50Draft).source, "verifier"),
    ((Scmd.Pressures.unverifiedBound P.W Scmd.Score.s50Draft).id,
      (Scmd.Pressures.unverifiedBound P.W Scmd.Score.s50Draft).source, "verifier"),
    ((Scmd.Pressures.drawsAtLeast P.W Scmd.Score.s50Draft targets).id,
      (Scmd.Pressures.drawsAtLeast P.W Scmd.Score.s50Draft targets).source, "verifier"),
    (Scmd.Pressures.pilotContract.id, Scmd.Pressures.pilotContract.source, "view-builder"),
    (Scmd.Pressures.corpusGreen.id, Scmd.Pressures.corpusGreen.source, "corpus-v6b"),
    (Scmd.Pressures.parity.id, Scmd.Pressures.parity.source, "corpus-parity"),
    ((Scmd.Pressures.headlineDecided Scmd.Pressures.gen1Arms).id,
      (Scmd.Pressures.headlineDecided Scmd.Pressures.gen1Arms).source, "scorer") ]

/-- The sources the index cites (they do not depend on the parameters). -/
def pressureSources : List String :=
  [Scmd.Pressures.rGapRuns016.id, Scmd.Pressures.pGold.id, Scmd.Pressures.pCorrupt.id, Scmd.Pressures.pUnverified.id,
   Scmd.Pressures.pDrawsMin.id, Scmd.Pressures.pShardVocab.id, Scmd.Pressures.pCorpusGreen.id,
   Scmd.Corpus.Parity.dB5RulingId, Scmd.Pressures.pHeadline.id]

omit [Fintype ι] [DecidableEq ι] in
theorem pressureIndex_sources (P : Params ι) (targets : List String) :
    (pressureIndex P targets).map (·.2.1) = pressureSources := rfl

omit [Fintype ι] [DecidableEq ι] in
/-- **Every pressure's source is in the human log**: a dated ruling or a pending confirmation. -/
theorem pressureIndex_sources_known (P : Params ι) (targets : List String) :
    ∀ s ∈ (pressureIndex P targets).map (·.2.1), Scmd.Pressures.knownSource s = true := by
  rw [pressureIndex_sources]
  decide

/-- The Externals the index names (they do not depend on the parameters). -/
def pressureExternals : List String :=
  ["metric-store", "verifier", "verifier", "verifier", "verifier", "view-builder", "corpus-v6b", "corpus-parity",
   "scorer"]

omit [Fintype ι] [DecidableEq ι] in
/-- Every pressure lives on a registered External. -/
theorem pressureIndex_registered (P : Params ι) (targets : List String) :
    (pressureIndex P targets).map (·.2.2) = pressureExternals ∧ ∀ n ∈ pressureExternals, n ∈ externalNames :=
  ⟨rfl, by decide⟩

/-- The status of each pressure's source, computed from the human log. -/
def pressureSourceStatuses (P : Params ι) : List Core.Status :=
  pressureSources.map (Scmd.Pressures.sourceStatus P.sha)

omit [Fintype ι] [DecidableEq ι] in
/-- The pointer and the parity rest on dated rulings (`corroborated`). The four S50 control bounds, the corpus
pressure, the shard–vocabulary contract and the headline rest on PENDING confirmations (`untested`): the UNSIGNED
draft, the package brief, and the two renderings whose words are not the maintainer's (`pShardVocab`, `pHeadline`). -/
theorem pressureSourceStatuses_now (P : Params ι) :
    pressureSourceStatuses P =
      [.corroborated, .untested, .untested, .untested, .untested, .untested, .untested, .corroborated,
       .untested] := by
  have hr := Scmd.Pressures.ruling_sources_corroborated P.sha
  have hp := Scmd.Pressures.pending_untested P.sha
  simp only [pressureSourceStatuses, pressureSources, List.map]
  rw [hr _ (by decide), hp _ (by decide), hp _ (by decide), hp _ (by decide), hp _ (by decide), hp _ (by decide),
    hp _ (by decide), hr _ (by decide), hp _ (by decide)]

/-! ## 6. The plan: Part VII's product flow -/

/-- A stage of the gen-1 pipeline. -/
inductive Stage
  | release | tokenizer | view | postBuild | assembly | train | draw | verify | score
  deriving Repr, DecidableEq

/-- The product each stage produces (Part VII). The post-build step writes the view's split, core and population
files; the assembly is the per-epoch shard (`Scmd.Assembly` runs inside the training process, so the v6 "shard" is the
view read through the assembly). -/
def Stage.product : Stage → Product
  | .release => .database
  | .tokenizer => .tokenizer
  | .view => .view
  | .postBuild => .view
  | .assembly => .shard
  | .train => .run
  | .draw => .eval
  | .verify => .eval
  | .score => .eval

/-- The Externals a stage acts on, by registry name; `"gpu"` / `"gpu-discrete"` are whichever card's two Externals
(`"gpu:<host>"`, `"gpu-discrete:<host>"`) the stage is launched on. The A4 lane's sidecar is part of the view stage,
its two R11 controls of the score stage. Every stage has at least one. -/
def Stage.externals : Stage → List String
  | .release => ["corpus-v6b", "corpus-parity"]
  | .tokenizer => ["tokenizer-fit", "tokenizer-readback", "tokenizer-codec"]
  | .view => ["view-builder", "repository", "tree-sidecar"]
  | .postBuild => ["view-post-build", "view-post-build-readback"]
  | .assembly => ["assembler"]
  | .train => ["gpu", "gpu-discrete", "metric-store", "run-provenance", "config-hosts", "repository"]
  | .draw => ["gpu", "gpu-discrete", "config-hosts"]
  | .verify => ["verifier"]
  | .score => ["scorer", "ambient-floor", "gate-stanza", "tree-gold-control", "tt-score"]

/-- The first External a stage acts on (the round-1 field, kept). -/
def Stage.external (s : Stage) : Option String := s.externals.head?

/-- The plan, in flow order. -/
def plan : List Stage := [.release, .tokenizer, .view, .postBuild, .assembly, .train, .draw, .verify, .score]

/-- **Every stage acts on registered Externals** (a card's two for `"gpu"`/`"gpu-discrete"`), and on at least one. -/
theorem stage_externals_registered :
    ∀ s ∈ plan, s.externals.isEmpty = false ∧
      ∀ n ∈ s.externals, n = "gpu" ∨ n = "gpu-discrete" ∨ n ∈ externalNames := by decide

/-- The flow check: stage `k`'s upstream products are among the products of stages `< k`. -/
def flowForward (p : List Stage) : Bool :=
  (List.range p.length).all fun k =>
    (upstream ((p.getD k .release).product)).all fun q => ((p.take k).map Stage.product).contains q

/-- **The plan follows Part VII's flow.** -/
theorem plan_flow : flowForward plan = true := by decide

/-- The plan produces every product. -/
theorem plan_covers (q : Product) : q ∈ plan.map Stage.product := by
  cases q <;> decide

/-- Only the database is scmd-bench's; every stage after it is LeanDLLM's (row 7(vi)). -/
theorem plan_owners : (plan.map fun s => SCMDB.Constitution.owner s.product) =
    [.scmdBench, .leanDLLM, .leanDLLM, .leanDLLM, .leanDLLM, .leanDLLM, .leanDLLM, .leanDLLM, .leanDLLM] := rfl

/-- **The headline rests on the release** (LC.ST.01, `eval_rests_on_database`): a passed eval authorised stage by
stage needs a passed database, tokenizer and shard. -/
theorem headline_rests_on_release (passed : Product → Prop) (hrun : passed .run) (hview : passed .view)
    (hstage : ∀ p, passed p → SCMDB.Constitution.Authorised passed p) :
    passed .database ∧ passed .tokenizer ∧ passed .shard :=
  SCMDB.Constitution.eval_rests_on_database passed hrun hview hstage

/-! ### The typed hand-offs -/

/-- The gate files as `47b70ba` holds them, restricted to what an S50 score reads: `config/gates.toml` holds no S50
stanza (`Scmd.Score.External.s50_not_in_default`; its 48 other stanzas are not S50's and are omitted), and the
UNSIGNED draft holds the draft stanza. src: config/gates.toml, doc/v6-gates-draft-2026-10-19.toml @ 47b70ba -/
def gateFiles47b70ba : List (String × Scmd.Score.External.GateFile) :=
  [(Scmd.Score.External.defaultGatesPath, []),
   (Scmd.Score.External.draftGatesPath, [("S50", Scmd.Score.External.s50DraftStanza)])]

/-- The stanza a score command reads from gate files `gs`: `[<stage>.thresholds]` of the file its `--gates` names
(the default when empty) — `Scmd.Score.External.stanzaAt` on those files. `none` is `_gate`'s refusal (exit 1). -/
def stanzaRead (gs : List (String × Scmd.Score.External.GateFile)) (cmd : Scmd.Score.External.ScoreCmd) :
    Option Scmd.Score.External.Stanza :=
  (gs.lookup (Scmd.Score.External.gatePath cmd.gates)).bind (·.lookup cmd.stage)

/-- `stanzaRead` is the scorer model's own `stanzaAt`, at a campaign holding those gate files. -/
theorem stanzaRead_eq (c : Scmd.Score.External.Campaign) (cmd : Scmd.Score.External.ScoreCmd) :
    stanzaRead c.gateFiles cmd = Scmd.Score.External.stanzaAt c cmd.gates cmd.stage := rfl

/-- At `47b70ba` the default S50 command (no `--gates`) reads no stanza; `--gates <the draft>` reads the draft's. -/
theorem stanzaRead_47b70ba :
    stanzaRead gateFiles47b70ba { stage := "S50" } = none ∧
    stanzaRead gateFiles47b70ba { stage := "S50", gates := Scmd.Score.External.draftGatesPath } =
      some Scmd.Score.External.s50DraftStanza := by decide +kernel

/-- The S50 score command that reads the draft stanza: `v5e-score --gates doc/v6-gates-draft-2026-10-19.toml --stage
S50` (the only file holding S50 at `47b70ba`; the other flags are the orchestrator's). -/
def s50ScoreCmd : Scmd.Score.External.ScoreCmd := { stage := "S50", gates := Scmd.Score.External.draftGatesPath }

/-- What crosses the stage boundaries: the release's identity; the tokenizer card the fit wrote (`CARD.json`); the
view spec and the manifest its build wrote; the post-build's `splits.json` and core list; the shard header the
assembler reads; the training launch; the draw launch; the release and pins the verifier checks; the scorer's
thresholds, the score command and the gate files it reads, and the stanza it is expected to read; and the arm the
launch is scored as. -/
structure Handoff where
  release : String
  card : Scmd.Tok.Fit.Card := Scmd.Tok.Fit.pinnedCard
  spec : Scmd.View.Spec
  manifest : Scmd.View.Manifest
  splits : Scmd.View.PostBuild.SplitsObs := Scmd.View.PostBuild.pinnedSplits
  core : Scmd.View.PostBuild.CoreObs := Scmd.View.PostBuild.pinnedAmbient500
  header : Scmd.View.ShardHeader := Scmd.Assembly.External.pinnedHeader
  launch : Gpu.Launch
  draw : Gpu.DrawLaunch
  verifyRelease : String := ""
  verifyPins : Scmd.Verify.OraclePins := default
  thresholds : Scmd.Score.S50Thresholds
  stanza : Scmd.Score.External.Stanza := Scmd.Score.External.s50DraftStanza
  arm : String := "a0"
  /-- the `v5e-score` command the campaign is scored with -/
  score : Scmd.Score.External.ScoreCmd := s50ScoreCmd
  /-- the gate files that command can name -/
  gates : List (String × Scmd.Score.External.GateFile) := gateFiles47b70ba

/-- The scorer's thresholds agree with the stanza's on every validity and decision bound. -/
def thresholdsAgree (a b : Scmd.Score.S50Thresholds) : Bool :=
  a.drawsPerTarget == b.drawsPerTarget && a.drawsMin == b.drawsMin && a.unverifiedFracMax == b.unverifiedFracMax &&
  a.goldAcceptFracMin == b.goldAcceptFracMin && a.corruptAcceptedMax == b.corruptAcceptedMax &&
  a.minAbsGain == b.minAbsGain && a.decisionCi == b.decisionCi && a.holm == b.holm

/-- **The run row's tokenizer provenance**: the `tokenizer_id` the run row records (`tokenizer_identity` of the
launch's `data.tokenizer` key, `Scmd.Store.tokenizerIdentity`) is the card's (`key:<id[:16]>`). Python's
`tokenizer_identity` hashes the committed DEFAULT artifact of the key, not the view's, so this fails for every
gen-1 run at `47b70ba` (`Scmd.Pressures.runTokenizerHandoff_fails`). src: scmd/train/run.py:2290-2300, 2412;
scmd/train/v5e.py:180-205 -/
def Handoff.provenanceOk (h : Handoff) : Bool :=
  Scmd.Store.tokenizerIdentity h.launch.tokenizerKey ==
    some (Scmd.Store.recordedTokenizerId h.card.key h.card.tokenizerId)

/-- **The hand-off checks, one per boundary**: the eight boundaries of the flow (`plan`), train → score, and the run
row's provenance (tokenizer → train).
* release → tokenizer: the card's census read the release (`database.database_id`);
* tokenizer → view: card → manifest → spec key name one tokenizer (`Scmd.View.tokHandoffOk`), the view pins the
  release by id (`view_pins_database`) and the manifest is of it;
* view → post-build: `splits.json` covers the manifest's rows; the core list was built on this view and release;
* post-build → assembly: the launch's split names are the file's, its trainable count is the file's (`identity`),
  its core list is the file (`resolve_arm`), and the shard header the assembler reads is the manifest's;
* assembly → train: the run reads that manifest by its id, under the card's tokenizer key, and every pre-launch guard
  admits it;
* train → draw: the draw loads this run's config, is admitted, is not a control and is the S50 sampler;
* draw → verify: the verifier runs on the draw's `--release`, its pins pass `check_pins` and name the release;
* verify → score: the score command is at `--stage S50` and reads the expected stanza from the file its `--gates`
  names (`stanzaRead`; `_gate` refuses otherwise, `Scmd.Score.External.no_stanza_refused`), the scorer's thresholds
  are the stanza's, and the draw budget meets `draws_min`;
* train → score: the launch's `run.tier` is a key of the stanza's `arms_by_tier`, naming the arm, one of `arms`
  (`label_jobs`; else `ScoreError`, exit 1: `Scmd.Score.External.unlabelled_job_refused`; at 47b70ba the A0 job was
  so refused, `a0_handoff_refused_47b70ba`);
* tokenizer → train: the run row records the card's tokenizer id (`Handoff.provenanceOk`).
src: scmd/data/view/build2.py:200-262, scmd/train/v5e.py:208-298, 317-364, 697-786, scmd/data/view/shard2.py:266-277,
scmd/eval/v5e_cli.py:57-67, 1126, 1263-1394, scmd/lean/v5e_verify.py:596-649, scmd/eval/v5e_score.py:239-297,
scmd/train/run.py:2290-2300 -/
def Handoff.checks (h : Handoff) : List ((Stage × Stage) × Bool) :=
  [ ((.release, .tokenizer), h.card.databaseId == h.release),
    ((.tokenizer, .view),
      Scmd.View.tokHandoffOk h.card h.manifest h.spec.tokenizerKey && h.spec.databaseId == h.release &&
        h.manifest.databaseId == h.spec.databaseId),
    ((.view, .postBuild),
      h.splits.nRows == h.manifest.nExamples && h.core.viewId == h.manifest.viewId &&
        h.core.databaseId == h.spec.databaseId),
    ((.postBuild, .assembly),
      Scmd.View.PostBuild.splitNamesOk h.launch.population.split h.splits &&
        h.launch.viewSplits == h.splits.splits && Scmd.View.PostBuild.identityOk h.launch.viewTrainable h.splits &&
        h.launch.coreList.all (fun c => c.arm == h.core.arm && c.nConstants == h.core.nConstants &&
          c.sourceDatabaseId == h.core.databaseId) &&
        decide (h.header = h.manifest.header)),
    ((.assembly, .train),
      decide (h.launch.manifest = h.manifest) && h.launch.viewId == h.manifest.viewId &&
        Scmd.View.tokHandoffOk h.card h.manifest h.launch.tokenizerKey && h.launch.admits),
    ((.train, .draw),
      h.draw.config == h.launch.config && h.draw.admits && !h.draw.gold && decide (h.draw.cfg = Gpu.DrawCfg.s50)),
    ((.draw, .verify),
      h.draw.release == h.verifyRelease && h.verifyPins.ok && h.verifyPins.releaseDatabaseId == h.release),
    ((.verify, .score),
      h.score.stage == "S50" && decide (stanzaRead h.gates h.score = some h.stanza) &&
        thresholdsAgree h.stanza.θ h.thresholds && decide (h.thresholds.drawsMin ≤ h.draw.n)),
    ((.train, .score),
      h.stanza.armsByTier.lookup h.launch.tierLabel == some h.arm && h.stanza.arms.contains h.arm),
    ((.tokenizer, .train), h.provenanceOk) ]

/-- The hand-offs agree: every boundary's check holds. -/
def Handoff.ok (h : Handoff) : Bool := h.checks.all (·.2)

/-- **The checks cover every stage boundary**: each consecutive pair of the plan, train → score, and the
provenance. -/
theorem handoff_covers_plan (h : Handoff) :
    h.checks.map Prod.fst = plan.zip plan.tail ++ [(.train, .score), (.tokenizer, .train)] := rfl

/-- The provenance check, for the pinned card and a `cst2k` launch, is exactly
`Scmd.Pressures.runTokenizerHandoffOk` — which fails at `47b70ba`. -/
theorem provenanceOk_pinned (h : Handoff) (hc : h.card = Scmd.Tok.Fit.pinnedCard)
    (hk : h.launch.tokenizerKey = "cst2k") : h.provenanceOk = Scmd.Pressures.runTokenizerHandoffOk := by
  simp only [Handoff.provenanceOk, hc, hk, Scmd.Pressures.runTokenizerHandoffOk]
  rfl

theorem provenanceOk_pinned_false (h : Handoff) (hc : h.card = Scmd.Tok.Fit.pinnedCard)
    (hk : h.launch.tokenizerKey = "cst2k") : h.provenanceOk = false := by
  rw [provenanceOk_pinned h hc hk]; exact Scmd.Pressures.runTokenizerHandoff_fails

/-- A failing check fails the hand-off. -/
theorem Handoff.ok_false_of (h : Handoff) {k : Stage × Stage} (hk : (k, false) ∈ h.checks) : h.ok = false := by
  cases hok : h.ok with
  | false => rfl
  | true =>
    have := List.all_eq_true.mp hok _ hk
    simp at this

/-- An agreeing hand-off's launch passes every pre-launch guard. -/
theorem Handoff.ok_admits (h : Handoff) (hok : h.ok = true) : h.launch.admits = true := by
  have hm : ((Stage.assembly, Stage.train),
      decide (h.launch.manifest = h.manifest) && h.launch.viewId == h.manifest.viewId &&
        Scmd.View.tokHandoffOk h.card h.manifest h.launch.tokenizerKey && h.launch.admits) ∈ h.checks := by
    simp [Handoff.checks]
  have := List.all_eq_true.mp hok _ hm
  simp only [Bool.and_eq_true] at this
  exact this.2

/-- The S50 draw of a gen-1 run: 160 draws per target (`draws_per_target`) in batches of 32 (`draw_batch`) with the
`l1seq` sampler at 512 steps (`Gpu.DrawCfg.s50`, sequential: `Gpu.s50_sequential`). The seeds are the CLI's defaults
(`--draw-seed 1`, `--load-seed 20261004`, `--load-epoch 0`), because the draft pins neither; `run`, `release` and
`out` are placeholders (the draft's allocation is the orchestrator's). `--stage` is the CLI's default `S43f`, whose
`draw_hosts` are `node1`, `jiaming-US-Desktop-Infinite-RS`, `ws-rtx5080-top` (`Gpu.stageDrawHosts_S43f`): a draw
at `--stage S50` is refused at `47b70ba` (`Gpu.stageDrawHosts_S50`: `config/gates.toml` has no S50 stanza, and the
draw CLI has no `--gates`). The host is `node1` here; the plan sets each arm's to its draw card's (`flatArm`).
src: doc/v6-gates-draft-2026-10-19.toml:138-150; scmd/eval/v5e_cli.py:54, 193-202, 1331-1333 -/
def s50Draw : Gpu.DrawLaunch where
  config := "configs/pilot40m-v6-none.toml"
  run := "<run_id>"
  step := 0
  release := "<release>"
  out := "<out>"
  n := 160
  batch := 32
  drawSeed := 1
  loadSeed := 20261004
  loadEpoch := 0
  cfg := Gpu.DrawCfg.s50
  gold := false

/-- The S50 draw of an arm's run, from the arm's config. -/
def s50DrawOf (config : String) : Gpu.DrawLaunch := { s50Draw with config }

/-- **A slice's positive control** (`controls/<slice>/gold`, `load_controls`, `v5e_cli.py:1075-1110`): `v5e-draw
--gold` over the slice's population (`--population-key <slice>`), from the control arm's config (a0's: a control
decodes the VIEW's gold, the same for every flat text arm, `v5e_cli.py:365-366, 1076-1079`), at the draws' eval load
(`--load-seed`, `--load-epoch`), with no `--run` (a control loads no weights), on `--device cpu` (the CLI's default,
`v5e_cli.py:1275`: there is no forward, and a CPU job is bound by the stanza only, `Gpu.draw_hostOk_cpu`). -/
def s50GoldControl (slice : String) : Gpu.DrawLaunch :=
  { s50Draw with populationKey := slice, out := "<campaign>/controls/" ++ slice ++ "/gold", run := "", gold := true,
                 device := "cpu" }

/-- **A slice's negative control** (`controls/<slice>/corrupt`): `v5e-draw --gold-corrupt K`, otherwise as the gold
control. The draft pins no `K`: a parameter of the plan. -/
def s50CorruptControl (slice : String) (k : Nat) : Gpu.DrawLaunch :=
  { s50Draw with populationKey := slice, out := "<campaign>/controls/" ++ slice ++ "/corrupt", run := "",
                 goldCorrupt := k, device := "cpu" }

/-- The positive control passes every draw guard, on every slice and host. -/
theorem s50GoldControl_admits (slice host : String) : ({ s50GoldControl slice with host } : Gpu.DrawLaunch).admits = true := by
  have e : ({ s50GoldControl slice with host } : Gpu.DrawLaunch).admits = (s50GoldControl "").admits := rfl
  rw [e]; decide

/-- The negative control passes every draw guard at any `K ≥ 1`, on every slice and host. -/
theorem s50CorruptControl_admits (slice host : String) (k : Nat) :
    ({ s50CorruptControl slice (k + 1) with host } : Gpu.DrawLaunch).admits = true := by
  have e : ({ s50CorruptControl slice (k + 1) with host } : Gpu.DrawLaunch).admits = (s50CorruptControl "" 1).admits :=
    rfl
  rw [e]; decide

/-- `--gold-corrupt 0` is not a control: it is a model draw with no `--run`, refused (`load_eval_model`). -/
theorem s50CorruptControl_zero_refused (slice : String) : (s50CorruptControl slice 0).admits = false := by
  have e : (s50CorruptControl slice 0).admits = (s50CorruptControl "" 0).admits := rfl
  rw [e]; decide

/-- The controls' argv: `--gold` / `--gold-corrupt K`, no `--run`, `--device cpu`. -/
theorem s50Control_argv :
    (s50GoldControl "mathlib").argv.contains "--gold" = true ∧ (s50GoldControl "mathlib").argv.contains "--run" = false ∧
    (s50CorruptControl "mathlib" 3).argv.contains "--gold-corrupt" = true ∧
    (s50CorruptControl "mathlib" 3).argv.contains "--run" = false ∧ (s50GoldControl "mathlib").argv.contains "cpu" = true := by
  decide

/-- The hand-off of one flat arm (`mk` its resolved launch), on a host listing `hostTiers`, from a release whose
`database_id` is `release`; the verifier checks the draw's release against the release's own pins. -/
def armHandoff (arm : String) (mk : List String → Gpu.Launch) (release : String) (hostTiers : List String) :
    Handoff where
  release := release
  spec := Scmd.View.v6aEncode
  manifest := Scmd.View.v6aEncodeManifest
  launch := mk hostTiers
  draw := s50DrawOf (mk hostTiers).config
  verifyRelease := s50Draw.release
  verifyPins := Scmd.Verify.OraclePins.forRelease release
  thresholds := Scmd.Score.s50Draft
  arm := arm
  score := s50ScoreCmd

/-- The gen-1 (A0) hand-off on a host listing `hostTiers`, from a release whose `database_id` is `release`. -/
def gen1Handoff (release : String) (hostTiers : List String) : Handoff :=
  armHandoff "a0" Gpu.pilotLaunch release hostTiers

/-- The A0 draw is `s50Draw` itself. -/
theorem gen1Handoff_draw (r : String) (hs : List String) : (gen1Handoff r hs).draw = s50Draw := rfl

/-- **The chain breaks at the tokenizer on the v6b release.** The gen-1 card and view pin `v6a-59a84fd0…`, so they
do not consume the v6b release `2a5b22d5…` the certificate is of, whatever host the run is on: the two meet only
through the parity. -/
theorem gen1_breaks_at_view (hostTiers : List String) :
    (gen1Handoff Scmd.Corpus.pinnedDatabaseId hostTiers).ok = false := by
  apply Handoff.ok_false_of (k := (.release, .tokenizer))
  have h : (Scmd.Tok.Fit.pinnedCard.databaseId == Scmd.Corpus.pinnedDatabaseId) = false := by decide +kernel
  have : (gen1Handoff Scmd.Corpus.pinnedDatabaseId hostTiers).checks.head? =
      some ((.release, .tokenizer), Scmd.Tok.Fit.pinnedCard.databaseId == Scmd.Corpus.pinnedDatabaseId) := rfl
  rw [h] at this
  exact List.mem_of_mem_head? this

/-- **Which hand-offs hold today, for A0** — from the release the view pins, on a host listing the A0 config's own
label `pilot40m-v6-none` (none does today), scored with `--gates` naming the draft (`s50ScoreCmd`):
* the eight boundaries of the flow HOLD — release → tokenizer → view → post-build → assembly → train → draw (on
  node1, inside `S43f`'s `draw_hosts`) → verify → score (the draft stanza is read, its thresholds are the scorer's,
  `draws_min = 33 ≤ 160`);
* train → score HOLDS: the pinned A0 launch's `run.tier` is `pilot40m-v6-none`, which the fixed WP-O draft's
  `arms_by_tier` names `a0` (`Scmd.Score.External.a0RunTier_in_draft`, `a0_handoff_label`; under the 47b70ba draft it
  was the placeholder `pilot40m-v6-a0`, `a0RunTier_not_in_draft_47b70ba`, and `v5e-score` refused);
* the run row's provenance FAILS: the run would record `cst2k:e0e67e4c7047112c` (the committed default artifact),
  not the view's `cst2k:1fe53b24973496ab` (`provenanceOk_pinned_false`). -/
theorem gen1_beta_ok :
    (gen1Handoff Scmd.Corpus.gen1ViewDatabaseId ["pilot40m-v6-none"]).checks.map Prod.snd =
      [true, true, true, true, true, true, true, true, true, false] := by decide +kernel

/-- **Without `--gates`, verify → score fails as well**: the default S50 command reads `config/gates.toml`, which
holds no S50 stanza at `47b70ba` (`Scmd.Score.External.default_gates_refused`). -/
theorem gen1_default_gates_fails :
    ({ gen1Handoff Scmd.Corpus.gen1ViewDatabaseId ["pilot40m-v6-none"] with score := { stage := "S50" } } :
      Handoff).checks.map Prod.snd = [true, true, true, true, true, true, true, false, true, false] := by
  decide +kernel

/-- …so the A0 hand-off as a whole fails today — at the provenance alone, since the fixed draft labels A0 (the name
is round 7's, when it also failed at the scorer). -/
theorem gen1_beta_score_fails : (gen1Handoff Scmd.Corpus.gen1ViewDatabaseId ["pilot40m-v6-none"]).ok = false := by
  decide +kernel

/-- **A1's hand-off holds at every boundary but the provenance** on a host listing `pilot40m-v6-a1`: its `run.tier`
is the draft's `a1` key, and its run row would record the default artifact's tokenizer id. -/
theorem a1_handoff_ok :
    (armHandoff "a1" Gpu.a1Launch Scmd.Corpus.gen1ViewDatabaseId ["pilot40m-v6-a1"]).checks.map Prod.snd =
      [true, true, true, true, true, true, true, true, true, false] := by decide +kernel

/-- …so A1's hand-off as a whole fails today, at the provenance alone. -/
theorem a1_handoff_fails_provenance :
    (armHandoff "a1" Gpu.a1Launch Scmd.Corpus.gen1ViewDatabaseId ["pilot40m-v6-a1"]).ok = false := by
  decide +kernel

/-- **A8's holds at every boundary but the provenance**: its `run.tier` is `pilot40m-v6-curriculum`, which the fixed
WP-O draft's `arms_by_tier` names `a8` (under the 47b70ba draft the key was the placeholder `pilot40m-v6-a8` and
train → score failed; the name is round 7's). -/
theorem a8_handoff_score_fails :
    (armHandoff "a8" Gpu.a8Launch Scmd.Corpus.gen1ViewDatabaseId ["pilot40m-v6-curriculum"]).checks.map Prod.snd =
      [true, true, true, true, true, true, true, true, true, false] := by decide +kernel

/-- On every registered card the gen-1 hand-off is refused at the launch. -/
theorem gen1_refused_on_cards : ∀ c ∈ cards, (gen1Handoff Scmd.Corpus.gen1ViewDatabaseId c.tiersAllowed).ok = false := by
  intro c hc
  have h := pilotV6_refused_on_every_card c hc
  cases hok : (gen1Handoff Scmd.Corpus.gen1ViewDatabaseId c.tiersAllowed).ok with
  | false => rfl
  | true =>
    have := Handoff.ok_admits _ hok
    simp only [gen1Handoff, armHandoff] at this
    rw [h] at this
    cases this

/-! ## 7. The headline: its plan, the links it uses, its tier -/

/-- How one S50 arm runs.
* `flat`: a v6 arm (A0, A1, A8): its training launch, the S50 draw from its run, the checkpoint file that draw loads
  and the population names it draws — instructions of the GPU surface, sent to the arm's cards.
* `tree`: the A4 arm: its training launch (`none`: the draft's `pilot40m-v6-a4` tier has no config at `47b70ba`,
  `Scmd.Tree.Launch.a4_has_no_config`; a `TreeLaunch` is on no GPU surface either way), and its `--sampler tree`
  draw with its tree arguments, the checkpoint value and the population — an instruction of the GPU surface
  (`ScmdReal.Tree.withTree`), sent to the arm's draw card, whose admitted form no GPU model predicts
  (`ScmdReal.Tree.tree_draw_out_of_gpu_domain`; the checkpoint value is therefore never read by a model). -/
inductive ArmRun (ι : Type)
  | flat (train : Gpu.Launch) (draw : Gpu.DrawLaunch) (ck : Gpu.Checkpoint ι) (targets : List String)
  | tree (train : Option ScmdReal.Tree.TreeLaunch) (draw : Gpu.DrawLaunch) (args : Scmd.Tree.Launch.TreeDrawArgs)
      (ck : Gpu.Checkpoint ι) (targets : List String)

/-- One S50 arm of the headline: its name, how it runs, and the cards it is allocated to (one per arm; the draft's
`draw_hosts` is a placeholder, so the allocation is a parameter). -/
structure ArmPlan (ι : Type) where
  arm : String
  run : ArmRun ι
  trainCard : Card
  drawCard : Card

/-- **One slice's text controls** (`controls/<slice>/{gold,corrupt}`): the `v5e-draw --gold` and `--gold-corrupt K`
jobs over the slice's population names, sent to `card` — instructions of the GPU surface whose model reads no
checkpoint (`ck` is only the value the instruction carries, `Gpu.control_reads_no_checkpoint`). -/
structure ControlPlan (ι : Type) where
  slice : String
  gold : Gpu.DrawLaunch
  corrupt : Gpu.DrawLaunch
  ck : Gpu.Checkpoint ι
  targets : List String
  card : Card

/-- The S50 headline as a plan: the view the runs read, every arm, and every slice's text controls. -/
structure Headline (ι : Type) where
  spec : Scmd.View.Spec
  arms : List (ArmPlan ι)
  controls : List (ControlPlan ι) := []

/-- Which text control a draw launch is (`--gold` wins, as in `cmd_v5e_draw`); a model draw is none. -/
def drawControlKind (l : Gpu.DrawLaunch) : Option Scmd.Score.External.ControlKind :=
  if l.gold then some .gold else if l.goldCorrupt ≠ 0 then some .corrupt else none

/-- **The kind `Score.External.CampaignIsObservedClaim` reads off a GPU observation**: its instruction's control kind
(a training launch is none). -/
def obsControlKind (x : Core.Observation (Gpu.surface ι)) : Option Scmd.Score.External.ControlKind :=
  match x.input with
  | .draw l _ _ => drawControlKind l
  | .train _ _ => none

omit [Fintype ι] [DecidableEq ι] in
/-- A launch has a control kind exactly when it is a control job. -/
theorem drawControlKind_isSome (l : Gpu.DrawLaunch) : (drawControlKind l).isSome = l.control := by
  unfold drawControlKind Gpu.DrawLaunch.control
  by_cases hg : l.gold = true
  · simp [hg]
  · by_cases hk : l.goldCorrupt = 0 <;> simp [hg, hk]

/-- **A control observation on a card is its control records**: under the card's ideal link, an admitted control job
the model follows comes back as `Gpu.Setup.controlRecords` — the records the scorer's control limbs count
(`Score.External.controls_observed`). -/
theorem control_observed_on_card {S : Gpu.Setup ι} {c : Card} {E : Core.External (Gpu.surface ι)}
    {R : E.State → Optim.OptState ι → Prop} (hL : cardLink S c E R) {s s' : E.State} {ms : Optim.OptState ι}
    {l : Gpu.DrawLaunch} {ck : Gpu.Checkpoint ι} {keys : List String} {o : Gpu.Obs ι} (ha : l.admits = true)
    (hc : l.control = true) (hf : S.controlFollowed l keys = true) (hh : l.host = c.hostname) (hR : R s ms)
    (hstep : E.step s (.draw l ck keys) o s') :
    o = .controlled 0 (S.controlRecords l keys) := by
  have hD : cardDomain S c (.draw l ck keys) = true := by
    simp [cardDomain, Gpu.control_domain_iff S l ha hc, hf, hh]
  have h := (hL s ms _ o s' hD hR hstep).1
  have h0 := Gpu.model0_exact S _ _ _ h
  rw [← h0]
  exact Gpu.control_predict S l ha hc ck keys ms

/-- **The headline's certificate** — the proof: a non-empty S50 score plan that resolves the headline pressure in the
scorer's model at the campaign (`Core.Resolves`, kernel-checked, resting on no law). -/
structure HeadlineCert (P : Params ι) where
  plan : List Scmd.Score.External.ScoreCmd
  nonempty : plan ≠ []
  resolves : Core.Resolves (Scmd.Pressures.headlineDecided Scmd.Pressures.gen1Arms) P.campaign plan

/-- The proof's tier: `kernel` with a certificate, `open` without one (nothing has been proved of the plan). -/
def proofTier {P : Params ι} : Option (HeadlineCert P) → Core.Tier
  | some _ => .kernel
  | none => .open

omit [Fintype ι] [DecidableEq ι] in
/-- **History (the 47b70ba draft)**: under the 47b70ba draft stanza no certificate exists once the campaign holds a
job of the pinned A0 launch (`Scmd.Pressures.headline_unresolved_under_draft_47b70ba`: that draft labelled no A0
run). The FIXED WP-O draft (`Scmd.Score.External.s50DraftStanza`) labels A0 (`Scmd.Score.External.a0_handoff_label`),
so this obstruction is gone; whether a certificate exists under it is not decided here. -/
theorem no_cert_under_draft_47b70ba (P : Params ι)
    (hst : ∀ st ∈ P.campaign.s50Stanzas, st = Scmd.Score.External.s50DraftStanza47b70ba)
    {j : Scmd.Score.External.Job} (hj : j ∈ P.campaign.jobs) (ht : j.runTier = some Scmd.Score.External.a0RunTier)
    (hpop : j.populationSha = none ∨ j.populationSha = some P.campaign.popSha) : IsEmpty (HeadlineCert P) :=
  ⟨fun c => Scmd.Pressures.headline_unresolved_under_draft_47b70ba _ _ _ hst hj ht hpop c.plan c.nonempty c.resolves⟩

/-! ### Uses: an External and the instructions the headline sends it -/

/-- **How the headline uses one registered External**: the External, and the instructions the plan sends it —
`some is`, checked against the link's domain, or `none` where they are produced at run time and no pinned value
exists to check (verification requests from the draws, the assembler's loads inside training, the store's queries,
the floor's command). -/
structure Use where
  ext : Ext
  plan : Option (List ext.S.Input)

/-- The plan lies inside the link's domain (`Core.Resolves`' first conjunct, per External). `none` is not shown. -/
def Use.covered (u : Use) : Bool :=
  match u.plan with
  | some is => is.all u.ext.domain
  | none => false

/-- **What one use contributes**: the link's computed status, and `.untested` when the plan is not shown inside the
link's domain — `Core.classify` drops an out-of-domain observation, so the link promises nothing there. -/
def Use.statuses (u : Use) : List Core.Status :=
  u.ext.status :: (if u.covered then [] else [.untested])

theorem Use.status_mem (u : Use) : u.ext.status ∈ u.statuses := List.mem_cons_self ..

theorem Use.untested_of_uncovered (u : Use) (h : u.covered = false) : .untested ∈ u.statuses := by
  simp [Use.statuses, h]

theorem Use.mem_statuses {u : Use} {s : Core.Status} (h : s ∈ u.statuses) : s = u.ext.status ∨ s = .untested := by
  simp only [Use.statuses, List.mem_cons] at h
  rcases h with h | h
  · exact Or.inl h
  · split at h
    · cases h
    · simp at h; exact Or.inr h

/-- The read-back plans: what the headline consumes of each read-back External is exactly the pinned artefact
those read-backs observed (the corpus records, the parity diffs, the committed tokenizer, the pinned view build,
its post-build files, the three configuration files). -/
def corpusPlan : List Scmd.Corpus.surface.Input := corpusLog.map (·.input)
def parityPlan : List Scmd.Corpus.Parity.surface.Input := Scmd.Corpus.Parity.parityLog.map (·.input)
def fitPlan : List Scmd.Tok.Fit.surface.Input := Scmd.Tok.Fit.log20261024.map (·.input)
/-- The tokenizer COMMANDS the headline rests on: the census and the fit as they ran (the log's first two). -/
def fitCommandPlan : List Scmd.Tok.Fit.surface.Input := fitPlan.take 2
/-- The tokenizer read-backs: `CARD.json`, `tokenizer.json`, `census.json` (the log's last three). -/
def fitReadBackPlan : List Scmd.Tok.Fit.surface.Input := fitPlan.drop 2
def viewPlan : List Scmd.View.surface.Input := Scmd.View.buildLog20261024.map (·.input)
def postBuildPlan : List Scmd.View.PostBuild.surface.Input := Scmd.View.PostBuild.log20261024.map (·.input)
/-- The post-build COMMANDS: `splits`, `cores --recipe ambient500`, `audit` (the log's first three). -/
def postBuildCommandPlan : List Scmd.View.PostBuild.surface.Input := postBuildPlan.take 3
/-- The post-build read-backs (the log's last five). -/
def postBuildReadBackPlan : List Scmd.View.PostBuild.surface.Input := postBuildPlan.drop 3

/-- The gen-1 tokenizer commands are inside the command law's domain at the gen-1 recipe, and the read-backs inside
the read-back law's; the same holds for the post-build files. -/
theorem readBack_plans_covered :
    fitCommandPlan.all (Scmd.Tok.Fit.commandDomain Scmd.Tok.Fit.gen1Recipe) = true ∧
    fitReadBackPlan.all Scmd.Tok.Fit.readBackDomain = true ∧
    postBuildCommandPlan.all Scmd.View.PostBuild.commandDomain = true ∧
    postBuildReadBackPlan.all Scmd.View.PostBuild.readBackDomain = true := by decide +kernel
def hostsPlan : List Hosts.surface.Input := Hosts.log20261024.map (·.input)
def gatePlan : List Gate.surface.Input := Gate.log20261024.map (·.input)
def repoPlan : List Repo.surface.Input := Repo.log20261024.map (·.input)

/-- The release uses, selected by the view's `database_id`: the v6a release gen-1 reads rests on the corpus link
(its `inspect`, and the v6b certificate it is compared with) AND the D-B5 parity; the v6b release on the corpus link
alone; any other release on no registered External. -/
def releaseUses (P : Params ι) (L : Logs ι) (databaseId : String) : List Use :=
  if databaseId = Scmd.Corpus.betaDatabaseId then [⟨corpusExt P L, some corpusPlan⟩, ⟨parityExt P L, some parityPlan⟩]
  else if databaseId = Scmd.Corpus.pinnedDatabaseId then [⟨corpusExt P L, some corpusPlan⟩]
  else []

/-- The release Externals a view rests on (the round-1 name, kept): the release uses' Externals. -/
def releaseExts (P : Params ι) (L : Logs ι) (databaseId : String) : List Ext := (releaseUses P L databaseId).map (·.ext)

/-- A release no registered External reads contributes an `untested` status: nothing has looked. -/
def releaseGap (databaseId : String) : List Core.Status :=
  if databaseId = Scmd.Corpus.betaDatabaseId ∨ databaseId = Scmd.Corpus.pinnedDatabaseId then [] else [.untested]

/-- The stage uses every arm shares: the tokenizer (its census and fit commands, and the artifact read back; the
codec's `measure` not pinned), the view build and its post-build (commands and read-backs), the assembler (its loads
run inside training), the verifier (requests from the draws), the store and the run row's provenance (queries at run
time), the floor, and the three configuration channels (read back). -/
def sharedUses (P : Params ι) (L : Logs ι) : List Use :=
  [⟨fitExt P L, some fitCommandPlan⟩, ⟨fitReadBackExt L, some fitReadBackPlan⟩, ⟨codecExt P L, none⟩,
   ⟨viewExt L, some viewPlan⟩, ⟨postBuildExt L, some postBuildCommandPlan⟩,
   ⟨postBuildReadBackExt L, some postBuildReadBackPlan⟩, ⟨assemblyExt P L, none⟩, ⟨verifyExt P L, none⟩,
   ⟨storeExt P L, none⟩, ⟨runExt P L, none⟩, ⟨floorExt P L, none⟩, ⟨hostsExt L, some hostsPlan⟩,
   ⟨gateExt L, some gatePlan⟩, ⟨repoExt L, some repoPlan⟩]

/-- The scorer's use: the certificate's score plan when there is one. -/
def scoreUse (P : Params ι) (L : Logs ι) (cert : Option (HeadlineCert P)) : Use :=
  ⟨scoreExt P L, cert.map (·.plan)⟩

omit [Fintype ι] [DecidableEq ι] in
/-- **A certificate's score plan is inside the scorer's domain** — `Core.Resolves`' first conjunct: the proof and the
scorer use agree on the instructions sent. -/
theorem scoreUse_covered (P : Params ι) (L : Logs ι) (c : HeadlineCert P) : (scoreUse P L (some c)).covered = true :=
  List.all_eq_true.2 c.resolves.1

/-- The A4 draw as the GPU surface carries it: the draw with the tree flags set (`ScmdReal.Tree.withTree`). -/
def treeDrawInput (d : Gpu.DrawLaunch) (args : Scmd.Tree.Launch.TreeDrawArgs) (ck : Gpu.Checkpoint ι)
    (ts : List String) : Gpu.Input ι :=
  .draw (ScmdReal.Tree.withTree d args) ck ts

/-- **An arm's uses.** A flat arm sends its training launch to its training card's two GPU Externals (the ideal and
the discrete one) and its draw to its draw card's two. The A4 arm uses the lane's three Externals, its training
card's ideal External with no launch on its surface (`none`: uncovered), and sends its tree draw to its draw card's
two GPU Externals (an admitted one is outside their domains: `a4_draw_uncovered`). -/
def armUses (P : Params ι) (L : Logs ι) (a : ArmPlan ι) : List Use :=
  match a.run with
  | .flat l d ck ts =>
    [⟨cardExt P L a.trainCard, some [(Gpu.Input.train l none : Gpu.Input ι)]⟩,
     ⟨dcardExt P L a.trainCard, some [Gpu.Discrete.inputD (Gpu.Input.train l none : Gpu.Input ι)]⟩,
     ⟨cardExt P L a.drawCard, some [(Gpu.Input.draw d ck ts : Gpu.Input ι)]⟩,
     ⟨dcardExt P L a.drawCard, some [Gpu.Discrete.inputD (Gpu.Input.draw d ck ts : Gpu.Input ι)]⟩]
  | .tree _ d args ck ts =>
    [⟨sidecarExt P L, none⟩, ⟨treeGoldExt P L, none⟩, ⟨ttExt P L, none⟩, ⟨cardExt P L a.trainCard, none⟩,
     ⟨cardExt P L a.drawCard, some [treeDrawInput d args ck ts]⟩,
     ⟨dcardExt P L a.drawCard, some [Gpu.Discrete.inputD (treeDrawInput d args ck ts)]⟩]

/-! ### The intent layer: the human sources the headline rests on -/

/-- **The pending confirmations the headline rests on**: its own pressure's source (`pHeadline`, the rendering of
ruling 0 naming the rows that decide S50) and the four S50 bounds the scorer's validity reads, copied from the
UNSIGNED draft (`pGold`, `pCorrupt`, `pUnverified`, `pDrawsMin`). -/
def headlinePending : List Scmd.Pressures.Pending :=
  [Scmd.Pressures.pHeadline, Scmd.Pressures.pGold, Scmd.Pressures.pCorrupt, Scmd.Pressures.pUnverified,
   Scmd.Pressures.pDrawsMin]

/-- The headline pressure's source is the first of them. -/
theorem headline_source_pending :
    (Scmd.Pressures.headlineDecided Scmd.Pressures.gen1Arms).source = Scmd.Pressures.pHeadline.id ∧
    Scmd.Pressures.pHeadline ∈ headlinePending := ⟨rfl, List.mem_cons_self ..⟩

/-- Each is a pending confirmation of the human log (no ruling's words). -/
theorem headlinePending_pending : ∀ p ∈ headlinePending, p.id ∈ Scmd.Pressures.pendingIds := by decide +kernel

/-- The prompts the headline sends the maintainer: one `.confirm` per pending rendering. -/
def intentPlan : List Core.Human.surface.Input := headlinePending.map Scmd.Pressures.Pending.prompt

/-- The answers a human log holds to a pending confirmation: the observations whose prompt is `.confirm` of exactly
its rendering. -/
def answersTo (p : Scmd.Pressures.Pending) (xs : List (Core.Observation Core.Human.surface)) :
    List (Core.Observation Core.Human.surface) :=
  xs.filter (fun x => match x.input with | .confirm r => r == p.rendering | .listen => false)

/-- **A pending confirmation's status, computed from the human log** (`Core.status` of the human model replayed on
its answers): `untested` while unanswered; `corroborated` once answered with the sha of exactly the rendering;
`refuted` by any other answer (`Core.blame true` names `intent`: mis-formalized). -/
def pendingStatus (P : Params ι) (L : Logs ι) (p : Scmd.Pressures.Pending) : Core.Status :=
  Core.status (Core.replay (Core.Human.model P.sha) Scmd.Pressures.humanDomain () (answersTo p L.human))

/-- The intent statuses the headline rests on, one per pending source. -/
def intentStatuses (P : Params ι) (L : Logs ι) : List Core.Status := headlinePending.map (pendingStatus P L)

/-- The human External's use: the confirmations the headline sends. -/
def intentUses (P : Params ι) (L : Logs ι) : List Use := [⟨humanExt P L, some intentPlan⟩]

omit [Fintype ι] [DecidableEq ι] in
/-- The confirmations are inside the human link's domain (every prompt is). -/
theorem intentUse_covered (P : Params ι) (L : Logs ι) : ∀ u ∈ intentUses P L, u.covered = true := by
  intro u hu
  simp only [intentUses, List.mem_singleton] at hu
  subst hu
  rfl

omit [Fintype ι] [DecidableEq ι] in
/-- The human log as it stands holds no `.confirm`: the rulings are all `listen`. -/
theorem answersTo_now (p : Scmd.Pressures.Pending) : answersTo p Scmd.Pressures.rulings = [] := by
  apply List.filter_eq_nil_iff.2
  intro x hx
  have := Scmd.Pressures.eq_listen_of_isListen (Scmd.Pressures.rulings_listen x hx)
  simp [this]

omit [Fintype ι] [DecidableEq ι] in
/-- **Every pending confirmation is `untested` today**: no answer is in the log. -/
theorem pendingStatus_now (P : Params ι) (p : Scmd.Pressures.Pending) : pendingStatus P logsNow p = .untested := by
  show Core.status (Core.replay (Core.Human.model P.sha) Scmd.Pressures.humanDomain ()
    (answersTo p Scmd.Pressures.rulings)) = .untested
  rw [answersTo_now]
  rfl

/-- **A slice's control uses**: its gold and corrupt jobs, sent to the control card's two GPU Externals (the ideal and
the discrete one). Their verification is the verifier External's, with the draws' requests (`sharedUses`). -/
def controlUses (P : Params ι) (L : Logs ι) (cp : ControlPlan ι) : List Use :=
  [⟨cardExt P L cp.card, some [(Gpu.Input.draw cp.gold cp.ck cp.targets : Gpu.Input ι),
     (Gpu.Input.draw cp.corrupt cp.ck cp.targets : Gpu.Input ι)]⟩,
   ⟨dcardExt P L cp.card, some [Gpu.Discrete.inputD (Gpu.Input.draw cp.gold cp.ck cp.targets : Gpu.Input ι),
     Gpu.Discrete.inputD (Gpu.Input.draw cp.corrupt cp.ck cp.targets : Gpu.Input ι)]⟩]

/-- **Every use the headline plan makes**: the release(s), the shared stages, the scorer, each arm's, each slice's
text controls, and the human External (the confirmations the headline's sources await). -/
def headlineUses (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P) := none) : List Use :=
  releaseUses P L H.spec.databaseId ++ sharedUses P L ++ [scoreUse P L cert] ++ H.arms.flatMap (armUses P L) ++
    H.controls.flatMap (controlUses P L) ++ intentUses P L

/-- The Externals the headline uses (the round-1 name, now derived from the plan). -/
def headlineExts (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P) := none) : List Ext :=
  (headlineUses P L H cert).map (·.ext)

/-! ### The claims the chain rests on: open, evidenced, closed, refuted — and the premises -/

/-- **The OPEN claims every S50 arm's chain uses** — each a `…Claim : Prop` the package states and neither proves
nor has replayed, each the premise of a step of the transfer from the model to the real campaign, carried as its
declaration (`OpenClaim`): a rename or deletion breaks this list's build, and `Check.lean` checks each `name` against
its declaration and that every `…Claim` of the package is on one of the registers. Round 6 carried twenty-four;
after the 2026-10-24 closure round four remain (the rest are in `closedClaims` or `Evidence.chainEvidence`). -/
def chainClaims : List OpenClaim.{1} :=
  [ -- release: v6b's article verdicts transfer to the v6a release (the certify run needs > 16 GB; not run)
    .of "Scmd.Corpus.Parity.BetaArticlesClaim" @Scmd.Corpus.Parity.BetaArticlesClaim,
    -- view: the 15-reason refusal tally (the per-row facts are the build's; no dump hook exists)
    .of "Scmd.View.RefusalTallyClaim" @Scmd.View.RefusalTallyClaim,
    -- train → store: logged rows are the card's steps (needs a train-side write-time sidecar)
    .of "Scmd.Store.StepCouplingClaim" @Scmd.Store.StepCouplingClaim,
    -- draw → verify → score: the campaign is what was observed (reduced: Score.External.campaignIsObserved_of_parts)
    .of "Scmd.Score.External.CampaignIsObservedClaim" @Scmd.Score.External.CampaignIsObservedClaim ]

/-- The chain carries four open claims (the A4 lane's three are `ScmdReal.Tree.laneClaims`). -/
theorem chainClaims_length : chainClaims.length = 4 := rfl

/-- **The open claims the package states that the headline's chain does NOT rest on**, each with the reason. -/
def offChainClaims : List (OpenClaim.{1} × String) :=
  [ (.of "Scmd.Score.External.VerifyWriteObservedClaim" @Scmd.Score.External.VerifyWriteObservedClaim,
      "a sub-claim of CampaignIsObservedClaim (Score.External.campaignIsObserved_of_parts); the chain rests on the " ++
      "whole claim, which stays open"),
    (.of "Scmd.Score.External.ControlsObservedClaim" @Scmd.Score.External.ControlsObservedClaim,
      "a sub-claim of CampaignIsObservedClaim (Score.External.campaignIsObserved_of_parts); the chain rests on the " ++
      "whole claim, which stays open"),
    (.of "ScmdReal.Gpu.DvStreamIsSourceClaim" @ScmdReal.Gpu.DvStreamIsSourceClaim,
      "A6's DV data path is the Python's (DvSourceReading: DvSource/collate_dv, InLoopEval.build, decode_proof_dv); " ++
      "A6's launch is refused today, so it is on no S50 arm, and no dump exists") ]

/-- **The CLOSED claims** — proved; each carries the theorem itself. Twelve of round 6's forty: #8, #14, #16, #20,
#24, #28, #33 (on the chain or the lane), #35, #36, #37, #38, #39 (off-chain) — none resting on a premise since
round 8 (#37's IEEE fact is proved, `Scmd.Pressures.floatIeee`) — plus two restatements proved in round 8: #28's
prefix form `TreeArNoPeekPrefixClaim` and #27″ `BudgetSoundWfClaim`, the corrected #27′. -/
def closedClaims : List ClosedClaim :=
  [ .of (.of "Scmd.Assembly.BucketedOrderPermClaim" Scmd.Assembly.BucketedOrderPermClaim)
      (.of "Scmd.Assembly.Proofs.bucketedOrderPerm_holds" @Scmd.Assembly.Proofs.bucketedOrderPerm_holds)
      (note := "#8: bucketing permutes (Mathlib List.Perm)"),
    .of (.of "ScmdReal.Arch.SlotPackClaim" ScmdReal.Arch.SlotPackClaim)
      (.of "ScmdReal.Arch.Proofs.slotPack_holds" @ScmdReal.Arch.Proofs.slotPack_holds)
      (note := "#14: the packed slot pass is the padded one"),
    .of (.of "ScmdReal.Gpu.Discrete.Agrees" @ScmdReal.Gpu.Discrete.Agrees)
      (.of "ScmdReal.Gpu.Discrete.Proofs.agreesComputable" @ScmdReal.Gpu.Discrete.Proofs.agreesComputable)
      (note := "#16: the registry's COMPUTABLE discrete setup (dsetupComputable setup deciders) agrees with the ℝ " ++
        "one; a registry instance owes sound deciders for Matches/batches and an exact one for 0<Σden"),
    .of (.of "Scmd.Verify.BaseBoundedClaim" @Scmd.Verify.BaseBoundedClaim)
      (.of "Scmd.Verify.baseBounded" @Scmd.Verify.baseBounded)
      (note := "#20: restated at source level with R-LP-3's shown-slot exemption (outside iff not allowed, or " ++
        "internal and not a slot/core name of BASE); the citation check (refused_citation) is in the model"),
    .of (.of "Scmd.Score.figure3_eq_exact_Claim" Scmd.Score.figure3_eq_exact_Claim)
      (.of "Scmd.Score.Proofs.figure3_eq_exact_holds" @Scmd.Score.Proofs.figure3_eq_exact_holds)
      (note := "#24: Figure 3's product is the exact pass@k (Nat.choose)"),
    .of (.of "ScmdReal.Tree.TreeArNoPeekClaim" @ScmdReal.Tree.TreeArNoPeekClaim)
      (.of "ScmdReal.Tree.Proofs.treeArNoPeek_holds" @ScmdReal.Tree.Proofs.treeArNoPeek_holds)
      (note := "#28 (round 6): the TreeAr control reads no gold at or after its position (follows from the prefix form)"),
    .of (.of "ScmdReal.Tree.TreeArNoPeekPrefixClaim" @ScmdReal.Tree.TreeArNoPeekPrefixClaim)
      (.of "ScmdReal.Tree.NoPeek.treeArNoPeekPrefix_holds" @ScmdReal.Tree.NoPeek.treeArNoPeekPrefix_holds)
      (note := "#28: no id at or after p, no feature of any kind after p"),
    .of (.of "Scmd.Tree.GoldControl.R11ScorerClaim" Scmd.Tree.GoldControl.R11ScorerClaim)
      (.of "Scmd.Tree.GoldControl.r11Scorer" @Scmd.Tree.GoldControl.r11Scorer)
      (note := "#33: v5e-score reads the tree gold control for a declared tree arm (WP-O scorer)"),
    .of (.of "ScmdReal.Objective.MaskBitsBernoulliClaim" ScmdReal.Objective.MaskBitsBernoulliClaim)
      (.of "ScmdReal.Objective.Proofs.maskBitsBernoulli_holds" @ScmdReal.Objective.Proofs.maskBitsBernoulli_holds)
      (note := "#35: the mask bits are Bernoulli(t) (Measure.pi)"),
    .of (.of "ScmdReal.Objective.NelboUnbiasedClaim" ScmdReal.Objective.NelboUnbiasedClaim)
      (.of "ScmdReal.Objective.Proofs.nelboUnbiased_holds" @ScmdReal.Objective.Proofs.nelboUnbiased_holds)
      (note := "#36: the NELBO estimator is unbiased"),
    .of (.of "Scmd.Pressures.ptrNotBlind_TolerantClaim" Scmd.Pressures.ptrNotBlind_TolerantClaim)
      (.of "Scmd.Pressures.ptrNotBlind_tolerant_holds" @Scmd.Pressures.ptrNotBlind_tolerant_holds)
      (note := "#37: the pointer pressure survives the store's tolerance; the IEEE comparison fact is PROVED from " ++
        "Lean v4.34.0's logical Float model (Scmd.Pressures.floatIeee), so no premise remains"),
    .of (.of "ScmdReal.Gpu.DvObjectiveClaim" @ScmdReal.Gpu.DvObjectiveClaim)
      (.of "ScmdReal.Gpu.dvObjective" @ScmdReal.Gpu.dvObjective)
      (note := "#38: over the stream's rows (pinned by the third conjunct); transcription cited " ++
        "(objective.py:1062-1079), stream = DvStreamIsSourceClaim (open, off chain), card = GpuLinkIdeal"),
    .of (.of "ScmdReal.Gpu.DvDenIndepClaim" @ScmdReal.Gpu.DvDenIndepClaim)
      (.of "ScmdReal.Gpu.dvDenIndep" @ScmdReal.Gpu.dvDenIndep)
      (note := "#39: stepDen is a faithful mirror of DvObjective's denominator (objective.py:1062-1077), so rfl"),
    .of (.of "Scmd.Tree.Sampler.BudgetSoundWfClaim" @Scmd.Tree.Sampler.BudgetSoundWfClaim)
      (.of "Scmd.Tree.Sampler.Proofs.budgetSoundWf" @Scmd.Tree.Sampler.Proofs.budgetSoundWf)
      (note := "#27″: illegal = canvas_overflow = 0 under the LB row invariant AND Row.Wf, at any fuel") ]

theorem closedClaims_length : closedClaims.length = 14 := rfl

/-- **The REFUTED claims** — false as stated, each with the refutation and the corrected claim that replaces it:
#27 → #27′ (`BudgetSoundInvClaim`, itself refuted in round 8) → #27″ (`BudgetSoundWfClaim`, PROVED). -/
def refutedClaims : List RefutedClaim :=
  [ { claim := .of "Scmd.Tree.Sampler.BudgetSoundClaim" @Scmd.Tree.Sampler.BudgetSoundClaim,
      refutation := .of "Scmd.Tree.Sampler.Proofs.budgetSound_false" @Scmd.Tree.Sampler.Proofs.budgetSound_false,
      replacedBy := "Scmd.Tree.Sampler.BudgetSoundInvClaim",
      note := "#27: omits the LB row invariant; with lb = 0 a legal constructor commits lb' = 2 > ln = 0" },
    { claim := .of "Scmd.Tree.Sampler.BudgetSoundInvClaim" @Scmd.Tree.Sampler.BudgetSoundInvClaim,
      refutation := .of "Scmd.Tree.Sampler.Proofs.budgetSoundInv_false" @Scmd.Tree.Sampler.Proofs.budgetSoundInv_false,
      replacedBy := "Scmd.Tree.Sampler.BudgetSoundWfClaim",
      note := "#27′: commit's revealed.set is a no-op on a short revealed array; needs Row.Wf (witness: " ++
        "revealed = [], lb = ln = 2, a legal leaf commits lb' = 1 with sum 2)" } ]

/-- **The premises register** — three, each citing its basis (`Scmd.Pressures.PremiseBasis`, whose `text` is the
`ruling` string): `GpuLinkIdeal` (maintainer RULINGS R-LP-1 + R-LP-2, `gpuIdealBasis`), `TreeGpuIdeal` (R-LP-2 +
R-LP-3, `treeGpuIdealBasis`, from the lane) and `Sha256CollisionResistant` (NOT a ruling: the standard cryptographic
assumption, FIPS 180-4, `sha256Basis`; `DrawDigestFaithful`/`VerdictDigestFaithful` are DERIVED from it,
`Score.External.drawDigestFaithful_of_cr`/`verdictDigestFaithful_of_cr`). Round 7's `FloatIeeePremise` is now a
theorem (`Scmd.Pressures.floatIeee`). Not claims: never replayed, each `untested` by computation (`premiseStatus`).
Which the headline rests on: `chainPremises` (every arm) and `ScmdReal.Tree.lanePremises` (A4);
`Sha256CollisionResistant` is used by `campaignIsObserved_of_cr`, under the still-open `CampaignIsObservedClaim`. -/
def premises : List Premise :=
  [ { decl := .of "ScmdReal.Gpu.GpuLinkIdeal" @ScmdReal.Gpu.GpuLinkIdeal,
      ruling := Scmd.Pressures.gpuIdealBasis.text } ] ++
  ScmdReal.Tree.lanePremises ++
  [ { decl := .of "Scmd.Score.External.Sha256CollisionResistant" @Scmd.Score.External.Sha256CollisionResistant,
      ruling := Scmd.Pressures.sha256Basis.text } ]

/-- **The premises every S50 arm's chain rests on**: the GPU-ideal link (each arm trains or draws on a card). -/
def chainPremises : List Premise := premises.take 1

/-- A premise's status: COMPUTED from its log, which is empty by ruling — `Core.status []`, i.e. `untested`. -/
def premiseStatus (_ : Premise) : Core.Status := Core.status []

theorem premiseStatus_untested (p : Premise) : premiseStatus p = .untested := rfl

/-- Every claim the package names, by name: open (chain, lane, off-chain), evidenced, closed, refuted. -/
def allClaimNames : List String :=
  OpenClaim.names chainClaims ++ ScmdReal.Tree.openClaimNames ++ OpenClaim.names (offChainClaims.map Prod.fst) ++
    ((Evidence.chainEvidence {}) ++ Evidence.laneEvidence {} ++
      [Evidence.populationEvidence {}, Evidence.depsRemovedEvidence {}]).map (·.claim.name) ++
    closedClaims.map (·.claim.name) ++ refutedClaims.map (·.claim.name)

/-- No claim is listed twice, and no premise is a listed claim. -/
theorem allClaimNames_nodup : (allClaimNames ++ Premise.names premises).Nodup := by decide +kernel

/-- **The census of round 6's forty**, after round 8: four open on the chain; five open on the lane (#25, #32, and
#26/#30/#31 as their v6 obligations — what was replayed are their v5e restrictions, three NEW evidenced links); sixteen
evidenced (fourteen on the chain, #13 per arm, #34 per ablation); twelve closed (none on a premise any more); one
refuted (#27, whose round-7 correction #27′ is refuted too and whose #27″ is proved); and two (#29 = #40) merged into
the premise `TreeGpuIdeal`: 4 + 5 + 16 + 12 + 1 + 2 = 40. Beside them: the three v5e links, two closed restatements
(#28's prefix form, #27″), #27′ refuted, three premises, three off-chain claims (#23's two sub-claims and A6's
`DvStreamIsSourceClaim`). -/
theorem census :
    chainClaims.length = 4 ∧ ScmdReal.Tree.laneClaims.length = 5 ∧
    (Evidence.chainEvidence {} ++ [Evidence.populationEvidence {}, Evidence.depsRemovedEvidence {}]).length = 16 ∧
    (Evidence.laneEvidence {}).length = 3 ∧ closedClaims.length = 14 ∧ refutedClaims.length = 2 ∧
    premises.length = 3 ∧ offChainClaims.length = 3 ∧ 4 + 5 + 16 + 12 + 1 + 2 = 40 :=
  ⟨rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl, rfl⟩

/-- An arm's own open claims: the A4 lane's (`ScmdReal.Tree.lane.openClaims`). -/
def armOpenClaims (a : ArmPlan ι) : List OpenClaim.{1} :=
  match a.run with
  | .flat _ _ _ _ => []
  | .tree _ _ _ _ _ => ScmdReal.Tree.lane.openClaims

/-- **An arm's own statuses**: for a flat arm, #13's population link (`Evidence.populationArmStatus`: the computed
status for A0/A1, whose populations are the link's domain, `.untested` for any other) and, drawn under
`--ablation deps_removed`, the computed status of `DrawDepsRemovedClaim`'s link; for A4, the lane's open claims and
premise (`lane.statuses`, all `.untested`: its v6 sidecar obligations among them). The v5e tree evidence
(`Evidence.laneEvidence`) is folded into NO arm: its domains name the v5e sidecar, which no S50 arm reads. -/
def armClaims (L : Logs ι) (a : ArmPlan ι) : List Core.Status :=
  match a.run with
  | .flat _ d _ _ => Evidence.populationArmStatus L.ev a.arm ::
      (if d.ablation = "deps_removed" then [(Evidence.depsRemovedEvidence L.ev).status] else [])
  | .tree _ _ _ _ _ => ScmdReal.Tree.lane.statuses

/-- **The statuses the headline rests on**: exactly the computed statuses of the uses its plan makes (an uncovered
use adding `.untested`), the release gap, one `.untested` per OPEN chain claim, the COMPUTED status of every
evidenced chain claim, the (untested) status of every chain premise, each arm's own, and the computed status of
every pending human source it rests on (`intentStatuses`). -/
def headlineStatuses (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P) := none) :
    List Core.Status :=
  (headlineUses P L H cert).flatMap Use.statuses ++ releaseGap H.spec.databaseId ++
    chainClaims.map (fun _ => .untested) ++ (Evidence.chainEvidence L.ev).map (·.status) ++
    chainPremises.map premiseStatus ++ H.arms.flatMap (armClaims L) ++ intentStatuses P L

/-- **The headline's tier**: the certificate's tier joined with every status the plan rests on. -/
def headlineTier (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P) := none) : Core.Tier :=
  Core.effectiveTier (proofTier cert) (headlineStatuses P L H cert)

/-! ### The gen-1 headline: arms a0, a1, a4, a8 -/

/-- A flat arm on its cards: its launch resolved on the training card, the S50 draw from its config, run on the
draw card's MACHINE (`host := dc.hostname`, what `_device`'s `socket.gethostname()` returns there). -/
def flatArm (arm : String) (mk : List String → Gpu.Launch) (tc dc : Card) (ck : Gpu.Checkpoint ι)
    (targets : List String) : ArmPlan ι :=
  { arm, run := .flat (armLaunchOn mk tc) { s50DrawOf (mk tc.tiersAllowed).config with host := dc.hostname } ck targets,
    trainCard := tc, drawCard := dc }

/-- The S50 slices (`populations_sha`'s keys, the primary `mathlib` first). src:
doc/v6-gates-draft-2026-10-19.toml:129 -/
def s50Slices : List String := Scmd.Score.External.s50DraftStanza.populationsSha.map (·.1)

theorem s50Slices_eq : s50Slices = ["mathlib", "p2m", "ns_euler", "init", "std"] := rfl

/-- One slice's text controls on the control card: the gold and the corrupt job (`s50GoldControl`,
`s50CorruptControl`) over the slice's population names, on the card's machine. -/
def s50ControlPlan (ck : Gpu.Checkpoint ι) (slice : String) (targets : List String) (k : Nat) (c : Card) :
    ControlPlan ι :=
  { slice, gold := { s50GoldControl slice with host := c.hostname },
    corrupt := { s50CorruptControl slice k with host := c.hostname }, ck, targets, card := c }

/-- **The gen-1 S50 headline**: the draft's four arms (`arms = ["a0", "a1", "a4", "a8"]`) on the encode view, each on
the cards `cardOf` allocates it (node1 for every arm by default), each flat arm's draw loading checkpoint `ck` over
the population `targets`, on its draw card's machine. A4 is the tree lane with no training config and the pinned tree
draw (`ScmdReal.Tree.a4DrawLaunch`, at the S50 budget), on its draw card's machine. **The text controls**: one
`ControlPlan` per S50 slice (`s50Slices`), over that slice's population names `sliceTargets slice`, with `K = corruptK`
near misses, on the control arm a0's draw card. -/
def gen1Headline (ck : Gpu.Checkpoint ι) (targets : List String) (sliceTargets : String → List String)
    (corruptK : Nat) (cardOf : String → Card × Card := fun _ => (node1, node1)) : Headline ι where
  spec := Scmd.View.v6aEncode
  arms :=
    [ flatArm "a0" Gpu.pilotLaunch (cardOf "a0").1 (cardOf "a0").2 ck targets,
      flatArm "a1" Gpu.a1Launch (cardOf "a1").1 (cardOf "a1").2 ck targets,
      { arm := "a4",
        run := .tree none { ScmdReal.Tree.a4DrawLaunch with host := (cardOf "a4").2.hostname } Scmd.Tree.Launch.a4Draw
          ck targets,
        trainCard := (cardOf "a4").1, drawCard := (cardOf "a4").2 },
      flatArm "a8" Gpu.a8Launch (cardOf "a8").1 (cardOf "a8").2 ck targets ]
  controls := s50Slices.map fun sl => s50ControlPlan ck sl (sliceTargets sl) corruptK (cardOf "a0").2

omit [Fintype ι] [DecidableEq ι] in
/-- The gen-1 headline's arms are the draft stanza's. -/
theorem gen1Headline_arms (ck : Gpu.Checkpoint ι) (ts : List String) (st : String → List String) (k : Nat)
    (cardOf : String → Card × Card) :
    (gen1Headline ck ts st k cardOf).arms.map (·.arm) = Scmd.Score.External.s50DraftStanza.arms := rfl

omit [Fintype ι] [DecidableEq ι] in
/-- **The gen-1 headline plans a gold and a corrupt control on every S50 slice** — the jobs the `controls.<slice>`
validity row reads — each admitted on any card for `K ≥ 1`, each of the kind the coupling claim asks for. -/
theorem gen1Headline_controls (ck : Gpu.Checkpoint ι) (ts : List String) (st : String → List String) (k : Nat)
    (cardOf : String → Card × Card) :
    (gen1Headline ck ts st (k + 1) cardOf).controls.map (·.slice) = s50Slices ∧
    ∀ cp ∈ (gen1Headline ck ts st (k + 1) cardOf).controls,
      cp.gold.admits = true ∧ cp.corrupt.admits = true ∧
      drawControlKind cp.gold = some .gold ∧ drawControlKind cp.corrupt = some .corrupt := by
  refine ⟨by simp [gen1Headline, s50ControlPlan, List.map_map, Function.comp_def], ?_⟩
  intro cp hcp
  simp only [gen1Headline, List.mem_map] at hcp
  obtain ⟨sl, _, rfl⟩ := hcp
  exact ⟨s50GoldControl_admits _ _, s50CorruptControl_admits _ _ k, rfl, rfl⟩

/-- The gen-1 headline's tier with no certificate (none has been built; under the 47b70ba draft none could exist,
`no_cert_under_draft_47b70ba`). -/
abbrev gen1HeadlineTier (P : Params ι) (L : Logs ι) (ck : Gpu.Checkpoint ι) (ts : List String)
    (st : String → List String) (k : Nat) : Core.Tier :=
  headlineTier P L (gen1Headline ck ts st k) none

omit [Fintype ι] [DecidableEq ι] in
/-- **The gen-1 headline rests on the D-B5 parity** as well as on the corpus link. -/
theorem gen1_headline_rests_on_parity (P : Params ι) (L : Logs ι) :
    releaseExts P L Scmd.View.v6aEncode.databaseId = [corpusExt P L, parityExt P L] := by
  have h : Scmd.View.v6aEncode.databaseId = Scmd.Corpus.betaDatabaseId := by decide
  simp only [releaseExts, releaseUses, h, ↓reduceIte, List.map]

/-! ### Facts about the tier lattice -/

theorem join_ge_left (a b : Core.Tier) : a.toNat ≤ (a.join b).toNat := by
  unfold Core.Tier.join; split <;> omega

theorem join_ge_right (a b : Core.Tier) : b.toNat ≤ (a.join b).toNat := by
  unfold Core.Tier.join; split <;> omega

theorem foldl_ge_init (ss : List Core.Status) (d : Core.Tier) :
    d.toNat ≤ (ss.foldl (fun t s => t.join s.tier) d).toNat := by
  induction ss generalizing d with
  | nil => exact Nat.le_refl _
  | cons s ss ih => exact Nat.le_trans (join_ge_left d s.tier) (ih _)

theorem foldl_ge_mem (ss : List Core.Status) (d : Core.Tier) (s : Core.Status) (h : s ∈ ss) :
    s.tier.toNat ≤ (ss.foldl (fun t s => t.join s.tier) d).toNat := by
  induction ss generalizing d with
  | nil => cases h
  | cons x xs ih =>
    rcases List.mem_cons.1 h with rfl | h
    · exact Nat.le_trans (join_ge_right d s.tier) (foldl_ge_init xs _)
    · exact ih _ h

/-- **An untested link caps a result at `open`**: it is neither kernel nor evidence. -/
theorem effectiveTier_of_untested (d : Core.Tier) (ss : List Core.Status) (h : .untested ∈ ss) :
    Core.effectiveTier d ss ≠ .kernel ∧ Core.effectiveTier d ss ≠ .evidence := by
  have h2 : 2 ≤ (Core.effectiveTier d ss).toNat := foldl_ge_mem ss d .untested h
  constructor <;> intro he <;> rw [he] at h2 <;> simp [Core.Tier.toNat] at h2

theorem foldl_le_two (ss : List Core.Status) (d : Core.Tier) (hd : d.toNat ≤ 2) (h : ∀ s ∈ ss, s ≠ .refuted) :
    (ss.foldl (fun t s => t.join s.tier) d).toNat ≤ 2 := by
  induction ss generalizing d with
  | nil => exact hd
  | cons x xs ih =>
    apply ih _ _ (fun s hs => h s (List.mem_cons_of_mem _ hs))
    have hx : x ≠ .refuted := h x (List.mem_cons_self ..)
    show (d.join x.tier).toNat ≤ 2
    unfold Core.Tier.join
    split
    · cases x <;> simp_all [Core.Status.tier, Core.Tier.toNat]
    · exact hd

/-- **Exactly `open`**: a proof of tier at most `open`, no refuted link, and at least one untested one. -/
theorem effectiveTier_open_of (d : Core.Tier) (ss : List Core.Status) (hd : d.toNat ≤ 2)
    (hr : ∀ s ∈ ss, s ≠ .refuted) (hu : .untested ∈ ss) : Core.effectiveTier d ss = .open := by
  have h2 : 2 ≤ (Core.effectiveTier d ss).toNat := foldl_ge_mem ss d .untested hu
  have h3 : (Core.effectiveTier d ss).toNat ≤ 2 := foldl_le_two ss d hd hr
  generalize Core.effectiveTier d ss = t at h2 h3
  cases t <;> simp_all [Core.Tier.toNat]

omit [Fintype ι] [DecidableEq ι] in
theorem proofTier_le {P : Params ι} (c : Option (HeadlineCert P)) : (proofTier c).toNat ≤ 2 := by
  cases c <;> simp [proofTier, Core.Tier.toNat]

/-! ### The headline's theorems -/

/-- A use of the plan contributes its statuses to the headline's. -/
theorem mem_headlineStatuses_of_use {P : Params ι} {L : Logs ι} {H : Headline ι} {cert : Option (HeadlineCert P)}
    {u : Use} (hu : u ∈ headlineUses P L H cert) {s : Core.Status} (hs : s ∈ u.statuses) :
    s ∈ headlineStatuses P L H cert :=
  List.mem_append_left _ (List.mem_append_left _ (List.mem_append_left _ (List.mem_append_left _
    (List.mem_append_left _ (List.mem_append_left _ (List.mem_flatMap.2 ⟨u, hu, hs⟩))))))

/-- An arm's use is a use of the plan. -/
theorem armUse_mem {P : Params ι} {L : Logs ι} {H : Headline ι} {cert : Option (HeadlineCert P)} {a : ArmPlan ι}
    (ha : a ∈ H.arms) {u : Use} (hu : u ∈ armUses P L a) : u ∈ headlineUses P L H cert :=
  List.mem_append_left _ (List.mem_append_left _ (List.mem_append_right _ (List.mem_flatMap.2 ⟨a, ha, hu⟩)))

/-- A slice's control use is a use of the plan. -/
theorem controlUse_mem {P : Params ι} {L : Logs ι} {H : Headline ι} {cert : Option (HeadlineCert P)}
    {cp : ControlPlan ι} (hc : cp ∈ H.controls) {u : Use} (hu : u ∈ controlUses P L cp) : u ∈ headlineUses P L H cert :=
  List.mem_append_left _ (List.mem_append_right _ (List.mem_flatMap.2 ⟨cp, hc, hu⟩))

/-- A release use is a use of the plan. -/
theorem releaseUse_mem {P : Params ι} {L : Logs ι} {H : Headline ι} {cert : Option (HeadlineCert P)} {u : Use}
    (hu : u ∈ releaseUses P L H.spec.databaseId) : u ∈ headlineUses P L H cert :=
  List.mem_append_left _ (List.mem_append_left _ (List.mem_append_left _ (List.mem_append_left _
    (List.mem_append_left _ hu))))

/-- An arm's own status (open claim, premise or evidence) is among the headline's statuses. -/
theorem armClaims_mem {P : Params ι} {L : Logs ι} {H : Headline ι} {cert : Option (HeadlineCert P)} {a : ArmPlan ι}
    (ha : a ∈ H.arms) {s : Core.Status} (hs : s ∈ armClaims L a) : s ∈ headlineStatuses P L H cert :=
  List.mem_append_left _ (List.mem_append_right _ (List.mem_flatMap.2 ⟨a, ha, hs⟩))

/-- Each pending source's status is among the headline's statuses. -/
theorem intentStatus_mem (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P))
    {p : Scmd.Pressures.Pending} (hp : p ∈ headlinePending) : pendingStatus P L p ∈ headlineStatuses P L H cert :=
  List.mem_append_right _ (List.mem_map.2 ⟨p, hp, rfl⟩)

/-- The open chain claims' `.untested` is among the headline's statuses (while any stays open). -/
theorem chainClaims_untested_mem (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P)) :
    Core.Status.untested ∈ headlineStatuses P L H cert := by
  apply List.mem_append_left
  apply List.mem_append_left
  apply List.mem_append_left
  apply List.mem_append_left
  apply List.mem_append_right
  simp [chainClaims]

/-- An evidenced chain claim's COMPUTED status is among the headline's statuses. -/
theorem chainEvidence_mem (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P))
    {s : Core.Status} (hs : s ∈ (Evidence.chainEvidence L.ev).map (·.status)) : s ∈ headlineStatuses P L H cert :=
  List.mem_append_left _ (List.mem_append_left _ (List.mem_append_left _ (List.mem_append_right _ hs)))

/-- A chain premise's status is among the headline's statuses — whatever the logs. -/
theorem chainPremise_mem (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P))
    {p : Premise} (hp : p ∈ chainPremises) : premiseStatus p ∈ headlineStatuses P L H cert :=
  List.mem_append_left _ (List.mem_append_left _ (List.mem_append_right _ (List.mem_map.2 ⟨p, hp, rfl⟩)))

/-- The GPU-ideal premise is the chain's. -/
theorem gpuIdeal_chainPremise : ∃ p ∈ chainPremises, p.decl.name = "ScmdReal.Gpu.GpuLinkIdeal" :=
  ⟨_, List.mem_cons_self .., rfl⟩

/-- **The GPU-ideal premise caps the headline at `open`, permanently**: it is on every chain (`chainPremises`), it is
never replayed (R-LP-2), so its status is `untested` whatever the logs. -/
theorem headline_capped_by_premise (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P)) :
    Core.Status.untested ∈ headlineStatuses P L H cert := by
  obtain ⟨p, hp, _⟩ := gpuIdeal_chainPremise
  exact premiseStatus_untested p ▸ chainPremise_mem P L H cert hp

/-- **The headline is never `kernel`, and never `evidence`** — whatever the logs and the certificate: the GPU-ideal
link is a permanent premise (R-LP-2) of every arm's chain (`headline_capped_by_premise`). Proving every open claim
and corroborating every link would not change this; only a premise that is not `untested` could, and by the ruling
none is. -/
theorem headline_open_or_failed (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P)) :
    headlineTier P L H cert ≠ .kernel ∧ headlineTier P L H cert ≠ .evidence :=
  effectiveTier_of_untested _ _ (headline_capped_by_premise P L H cert)

/-- **A refuted evidenced claim fails the headline**: its replayed link is refuted, and the headline folds that
computed status (`Core.effectiveTier_refuted`). -/
theorem headline_failed_of_evidence_refuted (P : Params ι) (L : Logs ι) (H : Headline ι)
    (cert : Option (HeadlineCert P)) (e : Evidence.EvidenceClaim) (he : e ∈ Evidence.chainEvidence L.ev)
    (h : e.status = .refuted) : headlineTier P L H cert = .failed :=
  Core.effectiveTier_refuted _ _ (chainEvidence_mem P L H cert (h ▸ List.mem_map_of_mem he))

/-- **The headline is never kernel-tier**: it rests on links and open claims (`Core.effectiveTier_kernel_iff`). -/
theorem headline_not_kernel (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P)) :
    headlineTier P L H cert ≠ .kernel :=
  (headline_open_or_failed P L H cert).1

/-- **An instruction outside its link's domain caps the headline at `open`** — even if every link were corroborated
and every claim proved: an uncovered use contributes `.untested`. -/
theorem headline_uncovered_open (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P))
    (u : Use) (hu : u ∈ headlineUses P L H cert) (hc : u.covered = false) :
    headlineTier P L H cert ≠ .kernel ∧ headlineTier P L H cert ≠ .evidence :=
  effectiveTier_of_untested _ _ (mem_headlineStatuses_of_use hu (Use.untested_of_uncovered u hc))

/-- **Any refuted link the headline uses fails it** (`Core.effectiveTier_refuted`). -/
theorem headline_failed_of_refuted (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P))
    (e : Ext) (he : e ∈ headlineExts P L H cert) (h : e.status = .refuted) :
    headlineTier P L H cert = .failed := by
  apply Core.effectiveTier_refuted
  obtain ⟨u, hu, rfl⟩ := List.mem_map.1 he
  exact mem_headlineStatuses_of_use hu (h ▸ Use.status_mem u)

/-! ### The intent layer's theorems -/

/-- **While a source the headline rests on is pending, the headline is `open` at best** — even if every link were
corroborated and every claim proved: an unanswered `.confirm` is `untested` (doc.md §8: the intent link is one of
the layers a result rests on). -/
theorem headline_open_of_pending (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P))
    (p : Scmd.Pressures.Pending) (hp : p ∈ headlinePending) (h : pendingStatus P L p = .untested) :
    headlineTier P L H cert ≠ .kernel ∧ headlineTier P L H cert ≠ .evidence :=
  effectiveTier_of_untested _ _ (h ▸ intentStatus_mem P L H cert hp)

/-- **A confirmation answered with anything but the sha of its rendering fails the headline**: the rendering was
not what the maintainer meant (blame: intent). -/
theorem headline_failed_of_misrendered (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P))
    (p : Scmd.Pressures.Pending) (hp : p ∈ headlinePending) (h : pendingStatus P L p = .refuted) :
    headlineTier P L H cert = .failed :=
  Core.effectiveTier_refuted _ _ (h ▸ intentStatus_mem P L H cert hp)

/-- **Today every source the headline rests on is pending** — the headline pressure's own (`pHeadline`) and the four
S50 bounds — so the headline is `open` at best on the intent layer alone, whatever the other links say. -/
theorem headline_open_of_intent_now (P : Params ι) (H : Headline ι) (cert : Option (HeadlineCert P)) :
    intentStatuses P logsNow = [.untested, .untested, .untested, .untested, .untested] ∧
    headlineTier P logsNow H cert ≠ .kernel ∧ headlineTier P logsNow H cert ≠ .evidence := by
  refine ⟨by simp [intentStatuses, headlinePending, pendingStatus_now], ?_⟩
  exact headline_open_of_pending P logsNow H cert _ (List.mem_cons_self ..) (pendingStatus_now P _)

/-- The human External is among the headline's: a refuted human link fails it (`headline_failed_of_refuted`). -/
theorem human_ext_mem (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P)) :
    humanExt P L ∈ headlineExts P L H cert :=
  List.mem_map_of_mem (List.mem_append_right _ (List.mem_singleton_self _))

/-- The GPU Externals of a flat arm are among the headline's. -/
theorem flat_exts_mem (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P)) (a : ArmPlan ι)
    (ha : a ∈ H.arms) {l : Gpu.Launch} {d : Gpu.DrawLaunch} {ck : Gpu.Checkpoint ι} {ts : List String}
    (hr : a.run = .flat l d ck ts) :
    cardExt P L a.trainCard ∈ headlineExts P L H cert ∧ dcardExt P L a.trainCard ∈ headlineExts P L H cert ∧
      cardExt P L a.drawCard ∈ headlineExts P L H cert ∧ dcardExt P L a.drawCard ∈ headlineExts P L H cert := by
  have hsub : ∀ u ∈ armUses P L a, u.ext ∈ headlineExts P L H cert := fun u hu =>
    List.mem_map_of_mem (armUse_mem ha hu)
  simp only [armUses, hr] at hsub
  exact ⟨hsub _ (List.mem_cons_self ..), hsub _ (List.mem_cons_of_mem _ (List.mem_cons_self ..)),
    hsub _ (List.mem_cons_of_mem _ (List.mem_cons_of_mem _ (List.mem_cons_self ..))),
    hsub _ (List.mem_cons_of_mem _ (List.mem_cons_of_mem _ (List.mem_cons_of_mem _ (List.mem_cons_self ..))))⟩

/-- **A refuted GPU link of any flat arm fails the headline** — the ideal link or the discrete one, on the arm's
training card or its draw card. -/
theorem headline_failed_of_gpu_refuted (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P))
    (a : ArmPlan ι) (ha : a ∈ H.arms) {l : Gpu.Launch} {d : Gpu.DrawLaunch} {ck : Gpu.Checkpoint ι}
    {ts : List String} (hr : a.run = .flat l d ck ts)
    (h : (cardExt P L a.trainCard).status = .refuted ∨ (dcardExt P L a.trainCard).status = .refuted ∨
      (cardExt P L a.drawCard).status = .refuted ∨ (dcardExt P L a.drawCard).status = .refuted) :
    headlineTier P L H cert = .failed := by
  obtain ⟨h1, h2, h3, h4⟩ := flat_exts_mem P L H cert a ha hr
  rcases h with h | h | h | h
  · exact headline_failed_of_refuted P L H cert _ h1 h
  · exact headline_failed_of_refuted P L H cert _ h2 h
  · exact headline_failed_of_refuted P L H cert _ h3 h
  · exact headline_failed_of_refuted P L H cert _ h4 h

/-- **A refuted D-B5 parity fails the gen-1 headline.** -/
theorem gen1_headline_failed_of_parity_refuted (P : Params ι) (L : Logs ι) (ck : Gpu.Checkpoint ι) (ts : List String)
    (st : String → List String) (k : Nat) (h : (parityExt P L).status = .refuted) :
    gen1HeadlineTier P L ck ts st k = .failed := by
  apply headline_failed_of_refuted P L _ none (parityExt P L) _ h
  have hrel := gen1_headline_rests_on_parity P L
  have : parityExt P L ∈ releaseExts P L Scmd.View.v6aEncode.databaseId := by rw [hrel]; simp
  obtain ⟨u, hu, hue⟩ := List.mem_map.1 this
  exact hue ▸ List.mem_map_of_mem (releaseUse_mem (H := gen1Headline ck ts st k) hu)

omit [Fintype ι] [DecidableEq ι] in
/-- The A4 arm of the gen-1 headline. -/
theorem gen1_a4_mem (ck : Gpu.Checkpoint ι) (ts : List String) (st : String → List String) (k : Nat)
    (cardOf : String → Card × Card) :
    ({ arm := "a4",
       run := .tree none { ScmdReal.Tree.a4DrawLaunch with host := (cardOf "a4").2.hostname } Scmd.Tree.Launch.a4Draw
         ck ts,
       trainCard := (cardOf "a4").1, drawCard := (cardOf "a4").2 } : ArmPlan ι) ∈
      (gen1Headline ck ts st k cardOf).arms :=
  List.mem_cons_of_mem _ (List.mem_cons_of_mem _ (List.mem_cons_self ..))

/-- **The A4 lane's open claims and premise are among the gen-1 headline's statuses** — its v6 sidecar obligations
among them (`a4_v6_obligations_open`). -/
theorem gen1_rests_on_lane (P : Params ι) (L : Logs ι) (ck : Gpu.Checkpoint ι) (ts : List String)
    (st : String → List String) (k : Nat) :
    ∀ s ∈ ScmdReal.Tree.lane.statuses, s ∈ headlineStatuses P L (gen1Headline ck ts st k) none :=
  fun _ hs => armClaims_mem (gen1_a4_mem ck ts st k _) hs

/-- **A4's v6 sidecar obligations are open**: the v6 sidecar link, the v6 gold control and the grammar contract over
the v6 rows are on the lane's open list, while what was replayed — their v5e restrictions — is on the evidence
register and folded into no arm (`armClaims`). -/
theorem a4_v6_obligations_open :
    ["Scmd.Tree.Sidecar.SidecarLink", "Scmd.Tree.GoldControl.GoldLink", "Scmd.Tree.Sampler.GrammarContractClaim"].all
      (· ∈ ScmdReal.Tree.openClaimNames) = true ∧
    ((Evidence.laneEvidence {}).map (·.claim.name)) =
      ["Scmd.Evidence.Tree.GrammarLink", "Scmd.Evidence.Tree.SidecarLinkV5e", "Scmd.Evidence.Tree.GoldLinkV5e"] := by
  decide

/-- **#13 is folded per arm**: the gen-1 headline's A0 and A1 carry the population link's computed status, A8 (the
curriculum's phased population, outside the link's domain) carries `.untested`. -/
theorem gen1_population_per_arm (E : Evidence.EvLogs) :
    Evidence.populationArmStatus E "a0" = (Evidence.populationEvidence E).status ∧
    Evidence.populationArmStatus E "a1" = (Evidence.populationEvidence E).status ∧
    Evidence.populationArmStatus E "a8" = .untested := by
  simp [Evidence.populationArmStatus, Evidence.populationArms]

/-- No GPU External covers an admitted A4 draw's records: the lane names that obligation as its permanent premise
`TreeGpuIdeal` (R-LP-2), not as an open claim. -/
theorem a4_gpu_ideal_premise :
    "ScmdReal.Tree.TreeGpuIdeal" ∈ ScmdReal.Tree.premiseNames ∧
      "ScmdReal.Tree.TreeGpuIdeal" ∉ ScmdReal.Tree.openClaimNames := by decide

/-- **The A4 draw on node1 is admitted and uncovered**: Python's real guards admit it (`S43f`'s `draw_hosts` include
node1), and an admitted tree draw is outside every GPU domain (no model predicts its records,
`ScmdReal.Tree.tree_draw_out_of_gpu_domain`), so the use adds `.untested`. -/
theorem a4_draw_uncovered (S : Gpu.Setup ι) (ck : Gpu.Checkpoint ι) (ts : List String) :
    (ScmdReal.Tree.withTree { ScmdReal.Tree.a4DrawLaunch with host := node1.hostname } Scmd.Tree.Launch.a4Draw).admits =
      true ∧
    cardDomain S node1
      (treeDrawInput { ScmdReal.Tree.a4DrawLaunch with host := node1.hostname } Scmd.Tree.Launch.a4Draw ck ts) = false := by
  have ha : (ScmdReal.Tree.withTree { ScmdReal.Tree.a4DrawLaunch with host := node1.hostname }
      Scmd.Tree.Launch.a4Draw).admits = true := by decide
  refine ⟨ha, ?_⟩
  have h := ScmdReal.Tree.tree_draw_out_of_gpu_domain S _ ck ts (by rfl) ha
  simp only [cardDomain, treeDrawInput, h, Bool.false_and]

/-- **On the third box the same A4 draw is a predicted refusal**: its hostname `ladmin-System-Product-Name` is off
`S43f`'s `draw_hosts`, `_device` exits 1 (`ScmdReal.Tree.a4_draw_refused_on_third`), and a refused draw is in every
GPU domain. -/
theorem a4_draw_refused_third :
    (ScmdReal.Tree.withTree { ScmdReal.Tree.a4DrawLaunch with host := third.hostname }
      Scmd.Tree.Launch.a4Draw).admits = false := by decide

/-- **A flat arm's S50 draw sent to either card of the third box is refused** (`_device`: its hostname
`ladmin-System-Product-Name` is off `S43f`'s `draw_hosts`): the plan predicts exit 1 there. -/
theorem flat_draw_on_third :
    ({ s50Draw with host := third.hostname } : Gpu.DrawLaunch).admits = false ∧
      ({ s50Draw with host := thirdGpu1.hostname } : Gpu.DrawLaunch).admits = false :=
  ⟨(Gpu.draw_refused_on_third _ rfl rfl rfl).1, (Gpu.draw_refused_on_third _ rfl rfl rfl).1⟩

/-- **A flat arm's S50 draw sent to `ws-rtx5080-top-gpu1` is ADMITTED**, as Python admits it: `socket.gethostname()`
there is the top box's `ws-rtx5080-top`, which IS in `S43f`'s `draw_hosts` (the round-3 plan compared the host id
`ws-rtx5080-top-gpu1` and predicted a refusal). The flat arm drawn there sends exactly this launch (`flatArm`). -/
theorem flat_draw_on_topGpu1 :
    ({ s50Draw with host := topGpu1.hostname } : Gpu.DrawLaunch).admits = true ∧
      ({ s50Draw with host := topGpu1.host } : Gpu.DrawLaunch).admits = false := by
  decide

omit [Fintype ι] [DecidableEq ι] in
/-- The flat arm the plan sends to `ws-rtx5080-top-gpu1` carries the machine's hostname. -/
theorem flatArm_topGpu1_host (ck : Gpu.Checkpoint ι) (ts : List String) :
    (flatArm "a0" Gpu.pilotLaunch node1 topGpu1 ck ts).run =
      .flat (armLaunchOn Gpu.pilotLaunch node1) { s50Draw with host := "ws-rtx5080-top" } ck ts := rfl

/-- A hypothetical card listing A8's label (none does today: `Gpu.no_host_admits_v6`). -/
def a8Card : Card := { node1 with host := "hypothetical-a8", tiersAllowed := ["pilot40m-v6-curriculum"] }

omit [Fintype ι] [DecidableEq ι] in
/-- **A8's training launch is outside every GPU link's domain on a card that admits it**: its held-out-advance
curriculum is idealisation (iii) of `Gpu.Setup.trainFollowed`. So the gen-1 headline with A8 on such a card uses an
uncovered instruction, and is capped at `open` even with every link corroborated (`headline_uncovered_open`). -/
theorem a8_train_uncovered (S : Gpu.Setup ι) :
    cardDomain S a8Card (.train (armLaunchOn Gpu.a8Launch a8Card) none) = false := by
  have hadm : (armLaunchOn Gpu.a8Launch a8Card).admits = true := by decide +kernel
  have hcur : ((armLaunchOn Gpu.a8Launch a8Card).population.curriculum.enabled &&
      (armLaunchOn Gpu.a8Launch a8Card).population.curriculum.advance == "heldout") = true := by decide +kernel
  have hf : S.trainFollowed (armLaunchOn Gpu.a8Launch a8Card) none = false := by
    simp only [Gpu.Setup.trainFollowed, hcur, Bool.not_true, Bool.and_false, Bool.false_and]
  simp only [cardDomain, Gpu.domain, hadm, hf, Bool.not_true, Bool.or_false, Bool.false_and]

/-- …and the gen-1 headline allocating A8's training to that card is not better than `open`, whatever the logs. -/
theorem gen1_a8_on_card_open (P : Params ι) (L : Logs ι) (ck : Gpu.Checkpoint ι) (ts : List String)
    (st : String → List String) (k : Nat) :
    let H := gen1Headline ck ts st k (fun a => if a = "a8" then (a8Card, node1) else (node1, node1))
    headlineTier P L H none ≠ .kernel ∧ headlineTier P L H none ≠ .evidence := by
  intro H
  apply headline_uncovered_open P L H none ⟨cardExt P L a8Card, some [(Gpu.Input.train (armLaunchOn Gpu.a8Launch a8Card) none : Gpu.Input ι)]⟩
  · apply armUse_mem (a := flatArm "a8" Gpu.a8Launch a8Card node1 ck ts) (by simp [H, gen1Headline])
    simp [armUses, flatArm]
  · show (cardDomain P.setup a8Card (Gpu.Input.train (armLaunchOn Gpu.a8Launch a8Card) none) && true) = false
    rw [a8_train_uncovered P.setup]
    rfl

/-! ### Today -/

/-- The logs as they stand, with the evidence logs `E` (the disk replays filled in, or a corrected log): every
External's log is today's (`logsNow`'s), only `ev` varies. `logsNow = logsEv {}`. -/
def logsEv (E : Evidence.EvLogs) : Logs ι := { ev := E }

omit [Fintype ι] [DecidableEq ι] in
theorem logsNow_eq : (logsNow : Logs ι) = logsEv {} := rfl

/-- Every GPU link with an empty log is `untested` (`Gpu.gpuLink_untested`, per card). -/
theorem card_untested_now (P : Params ι) (c : Card) : (cardExt P logsNow c).status = .untested :=
  Ext.status_nil (cardExt P logsNow c) rfl

/-- Every discrete GPU link is `untested` today: no bundle replayed. -/
theorem dcard_untested_now (P : Params ι) (c : Card) : (dcardExt P logsNow c).status = .untested :=
  Ext.status_nil (dcardExt P logsNow c) rfl

/-- **Today the headline is `open` or `failed`, never better** (the round-1 name; `headline_open_or_failed` holds
at any logs). -/
theorem headline_open_or_failed_now (P : Params ι) (H : Headline ι) (cert : Option (HeadlineCert P)) :
    headlineTier P logsNow H cert ≠ .kernel ∧ headlineTier P logsNow H cert ≠ .evidence :=
  headline_open_or_failed P logsNow H cert

/-- The round-7 refutation of #11 blamed the law, not the optimizer or the checker (`Core.blame false .refuting`): the
dense model (`Scmd.Evidence.StepTokens.denseModel`, refuted on all 300 rows, `denseLog_refuted`) was replaced by the
canvas-priced one, which the same rows corroborate. -/
theorem stepTokens_blame : Core.blame false .refuting = some .law := rfl

/-- The corpus log corroborates the corpus link at a model state that holds the two releases' records and on which
the proved checkers give the observed certificate's verdicts. -/
theorem corpusLog_status (ms : Scmd.Corpus.MState)
    (hrec : ms.flat.recorded.map Scmd.Corpus.Digest.hex = some Scmd.Corpus.pinnedDatabaseId)
    (hart : Scmd.Corpus.articleVerdicts ms.flat (Scmd.Corpus.hexDigest? Scmd.Corpus.pinnedDatabaseId) =
      Scmd.Corpus.v6bArticles)
    (hrel : ms.release = Scmd.Corpus.pinnedRelease) (hbeta : ms.beta = Scmd.Corpus.betaRelease) :
    Core.status (Core.replay Scmd.Corpus.model Scmd.Corpus.domain ms corpusLog) = .corroborated := by
  have h0 := Scmd.Corpus.v6bCert_corroborates ms hrec hart
  have hpb : (Scmd.Corpus.pinnedPath == Scmd.Corpus.betaPath) = false := by decide
  have h1 : Core.classify Scmd.Corpus.model Scmd.Corpus.domain ms
      ⟨1, Scmd.Corpus.inspectPinned, { exit := 0, release := some Scmd.Corpus.pinnedRelease, cert := none }⟩ =
      .corroborating := by
    simp only [Core.classify, Scmd.Corpus.model, Scmd.Corpus.predict, Scmd.Corpus.inspectPinned, Scmd.Corpus.near,
      hrel, hpb, Bool.false_eq_true, ↓reduceIte]
    decide
  have h2 : Core.classify Scmd.Corpus.model Scmd.Corpus.domain ms
      ⟨2, Scmd.Corpus.inspectBeta, { exit := 0, release := some Scmd.Corpus.betaRelease, cert := none }⟩ =
      .corroborating := by
    simp only [Core.classify, Scmd.Corpus.model, Scmd.Corpus.predict, Scmd.Corpus.inspectBeta, Scmd.Corpus.near,
      hbeta, beq_self_eq_true, ↓reduceIte]
    decide
  have hr : Core.replay Scmd.Corpus.model Scmd.Corpus.domain ms corpusLog =
      [.corroborating, .corroborating, .corroborating] := by
    simp only [corpusLog, Core.replay]
    exact congrArg₂ List.cons h0 (congrArg₂ List.cons h1 (congrArg₂ List.cons h2 rfl))
  rw [hr]
  rfl

/-- Every arm's uses are `untested` at today's logs, whatever the evidence logs: no GPU bundle and no A4 lane
registry observation has been replayed. -/
theorem armUses_untested_ev (P : Params ι) (E : Evidence.EvLogs) (a : ArmPlan ι) :
    ∀ u ∈ armUses P (logsEv E) a, u.ext.status = .untested := by
  intro u hu
  rcases a with ⟨arm, run, tc, dc⟩
  cases run with
  | flat l d ck ts =>
    simp only [armUses, List.mem_cons, List.mem_nil_iff, or_false] at hu
    rcases hu with rfl | rfl | rfl | rfl <;> exact Ext.status_nil _ rfl
  | tree t d g ck ts =>
    simp only [armUses, List.mem_cons, List.mem_nil_iff, or_false] at hu
    rcases hu with rfl | rfl | rfl | rfl | rfl | rfl <;> exact Ext.status_nil _ rfl

/-- The round-6 name, at `logsNow`. -/
theorem armUses_untested_now (P : Params ι) (a : ArmPlan ι) :
    ∀ u ∈ armUses P logsNow a, u.ext.status = .untested :=
  armUses_untested_ev P {} a

/-- Every slice's control uses are `untested` at today's logs: no control bundle has been replayed. -/
theorem controlUses_untested_ev (P : Params ι) (E : Evidence.EvLogs) (cp : ControlPlan ι) :
    ∀ u ∈ controlUses P (logsEv E) cp, u.ext.status = .untested := by
  intro u hu
  simp only [controlUses, List.mem_cons, List.mem_nil_iff, or_false] at hu
  rcases hu with rfl | rfl <;> exact Ext.status_nil _ rfl

theorem controlUses_untested_now (P : Params ι) (cp : ControlPlan ι) :
    ∀ u ∈ controlUses P logsNow cp, u.ext.status = .untested :=
  controlUses_untested_ev P {} cp

omit [Fintype ι] [DecidableEq ι] in
/-- Every pending confirmation is `untested` at today's human log, whatever the evidence logs. -/
theorem pendingStatus_ev (P : Params ι) (E : Evidence.EvLogs) (p : Scmd.Pressures.Pending) :
    pendingStatus P (logsEv E) p = .untested :=
  pendingStatus_now P p

omit [Fintype ι] [DecidableEq ι] in
theorem releaseGap_untested (db : String) : ∀ s ∈ releaseGap db, s = .untested := by
  intro s hs
  unfold releaseGap at hs
  split at hs
  · cases hs
  · simpa using hs

/-- The lane's own statuses (open claims and premise) are `untested`. -/
theorem lane_statuses_untested : ∀ s ∈ ScmdReal.Tree.lane.statuses, s = .untested := by decide

omit [Fintype ι] [DecidableEq ι] in
/-- An arm's own statuses are `untested` or an evidenced claim's computed status. -/
theorem armClaims_cases (L : Logs ι) (a : ArmPlan ι) (s : Core.Status) (hs : s ∈ armClaims L a) :
    s = .untested ∨ s ∈ Evidence.evidenceStatuses L.ev := by
  rcases a with ⟨arm, run, tc, dc⟩
  cases run with
  | flat l d ck ts =>
    simp only [armClaims, List.mem_cons] at hs
    rcases hs with rfl | hs
    · rcases Evidence.populationArmStatus_cases L.ev arm with h | h
      · exact .inl h
      · exact .inr h
    · split at hs
      · simp only [List.mem_singleton] at hs
        exact .inr (hs ▸ Evidence.depsRemoved_status_mem L.ev)
      · cases hs
  | tree t d g ck ts =>
    simp only [armClaims] at hs
    exact .inl (lane_statuses_untested s hs)

/-- **What holds the headline open, precisely** — at any logs:
1. the GPU-ideal premise (`chainPremises`, R-LP-2): `untested` permanently (`headline_capped_by_premise`);
2. the four OPEN chain claims (`chainClaims`: `BetaArticlesClaim`, `RefusalTallyClaim`, `StepCouplingClaim`,
   `CampaignIsObservedClaim`), one `.untested` each;
3. for A4, the lane's five open claims (`EstimatorClaim`, `TtLink`, and the v6 obligations `SidecarLink`,
   `GoldLink`, `GrammarContractClaim`) and its premise `TreeGpuIdeal`; for A8, #13's population link (outside its
   domain, `.untested`);
4. every pending confirmation the headline's sources await (`intentStatuses`; five, unanswered today);
and, beside them, every uncovered use and every External with no replayed log (`Use.statuses`). Each item alone caps
the tier at `open`; item 1 cannot be discharged by any log. -/
theorem headline_open_reasons (P : Params ι) (L : Logs ι) (H : Headline ι) (cert : Option (HeadlineCert P)) :
    (∀ p ∈ chainPremises, premiseStatus p ∈ headlineStatuses P L H cert ∧ premiseStatus p = .untested) ∧
    OpenClaim.names chainClaims = ["Scmd.Corpus.Parity.BetaArticlesClaim", "Scmd.View.RefusalTallyClaim",
      "Scmd.Store.StepCouplingClaim", "Scmd.Score.External.CampaignIsObservedClaim"] ∧
    Core.Status.untested ∈ headlineStatuses P L H cert ∧
    ScmdReal.Tree.openClaimNames = ["Scmd.Tree.EstimatorClaim", "Scmd.Tree.GoldControl.TtLink",
      "Scmd.Tree.Sidecar.SidecarLink", "Scmd.Tree.GoldControl.GoldLink", "Scmd.Tree.Sampler.GrammarContractClaim"] ∧
    ScmdReal.Tree.premiseNames = ["ScmdReal.Tree.TreeGpuIdeal"] ∧
    (∀ p ∈ headlinePending, pendingStatus P L p ∈ headlineStatuses P L H cert) :=
  ⟨fun p hp => ⟨chainPremise_mem P L H cert hp, rfl⟩, rfl, chainClaims_untested_mem P L H cert, rfl, rfl,
   fun _ hp => intentStatus_mem P L H cert hp⟩

/-- **The gen-1 headline is exactly `open` once nothing it rests on is refuted** — for any allocation of cards,
checkpoint, population and certificate, at today's logs with ANY evidence logs `E` that refute nothing (e.g. the
disk replays filled with what the Smoke readers read, all corroborated, and a corrected step-token log), at a model
state the 2026-10-24 corpus observations corroborate (`corpusLog_status`) and where the D-B5 parity holds
(`Parity.ParityHolds`): every observed link is corroborated (corpus, parity, the tokenizer's commands and read-backs,
view, the post-build's commands and read-backs, hosts, gate, repository, the maintainer), every other registry link
it uses is `untested` (codec, assembler, verifier, store, run provenance, scorer, floor, both GPU Externals of every
card, every slice's text controls, the A4 lane's registry Externals), and what holds it at `open` is
`headline_open_reasons`. With `E := {}` the hypothesis holds (`Evidence.evidenceStatuses_now`), which is
`headline_open_now`. -/
theorem headline_open_of_ev (P : Params ι) (E : Evidence.EvLogs)
    (hE : ∀ s ∈ Evidence.evidenceStatuses E, s ≠ .refuted) (ck : Gpu.Checkpoint ι) (ts : List String)
    (st : String → List String) (k : Nat) (cardOf : String → Card × Card) (cert : Option (HeadlineCert P))
    (hrec : P.corpus.flat.recorded.map Scmd.Corpus.Digest.hex = some Scmd.Corpus.pinnedDatabaseId)
    (hart : Scmd.Corpus.articleVerdicts P.corpus.flat (Scmd.Corpus.hexDigest? Scmd.Corpus.pinnedDatabaseId) =
      Scmd.Corpus.v6bArticles)
    (hrel : P.corpus.release = Scmd.Corpus.pinnedRelease) (hbeta : P.corpus.beta = Scmd.Corpus.betaRelease)
    (hP : Scmd.Corpus.Parity.ParityHolds P.parity) :
    headlineTier P (logsEv E) (gen1Headline ck ts st k cardOf) cert = .open := by
  have hc : (corpusExt P (logsEv E : Logs ι)).status = .corroborated := corpusLog_status P.corpus hrec hart hrel hbeta
  have hp : (parityExt P (logsEv E : Logs ι)).status = .corroborated :=
    Scmd.Corpus.Parity.parityLog_corroborates P.parity hP
  have hf : (fitExt P (logsEv E : Logs ι)).status = .corroborated := Scmd.Tok.Fit.fitLink_status P.recipe
  have hfr : (fitReadBackExt (logsEv E : Logs ι)).status = .corroborated := Scmd.Tok.Fit.readBack_status
  have hv : (viewExt (logsEv E : Logs ι)).status = .corroborated := Scmd.View.buildLog20261024_status
  have hpb : (postBuildExt (logsEv E : Logs ι)).status = .corroborated := Scmd.View.PostBuild.commandLog_status
  have hpr : (postBuildReadBackExt (logsEv E : Logs ι)).status = .corroborated :=
    Scmd.View.PostBuild.readBack_status
  have hhu : (humanExt P (logsEv E : Logs ι)).status = .corroborated := human_corroborated P
  have hh : (hostsExt (logsEv E : Logs ι)).status = .corroborated := Hosts.log20261024_status
  have hg : (gateExt (logsEv E : Logs ι)).status = .corroborated := Gate.log20261024_status
  have hrp : (repoExt (logsEv E : Logs ι)).status = .corroborated := Repo.log20261024_status
  have hext : ∀ u ∈ headlineUses P (logsEv E) (gen1Headline ck ts st k cardOf) cert, u.ext.status ≠ .refuted := by
    intro u hu
    simp only [headlineUses, List.mem_append, List.mem_singleton] at hu
    rcases hu with ((((hu | hu) | hu) | hu) | hu) | hu
    · have h : (gen1Headline ck ts st k cardOf).spec.databaseId = Scmd.Corpus.betaDatabaseId := by
        show Scmd.View.v6aEncode.databaseId = Scmd.Corpus.betaDatabaseId
        decide
      simp only [releaseUses, h, ↓reduceIte, List.mem_cons, List.mem_nil_iff, or_false] at hu
      rcases hu with rfl | rfl
      · dsimp only; rw [hc]; decide
      · dsimp only; rw [hp]; decide
    · simp only [sharedUses, List.mem_cons, List.mem_nil_iff, or_false] at hu
      rcases hu with rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl | rfl <;> dsimp only
      · rw [hf]; decide
      · rw [hfr]; decide
      · rw [Ext.status_nil _ rfl]; decide
      · rw [hv]; decide
      · rw [hpb]; decide
      · rw [hpr]; decide
      · rw [Ext.status_nil _ rfl]; decide
      · rw [Ext.status_nil _ rfl]; decide
      · rw [Ext.status_nil _ rfl]; decide
      · rw [Ext.status_nil _ rfl]; decide
      · rw [Ext.status_nil _ rfl]; decide
      · rw [hh]; decide
      · rw [hg]; decide
      · rw [hrp]; decide
    · subst hu; dsimp only [scoreUse]; rw [Ext.status_nil _ rfl]; decide
    · obtain ⟨a, _, hu⟩ := List.mem_flatMap.1 hu
      rw [armUses_untested_ev P E a u hu]; decide
    · obtain ⟨cp, _, hu⟩ := List.mem_flatMap.1 hu
      rw [controlUses_untested_ev P E cp u hu]; decide
    · simp only [intentUses, List.mem_singleton] at hu
      subst hu; dsimp only; rw [hhu]; decide
  apply effectiveTier_open_of _ _ (proofTier_le cert) _ (headline_capped_by_premise P (logsEv E) _ cert)
  intro s hs
  simp only [headlineStatuses, List.mem_append] at hs
  rcases hs with (((((hs | hs) | hs) | hs) | hs) | hs) | hs
  · obtain ⟨u, hu, hs⟩ := List.mem_flatMap.1 hs
    rcases Use.mem_statuses hs with rfl | rfl
    · exact hext u hu
    · decide
  · rw [releaseGap_untested _ s hs]; decide
  · simp only [List.mem_map] at hs
    obtain ⟨_, _, rfl⟩ := hs
    decide
  · exact hE s (Evidence.chainEvidence_status_mem hs)
  · simp only [List.mem_map] at hs
    obtain ⟨p, _, rfl⟩ := hs
    rw [premiseStatus_untested]; decide
  · obtain ⟨a, _, hs⟩ := List.mem_flatMap.1 hs
    rcases armClaims_cases (logsEv E) a s hs with h | h
    · rw [h]; decide
    · exact hE s h
  · simp only [intentStatuses, List.mem_map] at hs
    obtain ⟨p, _, rfl⟩ := hs
    rw [pendingStatus_ev]; decide

/-- **The step-token log is replaceable by any non-refuting one**: replace it and keep every other recorded log, and
the gen-1 headline is `open` (round 7's statement that this log was the only blocker; since round 8 today's log is
itself such a log, `stepTokens_now_not_refuted`, and `headline_open_now` is the direct statement). -/
theorem headline_open_of_stepTokens (P : Params ι) (xs : List (Core.Observation Scmd.Evidence.StepTokens.surface))
    (hx : Evidence.stepTokensStatus { stepTokens := xs } ≠ .refuted) (ck : Gpu.Checkpoint ι) (ts : List String)
    (st : String → List String) (k : Nat) (cardOf : String → Card × Card) (cert : Option (HeadlineCert P))
    (hrec : P.corpus.flat.recorded.map Scmd.Corpus.Digest.hex = some Scmd.Corpus.pinnedDatabaseId)
    (hart : Scmd.Corpus.articleVerdicts P.corpus.flat (Scmd.Corpus.hexDigest? Scmd.Corpus.pinnedDatabaseId) =
      Scmd.Corpus.v6bArticles)
    (hrel : P.corpus.release = Scmd.Corpus.pinnedRelease) (hbeta : P.corpus.beta = Scmd.Corpus.betaRelease)
    (hP : Scmd.Corpus.Parity.ParityHolds P.parity) :
    headlineTier P (logsEv { stepTokens := xs }) (gen1Headline ck ts st k cardOf) cert = .open := by
  apply headline_open_of_ev P _ _ ck ts st k cardOf cert hrec hart hrel hbeta hP
  obtain ⟨h1, h2, h3, h4, h5, h6, h7, _⟩ := Evidence.literal_statuses_now
  obtain ⟨d1, d2, d3, d4, d5, d6, d7, d8, d9⟩ := Evidence.disk_statuses_now
  intro s hs
  rw [Evidence.evidenceStatuses_eq] at hs
  have e1 : Evidence.hashesStatus { stepTokens := xs } = .corroborated := h1
  have e2 : Evidence.layoutStatus { stepTokens := xs } = .corroborated := h2
  have e3 : Evidence.ruleStatus { stepTokens := xs } = .corroborated := h3
  have e4 : Evidence.trainRowsStatus { stepTokens := xs } = .corroborated := h4
  have e5 : Evidence.grammarStatus { stepTokens := xs } = .corroborated := h5
  have e6 : Evidence.sidecarStatus { stepTokens := xs } = .corroborated := h6
  have e7 : Evidence.goldStatus { stepTokens := xs } = .corroborated := h7
  have f1 : Evidence.bucketsStatus { stepTokens := xs } = .untested := d1
  have f2 : Evidence.checkpointStatus { stepTokens := xs } = .untested := d2
  have f3 : Evidence.assemblyStatus { stepTokens := xs } = .untested := d3
  have f4 : Evidence.loadsStatus { stepTokens := xs } = .untested := d4
  have f5 : Evidence.populationStatus { stepTokens := xs } = .untested := d5
  have f6 : Evidence.decodeStatus { stepTokens := xs } = .untested := d6
  have f7 : Evidence.denseStatus { stepTokens := xs } = .untested := d7
  have f8 : Evidence.textGuardStatus { stepTokens := xs } = .untested := d8
  have f9 : Evidence.depsRemovedStatus { stepTokens := xs } = .untested := d9
  rw [e1, e2, e3, e4, e5, e6, e7, f1, f2, f3, f4, f5, f6, f7, f8, f9] at hs
  simp only [List.mem_cons, List.not_mem_nil, or_false] at hs
  rcases hs with h | h | h | h | h | h | h | h | h | h | h | h | h | h | h | h | h | h | h <;>
    (subst h; first | exact hx | decide)

/-- **Today's gen-1 headline is exactly `open`** — for any allocation of cards, checkpoint, population and
certificate, at a model state the 2026-10-24 corpus observations corroborate and where the D-B5 parity holds. No log
refutes: the nine Lean-literal evidence logs replay corroborated (#11 included, since round 8 prices a step from its
drained canvases), the ten disk logs are `untested` in the kernel's view (`Evidence.evidenceStatuses_now`), and
every observed registry link corroborates. What holds it at `open` is `headline_open_reasons` — permanently the
GPU-ideal premise (R-LP-2). It replaces round 7's `headline_failed_now`, which no longer holds. -/
theorem headline_open_now (P : Params ι) (ck : Gpu.Checkpoint ι) (ts : List String) (st : String → List String)
    (k : Nat) (cardOf : String → Card × Card) (cert : Option (HeadlineCert P))
    (hrec : P.corpus.flat.recorded.map Scmd.Corpus.Digest.hex = some Scmd.Corpus.pinnedDatabaseId)
    (hart : Scmd.Corpus.articleVerdicts P.corpus.flat (Scmd.Corpus.hexDigest? Scmd.Corpus.pinnedDatabaseId) =
      Scmd.Corpus.v6bArticles)
    (hrel : P.corpus.release = Scmd.Corpus.pinnedRelease) (hbeta : P.corpus.beta = Scmd.Corpus.betaRelease)
    (hP : Scmd.Corpus.Parity.ParityHolds P.parity) :
    headlineTier P logsNow (gen1Headline ck ts st k cardOf) cert = .open :=
  headline_open_of_ev P {} Evidence.evidenceStatuses_now ck ts st k cardOf cert hrec hart hrel hbeta hP

/-- **Today's #11 log, the hypothesis `headline_open_of_stepTokens` asks for**: the recorded step-token log does not
refute (it corroborates, 300/300). -/
theorem stepTokens_now_not_refuted :
    Evidence.stepTokensStatus { stepTokens := Scmd.Evidence.StepTokens.log20261024 } ≠ .refuted := by
  rw [show Evidence.stepTokensStatus { stepTokens := Scmd.Evidence.StepTokens.log20261024 } = .corroborated from
    Scmd.Evidence.StepTokens.log20261024_status]
  decide

/-! ## 8. One verdict type from the verifier to the score -/

/-- The scorer's verdict IS the verifier's (`Scmd.Score.Verdict` is an `abbrev` of `Scmd.Verify.Verdict`). -/
theorem score_verdict_is_verifier_verdict : Scmd.Score.Verdict = Scmd.Verify.Verdict := rfl

/-- The registered verifier observable reads a `verdicts.jsonl` line into the very type pass@k counts, and the
scorer's join reads the same line's spelling back to the same verdict. -/
theorem verify_score_chain (r : Scmd.Store.VerdictRecord) (v : Scmd.Verify.Verdict) (h : r.verdict = v.name) :
    Scmd.Verify.Observable.verdictOf r = some v ∧ Scmd.Score.External.verdictOfName r.verdict = v := by
  refine ⟨Scmd.Verify.Observable.verdictOf_name r v h, ?_⟩
  rw [h]
  exact Scmd.Pressures.verdictOfName_name v

end ScmdReal.Pipeline
