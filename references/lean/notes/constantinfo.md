# constantinfo — what the environment stores, and which of it can be a premise

**Consumer:** GAP-M2-001 (9,328 cited premises with no declaration record); `scmd/lean/ambient.py`'s
`NameUniverse`; §7's premise universe.

## The eight variants

`Lean.ConstantInfo` is an inductive with exactly eight constructors — `E-constantinfo-variants`
prints them from the pinned environment:

```
axiomInfo   AxiomVal        defnInfo   DefinitionVal    thmInfo   TheoremVal
opaqueInfo  OpaqueVal       quotInfo   QuotVal          inductInfo InductiveVal
ctorInfo    ConstructorVal  recInfo    RecursorVal
```

Source: `Lean/Declaration.lean` in the pinned toolchain (`ConstantInfo`, and the `value?`/`value!`
accessors at `:482` and `:505` — see `sufficiency-source-vs-kernel`).

## The census, and why the totals do not match `env-names`

`E-constantinfo-census` folds the whole `import Mathlib` environment:

| variant | count |
|---|---|
| `thm` | 523,537 |
| `defn` | 216,485 |
| `ctor` | 9,666 |
| `rec` | 6,975 |
| `induct` | 6,854 |
| `opaque` | 3,292 |
| `axiom` | **15** |
| `quot` | 4 |
| **total** | **766,828** |

`scmd/lean/ambient.py` records 536,783 rows from `DumpEnvNames.lean` — 488,820 public over 10,144
modules, 45,640 private. **The two numbers are 230,045 apart and both are right.** `env.constants`
holds every constant the environment can reach, including internal names `DumpEnvNames` filters
(match auxiliaries, `.proof_N`, instance projections generated during elaboration). The census is
the *ceiling*; the name table is the *premise-eligible* population. Anyone reconciling the two later
should start here rather than assuming one is stale.

**15 axioms in the whole of mathlib.** That is the number `kernel-and-axioms` rests on: the trusted
base is three declared axioms plus a handful of implementation ones, not a long tail.

## Which variants can occupy a `BASE` slot

A premise slot carries `name : type`, so the requirement is a type — which all eight have — and a
*statement a proof can cite*, which is narrower:

- `thmInfo` — the ordinary case. 523,537 of them, and §7's universe is essentially this minus
  non-`Mathlib.` modules.
- `defnInfo` — citable (`Nat.succ`, `Prod.fst`), and the reason the premise universe is not simply
  "theorems": a definition is a legitimate thing for a proof to name.
- `ctorInfo`, `recInfo`, `inductInfo` — citable and **never written as a source declaration**, which
  is `generated-declarations`' subject and the largest single component of GAP-M2-001.
- `axiomInfo`, `quotInfo` — ambient by construction. A proof citing `Classical.choice` is citing
  `A`, not a premise.
- `opaqueInfo` — 3,292, and not yet examined here. **Open:** whether any is cited by a mathlib proof
  at all; `references/lean/OPEN.md` carries it.

## The consequence for GAP-M2-001

The gap is *not* "9,328 names are missing from Lean". Every one of them is in this table with a type
the elaborator can print. They are missing from **S2's extraction**, which is a pass over source
declarations, and no source declaration produced them. So the fix is a lookup in the environment,
not a re-parse — which is what makes it a fourth TSV column in `DumpEnvNames.lean` rather than a
new pass.
