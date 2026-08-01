# binder-names — what a randomised slot name may legally be, and what a collision does

**Consumer:** S7b's name randomiser — the plan's `paraphrase.py` contract requires *"legal binder
identifiers only"* and names its own probes ("the randomiser legality probes: dotted names,
keywords, alphabet, shadowing"); GAP-M2-003's fix-shape (stop deriving a slot's name from the
original); `scmd/lean/hypo.py`'s neutral `scmd_p{i}` binders; `OPEN.md` L-6.

The near-miss tier's names were mathlib names plus a suffix, so their legality was inherited. A
*generated* Lean-conventional name inherits nothing: the randomiser owns three rules, two of them
enforced by Lean loudly and one — the important one — not enforced at all.

## A dotted name is not a legal binder, and the refusal is the elaborator's

S3's rule read backwards. A dotted **declaration** name opens its own namespace
(`E-dotted-decl-opens-namespace`); a dotted **binder** name is not a name. But the refusal is not
where one would guess: a dotted identifier lexes as a single `ident` token, so the parser accepts
it, and it is the elaborator that refuses. `T-a-dotted-name-is-not-a-binder`:

```lean
theorem scmd_probe_dotted_binder (Foo.bar : Nat) : True := trivial
```

```
invalid binder name `Foo.bar`, it must be atomic   (error)
```

So a randomiser emitting mathlib-*shaped* names must strip the namespace part: `Submonoid.mul_mem`
is a plausible generated shape and an illegal binder. The 16.2% of mathlib declarations that write
a dotted name are a distribution the generator must **not** imitate.

## A keyword is a parse error

`T-a-keyword-is-not-a-binder` tries `from`, `at` and `have` as binder names and gets three parse
errors of the same shape:

```
unexpected token 'from'; expected '_' or identifier
unexpected token 'at';   expected '_' or identifier
unexpected token 'have'; expected '_' or identifier
```

Unlike the dotted case this **is** the parser, and S7's lesson applies: a parse error poisons the
whole declaration, not one slot. Lean-conventional lemma-name vocabulary contains keyword collisions
that look entirely innocent — `have`, `at`, `from`, `in`, `to` are all plausible fragments — so the
randomiser filters against the keyword table, not against intuition.

## A name that collides with a mathlib lemma silently SHADOWS it

The rule Lean does **not** enforce. `T-a-binder-shadows-the-global-lemma` names a binder `add_comm`
— a root-level mathlib lemma in scope under `import Mathlib` — gives it a type visibly different
from the global's, and uses it three ways:

```lean
theorem scmd_probe_shadow (add_comm : ∀ (n : Nat), n + 0 = n) (x : Nat) :
    x + 0 = x := by
  have h := add_comm
  trace_state
  exact h x
theorem scmd_probe_shadow_simp (add_comm : ∀ (n : Nat), n + 0 = n) (x : Nat) :
    x + 0 = x := by simp only [add_comm]
```

```
add_comm : ∀ (n : ℕ), n + 0 = n
x : ℕ
h : ∀ (n : ℕ), n + 0 = n
⊢ x + 0 = x
```

The trace shows `h` carrying the **local's** type, `exact h x` closes a goal only the local can
close, and `simp only [add_comm]` closes the second theorem — which the global `add_comm`
(commutativity over an `AddCommMagma`) could not have rewritten shut. Both the term elaborator and
the simp-lemma resolver take the binder. The outcome is **clean: no error, no warning, nothing.**

`T-shadowing-under-open-is-not-ambiguous` adds the `open` case — a namespace brought into scope
supplying the same name a binder carries — and the answer is the same silence: the binder wins, and
no "ambiguous interpretation" error fires. Ambiguity errors arise between *global* candidates;
against a local, resolution is not a choice.

**Why this is the important rule:** shadowing cuts both ways and Lean flags neither direction. A
generated slot name that collides with a mathlib constant makes every proof-body use of that name
mean the slot — which changes what a gold proof elaborates to, silently, and is exactly the failure
`paraphrase.label_valid_frac` would surface downstream with no hint of the cause. The plan's *"no
committed name matches a mathlib constant"* acceptance — pre-registered as `name_collision_max = 0`
in `[S7b.thresholds]` — is therefore the randomiser's **own** check against the environment's name
table; nothing in Lean will do it for free. (The same table lookup
`nearmiss.py` already performed for the inverse reason — a free name can never make a proof
verify — so the instrument exists.)
