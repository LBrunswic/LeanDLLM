# Brief M2 — the v6a training view (option C), implementation surface

*Read-only survey of `orch/tt-2026-10-16` (HEAD 752154e) and `v5e/s43h-arm3`, 2026-10-19, written for
the session implementing the v6 view. Line numbers are HEAD of orch/tt unless marked `s43h:`. The
v6/gen1 branch (665ebd7) carries both lineages merged.*

Three facts shape the design:
- The view never reads a row's `ambient` field. The 500 ambient constants show up as ordinary
  reference spans, so they become holes and gold slots like any other constant.
- Splits are hard-wired to `file` and `novel_premises`.
- The repo holds a single cst2k artifact, and every view is checked against it.

## 1. The v5e build pipeline, with measured wall-clock

Driver scripts: `/data/scmd/scratch/v5e/view/logs/b5-o1/{base_pipeline.sh,final_pipeline.sh,rebuild3_pipeline.sh}`.
Each step runs under `systemd-run --user --scope -p MemoryMax=24G nice -n 10 ionice -c2 -n7 …
/usr/bin/time -v python -m scmd.data.view.cli2 …`.

Where the database is given: the `--database <release dir>` CLI argument (`cli2.py:332`); the spec's
`[view] database_id`, checked at `cli2.py:62` (`Scmdb5Layer(args.database, expect_database_id=
spec.database_id)`, refusal at `source2.py:236-238`) and at `build2.py:128-130` (NC-14);
`RELEASE.json` must bind the same id (`source2.py:239-244`). v5e: `R=/data/scmd/scratch/v5e/ml/release-b5`,
`database_id 0b031c70…`.

Stages (v5e wall / peak RSS → v6 estimate; v6 keeps 683,232 ok rows after filters vs 186,012, ≈3.7×;
v6a has 2.8× the constants, 8.4× the DAG expressions (55 GB memmapped), 3.5× the renders):

| # | stage | v5e | v6 est. |
|---|---|---|---|
| 0 | token table `scmd-probe tokens` on `import Mathlib` → `/data/scmd/scratch/v5e/tokens/tokens-mathlib.json` (v4.33.1) | — | MUST be redone for v4.34.0 + FLT + NS imports |
| 1 | stand-in view `cli2 build --spec v5e-mathlibonly-b5.toml` | 1:15:07, 7.4 GB | 5–6 h |
| 2 | `cli2 splits` (fresh) | 0:08 | s |
| 3 | `cli2 term-symbols --view <standin> --out term_streams.jsonl` | 0:21 | ~2 min |
| 4 | `tools/measure/cst2k_release.py census --db R --tokens TOK --out census --workers 8 --texts --term-streams … --view-splits <standin>/splits.json` | 1:35, 2.1 GB | 6–8 min |
| 5 | `cst2k_release.py floors`, then `base --census … --db R --tokens TOK --out <artifact> --word-floor 10` | — | min |
| 6 | base view `cli2 build --spec …-b5-cst2k.toml` (stage `symbols`) | 38:56, 7.7 GB | 2.5–4 h |
| 7 | `cli2 splits --reuse <standin>/splits.json` | 0:02 | s |
| 8 | `cli2 fit-text --spec <base spec> --view <base view> --out fit_text.txt` | 31:49, 0.6 GB | 2–2.5 h |
| 9 | `python -m scmd.tok.cst.fit --fit-text F --base <artifact> --out <fitted>` | 1:53, 3.1 GB | ~10 min, ~10 GB |
| 10 | `cst2k_release.py measure --db R --artifact … --census … --fit-text F --workers 8 --term-streams … --view-splits …` | 8:14, 9.3 GB | 35–40 min |
| 11 | **encode view** `cli2 build --spec …-encode.toml` | **1:40:01, 8.2 GB** | **6.5–8 h, 25–35 GB** (24 GB cap too small) |
| 12 | `cli2 splits --reuse`; `cli2 cores --view VE --out config/views/cores` | s | s |
| 13 | `cli2 audit --rows 20000 --opaque …`; `cli2 probes --rows 20000 --h-rows 5000`; `shape.py VE CE` | 7:43; 5:53; 0:13 | 15–25 min each |
| 14 | `cli2 oracle --jobs 2 --cap-gb 8 --heavy-cap-gb 12 --slice-cap-gb 20` (Lean) | 32:10 | same for a 2,000-row sample; P2M modules OOM gate 5 |
| 15 | population draw `v5e_cli v5e-population --final` | s | s |

Outputs (`/data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3/`): `examples/{alpha.b16, const.i64,
row.i64, module.i32, family.u8, {target,target_holes,proof,proof_holes,w,spans,d1,trefs}.{i32,off}}`,
`universe/{ids.i64, role.u8, family.u8, ncomp.i32, comp.u8, {view,view_holes,d1,trefs,segs}.{i32,off}}`,
`consts.jsonl`, `modules.txt`, `manifest.json`, `splits.json`, `audit.json`/`probes.json`/`oracle.json`.
Manifest keys: `companions`, `fallbacks`, `features`, `files{path: sha256}`, `format scmd-view/2`,
`hole_id -1`, `n_examples 178,717`, `n_universe 150,644`, `stage encode`, `stats{…}`, `tokenizer{artifact
(ABSOLUTE path), name, self_id 8, stage fitted, tokenizer_id e0e67e4c…, vocab_size 2560}`, `view{code_sha,
database_id, name, spec, view_id}` (written `build2.py:546-561`, `shard2.py:171-175`). 161,461 =
`splits.json stats.train_rows`.

## 2. Pins and restrictions to lift

**Database and spec.** New spec `[view] database_id = "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272"`
(format check `spec2.py:271-274`; NC-14 `cli2.py:62`, `build2.py:128-130` / s43h:160-162 — keep and
satisfy). `spec2.py:224 FEATURES` lacks `binder_links`, `locals_dense`, `proj_struct_refs`; naming them in
`needs` raises at `spec2.py:276-279`. v6a features: `binder_links, eqns, locals_dense, premise_rule_v3,
proj_struct_refs, relations, row_check_kernel, text_layer`; `structures` inferred from
`relations/structures.jsonl` (`source2.py:264-268`). `cli2.py:233-235` `splits --reuse` requires the same
database (fine).

**Splits.** `splits2.py:173-176 restrict` raises if any row lacks a side in the reference (a database-level
assignment gives every candidate row a side). `splits2.py:27 SPLITS = ("file","novel_premises")` hard-wired
into `assign` (:56-113), `audit` (:121-130), `restrict` (:183-184). `splits2.py:81` forces frozen rows
test-side only for `Mathlib.` modules (names from `tests/fixtures/eval_populations.json`, `cli2.py:238-239`).
`scmd/common/schemas.py:228 SPLITS = ("file","temporal","novel_premises")`; `run.py:703-709` refuses other
`data.split` names; `metrics.py:654` the same for eval keys. Hard-coded `["file"]` train sides:
`probes2.py:193`, `audit2.py:335`, `oracle2.py:101`, `cli2 cores --split file` default (`cli2.py:358`),
`shape.py`.

**Tokenizer.** `scmd/train/v5e.py:155-166 repo_cst2k_id()` reads the single `DEFAULT_DIR =
ARTIFACT_ROOT/"cst2k"` (`tok/cst/tokenizer.py:52`); `contract()` (`v5e.py:196-206`) refuses any shard whose
`tokenizer_id` differs. FIX: a v6 artifact directory (`scmd/tok/artifacts/cst2k_v6`, selected by the spec's
`[tokenizer] artifact`, `cli2.py:51`) and `repo_cst2k_id` taking the artifact named by the view/config.
`shard2.py:257-264 Shard2.tokenizer()` loads the ABSOLUTE `manifest.tokenizer.artifact` path. V rule:
`tokenizer.py:56` (`V_SMALL, V_LARGE, BASE_LIMIT = 2048, 2560, 1536`), `schemas.py:155 VOCAB_SIZES =
(2560, 16384, 32768)`; 2048 not admitted (`tok/artifacts.py:236`, `data/shard.py:77`,
`tests/fixtures/schemas_golden.json:167`). v5e base had 1,908 rows → v6 base > 1,536 → V stays 2,560.
Pins: `scmd.py:882 V5E_V_TOK`, `test_model_v5e_tiers.py:54`, `test_schemas_v5e.py:32`. cst2k CARD pins
database 0b031c70…; `test_tok_cst_release.py:29,42-93` re-derives the committed base from release-b5.

**Geometry, cores, tiers.** `scmd.py:892 V5E_INDEX_POOL = 1024`, `:907-910` (lt 1024, ly 512, lp 256,
k_max 128, n_roles 11, anchor late, slot_pack, pool_own). `ARM_OF_TIER` (`v5e.py:66-84`; s43h:66-80),
s43h `CORE_LIST_OF_ARM` (`v5e.py:83`). `resolve_arm` refuses a core list from another database
(`v5e.py:276-281`) and a length ≠ `n_core` (:270-274). `core.py:26 ARMS = ("none","lean_core","top100")`;
`cores` rewrites all three (`cli2.py:250-269`). `scmd.py:174-183` R9 index-share calibration measured on 545a1e67.

**Configs and gates.** `configs/pilot40m-v5e.toml:37,44,47`; `configs/micro-v5e.toml:19-23`;
`config/gates.toml:5529, 5593` (`test1000_population_sha`); `scmd/eval/v5e_score.py:259-266`;
`Makefile:169-187`; `/data/scmd/shards/corpus_v5e_ml_view -> …encode3`.

**Oracle and population defaults.** `cli2.py:388-390` default oracle sample
`tests/fixtures/v5e_gold_oracle_sample.json` (database-pinned, :312-313), `--scmd-bench
/home/maxbrain/scmd-bench-probe`, `--bench-spec corpora/v5e-mathlibonly.toml`. v6 needs `cli2 oracle-sample
--database <v6a>` (:292-301) and a v6 bench spec at v4.34.0. `v5e_population.py:31-39` (`FAMILIES`
print/term, `POPULATION_N 1000`, `FIXTURE tests/fixtures/eval_populations_v5e.json`).
`scmd/data/tree/build.py:613-631` defaults to that fixture.

**View code hash.** `spec.py:123-130 code_sha` hashes every `scmd/data/view/*.py` + the vendored reader.
Any view-code edit moves `code_sha`, and `v5e.identity(gate=True)` (`v5e.py:662-664`) refuses gate runs on
the v5e views from that tree. Keep v6 view work on its own lineage (v6/gen1 is that lineage).

**Hard-coded paths in geometry scripts.** `/data/scmd/scratch/v5e/train/geometry/geom_view.py`
(`sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5e-train")`), `lengths.py`, `fit_cov.py`.

## 3. Row selection

Today there is no module, family or private filter: `Scmdb5Layer.rows()` (`source2.py:439-464`) yields
every row and calls `proof_records_of` for every ok row (:449); `ViewBuilder2.example()`
(`build2.py:373-479`) refuses only by status/statement/notation/NC-11/K/tokenizer/duplicate/gold/geometry,
with Article 7 identity `Stats2.identity` (`build2.py:89-91`, raise :544-545). `Row5` (`source2.py:74-106`)
carries no `flags`, `ambient` or `name`; the kernel row `k` has `flags.private`, `module`, `name`, `const`,
`ambient`.

Measured v6a counts:

| family | rows | private | ok | uncertified | unjudged | ok & kept |
|---|---|---|---|---|---|---|
| Mathlib.** | 258,361 | 2,372 | 188,490 | 0 | 0 | 186,422 |
| P2M.Sol.** | 581,014 | 150,630 | 555,515 | 20,291 | 30 | 396,638 |
| Definitions.** | 22,838 | 944 | 19,158 | 0 | 0 | 18,241 |
| Theorems.** | 29,512 | 0 | 0 | 0 | 0 | 0 (skip) |
| NavierStokes / Euler | 42,442 | 517 | 38,364 | 0 | 0 | 37,881 |
| Init.** | 26,302 | 652 | 24,053 | 0 | 0 | 23,513 |
| Std.** | 21,357 | 226 | 20,746 | 0 | 0 | 20,537 |
| total | 981,826 | 155,341 | 846,326 | 20,291 | 30 | **683,232** |

No other module roots. Skip lists: `/data/scmd-bench/releases/v6.beta-59a84fd0825ec6e1/UNCERTIFIED.jsonl`
(20,291 lines `{"c", "module"}`, key on (c, module)); the 30 unjudged rows are `sufficiency.jsonl` lines
with `"unjudged": true`, line-aligned with `rows.jsonl` (981,826 lines) — check `target == row name`.

How to add the filters: in `Scmdb5Layer.rows()` before `proof_records_of` (`source2.py:445-449`), read
`k["module"]`, `k["flags"]["private"]`, `(k["const"], t["module"])` in the skip set, and the sufficiency
line; yield a stub `Row5` with a new refusal reason; add explicit refusals at the top of `build2.example()`
(before :377): `filter:family:<f>`, `filter:private`, `filter:uncertified`, `filter:unjudged` so Article 7
identity and `by_family` close. Spec keys (parsed in `spec2.from_dict` :309-312 `[filters]`, folded into
`view_id` via `spec.raw`): `modules = [...]` (database `select` syntax; Theorems left out),
`exclude_private = true`, `skip = {path, sha256}`, `exclude_unjudged = true`. `splits.family_of`
(`splits.py:40-44`) folds `P2M.Sol.S_*` and `Theorems.Thm_*` into `flt:<rest>`. Expected yield ≈ 683k
candidates → ~600–650k examples.

## 4. Splits

Today (`splits2.assign` :51-113): `file` holds out 5% of module families (seeded blake2b, :57-61);
`novel_premises` takes theorem-role W members rarest-first until 5% of rows are test (:62-79); frozen
Mathlib names forced test-side (:80-83); α-class closure on the statement alpha digest (:84-96);
Mann-Whitney AUC check (:97-113); rows from `split_rows(shard)` (:137-152). v5e assigned once on the
stand-in view and later views `--reuse`d via `restrict`.

`splits.json` (`scmd-view-splits/2`): `format, seed, splits[], frac{}, assignment_by_id{str(c): {split:
"train"|"test"}}, held_out_families[], held_out_premises[], frozen_rows[], stats{n_rows, test_rows{},
train_rows, closed_by_alpha_class, novel_premises_auc…, reference_n_rows}, audit{…}, assigned_on`.

Training side: `train_universe` (`v5e.py:591-610`) keeps rows train-side in every named split
(`splits2.train_rows` :190-192); `heldout_rows` (`v5e.py:612-618`) rows test-side in any named split. Both
generic over names (`v5e.py:600-606` only checks names exist in `doc["splits"]`).

Recommended five-slice design: split names `mathlib, p2m, ns_euler, init, std`, each row test in its own
slice only; `data.split = "mathlib,p2m,ns_euler,init,std"` trains on the complement; evaluation =
`heldout_rows(doc, shard, [slice])` per slice. Add the names to the whitelist (see M5 brief: a separate
`V6_SLICES` tuple, not `schemas.SPLITS`). New `splits2.assign_slices(rows, slices, seed)` recording
`slices{name: {rule, n, const_ids, names, decl_uids, names_sha256}}`, keeping α-closure (count Init/Std
α-twins pulled test-side). Init/Std otherwise train-only. Assign at the database level, by const id, over
every filtered ok row, so every later view `restrict`s without the :173 error and the fit text stays
train-only. Draw `p2m` (~500) BY `family_of` GROUP (flt: families hold sibling modules), `ns_euler`
(~250), `init` (~1,000), `std` (~1,000) with `random.Random(seed).sample(sorted(keys))`, keys = name or
`name@module` (`v5e_population.stratified_draw` :66-77).

test1000 carry-over (measured): const ids NOT stable (0/1,000 keep their id); 775 match by `decl_uid`
(16 of those private in v6a); 980 match by name, 975 ok. Rule: key the carried mathlib slice by name
(`name@module` fallback), record the decl_uid match flag, report 775/975. Commit
`tests/fixtures/eval_populations_v6.json` with one entry per slice (`names`, `const_ids` in v6a,
`names_sha256`) and a new gate key replacing `test1000_population_sha`. s43h `carry_population`
(`v5e_cli.py`) accepts only the same database.

## 5. Ambient and core

Nothing reads `rows.jsonl`'s `ambient`. `declared_ambient()` (`source2.py:334-335`) reads
`MANIFEST.boundary.ambient_constants` (500 names in v6a) and feeds NC-11 `unreferenced_occurrences`
(`build2.py:195,207,215`; `audit2.py:220,583`; `compliance._spelled_at` :518-520 skips ambient names). In
v6a the ambient constants ARE reference spans (259 of 1,198 term occurrences on the first 245 ok rows point
at an ambient id; 963,973 rows have non-empty `ambient`) → with today's code they become holes, W, slots,
pointers, and count toward K and H. Ambient constants have `type` but `value: null`; their view falls back
to the kernel term (`build2.view` :248-278). cst2k's `BaseRule.ambient` (`fit.py:61,77`) is unused.

`core_shown` (s43h): `V5eAssembler(core_shown=True)` (s43h `assemble2.py:153,197-204`): `hidden = ∅`, core
constants are gold/distractor/context; reads and writes stay core tokens `V + j` (:195-196, 249-254,
426). Gold must have a slot view (s43h :342-347; `build2 gold_unencodable` :446-448 guarantees it). Model:
`ScmdConfig.core_shown` (s43h `scmd.py:316-328`) needs `n_core > 0` and `anchor == "late"` (s43h :411,
`encoder.py:210`). Train: `from_host` passes `core_shown=mcfg.core_shown` (s43h `v5e.py:574`). No
view-format change needed.

Making the 500 ambient constants the shown static core for every v6 arm: (i) build
`config/views/cores/ambient500.json` (`scmd-view-core/1`, arm `ambient500`, constants `{name, decl_uid,
rows}`) from v6a `AMBIENT.json`/`ambient.jsonl` resolved against the v6 view's `consts.jsonl`; add `cli2
cores --recipe ambient500` modelled on s43h's `init1164` (`core.build_init_list`, s43h `core.py:98-139`);
template `foundation.json` (s43h 5410604); fix the order (AMBIENT order or train-row frequency). (ii) tiers
`V6_N_CORE = 500`, `PILOT_V6 = replace(PILOT_V5E, n_core=500, core_shown=True)` + twins for ladder/tree
rungs; map to arm `ambient500` in `ARM_OF_TIER`. (iii) refuse a v6 tier without `core_shown`. (iv) core ids
`[2560, 3060)` → V_out 3,060; exchangeable pointer mass 128/(3060+128); re-derive R9 and
`test_model_v5e_tiers.py:126-129`. (v) index tokens skip core constants (s43h `assemble2.py:426`) so H
overflow should fall — measure.

## 6. Optional fields

v6a MANIFEST features include `binder_links`, `locals_dense`, `proj_struct_refs`; `text.binder_link_counts`
{binder 5,005,883; use 9,159,728; header 10,592,249; rows 980,184}; VALIDATE passes `binder_links_whole`,
`locals_are_dense`, `locals_are_canonical`. Data on TEXT rows: `text/rows.jsonl` keys `proof_locals`,
`stmt_locals` = lists of `[s, e, binder_idx, name, is_binder]` (absent in v5e). `constants.jsonl` carries
none of these. Not carried by the view: `Row5.proof_locals` (`source2.py:99`) is derived in `_cst_inputs`
(:466-492) from `local` records and `fvar` occurrences. The vendored reader opens v6a fine (300 rows).

Schema change (opt-in `[fields] binder_links = true`): carry `t["proof_locals"]`/`t["stmt_locals"]` into
`Row5`; in `build2.example` map code-point spans to token ranges with the tactic-span tool
(`self.tok.id_offsets(psym)` + `token_ranges`, `build2.py:455-466`; `source2.token_ranges` :104-117); store
ragged arrays `examples/proof_links.{i32,off}` (`[first, last, binder_idx, is_binder]`) and `stmt_links`;
reader tolerant of absence like s43h's optional `deep/` (s43h `shard2.py:30-31`); extend
`ShardWriter.finish`'s `files` (`shard2.py:168-170`); add a `FEATURES` entry.

Tree sidecar: not a view field. `scmd-tree/1` built beside the view (`python -m scmd.data.tree.build --view
V --trees <per-module posSyntaxJson> --out …`, `tree/build.py:605-700`); indexed by example index; load guard
pins view_id, manifest sha, `const.i64`, `proof_holes` sha, tokenizer_id, splits sha, population_sha
(`tree/shard.py:7-17`). Only requirement on the view: stable example order and const ids.

## 7. Tokenizer and geometry

cst2k refit chain (node1 CPU): (a) new token table via `scmd-probe tokens` on v4.34.0 with `import
Mathlib` + FLT + NS imports in `/data/scmd/lean/library-v4.34.0/v6`; check `lex.py` ("v4.33.1's lexer
ported rule by rule") still holds; (b) stand-in v6 view, splits, term-symbols; (c) `census`; (d) `floors`,
`base --word-floor 10 --out scmd/tok/artifacts/cst2k_v6`; (e) base-stage view, `splits --reuse`, `fit-text`
(train rows in every split; target, proof and every slot segment; arm none, epoch 99, seed 0; sidecar
`comment_free_checked == n_texts`, `fit.py:278-298`); (f) `scmd.tok.cst.fit` (V by `v_rule` :211-218); (g)
`measure`.

Geometry (`/data/scmd/scratch/v5e/train/geometry/`): `fit_cov.py`, `geom_view.py VIEW N out`,
`price*.py`/`ratio.py` (hard-code V_OUT 2560, 5080 TFLOP/s), `lengths.py`. View's own: `audit2`
`target.share_over_lt` (:310), `v5e.index_overflow_frac` (:417,485), `index_overflow_share_by_H`, `v5e.H =
index.power_of_two_rule` (`audit2.py:519-526`, `index.py:216-222`); `shape.py`. Run with the `ambient500`
arm (`core_shown`): the scripts currently build `Arm("none", ())`.

Pins: spec `[geometry]` (`spec2.py:286-317`; 1024/512/256, k_max 128, buckets [16,32,64,128], index_pool
1024, `refuse`, `proof_eos`) → `manifest.view.spec`; `refuse` drives `target_over_lt`/`proof_over_ly`
(`build2.py:449-454`); model tier constants (`scmd.py:892, 907-910`); `contract()` (`v5e.py:216-229`)
view = tier for lt/ly/lp/k_max/index_pool, `max(k_buckets) == k_max`, `n_roles == 11`, encode-stage
`V_shard == V_tok` (:210-212); `_check_layout` (`v5e.py:358-367`); `n_core == len(core list)` (:270-274).

## 8. Tests and configs that pin v5e facts (add parallel `*-v6` ones; do not edit these)

`tests/unit/test_train_v5e_configs.py:39,55,62-82` (view id, n_examples, PLACEMENT per host);
`config/hosts/node1.toml:81-82`; `tests/unit/test_train_tree.py:105`; `tests/unit/test_train_v5e.py:100,
324-335, 390-406`; s43h `tests/unit/test_v5e_nonedeep_config.py`; `tests/unit/test_view_spec2.py:59-62`,
`test_view_build2_release.py:27-29`; `test_tok_cst_release.py:29,42-93`; `test_report_s43e.py:14,37`;
`test_model_v5e_tiers.py:54,126-129`; `test_schemas_v5e.py:32`, `schemas_golden.json:167`;
`test_eval_v5e_population.py`; `tests/compliance/test_database.py:120`. Fixtures
`eval_populations_v5e.json`, `v5e_gold_oracle_sample.json`, `tree_train_*`. `config/gates.toml:5529,5593`;
`Makefile:169-187`; `configs/pilot40m-v5e*.toml`, `micro-v5e.toml`; tools `tools/smoke/tree_micro.py`,
`tools/measure/tree_*.py`, `tools/v5e_draw_group.sh`, `tools/v5e_fleet_sync.sh`.

Reader risk: `Constants.__init__` (`source2.py:112-186`) parses all 2.2M lines (2.6 GB) of
`constants.jsonl` into memory; roles/kinds are all in `DB_ROLES`.
