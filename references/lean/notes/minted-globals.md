# minted-globals — a premise as a fresh private declaration, not a binder

**Consumer:** the GAP-M2-008 fork (whitepaper §10 R12) — the candidate substrate probed 2026-08-02,
after `scmd/data/goldhyp.py` measured hypothesis-style at **0.0721** gold elaboration with the
universe class alone at 0.6633; S7b's `paraphrase` soundness argument, which any successor substrate
must preserve; and the builder that would emit the prelude (the successor to `goldhyp.build_case`).

## The shape

An instance is one REPL command: a **prelude** of fresh private declarations, one per slot, followed
by the target —

```lean
private theorem scmd_s0.{su_0_0} : β₀ := @real_name₀      -- a Prop slot, verbatim
private noncomputable def scmd_s1.{su_1_0} : β₁ := @real_name₁   -- a def slot
private theorem scmd_s2 : β₂' := certificate (@real_name₂)       -- a paraphrase slot
theorem scmd_target … : goal := π′
```

Each `βᵢ` is the bank's DEFEQ-verified rendering, universes renumbered per slot exactly as
`hypo.joint_scope` does — so the witness `@real_nameᵢ` is `hypo.probe_command`'s check
`noncomputable example : β := @name` **reused as a proof**, and a slot the bank rendered is a slot
that mints, by construction. The slot text the model was shown is the text the verifier elaborates —
the soundness property that carried the substrate decision — and the witness is verifier-side
plumbing the model never sees. For a paraphrase slot the witness is the equivalence certificate
applied to the real lemma, which is S7's side 3 inverted, unchanged.

## Universe rigidity dissolves — the 66× mechanism, gone at the source

GAP-M2-008's dominant mechanism is that a binder's universes are RIGID parameters of the enclosing
theorem: instantiation fails against every other parameter and every concrete level, and no naming
assembly recovers any of it (the shared-universes arm flipped zero verdicts). A *declaration* is
genuinely universe-polymorphic — `K-a-global-premise-is-polymorphic`'s fact, now available to a slot:

* `K-a-minted-private-theorem-is-polymorphic` — a Prop premise minted with the real lemma as
  witness (`private theorem scmd_mint_symm.{sw} : ∀ {α : Sort sw} …, a = b → b = a := @Eq.symm`),
  used at `Sort 1` and `Sort 2` **in one proof**, at a concrete type: **clean**.
* `K-a-minted-def-premise-is-polymorphic` — the exact shape `K-hypothesis-universes-are-rigid`
  records the mismatch for (`∀ {α : Type u}, α → α` applied at `Nat → Nat` and `Type → Type`),
  minted instead of bound: **clean**.
* `K-a-section-variable-is-a-binder-and-as-rigid` — the plausible middle ground closed by
  measurement: a section `variable` used at two universes fails with the **identical** rigid-sort
  mismatch, because a variable is inserted as a binder of each declaration that uses it. There is
  no third place between binder and declaration.

## A minted def premise is the def — but the direction problem survives in the goal

The def-premise class (112/1,378 in the sample, mechanism 2) fails as a binder because a binder of
a def's TYPE is an opaque variable. Minting dissolves the *class*:

* `K-a-minted-def-is-the-def-not-an-opaque-variable` — `private noncomputable def scmd_mint_sinh :
  ℂ → ℂ := Complex.sinh` is defeq-transparent (`rfl` proves `scmd_mint_sinh = Complex.sinh`) and
  legal in `simp [scmd_mint_sinh]`, which unfolds it when the goal mentions the slot name. The
  "is not a proposition or let-declaration" refusal is gone.

What does **not** dissolve is direction. A gold proof writes `simp [D]`/`unfold D` to unfold the
real constant *in the goal*, and the goal spells the real name — slot names never appear in goals.
`K-the-minted-name-does-not-reach-the-real-name-in-a-goal`: with the goal in real-name form,
`simp [Complex.sinh]` closes it (the control), `simp [scmd_mint_dir]` answers **"`simp` made no
progress"**, the `abbrev` variant answers the same — reducibility does not make the two names one
simp atom — and `rw [Complex.sinh_zero]` against a slot-headed goal answers "did not find an
occurrence of the pattern". The occurrence rewriter converts a goal-side unfold into a slot-side
unfold, and the slot's equations point the other way. So the def-premise failures convert from an
illegality into a directional miss; what fraction of the class that recovers is a harness question
(the 1,500-sample re-run), not a probe question.

`K-a-let-slot-in-the-statement-is-simp-unfoldable` pins the fallback the error message itself
names: a `let`-bound slot in the *statement* is unfoldable by `simp only [slot]` — but a `let`
moves the slot name into the goal text, which changes the target statement, and is recorded as a
measured option rather than a recommendation.

## Paraphrase form-sensitivity carries through a minted name

`K-a-paraphrase-minted-theorem-carries-the-paraphrase-form` mints the operand-swapped form of a
real lemma with the certificate as witness (`… : ∀ n, n + 1 = Nat.succ n :=
fun n => (Nat.succ_eq_add_one n).symm`). `rw` through the minted name fires on the **paraphrase's**
LHS and closes the goal; the control `rw [Nat.succ_eq_add_one]` on the same goal fails with
"did not find an occurrence of the pattern". The minted constant behaves as its stated form and
not as its witness's form — which is precisely what makes `paraphrase` sound here: the form the
model was shown is the form the tactics see.

## Builder rules, each pinned

* **Keyword.** `theorem` demands a Prop — `K-a-minted-slot-may-always-be-a-def-and-not-always-a-theorem`
  records "type of theorem `scmd_mint_nonprop` is not a proposition" — and the bank does not record
  which renderings are Props. The same probe shows the uniform way out: a Prop-typed
  `noncomputable def` is legal and works as a `rw` lemma, and an unnecessary `noncomputable` is
  silent. A builder may emit `private noncomputable def` for every slot; over the 59-premise joint
  fixture that exact assembly elaborates 59/59 **[m]**.
* **Universes.** Under `autoImplicit false` (the pipeline's option set) an unbound universe in a
  minted signature is an error, and both binding syntaxes work —
  `K-minted-universes-must-be-declared-under-autoimplicit-false` records "unknown universe level"
  for the bare form and clean for `name.{u}` and for a preceding `universe u` command. The list is
  mechanical: `hypo.universe_vars` over the rendering, exactly as `joint_scope` derives its
  `universe` head.
* **Instances.** `K-a-minted-def-of-class-type-is-not-an-instance` — a class-typed premise minted
  as a `def` is invisible to synthesis (Lean warns "of class type must be marked with
  `@[reducible]`", and `example : T := default` fails to synthesize), where `private instance`
  registers and the same example is clean. Class-typed slots must mint with the `instance`
  keyword — the minted counterpart of `K-an-explicit-class-binder-is-a-local-instance`, whose
  free lunch does not transfer.
* **`private` and citation.** The prelude and the target share one command, and the target's proof
  cites the minted private name directly — every clean probe above does it. Splitting prelude and
  target across two REPL commands on a chained env behaves identically (measured 2026-08-02, not
  pinned: the pipeline shape is single-command). `E-private-name-mangling`'s constant-table story
  is unchanged — the table holds `_private.0.scmd_s0`.
* **`noncomputable` propagates.** Marking a minted decl `noncomputable` makes every *compiled*
  consumer need the marker too (a plain `example` of data fails to compile against it). The
  verifier's target is a `theorem`, which the compiler skips, so the rule costs nothing there —
  but a harness that smoke-tests with `example`s of data must mark them.

## Cost: indistinguishable from the binder telescope, and quieter

`K-a-sixty-four-declaration-minted-prelude-is-warning-free`: 64 minted theorems plus a target
citing one of them elaborate **clean with zero warnings** — private top-level declarations do not
trigger the unused-variable linter, where 64 unused *binders* cost 64 warnings
(`K-sixty-four-unused-binders-are-warnings-only`). Over the real 59-premise joint fixture
(`tools/measure/minted_cost.py`, node1, one warm session, median of 3) **[m]**:

| assembly | one-command wall (median of 3) | errors | messages |
|---|---|---|---|
| binder telescope (`joint_scope`) | 0.903 s | 0 | 69 |
| minted prelude (59 × `private noncomputable def … := @name`) | 0.919 s | 0 | 14 |

The 59 witness defeq checks are elaboration the binder telescope also pays in kind; the minted
messages are 10 `unusedVariables` warnings arising *inside* rendered binder types plus 4
class-type-reducibility warnings (the 4 class-typed premises in the fixture — the instance-keyword
rule above, visible at scale).

## What this does not settle

Three things stay with the sample-scale harness, deliberately: the def-premise **direction rate**
(how much of the 112-row class is a goal-side unfold that stays failed); the **rw/motive class**
under minting (the binder arm's 226 rows should collapse to the paraphrase-form question, but that
is an expectation, not a measurement); and mechanism 3 — **scope transfer** — which minting does
not touch, because a bank rendering that fails to parse in a citing file's header env fails
identically as a binder type or as a minted signature. And one thing is a design question, not a
Lean question: a def slot whose *semantics* the model needs (`simp [slot]` to reach the body)
wants the defining equation surfaced — `OPEN.md` L-8.
