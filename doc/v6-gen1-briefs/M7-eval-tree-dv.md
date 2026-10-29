# Brief M7 — evaluation on v6a, the single-run rule, X-074 fixes; tree proofs (A4); dynamic vocabulary (A6)

*Read-only survey of `orch/tt-2026-10-16` (752154e) and scmd-bench (`~/scmd-bench-v2`, branches
`v6a/builder`, `lead/syntax-port`, `exp/proof-syntax`), 2026-10-19.*

## Headline
- The v5e pipeline can verify against the v6a release, but four things block a v6 run: kernel-mode
  checks cannot judge rows that v6a's `locals_dense` pass renamed; the axiom audit is very likely broken
  on Init and Std (predicted, not run); the verifier's memory caps are far too small for P2M modules;
  Init/Std held-out slices need a ruling (RULED 2026-10-19 round 2 (5): held-out Init/Std rows CAN carry
  pass@k, informative).
- Tree proofs: the per-module Lean `Syntax` dump exists only at v4.33.1 in `tree_print` mode, and renamed
  rows will fail alignment between the view's proof and the dump.
- Dynamic vocabulary: v6a supplies the database half (dense locals, binder links per text unit); it does
  not supply `where`/`let rec` helper declarations, slot-level binder links, or a capacity |D|. Q1–Q10 are
  undecided. Estimate 20–25 files, 6–9k lines incl. tests, 4–6 weeks for one person.

## PART 1 — the v5e evaluation pipeline on v6a

Subcommands registered at `scmd/eval/v5e_cli.py:802-922`; campaign layout at `:11-14`.

**Population.** `v5e-population` (`v5e_cli.py:177-191`) → `v5e_population.draw_population`
(`scmd/eval/v5e_population.py:106-132`): pool = view rows test-side in ≥1 split (:102-103); stratified by
`FAMILIES = ("print","term")` (:31), largest-remainder quotas (:50-63), `random.Random(seed)` (:66-77).
Targets keyed by NAME (`consts.jsonl` name, or `name@module` on collision, :94-96); sha = sha256 of
sorted names (:46-47); `const_ids` stored (:123) but only `v5e-floor` reads them (`v5e_cli.py:555`);
`_keys`/`rows_for` resolve by name (`v5e_cli.py:75-82`, `scmd/eval/v5e_draw.py:156-182`; refuses a key
the view lacks and a row train-side in every split). Pinned in `tests/fixtures/eval_populations_v5e.json`
(`load_fixture` :165-172), `config/gates.toml:5593 test1000_population_sha` (checked
`v5e_score.py:259-267`), the tree sidecar (`tree/build.py:774`, `tree/shard.py:73-75`). The key `test1000`
is hard-coded at `v5e_cli.py:77, :554, :674`, `v5e_population.py:169`, `build.py:627`,
`scmd/train/tree.py:58-59`. `v5e-population` also reads `tests/fixtures/eval_populations.json` heldout600
(`v5e_cli.py:181-183`).

**The [S43f] decision rule.** Text `config/gates.toml:5611-5624`; transcription `v5e_score.py:9-21`.
`decide()` (:158-184): per-seed mean gains; two-seed mean per target; `bootstrap_ci` (:146-155, percentile,
`default_rng(decision_seed)`, 10,000 resamples); `qualifies = positive_every_seed and ci_excludes_0`
(:169-174). Emitter `s43f_measurements` (:193-409): validity :212-311; complement + pass@32 :327-345; gains
:348-359 (control `NONE_ARM` :41); decision :360-377; any false validity → UNREAD, D7 stays `none`.
Gate read at `v5e_cli.py:48-50` (`"S43f"` hard-coded; `--stage` exists since s43h), `_device` reads
`draw_hosts` (:115-121).

**`v5e-verify`** (`scmd/lean/v5e_verify.py`): `--release <dir>`, `--spec`, `--scmd-bench`, `--database-id`
(`v5e_cli.py:786-799`). `check_pins` (:419-452) requires the spec workspace's `lean-toolchain` = MANIFEST
`source.toolchain` = spec `expect_toolchain`, and the `package` rev from `lake-manifest` = `source.package_rev`
= `expect_rev`. v6a at v4.34.0 PASSES with scmd-bench `corpora/v6a.toml` (workspace
`/data/scmd/lean/library-v4.34.0/v6`; `package = "v6a"` is the root, rev None = `package_rev: null`). Gap:
the four `expect_revs` are never checked (:443-449). THE CHECKOUT MUST CHANGE: [S43f] used
`~/scmd-bench-probe` @ 9491050 (oracle at v4.33.1; `scmdb/rowcheck.py:54-63 build_oracle` refuses a
toolchain mismatch); a v4.34.0 oracle is on scmd-bench main, `v6a/builder`, `lead/syntax-port`
(worktrees `~/scmd-bench-lead/{v6a-builder,syntax-port}`).

- Blocker 1 — renamed rows: v6a has `locals_dense`; kernel mode injects the stored type with the
  PRE-compaction canonical binder names (scmd-bench `docs/V6A-PLAN.md:93-97`; `lead/syntax-port` 6e56046:
  100 of 979 `Euler.EulerProof` rows fail "Unknown identifier" on the served proof; MANIFEST
  `text.compaction` rows_changed 106,836, rows_proof_changed 88,945). A model trained on served (dense)
  text writes dense names → correct proofs rejected. Options: a scmd-bench kernel mode that renames header
  binders to the unit's dense names; inverting the unit's compaction map on candidates (gate 5's
  `derive`); print mode with the served statement (faithful-render rows only). NEEDS A DECISION.
- Blocker 2 — axiom audit on Init/Std (predicted): `audit_command` (:161-181) splices
  `Lean.Elab.Command.CommandElabM` + `Lean.collectAxioms` into the module's scope; no module under Init/ or
  Std/ imports `Lean` → untagged `elab_error` → `classify` (:204-220) REJECTS every Init/Std candidate, gold
  included. Needs a gold-control run.
- Blocker 3 — memory caps: defaults cap 8 / heavy 16 / slice 24 GB (`v5e_cli.py:792-795`,
  `v5e_verify.py:477-495`); v6a elab measured P2M modules up to ~62 GB maxrss → P2M candidates bisect to
  `module_failed` → unverified → breaks `unverified_frac_max = 0.01` (`gates.toml:5610`).
- Memory risk on draws: `bare_resolvers` (`v5e_draw.py:193-218`) loads every ok text row into a dict;
  v6a `text/rows.jsonl` is 2.4 GB / 846,326 rows. Unmeasured.

**Floor battery.** `BATTERY` 15 tactics each alone (`v5e_cli.py:533-539`); `cmd_v5e_floor` :546-583;
output `floor/floor.json`; `v5e-score` defaults to it (:679). Under Init/Std the Mathlib/Aesop tactics
are unknown → lower floors by construction; the audit problem applies.

**(a) Five held-out slices — deltas.** v6a ok text rows per slice (count): mathlib 188,490 / P2M
555,515 / Definitions 19,158 / NS 38,364 / Init 24,053 / Std 20,746.
1. `v5e_population.draw_population`/`view_rows`: add a slice predicate (package in `constants.jsonl`;
   module prefix splits `lean4` into Init/Std); emit `populations.<slice>`; update `RULE`/`FORMAT`.
2. `load_fixture` (:165-172): validate every population.
3. `--population-key` in `_keys` (`v5e_cli.py:75-77`), `cmd_v5e_floor` (:553-556), `cmd_v5e_score`
   (:672-675), `tt-score`.
4. A new gate block for v6; `_gate`/`_device` hard-code "S43f" (:48-50, :117); per-slice population-sha
   map instead of the scalar `test1000_population_sha` (`v5e_score.py:259-267`).
5. One floor per slice: `floor/<slice>/floor.json` via `--floor`.
6. Scoring: `load_jobs` (:613-621) reads every job under `draws/`; two jobs for one (arm, seed) raise "two
   headline jobs" (`v5e_score.py:216-217`) → filter jobs by manifest `population_sha` or one campaign dir
   per slice.
7. Tree: `build.py:613-614, :625-630, :774`, `shard.py:73-75`, `v5e_cli.py:418-419` pin one population
   sha → a set, or membership check.
8. Make `v5e-population`'s heldout600 input optional (:181-184).

**(b) Single-run rule** (one seed; CI excludes 0 and |gain| ≥ 0.012): beside `decide()`
(`v5e_score.py:158-184`): `decide_single(...)` or `decide(..., seeds=[s], min_abs_gain=...)`. `decide`
with `seeds=[1]` already returns the single-seed mean, bootstrap CI, `ci_excludes_0`; add `abs(mean) >=
min_abs_gain` and a two-sided verdict (`qualifies` currently also requires a positive mean). Emit in the
decision block (:347-377); new gate keys `seeds = [1]`, `min_abs_gain = 0.012` (0.012 appears nowhere in
the repo — pre-register). `tt_score.parse_prereg` refuses a seed set other than its text's (`"s = (\d+)"`,
`scmd/eval/tt_score.py:202-204`).

**(c) X-074 defects.** 1. Arms keyed by name: `load_job` builds `Job(arm=str(man.get("arm")))`
(`v5e_cli.py:646`) — the view's D7 arm, `none` for both X-074 and X-066 (:432-435); headline dict keyed
`(j.arm, j.seed)` raises at `v5e_score.py:213-218`; `per_target.jsonl` column overwrites (`v5e_cli.py:703`);
gains loop treats every `none` job as control (`v5e_score.py:349-355`). Discriminators exist: `run_arm:
"ar"` (`v5e_cli.py:438`, AR branch only), `run_tier` on every job (:365; `Job.run_tier` `v5e_score.py:71`);
copy `tt_score.assign` (`tt_score.py:265-297`). 2. `v5e-ptr` refuses causal checkpoints: `cmd_v5e_ptr`
(`v5e_cli.py:587-609`) → `pointer_emission` (`v5e_draw.py:486-519`) builds `MdlmObjective` (:495) and
calls `score_positions` (:504) → `require_arm(causal=False)` raises (`objective.py:558`; :258).
`ArObjective` (:659, `terms` :732) has no `score_positions` → add a teacher-forced AR branch; also pass
`tree_vocab` to `_checkpoint` (`v5e_cli.py:600`).

**(d) l1seq selection.** A flag combination: `--syntax l1` → `DrawConfig.syntax` (`v5e_draw.py:69`;
`MODES` `scmd/model/syntax.py:82`) builds `view_grammar` per target (`v5e_draw.py:90-127, :234-236`),
passed as `grammar=` (`sample.py:578-581, :696-698, :819-825`); `--max-take-per-step 1 --early-exit` are
SamplerConfig knobs (`v5e_cli.py:459-467`; early exit at T>0 needs max_take 1, `sample.py:351-354`).
Production l1seq160: `--steps 512 --max-take-per-step 1 --syntax l1 --early-exit --compact --shared-memory
--oom-halve` (`/data/scmd/data/x064_draws/l1seq160/worker.sh`; `tools/smoke/tree_micro.py:106`).
`v5e-draw` runs on a v6 view only if it keeps the v5e layout: `view_tokenizer` (`leafcat.py:233-256`),
`V5eSource.decode` → `decode2.decode_proof` (`v5e.py:509-521`); `contract()` refuses a shard whose cst2k ≠
the repo's (`v5e.py:200-206`) → one checkout serves one cst2k. A refit tokenizer changes `view_grammar`'s
LOCAL→NAME class (`v5e_draw.py:118`) and the decoder.

## PART 2 — tree proofs (A4)

Per-row input: one `<module>.jsonl` per module from scmd-bench syntax mode; rows carry `c`, `id`,
`syntax` (`posSyntaxJson`: `["node",kind,s,e,[kids]]`/`["atom",…]`/`["ident",…]`), `src`, `proof_off`,
`refs`, `term_ranges` (`tree/build.py:80-86, :143-150`; `scmd/data/tree/syntax.py:6-11`). Printer v2
`ScmdOracle/Print.lean`, identical at 7121862 and `lead/syntax-port` 6e56046.

The v5e dump (R1 = R2 = 1.0, 186,012 rows; `/data/scmd/data/x064/full-v2/laptop-home/{full.sh,run.sh}`;
`doc/tree-fullcorpus-r1r2-2026-10-11.md:186-283`), in `~/scmd-bench-tree` (`exp/proof-syntax` @ 7121862):
```
python -m scmdb.syntax_shard run ~/x064/req/spec.laptop.toml --requests ~/x064/req/gold.all.requests.jsonl \
  --out-dir ~/x064/out/full-stripon --jobs 12 --allowed-cpus 0-31 --slice scmdx064.slice --slice-cap-gb 26 \
  --cap-gb 12 --heavy-cap-gb 16 --reserve-gb 4 --strip on
```
Requests from `syntax_probe make-gold <release-b5> --all` (`mode:"syntax"`, `roundtrip:true`,
`goals:"none"`); output `/data/scmd/data/x064/full-v2/laptop/full-stripon/` (7,278 files, 1.8 GB). Cost
18.75 CPU-h / 1.57 h wall at 12 jobs. Sidecar `/data/scmd/scratch/tree-train/sidecar` (178,717/178,717 ok,
432 CPU-s).

On v6a: use `~/scmd-bench-lead/syntax-port` (6e56046, v4.34.0; adds per-module `CI` (84a3aa4) and
`make-gold` takes the ORIGINAL proof for compaction-changed rows, `--served` restores the old behaviour).
It must first be rebased onto `v6a/builder` 29035ed (lacks 676d0e6 derive fix + newer `compact.py`,
`reader`, `rowcheck.py`). Commands: `make-gold /data/scmd-bench/releases/v6a-59a84fd0825ec6e1 --all --goals
none`; `syntax_shard run corpora/v6a.toml … --heavy-cap-gb ≥64 --strip on`. Cost [est]: mathlib ≈ 13–19
CPU-h; NS/Definitions/Init/Std a few CPU-h; P2M DOMINATES: 1,293 modules at 14.7 h in the elab RUNINFO
(~41 s each, max 3,864 s, ~62 GB) → ≥ ~335 CPU-h for 29,459 modules. A 50-module P2M smoke first.
Alignment: for renamed rows the dump's `src` is the original text but the view's proof is served (dense)
text → `leaves.align` refuses ~10% as `respell_mismatch` (`scmd/data/tree/leaves.py:1-12`) → rename the
tree's ident leaves through the unit's dense map, or dump with `--served`. NEEDS A DECISION.

Tree scorer: 1. `v5e-draw --sampler tree --tree-sidecar` (`v5e_cli.py:245-281, :415-455`; records are
trees, `text` null, `v5e_draw.py:290-330`); 2. render/print via scmd-bench `"mode":"tree_print"` (only
driver: `tools/smoke/tree_micro.py:441-510`, `printed_by` :507; library `scmd/lean/tree_print.py`); 3.
`v5e-verify` on the printed text; 4. `tt-score` (`v5e_cli.py:715-768`, `tt_score.py`); raw tree jobs
refused (`v5e_score.py:87-103`).

Deltas for a v6 tree view + run: port `exp/tree-print` (79cbcaf, aa33f53, 67cd1bf; TreePrint/TreeIn/
TreeEscape) from v4.33.1 to the v4.34.0 line; rebase syntax-port, run the dump, decide orig vs served; a v6
view, then `python -m scmd.data.tree.build --view <v6 view> --trees <dump> --population(s) …
--printer-commit 6e56046` (CLI `build.py:605-617`; vocabulary K = 500 refit on v6 train rows);
multi-population pins (`build.py:625-630, :774`, `shard.py:73-75`, `scmd/train/tree.py:58-59`,
`v5e_cli.py:418-419`); promote `print_tree_jobs` out of `tools/smoke` into a `scmd.eval` subcommand;
`tools/measure/tree_gold_control.py` pins the verifier at `~/scmd-bench-probe` 9491050; Part 1's blockers
apply; config `configs/pilot40m-tree*.toml` with `data.tree_sidecar` + `view_id` (model side unchanged:
`run.py:225 SOURCES`, :570-575, :812 `check_tree`; `n_cons`/`n_slots` from the sidecar, D25).

## PART 3 — dynamic vocabulary D1–D8 (A6)

Design: scmd-bench `docs/DYNAMIC-VOCABULARY.md:48-59`; change list `docs/HANDOFF-LEANDLLM-DYNAMIC-VOCABULARY.md`
(line refs to old commits d4182ec/62cc7b6). D1 one range D for every entity (no η, no pointer, no x/h
rows; kind an attribute); D2 dense numbering 0…k−1 in first-occurrence order; D3 declared before use
(`undeclared_constant` refusal); D4 one entity per id (a statement binder the proof `intro`s keeps its id);
D5 proof declarations allocate (incl. `where`/`let rec`) from `k_pre`; D6 masking respects declarations
(closure; decode may only emit declared ids or "allocate"); D7 one capacity |D| (`dynamic_capacity`); D8
order (shown entries first, each starting with its head, dependency order with per-load shuffle ties, then
target, then proof).

View must emit per row: D-ids per occurrence, `is_decl`, kind, segment, `decl_of[pos]`, the `dump2` JSONL
with batch hashes (handoff §2:285-357). Model/tokenizer side (current lines): cst2k drops 142 local rows
(`canonical_locals` `scmd/tok/cst/fit.py:79`, `base_symbols` :114; `symbols.py LOCAL_CAP` :152, overflow
:598; `encode.py:189 NEVER_ENCODED` drops `auxlocal`) → new `tokenizer_id`, V stays 2560; `contract`
(`v5e.py:169-210`) and `check_shard_vocab_contract` (`run.py:1988`) require `index_pool > 0` (`v5e.py:191-195`)
and the repo cst2k id; `IdLayout` (`assemble2.py:429-449`), `draw_injection` (`index.py:30`; :372),
`check_v5e_batch` (:456), `collate_v5e` (:503); `V5eSource.collate` (`v5e.py:393-418`) gains
`decl_of`/`is_decl`; model: `scmd.py` layout :326-345 (`k_max`/`index_pool` → `dynamic_size`), encoder
index table `encoder.py:148-161, :234`, `heads.py output_vocab` :216 and `apply_output_constraints` :244
(pointer head/v_out → D scoring + D6 mask), `noise.py atomic_units` :258 and `corrupt` :341 (closure), the
sampler, `decode2.py` (fresh names), `syntax.py`/`view_grammar`, tree `LEAF_TOKEN` locals.

v6a carries: features `binder_links`, `locals_dense`, `proj_struct_refs`, `row_check_kernel`,
`text_layer`, `eqns`, `relations`, `premise_rule_v3`; `text.binder_link_counts`, `text.compaction`;
VALIDATE `binder_links_whole`, `locals_are_dense`, `locals_are_canonical` ok; lc DB04b green;
`text/rows.jsonl` keys `after_colon, c, check, module, proof, proof_locals, raw, renamed, row, status, stmt,
stmt_locals, tags` (entries `[s,e,binder_id,name,is_binding]`, statement-binder intros linked,
`docs/BINDER-LINKS.md`); `renders.jsonl` `locals [s,e,fvar#,parts,is_prop]` + `spans`; `constants.jsonl`
`kind, role, package, refs, type_refs`; `rows.jsonl` `premises, ambient, equations`. NOT carried:
`where`/`let rec`/aux declarations as links (only module `occ prov=auxlocal` records); binder links for
slot renders; `is_prop` on `proof_locals`; any per-example numbering; a capacity
(`certify/capacity.json dynamic_capacity: null`). The vendored reader (`scmd/data/vendor/scmdb_reader.py`)
has no `locals_dense`/`binder_links` support; `source2._cst_inputs` (:466-492) builds `proof_locals` from
module records, not text-row links.

Size: ~20–25 files; ~4–6k changed/new source lines + 2–3k test lines; data+dump 5–7 d, tokenizer refit +
recert 2–3 d, model input/output + D6 6–10 d, tree adaptation 3–5 d, gates 2–3 d → ~4–6 weeks alone
(2–3 with parallel sessions), excluding the view rebuild, |D| measurement, retraining.

Undecided (maintainer): Q1 core constants static rows or D-ids; Q2 how a D-id is embedded/scored; Q4
restating [S9] permutation-invariance; Q5 out-of-context mentions vs context cut vs |D|; Q6 the dump's
entity key; Q7 |D|; Q8 numbering under any-order decoding; Q9 the 1/t weight under mask closure; Q10 order
leakage. Not raised by the handoff: decoded fresh names vs kernel-mode pre-compaction header names (same
as Part 1 blocker 1); binder links for slot/context renders; the D5 aux-declaration join on the scmd-bench
side; tree `LEAF_TOKEN`/`LEAF_CONST`; the R9 band, `[S10] tactic_atomic_frac`, the l1 grammar's NAME class
under D-ids; the single-repo-cst2k constraint (`v5e.py:200-206`).
