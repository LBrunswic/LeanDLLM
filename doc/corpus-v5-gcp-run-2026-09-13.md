# corpus_v5 P2M extraction on GCP — run record, 2026-09-13

One job: `scmd.lean.cli extract-corpus --source flt_p2m` over 29,306 admitted P2M files, on
`v5x` (n2-highmem-80, 640 GB, us-central1-a, project `scmd-leandllm-2609`, on-demand — the
account has no preemptible quota). Everything downstream stays on node1.

Spend guards live on the box, not in anyone's memory: power off when the run ends or at 56 h,
after a final sync; a setup failure ships its log and powers off. Outputs go to
`gs://scmd-v5-flt-2609/out/` every 5 min, and node1 pulls them every 10 min
(`/data/scmd/tools/v5x-pull.sh`, cron) into `/data/scmd/corpus/v5_p2m_gcp/`, refusing an
unparseable upload and snapshotting before any shrink.

## Attempt 1 — Lake deleted mathlib (11:12Z)

The payload was unpacked as root with tar's default `--same-owner`, so every file kept node1's uid
1000. git refuses such repos as "dubious ownership"; Lake read that as an unknown remote URL,
logged `mathlib: URL has changed`, and **deleted `.lake/packages/mathlib`** to re-clone it. All
71 workers failed warmup. The pre-launch check had called `available()` and `verify_pins()` and
never invoked Lake, which is how it passed.

Fix: `tar --no-same-owner`, `git config --system safe.directory '*'`, and a pre-launch
`lake env printenv LEAN_PATH` that must succeed with the mathlib build still present afterwards.
The spend guard powered the box off 60 s after the failure.

## Attempt 2 — the REPL never saw FLT's lakefile options (11:25Z)

Setup clean, 72 workers busy. Median 370 s per file (mean 386 s over the first 55), i.e. ~11
files/min at steady state, ~44 h.

But **19 of the first 79 records were `ok=false`**, with errors a successful `lake build` rules
out: `failed to synthesize instance`, `Tactic rewrite failed`, `unsolved goals`, deterministic
`whnf` heartbeat timeouts. The cause is the same class S2 met on mathlib (`env_cache.py`'s
`MATHLIB_LEAN_OPTIONS`): the REPL elaborates a *file path*, not a lake target, so a package's
`leanOptions` never apply. FLT's lakefile sets

```
autoImplicit false
maxHeartbeats 4000000
synthInstance.maxHeartbeats 400000
backward.isDefEq.respectTransparency.types false
```

and the extractor had no path for them — the mathlib fix lives only on the verification side.

**A/B, node1, same REPL, the four fastest failing files from the run** — errors without → with the
options appended to the last import line:

| file (P2M.Sol.) | without | with |
|---|---:|---:|
| S_GoodReductionJacobian_exists_not_mem_forall_nonempty_relativ… | 18 | **0** |
| S_AlgebraicGeometry_OModulePresheaf_exists_forall_range_eq_ker… | 2 | **0** |
| S_ModularForm_etaProductEleven_transform | 1 | **0** |
| S_Deformation_adjoin_coeff_wittHom_eq_top_of_isLocalRing_carti… | 2 | **0** |

Elaboration time was equal or lower in every case.

Fix (code): `CorpusSource.lean_options` per source, and `scmd.lean.corpus.elaboration_path`,
which hands the REPL a temporary copy carrying the options on the **last import line** — no line
number moves, and the caller keeps the original text for hashes and spans. Both REPL call sites
(`extract_one`, `deps_one`) use it. mathlib's source is deliberately unchanged here.

## What this changes downstream

- Every FLT artifact extracted before this fix elaborated under Lean's defaults: the v5 pilot
  (`v5_pilot_rand`) and the running gold-control deps sample (`v5_pilot_rand_deps`). Their
  failure rates are an extractor defect, not a property of FLT, and should be re-run before any
  number from them is quoted.
- The mathlib source of corpus_v5 has the same exposure (`maxSynthPendingDepth 3` et al.). Not
  applied here: it would change mathlib records relative to corpus_v2's extraction and is its own
  decision.
