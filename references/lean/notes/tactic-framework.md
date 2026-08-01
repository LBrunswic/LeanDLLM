# tactic-framework — combinators, and the two ways a tactic block fails

**Consumer:** `scmd/data/nearmiss.py`'s bounded battery (S7); `scmd/lean/canon.py`; §3's
`AMBIENT_V1.structural`; S15's repair loop.

## An unavailable tactic is a PARSE error, and `first` cannot catch it

The finding that cost S7 54 of 158 mutants in one file. `T-unknown-tactic-is-a-parse-error` runs, in
a **bare** environment with no imports at all:

```lean
theorem scmd_probe_unknown (n : Nat) : n + 0 = n := by
  first
  | (scmd_no_such_tactic; done)
  | (simp; done)
```

and records **two** errors:

```
unknown tactic          (line 3, column 6)
unsolved goals …        (line 1, column 52)
```

The second alternative would have closed the goal. It never ran. `first` is a *tactic* combinator:
it backtracks over alternatives that fail to ELABORATE, and an unknown tactic name fails to PARSE,
which happens strictly earlier and takes the whole block with it. One absent battery member poisons
every mutant in a file whose import closure lacks it — which is why the S7 battery is
`rfl assumption trivial omega decide simp simp_all exact?` and not the richer list
(`norm_num`, `tauto`, `aesop`, `positivity`, `linarith`, `ring`) that a small-closure file cannot
parse.

Note the header on this probe is `""`. The claim is *about* import closure, so running it under
`import Mathlib` would answer a different question — and `simp` being available in a bare
environment is the other half of what makes the battery's core safe.

## `first` commits to the first alternative that makes PROGRESS, not the first that closes the goal

`T-first-commits-on-progress` runs `first | simp | exact?` on a goal `simp` closes, and Lean's own
linters say it out loud:

```
warning: this tactic is never executed
warning: 'exact?' tactic does nothing
```

So `first | simp | exact?` never reaches `exact?` — and would not even if `simp` had left the goal
open, because `simp` *succeeds as a tactic* whenever it rewrites anything. **The linter would have
told S7 this in advance**, which is worth knowing for the next battery: `linter.unreachableTactic`
is on by default and its warning is in the reply.

## `(tac; done)` per alternative is what forces the backtrack

One claim in two probes, because a single "it closed" observation is ambiguous.

`T-simp-alone-cannot-close-it` is the control and it must FAIL:

```lean
theorem … (a b : Nat) (h : a = b) : a + 0 = b := by simp
-- error: unsolved goals   a b : ℕ   h : a = b   ⊢ a = b
```

`simp` rewrites `a + 0` to `a` and stops; it does not use hypotheses. `T-first-with-done-backtracks`
wraps the same goal:

```lean
first
| (simp; done)      -- progress, but `done` fails -> backtrack
| (simp [h]; done)  -- closes
| sorry
```

and elaborates cleanly. Together: `done` converts "made progress" into "closed the goal", which is
the only thing that makes `first` mean what a battery needs it to mean.

The S7 battery ends `| sorry` for a second reason — it turns "unproved" and "did not elaborate" into
a *count* (`errors`, `sorries`) rather than a match on Lean's message text, which would be a
pattern-match against prose that changes between toolchains.

## Why the battery's error is one-sided, and what would make it two-sided

"Not provable" means "not provable by this battery within this budget", never "false". The error
runs in the safe direction — a mutant that IS equivalent but that the battery cannot see survives
into the bank, inflating it rather than corrupting the corpus.

The literature pass of 2026-08-01 named the two-sided instrument: prove the NEGATION. DeepSeek-Prover
(`references/scmd.bib`, `xin2024deepseekprover`) runs `Γ ⊢ P` and `Γ ⊢ ¬P` concurrently and stops at
the first, *"conclusively demonstrating the unprovability of the other"*. Where that succeeds the
mutant is certified false rather than merely unclosed. Pending at S7; see the staged plan.

## `AUTOMATION` vs `STRUCTURAL` — a classification question this note does not settle

`scmd/lean/ambient.py` justifies `AUTOMATION_TACTICS` as tactics that *"discharge goals from global
state (the simp set, Polyrith's oracle, decision procedures) rather than from `BASE`"*, and lists
seven. But `simp`, `simp_all`, `aesop`, `tauto`, `field_simp`, `continuity`, `measurability`,
`fun_prop` and `polyrith` sit in `STRUCTURAL_TACTICS`, whose stated criterion is that they *"never
name a library fact"*. By the first criterion those nine belong with the automation set — see
`ambient-reach` for how much they reach.

Whether it matters depends on where the split is consumed rather than on the wording, and that is
not yet traced. `NON_IDENTIFIER_TOKENS` takes the union, so dependency extraction is unaffected
either way. Logged in `OPEN.md` as a question with a Verify command, not asserted as a defect.
