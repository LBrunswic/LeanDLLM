# P16 caveats — what this phase will otherwise pay for twice

**Amended 2026-09-11 at the refold.** The FLT checkout now exists on node1 and several claims below
were measured rather than inferred. Each amendment is marked **[AMENDED 09-11]** in place; the
original sentence is kept beside it, because what the phase believed before it looked is the record
of why the check was worth running. Full evidence: `doc/corpus-v5-preflight-2026-09-11.md` and
`doc/corpus-v5-buildcost-2026-09-11.md`.

Everything here was established on 2026-09-09 from the repos themselves and from figures already
committed in this project. Where a number is measured it says `[m]` and names its source. Nothing
here is an estimate dressed as a measurement — the two places where a real estimate is unavoidable
say so in bold and prescribe measuring instead (§5, §7).

## 1. FLT's ambient theory is SUBTRACTIVE and PER-MODULE, and nothing in the pipeline models that

An FLT proof file opens like this [m], `P2M/Sol/S_WeierstrassCurve_psiSq_ne_zero_of_nodal.lean`:

```lean
import Theorems.Thm_WeierstrassCurve_Affine_Point_eq_zero_of_prime_smul_eq_zero_of_isNode
import Theorems.Thm_WeierstrassCurve_Affine_Point_smul_some_eq_zero_iff
import P2M.Util
namespace P2MW.S_WeierstrassCurve_psiSq_ne_zero_of_nodal
attribute [-instance] WeierstrassCurve.instIsEllipticBaseChange …   -- 4 instances
attribute [-simp] compl₂EDSAux_neg_two … compl₂EDS_two              -- 30 simp lemmas
```

**[AMENDED 09-11] This is confirmed and it is half the corpus, not a tail.** Measured over the
checkout: `attribute [-...]` at file scope in **14,293 of 29,511 `P2M/Sol` files (48.4%)** and
**16,090 of 29,511 `Theorems` files (54.5%)**; `[-simp]` alone 45.8% / 52.3%, `[-instance]` 43.4% /
48.9%; `Definitions` has none. So the design rule below is load-bearing for ~30,000 examples, and
the GAP-M7-007 corollary sharpens: the 0.2650 ambient floor is a corpus_v2 constant that cannot be
reused here at all, because half of corpus_v5's modules would have a different one.

Our whole ambient model runs the other way. `AMBIENT_V1` is a frozen constant; `ambient_version_of`
computes a version from `premise_prefixes`; `sources.premise_prefix_count` counts prefixes leaking
**into** `A`. Here `A` is narrowed, per module, by name. Consequences:

- **GAP-M7-007's ambient floor is not a constant here.** The 0.2650 zero-parameter floor and the
  97,393-lemma default simp set are the ceiling of what one admissible token reaches; a module that
  removes 30 simp lemmas has a different one. A single `ambient_floor` figure over corpus_v5 is a
  mean over modules with different `A`, which is not the quantity `[S17]`-style rows read.
- **`verify.py`'s admissibility argument is affected in the safe direction** — a narrowed `A` can
  only make fewer things provable-for-free — but the *record* must carry the subtraction or a
  re-verification in a fresh environment is not the environment the proof was written in.
- **Design rule (S41):** the subtraction is part of `prefix_source`, and it is per-module state, not
  per-source. It belongs beside `set_option … in` / `open … in` in S2's `wrapped_decl` handling,
  which already exists for exactly this shape of file-scope context.

## 2. `p2m_open` is custom syntax and `P2M/Util` is a dependency of every proof file

The sample file's `p2m_open "WeierstrassCurve~evalEval_ψ_sq Polynomial"` is a P2M command, not Lean
and not mathlib. **A lexical extraction that does not know it will not parse these files, and a REPL
pass that does not import `P2M.Util` will fail all 29,513 of them.** This is S21c's
`ci.isThm` mathlib-helper assumption arriving again — *all 175 batteries dumps failed inside a green
summary* — so the S41 gate must assert a nonzero per-source dump success rate, not a global one.

## 3. `P2M/Sol/` is TARGET + sufficient BASE, already separated — this is the phase's best asset

Each of the 29,513 `P2M/Sol/S_<name>.lean` files is one `theorem solution … := by …` preceded by
`import Theorems.Thm_*` lines naming exactly the premises it consumes, with a machine-checked
sufficiency guarantee (Anthropic report: three standard axioms, no `sorry`). That is C1's input
format, produced by someone else, at 29,513 instances.

**[AMENDED 09-11] THE PARAGRAPH ABOVE IS TRUE OF 5,491 FILES AND FALSE OF THE OTHER 24,020**, and
this is the most consequential correction the pre-flight made. Measured over all 29,511 Sol files:

| | has >=1 `Theorems.Thm_*` import | no `Thm_` import |
|---|---:|---:|
| **imports `Mathlib`** | 15,790 | 6,750 |
| **no `Mathlib` import** | **5,491** | 1,480 |

**22,540 (76.4%) `import Mathlib`** and admit the entire ambient theory in one line, so their
imports bound nothing; **8,230 (27.9%)** cite no `Thm_` premise at all. Only the 5,491 are the
object §3 describes. Where `Thm_` imports exist: mean **3.616**, median 2, max 86 — comparable to
S3's mean `|deps|` of 2.5955 over mathlib.

**What survives is the rule, and it was already the right one.** "The dep resolver runs anyway and
the disagreement is the measurement" is unaffected. What changes is the CONTROL POPULATION, and
`[S42]` now carries two rows instead of one — 5,491 for the strong form, 21,281 for the
FLT-internal subset form. A single global agreement fraction over 29,511 is refused.

**And the axiom guarantee is not per-target.** `#print axioms` appears in only **1,752 Sol files
(5.9%)**. The global guarantee is `FinalCheck.lean`, which pins it with `#guard_msgs`:
`'fermat_last_theorem' depends on axioms: [propext, Classical.choice, Quot.sound]`. So "three
standard axioms, no omitted proofs" is a property of the final theorem's transitive closure,
checked by the default target — not an attestation on 29,511 files. A per-target axiom claim has to
be produced, not read off. (`sorry` **is** 0 across all 60,473 files, lexically.)

**Rule:** the dep resolver runs anyway, and where it disagrees with the imports the disagreement is
the measurement. Do not shortcut to "imports are `BASE`" — S3's whole `deps_v3` pass exists because
source-level dependency ≠ elaborator-confirmed dependency (84.4% confirmed), and a free ground truth
for 29,513 targets is worth more as a **control on the resolver** than as a saved CPU-hour.

File-size distribution over the 29,513 [m]: median 15,293 B, mean 29,895 B, max 1,649,185 B.

## 4. The helper lemmas are LOCAL, and the premise universe question is open

≈533,000 helper lemmas live inside the proof files, under generated namespaces (`M3dS11`,
`P2MW.S_…`) and often `private`. S2's rule stands — *private declarations are legitimate TARGETs and
never premises* — but here the population is 2.8× the size of the whole mathlib premise universe
(100,853), so applying the rule silently discards most of the repo's declarations, and NOT applying
it inflates the distractor universe with names no other file can cite. **Decide it in `[S41]` as a
pre-registered rule with an arbiter, before counting.** This is the `lp_ladder` shape.

Randomised slot names (S8b) make the generated-name question moot on the model's side; it is a
premise-universe and distractor-tier question, not a naming one.

## 5. THE BUILD COST IS THE ONE REAL UNKNOWN — MEASURE IT ON A SUBSET, DO NOT PRICE IT

`lake exe cache get` serves **mathlib's** oleans. It does not serve FLT's. 60,475 modules with
`maxHeartbeats 4000000` (40× the default) and `synthInstance.maxHeartbeats 400000` must be built
locally, from scratch, on 24 cores.

**[AMENDED 09-11] IT DOES NOT SERVE MATHLIB'S EITHER, AND THE REASON IS INSIDE FLT.**
`flt/lean-toolchain` pins `v4.33.1`; the mathlib it pins, `db584cd6`, is a **v4.33.0** mathlib.
Oleans are version-locked, so `cache get` refuses — 10 oleans in the package after a successful
run, all the cache tool's own. **mathlib's 8,311 modules build from source before one FLT module
can be built**, and that cost is upstream of every figure this section asks for. The fork was
recorded rather than assumed: take FLT's declared v4.33.1 and build mathlib (a checkout,
`[S19.thresholds]`'s rule applied literally), or pin the workspace to v4.33.0 and use the cache (a
port, which objective's fork 1 refused). The faithful branch was taken **and then cost 1,847 s**,
so the alternative never needed considering. The same pin oddity recurs one layer along: the REPL
repo has no v4.33.1 commit either, so the v4.33.1 REPL is `bbeedf3` with a one-line toolchain bump.
**v4.33.1 is an outlier held only by FLT's own `lean-toolchain` file**; every dependency in the
ecosystem is at v4.33.0. Revisit only if FLT source starts failing under v4.33.1 — 10,161 modules
have built with zero errors so far.

`caveats.md` §11 of P10 is the governing rule and it cuts both ways: *"before pricing a pass, read
the SUMMARY of the last time it ran; the number is committed precisely so nobody re-estimates it
from fear."* **There is no SUMMARY for this one.** So the rule's other half applies — the S16
pre-flight lesson, *run a short REAL run before a long one*:

> **S41 entry criterion: build one `lean_lib` target (start with `Definitions`, 1,450 files) and
> record wall-clock, peak RSS and worker count in the report BEFORE committing to the full build.**
> Extrapolate by bytes, then state the extrapolation as `[d]` with its derivation.

**[AMENDED 09-11] RUN, and the extrapolation method needed a second point.** mathlib at v4.33.1
**1,847 s**; `Definitions` **1,691 s**, 1,575 targets, 0 errors; peak `free`-used **41 GB of 93**,
37 workers, `nproc` 32. One point cannot separate the per-file cost (loading a mathlib-sized import
closure) from the per-byte cost (elaborating the content), and how much that matters depends on the
target:

| target | files | bytes | mean B/file | `import Mathlib` | by files (x20.35) | by bytes | spread |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Definitions` **[m]** | 1,450 | 12,773,212 | 8,809 | 71.7% | — | — | — |
| `Theorems` | 29,511 | 275,562,739 | 9,338 | 65.8% | 9.56 h | 10.13 h | 1.06x |
| `P2M` | 29,513 | 882,277,989 | 29,895 | 76.4% (Sol) | 9.56 h | 32.42 h | **3.39x** |

For `Theorems` the two estimators agree to 6% because its files are nearly `Definitions`' size and
open Mathlib at nearly the same rate — ~10 h either way. For `P2M` they disagree 3.4x, which is not
an error bar: it is the statement that the answer rests on a coefficient one point cannot measure.
So `Theorems` is built first (it must be built anyway) and its wall-clock is the second point;
`P2M` does not start until `t_file = a + b*bytes` is fitted on both. **`Theorems` started
2026-09-11T11:34:34Z.** The full build lands between ~21 h and ~44 h — a known multi-day-or-less,
entered deliberately, which is what the paragraph below asks for.

If the full build turns out to be multi-day, that is a schedule fact, not a blocker — it is CPU on a
box whose GPU is busy with P11 — but it must be a *known* multi-day, entered deliberately.

## 6. Scale extraction by BYTES, not by files, and expect the two known M1 failures again

`deps_v3/SUMMARY.json` records `wall_s = 5954.7` for 8,169 mathlib files at 16 workers — 99 minutes
[m]. FLT is ≥10.75× by bytes and ≈7.4× by files, and its files are denser (29.9 KB mean in `P2M`
against mathlib's 11.6 KB). **Use the byte ratio**: ≈18 h at 16 workers is the honest first-order
figure [d], and §5's measurement supersedes it.

Two S21 failures recur at that multiplier and should be assumed present rather than hoped absent:

- **The guillemet lexer hang** — 13 CPU-hours to find, 2-character repro, GAP-M1-007 filed for the
  char-literal desync behind it. Machine-generated Lean with heavy unicode is *more* likely to hit
  it, not less.
- **The CoreM floor** (74 files at mathlib scale, bounded). Bounded there; unmeasured here.

And S15's memory rule applies with a sharpened edge: **a verification worker retains every header
environment it elaborates.** 16 killed a worker at `anon-rss 8.3 GB` on mathlib headers; FLT headers
carry `import Mathlib`-scale closures plus P2M. **8 workers, and it is also 2× faster** (30.789
checks/s at 10 GB against 15.5–23.7/s at ~80 GB). Corpus extraction may use 16 — oleans are mmapped
and shared, marginal Pss 0.87 GB — verification may not.

## 6b. Disk is a non-issue and the worry is hereby closed

`/data` is 55 T with **47 T available** [m] 2026-09-09, against a current `$data_root` of ~1.05 T
(`runs` 640 G, `lean` 395 G). A second library root, FLT's source and FLT's oleans do not approach
it. Do not spend a planning cycle on it. **[AMENDED 09-11]** The checkout is **3.4 GB** with its
`.lake/packages`, against 47 T. Closed.

## 7. Both repos postdate every temporal cut we have, so the splits do not mean what they say

corpus_v3's temporal cut is **GLOBAL at 2026-03-24**. `anthropics/fermats-last-theorem` was created
**2026-09-04**; `openai/NavierStokesAndEuler` **2026-09-08** [m], GitHub API. Under the existing
rule 100% of FLT is test-side, which makes the `temporal` split degenerate rather than informative.

`[S43]` must re-pre-register the cut, and it is a genuine specification question with no default:
a per-source cut measures "can it prove what came after *its own* library moved", a global cut
measures "can it prove what came after mathlib moved", and they answer different questions once one
source is 10.75× the other. **Decide by rule before measuring** (`[S8b]`'s `lp_ladder` discipline).

`file` and `novel_premises` are unaffected in definition — but see §8.

## 8. corpus_v5 contains mathlib TWICE, at two revisions, and that is a dedup problem we have not had

v5 extracts mathlib at `db584cd6`; v2/v3 extracted mathlib at `fabf563a`. Most declarations are
identical, some are renamed, some are gone. Three specific hazards:

- **The 408-file holdout is defined by `seed0_split` over a sorted file enumeration.** A different
  mathlib revision is a different file list, so *membership changes* — the same mechanism as S4's
  `glob` vs `rglob` finding, where 34 of 408 holdout files differed from a pure ordering change.
  The committed sha `76acfc79` will not reproduce and **must not be forced to**; S43 records a new
  one with its provenance and keeps the old row.
- **Cross-source dedup becomes cross-*revision* dedup.** `near_dup` (0.002648 v2, 0.002657 v3) was
  measured across *different* libraries. mathlib-against-mathlib-two-revisions is near-duplicate by
  construction, and a Jaccard threshold tuned on the former will behave differently on the latter.
- **FLT itself adapts pieces from the Imperial College FLT project and flt-regular** (Anthropic's
  own statement). Neither is in our cohort, so this is not a leak today — but it is the reason the
  dedup pass must be run against the *content*, not against the source list.

## 9. 29,513 of these proofs are one model's output, and that must be declared, not slipped in

corpus_v2 and corpus_v3 are human-written mathematics. corpus_v5 is ≥10.75× machine-generated Lean
from a single generator, produced in 11 days by one system under one harness. Two consequences:

- **Methodologically**, "an AI prover trained on another AI's proofs" is a distinct claim from "an
  AI prover trained on mathlib", and it belongs in the report's first paragraph and in `whitepaper.md`
  §7, not in an appendix. It is also the honest reading of any improvement the v5 pilot shows.
- **Practically**, style monoculture is a real risk the repeated-data regime never had. The
  `opaque_names` default (S8b) helps; the tactic distribution does not — one generator has one
  tactic habit, and §6's masking is over tactics.

**Do not resolve this by trimming the corpus.** Report the mixture, and report per-source pass@32 in
`[S44]` so the two populations are separable after the fact.

## 10. The P4/P5 recipe was fitted to a regime this phase leaves

`epochs_per_day`, the 100-epoch schedule, the LR/warmup/EMA choices and R_D\* ≈ 513 are all
data-constrained-regime artifacts. At ≈267M raw tokens [d] (≥1.02 GB ÷ 3.8206 chars/token, ms16k
measured), pilot-40M's Chinchilla-optimal budget is passed inside one epoch.

**`[S44]` must re-pre-register the schedule as token-budget-first, not epoch-first**, and the
`epochs_per_day` rows re-pin in the same commit as the freeze — `[S16]`'s and `[S17]`'s lesson, and
the reason WR-53 existed. Also note the `warmup = 2000` / `β2 = 0.95` inconsistency (`ma2021warmup`:
`2/(1−β2)` gives 40 at 0.95, 2,000 at 0.999) is *still* undecided and a single-epoch regime is where
warmup actually bites.

## 11. `AMBIENT_VERSION` still can never flip

P10 caveat §12 governs unchanged: `AMBIENT_V1` is constructed from the constant, its digest
`0d7206a64be4000c` is frozen by test and baked into S15's oracle and both R4 arms. **Version 3 is
computed at the call site** (`ambient_version_of`), the constant and `schemas_golden.json` are
untouched, and the v5 world is an **opt-in host file** — `config/hosts/node1-v5.toml` via
`--host`/`SCMD_HOST` — exactly as `node1-v3.toml` is. `node1.toml` stays byte-identical.

## 12. NS/Euler is deferred and the reason is the pin, not the content

`openai/NavierStokesAndEuler` is v4.34.0-rc2 / mathlib `85e3a25e`; FLT is v4.33.1 / `db584cd6`. One
workspace cannot hold both as-committed. At 32.4 MB (0.34× mathlib) it does not move the regime, so
it is a cohort-B candidate for a later phase — recorded here so that "why is the Navier–Stokes repo
not in v5" has an answer that is a decision rather than an omission. Its 1,839 `Euler/` files are
the larger half of it, and `ComparatorChallenges/` (2 files) is challenge scaffolding, not corpus.
