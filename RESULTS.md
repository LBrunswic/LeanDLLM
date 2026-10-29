# RESULTS: what SCMD has measured

**Snapshot: 2026-10-29**, at the commit that merged `v6/gen1` into `main`. This file summarises; it
is not evidence and it moves no number.

- **Sources.** Every figure is copied from the file named beside it, with line numbers where
  practical. `[d]` marks a trivially derived difference.
- **Which file wins.** Where this page and a source disagree, the source wins, ranked by
  [`plan/plan.md`](plan/plan.md)'s authority table:
  - `config/gates.toml` for thresholds;
  - `reports/SCOREBOARD.md` for stage status;
  - `reports/<stage>-*.json` for `[m]` figures;
  - `reports/gaps/*.json` for gap state.
- **Write-ups.** Documents under `doc/` are analyses of that evidence, not evidence.
- **node1 artifacts.** Paths under `/data/scmd/...` are artifacts in node1's `$data_root`. They are
  outside git and are cited only where no committed file carries the figure.
- **Not yet emitted.** Several results from October have no emitted stage report yet: `[S43f]`,
  `[S43h]`, K7/K8 and everything in v6. Those figures are report-only readings, not stage status.
  [Appendix B](#appendix-b--record-discrepancies-found-while-compiling-this-page) lists every place
  the record disagrees with itself.

---

## The short version

1. **The infrastructure was built and audited (S0–S15, July–August 2026).**
   - The pieces: a Lean-verified data pipeline over mathlib, tokenizers that round-trip Lean source
     byte-exactly, a set-conditioned encoder–decoder with a pointer head, a training loop with
     bitwise resume, and a verified pass@k harness.
   - 16 of the 19 stage reports S0–S15 are green; S7, S8b and S9 are RED, each on rows that were
     named and routed (§1.1).
2. **The pre-registered kill gate R4 was retired, not passed (2026-08-11).**
   - The only paired evidence read *against* SCMD: a matched autoregressive model scored verified
     pass@1 **0.18125** against SCMD's **0.10750** (McNemar p = 0.0347).
   - Both arms sat below a zero-parameter "one tactic word" floor of **0.2650**.
   - Verified pass@32+ became the evaluation standard (§1.2).
3. **Scale bought nothing.** Once main-150M's pointer-blind first run was corrected, the 145M model
   tied the 47M pilot on the pre-registered key: **0.103966 vs 0.102709** complement pass@32 (§1.3).
4. **On held-out targets the corpus_v2 pilot ties a 15-tactic list.**
   - Pass@32 is **0.163704** against **0.163333**.
   - On the 502 targets the list cannot close, it scores **0.070565**.
   - Temperature, steps, peak LR, the signature channel, objective knobs and |BASE| were each
     measured and ruled out as levers (§1.3, §2.10).
5. **The corpus was rebuilt from scratch.**
   - The maintainer's verdict of 2026-09-28 was that corpus_v2/v5b failed on three counts:
     docstrings in the data, no recoverable DAG, and concepts given by name instead of structure.
   - The corpus became a certified *database* built by the sibling repository scmd-bench, and a
     training set became a *view* of it (v5c → v5d → v5e → v6a/v6b), in which names are never served
     (§2).
6. **On v5e, naming a static "core" of constants lost** (`[S43f]`, D7 = `none`). Showing those
   constants removed the loss but bought nothing (`[S43h]`, no arm qualifies) (§2.6, §2.8).
7. **The sampler sets the level more than any model knob tried.**
   - A sequential, early-exit sampler (`l1seq`) lifts v5e complement pass@32 from **0.1025 to
     0.2254**.
   - It wins at matched compute, and it is now the default sampler (§2.7).
8. **Code-tree proofs did not beat flat proofs (K7/K8 both FIRE, 2026-10-27).**
   - The tree arm loses to the flat control (mean −0.031) and to its own tree-AR control (mean
     −0.101).
   - The tree-AR control scored highest of the three, 0.297 / 0.303.
   - Interpretation is reserved to the campaign owners (§3.2).
9. **v6 is in flight.**
   - Generation-1 arms A0/A1 have trained on the v6b view since 2026-10-28. Their first reads are
     due ~2026-10-31, and the 90-epoch reads ~5–7 Nov.
   - Stage B probe draws are running. No v6 result exists yet (§3).

### Where the three claims stand

- **C1 (diffusion beats AR when `BASE` is given).** **Not supported by any measurement so far.**
  - The R4 pair and the K8 tree-vs-tree-AR read both go against the diffusion-order arm.
  - The v5e pilots had no reference AR arm.
  - Matched-AR arms are training on v5e (X-074) or designed on v6 (X-085).
- **C2 (repeated-data tolerance).**
  - **Consistent with its non-comparative half.**
    - The matched AR arm's held-out loss bottomed at epoch 8 and was +108.49% above that minimum by
      epoch 100. SCMD's was +0.71% above its best.
    - No v5e run overfits.
  - **The comparative half is not established**, because the R4 protocol never ran (§1.2, §2.6).
- **C3 (native localised repair).** **Not tested.** X-073 is registered only.

---

## 1 · Build, R4 and the first training rounds (2026-07-29 → ~2026-09-20)

### 1.1 · Track A build, S0–S15 (2026-07-29 → 2026-08-04)

Of the 19 stage reports S0–S15, 16 are green; S7, S8b and S9 are RED, each on rows that the
project named and routed.

| stage | built / measured | status | headline `[m]` | source |
|---|---|---|---|---|
| S0 / S0b | harness, frozen schemas; node1 bootstrap | green / green | 124 unit tests; node1 torch `2.10.0+cu128`, GPU 25.25 GB | `reports/S0-M0-harness.json`, `reports/S0b-M0-harness.json` |
| S1 | REPL driver and pool | green | pool speedup 15.09× at 24 workers; marginal Pss 0.74 GB | `reports/S1-M1-lean.json` |
| S2 | declaration extraction | green | 183,524 theorem headers; 248,902 declarations; 0 span mismatches | `reports/S2-M1-lean.json` |
| S3 | deps, canonicalisation, two-stage verifier | green | mean \|deps\| 2.5955 (v1 claimed 7.785); K=64 coverage 0.99985; zero-dep 0.258092; gold oracle 1.0 | `reports/S3-M1-lean.json` |
| S4 | Metaspace and layout-codec tokenizers (closes GAP-TOK-001) | green | ms16k 3.8206 / ms32k 4.0888 chars/token; 408/408 holdout round-trip; legacy 4.8094 with 0 round-trip | `reports/S4-M4-tokenizer.json` |
| S5 | span alignment, pointer rendering | green | span alignment 0.996722; render exact 1.0; REPL-clean 1.0 | `reports/S5-M4-tokenizer.json` |
| S6 | shard, splits (corpus_v1) | green | 160,654 examples; leakage 0; sufficiency 1.0; under-Lp(64) 0.928054 | `reports/S6-M2-dataset.json` |
| S7 | BM25 hard negatives, near-miss bank | **RED** | `nearmiss.per_example` 1.776 vs ≥3.0. The tier was later withdrawn by design. BM25 gold↔hard gap −21.8217 | `reports/S7-M2-dataset.json`, `reports/gaps/S7.json` (GAP-M2-004 superseded-at-S7b) |
| S7b | hypothesis-style premise rendering | green | standalone defeq 0.992639; joint 1.0 | `reports/S7b-M2-dataset.json` |
| S8 | per-epoch assembler | green | 1050.7 ex/s; `k_freq_maxdev` 0.003869 | `reports/S8-M2-dataset.json` |
| S8b | **corpus_v2 freeze** | **RED** | 192,836 examples at `Lp=80` (under-Lp 0.943914); red on `k_freq_maxdev` 0.012705 and `tier_mix_maxdev` 0.039, both vs ≤0.0041 | `reports/S8b-M2-dataset.json`; GAP-M2-011/012 `open-red-at-S8b` in `reports/gaps/S8b.json` |
| S9 | architecture, invariance, AR arm | **RED** | fp64 permutation error 2.48e-14; pilot 47.215617M / main 145.353217M params; red on main `bf16_argmax_agree` 0.99546875 vs 1.0 | `reports/S9-M3-model.json`; GAP-M3-003 `open-red-at-S9` in `reports/gaps/S9.json` |
| S10 | objectives, sampler, repair | green | NELBO rel. error 0.001041; repair locality 1.0 | `reports/S10-M3-model.json` |
| S11 / S12 | train loop, EMA, checkpoints; metric store | green / green | bitwise resume True; MFU 0.366 | `reports/S11-M5-training.json`, `reports/S12-M5-training.json` |
| S13 | dashboard | green | 933.7 ms render on 3M rows | `reports/S13-M6-dashboard.json` |
| S14 | pass@k estimator | green | agrees with brute force at 1.0 | `reports/S14-M7-eval.json` |
| S15 | eval harness, five ablations | green | gold oracle pass@1 1.0; 31.055 verifications/s | `reports/S15-M7-eval.json`; GAP-M7-001 `closed-at-S15` (it had read 0.985 first) |

### 1.2 · R4: pilot-40M SCMD against a matched AR model, and the gate's retirement (2026-08-05 → 2026-08-11)

**Smoke before the gate.** S16, the 20-epoch smoke run, is **RED** on
`run.grad_norm_settled` 189.499 against ≤5.0. GAP-RUNS-007 records that this row does not measure
the quantity its own stop clause names. `run.pass1_nonzero` reads 0.1075, but the smoke arms trained
on the held-out targets because the training loop held nothing out (GAP-RUNS-004). Those numbers
are a memorisation ceiling and not a score.
`reports/S16-runs-runs.json`, `reports/gaps/S16.json`, `doc/pass256-audit.md` §2

**The two arms.** Both models have 47.2M parameters and trained for 263,800 steps on corpus_v2 on
node1. The SCMD arm took **33.67 h**; the matched AR arm took **34.60 h** and finished
2026-08-08T23:13Z. `plan/plan.md`

**The paired comparison reads against SCMD.** It used the same 200 pinned `file`-split targets,
n = 4 draws each, on one host.
`doc/r4-pilot-comparison.md:17-27`

| | SCMD | AR |
|---|---:|---:|
| pass@1 | **0.10750** (86/800) | **0.18125** (145/800) |
| targets ever solved | 30 | 41 |
| McNemar (b only-SCMD / c only-AR) | b = 6 | c = 17, exact **p = 0.0347** |

- **The gap widens against AR's best checkpoint.** At AR's epoch 8, its held-out best, the gap is
  +4.625 pp with b = 2 / c = 19 and **p = 0.0002**. The best-epoch reading is worse for SCMD.
  `doc/r4-pilot-comparison.md:214`, GAP-RUNS-011 in `reports/gaps/S17.json`
- **This was not the R4 protocol.** R4 specified n = 64 over 1,000 theorems with five ablations.
  The protocol never ran. `doc/r4-pilot-comparison.md:9-12`
- **Draw noise is comparable to the discordance.** The same checkpoint drawn on two hosts flips
  11 of 200 targets. The R4 comparison had b + c = 23 discordant targets. GAP-M7-008 in
  `reports/gaps/S17.json`
- **Most of the gap is malformed output, not mathematics.** SCMD fails to parse on 452/800 =
  0.5650 of draws, against AR's 135/800 = 0.1688. Of SCMD's draws, 194/800 leave content alive
  after the first `<pad>`, and none of those 194 succeeds (GAP-M3-005). Restricted to targets where
  both arms emitted a parseable candidate, p = 0.3323. The "conditional reversal" in SCMD's favour
  does not survive the strictest parse definition. `doc/r4-pilot-comparison.md:56,69,95`
- **Both arms sit below a zero-parameter ambient floor (GAP-M7-007).**
  - A battery of 15 constant tactics closes best-of **53/200 = 0.2650** of the same targets;
    `by aesop` alone closes 45/200 = 0.2250.
  - The cause is that a one-word tactic is admissible by construction.
  - The pilot scores **0.34434** on the 53 reachable targets and **0.01701** on the other 147.
  - State: `open-measured-at-S17`.

  `reports/gaps/S17.json` (GAP-M7-007)
- **C2's held-out curve was measured for the first time.**
  - The AR arm's held-out minimum is at **epoch 8** (0.202621); by epoch 100 it is **+108.49%**
    above that.
  - The SCMD arm is **+0.71%** above its own best at epoch 100 (0.223555 → 0.225133).
  - The late-window degradation rates differ by **14.7×**.
  - The matched 100-epoch schedule therefore favoured the diffusion arm.

  GAP-RUNS-011 in `reports/gaps/S17.json`, `doc/training-retrospective.md:19-47`
- **The pass@256 saturation run was the proof of concept the retirement cites.** It drew 200
  targets × 256 draws × 2 variants = 102,400 verified candidates from the pilot's terminal
  checkpoint.
  - The baseline sampler reaches pass@128 **0.215044** and ever-solves 45/200. It is saturated,
    and 45 is exactly what `by aesop` closes.
  - The `C1_quota_over_eligible` variant reaches pass@128 **0.291383** and ever-solves 64/200, and
    is still rising.
  - The pre-registered saturation reading for C1 was **withdrawn** because the baseline control
    landed outside its interval: 45 against [38, 40].

  `doc/pass256-audit.md:22-38,105-109`
- **The retirement.** On 2026-08-11 the maintainer retired R4 as mis-specified by executive
  decision.
  - Reasoning: single-success pass@1 mismeasures a diversity method, and verified pass@32+ becomes
    the ranking key.
  - The ~46.5 h pre-registered verdict campaign was cancelled.

  `config/gates.toml:2601-2637`
- **What the retirement block says is NOT claimed.** These are its own words:
  - *"R4 did not PASS. The protocol below was never run"*;
  - the only paired evidence reads against SCMD;
  - *"had the paired pass@1 read FOR SCMD, this retirement would not have been written."*
  - No threshold moved. S17 emits no report and has no SCOREBOARD row.

  `config/gates.toml:2619-2635`
- **The decision re-cut the priorities** to: (1) the corpus_v3 pilot, (2) the RL/GFN module,
  (3) main-150M. `plan/plan.md` (the 2026-08-11 decision section)

### 1.3 · After R4 (2026-08-11 → ~2026-09-20)

**main-150M (S18) trained pointer-blind (GAP-RUNS-016).**
- The run went 2026-08-12 → 08-16, 263,800 steps.
- **The cause was a vocabulary mismatch.** The config asked for ms32k (vocab 32,768), but
  corpus_v2 is ms16k-encoded, with pointer labels at `16384 + slot`. Every pointer label was
  therefore read as an ordinary token. `ptr_frac_gold` averaged 0.0 over all 263,800 steps.
- **It was found by the pre-registered gold-control**, which read 0.30 (120/400). A guard now
  refuses a run whose shard and model vocabularies disagree.

`reports/gaps/S18.json` (GAP-RUNS-016), `doc/main150m-eval.md:15-31`

**The S18 report is RED.**
- Peak VRAM was 14.2057 GB against ≤13.87 (GAP-RUNS-015). The bound omitted the optimizer and EMA
  state.
- `eval.pass1_novel_premises` was not reported.
- Under the shard's own decode: pass@1 0.000937, pass@32 0.015013, held-out NELBO 0.257151 at
  terminal (best 0.245520 at epoch 75, then rising).
- Do not quote any of this as a scale result.

`reports/S18-runs-runs.json`, `doc/main150m-eval.md:95-105`

**The correction ladder, S27–S29.**
- **S27 (smoke pair, green).** Pointer fractions are inside their bands: pilot gold 0.005907, main
  gold 0.005501. Gold control 0.915 / 0.92. Smoke pass@32 is 0.152248 (pilot) and 0.149085 (main).
  `reports/S27-runs-runs.json`
- **S28 (pilot reproduction control).** Deferred on 2026-08-17, then resurrected as the WL control.
  `s28-pilot40m-repro` was paused resumably, and [S28] never emitted.
  `plan/plan.md` (P9 row), `doc/ceiling-review-2026-08.md:20`
- **S29 (corrected main-150M on corpus_v2_ms32k, green).**
  - Training: 26.15 epochs/day, peak 14.2089 GB against ≤14.5, `ptr_frac_gold` 0.00547967.
  - Terminal C1 sampler: pass@32 **0.256415**, pass@128 0.276159.

  `reports/S29-runs-runs.json`
- **On the pre-registered primary key, scale bought nothing.** The key is C1 pass@32 on the
  147-target ambient complement: main **0.103966** against pilot **0.102709**, i.e. +0.19 targets
  for 3.08× the parameters. At pass@128 main is worse on both the aggregate (0.276159 vs 0.291383)
  and the complement. The S29 report omits this key (GAP-RUNS-023). It also has no held-out loss
  ladder (GAP-RUNS-024).
  `doc/main150m-eval.md:110-130`, `reports/gaps/S29.json`

**corpus_v3 (S19–S21) and its pilot (S22).**
- **S19 (green).** 249 cohort, 196 audited, 78 admitted, 118 rejected. `reports/S19-M2-dataset.json`
- **S20 (green).** Multi-library plumbing, landed inert. `reports/S20-M2-dataset.json`
- **S21 (corpus_v3 freeze, green).**
  - 257,349 examples, `yield_vs_v2` 1.334549 against ≥1.25.
  - 67 contributing sources plus 13 excluded, of 79 configured.
  - Leakage 0, sufficiency 1.0, near-dup 0.00392.

  `reports/S21-M2-dataset.json`
- **[S22], the corpus_v3 pilot named as priority 1, never emitted.** Its `plan/plan.md` row still
  reads "not started". corpus_v3 was trained only inside later campaigns.
- **Where it was tested, corpus_v3 showed no effect.** In the fixed-K re-score (X-020) against
  control, two seeds were both null with disagreeing signs (k8 seed 1: b 20 / c 23,
  p = 0.7608).

`doc/experiments-overview.md:328-340`, commit `bf95226`

**Other stages from these weeks.**
- **S23 (RL/GFN module, green).** Env parity 1.0, reward-oracle agreement 1.0, policy 2,529
  params. `reports/S23-M9-rl.json`
- **S24 (RL smoke).** No committed report. Its only gated row fails on coverage, 199 of 200
  targets (GAP-RUNS-014), and no delta is located in a committed document. `reports/gaps/S24.json`
- **S25 (tactic spans).** No report. The span-emitting build was not inert: 192,846 rows against
  192,836 (GAP-M2-015). `reports/gaps/S25.json`
- **S26 (tactic-complete tokenizers, green).** Tactic single-token fraction 1.0; ms16kt alignment
  0.99723. `reports/S26-M4-tokenizer.json`

**The signature / WL-channel campaign (S30–S34).**
- **S30 is INCOMPLETE**: the `gpu`/`gpu24` tiers did not run. Its seven-arm micro screen ran on
  2026-08-30/31. `reports/S30-runs-runs.json`
  - `tele-bag` scored +0.008 MRR with sign agreement across seeds.
  - `gnnlib` and `bag-gnn` flip sign between seeds.
  - `ptraux` scored +0.200 but was excluded by the pre-registered clause.

  `doc/s30-screen-2026-08-31.md:17-45`
- **S34 (dual key) is INCOMPLETE**: one required row is missing. Micro deltas: `cdepth-dual`
  +0.114515 MRR, `d8-dual` +0.077761. `reports/S34-runs-runs.json`
- **S31 and S33 never emitted.**
- **At pilot scale the micro gains mostly disappear** — they shrink ~3.5×: +83.6% → +23.5% and
  +78.6% → +3.7%. **Every signature arm is worse than control on the informative complement.**
  `cdepth-dual` scores 0.017006 against control 0.054000, with 3 versus 10 targets ever solved.
  `doc/ceiling-review-2026-09.md:47,177,202-204`
- The external GraphTokennizer spin-off produced figures such as telescope keys +0.0414 MRR. These
  are not SCMD `[m]` figures, and nothing from it was adopted. `doc/graph-tokenizer-wl.md:35-37`

**The ceiling reviews (2026-08-22 and 2026-09-06).**
- **The pinned-200 headline is mostly ambient floor.** The 200 targets split into 53
  ambient-trivial, 17 unwinnable and 130 informative. The ambient floor is 0.2650 at every k.
  `doc/ceiling-review-2026-08.md:49-53`
- **On held-out data the model ties a tactic list.** On held-out 600, the pilot scores pass@32
  **0.163704** against the battery's **0.163333**. On the 502-target complement it scores
  **0.070565**. `doc/ceiling-review-2026-09.md:64`, `reports/S38-runs-runs.json`
  (`eval.ambient_floor_heldout600`)
- **The memorisation gap is 1.94×**: 0.316740 on train rows against 0.163704 held out. Main is
  worse than the pilot on train rows (0.285560). `doc/ceiling-review-2026-09.md:67,81`
- **The sampler branch is closed negatively.**
  - Temperature and steps sit at or below terminal.
  - Checkpoint choice is the only lever, at +0.0136 (main epoch 67: 0.2700 against terminal
    0.2564).

  `doc/ceiling-review-2026-09.md:100-117`

**The P15 round: S37 and S38, green (emitted 2026-09-12; synthesis 2026-10-06).**
- **S37 screen.** Twelve arms × 3 seeds, 8 epochs, and the first sweep whose cosine schedule
  actually completes. Three arms were promoted on held-out NELBO with sign agreement on 3/3 seeds:
  `w2000b999` −0.027016, `w40b999` −0.020991, `ptraux` −0.003083. `reports/S37-runs-runs.json`
- **The β₂ promotion reverses at run length.** At 100 epochs, β₂ = 0.999 beats the 0.95 control at
  epoch 10 (−0.023083) and epoch 50 (−0.014625), then **loses at epoch 100 (+0.017075)**. No
  confirmed pass@32 delta exists for it.
  `doc/lr-review-2026-09-20.md:171-175`, `doc/round-2026-09-13.md:204`
- **`ptraux`'s proof-conversion test was inconclusive**: the signs disagree across seeds, with
  p = 0.118 and p = 0.648. `doc/round-2026-09-13.md:186`
- **S38 attribution (retrospective).** The pilot checkpoint on the held-out 502-target complement
  at pass@32:
  - headline 0.070565;
  - `gold_only` **0.131918** (McNemar b 43 / c 7, p = 2.1e-07);
  - `deps_removed` 0.026631 (b 1 / c 27, p = 2.2e-07).

  `reports/S38-runs-runs.md:56-57`
- **Proving falls with |BASE| and is flat from 32 to 64.** Pilot at K = 8/16/32/64: 0.111315,
  0.091345, 0.058558, 0.062937. Main does not move the curve. `reports/S38-runs-runs.json`
- **The round's conclusion.** It did not break 30%. Scale is refuted for the third time.
  `doc/round-2026-09-13.md:11-13,106`

**corpus_v5 (S40–S43, through 2026-09-22).**
- **FLT is 12.36× mathlib's source volume.** `plan/plan.md`
- **S40 (second toolchain, inert, green).** `reports/S40-M6-dashboard.json`
- **S41 is RED, on one row:** peak memory 76.0 GB against ≤70.0 (GAP-M1-017).
  - 60,475 modules built.
  - 650,612 local lemmas.
  - Emitted `sorry` count 0.

  `reports/S41-M1-lean.json`, `reports/gaps/S41.json`
- **S42 (extraction, green).** Resolver agreement 0.998483; K=64 coverage 0.997285; near-dup
  0.237869 (report-only); cross-revision duplicates 0.951066. `reports/S42-M2-dataset.json`
- **S43 (freeze) is RED** (emitted 2026-09-22).
  - 698,736 examples.
  - `ambient_version` reads 2 against a required 3, and the eval pin fails.
  - Near-dup 0.345305 and cross-library duplicates 0.088686 are report-only there.

  `reports/S43-M2-dataset.json`, `reports/gaps/S43.json`

---

## 2 · corpus_v5 to v5e, and the first v5e pilots (2026-09-20 → 2026-10-22)

### 2.0 · What this phase concluded

- **The maintainer's verdict, 2026-09-28: corpus_v2 and corpus_v5b were "monumental failures"**, for three
  reasons: (1) docstrings in the dataset; (2) the concept/theorem DAG cannot be extracted; (3) concepts are
  given by name rather than by internal structure. `doc/corpus-review-2026-09-28.md:24-30`; constitution amendment row 5, `doc/corpus-constitution.md:706`
- **corpus_v5c repaired the premise boundary and still failed all three reasons.** v5d-mathlibonly was
  clean of every v5c defect class but "does not yet repair reason 3". `doc/corpus-review-2026-09-28.md:52`; `doc/corpus-review-2026-10-03-v5d-mathlibonly.md:67-68`
- **On v5e, naming a static core lost.** `[S43f]` gives D7 = `none`. Both named-core arms are significantly
  *worse* than `none` (`lean_core` −0.0226 [−0.0331, −0.0122], `top100` −0.0245 [−0.0347, −0.0144]).
  `doc/v5e-postmortem-2026-10-12.md:10-14`; `/data/scmd/data/s43f_v1/score/measurements.json`
- **The follow-up also produced no winner.** In `[S43h]` no arm qualifies. The deeper view (`none_deep`)
  has a paired-gain CI wholly below 0, [−0.021203, −0.005096]. `/data/scmd/data/s43h_v1/score-final/measurements.json`
- **The sampler, not the model, sets the level.** About two thirds of complement draws fail on syntax.
  A sequential sampler (`l1seq`) lifts `none`'s complement pass@32 from 0.1025 to 0.2254 (1,000 targets,
  seed 1, report-only), and it wins at matched compute. `doc/v5e-postmortem-2026-10-12.md:23-28, 510-533`
- **No v5e number can be compared with a pre-v5 pilot, and none bears on diffusion vs AR.** v5e has no
  reference arm. `doc/v5e-postmortem-2026-10-12.md:537-562`

### 2.1 · Stage status at window end

| stage | what | board status | why / open gaps |
|---|---|---|---|
| S40 | v4.33.1 toolchain beside v4.31.0, inert | green | — `reports/SCOREBOARD.md` |
| S41 | FLT built and audited | **RED** | `flt.build_peak_rss_gb` {'peak_free_used_gb': 76.0} vs `<= 70.0`; GAP-M1-017 open `reports/S41-M1-lean.json`, `reports/gaps/S41.json` |
| S42 | corpus_v5 extraction | green | `extract.sufficiency` 1.0, `extract.near_dup` 0.237869 (report-only) `reports/S42-M2-dataset.json` |
| S43 | corpus_v5 freeze (measured on v5b) | **RED** | `shard.ambient_version` 2 vs `== 3`; `shard.eval_source_pin` fails its rule; GAP-M2-029/030/031 open `reports/S43-M2-dataset.json`, `reports/gaps/S43.json` |
| S43c | corpus_v5c, premise-boundary repair | green | GAP-M2-032…035 open `reports/S43c-M2-dataset.json`, `reports/gaps/S43c.json` |
| S43d | corpus_v5d database + first view | **not on the board**; pre-registered 2026-09-30, no report | GAP-M2-036/037/038 `open-measured-at-S43d` `reports/gaps/S43d.json` |
| S43e | corpus v5e view + cst2k | green | GAP-M2-039…043 closed; GAP-M2-044, 045, GAP-M1-018 open `reports/gaps/S43e.json` |
| S43f | first v5e pilot (D7) | **not on the board**; no stage report | scored in `/data/scmd/data/s43f_v1/score/`; `[S43f]` `config/gates.toml:5500` |
| S43h | [S43f] follow-up, 3 arms | **not on the board**; no stage report | scored in `/data/scmd/data/s43h_v1/score-final/`; `[S43h]` `config/gates.toml:5628` |
| [S44] | P17 family split on v5b | not on `main` | branch `worktree-bridge-cse_011T8FpNDxvBqdHPiFJvz3eR` on node1's origin (`0a35a91`) |

### 2.2 · corpus_v5 releases: v5a, v5b, v5c

- **The release model, decided 2026-09-20.** corpus_v5 ships as a rolling series. v5a is built at the
  frozen geometry 128 x 384 x 80 x 64. v5b is the wide superset, `lt 8192, ly 16384, lp 256, k_max 208`,
  from which narrower corpora are selected. A control showed that the wide build filtered to the narrow
  geometry reproduces the narrow build exactly (26,795 = 26,795 rows, multiset-equal). `doc/corpus-v5-releases.md:3-13, 64-69, 112`
- **v5a composition** (558,478 rows `[m]`):

  | source | rows | share |
  |---|---|---|
  | FLT local helpers | 338,707 | 60.6% |
  | mathlib | 190,328 | 34.1% |
  | FLT Definitions / Theorems shims / solutions | 16,002 / 7,808 / 5,633 | 2.9% / 1.4% / 1.0% |

  `doc/corpus-v5-releases.md:143-151`
- **v5b, as frozen under `[S43]`:**
  - 698,736 rows, with `yield_vs_v2` 3.623473.
  - `near_dup_frac` 0.345305 and `cross_library_dup_frac` 0.088686, both failing `[S21]`'s 0.005. Neither
    has a freeze rule (GAP-M2-029).

  `reports/S43-M2-dataset.json`
- **[S44]'s family split (branch only) did not fix duplication.** It moved near-dup from 0.345305 to
  0.280809, which still fails 0.005. The residue is "the same helper lemma re-proved under different FLT
  problems". Commit `0a35a91` message (a branch on node1's origin, not merged to `main`)
- **The defect v5c repairs.** In v5b, 22.5% of rows had a gold proof citing a premise-universe constant
  with no BASE slot (FLT flagship solutions 57.8%). `doc/corpus-v5-releases.md:168-170`
- **v5c, built 2026-09-28** (`[S43c]` GREEN):
  - 697,393 rows, `corpus_id d8edcd7502f2560e`.
  - Every refusal is itemised: the accounting identity is 703,970 blocks = 697,393 emitted + 6,577 dropped.
  - `rows_outside_base_flt_frac` 5.2e-05 and `rows_outside_base_private_frac` 7e-05, each against ≤ 0.005.
  - `unpointed_gold_frac` 0.001568, against 0.371222 under the pre-v5c (proof-only) definition.
  - `compliance_red_articles` ['1','2','3','4'] is recorded, not judged (GAP-M2-035).

  `reports/S43c-M2-dataset.json`
- **The 5x target remains acquisition, not geometry.** The maintainer's target is 5x corpus_v2 =
  964,180 examples. After v5b and 27 admitted v4.33.1 sources, ~135,000 remain, and each remaining
  option is a decision. `doc/corpus-v5-releases.md:512-545`

### 2.3 · Corpus reviews and the constitution

- **The corpus_v5c review** (200 rows read by hand, six lanes, four refuting verifiers) scored v5c
  against the maintainer's three reasons. `doc/corpus-review-2026-09-28.md:52-69`

  | reason | on v5c |
  |---|---|
  | docstrings | still present: **33,837 rows (4.85%)** carry comment text |
  | DAG | in `atlas.sqlite` (21.8M `.ilean` refs), never in a row; slot texts carry 0% pointers |
  | names, not structure | 84.1% of concept slots with a record show only a signature; 1,874 of 2,042 concepts (91.8%) reach the model by name or bare type |

- **Five further defects had no gate.** `doc/corpus-review-2026-09-28.md:73-80`
  - At least 92.6% of proof tokens are machine-generated.
  - 35.4% of `file` held-out rows have a byte-identical twin in training, and `novel_premises` is an
    alphabetical slice.
  - 29,017 theorem-shim rows are one template.
  - 60,675 text-fallback pointers, ≥ 90.9% of them wrong.
  - Gold is recognisable by form: P(gold | bank-form regex) = 0.965.
- **The v5d-mathlibonly review, 2026-10-03.** `doc/corpus-review-2026-10-03-v5d-mathlibonly.md:67-100`
  - What it fixed: comments 0 by two lexers (v5c: 5.05% of the same theorems); 749,141 of 749,141
    constants round-trip `Expr.equal`.
  - What it kept: gold vs distractors is still separable by a surface probe at AUC 0.82 (v5c 0.80).
    Reason 3 is "not repaired at the text layer": 28.1% of `ok` rows have two byte-identical slots.
- **The constitution** (Articles 1–13) is amended by dated rows. `doc/corpus-constitution.md:702-708`
  - Row 5 (2026-09-28) adds Article 13: no comment text in any stream, including the tokenizer's fit text.
  - Row 6 (2026-09-29) is an erratum. The renderer eats `--` markers, so the true v5c figure is 33,837
    rows, against 22,714 counted by marker.
  - Row 7 (2026-10-01) says the corpus is a database (scmd-bench's) and a training set is a view of it.
- **v5e was built under drafts, not ratified rules.** v5e's "Article 14" (write-set ⊆ BASE) is DRAFT
  row 11, not yet in the constitution. `doc/v5d-rulings-DRAFT-2026-10-03.md:94-98`; `config/gates.toml` `[S43e]` comment

### 2.4 · Vocabulary studies

- **ms16k's long tail on v5b comes mostly from fit mismatch, not from Lean.** `doc/vocab-size-study-2026-09-24.md:37-66`
  - Usage: of 16,376 entries, 1,685 are unused, 4,401 are used fewer than 100 times, and 1,718 carry 90% of tokens.
  - The free prune leaves 14,811 entries.
  - The recommended balanced refit is **12,405 entries**: −24% entries with no compression lost on any
    held-out set. No model was trained on it.
- **"2k" means three different vocabularies.** `doc/vocab-2k-conclusions-2026-09-28.md:43-102, 139-144`
  - Plain BPE at 2,048 with names spelled is **refuted**: 1.574× ms16k's tokens.
  - The constitutional vocabulary (1,125 base + 899 merges = 2,025 rows) is the supported arm. It
    shortens rows to 0.52× (statements) and 0.65× (proofs) of ms16k.
  - R9's pointer mass `K/(V+K)` rises from 0.0039 to 0.0303 [d★].
  - "Nothing here shows that a model proves more."
- **cst2k as shipped for v5e.** The base re-census gave 1,908 rows, so **V stays 2,560** by the
  pre-registered rule (652 merges). The original proposal was 2,048 rows. `doc/v5e-cst2k-adaptation-2026-10-04.md:3-6`; `doc/v5d-tokenizer-proposal-2026-09-29.md:19`
- **cst2k certification on the v5e view** (all rows pass): `cst2k_round_trip_frac` 1.0, `cst2k_unk` 0,
  `cst2k_spelled_constants` 0, `cst2k_span_alignment_frac` 0.9979880847739037 (≥ 0.995). `reports/S43e-M2-dataset.json`
- **No matched training arm has compared vocabulary sizes.** None exists in this window.

### 2.5 · corpus v5e and `[S43e]`

- **What v5e is.** v5e is the view of the **v5e-mathlibonly Phase B release, build 5**
  (`database_id 0b031c70…`). It uses view `545a1e67…` with 161,461 train rows, cst2k `V_tok` 2,560, `H` 1,024
  index tokens and `K` 128. Names are never served; every constant is a pointer, core token or index token.
  `config/views/v5e-mathlibonly-b5-cst2k.toml:1-11`; `config/gates.toml` `[S43f]` A1/A5
- **`[S43e]` is GREEN.** Selected rows: `reports/S43e-M2-dataset.json`
  - `target_identity_frac` and `slot_identity_frac` 1.0.
  - `write_set_in_base_frac` 1.0 for all three arms.
  - `spelled_names` 0 and `gold_oracle_whole_view_frac` 1.0.
  - `novel_premises_auc_deviation` 0.009282 (≤ 0.05).
- **One bound moved after its measurement, and the move is disclosed.** `surface_probe_auc_folded_max`
  was amended from 0.55 to **0.60** on 2026-10-05, *after* 0.5609 was measured ("a sanity bound against
  a gross tell, not a calibrated one"). The report reads 0.5602. `config/gates.toml:5469-5474`; GAP-M2-042 `reports/gaps/S43e.json`

### 2.6 · `[S43f]` — the first v5e pilot: does a named core beat `none`?

- **Design:** three arms (`none` / `lean_core` 164 / `top100` 100 core constants) × seeds 1, 2 × 100 epochs,
  pilot-40M (47,488,513 parameters). The metric is verified pass@32 on the complement of the ambient floor
  over 1,000 seeded test targets, at v4.33.1 in kernel mode. An arm qualifies iff its paired gain is > 0 at
  both seeds and the 95% target-bootstrap CI excludes 0. Signed before launch. `config/gates.toml:5500-5626`
- **Result** (epoch 100, EMA, 881-target complement) `doc/s43f-report-2026-10-10.md:19-31`; `/data/scmd/data/s43f_v1/score/measurements.json`

  | arm | seed | pass@1 | pass@32 | pass@128 | paired gain vs `none` @32 |
  |---|---|---|---|---|---|
  | none | 1 / 2 | 0.0348 / 0.0345 | **0.1025 / 0.1102** | 0.1352 / 0.1411 | — |
  | lean_core | 1 / 2 | 0.0289 / 0.0274 | 0.0895 / 0.0780 | 0.1170 / 0.1098 | −0.0130 / −0.0322 |
  | top100 | 1 / 2 | 0.0265 / 0.0285 | 0.0808 / 0.0828 | 0.1059 / 0.1137 | −0.0217 / −0.0273 |

  The two-seed mean gains are `lean_core` −0.0226 [−0.0331, −0.0122] and `top100` −0.0245 [−0.0347, −0.0144];
  neither qualifies, so **D7 = `none`**.
- **Controls are clean.** Gold is accepted on 997/1,000 in every arm, and every near miss is rejected.
  The ambient floor is 119/1,000. The epoch-16 stop clause reads 0.666–0.715 against a bar of 0.5.
  `doc/s43f-report-2026-10-10.md:204-207`
- **No run overfits.** Held-out loss is at its minimum by epochs 90–95. Complement pass@32 is still rising
  (+0.040 from epoch 50 to 100 for `none`), so held-out NELBO stops ranking checkpoints before pass@k does.
  `doc/v5e-postmortem-2026-10-12.md:39-44, 343-360`
- **What the model solves: short proofs.** `doc/v5e-postmortem-2026-10-12.md:203-341`
  - Decode error is 0.401–0.419 of complement draws. ≈92% of decode errors are a cst2k template hole
    filled by a non-name token.
  - Solve rate is 84% for 1–8 gold tokens, 27% for 9–16 and ≈1% for 17–64.
  - 92% of accepted draws are a term proof citing a BASE pointer.
- **Why the core arms lose:** a core constant is *named but never shown*. The assembler drops it from
  gold, distractors and context, so the model never reads its statement. `doc/v5e-d7-arms-2026-10-13.md:10-30`
  - Hypotheses H-A and H-B (the post-mortem's two explanations) remain untested.
    `doc/v5e-postmortem-2026-10-12.md:408-421, 741`
- **Record corrections.** `doc/s43f-report-2026-10-10.md:7-48`; `doc/v5e-postmortem-2026-10-12.md:15-22, 659-664`
  - Seeds share their initial weights (`init_seed = 0`): cosine 0.900 with init 0 and −0.00005 with init 1.
    The two-seed CI therefore carries no initialisation variance.
  - The committed `score/` first read D7 "UNREAD" because of a scorer-invocation defect (no
    `--population`/`--r9`). A rescore moved no number and replaced it on 2026-10-13.
- **What it cost:** 97.3 h from launch to full score; ≈14.9 card-days of training (+24% over estimate);
  draws ≈88 card-h (+32%). `doc/v5e-postmortem-2026-10-12.md:568-576`
- **What it cannot claim** `doc/v5e-postmortem-2026-10-12.md:537-562`
  - There is no matched AR arm and no `deps_removed` control.
  - **C1 cannot be addressed.** C2's non-comparative half is consistent. C3 is not tested.
  - The result is not comparable to the corpus_v2 pilot's 0.0706 on heldout600's 502 targets.

### 2.7 · The sampler re-read and X-064 (proof-tree axis)

- **X-064 M0: sequential commitment fixes most syntax failures without a tree.** Committing one token
  per step cuts syntax failures from 0.64 to 0.125 (seed 1) and 0.68 to 0.154 (seed 2), and pass@1 roughly
  triples (0.046 → 0.143). `doc/x064-morning-2026-10-12.md:9-15`
  - It costs **14.8–17.9×** per draw.
  - At equal compute the M0 gain was not significant: +0.036 [−0.00005, +0.072] pooled.
    `doc/x064-morning-2026-10-12.md:140-148`; `doc/tree-proofs-feasibility-check-2026-10-12.md:86`
- **The tree is an exact stand-in for the proof.** Over 186,012 rows, R2/R1 read 0.994855 / 0.994683
  with printer v1 and **1.0 / 1.0** with printer v2 (`7121862`). Every v1 failure was a printer defect.
  `doc/tree-fullcorpus-r1r2-2026-10-11.md:36-37, 189-195`; `doc/x064-morning-2026-10-12.md:54-60`
- **The tree is a bigger decision space, not a smaller one.** `doc/x064-morning-2026-10-12.md:73-100`
  - 1,348 node kinds, 610 of them at 99.9% coverage.
  - 1.29 decisions per cst2k token.
  - A tactic tail cut to `?_` elaborates 0.992; a term hole elaborates 0.474.
- **`l1seq160` at 1,000 targets** (seed 1, n=160, same-card pairing, report-only) `doc/v5e-postmortem-2026-10-12.md:510-533`

  | arm | pass@32 orig → l1seq | gain [CI] | ever solved |
  |---|---|---|---|
  | none | 0.1025 → **0.2254** | +0.123 [+0.102, +0.144] | 124 → 239 |
  | lean_core | 0.0895 → 0.1947 | +0.105 [+0.087, +0.125] | 107 → 210 |
  | top100 | 0.0808 → 0.1926 | +0.112 [+0.092, +0.132] | 97 → 206 |

  - D7 is robust to the sampler: `lean_core` − `none` is −0.031 [−0.052, −0.010] under l1seq.
  - At 3.9–5.5× per candidate, `l1seq` still wins at every matched budget.
- **The maintainer's ruling, 2026-10-13: `l1seq` is the default sampler for v5e campaigns, not for v6.**
  `doc/v5e-postmortem-2026-10-12.md:690`
- **Tree vs sampler is left open.** It is "the maintainer's decision". The tree-training rows
  (X-065…X-078) were measured after this window. `doc/x064-morning-2026-10-12.md:105-111`; `plan/EXPERIMENTS.md` X-066/X-067

### 2.8 · `[S43h]` (X-079) and X-062

- **X-062 (a 401-constant static foundation core) was never run.** The maintainer superseded it by
  `[S43h]` on 2026-10-13, because a static core repeats "named but never shown". `doc/experiments-overview.md:446-458`
- **`[S43h]` asks three questions, one per arm, each against `[S43f]`'s reused `none`:**
  - `lean_core_shown` (164) and `init_shown` (1,164): is a static core useful once it is *shown*?
  - `none_deep`: does a deeper view help? It adds fields, parents and depth-2 context.
  - The rule is `[S43f]`'s, applied per arm. `config/gates.toml:5628-5757`
- **Result** (all eight runs drawn and verified, epoch 100) `/data/scmd/data/s43h_v1/score-final/measurements.json` (2026-10-22 09:16Z)

  | arm | pass@32 s1 / s2 | paired gain s1 / s2 | 95% CI | qualifies |
  |---|---|---|---|---|
  | none (reused) | 0.102468 / 0.110177 | — | — | — |
  | lean_core_shown | 0.106308 / 0.103002 | 0.00384 / −0.007174 | [−0.011246, 0.008014] | false |
  | init_shown | 0.099158 / 0.104288 | −0.00331 / −0.005889 | [−0.013583, 0.004535] | false |
  | none_deep | 0.088076 / 0.098698 | −0.014392 / −0.011478 | **[−0.021203, −0.005096]** | false |

  - Showing the core removes `[S43f]`'s loss but buys no gain.
  - The deeper view is significantly *worse*.
  - The min-validation-loss paired read is **not computed**: the scorer reads 16/50/last only.
    `doc/experiments-overview.md:473-475`
- **A site power loss (2026-10-15 15:55Z) killed every workstation run.** Runs resumed from their
  last checkpoints; the partial seed-2 draw was quarantined. `plan/EXPERIMENTS.md` X-079

### 2.9 · The v5e training review (the "loss scale" question)

*The source is `doc/v5e-training-review-2026-10-18.md`, commit `265797a` on branch
`worktree-bridge-cse_01B7J6HHAbYwvZk5u9LiywnE`, a local branch on node1 that has not been pushed;
the write-up is therefore **not in this repository yet**.*

- **Train ≈ val is pad dilution, not generalisation.** `pad_norm = "base"` puts the `<pad>` tail in the
  denominator, so each logged number is content loss × the canvas's content share.
  - Training averages 133 positions per example (content share 0.233).
  - The held-out script averages 325–378 (content share 0.141–0.148).
- **The real generalisation gap is small.** Length-matched, the seen/unseen content-loss gap is **1.17× at
  epoch 100**, opening from 1.01× at epoch 10. No run overfits.
- **Logged losses are not comparable across batchings.** The same rows and weights read a raw loss
  ×4.3 higher in length-bin order.
- **The decoder does read the context.** Rolling BASE to another row raises content loss ×1.67, rolling the
  target ×1.37, both ×2.14. Pointer top-1 within the block is 0.48 (chance 0.008).
- **The identical `none_deep` epoch-16 pointer reads are a coincidence, not a bug.** The reader gave
  0.666468 for both seeds; re-read on other row counts the seeds differ, and the stored rows stand.
- **A real shared defect remains:** the gradient is scaled by the same canvas denominator, so long proofs
  are under-weighted (RV-11, never implemented). This became v6's X-086. `plan/EXPERIMENTS.md` X-086

### 2.10 · Context: "the picture in one slide" (dated 2026-09-22, pre-v5e)

- **0.070565 is the pilot's verified pass@32 on the 502-target held-out complement.** The full heldout600
  reads 0.163704 against a 15-tactic battery's 0.163333. The figure re-derives exactly from its source.
  `doc/ceiling-review-2026-09.md:40-41, 64-66`; `doc/experiments-overview.md:16-21`
- **The levers it lists as ruled out** were all measured on corpus_v2/v3 pilots *before* this window:
  - scale 47M → 145M;
  - sampler temperature/steps;
  - the signature channel;
  - peak LR;
  - held-out loss as a selection signal;
  - the P17 objective knobs;
  - K8/K16.

  `doc/experiments-overview.md:25-33`
- **The slide's open item was the corpus**, which "no experiment on this list touches". This phase
  attacked that item. `doc/experiments-overview.md:35-39`
- **The slide's number is not a v5e baseline.** v5e's complement (881 of test1000, floor 0.119) shares
  23 targets with heldout600. `doc/v5e-postmortem-2026-10-12.md:552-561`

### 2.11 · Not measured, in flight, or superseded at window end

- **X-029…X-032 (schedule round) and X-049…X-053 (noise curriculum):** no result located in either
  checkout's register or overview. `plan/EXPERIMENTS.md`; `doc/experiments-overview.md:382, 400`
- **X-074 (matched flat AR at v5e geometry):** CODE PARTIAL, queued 2026-10-24. No diffusion-vs-AR
  reading exists on v5e. `plan/EXPERIMENTS.md` X-074
- **`deps_removed` controls:** never drawn for `[S43f]` or `[S43h]`.
- **`[S43h]` min-loss paired read:** awaits a scorer extension.
- **X-056…X-061:** these rows live on other branches and are absent from both registers. `plan/EXPERIMENTS.md` X-062 ID note
- **corpus_v5d's full Mathlib+FLT build (B-7):** not reviewed. v5e superseded it as the trained corpus,
  and `[S43d]` was never emitted. `reports/SCOREBOARD.md` (no S43d row)

---

## 3 · The v6 programme, and closing out v5e (2026-10-12 → 2026-10-29)

### 3.1 · Status at the last recorded snapshot (deck of 2026-10-29 00:40Z)

| what | where | since | latest recorded | ETA as recorded | source |
|---|---|---|---|---|---|
| **A0** (X-081), `pilot40m-v6-none` s1 | top GPU0 (RTX 5080) | 2026-10-28 15:00Z; resumed 18:26Z | step 27,109 at 00:37Z 29 Oct, 0 compile events | 1× ~Sat 31 Oct 23:30Z; epoch 90 ~Sat 7 Nov 13Z [d] | `doc/orchestrator-deck.md:24-28` |
| **A1** (X-080), `pilot40m-v6-a1` s1, the bridge check | top GPU1 (RTX 5080) | same | step 33,019 at 00:37Z 29 Oct | 1× ~Sat 31 Oct 05:30Z; epoch 90 ~Thu 5 Nov 13Z [d] | `doc/orchestrator-deck.md:24-28`, `plan/SCHEDULE.toml:149-170` |
| **Stage B** (X-090), training-free probe draws on a v5e checkpoint | node1 4090 + CPU verify | 2026-10-27 01:41Z (block start) | 74/88 draw jobs, 37/51 verifies | block end 2026-10-29 03:00Z; vb2 re-runs chained after | `doc/orchestrator-deck.md:33-34`, `plan/SCHEDULE.toml:111-120` |
| X-074 flat AR s2 | ws-rtx4090 | 2026-10-27 02:04Z | 0.69 s/step, 13,881 steps left at 00:37Z | ~29 Oct 03:20Z | `plan/SCHEDULE.toml:122-131` |
| X-074 flat AR s1 | third GPU1 | 2026-10-27 12:07Z | 0.80 s/step, 89,339 left | ~29 Oct 20:30Z | `plan/SCHEDULE.toml:100-109` |
| X-072 s1 | third GPU0 | 2026-10-27 10:12Z | 0.94 s/step, 99,213 left | ~Fri 30 Oct 02:30Z | `plan/SCHEDULE.toml:171-180` |

- **Everything above is in flight.** The deck reads no result: "No Stage B, E3, race or gen-1 result is read here" (`doc/orchestrator-deck.md:96`).
- **Stage B's vb2 jobs timed out.**
  - kcap8 and kcap16 hit 10,152 s each, against a declared 56 min. They are re-queued with measured budgets.
  - kfill128 hit 13,197 s. The maintainer ruled a seeded 160-target subset, logged as a "DISCLOSED DEVIATION".
  - V-B2 is "DESCRIPTIVE ONLY (… no Stage B decision reads it)".
  - Source: `plan/queue/2026-10-29-node1-stageb-vb2-rerun.toml:8-21`.
- **X-071 s2 and X-072 s2 completed epoch 100** on top. Their draws need a 4090 (`doc/orchestrator-deck.md:73`). No pass@k exists yet for X-071, X-072, X-074 or X-075.

### 3.2 · v5e closed out: the code-tree campaign (K7/K8)

The improved-sampler re-read (`l1seq160`) and `[S43h]` are reported in §2.7 and §2.8.

**K7/K8, the code-tree campaign (X-066 flat, X-067 tree, X-068 tree-AR).** Scored 2026-10-27 23:58Z by `tt-score`,
6/6 jobs, epoch 100, 881 complement targets (`/data/scmd/data/tt_v1/score/tt-score/SUMMARY.json`; `doc/orchestrator-deck.md:77-81`).

| complement | pass@32 s1 | pass@32 s2 | pass@1 s1 / s2 | pass@128 s1 / s2 |
|---|---|---|---|---|
| flat_ctl (X-066) | 0.218579 | 0.242459 | 0.136159 / 0.148347 | 0.250687 / 0.27279 |
| tree (X-067) | 0.196637 | 0.202283 | 0.046793 / 0.049269 | 0.257803 / 0.258952 |
| tree_ar (X-068) | 0.297369 | 0.303173 | 0.226022 / 0.217345 | 0.320056 / 0.330772 |

- **K7, tree − flat_ctl: FIRES.**
  - Gains −0.021942 / −0.040176; two-seed mean −0.031059, CI [−0.048267, −0.013348].
  - Signed reading: "the tree is not credited over the flat path at this scale".
  - Sources: `SUMMARY.json` `tt.k7*`; `tests/fixtures/tree_train_prereg.json` `decision_rules`.
- **K8, tree − tree_ar: FIRES.** Gains −0.100732 / −0.100891; mean −0.100811, CI [−0.122934, −0.079312] (`SUMMARY.json` `tt.k8*`).
- **Every validity row passes:** gold control 0.997; unverified 1 of 960,000; 0 verdict conflicts; 0 tree-sampler bug states; every draw on a 4090.
- **Matched compute (report-only).** K7 tree 0.199412 at k = 34 vs flat 0.218579 at 32 (seed 1); 0.192843 at k = 26 vs 0.242459 (seed 2) (`tt.matched_compute`).
- **No gates.toml row and no interpretation.**
  - The prereg says "Nothing here is a config/gates.toml row".
  - The deck makes no interpretation ("WP-M's and the tree-train session's to write, and yours to decide") (`doc/orchestrator-deck.md:94-95`).

### 3.3 · The v6 corpus: the v6a view, then v6b

- **The v6a encode view.**
  - Built 2026-10-20: 18:11:11 wall, peak 19.7 GB.
  - 981,826 rows read, **556,042 emitted** (print 432,393 / term 123,649).
  - Test rows: mathlib 964 / p2m 636 / ns_euler 226 / init 1,001 / std 996. **Train rows: 552,219.**
  - Mathlib carry of test1000: 975 resolved and 805 statement-identical. 793 keys enter the bridge.
  - Sources: `doc/v6-view-build-2026-10-19.md:169-190`; `doc/v6-gen1-implementation-2026-10-19.md:955-956`.
- **Tokenizer `cst2k_v6`: word floor 20, ruled.**
  - At floor 10 the base has 3,038 rows against V = 2,560, so the fit would have refused.
  - At floor 20: 2,257 rows and 303 merges. It refuses 7,952 of 628,778 train proofs (1.26%).
  - Source: `doc/v6-gen1-implementation-2026-10-19.md:99-105`.
- **Index pool H = 1,024 (ruling R16).** The rule returns 1,024 at 0.08% overflow; R9's 2,048 rested on the stand-in view's 0.34%. Pilot tier: 47,744,513 parameters (`doc/v6-view-build-2026-10-19.md:223-230`; `doc/v6-gen1-implementation-2026-10-19.md:937-939`).
- **Lt/Ly kept at 1,024/512, disclosed (ruling R17).**
  - The pins refuse 59,116 candidates (≈ 9.6%): 38,489 targets over Lt (38,410 kernel-term, "mostly FLT") and 20,627 proofs over Ly.
  - 11% of assembled slots are cut at Lp 256.
  - Source: `doc/v6-view-build-2026-10-19.md:232-240`.
- **Negative: v6a's held-out split leaked by module.**
  - init, std and ns_euler were drawn per row, so "98.7–99.9 % of those targets have a trainable sibling in their own module".
  - **Decision:** rebuild as v6b with held-out **design A**: whole-module draws plus a never-evaluated `held` side.
  - Source: `doc/v6b-holdout-2026-10-24.md:14-20`.
- **The v6b view (r2).**
  - Built 2026-10-26 03:55:48Z: 11 h 21 min, peak 33.9 GB.
  - **529,986 trainable rows.** The view ships 556,042 and holds out 26,056: 4,098 evaluated + 21,958 `held`.
  - 8,282 steps/epoch. **1× read at epoch 30 (248,460), 3× at 90 (745,380).**
  - A1 keeps 201,912 rows. The bridge keys are unchanged at 793.
  - Source: `doc/v6-gen1-implementation-2026-10-19.md:1164-1175`.
- **The r1 build crashed with SIGSEGV at row ~580k.** It "did not recur on the same code and CPUs, which points at node1's hardware"; Memtest86+ is still owed (`doc/v6-gen1-implementation-2026-10-19.md:1165-1166`; `doc/orchestrator-deck.md:44`).
- **The v6b tree sidecar (for A4).** The first build hit a `RecursionError` (fixed in `b2a92f0`); the rebuild encoded 555,986 of 556,042 view rows (`doc/v6-gen1-implementation-2026-10-19.md:1183-1190`).

### 3.4 · Gen-1 arms: design, rulings and what exists

- **Where the design lives.**
  - The arms deck (r3/r4/r5) is "publish-only by ruling" and sits in Dropbox. Its sha256s are pinned in `doc/v6beta-arms-2026-10-19.md:15-36`.
  - Rulings R1–R22: `doc/v6-gen1-implementation-2026-10-19.md:42-67`.
  - The model-choices report (MC-01…MC-15) is not in this repository yet (Appendix B). The deck: "no MC ruling blocks A0 (… frozen into the v6b view and configs, or ruled in R16–R22)" (`doc/orchestrator-deck.md:69-70`).

| id | arm | state at the last record | source |
|---|---|---|---|
| X-081 | A0, full-v6 baseline; the control for every arm | **TRAINING** (§3.1) | `plan/EXPERIMENTS.md` |
| X-080 | A1, mathlib+Init+Std (one knob). Bridge: \|paired mean pass@32 diff\| ≤ 0.02 vs v5e `none` on the carried rows | **TRAINING** (§3.1) | `plan/EXPERIMENTS.md` |
| X-082 | A4, tree proofs | CODE READY; not launched | `plan/EXPERIMENTS.md` |
| X-083 | A6, dynamic vocabulary | CODE PARTIAL; its view waits on a links sidecar | `plan/EXPERIMENTS.md`; impl `:1150-1152` |
| X-084 / X-085 / X-088 / X-089 | A8 curriculum / A5 matched AR / A1b filler control / A0 seed 2 | CODE READY; not launched | `plan/EXPERIMENTS.md` |
| X-086 | A2, content-share normalisation | CODE PARTIAL; R8's clip measurement comes first | `plan/EXPERIMENTS.md` |
| X-087 | eval-only reads | CODE READY; waits on A0's checkpoints | `plan/EXPERIMENTS.md` |
| X-091 | V-C3a mention-graph bias | CODE PARTIAL; prereg UNSIGNED; no GPU pre-flight | `plan/EXPERIMENTS.md` |
| X-092 | A6 entry-pointer escape (CPU toy sweep) | queued, **not run**: its out dir holds only `inert-check.json` | `plan/EXPERIMENTS.md`; `/data/scmd/scratch/v6/wp-p/x092/` |

- **`[S50]`/`[S50b]` are UNSIGNED drafts.**
  - Pins: 160 draws per target; `draws_min` 33; `sampler_steps` 512; `min_abs_gain` 0.02 with Holm; `decision_stratum = "all"` ("8+" is the maintainer's one-line switch); `bridge_tolerance` 0.02 (`doc/v6-gates-draft-2026-10-19.toml:381-423`).
  - Until they are signed, draws run under `--draw-stage S43f` (`doc/v6-gen1-implementation-2026-10-19.md:1152-1153`).
  - The signature is the deck's decision 1, "needed by ~Sat 31 Oct 05Z (A1's 1×)" (`doc/orchestrator-deck.md:42`).
- **R19 moved the reads to whole epochs.** The scorer's headline rule had selected no v6 checkpoint (WP-M V12-01 BLOCKER). Gen-1 launches are non-gate under R22 (`doc/v6-gen1-implementation-2026-10-19.md:64,67`).

### 3.5 · Measurements that drove decisions before launch

- **Verifier on renamed rows → R1 `derive`.**
  - 50 compaction-changed gold rows: `reject` accepted 40/50, `derive` 50/50.
  - Trees dumped on original text: R1 = R2 = 1,502/1,502. Served text: R1 1,469/1,502.
  - Source: `doc/v6-gen1-implementation-2026-10-19.md:71-94`.
- **Init/Std gold blocker: real, and fixed.** [S43f]'s command audit verifies Init 0/50 and Std 0/50; the oracle-side axiom audit verifies Init 49/50, Std 50/50, mathlib 50/50 (`:79-80` of the same file).
- **Verifier citation check (an accept-rule change for S50).**
  - 0 of 396 previously accepted candidates become `refused_citation`. That bounds the pooled rate "below about 0.76% (95%)".
  - 0 search-tactic tokens in 7,337 accepted and 3,000 gold texts.
  - Source: `doc/s50-citation-check-2026-10-24.md:137-145`.
- **Curriculum trigger → R2 at 0.75%.**
  - Per-read sd on the union key is 0.103%. So 1% stands (9.7 sd) and 0.5% does not (4.8 sd).
  - Source: `doc/v6-gen1-implementation-2026-10-19.md:112-121`.
- **GAP-M3-006 → closed-at-S50 by R21** (cross-attention init 0.1 on the DV tiers).
  - A disclosed residual remains: escape in 4 of 8 seeds at 1,000 steps and 7 of 8 by 4,000; seed 3 is at chance (0.14) at 8,000.
  - Source: `reports/gaps/S50.json`.
- **Hardening (WP-M).** 118 findings: 89 confirmed, 2 refuted. 0 of 207 identity keys moved across 13 fix batches (`doc/v6-gen1-implementation-2026-10-19.md:1031-1045`).
- **Two loop defects, repaired by WP-N.**
  - The per-epoch K-bucket pass took ~14 min, ≈ 20 h of idle card over the trunk. 8 workers bring it to 2.3 min.
  - `[eval].at_step_zero` was inert.
  - Source: `:965-972,997-1023` of the same file.
- **Science audit (WP-S1).**
  - Finding: "the pooled held-out pass@32 mostly measures short, verbatim template recall".
  - Response: v6 reads now carry length × novelty strata, D0/NEAR1 twins, pointer recall and a module-cluster bootstrap.
  - Twin counts on v6b: mathlib 408 / 506 of 961; init 602 / 693 of 1,011; std 757 / 806 of 1,157.
  - Source: `:1222-1246`.
- **Verify throughput (WP-S3/S4).** Every check had 0 verdict mismatches.

  | check | wall-time speedup |
  |---|---|
  | E1, `heavy` packing | 1.88× |
  | E2, `heavy` packing | 1.48× |
  | E3, shared bisect at arity 16 | 1.83× |
  | Live check: K7's whole flat_ctl s2 job, verdicts byte-identical | 54,190 → 20,134 s (2.69×) |

  - **Decision:** the v6 launcher now defaults to `heavy` + `shared` ×16.
  - Source: `:1310-1328`.

### 3.6 · Gen-1 launch, pre-flights, and the step-0 eval / flex compile finding

- **The 400-step pre-flights passed** (14:54Z/14:56Z, 28 Oct), both on the 16.3 GB RTX 5080s.

  | arm | ms/step | VRAM |
  |---|---|---|
  | A0 | 1,174 | 9.66 GB |
  | A1 | 872 | 9.35 GB |

  - A0's steps carry 1.26× A1's tokens; tokens/s are within 5% (`doc/orchestrator-deck.md:24-26,64-67`).
- **Finding: training ran on the unfused flex kernel.**
  - The step-0 held-out eval runs under `no_grad` and shares dynamo's per-frame `recompile_limit` (8) with training.
  - Training's K × length shapes overflowed it, so the flex cross-attention ran **unfused** from step 1.
  - Cost: A0 1,418 vs 1,174 ms/step; A1 1,204 vs 872; VRAM 13.6 vs 9.7 GB.
  - The pre-flights read `ok` because the step-0 read was off and they read `metrics.jsonl` only.
  - Sources: `doc/v6-gen1-implementation-2026-10-19.md:1330-1340`; `doc/orchestrator-deck.md:52-54`.
- **Fix and resume.**
  - `a0f8512` raises the budgets to 64 per frame / 1,024 per process.
  - A `CompileWatch` records limit hits and unfused-flex warnings as run events; `read-preflight` fails on either.
  - The trunks stopped at step 8,282 and resumed 18:26Z on `f143314`.
  - After the resume: 336k / 350k tok/s, 0 recompile events, peak allocation 10.30 / 9.82 GB.
  - **Disclosure:** steps 1–8,282 of both arms ran the unfused kernel, "identical in both arms".
  - Sources: `doc/v6-gen1-implementation-2026-10-19.md:1342-1348`; `doc/orchestrator-deck.md:54-61`.
- **The allocator reserve is tight.** nvidia-smi shows 13.8 / 15.2 GB held on 16.3 GB cards, and no run row logs it; wider arms get `expandable_segments:True` (`doc/orchestrator-deck.md:58-60`).
- **The pointer channel is healthy** (GAP-RUNS-016's lesson). pred/gold 0.62 / 0.69 at steps 7,501–10,000, against v5e's 0.64 (`doc/orchestrator-deck.md:62`).
- **One CUDA check is still owed.**
  - The record wants a pre-flight from the fixed code **with the step-0 read on**, showing zero fallback events and step-0-off tok/s (`doc/v6-gen1-implementation-2026-10-19.md:1349-1351`).
  - The deck's verification covers resumed trunks, which skip the step-0 read. No file records the owed check as run.

### 3.7 · No result in this phase

- **X-055:** CODE READY but "no checkpoint trained on v5b exists" (`plan/EXPERIMENTS.md`).
- **X-056:** no row on either tree. X-062's row says X-056…X-061 "are taken on other branches" (`plan/EXPERIMENTS.md`).
- **X-093:** no file on either tree mentions it.
- **X-073 and X-076–X-078:** registered only.
- **X-071, X-072, X-074, X-075:** training only, no draws. X-075's 6+5 rung "needs 24 GB or a design change" (`plan/EXPERIMENTS.md`).
- **Stage B:** nothing read yet (§3.1).

---

## Appendix A · Open gaps

The table lists every gap id whose latest ledger entry is in an `open-…` state. The latest entry is
taken by stage order across `reports/gaps/*.json`, because a later stage's ledger restates the gaps
it carries forward. It was generated from the JSON at this commit. The ledgers are the authority:
re-derive the table from them, don't edit it.

As of this commit: **119 gap ids**, of which 67 are open, 25 have a fix implemented or landed, 24
are closed and 3 are superseded. The open ones are 24 major, 14 medium, 25 minor and 4 low; none is
blocker or high severity.

| gap | ledger | severity | state | summary |
|---|---|---|---|---|
| GAP-M2-008 | `reports/gaps/S7b.json` | major | `open-measured-at-S7b` | A HYPOTHESIS CANNOT BE UNIVERSE-POLYMORPHIC, and the hypothesis-style substrate was chosen without this being on the list of costs. A universe parameter of a… |
| GAP-M2-010 | `reports/gaps/S8b.json` | low | `open-filtered-at-S8b` | S3's deps contain position-impossible entries: 958 targets citing THEMSELVES and 137 citing an own-module premise declared at or below them, 1,107 deps in al… |
| GAP-M2-012 | `reports/gaps/S8b.json` | medium | `open-red-at-S8b` | `[S8b].mixture_realised_maxdev = 0.0041` gates the realised distractor mixture — the row is `assemble.tier_mix_maxdev` — and the `sibling` tier cannot be fil… |
| GAP-M3-002 | `reports/gaps/S9.json` | medium | `open-measured-at-S9` | `perm_rel_err_fp32_max = 1e-5` no longer has the ~20x margin it was pre-registered with, and how close it sits depends on the CARD. On this laptop's RTX 4090… |
| GAP-M3-003 | `reports/gaps/S9.json` | medium | `open-red-at-S9` | `bf16_argmax_agree_min = 1.0` holds at the pilot tier and FAILS at the main tier on BOTH hosts: 0.994401 on the laptop, 0.995469 on node1, over 200 permutati… |
| GAP-M5-001 | `reports/gaps/S11.json` | medium | `open-measured-at-S11` | `[S11.thresholds].steps_per_epoch = 2848` and `total_steps = 284800` describe a corpus that no longer ships. Both were derived in §8.1 from 182,250 examples/… |
| GAP-M5-004 | `reports/gaps/S11.json` | low | `open-at-S11` | `[S11].required_tiers` includes `gpu24` and the tier has not run. S11 was built on hyperlolipop (RTX 4090 Laptop, 16 GB, torch 2.13.0+cu130) and `conftest.py… |
| GAP-M5-006 | `reports/gaps/S12.json` | medium | `open-not-yet-under-test` | §2.3's "VRAM — not binding" is FALSE at `Lp = 80`, and the correction is unmeasured on the host it is about. P4 measured pilot-40M on node1 at micro-batch 32… |
| GAP-M5-009 | `reports/gaps/S12.json` | medium | `open-not-yet-under-test` | `scmd.train.run.ShardSource.from_host` — the only path that reaches corpus_v2 — has never run. It needs `$data_root/corpus/extract_v2/records.jsonl` (707 MB)… |
| GAP-M5-011 | `reports/gaps/S12.json` | low | `open-not-yet-under-test` | `supervise.loader_cpus` and `supervise.loader_workers` are declared in every config, carried into `RunSpec`, and acted on by nothing. `scmd.train.run.Runner`… |
| GAP-M1-004 | `reports/gaps/S15.json` | medium | `open-measured-at-S15` | RENUMBERED FROM GAP-M1-003, WHICH WAS ALREADY TAKEN: `reports/S1-M1-lean.json` has carried GAP-M1-003 since `9247994` for an unrelated finding (pool speedup… |
| GAP-M7-003 | `reports/gaps/S15.json` | medium | `open-worked-around-at-S15` | §6's repair loop needs two things from a failed verdict — WHERE Lean complained and the candidate's tactic spans — and `scmd.lean.verify.Verdict` carries nei… |
| GAP-M7-006 | `reports/gaps/S15.json` | low | `open-worked-around-at-S15` | `plan/P7-eval/grounding.md` lists `ckpt_tiny` (S12) among the fixtures this stage consumes and it does not exist. The exit criterion "the five §9 ablations r… |
| GAP-RUNS-001 | `reports/gaps/S16.json` | minor | `open-disclosed-at-S16` | `[S16].peak_vram_gb_max = 11.533` is derived from a measurement that had no EMA, and every real run has one. The 10.485 GB micro-16 figure comes from `scmd.m… |
| GAP-RUNS-003 | `reports/gaps/S16.json` | minor | `open-inherited-at-S16` | The smoke does not exercise §6's tactic-granularity masking. `configs/base.toml` declares `[objective].p_tac = 0.0` and every config inherits it, because `Md… |
| GAP-RUNS-005 | `reports/gaps/S16.json` | major | `open-measured-at-S16` | THE GOLD CONTROL DOES NOT READ 1.0, SO `run.pass1_nonzero` HAS A HARNESS CEILING AND EVERY pass@1 IN THIS PROJECT SITS UNDER IT. `s16-pass1 --gold-control` s… |
| GAP-RUNS-007 | `reports/gaps/S16.json` | major | `open-measured-at-S16` | **S16 IS RED ON `run.grad_norm_settled` — 189.499 against a bound of 5.0 [m] node1 — AND THE ROW IS NOT MEASURING THE QUANTITY ITS OWN CLAUSE NAMES.** `[S16]… |
| GAP-M1-005 | `reports/gaps/S17.json` | minor | `open-disclosed-at-S17` | `prepare_targets`' `value_sep`/header recovery reads the LOCAL mathlib bytes with no consistency guard: it slices `src[char_start + len(stmt_source) : ...]`… |
| GAP-M1-016 | `reports/gaps/S17.json` | minor | `open-measured-at-S32` | **THE EXTRACTION AND THE DEPS PASS ELABORATE THE SAME FILE AND DISAGREE ON 8 DECLARATIONS** [m] node1 2026-08-23, over the corpus_v4 sweep. `resolve-deps` re… |
| GAP-M2-002 | `reports/gaps/S17.json` | minor | `open-escalated-to-S17` | **THE BM25 `k1`/`b` RE-DECISION THE PLAN KEYED TO S16 DID NOT HAPPEN, AND ITS OWN ESCAPE CLAUSE IS WHAT APPLIES.** Filed on S17's ledger rather than moved on… |
| GAP-M2-011 | `reports/gaps/S17.json` | minor | `open-narrowed-at-S17` | **`k_freq_maxdev` IS RED FOR A REASON THAT HAS NOTHING TO DO WITH GOLD BEING SQUEEZED OUT OF `BASE`, AND NOTHING SAID SO.** Filed on S17's ledger rather than… |
| GAP-M2-013 | `reports/gaps/S17.json` | minor | `open-measured-at-S17` | A DUPLICATE NAME'S SPLIT SIDE IS DECIDED BY ITS FIRST RECORD'S FILE, AND ITS GOLD SET BY ITS LAST DEPS ROW. corpus_v2 carries 9 rows under 8 duplicated names… |
| GAP-M2-014 | `reports/gaps/S17.json` | minor | `open-measured-at-S17` | **`cmd_build` NEAR-DUPLICATE-CHECKS ONE SPLIT OF THREE, AND AGAINST A TRAIN SIDE THE ARMS NEVER SAW.** `scmd/data/cli.py` calls `near_duplicate_pairs(splits[… |
| GAP-M2-020 | `reports/gaps/S17.json` | medium | `open-measured-at-S17` | **THE `retrieval-hard` TIER RANKS PREMISES BY A STRING THE MODEL IS STRUCTURALLY DENIED, AND `bm25.py`'s DOCSTRING ASSERTS THE OPPOSITE.** `scmd/data/bm25.py… |
| GAP-M3-005 | `reports/gaps/S17.json` | major | `open-measured-at-S17` | THE DUAL OF GAP-M3-004'S INVARIANT DOES NOT HOLD: above `temperature = 0` a taken position commits the DRAW (`sample.py` `commit = where(rankable, pred, gree… |
| GAP-M4-003 | `reports/gaps/S17.json` | minor | `open-measured-at-S32` | **`PureTokenizer.decode` DROPS A LEADING SPACE THAT THE HF DECODER PRESERVES, AND THE IDS ARE IDENTICAL** [m] node1 2026-08-22. On `' /-\nhello\n-/\n'` the t… |
| GAP-M7-007 | `reports/gaps/S17.json` | major | `open-measured-at-S17` | **THE AMBIENT FLOOR: A ZERO-PARAMETER POLICY SCORES 0.2650 ON THE TARGETS R4 IS DECIDED OVER, AGAINST THE 47.2M-PARAMETER PILOT'S 0.10375** [m] hyperlolipop… |
| GAP-M7-008 | `reports/gaps/S17.json` | major | `open-measured-at-S17` | **THE pass@1 DRAW IS NOT REPRODUCIBLE ACROSS HOSTS, AND THE DISCORDANCE IT PRODUCES IS LARGER THAN THE GAP `[S17]` CONDITION 2 ASKS FOR.** [m] 2026-08-09, th… |
| GAP-M7-009 | `reports/gaps/S17.json` | minor | `open-recorded-at-S17` | THE STAGE-1 SCREEN'S DIVERSITY FLOOR WAS AMENDED POST-HOC AND THE AMENDMENT IS NOT FULLY DEFENSIBLE. `plan/P8-gate/sampler-screen.md` §4's `distinct_frac >=… |
| GAP-RUNS-006 | `reports/gaps/S17.json` | major | `open-decomposed-at-S17` | **THE ZERO-GOLD STRATUM HAS TWO CAUSES AND THEY ARE NOW SEPARATED: 46,820 GENUINELY ZERO-DEPENDENCY PROOFS PLUS 13,926 EXTRACTION ARTEFACTS.** Filed on S17's… |
| GAP-RUNS-008 | `reports/gaps/S17.json` | major | `open-measured-at-S16` | **MISSING GOLD: 12,997 of corpus_v2's 196,929 parsed blocks (6.5998%) HAVE A GOLD PROOF THAT CITES A PREMISE THEIR OWN `BASE` DOES NOT CONTAIN** [m] node1, `… |
| GAP-RUNS-010 | `reports/gaps/S17.json` | minor | `open-disclosed-at-S17` | **R4'S TWO ARMS RAN FROM DIFFERENT COMMITS AND NOTHING IN THE PROJECT COMPARES THEIR CODE** (WORK_REVIEW WR-78). Recorded [m] 2026-08-07 from node1's checkpo… |
| GAP-RUNS-011 | `reports/gaps/S17.json` | major | `open-measured-at-S17` | **R4'S MATCHED 100-EPOCH SCHEDULE IS NOT NEUTRAL BETWEEN THE ARMS: IT IS NEAR-OPTIMAL FOR THE DIFFUSION ARM AND 92 EPOCHS PAST THE AR ARM'S OPTIMUM.** MEASUR… |
| GAP-RUNS-012 | `reports/gaps/S17.json` | minor | `open-disclosed-at-S17` | **`ckpt.retain = 16` PERMANENTLY DESTROYED EPOCHS 17-84 ON BOTH R4 ARMS, AND WITH THEM THE SCMD ARM'S HELD-OUT MINIMUM.** The surviving checkpoints are exact… |
| GAP-RUNS-013 | `reports/gaps/S17.json` | major | `open-measured-at-S17` | **`--per-draw-seed` DOES NOT MAKE DRAW *d* THE SAME DRAW IN TWO RUNS, AND THE SATURATION PRE-REGISTRATION MISSED BECAUSE OF IT.** Over the p64 and p256 runs… |
| GAP-RUNS-020 | `reports/gaps/S17.json` | major | `open-measured-at-S17` | **BOTH FINISHED R4 ARMS HAVE DRIFTED FROM THE CONFIG THEY WERE TRAINED UNDER, SO NEITHER CAN `--resume`** [m] hyperlolipop 2026-08-19. node1's store records… |
| GAP-RUNS-015 | `reports/gaps/S18.json` | major | `open-measured-at-S18` | `[S18].peak_vram_gb_max = 13.870` IS EXCEEDED BY THE RUN IT GATES, AND THE PIN IS STRUCTURALLY UNABLE TO BE RIGHT: it derives a TRAINING peak from a pass tha… |
| GAP-RUNS-016 | `reports/gaps/S18.json` | major | `open-measured-at-S18` | MAIN-150M TRAINED FOR 263,800 STEPS WITHOUT SEEING A SINGLE POINTER LABEL, AND NOTHING WAS BUILT TO NOTICE. `configs/main150m.toml` sets `tokenizer = "ms32k"… |
| GAP-M1-011 | `reports/gaps/S21.json` | minor | `open-bounded-at-S21c` | [Filed as GAP-M1-011 in the laptop's uncommitted S21.json on 2026-08-11; renumbered GAP-M1-011 at the 2026-08-16 reconciliation because node1's unfetched lin… |
| GAP-M1-015 | `reports/gaps/S21.json` | medium | `open-bounded-at-S21e` | A DIAGNOSTIC THAT TRIES SEVERAL HEADERS IN ONE REPL SESSION HOLDS ONE MATHLIB-SIZED ENVIRONMENT PER ATTEMPT, AND THE OBVIOUS IMPLEMENTATION OF GAP-M1-014's B… |
| GAP-M2-016 | `reports/gaps/S21.json` | medium | `open-measured-at-S21d` | `[S19]`'s admission bar is a LEXICAL DECLARATION COUNT (`source_usable_proof_decls_min = 100`), and a lexical count cannot tell thousands of proofs from a ha… |
| GAP-M2-018 | `reports/gaps/S21.json` | major | `open-measured-at-S21c` | [Filed as GAP-M2-018 in the laptop's uncommitted S21.json on 2026-08-11; renumbered GAP-M2-018 at the 2026-08-16 reconciliation because node1's lineage took… |
| GAP-M2-019 | `reports/gaps/S21.json` | major | `open-undiagnosed-at-S21c` | [Filed as GAP-M2-019 in the laptop's uncommitted S21.json on 2026-08-11; renumbered GAP-M2-019 at the 2026-08-16 reconciliation because node1's lineage took… |
| GAP-M2-021 | `reports/gaps/S21.json` | medium | `open-measured-at-S21e` | A SOURCE WHOSE EVERY FILE FAILED IS RECORDED `done`, AND `done` IS TERMINAL, SO `--retry-failed` WILL NEVER RE-PLAN IT. `execute` (tools/corpus/sweep_sources… |
| GAP-M2-022 | `reports/gaps/S21.json` | medium | `open-measured-at-S21e` | THE EXTRACTION SCREEN IS CUMULATIVE BUT IS EVALUATED PER SOURCE, SO ONE SOURCE'S DEFECT REDDENS EVERY SOURCE EXTRACTED AFTER IT. `cmd_extract_corpus` compute… |
| GAP-M2-023 | `reports/gaps/S21.json` | major | `open-measured-at-S21e` | THE EXTRACTION POPULATION IS SOURCE FILES AND THE NAME-TABLE POPULATION IS BUILT MODULES, AND WHERE THEY DIFFER A DEPENDENCY IS LOST SILENTLY. `enumerate_sou… |
| GAP-M2-027 | `reports/gaps/S21.json` | minor | `open-measured-at-S21f` | THE FREEZE'S NEAR-DUPLICATE ROW PASSES AT 0.00392 AND ITS PRETTY-PRINTED-TYPE SIBLING READS 0.009762 -- 1.95x THE SAME BOUND -- AND NOTHING RECORDS WHY THE J… |
| GAP-M2-028 | `reports/gaps/S21.json` | minor | `open-measured-at-S21f` | GAP-M2-013's EXPOSURE ON corpus_v3 IS EXACTLY 80 EXAMPLES, AND THIS IS THE FIRST TIME IT HAS BEEN A NUMBER. This is a MEASUREMENT of GAP-M2-013 (`reports/gap… |
| GAP-RUNS-014 | `reports/gaps/S24.json` | minor | `open-measured-at-S24` | `[S24]`'s only gated row reads `verdict: fail` for a COVERAGE reason and not for anything about the delta it reports. `scmd/rl/s24.py:184` conjoins `d["n_tar… |
| GAP-M2-015 | `reports/gaps/S25.json` | medium | `open-measured-at-S25` | THE SPAN-EMITTING BUILD WAS SUPPOSED TO BE INERT AND IT IS NOT: `shard.v2_array_identity = false`. `/data/scmd/shards/corpus_v2s` emits **192,846** examples… |
| GAP-M2-017 | `reports/gaps/S25.json` | minor | `open-measured-at-S25` | [Written as GAP-M2-016 on p13/masking, 2026-08-11; renumbered GAP-M2-017 at the 2026-08-16 reconciliation because node1's unfetched lineage had filed a diffe… |
| GAP-RUNS-023 | `reports/gaps/S29.json` | major | `open-filed-2026-08-22` | THE PRE-REGISTERED PRIMARY KEY WAS EMITTED FOR s18 AND SILENTLY OMITTED FOR s29. `tests/fixtures/main150m_eval_prereg.json` names 'C1 verified pass@32 on the… |
| GAP-RUNS-024 | `reports/gaps/S29.json` | major | `open-fix-queued-2026-08-22` | NO HELD-OUT LOSS EXISTS FOR s29 AT ANY STEP, so 'was the terminal checkpoint past its optimum' — the one question that decides whether the 3.82-day spend was… |
| GAP-M1-017 | `reports/gaps/S41.json` | minor | `open-measured-at-S41` | THE FULL FLT BUILD PEAKED AT 76 GB OF `free` USED AGAINST `[S41.thresholds].build_peak_mem_gb_max = 70.0`, so `flt.build_peak_rss_gb` (short key build_peak_r… |
| GAP-M2-029 | `reports/gaps/S43.json` | major | `open-measured-at-S43` | THE FREEZE'S TWO DUPLICATION ROWS FAIL AND NEITHER HAS A RULE. Built under `[S21]` (a four-source corpus derives that block, and `--stage` accepts nothing el… |
| GAP-M2-030 | `reports/gaps/S43.json` | major | `open-measured-at-S43` | `shard.ambient_version` READS 2 AGAINST A PRE-REGISTERED 3, BECAUSE ITS NAMED PRODUCER CANNOT RETURN 3. `[S43.thresholds]` sets `ambient_version = 3` marked… |
| GAP-M2-031 | `reports/gaps/S43.json` | major | `open-measured-at-S43` | `[S43]`'s EVAL-PIN SPECIFICATION AND THE BUILD'S ROW DESCRIBE DIFFERENT THINGS, AND THE ROW FAILS THE RULE AS WRITTEN. The gate names two literal revisions —… |
| GAP-M2-032 | `reports/gaps/S43c.json` | major | `open-measured-at-S43c` | THE TARGET CARRIES PROOF TEXT IN 9,432 OF 697,393 ROWS (1.35%). Their statement source contains `:= by` followed by a newline, so the part of the gold proof… |
| GAP-M2-033 | `reports/gaps/S43c.json` | minor | `open-measured-at-S43c` | THE TARGET KEEPS THE DECLARATION KEYWORD AND ITS WRITTEN NAME IN 16,229 ROWS (2.33%): `render_premise`'s keyword list (`scmd/data/premise.py` `_KEYWORDS`) la… |
| GAP-M2-034 | `reports/gaps/S43c.json` | minor | `open-measured-at-S43c` | CONSTANTS WRITTEN IN A TACTIC BRANCH LEAN NEVER ELABORATED REACH THE MODEL SPELLED OUT. `first \| rfl \| simp [c]` after `rfl` closed the goal (and `try`/`<;… |
| GAP-M2-035 | `reports/gaps/S43c.json` | major | `open-measured-at-S43c` | THE CONSTITUTION'S COMPLIANCE SUITE CANNOT CERTIFY v5c YET, AND [S43c] RECORDS RATHER THAN JUDGES IT (maintainer, 2026-09-28). On the full bundle: 16 tests,… |
| GAP-M2-036 | `reports/gaps/S43d.json` | major | `open-measured-at-S43d` | LEAN RECORDS NO REFERENCE AT FIVE SYNTACTIC POSITIONS, so the database keeps the constant named there as plain text, outside every reference span, and Articl… |
| GAP-M2-037 | `reports/gaps/S43d.json` | minor | `open-measured-at-S43d` | A NOTATION'S SPAN SITS ON ITS SHORTEST TOKEN, NOT ON THE NOTATION. scmd-bench's render pass gives each delaborator position one span: the shortest trimmed te… |
| GAP-M2-038 | `reports/gaps/S43d.json` | minor | `open-measured-at-S43d` | AN AUTO-PARAMETER'S TACTIC IN A STATEMENT IS UNSPANNED. `(h : P := by apply Function.surjInv_eq …)` stores its tactic as Syntax inside the type, not as an Ex… |
| GAP-M1-018 | `reports/gaps/S43e.json` | minor | `open-measured-at-S43e` | tests/integration/test_int_lean_verify.py (the v4.31 REPL verifier `scmd.lean.verify` and its SessionCycler) ran for over an hour with its REPL idle and pyte… |
| GAP-M2-044 | `reports/gaps/S43e.json` | minor | `open-measured-at-S43e` | Article 3's named-vocabulary assertion (amendment row 3: a constant the statement names is depth 1, in BASE or declared ambient) fails on the v5e view by des… |
| GAP-M2-045 | `reports/gaps/S43e.json` | minor | `open-measured-at-S43e` | Article 3's named-premise and source-only assertions fail on the v5e view for two shapes the terms report counts as named premises: (a) a constructor of an i… |

---

## Appendix B · Record discrepancies found while compiling this page

Writing this page meant re-reading every source above. The list below records where the sources
disagree with each other or with their authority. Each item says whether this commit resolved it.

**Resolved in the commits that introduce this file:**

1. **The experiment register had diverged between `main` and `v6/gen1`.**
   - The merge took the union of rows.
   - X-062 appeared on both sides. The later, SUPERSEDED version was kept, and its claim that the
     code was absent from this lineage was corrected.
   - X-090 (Stage B) carried no readiness marker. It now reads `CODE PARTIAL`: the Stage B probe code
     and its pre-registration (`b41309a`, `e592158`, `7972732`) are on the local branch
     `v6/stage-b-probes` on node1, which has not been pushed to origin.
2. **`config/gates.toml`'s PRE-REGISTRATION CHANGES table used row number 35 twice.**
   - The S40 row was committed first (`a57b88e`, 2026-09-11) and keeps 35.
   - The S38 row, committed second (`98c3530`, 2026-09-12), is now labelled 35b.
   - No content and no threshold moved.
3. **`WORK_REVIEW.md`'s eighteenth edition (2026-09-19/20) is its latest.** Its standing,
   133 findings · 88 closed · 45 open, agrees with its findings table as `scmd.pm.registers` parses
   it. No edition has audited the v5e/v6 work (S43c–S50), and a dated line at the top of the file now
   says so.
4. **The v6 rows X-080/X-081 and the main rows X-071/X-072 lagged the deck.** Each carries a dated
   status line now.

**Not resolved here. Each belongs to its owner's record:**

5. **No committed AR saturation curve backs R4's retirement reasoning.** The retirement says
   "SCMD's pass@k curve saturates more slowly than the matched AR arm's".
   - `doc/pass256-audit.md` §1 ("The matched AR arm") still reads *Pending*.
   - `doc/experiments-overview.md:107-108` says X-026's result "is not located in any committed
     write-up".
   - The "24 of the 147" figure appears in `doc/main150m-eval.md`, not in `doc/pass256-audit.md`.
6. **Two documents disagree on why the AR arm has no `<pad>` splices.**
   - `doc/training-retrospective.md:79` says "by mechanism".
   - The 2026-08-09 correction in `doc/r4-pilot-comparison.md` calls it an empirical count.
7. **The S18 gold-control row contradicts its own gap ledger.**
   - `reports/S18-runs-runs.json` gives 0.915 and attributes it to `configs/main150m.toml`.
   - GAP-RUNS-016 records 0.30 under that config, and ~0.91 only under
     `configs/main150m-eval-shardvocab.toml`.
8. **S21's drop count does not add up (WR-122).** `shard.n_examples` says "Dropped 21489", but its
   itemised causes sum to 19,452 [d].
9. **`CLAUDE.md` says the S5 report keeps the pre-fix 196/200.** `reports/S5-M4-tokenizer.json`
   reads `tok.repl_clean_canonical_frac` = 1.0, and the report wins.
10. **`plan/plan.md` is stale in two cells.**
    - The P11 cell reads "not started" for `[S22]`, although corpus_v3 pilot arms trained inside
      later campaigns.
    - The P16 cell stops at the 2026-10-04 pre-registrations: no `[S43e]` green, no D7 result, no
      `[S43h]`.
11. **Several results have no stage report and no SCOREBOARD row.** Their figures live only in node1's
    `$data_root` score files and in analysis documents:
    - `[S43d]`, `[S43f]` and `[S43h]`;
    - the K7/K8 scoring;
    - all of v6.

    v6 has no S49/S50 stanza in `config/gates.toml`. The `[S50]`/`[S50b]` drafts in
    `doc/v6-gates-draft-2026-10-19.toml` are unsigned, and `reports/gaps/S49.json` does not exist.
12. **`[S43h]` has no owner's write-up.** Only the draft `doc/v5e-S43h-draft-2026-10-13.md` exists.
13. **`doc/experiments-overview.md` lags in two places.**
    - Its X-064 slide quotes the 200-target `l1seq160` read (0.122 → 0.215) as still running. The
      post-mortem scored all 1,000 targets (0.1025 → 0.2254) and calls that the figure to quote.
    - Its index row says `[S43h]` arm 3 is training, while its slide reports all three arms scored.
14. **Two write-ups are on local branches only, not on origin, so not here:**
    - the v5e training review, `doc/v5e-training-review-2026-10-18.md` (`265797a`), the source of
      §2.9;
    - the v6a model-choices report, `doc/v6a-model-choices-2026-10-20.md` (`5493f8b`, MC-01…MC-15).
      Several of its pins were superseded within days: H 2,048 → 1,024 under R16, epochs 73 → 88 →
      90.
15. **One `[S43e]` bound moved after its measurement.** `surface_probe_auc_folded_max` went from 0.55 to
    0.60 after 0.5609 was read. The move is disclosed in the block, and GAP-M2-042 closes on it.
16. **Small inconsistencies:**
    - `doc/s50-signing-package-2026-10-24.md:90` still states v6a's epoch count.
    - The `[S43f]` report gives `top100` s2 as −0.0274 (difference of means) and −0.0273 (paired
      gain) in two places.
    - `doc/x064-morning-2026-10-12.md`'s body says "14×" and "351 kinds"; its own erratum gives
      14.8–17.9× and 619.
    - The vb2 re-run queue note is stamped "~09:30Z" by a commit made at 08:59Z.
    - The orchestrator deck's §1 still schedules the step-10,000 pointer check that its §3 already
      reports.
