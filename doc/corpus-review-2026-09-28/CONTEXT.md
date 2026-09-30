# CONTEXT — corpus_v5c (every agent reads this in full first; it is part of your brief)

## Where you are and the rules
- Host is **node1** (`hostname`). Note that `ssh node1` from node1 fails, and that is not a fault.
- Python: `PYTHONNOUSERSITE=1 ~/miniconda3/envs/scmd/bin/python`. Use `OMP_NUM_THREADS=4`, and
  `nice -n 10` for anything heavy.
- Run repo code from the v5c worktree, `~/LeanDLLM/.claude/worktrees/v5c`, with `PYTHONPATH` set to
  it. Its branch is `corpus/v5c-premise-boundary` @ `0fc3df9`, the code that built v5c.
- Cite code as `file:line` in that worktree.
- The constitution is on branch `corpus/constitution` @ `463377e`. Read it with
  `git -C ~/LeanDLLM show corpus/constitution:doc/corpus-constitution.md`.
- **READ-ONLY.** Do not edit any file in any repository, do not commit, do not touch `reports/` or
  `config/gates.toml`. Write only to the output path your brief names, plus scratch files under
  `/data/scmd/scratch/v5c-review/tmp/<your-name>/`.
- **No Lean, no REPL, no `lake`.** If a question needs Lean, write it as a proposed action with its
  cost.
- Keep single passes under about 20 minutes. Prefer the atlas (`atlas.npz`, `atlas.sqlite`, which
  take seconds) over full shard decodes (minutes). Other agents share this machine (94 GB RAM), so
  do not hold more than about 8 GB.

## The corpus
- **Where:** `/data/scmd/shards/corpus_v5c`, 697,393 rows, corpus_id
  `d8edcd7502f2560e53864e5f8ea995408613d3b739ee253490532574cb0e2386`. Frozen GREEN 2026-09-28 as
  `[S43c]`.
- **Documentation**, all on the v5c branch unless stated:
  - `reports/S43c-M2-dataset.{md,json}`;
  - `doc/corpus-v5-releases.md` §"v5c" and §"Phase 3";
  - `reports/gaps/S43c.json`;
  - the handoff at `/data/scmd/handoff/v5c-freeze-2026-09-28.md`.
- **Build:** built at `508d056` with `--deps-by-module`, `--pointer-rules v3`, `--resolved-refs`
  (.ilean source references define depth-1 deps), `--target-pointers`, `--ambient [inferInstance]`,
  `--require-deps-record`, `--refuse-unk` and `--refuse-unrecorded-tactic-args`.
- **Geometry:** lp 256 (name_lp 8, so a slot's rest is at most 248 tokens) · lt 8192 · ly 16384 ·
  k_max 208 · tokenizer ms16k (V = 16384).
- **Composition by atlas `role`:**
  - library (mathlib): 193,253 (27.7%);
  - solution_helper, a local lemma inside a P2M solution file: 430,695 (61.8%);
  - solution, the flagship `….solution` of a solution file: 28,313 (4.1%);
  - theorem_shim (FLT `Theorems.*`): 29,018 (4.2%);
  - definition_support (FLT `Definitions.*`): 16,114 (2.3%).
- **Composition by library:** mathlib 193,253 · flt_p2m 459,008 · flt_theorems 29,018 ·
  flt_definitions 16,114.
- **Splits (atlas):** held-out rows are split_file 35,468 · split_temporal 5,203 ·
  split_novel_premises 34,926. `is_degenerate` = 18,659.

## How a row is stored
- **Arrays:** `target.u16`, `proof.u16`, `premise.u16` (with `premise_len`), `spans` and `prov`,
  each ragged with `.off` offsets. Read them with
  `scmd.data.shard.ShardReader(path, check_geometry=False)`.
- **Pointers:** an id ≥ 16384 is a POINTER, and `id - 16384 = j` indexes the row's deps list, which
  is its BASE slot j. The target carries pointers too (`--target-pointers`).
- **Slots:** the premise array holds ONLY the gold slots (the deps, in deps order). Distractors are
  drawn at assembly and are NOT in the shard.
  - A slot's NAME is randomised per example at assembly. The shard holds the slot's rest: binders
    and type, rendered from the premise's SOURCE statement with its leading docstring and attributes
    stripped. When no record carries a type, the rest is a verified binder type from the hypothesis
    bank, `/data/scmd/data/v5c/bank_merged_v5c.jsonl`.
- **Decoding:** join `tok.decode_codec(run)` over the non-pointer runs, put a marker at each pointer,
  then call `tok.codec.decode` ONCE, with `tok = scmd.tok.pure.PureTokenizer.from_artifact("ms16k")`.
  Decoding each run separately drops the run's leading space (GAP-M4-003).
- **Provenance:** `prov` is the row's declaration ordinal in
  `/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl`, counting EVERY declaration of every line
  (the file is an 8.7 GB append log). `ShardReader.decl_ords()` gives all of them at once.
- **Deps:** the row's deps list is the record in `/data/scmd/data/v5c/deps_ilean_v5c.jsonl` keyed
  `(module, full_name)`.
- **A premise's type record:** the FIRST record in `records.jsonl` that carries its name and a
  `pp_type` (`scmd/data/cli.py` `premise_universe`).
- **Per-row metrics:**
  - `atlas.npz` and `atlas.json`: 107 columns, with the categorical ones mapped through
    `atlas.json["tables"]`;
  - `atlas.sqlite` (3 GB), including a `ref` table of 21.8M .ilean references;
  - `splits.json`.

## Already measured — cite it, do not recompute it (from `[S43c]` unless stated)
- **Gates that pass:**
  - sufficiency_frac 1.0 and leakage_count 0;
  - unk_rows 0;
  - accounting identity 703,970 = 697,393 + 6,577 refusals: unrenderable premise 3,899 · `<unk>`
    2,038 · cross-source loser 210 · aesop/grind argument 186 · over Lt 162 · over K 69 · over Ly
    12 · no source 1;
  - target pointers 6,666,982, and 94.28% of rows' targets carry at least one pointer.
- **Report-only rates:**
  - unpointed_gold_frac 0.001568 (0.371 counting proof pointers alone);
  - rows_outside_base_frac 0.003364, a lexer audit and a lower bound.
- **Rows that fail:** near_dup_frac 0.345029 and cross_library_dup_frac 0.088272 both FAIL
  `[S21]`'s 0.005 (GAP-M2-029, known, no rule yet). The compliance suite is red on Articles 1–4, and
  many of those failures are the suite lexer's own false positives (GAP-M2-035).
- **Open gaps:**
  - GAP-M2-032: the target carries proof text, 9,432 rows;
  - GAP-M2-033: the target keeps the declaration keyword and written name, 16,229 rows;
  - GAP-M2-034: constants in never-run tactic branches are spelled out;
  - GAP-M2-035: the suite's lexer.
- **Article 13** (comments are not data, committed 2026-09-28 at `463377e`):
  - 22,714 v5c rows (3.26%) carry comment text: target 271, proof 1,924, and slot occurrences
    21,829, of which 19,900 carry a doc comment;
  - ms16k was fit to whole mathlib files, of which 21.11% of characters are comments.
- **Pointer-token share per stream:** target 7.9%, proof 9.6%, slots **0%**. Slot texts spell every
  constant by name.

## Why this review exists
On 2026-09-28 the maintainer called the previous corpora v2 and v5b **"monumental failures"**, for
three reasons:
1. docstrings in the dataset;
2. the concept and theorem DAG cannot be extracted;
3. mathematical concepts are given by NAME instead of by their internal structure.

v5c is the latest corpus, frozen the same day. Judge it against those three reasons and against the
constitution's Articles:
- 1: constants are references, never names, including in a slot's own type;
- 3: BASE ⊇ the depth-1 boundary;
- 4: canonical locals (deferred to v5d);
- 12: the corpus is a declaration database with its dependency graph;
- 13: no comments.

Report the good with the same rigour as the bad.
