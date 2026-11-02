# LeanPrince Core: a minimal trusted language for External, Actuator, Observable and Pressure

Oct 18, 2026 · @Leo

The core is six declarations and three theorems. Everything a project says about the world is a premise of a theorem, never an axiom, and every failure names the layer it came from.

## The principles

Leo laid these out on 2026-10-18, in this order. The Lean below follows them one by one.

1. **Laws below, proof above.** Actuator specs are the trusted base. Everything above them is checked in Lean. Every failure lands on one named layer: mis-formalized, not trusted, proof wrong, spec broken, assumption broken.
2. **The observable is the actual stimulus received.** For a GPU it is the result of a computation, read from a file, from RAM, or from a register. It is the one thing that comes back from the world, and it is bytes until something parses it.
3. **Intent and its model have the same structure as observable and actuator model.** The human is a boundary. Words are its observables. Transcription is the actuator. Confirmation is the corroborating observation. Only the comparator differs: a human judgement above, a decidable check below.
4. **The trusted core is a small pure Lean language**: External, Observable, Actuator, internal Lean model. Intent management, git hooks, roles, stages and dashboards are not core. They are clients of it.
5. **A requirement is an observable from the human that becomes a pressure on the internal model.** Resolving that pressure may require non-human observables, and obtaining those requires well-defined actuators, orchestrated to get observables back.
6. **Development is two kinds of work.** Build the actuator and observable surface and record the link between them, so the Lean-side model approximates the blackbox within stated tolerances. Then resolve the pressure by leveraging the actuators that exist.

## The core in Lean

The whole core is 269 lines in one file plus 38 lines of instances. It imports nothing but the Lean prelude. Each part below is the file as built, followed by what it says.

### 1. Surface, external, trace

```lean
namespace Core

abbrev Id := String

/-- The surface of an external: the type of inputs we can send and the type of observables that come back. Both are
plain Lean data. The external's own state is not part of the surface. -/
structure Surface where
  Input : Type
  Obs : Type

/-- An external is known only through a state we never inspect and a step relation we never hold as a value.
`step s i o s'`: from state `s`, instruction `i` can give back observable `o` and leave the external in `s'`. -/
structure External (S : Surface) where
  State : Type
  step : State → S.Input → S.Obs → State → Prop

/-- A trace: the inputs sent and the observables that came back, in order. -/
abbrev Trace (S : Surface) := List (S.Input × S.Obs)

/-- The external running a plan: a trace it can produce. -/
inductive Runs {S : Surface} (E : External S) : E.State → List S.Input → Trace S → E.State → Prop
  | nil {s : E.State} : Runs E s [] [] s
  | cons {s s' s'' : E.State} {i : S.Input} {o : S.Obs} {is : List S.Input} {t : Trace S} :
      E.step s i o s' → Runs E s' is t s'' → Runs E s (i :: is) ((i, o) :: t) s''
```

The external is a structure whose `step` field is a `Prop`-valued relation. No value of that type is ever constructed. Every theorem takes an `External` as a parameter, so the real world is universally quantified over, which is the opposite of assuming it. `Runs` is the only thing said about real executions: a plan ran and a trace came back.

### 2. Actuator and observable

```lean
inductive Channel
  | exec | script | rest | kernelLaunch | words | other (name : String)
  deriving Repr, DecidableEq

/-- An actuator: how inputs reach the external, and which inputs it admits (its instruction set). -/
structure Actuator (S : Surface) where
  id : Id
  channel : Channel
  admits : S.Input → Bool

/-- An observable: how a value of the observable type is read back. `read` is the trusted parser: the one piece of
code between the world's bytes and a Lean value. -/
structure Observable (S : Surface) where
  id : Id
  instrument : Id
  channel : Channel
  read : ByteArray → Option S.Obs
```

The two sides of the surface. The actuator says what can be sent. The observable says how what comes back is turned from bytes into a Lean value. The `read` field is the trusted parser, written down as data so that it is visible rather than hidden in a shell.

### 3. The internal model

```lean
/-- The model of an external: a state we do inspect, a prediction of what comes back, a transition, and a tolerance
per instruction: when an observed value counts as the predicted one (`exact`: equality; `bounded`: anything else). -/
structure Model (S : Surface) where
  MState : Type
  predict : MState → S.Input → S.Obs
  next : MState → S.Input → MState
  near : S.Input → S.Obs → S.Obs → Bool

/-- The predicted trace and final model state of a plan. -/
def Model.run {S : Surface} (m : Model S) (ms : m.MState) : List S.Input → Trace S × m.MState
  | [] => ([], ms)
  | i :: is =>
    let r := m.run (m.next ms i) is
    ((i, m.predict ms i) :: r.1, r.2)

/-- Control `exact` on an instruction: its tolerance is equality. -/
def Model.exactOn {S : Surface} (m : Model S) (i : S.Input) : Prop :=
  ∀ a b, m.near i a b = true → a = b

/-- A real trace is within the model's tolerance of a predicted one: the same inputs, each observed value near the
predicted one. -/
inductive NearTrace {S : Surface} (m : Model S) : Trace S → Trace S → Prop
  | nil : NearTrace m [] []
  | cons {i : S.Input} {p o : S.Obs} {t t' : Trace S} :
      m.near i p o = true → NearTrace m t t' → NearTrace m ((i, p) :: t) ((i, o) :: t')
```

The model is deterministic and inspectable where the external is relational and opaque. `near` is the tolerance, per instruction, and it is a `Bool` so that every comparison with the world is decidable. `exactOn` is what LeanPrince calls control `exact`; everything else is `bounded`.

### 4. The link, and the first theorem

```lean
/-- A domain: the inputs under which the link is claimed. Outside it the model promises nothing. -/
abbrev Domain (S : Surface) := S.Input → Bool

/-- The link between an external and its model: a simulation up to tolerance, inside the domain. `R` relates the
external's state to the model's. This is the law an actuator library states. It is never an axiom: it is the premise
of every transfer to the real world. -/
def Link {S : Surface} (E : External S) (m : Model S) (D : Domain S) (R : E.State → m.MState → Prop) : Prop :=
  ∀ s ms i o s', D i = true → R s ms → E.step s i o s' →
    m.near i (m.predict ms i) o = true ∧ R s' (m.next ms i)

/-- Laws below, proof above: under the link, every real run of an in-domain plan stays within tolerance of the
model's run, and the final states stay related. -/
theorem link_sound {S : Surface} {E : External S} {m : Model S} {D : Domain S} {R : E.State → m.MState → Prop}
    (hL : Link E m D R) {plan : List S.Input} {s s' : E.State} {t : Trace S} (ms : m.MState)
    (hD : ∀ i ∈ plan, D i = true) (hR : R s ms) (hRuns : Runs E s plan t s') :
    NearTrace m (m.run ms plan).1 t ∧ R s' (m.run ms plan).2 := by
  revert hD hR
  induction hRuns generalizing ms with
  | nil =>
    intro _ hR
    exact ⟨.nil, hR⟩
  | @cons s₀ s₁ s₂ i o is t' hstep _ ih =>
    intro hD hR
    have hi : D i = true := hD i (by simp)
    have ⟨hnear, hR'⟩ := hL _ _ _ _ _ hi hR hstep
    have ⟨ht, hR''⟩ := ih (m.next ms i) (fun j hj => hD j (by simp [hj])) hR'
    exact ⟨.cons hnear ht, hR''⟩
```

`Link` is the one shape every law about an external takes: a simulation relation up to tolerance, inside a domain. It is the actuator library of the diagram. `link_sound` is tolerance composition: one step within tolerance, by induction, gives a whole plan within tolerance. It is proved once, generically, and never again per actuator.

### 5. Observations, classes, status

```lean
/-- One observation: its position in the log, the input sent, the value read back. -/
structure Observation (S : Surface) where
  n : Nat
  input : S.Input
  obs : S.Obs

/-- What one observation says about the model. -/
inductive Class
  | corroborating | refuting | outOfDomain
  deriving Repr, DecidableEq

/-- Classify one observation at the model state it was taken in. -/
def classify {S : Surface} (m : Model S) (D : Domain S) (ms : m.MState) (x : Observation S) : Class :=
  if D x.input then
    if m.near x.input (m.predict ms x.input) x.obs then .corroborating else .refuting
  else .outOfDomain

/-- Replay a log against the model: each observation is classified at the state its predecessors leave. -/
def replay {S : Surface} (m : Model S) (D : Domain S) : m.MState → List (Observation S) → List Class
  | _, [] => []
  | ms, x :: xs => classify m D ms x :: replay m D (m.next ms x.input) xs

/-- The status of a link, from the classes of its observations. Computed, never written. -/
inductive Status
  | corroborated | untested | refuted
  deriving Repr, DecidableEq

def status (cs : List Class) : Status :=
  if Class.refuting ∈ cs then .refuted
  else if Class.corroborating ∈ cs then .corroborated
  else .untested

/-- Refutations are sticky: more observations never clear one. Only a change of model or domain can. -/
theorem status_refuted_sticky (cs more : List Class) (h : status cs = .refuted) :
    status (cs ++ more) = .refuted := by
  unfold status at h ⊢
  by_cases hc : Class.refuting ∈ cs
  · simp [hc]
  · exfalso
    simp only [hc, ↓reduceIte] at h
    split at h <;> exact absurd h (by decide)
```

An observation is a Lean value, not a hash. The classification compares it with the model's prediction, in Lean, and the status of the link is a function of the log. Stickiness is a theorem: re-running until it passes cannot clear a refutation.

### 6. Tier

```lean
/-- `T0 kernel < T1 evidence < T3 open < T4 failed`; smaller is stronger; composition is weakest wins. -/
inductive Tier
  | kernel | evidence | «open» | failed
  deriving Repr, DecidableEq

def Tier.toNat : Tier → Nat
  | .kernel => 0 | .evidence => 1 | .open => 2 | .failed => 3

def Tier.join (a b : Tier) : Tier := if a.toNat < b.toNat then b else a

def Status.tier : Status → Tier
  | .corroborated => .evidence
  | .untested => .open
  | .refuted => .failed

/-- The tier of a result whose proof has tier `d` and which rests on links with statuses `ss`. -/
def effectiveTier (d : Tier) (ss : List Status) : Tier :=
  ss.foldl (fun t s => t.join s.tier) d

/-- A result is at the kernel tier exactly when its proof is and it rests on no link at all. -/
theorem effectiveTier_kernel_iff (d : Tier) (ss : List Status) :
    effectiveTier d ss = .kernel ↔ d = .kernel ∧ ss = []

/-- A result resting on a refuted link is failed, whatever its proof. -/
theorem effectiveTier_refuted (d : Tier) (ss : List Status) (h : .refuted ∈ ss) :
    effectiveTier d ss = .failed
```

The lattice is LeanPrince's with `deferred` removed, since deferral is a management decision, not an assurance fact. The two theorems are carried over with their proofs. The kernel tier is reachable only by a result that rests on no link, which is the formal reading of "laws below, proof above".

### 7. Blame

```lean
inductive Layer
  | intent | model | optimizer | checker | law | external
  deriving Repr, DecidableEq

/-- Who an observation blames. On the human surface a refutation is a mis-formalization: the words and the claims
disagree. On any other surface it is a broken spec: the law stated of the external does not hold of this one. Out of
the domain the assumption was broken: nothing was promised there. -/
def blame (human : Bool) : Class → Option Layer
  | .corroborating => none
  | .refuting => some (if human then .intent else .law)
  | .outOfDomain => some .external

/-- An observation never blames the optimizer or the checker: a plan is checked, not trusted, and a checked proof is
the kernel's. -/
theorem blame_never_optimizer_or_checker (h : Bool) (c : Class) :
    blame h c ≠ some .optimizer ∧ blame h c ≠ some .checker := by
  cases h <;> cases c <;> decide
```

This is the right-hand column of the diagram as a function. Every observation that is not corroborating names exactly one layer, and two layers can never be named by an observation: the optimizer, because its plans are checked, and the checker, because the kernel checked it.

### 8. Pressure, certificate, transfer

```lean
/-- A pressure on the model: a goal over the predicted trace and final state, its provenance (the observation on the
human surface it formalizes), and the domain it lives in. -/
structure Pressure (S : Surface) (m : Model S) where
  id : Id
  source : Id
  domain : Domain S
  goal : Trace S → m.MState → Prop

/-- A plan resolves a pressure in the model: the certificate. Kernel-checked, resting on no law. -/
def Resolves {S : Surface} {m : Model S} (p : Pressure S m) (ms : m.MState) (plan : List S.Input) : Prop :=
  (∀ i ∈ plan, p.domain i = true) ∧ p.goal (m.run ms plan).1 (m.run ms plan).2

/-- A goal is tolerant when it survives the model's tolerance: holding of a predicted trace, it holds of every real
trace within tolerance of it. A goal that only reads exact instructions is tolerant trivially. -/
def Pressure.Tolerant {S : Surface} {m : Model S} (p : Pressure S m) : Prop :=
  ∀ t t' ms, NearTrace m t t' → p.goal t ms → p.goal t' ms

/-- The transfer: a certificate, a tolerant goal and the link give the goal of every real run. The only premise about
the world is `Link`; its status (section 5) sets the tier (section 6). -/
theorem resolve_sound {S : Surface} {E : External S} {m : Model S} {R : E.State → m.MState → Prop}
    (p : Pressure S m) (hT : p.Tolerant) (hL : Link E m p.domain R)
    {ms : m.MState} {plan : List S.Input} (hC : Resolves p ms plan)
    {s s' : E.State} {t : Trace S} (hR : R s ms) (hRuns : Runs E s plan t s') :
    p.goal t (m.run ms plan).2 ∧ R s' (m.run ms plan).2 := by
  have ⟨hnear, hR'⟩ := link_sound hL ms hC.1 hR hRuns
  exact ⟨hT _ _ _ hnear hC.2, hR'⟩

end Core
```

A pressure is a goal with a provenance: the id of the human observation it formalizes. `Resolves` is the certificate the untrusted optimizer must produce and the kernel checks. It mentions no external. `resolve_sound` is the whole diagram in one statement: a certificate, a goal that tolerates the model's error, and the link give the goal of every real run. Its premises are exactly the layers: `hC` the checker, `hT` the model, `hL` the law, `hRuns` the external.

### 9. The two surfaces every project has

```lean
namespace Core.Sandbox

/-- Evidence as an instance: argv in; exit code and stdout hash out. -/
abbrev surface : Surface := { Input := List String, Obs := Nat × String }

/-- The model of a check: it predicts an expected exit and hash per argv; `exitOnly` relaxes the tolerance to the
exit code. A test suite has no state worth modelling. -/
def model (expected : List String → Nat × String) (exitOnly : List String → Bool) : Model surface :=
  { MState := Unit, predict := fun _ argv => expected argv, next := fun _ _ => (),
    near := fun argv p o => if exitOnly argv then p.1 == o.1 else p == o }

end Core.Sandbox

namespace Core.Human

/-- What can be sent to a human: nothing (listen), or a rendering with a request to confirm it. -/
inductive Prompt
  | listen
  | confirm (rendering : String)

/-- The human surface: prompts in; words, or a confirmation sha, out. -/
abbrev surface : Surface := { Input := Prompt, Obs := String }

/-- The model of the human. Spontaneous words are never predicted and always corroborate: they are the ground truth.
A confirmation is predicted to be the sha of exactly what was rendered; anything else refutes the rendering. -/
def model (sha : String → String) : Model surface :=
  { MState := Unit,
    predict := fun _ p => match p with | .listen => "" | .confirm r => sha r,
    next := fun _ _ => (),
    near := fun p pred o => match p with | .listen => true | .confirm _ => pred == o }

end Core.Human
```

LeanPrince's `EvidenceReq` with `compare := .exitOnly` is the sandbox model. LeanPrince's intent round-trip, transcription then a confirmation sha posted by the human, is the human model. Neither needed a new concept. That is principle 3 made concrete: the same `Model` structure, two surfaces.

## The round trip: from Lean to human meaning

Each declaration reads as one sentence a sponsor can check, and each names the layer that is blamed when it fails. The table is the transcription a dashboard would render; the commentary after it says where the meaning is not in the Lean.

| Lean | Reads as | When it fails, the layer named |
| --- | --- | --- |
| `Surface` | What we can send to this thing, and what kind of value it sends back. | none: a surface cannot fail, only be too narrow |
| `External` | The thing itself. We never look inside it and never assume how it behaves. | external: assumption broken |
| `Runs E s plan t s'` | We sent these instructions and these values came back. | none: a fact of the log |
| `Actuator` | The instructions we are allowed to send, and through which channel. | law: an instruction sent outside its set is a spec broken |
| `Observable.read` | How bytes from a register, a file or stdout become a Lean value. | law: the trusted parser, the only code between bytes and values |
| `Model` | Our picture of the thing: what we expect back, how it changes, and how far off still counts as right. | model: mis-formalized when the picture is wrong, not the thing |
| `Model.exactOn i` | For this instruction, only the exact predicted value counts. | model |
| `Link E m D R` | Inside this domain, the thing behaves like our picture, within tolerance, step by step. | law: spec broken, a vendor bug |
| `link_sound` | If that is so for one step, it is so for any sequence of steps. | checker: ruled out, the kernel checked it |
| `Observation` | One thing we actually saw: what we sent, what came back, in which order. | none: a fact of the log |
| `classify` | Was what we saw inside the domain, and did it match the picture? | the observation itself names it: intent or law if refuting, external if out of domain |
| `status` | Has this law been seen to hold, never tested, or seen to fail? | computed, never written |
| `status_refuted_sticky` | A law seen to fail stays failed until the picture or the domain changes. | checker |
| `Tier`, `effectiveTier` | How much a result is worth: kernel only when it rests on no law at all. | computed, never written |
| `blame` | Who is at fault for a bad observation: the words, the law, or the world. | the function of the right-hand column |
| `Pressure` | What the sponsor asked for, as a goal on our picture, with the words it came from. | intent: mis-formalized |
| `Resolves p ms plan` | This plan, run against our picture, achieves the goal inside the domain. | checker: proof wrong, ruled out |
| `Pressure.Tolerant` | The goal is not sensitive to the error the picture allows. | model |
| `resolve_sound` | A checked plan, a tolerant goal and a true law give the goal in the real world. | the theorem: every failure of the conclusion is one of its premises |

### Commentary on the round trip

**The meaning of a law is in its tolerance.** `Link` is one shape for every actuator, so a reader who has understood it once has understood the whole actuator library. What differs per actuator is `near`. A reader checking faithfulness should read `near` first and the predicted values second: a tolerance that accepts everything makes every law true and every certificate empty.

**Where the Lean does not carry the meaning.** Three places, and all three are data fields so that they can be rendered side by side with the words. `Observable.read` decides what the bytes mean. `Pressure.source` is a string naming a human observation; the Lean cannot check that the goal formalizes those words, only that they are named. `Channel.other` and `Id` are free strings. Everything else in the core is either a theorem or a function of the log.

**Transcription is a prediction.** The human model predicts that a confirmation will be the sha of exactly what was rendered. Rendering the Lean back to prose and asking for the sha is sending an instruction and reading an observable. The dashboard's side-by-side view is the instrument. This is why the intent layer needs no concept the actuator layer lacks.

**Where the human round trip differs.** `near` for `.listen` is always true, because words are the ground truth and the model predicts nothing of them. Only the confirmation step compares. A human saying "not what I meant" is a refuting observation on the human surface, and `blame` names `intent`, which is the diagram's mis-formalized row. The asymmetry is that the comparator is a person, so the observation is one shot and not re-executable at a gate. The core records that honestly: the human model has `Unit` state and no re-run.

**What a certificate says and does not say.** `Resolves` mentions no external. A sponsor reading it learns that the plan achieves the goal in the picture. `resolve_sound` is what they should be shown next: the goal holds in the world exactly when the law holds, and the law's status is on the dashboard as a tier. A T1 certificate reads as "true if the actuators do what their laws say, and they have been seen to". A T3 reads as "true if they do, and nobody has looked". A T4 reads as "an actuator has been seen not to".

## What leaves the core, and what stays trusted

The trusted base is four things, and three of them are already visible in the Lean as fields or as the kernel itself.

| Trusted | Where it shows in the core | Why it cannot leave |
| --- | --- | --- |
| The Lean kernel and toolchain | every `theorem` | it is what checks |
| `Observable.read`, the parser | a field of `Observable` | something must turn bytes into values |
| The append-only observation store | `Observation.n` and `status_refuted_sticky` | a log that can be rewritten clears refutations |
| The choice of `near` per instruction | a field of `Model` | a tolerance is a decision, not a theorem |

Everything LeanPrince packages beside these becomes a client of the core, instantiated as a surface or left outside assurance altogether.

| In LeanPrince today | In the core | Becomes |
| --- | --- | --- |
| `EvidenceReq`, `EvidenceHolds`, `EvidenceRun` | `Sandbox.surface`, `Sandbox.model`, `Observation` | a surface; the opaque predicate is no longer needed |
| `IntentEntry`, transcription, confirmation sha | `Human.surface`, `Human.model`, `Observation` | a surface |
| `Requirement`, `Obligation`, `Claim` | `Pressure` | a goal with provenance |
| `WorkItem`, `@[closes]` | `Resolves` | a certificate for a plan |
| `Boundary`, `Level`, `Assumption.formal` | `External`, `Model`, `Link` | one law shape instead of a premise analysis |
| `Instruction.control`, `Criterion` | `Model.near`, `Model.exactOn` | tolerance as a function |
| `AssumptionStatus`, the observation log | `status`, `replay` | computed from a typed log |
| `Tier`, `effectiveTier`, its theorems | `Tier`, `effectiveTier`, its theorems | carried over, `deferred` dropped |
| Refusal codes, the right-hand column | `blame` | a function with a theorem |
| `Role`, write scopes, `Stage`, `Budget`, ledger, registers | outside | management; a client of the core |
| Git hooks, `prince merge`, the seal | outside | the repository as one more surface: commit and merge are instructions, the tree hash is the observable, and the gate merges only when a certificate names that hash |
| Dashboard | outside | a renderer of the table in the previous section |
| Rust scan, shells, `admitUnsafe` | outside, except `Observable.read` | the parser is the one piece of unsafe code the core admits; everything else is a client rule |
| Premise analysis (788 lines of expression walking) | gone | `Link` is the only shape, so dependence on the external is syntactic |

## Status

The core builds and its theorems rest on no axiom beyond `propext`. It lives as a spike outside the repository, at `~/lp-core-spike`, and nothing in LeanPrince was changed.

| Check | Result |
| --- | --- |
| Toolchain | leanprover/lean4:v4.34.1, the same pin as LeanPrince |
| `lake build` | passes, 5 jobs, no warnings |
| `#print axioms` on the six theorems | `propext` on four; none on `effectiveTier_refuted` and `blame_never_optimizer_or_checker` |
| `import Lean`, `axiom`, `sorry`, `native_decide`, `unsafe`, `partial`, `implemented_by`, `extern` | none in the source |
| Size | 269 lines core, 38 lines instances |

### Not covered

- **Numeric tolerance composition.** `near` is abstract. `link_sound` composes tolerances only in the sense that each step stays within its own bound. A bound that grows along a plan, as a floating-point budget does, needs a `near` indexed by position or a model state that carries the accumulated error. The structure allows it; nothing here does it.
- **Domains over state.** `Domain` is a predicate on inputs. LeanPrince's domains read host conditions from the report. Those are observables of a second surface, the host, and belong in the model state rather than in the domain. Not done here.
- **The parser.** `Observable.read` is a field with no instance. The sandbox and human instances do not say how bytes become an exit code or a sha.
- **The sealed store.** `Observation.n` is a position; nothing here seals the log. That is the store's job, outside the core, and the only thing the core asks of it is that `n` be monotone.
- **Human memory.** `Human.model` has `Unit` state, so a confirmation does not depend on what was rendered earlier. A model that remembers the last rendering would make the `.confirm` prediction state-dependent, which is closer to the truth.
- **The repository surface.** Named in the previous section, not instantiated.
- **Open goals.** `Pressure.goal` is an open `Prop`. The closed combinator language discussed on 2026-10-18 would replace it and make `Tolerant` provable by construction for goals over exact instructions. That is the decision that sizes a client's proof burden, and it is yours.

### Open questions

- Does the core keep `Observable.read` as a field, or move the parser to the instrument shell and bind it by hash, as LeanPrince does today?
- Should `Pressure.source` be an `Observation Human.surface` rather than an `Id`, so the provenance is a value and not a name?
- Where should this live if it goes further: a package beside the engine, or a replacement of `Prince.Core`?
