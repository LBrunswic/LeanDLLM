/-!
# Sufficiency survives the view

Ported verbatim (up to namespace) from scmd-bench `spec/Constitution.lean` (`TT`, `Sufficient`,
`sufficient_full`, `view_sufficient`, article LC.V.02), which checks in core Lean with no imports.
`TT` is an abstract type theory: every theorem holds for every implementation of it, Lean's
kernel included.
-/

namespace Paper

/-- An abstract type theory:
* `refs π` — the constants a term cites;
* `checks Γ π τ` — `π` proves `τ` in environment `Γ`;
* `refines Γ Γ'` — `Γ'` holds everything `Γ` does;
* `axiomatize E P` — `E` with the bodies of the constants in `P` replaced by axioms of their type. -/
structure TT where
  Const : Type
  Expr : Type
  Env : Type
  refs : Expr → List Const
  checks : Env → Expr → Expr → Prop
  refines : Env → Env → Prop
  mono : ∀ {Γ Γ' : Env} {π τ : Expr}, refines Γ Γ' → checks Γ π τ → checks Γ' π τ
  axiomatize : Env → (Const → Prop) → Env
  axiomatize_refines : ∀ (E : Env) (P : Const → Prop), refines (axiomatize E P) E
  /-- Constants whose body checking never needs unless a proof cites them (theorems). -/
  opaqueSafe : Const → Prop
  /-- Hiding the body of an opaque-safe constant the proof never cites cannot break it. -/
  axiomatize_unused : ∀ {E : Env} {P Q : Const → Prop} {π τ : Expr},
    (∀ c, Q c → c ∉ refs π ∧ opaqueSafe c) → checks (axiomatize E P) π τ →
      checks (axiomatize E (fun c => P c ∨ Q c)) π τ

/-- **Sufficiency**: some proof checks with every BASE premise reduced to its statement (keeping
`keep` real), and cites only BASE and the ambient theory `A`. -/
def Sufficient (T : TT) (E : T.Env) (τ : T.Expr) (B keep : List T.Const) (A : T.Const → Prop) :
    Prop :=
  ∃ π, T.checks (T.axiomatize E (fun c => c ∈ B ∧ c ∉ keep)) π τ ∧ ∀ c ∈ T.refs π, c ∈ B ∨ A c

/-- The axiomatised certificate gives a proof in the full environment citing only BASE ∪ A. -/
theorem sufficient_full {T : TT} {E : T.Env} {τ : T.Expr} {B keep : List T.Const}
    {A : T.Const → Prop} (h : Sufficient T E τ B keep A) :
    ∃ π, T.checks E π τ ∧ ∀ c ∈ T.refs π, c ∈ B ∨ A c :=
  let ⟨π, hc, hr⟩ := h
  ⟨π, T.mono (T.axiomatize_refines E _) hc, hr⟩

/-- **Sufficiency survives the view.** If the target is sufficient over its cited set `refs`, and
the presented BASE contains `refs`, then it is sufficient over BASE, provided every extra slot is
non-ambient and opaque-safe (a theorem). Distractors never destroy sufficiency. -/
theorem view_sufficient (T : TT) (E : T.Env) (τ : T.Expr) (refs B keep : List T.Const)
    (A : T.Const → Prop)
    (hcert : Sufficient T E τ refs keep A)
    (hcover : ∀ c ∈ refs, c ∈ B)
    (hkeep : ∀ c ∈ keep, c ∈ refs)
    (hextra : ∀ c ∈ B, c ∉ refs → ¬ A c)
    (hsafe : ∀ c ∈ B, c ∉ refs → T.opaqueSafe c) :
    Sufficient T E τ B keep A := by
  obtain ⟨π, hc, hr⟩ := hcert
  have hunused : ∀ c, (c ∈ B ∧ c ∉ refs) → c ∉ T.refs π ∧ T.opaqueSafe c := by
    intro c ⟨hb, hn⟩
    refine ⟨fun hcπ => ?_, hsafe c hb hn⟩
    rcases hr c hcπ with h | h
    · exact hn h
    · exact hextra c hb hn h
  have h := T.axiomatize_unused (Q := fun c => c ∈ B ∧ c ∉ refs) hunused hc
  have hP : (fun c => (c ∈ refs ∧ c ∉ keep) ∨ (c ∈ B ∧ c ∉ refs)) =
      (fun c => c ∈ B ∧ c ∉ keep) := by
    funext c
    apply propext
    constructor
    · rintro (⟨hp, hk⟩ | ⟨hb, hp⟩)
      · exact ⟨hcover c hp, hk⟩
      · exact ⟨hb, fun hk => hp (hkeep c hk)⟩
    · rintro ⟨hb, hk⟩
      by_cases hp : c ∈ refs
      · exact Or.inl ⟨hp, hk⟩
      · exact Or.inr ⟨hb, hp⟩
  rw [hP] at h
  exact ⟨π, h, fun c hc' => (hr c hc').imp_left (hcover c)⟩

/-- Assembled form used in the paper: a target certified over its cited set, presented with
any opaque-safe, non-ambient distractors, has a proof in the full environment citing only the
presented BASE and the ambient theory. -/
theorem view_sufficient_full (T : TT) (E : T.Env) (τ : T.Expr) (refs B keep : List T.Const)
    (A : T.Const → Prop)
    (hcert : Sufficient T E τ refs keep A)
    (hcover : ∀ c ∈ refs, c ∈ B)
    (hkeep : ∀ c ∈ keep, c ∈ refs)
    (hextra : ∀ c ∈ B, c ∉ refs → ¬ A c)
    (hsafe : ∀ c ∈ B, c ∉ refs → T.opaqueSafe c) :
    ∃ π, T.checks E π τ ∧ ∀ c ∈ T.refs π, c ∈ B ∨ A c :=
  sufficient_full (view_sufficient T E τ refs B keep A hcert hcover hkeep hextra hsafe)


/-- **Sufficiency survives the view, definitions included.** Every presented constant outside the
certified set `refs` is either a theorem (opaque-safe) or listed in `D` and kept transparent. Then
the target is sufficient over the presented BASE, keeping `keep ++ D`. Confounders and context
slots that are definitions are covered by keeping them real. -/
theorem view_sufficient_transparent (T : TT) (E : T.Env) (τ : T.Expr)
    (refs B keep D : List T.Const) (A : T.Const → Prop)
    (hcert : Sufficient T E τ refs keep A)
    (hcover : ∀ c ∈ refs, c ∈ B)
    (hkeep : ∀ c ∈ keep, c ∈ refs)
    (hD : ∀ c ∈ D, c ∉ refs)
    (hextra : ∀ c ∈ B, c ∉ refs → ¬ A c)
    (hsafe : ∀ c ∈ B, c ∉ refs → c ∉ D → T.opaqueSafe c) :
    Sufficient T E τ B (keep ++ D) A := by
  obtain ⟨π, hc, hr⟩ := hcert
  have hunused : ∀ c, (c ∈ B ∧ c ∉ refs ∧ c ∉ D) → c ∉ T.refs π ∧ T.opaqueSafe c := by
    intro c ⟨hb, hn, hd⟩
    refine ⟨fun hcπ => ?_, hsafe c hb hn hd⟩
    rcases hr c hcπ with h | h
    · exact hn h
    · exact hextra c hb hn h
  have h := T.axiomatize_unused (Q := fun c => c ∈ B ∧ c ∉ refs ∧ c ∉ D) hunused hc
  have hP : (fun c => (c ∈ refs ∧ c ∉ keep) ∨ (c ∈ B ∧ c ∉ refs ∧ c ∉ D)) =
      (fun c => c ∈ B ∧ c ∉ keep ++ D) := by
    funext c
    apply propext
    constructor
    · rintro (⟨hp, hk⟩ | ⟨hb, hp, hd⟩)
      · refine ⟨hcover c hp, ?_⟩
        rw [List.mem_append]
        rintro (h' | h')
        · exact hk h'
        · exact hD c h' hp
      · refine ⟨hb, ?_⟩
        rw [List.mem_append]
        rintro (h' | h')
        · exact hp (hkeep c h')
        · exact hd h'
    · rintro ⟨hb, hk⟩
      rw [List.mem_append, not_or] at hk
      by_cases hp : c ∈ refs
      · exact Or.inl ⟨hp, hk.1⟩
      · exact Or.inr ⟨hb, hp, hk.2⟩
  rw [hP] at h
  exact ⟨π, h, fun c hc' => (hr c hc').imp_left (hcover c)⟩

/-- Full-environment form of `view_sufficient_transparent`. -/
theorem view_sufficient_transparent_full (T : TT) (E : T.Env) (τ : T.Expr)
    (refs B keep D : List T.Const) (A : T.Const → Prop)
    (hcert : Sufficient T E τ refs keep A)
    (hcover : ∀ c ∈ refs, c ∈ B)
    (hkeep : ∀ c ∈ keep, c ∈ refs)
    (hD : ∀ c ∈ D, c ∉ refs)
    (hextra : ∀ c ∈ B, c ∉ refs → ¬ A c)
    (hsafe : ∀ c ∈ B, c ∉ refs → c ∉ D → T.opaqueSafe c) :
    ∃ π, T.checks E π τ ∧ ∀ c ∈ T.refs π, c ∈ B ∨ A c :=
  sufficient_full
    (view_sufficient_transparent T E τ refs B keep D A hcert hcover hkeep hD hextra hsafe)

end Paper
