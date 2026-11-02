import LP2.Pressure.Attention
/-!
# LP2.Pressure.Budget — the transfer of the latency half through the time link

A banded tolerance is not transitive, so the pressure on the model asks for room (`goalLatencyRoom`): the predicted
cycles, widened by the band, must fit the budget. `sound` is then the transfer: under the time link, every real run
meets the plain `goalLatency`. It is proved from `Core.link_sound` directly; `Core.Pressure.Tolerant` does not hold
for a band and is not claimed.
-/

namespace LP2.Pressure.Budget
open LP2.Ptx LP2.Model LP2.Calib LP2.Pressure

theorem nearTrace_mem {m : Core.Model S} {t t' : Core.Trace S} (h : Core.NearTrace m t t') {i : Input} {p : Obs}
    (hm : (i, p) ∈ t) : ∃ o, (i, o) ∈ t' ∧ m.near i p o = true := by
  induction h with
  | nil => simp at hm
  | @cons j q q' s s' hn _ ih =>
    simp only [List.mem_cons, Prod.mk.injEq] at hm
    rcases hm with ⟨rfl, rfl⟩ | hm
    · exact ⟨q', List.mem_cons_self .., hn⟩
    · obtain ⟨o, ho, hno⟩ := ih hm
      exact ⟨o, List.mem_cons_of_mem _ ho, hno⟩

theorem within_le {band c o budget : Nat} (hw : Time.within band c o = true) (hb : c * (100 + band) ≤ budget * 100) :
    o ≤ budget := by
  simp only [Time.within, Bool.and_eq_true, decide_eq_true_eq] at hw
  have : o * 100 ≤ budget * 100 := Nat.le_trans hw.1 hb
  exact Nat.le_of_mul_le_mul_right this (by decide)

/-- The near observation of a measured launch is a measured launch within the band. -/
theorem near_launch {p : Params} {blind} {k grid block dyn args m tm o}
    (hno : Time.near p blind (.launch k grid block dyn args m) (.launched .ok (some tm)) o = true) :
    ∃ to, o = .launched .ok (some to) ∧ Time.within p.bandPct tm.cycles to.cycles = true := by
  match o, hno with
  | .launched .ok (some to), hno => exact ⟨to, rfl, by simpa [Time.near, Time.nearLaunch] using hno⟩
  | .launched .ok none, hno => simp [Time.near, Time.nearLaunch, Bit.near] at hno
  | .launched .refusedContract _, hno => simp [Time.near, Time.nearLaunch, Bit.near] at hno
  | .launched .refusedSha _, hno => simp [Time.near, Time.nearLaunch, Bit.near] at hno
  | .launched (.cudaError _) _, hno => simp [Time.near, Time.nearLaunch, Bit.near] at hno
  | .ok, hno => simp [Time.near, Time.nearLaunch, Bit.near] at hno
  | .data _, hno => simp [Time.near, Time.nearLaunch, Bit.near] at hno
  | .fault, hno => simp [Time.near, Time.nearLaunch, Bit.near] at hno

/-- `traceCycles` on the four shapes of a trace element. -/
theorem traceCycles_launch_ok {k grid block dyn args m tm t} :
    traceCycles ((Input.launch k grid block dyn args m, Obs.launched .ok (some tm)) :: t) = (traceCycles t).map (· + tm.cycles) := rfl
theorem traceCycles_launch_none {k grid block dyn args m t} :
    traceCycles ((Input.launch k grid block dyn args m, Obs.launched .ok none) :: t) = none := rfl
theorem traceCycles_launch_skip {k grid block dyn args m t} {q : Obs} (h : ∀ tp, q ≠ .launched .ok tp) :
    traceCycles ((Input.launch k grid block dyn args m, q) :: t) = traceCycles t := by
  match q, h with
  | .launched .ok tp, h => exact absurd rfl (h tp)
  | .launched .refusedContract _, _ => rfl
  | .launched .refusedSha _, _ => rfl
  | .launched (.cudaError _) _, _ => rfl
  | .ok, _ => rfl
  | .data _, _ => rfl
  | .fault, _ => rfl
theorem traceCycles_other {i : Input} (h : ∀ k grid block dyn args m, i ≠ .launch k grid block dyn args m) {q : Obs} {t} :
    traceCycles ((i, q) :: t) = traceCycles t := by
  match i, h with
  | .launch k grid block dyn args m, h => exact absurd rfl (h k grid block dyn args m)
  | .alloc _ _, _ => rfl
  | .upload _ _, _ => rfl
  | .download _, _ => rfl
  | .free _, _ => rfl
  | .sync, _ => rfl

/-- A near observation of a launch that is not `ok` is not `ok` either. -/
theorem near_launch_notOk {p : Params} {blind} {k grid block dyn args m st tp o} (hst : st ≠ .ok)
    (hno : Time.near p blind (.launch k grid block dyn args m) (.launched st tp) o = true) : ∀ tp', o ≠ .launched .ok tp' := by
  intro tp' ho
  subst ho
  match st, hst, hno with
  | .ok, hst, _ => exact hst rfl
  | .refusedContract, _, hno => simp [Time.near, Time.nearLaunch] at hno
  | .refusedSha, _, hno => simp [Time.near, Time.nearLaunch] at hno
  | .cudaError _, _, hno => simp [Time.near, Time.nearLaunch] at hno

/-- A near observation of a launch whose prediction is not `launched` is that prediction. -/
theorem near_nonLaunched {p : Params} {blind} {k grid block dyn args m} {q o : Obs} (hq : ∀ st tp, q ≠ .launched st tp)
    (hno : Time.near p blind (.launch k grid block dyn args m) q o = true) : o = q := by
  match q, hq, hno with
  | .launched st tp, hq, _ => exact absurd rfl (hq st tp)
  | .ok, _, hno => exact (eq_of_beq (by simpa [Time.near, Bit.near] using hno)).symm
  | .data _, _, hno => exact (eq_of_beq (by simpa [Time.near, Bit.near] using hno)).symm
  | .fault, _, hno => exact (eq_of_beq (by simpa [Time.near, Bit.near] using hno)).symm

/-- Along a near pair of traces, the summed cycles of the real one are within the band of the predicted one's:
`real · 100 ≤ predicted · (100 + band)`. -/
theorem traceCycles_near {p : Params} {nx blind} {t t' : Core.Trace S} (h : Core.NearTrace (Time.modelWith p nx blind) t t') {c : Nat}
    (hc : traceCycles t = some c) : ∃ c', traceCycles t' = some c' ∧ c' * 100 ≤ c * (100 + p.bandPct) := by
  induction h generalizing c with
  | nil => exact ⟨0, rfl, by simp [traceCycles] at hc; subst hc; simp⟩
  | @cons i q q' s s' hn _ ih =>
    have hn' : Time.near p blind i q q' = true := hn
    match i, q with
    | .launch k grid block dyn args m, .launched .ok (some tm) =>
      rw [traceCycles_launch_ok] at hc
      obtain ⟨c0, hc0, rfl⟩ : ∃ c0, traceCycles s = some c0 ∧ c = c0 + tm.cycles := by
        cases hs : traceCycles s with
        | none => simp [hs] at hc
        | some c0 => simp [hs] at hc; exact ⟨c0, rfl, hc.symm⟩
      obtain ⟨c0', hs', hle⟩ := ih hc0
      obtain ⟨to, rfl, hw⟩ := near_launch hn'
      refine ⟨c0' + to.cycles, by rw [traceCycles_launch_ok, hs']; rfl, ?_⟩
      simp only [Time.within, Bool.and_eq_true, decide_eq_true_eq] at hw
      have := hw.1
      calc (c0' + to.cycles) * 100 = c0' * 100 + to.cycles * 100 := Nat.add_mul _ _ _
        _ ≤ c0 * (100 + p.bandPct) + tm.cycles * (100 + p.bandPct) := Nat.add_le_add hle this
        _ = (c0 + tm.cycles) * (100 + p.bandPct) := (Nat.add_mul _ _ _).symm
    | .launch k grid block dyn args m, .launched .ok none =>
      rw [traceCycles_launch_none] at hc
      exact absurd hc (by simp)
    | .launch k grid block dyn args m, .launched .refusedContract tp =>
      rw [traceCycles_launch_skip (by simp)] at hc
      obtain ⟨c', hs', hle⟩ := ih hc
      exact ⟨c', by rw [traceCycles_launch_skip (near_launch_notOk (by simp) hn')]; exact hs', hle⟩
    | .launch k grid block dyn args m, .launched .refusedSha tp =>
      rw [traceCycles_launch_skip (by simp)] at hc
      obtain ⟨c', hs', hle⟩ := ih hc
      exact ⟨c', by rw [traceCycles_launch_skip (near_launch_notOk (by simp) hn')]; exact hs', hle⟩
    | .launch k grid block dyn args m, .launched (.cudaError e) tp =>
      rw [traceCycles_launch_skip (by simp)] at hc
      obtain ⟨c', hs', hle⟩ := ih hc
      exact ⟨c', by rw [traceCycles_launch_skip (near_launch_notOk (by simp) hn')]; exact hs', hle⟩
    | .launch k grid block dyn args m, .ok =>
      rw [traceCycles_launch_skip (by simp)] at hc
      obtain ⟨c', hs', hle⟩ := ih hc
      have := near_nonLaunched (by simp) hn'
      subst this
      exact ⟨c', by rw [traceCycles_launch_skip (by simp)]; exact hs', hle⟩
    | .launch k grid block dyn args m, .data w =>
      rw [traceCycles_launch_skip (by simp)] at hc
      obtain ⟨c', hs', hle⟩ := ih hc
      have := near_nonLaunched (by simp) hn'
      subst this
      exact ⟨c', by rw [traceCycles_launch_skip (by simp)]; exact hs', hle⟩
    | .launch k grid block dyn args m, .fault =>
      rw [traceCycles_launch_skip (by simp)] at hc
      obtain ⟨c', hs', hle⟩ := ih hc
      have := near_nonLaunched (by simp) hn'
      subst this
      exact ⟨c', by rw [traceCycles_launch_skip (by simp)]; exact hs', hle⟩
    | .alloc a b, q =>
      rw [traceCycles_other (by simp)] at hc
      obtain ⟨c', hs', hle⟩ := ih hc
      exact ⟨c', by rw [traceCycles_other (by simp)]; exact hs', hle⟩
    | .upload a b, q =>
      rw [traceCycles_other (by simp)] at hc
      obtain ⟨c', hs', hle⟩ := ih hc
      exact ⟨c', by rw [traceCycles_other (by simp)]; exact hs', hle⟩
    | .download a, q =>
      rw [traceCycles_other (by simp)] at hc
      obtain ⟨c', hs', hle⟩ := ih hc
      exact ⟨c', by rw [traceCycles_other (by simp)]; exact hs', hle⟩
    | .free a, q =>
      rw [traceCycles_other (by simp)] at hc
      obtain ⟨c', hs', hle⟩ := ih hc
      exact ⟨c', by rw [traceCycles_other (by simp)]; exact hs', hle⟩
    | .sync, q =>
      rw [traceCycles_other (by simp)] at hc
      obtain ⟨c', hs', hle⟩ := ih hc
      exact ⟨c', by rw [traceCycles_other (by simp)]; exact hs', hle⟩

/-- The transfer: a plan that resolves the roomy latency pressure in the time model, under the time link, meets
the plain latency goal in every real run. The only premise about the GPU is the link. -/
theorem sound (p : Params) (b : Budget) (g : Geometry) {E : Core.External S} {R : E.State → Mem → Prop}
    (hL : Core.Link E (Time.modelTimeOnly p) Time.domain R) {ms : Mem} {plan : List Input}
    (hC : Core.Resolves (latency p b g) ms plan) {s s' : E.State} {t : Core.Trace S} (hR : R s ms)
    (hRuns : Core.Runs E s plan t s') : goalLatency b g t ((Time.modelTimeOnly p).run ms plan).2 := by
  have ⟨hnear, _⟩ := Core.link_sound hL ms hC.1 hR hRuns
  obtain ⟨c, hc, hroom⟩ := hC.2
  obtain ⟨c', hc', hle⟩ := traceCycles_near hnear hc
  refine ⟨c', hc', ?_⟩
  have : c' * 100 ≤ budget b g * 100 := Nat.le_trans hle hroom
  exact Nat.le_of_mul_le_mul_right this (by decide)

end LP2.Pressure.Budget
