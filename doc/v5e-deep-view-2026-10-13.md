# v5e deep view (`[S43h]` arm 3, `none_deep`) — build record, 2026-10-13

Status: IN PROGRESS. This file is completed by the last commit of the series on branch
`v5e/deep-view` (plan `cozy-humming-stardust` §B, §D step 4). Each commit below adds its section.

## 4a · NC-20 is checked for every cutoff policy

`audit2.audit` re-dealt the context (the `[S43e]` row `cutoff_proof_independent`, NC-20) only when
the spec's policy was `sym_total`; under any other policy the row read `true` with nothing compared.
The policy now runs in ONE place, `V5eAssembler.context()`, which `plan` deals with; the audit's
check (`audit2.context_mismatch`) re-deals through the same method from the target and a shuffled
BASE, for every policy. Test: `tests/unit/test_view_audit2_nc20.py` (passes under `sym_total` and
`p5`; bites under both when the plan-time context reads more than the cutoff is given). Inert: the
`sym_total` branch is the same call with the same arguments.

## 4b · `sym_deep`, the assembler's arm-3 plumbing, the spec keys and `deep/`

- `cutoff.sym_deep(target, base, d1, late, budget=64, total=96, seed, seed2, target_late)`: phase 1
  IS `sym_total` (same call, same seed); phase 2 is a symmetric round-robin over
  {target} ∪ BASE ∪ phase 1 of `late(r) + d1(r)` to `total`, one turn per row per round, the
  target included. `target_late = false` is the pre-registered fallback 1.
- `assemble2`: `cutoff = "sym_deep"` needs `c_total` and a shard with `deep/`; `late_of`;
  `context()` is the one place any policy runs and returns the deal with its phase-1 count
  (`Dealt.n_phase1`); `PlanV5e.n_context_deep`; a policy (policy, budget, total, late_target) that
  differs from the manifest's is refused unless `override=True`; `V5eAssembler.from_spec` is used
  at all seven constructor sites (`scmd/train/v5e.py`, `audit2` ×2, `probes2`, `oracle2`, `cli2`,
  `tools/corpus/compliance_bundle.py`) and by `shape.py`. The distractor strata match on
  `Shard2.u_len0()` — the slot WITHOUT the arm-3 companions (`deep/len0`; the whole slot on any
  other view) — so the companions move no distractor draw and the deep view's BASE equals the
  training view's load for load. (A design point the plan implied but did not spell out: without
  it, "phase 1 = 545a1e67's first 64 rows" would not hold, because the strata bucket slot length.)
- `spec2`: `[cutoff] total / late_target`, `[companions] fields / fields_max / fields_first / owner /
  instance_equations`, `[universe] depth2 / instances / parents / late`, all default OFF;
  `ViewSpec2.extensions` lists the ones on.
- `shard2`: optional `deep/` (`late_ex`, `late_u`, `len0`); an old shard has none and reads as before.
- Tests: `test_view_cutoff_deep.py` (prefix equality with `sym_total`, never BASE/target/core, stop at
  `total`, NC-20 invariance, one turn per round for the target, fallback 1, the assembler's refusals,
  `from_spec`, phase-2 cut first, `len0` strata, contract), `test_view_deep_parts.py` (spec keys,
  shard old/new).

**Inert proof, assembly half** (`tools/measure/v5e_deep/inert_assembly.py`; evidence
`/data/scmd/scratch/v5e/deep-view/inert/{old,new}.{none,lean_core}.json`, `compare.*.json`). The
training path (`V5eSource.from_host` on `pilot40m-v5e-{none,leancore}.toml`, seed 1) over the
training view 545a1e67, 2,048 seeded train rows × epochs {0, 5, 99}: 6,144 plans and 768 collated
batches (8 rows each) per arm. Old code (`~/LeanDLLM-v5e-train`, code_sha 7b301aae…) against new
(code_sha 4ed4c7a6…): **identical** for `none` (plans 22474287…, batches 9d7fe169…) and for
`lean_core` (plans d764d3de…, batches 2adbe34b…), zero differing digests.

## 4c · the builder's companions, universe extensions and `late` lists; the spec; population carry

- `build2` (all behind spec keys that default off; with them off the build is byte-identical but for
  the manifest's code sha and view_id — see the build half of the inert proof below):
  - a structure or class carries, behind `FIELD` (the width-0 line break, id **11**), its parent
    projections (subobject parents first, then the others) and its fields in declaration order,
    each once, at most `fields_max = 16` (the rest cut and counted), BEFORE its constructor
    (`fields_first`); a projection carries its structure's own view behind `OWNER` (`%proj`, id
    **1903**); an instance carries its equation lemmas behind `%eqn` where Lean gave any. Both
    markers are checked at build to encode as exactly ONE id of the fitted cst2k (`tokenizer_id`
    e0e67e4c…, V 2,560): no tokenizer change. `comp` gains bit 2 (fields) and bit 3 (owner).
  - universe extensions, one round each, counted for Article 7 (`stats.extensions`, each
    `candidates = already + new`, `new = emitted + unencodable`, folded into `Stats2.identity`):
    `depth2` (every universe row's D1 rows), `parents` (every universe structure's parent
    structures), `instances = "referenced"` (the instances and projections named by the targets'
    streams and by the universe rows' OWN views; never the reverse relation).
  - `late` lists: an example's from its TARGET stream only (NC-20), a universe row's from its own
    view, plus (with `parents`) a structure's parent structures; ranked as D1 is (fewest
    constants whose type mentions it, then id).
  - `deep/len0`: each slot's length with the pre-arm-3 companions only (the strata's length).
- `config/views/v5e-mathlibonly-b5-cst2k-deep.toml`: `…-encode.toml` with `[view] name`,
  `[cutoff] policy = "sym_deep", total = 96, late_target = true`, `[companions] fields, fields_max = 16,
  fields_first, owner, instance_equations` and `[universe] depth2, instances = "referenced",
  parents, late` — nothing else (`test_view_deep_spec.py` pins it).
- `scmd/eval/v5e_cli.py` `carry_population`: a `--population` drawn on another view is accepted only
  when the database is the same and the population rule, re-drawn on this view with the entry's own
  `n` and `seed`, gives the same `names_sha256`; the record then carries `population_carried_from`.
  Anything else is refused (`test_eval_v5e_population_carry.py`).
- Measure-tier test `test_view_build2_deep_release.py` (1,500 rows of release-b5, fitted cst2k, the
  encode spec and the deep spec built side by side): 7 passed in 5m23s on node1 — every
  `examples/*` file identical, the accounting closes with the extensions, markers 11 / 1903,
  every new segment is its constant's statement of record (print by byte, term by alpha digest),
  fields before the constructor and `len0` exact, projections carry their owner, `late` from the
  target stream, and `sym_deep` loads keep the training view's BASE and meet the contract.
- **Not yet run for 4c**: the full `unit` tier (only the 11 touched test files, 176 passed) and the
  build half of the inert proof (old spec, `--limit 20000`, old vs new code). Both are heavy and
  node1 was frozen for memory from ~04:00Z; see "Resource log".

## 4f · the run config `configs/pilot40m-v5e-nonedeep.toml`

Includes `pilot40m-v5e-none.toml` and sets `run.tier = "pilot40m-v5e-nonedeep"`, `data.shard =
"corpus_v5e_ml_view_deep"`, `data.view_id`, `data.n_examples = 161461`; model tier `pilot_v5e`
(arm `none`). `tests/unit/test_v5e_nonedeep_config.py` pins that the resolved config differs from
`none`'s in `run.tier` and `data.shard / view_id / n_examples` alone, for seeds 1 and 2;
`test_v5e_foundation_arm.py` still pins the six [S43f] run hashes. The shard link
`/data/scmd/shards/corpus_v5e_ml_view_deep -> /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-deep1`
exists on node1 (the host's shard root, as `corpus_v5e_ml_view` resolves there); other hosts need
the view copied and the same link. No host admits the tier (placement is the orchestrator's).

`data.view_id = b47d6f497cc61bbb586427499aac64dada92dec4e6d01e0b6ba1fc01511e7dfd` is DERIVED, not yet
read off a finished manifest: `view_id2(spec, tokenizer_id e0e67e4c…, code_sha c272af52…)` — the
code sha of the tree at 62bc555, which the build recorded at its start. The same computation
reproduces 545a1e67… from the encode spec and code sha 7b301aae…. The run re-derives it from the
manifest at launch and refuses a mismatch.
