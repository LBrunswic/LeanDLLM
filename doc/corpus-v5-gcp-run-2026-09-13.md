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

## Throughput — the log's ETA is wrong in the pessimistic direction

At 200 files the extractor printed `0.05 files/s · ETA 9792.7 min` (163 h) with 53 timeouts.
Both are artefacts of the schedule: `schedule_files` runs **largest first** within each class and
interleaves one heavy file per ~3.6 light, so the first hour is the slowest files in the corpus.

What the box is actually doing (ssh, 12:39Z): 88% user CPU, **0% iowait**, 70 runnable, 293 GB of
629 used. It is CPU-bound on `Intel Xeon @ 2.80GHz` vCPUs; the same four files took a median
**2.76×** longer than on node1's i9-14900K. RAM is not the constraint on this machine.

Projection from node1's pilot time-by-size curve (15-nearest median) × 2.76, capped at
`file_timeout_for`, over all 29,306 admitted sizes: **~3,030 worker-hours, ~42 h at 72 workers.**
Ascending by size, ~80% of files are done by ~14 h and 93% by ~28 h.

So v3 runs with `--smallest-first` (new): if the 56 h cap or the credit cuts the run, what is cut
is the heavy tail, not a random 20% of everything.

## v4 — fused deps (from a peer session's review, "Lean Speedup")

`extract_one` and `deps_one` made the identical `run_file(…, infotree="full")` call and the same
`dump_module_decls` + `extract_from_reply`; `deps_one` only added `ident_atoms` + `resolve_deps`.
A separate `resolve-deps` pass is therefore a second full corpus elaboration — the same ~3,000
worker-hours — and the plan had it on node1, which is RAM-bound at 4 heavy slots and ran out of
memory on 2026-09-13 (kernel OOM-kill of a repl at 12:20:21Z).

`extract-corpus --fused-deps` writes `deps.jsonl` from the same reply. The deps record is built
immediately after `extract_from_reply`, before the problem prepend, the Lean-error lines and the
degenerate screen mutate `ex`, so it is `deps_one`'s record. Resume counts a module done only when
both files carry it.

**Equivalence, real Lean, v5x, with FLT options** — 6 P2M files (15–18 parsed pairs each):
fused `records` == plain `extract_one`, and fused deps == `deps_one`, for **6 of 6** (elapsed
excluded). Separately, deps with vs without options on 6 small files: identical 6 of 6; the two
~39 KB files that differed on node1 are being re-run (twice without options, once with) to
separate nondeterminism from an options effect.

## Per-target contexts: the same defect one layer down (fixed, not yet exercised on FLT)

`declaration_context` (which feeds `prepare_targets` → verify, `EnvCache`, the gold oracle, the
eval gate and harness), `canon_one`, `goldhyp_one` and `nearmiss_one` each inserted the hardcoded
`MATHLIB_LEAN_OPTIONS` after the imports, whatever library the target came from. For an FLT target
that is the wrong elaborator in both directions: FLT's heartbeats and defeq flag are missing, and
mathlib's `maxSynthPendingDepth 3` — which FLT's lakefile does not set — is present.

All four now take the owning source and use `env_cache.lean_options_block(src)`: mathlib's block
when the source sets no options (every pre-v5 caller, byte-identical, pinned by test), exactly the
source's own options otherwise. `prepare_targets(rows, mathlib_root, sources=)` resolves each row's
`library` to its source — file root and options — and **refuses** a non-mathlib row whose source was
not passed. `canonicalise_corpus(source=)` also fixes its `module_name_of` call, which passed no
sources.

**Still owed before any v5 gold control or verified pass@k**: the eval entry points
(`scmd/eval/{gate,smoke,agreement}.py`) call `prepare_targets(rows, mathlib_root)` with no sources.
For FLT rows that is now a loud refusal rather than a silent mathlib context — the CLI plumbing
that passes the host's sources is the remaining step.

## Timeouts are the node1-sized budget, not the files (17:57Z)

v4 at 13,900 files: 82 failures, all `timeout`, 50 of them in the hour over ~11–14 KB files. The
surviving elapsed distribution over the last 1,500 records is truncated at the budget — p50 119 s,
p95 366 s, **p98 417 s, p99 430 s** against `file_timeout_for` ≈ 441 s at that size. The formula
(300 s + 12 s/KB) was sized on node1; this CPU is 2.76× slower (throughput re-checked here: the
last 1,500 files averaged 124 s against a projected 124 s). So a timeout here is a file that would
have finished, cut.

Not fixed mid-run (a restart to save ~4% throughput). `extract-corpus --timeout-scale` is added,
and the timed-out modules get ONE redo at the end of the run with `--redo-modules <failed list>
--timeout-scale 2.76 --fused-deps`, budget permitting.

## v4 ended at 18:24Z with 14,951 files unattempted — the pool drained itself

`RUN ENDED`, 14,371 files recorded, **15,059 with no record**: 14,951 `crash — worker N unavailable:
worker N exceeded 10 FAILURE restarts` and 108 timeouts. Pool stats: 241 timeouts, 133 retries,
231 failure restarts. Two defects in `ReplPool`, both invisible on node1's population:

1. **A timeout was retried at the identical budget and both attempts counted as failure restarts.**
   On a size-sized budget a timeout is a property of the file on this CPU; it cost a second full
   budget and a restart toward the cap.
2. **A capped worker answers "unavailable" instantly and keeps pulling jobs.** One capped worker
   drained the whole remaining queue as failures in minutes while its 71 siblings were mid-file.

Fixed: `PoolConfig(retry_timeouts=, timeouts_count_as_failures=)` (defaults unchanged;
`extract-corpus --tolerate-timeouts` sets both off), and a capped worker now hands its job back and
leaves unless it is the last worker standing — the exit-on-empty and the hand-back are decided under
one lock so a requeued job cannot be stranded. The unattempted files are resumable: no record.

## The heavy tail does not fit this box, at any timeout

Projected over the 15,059 remaining files (node1 pilot curve × 2.76, the ratio re-confirmed at 1.00
over 1,500 v4 files):

| remaining | files | wall on v5x | outcome |
|---|---:|---:|---|
| < 40 KB | 8,687 | ~9 h | 137 projected timeouts |
| ≥ 40 KB | ~6,370 | 29 h at 1x budget | nearly all time out |

Raising the budget does not rescue them — 6,509 / 6,441 / 6,147 / 3,806 still projected to time out
at 1.0 / 1.5 / 2.0 / 2.76x, for 37.6 / 52.1 / 66.5 / 84.5 h. v5 therefore runs `--file-bytes-max
40000`; the heavy tail is a separate scope-and-spend decision.

## Heavy tail: stratified sample (maintainer decision, 2026-09-13 ~19:00Z)

Options put to the maintainer: stratified sample on GCP (~$100), fleet slow lane ($0, 5–9 days),
drop from corpus_v5, or the full tail on a spend beyond the credit. **Chosen: the stratified
sample.**

`tools/corpus/v5_heavy_sample.py`, seed 20260913: the 6,372 admitted heavy files (40,000–262,144 B)
sorted by (bytes, path), 10 equal-count size strata, 100 drawn per stratum — equal allocation so the
100–256 KB end is not a few dozen files; each row carries its stratum for reweighting. The draw is
committed at `tests/fixtures/v5_heavy_sample.json` and re-derives byte-identically.

Priced from the node1 pilot curve × 2.76: ~894 worker-hours → **~20 h at 44 concurrent, ~$97** at
`--timeout-scale 4` (0 projected timeouts; 236 at 3). The curve has few points above 100 KB, so the
top stratum's cost is the least certain number here. Runs after v5 with `--redo-modules`, the
repaired pool, `--tolerate-timeouts` and `--fused-deps`.

**HOLD (2026-09-13, evening).** The "Lean Speedup" peer measured ~96% of fused-extraction CPU in REPL
pretty-printing no record reads (`InfoTree.toJson` pp of every `TermInfo`; `allTactics` proof
snapshots + `ppGoals`), and a skeleton REPL build (infotree reduced to kind/stx.kind/range/isBinder,
tactics without goals/proofState) gave byte-identical fused records + deps rows at 9.7x less CPU on a
10 KB file (n=2). The heavy sample does not deploy until the peer's per-decile equivalence lands. If
it holds, the full heavy tail becomes a costed option to put back to the maintainer — and the
skeleton needs a pinned, committed REPL revision before it extracts anything, because `corpus_id`
and `verify_pins` key on the REPL commit.

## The REPL pin could not tell binaries apart (found while preparing the skeleton path)

`available()` compares `git rev-parse` in `repl_dir` against the pinned commit, and treats an
unreadable revision (`?`) as a pass. Two consequences, both live: the GCP box's REPL ships without
`.git`, so every v5x run printed `repl @ ?` and **any binary would have been accepted**; and a
skeleton build is `bbeedf3` plus a patch, so it would report the stock commit. `[lean]
repl_binary_sha256` now pins the binary itself (stock v5: `559dfbb1…`, set in `node1-v5.toml` and the
v5x host file), and `[lean] repl_skeleton = true` — which makes `run_file` send `"skeleton": true` —
is refused at load unless a digest is pinned, so a skeleton flag is always bound to the binary it was
validated on. Both inert when unset. The v5 run in flight predates the pin; its binary is the
uploaded `v5-repl.tar.zst`, built from the same tree as node1's.
