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
