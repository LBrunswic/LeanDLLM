# ambient-reach — how much of mathlib is free

**Consumer:** §3's ambient theory `A`; §10 **R3** ("BASE not load-bearing") and **R1**;
`scmd/lean/ambient.py`'s `AUTOMATION_TACTICS` / `STRUCTURAL_TACTICS` split; `scmd/lean/canon.py`.

## The default simp set is 97,393 lemmas

`K-default-simp-set-size` asks the `simpExtension` for its theorem set at `import Mathlib`:

```
default_simp=97393
post=97382 pre=10
```

`simp` is admissible — it is in `STRUCTURAL_TACTICS`, so `verify.py` will not reject a proof for
writing it, and it names no library fact for `deps.py` to extract. So **one admissible token reaches
97,393 lemmas without occupying any of the K=64 premise slots.**

For scale: the premise universe is 358,640 Mathlib-defined public names
(`scmd/lean/ambient.py`). The default simp set is **27% of it**, available for free, in every
example, regardless of what `BASE` contains.

`K-decide-constant-use` is the same point from the other end: `decide` on `(2 : Nat) + 2 = 4`
consumes 14 constants from a source that names none.

## What this does and does not mean

**It does not mean the task is broken.** §3 declares `A` to include a frozen automation set on
purpose; a prover that may not use `simp` is not a Lean prover. Both the gold proofs and the model
are scored under the same `A`, so no comparison in the project is unfair because of this, and
`AMBIENT_VERSION` is folded into `corpus_id` precisely so that two runs under different `A` are
never compared.

**It does mean three numbers should be read with it in view:**

1. **§3.1's 25.8% zero-dependency proofs [m]** are proofs whose premises live inside those 97,393.
   Canonicalisation (`canon.py`) exists to pull them back out, and its measured yield — 0.8649, with
   23,663 premises made explicit — is the fraction it recovers.
2. **R3's detection** ("low pointer usage") has a mechanism: a model that learns to emit `simp` is
   not failing to use `BASE` for want of capacity, it is taking a shortcut the task allows.
3. **R1's deps-removed ablation** is the honest instrument, and its floor is not zero. Whatever the
   ambient theory can close alone will still be closed with `BASE` removed, so a non-zero residue is
   expected and the gate's `≤ 0.20× headline and ≤ 5 pp absolute` should be read as being about that
   residue rather than about memorisation alone.

## The classification question

`scmd/lean/ambient.py` gives `AUTOMATION_TACTICS` a criterion — tactics that *"discharge goals from
global state (the simp set, Polyrith's oracle, decision procedures) rather than from `BASE`"* — and
then lists seven: `rfl omega ring norm_num positivity decide linarith`.

By that criterion, these members of `STRUCTURAL_TACTICS` belong with them:

| tactic | global state it discharges from |
|---|---|
| `simp`, `simp_all`, `simpa` | the 97,393-lemma default simp set, measured above |
| `aesop` | its own rule sets, extensible by attribute |
| `tauto`, `field_simp`, `gcongr`, `bound` | attribute-driven lemma sets |
| `continuity`, `measurability`, `fun_prop` | discharge by attribute-tagged lemma search |
| `polyrith`, `nlinarith` | oracles |

`STRUCTURAL_TACTICS`' own stated criterion is that its members *"shape a proof but never name a
library fact"*, which is true of all of them **lexically** and false of all of them
**semantically** — naming no fact and using no fact are different properties, and this note's
measurement is the difference.

**This note did not conclude that the split is wrong.** Where the split is consumed decides whether
it matters: `NON_IDENTIFIER_TOKENS` takes the union, so dependency extraction and admissibility are
unaffected either way, and `canon.py` selects whole-proof automation calls by a list that may or may
not be this one. Tracing every consumer is a small job and it is logged in `OPEN.md` with the
command to run. Until then the honest statement was: **the two sets are documented by two criteria
that classify at least nine tactics differently, and the reach of the ones in the structural set is
97,393 lemmas.**

## MEASURED 2026-08-07 — the split is backwards, by 1.65× in reach

Everything above rests on **two single-goal probes** (`K-default-simp-set-size` and
`K-decide-constant-use`). `tools/measure/ambient_baseline.py` is the first population measurement:
15 constant proofs, each tried **separately**, on the S17 pilot's 200 `file`-split held-out
targets, through `scmd.lean.verify.verify` with the real `BASE`. Fixture
`tests/fixtures/ambient_baseline.json`, test `tests/unit/test_measure_ambient_baseline.py`,
22.3 min CPU/REPL **[m]** hyperlolipop, mathlib `fabf563a`.

| set | best-of, over 200 targets | members |
|---|---:|---|
| declared `AUTOMATION_TACTICS` | **31 (0.1550)** | `rfl` 25 · `norm_num` 7 · `omega` 2 · `ring` 1 · `positivity` 0 · `decide` 0 · `linarith` 0 |
| the six `STRUCTURAL` members named above | **51 (0.2550)** | `aesop` 45 · `tauto` 30 · `simp_all` 16 · `simpa` 15 · `simp` 14 · `field_simp` 0 |
| the floor (`trivial`, `assumption`) | 31 (0.1550) | `trivial` 31 · `assumption` 1 |
| **all fifteen** | **53 (0.2650)** | a lower bound: 7 calls hit the 30 s timeout |

**`by aesop` alone (45) beats all seven automation members combined (31).** So the semantic half of
the question is settled and the answer is not marginal: the set documented as *"never names a
library fact"* discharges 1.65× more goals from global state than the set documented as *"discharges
from global state"*. The consumer half is unchanged — nothing outside `ambient.py` and its own test
reads the two names apart — so this is still not a live defect. It is the measurement that would
have to precede making the split mean anything, and it is now taken.

**The number that matters outside this note is the ceiling.** 0.2650 of held-out mathlib falls to
one admissible token, against the SCMD pilot's measured pass@1 of 0.10375 over the identical
targets — R3 and R7 arriving together as a measurement. `reports/gaps/S17.json` GAP-M7-007 carries
the decomposition (0.34434 inside the reachable set, 0.01701 outside it, a 20.2× ratio) and
`doc/pass1-audit.md` the reading.
