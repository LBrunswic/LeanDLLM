# X-064 M2 on the whole v5e corpus: R1 and R2 over all 186,012 rows

> Analysis report. Nothing here moves a config/gates.toml threshold, edits an [m] figure, or emits a report.

**Plan item:** X-064 (`plan/EXPERIMENTS.md`). The maintainer's two rules for a tree representation of
proofs come from the plan `encapsulated-weaving-lollipop`, section "M2 = exactly two rules":

- **R2.** Take the gold proof, build its tree, print the tree. The printed text must be **accepted** by
  the kernel-mode row check.
- **R1.** Tree → text → tree must be the **identity**. Here it is tested on parsed gold trees: parse,
  print, re-parse, then compare under `Syntax.structEq`, which ignores `SourceInfo`.

This run covers the whole corpus, not the 1,000 + 20k sample. It does not measure R1 on mutated trees
(the sibling swap, graft, wrapper-drop and list-length mutants); that measurement belongs to B1.

## Population

| | rows |
|---|---|
| v5e text layer, release-b5 (database `0b031c70b0ae…cddaed0a`), all rows | **254,161** |
| status `ok` (the population) | **186,012** in 7,278 modules |
| status `not_written` / `refused` (not in scope) | 67,337 / 812 |
| requests run | **186,012** |
| rows returned | **186,012**: none missing, no module failed, no malformed output file |

The earlier figure of 254,161 rows counts every row of the text layer. Only the 186,012 rows with
status `ok` carry a proof, so only those can be checked.

**Gold first elaboration:** 186,012 / 186,012 rows are accepted: 184,127 `alpha` and 1,885 `exact`.
No row's own gold proof failed to check, so no row had to be set aside before computing R1 or R2.

## Headline

| rule | passes | of | rate |
|---|---|---|---|
| **R2**: printed text accepted (`rt_status` ∈ {exact, alpha, alpha_univ}) | 185,055 | 186,012 | **0.994855** |
| **R1**: re-parsed tree `structEq` the gold tree (`rt_syntax_equal`) | 185,023 | 186,012 | **0.994683** |
| **joint**: R1 and R2 both pass | 185,023 | 186,012 | **0.994683** |

| | R2 pass | R2 fail |
|---|---|---|
| **R1 pass** | 185,023 | **0** |
| **R1 fail** | 32 | 957 |

Every R2 failure is also an R1 failure. The 32 rows that fail R1 but pass R2 differ only in a way that
does not change what Lean elaborates (see the `ident_escape` and `trailing_separator_dropped` rows
below).

The print is byte-identical to the stored row in 113,300 / 186,012 rows (0.609). That is not a
requirement: the maintainer ruled that byte identity is not asked for.

## Why rows fail: 989 rows, 7 mechanisms, all of them the printer's

Each failing row gets exactly one mechanism (`mechanism()` in `tools/measure/tree_fullcorpus.py`). The
labels are read from the print and from the first difference between the two trees.

| mechanism | rows | R1 | R2 | what happens |
|---|---|---|---|---|
| `semicolon_linebreak` | **553** | fail | fail | The formatter lays out `t₁; t₂` (after `by`, after a `=>` alternative, inside `conv => …`) with a line break after the `;`, and puts `t₂` on the next line indented **less** than `t₁`'s column. The re-parse closes the block after `t₁;`. `t₂` (`exact`, `apply`, …) is then read as a term or as a sibling, or not parsed at all. Checked mechanically: in all 553 rows, the line after the `;` is indented below the sequence's start column. |
| `print_failed:antiquotation` | **400** | fail | fail | The formatter returns no text. Its error is ``Unknown constant `term.pseudo.antiquot` ``. All 400 proofs contain a `$x` antiquotation: 391 inside Mathlib's `congr(…)` term (`Mathlib.Tactic.TermCongr`), the rest under `congrm`. `term.pseudo.antiquot` has no formatter. |
| `ident_escape` | 26 | fail | **pass** | The printer writes `«Prop».top_eq_true` where the source has `Prop.top_eq_true` (similarly `«Proj».…` and `«o».…`). The resolved name is unchanged, but `structEq` also compares an identifier's raw text, so R1 fails while Lean accepts the print. |
| `trailing_separator_dropped` | 6 | fail | **pass** | The gold tactic or field list ends in an empty separator node. This is a layout artifact of the source: trailing whitespace lines, or a closing `}` or `]` on its own line. The canonical print does not reproduce it. |
| `where_decl_same_line` | 2 | fail | fail | The printer emits `where helper … := by⏎ tac`, with the auxiliary declaration on the `where` line and its tactic block indented less than the declaration's own column. |
| `by_cdot_same_line` | 1 | fail | fail | The printer emits `⟨by ·⏎ tac…`, a bullet on the `by` line with its block on the next lines. |
| `struct_ellipsis_after_by` | 1 | fail | fail | The printer emits `r.w := by simpa using h₁.symm .. }`: a structure instance's `..` lands on the line of a `by` field, and the tactic block swallows it. |

The 989 failures sum exactly to the R1 shortfall (186,012 − 185,023). The 957 R2 failures are the 989
less the 32 rows that are R2-clean.

**Two printer defects cover 953 of the 957 R2 failures (99.6%):** the `;` line-break layout (553) and
the missing antiquotation formatter (400). Both are properties of `PrettyPrinter.ppCategory`'s output
under `Format.nest 2` at width 100, not of the tree. In none of the 989 rows did the tree itself fail
to represent the proof: the gold tree was always parsed and always elaborated.

### R1 by tree difference (`R1_failure_categories`)

| first difference (gold tree vs the print's re-parsed tree) | rows |
|---|---|
| the formatter returned no text (`print_failed`) | 400 |
| `arity` of the list inside `tacticSeq1Indented`: the re-parse drops the tactics after the break | 334 |
| the print's tree has a `missing` node, i.e. a parse error | 147 |
| `arity` of an application's argument list (`t₂` absorbed as arguments) | 32 |
| `kind` under `anonymousCtor` / `declValSimple` / `letIdDecl` / `paren` / `suffices` / `structInstFieldDef` (`fun` re-parsed as `app`) | 37 |
| `ident` raw text, under `simpLemma` / `rwRule` / `app` / `unfold` | 26 |
| `arity` under `structInstFields` / `matchAlts` / `tacticSeqBracketed` / `inductionAlts` | 13 |

### R2 by error class of the print's check (`R2_failure_categories`)

| class | rows |
|---|---|
| no print (`print_failed`) | 400 |
| `unsolved goals`: the block closed early, so its remaining goals stay open | 323 |
| parse error (`unexpected …`) | 146 |
| ``Unknown identifier `exact` `` / `` `apply` `` …: a tactic name read as a term | 56 |
| `Function expected`: the following tactic absorbed as arguments | 21 |
| `Fields missing` | 6 |
| `Missing cases` | 3 |
| other (``Invalid argument name `α` ``; one more) | 2 |

### Examples (module · constant; ten per category are in `summary.json` → `mechanism_examples` and `examples`)

- `semicolon_linebreak`: `Mathlib.Algebra.AffineMonoid.Irreducible` ·
  `Submonoid.FG.finite_irreducible_mem_submonoidClosure`. The print
  `:= by obtain ⟨x₃, h₁⟩ := h₀;⏎  exact x₃.finite_toSet.subset <| …` fails with `unsolved goals`, because
  `exact` sits at column 2, left of `obtain`'s column 6.
  `Mathlib.Data.Set.Lattice` · `Set.inter_empty_of_inter_sUnion_empty`:
  `eq_empty_of_subset_empty <| by rw [← h₁];⏎    exact …`.
- `print_failed:antiquotation`: `Mathlib.Algebra.Algebra.Bilinear` · `LinearMap.mul'_comm`;
  `Mathlib.Algebra.Algebra.Epi` · `Algebra.injective_lift_lsmul`;
  `Mathlib.Algebra.Algebra.Spectrum.Quasispectrum` · `PreQuasiregular.add_inv_add_mul_eq_zero`.
- `ident_escape`: `Mathlib.Algebra.Category.ModuleCat.Presheaf.Pullback` ·
  `PresheafOfModules.pullbackObjIsDefined_eq_top` (`«Prop».top_eq_true`);
  `Mathlib.AlgebraicGeometry.ProjectiveSpectrum.Scheme` · `…Proj.awayToSection_germ` (`«Proj».…`).
- `trailing_separator_dropped`: `Mathlib.Data.List.PeriodicityLemma` · `List.HasPeriod.gcd`;
  `Mathlib.RingTheory.Adjoin.Tower` · `Algebra.fg_trans'`.
- `where_decl_same_line`: `Mathlib.NumberTheory.LucasLehmer` ·
  `LucasLehmer.norm_num_ext.sModNatTR_eq_sModNat`; `Mathlib.Algebra.TrivSqZeroExt.Basic` ·
  `TrivSqZeroExt.snd_pow_of_smul_comm`.
- `by_cdot_same_line`: `Mathlib.CategoryTheory.Presentable.CardinalDirectedPoset` ·
  `…isCardinalPresentable_of_hasCardinalLT_of_le`.
- `struct_ellipsis_after_by`: `Mathlib.CategoryTheory.Sites.CoverLifting` ·
  `CategoryTheory.RanIsSheafOfIsCocontinuous.liftAux_map`.

**Per module.** Failures are spread thin: 989 rows across hundreds of modules. The worst are
`Mathlib.Topology.Homotopy.Lifting` (11), `Mathlib.Algebra.Order.Monoid.Unbundled.WithTop` (8) and
`Mathlib.RingTheory.Coalgebra.Basic` (8). The top 30 are in `summary.json` →
`per_module_failures_top30`.

## What this says about M2

- **On the corpus, both rules hold for 99.47% of rows (joint), and every failure is a printer defect.**
  No failure lies in the tree, in parsing, or in elaborating the gold proof. A tree printer that fixes
  the two dominant defects would clear 953 of the 957 R2 failures and 953 of the 989 R1 failures:
  - re-indent a `;`-broken continuation to the sequence's column, or never break after `;`;
  - give `term.pseudo.antiquot` / `congr(…)` a formatter, or keep antiquotations out of the vocabulary.
- **R1 under `structEq` is slightly stricter than "the same tree".** The 26 `ident_escape` rows differ
  only in an identifier's raw spelling (`«Prop»` vs `Prop`). If the model's tree carries resolved names
  rather than raw text, these are not failures. The 6 `trailing_separator_dropped` rows are source
  layout recorded as an empty list element, which a model's tree would not carry.
- R1 is measured here only on trees that came from text. Whether trees that never came from text
  (mutants, wrapper-free trees, the parenthesizer question) also round-trip is B1's measurement and is
  not answered here.

## How it was run

- **Oracle.** `scmd-oracle rowcheck` `"mode":"syntax"`, from `~/scmd-bench-tree`, branch `exp/proof-syntax`.
  It runs at **`4f271cc`**, which is A1's `9623e90` plus one small commit with three changes:
  - `scmdb/syntax_shard.py`: a resumable driver sharded by module, writing one output file per module;
  - `make-gold --all`;
  - `rt_syntax`, the print's own re-parsed tree, emitted when it differs from the gold tree (needed to
    classify the mismatch).

  Nothing else in the oracle's output changed. Requests used `goals: "none"` (not needed here) and
  `roundtrip: true`. The spec was `v5e-mathlibonly` with `workspace` on node1's NVMe copy
  (`~/ssd-scmd/lean/library-v4.33.1/flt`), and the same spec with `workspace` rewritten on each remote.
- **Hosts.** CPU only; no GPU was touched.

  | host | CPUs used | modules kept | CPU-hours | wall |
  |---|---|---|---|---|
  | node1 (CPUs 16–31, slice cap 20 GB, the heaviest modules first) | 14 jobs | 651 | 4.55 | 0.39 h |
  | ws-rtx5080-bottom (CPUs 0–19, cap 40 GB) | 20 jobs | 4,585 | 4.95 | 0.26 h |
  | ws-rtx5080-third (CPUs 8–23, cap 48 GB) | 16 jobs | 2,042 (+593 duplicate runs, 0.21 CPU-h) | 3.35 | 0.22 h |
  | **total** | | **7,278** | **12.85** (13.06 with duplicates) | **0.43 h** of compute wall, 18:21–18:47 UTC 2026-10-11 |

  CPU-hours are the sum of per-module worker wall times. node1's figure is inflated by contention with
  the v6a P5 build on the other 16 cores: it took ~2× the remotes' time per unit of work. Setup took
  ~25 min: copying the toolchain and the 15 GB workspace to two remotes, with
  `rsync -z --compress-choice=zstd`, because the 6.1 GB of `*.setup.json` compresses very well. The
  workers killed during re-sharding (one node1 run, two duplicate drivers started by mistake) are not
  counted. ws-rtx5080-top and ws-rtx4090 were not used, and no cloud instance was created.
- **Determinism and copy checks.**
  - A 6-module smoke (429 rows) gave byte-identical `status`, `detail`, `rt_status`, `rt_syntax_equal`,
    `printed` and position-carrying `syntax` on node1, bottom and third before sharding.
  - The 593 modules that ran on both bottom and third (3,336 rows) agree on all 3,336 rows.
- **Artifacts.** All are on node1's SSD, under `/data/scmd/data/x064/full/` (a symlink to
  `~/ssd-scmd/data/x064/full/`):
  - `req/gold.all.requests.jsonl`: 186,012 requests;
  - `raw/<host>/<module>.jsonl`: per-module output, 1.8 GB;
  - `summary.json`: sha256 recorded in the commit message.
- **Reduce.**

      python tools/measure/tree_fullcorpus.py --raw /data/scmd/data/x064/full/raw \
          --requests /data/scmd/data/x064/full/req/gold.all.requests.jsonl \
          --rows /home/maxbrain/ssd-scmd/scratch/v5e/ml/release-b5/text/rows.jsonl \
          --out /data/scmd/data/x064/full/summary.json

  The reducer's classifiers are tested in `tests/unit/test_measure_tree_fullcorpus.py`.

## v2: printer fixed (2026-10-11, later the same day)

Everything above is **v1** and is kept as measured. v2 changes only the printer
(scmd-bench-tree `exp/proof-syntax` **`7121862`**, `lean/scmd-oracle/ScmdOracle/Print.lean`;
`docs/proof-syntax.md` there has the mechanism-by-mechanism description) and re-runs the same 186,012
requests. **The Lean runs executed on hyperlolipop** (the laptop), not on node1; the outputs were
copied to node1 under `/data/scmd/data/x064/full-v2/` (a symlink target on `~/ssd-scmd`).

**The print now depends on the tree alone.** Request member `strip` (default on) removes every
`SourceInfo` before printing. Lean's formatter otherwise reads the original whitespace and comments
from an atom's `SourceInfo`, and a tree a model builds has none. The stripped print is the version
that counts; it is the one the full-corpus run used.

### What was fixed

| v1 mechanism | v1 rows | repair (all on the tree; no Lean or Mathlib parser or formatter changed) |
|---|---|---|
| `semicolon_linebreak` | 553 | a tactic list whose separators are all `;` is laid out as one group: flat when it fits, otherwise broken as a whole with every tactic at one column, as Lean's formatter already does for a newline-separated list |
| `print_failed:antiquotation` | 400 | the formatter table gets an entry for every category's `cat.antiquot` / `cat.pseudo.antiquot` kind (`mkAntiquot.formatter'`). The cause was a trailing node (`_ + _`) formatting its leading term under the placeholder category `foo`, so `$h` missed `term`'s antiquotation formatter |
| `ident_escape` | 26 | an identifier prints its raw spelling when that spelling re-tokenizes alone to the same name (`Prop.top_eq_true`, not `«Prop».top_eq_true`). `structEq` stays strict; comparing resolved names instead was not adopted |
| `trailing_separator_dropped` | 6 | the line break the gold list ends with is printed: after the last tactic, before a structure instance's `}`, undedented before a bracketed `}` and before `termination_by` |
| `where_decl_same_line` | 2 | after `where` with one declaration, the declaration starts on its own line |
| `by_cdot_same_line` | 1 | after `by` whose one tactic is a bullet, the bullet starts on its own line |
| `struct_ellipsis_after_by` | 1 | the same as the trailing separator: `..` on its own line at the fields' column (the gold list ends in a line-break separator) |

### Before and after

| run | rows | R1 | R2 | joint | failures |
|---|---|---|---|---|---|
| v1, whole corpus (above) | 186,012 | 0.994683 | 0.994855 | 0.994683 | 989 |
| **v2, whole corpus, `strip` on** | 186,012 | **1.0** (186,012) | **1.0** (186,012) | **1.0** | **0** |
| v2, the 989 v1 failures, `strip` on | 989 | 1.0 | 1.0 | 1.0 | 0 |
| v2, the 989 v1 failures, `strip` off | 989 | 1.0 | 1.0 | 1.0 | 0 |

| v1 mechanism | v1 rows | fixed in v2 | still failing |
|---|---|---|---|
| `semicolon_linebreak` | 553 | 553 | 0 |
| `print_failed:antiquotation` | 400 | 400 | 0 |
| `ident_escape` | 26 | 26 | 0 |
| `trailing_separator_dropped` | 6 | 6 | 0 |
| `where_decl_same_line` | 2 | 2 | 0 |
| `by_cdot_same_line` | 1 | 1 | 0 |
| `struct_ellipsis_after_by` | 1 | 1 | 0 |
| **total** | **989** | **989** | **0** |

- **Regressions: none.** No row that passed v1 fails v2 (`v2_vs_v1.regressions` = 0).
- **Stripped vs unstripped.** On the 989 rows both versions pass, and the print is the same string
  with and without `SourceInfo` in all 989. The whole corpus was run stripped only.
- **What changed in the prints.** 1,278 prints differ from v1: the 989 fixed rows, and 289 rows that
  passed v1 and still pass. Of those 289, 286 are a `;` list that no longer fits on its line and now
  opens on the line after `by` (`:=⏎  by t₁; t₂` or `by⏎  t₁;⏎  t₂`), and 3 are an `align`. The print
  is byte-identical to the stored row in 113,450 rows (v1: 113,300). Byte identity is still not a
  requirement.
- **Repairs applied over the corpus** (`print_fixes_totals`): 10,413 `;` lists in 8,780 rows (none
  left unrepaired), 61 identifiers in 51 rows, 7 line breaks, 7 aligns. Most `;` lists fit on their
  line and print exactly as before.

### How v2 was run

- **Host: hyperlolipop** (i9-13980HX, 32 threads, 45 GB). It had the pinned toolchain v4.33.1. The
  workspace (`~/ssd-scmd/lean/library-v4.33.1/flt`, 15 GB) was copied with
  `rsync -az --compress-choice=zstd` to the same absolute path, so no `*.setup.json` was rewritten. The
  oracle was built there with `lake build`. Spec: `v5e-mathlibonly` as in v1
  (`full-v2/req/spec.laptop.toml`).
- **Host check first.** A v1 binary (`4f271cc`) built on the laptop reproduces node1's v1 output on
  the 6-module smoke (429 rows): every field identical (status, detail, rt_*, printed, syntax, goals,
  holes). The v2 binary changes 2 of those 429 rows, both in `printed`: one is a v1 failure, now
  fixed, and the other still passes.
- **Order.** The 989 failing rows (659 modules; `--ids-file`) were run with `strip` on, then off.
  Then all 186,012 rows were run with `strip` on. Driver: `scmdb.syntax_shard`, 12 jobs on CPUs 0–31,
  user slice capped at 26 GB, 12 GB per worker (16 GB on retry).
- **Cost.**

  | run | CPU-h | wall |
  |---|---|---|
  | 989 rows, strip on | 2.03 | 0.17 h |
  | 989 rows, strip off | 1.99 | 0.17 h |
  | whole corpus, strip on | 18.75 | 1.57 h |

  CPU-hours are the sum of per-module worker wall times, as in v1. The laptop's per-unit cost is
  higher than the v1 remotes' (12.85 CPU-h for the same work), since the laptop runs at a lower
  sustained clock.
- **Laptop stability.** No reboot (uptime monotone across the run; `laptop-home/mon.log`, one sample
  every 30 s). The CPU package read 73–99 °C (10th–90th percentile 78–89 °C; 7 of 238 samples ≥ 95 °C, peak 99 °C against a 100 °C critical). Free
  memory never fell below ~26 GB. No module failed, and none needed the heavy-cap retry.
- **Artifacts** (node1, `/data/scmd/data/x064/full-v2/`):
  - `laptop/full-stripon/` (raw; `raw/hyperlolipop` → it);
  - `laptop/fail989-strip{on,off}/`, `laptop/smoke-{v1,v2-stripon,v2-stripoff}/`;
  - `req/fail989.{json,ids.txt,modules.txt}`;
  - `summary.json`, `summary.fail989.strip{on,off}.json`;
  - `laptop-home/` (run scripts, driver logs, thermal log).
- **Reduce.** `--v1-raw` adds `v2_vs_v1` (fixed counts per v1 mechanism, regressions, changed prints),
  and `--ids-file` restricts the reduction to a request-id list:

      python tools/measure/tree_fullcorpus.py --raw /data/scmd/data/x064/full-v2/raw \
          --requests /data/scmd/data/x064/full/req/gold.all.requests.jsonl \
          --rows /home/maxbrain/ssd-scmd/scratch/v5e/ml/release-b5/text/rows.jsonl \
          --out /data/scmd/data/x064/full-v2/summary.json --v1-raw /data/scmd/data/x064/full/raw

### What v2 says about M2

On every gold proof of the v5e corpus, a printer that reads only the tree satisfies both rules. Tree →
text → tree is the identity under strict `structEq`, and every print is accepted by the kernel-mode
row check. The v1 shortfall was entirely in the printer, and each of its seven mechanisms has a
general repair rather than a per-row one. What remains open is unchanged: R1 on trees that never came
from text (mutants, wrapper-free trees, the parenthesizer) is B1's measurement.
