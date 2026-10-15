# X-064 feasibility report: adversarial check of every figure, 2026-10-12

> Analysis report. Nothing here moves a config/gates.toml threshold, edits an [m] figure, or emits a report.

**Plan item:** X-064. **Host:** node1, CPUs 16–31 only (`taskset -c 16-31`), no GPU.
**Checked:** `doc/tree-proofs-feasibility-2026-10-12.md` §0–§6 and the measured statements of
`doc/tree-proofs-spec.md`, both as committed at `33630c7`.

**Method.** Every figure was recomputed from the RAW artifacts with code written for this check. None
of the committed reducers (`tools/measure/x064_m0.py`, `x064_m0_eqcompute.py`, `tree_fullcorpus.py`,
`tree_census.py`, `tree_mutants.py`, `tree_goals.py`) was imported or run. Where a definition was
needed, it was read from the artifact's own `definitions` block or the reducer's docstring and
re-implemented. The check scripts and their outputs are at
`/data/scmd/data/x064/feascheck-2026-10-12/` (outside the repo; `SHA256SUMS` beside them):

| script | raw inputs | covers |
|---|---|---|
| `m0chk.py`, `eqc.py` | `x064_draws/{m0-seq,m0-seqprefix,m0-l1seq,l1}/seed<s>/draws.jsonl` + `verdicts/seed<s>.jsonl`; `s43f_v1/draws/none/seed<s>/epoch100/draws.jsonl` + `s43f_v1/verdicts/none/seed<s>/epoch100.jsonl`; `s43f_v1/score-headline/per_target.jsonl` (floor flag only) | §1 |
| `r12.py`, `mech.py` | `x064/full-v2/raw/*/*.jsonl`, `x064/full/raw/*/*.jsonl` | §2.1 |
| `m2b.py`, `cdot.py`, `cdotc.py`, `shp.py` | `x064/m2b/v7/*.jsonl`, `x064/m2b/v1/*.jsonl`, `m2b/req/mutants.jsonl`, `full-v2/raw` | §2.2, §2.3 |
| `m1chk.py`, `m1an.py`, `dec2.py`, `arity.py`, `misc.py` | `full-v2/raw` syntax trees; `m1-inputs/v5e-ml-b5-cst2k-encode3/examples/{const.i64,proof.off}`; `eval_populations_v5e.json` | §3 |
| `m3chk.py`, `m3b.py`, `m3tok.py` | `x064/m34/out/{node1,laptop}/*.jsonl`; `m34/req/{test1000,train20k}.ids.json`; release-b5 `rows.jsonl`/`constants.jsonl`/`names.jsonl`; the cst2k card (library `Cst2k`, not the reducer) | §4 |
| `m4chk.py`, `m4g.py`, `inline_checks.py` | `m34/out/{m4,m4sup,m4nat,m4natsup}-node1`, the four laptop dirs, `m34/out/amort*-node1`, `m34/req/*.requests.jsonl` | §5, M3/M4 populations, cost model |

Percentiles are nearest-rank `s[int(q·n)]` unless stated. The bootstrap is paired per target,
10,000 resamples, `numpy.random.default_rng(20261004)`, percentile 95%.

## Counts

| verdict | rows |
|---|---|
| **reproduced** | **152** |
| **refuted** | **7** |
| **unverifiable** (needs a classifier or input this check did not re-derive) | **10** |

The refuted rows are corrected in the report and the spec in a separate commit (`S38(runs): X-064 feasibility report corrected by its adversarial check`).

**What the refutations change.** One is substantive: **M1's "met on test" reading does not hold.**
The test column's "kinds for 99.9%" (351) ranks kinds by the *test set's own* frequencies, i.e. a
vocabulary fitted to the evaluation set. Ranked by corpus frequency, which is the vocabulary that
would actually ship and the ranking the report says it uses, covering 99.9% of the test targets'
node occurrences takes **619** kinds. So the ~500-kind guide is **missed on both** populations. The
"bounded with an escape" reading and the top-500 proof coverage (0.975 corpus / 0.968 test) are
unaffected. The other six are small: a mislabelled hash, a double-counted tree total, a 1 ms
latency, a latency-ratio range that holds only at mean and median, and a "to the third decimal"
that is true to within 0.0002 only. **No guide-value reading other than M1's changes**, and the
paren verdict follows from its rates.

---

## §1 M0 (within card; populations)

| # | claim | report value | my value | verdict | method |
|---|---|---|---|---|---|
| 1 | seed 1 variants and off on the same card | node1 4090 | every manifest `draw_identity` = `node1\|cuda\|NVIDIA GeForce RTX 4090` (seq, seqprefix, l1seq, l1, [S43f] off) | reproduced | manifests' `draw_identity` |
| 2 | seed 2 variants and off on the same card | ws-rtx4090 | every seed-2 manifest = `jiaming-US-Desktop-Infinite-RS\|cuda\|NVIDIA GeForce RTX 4090`; `~/.ssh/config` `ws-rtx4090` → user `jiaming` | reproduced | manifests; ssh config |
| 3 | checkpoint | `none`, epoch 100, step 252,300 | all 10 manifests: `s43f-none-s<s>`, step 252,300, 100 epochs, temperature 0.7, batch 32 | reproduced | manifests' `checkpoint` |
| 4 | 200 targets, all in the 881-target complement | 200, 0 floor | draw target sets == `m0_targets_200.txt` (200) for seq/seqprefix/l1seq, 0 have `floor` true | reproduced | `m0chk.py` |
| 5 | targets file "sha256 `4236bd8f…`" | 4236bd8f… | `sha256sum m0_targets_200.txt` = **`140f2ee8…`**; `4236bd8f…` is the manifests' `targets_file_sha256`, which is sha256 of the newline-joined names **without** the trailing newline | **refuted** (label) | sha256sum; hashlib over joined names |
| 6 | off: 160 draws/target, 32 steps; seq/seqprefix/l1seq 200 × 32; l1 1,000 × 64 | as stated | as stated (assert every target has exactly n draws, no repeated draw index) | reproduced | `m0chk.py` |
| 7 | `n_unverified_draws = 0` everywhere | 0 | 0 draws without a verdict, every setting and off | reproduced | `m0chk.py` |
| 8 | seed 1 off mix | 0.3726 / 0.2717 / 0.3101 / 0.0457, syn 0.6442 | 0.3726 / 0.2717 / 0.3101 / 0.0457, 0.6442 | reproduced | `m0chk.py` (decode = `decode_error` or no text; parse = reason matches `^elab_error: (unexpected \|unknown tactic\|expected )`) |
| 9 | seed 1 seqprefix row | 0.4520 / 0.1116 / 0.3344 / 0.1020, syn 0.5636, Δ −0.0806 [−0.1221, −0.0399] | identical | reproduced | `m0chk.py` |
| 10 | seed 1 seq row | 0.0164 / 0.1086 / 0.7325 / 0.1425, syn 0.1250, Δ −0.5192 [−0.5584, −0.4803] | identical | reproduced | `m0chk.py` |
| 11 | seed 1 l1seq row | 0 / 0.1139 / 0.7434 / 0.1427, Δ −0.5303 [−0.5692, −0.4917] | identical | reproduced | `m0chk.py` |
| 12 | seed 1 l1 row | 0 / 0.4595 / 0.4463 / 0.0942, Δ −0.1472 [−0.1558, −0.1389], off 0.6067 | identical | reproduced | `m0chk.py` |
| 13 | seed 2 off mix | 0.4394 / 0.2366 / 0.2924 / 0.0316, 0.6760 | identical | reproduced | `m0chk.py` |
| 14 | seed 2 seqprefix row | 0.4405 / 0.1072 / 0.3753 / 0.0770, 0.5477, Δ −0.1283 [−0.1679, −0.0898] | identical | reproduced | `m0chk.py` |
| 15 | seed 2 seq row | 0.0283 / 0.1259 / 0.7264 / 0.1194, 0.1542, Δ −0.5218 [−0.5626, −0.4816] | identical | reproduced | `m0chk.py` |
| 16 | seed 2 l1seq row | 0 / 0.1400 / 0.7406 / 0.1194, Δ −0.5360 [−0.5767, −0.4959] | identical | reproduced | `m0chk.py` |
| 17 | seed 2 l1 row | 0 / 0.4676 / 0.4372 / 0.0952, Δ −0.1552 [−0.1639, −0.1467], off 0.6228 | identical | reproduced | `m0chk.py` |
| 18 | seq removes 80.6% / 77.2% of syntax failures | 0.806 / 0.772 | 0.8060 / 0.7719 (1 − mean variant / mean off) | reproduced | `m0chk.py` |
| 19 | seq removes 96% / 94% of decode and 60% / 47% of parse errors | 96 / 94, 60 / 47 | 0.956 / 0.936, 0.600 / 0.468 | reproduced | `m0chk.py` |
| 20 | tactic-as-term rate | 0.0210 → 0.0003; 0.0246 → 0.0009 | 0.0210 → 0.0003; 0.0246 → 0.0009 | reproduced | `m0chk.py` (same keyword list as the report's definition) |
| 21 | seqprefix leaves decode at 0.452 / 0.441, syn falls 8–13 points | as stated | 0.452 / 0.4405; −8.06 / −12.83 points | reproduced | `m0chk.py` |
| 22 | level 1 alone: decode 0, parse 0.254 → 0.459 (seed 1, 1,000) | 0.254 → 0.459 | off parse 0.2540, l1 0.4595 | reproduced | `m0chk.py` |
| 23 | after seq: 0.733 / 0.726 rejected for meaning; 11–13% parse | as stated | 0.7325 / 0.7264; parse 0.1086 / 0.1259 | reproduced | `m0chk.py` |
| 24 | pass@1 × 3.1 / × 3.8 (§0) | 3.1 / 3.8 | 0.1425 / 0.0457 = 3.12; 0.1194 / 0.0316 = 3.78 | reproduced | `m0chk.py` |
| 25 | §1.2 seed 1 seqprefix pass@1/8/16 Δ and CIs | +0.0563 [+0.0321, +0.0836]; +0.0653 [+0.0320, +0.1012]; +0.0658 [+0.0280, +0.1058] | identical | reproduced | `m0chk.py` (Codex 1 − C(n−c,k)/C(n,k), off n = 160) |
| 26 | §1.2 seed 1 seq | +0.0968 [+0.0647, +0.1335]; +0.0878 [+0.0511, +0.1277]; +0.0816 [+0.0425, +0.1237] | identical | reproduced | `m0chk.py` |
| 27 | §1.2 seed 2 seqprefix | +0.0454 [+0.0252, +0.0680]; +0.0661 [+0.0340, +0.1017]; +0.0726 [+0.0366, +0.1124] | identical except the pass@8 lower bound: 0.0340503 → **+0.0341** at 4 dp (the report rounded `m0.json`'s stored 0.03405 a second time) | reproduced (rounding note) | `m0chk.py` |
| 28 | §1.2 seed 2 seq | +0.0878 [+0.0553, +0.1234]; +0.0998 [+0.0607, +0.1411]; +0.1098 [+0.0657, +0.1567] | identical | reproduced | `m0chk.py` |
| 29 | "`l1seq` equals `seq` to the third decimal on every row" | equal at 3 dp | seed 1 pass@1 **0.142656 vs 0.142500** (0.143 vs 0.142 rounded); every difference ≤ 0.0002; seed 2 identical | **refuted** (minor; true to within 0.0002) | `m0chk.py`, `eqc.py` |
| 30 | level 1 alone pass@32, all 1,000 | +0.0101 [+0.0043, +0.0162]; +0.0133 [+0.0073, +0.0199] | identical | reproduced | `m0chk.py` |
| 31 | level 1 alone pass@32, 881 complement | +0.0088 [+0.0029, +0.0152]; +0.0121 [+0.0059, +0.0189] | identical | reproduced | `m0chk.py` |
| 32 | cost ratios vs off / vs seqprefix | 17.88 / 14.84 (s1); 17.59 / 15.05 (s2) | 2.6994/0.151 = 17.88, 2.6994/0.1819 = 14.84; 2.7083/0.154 = 17.59, 2.7083/0.180 = 15.05 | reproduced | manifests' `s_per_candidate` |
| 33 | 8 seq draws = 119–143 default draws | 119–143 | 8 × ratio = 118.7, 143.0, 120.4, 140.7 | reproduced | arithmetic |
| 34 | seed 1 equal compute | seq p@8 0.1808; k = 119: 0.1479, +0.0329 [−0.0098, +0.0760]; k = 128: 0.1496, +0.0312 [−0.0120, +0.0748]; k = 143: 0.1522, +0.0286 [−0.0158, +0.0729]; 20 / 12 | 0.180840; 0.1479, +0.0329 [−0.00977, +0.07600]; 0.1496, +0.0312 [−0.01199, +0.07482]; 0.1522, +0.0286 [−0.01582, +0.07286]; 20 / 12 at k = 128 | reproduced | `eqc.py` |
| 35 | seed 2 equal compute | 0.1784; k = 120: 0.1377, +0.0406 [−0.0043, +0.0866]; 128: 0.1384, +0.0400 [−0.0051, +0.0860]; 141: 0.1392, +0.0392 [−0.0062, +0.0853]; 30 / 14 | identical (to 4 dp); 30 / 14 | reproduced | `eqc.py` |
| 36 | pooled, k = 128 | +0.0356 [−0.00005, +0.0716] | +0.0356 [−0.000047, +0.071563] | reproduced | `eqc.py` (mean of the two seeds' per-target differences, then the same bootstrap) |
| 37 | `l1seq` gives the same equal-compute picture | same | seed 1 +0.0313 [−0.01197, +0.07482]; seed 2 identical to seq; pooled +0.0356 [−0.000039, +0.071577] | reproduced | `eqc.py` |
| 38 | reading: no interval excludes zero, pooled touches it | — | every lower bound < 0; pooled lower −0.00005 | reproduced (follows) | from rows 34–36 |
| 39 | no manifest records 0.19 s | none | 26 `s_per_candidate` values under `x064_draws/*` and `s43f_v1/draws/*`; none is 0.19 (nearest 0.18 / 0.1819 / 0.2132) | reproduced | grep over manifests |
| 40 | the morning report said 14×, ≈ 113, "still wins when time is matched" | as quoted | `doc/x064-morning-2026-10-12.md:48–51` says exactly that | reproduced | read |

## §2 M2 (R1/R2, mutants, paren verdict)

| # | claim | report value | my value | verdict | method |
|---|---|---|---|---|---|
| 41 | 186,012 `ok` rows in 7,278 modules; 184,127 `alpha`, 1,885 `exact` | as stated | 186,012 gold rows (0 duplicates in v2), 7,278 modules, 184,127 / 1,885 | reproduced | `r12.py` over `full-v2/raw` |
| 42 | database `0b031c70b0ae…cddaed0a` | as stated | manifests' `database_id` `0b031c70b0ae2a67…cddaed0a` | reproduced | manifests |
| 43 | v1 R1 0.994683 (185,023) | as stated | 185,023 / 186,012 = 0.994683 (`rt_syntax_equal`) | reproduced | `r12.py` over `full/raw`, first copy of 3,336 cross-host duplicates kept |
| 44 | v1 R2 0.994855 (185,055) | as stated | 185,055 (`rt_status` ∈ {alpha, exact}) | reproduced | `r12.py` |
| 45 | v1 joint 0.994683, 989 failures | as stated | 185,023 joint, 989 | reproduced | `r12.py` |
| 46 | v2 R1 = R2 = joint = 1.0, 0 failures | as stated | 186,012 / 186,012 each | reproduced | `r12.py` |
| 47 | 400 missing antiquotation formatters | 400 | 400 rows whose v1 print is empty and v2 print holds an antiquotation | reproduced | `mech.py` |
| 48 | 26 identifier escapes | 26 | 26 rows whose `«` count differs v1 → v2 | reproduced | `mech.py` |
| 49 | 553 `;` line breaks, 6 trailing separators, 2 `where`, 1 bullet, 1 `..` | 553 / 6 / 2 / 1 / 1 | the 563 remaining rows sum correctly; a `;`-bearing heuristic finds 557; the fine split needs the reducer's classifier | unverifiable | `mech.py` |
| 50 | v2 fixes all 989 with 0 regressions | 0 | v2 has 0 failures (row 46) | reproduced | `r12.py` |
| 51 | on the 989 rows the print is the same with and without SourceInfo | all | `print_strip` true on 989 / 989 | reproduced | `mech.py` |
| 52 | print byte-identical to source in 113,450 rows | 113,450 | 113,450 (`printed_identical`); 0.6099 | reproduced | `r12.py` |
| 53 | M2b: 2,000 trees, 667 / 667 / 666, 1,494 modules | as stated | 2,000 `mutate` rows in 1,494 modules; strata on `shape.nodes` `< 21 / < 50 / rest` have 61,485 / 61,965 / 62,562 rows and the draw holds 667 / 667 / 666 | reproduced | `m2b.py`, `shp.py` |
| 54 | drawn with `random.Random(20261012)` | — | the generator lives in scmd-bench-tree; two guessed procedures (shared / fresh RNG over sorted strata) reproduce 20–22 of 2,000 | unverifiable | `shp.py` |
| 55 | `id` 2,000: 1.000000 / 1.000000 | as stated | 2,000 / 2,000 both | reproduced | `m2b.py` (`eq`, `eq_p`) |
| 56 | `swap` 2,380: 0.955882 / 0.996218 | as stated | 2,275 / 2,371 of 2,380 | reproduced | `m2b.py` |
| 57 | `graft` 6,178: 0.857235 / 0.994497 | as stated | 5,296 / 6,144 | reproduced | `m2b.py` |
| 58 | `list_drop` 2,368: 0.999155 / 0.999155 | as stated | 2,366 / 2,366 | reproduced | `m2b.py` |
| 59 | `list_dup` 2,418: 0.996691 / 1.0 | as stated | 2,410 / 2,418 | reproduced | `m2b.py` |
| 60 | `strip_paren` 718: 0.013928 / 0.998607 | as stated | 10 / 717 of 718 (mutants with `removed` > 0) | reproduced | `m2b.py` |
| 61 | `strip_hyg` 754: 0.025199 / 0.025199 | as stated | 19 / 19 of 754 | reproduced | `m2b.py` |
| 62 | `strip_optcfg` 1,026: 0 / 0 | as stated | 0 / 0 of 1,026 | reproduced | `m2b.py` |
| 63 | `strip_null` 2,000: 0 / 0 | as stated | 0 / 0 of 2,000 | reproduced | `m2b.py` |
| 64 | parenthesizer alone (run v1): 0.981 / 0.982 / 0.999 / 0.986 | as stated | swap 0.981092, graft 0.981871, list_dup 0.999173, strip_paren 0.986072 | reproduced | `m2b.py v1` |
| 65 | paren: 0.0139 printer alone, 0.9986 parenthesizer | as stated | rows 60 | reproduced | `m2b.py` |
| 66 | cdot scope not restored in 7 of 22 sampled | 7 / 22 | 22 strip_paren mutants with `cdot_scoping_parens` > 0; `cdot_scopes_reparsed` < `cdot_scoping_parens` in 6 + 1 = 7 | reproduced | `cdot.py` |
| 67 | corpus: 2,052 of 186,012 trees (0.011), 2,655 of 230,590 parens | as stated | 2,052 trees, 2,655 / 230,590 parens, 66,407 trees with a paren, with a `·` free up to the nearest paren / tuple / type ascription (Lean's cdot scope) | reproduced | `cdotc.py` (a paren-only stop gives 2,066 / 2,673, so the stop set matters and the report's is Lean's) |
| 68 | hygieneInfo / optConfig / null R1 0.025 / 0 / 0 | as stated | rows 61–63 | reproduced | `m2b.py` |
| 69 | 1,022 of 1,026 `optConfig` cases silently print an empty tactic block | 1,022 | **all 1,026** carry the `tacticSeq1Indented null/n vs null/0` diff in raw and print without error; the artifact files 4 of them under "tree needs parens" first | reproduced (the 4 are a classification precedence, not a different outcome) | `cdot.py` + regex over `diff` |
| 70 | paren verdict: drop `paren`, keep the cdot scope as a kind | — | non-cdot strip_paren trees: 695 / 696 = 0.99856 with the parenthesizer (all 22 cdot trees pass modulo paren, 7 lose the scope, so excluding them leaves the one failure) | reproduced (follows) | rows 60, 66 |

## §3 M1 (grammar size, decisions)

| # | claim | report value | my value | verdict | method |
|---|---|---|---|---|---|
| 71 | distinct kinds: corpus 1,348, test 384 | as stated | 1,348 / 384 (non-`null` `node` kinds) | reproduced | `m1chk.py`, `m1an.py` |
| 72 | corpus kinds for 90 / 99 / 99.9 / 99.99% | 56 / 252 / 610 / 1,063 | 56 / 252 / 610 / 1,063 of 5,010,530 occurrences | reproduced | `m1an.py` |
| 73 | test kinds for 90 / 99 / **99.9** / 99.99%, "the test column ranks kinds by corpus frequency"; §0 and spec: "met on test (351)" | 50 / 210 / **351** / 381 | 50 / 210 / 351 / 381 **only under the test set's own ranking**; under the corpus ranking **50 / 238 / 619 / 942** | **refuted**: the guide is missed on test too | `m1an.py` (`coverage_curve` in the reducer ranks the population passed to it) |
| 74 | proofs fully covered by top-300 / 500 / 1,000, corpus | 0.9257 / 0.9755 / 0.9970 | 172,191 / 181,446 / 185,462 of 186,012 | reproduced | `m1an.py` |
| 75 | same, test (corpus ranking) | 0.907 / 0.968 / 0.998 | 907 / 968 / 998 | reproduced | `m1an.py` |
| 76 | node occurrences covered by top-300 / 500 / 1,000 | 0.9933 / 0.9982 / 0.9999 | 0.9933 / 0.9982 / 0.9999 | reproduced | `m1an.py` |
| 77 | per proof p50 nodes / depth / tokens: corpus 21 / 10 / 13, test 25 / 11 / 17 | as stated | 21 / 10 / 13; 25 / 11 / 17 | reproduced | `m1chk.py` (depth = deepest leaf), cst2k `proof.off` lengths |
| 78 | per proof p99 nodes / depth: 440 / 32, 463 / 33 | as stated | 440 / 32; 463 / 33 | reproduced | as row 77 |
| 79 | decisions per cst2k token, pruned / naive | 1.2944 / 1.5736 (corpus), 1.2559 / 1.5392 (test) | 7,333,210 / 5,665,143 = 1.2944; 8,914,445 → 1.5736; test 59,029 / 47,002 = 1.2559, 72,346 → 1.5392 | reproduced | `dec2.py` (slots and determined slots re-implemented from the reducer's docstring: 4,693 slots, 3,289 determined) |
| 80 | 889 mathlib kinds carry 2.47% of occurrences | 889, 2.47% | 889 kinds labelled `mathlib`, 0.0247 of occurrences, **given** `m1.json`'s package labels | unverifiable (package attribution needs the release/olean pass) | `arity.py` |
| 81 | 473 scoped kinds, 19,578 occurrences | as stated | 19,578 occurrences of `m1.json`'s 473 scoped kinds | reproduced | `arity.py` |
| 82 | "in 8,738 trees" (report §3; spec §1) | 8,738 | **6,727** distinct trees hold a scoped kind; 8,738 is the sum over kinds of each kind's tree count | **refuted** | `arity.py` |
| 83 | only `group` and `inferInstanceAs` have variable arity | 2 | 2, those | reproduced | `arity.py` |
| 84 | 328 variable-length `null` slots | 328 | 328 | reproduced | `arity.py` |
| 85 | app arguments: 1 in 305,000 of 504,330, max 35 | as stated | as stated | reproduced | `arity.py` |
| 86 | tactic sequences up to 40 tactics | 40 | longest `tacticSeq1Indented` list 79 children = 40 tactics | reproduced | `arity.py` |
| 87 | 96.6% of keyword/punctuation atoms (3,169,003 of 3,281,706) at a determined slot | as stated | 3,169,003 / 3,281,706 | reproduced | `dec2.py` |
| 88 | four slots carry a spelling choice | 4 | 4 slots with > 1 non-literal atom spelling; `↦` 32,700 / `=>` 30,942 | reproduced | `dec2.py`, `misc.py` |
| 89 | free leaves 2,037,854 (1,943,172 identifiers + 94,682 literals) | as stated | 1,943,172 non-hygieneInfo identifiers + 94,682 literal atoms | reproduced | `dec2.py` |
| 90 | free-leaf split 0.506 / 0.363 / 0.075 / 0.010 / 0.046; 53.1 / 38.0 / 7.9% of identifiers | as stated | arithmetic over `m1.json`'s class counts is consistent; the local/global/field assignment matches identifiers to `refs` spans and was not re-implemented | unverifiable | — |
| 91 | median depth 10 vs median flat proof 13 tokens | 10 / 13 | 10 (186,012 rows) / 13 (178,717 rows that tokenize) | reproduced | rows 77 |

## §4 M3

| # | claim | report value | my value | verdict | method |
|---|---|---|---|---|---|
| 92 | test = the 1,000 `[S43f]` test targets | 1,000 | `test1000.ids.json` == `eval_populations_v5e.json` `test1000.const_ids` | reproduced | `m3chk.py` |
| 93 | train = `Random(20261011)` 20,000 of 161,461 train-side-everywhere rows | as stated | pool 161,461; the sample equals `train20k.ids.json` as a set | reproduced | `inline_checks.py` |
| 94 | all 21,000 gold proofs accepted | 21,000 | 20,771 alpha + 229 exact | reproduced | `m3chk.py` |
| 95 | proofs with ≥ 1 TacticInfo | 624 / 10,737 / 11,361 | identical | reproduced | `m3chk.py` |
| 96 | term-mode proofs | 376 (0.376) / 9,263 (0.463) / 9,639 (0.459) | identical | reproduced | `m3chk.py` |
| 97 | coverage (goals before and after on every TacticInfo, 0 pp failures) | 1.0 / 1.0 / 1.0 | 624 / 10,737 / 11,361 | reproduced | `m3chk.py` |
| 98 | every written tactic has a goals entry | 1.0 / 0.999534 / 0.99956 | 624 / 10,732 / 11,356 proofs; misses are 6 `positivity` items in 5 train proofs | reproduced | `m3chk.py` (non-`null` items of `tacticSeq1Indented`/`tacticSeqBracketed` matched on (s, e, kind)) |
| 99 | goal size p50 / p90 / p99, cst2k ids | 89 / 235 / 436; 82 / 182 / 337; 82 / 186 / 345 | identical; refusals 71 / 168 / 239 | reproduced | `m3tok.py` (library `Cst2k`, own substitution code) |
| 100 | sum over a proof's distinct goals p50 / p90 / p99 | 254 / 1,868 / 8,975; 195 / 1,183 / 5,027; 198 / 1,214 / 5,292 | identical totals (514,786; 6,010,526); test p50 is 254 at rank ⌈n/2⌉ and 257 at `s[int(n/2)]` | reproduced (percentile convention) | `m3tok.py` |
| 101 | goals open before a tactic, mean | 1.098 / 1.073 / 1.075 | identical | reproduced | `m3chk.py` |
| 102 | goals naming a BASE premise in full | 0.0002 / 0.0013 / 0.0012 | 1 / 71 / 72 goals: 0.000222 / 0.001268 / 0.001190 | reproduced | `m3b.py` (BASE from release-b5 `rows.jsonl` `premises`) |
| 103 | 2.6% by dotted suffix | 0.026 | 1,565 / 60,479 = 0.025877 | reproduced | `m3b.py` |
| 104 | 7.2% of goal strings elide `⋯` | 0.072 | 0.0715 | reproduced | `m3chk.py` |
| 105 | gold latency p50: 45 ms test, **30 ms train** | 45 / 30 | 45 / **31** (the artifact's `train.gold_latency_ms.elab_ms.p50` also reads 31) | **refuted** (1 ms) | `m3chk.py` |

## §5 M4

| # | claim | report value | my value | verdict | method |
|---|---|---|---|---|---|
| 106 | 300 test targets, 100 per node-count third, `Random(20261012)` | as stated | the rule reproduces the selection list exactly (one RNG across thirds) | reproduced | `inline_checks.py` |
| 107 | 1,531 headline + 119 `tac_mid` + 639 `_` twins = 2,289 | as stated | 1,650 cut outputs (1,531 headline + 119) + 639 `term_nat` | reproduced | `m4chk.py` (supplementary re-runs replace `module_failed` lines) |
| 108 | node1 and hyperlolipop agree on all 2,289 | 2,289 | (strict, lax, status) equal on 2,289 / 2,289 | reproduced | `m4chk.py` |
| 109 | tactic tail 389: 0.9923 / 0.9923 | as stated | 386 / 389 | reproduced | `m4chk.py` |
| 110 | two tails 61: 0.9508 | as stated | 58 / 61 | reproduced | `m4chk.py` |
| 111 | one term 639: 0.4742 / 0.5587 | as stated | identical | reproduced | `m4chk.py` |
| 112 | 2 / 3 term holes 187 / 160: 0.471 / 0.463, lax 0.492 / 0.513 | as stated | 0.4706 / 0.4625; 0.4920 / 0.5125 | reproduced | `m4chk.py` |
| 113 | one term + one tail 95: 0.4947 / 0.5263 | as stated | identical | reproduced | `m4chk.py` |
| 114 | headline 1,531: 0.6244 / 0.6695 | as stated | 0.624428 / 0.669497 | reproduced | `m4chk.py` |
| 115 | mid tactic 119: 0.0 | 0.0 | 0 / 119 | reproduced | `m4chk.py` |
| 116 | tactic tail: hole goal = gold `goalsBefore` 0.9953 (422 holes) | 0.9953 | 0.9951 (404 / 406 holes at inserted offsets) | reproduced (rate); the 16-hole gap is the `all_goals` any-goal rule, not re-implemented | `m4g.py` |
| 117 | two tails 0.9918 | 0.9918 | 121 / 122 | reproduced | `m4g.py` |
| 118 | mid tactic 0.9916 | 0.9916 | 0.9912 (113 / 114) | reproduced (rate) | `m4g.py` |
| 119 | term 0.891 (46), mixed 0.611, headline 0.940 | as stated | the term rule (only where the cut term is the whole argument of `exact`/`refine`) was not re-implemented | unverifiable | — |
| 120 | 711 non-hole (`other`) errors in the headline | 711 | 711 (`hole` 624, `unsolved_holes` 639, `unsolved_at_hole` 79) | reproduced | `m4chk.py` |
| 121 | 322 at/before, 265 downstream, 124 hole type undetermined | as stated | the location classifier was not re-implemented | unverifiable | — |
| 122 | `_` twin: better of two 0.640 (409 / 639) | 409 | 409 / 639 = 0.640063 (pairs by id `term_nat` ↔ `term`; `_` solved = status alpha/exact) | reproduced | `m4chk.py` |
| 123 | `elab_ms` p50 31, p90 296, p99 17,607, mean 504 | as stated | 31 / 296 / 17,607 / 504.2 (headline 1,531) | reproduced | `m4chk.py` |
| 124 | `request_ms` p50 90, mean 681 | as stated | 90 / 681.0 (headline) | reproduced | `m4chk.py` |
| 125 | worker RSS p50 1,091, p90 1,474, max 1,818 MB | as stated | 1,091 / 1,474 / 1,818 over 255 module workers (first dir whose header is ok) | reproduced | `inline_checks.py` |
| 126 | RSS does not grow with requests in one loaded worker | — | the same 12 modules at 1 vs 100 requests: change −37 to +49 MB (≤ +4.8%) | reproduced | `amort1/100-node1` headers |
| 127 | amortisation 5,100 ms at 1, 295 ms at 100 (median over 12 modules) | as stated | lower median 5,100 / 295; midpoint median 5,300 / 306.5 | reproduced (convention) | `inline_checks.py` |
| 128 | 653 modules, 1.84 CPU-h load per pass | as stated | 653 distinct modules in `m3.test.requests.jsonl`; 653 × 10.124 s = 1.84 h | reproduced | inline |
| 129 | node1 pool: W 16, 23.5 checks/s, 0.49 / 1.63 / 6.17 h and 1.63 / 6.17 / 24.33 h | as stated | W = min(16, ⌊24,576 / 1,474⌋) = 16; 16 / 0.681 = 23.5; identical hours | reproduced | `inline_checks.py` |
| 130 | remote pool: 24, 35.2, 0.33 / 1.09 / 4.11 and 1.09 / 4.11 / 16.2 h | as stated | identical (16.22) | reproduced | `inline_checks.py` |
| 131 | hyperlolipop: 8, 13.7, 0.82 / 2.77 / 10.6 and 2.77 / 10.6 / 41.8 h | as stated | 8 / 0.585 = 13.7; 0.82 / 2.77 / 10.57; 41.77 | reproduced | `inline_checks.py` |
| 132 | ~4 h per 1,000 × 32 pass at ~10 rounds per draw | ~4 h | 3.9 h | reproduced | `inline_checks.py` |
| 133 | `repeat refine ?_` / `repeat apply ?_` never terminate | — | `m34/out/hang/` holds the hung requests; the wall-clock was not re-measured | unverifiable | — |

## §6 and the spec's measured statements

| # | claim | report / spec value | my value | verdict | method |
|---|---|---|---|---|---|
| 134 | node1 M4 latencies "run 15–25% above the laptop's" (§6) | 15–25% | headline `request_ms`: mean 681 vs 585 (+16%), p50 90 vs 73 (+23%), **p90 742 vs 659 (+13%), p99 17,653 vs 16,272 (+8%)** | **refuted** (holds at mean and median only) | `m4chk.py` |
| 135 | cost-ratio uncertainty 14.8–17.9× (§6) | as stated | row 32 | reproduced | — |
| 136 | spec: decode errors 41% of complement draws (cites `doc/s43f-cases-2026-10-11.html` and the plan) | 41% | the `none` arm's [S43f] draws on the 881 complement: 0.381 (seed 1), 0.422 (seed 2); the cited page's arm mix was not re-derived | unverifiable | inline |
| 137 | spec: after seq, 0.109 / 0.126 parse and 0.016 / 0.028 decode | as stated | rows 10, 15 | reproduced | `m0chk.py` |
| 138 | spec: 3,289 of 4,693 slots determined | as stated | 3,289 / 4,693 | reproduced | `dec2.py` |
| 139 | spec: 112,703 choice-atom occurrences | 112,703 | 112,703 | reproduced | `dec2.py` |
| 140 | spec: top-K node coverage 0.993313 / 0.998231 / 0.999854 | as stated | 0.9933 / 0.9982 / 0.9999 | reproduced | `m1an.py` |
| 141 | spec: refusing rows drops 2.5% at K = 500, 0.3% at K = 1,000 | as stated | 1 − 0.975453 = 0.0245; 1 − 0.997043 = 0.0030 | reproduced | row 74 |
| 142 | spec: origins 414 core, 24 batteries, 21 aesop | as stated | from `m1.json` labels only | unverifiable | — |
| 143 | spec: app arity 2: 139,173 · 3: 38,392 · ≥ 4: 21,765 | as stated | identical | reproduced | `misc.py` |
| 144 | spec: `tacticSeq1Indented` 207,462, one tactic in 102,203 | as stated | identical | reproduced | `misc.py` |
| 145 | spec: `rwRuleSeq` 88,240, one rule in 35,644 | as stated | identical | reproduced | `misc.py` |
| 146 | spec: optionals 149k–212k each, length 0 or 1 | as stated | `rwRule` 212,632, `Termination.suffix` 183,654 ×2, `simpLemma` 149,086 ×2, all 0/1 | reproduced | `misc.py` |
| 147 | spec: 269,451 anonymous hygieneInfo identifiers in 69,853 trees | as stated | 269,451 identifiers; 69,853 trees | reproduced | `dec2.py`, `misc.py` |
| 148 | spec: 92,590 trees hold an `optConfig` | 92,590 | 92,590 | reproduced | `misc.py` |
| 149 | spec: 24,529 empty `null` removed in the 2,000 | 24,529 | 24,529 | reproduced | inline over `m2b/v7` |
| 150 | spec: 66,407 trees with a paren (0.357) | as stated | 66,407 (0.3570) | reproduced | `cdotc.py` |
| 151 | spec: 277,622 binder names vs 739,662 local uses | as stated | `ident_fine` classes; not re-implemented | unverifiable | — |
| 152 | spec: per-proof depth p90 21; kinds excl. `null` 11 / 61 / 265 / 2,200; tokens 13 / 77 / 288 / 511 | as stated | identical | reproduced | `m1chk.py`, inline |
| 153 | spec: pruned decisions per proof 20 / 108 / 451 / 3,550 | as stated | identical (naive 25 / 132 / 555 / 4,360) | reproduced | `dec2.py` |
| 154 | spec: exactly one goal before a tactic in 0.938 of cases | 0.938 | 0.9377 | reproduced | `m3chk.py` |
| 155 | spec: distinct goals per proof p50 3 (all), 4 (test) | as stated | 3 / 4 | reproduced | `m3chk.py` |
| 156 | spec: six `positivity` items in five train proofs | 6 / 5 | 6 items; 10,737 − 10,732 = 5 proofs | reproduced | `m3chk.py` |
| 157 | spec: 585 ms on hyperlolipop; clean median ~25–31 ms elab | as stated | laptop mean 585.0; elab p50 25 (laptop) / 31 (node1) | reproduced | `m4chk.py` |
| 158 | spec: M0 pass@1 0.0457 → 0.1425, 0.0316 → 0.1194 | as stated | rows 10, 15 | reproduced | — |
| 159 | spec §1.2 / K1: "met on the test population (351)" | 351 | see row 73 | **refuted** | — |
| 160 | spec: v1 → v2 mechanisms "553, 400, 26, 6, 4 others" | as stated | row 47–49 | reproduced (400, 26) | `mech.py` |
| 161 | spec: 113,450 of 186,012 byte-identical (0.610) | 0.610 | 0.6099 | reproduced | `r12.py` |
| 162 | spec: R1 hygiene holds under strict `structEq` on all 186,012 | 1.0 | row 46 | reproduced | — |
| 163 | spec: `tac_mid` elaborates 0.0 of 119 | 0.0 | row 115 | reproduced | — |
| 164 | spec §5 table (tac tail 0.9923, 0.9953; two tails 0.9508, 0.9918; term 0.4742, 0.640; headline 0.6244, 0.940) | as stated | rows 109–122 (headline 0.940 unverifiable) | reproduced | — |
| 165 | spec: 711 non-hole errors; 124 undetermined | 711 / 124 | 711 reproduced; 124 not re-derived (row 121) | reproduced (711) | — |
| 166 | spec cost table, W, RSS, 653 modules, 1.84 CPU-h, 5,100 / 295 ms | as stated | rows 125–131 | reproduced | — |
| 167 | spec: 9,639 of 21,000 (0.459), 376 of 1,000 (0.376) term-mode | as stated | row 96 | reproduced | — |
| 168 | spec: 72 of 60,479 (0.0012) full, 1,565 (0.026) suffix | as stated | rows 102–103 | reproduced | — |
| 169 | spec: M2b table and paren rows (0.013928 10/718, 0.998607 717/718, 7 of 22 = 0.318) | as stated | rows 60, 66 | reproduced | — |

## Guide-value readings

| id | guide | numbers (re-derived) | reading in the report | does it follow? |
|---|---|---|---|---|
| M0 | sequential commitment removes most syntax errors → the tree loses its main motivation | −80.6% / −77.2% of syntax failures, CIs far from 0 | the guide fires | **yes** |
| M1 | ≤ ~500 kinds at 99.9% of nodes | corpus 610; **test 619 under the corpus ranking** | missed on the corpus, met on test | **no**: missed on both; "bounded with an escape" stands (top-500 covers 0.9755 / 0.968 of proofs) |
| M2 | ≥ 0.99 | 1.0 gold; mutants 0.9945–1.0 with the parenthesizer | met | **yes** |
| M3 | coverage ≥ 0.99 | 1.0 (11,361); 0.459 term-mode | met, with the term-mode caveat | **yes** |
| M4 | ≥ 0.95 elaborate | tail 0.9923, two tails 0.9508, term 0.4742, headline 0.6244 | met at tactic, missed at term | **yes** (two tails clears by 0.0008) |
| §1.3 | — | every equal-compute CI includes 0 | ahead, not shown | **yes** |
| paren | — | strip_paren 0.0139 → 0.9986; 695 / 696 on non-cdot trees; cdot scope lost in 7 / 22 | drop `paren`, keep the cdot scope | **yes** |

## Not checked

- The report's own claim that six reducers re-ran with 0 differences: by instruction, no reducer was run here.
- §1.3's pending `l1seq160` job: not cited and not read.
- Rows marked unverifiable above (10): each needs a classifier or input this check did not
  re-implement (v1 failure sub-mechanisms, M2b's sampling procedure, package attribution, origin
  counts, identifier classes, binder counts, term goal matching, error locations, the hang
  wall-clock, the cited cases page).
