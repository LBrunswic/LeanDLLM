# Partial denoising states, Lean feedback, and the database that will hold them

**2026-09-23, node1. Report-only.** `git diff config/gates.toml` over every commit carrying this
work is empty. Nothing here is a gated measurement, no `SCOREBOARD.md` row moves, and no campaign
has been run: no GPU-hours were spent, and the only Lean spend is a ~5-minute CPU pilot over
trajectories already on disk (§8). The stage is prepared; that is all it is.

**Read this if** you are picking up the denoising-state / Lean-feedback work. The authority for the
labelling rule is `tests/fixtures/doom_predicate_prereg.json`, not this file; where the two
disagree, the fixture wins and this is the bug.

---

## 1 · What was asked, and what "prepared" means here

Two needs, one substrate. Understand the failure cases of the models trained on the complex
objectives (the P17 arms), and build the evidence base for Lean feedback in pretraining — which
`scmd/rl/reward.py:24-28` defers to "a LATER, pre-registered decision". Both want many denoising
states, each carrying Lean's reaction, queryable beside the example's corpus metadata.

The maintainer's four decisions (2026-09-22): **PostgreSQL**; a **branching tree** of states;
holes rendered as **`sorry`**; sampling on a **fleet card**. Then, 2026-09-23: *"the job now is
merely to prepare the stage for a larger evaluation/population campaign"* — so the instruments are
built and tested and **no GPU-hours and no 1M states were spent.**

## 2 · What exists now

| thing | where | state |
|---|---|---|
| partial-state renderer | `scmd/tok/render.py::render_partial`, `PartialRender` | built, 45 tests |
| codec offset map | `scmd/tok/codec.py::LayoutCodec.decode_with_map` | built, pinned to `decode` by test |
| structured Lean feedback | `scmd/lean/verify.py` — `LeanDiagnostic`, `LeanHole`, `tactic_char_spans` | **GAP-M7-003 closed** |
| the doom predicate | `scmd/lean/partial.py` — `classify`, `verify_partial` | built, 22 tests, 3 amendments |
| the database | `scmd/db/`, `tools/db/init_denoise_db.py`, `doc/denoise-database.md` | live and **empty** |
| preconditions | `tools/measure/partial_render_audit.py` | measured |
| label yield / control | `tools/measure/partial_label_yield.py` | measured |
| the corpus mirror | `corpus` / `corpus_row` / `corpus_code` / `corpus_lookup`, `tools/db/load_corpus_mirror.py` | **corpus_v5b loaded**: 698,736 rows |
| trajectory recording | `tools/measure/sampler_screen.py --record-trajectories` | built; off = byte-identical |
| the ingest | `scmd/db/frames.py`, `scmd/db/ingest.py`, `tools/db/ingest_dump.py` | built; dump, checks, branches |
| worker affinity | `scmd/lean/pool.py` — `Job.affinity` | built; `None` = unchanged |
| the pooled verifier | `tools/measure/partial_verify.py` | built; piloted (§8) |
| the branching driver | `tools/measure/branch_resample.py` | built; CPU-tested only |
| the pilot | `tests/fixtures/partial_pilot_s29.json` | measured |
| the register row | `plan/EXPERIMENTS.md` **X-055** | `CODE READY` |

Commits: `0acaa4d` (renderer) and `3bad8f2` (verifier, predicate, database); then `5de14f9`
(mirror), `9c56185` (trajectory recording), `65afe96` (ingest), `fcd833d` (pooled verifier),
`1615ff6` (branching), `315daa2` (the pilot's fixes) and the commit carrying this section.

## 3 · The four things that must not be rediscovered

**(1) The shipped sampler passes through 2.60 intermediate frames per draw, not 31.** The absorbing
identity makes the states the DISTINCT resolution steps in the live region, so there is nothing to
subsample — and a 1M-state budget needs **~385,000 draws**, which must be bought with **more
TARGETS (~6,000)**, not more steps. Serialised variants give 13.5–14.3 frames/draw and would need
~71k draws, but then the labels describe a sampler the project does not ship. Measured over the
committed `entropy-s29.jsonl` (6,400 draws), reproduced through the renderer independently of the
analysis that first reported it: `/data/scmd/data/ceiling_v1/partial-render-audit.json`.

**(2) GAP-M7-003 was six lines, and `_localise` is redundant.** `verify()` already called the REPL
with `all_tactics=True, infotree="full"` and already built `proof_start` and `LineIndex(code)`;
`verify.py:515` threw the result away into three 300-char strings. Error positions, **goal states at
every hole** and per-tactic spans were all in the first reply. Consequence not yet taken:
`scmd/eval/harness.py:995-1059`'s `_localise` re-issues the IDENTICAL command to recover a SUBSET of
that, on the failing majority of candidates. Deleting it changes what the eval harness computes, so
it was left for a separate decision.

**(3) A PREFIX OF A VALID LEAN PROOF IS NOT A VALID LEAN PROOF, and a prefix of an identifier is a
different identifier.** This is the single sentence behind both strictening amendments. Check any
fourth family against it before writing code.

**(4) `Verdict.status` is unusable as a partial-state label.** Its ladder (`verify.py:570-576`) puts
`n_sorries` above `correct`, so a frame that BOTH errors and holds holes reports `status="sorry"`
and hides the error. Read `doomed` / `feedback_valid`.

## 4 · The predicate, and the three times its own control refuted it

Gold frames make the pre-registered falsification free: a gold proof IS a completion of any frame of
itself, and it verifies, so any `doomed` there is a false positive and no model is needed.

| # | what the control found | direction |
|---|---|---|
| 1 | 6 of 36 gold frames labelled doomed. `by simp [in` + hole errors at the `[`, because the bracket list closes AFTER the hole; `obtain rfl` errors at `obtain`, whose pattern runs into the hole. **Lean reports an error at the START of the construct that failed.** Family B (parse) **WITHDRAWN**; family A re-based on `enclosing_resolved_tactic`. | stricter |
| 2 | 2.5% false positives over 160 frames, every one a truncated identifier (`Finsupp`, `Cochain`, `eq`, `Matrix.trans`). A hole begins where committed text stops and that is **not a token boundary**. `prefix_end` now backs off via `completion_safe_end`, in the RENDERER so every family inherits it. | stricter |
| 3 | The POSITIVE control failed: `by rfl <HOLE>` on a goal `rfl` cannot close reports the error in a span ending before the hole and reports **zero holes**, because the failing tactic ABORTS the block before the `sorry`. The pre-registered `n_sorries >= 1` conjunct refused the clearest evidence the instrument can produce. Removed, as redundant against amendment 1's span test. Shipped with a strictening: **every** enclosing span must end before the hole, not some — inside `first | rfl | <HOLE>` the `rfl` span ends early and fails while `first` may recover. | **WIDER** |

**The surviving families.** A — the first error sits inside a tactic whose own text ends before the
first hole, in tactic mode. C — the completion-safe PREFIX is inadmissible; costs no REPL at all and
should be run first. There is no parse family.

**Control after all three, re-run rather than inherited: false-positive rate 0.0 over 300 gold
frames**, against a pre-registered `n_min` of 200. Coverage, stated honestly: 47/300 frames produce
no tactic spans at all (Lean could not get in) and 163/300 reach their holes. **None of that
measures the fire rate on MODEL frames, which is unknown** — that the predicate CAN fire is
established separately, by the positive control.

## 5 · The database

`scmd_denoise` on node1's **PostgreSQL 18, port 5434** — not 5432, and probing the default port
answers in a way that reads exactly like "Postgres is not installed", which cost one diagnosis.
Tablespace on `/data/scmd/pg` (46 TB) rather than the root volume. Created by
`tools/db/init_denoise_db.py --create --tablespace /data/scmd/pg`; `--check` validates the DDL
against a scratch database and drops it.

Four levels: `denoise_run` → `denoise_example` → `denoise_traj` → `denoise_state` → `lean_check`.
**Trajectories are STORED and frames are DERIVED**, because `frame(s)` is a pure function of
`(y, resolved_at)`; a BRANCH is what genuinely needs a row, and `denoise_traj.parent_state_id` is
that edge. `denoise_example` carries the four seeds that make `assemble()` reproduce BASE rather
than K premise names. `corpus_row` is POSITIONAL — corpus_v5b has 995 duplicated declaration names
over 3,100 rows.

Verified against the live server, not asserted: the DDL executes, the traj/state cycle's deferred
constraint bites, a recursive CTE walks a branch to its root, and the five-way join the failure
study needs returns its row. The schema **documents itself** (`_columns`, 78 entries) and an
undocumented column raises at DDL time — which caught seven on its first run.

The table currently holds **0 rows**. The smoke data used to prove the tree was truncated.

## 6 · X-055's three named gaps — closed — and what still is not done

The three gaps this section named on the morning of 2026-09-23 are closed:

1. **Trajectories are recorded.** `sampler_screen.py --record-trajectories` adds `corpus_row`
   (positional), `ids`, `resolved_at`, `draw_seed`, `steps_taken` and `k` to every row and writes
   `screen-<arm>-provenance.json` before the first draw. It REQUIRES `--per-draw-seed` (a trajectory
   row records its own seed, and under one stream a draw has none). Off, the dump is byte-identical.
2. **The pooled verifier exists**, with `(decl, chunk <= 128)` jobs and `Job.affinity` — and with the
   half affinity alone does not buy: the `EnvCache` is attached to the session and outlives a chunk,
   and the session retires after the target's LAST chunk. Measured: exactly one header build per
   target over 365 targets (§8).
3. **The corpus mirror is loaded** — corpus_v5b, 698,736 rows, verified against the shard's own
   bytes row by row. `corpus/v5-build` had in fact already been merged; the blocker was stale.

**The decision taken the same day: mirror corpus_v5b ONLY.** No checkpoint trained on v5b exists yet
— the P17 arms trained on corpus_v2 and s29 on corpus_v2_ms32k — so every dump sampled today is
REFUSED by the ingest (`denoise_run.corpus_id` is a foreign key into `corpus`). The pilot therefore
wrote JSONL and loaded nothing. And the approved arch-family plan rebuilds as `corpus_v5b_fam`, a
different corpus_id: the loader is generic over any atlas-bearing shard for that reason.

**Still not done**, each for a stated reason:

- **A v5b-trained checkpoint to sample from.** The campaign cannot start without one.
- **Row selection over a geometry selection.** `sampler_screen` draws rows by split or pinned name;
  sampling over a `select_*.u32` waits on the arch-family plan's `data.selection` seam
  (`Runner.universe_for`). The recorded `corpus_row` is positional, so the rows are right either way.
- **`base_slots`** is left NULL: nothing interns premise names yet. The four seeds that reproduce
  BASE are stored.
- **`_localise`** (`scmd/eval/harness.py`) is still redundant with GAP-M7-003's fix. Deleting it
  changes what the eval harness computes, so it stays a separate decision.
- **The fallback's default.** It is ON because it was pre-registered; §8 measures it as nearly
  worthless on model frames. Turning it off (`--no-fallback`) is a cost decision for the campaign.

## 7 · Cautions for whoever runs the campaign

- **Sample over a GEOMETRY SELECTION, never the raw shard.** corpus_v5b is the wide superset
  (`ly=16384`) and the checkpoints were trained at `ly=384`.
- **Record `verifier_sha`, `repl_commit` and `mathlib_rev` on every row.** A change to `verify.py`
  invalidates every label it produced and without those columns the invalidation is undetectable.
- **The advisory half is large and is not a defect.** 0.254–0.319 of holes swallow a `↵n` layout
  token and silently join two lines; the predicate refuses everything at or right of the first hole,
  so that cannot produce a false `doomed`, but it is why `mean_prefix_frac_of_source` is 0.369
  (baseline) to 0.548 (E4). That fraction is the honest ceiling on what a frame can claim.
- **`sorry` is admissibility-neutral**, checked rather than assumed: 0 hits as a declared name in
  `env_names_v1.tsv`, and the four `.sorry` constants are classed ambient. An injected hole cannot
  manufacture an `outside_base` the model did not write.
- **The stop rule stands:** one verified completion from a `doomed ∧ feedback_valid` state stops the
  campaign. It is a sufficient condition or it is nothing.

## 8 · The pilot — the first measurement on MODEL frames

`tools/measure/partial_verify.py` over the committed `entropy-s29.jsonl` (s29-main150m, 200
targets), BASE joined from the s29 screen dump by declaration — and every draw of a target was
asserted to carry the same BASE, since it is a function of `(seed, epoch, row)` and not of the draw.
Two arms: `baseline`, all 8 draws; `C1_quota_over_eligible`, 2 draws. node1, 8 workers, 60 s,
fallback ON, from a CLEAN tree at `315daa2`. JSONL only (§6). Every figure below is in
`tests/fixtures/partial_pilot_s29.json`, generated from the run's own summaries by
`tools/measure/partial_pilot_fixture.py`; a test checks this section against it.

| | baseline | C1 |
|---|---|---|
| draws / targets with a frame | 1,600 / 180 | 400 / 185 |
| frames (per draw) | 4,154 (2.60) | 5,559 (13.90) |
| Lean round trips, wall | 5,102 in 140 s | 5,023 in 143 s |
| p50 / p95 / p99 latency | 95 / 519 / 3,239 ms | 95 / 326 / 2,486 ms |
| header builds per target | exactly 1 | exactly 1 |
| timeouts, RSS trips, failed jobs | 0, 0, 0 | 0, 0, 0 |
| **frames labelled `doomed ∧ feedback_valid`** | **0.234852** | **0.126129** |
| — elab-in-resolved-tactic / inadmissible-prefix | 658 / 311 | 665 / 33 |
| draws with a doomed frame whose FINAL proof verifies | **0 of 178** | **0 of 97** |
| finals verified among the OTHER draws (the control's power) | 163 / 1,422 = 0.1146 | 60 / 303 = 0.1980 |
| P(zero verified \| the label carried no information) | 3.9e-10 | 5.1e-10 |

**The predicate fires on model frames, and nothing it labelled was refuted.** This is the first
measurement of the fire rate on frames a model produced — until now only gold frames (false-positive
rate 0.0) and a positive control existed. The soundness control has POWER here: had the label been
uninformative, about 20 of the 178 baseline draws and 19 of the 97 C1 draws would have verified.
Soundness remains a universal claim that no finite control proves; what this rules out is a
predicate that is wrong often.

**The fallback is nearly worthless on model frames.** It fired on 0.977 (baseline) and 0.835 (C1) of
frames, because an elaboration error aborts the tactic block before the later holes, so the
elaborator "reaches fewer holes than were injected" almost always. It added 0.000243 and 0.003253 to
the labelled fraction at roughly one extra Lean check per frame.

**What the first run found, and what was fixed before the recorded one.** One target
(`Finset.truncatedInf_union_left`) has a header that does not elaborate on the pinned toolchain; the
first run rebuilt it on every one of its 28 frames, which caused all 23 infra errors, all five RSS
trips, and a wall time of 202 s against 140 s now. A failed header is remembered per target since
`315daa2`. That run's figures are kept in the fixture under `first_run_before_fixes`.

**The cost model holds.** 29.7–38.8 frames/s on node1's 8 workers is **7.16–9.35 hours per million
frames** with the fallback ON — the plan's "~9 h" estimate, now measured rather than projected.

