/-!
# Core — a minimal trusted language for acting on an external and reading it back

Six declarations: `Surface`, `External`, `Actuator`, `Observable`, `Model`, `Pressure`; one law shape: `Link`;
three theorems: `link_sound`, `resolve_sound`, `status_refuted_sticky` (plus the tier lattice's).

No `import Lean`, no `axiom`, no `sorry`, no `native_decide`. Nothing about an external is ever assumed: it is the
premise of a theorem, and its status is computed from observations.
-/

namespace Core

abbrev Id := String

/-! ## 1. Surface: what can be sent to an external and what can come back -/

/-- The surface of an external: the type of inputs we can send and the type of observables that come back. Both are
plain Lean data. The external's own state is not part of the surface. -/
structure Surface where
  Input : Type
  Obs : Type

/-! ## 2. The external: a blackbox, a parameter of every statement, never an axiom -/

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

/-! ## 3. Actuator and observable: the two sides of the surface -/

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

/-! ## 4. The internal model: what we inspect instead of the external -/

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

/-! ## 5. The link: the only statement ever made about an external, always a premise -/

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

/-! ## 6. Observations: what came back, appended, never rewritten -/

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

/-! ## 7. Tier: how much a certificate is worth, from the laws it rests on -/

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

private theorem join_status_ne_kernel (d : Tier) (s : Status) : d.join s.tier ≠ .kernel := by
  cases d <;> cases s <;> decide

private theorem foldl_failed (ss : List Status) :
    ss.foldl (fun t s => t.join s.tier) Tier.failed = .failed := by
  induction ss with
  | nil => rfl
  | cons s ss ih =>
    have h : Tier.failed.join s.tier = .failed := by cases s <;> decide
    simp only [List.foldl_cons, h]
    exact ih

/-- A result is at the kernel tier exactly when its proof is and it rests on no link at all. -/
theorem effectiveTier_kernel_iff (d : Tier) (ss : List Status) :
    effectiveTier d ss = .kernel ↔ d = .kernel ∧ ss = [] := by
  induction ss generalizing d with
  | nil => simp only [effectiveTier, List.foldl_nil, and_true]
  | cons s ss ih =>
    have h := ih (d.join s.tier)
    simp only [effectiveTier, List.foldl_cons] at h ⊢
    simp only [h, join_status_ne_kernel, reduceCtorEq, false_and, and_false]

/-- A result resting on a refuted link is failed, whatever its proof. -/
theorem effectiveTier_refuted (d : Tier) (ss : List Status) (h : .refuted ∈ ss) :
    effectiveTier d ss = .failed := by
  induction ss generalizing d with
  | nil => cases h
  | cons s ss ih =>
    cases h with
    | head =>
      have hf : d.join Status.refuted.tier = .failed := by cases d <;> decide
      simp only [effectiveTier, List.foldl_cons, hf]
      exact foldl_failed ss
    | tail _ h' =>
      simp only [effectiveTier, List.foldl_cons]
      exact ih (d.join s.tier) h'

/-! ## 8. Every failure lands on one named layer -/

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

/-! ## 9. Pressure: what the human's words become, and what resolves it -/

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
the world is `Link`; its status (section 6) sets the tier (section 7). -/
theorem resolve_sound {S : Surface} {E : External S} {m : Model S} {R : E.State → m.MState → Prop}
    (p : Pressure S m) (hT : p.Tolerant) (hL : Link E m p.domain R)
    {ms : m.MState} {plan : List S.Input} (hC : Resolves p ms plan)
    {s s' : E.State} {t : Trace S} (hR : R s ms) (hRuns : Runs E s plan t s') :
    p.goal t (m.run ms plan).2 ∧ R s' (m.run ms plan).2 := by
  have ⟨hnear, hR'⟩ := link_sound hL ms hC.1 hR hRuns
  exact ⟨hT _ _ _ hnear hC.2, hR'⟩

end Core
