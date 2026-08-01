# generated-declarations — the names no source line ever wrote

**Consumer:** GAP-M2-001 — 9,328 of 110,181 cited premises have no declaration record, which drops
34,978 of 196,929 parsed blocks (17.8%) and takes the corpus from §3.2's 182,250 to 160,654.

## Two different reasons a name has no source record, and only one was expected

### 1. It exists, and its source position is the parent command

`E-generated-recursor-has-no-source` asks the environment about five names:

```
Nat.rec          rec    ranges=true
Nat.casesOn      defn   ranges=true
Nat.noConfusion  defn   ranges=true
Prod.fst         defn   ranges=true
Nat.add.eq_def   ABSENT
```

**`ranges=true` on the first four is the surprise, and it corrects the obvious assumption.** These
declarations are not position-less: `findDeclarationRanges?` returns a range for every one. The
range points at the command that *caused* them — `inductive Nat`, `structure Prod` — because that is
where they came from. So the reason S2 has no record is not that Lean lost the position; it is that
S2's extraction is keyed by *declaration*, and one `inductive` command yields a header for itself
and none for the eight constants it generates.

That reframes the fix. It is not "recover a missing position". It is "ask the environment for a type
by name", which is one `ppExpr` call in a pass that already walks every constant.

### 2. It does not exist yet

`E-equation-lemmas-are-lazy`:

```
before=false
getEqnsFor?=(some [Nat.add.eq_1, Nat.add.eq_2])
after=true
```

**Equation lemmas are materialised on demand, and asking for them mutates the environment.**
`Nat.add.eq_1` is absent from `env.constants` until something requests it; after `getEqnsFor?` it is
there. `Nat.add.eq_def` was likewise ABSENT in the probe above.

This is the one that would have been expensive to discover late. A pass that walks `env.constants`
and dumps every name — which is exactly what `DumpEnvNames.lean` does — **cannot see a name that
nothing has forced**, and the set it sees depends on what elaborated earlier in that environment.
Two runs of the same dump over the same mathlib can legitimately differ if one of them happened to
follow a command that forced an equation lemma.

**Consequence for GAP-M2-001's fix:** the fourth-TSV-column approach inherits this. If any of the
9,328 are equation lemmas, they will be absent from a whole-environment walk and present in a
citation, and the join will silently drop them again — with a smaller number and the same shape.
The check to run before trusting the fix is: of the 9,328, how many does a fresh
`import Mathlib` environment actually contain? That is in `references/lean/OPEN.md`.

## `to_additive` images are ordinary constants

`E-to-additive-pair`:

```
mul_comm exists=true ranges=true
add_comm exists=true ranges=true
mul_one  exists=true ranges=true
add_zero exists=true ranges=true
```

and both `add_comm` and `mul_comm` report module `Mathlib.Algebra.Group.Defs` — the additive image
is attributed to the module of its multiplicative source, because that is where the attribute ran.
So `to_additive` products are indistinguishable from hand-written declarations at the level of
"exists, has a type, has a range, has a module". They differ only in that no source line in that
module spells `add_comm`. See `to-additive` for the name-generation rule.

## What this does not settle

Whether the 9,328 are dominated by recursors, projections, `to_additive` images or equation lemmas.
That is a join between the cited-premise list and this environment, it is cheap, and it decides
whether the fix is one `ppExpr` column or a forcing pass as well. Logged in `OPEN.md`.
