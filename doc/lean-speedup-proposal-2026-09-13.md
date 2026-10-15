# Lean pass cost — what the experiments kept, what they dropped, and what they found instead

**2026-09-13, node1.** A proposal, not a gated measurement: no `measurements.json`, no threshold. Every
figure is CPU time (`utime + stime` of the REPL process) unless marked wall, because node1 was shared
all day and wall time there measured the box (a 2.4 KB file: 328 s wall, 2.98 s CPU, olean page-in
under memory pressure). Tools: `tools/measure/lean_pass_profile.py`, `lean_pass_profile_report.py`.
Raw rows: `/data/scmd/tmp_leancost/`.

## The proposal as it started, and what happened to each part

| # | proposal (morning) | status | evidence |
|---|---|---|---|
| 1 | Pickled per-file / per-declaration env checkpoints | **DROPPED** | Unpickled envs reproduce the gold verdict 15/32 (mathlib), 17/18 (Sol). The REPL pickles constants and scopes but loses in-file instances (`failed to synthesize Quiver (CondensedMod R)`, `Star ℝ`) and in-file notation (`expected token`). |
| 2 | Chain per file for per-target passes | **KEPT, NARROWED** | arm e 12.5x (below); arms a-d: a header is cheaper than a chain; eval: no gain (1.06-1.42 targets/file). |
| 3 | Release REPL memory (gc / fresh process per header) | **KEPT** | a later header in one session retains 1.84 GB (v4.31) / 8.75 GB (v4.33.1) and costs 3-4x a fresh-process header. `cmdStates`/`proofStates` are append-only. |
| 4 | Module-system public-only imports | **UNTESTED** | not measured. |
| 5 | Fuse extraction and deps (found while reading the code) | **LANDED by the v5 session**, `c73f5d3` | 6/6 files record-identical on v5x. Halves S42's dominant Lean cost. |
| 6 | Per-target paths must take FLT `lean_options` (found while reading the code) | **LANDED by the v5 session**, `71bee86` | correctness, not speed. |
| 7 | Per-declaration infotree extraction (`chain_full`) | **DROPPED** | CPU ≈ whole-file; peak anon no lower (1.27 vs 1.27 GB); atoms/tactics differ from whole-file on 4/13 files. |
| 8 | **Skeleton REPL serialisation** (found by the extraction profile) | **NEW, VERIFIED ON 43 FILES** | 0 differing records; ≥28x all Sol, ≥57x heavy tail. See below. |

## 8. The finding that matters most: extraction pays for pretty-printing nothing reads

Profile over 13 stratified P2M/Sol files (1.1-102 KB), fresh session per mode, projected over P2M/Sol
by size stratum with a 90% bootstrap over files:

| per-file work | CPU-h over P2M/Sol | 90% interval |
|---|---:|---|
| today before `c73f5d3`: `extract_one` + `deps_one` (two elaborations) | 2,841 | 1,538 - 4,125 |
| fused (`c73f5d3`): one `run_file(allTactics, infotree="full")` + both post-processings | 1,422 | 770 - 2,064 |
| the same elaboration with neither flag | **49.6** | 42.5 - 57.8 |

The difference tracks reply size, ~2-7 s CPU per MB of JSON; a 65 KB file returns 130 MB. The REPL's
`InfoTree.toJson` pretty-prints the syntax, expression and expected type of **every** `TermInfo`, and
`allTactics` creates and retains a `ProofSnapshot` and pretty-prints goals **per tactic**
(`REPL/Lean/InfoTree/ToJson.lean`, `REPL/Main.lean:124`). The corpus consumes none of it:
`ident_atoms` reads `kind`, `stx.kind`, `stx.range`, `isBinder`; `extract_from_reply` reads kinds and
ranges (its walker's `pp` is bound to `_pp`); tactic spans read `pos`, `endPos`, `tactic`,
`usedConstants`.

**Prototype.** `/data/scmd/tools/repl-v4.33.1-skel` = the pinned v4.33.1 REPL plus a `skeleton: true`
command option (~40 lines): the infotree carries `{kind, node: {stx: {kind, range}, isBinder}, children}`
and tactics carry `goals = ""`, `proofState = null`. Absent the flag, behaviour is unchanged.

**Equivalence protocol (`skel_pair`).** The shipped fused call `extract_one(..., deps_universe=U)` runs on
the stock REPL and on the skeleton REPL in fresh sessions; the extraction record and the deps record are
compared field by field (`elapsed_s` aside) and every differing field is printed.

**Result (2026-09-14, node1): 43 files, 0 differing records.** 41 compared identical on BOTH the extraction
record and the deps record; the other 2 could not be compared because the STOCK run hit the measurement
budget (153,734 B at 7,199 s CPU; 166,393 B at 5,389 s) while the skeleton finished them in 71.5 s and 42.1 s.

| sample | files | identical / differing / stock timeout | CPU stock → skeleton, per file |
|---|---:|---|---|
| smoke | 2 | 2 / 0 / 0 | 1.0x - 9.7x |
| stratified P2M/Sol (`profile_C_skel`, seed 2) | 21 | 20 / 0 / 1 | 1.3x - 142x |
| one file per decile of `v5_heavy_sample.json` (`profile_D_skel_heavy`) | 10 | 10 / 0 / 0 | 11.3x - 194x |
| top decile median / p90 / max, and the 995 s file (`profile_E_skel_extra`, rebuilt binary) | 4 | 3 / 0 / 1 | 4.4x - 101x |
| smallest Sol file with `notation3`, `@[simps]`, `notation`, `macro`/`syntax`, `set_option … in`, `to_additive` (`profile_F_skel_macro`, rebuilt binary) | 6 | 6 / 0 / 0 | 1.2x - 15.7x |

Projections (stratified, 90% bootstrap over files; stock is a LOWER bound where it timed out):

| population | fused extraction, stock REPL | fused extraction, skeleton REPL | ratio |
|---|---:|---:|---:|
| all P2M/Sol (21-file stratified draw) | 2,385 CPU-h [1,229 - 3,666] | **84.1 CPU-h** [59.2 - 112.1] | ≥ 28x |
| the ≥40 KB tail, 6,372 files (13 files across all ten deciles) | 1,865 CPU-h [1,544 - 2,450] | **32.7 CPU-h** [28.6 - 36.8] | ≥ 57x |

The stock heavy-tail figure agrees with `964f860`'s independent ~2,070 node1-class CPU-hours. Peak
anonymous memory per fresh-session file never exceeded 2.67 GB (stock) / 2.70 GB (skeleton) up to 261 KB,
so the skeleton buys CPU, not memory, at one file per session. Why the ratio is not monotone in size:
the stock cost tracks the infotree's size (pretty-printed terms), not the source's, so a 93.6 KB file can
cost 1,901 s stock and 9.8 s skeleton while a 261 KB file costs 385 s and 87 s.

**The two edges checked by reading, not only by sampling.** (1) Ranges: stock `Syntax.toJson` and
`TacticInfo.toJson` compute `range` with the same `stx.toRange ctx` that `toSkeletonJson` calls, over the
same `.context`/`.node`/`.hole` match and the same three `Info` constructors — synthetic and position-less
syntax gets the same range either way. (2) The one asymmetry runs the safe direction: a pretty-printer
that throws fails STOCK serialisation and not skeleton's, which whole-record equality would show.

**Why it is the priority.** `964f860` scopes corpus_v5's ≥40 KB tail (6,372 files, 65% of bytes) down to
a 1,000-file sample because the full tail needs ~2,070 node1-class CPU-hours. Equality held across every
heavy decile and the top stratum, and the full tail projects to 32.7 CPU-hours on the skeleton REPL — a
corpus-composition decision the maintainer took on a cost this finding removes. Reopening it is theirs.

**What adoption would need**, not done here: the REPL pin becomes a pair (commit + patch digest), the way
`node1-v5.toml` already pins `bbeedf3` + a toolchain bump; `ReplSession.run_file` gains the flag; a test
asserts record identity on the committed fixtures; `lean_probes` confirm nothing else consumed `pp`,
`goals` or `proofState` (the verifier's repair loop and `probes.py` do read `goals`/`proofState` — they
must keep the stock serialisation, which is why this is a flag and not a replacement).

## 2. Per-target passes: chain per file where a file carries many targets

60 stratified P2M/Sol files, FLT options, `chain_plain` vs `header_env` in a FRESH process at the middle and
last declaration (the cheapest per-target baseline; `EnvCache`'s long session costs more):

| population | per-target headers | chain per file | ratio |
|---|---:|---:|---|
| arm e, 558,610 `theorem`/`lemma` targets | 1,418 CPU-h [959 - 1,904] | 113 CPU-h [71 - 169] | **12.5x** (naive 5.7 - 26.7x) |
| arms a-d, one `solution` per file | **66 CPU-h** [54 - 85] | 113 CPU-h | header wins |

Per stratum, the ratio is 3.1x (<5 KB) rising to 60.7x (>150 KB, mean 207 targets/file). Caveat: a
header's CPU is reconstructed from the chain's cumulative CPU, fitted on 105 direct probes at R² 0.372
(residual sd 12.5 s) — the per-target totals carry that uncertainty.

Earlier, smaller figures this replaces: corpus_v2 (12 mathlib files) 20.7x end-to-end; v5 (8 files, mathlib
options) ~32x. Those used a long-session per-target baseline and are kept as the provenance, not quoted.

## 3. Memory

| | v4.31 / mathlib | v4.33.1 / FLT |
|---|---|---|
| later header env in one session, retained anon | 1.84 GB | 8.75 GB |
| whole-file chain, peak anon | 0.17 GB (max 0.31) | 0.56 GB (max 1.31) |
| single fresh-session fused extraction, peak anon, files ≤ 261 KB | — | ≤ 2.67 GB stock / ≤ 2.70 GB skeleton |

The last row is an observation for the v5 session's heavy-slot sizing (`ee1091a`: 9.5-11.9 GB per heavy
worker): either those files were larger, or the workers carried earlier files' retained envs and
per-tactic proof snapshots, which the skeleton flag also stops creating.

## Ranked recommendation

1. **Skeleton serialisation for corpus extraction** — 43 files, 0 differing records; ≥28x on all of
   P2M/Sol and ≥57x on the ≥40 KB tail, whose full extraction projects to 32.7 node1 CPU-hours. That
   reopens `964f860`'s scope decision: the full 6,372-file tail on the skeleton REPL costs a small fraction
   of the 1,000-file sample on the stock one. Cherry-picked into `corpus/v5-flt` as `3b6ef34`; adoption
   stays the v5 session's and the maintainer's, after a rebuild-and-recheck on the box that will run it.
2. **Chain per file for arm e-style per-target passes; header per target where a file carries one target.**
3. **Never retain header envs across targets** — fresh process or a REPL `gc`, sized by the 8-worker rule.
4. Do not build pickled checkpoints or per-declaration extraction.
