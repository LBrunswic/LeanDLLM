# corpus v5e ancestor study (E1–E4), 2026-10-04

**Four results, each tied to a decision the v5e view and the first pilot need.** Figures marked [m]
are measured and reproducible from the evidence directory `doc/v5e-ancestor-study-2026-10-04/`.
Figures marked [d] are derived from those. Everything here is Mathlib-only.

1. **The context must be selected, and selected without centring it on the target.** [m]
   - **The type cone is small:** 24 rows and 308 term tokens at the median.
   - **Premises and instances explode.** Relating premises reach the 2,000-row cap in 96% of
     contexts at depth 2. Instances reach it in 43% at depth 2 and in 99% at closure.
   - **Equations and constructors grow the cone, but separately never to the cap.** Equations
     multiply it by 1.9 at the median, and constructors by 12, or 8.4 without the auto-parameter
     artifact [d]. Together they reach the cap in 1 context in 20,000.
   - **Target-first budgets leak.** With popularity-matched distractors, every budget that starts
     from the target fails the 0.55 tell bound: within-example AUC 0.869, 0.737 and 0.596 at 16, 32
     and 64 rows.
   - **One variant passes both checks.** Of the 40 policy × draw cells tested, only a symmetric
     context passes both the tell bound and the coverage rule: up to 64 depth-1 rows, dealt
     round-robin over the target and every BASE row alike, with popularity-matched distractors.
     64 is a cap: the median context is 38 rows. Its AUC is 0.522 and its
     coverage 0.967 (print) and 0.919 (term). The cell was chosen after measuring, at a budget
     outside the pre-registered set (see Limits).
2. **Identity without names needs reverse instances.** [m]
   - **Skeletons separate little:** 20.4% of statement references are unique by type skeleton
     alone, and 22.0% after refinement by type slots.
   - **Constructors and projections lift it to 77.3%, and reverse instances to 98.3%.**
   - **No forward relation separates the operation mirrors** (`Add`/`Mul`, `Zero`/`One`):
     constructors, projections and equations all fail. Reverse instances separate them, and no
     affordable context can show those. That is the case for a named core (D7).
   - **Reverse premises and bodies were not tested** without instances.
3. **Most rows need definitional content they show.** [m]
   - **About 61% of proofs need a body.** In the uniform stratum, 60.6% (57.2–64.0) of proofs need
     the body of a definition that the statement or a premise's statement shows, beyond what the
     statement needs.
   - **About 67% of rows need one at either level.** 18.9% of statements need a body just to be
     well typed. Counting both levels, 67.1% (63.8–70.3) of rows need some shown body.
   - **The syntactic `unfolds` record sees almost none of it:** at most 4.8% of the proofs with
     needs in any stratum.
   - **Lean gives equation lemmas to 31,091 of the 31,096 definitions the database's rows
     reference.** These are all 254,161 rows, not E4's sample. The release lists 31,097 such
     definitions; the one not asked is the opaque constant `Lean.opaqueId`. The 5 without lemmas
     are empty-match definitions. The new `eqns` stage generates the lemmas.
   - **So an opaque-by-default policy (G7) would invalidate about two thirds of rows.** D4 is a way
     a view can carry what those proofs use, and the definitional bucket (D5) has to be the
     kernel's record, row by row.
4. **Sufficiency survives its auxiliaries.** Every premise was swapped for an axiom everywhere,
   including inside the theorem's own abstracted proofs and matchers (A-10). Under that check, 0 of
   1,997 rows are refused, and no verdict differs from the database's term-only check. 540 of the
   rows have a non-empty auxiliary closure; the others re-check the target alone. The Wilson upper
   bound on the refusal rate is 0.19% over all 1,997 rows, and 0.48% over the uniform stratum
   alone (two of the three strata are targeted). [m]

| experiment | database | population | where | evidence |
|---|---|---|---|---|
| E1 relational cone | v5d-mathlibonly release `258bae4d…` (premise rule v2, `MANIFEST.json`) | 20,000 served statements, seed 20261004 | node1, 6 GB cap | `e1/` |
| E2 identity by relations | the same | all 749,141 constants; 41,683 referenced by statements (3,657,410 references) | node1, 6 GB cap | `e2/` |
| E3 / E3b cutoff policies | the same | 20,000 examples, seed 20261004 | node1, 6 GB cap | `e3/` |
| E4 opaque check | v5e-mathlibonly 4A, database stage `database-7a37d075…`, database_id `b0e240dc…` (rule v3) | 1,997 rows: three pre-registered strata of 600 + 600 + 800 draws, 3 rows drawn twice | ws-rtx5080-third | `e4/` |
| eqns measurement | the 31,096 definitions that the 4A database's 254,161 rows reference (role `definition`) | — | ws-rtx5080-third, against the v5d-ml FLT workspace at v4.33.1 (the workspace the v5e-ml database was built from) | `eqns/` |

## E1 — the relational cone

A statement's context grows by relation, from its own type references (T). The other relations are:
- I: instances whose type mentions a shown constant; `I_rel2` keeps those relating two or more;
- E: equation lemmas (`E_eq`, the realized ones; `E_eqbody`, with a body proxy);
- C: constructors and projections;
- P_rel2: theorems whose type mentions at least two of the target's type references. It is one step
  only, entering at depth 2, and is not expanded further.

Rows and term-view tokens, `[median, p90, p99, max]`, cap 2,000 rows [m]:

| relations | rows | term tokens | contexts at the cap |
|---|---|---|---|
| T | 24 / 70 / 144 / 304 | 308 / 1,277 / 3,642 / 9,248 | 0 |
| T + E_eq | 45 / 184 / 379 / 818 | 692 / 4,970 / 14,189 / 58,547 | 0 |
| T + C | 283 / 841 / 1,123 / 1,431 | 5,725 / 22,573 / 34,233 / 59,573 | 0 |
| T + C, auto-params filtered | 201 / 740 / 1,019 / 1,326 | 5,247 / 22,143 / 33,806 / 59,131 | 0 |
| T + E_eq + C | 399 / 1,070 / 1,512 / 2,000 | 8,980 / 31,185 / 54,086 / 87,987 | 0.00005 |
| T + I_rel2 | 1,617 at depth 2, then capped | — | 0.43 at depth 2, 0.99 at closure |
| T + P_rel2 | capped at depth 2 | — | 0.96 at depth 2 |

- **The type cone fits.** It closes by depth 2–5, and its p90 is 70 rows.
- **The hubs are notation, not content.** They are `DFunLike.coe`, `OfNat.ofNat`, `Membership.mem`
  and the instance chains of the algebra hierarchy.
- **Growth factors** [d]:
  - Equations multiply the row count by 1.9 at the median and 2.6 at p90.
  - Constructors multiply it by 11.8 at the median. About a third of that comes through an
    artifact: auto-parameter constants that reach `Lean.Syntax`, in 83% of T + C contexts. They
    account for 82 of the 259 rows constructors add at the median. With them filtered out, the
    factor is 8.4.
- **I and P cannot be shown wholesale.** At the first relational step, a median statement relates to
  1,586 instances and 56,851 premises.
- **A minority of shown definitions have realized equations.** In the type cone, 32,614 of 88,966
  (statement, definition) pairs show a definition with REALIZED equations: 37% [d]. By distinct
  definition it is 4,424 of 10,472. The eqns measurement below finds lemmas for nearly all the rows'
  definitions.

## E2 — identity by relations, without names

Colour refinement runs over all 749,141 constants. It starts from M3's type skeleton (k = 0).
Each round hashes a constant's colour together with:
- its type slots;
- one tagged multiset of neighbour colours for every relation class of the variant.

Every relation of the variant enters every round. The column is the share of statement references
whose constant is UNIQUE among the 41,683 statement-referenced constants, at k = 4 [m]:

| variant | refs unique | `Real`/`Complex`, `Nat`/`Int` | `Add`/`Mul`, `Zero`/`One` |
|---|---|---|---|
| V0: type slots only | 0.2205 (k = 0: 0.2036) | merged | merged |
| Vcp: V0 + constructors, projections | 0.7726 | separated (k ≥ 1) | merged |
| Vfwd: Vcp + equations | 0.8303 | separated | merged |
| V1: Vcp + reverse instances | 0.9833 | separated | separated (k ≥ 1) |
| V2eq: V1 + equations + reverse premises | 0.9997 | separated | separated |

- **The baseline is M3.** At k = 0 its published figure stands: 79.6% of references collapse by type
  alone.
- **Reverse instances take unique references from 77% to 98%.** Constructors and projections
  add 55 points before them. No variant with type slots plus instances alone was run, so this split
  depends on the order in which relations were added.
- **What V1 still merges are same-shaped definitions and auto-parameters.** Its largest classes,
  in order:
  - `Real.log`, `exp`, `cos`, `sin`, `sinh`, `cosh` and their kin: 34 constants, 3,073 references;
  - 1,752 auto-parameter definitions (`*._auto_N`), one reference each;
  - `closure`, `interior`, `frontier` and their kin: 8 constants, 1,486 references;
  - `Real.pi`, `goldenRatio` and their kin: 4 constants, 1,482 references.

  Equations alone separate `exp`/`log` from k = 1 and `sin`/`cos` from k = 3 (Vfwd). Under V0 the
  largest class is the instance projections: 411 constants (`PartialOrder.toPreorder`,
  `CommSemiring.toSemiring`, …) with 882,037 references.
- **Within one example, identity is no bottleneck** where it was measured. That was a
  2,000-example subsample at k = 3, under 10 of E3's 14 policies. There, W is 95.6–99.9% unique
  among the example's own nodes. It was not measured for E3b's policies, and so not for the
  proposed one.

## E3 — cutoff policies, and E3b — tell-free variants

A context is computed from {target} ∪ BASE only and never sees the proof. W, the gold write-set,
is used only to build BASE and to score. BASE is W plus distractors matched on role and length. The
policies:
- P0: none;
- P1: depth 1;
- P2, P3: deeper closures;
- P4: P3 plus constructors and projections, with auto-parameters filtered, capped at 8 or 4 per
  inductive;
- P5@K, P6@K: the first K rows of P3, then an instance or premise fill.

E3b adds two symmetric budgets:
- SYM@c: c depth-1 rows per row of {target} ∪ BASE, most specific first;
- SYM-total@C: a total of C, dealt round-robin over {target} ∪ BASE in a seeded order.

It also adds three distractor draws, besides E3's uniform one (U):
- F: popularity-matched, each constant drawn in proportion to how often it is gold;
- H_top: the BM25 best match to the target, within the role and length stratum;
- H_match: the BM25 score nearest that of the paired gold row.

**The rule** (pre-registered in the plan): pick the smallest c_max in {16, 32, 48} that keeps every
non-instance, non-projection depth-1 row of the target (D1) for at least 95% of print-family and 85%
of term-family examples [m]:

| D1 order | print @16 / 32 / 48 | term @16 / 32 / 48 | answer |
|---|---|---|---|
| the target's D1 first | .976 / .9999 / 1 | .903 / .9997 / 1 | c_max = 16 |
| plain breadth-first | .641 / .905 / .971 | .480 / .803 / .924 | c_max = 48 |

**The leak.** It is measured as the folded within-example AUC of gold against distractor. The probe
is a cross-fitted logistic regression on five features: relations shown, whether the row shows
equations, term length, hybrid length and role. The bound is the [S43e]-style tell bound, ≤ 0.55 [m]:

| policy | U | F | H_top | H_match | target D1 coverage, print / term (F) |
|---|---|---|---|---|---|
| P0 | .649 | .586 | .656 | .648 | 0 / 0 |
| P5@16, the rule's answer | .881 | .869 | .639 | .580 | .976 / .903 |
| P5@32 | .741 | .737 | .666 | .578 | 1 / 1 |
| P5@64 | .567 | .596 | .672 | .594 | 1 / 1 |
| SYM@2 | .544 | .598 | .603 | .511 | .128 / .064 |
| SYM-total@32 | .559 | .626 | .652 | .594 | .677 / .567 |
| **SYM-total@64** | .601 | **.522** | .654 | .612 | **.967 / .919** |
| length and role only | .567 | .501 | .626 | .587 | — |

**Why target-first leaks.** A context built around the target shows the target's neighbourhood, and
gold rows share it: a median of 3–4 relations shown for gold against 1–2 for distractors.

**What the draw does.**
- **Within a policy, the draw moves the AUC by 0.07–0.30.** Within a draw, the policy moves it by up
  to 0.35.
- **Only F has a clean baseline:** length and role alone give 0.501.
- **Gold popularity is a tell of its own** (within-example AUC):

| draw | U | F | H_top | H_match |
|---|---|---|---|---|
| popularity AUC | 0.745 | 0.494 | 0.734 | 0.729 |

  Pooled, U gives 0.777, H_top 0.767 and H_match 0.756. So the retrieval-hard draws are not yet
  tell-free.

**SYM-total@64 under F** is the only cell that passes both the bound and the rule.
- **Its size:** 51 / 78 total rows (median / p90), of which the context is 38 / 64. 29% of examples
  exceed 64 total rows.
- **Its tokens:** 1,177 / 3,011 hybrid tokens.
- **Its dangling indices:** a median of 22 in the hybrid view, 53 in the term view.

**The controls hold.**
- Permuting labels within examples gives an AUC of 0.496–0.502.
- Contexts stay byte-identical with BASE shuffled: 0 mismatches in 28,000 checks (E3) and 80,000
  (E3b).

## E4 — which definition bodies the kernel needs

`scmd-probe opaque` (scmd-bench `b366beb`, outside every stage key) checks each row's target and its
auxiliary closure in kernel environments where chosen constants are axioms of the same type:
- `suff`: every premise swapped, closure included (A-10);
- `statement`: the target's TYPE alone, with every candidate swapped;
- `opaque`: the proof, with every candidate the statement does not need swapped.

The candidates are the definitions the row SHOWS, i.e. those its statement or a premise's statement
references. They exclude instances, projections, matchers, auxiliary recursors, internal constants
and the premises themselves. Where a check is refused, ddmin finds a 1-minimal set of bodies to keep
(`needs_body`).

The variants keep transparent:
- `all`: none;
- `noabbrev`: kernel `abbrev`s;
- `nocore`: the core package;
- `neither`: both.

The shares carry Wilson 95% intervals [m]:

| stratum (n) | statement needs a body | proof needs one: all | noabbrev | nocore | neither | either level | proof needs ⊆ `unfolds` |
|---|---|---|---|---|---|---|---|
| uniform (800) | 18.9% [16.3, 21.7] | 60.6% [57.2, 64.0] | 56.1% | 51.3% | 47.1% [43.7, 50.6] | 67.1% [63.8, 70.3] | 0.0% [0, 0.8] |
| definitional: `rfl`/`decide` proofs (600) | 21.3% | 73.5% [69.8, 76.9] | 69.5% | 71.8% | 67.8% | 78.5% | 0.0% [0, 0.9] |
| equation users: `unfolds` ≠ ∅ (600) | 25.3% | 68.8% [65.0, 72.4] | 63.0% | 55.0% | 49.0% | 75.0% | 4.8% [3.2, 7.4] |

**Which bodies, in the uniform stratum.**
- **The statement's needs.** These are definitions an instance argument sees through. Many are type
  synonyms: `FunLike` (27 rows), `Set.Elem` (13), `Ideal` (12). Others are functor-valued
  definitions such as `CategoryTheory.Functor.comp` (12).
- **The proof's needs are spread wide.** The five commonest are `Ne` (56), `Function.comp` (39),
  `Set` (32), `Not` (32) and `FunLike` (17). They appear in 29% of the rows with needs, and 7% need
  only those five [d].
- **Automation's reflection definitions recur.** `omega`'s certificates unfold
  `Int.Internal.Linear.*`, in 15 uniform rows. `grind`'s unfold `Lean.Grind.CommRing.*`, in 3
  uniform rows (27 rows overall, mostly equation users).
- **Neither variant clears the problem.** A core definition is among the needs in 35% of the rows
  that have any, and an abbrev in 29%.

**Why `unfolds` misses them.** A proof by `rfl`, by `decide`, or by `simp` with a lemma it applies
definitionally leaves no equation lemma in its term. On scmd-bench's mini fixture, `simp [isZero]`
elaborates to `of_eq_true (eq_self false)`. The kernel unfolds `isZero` to close it (scmd-bench
`tests/lean/test_opaque_probe.py`, outside this evidence).

**Equations are available.** `scmd-probe eqns` (scmd-bench `f9ec1bd`) asked Lean for the equation
lemmas of the 31,096 definitions the rows reference [m]:
- **31,091 got lemmas.** 10,001 already had them and 21,090 generated them: 21,471 lemmas, at a
  median of 3 ms per generated definition (p95 10 ms). That took 11.2 s in all on 12 threads, peak
  7.1 GiB.
- **5 empty-match definitions get none:** `Fin2.elim0`, `List.Pi.nil`, `Multiset.Pi.empty`,
  `PEmpty.elim` and `Vector3.nil`.
- **99 of E4's 4,002 candidate definitions were outside this input.** They are 58 `Lean.*`, 29
  `Int.*` and 11 `Nat.*` reflection definitions, plus `rfl` (which the database gives role
  `premise`). All appear only in premises' statements.
  97 of them are needed somewhere, 803 times across 69 rows (21 uniform).
- **The `eqns` stage as first built (scmd-bench `v5e/lean-batch` `d03d7db`, outside this evidence)
  misses the same definitions.** It asks for the targets' own definitions and every boundary
  definition that a target constant's type or value mentions directly. A reflection definition
  appears only in a premise's statement: in the release, 98 of the 99 are in no row's references.
  So that set misses them. The stage is being extended to the definitions that the mentioned
  constants' statements mention, one step further.

**Run accounting.**
- **Completion.** All 1,997 rows checked at baseline, and none was refused at `suff`.
- **Incomplete searches.** 155 rows had a ddmin search end at its test budget (96) or at the row's
  time budget (300 s, 6 rows): 150 proof searches and 11 statement searches. Their `needs_body` is
  an upper bound, and it feeds the "which bodies" counts above.
- **Soft time budget.** The budget is asked only between checks, so the 6 rows ran 327–725 s.
- **Timeouts.** Two rows had a check run out of heartbeats, counted as unknown:
  - `ContinuousLinearMap.norm_holderL_le`, in every variant;
  - `WeierstrassCurve.Affine.addPolynomial_eq`, in `noabbrev`.
- **Cost.** Wall time was 742 s on 12 threads; peak RSS 36.1 GiB.
- **Discarded runs.** Three earlier runs were discarded for probe defects that the probe's tests now
  pin. Their records are in `e4/discarded/`: run 1's rows, summary and log, and runs 2 and 3's logs
  with their start, finish and probe-commit stamps.
  - **Run 1:** a heartbeat limit read as absolute against a thread-cumulative counter timed out 368
    rows at baseline.
  - **Runs 2 and 3 were stopped by hand.** The operator saw single rows hold their threads for many
    minutes: 5 rows in run 2 and 3 rows in run 3, past the 300 s row budget. That observation is the
    operator's, not recorded by the probe.
  - **Run 2's record.** Its driver exited 143 (SIGTERM, the stop) after 1,687 of 1,997 rows, and its
    probe process ended by SIGKILL at the same moment. The log records only the signal, so it cannot
    say whether that was the stop or the 48 GB memory cap.
  - **Run 3's record.** It ended by SIGTERM after 1,995 rows.

## What this changes (proposals for the maintainer)

| decision | proposal | grounds | status |
|---|---|---|---|
| cutoff_v1 (plan: target-first, c_max from the rule) | **SYM-total@64**: the target is one more row; up to 64 depth-1 rows dealt round-robin over {target} ∪ BASE (median context: 38 rows) | the only one of 40 cells passing the 0.55 bound and the coverage rule (E3b) | needs the maintainer's word. The rule alone picks target-first c_max 16, which leaks at 0.869 under F. SYM-total@64 is a post-hoc pick outside the rule's set; the [S43e] tell gate re-measures it on the built view |
| distractor draw (Q6) | **F**: popularity-matched within role and length strata; a retrieval-hard tier is reported, not gated, until it is popularity-weighted | only F gives a clean baseline (0.501); the H draws keep a popularity tell (≈0.73) | default adoptable; the H tier needs one more measurement |
| D4: equations on every shown definition | **adopt**; the `eqns` stage generates lemmas for the target theory's definitions | 61% of proofs need a shown body beyond the statement's, and the kernel needs it for 67% of rows at either level; Lean gives lemmas to 31,091 of 31,096 | built in the Phase B builder; its first Phase B database is being built. E4 measures what the kernel needs, not what a model must be shown: the pilot answers that |
| G7: the opaque policy | **shown definitions stay transparent**. The sufficiency record adds, per row, the bodies its statement and its proof need (`OPAQUE.jsonl`, 4C, by `scmd-probe opaque`) | opaque-by-default would invalidate 67% of rows; `unfolds` cannot stand in for the record | needs the maintainer's word (G7) |
| D5: a `definitional` bucket | **the kernel's record**: a row whose proof needs a shown body; ≈61% of rows, or 47% with core definitions and abbrevs ambient | E4 | follows G7 |
| D7: a named core | **keep the three pilot arms** | no forward relation separates the operation mirrors, and reverse instances, which do, cannot be shown (E1, E2) | as planned |
| A-10 | **closed for the sample**: re-checking every premise inside the auxiliary closure changes no verdict on 1,997 rows (540 with a closure) | E4 `suff` against the database's `sufficiency.jsonl` | the 4C check runs it on every row |

## Limits

- **Two databases.** E1–E3 read v5d-mathlibonly (rule v2), while E4 reads the v5e 4A database.
  The plan re-runs E1–E3 on the Phase B database once structures and generated equations exist.
  E1's equation relation is the REALIZED one, so it understates the cone a view with generated
  equations would show.
- **E1's constructor figures carry an auto-parameter artifact.** 83% of T + C contexts reach
  `Lean.Syntax` through auto-parameter constants. The filtered rerun gives the factor 8.4 instead of
  11.8.
- **E3b was not pre-registered.** The proposed context is one cell of 40, at a budget (64) outside
  the rule's set {16, 32, 48}. It passes the bound by 0.028 on a weak probe: five features, so
  passing is necessary, not sufficient. Identity (E3's within-example figure) was not measured for
  it.
- **E3's write-set W uses the view classifier from before `ddeae85`** (VIEW-19). The fix adds 205
  gold constants in 190 of 185,361 rows; 31 of the sampled rows are affected (0.16% [d]).
- **E4's needs are upper bounds where ddmin did not finish** (155 rows). The 61% figure excludes
  statement-level needs; the either-level figure is 67%.
- **E4's candidates are what the statement and the premises show.** A body that only the context
  rows show (cutoff_v1) is not a candidate. Definitions the proof references directly are premises,
  covered by `suff`.
- **A-10's sample.** Only 540 of the 1,997 rows have a non-empty auxiliary closure (217 of the
  uniform 800). The others re-check the target alone.
- **The eqns measurement's input.** It took the definitions the rows reference. 99 of E4's
  candidates were outside it, and 5 definitions have no lemmas. Its Lean environment is the v5d-ml
  FLT workspace at v4.33.1, which is the workspace the v5e-ml database was built from.
- **The time budget is soft.** It is asked only between checks.

## Reproduce

Each experiment's directory holds its script beside its outputs (`.json`, `.txt`). E1–E3b also
have timing files (`.time`). E4 and eqns record their timings in their logs. `SHA256SUMS` covers
every file.

**E1–E3b.** Run on node1 against the v5d-mathlibonly release
(`/data/scmd/scratch/v5d/ml-review/release`), with
`systemd-run --user --scope -p MemoryMax=6G nice -n 19 ionice -c2 -n7 env PYTHONNOUSERSITE=1 python
<script>.py`. E3 and E3b also import `scmd.data` from `PYTHONPATH`, and to reproduce them that
path must hold the view classifier from before `ddeae85` (`source.py` sha `cb0a6fd2`, as in
`~/LeanDLLM-v5d-view`). E3b loads that file by path. E3 imports whatever `PYTHONPATH` holds:
`~/LeanDLLM-v5e` now has the fixed classifier (sha `f69a8b8e`), which would change W in 31 sampled
rows.

**E4.**
1. Select: `python3 e4/select_e4.py <v5e-ml database> select.jsonl`. This reproduces `select.jsonl`
   byte for byte from the release, and its stdout is `select_e4.stdout.json`.
2. Run, from scmd-bench `b366beb`:
   ```
   python -m scmdb opaque e4/spec.toml --database <v5e-ml database> --select select.jsonl --out e4.jsonl \
     --threads 12 --heartbeats 400000 --budget 96 --row-seconds 300 --cap-gb 48
   ```
3. Tabulate: `python3 e4/analyze_e4.py e4.jsonl e4_analysis.json <release>/sufficiency.jsonl`.
   The candidate check is `e4/candidates_vs_eqns.py`.

**eqns.**
1. Run `scmd-probe eqns imports.txt defs.ndjson eqns.out --threads 12 --heartbeats 200000` (scmd-bench
   `f9ec1bd`, `probe_commit.txt`), under the v5d-ml FLT workspace's `LEAN_PATH` with
   `MemoryMax=48G` (`eqns.log`).
2. Summarise with `eqns/summarise_eqns.py eqns.out.gz`.
