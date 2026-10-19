# V6 generation 1 — implementation record · 2026-10-19

> *Engineering record for the code the deck `doc/v6beta-arms-2026-10-19.md` (r3) requires, under the
> maintainer's rulings of 2026-10-19 (view = option C; stubs skipped; order A0 → A4 → A6 → A8 → A1, A7,
> A5, A2; Init/Std held-out slices carry pass@k; one seed per arm; `[curriculum]` and `--branch-from`
> authorised; "implement required code"). Branch `v6/gen1` at `~/LeanDLLM-v6`, cut from
> `orch/tt-2026-10-16` 752154e with `v5e/s43h-arm3` merged (665ebd7). Stage and experiment ids are the
> orchestrator's (ruling (3)); commits here use the next free stage ids provisionally and say so.*

## Briefs (read-only surveys this work builds on)

- `doc/v6-gen1-briefs/M2-view-port.md` — the v6a view: pipeline, pins, filters, slices, ambient core,
  optional fields, tokenizer and geometry.
- `doc/v6-gen1-briefs/M5-training-loop.md` — `[curriculum]`, `--branch-from`, `pad_norm = "content"`,
  five-slice in-loop eval.
- `doc/v6-gen1-briefs/M7-eval-tree-dv.md` — evaluation on v6a (three verifier blockers), the single-run
  rule, the X-074 fixes, the tree dump for A4, the dynamic vocabulary for A6.

## Work packages

| WP | scope | branch | gates | status |
|---|---|---|---|---|
| WP-0 | shared whitelist: `schemas.V6_SLICES`, admitted by `RunSpec.check`, `split_indices`, `EvalKey` | `v6/gen1` | everything below | this commit |
| WP-A | the v6a view (option C): `[filters]` (family, private, skip list, unjudged), database-level five-slice splits (`assign_slices`), `cst2k_v6` artifact dir + `repo_cst2k_id` by artifact, `ambient500` core recipe + `PILOT_V6` tiers (`n_core 500`, `core_shown`), optional `binder_links` fields, v6 spec, population fixture by name, `-v6` configs/tests | `v6/wp-a-view` | A0 (first launch) | IN PROGRESS on `v6/wp-a-view` (2026-10-19): code landed in four commits (filters/fields/artifact key; slices + ambient500 recipe; v6 tiers + artifact resolution; r4 configs); the stand-in build runs on node1 — `doc/v6-view-build-2026-10-19.md` is the record |
| WP-B1 | `[curriculum]` table, `PhasedIndexStream`, checkpoint phase/trigger state, held-out-triggered advance | `v6/wp-b1-curriculum` | A8 | agent |
| WP-B2 | `--branch-from` + `require_branchable` + LR-prefix check + `--stop-at-step`; `pad_norm = "content"` + graddiag scheme | `v6/wp-b2-branch-padnorm` | A7, A2 | agent |
| WP-C | in-loop eval five slices (per-slice class losses, stratified limit, `design_sha` v2); single-run rule + gate keys; X-074 fixes; per-slice populations/floors/`--population-key`; v6 gate-block scaffold | `v6/wp-c-eval` | every read | agent |
| WP-D | verifier on v6a: v4.34.0 oracle checkout + bench spec, dense-name rows (DECISION), Init/Std axiom audit (gold control), P2M memory caps; tree dump smoke (50 P2M modules) | `v6/wp-d-verify` | scoring; A4 | after WP-A's stand-in view |
| WP-E | dynamic vocabulary D1–D8 | — | A6 | NOT STARTED: ten design questions for the maintainer (M7 brief, Part 3) |

Merge order into `v6/gen1`: WP-0 → WP-A → WP-C → WP-B2 → WP-B1 → WP-D. Each WP commits with the
repo's trailers and runs `SCMD_TIERS=unit,cpu` on the files it touches plus the suites named in its brief;
the integrator runs the full unit+cpu suite before each merge.

## r4 (2026-10-19, round-3 rulings) — what WP-A applied

1. The split rule (F1): `assign_slices` enforces α-twin exclusion against every train row of every
   family and emits `cross_split_alpha_twins` (0) and `alpha_dups_within_train` as `splits.json` stats.
2. The test1000 carry (F6): by name AND statement alpha digest; `stmt_identical` per entry; the three
   counts reported in `splits.json` and the fixture.
3. The population (F5): the family list is the spec's `[filters] modules`; the stand-in is built WITH
   `Definitions.**`; both tallies are reported in the build record. The 30 unjudged rows are out.
4. The skip list (F11): sha256 folded into the view_id; `skip.note` records the gate-5 state it was
   frozen at; one list per generation.
5. Configs (F7 + D9): the WSD trunk, the 1x cooldown branch, A1, `keep_all` and `stratified` (admitted
   minimally; WP-F / WP-C supersede).
6. A1's epochs: 70.0 at 1x on the 230,472-row tally; the measured figure follows the a1 view.

## Decisions surfaced to the maintainer by this work (not taken here)

1. Verifier, renamed rows (M7 Part 1 blocker 1): kernel-mode header rename vs compaction-map inversion vs
   print mode. Until ruled, WP-D implements the compaction-map inversion on candidates (gate 5's `derive`)
   behind a flag, and reports the rate of rows it touches.
2. Tree dump text for renamed rows (M7 Part 2): original vs served (`--served`). WP-D's smoke runs both
   on 50 modules and reports alignment rates.
3. A6 dynamic vocabulary Q1–Q10 (M7 Part 3). Nothing is built until Q1 (static core rows vs D-ids),
   Q2 (embedding/scoring) and Q7 (|D|) are ruled.
4. `Definitions.**` (18,241 usable rows, 2.7%): in or out of the gen-1 population (review F5). The
   stand-in view is built with it so nothing is rebuilt either way; `n_examples` is reported both ways.
5. `pad_norm = "content"` clipping: pre-register a `clip_norm` rescale by the measured median
   `D_base/D_content`, or run the graddiag measurement first (WP-B2 ships the measurement).
