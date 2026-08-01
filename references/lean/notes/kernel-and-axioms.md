# kernel-and-axioms — the trusted base, and the three ways a proof can cheat

**Consumer:** `scmd/lean/verify.py`'s third conjunct (`axioms_ok`); `AMBIENT_V1.axioms`; §10 R7.

## The whole of mathlib rests on 15 axioms

`E-constantinfo-census` (see `constantinfo`) counts `axiom 15` over the entire `import Mathlib`
environment. Three of them are the ones §3 declares allowed:

```
propext            Classical.choice            Quot.sound
```

`ALLOWED_AXIOMS` in `scmd/lean/ambient.py` is that set, as **data** on `AMBIENT_V1` with a digest,
so changing it turns `test_the_declared_sets_are_frozen_by_digest` red — the designed signal.

## `sorry` is visible twice, and that redundancy is not waste

`K-sorry-axioms`:

```
warning: declaration uses `sorry`
info:    'scmd_probe_sorry' depends on axioms: [sorryAx]
```

with `n_sorries: 1` on the reply. So a `sorry` proof is caught by the `sorries` array, by a warning,
and by `#print axioms`. Three independent detectors for the obvious hole.

## `native_decide` is caught by exactly one of them

`K-native-decide-axioms`:

```
'scmd_probe_nd' depends on axioms: [scmd_probe_nd._native.native_decide.ax_1]
```

The proof is clean: no error, no `sorry`, nothing in the reply distinguishes it from a real proof.
`#print axioms` is the only thing that sees it, which is why `axioms_ok` is a third conjunct rather
than a nicety — a model that learned to emit `native_decide` would score on §9's verified pass@k
without proving anything.

**Two details a denylist would get wrong.** The axiom is not `Lean.ofReduceBool`; at this pin it is
a **generated** name, `<theorem>._native.native_decide.ax_1`, minted per declaration. So a check
that denies a fixed list of known-bad axioms misses it, while an allowlist — anything not in
`{propext, Classical.choice, Quot.sound}` is a rejection — catches it by construction. That is the
measurement behind the allowlist shape, and it is why `verify.py` parses against the allowed set
rather than against a set of forbidden ones.

## `#print axioms` reports axioms, not constants

`K-print-axioms-is-not-a-constant-closure` elaborates a proof that explicitly cites `Nat.add_comm`
and asks:

```
'scmd_probe_uses' does not depend on any axioms
```

`Nat.add_comm` is a theorem, not an axiom, so it does not appear — correctly. **`#print axioms` is
not an instrument for "which library facts did this proof use", and nothing else in the reply is
either.** That is R7's whole shape, and `sufficiency-source-vs-kernel` is where it is measured.

## What the kernel actually rechecks

The elaborator produces a term; the kernel typechecks it independently, and the elaborator's
conveniences — unification, instance synthesis, coercion insertion, `simp`'s rewriting — leave no
trace beyond the term they produced. This is why `usedConstants` on the elaborated value is a
*complete* record of what a proof depends on and the source text is not: everything the elaborator
inserted is in the term and in nothing else.
