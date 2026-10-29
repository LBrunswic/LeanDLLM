# X-065 tree instruments: the full gold control, K6 at 2,000 rows, and the estimator identity

*Analysis, not evidence.* Written 2026-10-13 on node1, `exp/tree-train` at `63fd974`. Nothing here is
a `config/gates.toml` row. No threshold moves and no `[m]` figure is edited. The kill and refusal
bars quoted below (gold control ≥ 0.99, K6 R1 ≥ 0.99, print failures ≤ 1%) are the report-only
proposals of `doc/tree-train/workload-2026-10-12.md` §4. This is the Step 6 Lean half those
proposals ask for. The 50-target gold sample and the 200-row K6 sample in the render-merge commit
(`7a39ddd`) were validation runs. These are the full passes.

## 0. Summary

| instrument | result | bar | reading |
|---|---|---|---|
| gold control, 1,000 test targets | **accepted 997 / 1000 = 0.997** | ≥ 0.99 | PASS. The 3 rejects are the same 3 targets, with the same 3 reasons, that the flat path's [S43f] gold control rejects |
| gold control, `tree_print` failures | **0 / 1000** | ≤ 0.01 refuses | no refusal |
| gold control, `eq_p` | uncollapsed **995 / 1000 = 0.995**; modulo choice **999 / 1000 = 0.999** | reported | 1 real print difference past the choice collapse; the kernel accepts it |
| K6, 2,000 rows, `canon` arm | **R1 modulo choice 1998 / 2000 = 0.999**; uncollapsed **1979 / 2000 = 0.9895** | kill < 0.99 (D24: modulo choice) | no kill under D24. The uncollapsed reading would kill, by 0.0005 |
| K6, kernel acceptance of the prints | **1994 / 2000 = 0.997** | binding criterion of a print (R2) | 1 reject caused by the tree path (gold:442175); 5 rejects whose print equals the stored gold print |
| estimator identity (D14) | `test_tree_canvas.py` + `test_tree_objective.py`: **54 passed** (37 + 17), 0 failed | exact / 2% / negative controls must fail | all hold |

## 1. Binaries, resources, conditions

- The **tree-print** checkout was `~/scmd-bench-tree-print`, scmd-bench `exp/tree-print` at
  `67cd1bfb6545`. Its oracle binary has sha256 `0afa221c…f9ee043`. It ran `tree_print` and D24's
  syntax-mode re-parse.
- The **verifier** checkout was `~/scmd-bench-probe` at `9491050a752c`, which is [S43f]'s verifier.
  Its binary has sha256 `99bbf0e4…be29081`. It ran the kernel-mode verdicts through
  `scmd.lean.v5e_verify`.
- Both checkouts were bound by `check_pins` to the same release:
  - release `/data/scmd/scratch/v5e/ml/release-b5`;
  - `database_id` `0b031c70…aed0a`;
  - mathlib `db584cd6`;
  - Lean `v4.33.1`.
  Every output directory records both pin sets in `control.json` / `k6.json` and in
  `*.meta.json`.
- **Resources.** Each driver ran inside
  `systemd-run --user --scope --slice=treetrain.slice -- env TMPDIR=/home/maxbrain/nvme/tree-train-tmp nice -n 10 taskset -c 16-27`,
  with `PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES=`. The slice was capped at 24 GB with swap 0. Each
  pass ran `--jobs 4` Lean workers at `--cap-gb 6`. The two passes ran one after the other, so no
  more than 4 Lean jobs ran at any time. No GPU was used.
- **Interruptions.** These all fall inside the gold control's wall time. None falls inside K6's.
  - The slice owner froze `treetrain.slice` six times: 01:35:54–01:36:24, 01:49:55–01:50:10,
    01:50:40–01:50:55, 01:52:25–01:52:55 and 01:57:55–01:58:55 UTC. An earlier freeze
    (01:19:52–01:30:25) delayed the start.
  - A memory guard sent this job's process tree SIGSTOP whenever node1's MemAvailable fell below
    25 GB, and SIGCONT once it held ≥ 28 GB for 60 s. It paused the job three times: 01:49:54–01:51:44,
    01:52:24–01:53:34 and 01:57:54–01:59:44, about 290 s in all. The low points were 23 GB, caused by
    other tenants: an `scmdb build` and a lean process at 17 GB. The guard script is
    `/data/scmd/scratch/tree-train/lean/memguard.sh` and its log is `memwatch.log` beside it.
  - No request reached the 300 s per-request limit: no `timeout` status appears in either pass.
    `modules_failed` and `modules_retried` are empty in every summary.

## 2. Gold positive control: all 1,000 test targets

```
systemd-run --user --quiet --scope --slice=treetrain.slice -- env TMPDIR=/home/maxbrain/nvme/tree-train-tmp \
  nice -n 10 taskset -c 16-27 /usr/bin/time -v env PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES= \
  ~/miniconda3/envs/scmd/bin/python tools/measure/tree_gold_control.py --source sidecar --jobs 4 \
  --out /data/scmd/scratch/tree-train/lean/gold-control-full
```

**Inputs.** All other arguments were the driver's defaults:
- source `sidecar`, `/data/scmd/scratch/tree-train/sidecar`:
  - `n_cons` 587, `n_slots` 4,674;
  - vocab sha `f88228ea…646f62`;
- config `configs/pilot40m-v5e-none.toml` (arm `none`), eval load `[20261004, 0]`;
- view `545a1e67…77b38b3`;
- population `tests/fixtures/eval_populations_v5e.json` key `test1000`, with no `--limit`.

**Artifacts.** In `/data/scmd/scratch/tree-train/lean/gold-control-full/`:
- `control.json`;
- `rows.jsonl`;
- `prints.jsonl` (+ meta);
- `verdicts.jsonl` (+ meta);
- `stdout.log`, and `stderr.log`, which holds the `/usr/bin/time -v` block;
- `run.start` / `run.end`.

**Results.**

| | value |
|---|---|
| targets | 1,000 (`no_gold_tree` 0, `render_error` 0, `unresolved_holes` 0) |
| printed by `tree_print` | 1,000 / 1,000. `tree_print_failed_rate` 0.0; print failure classes: **none** (`print_failure_classes {}`; 90 guards fired; 0 bisect calls) |
| kernel verdicts | **accepted 997** (status `alpha` 989, `exact` 8), **rejected 3** (`elab_error` 3) |
| `accepted_rate` | **0.997**, PASS at 0.99; `refuse_tree_comparisons` false |
| `eq_p` uncollapsed | 995 true / 5 false = **0.995** |
| `eq_p` modulo choice (D24) | 999 / 1000 = **0.999**; 0 unknown (all 5 `eq_p`-false prints re-parsed) |
| print == the flat path's gold text at the same load | 482 / 1000 |

**Every non-accepted target.** None of the three is caused by the tree path. The flat path's [S43f]
gold control rejects exactly the same 3 targets with byte-identical reasons
(`/data/scmd/data/s43f_v1/controls/none/gold.verdicts.jsonl`: 997 accepted / 3 rejected over the same
1,000). In all three the tree print is `eq_p`-true, meaning faithful to its tree.

| const | target | module | reason (verifier) |
|---|---|---|---|
| 123733 | `CategoryTheory.Presheaf.isSheaf_iff_of_isGeneratedByOneHypercovers` | `Mathlib.CategoryTheory.Sites.Hypercover.IsSheaf` | `elab_error: unknown universe level 'CategoryTheory.Presheaf.w'` (the proof's explicit universe `.{w}` is rendered namespaced) |
| 336275 | `LinearIsometry.im_apply_eq_im_or_neg_of_re_apply_eq_re` | `Mathlib.Analysis.Complex.Isometry` | `elab_error: unexpected token 'let'; expected '|'` |
| 775895 | `mul_inv_le_one_iff` | `Mathlib.Algebra.Order.Group.Unbundled.Basic` | `elab_error: Ambiguous term trans` (`_root_.trans` vs `Trans.trans`) |

**The 5 `eq_p`-false prints.** All 5 are kernel-accepted.

- Four are equal modulo choice:
  - `Ideal.singleton_span_mem_normalizedFactors_of_mem_normalizedFactors`;
  - `MeasureTheory.exists_ne_forall_mem_nhds_pos_measure_preimage`;
  - `MeasureTheory.measurableSet_generateFrom_singleton_iff`;
  - `Multiset.isDershowitzMannaLT_of_oneStep`.
- One is not: `Ordnode.Valid'.erase_aux` (const 438223, `Mathlib.Data.Ordmap.Ordset`).
  - Its print carries the tactic-level paren `(repeat apply Ordnode.Raised.add_right)`.
  - It is probably the `Tactic.paren` class the render-merge commit records for gold:513064. That
    attribution comes from reading the print, not from a diff.

**Cost.**

| | value |
|---|---|
| wall | **1,973.8 s** (32 m 54 s), including about 290 s of memory-guard pauses and the owner's freezes |
| `tree_print` pass | 873.1 s |
| D24 re-parse | 5 texts |
| kernel verify pass | 994.6 s |
| CPU, whole process tree (`/usr/bin/time`: user 6,846.7 + sys 518.2) | **7,364.9 s** |
| CPU, verify pass alone (descendants) | 3,723.9 s |
| CPU, `treetrain.slice` cgroup delta over the run | 8,245.3 s. An upper bound only: the slice is shared |
| driver max RSS | 2.82 GB |
| module loads, `tree_print` | 653 |
| module loads, kernel verify | 653 |
| module loads, re-parse | ≤ 5 more |
| module loads, total | **1,306 + ≤ 5** |

## 3. K6: 2,000 rows, strip_all → reinflate → `tree_print`

```
systemd-run --user --quiet --scope --slice=treetrain.slice -- env TMPDIR=/home/maxbrain/nvme/tree-train-tmp \
  nice -n 10 taskset -c 16-27 /usr/bin/time -v env PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES= \
  ~/miniconda3/envs/scmd/bin/python tools/measure/tree_k6.py --arm canon --limit 2000 --seed 20261012 \
  --jobs 4 --out /data/scmd/scratch/tree-train/lean/k6-2000
```

**Inputs.**
- The `canon` arm is `reinflate(canonical(rewrite(row)))` with the built sidecar's tables.
- Rows come from the sidecar manifest's `tree_source`, `/data/scmd/data/x064/full-v2/laptop/full-stripon`.
- The draw is up to 5 rows per file: 2,000 rows over 449 modules, `rows_sha` `77f1fe35…6622`.

**Artifacts.** In `/data/scmd/scratch/tree-train/lean/k6-2000/`:
- `k6.json`;
- `rows.jsonl`;
- `prints.jsonl` (+ meta);
- `verdicts.jsonl` (+ meta);
- `stdout.log` and `stderr.log`;
- `run.start` / `run.end`.

**Results.**

| | value |
|---|---|
| printed | 2,000 / 2,000 (0 arm errors, 13 guards fired) |
| `reinflate_identity` uncollapsed / modulo choice | 0.990 (1,980) / **1.000** |
| `eq_p` uncollapsed | 1,979 / 2,000; 21 false, of which 19 are equal modulo choice after Lean's re-parse and 0 unknown |
| **R1 modulo choice (D24, the K6 figure)** | **1,998 / 2,000 = 0.999**, `kill` false |
| R1 uncollapsed | 1,979 / 2,000 = 0.9895, `kill_uncollapsed` true |
| print == stored gold print (`eq_exact`) | 0.9895 |
| `cdot_parens_lost_rows` | 0 |
| **kernel accepted** | **1,994 / 2,000 = 0.997** (`alpha` 1,980, `exact` 14, `elab_error` 6) |

**Failure classes.** Rows fall into three groups:

| reinflate identity | `eq_p` | rows |
|---|---|---|
| holds | true | 1,979 |
| fails uncollapsed, holds modulo choice | false | 20 (the D12 `choice` rows) |
| holds | false | 1 (gold:442175) |

The 21 `eq_p`-false rows, by the node kind on which the parse-back differs from `choice`:

| node kind | rows |
|---|---|
| `«term{_}»/3` (set-builder vs structure instance) | 10 |
| `Aesop.Frontend.Parser.feature__2/1` | 3 |
| `«term{}»/2` | 3 |
| `ProbabilityTheory.«term__[_]»/5` | 2 |
| `ProbabilityTheory.«term__[_\|_]»/7` | 1 |
| `ClosedSubmodule.«term_ᗮ»/2` | 1 |
| `ident extension_coe` vs `Term.proj` | 1 |

The two R1 failures that survive the choice collapse:

1. **gold:513064**, `Mathlib.Combinatorics.SimpleGraph.Triangle.Basic`.
   - Diff: `under «term_=_» … «term{_}»/3 vs choice/2`.
   - It is the row already known from the 200-row sample. The printer adds a tactic-level paren
     (`Tactic.paren`), which `eq_p`'s paren normalisation does not strip.
   - The kernel accepts it.
2. **gold:442175**, `Mathlib.NumberTheory.Padics.WithVal`.
   - Diff: `under Lean.Parser.Term.app at #[1,1,0,0,0,3,5,0]: ident extension_coe vs Lean.Parser.Term.proj/3`.
   - Re-inflation is the identity here. The loss happens in Lean's parenthesizer.
   - The print is
     `simpa [...] using! extension_coe Padic.isUniformInducing_cast_withVal (p := x₀).uniformContinuous _`.
     The parentheses around the application before `.uniformContinuous` are gone, so the projection
     now binds to `(p := x₀)`.
   - **The kernel rejects it**: `Application type mismatch`.
   - This is the one row in this pass where the tree path changes a proof's meaning. The
     parenthesizer is scmd-bench's (`exp/tree-print`), not this repo's.

**Kernel rejects.** There are 6. In 5 of them the print is byte-equal to the stored X-064 gold print
(`eq_exact` true, `eq_p` true). Strip, re-inflation and print therefore did not introduce those
failures: the same text fails under this verifier.

| row | module | reason |
|---|---|---|
| gold:442175 | `Mathlib.NumberTheory.Padics.WithVal` | `Application type mismatch` (the parenthesizer loss above; **tree path**) |
| gold:575697 | `Mathlib.AlgebraicTopology.SingularHomology.HomologyZero` | `unexpected token 'let'; expected '\|'`, the same message as the gold control's const 336275 |
| gold:570594 | `Mathlib.Combinatorics.SimpleGraph.Regularity.Bound` | `Invalid pattern: Expected a constructor or constant marked with [match_pattern]` |
| gold:570614 | `Mathlib.Combinatorics.SimpleGraph.Regularity.Bound` | same as gold:570594 |
| gold:570632 | `Mathlib.Combinatorics.SimpleGraph.Regularity.Bound` | same as gold:570594 |
| gold:570633 | `Mathlib.Combinatorics.SimpleGraph.Regularity.Bound` | same as gold:570594 |

Not checked here: whether the flat path's text verifies for these 5 rows. They are corpus-wide rows,
not test1000 targets, so [S43f]'s gold control does not cover them.

**Cost.**

| | value |
|---|---|
| wall | **862.8 s** (14 m 23 s); no pauses and no freezes |
| `tree_print` pass | 385.9 s |
| kernel verify pass | 436.4 s |
| CPU, process tree (user 3,572.7 + sys 240.1) | **3,812.9 s** |
| CPU, verify pass (descendants) | 2,006.0 s |
| CPU, slice delta | 7,447.1 s. Shared slice: other tenants' work is included |
| driver max RSS | 1.77 GB |
| module loads | 449 print + 449 verify + 21 re-parse texts = **898 + ≤ 21** |

## 4. Estimator identity (D14): the tests already in the repo

```
SCMD_TIERS=unit,cpu PYTHONNOUSERSITE=1 CUDA_VISIBLE_DEVICES= ~/miniconda3/envs/scmd/bin/python -m pytest -q \
  tests/unit/test_tree_canvas.py tests/unit/test_tree_objective.py
```

**54 passed in 25.88 s** (node1, 2026-10-13): 37 in `test_tree_canvas.py`, 17 in
`test_tree_objective.py`, 0 failed, 0 skipped, 0 deselected. They cover the workload's §3 identity
tests:

- **Exact enumeration against a context-independent stub.**
  - `test_identity_is_exact_for_every_policy` (frontier / extension / preorder);
  - `test_identity_is_exact_over_a_wider_random_population` (×3);
  - `test_identity_holds_for_the_oracle_extension_with_canvas_weights`.
- **Monte Carlo through the shipped path.**
  - `test_monte_carlo_identity_within_two_percent_at_1e5_draws` (×3);
  - `test_identity_through_the_shipped_objective` (frontier, extension).
- **Negative controls, each of which must fail the identity.**
  - `test_negative_control_fails_the_identity` (×5);
  - `test_negative_control_weights_from_the_other_policy_miss`;
  - `test_the_series_bug_is_not_the_extension_law`;
  - `test_monte_carlo_resolves_the_uniform_weights_control`.
- **The law itself.**
  - `test_extension_is_h_over_n_on_a_forest`;
  - `test_extension_is_the_uniform_linear_extension_law`;
  - `test_the_engines_draw_law_is_exactly_policy_prob`;
  - `test_pi_is_a_distribution_over_the_available_set` (×3).

## 5. What this does and does not settle

- **The tree path's gold residual is the flat path's, target for target.** The tree path accepts 997
  of the 1,000 test targets: exactly the 997 that [S43f]'s flat gold control accepts. A tree-path
  pass@k on test1000 therefore has the same 0.3% ceiling deficit as the flat path, and that deficit
  cancels in a tree-vs-flat comparison. The 3 residuals are rendering or scope issues shared with
  the flat decoder: a namespaced universe level, `let` in a statement, and an ambiguous `trans`.
- **K6 passes under D24 (0.999) and fails uncollapsed by one row (0.9895 against 0.99).**
  - 20 of the 21 uncollapsed failures are D12 `choice` rows. Of those, 19 are equal modulo choice;
    the 20th, gold:513064, differs past the collapse by a `Tactic.paren` that the kernel accepts.
  - Only gold:442175 breaks a proof that the tree path itself was responsible for: a parenthesizer
    loss on `(app (p := …)).proj`, which the kernel rejects. In this sample that is 1 row in 2,000.
  - Whether D24 is the right reading is the maintainer's ruling, recorded in the workload. This
    measurement gives both figures.
- **Not measured here.** These are the remaining X-065 rows:
  - the K10 hang fixture;
  - RNG batch independence;
  - the K = 500 vs 1,000 CPU check;
  - the legality-forbidden rate;
  - the sidecar ledger.
