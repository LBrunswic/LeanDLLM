# corpus_v5's benchmark arms — five variants, four single-variable steps

**2026-09-11, node1.** A design proposal, not a pre-registration: no `gates.toml` block is written
here and no threshold moves. It exists so that the arms are chosen from measurements rather than
from the two axes' names. Every figure below is `[m]` from the FLT checkout unless marked `[d]`.

**AMENDED 2026-09-11, and §3's ladder is restructured.** The `leandllm-40` session (the
2026-09-07 six-card round) pointed out that this document excluded the one parameter most likely
to dominate it. §6 said `K` was out of scope because `[S38b]` had measured it and re-opening it
would "confound two literatures". That is wrong twice: `[S38b]`/`[S38c]` varied **eval-time** `k`
against a model trained at `K_MAX = 64`, so **training-time `K_MAX` is untested**; and it is a
corpus-ASSEMBLY parameter, which makes it this screen's business rather than a separate
literature. The budget arithmetic settles it — see §3.0. The original ladder is kept in §3.1
because the reasoning about `LT` against `LY` still holds inside the new one.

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

**ANSWERED 2026-09-11: YES, SCREENED — and the screen is diversity, not scope.** The first version
of this section proposed admitting a helper iff it were *citable from outside its own module*.
The maintainer rejected the criterion rather than the answer: *"the cut is not whether a proven
statement is called a Lemma or not, the question is whether they contribute to proof diversity."*
Scope is a property of a name; diversity is a property of a proof, and only one of them is about
what the model learns. Measured before rewriting the rule — 800 Sol files, **17,096 helpers**,
seed 0, ms16k **[m]**:

| | `theorem solution` | local helpers |
|---|---:|---:|
| distinct proof bodies | 800/800 = **1.000** | **0.8971** |
| rows in a duplicate class | 0.000% | 16.045% |
| proof tokens, mean / median | 1019.0 / 324 | 158.8 / 50 |
| ≤ 3 words (degenerate-ish) | 4.375% | 7.698% |
| cited premise-like names, mean / median | 24.86 / 13 | **7.49 / 4** |
| **zero cited premises** | 1.75% | **15.22%** |
| top proof shapes | `classical`, `have`, `obtain` | **`rw`**, `have`, `obtain` |

**They contribute diversity on every reading of the word.** 89.71% have a distinct proof body;
84.78% cite at least one premise at a median of 4; and their tactic profile is *different* from
the solutions' — rw-led against classical-led — so they are not more of the same shape at smaller
size. The duplicate mass is concentrated and nameable: `rfl` ×503, `Iff.rfl` ×70, `by decide` ×45
in an 800-file sample.

**And against the corpus that already exists they are good rather than marginal.** The 2026-09-07
round measured corpus_v2's own `zero_gold ∪ single_atom` class at **31.54% of rows**; FLT's
helpers are **15.22%** zero-cite — half the rate. *Caveat, because this is the kind of comparison
that gets quoted without its instrument:* theirs is the **resolved** dep set, mine is a **lexical**
proxy over proof text. Two instruments, one direction. `[S42]`'s `deps_v5` figure is the real one.

**The rule, now in `[S41]`:** admit a helper iff its resolved dep set is **non-empty** and its
proof survives the existing `drop_degenerate_proofs` screen (decide family + term-rfl closers —
built for corpus_v3 and aimed at exactly the `rfl`/`decide` mass above). Selection is the task, so
a proof that selects nothing is not a training example for it whatever its label. **The arbiter:**
the lexical pre-measurement predicts ~0.78–0.85 admitted; if the resolved figure lands outside
[0.60, 0.95] the phase stops, because a large disagreement means the proxy measured something else.

**A1 gets the same answer from the same data.** 19.46% of helpers and **30.50%** of solutions cite
at least one *local* helper — so helpers really are used as premises inside a file, and admitting
them to the premise universe is describing the dependency structure rather than inventing one.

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

### 3.0 `K_MAX` goes first, because it is worth ten times what the geometry costs

`[S38b]`/`[S38c]`, verified pass@32 on heldout600's complement-502, one card, 64 draws
(`leandllm-40`, 2026-09-07 round):

| | k=\|deps\| (~4) | k=8 | k=16 | k=32 | k=64 | k=0 |
|---|---:|---:|---:|---:|---:|---:|
| pilot-40M @ep88 | 0.131918 | 0.111315 | 0.091345 | 0.058558 | 0.062937 | 0.026631 |
| main-150M @ep67 | — | 0.086334 | — | 0.068296 | 0.062899 | — |

Proving falls **monotonically with the NUMBER of `BASE` slots** (8→16 p = 0.036, 16→32
p = 0.00091) and **saturates by ~32** — and a **3.08× larger model saturates in the same place**
(32→64 p = 0.839). So the wall looks like the `K_MAX = 64 × Lp = 80` encoder geometry rather than
model capacity. Beside it, `[S38]`: deleting distractors nearly doubles proving (0.070459 →
0.139515, McNemar p = 2.1e-07) while emptying `BASE` collapses it (0.021008, p = 2.16e-07) — the
model **does** use `BASE` and **is hurt by how much of it there is**.

**The arithmetic this document should have done.** The encoder is `LT + K·Lp`:

| | `LT` | `K·Lp` | encoder | vs today |
|---|---:|---:|---:|---:|
| today | 128 | 64×80 = 5,120 | 5,248 | — |
| §3.1's proposed arm c | 384 | 5,120 | 5,504 | **+4.9%** |
| the same arm at `K = 32` | 384 | 32×80 = 2,560 | **2,944** | **−43.9%** |

`K` 64 → 32 frees **2,560 encoder tokens — ten times what the `LT` increase costs**. §3.1 below
carefully decomposed a 5% change from a 167% one while holding fixed the parameter worth 44%.

**Honest bounds, which the round states itself**: the saturation rests on two non-significant
comparisons, one checkpoint, one sampler variant, one seed. It is a strong lead, not a settled
result — which is an argument for putting it in a screen, not for acting on it unmeasured.

**And the transfer is not parity — it may be the arm's upside.** The round's curve is EVAL-time:
a model trained at `K_MAX = 64`, shown fewer slots. Arm **b** is TRAINING-time, and a model
trained at 32 may use its 32 slots better than a model trained at 64 uses its first 32. So
`[S38b]`'s numbers are a **lower** bound on what arm b could show, not a prediction of it — and
equally, nothing guarantees the direction transfers at all. Stated here so the arm is not read as
a confirmation exercise. (`leandllm-40`, 2026-09-11.)

**And one row is owed before any `K = 32` arm runs.** `[S42].k_coverage_min_at_arm_k` (added with
this amendment): `k64_coverage` says nothing about whether a gold dep set fits in 32 slots.
mathlib's mean `|deps|` is 2.5955 and K=64 coverage 0.99985, so a high figure is expected — but
expecting is not measuring, and the failure is a silently unsatisfiable sufficiency guarantee.

### 3.0b A checkpoint cannot record how many `BASE` slots it was trained with

Found 2026-09-11 while defining the ladder's geometries, by four tests going red. `Scmd(PILOT)`
and `Scmd(replace(PILOT, k_max=32))` have the same key set, **no tensor whose shape differs**, and
**byte-identical parameter counts (47,215,617)** — even though `out_dim` differs (16,448 against
16,416). `K_MAX` materialises no parameter: the pointer head scores against the encoded slots
(`vinyals2015pointer`), so `K` is a shape of the *input* and never of a weight. This is `[S9]`'s
`k_axis_params = 0` invariant seen from the other side, and it is a property of the architecture
rather than a gap in `tier_key`.

**Two consequences for this ladder, both real.**

- **Arms a and b are indistinguishable by their weights.** `tier_of_checkpoint` cannot tell them
  apart, so attribution must come from the run's own `config_resolved`, never from shape
  inference. For a ladder whose highest-value step is K-only, that is the exact failure mode
  GAP-RUNS-021 records: *"the arm trained for 71 minutes and then could not be scored."*
- **`pilot_k32` is therefore defined and NOT registered as a tier.** Registering it makes it
  collide with `pilot`, and `UNDECIDABLE_FROM_WEIGHTS`'s own rule is that **both** names must then
  be excluded — excluding only the newcomer would leave `pilot` matching uniquely and recover a
  K=32 checkpoint as a K=64 one. So registering a K-only variant would put the **production
  `pilot` tier** on the undecidable list and silently degrade recovery for every pilot checkpoint
  that exists. That price is not worth a benchmark geometry. `pilot_v5` (arms c/d/e) **is**
  registered, because `lt` and `ly` both move and its `pos_enc`/`pos_dec` shapes differ.

The ladder is unaffected in what it measures; what changes is that arm b's geometry lives in its
run config rather than in the tier registry, and its throughput must be priced through a config
rather than `throughput --tier`.

### 3.0c The ladder is PRICED — and K buys either speed or data, at your choice

Measured 2026-09-11 on **ws-rtx5080-top GPU1** (RTX 5080, sm_120, 16.61 GB, torch 2.11.0+cu128) by
`leandllm-40`, from this branch at `2e0c35d`, adopted stack (`--compile-model
--flex-cross-attention`), **micro-16, same card, back to back**. `--advisory`: **none of this is
`[m] node1`, none satisfies `gpu24`, and no gate row may cite it.**

| arm | geometry | encoder | ms/step | peak VRAM |
|---|---|---:|---:|---:|
| **a** control | K=64 LT=128 LY=384 | 5,248 | 156.306 | 10.485958 |
| **b** slots | K=32 LT=128 LY=384 | 2,688 | **94.134** | **6.820732** |
| **c** geometry | K=32 LT=384 LY=1024 | 2,944 | 157.518 | 11.029631 |

**The calibration is better than a clock ratio, and that is worth stating.** node1's pilot at
micro-16 with the adopted stack is 115.806 ms / **10.485** GB (`[S16]`, 2026-08-04). This card's
control is 156.306 ms / **10.485958** GB — the peak VRAM agrees to **0.98 MB**. Two rows agreeing
on memory to a megabyte is far stronger evidence that they are the same configuration than the
clock alone could be, because memory is set by the geometry and the allocator while the clock is
set by the part. Card factor **1.3497×**, this card slower.

**WITHIN-CARD RATIOS ARE THE SOLID PART AND THEY ARE WHAT THE LADDER NEEDS:**

- **arm b is 1.660× faster and takes 0.650× the VRAM.** So the encoder **is** where the pilot's
  step time goes, and §3.0's "K is worth ten times what the geometry costs" **survives its own
  falsification test** — I told the round that if arm b were not meaningfully faster the whole
  argument was undercut, and it is.
- **arm c costs +0.78% time and +5.2% VRAM against the control.** `LY` 384→1024 gives back almost
  exactly what `K` 64→32 saved.

**So the headline is a choice rather than a cost.** `K = 32` buys **either 1.66× speed at the same
data (arm b) or 2.6× the flagship targets at the same cost (arm c)** — 0.245 → 0.638 of
`theorem solution` for +0.78% of step time. Arm c is not the expensive arm; it only looks expensive
beside arm b, and neither is expensive beside today's geometry.

**Node1-equivalent absolutes are `[d]` and carry an assumption the ratios do not.** Dividing by
1.3497 gives ~115.8 / ~69.7 / ~116.7 ms — but that presumes the card's slowdown is
**geometry-independent**, and a 5080 and a 4090 differ in bandwidth and SM count, so a geometry
that shifts the compute/memory balance could carry a different factor. Untested. Quote the ratios;
treat the absolutes as provisional until node1's card measures them.

**The two OOMs are a 16 GB fact, not a `pilot_v5` fact — and arm c fits on node1.** Both the
control and `pilot_v5` failed at micro-32 on a 16.61 GB card; node1's pilot alone peaks at 20.289
GB there. Scaling the measured VRAM ratio: arm c at micro-32 on node1 is **20.289 × 1.05185 =
21.341 GB [d]** against a 25.281 GB card — **3.94 GB of headroom** — and arm b is **13.197 GB
[d]**. So the shipped micro-batch is available to every arm on node1, and the ladder needs no
batch-size concession.

**`epochs_per_day` is deliberately not carried across from that pass.** It depends on the corpus
as well as the step, and the arms' corpora differ by up to 3.6×; under `caveats.md` §10's
token-budget-first framing the planning unit is ms/step × steps, not epochs.

**Conditions, so they cannot be dropped later**: GPU0 on the same board was training at ~85%
throughout — a different die, so no SM contention, but two 5080s share a PSU and an airflow path,
so these are a **lower bound** on the card's clean rate. The ratios are within-set and
same-conditions, which is the property the ladder uses. A repeat of arm c read 157.951 against
157.518 — **0.27% spread**, so the numbers are stable.

### 3.1 The ladder

| arm | `K` | `LT` | `LY` | helpers premises | helpers targets | Sol kept | encoder | examples |
|---|---:|---:|---:|:--:|:--:|---:|---:|---:|
| **a** control (today) | 64 | 128 | 384 | no | no | 0.245 | 5,248 | ~203k |
| **b** slots | **32** | 128 | 384 | no | no | 0.245 | **2,688** | ~203k |
| **c** geometry | 32 | **384** | **1024** | no | no | **0.638** | **2,944** | ~215k |
| **d** helpers as premises | 32 | 384 | 1024 | **yes** | no | 0.638 | 2,944 | ~215k |
| **e** helpers as targets | 32 | 384 | 1024 | yes | **yes** | 0.638 | 2,944 | **~775k** |

| step | one variable | cost **[m], §3.0c** | the question |
|---|---|---|---|
| a → b | `K_MAX` 64 → 32 | **0.602× time, 0.650× VRAM** (−49% encoder) | Does `[S38b]`'s eval-time dose-response survive as a training-time geometry? Now known to be the cheap direction as well as the promising one. |
| b → c | `LT` 128→384 **and** `LY` 384→1024 | 1.673× time against b — but **1.008× against the CONTROL** | Spend the freed budget on targets: 2.6× the flagship population for +0.78% of the control's step time. |
| c → d | helpers enter the premise universe | free in `K` (1.58 slots measured); **6.2× distractor pool** | Better or worse distractors — and at `K = 32` the pool matters more per slot, not less. |
| d → e | helpers become targets | corpus **×3.6** | The regime change. a–d are corpus_v3 + ~19k rows; only **e** is the order of magnitude. |

**`LT` and `LY` now move together, deliberately, and that is a real loss.** §3.2 kept them apart
because the cost ratio between them was 1:34. Once `K` pays for both, the decomposition stops
being worth an arm — but it means arm c cannot say which half bought the gain. If a sixth arm is
ever affordable, `LT`-only at `K = 32` is the one to add.

### 3.2 The original geometry-first ladder, kept because its reasoning still reads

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

### 4.0 The loss column cannot be read across arms, and `design_sha` is why

Read from the source rather than taken on report — `scmd/eval/heldout.py:194`, the in-loop
held-out design hashes:

```
rows · chunks · t_grid · epoch · run_seed · arm · shard · corpus_id
```

**`shard` and `corpus_id` are in it, and every arm of a corpus-variant ladder has a different
`corpus_id` by construction** — that is what makes it a corpus variant. So the arms' in-loop
held-out losses are **different estimands**: different rows, different distractor slates,
different population. The curve is valid for **choosing each arm's own best checkpoint** and for
nothing else across arms.

This is not a hypothetical. The 2026-09-07 round nearly read `ptac50` (on `corpus_v2s`) against
`ctl` (on `corpus_v2`) three days ago; `tools/sweep.py` prints *"arms were scored under DIFFERENT
held-out designs; the ranking is not a comparison"*, and the corrected delta went against
`ptac0`, its same-shard control — the only reason that arm had one. At ladder scale the same trap
would need a same-corpus control **per arm**, which could double the slate.

**This ladder does not pay that, and §4's design is why.** The cross-arm key is verified
**pass@32 on the frozen names**, which is corpus-independent by construction: the same
declarations, the same verifier, whatever corpus produced the model. The loss curve is used only
within an arm. That is a deliberate trade and it is now the load-bearing reason
`tests/fixtures/eval_populations.json` matters — a corpus-independent key is only safe if the
names cannot move under it, and until 2026-09-11 they could.

**`run_seed` is in `design_sha` too**, so two seeds of one arm are also design-crossing: a
multi-seed arm compares **deltas within each seed** against that seed's own control and checks
the signs agree, never pooled levels. `[S37]`'s three-seed rule is that discipline already
written down.

(`every_steps` is **not** in `design_sha` — checked in the same lookup. Cadence changes sampling
density and nothing else, so the ladder uses **one fixed step interval shared across arms** rather
than one-per-epoch, whose rate would differ by up to 3.6× across arms that differ in corpus size.)

Raised by `leandllm-40`, 2026-09-11; verified here against the source.

### 4.1 The eval sets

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

**And the eval populations must be checked against v5's splits BEFORE the freeze**, not after —
against `tests/fixtures/eval_populations.json` (committed by the 2026-09-07 round on 2026-09-11,
all 1,200 names with their shas) rather than against `$data_root`, because until that fixture
existed the populations were a **seeded draw over a rebuildable shard's `splits.json` with no test
and no gate watching the `population_sha`** — the S15 gold-oracle mechanism, unguarded. And the
source shard is **`corpus_v2_ms32k`**, not `corpus_v2`: heldout600 is a seeded draw of 600 at seed
20260823 from a 23,787-name eligible set, not the union of the per-split test sides. The two
shards differ by 413 declarations, so a check against the wrong one compares against a population
that was never drawn from.
`heldout600` is disjoint from corpus_v2's trained rows *by construction* — a name is in it because
it is test-side in at least one split, and a run trains on the three-way intersection — and **that
construction does not carry to a new corpus**. Measured on corpus_v3 by the 2026-09-07 round: **17
of the 600 are train-side in all three of v3's own splits**, so the v3 arm trained on 17 of its own
eval targets. P16 inherits these populations without having constructed them, which is exactly the
shape of the error. `[S43].frozen_eval_population_leak_max = 0` is the row, and it runs before the
freeze because a leak found after an arm has run costs the arm.

**Each arm needs its own BM25 hard-negative cache**, for the same reason and with the same
provenance: the committed cache is corpus_v2's and covers **74.92%** of corpus_v3's targets, and
for the other 25% `retrieval_hard` draws nothing while its **0.65 share redistributes silently**.
corpus_v5 changes the premise universe twice over — a second library, and `[S41]`'s helper rule —
and arms **d** and **e** change it again between themselves, so **the cache is per-arm, not
per-corpus**. `tools/measure/hard_negatives_build.py --shard <name>` took 33 core-minutes for v3
and reached 100.0000%. `[S43].hard_negative_coverage_min = 1.0`.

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

**If only three arms are affordable**: **a, c, e** — control, full geometry, everything.
**Revised again with §3.0c's measurement, and it reverses the previous revision.** When `K` was
believed to be the dominant cost I said `b` was the arm that must survive a cut. It is now
measured that arm **c** costs the control +0.78% in time while keeping 2.6× the targets — so `c`
dominates `b` on everything the ladder is for, and `b`'s value is diagnostic (it isolates *why* c
is affordable) rather than operational. If three arms must carry the phase, they should be the
three that differ in **corpus**, not the two that differ in geometry.

Kept for the record, because the reversal is the point: the previous text read *"**a, b, e** —
`b` is now the one arm that must survive a cut, because it is the cheapest change (−49% encoder),
carries the largest measured lead, and is the only step that stays a single variable."* Every
clause of that was true and the conclusion still went the wrong way, because it ranked arms by
what they cost rather than by what they answer — and the cost it ranked on was an encoder-length
proxy, which §3.0c replaced with a step time that behaves differently.
Revised with §3.0: `b` is now the one arm that must survive a cut, because it is the cheapest
change (−49% encoder), carries the largest measured lead, and is the only step that stays a
single variable. `e` is then an upper bound rather than an isolated result — four variables at
once — and the report must say so rather than attributing its margin to the corpus size.

## 6 · What is deliberately not an arm

- **Clean-BASE (§1.4)** — a stratum in all five, not a sixth arm. 5,491 targets beside ~196k
  mathlib rows would be a mathlib arm with a rounding error attached.
- **The subtractive ambient (§1.2 of caveats)** — a *correctness* obligation, not an axis. A proof
  verified in an environment that still has the 30 simp lemmas its file removed is verified in the
  wrong environment. It must be right in every arm; varying it would be varying whether the
  verifier is correct.
- ~~**`K`**~~ — **WITHDRAWN 2026-09-11, and it was the worst call in this document.** The bullet
  read: *"`S38b` already measured proving falling monotonically with the number of `BASE` slots
  and saturating by 32. Re-opening it inside a corpus comparison would confound two literatures."*
  Both halves fail. `[S38b]`/`[S38c]` varied **eval-time** `k` against a model trained at
  `K_MAX = 64`, so what they measured is not what an arm would change; and `K_MAX` is a
  corpus-assembly parameter, so it is one literature, not two. §3.0 has the arithmetic that should
  have been done here: `K` is worth ten times what the geometry costs, and excluding it while
  decomposing `LT` from `LY` was optimising the cheap axis. It is now step one of the ladder.
  Raised by `leandllm-40` (the 2026-09-07 six-card round), 2026-09-11.
- **mathlib-free** — a different task, not a variant: no mathlib targets means no COMMON eval set
  and nothing to compare. The per-source stratum answers the monoculture question within the arms.
