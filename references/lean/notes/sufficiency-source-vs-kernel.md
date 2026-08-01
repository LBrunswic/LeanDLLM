# sufficiency-source-vs-kernel — what §3's guarantee actually guarantees

**Consumer:** §10 **R7** ("source-level ≠ kernel-level sufficiency"), currently mitigated by a
paragraph; §3's sufficiency guarantee; `scmd/lean/verify.py`'s `admissible`; the deps-removed
ablation's interpretation (R1, R3).

## The two statements, written out

**Source-level sufficiency**, which is what SCMD builds and checks: every library name *written* in
the proof source π is in `BASE ∪ A`. `verify.py` decides it from the parser's own `ident` nodes.

**Kernel-level sufficiency**, which is what "a proof of TARGET exists using only BASE + A" sounds
like it means: every constant occurring in the elaborated proof TERM is in `BASE ∪ A ∪ axioms`.

These are not the same statement, and the gap is not a corner case.

## The gap, measured

`K-elaborator-introduces-unwritten-constants` elaborates two proofs and asks the environment for
`getUsedConstants` on each proof term.

```lean
theorem scmd_probe_simp  (n : Nat) : n + 0 = n := by simp
theorem scmd_probe_exact (a b : Nat) : a + b = b + a := Nat.add_comm a b
```

```
scmd_probe_simp  n_used=16
    AddMonoid.toAddZeroClass  Eq  Eq.trans  HAdd.hAdd  Nat  Nat.instAddMonoid
    OfNat.ofNat  True  add_zero  congrArg  congrFun'  eq_self  instAddNat
    instHAdd  instOfNatNat  of_eq_true
scmd_probe_exact n_used=2
    Nat  Nat.add_comm
```

**The `simp` proof writes zero library names and consumes sixteen constants**, one of which
(`add_zero`) is an ordinary mathlib lemma and the rest of which are instances, congruence lemmas and
`simp`'s own rewriting scaffolding (`of_eq_true`, `eq_self`, `Eq.trans`). The explicit proof writes
one name and consumes two. So the ratio is not a constant factor — it is entirely determined by how
much of the work the automation did.

`K-decide-constant-use` gives a third data point: `decide` on `(2 : Nat) + 2 = 4` — a goal whose
source names nothing at all — consumes **14** constants.

## Why this is a definition question and not a bug

§3 defines the task at source level *deliberately*, and both sides of every comparison are scored by
the same rule: the gold proofs' `BASE` is extracted from source-level dependencies, and a sampled
proof's admissibility is judged the same way. Nothing is inconsistent, and no measurement in the
repo is wrong because of this.

What the gap does is bound what a `pass@1` number *means*. Specifically:

- **§3.1's zero-dependency proofs are not premise-free.** 25.8% of mathlib proofs have no
  source-level dependency **[m]**. `scmd_probe_simp` is a member of that class and it uses
  `add_zero`. Those proofs' premises are inside the automation, which is precisely why
  `scmd/lean/canon.py` exists — canonicalisation turns `simp` into `simp only [deps]` and moves them
  back into the open.
- **R3's "BASE not load-bearing" has a mechanism, not just a symptom.** A model can score without
  using `BASE` by emitting automation, and the automation's reach is `ambient-reach`'s subject.
- **R1's deps-removed ablation is the right instrument and this says why.** If BASE is removed and
  pass@1 does not collapse, the residue is exactly the theorems the ambient theory can close alone.

## The instrument Lean gives you, and the one it does not

`#print axioms` does **not** answer this (`kernel-and-axioms`, `K-print-axioms-is-not-a-constant-closure`).
The thing that does is `getUsedConstants` on the proof term — but Lean makes you ask twice.
`K-theorem-values-are-opaque-by-default`:

```
value? default=false
value? allowOpaque=true
```

`ConstantInfo.value?` returns `none` for a theorem unless `allowOpaque := true` is passed, and
`value!` **panics** — verbatim from `Lean/Declaration.lean:505-510` in the pinned toolchain:

```lean
def value! (info : ConstantInfo) (allowOpaque := false) : Expr :=
  match info with
  | .defnInfo {value, ..}   => value
  | .thmInfo  {value, ..}   => if allowOpaque then value else panic! "declaration with value expected"
```

That default is proof irrelevance showing through the API: a theorem's proof term is not something
the system expects you to look at, because nothing may depend on *which* proof was given. It is a
fair warning that "which constants did this proof use" is a question about the elaborator's output
rather than about the mathematics.

## What would close R7 rather than describing it

A measurement, and the pieces exist. For the 200 gold proofs in `tests/fixtures/gold_oracle.jsonl`,
each already elaborated against its own extracted `BASE`: take the proof term's transitive constant
closure, subtract `BASE`, subtract the ambient modules (`Init.*`, `Std.*`, `Lean.*`, `Batteries.*`,
…), and report what is left — the count and the distribution of Mathlib-defined constants a
source-level-admissible proof consumes without naming.

That number is R7's realised size. It is one `#eval` per gold proof in a session that S3 already
builds, it produces a figure the whitepaper can carry, and it converts a risk currently mitigated by
"freeze and publish `A`" into something falsifiable. Logged in `OPEN.md`; it is not run here because
a corpus-scale figure belongs to a stage's evidence chain rather than to a knowledge base.
