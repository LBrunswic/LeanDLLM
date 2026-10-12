# X-064, tree-structured proofs: feasibility report (M0–M5), 2026-10-12

> Analysis report. Nothing here moves a config/gates.toml threshold, edits an [m] figure, or emits a report.

**Plan item:** X-064 (`plan/EXPERIMENTS.md`), plan `encapsulated-weaving-lollipop`. **Host:** node1,
CPUs 16–31 only, no GPU. **Companion:** the completed spec, `doc/tree-proofs-spec.md` (M5), whose
design choices are proposals that follow the measurements below.

Every figure names the artifact it comes from. All artifacts are on node1 under
`/data/scmd/data/x064/` (a symlink to `~/ssd-scmd/data/x064/`) unless another path is given.

**How the figures were checked.** Every committed reducer was re-run on 2026-10-12 against its
committed inputs, inside a 22 GB scope on CPUs 16–31, and each output was compared field by field
with the committed artifact (`rederive-2026-10-12/compare.txt`, with the outputs beside it):

| artifact | reducer | differences |
|---|---|---|
| `m0.json` | `tools/measure/x064_m0.py` | **0** |
| `m1.json` | `tools/measure/tree_census.py` | **0** |
| `full-v2/summary.json` | `tools/measure/tree_fullcorpus.py --v1-raw` | **0** |
| `m2_mutants.json` | `tools/measure/tree_mutants.py` | **0** in data; the two `inputs` path strings are absolute in the re-run and relative in the original |
| `m3.json` | `tools/measure/tree_goals.py m3` | **0** |
| `m4.json` | `tools/measure/tree_goals.py m4` | **0** |

**Adversarial check (2026-10-12).** `doc/tree-proofs-feasibility-check-2026-10-12.md` recomputed every
figure here from the raw artifacts without the reducers (scripts in
`/data/scmd/data/x064/feascheck-2026-10-12/`): 152 of 169 reproduce, 10 are unverifiable without
re-implementing a classifier, and 7 were refuted and are corrected in place below (the M1 test
reading, the scoped-tree count, the targets-file hash, the train latency, the node1/laptop latency
ratio, and the l1seq/seq agreement). The one that changes a reading is M1: the guide is missed on
the test population too.

Where a committed **doc** disagrees with these artifacts, the artifact wins, and the disagreement is
stated where it occurs. There are three, all about M0's equal-compute reading in
`doc/x064-morning-2026-10-12.md` §1 (see §1.3 below). No other figure in the morning report or in the
three measurement reports failed to re-derive.

---

## 0. Bottom line

Read against the plan's guide values (report-only; plan "Measurements" table):

| id | question | guide | measured | reading |
|---|---|---|---|---|
| **M0** | linearisation, or one-step commitment? | if sequential commitment removes most syntax errors, the tree loses its main motivation | syntax failures **0.644 → 0.125** (seed 1) and **0.676 → 0.154** (seed 2), relative reduction **0.806 / 0.772**; pass@1 ×3.1 / ×3.8 (`m0.json`) | **the guide fires**: the failure was mostly one-step commitment |
| **M1** | grammar size | ≤ ~500 kinds at 99.9% of nodes | **610** on the whole corpus; **619** on the 1,000 test targets with the corpus ranking (351 only if the vocabulary is ranked on the test set itself); top-500 covers 0.975 of proofs (`m1.json`; check doc row 73) | **missed** on the corpus and on test; bounded with an escape |
| **M2** | linear ↔ tree bijection | ≥ 0.99 | **R1 = R2 = 1.0** on all 186,012 gold trees (printer v2); mutants 0.994–1.0 with the parenthesizer (`full-v2/summary.json`, `m2_mutants.json`) | **met**, on the whole corpus |
| **M3** | can the proof status be extracted? | coverage ≥ 0.99 | **1.0** over 11,361 tactic proofs; goal p50 82 / p99 345 cst2k ids (`m3.json`) | **met**; 46% of proofs are term-mode and have no intermediate goals |
| **M4** | goals at holes, and how fast? | ≥ 0.95 elaborate | tactic tail **0.992**, two tails 0.951; **term 0.474**; median check 31 ms (`m4.json`) | **met at tactic granularity, missed at term granularity** |

**What this adds up to.**

1. **The tree is an exact stand-in for the proof**, on the whole v5e corpus, and on trees a model
   would build once the parenthesizer runs. Nothing in M2 blocks the representation.
2. **The syntax motivation is gone.** Committing one token per step on the existing flat model, with
   no training, removes about 80% of syntax failures and roughly triples pass@1 on the same 200
   complement targets and the same card. After it, ~73% of draws fail on meaning and only 11–13%
   on parsing.
3. **At matched compute, sequential drawing is ahead but not significantly.** Sequential pass@8
   against the default's pass@128 is +0.031 [−0.012, +0.075] (seed 1) and +0.040 [−0.005, +0.086]
   (seed 2); pooled over seeds +0.036 [−0.00005, +0.072] (`m0_equal_compute.json`). The morning report
   called this a win; the interval says "probably, not shown" (§1.3).
4. **A tree costs more decisions, not fewer**: 1.29 per cst2k token (M1). Its minimum sequential
   depth (median 10) is close to the median flat proof's length (13 tokens), so it is not more
   parallel than the sequential sampler.
5. **What the tree still offers is feedback, and only at tactic granularity.** Goals at every tactic
   (1.0); a tactic tail cut to `refine ?_` elaborates 0.992 with the right goal 0.995, at a median
   31 ms; a term hole elaborates only 0.474.

**The reading this supports, for the maintainer to rule on (go / reshape / no-go is theirs):
reshape.** Adopt sequential commitment in the sampler first; if the tree is pursued, motivate it by
goal feedback and repair (C3), at tactic granularity, with terms generated whole inside a tactic and
the tactic sequence as a chain. That design is close to tree-structured autoregression (spec §6),
and it has to beat the sequential sampler and a fixed-order tree-AR control before any diffusion
claim is credited (spec §8.2, K7/K8). §7 lists the decisions.

---

## 1. M0: linearisation or one-step commitment? (within card, both seeds)

**Population.** 200 targets (`/data/scmd/data/x064_draws/m0_targets_200.txt`, file sha256 `140f2ee8…`; the manifests' `targets_file_sha256` `4236bd8f…` hashes the newline-joined names without the trailing newline),
all in the 881-target floor complement of `[S43f]`. **Checkpoints:** `[S43f]` `none` arm, epoch 100
(step 252,300), seed 1 drawn on node1's RTX 4090 and seed 2 on ws-rtx4090's, each against the
`[S43f]` draws of the same seed on the same card (`draw_identity` matches; GAP-M7-008). **Off** is
`/data/scmd/data/s43f_v1/draws/none/seed<s>/epoch100/` (160 draws per target, 32 steps). Verdicts for
every variant draw exist (`n_unverified_draws = 0` everywhere).

**Settings** (draws under `/data/scmd/data/x064_draws/<setting>/seed<s>/`):

- `seq`: `--steps 512 --max-take-per-step 1`, one token committed per step (200 × 32);
- `seqprefix`: `--seq-prefix-frac 0.5` (200 × 32);
- `l1seq`: X-063's level-1 syntax decoder plus the `seq` schedule (200 × 32);
- `l1`: level 1 at the default schedule (all 1,000 targets × 64).

### 1.1 Failure mix and the paired change in syntax failures

Source: `/data/scmd/data/x064/m0.json` (reducer `tools/measure/x064_m0.py`, re-derived identically).
"syn" = decode + parse; a parse error is a Lean parser message at the head of the verifier's reason
(`protocol.parse_regex`). Bootstrap: paired per target, 10,000 resamples, seed 20261004.

| seed / card | setting | targets × n | decode | parse | other rejection | accepted | syn | Δsyn vs off [95%] |
|---|---|---|---|---|---|---|---|---|
| 1 / node1 | off | 200 × 160 | 0.3726 | 0.2717 | 0.3101 | 0.0457 | 0.6442 | |
| | seqprefix | 200 × 32 | 0.4520 | 0.1116 | 0.3344 | 0.1020 | 0.5636 | −0.0806 [−0.1221, −0.0399] |
| | **seq** | 200 × 32 | 0.0164 | 0.1086 | 0.7325 | **0.1425** | **0.1250** | **−0.5192 [−0.5584, −0.4803]** |
| | l1seq | 200 × 32 | 0 | 0.1139 | 0.7434 | 0.1427 | 0.1139 | −0.5303 [−0.5692, −0.4917] |
| | l1 | 1000 × 64 | 0 | 0.4595 | 0.4463 | 0.0942 | 0.4595 | −0.1472 [−0.1558, −0.1389] (off on 1,000: 0.6067) |
| 2 / ws-rtx4090 | off | 200 × 160 | 0.4394 | 0.2366 | 0.2924 | 0.0316 | 0.6760 | |
| | seqprefix | 200 × 32 | 0.4405 | 0.1072 | 0.3753 | 0.0770 | 0.5477 | −0.1283 [−0.1679, −0.0898] |
| | **seq** | 200 × 32 | 0.0283 | 0.1259 | 0.7264 | **0.1194** | **0.1542** | **−0.5218 [−0.5626, −0.4816]** |
| | l1seq | 200 × 32 | 0 | 0.1400 | 0.7406 | 0.1194 | 0.1400 | −0.5360 [−0.5767, −0.4959] |
| | l1 | 1000 × 64 | 0 | 0.4676 | 0.4372 | 0.0952 | 0.4676 | −0.1552 [−0.1639, −0.1467] (off on 1,000: 0.6228) |

- **Sequential commitment removes 80.6% (seed 1) and 77.2% (seed 2) of syntax failures**
  (`settings.seq.all.syntax_error_rate.relative_reduction`). It removes 96% / 94% of decode errors
  and 60% / 47% of parse errors.
- **The name-used-as-a-tactic class nearly vanishes**: a tactic keyword elaborated as a term goes
  from 0.0210 to 0.0003 (seed 1) and 0.0246 to 0.0009 (seed 2) of draws (`tactic_as_term_rate`).
- **`seqprefix` is not the mechanism**: it halves parse errors but leaves decode errors where they
  were (0.452 / 0.441), so its syn falls only 8–13 points.
- **Level 1 alone converts decode errors into parse errors**: decode 0, parse 0.254 → 0.459 (seed 1,
  all 1,000 targets). Under `seq` there are few decode errors left for it to remove, so `l1seq ≈ seq`.
- **What remains after `seq` is meaning**: 0.733 / 0.726 of draws are rejected by elaboration for a
  reason other than parsing.

### 1.2 Verified pass@k, paired against off on the same targets

Source: `m0.json`, `settings.<s>.all.pass@k` (Codex's unbiased estimator, n > k).

| seed | setting | pass@1 off → variant | Δ [95%] | pass@8 Δ [95%] | pass@16 Δ [95%] |
|---|---|---|---|---|---|
| 1 | seqprefix | 0.0457 → 0.1020 | +0.0563 [+0.0321, +0.0836] | +0.0653 [+0.0320, +0.1012] | +0.0658 [+0.0280, +0.1058] |
| 1 | **seq** | 0.0457 → **0.1425** | **+0.0968 [+0.0647, +0.1335]** | +0.0878 [+0.0511, +0.1277] | +0.0816 [+0.0425, +0.1237] |
| 2 | seqprefix | 0.0316 → 0.0770 | +0.0454 [+0.0252, +0.0680] | +0.0661 [+0.0340, +0.1017] | +0.0726 [+0.0366, +0.1124] |
| 2 | **seq** | 0.0316 → **0.1194** | **+0.0878 [+0.0553, +0.1234]** | +0.0998 [+0.0607, +0.1411] | +0.1098 [+0.0657, +0.1567] |

`l1seq` equals `seq` to within 0.0002 on every row (seed 1 pass@1 0.1427 against 0.1425; seed 2 identical). **Level 1 alone, all 1,000 targets:** pass@32
+0.0101 [+0.0043, +0.0162] (seed 1) and +0.0133 [+0.0073, +0.0199] (seed 2); on the 881-target
complement +0.0088 [+0.0029, +0.0152] (seed 1) and +0.0121 [+0.0059, +0.0189] (seed 2)
(`settings.l1.all` / `.complement`). Small but significant.

### 1.3 Equal compute, with a confidence interval

The morning report gave this comparison without an interval. It is computed here.

**Cost ratio, from the manifests** (`s_per_candidate`, batch 32, same card):

| seed | `seq` | off ([S43f] manifest, 1,000 targets) | `seqprefix` (same 200 targets, 32 steps) | ratio vs off | ratio vs seqprefix |
|---|---|---|---|---|---|
| 1 / node1 | 2.6994 s | 0.151 s | 0.1819 s | **17.88×** | **14.84×** |
| 2 / ws-rtx4090 | 2.7083 s | 0.154 s | 0.180 s | **17.59×** | **15.05×** |

Sources: `/data/scmd/data/x064_draws/m0-seq/seed<s>/manifest.json`,
`/data/scmd/data/s43f_v1/draws/none/seed<s>/epoch100/manifest.json`,
`/data/scmd/data/x064_draws/m0-seqprefix/seed<s>/manifest.json`. The `seqprefix` denominator is the
closer match in targets and session (same 200 targets, `--threads 4`, same run chain); the [S43f]
manifest is the actual off draw but averages over all 1,000 targets. **So 8 sequential draws cost
the time of 119–143 default draws.**

**Paired comparison**: per target, sequential pass@8 (n = 32) minus off pass@k (n = 160), bootstrap
over the 200 targets as in §1.1. Source: **`/data/scmd/data/x064/m0_equal_compute.json`** (reducer
`tools/measure/x064_m0_eqcompute.py`, new in this commit; sha256 `b2a37ea9…`).

| seed | seq pass@8 | off pass@k, k = matched (ratio vs seqprefix) | off pass@128 | off pass@k, k = matched (ratio vs [S43f]) | targets seq better / off better (at k = 128) |
|---|---|---|---|---|---|
| 1 | 0.1808 | k = 119: 0.1479, Δ **+0.0329 [−0.0098, +0.0760]** | 0.1496, Δ **+0.0312 [−0.0120, +0.0748]** | k = 143: 0.1522, Δ **+0.0286 [−0.0158, +0.0729]** | 20 / 12 |
| 2 | 0.1784 | k = 120: 0.1377, Δ **+0.0406 [−0.0043, +0.0866]** | 0.1384, Δ **+0.0400 [−0.0051, +0.0860]** | k = 141: 0.1392, Δ **+0.0392 [−0.0062, +0.0853]** | 30 / 14 |
| pooled (secondary) | | | Δ **+0.0356 [−0.00005, +0.0716]** | | |

The pooled row averages the two seeds' per-target differences at k = 128. The two seeds are
different models, so it is a secondary reading. `l1seq` gives the same picture
(`m0_equal_compute.json`, `<s>.l1seq`).

**Reading.** At matched compute the sequential sampler is **ahead on point estimate in both seeds,
but no interval excludes zero**; the pooled interval touches it. Sequential sampling is
significantly better per draw (§1.2). It is **not shown** to be better per unit of GPU time.

**Where the morning report differs, and the artifact wins:**

1. It gave the cost ratio as **14×** ("2.70 s vs 0.19 s"). No manifest records 0.19 s; the
   manifests give **14.8–17.9×** (above). 14× is an underestimate of the cost of sequential drawing.
2. It equated seq pass@8 with **≈ 113** default draws. The manifests give **119–143**.
3. It said seq "still wins when time is matched". The paired intervals all include 0 (above). The
   point estimates it quoted (0.181 / 0.178 against 0.150 / 0.138) are correct.

The main session is adding an exact early stop to the sequential sampler (its pass@128 job,
`l1seq160`, under `/data/scmd/data/x064_draws/l1seq160/`). It is **pending**, it is the main
session's, and none of its figures is cited here. It should reduce the 15–18× cost and is the
natural place to re-read this comparison.

---

## 2. R1/R2: the tree's bijection (M2), full corpus, v1 → v2, mutants, paren verdict

**The maintainer's rules.** R1: tree → text → tree is the identity under `Syntax.structEq`
(SourceInfo ignored). R2: gold → tree → printed text is accepted by the kernel-mode row check.
Neither text → tree → text nor byte identity is required.

### 2.1 Gold trees, whole corpus

Population: all 186,012 `ok` rows of the v5e text layer, release-b5 (database `0b031c70b0ae…cddaed0a`),
in 7,278 modules. Every gold proof elaborates first (184,127 `alpha`, 1,885 `exact`).

| printer | R1 | R2 | joint | failures | artifact |
|---|---|---|---|---|---|
| v1 (scmd-bench-tree `4f271cc`) | 0.994683 (185,023) | 0.994855 (185,055) | 0.994683 | 989 | `full/summary.json` |
| **v2** (`7121862`, SourceInfo stripped) | **1.0** (186,012) | **1.0** (186,012) | **1.0** | **0** | `full-v2/summary.json` |

All 989 v1 failures are printer defects, in seven mechanisms: 553 `;` line breaks, 400 missing
antiquotation formatters, 26 identifier escapes, 6 dropped trailing separators, 2 `where`
layouts, 1 bullet after `by`, 1 `..` after `by` field (`full/summary.json`). v2 fixes all 989 with
general rules (`full-v2/summary.json`, `v2_vs_v1`), with **0 regressions**. The print depends on the
tree alone: on the 989 rows, the print is the same string with and without SourceInfo. The print is
byte-identical to the stored source in 113,450 rows (not required). Details:
`doc/tree-fullcorpus-r1r2-2026-10-11.md`.

### 2.2 Trees that never came from text (M2b)

2,000 gold trees drawn with `random.Random(20261012)`, stratified by node count (667/667/666), in
1,494 modules; mutants derived in Lean (scmd-bench-tree `exp/proof-syntax-mut` `ce5f085`), printed
with printer v2, re-parsed in the declaration's scope. Source: `m2_mutants.json` (run v7).

| type | n | R1, printer alone | R1, parenthesizer path (final) |
|---|---|---|---|
| `id` (control) | 2,000 | 1.000000 | 1.000000 |
| `swap` (sibling subtrees, same category) | 2,380 | 0.955882 | **0.996218** |
| `graft` (subtree from another proof) | 6,178 | 0.857235 | **0.994497** |
| `list_drop` | 2,368 | 0.999155 | 0.999155 |
| `list_dup` | 2,418 | 0.996691 | 1.000000 |
| `strip_paren` | 718 | 0.013928 | **0.998607** |
| `strip_hyg` | 754 | 0.025199 | 0.025199 |
| `strip_optcfg` | 1,026 | 0 | 0 |
| `strip_null` | 2,000 | 0 | 0 |

The parenthesizer path is Lean's `PrettyPrinter.parenthesize`, then two repairs of its output and
guards that run only when the parenthesized tree does not come back (`Mutate.lean`; the v1 → v7
history is in `doc/tree-mutants-r1-2026-10-12.md`). With Lean's parenthesizer alone (run v1) the
rates are 0.981 / 0.982 / 0.999 / 0.986 for swap / graft / list_dup / strip_paren
(`m2b/m2_mutants.v1.json`). Type-correctness of mutants was not measured.

### 2.3 The paren verdict

- **`paren` can leave the model's vocabulary**: without it, a tree round-trips in 0.0139 of cases
  with the printer alone and **0.9986** through the parenthesizer path (`m2_mutants.json`, `paren`).
- **Except a paren that scopes a cdot function**, `(· + 1)`: dropping it changes the meaning, and in
  **7 of 22** sampled cases the re-parse does not restore the scope. Corpus-wide, 2,052 of 186,012
  trees (0.011) hold such a paren, 2,655 of 230,590 parens. It stays a node kind.
- **`hygieneInfo`, empty `optConfig` and empty `null` cannot be dropped this way** (R1 0.025 / 0 / 0):
  the formatter throws, or **silently** prints an empty tactic block (1,022 of 1,026 `optConfig`
  cases). They must be re-inflated from each kind's fixed arity. **That table is not built.**

---

## 3. M1: grammar size and decision count

Source: `m1.json` (reducer `tools/measure/tree_census.py`, re-derived identically), over all 186,012
gold trees of `full-v2/raw`; no Lean run.

| | corpus | test 1,000 |
|---|---|---|
| distinct node kinds | **1,348** | 384 |
| kinds for 90 / 99 / **99.9** / 99.99% of occurrences | 56 / 252 / **610** / 1,063 | 50 / 238 / **619** / 942 (corpus ranking); 50 / 210 / 351 / 381 if ranked on the test set itself |
| whole proofs fully covered by the top-300 / **500** / 1,000 kinds | 0.9257 / **0.9755** / 0.9970 | 0.907 / **0.968** / 0.998 |
| node occurrences covered by the top-300 / 500 / 1,000 kinds | 0.9933 / 0.9982 / 0.9999 | — |
| per proof, p50: nodes / depth / cst2k tokens | 21 / 10 / 13 | 25 / 11 / 17 |
| per proof, p99: nodes / depth | 440 / 32 | 463 / 33 |
| **decisions per cst2k token** (pruned / naive) | **1.2944** / 1.5736 | 1.2559 / 1.5392 |

The node-occurrence row is a cumulative sum over `m1.json`'s `all_kinds_ranked`, computed for this
report. The test column ranks kinds by corpus frequency, except where it says otherwise: `m1.json`'s
`test1000_rows.coverage_kinds_for_occurrence_frac` (50 / 210 / 351 / 381) ranks them by the test set's
own frequency, i.e. a vocabulary fitted to the evaluation set, so it is not the figure to read against
the guide. Under the corpus ranking the test needs 619 kinds for 99.9% (corrected 2026-10-12 by
`doc/tree-proofs-feasibility-check-2026-10-12.md`, row 73).

- **The tail is mathlib notation**: 889 mathlib kinds carry 2.47% of occurrences; 473 kinds are
  `scoped`/`local` (19,578 occurrences in 6,727 distinct trees; `m1.json`'s `scoped_summary.rows` 8,738
  sums each kind's tree count), so a tree exists only in its module's context.
- **Arity**: only `group` and `inferInstanceAs` have a variable arity; every other variable length is
  a `null` list, in **328** list slots. Application argument lists: 1 argument in 305,000 of 504,330,
  max 35; tactic sequences up to 40 tactics.
- **Atoms are mostly implied**: 96.6% of keyword and punctuation atoms (3,169,003 of 3,281,706) sit
  at a slot the kind determines. Four slots carry a genuine spelling choice (e.g. `↦` vs `=>`).
- **Free leaves** (2,037,854): locals 0.506, globals 0.363, fields 0.075, other 0.010, literals 0.046.
  Of free identifiers: **53.1% local, 38.0% global, 7.9% field** (`all.ident_classes_frac_of_free`).
- **Decisions vs tokens**: even after pruning determined slots, a tree has **1.29 decisions per cst2k
  token**. The tree is not a shorter output.
- **Depth vs length**: median depth 10 against a median flat proof of 13 cst2k tokens. Top-down
  expansion needs at least `depth` sequential steps, so a tree decoder is about as sequential as the
  flat `seq` sampler on the median proof. Frontier width was not measured.

---

## 4. M3: the proof status

Source: `m3.json` (reducer `tools/measure/tree_goals.py m3`, re-derived identically). Population:
21,000 gold proofs, the 1,000 test targets plus 20,000 train rows drawn with
`random.Random(20261011)` from the 161,461 rows that are train-side in every split; oracle
scmd-bench-tree `7121862`, `goals: "orig"`. All 21,000 gold proofs are accepted.

| | test | train | all |
|---|---|---|---|
| proofs with ≥ 1 `TacticInfo` | 624 | 10,737 | 11,361 |
| term-mode proofs (no `TacticInfo`) | 376 (0.376) | 9,263 (0.463) | **9,639 (0.459)** |
| **coverage: every `TacticInfo` has goals before and after** | **1.0** | **1.0** | **1.0** |
| every written tactic has a goals entry | 1.0 | 0.999534 | 0.99956 |
| goal size, cst2k ids, p50 / p90 / p99 | 89 / 235 / 436 | 82 / 182 / 337 | **82 / 186 / 345** |
| sum over a proof's distinct goals, p50 / p90 / p99 | 254 / 1,868 / 8,975 | 195 / 1,183 / 5,027 | 198 / 1,214 / 5,292 |
| goals open before a tactic, mean | 1.098 | 1.073 | 1.075 |
| goals naming a BASE premise in full | 0.0002 | 0.0013 | 0.0012 |

- **One goal fits beside `Ly = 512`; all of a proof's goals do not** (p90 1,214). The spec proposes
  per-hole attachment of the current hole's goals only.
- **Goals are about definitions, not about BASE lemmas** (0.12% name a BASE premise in full, 2.6% by
  dotted suffix). A goal channel complements BASE pointers; it does not replace them.
- 7.2% of goal strings elide a proof term as `⋯`, so a goal string is not always the full goal.
- Gold-proof latency with the module loaded: p50 45 ms (test), 31 ms (train).

---

## 5. M4: partial proofs with `?_`, and the cost model

Source: `m4.json` (reducer `tools/measure/tree_goals.py m4`, re-derived identically). 300 test targets
(100 per node-count third, `random.Random(20261012)`), 1,531 headline cuts plus 119 diagnostic
`tac_mid` cuts and 639 `_` twins; node1 and hyperlolipop agree on all 2,289 outputs.

| cut | n | strict (only hole diagnostics) | lax | hole goal = gold `goalsBefore` |
|---|---|---|---|---|
| **tactic tail → `refine ?_`** | 389 | **0.9923** | 0.9923 | **0.9953** (422 holes) |
| two tactic tails | 61 | 0.9508 | 0.9508 | 0.9918 |
| one term → `?_` | 639 | **0.4742** | 0.5587 | 0.891 (46 compared) |
| 2 / 3 term holes | 187 / 160 | 0.471 / 0.463 | 0.492 / 0.513 | — |
| one term + one tail | 95 | 0.4947 | 0.5263 | 0.611 |
| **headline (six families)** | 1,531 | 0.6244 | 0.6695 | 0.940 |
| one mid tactic replaced (diagnostic) | 119 | 0.0 | 0.0 | 0.9916 |

- **Why term holes fail**: of 711 non-hole errors, 322 are at or before the hole (a synthetic-opaque
  `?_` blocks inference of implicit arguments through it), 265 are downstream (a later tactic
  consumes the term), and 124 have an undetermined hole type. With a natural `_` instead, the better
  of the two spellings elaborates 0.640 (409/639).
- **Latency, module loaded, node1** (CPUs 16–31, shared with v6a P5): `elab_ms` p50 **31**, p90 296,
  p99 17,607, mean 504; `request_ms` (with every tactic's goals) p50 90, mean **681**. The tail is
  failing holes running out of heartbeats.
- **Memory**: worker peak RSS p50 1,091 MB, p90 1,474 MB, max 1,818 MB, and it does not grow with
  requests in one loaded worker.
- **Amortisation**: per request, 5,100 ms at 1 request per loaded module vs **295 ms** at 100 (node1,
  median over 12 modules). A loop must keep modules loaded.
- **Hazard**: `repeat refine ?_` and `repeat apply ?_` never terminate; no heartbeat bounds them
  (`m34/out/hang/`). **Every check in a feedback loop needs its own wall-clock limit.**

**Cost model** (`m4.json`, `cost_model`): latency = mean `request_ms` (tail included); module loads
once per module per pass (653 modules, 1.84 CPU-h on node1); `W = min(cpus, floor(cap / p90 RSS))`.

| pool | W | checks/s | 1,000 targets × 32 draws × 1 / 4 / 16 rounds | × 128 draws × 1 / 4 / 16 |
|---|---|---|---|---|
| node1 CPUs 16–31, 24 GB | 16 | 23.5 | 0.49 / 1.63 / 6.17 h | 1.63 / 6.17 / 24.33 h |
| one 24-CPU remote, 56 GB | 24 | 35.2 | 0.33 / 1.09 / 4.11 h | 1.09 / 4.11 / 16.2 h |
| hyperlolipop, 8 workers | 8 | 13.7 | 0.82 / 2.77 / 10.6 h | 2.77 / 10.6 / 41.8 h |

At the clean median the same pools would sustain several times more; the tail prices the loop.
**Tactic-level feedback is affordable** on spare CPUs for pass@32 evaluation at a few rounds per
draw. Per-step feedback at about one round per tactic (~10 rounds per draw) would be about 4 h per
1,000 × 32 pass on node1's spare CPUs, by the same model (32,000 × 10 checks at 23.5/s, plus loads).

---

## 6. What is not claimed

- **Nothing here is a gated measurement.** The plan's guide values are reading aids, not thresholds,
  and no `config/gates.toml` row, `[m]` figure or committed report was touched.
- **M0 covers one arm at one checkpoint**: `none`, epoch 100, two seeds, 200 complement targets ×
  32 draws per sequential setting. It does not show that sequential commitment helps other arms or
  other checkpoints.
- **The equal-compute comparison is not significant** (§1.3), and it uses wall-clock cost from
  manifests drawn in different sessions, so the cost ratio carries its own uncertainty (14.8–17.9×).
  It does not include the main session's early-stop sampler (`l1seq160`, pending).
- **R1 on mutants is parse-level only.** Whether a model's tree type-checks is a property of the
  model, and was not asked.
- **R1/R2 are facts about v5e's mathlib-only corpus at the v4.33.1 pin**, with its token table. v6a's
  measurement belongs to scmd-lead.
- **The re-inflation table for `hygieneInfo`/`optConfig`/`null` does not exist.** The paren verdict
  says these cannot be dropped and restored by the parenthesizer; it does not show that re-inflation
  works.
- **Not measured**: frontier width, binder nodes per proof, the share of sibling-scoped locals,
  goal length in the v5e view rendering, and hole-goal agreement on partial proofs that have drifted
  from gold (the central risk of the status channel).
- **No tree model was trained**, so nothing here says whether a tree decoder would beat the flat
  model, the sequential sampler or AR. The spec's forward criteria (K6–K10) say how that would be
  read.
- **M4's latencies on node1 were taken beside the v6a P5 build** and run above the laptop's by 16% at
  the mean and 23% at the median of `request_ms`, but only 13% at p90 and 8% at p99 (headline 1,531 cuts).
- The **adversarial re-derivation** asked for by the plan (Phase C2) is this report's re-run of all
  six reducers against their committed inputs (§ "How the figures were checked"). Spot checks of 20
  trees and 20 hole goals rendered in an appendix were not done.

---

## 7. Decisions for the maintainer

1. **Sampler first?** Sequential commitment removes ~80% of syntax failures and ~triples pass@1 with
   no training, and is ahead but not significantly at matched compute. *Proposal:* adopt it as the
   sampler for the flat model once the main session's early-stop version (`l1seq160`) lands, and
   re-read §1.3 against that job's cost.
2. **Go / reshape / no-go on the tree.** *Proposal:* **reshape**: no tree decoder justified by syntax
   (K0 fires); if a tree is pursued, it is a tactic-level design motivated by goal feedback and
   repair (C3), with a mandatory flat-sequential control and a fixed-order tree-AR control (spec
   §8.2 K7/K8). A cheaper first step that needs no new model: use M3/M4's tactic-tail holes for
   verifier-guided repair of the **flat** model's proofs (spec §8, "what survives every kill").
3. **Granularity of holes, masks and feedback**: tactic only (0.992 elaborate) or also terms with `_`
   where unification can fill (0.640)? *Proposal:* tactic only; terms generated whole inside a
   tactic.
4. **Vocabulary**: top-500 kinds plus an escape (0.975 of proofs fully covered; 0.968 on test) or the
   top-1,000 (0.997)? *Proposal:* 500 with a full l1 flat-span escape.
5. **Wrappers**: drop `paren` (keep the cdot scope as a kind); re-inflate `hygieneInfo`, `optConfig`
   and `null` from a per-kind arity table, which must be built and must pass R1 ≥ 0.99 on M2b's
   `strip_all` mutants (spec K6) before anything is trained on it.
6. **Status channel**: per-hole goals at tactic nodes (p99 345 ids), accepting that 46% of proofs are
   term-mode and get none? *Proposal:* yes; per-hole attachment.
7. **Loss**: the one-node any-order estimator (exact, spec §4.4) for a first build, or wait for a
   derived multi-hole weight?
8. **Pre-registration**: if a build is authorised, the forward kill criteria K6–K10 (spec §8.2) need
   their own pre-registration commit before any spend.

---

## Reproduce

    cd ~/LeanDLLM-tree-full
    # M0 and its equal-compute reading (no Lean, no GPU)
    python tools/measure/x064_m0.py --out /data/scmd/data/x064/m0.json
    python tools/measure/x064_m0_eqcompute.py            # -> /data/scmd/data/x064/m0_equal_compute.json
    # M1, M2, M2b, M3, M4: the commands, with every input, are in
    /data/scmd/data/x064/rederive-2026-10-12/run.sh      # wrote to /tmp/x064re; compare.txt is the diff

Each measurement report gives its Lean-side commands: `doc/tree-fullcorpus-r1r2-2026-10-11.md`,
`doc/tree-mutants-r1-2026-10-12.md`, `doc/tree-goals-holes-m3m4-2026-10-12.md`.
