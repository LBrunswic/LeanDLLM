# hypothesis-style — what changes when a premise stops being a constant

**Consumer:** S7b's verification substrate, decided 2026-08-01 on the principle *"I favor sound
solutions"*. An instance is written as one declaration, `theorem τ (p₁ : β₁) … (p_K : β_K) : target
:= π`, so every `BASE` slot becomes a binder. Two of the three properties that decision was taken on
survive contact with Lean; the third does not, and one cost was not on the list at all. A second
probe pass (2026-08-01, with the randomiser review) settled two more of the substrate's assumptions:
an expected failure mode that turns out not to exist, and the bulk cost of unused slots, confirmed
benign.

## The claim that motivated it, and which still holds

`paraphrase` presents a gold premise restated in a provably-equivalent form *instead of* the
original, and the model must still use it. That is only sound if **the premise the verifier sees is
the one the model was shown**. Substitute-back — swap the slot's name for the real lemma before
elaborating — fails there by construction: the slot text and the substituted lemma differ
syntactically, and `rw` cares about form. Hypothesis-style makes them the same object. Nothing below
touches that.

## The cost that was not on the list: a hypothesis cannot be universe-polymorphic

`K-a-global-premise-is-polymorphic` — the same identity function as a global `def`, used at `Type 0`
and at `Type 1` in one term:

```
(no messages)      -- clean
```

`K-hypothesis-universes-are-rigid` — the same function as a *hypothesis*:

```
Type mismatch
  p ?m.10
has type
  ?m.9
of sort `Type scmd_u` but is expected to have type
  Type
of sort `Type 1`
```

**A universe parameter of a declaration is rigid inside that declaration's own body.** A global
constant is instantiated freshly at every use site, so `scmd_probe_id` can be applied at two
universes in one term; a hypothesis binder is one fixed instance, so `p` cannot. Renumbering slots so
each has its own universe variable (`hypo.renumber_universes`) makes them independent *for the
theorem's callers* and changes nothing inside the proof — both are rigid there either way.

So a target whose gold proof uses one premise at two different universes **cannot be expressed in
hypothesis style at all**. In most of mathlib this never arises; in `CategoryTheory`, where `Type u`
and `Type (u+1)` appear in the same statement routinely, it is not obviously rare. The rate is
unmeasured, and it is not a rate that can be estimated from the rendering pass — it needs the gold
proofs re-elaborated against hypothesis-style targets. That is S7b's decisive open measurement.

## The property it was expected to have and does not: structural admissibility

The decision recorded that hypothesis-style "makes admissibility structural, retiring most of
`verify.py` stage 1". `K-mathlib-is-in-scope-so-admissibility-is-not-structural`:

```lean
theorem scmd_probe_bypass (p : ∀ (a b : Nat), a + b = b + a) (x y : Nat) :
    x + y = y + x := Nat.add_comm x y
```

```
warning: Variable name `p` is not explicitly referenced.
```

Clean. **The proof ignores the slot and cites the global constant, and the only complaint is an
unused-variable linter warning.** Presenting a premise as a hypothesis does not remove the global
premise from scope, and it cannot: the slot's own type has to be *elaborated*, which needs
`import Mathlib` — the same scope that makes every mathlib lemma reachable by name.

So §3's admissibility check is not retired by the substrate. It is still `verify.py`'s job to reject
a proof naming constants outside `BASE ∪ A`, and R1's randomised slot names do not help here either:
the bypass does not use a slot name, it uses mathlib's.

What hypothesis-style *does* make structural is narrower and still worth having: a slot's text is
now guaranteed to be a well-formed type in the verifier's scope, because it would not elaborate
otherwise. That is the property GAP-M2-006 is about.

## An instance premise in an explicit binder WORKS — the design expectation was wrong

The redesign assumed that a premise whose statement is a class instance — `Fintype α`,
`Decidable p` — would be dead weight in an explicit slot: only `[inst : …]` binders were expected
to join the local instance set, making "instance resolution through a binder" a failure mode to
measure at GAP-M2-008. `K-an-explicit-class-binder-is-a-local-instance` refutes it:

```lean
theorem scmd_probe_inst_explicit {α : Type} (p : Fintype α) :
    0 ≤ Fintype.card α := Nat.zero_le _
```

`α` is a variable, so no global instance can answer, and the declaration is **clean** — no error
and no unused-variable warning, because `p` was consumed. The `pp.explicit` re-print removes any
doubt about the mechanism:

```
@scmd_probe_inst_explicit : ∀ {α : Type} (p : Fintype α),
  @LE.le Nat instLENat (@OfNat.ofNat Nat (nat_lit 0) (instOfNatNat (nat_lit 0))) (@Fintype.card α p)
```

`@Fintype.card α p` — synthesis filled the instance argument with the explicit binder. **Lean adds
every local hypothesis whose type is a class to the local instance set, whatever its bracket.** Two
consequences: `hypo.py` does not need to detect class-typed premises and render them
instance-implicit, and GAP-M2-008's measurement has one less failure mode to bucket — a gold proof
that needs a premise *as an instance* gets it from an ordinary slot. The rigid-universe cost above
is unaffected; a class-typed hypothesis is exactly as monomorphic as any other.

## K_MAX unused slots cost warnings, never an error

An instance at `K = 64` with mean `|deps|` 2.6 leaves ~61 slots unused by the gold proof.
`K-sixty-four-unused-binders-are-warnings-only` elaborates a theorem with 64 unused hypothesis
binders under mathlib's own option set (`autoImplicit false`, `maxSynthPendingDepth 3`,
`pp.unicode.fun true` — the three `scmd/lean/env_cache.py` re-applies): outcome **clean, 0 errors,
64 warnings** — one `unusedVariables` linter message per slot, and nothing else. So `verify.py`'s
`clean()` (no errors, no sorries) is unaffected by slot count, and the warning volume is a property
to expect in REPL replies at scale, not a symptom.

K premises from K different files are simultaneously well-formed in one scope — 8/8 at each of
K = 8, 16, 32 and 59 over the committed fixture **[m]**. Universe *name* collisions across slots are
real (114 universe variables over 59 premises spelled with 6 distinct names), but a shared
`universe` line elaborates anyway: the collision costs generality, not well-formedness, and no
`True := trivial` check can see the difference. `renumber_universes` is therefore justified by the
paragraph above rather than by that measurement, and `tests/integration/test_int_data_hyp.py`
asserts the string property directly rather than pretending the elaboration check covers it.
