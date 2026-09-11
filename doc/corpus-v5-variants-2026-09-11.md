# corpus_v5's benchmark arms — five variants, four single-variable steps

**2026-09-11, node1.** A design proposal, not a pre-registration: no `gates.toml` block is written
here and no threshold moves. It exists so that the arms are chosen from measurements rather than
from the two axes' names. Every figure below is `[m]` from the FLT checkout unless marked `[d]`.

Companions: `doc/corpus-v5-preflight-2026-09-11.md` (the checkout),
`doc/corpus-v5-buildcost-2026-09-11.md` (what it costs to build),
`doc/canvas-ladder-2026-09-10.md` (the geometry pre-flight, whose result is read in §2).

## 1 · Three measurements that set the axes

### 1.1 The current geometry drops three of every four flagship targets

600 `P2M/Sol` files, seed 0, `theorem solution`'s own signature and proof body through **ms16k**:

| | mean | median | p90 | max |
|---|---:|---:|---:|---:|
| statement (charged to `LT`) | 376.9 | 170 | 930 | 6,720 |
| proof (charged to `LY`) | 1,075.2 | 373 | 2,665 | 22,623 |

Joint fit — the fraction of `theorem solution` targets an assembly would **keep**, since
`scmd/data/build.py:23` drops an over-budget example rather than truncating it:

| `LT` \ `LY` | 384 | 512 | 768 | **1024** | 1536 |
|---|---:|---:|---:|---:|---:|
| **128** (today) | **0.245** | 0.283 | 0.315 | 0.333 | 0.342 |
| 192 | 0.337 | 0.390 | 0.443 | 0.478 | 0.498 |
| 256 | 0.380 | 0.435 | 0.502 | 0.543 | 0.573 |
| **384** | **0.445** | 0.503 | 0.590 | **0.638** | 0.682 |
| 512 | 0.473 | 0.535 | 0.625 | 0.677 | 0.728 |
| 768 | 0.492 | 0.555 | 0.650 | 0.707 | 0.765 |
| 1024 | 0.498 | 0.567 | 0.665 | 0.725 | 0.785 |

**`LT` is the binding budget and it is the cheap one.** Marginally `LT = 128` keeps 0.372 and
`LY = 384` keeps 0.510, so the statement is what excludes more — and the encoder is
`LT + K·Lp = LT + 5,120`, so `LT` 128 → 384 is **+4.9% of encoder length** [d] and costs the
decoder nothing. `LY` 384 → 1024 is **2.67× cross-attention and ~7.1× decoder self-attention** [d],
which is the expensive half. Any single arm that moves both confounds a 5% change with a 167% one,
which is why §3 moves them in separate steps.

(`doc/canvas-ladder-2026-09-10.md` measured 22.0% joint on a 200-file sample against 24.5% here;
the difference is the signature-capture boundary, and both say `LT` binds.)

### 1.2 "Include the helpers or not" is TWO questions, and they have opposite costs

600 Sol files. Local helper declarations sitting above `theorem solution` **in its own file**:

| | mean | median | p90 | max |
|---|---:|---:|---:|---:|
| **declared** above the target | 20.24 | 6 | 59 | 542 |
| **cited** by the target | **1.58** | **0** | 5 | 41 |

67.3% of targets cite **no** local helper; 94.5% cite ≤ 8; 100% cite ≤ 48. Extrapolated over
29,511 files the declared population is ~622,000, which is the announcement's "≈533,000" to within
the sampling error of a seed-0 draw.

So the helpers are a **cascade that mostly serves itself**: 20 are declared, 1.6 are used by the
theorem they were manufactured for. That splits the caveats §4 question in two, and the two land
on different budgets:

- **A1 — are helpers PREMISES** (may occupy a `BASE` slot, may be drawn as distractors)? **Cheap on
  `K`**: the measured demand is 1.58 slots mean, 41 max, so `K = 64` is untouched. **Expensive on
  the distractor universe**: ~622k names against mathlib's 100,853 is a **6.2× pool** that is
  entirely one generator's output.
- **A2 — are helpers TARGETS** (their own training examples)? **This is the corpus-size lever and
  nothing else is**: ~622k candidate targets against the 29,511 `theorem solution`, i.e. the
  difference between corpus_v5 being corpus_v3 plus 19k rows and corpus_v5 being 3.6× corpus_v3.

Treating these as one switch is what the phase documents do, and it is the thing to stop doing:
A1 is a difficulty knob and A2 is a scale knob.

### 1.3 `Theorems/` is 29,511 adapter shims and contributes no target material

This one was not in any planning document and it deletes half the repo's apparent target supply.
A `Theorems/Thm_*.lean` imports its matching `P2M/Sol/S_*.lean` and discharges the theorem in one
line:

```lean
theorem AbsoluteValue.Completion.isUltrametricDist_of_isNonarchimedean … := by
  p2m_exact_reverting @_root_.P2MW.S_AbsoluteValue_….solution
```

Over an 800-file seed-1 draw: **100% are that shape** (789 single-line, 11 line-wrapped, 0
anything else), mean proof body **2.2 words**. So:

- **`Theorems` must not become 29,511 training targets.** Their proof is "cite the one thing",
  which is the degenerate-proof class corpus_v3's `drop_degenerate_proofs` screen exists to
  remove — and 29,511 of them would be 13% of the corpus teaching the shortcut that `BASE`
  selection is a one-element lookup.
- It also explains the import graph: a Sol file's `import Theorems.Thm_*` lines reach other
  solutions *through* their shims, so §1.4's control is measuring real inter-theorem dependency.
- And it re-reads the headline. FLT is 12.36× mathlib **by bytes**, but `P2M/Sol` is 882 MB of the
  1,170 MB (75.4%) and is where every usable target lives; `Theorems` is 276 MB of shims.

### 1.4 The `BASE`-is-free-from-imports asset covers 5,491 targets, not 29,511

From the pre-flight, repeated here because §4 turns it into a reporting stratum rather than an
arm: 22,540 of 29,511 Sol files (76.4%) `import Mathlib` and so admit the whole ambient theory in
one line; only **5,491** both cite `Thm_` premises and keep Mathlib closed.

## 2 · What the canvas ladder already answers, and what it does not

`doc/canvas-ladder-2026-09-10.md` ran on 2026-09-10. Content-only held-out loss at 5,276 steps,
2,000 rows × 4 draws, population held fixed at `max_proof_tokens = 96` so all arms train on the
same 160,038 rows:

| arm | `ly` | content loss | tail share of positions |
|---|---:|---:|---:|
| c384 seed 0 | 384 | 4.0613 | 94.88% |
| **c384 seed 1** | 384 | **3.9624** | 94.89% |
| c192 | 192 | 3.9427 | 89.73% |
| c128 | 128 | 3.9519 | 84.61% |
| c96 | 96 | 3.9015 | 79.48% |

**The ladder landed on its own third branch.** It is non-monotone (c96 is the *lowest*), and the
two c384 seeds differ by **0.0989** — 23× the 0.0043 the document pre-registered as the
not-a-difference floor, and larger than the entire spread between the other arms. Its own reading
rule says what to conclude: *"the ladder has measured noise it cannot resolve and the answer is
more seeds, not a story."*

What survives as usable: **content loss is insensitive to the canvas over a 4× range**, which is
weak evidence that canvas size is a cost question rather than a semantics one — the branch the
document called "the conclusion that matters for corpus_v5". What does **not** survive: the
document's own warning that *"a ladder run downward does not establish that the same seam runs
upward"*. `LY = 1024` is unmeasured, and §3 prices it as compute with the pin owed.

One number does transfer and it inverts. At `ly = 384` on corpus_v2, `canvas_content_frac` is
**5.1%** — the `<pad>` tail is 91–95% of scored positions. FLT's mean `theorem solution` proof is
**1,075 tokens**, so at `LY = 1024` the FLT rows are mostly *content*. The tail-dilution argument
that motivated shortening the canvas does not apply to this corpus.

## 3 · The five arms — a ladder, one variable per step

Every arm is pilot-40M, **equal optimizer-step budget** (token-budget-first, `caveats.md` §10 —
not equal epochs, because the corpora differ in size by 3.6×). `K = 64`, `Lp = 80` throughout.

| arm | `LT` | `LY` | helpers as premises | helpers as targets | Sol targets kept | est. examples |
|---|---:|---:|:--:|:--:|---:|---:|
| **a** control | 128 | 384 | no | no | 0.245 → 7.2k | ~203k |
| **b** cheap geometry | **384** | 384 | no | no | 0.445 → 13.1k | ~209k |
| **c** full geometry | 384 | **1024** | no | no | 0.638 → 18.8k | ~215k |
| **d** helpers as premises | 384 | 1024 | **yes** | no | 0.638 → 18.8k | ~215k |
| **e** helpers as targets | 384 | 1024 | yes | **yes** | 0.638 → 18.8k | **~775k** |

Example counts are `[d]`: mathlib `db584cd6` contributes ~196k (v2's 192,836 scaled by 8,311/8,169
modules), plus the Sol column, plus for **e** the ~622k helper declarations at an assumed 0.9 fit
— the one estimate here that a build replaces rather than confirms.

**The four steps, and what each one buys:**

| step | one variable | cost | the question |
|---|---|---|---|
| a → b | `LT` 128 → 384 | **+4.9% encoder**, zero decoder | Is the cheap half of the geometry most of the benefit? 1.8× the targets for 5%. |
| b → c | `LY` 384 → 1024 | **2.67× x-attn, ~7.1× dec self-attn** [d] | Is the expensive half worth it? 1.4× more targets on top. |
| c → d | helpers enter the premise universe | free in `K` (1.58 slots measured); **6.2× distractor pool** | Does a generator's own scaffolding make a better or a worse distractor set? |
| d → e | helpers become targets | corpus **×3.6** | The regime change. a–d are corpus_v3 + ~19k rows; only **e** is the order of magnitude the phase was justified by. |

**Why a ladder rather than a factorial.** Each step is one variable against the arm below it, which
is the discipline the v3 freeze used ("deliberately one-variable"). A 2×2×2 would be 8 arms and
would still not separate `LT` from `LY`.

## 4 · What is held fixed, which is the part that makes the arms readable

**Two eval sets, both fixed before any arm runs, and neither derived from an arm's own corpus.**
The arms have different expressible populations, so an arm scored on its own held-out set measures
the corpus's generosity and not the model:

- **COMMON** — drawn from arm **a**'s population (`LT ≤ 128`, `LY ≤ 384`), which every arm can
  express. **This is the only cross-arm comparable number.**
- **WIDE** — drawn from arm **c**'s population. Scoreable by b–e; **a cannot express it**, and its
  absence there is a property of the geometry, reported as such rather than as a failure.

Both are verified **pass@32** (the post-R4 standard), `theorem solution` targets only — helper
targets never enter an eval set, in any arm, because a corpus that adds 560k easy rows would
otherwise show an improvement that is a change of subject.

**Report-only strata in every arm**, because they cost nothing once the draws exist:

- **per-source** — mathlib vs FLT. `caveats.md` §9 requires it: 29,511 of these proofs are one
  model's output in 11 days, and "an AI prover trained on another AI's proofs" is a distinct claim.
- **clean-BASE vs Mathlib-open** — the 5,491 of §1.4 against the 22,540. This is where the
  "does a tight sufficiency guarantee matter" question goes. It was a candidate sixth arm; as a
  stratum it costs nothing and answers the same thing on all five.
- **ambient-reachable vs not** — GAP-M7-007's floor was 0.2650 on corpus_v2 and **cannot be reused
  here**: `caveats.md` §1's subtractive ambient is now measured at 48.4% of Sol and 54.5% of
  `Theorems`, so half the modules have a different `A`. Each arm needs its own zero-parameter
  floor measured, or its pass@32 has no scale.

**One extraction, five assemblies.** `deps_v5` over FLT + mathlib `db584cd6` is the expensive CPU
pass (§ the build-cost doc) and it is **shared by all five arms** — the variants differ only in
assembly (which targets fit, what the premise universe contains). That is what makes five arms
affordable at all, and it is worth stating because the opposite reading — five extractions —
would price this off the table.

## 5 · Cost, and the two things owed before anything starts

**The throughput pin is owed and cannot be taken today.** node1's card is running
`s37-tuned-pilot` (pid 2217144, 16.4 GB, 4 h in at the time of writing), so
`scmd.model.cli throughput` at the b/c geometries would both contend with a live run and be
measured against one. Arms c/d/e may be ~2× arm a's step time on the arithmetic above; until
that is measured, "five arms" is a plan and not a schedule.

**So the proposal is a SCREEN, not five full pilots** — the shape `[S30]`'s seven-arm and
`[S34]`'s six-arm micro screens already established. Five arms at screen budget, a promotion rule
pre-registered before any of them draws, then one or two promoted to a full run. Five full
100-epoch-equivalent pilots at 1.4–2.8 days each is 8–11 GPU-days and is not what "room for 3–5
variations" should buy when a screen answers the ordering for a fraction of it.

**If only three arms are affordable**, the ladder degrades cleanly and the middle rungs are the
ones to drop, not the ends: **a, c, e** — control, full geometry, full corpus. That keeps the two
decisions that change what gets built (geometry, and A2's order of magnitude) and gives up the
decomposition of `LT` from `LY` and of A1 from A2.

## 6 · What is deliberately not an arm

- **Clean-BASE (§1.4)** — a stratum in all five, not a sixth arm. 5,491 targets beside ~196k
  mathlib rows would be a mathlib arm with a rounding error attached.
- **The subtractive ambient (§1.2 of caveats)** — a *correctness* obligation, not an axis. A proof
  verified in an environment that still has the 30 simp lemmas its file removed is verified in the
  wrong environment. It must be right in every arm; varying it would be varying whether the
  verifier is correct.
- **`K`** — `S38b` already measured proving falling monotonically with the number of `BASE` slots
  and saturating by 32. Re-opening it inside a corpus comparison would confound two literatures.
- **mathlib-free** — a different task, not a variant: no mathlib targets means no COMMON eval set
  and nothing to compare. The per-source stratum answers the monoculture question within the arms.
