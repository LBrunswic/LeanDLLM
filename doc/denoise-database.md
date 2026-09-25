# The denoising-state database

Generated from `scmd/db/schema.py`. Do not edit — a test compares the two.

Doc version 2. Text columns are capped at 2000 characters.

## `corpus`

One mirrored corpus. A `denoise_run` can only name a corpus that is here — the foreign key is what refuses an unmirrored one, rather than a join that silently returns nothing.

| column | type | unit | derived from | meaning |
|---|---|---|---|---|
| `corpus_id` | `text PRIMARY KEY` | — | — | the shard manifest's `corpus_id`, in full |
| `shard_name` | `text NOT NULL` | — | — | the shard directory's name, e.g. `corpus_v5b` |
| `n_rows` | `integer NOT NULL` | rows | — | `manifest.n_examples`; the load asserts the mirror holds exactly this many rows |
| `decls_sha256` | `text NOT NULL` | — | — | sha256 of `decls.txt`, COMPUTED at load — the manifest does not carry it — and compared with the atlas's own `_meta.decls_sha256` |
| `manifest_json` | `jsonb NOT NULL` | — | — | the shard's `manifest.json`, verbatim |
| `atlas_meta` | `jsonb NOT NULL` | — | — | `atlas.sqlite`'s `_meta`: the join witness, records/deps hashes, the commit that exported it |
| `loaded_by` | `text NOT NULL` | — | — | commit of the loader that wrote this mirror |
| `loaded_at` | `timestamptz NOT NULL DEFAULT now()` | utc | — |  |

## `corpus_row`

One row of a mirrored corpus, in `decls.txt` order — a copy of `atlas.sqlite`'s `rows`. `row` is the POSITIONAL key `denoise_example.corpus_row` joins on; quote it (`"row"`), it is an SQL keyword.

| column | type | unit | derived from | meaning |
|---|---|---|---|---|
| `corpus_id` | `text NOT NULL REFERENCES corpus` | — | — | which mirrored corpus this row belongs to |
| `row` | `integer NOT NULL` | index | — | Shard row index, 0-based, in `decls.txt` order. PRIMARY KEY. The same integer indexes `metrics.u16`, `atlas.npz` and every shard array. |
| `decl` | `text NOT NULL` | text | — | The declaration's full Lean name. NOT unique: a name declared in several places appears once per row (see `row_dup_rank`, `n_rows_same_name`). |

…plus 114 columns GENERATED from `scmd.data.corpus_db` — documented in `doc/corpus-database.md` and, inside the database, in `_columns WHERE table_name = 'corpus_row'`.

## `corpus_code`

Every integer code in `corpus_row` that is not a dictionary index — role, subject_kind, charge_basis, join_mode, the splits, every bool. Written from `scmd.data.corpus_db.CODES`, which reads the codes from `scmd.data.atlas`, the module that computes them.

| column | type | unit | derived from | meaning |
|---|---|---|---|---|
| `column_name` | `text NOT NULL` | — | — | the `corpus_row` column |
| `code` | `integer NOT NULL` | — | — | the stored value |
| `label` | `text NOT NULL` | — | — | what it means |

## `corpus_lookup`

Every dictionary-coded `corpus_row` column decoded: library, module, keyword, theory, topic, subject, solution_key. PER CORPUS, because a dictionary index means nothing outside the atlas that assigned it.

| column | type | unit | derived from | meaning |
|---|---|---|---|---|
| `corpus_id` | `text NOT NULL REFERENCES corpus` | — | — | which corpus's dictionary |
| `column_name` | `text NOT NULL` | — | — | the `corpus_row` column |
| `code` | `integer NOT NULL` | — | — | the stored index |
| `value` | `text NOT NULL` | — | — | the string it stands for |

## `checkpoint`

One trained checkpoint. The dimension the failure study slices on: `objective_json` is the `[objective]` block a run was trained under, which is what 'the complex objectives' names.

| column | type | unit | derived from | meaning |
|---|---|---|---|---|
| `checkpoint_id` | `bigserial PRIMARY KEY` | — | — | surrogate key |
| `run_id` | `text NOT NULL` | — | — | as it appears in `MetricStore`'s `run` table — the join back to the training-side store |
| `step` | `integer NOT NULL` | steps | — | optimiser step of this checkpoint |
| `config_path` | `text NOT NULL` | — | — | the config the run resolved, repo-relative |
| `arm` | `text NOT NULL` | — | — | `scmd` or `ar` — §9's matched pair |
| `objective_json` | `jsonb NOT NULL` | — | — | the resolved `[objective]` block: pad_weight, t_weight, cart_p, eos_terminator, p_tac, ptr_aux_weight. The slicing key. |
| `vocab_size` | `integer NOT NULL` | — | — | the MODEL's output vocabulary. Recorded because GAP-RUNS-016 is what happens when a run's vocab and its shard's are never compared — s18 read every pointer label as an ordinary token for 263,800 steps. |
| `params` | `bigint` | parameters | — | parameter count, if known |

## `denoise_run`

One campaign arm: a checkpoint, a sampler configuration and a corpus selection. Every state in the database descends from exactly one of these.

| column | type | unit | derived from | meaning |
|---|---|---|---|---|
| `run_uuid` | `uuid PRIMARY KEY` | — | — | chosen by the producer, so a shipped JSONL names its own run before the database has seen it |
| `checkpoint_id` | `bigint NOT NULL REFERENCES checkpoint` | — | — | which model sampled |
| `corpus_id` | `text NOT NULL REFERENCES corpus` | — | — | the shard's own `corpus_id`. A FOREIGN KEY into the mirror: a run over a corpus nobody mirrored cannot be joined to what its examples are, so the load refuses it instead of storing states that answer no question. |
| `geometry_json` | `jsonb NOT NULL` | — | — | the lt/ly/lp/k_max SELECTION this run sampled over. corpus_v5b is a WIDE superset (ly=16384) and the checkpoints were trained at ly=384, so the selection — not the shard — is the population. |
| `sampler_json` | `jsonb NOT NULL` | — | — | the frozen `SamplerConfig` |
| `variant` | `text` | — | — | a name from `scmd.eval.variants.VARIANTS`, when one applies |
| `host` | `text NOT NULL` | — | — | the machine that sampled. Not a throughput claim — see GAP-M7-008: the same checkpoint flips solved status across hosts, so sampling host is part of a state's identity. |
| `git_head` | `text NOT NULL` | — | — | commit the sampler ran from |
| `git_dirty` | `boolean NOT NULL` | — | — | whether that tree was clean. WR-123: a run-stage report that records nothing about this scores runs nobody can reproduce. |
| `started_at` | `timestamptz NOT NULL DEFAULT now()` | utc | — |  |
| `finished_at` | `timestamptz` | utc | — | NULL while the arm is live |

## `denoise_example`

One (run, corpus row, draw). Carries the SEEDS that reproduce BASE rather than BASE itself: `scmd.data.assemble.assemble` is pure in `(seed, epoch, example_id)` and `choose_k` draws K from the same, so four integers reconstruct the slot assignment exactly. Storing K premise names per row instead would be ~2.5 GB of duplicated text.

| column | type | unit | derived from | meaning |
|---|---|---|---|---|
| `example_id` | `bigserial PRIMARY KEY` | — | — | surrogate key |
| `run_uuid` | `uuid NOT NULL REFERENCES denoise_run` | — | — | the arm this example belongs to |
| `corpus_row` | `integer NOT NULL` | — | — | POSITIONAL index into the shard, never the declaration name. `decls.txt` carries 995 duplicated names over 3,100 rows on corpus_v5b, so name -> row is one-to-many and `{name: index}` is always wrong. |
| `draw` | `integer NOT NULL` | — | — | which of the arm's n draws for this row |
| `corpus_seed` | `bigint NOT NULL` | — | — | the shard's own seed |
| `seed` | `bigint NOT NULL` | — | — | assembly seed |
| `epoch` | `integer NOT NULL` | — | — | assembly epoch — the slot shuffle is per-epoch |
| `assemble_example_id` | `bigint NOT NULL` | — | — | the `example_id` `assemble()` takes. NOT this table's `example_id`: one is a surrogate key, the other is an argument to a pure function, and conflating them would silently reconstruct the wrong BASE. |
| `k` | `integer NOT NULL` | slots | — | slots this example presents |
| `base_slots` | `integer[]` | — | `the four seeds + the shard's premise pools` | interned premise ids in slot order, for querying without re-running assembly. |

## `denoise_traj`

One sampled trajectory. THE TREE EDGE lives here: `parent_state_id` is NULL for a root and names a frame for a branch resumed after Lean pruned a path. Frames are not stored — `y` and `resolved_at` reconstruct every one of them exactly.

| column | type | unit | derived from | meaning |
|---|---|---|---|---|
| `traj_id` | `bigserial PRIMARY KEY` | — | — | surrogate key |
| `example_id` | `bigint NOT NULL REFERENCES denoise_example` | — | — | the (run, corpus row, draw) this trajectory is a sample of |
| `parent_state_id` | `bigint REFERENCES denoise_state` | — | — | the frame this trajectory resumed from. NULL = a root draw. |
| `branch_round` | `integer NOT NULL DEFAULT 0` | — | — | 0 for a root; incremented per resample |
| `depth` | `integer NOT NULL DEFAULT 0` | — | `parent_state_id chain` | distance from the root, so an ancestor query has a bound without a recursive CTE. |
| `seed` | `bigint NOT NULL` | — | — | the draw's generator seed |
| `y` | `bytea NOT NULL` | — | — | final token ids, little-endian int32. `bytea` and not `integer[]` because Ly reaches 16,384 on corpus_v5b and a Postgres array carries per-element overhead. |
| `resolved_at` | `bytea NOT NULL` | — | — | step each position was finalised at, little-endian int16. With `y` this IS every frame. |
| `steps_taken` | `integer NOT NULL` | steps | — |  |
| `verified` | `boolean` | — | — | did the FINAL state verify. NULL until it has been checked. |
| `created_at` | `timestamptz NOT NULL DEFAULT now()` | utc | — |  |

## `denoise_state`

One intermediate frame. DERIVED from its trajectory and materialised only because `lean_check` must point at something joinable. Measured: the shipped sampler passes through ~2.6 of these per draw, not 31 — the states are the DISTINCT resolution steps in the live region, so there is nothing to subsample.

| column | type | unit | derived from | meaning |
|---|---|---|---|---|
| `state_id` | `bigserial PRIMARY KEY` | — | — | surrogate key |
| `traj_id` | `bigint NOT NULL REFERENCES denoise_traj` | — | — | the trajectory this frame is a pure function of |
| `step` | `integer NOT NULL` | steps | — | the resolution step this frame stands at |
| `n_masked` | `integer NOT NULL` | tokens | `traj.resolved_at at `step`` | masked positions in the live region |
| `n_resolved_live` | `integer NOT NULL` | tokens | `traj.y + traj.resolved_at at `step`` | resolved non-pad positions |
| `n_holes` | `integer NOT NULL` | holes | `traj.resolved_at at `step`` | CONTIGUOUS masked runs — what the renderer turns into `sorry`s, which is not the same as `n_masked`. |
| `first_hole_char` | `integer` | — | — | offset of the first hole in the rendered source; NULL if none |
| `prefix_end` | `integer NOT NULL` | — | — | end of the COMPLETION-INVARIANT prefix. Strictly <= `first_hole_char`: the renderer injects a separator space in front of each hole and that character is in no completion. This — not `first_hole_char` — is the boundary the doom predicate compares against. |
| `trailing_hole` | `boolean NOT NULL` | — | — | the last hole reaches the live end. True on essentially every real frame, because the pad tail is undecided until the final step. |
| `frame_sha` | `bytea NOT NULL` | — | `traj.y + traj.resolved_at at `step`` | sha256 of the frame's ids. Dedup key within a trajectory. |

## `lean_check`

One Lean check of one state. Separate from `denoise_state` because a state may be checked more than once — under the truncation fallback, or again after `verify.py` changes.

| column | type | unit | derived from | meaning |
|---|---|---|---|---|
| `check_id` | `bigserial PRIMARY KEY` | — | — | surrogate key |
| `state_id` | `bigint NOT NULL REFERENCES denoise_state` | — | — | the frame that was rendered and checked |
| `render_mode` | `text NOT NULL` | — | — | `sorry` or `truncated-fallback`. The fallback is entered when the elaborator reported fewer holes than were injected, i.e. it never reached them. |
| `source_sha` | `bytea NOT NULL` | — | — | sha256 of the Lean text. The memo key, with decl. |
| `source` | `text NOT NULL` | — | — | the Lean the REPL actually saw |
| `status` | `text NOT NULL` | — | — | `scmd.lean.verify`'s status. NOT a partial-state label: that ladder puts `n_sorries` above `correct`, so a frame that BOTH errors and holds holes reports 'sorry' and hides the error. Read `doomed`/`feedback_valid`. |
| `verified` | `boolean NOT NULL` | — | — | closed AND admissible AND axioms_ok |
| `admissible` | `boolean NOT NULL` | — | — | every library name the candidate writes is in BASE u ambient. Read over the WHOLE render, which contains our injected `sorry` — family C's `outside_base_prefix` is the sound one. |
| `correct` | `boolean NOT NULL` | — | — | the elaborator accepted it with no errors and no `sorry`. Essentially always False on a partial state, which has holes by definition. |
| `axioms_ok` | `boolean NOT NULL` | — | — | `#print axioms` stayed inside AMBIENT_V1. Defaults True on a partial check: the round trip is unreachable while `n_sorries > 0`. |
| `n_errors` | `integer NOT NULL` | messages | — | error-severity diagnostics |
| `n_holes_injected` | `integer NOT NULL` | holes | — | holes the renderer wrote |
| `n_holes_reported` | `integer NOT NULL` | holes | — | holes the elaborator reached. A LOWER BOUND on those rendered: the pinned REPL drops a term `sorry` with no expected type. |
| `first_error_char` | `integer` | — | — | proof-relative offset of the first PLACEABLE error; NULL when there is none or Lean's position could not be resolved. Never 0 as a stand-in for 'unknown' — that would read as 'before every hole' and label the row doomed. |
| `diagnostics` | `jsonb NOT NULL DEFAULT '[]'::jsonb` | — | — | every message with severity and position, bodies capped. GAP-M7-003: `verify()` used to truncate these to three 300-char strings with the positions dropped. |
| `holes` | `jsonb NOT NULL DEFAULT '[]'::jsonb` | — | — | per reached hole: position, GOAL STATE, and the REPL's `proofState` handle. The richest signal here and it costs no extra round trip. |
| `tactic_spans` | `jsonb NOT NULL DEFAULT '[]'::jsonb` | — | — | proof-relative `(start, end)` per tactic |
| `outside_base_prefix` | `text[] NOT NULL DEFAULT '{}'` | — | — | names in the PREFIX outside BASE u ambient — family C's evidence |
| `doomed` | `boolean NOT NULL` | — | — | no completion of this state verifies. Asserted ONLY when `feedback_valid`; False never means 'will complete'. |
| `feedback_valid` | `boolean NOT NULL` | — | — | a pre-registered sound family fired. False marks a row that is informative but claims nothing — every error at or right of the first hole lands here, because a `sorry` CLOSES the current goal and everything after it runs on a different one. |
| `doom_reason` | `text NOT NULL` | — | — | `parse-before-hole`, `elab-before-hole`, `inadmissible-prefix` or `none` |
| `error_kind` | `text NOT NULL` | — | — | `parse` / `elab` / `none`, derived from POSITION AND REPLY SHAPE and never from message prose — Lean's text changes between toolchains. |
| `elapsed_ms` | `integer NOT NULL` | ms | — |  |
| `decided_at` | `text NOT NULL` | — | — | `stage1` or `stage2` |
| `verifier_sha` | `text NOT NULL` | — | — | sha256 of `scmd/lean/verify.py` + `scmd/lean/partial.py`. Not decoration: a change to either invalidates every row it produced, and without this column that invalidation is undetectable. |
| `repl_commit` | `text NOT NULL` | — | — | the pinned REPL revision |
| `mathlib_rev` | `text NOT NULL` | — | — | the pinned mathlib revision |
| `checked_at` | `timestamptz NOT NULL DEFAULT now()` | utc | — |  |

