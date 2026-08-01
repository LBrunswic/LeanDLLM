# names-and-visibility — resolution, `protected`, `private`, and the rule S3 paid for

**Consumer:** `scmd/lean/deps.py`'s `resolve`; `scmd/lean/verify.py`'s admissibility check;
`scmd/lean/ambient.py`'s `protected` flag; S3's namespace fix; S8's label builder.

## A dotted declaration NAME opens its own namespace

The rule S3 discovered by scoring 5 of 200 gold proofs inadmissible against their own `BASE`.
`E-dotted-decl-opens-namespace` elaborates four commands in one block:

```lean
namespace ScmdProbe
theorem a : True := trivial
end ScmdProbe
theorem ScmdProbe.b : True := a      -- line 4
theorem scmd_probe_c : True := a     -- line 5
```

The recorded reply carries **exactly one error, at line 5**:

```
Unknown identifier `a`   (line 5, column 31)
```

Read both halves. Line 4 elaborates: writing `ScmdProbe.b` opens `ScmdProbe` for the body, so bare
`a` resolves to `ScmdProbe.a`. Line 5 does not, because `scmd_probe_c` is not dotted. **Silence at
line 4 is the positive half of the claim** and is easy to miss in the recorded observation, which
lists only what went wrong.

16.2% of mathlib declarations write part of the namespace into the name, so a resolver that reads
the namespace as `full_name` minus `source_name` mis-resolves all of them. `namespace_of` is
`full_name` minus its **last** component.

## `open` does not bring a `protected` name into scope

`E-protected-open` asks `open Nat in #check @add_comm` and gets:

```
@add_comm : ∀ {G : Type u_1} [inst : AddCommMagma G] (a b : G), a + b = b + a
```

That is the **root** `add_comm` from `Mathlib.Algebra.Group.Defs`, not `Nat.add_comm`, because
`Nat.add_comm` is `protected`. 41,010 names carry the flag (39,919 of them public), so a resolver
that walks the `open` list without it picks a different constant — silently, and with a `BASE` that
still looks entirely plausible. This is why `NameUniverse` carries `protected` rather than deriving
visibility from the name alone.

## `private` names are mangled, and the mangling is reversible

`E-private-name-mangling` declares `private theorem scmd_probe_priv` and looks it up:

```
raw=_private.0.scmd_probe_priv
  isPrivateName=true
  privateToUserName?=(some scmd_probe_priv)
```

The constant table holds `_private.0.<user name>`; `Lean.privateToUserName?`
(`Lean/PrivateName.lean:63` in the pinned toolchain) recovers the written name and returns `none`
for a public one, so it doubles as the test. The `0` is a module-scoped hash slot — in mathlib
proper the prefix carries the defining module, which is what makes two private names with the same
user name distinct constants.

**Why this matters to §7 rather than being trivia:** 2,736 private declarations are in the corpus
and are legitimate TARGETs, but they can never be premises — no other module can cite them. The
premise universe must filter on `is_private`, and the filter has to run on the *raw* name, because
after `privateToUserName?` a private `foo` and a public `foo` are the same string.

## The resolution rule, stated once

`scmd/lean/deps.py` resolves a written token by longest resolving PREFIX against the environment's
name table, honouring the enclosing namespaces (including the one a dotted declaration name opens),
the `open` list, and `protected`. Two consequences worth keeping in view:

- **v1 stored written tokens, v2 stores resolved constants.** `isUnit_C.mp` is one token to a regex
  and `Complex.isUnit_C` + `Iff.mp` to a resolver. That is the whole of WR-06's 91.8% containment.
- **Ambiguity is deferred, not guessed.** `pow_mem` written inside `namespace Submonoid` is root
  `pow_mem` to the elaborator and `Submonoid.pow_mem` to the longest-prefix rule. The cheap verifier
  stage refuses to reject on an ambiguous name precisely because it would be guessing where the REPL
  stage will know.
